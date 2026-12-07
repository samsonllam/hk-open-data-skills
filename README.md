<p align="center">
  <img src="assets/banner.svg" alt="HK Open Data Skills: agent skills for Hong Kong's public open data" width="100%">
</p>

# 🇭🇰 HK Open Data Skills

[![Validate](https://github.com/samsonllam/hk-open-data-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/samsonllam/hk-open-data-skills/actions/workflows/validate.yml)
[![Endpoint check](https://github.com/samsonllam/hk-open-data-skills/actions/workflows/endpoint-check.yml/badge.svg)](https://github.com/samsonllam/hk-open-data-skills/actions/workflows/endpoint-check.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17581/badge)](https://www.bestpractices.dev/projects/17581)

Agent skills that teach an AI agent how to query Hong Kong's public open data: weather,
buses, MTR, parking, A&E waiting times, holidays and more.

教 AI agent 查詢香港公開數據嘅 skills：天氣、巴士、港鐵、泊車、急症室輪候時間、公眾假期等等。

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

## Skills

| Skill | What it covers | Source |
|-------|----------------|--------|
| 🌤️ `hk-weather` | Current weather, 9-day forecast, warnings, sunrise/sunset, lunar calendar, climate history | Hong Kong Observatory |
| 🚌 `hk-transport` | KMB, Citybus, GMB minibus, NLB, MTR and Light Rail arrival times | Operators via DATA.GOV.HK |
| 🅿️ `hk-parking` | Real-time car park vacancy | Transport Department |
| 📍 `hk-geodata` | Place and address search, grid ↔ lat/long conversion | Lands Department |
| 🏥 `hk-hospital` | A&E waiting times at all 18 public hospitals | Hospital Authority |
| 📰 `hk-news` | Latest headlines (local, international, finance, sport) | RTHK |
| 💰 `hk-finance` | HIBOR, exchange rates, interbank liquidity | HKMA |
| 🏠 `hk-mortgage` | Residential mortgage survey statistics | HKMA |
| 📅 `hk-holidays` | General (public) holidays | 1823 |
| 🏊 `hk-facilities` | Sports centres, pools, beaches, courts, pitches, BBQ sites | LCSD |
| 🇭🇰 `hk-open-data` | All-in-one quick reference to everything above | — |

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

All three use only the Python 3.9+ standard library. A GitHub Actions workflow runs the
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
| KMB / Long Win Bus | `hk-transport` | [Real-time arrival data](https://data.gov.hk/en-data/dataset/hk-td-tis_21-etakmb) |
| Citybus | `hk-transport` | [Real-time "Next Bus" data](https://data.gov.hk/en-data/dataset/ctb-eta-transport-realtime-eta) |
| Green minibus (Transport Department) | `hk-transport` | [Real-time arrival data of GMBs](https://data.gov.hk/en-data/dataset/hk-td-sm_7-real-time-arrival-data-of-gmb) |
| New Lantao Bus | `hk-transport` | [NLB bus service](https://data.gov.hk/en-data/dataset/nlb-bus-nlb-bus-service-v2) |
| MTR | `hk-transport` | [Next train](https://data.gov.hk/en-data/dataset/mtr-data2-nexttrain-data), [Light Rail](https://data.gov.hk/en-data/dataset/mtr-lrnt_data-light-rail-nexttrain-data), [stations](https://data.gov.hk/en-data/dataset/mtr-data-routes-fares-barrier-free-facilities) |
| Transport Department | `hk-parking` | [Parking vacancy data](https://data.gov.hk/en-data/dataset/hk-dpo-datagovhk1-carpark-info-vacancy) |
| Lands Department | `hk-geodata` | [Location Search API](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-development-location-search-api), [coordinate transformation](https://www.geodetic.gov.hk/en/services/tform/tform.aspx) |
| Hospital Authority | `hk-hospital` | [A&E waiting time](https://data.gov.hk/en-data/dataset/hospital-hadata-ae-waiting-time) |
| RTHK | `hk-news` | [RSS feeds](https://news.rthk.hk/rthk/en/rss.htm) |
| Hong Kong Monetary Authority | `hk-finance`, `hk-mortgage` | [HKMA API docs](https://apidocs.hkma.gov.hk/) |
| 1823 | `hk-holidays` | [Public holidays data](https://data.gov.hk/en-data/dataset/hk-dpo-statistic-cal) |
| Leisure and Cultural Services Department | `hk-facilities` | [LCSD datasets](https://data.gov.hk/en-datasets/provider/hk-lcsd) |

Government data published through DATA.GOV.HK may be used for commercial and non-commercial
purposes free of charge, provided you identify the source and acknowledge the Government's
and the providing organisations' ownership of the intellectual property rights. Read the
[DATA.GOV.HK Terms and Conditions](https://data.gov.hk/en/terms-and-conditions) before
building on it. RTHK news content is copyright RTHK and is not covered by those terms:
show headlines with links, not full articles.

If you build something on these skills, credit the data source in what you show to users.

## Disclaimer

- This is an independent community project. It is not an official product of any data provider.
- Data is fetched live from third parties and may be delayed, incomplete or wrong.
  The documentation here may also lag behind API changes.
- Do not rely on it for safety-critical decisions. For emergencies call 999. For weather
  warnings follow the Hong Kong Observatory. A&E waiting times are estimates, not medical advice.
- Financial data is for information only and is not investment advice.
- The software is provided "as is" under the MIT License, without warranty of any kind.

## Contributing

Corrections and new skills are welcome, especially fixes for endpoints that changed.
See [CONTRIBUTING.md](CONTRIBUTING.md). Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).

Found a wrong field or a dead endpoint? [Open an issue](https://github.com/samsonllam/hk-open-data-skills/issues/new/choose).

## License

[MIT](LICENSE) for the skills and scripts in this repository. The data itself belongs to
its providers and is subject to their terms.
