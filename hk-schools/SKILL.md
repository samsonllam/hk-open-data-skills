---
name: hk-schools
description: Look up Hong Kong schools from the Education Bureau's School Location and Information list - every kindergarten, kindergarten-cum-child care centre, primary, secondary and special school with name, address, district, coordinates, finance type (government, aided, Direct Subsidy Scheme, private, ESF, international), session, student gender, religion, phone and website. Use when the user asks which schools are near a place or in a district, for a school's address, phone or website, or for a list by type - 附近有邊啲小學 / 中學 / 幼稚園, 沙田區直資中學, 官立小學, 國際學校, 特殊學校, 男校 / 女校, 呢間學校地址電話. A directory only - no fees, vacancies, admission results, school nets, banding or rankings.
license: MIT
---

# HK Schools Skill

The Education Bureau's (EDB 教育局) list of schools with coordinates. No API key needed.

It is a directory: where a school is and what kind it is. It has no fees, vacancies,
admission or school net information, no banding and no medium of instruction.

## Data Source

```bash
# CSV, about 1.9 MB
curl -s "https://www.edb.gov.hk/attachment/en/student-parents/sch-info/sch-search/sch-location-info/SCH_LOC_EDB.csv"
# JSON, about 4.3 MB, same rows
curl -s "https://www.edb.gov.hk/attachment/en/student-parents/sch-info/sch-search/sch-location-info/SCH_LOC_EDB.json"
```

**One file with every school, a few thousand rows. There is no server-side filter: pipe it
into a script and never read it whole.** Prefer the CSV: it is less than half the size.

The same rows are also on the CSDI Portal as 16 separate layers, one per school category
(see [CSDI Alternative](#csdi-alternative)). This skill uses the Education Bureau file as the
main source because one download answers a question that spans categories ("primary schools
near me" covers seven of them), it is the bureau's own copy, and its specification defines
every column and code. Use a CSDI layer when a small server-filtered answer for one category
is enough.

### Columns

Every column comes twice, in English and in Chinese. The CSV starts with a byte order mark:
decode it as `utf-8-sig`. In the CSV every value is text; in the JSON `SCHOOL NO.` and the
coordinates are numbers.

| Column | 中文欄位 | Meaning and values |
|--------|----------|--------------------|
| `SCHOOL NO.` | (same column) | School number. One number per session of a school |
| `ENGLISH CATEGORY` | `中文類別` | School category, see below |
| `ENGLISH NAME` | `中文名稱` | School name. Schools without a Chinese name have the English name in `中文名稱` |
| `ENGLISH ADDRESS` | `中文地址` | Address. Some `中文地址` values are in English |
| `LONGITUDE`, `LATITUDE` | `經度`, `緯度` | WGS84 position in decimal degrees |
| `EASTING`, `NORTHING` | `坐標東`, `坐標北` | Hong Kong 1980 Grid coordinates in metres |
| `STUDENTS GENDER` | `就讀學生性別` | `CO-ED` 男女, `BOYS` 男, `GIRLS` 女 |
| `SESSION` | `學校授課時間` | `WHOLE DAY` 全日, `A.M.` 上午, `P.M.` 下午, `EVENING` 夜校 |
| `DISTRICT` | `分區` | One of the 18 districts, upper case: `SHA TIN` 沙田區, `CENTRAL AND WESTERN` 中西區, `YAU TSIM MONG` 油尖旺區 ... The Chinese value ends in 區 |
| `FINANCE TYPE` | `資助種類` | `GOVERNMENT` 官立, `AIDED` 資助, `DIRECT SUBSIDY SCHEME` 直接資助計劃, `CAPUT` 按位津貼, `PRIVATE` 私立, `PRIVATE INDEPENDENT SCH SCHEME` 私立獨立學校計劃, `ENGLISH SCHOOLS FOUNDATION` 英基學校協會 |
| `SCHOOL LEVEL` | `學校類型` | `KINDERGARTEN` 幼稚園, `KINDERGARTEN-CUM-CHILD CARE CENTRES` 幼稚園暨幼兒中心, `PRIMARY` 小學, `SECONDARY` 中學 |
| `TELEPHONE` | `聯絡電話` | Phone number, usually 8 digits. Some rows have a space in the middle or two numbers joined by `,`, `/` or `;` |
| `FAX NUMBER` | `傳真號碼` | Fax number |
| `WEBSITE` | `網頁` | Web address |
| `RELIGION` | `宗教` | `PROTESTANTISM / CHRISTIANITY` 基督教, `CATHOLICISM` 天主教, `BUDDHISM` 佛教, `TAOISM` 道教, `CONFUCIANISM` 孔教, `CONFUCIANISM,BUDDHISM & TAOISM` 儒釋道三教, `ISLAM` 伊斯蘭教, `SIKH` 錫克教, `OTHERS` 其他, `NOT APPLICABLE` 不適用 |

### Categories

| `ENGLISH CATEGORY` | `中文類別` |
|--------------------|------------|
| `Government Primary Schools` | `官立小學` |
| `Aided Primary Schools` | `資助小學` |
| `Direct Subsidy Scheme Primary Schools` | `直接資助計劃小學` |
| `Private Primary Schools` | `私立小學` |
| `English Schools Foundation (Primary)` | `英基學校協會（小學）` |
| `International Schools (Primary)` | `國際學校（小學）` |
| `Government Secondary Schools` | `官立中學` |
| `Aided Secondary Schools` | `資助中學` |
| `Direct Subsidy Scheme Secondary Schools` | `直接資助計劃中學` |
| `Caput Secondary Schools` | `按位津貼中學` |
| `Private Secondary Schools (Day/Evening)` | `私立中學（日校 / 夜校）` |
| `English Schools Foundation (Secondary)` | `英基學校協會（中學）` |
| `International Schools (Secondary)` | `國際學校（中學）` |
| `Aided Special Schools` | `資助特殊學校` |
| `Kindergartens` | `幼稚園` |
| `Kindergarten-cum-child Care Centres` | `幼稚園暨幼兒中心` |

- **Special schools are a category, not a level.** Their `SCHOOL LEVEL` is `PRIMARY` or
  `SECONDARY`: find them with `ENGLISH CATEGORY` = `Aided Special Schools`. A filter on
  `SCHOOL LEVEL` alone therefore includes special schools and international schools. Show the
  category with each school, or exclude those categories when the user means ordinary local schools
- **International schools are a category, not a finance type.** Their `FINANCE TYPE` is `PRIVATE`
- Direct Subsidy Scheme (直資) schools: `FINANCE TYPE` = `DIRECT SUBSIDY SCHEME`

## A Row Is Not a School

One school appears on several rows: one row per session (`A.M.`, `P.M.`, `WHOLE DAY`), and a
kindergarten that is also a child care centre appears again under the second category. The
file has far more rows than schools. **Group the rows by name and address before counting or
listing**, and collect the sessions:

```bash
curl -s "https://www.edb.gov.hk/attachment/en/student-parents/sch-info/sch-search/sch-location-info/SCH_LOC_EDB.csv" | python3 -c "
import csv, io, sys
rows = csv.DictReader(io.StringIO(sys.stdin.buffer.read().decode('utf-8-sig')))
schools = {}
for r in rows:
    if r['DISTRICT'] == 'SHA TIN' and r['SCHOOL LEVEL'] == 'PRIMARY':          # the filter
        s = schools.setdefault((r['ENGLISH NAME'], r['ENGLISH ADDRESS']), dict(r, sessions=set()))
        s['sessions'].add(r['學校授課時間'])
print(len(schools), 'schools')
for s in sorted(schools.values(), key=lambda s: s['ENGLISH NAME']):
    print(s['中文名稱'], '|', s['資助種類'], '|', s['就讀學生性別'], '|', '、'.join(sorted(s['sessions'])), '|', s['中文地址'], '|', s['聯絡電話'])
"
```

A school with two campuses has two addresses and stays as two entries, which is what a user
looking for a location wants.

## Filter Recipes

Change the line marked `# the filter` in the script above:

| Question | Filter |
|----------|--------|
| Primary schools in a district | `r['DISTRICT'] == 'SHA TIN' and r['SCHOOL LEVEL'] == 'PRIMARY'` |
| Direct Subsidy Scheme secondary schools in a district | `r['分區'] == '沙田區' and r['ENGLISH CATEGORY'] == 'Direct Subsidy Scheme Secondary Schools'` |
| Kindergartens, including those with a child care centre | `r['SCHOOL LEVEL'].startswith('KINDERGARTEN')` |
| Special schools | `r['ENGLISH CATEGORY'] == 'Aided Special Schools'` |
| International schools | `r['ENGLISH CATEGORY'].startswith('International Schools')` |
| Girls' secondary schools | `r['STUDENTS GENDER'] == 'GIRLS' and r['SCHOOL LEVEL'] == 'SECONDARY'` |
| Name in English (upper case in the file) | `'RAINBOW' in r['ENGLISH NAME'].upper()` |
| Name in Chinese | `'天虹' in r['中文名稱']` |

Nearest to a point (sort by straight-line distance, then group):

```bash
curl -s "https://www.edb.gov.hk/attachment/en/student-parents/sch-info/sch-search/sch-location-info/SCH_LOC_EDB.csv" | python3 -c "
import csv, io, math, sys
lat0, lon0 = 22.3193, 114.1694            # the user's position
def metres(r):
    lat, lon = float(r['LATITUDE']), float(r['LONGITUDE'])
    x = math.radians(lon - lon0) * math.cos(math.radians((lat + lat0) / 2))
    return 6371000 * math.hypot(x, math.radians(lat - lat0))
rows = csv.DictReader(io.StringIO(sys.stdin.buffer.read().decode('utf-8-sig')))
seen = {}
for r in sorted((r for r in rows if r['SCHOOL LEVEL'] == 'PRIMARY'), key=metres):
    seen.setdefault((r['ENGLISH NAME'], r['ENGLISH ADDRESS']), r)
for r in list(seen.values())[:8]:
    print(round(metres(r)), 'm |', r['中文名稱'], '|', r['中文類別'], '|', r['中文地址'], '|', r['聯絡電話'])
"
```

For the coordinates of a place name or address use `hk-geodata`.

## Edge Cases

- **Missing values are text**: `N.A.` in `WEBSITE`, `TELEPHONE` and `FAX NUMBER`, and also
  `N.A` (no final dot) and `NIL`. Treat all three as "not given"
- **`RELIGION` is not clean.** Besides the values above the file has `N.A.` and the variants
  `Not applicable` / `Not Applicable`; `宗教` also has `無` and `N.A.`. Compare in upper case
  and treat `NOT APPLICABLE`, `N.A.` and `無` as "none stated"
- **`SCHOOL NO.` does not identify a row**: a kindergarten-cum-child care centre has the same
  number under both categories. It differs between the sessions of one school
- **No date in the file.** Read the HTTP `Last-Modified` header (GMT). The file is replaced
  about once a month:
  ```bash
  curl -sI "https://www.edb.gov.hk/attachment/en/student-parents/sch-info/sch-search/sch-location-info/SCH_LOC_EDB.csv" | grep -i last-modified
  ```
- Names are upper case in English (`BAPTIST HUNG HIN SHIU RAINBOW PRIMARY SCHOOL`). Convert
  to title case for display if you like, but search in upper case
- A special school with a primary and a secondary section is two entries, with the section in
  the name (`CARITAS LOK JUN SCHOOL (PRIMARY SECTION)`, `... (SECONDARY SECTION)`)
- `EVENING` sessions occur only in `Private Secondary Schools (Day/Evening)`
- Column names contain spaces and a full stop (`SCHOOL NO.`). Use them exactly
- The JSON has the same rows as a list of objects with the same keys; numbers are unquoted there

## CSDI Alternative

Each category is also a layer on the CSDI Portal, which can filter by distance or name on the
server and return a few rows as GeoJSON. Dataset ids and layer names are in
[references/csdi-school-layers.md](references/csdi-school-layers.md). The query pattern is
the one in `hk-nearby`.

```bash
# Kindergartens within 500 m of a point (longitude,latitude)
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/edb_rcd_1629267205213_46994/FeatureServer/0/query?f=geojson" \
  --data-urlencode "geometry=114.1694,22.3193" \
  -d geometryType=esriGeometryPoint -d inSR=4326 \
  -d distance=500 -d units=esriSRUnit_Meter \
  -d "outFields=NameEN,NameTC,AddressTC,SessionTC,TelephoneTC,SCRNEN"
```

One feature of the `features` list:

```json
{
  "type": "Feature",
  "geometry": { "type": "Point", "coordinates": [114.17372041370248, 22.320615364994989] },
  "properties": {
    "NameEN": "FIRST ASSEMBLY OF GOD KINDERGARTEN",
    "NameTC": "神召第一幼稚園",
    "AddressTC": "九龍亞皆老街123號",
    "SessionTC": "全日",
    "TelephoneTC": "27132395",
    "SCRNEN": "133779000113"
  }
}
```

- `geometry.coordinates` is `[longitude, latitude]` in WGS84
- The field names differ from the file: `NameEN` / `NameTC`, `AddressEN` / `AddressTC`,
  `DistrictEN`, `SchoolLevelEN`, `FinanceTypeEN`, `SessionEN`, `StudentsGenderEN`,
  `ReligionEN`, `TelephoneEN`, `WebsiteEN` (each with a `TC` twin) and `SCRNEN` for the
  school number. The values are the same codes as in the file
- A missing website is `null` here, not `N.A.`
- Rows are sessions here too, and the points of two sessions of one school can differ by a
  metre or two: group by name and address
- One layer is one category. "Primary schools near me" needs the six primary layers and the
  special schools layer; the file answers it in one download
- Errors come back with HTTP 200 as `{"error": ...}`, and a URL without `f=` is refused

## Presentation Guidelines

- Give the school name, category (or finance type), address and phone. Add the distance for
  "near me" questions, nearest first, and say the distance is a straight line
- Show sessions once per school (`全日`, or `上午、下午`)
- Use the Chinese columns for Chinese answers
- For a long list, give the count and the first ten or so, then offer to narrow by type
- Use 🏫 for a school
- Say what the list cannot tell: it has no fees, vacancies, admission arrangements, school
  nets or quality measures. Do not rank schools
- Mention the `Last-Modified` date when the user needs to know how current the list is

Source: Education Bureau.
Specification: [Data Specification for School Location and Information](https://www.edb.gov.hk/attachment/en/student-parents/sch-info/datagovhk/DataSpec_School_Location_and_Information_en.pdf).
Dataset page: [School Location and Information](https://data.gov.hk/en-data/dataset/hk-edb-schinfo-school-location-and-information).
The CSDI layers come through the CSDI Portal, whose terms ask users to identify the
Government and the CSDI Portal as the source: [API guide](https://portal.csdi.gov.hk/csdi-webpage/doc/GeoSpatialServices).
