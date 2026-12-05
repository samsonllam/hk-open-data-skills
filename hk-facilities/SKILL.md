---
name: hk-facilities
description: Search Hong Kong public sports and leisure facilities run by the Leisure and Cultural Services Department (LCSD). Use when the user asks about sports centres, fitness rooms, swimming pools, beaches, sports grounds, tennis or basketball courts, soccer pitches, barbecue sites, or other public recreational venues in Hong Kong, including where they are, opening hours and phone numbers.
license: MIT
---

# HK Facilities Skill

Search LCSD public sports and leisure facilities. No API key needed.

## Datasets

Each facility type is a separate JSON file:

```
https://www.lcsd.gov.hk/datagovhk/facility/facility-{CODE}.json
```

| Code | Facility type | Format |
|------|---------------|--------|
| `sc` | Sports centres 體育館 | list |
| `fitrm` | Fitness rooms 健身室 | list |
| `sg` | Sports grounds 運動場 | list |
| `tc` | Tennis courts 網球場 | list |
| `bkbc` | Basketball courts 籃球場 | list |
| `bmtc` | Badminton courts (outdoor) 羽毛球場 | list |
| `sp11atp`, `sp7atp` | Soccer pitches, artificial turf (11 / 7-a-side) | list |
| `sp11ntp`, `sp7ntp` | Soccer pitches, natural turf (11 / 7-a-side) | list |
| `bbqs` | Barbecue sites 燒烤場 | list |
| `ctg` | Cycling tracks and grounds 單車徑 | list |
| `dgpg` | Dog gardens / pet gardens 寵物公園 | list |
| `swimming-pools` | Swimming pools 游泳池 | GeoJSON |
| `beaches` | Beaches 泳灘 | GeoJSON |
| `hc` | Holiday camps 度假營 | GeoJSON |
| `wsc` | Water sports centres 水上活動中心 | GeoJSON |

`sc` here means **s**ports **c**entres and `tc` means **t**ennis **c**ourts. They are not
language codes: every file contains both English and Chinese.

More types (skateparks, roller skating rinks, bowling greens, archery ranges and others) are listed
under "Leisure and Cultural Services Department" on [DATA.GOV.HK](https://data.gov.hk/en-datasets/provider/hk-lcsd).

## Response Format: list datasets

```bash
curl -s "https://www.lcsd.gov.hk/datagovhk/facility/facility-sc.json"
```

```json
[
  {
    "District_en": "Kowloon City",
    "District_cn": "九龍城區",
    "Name_en": "Fat Kwong Street Sports Centre",
    "Name_cn": "佛光街體育館",
    "Address_en": "1 Fat Kwong Street, Ho Man Tin, Kowloon.",
    "Address_cn": "九龍何文田佛光街1號",
    "Facilities_en": "Arena, Table Tennis Table, Badminton Court...",
    "Facilities_cn": "主場、乒乓球枱、羽毛球場...",
    "Ancillary_facilities_en": "Changing Room, Locker...",
    "Opening_hours_en": "7:00a.m. - 11:00p.m.",
    "Maintenance_day_en": "...",
    "Phone": "2762 4506",
    "Remarks_en": "...",
    "Longitude": "114-10-52",
    "Latitude": "22-18-53"
  }
]
```

**Fields shared by every list dataset**:
- `District_en` / `District_cn` — District name
- `Name_en` / `Name_cn` — Facility name
- `Address_en` / `Address_cn` — Full address
- `Phone` — Contact number
- `Longitude` / `Latitude` — Degrees-minutes-seconds strings (`"114-10-52"` = 114°10'52"E).
  Convert with `deg + min/60 + sec/3600`.

**Fields that vary by dataset** — check they exist before using them:
- `Facilities_en` / `Facilities_cn` — Main facilities (comma-separated)
- `Ancillary_facilities_en` / `Ancillary_facilities_cn` — Changing rooms, lockers, parking
- `Opening_hours_en` / `Opening_hours_cn`
- `Maintenance_day_en` / `Maintenance_day_cn` — Regular closing day
- `Court_no_en` / `Court_no_cn` — Number of courts (court and pitch datasets)
- `Remarks_en` / `Remarks_cn`, `Photo_1`…`Photo_3`

A few datasets use the suffix `_b5` instead of `_cn` for some Chinese fields
(e.g. `Court_no_b5` in `tc`, `Facilities_b5` in `bbqs`).

## Response Format: GeoJSON datasets

```bash
curl -s "https://www.lcsd.gov.hk/datagovhk/facility/facility-swimming-pools.json"
```

A GeoJSON `FeatureCollection`. Each feature has `geometry.coordinates` as
`[longitude, latitude]` in decimal degrees, and `properties`:

- `NAME_EN` / `NAME_TC` — Facility name
- `ADDRESS_EN` / `ADDRESS_TC` — Address
- `SEARCH01_EN` / `SEARCH01_TC` — District (e.g. `"TAI PO"`)
- `LATITUDE` / `LONGITUDE` — Decimal degrees (WGS84)
- `NORTHING` / `EASTING` — HK 1980 Grid
- `LASTUPDATE`

These files do not carry opening hours or phone numbers.

## Searching

Every file returns the whole dataset. Filter client-side:

```bash
curl -s "https://www.lcsd.gov.hk/datagovhk/facility/facility-sc.json" | python3 -c "
import sys, json
facilities = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
district = 'Wan Chai'
for f in facilities:
    if district.lower() in f['District_en'].lower():
        print(f['Name_en'])
        print('  ', f['Address_en'])
        print('  ', f['Phone'], '|', f.get('Opening_hours_en', ''))
"
```

## Tips

- Pick the dataset from what the user asks for: "gym" → `fitrm`, "swimming" → `swimming-pools`
- A sports centre's `Facilities_en` lists what is inside it (badminton, squash, dance room…),
  so `sc` also answers "where can I play badminton indoors"
- Filter by district name first, then by keywords in the facilities text
- Booking is done through LCSD's SmartPLAY system. This data does not show availability
- Combine with hk-geodata to find the facilities nearest to a place
- Use 🏊 🏸 🏋️ ⚽ 🎾 emoji based on facility type
