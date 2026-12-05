---
name: hk-finance
description: Query Hong Kong financial and monetary data from the Hong Kong Monetary Authority (HKMA). Use when the user asks about HKD exchange rates, HIBOR interest rates, interbank liquidity, aggregate balance, Hong Kong monetary statistics, or financial market data. Provides daily monetary statistics and market data.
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
- `hibor_overnight` — HIBOR overnight rate (%)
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

## Query Parameters

| Param | Description | Example |
|-------|-------------|---------|
| `pagesize` | Records per page (default 100) | `10` |
| `offset` | Skip this many records | `100` |
| `sortby` | Field to sort on | `end_of_date` |
| `sortorder` | `asc` or `desc` | `desc` |
| `choose` | **Name of the date field** that `from`/`to` apply to | `end_of_date` |
| `from` / `to` | Date range, inclusive | `2026-02-01` / `2026-02-16` |

`choose` must be the date field of that dataset (`end_of_date` for liquidity, `end_of_day`
for exchange rates). Without a valid `choose`, `from`/`to` are ignored or the API returns HTTP 400.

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

## Presentation Tips

- Show rates with proper decimal places (HIBOR to 5dp, exchange rates to 4dp)
- Aggregate Balance is in HKD millions — convert to billions for readability
- Compare with the previous record if the user asks about changes
- Use 📈📉 for rate movements
- Other HKMA datasets are documented at [apidocs.hkma.gov.hk](https://apidocs.hkma.gov.hk/)
