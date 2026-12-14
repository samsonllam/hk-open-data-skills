---
name: hk-traffic
description: Get Hong Kong road traffic conditions from the Transport Department - the latest special traffic news (accidents, road closures, breakdowns, heavy traffic), live driving times from roadside Journey Time Indicator signs to the harbour crossings, the airport and along major routes, roadworks that close a lane on high-speed roads, traffic camera snapshots of a road, and speed enforcement camera sites. Use when the user asks whether there is an accident or a jam on a road, whether a road, tunnel or highway is closed, how long the drive to the Cross-Harbour Tunnel takes now, which harbour crossing is fastest, whether there are roadworks on a highway now or tonight, for a traffic camera picture, where the speed cameras are, or 交通消息 / 塞車 / 塞唔塞車 / 交通意外 / 封路 / 行車時間 / 過海隧道 / 紅隧 / 東隧 / 西隧 / 道路工程 / 修路 / 交通快拍 / 實時交通影像 / 偵速攝影機 / 快相機 questions. Journey times run only from fixed signs to fixed destinations; the news is the latest announcement only; a camera picture is not a congestion reading; no live traffic map.
license: MIT
---

# HK Traffic Skill

Five datasets from the Transport Department (運輸署). No API key needed.

| Question | Feed |
|----------|------|
| Is there an accident, a closure or a jam on a road? What happened? | [Special Traffic News](#special-traffic-news-特別交通消息) |
| How long does the drive to a harbour crossing, the airport or along a major route take now? Which crossing is fastest? | [Journey Time Indicators](#journey-time-indicators-行車時間顯示器) |
| Are there roadworks closing a lane on a highway now or tonight? | [Roadworks](#roadworks-道路工程) |
| Which traffic camera shows a road or a place? Can I see it? | [Traffic Cameras](#traffic-cameras-交通快拍) |
| Where are the speed camera housings on a road or near a place? | [Speed Enforcement Camera Housings](#speed-enforcement-camera-housings-偵察車速攝影機箱) |

None of them refers to another. A long journey time does not say why, and an announcement does not
say how many minutes it costs. For "why is it slow" check the news, the journey times and the roadworks.

## Special Traffic News 特別交通消息

The announcements the department issues when an incident affects traffic.

### API Endpoint

```bash
curl -s "https://www.td.gov.hk/tc/special_news/trafficnews.xml"
```

The file is bilingual: every text field comes in an `_EN` and a `_CN` version, so one call
serves English and Chinese. The same document is also published at
`https://www.td.gov.hk/en/special_news/trafficnews.xml`.

### Response Format

XML, UTF-8. A `<list>` of `<message>` elements:

```xml
<list>
  <message>
    <INCIDENT_NUMBER>IN-26-08946</INCIDENT_NUMBER>
    <INCIDENT_HEADING_EN>Road Incident</INCIDENT_HEADING_EN>
    <INCIDENT_HEADING_CN>道路事故</INCIDENT_HEADING_CN>
    <INCIDENT_DETAIL_EN>Traffic Accident</INCIDENT_DETAIL_EN>
    <INCIDENT_DETAIL_CN>交通意外</INCIDENT_DETAIL_CN>
    <LOCATION_EN>Tolo Highway</LOCATION_EN>
    <LOCATION_CN>吐露港公路</LOCATION_CN>
    <DISTRICT_EN/>
    <DISTRICT_CN/>
    <DIRECTION_EN>Tai Po</DIRECTION_EN>
    <DIRECTION_CN>大埔</DIRECTION_CN>
    <ANNOUNCEMENT_DATE>2026-12-07T20:26:00</ANNOUNCEMENT_DATE>
    <INCIDENT_STATUS_EN>CLOSED</INCIDENT_STATUS_EN>
    <INCIDENT_STATUS_CN>完結</INCIDENT_STATUS_CN>
    <NEAR_LANDMARK_EN>Deerhill Bay</NEAR_LANDMARK_EN>
    <NEAR_LANDMARK_CN>鹿茵山莊</NEAR_LANDMARK_CN>
    <BETWEEN_LANDMARK_EN/>
    <BETWEEN_LANDMARK_CN/>
    <ID>151268</ID>
    <CONTENT_EN>The fast lane of Tolo Highway (Tai Po bound) near Deerhill Bay which was closed due to traffic accident is re-opened to all traffic. Traffic queue takes time to disperse. </CONTENT_EN>
    <CONTENT_CN>較早前因交通意外而封閉的吐露港公路(往大埔方向)近鹿茵山莊的快線現已解封。 車龍有待消散。</CONTENT_CN>
    <LATITUDE/>
    <LONGITUDE/>
  </message>
</list>
```

**Fields** (`_EN` / `_CN` pairs unless noted):

| Field | Meaning |
|-------|---------|
| `INCIDENT_NUMBER` | Identifier of the incident, e.g. `IN-26-08946`. Updates to one incident keep the same number |
| `ID` | Identifier of this announcement |
| `INCIDENT_HEADING` | Type of event: usually `Road Incident` 道路事故, also e.g. `Ferry Incident` 渡輪事故 for public transport service changes |
| `INCIDENT_DETAIL` | Cause, e.g. `Traffic Accident` 交通意外, `Vehicle Breakdown`, `Heavy Traffic` |
| `LOCATION` | Road or area. Empty for announcements that are not about one place |
| `DIRECTION` | Bound or direction. Optional |
| `NEAR_LANDMARK`, `BETWEEN_LANDMARK` | Nearest landmark, and a second one when the location lies between two. Optional |
| `DISTRICT` | District. Optional |
| `ANNOUNCEMENT_DATE` | When the announcement was made, `YYYY-MM-DDTHH:MM:SS`, Hong Kong time, no offset |
| `INCIDENT_STATUS` | `NEW` 最新情況, `UPDATED` 更新情況 or `CLOSED` 完結 |
| `CONTENT` | The announcement in full sentences. This is what to show |
| `LATITUDE`, `LONGITUDE` | WGS84 position. Optional |

An optional field with no value is an empty element such as `<DISTRICT_EN/>`, not a missing one.
`DISTRICT`, `BETWEEN_LANDMARK`, `LATITUDE` and `LONGITUDE` were empty in every announcement
sampled while this skill was written, so do not rely on them to locate an incident: use
`LOCATION`, `DIRECTION`, `NEAR_LANDMARK` and the text in `CONTENT`.

### How to read it

**The file holds the latest announcement, not a list of everything happening now.** In every
snapshot sampled over two full days it contained exactly one `<message>`. Loop over
`<message>` elements anyway in case there are more.

1. Read `INCIDENT_STATUS_EN` and `ANNOUNCEMENT_DATE` first.
2. `CLOSED` means the incident is over (lanes reopened, traffic returning to normal). Late at
   night the file can show a `CLOSED` announcement that is hours old. In that case the right
   answer is "no active incident in the latest Transport Department announcement", with the
   time of that announcement.
3. `NEW` is the first announcement of an incident, so it is still affecting traffic. `UPDATED` is
   any follow-up, and **most `UPDATED` announcements say the lanes have re-opened**; others say
   they are still closed. Read `CONTENT` to tell which, and give it with the time. Many incidents
   never get a `CLOSED` message at all, so do not wait for one.
4. If the user asked about a specific road and the latest announcement is about somewhere
   else, say that the latest announcement does not mention that road. That is **not** proof the
   road is clear: an earlier incident there may still be open.

### Parsing

The elements are flat and never nested, so plain text matching is enough and no XML parser
has to be run on remote content:

```bash
curl -s "https://www.td.gov.hk/tc/special_news/trafficnews.xml" | python3 -c "
import html, re, sys
body = sys.stdin.buffer.read().decode('utf-8')
for m in re.findall(r'<message>(.*?)</message>', body, flags=re.S):
    def get(tag):
        found = re.search(rf'<{tag}>(.*?)</{tag}>', m, flags=re.S)
        return html.unescape(found.group(1)).strip() if found else ''
    print(get('INCIDENT_STATUS_EN'), get('ANNOUNCEMENT_DATE'), get('INCIDENT_NUMBER'))
    print(get('INCIDENT_DETAIL_EN'), '|', get('LOCATION_EN'), '|', get('DIRECTION_EN'), '|', get('NEAR_LANDMARK_EN'))
    print(get('CONTENT_EN'))
    print(get('CONTENT_CN'))
"
```

### Earlier announcements

Only the newest announcement is kept, and there is no feed that lists every incident still
open. So for "is there anything on road X right now", the honest answer is what the latest
announcement says, plus the caveat in step 4 above.

For **past days** the DATA.GOV.HK historical archive keeps the snapshots. It ends at
yesterday: a request that includes today is refused with
`REQUEST ERROR: invalid end parameter (later than yesterday)`. The archive can lag: yesterday may
return `"version-count": 0`, so step back a day until `timestamps` is not empty.

```bash
# Snapshot times for one past day (URL-encoded resource URL, dates as YYYYMMDD)
curl -s "https://api.data.gov.hk/v1/historical-archive/list-file-versions?url=https%3A%2F%2Fwww.td.gov.hk%2Ftc%2Fspecial_news%2Ftrafficnews.xml&start={YYYYMMDD}&end={YYYYMMDD}"
# One snapshot (time = one of the YYYYMMDD-hhmm values in "timestamps"; -L because the API redirects to the file)
curl -sL "https://api.data.gov.hk/v1/historical-archive/get-file?url=https%3A%2F%2Fwww.td.gov.hk%2Ftc%2Fspecial_news%2Ftrafficnews.xml&time={YYYYMMDD-hhmm}"
```

A busy day has dozens of snapshots, one call each. Fetch only as many as the question needs.
Group by `INCIDENT_NUMBER`: the newest announcement for a number is its final state.

### Edge Cases

- `CONTENT` can be long (several paragraphs for planned closures or large events) and can
  contain line breaks and web links
- When the original announcement has a table, the feed replaces it with a sentence pointing to
  the Transport Department's special traffic news web page
- `ANNOUNCEMENT_DATE` has no time zone suffix. It is Hong Kong time (UTC+8)
- An announcement can be re-issued as `CLOSED` with its original `ID` and `ANNOUNCEMENT_DATE`. For a
  `CLOSED` message the date is when the incident was last announced, not when it ended
- Planned works and events are sometimes announced here too, hours ahead. Read the times in
  `CONTENT` before saying something is happening now
- This feed has no journey times, no camera pictures and no list of roadworks: those are the
  Journey Time Indicators, Traffic Cameras and Roadworks sections below

## Journey Time Indicators 行車時間顯示器

Journey Time Indicators are the roadside signs that show drivers the current driving time
to the harbour crossings and along other major routes. The feed publishes what every sign
is showing.

```bash
curl -s "https://resource.data.one.gov.hk/td/jss/Journeytimev2.xml"
```

About 27 KB and fewer than 100 rows, so read it whole. The specification says the file is
updated every 2 minutes; in practice a new copy appears every 1 to 2 minutes, day and night.

**Every row is "from sign X to destination Y" and nothing else.** The specification defines
the figure as "the average journey time of vehicles from the JTI to the respective
destinations". There is no time between two places of the user's choice, no time for a trip
that does not pass a sign, and no time for the opposite direction of a road.

### Response Format

XML, UTF-8. One `<jtis_journey_time>` per sign and destination:

```xml
<jtis_journey_list xmlns="...">
    <jtis_journey_time>
        <LOCATION_ID>H1</LOCATION_ID>
        <DESTINATION_ID>CH</DESTINATION_ID>
        <CAPTURE_DATE>2026-12-09T17:01:00</CAPTURE_DATE>
        <JOURNEY_TYPE>1</JOURNEY_TYPE>
        <JOURNEY_DATA>9</JOURNEY_DATA>
        <COLOUR_ID>2</COLOUR_ID>
        <JOURNEY_DESC/>
    </jtis_journey_time>
</jtis_journey_list>
```

| Field | Meaning |
|-------|---------|
| `LOCATION_ID` | The sign, e.g. `H1` = Gloucester Road eastbound near the Revenue Tower. Names and positions: [references/journey-time-signs.md](references/journey-time-signs.md) |
| `DESTINATION_ID` | Where the time is measured to, e.g. `CH` = Cross Harbour Tunnel. See the table below |
| `CAPTURE_DATE` | When the figures were produced, `YYYY-MM-DDTHH:MM:SS`, Hong Kong time, no offset |
| `JOURNEY_TYPE` | `1` = the sign shows a journey time. `2` = the sign shows a picture instead ("bitmap data"), so there is no time |
| `JOURNEY_DATA` | With type `1`: minutes, a whole number. With type `2`: a state code, see below |
| `COLOUR_ID` | Colour of the figure on the sign: `1` red, `2` amber (黃色), `3` green, `-1` not applicable |
| `JOURNEY_DESC` | Empty with type `1`. With type `2`, the state in English words |

Rows with `JOURNEY_TYPE` `2` carry no journey time. Tell them apart by `JOURNEY_DATA`:

| `JOURNEY_DATA` | `JOURNEY_DESC` | Meaning | Seen |
|----------------|----------------|---------|------|
| `1` | `Traffic Congestion` | The sign shows the traffic congestion picture | Not in any sample; wording from the specification |
| `3` | `Tunnel Closed` | The sign shows the tunnel closed picture | Not in any sample; wording from the specification |
| `4` | `Blank` | The sign shows nothing for this destination | `K05` and `K08` to `WH` overnight on Sunday 6 Dec 2026 (hourly samples from 01:00 to 07:00) |
| `-1` | empty | Not applicable: no figure for this row | All rows of one sign for about 20 minutes in the daytime, or a single row |

`COLOUR_ID` was `-1` on every type `2` row sampled. Never print `-1` or a state code as minutes.

### Destinations

Only `CH`, `EH` and `WH` are the tunnel itself. Every other code is a place reached by a
named route: `LRT` is the time to central Kowloon through the Lion Rock Tunnel, not the
time to reach the tunnel. The specification does not say at which exact point a
destination is reached (tunnel entrance or exit, which part of a district).

| The trip ends at | Codes |
|------------------|-------|
| A harbour crossing 過海隧道 | `CH` Cross Harbour Tunnel 紅磡海底隧道 (紅隧), `EH` Eastern Harbour Crossing 東區海底隧道 (東隧), `WH` Western Harbour Crossing 西區海底隧道 (西隧) |
| Wan Chai 灣仔 or Central 中區, from the south of Hong Kong Island | `ABT` Wan Chai via Aberdeen Tunnel 香港仔隧道, `WNCG` Wan Chai via Wong Nai Chung Gap Road 黃泥涌峽道, `PFL` Central via Pok Fu Lam Road 薄扶林道 |
| Kowloon 九龍 | `LRT` Kowloon (C) via Lion Rock Tunnel 獅子山隧道, `TCT` Kowloon (E) via Tate's Cairn Tunnel 大老山隧道, `TSCA` Kowloon (W) via Route 8 八號幹線, `KTPR` via Tai Po Road 大埔公路, `TKOT` via Tseung Kwan O Tunnel 將軍澳隧道, `TKOLTT` via Tseung Kwan O Lam Tin Tunnel 將軍澳藍田隧道, `CWBR` via Clear Water Bay Road 清水灣道, `MOS` via Route 2 二號幹線 |
| The airport 機場 | `ACTT` via Route 3 三號幹線, `ATSCA` via Route 8 八號幹線, `ATL` via Tai Lam Tunnel 大欖隧道, `TMCLK` via Tuen Mun Chek Lap Kok Tunnel 屯門赤鱲角隧道 |
| Sha Tin 沙田 | `TLH` via Tolo Highway 吐露港公路, `TPR` via Tai Po Road 大埔公路 |
| Tsuen Wan 荃灣 or Ting Kau 汀九 | `SMT` Tsuen Wan via Shing Mun Tunnel 城門隧道, `TWTM` Tsuen Wan (W) via Tuen Mun Road 屯門公路, `TWCP` Tsuen Wan (W) via Castle Peak Road 青山公路, `TKTL` Ting Kau via Tai Lam Tunnel 大欖隧道, `TKTM` Ting Kau via Tuen Mun Road 屯門公路 |
| Sheung Shui 上水 | `SSYLH` via Route 9 九號幹線, `SSCPR` via Castle Peak Road 青山公路 |

(C), (E) and (W) are central 中, east 東 and west 西.

### Picking the sign for a question

1. Turn what the user wants to reach into one or more destination codes from the table above.
2. Open [references/journey-time-signs.md](references/journey-time-signs.md). Its Destinations
   table lists the signs that report each code; its Signs table gives each sign's road,
   traffic direction, nearby landmark and WGS84 position. In the current table, IDs starting
   `H` are on Hong Kong Island, `K` in Kowloon, `N` and `SJ` in the New Territories (the
   specification does not define the prefixes).
3. Keep only signs the user would actually drive past, in the sign's direction. A user who
   names a road or a landmark: match it against the sign names. A user who names a place:
   get its coordinates (the hk-geodata skill does this), take the nearest signs for that
   destination, and check that the direction fits. `H3` is on the Island Eastern Corridor
   westbound, so it says nothing to an eastbound driver.
4. No start given: show a few signs for that destination, each with its name, and ask or
   let the user pick.
5. No suitable sign: say the feed has no reading for that trip and offer the nearest sign
   as a rough indication only, naming it. Most start points have no sign.

Always say which sign the time is from. Never add the times of two signs together: a sign's
destination is not another sign's position.

**"Which harbour crossing is fastest?"** Compare the `CH`, `EH` and `WH` rows of one sign
near the user's start. Several signs report all three; others report two or one. Do not rank the
tunnels by rows from different signs, because each row starts somewhere else. The time ends
at the tunnel, not at the user's final destination, so the crossing that is quickest to
reach can still be the longer trip. Say that when the difference is a few minutes.
The same holds for `LRT`, `TCT` and `TSCA` from one sign: they end in different parts of Kowloon.

### Parsing

The root element has a default namespace (`xmlns=`), which makes tag lookups in an XML
parser fail unless the namespace is given. Plain text matching avoids that, and no XML
parser has to be run on remote content. Edit `WANT` to choose destinations:

```bash
curl -s "https://resource.data.one.gov.hk/td/jss/Journeytimev2.xml" | python3 -c "
import re, sys
WANT = {'CH', 'EH', 'WH'}   # destination codes to show; set() shows every row
COLOUR = {'1': 'red', '2': 'amber', '3': 'green'}
NO_TIME = {'1': 'congestion picture', '3': 'tunnel closed', '4': 'sign blank', '-1': 'no figure'}
body = sys.stdin.buffer.read().decode('utf-8')
signs = {}
for row in re.findall(r'<jtis_journey_time>(.*?)</jtis_journey_time>', body, flags=re.S):
    def get(tag):
        found = re.search(rf'<{tag}>(.*?)</{tag}>', row, flags=re.S)
        return found.group(1).strip() if found else ''
    if WANT and get('DESTINATION_ID') not in WANT:
        continue
    if get('JOURNEY_TYPE') == '1':
        text = get('JOURNEY_DATA') + ' min ' + COLOUR.get(get('COLOUR_ID'), '?')
    else:
        text = NO_TIME.get(get('JOURNEY_DATA'), 'unknown state')
    signs.setdefault(get('LOCATION_ID'), [get('CAPTURE_DATE')]).append(get('DESTINATION_ID') + ' ' + text)
for sign, (captured, *rows) in signs.items():
    print(f'{sign:4} {captured[11:16]}  ' + ' | '.join(rows))
"
```

Output is one line per sign, e.g. `H5   17:11  CH 15 min red | EH 9 min green | WH 12 min amber`.

### Reading the minutes and the colour

- The specification names the three colours and gives no thresholds and no meaning for them.
- Observed in about 140 snapshots, nearly all from 25 Nov to 9 Dec 2026: for any one sign and
  destination, every green figure was lower than every amber one, and every amber lower
  than every red one. The cut-offs differ from pair to pair: `H4` to `CH` was already amber
  at 6 minutes, `N01` to `ATL` was still green at 44.
- So colour says "slower than this pair's own lower figures". It is not a jam level that
  can be compared between routes. `SJ5` to `TWCP` was amber in nearly every snapshot,
  including 03:00. Compare routes by minutes, and mention the colour as a hint.
- Overnight (00:00 to 07:00) almost every row was green and none red.
- Weekday morning peak (around 08:30 to 09:00): about 25 to 45 rows amber and 1 to 6 red. The New
  Territories routes grow most: `N01` to `ATL` 52 minutes against 28 at 03:00, `SJ3` to
  `TCT` 34 against 11.
- Weekday evening peak (around 18:45): 16 to 35 rows amber and 1 to 10 red. The Kowloon
  approaches to the Cross Harbour Tunnel grow most: `K05` and `K08` to `CH` 46 minutes and
  `K01` to `CH` 29 on 8 Dec 2026, against 9 or 10 at 03:00.
- Sunday afternoon: at most 10 rows amber, none red.
- Figures seen ranged from 3 to 55 minutes.

### Edge Cases

- `CAPTURE_DATE` has no time zone suffix. It is Hong Kong time (UTC+8). All rows of a file
  carried the same value in every sample, 1 to 3 minutes before the time of the request.
  If it is more than about 10 minutes old, say the figures are stale
- The specification says "2 digits in minutes", but values below 10 have no leading zero (`9`)
- An empty `JOURNEY_DESC` is the empty element `<JOURNEY_DESC/>`
- A sign can lose all its figures for a while (`JOURNEY_TYPE` `2`, `JOURNEY_DATA` `-1`) and
  return some minutes later. Say there is no reading from that sign now, and use another sign
  for the same destination if one fits
- Signs and destinations change. On 21 Dec 2025 sign `K08` was added and `K05` switched from
  `EH` to `WH`. If the feed has an ID that is not in the reference table, report the row
  with its raw ID and say the name is unknown; do not guess it
- The feed has no tunnel tolls, no speeds, no queue lengths and no reason for a delay

### Past days

The DATA.GOV.HK historical archive keeps the earlier copies (see "Earlier announcements"
above for how it works; it ends at yesterday). Use it for "what is it usually like at
6 pm". There are around a thousand copies per day, so list one day, pick the timestamps
nearest the wanted time and fetch only those:

```bash
curl -s "https://api.data.gov.hk/v1/historical-archive/list-file-versions?url=https%3A%2F%2Fresource.data.one.gov.hk%2Ftd%2Fjss%2FJourneytimev2.xml&start={YYYYMMDD}&end={YYYYMMDD}"
curl -sL "https://api.data.gov.hk/v1/historical-archive/get-file?url=https%3A%2F%2Fresource.data.one.gov.hk%2Ftd%2Fjss%2FJourneytimev2.xml&time={YYYYMMDD-hhmm}"
```

## Roadworks 道路工程

Highways Department (路政署) roadworks that close a lane on a public road with a speed limit of 70 km/h
or above (道路工程位置數據). The list holds only works in progress or starting within 12 hours.

```bash
curl -s "https://resource.data.one.gov.hk/td/roadworks-location/get_all_the_roadworks.json"
```

JSON, UTF-8, a plain list of at most about 25 KB with one object per works; every text field comes in
English, `_tc` and `_sc`. No works is the empty list `[]` (about one daily copy in ten; the fullest
had 16 rows). A full row, every field and every value seen: [references/roadworks.md](references/roadworks.md).

| Field | Meaning |
|-------|---------|
| `worksstatus` | `In Progress` 進行中, or `Under Preparation` 預備中 = not started, starts within 12 hours |
| `starttime`, `endtime` | The works period, `YYYY-MM-DD HH:MM`, Hong Kong time, no offset |
| `roadname`, `locdesc` | Road in upper case (`LANTAU LINK` 青嶼幹線), often just `Slip Road` 支路; and free text with road, direction, lane, chainage or a nearby place |
| `bound`, `lane` | Direction (`East` 東行; also `A` A行, free text or empty) and lane closed (`Slow` 慢線, `Fast` 快線, `Hard shoulder` 路肩, `Full closure` 全線 ...) |
| `workstype`, `district`, `latitude`, `longitude` | Kind of works (`Road resurfacing works`, `Traffic diversion` 交通改道 ...), district (`Kwai Tsing` 葵青區) and one approximate WGS84 point |

**"Are there roadworks on {road} now, or tonight?"** Match `roadname` and `locdesc`, in both languages. Edit `ROAD`:

```bash
curl -s "https://resource.data.one.gov.hk/td/roadworks-location/get_all_the_roadworks.json" | python3 -c "
import json, sys
ROAD = ''   # part of a road name, English or Chinese, e.g. 'lantau' or '青嶼'; '' = every row
rows = json.load(sys.stdin)
print(len(rows), 'rows in the list')
for r in sorted(rows, key=lambda r: r['starttime']):
    if ROAD.lower() in ' '.join(r[k] or '' for k in ('roadname', 'roadname_tc', 'locdesc', 'locdesc_tc')).lower():
        print(r['worksstatus'], '|', r['starttime'], 'to', r['endtime'], '|', r['roadname_tc'], r['roadname'], '|', r['bound_tc'],
              r['lane_tc'], '|', r['workstype_tc'], '|', (r['locdesc_tc'] or '').strip(), '|', r['locdesc'].strip())
"
```

- **Now**: the `In Progress` rows. The status follows the planned period (it changed within five
  minutes of `starttime`); the feed does not say whether a crew is on site or has left early
- **Tonight**: the rows whose period reaches into tonight. A row is listed at most 12 hours before
  its start, and one was added 73 minutes before, so in the morning (or just after midnight, for
  the night to come) tonight's works are not listed yet: say so. Most works run about 22:00 to 06:00 or 09:00 to 17:00; a few last for weeks
- A finished row disappears. The DATA.GOV.HK archive (see "Earlier announcements") keeps one copy a day
- **No match is not "no roadworks".** By its own definition the list leaves out roads with a speed
  limit below 70 km/h, works without a lane closure, works of anyone other than the Highways
  Department, and works starting more than 12 hours ahead. Say that when nothing matches
- The copy of the list on the CSDI Portal (`td_rcd_1760062790897_57588`) was a day behind. Do not use it

## Traffic Cameras 交通快拍

Still pictures (交通情況快拍圖像) from about a thousand roadside cameras, 320 x 240 pixels, replaced every
minute or two. **The dataset holds no measurement**: no speed, no vehicle count, no congestion level.

The list is about 400 KB of UTF-8 XML in English (`_En`), Traditional (`_Tc`) or Simplified Chinese
(`_Sc`): one `<image>` per camera with `<key>` (`AID09123`), `<region>`, `<district>` (`沙田區`),
`<description>` (`吐露港公路近馬料水秤車站 - 北行 [AID09123]`), `<easting>`, `<northing>`, `<latitude>`,
`<longitude>` (WGS84) and `<url>`. **Cameras nearest a point, or on a named road.** Edit `POINT` and `NAME`:

```bash
curl -s "https://static.data.gov.hk/td/traffic-snapshot-images/code/Traffic_Camera_Locations_Tc.xml" | python3 -c "
import html, math, re, sys
POINT = (22.3193, 114.1694)   # latitude, longitude to measure from; None = do not measure
NAME = ''                     # text the description must contain, e.g. '吐露港公路' or '海底隧道' (not 紅隧); '' = any
def get(row, tag):
    return html.unescape(re.search(rf'<{tag}>(.*?)</{tag}>', row, flags=re.S).group(1)).strip()
found = []
for row in re.findall(r'<image>(.*?)</image>', sys.stdin.buffer.read().decode('utf-8'), flags=re.S):
    if NAME.lower() in get(row, 'description').lower():
        lat, lon = float(get(row, 'latitude')), float(get(row, 'longitude'))
        far = round(6371000 * math.hypot(math.radians(lon - POINT[1]) * math.cos(math.radians(lat)), math.radians(lat - POINT[0]))) if POINT else 0
        found.append((far, get(row, 'description'), get(row, 'district'), get(row, 'key')))
for far, description, district, key in sorted(found)[:5 if POINT else None]:
    print(f'{far} m |' if POINT else '', description, '|', district, f'| https://tdcctv.data.one.gov.hk/{key}.JPG')
if not found: print('no camera description contains', NAME, '- try the road name as the list writes it, or search by POINT')
"
```

The picture is `https://tdcctv.data.one.gov.hk/{KEY}.JPG`. Build it from `key`, in upper case: `url` is
wrong for two cameras, and an unknown or lower-case name answers HTTP 404. What an agent can tell the user:

- **From the list and the link**: which cameras are near the place or on the road, how far, which
  way they look when the description says so (`- 北行`; a fifth give no direction), and the link.
  Nothing about the traffic. Say that you have not seen the picture
- **From the headers** (`curl -sIL "https://tdcctv.data.one.gov.hk/{KEY}.JPG"`): `Last-Modified` is
  when the file was written, not when the picture was taken. A camera out of service still answers
  HTTP 200, with a yellow "No Service" 暫時未能提供服務 card (about 3% of cameras); its `ETag` and first
  bytes give it away, see [references/traffic-cameras.md](references/traffic-cameras.md)
- **If you can open image files** (`curl -sL -o "/tmp/{KEY}.jpg" "https://tdcctv.data.one.gov.hk/{KEY}.JPG"`):
  describe what the picture shows (moving or queued vehicles, an empty road, rain) as your own
  reading of one small frame. First read the capture time printed at its bottom right, `HH:MM:SS`
  over `DD-MM-YY`: some cameras served a frame hours or a day old under a fresh `Last-Modified`
- Never turn a picture into minutes, a speed or a jam level, and never call a road clear because
  one frame shows it empty. For minutes use the Journey Time Indicators
- Search English names by road, not by direction word: the list has misspellings (`Nouthbound`)

## Speed Enforcement Camera Housings 偵察車速攝影機箱

The sites of the fixed roadside housings for speed enforcement cameras (偵速攝影機, 快相機), about 160
rows. The catalogue says government tunnels and control areas are excluded.

```bash
curl -s "https://www.td.gov.hk/datagovhk_td/locations-of-sec/resources/locations_of_sec.csv" | grep -i "{ROAD}"
```

CSV, UTF-8 with a byte order mark, about 28 KB: `No.`, `Sites (English)`, `Sites (Traditional Chinese)`,
`Sites (Simplified Chinese)`, `Remarks` (empty in every row). A site is one sentence in upper case: road,
direction, then a landmark or lamp post number (`L/P`, 燈柱), e.g.
`64,TOLO HIGHWAY (SOUTHBOUND) NEAR L/P AE1083 (MA LIU SHUI),吐露港公路（南行）鄰近燈柱 AE1083（馬料水）`.

- No coordinates in the CSV. For the housings near a place, a CSDI Portal layer has the same sites
  as points: [references/speed-camera-housings.md](references/speed-camera-housings.md)
- **The data lists housings, and that is all it says**: not whether a housing holds a camera, not the
  speed limit, no other kind of camera. Never tell a user that a road is, or is not, being enforced

## Presentation Guidelines

Special Traffic News:

- Start with the state: active incident, or nothing active in the latest announcement
- Quote the location, direction and landmark, then the substance of `CONTENT` in the user's language
- Always give the announcement time, and how long ago that was
- Use 🚧 for closures and works, 🚗 for accidents and breakdowns, ✅ for a `CLOSED` incident
- Do not say a road is clear because it is not mentioned

Journey times:

- One line per sign: where the sign is and which way the traffic goes, the destination, the
  minutes, and the capture time. For example "由告士打道東行近稅務大樓去紅隧：約 9 分鐘 (17:01)"
- Use the sign and destination names from the reference table in the user's language, not the codes
- For a comparison, put the destinations of one sign side by side and name the quickest
- State that the time is from that sign, not from the user's door, and not to the final destination
- 🟢 🟡 🔴 may mirror `COLOUR_ID`, with the minutes always shown

Roadworks, cameras and speed camera housings:

- Roadworks: road, direction, lane closed, kind of works, start and end time, started or not. Add what the list covers
- Cameras: description and link, nearest first; say whether you looked, and the capture time printed on the picture
- Housings: quote the site text in the user's language; call it a camera housing (攝影機箱), not an active camera

Source: Transport Department. Field definitions follow the
[Data Dictionary for Special Traffic News](https://static.data.gov.hk/td/special-traffic-news/en/Data_Specification_for_STN_Eng_v4.0.pdf)
and the [Data Specification for Journey Time Indicators](https://static.data.gov.hk/td/journey-time-indicators-v2/dataspec/dataspec_jtis_en.pdf)
([中文版](https://static.data.gov.hk/td/journey-time-indicators-v2/dataspec/dataspec_jtis_tc.pdf)).
Dataset pages: [Special Traffic News (2nd Generation)](https://data.gov.hk/en-data/dataset/hk-td-tis_19-special-traffic-news-v2),
[Journey time indicators (2nd Generation)](https://data.gov.hk/en-data/dataset/hk-td-sm_8-journey-time-indicators-v2).
The sign table is generated by `scripts/gen_journey_time.py` from the feed and the department's
[layer on the CSDI Portal](https://portal.csdi.gov.hk/server/rest/services/common/td_rcd_1671692669689_59165/FeatureServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=json).
Roadworks: [specification](https://static.data.gov.hk/td/roadworks-location/dataspec/roadworks_location_data_specification.pdf), [dataset](https://data.gov.hk/en-data/dataset/hk-td-tis_18-roadworks-location).
Cameras: [Summary of traffic snapshot images](https://static.data.gov.hk/td/traffic-snapshot-images/en/Summary_of_traffic_snapshot_images.pdf), [dataset](https://data.gov.hk/en-data/dataset/hk-td-tis_2-traffic-snapshot-images).
Speed camera housings: [specification (zip)](https://www.td.gov.hk/datagovhk_td/locations-of-sec/resources/locations_of_sec_dataspec.zip), [dataset](https://data.gov.hk/en-data/dataset/hk-td-tis_26-locations-of-sec).
