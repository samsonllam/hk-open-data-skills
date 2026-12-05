---
name: hk-weather
description: Query real-time Hong Kong weather data from the Hong Kong Observatory (HKO) API. Use when the user asks about Hong Kong weather, temperature, rainfall, humidity, forecasts, typhoon signals, rainstorm warnings, weather warnings, UV index, sunrise or sunset times, the lunar calendar date, or any weather-related question specific to Hong Kong. Also triggers for questions about whether to bring an umbrella, what to wear, or outdoor activity planning in HK.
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

## Presentation Guidelines

- Show temperature range (min–max) when available
- Mention rainfall if > 0mm in any district
- Always mention active warnings prominently (typhoon and rainstorm signals are critical in HK)
- For forecasts, group by date and show weather + temp range
- Use weather emoji: ☀️ 🌤️ ⛅ 🌥️ ☁️ 🌧️ ⛈️ 🌪️ as appropriate
- For Chinese responses, use 繁體中文 (match HK style)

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

See [references/api-endpoints.md](references/api-endpoints.md) for complete endpoint documentation, warning codes, and weather icon mappings.
