---
name: hk-holidays
description: Query Hong Kong public holidays and calendar events from the 1823 government hotline. Use when the user asks about public holidays in Hong Kong, when the next holiday is, whether a specific date is a holiday, long weekends, or festival dates. Covers all gazetted general holidays in English and Chinese.
license: MIT
---

# HK Holidays Skill

Query Hong Kong public (general) holidays. No API key needed.

## API Endpoints

```bash
# English
curl -s "https://www.1823.gov.hk/common/ical/en.json"
# 繁體中文
curl -s "https://www.1823.gov.hk/common/ical/tc.json"
# 简体中文
curl -s "https://www.1823.gov.hk/common/ical/sc.json"
```

## Response Format

```json
{
  "vcalendar": [{
    "vevent": [
      {
        "dtstart": ["20260101", { "value": "DATE" }],
        "dtend": ["20260102", { "value": "DATE" }],
        "uid": "20260101@1823.gov.hk",
        "summary": "The first day of January"
      }
    ]
  }]
}
```

**Fields per event**:
- `dtstart[0]` — Holiday date (`YYYYMMDD`)
- `dtend[0]` — The day after (exclusive end)
- `summary` — Holiday name

**The response starts with a UTF-8 byte order mark (BOM).** A plain `json.load()` or
`JSON.parse()` fails on it. Decode as `utf-8-sig` (Python) or strip the leading `﻿` first.

## Parsing

```bash
curl -s "https://www.1823.gov.hk/common/ical/en.json" | python3 -c "
import sys, json
from datetime import datetime, date
d = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
events = d['vcalendar'][0]['vevent']
today = date.today().strftime('%Y%m%d')
upcoming = sorted((e for e in events if e['dtstart'][0] >= today), key=lambda e: e['dtstart'][0])
print('Upcoming holidays:')
for e in upcoming[:5]:
    dt = datetime.strptime(e['dtstart'][0], '%Y%m%d').date()
    print(f'  📅 {dt:%a %d %b %Y} (in {(dt - date.today()).days}d): {e[\"summary\"]}')
"
```

## Tips

- The feed covers about three calendar years (last year, this year and next year once gazetted).
  If the year the user asks about is missing, say so rather than guessing
- Every Sunday is also a general holiday but is **not** listed in the feed
- Saturdays are not holidays. Whether a Saturday is a working day depends on the employer
- To find long weekends, look for holidays that fall on a Friday or Monday, or next to another holiday
- General holidays (17 days, for banks, schools and government) differ from statutory holidays
  under the Employment Ordinance. This feed lists general holidays
- For Chinese festival names, use the TC endpoint
