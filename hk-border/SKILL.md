---
name: hk-border
description: Check how busy immigration clearance is right now at Hong Kong's land boundary control points with Shenzhen, Zhuhai and Macao, and look up how many passengers arrived and departed through each control point on past days, from the Immigration Department. Use when the user asks about the queue or waiting time at Lo Wu, Lok Ma Chau, Lok Ma Chau Spur Line, Huanggang, Shenzhen Bay, Heung Yuen Wai, Man Kam To, Sha Tau Kok or the Hong Kong-Zhuhai-Macao Bridge, which crossing is least busy, whether a control point is open now, or 過關 / 口岸 / 北上 / 返大陸排隊 questions; or about daily passenger traffic (出入境人次 / 過關人數 / 幾多人北上 / 旅客數字) at any control point, including the airport, the Express Rail Link at West Kowloon and the ferry terminals, split into Hong Kong residents, Mainland visitors and other visitors, for any day since 2021. The live feed gives a busy level (normal, busy, very busy) and the statistics give head counts for past days. Neither gives a number of minutes.
license: MIT
---

# HK Border Skill

Two data sets from the Immigration Department (入境事務處). No API key needed.

| Data | Answers | Does not answer |
|------|---------|-----------------|
| Waiting time status (below) | How busy each land control point is **now**: a level | Minutes; the airport, rail and ferry control points |
| Daily passenger traffic (last section) | How many people crossed each control point on a **past day** | Anything about today; queues |

The live feed gives a **status level**, not minutes. Say "normal" or "busy", never "12 minutes".
The statistics are head counts and say nothing about waiting. Do not turn one into the other.

## API Endpoints

```bash
# Hong Kong residents 香港居民
curl -s "https://secure1.info.gov.hk/immd/mobileapps/2bb9ae17/data/CPQueueTimeR.json"
# Visitors 訪客
curl -s "https://secure1.info.gov.hk/immd/mobileapps/2bb9ae17/data/CPQueueTimeV.json"
```

Pick the file that matches the traveller: the two files use different thresholds. If you do not know which the user is, ask or show both.

## Response Format

One object keyed by control point code:

```json
{
  "HGP": { "arrQueue": 0, "depQueue": 0 },
  "LWS": { "arrQueue": 99, "depQueue": 99 }
}
```

- `arrQueue` — status for **arrival** (entering Hong Kong 入境)
- `depQueue` — status for **departure** (leaving Hong Kong 出境)

Both are integer status codes:

| Code | Meaning | Residents file | Visitors file |
|------|---------|----------------|---------------|
| `0` | Normal | generally under 15 minutes | generally under 30 minutes |
| `1` | Busy | generally under 30 minutes | generally under 45 minutes |
| `2` | Very busy | generally 30 minutes or more | generally 45 minutes or more |
| `4` | System under maintenance | no status available | no status available |
| `99` | Non service hours | the control point is closed | the control point is closed |

## Control Point Codes

| Code | Control point | 口岸 |
|------|---------------|------|
| `HGP` | Huanggang | 皇崗 |
| `HYW` | Heung Yuen Wai | 香園圍 |
| `HZM` | Hong Kong-Zhuhai-Macao Bridge | 港珠澳大橋 |
| `LMC` | Lok Ma Chau | 落馬洲 |
| `LSC` | Lok Ma Chau Spur Line | 落馬洲支線 |
| `LWS` | Lo Wu | 羅湖 |
| `MKT` | Man Kam To | 文錦渡 |
| `SBC` | Shenzhen Bay | 深圳灣 |
| `STK` | Sha Tau Kok | 沙頭角 |

The data dictionary lists `LMC` as a required key, but the live files do not contain it:
archived copies from early October 2026 have `LMC` and no `HGP`, and copies from November 2026
on have `HGP` and no `LMC`. Read the keys that are present and never assume one exists.

**"Lok Ma Chau" is ambiguous.** The Immigration Department's own daily statistics last list a
"Lok Ma Chau" control point on 12 October 2026 and list "Huanggang" from the same day on.
So for the road crossing people still call Lok Ma Chau 落馬洲, read `HGP`. The rail crossing at
Lok Ma Chau MTR station is `LSC` (Lok Ma Chau Spur Line 落馬洲支線). If the user does not say
which, show both.

## Edge Cases

- **No timestamp in the body.** The only freshness signal is the HTTP `Last-Modified` header.
  The files are refreshed every 15 minutes:
  ```bash
  curl -sI "https://secure1.info.gov.hk/immd/mobileapps/2bb9ae17/data/CPQueueTimeR.json" | grep -i last-modified
  ```
  The header is in GMT. Add 8 hours for Hong Kong time.
- **`99` is "closed now", not "no data".** Most control points close overnight. Opening hours are
  not in the feed, so do not state them: say the control point is outside service hours now.
  (The offices list in `hk-immigration` has a working-hours text for each control point. It is
  a static list that can be out of date: quote it with its date, or not at all.)
- **`4` means unknown.** Do not read it as busy or as closed.
- **`0` is by far the most common value.** In archived copies from 20 days, `1` appeared once
  and `2` never. Do not present `0` as a guarantee of a short wait at peak times
- **Three levels only.** `0` covers everything up to the "normal" threshold, so two control
  points that both read `0` cannot be ranked against each other.
- **Land crossings only.** The airport, the Express Rail Link at West Kowloon and the ferry
  terminals are not in this feed. They are in the daily passenger traffic file below, as
  head counts for past days.
- The path contains an opaque folder name (`2bb9ae17`). If both files return 404, the address
  has moved: look up the current one on the dataset page below.

## Presentation Guidelines

- Name the direction: "departure (leaving Hong Kong)" for someone heading north, "arrival" for
  someone coming back
- Give the level with the provider's wording, including "generally": e.g. "Lo Wu, departure: normal
  (generally under 15 minutes for residents)"
- Use 🟢 normal, 🟡 busy, 🔴 very busy, ⚪ closed or unknown
- Say whether the figures are for residents or visitors
- To compare crossings, list the open ones by level and say that ones with the same level cannot be ranked
- For Chinese output use the 口岸 names above. The data dictionary gives the status wording in English only

Source: Immigration Department. Codes and thresholds follow the
[Data Dictionary for Land Boundary Control Points Waiting Time](https://www.immd.gov.hk/opendata/eng/transport/immigration_clearance/data_dictionary_for_land_boundary_control_points_waiting_time.pdf).
Dataset page: [Land Boundary Control Points Waiting Time](https://data.gov.hk/en-data/dataset/hk-immd-set28-land-boundary-control-points-waiting-time).

## Daily Passenger Traffic 出入境人次

Arrivals and departures at every control point for each day since 1 January 2021, in one CSV
that grows by one day at a time.

```
English, about 3.5 MB:
https://www.immd.gov.hk/opendata/eng/transport/immigration_clearance/statistics_on_daily_passenger_traffic.csv
繁體中文, about 3 MB (简体中文: replace /hkt/ with /hks/):
https://www.immd.gov.hk/opendata/hkt/transport/immigration_clearance/statistics_on_daily_passenger_traffic.csv
```

**Never read the whole file.** Rows are in date order with the newest day last, and the
server accepts byte ranges, so read the end of the file or filter for one date.

```bash
# The newest day: read the last 4000 bytes (a day is 28 rows, about 1500 bytes) and keep the last date
curl -s -r -4000 "https://www.immd.gov.hk/opendata/eng/transport/immigration_clearance/statistics_on_daily_passenger_traffic.csv" | python3 -c "
import sys
rows = [l.rstrip(',').split(',') for l in sys.stdin.buffer.read().decode('utf-8', 'ignore').splitlines()[1:]]  # line 1 is cut mid-row
latest = rows[-1][0]
for r in rows:
    if r[0] == latest:
        print(*r, sep=' | ')
"

# The last N days: ask for N x 1700 bytes instead (7 days: -r -11900) and group by the date column

# One past date (DD-MM-YYYY). This downloads the whole file, about 0.6 MB with --compressed, and prints one day
curl -s --compressed "https://www.immd.gov.hk/opendata/eng/transport/immigration_clearance/statistics_on_daily_passenger_traffic.csv" | grep "^{DD-MM-YYYY},"
```

### Format

```
Date,Control Point,Arrival / Departure,Hong Kong Residents,Mainland Visitors,Other Visitors,Total,
08-12-2026,Lo Wu,Arrival,72695,12451,1135,86281,
08-12-2026,Lo Wu,Departure,71564,13990,1173,86727,
```

| Column | 中文檔案 | Meaning |
|--------|----------|---------|
| `Date` | `日期` | `DD-MM-YYYY` in every language version |
| `Control Point` | `管制站` | Name of the control point. See the table below |
| `Arrival / Departure` | `入境 / 出境` | `Arrival` 入境 (entering Hong Kong) or `Departure` 出境 (leaving Hong Kong) |
| `Hong Kong Residents` | `香港居民` | Number of Hong Kong residents |
| `Mainland Visitors` | `內地訪客` | Number of Mainland visitors |
| `Other Visitors` | `其他訪客` | Number of other visitors |
| `Total` | `總計` | Total passengers: the sum of the three columns |

- UTF-8 with a byte order mark, CRLF line ends
- **The English file ends every line with a comma**, which makes an empty 8th column. The
  Chinese files have 7 columns and no trailing comma
- Each control point has two rows a day, one per direction. A control point with no traffic
  is still listed, with zeros (seen for Sha Tau Kok and Kai Tak Cruise Terminal)
- There is no row for the whole of Hong Kong: add the `Total` of all control points for one
  direction

### How late the newest day is

The newest date is **yesterday at best, never today**. The file is updated once a day, in the
morning Hong Kong time (the copy holding 8 December had `Last-Modified` 09:41 on 9 December).
Before that update the newest date is the day before yesterday. Read the date from the last
row and state it; check the HTTP `Last-Modified` header (GMT) if in doubt.

### Control point names

Names as written in the file. Match them exactly.

| English file | 中文檔案 | In the file |
|--------------|----------|-------------|
| `Airport` | `機場` | whole period |
| `Express Rail Link West Kowloon` | `高鐵西九龍` | whole period |
| `Lo Wu` | `羅湖` | whole period |
| `Lok Ma Chau Spur Line` | `落馬洲支線` | whole period |
| `Heung Yuen Wai` | `香園圍` | whole period |
| `Hong Kong-Zhuhai-Macao Bridge` | `港珠澳大橋` | whole period |
| `Huanggang` | `皇崗` | from 12-10-2026 |
| `Lok Ma Chau` | `落馬洲` | until 12-10-2026 |
| `Man Kam To` | `文錦渡` | whole period |
| `Sha Tau Kok` | `沙頭角` | whole period |
| `Shenzhen Bay` | `深圳灣` | whole period |
| `China Ferry Terminal` | `中國客運碼頭` | whole period |
| `Harbour Control` | `港口管制` | whole period |
| `Kai Tak Cruise Terminal` | `啟德郵輪碼頭` | whole period |
| `Macao Ferry Terminal` | `港澳客輪碼頭` | from 01-01-2026 in the English file |
| `Macau Ferry Terminal` | `港澳客輪碼頭` | until 31-12-2025 in the English file |
| `Hung Hom` | `紅磡` | until 30-07-2024 |
| `Tuen Mun Ferry Terminal` | `屯門客運碼頭` | until 07-02-2022 |

- **Lok Ma Chau and Huanggang are one road crossing under two names**, the same change as
  `LMC` to `HGP` in the live feed above. On 12-10-2026 both names have rows: add them together
  for that day, and use both names for a comparison that spans the change
- `Lok Ma Chau Spur Line` is the separate rail crossing (`LSC` in the live feed)
- The English spelling changed from `Macau Ferry Terminal` to `Macao Ferry Terminal` on
  1 January 2026; the Chinese name did not change
- The number of rows per day therefore varies with the year (28, 30 or 32)
- The file does not explain the names. `Harbour Control` is listed by the Department as a
  control point with an office at the Central Government Pier; what its counts cover is not
  documented

### Presenting passenger traffic

- Give the date, the control point, the direction and the total, with thousands separators
- Say that the figures are for a past day and name it. For "today" or "now", say the count is
  not published yet and offer the live status feed for the land crossings
- "北上" is `Departure` at the land control points; "返港" is `Arrival`
- For a comparison between years, download once, filter both dates, and mind the name changes

Source: Immigration Department.
[Data specification](https://www.immd.gov.hk/opendata/eng/transport/immigration_clearance/data_specification_for_statistics_on_daily_passenger_traffic.pdf),
[dataset page](https://data.gov.hk/en-data/dataset/hk-immd-set5-statistics-daily-passenger-traffic).
