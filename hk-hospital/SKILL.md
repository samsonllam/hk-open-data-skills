---
name: hk-hospital
description: Query real-time A&E (Accident & Emergency) waiting times at Hong Kong public hospitals from the Hospital Authority, the address and coordinates of every public hospital, how long new cases wait for a first public specialist outpatient appointment, and the sessions of its family medicine clinics (formerly general out-patient clinics). Use when the user asks about emergency room wait times, which hospital has the shortest queue, A&E waiting times (急症室輪候時間), the nearest A&E or public hospital, a public hospital's address, how many weeks a new referral waits for a public specialist such as orthopaedics, eye, ENT, medicine, surgery, gynaecology, paediatrics or psychiatry (專科門診輪候 / 專科新症要排幾耐 / 骨科、眼科排期), or which public general out-patient clinic opens in the evening, on Sundays or public holidays (普通科門診 / 家庭醫學診所 / 街症 / 夜診). Covers all 18 public hospitals with A&E services; specialist figures are by cluster for the past 12 months, not a live queue; clinic quota is a four-week average, not places available.
license: MIT
---

# HK Hospital A&E Wait Times

Query real-time emergency department waiting times from the Hospital Authority (醫管局), its
quarterly statistics on the wait for a first specialist outpatient appointment, and its weekly
list of family medicine clinics (普通科門診) with their sessions and average quota. No API key needed.

**If the user describes a life-threatening emergency, tell them to call 999 first.**
Waiting times are estimates and are not medical advice.

## API Endpoints

```bash
# English
curl -s "https://www.ha.org.hk/opendata/aed/aedwtdata2-en.json"
# 繁體中文
curl -s "https://www.ha.org.hk/opendata/aed/aedwtdata2-tc.json"
# 简体中文
curl -s "https://www.ha.org.hk/opendata/aed/aedwtdata2-sc.json"
```

## Response Format

```json
{
  "waitTime": [
    {
      "hospName": "Alice Ho Miu Ling Nethersole Hospital",
      "t1wt": "0 minute",
      "manageT1case": "N",
      "t2wt": "less than 15 minutes",
      "manageT2case": "N",
      "t3p50": "18 minutes",
      "t3p95": "54 minutes",
      "t45p50": "1.5 hours",
      "t45p95": "4 hours"
    }
  ],
  "updateTime": "6/12/2026 12:15AM"
}
```

Every value is a text string, not a number.

**Fields**:
- `hospName` — Hospital name
- `t1wt` — Triage category I (危殆 Critical) waiting time
- `t2wt` — Triage category II (危急 Emergency) waiting time
- `t3p50` / `t3p95` — Category III (緊急 Urgent): half of waiting patients are seen within `t3p50`,
  most (95%) within `t3p95`. In minutes
- `t45p50` / `t45p95` — Categories IV & V (次緊急 Semi-urgent / 非緊急 Non-urgent): same meaning,
  in hours, rounded up to the nearest 0.5 hour
- `manageT1case` / `manageT2case` — Whether the department is **currently handling** a category I / II
  case: `Y`, `N` or `N/A`. A `Y` means staff are busy with critical patients, so lower categories may wait longer
- `updateTime` — Last update, in Hong Kong time. The format depends on the language file (see below)

**The three language files differ in their text values.** The shape is the same, the strings are not:

| | `en` | `tc` | `sc` |
|---|---|---|---|
| `updateTime` | `15/12/2026 1:45AM` (`D/M/YYYY h:mmAM/PM`) | `2026年12月15日 上午12時00分` | `2026年12月15日 上午1时45分` |
| `manageT1case` / `manageT2case` | `Y` / `N` / `N/A` | `是` / `否` / `不適用` | `是` / `否` / `不适用` |
| Time units | `minute(s)`, `hour(s)` (`1 hour`, `1.5 hours`) | `分鐘`, `小時` | `分钟`, `小时` |
| Under 15 minutes | `less than 15 minutes` | `少於 15 分鐘` | `少于 15 分钟` |
| Special value | `Managing multiple resuscitation cases` | `多名病人正在搶救中` | `多名病人正在抢救中` |

`updateTime` is not zero-padded in English and a Chinese one has the 上午 / 下午 (am / pm) marker in front
of the hour, so do not parse it with one fixed pattern. If in doubt, show it as the file gives it.

**Special value**: `t1wt` and `t2wt` can be the "managing multiple resuscitation cases" text
instead of a time (with `manageT1case` / `manageT2case` set to `N/A` / `不適用`). Report it as-is and warn
that waits at that hospital will be long. The other columns (`t3p50` and so on) still hold normal times.

## Parsing Wait Times

```python
import re

def to_minutes(text):
    """'18 minutes' / '18 分鐘' -> 18, '1.5 hours' / '2 小時' -> 90 / 120,
    'less than 15 minutes' / '少於 15 分鐘' -> 15, otherwise None."""
    m = re.search(r'([\d.]+)\s*(minute|hour|分鐘|分钟|小時|小时)', text)
    if not m:
        return None
    return float(m.group(1)) * (60 if m.group(2) in ('hour', '小時', '小时') else 1)
```

## Ranking All 18 Hospitals

For "which A&E has the shortest wait, list them all", the data holds **waiting times, not the number of
people waiting**. Say that in the answer if the user asked about people or the queue.

Pick the column from how the user describes the case, then sort ascending on `to_minutes`:

| User says | Sort by, then tie-break by |
|---|---|
| Nothing about severity, "urgent", "serious", "最短" | `t3p50`, then `t3p95`, then `t45p50` |
| "Not serious", "minor", "輕微", "唔係好嚴重" | `t45p50`, then `t45p95`, then `t3p50` |

(Several hospitals often share a `t3p50`, so without a tie-break their order is arbitrary. If they
still tie, keep the order of the feed.) Put a value that `to_minutes` cannot
read last and say so. The two orders differ a lot, so state which column you used.

```python
def rank(waits, minor=False):
    cols = ("t45p50", "t45p95", "t3p50") if minor else ("t3p50", "t3p95", "t45p50")
    def sort_key(h):
        return tuple(to_minutes(h[c]) if to_minutes(h[c]) is not None else float("inf") for c in cols)
    return sorted(waits, key=sort_key)
```

- Keep all 18 in the list when asked for all 18, but mark St John Hospital (長洲醫院, Cheung Chau). It often shows
  `0` and would be first, yet it is only a choice for someone on the island. Never name it as the best option
  for anyone else.
- Mark a hospital whose `t1wt` / `t2wt` is the resuscitation text, or whose `manageT1case` / `manageT2case`
  is `Y` / `是`: its listed wait is more likely to grow.
- Show the median (`p50`) and the `p95` of the column you ranked by, and the `updateTime` as the file gives it.
- If the user may be in danger, say 999 first; a ranked list is not advice on where to go.

## 18 Public Hospitals with A&E

| Hospital | Region |
|----------|--------|
| Alice Ho Miu Ling Nethersole Hospital 雅麗氏何妙齡那打素醫院 | NT (Tai Po) |
| Caritas Medical Centre 明愛醫院 | KLN |
| Kwong Wah Hospital 廣華醫院 | KLN |
| North District Hospital 北區醫院 | NT (Sheung Shui) |
| North Lantau Hospital 北大嶼山醫院 | Islands (Tung Chung) |
| Pamela Youde Nethersole Eastern Hospital 東區尤德夫人那打素醫院 | HKI |
| Pok Oi Hospital 博愛醫院 | NT (Yuen Long) |
| Prince of Wales Hospital 威爾斯親王醫院 | NT (Sha Tin) |
| Princess Margaret Hospital 瑪嘉烈醫院 | NT (Kwai Chung) |
| Queen Elizabeth Hospital 伊利沙伯醫院 | KLN |
| Queen Mary Hospital 瑪麗醫院 | HKI |
| Ruttonjee Hospital 律敦治醫院 | HKI |
| St John Hospital 長洲醫院 | Islands (Cheung Chau) |
| Tin Shui Wai Hospital 天水圍醫院 | NT |
| Tseung Kwan O Hospital 將軍澳醫院 | NT |
| Tuen Mun Hospital 屯門醫院 | NT |
| United Christian Hospital 基督教聯合醫院 | KLN |
| Yan Chai Hospital 仁濟醫院 | NT (Tsuen Wan) |

The API is the source of truth for this list: use the `hospName` values it returns.

## Hospital Addresses and Coordinates

The Hospital Authority publishes its hospital list with addresses and WGS84 coordinates.
Use it to answer "which A&E is nearest" without geocoding.

```bash
curl -s "https://www.ha.org.hk/opendata/facility-hosp.json"
```

A JSON array, one object per hospital or institution, English and Chinese in the same record:

```json
{
  "cluster_eng": "New Territories East Cluster",
  "institution_eng": "Alice Ho Miu Ling Nethersole Hospital",
  "with_AE_service_eng": "Yes",
  "address_eng": "11 Chuen On Road, Tai Po, NT",
  "cluster_tc": "新界東醫院聯網",
  "institution_tc": "雅麗氏何妙齡那打素醫院",
  "with_AE_service_tc": "是",
  "address_tc": "新界大埔全安路11號",
  "cluster_sc": "新界东医院联网",
  "institution_sc": "雅丽氏何妙龄那打素医院",
  "with_AE_service_sc": "是",
  "address_sc": "新界大埔全安路11号",
  "latitude": 22.458696,
  "longitude": 114.17479
}
```

- `institution_eng` / `_tc` / `_sc` — full name of the hospital or institution
- `with_AE_service_eng` — `Yes` or `No` (`是` / `否` in the Chinese fields). The list also holds
  hospitals **without** A&E, so filter on `Yes` before recommending one for an emergency
- `cluster_eng` — one of the six hospital clusters, e.g. `Kowloon Central Cluster` 九龍中醫院聯網
- `address_eng` / `_tc` / `_sc` — street address
- `latitude`, `longitude` — WGS84, as numbers

The file has no timestamp. The Hospital Authority updates it quarterly.

### Joining to the waiting times

Join on the hospital name. The Chinese names match exactly (`hospName` in `aedwtdata2-tc.json`
against `institution_tc`). In English one name is punctuated differently: the waiting time
feed says `St John Hospital` and this list says `St. John Hospital`. Strip punctuation before
comparing. The full script (load both files, filter on `with_AE_service_eng == "Yes"`, straight-line distance,
print the waits) is in [references/nearest-ae.md](references/nearest-ae.md).

The distance is a straight line. St John Hospital is on Cheung Chau and Hong Kong Island
hospitals are across the harbour from Kowloon, so check that the nearest one is actually
reachable before recommending it.

The same dataset has two sibling files with the same fields except `with_AE_service_*`:
`https://www.ha.org.hk/opendata/facility-sop.json` (specialist outpatient clinics) and
`https://www.ha.org.hk/opendata/facility-fmc.json` (family medicine clinics, the former general
out-patient clinics; used in the clinic quota section below).

## Specialist Outpatient Waiting Time for New Cases 專科門診新症輪候時間

How long a newly referred patient waited for a first appointment at a public specialist
outpatient clinic (SOPC), by hospital cluster and specialty. This is a **statistic for the past
12 months, refreshed once a quarter**. It is not a live queue and not a prediction for one patient.

```bash
# English
curl -s "https://www.ha.org.hk/opendata/sop/sop-waiting-time-en.json"
# 繁體中文
curl -s "https://www.ha.org.hk/opendata/sop/sop-waiting-time-tc.json"
# 简体中文
curl -s "https://www.ha.org.hk/opendata/sop/sop-waiting-time-sc.json"
```

A JSON array in long format (about 85 KB): one object per cluster, specialty and measure.

```json
{
  "date_id_from": 20251001,
  "date_id_to": 20260930,
  "cluster": "Kowloon West Cluster",
  "specialty": "Orthopaedics & Traumatology",
  "Category": "Stable Case - Median",
  "Description": "Median Waiting Time for New Case Booking for Specialist Out-patient Services",
  "Value": "41 weeks"
}
```

The key names mix cases exactly as shown: `cluster` and `specialty` in lower case, `Category`,
`Description` and `Value` capitalised.

- `date_id_from` / `date_id_to` — first and last day of the reporting period, as `YYYYMMDD` **numbers**.
  Every row carries the same period, which is 12 months long
- `cluster` — hospital cluster, or `Overall (HA)` for the whole Hospital Authority (table below)
- `specialty` — one of eight specialties (table below). No other specialty is published
- `Category` and `Description` — together they say what `Value` is (table below)
- `Value` — always text

| `Category` | `Description` | `Value` looks like | Rows exist for |
|------------|---------------|--------------------|----------------|
| `Urgent Case - Median` 緊急新症 - 中位數 | `Median Waiting Time for New Case Booking for Specialist Out-patient Services` | `Less than 1 week`, `1 week` | the seven clusters |
| `Semi-urgent Case - Median` 半緊急新症 - 中位數 | same | `7 weeks` | the seven clusters |
| `Stable Case - Median` 穩定新症 - 中位數 | same | `41 weeks` | the seven clusters |
| `Stable Case - The Longest` 穩定新症 - 最長 | `The Longest Waiting Time for New Case Booking for Specialist Out-patient Services` | `79 weeks` | the seven clusters |
| `Urgent Case`, `Semi-urgent Case`, `Stable Case` | `Number of SOP New Booking Case` | `43,400` (comma as thousands separator) | `Overall (HA)` only |
| `Urgent Case`, `Semi-urgent Case`, `Stable Case` | `Percentage of SOP New Booking Case` | `29%` | `Overall (HA)` only |
| `Overall` | `Number of SOP New Booking Case` | `149,905` | `Overall (HA)` only |
| `Next Update Date` | `Next Update Date` | `29 January 2027` | `Overall (HA)` only |

What the figures mean, from the notes in the Hospital Authority's own spreadsheet of the same data:

- New referrals are screened by a nurse and then a specialist doctor and triaged as **Urgent** 緊急,
  **Semi-urgent** 半緊急 or **Stable** 穩定. The Hospital Authority's targets are a median wait within
  2 weeks for urgent and within 8 weeks for semi-urgent cases
- Waiting times are in **weeks**. A median below one week is the text `Less than 1 week`
  (`少於 1 星期` in the Chinese file, with spaces around the number)
- **"The Longest" is the 90th percentile**, not the single longest wait: 90% of stable new case
  bookings got an appointment earlier than this. Say "9 in 10 were seen within N weeks"
- The counts exclude cases still pending triage
- `Category` values repeat: `Stable Case` appears once as a count and once as a percentage, so
  always filter on `Description` as well

### Clusters and specialties

| `cluster` | 繁體中文 file |
|-----------|---------------|
| `Hong Kong East Cluster` | 港島東醫院聯網 |
| `Hong Kong West Cluster` | 港島西醫院聯網 |
| `Kowloon Central Cluster` | 九龍中醫院聯網 |
| `Kowloon East Cluster` | 九龍東醫院聯網 |
| `Kowloon West Cluster` | 九龍西醫院聯網 |
| `New Territories East Cluster` | 新界東醫院聯網 |
| `New Territories West Cluster` | 新界西醫院聯網 |
| `Overall (HA)` | 醫管局合計 |

| `specialty` | 繁體中文 file |
|-------------|---------------|
| `Ear, Nose, Throat` | 耳鼻喉科 |
| `Eye` | 眼科 |
| `Gynaecology` | 婦科 |
| `Medicine` | 內科 |
| `Orthopaedics & Traumatology` | 骨科 |
| `Paediatrics` | 兒科 |
| `Psychiatry` | 精神科 |
| `Surgery` | 外科 |

**Finding the user's cluster.** People know their hospital or district, not their cluster. Look the
hospital up in `facility-hosp.json` (or the clinic in `facility-sop.json`) and read `cluster_eng`.
Five cluster names match this file exactly. **Hong Kong Island does not**: the facility lists
say `Hong Kong Island Cluster` 香港島醫院聯網, because Hong Kong East and Hong Kong West were merged
on 1 April 2026, while this file still reports the two old clusters (its notes say it "will be
updated in due course"). The Hospital Authority's facility list from before the merger put the
hospitals in:

- **Hong Kong East**: Pamela Youde Nethersole Eastern Hospital, Ruttonjee Hospital,
  Tang Shiu Kin Hospital, Tung Wah Eastern Hospital, St. John Hospital (Cheung Chau),
  Wong Chuk Hang Hospital, and Cheshire Home, Chung Hom Kok
- **Hong Kong West**: Queen Mary Hospital, Grantham Hospital, Tung Wah Hospital, Tsan Yuk Hospital,
  Tung Wah Group of Hospitals Fung Yiu King Hospital, MacLehose Medical Rehabilitation Centre,
  The Duchess of Kent Children's Hospital at Sandy Bay

If the user only says "Hong Kong Island", show both rows. If a future file contains
`Hong Kong Island Cluster`, use it and ignore this split.

### Filtering

```bash
curl -s "https://www.ha.org.hk/opendata/sop/sop-waiting-time-en.json" | python3 -c "
import json, sys
rows = json.load(sys.stdin)
want = ('Kowloon West Cluster', 'Orthopaedics & Traumatology')
for r in rows:
    if (r['cluster'], r['specialty']) == want:
        print(r['Category'], '|', r['Value'])
print('period', rows[0]['date_id_from'], 'to', rows[0]['date_id_to'])
"
```

In Python's `urllib`, send a `User-Agent` header as in the `load()` function above: `www.ha.org.hk`
answers HTTP 403 without one. To rank clusters, turn `Value` into a number with
`0 if v.startswith('Less') else int(v.split()[0])` for the English file.

### Limits

- **By cluster, not by hospital or clinic.** Two clinics in one cluster can differ and the file cannot show it
- **Eight specialties only.** No other specialty is in the file
- **Past bookings, not a forecast.** The period is the 12 months ending at the last quarter end.
  The file is replaced at the end of January, April, July and October (archived copies:
  29 January, 30 April, 31 July and 30 October 2026); the `Next Update Date` row gives the next date.
  Read the period from `date_id_from` / `date_id_to` and state it
- Stable cases wait far longer than urgent ones. In the period to 30 September 2026 the urgent
  medians were all 1 week or less, while stable medians ran from 11 to 65 weeks and the 90th
  percentile up to 106 weeks. Always say which triage category a figure is for
- The triage category is decided by the clinic's nurse and specialist doctor. Do not guess it for the user
- The spreadsheet notes that Hong Kong Eye Hospital (Kowloon Central Cluster) has not booked stable
  new eye cases from other clusters since 3 January 2022
- General outpatient clinics (普通科門診, now Family Medicine Clinics) are not in this dataset: see
  the next section. Private hospitals are not covered at all

## Family Medicine Clinic Quota 家庭醫學診所（普通科門診）診症名額

The Hospital Authority's general out-patient clinics (普通科門診, 街症) have been called Family
Medicine Clinics (家庭醫學診所, FMC) since 11 October 2025, and its community health centres
Family Medicine Integrated Centres (家庭醫學綜合中心). One file lists every clinic with its doctor
consultation sessions and its **average** daily quota (診症名額 / 籌額) over the preceding four weeks.

**The figure is not availability.** It is an average of past quota and it counts both episodic
illness and chronic disease (follow-up) quota. It says nothing about places left today or
tomorrow, so never answer "can I get an appointment" from it. The useful part for a patient is
the session text: which clinics see patients in the evening (夜診), on Sundays and on public holidays.

```bash
# English
curl -s "https://www.ha.org.hk/pas_gopc/pas_gopc_avg_quota_pdf/g0_9uo7a_p-en.json"
# 繁體中文
curl -s "https://www.ha.org.hk/pas_gopc/pas_gopc_avg_quota_pdf/g0_9uo7a_p-tc.json"
# 简体中文
curl -s "https://www.ha.org.hk/pas_gopc/pas_gopc_avg_quota_pdf/g0_9uo7a_p-sc.json"
```

A JSON array (about 25 KB), one object per clinic:

```json
{
  "Period": { "from": "20261108", "to": "20261205" },
  "District": "Tuen Mun",
  "Clinic": "Tuen Mun Family Medicine Clinic",
  "Doctor Consultation Sessions": "Mon to Fri (AM, PM and Evening) Sat (AM), Sun (AM) and Public Holiday",
  "Monday": "506.0", "Tuesday": "431.3", "Wednesday": "429.0", "Thursday": "430.5",
  "Friday": "431.3", "Saturday": "114.3", "Sunday": "76.5"
}
```

- `Period.from` / `Period.to` — first and last day of the four weeks, `YYYYMMDD` **strings**. The
  same on every row; in every copy checked it ran from a Sunday to a Saturday, 28 days
- `District` — one of the 18 districts, spelled `Central & Western`, `Eastern`, `Islands`,
  `Kowloon City`, `Kwai Tsing`, `Kwun Tong`, `North`, `Sai Kung`, `Sham Shui Po`, `Shatin`, `Southern`,
  `Tai Po`, `Tsuen Wan`, `Tuen Mun`, `Wan Chai`, `Wong Tai Sin`, `Yau Tsim Mong`, `Yuen Long`
  (`Shatin` is one word). The Chinese files add 區: `中西區`, `沙田區`, `觀塘區`
- `Clinic` — clinic name. No clinic ID, address or phone number: see the join below
- `Doctor Consultation Sessions` — the clinic's regular sessions as text, built from day names and
  `AM` 上午, `PM` 下午, `Evening` 晚上, `Sun` 日 and `Public Holiday` 公眾假期. The Chinese file reads
  `星期一至五(上午,下午及晚上) 星期六(上午)、日(上午)及公眾假期`. The file gives no clock times
- `Monday` … `Sunday` — average quota for that weekday over the period: **text** with one decimal,
  or `N/A` (`不適用` in the 繁體 file, `不适用` in the 简体 file) on a weekday without a session.
  One figure for the whole day; it is not split by session, and the specification does not say
  whether evening sessions are counted in it. It does note that quota on public holidays is not included
- The keys are in English in all three files and the rows are in the same order; only `District`,
  `Clinic`, the session text and `N/A` are translated

### Clinics with evening, Sunday or holiday sessions

The clinic list `facility-fmc.json` (see above) has the address and coordinates. Join on the name:
`institution_eng` **starts with** `Clinic` (`institution_tc` in Chinese). An exact comparison
misses clinics that have moved temporarily, because the list appends a note in brackets to the name.

```bash
python3 - <<'EOF'
import json, urllib.request

def load(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(req).read().decode("utf-8-sig"))

DISTRICT, WANT = "Kwun Tong", "Evening"     # WANT: "Evening", "Sun", "Public Holiday", or "" for every clinic
rows = load("https://www.ha.org.hk/pas_gopc/pas_gopc_avg_quota_pdf/g0_9uo7a_p-en.json")
places = load("https://www.ha.org.hk/opendata/facility-fmc.json")
print("average quota for", rows[0]["Period"]["from"], "to", rows[0]["Period"]["to"])
for r in rows:
    if r["District"] == DISTRICT and WANT in r["Doctor Consultation Sessions"]:
        p = next((p for p in places if p["institution_eng"].startswith(r["Clinic"])), {})
        note = p.get("institution_eng", "")[len(r["Clinic"]):].strip()
        print(r["Clinic"], "|", r["Doctor Consultation Sessions"], "|", p.get("address_eng"), "|", note)
EOF
```

For Chinese output read the `-tc.json` file and match `晚上`, `日(` or `公眾假期`, with `District`
such as `觀塘區` and the `_tc` fields of the clinic list. For "the nearest clinic open on Sunday",
rank the matches by distance with `latitude` / `longitude` as in the A&E example.

### Edge cases

- **A clinic that has moved.** In `facility-fmc.json` its name carries the note, e.g.
  `North Kwai Chung Family Medicine Clinic (Clinic service is temporarily relocated to …)`
  (full-width brackets `（…）` in Chinese), while `address_*` and the coordinates still give the
  original site. Print the note, as the recipe does
- **A wrong path answers HTTP 200** with a small HTML page titled `404 Not Found`, not HTTP 404.
  The path segment `g0_9uo7a_p` looks generated (archived copies show it unchanged since January
  2025). If the body is not JSON, read the current address from the catalogue:
  `curl -s "https://data.gov.hk/en-data/api/3/action/package_show?id=hospital-hadata-fmc-quota"`
  (`result.resources[].url`)
- The file is replaced weekly. The catalogue says every Monday; the copy read on Saturday
  12 December 2026 was dated Tuesday 8 December and covered the four weeks to Saturday 5 December.
  It has no timestamp of its own: state the period. The spreadsheet it is made from calls the
  figures provisional
- A few small clinics open on two or three weekdays only (`Tue (PM) Thu (AM)`) and read `N/A` on
  the others. A clinic without Sunday sessions reads `N/A` for `Sunday`
- The session text is the regular pattern. It does not show a closure for a holiday, a typhoon or
  a rainstorm warning

### How appointments are made

From the Hospital Authority's
[Family Medicine Clinics page](https://www.ha.org.hk/visitor/ha_visitor_index.asp?Content_ID=10052&Lang=ENG)
(中文: the same address with `Lang=CHIB5`), not from this dataset:

- Patients with an episodic illness reserve a consultation timeslot **available in the next 24
  hours** through the FMC Telephone Appointment System (家庭醫學診所電話預約系統) or the "Book FMC"
  (預約家庭醫學診所) function of the Hospital Authority's mobile app "HA Go"
- Chronic disease patients who need follow-up are given the next appointment by clinic staff
  after each consultation
- From 15 August 2026 the telephone system only accepts calls from numbers with caller ID

Neither booking channel is open data. This skill cannot see free timeslots or make a booking:
send the user to those channels, and to that page for the clinics' telephone numbers.

## Presentation Guidelines

- Most people asking are category III–V patients: sort by `t3p50`, or by `t45p50` for minor complaints
  (tie-breaks and the full list: "Ranking All 18 Hospitals")
- Show both the median (`p50`) and the long tail (`p95`)
- A wait of `0 minute` / `0 hour` means nobody is waiting. St John Hospital is on Cheung Chau,
  so it often shows zero: do not recommend it to someone who is not on the island
- Use 🟢 (<30 min), 🟡 (30–60 min), 🔴 (>60 min) for the category III median
- Always show the update time
- If the user is in a specific area, rank A&E hospitals by distance using the coordinates in
  `facility-hosp.json`, then show the wait at the nearest two or three (use hk-geodata to turn a
  place name into coordinates)
- Remind users that triage decides the order: critical cases are always seen first, whatever the listed wait
- For Chinese output, use the 繁體中文 endpoint
- For specialist outpatient questions, give the three medians and the 90th percentile for the
  user's cluster and specialty, name the reporting period, and say it describes past bookings.
  Do not use the A&E colour scale for these: they are in weeks
- For family medicine clinic (普通科門診) questions, give the clinic, its sessions and its address.
  If you quote a quota figure, call it "average daily quota over the four weeks to …", never
  places available, and say how appointments are booked

Source: Hospital Authority. Field definitions follow the
[Data Specification for A&E Waiting Time](https://www.ha.org.hk/opendata/Data-Specification-for-A&E-Waiting-Time-en.pdf),
the [Data Specification for the List of HA Hospitals, Institutions and Clinics](https://www.ha.org.hk/opendata/Data-Specification-for-List-of-HA-Hospitals-Institutions-SOPCs-FMCs-en.pdf)
and the [Data Specification for Waiting Time for New Case Booking for Specialist Outpatient Services](https://www.ha.org.hk/opendata/Data-Specification-for-SOP-Waiting-Time-en.pdf).
The specialist outpatient notes (90th percentile, triage, old clusters) are in the spreadsheet the JSON is made from:
`https://www.ha.org.hk/opendata/sop/sop-waiting-time-en.xlsx`. Dataset page:
[Waiting Time for New Case Booking for Specialist Outpatient Services](https://data.gov.hk/en-data/dataset/hospital-hadata-sop-waiting-time).
Clinic quota: [Data Specification for FMC Quota](https://www.ha.org.hk/opendata/Data-Specification-for-FMC-Quota-en.pdf)
and [dataset page](https://data.gov.hk/en-data/dataset/hospital-hadata-fmc-quota); the notes on
episodic and chronic quota and on provisional figures are in the spreadsheet beside the JSON
(the same address ending `-en.xlsx`).
