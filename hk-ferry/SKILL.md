---
name: hk-ferry
description: Find Hong Kong ferry sailings, fares, piers and live status from official open data - the Transport Department's timetable and fare files for licensed ferries (Central to Cheung Chau, Mui Wo, Peng Chau, Yung Shue Wan and Sok Kwu Wan on Lamma Island, Discovery Bay, Ma Wan, Tai O, the inter-islands and harbour routes), the live feeds of Sun Ferry and Hong Kong & Kowloon Ferry, Star Ferry, kaito routes, and the Marine Department's arrival and departure board for Macau and Mainland ferries. Use when the user asks when the next ferry leaves, whether there is still a boat tonight, the first or last sailing on a weekday, Sunday or public holiday, how much the fare is, which pier to board at, when a boat that has left will arrive, or whether a Macau, Zhuhai or Zhongshan ferry has arrived, departed, been delayed or cancelled (下一班船 / 尾班船 / 船期 / 船飛幾錢 / 長洲 / 梅窩 / 南丫島 / 坪洲 / 天星小輪 / 街渡 / 澳門船 / 噴射飛航). Timetables are scheduled times; only some routes have a live feed.
license: MIT
---

# HK Ferry Skill

Ferry timetables, fares, piers and live feeds for Hong Kong. No API key needed.
All times are Hong Kong time (UTC+8).

Two things to know before any call:

- **The live feeds are not departure boards.** They report boats that are already at sea and when
  they will arrive. The next departure, the last boat and "is there still a boat tonight" come
  from a **timetable file**.
- **Timetables depend on the day type.** Work out the day type first (see below).

## Which source for which route

| Route | Timetable and fares: TD file key | Live feed | Operator's own files |
|-------|----------------------------------|-----------|----------------------|
| Central ⇄ Cheung Chau 長洲 | `central_cc` | Sun Ferry `CECC` / `CCCE` | Sun Ferry `central_cheungchau` |
| Central ⇄ Mui Wo 梅窩 | `central_mw` | Sun Ferry `CEMW` / `MWCE` | Sun Ferry `central_muiwo` |
| Peng Chau – Mui Wo – Chi Ma Wan – Cheung Chau 橫水渡 | `pc_mw_cmw_cc` | none | Sun Ferry `interislands` |
| North Point ⇄ Hung Hom 紅磡 | `np_hh` | Sun Ferry `NPHH` / `HHNP` | Sun Ferry `northpoint_hunghom` |
| North Point ⇄ Kowloon City 九龍城 | `np_klnc` | Sun Ferry `NPKC` / `KCNP` | Sun Ferry `northpoint_kowlooncity` |
| Central ⇄ Sok Kwu Wan 索罟灣 (Lamma 南丫島) | `central_skw` | HKKF route `1` | HKKF route `1` |
| Central ⇄ Yung Shue Wan 榕樹灣 (Lamma 南丫島) | `central_ysw` | HKKF route `2` | HKKF route `2` |
| Central ⇄ Peng Chau 坪洲 | `central_pc` | HKKF route `3` | HKKF route `3` |
| Peng Chau ⇄ Hei Ling Chau 喜靈洲 | `central_pc` | HKKF route `4` | HKKF route `4` |
| Discovery Bay, Ma Wan, Tai O, Aberdeen – Lamma, Sai Wan Ho, Kwun Tong, Kai Tak, water taxi | see [references/routes.md](references/routes.md) | none | not covered |
| Star Ferry 天星小輪 (Central or Wan Chai ⇄ Tsim Sha Tsui) | not published | none | Star Ferry files |
| Kaito 街渡 (Po Toi, Tap Mun, Tung Lung, Sai Kung, Sha Tau Kok islands) | no timetable file | none | `JSON_FERRY.json` has route, piers and one fare |
| Macau, Zhuhai, Zhongshan, Shekou, Nansha | none | Marine Department board | none |

**Transport Department (TD) files first.** They cover every licensed ferry in one layout, their
remark numbers are explained in a published specification, and they were right where it could be
tested: Sun Ferry's own Mui Wo timetable differs from TD's at eight weekday sailings by 5 to 15
minutes, and on the two of those watched in the live feed (19:40 from Mui Wo, 20:40 from Central)
the boat left at TD's time. The operators' files are a second opinion:

- If both files agree, answer. If they differ for the sailing asked about, give TD's time, say
  that the operator's file shows another time, and for a sailing in the next hour look at the live
  feed's `depart_time`
- Other differences seen and **not** tested: Sun Ferry's North Point files show hourly weekday
  sailings between about 10:30 and 14:30 where TD lists half-hourly ones every day; TD has a
  6:30 a.m. Mui Wo to Peng Chau sailing that Sun Ferry's file lacks; the first boat from Sok Kwu
  Wan is 06:40 in HKKF's file and 6:45 a.m. in TD's; the Peng Chau – Hei Ling Chau adult fare is
  21.1 (HKKF) or 21.0 (TD)

## Pick the day type first

Timetable and fare rows carry a day type as text, with many spellings: `Mondays to Saturdays
except public holidays`, `Mondays to Fridays (except public holidays)`, `Saturdays except public
holidays`, `Saturdays, Sundays and public holidays`, `Sundays & public holidays`, `Daily`.

1. Get the date in Hong Kong: `TZ=Asia/Hong_Kong date +%F` (and `+%H:%M` for the time).
2. Ask the `hk-holidays` skill whether that date is a public holiday. Sundays are not in its list.
3. A public holiday or a Sunday uses the rows that mention Sundays. A Saturday that is not a
   holiday uses the rows that mention Saturdays. Monday to Friday uses the rows that mention
   Mondays. `Daily` rows always apply. The `runs()` function in the helper below does this.
4. Then apply the remark numbers: some remarks narrow a row to fewer days.

Sailings between midnight and about 4 a.m. are printed inside each day type. The remark "next
calendar day" on a `12:30 a.m.` row means it leaves after midnight at the end of that day. For
"is there still a boat tonight", list what is left today and then the after-midnight sailings,
and say they leave after midnight.

## Transport Department timetable and fare files

```bash
curl -s "https://www.td.gov.hk/datagovhk_td/ferry-tt-ft/resources/en/ferry_{KEY}_timetable_eng.csv"
curl -s "https://www.td.gov.hk/datagovhk_td/ferry-tt-ft/resources/en/ferry_{KEY}_faretable_eng.csv"
# 繁體中文: .../resources/tc/ferry_{KEY}_timetable_chi.csv   简体: .../resources/sc/ferry_{KEY}_timetable_chi.csv
```

`{KEY}` is in the table above or in [references/routes.md](references/routes.md), for example
`central_db` (Discovery Bay 愉景灣), `mawan_c` (Ma Wan – Central), `tm_tc_slw_to` (Tuen Mun – Tung
Chung – Tai O), `abd_ysw` (Aberdeen – Yung Shue Wan), `swh_skt` (Sai Wan Ho – Sam Ka Tsuen).
Files are under 30 KB and start with a byte order mark. One row per sailing.

This helper prints the sailings of the right day type from one pier, with `gone` or `next`:

```bash
curl -s "https://www.td.gov.hk/datagovhk_td/ferry-tt-ft/resources/en/ferry_central_cc_timetable_eng.csv" | python3 -c "
import sys, csv, io, re, datetime as dt
FROM = 'Central'                       # start of the Direction text, '' for all
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
day, holiday = now.date(), False       # holiday=True on a public holiday (ask hk-holidays)
def runs(label):                       # does this Service Date label cover the chosen day?
    s = label.lower()
    if 'daily' in s or 'to sun' in s: return True
    if holiday or day.weekday() == 6: return 'sun' in s
    return ('sat' if day.weekday() == 5 else 'mon') in s
def minutes(text):                     # '12:30 a.m.', '7.05 pm', '12:00 noon', '9:10:00 a.m.'
    m = re.match(r'\s*(\d{1,2})[:.]?(\d{2})?(?::\d{2})?\s*(a|p|noon)', text.lower())
    return m and (int(m[1]) % 12 + (0 if m[3] == 'a' else 12)) * 60 + int(m[2] or 0)
out = []
for r in csv.DictReader(io.StringIO(sys.stdin.buffer.read().decode('utf-8-sig'))):
    r = {(k or '').strip(): (v or '').strip() for k, v in r.items()}
    t = minutes(r.get('Service Hour') or r.get('Timetable') or r.get('Time') or '')
    where = r.get('Direction') or r.get('From', '')
    if t is not None and runs(r.get('Service Date', '')) and where.startswith(FROM):
        out.append((t, where, r.get('Remark') or r.get('Remarks') or r.get('remarks', '')))
clock = now.hour * 60 + now.minute
for t, where, remark in sorted(out, key=lambda o: (o[0] < 240, o)):   # sailings before 04:00 go last
    label = 'after midnight' if t < 240 <= clock else 'gone' if t < clock else 'next'
    print(f'{t // 60:02d}:{t % 60:02d}', label, where, 'remark', remark or '-')
"
```

For another date set `day = dt.date(YYYY, M, D)` and ignore `gone` / `next`. Sailings before
04:00 are printed last and labelled `after midnight`: they are the last boats of the night and
have not gone yet. If you run the helper between midnight and 04:00, those rows are compared
with the clock, and they belong to the day type of the day before: set `day` to yesterday for
them. The same helper reads Sun Ferry's own timetable files.

- **Columns**: most timetables have `Direction`, `Service Date`, `Service Hour`, `Remark`. Two
  name the time column `Timetable`; the Tai O file has `Service Date`, `Bound`, `From`, `Time`,
  `Remarks`; the water taxi file adds `Route`. The helper reads all of these
- **Times are free text**: `7:10 a.m.`, `12:00 noon`, `6.20 p.m.`, `10.40 am`, `12:30:00 a.m.`,
  `7 p.m.`, with stray spaces. One file has `To be operated according to demand` instead of a time
- **Remark numbers** are written `1`, `1.0` or `1,2`. Their meaning is **different in every
  file** and is only in the specification PDF (linked at the end), which also names the operator,
  the boarding piers and the journey time of each service. For a route that is not in the table
  below, read the PDF or show the number as "see remark". Never guess

| Key | Timetable remarks (from TD's specification) |
|-----|---------------------------------------------|
| `central_cc` | `1` ordinary ferry, freight allowed · `2` Mondays to Fridays only · `3` ordinary ferry, Saturdays only · `4` ordinary ferry, Mondays to Fridays only · `5` a fast ferry for at least 400 passengers is used on Mondays to Fridays · `6` next calendar day |
| `central_mw` | `1` next calendar day · `2` a fast ferry for at least 400 passengers is used |
| `pc_mw_cmw_cc` | `1` ends at Peng Chau · `2` ends at Cheung Chau, Mondays to Fridays only · `3` ends at Mui Wo |
| `central_ysw` | `1` Saturdays only · `2` next calendar day |
| `central_skw` | `1` additional sailing that may be operated subject to passenger demand |
| `central_pc` | `1` next calendar day |
| `np_hh`, `np_klnc` | `1` Mondays to Fridays only (the rows say `Daily`) |

- On Cheung Chau, rows `2`, `3` and `4` sit under `Mondays to Saturdays`: drop the ones that do
  not run on the day asked about. Rows without `1`, `3` or `4` are taken to be fast ferry
  sailings: the live feed gives them an `H` code and the fare table has only these two ferry
  types, but no file says so in words. The specification gives the journey as about 55 to 60
  minutes by ordinary ferry and 35 to 40 minutes by fast ferry
- Inter-islands rows are single legs (`Mui Wo to Chi Ma Wan`, `Chi Ma Wan to Cheung Chau`). The
  times form chains (Cheung Chau 6:35, Chi Ma Wan 6:52, Mui Wo 7:10), so read a journey past
  several piers as consecutive rows. Direction text has typing slips (`Chueung Chau`, double
  spaces): match loosely
- **Fare tables**: usually `Passenger`, `Service Date`, `Fare (HK$)`, `Remark`, with `Route`,
  `Ferry Type`, `Journey` or `Fare (points)` added on some services. Read the header row every
  time. Fares can carry a `$` sign or be `N/A`. On the Central routes fare remark `1` (return
  tickets) means the first trip must start from the island

```bash
# Adult single fares, Central - Cheung Chau, every day type and ferry type
curl -s "https://www.td.gov.hk/datagovhk_td/ferry-tt-ft/resources/en/ferry_central_cc_faretable_eng.csv" | python3 -c "
import sys, csv, io
for r in csv.DictReader(io.StringIO(sys.stdin.buffer.read().decode('utf-8-sig'))):
    if r['Passenger'].startswith('Single Journey - Adult'):
        print(r['Service Date'].strip(), '|', r['Ferry Type'].strip(), '| HK\$', r['Fare (HK\$)'])
"
```

The Cheung Chau fare depends on the day type **and** the ferry type (`Ordinary Ferry Service -
Ordinary Class`, `... - Deluxe Class`, `Fast Ferry Service`): pair it with the sailing's remark.

## Sun Ferry: live ETA 新渡輪

```bash
curl -s "https://www.sunferry.com.hk/eta/?route=CECC"
```

| `route` | Direction | 方向 |
|---------|-----------|------|
| `CECC` | Central → Cheung Chau | 中環 → 長洲 |
| `CCCE` | Cheung Chau → Central | 長洲 → 中環 |
| `CEMW` | Central → Mui Wo | 中環 → 梅窩 |
| `MWCE` | Mui Wo → Central | 梅窩 → 中環 |
| `NPHH` | North Point → Hung Hom | 北角 → 紅磡 |
| `HHNP` | Hung Hom → North Point | 紅磡 → 北角 |
| `NPKC` | North Point → Kowloon City | 北角 → 九龍城 |
| `KCNP` | Kowloon City → North Point | 九龍城 → 北角 |

These are the codes that answered when this skill was written. No code was found for the
inter-islands service. One direction per call; lower case also works.

```json
{
  "type": "ETA", "version": "1.1", "generated_timestamp": "2026-12-09T17:03:06+08:00",
  "data": [
    { "routecode": "CECC", "route_en": "Central - Cheung Chau", "route_tc": "中環 - 長洲", "route_sc": "中环 - 长洲",
      "vesselcode": "CHAO", "depart_time": "16:15", "eta": null, "lat": null, "lng": null,
      "rmk_en": null, "rmk_tc": null, "rmk_sc": null, "date_timestamp": "2026-12-09T17:03:06+08:00" },
    { "routecode": "CECCH", "route_en": "Central - Cheung Chau", "route_tc": "中環 - 長洲", "route_sc": "中环 - 长洲",
      "vesselcode": "XMZ3", "depart_time": "16:45", "eta": "17:19", "lat": "22.265363", "lng": "114.077300",
      "rmk_en": null, "rmk_tc": null, "rmk_sc": null, "date_timestamp": "2026-12-09T17:03:06+08:00" }
  ]
}
```

**Not documented by the provider.** The specification PDF linked from the dataset page returned
HTTP 404. The meanings below come from watching the feed for an evening. Treat them as
observations:

- `depart_time` — scheduled departure, `HH:MM`, no date
- `eta` — expected arrival at the destination pier, `HH:MM`, or `null`
- `lat`, `lng` — the vessel's position as strings in decimal degrees, or `null`. The two North
  Point routes never gave a position
- `routecode` — the code you asked for, or that code plus `H`. On the Cheung Chau route `H`
  appeared on exactly the sailings the timetable does not mark as ordinary ferry, so `CECCH` is
  a fast ferry sailing and `CECC` an ordinary ferry sailing. Mui Wo sailings were always `H`.
  **Codes ending in `H` are rejected as input**
- `vesselcode` — a vessel code. The key is missing on some items
- `rmk_en`, `rmk_tc`, `rmk_sc` — always `null` when checked
- `generated_timestamp` — when the response was built. The feed is updated every minute

Read each item by comparing `depart_time` with the time now:

| `depart_time` | `eta` | Read it as |
|---------------|-------|------------|
| later than now | `null` | the next scheduled departure. It has not left |
| earlier than now | a time | at sea. It should arrive at `eta` |
| earlier than now | `null` | arrived in the last few minutes, or a boat the feed is not tracking |

- **A `depart_time` in the past is normal.** Never present it as the next boat without comparing
  it with the current time. `depart_time` has no date, so soon after midnight a value such as
  `23:30` is yesterday evening's boat
- While a boat was at sea the feed often listed only that boat, not the departure after it. Take
  the next departure from the timetable and use the feed to add "the 17:20 boat is at sea and
  should arrive at 18:10"
- The list holds between one and three items when boats are running. If it is empty, or the host
  does not answer, use the timetable. The host twice dropped every connection for a few minutes
  during testing, while one address was sending it about 100 requests an hour: one call per
  question, no polling
- An unknown code answers **HTTP 500** with `{"code":"422","message":"Invalid route code"}`

## Sun Ferry: its own timetable and fare files

```bash
curl -s "https://www.sunferry.com.hk/eta/timetable/SunFerry_{KEY}_timetable_eng.csv"
curl -s "https://www.sunferry.com.hk/eta/faretable/SunFerry_{KEY}_faretable_eng.csv"
```

`{KEY}` is `central_cheungchau`, `central_muiwo`, `interislands`, `northpoint_hunghom` or
`northpoint_kowlooncity`. Replace `eng` with `cht` (繁體) or `chs` (简体). Each file is under 15 KB.
Some start with a byte order mark and some do not: always decode as `utf-8-sig`.

- Timetable columns are `Direction`, `Service Date`, `Service Hour`, `Remark`, as in TD's files,
  with a few more day types (`Saturdays except public holidays`, `Saturdays Sundays and public
  holidays`)
- The Mui Wo timetable was replaced on 11 Dec 2026 in another layout: the last column is named
  `remarks` and is empty on every row, cells are quoted, and times are on a 24-hour clock with
  the suffix kept (`00:30 a.m.`, `16:00 p.m.`). The helper above reads both layouts
- **The `Remark` numbers have no published legend** (the specification link is dead) and are not
  TD's numbers: the same sailing can carry a different number in the two files. Do not explain them
- Fare columns: `Passenger`, `Service Date`, `Ferry Type`, `Fare (HK$)`, `Remark` for Cheung Chau
  and Mui Wo; `Route`, `Passenger`, `Fare (HK$)`, `Remark` for inter-islands; `Passenger`,
  `Service Date`, `Fare`, `Remark` for the North Point routes, where a fare can be the text `Free`
- Use these files to cross-check TD's (see "Which source"), not on their own

## Hong Kong & Kowloon Ferry (HKKF) 港九小輪

```bash
curl -s "https://www.hkkfeta.com/opendata/route/"                       # the four routes
curl -s "https://www.hkkfeta.com/opendata/pier/{PIER_ID}"                # one pier, 1 to 6
curl -s "https://www.hkkfeta.com/opendata/eta/{ROUTE_ID}/{DIRECTION}"    # boats at sea now
curl -s "https://www.hkkfeta.com/opendata/time_table/{ROUTE_ID}/{DIRECTION}"   # CSV
curl -s "https://www.hkkfeta.com/opendata/fare_table/{ROUTE_ID}"         # CSV
```

| `ROUTE_ID` | Route | 航線 | Central pier |
|------------|-------|------|--------------|
| `1` | Central ⇄ Sok Kwu Wan | 中環往來索罟灣 | Central Pier 4 中環4號渡輪碼頭 |
| `2` | Central ⇄ Yung Shue Wan | 中環往來榕樹灣 | Central Pier 4 中環4號渡輪碼頭 |
| `3` | Central ⇄ Peng Chau | 中環往來坪洲 | Central Pier 6 中環6號渡輪碼頭 |
| `4` | Peng Chau ⇄ Hei Ling Chau | 坪洲往來喜靈洲 | (leaves from Peng Chau) |

`DIRECTION` is `outbound` (from the route's origin: from Central, or from Peng Chau on route 4)
or `inbound` (back towards the origin). `PIER_ID`: `1` Central Pier 4, `2` Central Pier 6,
`3` Yung Shue Wan, `4` Peng Chau, `5` Sok Kwu Wan, `6` Hei Ling Chau.

The JSON answers share `type`, `version`, `generated_timestamp` and `data`. `route/` gives
`route_id`, `route_name_en/tc/sc`, `origin_en/tc/sc`, `destination_en/tc/sc`. `pier/{id}` gives
one object with `pier_id`, `name_en/tc/sc`, `lat`, `long` (numbers).

```json
{ "type": "ETA", "version": "1.2", "generated_timestamp": "2026-12-09T17:03:29+08:00",
  "data": [ { "route_id": 1, "direction": "outbound", "date": "2026-12-09",
              "session_time": "16:50:00", "ETA": "2026-12-09T17:19:00+08:00" } ] }
```

- `session_time` — the scheduled departure of that sailing (`HH:MM:SS`), on `date`
- `ETA` — expected arrival at the other end, ISO 8601 with `+08:00`. The key is upper case
- **`data` holds only ferries that are running.** A sailing appeared a few minutes after its
  departure time and disappeared on arrival. `data: []` is the usual answer, also in the daytime,
  and it does not mean the service has stopped. Some sailings never appeared at all
- So the ETA call answers "when will the boat that left at 17:20 arrive", not "when is the next boat"

**HKKF's own timetable CSV.** One header row and one data row per call, with a byte order mark.
Columns: `route id/航綫`, `direction/方向`, `origin_en`, `出發碼頭`, `出发码头`, `destination_en`,
`目的地碼頭`, `目的地码头`, `remarks_en`, `附註`, `附注`, `Monday to Saturday/星期一至星期六`,
`Sunday and Public Holidays/星期日及公眾假期`. Origin and destination describe the route, not the
direction: the `inbound` file still says origin `Central`. Each day column holds the whole day
as one string, `['{02:30}', '*06:30', '07:00', ..., '^00:30']`, in 24-hour time.

```bash
curl -s "https://www.hkkfeta.com/opendata/time_table/2/outbound" | python3 -c "
import sys, csv, io, re, datetime as dt
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
holiday = False                          # True on a public holiday (ask hk-holidays)
row = next(csv.DictReader(io.StringIO(sys.stdin.buffer.read().decode('utf-8-sig'))))
col = [k for k in row if k.startswith('Sunday' if holiday or now.weekday() == 6 else 'Monday')][0]
legend = re.findall(r'>([^<>]+)<', row['remarks_en'].replace('&nbsp;', ' ')) or [row['remarks_en']]
print('Legend:', ' | '.join(s.strip() for s in legend))
for item in re.findall(r\"'([^']+)'\", row[col]):
    m = re.search(r'(\d{2}):(\d{2})', item)
    print(m[0], 'marks:', re.sub(r'[\d:\s]', '', item) or '-')
"
```

- **Marks differ by route**, so read the legend of the same file. `^` is the last sailing on
  every route. `{ }` means "Saturdays only" on route 2 but "no freight" on route 3. `@` on
  route 1 is "Optional Service" (必要時加班服務). The data uses `🞁` where the legend prints `▲`
- The remarks cells contain leftover HTML (`rgb(0, 0, 0); background-color: ...`). The snippet
  keeps only the text
- The list is in sailing order. A time after midnight at the end (`^00:30` after `23:30`) leaves
  after midnight at the end of that day. An early time at the start (`{02:30}`) is that morning

**HKKF's own fare CSV.** Columns `type/票種`, `Monday to Saturday/星期一至星期六`,
`Sunday and Public Holidays/星期日及公眾假期`. Rows: `month_ticket/月票`,
`student_month_ticket/學生月票`, `multi-ride_ticket/多程票` (one price only, so the row is short),
`adult/成人`, `child (aged 3 or above but under 12)/...`, `elderly (aged 65 or above) or
disabled/...`, `child under 3 (accompanied by adult)/...`. Values are HK$ numbers, `Free 免費`,
or `--` where a ticket does not exist. It has no return tickets, bicycle or freight fares; TD's
file does.

A wrong ID or direction answers HTTP 422 with `{"status": "422", "Message": "Incorrect parameter"}`.
Keep the trailing slash on `route/`: without it the server answers a redirect. Responses are
labelled `text/html` although the body is JSON.

## Star Ferry 天星小輪

```bash
curl -sL "https://www.starferry.com.hk/sites/default/files/upload/open_data/csv/ferry_sf_central_tsimshatsui_timetable_eng.csv"
curl -sL "https://www.starferry.com.hk/sites/default/files/upload/open_data/csv/ferry_sf_central_tsimshatsui_faretable_eng.csv"
```

Use `wanchai_tsimshatsui` for the Wan Chai route, and `_chi.csv` (繁體) or `_chi1.csv` (简体).
**`-L` is required**: the address answers with a redirect to a content delivery host.

- The files start with a byte order mark and **several preamble rows** (service name, `Operator:`,
  `Boarding location:`, `Journey time:`, and in the fare file a multi-line `Remarks:` cell with
  the numbered notes, then `Last updated on ...`) before the real header row. Find the row whose
  first cell is `Direction` (timetable) or `Passenger` (fares) and read from there
- **The timetable gives frequencies, not departure times**: `Direction`, `Service Date`,
  `Service Hour` (`7:25am-9:55am`), `Frequency (minutes)` (`6`, or a range written `6 -- 8`).
  Answer "about every 6 to 8 minutes until 11:30pm", never a clock time for the next boat
- Fare columns are one per day type and deck, with a line break inside the header cell
  (`Mon – Fri  (Except Public Holidays)` / `Upper Deck Fare(HK$)`). The Wan Chai file has one fare
  per day type. The last column holds the note numbers explained in the preamble
- Fares are priced `Mon – Fri` against `Sat, Sun & Public Holidays`: Saturday costs the same as
  Sunday. The Wan Chai timetable groups `Mon – Sat` against `Sun & Public Holidays`

## Route list, piers and kaito: JSON_FERRY.json

```bash
curl -s "https://static.data.gov.hk/td/routes-fares-geojson/JSON_FERRY.json"
```

About 410 KB of GeoJSON with a byte order mark: do not read it whole. One `Point` feature per
route, direction and pier. Filter it:

```bash
curl -s "https://static.data.gov.hk/td/routes-fares-geojson/JSON_FERRY.json" | python3 -c "
import sys, json
WANT = 'Po Toi'                          # part of a route or pier name, English or Chinese
for f in json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))['features']:
    p = f['properties']
    if WANT in p['routeNameE'] + p['routeNameC'] + p['stopNameE'] + p['stopNameC']:
        lng, lat = f['geometry']['coordinates']
        print(p['routeId'], p['routeNameE'], '| dir', p['routeSeq'], 'stop', p['stopSeq'], p['stopNameE'], p['stopNameC'],
              lat, lng, '| min', p['journeyTime'], '| fullFare', p['fullFare'], '|', p['hyperlinkE'])
"
```

Properties (from the data specification): `routeId`; `routeNameE/C/S`; `locStartNameE/C/S` and
`locEndNameE/C/S`; `journeyTime` (the unit is not stated; the values match TD's journey times in
minutes); `fullFare`; `serviceMode` (`R` regular, `T` regular and specific time); `specialType`
(`0` not applicable, `1` time or day specific service, `2` separate fare for weekends and public
holidays, `3` both); `hyperlinkE/C/S` ("headway hyperlink": TD's web page for the service);
`lastUpdateDate`; `routeSeq` (`1` outbound or circular, `2` inbound); `stopSeq`; `stopId`;
`stopPickDrop` (`1` drop-off only, `2` pick-up only, `3` both); `stopNameE/C/S`.
`geometry.coordinates` is `[longitude, latitude]`. `district` holds `OUTLYING`, `INNER` or `KAITO`
for ferries; the specification does not define these values.

- **`fullFare` is not today's fare.** On every route compared with a fare table (Cheung Chau,
  Mui Wo, Peng Chau, Yung Shue Wan, Sok Kwu Wan, Star Ferry) it equalled the **Sunday and public
  holiday** adult fare (ordinary class or upper deck), which is too high on weekdays. Quote fares
  from a fare table. Use `fullFare` only for kaito and other routes with no fare table, and call
  it "the listed full fare"
- Use this file for **which pier** (names include the pier number, e.g. `Central Pier No. 5 at Man
  Kwong Street` 民光街中環五號碼頭), pier coordinates, and to find out whether a route exists
- Kaito routes have no timetable file in open data. Give the route, piers, journey time and the
  `hyperlinkE` page, and say you cannot list the sailing times
- The same service can appear under several `routeId` values (short workings, branches)
- [references/routes.md](references/routes.md) lists every `routeId` with its piers, so most
  "which pier" questions need no download

## Cross-boundary ferries: Macau and the Mainland 港澳碼頭 / 中港碼頭

```bash
curl -s "https://www.mardep.gov.hk/e_files/en/opendata/arrival_en.csv"    # arriving in Hong Kong
curl -s "https://www.mardep.gov.hk/e_files/en/opendata/depart_en.csv"     # leaving Hong Kong
# 繁體中文: .../e_files/hk/opendata/arrival_tc.csv and depart_tc.csv    简体: .../e_files/sc/opendata/arrival_sc.csv and depart_sc.csv
```

A few KB each, **pipe-delimited** (`|`), with a byte order mark and CRLF line ends:

```
Departure Time|Destination|Operator|Terminal|Berth|Status
2026-12-09 16:30|MACAO (TAIPA)|COTAI WATER JET|MFT|7|DEPARTED
2026-12-09 17:30|ZHU HAI|TURBOJET|CFT|4|
```

The arrival file has `Arrival Time|Origin|Operator|Terminal|Berth|Status`.

| Column | Meaning |
|--------|---------|
| `Departure Time` / `Arrival Time` | scheduled time, `YYYY-MM-DD HH:MM` |
| `Destination` / `Origin` | upper-case place: `MACAO` 澳門, `MACAO (TAIPA)` 澳門氹仔, `ZHU HAI` 珠海, `ZHONG SHAN` 中山, `SHEKOU` 蛇口, `NAN SHA` 南沙 were seen. The specification lists many more spellings and the live files use some it does not list, so match on part of the name (`MACAO`) |
| `Operator` | `TURBOJET` 噴射飛航, `COTAI WATER JET` 金光飛航, `CKS` 珠江客運 (Chu Kong Passenger Transport). `S.S.H.L` is Sky Shuttle Helicopters: those rows, at berth `P1`, are helicopter flights. The specification also lists `CMS`, `TJ` and `ZHUHAIHS` |
| `Terminal` | `MFT` Hong Kong – Macao Ferry Terminal 港澳碼頭, `CFT` China Ferry Terminal 中港碼頭 |
| `Berth` | berth number, or `P1` |
| `Status` | empty until something happens, then `ARRIVED` 已抵達 (arrival file), `DEPARTED` 已開航 (departure file), `DELAYED` 延遲 or `CANCELLED` 已取消 |

```bash
# Has the Macau ferry arrived? Arrivals from Macau, newest last
curl -s "https://www.mardep.gov.hk/e_files/en/opendata/arrival_en.csv" | python3 -c "
import sys
for line in sys.stdin.buffer.read().decode('utf-8-sig').splitlines()[1:]:
    when, place, operator, terminal, berth, status = line.split('|')
    if 'MACAO' in place:
        print(when, place, operator, terminal, 'berth', berth, status or 'not yet')
"
```

- **A rolling board, not the day's timetable.** It holds roughly the last four hours and the
  sailings still to come. Later sailings are added during the day: the early morning file ended
  with a 20:00 departure while the evening file listed sailings up to 22:30. Do not answer "the
  last boat to Macau today is ..." from it. Say "the last one listed so far"
- An empty `Status` on a sailing whose time has passed means no update yet, not "on time"
- `DELAYED` comes with no new time
- The Chinese files translate the place, operator, terminal and status; the layout is the same
- The dataset page says "every 5 minutes"; the files changed about every 10 minutes when watched.
  The `Last-Modified` response header (GMT) shows when
- Only sailings at these two terminals. No fares, no vessel names, no seat availability, and
  nothing about the Hong Kong-Zhuhai-Macao Bridge (see `hk-border`)

## Edge Cases

- **Schedules, not promises.** None of these files knows about typhoon signals, fog, extra holiday
  sailings or a cancelled trip. In bad weather tell the user to check the operator's notices
  (`hk-weather` has the warning signals)
- **No live feed** for Star Ferry, Discovery Bay, Ma Wan, Tai O, kaito and the inter-islands
  service. Fortune Ferry publishes an ETA feed but its host blocks non-browser clients, so it is
  not covered: use TD's files (`c_hh`, `np_ktak`, `tm_tc_slw_to`, `WaterTaxi`) for its routes
- **Concession fares.** The fare tables list child, elderly and disabled fares as published. Of
  the files checked, only Star Ferry's mention the Government's HK$2 concession scheme, so the
  fare an elderly or disabled passenger actually pays can be lower than the listed one
- Space calls to the operators' hosts about a second apart

## Presentation Guidelines

- Lead with the answer: "Next boat Central → Cheung Chau: 18:45 (ordinary ferry, about 55 to 60
  minutes), then 19:00 (fast ferry)", then the pier and the fare for that day type
- Say the day type you used ("weekday timetable", "Sunday and public holiday timetable")
- Use 24-hour times in the answer and name the pier with its number (Central Pier No. 5 中環五號碼頭)
- Mark live information as live ("at sea, expected 18:10") and timetable times as scheduled
- For "last boat", give the last sailing and the one before it, and mention after-midnight sailings
- For cross-boundary ferries give the time, place, operator, terminal and berth, and the status
  in the provider's word

Sources (all published through DATA.GOV.HK; name the operator or department when you quote the data):
Transport Department ([schedules and fare tables](https://data.gov.hk/en-data/dataset/hk-td-wcms_8-ferry-services-tt-ft), [their specification with the remark legends](https://www.td.gov.hk/datagovhk_td/ferry-tt-ft/resources/en/dataspec/franchised_and_licensed_ferry_time_and_fare_tables_dataspec_eng.pdf), [routes and fares GeoJSON](https://data.gov.hk/en-data/dataset/hk-td-tis_23-routes-fares-geojson), [its specification](https://static.data.gov.hk/td/routes-fares-geojson/dataspec/ptroutefare_geojson_dataspec.pdf));
Sun Ferry Services Company Limited ([ETA](https://data.gov.hk/en-data/dataset/sunferry-eta-eta), [timetables](https://data.gov.hk/en-data/dataset/sunferry-timetables-timetables), [fares](https://data.gov.hk/en-data/dataset/sunferry-faretables-faretables));
Hong Kong & Kowloon Ferry Limited ([dataset](https://data.gov.hk/en-data/dataset/hkkf-hkkfdata-hkkf-eta-data), [API specification](https://www.hkkfeta.com/datagovhk/HKKF_ETA_API_Specification.pdf), [data dictionary](https://www.hkkfeta.com/datagovhk/HKKF_ETA_Data_Dictionary.pdf));
The "Star" Ferry Company, Limited ([dataset](https://data.gov.hk/en-data/dataset/starferry-starferry-ferry-service-timetables-and-fare-tables-of-star-ferry));
Marine Department ([departures](https://data.gov.hk/en-data/dataset/hk-md-mardep-crossboundaryferryservices-depart), [arrivals](https://data.gov.hk/en-data/dataset/hk-md-mardep-crossboundaryferryservices-arrive), [specification](https://www.mardep.gov.hk/datagovhk/Dataspec_crossboundary_ferry_services_arrive_depart_en.pdf)).
