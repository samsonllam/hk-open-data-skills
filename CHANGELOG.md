# Changelog

Notable changes to the skills. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and versions follow the scheme in [CONTRIBUTING.md](CONTRIBUTING.md#releases).

## [Unreleased]

## [1.3.1] - 2026-12-15

### Fixed

- **hk-hospital**: `to_minutes()` now reads the Chinese wait times (`分鐘`, `小時`, `少於 15 分鐘`), so it works on the
  `tc` and `sc` files the skill tells agents to use for Chinese output. Documents how `updateTime`, the
  `manageT*case` flags and the "managing multiple resuscitation cases" text differ by language, and adds a
  "Ranking All 18 Hospitals" section: which column to sort by, tie-breaks, how to treat St John Hospital's zero, and
  that the data is waiting time, not the number of people waiting. The check now runs the documented parser on all
  three language files.
- **hk-traffic**: the archive checks use the most recent day that has versions instead of always yesterday, because
  the DATA.GOV.HK archive can lag by a day. The skill says the same.

- **hk-finance**: Coin Cart schedule weeks with no service (Lunar New Year 2027) come with `address: null` and the
  notice `Service suspended` / `暫停服務` in `district`. The skill now says so and what to tell the user, and the
  weekly check accepts such a row instead of failing on it. Also documents that a cart can have two shorter records
  in one week and that `district` can carry trailing spaces.

## [1.3.0] - 2026-12-13

### Added

- **hk-food-safety** (new skill): food alerts and allergy alerts from the Centre for Food Safety, with product,
  brand, batch and best-before date. It reads both the Centre's RSS feed and the DATA.GOV.HK copy, because the copy
  has been months behind.
- **hk-traffic**: Highways Department roadworks with lane closures on roads of 70 km/h or above (in progress or
  starting within 12 hours), with a recipe for "roadworks on this road now or tonight" and what the list leaves out.
- **hk-traffic**: traffic camera pictures. Find the cameras nearest a point or on a named road and link the picture.
  Documents the "No Service" card, pictures that are stale under a fresh `Last-Modified`, and what an agent can and
  cannot say from a picture.
- **hk-traffic**: sites of speed enforcement camera housings, with coordinates from the department's CSDI layer.
- **hk-housing**: profiles of the courts sold under the Home Ownership Scheme, the Private Sector Participation
  Scheme and the Green Form scheme (district, sale phase, year of completion, blocks, flats, initial sale price),
  and Housing Authority shopping centres with their car park operators.
- **hk-finance**: the Customs and Excise register of licensed money service operators (money changers and
  remittance companies), with a name lookup that ignores case and the spelling of Limited, what a missing name does
  and does not mean, and a nearby search through the CSDI Portal.
- **hk-hospital**: family medicine clinics (the former general out-patient clinics): consultation sessions and the
  four-week average quota per clinic, joined to the clinic list, with how appointments are booked.
- **hk-parking**: Government Property Agency car parks open for public use: opening hours, fees and EV charger
  counts, with a name join to the vacancy data.
- **hk-weather**: the Labour Department's Heat Stress at Work Warning (工作暑熱警告): level, action code and times,
  and how it differs from the Hong Kong Heat Index.
- **hk-facilities**: Environmental Protection Department beach water quality grades (泳灘水質), with the beach list
  by season and how the names match the LCSD beaches file.
- **hk-facilities**: free computer workstations at Hong Kong Public Libraries by session (圖書館電腦), including the
  paging parameter needed to get every library.
- `scripts/check_endpoints.py`: a contract check for every new call (100 to 117 checks).

### Fixed

- **hk-ferry**: Sun Ferry replaced its Mui Wo timetable file on 11 December 2026. The last column is now `remarks`
  and times are 24-hour with the a.m./p.m. suffix kept. The timetable helper reads the new column name.
- **hk-hiking**: the trail search compares English names without regard to case. The hiking layer now has a trail
  whose name is not in capitals, which the search missed.

### Changed

- The weekly and manually started endpoint check now runs with `--strict`: a host that answers 403, 429 or 5xx, or
  times out, opens the drift issue. Before, such a host was only reported as `SKIP` and the run passed, so an API
  that started refusing every request went unnoticed. `--strict` tries each unreachable check a second time after a
  minute before counting it. Pull request runs are unchanged.
- The README link to npmjs.com is no longer fetched by the check. It answers HTTP 403 to every script and was the
  one permanent `SKIP`.

## [1.2.0] - 2026-12-09

### Added

- **hk-ferry** (new skill): Transport Department timetables and fare tables for the licensed ferry routes, live ETA
  from Sun Ferry and Hong Kong & Kowloon Ferry, Star Ferry frequencies and fares, ferry and kaito routes and piers,
  and the Marine Department arrival and departure board for Macau and Mainland ferries.
- **hk-immigration** (new skill): visa-free access for HKSAR passport holders, visit visa requirements for coming to
  Hong Kong, and Immigration offices with addresses, working hours and coordinates.
- **hk-nearby** (new skill): government facility lists with coordinates from the CSDI Portal through one
  distance-filter query: elderly centres, care homes, clinics, police and fire stations, AEDs, post offices,
  libraries, community halls, study rooms, Wi-Fi.HK hotspots, water dispensers and more.
- **hk-amenities** (new skill): public toilets, public markets and cooked food markets, refuse collection points,
  bathhouses, hawker bazaars, cemeteries and columbaria from the Food and Environmental Hygiene Department, with a
  nearest-facility recipe and the kinds of stalls in each market.
- **hk-recycling** (new skill): Environmental Protection Department recyclable collection points by waste type,
  distance and whether the public may use them.
- **hk-schools** (new skill): the Education Bureau's School Location and Information list (kindergartens, primary,
  secondary and special schools), with filter recipes.
- **hk-tax** (new skill): Inland Revenue Department salaries tax allowances, deduction limits, tax rates and tax
  reductions by year of assessment, with an estimate that follows the department's published formula.
- **hk-statistics** (new skill): headline Census and Statistics Department tables (population, CPI, unemployment,
  GDP, merchandise trade, median household income, median employment earnings) through the web table API, with a
  helper that asks for chosen series and periods only, and the steps to find and read any other table.
- **hk-jobs** (new skill): government job vacancies advertised by the Civil Service Bureau, with closing dates, pay
  and entry requirements.
- **hk-events** (new skill): cultural programmes at LCSD venues and the daily list of events on sale through URBTIX.
- **hk-hiking** (new skill): the Agriculture, Fisheries and Conservation Department's closed trail list and country
  park hiking trails with length, difficulty, start and finish points.
- **hk-traffic**: journey times from the Transport Department's roadside Journey Time Indicator signs to the three
  harbour crossings, the airport and major tunnel routes, with a generated sign and destination table.
- **hk-weather**: readings by station (temperature, maximum and minimum, humidity, wind, Hong Kong Heat Index, WBGT,
  15-minute UV), lightning counts by region, past-hour rainfall by station, visibility, predicted tides and the latest
  measured tide from the Observatory and the Marine Department. Station names are in a generated reference table.
- **hk-hospital**: waiting time for new case booking at specialist outpatient clinics, by cluster and specialty.
- **hk-parking**: on-street metered parking spaces with live vacant or occupied status, and public EV chargers by
  location, speed and socket standard, with availability for the sites that report it.
- **hk-border**: daily passenger traffic by control point, direction and passenger group since 2021, including the
  airport, West Kowloon and the ferry terminals.
- **hk-finance**: HIBOR fixings for all tenors, bank branch and ATM lists with server-side filters, the HKMA list of
  reported bank scams and the scam alert feed, the Coin Cart schedule and the register of stored value facility licensees.
- **hk-mortgage**: the best lending rate with its history.
- **hk-facilities**: SmartPLAY booking availability (free sessions of badminton, basketball, volleyball and tennis
  courts and turf soccer pitches for today and the next 7 days), and LCSD recreation and sports programmes with fee,
  quota, places left and enrolment dates.
- **hk-open-data**: quick reference for all of the above, and how to find a dataset that no skill covers through the
  DATA.GOV.HK catalogue, with the warning that such a dataset is unverified.
- `check_endpoints.py`: checks for all of the above.
- `scripts/gen_journey_time.py`, `gen_ferry_routes.py`, `gen_weather_stations.py` and `gen_csdi_layers.py` generate
  the new reference tables. `make tables` runs them, and the weekly endpoint check verifies the first three.

### Changed

- **hk-facilities** no longer says the data cannot show booking availability.
- **hk-finance**: `hibor_overnight` in the daily liquidity figures is not the overnight HIBOR fixing; the field
  description says so.
- README: terms of the CSDI Portal, the Census and Statistics Department and the HKMA; ferry operators are credited
  by name; disclaimers for tax, visa and facility information.
- The endpoint check job may run for 30 minutes instead of 20.

## [1.1.0] - 2026-12-09

### Added

- **hk-border** (new skill): how busy immigration clearance is at each land boundary control point, for
  residents and for visitors, from the Immigration Department. Status levels, not minutes.
- **hk-airport** (new skill): passenger and cargo arrivals and departures at Hong Kong International Airport,
  with status, terminal, check-in aisle, gate, baggage belt and arrival hall.
- **hk-traffic** (new skill): the Transport Department's Special Traffic News. The feed holds the latest
  announcement only, so the skill explains how to read the incident status and what cannot be concluded from it.
- **hk-air-quality** (new skill): AQHI and health risk by station, the past 24 hours, pollutant
  concentrations and the forecast, from the Environmental Protection Department.
- **hk-prices** (new skill): the Consumer Council's Online Price Watch (supermarket and chain store prices
  and offers) and auto-fuel pump prices.
- **hk-housing** (new skill): income and asset limits for a public rental housing application, and the
  profile of every public housing estate, from the Housing Authority.
- **hk-hospital**: the Hospital Authority hospital list with addresses and coordinates, and how to join it
  to the A&E waiting times to find the nearest A&E.
- **hk-geodata**: the Address Lookup Service, which returns latitude, longitude and district for a street
  address or building without a grid conversion.
- **hk-news**: HKSAR Government press release feeds in English and Chinese.
- **hk-transport**: MTR, Airport Express, Light Rail and MTR Bus fare files.
- `check_endpoints.py`: checks for all of the above; `fetch()` can send extra request headers (the Address
  Lookup Service needs `Accept: application/json`); helpers for XML, RSS and CSV sources.
- Claude Code plugin: the repository is now a plugin marketplace. `/plugin marketplace add samsonllam/hk-open-data-skills`,
  then `/plugin install hk-open-data@hk-open-data-skills`, installs every skill. `validate_skills.py` keeps the manifests
  in `.claude-plugin/` in step with the skill folders and fails if anything but skills would ship in the plugin.
- CI lints the maintenance scripts with ruff and checks the plugin manifests with `claude plugin validate`.
- `Makefile` with `test`, `lint`, `plugin`, `check` and `stations` targets.
- OpenSSF Best Practices badge (passing level) in the README.

### Changed

- `npx skills add` now lists the skills under an "Hk Open Data" group, taken from the plugin manifest, and its
  interactive picker shows that group instead of a search box. Skill names and installed files are unchanged.
- `SECURITY.md`: vulnerability reports get a first reply within 14 days.
- README: attribution also names DATA.GOV.HK, and the terms section says that some providers' own notices
  are narrower than the DATA.GOV.HK terms. RTHK's notice limits use to non-commercial and asks for written
  permission to link; `hk-news` says so too.

### Fixed

- **hk-transport**: during normal service, a Light Rail platform with no train due is listed with only its `platform_id`. Documented, and the live check no longer fails on it.
- **hk-parking**: a few vacancy entries have no `lastupdate`. Documented, and the live check now fails only when more than 5% of entries lack it.

## [1.0.1] - 2026-12-06

### Added

- README banner (`assets/banner.svg`).

### Fixed

- **hk-transport**: Light Rail returns `status: 2` with bare platform IDs after the last train. Documented, and the live check no longer fails overnight.

## [1.0.0] - 2026-12-06

First tagged release. Every skill was re-verified field by field against the live APIs and the providers'
specifications on 2026-12-06.

### Fixed

- **hk-transport**
  - Light Rail stop table: 60 of 61 entries were wrong and 14 stops were missing. Now generated from MTR open data.
  - MTR station table: 9 wrong entries (e.g. `HIM`→`HIK` Hin Keng, `SAP`→`SOH` South Horizons,
    Tsuen Wan Line `LAK`/`LCK` swapped, Sham Shui Po listed as `SKM`) and 5 missing stations.
    Kwun Tong Line no longer lists Tsuen Wan Line stations. Now generated from MTR open data.
  - NLB stops and ETA returned empty results through the v1 path. Switched to v2.
- **hk-geodata**
  - `geodata.gov.hk` no longer resolves. The Location Search API is now called on `www.map.gov.hk`.
  - The grid-to-WGS84 approximation was about 20 km off. Replaced with a formula accurate to
    about 40 m, and documented the Lands Department transformation API for precise results.
- **hk-hospital**
  - Hospital list: St John Hospital (Cheung Chau) was missing and Tang Shiu Kin Hospital was listed in error.
  - `manageT3case` does not exist. `t45p50` / `t45p95` (categories IV & V) were described as not reported.
  - `manageT1case` / `manageT2case` mean "currently managing such a case", not "accepts this category".
- **hk-parking**
  - `vacancy_type` values are `A` / `B` / `C` (actual number / flag only / closed), not A/L/F.
  - `data=info,vacancy` returns information only. The workflow now makes two calls and joins on `park_Id`.
  - Documented `vacancy: -1` (no data from the operator) and `opening_status`.
- **hk-finance**, **hk-mortgage**
  - Date filtering used `choose=by_date`, which returns HTTP 400. `choose` takes the name of the date field.
  - The exchange rate endpoint does support `sortby`.
- **hk-holidays**
  - The parsing example crashed on the UTF-8 byte order mark at the start of the response.
- **hk-weather**
  - Night-time icons 70–77 were mislabelled. `uvindex` is an empty string at night, not an object.
- **hk-facilities**
  - `facility-tc.json` is the tennis courts dataset, not a Traditional Chinese version.

### Added

- **hk-facilities**: swimming pools, beaches, fitness rooms, sports grounds, courts, pitches,
  barbecue sites and other LCSD datasets.
- **hk-parking**: `extent` (bounding box) and `lang` parameters, `category` and `vacancyUNL` fields.
- **hk-transport**: ETA field lists for Citybus, GMB and NLB; GMB `eta/stop` and timetable headways;
  MTR error handling; which way `UP` and `DOWN` run on each line; filtering bus ETAs by direction;
  Light Rail platforms whose service has ended.
- **hk-geodata**, **hk-parking**: distance helper and guidance for building a bounding box.
- **hk-weather**: structure of `warnsum`, `warningInfo` and `swt` with all warning codes;
  `month`/`day`/`year` filters for the astronomical and climate datasets.
- **hk-hospital**, **hk-holidays**: Simplified Chinese endpoints. Helper for parsing waiting time text.
- `scripts/check_endpoints.py`, `scripts/gen_stations.py`, `scripts/validate_skills.py`.
- Weekly GitHub Actions run that checks the live APIs and opens an issue on drift.
- `LICENSE`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue and pull request templates.

### Changed

- Removed hard-coded route and car park counts that had gone stale.
- RTHK feeds use `https://`.
- `hk-open-data` is now a compact quick reference that points to the single-topic skills.
- README: disclaimer, data source attribution and terms of use.

## Earlier history

February 2026, before this changelog and before any tagged release: first public version with
`hk-weather`, `hk-transport`, `hk-parking`, `hk-geodata`, `hk-hospital`, `hk-news`, `hk-finance`,
`hk-facilities`, `hk-holidays`, `hk-mortgage` and `hk-open-data`. See the git history for details.
