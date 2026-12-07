---
name: hk-parking
description: Query real-time parking vacancy data for Hong Kong car parks from the Transport Department. Use when the user asks about parking availability, car park vacancies, where to find parking spots, or parking information in Hong Kong. Covers several hundred government and commercial car parks across HK.
license: MIT
---

# HK Parking Skill

Query real-time parking vacancy data from the HK government. No API key needed.

## API Endpoint

```
https://api.data.gov.hk/v1/carpark-info-vacancy
```

The API returns **either** information **or** vacancy per call. To show names with free
spaces, make both calls with the same filters and join the results on `park_Id`.
(`data=info,vacancy` is accepted but returns information only.)

### Car Park Info (static data)
```bash
curl -s "https://api.data.gov.hk/v1/carpark-info-vacancy?data=info&vehicleTypes=privateCar"
```
Returns name, address, district, lat/lon and opening status for every car park. Most also have
height limits, a phone number and a website. Only a few dozen carry opening hours, facilities,
payment methods and fees.

### Car Park Vacancy (real-time)
```bash
curl -s "https://api.data.gov.hk/v1/carpark-info-vacancy?data=vacancy&vehicleTypes=privateCar"
```

### Car Parks Near a Point
```bash
# extent = left longitude, bottom latitude, right longitude, top latitude (WGS84)
curl -s "https://api.data.gov.hk/v1/carpark-info-vacancy?data=info&vehicleTypes=privateCar&extent=114.15,22.27,114.17,22.29"
curl -s "https://api.data.gov.hk/v1/carpark-info-vacancy?data=vacancy&vehicleTypes=privateCar&extent=114.15,22.27,114.17,22.29"
```

To build a box around a point in Hong Kong: 0.001° of latitude is about 111 m and 0.001° of
longitude about 103 m, so ±0.005° latitude and ±0.005° longitude reaches roughly 500 m each way. The
box is square, so compute the real distance afterwards and drop car parks beyond your radius:

```python
import math

def metres_between(lat1, lon1, lat2, lon2):
    """Flat-earth distance, accurate enough within Hong Kong."""
    return math.hypot((lat1 - lat2) * 110767, (lon1 - lon2) * 103003)
```

## Query Parameters

| Param | Values | Description |
|-------|--------|-------------|
| `data` | `info` (default) or `vacancy` | What data to return |
| `vehicleTypes` | `privateCar`, `LGV`, `HGV`, `CV`, `coach`, `motorCycle` | Filter by vehicle type |
| `carparkIds` | comma-separated IDs | Only these car parks |
| `extent` | `left,bottom,right,top` | Only car parks inside this bounding box |
| `lang` | `en_US` (default), `zh_TW`, `zh_CN` | Language of names and addresses |

## Response Format

### Info response
```json
{
  "results": [{
    "park_Id": "27",
    "name": "Yau Lai Shopping Centre Carpark",
    "displayAddress": "LG1 & LG2, Yau Lai Shopping Centre, 9 Yau Tong, Yau Tong, Kowloon",
    "district": "Kwun Tong District",
    "latitude": 22.29851205,
    "longitude": 114.23740089,
    "opening_status": "OPEN",
    "nature": "government",
    "carpark_Type": "multi-storey",
    "contactNo": "23530667",
    "openingHours": [{ "weekdays": ["MON", "TUE"], "periodStart": "00:00", "periodEnd": "00:00" }],
    "heightLimits": [{ "height": 2 }],
    "facilities": ["evCharger", "disabilities"],
    "paymentMethods": ["octopus"]
  }]
}
```

- Always present: `park_Id`, `name`, `displayAddress`, `district`, `latitude`, `longitude`, `opening_status`
- Usually present: `heightLimits`, `contactNo`, `website`
- Rare (the example above is one of the few complete records; check before use): `nature`,
  `carpark_Type`, `openingHours`, `facilities`, `paymentMethods`, and fee details under `privateCar` / `LGV` / …
- `opening_status` — `OPEN` or `CLOSED` right now. Many car parks are marked closed overnight.
  Because `openingHours` is usually missing, you normally cannot say when a closed one reopens
- In an info response `privateCar` is an **object** of fees and privileges. Vacancy is not in it

### Vacancy response
```json
{
  "results": [{
    "park_Id": "27",
    "privateCar": [{
      "vacancy_type": "A",
      "vacancy": 3,
      "vacancyDIS": 1,
      "category": "HOURLY",
      "lastupdate": "2026-12-05 22:23:12"
    }],
    "motorCycle": [{ "vacancy_type": "A", "vacancy": 2, "lastupdate": "2026-12-05 22:23:12" }]
  }]
}
```

**Fields**:
- `vacancy_type` — how to read `vacancy`:
  - `A` — `vacancy` is the actual number of free spaces
  - `B` — no actual number: `vacancy` is `1` (spaces available) or `0` (full)
  - `C` — car park closed; `vacancy` is always `0`
- `vacancy` — free spaces. **`0` means full. `-1` means the operator provided no data** — do not show it as a number
- `vacancyEV` — free EV charging spaces (only present for some car parks)
- `vacancyDIS` — free spaces for disabled persons (only present for some car parks)
- `vacancyUNL` — free unloading spaces (only present for some car parks)
- `category` — `HOURLY`, `DAILY` or `MONTHLY`
- `lastupdate` — when the operator last reported (`YYYY-MM-DD HH:MM:SS`, Hong Kong time).
  A few entries have no `lastupdate` at all (seen with `vacancy: -1`), so read it with a default

## Workflow

1. Work out the area: use the hk-geodata skill to turn a place name into latitude/longitude,
   then build an `extent` box around it
2. Fetch `data=info` and `data=vacancy` with the same `vehicleTypes` and `extent`, and join on `park_Id`
3. Drop car parks beyond the radius the user cares about
4. Set aside entries with `vacancy: -1` (no data), `vacancy_type: "C"` or `opening_status: "CLOSED"`.
   A closed car park can still report free spaces, so say it is closed instead of recommending it
5. Sort type `A` car parks by `vacancy` descending; show type `B` as "有車位" / "滿" without a number
6. Present name, address, free spaces and the last update time

## Tips

- Check `lastupdate`: call out data that is more than about an hour old, or that has no `lastupdate`
- `vacancy: 0` means FULL — highlight this to users
- Show EV charger availability when the user asks about EVs
- Use 🅿️ and colour-code type `A` results: green (>10), yellow (1–10), red (0 / full)

Source: Transport Department, via DATA.GOV.HK.
Field definitions follow the [Parking Vacancy Data Specification](https://resource.data.one.gov.hk/opendata/carpark/Parking_Vacancy_Data_Specification.pdf).
