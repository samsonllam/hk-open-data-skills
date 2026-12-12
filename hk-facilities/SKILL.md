---
name: hk-facilities
description: Find Hong Kong public sports and leisure facilities run by the Leisure and Cultural Services Department (LCSD), check which courts and pitches still have free sessions in the SmartPLAY booking system, and search LCSD recreation and sports programmes. Use when the user asks about sports centres, fitness rooms, swimming pools, beaches, sports grounds, tennis or basketball courts, soccer pitches, barbecue sites or other public recreational venues in Hong Kong, including where they are, opening hours and phone numbers; whether a badminton, basketball, volleyball or tennis court or a turf soccer pitch can still be booked today or in the next 7 days (訂場 / 羽毛球場 / 籃球場 / 網球場 / 足球場 / 有冇場); about LCSD classes and activities with fee, quota, places left and enrolment dates (康體活動 / 興趣班 / 太極班 / 游泳班 / 報名 / 抽籤); how clean the water is at a beach, from the Environmental Protection Department's grading (泳灘水質 / 邊個沙灘水質好); or whether a public library has a free computer workstation (圖書館電腦 / 上網電腦有冇位).
license: MIT
---

# HK Facilities Skill

LCSD (康樂及文化事務署) public sports and leisure facilities. No API key needed. Five kinds of data:

- **Where the facilities are**: one file per facility type (below)
- **Which sessions are still free to book**: [Booking Availability](#booking-availability-smartplay)
  (badminton, basketball, volleyball, tennis and turf soccer pitches only)
- **Classes and activities**: [Recreation and Sports Programmes](#recreation-and-sports-programmes)
- **How clean the water is at a beach**: [Beach Water Quality](#beach-water-quality-泳灘水質)
- **Free computers at public libraries**: [Library Computers](#library-computers-圖書館電腦)

## Datasets

Each facility type is a separate JSON file:

```
https://www.lcsd.gov.hk/datagovhk/facility/facility-{CODE}.json
```

| Code | Facility type | Format |
|------|---------------|--------|
| `sc` | Sports centres 體育館 | list |
| `fitrm` | Fitness rooms 健身室 | list |
| `sg` | Sports grounds 運動場 | list |
| `tc` | Tennis courts 網球場 | list |
| `bkbc` | Basketball courts 籃球場 | list |
| `bmtc` | Badminton courts (outdoor) 羽毛球場 | list |
| `sp11atp`, `sp7atp` | Soccer pitches, artificial turf (11 / 7-a-side) | list |
| `sp11ntp`, `sp7ntp` | Soccer pitches, natural turf (11 / 7-a-side) | list |
| `bbqs` | Barbecue sites 燒烤場 | list |
| `ctg` | Cycling tracks and grounds 單車徑 | list |
| `dgpg` | Dog gardens / pet gardens 寵物公園 | list |
| `swimming-pools` | Swimming pools 游泳池 | GeoJSON |
| `beaches` | Beaches 泳灘 | GeoJSON |
| `hc` | Holiday camps 度假營 | GeoJSON |
| `wsc` | Water sports centres 水上活動中心 | GeoJSON |

`sc` here means **s**ports **c**entres and `tc` means **t**ennis **c**ourts. They are not
language codes: every file contains both English and Chinese.

More types (skateparks, roller skating rinks, bowling greens, archery ranges and others) are listed
under "Leisure and Cultural Services Department" on [DATA.GOV.HK](https://data.gov.hk/en-datasets/provider/hk-lcsd).

## Response Format: list datasets

```bash
curl -s "https://www.lcsd.gov.hk/datagovhk/facility/facility-sc.json"
```

```json
[
  {
    "District_en": "Kowloon City",
    "District_cn": "九龍城區",
    "Name_en": "Fat Kwong Street Sports Centre",
    "Name_cn": "佛光街體育館",
    "Address_en": "1 Fat Kwong Street, Ho Man Tin, Kowloon.",
    "Address_cn": "九龍何文田佛光街1號",
    "Facilities_en": "Arena, Table Tennis Table, Badminton Court...",
    "Facilities_cn": "主場、乒乓球枱、羽毛球場...",
    "Ancillary_facilities_en": "Changing Room, Locker...",
    "Opening_hours_en": "7:00a.m. - 11:00p.m.",
    "Maintenance_day_en": "...",
    "Phone": "2762 4506",
    "Remarks_en": "...",
    "Longitude": "114-10-52",
    "Latitude": "22-18-53"
  }
]
```

**Fields shared by every list dataset**:
- `District_en` / `District_cn` — District name
- `Name_en` / `Name_cn` — Facility name
- `Address_en` / `Address_cn` — Full address
- `Phone` — Contact number
- `Longitude` / `Latitude` — Degrees-minutes-seconds strings (`"114-10-52"` = 114°10'52"E).
  Convert with `deg + min/60 + sec/3600`.

**Fields that vary by dataset** — check they exist before using them:
- `Facilities_en` / `Facilities_cn` — Main facilities (comma-separated)
- `Ancillary_facilities_en` / `Ancillary_facilities_cn` — Changing rooms, lockers, parking
- `Opening_hours_en` / `Opening_hours_cn`
- `Maintenance_day_en` / `Maintenance_day_cn` — Regular closing day
- `Court_no_en` / `Court_no_cn` — Number of courts (court and pitch datasets)
- `Remarks_en` / `Remarks_cn`, `Photo_1`…`Photo_3`

A few datasets use the suffix `_b5` instead of `_cn` for some Chinese fields
(e.g. `Court_no_b5` in `tc`, `Facilities_b5` in `bbqs`).

## Response Format: GeoJSON datasets

```bash
curl -s "https://www.lcsd.gov.hk/datagovhk/facility/facility-swimming-pools.json"
```

A GeoJSON `FeatureCollection`. Each feature has `geometry.coordinates` as
`[longitude, latitude]` in decimal degrees, and `properties`:

- `NAME_EN` / `NAME_TC` — Facility name
- `ADDRESS_EN` / `ADDRESS_TC` — Address
- `SEARCH01_EN` / `SEARCH01_TC` — District (e.g. `"TAI PO"`)
- `LATITUDE` / `LONGITUDE` — Decimal degrees (WGS84)
- `NORTHING` / `EASTING` — HK 1980 Grid
- `LASTUPDATE`

These files do not carry opening hours or phone numbers.

## Searching

Every file returns the whole dataset. Filter client-side:

```bash
curl -s "https://www.lcsd.gov.hk/datagovhk/facility/facility-sc.json" | python3 -c "
import sys, json
facilities = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
district = 'Wan Chai'
for f in facilities:
    if district.lower() in f['District_en'].lower():
        print(f['Name_en'])
        print('  ', f['Address_en'])
        print('  ', f['Phone'], '|', f.get('Opening_hours_en', ''))
"
```

## Booking Availability (SmartPLAY)

SmartPLAY is LCSD's booking system. Five files list every bookable session of **today and the
next 7 days** at every venue, with the number of courts or pitches still free.

```
https://data.smartplay.lcsd.gov.hk/rest/cms/api/v1/publ/contents/open-data/{DATASET}/file
```

| `{DATASET}` | Facility | `Facility_Type_Name_EN` values (and `Facility_Type_Name_TC`) | Session length |
|-------------|----------|------------------------------------------------------------|----------------|
| `badminton` | Badminton courts 羽毛球場 | `Badminton Court (A/C)(Urban)` 羽毛球場 (空調)(市區), `Badminton Court (Urban)` 羽毛球場 (市區), `Badminton Court (NT)` 羽毛球場 (新界區) | 1 hour |
| `basketball` | Basketball courts 籃球場 | `Basketball Court (A/C)(Urban)` 籃球場 (空調)(市區), `Basketball Court (Urban)` 籃球場 (市區), `Basketball Court (NT)` 籃球場 (新界區) | 1 hour |
| `volleyball` | Volleyball courts 排球場 | `Volleyball Court (A/C)(Urban)` 排球場 (空調)(市區), `Volleyball Court (Urban)` 排球場 (市區), `Volleyball Court (NT)` 排球場 (新界區) | 1 hour |
| `tennis` | Tennis courts 網球場 | `Tennis Court (Urban)` 網球場 (市區), `Tennis Court (NT)` 網球場 (新界區), `Indoor Tennis Court` 室內網球場, `VP Centre Court` 網球主場, `Tennis Practice Court` 網球練習場 | 1 hour; practice courts 30 minutes |
| `turf-soccer-pitch` | Turf soccer pitches 草地足球場 | `Soccer Pitch - Grass` 標準足球場, `Soccer Pitch - Art. Turf` 人造草地足球場, `Min. Soccer Pitch - Grass` 小型足球場, `Min. Soccer Pitch - Art. Turf` 小型人造草地足球場 | 90 minutes |

These five are the only facility types offered as availability data. Squash, table tennis,
fitness rooms, hard-surface pitches and the rest are not: say so and point the user to SmartPLAY.

### How to call it

**Each file is 3 to 9 MB**: the whole territory for 8 days in one JSON array, not sorted by
date or venue. There is no filter parameter, the `Range` header is ignored and the body is not
compressed. Never read a file into the conversation. Download it once to disk and filter it
with a script:

```bash
DATASET=badminton
curl -s -o /tmp/smartplay-$DATASET.json "https://data.smartplay.lcsd.gov.hk/rest/cms/api/v1/publ/contents/open-data/$DATASET/file"
python3 - /tmp/smartplay-$DATASET.json <<'EOF'
import datetime, json, sys
raw = open(sys.argv[1], 'rb').read().decode('utf-8-sig')
if not raw.lstrip().startswith('['):
    sys.exit('Not JSON: the host blocked this call. Wait before trying again.')
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))   # Hong Kong time
today, clock = now.strftime('%Y-%m-%d'), now.strftime('%H:%M')
want_date = (now + datetime.timedelta(days=1)).strftime('%Y-%m-%d')            # tomorrow
place = 'sha tin'    # part of a district or venue name, English or Chinese, lower case
found = []
for r in json.loads(raw):
    if r['Available_Date'] != want_date or int(r['Available_Courts']) < 1:
        continue
    if r['Available_Date'] == today and r['Session_Start_Time'] <= clock:
        continue     # already started
    names = ' '.join(r[k] for k in ('District_Name_EN', 'District_Name_TC', 'Venue_Name_EN', 'Venue_Name_TC'))
    if place in names.lower():
        found.append((r['Venue_Name_EN'].strip(), r['Session_Start_Time'], r['Session_End_Time'],
                      r['Available_Courts'], r['Facility_Type_Name_EN'], r['Facility_Location_Name_EN'].strip()))
for row in sorted(found):
    print(*row, sep=' | ')
EOF
```

**The host is rate limited.** It sits behind a firewall that has answered HTTP 405 with an HTML
page after four calls about one second apart. Calls 20 seconds apart were all served. So:

- Download each file **once** per question and reuse the copy on disk for follow-up questions
  in the next few minutes. The catalogue gives the update frequency as every 5 minutes
- Wait **at least 10 seconds** before calling this host again (another sport, or the
  programmes file below). If the user wants several sports, fetch them one at a time
- A blocked call returns HTML, not a body starting with `[`. Do not retry at once: wait a
  minute or more, and tell the user if it still fails

### Response format

```json
[
  {
    "District_Name_EN": "Wan Chai ",
    "District_Name_TC": "灣仔區 ",
    "Venue_Name_EN": "Harbour Road Sports Centre",
    "Venue_Name_TC": "港灣道體育館",
    "Venue_Address_EN": "27 Harbour Road, HK",
    "Venue_Address_TC": "香港港灣道27號",
    "Venue_Phone_No.": "28279684",
    "Venue_Longitude": "114.17678702",
    "Venue_Latitude": "22.28121865",
    "Facility_Type_Name_EN": "Badminton Court (A/C)(Urban)",
    "Facility_Type_Name_TC": "羽毛球場 (空調)(市區)",
    "Facility_Location_Name_EN": "Arena",
    "Facility_Location_Name_TC": "主場",
    "Available_Date": "2026-12-12",
    "Session_Start_Time": "16:00",
    "Session_End_Time": "17:00",
    "Available_Courts": "4"
  }
]
```

One row per venue, facility type, facility location, date and session. **Every value is a string.**

- `District_Name_EN` / `District_Name_TC` — one of the 18 districts (`Sha Tin` / `沙田區`,
  `Central & Western` / `中西區`, `Yau Tsim Mong` / `油尖旺區` …)
- `Venue_Name_EN` / `Venue_Name_TC`, `Venue_Address_EN` / `Venue_Address_TC` — venue and address
- `Venue_Phone_No.` — the key ends with a full stop. Formats vary: `28279684`, `2347 0384`,
  two numbers joined with `/`
- `Venue_Longitude` / `Venue_Latitude` — decimal degrees. The data dictionary does not name the datum
- `Facility_Type_Name_EN` / `Facility_Type_Name_TC` — see the table above
- `Facility_Location_Name_EN` / `Facility_Location_Name_TC` — which part of the venue, e.g.
  `Arena` 主場, `Arena (Centre 1)` 主場 (一號館), `Secondary Hall (G/F)` 副場 (地下),
  `Tennis Court` 網球場, `Art Turf - Min` 人造草 - 小型足球場
- `Available_Date` — `YYYY-MM-DD`, Hong Kong date
- `Session_Start_Time` / `Session_End_Time` — `HH:MM`, 24-hour, Hong Kong time. Sessions seen
  run between 07:00 and 23:00
- `Available_Courts` — number of courts (or pitches) still free for that session, e.g. `"4"`

### Edge cases

- **Most rows are `"0"`.** Always filter on `int(r['Available_Courts']) > 0`
- **Today's past sessions stay in the file** with their last count (a 07:00 session still
  showed free courts at 17:00). Drop today's rows whose start time has passed
- **No update time anywhere**: not in the records and not in the HTTP headers. Say the
  figures are "as downloaded just now", and that a court can be taken at any moment
- **On the last date in the file almost every session showed free courts** when checked. The
  data does not say when booking for a date opens, so do not describe that day as quiet
- **Trailing spaces** in district names (`"Wan Chai "`, `"Wong Tai Sin "`, `"元朗區 "`), some
  venue names and facility locations. Use `.strip()` or a substring match, never `==` on the raw value
- **Venue names carry notes**: `Fu Shin Sports Centre (Non-air-conditioned in Arena)`,
  `Tsuen Wan Sports Centre (adjacent to Tsuen Wan West Station)`. Match on part of the name
- **A venue can have several rows for one session**: one per facility location (Boundary Street
  Sports Centre has `Arena (Centre 1)` and `Arena (Centre 2)`) or facility type (Victoria Park has
  `Tennis Court (Urban)` and `VP Centre Court`). Show them separately or add them up
- **A few venues have no `Venue_Longitude` / `Venue_Latitude` keys** (seen in the tennis and
  turf pitch files). Use `r.get(...)`
- The file says nothing about fees, who may book, or lighting. It cannot make a booking:
  that is done on the SmartPLAY website or app

## Recreation and Sports Programmes

LCSD's community recreation and sports programmes 社區康樂體育活動 (training courses, fun days,
elderly schemes, water sports, hiking …) with fee, quota, places left and enrolment dates.
Same host as the booking files, so **the same rules apply**: one download, 10 seconds or more
between calls, filter on disk.

```bash
DATASET=activity-prog
curl -s -o /tmp/smartplay-$DATASET.json "https://data.smartplay.lcsd.gov.hk/rest/cms/api/v1/publ/contents/open-data/$DATASET/file"
```

**About 11 MB**, several thousand programmes in one JSON array, no filter parameter. The
catalogue gives the update frequency as every 10 minutes, and says each month's programmes are
added on the 15th of the month one and a half months earlier (July's on 15 May).

### Response format

```json
{
  "ACTIVITY_NO": "KWT260084TCI",
  "TC_PGM_NAME": "太極訓練班",
  "EN_PGM_NAME": "Tai Chi Training Course",
  "TC_ACT_TYPE_NAME": "太極",
  "EN_ACT_TYPE_NAME": "Tai Chi",
  "TC_DISTRICT": "葵青區",
  "EN_DISTRICT": "Kwai Tsing",
  "PGM_START_DATE": "2026-09-15",
  "PGM_END_DATE": "2027-01-09",
  "TC_DAY": "逢星期二,四,六",
  "EN_DAY": "Tue,Thu,Sat",
  "PGM_START_TIME": "08:00",
  "PGM_END_TIME": "09:00",
  "TC_VENUE": "青衣公園",
  "EN_VENUE": "Tsing Yi Park",
  "TC_TARGET_GRP": "一般人士",
  "EN_TARGET_GRP": "General",
  "MIN_AGE": 6,
  "MAX_AGE": 199,
  "FEE": 60.0,
  "QUOTA": 40,
  "PLACES_LEFT": 0,
  "PLACES_LEFT_REL_TMR": 0,
  "ENROL_METHOD": "BALLOT",
  "ENROL_START_DATE": "2026-08-01",
  "ENROL_END_DATE": "2026-08-07",
  "BALLOT_START_DATE": "2026-08-16",
  "BALLOT_END_DATE": "2026-08-18",
  "OPEN_ENROL_START_DATE": "2026-08-25",
  "OPEN_ENROL_END_DATE": "2026-10-24",
  "TC_NOTES": null,
  "EN_NOTES": null,
  "TC_URL": "https://www.smartplay.lcsd.gov.hk/programme/detail?activityNo={ACTIVITY_NO}&&lang=tc",
  "SC_URL": "(the same with lang=sc)",
  "EN_URL": "(the same with lang=en)"
}
```

Unlike the booking files, numbers here are real JSON numbers. In the three links
`{ACTIVITY_NO}` is the row's own activity number.

| Field | Meaning |
|-------|---------|
| `ACTIVITY_NO` | Activity number, unique. District or section code, two-digit financial year, sequence number, activity type code |
| `EN_PGM_NAME` / `TC_PGM_NAME` | Programme name. May have trailing spaces |
| `EN_ACT_TYPE_NAME` / `TC_ACT_TYPE_NAME` | Activity type: `Tai Chi` 太極, `Swimming` 游泳, `Badminton` 羽毛球, `Fitness (Multi-gym)` 器械健體, `Aerobic Dance` 健體舞, `Yoga` 瑜伽, `Hiking` 遠足, `Canoeing` 獨木舟 and many more |
| `EN_DISTRICT` / `TC_DISTRICT` | The organising district **or section**: the 18 districts (`Kwai Tsing` 葵青區) and also units such as `Tai Mei Tuk Water Sports Centre` 大美督水上活動中心 or `Zoological & Horticultural Education Unit` 動物及園藝教育組 |
| `PGM_START_DATE` / `PGM_END_DATE` | First and last day of the programme, `YYYY-MM-DD` |
| `EN_DAY` / `TC_DAY` | Days of the week as text: `Tue,Thu,Sat` / `逢星期二,四,六`. May carry exceptions: `Wed,Fri (Exclude 25 Dec 2026,01 Jan 2027)` |
| `PGM_START_TIME` / `PGM_END_TIME` | `HH:MM`, 24-hour, Hong Kong time |
| `EN_VENUE` / `TC_VENUE` | Venue name. No address or coordinates |
| `EN_TARGET_GRP` / `TC_TARGET_GRP` | Who it is for: `General` 一般人士, `Elderly` 長者, `Persons with Disabilities` 殘疾人士, `Persons with Visual Impairment` 視障人士 … Several groups can be joined with commas |
| `MIN_AGE` / `MAX_AGE` | Age range. `MAX_AGE` is `199` on most rows; the data dictionary does not explain that value. Show it as "no upper age limit given", never as an age |
| `FEE` | Fee in HK dollars, a decimal number. `0.0` is free |
| `QUOTA` | Number of places |
| `PLACES_LEFT` | "Places left as at now". See the first edge case below |
| `PLACES_LEFT_REL_TMR` | Places that will be released at 08:30 tomorrow |
| `ENROL_METHOD` | `BALLOT` 抽籤, `FCFS` first-come-first-served 先到先得, or `WALKIN` walk-in 即場報名 |
| `ENROL_START_DATE` / `ENROL_END_DATE` | Period for submitting a ballot application |
| `BALLOT_START_DATE` / `BALLOT_END_DATE` | Start and end date of the ballot |
| `OPEN_ENROL_START_DATE` / `OPEN_ENROL_END_DATE` | Period when the remaining places are offered first-come-first-served |
| `EN_NOTES` / `TC_NOTES` | `null` or a **list** of strings (what to bring, bad weather arrangements, enquiry phone). The list can itself hold `null`, as in `[null]`: skip those items |
| `EN_URL` / `TC_URL` / `SC_URL` | The programme's page on SmartPLAY, where enrolment is done |

### Which dates are filled

| `ENROL_METHOD` | Filled | `null` |
|----------------|--------|--------|
| `BALLOT` | all six dates (a few rows lack `OPEN_ENROL_END_DATE`) | |
| `FCFS` | `ENROL_START_DATE`, `ENROL_END_DATE` | the ballot and open enrolment dates |
| `WALKIN` | | all six: there is no enrolment, people turn up at the venue |

For `FCFS` rows the data dictionary still describes the two `ENROL_` dates as the ballot
application period. Treat them as the enrolment period and send the user to `EN_URL` to confirm.

### Edge cases

- **`PLACES_LEFT` equals `QUOTA` until the ballot is over.** For a `BALLOT` programme the
  figure only starts to fall on `OPEN_ENROL_START_DATE`. Before that it does not mean a place
  can be taken now: say "ballot application open until …" or "ballot in progress" instead
- **The file is not only upcoming programmes.** It holds programmes that have already ended or
  are half way through. Filter on `PGM_START_DATE` / `PGM_END_DATE` and on the enrolment dates
- A few rows have an `OPEN_ENROL_END_DATE` earlier than `OPEN_ENROL_START_DATE` (data entry
  errors). Do not assume the dates are in order
- Dates compare correctly as strings (`YYYY-MM-DD`). Many are `null`: test before comparing
- `EN_DISTRICT` is not always a district, so a district filter misses the water sports
  centres' programmes. Search `EN_VENUE` too when the user names a place
- No update time in the records. Places can go between your download and the user's enrolment

### Finding programmes

```bash
python3 - /tmp/smartplay-activity-prog.json <<'EOF'
import datetime, json, sys
raw = open(sys.argv[1], 'rb').read().decode('utf-8-sig')
if not raw.lstrip().startswith('['):
    sys.exit('Not JSON: the host blocked this call. Wait before trying again.')
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d')
place, keyword = 'kwai tsing', 'tai chi'      # lower case, English or Chinese; '' matches everything

def status(r):
    """What the user can do today, or None when enrolment is over or the programme is full."""
    method, left = r['ENROL_METHOD'], r['PLACES_LEFT']
    if method == 'WALKIN':
        return 'walk-in, no enrolment' if r['PGM_END_DATE'] >= today else None
    if today < r['ENROL_START_DATE']:
        return ('ballot application' if method == 'BALLOT' else 'enrolment') + ' opens ' + r['ENROL_START_DATE']
    if today <= r['ENROL_END_DATE']:
        if method == 'BALLOT':
            return 'ballot application open until ' + r['ENROL_END_DATE']
        return f"{left} places left, enrol by {r['ENROL_END_DATE']}" if left > 0 else None
    if method == 'BALLOT' and r['OPEN_ENROL_START_DATE']:
        if today < r['OPEN_ENROL_START_DATE']:
            return 'ballot in progress, remaining places offered from ' + r['OPEN_ENROL_START_DATE']
        if today <= (r['OPEN_ENROL_END_DATE'] or r['PGM_START_DATE']) and left > 0:
            return f"{left} places left, first come first served"
    return None

for r in json.loads(raw):
    what = ' '.join((r['EN_PGM_NAME'], r['TC_PGM_NAME'], r['EN_ACT_TYPE_NAME'], r['TC_ACT_TYPE_NAME'])).lower()
    where = ' '.join((r['EN_DISTRICT'], r['TC_DISTRICT'], r['EN_VENUE'], r['TC_VENUE'])).lower()
    state = status(r)
    if state and keyword in what and place in where:
        fee = 'free' if r['FEE'] == 0 else f"${r['FEE']:g}"
        print(r['ACTIVITY_NO'], '|', r['EN_PGM_NAME'].strip(), '|', r['EN_VENUE'].strip(), '|',
              r['PGM_START_DATE'], 'to', r['PGM_END_DATE'], r['EN_DAY'], r['PGM_START_TIME'] + '-' + r['PGM_END_TIME'],
              '|', fee, '| age from', r['MIN_AGE'], '|', state)
EOF
```

## Beach Water Quality 泳灘水質

The Environmental Protection Department (EPD 環境保護署) grades each beach from the E. coli level in
its water. One small RSS feed per language (`en`, `tc` or `sc` in the path) holds every graded beach:

```bash
curl -s "https://cd.epic.epd.gov.hk/beachpsi/en/beach2.rss" | python3 -c "
import re, sys
body = sys.stdin.buffer.read().decode('utf-8-sig')
if '<rss' not in body:
    sys.exit('Not the feed: ' + body[:80])
print('feed built', re.search(r'<pubDate>(.*?)</pubDate>', body).group(1), 'Hong Kong time')
for name, rating in re.findall(r'<item>\s*<title>(.*?)(?: water quality was rated as |的水質被評為|的水质被评为)(.*?)</title>', body):
    grade = re.search(r'Grade (\d)|([一二三四])[級级]', rating)
    print((grade.group(1) or ' 一二三四'.index(grade.group(2))) if grade else '-', '|', rating, '|', name.strip())
"
```

- **The grade is only in the item title**: `Casam Beach water quality was rated as Good(Grade 1)`,
  in Chinese `更生灣泳灘的水質被評為良好(一級)`. The ratings are `Good(Grade 1)` 良好(一級), `Fair(Grade 2)`
  一般(二級), `Poor(Grade 3)` 欠佳(三級) and `Very Poor(Grade 4)` 極差(四級). EPD advises swimmers to avoid
  Grade 4 beaches until the water improves. One archived title had no number: `Good(Not graded in winter months)`
- **`pubDate` is not a sampling date.** It is when the feed was last rebuilt, the same on every
  item, in Hong Kong time with no zone (`Fri, 11 Dec 2026 14:41:07`). Results are generally posted
  within 48 hours of sampling. Say "latest grading" and give that time, not "today's"
- **The list is short outside the bathing season**: in 2026 it held 40 beaches from April to October,
  about 10 in March and November and 6 from December to February. A beach not in the feed has no grade
- **Water quality only.** Neither this feed nor the `beaches` file above says whether a beach is
  open, has lifeguards, flies a red flag or has a shark net
- English names can end with a space. After `.strip()` they equal `NAME_EN` in the `beaches` file
  (Chinese names equal `NAME_TC`), except Discovery Bay Tai Pak Beach, which that file lacks

For 邊個沙灘水質好 list the Grade 1 beaches. Beach codes, coordinates, seasons, error pages: [references/beach-water-quality.md](references/beach-water-quality.md).

## Library Computers 圖書館電腦

Free computer workstations at Hong Kong Public Libraries (香港公共圖書館), by one-hour session:

```bash
curl -s "https://sls.hkpl.gov.hk/api/cfm-admin-service/open-api/library/selectLibraryPageInfoForPSI?language=en-US&sizePerPage=9999"
```

A JSON array, one object per library: `{ libraryCode, libraryDisplayName, district, address, telephone, email, isOpen, lastUpdateDate, sessionList: [ { sessionStart, sessionEnd, workstationGroup: [ { groupId, groupName, availableWktNumber } ] } ] }`

- **Send `sizePerPage=9999`.** Without it only the first 30 libraries come back, and nothing says
  that more exist. Add `&libraryCode={CODE}` for one library (`HKCL` is the Hong Kong Central Library)
- `language` is exactly `en-US`, `zh-HK` (the default) or `zh-CN`. Any other value (`en`, `tc`) returns `null` names
- `sessionList` holds **at most two one-hour sessions of today**: the current one and the next while
  the library is open (`isOpen`); from midnight until it opens, the day's first two, with `isOpen`
  `false`; `[]` after the last session (every real library from 22:00 to midnight on a Saturday)
- `availableWktNumber` — workstations not yet taken in that group for that session (`0` occurs).
  A group is an area or kind of workstation (`G/F Children's Library`, `1/F Multimedia Library`):
  give the count with its group name, since not every group is an internet computer. `workstationGroup` can be `[]`
- Times are `YYYY-MM-DD hh:mm:ss`, Hong Kong time, no zone. `lastUpdateDate` is when the answer was
  built; the same answer is served for 10 minutes
- **An open library was not seen.** The calls were made on a Saturday night and just after midnight,
  and the DATA.GOV.HK archive keeps no copies: the daytime behaviour is from the specification
- Skip `MKL` (`Mock Library` 模擬圖書館), a test entry that reports open at night with empty groups
- A library that is not in the response has no data here, which is not the same as no computers.
  Parameters, error answers and untidy values: [references/library-computers.md](references/library-computers.md)

## Tips

- Pick the dataset from what the user asks for: "gym" → `fitrm`, "swimming" → `swimming-pools`
- A sports centre's `Facilities_en` lists what is inside it (badminton, squash, dance room…),
  so `sc` also answers "where can I play badminton indoors"
- Filter by district name first, then by keywords in the facilities text
- The `facility-{CODE}.json` files carry no availability. "Is there a court free" (有冇場) is a
  [Booking Availability](#booking-availability-smartplay) question, and only for the five
  facility types listed there. Booking itself is done on SmartPLAY
- "Any class I can join" (興趣班 / 康體活動) is a
  [Recreation and Sports Programmes](#recreation-and-sports-programmes) question
- For availability give venue, date, session time and number of free courts, sorted by time,
  and say when you downloaded the data
- For programmes give name, venue, dates, days and time, fee, age range, the enrolment
  status and the `EN_URL` / `TC_URL` link
- Combine with hk-geodata to find the facilities nearest to a place
- Use 🏊 🏸 🏋️ ⚽ 🎾 emoji based on facility type

Source: Leisure and Cultural Services Department. Specifications:
[available sessions of badminton courts](https://www.lcsd.gov.hk/datagovhk/facility/facility-bmtcvenue_data_dictionary.pdf)
(the [basketball](https://www.lcsd.gov.hk/datagovhk/facility/facility-bkbcvenue_data_dictionary.pdf),
[volleyball](https://www.lcsd.gov.hk/datagovhk/facility/facility-vbcvenue_data_dictionary.pdf),
[tennis](https://www.lcsd.gov.hk/datagovhk/facility/facility-tcvenue_data_dictionary.pdf) and
[turf soccer pitch](https://www.lcsd.gov.hk/datagovhk/facility/facility-tsp_data_dictionary.pdf)
files use the same fields),
[community recreation and sports programmes](https://www.lcsd.gov.hk/datagovhk/prog/smartplay_prog_data_dictionary.pdf).
Dataset pages: [badminton sessions](https://data.gov.hk/en-data/dataset/hk-lcsd-facility-facility-bmtcvenue),
[programmes](https://data.gov.hk/en-data/dataset/hk-lcsd-prog-smartplay-prog).
Environmental Protection Department: [beach water quality grading feed](https://cd.epic.epd.gov.hk/beachpsi/beach_water_quality_grading_rss_data_dictionary_en.pdf). Library computers: [data specification](https://www.hkpl.gov.hk/en/common/others/gov-data/data-dictionaries/Data_Dictionary_for_AOC_EN_v1.0.pdf).
