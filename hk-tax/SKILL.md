---
name: hk-tax
description: Look up Hong Kong salaries tax and personal assessment figures from the Inland Revenue Department (IRD 稅務局) by year of assessment - allowances (免稅額 - basic, married person's, child, dependent parent or grandparent, dependent brother or sister, single parent, disability), maximum deductions (扣除上限 - MPF contributions, self-education, home loan interest, domestic rents, VHIS premiums, annuity premiums and MPF voluntary contributions, elderly residential care, charitable donations), the progressive tax bands and rates, the standard rate, and the one-off tax reduction (稅款寬減). Use when the user asks 基本免稅額幾多, 供養父母免稅額, 子女免稅額, 薪俸稅稅率 / 稅階, 標準稅率, 稅款寬減上限, how much a deduction is capped at, how allowances changed between years, or wants a rough estimate of salaries tax (薪俸稅 / 要交幾多稅) on an annual income. Gives the published figures and an estimate only - it is not tax advice and it does not decide who is eligible for an allowance or deduction.
license: MIT
---

# HK Tax Skill

Salaries tax (薪俸稅) and personal assessment (個人入息課稅) figures by year of assessment, from
four small CSV files published by the Inland Revenue Department (稅務局). No API key needed.

Two rules for every answer:

1. **Name the year of assessment** (課稅年度). A year of assessment runs from 1 April to
   31 March of the following year, and is written `2026/27` for 1 April 2026 to 31 March 2027.
2. **A computed amount is an estimate, not tax advice.** The files hold amounts and rates.
   They do not hold the conditions for claiming them. See "What the files cannot tell you".

## The Four Files

```bash
curl -s "https://www.ird.gov.hk/datagovhk/allowance.csv"       # allowances 免稅額
curl -s "https://www.ird.gov.hk/datagovhk/deduction.csv"       # maximum deductions 扣除上限
curl -s "https://www.ird.gov.hk/datagovhk/tax_rate.csv"        # tax bands and rates 稅率
curl -s "https://www.ird.gov.hk/datagovhk/tax_reduction.csv"   # one-off tax reduction 稅款寬減
```

Each file is about 2 KB or less: read it whole.

**Format, the same in all four**:
- Plain ASCII text, no byte order mark, CRLF line endings
- One header row, then one row per year of assessment, **newest first**
- `Assessment_Year` is `YYYY/YY`, e.g. `2026/27`. Match it as a string
- Amounts are whole Hong Kong dollars with no thousands separator: `145000`
- Percentages are text with a percent sign: `2%`, `35%`, `100%`
- `N.A.` means the item did not exist in that year. It is not zero and not "unknown"
- There is no date column. The newest `Assessment_Year` and the HTTP `Last-Modified` header
  are the only freshness signals

**Years covered**: `allowance.csv`, `deduction.csv` and `tax_rate.csv` run from `2009/10` to the
newest year. `tax_reduction.csv` also starts at `2009/10` but its newest row can be **a year
behind** the other three (in December 2026 it ended at `2025/26` while the others had `2026/27`).

**There are no "from this year onwards" rows.** Every year has its own row, even when nothing
changed. For a year later than the newest row, say the file does not have it yet. The IRD's
own table labels its newest column "and onwards, until superseded", so the newest row is the
best available figure but it can change. The files do not say whether the newest year's
figures are already law.

### Which year

If the user does not name a year, use the year of assessment that contains today, say which
one it is, and offer the year before: a tax return or a tax bill in the user's hand may be
for an earlier year.

```bash
python3 -c "
import datetime as d
t = d.datetime.now(d.timezone(d.timedelta(hours=8))).date()
y = t.year if t.month >= 4 else t.year - 1
print(f'{y}/{(y + 1) % 100:02d}')"
```

### Show one year

```bash
curl -s "https://www.ird.gov.hk/datagovhk/allowance.csv" | python3 -c "
import csv, sys
rows = list(csv.DictReader(sys.stdin))
year = rows[0]['Assessment_Year']          # newest year; or set the year the user asked for
row = next(r for r in rows if r['Assessment_Year'] == year)
for name, value in row.items():
    print(name, value if not value.isdigit() else f'\${int(value):,}')
"
```

## Allowances (`allowance.csv`)

| Column | Allowance | 免稅額 |
|--------|-----------|--------|
| `Basic` | Basic Allowance | 基本免稅額 |
| `Married_Person` | Married Person's Allowance | 已婚人士免稅額 |
| `Child` | Child Allowance, for each of the 1st to 9th child | 子女免稅額（每名計算，第一名至九名子女） |
| `Child_newborn` | Child Allowance, for each child born during the year | 子女免稅額（在每名子女出生的課稅年度） |
| `Dependent_Brother_Sister` | Dependent Brother or Sister Allowance, for each dependant | 供養兄弟姊妹免稅額 |
| `Dependent_Parent_60` | Dependent Parent and Dependent Grandparent Allowance, for each dependant aged 60 or above, or eligible to claim an allowance under the Government's Disability Allowance Scheme | 供養父母及供養祖父母或外祖父母免稅額（年齡為60歲或以上，或有資格按政府傷殘津貼計劃申索津貼） |
| `Dependent_Parent_55` | The same allowance, for each dependant aged 55 or above but below 60 | 同上（年齡為55歲或以上，但未滿60歲） |
| `Additional_Dependent_Parent_60` | Additional Dependent Parent and Dependent Grandparent Allowance, same age rule as `Dependent_Parent_60` | 供養父母及供養祖父母或外祖父母額外免稅額 |
| `Additional_Dependent_Parent_55` | Additional allowance, same age rule as `Dependent_Parent_55` | 同上（55歲或以上，但未滿60歲） |
| `Personal_Disability_Allowance` | Personal Disability Allowance. `N.A.` before `2018/19` | 傷殘人士免稅額 |
| `Single_Parent` | Single Parent Allowance | 單親免稅額 |
| `Disabled_Dependant` | Disabled Dependant Allowance, for each dependant | 傷殘受養人免稅額（每名計算） |

How the columns combine, from the IRD's published tables and pages (linked at the end):

- A person gets `Basic`, **or** `Married_Person` when granted the married person's allowance.
  Never add both
- `Child_newborn` is an **increase on top of** `Child` for that child, not a replacement.
  From `2026/27` the IRD table adds a note that the additional child allowance is given for
  each child in the first two years following childbirth. The CSV has no column or flag for
  that note
- `Additional_Dependent_Parent_*` is **on top of** `Dependent_Parent_*`, for a dependant who
  lived with the taxpayer continuously throughout the whole year
- `Single_Parent` is added to `Basic` and `Child`: one of its conditions is that a child
  allowance is granted for the year
- `Disabled_Dependant` is granted **in addition to** the married person's, child, dependent
  parent or grandparent, or dependent brother or sister allowance for the same person

## Deductions (`deduction.csv`)

Each value is a **maximum limit** for the year, not an amount everyone gets. The deduction is
what the person actually paid, up to the limit.

| Column | Deduction | 扣除項目 |
|--------|-----------|----------|
| `Self_Education_Expenses` | Expenses of Self-Education | 個人進修開支 |
| `Elderly_Residential_Care_Expenses` | Elderly Residential Care Expenses | 長者住宿照顧開支 |
| `Home_Loan_Interest_Basic_Deduction` | Home Loan Interest, basic deduction | 居所貸款利息基本扣除 |
| `Home_Loan_Interest_Additional_Deduction` | Home Loan Interest, additional deduction. `N.A.` before `2024/25` | 居所貸款利息額外扣除 |
| `Mandatory_Contributions_to_Recognized_Retirement_Schemes` | Mandatory Contributions to Recognized Retirement Schemes (MPF) | 向認可退休計劃支付的強制性供款 |
| `VHIS` | Qualifying Premiums Paid under Voluntary Health Insurance Scheme Policy, **for each insured person**. `N.A.` before `2019/20` | 根據自願醫保計劃保單繳付的合資格保費（每名受保人計算） |
| `TVC` | Qualifying Annuity Premiums and Tax Deductible MPF Voluntary Contributions. `N.A.` before `2019/20` | 合資格年金保費及可扣稅強積金自願性供款 |
| `Domestic_Rents_Basic_Deduction` | Domestic Rents, basic deduction. `N.A.` before `2022/23` | 住宅租金基本扣除 |
| `Domestic_Rents_Additional_Deduction` | Domestic Rents, additional deduction. `N.A.` before `2024/25` | 住宅租金額外扣除 |
| `Approved_Charitable_Donations` | Approved Charitable Donations. A **percentage**, e.g. `35%`, of (Income - Allowable Expenses - Depreciation Allowances) | 認可慈善捐款［（入息 - 可扣除支出 - 折舊免稅額）x 百分率］ |
| `Assisted_Reproductive_Service_Expenses` | Assisted Reproductive Service Expenses. `N.A.` before `2024/25` | 輔助生育服務開支 |

The data dictionary spells the second column `Elderly_Residential_Care_Expense`; the file has
`Elderly_Residential_Care_Expenses`. Outgoings and expenses "wholly, exclusively and
necessarily incurred in the production of the assessable income" are also deductible but have
no fixed limit, so they are not in this file.

## Tax Rates (`tax_rate.csv`)

**Progressive rates**, charged on net chargeable income (應課稅入息實額):

| Columns | Meaning |
|---------|---------|
| `NCI_first`, `rate_first`, `tax_first` | Width of the first band in dollars, its rate, and the tax on a full band |
| `NCI_next_1`, `rate_next_1`, `tax_next_1` | The next band, same three values |
| `NCI_next_2`, `rate_next_2`, `tax_next_2` | The next band |
| `NCI_next_3`, `rate_next_3`, `tax_next_3` | The next band. `N.A.` for `2017/18` and before, when there were three bands |
| `remainder_rate` | Rate on everything above the bands |

`NCI_*` is the **width** of a band, not a running total: the bands stack.

**Standard rate** (標準稅率), charged on net income:

| Columns | Meaning |
|---------|---------|
| `standard_rate_1` | The standard rate. When `net_income_1` is `N.A.` it applies to all net income |
| `net_income_1` | From `2024/25`: the amount of net income charged at `standard_rate_1` |
| `tax_standard_rate_1` | From `2024/25`: tax on a full first tier |
| `remainder_standard_rate` | From `2024/25`: rate on net income above `net_income_1` |

## Tax Reduction (`tax_reduction.csv`)

| Column | Meaning |
|--------|---------|
| `Tax_Reduction_p` | Percentage of the tax that is waived, e.g. `100%` (寬減稅款的百分比) |
| `Max_Amt` | Maximum reduction per case, in dollars (每宗個案寬減上限) |
| `Salaries_tax`, `Profits_tax`, `Personal_Assessment` | `T` if the reduction applies to that tax type, `F` if not |

The reduction is `Tax_Reduction_p` of the tax, capped at `Max_Amt`. **If a year has no row,
do not assume a reduction for it**: say none is in the file for that year.

## How Salaries Tax Is Computed

The IRD's own explanation (its tax computation page and its PAM 61 table, both linked at the
end), which is as far as this skill goes:

> Net Chargeable Income = Total Income - Deductions - Allowances
> Net Income = Total Income - Deductions
> Salaries Tax payable is calculated at progressive rates on your net chargeable income or at
> standard rate on your net income, whichever is lower. It is further reduced by the tax
> reduction, subject to a maximum.

應繳稅款是以應課稅入息實額按累進稅率計算；或以入息淨額（未有扣除免稅額）按標準稅率計算，兩者取較低的稅款額徵收，
再扣除稅款寬減，但不超過寬減上限。

Estimate for one person. Set `YEAR` (empty = the year of assessment that contains today),
the annual income, the total of the deductions the user gave (each already capped at its
limit), and the allowance columns to add, repeating a name for each dependant:

```bash
YEAR="" INCOME=500000 DEDUCTIONS=18000 ALLOWANCES="Basic,Dependent_Parent_60,Dependent_Parent_60" python3 - <<'EOF'
import csv, datetime as dt, io, os, urllib.request

def table(name):
    body = urllib.request.urlopen(f"https://www.ird.gov.hk/datagovhk/{name}.csv", timeout=30).read().decode("utf-8-sig")
    return {r["Assessment_Year"]: r for r in csv.DictReader(io.StringIO(body))}

def num(v):
    return None if v == "N.A." else float(v.rstrip("%")) / 100 if v.endswith("%") else int(v)

today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
start = today.year if today.month >= 4 else today.year - 1
year = os.environ.get("YEAR") or f"{start}/{(start + 1) % 100:02d}"
income, deductions = int(os.environ["INCOME"]), int(os.environ["DEDUCTIONS"])
allow, rate, cut = table("allowance").get(year), table("tax_rate").get(year), table("tax_reduction").get(year)
if not allow or not rate:
    raise SystemExit(f"{year} is not in the files: say so, do not use another year's figures silently")
allowances = sum(num(allow[name]) for name in os.environ["ALLOWANCES"].split(","))
net_income = max(income - deductions, 0)
nci = max(net_income - allowances, 0)

progressive, left = 0.0, nci
for band in ("first", "next_1", "next_2", "next_3"):
    width = num(rate[f"NCI_{band}"])
    if width is not None:
        progressive += min(left, width) * num(rate[f"rate_{band}"])
        left -= min(left, width)
progressive += left * num(rate["remainder_rate"])

tier = num(rate["net_income_1"])
if tier is None:
    standard = net_income * num(rate["standard_rate_1"])
else:
    standard = min(net_income, tier) * num(rate["standard_rate_1"]) + max(net_income - tier, 0) * num(rate["remainder_standard_rate"])

tax = min(progressive, standard)
print(f"Year of assessment {year}: allowances {allowances:,}, net income {net_income:,}, net chargeable income {nci:,}")
print(f"At progressive rates {progressive:,.0f} | at standard rate {standard:,.0f} | lower {tax:,.0f}")
if cut and cut["Salaries_tax"] == "T":
    reduction = min(tax * num(cut["Tax_Reduction_p"]), num(cut["Max_Amt"]))
    print(f"Tax reduction {reduction:,.0f} -> estimated salaries tax {tax - reduction:,.0f}")
else:
    print(f"No tax reduction in the file for {year} -> estimated salaries tax {tax:,.0f}")
EOF
```

An `N.A.` allowance makes the script stop with an error: that allowance did not exist in that
year, so leave it out.

## What the Files Cannot Tell You

Say these limits when they matter, and do not fill them from memory:

- **Eligibility.** Who counts as a dependent parent, when the additional allowances or the
  additional home loan and rent deductions apply, which premiums or courses qualify: none of
  this is in the files. Ask the user which allowances and deductions they claim, and point to
  the IRD pages below for the conditions
- **What counts as income**, and expenses with no fixed limit
- **Married couples.** Joint assessment against separate taxation needs both incomes and the
  IRD's rules. Send the user to the IRD Tax Calculator rather than guessing
- **Personal assessment**, property tax and profits tax. `tax_reduction.csv` only flags
  whether the reduction covers them
- **The amount on a tax bill.** The IRD also charges provisional tax, which "is usually based
  on the income less the allowances of the preceding year". The estimate here is the tax for
  one year of assessment only, so it may not match the amount on a bill
- **A year that is not in the files**, and a tax reduction that has no row yet

## Presentation Guidelines

- Start with the year of assessment: "2026/27 課稅年度（2026年4月1日至2027年3月31日）"
- Format dollars with thousands separators: `$145,000`
- For an estimate, show the working: income, deductions, allowances used, net chargeable
  income, tax at progressive rates, tax at the standard rate, the lower one, the tax reduction
- Say which allowances and deductions you assumed, and that the IRD decides eligibility
- End with: this is an estimate from the IRD's published figures, not tax advice; the
  IRD Tax Calculator gives the department's own computation
- When comparing years, quote each year's own row. Do not describe a change as new without
  checking the row before it
- Use 🧾 for a tax estimate

Source: Inland Revenue Department. Data dictionaries:
[allowances](https://www.ird.gov.hk/datagovhk/Allowance_DataDictionary_bi.pdf),
[deductions](https://www.ird.gov.hk/datagovhk/Deduction_DataDictionary_bi.pdf),
[tax rates](https://www.ird.gov.hk/datagovhk/TaxRate_DataDictionary_bi.pdf),
[tax reduction](https://www.ird.gov.hk/datagovhk/TaxReduction_DataDictionary_bi.pdf).
Dataset pages: [allowances](https://data.gov.hk/en-data/dataset/hk-ird-ird_json-tax-allowance),
[deductions](https://data.gov.hk/en-data/dataset/hk-ird-ird_json-tax-deduction),
[tax rates](https://data.gov.hk/en-data/dataset/hk-ird-ird_json-tax-rate),
[tax reduction](https://data.gov.hk/en-data/dataset/hk-ird-ird_json-tax-reduction).

The IRD's explanations, for the user to read and for anything this skill does not cover:
- [How salaries tax is computed, and the IRD Tax Calculator](https://www.gov.hk/en/residents/taxes/etax/services/tax_computation.htm) ([中文](https://www.gov.hk/tc/residents/taxes/etax/services/tax_computation.htm))
- [Tax rates of salaries tax and personal assessment](https://www.gov.hk/en/residents/taxes/taxfiling/taxrates/salariesrates.htm)
- [Allowances, deductions and tax rate table, PAM 61](https://www.ird.gov.hk/eng/pdf/pam61e.pdf) ([中文](https://www.ird.gov.hk/chi/pdf/pam61c.pdf))
- [Conditions for each allowance](https://www.gov.hk/en/residents/taxes/salaries/allowances/allowances/allowances.htm)
  and [for each deduction](https://www.gov.hk/en/residents/taxes/salaries/allowances/deductions/index.htm)
