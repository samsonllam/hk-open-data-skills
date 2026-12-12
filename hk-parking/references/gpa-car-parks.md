# Government Car Parks Open for Public Use (Government Property Agency): Details

Written by hand from the files as served on 12 December 2026 (a Saturday evening) and from
archived copies back to January 2024. The provider's data dictionary only repeats the column
names, so the readings below come from the values themselves. Where something is a reading and
not a statement by the provider, it says so.

The list is small: 19 car parks when checked, 18 in January 2024. It is replaced "as and when
there are changes" (a few times a year in the archive). The freshness of a copy is the HTTP
`Last-Modified` header; the file has no date of its own.

## Files

| Language | CSV | JSON |
|----------|-----|------|
| English | `https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_ENG.csv` | `https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_ENG.json` |
| 繁體中文 | `https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_TC.csv` | `https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_TC.json` |
| 简体中文 | `https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_SC.csv` | `https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_SC.json` |

- No parameters: a query string is ignored. The file name is case-sensitive (`_eng` answers HTTP 404)
- **CSV**: UTF-8 with a byte order mark, quoted cells with line breaks inside (some `\r\n`, some
  `\n`). Python's `csv` module reads it correctly with `encoding="utf-8-sig", newline=""`.
  Do not split it on line breaks
- **JSON**: an array of objects with the same keys and values as the CSV, but not valid JSON:
  a byte order mark, then raw line breaks inside the strings. `jq` stops with "control
  characters from U+0000 through U+001F must be escaped" and `json.load` with "Invalid control
  character". Every archived copy since January 2024 has the same fault. If the JSON must be used:

```bash
curl -s "https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_TC.json" | python3 -c "
import json, sys
rows = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'), strict=False)
print(len(rows), list(rows[0]))"
```

## Columns

All values are text. The English column names are shown as served: `District ` and
`Car Park Address ` end with a space and ` Quick Chargers` starts with one, so strip the names
after reading. The Chinese names have no stray spaces.

| English file | 繁體中文 file | Values seen |
|--------------|---------------|-------------|
| `Car Park Name` | `停車場名稱` | `Queensway Government Offices` / `金鐘道政府合署`. A 2024 copy had a line break inside a name and the same name on two rows, so do not treat it as a unique key |
| `District ` | `區域` | Not a clean district list: mixed case (`SAI KUNG` and `Sai Kung`), `SHATIN` as one word, and places that are not districts (`TO KWA WAN`, `YAU MA TEI`). Do not filter on it; use the address or the CSDI layer |
| `Car Park Address ` | `停車場地址` | Street address, e.g. `66 Queensway, Hong Kong` / `金鐘道66號` |
| `Vehicle Type` | `車輛類型` | Free text: `Cars`, `Cars, Motor Cycles`, `Cars/ Light goods vehicles`, `Cars, Light Goods Vehicles, Out-of-service Taxis` |
| `Car Park Size(include disable parking spaces)` | `停車場規模(含殘疾人士停車位)` | One line per vehicle class: `159 (P)` then `23 (M)`; one row is a bare `22`. See the letters below |
| `Height Restriction(m)` | `高度限制(米)` | `2`, `1.7`, `1.60 - 2.27`, `2.4 to 3.5`, `Ground Floor: 3.6` then `Upper Floor: 2.4`, `Not applicable (Outdoor)` |
| `Opening Hours` | `開放時間` | A paragraph. See the patterns below |
| `Standard Chargers` | `標準充電器` | EV charger count as text. `0` on every row when checked |
| `Standard cum Medium-speed Chargers` | `標準兼中速充電器` | `0`, and `6` on one row |
| `Medium-speed Chargers` | `中速充電器` | `0` to `326` |
| ` Quick Chargers` | `快速充電器` | `0` on every row when checked |
| `No. of Disable Parking Spaces` | `殘疾人士停車位數量` | `0` to `9`. Already counted in the car park size |
| `Park Fee Information` | `停車收費資料` | A numbered list as one paragraph, see below |
| `Car Park Enquiry Hotline(if available)` | `停車場查詢熱線(如適用)` | `2746 0393` |
| `Car Park Web Site(if available)` | `停車場網站(如適用)` | A URL, or `Not Available` (also misspelled `Not Availbale`) / `無法提供` |

In the 简体 file the fee column is `停车收费数据`; the other names are the 繁體 names in simplified characters.

The data dictionary calls the size column `Car Park Size(no. of hourly parking spaces)`; the
files say `(include disable parking spaces)`. The dictionary does not say what the charger speed
classes mean in kilowatts.

**Letters in the size column.** The dictionary does not explain them. The CSDI layer below spells
the same counts out in words, which gives: `(P)` cars, `(M)` motor cycles, `(L)` light goods
vehicles, `(V)` van-type light goods vehicles, `(LB)` light buses, `(Bus)` buses and coaches,
`(M/H)` medium and heavy goods vehicles.

**Opening hours patterns** when checked:

- More than half: `Mondays to Fridays (except public holidays) Night-time (19:00 – 07:00 on the
  following day)`, then `Saturdays, Sundays and public holidays 24 Hours (07:00 – 07:00 on the
  following day)`. On a working day these are closed to the public from 07:00 to 19:00. One opens on
  Saturdays from 14:00 only
- About a third: `24 Hours`. One adds `(No vehicle entry to the car park is allowed before 6 a.m.
  or after 10 p.m.)`
- One says a portion of the car park is open 24 hours and the rest only outside office hours
- Use `hk-holidays` to tell whether today is a public holiday

**Fee text** looks like this, with blank lines between items:

```
Private Car
(i) Mondays to Thursdays (except public holidays): $30 per hour
(ii) Fridays, Saturdays, Sundays and public holidays: $34 per hour
(iii) Day Parking (From time of entry until 07:00 on the following day): $140
(iv) Monthly Parking: $1,500
Motor Cycle
(v) Mondays to Thursdays (except public holidays): $8 per hour
```

Amounts carry a `$` sign and no currency name. Some rows add `Pre-booking only`, dated special
rates, or `Electric-vehicle Charging Fee` followed by `$2.5kwh`. A few cells begin or end with a
stray `"`. Quote the paragraph; do not try to compute a total from it.

## The language files disagree

The three files are edited separately. The rows are in a different order in each file and there
is no ID, so row 3 of one file is not row 3 of another. Compared car park by car park on
12 December 2026:

- North Point Government Offices: monthly parking `$1,100` in the English file, `$1,000` in the 繁體 file
- New Territories (Shatin) Forensic Medicine Centre: `1` disabled parking space in English, `0` in 繁體
- Trade and Industry Tower: the 繁體 fee text gave the monthly rate as `$ 2,300` with a space
- One row of the 繁體 file had its fee text in simplified characters

So name the file a figure came from, and send the user to the enquiry hotline for anything that matters.

## CSDI layer: coordinates and three languages in one record

The same car parks are a point layer on the CSDI portal, in standard JSON:

```bash
# All car parks (about 60 KB)
curl -s "https://portal.csdi.gov.hk/server/rest/services/common/gpa_rcd_1633339555031_86884/FeatureServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=json"

# Within 1500 m of a point (geometry = longitude,latitude). Always pass outSR=4326
curl -s "https://portal.csdi.gov.hk/server/rest/services/common/gpa_rcd_1633339555031_86884/FeatureServer/0/query?where=1%3D1&geometry=114.1694,22.3193&geometryType=esriGeometryPoint&inSR=4326&distance=1500&units=esriSRUnit_Meter&outFields=en_property_name,tc_property_name,tc_opening_hours&outSR=4326&f=json"
```

`features[]`, each with `geometry` (`x` longitude, `y` latitude) and `attributes`:

| Field (`en_`, `tc_` and `sc_` versions of each) | Content |
|--------------------------------------------------|---------|
| `en_property_name` | The floors, then the name used in the files: `Ground Floor of West Kowloon Government Offices` / `西九龍政府合署地下`. The English name **ends with** the file's `Car Park Name`; the Chinese name **starts with** `停車場名稱` |
| `en_property_address` | A longer legal description of the premises |
| `en_district` | A clean district name: `Yau Tsim Mong` / `油尖旺區`, `Sha Tin` / `沙田區` |
| `en_opening_hours` | The same paragraph as `Opening Hours` |
| `en_number_of_car_parking_spaces_by_type` | The counts in words, one per line: `Cars parking spaces (include disable parking spaces): 159`, `Motor Cycles parking spaces: 23`, `Disable parking spaces: 3`, `Standard Chargers: 0`, `Standard cum Medium-speed Chargers: 0`, `Medium-speed Chargers: 43`, `Quick Chargers: 0` |
| `en_parking_fee_information` | The same paragraph as `Park Fee Information` |

Not in the layer: vehicle types as a column, height restriction, hotline, web site. The layer is a
separate copy and can differ from the files: when compared, the monthly fee at North Point
Government Offices was `$1,000` in the layer and `$1,100` in the English file, and Shatin
Government Offices had 109 car spaces in the layer and 112 in the files. Two records had a stray
`"` at the start and end of a text field.

Use the layer to find the car parks near a point and to pair the English and Chinese names, and
the CSV for the columns the layer lacks.

## Joining to the vacancy API

No ID is shared with `carpark-info-vacancy`, so join on the name. The names differ in small ways
(`Sai Kung Government Offices` here, `Sai Kung Government Offices Carpark` there;
`North District Government Offices` here, `Car Park of North District Government Offices` there;
an operator name in brackets after North Point Government Offices). The `key()` function below
removes those differences. On 12 December 2026 it matched 18 of the 19 car parks, each to exactly
one car park in the API.

```bash
curl -s "https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_ENG.csv" -o /tmp/gpa_carparks.csv
curl -s "https://api.data.gov.hk/v1/carpark-info-vacancy?data=info" -o /tmp/cp_info.json
curl -s "https://api.data.gov.hk/v1/carpark-info-vacancy?data=vacancy" -o /tmp/cp_vacancy.json
python3 - <<'EOF'
import csv, json, re

def key(name):
    s = re.sub(r"\s*\([^)]*\)\s*$", "", name.lower())           # trailing "(operator name)"
    s = re.sub(r"\b(public )?car ?park( of)?\b", "", s)
    return re.sub(r"[^a-z0-9]", "", s)

info = {}
for p in json.load(open("/tmp/cp_info.json"))["results"]:
    info.setdefault(key(p["name"]), []).append(p)
vacancy = {p["park_Id"]: p for p in json.load(open("/tmp/cp_vacancy.json"))["results"]}
for row in csv.DictReader(open("/tmp/gpa_carparks.csv", encoding="utf-8-sig", newline="")):
    r = {k.strip(): v.strip() for k, v in row.items()}
    match = info.get(key(r["Car Park Name"]), [])
    if len(match) != 1:
        print(r["Car Park Name"], "| no single match in the vacancy API")
        continue
    p = match[0]
    cars = (vacancy.get(p["park_Id"], {}).get("privateCar") or [{}])[0]
    print(r["Car Park Name"], "|", p["park_Id"], "|", p["opening_status"], "| free", cars.get("vacancy"),
          "at", cars.get("lastupdate"), "|", r["Opening Hours"].splitlines()[0])
EOF
```

For the 繁體 file and `lang=zh_TW`, the same idea with Chinese words matched the same 18:

```python
def key_tc(name):
    s = re.sub(r"\s*[(（][^)）]*[)）]\s*$", "", name)             # trailing "(營辦商)"
    return re.sub(r"\s|公眾停車場|停車場", "", s)
```

- **The one that does not match by name** is Heung Yuen Wai Boundary Control Point
  (香園圍邊境管制站). The vacancy API has it as two car parks,
  `Heung Yuen Wai BCP Public Car Park-Private Car & Motorcycle` and
  `Heung Yuen Wai BCP Public Car Park-Light Goods Vehicle`. Find them by position instead: take
  the coordinates from the CSDI layer and call the vacancy API with an `extent` box around them
- **By position.** The nearest car park in the vacancy API to each CSDI point was the right one
  for all 19, between 4 m and 88 m away. Another car park can be almost as close (85 m in one
  case), so take the nearest and check the name
- **`opening_status` is not a guide for these car parks.** At about 21:50 on a Saturday, when this
  list says all of them are open to the public, the vacancy API marked 11 of the 18 matched car
  parks `CLOSED`, including all six listed here as `24 Hours`, and still reported free spaces
  for them. Show the opening hours from this list and the free spaces from the API, and say
  that the API marks it closed if it does
- `vacancy: -1` (no data) appears for some of them, as for any car park
- None of the matched car parks had `openingHours`, `facilities`, `paymentMethods` or fee details
  in the vacancy API's `data=info` response. That is what this list adds

The vacancy API can report more free spaces than this list has spaces: on a Sunday night it gave 119
for Shatin Government Offices, listed here with `112 (P)`. Give both figures as they are.

## Not seen

Everything above was fetched on a Saturday evening. What the vacancy API reports for the
night-and-weekend car parks during office hours on a working day, when this list says they are
closed to the public, was not observed.

## Terms

The data set is listed on DATA.GOV.HK and falls under its terms of use. The Agency's own web site
carries a stricter copyright notice (reproduction only with its prior written authorisation):
`https://www.gpa.gov.hk/en/important-notices.html`. The CSDI Portal asks users to name the
Government and the CSDI Portal as the source ([terms](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)).
