---
name: hk-jobs
description: List the Hong Kong Government job vacancies now being advertised by the Civil Service Bureau (公務員事務局) on the Online Government Vacancies Enquiry System - post title, bureau or department, salary, entry requirements, duties, closing date and how to apply, in English and Chinese. Use when the user asks which government jobs are open (政府工 / 政府職位空缺 / 公務員招聘 / 政府請人), what a department such as the Police, Fire Services or Department of Health is recruiting, which posts close soon, what a post pays or requires, or whether a post is a civil service or a non-civil service contract job. Covers posts advertised on that system only; it is not a general job board and has no past vacancies.
license: MIT
---

# HK Jobs Skill

Government job vacancies being advertised on the Online Government Vacancies Enquiry System,
from the Civil Service Bureau (CSB 公務員事務局). No API key needed.

The file holds a few dozen posts and changes every day. Never answer from memory: fetch it.

## API Endpoints

```bash
# English
curl -s "https://www.csb.gov.hk/datagovhk/gov-vacancies/gov-job-vacancies-en.json"
# 繁體中文
curl -s "https://www.csb.gov.hk/datagovhk/gov-vacancies/gov-job-vacancies-tc.json"
# 简体中文
curl -s "https://www.csb.gov.hk/datagovhk/gov-vacancies/gov-job-vacancies-sc.json"
```

- **350 to 520 KB each**, every post in one response. Most of it is long text (duties, entry
  requirements, notes). There is no server-side filter: pipe it into a script, do not read it whole
- UTF-8 **with a byte order mark**: decode as `utf-8-sig`
- Regenerated hourly. The three files hold the same posts with the same `jobid`, in the same order
- Pick the language of the user: every text field, including the department name and the
  academic levels, is translated

## Response Format

`common` is a list of three one-key objects, always in this order:

```json
{
  "common": [
    { "vacancies": [ { "jobid": 50512, "jobname": "Senior Executive Manager", "...": "..." } ] },
    { "timestamp": "2026-12-09 16:15:00" },
    { "language": "en" }
  ]
}
```

- `common[0].vacancies` — the posts
- `common[1].timestamp` — when the file was created, `yyyy-MM-dd HH:mm:ss`, Hong Kong time
- `common[2].language` — `en`, `tc` or `sc`

### Fields of a vacancy

| Field | Meaning |
|-------|---------|
| `jobid` | Job number (integer), the system's identifier. The same in all three languages |
| `jobname` | Job title, e.g. `Police Constable` / `警員`. Can have trailing spaces |
| `deptnamejve` | Recruiting bureau or department, e.g. `Department of Health` / `衞生署` |
| `division` | Division, section or unit inside the department. Often `""` |
| `pubdate` | Advertising date, `yyyy-MM-dd`, Hong Kong time |
| `enddate` | Closing date and time for applications, `yyyy-MM-dd HH:mm:ss`, Hong Kong time. `2099-12-31 23:59:00` means applications are accepted all year round until further notice |
| `entrypay` | Salary as text, e.g. `$83,975 per month` or a pay scale range. Can run over several lines |
| `minpaym`, `minpayh`, `minpayd` | Salary per month, per hour, per day as a number. `null` when the post is not paid on that basis |
| `ccym`, `ccyh`, `ccyd` | Currency of the matching `minpay` field (`HKD$` / `港幣` / `港币`), `null` when that field is `null` |
| `iscs` | `Y` civil service vacancy, `N` non-civil service vacancy |
| `academic` | List of academic requirement levels. See below |
| `expfrom`, `expto` | Years of working experience required, from and to. `expfrom` `0` means no minimum; `expto` `null` means no ceiling |
| `entreq` | Entry requirements, full text |
| `ernotes` | Notes to the entry requirements |
| `duties` | Job duties |
| `appterm` | Terms of appointment (civil service probationary terms, length of a non-civil service contract, …) |
| `benefit` | Fringe benefits, when stated |
| `appmethod` | How to apply |
| `appnotes` | General notes on the vacancy |
| `isgf340` | `Y` when the application can be made through the G.F. 340 Online Application System (G.F. 340 is the government job application form) |
| `isonlineform`, `onlineformurl` | `Y` and a link when the department has its own online application form instead |
| `isapplyemail`, `applyemail` | `Y` and an address when applications by e-mail are allowed |
| `issubmitdocument`, `submitdocumentlink` | `Y` and a link or e-mail address when supporting documents can be sent online |
| `enqaddr`, `enqtel` | Address and telephone of the enquiry office |
| `depturl` | Website of the department |
| `newspaper` | Newspapers and dates of the printed advertisement |
| `attachfilename` | File name of an attachment, or `null`. Download it from `https://csboa.csb.gov.hk/csboa/jve/JVE_003_download.action?jobid={JOBID}` |
| `jobnature` | Job category in the data dictionary. `null` in every record checked in 2026: do not rely on it |

Every record has all of these keys. Unused text fields are `""` rather than `null`
(`applyemail`, `onlineformurl`, `submitdocumentlink`, `division`, `depturl`, `benefit`, `newspaper`).

### `academic` values

A post lists one or more levels. The file does not say whether they are alternatives: read
`entreq` for the real requirement.

| English file | 繁體中文 file |
|--------------|---------------|
| `Primary 6 or below` | `小六或以下` |
| `Secondary 3 or below` | `中三或以下` |
| `Secondary 4` | `中四` |
| `Secondary 5` | `中五` |
| `HKCEE results` | `香港中學會考成績` |
| `HKALE results` | `香港高級程度會考成績` |
| `HKDSEE results` | `香港中學文憑考試成績` |
| `Certificate` | `證書` |
| `Teacher Certificate` | `教學證書` |
| `Diploma or Higher Certificate` | `文憑或高級證書` |
| `Professional Qualification` | `專業資格` |
| `Diploma from a registered post-secondary college` | `已註冊專上學院文憑` |
| `Associate Degree or Higher Diploma` | `副學士或高級文憑` |
| `Degree` | `學士學位` |
| `Honours Degree` | `榮譽學士學位` |
| `Post-graduate Diploma or Post-graduate Certificate` | `學位文憑或學位證書` |
| `Master or Higher Degree` | `碩士學位或以上學歷` |
| `Others  : {free text}` | `其他: {free text}` |

The English "Others" value has **two spaces before the colon** (`Others  : Completion of Primary 6 or above`).
Match it with `startswith('Others')`.

## Listing and filtering

One line per post, soonest closing date first:

```bash
curl -s "https://www.csb.gov.hk/datagovhk/gov-vacancies/gov-job-vacancies-en.json" | python3 -c "
import json, sys
doc = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
jobs, stamp = doc['common'][0]['vacancies'], doc['common'][1]['timestamp']
print('as at', stamp, 'HKT |', len(jobs), 'posts')
for j in sorted(jobs, key=lambda j: j['enddate']):
    closes = 'all year round' if j['enddate'].startswith('2099') else j['enddate'][:16]
    pay = j['entrypay'].splitlines()[0][:70] if j['entrypay'] else ''
    print(j['jobid'], '|', j['jobname'].strip(), '|', j['deptnamejve'], '|', pay, '|', closes, '|', 'civil service' if j['iscs'] == 'Y' else 'non-civil service')
"
```

Put a condition after `sorted(...)` to narrow the list (`for j in ...: if not (condition): continue`):

| Question | Condition on `j` |
|----------|------------------|
| A department | `'Police' in j['deptnamejve']` (Chinese file: `'警務' in j['deptnamejve']`) |
| A post title or grade | `'clerical' in j['jobname'].lower()` |
| A keyword anywhere | `'{KEYWORD}'.lower() in (j['jobname'] + j['duties'] + j['entreq']).lower()` |
| Monthly pay of at least an amount | `(j['minpaym'] or 0) >= 30000` |
| Hourly-paid (often part-time) posts | `j['minpayh'] is not None` |
| Civil service posts only | `j['iscs'] == 'Y'` |
| Closing within 7 days | `stamp <= j['enddate'] <= {STAMP_PLUS_7_DAYS}` (same text format, so string comparison works) |
| No working experience required | `j['expfrom'] == 0` |
| No degree listed | `not any('Degree' in a or '學位' in a or '学位' in a for a in j['academic'])` (the three words cover the English, 繁體 and 简体 files). This is a first cut only: it keeps posts that ask for a `Professional Qualification` and drops posts that accept a degree as one of several options, so read `entreq` before answering |

To show one post in full, print the fields of the record whose `jobid` matches. A record is 2 to
12 KB of text.

## Edge Cases

- **Year-round recruitment.** About half of the posts carry `enddate` `2099-12-31 23:59:00`.
  Leave them out of "closing soon" answers and never show 2099 as a date: say applications are
  accepted all year round
- **Closing time is not always midnight.** Most posts close at `23:59:00`; others were seen
  closing at `15:00:00`, `16:00:00`, `17:00:00`, `18:00:00` or `23:00:00`. Show the time
- **The list can be empty.** Archived copies from 14 to 18 January 2026 held `"vacancies":[]`
  with a fresh `timestamp` for five whole days, while the days before and after held dozens of
  posts. An empty list does not prove that the Government is not recruiting: say the feed is
  empty and point to the enquiry system
- **Pay numbers are a starting figure, not the whole story.** `minpaym` is usually the lowest
  amount in `entrypay`, but in a few records the two disagree, and a post offered both full-time
  and part-time can carry only the monthly figure. Sort or filter by the number, then quote the
  `entrypay` text
- **Currency values differ from the data dictionary**, which lists `HKD`: the files hold `HKD$`
  (`港幣` in Chinese). Only Hong Kong dollars were seen
- **Long text** in `duties`, `entreq`, `appnotes` and similar fields contains `\r\n` line breaks
  and tab characters. Clean them before showing
- **No expired posts.** In every copy checked, each `enddate` was later than the `timestamp`.
  A post that has closed is simply gone, and `jobid` cannot be looked up afterwards

## What the data does not include

- Posts not advertised on the Online Government Vacancies Enquiry System, past vacancies, and
  the number of openings behind a post
- The progress or result of an application, examination dates, or interview dates
- A job category: `jobnature` is empty
- A web address for a single post. For the full advertisement and to apply, send the user to the
  Online Government Vacancies Enquiry System at `https://csboa.csb.gov.hk/csboa/jve/JVE_001.action`
  with the job title and `jobid`

## Presentation Guidelines

- Lead with job title, department, pay and closing date; add civil service or non-civil service
- Give the closing date with its time, Hong Kong time, or "accepted all year round"
- Quote the `timestamp` as the "as at" time of the list
- Quote pay from `entrypay`. The data dictionary notes that the entry pay offered is subject to
  the provisions prevailing when the offer of appointment is made
- Summarise `entreq` and `duties`; do not paste whole fields unless asked
- Use 💼 for a post and ⏰ for a closing date within 7 days
- For Chinese answers fetch the `tc` file rather than translating the English one

Source: Civil Service Bureau.
Specification: [Data Dictionary for Government Job Vacancies](https://www.csb.gov.hk/datagovhk/gov-vacancies/gov-job-vacancies-data-dictionary-en.pdf).
Dataset page: [Data on Recruitment Advertisements for Government Vacancies](https://data.gov.hk/en-data/dataset/hk-csb-csb-gov-vacancies).
