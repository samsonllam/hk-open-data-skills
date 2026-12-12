---
name: hk-open-data
description: All-in-one Hong Kong open data skill covering weather and tides, air quality, public transport, ferries, flights, border crossings, traffic and journey times, parking and EV charging, locations and nearby public facilities, schools, A&E and specialist waiting times, news, food alerts, supermarket and fuel prices, public housing, HKMA financial data, tax allowances, official statistics, government jobs, public holidays, leisure facilities, cultural events and hiking trails from official HK sources. Use when the user asks a general question about Hong Kong that spans several of these, when the single-topic hk-* skills are not installed, or when no skill covers the question and a dataset has to be found in the DATA.GOV.HK catalogue. Acts as a quick reference to every data source.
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
| Readings by station, lightning, tides | HK Observatory, Marine Department | CSV/JSON | `hk-weather` |
| Heat Stress at Work Warning | Labour Department | JSON | `hk-weather` |
| Air Quality Health Index, pollutants | Environmental Protection Department | RSS/XML | `hk-air-quality` |
| KMB, Citybus, GMB, NLB bus ETA | Transport operators | JSON | `hk-transport` |
| MTR and Light Rail next train | MTR | JSON | `hk-transport` |
| MTR fares | MTR | CSV | `hk-transport` |
| Ferry timetables, fares, live ETA | Transport Department, ferry operators, Marine Department | CSV/JSON | `hk-ferry` |
| Flight arrivals and departures | Airport Authority Hong Kong | JSON | `hk-airport` |
| Land boundary control point queues | Immigration Department | JSON | `hk-border` |
| Daily passenger counts at control points | Immigration Department | CSV | `hk-border` |
| Visa-free access, visit visas, Immigration offices | Immigration Department | CSV | `hk-immigration` |
| Special traffic news, journey times | Transport Department | XML | `hk-traffic` |
| Roadworks, traffic camera pictures, speed camera sites | Transport Department | JSON/XML/CSV | `hk-traffic` |
| Parking vacancy, metered spaces | Transport Department | JSON/CSV | `hk-parking` |
| Public EV chargers | Environmental Protection Department | JSON | `hk-parking` |
| Government office car parks: hours and fees | Government Property Agency | CSV | `hk-parking` |
| Location search | Lands Department | JSON | `hk-geodata` |
| Address lookup with coordinates | Digital Policy Office | JSON | `hk-geodata` |
| Government facilities near a place | Departments via the CSDI Portal | GeoJSON | `hk-nearby` |
| Public toilets, markets, refuse collection points | Food and Environmental Hygiene Department | XML | `hk-amenities` |
| Recycling collection points | Environmental Protection Department | GeoJSON | `hk-recycling` |
| Schools | Education Bureau | CSV/JSON | `hk-schools` |
| A&E waiting times, hospital locations | Hospital Authority | JSON | `hk-hospital` |
| Specialist outpatient waiting time | Hospital Authority | JSON | `hk-hospital` |
| Family medicine (general out-patient) clinic sessions | Hospital Authority | JSON | `hk-hospital` |
| Food alerts and allergy alerts | Centre for Food Safety | RSS/XML | `hk-food-safety` |
| News headlines | RTHK | RSS/XML | `hk-news` |
| Government press releases | Information Services Department | RSS/XML | `hk-news` |
| Supermarket prices, fuel pump prices | Consumer Council | JSON | `hk-prices` |
| Public housing income limits, estates, HOS courts, shopping centres | Housing Authority | JSON | `hk-housing` |
| HIBOR, exchange rates, liquidity | HKMA | JSON | `hk-finance` |
| Bank branches, ATMs, reported bank scams, Coin Cart | HKMA | JSON | `hk-finance` |
| Licensed money changers and remittance companies | Customs and Excise Department | CSV | `hk-finance` |
| Mortgage statistics, best lending rate | HKMA | JSON | `hk-mortgage` |
| Salaries tax allowances, deductions, rates | Inland Revenue Department | CSV | `hk-tax` |
| Population, CPI, unemployment, GDP, trade, income | Census and Statistics Department | JSON | `hk-statistics` |
| Government job vacancies | Civil Service Bureau | JSON | `hk-jobs` |
| Public holidays | 1823 | JSON | `hk-holidays` |
| Sports centres, pools, courts | LCSD | JSON | `hk-facilities` |
| Court booking sessions, recreation programmes | LCSD | JSON | `hk-facilities` |
| Beach water quality, free library computers | Environmental Protection Department, LCSD | RSS/JSON | `hk-facilities` |
| Cultural programmes, URBTIX events | LCSD | XML | `hk-events` |
| Hiking trails, closed trails | Agriculture, Fisheries and Conservation Department | GeoJSON | `hk-hiking` |
| Any other DATA.GOV.HK dataset | DATA.GOV.HK catalogue | JSON | see "Finding a Dataset That No Skill Covers" |

## Quick API Reference

### Weather
```bash
# Current conditions
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=rhrread&lang=en"
# 9-day forecast
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=fnd&lang=en"
# Warnings in force ({} = none)
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=warnsum&lang=en"
# Labour Department's Heat Stress at Work Warning 工作暑熱警告, not part of warnsum. {} = none; else hsww.warningLevel is AMBER, RED or BLACK
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/hsww.php?lang=en"
```
`lang` is `en`, `tc` or `sc`.
- `rhrread`: `temperature.data[]` and `humidity.data[]` are `{ place, value, unit }`, `rainfall.data[]`
  is `{ place, max, unit }` (mm in the past hour), `warningMessage` is a list or `""`.
  `uvindex` is an empty string at night. It has no text description of the weather
- For a description in words, use `dataType=flw` (`generalSituation`, `forecastDesc`, `outlook`)
- `fnd`: `weatherForecast[]` has `forecastDate`, `forecastWeather`, `forecastMaxtemp.value`, `forecastMintemp.value`.
  Pick the day by `forecastDate` (`YYYYMMDD`): the first entry can be today or tomorrow

Readings by station, lightning, rain and tides:
```bash
# Wind by station now. Other files: latest_1min_temperature, latest_since_midnight_maxmin, latest_1min_humidity,
# recent10_10min_hkhi (heat index), recent10_60min_wbgt, latest_15min_uvindex. Chinese: add _uc or _sc before .csv
curl -s "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_10min_wind.csv"
# Lightning count by region in the last clock hour (lang is required); rain in the past hour by station
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=LHL&lang=en&rformat=json"
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/hourlyRainfall.php?lang=en"
# Predicted high and low tides for a station and day (QUB = Quarry Bay); HHOT gives hourly heights
curl -s "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType=HLT&station=QUB&year=$(TZ=Asia/Hong_Kong date +%Y)&month=$(TZ=Asia/Hong_Kong date +%m)&day=$(TZ=Asia/Hong_Kong date +%d)&rformat=json"
```
- CSV `Date time` is `YYYYMMDDHHMM` in Hong Kong time. A missing reading is `N/A`. Stations are named, not coded
- Rainfall `value` is text; `M` means the station is under maintenance
- A tide row has up to four `HHMM, height` pairs with no high or low label: they alternate. Heights are metres above Chart Datum
- A bad `opendata.php` request answers HTTP 200 with "Please include valid parameters", not JSON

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

### Ferries
```bash
# Timetable of a licensed ferry route (Transport Department). KEY: central_cc Cheung Chau, central_mw Mui Wo,
# central_ysw Yung Shue Wan, central_pc Peng Chau, central_db Discovery Bay. Fares: _faretable_eng.csv
curl -s "https://www.td.gov.hk/datagovhk_td/ferry-tt-ft/resources/en/ferry_{KEY}_timetable_eng.csv"
# Sun Ferry boats under way or the next departure. Codes: CECC CCCE (Cheung Chau), CEMW MWCE (Mui Wo), NPHH HHNP, NPKC KCNP
curl -s "https://www.sunferry.com.hk/eta/?route={ROUTE_CODE}"
# HKKF boats under way. Route 1 Sok Kwu Wan, 2 Yung Shue Wan, 3 Peng Chau, 4 Hei Ling Chau
curl -s "https://www.hkkfeta.com/opendata/eta/{ROUTE_ID}/{outbound|inbound}"
# Macau and Mainland ferries: arrival board (depart_en.csv for departures). Pipe-delimited
curl -s "https://www.mardep.gov.hk/e_files/en/opendata/arrival_en.csv"
```
- Timetable files start with a byte order mark and give times as text (`12:30 a.m.`, `6.20 p.m.`, `12:00 noon`). Pick the
  rows for the right day type: a public holiday uses the rows that mention Sundays, so check the holiday calendar first
- The ETA feeds are not departure boards. Sun Ferry's `depart_time` can be in the past: compare it with the time now.
  HKKF lists only boats already sailing, and `data: []` is normal
- The cross-boundary board is rolling (the last few hours and the next sailings), not the whole day. Status is empty,
  `ARRIVED`, `DEPARTED`, `DELAYED` or `CANCELLED`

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

Head counts for past days at every control point, including the airport, West Kowloon and the ferry terminals:
```bash
# 3.5 MB since 2021, newest day last: read only the tail. The first line of the tail is cut off
curl -s -r -4000 "https://www.immd.gov.hk/opendata/eng/transport/immigration_clearance/statistics_on_daily_passenger_traffic.csv"
```
Dates are `DD-MM-YYYY`. The newest day is yesterday at best. These are counts, not queues.

### Visas and Immigration offices
```bash
# Visa-free access for HKSAR passport holders, e.g. 日本 (Japan) | 90天 | remarks
curl -s "https://www.immd.gov.hk/opendata/hkt/law-and-security/personal_documentation/VFA_list.csv"
# Whether nationals of a country need a visa to visit Hong Kong. The last line is "(As at ...)"
curl -s "https://www.immd.gov.hk/opendata/eng/law-and-security/visas/visit_visa_entry_permit_requirements_HKSAR.csv"
# Immigration offices with address, working hours, latitude, longitude
curl -s "https://www.immd.gov.hk/opendata/eng/law-and-security/office_address_working_hours/office_address_and_working_hours.csv"
```
Use a CSV parser: some cells contain line breaks. Quote the date of the data and send the user to the Immigration
Department or the destination's consulate to confirm, because entry rules change.

### Traffic news
```bash
curl -s "https://www.td.gov.hk/tc/special_news/trafficnews.xml"
```
Bilingual XML holding the **latest announcement only**. Read `INCIDENT_STATUS_EN` (`NEW`, `UPDATED`,
`CLOSED`) and `ANNOUNCEMENT_DATE` before saying there is a problem: a `CLOSED` message means the incident is over, and most
`UPDATED` messages say the lanes have re-opened.
`CONTENT_EN` / `CONTENT_CN` carry the text.

Driving times shown on roadside signs (about 27 KB, refreshed every 1 to 2 minutes):
```bash
curl -s "https://resource.data.one.gov.hk/td/jss/Journeytimev2.xml"
```
Each `<jtis_journey_time>` is one sign (`LOCATION_ID`) to one destination (`DESTINATION_ID`; `CH`, `EH` and `WH` are the
Cross-Harbour Tunnel, Eastern Harbour Crossing and Western Harbour Crossing). It is not a time between arbitrary places.
`JOURNEY_TYPE` `1` means `JOURNEY_DATA` is minutes. `JOURNEY_TYPE` `2` means there is no time: `JOURNEY_DATA` is then a
state (`1` congestion, `3` tunnel closed, `4` blank, `-1` no figure). Compare crossings only within the rows of one sign.
Sign names are in `hk-traffic`. The XML has a default namespace: match as text.

Roadworks, traffic cameras and speed camera sites:
```bash
# Highways Department works that close a lane on roads of 70 km/h or above, in progress or starting within 12 hours. [] = none
curl -s "https://resource.data.one.gov.hk/td/roadworks-location/get_all_the_roadworks.json"
# Traffic cameras (about 400 KB of XML; also _En, _Sc). The picture of a camera is https://tdcctv.data.one.gov.hk/{KEY}.JPG
curl -s "https://static.data.gov.hk/td/traffic-snapshot-images/code/Traffic_Camera_Locations_Tc.xml"
# Sites of speed enforcement camera housings, one sentence per site, no coordinates (they are in hk-traffic)
curl -s "https://www.td.gov.hk/datagovhk_td/locations-of-sec/resources/locations_of_sec.csv"
```
- Roadworks: match a road against `roadname` and `locdesc`; `starttime` / `endtime` are Hong Kong time. Works on slower
  roads are not listed, so no match is not "no roadworks"
- Cameras: build the link from `key`, in capitals. A picture is not a congestion reading, and it can be stale or a "No Service" card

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

### Facilities near a point
```bash
# Government facility layers on the CSDI Portal: elderly centres, clinics, police and fire stations, post offices,
# libraries, Wi-Fi hotspots and more. Dataset ids and field names per layer are in hk-nearby
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/{DATASET_ID}/FeatureServer/0/query?f=geojson" \
  --data-urlencode "geometry={LON},{LAT}" -d geometryType=esriGeometryPoint -d inSR=4326 \
  -d distance=800 -d units=esriSRUnit_Meter -d "outFields=*"
```
- Always send `f=`, `inSR`, `units` and `outFields`. Without `f=` the answer is HTTP 403, and without `units` nothing matches
- Errors come back with HTTP 200 as `{"error": ...}`. Results are not sorted by distance
- Recycling points are dataset `epd_rcd_1630899452408_9505`: add
  `--data-urlencode "where=waste_type LIKE '%Glass Bottles%' AND accessibilty_notes='Note: For public use'"`
  (the field name is misspelt in the data; many points are for residents only)

```bash
# Public toilets, markets, refuse collection points and other FEHD facilities. About 700 KB of XML, no filter
curl -s --compressed "https://www.fehd.gov.hk/english/map/fehd_map_e.xml"
# Every school. 1.9 MB CSV with a byte order mark, no filter
curl -s "https://www.edb.gov.hk/attachment/en/student-parents/sch-info/sch-search/sch-location-info/SCH_LOC_EDB.csv"
```
- FEHD: each `<map>` has `map_type` (`toilet`, `market`, `refuse`, ...), `map_coordinate` as `"lat,lon"`, `openHr_e` and
  `remarks_e`. It is a list of places, not live status: show the remarks and never promise a facility is open
- Schools: one row is one session of a school, so group by `ENGLISH NAME` and `ENGLISH ADDRESS` before counting.
  Missing values are the text `N.A.`, `N.A` or `NIL`
- Pipe both files into a script and print only the rows you need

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

On-street metered spaces and EV chargers:
```bash
# Live status of every metered space (0.7 MB) and the list of spaces with street and position (4.8 MB, header on line 3)
curl -s -o /tmp/meter_occ.csv "https://resource.data.one.gov.hk/td/psiparkingspaces/occupancystatus/occupancystatus.csv"
curl -s -o /tmp/meter_spaces.csv "https://resource.data.one.gov.hk/td/psiparkingspaces/spaceinfo/parkingspaces.csv"
# Public EV chargers within 500 m of a point
curl -s "https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1631080339740_69941/FeatureServer/0/query?where=1%3D1&geometry={LON},{LAT}&geometryType=esriGeometryPoint&inSR=4326&distance=500&units=esriSRUnit_Meter&outFields=*&outSR=4326&f=json"
```
- Meters: join the two files on `ParkingSpaceId`. `OccupancyStatus` is `V` vacant or `O` occupied; skip rows whose
  `ParkingMeterStatus` is `NU` (not in use)
- EV chargers: counts per charger type are strings. Always send `outSR=4326`. How many chargers are free now is
  reported for under half of the sites, in a separate file described in `hk-parking`
- Government office car parks open to the public (about twenty): `https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_ENG.csv` (`_TC`,
  `_SC`) has opening hours, fees and EV charger counts as free text. Use the CSV: the `.json` twin is not valid JSON

### Hospital A&E
```bash
curl -s "https://www.ha.org.hk/opendata/aed/aedwtdata2-en.json"
```
`t3p50` is the median wait for urgent cases (minutes), `t45p50` for semi-urgent and non-urgent cases (hours).
```bash
# Every HA hospital with address, latitude, longitude and with_AE_service_eng (Yes / No)
curl -s "https://www.ha.org.hk/opendata/facility-hosp.json"
# Waiting time for a first specialist outpatient appointment, by cluster and specialty (Chinese: -tc, -sc)
curl -s "https://www.ha.org.hk/opendata/sop/sop-waiting-time-en.json"
# Family medicine clinics 普通科門診: session text (evening, Sunday, public holiday) and average daily quota (-tc, -sc)
curl -s "https://www.ha.org.hk/pas_gopc/pas_gopc_avg_quota_pdf/g0_9uo7a_p-en.json"
```
Specialist rows are long format: filter on `cluster`, `specialty`, `Category` and `Description`. `Value` is text such as
`41 weeks`. "The Longest" waiting time is the 90th percentile. The figures cover the past 12 months and are refreshed
quarterly: this is not a live queue. `www.ha.org.hk` answers HTTP 403 to Python's default User-Agent, so send one.
The clinic quota is the average of the past four weeks, **not places available**: never present it as availability.

### Food alerts (Centre for Food Safety)
```bash
# The Centre's RSS feed, then the DATA.GOV.HK copy, which can be months behind: read both (tc_chi / sc_chi for Chinese)
curl -s "https://www.cfs.gov.hk/filemanager/foodalert/english/foodalert.xml" "https://www.cfs.gov.hk/filemanager/foodalert/english/foodalert_datagovhk.xml"
```
Each file holds the 10 newest alerts. `pubDate` is midnight Hong Kong time written as 16:00 GMT: add 8 hours for the
date. The reason in full and the advice are on the linked page only. A product that is not in the feed is not cleared.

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
# HOS / PSPS / GSH courts 居屋, about 225 KB, one row per court; shopping-centres in place of hos-courts for HA shopping centres
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/hos-courts"
```
`data[]` rows have `inc_ast_lmt_type`, `family_size`, `income_limit` (per month), `asset_limit` and `effective_from`.
There are three sets of limits (general, all-elderly, non-related elderly): match `inc_ast_lmt_type` exactly.
Court keys are lower case (`estate_name`, `district_name`, `sold_under`, `year_of_completion`); `initial_sale_price` is
the price range when first sold, not a current price.

### Finance (HKMA)
```bash
# Latest interbank liquidity and HIBOR
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/daily-monetary-statistics/daily-figures-interbank-liquidity?pagesize=1"
# Latest published exchange rates (can be weeks old)
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/er-eeri-daily?pagesize=1"
# Latest mortgage survey
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/banking/residential-mortgage-survey?pagesize=1"
# HIBOR fixings for all tenors (percent a year; published in monthly batches, so show end_of_day)
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/hk-interbank-ir-daily?segment=hibor.fixing&pagesize=1"
# Best lending rate: one record per change, newest first. It is the rate quoted by HSBC
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/hkd-ir-effdates?pagesize=1&fields=effect_date,best_lending_rate"
# ATMs in a latitude band around a point (branches: banks-branch-locator). lang is required
curl -s "https://api.hkma.gov.hk/public/bank-svf-info/banks-atm-locator?lang=tc&pagesize=1000&choose=latitude&from={LAT_MINUS_0.01}&to={LAT_PLUS_0.01}&fields=bank_name,address,service_hours,latitude,longitude"
# Websites, emails and messages reported to the HKMA as bank scams, newest first (lang is en or tc)
curl -s "https://api.hkma.gov.hk/public/bank-svf-info/fraudulent-bank-scams?lang=en&pagesize=10"
# Coin Cart schedule for the coming weeks
curl -s "https://api.hkma.gov.hk/public/coin-cart-schedule?lang=tc&sortby=start_date&sortorder=asc"
# Customs and Excise register of licensed money service operators (money changers, remittance). About 230 KB CSV with a BOM
curl -s "https://eservices.customs.gov.hk/MSOS/wsrh/003s1?request_locale=en&format=csv"
```
- In the daily liquidity call, `hibor_fixing_1m` is the 1-month fixing but `hibor_overnight` is not the overnight
  fixing: for fixings use the all-tenor call
- Scam list: addresses are written `hxxps://…[.]…`, several per record separated by `;`. A site that is not on the
  list is not thereby safe, and the list lags
- Coin Cart: always show `remarks` (suspended days). Never read a full page of the ATM or branch list (about 600 KB)
- Money service operators: one row per address, names in capitals. A missing name is not proof of no licence (see `hk-finance`)

### Tax (Inland Revenue Department)
```bash
# Allowances by year of assessment. Also deduction.csv, tax_rate.csv, tax_reduction.csv
curl -s "https://www.ird.gov.hk/datagovhk/allowance.csv"
```
One row per `Assessment_Year` (`2026/27`), newest first. `N.A.` means the item did not exist that year. Rates are text
such as `2%`. `tax_reduction.csv` can be a year behind: never assume a reduction. Name the year, and say any tax
figure you work out is an estimate, not tax advice.

### Statistics (Census and Statistics Department)
```bash
# A whole table is 0.4 to 3.5 MB: save it and filter. hk-statistics has a helper that asks for chosen series only
curl -s -o /tmp/csd_table.json "https://www.censtatd.gov.hk/api/get.php?id={TABLE_ID}&lang=en&full_series=1"
```
Table ids: `110-01001` population, `510-60001` Consumer Price Index, `210-06101` unemployment, `310-31001` GDP,
`410-50001` merchandise trade, `130-06606` median household income, `210-06314` median employment earnings.
Rows are `{ freq, period, sv, svDesc, figure, sd_value }` plus dimension codes. They are not in date order and mix
annual with monthly figures, so match `sv`, `svDesc` and `freq`, then take the highest `period`. Errors come back as
HTTP 200 with `header.status.name` `Fail`. Quote the reference period, and say "provisional" when `sd_value` has `p`.

### Government jobs (Civil Service Bureau)
```bash
curl -s "https://www.csb.gov.hk/datagovhk/gov-vacancies/gov-job-vacancies-en.json"   # Chinese: -tc.json, -sc.json
```
About 450 KB with a byte order mark. Posts are in `common[0].vacancies` (`jobname`, `deptnamejve`, `entrypay`,
`enddate`), the "as at" time in `common[1].timestamp`. `enddate` `2099-12-31 23:59:00` means recruitment all year
round. The list can be empty.

### Facilities (LCSD)
```bash
# Sports centres (other types: fitrm, sg, tc, swimming-pools, beaches)
curl -s "https://www.lcsd.gov.hk/datagovhk/facility/facility-sc.json"
# Free booking sessions for today and the next 7 days, whole territory, 3 to 11 MB per file
DATASET=badminton   # or basketball | volleyball | tennis | turf-soccer-pitch | activity-prog (classes and programmes)
curl -s -o /tmp/smartplay-$DATASET.json "https://data.smartplay.lcsd.gov.hk/rest/cms/api/v1/publ/contents/open-data/$DATASET/file"
# EPD beach water quality (tc, sc). The grade, 1 to 4, is in each item title: "... was rated as Good(Grade 1)". Few beaches in winter
curl -s "https://cd.epic.epd.gov.hk/beachpsi/en/beach2.rss"
# Free computer workstations at public libraries by session; [] after the last session. Without sizePerPage only 30 libraries come back
curl -s "https://sls.hkpl.gov.hk/api/cfm-admin-service/open-api/library/selectLibraryPageInfoForPSI?language=en-US&sizePerPage=9999"
```
- SmartPLAY files have no filter: download once, then filter on disk by date, venue and `int(Available_Courts) > 0`.
  Never print a whole file. Wait 10 seconds or more between calls to this host; a blocked call returns HTML
- Today's past sessions stay in the file and there is no update time. Strip trailing spaces from district names

### Cultural events (LCSD)
```bash
for f in events eventDates venues; do curl -s -o /tmp/lcsd-$f.xml "https://www.lcsd.gov.hk/datagovhk/event/$f.xml"; done
```
About 1.5 MB per file, English and Chinese together. Join `events.xml` to `eventDates.xml` on the event `id` (days as
`YYYYMMDD`) and to `venues.xml` on `venueid`. Match as text. Performance times and URBTIX sales are in `hk-events`.

### Hiking trails (AFCD)
```bash
# Trails AFCD has closed
curl -s "https://portal.csdi.gov.hk/server/services/common/afcd_rcd_1742550096880_1424/MapServer/WFSServer?service=wfs&request=GetFeature&typenames=csdi:CPISDBOCLOSED_TRAIL_IN_CP_GDB&outputFormat=geojson&propertyName=TRAIL_ID,TRAIL_NAME_EN,TRAIL_NAME_TC,LOCATION_EN,STATUS_EN,EFFECTIVE_DATE,EXPECTED_EXPIRY_DATE"
# Every country park trail with length, difficulty, start and finish
curl -s "https://portal.csdi.gov.hk/server/services/common/afcd_rcd_1665568199103_4360/MapServer/WFSServer?service=wfs&request=GetFeature&typenames=csdi:HikingTrails_HikingTrails_Ext_GDB&outputFormat=geojson&propertyName=TRAIL_ID,TRAIL_NAME_EN,TRAIL_NAME_TC,SECTION_NO,MEASURE_LEN,STARTpt_EN,FINISHpt_EN,TYPE_EN,DIFFICULTY_EN,REGION_EN,WEBSITE"
```
Always send `propertyName`: without it the trail layer is 6.5 MB of line coordinates. `MEASURE_LEN` is metres in a
string. A trail that is not on the closed list is "not listed as closed by AFCD", not confirmed open.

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

## Finding a Dataset That No Skill Covers

Use this only when nothing above and no `hk-*` skill answers the question. DATA.GOV.HK lists several thousand
datasets in a catalogue that can be searched without a key.

```bash
# 1. Search in English. fl=name,title keeps the answer small; without it a few results can exceed 400 KB
curl -s "https://data.gov.hk/en-data/api/3/action/package_search?q={KEYWORDS}&fl=name,title&rows=10"
# 2. The dataset's files and APIs (resources[].url), its data dictionary and update frequency
curl -s "https://data.gov.hk/en-data/api/3/action/package_show?id={DATASET_ID}"
```

**A dataset found this way has not been verified by this project.** Read its data dictionary before using it, never
guess a field's meaning or unit from its name, and tell the user that the figures come from a dataset you looked up
in the catalogue. Search tips, how to pick a resource, the feed of newly added files and what to do if the search
call stops working are in [references/finding-datasets.md](references/finding-datasets.md).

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
Credit the Airport Authority, the Consumer Council, the Hospital Authority, the Housing Authority, MTR and the ferry
operators by name for their data. For data from the CSDI Portal, name the Government and the CSDI Portal as the source.
For Census and Statistics Department figures, name its website as the source.
