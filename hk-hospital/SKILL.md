---
name: hk-hospital
description: Query real-time A&E (Accident & Emergency) waiting times at Hong Kong public hospitals from the Hospital Authority. Use when the user asks about emergency room wait times, which hospital has the shortest queue, A&E waiting times, or any question about going to the emergency department in Hong Kong. Covers all 18 public hospitals with A&E services.
license: MIT
---

# HK Hospital A&E Wait Times

Query real-time emergency department waiting times from the Hospital Authority (醫管局). No API key needed.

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
- `updateTime` — Last update, `D/M/YYYY h:mmAM/PM` in Hong Kong time

**Special value**: `t1wt` and `t2wt` can be the text `"Managing multiple resuscitation cases"`
instead of a time (with `manageT1case` / `manageT2case` set to `N/A`). Report it as-is and warn
that waits at that hospital will be long.

## Parsing Wait Times

```python
import re

def to_minutes(text):
    """'18 minutes' -> 18, '1.5 hours' -> 90, 'less than 15 minutes' -> 15, otherwise None."""
    m = re.search(r'([\d.]+)\s*(minute|hour)', text)
    if not m:
        return None
    return float(m.group(1)) * (60 if m.group(2) == 'hour' else 1)
```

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

## Presentation Guidelines

- Most people asking are category III–V patients: sort by `t3p50`, or by `t45p50` for minor complaints
- Show both the median (`p50`) and the long tail (`p95`)
- A wait of `0 minute` / `0 hour` means nobody is waiting. St John Hospital is on Cheung Chau,
  so it often shows zero: do not recommend it to someone who is not on the island
- Use 🟢 (<30 min), 🟡 (30–60 min), 🔴 (>60 min) for the category III median
- Always show the update time
- If the user is in a specific area, suggest nearby hospitals (combine with hk-geodata)
- Remind users that triage decides the order: critical cases are always seen first, whatever the listed wait
- For Chinese output, use the 繁體中文 endpoint

Source: Hospital Authority. Field definitions follow the
[Data Specification for A&E Waiting Time](https://www.ha.org.hk/opendata/Data-Specification-for-A&E-Waiting-Time-en.pdf).
