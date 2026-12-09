#!/usr/bin/env python3
"""Generate the CSDI layer reference tables from the CSDI Portal's own metadata.

    python3 scripts/gen_csdi_layers.py          # rewrite the reference files
    python3 scripts/gen_csdi_layers.py --check  # exit 1 if the committed files are out of date

Writes hk-nearby/references/csdi-layers.md and hk-schools/references/csdi-school-layers.md.
Which layers are listed, which fields hold the name and address, and the notes are chosen by
hand below. Everything else (titles, owners, layer names, field names and their labels) is
read from the portal, so a renamed layer or field shows up as a diff. Takes about four minutes:
the calls are spaced out on purpose. Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEARBY_OUT = ROOT / "hk-nearby" / "references" / "csdi-layers.md"
SCHOOLS_OUT = ROOT / "hk-schools" / "references" / "csdi-school-layers.md"

REST = "https://portal.csdi.gov.hk/server/rest/services/common/{}/FeatureServer"
WFS = "https://portal.csdi.gov.hk/server/services/common/{}/MapServer/WFSServer?service=wfs&request=GetCapabilities"
ITEM = "https://portal.csdi.gov.hk/geoportal/rest/metadata/item/{}?f=json"

# (dataset id, layer id, name fields EN/TC, address fields EN/TC, note). A field given as None
# does not exist in that layer. The notes come from live responses, not from the metadata.
A = ("NameEN", "NameTC", "AddressEN", "AddressTC")
B = ("NAME_EN", "NAME_TC", "ADDRESS_EN", "ADDRESS_TC")
NEARBY = [
    ("Elderly and family services", [
        ("swd_rcd_1629267205235_34036", 0, *A, "A centre and its sub-base are separate rows; the sub-base has `(Sub-base)` / `(分處)` in the name."),
        ("swd_rcd_1629267205235_1216", 0, *A, ""),
        ("swd_rcd_1633511356628_23572", 0, *A, "Location only: no telephone and no type of home."),
        ("swd_rcd_1629267205216_83560", 0, *A, "`OpeningHoursEN` / `OpeningHoursTC` contain `<br>` tags."),
    ]),
    ("Health", [
        ("fhb_rcd_1637050485482_89683", 0, *A, "No district field: filter by `ClusterEN` (hospital cluster) or by distance. `OpeningHoursEN` contains `<br>` tags."),
        ("dh_rcd_1629267205213_98466", 0, *A, "Many kinds of clinic in one layer: filter by `CategoryEN` / `CategoryTC`. `DistrictEN` holds local area names such as `NGAU TAU KOK`, not the 18 districts."),
        ("hhb_rcd_1669035685038_69322", 0, *A, "`CentreTypeEN` is `CORE CENTRE` or `SATELLITE CENTRE`."),
        ("fhb_rcd_1636944642063_75501", 0, *A, "`DistrictEN` values end in ` DISTRICT` (`KOWLOON CITY DISTRICT`)."),
        ("dh_rcd_1670482195182_20237", 0, *A, "`AddressTC` holds the English address in nearly every row. `DistrictEN` holds local area names such as `SHAU KEI WAN`. Telephone and opening hours are null in some rows."),
    ]),
    ("Emergency services", [
        ("police_rcd_1639562064290_95464", 0, *B, "District is in `Area_EN` / `Area_TC` (`YUEN LONG DISTRICT`). `NSEARCH04` and `NSEARCH05` have no label."),
        ("hkfsd_rcd_1634798867463_89696", 0, "Name_ENG", "Name_TC", "Address_ENG", "Address_TC", "Some `Name_ENG` values end with a non-breaking space: strip before comparing."),
        ("hkfsd_rcd_1695974242578_37917", 0, "AED_Name", None, "AED_Addres", None, "English only. Geometry is `MultiPoint`: the position is `coordinates[0]`. Field names are cut off at 10 characters and the service gives no labels for them."),
    ]),
    ("Post", [
        ("hkpo_rcd_1638773445050_9581", 0, *A, "`OpeningHoursEN` and `ScopeOfServicesEN` contain `<br>` tags."),
        ("hkpo_rcd_1638773801007_13653", 0, *A, "`NameEN` is only a box number (`Street Posting Box No. 5`): show `AddressEN` and `LastCollectionTimeEN`."),
        ("hkpo_rcd_1639010988627_23643", 0, *A, "Opening hours are split into four fields (Monday to Friday, Saturday, Sunday, public holiday)."),
    ]),
    ("Community and study", [
        ("lcsd_rcd_1629267205214_44807", 0, *A, "Includes mobile library stops and self-service stations: filter `LibraryTypeEN = 'STATIC LIBRARY'` for library buildings."),
        ("had_rcd_1634531497753_36049", 0, *A, ""),
        ("edb_rcd_1633320468580_185", 0, *B, "Fields `SEARCH01`, `SEARCH02`, `NSEARCH01`, `NSEARCH02` have no label in the service."),
    ]),
    ("Other", [
        ("dpo_rcd_1629267205215_74392", 0, *B, "More rows than one response can hold: always filter. Fields `SEARCH01` to `SEARCH03` and `NSEARCH01` to `NSEARCH11` have no label in the service."),
        ("epd_rcd_1638154342238_45289", 0, *A, "`VenueTypeEN` is `INDOOR`, `OUTDOOR` or `INDOOR AND OUTDOOR`."),
    ]),
]

# One layer per school category, in the order of the Education Bureau's data specification.
SCHOOLS = [
    "edb_rcd_1629267205213_6391", "edb_rcd_1629267205213_53323", "edb_rcd_1629267205213_7733",
    "edb_rcd_1629267205213_94310", "edb_rcd_1629267205213_77942", "edb_rcd_1629267205213_87907",
    "edb_rcd_1629267205213_10118", "edb_rcd_1629267205213_1378", "edb_rcd_1629267205213_74992",
    "edb_rcd_1629267205213_92681", "edb_rcd_1629267205213_1928", "edb_rcd_1629267205213_63457",
    "edb_rcd_1629267205213_2165", "edb_rcd_1629267205213_46994", "edb_rcd_1629267205213_95112",
    "edb_rcd_1629267205213_23500",
]

GEOMETRY = {"esriGeometryPoint": "point", "esriGeometryMultipoint": "multipoint"}


def fetch(url: str) -> bytes:
    """GET with a pause before every call. The portal refuses connections when it is called too fast."""
    last: Exception | None = None
    for attempt in range(4):
        time.sleep(0.7 + 10 * attempt)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; data-check)"})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            raise SystemExit(f"{url}: HTTP {e.code}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
    raise SystemExit(f"{url}: {last}")


def fetch_json(url: str) -> dict:
    data = json.loads(fetch(url).decode("utf-8-sig"))
    if "error" in data:  # ArcGIS reports errors with HTTP 200
        raise SystemExit(f"{url}: {data['error']}")
    return data


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").replace("|", "/").strip()


def describe(dataset: str, layer_id: int) -> dict:
    """Everything the tables need about one layer, read from the portal."""
    item = fetch_json(ITEM.format(dataset))["_source"]
    orgs = item.get("contact_organizations_s") or []
    orgs = [orgs] if isinstance(orgs, str) else orgs
    layer = fetch_json(REST.format(dataset) + f"/{layer_id}?f=json")
    caps = fetch(WFS.format(dataset)).decode("utf-8", "replace")
    wfs_names = re.findall(r"<wfs:FeatureType>\s*<wfs:Name>(.*?)</wfs:Name>", caps)
    geometry = GEOMETRY.get(layer.get("geometryType"))
    if not geometry:
        raise SystemExit(f"{dataset}: unexpected geometry type {layer.get('geometryType')}")
    if f"csdi:{layer['name']}" not in wfs_names:
        raise SystemExit(f"{dataset}: WFS type names {wfs_names} do not include csdi:{layer['name']}")
    freq = re.search(r'MD_MaintenanceFrequencyCode[^>]*codeListValue="([^"]+)"', item.get("sys_xml_clob", ""))
    return {
        "dataset": dataset,
        "layer_id": layer_id,
        "title": clean(item["title"]),
        "title_tc": clean(item.get("title_tc_s", "")),
        "owner": clean(orgs[0]) if orgs else "",
        "owner_tc": clean(orgs[1]) if len(orgs) > 1 else "",
        "update": re.sub(r"(?<=[a-z])(?=[A-Z])", " ", freq.group(1)).lower() if freq else "not stated",
        "layer": layer["name"],
        "geometry": geometry,
        "max": layer.get("maxRecordCount"),
        "fields": [(f["name"], clean(f.get("alias", "")), f["type"].replace("esriFieldType", "")) for f in layer["fields"]],
    }


def code(name: str | None) -> str:
    return f"`{name}`" if name else "none"


def field_list(fields: list[tuple[str, str, str]]) -> str:
    parts = []
    for name, alias, kind in fields:
        label = alias if alias and alias != name else ""
        extra = ", ".join(x for x in (label, "date" if kind == "Date" else "") if x)
        parts.append(f"`{name}` ({extra})" if extra else f"`{name}`")
    return ", ".join(parts)


def build_nearby() -> str:
    out = [
        "# CSDI Facility Layers",
        "",
        "<!-- Generated by scripts/gen_csdi_layers.py from the CSDI Portal metadata. Do not edit by hand. -->",
        "",
        "Layers of the Common Spatial Data Infrastructure (CSDI) Portal that `hk-nearby` covers.",
        "Query one with:",
        "",
        "```",
        "https://portal.csdi.gov.hk/server/rest/services/common/{DATASET_ID}/FeatureServer/{LAYER_ID}/query",
        "```",
        "",
        "Field names differ from layer to layer, so copy them from this file. A label in brackets",
        "is the one the service itself gives for the field; a field without a label is not",
        "described by the service. Most text fields come in pairs ending in `EN` and `TC`.",
        "",
    ]
    details: list[str] = []
    for group, layers in NEARBY:
        out += [f"## {group}", "", "| Facility | 設施 | Owner | Dataset id | Layer | Name EN / TC | Address EN / TC |",
                "|----------|------|-------|------------|-------|--------------|-----------------|"]
        for dataset, layer_id, name_en, name_tc, addr_en, addr_tc, note in layers:
            d = describe(dataset, layer_id)
            names = {f[0] for f in d["fields"]}
            missing = [f for f in (name_en, name_tc, addr_en, addr_tc) if f and f not in names]
            if missing:
                raise SystemExit(f"{dataset}: layer {d['layer']} has no field {missing}")
            if d["max"] != 3000:
                raise SystemExit(f"{dataset}: maxRecordCount is {d['max']}, the skill says 3000")
            out.append(f"| {d['title']} | {d['title_tc']} | {d['owner']} | `{dataset}` | `{layer_id}` `{d['layer']}` "
                       f"| {code(name_en)} / {code(name_tc)} | {code(addr_en)} / {code(addr_tc)} |")
            details += [
                f"### {d['title']} {d['title_tc']}".rstrip(),
                "",
                f"- Dataset id `{dataset}`, layer id `{layer_id}`, layer name `{d['layer']}` (WFS type name `csdi:{d['layer']}`), {d['geometry']} geometry",
                f"- Owner: {d['owner']} {d['owner_tc']}".rstrip() + f". Update frequency in the metadata: {d['update']}",
                f"- Fields: {field_list(d['fields'])}",
            ]
            if note:
                details.append(f"- Note: {note}")
            details.append("")
        out.append("")
    out += ["## Fields of each layer", ""] + details
    return "\n".join(out).rstrip("\n") + "\n"


def build_schools() -> str:
    out = [
        "# CSDI School Layers",
        "",
        "<!-- Generated by scripts/gen_csdi_layers.py from the CSDI Portal metadata. Do not edit by hand. -->",
        "",
        "The Education Bureau's school list as 16 layers of the CSDI Portal, one per school category.",
        "Each layer holds the rows that have that `ENGLISH CATEGORY` in the Education Bureau file.",
        "Query one with:",
        "",
        "```",
        "https://portal.csdi.gov.hk/server/rest/services/common/{DATASET_ID}/FeatureServer/0/query",
        "```",
        "",
        "| Category | 類別 | Dataset id | Layer |",
        "|----------|------|------------|-------|",
    ]
    fields = None
    for dataset in SCHOOLS:
        d = describe(dataset, 0)
        if fields is None:
            fields = d["fields"]
        elif d["fields"] != fields:
            raise SystemExit(f"{dataset}: fields differ from the first school layer; list them per layer")
        out.append(f"| {d['title']} | {d['title_tc']} | `{dataset}` | `0` `{d['layer']}` |")
    out += [
        "",
        "## Fields",
        "",
        "All 16 layers have the same fields. The label in brackets is the one the service gives:",
        "",
        field_list(fields or []),
        "",
    ]
    return "\n".join(out)


def main() -> int:
    check = "--check" in sys.argv[1:]
    targets = [(NEARBY_OUT, build_nearby()), (SCHOOLS_OUT, build_schools())]
    stale = False
    for path, content in targets:
        current = path.read_text(encoding="utf-8") if path.exists() else ""
        rel = path.relative_to(ROOT)
        if current == content:
            print(f"up to date  {rel}")
        elif check:
            print(f"OUT OF DATE {rel} (run: python3 scripts/gen_csdi_layers.py)")
            stale = True
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"wrote       {rel}")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
