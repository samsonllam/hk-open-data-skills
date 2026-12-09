---
name: hk-open-data
description: All-in-one Hong Kong open data skill covering weather, air quality, public transport, flights, border crossing queues, traffic news, parking, locations, A&E waiting times, news, supermarket and fuel prices, public housing, HKMA financial data, public holidays and leisure facilities from official HK sources. Use when the user asks a general question about Hong Kong that spans several of these, or when the single-topic hk-* skills are not installed. Acts as a quick reference to every data source.
license: MIT
---

# HK Open Data Skill

One-page quick reference to Hong Kong open data. No API keys needed.

This skill lists one or two calls per source so you can answer cross-topic questions.
The single-topic skills (`hk-weather`, `hk-transport`, …) carry the full field lists,
station codes and edge cases. If one is installed, prefer it for anything detailed.

## Available Data Sources

| Data | Source | Format | Detailed skill |
|------|--------|--------|----------------|
| Weather, forecasts, warnings | HK Observatory | JSON | `hk-weather` |
| Sunrise/sunset, lunar date, climate history | HK Observatory | JSON | `hk-weather` |
| Air Quality Health Index, pollutants | Environmental Protection Department | RSS/XML | `hk-air-quality` |
| KMB, Citybus, GMB, NLB bus ETA | Transport operators | JSON | `hk-transport` |
| MTR and Light Rail next train | MTR | JSON | `hk-transport` |
| MTR fares | MTR | CSV | `hk-transport` |
| Flight arrivals and departures | Airport Authority Hong Kong | JSON | `hk-airport` |
| Land boundary control point queues | Immigration Department | JSON | `hk-border` |
| Special traffic news | Transport Department | XML | `hk-traffic` |
| Parking vacancy | Transport Department | JSON | `hk-parking` |
| Location search | Lands Department | JSON | `hk-geodata` |
| Address lookup with coordinates | Digital Policy Office | JSON | `hk-geodata` |
| A&E waiting times, hospital locations | Hospital Authority | JSON | `hk-hospital` |
| News headlines | RTHK | RSS/XML | `hk-news` |
| Government press releases | Information Services Department | RSS/XML | `hk-news` |
| Supermarket prices, fuel pump prices | Consumer Council | JSON | `hk-prices` |
| Public housing income limits, estates | Housing Authority | JSON | `hk-housing` |
| HIBOR, exchange rates, liquidity | HKMA | JSON | `hk-finance` |
| Mortgage statistics | HKMA | JSON | `hk-mortgage` |
| Public holidays | 1823 | JSON | `hk-holidays` |
| Sports centres, pools, courts | LCSD | JSON | `hk-facilities` |

## Quick API Reference

### Weather
```bash
# Current conditions
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=rhrread&lang=en"
# 9-day forecast
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=fnd&lang=en"
# Warnings in force ({} = none)
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=warnsum&lang=en"
```
`lang` is `en`, `tc` or `sc`.
- `rhrread`: `temperature.data[]` and `humidity.data[]` are `{ place, value, unit }`, `rainfall.data[]`
  is `{ place, max, unit }` (mm in the past hour), `warningMessage` is a list or `""`.
  `uvindex` is an empty string at night. It has no text description of the weather
- For a description in words, use `dataType=flw` (`generalSituation`, `forecastDesc`, `outlook`)
- `fnd`: `weatherForecast[]` has `forecastDate`, `forecastWeather`, `forecastMaxtemp.value`, `forecastMintemp.value`.
  Pick the day by `forecastDate` (`YYYYMMDD`): the first entry can be today or tomorrow

### Transport
```bash
# KMB: routes, then ETA at a stop
curl -s "https://data.etabus.gov.hk/v1/transport/kmb/route/"
curl -s "https://data.etabus.gov.hk/v1/transport/kmb/stop-eta/{STOP_ID}"
# Citybus routes
curl -s "https://rt.data.gov.hk/v2/transport/citybus/route/ctb"
# MTR next trains (line and station codes, e.g. TWL / CEN)
curl -s "https://rt.data.gov.hk/v1/transport/mtr/getSchedule.php?line={LINE}&sta={STATION}"
# Light Rail next trains (numeric stop ID)
curl -s "https://rt.data.gov.hk/v1/transport/mtr/lrt/getSchedule?station_id={STATION_ID}"
```
MTR station codes and Light Rail stop IDs must be exact. Look them up in `hk-transport`
rather than guessing.

MTR fare for one journey (large CSV: grep for the pair, English station names):
```bash
curl -s "https://opendata.mtr.com.hk/data/mtr_lines_fares.csv" | grep -e '^"SRC_STATION_NAME"' -e '^"Tsuen Wan",[0-9]*,"Central",'
```
`OCT_ADT_FARE` is the adult Octopus fare. Airport Express fares are in a separate file (see `hk-transport`).

### Flights (Hong Kong International Airport)
```bash
# arrival=true|false, cargo=true|false, lang=en|zh_HK|zh_CN, date in Hong Kong time
curl -s "https://www.hongkongairport.com/flightinfo-rest/rest/flights/past?date=$(TZ=Asia/Hong_Kong date +%F)&lang=en&cargo=false&arrival=true"
```
A list of day blocks `{ date, lastUpdatedTime, list[] }`; loop over all of them. Each flight has `time`
(scheduled), `flight[]` (`no` such as `CX 255`, plus codeshares), `status` (text such as `Est at 05:40`, `Landed 14:19`,
`At gate 16:01`, `Boarding`, `Dep 13:26`, `Cancelled`, or empty) and `origin[]` or `destination[]` airport codes. Arrivals add `baggage`,
`hall`, `stand`; departures add `terminal`, `aisle`, `gate`, filled only near the flight time.
The body is about 90 KB for a whole day: filter by flight number, do not read it whole.
`lastUpdatedTime` is often 15 to 75 minutes old: show it.

### Border crossings (land control points)
```bash
# Residents; use CPQueueTimeV.json for visitors
curl -s "https://secure1.info.gov.hk/immd/mobileapps/2bb9ae17/data/CPQueueTimeR.json"
```
Keyed by control point code (`LWS` Lo Wu, `LSC` Lok Ma Chau Spur Line, `HGP` Huanggang, `SBC` Shenzhen Bay,
`HYW` Heung Yuen Wai, `MKT` Man Kam To, `STK` Sha Tau Kok, `HZM` HK-Zhuhai-Macao Bridge). `arrQueue` is
entering Hong Kong, `depQueue` leaving. Values are status codes, not minutes: `0` normal, `1` busy,
`2` very busy, `4` under maintenance, `99` outside service hours.

### Traffic news
```bash
curl -s "https://www.td.gov.hk/tc/special_news/trafficnews.xml"
```
Bilingual XML holding the **latest announcement only**. Read `INCIDENT_STATUS_EN` (`NEW`, `UPDATED`,
`CLOSED`) and `ANNOUNCEMENT_DATE` before saying there is a problem: a `CLOSED` message means the incident is over, and most
`UPDATED` messages say the lanes have re-opened.
`CONTENT_EN` / `CONTENT_CN` carry the text.

### Air quality
```bash
curl -s "https://www.aqhi.gov.hk/epd/ddata/html/out/aqhi_ind_rss_Eng.xml"
```
RSS, one item per station. The `description` reads `Mong Kok - Roadside Stations: 2 Low - ...`:
station, station type, AQHI, health risk. Pollutant concentrations (µg/m³) are in
`https://www.aqhi.gov.hk/epd/ddata/html/out/24pc_Eng.xml`.

### Location
```bash
curl -s -G "https://www.map.gov.hk/gs/api/v1.0.0/locationSearch" --data-urlencode "q={QUERY}"
```
`x`/`y` in the result are HK 1980 Grid metres, not latitude/longitude. Convert with:
```bash
curl -s "https://www.geodetic.gov.hk/transform/v2/?inSys=hkgrid&outSys=wgsgeog&e={X}&n={Y}"
```
For a street address or building, the Address Lookup Service returns latitude and longitude directly.
The `Accept` header is required, otherwise the answer is XML:
```bash
curl -s -G -H "Accept: application/json" "https://www.als.gov.hk/lookup" --data-urlencode "q={ADDRESS}" --data-urlencode "n=3"
```
Read `SuggestedAddress[].Address.PremisesAddress.GeospatialInformation` (`Latitude`, `Longitude` as strings).
No match means the `SuggestedAddress` key is absent.

### Parking
```bash
# extent = left lon, bottom lat, right lon, top lat. 0.005° is roughly 500 m in Hong Kong
# Names and locations
curl -s "https://api.data.gov.hk/v1/carpark-info-vacancy?data=info&vehicleTypes=privateCar&extent=114.15,22.27,114.17,22.29"
# Free spaces: join to the call above on park_Id
curl -s "https://api.data.gov.hk/v1/carpark-info-vacancy?data=vacancy&vehicleTypes=privateCar&extent=114.15,22.27,114.17,22.29"
```
One call returns either info or vacancy, never both.
- Info call: `name`, `displayAddress`, `latitude`, `longitude`, `opening_status` (`OPEN` / `CLOSED`).
  Add `&lang=zh_TW` for Chinese names
- Vacancy call, in `privateCar[]`: `vacancy` (free spaces; `0` = full, `-1` = no data), `vacancy_type`
  (`A` = real number, `B` = only 0/1, `C` = closed), `lastupdate` (missing on a few entries)
- A car park marked `CLOSED` can still report free spaces: say it is closed, do not recommend it
- The box is square, so check the real distance:
  `math.hypot((lat1 - lat2) * 110767, (lon1 - lon2) * 103003)` gives metres within Hong Kong

### Hospital A&E
```bash
curl -s "https://www.ha.org.hk/opendata/aed/aedwtdata2-en.json"
```
`t3p50` is the median wait for urgent cases (minutes), `t45p50` for semi-urgent and non-urgent cases (hours).
```bash
# Every HA hospital with address, latitude, longitude and with_AE_service_eng (Yes / No)
curl -s "https://www.ha.org.hk/opendata/facility-hosp.json"
```

### News (RTHK)
```bash
curl -sL "https://rthk9.rthk.hk/rthk/news/rss/e_expressnews_elocal.xml"
```
Government press releases (about 400 KB per feed, full text in every item: print titles and links only):
```bash
curl -s "https://www.info.gov.hk/gia/rss/general_en.xml"   # Chinese: general_zh.xml
```

### Prices (Consumer Council)
```bash
# Supermarket prices and offers. About 2.8 MB: save to a file and filter, never read it whole
curl -s -o /tmp/pricewatch.json "https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch.json"
# Petrol and diesel pump prices, HK$ per litre
curl -s "https://www.consumer.org.hk/pricewatch/oilwatch/opendata/oilprice.json"
```
Price Watch products have `name` and `brand` (`en`, `zh-Hant`, `zh-Hans`), `prices[]` of `{ supermarketCode, price }`
(price is a string) and `offers[]`. Not every chain has a price for every product.

### Public housing (Housing Authority)
```bash
# Income and asset limits for a PRH application (add /tc/json for Chinese)
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/prh-inc-ast-lmt"
```
`data[]` rows have `inc_ast_lmt_type`, `family_size`, `income_limit` (per month), `asset_limit` and `effective_from`.
There are three sets of limits (general, all-elderly, non-related elderly): match `inc_ast_lmt_type` exactly.

### Finance (HKMA)
```bash
# Latest interbank liquidity and HIBOR
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/daily-monetary-statistics/daily-figures-interbank-liquidity?pagesize=1"
# Latest published exchange rates (can be weeks old)
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/er-eeri-daily?pagesize=1"
# Latest mortgage survey
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/banking/residential-mortgage-survey?pagesize=1"
```

### Facilities (LCSD)
```bash
# Sports centres (other types: fitrm, sg, tc, swimming-pools, beaches)
curl -s "https://www.lcsd.gov.hk/datagovhk/facility/facility-sc.json"
```

### Public Holidays
```bash
curl -s "https://www.1823.gov.hk/common/ical/en.json"
```
The response starts with a UTF-8 BOM. Decode it as `utf-8-sig`.

### Sunrise/Sunset & Lunar Calendar
```bash
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=SRS&lang=en&rformat=json&year=$(date +%Y)"
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/lunardate.php?date=$(date +%Y%m%d)"
```

### Historical Versions of Any DATA.GOV.HK File
```bash
# List archived snapshots of a data file between two dates (URL-encode the resource URL)
curl -s "https://api.data.gov.hk/v1/historical-archive/list-file-versions?url={ENCODED_RESOURCE_URL}&start={YYYYMMDD}&end={YYYYMMDD}"
# Fetch one snapshot (time = one of the YYYYMMDD-hhmm timestamps from the list)
curl -sL "https://api.data.gov.hk/v1/historical-archive/get-file?url={ENCODED_RESOURCE_URL}&time={YYYYMMDD-hhmm}"
```

## Multi-Source Queries

For questions that span several data types, query the relevant APIs in parallel and combine.

**Example**: "我想去中環，天氣點？有冇車位？"
1. Weather: `dataType=rhrread` and `dataType=warnsum` → current conditions and warnings
2. Location: `locationSearch?q=中環`, then convert `x`/`y` to latitude/longitude
3. Parking: `carpark-info-vacancy` twice (`data=info` and `data=vacancy`) with an `extent` box around that point, joined on `park_Id`
4. Present one combined answer, most urgent information (warnings) first

## Attribution

Tell the user where the data came from (e.g. "Source: Hong Kong Observatory").
Government data is used under the [DATA.GOV.HK Terms and Conditions](https://data.gov.hk/en/terms-and-conditions).
RTHK news is copyright RTHK: show headlines with links, not full articles.
Credit the Airport Authority, the Consumer Council, the Housing Authority and MTR by name for their data.
