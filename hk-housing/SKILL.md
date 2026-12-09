---
name: hk-housing
description: Look up Hong Kong public rental housing (PRH) data from the Hong Kong Housing Authority - the monthly income limit and net asset limit for a PRH application by household size, and the profile of every public housing estate (district, year of intake, number of blocks and flats, flat sizes, location, management office). Use when the user asks about 公屋入息限額 / 資產限額, whether a household's income or assets are within the limit to apply for public housing, or facts about a named public housing estate such as when it opened or how many flats it has.
license: MIT
---

# HK Housing Skill

Public rental housing (PRH 公屋) reference data from the Hong Kong Housing Authority (香港房屋委員會).
No API key needed.

This skill answers "what are the limits" and "tell me about this estate". It cannot tell a
user whether an application will succeed or how long they will wait.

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

## Presentation Guidelines

- Limits: show monthly income limit, net asset limit, household size, which set of limits,
  and the effective date
- Format dollar amounts with thousands separators: `$32,020`
- Estates: name, district, year of intake, blocks, rental flats (with the "as at" date), flat size range
- Use 🏢 for estates
- This is public rental housing only. For mortgages and private property lending use `hk-mortgage`

Source: Hong Kong Housing Authority. Specifications:
[Income and Asset Limits for PRH Application](https://data.housingauthority.gov.hk/dataset/prhicaslmt/prh_income_asset_limit_data_dictionary.pdf),
[Location and Profile of Public Housing Estates](https://data.housingauthority.gov.hk/dataset/hahdweb/ha_hahdweb_dataspec.pdf).
Dataset pages: [income and asset limits](https://data.gov.hk/en-data/dataset/hk-housing-aas-prhicaslmt),
[estates](https://data.gov.hk/en-data/dataset/hk-housing-eslocator-eslocator).
