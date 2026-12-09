---
name: hk-airport
description: Look up passenger and cargo flights at Hong Kong International Airport (HKIA) from the Airport Authority's flight information service. Use when the user asks whether a flight has landed or departed, what time a flight leaves or arrives, the terminal, check-in aisle, boarding gate, baggage reclaim belt or arrival hall of a flight, whether a flight is delayed or cancelled, or which flights go to or come from a city today or tomorrow. Also for 航班 / 班機 / 機場 / 接機 / 閘口 / 行李帶 questions.
license: MIT
---

# HK Airport Skill

Arrivals and departures at Hong Kong International Airport (香港國際機場) from the Airport Authority Hong Kong. No API key needed.

## API Endpoint

```
https://www.hongkongairport.com/flightinfo-rest/rest/flights/past?date={YYYY-MM-DD}&lang={LANG}&cargo={true|false}&arrival={true|false}
```

| Parameter | Values |
|-----------|--------|
| `date` | `YYYY-MM-DD` in Hong Kong time. Required |
| `arrival` | `true` = arrivals, `false` = departures |
| `cargo` | `true` = cargo flights, `false` = passenger flights |
| `lang` | `en`, `zh_HK` (繁體) or `zh_CN` (简体). Changes the `status` text only |

```bash
# Today's passenger departures (date in Hong Kong time)
curl -s "https://www.hongkongairport.com/flightinfo-rest/rest/flights/past?date=$(TZ=Asia/Hong_Kong date +%F)&lang=en&cargo=false&arrival=false"
# Today's passenger arrivals, status text in Chinese
curl -s "https://www.hongkongairport.com/flightinfo-rest/rest/flights/past?date=$(TZ=Asia/Hong_Kong date +%F)&lang=zh_HK&cargo=false&arrival=true"
```

A call returns **every flight of the day** (several hundred, about 90 KB). Filter it; do not
read the whole body. See [Finding a flight](#finding-a-flight).

## What dates work

The official specification promises **historical data up to the previous calendar day**.
In practice the service also answers for today and for coming days, and the API's own error
message gives the accepted range: from 91 days before today to 14 days after. Outside it, or
with a malformed date, the answer is HTTP 400 with
`{"problemNo": "...", "message": "... out of valid range (D-91 to D+14)."}`.

So same-day and future data works but is not promised. Say so if a user is relying on it for
something that matters, and point them to the airline for anything critical.

## Response Format

A list of day blocks:

```json
[
  {
    "date": "2026-12-07",
    "arrival": false,
    "cargo": false,
    "lastUpdatedTime": "2026-12-08T03:25:05+08:00",
    "list": [
      {
        "time": "13:25",
        "flight": [
          { "no": "UO 202", "airline": "HKE" },
          { "no": "CX 5202", "airline": "CPA" }
        ],
        "status": "Dep 13:26",
        "statusCode": null,
        "destination": ["YIW"],
        "terminal": "T2",
        "aisle": "U",
        "gate": "213"
      }
    ]
  }
]
```

**Block fields**:
- `date` — the **scheduled** date of the flights in `list`
- `lastUpdatedTime` — when this data was last refreshed, ISO 8601 with `+08:00`
- `arrival`, `cargo` — echo of the request

A request for one date can return **more than one block**: flights scheduled on the day before
or after are included when they actually moved on the requested date (a flight scheduled for
00:15 that landed at 23:54 the night before). Loop over every block.

**Flight fields**:

| Field | In | Meaning |
|-------|----|---------|
| `time` | all | Scheduled time, `HH:MM`, Hong Kong time |
| `flight[]` | all | `no` (flight number with a space, e.g. `CX 255`) and `airline` (three-letter airline code, e.g. `CPA`). Several entries are codeshare numbers for the same aircraft |
| `status` | all | Latest status as text. See below |
| `statusCode` | all | `null` in every response seen. Use `status` |
| `destination[]` | departures | Airport codes (IATA, e.g. `LHR`). More than one entry means the flight calls at more than one airport |
| `origin[]` | arrivals | Airport codes, same format |
| `terminal` | passenger | `T1` or `T2` on departures. An empty string on arrivals |
| `aisle` | passenger departures | Check-in aisle letter |
| `gate` | passenger departures | Boarding gate number |
| `baggage` | passenger arrivals | Baggage reclaim belt number |
| `hall` | passenger arrivals | Arrival hall, `A` or `B` |
| `stand` | passenger arrivals | Aircraft parking stand |

Cargo flights carry only `time`, `flight`, `status`, `statusCode` and `origin` or `destination`.

### Status text

| `lang=en` | `lang=zh_HK` | Meaning |
|-----------|--------------|---------|
| `""` | `""` | Scheduled, nothing to report yet |
| `Est at 05:40` | `預計 05:40` | New estimated time |
| `Delayed` | `延遲` | Delayed, no new time given |
| `Boarding Soon` | `預備登機` | Departure: boarding about to start |
| `Boarding` | `現正登機` | Departure: boarding |
| `Final Call` | `最後召集` | Departure: final call |
| `Gate Closed` | `截止登機` | Departure: the gate has closed |
| `Dep 13:26` | `啟航 13:26` | Departed at that time |
| `Landed 14:19` | `著陸於 14:19` | Arrival: landed at that time, not yet at the gate |
| `At gate 16:01` | `到閘口 16:01` | Arrived at the gate at that time |
| `Cancelled` | `取消` | Cancelled |

When the actual date differs from the scheduled date, it is appended as `(DD/MM/YYYY)`:
`At gate 23:54 (07/12/2026)`. These are the texts seen while this skill was written; the
specification does not list them. Show any other text as it is.

A status of `At gate` means the aircraft is at the gate, not that passengers are out.
Tell someone meeting a passenger to allow time for immigration and baggage.

## Edge Cases

- **Details fill in late.** Days ahead, `terminal`, `aisle`, `gate`, `baggage`, `hall` and `stand`
  are empty strings. The gate and the baggage belt appear only near the flight time. An empty
  field means "not assigned yet", not "none"
- **`lastUpdatedTime` is often 15 to 75 minutes old, day or night**, and differs between languages
  and between arrivals and departures. Always show it, and say the status may be out of date.
  A flight shown as `Est at` may already have landed
- **Airport codes are not translated.** `lang=zh_HK` changes `status` only; `LHR` stays `LHR`.
  Name the city yourself and keep the code beside it
- **Codeshares.** A user may quote any of the numbers in `flight[]`. Match against all of them
- **Flight number format.** Two-character airline designator, a space, then digits, sometimes
  with a letter suffix. Normalise user input (`cx255`, `CX0255`) before comparing
- **Hong Kong time.** `date` and `time` are local. Build the date with `TZ=Asia/Hong_Kong`

## Finding a flight

```bash
curl -s "https://www.hongkongairport.com/flightinfo-rest/rest/flights/past?date=$(TZ=Asia/Hong_Kong date +%F)&lang=en&cargo=false&arrival=false" | python3 -c "
import json, re, sys
want = re.sub(r'\s+', '', 'CX 255').upper()
for block in json.load(sys.stdin):
    for f in block['list']:
        if any(re.sub(r'\s+', '', x['no']).upper() == want for x in f['flight']):
            print(block['date'], f['time'], [x['no'] for x in f['flight']], f.get('destination') or f.get('origin'),
                  f['status'] or 'scheduled', f.get('terminal'), f.get('aisle'), f.get('gate'), '| updated', block['lastUpdatedTime'])
"
```

To list flights to or from a city, filter on the airport code in `destination` / `origin`
instead. A flight that is not in today's response may be scheduled for another day, or may
be a cargo flight (`cargo=true`).

## Presentation Guidelines

- Lead with the status: departed, arrived, new estimated time, cancelled or still scheduled
- Then scheduled time, terminal, check-in aisle and gate (departures) or hall and baggage belt (arrivals)
- Say "not assigned yet" for empty gate or belt fields
- Mention codeshare numbers when the user asked with one of them
- Always show `lastUpdatedTime`
- Use ✈️ for flights, 🛫 departures, 🛬 arrivals
- Tell the user to confirm with the airline before travelling to the airport for a delayed or cancelled flight

Source: Airport Authority Hong Kong. Field names follow the
[Data Specification for Flight Information of Hong Kong International Airport](https://www.hongkongairport.com/iwov-resources/misc/opendata/Flight_Information_DataSpec_en.pdf)
(the resource URL is printed there with a line break; the working path is `flightinfo-rest`).
Dataset page: [Flight Information](https://data.gov.hk/en-data/dataset/aahk-team1-flight-info).
