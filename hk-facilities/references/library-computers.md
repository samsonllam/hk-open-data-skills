# Library Computers: parameters, fields and what was seen

Availability of computer facilities at Hong Kong Public Libraries (香港公共圖書館, run by LCSD),
the API documented in `SKILL.md`:

```
https://sls.hkpl.gov.hk/api/cfm-admin-service/open-api/library/selectLibraryPageInfoForPSI
```

It was called from 21:55 on Saturday 12 December 2026 to 00:15 on Sunday 13 December, every
five minutes. The DATA.GOV.HK historical archive keeps no copies of this URL, so an answer from
opening hours could not be looked at: what is said below about an open library comes from the
data specification and from the test entry `MKL`.

## Parameters

All optional and case-sensitive, from the data specification (v1.0), with what the API did when
tested:

| Parameter | Specification | Tested |
|-----------|---------------|--------|
| `language` | `en-US`, `zh-HK` or `zh-CN`. Default `zh-HK` | Without it the answer is 繁體中文. `en`, `tc`, `en-us` and `xx` all return HTTP 200 with `libraryDisplayName`, `district` and `address` set to `null`; the other fields are filled |
| `sizePerPage` | Libraries per page. Default 30. "Specify 9999 to return all libraries in the first page" | Without it 30 libraries are returned out of about 70. `0` and `-1` return `[]` |
| `reqPage` | Page number. Default the first page | Pages start at 1. `0`, and a page past the end, return `[]` |
| `libraryCode` | One library, e.g. `HKCL` | Returns an array with that one library. An unknown code returns `[]`. `hkcl` also worked, though the specification calls the code case-sensitive |

A page parameter that is not a number returns HTTP 200 with an object instead of an array:
`{"code":400,"data":null,"desc":"reqPage Failed to convert property value …"}`. The specification
lists the HTTP codes 200 and 500 only.

Nothing in an answer says how many libraries or pages there are. Use `sizePerPage=9999`.

## Fields

| Field | Type | Meaning (data specification) | Seen |
|-------|------|------------------------------|------|
| `libraryCode` | string | Code of the library | `HKCL`, `CHPL`, `STPL` … |
| `libraryDisplayName` | string | Name of the library | One English name ends with a space |
| `district` | string | District of the library | `Wan Chai District` / `灣仔區`. Four English values end with `\r\n` |
| `address` | string | Address | Line breaks (`\r\n`, `\n`) and non-breaking spaces inside some English addresses; `null` for one library in English |
| `telephone` | string | "The format will be dddd dddd" | Some have no space: `29211056` |
| `email` | string | Email of the library | |
| `isOpen` | boolean | "The current opening status of the library": `true` open, `false` closed | `false` for every real library in all calls |
| `lastUpdateDate` | string | "The last updated time", `YYYY-MM-DD hh24:mm:ss` | The same on every library of one answer |
| `sessionList` | array | "The first entry of the array is the current session. The second entry of the array will be the next session, if exists. If there is no more available session in the library, then an empty array will be returned" | 0, 1 or 2 entries. See the next section |
| `sessionStart`, `sessionEnd` | string | Start and end of the session, `YYYY-MM-DD hh24:mm:ss` | Always one hour apart, on the hour |
| `workstationGroup` | array | Workstation groups of the session | 1 to 16 groups; `[]` at one library |
| `groupId` | string | Workstation group ID | Three digits as text (`199`), not repeated between libraries |
| `groupName` | string | Workstation group display name | `G/F Children's Library` / `G/F 兒童圖書館`. Some end with a space |
| `availableWktNumber` | number | "The total number of available workstations in the group" | Integers from 0 to 73 |

The specification does not give a time zone. `lastUpdateDate` matched the Hong Kong clock at
the time of the call, so the times are Hong Kong time.

## What `sessionList` holds through the day

| When | Seen | `isOpen` | `sessionList` |
|------|------|----------|---------------|
| The library is open | Specification sample (12:17 on a weekday) and the test entry `MKL` | `true` | The session in progress, then the next one. One entry during the last session of the day |
| After the last session, until midnight | Every real library, 21:57 to 23:58 on Saturday | `false` | `[]` |
| From midnight until the library opens | 71 of the 72 real libraries, 00:04 to 00:12 on Sunday | `false` | The first two sessions of the day that has begun: 09:00 and 10:00 at most libraries, 10:00 and 11:00 at the others |
| No session that day | One library (South Lamma) on Sunday morning | `false` | `[]` |

So a filled `sessionList` does not mean the library is open, and its first entry is not always
in progress. Compare `sessionStart` and `sessionEnd` with the current Hong Kong time. Sessions
later than the second one were not listed in any call, and tomorrow's were not shown before midnight.

The counts already move before the library opens: at 00:08 several groups had fewer free
workstations in the second session than in the first (20 and 19 in one group at Lai Chi Kok),
so the figure reflects bookings already made for that session. The specification does not say
whether a workstation in use without a booking is counted.

## Workstation groups

A group is a set of workstations in one part of a library, usually named with its floor. The
most common names in English and Chinese: `Children's Library` 兒童圖書館, `Adult Library` 成人圖書館,
`Multimedia Library` 多媒體資料圖書館, `Multimedia Library Audio-visual Station` 多媒體資料圖書館視聽站 and
`Computer & Information Centre` 電腦資訊中心. Most libraries have two to four groups; the Hong Kong
Central Library had 16. The specification does not say what each kind of workstation can be used
for, so give the group name with the count instead of calling every one an internet computer.

Free workstations by library and group, for the sessions in the answer:

```bash
curl -s "https://sls.hkpl.gov.hk/api/cfm-admin-service/open-api/library/selectLibraryPageInfoForPSI?language=en-US&sizePerPage=9999" | python3 -c "
import json, sys
place = 'sha tin'      # part of a library name or district, lower case; '' for every library
for lib in json.load(sys.stdin):
    name = (lib['libraryDisplayName'] or '').strip()
    if lib['libraryCode'] == 'MKL' or place not in (name + ' ' + (lib['district'] or '')).lower():
        continue
    print(name, '| open now' if lib['isOpen'] else '| closed now', '| as at', lib['lastUpdateDate'])
    for session in lib['sessionList']:
        print('  ', session['sessionStart'][11:16], 'to', session['sessionEnd'][11:16])
        for group in session['workstationGroup']:
            print('      ', group['availableWktNumber'], 'free |', group['groupName'].strip())
"
```

## Caching

An answer is rebuilt every 10 minutes and served unchanged in between: polled every five
minutes, `lastUpdateDate` read 21:57:45, 22:08:25, 22:18:26 and so on. The copy is kept per
language and page, and adding an unknown parameter does not get a fresh one. Quote
`lastUpdateDate` as the time of the figures. The catalogue also gives the update frequency as
every 10 minutes.

## The mock library

`MKL`, `Mock Library` / `模擬圖書館`, is a test entry with the address of the Hong Kong Central
Library. It reported `isOpen: true` at every hour checked, including 22:00 and after midnight,
with sessions whose `workstationGroup` was `[]`. Leave it out of any answer.

Specification:
[data specification](https://www.hkpl.gov.hk/en/common/others/gov-data/data-dictionaries/Data_Dictionary_for_AOC_EN_v1.0.pdf).
Dataset page: <https://data.gov.hk/en-data/dataset/hk-lcsd-lib-lib-computers>.
