---
name: hk-immigration
description: Look up Hong Kong Immigration Department reference lists - which countries and territories give HKSAR passport holders visa-free access or visa on arrival and for how long, whether nationals of a given country need a visa to visit Hong Kong and how many days they may stay visa-free, and the address, working hours and coordinates of Immigration offices, registries and control points. Use when the user asks whether an HKSAR passport needs a visa for a destination or how long they can stay (特區護照 / 免簽證 / 免簽 / 落地簽證 / 可以逗留幾耐), whether a foreign visitor needs a visa to come to Hong Kong (訪港簽證 / 嚟香港使唔使簽證), or where an Immigration office, 入境事務處 / 入境處 office, births, deaths or marriage registry, or identity card office is and when it is open (辦公時間). The lists are general reference with a date, not a decision on entry.
license: MIT
---

# HK Immigration Skill

Three reference lists from the Immigration Department (入境事務處), all small CSV files. No API key needed.

| List | Answers |
|------|---------|
| Visa-free access for HKSAR passports | Can an HKSAR passport holder enter {place} without a visa, and for how long |
| Visit visa requirements for Hong Kong | Does a national of {country} need a visa to visit Hong Kong, and how many days are visa-free |
| Offices | Where an Immigration office, registry or control point is and its working hours |

**Entry rules change, and these lists lag.** For both visa lists: always quote the date of the
data, say it is general reference, and send the user to the Immigration Department or to the
consulate of the destination for a decision. Never tell a user they "will" be admitted.

For queues and passenger counts at control points use `hk-border`.

## Visa-free Access for HKSAR Passport Holders 特區護照免簽證

```bash
# 繁體中文 with the English name in brackets: use this one
curl -s "https://www.immd.gov.hk/opendata/hkt/law-and-security/personal_documentation/VFA_list.csv"
# English only (also /hks/ for 简体中文)
curl -s "https://www.immd.gov.hk/opendata/eng/law-and-security/personal_documentation/VFA_list.csv"
```

Between about 125 and 170 KB, one row per country or territory that grants visa-free access or
visa on arrival. Most of the size is one long note repeated on every row, so filter instead of
reading the file.

### Columns

| English file | 中文檔案 | Meaning |
|--------------|----------|---------|
| `Number` | `數目` | Running number of the row |
| `Countries/Territories` | `國家/地區` | Name. English file: `Japan`, `Korea (Republic of)`. Chinese file: `日本 (Japan)`, `大韓民國 ( 南韓 ) [Korea (Republic of)]` |
| `Duration of Stay (up to)` | `最長可逗留期` | Free text: `90 days` / `90天`, `3 months` / `3個月`, `To be determined by the competent authorities upon arrival.`, or a sentence (visa on arrival, electronic travel authorisation) |
| `Notes` | `附註` | The same general note on every row. See below |
| `Remarks` | `註釋` | Conditions for that place: purpose of stay, how the days are counted, an arrival card or electronic authorisation that must be obtained first. `-` when there is none |

- UTF-8 with a byte order mark. **A few cells contain line breaks**, so use a CSV parser, not
  `grep` or a split on lines
- The duration is text in mixed units. Do not convert months to days
- Read `Remarks` every time: it can change the answer (for example a place that is visa-free
  but requires an online registration before boarding)
- Names can have trailing spaces. Strip them

### What the list says and does not say

- It covers the **HKSAR passport** only. Other documents held by Hong Kong residents are not in it
- A place that is **not in the list** is not recorded as giving visa-free access or visa on
  arrival. Say "not on the Immigration Department's list" and send the user to that place's
  consulate. Do not say a visa "is required": the list does not state requirements
- The `Notes` text, in the Department's words: the information is generally updated on written
  notification from the receiving country or territory and is for general reference only;
  HKSAR passport holders are advised to check with the relevant consulate, embassy or
  recognised representative for accurate and up-to-date information before travelling; and
  permission to enter and the length of stay are decided case by case by the immigration
  authorities on arrival. Pass this on in one sentence; do not paste it
- **The file has no date inside.** Its date is the HTTP `Last-Modified` header (GMT). Quote it
  as "Immigration Department list last updated on {date}":
  ```bash
  curl -sI "https://www.immd.gov.hk/opendata/hkt/law-and-security/personal_documentation/VFA_list.csv" | grep -i last-modified
  ```

### Finding a place

Match loosely: the user may write 日本, Japan or japan. The Chinese file holds both names, so
one case-insensitive substring search covers both languages:

```bash
curl -s "https://www.immd.gov.hk/opendata/hkt/law-and-security/personal_documentation/VFA_list.csv" | python3 -c "
import csv, io, sys
q = '{PLACE}'.lower()
rows = list(csv.reader(io.StringIO(sys.stdin.buffer.read().decode('utf-8-sig'))))[1:]
hits = [r for r in rows if q in r[1].lower()]
for number, place, stay, notes, remarks in hits:
    print(place.strip(), '|', stay.strip(), '|', remarks.strip())
if not hits:
    print('no match. Names in the list:', '; '.join(r[1].strip() for r in rows))
"
```

- **Check that the row is the place the user meant.** A substring can hit another place:
  `印度` matches only `印度尼西亞 (Indonesia)`, because India is not in the list, and `法國` also
  matches a French overseas territory
- The list uses its own names. Seen: `新西蘭` (not 紐西蘭), `印度尼西亞` (not 印尼),
  `阿拉伯聯合酋長國 (United Arab Emirates)`, `土耳其 (Türkiye)`, `大韓民國 ( 南韓 ) [Korea (Republic of)]`,
  `俄羅斯 (Russia)`. When a search finds nothing, try the other language or a shorter word, then
  read the printed list of names before concluding the place is absent
- Mainland China, Macao and Taiwan are not in the list. It says nothing about travel there

## Visit Visa Requirements for Coming to Hong Kong 訪港簽證

```bash
# English: UTF-8 with a byte order mark
curl -s "https://www.immd.gov.hk/opendata/eng/law-and-security/visas/visit_visa_entry_permit_requirements_HKSAR.csv" -o /tmp/visa_en.csv
# 繁體中文: Big5 (code page 950), not UTF-8
curl -s "https://www.immd.gov.hk/opendata/hkt/law-and-security/visas/visit_visa_entry_permit_requirements_HKSAR.csv" -o /tmp/visa_tc.csv
```

About 20 KB and 13 KB. The 简体中文 file (`/hks/`) is UTF-8 with a byte order mark.

```
National of foreign country (territory)/Type of travel document,Visa free period for visiting the Hong Kong Special Administrative Region,Visa requirements
Japan,90,Not applicable
India,14,Indian nationals are required to apply for and successfully complete pre-arrival registration online before they can visit the HKSAR visa free.
Vietnam,Not applicable,All nationals are required to hold a valid visa for the HKSAR for whatever purpose (except those who are in transit and remain on the airside). Holders of Diplomatic and Official passports may visit the HKSAR visa-free for a stay not exceeding 14 days.
Nationals of other foreign countries do not require visas for a visit,7,Not applicable
(As at 31 December 2025),,
```

| Column | Meaning |
|--------|---------|
| 1 `National of foreign country (territory)/Type of travel document` | A nationality, sometimes narrowed to one kind of passport, or a type of travel document |
| 2 `Visa free period for visiting the Hong Kong Special Administrative Region` | Number of days a visit can be made visa-free, as text (`7`, `14`, `30`, `90`, `180`), or `Not applicable` |
| 3 `Visa requirements` | `Not applicable`, or the visa requirement in words |

How to read a row:

- A number in column 2 and `Not applicable` in column 3: visa-free visit for up to that many days
- `Not applicable` in column 2: a visa is needed. Column 3 gives the rule, including whether
  travellers in transit who stay airside are exempt, and any exception for diplomatic and
  official passports
- A number in column 2 **and** text in column 3: visa-free only on the condition in column 3
  (seen for India: pre-arrival registration). Always read both columns
- **The last line is the date of the data**, not a country: `(As at 31 December 2025)` /
  `(截至2025年12月31日)`. Print it with every answer. When checked in December 2026 it was
  almost a year old
- The row before it is the catch-all: `Nationals of other foreign countries do not require
  visas for a visit`, 7 days. Use it only after making sure the nationality has no row of its own
- The Chinese files write the period in Chinese numerals (`七日`, `十四日`, `三十日`, `九十日`,
  `一百八十日`, `不適用`). Take the number from the English file
- The three language files have the same rows in the same order, so row N of the Chinese file
  is row N of the English file

### Finding a nationality

```bash
python3 - <<'EOF'
import csv
q = "{NATIONALITY}".lower()                    # English or Chinese: philippines, 菲律賓
en = list(csv.reader(open("/tmp/visa_en.csv", encoding="utf-8-sig", newline="")))
tc = list(csv.reader(open("/tmp/visa_tc.csv", encoding="cp950", newline="")))
print(en[-1][0], "/", tc[-1][0])                # the "as at" date
for e, c in zip(en[1:-1], tc[1:-1]):
    if q in e[0].lower() or q in c[0]:
        print(e[0], "/", c[0], "| visa-free days:", e[1], "|", e[2])
EOF
```

- One nationality can have several rows by passport type: `Albania (holders of Albanian
  biometric passports only)` and `Albania (holders of Albanian non-biometric passports)`;
  `Britain (British citizens)` with 180 days and a second `Britain (...)` row with 90. Show
  every matching row and ask which document the traveller holds
- Names differ from everyday usage. Seen: `U.S.A. (except U.S.A. Diplomatic passports)` /
  `美利堅合眾國(美國)(美國外交護照除外)`, `Britain`, `Russian Federation`, `Korea (Republic of)`
  and `Korea (Democratic People's Republic of)`, `Türkiye (Formerly known as Turkey)`,
  `印度尼西亞(印尼)`. Search with a short word and read the hits: `india` also returns
  `British Indian Ocean Territory`
- The file is about **foreign** nationals and **visits**. It has no rows for residents of the
  Mainland, Macao or Taiwan, and nothing about work, study or residence
- Tell the user the Immigration Department decides each case at the control point, and to
  confirm with the Department before travelling

## Immigration Offices 入境事務處辦事處

```bash
# English: plain UTF-8, comma separated
curl -s "https://www.immd.gov.hk/opendata/eng/law-and-security/office_address_working_hours/office_address_and_working_hours.csv"
# 繁體中文: Big5 (code page 950), comma separated
curl -s "https://www.immd.gov.hk/opendata/hkt/law-and-security/office_address_working_hours/office_address_and_working_hours.csv" | iconv -f CP950 -t UTF-8
# 简体中文: UTF-16 with a byte order mark, tab separated
curl -s "https://www.immd.gov.hk/opendata/hks/law-and-security/office_address_working_hours/office_address_and_working_hours.csv" | iconv -f UTF-16 -t UTF-8
```

Between 11 and 17 KB, about 60 rows. Small enough to read whole.

```
Category,Name,Address,Working hours,latitude,longitude
Immigration Branch Offices,Sha Tin Office (Immigration Branch Offices),"3/F, Sha Tin Government Offices, 1 Sheung Wo Che Road, Sha Tin",Monday-Friday: 09:00 to 12:45 and 14:00 to 16:30; Saturdays: 09:00 to 12:30; Closed on Sundays and public holidays,22.38555,114.18686
```

| Column | 中文檔案 | Meaning |
|--------|----------|---------|
| `Category` | `類別` | Kind of office. See the table below |
| `Name` | `名稱` | Name of the office |
| `Address` | `地址` | Address |
| `Working hours` | `辦公時間` | Working hours as free text |
| `latitude`, `longitude` | `緯度`, `經度` | WGS84 position |

| `Category` | `類別` |
|------------|--------|
| `Offices in Immigration Headquarters` | `入境事務處總部各辦事處` |
| `Immigration Branch Offices` | `入境事務處分區辦事處` |
| `Registration of Persons Offices` | `人事登記辦事處` |
| `Births Registries` | `出生登記處` |
| `Deaths Registries` | `死亡登記處` |
| `Marriage Registries` | `婚姻登記處` |
| `Control Points` | `出入境管制站` |
| `Immigration Recruitment Office` | `招聘辦事處` |

- **Three files, three encodings.** Decoding the Chinese files as UTF-8 fails. For the 繁體
  file use `CP950` with `iconv` (`BIG5-HKSCS` stopped part-way through it on macOS) or
  `cp950` in Python
- The header of the English file spells the last two columns in lower case and writes
  `Working hours`; the data dictionary writes `Working Hours`, `Latitude`, `Longitude`
- The rows are in a different order in each language file. Do not match rows across
  languages by position
- Some Chinese category values have a trailing space. Strip before comparing
- An office that does two jobs is listed once under each category, and several sections share
  one building and one coordinate (every row under `Offices in Immigration Headquarters`)
- `Working hours` of a `Control Points` row is free text too: `24 hours`, `06:30 to 24:00`,
  separate hours for passengers and goods vehicles, or a sentence saying that clearance
  services are suspended
- **This list can be out of date.** Its date is the HTTP `Last-Modified` header. When checked
  in December 2026 it still had a `Lok Ma Chau Control Point` row and no Huanggang row, while
  the Department's daily statistics had switched to Huanggang in October 2026 (see `hk-border`)
- The list does not say which services an office provides or whether a booking is needed.
  The section names are the only hint. Send the user to the Department for that

```bash
# Offices whose name, category or address contains a word
curl -s "https://www.immd.gov.hk/opendata/eng/law-and-security/office_address_working_hours/office_address_and_working_hours.csv" | python3 -c "
import csv, io, sys
q = '{WORD}'.lower()
for r in csv.DictReader(io.StringIO(sys.stdin.buffer.read().decode('utf-8-sig'))):
    if q in (r['Category'] + r['Name'] + r['Address']).lower():
        print(r['Name'], '|', r['Address'], '|', r['Working hours'], '|', r['latitude'], r['longitude'])
"
```

For "the nearest office", compare `latitude` / `longitude` with the user's position (see
`hk-geodata` for a place-name lookup and a distance helper).

## Presentation Guidelines

- Visa answers: place or nationality as written in the list, the stay or the visa-free days,
  the conditions, then the date of the data and where to confirm
- Keep the Department's wording for conditions. Do not shorten "up to 90 days" to "90 days guaranteed"
- If several rows match, show them all
- Offices: name, address, working hours; add the distance when the user gave a location
- Today's public holidays affect working hours: check `hk-holidays`

Source: Immigration Department. Data specifications:
[visa-free access](https://www.immd.gov.hk/opendata/eng/law-and-security/personal_documentation/data_specification_for_VFA_list.pdf),
[visit visa requirements](https://www.immd.gov.hk/opendata/eng/law-and-security/visas/data_specification_for_visit_visa_entry_permit_requirements_HKSAR.pdf),
[offices](https://www.immd.gov.hk/opendata/eng/law-and-security/office_address_working_hours/data_specification_for_office_address_and_working_hours.pdf).
The Department's own pages, which are the place to confirm:
[visa-free access for HKSAR passports](https://www.immd.gov.hk/eng/service/travel_document/visa_free_access.html),
[visit visa requirements](https://www.immd.gov.hk/eng/services/visas/visit-transit/visit-visa-entry-permit.html).
Dataset pages: [visa-free access](https://data.gov.hk/en-data/dataset/hk-immd-set3-statistic-personal-documentation-vfa),
[visit visa requirements](https://data.gov.hk/en-data/dataset/hk-immd-set4-visit-visa-entry-permit-requirements-hksar),
[offices](https://data.gov.hk/en-data/dataset/hk-immd-set2-address-and-working-hours-of-offices).
