---
name: hk-statistics
description: Look up Hong Kong's official headline statistics from the Census and Statistics Department (C&SD 政府統計處) web table API - population, the Consumer Price Index and inflation, the unemployment rate and labour force, GDP and GDP growth, external merchandise trade, median monthly household income and median monthly employment earnings - plus the pattern for any other C&SD table. Use when the user asks 香港有幾多人口, 通脹幾多 / 消費物價指數, 失業率, 本地生產總值 / GDP 增長, 出口 / 進口 / 貿易數字, 住戶入息中位數 or 人工中位數 / 就業收入中位數, or wants a time series of one of these. Figures are monthly, quarterly, half-yearly or annual releases tied to a reference period, some of them provisional; this is not live data.
license: MIT
---

# HK Statistics Skill

Official statistics from the Census and Statistics Department (C&SD 政府統計處) through its web
table API. One URL pattern serves several hundred tables. No API key needed.

Every figure belongs to a **reference period** and may be **provisional** or **revised**.
Always tell the user both (see [What to tell the user](#what-to-tell-the-user)).

## Two ways to call a table

```bash
# 1. The whole table, every period since the series began
curl -s "https://www.censtatd.gov.hk/api/get.php?id={TABLE_ID}&lang=en&full_series=1"
# 2. Only the series and periods you ask for
curl -s "https://www.censtatd.gov.hk/api/get.php?id={TABLE_ID}&lang=en&param={PARAM}"
```

- `lang` is `en`, `tc` or `sc`. It changes the title, the notes and the descriptions, never the codes
- **Form 1 is large**: 0.4 MB to 3.5 MB for the tables below, pretty-printed with one field per
  line. Save it to a file and filter it. Never read it whole
- **Form 2 returns a few KB.** `{PARAM}` is a JSON query compressed with LZ-String (the
  specification calls it an "encrypted string" that the website generates). The helper below
  builds it. Prefer this form for the tables listed in this skill
- One of `full_series=1` or `param` is required

### Helper for form 2

Save once, then call it for any table:

```bash
cat > /tmp/csd.py <<'EOF'
import json, sys, urllib.request

KEY = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-$"


def lz(text):
    """LZ-String compressToEncodedURIComponent, the encoding of the `param` value."""
    bits, seen, fresh, w, width, room = [], {}, set(), "", 2, 2

    def put(value, n):
        for _ in range(n):
            bits.append(value & 1)
            value >>= 1

    def tick():
        nonlocal width, room
        room -= 1
        if room == 0:
            room, width = 1 << width, width + 1

    def out(w):
        if w in fresh:
            fresh.discard(w)
            wide = ord(w) > 255
            put(int(wide), width)
            put(ord(w), 16 if wide else 8)
            tick()
        else:
            put(seen[w], width)
        tick()

    for c in text:
        if c not in seen:
            seen[c] = len(seen) + 3
            fresh.add(c)
        if w + c in seen:
            w += c
        else:
            out(w)
            seen[w + c] = len(seen) + 3
            w = c
    if w:
        out(w)
    put(2, width)
    bits += [0] * (6 - len(bits) % 6)
    return "".join(KEY[int("".join(map(str, bits[i:i + 6])), 2)] for i in range(0, len(bits), 6))


def get(table, start, sv, cv, lang="en"):
    query = {"cv": cv, "sv": sv, "period": {"start": start}, "id": table, "lang": lang}
    url = f"https://www.censtatd.gov.hk/api/get.php?id={table}&lang={lang}&param=" + lz(json.dumps(query))
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # the default Python agent gets HTTP 403
    return json.load(urllib.request.urlopen(request, timeout=60))


if __name__ == "__main__":
    table, start, sv = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
    cv = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
    data = get(table, start, sv, cv, sys.argv[5] if len(sys.argv) > 5 else "en")
    status = data["header"]["status"]
    if status["name"] != "Success":
        sys.exit(f"{status['description']}: {status.get('message')}")
    print(data["header"]["title"])
    for row in sorted(data["dataSet"], key=lambda r: (r["sv"], r["svDesc"], r["freq"], r["period"])):
        dims = [str(v) for k, v in row.items() if k.endswith("Desc") and k != "svDesc"]
        print(row["freq"], row["period"], row["sv"], row["svDesc"], *dims, "=", row["figure"], row["sd_value"])
    for note in data["header"]["tablenote"]:
        print("note:", note[:160])
EOF
```

Usage: `python3 /tmp/csd.py {TABLE_ID} {START} '{SV_JSON}' '{CV_JSON}' {LANG}` (the last two are optional).

```bash
# Unemployment rate, seasonally adjusted and not, since October last year
python3 /tmp/csd.py 210-06101 $(( $(date +%Y) - 1 ))10 '{"SAUR":["Rate_1dp_%_n"],"UR":["Rate_1dp_%_n"]}' '{"SEX":[]}'
# Inflation: Composite CPI, year-on-year change, 繁體中文
python3 /tmp/csd.py 510-60001 $(( $(date +%Y) - 1 ))10 '{"CC_CM_1920":["YoY_1dp_%_s"]}' '{}' tc
# Population (thousands)
python3 /tmp/csd.py 110-01001 $(( $(date +%Y) - 2 ))01 '{"POP":["Raw_K_1dp_per_n"]}' '{"SEX":[],"AGE":[]}'
# GDP: real year-on-year growth, quarter-to-quarter growth and the current-price level
python3 /tmp/csd.py 310-31001 $(( $(date +%Y) - 1 ))01 '{"CON":["YoY_1dp_%_s"],"SA1":["QoQ_1dp_%_s"],"CUR":["Raw_M_hkd_d"]}'
# Median monthly household income, all households and 4-person households
python3 /tmp/csd.py 130-06606 $(( $(date +%Y) - 1 ))01 '{"MED_DH_INC":["Raw_hkd_d"]}' '{"HHSIZE":["4"]}'
```

The query the helper sends, before compression:

```json
{"cv": {"SEX": []}, "sv": {"SAUR": ["Rate_1dp_%_n"]}, "period": {"start": "202601"}, "id": "210-06101", "lang": "en"}
```

- `sv` — required. Statistical variable code → list of presentation (`sp`) codes. A variable with
  an empty list returns nothing. A wrong code gives a `Fail` answer that names it
- `cv` — one key per classification (dimension) of the table, each with a list of codes.
  **Name every dimension.** `[]` returns the total only; `["F"]` returns the total and that code.
  A dimension you leave out is not filtered and its columns vanish from the rows, so they can no
  longer be told apart. Tables without dimensions take `{}`. An unknown code is ignored silently
- `period.start` — required, `YYYYMM`. Returns monthly, quarterly and half-yearly rows from that
  month on, plus annual rows from that year on. A 4-digit year returns annual rows only.
  `period.end` is optional and takes the same forms
- A successful form 2 answer repeats the decoded query in `header.status.param` (an empty `cv`
  comes back as `[]`). Use it to confirm the server understood the request

## Headline tables

Titles are exactly as the API returns them (`lang=en` and `lang=tc`).

| Table ID | Title | 標題 | `freq` in the rows | Updated | Dimensions (`cv`) |
|----------|-------|------|--------------------|---------|-------------------|
| `110-01001` | Population by sex and age group | 按性別及年齡組別劃分的人口 | `H` | Half-yearly | `SEX`, `AGE` |
| `510-60001` | Consumer Price Indices (October 2019 – September 2020 = 100) | 消費物價指數（2019年10月至2020年9月 = 100） | `M`, `Y` | Monthly | none |
| `210-06101` | Statistics on labour force, employment, unemployment and underemployment | 勞動人口、就業人口、失業人口及就業不足人口的統計數字 | `M3M`, `Y` | Monthly | `SEX` |
| `310-31001` | Gross Domestic Product (GDP), implicit price deflator of GDP and per capita GDP | 本地生產總值、本地生產總值內含平減物價指數及按人口平均計算的本地生產總值 | `Q`, `Y` | Quarterly | none |
| `410-50001` | External merchandise trade aggregate figures | 對外商品貿易總計數字 | `M`, `Y` | Monthly | none |
| `130-06606` | Median monthly household income by household size | 按住戶人數劃分的家庭住戶每月入息中位數 | `Q`, `Y` | Quarterly | `HHSIZE` |
| `210-06314` | Median monthly employment earnings of employed persons by age and sex | 按年齡及性別劃分的就業人士每月就業收入中位數 | `M3M`, `Y` | Monthly | `AGE`, `SEX` |

"Updated" is the update frequency in the DATA.GOV.HK catalogue. The base period in the CPI title
and the reference year in the GDP descriptions (`2024`) move when C&SD rebases a series. If a
code below starts to return `Fail`, read the table's dictionary again (see
[Any other table](#any-other-table)).

### Series in each table

`sv` is the variable, `sp` the presentation. The row's `svDesc` holds the text of the
presentation, which is the **unit**. The row does not carry the name of the variable: take it
from this table.

| Table | `sv` | Variable | `sp` → `svDesc` (unit) |
|-------|------|----------|------------------------|
| `110-01001` | `POP` | Population | `Raw_K_1dp_per_n` → `Number ('000)`; `Prop_1dp_%_n` → `% of total population` |
| `510-60001` | `CC_CM_1920` | Composite Consumer Price Index | `Raw_1dp_idx_n` → `Index`; `YoY_1dp_%_s` → `Year-on-year % change`; `MoM_1dp_%_s` → `Month-to-month % change` |
| `510-60001` | `A_CM_1920` | Consumer Price Index (A) | same three as the Composite CPI |
| `510-60001` | `B_CM_1920` | Consumer Price Index (B) | same three |
| `510-60001` | `C_CM_1920` | Consumer Price Index (C) | same three |
| `210-06101` | `SAUR` | Unemployment rate (seasonally adjusted) | `Rate_1dp_%_n` → `(%)` |
| `210-06101` | `UR` | Unemployment rate | `Rate_1dp_%_n` → `(%)` |
| `210-06101` | `UE` | Unemployed persons | `Raw_K_1dp_per_n` → `No. ('000)` |
| `210-06101` | `UDR` | Underemployment rate | `Rate_1dp_%_n` → `(%)` |
| `210-06101` | `UDE` | Underemployed persons | `Raw_K_1dp_per_n` → `No. ('000)` |
| `210-06101` | `LF` | Labour force | `Raw_K_1dp_per_n` → `No. ('000)`; `YoY_1dp_%_s` → `Year-on-year % change` |
| `210-06101` | `LFPR` | Labour force participation rate | `Rate_1dp_%_n` → `(%)` |
| `210-06101` | `EM` | Employed persons | `Raw_K_1dp_per_n` → `No. ('000)` |
| `310-31001` | `CUR` | GDP at current market prices | `Raw_M_hkd_d` → `HK$ million`; `YoY_1dp_%_s` → `Year-on-year % change` |
| `310-31001` | `CON` | GDP in chained (2024) dollars | `Raw_M_hkd_d` → `HK$ million`; `YoY_1dp_%_s` → `Year-on-year % change` |
| `310-31001` | `SA1` | Seasonally adjusted GDP in chained (2024) dollars | `QoQ_1dp_%_s` → `Quarter-to-quarter % change` |
| `310-31001` | `DEF` | Implicit price deflator of GDP | `Raw_1dp_idx_n` → `Index (Year 2024=100)`; `YoY_1dp_%_s` → `Year-on-year % change` |
| `310-31001` | `CURPGDP` | Per capita GDP at current market prices | `Raw_hkd_d` → `HK$`; `YoY_1dp_%_s` → `Year-on-year % change` |
| `310-31001` | `CONPGDP` | Per capita GDP in chained (2024) dollars | `Raw_hkd_d` → `HK$`; `YoY_1dp_%_s` → `Year-on-year % change` |
| `410-50001` | `VAL_IM` | Imports | `Raw_M_hkd_d` → `HK$ million`; `YoY_1dp_%_s` → `Year-on-year % change` |
| `410-50001` | `VAL_TX` | Total exports | `Raw_M_hkd_d` → `HK$ million`; `YoY_1dp_%_s` → `Year-on-year % change` |
| `410-50001` | `VAL_TT` | Total trade | `Raw_M_hkd_d` → `HK$ million` |
| `410-50001` | `BAL` | Merchandise trade balance | `Raw_M_hkd_d` → `HK$ million` |
| `130-06606` | `MED_DH_INC` | Median monthly household income | `Raw_hkd_d` → `HK$` |
| `210-06314` | `MDNMEEEM` | Median monthly employment earnings of employed persons | `Raw_hkd_d` → `HK$` |

Which series answers which question:

- **Inflation 通脹** — `CC_CM_1920` with `YoY_1dp_%_s`. The table's own note says the
  year-on-year change in the Composite CPI "is generally taken to reflect overall consumer price
  inflation". CPI(A), (B) and (C) are for households in the relatively low, medium and relatively
  high expenditure ranges
- **Unemployment rate 失業率** — `SAUR` is the seasonally adjusted rate, `UR` is not adjusted. Give
  the seasonally adjusted one and say so. `SAUR` has no breakdown by sex and no annual figure
  (its `Y` rows are empty with `N.A.`; the note says seasonal adjustment does not apply to
  annual averages). For a whole year or for men and women separately use `UR`
- **GDP growth 經濟增長** — `CON` with `YoY_1dp_%_s` is the real (volume) change on a year earlier;
  `SA1` is the seasonally adjusted change on the previous quarter; `CUR` is GDP at current
  market prices, which also moves with prices
- **Trade 貿易** — the note says imports are c.i.f. values and total exports f.o.b. values.
  The table covers merchandise (goods) only
- **Income and earnings** — both medians come from the General Household Survey. Household income
  counts the cash income of all members; employment earnings are per employed person.
  Read the notes in `header.tablenote` before explaining what is included

Dimension codes:

- `SEX`: `M` Male 男性, `F` Female 女性
- `AGE` in `110-01001`: five-year groups `0-4`, `5-9`, … `80-84`, then `85_and_over`
- `AGE` in `210-06314`: `15-24`, `25-34`, `35-44`, `45-54`, `55-59`, `60_and_over`
- `HHSIZE`: `1`, `2`, `3`, `4`, `5`, `5_and_over`, `6_and_over`
- The total of a dimension has the code `""` and the description `Total`, also with `lang=tc` and `lang=sc`

## Response Format

```json
{
  "header": {
    "status": {
      "name": "Success",
      "code": 0,
      "description": "Query success",
      "param": { "cv": { "SEX": [] }, "sv": { "SAUR": ["Rate_1dp_%_n"] }, "period": { "start": "202610" }, "id": "210-06101", "lang": "en" },
      "apiHelp": "https://www.censtatd.gov.hk/en/web_table.html?id=210-06101&api_popup=1"
    },
    "title": "Statistics on labour force, employment, unemployment and underemployment",
    "tablenote": ["Number of persons are rounded to the nearest hundred. ...", "Unemployment rate  (seasonally adjusted) refers to ...", "p Provisional figure"],
    "source": "General Household Survey Section (3), Census and Statistics Department (Enquiry telephone no. : 2887 5508  Enquiry e-mail : ghs@censtatd.gov.hk)",
    "count": { "noOfRecords": 1, "started": "2026-12-09T09:25:16+00:00", "finished": "2026-12-09T09:25:16+00:00", "durationSeconds": 0.113961 }
  },
  "dataSet": [
    { "SEX": "", "SEXDesc": "Total", "freq": "M3M", "period": "202610", "sv": "SAUR", "svDesc": "(%)", "figure": 3.8, "sd_value": "p" }
  ]
}
```

**`dataSet` rows** are flat. One row is one figure:

| Field | Meaning |
|-------|---------|
| `{DIM}`, `{DIM}Desc` | One pair per dimension of the table (`SEX` and `SEXDesc`, …): code and description. Absent in tables without dimensions |
| `freq` | Frequency of the row. See below |
| `period` | Reference period. Its form depends on `freq` |
| `sv` | Statistical variable code |
| `svDesc` | Description of the presentation: the unit or the kind of change |
| `figure` | The number, or `""` when there is none |
| `sd_value` | Marks on the figure, comma-separated (`p`, `r`, `N.A.`, `-`, `-,r`, …), or `""` |

**`freq` and `period`:**

| `freq` | `period` | Reads as |
|--------|----------|----------|
| `Y` | `2025` | The year |
| `H` | `202606`, `202612` | Mid-year (`06`), year-end (`12`) |
| `Q` | `202609` | The quarter ending in that month: `03` Q1, `06` Q2, `09` Q3, `12` Q4 |
| `M` | `202610` | The month |
| `M3M` | `202610` | The moving three-month period **ending** in that month: `202610` is August to October 2026 |

**`header`:**
- `status.name` is `Success` or `Fail`. Check it first: **errors come back as HTTP 200**
- `title`, `tablenote[]` (definitions, then one line per mark used in the rows), `source`
  (the C&SD section with its enquiry telephone and e-mail)
- `count.noOfRecords` equals the length of `dataSet`. `count.started` is when the server ran the
  query, in UTC. It is not the release date of the figures: the response has no release date
- `status.param` appears in form 2 answers only

## Edge Cases

- **Rows are not in date order.** Months come back as `202601`, `202610`, `202602`, …
  Never take the last row as the latest: sort by `period` within one `freq`, or use the helper
- **Annual and sub-annual rows are mixed.** A request from `202501` also returns `freq: "Y"`
  rows for 2025. Filter on `freq` before picking the latest. The latest annual figure is older
  than the latest monthly one
- **Same `sv`, several rows.** A variable comes back once per presentation (index and year-on-year
  change, number and percentage) and once per dimension code. Match `sv`, `svDesc`, `freq` and
  every dimension code. In `110-01001` a loose filter returns `100` (% of total population)
  instead of the population
- **Empty figures.** `figure` is `""` with `sd_value` `N.A.` (not available) or `-` (not
  applicable). Per capita GDP is annual only: its quarterly rows are empty with `-`, and so are
  the annual rows of `SA1`
- **Marks.** `p` is provisional and `r` revised in the tables above; other marks such as `[φ3]`
  flag a change of less than 0.05%. Every mark used in the rows is explained by a line in
  `header.tablenote` that starts with the mark (`p Provisional figure`, `p 臨時數字`)
- **`svDesc` is translated** (`Year-on-year % change` → `按年變動百分率`, `No. ('000)` → `千人`) and
  the row has no `sp` code. To tell presentations apart in a Chinese answer, ask for one `sp`
  per variable, or select the rows with `lang=en` first
- Notes in `tablenote` contain tab characters and runs of spaces. Tidy them before showing
- **Types vary.** `figure` is an integer or a float (`4`, not `4.0`). Dimension codes can be
  numbers in form 1 (`"HHSIZE": 4`) and come back as you sent them in form 2. Compare codes as text
- **Errors.** `status.name` `Fail`, `code` `1`, and `message[]` such as
  `Table ID (999-99999) is not defined`, `Parameter is not defined` (neither `full_series=1` nor
  `param`), `Statistic code (XXX) is not defined`. There is no `dataSet` key in a failed answer
- **HTTP 403 from Python.** The site refused the default `Python-urllib` user agent on every
  form 2 request tried (form 1 sometimes got through). Send another `User-Agent`, as the helper
  does. Plain `curl` works
- Answers carry `cache-control: public, max-age=600`. The figures change only on release days,
  so do not poll

## Any other table

The catalogue lists several hundred C&SD tables with this API. Use only an ID you found through
the steps below, and tell the user that the table is outside the verified list of this skill.

1. Find the table ID in the DATA.GOV.HK catalogue. Use English keywords joined with `+`
   (`median+household+income`); every keyword must match, so start with one or two.
   `res_format:JSON` keeps the C&SD datasets that list a JSON resource:
   ```bash
   curl -s "https://data.gov.hk/en-data/api/3/action/package_search?q={KEYWORDS}&fq=organization:hk-censtatd+res_format:JSON&fl=name,title&rows=20"
   ```
   Titles read `{Subject} - Table {TABLE_ID} : {Table title}` and names
   `hk-censtatd-tablechart-{table id}`. Take the ID from the title. A result without "Table" in
   its title is not a web table. A call without `full_series=1` or `param` is a cheap test of an
   ID: a valid one answers only `Parameter is not defined`.
2. Read the table's data dictionary. The department's API help page
   (`https://www.censtatd.gov.hk/en/web_table.html?id={TABLE_ID}&api_popup=1`, also given in
   `status.apiHelp`) builds its dictionary in the browser from this file (about 20 to 30 KB;
   `/tc/` and `/sc/` versions exist):
   ```bash
   curl -s "https://www.censtatd.gov.hk/data/en/table_{TABLE_ID}_lang.json" | python3 -c "
   import json, sys
   d = json.load(sys.stdin)
   print(d['tb_title'])
   for sv, v in d['sv_list'].items():
       print('sv', sv, '=', v['def_stat_desc'], {sp: p['def_stat_pres_desc'] for sp, p in v['sp_list'].items()})
   for cv, v in d['cv_list'].items():
       if v['is_time_series'] != '1':
           print('cv', cv, '=', v['def_class_desc'], [(c, x['def_class_code_desc']) for g in v['ccg_list'].values() for c, x in g['cc_list'].items()][:30])
   "
   ```
   `sv_list` gives each variable's name and its `sp` codes; `cv_list` gives the dimensions
   (skip the ones with `is_time_series` `"1"`: they are the period). This file belongs to the
   website and is not part of the published API. If it stops answering, use form 1 and tell the
   user that the variable codes could not be explained.
3. Call the table with the helper, naming every dimension in `cv`. Or download form 1 and
   summarise it before filtering:
   ```bash
   curl -s -o /tmp/csd_table.json "https://www.censtatd.gov.hk/api/get.php?id={TABLE_ID}&lang=en&full_series=1"
   python3 -c "
   import json
   d = json.load(open('/tmp/csd_table.json'))
   print(d['header']['status'], d['header'].get('title'))
   last = {}
   for r in d.get('dataSet', []):
       dims = tuple(str(v) for k, v in r.items() if k not in ('freq', 'period', 'sv', 'svDesc', 'figure', 'sd_value') and not k.endswith('Desc'))
       if all(c == '' for c in dims) and r['period'] >= last.get((r['sv'], r['svDesc'], r['freq']), r)['period']:
           last[(r['sv'], r['svDesc'], r['freq'])] = r
   for key, r in last.items():
       print(*key, r['period'], '=', r['figure'], r['sd_value'])
   "
   ```
   This prints the latest total row of every series. A small table to try it on (about 430 KB):
   `https://www.censtatd.gov.hk/api/get.php?id=130-06606&lang=en&full_series=1`

## What to tell the user

- **The reference period, in words**: "3.8% in August to October 2026", "7,518,300 at mid-2026",
  "third quarter of 2026". Never give a figure without it
- **Provisional or revised**: if `sd_value` contains `p` or `r`, say "provisional" or "revised"
  (臨時數字 / 修訂數字). These figures change in later releases
- **Which series**: "seasonally adjusted", "Composite CPI, year-on-year", "in chained dollars
  (real terms)", "all households". The unit comes from `svDesc`: `Number ('000)` means thousands,
  so `7518.3` is about 7.52 million
- The data cannot say when the next figure will be published
- Monthly household income and employment earnings are medians rounded to the nearest hundred
  dollars (stated in the notes)
- Use 📊, and keep C&SD's own wording for definitions: quote `header.tablenote` rather than
  explaining a term from memory

Source: Census and Statistics Department. Acknowledge "Census and Statistics Department, HKSAR
Government" as the source and say so if you changed or combined the figures.
Specification: [API enquiry for the Web table in C&SD website](https://www.censtatd.gov.hk/datagovhk/WT_data_dict_en.pdf).
Dataset pages follow the pattern `https://data.gov.hk/en-data/dataset/hk-censtatd-tablechart-{TABLE_ID}`,
for example [Table 210-06101](https://data.gov.hk/en-data/dataset/hk-censtatd-tablechart-210-06101).
Terms: [C&SD Important Notices](https://www.censtatd.gov.hk/en/page_31.html).
