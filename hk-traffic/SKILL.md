---
name: hk-traffic
description: Get the latest special traffic news in Hong Kong from the Transport Department - road accidents, lane and road closures, vehicle breakdowns, heavy traffic and the special traffic arrangements that follow. Use when the user asks whether there is an accident or a jam on a road, whether a road, tunnel or highway is closed, what the latest traffic incident is, or 交通消息 / 塞車 / 交通意外 / 封路 questions. Reports the most recent announcement only; it does not give journey times or a live traffic map.
license: MIT
---

# HK Traffic Skill

Special Traffic News (特別交通消息) from the Transport Department (運輸署): the announcements it
issues when an incident affects traffic. No API key needed.

## API Endpoint

```bash
curl -s "https://www.td.gov.hk/tc/special_news/trafficnews.xml"
```

The file is bilingual: every text field comes in an `_EN` and a `_CN` version, so one call
serves English and Chinese. The same document is also published at
`https://www.td.gov.hk/en/special_news/trafficnews.xml`.

## Response Format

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

## How to read it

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

## Parsing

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

## Earlier announcements

Only the newest announcement is kept, and there is no feed that lists every incident still
open. So for "is there anything on road X right now", the honest answer is what the latest
announcement says, plus the caveat in step 4 above.

For **past days** the DATA.GOV.HK historical archive keeps the snapshots. It ends at
yesterday: a request that includes today is refused with
`REQUEST ERROR: invalid end parameter (later than yesterday)`.

```bash
# Snapshot times for one past day (URL-encoded resource URL, dates as YYYYMMDD)
curl -s "https://api.data.gov.hk/v1/historical-archive/list-file-versions?url=https%3A%2F%2Fwww.td.gov.hk%2Ftc%2Fspecial_news%2Ftrafficnews.xml&start={YYYYMMDD}&end={YYYYMMDD}"
# One snapshot (time = one of the YYYYMMDD-hhmm values in "timestamps"; -L because the API redirects to the file)
curl -sL "https://api.data.gov.hk/v1/historical-archive/get-file?url=https%3A%2F%2Fwww.td.gov.hk%2Ftc%2Fspecial_news%2Ftrafficnews.xml&time={YYYYMMDD-hhmm}"
```

A busy day has dozens of snapshots, one call each. Fetch only as many as the question needs.
Group by `INCIDENT_NUMBER`: the newest announcement for a number is its final state.

## Edge Cases

- `CONTENT` can be long (several paragraphs for planned closures or large events) and can
  contain line breaks and web links
- When the original announcement has a table, the feed replaces it with a sentence pointing to
  the Transport Department's special traffic news web page
- `ANNOUNCEMENT_DATE` has no time zone suffix. It is Hong Kong time (UTC+8)
- An announcement can be re-issued as `CLOSED` with its original `ID` and `ANNOUNCEMENT_DATE`. For a
  `CLOSED` message the date is when the incident was last announced, not when it ended
- Planned works and events are sometimes announced here too, hours ahead. Read the times in
  `CONTENT` before saying something is happening now
- This feed has no journey times, no camera images and no list of roadworks

## Presentation Guidelines

- Start with the state: active incident, or nothing active in the latest announcement
- Quote the location, direction and landmark, then the substance of `CONTENT` in the user's language
- Always give the announcement time, and how long ago that was
- Use 🚧 for closures and works, 🚗 for accidents and breakdowns, ✅ for a `CLOSED` incident
- Do not say a road is clear because it is not mentioned

Source: Transport Department. Field definitions follow the
[Data Dictionary for Special Traffic News](https://static.data.gov.hk/td/special-traffic-news/en/Data_Specification_for_STN_Eng_v4.0.pdf).
Dataset page: [Special Traffic News (2nd Generation)](https://data.gov.hk/en-data/dataset/hk-td-tis_19-special-traffic-news-v2).
