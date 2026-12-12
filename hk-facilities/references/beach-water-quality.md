# Beach Water Quality Grading: feed details and beach list

Environmental Protection Department (環境保護署) RSS feed documented in `SKILL.md`:

```
https://cd.epic.epd.gov.hk/beachpsi/{LANG}/beach2.rss        {LANG} = en, tc or sc
```

Checked against the live feed on 12 December 2026 and against every copy of the English feed that
the DATA.GOV.HK historical archive kept for 1 January to 11 December 2026 (166 copies), with
Chinese copies of 6 March, 15 and 23 July, and 4 and 16 September 2026 (繁體 and 简体, the 15 July
copy 繁體 only).

## Channel

| Element | Value |
|---------|-------|
| `title` | `EPD beach water quality information` / `環境保護署泳灘資訊` |
| `link` | The grading page, `https://cd.epic.epd.gov.hk/EPICDI/beach/grading/en/` |
| `language` | `en-us`, `zh-tw` or `zh-cn` |
| `copyright` | `Copyright EPD All rights reserved` |
| `pubDate`, `lastBuildDate` | `Fri, 11 Dec 2026 14:41:07`. Hong Kong time, no zone. The two were equal in every copy |

## Item

| Element | Value |
|---------|-------|
| `title` | `{beach} water quality was rated as {rating}({grade})`. 繁體 `{泳灘}的水質被評為{評級}({等級})`, 简体 `{泳滩}的水质被评为{评级}({等级})` |
| `link` | `https://cd.epic.epd.gov.hk/EPICDI/beach/gradingreport/{CODE}/?lang=en` (`lang=zh` in the `tc` feed, `lang=zh_cn` in the `sc` feed). An HTML page |
| `description` | An HTML table with its markup escaped (`&lt;table border='1'&gt;…`), holding four values: northing and easting in metres (HK 1980 Grid, one decimal) and latitude and longitude (WGS84) |
| `pubDate` | The same value as the channel `pubDate`, on every item |
| `guid` | The link followed by `#When:02:41:PM`, the time of `pubDate` on a 12-hour clock |

The items come in alphabetical order of the English beach name, in all three languages, so the
three feeds line up item by item when fetched at the same moment. `{CODE}` is the safer key.

Latitude and longitude are text in degrees, minutes and seconds, not always punctuated the same
way: most rows read `22° 22' 3"` and `114° 4' 28"`, Deep Water Bay Beach reads `22°14''40"` and
`114°11''16"`. Take the three numbers and compute `deg + min / 60 + sec / 3600`.

## Ratings

| English | 繁體中文 | 简体中文 | Seen |
|---------|----------|----------|------|
| `Good(Grade 1)` | `良好(一級)` | `良好(一级)` | live |
| `Fair(Grade 2)` | `一般(二級)` | `一般(二级)` | live |
| `Poor(Grade 3)` | `欠佳(三級)` | `欠佳(三级)` | archive (23 July 2026) |
| `Very Poor(Grade 4)` | `極差(四級)` | `极差(四级)` | archive (4 September 2026) |
| `Good(Not graded in winter months)` | `良好(冬季不給予等級)` | `良好(冬季不给予等级)` | archive, once (Middle Bay Beach, 6 March 2026) |

The data dictionary lists the first four, written with a space (`Good (Grade 1)`); the feed has
none. It does not mention the last one. Counted over every item of the archived copies of 2026,
about half of the ratings were Grade 1, a little under half Grade 2, about 6% Grade 3 and under
1% Grade 4.

How the grade is worked out, from the dataset's page on DATA.GOV.HK: "beaches are classified into
four grades according to the level of E. coli in the water. Grades are calculated on the basis of
the geometric mean of the E. coli counts on the five most recent sampling occasions. Grade 4 is
assigned to beaches whose last E. coli reading exceeded a threshold figure, irrespective of the
geometric mean. Swimmers are advised to avoid these beaches until the water quality improves."
The feed carries no E. coli figure and no sampling date.

## Beaches

"In the feed" is what the archive showed for 2026: the full list from 1 April to 31 October, a
shorter one in March and November, and six beaches from December to February. The data dictionary
does not state these dates, so treat them as what happened in one year.

| Code | Beach | 泳灘 | In the feed (2026) |
|------|-------|------|--------------------|
| `ANG` | Anglers' Beach | 釣魚灣泳灘 | April to October |
| `APP` | Approach Beach | 近水灣泳灘 | April to October |
| `BW` | Big Wave Bay Beach | 大浪灣泳灘 | March to November |
| `B` | Butterfly Beach | 蝴蝶灣泳灘 | April to October |
| `NC` | Cafeteria New Beach | 新咖啡灣泳灘 | April to October |
| `OC` | Cafeteria Old Beach | 舊咖啡灣泳灘 | April to October |
| `CAS` | Casam Beach | 更生灣泳灘 | all year |
| `CP` | Castle Peak Beach | 青山灣泳灘 | April to October |
| `TW` | Cheung Chau Tung Wan Beach | 長洲東灣泳灘 | April to October |
| `CHK` | Chung Hom Kok Beach | 舂坎角泳灘 | April to October |
| `CW1` | Clear Water Bay First Beach | 清水灣第一灣泳灘 | April to October |
| `CW2` | Clear Water Bay Second Beach | 清水灣第二灣泳灘 | all year |
| `DW` | Deep Water Bay Beach | 深水灣泳灘 | all year |
| `DB` | Discovery Bay Tai Pak Beach | 愉景灣大白灣泳灘 | April to October |
| `GB` | Golden Beach | 黃金泳灘 | all year |
| `HM` | Hap Mun Bay Beach | 廈門灣泳灘 | April to October |
| `HOM` | Hoi Mei Wan Beach | 海美灣泳灘 | April to October |
| `HSY` | Hung Shing Yeh Beach | 洪聖爺灣泳灘 | April to October |
| `K` | Kadoorie Beach | 加多利灣泳灘 | April to October |
| `KT` | Kiu Tsui Beach | 橋咀泳灘 | April to October |
| `KY` | Kwun Yam Beach | 觀音灣泳灘 | April to October |
| `LIDO` | Lido Beach | 麗都灣泳灘 | all year |
| `LSS` | Lo So Shing Beach | 蘆鬚城泳灘 | April to October |
| `CSL` | Lower Cheung Sha Beach | 下長沙泳灘 | April to October |
| `TWM` | Ma Wan Tung Wan Beach | 馬灣東灣泳灘 | April to October |
| `MB` | Middle Bay Beach | 中灣泳灘 | March to November |
| `PO` | Pui O Beach | 貝澳泳灘 | April to October |
| `RB` | Repulse Bay Beach | 淺水灣泳灘 | March to November |
| `SO` | Shek O Beach | 石澳泳灘 | April to October |
| `SIL` | Silver Mine Bay Beach | 銀礦灣泳灘 | March to November |
| `SS` | Silverstrand Beach | 銀線灣泳灘 | all year |
| `SB` | South Bay Beach | 南灣泳灘 | April to October |
| `SST` | St. Stephen's Beach | 聖士提反灣泳灘 | April to October |
| `SM` | Stanley Main Beach | 赤柱正灘泳灘 | March to November |
| `LMN` | Tai Po Lung Mei Beach | 大埔龍尾泳灘 | April to October |
| `TK` | Ting Kau Beach | 汀九灣泳灘 | April to October |
| `TF` | Tong Fuk Beach | 塘福泳灘 | April to October |
| `TRIO` | Trio Beach | 三星灣泳灘 | April to October |
| `TC` | Turtle Cove Beach | 龜背灣泳灘 | April to October |
| `CSU` | Upper Cheung Sha Beach | 上長沙泳灘 | April to October |

- Middle Bay Beach left the feed from 7 to 31 March 2026, after the "Not graded in winter months"
  title, and came back on 1 April
- Three English names end with a space in the feed (`Anglers' Beach `, `Trio Beach `,
  `Cheung Chau Tung Wan Beach `). The Chinese names do not
- **Matching the LCSD beaches file** (`facility-beaches.json`): tested on the 40 beaches above.
  After `.strip()`, the English name equals `NAME_EN` and the Chinese name equals `NAME_TC` for 39
  of them. Discovery Bay Tai Pak Beach is not in the LCSD file. The LCSD file has three beaches
  that never appeared in the feed in 2026: Gemini Beaches 雙仙灣泳灘, Hair Pin Beach 夏萍灣泳灘 and
  Rocky Bay Beach 石澳後灘泳灘

## When the feed fails

- A wrong language in the path (`/beachpsi/xx/beach2.rss`) returns HTTP 200 and the text
  `Invalid Access / Page Not Found !`
- One archived copy (21 June 2026) was an HTML page reading `Error Access. HTTP Status: 500`
  instead of the feed

In both cases the body has no `<rss`. Test for it before parsing.

Specification:
[data dictionary](https://cd.epic.epd.gov.hk/beachpsi/beach_water_quality_grading_rss_data_dictionary_en.pdf).
Dataset page: <https://data.gov.hk/en-data/dataset/hk-epd-beachteam-beach-water-quality-grading>.
