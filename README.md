<p align="center">
  <img src="assets/banner.svg" alt="HK Open Data Skills: agent skills for Hong Kong's public open data" width="100%">
</p>

# 🇭🇰 HK Open Data Skills

[![Validate](https://github.com/samsonllam/hk-open-data-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/samsonllam/hk-open-data-skills/actions/workflows/validate.yml)
[![Endpoint check](https://github.com/samsonllam/hk-open-data-skills/actions/workflows/endpoint-check.yml/badge.svg)](https://github.com/samsonllam/hk-open-data-skills/actions/workflows/endpoint-check.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17581/badge)](https://www.bestpractices.dev/projects/17581)

Agent skills that teach an AI agent how to query Hong Kong's public open data: weather,
air quality, buses, MTR, ferries, flights, border crossings, traffic, parking, A&E waiting
times, supermarket prices, schools, public facilities, tax allowances, official statistics,
holidays and more.

教 AI agent 查詢香港公開數據嘅 skills：天氣、空氣質素、巴士、港鐵、渡輪、航班、過關、交通、泊車、急症室輪候時間、超市格價、學校、公共設施、免稅額、統計數字、公眾假期等等。

**No API keys. No server. All data comes straight from official Hong Kong sources.**

Built for the open [Agent Skills](https://agentskills.io) format, so it works with
Claude Code, [OpenClaw](https://openclaw.ai) and other agents that load `SKILL.md` files.

> **Unofficial project.** Not affiliated with or endorsed by the Hong Kong SAR Government,
> MTR, RTHK or any data provider. See [Disclaimer](#disclaimer).

## What you can ask

Once a skill is installed, just ask in plain language (English or 中文):

- "而家荃灣有冇落雨？聽日使唔使帶遮？"
- "Next train from Admiralty to Tsuen Wan?"
- "中環附近邊個停車場仲有位？"
- "Which A&E has the shortest wait right now?"
- "下一個公眾假期係幾時？"
- "What's 1-month HIBOR today?"
- "而家羅湖過關多唔多人？"
- "Has CX255 departed? Which gate?"
- "旺角而家空氣質素點？"
- "邊間超市買洗頭水最平？"
- "四人家庭申請公屋入息限額係幾多？"
- "下一班去長洲嘅船幾點開？"
- "西隧定東隧快啲？"
- "今晚港灣道體育館仲有冇羽毛球場？"
- "附近邊度有公廁？邊度可以回收玻璃樽？"
- "今年基本免稅額係幾多？"
- "What is Hong Kong's latest unemployment rate?"
- "最近有冇食物回收？"
- "吐露港公路今晚有冇道路工程？"
- "呢間找換店有冇牌？"

## Skills

| Skill | What it covers | Source |
|-------|----------------|--------|
| 🌤️ `hk-weather` | Current weather, 9-day forecast, warnings, Heat Stress at Work Warning, readings by station, lightning, tides, sunrise/sunset, lunar calendar, climate history | Hong Kong Observatory, Labour Department |
| 🌫️ `hk-air-quality` | Air Quality Health Index by station, pollutant concentrations, AQHI forecast | Environmental Protection Department |
| 🚌 `hk-transport` | KMB, Citybus, GMB minibus, NLB, MTR and Light Rail arrival times; MTR fares | Operators via DATA.GOV.HK |
| ⛴️ `hk-ferry` | Ferry timetables, fares and piers; live ETA on Sun Ferry and HKKF routes; Macau and Mainland ferry arrivals and departures | Transport Department, ferry operators, Marine Department |
| ✈️ `hk-airport` | Flight arrivals and departures at Hong Kong International Airport | Airport Authority Hong Kong |
| 🛂 `hk-border` | How busy each land boundary control point is; daily passenger counts at every control point | Immigration Department |
| 🛃 `hk-immigration` | Visa-free access for HKSAR passports, visit visa rules for coming to Hong Kong, Immigration offices | Immigration Department |
| 🚧 `hk-traffic` | Latest special traffic news: accidents, closures, heavy traffic; driving times to the harbour crossings and major routes; roadworks with lane closures on high-speed roads; traffic camera pictures; speed camera sites | Transport Department |
| 🅿️ `hk-parking` | Real-time car park vacancy, government office car park hours and fees, on-street metered parking spaces, public EV chargers | Transport Department, Government Property Agency, Environmental Protection Department |
| 📍 `hk-geodata` | Place and address search, address lookup with coordinates, grid ↔ lat/long conversion | Lands Department, Digital Policy Office |
| 🧭 `hk-nearby` | Government facilities near a place: elderly centres, clinics, police and fire stations, post offices, libraries, Wi-Fi hotspots and more | Departments via the CSDI Portal |
| 🚻 `hk-amenities` | Public toilets, public markets, refuse collection points and other FEHD facilities | Food and Environmental Hygiene Department |
| ♻️ `hk-recycling` | Recycling bins and collection points by what they accept | Environmental Protection Department |
| 🏫 `hk-schools` | Kindergartens, primary, secondary and special schools by district, type, name or distance | Education Bureau |
| 🏥 `hk-hospital` | A&E waiting times at all 18 public hospitals; hospital addresses and coordinates; specialist outpatient waiting time for new cases; family medicine (general out-patient) clinic sessions and average quota | Hospital Authority |
| 🥫 `hk-food-safety` | Food alerts and allergy alerts: products the public is told not to eat, with brand, batch and best-before date | Centre for Food Safety |
| 📰 `hk-news` | Latest headlines (local, international, finance, sport); government press releases | RTHK, Information Services Department |
| 🛒 `hk-prices` | Supermarket and chain store prices and offers; petrol and diesel pump prices | Consumer Council |
| 🏢 `hk-housing` | Public rental housing income and asset limits; public housing estate profiles; HOS, PSPS and GSH court profiles; Housing Authority shopping centres | Hong Kong Housing Authority |
| 💰 `hk-finance` | HIBOR, exchange rates, interbank liquidity; bank branches and ATMs, reported bank scams, Coin Cart schedule; licensed money changers and remittance companies | HKMA, Customs and Excise Department |
| 🏠 `hk-mortgage` | Residential mortgage survey statistics; best lending rate | HKMA |
| 🧾 `hk-tax` | Salaries tax allowances, deduction limits, tax rates and tax reductions by year of assessment | Inland Revenue Department |
| 📊 `hk-statistics` | Population, CPI, unemployment, GDP, trade, household income and earnings | Census and Statistics Department |
| 💼 `hk-jobs` | Government job vacancies now advertised | Civil Service Bureau |
| 📅 `hk-holidays` | General (public) holidays | 1823 |
| 🏊 `hk-facilities` | Sports centres, pools, beaches, courts, pitches, BBQ sites; free booking sessions on SmartPLAY; recreation and sports programmes; beach water quality grades; free computers at public libraries | LCSD, Environmental Protection Department |
| 🎭 `hk-events` | Performances, exhibitions and other programmes at LCSD cultural venues; events on sale through URBTIX | LCSD |
| 🥾 `hk-hiking` | Country park hiking trails with length and difficulty; closed trails | Agriculture, Fisheries and Conservation Department |
| 🇭🇰 `hk-open-data` | All-in-one quick reference to everything above, and how to find a dataset that no skill covers | — |

The Claude Code plugin installs all of them. With the `skills` CLI or by hand, install only
what you need, or the `hk-open-data` skill for a compact overview of all sources.

## Install

### Claude Code plugin

This repository is also a Claude Code plugin marketplace. One plugin, `hk-open-data`,
carries every skill. In a Claude Code terminal session (needs `git`):

```
/plugin marketplace add samsonllam/hk-open-data-skills
/plugin install hk-open-data@hk-open-data-skills
```

Or from a shell:

```bash
claude plugin marketplace add samsonllam/hk-open-data-skills
claude plugin install hk-open-data@hk-open-data-skills
```

Restart Claude Code, or run `/reload-plugins` in a session that is already open, to load
the skills. Plugin skills are namespaced, for example `hk-open-data:hk-weather`.

The plugin has no pinned version, so an update brings the latest commit of this
repository, corrections included:

```bash
claude plugin update hk-open-data@hk-open-data-skills
```

Claude Code does not auto-update third-party marketplaces unless you turn it on under
`/plugin` > Marketplaces. Use either the plugin or the standalone skills below, not both,
or every skill is listed twice.

### `skills` CLI

With the [`skills`](https://www.npmjs.com/package/skills) CLI, for Claude Code and other agents:

```bash
# Choose interactively from all skills
npx skills add samsonllam/hk-open-data-skills

# Or install one skill
npx skills add samsonllam/hk-open-data-skills --skill hk-weather

# List what is available without installing
npx skills add samsonllam/hk-open-data-skills --list
```

### By hand

Copy any skill folder into your agent's skills directory, for example
`~/.claude/skills/hk-weather/` for Claude Code.

```bash
git clone https://github.com/samsonllam/hk-open-data-skills.git
cp -r hk-open-data-skills/hk-weather ~/.claude/skills/
```

Keep the clone itself outside `~/.claude/skills/`. Claude Code loads a whole clone found
there as the `hk-open-data` plugin, with every skill.

## How it works

Each skill is a folder with a `SKILL.md`: plain Markdown that tells the agent which
public endpoint to call (with `curl`), what the response fields mean, and how to present
the answer. There is no code to run and nothing to host. The agent needs to be able to
make HTTPS requests.

```
hk-transport/
├── SKILL.md                     # endpoints, fields, workflow
└── references/
    ├── mtr-stations.md          # generated from MTR open data
    └── lrt-stations.md
```

## Keeping it accurate

Public APIs change without notice, so the documentation is tested against the live services:

| Script | What it does |
|--------|--------------|
| `scripts/validate_skills.py` | Offline lint: frontmatter, links, README listing, plugin manifests |
| `scripts/check_endpoints.py` | Calls every documented endpoint and checks the response shape; also fetches every URL in the docs |
| `scripts/gen_stations.py` | Regenerates the MTR and Light Rail station tables from MTR's official CSV files |
| `scripts/gen_journey_time.py`, `gen_ferry_routes.py`, `gen_weather_stations.py`, `gen_csdi_layers.py` | Regenerate the other reference tables (journey time signs, ferry routes, weather stations, CSDI layers) from the providers' data |

All of them use only the Python 3.9+ standard library. A GitHub Actions workflow runs the
live check every week and opens an issue when something drifts.

```bash
python3 scripts/validate_skills.py
python3 scripts/check_endpoints.py
```

## Data sources and attribution

The skills only point to data; they do not copy or redistribute it. The data remains
the property of its providers.

| Source | Used by | Documentation |
|--------|---------|---------------|
| Hong Kong Observatory | `hk-weather` | [HKO Open Data](https://www.hko.gov.hk/en/abouthko/opendata_intro.htm) |
| Marine Department | `hk-weather`, `hk-ferry` | Real-time tide readings (see `hk-weather`); cross-boundary ferry [arrivals](https://data.gov.hk/en-data/dataset/hk-md-mardep-crossboundaryferryservices-arrive) and [departures](https://data.gov.hk/en-data/dataset/hk-md-mardep-crossboundaryferryservices-depart) |
| KMB / Long Win Bus | `hk-transport` | [Real-time arrival data](https://data.gov.hk/en-data/dataset/hk-td-tis_21-etakmb) |
| Citybus | `hk-transport` | [Real-time "Next Bus" data](https://data.gov.hk/en-data/dataset/ctb-eta-transport-realtime-eta) |
| Green minibus (Transport Department) | `hk-transport` | [Real-time arrival data of GMBs](https://data.gov.hk/en-data/dataset/hk-td-sm_7-real-time-arrival-data-of-gmb) |
| New Lantao Bus | `hk-transport` | [NLB bus service](https://data.gov.hk/en-data/dataset/nlb-bus-nlb-bus-service-v2) |
| MTR | `hk-transport` | [Next train](https://data.gov.hk/en-data/dataset/mtr-data2-nexttrain-data), [Light Rail](https://data.gov.hk/en-data/dataset/mtr-lrnt_data-light-rail-nexttrain-data), [stations and fares](https://data.gov.hk/en-data/dataset/mtr-data-routes-fares-barrier-free-facilities) |
| Transport Department | `hk-parking`, `hk-traffic`, `hk-ferry` | [Parking vacancy data](https://data.gov.hk/en-data/dataset/hk-dpo-datagovhk1-carpark-info-vacancy), [metered parking spaces](https://data.gov.hk/en-data/dataset/hk-td-msd_1-metered-parking-spaces-data), [Special Traffic News](https://data.gov.hk/en-data/dataset/hk-td-tis_19-special-traffic-news-v2), [journey time indicators](https://data.gov.hk/en-data/dataset/hk-td-sm_8-journey-time-indicators-v2), [roadworks](https://data.gov.hk/en-data/dataset/hk-td-tis_18-roadworks-location), [traffic snapshot images](https://data.gov.hk/en-data/dataset/hk-td-tis_2-traffic-snapshot-images), [speed enforcement camera housings](https://data.gov.hk/en-data/dataset/hk-td-tis_26-locations-of-sec), [ferry timetables and fare tables](https://data.gov.hk/en-data/dataset/hk-td-wcms_8-ferry-services-tt-ft), [routes and fares GeoJSON](https://data.gov.hk/en-data/dataset/hk-td-tis_23-routes-fares-geojson) |
| Sun Ferry | `hk-ferry` | [ETA](https://data.gov.hk/en-data/dataset/sunferry-eta-eta), [timetables](https://data.gov.hk/en-data/dataset/sunferry-timetables-timetables), [fares](https://data.gov.hk/en-data/dataset/sunferry-faretables-faretables) |
| Hong Kong & Kowloon Ferry | `hk-ferry` | [Routes, piers, ETA, timetables and fares](https://data.gov.hk/en-data/dataset/hkkf-hkkfdata-hkkf-eta-data) |
| The "Star" Ferry Company | `hk-ferry` | [Timetables and fare tables](https://data.gov.hk/en-data/dataset/starferry-starferry-ferry-service-timetables-and-fare-tables-of-star-ferry) |
| Lands Department | `hk-geodata` | [Location Search API](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-development-location-search-api), [coordinate transformation](https://www.geodetic.gov.hk/en/services/tform/tform.aspx) |
| Digital Policy Office | `hk-geodata` | [Address Lookup Service](https://data.gov.hk/en-data/dataset/hk-dpo-als_01-als) |
| Hospital Authority | `hk-hospital` | [A&E waiting time](https://data.gov.hk/en-data/dataset/hospital-hadata-ae-waiting-time), [hospital and clinic lists](https://data.gov.hk/en-data/dataset/hospital-hadata-health-care-facilities), [specialist outpatient waiting time](https://data.gov.hk/en-data/dataset/hospital-hadata-sop-waiting-time), [family medicine clinic quota](https://data.gov.hk/en-data/dataset/hospital-hadata-fmc-quota) |
| Centre for Food Safety | `hk-food-safety` | [Food alerts and allergy alerts](https://data.gov.hk/en-data/dataset/cfs-foodalert-foodalert) |
| RTHK | `hk-news` | [RSS feeds](https://news.rthk.hk/rthk/en/rss.htm) |
| Information Services Department | `hk-news` | [Press releases](https://data.gov.hk/en-data/dataset/hk-isd-gnmis-gnmis) |
| Environmental Protection Department | `hk-air-quality`, `hk-parking`, `hk-recycling`, `hk-facilities` | [Beach water quality grading](https://data.gov.hk/en-data/dataset/hk-epd-beachteam-beach-water-quality-grading), [EV chargers for public access](https://data.gov.hk/en-data/dataset/hk-epd-evcpateam-evc-1), [recyclable collection points](https://data.gov.hk/en-data/dataset/hk-epd-recycteam-waste-less-recyclable-collection-points-data), [current AQHI](https://data.gov.hk/en-data/dataset/hk-epd-airteam-current-aqhi-of-individual-air-quality-monitoring-stations), [past 24-hour AQHI](https://data.gov.hk/en-data/dataset/hk-epd-airteam-past24hr-aqhi-of-individual-air-quality-monitoring-stations), [pollutant concentrations](https://data.gov.hk/en-data/dataset/hk-epd-airteam-past24hr-pc-of-individual-air-quality-monitoring-stations), [forecast](https://data.gov.hk/en-data/dataset/hk-dpo-datagovhk2-city-dashboard-aqhi) |
| Airport Authority Hong Kong | `hk-airport` | [Flight information](https://data.gov.hk/en-data/dataset/aahk-team1-flight-info) |
| Immigration Department | `hk-border`, `hk-immigration` | [Land boundary control points waiting time](https://data.gov.hk/en-data/dataset/hk-immd-set28-land-boundary-control-points-waiting-time), [daily passenger traffic](https://data.gov.hk/en-data/dataset/hk-immd-set5-statistics-daily-passenger-traffic), [visa-free access](https://data.gov.hk/en-data/dataset/hk-immd-set3-statistic-personal-documentation-vfa), [visit visa requirements](https://data.gov.hk/en-data/dataset/hk-immd-set4-visit-visa-entry-permit-requirements-hksar), [offices](https://data.gov.hk/en-data/dataset/hk-immd-set2-address-and-working-hours-of-offices) |
| Consumer Council | `hk-prices` | [Online Price Watch](https://data.gov.hk/en-data/dataset/cc-pricewatch-pricewatch), [pump prices of auto-fuels](https://data.gov.hk/en-data/dataset/cc-oilprice-oilprice) |
| Hong Kong Housing Authority | `hk-housing` | [PRH income and asset limits](https://data.gov.hk/en-data/dataset/hk-housing-aas-prhicaslmt), [public housing estates, courts and shopping centres](https://data.gov.hk/en-data/dataset/hk-housing-eslocator-eslocator) |
| Hong Kong Monetary Authority | `hk-finance`, `hk-mortgage` | [HKMA API docs](https://apidocs.hkma.gov.hk/) |
| Customs and Excise Department | `hk-finance` | [Licensed money service operators](https://data.gov.hk/en-data/dataset/hk-customs-ced_stat-msos) |
| Government Property Agency | `hk-parking` | [Government car parks open for public use](https://data.gov.hk/en-data/dataset/hk-gpa-msd-gpa-psi-t-cp) |
| Labour Department | `hk-weather` | [Heat Stress at Work Warning](https://data.gov.hk/en-data/dataset/hk-ld-ohs-ohs-heat-stress-at-work-warning) |
| 1823 | `hk-holidays` | [Public holidays data](https://data.gov.hk/en-data/dataset/hk-dpo-statistic-cal) |
| Leisure and Cultural Services Department | `hk-facilities`, `hk-events` | [LCSD datasets](https://data.gov.hk/en-datasets/provider/hk-lcsd), [SmartPLAY sessions](https://data.gov.hk/en-data/dataset/hk-lcsd-facility-facility-bmtcvenue), [recreation programmes](https://data.gov.hk/en-data/dataset/hk-lcsd-prog-smartplay-prog), [library computers](https://data.gov.hk/en-data/dataset/hk-lcsd-lib-lib-computers), [cultural programmes](https://data.gov.hk/en-data/dataset/hk-lcsd-event-event-cultural), [URBTIX events](https://data.gov.hk/en-data/dataset/hk-lcsd-event-urbtix-event) |
| Food and Environmental Hygiene Department | `hk-amenities` | [Facility and service locations](https://data.gov.hk/en-data/dataset/hk-fehd-fehdlocatn-fehd-facility-and-service-locations), [public market information](https://data.gov.hk/en-data/dataset/hk-fehd-fehdmsms-market-information) |
| Agriculture, Fisheries and Conservation Department | `hk-hiking` | [Closed trails](https://data.gov.hk/en-data/dataset/hk-afcd-afcdlist-cpclosedtrailcsdi), [hiking trails](https://data.gov.hk/en-data/dataset/hk-afcd-afcdlist-hikingtrailscp) |
| Education Bureau | `hk-schools` | [School Location and Information](https://data.gov.hk/en-data/dataset/hk-edb-schinfo-school-location-and-information) |
| CSDI Portal (many departments) | `hk-nearby`, `hk-recycling`, `hk-hiking`, `hk-schools`, `hk-parking`, `hk-traffic`, `hk-finance` | [Terms and Conditions of Use](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC); the layers are listed in `hk-nearby` |
| Inland Revenue Department | `hk-tax` | [Allowances](https://data.gov.hk/en-data/dataset/hk-ird-ird_json-tax-allowance), [deductions](https://data.gov.hk/en-data/dataset/hk-ird-ird_json-tax-deduction), [tax rates](https://data.gov.hk/en-data/dataset/hk-ird-ird_json-tax-rate), [tax reduction](https://data.gov.hk/en-data/dataset/hk-ird-ird_json-tax-reduction) |
| Census and Statistics Department | `hk-statistics` | [Web tables, for example table 210-06101](https://data.gov.hk/en-data/dataset/hk-censtatd-tablechart-210-06101), [Important Notices](https://www.censtatd.gov.hk/en/page_31.html) |
| Civil Service Bureau | `hk-jobs` | [Government vacancies](https://data.gov.hk/en-data/dataset/hk-csb-csb-gov-vacancies) |
| DATA.GOV.HK | `hk-open-data` | [CKAN API guide](https://data.gov.hk/en/help/ckan-api-development-guide) |

Government data published through DATA.GOV.HK may be used for commercial and non-commercial
purposes free of charge, provided you identify the source, acknowledge the Government's
and the providing organisations' ownership of the intellectual property rights, and give
attribution to the Government, the providing organisation and DATA.GOV.HK. Read the
[DATA.GOV.HK Terms and Conditions](https://data.gov.hk/en/terms-and-conditions) before
building on it. The Airport Authority, the Consumer Council, the Hospital Authority, the
Housing Authority, MTR and the ferry operators (Sun Ferry, Hong Kong & Kowloon Ferry, Star
Ferry) are public bodies or operators, not government departments: credit them by name.

Three sources set their own conditions. Data taken from the CSDI Portal must name the
Government and the CSDI Portal as the source. The Census and Statistics Department asks you to
acknowledge its website as the source and to say so when you have changed a figure or a table.
The HKMA asks that its information is reproduced accurately, that the HKMA is named as the
source and that no endorsement is implied; HIBOR fixings belong to the Hong Kong Association
of Banks.

Some providers' own website notices are narrower than the DATA.GOV.HK terms: several allow
non-commercial use only, or require written permission to reproduce their content (the ferry
operators' website terms are examples, and they do not mention their open data feeds; the
Hospital Authority, the Government Property Agency and the Customs and Excise Department's
money service operator site have such notices too). If you build a commercial product, rely
on the DATA.GOV.HK terms for the datasets listed there and read the provider's notice for
anything that is not.

`hk-food-safety` also reads the Centre for Food Safety's own RSS feed of alerts, which is not
on DATA.GOV.HK, because the copy listed there has been months behind. The Centre's website
notice forbids reproducing its content without written authorisation: summarise an alert and
link to it.

RTHK news feeds are not on DATA.GOV.HK. RTHK news content is copyright RTHK: show headlines
with links, not full articles. RTHK's
[intellectual property notice](https://www.rthk.hk/copyright/index_e.html) limits use to
non-commercial personal or internal use and says hyperlinking to its website needs prior
written permission, so ask RTHK before building a public or commercial product on its feeds.

If you build something on these skills, credit the data source in what you show to users.

## Disclaimer

- This is an independent community project. It is not an official product of any data provider.
- Data is fetched live from third parties and may be delayed, incomplete or wrong.
  The documentation here may also lag behind API changes.
- Do not rely on it for safety-critical decisions. For emergencies call 999. For weather
  warnings follow the Hong Kong Observatory. A&E waiting times are estimates, not medical advice.
  Flight information is not a substitute for checking with the airline.
- Public housing limits are reference figures. Eligibility is decided by the Housing Authority.
- Tax figures and estimates are for reference only and are not tax advice. The Inland Revenue
  Department decides what you owe.
- Visa lists are general reference. Entry rules change: confirm with the Immigration Department
  or the destination's consulate before travelling.
- Facility lists, trail closures, timetables and vacancy lists can be out of date. Check with
  the operator or department before relying on them.
- Financial data is for information only and is not investment advice.
- Food alerts cover only the newest alerts the Centre for Food Safety has published. A product
  that is not listed is not thereby safe.
- The register of money service operators and the camera, roadworks and clinic lists are
  reference only. A name missing from a register is not proof that a business is unlicensed.
- The software is provided "as is" under the MIT License, without warranty of any kind.

## Contributing

Corrections and new skills are welcome, especially fixes for endpoints that changed.
See [CONTRIBUTING.md](CONTRIBUTING.md). Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).

Found a wrong field or a dead endpoint? [Open an issue](https://github.com/samsonllam/hk-open-data-skills/issues/new/choose).

## License

[MIT](LICENSE) for the skills and scripts in this repository. The data itself belongs to
its providers and is subject to their terms.
