---
name: hk-border
description: Check how busy immigration clearance is at Hong Kong's land boundary control points with Shenzhen, Zhuhai and Macao, from the Immigration Department. Use when the user asks about the queue or waiting time at Lo Wu, Lok Ma Chau, Lok Ma Chau Spur Line, Huanggang, Shenzhen Bay, Heung Yuen Wai, Man Kam To, Sha Tau Kok or the Hong Kong-Zhuhai-Macao Bridge, which crossing is least busy, whether a control point is open now, or 過關 / 口岸 / 北上 / 返大陸排隊 questions. Gives a busy level (normal, busy, very busy), not a number of minutes.
license: MIT
---

# HK Border Skill

Live waiting time status at the land boundary control points, from the Immigration Department (入境事務處). No API key needed.

The feed gives a **status level**, not minutes. Say "normal" or "busy", never "12 minutes".

## API Endpoints

```bash
# Hong Kong residents 香港居民
curl -s "https://secure1.info.gov.hk/immd/mobileapps/2bb9ae17/data/CPQueueTimeR.json"
# Visitors 訪客
curl -s "https://secure1.info.gov.hk/immd/mobileapps/2bb9ae17/data/CPQueueTimeV.json"
```

Pick the file that matches the traveller: the two files use different thresholds. If you do not know which the user is, ask or show both.

## Response Format

One object keyed by control point code:

```json
{
  "HGP": { "arrQueue": 0, "depQueue": 0 },
  "LWS": { "arrQueue": 99, "depQueue": 99 }
}
```

- `arrQueue` — status for **arrival** (entering Hong Kong 入境)
- `depQueue` — status for **departure** (leaving Hong Kong 出境)

Both are integer status codes:

| Code | Meaning | Residents file | Visitors file |
|------|---------|----------------|---------------|
| `0` | Normal | generally under 15 minutes | generally under 30 minutes |
| `1` | Busy | generally under 30 minutes | generally under 45 minutes |
| `2` | Very busy | generally 30 minutes or more | generally 45 minutes or more |
| `4` | System under maintenance | no status available | no status available |
| `99` | Non service hours | the control point is closed | the control point is closed |

## Control Point Codes

| Code | Control point | 口岸 |
|------|---------------|------|
| `HGP` | Huanggang | 皇崗 |
| `HYW` | Heung Yuen Wai | 香園圍 |
| `HZM` | Hong Kong-Zhuhai-Macao Bridge | 港珠澳大橋 |
| `LMC` | Lok Ma Chau | 落馬洲 |
| `LSC` | Lok Ma Chau Spur Line | 落馬洲支線 |
| `LWS` | Lo Wu | 羅湖 |
| `MKT` | Man Kam To | 文錦渡 |
| `SBC` | Shenzhen Bay | 深圳灣 |
| `STK` | Sha Tau Kok | 沙頭角 |

The data dictionary lists `LMC` as a required key, but the live files do not contain it:
archived copies from early October 2026 have `LMC` and no `HGP`, and copies from November 2026
on have `HGP` and no `LMC`. Read the keys that are present and never assume one exists.

**"Lok Ma Chau" is ambiguous.** The Immigration Department's own daily statistics last list a
"Lok Ma Chau" control point on 12 October 2026 and list "Huanggang" from the same day on.
So for the road crossing people still call Lok Ma Chau 落馬洲, read `HGP`. The rail crossing at
Lok Ma Chau MTR station is `LSC` (Lok Ma Chau Spur Line 落馬洲支線). If the user does not say
which, show both.

## Edge Cases

- **No timestamp in the body.** The only freshness signal is the HTTP `Last-Modified` header.
  The files are refreshed every 15 minutes:
  ```bash
  curl -sI "https://secure1.info.gov.hk/immd/mobileapps/2bb9ae17/data/CPQueueTimeR.json" | grep -i last-modified
  ```
  The header is in GMT. Add 8 hours for Hong Kong time.
- **`99` is "closed now", not "no data".** Most control points close overnight. Opening hours are
  not in the feed, so do not state them: say the control point is outside service hours now.
- **`4` means unknown.** Do not read it as busy or as closed.
- **`0` is by far the most common value.** In archived copies from 20 days, `1` appeared once
  and `2` never. Do not present `0` as a guarantee of a short wait at peak times
- **Three levels only.** `0` covers everything up to the "normal" threshold, so two control
  points that both read `0` cannot be ranked against each other.
- **Land crossings only.** The airport, the Express Rail Link at West Kowloon and the ferry
  terminals are not in this feed.
- The path contains an opaque folder name (`2bb9ae17`). If both files return 404, the address
  has moved: look up the current one on the dataset page below.

## Presentation Guidelines

- Name the direction: "departure (leaving Hong Kong)" for someone heading north, "arrival" for
  someone coming back
- Give the level with the provider's wording, including "generally": e.g. "Lo Wu, departure: normal
  (generally under 15 minutes for residents)"
- Use 🟢 normal, 🟡 busy, 🔴 very busy, ⚪ closed or unknown
- Say whether the figures are for residents or visitors
- To compare crossings, list the open ones by level and say that ones with the same level cannot be ranked
- For Chinese output use the 口岸 names above. The data dictionary gives the status wording in English only

Source: Immigration Department. Codes and thresholds follow the
[Data Dictionary for Land Boundary Control Points Waiting Time](https://www.immd.gov.hk/opendata/eng/transport/immigration_clearance/data_dictionary_for_land_boundary_control_points_waiting_time.pdf).
Dataset page: [Land Boundary Control Points Waiting Time](https://data.gov.hk/en-data/dataset/hk-immd-set28-land-boundary-control-points-waiting-time).
