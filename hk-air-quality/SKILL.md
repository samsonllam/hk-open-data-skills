---
name: hk-air-quality
description: Query Hong Kong air quality from the Environmental Protection Department - the Air Quality Health Index (AQHI) and health risk level at each general and roadside monitoring station, the past 24 hours of AQHI, pollutant concentrations (PM2.5, PM10, NO2, O3, SO2, CO) and the AQHI forecast. Use when the user asks about air quality or air pollution in Hong Kong or in a district, the AQHI, PM2.5 levels, whether it is suitable to exercise or run outdoors, or 空氣質素 / 空氣污染 / 空氣質素健康指數 questions.
license: MIT
---

# HK Air Quality Skill

Air Quality Health Index (AQHI 空氣質素健康指數) and pollutant readings from the Environmental
Protection Department (EPD 環境保護署). No API key needed.

## Data Sources

| What | URL | Size |
|------|-----|------|
| Current AQHI and health risk at every station | `https://www.aqhi.gov.hk/epd/ddata/html/out/aqhi_ind_rss_Eng.xml` | small |
| AQHI of the past 24 hours at every station | `https://www.aqhi.gov.hk/epd/ddata/html/out/24aqhi_Eng.xml` | about 60 KB |
| Pollutant concentrations of the past 24 hours | `https://www.aqhi.gov.hk/epd/ddata/html/out/24pc_Eng.xml` | about 100 KB |
| Forecast health risk, general and roadside | `https://static.data.gov.hk/opendata/dataset/aqhi/aqhi-forecast.json` | small |

For Traditional Chinese replace `_Eng` with `_ChT`, for Simplified Chinese with `_ChS`
(the three EPD files only). The EPD files are refreshed every hour and stamp each reading at
half past the hour. A reading is published about 20 minutes before the time it is stamped
with, so the newest time can be a few minutes ahead of the clock.

## Current AQHI

```bash
curl -s "https://www.aqhi.gov.hk/epd/ddata/html/out/aqhi_ind_rss_Eng.xml"
```

RSS 2.0, one `<item>` per station:

```xml
<item>
  <title>Mong Kok</title>
  <pubDate>Tue, 08 Dec 2026 03:30:00 +0800</pubDate>
  <description><![CDATA[Mong Kok - Roadside Stations: 2 Low - Tue, 08 Dec 2026 03:30]]></description>
</item>
```

- `title` — station name
- `pubDate` — when the reading was published, with `+0800` offset
- `description` — `{station} - {station type}: {AQHI} {health risk} - {time}`. The AQHI and the
  health risk are only here, so split this string

```bash
curl -s "https://www.aqhi.gov.hk/epd/ddata/html/out/aqhi_ind_rss_Eng.xml" | python3 -c "
import re, sys
body = sys.stdin.buffer.read().decode('utf-8')
for item in re.findall(r'<item>(.*?)</item>', body, flags=re.S):
    desc = re.search(r'<description><!\[CDATA\[(.*?)\]\]>', item, flags=re.S).group(1)
    when = re.search(r'<pubDate>(.*?)</pubDate>', item).group(1)
    m = re.match(r'(.+?) - (.+?): (\S+) (.+?) - ', desc)
    station, kind, aqhi, risk = m.groups()
    print(f'{station:16} {kind:18} AQHI {aqhi:3} {risk:10} {when}')
"
```

In the Chinese files the description reads `旺角 - 路邊監測站: 2 低 - 2026年12月08日 (星期二)`: the
same four parts, but the trailing date has no time. Take the time from `pubDate`.

**About the AQHI**: it is reported on a scale of 1 to 10 and 10+, in five health risk categories:

| AQHI | Health risk | 健康風險 |
|------|-------------|----------|
| 1–3 | Low | 低 |
| 4–6 | Moderate | 中 |
| 7 | High | 高 |
| 8–10 | Very High | 甚高 |
| 10+ | Serious | 嚴重 |

The feed already gives the category for each reading: use that text. The top of the scale is
`10+`, which is not a number, so keep the AQHI as text and do not convert it with `int()`.

## Stations

Use the names exactly as the feeds return them.

| Station | 監測站 | Type |
|---------|--------|------|
| Central/Western | 中西區 | General |
| Southern | 南區 | General |
| Eastern | 東區 | General |
| Kwun Tong | 觀塘 | General |
| Sham Shui Po | 深水埗 | General |
| Kwai Chung | 葵涌 | General |
| Tsuen Wan | 荃灣 | General |
| Tseung Kwan O | 將軍澳 | General |
| Yuen Long | 元朗 | General |
| Tuen Mun | 屯門 | General |
| Tung Chung | 東涌 | General |
| Tai Po | 大埔 | General |
| Sha Tin | 沙田 | General |
| North | 北區 | General |
| Tap Mun | 塔門 | General |
| Causeway Bay | 銅鑼灣 | Roadside |
| Central | 中環 | Roadside |
| Mong Kok | 旺角 | Roadside |

The feeds are the source of truth for this list.

- **General stations** (一般監測站) measure ambient air; **roadside stations** (路邊監測站) measure the
  air beside busy roads
- `Central` (roadside) and `Central/Western` (general) are different stations
- Not every district has a station. For a place without one, use the nearest general station
  and say which one you used

## Past 24 hours

```bash
curl -s "https://www.aqhi.gov.hk/epd/ddata/html/out/24aqhi_Eng.xml"
```

```xml
<AQHI24HrReport>
  <lastBuildDate>Tue, 08 Dec 2026 03:30:00 +0800</lastBuildDate>
  <item><type>General Stations</type><StationName>Central/Western</StationName><DateTime>Mon, 07 Dec 2026 04:00:00 +0800</DateTime><aqhi>2</aqhi></item>
  ...
</AQHI24HrReport>
```

24 hourly `<item>` rows per station, oldest first. `type` is `General Stations` or
`Roadside Stations`. This file has the number only, no health risk text. An hour with no
reading has `<aqhi>-</aqhi>`: skip it. Use it for trends
("has it got worse since this morning?").

## Pollutant concentrations

```bash
curl -s "https://www.aqhi.gov.hk/epd/ddata/html/out/24pc_Eng.xml"
```

```xml
<PollutantConcentration>
  <StationName>Mong Kok</StationName>
  <DateTime>Tue, 08 Dec 2026 02:00:00 +0800</DateTime>
  <NO2>34.5</NO2><O3>15.8</O3><SO2>3.7</SO2><CO>403.8</CO><PM10>10.1</PM10><PM2.5>6.0</PM2.5>
</PollutantConcentration>
```

24 hourly rows per station, oldest first. **All concentrations are in µg/m³.**

| Tag | Pollutant | In the `_ChT` file |
|-----|-----------|--------------------|
| `NO2` | Nitrogen dioxide | `二氧化氮` |
| `O3` | Ozone | `臭氧` |
| `SO2` | Sulphur dioxide | `二氧化硫` |
| `CO` | Carbon monoxide | `一氧化碳` |
| `PM10` | Respirable suspended particulates | `可吸入懸浮粒子` |
| `PM2.5` | Fine suspended particulates | `細顆粒物` |

- A value of `-` means no reading: the station does not measure that pollutant, or the hour is missing.
  It is common for `CO`. Skip it; do not treat it as zero
- A reading below 1 is written without a leading zero (`.9`). `float()` accepts it; a pattern such as `\d+\.\d+` does not
- In the Chinese files the element names themselves are Chinese (`<細顆粒物>`), so use the English
  file when you parse by tag name
- `PM2.5` contains a dot, which is awkward in some XML tools. Text matching works:

```bash
curl -s "https://www.aqhi.gov.hk/epd/ddata/html/out/24pc_Eng.xml" | python3 -c "
import re, sys
body = sys.stdin.buffer.read().decode('utf-8')
latest = {}
for row in re.findall(r'<PollutantConcentration>(.*?)</PollutantConcentration>', body, flags=re.S):
    fields = dict(re.findall(r'<([\w.]+)>(.*?)</', row))
    latest[fields['StationName']] = fields          # rows are oldest first, so the last one wins
f = latest['Mong Kok']
print(f['DateTime'], {k: v for k, v in f.items() if k not in ('StationName', 'DateTime') and v != '-'})
"
```

These are hourly concentrations, not the AQHI. Do not try to work out an AQHI from them.

## Forecast

```bash
curl -s "https://static.data.gov.hk/opendata/dataset/aqhi/aqhi-forecast.json"
```

```json
[
  { "type": "general", "date": "2026-12-08", "time": "A.M.", "health_risk_min": "Low", "health_risk_max": "Low", "publish_date": "2026-12-08T03:30:00" },
  { "type": "roadside", "date": "2026-12-08", "time": "P.M.", "health_risk_min": "Low", "health_risk_max": "Low", "publish_date": "2026-12-08T03:30:00" }
]
```

- `type` — `general` or `roadside`: the forecast is for all stations of that type together, not per station
- `time` — `A.M.` or `P.M.` of `date`
- `health_risk_min` / `health_risk_max` — the expected range of health risk
- `publish_date` — Hong Kong time, no offset

This is the DATA.GOV.HK City Dashboard copy of EPD's forecast. The same dashboard also offers
the current station readings as JSON (`https://dashboard.data.gov.hk/api/aqhi-individual?format=json`,
fields `station`, `aqhi`, `health_risk`, `publish_date`), which is easier to parse but **has been
seen one hourly reading behind** the EPD feeds. Prefer the EPD feed for "now" and show the time.

## Presentation Guidelines

- Give the AQHI, the health risk text and the publication time, and name the station
- For a district question, pick the matching general station; mention the nearest roadside
  station too if the user will be walking beside heavy traffic
- For "can I go running" questions, give the current reading and the forecast for the period,
  and leave the decision to the user. People with heart or respiratory illness, children and
  the elderly are affected at lower levels: point them to EPD's health advice rather than
  writing your own
- Use 🟢 Low, 🟡 Moderate, 🟠 High, 🔴 Very High, 🟣 Serious
- Give pollutant figures with the unit µg/m³
- This is not weather: for rain, temperature or visibility use `hk-weather`

Source: Environmental Protection Department. Specifications:
[current AQHI](https://www.aqhi.gov.hk/psi/dd/hk_currentaqhi_en.pdf),
[past 24-hour AQHI](https://www.aqhi.gov.hk/psi/dd/hk_past24aqhi_en.pdf),
[past 24-hour pollutant concentration](https://www.aqhi.gov.hk/psi/dd/hk_past24pc_en.pdf).
Health risk categories: [AQHI FAQs](https://www.aqhi.gov.hk/en/what-is-aqhi/faqs.html).
Health advice by category: [EPD health advice](https://www.aqhi.gov.hk/en/health-advice/sub-health-advice.html).
