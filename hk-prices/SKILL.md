---
name: hk-prices
description: Compare supermarket and chain store prices and discount offers in Hong Kong, and check petrol and diesel pump prices, using the Consumer Council's Online Price Watch and Oil Price Watch open data. Use when the user asks which supermarket is cheapest for a product, the price of an item at Wellcome, PARKnSHOP, Market Place, AEON, Watsons, Mannings, DCH Food Mart, Sasa or Lung Fung, what offers are on, today's petrol or diesel price, or 格價 / 邊間超市平 / 優惠 / 油價 questions.
license: MIT
---

# HK Prices Skill

Product prices at the big chains and auto-fuel pump prices, from the Consumer Council (消費者委員會).
No API key needed.

## Online Price Watch 格價資訊通

```bash
curl -s "https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch.json"
```

**The file is about 2.8 MB.** Never read it into context. Download it once and filter it with a
script (see [Searching](#searching)).

### Response Format

A JSON array with one object per product:

```json
{
  "code": "P000005413",
  "brand": { "en": "Garden", "zh-Hant": "嘉頓", "zh-Hans": "嘉顿" },
  "name": { "en": "Chiffon Cake (Lemon Flavour) 60g", "zh-Hant": "雪芳蛋糕 (檸檬味) 60克", "zh-Hans": "雪芳蛋糕 (柠檬味) 60克" },
  "cat1Name": { "en": "Bakery / Cereals / Spreads", "zh-Hant": "麵包蛋糕 / 穀類早餐 / 麵包醬", "zh-Hans": "面包蛋糕 / 谷类早餐 / 面包酱" },
  "cat2Name": { "en": "Cakes", "zh-Hant": "蛋糕", "zh-Hans": "蛋糕" },
  "cat3Name": { "en": "Chiffon cakes", "zh-Hant": "雪芳蛋糕", "zh-Hans": "雪芳蛋糕" },
  "prices": [
    { "supermarketCode": "WELLCOME", "price": "10.00" },
    { "supermarketCode": "PARKNSHOP", "price": "10.00" },
    { "supermarketCode": "JASONS", "price": "10.50" },
    { "supermarketCode": "AEON", "price": "8.50" }
  ],
  "offers": [
    { "supermarketCode": "WELLCOME", "en": "2 for $15.00", "zh-Hant": "買2件$15.00", "zh-Hans": "买2件$15.00" },
    { "supermarketCode": "AEON", "en": "Buy 2 at $13.50", "zh-Hant": "買2件$13.50", "zh-Hans": "买2件$13.50" }
  ]
}
```

**Fields**:
- `code` — product code used by Online Price Watch. Usually a string; treat it as text
- `brand`, `name` — brand and product name in English (`en`), Traditional Chinese (`zh-Hant`)
  and Simplified Chinese (`zh-Hans`). The pack size is part of the name
- `cat1Name`, `cat2Name`, `cat3Name` — three category levels, broad to narrow, same three languages
- `prices[]` — single-item price at each chain that stocks the product. `price` is HK dollars
  **as a string** (`"10.00"`): convert before comparing
- `offers[]` — discount offers at a chain, in the three languages. Several offers at one chain
  are joined with ` / ` in one string. Empty list when there is none

### Chain codes

| `supermarketCode` | Chain | 商店 |
|-------------------|-------|------|
| `WELLCOME` | Wellcome | 惠康 |
| `PARKNSHOP` | PARKnSHOP | 百佳 |
| `JASONS` | Market Place | Market Place |
| `AEON` | AEON | AEON |
| `WATSONS` | Watsons | 屈臣氏 |
| `MANNINGS` | Mannings | 萬寧 |
| `DCHFOOD` | DCH Food Mart | 大昌食品 |
| `SASA` | Sasa | 莎莎 |
| `LUNGFUNG` | Lung Fung | 龍豐 |

### Top-level categories (`cat1Name.en`)

Bakery / Cereals / Spreads · Beer / Wines / Spirits · Candies / Biscuits / Snacks ·
Dairy / Soy products / Eggs · Drinks · Household / Pet food and care · Milk powder / Baby care ·
Noodles / Cooking needs / Processed food (cold) · Personal care ·
Rice / Oil / Canned food / Fruits / Vegetables / Meat

### Searching

There is no search parameter: filter on the client. Match the user's words against `name`,
`brand` and the category names in both languages.

```bash
curl -s -o /tmp/pricewatch.json "https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch.json"
python3 - "洗頭水" <<'EOF'
import json, sys
words = [w.lower() for w in sys.argv[1:]]
for p in json.load(open("/tmp/pricewatch.json", encoding="utf-8-sig")):
    text = " ".join(p[k][lang] for k in ("brand", "name", "cat2Name", "cat3Name") for lang in ("en", "zh-Hant")).lower()
    if all(w in text for w in words):
        prices = sorted(p["prices"], key=lambda x: float(x["price"]))
        offers = {o["supermarketCode"]: o["zh-Hant"] for o in p["offers"]}
        print(p["brand"]["zh-Hant"], p["name"]["zh-Hant"])
        for x in prices:
            print(f'   {x["supermarketCode"]:10} ${x["price"]}  {offers.get(x["supermarketCode"], "")}')
EOF
```

A broad word returns many products. Narrow it with the brand or pack size, or show the
few cheapest and ask which one the user means.

### Freshness

The file is rebuilt once a day and has **no date inside**. The only timestamp is the HTTP header:

```bash
curl -sI "https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch.json" | grep -i last-modified
```

The header is in GMT. Add 8 hours for Hong Kong time, and tell the user the date of the data.

### Limits to state

- It is a fixed basket of a few thousand products, not everything on the shelf. "Not found"
  means the Consumer Council does not track that product, not that no shop sells it
- Not every chain has a price for every product, and some products are priced at one chain
  only. Compare only the chains listed for that product
- `price` is the single-item price. An offer can make another chain cheaper for two or more:
  show offers beside prices, and do not calculate an offer price unless the text is unambiguous
- Prices are per chain, not per branch
- Compare like with like: the same `code`, or at least the same brand and pack size
- CSV versions exist, one row per product and chain, at
  `https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch_zh-Hant.csv` (also `_en`, `_zh-Hans`).
  They start with a byte order mark and are over 1 MB each

## Auto-fuel pump prices 油價資訊通

```bash
curl -s "https://www.consumer.org.hk/pricewatch/oilwatch/opendata/oilprice.json"
```

```json
[
  {
    "type": { "en": "Standard Petrol", "tc": "無鉛汽油", "sc": "无铅汽油" },
    "prices": [
      { "vendor": { "en": "Sinopec", "tc": "中石化", "sc": "中石化" }, "price": "34.72" },
      { "vendor": { "en": "Shell", "tc": "蜆殼", "sc": "蚬壳" }, "price": "34.72" }
    ]
  }
]
```

- `type` — fuel type: `Standard Petrol` 無鉛汽油, `Premium Petrol` 特級無鉛汽油, `Diesel` 柴油
- `prices[].vendor` — oil company. Note the language keys here are `en` / `tc` / `sc`, not the
  `zh-Hant` / `zh-Hans` used by Online Price Watch
- `prices[].price` — pump price in **HK dollars per litre**, as a string

These are pump prices (零售牌價). Discounts from cards or promotions are not in the data, so
say "pump price", not "what you will pay". The file is small and has no date inside; it is
updated when prices change.

## Presentation Guidelines

- Sort by price, cheapest first, and name the chain in the user's language
- Put any offer text next to the chain it belongs to
- State the date of the data and that prices are from the Consumer Council's Online Price Watch
- Use 🛒 for products and ⛽ for fuel
- Do not present a small difference as a recommendation to travel: say what the prices are

## Attribution

Data: Consumer Council (消費者委員會), Online Price Watch and Oil Price Watch, published as open data
on DATA.GOV.HK. Credit the Consumer Council when you show prices. The Council is a statutory
body, not a government department.

Specifications:
[Online Price Watch](https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch_data_dictionary.pdf),
[Auto-fuel pump prices](https://oil-price.consumer.org.hk/assets/opendata/oilprice_data_dictionary.pdf).
Dataset pages: [Online Price Watch](https://data.gov.hk/en-data/dataset/cc-pricewatch-pricewatch),
[Pump Prices of Auto-Fuels](https://data.gov.hk/en-data/dataset/cc-oilprice-oilprice).
