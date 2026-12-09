---
name: hk-geodata
description: Search and look up Hong Kong geographic locations, addresses, landmarks, and places using the government Location Search API and the Address Lookup Service (ALS). Use when the user asks about locations in Hong Kong, needs to find or validate a street address or building, wants to know which district a place or address is in, or needs latitude and longitude for any HK location. Also useful for resolving place names and addresses to coordinates for other HK data skills.
license: MIT
---

# HK GeoData Skill

Find places and addresses in Hong Kong. No API key needed.

| You have | Use | Returns |
|----------|-----|---------|
| A place, landmark, station or facility name | Location Search API (below) | HK 1980 Grid coordinates, convert them |
| A street address, building or estate name | [Address Lookup Service](#address-lookup-service-als) | Latitude and longitude directly, district, structured address |

## API Endpoint

```
https://www.map.gov.hk/gs/api/v1.0.0/locationSearch?q={QUERY}
```

URL-encode the query, including Chinese text.

## How to Query

```bash
curl -s "https://www.map.gov.hk/gs/api/v1.0.0/locationSearch?q=central"
# Chinese works too, but must be URL-encoded
curl -s -G "https://www.map.gov.hk/gs/api/v1.0.0/locationSearch" --data-urlencode "q=荃灣西站"
```

## Response Format

Returns a JSON array of matching locations:

```json
[
  {
    "nameEN": "CENTRAL BARRACKS",
    "nameZH": "中環軍營",
    "addressEN": "",
    "addressZH": "",
    "districtEN": "Central and Western District",
    "districtZH": "中西區",
    "x": 834873.0,
    "y": 815899.0
  }
]
```

**Fields**:
- `nameEN` / `nameZH` — Place name (English / Chinese)
- `addressEN` / `addressZH` — Street address, often empty
- `districtEN` / `districtZH` — HK district
- `x`, `y` — Easting and northing on the **HK 1980 Grid** (EPSG:2326), in metres. These are not latitude/longitude.

Results are keyword matches, not ranked by importance: a search for a station name
returns facilities inside it first. Read several results and pick the one whose name
and district fit what the user meant.

## Coordinate Conversion (HK 1980 Grid → WGS84)

Other skills (parking, facilities, transport stops) use WGS84 latitude/longitude, so convert before comparing.

### Precise: Lands Department transformation API
```bash
curl -s "https://www.geodetic.gov.hk/transform/v2/?inSys=hkgrid&outSys=wgsgeog&e=834873&n=815899"
# {"wgsLat": 22.281967637, "wgsLong": 114.163338129}

# Reverse (WGS84 → HK 1980 Grid)
curl -s "https://www.geodetic.gov.hk/transform/v2/?inSys=wgsgeog&outSys=hkgrid&lat=22.281967637&long=114.163338129"
# {"hkN": 815899.0, "hkE": 834873.0}
```

### Quick approximation (no network call)
```python
def hk_grid_to_wgs84(x, y):
    """Approximate HK 1980 Grid (x=easting, y=northing) to WGS84. Within about 40 m anywhere in Hong Kong."""
    lat = 22.310602 + (y - 819069.80) / 110767.0
    lon = 114.181009 + (x - 836694.05) / 103003.0
    return round(lat, 6), round(lon, 6)
```

The approximation is good enough for "which car park is nearest". Use the API, or
`pyproj` with EPSG:2326 → EPSG:4326, when you need metre-level accuracy.

### Distances

Grid coordinates are in metres, so the distance between two search results is simply
`math.hypot(x1 - x2, y1 - y2)`. For two WGS84 points inside Hong Kong:

```python
import math

def metres_between(lat1, lon1, lat2, lon2):
    return math.hypot((lat1 - lat2) * 110767, (lon1 - lon2) * 103003)
```

A bounding box of ±0.005° latitude and ±0.005° longitude is roughly 500 m each way.

## Address Lookup Service (ALS)

The Digital Policy Office's address lookup returns the building that matches a street address,
with its district and **WGS84 latitude and longitude in the same response**. No grid conversion.

```bash
# English address
curl -s -G -H "Accept: application/json" "https://www.als.gov.hk/lookup" --data-urlencode "q=1 Tim Mei Avenue Admiralty" --data-urlencode "n=3"
# Chinese address
curl -s -G -H "Accept: application/json" "https://www.als.gov.hk/lookup" --data-urlencode "q=荃灣大河道100號" --data-urlencode "n=3"
```

**The `Accept: application/json` header is required for JSON.** Without it the answer is XML.

| Parameter | Meaning |
|-----------|---------|
| `q` | The address, building or estate name. Required, URL-encoded, at most 255 characters |
| `n` | Maximum number of results, 1 to 200. The default is 200, so always set it |
| `t` | Score tolerance, 0 to 80, default 35: only results within `t` points of the best score are returned |
| `b` | `1` turns off matching on similar spelling or pronunciation. Default `0` |

Optional headers: `Accept-Language: en` or `zh-Hant` returns only that language's address part.
`Accept-Encoding: gzip` is supported.

### Response Format

```json
{
  "RequestAddress": { "AddressLine": ["1 Tim Mei Avenue Admiralty"] },
  "SuggestedAddress": [
    {
      "Address": {
        "PremisesAddress": {
          "EngPremisesAddress": {
            "BuildingName": "CITIC TOWER",
            "EngStreet": { "StreetName": "TIM MEI AVENUE", "BuildingNoFrom": "1" },
            "EngDistrict": { "DcDistrict": "CENTRAL & WESTERN DISTRICT" },
            "Region": "HK"
          },
          "ChiPremisesAddress": {
            "Region": "香港",
            "ChiDistrict": { "DcDistrict": "中西區" },
            "ChiStreet": { "StreetName": "添美道", "BuildingNoFrom": "1" },
            "BuildingName": "中信大廈"
          },
          "GeoAddress": "3526315752T20050430",
          "GeospatialInformation": { "Northing": "815752", "Easting": "835263", "Latitude": "22.28064", "Longitude": "114.16712" }
        }
      },
      "ValidationInformation": { "Score": 85.92 }
    }
  ]
}
```

- `SuggestedAddress[]` — candidates, best match first
- `ValidationInformation.Score` — match score, for ordering and reference only. A low top
  score (around 50) means nothing really matched
- `EngPremisesAddress` / `ChiPremisesAddress` — the structured address. Parts appear **only when
  they apply**, so read every one with a default:
  - `BuildingName`
  - `EngEstate.EstateName` / `ChiEstate.EstateName`, with an optional `EngPhase.PhaseName` inside
  - `EngBlock` / `ChiBlock` — `BlockDescriptor` and `BlockNo`. In English,
    `BlockDescriptorPrecedenceIndicator` `Y` means "BLOCK 1" order, `N` means "NORTH BLOCK" order
  - `EngStreet` / `ChiStreet` — `StreetName`, `BuildingNoFrom`, optional `BuildingNoTo` and `LocationName`
  - `EngVillage` / `ChiVillage` — `VillageName`, `BuildingNoFrom`, for village addresses
  - `EngDistrict.DcDistrict` / `ChiDistrict.DcDistrict` — District Council district, e.g. `TSUEN WAN DISTRICT` / `荃灣區`
  - `Region` — `HK`, `KLN` or `NT` (`香港`, `九龍`, `新界`)
- `GeospatialInformation` — `Latitude` and `Longitude` (WGS84) and `Northing` and `Easting`
  (HK 1980 Grid). **All four are strings**: convert with `float()`
- `GeoAddress` — a 19-character identifier of the building. Look one up again with
  `https://www.als.gov.hk/galookup?ga={GEOADDRESS}`

### Edge Cases

- **No match**: the response has `RequestAddress` only and **no `SuggestedAddress` key**. Use `.get("SuggestedAddress", [])`
- **It matches addresses, not places.** A station or landmark name can return unrelated
  buildings with a low score (`Tsuen Wan West Station` returns a substation in Sai Ying Pun).
  Use the Location Search API for stations, parks, facilities and other place names
- An estate query can return the estate itself and a separate entry for each block, all at the same street number
- English values are in capitals
- HTTP 429 means too many requests in a short time: slow down and retry

```python
import json, urllib.parse, urllib.request

def als(query, n=3):
    req = urllib.request.Request("https://www.als.gov.hk/lookup?" + urllib.parse.urlencode({"q": query, "n": n}),
                                 headers={"Accept": "application/json"})
    out = []
    for s in json.loads(urllib.request.urlopen(req).read()).get("SuggestedAddress", []):
        a = s["Address"]["PremisesAddress"]
        eng, geo = a.get("EngPremisesAddress", {}), a["GeospatialInformation"]
        out.append({
            "building": eng.get("BuildingName") or eng.get("EngEstate", {}).get("EstateName", ""),
            "district": eng.get("EngDistrict", {}).get("DcDistrict", ""),
            "lat": float(geo["Latitude"]), "lon": float(geo["Longitude"]),
            "score": s["ValidationInformation"]["Score"],
        })
    return out
```

Specification: [Data Dictionary for Address Lookup Service](https://www.als.gov.hk/docs/Data_Dictionary_for_ALS_EN.pdf).

## Usage Tips

- Both services work with English and Chinese input
- For a street address or building, use ALS: it gives latitude and longitude directly. For a place name, use Location Search
- Use district info to disambiguate similar names
- Combine with other HK skills: find the location, convert to WGS84, then look for nearby parking or facilities

## HK Districts (18)

Central & Western, Wan Chai, Eastern, Southern, Yau Tsim Mong, Sham Shui Po, Kowloon City, Wong Tai Sin, Kwun Tong, Tsuen Wan, Tuen Mun, Yuen Long, North, Tai Po, Sha Tin, Sai Kung, Kwai Tsing, Islands
