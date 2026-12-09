# Changelog

Notable changes to the skills. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and versions follow the scheme in [CONTRIBUTING.md](CONTRIBUTING.md#releases).

## [Unreleased]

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
