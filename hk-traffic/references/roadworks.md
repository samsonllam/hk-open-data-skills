# Roadworks Location Data: Fields and Values

Reference for the roadworks list in [SKILL.md](../SKILL.md#roadworks-道路工程). Field meanings are
from the Transport Department's
[Roadworks Location Data Specification](https://static.data.gov.hk/td/roadworks-location/dataspec/roadworks_location_data_specification.pdf)
(version 1.02, May 2026). The values and patterns are from the 715 daily copies of the file kept by
the DATA.GOV.HK historical archive from 1 Oct 2024 to 11 Dec 2026, plus live calls on the evening
of 12 Dec 2026. The archive keeps one copy a day, usually taken around 10:00, so the list as it
stands between 20:00 and 08:00 was seen in 25 copies only.

## A row

As served on 12 Dec 2026, with the `_sc` keys left out:

```json
{"roadworks_id": "34572", "datasource": "Highways Department", "datasource_tc": "路政署",
 "workstype": "Structure maintenance works", "workstype_tc": "結構保養工程",
 "starttime": "2026-10-22 08:00", "endtime": "2026-12-31 00:00", "district": "Kwai Tsing", "district_tc": "葵青區",
 "latitude": 22.3449862155, "longitude": 114.0928288176, "roadname": "CHEUNG TSING HIGHWAY", "roadname_tc": "長青公路",
 "locdesc": "Cheung Tsing Highway, East Bound, Hard Shoulder Ch13.69-13.43", "locdesc_tc": "長青公路, 東行方向, 路肩, Ch13.69-13.43",
 "bound": "East", "bound_tc": "東行", "lane": "Hard shoulder", "lane_tc": "路肩", "remark": "", "remark_tc": "",
 "worksstatus": "In Progress", "worksstatus_tc": "進行中",
 "disclaimer": "The above information is about the Highways Department's road works involving lane closure on roads with speed limit of 70km/h or above.",
 "disclaimer_tc": "以上資訊是關於路政署在時速七十公里或以上道路並涉及行車線封閉的道路工程。",
 "lastupdatetime": "2026-10-30 16:57:06"}
```

## Fields

Every row has all 36 keys. Each text field comes three times: plain (English), `_tc`
(Traditional Chinese) and `_sc` (Simplified Chinese).

| Field | Meaning | Notes |
|-------|---------|-------|
| `roadworks_id` | Unique ID of the roadworks | A string of digits, e.g. `"34572"` |
| `datasource` | Source of the data | Always `Highways Department` 路政署 |
| `workstype` | Kind of works | See the values below |
| `starttime`, `endtime` | Start and end of the works | `YYYY-MM-DD HH:MM`, Hong Kong time, no offset. The specification writes the format as `YYYYMMDD HH:MM`; the file has hyphens |
| `district` | District | `Kwai Tsing` 葵青區, `Yuen Long` 元朗區 and so on. `null` in one archived row |
| `latitude`, `longitude` | WGS84 position | Numbers with up to 10 decimals. One point per works, also for works along a stretch of road |
| `roadname` | Road name | Upper case in English (`TSING KWAI HIGHWAY` 青葵公路). The generic `Slip Road` 支路 is common; then only `locdesc` names the road |
| `locdesc` | Location description | Free text. Often ends with a space. `locdesc_tc` was empty in a few rows |
| `bound` | Road bound | See the values below. Can be empty |
| `lane` | Lane the works are on | See the values below. Can be empty |
| `remark` | Remark, optional | An empty string in every row seen |
| `worksstatus` | Status | `Under Preparation` 預備中 or `In Progress` 進行中. The specification lists no other value |
| `disclaimer` | Scope statement | Two wordings seen, see below |
| `lastupdatetime` | "Time of getting latest Roadworks data" | `YYYY-MM-DD HH:MM:SS`, Hong Kong time. It did not change when a row went from `Under Preparation` to `In Progress`, and one long-running row kept a value 88 days old |

The GeoJSON file (`get_all_the_roadworks.geojson`) wraps the same rows as `Point` features of a
`FeatureCollection` named `geotagging`, with `geometry.coordinates` `[longitude, latitude]` and the
36 keys under `properties`. With no works it is `{"type":"FeatureCollection","name":"geotagging","features":[]}`.

## Values seen

`workstype` (13 values in 26 months; the specification gives no list):

| `workstype` | `workstype_tc` |
|-------------|----------------|
| `Structure maintenance works` | 結構保養工程 |
| `Road resurfacing works` | 重鋪路面工桯 (the feed's own spelling of 工程) |
| `Routine road maintenance works` | 例行道路保養工程 |
| `Traffic diversion` | 交通改道 |
| `Slope maintenance works` | 斜坡保養工程 |
| `Others` | 其他 |
| `Topographic survey` | 地形測量 |
| `Minor road improvements` | 小規模道路改善工程 |
| `Tree trimming or pruning` | 樹木護養 |
| `Public lighting maintenance works` | 公共照明設施保養工程 |
| `Road cleansing` | 道路清潔 |
| `Drainage system maintenance works` | 排水系統保養工程 |
| `Road inspection` | 道路檢查 |

`lane` (the same set in both years; the specification gives no list):

| `lane` | `lane_tc` |
|--------|-----------|
| `Slow` | 慢線 |
| `Middle` | 中線 |
| `Fast` | 快線 |
| `Fast & Middle lanes` | 快線及中線 |
| `Middle & Slow lanes` | 中線及慢線 |
| `Fast & Slow lanes` | 快線及慢線 |
| `Hard shoulder` | 路肩 |
| `Full closure` | 全線 |
| empty string | empty string |

`bound` is not a fixed list. Most rows have `East` 東行, `West` 西行, `North` 北行 or `South` 南行.
Also seen: `A` A行 and `B` B行 (the specification does not say what A and B mean), `Kowloon` 九龍,
`Airport` 機場, `Airport Bound` 機場方向, `Kowloon & Airport` 九龍及機場, the free text
`toward to tolo highway` 往吐露港公路方向, and an empty string. When `bound` does not explain
itself, quote `locdesc`.

`disclaimer`, two wordings:

- "The above information is about the Highways Department's road works involving lane closure on
  roads with speed limit of 70km/h or above." 以上資訊是關於路政署在時速七十公里或以上道路並涉及行車線封閉的道路工程。
- The same sentence starting "Except the Transport Department's traffic equipment installation
  works (as indicated in the road works details), ..." 除運輸署的交通設備安裝工程(如道路工程詳情所示)，...
  Every archived row up to 10 Dec 2025 had this wording, and every row since has the first.

## Patterns seen

- Rows per copy: 0 to 16, median 3. 69 of the 715 copies were the empty list `[]`
- Status against the clock, in all 2,461 archived rows: every `Under Preparation` row was before
  its `starttime`, by at most 12 hours, and every `In Progress` row was between its `starttime`
  and `endtime`. No row was past its `endtime`; the moment a row is removed was not watched live
- Live on 12 Dec 2026, two rows with `starttime` 22:00 still said `Under Preparation` at 22:01
  and said `In Progress` at 22:04
- A row can appear shortly before the works: one for 23:00 was added at 21:47 the same evening
- About 94% of the works lasted 12 hours or less. Most started between 09:00 and 11:59 and ended
  by 18:00, or started between 22:00 and 00:59 and ended by 06:00. A few ran for weeks or
  months, the longest 165 days
- `starttime`, `endtime`, `workstype`, `lane` and `locdesc` of a row were sometimes changed while
  it was listed
- Roads that appeared most: Lantau Link 青嶼幹線, Tsing Yi North Coastal Road 青衣北岸公路, North West
  Tsing Yi Interchange 青衣西北交匯處, Tsing Kwai Highway 青葵公路, San Sham Road 新深路, Yuen Long
  Highway 元朗公路, Tsing Long Highway 青朗公路, Cheung Tsing Highway 長青公路, West Kowloon
  Highway 西九龍公路. Nine in ten rows were in Kwai Tsing, Yuen Long or Tsuen Wan district
- Chinese road names can hold characters that do not display or match everywhere: a private use
  character in the name of Ap Lei Chau Bridge Road (`roadname_tc`), and full-width spaces in
  `大埔公路　－　馬料水段`. Match the English name as well
- The order of the rows is not stable from one call to the next
