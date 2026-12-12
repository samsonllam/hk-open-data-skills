# HKO Open Data API Reference

Based on the Hong Kong Observatory Open Data API Documentation (v1.13, September 2025):
<https://data.weather.gov.hk/weatherAPI/doc/HKO_Open_Data_API_Documentation.pdf>

## Endpoints

Base: `https://data.weather.gov.hk/weatherAPI/opendata/weather.php`

All endpoints use GET with query params `dataType` and `lang` (`en` / `tc` / `sc`).

### Current Weather (`rhrread`)
```
?dataType=rhrread&lang=en
```
Returns: rainfall (by district), temperature, humidity, UV index, weather icon, warning messages.

**Response keys**: `rainfall`, `icon`, `iconUpdateTime`, `uvindex`, `updateTime`, `temperature`, `warningMessage`, `mintempFrom00To09`, `rainfallFrom00To12`, `rainfallLastMonth`, `rainfallJanuaryToLastMonth`, `tcmessage`, `humidity`

Optional keys that only appear when relevant: `rainstormReminder`, `specialWxTips`.

- **rainfall.data[]**: `{ unit, place, max, main }` — district rainfall in mm; `main` is `"TRUE"` when the gauge is under maintenance
- **temperature.data[]**: `{ place, value, unit }` — station temperatures in °C
- **humidity.data[]**: `{ unit, value, place }` — relative humidity in %
- **uvindex**: `{ data: [{ place, value, desc }], recordDesc }`, or `""` when there is no reading (e.g. at night)
- **warningMessage**: list of strings, or `""` when there is none
- **tcmessage**: list of strings, or `""` when there is no tropical cyclone

### 9-Day Forecast (`fnd`)
```
?dataType=fnd&lang=en
```
Returns: general weather situation, 9-day forecast, sea temp, soil temp.

**Response keys**: `generalSituation`, `weatherForecast`, `updateTime`, `seaTemp`, `soilTemp`

**weatherForecast[]**: `{ forecastDate, week, forecastWind, forecastWeather, forecastMaxtemp, forecastMintemp, forecastMaxrh, forecastMinrh, ForecastIcon, PSR }`

`forecastDate` is `YYYYMMDD`. The temperature and humidity fields are `{ value, unit }` objects.

### Local Weather Forecast (`flw`)
```
?dataType=flw&lang=en
```
Returns: general situation, TC info, fire danger warning, forecast description, outlook.

**Response keys**: `generalSituation`, `tcInfo`, `fireDangerWarning`, `forecastPeriod`, `forecastDesc`, `outlook`, `updateTime`

### Warning Summary (`warnsum`)
```
?dataType=warnsum&lang=en
```
Returns `{}` when no warning is in force. Otherwise an object keyed by warning statement code:

```json
{
  "WTS": {
    "name": "Thunderstorm Warning",
    "code": "WTS",
    "actionCode": "EXTEND",
    "issueTime": "2020-09-24T11:40:00+08:00",
    "expireTime": "2020-09-24T19:30:00+08:00",
    "updateTime": "2020-09-24T05:00:00+08:00"
  }
}
```

- `actionCode` — `ISSUE`, `REISSUE`, `CANCEL`, `EXTEND` or `UPDATE`
- `type` — present for warnings with levels (e.g. `"Red"`, `"Strong Wind Signal No. 3"`)
- `expireTime` — only present for warnings with an expiry (thunderstorm)

| Key | Warning | `code` values |
|-----|---------|---------------|
| `WTCSGNL` | Tropical Cyclone Warning Signal 熱帶氣旋警告信號 | `TC1`, `TC3`, `TC8NE`, `TC8SE`, `TC8NW`, `TC8SW`, `TC9`, `TC10`, `CANCEL` |
| `WRAIN` | Rainstorm Warning Signal 暴雨警告信號 | `WRAINA` (Amber), `WRAINR` (Red), `WRAINB` (Black) |
| `WTS` | Thunderstorm Warning 雷暴警告 | `WTS` |
| `WHOT` | Very Hot Weather Warning 酷熱天氣警告 | `WHOT` |
| `WCOLD` | Cold Weather Warning 寒冷天氣警告 | `WCOLD` |
| `WFIRE` | Fire Danger Warning 火災危險警告 | `WFIREY` (Yellow), `WFIRER` (Red) |
| `WMSGNL` | Strong Monsoon Signal 強烈季候風信號 | `WMSGNL` |
| `WL` | Landslip Warning 山泥傾瀉警告 | `WL` |
| `WFNTSA` | Special Announcement on Flooding in the Northern New Territories 新界北部水浸特別報告 | `WFNTSA` |
| `WFROST` | Frost Warning 霜凍警告 | `WFROST` |
| `WTMW` | Tsunami Warning 海嘯警告 | `WTMW` |

### Warning Information (`warningInfo`)
```
?dataType=warningInfo&lang=en
```
Returns `{}` when there is none. Otherwise:

```json
{
  "details": [
    {
      "contents": ["The Strong Monsoon Signal was issued at 11:15 a.m."],
      "warningStatementCode": "WMSGNL",
      "updateTime": "2020-09-24T11:15:00+08:00"
    }
  ]
}
```

`subtype` is also present for fire danger, rainstorm and tropical cyclone warnings
(same values as `code` above). `WTCPRE8` (Pre-No. 8 Special Announcement) can appear here.

### Special Weather Tips (`swt`)
```
?dataType=swt&lang=en
```
Returns: `{ swt: [{ desc, updateTime }] }` — `swt` is an empty list when there are no tips.

### Weather Icons
Icon numbers map to conditions:

| Icon | Meaning |
|------|---------|
| 50 | Sunny |
| 51 | Sunny Periods |
| 52 | Sunny Intervals |
| 53 | Sunny Periods with A Few Showers |
| 54 | Sunny Intervals with Showers |
| 60 | Cloudy |
| 61 | Overcast |
| 62 | Light Rain |
| 63 | Rain |
| 64 | Heavy Rain |
| 65 | Thunderstorms |
| 70–75 | Fine (night-time only; the six icons show the moon phase) |
| 76 | Mainly Cloudy (night-time only) |
| 77 | Mainly Fine (night-time only) |
| 80 | Windy |
| 81 | Dry |
| 82 | Humid |
| 83 | Fog |
| 84 | Mist |
| 85 | Haze |
| 90 | Hot |
| 91 | Warm |
| 92 | Cool |
| 93 | Cold |

## Heat Stress at Work Warning

```
https://data.weather.gov.hk/weatherAPI/opendata/hsww.php?lang=en
```

工作暑熱警告, issued by the Labour Department and served from the Observatory host. It is a separate
endpoint with its own specification (Heat Stress at Work Warning API Data Dictionary, v1.0, June
2023): <https://data.weather.gov.hk/weatherAPI/doc/HSWW_API_Documentation.pdf>. It is not one of
the `warnsum` / `warningInfo` codes above. `lang` is `en`, `tc` or `sc`.

Everything in this section except the empty response comes from that specification and from the
Labour Department's guidance notes. Only `{}` has been seen live (December 2026), and the
DATA.GOV.HK historical archive holds no copies of this URL.

The response is `{}` when no warning is in force and from 60 minutes after a cancellation.
Otherwise it is `{ "hsww": { … } }`:

| Field | Meaning |
|-------|---------|
| `desc` | Description of the warning, a string |
| `warningLevel` | `AMBER`, `RED` or `BLACK`; an empty string in the cancellation example |
| `actionCode` | `ISSUE` or `CANCEL` |
| `effectiveTime` | Effective time, `YYYY-MM-DDThh:mm:ss+08:00` |
| `issueTime` | Issue time, same format |

The two examples in the specification, which it marks as samples and "NOT real data":

```json
{
  "hsww": {
    "desc": "A reminder from the Labour Department: Amber Heat Stress at Work Warning is in effect today at 11:00 am, indicating that the heat stress in some work environments is high. Please take appropriate heat preventive measures.",
    "warningLevel": "AMBER",
    "actionCode": "ISSUE",
    "effectiveTime": "2020-05-15T11:00:00+08:00",
    "issueTime": "2020-05-15T10:55:00+08:00"
  }
}
```

```json
{
  "hsww": {
    "desc": "A reminder from the Labour Department: The Heat Stress at Work Warning has been cancelled today at 2:40 pm.",
    "warningLevel": "",
    "actionCode": "CANCEL",
    "effectiveTime": "2020-05-15T14:40:00+08:00",
    "issueTime": "2020-05-15T14:35:00+08:00"
  }
}
```

The levels, from the Labour Department's Guidance Notes on Prevention of Heat Stroke at Work
(second edition, April 2024):

| `warningLevel` | 級別 | Hong Kong Heat Index | Heat stress in certain work environments |
|----------------|------|----------------------|------------------------------------------|
| `AMBER` | 黃色工作暑熱警告 | 30 to below 32 | high 頗高 |
| `RED` | 紅色工作暑熱警告 | 32 to below 34 | very high 甚高 |
| `BLACK` | 黑色工作暑熱警告 | 34 or above | extremely high 極高 |

The index in the table is the one measured at King's Park, but the level cannot be worked out
from it. The guidance notes say the Labour Department also issues the matching warning when other
stations show that level over many places, issues Amber whenever the Observatory's "Extremely Hot
Weather" special alert is in force even if the index is below 30, and raises the level by one when
measured temperatures over many places reach 35 °C or above. They also say the warning is updated
every hour while it is in force. The API specification has no action code for an update and does
not say how a change of level appears.

The guidance notes, with the recommended rest breaks for each level:
<https://www.labour.gov.hk/common/public/oh/Heat_Stress_GN_en.pdf> (English),
<https://www.labour.gov.hk/common/public/oh/Heat_Stress_GN_tc.pdf> (中文).

## Astronomical, Tide, Climate and Regional Data

Base: `https://data.weather.gov.hk/weatherAPI/opendata/opendata.php`

| dataType | Data | Required params | Optional params |
|----------|------|-----------------|-----------------|
| `SRS` | Sunrise, sun transit, sunset | `year`, `rformat=json` | `month`, `day` |
| `MRS` | Moonrise, moon transit, moonset | `year`, `rformat=json` | `month`, `day` |
| `HLT` | Predicted times and heights of high and low tides | `station`, `year`, `rformat=json` | `month`, `day` |
| `HHOT` | Predicted hourly tide heights | `station`, `year`, `rformat=json` | `month`, `day`, `hour` |
| `LHL` | Cloud-to-ground and cloud-to-cloud lightning count in the last clock hour | `lang`, `rformat=json` | |
| `LTMV` | Latest 10-minute mean visibility | `lang`, `rformat=json` | |
| `CLMTEMP` | Daily mean temperature | `station`, `rformat=json` | `year`, `month` |
| `CLMMAXT` | Daily maximum temperature | `station`, `rformat=json` | `year`, `month` |
| `CLMMINT` | Daily minimum temperature | `station`, `rformat=json` | `year`, `month` |

`station=HKO` is the Observatory headquarters, with records from 1884. Tide `station` codes
(`QUB`, `TPK`, `TAO`…) are a different list: see the tide station table in `SKILL.md`.

Without `rformat=json` these return CSV. A request with a missing or invalid parameter gets
HTTP 200 and the text `Please include valid parameters in API request…`, not JSON and not an
HTTP error.

## Rainfall in the Past Hour by Station
```
https://data.weather.gov.hk/weatherAPI/opendata/hourlyRainfall.php?lang=en
```
Returns `{ obsTime, hourlyRainfall: [{ automaticWeatherStation, automaticWeatherStationID, value, unit }] }`.
`value` is a whole number of millimetres as text, or `M` when the station is under maintenance.

## CSV Files Outside the API

These are static files refreshed on a schedule. They have no JSON form.

| File | Data | Languages |
|------|------|-----------|
| `https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_1min_temperature.csv` | Air temperature by station | add `_uc` or `_sc` before `.csv` |
| `https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_since_midnight_maxmin.csv` | Maximum and minimum since midnight by station | same |
| `https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_1min_humidity.csv` | Relative humidity by station | same |
| `https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_10min_wind.csv` | Wind direction, mean speed and gust by station | same |
| `https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/recent10_10min_hkhi.csv` | Hong Kong Heat Index, last 10 minutes by station | same |
| `https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/recent10_60min_wbgt.csv` | Wet Bulb Globe Temperature, last 10 minutes by station | same |
| `https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_15min_uvindex.csv` | 15-minute mean UV index, 7:00 a.m. to 6:00 p.m. | same |
| `https://data.weather.gov.hk/weatherAPI/hko_data/tide/ALL_en.csv` | Latest measured tide height, Observatory stations | `ALL_tc.csv`, `ALL_sc.csv` |
| `https://tide1.hydro.gov.hk/hotide/OpenData/All_en.csv` | Latest measured tide height, Marine Department stations | `All_tc.csv`, `All_sc.csv` |

Column names, missing-value markers and the other parsing rules are in `SKILL.md`. Station names
are in [stations.md](stations.md).

## Lunar Date
```
https://data.weather.gov.hk/weatherAPI/opendata/lunardate.php?date=YYYYMMDD
```
Returns `{ LunarYear, LunarDate }` in Chinese.

## Earthquake API
```
https://data.weather.gov.hk/weatherAPI/opendata/earthquake.php?dataType=qem&lang=en
```
Returns the latest quick earthquake message: `{ lat, lon, mag, region, ptime, updateTime }`.

## Language Codes
- `en` — English
- `tc` — Traditional Chinese (繁體中文)
- `sc` — Simplified Chinese (简体中文)

## Usage Notes
- No API key required
- No documented rate limits (be reasonable, cache responses)
- Data updates roughly every 10–60 minutes depending on type (the tide files every 5 or 10 minutes)
