# Traffic Snapshot Images: Camera List and Picture Details

Reference for the traffic camera section of [SKILL.md](../SKILL.md#traffic-cameras-交通快拍). Field
meanings are from the Transport Department's
[Summary of traffic snapshot images](https://static.data.gov.hk/td/traffic-snapshot-images/en/Summary_of_traffic_snapshot_images.pdf).
Everything else was observed on the evening of Saturday 12 Dec 2026 (21:50 to 22:15), when all the
pictures in the list, about a thousand, were fetched twice. No daytime or peak-hour picture was
fetched, apart from one camera that was serving a frozen daytime frame.

There is no table of cameras in this skill: the department changes the list (it was last
replaced on 11 Dec 2026), so read it live.

## The camera list

`https://static.data.gov.hk/td/traffic-snapshot-images/code/Traffic_Camera_Locations_{LANG}.{EXT}`
with `{LANG}` `En`, `Tc` or `Sc` and `{EXT}` `xml` or `csv`. The three languages hold the same
cameras in the same order.

| | `.xml` | `.csv` |
|-|--------|--------|
| Encoding | UTF-8, no byte order mark | UTF-16 little endian, starting with two byte order marks |
| Layout | `<image-list>` of `<image>` elements, one tag per field, never nested | Tab-separated, header row in lower case |
| Size | about 400 KB | about 380 KB (`En`), 270 KB (`Tc`, `Sc`) |
| `easting`, `northing` | `833549` | `833549.0` |
| `&` | Written `&amp;` (`Central &amp; Western`) | Plain |

Use the XML: `curl` and plain text matching read it as it is. The CSV needs
`decode('utf-16')` and then the removal of a leftover `﻿` at the start.

| Field | Meaning |
|-------|---------|
| `key` | Camera ID, e.g. `H429F`, `AID05129`, `TDS10001`. Upper case. The specification does not explain the letters |
| `region` | `Hong Kong Island` 香港島, `Kowloon` 九龍 or `New Territories` 新界 |
| `district` | One of the 18 districts: `Sha Tin`, `Central & Western`; in Chinese with 區 (`沙田區`, `中西區`) |
| `description` | Road and nearby landmark, then the key in square brackets: `Tolo Highway near Ma Liu Shui Weigh Station - Northbound [AID09123]`, `吐露港公路近馬料水秤車站 - 北行 [AID09123]`. About four in five descriptions end with a direction (`- Northbound`, `- 北行`); the rest give none |
| `easting`, `northing` | Hong Kong 1980 Grid, metres (the same numbers as the CSDI layer's geometry, which is in that grid) |
| `latitude`, `longitude` | WGS84, 4 to 10 decimals |
| `url` | Link to the picture. Wrong for two cameras, see below |

- The English descriptions have typing mistakes in the direction (`Nouthbound`, `Souhtbound`,
  `Sorthbound`), and a few have doubled or trailing spaces. Search for the road name, not the
  direction word, or use the Chinese list
- `url` of `AID09104` points to `AID09206.JPG` and the other way round. The pictures themselves
  are right: the one at `AID09104.JPG` is captioned AID09104. Build the link from `key`
- The CSDI Portal has the list as a layer, `td_rcd_1638952287148_39267`, with sub-layers `0`
  (English), `1` (Traditional Chinese) and `2` (Simplified Chinese) and fields `key_`, `region`,
  `district`, `description`, `url`. It was two cameras short of the list, and has the same two
  swapped `url` values

## The picture

`https://tdcctv.data.one.gov.hk/{KEY}.JPG`

- HTTP 200, `Content-Type: image/jpeg`, 320 x 240 pixels, 5 to 70 KB (median about 9 KB at night)
- An unknown key, a lower-case key (`h429f.JPG`) or a lower-case extension (`.jpg`) answers
  HTTP 404 with a short HTML page
- The catalogue says the pictures are updated every 2 minutes. In an 8-minute watch of three
  cameras the file was replaced about once a minute
- A caption is printed into the bottom of the picture: the key, a short English location, and at
  the bottom right the capture time `HH:MM:SS` over the date `DD-MM-YY` (`12-12-26` is 12 Dec
  2026), Hong Kong time. Some pictures have grey blocks masking part of the view
- `Last-Modified` (GMT) is when the file was written, usually 1 to 2 minutes after the capture
  time in the caption. **It does not prove the picture is new.** Four cameras served the same frame in
  both rounds 15 minutes apart, each time with a `Last-Modified` under two minutes old; one of
  them, `TDS90061`, showed a daylight scene captioned `14:48:00 11-12-26`, 31 hours earlier
- About a third of the pictures (nearly all cameras with a `TDS` key, few others) carry the
  capture time as text in the file's Exif header, `2026:12:12 21:50:00`, Hong Kong time. One
  camera's Exif time was two minutes ahead of the clock

## The "No Service" picture

A camera that is out of service still answers HTTP 200 with `Content-Type: image/jpeg`. The
picture is a yellow card reading 暫時未能提供服務 / No Service. About 3% of the cameras showed it in
each round, and the set changed between the rounds: six came back and two dropped out.
Two files were seen, each byte-for-byte the same on every camera that showed it:

| File | Size | `ETag` | How to tell |
|------|------|--------|-------------|
| A GIF with a `.JPG` name | 5,892 bytes | `"061FB137FCC01C98AF289F2271EFFC6C"` | The body starts with `GIF8`. A real picture starts with the bytes `FF D8` |
| A JPEG | 8,054 bytes | `"18DC1B9ED8F9C62875C8CAB7AD62A340"` | Only by the `ETag`, or by looking at it. A real picture can also be 8,054 bytes |

The `ETag` is the MD5 of the body in upper case, so two cameras with the same `ETag` are
serving the same file. These two values are what was seen on 12 Dec 2026; the department can
change the card.
