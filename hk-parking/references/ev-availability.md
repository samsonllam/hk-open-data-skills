# EV Charger Availability File: Fields

Written by hand from live responses. The Environmental Protection Department publishes no data
dictionary for this file, so this page lists only what the values themselves show and how the
Department's own 充電站 web page (same host) displays the same fields. Anything else in the file
is not documented by the provider: leave it out.

The file is `/resource/ev_charger_avail/evca_ver_1_0.json` on `ev-charger.epd.gov.hk`: about
4 MB, no filter parameter. Download it with the loop in `SKILL.md`, which retries an incomplete
copy.

## Shape

```json
{
  "lastUpdateDate": "2026-12-09T16:56:25.596+0800",
  "data": [{
    "carParkEName": "North Point Government Offices (GOLDWAY PARKING LIMITED)",
    "carParkCName": "北角政府合署 (金偉停車場有限公司)",
    "carParkEAddress": "Car park on Portions of the Ground Floor and the Basement of North Point Government Office, No. 333 Java Road, North Point, Hong Kong",
    "carParkCAddress": "北角渣華道333號, 北角政府合署地下及地庫部分地方",
    "location": { "lat": 22.29227472768753, "lng": 114.2084106387008 },
    "openingHoursEn": "Mon-Fri: 19:00 - following day 07:00\nSat,Sun & PH: 00:00 - next W/D 07:00 ",
    "openingHoursCh": "星期一至五: 19:00至翌日07:00\n星期六,日及假期: 00:00至下一工作日07:00",
    "numOfCharger": 29,
    "availableCharger": 0,
    "isEnable": true,
    "chargerTotalByCombinations": [{
      "typeEName": "Medium Charger (<20kW )",
      "typeCName": "中速充電器 (<20kW )",
      "numOfCharger": 29,
      "availableCharger": 0,
      "chargingFeeByEnergy": "3",
      "chargingFeeByEnergyUnit": 1000,
      "chargingFeeByTime": null,
      "chargingFeeByTimeUnit": null,
      "idleChargingFee": null,
      "idleChargingFeeUnit": null
    }],
    "chargerStandardAll": "IEC 62196",
    "chargerOperatorAll": "Hong Kong EV Power Limited (EPD);香港電動能源有限公司 (環保署)",
    "lastUpdateDate": "Dec 9, 2026, 4:55:01 PM"
  }]
}
```

## Fields

| Field | Reading |
|-------|---------|
| top-level `lastUpdateDate` | When the file was generated, ISO 8601 with `+0800`. Copies fetched over half an hour were between a few seconds and 10 minutes old |
| `carParkEName`, `carParkCName` | Site name. Equal to `LOCATION_EN` / `LOCATION_TC` in the CSDI layer for all but a handful of sites |
| `carParkEAddress`, `carParkCAddress` | Address |
| `location.lat`, `location.lng` | WGS84 position |
| `openingHoursEn`, `openingHoursCh` | Opening hours as text, with `\n` between day groups. `24-hour` / `全日` for most sites |
| `openningHours` | The same hours as a structured list. The key is misspelled in the file. Its weekday numbering is not documented: use the text fields |
| `numOfCharger` | Chargers at the site |
| `isEnable` | `true` when the site reports real-time availability. `false` for about 6 sites in 10 when checked |
| `availableCharger` | Chargers free now when `isEnable` is `true`; `null` when it is `false`. The Department's page shows `0` as full (已滿), `1` or more as available (尚有), and anything else as no real-time information (沒有實時資訊) |
| `chargerTotalByCombinations[]` | The site's chargers split into groups. One charger type can appear in several groups: add them up by type |
| `…[].typeEName`, `typeCName` | `Standard Charger (<7kW )` / `標準充電器 (<7kW )`, `Medium Charger (<20kW )` / `中速充電器 (<20kW )`, `Quick Charger (<100kW)` / `快速充電器 (<100kW)`, `Fast Charger (>=100kW)` / `高速充電器 (>=100kW)`. The spaces inside the brackets are in the data |
| `…[].numOfCharger`, `availableCharger` | Chargers in the group and how many are free. `availableCharger` can be `null` for a group even at a site that reports availability |
| `chargerStandardAll` | Socket standards at the site, separated by `;` (`IEC 62196`, `CCS Combo Type 2`, `BS 1363`, `CHAdeMO`, `GB/T`) |
| `chargerOperatorAll` | Operators at the site, English and Chinese names together, separated by `;` |
| per-site `lastUpdateDate` | Text such as `Dec 9, 2026, 4:55:01 PM`, Hong Kong time. The same on every site, so it does not show when one site last reported |

## Fees: not documented

Some groups carry fee fields:

| Field | Seen |
|-------|------|
| `chargingFeeByEnergy` + `chargingFeeByEnergyUnit` | Fee as a string (`"3"`, `"2.7"`, or a range `"2.8-3.5"`); the unit is `1000` wherever present |
| `chargingFeeByTime` + `chargingFeeByTimeUnit` | Fee as a string (`"20"`, `"0"`); the unit is `3600` or `1800` |
| `idleChargingFee` + `idleChargingFeeUnit` | Fee as a string; the unit is `60`, `300`, `900`, `1800` or `3600` |

Most groups have no fee at all. The file names no currency and no unit. The numbers fit Hong
Kong dollars per 1000 Wh (one kWh) and per a number of seconds (3600 for an hour, 60 for a
minute), but that is a reading, not something the provider states. If you quote a fee, give the raw figure, say that the unit
is not stated, and send the user to the operator. The Department's page marks fees as
"information provided by CPO, subject to official announcements" (資訊由營運商提供，一切以官方公佈為準).

## Traps

- **An incomplete download fails to parse.** About one download in four was a short body or
  ended with the tail of a newer copy. Retry; never use a copy that does not parse
- **`0` outside opening hours is not "all in use".** Government office car parks that open to
  the public only from 19:00 on weekdays all read `availableCharger: 0` at 17:00 on a weekday.
  Compare the time with the opening hours and say the site is closed to the public
- `null` means no information. It never means zero
- The file is not in the DATA.GOV.HK historical archive, so earlier copies cannot be fetched
