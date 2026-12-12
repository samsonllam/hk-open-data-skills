---
name: hk-parking
description: Find parking and electric vehicle charging in Hong Kong from official open data - real-time vacancy at several hundred government and commercial car parks and the live vacant or occupied status of on-street metered parking spaces (Transport Department), opening hours and fees of the government office car parks opened to the public (Government Property Agency), plus public EV chargers with location, charger speed, socket standard and, for the sites that report it, how many chargers are free now (Environmental Protection Department). Use when the user asks about parking availability, car park vacancies, where to park (泊車 / 停車場 / 車位), a free parking meter space near a place or on a named street, meter operating hours, price or longest stay (咪錶位 / 路邊咪錶 / 街邊泊車), when a government office car park is open to the public and what it charges (政府合署停車場 / 政府產業署停車場), or where to charge an electric car, whether a charger is free, or where the quick or fast chargers are (電動車充電 / 充電站 / 充電位 / 快充).
license: MIT
---

# HK Parking Skill

Query real-time parking data from the HK government. No API key needed.

Four data sets, each in its own part of this file:

- **Car parks** (the sections directly below): vacancy at government and commercial car parks
- **Government Office Car Parks** 政府合署停車場: opening hours, fees and chargers at about twenty of them
- **On-street Metered Parking** 咪錶位: every metered space, with live vacant or occupied status
- **Public EV Chargers** 電動車充電: where chargers are, what type, and how many are free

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

## Government Office Car Parks 政府合署停車場

The Government Property Agency (政府產業署) lists the government office car parks it opens to the public.
**It is a small list, about twenty car parks**, and more than half take the public only at night, at weekends
and on public holidays. It adds what the vacancy API lacks for them: opening hours, fees, height limit and EV
charger counts. No vacancy, no coordinates, no `park_Id`.

```bash
# Reads the English file and takes an English name (金鐘道政府合署 is "Queensway Government Offices"). _TC and _SC files: see the reference
curl -s "https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_ENG.csv" -o /tmp/gpa_carparks.csv
python3 - <<'EOF'
import csv, re
NAME = "Sai Kung Government Offices Carpark"    # an English name from the vacancy API, or part of one
def key(name):                                                 # one key for "… Offices" and "… Offices Carpark"
    s = re.sub(r"\s*\([^)]*\)\s*$", "", name.lower())           # trailing "(operator name)"
    s = re.sub(r"\b(public )?car ?park( of)?\b", "", s)
    return re.sub(r"[^a-z0-9]", "", s)
rows = [{k.strip(): v.strip() for k, v in row.items()}             # some column names carry stray spaces
        for row in csv.DictReader(open("/tmp/gpa_carparks.csv", encoding="utf-8-sig", newline=""))]
found = [r for r in rows if key(NAME) and key(NAME) in key(r["Car Park Name"])]
for r in found:
    print("\n".join(f"{k}: {r[k]}" for k in ("Car Park Name", "Car Park Address", "Opening Hours", "Park Fee Information", "Height Restriction(m)")))
    print("Chargers:", ", ".join(f"{r[k]} {k}" for k in r if k.endswith("Chargers")))
if not found: print("no match. The list has:", "; ".join(r["Car Park Name"] for r in rows))
EOF
```

- **Use the CSV, not the `.json` file** beside it (same rows). The JSON starts with a byte order mark and has raw line
  breaks inside its strings: `jq` and `json.load` reject it; Python needs `utf-8-sig` and `json.loads(text, strict=False)`
- **Every value is text**, and most are free text with line breaks: `Opening Hours` and `Park Fee Information`
  are paragraphs, and even the height limit can be `1.60 - 2.27`. Quote them, do not compute with them
- **Joining to the vacancy API**: there is no shared ID, so compare `key()` of both names. All but one car
  park matched when checked (Heung Yuen Wai Boundary Control Point is named differently there)
- **`opening_status` disagrees with this list.** On a Saturday evening the vacancy API marked more than half of these car
  parks `CLOSED`, some listed here as `24 Hours`, while reporting free spaces. Give the opening hours from this list and say what the API reports
- The three language files are edited separately: the row order differs and so do a few figures
- Present the name, the opening hours that apply today and the fee lines for the user's vehicle, and say that the list covers only these car parks

Columns, Chinese column names, the join script, the known discrepancies and a CSDI layer that adds coordinates are in
[references/gpa-car-parks.md](references/gpa-car-parks.md). Source: Government Property Agency, [data dictionary](https://www.gpa.gov.hk/doc/psi/dd/DataDictionary-t-cp_ENG.pdf)
(it only repeats the column names), [dataset page](https://data.gov.hk/en-data/dataset/hk-gpa-msd-gpa-psi-t-cp).

## On-street Metered Parking 咪錶位

Two CSV files from the Transport Department, joined on `ParkingSpaceId`. Neither has a filter
parameter, so download to a file and filter with a script. Never read them whole.

```bash
# Occupancy: one row per space, about 0.7 MB, regenerated about every minute
curl -s "https://resource.data.one.gov.hk/td/psiparkingspaces/occupancystatus/occupancystatus.csv" -o /tmp/meter_occ.csv
# Space information: where each space is and its rules, about 4.8 MB, regenerated daily
curl -s "https://resource.data.one.gov.hk/td/psiparkingspaces/spaceinfo/parkingspaces.csv" -o /tmp/meter_spaces.csv
```

### Occupancy file

```
ParkingSpaceId,ParkingMeterStatus,OccupancyStatus,OccupancyDateChanged
10006A,N,V,12/09/2026 04:57:39 PM
```

| Field | Values |
|-------|--------|
| `ParkingSpaceId` | The meter pole number followed by `A` or `B`, e.g. `22730A` |
| `ParkingMeterStatus` | `N` Normal, `NU` Not for Use |
| `OccupancyStatus` | `V` Vacant, `O` Occupied |
| `OccupancyDateChanged` | When the occupancy status last changed: `MM/DD/YYYY hh:mm:ss AM` or `PM` (US order, 12-hour clock) |

- **Time zone**: the specification names none. The values are Hong Kong time (the newest value
  in a file matches the Hong Kong clock at the time of download)
- `OccupancyDateChanged` is the last flip between vacant and occupied, not a "last reported"
  time. Most rows changed today; a few have not changed for weeks or months, and the data
  cannot tell a long stay from a sensor that stopped reporting. Say so for old rows
- The freshness of the file itself is the HTTP `Last-Modified` header (GMT)
- A space marked `NU` still carries `V` or `O`. Do not offer it as free

### Space information file

Line 1 is the file date (`YYYY-MM-DD`), line 2 holds only commas, and **the header is on
line 3**. UTF-8 with a byte order mark.

| Field | Meaning |
|-------|---------|
| `PoleId` | Number of the meter pole |
| `ParkingSpaceId` | Join key to the occupancy file |
| `Region`, `District`, `SubDistrict` | Area names in English, in capitals in the live file (`KOWLOON`, `YAU TSIM MONG`, `MONG KOK EAST`). Each has a `_tc` (繁體) and `_sc` (简体) column |
| `Street`, `SectionOfStreet` | Street the space is on and the section of it (usually a cross street or landmark), e.g. `SAI YEE STREET` / `NELSON STREET`. `Street_tc` / `SectionOfStreet_tc` give `洗衣街` / `奶路臣街` |
| `Latitude`, `Longitude` | WGS84 position of the space |
| `VehicleType` | `A` any vehicle other than medium and heavy goods vehicles, buses, motor cycles and pedal cycles; `C` coaches; `G` goods vehicles |
| `LPP` | Longest parking period that can be bought at one time, in minutes: `30`, `60`, `120` (`240` also appears in the live file) |
| `OperatingPeriod` | Code for the hours the meter operates. See the table below |
| `TimeUnit` | Minutes of parking bought per payment unit: `15` or `30` |
| `PaymentUnit` | Price of one time unit, e.g. `4.00` or `2.00`. The specification gives the number without a currency; read it as Hong Kong dollars. Price per hour = `PaymentUnit * 60 / TimeUnit` |

Operating period codes (a code with a leading digit means the same hours as the letter alone):

| Code | Meter operates |
|------|----------------|
| `A`, `3A` | 08:00 to midnight, Monday to Saturday (not Sundays and public holidays) |
| `B`, `3B` | 08:00 to 20:00, Monday to Saturday (not Sundays and public holidays) |
| `D`, `3D` | 08:00 to midnight, Monday to Saturday; 10:00 to 22:00 on Sundays and public holidays |
| `E`, `3E` | 07:00 to 20:00 daily |
| `F`, `3F` | 08:00 to 21:00 daily |
| `G`, `3G` | 07:00 to 19:00 daily |
| `H`, `3H` | 08:00 to 20:00 daily |
| `J`, `4J`, `7J` | 08:00 to midnight daily |
| `N`, `4N` | 19:00 to midnight daily |
| `P`, `4P` | 08:00 to 20:00, Monday to Saturday (no parking on Sundays) |
| `Q`, `4Q` | 08:00 to 20:00, Monday to Saturday; 10:00 to 22:00 on Sundays and public holidays |
| `S`, `4S` | No parking 08:00 to 17:00 Monday to Friday. Meter operates 17:00 to midnight Monday to Friday, 08:00 to midnight on Saturdays, 10:00 to 22:00 on Sundays and public holidays |
| `T`, `5T` | 17:30 to midnight Monday to Friday; 08:00 to midnight on Saturdays; 10:00 to 22:00 on Sundays and public holidays |

Use `hk-holidays` to tell whether today is a public holiday.

### Edge cases

- **Internal test meters.** Rows with `PoleId` above 90000 (`District` is `INTERNAL TEST`) are
  not real spaces: some carry coordinates outside Hong Kong and codes that are not in the
  specification (`OperatingPeriod` `Z`, `TimeUnit` `5`). Skip them
- **Meters not yet in service.** The space file also lists meters to be commissioned. They have
  no row in the occupancy file, and the ones seen had empty Chinese names. Show them as "no
  status", not as free
- One row has `VehicleType` in lower case (`a`): upper-case it before comparing. There are no
  motor cycle or disabled-driver spaces in this data set, only `A`, `C` and `G`
- Vacant means the sensor sees no vehicle. The data does not say whether parking outside the
  operating period is free or allowed: give the operating hours and do not add either claim

### Free spaces near a point, or on a street

Set `LAT`, `LON` and `RADIUS`, or set `STREET` to an English or Chinese street name exactly as
in the file (`SAI YEE STREET` or `洗衣街`). Use `hk-geodata` to turn a place name into
coordinates.

```bash
python3 - <<'EOF'
import csv, math
LAT, LON, RADIUS = 22.3193, 114.1694, 300      # centre point and radius in metres
STREET = ""                                     # e.g. "洗衣街": when set, the radius is ignored

occ = {r["ParkingSpaceId"]: r for r in csv.DictReader(open("/tmp/meter_occ.csv", encoding="utf-8-sig", newline=""))}
lines = open("/tmp/meter_spaces.csv", encoding="utf-8-sig", newline="").read().splitlines()[2:]  # header is line 3
groups = {}
for s in csv.DictReader(lines):
    if int(s["PoleId"]) >= 90000:               # internal test meters
        continue
    dist = 0
    if STREET:
        if STREET.upper() not in (s["Street"], s["Street_tc"]):
            continue
    else:
        dist = math.hypot((float(s["Latitude"]) - LAT) * 110767, (float(s["Longitude"]) - LON) * 103003)
        if dist > RADIUS:
            continue
    key = (s["Street_tc"], s["SectionOfStreet_tc"], s["VehicleType"].upper(), s["LPP"], s["OperatingPeriod"], s["TimeUnit"], s["PaymentUnit"])
    g = groups.setdefault(key, {"total": 0, "free": 0, "no_status": 0, "dist": dist})
    g["total"] += 1
    g["dist"] = min(g["dist"], dist)
    o = occ.get(s["ParkingSpaceId"])
    if o is None or o["ParkingMeterStatus"] != "N":
        g["no_status"] += 1
    elif o["OccupancyStatus"] == "V":
        g["free"] += 1
for key, g in sorted(groups.items(), key=lambda kv: kv[1]["dist"]):
    print(f"{round(g['dist'])} m", *key, f"free {g['free']}/{g['total']}", f"no status {g['no_status']}")
EOF
```

Each output line is one stretch of street: distance, street, section, vehicle type, longest
stay in minutes, operating period code, time unit, price per unit, and free spaces out of the
total, e.g. `274 m 洗衣街 奶路臣街 C 30 3D 15 2.00 free 3/4 no status 0`.

**Lighter way to find the spaces.** The same space list is served by the government's CSDI
portal with a radius filter, so a nearby search needs a few kilobytes plus the occupancy file:

```bash
# Spaces within 300 m of a point (geometry = longitude,latitude). Always pass outSR=4326
curl -s "https://portal.csdi.gov.hk/server/rest/services/common/td_rcd_1638930345315_81787/FeatureServer/0/query?where=1%3D1&geometry=114.1694,22.3193&geometryType=esriGeometryPoint&inSR=4326&distance=300&units=esriSRUnit_Meter&outFields=ParkingSpaceId,Street_tc,SectionOfStreet_tc,VehicleType,LPP,OperatingPeriod,TimeUnit,PaymentUnit&outSR=4326&f=json"
```

It returns `features[]`, each with `attributes` (the same field names as the CSV; `LPP`,
`TimeUnit` and `PaymentUnit` are numbers here) and `geometry` (`x` longitude, `y` latitude).
Look each `ParkingSpaceId` up in the occupancy file. For a street, send
`where=Street_tc='洗衣街'` with `curl -G --data-urlencode`. Two traps: **without `outSR=4326`
the radius is not applied correctly** (a 300 m query with `returnGeometry=false` and no `outSR`
returned spaces more than 500 m away), and this copy is not identical to the CSV: when
compared it had neither the test meters nor the meters not yet in service.

### Presenting metered parking

- Group by street and section; give free spaces out of the total, not a list of space IDs
- Say what the meter allows: vehicle type, longest stay, operating hours today, price per hour
- A vacant space can be taken within seconds: give the file time and call it a snapshot
- Use 咪錶位 in Chinese output

Source: Transport Department.
[Data specification](https://www.td.gov.hk/datagovhk_td/metered-parking-spaces-data/resources/en/dataspec/metered_parking_spaces_data_dataspec.pdf),
[dataset page](https://data.gov.hk/en-data/dataset/hk-td-msd_1-metered-parking-spaces-data),
[CSDI layer specification](https://static.csdi.gov.hk/csdi-webpage/view/946d6d8b3baa52d3bce6b0279c1e1b24/sds_view).

## Public EV Chargers 電動車充電

Two sources from the Environmental Protection Department (環境保護署):

| Source | Answers | Size |
|--------|---------|------|
| CSDI layer "Electric Vehicle Chargers for Public Access" | Where the chargers are and how many of each type. CSDI lists it as updated weekly | a few KB with a filter |
| Availability file on `ev-charger.epd.gov.hk` | The same sites plus opening hours, operator and, for part of them, chargers free now | about 4 MB, no filter |

Use the layer for "where can I charge near X", and the availability file only when the user
asks whether a charger is free or when it is open.

### Charger sites (CSDI layer)

```bash
# Sites within 500 m of a point (geometry = longitude,latitude)
curl -s "https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1631080339740_69941/FeatureServer/0/query?where=1%3D1&geometry=114.1694,22.3193&geometryType=esriGeometryPoint&inSR=4326&distance=500&units=esriSRUnit_Meter&outFields=*&outSR=4326&f=json"

# By name or district (the where clause is SQL; let curl encode it)
curl -s -G "https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1631080339740_69941/FeatureServer/0/query" \
  --data-urlencode "where=LOCATION_TC LIKE '%{NAME}%'" --data-urlencode "outFields=*" --data-urlencode "outSR=4326" --data-urlencode "f=json"
```

| Parameter | Use |
|-----------|-----|
| `where` | SQL filter, required. `1=1` for no filter; `LOCATION_EN LIKE '%{NAME}%'`; `NAME_OF_DISTRICT_COUNCIL_DISTRICT_EN='Yau Tsim Mong'` |
| `geometry`, `geometryType=esriGeometryPoint`, `inSR=4326`, `distance`, `units=esriSRUnit_Meter` | Radius search around `longitude,latitude` |
| `outFields` | `*` or a comma-separated list |
| `outSR=4326` | Return WGS84 coordinates. Always send it (see the radius trap under metered parking) |
| `returnCountOnly=true` | Only `{"count": N}` |
| `f` | `json`, or `geojson` for a FeatureCollection with `[longitude, latitude]` coordinates |

One call returns at most 3000 records, which is more than the whole layer.

```json
{
  "features": [{
    "attributes": {
      "NAME_OF_DISTRICT_COUNCIL_DISTRICT_TC": "油尖旺區",
      "LOCATION_EN": "Hoi Fu Car Park", "LOCATION_TC": "海富停車場",
      "ADDRESS_TC": "九龍旺角海庭路2號海富商場",
      "STANDARD_BS1363_no": "0", "MEDIUM_IEC62196_no": "12", "QUICK_CCS_DC_COMBO_no": "2",
      "REMARK_FOR__OTHERS_": "-",
      "DATA_PATH": "-"
    },
    "geometry": { "x": 114.165453, "y": 22.31575 }
  }]
}
```

- `LOCATION_*`, `ADDRESS_*`, `NAME_OF_DISTRICT_COUNCIL_DISTRICT_*` — site name, address and
  district in `_EN`, `_TC` and `_SC`. District names read `Yau Tsim Mong` / `油尖旺區`
- **Charger counts** — one column per speed class and socket standard, each **a number as a
  string** (`"12"`, `"0"`). Compare with `<>'0'` in `where`, and convert before adding up:

  | Speed class | 中文 | Columns |
  |-------------|------|---------|
  | Standard | 標準 | `STANDARD_BS1363_no` |
  | Medium | 中速 | `MEDIUM_IEC62196_no`, `MEDIUM_SAEJ1772_no`, `MEDIUM_GB_T20234_2_AC__no`, `MEDIUM_CCS_DC_COMBO_no`, `MEDIUM_OTHERS_no` |
  | Quick | 快速 | `QUICK_CHAdeMO_no`, `QUICK_CCS_DC_COMBO_no`, `QUICK_IEC62196_no`, `QUICK_GB_T20234_3_DC__no`, `QUICK_OTHERS_no` |
  | Fast | 高速 | `FAST_CHAdeMO_no`, `FAST_CCS_DC_COMBO_no`, `FAST_GB_T20234_3_DC__no`, `FAST_OTHERS_no` |

  The layer does not define the classes in kilowatts. The availability file labels them
  `Standard Charger (<7kW )`, `Medium Charger (<20kW )`, `Quick Charger (<100kW)` and
  `Fast Charger (>=100kW)`
- `REMARK_FOR__OTHERS_` — remark for the "others" columns; `-` when there is none
- `DATA_PATH` — `-`, or the address of the availability file below. It is set for the sites
  that report real-time availability there (a few sites disagree between the two sources)
- `geometry` — `x` longitude, `y` latitude
- Not in the layer: opening hours, operator, fees, availability

### Chargers free now (availability file)

```bash
# The file is rewritten in place every minute or two, so a download can be cut short: check that it parses, else retry
EV_HOST="https://ev-charger.epd.gov.hk"
for i in 1 2 3 4; do
  curl -s "$EV_HOST/resource/ev_charger_avail/evca_ver_1_0.json" -o /tmp/ev_avail.json
  python3 -c "import json; json.load(open('/tmp/ev_avail.json', encoding='utf-8-sig'))" 2>/dev/null && break
  sleep 5
done
```

**About 4 MB, every site in one file, no filter parameter.** Save it and filter with a
script. **About one download in four was incomplete** when tested (a short body, or the tail
of a newer copy), which shows up as a JSON parse error: retry as above and never use a copy
that does not parse.

This file is not a listed resource of the data set and **has no published data dictionary**:
the layer's `DATA_PATH` field points to it. Use only the fields below; the full list, the
example and what is known about fees are in
[references/ev-availability.md](references/ev-availability.md).

- `carParkEName` / `carParkCName`, `carParkEAddress` / `carParkCAddress`, `location.lat` /
  `location.lng` — the site
- `isEnable` — `true` when the site reports real-time availability. **Most sites are `false`**
  (about 6 in 10 when checked), and then `availableCharger` is `null`: say "no real-time
  information", never "full"
- `availableCharger` and `numOfCharger` — chargers free now (when `isEnable` is `true`) and
  chargers at the site
- `chargerTotalByCombinations[]` — the chargers in groups, each with `typeEName` / `typeCName`
  (the four labels above), `numOfCharger` and `availableCharger`. One type can appear in
  several groups: add them up
- `openingHoursEn` / `openingHoursCh` — opening hours as text, `24-hour` / `全日` for most
- Top-level `lastUpdateDate` — when the file was generated, ISO 8601 with `+0800`
- **`0` outside opening hours is not "all in use".** Government office car parks that open to
  the public only from 19:00 on weekdays all read `availableCharger: 0` at 17:00. Compare the
  time with the opening hours and say the site is closed to the public instead
- **Fees are not documented.** Some groups carry fee fields without a currency or a unit name.
  Do not state a price per kWh as fact: read the reference file first

```bash
python3 - <<'EOF'
import json, math
LAT, LON, RADIUS = 22.3193, 114.1694, 1000      # centre point and radius in metres
d = json.load(open("/tmp/ev_avail.json", encoding="utf-8-sig"))
print("file generated", d["lastUpdateDate"])
found = []
for s in d["data"]:
    dist = math.hypot((s["location"]["lat"] - LAT) * 110767, (s["location"]["lng"] - LON) * 103003)
    if dist <= RADIUS:
        found.append((dist, s))
for dist, s in sorted(found, key=lambda x: x[0]):
    live = s["isEnable"] and s["availableCharger"] is not None
    free = f"{s['availableCharger']}/{s['numOfCharger']} free" if live else f"{s['numOfCharger']} chargers, no real-time information"
    types = {}
    for c in s["chargerTotalByCombinations"]:
        types[c["typeCName"]] = types.get(c["typeCName"], 0) + c["numOfCharger"]
    print(f"{round(dist)} m | {s['carParkCName']} | {s['carParkCAddress']} | {free} | {types} | {s['openingHoursCh']!r}")
EOF
```

### Presenting EV chargers

- Name, address, distance, charger types with counts, and opening hours
- Availability only where `isEnable` is `true`; for the rest say there is no real-time information
- Give the file time. A charger can be taken before the user arrives
- Parking fees and access rules at a site are not in this data
- The car park vacancy API above has its own `vacancyEV` for some car parks. It comes from a
  different source than the charger counts here: do not mix the two numbers
- Use ⚡ for chargers

Source: Environmental Protection Department.
[Layer specification](https://static.csdi.gov.hk/csdi-webpage/view/62b584a73c535b98bb484441ce1a0a48/sds_view),
[dataset page](https://data.gov.hk/en-data/dataset/hk-epd-evcpateam-evc-1).
The CSDI Portal asks users to name the Government and the CSDI Portal as the source of its data
([terms](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)).
