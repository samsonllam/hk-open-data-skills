---
name: hk-finance
description: Query Hong Kong financial, monetary and everyday banking data from the Hong Kong Monetary Authority (HKMA 金管局). Use when the user asks about HKD exchange rates, HIBOR interest rates for any tenor from overnight to 12 months (銀行同業拆息), interbank liquidity, aggregate balance or Hong Kong monetary statistics; where the nearest bank branch or ATM is (銀行分行 / 櫃員機), including ATMs that give out RMB or foreign currency; whether a website, email or message claiming to come from a bank has been reported as fraudulent (偽冒銀行網站 / 釣魚電郵 / 銀行騙案); where the Coin Cart is this week or in the coming weeks (收銀車); whether an e-wallet or stored value facility operator holds an HKMA licence (儲值支付工具); or whether a money changer or remittance shop holds a Customs and Excise licence, and where licensed ones are nearby (找換店 / 匯款公司 / 金錢服務經營者牌照 / 有冇牌). Provides monetary statistics, retail bank branch and ATM lists, the HKMA list of reported bank scams, the coin collection schedule, and the SVF and money service operator registers.
license: MIT
---

# HK Finance Skill

Query Hong Kong financial data from the HKMA (金管局) Open API. No API key needed.
One section comes from another department: the register of licensed money changers and
remittance companies is kept by the Customs and Excise Department.

## API Base

```
https://api.hkma.gov.hk/public/market-data-and-statistics/
```

## Endpoints

### Daily Interbank Liquidity (most useful)
```bash
# Latest day
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/daily-monetary-statistics/daily-figures-interbank-liquidity?pagesize=1"
```
Records come newest first by default, 100 per page.

**Response fields**:
- `end_of_date` — Date (`YYYY-MM-DD`)
- `cu_weakside` — USD/HKD Convertibility Undertaking weak side (7.85)
- `cu_strongside` — USD/HKD strong side (7.75)
- `disc_win_base_rate` — Discount Window Base Rate (%)
- `hibor_overnight` — overnight interbank rate (%). Not the same figure as the overnight fixing `ir_overnight` described below
- `hibor_fixing_1m` — HIBOR 1-month fixing (%)
- `twi` — Trade Weighted Index
- `opening_balance` — Aggregate Balance, opening (HKD million)
- `closing_balance` — Aggregate Balance, closing (HKD million)

### Daily Exchange Rates
```bash
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/er-eeri-daily?pagesize=1"
```

**Response fields**:
- `end_of_day` — Date (`YYYY-MM-DD`)
- `usd`, `gbp`, `jpy`, `cad`, `aud`, `sgd`, `eur`, `cny`, `krw`, `twd`, `chf`, `thb`, `myr`, `php`, `inr`, `idr`, `zar` —
  HKD per one unit of the foreign currency
- `neeri_2020_trade_wgt` — Nominal Effective Exchange Rate Index (trade-weighted)

This series is part of the Monthly Statistical Bulletin, so it is published in batches
and the newest record can be several weeks old. Always show `end_of_day` with the rate.
For today's rate, say this source cannot provide it.

### HIBOR, All Tenors (銀行同業拆息)
```bash
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/hk-interbank-ir-daily?segment=hibor.fixing&pagesize=1"
```

**Response fields** (rates are percent per annum):
- `end_of_day` — Date of the fixing (`YYYY-MM-DD`), as at 11:15 am
- `ir_overnight`, `ir_1w`, `ir_1m`, `ir_3m`, `ir_6m`, `ir_12m` — overnight, 1-week, 1-month, 3-month, 6-month and 12-month
- `ir_9m` — 9-month. `null` on every record from 1 April 2014, when HKAB stopped publishing it

`segment` picks the series. Always pass it:

| `segment` | Series |
|-----------|--------|
| `hibor.fixing` | "HIBOR fixing": the HKD Interest Settlement Rates fixed each business day by the Hong Kong Association of Banks (HKAB), which is their source and owner |
| `honia` | HKD Overnight Index Average (HONIA). `end_of_day` and `ir_overnight` only |
| `hibor` | An older series of closing rates. Discontinued: its last record is `2012-12-31` |

- **Monthly batches.** Like the exchange rates, this comes from the Monthly Statistical
  Bulletin: on 9 December 2026 the newest record was 30 November 2026. Always show `end_of_day`
- For a fresher figure use the daily liquidity endpoint above, which reaches the previous
  business day. It has the 1-month fixing only: for the other tenors there is no fresher
  source here. Its `hibor_fixing_1m` is the same HKAB 1-month fixing as `ir_1m`. Its
  `hibor_overnight` is **not** the HKAB overnight fixing and differs from `ir_overnight`
  (30 November 2026: `3.96` against `4.20214`)
- No fixing on Saturdays, Sundays and public holidays: those dates have no record

## Query Parameters

| Param | Description | Example |
|-------|-------------|---------|
| `pagesize` | Records per page (default 100). The documentation promises at most 1000 per call | `10` |
| `offset` | Skip this many records | `100` |
| `fields` | Return only these fields, comma separated | `end_of_day,ir_3m` |
| `sortby` | Field to sort on | `end_of_date` |
| `sortorder` | `asc` or `desc` | `desc` |
| `choose` | **Name of the field** that `from`/`to` apply to (a date or a number) | `end_of_date` |
| `from` / `to` | Range, inclusive. Both are required | `2026-02-01` / `2026-02-16` |
| `column` | Name of the field that `filter` applies to | `bank_name` |
| `filter` | Exact value to match, not case sensitive. Several values separated by commas match any of them | `2026-12-01,2026-12-02` |

`choose` must be a date or number field of that dataset (`end_of_date` for liquidity, `end_of_day`
for exchange rates and HIBOR). Without a valid `choose`, `from`/`to` are ignored or the API returns HTTP 400.

`filter` splits on every comma, so a value that itself contains a comma can never be matched.
To page through a long list, raise `offset` by `pagesize` until a page has fewer records than `pagesize`.

### Example: Date Range
```bash
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/daily-monetary-statistics/daily-figures-interbank-liquidity?choose=end_of_date&from=2026-02-01&to=2026-02-16"
```

## Response Format

```json
{
  "header": { "success": true, "err_code": "0000", "err_msg": "No error found" },
  "result": {
    "datasize": 1,
    "records": [
      {
        "end_of_date": "2026-02-16",
        "cu_weakside": 7.85,
        "cu_strongside": 7.75,
        "hibor_overnight": 2.93,
        "hibor_fixing_1m": 2.45792,
        "closing_balance": 58646
      }
    ]
  }
}
```

Check `header.success`. On a bad request it is `false` and `err_msg` says why.
A query that matches nothing is not an error: `success` is `true`, `err_code` is `1001`
("No result found") and `records` is empty.

## Banking Services for the Public

More HKMA lists on the same host, with the same response format and query parameters.
They need a `lang` parameter: without it the API returns HTTP 400. Send non-ASCII filter
values URL-encoded (`curl -G --data-urlencode`); raw Chinese in the URL also returns HTTP 400.

### Bank Branches and ATMs (銀行分行 / 櫃員機)

```bash
# Branches of retail banks. lang = en, tc or sc
curl -s "https://api.hkma.gov.hk/public/bank-svf-info/banks-branch-locator?lang=tc&pagesize=5"
# ATMs of retail banks
curl -s "https://api.hkma.gov.hk/public/bank-svf-info/banks-atm-locator?lang=tc&pagesize=5"
```

**Large lists.** A full page of 1000 records is roughly 500 to 620 KB, and the ATM list is more
than two such pages. Never read a full page: narrow the request with `fields`, `column`/`filter`
or `choose`, and pipe the result into a script.

**Fields**. The wording differs from bank to bank: every value is free text, including the coordinates:

| Field | Meaning |
|-------|---------|
| `district` | District as the bank wrote it. The same district appears as `Yuen Long District`, `Yuen Long` and `YuenLong` (`元朗區` and `元朗` in Chinese), and some records name an island instead (`Cheung Chau` 長洲) |
| `bank_name` | Bank name. The same bank can be spelled differently in the two lists |
| `branch_name` | Branch name. Branch list only |
| `address` | Address |
| `service_hours` | Free text: `24 hours`, `Mon-Fri, 09:00 - 17:00;;Sat, 09:00 - 13:00`, or a sentence. Lines are separated by `;`, `;;` or `<br>` |
| `latitude`, `longitude` | Decimal degrees **as strings** |
| `barrier-free_access` | Accessibility features as a comma list. The name contains a hyphen: read it as `r['barrier-free_access']` |
| `type_of_machine` | ATM list only. `Automatic Teller Machine` / `自動櫃員機` on every record |
| `function` | ATM list only. Comma list such as `Cash withdrawal, Cash deposit, Cheque deposit, Cardless withdrawal, Foreign currency withdrawal` |
| `currencies_supported` | ATM list only. Free text: `HKD`, `HKD,RMB`, `Cash withdrawal: HKD,RMB; Cash deposit: HKD`. In Chinese `港幣` or `港元`, and `人民幣` |
| `network` | ATM list only. Card networks, e.g. `JETCO, PLUS, CIRRUS, UNIONPAY` |

`barrier-free_access_code` and `function_code` are `null` on every record and are not in the
documentation. Any text field can be `null`.

**Filtering in the request**:

- **Near a place**: `choose=latitude&from={LAT - 0.01}&to={LAT + 0.01}` returns a band about
  1.1 km either side, then sort by distance in a script. This is the reliable way
- **By bank**: `column=bank_name&filter={BANK_NAME}` needs the full name exactly as the list
  spells it (`Hang Seng Bank Limited`, `恒生銀行有限公司`). If `datasize` is 0, fetch the band or
  district without the bank filter and match a part of the name in a script
- **By district**: use `lang=tc` and give both spellings: `column=district&filter=元朗區,元朗`.
  English needs three or more spellings per district and still misses typos

```bash
# The 5 nearest ATMs that give out RMB, with distance. {LAT},{LON} from hk-geodata
LAT=22.2819; LON=114.1582
curl -s -G "https://api.hkma.gov.hk/public/bank-svf-info/banks-atm-locator" \
  -d lang=tc -d pagesize=1000 -d choose=latitude \
  -d from="$(awk "BEGIN{print $LAT-0.01}")" -d to="$(awk "BEGIN{print $LAT+0.01}")" \
  -d fields=bank_name,address,service_hours,currencies_supported,latitude,longitude \
| LAT=$LAT LON=$LON python3 -c "
import json, math, os, sys
lat0, lon0 = float(os.environ['LAT']), float(os.environ['LON'])
found = []
for r in json.load(sys.stdin)['result']['records']:
    try:
        lat, lon = float(r['latitude']), float(r['longitude'])
    except (TypeError, ValueError):
        continue
    km = math.hypot((lat - lat0) * 111.2, (lon - lon0) * 111.2 * math.cos(math.radians(lat0)))
    if km < 2 and '人民幣' in (r['currencies_supported'] or ''):
        found.append((km, r))
for km, r in sorted(found, key=lambda x: x[0])[:5]:
    print(f'{km * 1000:.0f} m', r['bank_name'], '|', r['address'], '|', r['service_hours'], '|', r['currencies_supported'])
"
```

- A few ATM records carry mistyped coordinates far outside Hong Kong. The distance limit in
  the script drops them; without one, discard anything outside 22.1 to 22.6 N, 113.8 to 114.5 E
- The same address can appear in several ATM records. Show it once
- Retail banks only. An ATM or branch that is missing from the list may still exist
- The lists say where a machine is and what it offers, not whether it is working now

### Reported Bank Scams (偽冒銀行網站 / 釣魚電郵)

```bash
# The 10 newest reports. lang = en or tc
curl -s "https://api.hkma.gov.hk/public/bank-svf-info/fraudulent-bank-scams?lang=en&pagesize=10"
```

This is the HKMA's list of "Fraudulent Bank Websites, Phishing E-mails and Similar Scams": one
record per alert, most of them linked to the press release of the bank concerned, back to
2003, newest first.

**Response fields**:
- `issue_date` — Issue date of the alert (`YYYY-MM-DD`)
- `alleged_name` — "Alleged name": in practice the bank or institution the scam claims to be
- `scam_type` — Free text, e.g. `Fraudulent website`, `Phishing email`,
  `Phishing instant messages`, `Fraudulent mobile application (App)`. Many spellings; can be `null`
- `pr_url` — Link to the bank's or the HKMA's press release. Can be `null`
- `fraud_website_address` — The fraudulent address, or `null` when there is none. See below

`fraud_website_address` is written so that it cannot be clicked: `hxxps://windows-hsbc[.]sbs`,
`www[.]beaukintl[.]com`. One record often holds several addresses separated by `;`. The field
is also used for phone numbers, app names and social media account names. **Never turn an
entry back into a working link in the answer.**

To check an address, compare the domain with every record. About 370 KB per page with these fields:

```bash
DOMAIN="{DOMAIN}"     # the domain the user asked about, without https:// or a path
OFFSET=0
while :; do
  PAGE=$(curl -s "https://api.hkma.gov.hk/public/bank-svf-info/fraudulent-bank-scams?lang=en&pagesize=1000&offset=$OFFSET&fields=issue_date,alleged_name,scam_type,fraud_website_address")
  printf '%s\n' "$PAGE"
  printf '%s' "$PAGE" | grep -q '"datasize":1000' || break
  OFFSET=$((OFFSET + 1000)); sleep 1
done | DOMAIN="$DOMAIN" python3 -c "
import json, os, sys
needle = os.environ['DOMAIN'].lower()
for line in sys.stdin:
    if not line.strip():
        continue
    for r in json.loads(line)['result']['records']:
        addresses = (r['fraud_website_address'] or '').lower().replace('[', '').replace(']', '').replace(' ', '')
        if needle in addresses:
            print(r['issue_date'], '|', r['alleged_name'], '|', r['scam_type'])
"
```

- **Absence proves nothing.** The list only has cases that a bank noticed and reported. A
  site that is not listed can still be fraudulent. Never say a site is safe because it is
  not here: tell the user to check with the bank through a channel they already trust
- **The list can lag.** On 9 December 2026 its newest record was dated 24 November 2026, while
  the HKMA had published a bank scam alert on 8 December. Say how old the newest record is
- A match means that address was reported on `issue_date`. Give the date, the bank and `pr_url`
- Scams outside banking (investment, online shopping, phone fraud in general) are not covered

New alerts show up earlier in the HKMA scam alert feed, which lists press releases newest first
(`lang` = `en`, `tc` or `sc`):

```bash
curl -s "https://api.hkma.gov.hk/public/scam-alert?lang=tc&pagesize=5"
```

Each record has `title`, `link` and `date`. `date` is `YYYY-MM-DD` with `lang=tc` or `sc` but
`DD/MM/YYYY` with `lang=en`. Titles are generic (`與銀行有關的騙案通知` / `Scam alert related to banks`):
the banks and addresses are on the linked HKMA page, not in the feed.

### Coin Cart Schedule (收銀車)

```bash
# lang = en, tc or sc. Oldest week first
curl -s "https://api.hkma.gov.hk/public/coin-cart-schedule?lang=tc&sortby=start_date&sortorder=asc"
```

Where each of the HKMA's Coin Carts (coin collection vehicles) is parked, week by week. The
API holds the current week and the next few weeks only; the HKMA web page shows a longer schedule.

**Response fields**:
- `start_date`, `end_date` — Start and end date of the stay (`YYYY-MM-DD`). Usually Monday to Sunday, but a cart
  can move mid-week, so one cart may have two shorter records in a week
- `cart_no` — Which vehicle (a number)
- `district` — District, e.g. `Central and Western District` / `中西區`. May carry trailing spaces: trim it.
  In a week with no service it holds the notice instead (`Service suspended` / `暫停服務`)
- `address` — Where it parks. A `;` marks a line break. `null` in a week with no service
- `latitude`, `longitude` — Numbers, or `null`. In December 2026 only the current week's
  records had coordinates
- `remarks` — Days without service, e.g. `Service suspended on Wednesday 9 December` /
  `12月9日星期三暫停`. Always show it

- **A record with `address: null` is a week the cart does not run**, not a bad row. The week of 8 to 14 February
  2027 (Lunar New Year and maintenance) is listed this way for both carts, with `latitude`/`longitude` `null`
  and the reason in `remarks`. Do not print it as a location or a district. Say the cart is not in service
  that week and quote `remarks`; if every cart is suspended on the date asked, say there is no Coin Cart that day
- Without `sortby` the **latest** week comes first, so the first record is not this week
- This week's records are the ones where `start_date` <= today <= `end_date` (Hong Kong date)
- Service hours and the coins accepted are not in the data. Point the user to the
  [HKMA coin collection page](https://www.hkma.gov.hk/eng/key-functions/money/hong-kong-currency/coin-collection-programme/)

### Stored Value Facility Licensees (儲值支付工具持牌人)

```bash
# lang = en or tc. segment is required
curl -s "https://api.hkma.gov.hk/public/bank-svf-info/register-svf-licensees?lang=en&segment=SVFLic"
```

| `segment` | List |
|-----------|------|
| `SVFLic` | SVF licensees |
| `LBIssuingSVF` | Licensed banks currently issuing or facilitating the issue of SVF |
| `LBNotIssuingSVF` | Licensed banks not currently doing so |

**Response fields**: `name` (company name), `local_address` (place of business in Hong Kong),
`licence_no` (e.g. `SVF0001`), `effective_date` (`YYYY-MM-DD`), `latitude`, `longitude` (numbers).

The register lists **company names**, not product names. An e-wallet's brand name may not
appear: match on the operating company, and say so if you cannot tell which company runs a product.

## Licensed Money Service Operators (找換店 / 匯款公司)

Not HKMA data. The Customs and Excise Department (香港海關) licenses money service operators
(MSO 金錢服務經營者) and publishes its register as one CSV file. In the department's Licensing Guide
"a money service means a money changing service or a remittance service". No API key needed.

```bash
curl -s "https://eservices.customs.gov.hk/MSOS/wsrh/003s1?request_locale=en&format=csv"
```

About 230 KB and roughly a thousand rows, UTF-8 with a byte order mark, sorted by licensee name,
updated daily. **One row per address**: a licensee with many shops has many rows.

| Column | Meaning |
|--------|---------|
| `Name of Licensee (English)` | Name on the Business Registration Certificate, in capitals: a company (`AB POINT LIMITED`), a company with its trade name (`GLOBE CENTER LIMITED TRADING AS TRIP.COM CURRENCY EXCHANGE`) or, for a sole proprietor, a person's name |
| `Name of Licensee (Chinese)` | Chinese name on the certificate (`匯點通有限公司`). Empty on about a third of the rows |
| `Branch Name (English)`, `Branch Name (Chinese)` | Branch name on the certificate, which is the name a shop trades under (`KAM FAT EXCHANGE` / `金發找換店`). Empty on many rows, and on every correspondence address row |
| `Address (English only)` | Address on the licence, in capitals, ending in `HONG KONG`, `KOWLOON` or `NEW TERRITORIES` |
| `Address Type (English)`, `Address Type (Chinese)` | See below |
| `As at (Date)` | `DD/MM/YYYY`, the same on every row: the data is "as at the end of this date". In every copy seen it was the day before the download, weekends included |

| Address type | 中文 | Meaning |
|--------------|------|---------|
| `Specified Premises` | `指明處所` | "The particular premises used for operating money service" (data dictionary): a shop, counter or office where the licensee may serve customers |
| `Correspondence Address` | `通訊地址` | The licensee has no specified premises. The Licensing Guide says a licence names every premises where the licensee may operate or, "in any other case, the correspondence address of the licensee"; its examples are door-to-door service, meeting customers at their office and transactions on mobile devices. An office address, not a registered shop |
| `Temporary Premises` | `臨時處所` | In the data dictionary, without an explanation. Such rows come and go: two at Happy Valley Racecourse in the file as at 8 December 2026 and two at Sha Tin Racecourse as at 12 December 2026, none on the days between |

A licensee has either specified premises, one row each, or a single correspondence address row.
The one licensee seen with temporary premises also had specified premises.

**Not in the register**: whether a licensee does money changing, remittance or both; licence
number and expiry date; telephone; district; exchange rates and fees. Names often contain
"exchange" or "remittance" (找換 / 匯款), which is a hint and not what the licence says.

### Is this shop licensed?

Search all four name columns: the name on a shop sign is usually the branch name, not the licensee.

```bash
NAME="{NAME}"     # any part of the shop or company name, English or Chinese
curl -s "https://eservices.customs.gov.hk/MSOS/wsrh/003s1?request_locale=en&format=csv" | NAME="$NAME" python3 -c "
import csv, os, re, sys
def norm(text):
    words = re.sub(r'[^0-9A-Z一-鿿]+', ' ', text.upper()).split()
    return ' '.join(w for w in words if w not in ('LIMITED', 'LTD', 'COMPANY', 'CO'))
needle = norm(os.environ['NAME'])
rows = list(csv.reader(sys.stdin))[1:]
hits = [r for r in rows if needle and any(needle in norm(v) for v in r[:4])]
print('register as at', rows[0][7], '|', len(hits), 'matching rows')
for r in hits[:20]:
    print(r[0], r[1], '| branch:', r[2] or '-', r[3], '|', r[5], '|', r[4])
"
```

`norm` ignores case, punctuation, stray spaces and the words Limited, Ltd, Company and Co, which
the register spells both ways (`CO., LIMITED`, `CO LTD`, `COMPANY LIMITED`). If the full name finds
nothing, retry with its most distinctive word, then compare the address.

- **A match** means that licensee was on the register at the end of the `As at` date. Give the
  licensee, the branch name, the address and that date. For a specified premises, check that
  the address is the shop the user means: the licence covers the listed premises only
- **No match does not prove a shop is unlicensed.** It may trade under a name the register does
  not hold, the user may have a brand rather than the registered name, or the licence may be
  newer than the `As at` date. Say the name was not found, and that the guide requires a licensee
  to display its licence at its specified premises
- **Some businesses need no MSO licence.** The Licensing Guide says the requirement "does not
  apply to the Government nor to" an authorized institution under the Banking Ordinance, nor to
  a licensed corporation, authorized insurer, insurance broker or agent, SVF licensee or
  designated retail payment system operator whose money service is ancillary to its main
  business. Its definition of money changing also leaves out exchange that is incidental to
  another business, and a hotel counter that only buys foreign currency for Hong Kong dollars,
  mainly for its guests. Such a business is not in this register; for an e-wallet use the SVF
  register above
- Do not call a business illegal on the strength of this list. For doubt about a particular
  shop the department's enquiry line is 3742 7742 (msoenquiry@customs.gov.hk)

`request_locale=zh_TW` returns the same rows (both name languages are in every file and the
address stays English) with Chinese column headings and the date as `2026年12月11日`. `zh_CN`
returns that same file and any other value the English one. Only `format=csv` exists: another
value, or none, redirects (HTTP 302) to an error page. The content type is `document/csv`.

### Licensed premises near a place

The CSDI Portal publishes the register with coordinates, so it can be asked by distance:

```bash
# Licensed premises within 300 m of a point (longitude,latitude), nearest first
curl -sG "https://portal.csdi.gov.hk/server/rest/services/common/customs_rcd_1635473247018_94930/FeatureServer/0/query?f=geojson" \
  --data-urlencode "geometry=114.1694,22.3193" -d geometryType=esriGeometryPoint -d inSR=4326 \
  -d distance=300 -d units=esriSRUnit_Meter \
  --data-urlencode "where=Address_Type_English<>'Correspondence Address'" \
  -d "outFields=Name_of_Licensee_English,Name_of_Licensee_Chinese,Branch_Name_English,Branch_Name_Chinese,Address_English_only,As_at_Date" | python3 -c "
import json, math, sys
lon0, lat0 = 114.1694, 22.3193
def metres(lon, lat):
    return math.hypot((lon - lon0) * 111200 * math.cos(math.radians(lat0)), (lat - lat0) * 111200)
rows = json.load(sys.stdin)['features']
for f in sorted(rows, key=lambda f: metres(*f['geometry']['coordinates']))[:8]:
    p = f['properties']
    print(round(metres(*f['geometry']['coordinates'])), 'm |', p['Branch_Name_Chinese'] or p['Branch_Name_English'] or p['Name_of_Licensee_English'], '|', p['Name_of_Licensee_English'], '|', p['Address_English_only'], '| as at', p['As_at_Date'])
"
```

- Fields are the CSV columns with underscores (`Name_of_Licensee_English`, `Branch_Name_Chinese`,
  `Address_English_only`, `Address_Type_English`, `Address_Type_Chinese`, `As_at_Date`) plus `latitude` and `longitude` (numbers)
- An empty name is `null` here, not an empty string
- `where` with `LIKE` is case-sensitive and the names are in capitals: `Name_of_Licensee_English LIKE '%GLOBAL EXCHANGE%'`
- Positions are coarse and some are wrong: about half the rows share a point with another row,
  and one point is shared by addresses in Causeway Bay and in Central. Always give the address,
  and drop a result whose address is plainly in another area
- The layer is a separate copy of the register: its `As_at_Date` has read a day later than the CSV's with the same
  rows, and it lacked the two temporary premises rows the CSV had. For "is it licensed" use the CSV
- A bad `where` returns `{"error": ...}` with HTTP 200, and a request without `f=` HTTP 403.
  `hk-nearby` describes the CSDI query parameters in full

## Presentation Tips

- Show rates with proper decimal places (HIBOR to 5dp, exchange rates to 4dp)
- Aggregate Balance is in HKD millions — convert to billions for readability
- Compare with the previous record if the user asks about changes
- Use 📈📉 for rate movements
- Branches and ATMs: bank, address, service hours and distance. Strip `;;` and `<br>` from the hours
- Scam checks: say what the list is, the date of the newest record, and that a missing entry proves nothing
- Coin Cart: district, address, the dates and the `remarks` line
- Money service operators: licensee, branch name, address, address type and the `As at` date. Say what a
  missing name does and does not mean, and never give a verdict the register cannot support
- The best lending rate (最優惠利率) is in `hk-mortgage`
- Other HKMA datasets are documented at [apidocs.hkma.gov.hk](https://apidocs.hkma.gov.hk/)

Source: Hong Kong Monetary Authority. Specifications:
[HIBOR](https://apidocs.hkma.gov.hk/documentation/market-data-and-statistics/monthly-statistical-bulletin/er-ir/hk-interbank-ir-daily/),
[branches](https://apidocs.hkma.gov.hk/documentation/bank-svf-info/banks-branch-locator/),
[ATMs](https://apidocs.hkma.gov.hk/documentation/bank-svf-info/banks-atm-locator/),
[bank scams](https://apidocs.hkma.gov.hk/documentation/bank-svf-info/fraudulent-bank-scams/),
[scam alert feed](https://apidocs.hkma.gov.hk/documentation/scam-alert/),
[Coin Cart](https://apidocs.hkma.gov.hk/documentation/coin-cart-schedule/),
[SVF register](https://apidocs.hkma.gov.hk/documentation/bank-svf-info/register-svf-licensees/),
[query parameters](https://apidocs.hkma.gov.hk/documentation/).

Money service operators: Customs and Excise Department.
[Data dictionary](https://www.customs.gov.hk/filemanager/common/pdf/msos_dict_en.pdf),
[Licensing Guide](https://eservices.customs.gov.hk/MSOS/download/guideline/Licensing_Guide_en.pdf),
[dataset page](https://data.gov.hk/en-data/dataset/hk-customs-ced_stat-msos). The coordinates come through the CSDI Portal, which asks
users to name the Government and the CSDI Portal as the source ([terms](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)).
