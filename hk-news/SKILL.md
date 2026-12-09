---
name: hk-news
description: Get latest Hong Kong news headlines from RTHK (Radio Television Hong Kong) and the HKSAR Government's official press releases. Use when the user asks about Hong Kong news, current events, what's happening in HK, latest headlines, wants a news briefing, or asks what the government has announced or said in a press release (政府新聞公報). Covers local, international, finance, and sports news in English and Chinese.
license: MIT
---

# HK News Skill

Get the latest Hong Kong news from RTHK, and the Government's own press releases, via RSS feeds. No API key needed.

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

## Government Press Releases 政府新聞公報

The Information Services Department publishes every HKSAR Government press release as RSS.
Use it when the user wants what the Government itself announced, not a news report about it.

| Language | Feed |
|----------|------|
| English | `https://www.info.gov.hk/gia/rss/general_en.xml` |
| 繁體中文 | `https://www.info.gov.hk/gia/rss/general_zh.xml` |

Each feed holds the latest 100 releases, newest first. That covers about two days on
weekdays and up to four or five across a weekend. An older announcement is not in the feed.

**Each feed is 400 to 550 KB** because every item carries the full text of the release. Print
titles and links only; do not read the whole feed into context:

```bash
curl -s "https://www.info.gov.hk/gia/rss/general_en.xml" | python3 -c "
import re, sys
body = sys.stdin.buffer.read().decode('utf-8')
def text(item, tag):
    m = re.search(rf'<{tag}>(.*?)</{tag}>', item, flags=re.S)
    return re.sub(r'^<!\[CDATA\[|\]\]>$', '', m.group(1).strip()) if m else ''
for item in re.findall(r'<item>(.*?)</item>', body, flags=re.S)[:20]:
    print(text(item, 'pubDate'), '|', text(item, 'title'))
    print('   ', text(item, 'link'))
"
```

To find a topic, filter the titles with a keyword before printing instead of taking the first 20.

**Item fields**:
- `title` — headline of the release, in a CDATA section
- `link` — the release on `www.info.gov.hk` (`guid` holds the same URL)
- `pubDate` — issue time, RFC 822 with `+0800` offset
- `description` — the **full text** as HTML in a CDATA section (`<br />`, `&nbsp;`, images,
  tables). Read it only for the one release the user asked about, and strip the tags

**Edge cases**:
- Use the item `pubDate` for time. The channel's `pubDate` is labelled GMT but carries Hong Kong
  time, and the channel's `lastBuildDate` is a fixed date years in the past: ignore both
- Speeches, transcripts and routine notices are in the same feed as major announcements, so
  the newest items are often not the most important ones
- The English and Chinese feeds are separate releases with different links

Press releases are official statements. Say "the Government announced" and link to the release.

## Presentation Tips

- Show 5–10 headlines by default
- Group by category if the user asks for "all news"
- Always include the article link and credit the source: RTHK for news, the HKSAR Government for press releases
- Use 📰 emoji for headlines
- Match language to the user's preference (English feeds for English, Chinese for Chinese)

## Copyright

News content is © Radio Television Hong Kong and is not covered by the DATA.GOV.HK open data
terms. Show headlines and short summaries with a link back to the article. Do not
reproduce full articles.

RTHK's [intellectual property notice](https://www.rthk.hk/copyright/index_e.html) allows
non-commercial personal use, or non-commercial internal use within an organisation, and says
that hyperlinking to the RTHK website needs the Government's prior written permission
(paragraphs 3 and 7). Answering one person's question is within that. Anyone building a
public or commercial product on these feeds should ask RTHK first.

Government press releases are © HKSAR Government and are listed on DATA.GOV.HK as the
[Press Releases](https://data.gov.hk/en-data/dataset/hk-isd-gnmis-gnmis) dataset. Summarise
and link to the release.
