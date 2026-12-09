# Finding a Dataset That No Skill Covers

Use this only when nothing in `hk-open-data` and no `hk-*` skill answers the question. DATA.GOV.HK lists
several thousand datasets in a CKAN catalogue, and the catalogue can be searched without a key.

**A dataset found this way has not been verified by this project.** Its fields, units and
update times are not documented or checked here. Read its data dictionary before using it, and
tell the user that the figures come from a dataset you looked up in the catalogue.

## 1. Search

```bash
# fl=name,title keeps the answer to about 1 KB. Without fl, five results can exceed 400 KB
curl -s "https://data.gov.hk/en-data/api/3/action/package_search?q={KEYWORDS}&fl=name,title&rows=10"
```

`result.count` is the number of matches and `result.results[]` holds `{ name, title }`.
`name` is the dataset id for the next step.

- Join keywords with `+` (`q=ferry+timetable`). Every keyword must match, so start with one or
  two words and add more only when there are too many results
- **Always pass `fl`.** Without it every result carries all of its resources; one dataset has
  several hundred
- `rows` is the page size and `start` the offset. `rows=0` returns the count only
- Narrow with `fq`: `organization:{PROVIDER}` (for example `hk-censtatd`, `hk-td`),
  `groups:{CATEGORY}` (for example `health`, `transport`), `res_format:JSON` or `res_format:CSV`.
  Join several with a space
- **Search in English.** With `tc-data` in place of `en-data` in the address, English keywords
  still work and the titles come back in Chinese, but a Chinese keyword matched only when it
  was the whole title: `急症室` found nothing while `急症室等候時間` found the A&E dataset. A
  wildcard on the title does match part of a Chinese title: `q=title:*急症室*`
- The official guide names four supported calls: `package_list`, `package_show`, `group_list`
  and `group_show`. `package_search` answers today but is not on that list. If it stops, fetch
  all dataset ids (about 150 KB of names such as `hk-td-tis_5-real-time-parking-vacancy-data`)
  and filter them yourself:
  ```bash
  curl -s "https://data.gov.hk/en-data/api/3/action/package_list" | python3 -c "
  import json, sys
  print([n for n in json.load(sys.stdin)['result'] if '{KEYWORD}' in n])"
  ```
- An HTML page titled `Request Rejected` (with HTTP 200) means the gateway refused the request:
  check the parameters

## 2. From a dataset to a data URL

```bash
curl -s "https://data.gov.hk/en-data/api/3/action/package_show?id={DATASET_ID}" | python3 -c "
import json, sys
d = json.load(sys.stdin)['result']
print(d['title'], '|', d['organization']['title'], '|', d['update_frequency'])
print('data dictionary:', d['data_dictionary'])
for r in d['resources'][:40]:
    print(r['format'], '|', r['inLanguage'], '|', r['is_api'], '|', r['name'], '|', r['url'])
"
```

Usually 5 to 10 KB, but a dataset with hundreds of resources is several hundred KB: keep the
filter. An unknown id answers HTTP 404 with an HTML page. Replace `en-data` with `tc-data` or
`sc-data` for Chinese titles and names; the ids and URLs are the same.

- `resources[].url` is the address to call. Pick by `format` (`JSON`, `CSV`, `XML`, `GeoJSON`, …)
  and `inLanguage` (`en`, `zh-Hant`, `zh-Hans`; some datasets write `tc` and `sc`)
- **Not every `url` can be called as it stands.** `is_api` `N` is a file. `is_api` `Y` is an API
  address: it can hold placeholders such as `{stop_id}` or need parameters that only the data
  dictionary explains. `format` `API` with a `portal.csdi.gov.hk/geoportal/` address is a web
  page of the CSDI portal, not data
- `data_dictionary` is the provider's specification, often a PDF. Read it: never guess a field's
  meaning or unit from its name
- `update_frequency` is the provider's stated schedule (`Every 15 minutes`, `Monthly`, …), not
  proof that the file is fresh. Look for a timestamp in the data or the `Last-Modified` header
- Before reading a resource, check its size: `curl -sI {RESOURCE_URL}` or download it to a file
  and count the bytes. Sample the first lines, then filter
- Many resources are XLSX or PDF. Prefer the JSON, CSV or XML copy of the same dataset
- Earlier copies of a resource are in the historical archive (see "Historical Versions of Any
  DATA.GOV.HK File" in the skill)

## 3. What changed recently

```bash
# Files added, or moved to a new address, in the past 14 days. About 200 KB: print titles only
curl -s "https://data.gov.hk/filestore/feeds/data_rss_en.xml" | python3 -c "
import re, sys
for item in re.findall(r'<item>(.*?)</item>', sys.stdin.read(), flags=re.S)[:30]:
    print(re.search(r'<pubDate>(.*?)</pubDate>', item).group(1), '|', re.search(r'<title>(.*?)</title>', item, flags=re.S).group(1))
"
```

RSS 2.0 with `title`, `link`, `description` and `pubDate` (GMT) per item, newest first. The
`link` reads `https://data.gov.hk/en-data/dataset/{DATASET_ID}/resource/{RESOURCE_ID}`, so the
dataset id for `package_show` is in it. `data_rss_tc.xml` and `data_rss_sc.xml` are the Chinese
versions. The feed lists files, not datasets, so one upload of many files can fill most of it.
By its own description it covers files that are newly available or whose address changed: it
is not a log of every data refresh.

Guide: [CKAN API Development Guide](https://data.gov.hk/en/help/ckan-api-development-guide).
