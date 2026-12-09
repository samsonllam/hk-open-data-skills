---
name: hk-finance
description: Query Hong Kong financial, monetary and everyday banking data from the Hong Kong Monetary Authority (HKMA 金管局). Use when the user asks about HKD exchange rates, HIBOR interest rates for any tenor from overnight to 12 months (銀行同業拆息), interbank liquidity, aggregate balance or Hong Kong monetary statistics; where the nearest bank branch or ATM is (銀行分行 / 櫃員機), including ATMs that give out RMB or foreign currency; whether a website, email or message claiming to come from a bank has been reported as fraudulent (偽冒銀行網站 / 釣魚電郵 / 銀行騙案); where the Coin Cart is this week or in the coming weeks (收銀車); or whether an e-wallet or stored value facility operator holds an HKMA licence (儲值支付工具). Provides daily and monthly monetary statistics, the branch and ATM lists of retail banks, the HKMA list of reported bank scams, the coin collection schedule and the SVF licensee register.
license: MIT
---

# HK Finance Skill

Query Hong Kong financial data from the HKMA (金管局) Open API. No API key needed.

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
- `start_date`, `end_date` — Start and end date of the stay (`YYYY-MM-DD`). Each record seen ran from a Monday to the Sunday
- `cart_no` — Which vehicle (a number)
- `district` — District, e.g. `Central and Western District` / `中西區`
- `address` — Where it parks. A `;` marks a line break
- `latitude`, `longitude` — Numbers, or `null`. In December 2026 only the current week's
  records had coordinates
- `remarks` — Days without service, e.g. `Service suspended on Wednesday 9 December` /
  `12月9日星期三暫停`. Always show it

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

## Presentation Tips

- Show rates with proper decimal places (HIBOR to 5dp, exchange rates to 4dp)
- Aggregate Balance is in HKD millions — convert to billions for readability
- Compare with the previous record if the user asks about changes
- Use 📈📉 for rate movements
- Branches and ATMs: bank, address, service hours and distance. Strip `;;` and `<br>` from the hours
- Scam checks: say what the list is, the date of the newest record, and that a missing entry proves nothing
- Coin Cart: district, address, the dates and the `remarks` line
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
