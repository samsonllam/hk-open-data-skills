---
name: hk-food-safety
description: Check Hong Kong food alerts and allergy alerts from the Centre for Food Safety (CFS 食物安全中心, part of the Food and Environmental Hygiene Department) - the newest alerts telling the public not to eat a product because of contamination, a level above the legal limit, foreign matter or an allergen missing from the label, with the product name, brand, batch and best-before date as published. Use when the user asks whether there is any food recall or food alert in Hong Kong lately, whether a named snack, drink, milk powder or other packaged food has been recalled or is safe to eat, about allergen alerts, or 有冇食物回收 / 食物警報 / 食物敏感警報 / 致敏物警報 / 呢隻零食係咪被回收 / 回收奶粉 / 食安中心. Holds only the newest alerts of the past few months, so it can show that a product is under an alert but cannot clear a product as safe. Not medical advice, not restaurant hygiene, food poisoning cases or food premises licences, and not nutrition or diet advice.
license: MIT
---

# HK Food Safety Skill

Food alerts and allergy alerts (食物警報 / 致敏物警報) from the Centre for Food Safety (CFS 食物安全中心),
part of the Food and Environmental Hygiene Department (FEHD 食物環境衞生署). No API key needed.

## Data Sources

| What | URL | Size |
|------|-----|------|
| The Centre's RSS feed of alerts | `https://www.cfs.gov.hk/filemanager/foodalert/english/foodalert.xml` | under 10 KB |
| Open-data copy listed on DATA.GOV.HK | `https://www.cfs.gov.hk/filemanager/foodalert/english/foodalert_datagovhk.xml` | under 10 KB |

For Traditional Chinese replace `english` with `tc_chi`, for Simplified Chinese with `sc_chi`.

The two files have the same format and each holds the 10 newest alerts it knows of.
**Read both and merge them.** The open-data copy stops being updated from time to time: on
12 Dec 2026 its newest alert was dated 6 Oct 2026 while the RSS feed went up to 17 Nov 2026,
and the DATA.GOV.HK archive shows it unchanged from December 2022 to September 2024, with the
alerts issued in between never appearing in it. The RSS feed is the one behind the "RSS" link
on the Centre's home page. It is not in the DATA.GOV.HK catalogue and has no specification of
its own; its tags are the ones the open-data specification describes.

## The feed

```bash
curl -s "https://www.cfs.gov.hk/filemanager/foodalert/english/foodalert.xml"
curl -s "https://www.cfs.gov.hk/filemanager/foodalert/english/foodalert_datagovhk.xml"
```

RSS 2.0, one `<item>` per alert, newest first:

```xml
<item><title><![CDATA[Nitrofuran metabolite found in prepackaged frozen shrimp sample]]></title>
<description><![CDATA[<p>Product name: 去腸白蝦仁 (Not available in English)</p>
<p>Place of origin: China</p>
<p>Distributor: Linson Global Seafood Trading Limited</p>
<p>Weight: 200 grams</p>
<p>Best-before date: January 22, 2028</p>]]></description>
<link><![CDATA[http://www.cfs.gov.hk/english/whatsnew/whatsnew_fa/{YYYY}_{N}.html]]></link>
<pubDate><![CDATA[Sun, 04 Oct 2026 16:00:00 GMT]]></pubDate>
</item>
```

- `title` — subject of the alert: one line naming the kind of food and, usually, the reason
- `description` — the product details as HTML: lines of `Label: value` in `<p>` or split by `<br />`
- `link` — the alert on the Centre's website. `{YYYY}` is the year and `{N}` a running number
  that carries on from year to year (`2026_629` in the item above)
- `pubDate` — date of the alert. **It is written in GMT and is nearly always `16:00:00 GMT`,
  which is midnight in Hong Kong: add 8 hours to get the Hong Kong date.** Read as it stands
  it gives the day before (the item above is the alert of 5 Oct 2026). There is no time of day

All four values are in CDATA sections and an item has no other tags (no `guid`, no category).
The file starts with a UTF-8 byte order mark. The channel has `title`, `link` (the Centre's
page listing all alerts), `description`, `language` and `image`, and nothing that says when
the file was last updated.

## Listing the alerts

Both files in one call, merged, newest first, with the Hong Kong date:

```bash
curl -s "https://www.cfs.gov.hk/filemanager/foodalert/english/foodalert.xml" \
        "https://www.cfs.gov.hk/filemanager/foodalert/english/foodalert_datagovhk.xml" | python3 -c "
import html, re, sys
from datetime import timedelta
from email.utils import parsedate_to_datetime
body = sys.stdin.buffer.read().decode('utf-8', 'replace')
def text(item, tag):
    m = re.search(rf'<{tag}><!\[CDATA\[(.*?)\]\]></{tag}>', item, flags=re.S)
    return m.group(1).strip() if m else ''
alerts = {}
for item in re.findall(r'<item>(.*?)</item>', body, flags=re.S):
    day = (parsedate_to_datetime(text(item, 'pubDate')) + timedelta(hours=8)).date()  # Hong Kong date
    link = text(item, 'link')
    link = link[link.rfind('http'):]                 # a link has been seen with the site prefix doubled
    desc = re.sub(r'<br\s*/?>|</p>', '\n', text(item, 'description'))
    desc = html.unescape(re.sub(r'<[^>]+>', '', desc)).replace('\xa0', ' ')
    lines = [' '.join(line.split()) for line in desc.split('\n') if line.strip()]
    key = (day, text(item, 'title'))
    if key not in alerts or lines:                   # the same alert is often in both files: keep the one with details
        alerts[key] = (link, lines)
for (day, title), (link, lines) in sorted(alerts.items(), reverse=True):
    print(day, '|', title)
    print('   ', link)
    for line in lines:
        print('       ', line)
"
```

## What an item tells you, and what it does not

In the feed: the date, the subject line, and the block of product details. The labels are
free text and vary from alert to alert: `Product name`, `Brand`, `Place of origin`,
`Net weight` / `Net volume` / `Pack size`, `Best-before date` / `Use-by date`,
`Lot number` / `Batch number`, `Importer` / `Distributor` / `Retailer`, sometimes `Hotline`.
Read them as text; do not expect a fixed set.

Not in the feed, only on the linked page: the reason in full (what was tested and what was
found), what the Centre did (stop of sale, recall by the importer), the advice to consumers
and to the trade, and the alert type. The subject line is all the feed says about the reason.
The alert pages are web pages, not data: give the user the link and do not fetch the page to
fill in details.

**Food alert or allergy alert**: the feed has no field for it. A title that names an
allergen (`undeclared allergen (milk)`, `may contain allergen (peanuts)`, 致敏物 in Chinese)
is an allergy alert, but the Centre has also classed alerts titled
`... in breach of food labelling regulation` as allergy alerts, and such a title does not name
the allergen. Call an item an allergy alert only when its title says so, and otherwise just
an alert. (No title in either file named an allergen on the day this was written; the
wordings above are from the archive.)

So when the user asks about allergens or allergy alerts: list the items whose title names an
allergen, **and** every item titled `in breach of food labelling regulation` (Chinese:
`違反食物標籤規例`) as a possible allergy alert, say that the feed does not name the allergen for
those, and give the links. Never answer "there are no allergy alerts" from the titles alone.

## Edge cases

- **Old newest item.** Neither file is a time window. Each is the newest 10 alerts, which in
  the archive of the open-data copy covered anything from five weeks to seven and a half
  months, and a file that has stopped being updated looks the same as a quiet period. Merging
  the two files is the only check the data allows
- **Empty `description`.** On the day an alert is issued the item can link to the Centre's
  press release (`http://www.cfs.gov.hk/english/press/{YYYYMMDD}_{N}.html`) and have an empty
  `description`. A later version replaces it with the alert page
  (`.../whatsnew/whatsnew_fa/{YYYY}_{N}.html`) and the product details. When the file stops
  being updated in between, the item stays that way: give the title, the date and the link.
  This is known from the archive of the open-data copy; the RSS feed has no archive
- **Doubled link prefix.** Seen in the archive, not on the day this was written: a link such
  as `http://www.cfs.gov.hkhttps://www.info.gov.hk/gia/general/{YYYYMM}/{DD}/{ID}.htm`. Drop
  everything before the last `http`
- Links are written with `http://`; the site redirects them to `https://`
- **Several products in one alert** are numbered (`Product name (1):`, `Product name (2):`)
  and separated by a `<p>&nbsp;</p>` line. Keep each product's batch and date with its name
- The details carry HTML entities (`&amp;`, `&nbsp;`, `&auml;`): unescape them
- **Names are not always translated.** The English file can give a product name in Chinese
  only (`去腸白蝦仁 (Not available in English)`), and the Chinese files give English brand
  names for imported products, or a Chinese brand that differs from the English one
  (`FRISO PRESTIGE` is `皇家美素佳兒`)
- **Chinese files write dates and often weights in Chinese numerals**
  (`此日期前最佳：二○二八年一月二十二日`, `重量：二百克`). To compare a best-before date with the one on
  a pack, use the English file (`Best-before date: January 22, 2028`)
- An alert that is revised keeps its date and gets a title prefix such as
  `(Updated on 4 July 2025)` (from the archive)
- The three language files hold the same alerts in the same order with the same `pubDate`;
  the links differ only in the language folder
- Another folder name in place of `english` answers HTTP 404 with an HTML page

## "Is this product recalled?"

0. The feed cannot confirm a recall. It shows that the Centre issued an alert about a product;
   whether the trade is recalling it is on the linked page. Say "an alert was issued", give
   the link, and tell the user the page says what was done
1. Search the title and the details of the merged list for the brand, then the product name.
   Search the file in the language of the name the user gave, and both English and Chinese
   when unsure, because names are not always translated
2. An alert covers the batches it names. Compare the batch or lot number and the best-before
   or use-by date with the user's pack, and say which batch the alert is about when theirs
   differs or they have not given one
3. When nothing matches, say that the product is not among the newest alerts, give the date
   range the merged list covers, and say that this does not clear the product: older alerts
   are not in the feed, and the feed only holds what the Centre has announced. Point to the
   Centre's full list: `https://www.cfs.gov.hk/english/whatsnew/whatsnew_fa/whatsnew_fa.html`
   (`tc_chi` in place of `english` for Chinese)

## Presentation Guidelines

- For each alert give the Hong Kong date, the product as the feed names it (name, brand,
  batch, best-before date), the reason as far as the title states it, and the link
- Say how old the newest alert is. When it is more than a few weeks old, do not say that
  nothing has happened since: say that this is the newest alert in the feed and give the
  link to the Centre's full list
- Do not say a product "is being recalled" unless the title says so: whether there is a
  recall is on the linked page. "The Centre for Food Safety issued an alert on ..." is accurate
- Answer in the user's language from the matching file: `tc_chi` for Chinese
- Do not add health advice of your own. The Centre's advice to consumers is on the linked
  page; anyone who feels unwell after eating a product should ask a doctor, not this skill
- Not covered: restaurant hygiene and food premises licences, food poisoning cases, and
  nutrition or diet questions

Source: Centre for Food Safety, Food and Environmental Hygiene Department.
Dataset: [Food Alerts / Allergy Alerts](https://data.gov.hk/en-data/dataset/cfs-foodalert-foodalert).
Specification: [data dictionary](https://www.cfs.gov.hk/datagovhk/data_dictionary/english/foodalert.pdf)
(it lists the tags; it does not define the date format, the time zone or the alert type).

The open-data copy is offered under the DATA.GOV.HK terms. The RSS feed is part of the
Centre's website, whose [copyright notice](https://www.cfs.gov.hk/english/notices/notices.html)
forbids reproducing or distributing its content without written authorisation from the
department. Summarise an alert and link to it; do not republish the feed.
