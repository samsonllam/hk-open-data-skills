# Speed Enforcement Camera Housings: Coordinates

Reference for the speed camera section of [SKILL.md](../SKILL.md#speed-enforcement-camera-housings-偵察車速攝影機箱).
Checked on 12 Dec 2026, when the CSV and the layer held the same 164 sites with the same text.
The CSV was last changed on 30 Jun 2026; the catalogue says it is updated "as and when there is
major update".

## The CSV

`https://www.td.gov.hk/datagovhk_td/locations-of-sec/resources/locations_of_sec.csv`

- UTF-8 with a byte order mark, comma-separated. No value held a comma or a quote, but read it
  with a CSV parser and `utf-8-sig` all the same
- `No.` runs from 1 without gaps. `Remarks` was empty in every row
- English is upper case, with some short forms: `L/P` before a lamp post number (the Chinese
  column has 燈柱), `RD`, `(SB)`, `(WB)`
- The direction is mostly `(NORTHBOUND)` and the like; also `(TO ABERDEEN)`,
  `(DOWN HILL DIRECTION)`, `(TOWARDS CENTRAL)`, and one row has none
- The Chinese columns mix full-width `（南行）` and half-width `(南行)` brackets, and a few values
  end with a run of spaces. Strip them
- The same files exist as `.xlsx` and `.kmz` (the KMZ holds the points)

## Coordinates: the CSDI Portal layer

The department's layer `td_rcd_1671693428549_89372` has one point per site. Its only fields are
`Name` (`kml_1`, `kml_2` ...) and `PopupInfo`, an HTML table that holds the attributes:

| In `PopupInfo` | Meaning (from the KML data specification) |
|----------------|-------------------------------------------|
| `SEC_ID` | ID of the speed enforcement camera. Equal to `No.` in the CSV |
| `SITE_DESC_ENG`, `SITE_DESC_CHI`, `SITE_DESC_SCHI` | Site description in English, Traditional and Simplified Chinese |
| `REMARKS` | Remarks. Empty in every row |
| `CRE_DATE`, `LAST_UPD_DATE` | Create date and last update date, `YYYYMMDD` |
| `X_COOR`, `Y_COOR` | X and Y coordinate of the housing, whole numbers such as `833680`, `812147` |

Housings within `distance` metres of a point (`geometry` is longitude,latitude):

```bash
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/td_rcd_1671693428549_89372/FeatureServer/0/query?f=geojson" \
  --data-urlencode "geometry=114.1694,22.3193" -d geometryType=esriGeometryPoint -d inSR=4326 \
  -d distance=1500 -d units=esriSRUnit_Meter -d "outFields=PopupInfo" | python3 -c "
import html, json, re, sys
for f in json.load(sys.stdin)['features']:
    site = dict(re.findall(r'<th>(\w+)</th>\s*<td>(.*?)</td>', f['properties']['PopupInfo'], flags=re.S))
    lon, lat = f['geometry']['coordinates']
    print(site['SEC_ID'], '|', html.unescape(site['SITE_DESC_CHI']).strip(), '|', html.unescape(site['SITE_DESC_ENG']).strip(), '|', round(lat, 5), round(lon, 5))
"
```

All housings on a road, with coordinates (the text is matched inside `PopupInfo`):

```bash
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/td_rcd_1671693428549_89372/FeatureServer/0/query?f=geojson" \
  --data-urlencode "where=PopupInfo LIKE '%TOLO HIGHWAY%'" -d "outFields=PopupInfo"
```

- `f=geojson` gives `geometry.coordinates` as `[longitude, latitude]` in WGS84
- Results are not sorted by distance. No housing in range is an empty `features` list
- An error comes back with HTTP 200 as `{"error":{"code":400,...}}`: check for an `error` key
- The other query parameters work as described in the hk-nearby skill, which uses the same portal
- The portal's [terms](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC) ask users to name the
  Government and the CSDI Portal as the source

Source: Transport Department,
[Locations of Speed Enforcement Camera housing](https://data.gov.hk/en-data/dataset/hk-td-tis_26-locations-of-sec);
[data specification (zip of two PDFs)](https://www.td.gov.hk/datagovhk_td/locations-of-sec/resources/locations_of_sec_dataspec.zip).
