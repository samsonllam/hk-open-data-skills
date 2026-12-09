---
name: hk-amenities
description: Find Hong Kong public toilets, public markets and cooked food markets, refuse collection points, public bathhouses, hawker bazaars, public cemeteries, columbaria, crematoria and district environmental hygiene offices run by the Food and Environmental Hygiene Department (FEHD 食物環境衞生署), with address, opening hours, phone and coordinates, plus the kinds of stalls each public market has. Use when the user asks where the nearest public toilet is, which wet market is nearby or when it opens, where to dump rubbish, where a public bathhouse or columbarium is, whether a market sells fish or poultry, or 附近邊度有公廁 / 街市幾點開 / 熟食中心 / 垃圾站 (垃圾收集站) / 公眾浴室 / 小販市場 / 靈灰安置所 questions. Locations and listed hours only: it cannot confirm a facility is open right now.
license: MIT
---

# HK Amenities Skill

Locations of the facilities run by the Food and Environmental Hygiene Department (FEHD 食物環境衞生署,
食環署): public toilets, markets, refuse collection points and more. No API key needed.

The data is a **location list, not a live status feed**. Many records were last edited years
ago and closure notes go stale. Never promise that a facility is open: give the listed hours,
show the `remarks`, and say when the record was last updated.

## Data Sources

| What | URL | Size |
|------|-----|------|
| Facility and service locations, English | `https://www.fehd.gov.hk/english/map/fehd_map_e.xml` | about 700 KB |
| Facility and service locations, Traditional Chinese | `https://www.fehd.gov.hk/tc_chi/map/fehd_map_c.xml` | about 680 KB |
| Public market information (stalls by commodity), bilingual | `https://www.fehd.gov.hk/english/pleasant_environment/tidy_market/marketInfo.xml` | about 660 KB |

All three are single XML files with **no query parameters and no area filter**. Do not read
them whole: pipe them into a script (recipes below). Add `--compressed` to `curl`: the server
then sends about a tenth of the bytes.

**The English file is the current one.** On 9 December 2026 the Chinese file was dated
`2026-03-02` and had not changed since March, while the English file was dated `2026-12-08` and
is regenerated several times a month. Facilities added since March were missing from the Chinese
file and some it still listed had been removed. Compare the two `generation_date` values. When
the Chinese file is older, take facts from the English file and use the Chinese file only to
look up Chinese names (see [Chinese names](#chinese-names)).

## Facility Locations

```bash
curl -s --compressed "https://www.fehd.gov.hk/english/map/fehd_map_e.xml"
```

### Response Format

```xml
<DATA xmlns:xsi="…">
  <department>Food and Environmental Hygiene Department</department>
  <generation_date>2026-12-08</generation_date>
  <link>https://www.fehd.gov.hk</link>
  <districtID_CODE>
    <CODE ID="CW">Central and Western</CODE>
    ...
  </districtID_CODE>
  <map_type_CODE>
    <CODE ID="toilet">Public Toilets</CODE>
    ...
  </map_type_CODE>
  <fehd_service_locations>
    <map>
      <mapID>7</mapID>
      <districtID>E</districtID>
      <map_type>toilet</map_type>
      <name_e>Sheung On Street Public Toilet</name_e>
      <address_e>Opposite to Bus Depot at Sheung On Street</address_e>
      <contact1>N/A</contact1>
      <contact2>N/A</contact2>
      <fax>N/A</fax>
      <openHr_e>24 hours</openHr_e>
      <map_coordinate>22.27200,114.24358</map_coordinate>
      <updateDate>2026-01-27 10:44:22</updateDate>
      <remarks_e>N/A</remarks_e>
    </map>
    ...
  </fehd_service_locations>
</DATA>
```

`generation_date` (`YYYY-MM-DD`) is the date the file was produced. Each `<map>` is one facility:

| Field | Meaning |
|-------|---------|
| `mapID` | Unique ID of the facility. The same ID identifies the facility in the Chinese file |
| `districtID` | District code, see [District Codes](#district-codes) |
| `map_type` | Facility type code, see [Facility Types](#facility-types) |
| `name_e` / `name_c` | Name. Market names are in capitals (`SMITHFIELD MARKET`) |
| `address_e` / `address_c` | Address. Often a description rather than a street number (`Opposite to Bus Depot at Sheung On Street`) |
| `contact1`, `contact2` | Primary and secondary phone number, 8 digits |
| `fax` | Fax number |
| `openHr_e` / `openHr_c` | Opening hours as free text |
| `map_coordinate` | `latitude,longitude` in one string, WGS84 |
| `updateDate` | When the record was last modified, `YYYY-MM-DD HH:MM:SS`, Hong Kong time (UTC+8) |
| `remarks_e` / `remarks_c` | Free-text remarks: suspension periods and other notes |

The English file uses the `_e` suffix and the Chinese file `_c`; the other field names are the
same in both.

### Facility Types

`map_type` codes and their labels, as given in the `map_type_CODE` list inside the two files:

| `map_type` | English label | 中文 |
|------------|---------------|------|
| `toilet` | Public Toilets | 公廁 |
| `portable_toilet` | Long-term Portable Toilets | 長期擺放的流動廁所 |
| `ap` | Aqua Privy | 旱廁 |
| `bath` | Public Bathhouses | 公共浴室 |
| `market` | Public Markets / Cooked Food Markets | 街市/熟食市場 |
| `hawker_bazaars` | Hawker Bazaars | 小販市場 |
| `hawker_fixpitch` | Major Locations of Fixed Hawker Pitches | 主要固定小販營業地點 |
| `refuse` | Public Refuse Collection Points | 公眾垃圾收集站 |
| `rcp_offstreet` | Permanent off-street public refuse collection points | 永久離街垃圾收集站 |
| `district_offices` | District Environmental Hygiene Offices | 分區環境衞生辦事處 |
| `cemetery` | Public Cemeteries | 公眾墳場 |
| `columbarium` | Columbarium | 靈灰安置所 |
| `crematorium` | Crematoria | 火葬場 |
| `gor` | Garden of Remembrance | 紀念花園 |
| `gofl` | Garden of Forever Love | 永愛園 |
| `hofl` | The Home of Forever Love | 永愛堂 |
| `cc_office` | Cemeteries and Crematoria Offices | 墳場及火葬場辦事處 |
| `cateringc` | Catering Premises Type C | C類運作模式的餐飲處所 |
| `cateringd` | Catering Premises Type D | D類運作模式的餐飲處所 |

- `rcp_offstreet`, `cateringc` and `cateringd` are in the code list but no record used them on
  9 December 2026, so the file had no catering premises
- Public toilets are by far the largest group. A building with both a toilet and a bathhouse
  appears twice, once as `toilet` and once as `bath`, with different `mapID`s
- For "a toilet near me" search `toilet`. Add `portable_toilet` and `ap` (aqua privies are in
  the New Territories and on the islands; portable toilets are mostly there and at cemeteries)
  only if nothing is close
- The file does not say whether a toilet is accessible, has baby-care facilities or charges a fee

### District Codes

`districtID` codes from the `districtID_CODE` list. These are FEHD's districts: Yau Tsim and
Mong Kok are separate.

| Code | District | 地區 | Code | District | 地區 |
|------|----------|------|------|----------|------|
| `CW` | Central and Western | 中西區 | `KT` | Kwun Tong | 觀塘區 |
| `E` | Eastern | 東區 | `TW` | Tsuen Wan | 荃灣區 |
| `S` | Southern | 南區 | `KwT` | Kwai Tsing | 葵青區 |
| `Wch` | Wan Chai | 灣仔區 | `N` | North | 北區 |
| `Is` | Islands | 離島區 | `TP` | Tai Po | 大埔區 |
| `YT` | Yau Tsim | 油尖區 | `SK` | Sai Kung | 西貢區 |
| `MK` | Mong Kok | 旺角區 | `ST` | Sha Tin | 沙田區 |
| `SSP` | Sham Shui Po | 深水埗區 | `TM` | Tuen Mun | 屯門區 |
| `KC` | Kowloon City | 九龍城區 | `YL` | Yuen Long | 元朗區 |
| `WTS` | Wong Tai Sin | 黃大仙區 | | | |

The codes are case-sensitive (`Wch`, `KwT`, `Is`).

### Nearest facilities of one type

Get the user's position first, as WGS84 latitude and longitude. For a place name or address
use the `hk-geodata` skill (its address lookup returns latitude and longitude directly; its
location search returns HK 1980 Grid coordinates, which that skill shows how to convert). Then:

```bash
curl -s --compressed "https://www.fehd.gov.hk/english/map/fehd_map_e.xml" | python3 -c "
import html, math, re, sys
lat, lon, kinds = {LAT}, {LON}, '{MAP_TYPE}'.split(',')
body = sys.stdin.buffer.read().decode('utf-8-sig')
print('file generated', re.search(r'<generation_date>(.*?)</generation_date>', body).group(1))
found = []
for chunk in re.findall(r'<map>(.*?)</map>', body, flags=re.S):
    r = {k: ' '.join(html.unescape(v).split()) for k, v in re.findall(r'<(\w+)>(.*?)</\1>', chunk, flags=re.S)}
    if r.get('map_type') not in kinds:
        continue
    la, lo = (float(x) for x in r['map_coordinate'].split(','))
    r['metres'] = math.hypot((la - lat) * 110767, (lo - lon) * 103003)
    found.append(r)
for r in sorted(found, key=lambda r: r['metres'])[:5]:
    print(round(r['metres']), 'm |', r['mapID'], '|', r['name_e'], '|', r['address_e'], '| hours:', r['openHr_e'],
          '| remarks:', r['remarks_e'], '| updated', r['updateDate'][:10], '|', r['map_coordinate'])
"
```

- `{MAP_TYPE}` is one code or several separated by commas: `toilet`, `toilet,portable_toilet,ap`, `market`, `refuse`
- The distance is a straight line, good to a few metres inside Hong Kong. It is not a walking distance
- The script matches tags as text and decodes `&amp;`. Do not run an XML parser on the download
- To search by name or district instead, replace the `map_type` test, e.g. `'SMITHFIELD' in r['name_e'].upper()`
  or `r['districtID'] == 'Wch'`

### Chinese names

The two files share `mapID`. Take the position, hours, remarks and update time from the English
file and look up `name_c` and `address_c` in the Chinese file:

```bash
curl -s --compressed "https://www.fehd.gov.hk/tc_chi/map/fehd_map_c.xml" | python3 -c "
import html, re, sys
wanted = '{MAP_IDS}'.split(',')
body = sys.stdin.buffer.read().decode('utf-8-sig')
print('file generated', re.search(r'<generation_date>(.*?)</generation_date>', body).group(1))
for chunk in re.findall(r'<map>(.*?)</map>', body, flags=re.S):
    r = {k: ' '.join(html.unescape(v).split()) for k, v in re.findall(r'<(\w+)>(.*?)</\1>', chunk, flags=re.S)}
    if r.get('mapID') in wanted:
        print(r['mapID'], '|', r['name_c'], '|', r['address_c'], '| 開放時間:', r['openHr_c'], '| 備註:', r['remarks_c'], '| 更新', r['updateDate'][:10])
"
```

- `{MAP_IDS}` is the `mapID` values printed by the previous recipe, separated by commas: `7,1344`
- A `mapID` that is missing from the Chinese file is a facility added after that file was
  generated. Show its English name
- Use `openHr_c` and `remarks_c` only when the record's `updateDate` is the same in both files.
  Otherwise the Chinese text predates a change: translate the English hours and remarks yourself.
  On 9 December 2026 one toilet's `remarks_c` still gave a suspension ending on 30 April 2026
  where `remarks_e` said 30 January 2027
- For a market, `marketInfo.xml` below carries current Chinese names, addresses and hours

### Edge Cases

- **`N/A` is the missing value**, as text, in `contact1`, `contact2`, `fax`, `openHr` and
  `remarks`. Most toilets and refuse collection points have no phone number
- **`remarks` is where closures are.** The usual form is
  `Suspension Period: 21 October 2026 - 20 December 2026` (Chinese `暫停服務日期: ...`). Variants seen:
  `Suspension Period: Until Further Notice`, `Suspended on 5 March 2025 until further notice`,
  `Suspension Period: From 30 December 2026` and a bare date range with no label. Some add a line
  such as where to go instead
- **Suspension notes are not removed on time.** On 9 December 2026 one toilet still showed a
  suspension period that ended on 2 December 2026 and another one that ended in January 2025.
  Compare the end date with today. If it has passed, say "the listed suspension period ended on
  ...; the file does not say whether it has reopened". If today is inside the period, say it is
  listed as suspended
- **A record with no remark is not confirmed open.** `updateDate` goes back to 2011 for many
  records. Show the year when it is old
- `remarks` is not only for closures. For `portable_toilet` it holds the district or cemetery
  name. For two markets it holds stall counts by commodity. For `cc_office` it holds a second
  set of hours that the data dictionary does not explain. One crematorium has a long service
  notice there. Show it as given
- **`portable_toilet` records all carry `districtID` `CW`**, wherever they are. Their real
  district is the text in `remarks`. Do not filter portable toilets by `districtID`: use the
  coordinates
- **A closed facility can still be listed.** Some hawker bazaars have `(Closed)` in the name
- `openHr` is free text in many styles: `24 hours`, `0830 - 1800 hrs`, `7:00 am - 11:30 pm`,
  `6:00 a.m. to Mid-night`, `Not Available`. It can hold several lines, e.g.
  `Market (6:00 a.m. to 8:00 p.m.)` then `Cooked Food Centre (6:00 a.m. to 2:00 a.m.)`, or summer
  and winter hours for a cemetery. Do not try to compute "open now" from it unless the format is
  plain. Almost every `toilet` says `24 hours`, so hours add little for toilets
- `hawker_fixpitch`, `hawker_bazaars`, `portable_toilet` and `ap` records have no opening hours (`N/A`)
- Values contain `&amp;` and line breaks (`\r\n`). One remark is escaped twice (`&amp;quot;`)
- Coordinates have between two and eight decimal places. Several facilities at one site share
  the same or nearly the same position
- The response is sent with `Content-Disposition: attachment`. `curl` ignores it

## Public Market Information

Which kinds of stalls each public market has. Bilingual in one file, updated monthly.

```bash
curl -s --compressed "https://www.fehd.gov.hk/english/pleasant_environment/tidy_market/marketInfo.xml"
```

### Response Format

`<MarketInfo>` holds many `<Market>` elements. **Each `<Market>` is one commodity type in one
market**, so a market is repeated once per commodity, with its name, address and hours copied
on every row:

```xml
<Market>
  <Region_e>Hong Kong &amp; Islands</Region_e><Region_c>香港及離島</Region_c>
  <District_e>Eastern</District_e><District_c>東區</District_c>
  <Market_e>NORTH POINT MARKET</Market_e><Market_c>北角街市</Market_c>
  <Address_e>160 TSAT TSZ MUI ROAD, NORTH POINT, HK</Address_e><Address_c>香港北角七姊妹道160號</Address_c>
  <Business_Hours_e>6:00 a.m. to 8:00 p.m.</Business_Hours_e><Business_Hours_c>上午6時正至晚上8時正</Business_Hours_c>
  <Coordinate>22.29123,114.20548</Coordinate>
  <Contact_1>25641381</Contact_1><Contact_2>25634340</Contact_2>
  <Tenancy_Commodity_e>Wet Goods</Tenancy_Commodity_e><Tenancy_Commodity_c>濕貨</Tenancy_Commodity_c>
  <nos_stall>5</nos_stall>
</Market>
```

| Field | Meaning |
|-------|---------|
| `Region_e` / `Region_c` | `Hong Kong & Islands` 香港及離島, `Kowloon` 九龍 or `New Territories` 新界 |
| `District_e` / `District_c` | District name as text, e.g. `Eastern` 東區. Spelled differently from the location file (`Central / Western`, `灣仔` without 區) |
| `Market_e` / `Market_c` | Market name. English is in capitals. Cooked food markets are included (`... COOKED FOOD MARKET` 熟食市場) |
| `Address_e` / `Address_c` | Address |
| `Business_Hours_e` / `Business_Hours_c` | Business hours as free text, sometimes two or three lines |
| `Coordinate` | `latitude,longitude` |
| `Contact_1`, `Contact_2` | Phone numbers |
| `Tenancy_Commodity_e` / `Tenancy_Commodity_c` | Commodity or service type of the stalls, e.g. `Fish` 魚, `Fresh Meat` 鮮肉, `Poultry` 家禽, `Cooked Food` 熟食, `Fruits` 水果, `Vegetables` 蔬菜 |
| `nos_stall` | Number of stalls that currently provide this commodity in this market |

### One market, summarised

```bash
curl -s --compressed "https://www.fehd.gov.hk/english/pleasant_environment/tidy_market/marketInfo.xml" | python3 -c "
import html, re, sys
want = '{MARKET_NAME}'
body = sys.stdin.buffer.read().decode('utf-8-sig')
markets = {}
for chunk in re.findall(r'<Market>(.*?)</Market>', body, flags=re.S):
    r = {k: ' '.join(html.unescape(v).split()) for k, v in re.findall(r'<(\w+)>(.*?)</\1>', chunk, flags=re.S)}
    if want.upper() in (r['Market_e'] + ' ' + r['Address_e']).upper() or want in r['Market_c'] + r['Address_c']:
        markets.setdefault(r['Market_e'], {'info': r, 'stalls': []})['stalls'].append((r['Tenancy_Commodity_c'], r['Tenancy_Commodity_e'], int(r['nos_stall'])))
for m in markets.values():
    r = m['info']
    print(r['Market_c'], r['Market_e'], '|', r['Address_c'], '|', r['Business_Hours_c'], '|', r['Contact_1'], '|', r['Coordinate'])
    for zh, en, n in sorted(m['stalls'], key=lambda s: -s[2]):
        print('  ', n, zh, en)
"
```

`{MARKET_NAME}` is part of the English or Chinese name or address: `North Point`, `北角`. The
address is matched as well because a market is often named after its street, not its area:
`北角` finds both 北角街市 and 渣華道街市 (Java Road Market, in North Point). For "which market
near here sells fish", list every market that matches the area, or measure the distance from
`Coordinate`, before answering. To find markets that have a commodity, test
`r['Tenancy_Commodity_e']` instead and collect the market names.

### Edge Cases

- **Group the rows by market before counting markets.** The row count is several times the
  number of markets
- The commodity names are not one fixed list. Most markets use names such as `Fish`,
  `Food Related Wet Goods` or `Non-Food Related Dry Goods`; some use `Wet Goods`, `Dry Goods` or
  `Food`; one market's rows start with a hyphen (`-Seawater Fish`, `-Live Poultry`). The
  specification does not define them. Match with a substring (`'Fish' in ...`, `'魚' in ...`)
  and show the name as given
- A market without a row for a commodity has no stall of that type listed, but only when its
  rows use the specific names. A market whose rows are the broad ones (`Wet Goods`, `Food`,
  `Food Related Wet Goods`) may have fish or meat stalls inside them: say the file does not
  break that market down, not that it has none. A few markets in
  the location file have no rows here at all: say there is no stall information, not that the
  market is empty
- The file has no stall names, no prices and no vacancy figures
- Line breaks inside the hours are written as `&#13;` followed by a real line break. The recipe
  turns them into spaces
- A temporary closure can be written into the hours, e.g. `(... Cooked Food Centre temporarily
  closed for improvement works.)`. Show the hours text in full
- The dataset is described as updated monthly, and the archived copies were each produced on
  the 1st of a month. The body carries no date: read the HTTP `Last-Modified` header (GMT, add
  8 hours). On 9 December 2026 the file was still the one from 1 November

## Presentation Guidelines

- Lead with the nearest two or three: name, address, straight-line distance, listed hours
- Always show a remark other than `N/A`, and apply the stale-suspension rule above
- Say "listed hours" rather than "open now", and name the source date: `generation_date` for
  locations, `updateDate` for a single record
- Write market names in title case or use the Chinese name: `Smithfield Market 士美非路街市`
- Use 🚻 toilets, 🛒 markets, 🍜 cooked food markets, 🗑️ refuse collection points
- Phone numbers are 8 digits with no spaces: format as `2817 0806`
- For leisure venues (sports centres, pools, barbecue sites) use `hk-facilities`. This skill
  has no parks, no private or shopping-mall toilets and no MTR station toilets

Source: Food and Environmental Hygiene Department. Specifications:
[Data Dictionary of FEHD facility and service locations](https://www.fehd.gov.hk/datagovhk/data_dictionary/english/datadict_locations.pdf),
[Data Specification – Public Market Information](https://www.fehd.gov.hk/datagovhk/data_dictionary/english/msms_marketinfo.pdf).
Dataset pages: [FEHD facility and service locations](https://data.gov.hk/en-data/dataset/hk-fehd-fehdlocatn-fehd-facility-and-service-locations),
[Public Market Information](https://data.gov.hk/en-data/dataset/hk-fehd-fehdmsms-market-information).
