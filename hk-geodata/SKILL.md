---
name: hk-geodata
description: Search and look up Hong Kong geographic locations, addresses, landmarks, and places using the government Location Search API. Use when the user asks about locations in Hong Kong, needs to find an address, wants to know which district a place is in, or needs coordinates for any HK location. Also useful for resolving place names to coordinates for other HK data skills.
license: MIT
---

# HK GeoData Skill

Search Hong Kong locations using the government Location Search API (the search behind GeoInfo Map). No API key needed.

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

## Usage Tips

- Search works with English and Chinese place names
- Use district info to disambiguate similar names
- Combine with other HK skills: find the location, convert to WGS84, then look for nearby parking or facilities

## HK Districts (18)

Central & Western, Wan Chai, Eastern, Southern, Yau Tsim Mong, Sham Shui Po, Kowloon City, Wong Tai Sin, Kwun Tong, Tsuen Wan, Tuen Mun, Yuen Long, North, Tai Po, Sha Tin, Sai Kung, Kwai Tsing, Islands
