#!/usr/bin/env python3
"""Generate the ferry route reference table from Transport Department open data.

    python3 scripts/gen_ferry_routes.py          # rewrite the reference file
    python3 scripts/gen_ferry_routes.py --check  # exit 1 if the committed file is out of date

Two sources, both official:
  * the DATA.GOV.HK catalogue entry of "Schedules and Fare Tables of Licensed Ferry Services",
    read in English and in Traditional Chinese, for the per-route file names
  * JSON_FERRY.json, for route IDs, names and piers

The table is never edited by hand. Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET = "hk-td-wcms_8-ferry-services-tt-ft"
CATALOGUE = "https://data.gov.hk/{lang}-data/api/3/action/package_show?id=" + DATASET
GEOJSON = "https://static.data.gov.hk/td/routes-fares-geojson/JSON_FERRY.json"
OUT = ROOT / "hk-ferry" / "references" / "routes.md"

FILE_RE = re.compile(r"/en/ferry_(.+)_(timetable|faretable)_eng\.csv$")
# Catalogue titles look like "Ferry Service Details : Central - Mui Wo Service(Timetable)(English)".
EN_TITLE_RE = re.compile(r"^Ferry Service Details\s*:\s*(.*?)\s*\((?:Timetable|Fare Table)\)\(English\)$")
TC_TITLE_RE = re.compile(r"^(.*?)\s*\((?:航班時間表|收費表)\)\(英文\)$")


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "hk-open-data-skills"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        return resp.read()


def cell(text: str) -> str:
    """One table cell: single spaces, ASCII hyphen, no pipe."""
    return re.sub(r"\s+", " ", text.replace("–", "-").replace("|", "/")).strip()


def file_titles(lang: str, title_re: re.Pattern[str]) -> dict[str, str]:
    """slug -> service title, for the English CSV resources of the dataset."""
    result = json.loads(fetch(CATALOGUE.format(lang=lang)))["result"]
    titles: dict[str, str] = {}
    kinds: dict[str, set[str]] = {}
    for res in result["resources"]:
        m = FILE_RE.search(res.get("url", ""))
        if not m:
            continue
        slug, kind = m.groups()
        kinds.setdefault(slug, set()).add(kind)
        t = title_re.match(res.get("name", "").strip())
        if t:
            titles.setdefault(slug, cell(t.group(1)))
    incomplete = sorted(s for s, k in kinds.items() if k != {"timetable", "faretable"})
    if incomplete:
        raise SystemExit(f"catalogue lists only one of timetable/faretable for {incomplete}")
    untitled = sorted(set(kinds) - set(titles))
    if untitled:
        raise SystemExit(f"could not read the {lang} title of {untitled}; the catalogue format may have changed")
    return titles


def build_files() -> list[str]:
    en = file_titles("en", EN_TITLE_RE)
    tc = file_titles("tc", TC_TITLE_RE)
    if len(en) < 15 or set(en) != set(tc):
        raise SystemExit(f"unexpected catalogue content: {len(en)} English and {len(tc)} Chinese services")
    out = [
        "## Transport Department timetable and fare files",
        "",
        "Put the file key into",
        "`https://www.td.gov.hk/datagovhk_td/ferry-tt-ft/resources/en/ferry_{KEY}_timetable_eng.csv`",
        "or `..._faretable_eng.csv`. For Traditional Chinese use `/tc/` and `_chi.csv`.",
        "",
        "| File key | Service | 服務 |",
        "|----------|---------|------|",
    ]
    for slug in sorted(en, key=lambda s: en[s].lower()):
        out.append(f"| `{slug}` | {en[slug]} | {tc[slug]} |")
    out.append("")
    return out


def build_routes() -> list[str]:
    data = json.loads(fetch(GEOJSON).decode("utf-8-sig"))
    routes: dict[int, dict] = {}
    for feature in data["features"]:
        p = feature["properties"]
        route = routes.setdefault(p["routeId"], {"p": p, "stops": []})
        route["stops"].append((p["routeSeq"], p["stopSeq"], cell(p["stopNameE"]), cell(p["stopNameC"])))
    if len(routes) < 30:
        raise SystemExit(f"JSON_FERRY.json only has {len(routes)} routes; the format may have changed")
    out = [
        "## Routes and piers in JSON_FERRY.json",
        "",
        "Piers are listed in the order of `routeSeq` 1 (or of the only direction the file has).",
        "Filter the file by `routeId` for coordinates, journey time and the fare field.",
        "",
        "| routeId | district | Route | 路線 | Piers | 碼頭 |",
        "|---------|----------|-------|------|-------|------|",
    ]
    order = sorted(routes, key=lambda r: (routes[r]["p"]["district"], cell(routes[r]["p"]["routeNameE"]).lower(), r))
    for route_id in order:
        p, stops = routes[route_id]["p"], sorted(routes[route_id]["stops"])
        first_seq = stops[0][0]
        piers = [s for s in stops if s[0] == first_seq]
        out.append(
            f"| {route_id} | {p['district']} | {cell(p['routeNameE'])} | {cell(p['routeNameC'])} | "
            f"{' → '.join(s[2] for s in piers)} | {' → '.join(s[3] for s in piers)} |"
        )
    out.append("")
    return out


def build() -> str:
    out = [
        "# Ferry routes and file names",
        "",
        "<!-- Generated by scripts/gen_ferry_routes.py from Transport Department open data. Do not edit by hand. -->",
        "",
    ]
    return "\n".join(out + build_files() + build_routes())


def main() -> int:
    check = "--check" in sys.argv[1:]
    content = build()
    current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    rel = OUT.relative_to(ROOT)
    if current == content:
        print(f"up to date  {rel}")
        return 0
    if check:
        print(f"OUT OF DATE {rel} (run: python3 scripts/gen_ferry_routes.py)")
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(content, encoding="utf-8")
    print(f"wrote       {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
