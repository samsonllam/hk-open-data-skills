---
name: hk-housing
description: Look up Hong Kong Housing Authority data - the monthly income limit and net asset limit for a public rental housing (PRH) application by household size; the profile of every public housing estate (district, year of intake, number of blocks and flats, flat sizes, location, management office); the profile of every court sold under the Home Ownership Scheme, Private Sector Participation Scheme or Green Form scheme (district, sale phase, year of completion, blocks, flats, flat areas, initial sale price); and the Authority's shopping centres. Use when the user asks about 公屋入息限額 / 資產限額, whether a household's income or assets are within the limit to apply for public housing, facts about a named public housing estate such as when it opened or how many flats it has, a named HOS, PSPS or GSH court or the courts in a district (居屋 / 居屋屋苑 / 私人參建居屋 / 綠置居), or where a Housing Authority shopping centre is and who runs its car park (房委會商場). It has no current prices, sale rounds or eligibility rules.
license: MIT
---

# HK Housing Skill

Reference data from the Hong Kong Housing Authority (香港房屋委員會): public rental housing
(PRH 公屋), subsidised sale courts (居屋 / 綠置居) and the Authority's shopping centres. No API key needed.

This skill answers "what are the limits", "tell me about this estate or court" and "where is
this shopping centre". It cannot tell a user whether an application will succeed or how long
they will wait, and it has no flats on sale, sale timetable or eligibility rules for buying a flat.

## Income and Asset Limits for PRH Application

```bash
# English
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/prh-inc-ast-lmt"
# 繁體中文
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/prh-inc-ast-lmt/tc/json"
# 简体中文
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/prh-inc-ast-lmt/sc/json"
```

### Response Format

```json
{
  "data": [
    {
      "id": "4",
      "inc_ast_lmt_type": "Income and Net Asset Limits",
      "family_size": "4-person",
      "income_limit": "32020",
      "asset_limit": "608000",
      "effective_from": "2026/04/01"
    }
  ]
}
```

**Fields** (every value is a string):
- `inc_ast_lmt_type` — which set of limits the row belongs to. See below
- `family_size` — household size as text: `1-person` … `9-person`, `10-person or above`
  (`1人` … `10人或以上` in the Chinese versions)
- `income_limit` — maximum **monthly** household income, HK dollars
- `asset_limit` — maximum total **net asset** value, HK dollars
- `effective_from` — `YYYY/MM/DD`, the date these limits took effect. The limits are reviewed
  annually: always show this date
- `id` — a row number. It is not stable between calls; do not use it

### Three sets of limits

The file holds three groups of rows. Pick by `inc_ast_lmt_type`, never by position:

| `inc_ast_lmt_type` (English) | 繁體中文 | Sizes |
|------------------------------|----------|-------|
| `Income and Net Asset Limits` | `入息及資產淨值限額` | 1 to 10 or above |
| `Income and Net Asset Limits for Elderly Households (i.e. all member(s) of a family is/are elderly person(s) of age 60 or above)` | `全部家庭成員均為年滿60歲或以上的長者住戶入息及資產淨值限額` | 1 to 10 or above |
| `Income and Net Asset Limits for Non-Related Elderly Households` | `非親屬關係之長者住戶入息及資產淨值限額` | 2 to 10 or above |

- The first set is the general one. Use it unless the user says every member is 60 or above
- Match the type with `startswith` or an exact comparison. All three contain the words
  "Income and Net Asset Limits", so a substring test picks the wrong rows
- In a Chinese response, match on the Chinese strings above, or take the three distinct values
  from the response in order

```bash
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/prh-inc-ast-lmt" | python3 -c "
import json, sys
rows = json.load(sys.stdin)['data']
for r in rows:
    if r['inc_ast_lmt_type'] == 'Income and Net Asset Limits' and r['family_size'] == '4-person':
        print(f\"4-person household: income up to \${int(r['income_limit']):,} a month, net assets up to \${int(r['asset_limit']):,} (from {r['effective_from']})\")
"
```

### What to tell the user

- Give both limits and the effective date
- The limits are thresholds for **applying**. Meeting them does not mean a flat will be
  allocated, and the Housing Authority decides what counts as income and assets. Point the
  user to the Housing Authority for an assessment
- The dataset does not say what counts as income or assets, and has no waiting time

## Public Housing Estates

```bash
# English
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/prh-estates"
# 繁體中文 (also /sc/json)
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/prh-estates/tc/json"
```

**About 300 KB, every estate in one response.** There is no server-side filter: pipe it into a
script and filter by name or district. Do not read it whole.

### Response Format

```json
{
  "data": [
    {
      "Estate_Name": "Tak Long Estate",
      "District_Name": "Kowloon City",
      "Region_Name": "Kowloon",
      "Map_Latitude": "22.330105",
      "Map_Longitude": "114.2031",
      "Type_of_Estate": "Public Rental Housing",
      "Year_of_Intake": "2013",
      "Type_of_Block": "Non-standard",
      "No_of_Blocks": "9",
      "Name_of_Block": "Tak Cheung House Tak Sui House Tak Kei House Tak Yu House Tak Loong House Tak Shan House Tak Yiu House Tak Ying House Tak Pui House",
      "No_of_Rental_Flats": "8 200 as at 30.9.2026",
      "Flat_Size_m2": "14 – 37",
      "Estate_Management_Advisory_Committee_EMAC": "Formed",
      "District_Tenancy_Management_Office_Estate_Office": "Kowloon West & Sai Kung District Tenancy Management Office (5) G/F  Carport Building  Tak Long Estate  Kowloon Telephone: 2383 0422 Fax: 2383 0945",
      "Property_Management": "...",
      "Carpark_Management": "...",
      "Estate_Website": "",
      "Further_Information": "<a href= ... >Barrier-Free Access (BFA) Facilities</a>"
    }
  ]
}
```

**Fields** (every value is a string, including the coordinates):

| Field | Meaning |
|-------|---------|
| `Estate_Name` | Estate name, e.g. `Tak Long Estate` / `德朗邨` |
| `District_Name` | District, e.g. `Kowloon City` / `九龍城` |
| `Region_Name` | `Hong Kong Island`, `Kowloon` or `New Territories` |
| `Map_Latitude`, `Map_Longitude` | WGS84 position |
| `Type_of_Estate` | `Public Rental Housing` 租住屋邨, `Tenants Purchase Scheme` 租者置其屋計劃, or a combination such as `Public Rental Housing / Interim Housing` |
| `Year_of_Intake` | Year tenants first moved in. Estates built in phases list several years in one string (`1977  2024`, `2010  2011  2021`) |
| `Type_of_Block` | Block design, e.g. `Non-standard` |
| `No_of_Blocks` | Number of blocks |
| `Name_of_Block` | All block names in one string, separated by spaces |
| `No_of_Rental_Flats` | Number of rental flats with an "as at" date, e.g. `8 200 as at 30.9.2026` |
| `Flat_Size_m2` | Range of flat sizes in square metres, e.g. `14 – 37` |
| `Estate_Management_Advisory_Committee_EMAC` | `Formed`, `Not Yet Formed` or `Not applicable (Owners' Corporation Formed)` |
| `District_Tenancy_Management_Office_Estate_Office` | Office name, address, telephone and fax in one string |
| `Property_Management`, `Carpark_Management` | Management company with address and telephone |
| `Estate_Website` | A web address, or `-`, `--` or an empty string when there is none |
| `Further_Information` | Raw HTML links, e.g. to a barrier-free access leaflet |

### Edge Cases

- `No_of_Rental_Flats` is **not a number**: it uses a space as the thousands separator, may
  carry an asterisk, has an invisible byte order mark character before `as at`, and ends with
  a date. Extract the digits before `as at`: `re.match(r"[\d ]+", value).group().replace(" ", "")`
- `Year_of_Intake` is not always one year. Do not convert it with `int()`
- In the Chinese versions the flat count reads `8 200 截至2026年9月30日的情況`: same number format,
  Chinese date text
- `Further_Information` contains HTML with site-relative links. Do not show it raw
- The content type is `text/json`, which some HTTP clients do not auto-parse: parse the body
  as JSON yourself
- A wrong language code in the path returns HTTP 400

### Finding an estate

```bash
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/prh-estates/tc/json" | python3 -c "
import json, re, sys
for e in json.load(sys.stdin)['data']:
    if '德朗' in e['Estate_Name']:
        flats = re.match(r'[\d ]+', e['No_of_Rental_Flats']).group().replace(' ', '')
        print(e['Estate_Name'], e['District_Name'], e['Type_of_Estate'], '入伙', e['Year_of_Intake'], '|', e['No_of_Blocks'], '座', flats, '個租住單位', '|', e['Flat_Size_m2'], '平方米')
"
```

For "estates near me", compare `Map_Latitude` / `Map_Longitude` with the user's position
(see `hk-geodata` for a distance helper).

## HOS, PSPS and GSH Courts (居屋 / 私人參建居屋 / 綠置居)

Courts sold under the Home Ownership Scheme (HOS 居者有其屋計劃), the Private Sector Participation
Scheme (PSPS 私人機構參建居屋計劃) and the Sale of Green Form Subsidised Home Ownership Scheme
(GSH 綠表置居計劃, 綠置居).

```bash
# English
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/hos-courts"
# 繁體中文 (also /sc/json)
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/hos-courts/tc/json"
```

**About 225 KB, every court in one response**, in the same order in each language. Pipe it into
a script. **The keys are lower case here** (`estate_name`), unlike `Estate_Name` in the estates list.

### Response Format

```json
{
  "data": [
    {
      "estate_name": "Tin Chung Court",
      "district_name": "Yuen Long",
      "region_name": "New Territories",
      "map_latitude": "22.46068",
      "map_longitude": "114.00032",
      "sold_under": "20A  21A",
      "year_of_completion": "1999",
      "type_of_block": "Concord/Harmony",
      "no_of_blocks": "15",
      "name_of_block": "Chung Ting House Chung Toi House Chung Lau House ...",
      "no_of_flats": "6 080",
      "gross_floor_area_of_flt": "53 - 80",
      "saleable_area_of_flats": "39 - 60",
      "initial_sale_price": "417600 - 1108100",
      "owners_corporation": "Formed",
      "reg_management_office": "Yuen Long District Tenancy Management Office(1) G/F  Chuen Shui House  Shui Pin Wai Estate  Yuen Long Telephone: 2442 2461 Fax: 2477 3284",
      "property_management": "Appointed by Owners' Corporation",
      "carpark_management": "Owned and operated by private corporation",
      "court_website": "-",
      "further_information": "<a href= ... >Barrier‐Free Access (BFA) Facilities</a>"
    }
  ]
}
```

**Fields** (every value is a string):

| Field | Meaning |
|-------|---------|
| `estate_name` | Court name, e.g. `Tin Chung Court` / `天頌苑`. Not every name ends in "Court" (`Elegance Garden` / `富雅花園`) |
| `district_name` | District, e.g. `Sha Tin` / `沙田`, `Eastern` / `東區`, `North` / `北區`, `Islands` / `離島` |
| `region_name` | `Hong Kong Island` 香港島, `Kowloon` 九龍 or `New Territories` 新界 |
| `map_latitude`, `map_longitude` | WGS84 position, as for the estates |
| `sold_under` | The batch the court was sold in. HOS phase codes (`12A` / `第十二期甲`), several of them separated by spaces (`20A  21A`), or the name of a sale exercise (`Sale of Home Ownership Scheme Flats 2019` / `出售居者有其屋計劃單位2019`). Free text: one court holds only `2014` |
| `year_of_completion` | Year the court was completed. Not the year of intake, which this list does not have |
| `type_of_block` | Block design (`Harmony` 和諧式, `NCB` 新十字型, `Non-Standard` 非標準型 in several spellings), or `Private Sector Participation Scheme` for a PSPS court |
| `no_of_blocks` | Number of blocks |
| `name_of_block` | Block names in one string, separated by spaces, or a range such as `Block 1 - Block 4` / `第一座至第四座`. Can be empty |
| `no_of_flats` | Number of flats, with or without a space as thousands separator: `6 080`, `1226` |
| `gross_floor_area_of_flt` | Range of gross floor area in square metres, e.g. `53 - 80`. `-` when not given, which is the case for many courts completed since 2017 |
| `saleable_area_of_flats` | Range of saleable area in square metres, e.g. `39 - 60`, `17.2 - 45.4` |
| `initial_sale_price` | Lowest and highest price in HK dollars **when the court was first sold**, no separators: `417600 - 1108100` |
| `owners_corporation` | `Formed` 已成立 or `Not Yet Formed` 未成立 |
| `reg_management_office` | Housing Authority office for the court: name, address, telephone and fax in one string |
| `property_management` | Management company with address and telephone, or `Appointed by Owners' Corporation` (`業主立案法團委派` in several spellings) |
| `carpark_management` | Car park operator with contact details, `Owned and operated by private corporation` / `由私營機構擁有及營運`, `-` or empty |
| `court_website` | No row holds a web address: it is `-`, empty or `N/A` |
| `further_information` | `-`, empty, plain text, or raw HTML links to a barrier-free access leaflet |

### Which scheme a court belongs to

The list has no scheme field, and the specification names the three schemes without defining
them. What the data does say:

- **PSPS**: `type_of_block` is `Private Sector Participation Scheme` / `私人機構參建居屋計劃`
  (one court has `PSPS` / `私人參建居屋`). Test for `Private Sector` or `PSPS`, in Chinese for `私人`
- **GSH**: `sold_under` names the Green Form scheme. Use the Chinese file and test for `綠`
  (`出售綠表置居計劃單位2024`, `出售綠置居計劃單位 2022`): in the English file one GSH court reads
  `Subsidized Home Ownership Scheme Flats 2025` and a test for `Green Form` misses it
- **Everything else** is listed under an HOS phase or sale exercise, or under another scheme
  that `sold_under` or `type_of_block` names: `Buy-or-Rent Option` 可租可買計劃,
  `Mortgage Subsidy Scheme` 重建置業計劃, `Middle Income Housing Scheme` 中等入息家庭房屋計劃,
  sales of surplus HOS flats. Quote the field rather than calling every such court "HOS"

### Edge Cases

- **The export removes every comma.** A list reads `20A  21A` or `1982  1983`, and an address
  reads `G/F  Chuen Shui House  Shui Pin Wai Estate`. Tidy any value for display with
  `' '.join(value.split())`, which also drops the tabs and no-break spaces some office fields carry
- `no_of_flats` is not a number: `int(value.replace(' ', ''))`
- `year_of_completion` is not always one year: `1982  1983`,
  `Completed in 1995 & converted to HOS in 2014`. Do not convert it with `int()`
- `initial_sale_price` is history, not a valuation: a court completed in 1990 shows its 1990
  prices. The list has no current or second-hand prices, no discount rate, no premium, no flats
  on sale now, no sale timetable and no eligibility rules. Send the user to the Housing Authority for those
- `saleable_area_of_flats` is `0 - 0` on two courts whose only figure is the gross floor area. Treat `0 - 0` and `-` as not given
- In the Chinese versions one `estate_name` ends in full-width spaces (`.strip()` it) and one
  `type_of_block` is the stray value `2`
- Match a name as a substring. A court has one row, also when it was sold in several phases
- Content type `text/json`, and HTTP 400 for a wrong language code, as for the estates. **A wrong
  dataset name returns HTTP 200 with an empty body**, and so does a path in capitals
- `/en/csv` and `/en/xml` (also `tc`, `sc`) return the same rows as CSV or XML. The provider's
  API builder page adds a `qp=` filter to the address: every filter tried in December 2026
  returned an empty body. Filter in a script

### Finding a court

```bash
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/hos-courts/tc/json" | python3 -c "
import json, sys
for c in json.load(sys.stdin)['data']:
    if '天頌' in c['estate_name']:
        low, high = c['initial_sale_price'].split(' - ')
        print(c['estate_name'].strip(), c['district_name'], '|', ' '.join(c['sold_under'].split()), '|', c['year_of_completion'], '年落成', '|', c['no_of_blocks'], '座', c['no_of_flats'].replace(' ', ''), '個單位', '|', '實用面積', c['saleable_area_of_flats'], '平方米', '|', f'首次發售價 \${int(low):,} - \${int(high):,}')
"
```

All courts in one district, with the fields that tell the scheme:

```bash
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/hos-courts" | python3 -c "
import json, sys
for c in json.load(sys.stdin)['data']:
    if c['district_name'] == 'Sha Tin':
        print(c['estate_name'], '|', ' '.join(c['year_of_completion'].split()), '|', c['no_of_flats'].replace(' ', ''), 'flats |', c['type_of_block'], '| sold under', ' '.join(c['sold_under'].split()))
"
```

A user who asks when a court had its intake (幾時入伙) gets `year_of_completion`: say it is the
year of completion (落成年份). For "courts near me" compare `map_latitude` / `map_longitude`
with the user's position, as for estates.

## Housing Authority Shopping Centres (房委會商場)

```bash
# English
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/shopping-centres"
# 繁體中文 (also /sc/json)
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/shopping-centres/tc/json"
```

About 45 KB, a few dozen rows: the Housing Authority's own shopping centres. A shopping centre in
a public housing estate that is missing here is not covered, and the list does not say who runs it.

```json
{
  "estate_name": "Yau Lai Shopping Centre",
  "district_name": "Kwun Tong",
  "region_name": "Kowloon",
  "map_latitude": "22.298448",
  "map_longitude": "114.237041",
  "year_of_completion": "2010",
  "no_of_floor": "7",
  "total_lettable_area": "about 3 300",
  "property_management": "Hong Yip Service Co. Ltd. 3/F  Yau Lai Shopping Centre  No. 9 Yau Tong Road  Yau Tong  Kln. Tel.: 3170 0200 Fax.: 3170 1989 Email: yaulaisc@hongyip3.com",
  "carpark_management": "Hong Yip Service Co. Ltd. 3/F  Yau Lai Shopping Centre  ...",
  "shopping_centre_website": "",
  "further_information": "Car park - LG1 & LG2 Shopping Centre - G/F  1/F  2/F & 3/F  <a href= ... >Barrier-Free Access (BFA) Facilities</a>"
}
```

- `estate_name` — Name of the centre. Some carry the area as well: `Domain  Kwun Tong` /
  `觀塘 - 大本型`, `Lai Yiu Shopping Centre  Kwai Chung` / `葵涌 - 麗瑤商場`. Match as a substring
- `district_name`, `region_name`, `map_latitude`, `map_longitude` — As for the courts
- `year_of_completion` — Year the centre was completed
- `no_of_floor` — Number of floors, as text: `7`, `Only on ground floor` / `只有地舖`,
  `4 Floors (Phase 7&8)  2 Floors (Phase 11)`
- `total_lettable_area` — Lettable area in square metres, as text: `about 3 300`, `About 3800`,
  `1025.0`, `約3 300`. Show it as written
- `property_management` — Management company or estate office with address and telephone
- `carpark_management` — Car park operator with contact details. `-` or empty when none is listed
- `shopping_centre_website` — Empty on every row
- `further_information` — Empty, `-`, or text mixed with raw HTML links (tender brochure,
  barrier-free access leaflet). A few rows describe electric vehicle chargers in the car park
  or which floors are car park. Strip the tags before showing it

```bash
# 觀塘區嘅房委會商場，邊間有停車場
curl -s "https://data.housingauthority.gov.hk/psi/rest/export/shopping-centres/tc/json" | python3 -c "
import json, re, sys
for s in json.load(sys.stdin)['data']:
    if s['district_name'] == '觀塘':
        carpark = ' '.join(s['carpark_management'].split())
        notes = ' '.join(re.sub(r'<[^>]+>', ' ', s['further_information']).split())
        print(s['estate_name'], '|', s['year_of_completion'], '年落成', '|', '樓層', s['no_of_floor'], '|', '停車場:', carpark if carpark not in ('', '-') else '資料無列出', '|', notes)
"
```

- **A car park is the only facility the list records**, through `carpark_management`. It names
  the operator, not the number of spaces, fees or vacancy. `hk-parking` has live vacancy for the
  car parks that report it
- **No shops, markets or opening hours.** The list cannot answer "which centre has a market
  (街市)". Public markets run by the FEHD are in `hk-amenities`
- The same comma removal applies: collapse whitespace before display

The same API has `flatted-factory` (房委會工廠大廈): two factory estates in December 2026, with the
same name, district and position keys plus `type_of_estate`, `no_of_blocks`, `no_of_rental_flats`
(a plain number), `storey` and `factory_estate_office`. Its `region_name` reads `New Territories West` / `新界西`.

## Presentation Guidelines

- Limits: show monthly income limit, net asset limit, household size, which set of limits,
  and the effective date
- Format dollar amounts with thousands separators: `$32,020`
- Estates: name, district, year of intake, blocks, rental flats (with the "as at" date), flat size range
- Courts: name, district, what it was sold under, year of completion, blocks, flats, saleable area range.
  Call the price "initial sale price" and give the year of completion with it
- Shopping centres: name, district, floors, management office telephone, and the car park operator if one is listed
- Answer in the user's language from the matching file: the Chinese files hold the Chinese names
- Use 🏢 for estates and courts
- This is Housing Authority data only. For mortgages and private property lending use `hk-mortgage`

Source: Hong Kong Housing Authority. Specifications:
[Income and Asset Limits for PRH Application](https://data.housingauthority.gov.hk/dataset/prhicaslmt/prh_income_asset_limit_data_dictionary.pdf),
[Location and Profile of Public Housing Estates](https://data.housingauthority.gov.hk/dataset/hahdweb/ha_hahdweb_dataspec.pdf)
(estates, courts, shopping centres and flatted factories; its examples show an older layout, the keys documented here are the live ones).
Dataset pages: [income and asset limits](https://data.gov.hk/en-data/dataset/hk-housing-aas-prhicaslmt),
[estates, courts and shopping centres](https://data.gov.hk/en-data/dataset/hk-housing-eslocator-eslocator).
