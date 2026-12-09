---
name: hk-transport
description: Query Hong Kong public transport data including KMB bus, Citybus, GMB minibus, NLB (Lantau bus), MTR heavy rail, and Light Rail real-time arrival times and route information, plus MTR, Airport Express, Light Rail and MTR Bus fares. Use when the user asks about bus arrival times, MTR schedules, minibus routes, light rail, which bus to take, next train time, how much an MTR journey costs (港鐵車費, Octopus, child, elderly or student fare), or any public transport question in Hong Kong.
license: MIT
---

# HK Transport Skill

Query real-time Hong Kong public transport data. No API key needed.

## APIs Overview

| Provider | Base URL |
|----------|----------|
| KMB 九巴 (incl. Long Win 龍運) | `https://data.etabus.gov.hk/v1/transport/kmb/` |
| Citybus 城巴 | `https://rt.data.gov.hk/v2/transport/citybus/` |
| GMB 專線小巴 | `https://data.etagmb.gov.hk/` |
| NLB 嶼巴 | `https://rt.data.gov.hk/v2/transport/nlb/` |
| MTR 港鐵 | `https://rt.data.gov.hk/v1/transport/mtr/getSchedule.php` |
| Light Rail 輕鐵 | `https://rt.data.gov.hk/v1/transport/mtr/lrt/getSchedule` |

All return JSON. Outside service hours the ETA list is empty, or (KMB, Citybus) contains a
row with `eta: null`. Neither is an error: it means there is no prediction right now.

## KMB Bus API

### List All Routes
```bash
curl -s "https://data.etabus.gov.hk/v1/transport/kmb/route/"
```
Response: `{ data: [{ route, bound, service_type, orig_en, orig_tc, orig_sc, dest_en, dest_tc, dest_sc }] }`

One entry per route **and** direction **and** service type, so the same route
number appears several times. `bound` is `O` (outbound) or `I` (inbound);
`service_type` `1` is the normal service, higher numbers are special departures.

### Route Stops
```bash
curl -s "https://data.etabus.gov.hk/v1/transport/kmb/route-stop/{ROUTE}/{inbound|outbound}/{SERVICE_TYPE}"
```
Response: `{ data: [{ route, bound, service_type, seq, stop }] }` — `stop` is the stop ID.

### Stop Details
```bash
curl -s "https://data.etabus.gov.hk/v1/transport/kmb/stop/{STOP_ID}"
```
Response: `{ data: { stop, name_en, name_tc, name_sc, lat, long } }` — `lat`/`long` are WGS84 strings.

### ETA at Stop (all routes)
```bash
curl -s "https://data.etabus.gov.hk/v1/transport/kmb/stop-eta/{STOP_ID}"
```
Response: `{ data: [{ co, route, dir, service_type, seq, dest_en, dest_tc, dest_sc, eta_seq, eta, rmk_en, rmk_tc, rmk_sc, data_timestamp }] }`
- `eta` — ISO 8601 timestamp of estimated arrival, or `null` when there is no prediction
- `eta_seq` — 1, 2, 3 for the next three buses
- `dir` — `O` or `I`
- `rmk_en` — remarks (e.g. "Scheduled Bus", "Final Bus"); often empty

### ETA for a Specific Route at a Stop
```bash
curl -s "https://data.etabus.gov.hk/v1/transport/kmb/eta/{STOP_ID}/{ROUTE}/{SERVICE_TYPE}"
```
Same item shape as above.

**Filter by direction.** A terminus has one stop ID for both directions, so this call can
return arrivals of buses *ending* there together with departures *starting* there. Keep only
the rows whose `dir` and `seq` match the direction and stop sequence you got from `route-stop`.
(`seq` and `service_type` are numbers here but strings in `route/` and `route-stop/`.)

### Workflow: Finding a Bus ETA

1. Fetch `route/` and filter by route number to get the directions and service types
2. Fetch `route-stop/{ROUTE}/{inbound|outbound}/1` for the stop IDs in order
3. Resolve stop names with `stop/{STOP_ID}` and pick the one the user means
   (by name, or by distance using the hk-geodata skill)
4. Fetch `eta/{STOP_ID}/{ROUTE}/1` and keep the rows for your direction (`dir`) and stop (`seq`)
5. Subtract the current time from each `eta` to show minutes remaining

## Citybus API

Same data model as KMB. The company code in the path is always `ctb`.

```bash
# List routes
curl -s "https://rt.data.gov.hk/v2/transport/citybus/route/ctb"
# Stops on a route
curl -s "https://rt.data.gov.hk/v2/transport/citybus/route-stop/ctb/{ROUTE}/{inbound|outbound}"
# Stop details
curl -s "https://rt.data.gov.hk/v2/transport/citybus/stop/{STOP_ID}"
# ETA
curl -s "https://rt.data.gov.hk/v2/transport/citybus/eta/ctb/{STOP_ID}/{ROUTE}"
```

- Routes: `{ data: [{ co, route, orig_en, orig_tc, orig_sc, dest_en, dest_tc, dest_sc, data_timestamp }] }` — one entry per route number.
  `outbound` runs from `orig` to `dest`, `inbound` the other way
- Route stops: `{ data: [{ co, route, dir, seq, stop, data_timestamp }] }`
- Stop: `{ data: { stop, name_en, name_tc, name_sc, lat, long, data_timestamp } }`
- ETA: `{ data: [{ co, route, dir, seq, stop, dest_en, dest_tc, dest_sc, eta_seq, eta, rmk_en, rmk_tc, rmk_sc, data_timestamp }] }`

As with KMB, filter ETA rows by `dir` (`O` / `I`) when a stop serves both directions.

## MTR API

### Train Schedule
```bash
curl -s "https://rt.data.gov.hk/v1/transport/mtr/getSchedule.php?line={LINE}&sta={STATION}"
```
Response: `{ status, message, sys_time, curr_time, isdelay, data: { "{LINE}-{STATION}": { curr_time, sys_time, UP: [...], DOWN: [...] } } }`

Each train: `{ seq, dest, plat, time, ttnt, valid, source }`
- `ttnt` — minutes until the train arrives
- `time` — scheduled arrival time (`YYYY-MM-DD HH:MM:SS`)
- `dest` — destination station code
- `plat` — platform number

Things to handle:
- `status: 0` with `message: "The contents are empty!"` means the line/station pair
  is invalid. The station must be on that line.
- A terminus only has one of `UP` / `DOWN`. Outside service hours both are missing or empty.
- `isdelay: "Y"` means the line is reporting delays — tell the user.

### MTR Line Codes
| Code | Line |
|------|------|
| AEL | Airport Express |
| TCL | Tung Chung Line |
| TML | Tuen Ma Line |
| TKL | Tseung Kwan O Line |
| EAL | East Rail Line |
| SIL | South Island Line |
| TWL | Tsuen Wan Line |
| ISL | Island Line |
| KTL | Kwun Tong Line |
| DRL | Disneyland Resort Line |

### MTR Station Codes
See [references/mtr-stations.md](references/mtr-stations.md) for every station code by line,
and for which way `UP` and `DOWN` run on each line.

## GMB Minibus API

### List All Routes
```bash
curl -s "https://data.etagmb.gov.hk/route"
```
Response: `{ data: { routes: { HKI: [...], KLN: [...], NT: [...] } } }` — route codes grouped by region.

### Route Detail
```bash
curl -s "https://data.etagmb.gov.hk/route/{REGION}/{ROUTE_CODE}"
```
Regions: `HKI` (Hong Kong Island), `KLN` (Kowloon), `NT` (New Territories).

Response: `{ data: [{ route_id, region, route_code, description_en, description_tc, directions: [{ route_seq, orig_en, orig_tc, dest_en, dest_tc, remarks_en, headways }] }] }`

A route code can have several variations, each with its own `route_id`.
`route_seq` is `1` or `2` for the two directions.

`headways[]` is the timetable: `{ weekdays: [Mon…Sun booleans], public_holiday, start_time, end_time, frequency, frequency_upper }`.
- `frequency` is minutes between departures; when `frequency_upper` is set the headway is a range (e.g. 5–7 minutes)
- `public_holiday: true` marks the rows that apply on public holidays
- An `end_time` earlier than `start_time` (e.g. 20:25 to 00:25) runs past midnight

Use it to tell the user when service starts again if the ETA list is empty.

### Route Stops
```bash
curl -s "https://data.etagmb.gov.hk/route-stop/{ROUTE_ID}/{ROUTE_SEQ}"
```
Response: `{ data: { route_stops: [{ stop_seq, stop_id, name_en, name_tc, name_sc }] } }`

### ETA
```bash
# One stop on one route
curl -s "https://data.etagmb.gov.hk/eta/route-stop/{ROUTE_ID}/{ROUTE_SEQ}/{STOP_SEQ}"
# Every route serving a stop
curl -s "https://data.etagmb.gov.hk/eta/stop/{STOP_ID}"
```
Response: `{ data: { enabled, stop_id, eta: [{ eta_seq, diff, timestamp, remarks_en, remarks_tc, remarks_sc }] } }`
- `diff` — minutes until arrival
- `timestamp` — ISO 8601 estimated arrival time
- `remarks_en` — e.g. "Scheduled" for a departure that has not left the terminus yet
- `enabled: false` — ETA is not provided for that route

## NLB (Lantau Bus) API

Use the **v2** path. The v1 path returns empty results for GET requests with query parameters.

### List Routes
```bash
curl -s "https://rt.data.gov.hk/v2/transport/nlb/route.php?action=list"
```
Response: `{ routes: [{ routeId, routeNo, routeName_e, routeName_c, routeName_s, overnightRoute, specialRoute }] }`

`routeId` is not the route number. Each direction has its own `routeId`, and a route number
can have further variants (different origins or routings), so one `routeNo` may map to more
than two `routeId`s. Choose by `routeName_e` / `routeName_c`, which reads "origin > destination".

### Route Stops
```bash
curl -s "https://rt.data.gov.hk/v2/transport/nlb/stop.php?action=list&routeId={ROUTE_ID}"
```
Response: `{ stops: [{ stopId, stopName_e, stopName_c, stopName_s, stopLocation_e, stopLocation_c, stopLocation_s, latitude, longitude, fare, fareHoliday, someDepartureObserveOnly }] }`

### ETA
```bash
curl -s "https://rt.data.gov.hk/v2/transport/nlb/stop.php?action=estimatedArrivals&routeId={ROUTE_ID}&stopId={STOP_ID}&language=en"
```
Response: `{ estimatedArrivals: [{ estimatedArrivalTime, routeVariantName, departed, noGPS, wheelChair, generateTime }], message }`
- `estimatedArrivalTime` — `YYYY-MM-DD HH:MM:SS` in Hong Kong time
- `departed` — `1` if the bus has left the terminus
- `noGPS` — `1` if the time comes from the timetable rather than live tracking
- `message` — a notice for passengers. It can appear together with arrivals and may contain
  HTML such as `<br />`. An empty `estimatedArrivals` list, not `message`, means no departure soon

## Light Rail (LRT) API

### Stop Schedule
```bash
curl -s "https://rt.data.gov.hk/v1/transport/mtr/lrt/getSchedule?station_id={STATION_ID}"
```
Response: `{ status, system_time, platform_list: [{ platform_id, route_list: [{ route_no, dest_en, dest_ch, time_en, time_ch, train_length, arrival_departure, stop }], end_service_status }] }`
- `time_en` — text such as `"5 mins"`, `"Arriving"`, `"Departing"` or `"-"`
- `train_length` — number of cars (1 or 2)
- A platform whose service has ended has `end_service_status: 1` and **no `route_list` key**
- A platform with no train due can be listed with **only its `platform_id`**, even when `status` is `1`
  (common at large stops such as 1 and 100). Say no train is listed for that platform
- Because of both cases, read `route_list` with a default (e.g. `platform.get("route_list", [])`)
- `status` — `1` normal; `0` unknown stop ID; `2` no train information. `2` is what the API
  returns overnight after the last train: every platform is listed with only its `platform_id`

Stop IDs are numbers from 1 to 920 (e.g. 1 = Tuen Mun Ferry Pier). See
[references/lrt-stations.md](references/lrt-stations.md) for the full list with the routes serving each stop.

## MTR Fares

MTR publishes its fare tables as CSV files. They are static files, not an API: there are no
query parameters, so download and filter.

| File | Covers | Size |
|------|--------|------|
| `https://opendata.mtr.com.hk/data/mtr_lines_fares.csv` | Heavy rail, every station to every station. **No Airport Express** | about 750 KB |
| `https://opendata.mtr.com.hk/data/airport_express_fares.csv` | Airport Express | under 1 KB |
| `https://opendata.mtr.com.hk/data/light_rail_fares.csv` | Light Rail, stop to stop | about 270 KB |
| `https://opendata.mtr.com.hk/data/mtr_bus_fares.csv` | MTR Bus and feeder bus (K routes, 506), flat fare per route | about 2 KB |

All fares are in HK dollars. The files have no date inside, and a file can be many months
old. Show the file date with any fare you quote:

```bash
curl -sI "https://opendata.mtr.com.hk/data/mtr_lines_fares.csv" | grep -i last-modified
```

### Heavy rail: `mtr_lines_fares.csv`

One row per origin and destination pair, in both directions, so the file is large.
**Never read it whole.** Station names are in English and quoted, so grep for the exact pair:

```bash
curl -s "https://opendata.mtr.com.hk/data/mtr_lines_fares.csv" | grep -e '^"SRC_STATION_NAME"' -e '^"Tsuen Wan",[0-9]*,"Central",'
```
```
"SRC_STATION_NAME","SRC_STATION_ID","DEST_STATION_NAME","DEST_STATION_ID","OCT_ADT_FARE","OCT_STD_FARE","OCT_JOYYOU_SIXTY_FARE","SINGLE_ADT_FARE","OCT_CON_CHILD_FARE","OCT_CON_ELDERLY_FARE","OCT_CON_PWD_FARE","SINGLE_CON_CHILD_FARE","SINGLE_CON_ELDERLY_FARE"
"Tsuen Wan",25,"Central",1,15.80,7.40,3.20,16.00,7.40,3.20,3.20,7.50,7.50
```

| Column | Fare |
|--------|------|
| `OCT_ADT_FARE` | Adult Octopus 成人八達通. The one most people mean by "the fare" |
| `SINGLE_ADT_FARE` | Adult single journey ticket 成人單程票 |
| `OCT_STD_FARE` | Personalised Octopus with student status 學生 |
| `OCT_CON_CHILD_FARE` | Child Octopus / Elderly Octopus 小童 |
| `OCT_JOYYOU_SIXTY_FARE` | JoyYou Card, aged 60 to 64 樂悠咭 |
| `OCT_CON_ELDERLY_FARE` | JoyYou Card, aged 65 or above 樂悠咭 |
| `OCT_CON_PWD_FARE` | Concession Octopus for eligible persons with disabilities 殘疾人士 |
| `SINGLE_CON_CHILD_FARE` | Concession single journey ticket, child |
| `SINGLE_CON_ELDERLY_FARE` | Concession single journey ticket, senior citizen |

- **Station names are English only**, spelled as in the English column of
  [references/mtr-stations.md](references/mtr-stations.md). Translate a Chinese station name with that table first
- `SRC_STATION_ID` / `DEST_STATION_ID` are numeric station IDs from MTR's
  `https://opendata.mtr.com.hk/data/mtr_lines_and_stations.csv` (column `Station ID`). They are
  **not** the three-letter codes used by `getSchedule.php`. Matching by name is simpler
- There is one row per pair of stations and no line column: the fare does not depend on the route
- Interchange pairs that count as the same station have a fare of `0.00` (e.g. `Central` to `Hong Kong`)
- The boundary stations `Lo Wu` and `Lok Ma Chau` are in the file

### Airport Express: `airport_express_fares.csv`

Airport and AsiaWorld-Expo are **not** in `mtr_lines_fares.csv`. Use this file, which has its own columns:

```
ST_FROM,ST_FROM_ID,ST_TO,ST_TO_ID,OCT_ADT_FARE,OCT_CHD_FARE,SINGLE_ADT_FARE,SINGLE_CHD_FARE
HongKong,44,Airport,47,120,60,130,65
```

- Station names here are `HongKong` (no space), `Kowloon`, `Tsing Yi`, `Airport`, `AsiaWorld-Expo`
- `OCT_ADT_FARE` / `SINGLE_ADT_FARE` — adult, including persons aged 65 or above, by Octopus / single journey ticket
- `OCT_CHD_FARE` / `SINGLE_CHD_FARE` — child aged 3 to 11
- The file is small enough to read whole

### Light Rail: `light_rail_fares.csv`

```
"from_station_id","to_station_id","fare_octo_adult","fare_octo_child","fare_octo_elderly","fare_octo_pwd","fare_octo_student","fare_octo_joyyou_sixty","fare_single_adult","fare_single_child","fare_single_elderly"
"1","100",5.40,2.60,2.00,2.00,2.60,2.00,6.50,3.50,3.50
```

The two ID columns are the Light Rail stop IDs in [references/lrt-stations.md](references/lrt-stations.md).
Filter by both IDs (`grep '^"1","100",'`). `fare_octo_elderly` is the JoyYou Card (65 or above)
fare and `fare_octo_joyyou_sixty` the JoyYou Card (60 to 64) fare.

### MTR Bus: `mtr_bus_fares.csv`

One row per route: `ROUTE_ID` (e.g. `K12`, `506`), then `FARE_OCTO_ADULT`, `FARE_OCTO_CHILD`,
`FARE_OCTO_ELDERLY`, `FARE_OCTO_JOYU`, `FARE_OCTO_PWD`, `FARE_OCTO_STUDENT`, `FARE_SINGLE_ADULT`,
`FARE_SINGLE_CHILD`, `FARE_SINGLE_ELDERLY`, and `REFERENCE_ID`. A route can appear on more than
one row with different `REFERENCE_ID` values. Three further `FARE_SINGLE_*` columns hold `-`.

### What the fare files do not cover

- Interchange discounts, monthly passes, promotions and fare savers
- Fares of KMB, Citybus, minibus and NLB (NLB returns a `fare` per stop in its own API, see above)
- Day passes and tourist tickets

Field definitions: MTR's [data dictionary](https://opendata.mtr.com.hk/doc/DataDictionary.zip).

## Presentation Tips

- Show the next 2–3 arrivals with minutes remaining
- Mention remarks (Final Bus, Scheduled, etc.)
- For MTR, show both directions and name the destination, not just "UP"/"DOWN"
- Use 🚌 for bus, 🚐 for minibus, 🚇 for MTR, 🚃 for Light Rail
- Format times relative to now: "3 分鐘後", "12:45 (5 min)"
- If the list is empty or every `eta` is `null`, say there is no service or no prediction right now rather than "error"
- For fares, lead with the adult Octopus fare, then the concession the user asked about, and give the date of the fare file
