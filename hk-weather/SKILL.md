---
name: hk-weather
description: Query real-time Hong Kong weather data from the Hong Kong Observatory (HKO) open data. Use when the user asks about Hong Kong weather, temperature, rainfall, humidity, forecasts, typhoon signals, rainstorm warnings, weather warnings, UV index, sunrise or sunset times, the lunar calendar date, or any weather-related question specific to Hong Kong. Also use for readings at a named station or district: which area is hottest or coldest now (邊區最熱 / 邊度最凍), wind speed and gusts at a place (風大唔大), humidity, the Hong Kong Heat Index (暑熱指數), hourly rainfall by station, visibility (能見度) and lightning counts by region in the past hour (閃電 / 行雷); and for tides: predicted high and low tide times and heights, hourly tide heights and the latest measured sea level at Hong Kong tide stations (潮汐 / 潮漲 / 潮退 / 水位); and for the Labour Department's Heat Stress at Work Warning (工作暑熱警告 / 黃色、紅色、黑色工作暑熱警告). Also triggers for questions about whether to bring an umbrella, what to wear, or outdoor activity planning in HK.
license: MIT
---

# HK Weather Skill

Query Hong Kong weather using the official HK Observatory (天文台) Open Data API. No API key needed.

## API Base

```
https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType={TYPE}&lang={LANG}
```

Languages: `en` (English), `tc` (繁體中文), `sc` (简体中文). Default to the user's language.

## Quick Reference

| Query | dataType | What you get |
|-------|----------|-------------|
| Current conditions | `rhrread` | Temperature, humidity, rainfall by district, UV, warnings |
| 9-day forecast | `fnd` | Daily forecast with min/max temp, weather, wind |
| Today's forecast | `flw` | General situation, forecast description, outlook |
| Active warnings | `warnsum` | Warnings in force (empty `{}` = none) |
| Warning details | `warningInfo` | Full warning text (empty `{}` = none) |
| Special tips | `swt` | Special weather tips from HKO |

Other sources in this skill, each with its own URL (sections below):

| Query | Source | What you get |
|-------|--------|-------------|
| Which station is hottest, wind, humidity, heat index | regional weather CSV files | One row per station, every 10 minutes |
| Lightning in the past hour | `opendata.php?dataType=LHL` | Counts by region |
| Rain at one station | `hourlyRainfall.php` | Past-hour rainfall at each automatic station |
| Visibility | `opendata.php?dataType=LTMV` | 10-minute mean visibility at a few stations |
| High and low tide times, tide height by hour | `opendata.php?dataType=HLT` / `HHOT` | Predictions by tide station |
| Sea level now | tide CSV files | Latest measured height at each tide station |
| Heat Stress at Work Warning 工作暑熱警告 | `hsww.php` | Labour Department warning level (Amber, Red, Black), or `{}` |

For earthquake data: `https://data.weather.gov.hk/weatherAPI/opendata/earthquake.php?dataType=qem&lang=en`

## How to Query

1. Use `curl` to call the appropriate endpoint
2. Parse the JSON response
3. Present relevant info to the user in a readable format

### Example: Current Weather

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=rhrread&lang=en"
```

Key fields in response:
- `temperature.data[]` → `{ place, value, unit }` (station temperatures)
- `humidity.data[]` → `{ place, value, unit }` (humidity %, HK Observatory only)
- `rainfall.data[]` → `{ place, max, unit, main }` (district rainfall in mm over the past hour)
- `uvindex` → `{ data: [{ place, value, desc }], recordDesc }` in daytime, **or an empty string `""`**
  at night and when there is no reading. Check the type before reading `.data`
- `icon[]` → weather condition icon numbers (see the reference file)
- `warningMessage` → list of active warning texts, or `""` when there are none
- `updateTime` → ISO 8601 time of the report

### Example: 9-Day Forecast

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=fnd&lang=en"
```

Key fields:
- `weatherForecast[]` → `{ forecastDate, week, forecastWeather, forecastMaxtemp, forecastMintemp, forecastMaxrh, forecastMinrh, forecastWind, ForecastIcon, PSR }`
  - `forecastDate` is `YYYYMMDD`; `forecastMaxtemp` / `forecastMintemp` are `{ value, unit }`
  - `PSR` is the probability of significant rain ("Low", "Medium", "High"…)
- `generalSituation` → overall weather description

Find a day by its `forecastDate`. Do not assume the first entry is tomorrow: depending on
the time of the last update it can be today.

### Example: Active Warnings

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=warnsum&lang=en"
```

`{}` when nothing is in force. Otherwise one entry per warning, keyed by warning code:

```json
{
  "WTCSGNL": {
    "name": "Tropical Cyclone Warning Signal",
    "code": "TC3",
    "type": "Strong Wind Signal No. 3",
    "actionCode": "ISSUE",
    "issueTime": "2020-09-24T11:15:00+08:00",
    "updateTime": "2020-09-24T11:15:00+08:00"
  }
}
```

`actionCode: "CANCEL"` means the warning has just been cancelled, so do not report it as
in force. See [references/api-endpoints.md](references/api-endpoints.md) for all warning codes.

### Heat Stress at Work Warning 工作暑熱警告

Issued by the Labour Department (勞工處) for people who work outdoors or indoors without air
conditioning. The Observatory host serves it, but it is **not** in `warnsum` or `warningInfo`
(their code lists in the HKO specification do not include it). Call it separately:

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/hsww.php?lang=en"
```

`{}` when no warning is in force. Otherwise one object, `hsww`:

`{ "hsww": { "desc": "A reminder from the Labour Department: Amber Heat Stress at Work Warning is in effect today at 11:00 am, …", "warningLevel": "AMBER", "actionCode": "ISSUE", "effectiveTime": "2020-05-15T11:00:00+08:00", "issueTime": "2020-05-15T10:55:00+08:00" } }`

- `warningLevel` — `AMBER` 黃色, `RED` 紅色 or `BLACK` 黑色: heat stress in some work environments is
  high, very high or extremely high. An empty string in a cancellation
- `actionCode` — `ISSUE` or `CANCEL`. **A cancelled warning stays in the response for 60 minutes**
  with `"actionCode": "CANCEL"`, so read `actionCode` before saying a warning is in force
- `desc` — the message in the language of `lang` (`en`, `tc`, `sc`). A missing or unknown `lang`
  is answered as English with HTTP 200 (seen in the file name of the response header)
- `effectiveTime`, `issueTime` — ISO 8601 with `+08:00`. Quote `effectiveTime`
- **Only `{}` has been seen live**: it was checked in December, and the DATA.GOV.HK archive keeps no
  past copies of this URL. The `hsww` object, its fields and its values come from the specification,
  whose examples are marked "NOT real data". The Chinese `desc` text was not seen
- **It is not the Hong Kong Heat Index** (暑熱指數, in the regional files below). The index is a
  reading published every 10 minutes all year; the warning is the Labour Department's decision
  based on it. Never work out a level from the index: read it here. Thresholds and both examples:
  [references/api-endpoints.md](references/api-endpoints.md#heat-stress-at-work-warning)

## Presentation Guidelines

- Show temperature range (min–max) when available
- Mention rainfall if > 0mm in any district
- Always mention active warnings prominently (typhoon and rainstorm signals are critical in HK)
- For forecasts, group by date and show weather + temp range
- Use weather emoji: ☀️ 🌤️ ⛅ 🌥️ ☁️ 🌧️ ⛈️ 🌪️ as appropriate
- For Chinese responses, use 繁體中文 (match HK style)
- For station readings give the station name and the time of the reading, and say when the
  nearest station stands in for the user's place
- For tides give the time as `HH:MM`, the height in metres, and say "high" or "low" for each one.
  Name the station and say the times are predictions

## Regional Readings by Station 分區天氣

`rhrread` has station temperatures and one humidity value. For wind, humidity at other
stations, maximum and minimum since midnight, and heat stress readings, the Observatory
publishes small CSV files (about 1 to 3 KB each). They are files, not part of the JSON API:

```
https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/{FILE}{SUFFIX}.csv
```

`{SUFFIX}` is empty for English, `_uc` for 繁體中文 and `_sc` for 简体中文 (not `_tc`).

| `{FILE}` | Columns after `Date time` and `Automatic Weather Station` | Unit |
|----------|-----------------------------------------------------------|------|
| `latest_1min_temperature` | `Air Temperature(degree Celsius)` — latest 1-minute mean | °C |
| `latest_since_midnight_maxmin` | `Maximum Air Temperature Since Midnight(degree Celsius)`, `Minimum Air Temperature Since Midnight(degree Celsius)` | °C |
| `latest_1min_humidity` | `Relative Humidity(percent)` — latest 1-minute mean | % |
| `latest_10min_wind` | `10-Minute Mean Wind Direction(Compass points)`, `10-Minute Mean Speed(km/hour)`, `10-Minute Maximum Gust(km/hour)` | km/h |
| `recent10_10min_hkhi` | `10 minute mean Hong Kong Heat Index` 香港暑熱指數 | index, no unit |
| `recent10_60min_wbgt` | `60-minute mean Wet Bulb Globe Temperature (WBGT)` 濕球黑球溫度 | °C |
| `latest_15min_uvindex` | no station column: `Date time`, `past 15-minute mean UV Index` | UV index |

All are refreshed every 10 minutes, except the UV file (every 15 minutes, 7:00 a.m. to 6:00 p.m. only).
All readings are provisional.

```bash
# Wind at every station 各站風向風速
curl -s "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_10min_wind.csv"
# 繁體中文
curl -s "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_10min_wind_uc.csv"
```

```
Date time,Automatic Weather Station,10-Minute Mean Wind Direction(Compass points),10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)
202612091700,Central Pier,West,14,18
202612091700,Cheung Chau,North,21,30
202612091700,Wetland Park,Calm, ,0
```

Rank stations, for example the five warmest now (邊區最熱):

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_1min_temperature.csv" | python3 -c "
import csv, sys
rows = list(csv.reader(sys.stdin))[1:]
ok = [r for r in rows if len(r) == 3 and r[2] != 'N/A']
for when, station, value in sorted(ok, key=lambda r: -float(r[2]))[:5]:
    print(value, station, when)
"
```

What to know before parsing:

- **`Date time` is `YYYYMMDDHHMM` in Hong Kong time**, with no separator and no offset. Each file has
  its own time: in one fetch the wind file read `202612091700` and the temperature file
  `202612091650`. Show the time of the file you used
- **No reading is the text `N/A`** in every value column of that station's row. The station stays in
  the file. Skip it; never read it as zero
- **The max/min file breaks its own layout for a station with no data**: the row is
  `202612081130,Cheung Chau,N/A /`, three fields instead of four. A value can also carry a
  trailing `*` (`24.2*`), which means it was derived from an incomplete data set. Strip the `*`
  and say the figure may be incomplete
- **Wind direction** is one of `North`, `Northeast`, `East`, `Southeast`, `South`, `Southwest`,
  `West`, `Northwest`, or `Calm` (無風) or `Variable` (風向不定). In a calm row the speed field is a
  single space (`Calm, ,0`). Archived copies up to 1 November 2026 wrote `Calm,Calm,0,` with an
  extra empty field instead, so read fields by position and treat a non-numeric speed as calm.
  Gust is the highest gust in the same 10 minutes
- **The heat index and WBGT files hold 10 rows per station**, one for each of the last 10 minutes.
  Take the rows with the greatest `Date time`
- **The UV file has one data row.** It is only updated from 7:00 a.m. to 6:00 p.m.; outside those
  hours it still holds the last row of the day (the copy archived at 00:00 on 8 December 2026
  read `202612071800,0.0`). Check the date before quoting it. The value is text such as `0.3`
  or `7`, and it gives the number only: for the exposure wording use `uvindex` in `rhrread`
- **Encoding**: UTF-8. The English files have no byte order mark; the `_uc` and `_sc` files start
  with one, so decode with `utf-8-sig`. The Chinese header of the UV file is `日期 時間` with a
  space, the others `日期時間`: read columns by position
- **Stations have names, not codes, and the list differs by file.** Wind comes from a different
  set of stations than temperature, humidity from fewer, heat index and WBGT from a short list
  of their own. 天文台 is `HK Observatory` in the temperature file and `Hong Kong Observatory` in
  the heat index file, and similar names are not interchangeable (the wind file has `Kai Tak` 啟德,
  the temperature file `Kai Tak Runway Park` 啟德跑道公園). See
  [references/stations.md](references/stations.md) for every name in English and Chinese and
  which file has it. If the user's place is not a station, pick the nearest listed one and say
  which station you used

**Hong Kong Heat Index (HKHI).** The Observatory computes it from the natural wet bulb, globe and
dry bulb temperatures (0.80 Tnw + 0.05 Tg + 0.15 Ta) and advises that "the public should take
appropriate precautions when the index at King's Park reaches around 30 or above". The data
dictionary gives no other scale, so do not invent risk bands. The WBGT dictionary gives the unit
(°C) and no thresholds. The heat stress stations undergo brief maintenance every few weeks
and their data can pause then. Whether a 工作暑熱警告 is in force is a different question: see
[Heat Stress at Work Warning](#heat-stress-at-work-warning-工作暑熱警告).

### Lightning in the Past Hour 閃電次數

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=LHL&lang=en&rformat=json"
```

```json
{
  "fields": ["DateTime", "Type", "Region", "lightning count"],
  "data": [
    ["202612091600-202612091659", "Cloud-to-ground", "New Territories West", "0"],
    ["202612091600-202612091659", "Cloud-to-ground", "Hong Kong territory", "0"],
    ["202612091600-202612091659", "Cloud-to-cloud", "Hong Kong territory", "0"]
  ]
}
```

- `DateTime` — the clock hour counted, `YYYYMMDDHHMM-YYYYMMDDHHMM` in Hong Kong time. It is the
  last complete hour, not the last 60 minutes, and is updated hourly
- `Type` — `Cloud-to-ground` 雲對地 or `Cloud-to-cloud` 雲間
- `Region` — cloud-to-ground counts for `New Territories West` 新界西, `New Territories East` 新界東,
  `Hong Kong Island and Kowloon` 港島及九龍, `Lantau` 大嶼山 and the total `Hong Kong territory` 香港境內.
  Cloud-to-cloud is given for `Hong Kong territory` only
- `lightning count` — a number as text. Provisional
- `lang` is **required** here (`en`, `tc`, `sc`). With `lang=tc` the `fields` and the type and region
  texts are Chinese. `rformat=csv` gives the same table as CSV (and is the default)
- It cannot tell where in a region the strokes were, or whether a storm is approaching. For
  that use the thunderstorm warning (`WTS`) in `warnsum`

### Rainfall in the Past Hour by Station 各站過去一小時雨量

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/hourlyRainfall.php?lang=en"
```

```json
{
  "obsTime": "2026-12-09T16:45:00+08:00",
  "hourlyRainfall": [
    { "automaticWeatherStation": "Lau Fau Shan", "automaticWeatherStationID": "RF001", "value": "0", "unit": "mm" },
    { "automaticWeatherStation": "Shui Pin Wai", "automaticWeatherStationID": "N12", "value": "M", "unit": "mm" }
  ]
}
```

- `obsTime` — end of the 1-hour period, ISO 8601 with `+08:00`. Updated every 15 minutes, with a
  lag: at 17:10 the latest `obsTime` was 16:45
- `value` — rainfall in the hour ending at `obsTime`, a whole number of millimetres **as text**, or
  **`M`** when the station is under maintenance and has no data. Skip `M`; it is not zero
- `automaticWeatherStationID` — stable ID (`RF001`, `N12`, `K02`, `H17`…), the same in every
  language. Station names follow `lang` (`en`, `tc`, `sc`; English when omitted). The full list
  is in [references/stations.md](references/stations.md). `King’s Park` is spelled with a curly
  apostrophe here and a straight one in the CSV files
- Provisional, with limited validation. The `Hong Kong Observatory` figure here comes from the
  automatic station and can differ from the official Observatory rainfall in other bulletins
- `rhrread` gives rainfall by district; this gives it by station. Use this one for "is it
  raining in Sai Kung now"

### Visibility 能見度

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=LTMV&lang=en&rformat=json"
```

`{ "fields": ["Date time", "Automatic Weather Station", "10 minute mean visibility"], "data": [["202612091700", "Central", "14 km"], ...] }`

The value is text with its unit (`14 km`; `14 公里` with `lang=tc`). Do not assume the unit is
always kilometres: read it from the text. `lang` is required. With `lang=tc` or `sc` the first
entry of `fields` starts with a stray byte order mark character, so read `data` by position.
Only a few stations report (see the reference file).

## Tides 潮汐

Tide heights everywhere in this section are in **metres above Chart Datum** (海圖基準面), which is
0.146 m below the Hong Kong Principal Datum (香港主水平基準). Times are Hong Kong time.

### Predicted High and Low Tides 潮漲潮退時間

```bash
# One day at one station (Quarry Bay, today)
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=HLT&station=QUB&year=$(TZ=Asia/Hong_Kong date +%Y)&month=$(TZ=Asia/Hong_Kong date +%m)&day=$(TZ=Asia/Hong_Kong date +%d)&rformat=json"
```

```json
{
  "fields": ["Month", "Date", "Time", "Height(m)", "Time", "Height(m)", "Time", "Height(m)", "Time", "Height(m)"],
  "data": [["12", "09", "0358", "0.64", "1102", "1.55", "1400", "1.41", "2048", "2.52"]]
}
```

- Parameters: `station` (code from the table below, upper case) and `year` are required.
  `month` needs `year`; `day` needs `year` and `month`. Leave out `day` for a month, or `month`
  too for the whole year (about 23 KB). `01` and `1` both work
- Each row is `[month, day]` followed by up to four `time, height` pairs in time order
- **Time is `HHMM` with no colon** (`0358` is 3:58 a.m.)
- **The row does not say which tide is high and which is low.** They alternate: compare each
  height with its neighbour. In the example 03:58 (0.64 m) is low, 11:02 (1.55 m) high,
  14:00 (1.41 m) low and 20:48 (2.52 m) high
- **A day has one to four tides.** The unused pairs are empty strings:
  `["12", "04", "0607", "1.76", "1122", "1.16", "1839", "2.12", "", ""]`. A day with a single tide
  cannot be labelled from its own row, so fetch the month and compare across days (code below)
- A height can be negative (below Chart Datum), e.g. `-0.12`
- `rformat=json` must be given: the default is CSV (with a byte order mark). `lang` has no effect
- **Errors are not HTTP errors.** A wrong station code, a lower-case code, a missing `year` or a
  year that is not published returns HTTP 200 with the text `Please include valid parameters in
  API request…` instead of JSON. A date that does not exist (30 February) returns `"data": []`
- Years: in December 2026 Quarry Bay was served for 2001 to 2028, so next year is available
  ahead of time. The year range in the API documentation (2022 to 2024) is out of date

Label every tide of the month as high or low, then pick the day you need:

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=HLT&station=QUB&year=$(TZ=Asia/Hong_Kong date +%Y)&month=$(TZ=Asia/Hong_Kong date +%m)&rformat=json" | python3 -c "
import json, sys
tides = []
for row in json.load(sys.stdin)['data']:
    for i in range(2, 10, 2):
        if row[i]:
            tides.append((row[0], row[1], row[i][:2] + ':' + row[i][2:], float(row[i + 1])))
for n, (month, day, time, height) in enumerate(tides):
    other = tides[n - 1] if n else tides[1]
    print(month, day, time, height, 'high' if height > other[3] else 'low')
"
```

### Predicted Height by Hour 每小時潮汐高度

```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=HHOT&station=QUB&year=$(TZ=Asia/Hong_Kong date +%Y)&month=$(TZ=Asia/Hong_Kong date +%m)&day=$(TZ=Asia/Hong_Kong date +%d)&rformat=json"
```

```json
{
  "fields": ["MM", "DD", "01", "02", "03", "…", "24"],
  "data": [["12", "09", "1.32", "0.96", "0.71", "…", "1.94"]]
}
```

Same parameters as `HLT`, plus `hour` (`1` to `24`, needs `year`, `month` and `day`), which
returns a single column: `{"fields":["MM","DD","18"],"data":[["12","09","2.25"]]}`. Column `01`
is the height at 01:00 and `24` is 24:00, the midnight that ends the day. The start of the day
(00:00) is column `24` of the previous day. A whole year is about 66 KB.

### Tide Stations 潮汐站

| Code | Station | 潮汐站 | Latest measured height in |
|------|---------|--------|---------------------------|
| `CCH` | Cheung Chau | 長洲 | Marine Department file |
| `CLK` | Chek Lap Kok (E) | 赤鱲角(東) | - |
| `CMW` | Chi Ma Wan | 芝麻灣 | - |
| `KCT` | Kwai Chung | 葵涌 | Marine Department file |
| `KLW` | Ko Lau Wan | 高流灣 | Marine Department file |
| `LOP` | Lok On Pai | 樂安排 | - |
| `MWC` | Ma Wan | 馬灣 | Marine Department file |
| `PT1` | Po Toi | 蒲台 | - |
| `QUB` | Quarry Bay | 鰂魚涌 | Observatory file |
| `SPW` | Shek Pik | 石壁 | Observatory file |
| `TAO` | Tai O | 大澳 | Observatory file |
| `TBT` | Tsim Bei Tsui | 尖鼻咀 | Observatory file |
| `TMW` | Tai Miu Wan | 大廟灣 | Observatory file |
| `TPK` | Tai Po Kau | 大埔滘 | Observatory file |
| `WAG` | Waglan Island | 橫瀾島 | Observatory file |

- The Chi Ma Wan station closed in 1997 and the Lok On Pai station in 1999. The Observatory warns
  that their predictions may have large errors: pass that warning on
- `PT1` is not in the API documentation. It is listed on the dataset page and is served from 2026
- There is no station for every bay. Use the nearest one and name it

### Latest Measured Tide 即時潮汐高度

Two files, from two departments, covering different stations:

```bash
# Hong Kong Observatory, every 5 minutes (_en, _tc or _sc)
curl -s "https://data.weather.gov.hk/weatherAPI/hko_data/tide/ALL_en.csv"
# Marine Department, every 10 minutes (_en, _tc or _sc)
curl -s "https://tide1.hydro.gov.hk/hotide/OpenData/All_en.csv"
```

```
Tide Station,Date,Time,Height(m)
Quarry Bay,2026-12-09,17:00,1.87
Waglan Island,2026-12-09,17:00,----
```

- Columns: station name, `YYYY-MM-DD`, `HH:MM`, height in metres above Chart Datum
- **No reading is a run of hyphens** (`----` in the Observatory file; both layout documents say
  `---`, so accept any number of hyphens). Waglan Island showed `----` in every archived copy
  sampled from February to December 2026, so expect no measured height there
- The Marine Department header is `Tide Station, Date, Time, Height(m) ` with spaces after the
  commas and at the end, so a CSV reader keyed by header name fails on it. Read by position
- The Marine Department file also has `Sha Kiu Tau` 沙橋頭, which has no prediction code
- Encoding: UTF-8. The Observatory files and the Marine Department's Chinese files start with a
  byte order mark; the Marine Department's English file does not
- Stations are named, not coded, and use the names in the table above (the Chinese files use
  the 潮汐站 column)
- **Measured and predicted heights differ.** `HLT` and `HHOT` are astronomical predictions; the
  measured level also moves with wind and air pressure, and far more in a storm surge. Quote
  both when the user asks how high the water is now, and never present a prediction as a measurement

## Sunrise / Sunset / Moonrise
```bash
# Sunrise & sunset for a whole year (use the year you need)
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=SRS&lang=en&rformat=json&year=$(date +%Y)"
# Moonrise & moonset for a whole year
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=MRS&lang=en&rformat=json&year=$(date +%Y)"
```
Response: `{ fields: ["YYYY-MM-DD","RISE","TRAN.","SET"], data: [["2026-02-17","06:54","12:37","18:21"], ...] }`

Times are Hong Kong time. Add `&month=2&day=17` to get one day only.

## Lunar Calendar
```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/lunardate.php?date=$(date +%Y%m%d)"
```
Response: `{ "LunarYear": "丙午年，馬", "LunarDate": "正月初一" }` (for 2026-02-17)

Date format: `YYYYMMDD`. Useful for Chinese festivals and traditional calendar queries.

## Historical Climate Data
```bash
# Daily mean temperature at the Observatory since 1884
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=CLMTEMP&lang=en&rformat=json&station=HKO"
# Daily maximum / minimum temperature
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=CLMMAXT&lang=en&rformat=json&station=HKO"
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=CLMMINT&lang=en&rformat=json&station=HKO"
```
Response: `{ type, fields, legend, data: [["1884","3","1","***",""], ["2026","10","31","26.7","C"], ...] }`

Each row is `[year, month, day, value, completeness]`. `***` means no data; completeness
`C` means a complete day of observations. These files are large (about 50,000 rows, 1.4 MB),
so add `&year=2025` or `&year=2025&month=7` to fetch only what you need. The newest
rows lag the present by a month or two.

## Full API Details

See [references/api-endpoints.md](references/api-endpoints.md) for complete endpoint documentation, warning codes, and weather icon mappings,
and [references/stations.md](references/stations.md) for station and region names.

Sources: Hong Kong Observatory, with the Marine Department for its tide file. Specifications:
[HKO Open Data API Documentation](https://data.weather.gov.hk/weatherAPI/doc/HKO_Open_Data_API_Documentation.pdf)
(`HLT`, `HHOT`, `LHL`, `LTMV`, `hourlyRainfall.php`), the file layouts for
[high and low tides](https://data.weather.gov.hk/weatherAPI/hko_data/tide/File_layout_for_predicted_highlow_tides_en.pdf),
[hourly tide heights](https://data.weather.gov.hk/weatherAPI/hko_data/tide/File_layout_for_predicted_tides_en.pdf),
the [Observatory's latest tides](https://data.weather.gov.hk/weatherAPI/hko_data/tide/File_layout_for_latest_tides_en.pdf) and the
[Marine Department's latest tides](https://www.hydro.gov.hk/datagovhk/Latest_Tide_Information_EN.pdf), and for the regional files
[temperature](https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/HKO_open_data_temperature_Documentation.pdf),
[maximum and minimum](https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/HKO_open_data_max_min_temperatue_Documentation.pdf),
[humidity](https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/HKO_open_data_humidity_Documentation.pdf),
[wind](https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/HKO_open_data_10min_wind_Documentation.pdf),
[heat index](https://data.weather.gov.hk/weatherAPI/doc/data_dictionary_hkhi.pdf),
[WBGT](https://data.weather.gov.hk/weatherAPI/doc/data_dictionary_wbgt.pdf) and
[UV index](https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/HKO_open_data_15min_uvindex_Documentation.pdf).
The heat index formula and advice are from the Observatory's
[Hong Kong Heat Index page](https://www.hko.gov.hk/en/wxinfo/ts/display_element_hkhi.htm).
Heat Stress at Work Warning: Labour Department,
[API data dictionary](https://data.weather.gov.hk/weatherAPI/doc/HSWW_API_Documentation.pdf).
