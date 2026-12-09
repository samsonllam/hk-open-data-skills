---
name: hk-nearby
description: Find Hong Kong government and public facilities near a place, with address, phone and coordinates, from the CSDI Portal (Common Spatial Data Infrastructure 空間數據共享平台). Use when the user asks where the nearest elderly centre, care home, family service centre, public clinic, District Health Centre, Chinese medicine clinic, pharmacy (authorized seller of poisons), police station, fire station, AED, post office, posting box, iPostal station, public library, study room, community hall, free Wi-Fi hotspot or water dispenser is, or which of these a district has - 附近有冇長者中心 / 安老院 / 診所 / 警署 / 郵局 / 郵箱 / 圖書館 / 自修室 / 社區會堂 / 免費 Wi-Fi / 斟水機 / AED 除顫器. One query pattern with a distance filter covers every layer. Lists of locations only - no live queues, vacancies or "open now" status.
license: MIT
---

# HK Nearby Skill

Government facility lists with coordinates from the CSDI Portal (空間數據共享平台), queried with one
pattern: a distance or attribute filter in the request, GeoJSON in WGS84 back. No API key needed.

These are directories. They say where a facility is and, for some layers, its phone number
and opening hours as text. They do not say whether it is open now, how long the queue is or
whether it has places.

## Use Another Skill For

| Question | Skill |
|----------|-------|
| Schools and kindergartens | `hk-schools` |
| Recycling bins and collection points | `hk-recycling` |
| Sports centres, pools, pitches, beaches (LCSD) | `hk-facilities` |
| Public hospitals and A&E | `hk-hospital` |
| Car parks, parking meters, EV chargers | `hk-parking` |
| Public housing estates | `hk-housing` |
| Public toilets, markets, refuse collection points (FEHD) | `hk-amenities` |
| Bank branches and ATMs | `hk-finance` |
| Immigration offices, identity card offices, births, deaths and marriage registries | `hk-immigration` |
| Country park hiking trails | `hk-hiking` |
| Turning a place name or address into coordinates | `hk-geodata` |

## Layers

Every layer below is layer `0` of its own service. Field names differ between layers: use
the ones in the row. Fields ending in `EN` have a Chinese twin ending in `TC`
(`NameEN` → `NameTC`, `NAME_EN` → `NAME_TC`, `Name_ENG` → `Name_TC`).

| Facility | 設施 | Dataset id | Name, address and other useful fields |
|----------|------|------------|---------------------------------------|
| Neighbourhood elderly centres | 長者鄰舍中心 | `swd_rcd_1629267205235_34036` | `NameEN` `AddressEN` `DistrictEN` `TelephoneEN` `NameofOrganisationEN` |
| District elderly community centres | 長者地區中心 | `swd_rcd_1629267205235_1216` | `NameEN` `AddressEN` `DistrictEN` `TelephoneEN` `RemarksEN` |
| Residential care homes for the elderly | 安老院 | `swd_rcd_1633511356628_23572` | `NameEN` `AddressEN` `DistrictEN` |
| Integrated family service centres | 綜合家庭服務中心 | `swd_rcd_1629267205216_83560` | `NameEN` `AddressEN` `DistrictEN` `OpeningHoursEN` `TelephoneEN` |
| Hospital Authority family medicine clinics | 家庭醫學診所 | `fhb_rcd_1637050485482_89683` | `NameEN` `AddressEN` `ClusterEN` `OpeningHoursEN` `TelephoneEN` `BookingTelNoEN` |
| Department of Health clinics and health centres | 衞生署診所及健康中心 | `dh_rcd_1629267205213_98466` | `NameEN` `AddressEN` `CategoryEN` `OpeningHoursEN` `TelephoneEN` |
| District Health Centres | 地區康健中心 | `hhb_rcd_1669035685038_69322` | `NameEN` `AddressEN` `DistrictEN` `CentreTypeEN` `TelephoneEN` `WebsiteEN` |
| Chinese medicine clinics cum training and research centres | 中醫診所暨教研中心 | `fhb_rcd_1636944642063_75501` | `NameEN` `AddressEN` `DistrictEN` `ServiceHoursEN` `TelephoneEN` |
| Authorized sellers of poisons (pharmacies) | 獲授權毒藥銷售商 | `dh_rcd_1670482195182_20237` | `NameEN` `AddressEN` `DistrictEN` `WorkinghoursofPharmacistEN` `OpeningHoursEN` `TelephoneEN` |
| Police stations | 警署 | `police_rcd_1639562064290_95464` | `NAME_EN` `ADDRESS_EN` `Area_EN` `Office_hours_EN` `Telephone_EN` |
| Fire stations | 消防局 | `hkfsd_rcd_1634798867463_89696` | `Name_ENG` `Address_ENG` `District_ENG` `Telephone` |
| Automated external defibrillators (AED) | 自動心臟除顫器 | `hkfsd_rcd_1695974242578_37917` | `AED_Name` `AED_Addres` (English only) |
| Post offices | 郵政局 | `hkpo_rcd_1638773445050_9581` | `NameEN` `AddressEN` `DistrictEN` `OpeningHoursEN` `ScopeOfServicesEN` |
| Street posting boxes | 郵箱 | `hkpo_rcd_1638773801007_13653` | `NameEN` `AddressEN` `DistrictEN` `LastCollectionTimeEN` |
| iPostal stations | 智郵站 | `hkpo_rcd_1639010988627_23643` | `NameEN` `AddressEN` `DistrictEN` `OpenHourWeekDayEN` `MaxSizeEN` |
| Public libraries | 圖書館 | `lcsd_rcd_1629267205214_44807` | `NameEN` `AddressEN` `DistrictEN` `LibraryTypeEN` `OpeningHoursEN` `TelephoneEN` |
| Community halls and community centres | 社區會堂及社區中心 | `had_rcd_1634531497753_36049` | `NameEN` `AddressEN` `DistrictEN` `OpeningHoursEN` `TelephoneEN` |
| Study rooms | 自修室 | `edb_rcd_1633320468580_185` | `NAME_EN` `ADDRESS_EN` |
| Wi-Fi.HK hotspots | Wi-Fi.HK | `dpo_rcd_1629267205215_74392` | `NAME_EN` `ADDRESS_EN` |
| Water dispensers in government venues | 飲水機 | `epd_rcd_1638154342238_45289` | `NameEN` `AddressEN` `DistrictEN` `VenueTypeEN` `NumberofWaterDispensersEN` |

The full field list of each layer, the owner department and a note on each layer's traps
are in [references/csdi-layers.md](references/csdi-layers.md). Read the entry of a layer
before using fields that are not in this table.

"Authorized sellers of poisons" are premises registered under the Pharmacy and Poisons
Ordinance for the retail sale of poisons. Call them that when you answer; the layer is not a
list of every shop that sells medicine.

## The Query

```
https://portal.csdi.gov.hk/server/rest/services/common/{DATASET_ID}/FeatureServer/0/query
```

This is the ArcGIS REST API that the CSDI Portal offers for each dataset. Always send a
filter (`geometry` with `distance`, or `where`) and a short `outFields` list.

```bash
# Elderly centres within 800 m of a point (longitude,latitude)
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/swd_rcd_1629267205235_34036/FeatureServer/0/query?f=geojson" \
  --data-urlencode "geometry=114.1694,22.3193" \
  -d geometryType=esriGeometryPoint -d inSR=4326 \
  -d distance=800 -d units=esriSRUnit_Meter \
  -d "outFields=NameEN,NameTC,AddressTC,TelephoneEN"
```

| Parameter | Value | Notes |
|-----------|-------|-------|
| `f` | `geojson` | GeoJSON, always in WGS84. `json` gives the Esri format (see Coordinates) |
| `geometry` | `{LONGITUDE},{LATITUDE}` | The search point. Longitude first |
| `geometryType` | `esriGeometryPoint` | Needed with a point. For a box use `esriGeometryEnvelope` and `geometry={MIN_LON},{MIN_LAT},{MAX_LON},{MAX_LAT}` |
| `inSR` | `4326` | Says the search point is WGS84. Without it most layers match nothing, because they are stored in the Hong Kong 1980 Grid |
| `distance` | e.g. `800` | Radius around the point |
| `units` | `esriSRUnit_Meter` | Without it the request matches nothing. `esriSRUnit_Kilometer` also works |
| `where` | SQL condition | e.g. `DistrictEN='SHA TIN'`, `NameTC LIKE '%耆康%'`. Can be combined with `geometry` |
| `outFields` | field list, or `*` | Without it only one name field comes back |
| `returnGeometry` | `false` | Leave the coordinates out |
| `returnCountOnly` | `true` | With `f=json` answers `{"count":N}`. Needs a `where` or a `geometry` |
| `returnDistinctValues` | `true` | With `outFields={FIELD}` and `returnGeometry=false`: the distinct values of a field |
| `orderByFields` | e.g. `OBJECTID` | Needed for stable paging |
| `resultRecordCount`, `resultOffset` | numbers | Page size and offset |

`curl -G` with `--data-urlencode` does the URL encoding of quotes, `%`, spaces and Chinese text.

```bash
# By name, in Chinese
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/swd_rcd_1629267205235_34036/FeatureServer/0/query?f=geojson" \
  --data-urlencode "where=NameTC LIKE '%耆康%'" \
  -d "outFields=NameTC,AddressTC,TelephoneTC"

# Which values does a field have? Do this before filtering on a district or category
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/dh_rcd_1629267205213_98466/FeatureServer/0/query?f=json" \
  --data-urlencode "where=1=1" -d "outFields=CategoryEN,CategoryTC" \
  -d returnDistinctValues=true -d returnGeometry=false

# How many match?
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/hkpo_rcd_1638773445050_9581/FeatureServer/0/query?f=json" \
  --data-urlencode "where=DistrictEN='SHA TIN'" -d returnCountOnly=true
```

### Response Format

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "Point", "coordinates": [114.17051684350682, 22.315092273104721] },
      "properties": {
        "NameEN": "Lo Yau Yuk Sheung Neighbourhood Elderly Centre",
        "NameTC": "盧邱玉霜耆暉中心",
        "AddressTC": "九龍油麻地彌敦道570-572號基利商業大廈3樓",
        "TelephoneEN": "2782 0220"
      }
    }
  ]
}
```

- `geometry.coordinates` is `[longitude, latitude]`
- `properties` holds the fields asked for in `outFields`
- When more rows match than were returned, the response also has `"exceededTransferLimit": true`
- Results are **not sorted by distance**. Sort them yourself:

```bash
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/hkpo_rcd_1638773445050_9581/FeatureServer/0/query?f=geojson" \
  --data-urlencode "geometry=114.1694,22.3193" -d geometryType=esriGeometryPoint -d inSR=4326 \
  -d distance=1500 -d units=esriSRUnit_Meter -d "outFields=NameTC,AddressTC,OpeningHoursTC" | python3 -c "
import json, math, sys
lon0, lat0 = 114.1694, 22.3193
def metres(lon, lat):
    x = math.radians(lon - lon0) * math.cos(math.radians((lat + lat0) / 2))
    return 6371000 * math.hypot(x, math.radians(lat - lat0))
rows = json.load(sys.stdin)['features']
for f in sorted(rows, key=lambda f: metres(*f['geometry']['coordinates'])):
    p = f['properties']
    print(round(metres(*f['geometry']['coordinates'])), 'm', p['NameTC'], p['AddressTC'], '|', (p['OpeningHoursTC'] or '').replace('<br>', '; '))
"
```

The distances are straight lines, not walking distances.

### Coordinates

- `f=geojson` always returns **WGS84** longitude and latitude, whatever the layer stores
- `f=json` returns `{"attributes": {...}, "geometry": {"x": ..., "y": ...}}` in the layer's own
  system. For most layers that is the Hong Kong 1980 Grid (`"wkid":102140,"latestWkid":2326`),
  with `x` an easting such as `829110.9` and `y` a northing. Add `outSR=4326` to get
  longitude and latitude
- Many layers also carry `Latitude` / `Longitude` (or `LATITUDE` / `LONGITUDE`) and
  `Easting` / `Northing` as ordinary fields. Prefer the geometry: it is there for every layer

### Paging and Limits

- One response holds at most 3,000 rows (`maxRecordCount`). A request without a filter
  returns the first 3,000 with every field you asked for, which is several megabytes with
  `outFields=*`. Never do that: filter in the request
- To walk a large layer, send `orderByFields=OBJECTID`, `resultRecordCount={N}` and
  `resultOffset={START}`, and continue while the response has `exceededTransferLimit`
- A page past the end is an empty `features` list

## Edge Cases

- **Errors come back with HTTP 200.** A wrong field name, a missing `where` or a bad layer id
  answers `{"error":{"code":400,"message":"Unable to complete operation.", ...}}`. Check for
  an `error` key before reading `features`
- **A URL without `f=` is refused** (HTTP 403, "Services Directory" disabled). Always send
  `f=geojson` or `f=json`
- **Text comparison is case-sensitive**, and district values are upper case:
  `DistrictEN='SHA TIN'` matches, `'Sha Tin'` does not. Use `UPPER(DistrictEN)='SHA TIN'`
  when unsure
- **District spellings differ between layers**: `CENTRAL & WESTERN` in one,
  `CENTRAL AND WESTERN` in another, `KOWLOON CITY DISTRICT` in a third, and two health
  layers use local area names such as `NGAU TAU KOK`. The Chinese values vary too (`葵青`,
  `葵青區`). Get the distinct values first, or filter by distance instead
- **Missing values** are `null`, or the text `N.A.`. Treat both as "not given"
- **`<br>` tags** appear inside opening hours and service lists. Replace them with a
  separator before showing the text
- **`LastUpdate` is a number** in layers where it is a date field: milliseconds since
  1970-01-01 UTC (`1791163856000`). Other layers have a text `LASTUPDATE`
  (`2025-12-10 14:22:44`). It is when the row was last edited, not when it was last checked
- **The AED layer has `MultiPoint` geometry**: `coordinates` is a list of points. Take the
  first one
- **Generic field names.** Wi-Fi.HK, study rooms and police stations have fields called
  `SEARCH01_EN`, `NSEARCH04_EN` and so on, and the service gives no label for them. Show a
  value only when it explains itself (a phone number, a web address) and do not name the field
- In the neighbourhood elderly centre layer a sub-base is a separate row with `(Sub-base)` /
  `(分處)` in the name

## Other Layers

The portal has many more datasets. Search its catalogue by keyword, in English or Chinese:

```bash
curl -s "https://portal.csdi.gov.hk/geoportal/rest/metadata/search?q=library&size=5&f=json"
```

Each entry of `results` has `id` (the dataset id), `title`, `description`, `author.name`
(the department) and `links`. A link with `"dctype": "FeatureServer"` means the query above
works for that dataset. Several words are matched loosely and the ranking is poor, so read
the titles. Page with `from={START}` (first result is 1). `total` is a number, but an object
when nothing matched.

Then read the layer's own description to learn its field names before querying:

```bash
curl -s "https://portal.csdi.gov.hk/server/rest/services/common/lcsd_rcd_1629267205214_44807/FeatureServer/0?f=json"
```

`name` is the layer name, `fields[]` has each field's `name`, `alias` (the label, when the
owner gave one) and `type`, and `maxRecordCount` is the row limit. A dataset can have more
than one layer: `FeatureServer?f=json` lists them in `layers[]` with `id` and `name`.

Only the layers in the table above are checked by this project. For any other layer, look
at a few rows before trusting a field.

## WFS Alternative

The portal serves the same layers as OGC WFS 2.0. Use it only if a client needs WFS: it has
no distance filter and attribute filters need XML.

```bash
curl -s "https://portal.csdi.gov.hk/server/services/common/swd_rcd_1629267205235_34036/MapServer/WFSServer?service=WFS&version=2.0.0&request=GetFeature&typeNames=NEC&outputFormat=GeoJSON&count=5&bbox=22.31,114.16,22.33,114.18"
```

- `typeNames` is the layer name from [references/csdi-layers.md](references/csdi-layers.md)
- **`bbox` is latitude first**: `{MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON}`. Longitude first
  matches nothing and gives no error
- `outputFormat=GeoJSON` returns WGS84 `[longitude, latitude]` with
  `"crs":{"properties":{"name":"EPSG:4326"}}`, although the capabilities document names
  EPSG:2326 as the default system
- `count` limits the rows (10,000 at most) and `startIndex` pages. `resultType=hits` returns
  XML with the total in `numberMatched="..."` and no rows
- A wrong `typeNames` gives HTTP 400 with an XML `ExceptionReport`

## Presentation Guidelines

- Give the name, the address and the straight-line distance, nearest first. Add the phone
  number and opening hours when the layer has them
- Say which list the answer comes from (e.g. "Social Welfare Department list of
  neighbourhood elderly centres") and that it is a directory, not a live status
- Answer in the user's language with the matching `TC` or `EN` fields
- If nothing is within the radius, widen it once (for example 800 m to 2 km) and say so
- Use 📍 for a place and 📞 for a phone number
- Opening hours are text written by each department. Quote them; do not work out "open now"
  from them unless the text is unambiguous

Source: the Government of the Hong Kong SAR through the CSDI Portal, and the department named
for each layer. The portal's terms ask users to identify the Government and the CSDI Portal
as the source. API guide: [Dataset and Catalogue Service API](https://portal.csdi.gov.hk/csdi-webpage/doc/GeoSpatialServices).
Terms: [CSDI Portal Terms and Conditions of Use](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC).
