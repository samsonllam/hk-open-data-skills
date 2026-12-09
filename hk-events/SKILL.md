---
name: hk-events
description: Find performances, concerts, Chinese opera, dance, theatre, film shows, exhibitions and workshops at Hong Kong's public cultural venues, from the Leisure and Cultural Services Department (LCSD) cultural programmes feed and the daily URBTIX list of events on sale. Use when the user asks what is on this weekend or on a given date, what is showing at the Hong Kong Cultural Centre, City Hall, Sha Tin Town Hall, Ko Shan Theatre or another town hall or civic centre, which concerts or shows are coming next month, free cultural activities, or 文化節目 / 表演 / 音樂會 / 演唱會 / 粵劇 / 話劇 / 展覽 / 今個周末有咩睇 / 文化中心做咩 / 城市售票網 questions. Gives title, dates, venue, price text and links. It does not show whether seats are left, and it does not cover venues that sell only through other ticketing agents.
license: MIT
---

# HK Events Skill

Cultural programmes in Hong Kong from two Leisure and Cultural Services Department (LCSD 康樂及文化事務署)
sources. No API key needed.

| | LCSD cultural programmes | URBTIX events on sale |
|---|---|---|
| Covers | Programmes the LCSD lists for its venues: town halls, civic centres, theatres, the Cultural Centre, City Hall, some outside venues. Free events included | Events with tickets on sale through URBTIX 城市售票網, at LCSD venues and others (e.g. the Academy for Performing Arts) |
| Dates | A list of days per event. Time of day only as free text | Exact date and time of every performance |
| Venue | Down to the hall (`Hong Kong Cultural Centre (Concert Hall)`) | The building only (`HONG KONG CULTURAL CENTRE`) |
| Also has | Price text, age limit, description, presenter, enquiry phone | Category names, a link to each performance's ticket page |
| Lacks | Reliable performance times | Price, hall, free events |
| Language | English and Traditional Chinese in one file | English and Traditional Chinese in one file |

- "What's on at a venue / on a date / for free" → start with the LCSD feed
- "What time is the show", "what can I buy tickets for" → URBTIX
- The two sources share no ID. Match by title when you need both
- Neither says whether a show is sold out

## LCSD Cultural Programmes

Four XML files, refreshed once a day according to the catalogue:

| File | Size | Content |
|------|------|---------|
| `https://www.lcsd.gov.hk/datagovhk/event/events.xml` | about 1.5 MB | One `<event>` per programme |
| `https://www.lcsd.gov.hk/datagovhk/event/eventDates.xml` | about 1.5 MB | The days each programme is on |
| `https://www.lcsd.gov.hk/datagovhk/event/venues.xml` | about 20 KB | Venue names and coordinates |
| `https://www.lcsd.gov.hk/datagovhk/event/holiday.xml` | 53 bytes | Meant for closed dates of venues. It has been an empty `<holiday />` element in every archived copy since January 2025: ignore it |

There is no filter parameter. Download the first three to disk and join them with a script
(see [Finding programmes](#finding-programmes)). Do not read `events.xml` or `eventDates.xml` whole.

```bash
for f in events eventDates venues; do curl -s -o /tmp/lcsd-$f.xml "https://www.lcsd.gov.hk/datagovhk/event/$f.xml"; done
```

### events.xml

```xml
<events>
  <event id="189639">
    <titlec><![CDATA[《樂‧韻》學生演唱會2026]]></titlec>
    <titlee><![CDATA[ "Aura Key Performance Studio Students' Concert 2026"]]></titlee>
    <cat1><![CDATA[inc4]]></cat1>
    <cat2><![CDATA[inc4sc1]]></cat2>
    <predateC><![CDATA[19/12/2026 (六) 19:30]]></predateC>
    <predateE><![CDATA[19/12/2026 (Sat) 19:30]]></predateE>
    <progtimec><![CDATA[不適用]]></progtimec>
    <progtimee><![CDATA[Not Applicable]]></progtimee>
    <venueid><![CDATA[826817420]]></venueid>
    <agelimitc />
    <agelimite />
    <pricec><![CDATA[$300]]></pricec>
    <pricee><![CDATA[$300]]></pricee>
    <presenterorge><![CDATA[Presented by New Young Entrepreneur Association Limited]]></presenterorge>
    <submitdate><![CDATA[2026-12-08 21:01:06.000]]></submitdate>
  </event>
</events>
```

Every `<event>` carries the same 37 child elements in the same order (the sample is shortened).
Values are wrapped in `CDATA`. An element with no value is written `<agelimitc />`.
Fields ending in `c` are Traditional Chinese, fields ending in `e` are English.

| Element | Meaning |
|---------|---------|
| `id` (attribute) | Event ID. Joins to `eventDates.xml` |
| `titlee` / `titlec` | Title. May start with a space or quotation mark: strip it |
| `cat1`, `cat2` | Category codes, see [Category codes](#category-codes) |
| `predateE` / `predateC` | Programme date and time as **free text**. Note the capital last letter |
| `progtimee` / `progtimec` | Running time as text (`Approximately 2 hours`, `Not Applicable`), often empty |
| `venueid` | Joins to `venues.xml` |
| `agelimite` / `agelimitc` | Age limit as text (`Only for age 6 or above`), often empty |
| `pricee` / `pricec` | Price as text: `Free Activities`, `$300`, `$520, $420, $320, $220`, sometimes several lines. Empty for many events: that means not given, not free |
| `desce` / `descc` | Description, plain text, up to a few thousand characters. Often empty |
| `urle` / `urlc` | Web page with details |
| `tagenturle` / `tagenturlc` | Ticketing agent's site (mostly URBTIX), when tickets are sold |
| `remarke` / `remarkc` | Remarks |
| `enquiry`, `fax`, `email` | Enquiry contacts as text |
| `saledate` | Day ticket sales start, `YYYY-MM-DD 00:00:00.000`, or empty |
| `interbook` | `Y` when tickets can be bought online, otherwise empty |
| `presenterorge` / `presenterorgc` | Presenter |
| `prog_image`, `detail_image1` … `detail_image5`, `video_link`, `video2_link` | Image and video links. All were empty when checked |
| `submitdate` | `YYYY-MM-DD HH:MM:SS.000`. The data dictionary calls it the record creation time, but more than half of the events carry one shared time of about 21:00 on the previous day, which looks like the daily refresh. Do not use it as "newly announced". Time zone not stated |

`predateE` examples, all real:

```
19/12/2026 (Sat) 19:30
18-19/12/2026(Fri-Sat) 19:30,
20/12/2026(Sun) 11:00, 15:00
Jul-Dec 2026 (Every Fri) 1700-1900
07/2026-12/2026 (Every Thu) 19:30-21:30 (Except 01/10, 24/12)
31/5/2024 - 3/11/2024
```

Do not parse dates out of this text. Take the days from `eventDates.xml`, and show `predateE`
to the user as it is for the time of day.

### eventDates.xml

```xml
<event_dates>
  <event id="181038">
    <indate><![CDATA[20260603]]></indate>
    <indate><![CDATA[20260604]]></indate>
  </event>
</event_dates>
```

- `indate` — one per day the programme is on, `YYYYMMDD`, in ascending order
- An exhibition or weekly class lists every day, up to several hundred entries
- Past days of programmes that are still running stay in the list. Compare with today
- **`20990101` is a placeholder**, not a date (seen on an exhibition whose `predateE` reads
  2024). Ignore any `indate` beginning `2099`
- The file holds a few IDs that are not in `events.xml`. Ignore them
- Every event in `events.xml` had at least one day on or after the day of download, apart
  from that placeholder. Programmes that are over are removed

### venues.xml

```xml
<venues>
  <venue id="50110014">
    <venuec><![CDATA[香港文化中心 (音樂廳)]]></venuec>
    <venuee><![CDATA[Hong Kong Cultural Centre (Concert Hall)]]></venuee>
    <latitude><![CDATA[22.29386]]></latitude>
    <longitude><![CDATA[114.17053]]></longitude>
  </venue>
</venues>
```

- **One ID per hall**, not per building: the Cultural Centre has separate IDs for the Concert Hall,
  Grand Theatre, Studio Theatre and Piazza. To find everything in a building, match part of the
  name (`Hong Kong Cultural Centre`, `香港文化中心`) and collect all matching IDs. Use enough of the
  name to be unique: `Cultural Centre` or `文化中心` alone also matches the East Kowloon Cultural
  Centre 東九文化中心
- The file lists only venues that have a programme in `events.xml` at the moment. A venue that
  is missing has nothing listed, it has not closed
- `latitude` / `longitude` are decimal degrees and are empty for about a quarter of the venues
  (e.g. `Hong Kong Coliseum (Arena)`)
- Some entries are not a single place: `Venues in Sha Tin district` 沙田區內場地

### Category codes

The codes are lower case in the files (the data dictionary prints them in upper case).

| `cat1` | Meaning |
|--------|---------|
| `inc1` | Recreation & Sports Activities 康樂及體育活動 |
| `inc3` | Community Greening Activities 社區綠化活動 |
| `inc4` | Cultural Presentations and Film 表演藝術及電影 |
| `inc6` | Heritage & Museums Programme 文物及博物館活動 |
| `inc7` | Hong Kong Public Libraries Extension Activity 香港公共圖書館推廣活動 |
| `inc9` | Territory-wide & Free Entertainment Programme 全港性節慶及免費文娛節目 |

| `cat2` | Meaning | `cat2` | Meaning |
|--------|---------|--------|---------|
| `inc4sc1` | Music 音樂 | `inc6sc1` | Exhibition 展覽 |
| `inc4sc2` | Chinese Opera 中國戲曲 | `inc6sc2` | Education & Extension Activity 教育及推廣活動 |
| `inc4sc3` | Dance 舞蹈 | `inc6sc3` | Omnimax Show 全天域電影 |
| `inc4sc4` | Exhibition 展覽 | `inc6sc4` | Sky Show 天象節目 |
| `inc4sc5` | Film 電影 | `inc6sc5` | Others 其他 |
| `inc4sc6` | Theatre 戲劇 | `inc6sc7` | Open Competition 公開比賽 |
| `inc4sc7` | Multi-Arts 跨媒體藝術 | `inc7sc1` | Children Programmes 兒童節目 |
| `inc4sc8` | Others 其他 | `inc7sc2` | User Education 讀者教育活動 |
| `inc4sc9` | Pop Concerts 流行音樂會 | `inc7sc3` | Exhibitions 展覽 |
| `inc4sc10` | Festivals 藝術節 | `inc7sc4` | Reading Activities 閱讀活動 |
| `inc4sc11` | Family Entertainment 合家歡節目 | `inc7sc5` | Subject Talks / Workshops 專題講座 / 工作坊 |
| `inc4sc12` | Variety Shows 綜合表演 | `inc7sc6` | Literary Activities 文學活動 |
| `inc4sc13` | Audience Building Activities 觀眾拓展活動 | `inc7sc8` | Others 其他 |
| `inc4sc14` | Workshop / Course 工作坊/課程 | `inc9sc1` | Territory-wide Carnivals 全港性節慶 |
| `inc1sc1` | Community Recreation & Sports Programme 社區康樂體育活動 | `inc9sc2` | Free Entertainment Programme 定期免費娛樂節目 |
| `inc1sc2` | Sports Promotion & Major Events 體育推廣及大型活動 | `inc9sc3` | Others 其他 |
| `inc1sc3` | Others 其他 | | |

Almost every event is `inc4`. Museum (`inc6`) and library (`inc7`) programmes appear only now
and then: one copy had over 300 library activities, another two weeks later had 6. Do not treat
the feed as a full museum or library calendar. `inc1` and `inc3` were not seen at all; for
sports programmes use `hk-facilities`.

### Finding programmes

```bash
for f in events eventDates venues; do curl -s -o /tmp/lcsd-$f.xml "https://www.lcsd.gov.hk/datagovhk/event/$f.xml"; done
python3 - <<'EOF'
import datetime, html, re
read = lambda name: open(f'/tmp/lcsd-{name}.xml', encoding='utf-8-sig').read()
def val(chunk, tag):
    m = re.search(rf'<{tag}><!\[CDATA\[(.*?)\]\]></{tag}>', chunk, re.S)
    return html.unescape(m.group(1)).strip() if m else ''

today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date()   # Hong Kong date
start = today if today.weekday() >= 5 else today + datetime.timedelta(5 - today.weekday())
want = {(start + datetime.timedelta(n)).strftime('%Y%m%d') for n in range(7 - start.weekday())}   # this weekend
place = 'hong kong cultural centre'    # part of a venue name, English or Chinese, lower case; '' for everywhere

venues = {i: val(b, 'venuee') + ' ' + val(b, 'venuec')
          for i, b in re.findall(r'<venue id="(\d+)">(.*?)</venue>', read('venues'), re.S)}
days = {}
for i, b in re.findall(r'<event id="(\d+)">(.*?)</event>', read('eventDates'), re.S):
    hit = sorted(want & set(re.findall(r'<indate><!\[CDATA\[(\d{8})\]\]></indate>', b)))
    if hit:
        days[i] = hit
for i, b in re.findall(r'<event id="(\d+)">(.*?)</event>', read('events'), re.S):
    venue = venues.get(val(b, 'venueid'), '')
    if i in days and place in venue.lower():
        print(','.join(days[i]), '|', val(b, 'titlee') or val(b, 'titlec'), '|', venue, '|',
              ' '.join(val(b, 'predateE').split()), '|', ' '.join(val(b, 'pricee').split()) or 'price not given', '|', val(b, 'urle'))
EOF
```

- For one date put a single `YYYYMMDD` string in `want`. For "next month" build the set of days
- For a category add `val(b, 'cat2') == 'inc4sc2'` (Chinese opera) and so on
- For free events test `val(b, 'pricee').lower().startswith('free')` or `cat1 == 'inc9'`
- The script matches the XML as text on purpose. Do not feed these remote files to an XML parser
- A few values contain HTML entities such as `&nbsp;` and `&amp;` inside the `CDATA`. `html.unescape` handles them
- A weekend filter returns many workshop and class rows (`inc4sc14`): they list every week
  of a term. Leave them out when the user wants a show

## URBTIX Events on Sale

One XML file per day with every event on sale through URBTIX, the ticketing system run by the LCSD.
The date is part of the file name:

```bash
D=$(TZ=Asia/Hong_Kong date +%Y%m%d)
curl -sf -o /tmp/urbtix.xml "https://fs-open-1304240968.cos.ap-hongkong.myqcloud.com/prod/gprd/URBTIX_eventBatch_$D.xml" || echo "no file for $D yet"
```

- About 0.8 MB. Download to disk and filter with a script
- **The day's file appears at 06:00 Hong Kong time.** Before that the request answers HTTP 404
  (`NoSuchKey`). Use yesterday's date then:
  `D=$(TZ=Asia/Hong_Kong date -v-1d +%Y%m%d 2>/dev/null || TZ=Asia/Hong_Kong date -d yesterday +%Y%m%d)`
- Older files stay available (one from a year earlier was still served), so a past date shows
  what was on sale that day
- The host is a cloud storage address published by the LCSD on the dataset page, not a
  `gov.hk` domain. If today's and yesterday's files both answer 404, look up the current
  address on the dataset page linked below

### Response format

```xml
<BATCH>
  <SEND_DATE>20261209</SEND_DATE>
  <SYSTEM>URBTIX</SYSTEM>
  <TOTAL>236</TOTAL>
  <EVENTS>
    <EVENT>
      <ST_DATE>20270306</ST_DATE>
      <ED_DATE>20270307</ED_DATE>
      <EVENT_CODE>HU27PA09</EVENT_CODE>
      <EVENT_EG>HKPhil: HK Phil x HKU MUSE: The Night of the Ninth</EVENT_EG>
      <EVENT_TC>香港管弦樂團：港樂 x 港大繆思樂季：貝九之夜</EVENT_TC>
      <REFERENCE_LINK>https://www.urbtix.hk/event-detail/{EVENT_ID}</REFERENCE_LINK>
      <CATEGORY>
        <MAIN_CAT><EG>Music</EG><TC>音樂</TC></MAIN_CAT>
        <SUB_CAT><EG>Western Orchestral Music</EG><TC>西樂團音樂</TC></SUB_CAT>
      </CATEGORY>
      <LOCATION>
        <VENUE_CODE>HKU</VENUE_CODE>
        <VENUE_EG>THE UNIVERSITY OF HONG KONG</VENUE_EG>
        <VENUE_TC>香港大學</VENUE_TC>
        <CITY_EG>Hong Kong, China</CITY_EG>
        <CITY_TC>中國香港</CITY_TC>
        <REGION_EG>Hong Kong Island</REGION_EG>
        <REGION_TC>香港</REGION_TC>
      </LOCATION>
      <PERFORMANCES>
        <PERFORMANCE>
          <REF_NO>66945</REF_NO>
          <PERFORMANCE_DATETIME>2027-03-06 17:00</PERFORMANCE_DATETIME>
          <TITLE_EG>HKPhil: HK Phil x HKU MUSE: The Night of the Ninth</TITLE_EG>
          <TITLE_TC>香港管弦樂團：港樂 x 港大繆思樂季：貝九之夜</TITLE_TC>
          <REMARK_EG>HK PHIL X HKU MUSE: THE NIGHT OF THE NINTH</REMARK_EG>
          <REMARK_TC>港樂 x 港大繆思樂季：貝九之夜</REMARK_TC>
          <REFERENCE_LINK>https://www.urbtix.hk/performance-detail?eventId={EVENT_ID}&amp;performanceId={REF_NO}</REFERENCE_LINK>
        </PERFORMANCE>
      </PERFORMANCES>
    </EVENT>
  </EVENTS>
</BATCH>
```

(The file is indented one element per line; the category lines are joined here to save space.)

| Element | Meaning |
|---------|---------|
| `SEND_DATE` | Date the file was made, `YYYYMMDD`. Equals the date in the file name |
| `TOTAL` | Number of `<EVENT>` elements |
| `ST_DATE` / `ED_DATE` | Event start and end date, `YYYYMMDD` |
| `EVENT_CODE` | Event code, unique in the file |
| `EVENT_EG` / `EVENT_TC` | Event name |
| `REFERENCE_LINK` (in `EVENT`) | The event's page on URBTIX |
| `MAIN_CAT` | Category, with `EG` and `TC` names: `Music` 音樂, `Chinese Opera` 中國戲曲, `Dance` 舞蹈, `Theatre` 戲劇, `Multi-Arts` 跨媒體藝術, `Festivals` 藝術節, `Pop Concerts` 流行音樂會, `Film` 電影, `Exhibition` 展覽, `Family Entertainment` 合家歡節目, `Omnimax Show` 全天域電影, `Sky Show` 天象節目, `Others` 其他 |
| `SUB_CAT` | Sub-category names, e.g. `Cantonese Opera` 粵劇, `Western Orchestral Music` 西樂團音樂, `Ballet` 芭蕾舞. An event can have **several** `SUB_CAT` elements |
| `VENUE_CODE`, `VENUE_EG` / `VENUE_TC` | Venue: `HKCC` `HONG KONG CULTURAL CENTRE` 香港文化中心, `HKCH` `HONG KONG CITY HALL` 香港大會堂, `STTH` `SHA TIN TOWN HALL` 沙田大會堂 … English names are in capitals. `-` when the event has no venue |
| `CITY_EG` / `CITY_TC` | City text. The wording has changed over time: do not match on it |
| `REGION_EG` / `REGION_TC` | `Hong Kong Island` 香港, `Kowloon` 九龍 or `New Territories` 新界 |
| `REF_NO` | Performance reference number |
| `PERFORMANCE_DATETIME` | `YYYY-MM-DD HH:MM`, Hong Kong time |
| `TITLE_EG` / `TITLE_TC` | Performance name, usually the event name |
| `REMARK_EG` / `REMARK_TC` | Not in the data dictionary. Usually a short form of the title, sometimes empty |
| `REFERENCE_LINK` (in `PERFORMANCE`) | The performance's ticket page on URBTIX |

### Edge cases

- **Filter on `PERFORMANCE_DATETIME`, not on `ST_DATE` / `ED_DATE`.** For some events the two
  dates do not match the performances listed (a pass valid all year has `ST_DATE` two years back
  and one "performance" at 23:59 on its last day)
- **Past performances of an event that is still running stay in the file.** Drop those before now
- Text is XML-escaped (`&amp;`, `&quot;`, `&apos;`), with no `CDATA`. Use `html.unescape`
- There is no price, no hall or seating information and no sold-out flag
- The data dictionary lists an `IMAGE_LINK` element. The file does not have it
- The venue is the building. For the hall, look the title up in the LCSD feed above

### Finding performances

```bash
python3 - <<'EOF'
import datetime, html, re
body = open('/tmp/urbtix.xml', encoding='utf-8-sig').read()
def val(chunk, tag):
    m = re.search(rf'<{tag}>(.*?)</{tag}>', chunk, re.S)
    return html.unescape(m.group(1)).strip() if m else ''

now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))    # Hong Kong time
first, last = now, now + datetime.timedelta(days=7)                             # the next 7 days
place = 'city hall'    # part of a venue name, English or Chinese, lower case; '' for everywhere
found = []
for e in re.findall(r'<EVENT>(.*?)</EVENT>', body, re.S):
    if place not in (val(e, 'VENUE_EG') + ' ' + val(e, 'VENUE_TC')).lower():
        continue
    for p in re.findall(r'<PERFORMANCE>(.*?)</PERFORMANCE>', e, re.S):
        when = val(p, 'PERFORMANCE_DATETIME')
        if first.strftime('%Y-%m-%d %H:%M') <= when <= last.strftime('%Y-%m-%d %H:%M'):
            # val(e, 'EG') is the first <EG> in the event: the main category
            found.append((when, val(e, 'EVENT_EG'), val(e, 'VENUE_EG'), val(e, 'EG'), val(p, 'REFERENCE_LINK')))
for row in sorted(found):
    print(*row, sep=' | ')
EOF
```

## Presentation Guidelines

- Give title, date and time, venue, price (LCSD feed only) and a link. Sort by date
- From the LCSD feed show `predateE` / `predateC` as written; do not turn it into a time yourself
- Say "price not given" when `pricee` is empty. Only say free when the text says so
- Say which source the answer comes from, and that seat availability is not in the data:
  the user must check the ticketing page
- For Chinese output use `titlec`, `venuec`, `predateC`, `pricec` (LCSD) or the `_TC` fields (URBTIX)
- Use 🎵 music, 🎭 theatre and Chinese opera, 💃 dance, 🎬 film, 🖼️ exhibition
- These feeds do not cover concerts at commercial venues or anything sold only through other
  ticketing agents. Say so when the user asks about an event you cannot find
- For LCSD sports classes and court booking use `hk-facilities`

Source: Leisure and Cultural Services Department. Specifications:
[Cultural Programmes](https://www.lcsd.gov.hk/datagovhk/event/data_dictionary.pdf),
[Events on Sale through URBTIX](https://www.lcsd.gov.hk/datagovhk/event/urbtix_event_data_dictionary.pdf).
Dataset pages: [Cultural Programmes](https://data.gov.hk/en-data/dataset/hk-lcsd-event-event-cultural),
[Events on Sale through URBTIX](https://data.gov.hk/en-data/dataset/hk-lcsd-event-urbtix-event).
