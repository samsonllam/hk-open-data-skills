---
name: hk-recycling
description: Find recycling bins and recyclable collection points in Hong Kong by what they accept and where they are, from the Environmental Protection Department's "Waste Less" data on the CSDI Portal. Use when the user asks where to recycle glass bottles, plastic bottles, paper, metal cans, old batteries, fluorescent tubes, small appliances, computers, clothes, beverage cartons or food waste, where the nearest recycling station (GREEN@ sites such as 綠在沙田), recycling store or smart bin is, or 邊度可以回收玻璃樽 / 膠樽 / 廢紙 / 鋁罐 / 充電池 / 慳電膽光管 / 舊電器 / 舊衫 / 紙包飲品盒 / 廚餘, 附近有冇回收站 / 回收環保站 / 回收桶. Gives location, accepted types, who may use the point and, for staffed points, opening hours and phone. Does not say what happens to the material or whether a bin is full.
license: MIT
---

# HK Recycling Skill

Recyclable collection points (回收點) from the Environmental Protection Department (EPD 環境保護署),
the data behind its "Waste Less" mobile app. Served by the CSDI Portal. No API key needed.

The layer has several thousand points, and a large share of them are inside housing estates
for residents only. A useful answer needs three filters **in the request**: what the user
wants to recycle, a distance, and usually "open to the public".

## API Endpoint

```
https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1630899452408_9505/FeatureServer/0/query
```

```bash
# Where can the public recycle glass bottles within 500 m of a point (longitude,latitude)?
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1630899452408_9505/FeatureServer/0/query?f=geojson" \
  --data-urlencode "geometry=114.1641,22.2780" \
  -d geometryType=esriGeometryPoint -d inSR=4326 \
  -d distance=500 -d units=esriSRUnit_Meter \
  --data-urlencode "where=waste_type LIKE '%Glass Bottles%' AND accessibilty_notes='Note: For public use'" \
  -d "outFields=cp_id,address_en,address_tc,waste_type,legend,openhour_tc,contact_tc"
```

| Parameter | Value | Notes |
|-----------|-------|-------|
| `f` | `geojson` | GeoJSON in WGS84. Use `json` with `returnCountOnly` |
| `geometry` | `{LONGITUDE},{LATITUDE}` | The search point. Longitude first |
| `geometryType` | `esriGeometryPoint` | Needed with a point |
| `inSR` | `4326` | Says the point is WGS84. Always send it |
| `distance`, `units` | e.g. `500`, `esriSRUnit_Meter` | Radius. Without `units` nothing matches |
| `where` | SQL condition | See the recipes below. Can be used with or without `geometry` |
| `outFields` | field list, or `*` | Without it only `cp_id` comes back |
| `returnCountOnly` | `true` | With `f=json` answers `{"count":N}` |
| `resultRecordCount`, `resultOffset`, `orderByFields` | | Paging, see Edge Cases |

This is the general CSDI query. `hk-nearby` describes it in full.

## Response Format

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "Point", "coordinates": [114.16408800000011, 22.27798800000005] },
      "properties": {
        "cp_id": "2722",
        "address_en": "Queensway Government Offices - 66 Queensway, Hong Kong",
        "address_tc": "金鐘道政府合署 - 香港金鐘道66號",
        "waste_type": "Glass Bottles,Metals,Paper,Plastics,Rechargeable Batteries",
        "legend": "Recycling Bins at Public Place",
        "openhour_tc": null,
        "contact_tc": null
      }
    }
  ]
}
```

`geometry.coordinates` is `[longitude, latitude]` in WGS84.

| Field | Meaning |
|-------|---------|
| `cp_id` | Identifier of the collection point. A string here |
| `cp_state` | Status of the point. Every row is `Accepted` |
| `district_id` | District, with underscores: `Central_Western`, `Eastern`, `Southern`, `Wan_Chai`, `Sham_Shui_Po`, `Kowloon_City`, `Kwun_Tong`, `Wong_Tai_Sin`, `Yau_Tsim_Mong`, `Islands`, `Kwai_Tsing`, `North`, `Sai_Kung`, `Sha_Tin`, `Tai_Po`, `Tsuen_Wan`, `Tuen_Mun`, `Yuen_Long` |
| `address_en`, `address_tc`, `address_sc` | First address line. Usually the place name, a dash and the street address |
| `address2_en`, `address2_tc`, `address2_sc` | Second address line, often `null` |
| `lat`, `lgt` | Latitude and longitude (WGS84) as **strings**. `lgt` is the longitude |
| `waste_type` | What the point accepts: values from the table below, joined by commas without spaces |
| `legend` | Category of the point, see below |
| `accessibilty_notes` | Who may use it, see below. The field name is misspelt in the data; use it as it is |
| `contact_en`, `contact_tc`, `contact_sc` | Contact, usually a phone number. Often `null` |
| `openhour_en`, `openhour_tc`, `openhour_sc` | Opening hours as free text. `null` for most unstaffed bins |
| `OBJECTID` | Row number of the service. Use `cp_id` to refer to a point |

### Waste types

| `waste_type` value | 中文 |
|--------------------|------|
| `Paper` | 紙張 |
| `Metals` | 金屬 |
| `Plastics` | 塑膠 |
| `Plastic Bottle` | |
| `Glass Bottles` | 玻璃樽 |
| `Beverage Cartons` | 紙包飲品盒 |
| `Rechargeable Batteries` | 充電池 |
| `Fluorescent Lamp` | 慳電膽及光管 |
| `Small Electrical and Electronic Equipment` | 小型電器 |
| `Regulated Electrical Equipment` | 四電一腦 |
| `Computers` | |
| `Printer Cartridges` | |
| `Clothes` | 衣服 |
| `Barbeque Fork` | 燒烤叉 |
| `Food Waste` | |
| `Other Description` | |

The values are English only. The Chinese names are the ones EPD uses in the dataset's own
Chinese description; it gives none for the blank rows. The data dictionary does not define
the types further, so do not tell a user which exact items count as, say, "regulated
electrical equipment": point them to the collection point's contact.

### Categories (`legend`)

| `legend` value | Opening hours in the data |
|----------------|---------------------------|
| `Recycling Stations/Recycling Stores` | yes |
| `Recycling Spots` | yes |
| `Street Corner Recycling Shops` | yes |
| `Smart Bin` | nearly all |
| `NGO Collection Points` | most |
| `Recycling Bins at Public Place` | few |
| `Private Collection Points (e.g. housing estates, shopping centres)` | hardly any |

A few rows have `legend` `null`. The data dictionary only calls this field "category of the
recyclable collection point" and does not describe the categories.

### Who may use a point (`accessibilty_notes`)

`Note: For public use`, `Note: For residents of the estate only`, `Note: For residents only`,
`Note: For staff of the company only`, `Note: For members of the institution only`,
`Note: For students and staff of the institution only`, `Note: For tenants of the mall only`,
or `null`.

A large share of the points are for residents only. Unless the user lives in the estate,
filter with `accessibilty_notes='Note: For public use'`.

## Recipes

Put these in `where` (with `--data-urlencode "where=..."`):

| Goal | `where` |
|------|---------|
| Accepts one type | `waste_type LIKE '%Glass Bottles%'` |
| Accepts two types | `waste_type LIKE '%Paper%' AND waste_type LIKE '%Metals%'` |
| Open to everyone | `accessibilty_notes='Note: For public use'` |
| Staffed recycling stations and stores | `legend='Recycling Stations/Recycling Stores'` |
| One district | `district_id='Sha_Tin'` |
| The GREEN@ recycling stations (`GREEN@SHA TIN` 綠在沙田 and so on) | `address_tc LIKE '綠在%'` |
| One point | `cp_id='2722'` |

- `LIKE '%Plastic%'` matches both `Plastics` and `Plastic Bottle`. Write `'%Plastics%'` or
  `'%Plastic Bottle%'`
- `LIKE '%Electrical%'` matches both electrical types. Write the full value
- Values are case-sensitive
- Old batteries: `Rechargeable Batteries` is the only battery type in the data

Nearest first, in Chinese:

```bash
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1630899452408_9505/FeatureServer/0/query?f=geojson" \
  --data-urlencode "geometry=114.1694,22.3193" -d geometryType=esriGeometryPoint -d inSR=4326 \
  -d distance=800 -d units=esriSRUnit_Meter \
  --data-urlencode "where=waste_type LIKE '%Rechargeable Batteries%' AND accessibilty_notes='Note: For public use'" \
  -d "outFields=address_tc,address2_tc,waste_type,legend,openhour_tc,contact_tc" | python3 -c "
import json, math, sys
lon0, lat0 = 114.1694, 22.3193
def metres(lon, lat):
    x = math.radians(lon - lon0) * math.cos(math.radians((lat + lat0) / 2))
    return 6371000 * math.hypot(x, math.radians(lat - lat0))
rows = json.load(sys.stdin)['features']
for f in sorted(rows, key=lambda f: metres(*f['geometry']['coordinates']))[:8]:
    p = f['properties']
    print(round(metres(*f['geometry']['coordinates'])), 'm |', p['address_tc'], p['address2_tc'] or '', '|', p['legend'], '|', p['openhour_tc'] or '-', '|', p['contact_tc'] or '-')
"
```

Count before listing when the area is large:

```bash
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1630899452408_9505/FeatureServer/0/query?f=json" \
  --data-urlencode "where=district_id='Sha_Tin' AND waste_type LIKE '%Food Waste%'" -d returnCountOnly=true
```

## Edge Cases

- **Never query without a filter.** One response holds at most 3,000 rows and the layer has
  several times that. With `outFields=*` an unfiltered page is several megabytes
- **Results are not sorted by distance.** Sort them yourself, as above. Distances are straight lines
- **Paging**: if the response has `"exceededTransferLimit": true`, more rows matched. Narrow
  the filter, or page with `orderByFields=OBJECTID`, `resultRecordCount={N}` and `resultOffset={START}`
- **Errors come back with HTTP 200** as `{"error":{"code":400, ...}}`, for example for a
  misspelt field or a missing `where`. Check for `error` before reading `features`
- **A URL without `f=` is refused** with HTTP 403
- **No date in the data.** EPD updates the list irregularly, when the owner of a point reports
  a change. A bin may have been removed since: say that the list may be out of date
- **Opening hours are long free text** with exceptions for festivals and bad weather. Quote
  the main hours and mention that exceptions apply
- `cp_state` is `Accepted` in the data; the data dictionary writes it in lower case
- `lat` / `lgt` are strings and repeat the geometry. Read the geometry

## Presentation Guidelines

- Lead with the nearest points that accept the item and are open to the public: place name,
  address, distance, category
- Show opening hours and the phone number when present. For an unstaffed bin say nothing
  about hours
- List what else the point accepts only if the user asked
- If the only nearby points are for residents or staff, say so instead of sending the user there
- Use ♻️ for a collection point
- Say the source is EPD's recyclable collection points list and that it may lag behind changes
  on the ground
- The data cannot say whether a bin is full, what condition items must be in, or whether a
  reward scheme applies

Source: Environmental Protection Department, through the CSDI Portal. The portal's terms ask
users to identify the Government and the CSDI Portal as the source.
Specification: [Data Specification for Waste Less - Recyclable Collection Points Data](https://www.epd.gov.hk/datagovhk/psi-Recyclable-dataDictionary-en.pdf).
Dataset page: [Recyclable Collection Points Data](https://data.gov.hk/en-data/dataset/hk-epd-recycteam-waste-less-recyclable-collection-points-data).
API guide: [Dataset and Catalogue Service API](https://portal.csdi.gov.hk/csdi-webpage/doc/GeoSpatialServices).
