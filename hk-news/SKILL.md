---
name: hk-news
description: Get latest Hong Kong news headlines from RTHK (Radio Television Hong Kong). Use when the user asks about Hong Kong news, current events, what's happening in HK, latest headlines, or wants a news briefing. Covers local, international, finance, and sports news in English and Chinese.
license: MIT
---

# HK News Skill

Get the latest Hong Kong news from RTHK via RSS feeds. No API key needed.

## RSS Feeds

| Category | English | Chinese |
|----------|---------|---------|
| Local 本地 | `https://rthk9.rthk.hk/rthk/news/rss/e_expressnews_elocal.xml` | `https://rthk9.rthk.hk/rthk/news/rss/c_expressnews_clocal.xml` |
| International 國際 | `https://rthk9.rthk.hk/rthk/news/rss/e_expressnews_einternational.xml` | `https://rthk9.rthk.hk/rthk/news/rss/c_expressnews_cinternational.xml` |
| Finance 財經 | `https://rthk9.rthk.hk/rthk/news/rss/e_expressnews_efinance.xml` | `https://rthk9.rthk.hk/rthk/news/rss/c_expressnews_cfinance.xml` |
| Sport 體育 | `https://rthk9.rthk.hk/rthk/news/rss/e_expressnews_esport.xml` | `https://rthk9.rthk.hk/rthk/news/rss/c_expressnews_csport.xml` |

Each feed returns the latest 20 items as RSS 2.0 XML.

## Parsing RSS (Python)

```bash
curl -sL "https://rthk9.rthk.hk/rthk/news/rss/e_expressnews_elocal.xml" | python3 -c "
import sys, xml.etree.ElementTree as ET
root = ET.fromstring(sys.stdin.buffer.read())
for item in root.findall('.//item')[:10]:
    title = (item.findtext('title') or '').strip()
    link = (item.findtext('link') or '').strip()
    desc = ' '.join((item.findtext('description') or '').split())
    print(f'📰 {title}')
    print(f'   {desc[:100]}')
    print(f'   {link}')
    print(f'   {item.findtext(\"pubDate\")}')
    print()
"
```

## Response Fields (per item)

- `title` — Headline
- `link` — Full article URL (`guid` holds the same URL)
- `description` — Summary text of the article
- `pubDate` — Publication time, RFC 822 with `+0800` offset

## Presentation Tips

- Show 5–10 headlines by default
- Group by category if the user asks for "all news"
- Always include the article link and credit RTHK as the source
- Use 📰 emoji for headlines
- Match language to the user's preference (English feeds for English, Chinese for Chinese)

## Copyright

News content is © Radio Television Hong Kong and is not covered by the DATA.GOV.HK open data
terms. Show headlines and short summaries with a link back to the article. Do not
reproduce full articles.
