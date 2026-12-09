#!/usr/bin/env python3
"""Check that the live APIs still behave the way the skills document them.

    python3 scripts/check_endpoints.py                 # contract checks + every URL in the docs
    python3 scripts/check_endpoints.py --only hk-weather
    python3 scripts/check_endpoints.py --no-docs       # contract checks only
    python3 scripts/check_endpoints.py --strict        # unreachable hosts also fail
    python3 scripts/check_endpoints.py --report out.md # write a markdown summary

Outcomes:
  PASS  the response has the shape the skill documents
  FAIL  the API answered but not as documented, or the host/path no longer exists
  SKIP  the host could not be reached from here (timeout, 403, 5xx); not a doc bug

Exit code is 1 when anything FAILs (or SKIPs with --strict). Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (compatible; hk-open-data-skills-check)"
TIMEOUT = 45


class Unreachable(Exception):
    """Network-level problem: says nothing about whether the docs are right."""


class Broken(Exception):
    """The endpoint is gone or does not match the documented contract."""


def fetch(url: str, retries: int = 2, headers: dict[str, str] | None = None) -> bytes:
    last: Exception | None = None
    for attempt in range(retries + 1):
        if attempt:
            time.sleep(3 * attempt)  # back off: several of these APIs rate-limit bursts
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404, 410):
                raise Broken(f"HTTP {e.code}") from e
            last = Unreachable(f"HTTP {e.code}")
        except urllib.error.URLError as e:
            if isinstance(e.reason, socket.gaierror):
                last = Broken(f"host does not resolve ({e.reason})")
            else:
                last = Unreachable(str(e.reason))
        except (TimeoutError, socket.timeout, ConnectionError, OSError) as e:
            last = Unreachable(repr(e))
    assert last is not None
    if isinstance(last, Unreachable) and host_is_gone(url):
        raise Broken("host does not resolve in DNS")
    raise last


def host_is_gone(url: str) -> bool:
    """True when the host has no DNS record. Needed because an HTTP proxy hides DNS errors."""
    try:
        socket.getaddrinfo("www.gov.hk", 443)  # control: is DNS usable from here at all?
    except OSError:
        return False
    try:
        socket.getaddrinfo(urllib.parse.urlsplit(url).hostname, 443)
        return False
    except socket.gaierror:
        return True


def fetch_json(url: str, headers: dict[str, str] | None = None):
    body = fetch(url, headers=headers)
    try:
        return json.loads(body.decode("utf-8-sig"))
    except ValueError as e:
        raise Broken(f"not JSON: {body[:80]!r}") from e


def fetch_text(url: str) -> str:
    """Body as text, without a byte order mark. For the XML, RSS and CSV sources."""
    return fetch(url).decode("utf-8-sig", "replace")


def fetch_csv(url: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(fetch_text(url))))


def rejected(url: str) -> bool:
    """True when the API answers HTTP 400 to a request the docs say is invalid."""
    try:
        fetch(url, retries=0)
    except Broken as e:
        return str(e) == "HTTP 400"
    return False


def xml_items(body: str, tag: str) -> list[str]:
    """Inner text of each <tag> element. Plain text matching on purpose: no XML parser is run on remote content."""
    return re.findall(rf"<{tag}>(.*?)</{tag}>", body, flags=re.S)


def xml_value(chunk: str, tag: str) -> str | None:
    """Text of the first <tag> in chunk, '' for an empty <tag/>, None when the tag is absent."""
    m = re.search(rf"<{re.escape(tag)}>(.*?)</{re.escape(tag)}>", chunk, flags=re.S)
    if m:
        value = m.group(1).strip()
        cdata = re.fullmatch(r"<!\[CDATA\[(.*)\]\]>", value, flags=re.S)
        return cdata.group(1) if cdata else value
    return "" if re.search(rf"<{re.escape(tag)}\s*/>", chunk) else None


def need(cond, msg: str) -> None:
    if not cond:
        raise Broken(msg)


def has_keys(obj, keys, where: str) -> None:
    need(isinstance(obj, dict), f"{where}: expected an object, got {type(obj).__name__}")
    missing = [k for k in keys if k not in obj]
    need(not missing, f"{where}: missing {missing}; has {sorted(obj)[:25]}")


def first(lst, where: str):
    need(isinstance(lst, list) and lst, f"{where}: expected a non-empty list")
    return lst[0]


CHECKS: list[tuple[str, str, object]] = []


def check(skill: str, name: str):
    def deco(fn):
        CHECKS.append((skill, name, fn))
        return fn
    return deco


# --------------------------------------------------------------------------- weather
HKO = "https://data.weather.gov.hk/weatherAPI/opendata/"
YEAR = dt.date.today().year
# Hong Kong has no daylight saving time, so a fixed offset is enough.
HK_TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()


@check("hk-weather", "rhrread current conditions")
def _():
    d = fetch_json(HKO + "weather.php?dataType=rhrread&lang=en")
    has_keys(d, ["temperature", "humidity", "rainfall", "icon", "updateTime", "warningMessage", "uvindex"], "rhrread")
    has_keys(first(d["temperature"]["data"], "temperature.data"), ["place", "value", "unit"], "temperature.data[0]")
    has_keys(first(d["humidity"]["data"], "humidity.data"), ["place", "value", "unit"], "humidity.data[0]")
    has_keys(first(d["rainfall"]["data"], "rainfall.data"), ["place", "max", "unit", "main"], "rainfall.data[0]")
    need(d["uvindex"] == "" or isinstance(d["uvindex"], dict), "uvindex is neither '' nor an object")
    need(isinstance(d["icon"], list), "icon is not a list")


@check("hk-weather", "fnd 9-day forecast")
def _():
    d = fetch_json(HKO + "weather.php?dataType=fnd&lang=en")
    has_keys(d, ["generalSituation", "weatherForecast", "updateTime"], "fnd")
    need(len(d["weatherForecast"]) == 9, f"expected 9 forecast days, got {len(d['weatherForecast'])}")
    f = d["weatherForecast"][0]
    has_keys(f, ["forecastDate", "week", "forecastWeather", "forecastMaxtemp", "forecastMintemp",
                 "forecastMaxrh", "forecastMinrh", "forecastWind", "ForecastIcon", "PSR"], "weatherForecast[0]")
    need(re.fullmatch(r"\d{8}", f["forecastDate"]), "forecastDate is not YYYYMMDD")
    has_keys(f["forecastMaxtemp"], ["value", "unit"], "forecastMaxtemp")


@check("hk-weather", "flw local forecast")
def _():
    d = fetch_json(HKO + "weather.php?dataType=flw&lang=tc")
    has_keys(d, ["generalSituation", "forecastPeriod", "forecastDesc", "outlook", "updateTime"], "flw")


@check("hk-weather", "warnsum / warningInfo / swt")
def _():
    w = fetch_json(HKO + "weather.php?dataType=warnsum&lang=en")
    need(isinstance(w, dict), "warnsum is not an object")
    for key, item in w.items():
        has_keys(item, ["name", "code", "actionCode"], f"warnsum.{key}")
    info = fetch_json(HKO + "weather.php?dataType=warningInfo&lang=en")
    need(isinstance(info, dict), "warningInfo is not an object")
    for item in info.get("details", []):
        has_keys(item, ["contents", "warningStatementCode"], "warningInfo.details[]")
    swt = fetch_json(HKO + "weather.php?dataType=swt&lang=en")
    need(isinstance(swt.get("swt"), list), "swt.swt is not a list")


@check("hk-weather", "sunrise / moonrise tables")
def _():
    for kind in ("SRS", "MRS"):
        d = fetch_json(HKO + f"opendata.php?dataType={kind}&lang=en&rformat=json&year={YEAR}")
        need(d.get("fields") == ["YYYY-MM-DD", "RISE", "TRAN.", "SET"], f"{kind} fields changed: {d.get('fields')}")
        need(len(d["data"]) in (365, 366), f"{kind}: {len(d['data'])} rows")
    day = fetch_json(HKO + f"opendata.php?dataType=SRS&lang=en&rformat=json&year={YEAR}&month=2&day=17")
    need(len(day["data"]) == 1, "SRS month/day filter did not return one row")


@check("hk-weather", "lunar date")
def _():
    d = fetch_json(HKO + "lunardate.php?date=20260217")
    need(d.get("LunarDate") == "正月初一", f"unexpected lunar date for 2026-02-17: {d}")
    has_keys(d, ["LunarYear", "LunarDate"], "lunardate")


@check("hk-weather", "climate history (one year)")
def _():
    for kind in ("CLMTEMP", "CLMMAXT", "CLMMINT"):
        d = fetch_json(HKO + f"opendata.php?dataType={kind}&lang=en&rformat=json&station=HKO&year={YEAR - 1}")
        has_keys(d, ["fields", "data"], kind)
        need(len(d["data"]) in (365, 366), f"{kind}: {len(d['data'])} rows for {YEAR - 1}")
        need(len(d["data"][0]) == 5, f"{kind}: row is not [year, month, day, value, completeness]")


@check("hk-weather", "earthquake message")
def _():
    has_keys(fetch_json(HKO + "earthquake.php?dataType=qem&lang=en"), ["lat", "lon", "mag", "region", "ptime"], "qem")


# --------------------------------------------------------------------------- transport
KMB = "https://data.etabus.gov.hk/v1/transport/kmb/"
CTB = "https://rt.data.gov.hk/v2/transport/citybus/"
GMB = "https://data.etagmb.gov.hk/"
NLB = "https://rt.data.gov.hk/v2/transport/nlb/"
MTR = "https://rt.data.gov.hk/v1/transport/mtr/"
ETA_KEYS = ["route", "dir", "seq", "dest_en", "dest_tc", "eta_seq", "eta", "rmk_en", "rmk_tc", "data_timestamp"]


@check("hk-transport", "KMB routes, stops and ETA")
def _():
    routes = fetch_json(KMB + "route/")["data"]
    has_keys(first(routes, "route list"), ["route", "bound", "service_type", "orig_en", "orig_tc", "dest_en", "dest_tc"], "route")
    need(first(routes, "routes")["bound"] in ("O", "I"), "bound is not O/I")
    stops = fetch_json(KMB + "route-stop/1A/outbound/1")["data"]
    has_keys(first(stops, "route-stop"), ["route", "bound", "service_type", "seq", "stop"], "route-stop[0]")
    sid = stops[0]["stop"]
    has_keys(fetch_json(KMB + f"stop/{sid}")["data"], ["stop", "name_en", "name_tc", "lat", "long"], "stop")
    for path in (f"stop-eta/{sid}", f"eta/{sid}/1A/1"):
        eta = fetch_json(KMB + path)["data"]
        need(isinstance(eta, list), f"{path}: data is not a list")
        if eta:
            has_keys(eta[0], ETA_KEYS + ["service_type"], f"{path}[0]")


@check("hk-transport", "Citybus routes, stops and ETA")
def _():
    routes = fetch_json(CTB + "route/ctb")["data"]
    has_keys(first(routes, "route list"), ["co", "route", "orig_en", "orig_tc", "dest_en", "dest_tc"], "route")
    stops = fetch_json(CTB + "route-stop/ctb/1/outbound")["data"]
    has_keys(first(stops, "route-stop"), ["co", "route", "dir", "seq", "stop"], "route-stop[0]")
    sid = stops[0]["stop"]
    has_keys(fetch_json(CTB + f"stop/{sid}")["data"], ["stop", "name_en", "name_tc", "lat", "long"], "stop")
    eta = fetch_json(CTB + f"eta/ctb/{sid}/1")["data"]
    need(isinstance(eta, list), "eta data is not a list")
    if eta:
        has_keys(eta[0], ETA_KEYS + ["co", "stop"], "eta[0]")


@check("hk-transport", "MTR next train")
def _():
    d = fetch_json(MTR + "getSchedule.php?line=TWL&sta=ADM")
    has_keys(d, ["status", "message", "sys_time", "curr_time", "isdelay", "data"], "getSchedule")
    need(d["status"] == 1, f"TWL-ADM status {d['status']}: {d.get('message')}")
    entry = d["data"].get("TWL-ADM")
    need(isinstance(entry, dict), "data has no 'TWL-ADM' key")
    for direction in ("UP", "DOWN"):
        for train in entry.get(direction) or []:
            has_keys(train, ["seq", "dest", "plat", "time", "ttnt", "valid", "source"], f"{direction}[]")
    bad = fetch_json(MTR + "getSchedule.php?line=TWL&sta=SKM")
    need(bad.get("status") == 0, "an off-line station code (TWL-SKM) was not rejected")


@check("hk-transport", "MTR station table matches the API")
def _():
    text = (ROOT / "hk-transport" / "references" / "mtr-stations.md").read_text(encoding="utf-8")
    line, pairs = None, []
    for row in text.splitlines():
        m = re.match(r"## .*\(`(\w+)`\)", row)
        if m:
            line = m.group(1)
        m = re.match(r"\| `([A-Z]{3})` \|", row)
        if m and line:
            pairs.append((line, m.group(1)))
    need(len(pairs) > 90, f"only parsed {len(pairs)} station codes from the table")
    # Sample across lines rather than hammering the API with every pair.
    for ln, sta in pairs[::9]:
        time.sleep(0.5)
        d = fetch_json(MTR + f"getSchedule.php?line={ln}&sta={sta}")
        need(d.get("status") == 1, f"{ln}-{sta} rejected by the API: {d.get('message')}")


@check("hk-transport", "Light Rail schedule")
def _():
    d = fetch_json(MTR + "lrt/getSchedule?station_id=1")
    has_keys(d, ["status", "system_time", "platform_list"], "lrt")
    need(d["status"] in (1, 2), f"undocumented status {d['status']!r} for a valid stop")
    for plat in d["platform_list"]:
        has_keys(plat, ["platform_id"], "platform")
        for train in plat.get("route_list", []):
            has_keys(train, ["route_no", "dest_en", "dest_ch", "time_en", "time_ch", "train_length"], "route_list[]")
    # A platform with no train due is listed bare, even under status 1 (stop 1 has one most of the day).
    # Status 2 (overnight, no train information) lists every platform bare.
    if d["status"] == 1:
        need(
            any("route_list" in p or "end_service_status" in p for p in d["platform_list"]),
            "status 1 but no platform has route_list or end_service_status",
        )
    need(fetch_json(MTR + "lrt/getSchedule?station_id=999").get("status") == 0, "unknown stop ID 999 was not rejected")


@check("hk-transport", "GMB routes, stops and ETA")
def _():
    regions = fetch_json(GMB + "route")["data"]["routes"]
    has_keys(regions, ["HKI", "KLN", "NT"], "routes")
    detail = first(fetch_json(GMB + "route/HKI/1")["data"], "route detail")
    has_keys(detail, ["route_id", "region", "route_code", "description_en", "directions"], "route detail")
    direction = first(detail["directions"], "directions")
    has_keys(direction, ["route_seq", "orig_en", "dest_en", "headways"], "direction")
    has_keys(first(direction["headways"], "headways"), ["weekdays", "public_holiday", "start_time", "end_time", "frequency"], "headway")
    rid = detail["route_id"]
    stops = fetch_json(GMB + f"route-stop/{rid}/1")["data"]["route_stops"]
    has_keys(first(stops, "route_stops"), ["stop_seq", "stop_id", "name_en", "name_tc"], "route_stops[0]")
    eta = fetch_json(GMB + f"eta/route-stop/{rid}/1/1")["data"]
    has_keys(eta, ["enabled", "stop_id", "eta"], "eta")
    if eta["eta"]:
        has_keys(eta["eta"][0], ["eta_seq", "diff", "timestamp", "remarks_en"], "eta[0]")
    by_stop = fetch_json(GMB + f"eta/stop/{stops[0]['stop_id']}")["data"]
    need(isinstance(by_stop, list), "eta/stop data is not a list")


@check("hk-transport", "NLB routes, stops and ETA (v2)")
def _():
    routes = fetch_json(NLB + "route.php?action=list")["routes"]
    r = first(routes, "routes")
    has_keys(r, ["routeId", "routeNo", "routeName_e", "routeName_c", "overnightRoute", "specialRoute"], "route")
    stops = fetch_json(NLB + f"stop.php?action=list&routeId={r['routeId']}")["stops"]
    s = first(stops, "stops (v2 GET)")
    has_keys(s, ["stopId", "stopName_e", "stopName_c", "stopLocation_e", "latitude", "longitude", "fare"], "stop")
    eta = fetch_json(NLB + f"stop.php?action=estimatedArrivals&routeId={r['routeId']}&stopId={s['stopId']}&language=en")
    has_keys(eta, ["estimatedArrivals"], "estimatedArrivals response")
    if eta["estimatedArrivals"]:
        has_keys(eta["estimatedArrivals"][0], ["estimatedArrivalTime", "departed", "noGPS", "generateTime"], "estimatedArrivals[0]")


MTR_DATA = "https://opendata.mtr.com.hk/data/"


@check("hk-transport", "MTR fare files")
def _():
    fares = fetch_csv(MTR_DATA + "mtr_lines_fares.csv")
    columns = ["SRC_STATION_NAME", "SRC_STATION_ID", "DEST_STATION_NAME", "DEST_STATION_ID", "OCT_ADT_FARE", "OCT_STD_FARE",
               "OCT_JOYYOU_SIXTY_FARE", "SINGLE_ADT_FARE", "OCT_CON_CHILD_FARE", "OCT_CON_ELDERLY_FARE", "OCT_CON_PWD_FARE",
               "SINGLE_CON_CHILD_FARE", "SINGLE_CON_ELDERLY_FARE"]
    need(list(first(fares, "mtr_lines_fares")) == columns, f"mtr_lines_fares.csv columns changed: {list(fares[0])}")
    names = {r["SRC_STATION_NAME"] for r in fares}
    need(len(fares) == len(names) ** 2, f"{len(fares)} rows for {len(names)} stations: no longer one row per pair")
    need("Airport" not in names, "mtr_lines_fares.csv now includes Airport Express stations; update hk-transport")
    need({"Lo Wu", "Lok Ma Chau"} <= names, "boundary stations are missing from mtr_lines_fares.csv")
    pair = [r for r in fares if r["SRC_STATION_NAME"] == "Tsuen Wan" and r["DEST_STATION_NAME"] == "Central"]
    need(len(pair) == 1 and 5 < float(pair[0]["OCT_ADT_FARE"]) < 40, f"Tsuen Wan to Central: {pair}")
    need(float(pair[0]["OCT_ADT_FARE"]) <= float(pair[0]["SINGLE_ADT_FARE"]), "Octopus fare is above the single journey fare")
    same = [r for r in fares if r["SRC_STATION_NAME"] == "Central" and r["DEST_STATION_NAME"] == "Hong Kong"]
    need(same and float(same[0]["OCT_ADT_FARE"]) == 0, "Central to Hong Kong is no longer a zero fare")
    # The skill tells agents to translate station names with the generated station table.
    table = (ROOT / "hk-transport" / "references" / "mtr-stations.md").read_text(encoding="utf-8")
    listed = set(re.findall(r"^\| `[A-Z]{3}` \| ([^|]+?) \|", table, flags=re.M))
    # Racecourse is in the fare file but has no next-train station code.
    missing = sorted(names - listed - {"Racecourse"})
    need(not missing, f"fare file station names not in references/mtr-stations.md: {missing}")
    raw = fetch_text(MTR_DATA + "mtr_lines_fares.csv")
    need('\n"Tsuen Wan",' in raw, "station names are no longer quoted; the grep example in hk-transport will not match")

    ael = fetch_csv(MTR_DATA + "airport_express_fares.csv")
    need(list(first(ael, "airport_express_fares")) == ["ST_FROM", "ST_FROM_ID", "ST_TO", "ST_TO_ID", "OCT_ADT_FARE", "OCT_CHD_FARE",
                                                        "SINGLE_ADT_FARE", "SINGLE_CHD_FARE"], f"airport_express_fares.csv columns changed: {list(ael[0])}")
    need({r["ST_FROM"] for r in ael} == {"HongKong", "Kowloon", "Tsing Yi", "Airport", "AsiaWorld-Expo"},
         f"Airport Express station names changed: {sorted({r['ST_FROM'] for r in ael})}")

    lrt = fetch_csv(MTR_DATA + "light_rail_fares.csv")
    need(list(first(lrt, "light_rail_fares")) == ["from_station_id", "to_station_id", "fare_octo_adult", "fare_octo_child", "fare_octo_elderly",
                                                   "fare_octo_pwd", "fare_octo_student", "fare_octo_joyyou_sixty", "fare_single_adult",
                                                   "fare_single_child", "fare_single_elderly"], f"light_rail_fares.csv columns changed: {list(lrt[0])}")
    stops = (ROOT / "hk-transport" / "references" / "lrt-stations.md").read_text(encoding="utf-8")
    stop_ids = set(re.findall(r"^\| (\d+) \|", stops, flags=re.M))
    unknown = sorted({r["from_station_id"] for r in lrt} - stop_ids)
    need(not unknown, f"Light Rail fare stop IDs not in references/lrt-stations.md: {unknown}")

    bus = fetch_csv(MTR_DATA + "mtr_bus_fares.csv")
    has_keys(first(bus, "mtr_bus_fares"), ["ROUTE_ID", "FARE_OCTO_ADULT", "FARE_OCTO_CHILD", "FARE_OCTO_ELDERLY", "FARE_OCTO_JOYU",
                                           "FARE_OCTO_PWD", "FARE_OCTO_STUDENT", "FARE_SINGLE_ADULT", "FARE_SINGLE_CHILD",
                                           "FARE_SINGLE_ELDERLY", "REFERENCE_ID"], "mtr_bus_fares.csv")


# --------------------------------------------------------------------------- parking
PARK = "https://api.data.gov.hk/v1/carpark-info-vacancy?"


@check("hk-parking", "info and vacancy")
def _():
    info = fetch_json(PARK + "data=info&vehicleTypes=privateCar")["results"]
    need(info, "info returned no car parks")
    for park in info:
        has_keys(park, ["park_Id", "name", "displayAddress", "district", "latitude", "longitude", "opening_status"], "info[]")
        need(park["opening_status"] in ("OPEN", "CLOSED"), f"undocumented opening_status {park['opening_status']!r}")
    vac = fetch_json(PARK + "data=vacancy&vehicleTypes=privateCar")["results"]
    entries = [v for park in vac for v in park.get("privateCar", [])]
    need(entries, "no privateCar vacancy entries at all")
    for v in entries:
        has_keys(v, ["vacancy_type", "vacancy"], "privateCar[]")
    # A few operators send entries without lastupdate (documented). Drift is when most stop sending it.
    no_time = [v for v in entries if "lastupdate" not in v]
    need(len(no_time) <= len(entries) * 0.05, f"{len(no_time)} of {len(entries)} privateCar[] entries have no lastupdate")
    types = {v["vacancy_type"] for v in entries}
    need(types <= {"A", "B", "C"}, f"undocumented vacancy_type values: {sorted(types - {'A', 'B', 'C'})}")
    ids = {p["park_Id"] for p in info}
    need(sum(p["park_Id"] in ids for p in vac) > len(vac) * 0.9, "vacancy and info results no longer share park_Id values")
    # The skill tells agents to make two calls because one call never returns both.
    # If this starts failing, the API gained a combined mode and the docs can be simplified.
    both = first(fetch_json(PARK + "data=info,vacancy&vehicleTypes=privateCar&carparkIds=" + vac[0]["park_Id"])["results"], "combined")
    need(not isinstance(both.get("privateCar"), list), "data=info,vacancy now returns vacancy lists; update hk-parking")


@check("hk-parking", "extent and lang parameters")
def _():
    box = fetch_json(PARK + "data=info&vehicleTypes=privateCar&extent=114.15,22.27,114.17,22.29")["results"]
    need(0 < len(box) < 60, f"extent filter returned {len(box)} car parks")
    vac = fetch_json(PARK + "data=vacancy&vehicleTypes=privateCar&extent=114.15,22.27,114.17,22.29")["results"]
    need({p["park_Id"] for p in vac} <= {p["park_Id"] for p in box}, "vacancy with extent returned car parks outside the info result")
    need(vac and isinstance(vac[0].get("privateCar"), list), "vacancy with extent has no privateCar list")
    for p in box:
        need(114.15 <= p["longitude"] <= 114.17 and 22.27 <= p["latitude"] <= 22.29, f"{p['name']} is outside the extent")
    zh = first(fetch_json(PARK + "data=info&vehicleTypes=privateCar&lang=zh_TW&extent=114.15,22.27,114.17,22.29")["results"], "zh_TW")
    need(re.search(r"[一-鿿]", zh["name"] + zh.get("district", "")), "lang=zh_TW did not return Chinese text")


# --------------------------------------------------------------------------- geodata
@check("hk-geodata", "location search")
def _():
    d = fetch_json("https://www.map.gov.hk/gs/api/v1.0.0/locationSearch?q=central")
    has_keys(first(d, "results"), ["nameEN", "nameZH", "addressEN", "addressZH", "districtEN", "districtZH", "x", "y"], "result")
    zh = fetch_json("https://www.map.gov.hk/gs/api/v1.0.0/locationSearch?q=" + urllib.parse.quote("荃灣西站"))
    need(isinstance(zh, list) and zh, "Chinese query returned nothing")


@check("hk-geodata", "grid conversion API and offline approximation")
def _():
    base = "https://www.geodetic.gov.hk/transform/v2/?"
    worst = 0.0
    for e, n in ((834873, 815899), (829347, 825476), (805000, 831000), (858000, 821000), (836000, 842000)):
        d = fetch_json(base + f"inSys=hkgrid&outSys=wgsgeog&e={e}&n={n}")
        has_keys(d, ["wgsLat", "wgsLong"], "transform")
        # Same formula as hk-geodata/SKILL.md.
        lat = 22.310602 + (n - 819069.80) / 110767.0
        lon = 114.181009 + (e - 836694.05) / 103003.0
        err = (((lat - d["wgsLat"]) * 110767) ** 2 + ((lon - d["wgsLong"]) * 103003) ** 2) ** 0.5
        worst = max(worst, err)
    need(worst < 50, f"offline approximation is off by {worst:.0f} m")
    back = fetch_json(base + "inSys=wgsgeog&outSys=hkgrid&lat=22.281967637&long=114.163338129")
    has_keys(back, ["hkN", "hkE"], "reverse transform")


@check("hk-geodata", "Address Lookup Service")
def _():
    base = "https://www.als.gov.hk/lookup?"
    as_json = {"Accept": "application/json"}
    for query in ("1 Tim Mei Avenue Admiralty", "荃灣大河道100號"):
        d = fetch_json(base + urllib.parse.urlencode({"q": query, "n": 3}), headers=as_json)
        has_keys(d, ["RequestAddress", "SuggestedAddress"], query)
        need(len(d["SuggestedAddress"]) <= 3, f"{query}: n=3 returned {len(d['SuggestedAddress'])} results")
        top = first(d["SuggestedAddress"], "SuggestedAddress")
        has_keys(top, ["Address", "ValidationInformation"], "SuggestedAddress[0]")
        need(isinstance(top["ValidationInformation"].get("Score"), (int, float)), "Score is not a number")
        premises = top["Address"]["PremisesAddress"]
        has_keys(premises, ["EngPremisesAddress", "ChiPremisesAddress", "GeoAddress", "GeospatialInformation"], "PremisesAddress")
        has_keys(premises["EngPremisesAddress"], ["EngStreet", "EngDistrict", "Region"], "EngPremisesAddress")
        has_keys(premises["ChiPremisesAddress"], ["ChiStreet", "ChiDistrict", "Region"], "ChiPremisesAddress")
        geo = premises["GeospatialInformation"]
        has_keys(geo, ["Latitude", "Longitude", "Northing", "Easting"], "GeospatialInformation")
        need(all(isinstance(geo[k], str) for k in geo), "coordinates are no longer strings; update hk-geodata")
        need(22.1 < float(geo["Latitude"]) < 22.6 and 113.8 < float(geo["Longitude"]) < 114.5, f"{query}: coordinates outside Hong Kong")
    citic = fetch_json(base + urllib.parse.urlencode({"q": "1 Tim Mei Avenue Admiralty", "n": 1}), headers=as_json)
    eng = citic["SuggestedAddress"][0]["Address"]["PremisesAddress"]["EngPremisesAddress"]
    need(eng["EngStreet"].get("StreetName") == "TIM MEI AVENUE", f"1 Tim Mei Avenue resolved to {eng}")
    need(eng["EngDistrict"].get("DcDistrict") == "CENTRAL & WESTERN DISTRICT", f"unexpected district {eng['EngDistrict']}")
    # The skill says: no Accept header gives XML, and no match gives no SuggestedAddress key.
    need(fetch_text(base + "q=1+Tim+Mei+Avenue&n=1").lstrip().startswith("<?xml"), "the default response is no longer XML; update hk-geodata")
    none = fetch_json(base + "q=zzzzqqqq+xxyy&n=3", headers=as_json)
    need("RequestAddress" in none and "SuggestedAddress" not in none, f"a query with no match returned {sorted(none)}")
    ga = fetch_json("https://www.als.gov.hk/galookup?ga=3526315752T20050430", headers=as_json)
    need(first(ga.get("SuggestedAddress"), "galookup")["Address"]["PremisesAddress"]["GeoAddress"] == "3526315752T20050430", "galookup returned another address")


# --------------------------------------------------------------------------- hospital
@check("hk-hospital", "A&E waiting times")
def _():
    for lang in ("en", "tc", "sc"):
        d = fetch_json(f"https://www.ha.org.hk/opendata/aed/aedwtdata2-{lang}.json")
        has_keys(d, ["waitTime", "updateTime"], lang)
        need(15 <= len(d["waitTime"]) <= 22, f"{lang}: {len(d['waitTime'])} hospitals")
        for h in d["waitTime"]:
            has_keys(h, ["hospName", "t1wt", "manageT1case", "t2wt", "manageT2case", "t3p50", "t3p95", "t45p50", "t45p95"], h.get("hospName", "?"))
    listed = (ROOT / "hk-hospital" / "SKILL.md").read_text(encoding="utf-8")
    en = fetch_json("https://www.ha.org.hk/opendata/aed/aedwtdata2-en.json")["waitTime"]
    missing = [h["hospName"] for h in en if h["hospName"] not in listed]
    need(not missing, f"hospitals returned by the API but not listed in the skill: {missing}")


@check("hk-hospital", "hospital list with coordinates")
def _():
    fac = fetch_json("https://www.ha.org.hk/opendata/facility-hosp.json")
    need(isinstance(fac, list) and len(fac) > 30, "facility-hosp.json is not a list of hospitals")
    for h in fac:
        has_keys(h, ["cluster_eng", "institution_eng", "with_AE_service_eng", "address_eng", "cluster_tc", "institution_tc",
                     "with_AE_service_tc", "address_tc", "institution_sc", "latitude", "longitude"], h.get("institution_eng", "?"))
        need(h["with_AE_service_eng"] in ("Yes", "No"), f"undocumented with_AE_service_eng {h['with_AE_service_eng']!r}")
        need(isinstance(h["latitude"], float) and isinstance(h["longitude"], float), f"{h['institution_eng']}: coordinates are not numbers")
        need(22.1 < h["latitude"] < 22.6 and 113.8 < h["longitude"] < 114.5, f"{h['institution_eng']}: coordinates outside Hong Kong")

    def key(name: str) -> str:  # same normalisation as hk-hospital/SKILL.md
        return re.sub(r"[^a-z0-9]", "", name.lower())

    with_ae = {key(h["institution_eng"]) for h in fac if h["with_AE_service_eng"] == "Yes"}
    feed = {key(h["hospName"]) for h in fetch_json("https://www.ha.org.hk/opendata/aed/aedwtdata2-en.json")["waitTime"]}
    need(with_ae == feed, f"A&E hospitals no longer join by name: {sorted(with_ae ^ feed)}")
    with_ae_tc = {h["institution_tc"] for h in fac if h["with_AE_service_tc"] == "是"}
    feed_tc = {h["hospName"] for h in fetch_json("https://www.ha.org.hk/opendata/aed/aedwtdata2-tc.json")["waitTime"]}
    need(with_ae_tc == feed_tc, f"Chinese A&E hospital names no longer match exactly: {sorted(with_ae_tc ^ feed_tc)}")


# --------------------------------------------------------------------------- news
@check("hk-news", "RTHK feeds")
def _():
    for lang in ("e", "c"):
        for cat in ("local", "international", "finance", "sport"):
            url = f"https://rthk9.rthk.hk/rthk/news/rss/{lang}_expressnews_{lang}{cat}.xml"
            # Plain text matching on purpose: no XML parser is run on remote content.
            body = fetch(url).decode("utf-8", "replace")
            need("<rss" in body, f"{url}: not an RSS document")
            items = re.findall(r"<item>(.*?)</item>", body, flags=re.S)
            need(items, f"{url}: no items")
            for tag in ("title", "link", "description", "pubDate"):
                need(f"<{tag}>" in items[0], f"{url}: item has no <{tag}>")


@check("hk-news", "government press release feeds")
def _():
    for lang in ("en", "zh"):
        url = f"https://www.info.gov.hk/gia/rss/general_{lang}.xml"
        body = fetch_text(url)
        need("<rss" in body, f"{url}: not an RSS document")
        items = xml_items(body, "item")
        need(len(items) >= 20, f"{url}: only {len(items)} items")
        for item in items[:5]:
            for tag in ("title", "link", "guid", "pubDate", "description"):
                need(xml_value(item, tag), f"{url}: item has no <{tag}>")
            need(xml_value(item, "pubDate").endswith("+0800"), f"{url}: item pubDate has no +0800 offset: {xml_value(item, 'pubDate')}")
            need(xml_value(item, "link").startswith("https://www.info.gov.hk/gia/"), f"{url}: unexpected link {xml_value(item, 'link')}")


# --------------------------------------------------------------------------- HKMA
HKMA = "https://api.hkma.gov.hk/public/market-data-and-statistics/"


def hkma(path: str):
    d = fetch_json(HKMA + path)
    need(d.get("header", {}).get("success") is True, f"{path}: {d.get('header')}")
    return d["result"]["records"]


@check("hk-finance", "interbank liquidity")
def _():
    recs = hkma("daily-monetary-statistics/daily-figures-interbank-liquidity?pagesize=2")
    has_keys(first(recs, "records"), ["end_of_date", "cu_weakside", "cu_strongside", "disc_win_base_rate", "hibor_overnight",
                                      "hibor_fixing_1m", "twi", "opening_balance", "closing_balance"], "record")
    need(recs[0]["end_of_date"] > recs[1]["end_of_date"], "default order is no longer newest first")
    newest = dt.date.fromisoformat(recs[0]["end_of_date"])
    start, end = newest - dt.timedelta(days=20), newest
    ranged = hkma(f"daily-monetary-statistics/daily-figures-interbank-liquidity?choose=end_of_date&from={start}&to={end}")
    need(ranged and all(str(start) <= r["end_of_date"] <= str(end) for r in ranged), "choose=end_of_date range filter failed")


@check("hk-finance", "exchange rates")
def _():
    recs = hkma("monthly-statistical-bulletin/er-ir/er-eeri-daily?pagesize=2")
    has_keys(first(recs, "records"), ["end_of_day", "usd", "gbp", "jpy", "cad", "aud", "sgd", "eur", "cny", "krw", "twd", "chf",
                                      "thb", "myr", "php", "inr", "idr", "zar", "neeri_2020_trade_wgt"], "record")
    need(7.7 < recs[0]["usd"] < 7.9, f"usd={recs[0]['usd']} is outside the peg band; quoting convention may have changed")
    need(recs[0]["end_of_day"] > recs[1]["end_of_day"], "default order is no longer newest first")
    oldest = hkma("monthly-statistical-bulletin/er-ir/er-eeri-daily?pagesize=1&sortby=end_of_day&sortorder=asc")
    need(oldest[0]["end_of_day"] < "1990", "sortby/sortorder no longer honoured")


@check("hk-mortgage", "residential mortgage survey")
def _():
    path = "monthly-statistical-bulletin/banking/residential-mortgage-survey"
    recs = hkma(path + "?pagesize=2")
    has_keys(first(recs, "records"), ["end_of_month", "outstanding_loans_amt", "outstanding_loans_amt_mom", "outstanding_loans_amt_yoy",
                                      "new_loans_drawn_amt", "new_loans_drawn_amt_mom", "new_loans_approved_amt", "new_loans_approved_amt_mom",
                                      "new_loans_approved", "new_loans_approved_mom", "new_loans_approved_avg_size", "new_loans_approved_lv_ratio",
                                      "delinquency_ratio", "ir_new_loans_approved_hibor", "ir_new_loans_approved_blr",
                                      "ir_new_loans_approved_fixed"], "record")
    need(recs[0]["end_of_month"] > recs[1]["end_of_month"], "default order is no longer newest first")
    need(abs(recs[0]["outstanding_loans_amt_mom"]) < 0.2, "MoM change no longer looks like a decimal fraction")
    year = hkma(path + "?choose=end_of_month&from=2025-01&to=2025-12")
    need(len(year) == 12, f"choose=end_of_month range returned {len(year)} records for 2025")


# --------------------------------------------------------------------------- holidays
@check("hk-holidays", "1823 holiday calendar")
def _():
    for lang in ("en", "tc", "sc"):
        d = fetch_json(f"https://www.1823.gov.hk/common/ical/{lang}.json")
        events = first(d.get("vcalendar"), "vcalendar").get("vevent")
        ev = first(events, "vevent")
        has_keys(ev, ["dtstart", "dtend", "summary"], "vevent[0]")
        need(re.fullmatch(r"\d{8}", ev["dtstart"][0]), "dtstart[0] is not YYYYMMDD")
        years = {e["dtstart"][0][:4] for e in events}
        need(str(YEAR) in years, f"{lang}: current year {YEAR} missing; has {sorted(years)}")


# --------------------------------------------------------------------------- facilities
LCSD = "https://www.lcsd.gov.hk/datagovhk/facility/facility-{}.json"
LCSD_LISTS = ["sc", "fitrm", "sg", "tc", "bkbc", "bmtc", "sp11atp", "sp7atp", "sp11ntp", "sp7ntp", "bbqs", "ctg", "dgpg"]
LCSD_GEOJSON = ["swimming-pools", "beaches", "hc", "wsc"]


@check("hk-facilities", "LCSD list datasets")
def _():
    for code in LCSD_LISTS:
        f = first(fetch_json(LCSD.format(code)), code)
        has_keys(f, ["District_en", "District_cn", "Name_en", "Name_cn", "Address_en", "Address_cn", "Phone", "Latitude", "Longitude"], code)
        need(re.fullmatch(r"\d+-\d+-\d+(\.\d+)?", f["Latitude"].strip()), f"{code}: Latitude {f['Latitude']!r} is not D-M-S")
    sc = fetch_json(LCSD.format("sc"))[0]
    has_keys(sc, ["Facilities_en", "Ancillary_facilities_en", "Opening_hours_en", "Maintenance_day_en"], "sc")


@check("hk-facilities", "LCSD GeoJSON datasets")
def _():
    for code in LCSD_GEOJSON:
        d = fetch_json(LCSD.format(code))
        need(d.get("type") == "FeatureCollection", f"{code}: not a FeatureCollection")
        feat = first(d["features"], code)
        has_keys(feat["properties"], ["NAME_EN", "NAME_TC", "ADDRESS_EN", "ADDRESS_TC", "SEARCH01_EN", "LATITUDE", "LONGITUDE"], code)
        lon, lat = feat["geometry"]["coordinates"][:2]
        need(113.8 < lon < 114.5 and 22.1 < lat < 22.6, f"{code}: coordinates {lon},{lat} are not [lon, lat] in HK")


# --------------------------------------------------------------------------- border
IMMD = "https://secure1.info.gov.hk/immd/mobileapps/2bb9ae17/data/CPQueueTime{}.json"
CONTROL_POINTS = {"HGP", "HYW", "HZM", "LMC", "LSC", "LWS", "MKT", "SBC", "STK"}  # from the data dictionary


@check("hk-border", "control point waiting time status")
def _():
    listed = (ROOT / "hk-border" / "SKILL.md").read_text(encoding="utf-8")
    for who in ("R", "V"):
        d = fetch_json(IMMD.format(who))
        need(isinstance(d, dict) and len(d) >= 6, f"{who}: expected an object keyed by control point, got {str(d)[:80]}")
        need(set(d) <= CONTROL_POINTS, f"{who}: control point codes not in the skill: {sorted(set(d) - CONTROL_POINTS)}")
        for code, row in d.items():
            need(f"`{code}`" in listed, f"{code} is not listed in hk-border/SKILL.md")
            has_keys(row, ["arrQueue", "depQueue"], f"{who}.{code}")
            for field in ("arrQueue", "depQueue"):
                need(row[field] in (0, 1, 2, 4, 99), f"{who}.{code}.{field}: undocumented status {row[field]!r}")


# --------------------------------------------------------------------------- airport
HKIA = "https://www.hongkongairport.com/flightinfo-rest/rest/flights/past?"


@check("hk-airport", "passenger flights")
def _():
    # Yesterday first: that is what the specification promises.
    day = HK_TODAY - dt.timedelta(days=1)
    for arrival, extra in (("false", ["destination", "terminal", "aisle", "gate"]), ("true", ["origin", "baggage", "hall", "terminal", "stand"])):
        blocks = fetch_json(HKIA + f"date={day}&lang=en&cargo=false&arrival={arrival}")
        need(isinstance(blocks, list) and blocks, f"arrival={arrival}: expected a list of day blocks")
        for block in blocks:
            has_keys(block, ["date", "arrival", "cargo", "list", "lastUpdatedTime"], "day block")
            need(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00", block["lastUpdatedTime"]), f"lastUpdatedTime format: {block['lastUpdatedTime']}")
        main = [b for b in blocks if b["date"] == str(day)]
        need(len(main) == 1 and len(main[0]["list"]) > 100, f"arrival={arrival}: no full block for {day}; dates {[b['date'] for b in blocks]}")
        need(str(main[0]["arrival"]).lower() == arrival and main[0]["cargo"] is False, "block does not echo the request")
        for f in main[0]["list"]:
            has_keys(f, ["time", "flight", "status", "statusCode", *extra], "flight")
            need(re.fullmatch(r"\d\d:\d\d", f["time"]), f"time is not HH:MM: {f['time']!r}")
            has_keys(first(f["flight"], "flight[]"), ["no", "airline"], "flight[0]")
            need(re.fullmatch(r"[A-Z0-9]{2} \d{1,4}[A-Z]?", f["flight"][0]["no"]), f"flight number format: {f['flight'][0]['no']!r}")
            ports = f["destination" if arrival == "false" else "origin"]
            need(isinstance(ports, list) and ports and all(re.fullmatch(r"[A-Z]{3}", x) for x in ports), f"airport codes: {ports}")
        texts = [f["status"] for f in main[0]["list"] if f["status"]]
        word = "Dep" if arrival == "false" else "At gate"
        need(sum(t.startswith(word) for t in texts) > len(texts) * 0.8, f"arrival={arrival}: status texts no longer start with {word!r}: {texts[:5]}")
    zh = fetch_json(HKIA + f"date={day}&lang=zh_HK&cargo=false&arrival=true")
    need(any(re.search(r"[一-鿿]", f["status"]) for b in zh for f in b["list"]), "lang=zh_HK did not return Chinese status text")


@check("hk-airport", "cargo flights, today and the date range")
def _():
    day = HK_TODAY - dt.timedelta(days=1)
    cargo = fetch_json(HKIA + f"date={day}&lang=en&cargo=true&arrival=false")
    flight = first([f for b in cargo for f in b["list"]], "cargo departures")
    has_keys(flight, ["time", "flight", "status", "statusCode", "destination"], "cargo flight")
    need("gate" not in flight and "terminal" not in flight, "cargo flights now carry gate/terminal; update hk-airport")
    # Same-day data is outside what the specification promises but the skill relies on it.
    today = fetch_json(HKIA + f"date={HK_TODAY}&lang=en&cargo=false&arrival=true")
    need(any(b["date"] == str(HK_TODAY) and len(b["list"]) > 100 for b in today), "no same-day arrivals; hk-airport says today works")
    need(rejected(HKIA + f"date={HK_TODAY - dt.timedelta(days=120)}&lang=en&cargo=false&arrival=true"), "a date 120 days back was not rejected with HTTP 400")
    need(rejected(HKIA + f"date={HK_TODAY + dt.timedelta(days=30)}&lang=en&cargo=false&arrival=true"), "a date 30 days ahead was not rejected with HTTP 400")


# --------------------------------------------------------------------------- traffic
STN_TAGS = ["INCIDENT_NUMBER", "INCIDENT_HEADING_EN", "INCIDENT_HEADING_CN", "INCIDENT_DETAIL_EN", "INCIDENT_DETAIL_CN", "LOCATION_EN",
            "LOCATION_CN", "DISTRICT_EN", "DISTRICT_CN", "DIRECTION_EN", "DIRECTION_CN", "ANNOUNCEMENT_DATE", "INCIDENT_STATUS_EN",
            "INCIDENT_STATUS_CN", "NEAR_LANDMARK_EN", "NEAR_LANDMARK_CN", "BETWEEN_LANDMARK_EN", "BETWEEN_LANDMARK_CN", "ID",
            "CONTENT_EN", "CONTENT_CN", "LATITUDE", "LONGITUDE"]


@check("hk-traffic", "special traffic news")
def _():
    for lang in ("tc", "en"):
        url = f"https://www.td.gov.hk/{lang}/special_news/trafficnews.xml"
        body = fetch_text(url)
        need(re.search(r"<list[\s>]", body), f"{url}: root element is not <list>")
        messages = xml_items(body, "message")
        # Zero messages would be a new case: the skill says the latest announcement is always there.
        need(messages, f"{url}: no <message>; document the empty case in hk-traffic")
        for m in messages:
            missing = [t for t in STN_TAGS if xml_value(m, t) is None]
            need(not missing, f"{url}: message has no {missing}")
            need(xml_value(m, "INCIDENT_STATUS_EN") in ("NEW", "UPDATED", "CLOSED"), f"undocumented status {xml_value(m, 'INCIDENT_STATUS_EN')!r}")
            need(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", xml_value(m, "ANNOUNCEMENT_DATE")), f"ANNOUNCEMENT_DATE format: {xml_value(m, 'ANNOUNCEMENT_DATE')}")
            need(xml_value(m, "CONTENT_EN") and xml_value(m, "CONTENT_CN"), "CONTENT_EN or CONTENT_CN is empty")
    # The skill sends agents to the archive for earlier announcements.
    target = urllib.parse.quote("https://www.td.gov.hk/tc/special_news/trafficnews.xml", safe="")
    day = HK_TODAY - dt.timedelta(days=1)
    versions = fetch_json(f"https://api.data.gov.hk/v1/historical-archive/list-file-versions?url={target}&start={day:%Y%m%d}&end={day:%Y%m%d}")
    stamp = first(versions.get("timestamps"), "archived traffic news versions")
    old = fetch_text(f"https://api.data.gov.hk/v1/historical-archive/get-file?url={target}&time={stamp}")
    need(xml_items(old, "message"), "archived traffic news snapshot has no <message>")


# --------------------------------------------------------------------------- air quality
EPD = "https://www.aqhi.gov.hk/epd/ddata/html/out/"
AQHI_RISK = {"Low", "Moderate", "High", "Very High", "Serious"}


@check("hk-air-quality", "current AQHI feed")
def _():
    listed = (ROOT / "hk-air-quality" / "SKILL.md").read_text(encoding="utf-8")
    items = xml_items(fetch_text(EPD + "aqhi_ind_rss_Eng.xml"), "item")
    need(len(items) >= 10, f"only {len(items)} stations in the current AQHI feed")
    for item in items:
        desc, station = xml_value(item, "description"), xml_value(item, "title")
        m = re.fullmatch(r"(.+?) - (General|Roadside) Stations: (\d+\+?) (.+?) - .+", desc or "")
        need(m, f"description no longer splits into station, type, AQHI and risk: {desc!r}")
        need(m.group(1) == station, f"title {station!r} differs from the description {desc!r}")
        need(m.group(4) in AQHI_RISK, f"undocumented health risk {m.group(4)!r}")
        need(f"| {station} |" in listed, f"station {station!r} is not in hk-air-quality/SKILL.md")
        need((xml_value(item, "pubDate") or "").endswith("+0800"), f"pubDate has no +0800 offset: {xml_value(item, 'pubDate')}")
    for item in xml_items(fetch_text(EPD + "aqhi_ind_rss_ChT.xml"), "item"):
        need(f"| {xml_value(item, 'title')} |" in listed, f"Chinese station name {xml_value(item, 'title')!r} is not in hk-air-quality/SKILL.md")
        need(re.fullmatch(r".+ - (一般|路邊)監測站: \d+\+? \S+ - .+", xml_value(item, "description") or ""), f"Chinese description format: {xml_value(item, 'description')!r}")


@check("hk-air-quality", "past 24 hours: AQHI and pollutants")
def _():
    body = fetch_text(EPD + "24aqhi_Eng.xml")
    need("<AQHI24HrReport>" in body and xml_value(body, "lastBuildDate"), "24aqhi: root element or lastBuildDate missing")
    rows = xml_items(body, "item")
    stations: dict[str, list[str]] = {}
    for row in rows:
        need(xml_value(row, "type") in ("General Stations", "Roadside Stations"), f"undocumented station type {xml_value(row, 'type')!r}")
        # "-" marks an hour with no reading, as the skill documents.
        need(re.fullmatch(r"-|\d+\+?", xml_value(row, "aqhi") or ""), f"aqhi value {xml_value(row, 'aqhi')!r}")
        need((xml_value(row, "DateTime") or "").endswith("+0800"), "DateTime has no +0800 offset")
        stations.setdefault(xml_value(row, "StationName"), []).append(xml_value(row, "DateTime"))
    need(len(stations) >= 10 and all(len(v) == 24 for v in stations.values()), f"not 24 hourly rows per station: { {k: len(v) for k, v in stations.items()} }")
    to_time = dt.datetime.strptime
    one = next(iter(stations.values()))
    need(to_time(one[0], "%a, %d %b %Y %H:%M:%S %z") < to_time(one[-1], "%a, %d %b %Y %H:%M:%S %z"), "rows are no longer oldest first")

    pc = xml_items(fetch_text(EPD + "24pc_Eng.xml"), "PollutantConcentration")
    need(len(pc) == len(rows), f"24pc has {len(pc)} rows, 24aqhi has {len(rows)}")
    for row in pc:
        need(xml_value(row, "StationName") in stations, f"24pc station {xml_value(row, 'StationName')!r} is not in 24aqhi")
        for tag in ("NO2", "O3", "SO2", "CO", "PM10", "PM2.5"):
            value = xml_value(row, tag)
            # A reading below 1 comes without a leading zero (".9"), as the skill documents.
            need(value is not None and re.fullmatch(r"-|\d*\.?\d+", value), f"{tag} value {value!r}")
    need("<細顆粒物>" in fetch_text(EPD + "24pc_ChT.xml"), "24pc_ChT.xml no longer uses Chinese element names")


@check("hk-air-quality", "forecast and dashboard copies")
def _():
    forecast = fetch_json("https://static.data.gov.hk/opendata/dataset/aqhi/aqhi-forecast.json")
    for row in forecast:
        has_keys(row, ["type", "date", "time", "health_risk_min", "health_risk_max", "publish_date"], "forecast row")
        need(row["type"] in ("general", "roadside") and row["time"] in ("A.M.", "P.M."), f"undocumented forecast row {row}")
        need({row["health_risk_min"], row["health_risk_max"]} <= AQHI_RISK, f"undocumented health risk in {row}")
    need(forecast, "forecast is empty")
    dash = fetch_json("https://dashboard.data.gov.hk/api/aqhi-individual?format=json")
    has_keys(first(dash, "dashboard"), ["station", "aqhi", "health_risk", "publish_date"], "dashboard row")


# --------------------------------------------------------------------------- prices
PRICE_CHAINS = {"WELLCOME", "PARKNSHOP", "JASONS", "AEON", "WATSONS", "MANNINGS", "DCHFOOD", "SASA", "LUNGFUNG"}


@check("hk-prices", "Online Price Watch")
def _():
    products = fetch_json("https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch.json")
    need(isinstance(products, list) and len(products) > 500, "pricewatch.json is not a list of products")
    for p in products:
        has_keys(p, ["code", "brand", "name", "cat1Name", "cat2Name", "cat3Name", "prices", "offers"], str(p.get("code")))
        for field in ("brand", "name", "cat1Name", "cat2Name", "cat3Name"):
            has_keys(p[field], ["en", "zh-Hant", "zh-Hans"], f"{p['code']}.{field}")
        for price in p["prices"]:
            has_keys(price, ["supermarketCode", "price"], f"{p['code']}.prices[]")
            need(isinstance(price["price"], str) and re.fullmatch(r"\d+(\.\d+)?", price["price"]), f"{p['code']}: price {price['price']!r} is not a numeric string")
        for offer in p["offers"]:
            has_keys(offer, ["supermarketCode", "en", "zh-Hant", "zh-Hans"], f"{p['code']}.offers[]")
    chains = {x["supermarketCode"] for p in products for x in p["prices"] + p["offers"]}
    need(chains <= PRICE_CHAINS, f"chain codes not in hk-prices: {sorted(chains - PRICE_CHAINS)}")
    listed = (ROOT / "hk-prices" / "SKILL.md").read_text(encoding="utf-8")
    cats = {p["cat1Name"]["en"] for p in products}
    need(all(c in listed for c in cats), f"top-level categories not in hk-prices: {sorted(c for c in cats if c not in listed)}")
    need(any(len(p["prices"]) > 1 for p in products), "no product has prices at two chains")


@check("hk-prices", "auto-fuel pump prices")
def _():
    fuels = fetch_json("https://www.consumer.org.hk/pricewatch/oilwatch/opendata/oilprice.json")
    need({f["type"]["en"] for f in fuels} >= {"Standard Petrol", "Premium Petrol", "Diesel"}, f"fuel types changed: {[f['type'] for f in fuels]}")
    for fuel in fuels:
        has_keys(fuel["type"], ["en", "tc", "sc"], "type")
        row = first(fuel["prices"], "prices")
        has_keys(row, ["vendor", "price"], "prices[0]")
        has_keys(row["vendor"], ["en", "tc", "sc"], "vendor")
        need(isinstance(row["price"], str) and 5 < float(row["price"]) < 100, f"pump price {row['price']!r} is not HK$ per litre as a string")


# --------------------------------------------------------------------------- housing
HA_PSI = "https://data.housingauthority.gov.hk/psi/rest/export/"
PRH_TYPES = ["Income and Net Asset Limits",
             "Income and Net Asset Limits for Elderly Households (i.e. all member(s) of a family is/are elderly person(s) of age 60 or above)",
             "Income and Net Asset Limits for Non-Related Elderly Households"]


@check("hk-housing", "PRH income and asset limits")
def _():
    rows = fetch_json(HA_PSI + "prh-inc-ast-lmt")["data"]
    for r in rows:
        has_keys(r, ["id", "inc_ast_lmt_type", "family_size", "income_limit", "asset_limit", "effective_from"], "limit row")
        need(r["inc_ast_lmt_type"] in PRH_TYPES, f"undocumented inc_ast_lmt_type {r['inc_ast_lmt_type']!r}")
        need(r["income_limit"].isdigit() and r["asset_limit"].isdigit(), f"limits are not digit strings: {r}")
        need(re.fullmatch(r"\d{4}/\d\d/\d\d", r["effective_from"]), f"effective_from format: {r['effective_from']}")
    need({r["inc_ast_lmt_type"] for r in rows} == set(PRH_TYPES), "one of the three sets of limits is missing")
    general = {r["family_size"]: int(r["income_limit"]) for r in rows if r["inc_ast_lmt_type"] == PRH_TYPES[0]}
    need({"1-person", "4-person", "10-person or above"} <= set(general), f"family sizes changed: {sorted(general)}")
    need(general["1-person"] < general["4-person"] < general["10-person or above"], "income limits no longer rise with household size")
    listed = (ROOT / "hk-housing" / "SKILL.md").read_text(encoding="utf-8")
    tc = fetch_json(HA_PSI + "prh-inc-ast-lmt/tc/json")["data"]
    need(len(tc) == len(rows), "Chinese and English limit rows differ in number")
    for kind in {r["inc_ast_lmt_type"] for r in tc}:
        need(f"`{kind}`" in listed, f"Chinese limit type {kind!r} is not in hk-housing/SKILL.md")
    need(any(r["family_size"] == "4人" for r in tc), "Chinese family_size is no longer like '4人'")
    need(len(fetch_json(HA_PSI + "prh-inc-ast-lmt/sc/json")["data"]) == len(rows), "Simplified Chinese limits differ in number")
    need(rejected(HA_PSI + "prh-inc-ast-lmt/xx/json"), "an unknown language code was not rejected with HTTP 400")


@check("hk-housing", "public housing estates")
def _():
    estates = fetch_json(HA_PSI + "prh-estates")["data"]
    need(len(estates) > 100, f"only {len(estates)} estates")
    for e in estates:
        has_keys(e, ["Estate_Name", "District_Name", "Region_Name", "Map_Latitude", "Map_Longitude", "Type_of_Estate", "Year_of_Intake",
                     "Type_of_Block", "No_of_Blocks", "Name_of_Block", "No_of_Rental_Flats", "Flat_Size_m2",
                     "Estate_Management_Advisory_Committee_EMAC", "District_Tenancy_Management_Office_Estate_Office",
                     "Property_Management", "Carpark_Management", "Estate_Website", "Further_Information"], e.get("Estate_Name", "?"))
        need(isinstance(e["Map_Latitude"], str) and 22.1 < float(e["Map_Latitude"]) < 22.6 and 113.8 < float(e["Map_Longitude"]) < 114.5,
             f"{e['Estate_Name']}: coordinates {e['Map_Latitude']},{e['Map_Longitude']}")
        need(e["Region_Name"] in ("Hong Kong Island", "Kowloon", "New Territories"), f"undocumented Region_Name {e['Region_Name']!r}")
        # Same extraction as hk-housing/SKILL.md.
        flats = re.match(r"[\d ]+", e["No_of_Rental_Flats"])
        need(flats and flats.group().replace(" ", "").isdigit() and "as at" in e["No_of_Rental_Flats"], f"No_of_Rental_Flats format: {e['No_of_Rental_Flats']!r}")
    tc = fetch_json(HA_PSI + "prh-estates/tc/json")["data"]
    need(len(tc) == len(estates) and re.search(r"[一-鿿]", tc[0]["Estate_Name"]), "the /tc/json estates list is not the Chinese version")


# --------------------------------------------------------------------------- combined skill
@check("hk-open-data", "historical archive API")
def _():
    target = urllib.parse.quote("https://www.ha.org.hk/opendata/aed/aedwtdata2-en.json", safe="")
    day = dt.date.today() - dt.timedelta(days=3)
    d = fetch_json(f"https://api.data.gov.hk/v1/historical-archive/list-file-versions?url={target}&start={day:%Y%m%d}&end={day:%Y%m%d}")
    has_keys(d, ["timestamps", "version-count"], "list-file-versions")
    stamp = first(d["timestamps"], "timestamps")
    snap = fetch_json(f"https://api.data.gov.hk/v1/historical-archive/get-file?url={target}&time={stamp}")
    has_keys(snap, ["waitTime"], "archived snapshot")


# --------------------------------------------------------------------------- doc URLs
URL_RE = re.compile(r"https?://[^\s)\"'`<>|\\]+")
# Links to this project itself (badges, issue forms) say nothing about the data providers.
SELF_LINKS = ("https://github.com/samsonllam/hk-open-data-skills",)


def doc_urls() -> dict[str, list[str]]:
    """Every fetchable URL in the markdown files -> the files that mention it.

    Skipped: templates (`{STOP_ID}`), shell substitutions (`$(date ...)`), links to
    this repository, and API base paths, i.e. URLs that are only a prefix of a
    longer URL in the docs.
    """
    seen: dict[str, list[str]] = {}
    for path in sorted(ROOT.rglob("*.md")):
        if any(part.startswith(".") or part == "node_modules" for part in path.relative_to(ROOT).parts):
            continue
        for url in URL_RE.findall(path.read_text(encoding="utf-8")):
            seen.setdefault(url.rstrip(".,;:"), []).append(str(path.relative_to(ROOT)))
    found = {}
    for url, files in seen.items():
        if any(c in url for c in "{}$") or url.endswith(("...", "…")):
            continue
        if url.startswith(SELF_LINKS):
            continue
        if any(other != url and other.startswith(url) for other in seen):
            continue
        found[url] = files
    return found


def run_one(skill: str, name: str, fn) -> tuple[str, str, str, str]:
    try:
        fn()
        return ("PASS", skill, name, "")
    except Broken as e:
        return ("FAIL", skill, name, str(e))
    except Unreachable as e:
        return ("SKIP", skill, name, f"unreachable: {e}")
    except Exception as e:  # a KeyError/TypeError here means the response shape changed
        return ("FAIL", skill, name, f"{type(e).__name__}: {e}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", metavar="SKILL", help="run the contract checks of one skill only")
    ap.add_argument("--no-docs", action="store_true", help="skip fetching every URL found in the markdown files")
    ap.add_argument("--strict", action="store_true", help="treat unreachable hosts as failures")
    ap.add_argument("--report", metavar="FILE", help="write a markdown summary to FILE")
    args = ap.parse_args()

    jobs = [(s, n, f) for s, n, f in CHECKS if not args.only or s == args.only]
    if args.only and not jobs:
        print(f"no checks for skill {args.only!r}; known: {sorted({s for s, _, _ in CHECKS})}")
        return 2
    if not args.no_docs and not args.only:
        for url, files in doc_urls().items():
            jobs.append(("docs", f"{url}  ({files[0]})", lambda u=url: fetch(u)))

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda j: run_one(*j), jobs))

    order = {"FAIL": 0, "SKIP": 1, "PASS": 2}
    for status, skill, name, detail in sorted(results, key=lambda r: (order[r[0]], r[1], r[2])):
        print(f"{status}  {skill:14} {name}" + (f"\n      {detail}" if detail else ""))
    counts = {s: sum(r[0] == s for r in results) for s in order}
    print(f"\n{counts['PASS']} passed, {counts['FAIL']} failed, {counts['SKIP']} skipped (unreachable)")

    if args.report:
        lines = [f"Endpoint check on {dt.date.today()}: {counts['PASS']} passed, {counts['FAIL']} failed, {counts['SKIP']} skipped.", ""]
        for status in ("FAIL", "SKIP"):
            rows = [r for r in results if r[0] == status]
            if rows:
                lines += [f"### {status}", ""] + [f"- **{r[1]}** — {r[2]}: `{r[3]}`" for r in rows] + [""]
        lines.append("Run `python3 scripts/check_endpoints.py` locally to reproduce.")
        Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")

    return 1 if counts["FAIL"] or (args.strict and counts["SKIP"]) else 0


if __name__ == "__main__":
    sys.exit(main())
