---
name: hk-mortgage
description: Query Hong Kong residential mortgage statistics and the best lending rate from the Hong Kong Monetary Authority (HKMA 金管局). Use when the user asks about mortgage rates, property loan data, housing loan statistics, mortgage approval numbers, the state of the Hong Kong property lending market (按揭 / 樓按 / 按揭貸款), or what the best lending rate is now, when it last changed and what it was on a past date (最優惠利率 / P / prime rate). Monthly survey figures and one bank's published best lending rate; it does not give the mortgage rate a particular bank offers.
license: MIT
---

# HK Mortgage Skill

Query Hong Kong residential mortgage survey data from HKMA. No API key needed.

## API Endpoint

```bash
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/banking/residential-mortgage-survey"
```

### With Filters
```bash
# Latest record only
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/banking/residential-mortgage-survey?sortby=end_of_month&sortorder=desc&pagesize=1"

# Date range: `choose` names the date field that from/to apply to
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/banking/residential-mortgage-survey?choose=end_of_month&from=2025-01&to=2025-12"
```

## Response Format

```json
{
  "header": { "success": true },
  "result": {
    "records": [{
      "end_of_month": "2025-12",
      "outstanding_loans_amt": 1917499,
      "outstanding_loans_amt_mom": 0.002,
      "outstanding_loans_amt_yoy": 0.025,
      "new_loans_drawn_amt": 20010,
      "new_loans_drawn_amt_mom": 0.017,
      "new_loans_approved_amt": 31201,
      "new_loans_approved_amt_mom": 0.071,
      "new_loans_approved": 6068,
      "new_loans_approved_mom": 0.037,
      "new_loans_approved_avg_size": 5.14,
      "new_loans_approved_lv_ratio": 61,
      "delinquency_ratio": 0.14,
      "ir_new_loans_approved_hibor": 0.898,
      "ir_new_loans_approved_blr": 0.013,
      "ir_new_loans_approved_fixed": 0.048
    }]
  }
}
```

**Key Fields**:
- `outstanding_loans_amt` — Total outstanding mortgage loans (HKD million)
- `outstanding_loans_amt_mom` — Month-on-month change (decimal, e.g., 0.002 = 0.2%)
- `outstanding_loans_amt_yoy` — Year-on-year change
- `new_loans_drawn_amt` — New loans drawn down (HKD million)
- `new_loans_approved_amt` — New loans approved amount (HKD million)
- `new_loans_approved` — Number of new loan applications approved
- `new_loans_approved_avg_size` — Average loan size (HKD million)
- `new_loans_approved_lv_ratio` — Average loan-to-value ratio (%)
- `delinquency_ratio` — Mortgage delinquency ratio (%)
- `ir_new_loans_approved_hibor` — Share of new loans on HIBOR-based rates (decimal)
- `ir_new_loans_approved_blr` — Share on best lending rate (decimal)
- `ir_new_loans_approved_fixed` — Share on fixed rate (decimal)

## Query Parameters

| Param | Description | Example |
|-------|-------------|---------|
| `sortby` | Sort field | `end_of_month` |
| `sortorder` | Direction | `desc` |
| `pagesize` | Results per page | `10` |
| `choose` | Name of the date field that `from`/`to` apply to | `end_of_month` |
| `from` / `to` | Month range, inclusive (`YYYY-MM`) | `2025-01` / `2025-12` |

`choose=end_of_month` is required for `from`/`to` to work. A wrong value such as `by_date` returns HTTP 400.
Records come newest first by default.

## Best Lending Rate (最優惠利率)

```bash
# The rate now: the newest record
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/hkd-ir-effdates?pagesize=1&fields=effect_date,best_lending_rate"

# The rate in force on a past date: the newest record on or before {DATE}
curl -s "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/hkd-ir-effdates?choose=effect_date&from=1971-01-01&to={DATE}&pagesize=1"
```

One record for each date the rate changed, newest first, back to 1971:

```json
{ "effect_date": "2025-10-31", "best_lending_rate": 5, "dr_1w": null, "dr_1m": null, "dr_3m": null, "dr_6m": null, "dr_12m": null, "savings_deposit_rate": null }
```

- `effect_date` — Date the rate took effect (`YYYY-MM-DD`). It stays in force until the date of the next record
- `best_lending_rate` — Percent per annum. A whole number comes without decimals (`5`, `5.125`)
- `dr_1w`, `dr_1m`, `dr_3m`, `dr_6m`, `dr_12m`, `savings_deposit_rate` — Former maximum time and savings
  deposit rates under the Hong Kong Association of Banks' interest rate rules. `null` on every
  record after May 2001. Leave them out with `fields`

**One bank's rate.** The HKMA documents this series as "the rate quoted by the Hongkong and
Shanghai Banking Corporation Limited". The API has no other bank's best lending rate, so say
whose rate it is. It is a reference rate: what a bank charges on a particular mortgage is not in this data.

The series belongs to the Monthly Statistical Bulletin, which is published in batches, so a
change made in the last few weeks may not be there yet. Always show `effect_date`.
For HIBOR use `hk-finance`.

## Tips

- Amounts are in HKD millions — divide by 1000 for billions
- MoM/YoY changes are decimals (multiply by 100 for percentage)
- Data updates monthly, usually with 1-2 month lag
- Useful for property market analysis and trend tracking
- Use 📊 and trend arrows (📈📉) when presenting

Source: Hong Kong Monetary Authority. Specifications:
[residential mortgage survey](https://apidocs.hkma.gov.hk/documentation/market-data-and-statistics/monthly-statistical-bulletin/banking/residential-mortgage-survey/),
[Hong Kong dollar interest rates as at effective dates](https://apidocs.hkma.gov.hk/documentation/market-data-and-statistics/monthly-statistical-bulletin/er-ir/hkd-ir-effdates/).
