#!/usr/bin/env python3
"""Check that the live APIs still behave the way the skills document them.

    python3 scripts/check_endpoints.py                 # contract checks + every URL in the docs
    python3 scripts/check_endpoints.py --only hk-weather
    python3 scripts/check_endpoints.py --no-docs       # contract checks only
    python3 scripts/check_endpoints.py --strict        # hosts that stay unreachable also fail
    python3 scripts/check_endpoints.py --report out.md # write a markdown summary

Outcomes:
  PASS  the response has the shape the skill documents
  FAIL  the API answered but not as documented, or the host/path no longer exists
  SKIP  the host could not be reached from here (timeout, 403, 5xx); not a doc bug

Exit code is 1 when anything FAILs. With --strict every SKIP is tried once more after a
pause, and a check that is still unreachable also makes the exit code 1. The scheduled CI
run uses --strict: a host that starts refusing every request would otherwise never be
noticed. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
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


def latest_archive_stamp(target: str, where: str) -> str:
    """First snapshot time on the most recent day (up to a week back) that the DATA.GOV.HK archive holds.
    The archive can lag: on 2026-12-15 yesterday had no versions while the day before had 45."""
    for back in range(1, 8):
        day = HK_TODAY - dt.timedelta(days=back)
        versions = fetch_json(f"https://api.data.gov.hk/v1/historical-archive/list-file-versions?url={target}&start={day:%Y%m%d}&end={day:%Y%m%d}")
        if versions.get("timestamps"):
            return versions["timestamps"][0]
    need(False, f"{where}: the archive has no version in the past 7 days")


def in_hong_kong(lat, lon) -> bool:
    """True for a WGS84 position inside Hong Kong. Accepts numbers or numeric strings."""
    return 22.1 < float(lat) < 22.6 and 113.8 < float(lon) < 114.5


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
    # The skill's to_minutes() must read every wait in every language, and the documented text values must hold.
    skill_md = (ROOT / "hk-hospital" / "SKILL.md").read_text(encoding="utf-8")
    code = re.search(r"def to_minutes\(text\):.*?\n(?=```)", skill_md, re.S)
    need(code, "to_minutes() is no longer in hk-hospital/SKILL.md")
    ns: dict = {"re": re}
    exec(code.group(0), ns)  # noqa: S102 - our own documentation snippet
    special = {"en": "Managing multiple resuscitation cases", "tc": "多名病人正在搶救中", "sc": "多名病人正在抢救中"}
    flags = {"en": {"Y", "N", "N/A"}, "tc": {"是", "否", "不適用"}, "sc": {"是", "否", "不适用"}}
    stamps = {
        "en": r"\d{1,2}/\d{1,2}/\d{4} \d{1,2}:\d\d(AM|PM)",
        "tc": r"\d{4}年\d{1,2}月\d{1,2}日 (上午|下午)\d{1,2}時\d\d分",
        "sc": r"\d{4}年\d{1,2}月\d{1,2}日 (上午|下午)\d{1,2}时\d\d分",
    }
    for lang in ("en", "tc", "sc"):
        d = fetch_json(f"https://www.ha.org.hk/opendata/aed/aedwtdata2-{lang}.json")
        need(re.fullmatch(stamps[lang], d["updateTime"]), f"{lang}: updateTime {d['updateTime']!r} does not match the documented format")
        for h in d["waitTime"]:
            for col in ("t3p50", "t3p95", "t45p50", "t45p95"):
                need(ns["to_minutes"](h[col]) is not None, f"{lang}: to_minutes cannot read {h['hospName']} {col} {h[col]!r}")
            for col in ("t1wt", "t2wt"):
                need(h[col] == special[lang] or ns["to_minutes"](h[col]) is not None, f"{lang}: {h['hospName']} {col} {h[col]!r} is neither a time nor the documented special value")
            need({h["manageT1case"], h["manageT2case"]} <= flags[lang], f"{lang}: undocumented manage flag {h['manageT1case']!r}/{h['manageT2case']!r}")
    listed = skill_md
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
    stamp = latest_archive_stamp(target, "archived traffic news versions")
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


# --------------------------------------------------------------------------- traffic: journey time indicators
JTI_FEED = "https://resource.data.one.gov.hk/td/jss/Journeytimev2.xml"
JTI_LAYER = ("https://portal.csdi.gov.hk/server/rest/services/common/td_rcd_1671692669689_59165/FeatureServer/0/query"
             "?where=1%3D1&outFields=*&outSR=4326&f=json")
JTI_TAGS = ["LOCATION_ID", "DESTINATION_ID", "CAPTURE_DATE", "JOURNEY_TYPE", "JOURNEY_DATA", "COLOUR_ID", "JOURNEY_DESC"]
# JOURNEY_DATA -> JOURNEY_DESC when JOURNEY_TYPE is 2, from the data specification
JTI_STATES = {"1": "Traffic Congestion", "3": "Tunnel Closed", "4": "Blank", "-1": ""}


def jti_sign_table() -> dict[str, dict]:
    """Sign ID -> name, position and destination codes, read from the generated reference table."""
    text = (ROOT / "hk-traffic" / "references" / "journey-time-signs.md").read_text(encoding="utf-8")
    signs = {}
    for line in text.split("## Signs", 1)[-1].splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and re.fullmatch(r"`[A-Z]+\d+`", cells[0]):
            signs[cells[0].strip("`")] = {"en": cells[1], "lat": cells[3], "lon": cells[4], "destinations": set(re.findall(r"`(\w+)`", cells[5]))}
    need(len(signs) > 20, f"only parsed {len(signs)} signs from hk-traffic/references/journey-time-signs.md")
    return signs


@check("hk-traffic", "journey time indicators")
def _():
    skill = (ROOT / "hk-traffic" / "SKILL.md").read_text(encoding="utf-8")
    table = jti_sign_table()
    body = fetch_text(JTI_FEED)
    need(re.search(r"<jtis_journey_list[^>]*\sxmlns=", body), "root is no longer <jtis_journey_list> with a default namespace")
    rows = xml_items(body, "jtis_journey_time")
    need(40 <= len(rows) < 100 and len(body) < 100_000, f"{len(rows)} rows in {len(body)} bytes; hk-traffic says under 100 rows, about 27 KB")
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).replace(tzinfo=None)
    times, destinations = 0, set()
    for row in rows:
        v = {t: xml_value(row, t) for t in JTI_TAGS}
        need(None not in v.values(), f"row has no {[t for t in JTI_TAGS if v[t] is None]}")
        where = f"{v['LOCATION_ID']} to {v['DESTINATION_ID']}"
        need(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", v["CAPTURE_DATE"]), f"CAPTURE_DATE format: {v['CAPTURE_DATE']}")
        age = now - dt.datetime.fromisoformat(v["CAPTURE_DATE"])
        need(dt.timedelta(minutes=-10) < age < dt.timedelta(days=1), f"CAPTURE_DATE {v['CAPTURE_DATE']} is not Hong Kong time within the last day")
        if v["JOURNEY_TYPE"] == "1":
            need(re.fullmatch(r"[1-9]\d{0,2}", v["JOURNEY_DATA"]) and int(v["JOURNEY_DATA"]) <= 180, f"{where}: minutes {v['JOURNEY_DATA']!r}")
            need(v["COLOUR_ID"] in ("1", "2", "3"), f"{where}: undocumented COLOUR_ID {v['COLOUR_ID']!r} on a journey time")
            need(v["JOURNEY_DESC"] == "", f"{where}: JOURNEY_DESC {v['JOURNEY_DESC']!r} on a journey time")
            times += 1
        else:
            need(v["JOURNEY_TYPE"] == "2", f"{where}: undocumented JOURNEY_TYPE {v['JOURNEY_TYPE']!r}")
            need(v["JOURNEY_DATA"] in JTI_STATES, f"{where}: undocumented JOURNEY_DATA {v['JOURNEY_DATA']!r} with JOURNEY_TYPE 2")
            need(v["JOURNEY_DESC"] == JTI_STATES[v["JOURNEY_DATA"]], f"{where}: JOURNEY_DESC {v['JOURNEY_DESC']!r} for state {v['JOURNEY_DATA']}")
            need(v["COLOUR_ID"] in ("1", "2", "3", "-1"), f"{where}: undocumented COLOUR_ID {v['COLOUR_ID']!r}")
        need(f"`{v['DESTINATION_ID']}`" in skill, f"destination {v['DESTINATION_ID']} is not listed in hk-traffic/SKILL.md")
        need(v["LOCATION_ID"] in table, f"sign {v['LOCATION_ID']} is not in the sign table (run scripts/gen_journey_time.py)")
        need(v["DESTINATION_ID"] in table[v["LOCATION_ID"]]["destinations"], f"{where} is not in the sign table (run scripts/gen_journey_time.py)")
        destinations.add(v["DESTINATION_ID"])
    need(times, "no row carries a journey time")
    need({"CH", "EH", "WH"} <= destinations, f"a harbour crossing is missing from the feed: {sorted(destinations)}")
    # The skill sends agents to the archive for other hours and days.
    target = urllib.parse.quote(JTI_FEED, safe="")
    stamp = latest_archive_stamp(target, "archived journey time versions")
    old = fetch_text(f"https://api.data.gov.hk/v1/historical-archive/get-file?url={target}&time={stamp}")
    need(xml_items(old, "jtis_journey_time"), "archived journey time snapshot has no <jtis_journey_time>")


@check("hk-traffic", "journey time sign table matches the CSDI layer")
def _():
    table = jti_sign_table()
    for sign, row in table.items():
        need(re.fullmatch(r"\d+\.\d{5}", row["lat"]) and re.fullmatch(r"\d+\.\d{5}", row["lon"]), f"{sign}: no position in the sign table")
        need(22.1 < float(row["lat"]) < 22.6 and 113.8 < float(row["lon"]) < 114.5, f"{sign}: position outside Hong Kong")
    layer = fetch_json(JTI_LAYER)
    need(not layer.get("exceededTransferLimit"), "the CSDI layer no longer returns every row in one call")
    names = {}
    for feature in layer.get("features") or []:
        has_keys(feature.get("attributes"), ["location_id", "location_name_en", "location_name_tc", "destination_id",
                                             "destination_name_en", "destination_name_tc"], "layer attributes")
        has_keys(feature.get("geometry"), ["x", "y"], "layer geometry")
        a, g = feature["attributes"], feature["geometry"]
        names[a["location_id"].strip()] = (a["location_name_en"].strip(), g["y"], g["x"])
    for sign, row in table.items():
        need(sign in names, f"sign {sign} is no longer in the CSDI layer")
        en, lat, lon = names[sign]
        need(en == row["en"], f"{sign}: the layer now says {en!r} (run scripts/gen_journey_time.py)")
        need(abs(lat - float(row["lat"])) < 0.0005 and abs(lon - float(row["lon"])) < 0.0005, f"{sign}: the layer moved the sign (run scripts/gen_journey_time.py)")


# --------------------------------------------------------------------------- ferry
SUNFERRY = "https://www.sunferry.com.hk/eta/"
HKKF = "https://www.hkkfeta.com/opendata/"
TD_FERRY = "https://www.td.gov.hk/datagovhk_td/ferry-tt-ft/resources/en/ferry_{}_{}_eng.csv"
TD_FERRY_CATALOGUE = "https://data.gov.hk/en-data/api/3/action/package_show?id=hk-td-wcms_8-ferry-services-tt-ft"
STAR_FERRY = "https://www.starferry.com.hk/sites/default/files/upload/open_data/csv/ferry_sf_{}_{}_eng.csv"
JSON_FERRY = "https://static.data.gov.hk/td/routes-fares-geojson/JSON_FERRY.json"
MARDEP = "https://www.mardep.gov.hk/e_files/"
FERRY_SKILL = ROOT / "hk-ferry" / "SKILL.md"
FERRY_ROUTES = ROOT / "hk-ferry" / "references" / "routes.md"
# The time-of-day pattern the hk-ferry timetable helper uses.
FERRY_TIME_RE = re.compile(r"\s*(\d{1,2})[:.]?(\d{2})?(?::\d{2})?\s*(a|p|noon)")
HK_ISO_RE = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00"
# Operators named in the Marine Department's data specification.
MARDEP_OPERATORS = {"CMS", "COTAI WATER JET", "CKS", "TJ", "TURBOJET", "S.S.H.L", "ZHUHAIHS"}


def http_status(url: str) -> tuple[int, bytes]:
    """Status and body of one GET, without retries. For documented error answers (HTTP 422, 500)
    that fetch() would report as an unreachable host."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError, OSError) as e:
        raise Unreachable(repr(e)) from e


def ferry_csv(url: str) -> tuple[list[str], list[dict[str, str]]]:
    """Header and rows of a ferry CSV, with cells stripped. One second apart: the hosts are small."""
    time.sleep(1)
    rows = list(csv.reader(io.StringIO(fetch_text(url))))
    need(len(rows) >= 2, f"{url}: no data rows")
    header = [h.strip() for h in rows[0]]
    return header, [dict(zip(header, (c.strip() for c in r))) for r in rows[1:] if any(c.strip() for c in r)]


def ferry_day_label_ok(label: str) -> bool:
    """True when the day type rule in hk-ferry can place this Service Date label."""
    s = label.lower()
    return any(word in s for word in ("daily", "mon", "sat", "sun"))


@check("hk-ferry", "Sun Ferry ETA for every listed route code")
def _():
    codes = re.findall(r"^\| `([A-Z]{4})` \| .* → ", FERRY_SKILL.read_text(encoding="utf-8"), flags=re.M)
    need(len(codes) == 8, f"expected 8 Sun Ferry route codes in the skill table, found {codes}")
    for code in codes:
        time.sleep(1)
        d = fetch_json(SUNFERRY + f"?route={code}")
        has_keys(d, ["type", "version", "generated_timestamp", "data"], code)
        need(d["type"] == "ETA", f"{code}: type is {d['type']!r}")
        need(re.fullmatch(HK_ISO_RE, d["generated_timestamp"]), f"{code}: generated_timestamp {d['generated_timestamp']!r}")
        need(isinstance(d["data"], list) and len(d["data"]) <= 8, f"{code}: data is not a short list")
        for item in d["data"]:  # may be empty; vesselcode is optional
            has_keys(item, ["routecode", "route_en", "route_tc", "route_sc", "depart_time", "eta", "lat", "lng",
                            "rmk_en", "rmk_tc", "rmk_sc", "date_timestamp"], f"{code} item")
            need(item["routecode"] in (code, code + "H"), f"{code}: undocumented routecode {item['routecode']!r}")
            need(re.fullmatch(r"\d\d:\d\d", item["depart_time"] or ""), f"{code}: depart_time {item['depart_time']!r}")
            need(item["eta"] is None or re.fullmatch(r"\d\d:\d\d", item["eta"]), f"{code}: eta {item['eta']!r}")
            need((item["lat"] is None) == (item["lng"] is None), f"{code}: only one of lat/lng is set")
            if item["lat"] is not None:
                need(isinstance(item["lat"], str) and 22.0 < float(item["lat"]) < 22.7 and 113.7 < float(item["lng"]) < 114.6,
                     f"{code}: position {item['lat']!r}, {item['lng']!r}")
    time.sleep(1)
    status, body = http_status(SUNFERRY + "?route=CECCH")
    need(status in (422, 500) and b"Invalid route code" in body, f"an H code as input: HTTP {status} {body[:80]!r}")


@check("hk-ferry", "Sun Ferry timetable and fare CSVs")
def _():
    fare_headers = {
        "central_cheungchau": ["Passenger", "Service Date", "Ferry Type", "Fare (HK$)", "Remark"],
        "central_muiwo": ["Passenger", "Service Date", "Ferry Type", "Fare (HK$)", "Remark"],
        "interislands": ["Route", "Passenger", "Fare (HK$)", "Remark"],
        "northpoint_hunghom": ["Passenger", "Service Date", "Fare", "Remark"],
        "northpoint_kowlooncity": ["Passenger", "Service Date", "Fare", "Remark"],
    }
    for key, fare_header in fare_headers.items():
        header, rows = ferry_csv(SUNFERRY + f"timetable/SunFerry_{key}_timetable_eng.csv")
        # The Mui Wo file was replaced on 11 Dec 2026: last column "remarks", 24-hour times that keep the a.m./p.m. suffix.
        need(header[:3] == ["Direction", "Service Date", "Service Hour"] and header[3:] in (["Remark"], ["remarks"]), f"{key} timetable header {header}")
        need(len(rows) >= 20, f"{key}: only {len(rows)} sailings")
        for r in rows:
            need(" to " in r["Direction"], f"{key}: direction {r['Direction']!r}")
            need(ferry_day_label_ok(r["Service Date"]), f"{key}: day type {r['Service Date']!r} is not covered by the skill's rule")
            m = FERRY_TIME_RE.match(r["Service Hour"].lower())
            need(m, f"{key}: time {r['Service Hour']!r}")
            # A 24-hour figure is read correctly by the helper only while its suffix agrees with it (16:00 p.m., not 16:00 a.m.).
            need(int(m[1]) <= 12 or (int(m[1]) < 24 and m[3] == "p"), f"{key}: time {r['Service Hour']!r} is not read by the skill's helper")
            need(re.fullmatch(r"\d?", r[header[3]]), f"{key}: remark {r[header[3]]!r}")
        if key == "central_cheungchau":
            need({r["Direction"] for r in rows} == {"Central to Cheung Chau", "Cheung Chau to Central"}, "Cheung Chau directions changed")
        if key in ("central_muiwo", "northpoint_kowlooncity"):
            continue  # same fare layout as the file before it: spare the host two calls
        header, rows = ferry_csv(SUNFERRY + f"faretable/SunFerry_{key}_faretable_eng.csv")
        need(header == fare_header, f"{key} fare header {header}")
        fare_col = header[-2]
        adult = [r for r in rows if "Adult" in r["Passenger"] and r["Passenger"].startswith("Single Journey")]
        need(adult, f"{key}: no adult single fare row")
        for r in rows:
            need(re.fullmatch(r"\d+(\.\d+)?|Free", r[fare_col]), f"{key}: fare {r[fare_col]!r}")
        for r in adult:
            need(0 < float(r[fare_col]) < 200, f"{key}: adult fare {r[fare_col]!r}")
        if "Ferry Type" in header:
            types = {r["Ferry Type"] for r in rows}
            need("Fast Ferry Service" in types, f"{key}: ferry types {sorted(types)}")


@check("hk-ferry", "HKKF routes, piers and ETA")
def _():
    d = fetch_json(HKKF + "route/")
    has_keys(d, ["type", "version", "generated_timestamp", "data"], "route")
    need(d["type"] == "Route" and re.fullmatch(HK_ISO_RE, d["generated_timestamp"]), "route envelope changed")
    routes = {r["route_id"]: r for r in d["data"]}
    need(sorted(routes) == [1, 2, 3, 4], f"route ids {sorted(routes)}")
    for r in routes.values():
        has_keys(r, ["route_name_en", "route_name_tc", "route_name_sc", "origin_en", "origin_tc", "destination_en", "destination_tc"], "route")
    need([routes[i]["destination_en"] for i in (1, 2, 3, 4)] == ["Sok Kwu Wan", "Yung Shue Wan", "Peng Chau", "Hei Ling Chau"],
         "route ids no longer mean what the skill table says")
    piers = {}
    for pier_id in range(1, 7):
        time.sleep(1)
        p = fetch_json(HKKF + f"pier/{pier_id}")
        need(p.get("type") == "Pier" and isinstance(p.get("data"), dict), f"pier/{pier_id}: {str(p)[:80]}")
        has_keys(p["data"], ["pier_id", "name_en", "name_tc", "name_sc", "lat", "long"], f"pier/{pier_id}")
        need(22.1 < p["data"]["lat"] < 22.4 and 113.9 < p["data"]["long"] < 114.3, f"pier/{pier_id} position")
        piers[pier_id] = p["data"]["name_en"]
    for pier_id, word in ((1, "Central Pier 4"), (2, "Central Pier 6"), (3, "Yung Shue Wan"), (4, "Peng Chau"), (5, "Sok Kwu Wan"), (6, "Hei Ling Chau")):
        need(word in piers[pier_id], f"pier/{pier_id} is {piers[pier_id]!r}, the skill says {word}")
    for route_id in (1, 2, 3, 4):
        for direction in ("outbound", "inbound"):
            time.sleep(1)
            e = fetch_json(HKKF + f"eta/{route_id}/{direction}")
            has_keys(e, ["type", "version", "generated_timestamp", "data"], "eta")
            need(e["type"] == "ETA" and isinstance(e["data"], list), "eta envelope changed")
            for item in e["data"]:  # usually empty: only ferries under way are listed
                has_keys(item, ["route_id", "direction", "date", "session_time", "ETA"], "eta item")
                need(item["route_id"] == route_id and item["direction"] == direction, "eta item does not echo the request")
                need(re.fullmatch(r"\d{4}-\d\d-\d\d", item["date"]) and re.fullmatch(r"\d\d:\d\d:\d\d", item["session_time"]),
                     f"eta date/session_time: {item}")
                need(re.fullmatch(HK_ISO_RE, item["ETA"]), f"ETA format: {item['ETA']!r}")
    for bad in ("eta/1/north", "eta/9/outbound", "pier/7", "fare_table/9"):
        time.sleep(1)
        status, body = http_status(HKKF + bad)
        need(status == 422 and b"incorrect parameter" in body.lower(), f"{bad}: HTTP {status} {body[:80]!r}")


@check("hk-ferry", "HKKF timetable and fare CSVs")
def _():
    tt_header = ["route id/航綫", "direction/方向", "origin_en", "出發碼頭", "出发码头", "destination_en", "目的地碼頭", "目的地码头",
                 "remarks_en", "附註", "附注", "Monday to Saturday/星期一至星期六", "Sunday and Public Holidays/星期日及公眾假期"]
    for route_id, direction in ((1, "inbound"), (2, "outbound"), (2, "inbound"), (3, "outbound"), (4, "outbound")):
        time.sleep(1)
        body = fetch(HKKF + f"time_table/{route_id}/{direction}")
        need(body.startswith(b"\xef\xbb\xbf"), "timetable no longer starts with a byte order mark")
        rows = list(csv.reader(io.StringIO(body.decode("utf-8-sig"))))
        need(len(rows) == 2 and rows[0] == tt_header, f"time_table/{route_id}/{direction}: {len(rows)} rows, header {rows[0]}")
        row = dict(zip(tt_header, rows[1]))
        need(row["route id/航綫"] == str(route_id) and row["direction/方向"] == direction, "timetable row does not echo the request")
        legend = re.findall(r">([^<>]+)<", row["remarks_en"].replace("&nbsp;", " ")) or [row["remarks_en"]]
        need(any("^" in s for s in legend), f"route {route_id}: no '^' last sailing entry in the legend {legend}")
        for col in tt_header[-2:]:
            items = re.findall(r"'([^']+)'", row[col])
            need(len(items) >= 5 and row[col].startswith("["), f"route {route_id} {col}: {row[col][:60]!r}")
            for item in items:
                need(re.search(r"\d\d:\d\d", item), f"route {route_id}: no HH:MM in {item!r}")
            need(sum("^" in item for item in items) == 1, f"route {route_id} {col}: expected one '^' last sailing")
    for route_id in (2, 4):
        header, rows = ferry_csv(HKKF + f"fare_table/{route_id}")
        need(header == ["type/票種", "Monday to Saturday/星期一至星期六", "Sunday and Public Holidays/星期日及公眾假期"], f"fare header {header}")
        kinds = [r["type/票種"].split("/")[0] for r in rows]
        need(kinds[:4] == ["month_ticket", "student_month_ticket", "multi-ride_ticket", "adult"], f"fare rows {kinds}")
        for r in rows:
            for col in header[1:]:
                if col in r:  # ticket rows have one price only
                    need(re.fullmatch(r"\d+(\.\d+)?|Free 免費|--", r[col]), f"fare_table/{route_id}: value {r[col]!r}")
        adult = rows[3]
        need(0 < float(adult[header[1]]) <= float(adult[header[2]]) < 200, f"adult fares {adult}")


@check("hk-ferry", "Transport Department ferry files and the generated key table")
def _():
    reference = FERRY_ROUTES.read_text(encoding="utf-8")
    listed = set(re.findall(r"^\| `([A-Za-z_]+)` \|", reference, flags=re.M))
    catalogue = fetch_json(TD_FERRY_CATALOGUE)["result"]["resources"]
    live = set()
    for res in catalogue:
        m = re.search(r"/en/ferry_(.+)_(?:timetable|faretable)_eng\.csv$", res.get("url", ""))
        if m:
            live.add(m.group(1))
    need(len(live) >= 15, f"catalogue lists only {len(live)} ferry services")
    need(live == listed, f"references/routes.md is out of date (run scripts/gen_ferry_routes.py): "
                         f"missing {sorted(live - listed)}, gone {sorted(listed - live)}")
    skill = FERRY_SKILL.read_text(encoding="utf-8")
    for key in ("central_cc", "central_mw", "pc_mw_cmw_cc", "np_hh", "np_klnc", "central_skw", "central_ysw", "central_pc",
                "central_db", "mawan_c", "tm_tc_slw_to", "abd_ysw", "swh_skt", "c_hh", "np_ktak", "WaterTaxi"):
        need(f"`{key}`" in skill and key in live, f"file key {key} named in the skill is not in the catalogue")
    # The remark legend table: | `key`[, `key`] | `1` meaning · `2` meaning |
    legends: dict[str, set[str]] = {}
    for keys, cell in re.findall(r"^\| (`[a-z_]+`(?:, `[a-z_]+`)*) \| (`\d` .*) \|$", skill, flags=re.M):
        for key in re.findall(r"`([a-z_]+)`", keys):
            legends[key] = set(re.findall(r"`(\d)`", cell))
    need(len(legends) == 8 and legends.get("central_cc") == set("123456"), f"remark legend table not found in the skill: {legends}")
    time_columns = {key: "Service Hour" for key in legends}
    time_columns.update({"central_ysw": "Timetable", "central_skw": "Timetable", "central_db": "Service Hour", "tm_tc_slw_to": "Time"})
    for key, column in time_columns.items():
        time.sleep(1)
        body = fetch(TD_FERRY.format(key, "timetable"))
        need(body.startswith(b"\xef\xbb\xbf"), f"{key}: no byte order mark")
        rows = list(csv.DictReader(io.StringIO(body.decode("utf-8-sig"))))
        need(len(rows) >= 20 and column in rows[0] and "Service Date" in rows[0], f"{key} timetable columns {list(rows[0]) if rows else rows}")
        need(("Direction" in rows[0]) or ("From" in rows[0]), f"{key}: neither Direction nor From")
        for r in rows:
            need(FERRY_TIME_RE.match(r[column].lower()), f"{key}: time {r[column]!r} is not read by the skill's helper")
            need(ferry_day_label_ok(r["Service Date"]), f"{key}: day type {r['Service Date']!r} is not covered by the skill's rule")
            remark = r.get("Remark", r.get("Remarks", "")).strip()
            need(re.fullmatch(r"(\d(\.0)?(,\d)*)?", remark), f"{key}: remark {remark!r}")
            if key in legends:
                need(set(re.findall(r"\d", remark.replace(".0", ""))) <= legends[key], f"{key}: remark {remark!r} is not in the skill's legend table")
    header, rows = ferry_csv(TD_FERRY.format("central_db", "faretable"))
    need(header == ["Passenger", "Service Date", "Ferry Type", "Fare (HK$)", "Fare (points)", "Remark"], f"Discovery Bay fare header {header}")
    need(any("Adult" in r["Passenger"] and re.fullmatch(r"\d+(\.\d+)?", r["Fare (HK$)"]) for r in rows), "no adult HK$ fare for Discovery Bay")
    header, rows = ferry_csv(TD_FERRY.format("central_ysw", "faretable"))
    need(header == ["Passenger", "Service Date", "Fare (HK$)", "Remark"], f"Yung Shue Wan fare header {header}")
    need(any("10 trips" in r["Passenger"] for r in rows), "the 10-trip multi-ride ticket is no longer in TD's Yung Shue Wan fare file")


@check("hk-ferry", "Star Ferry timetable and fare CSVs")
def _():
    for route in ("central_tsimshatsui", "wanchai_tsimshatsui"):
        time.sleep(1)
        body = fetch(STAR_FERRY.format(route, "timetable"))  # answers with a redirect; urllib follows it
        need(body.startswith(b"\xef\xbb\xbf"), f"{route}: no byte order mark")
        rows = list(csv.reader(io.StringIO(body.decode("utf-8-sig"))))
        start = [i for i, r in enumerate(rows) if r and r[0].strip() == "Direction"]
        need(len(start) == 1 and start[0] >= 3, f"{route}: no preamble followed by a Direction header row")
        header = [re.sub(r"\s+", " ", c).strip() for c in rows[start[0]]]
        need(header == ["Direction", "Service Date", "Service Hour", "Frequency (minutes)"], f"{route} header {header}")
        need(any(r and r[0].startswith("Operator") for r in rows[:start[0]]), f"{route}: no Operator row in the preamble")
        data = [r for r in rows[start[0] + 1:] if any(c.strip() for c in r)]
        need(len(data) >= 8, f"{route}: only {len(data)} frequency rows")
        for r in data:
            need(" to " in r[0] and re.search(r"mon|sat|sun", r[1].lower()), f"{route}: row {r}")
            need(re.fullmatch(r"\d{1,2}:\d\d[ap]m-\d{1,2}:\d\d[ap]m", r[2].strip()), f"{route}: service hour {r[2]!r}")
            need(re.fullmatch(r"\d+( ?-- ?\d+)?", r[3].strip()), f"{route}: frequency {r[3]!r}")
        time.sleep(1)
        rows = list(csv.reader(io.StringIO(fetch_text(STAR_FERRY.format(route, "faretable")))))
        start = [i for i, r in enumerate(rows) if r and r[0].strip() == "Passenger"]
        need(len(start) == 1, f"{route}: no Passenger header row in the fare file")
        header = [re.sub(r"\s+", " ", c).strip() for c in rows[start[0]]]
        need(len(header) == (6 if route.startswith("central") else 4) and all("Fare(HK$)" in c for c in header[1:-1]),
             f"{route} fare header {header}")
        adult = rows[start[0] + 1]
        need(adult[0].strip() == "Adult" and all(0 < float(c) < 50 for c in adult[1:-1]), f"{route}: adult row {adult}")


@check("hk-ferry", "JSON_FERRY.json and the generated route table")
def _():
    body = fetch(JSON_FERRY)
    need(body.startswith(b"\xef\xbb\xbf"), "no byte order mark")
    d = json.loads(body.decode("utf-8-sig"))
    need(d.get("type") == "FeatureCollection" and len(d.get("features", [])) >= 100, "not a FeatureCollection of at least 100 features")
    reference = FERRY_ROUTES.read_text(encoding="utf-8")
    listed = {int(x) for x in re.findall(r"^\| (\d{4,8}) \|", reference, flags=re.M)}
    live = set()
    for f in d["features"]:
        p = f["properties"]
        has_keys(p, ["routeId", "companyCode", "district", "routeNameC", "routeNameE", "serviceMode", "specialType", "journeyTime",
                     "locStartNameE", "locEndNameE", "hyperlinkE", "fullFare", "lastUpdateDate", "routeSeq", "stopSeq", "stopId",
                     "stopPickDrop", "stopNameC", "stopNameE"], "ferry feature")
        need(f["geometry"]["type"] == "Point", "geometry is not a Point")
        lng, lat = f["geometry"]["coordinates"]
        need(22.1 < lat < 22.6 and 113.8 < lng < 114.5, f"coordinates are not [longitude, latitude] in Hong Kong: {lng}, {lat}")
        need(p["district"] in ("OUTLYING", "INNER", "KAITO"), f"undocumented district {p['district']!r}")
        need(p["serviceMode"] in ("A", "N", "NT", "R", "T"), f"undocumented serviceMode {p['serviceMode']!r}")
        need(p["specialType"] in (0, 1, 2, 3) and p["stopPickDrop"] in (1, 2, 3) and p["routeSeq"] in (1, 2), f"code values: {p}")
        need(isinstance(p["fullFare"], (int, float)) and isinstance(p["journeyTime"], int), "fullFare or journeyTime type")
        live.add(p["routeId"])
    need(live == listed, f"references/routes.md is out of date (run scripts/gen_ferry_routes.py): "
                         f"missing {sorted(live - listed)}, gone {sorted(listed - live)}")
    names = " ".join(f["properties"]["stopNameE"] for f in d["features"])
    for pier in ("Central Pier No. 5", "Central Pier No. 4", "Central Pier No. 6"):
        need(pier in names, f"{pier} is no longer named in the file")


@check("hk-ferry", "cross-boundary ferry arrival and departure boards")
def _():
    skill = FERRY_SKILL.read_text(encoding="utf-8")
    for name, header, done in (("en/opendata/arrival_en", "Arrival Time|Origin|Operator|Terminal|Berth|Status", "ARRIVED"),
                               ("en/opendata/depart_en", "Departure Time|Destination|Operator|Terminal|Berth|Status", "DEPARTED")):
        time.sleep(1)
        body = fetch(MARDEP + name + ".csv")
        need(body.startswith(b"\xef\xbb\xbf"), f"{name}: no byte order mark")
        lines = body.decode("utf-8-sig").splitlines()
        need(lines and lines[0] == header, f"{name}: header {lines[:1]}")
        for line in lines[1:]:  # a rolling board: the number of rows varies through the day
            cells = line.split("|")
            need(len(cells) == 6, f"{name}: expected 6 pipe-delimited cells: {line!r}")
            when, place, operator, terminal, berth, status = cells
            need(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", when), f"{name}: time {when!r}")
            need(place and place == place.upper(), f"{name}: place {place!r}")
            need(operator in MARDEP_OPERATORS and f"`{operator}`" in skill, f"{name}: operator {operator!r} is not explained in the skill")
            need(terminal in ("CFT", "MFT"), f"{name}: terminal {terminal!r}")
            need(re.fullmatch(r"\d{1,2}|P1", berth), f"{name}: berth {berth!r}")
            need(status in ("", done, "DELAYED", "CANCELLED"), f"{name}: undocumented status {status!r}")
    time.sleep(1)
    tc = fetch_text(MARDEP + "hk/opendata/arrival_tc.csv").splitlines()
    need(tc and tc[0] == "抵達時間|出發地|營運公司|碼頭|泊位|現況", f"arrival_tc header {tc[:1]}")
    for line in tc[1:]:
        cells = line.split("|")
        need(len(cells) == 6 and cells[3] in ("中港碼頭", "港澳碼頭"), f"arrival_tc row {line!r}")
        need(cells[5] in ("", "已抵達", "延遲", "已取消"), f"arrival_tc status {cells[5]!r}")


# --------------------------------------------------------------------------- hospital: specialist outpatient
SOP = "https://www.ha.org.hk/opendata/sop/sop-waiting-time-{}.json"
SOP_KEYS = ["date_id_from", "date_id_to", "cluster", "specialty", "Category", "Description", "Value"]
# Permissible values from the Hospital Authority's data specification.
SOP_CLUSTERS = {"Hong Kong East Cluster", "Hong Kong West Cluster", "Kowloon Central Cluster", "Kowloon East Cluster",
                "Kowloon West Cluster", "New Territories East Cluster", "New Territories West Cluster", "Overall (HA)"}
SOP_SPECIALTIES = {"Ear, Nose, Throat", "Eye", "Gynaecology", "Medicine", "Orthopaedics & Traumatology", "Paediatrics",
                   "Psychiatry", "Surgery"}
SOP_WAIT = "Median Waiting Time for New Case Booking for Specialist Out-patient Services"
SOP_LONGEST = "The Longest Waiting Time for New Case Booking for Specialist Out-patient Services"
SOP_WEEKS = r"Less than 1 week|1 week|\d+ weeks"
# (Category, Description) -> format of Value. The first four exist per cluster, the rest for "Overall (HA)" only.
SOP_MEASURES = {
    ("Urgent Case - Median", SOP_WAIT): SOP_WEEKS,
    ("Semi-urgent Case - Median", SOP_WAIT): SOP_WEEKS,
    ("Stable Case - Median", SOP_WAIT): SOP_WEEKS,
    ("Stable Case - The Longest", SOP_LONGEST): SOP_WEEKS,
    ("Urgent Case", "Number of SOP New Booking Case"): r"\d{1,3}(,\d{3})*",
    ("Semi-urgent Case", "Number of SOP New Booking Case"): r"\d{1,3}(,\d{3})*",
    ("Stable Case", "Number of SOP New Booking Case"): r"\d{1,3}(,\d{3})*",
    ("Overall", "Number of SOP New Booking Case"): r"\d{1,3}(,\d{3})*",
    ("Urgent Case", "Percentage of SOP New Booking Case"): r"\d{1,3}%",
    ("Semi-urgent Case", "Percentage of SOP New Booking Case"): r"\d{1,3}%",
    ("Stable Case", "Percentage of SOP New Booking Case"): r"\d{1,3}%",
    ("Next Update Date", "Next Update Date"): r"\d{1,2} [A-Z][a-z]+ \d{4}",
}


@check("hk-hospital", "specialist outpatient waiting time")
def _():
    listed = (ROOT / "hk-hospital" / "SKILL.md").read_text(encoding="utf-8")
    rows = fetch_json(SOP.format("en"))
    need(isinstance(rows, list) and 150 <= len(rows) <= 600, "sop-waiting-time-en.json is not a list of a few hundred rows")
    for r in rows:
        need(isinstance(r, dict) and list(r) == SOP_KEYS, f"row keys changed: {list(r) if isinstance(r, dict) else r}")
        need(isinstance(r["date_id_from"], int) and isinstance(r["date_id_to"], int), "date_id_from / date_id_to are not numbers")
        need(isinstance(r["Value"], str), f"Value is not text: {r['Value']!r}")
        pattern = SOP_MEASURES.get((r["Category"], r["Description"]))
        need(pattern, f"undocumented measure {r['Category']!r} / {r['Description']!r}")
        need(re.fullmatch(pattern, r["Value"]), f"{r['Category']} / {r['Description']}: Value {r['Value']!r}")
        need(r["specialty"] in SOP_SPECIALTIES and f"`{r['specialty']}`" in listed, f"specialty {r['specialty']!r} is not in the skill")
        per_cluster = r["Description"] in (SOP_WAIT, SOP_LONGEST)
        need(per_cluster == (r["cluster"] != "Overall (HA)"), f"{r['cluster']}: unexpected measure {r['Category']!r} / {r['Description']!r}")
    periods = {(r["date_id_from"], r["date_id_to"]) for r in rows}
    need(len(periods) == 1, f"more than one reporting period in the file: {sorted(periods)}")
    start, end = (dt.datetime.strptime(str(v), "%Y%m%d").date() for v in periods.pop())
    need(363 <= (end - start).days <= 366, f"the reporting period {start} to {end} is not 12 months")
    need(dt.date(2024, 1, 1) < end <= HK_TODAY, f"reporting period ends {end}")
    dt.datetime.strptime(next(r["Value"] for r in rows if r["Category"] == "Next Update Date"), "%d %B %Y")

    # The skill tells agents to map a hospital to its cluster with the facility list, and documents
    # that Hong Kong Island does not join while this file keeps the two pre-merger clusters.
    clusters = {r["cluster"] for r in rows}
    fac = fetch_json("https://www.ha.org.hk/opendata/facility-hosp.json")
    fac_clusters = {h["cluster_eng"] for h in fac}
    need(clusters <= SOP_CLUSTERS | fac_clusters, f"undocumented cluster: {sorted(clusters - SOP_CLUSTERS - fac_clusters)}")
    missing = [c for c in clusters if f"`{c}`" not in listed]
    need(not missing, f"clusters not in hk-hospital/SKILL.md: {missing}")
    need("Overall (HA)" in clusters, "no 'Overall (HA)' rows")
    if "Hong Kong East Cluster" in clusters:
        need(fac_clusters - clusters == {"Hong Kong Island Cluster"},
             f"cluster names that do not join are no longer just Hong Kong Island: {sorted(fac_clusters - clusters)}")
        island = [h["institution_eng"] for h in fac if h["cluster_eng"] == "Hong Kong Island Cluster"]
        need(not [n for n in island if n not in listed], f"Hong Kong Island hospitals without an East/West note in the skill: {[n for n in island if n not in listed]}")
    else:
        # After the file moves to the merged cluster, every facility cluster must join by name.
        need(fac_clusters <= clusters, f"cluster names no longer join the facility list: {sorted(fac_clusters - clusters)}")
    for combo in {(r["cluster"], r["specialty"]) for r in rows if r["cluster"] != "Overall (HA)"}:
        got = sorted(r["Category"] for r in rows if (r["cluster"], r["specialty"]) == combo)
        need(got == ["Semi-urgent Case - Median", "Stable Case - Median", "Stable Case - The Longest", "Urgent Case - Median"], f"{combo}: measures {got}")

    tc = fetch_json(SOP.format("tc"))
    need(len(tc) == len(rows) and all(list(r) == SOP_KEYS for r in tc), "the Chinese file no longer mirrors the English one")
    for en, zh in zip(rows, tc):
        need(zh["cluster"] in listed and zh["specialty"] in listed, f"Chinese name not in the skill: {zh['cluster']} / {zh['specialty']}")
        if en["Description"] in (SOP_WAIT, SOP_LONGEST):
            need(re.fullmatch(r"少於 1 星期|\d+ 星期", zh["Value"]), f"Chinese waiting time format: {zh['Value']!r}")
    sc = fetch_json(SOP.format("sc"))
    need(len(sc) == len(rows) and list(sc[0]) == SOP_KEYS, "the Simplified Chinese file no longer mirrors the English one")


# --------------------------------------------------------------------------- weather: stations, lightning, rain, tides
HKO_REGIONAL = "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/"
HKO_TIDE_NOW = "https://data.weather.gov.hk/weatherAPI/hko_data/tide/ALL_{}.csv"
MD_TIDE_NOW = "https://tide1.hydro.gov.hk/hotide/OpenData/All_{}.csv"
HKO_BAD_PARAMS = "Please include valid parameters in API request"
# Station codes from the HKO API documentation, plus PT1 from the dataset page.
TIDE_CODES = ["CCH", "CLK", "CMW", "KCT", "KLW", "LOP", "MWC", "PT1", "QUB", "SPW", "TAO", "TBT", "TMW", "TPK", "WAG"]
WIND_DIRECTIONS = {"North", "Northeast", "East", "Southeast", "South", "Southwest", "West", "Northwest", "Calm", "Variable"}
# File name -> header row of the English file.
REGIONAL_HEADERS = {
    "latest_1min_temperature": ["Date time", "Automatic Weather Station", "Air Temperature(degree Celsius)"],
    "latest_since_midnight_maxmin": ["Date time", "Automatic Weather Station", "Maximum Air Temperature Since Midnight(degree Celsius)",
                                     "Minimum Air Temperature Since Midnight(degree Celsius)"],
    "latest_1min_humidity": ["Date time", "Automatic Weather Station", "Relative Humidity(percent)"],
    "latest_10min_wind": ["Date time", "Automatic Weather Station", "10-Minute Mean Wind Direction(Compass points)",
                          "10-Minute Mean Speed(km/hour)", "10-Minute Maximum Gust(km/hour)"],
    "recent10_10min_hkhi": ["Date time", "Automatic Weather Station", "10 minute mean Hong Kong Heat Index"],
    "recent10_60min_wbgt": ["Date time", "Automatic Weather Station", "60-minute mean Wet Bulb Globe Temperature (WBGT)"],
}


def csv_table(url: str) -> list[list[str]]:
    """Rows of a CSV file as lists, header first. For files whose header names cannot be used as keys."""
    rows = [r for r in csv.reader(io.StringIO(fetch_text(url))) if r]
    need(len(rows) >= 2, f"{url}: no data rows")
    return rows


def hko_stamp(value: str, where: str) -> None:
    """YYYYMMDDHHMM in Hong Kong time, from today or yesterday."""
    need(re.fullmatch(r"\d{12}", value), f"{where}: Date time is not YYYYMMDDHHMM: {value!r}")
    day = dt.datetime.strptime(value, "%Y%m%d%H%M").date()
    need(HK_TODAY - dt.timedelta(days=1) <= day <= HK_TODAY, f"{where}: reading dated {day}")


def hko_stations() -> str:
    return (ROOT / "hk-weather" / "references" / "stations.md").read_text(encoding="utf-8")


@check("hk-weather", "regional readings by station (CSV)")
def _():
    listed = hko_stations()
    number, reading = r"-?\d+(\.\d+)?", r"-?\d+(\.\d+)?|N/A"
    for name, header in REGIONAL_HEADERS.items():
        rows = csv_table(f"{HKO_REGIONAL}{name}.csv")
        need(rows[0] == header, f"{name}: header changed: {rows[0]}")
        need(len(rows) > 8, f"{name}: only {len(rows) - 1} rows")
        for r in rows[1:]:
            hko_stamp(r[0], name)
            need(f"| {r[1]} |" in listed, f"{name}: station {r[1]!r} is not in hk-weather/references/stations.md (run scripts/gen_weather_stations.py)")
            if name == "latest_since_midnight_maxmin":
                # Documented quirks: "N/A /" in a three-field row for a station with no data, "*" after an incomplete value.
                ok = (len(r) == 3 and r[2].startswith("N/A")) or (len(r) == 4 and all(re.fullmatch(rf"{number}\*?|N/A", v) for v in r[2:]))
                need(ok, f"{name}: undocumented row {r}")
            elif name == "latest_10min_wind":
                need(len(r) in (5, 6) and r[2] in WIND_DIRECTIONS | {"N/A"}, f"{name}: undocumented direction in {r}")
                need(re.fullmatch(rf"{reading}|\s*|Calm", r[3]) and re.fullmatch(reading, r[4]), f"{name}: undocumented speed or gust in {r}")
                need(r[2] != "Calm" or not re.fullmatch(number, r[3]), f"{name}: a calm row now carries a speed: {r}")
            else:
                need(len(r) == 3 and re.fullmatch(reading, r[2]), f"{name}: undocumented value in {r}")
        if name.startswith("recent10"):
            per_station: dict[str, set[str]] = {}
            for r in rows[1:]:
                per_station.setdefault(r[1], set()).add(r[0])
            need(all(2 <= len(times) <= 10 for times in per_station.values()), f"{name}: no longer up to 10 readings per station")
        else:
            need(len({r[1] for r in rows[1:]}) == len(rows) - 1, f"{name}: a station appears twice")
        zh = csv_table(f"{HKO_REGIONAL}{name}_uc.csv")
        need(len(zh) == len(rows), f"{name}_uc: {len(zh)} rows against {len(rows)} in English")
        missing = sorted({r[1] for r in zh[1:] if f"| {r[1]} |" not in listed})
        need(not missing, f"{name}_uc: Chinese station names not in the reference file: {missing}")
    need(len(csv_table(f"{HKO_REGIONAL}latest_10min_wind_sc.csv")) > 8, "the _sc wind file is short")
    for suffix, first in (("", "Date time"), ("_uc", "日期 時間"), ("_sc", "日期 时间")):
        uv = csv_table(f"{HKO_REGIONAL}latest_15min_uvindex{suffix}.csv")
        need(len(uv) == 2 and len(uv[0]) == 2 and uv[0][0] == first, f"UV file{suffix}: expected a header and one row, got {uv[:3]}")
        hko_stamp(uv[1][0], "UV file")
        need(re.fullmatch(r"\d+(\.\d+)?|N/A", uv[1][1]), f"UV value {uv[1][1]!r}")
    need(csv_table(f"{HKO_REGIONAL}latest_15min_uvindex.csv")[0][1] == "past 15-minute mean UV Index", "UV header changed")


@check("hk-weather", "lightning count and visibility")
def _():
    listed = hko_stations()
    en = fetch_json(HKO + "opendata.php?dataType=LHL&lang=en&rformat=json")
    need(en.get("fields") == ["DateTime", "Type", "Region", "lightning count"], f"LHL fields changed: {en.get('fields')}")
    rows = en.get("data")
    need(isinstance(rows, list) and 4 <= len(rows) <= 12 and all(len(r) == 4 for r in rows), f"LHL data: {rows}")
    for when, kind, region, count in rows:
        m = re.fullmatch(r"(\d{12})-(\d{12})", when)
        need(m and m.group(1)[:10] == m.group(2)[:10] and m.group(1)[10:] == "00" and m.group(2)[10:] == "59", f"LHL DateTime is not one clock hour: {when!r}")
        hko_stamp(m.group(1), "LHL")
        need(kind in ("Cloud-to-ground", "Cloud-to-cloud"), f"undocumented lightning type {kind!r}")
        need(f"| {region} |" in listed and re.fullmatch(r"\d+", count), f"LHL row not as documented: {[when, kind, region, count]}")
    need(sorted(r[2] for r in rows if r[1] == "Cloud-to-cloud") == ["Hong Kong territory"], "cloud-to-cloud is no longer given for the territory only")
    need({r[2] for r in rows if r[1] == "Cloud-to-ground"} >= {"New Territories West", "New Territories East", "Hong Kong Island and Kowloon", "Lantau", "Hong Kong territory"},
         "a cloud-to-ground region is missing")
    tc = fetch_json(HKO + "opendata.php?dataType=LHL&lang=tc&rformat=json")
    need(len(tc["data"]) == len(rows) and all(f"| {r[2]} |" in listed and f"| {r[1]} |" in listed for r in tc["data"]), "LHL Chinese regions or types are not in the reference file")
    need(HKO_BAD_PARAMS in fetch_text(HKO + "opendata.php?dataType=LHL&rformat=json"), "LHL without lang no longer returns the 'valid parameters' message")

    vis = fetch_json(HKO + "opendata.php?dataType=LTMV&lang=en&rformat=json")
    need(vis.get("fields") == ["Date time", "Automatic Weather Station", "10 minute mean visibility"], f"LTMV fields changed: {vis.get('fields')}")
    need(isinstance(vis.get("data"), list) and vis["data"] and all(len(r) == 3 for r in vis["data"]), f"LTMV data: {vis.get('data')}")
    for when, station, value in vis["data"]:
        hko_stamp(when, "LTMV")
        need(f"| {station} |" in listed, f"visibility station {station!r} is not in the reference file")
        need(re.fullmatch(r"\d+(\.\d+)? ?(km|m)|N/A", value), f"visibility value {value!r}")
    vis_tc = fetch_json(HKO + "opendata.php?dataType=LTMV&lang=tc&rformat=json")
    need(len(vis_tc["fields"]) == 3 and all(f"| {r[1]} |" in listed for r in vis_tc["data"]), "LTMV Chinese stations are not in the reference file")


@check("hk-weather", "hourly rainfall by station")
def _():
    listed = hko_stations()
    en = fetch_json(HKO + "hourlyRainfall.php?lang=en")
    has_keys(en, ["obsTime", "hourlyRainfall"], "hourlyRainfall")
    need(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:00\+08:00", en["obsTime"]), f"obsTime format: {en['obsTime']}")
    need(HK_TODAY - dt.timedelta(days=1) <= dt.date.fromisoformat(en["obsTime"][:10]) <= HK_TODAY, f"obsTime is {en['obsTime']}")
    need(isinstance(en["hourlyRainfall"], list) and len(en["hourlyRainfall"]) >= 20, "fewer than 20 rainfall stations")
    for r in en["hourlyRainfall"]:
        has_keys(r, ["automaticWeatherStation", "automaticWeatherStationID", "value", "unit"], "hourlyRainfall[]")
        need(isinstance(r["value"], str) and re.fullmatch(r"\d+|M", r["value"]), f"{r['automaticWeatherStation']}: value {r['value']!r}")
        need(r["unit"] == "mm", f"unit {r['unit']!r}")
        need(f"| `{r['automaticWeatherStationID']}` | {r['automaticWeatherStation']} |" in listed,
             f"rainfall station {r['automaticWeatherStationID']} {r['automaticWeatherStation']!r} is not in the reference file (run scripts/gen_weather_stations.py)")
    tc = fetch_json(HKO + "hourlyRainfall.php?lang=tc")
    need({r["automaticWeatherStationID"] for r in tc["hourlyRainfall"]} == {r["automaticWeatherStationID"] for r in en["hourlyRainfall"]}, "station IDs differ between languages")
    need(all(f"| {r['automaticWeatherStation']} |" in listed for r in tc["hourlyRainfall"]), "a Chinese rainfall station name is not in the reference file")


@check("hk-weather", "predicted tides (HLT / HHOT)")
def _():
    listed = (ROOT / "hk-weather" / "SKILL.md").read_text(encoding="utf-8")
    base = HKO + "opendata.php?rformat=json&dataType="
    today = f"&year={HK_TODAY.year}&month={HK_TODAY.month}&day={HK_TODAY.day}"
    pairs = ["Time", "Height(m)"] * 4  # the field names repeat; read the row by position
    for code in TIDE_CODES:
        need(f"| `{code}` |" in listed, f"tide station {code} is not in hk-weather/SKILL.md")
        d = fetch_json(f"{base}HLT&station={code}{today}")
        need(d.get("fields") == ["Month", "Date", *pairs], f"HLT fields changed: {d.get('fields')}")
        need(len(d["data"]) == 1 and len(d["data"][0]) == 10, f"HLT {code}: expected one row of 10 values, got {d['data']}")
        row = d["data"][0]
        need((int(row[0]), int(row[1])) == (HK_TODAY.month, HK_TODAY.day), f"HLT {code}: row is for {row[:2]}")
        need(row[2] != "", f"HLT {code}: no tide at all today")
        for i in range(2, 10, 2):
            ok = (row[i] == "" and row[i + 1] == "") or (re.fullmatch(r"([01]\d|2[0-3])[0-5]\d", row[i]) and re.fullmatch(r"-?\d+\.\d+", row[i + 1]))
            need(ok, f"HLT {code}: pair {row[i]!r}, {row[i + 1]!r} is neither HHMM and metres nor empty")

    year = fetch_json(f"{base}HLT&station=QUB&year={HK_TODAY.year}")["data"]
    need(len(year) in (365, 366), f"HLT year file has {len(year)} rows")
    heights = [float(r[i + 1]) for r in year for i in range(2, 10, 2) if r[i]]
    steps = [b - a for a, b in zip(heights, heights[1:])]
    need(all(a * b < 0 for a, b in zip(steps, steps[1:])), "high and low tides no longer alternate; the skill tells agents to rely on that")
    need(any(r[8] == "" for r in year), "every day has four tides; the skill documents empty pairs")
    month = fetch_json(f"{base}HLT&station=QUB&year={HK_TODAY.year}&month={HK_TODAY.month}")["data"]
    need(28 <= len(month) <= 31 and {int(r[0]) for r in month} == {HK_TODAY.month}, "the month parameter no longer returns one month")
    need(fetch_json(f"{base}HLT&station=QUB&year={HK_TODAY.year}&month=2&day=30")["data"] == [], "30 February no longer returns an empty data list")
    for bad in (f"HLT&station=XXX{today}", f"HLT&station=qub{today}", "HLT&station=QUB"):
        need(HKO_BAD_PARAMS in fetch_text(base + bad), f"{bad}: no longer answered with the 'valid parameters' message")
    need(fetch_text(HKO + f"opendata.php?dataType=HLT&station=QUB{today}").startswith("Month,Date,Time,Height(m)"), "the default format is no longer CSV")

    hours = [f"{h:02d}" for h in range(1, 25)]
    d = fetch_json(f"{base}HHOT&station=QUB{today}")
    need(d.get("fields") == ["MM", "DD", *hours], f"HHOT fields changed: {d.get('fields')}")
    need(len(d["data"]) == 1 and len(d["data"][0]) == 26 and all(re.fullmatch(r"-?\d+\.\d+", v) for v in d["data"][0][2:]), f"HHOT row: {d['data']}")
    one = fetch_json(f"{base}HHOT&station=QUB{today}&hour=18")
    need(one.get("fields") == ["MM", "DD", "18"] and one["data"][0][2] == d["data"][0][19], f"hour=18 did not return the 18:00 column: {one}")


@check("hk-weather", "latest measured tide (HKO and Marine Department)")
def _():
    listed = (ROOT / "hk-weather" / "SKILL.md").read_text(encoding="utf-8")
    for source, least in ((HKO_TIDE_NOW, 5), (MD_TIDE_NOW, 4)):
        counts = set()
        for lang in ("en", "tc", "sc"):
            rows = csv_table(source.format(lang))
            counts.add(len(rows))
            need(len(rows[0]) == 4 and len(rows) > least, f"{source.format(lang)}: header {rows[0]}, {len(rows) - 1} stations")
            if lang == "en":
                need([c.strip() for c in rows[0]] == ["Tide Station", "Date", "Time", "Height(m)"], f"header changed: {rows[0]}")
            for r in rows[1:]:
                need(len(r) == 4, f"{source.format(lang)}: row {r}")
                # Sha Kiu Tau has no prediction code, so the skill names it in the text instead of the table.
                known = f"| {r[0]} |" in listed or (r[0] in ("Sha Kiu Tau", "沙橋頭") and r[0] in listed)
                need(lang == "sc" or known, f"tide station {r[0]!r} is not in hk-weather/SKILL.md")
                need(re.fullmatch(r"\d{4}-\d\d-\d\d", r[1]) and re.fullmatch(r"\d\d:\d\d", r[2]), f"date or time format: {r}")
                need(HK_TODAY - dt.timedelta(days=1) <= dt.date.fromisoformat(r[1]) <= HK_TODAY, f"{r[0]}: reading dated {r[1]}")
                need(re.fullmatch(r"-?\d+(\.\d+)?|-{2,}", r[3]), f"{r[0]}: height {r[3]!r} is neither metres nor hyphens")
        need(len(counts) == 1, f"{source}: the three language files have different row counts")


# --------------------------------------------------------------------------- facilities: SmartPLAY
# data.smartplay.lcsd.gov.hk sits behind a firewall that blocks bursts (HTTP 405 with an HTML
# page after four calls a second apart) and its files are 3 to 11 MB with no filter. So these
# checks read only the start of a file, never retry, keep 15 seconds between the two calls,
# and report a block page as unreachable. No SmartPLAY URL is written literally in the
# markdown files, so the docs job does not call the host either.
SMARTPLAY = "https://data.smartplay.lcsd.gov.hk/rest/cms/api/v1/publ/contents/open-data/{}/file"
SMARTPLAY_SPORTS = ["badminton", "basketball", "tennis", "turf-soccer-pitch", "volleyball"]
SMARTPLAY_BLOCKED: list[str] = []
SESSION_KEYS = ["District_Name_EN", "District_Name_TC", "Venue_Name_EN", "Venue_Name_TC", "Venue_Address_EN", "Venue_Address_TC",
                "Venue_Phone_No.", "Facility_Type_Name_EN", "Facility_Type_Name_TC", "Facility_Location_Name_EN",
                "Facility_Location_Name_TC", "Available_Date", "Session_Start_Time", "Session_End_Time", "Available_Courts"]
LCSD_DISTRICTS = {"Central & Western", "Eastern", "Islands", "Kowloon City", "Kwai Tsing", "Kwun Tong", "North", "Sai Kung", "Sham Shui Po",
                  "Sha Tin", "Southern", "Tai Po", "Tsuen Wan", "Tuen Mun", "Wan Chai", "Wong Tai Sin", "Yau Tsim Mong", "Yuen Long"}  # data dictionary
PROGRAMME_KEYS = ["ACTIVITY_NO", "TC_PGM_NAME", "EN_PGM_NAME", "TC_ACT_TYPE_NAME", "EN_ACT_TYPE_NAME", "TC_DISTRICT", "EN_DISTRICT",
                  "PGM_START_DATE", "PGM_END_DATE", "TC_DAY", "EN_DAY", "PGM_START_TIME", "PGM_END_TIME", "TC_VENUE", "EN_VENUE",
                  "TC_TARGET_GRP", "EN_TARGET_GRP", "MIN_AGE", "MAX_AGE", "FEE", "QUOTA", "PLACES_LEFT", "PLACES_LEFT_REL_TMR",
                  "ENROL_METHOD", "ENROL_START_DATE", "ENROL_END_DATE", "BALLOT_START_DATE", "BALLOT_END_DATE",
                  "OPEN_ENROL_START_DATE", "OPEN_ENROL_END_DATE", "TC_NOTES", "EN_NOTES", "TC_URL", "SC_URL", "EN_URL"]
ENROL_DATES = ["ENROL_START_DATE", "ENROL_END_DATE", "BALLOT_START_DATE", "BALLOT_END_DATE", "OPEN_ENROL_START_DATE", "OPEN_ENROL_END_DATE"]


def smartplay_rows(dataset: str, limit: int = 400_000) -> list[dict]:
    """The complete records in the first `limit` bytes of a SmartPLAY file (one JSON array of objects).

    One request, no retry. A firewall page (HTTP 405, or HTML in place of JSON) is Unreachable:
    it says nothing about the documented contract.
    """
    if SMARTPLAY_BLOCKED:
        raise Unreachable(f"skipped, the host already blocked this run ({SMARTPLAY_BLOCKED[0]})")
    req = urllib.request.Request(SMARTPLAY.format(dataset), headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read(limit)
    except urllib.error.HTTPError as e:
        if e.code in (400, 404, 410):
            raise Broken(f"HTTP {e.code}") from e
        SMARTPLAY_BLOCKED.append(f"HTTP {e.code}")
        raise Unreachable(f"HTTP {e.code}") from e
    except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError, OSError) as e:
        raise Unreachable(repr(e)) from e
    text = body.decode("utf-8", "ignore").lstrip("\ufeff \r\n\t")
    if text[:1] == "<":
        SMARTPLAY_BLOCKED.append("HTML page instead of JSON")
        raise Unreachable(f"HTML page instead of JSON (firewall block?): {text[:60]!r}")
    need(text[:1] == "[", f"{dataset}: not a JSON array: {text[:60]!r}")
    rows, pos, decoder = [], 1, json.JSONDecoder()
    while True:
        while pos < len(text) and text[pos] in ", \r\n\t":
            pos += 1
        try:
            row, pos = decoder.raw_decode(text, pos)
        except ValueError:  # the cut-off record at the end of the sample, or the closing bracket
            break
        rows.append(row)
    need(len(rows) >= 100, f"{dataset}: only {len(rows)} complete records in the first {limit} bytes")
    return rows


@check("hk-facilities", "SmartPLAY session availability (start of one sport's file)")
def _():
    # One sport per run, a different one each day, so every table row in the skill gets checked within a week.
    sport = SMARTPLAY_SPORTS[HK_TODAY.toordinal() % len(SMARTPLAY_SPORTS)]
    listed = (ROOT / "hk-facilities" / "SKILL.md").read_text(encoding="utf-8")
    need(f"| `{sport}` |" in listed, f"{sport} is not in the dataset table of hk-facilities/SKILL.md")
    rows = smartplay_rows(sport)
    for r in rows:
        where = f"{sport}: {r.get('Venue_Name_EN')}"
        has_keys(r, SESSION_KEYS, where)
        need(all(isinstance(v, str) for v in r.values()), f"{where}: a value is no longer a string")
        need(r["District_Name_EN"].strip() in LCSD_DISTRICTS, f"{where}: undocumented district {r['District_Name_EN']!r}")
        need(re.search(r"[一-鿿]", r["District_Name_TC"]) and re.search(r"[一-鿿]", r["Venue_Name_TC"]), f"{where}: the _TC fields are not Chinese")
        need(f"`{r['Facility_Type_Name_EN'].strip()}`" in listed, f"{sport}: facility type {r['Facility_Type_Name_EN']!r} is not in hk-facilities/SKILL.md")
        need(re.fullmatch(r"\d{4}-\d\d-\d\d", r["Available_Date"]), f"{where}: Available_Date {r['Available_Date']!r}")
        ahead = (dt.date.fromisoformat(r["Available_Date"]) - HK_TODAY).days
        need(-1 <= ahead <= 8, f"{where}: Available_Date {r['Available_Date']} is outside today and the next 7 days")
        for key in ("Session_Start_Time", "Session_End_Time"):
            need(re.fullmatch(r"[0-2]\d:[0-5]\d", r[key]), f"{where}: {key} {r[key]!r} is not HH:MM")
        need(r["Session_Start_Time"] < r["Session_End_Time"], f"{where}: session {r['Session_Start_Time']}-{r['Session_End_Time']}")
        need(r["Available_Courts"].isdigit(), f"{where}: Available_Courts {r['Available_Courts']!r} is not a digit string")
        if "Venue_Latitude" in r or "Venue_Longitude" in r:  # a few venues have neither key
            need(22.1 < float(r["Venue_Latitude"]) < 22.6 and 113.8 < float(r["Venue_Longitude"]) < 114.5,
                 f"{where}: coordinates {r.get('Venue_Latitude')},{r.get('Venue_Longitude')}")
    need(len({r["Available_Date"] for r in rows}) >= 4, f"{sport}: the sample no longer mixes dates: {sorted({r['Available_Date'] for r in rows})}")
    need(any(r["Available_Courts"] == "0" for r in rows) and any(r["Available_Courts"] != "0" for r in rows),
         f"{sport}: Available_Courts is all zero or never zero in {len(rows)} records")


@check("hk-facilities", "SmartPLAY recreation programmes (start of the file)")
def _():
    time.sleep(15)  # keep well clear of the session check's call to the same host
    rows = smartplay_rows("activity-prog", 600_000)
    for r in rows:
        where = str(r.get("ACTIVITY_NO"))
        has_keys(r, PROGRAMME_KEYS, where)
        need(re.fullmatch(r"[A-Z]{1,3}\d{6,7}[A-Z]{2,3}(\d\d)?", r["ACTIVITY_NO"]), f"ACTIVITY_NO format: {r['ACTIVITY_NO']!r}")
        for key in ("MIN_AGE", "MAX_AGE", "FEE", "QUOTA", "PLACES_LEFT", "PLACES_LEFT_REL_TMR"):
            need(isinstance(r[key], (int, float)) and not isinstance(r[key], bool) and r[key] >= 0, f"{where}: {key} is {r[key]!r}, not a number")
        need(r["PLACES_LEFT"] <= r["QUOTA"], f"{where}: PLACES_LEFT {r['PLACES_LEFT']} above QUOTA {r['QUOTA']}")
        need(r["ENROL_METHOD"] in ("BALLOT", "FCFS", "WALKIN"), f"{where}: undocumented ENROL_METHOD {r['ENROL_METHOD']!r}")
        for key in ("PGM_START_DATE", "PGM_END_DATE"):
            need(isinstance(r[key], str) and re.fullmatch(r"\d{4}-\d\d-\d\d", r[key]), f"{where}: {key} is {r[key]!r}")
        for key in ("PGM_START_TIME", "PGM_END_TIME"):
            need(isinstance(r[key], str) and re.fullmatch(r"[0-2]\d:[0-5]\d", r[key]), f"{where}: {key} is {r[key]!r}")
        for key in ENROL_DATES:
            need(r[key] is None or re.fullmatch(r"\d{4}-\d\d-\d\d", r[key]), f"{where}: {key} is {r[key]!r}")
        filled = [key for key in ENROL_DATES if r[key] is not None]
        if r["ENROL_METHOD"] == "WALKIN":
            need(not filled, f"{where}: a WALKIN row has enrolment dates {filled}")
        elif r["ENROL_METHOD"] == "FCFS":
            need(filled == ENROL_DATES[:2], f"{where}: an FCFS row has {filled}, expected only the two ENROL_ dates")
        else:
            need(filled[:5] == ENROL_DATES[:5], f"{where}: a BALLOT row has only {filled}")
        for key in ("TC_NOTES", "EN_NOTES"):
            need(r[key] is None or (isinstance(r[key], list) and all(n is None or isinstance(n, str) for n in r[key])), f"{where}: {key} is neither null nor a list of strings and nulls")
        for key, lang in (("TC_URL", "tc"), ("SC_URL", "sc"), ("EN_URL", "en")):
            need(r[key] == f"https://www.smartplay.lcsd.gov.hk/programme/detail?activityNo={r['ACTIVITY_NO']}&&lang={lang}", f"{where}: {key} is {r[key]!r}")
        need(re.search(r"[一-鿿]", r["TC_PGM_NAME"] + r["TC_VENUE"] + r["TC_DISTRICT"]), f"{where}: the TC_ fields are not Chinese")
    need({r["ENROL_METHOD"] for r in rows} >= {"BALLOT", "WALKIN"}, f"enrolment methods in the sample: {sorted({r['ENROL_METHOD'] for r in rows})}")
    need(any(r["EN_DISTRICT"] in LCSD_DISTRICTS for r in rows), "EN_DISTRICT no longer holds district names such as 'Kwai Tsing'")


# --------------------------------------------------------------------------- events
LCSD_EVENT = "https://www.lcsd.gov.hk/datagovhk/event/{}.xml"
EVENT_TAGS = ["titlec", "titlee", "cat1", "cat2", "predateC", "predateE", "progtimec", "progtimee", "venueid", "agelimitc", "agelimite",
              "pricec", "pricee", "descc", "desce", "urlc", "urle", "tagenturlc", "tagenturle", "remarkc", "remarke", "enquiry", "fax",
              "email", "saledate", "interbook", "presenterorgc", "presenterorge", "prog_image", "detail_image1", "detail_image2",
              "detail_image3", "detail_image4", "detail_image5", "video_link", "video2_link", "submitdate"]
URBTIX = "https://fs-open-1304240968.cos.ap-hongkong.myqcloud.com/prod/gprd/URBTIX_eventBatch_{:%Y%m%d}.xml"


@check("hk-events", "LCSD cultural programmes: events, dates and venues")
def _():
    listed = (ROOT / "hk-events" / "SKILL.md").read_text(encoding="utf-8")
    venues = dict(re.findall(r'<venue id="(\d+)">(.*?)</venue>', fetch_text(LCSD_EVENT.format("venues")), flags=re.S))
    need(len(venues) >= 10, f"venues.xml: only {len(venues)} venues")
    with_position = 0
    for vid, chunk in venues.items():
        need(xml_value(chunk, "venuee") and xml_value(chunk, "venuec"), f"venue {vid}: venuee or venuec is missing")
        lat, lon = xml_value(chunk, "latitude"), xml_value(chunk, "longitude")
        need(lat is not None and lon is not None, f"venue {vid}: latitude or longitude element is missing")
        if lat or lon:
            need(22.1 < float(lat) < 22.6 and 113.8 < float(lon) < 114.5, f"venue {vid}: coordinates {lat},{lon}")
            with_position += 1
    need(with_position, "venues.xml: no venue has coordinates any more")

    events = re.findall(r'<event id="(\d+)">(.*?)</event>', fetch_text(LCSD_EVENT.format("events")), flags=re.S)
    need(len(events) >= 50, f"events.xml: only {len(events)} events")
    need(len({eid for eid, _ in events}) == len(events), "events.xml: event ids are no longer unique")
    for eid, chunk in events:
        fields = {tag: xml_value(chunk, tag) for tag in EVENT_TAGS}
        missing = [tag for tag, value in fields.items() if value is None]
        need(not missing, f"event {eid}: missing elements {missing}")
        need(fields["titlee"] or fields["titlec"], f"event {eid}: no title")
        need(fields["predateE"] or fields["predateC"], f"event {eid}: no predateE / predateC text")
        need(re.fullmatch(r"inc\d+", fields["cat1"]) and fields["cat2"].startswith(fields["cat1"] + "sc"), f"event {eid}: categories {fields['cat1']!r} / {fields['cat2']!r}")
        need(f"`{fields['cat1']}`" in listed and f"`{fields['cat2']}`" in listed, f"event {eid}: category {fields['cat1']} / {fields['cat2']} is not in hk-events/SKILL.md")
        need(fields["venueid"] in venues, f"event {eid}: venueid {fields['venueid']!r} is not in venues.xml")
        need(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3}", fields["submitdate"]), f"event {eid}: submitdate {fields['submitdate']!r}")
        need(fields["saledate"] == "" or re.fullmatch(r"\d{4}-\d\d-\d\d 00:00:00\.000", fields["saledate"]), f"event {eid}: saledate {fields['saledate']!r}")
        need(fields["interbook"] in ("", "Y"), f"event {eid}: undocumented interbook {fields['interbook']!r}")
    need(any(xml_value(chunk, "pricee") for _, chunk in events), "no event has a pricee text any more")

    dates = dict(re.findall(r'<event id="(\d+)">(.*?)</event>', fetch_text(LCSD_EVENT.format("eventDates")), flags=re.S))
    today, current = f"{HK_TODAY:%Y%m%d}", 0
    for eid, _ in events:
        need(eid in dates, f"event {eid} has no entry in eventDates.xml")
        days = xml_items(dates[eid], "indate")
        need(days, f"event {eid}: no indate in eventDates.xml")
        days = [re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", d).strip() for d in days]
        need(all(re.fullmatch(r"\d{8}", d) for d in days), f"event {eid}: indate is not YYYYMMDD: {days[:3]}")
        need(days == sorted(days), f"event {eid}: indate values are no longer in ascending order")
        # The feed is refreshed once a day, so allow one day of lag. 2099 is the documented placeholder.
        current += any(f"{HK_TODAY - dt.timedelta(days=1):%Y%m%d}" <= d < "20990101" for d in days)
    need(current >= len(events) * 0.9, f"only {current} of {len(events)} events have a day from {today} on: the feed is stale or keeps past events")
    need("<holiday" in fetch_text(LCSD_EVENT.format("holiday")), "holiday.xml no longer has a <holiday> root element")


@check("hk-events", "URBTIX events on sale (daily file)")
def _():
    day = HK_TODAY
    try:
        body = fetch_text(URBTIX.format(day))
    except Broken:  # the day's file appears at 06:00 Hong Kong time
        day = HK_TODAY - dt.timedelta(days=1)
        body = fetch_text(URBTIX.format(day))
    need(xml_value(body, "SEND_DATE") == f"{day:%Y%m%d}" and xml_value(body, "SYSTEM") == "URBTIX", f"header: {body[:160]!r}")
    events = xml_items(body, "EVENT")
    need(len(events) >= 20 and str(len(events)) == xml_value(body, "TOTAL"), f"{len(events)} events but TOTAL is {xml_value(body, 'TOTAL')}")
    need("<![CDATA[" not in body, "the file now uses CDATA: the skill says it does not")
    codes, upcoming = set(), 0
    for ev in events:
        code = xml_value(ev, "EVENT_CODE")
        need(code, f"an event has no EVENT_CODE: {ev[:120]!r}")
        codes.add(code)
        for tag in ("ST_DATE", "ED_DATE"):
            need(re.fullmatch(r"\d{8}", xml_value(ev, tag) or ""), f"{code}: {tag} is {xml_value(ev, tag)!r}")
        need(xml_value(ev, "EVENT_EG") or xml_value(ev, "EVENT_TC"), f"{code}: no event name")
        need((xml_value(ev, "REFERENCE_LINK") or "").startswith("https://www.urbtix.hk/"), f"{code}: REFERENCE_LINK {xml_value(ev, 'REFERENCE_LINK')!r}")
        main = xml_value(ev, "MAIN_CAT")
        need(main and xml_value(main, "EG") and xml_value(main, "TC"), f"{code}: MAIN_CAT has no EG / TC names")
        need(xml_items(ev, "SUB_CAT"), f"{code}: no SUB_CAT")
        for tag in ("VENUE_CODE", "VENUE_EG", "VENUE_TC", "CITY_EG", "CITY_TC", "REGION_TC"):
            need(xml_value(ev, tag), f"{code}: {tag} is missing or empty")
        need(xml_value(ev, "REGION_EG") in ("Hong Kong Island", "Kowloon", "New Territories"), f"{code}: undocumented REGION_EG {xml_value(ev, 'REGION_EG')!r}")
        shows = xml_items(ev, "PERFORMANCE")
        need(shows, f"{code}: no PERFORMANCE")
        for show in shows:
            need((xml_value(show, "REF_NO") or "").isdigit(), f"{code}: REF_NO {xml_value(show, 'REF_NO')!r}")
            when = xml_value(show, "PERFORMANCE_DATETIME") or ""
            need(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", when), f"{code}: PERFORMANCE_DATETIME {when!r}")
            need(xml_value(show, "TITLE_EG") is not None and xml_value(show, "TITLE_TC") is not None, f"{code}: a performance has no TITLE_EG / TITLE_TC")
            need("performanceId=" in (xml_value(show, "REFERENCE_LINK") or ""), f"{code}: performance REFERENCE_LINK {xml_value(show, 'REFERENCE_LINK')!r}")
            upcoming += when[:10] >= f"{day:%Y-%m-%d}"
    need(len(codes) == len(events), "EVENT_CODE is no longer unique in the file")
    need(upcoming, "no performance on or after the file's date")


# --------------------------------------------------------------------------- amenities
FEHD_MAP = {"e": "https://www.fehd.gov.hk/english/map/fehd_map_e.xml", "c": "https://www.fehd.gov.hk/tc_chi/map/fehd_map_c.xml"}
FEHD_MAP_TAGS = ["mapID", "districtID", "map_type", "name_{}", "address_{}", "contact1", "contact2", "fax", "openHr_{}",
                 "map_coordinate", "updateDate", "remarks_{}"]
FEHD_MARKET_TAGS = ["Region_e", "Region_c", "District_e", "District_c", "Market_e", "Market_c", "Address_e", "Address_c",
                    "Business_Hours_e", "Business_Hours_c", "Coordinate", "Contact_1", "Contact_2", "Tenancy_Commodity_e",
                    "Tenancy_Commodity_c", "nos_stall"]
LAT_LON_RE = r"(2\d\.\d+),(11\d\.\d+)"  # "latitude,longitude" in one string


def fehd_code_list(body: str, block: str) -> dict[str, str]:
    """The ID -> label pairs of the <districtID_CODE> or <map_type_CODE> list inside an FEHD location file."""
    codes = dict(re.findall(r'<CODE ID="([^"]+)">(.*?)</CODE>', xml_value(body, block) or ""))
    need(codes, f"no <CODE> entries in <{block}>")
    return codes


def fehd_locations(lang: str, listed: str) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """Check one language file against the skill. Returns its facility types, districts and mapID -> map_type."""
    body = fetch_text(FEHD_MAP[lang])
    need(body.lstrip().startswith("<DATA"), f"{lang}: root element is not <DATA>")
    need(re.fullmatch(r"\d{4}-\d\d-\d\d", xml_value(body, "generation_date") or ""), f"{lang}: generation_date is not YYYY-MM-DD")
    types, districts = fehd_code_list(body, "map_type_CODE"), fehd_code_list(body, "districtID_CODE")
    for code, label in {**types, **districts}.items():
        need(f"`{code}`" in listed, f"{lang}: code {code!r} ({label}) is not listed in hk-amenities/SKILL.md")
        need(f"| {label} |" in listed, f"{lang}: label {label!r} of code {code!r} is not in hk-amenities/SKILL.md")
    rows = xml_items(body, "map")
    need(len(rows) > 800, f"{lang}: only {len(rows)} <map> records")
    by_id: dict[str, str] = {}
    for row in rows:
        missing = [t.format(lang) for t in FEHD_MAP_TAGS if not xml_value(row, t.format(lang))]
        need(not missing, f"{lang}: record {xml_value(row, 'mapID')} has no value for {missing}")
        kind, where = xml_value(row, "map_type"), f"{lang} mapID {xml_value(row, 'mapID')}"
        need(kind in types, f"{where}: map_type {kind!r} is not in the file's own map_type_CODE list")
        need(xml_value(row, "districtID") in districts, f"{where}: districtID {xml_value(row, 'districtID')!r} is not in districtID_CODE")
        m = re.fullmatch(LAT_LON_RE, xml_value(row, "map_coordinate"))
        need(m and 22.1 < float(m.group(1)) < 22.6 and 113.8 < float(m.group(2)) < 114.5, f"{where}: map_coordinate {xml_value(row, 'map_coordinate')!r}")
        need(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", xml_value(row, "updateDate")), f"{where}: updateDate {xml_value(row, 'updateDate')!r}")
        for tag in ("contact1", "contact2", "fax"):
            need(re.fullmatch(r"N/A|\d{8}", xml_value(row, tag)), f"{where}: {tag} {xml_value(row, tag)!r} is neither N/A nor 8 digits")
        by_id[xml_value(row, "mapID")] = kind
    need(len(by_id) == len(rows), f"{lang}: mapID is not unique")
    counts = {k: sum(v == k for v in by_id.values()) for k in set(by_id.values())}
    need(max(counts, key=counts.get) == "toilet", f"{lang}: public toilets are no longer the largest group: {counts}")
    return types, districts, by_id


@check("hk-amenities", "FEHD facility locations, English and Chinese")
def _():
    listed = (ROOT / "hk-amenities" / "SKILL.md").read_text(encoding="utf-8")
    types_e, districts_e, ids_e = fehd_locations("e", listed)
    types_c, districts_c, ids_c = fehd_locations("c", listed)
    need(set(types_e) == set(types_c) and set(districts_e) == set(districts_c), "the English and Chinese files no longer share one code list")
    # The skill looks up Chinese names by mapID. The Chinese file can lag (see the skill), so most, not all, must match.
    shared = [i for i in ids_e if i in ids_c]
    need(len(shared) > len(ids_e) * 0.8, f"only {len(shared)} of {len(ids_e)} English mapIDs exist in the Chinese file")
    need(sum(ids_e[i] == ids_c[i] for i in shared) > len(shared) * 0.95, "mapID no longer identifies the same facility in both files")


@check("hk-amenities", "public market information")
def _():
    body = fetch_text("https://www.fehd.gov.hk/english/pleasant_environment/tidy_market/marketInfo.xml")
    need("<MarketInfo>" in body, "root element is not <MarketInfo>")
    rows = xml_items(body, "Market")
    markets: dict[str, list[tuple]] = {}
    for row in rows:
        missing = [t for t in FEHD_MARKET_TAGS if not xml_value(row, t)]
        need(not missing, f"a <Market> row has no value for {missing}")
        name = xml_value(row, "Market_e")
        need(name == name.upper(), f"market name {name!r} is not in capitals")
        need(xml_value(row, "Region_e").replace("&amp;", "&") in ("Hong Kong & Islands", "Kowloon", "New Territories"), f"undocumented region {xml_value(row, 'Region_e')!r}")
        need(re.fullmatch(LAT_LON_RE, xml_value(row, "Coordinate")), f"{name}: Coordinate {xml_value(row, 'Coordinate')!r}")
        need(xml_value(row, "nos_stall").isdigit(), f"{name}: nos_stall {xml_value(row, 'nos_stall')!r} is not a whole number")
        fixed = tuple(xml_value(row, t) for t in ("Market_c", "Address_e", "Coordinate", "Business_Hours_e"))
        markets.setdefault(name, []).append((fixed, xml_value(row, "Tenancy_Commodity_e")))
    # One row per commodity per market, with the market's details repeated on each row.
    need(len(markets) > 50 and len(rows) > len(markets) * 3, f"{len(rows)} rows for {len(markets)} markets: no longer one row per commodity")
    for name, entries in markets.items():
        need(len({fixed for fixed, _ in entries}) == 1, f"{name}: name, address, coordinate or hours differ between its rows")
        need(len({commodity for _, commodity in entries}) == len(entries), f"{name}: a commodity is listed twice")
    need(any("Fish" in commodity for entries in markets.values() for _, commodity in entries), "no commodity contains 'Fish'; the skill's example no longer matches")


# --------------------------------------------------------------------------- hiking
AFCD_WFS = "https://portal.csdi.gov.hk/server/services/common/{}/MapServer/WFSServer?service=wfs&request="
AFCD_CLOSED = ("afcd_rcd_1742550096880_1424", "CPISDBOCLOSED_TRAIL_IN_CP_GDB")
AFCD_TRAILS = ("afcd_rcd_1665568199103_4360", "HikingTrails_HikingTrails_Ext_GDB")
CLOSED_FIELDS = ["TRAIL_ID", "TRAIL_NAME_EN", "TRAIL_NAME_TC", "LOCATION_EN", "LOCATION_TC", "STATUS_EN", "STATUS_TC",
                 "EFFECTIVE_DATE", "EXPECTED_EXPIRY_DATE", "Shape_Length"]
TRAIL_FIELDS = ["TRAIL_ID", "TRAIL_NAME_EN", "TRAIL_NAME_TC", "SECTION_NO", "MEASURE_LEN", "STARTpt_EN", "STARTpt_TC", "FINISHpt_EN",
                "FINISHpt_TC", "TYPE_EN", "TYPE_TC", "DIFFICULTY_EN", "DIFFICULTY_TC", "REGION_EN", "REGION_TC", "WEBSITE"]
TRAIL_DIFFICULTY = {"Easy": "易行", "Moderate": "普通", "Demanding": "費力", "Difficult": "難行", "Very Difficult": "非常難行", None: None}
LONG_TRAILS = {"mc": ("MACLEHOSE TRAIL", 10), "ws": ("WILSON TRAIL", 10), "lt": ("LANTAU TRAIL", 12), "hk": ("HONG KONG TRAIL", 8)}


def wfs_layer(dataset: str, layer: str, fields: list[str]) -> None:
    """The layer name and its attribute names, from the service itself. Works when the layer has no features."""
    need(f"csdi:{layer}<" in fetch_text(AFCD_WFS.format(dataset) + "GetCapabilities"), f"layer csdi:{layer} is not in GetCapabilities")
    schema = fetch_text(AFCD_WFS.format(dataset) + "DescribeFeatureType&version=2.0.0")
    missing = [f for f in fields if f'name="{f}"' not in schema]
    need(not missing, f"{layer}: DescribeFeatureType has no {missing}")


def wfs_features(dataset: str, layer: str, query: str) -> list[dict]:
    d = fetch_json(AFCD_WFS.format(dataset) + f"GetFeature&typenames=csdi:{layer}&outputFormat=geojson&{query}")
    need(isinstance(d, dict) and d.get("type") == "FeatureCollection" and isinstance(d.get("features"), list), f"{layer}: not a FeatureCollection")
    return d["features"]


@check("hk-hiking", "closed trails in country parks")
def _():
    wfs_layer(*AFCD_CLOSED, CLOSED_FIELDS)
    # An empty list is a valid answer: it means AFCD lists no closed trail.
    closed = wfs_features(*AFCD_CLOSED, "propertyName=" + ",".join(CLOSED_FIELDS))
    for feat in closed:
        p = feat["properties"]
        has_keys(p, [*CLOSED_FIELDS, "GmlID", "OBJECTID"], "closed trail")
        need("coordinates" not in feat["geometry"], "propertyName no longer leaves the line geometry out")
        need(re.fullmatch(r"[a-z]+_\d+", p["TRAIL_ID"] or ""), f"TRAIL_ID {p['TRAIL_ID']!r}")
        for field in ("TRAIL_NAME_EN", "TRAIL_NAME_TC", "LOCATION_EN", "LOCATION_TC", "STATUS_EN", "STATUS_TC"):
            need(isinstance(p[field], str) and p[field].strip(), f"{p['TRAIL_ID']}: {field} is empty")
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", p["EFFECTIVE_DATE"] or "")
        need(m and dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))), f"{p['TRAIL_ID']}: EFFECTIVE_DATE {p['EFFECTIVE_DATE']!r} is not D/M/YYYY")
        need(p["EXPECTED_EXPIRY_DATE"] is None or isinstance(p["EXPECTED_EXPIRY_DATE"], str), "EXPECTED_EXPIRY_DATE is not text")
        need(isinstance(p["Shape_Length"], (int, float)) and p["Shape_Length"] > 0, f"{p['TRAIL_ID']}: Shape_Length {p['Shape_Length']!r}")
    # bbox is latitude first. A box over all of Hong Kong keeps every closure; longitude first matches nothing.
    inside = wfs_features(*AFCD_CLOSED, "propertyName=TRAIL_ID&bbox=22.1,113.8,22.6,114.5")
    need(len(inside) == len(closed), f"bbox over Hong Kong returned {len(inside)} of {len(closed)} closures")
    need(wfs_features(*AFCD_CLOSED, "propertyName=TRAIL_ID&bbox=113.8,22.1,114.5,22.6") == [], "bbox with longitude first is no longer an empty list")
    need(rejected(AFCD_WFS.format(AFCD_CLOSED[0]) + "GetFeature&typenames=csdi:NO_SUCH_LAYER&outputFormat=geojson"), "an unknown layer name was not rejected with HTTP 400")


@check("hk-hiking", "hiking trails: length, difficulty, type, region")
def _():
    listed = (ROOT / "hk-hiking" / "SKILL.md").read_text(encoding="utf-8")
    wfs_layer(*AFCD_TRAILS, TRAIL_FIELDS)
    trails = wfs_features(*AFCD_TRAILS, "propertyName=" + ",".join(TRAIL_FIELDS))
    need(len(trails) > 100, f"only {len(trails)} trails")
    sections: dict[str, list[int]] = {}
    lengths = []
    for feat in trails:
        p = feat["properties"]
        has_keys(p, [*TRAIL_FIELDS, "GmlID", "OBJECTID"], "trail")
        need("coordinates" not in feat["geometry"], "propertyName no longer leaves the line geometry out")
        need(p["GmlID"] == f"{AFCD_TRAILS[1]}.{p['OBJECTID']}", f"GmlID {p['GmlID']!r} is not the layer name plus OBJECTID")
        tid = p["TRAIL_ID"]
        need(re.fullmatch(r"[a-z]+_\d+", tid or ""), f"TRAIL_ID {tid!r}")
        need(p["TRAIL_NAME_EN"].strip() and p["TRAIL_NAME_TC"].strip(), f"{tid}: no English or Chinese name")
        need(isinstance(p["MEASURE_LEN"], str) and p["MEASURE_LEN"].isdigit(), f"{tid}: MEASURE_LEN {p['MEASURE_LEN']!r} is not a whole number in a string")
        lengths.append(int(p["MEASURE_LEN"]))
        need(p["DIFFICULTY_EN"] in TRAIL_DIFFICULTY and TRAIL_DIFFICULTY[p["DIFFICULTY_EN"]] == p["DIFFICULTY_TC"], f"{tid}: undocumented difficulty {p['DIFFICULTY_EN']!r} / {p['DIFFICULTY_TC']!r}")
        need(f"| {p['TYPE_EN']} | {p['TYPE_TC']} |" in listed, f"{tid}: type {p['TYPE_EN']!r} / {p['TYPE_TC']!r} is not in hk-hiking/SKILL.md")
        need(f"| {p['REGION_EN']} | {p['REGION_TC']} |" in listed, f"{tid}: region {p['REGION_EN']!r} / {p['REGION_TC']!r} is not in hk-hiking/SKILL.md")
        need(p["WEBSITE"] is None or p["WEBSITE"].startswith("http"), f"{tid}: WEBSITE {p['WEBSITE']!r}")
        need(str(p["SECTION_NO"]).isdigit(), f"{tid}: SECTION_NO {p['SECTION_NO']!r}")
        need((int(p["SECTION_NO"]) > 0) == (p["TYPE_EN"] == "Long Distance Trail"), f"{tid}: SECTION_NO {p['SECTION_NO']} on a {p['TYPE_EN']}")
        sections.setdefault(tid.split("_")[0], []).append(int(p["SECTION_NO"]))
        if tid.split("_")[0] in LONG_TRAILS:
            need(p["TRAIL_NAME_EN"] == LONG_TRAILS[tid.split("_")[0]][0], f"{tid} is named {p['TRAIL_NAME_EN']!r}")
    need(len({f["properties"]["TRAIL_ID"] for f in trails}) == len(trails), "TRAIL_ID is not unique")
    capitals = sum(f["properties"]["TRAIL_NAME_EN"] == f["properties"]["TRAIL_NAME_EN"].upper() for f in trails)
    need(capitals >= 0.9 * len(trails), f"only {capitals} of {len(trails)} English names are in capitals; the skill says nearly all are")
    for prefix, (name, count) in LONG_TRAILS.items():
        need(sorted(sections.get(prefix, [])) == list(range(1, count + 1)), f"{name}: sections {sorted(sections.get(prefix, []))}, the skill says 1 to {count}")
    # The specification says kilometres, the values are metres. A median under 500 would mean that changed.
    need(sorted(lengths)[len(lengths) // 2] > 500, f"MEASURE_LEN no longer looks like metres: median {sorted(lengths)[len(lengths) // 2]}")


@check("hk-hiking", "bbox filter and the line of one trail")
def _():
    total = len(wfs_features(*AFCD_TRAILS, "propertyName=TRAIL_ID"))
    box = wfs_features(*AFCD_TRAILS, "propertyName=TRAIL_ID,MEASURE_LEN&bbox=22.38,114.14,22.40,114.16")  # Shing Mun Reservoir, as in the skill
    need(0 < len(box) < total, f"bbox returned {len(box)} of {total} trails")
    need(wfs_features(*AFCD_TRAILS, "propertyName=TRAIL_ID&bbox=114.14,22.38,114.16,22.40") == [], "bbox with longitude first is no longer an empty list")
    shortest = min(box, key=lambda f: int(f["properties"]["MEASURE_LEN"]))["properties"]  # keeps the geometry download small
    one = wfs_features(*AFCD_TRAILS, f"resourceid={shortest['GmlID']}")
    need(len(one) == 1 and one[0]["properties"]["TRAIL_ID"] == shortest["TRAIL_ID"], f"resourceid={shortest['GmlID']} returned {len(one)} features")
    geom = one[0]["geometry"]
    need(geom["type"] == "MultiLineString", f"geometry type {geom['type']!r}")
    lon, lat = first(first(geom["coordinates"], "lines"), "points")[:2]
    need(113.8 < lon < 114.5 and 22.1 < lat < 22.6, f"coordinates {lon},{lat} are not [lon, lat] in HK")
    need(isinstance(one[0]["properties"].get("Shape_Length"), (int, float)), "a full feature has no Shape_Length")


# --------------------------------------------------------------------------- CSDI Portal (nearby, recycling, schools)
CSDI_REST = "https://portal.csdi.gov.hk/server/rest/services/common/{}/FeatureServer/{}"
CSDI_WFS = "https://portal.csdi.gov.hk/server/services/common/{}/MapServer/WFSServer?service=WFS&version=2.0.0&request=GetFeature&"
CSDI_ID = r"[a-z_]+_rcd_\d+_\d+"
CSDI_NEC = "swd_rcd_1629267205235_34036"   # neighbourhood elderly centres: stored in the HK 1980 Grid
CSDI_WIFI = "dpo_rcd_1629267205215_74392"  # Wi-Fi.HK: more rows than one response holds
CSDI_EPD = "epd_rcd_1630899452408_9505"    # recyclable collection points
MONG_KOK_XY = (114.1694, 22.3193)             # longitude, latitude used in the skills' examples
HK_DISTRICT_IDS = {"Central_Western", "Eastern", "Southern", "Wan_Chai", "Sham_Shui_Po", "Kowloon_City", "Kwun_Tong", "Wong_Tai_Sin",
                   "Yau_Tsim_Mong", "Islands", "Kwai_Tsing", "North", "Sai_Kung", "Sha_Tin", "Tai_Po", "Tsuen_Wan", "Tuen_Mun", "Yuen_Long"}


def csdi_json(url: str):
    """JSON from the CSDI ArcGIS server, which reports its own errors with HTTP 200."""
    d = fetch_json(url)
    need("error" not in d, f"{url.split('/common/')[-1][:90]}: {d.get('error')}")
    return d


def csdi_layer(dataset: str, layer: str = "0") -> dict:
    return csdi_json(CSDI_REST.format(dataset, layer) + "?f=json")


def csdi_query(dataset: str, f: str = "geojson", **params):
    return csdi_json(CSDI_REST.format(dataset, 0) + "/query?" + urllib.parse.urlencode({"f": f, **params}))


def csdi_count(dataset: str, **params) -> int:
    return csdi_query(dataset, "json", returnCountOnly="true", **params)["count"]


def csdi_near(lon: float, lat: float, metres: int) -> dict:
    return {"geometry": f"{lon},{lat}", "geometryType": "esriGeometryPoint", "inSR": 4326, "distance": metres, "units": "esriSRUnit_Meter"}


def csdi_metres(a, b) -> float:
    """Straight-line distance between two (longitude, latitude) pairs, good to about 1% inside Hong Kong."""
    return (((a[0] - b[0]) * 103000) ** 2 + ((a[1] - b[1]) * 110750) ** 2) ** 0.5


def lon_lat_in_hk(lon, lat) -> bool:
    return in_hong_kong(lat, lon)


def csdi_distinct(dataset: str, field: str) -> set:
    d = csdi_query(dataset, "json", where="1=1", outFields=field, returnDistinctValues="true", returnGeometry="false")
    return {f["attributes"][field] for f in d["features"]}


def last_modified(url: str) -> str:
    """The Last-Modified header, for files the skills date that way. fetch() only returns the body."""
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.headers.get("Last-Modified") or ""
    except urllib.error.HTTPError as e:
        if e.code in (400, 404, 410):
            raise Broken(f"HTTP {e.code}") from e
        raise Unreachable(f"HTTP {e.code}") from e
    except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError, OSError) as e:
        raise Unreachable(repr(e)) from e


@check("hk-nearby", "CSDI layer table: every layer exists with the listed name and fields")
def _():
    # One small call per layer (about 20): 10 to 40 seconds, depending on the portal.
    skill = (ROOT / "hk-nearby" / "SKILL.md").read_text(encoding="utf-8")
    ref = (ROOT / "hk-nearby" / "references" / "csdi-layers.md").read_text(encoding="utf-8")
    listed = {m[0]: m[1:] for m in re.findall(rf"\| `({CSDI_ID})` \| `(\d+)` `([^`]+)` \|([^\n]*)", ref)}
    in_skill = {m[0]: m[1] for m in re.findall(rf"\| `({CSDI_ID})` \|([^\n]*)", skill)}
    need(len(listed) >= 10, f"only {len(listed)} layers parsed from references/csdi-layers.md")
    need(set(listed) == set(in_skill), f"SKILL.md and references/csdi-layers.md list different datasets: {sorted(set(listed) ^ set(in_skill))}")
    for dataset, (layer_id, name, rest) in listed.items():
        meta = csdi_layer(dataset, layer_id)
        need(meta.get("name") == name, f"{dataset}: layer {layer_id} is now called {meta.get('name')!r}, the table says {name!r}")
        need(meta.get("maxRecordCount") == 3000, f"{dataset}: maxRecordCount {meta.get('maxRecordCount')}, hk-nearby says 3,000")
        need(meta.get("geometryType") in ("esriGeometryPoint", "esriGeometryMultipoint"), f"{dataset}: geometry {meta.get('geometryType')}")
        fields = {f["name"] for f in meta["fields"]}
        wanted = set(re.findall(r"`([^`]+)`", rest)) | set(re.findall(r"`([^`]+)`", in_skill[dataset]))
        need(wanted and wanted <= fields, f"{dataset} ({name}): listed fields that do not exist: {sorted(wanted - fields)}")
        # hk-nearby says a field ending in EN has a Chinese twin (the AED layer is English only).
        for field in wanted:
            twin = re.sub(r"(?<=_)ENG$|EN$", "TC", field)
            need(twin == field or twin in fields, f"{dataset}: {field} has no twin {twin}")


@check("hk-nearby", "CSDI query: distance filter, where, counts, paging, coordinate systems, errors")
def _():
    # Distance filter with a WGS84 point against a layer stored in the HK 1980 Grid.
    out = ["NameEN", "NameTC", "AddressTC", "TelephoneEN"]
    d = csdi_query(CSDI_NEC, **csdi_near(*MONG_KOK_XY, 1500), outFields=",".join(out))
    need(d.get("type") == "FeatureCollection", f"f=geojson did not return a FeatureCollection: {str(d)[:80]}")
    first(d["features"], "elderly centres within 1.5 km of Mong Kok")
    for f in d["features"]:
        need(f["geometry"]["type"] == "Point" and lon_lat_in_hk(*f["geometry"]["coordinates"]), f"geometry is not WGS84 [lon, lat]: {f['geometry']}")
        need(csdi_metres(MONG_KOK_XY, f["geometry"]["coordinates"]) <= 1500 * 1.03, f"feature outside the radius: {f['geometry']['coordinates']}")
        need(sorted(f["properties"]) == sorted(out), f"properties are not the outFields: {sorted(f['properties'])}")
    inside = csdi_count(CSDI_NEC, **csdi_near(*MONG_KOK_XY, 1500))
    need(inside == len(d["features"]), f"returnCountOnly says {inside}, the query returned {len(d['features'])}")
    no_sr = {k: v for k, v in csdi_near(*MONG_KOK_XY, 1500).items() if k != "inSR"}
    no_units = {k: v for k, v in csdi_near(*MONG_KOK_XY, 1500).items() if k != "units"}
    need(csdi_count(CSDI_NEC, **no_sr) == 0 and csdi_count(CSDI_NEC, **no_units) == 0, "a request without inSR or units now matches rows; update hk-nearby")
    need(csdi_count(CSDI_NEC, **{**csdi_near(*MONG_KOK_XY, 1.5), "units": "esriSRUnit_Kilometer"}) == inside, "esriSRUnit_Kilometer gives a different count")
    box = csdi_count(CSDI_NEC, geometry="114.16,22.31,114.18,22.33", geometryType="esriGeometryEnvelope", inSR=4326)
    need(0 < box < csdi_count(CSDI_NEC, where="1=1"), f"envelope filter returned {box} rows")
    # Without outFields only one field comes back.
    bare = first(csdi_query(CSDI_NEC, where="1=1", resultRecordCount=1)["features"], "one row without outFields")
    need(list(bare["properties"]) == ["NameEN"], f"default outFields changed: {list(bare['properties'])}")
    # where: Chinese text, case-sensitive values, UPPER().
    need(csdi_count(CSDI_NEC, where="NameTC LIKE '%中心%'") > 0, "LIKE on Chinese text matched nothing")
    upper = csdi_count(CSDI_NEC, where="DistrictEN='SHA TIN'")
    need(upper > 0 and csdi_count(CSDI_NEC, where="DistrictEN='Sha Tin'") == 0, "district values are no longer upper case and case-sensitive")
    need(csdi_count(CSDI_NEC, where="UPPER(DistrictEN)='SHA TIN'") == upper, "UPPER() in where gives a different count")
    cats = csdi_distinct("dh_rcd_1629267205213_98466", "CategoryEN")
    need(len(cats) > 5 and all(isinstance(c, str) and c == c.upper() for c in cats), f"distinct CategoryEN: {sorted(map(str, cats))[:5]}")
    # Coordinates: f=json is in the layer's own system unless outSR is sent.
    esri = csdi_query(CSDI_NEC, "json", where="LastUpdate IS NOT NULL", outFields="NameEN,LastUpdate", resultRecordCount=1)
    need(esri["spatialReference"] == {"wkid": 102140, "latestWkid": 2326}, f"spatialReference: {esri['spatialReference']}")
    row = first(esri["features"], "f=json row")
    need(800000 < row["geometry"]["x"] < 870000 and 800000 < row["geometry"]["y"] < 850000, f"not HK 1980 Grid: {row['geometry']}")
    need(isinstance(row["attributes"]["LastUpdate"], int) and row["attributes"]["LastUpdate"] > 1.5e12, f"LastUpdate is not epoch milliseconds: {row['attributes']['LastUpdate']!r}")
    wgs = first(csdi_query(CSDI_NEC, "json", where="1=1", outSR=4326, resultRecordCount=1)["features"], "outSR row")
    need(lon_lat_in_hk(wgs["geometry"]["x"], wgs["geometry"]["y"]), f"outSR=4326 did not give longitude/latitude: {wgs['geometry']}")
    # Paging on a layer with more rows than one response holds.
    need(csdi_count(CSDI_WIFI, where="1=1") > 3000, "Wi-Fi.HK now fits in one response; pick another layer for the paging example")
    page = csdi_query(CSDI_WIFI, where="1=1", outFields="OBJECTID", returnGeometry="false", orderByFields="OBJECTID", resultRecordCount=5, resultOffset=5)
    need(len(page["features"]) == 5 and page.get("exceededTransferLimit") is True, f"paging: {len(page['features'])} rows, exceededTransferLimit {page.get('exceededTransferLimit')}")
    ids = [f["properties"]["OBJECTID"] for f in page["features"]]
    need(ids == sorted(ids) and all(f["geometry"] is None for f in page["features"]), f"page not ordered or geometry returned: {ids}")
    need(csdi_query(CSDI_WIFI, where="1=1", outFields="OBJECTID", returnGeometry="false", orderByFields="OBJECTID", resultOffset=1000000)["features"] == [], "a page past the end is not empty")
    text = first(csdi_query(CSDI_WIFI, where="LASTUPDATE IS NOT NULL", outFields="LASTUPDATE", returnGeometry="false", resultRecordCount=1)["features"], "Wi-Fi row")
    need(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d(:\d\d)?", str(text["properties"]["LASTUPDATE"])), f"Wi-Fi LASTUPDATE format: {text['properties']['LASTUPDATE']!r}")
    aed = first(csdi_query("hkfsd_rcd_1695974242578_37917", where="1=1", outFields="AED_Name", resultRecordCount=1)["features"], "AED row")
    need(aed["geometry"]["type"] == "MultiPoint" and lon_lat_in_hk(*aed["geometry"]["coordinates"][0]), f"AED geometry: {aed['geometry']}")
    # Errors are HTTP 200 with an error object.
    for bad in ("where=NoSuchField%3D1", "outFields=NameEN"):
        err = fetch_json(CSDI_REST.format(CSDI_NEC, 0) + f"/query?f=json&{bad}")
        need(err.get("error", {}).get("code") == 400, f"{bad}: expected an error object with code 400, got {str(err)[:100]}")


@check("hk-nearby", "CSDI catalogue search and layer description")
def _():
    search = "https://portal.csdi.gov.hk/geoportal/rest/metadata/search?"
    d = fetch_json(search + "q=library&size=5&f=json")
    has_keys(d, ["start", "num", "total", "nextStart", "results"], "search")
    need(isinstance(d["total"], int) and d["start"] == 1, f"total {d['total']!r}, start {d['start']!r}")
    hit = [r for r in d["results"] if r["id"] == "lcsd_rcd_1629267205214_44807"]
    need(hit, f"q=library no longer finds the Libraries dataset: {[r['id'] for r in d['results']]}")
    has_keys(hit[0], ["id", "title", "description", "author", "links"], "search result")
    need(hit[0]["author"].get("name") == "Leisure and Cultural Services Department", f"author: {hit[0]['author']}")
    need(any(link.get("dctype") == "FeatureServer" and link["href"].endswith("/common/lcsd_rcd_1629267205214_44807/FeatureServer") for link in hit[0]["links"]),
         f"no FeatureServer link: {hit[0]['links']}")
    need(fetch_json(search + "q=library&size=1&from=2&f=json")["start"] == 2, "from=2 did not start at the second result")
    need(any(r["id"] == "lcsd_rcd_1629267205214_44807" for r in fetch_json(search + "q=%E5%9C%96%E6%9B%B8%E9%A4%A8&size=5&f=json")["results"]),
         "a Chinese keyword no longer finds the Libraries dataset")
    none = fetch_json(search + "q=zzzzqqqqxx&size=1&f=json")
    need(none["results"] == [] and not isinstance(none["total"], int), f"empty search: total is now {none['total']!r}; hk-nearby says it is an object")
    service = csdi_json(CSDI_REST.format("lcsd_rcd_1629267205214_44807", "0").rsplit("/", 1)[0] + "?f=json")
    need([(x["id"], x["name"]) for x in service["layers"]] == [(0, "LIBRARY")], f"layers: {service['layers']}")
    layer = csdi_layer("lcsd_rcd_1629267205214_44807")
    has_keys(layer, ["name", "fields", "maxRecordCount"], "layer description")
    has_keys(first(layer["fields"], "fields"), ["name", "alias", "type"], "fields[0]")
    need({"NameEN": "Facility Name"}.items() <= {f["name"]: f["alias"] for f in layer["fields"]}.items(), "NameEN no longer has the alias 'Facility Name'")


@check("hk-nearby", "CSDI WFS alternative: latitude-first bbox, GeoJSON, hits")
def _():
    base = CSDI_WFS.format(CSDI_NEC) + "typeNames=NEC&"
    d = fetch_json(base + "outputFormat=GeoJSON&count=5&bbox=22.31,114.16,22.33,114.18")
    need(d.get("crs", {}).get("properties", {}).get("name") == "EPSG:4326", f"crs: {d.get('crs')}")
    need(2 <= len(d["features"]) <= 5, f"{len(d['features'])} features for count=5")
    for f in d["features"]:
        lon, lat = f["geometry"]["coordinates"]
        need(114.16 <= lon <= 114.18 and 22.31 <= lat <= 22.33, f"feature outside the bbox: {lon},{lat}")
        has_keys(f["properties"], ["GmlID", "NameEN", "NameTC", "AddressEN"], "WFS properties")
    need(fetch_json(base + "outputFormat=GeoJSON&count=5&bbox=114.16,22.31,114.18,22.33")["features"] == [], "a longitude-first bbox now matches; update hk-nearby")
    second = fetch_json(base + "outputFormat=GeoJSON&count=1&startIndex=1&bbox=22.31,114.16,22.33,114.18")["features"]
    need(len(second) == 1 and second[0]["properties"]["GmlID"] == d["features"][1]["properties"]["GmlID"], "startIndex=1 did not return the second row")
    hits = fetch_text(base + "resultType=hits")
    m = re.search(r'numberMatched="(\d+)"', hits)
    need(m and int(m.group(1)) > 50 and 'numberReturned="0"' in hits, f"resultType=hits: {hits[-200:]}")
    need(rejected(CSDI_WFS.format(CSDI_NEC) + "typeNames=NOPE&outputFormat=GeoJSON&count=1"), "a wrong typeNames was not rejected with HTTP 400")


# --------------------------------------------------------------------------- recycling
EPD_FIELDS = ["cp_id", "cp_state", "district_id", "address_en", "address2_en", "address_tc", "address2_tc", "address_sc", "address2_sc", "lat", "lgt",
              "waste_type", "legend", "accessibilty_notes", "contact_en", "contact_tc", "contact_sc", "openhour_en", "openhour_tc", "openhour_sc", "OBJECTID"]


@check("hk-recycling", "collection points: fields and every code value is listed in the skill")
def _():
    listed = (ROOT / "hk-recycling" / "SKILL.md").read_text(encoding="utf-8")
    meta = csdi_layer(CSDI_EPD)
    need(meta.get("name") == "geotagging" and meta.get("maxRecordCount") == 3000, f"layer {meta.get('name')!r}, maxRecordCount {meta.get('maxRecordCount')}")
    need(meta.get("displayField") == "cp_id", f"default field is {meta.get('displayField')!r}, the skill says cp_id")
    need({f["name"] for f in meta["fields"]} == set(EPD_FIELDS), f"fields changed: {sorted({f['name'] for f in meta['fields']} ^ set(EPD_FIELDS))}")
    need(csdi_count(CSDI_EPD, where="1=1") > 3000, "the layer now fits in one response; the skill says it does not")
    combos = csdi_distinct(CSDI_EPD, "waste_type")
    need(len(combos) > 20 and None not in combos, f"waste_type combinations: {len(combos)}")
    types = {t for combo in combos for t in combo.split(",")}
    need(all(t == t.strip() and t for t in types), f"waste_type is no longer joined by bare commas: {sorted(types)[:5]}")
    for value in types:
        need(f"| `{value}` |" in listed, f"waste type {value!r} is not in the table of hk-recycling/SKILL.md")
    for field in ("legend", "accessibilty_notes"):
        for value in csdi_distinct(CSDI_EPD, field) - {None}:
            need(f"`{value}`" in listed, f"{field} value {value!r} is not listed in hk-recycling/SKILL.md")
    districts = csdi_distinct(CSDI_EPD, "district_id")
    need(districts <= HK_DISTRICT_IDS and len(districts) >= 15, f"district_id values: {sorted(map(str, districts - HK_DISTRICT_IDS))}")
    need(all(f"`{d}`" in listed for d in districts), "a district_id is not listed in the skill")
    need(csdi_distinct(CSDI_EPD, "cp_state") == {"Accepted"}, "cp_state is no longer always 'Accepted'")


@check("hk-recycling", "collection points: distance plus waste type filter, and the where recipes")
def _():
    out = ["cp_id", "address_en", "address_tc", "waste_type", "legend", "accessibilty_notes", "lat", "lgt", "openhour_tc", "contact_tc"]
    here = (114.1641, 22.2780)  # Queensway Government Offices, from the skill's example
    where = "waste_type LIKE '%Glass Bottles%' AND accessibilty_notes='Note: For public use'"
    d = csdi_query(CSDI_EPD, **csdi_near(*here, 500), where=where, outFields=",".join(out))
    first(d["features"], "public glass bottle points within 500 m of Queensway")
    for f in d["features"]:
        p = f["properties"]
        need(sorted(p) == sorted(out), f"properties are not the outFields: {sorted(p)}")
        need("Glass Bottles" in p["waste_type"].split(",") and p["accessibilty_notes"] == "Note: For public use", f"filter not applied: {p}")
        need(csdi_metres(here, f["geometry"]["coordinates"]) <= 500 * 1.03, f"outside the radius: {f['geometry']}")
        need(isinstance(p["cp_id"], str) and p["cp_id"].isdigit(), f"cp_id: {p['cp_id']!r}")
        need(isinstance(p["lat"], str) and isinstance(p["lgt"], str), "lat/lgt are no longer strings")
        need(abs(float(p["lgt"]) - f["geometry"]["coordinates"][0]) < 1e-4 and abs(float(p["lat"]) - f["geometry"]["coordinates"][1]) < 1e-4, f"lat/lgt differ from the geometry: {p['lat']},{p['lgt']}")
        need(p["address_en"] and p["address_tc"], "address_en or address_tc is empty")
    need(len(d["features"]) < csdi_count(CSDI_EPD, **csdi_near(*here, 500)), "the where clause did not narrow the distance query")
    plastics = csdi_count(CSDI_EPD, where="waste_type LIKE '%Plastics%'")
    bottles = csdi_count(CSDI_EPD, where="waste_type LIKE '%Plastic Bottle%'")
    need(0 < bottles and 0 < plastics < csdi_count(CSDI_EPD, where="waste_type LIKE '%Plastic%'"), "'%Plastic%' no longer matches more than '%Plastics%'")
    need(csdi_count(CSDI_EPD, where="legend='Recycling Stations/Recycling Stores'") > 0, "no recycling stations")
    need(csdi_count(CSDI_EPD, where="address_tc LIKE '綠在%'") > 0, "the GREEN@ recipe matches nothing")
    need(csdi_count(CSDI_EPD, where="district_id='Sha_Tin' AND waste_type LIKE '%Food Waste%'") > 0, "the count example matches nothing")
    staffed = csdi_count(CSDI_EPD, where="legend='Recycling Stations/Recycling Stores' AND openhour_en IS NULL")
    need(staffed == 0, f"{staffed} recycling stations have no opening hours; the skill says they all do")
    err = fetch_json(CSDI_REST.format(CSDI_EPD, 0) + "/query?f=json&where=no_such_field%3D1")
    need(err.get("error", {}).get("code") == 400, f"expected an error object, got {str(err)[:100]}")


# --------------------------------------------------------------------------- schools
EDB_FILE = "https://www.edb.gov.hk/attachment/en/student-parents/sch-info/sch-search/sch-location-info/SCH_LOC_EDB."
EDB_COLUMNS = ["SCHOOL NO.", "ENGLISH CATEGORY", "中文類別", "ENGLISH NAME", "中文名稱", "ENGLISH ADDRESS", "中文地址", "LONGITUDE", "經度", "LATITUDE", "緯度",
               "EASTING", "坐標東", "NORTHING", "坐標北", "STUDENTS GENDER", "就讀學生性別", "SESSION", "學校授課時間", "DISTRICT", "分區", "FINANCE TYPE", "資助種類",
               "SCHOOL LEVEL", "學校類型", "TELEPHONE", "聯絡電話", "FAX NUMBER", "傳真號碼", "WEBSITE", "網頁", "RELIGION", "宗教"]
EDB_DISTRICTS = {"CENTRAL AND WESTERN", "EASTERN", "SOUTHERN", "WAN CHAI", "SHAM SHUI PO", "KOWLOON CITY", "KWUN TONG", "WONG TAI SIN", "YAU TSIM MONG",
                 "ISLANDS", "KWAI TSING", "NORTH", "SAI KUNG", "SHA TIN", "TAI PO", "TSUEN WAN", "TUEN MUN", "YUEN LONG"}
EDB_NOT_GIVEN = {"N.A.", "N.A", "NIL"}


@check("hk-schools", "school list: columns, code values, rows per school (CSV and JSON)")
def _():
    listed = (ROOT / "hk-schools" / "SKILL.md").read_text(encoding="utf-8")
    raw = fetch(EDB_FILE + "csv")
    need(raw.startswith(b"\xef\xbb\xbf"), "the CSV no longer starts with a byte order mark")
    need(1_000_000 < len(raw) < 4_000_000, f"CSV is {len(raw)} bytes; the skill says about 1.9 MB")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    need(list(first(rows, "CSV rows")) == EDB_COLUMNS, f"columns changed: {list(rows[0])}")
    need(2000 < len(rows) < 6000, f"{len(rows)} rows")
    # Every coded value is in the skill, in English and in Chinese.
    for en, zh in (("ENGLISH CATEGORY", "中文類別"), ("STUDENTS GENDER", "就讀學生性別"), ("SESSION", "學校授課時間"), ("FINANCE TYPE", "資助種類"), ("SCHOOL LEVEL", "學校類型")):
        for a, b in {(r[en], r[zh]) for r in rows}:
            need(f"`{a}`" in listed, f"{en} value {a!r} is not listed in hk-schools/SKILL.md")
            need(b in listed, f"{zh} value {b!r} is not listed in hk-schools/SKILL.md")
    need({r["DISTRICT"] for r in rows} == EDB_DISTRICTS, f"DISTRICT values: {sorted({r['DISTRICT'] for r in rows} ^ EDB_DISTRICTS)}")
    need(all(r["分區"].endswith("區") for r in rows), "a 分區 value does not end in 區")
    religions = {r["RELIGION"].upper() for r in rows} - {"N.A.", "NOT APPLICABLE"}
    need(all(f"`{x}`" in listed for x in religions), f"RELIGION values not listed: {sorted(x for x in religions if f'`{x}`' not in listed)}")
    for r in rows:
        need(r["SCHOOL NO."].isdigit() and r["ENGLISH NAME"] and r["中文名稱"] and r["ENGLISH ADDRESS"], f"empty key column: {r['SCHOOL NO.']}")
        need(lon_lat_in_hk(r["LONGITUDE"], r["LATITUDE"]) and r["LONGITUDE"] == r["經度"], f"position of {r['ENGLISH NAME']}: {r['LATITUDE']},{r['LONGITUDE']}")
        need(800000 < float(r["EASTING"]) < 870000 and 800000 < float(r["NORTHING"]) < 850000, f"grid position of {r['ENGLISH NAME']}")
        need(re.fullmatch(r"\d[\d ,/;]{6,}\d", r["TELEPHONE"]) or r["TELEPHONE"] in EDB_NOT_GIVEN, f"TELEPHONE: {r['TELEPHONE']!r}")
        need(r["WEBSITE"].lower().startswith("http") or r["WEBSITE"] in EDB_NOT_GIVEN, f"WEBSITE: {r['WEBSITE']!r}")
    # A row is a session of a school in a category, not a school.
    schools = {(r["ENGLISH NAME"], r["ENGLISH ADDRESS"]) for r in rows}
    need(len(schools) < len(rows) * 0.8, f"{len(rows)} rows, {len(schools)} name+address pairs: rows now look like one per school")
    need(len({r["SCHOOL NO."] for r in rows}) < len(rows), "SCHOOL NO. is now unique per row; update the edge case")
    special = {r["SCHOOL LEVEL"] for r in rows if r["ENGLISH CATEGORY"] == "Aided Special Schools"}
    need(special and special <= {"PRIMARY", "SECONDARY"}, f"levels of special schools: {special}")
    need({r["FINANCE TYPE"] for r in rows if r["ENGLISH CATEGORY"].startswith("International Schools")} == {"PRIVATE"}, "international schools are no longer all PRIVATE")
    need({r["ENGLISH CATEGORY"] for r in rows if r["SESSION"] == "EVENING"} <= {"Private Secondary Schools (Day/Evening)"}, "EVENING sessions in another category")
    need(any(r["DISTRICT"] == "SHA TIN" and r["SCHOOL LEVEL"] == "PRIMARY" for r in rows), "the example filter matches nothing")
    need(re.fullmatch(r"[A-Z][a-z]{2}, \d\d [A-Z][a-z]{2} \d{4} \d\d:\d\d:\d\d GMT", last_modified(EDB_FILE + "csv")), "no Last-Modified header on the CSV")
    # The JSON has the same rows with numbers unquoted.
    data = fetch_json(EDB_FILE + "json")
    need(isinstance(data, list) and len(data) == len(rows), f"JSON has {len(data)} rows, CSV {len(rows)}")
    need(list(data[0]) == EDB_COLUMNS, f"JSON keys: {list(data[0])}")
    need(isinstance(data[0]["SCHOOL NO."], int) and isinstance(data[0]["LATITUDE"], float) and isinstance(data[0]["TELEPHONE"], str), "JSON value types changed")
    need(str(data[0]["SCHOOL NO."]) == rows[0]["SCHOOL NO."] and data[-1]["ENGLISH NAME"] == rows[-1]["ENGLISH NAME"], "JSON and CSV rows are in a different order")


@check("hk-schools", "CSDI school layers: the 16 layers exist with the listed names and fields")
def _():
    # One small call per layer (16): 10 to 30 seconds, depending on the portal.
    ref = (ROOT / "hk-schools" / "references" / "csdi-school-layers.md").read_text(encoding="utf-8")
    layers = re.findall(rf"\| ([^|\n]+) \| ([^|\n]+) \| `({CSDI_ID})` \| `0` `([^`]+)` \|", ref)
    need(len(layers) == 16, f"{len(layers)} school layers in the reference table, expected 16")
    wanted = {"NameEN", "NameTC", "AddressEN", "AddressTC", "DistrictEN", "SchoolLevelEN", "FinanceTypeEN", "SessionEN", "SessionTC",
              "StudentsGenderEN", "ReligionEN", "TelephoneEN", "TelephoneTC", "WebsiteEN", "SCRNEN"}
    skill = (ROOT / "hk-schools" / "SKILL.md").read_text(encoding="utf-8")
    for category, _zh, dataset, name in layers:
        need(f"`{category}`" in skill, f"layer title {category!r} is not a category of hk-schools/SKILL.md")
        meta = csdi_layer(dataset)
        need(meta.get("name") == name, f"{dataset}: layer is now called {meta.get('name')!r}, the table says {name!r}")
        fields = {f["name"] for f in meta["fields"]}
        need(wanted <= fields, f"{dataset} ({name}): missing fields {sorted(wanted - fields)}")
    out = ["NameEN", "NameTC", "AddressTC", "SessionTC", "TelephoneTC", "SCRNEN"]
    d = csdi_query("edb_rcd_1629267205213_46994", **csdi_near(*MONG_KOK_XY, 1000), outFields=",".join(out))
    first(d["features"], "kindergartens within 1 km of Mong Kok")
    for f in d["features"]:
        need(sorted(f["properties"]) == sorted(out) and f["properties"]["SCRNEN"].isdigit(), f"properties: {f['properties']}")
        need(f["properties"]["SessionTC"] in ("全日", "上午", "下午"), f"SessionTC: {f['properties']['SessionTC']!r}")
        need(csdi_metres(MONG_KOK_XY, f["geometry"]["coordinates"]) <= 1000 * 1.03, f"outside the radius: {f['geometry']}")
    need(csdi_distinct("edb_rcd_1629267205213_46994", "SchoolLevelEN") == {"KINDERGARTEN"}, "the kindergarten layer holds other levels")
    need(csdi_count("edb_rcd_1629267205213_6391", where="WebsiteEN IS NULL") > 0 and csdi_count("edb_rcd_1629267205213_6391", where="WebsiteEN='N.A.'") == 0,
         "a missing website is no longer null in the CSDI layers")


# --------------------------------------------------------------------------- parking: metered spaces and EV chargers
METER = "https://resource.data.one.gov.hk/td/psiparkingspaces/"
CSDI_QUERY = "https://portal.csdi.gov.hk/server/rest/services/common/{}/FeatureServer/0/query?"
EV_FILE = "https://ev-charger.epd.gov.hk/resource/ev_charger_avail/evca_ver_1_0.json"
HKT = dt.timezone(dt.timedelta(hours=8))
MONG_KOK = (22.3193, 114.1694)  # the point used in the hk-parking examples
RADIUS = "where=1%3D1&geometry={lon},{lat}&geometryType=esriGeometryPoint&inSR=4326&distance={m}&units=esriSRUnit_Meter"
METER_FIELDS = ["PoleId", "ParkingSpaceId", "Region", "Region_tc", "Region_sc", "District", "District_tc", "District_sc",
                "SubDistrict", "SubDistrict_tc", "SubDistrict_sc", "Street", "Street_tc", "Street_sc", "SectionOfStreet",
                "SectionOfStreet_tc", "SectionOfStreet_sc", "Latitude", "Longitude", "VehicleType", "LPP", "OperatingPeriod",
                "TimeUnit", "PaymentUnit"]


def metres_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Flat-earth distance, the same formula the skills give agents."""
    return (((lat1 - lat2) * 110767) ** 2 + ((lon1 - lon2) * 103003) ** 2) ** 0.5




@check("hk-parking", "metered parking: occupancy and space files")
def _():
    listed = (ROOT / "hk-parking" / "SKILL.md").read_text(encoding="utf-8")
    occ = fetch_csv(METER + "occupancystatus/occupancystatus.csv")
    need(len(occ) > 5000, f"only {len(occ)} rows in the occupancy file")
    need(list(occ[0]) == ["ParkingSpaceId", "ParkingMeterStatus", "OccupancyStatus", "OccupancyDateChanged"], f"occupancy header: {list(occ[0])}")
    for field, codes in (("ParkingMeterStatus", {"N", "NU"}), ("OccupancyStatus", {"V", "O"})):
        seen = {r[field] for r in occ}
        need(seen <= codes, f"{field} values outside the data specification: {sorted(seen - codes)}")
        need(all(f"`{code}`" in listed for code in seen), f"{field} codes not listed in hk-parking/SKILL.md: {sorted(seen)}")
    try:
        newest = max(dt.datetime.strptime(r["OccupancyDateChanged"], "%m/%d/%Y %I:%M:%S %p") for r in occ)
    except ValueError as e:
        raise Broken(f"OccupancyDateChanged is no longer MM/DD/YYYY hh:mm:ss AM/PM: {e}") from e
    # The specification names no time zone and the skill says Hong Kong time: the newest change must sit just behind the Hong Kong clock.
    now = dt.datetime.now(HKT).replace(tzinfo=None)
    need(now - dt.timedelta(hours=12) < newest < now + dt.timedelta(minutes=15), f"newest OccupancyDateChanged {newest} is not Hong Kong time near {now:%Y-%m-%d %H:%M}")

    # 4.8 MB: the skill's recipe reads this file, so the check does too.
    lines = fetch_text(METER + "spaceinfo/parkingspaces.csv").splitlines()
    need(re.fullmatch(r"\d{4}-\d\d-\d\d", lines[0].strip()) and not lines[1].strip(", "), f"space file no longer starts with a date line and a line of commas: {lines[:2]}")
    spaces = list(csv.DictReader(lines[2:]))
    need(list(spaces[0]) == METER_FIELDS, f"space file header on line 3: {list(spaces[0])}")
    real = [s for s in spaces if int(s["PoleId"]) < 90000]
    need(len(real) > 5000 and len(spaces) - len(real) < 300, f"{len(real)} real spaces and {len(spaces) - len(real)} test rows")
    need(all((int(s["PoleId"]) >= 90000) == (s["District"] == "INTERNAL TEST") for s in spaces), "PoleId 90000 and above no longer marks exactly the INTERNAL TEST rows")
    for s in real:
        sid = s["ParkingSpaceId"]
        need(sid in (s["PoleId"] + "A", s["PoleId"] + "B"), f"{sid}: not PoleId plus A or B")
        need(s["VehicleType"].upper() in ("A", "C", "G"), f"{sid}: VehicleType {s['VehicleType']!r}")
        need(f"`{s['OperatingPeriod']}`" in listed, f"{sid}: OperatingPeriod {s['OperatingPeriod']!r} is not in hk-parking/SKILL.md")
        need(s["LPP"] in ("30", "60", "120", "240"), f"{sid}: LPP {s['LPP']!r} is not a documented longest parking period")
        need(s["TimeUnit"] in ("15", "30"), f"{sid}: TimeUnit {s['TimeUnit']!r}")
        need(re.fullmatch(r"\d+\.\d\d", s["PaymentUnit"]), f"{sid}: PaymentUnit {s['PaymentUnit']!r} is not a price such as 4.00")
        need(in_hong_kong(s["Latitude"], s["Longitude"]), f"{sid}: position {s['Latitude']},{s['Longitude']}")
        need(s["Street"] == s["Street"].upper(), f"{sid}: English street name is no longer in capitals: {s['Street']!r}")
    need(any(re.search(r"[一-鿿]", s["Street_tc"]) for s in real), "Street_tc has no Chinese names")
    # The join the skill is built on.
    ids = {s["ParkingSpaceId"] for s in spaces}
    need(sum(r["ParkingSpaceId"] in ids for r in occ) > len(occ) * 0.98, "occupancy rows no longer join to the space file on ParkingSpaceId")
    with_status = {r["ParkingSpaceId"] for r in occ}
    need(sum(s["ParkingSpaceId"] in with_status for s in real) > len(real) * 0.9, "most spaces no longer have an occupancy row")


@check("hk-parking", "metered parking: CSDI radius and street queries")
def _():
    lat, lon = MONG_KOK
    base = CSDI_QUERY.format("td_rcd_1638930345315_81787")
    fields = ["ParkingSpaceId", "Street_tc", "SectionOfStreet_tc", "VehicleType", "LPP", "OperatingPeriod", "TimeUnit", "PaymentUnit"]
    near = fetch_json(base + RADIUS.format(lat=lat, lon=lon, m=300) + f"&outFields={','.join(fields)}&outSR=4326&f=json")
    feats = first(near.get("features"), "metered spaces within 300 m of the example point") and near["features"]
    for f in feats:
        has_keys(f["attributes"], fields, "metered space attributes")
        need(isinstance(f["attributes"]["LPP"], int) and isinstance(f["attributes"]["TimeUnit"], int), f"LPP or TimeUnit is not a number: {f['attributes']}")
        need(isinstance(f["attributes"]["PaymentUnit"], (int, float)), f"PaymentUnit is not a number: {f['attributes']}")
        # With outSR=4326 the radius is honoured (the skill documents that it is not without it).
        far = metres_between(lat, lon, f["geometry"]["y"], f["geometry"]["x"])
        need(far <= 330, f"{f['attributes']['ParkingSpaceId']} is {far:.0f} m from the point of a 300 m query")
    street = feats[0]["attributes"]["Street_tc"]
    where = urllib.parse.quote(f"Street_tc='{street}'")
    on_street = fetch_json(base + f"where={where}&outFields=ParkingSpaceId,Street_tc&returnGeometry=false&outSR=4326&f=json")["features"]
    need(on_street and all(f["attributes"]["Street_tc"] == street for f in on_street), f"where=Street_tc='{street}' did not filter")
    occupancy = {r["ParkingSpaceId"] for r in fetch_csv(METER + "occupancystatus/occupancystatus.csv")}
    need(sum(f["attributes"]["ParkingSpaceId"] in occupancy for f in feats) > len(feats) * 0.8, "CSDI space IDs no longer match the occupancy file")


@check("hk-parking", "EV chargers: CSDI layer")
def _():
    listed = (ROOT / "hk-parking" / "SKILL.md").read_text(encoding="utf-8")
    lat, lon = MONG_KOK
    base = CSDI_QUERY.format("epd_rcd_1631080339740_69941")
    total = fetch_json(base + "where=1%3D1&returnCountOnly=true&f=json").get("count")
    # The skill says one call can return the whole layer (limit 3000).
    need(isinstance(total, int) and 300 < total < 3000, f"returnCountOnly gave {total!r}")
    near = fetch_json(base + RADIUS.format(lat=lat, lon=lon, m=500) + "&outFields=*&outSR=4326&f=json")
    feats = first(near.get("features"), "charger sites within 500 m of the example point") and near["features"]
    for f in feats:
        a = f["attributes"]
        has_keys(a, ["LOCATION_EN", "LOCATION_TC", "LOCATION_SC", "ADDRESS_EN", "ADDRESS_TC", "ADDRESS_SC", "NAME_OF_DISTRICT_COUNCIL_DISTRICT_EN",
                     "NAME_OF_DISTRICT_COUNCIL_DISTRICT_TC", "NAME_OF_DISTRICT_COUNCIL_DISTRICT_SC", "REMARK_FOR__OTHERS_", "DATA_PATH"], "charger site")
        counts = [k for k in a if k.endswith("_no")]
        need(len(counts) >= 10, f"only {len(counts)} charger count columns")
        for k in counts:
            need(f"`{k}`" in listed, f"count column {k} is not in hk-parking/SKILL.md")
            need(isinstance(a[k], str) and a[k].isdigit(), f"{k} is no longer a number as a string: {a[k]!r}")
        need(a["DATA_PATH"] in ("-", EV_FILE), f"DATA_PATH {a['DATA_PATH']!r}")
        far = metres_between(lat, lon, f["geometry"]["y"], f["geometry"]["x"])
        need(far <= 550, f"{a['LOCATION_EN']} is {far:.0f} m from the point of a 500 m query")
    district = urllib.parse.quote("NAME_OF_DISTRICT_COUNCIL_DISTRICT_EN='Yau Tsim Mong'")
    quick = urllib.parse.quote(" AND QUICK_CCS_DC_COMBO_no<>'0'")
    out = "&outFields=NAME_OF_DISTRICT_COUNCIL_DISTRICT_EN,QUICK_CCS_DC_COMBO_no&returnGeometry=false&outSR=4326&f=json"
    in_district = fetch_json(base + f"where={district}{out}")["features"]
    need(in_district and all(f["attributes"]["NAME_OF_DISTRICT_COUNCIL_DISTRICT_EN"] == "Yau Tsim Mong" for f in in_district), "district filter did not filter")
    with_quick = fetch_json(base + f"where={district}{quick}{out}")["features"]
    need(0 < len(with_quick) <= len(in_district) and all(f["attributes"]["QUICK_CCS_DC_COMBO_no"] != "0" for f in with_quick), "the <>'0' filter on a count column did not filter")
    word = re.search(r"[A-Za-z]{4,}", " ".join(f["attributes"]["LOCATION_EN"] for f in feats)).group()
    like = urllib.parse.quote(f"LOCATION_EN LIKE '%{word}%'")
    named = fetch_json(base + f"where={like}&outFields=LOCATION_EN&returnGeometry=false&f=json")["features"]
    need(named and all(word in f["attributes"]["LOCATION_EN"] for f in named), f"LIKE '%{word}%' on LOCATION_EN did not filter")
    geo = fetch_json(base + RADIUS.format(lat=lat, lon=lon, m=500) + "&outFields=LOCATION_TC&outSR=4326&f=geojson")
    need(geo.get("type") == "FeatureCollection", "f=geojson is not a FeatureCollection")
    x, y = first(geo["features"], "geojson features")["geometry"]["coordinates"][:2]
    need(in_hong_kong(y, x), f"geojson coordinates {x},{y} are not [longitude, latitude]")


def ev_availability(tries: int = 5):
    """The availability file, about 4 MB (no filter parameter exists).

    It is rewritten in place every minute or two, and a download can be cut short or end with
    the tail of a newer copy. The skill tells agents to retry until it parses; so does this.
    A file that never arrives whole is a delivery problem, not a documentation one.
    """
    for attempt in range(tries):
        if attempt:
            time.sleep(6)
        try:
            body = fetch(EV_FILE)
        except Exception as e:  # http.client.IncompleteRead: the body ended before Content-Length
            if type(e).__name__ != "IncompleteRead":
                raise
            continue
        try:
            return json.loads(body.decode("utf-8-sig"))
        except ValueError:
            need(body.lstrip().startswith(b"{"), f"availability file is not JSON: {body[:80]!r}")
    raise Unreachable(f"the availability file was incomplete {tries} times in a row")


@check("hk-parking", "EV chargers: availability file")
def _():
    listed = "".join((ROOT / "hk-parking" / name).read_text(encoding="utf-8") for name in ("SKILL.md", "references/ev-availability.md"))
    d = ev_availability()
    has_keys(d, ["data", "lastUpdateDate"], "availability file")
    try:
        generated = dt.datetime.strptime(d["lastUpdateDate"], "%Y-%m-%dT%H:%M:%S.%f%z")
    except ValueError as e:
        raise Broken(f"top-level lastUpdateDate format: {d['lastUpdateDate']!r}") from e
    need(d["lastUpdateDate"].endswith("+0800"), f"lastUpdateDate has no +0800 offset: {d['lastUpdateDate']}")
    age = dt.datetime.now(HKT) - generated
    need(dt.timedelta(minutes=-10) < age < dt.timedelta(hours=3), f"availability file was generated {age} ago; the skill calls it a few minutes old")
    sites = d["data"]
    need(len(sites) > 300, f"only {len(sites)} sites")
    for s in sites:
        has_keys(s, ["carParkEName", "carParkCName", "carParkEAddress", "carParkCAddress", "location", "openingHoursEn", "openingHoursCh", "openningHours",
                     "numOfCharger", "availableCharger", "isEnable", "chargerTotalByCombinations", "chargerStandardAll", "chargerOperatorAll",
                     "lastUpdateDate"], s.get("carParkEName", "?"))
        need(isinstance(s["isEnable"], bool) and isinstance(s["numOfCharger"], int), f"{s['carParkEName']}: isEnable or numOfCharger type")
        need(in_hong_kong(s["location"]["lat"], s["location"]["lng"]), f"{s['carParkEName']}: location {s['location']}")
        need(isinstance(s["openingHoursEn"], str) and isinstance(s["openingHoursCh"], str), f"{s['carParkEName']}: opening hours are not text")
        for c in s["chargerTotalByCombinations"]:
            has_keys(c, ["typeEName", "typeCName", "numOfCharger", "availableCharger", "chargingFeeByEnergy", "chargingFeeByEnergyUnit", "chargingFeeByTime",
                         "chargingFeeByTimeUnit", "idleChargingFee", "idleChargingFeeUnit"], "charger type entry")
            need(f"`{c['typeEName']}`" in listed and f"`{c['typeCName']}`" in listed, f"charger type {c['typeEName']!r} / {c['typeCName']!r} is not in the hk-parking docs")
            need(c["chargingFeeByEnergyUnit"] in (None, 1000), f"chargingFeeByEnergyUnit {c['chargingFeeByEnergyUnit']!r}")
            need(c["chargingFeeByTimeUnit"] in (None, 3600, 1800), f"chargingFeeByTimeUnit {c['chargingFeeByTimeUnit']!r}")
            need(c["chargingFeeByEnergy"] is None or isinstance(c["chargingFeeByEnergy"], str), "chargingFeeByEnergy is no longer a string")
        need(sum(c["numOfCharger"] for c in s["chargerTotalByCombinations"]) == s["numOfCharger"], f"{s['carParkEName']}: type counts do not add up to numOfCharger")
    live = [s for s in sites if s["isEnable"]]
    quiet = [s for s in sites if not s["isEnable"]]
    need(live and quiet, f"{len(live)} sites with real-time availability and {len(quiet)} without: the skill describes both")
    counted = [s for s in live if isinstance(s["availableCharger"], int) and 0 <= s["availableCharger"] <= s["numOfCharger"]]
    need(len(counted) >= len(live) * 0.9, f"only {len(counted)} of {len(live)} live sites have availableCharger between 0 and numOfCharger")
    need(sum(s["availableCharger"] is None for s in quiet) >= len(quiet) * 0.9, "sites with isEnable false now carry availableCharger")
    stamps = {s["lastUpdateDate"] for s in sites}
    need(len(stamps) <= 3 and all(re.fullmatch(r"[A-Z][a-z]{2} \d{1,2}, \d{4}, \d{1,2}:\d\d:\d\d [AP]M", x) for x in stamps),
         f"per-site lastUpdateDate is no longer one batch time: {sorted(stamps)[:4]}")
    need(sum(s["openingHoursEn"] == "24-hour" and s["openingHoursCh"] == "全日" for s in sites) > len(sites) / 2, "most sites no longer read 24-hour / 全日")
    # The skill finds this file through DATA_PATH of the CSDI layer and says the names match.
    layer = fetch_json(CSDI_QUERY.format("epd_rcd_1631080339740_69941") + "where=1%3D1&outFields=LOCATION_EN,DATA_PATH&returnGeometry=false&f=json")["features"]
    path = {f["attributes"]["LOCATION_EN"]: f["attributes"]["DATA_PATH"] for f in layer}
    known = [s for s in sites if s["carParkEName"] in path]
    need(len(known) >= len(sites) * 0.9, f"only {len(known)} of {len(sites)} site names are in the CSDI layer")
    agree = sum((path[s["carParkEName"]] == EV_FILE) == s["isEnable"] for s in known)
    need(agree >= len(known) * 0.9, f"DATA_PATH matches isEnable for only {agree} of {len(known)} sites")


# --------------------------------------------------------------------------- border: daily passenger traffic
PAX = "https://www.immd.gov.hk/opendata/{}/transport/immigration_clearance/statistics_on_daily_passenger_traffic.csv"


@check("hk-border", "daily passenger traffic")
def _():
    listed = (ROOT / "hk-border" / "SKILL.md").read_text(encoding="utf-8")
    # 3.5 MB once: the skill lists every control point name used since 2021 and relies on the date order.
    rows = list(csv.reader(io.StringIO(fetch_text(PAX.format("eng")))))
    need(rows[0] == ["Date", "Control Point", "Arrival / Departure", "Hong Kong Residents", "Mainland Visitors", "Other Visitors", "Total", ""], f"English header: {rows[0]}")
    need(rows[1][0] == "01-01-2021", f"the file no longer starts on 01-01-2021: {rows[1]}")
    names, prev = set(), dt.date(2021, 1, 1)
    for r in rows[1:]:
        need(len(r) == 8 and r[7] == "", f"English row without the trailing empty column: {r}")
        day = dt.datetime.strptime(r[0], "%d-%m-%Y").date()
        need(day >= prev, f"rows are no longer in date order at {r}")
        prev = day
        need(r[2] in ("Arrival", "Departure"), f"direction {r[2]!r}")
        need(all(x.isdigit() for x in r[3:7]) and int(r[3]) + int(r[4]) + int(r[5]) == int(r[6]), f"Total is not the sum of the three groups: {r}")
        names.add(r[1])
    missing = sorted(n for n in names if f"| `{n}` |" not in listed)
    need(not missing, f"control point names not in hk-border/SKILL.md: {missing}")
    # Newest day: yesterday, or the day before until the morning update. A few days of slack for holidays.
    need(HK_TODAY - dt.timedelta(days=5) <= prev < HK_TODAY, f"newest date is {prev}; the skill says yesterday or the day before")
    latest = [r for r in rows if r[0] == rows[-1][0]]
    need(20 <= len(latest) <= 40 and len(latest) == 2 * len({r[1] for r in latest}), f"{len(latest)} rows on the newest day, not two per control point")

    # The tail recipe: a byte range from the end holds at least the whole newest day.
    tail = fetch(PAX.format("eng"), headers={"Range": "bytes=-4000"})
    need(len(tail) == 4000, f"byte range not honoured: got {len(tail)} bytes")
    tail_rows = [line.rstrip(",").split(",") for line in tail.decode("utf-8", "ignore").splitlines()[1:]]
    need(sum(r[0] == tail_rows[-1][0] for r in tail_rows) >= 20, "the last 4000 bytes no longer hold a whole day")
    head = fetch(PAX.format("hkt"), headers={"Range": "bytes=0-199"}).decode("utf-8-sig", "ignore").splitlines()[0]
    need(head == "日期,管制站,入境 / 出境,香港居民,內地訪客,其他訪客,總計", f"Chinese header: {head!r}")
    for line in fetch(PAX.format("hkt"), headers={"Range": "bytes=-4000"}).decode("utf-8", "ignore").splitlines()[1:]:
        cols = line.split(",")
        need(len(cols) == 7 and cols[2] in ("入境", "出境"), f"Chinese row is not 7 columns with 入境/出境: {line!r}")
        need(f"| `{cols[1]}` |" in listed, f"Chinese control point name {cols[1]!r} is not in hk-border/SKILL.md")
    need("总计" in fetch(PAX.format("hks"), headers={"Range": "bytes=0-199"}).decode("utf-8-sig", "ignore"), "the /hks/ file is not the Simplified Chinese version")


# --------------------------------------------------------------------------- immigration
IMMD_OD = "https://www.immd.gov.hk/opendata/{}/law-and-security/"
VFA = IMMD_OD + "personal_documentation/VFA_list.csv"
VISIT_VISA = IMMD_OD + "visas/visit_visa_entry_permit_requirements_HKSAR.csv"
IMMD_OFFICES = IMMD_OD + "office_address_working_hours/office_address_and_working_hours.csv"


@check("hk-immigration", "visa-free access for HKSAR passports")
def _():
    en = list(csv.reader(io.StringIO(fetch_text(VFA.format("eng")))))
    tc = list(csv.reader(io.StringIO(fetch_text(VFA.format("hkt")))))
    sc = list(csv.reader(io.StringIO(fetch_text(VFA.format("hks")))))
    need(en[0] == ["Number", "Countries/Territories", "Duration of Stay (up to)", "Notes", "Remarks"], f"English header: {en[0]}")
    need(tc[0] == ["數目", "國家/地區", "最長可逗留期", "附註", "註釋"], f"Chinese header: {tc[0]}")
    need(len(en) == len(tc) == len(sc) > 100, f"row counts differ: {len(en)}, {len(tc)}, {len(sc)}")
    for e, c in zip(en[1:], tc[1:]):
        need(len(e) == 5 and len(c) == 5, f"row is not 5 columns: {e[:2]} / {c[:2]}")
        need(e[0].isdigit() and e[0] == c[0], f"Number differs between the language files: {e[0]} / {c[0]}")
        need(e[2].strip() and e[4].strip() and c[2].strip() and c[4].strip(), f"empty duration or remarks for {e[1]}")
        # The skill searches the Chinese file with English words too.
        need(e[1].strip() in c[1], f"Chinese name {c[1]!r} no longer carries the English name {e[1]!r}")
    need([e[0] for e in en[1:]] == [str(i) for i in range(1, len(en))], "Number is no longer a running number")
    need(len({e[3] for e in en[1:]}) == 1 and len(en[1][3]) > 300, "Notes is no longer one long note repeated on every row")
    need(any("consulate" in e[3] for e in en[1:2]), "the note no longer tells holders to check with the consulate")
    # The examples in the skill.
    need(any(c[1].strip() == "日本 (Japan)" for c in tc), "no '日本 (Japan)' row in the Chinese file")
    need(any(e[4].strip() == "-" for e in en), "no row with '-' as remarks")
    need(any(re.fullmatch(r"\d+ (days|months?)", e[2].strip()) for e in en) and any(re.fullmatch(r"\d+(天|個月)", c[2].strip()) for c in tc), "duration texts changed form")


@check("hk-immigration", "visit visa requirements for Hong Kong")
def _():
    en = list(csv.reader(io.StringIO(fetch_text(VISIT_VISA.format("eng")))))
    raw_tc = fetch(VISIT_VISA.format("hkt"))
    try:
        tc = list(csv.reader(io.StringIO(raw_tc.decode("cp950"))))
    except UnicodeDecodeError as e:
        raise Broken(f"the /hkt/ visit visa file is no longer Big5: {e}") from e
    sc = list(csv.reader(io.StringIO(fetch_text(VISIT_VISA.format("hks")))))
    need(en[0] == ["National of foreign country (territory)/Type of travel document",
                   "Visa free period for visiting the Hong Kong Special Administrative Region", "Visa requirements"], f"English header: {en[0]}")
    need(len(en) == len(tc) == len(sc) > 100, f"row counts differ: {len(en)}, {len(tc)}, {len(sc)}")
    need(re.fullmatch(r"\(As at \d{1,2} [A-Z][a-z]+ \d{4}\)", en[-1][0]) and en[-1][1:] == ["", ""], f"last line is not the 'as at' date: {en[-1]}")
    need(re.fullmatch(r"\(截至\d{4}年\d{1,2}月\d{1,2}日\)", tc[-1][0]), f"last Chinese line is not the 截至 date: {tc[-1]}")
    need(re.search(r"[一-鿿]", sc[1][0]), "the /hks/ file did not decode as UTF-8 Chinese")
    zh_days = {"七日": "7", "十四日": "14", "三十日": "30", "九十日": "90", "一百八十日": "180", "不適用": "Not applicable"}
    for e, c in zip(en[1:-1], tc[1:-1]):
        need(len(e) == 3 and len(c) == 3, f"row is not 3 columns: {e}")
        need(e[1] in ("7", "14", "30", "90", "180", "Not applicable"), f"{e[0]}: visa free period {e[1]!r} is not a documented value")
        need(zh_days.get(c[1]) == e[1], f"row order or Chinese numerals changed: {e[:2]} / {c[:2]}")
        need(e[2] == "Not applicable" or len(e[2]) > 40, f"{e[0]}: visa requirement {e[2]!r}")
        need(e[1] != "Not applicable" or e[2] != "Not applicable", f"{e[0]}: neither a period nor a requirement")
    need(en[-2][0].startswith("Nationals of other foreign countries") and en[-2][1].isdigit(), f"the catch-all row moved: {en[-2]}")
    # The examples in the skill.
    idx = [i for i, e in enumerate(en) if e[0] == "Philippines"]
    need(idx and tc[idx[0]][0] == "菲律賓", "Philippines / 菲律賓 are no longer on the same row")
    need(any(e[0].startswith("Albania (") for e in en) and any(e[0] == "India" and e[1].isdigit() and e[2] != "Not applicable" for e in en),
         "the passport-type rows or the India condition row changed")


@check("hk-immigration", "office addresses and working hours")
def _():
    listed = (ROOT / "hk-immigration" / "SKILL.md").read_text(encoding="utf-8")
    en = list(csv.DictReader(io.StringIO(fetch_text(IMMD_OFFICES.format("eng")))))
    need(len(en) > 30 and list(en[0]) == ["Category", "Name", "Address", "Working hours", "latitude", "longitude"], f"English header: {list(en[0])}")
    for r in en:
        need(f"| `{r['Category'].strip()}` |" in listed, f"category {r['Category']!r} is not in hk-immigration/SKILL.md")
        need(r["Name"].strip() and r["Address"].strip() and r["Working hours"].strip(), f"empty name, address or working hours: {r}")
        need(in_hong_kong(r["latitude"], r["longitude"]), f"{r['Name']}: position {r['latitude']},{r['longitude']}")
    need(any(r["Category"] == "Control Points" for r in en), "no Control Points rows")
    try:
        tc = list(csv.reader(io.StringIO(fetch(IMMD_OFFICES.format("hkt")).decode("cp950"))))
    except UnicodeDecodeError as e:
        raise Broken(f"the /hkt/ offices file is no longer Big5: {e}") from e
    need(tc[0] == ["類別", "名稱", "地址", "辦公時間", "緯度", "經度"] and len(tc) - 1 == len(en), f"Chinese header or row count: {tc[0]}, {len(tc) - 1} rows")
    for r in tc[1:]:
        need(f"| `{r[0].strip()}` |" in listed, f"Chinese category {r[0]!r} is not in hk-immigration/SKILL.md")
    raw_sc = fetch(IMMD_OFFICES.format("hks"))
    need(raw_sc[:2] == b"\xff\xfe", "the /hks/ offices file no longer starts with a UTF-16 byte order mark")
    need(raw_sc.decode("utf-16").splitlines()[0].split("\t") == ["类别", "名称", "地址", "办公时间", "纬度", "经度"], "the /hks/ offices file is no longer tab separated UTF-16")


# --------------------------------------------------------------------------- HKMA: banking for the public, HIBOR tenors, best lending rate
HKMA_PUBLIC = "https://api.hkma.gov.hk/public/"
ISO_DATE = r"\d{4}-\d\d-\d\d"


def hkma_public(path: str, empty_ok: bool = False):
    """Records of any HKMA API under /public/. hkma() above only covers market-data-and-statistics."""
    d = fetch_json(HKMA_PUBLIC + path)
    need(d.get("header", {}).get("success") is True, f"{path}: {d.get('header')}")
    recs = d["result"]["records"]
    need(d["result"]["datasize"] == len(recs), f"{path}: datasize {d['result']['datasize']} but {len(recs)} records")
    need(recs or empty_ok, f"{path}: no records ({d['header']})")
    return recs




@check("hk-finance", "HIBOR all tenors, HONIA and the discontinued series")
def _():
    path = "monthly-statistical-bulletin/er-ir/hk-interbank-ir-daily"
    tenors = ["ir_overnight", "ir_1w", "ir_1m", "ir_3m", "ir_6m", "ir_12m"]
    recs = hkma(path + "?segment=hibor.fixing&pagesize=2")
    need(set(first(recs, "hibor.fixing")) == {"end_of_day", "ir_9m", *tenors}, f"hibor.fixing fields changed: {sorted(recs[0])}")
    need(recs[0]["end_of_day"] > recs[1]["end_of_day"], "default order is no longer newest first")
    newest = recs[0]
    need(re.fullmatch(ISO_DATE, newest["end_of_day"]), f"end_of_day format: {newest['end_of_day']}")
    for t in tenors:
        need(isinstance(newest[t], (int, float)) and -1 < newest[t] < 30, f"{t}={newest[t]!r} is not a percentage per annum")
    need(newest["ir_9m"] is None, "ir_9m has a value again; hk-finance says it is null since April 2014")
    age = (HK_TODAY - dt.date.fromisoformat(newest["end_of_day"])).days
    need(0 <= age < 100, f"newest HIBOR fixing is {age} days old; hk-finance describes monthly batches")
    honia = hkma(path + "?segment=honia&pagesize=1")
    need(set(first(honia, "honia")) == {"end_of_day", "ir_overnight"}, f"honia fields changed: {sorted(honia[0])}")
    need(hkma(path + "?segment=hibor&pagesize=1")[0]["end_of_day"] == "2012-12-31", "segment=hibor is no longer the series that ended in 2012")
    # fields= and column/filter, and the claim that the liquidity series carries the same 1-month fixing.
    day = newest["end_of_day"]
    same = hkma(f"daily-monetary-statistics/daily-figures-interbank-liquidity?column=end_of_date&filter={day}&fields=end_of_date,hibor_fixing_1m")
    need(len(same) == 1 and set(same[0]) == {"end_of_date", "hibor_fixing_1m"}, f"column/filter or fields no longer work: {same[:2]}")
    need(same[0]["hibor_fixing_1m"] == newest["ir_1m"], f"{day}: liquidity hibor_fixing_1m {same[0]['hibor_fixing_1m']} != ir_1m {newest['ir_1m']}")
    ranged = hkma(path + "?segment=hibor.fixing&choose=end_of_day&from=2014-03-31&to=2014-04-01&fields=end_of_day,ir_9m&sortby=end_of_day&sortorder=asc")
    need([r["end_of_day"] for r in ranged] == ["2014-03-31", "2014-04-01"] and ranged[0]["ir_9m"] is not None and ranged[1]["ir_9m"] is None,
         f"9-month fixing did not stop on 1 April 2014 as documented: {ranged}")


@check("hk-finance", "bank branch and ATM lists")
def _():
    common = ["district", "bank_name", "address", "service_hours", "latitude", "longitude", "barrier-free_access", "barrier-free_access_code"]
    atm_only = ["type_of_machine", "function", "currencies_supported", "network", "function_code"]
    for kind, keys in (("branch", [*common, "branch_name"]), ("atm", [*common, *atm_only])):
        base = f"bank-svf-info/banks-{kind}-locator"
        for lang in ("en", "tc", "sc"):
            rec = first(hkma_public(f"{base}?lang={lang}&pagesize=3"), f"{kind} {lang}")
            need(set(rec) == set(keys), f"{kind} {lang}: fields changed: {sorted(rec)}")
            need(isinstance(rec["latitude"], str) and isinstance(rec["longitude"], str), f"{kind}: coordinates are no longer strings")
        need(rejected(HKMA_PUBLIC + base + "?pagesize=1"), f"{kind}: a request without lang was not rejected with HTTP 400")
        # Latitude band, as the skill recommends for "near me".
        band = hkma_public(f"{base}?lang=tc&pagesize=1000&choose=latitude&from=22.27&to=22.29&fields=bank_name,address,latitude,longitude")
        need(len(band) < 1000, f"{kind}: the 22.27-22.29 band no longer fits in one page")
        need(all(set(r) == {"bank_name", "address", "latitude", "longitude"} for r in band), f"{kind}: fields= did not limit the fields")
        need(all(22.27 <= float(r["latitude"]) <= 22.29 for r in band), f"{kind}: choose=latitude did not filter")
        need(sum(in_hong_kong(r["latitude"], r["longitude"]) for r in band) > len(band) * 0.95, f"{kind}: many coordinates are outside Hong Kong")
        # District filter with the two Chinese spellings, sent URL-encoded.
        spellings = urllib.parse.quote("元朗區,元朗")
        yl = hkma_public(f"{base}?lang=tc&pagesize=1000&column=district&filter={spellings}&fields=district")
        need({r["district"] for r in yl} == {"元朗區", "元朗"}, f"{kind}: district spellings for Yuen Long changed: {sorted({r['district'] for r in yl})}")
        bank = hkma_public(f"{base}?lang=en&pagesize=1000&column=bank_name&filter=hang%20seng%20bank%20limited&fields=bank_name")
        need({r["bank_name"] for r in bank} == {"Hang Seng Bank Limited"}, f"{kind}: bank_name filter is no longer an exact, case-insensitive match")
        none = hkma_public(f"{base}?lang=en&pagesize=5&column=bank_name&filter=No%20Such%20Bank", empty_ok=True)
        need(none == [], f"{kind}: a filter that matches nothing returned records")
    atm = "bank-svf-info/banks-atm-locator"
    page = hkma_public(f"{atm}?lang=en&pagesize=1000&fields=type_of_machine,currencies_supported,function_code,barrier-free_access_code")
    need({r["type_of_machine"] for r in page} == {"Automatic Teller Machine"}, f"type_of_machine values: {sorted({str(r['type_of_machine']) for r in page})}")
    need(all(r["function_code"] is None and r["barrier-free_access_code"] is None for r in page), "the *_code fields now carry values; document them")
    need(any("RMB" in (r["currencies_supported"] or "") for r in page), "no ATM record mentions RMB in currencies_supported")
    need(hkma_public(f"{atm}?lang=tc&pagesize=1&offset=2000&fields=currencies_supported"), "the ATM list is no longer more than two pages of 1000")
    rmb = hkma_public(f"{atm}?lang=tc&pagesize=1000&fields=currencies_supported")
    need(any("人民幣" in (r["currencies_supported"] or "") for r in rmb), "lang=tc no longer writes 人民幣 in currencies_supported")


@check("hk-finance", "reported bank scams and the scam alert feed")
def _():
    path = "bank-svf-info/fraudulent-bank-scams"
    keys = {"issue_date", "alleged_name", "scam_type", "pr_url", "fraud_website_address"}
    recs = hkma_public(path + "?lang=en&pagesize=1000")
    need(len(recs) == 1000, f"expected a full page of 1000, got {len(recs)}")
    need(all(set(r) == keys for r in recs), f"fields changed: {sorted(recs[0])}")
    dates = [r["issue_date"] for r in recs]
    need(all(re.fullmatch(ISO_DATE, d) for d in dates) and dates == sorted(dates, reverse=True), "issue_date is not YYYY-MM-DD, newest first")
    age = (HK_TODAY - dt.date.fromisoformat(dates[0])).days
    need(0 <= age < 120, f"newest scam record is {age} days old")
    addresses = [r["fraud_website_address"] for r in recs if r["fraud_website_address"]]
    need(len(addresses) > 500, "most records no longer carry fraud_website_address")
    need(sum("[.]" in a for a in addresses) > len(addresses) * 0.8, "addresses are no longer written with [.]; update the matching recipe")
    need(any(";" in a for a in addresses), "no record holds several addresses separated by ';' any more")
    need(any(r["alleged_name"] and r["scam_type"] and str(r["pr_url"]).startswith("http") for r in recs), "no record has a name, type and press release link")
    need(len(hkma_public(path + "?lang=en&pagesize=1000&offset=2000")) > 0, "the list is shorter than 2000 records")
    oldest = hkma_public(path + "?lang=en&pagesize=1&sortby=issue_date&sortorder=asc")
    need(oldest[0]["issue_date"].startswith("2003"), f"the list no longer goes back to 2003: {oldest[0]['issue_date']}")
    tc = hkma_public(path + "?lang=tc&pagesize=20&fields=issue_date,scam_type")
    need(any(re.search(r"[一-鿿]", r["scam_type"] or "") for r in tc), "lang=tc did not return Chinese scam_type text")
    need(rejected(HKMA_PUBLIC + path + "?lang=sc&pagesize=1"), "lang=sc is now accepted; hk-finance says en or tc")
    need(rejected(HKMA_PUBLIC + path + "?pagesize=1"), "a request without lang was not rejected with HTTP 400")
    for lang, fmt in (("en", r"\d\d/\d\d/\d{4}"), ("tc", ISO_DATE), ("sc", ISO_DATE)):
        feed = hkma_public(f"scam-alert?lang={lang}&pagesize=20")
        for r in feed:
            has_keys(r, ["title", "link", "date"], f"scam-alert {lang}")
            need(re.fullmatch(fmt, r["date"]), f"scam-alert {lang}: date {r['date']!r} does not match the documented format")
            need(r["link"].startswith("https://www.hkma.gov.hk/"), f"scam-alert {lang}: unexpected link {r['link']}")
    en = hkma_public("scam-alert?lang=en&pagesize=20")
    as_iso = [f"{r['date'][6:]}-{r['date'][3:5]}-{r['date'][:2]}" for r in en]
    need(as_iso == sorted(as_iso, reverse=True), "scam-alert feed is no longer newest first")


@check("hk-finance", "coin cart schedule")
def _():
    path = "coin-cart-schedule"
    keys = {"start_date", "end_date", "cart_no", "district", "address", "latitude", "longitude", "remarks"}
    # An empty schedule would be a new case: the skill says the current and coming weeks are listed.
    recs = hkma_public(path + "?lang=en&sortby=start_date&sortorder=asc")
    for r in recs:
        need(set(r) == keys, f"fields changed: {sorted(r)}")
        need(re.fullmatch(ISO_DATE, r["start_date"]) and re.fullmatch(ISO_DATE, r["end_date"]) and r["start_date"] <= r["end_date"],
             f"dates: {r['start_date']} to {r['end_date']}")
        need(isinstance(r["cart_no"], int), f"cart_no {r['cart_no']!r} is not a number")
        need(r["district"] and r["district"].strip(), "district is empty")
        if r["address"] is None:
            # A week the cart does not run (Lunar New Year 2027): `district` holds the notice
            # (`Service suspended`), `address` is null and `remarks` gives the reason.
            need(r["remarks"] and r["latitude"] is None and r["longitude"] is None,
                 f"null address without a reason or with coordinates: {r}")
        else:
            need(r["address"].strip(), "address is empty")
        if r["latitude"] is not None or r["longitude"] is not None:
            need(isinstance(r["latitude"], (int, float)) and in_hong_kong(r["latitude"], r["longitude"]), f"coordinates {r['latitude']},{r['longitude']}")
    starts = [r["start_date"] for r in recs]
    need(starts == sorted(starts), "sortby=start_date&sortorder=asc no longer sorts")
    need(max(r["end_date"] for r in recs) >= str(HK_TODAY), f"the schedule ends before today: {starts}")
    need(len(recs) < 100, f"{len(recs)} records; the skill says only a few weeks are listed")
    default = hkma_public(path + "?lang=en")
    need(default[0]["start_date"] == max(starts), "default order is no longer latest week first")
    tc = hkma_public(path + "?lang=tc&pagesize=5")
    need(re.search(r"[一-鿿]", tc[0]["district"]), "lang=tc did not return Chinese text")
    need(hkma_public(path + "?lang=sc&pagesize=1"), "lang=sc returned nothing")
    need(rejected(HKMA_PUBLIC + path), "a request without lang was not rejected with HTTP 400")


@check("hk-finance", "SVF licensee register")
def _():
    path = "bank-svf-info/register-svf-licensees"
    for segment, pattern in (("SVFLic", r"SVF\d+"), ("LBIssuingSVF", r"SVFB\d+"), ("LBNotIssuingSVF", r"SVFB\d+")):
        for lang in ("en", "tc"):
            recs = hkma_public(f"{path}?lang={lang}&segment={segment}&pagesize=1000")
            for r in recs:
                need(set(r) == {"name", "local_address", "licence_no", "effective_date", "latitude", "longitude"}, f"{segment}: fields changed: {sorted(r)}")
                need(re.fullmatch(pattern, r["licence_no"]), f"{segment}: licence_no {r['licence_no']!r}")
                need(re.fullmatch(ISO_DATE, r["effective_date"]), f"{segment}: effective_date {r['effective_date']!r}")
                need(r["name"] and r["local_address"], f"{segment}: name or local_address is empty")
                need(r["latitude"] is None or isinstance(r["latitude"], (int, float)), f"{segment}: latitude {r['latitude']!r} is not a number")
    need(rejected(HKMA_PUBLIC + path + "?lang=en"), "a request without segment was not rejected with HTTP 400")
    need(rejected(HKMA_PUBLIC + path + "?lang=sc&segment=SVFLic"), "lang=sc is now accepted; hk-finance says en or tc")


@check("hk-mortgage", "best lending rate")
def _():
    path = "monthly-statistical-bulletin/er-ir/hkd-ir-effdates"
    deposit = ["dr_1w", "dr_1m", "dr_3m", "dr_6m", "dr_12m", "savings_deposit_rate"]
    recs = hkma(path + "?pagesize=3")
    need(set(first(recs, "records")) == {"effect_date", "best_lending_rate", *deposit}, f"fields changed: {sorted(recs[0])}")
    need(recs[0]["effect_date"] > recs[1]["effect_date"] > recs[2]["effect_date"], "default order is no longer newest first")
    for r in recs:
        need(re.fullmatch(ISO_DATE, r["effect_date"]) and r["effect_date"] <= str(HK_TODAY), f"effect_date {r['effect_date']!r}")
        need(isinstance(r["best_lending_rate"], (int, float)) and 0 < r["best_lending_rate"] < 25, f"best_lending_rate {r['best_lending_rate']!r}")
        need(all(r[k] is None for k in deposit), "deposit rate fields carry values again; hk-mortgage says they are null after May 2001")
    slim = hkma(path + "?pagesize=1&fields=effect_date,best_lending_rate")
    need(slim[0] == {"effect_date": recs[0]["effect_date"], "best_lending_rate": recs[0]["best_lending_rate"]}, f"fields= did not limit the record: {slim[0]}")
    # History does not change: the rate in force at the end of 2024 took effect on 20 December 2024.
    past = hkma(path + "?choose=effect_date&from=1971-01-01&to=2024-12-31&pagesize=1")
    need(past[0]["effect_date"] == "2024-12-20" and past[0]["best_lending_rate"] == 5.25, f"rate in force on 2024-12-31: {past[0]}")
    oldest = hkma(path + "?pagesize=1&sortby=effect_date&sortorder=asc")
    need(oldest[0]["effect_date"].startswith("1971") and oldest[0]["savings_deposit_rate"] is not None, f"oldest record: {oldest[0]}")
    last_deposit = hkma(path + "?choose=effect_date&from=2001-01-01&to=2002-12-31&pagesize=100")
    need(max(r["effect_date"] for r in last_deposit if r["savings_deposit_rate"] is not None) < "2001-06",
         "a savings deposit rate appears after May 2001")


# --------------------------------------------------------------------------- tax
IRD = "https://www.ird.gov.hk/datagovhk/{}.csv"
IRD_COLUMNS = {
    "allowance": ["Assessment_Year", "Basic", "Married_Person", "Child", "Child_newborn", "Dependent_Brother_Sister", "Dependent_Parent_60",
                  "Dependent_Parent_55", "Additional_Dependent_Parent_60", "Additional_Dependent_Parent_55", "Personal_Disability_Allowance",
                  "Single_Parent", "Disabled_Dependant"],
    "deduction": ["Assessment_Year", "Self_Education_Expenses", "Elderly_Residential_Care_Expenses", "Home_Loan_Interest_Basic_Deduction",
                  "Home_Loan_Interest_Additional_Deduction", "Mandatory_Contributions_to_Recognized_Retirement_Schemes", "VHIS", "TVC",
                  "Domestic_Rents_Basic_Deduction", "Domestic_Rents_Additional_Deduction", "Approved_Charitable_Donations",
                  "Assisted_Reproductive_Service_Expenses"],
    "tax_rate": ["Assessment_Year", "NCI_first", "rate_first", "tax_first", "NCI_next_1", "rate_next_1", "tax_next_1", "NCI_next_2",
                 "rate_next_2", "tax_next_2", "NCI_next_3", "rate_next_3", "tax_next_3", "remainder_rate", "net_income_1", "standard_rate_1",
                 "tax_standard_rate_1", "remainder_standard_rate"],
    "tax_reduction": ["Assessment_Year", "Tax_Reduction_p", "Max_Amt", "Salaries_tax", "Profits_tax", "Personal_Assessment"],
}
# "N.A. before" statements in hk-tax/SKILL.md: column -> first year of assessment that has a value.
IRD_STARTS = {
    "allowance": {"Personal_Disability_Allowance": "2018/19"},
    "deduction": {"VHIS": "2019/20", "TVC": "2019/20", "Domestic_Rents_Basic_Deduction": "2022/23", "Domestic_Rents_Additional_Deduction": "2024/25",
                  "Home_Loan_Interest_Additional_Deduction": "2024/25", "Assisted_Reproductive_Service_Expenses": "2024/25"},
    "tax_rate": {"NCI_next_3": "2018/19", "rate_next_3": "2018/19", "tax_next_3": "2018/19", "net_income_1": "2024/25",
                 "tax_standard_rate_1": "2024/25", "remainder_standard_rate": "2024/25"},
    "tax_reduction": {},
}


def ird_table(name: str) -> list[dict[str, str]]:
    """One IRD file, checked for the format hk-tax/SKILL.md describes. Rows come newest year first."""
    raw = fetch(IRD.format(name))
    need(not raw.startswith(b"\xef\xbb\xbf"), f"{name}: the file now starts with a byte order mark")
    need(raw.isascii(), f"{name}: the file is no longer plain ASCII")
    need(b"\r\n" in raw and len(raw) < 20_000, f"{name}: line endings or size changed ({len(raw)} bytes)")
    lines = raw.decode("ascii").splitlines()
    need(lines[0].split(",") == IRD_COLUMNS[name], f"{name}: header changed: {lines[0]}")
    rows = list(csv.DictReader(io.StringIO("\n".join(lines))))
    years = [r["Assessment_Year"] for r in rows]
    for y in years:
        need(re.fullmatch(r"\d{4}/\d\d", y) and int(y[5:]) == (int(y[:4]) + 1) % 100, f"{name}: Assessment_Year {y!r} is not YYYY/YY")
    starts = [int(y[:4]) for y in years]
    need(starts == list(range(starts[0], starts[0] - len(starts), -1)), f"{name}: years are not consecutive, newest first: {years}")
    need(years[-1] == "2009/10", f"{name}: the oldest year is {years[-1]}, not 2009/10")
    for r in rows:
        for col, value in r.items():
            ok = r"T|F" if col in ("Salaries_tax", "Profits_tax", "Personal_Assessment") else r"\d+|\d+(\.\d+)?%|N\.A\."
            need(col == "Assessment_Year" or re.fullmatch(ok, value or ""), f"{name} {r['Assessment_Year']}: {col}={value!r}")
            first_year = IRD_STARTS[name].get(col)
            if first_year:
                need((value == "N.A.") == (r["Assessment_Year"] < first_year), f"{name} {r['Assessment_Year']}: {col}={value!r}; documented as N.A. before {first_year}")
            elif col != "Assessment_Year":
                need(value != "N.A.", f"{name} {r['Assessment_Year']}: {col} is N.A.; hk-tax does not document that")
    return rows


@check("hk-tax", "allowances, deductions, tax rates and tax reduction by year of assessment")
def _():
    listed = (ROOT / "hk-tax" / "SKILL.md").read_text(encoding="utf-8")
    tables = {name: ird_table(name) for name in IRD_COLUMNS}
    for name, columns in IRD_COLUMNS.items():
        for col in columns:
            need(f"`{col}`" in listed, f"{name}: column {col} is not described in hk-tax/SKILL.md")
    # Freshness: the three main files share their newest year, at most one behind the current year of assessment.
    current = HK_TODAY.year if HK_TODAY.month >= 4 else HK_TODAY.year - 1
    newest = {name: int(rows[0]["Assessment_Year"][:4]) for name, rows in tables.items()}
    need(newest["allowance"] == newest["deduction"] == newest["tax_rate"], f"newest years differ: {newest}")
    need(newest["allowance"] >= current - 1, f"newest year {tables['allowance'][0]['Assessment_Year']} is more than a year behind {current}")
    need(newest["allowance"] - newest["tax_reduction"] in (0, 1), f"tax_reduction.csv is not 0 or 1 year behind: {newest}")
    for r in tables["allowance"]:
        need(r["Basic"].isdigit() and r["Married_Person"].isdigit() and r["Child"].isdigit(), f"{r['Assessment_Year']}: an allowance is not a whole dollar amount")
    for r in tables["deduction"]:
        need(r["Approved_Charitable_Donations"].endswith("%"), f"{r['Assessment_Year']}: Approved_Charitable_Donations is not a percentage")
        need(r["Self_Education_Expenses"].isdigit(), f"{r['Assessment_Year']}: Self_Education_Expenses is not an amount")
    for r in tables["tax_rate"]:
        year = r["Assessment_Year"]
        for band in ("first", "next_1", "next_2", "next_3"):
            if r[f"NCI_{band}"] == "N.A.":
                continue
            need(r[f"rate_{band}"].endswith("%"), f"{year}: rate_{band} has no percent sign")
            # NCI_* is the width of a band and tax_* the tax on a full band, as the skill's estimate assumes.
            need(round(int(r[f"NCI_{band}"]) * float(r[f"rate_{band}"].rstrip("%")) / 100) == int(r[f"tax_{band}"]), f"{year}: tax_{band} is not NCI_{band} x rate_{band}")
        need(r["remainder_rate"].endswith("%") and r["standard_rate_1"].endswith("%"), f"{year}: remainder_rate or standard_rate_1 has no percent sign")
        if r["net_income_1"] != "N.A.":
            need(round(int(r["net_income_1"]) * float(r["standard_rate_1"].rstrip("%")) / 100) == int(r["tax_standard_rate_1"]),
                 f"{year}: tax_standard_rate_1 is not net_income_1 x standard_rate_1")
            need(r["remainder_standard_rate"].endswith("%"), f"{year}: remainder_standard_rate has no percent sign")
    for r in tables["tax_reduction"]:
        need(r["Tax_Reduction_p"].endswith("%") and r["Max_Amt"].isdigit(), f"{r['Assessment_Year']}: tax reduction {r['Tax_Reduction_p']!r}, {r['Max_Amt']!r}")
    # History does not change: one fixed row, so a re-issued file with shifted columns is noticed.
    y2324 = {name: next(r for r in rows if r["Assessment_Year"] == "2023/24") for name, rows in tables.items()}
    need(y2324["allowance"]["Basic"] == "132000" and y2324["tax_rate"]["standard_rate_1"] == "15%" and y2324["tax_reduction"]["Max_Amt"] == "3000"
         and y2324["deduction"]["Mandatory_Contributions_to_Recognized_Retirement_Schemes"] == "18000", f"2023/24 figures changed: {y2324}")


# --------------------------------------------------------------------------- statistics
CSD = "https://www.censtatd.gov.hk/api/get.php"
CSD_DICT = "https://www.censtatd.gov.hk/data/en/table_{}_lang.json"
CKAN = "https://data.gov.hk/en-data/api/3/action/"
LZ_KEY = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-$"
# Presentation codes and the svDesc text the API returns for them (lang=en).
_IDX = {"Raw_1dp_idx_n": "Index", "YoY_1dp_%_s": "Year-on-year % change", "MoM_1dp_%_s": "Month-to-month % change"}
_RATE = {"Rate_1dp_%_n": "(%)"}
_K = {"Raw_K_1dp_per_n": "No. ('000)"}
_YOY = {"YoY_1dp_%_s": "Year-on-year % change"}
_HKDM = {"Raw_M_hkd_d": "HK$ million"}
_HKD = {"Raw_hkd_d": "HK$"}
# table id: (title, 標題, freq values, dimensions, {sv: (variable name, {sp: svDesc})}), as hk-statistics documents them
CSD_TABLES = {
    "110-01001": ("Population by sex and age group", "按性別及年齡組別劃分的人口", {"H"}, ["SEX", "AGE"], {
        "POP": ("Population", {"Raw_K_1dp_per_n": "Number ('000)", "Prop_1dp_%_n": "% of total population"})}),
    "510-60001": ("Consumer Price Indices (October 2019 – September 2020 = 100)", "消費物價指數（2019年10月至2020年9月 = 100）", {"M", "Y"}, [], {
        "CC_CM_1920": ("Composite Consumer Price Index", _IDX), "A_CM_1920": ("Consumer Price Index (A)", _IDX),
        "B_CM_1920": ("Consumer Price Index (B)", _IDX), "C_CM_1920": ("Consumer Price Index (C)", _IDX)}),
    "210-06101": ("Statistics on labour force, employment, unemployment and underemployment",
                  "勞動人口、就業人口、失業人口及就業不足人口的統計數字", {"M3M", "Y"}, ["SEX"], {
        "SAUR": ("Unemployment rate (seasonally adjusted)", _RATE), "UR": ("Unemployment rate", _RATE), "UE": ("Unemployed persons", _K),
        "UDR": ("Underemployment rate", _RATE), "UDE": ("Underemployed persons", _K), "LF": ("Labour force", {**_K, **_YOY}),
        "LFPR": ("Labour force participation rate", _RATE), "EM": ("Employed persons", _K)}),
    "310-31001": ("Gross Domestic Product (GDP), implicit price deflator of GDP and per capita GDP",
                  "本地生產總值、本地生產總值內含平減物價指數及按人口平均計算的本地生產總值", {"Q", "Y"}, [], {
        "CUR": ("GDP at current market prices", {**_HKDM, **_YOY}), "CON": ("GDP in chained (2024) dollars", {**_HKDM, **_YOY}),
        "SA1": ("Seasonally adjusted GDP in chained (2024) dollars", {"QoQ_1dp_%_s": "Quarter-to-quarter % change"}),
        "DEF": ("Implicit price deflator of GDP", {"Raw_1dp_idx_n": "Index (Year 2024=100)", **_YOY}),
        "CURPGDP": ("Per capita GDP at current market prices", {**_HKD, **_YOY}),
        "CONPGDP": ("Per capita GDP in chained (2024) dollars", {**_HKD, **_YOY})}),
    "410-50001": ("External merchandise trade aggregate figures", "對外商品貿易總計數字", {"M", "Y"}, [], {
        "VAL_IM": ("Imports", {**_HKDM, **_YOY}), "VAL_TX": ("Total exports", {**_HKDM, **_YOY}),
        "VAL_TT": ("Total trade", _HKDM), "BAL": ("Merchandise trade balance", _HKDM)}),
    "130-06606": ("Median monthly household income by household size", "按住戶人數劃分的家庭住戶每月入息中位數", {"Q", "Y"}, ["HHSIZE"], {
        "MED_DH_INC": ("Median monthly household income", _HKD)}),
    "210-06314": ("Median monthly employment earnings of employed persons by age and sex",
                  "按年齡及性別劃分的就業人士每月就業收入中位數", {"M3M", "Y"}, ["AGE", "SEX"], {
        "MDNMEEEM": ("Median monthly employment earnings of employed persons", _HKD)}),
}
CSD_PERIOD = {"Y": r"\d{4}", "H": r"\d{4}(06|12)", "Q": r"\d{4}(03|06|09|12)", "M": r"\d{4}(0[1-9]|1[0-2])", "M3M": r"\d{4}(0[1-9]|1[0-2])"}
# Dimension codes listed in the skill ("" is the total).
CSD_CODES = {
    ("110-01001", "SEX"): {"M", "F"}, ("210-06101", "SEX"): {"M", "F"}, ("210-06314", "SEX"): {"M", "F"},
    ("110-01001", "AGE"): {f"{a}-{a + 4}" for a in range(0, 85, 5)} | {"85_and_over"},
    ("210-06314", "AGE"): {"15-24", "25-34", "35-44", "45-54", "55-59", "60_and_over"},
    ("130-06606", "HHSIZE"): {"1", "2", "3", "4", "5", "5_and_over", "6_and_over"},
}


def lz_uri(text: str) -> str:
    """LZ-String compressToEncodedURIComponent: how the C&SD site encodes the `param` query. Same code as in hk-statistics."""
    bits, seen, fresh, w, width, room = [], {}, set(), "", 2, 2

    def put(value, n):
        for _ in range(n):
            bits.append(value & 1)
            value >>= 1

    def tick():
        nonlocal width, room
        room -= 1
        if room == 0:
            room, width = 1 << width, width + 1

    def out(w):
        if w in fresh:
            fresh.discard(w)
            wide = ord(w) > 255
            put(int(wide), width)
            put(ord(w), 16 if wide else 8)
            tick()
        else:
            put(seen[w], width)
        tick()

    for c in text:
        if c not in seen:
            seen[c] = len(seen) + 3
            fresh.add(c)
        if w + c in seen:
            w += c
        else:
            out(w)
            seen[w + c] = len(seen) + 3
            w = c
    if w:
        out(w)
    put(2, width)
    bits += [0] * (6 - len(bits) % 6)
    return "".join(LZ_KEY[int("".join(map(str, bits[i:i + 6])), 2)] for i in range(0, len(bits), 6))


def csd_query(table: str, sv: dict, cv: dict, start: str, lang: str = "en") -> dict:
    """A form 2 (param) call. Returns the whole answer after checking that the server decoded the query."""
    query = {"cv": cv, "sv": sv, "period": {"start": start}, "id": table, "lang": lang}
    d = fetch_json(f"{CSD}?id={table}&lang={lang}&param={lz_uri(json.dumps(query))}")
    has_keys(d, ["header"], f"{table} answer")
    status = d["header"].get("status", {})
    need(status.get("name") == "Success" and status.get("code") == 0, f"{table}: {status}")
    echo = dict(status.get("param") or {})
    echo["cv"] = echo.get("cv") or {}  # an empty cv object comes back as []
    need(echo == query, f"{table}: status.param does not echo the query: {status.get('param')}")
    return d


def no_years(text: str) -> str:
    """Base and reference years in C&SD titles move when a series is rebased; the skill says so."""
    return re.sub(r"\b(19|20)\d\d\b", "YYYY", text)


@check("hk-statistics", "headline tables: small queries return the documented series")
def _():
    # Seven calls of 5 to 110 KB each (about 280 KB in all): every documented series, totals only, from two years back.
    listed = (ROOT / "hk-statistics" / "SKILL.md").read_text(encoding="utf-8")
    for table, (title, _zh, freqs, dims, series) in CSD_TABLES.items():
        need(f"| `{table}` | {title} |" in listed, f"{table} with its title is not in hk-statistics/SKILL.md")
        d = csd_query(table, {sv: list(sps) for sv, (_, sps) in series.items()}, {dim: [] for dim in dims}, f"{YEAR - 2}01")
        head, rows = d["header"], d.get("dataSet")
        has_keys(head, ["title", "tablenote", "source", "count"], f"{table} header")
        need(no_years(head["title"]) == no_years(title), f"{table}: title is now {head['title']!r}")
        need(isinstance(rows, list) and rows and head["count"]["noOfRecords"] == len(rows), f"{table}: dataSet and count.noOfRecords disagree")
        want = ["freq", "period", "sv", "svDesc", "figure", "sd_value"] + dims + [f"{dim}Desc" for dim in dims]
        pairs = set()
        for row in rows:
            need(sorted(row) == sorted(want), f"{table}: row keys {sorted(row)}")
            need(row["freq"] in freqs, f"{table}: undocumented freq {row['freq']!r}")
            need(re.fullmatch(CSD_PERIOD[row["freq"]], row["period"]), f"{table}: period {row['period']!r} for freq {row['freq']}")
            for dim in dims:
                need(row[dim] == "" and row[f"{dim}Desc"] == "Total", f"{table}: cv {dim}=[] returned {row[dim]!r} / {row[dim + 'Desc']!r}")
            pairs.add((row["sv"], no_years(row["svDesc"])))
            number = isinstance(row["figure"], (int, float)) and not isinstance(row["figure"], bool)
            need(number or (row["figure"] == "" and row["sd_value"]), f"{table}: figure {row['figure']!r} with sd_value {row['sd_value']!r}")
            for mark in filter(None, row["sd_value"].split(",")):
                need(any(note.startswith(mark + " ") for note in head["tablenote"]), f"{table}: mark {mark!r} is not explained in tablenote")
        documented = {(sv, no_years(text)) for sv, (_, sps) in series.items() for text in sps.values()}
        need(pairs == documented, f"{table}: series differ from the skill: {sorted(pairs ^ documented)}")
        need({row["freq"] for row in rows} == freqs, f"{table}: freq values {sorted({row['freq'] for row in rows})}, documented {sorted(freqs)}")
        latest = max(row["period"] for row in rows if row["freq"] != "Y")
        need(latest >= f"{YEAR - 1}01", f"{table}: latest period is {latest}")
        for sv, (name, sps) in series.items():
            need(f"| `{sv}` | {name} |" in listed, f"{table}: `{sv}` ({name}) is not in the skill's series table")
            for sp, text in sps.items():
                need(f"`{sp}`" in listed and f"`{text}`" in listed, f"{table}: {sp} or {text!r} is not in hk-statistics/SKILL.md")
        if table == "210-06101":  # the skill says SAUR has no annual figure
            need(all(r["figure"] == "" for r in rows if r["sv"] == "SAUR" and r["freq"] == "Y"), "SAUR now has annual figures; update hk-statistics")
        if table == "310-31001":  # the skill says per capita GDP is annual only
            need(all(r["figure"] == "" for r in rows if r["sv"] in ("CURPGDP", "CONPGDP") and r["freq"] == "Q"),
                 "per capita GDP now has quarterly figures; update hk-statistics")


@check("hk-statistics", "query rules, errors, Chinese titles and the full series form")
def _():
    listed = (ROOT / "hk-statistics" / "SKILL.md").read_text(encoding="utf-8")
    rate, recent = {"UR": ["Rate_1dp_%_n"]}, f"{YEAR - 1}01"
    women = csd_query("210-06101", rate, {"SEX": ["F"]}, recent)["dataSet"]
    need({r["SEX"] for r in women} == {"", "F"}, f"cv SEX=['F'] returned codes {sorted({r['SEX'] for r in women})}")
    need(all("SEX" not in r for r in csd_query("210-06101", rate, {}, recent)["dataSet"]), "a dimension left out of cv still has its columns")
    need(csd_query("210-06101", {"UR": []}, {"SEX": []}, recent).get("dataSet") == [], "an empty sp list returned rows")
    annual = csd_query("510-60001", {"CC_CM_1920": ["YoY_1dp_%_s"]}, {}, str(YEAR - 2))["dataSet"]
    need(annual and all(r["freq"] == "Y" for r in annual), "a 4-digit start no longer returns annual rows only")
    size4 = csd_query("130-06606", {"MED_DH_INC": ["Raw_hkd_d"]}, {"HHSIZE": ["4"]}, recent)["dataSet"]
    need({str(r["HHSIZE"]) for r in size4} == {"", "4"}, "HHSIZE=['4'] did not return the total and the 4-person rows")
    for table, (_title, zh, *_rest) in CSD_TABLES.items():
        series = CSD_TABLES[table][4]
        sv = next(iter(series))
        tc = csd_query(table, {sv: list(series[sv][1])[:1]}, {dim: [] for dim in CSD_TABLES[table][3]}, recent, "tc")
        need(no_years(tc["header"]["title"]) == no_years(zh), f"{table}: lang=tc title is {tc['header']['title']!r}")
        need(zh in listed, f"{table}: Chinese title is not in hk-statistics/SKILL.md")

    def failure(url: str) -> list[str]:
        d = fetch_json(url)
        status = d["header"]["status"]
        need(status["name"] == "Fail" and status["code"] == 1 and "dataSet" not in d, f"{url}: expected a Fail answer, got {status}")
        return status["message"]

    need("Table ID (999-99999) is not defined" in failure(f"{CSD}?id=999-99999&lang=en&full_series=1"), "wrong table id: message changed")
    need(failure(f"{CSD}?id=130-06606&lang=en") == ["Parameter is not defined"], "no full_series or param: message changed")
    bad = {"cv": {}, "sv": {"XXX": ["Raw_hkd_d"]}, "period": {"start": recent}, "id": "130-06606", "lang": "en"}
    need("Statistic code (XXX) is not defined" in failure(f"{CSD}?id=130-06606&lang=en&param={lz_uri(json.dumps(bad))}"), "wrong sv: message changed")
    # Form 1 on the smallest headline table, about 430 KB. The larger tables (up to 3.5 MB) are only called through form 2,
    # which keeps the three hk-statistics checks to about 1 MB in all.
    full = fetch_json(f"{CSD}?id=130-06606&lang=en&full_series=1")
    need(full["header"]["status"]["name"] == "Success" and "param" not in full["header"]["status"], "full_series answer changed")
    rows = full["dataSet"]
    need(len(rows) > 1000 and full["header"]["count"]["noOfRecords"] == len(rows), f"full series has {len(rows)} rows")
    codes = {str(r["HHSIZE"]) for r in rows}
    need(codes == CSD_CODES[("130-06606", "HHSIZE")] | {""}, f"HHSIZE codes {sorted(codes)}")
    need(all(f"`{c}`" in listed for c in codes if c), "an HHSIZE code is not in hk-statistics/SKILL.md")
    need({r["freq"] for r in rows} == {"Q", "Y"} and min(r["period"] for r in rows) < "1990", "full series no longer goes back to the 1980s")


@check("hk-statistics", "table dictionaries match the documented codes")
def _():
    # Seven files of 18 to 30 KB: the source of the variable names in the skill.
    for table, (title, _zh, _freqs, dims, series) in CSD_TABLES.items():
        d = fetch_json(CSD_DICT.format(table))
        has_keys(d, ["tb_title", "sv_list", "cv_list"], f"{table} dictionary")
        need(no_years(d["tb_title"]) == no_years(title), f"{table}: dictionary title {d['tb_title']!r}")
        need(set(d["sv_list"]) == set(series), f"{table}: variables {sorted(d['sv_list'])}, documented {sorted(series)}")
        for sv, (name, sps) in series.items():
            entry = d["sv_list"][sv]
            need(no_years(entry["def_stat_desc"]) == no_years(name), f"{table}.{sv}: named {entry['def_stat_desc']!r}")
            got = {sp: no_years(p["def_stat_pres_desc"]) for sp, p in entry["sp_list"].items()}
            need(got == {sp: no_years(text) for sp, text in sps.items()}, f"{table}.{sv}: presentations {got}")
        own = [cv for cv, v in d["cv_list"].items() if v["is_time_series"] != "1"]
        need(sorted(own) == sorted(dims), f"{table}: dimensions {own}, documented {dims}")
        for dim in dims:
            codes = {code for group in d["cv_list"][dim]["ccg_list"].values() for code in group["cc_list"]}
            need(codes == CSD_CODES[(table, dim)], f"{table}.{dim}: codes {sorted(codes)}")


@check("hk-statistics", "finding a table id in the catalogue")
def _():
    found = fetch_json(CKAN + "package_search?q=unemployment&fq=organization:hk-censtatd+res_format:JSON&fl=name,title&rows=20")["result"]
    need(found["count"] > 5 and found["results"], f"catalogue search for unemployment tables: count {found['count']}")
    for row in found["results"]:
        need(row["name"].startswith("hk-censtatd-"), f"fq=organization:hk-censtatd returned {row['name']}")
    tables = [r for r in found["results"] if re.search(r" - Table \d{3}-\d{5}[A-Z]? : ", r["title"])]
    need(tables, f"titles no longer read '... - Table ID : title': {found['results'][0]['title']!r}")
    for row in tables:
        table = re.search(r" - Table (\S+) : ", row["title"]).group(1)
        need(row["name"] == f"hk-censtatd-tablechart-{table.lower()}", f"dataset name {row['name']} does not end with table id {table}")
    by_id = fetch_json(CKAN + "package_search?q=210-06101&fq=organization:hk-censtatd&fl=name,title&rows=5")["result"]["results"]
    need(any(r["name"] == "hk-censtatd-tablechart-210-06101" for r in by_id), "searching for 210-06101 does not find its dataset")


# --------------------------------------------------------------------------- jobs
CSB_JOBS = "https://www.csb.gov.hk/datagovhk/gov-vacancies/gov-job-vacancies-{}.json"
JOB_KEYS = ["academic", "applyemail", "appmethod", "appnotes", "appterm", "attachfilename", "benefit", "ccyd", "ccyh", "ccym", "deptnamejve",
            "depturl", "division", "duties", "enddate", "enqaddr", "enqtel", "entreq", "entrypay", "ernotes", "expfrom", "expto",
            "isapplyemail", "iscs", "isgf340", "isonlineform", "issubmitdocument", "jobid", "jobname", "jobnature", "minpayd", "minpayh",
            "minpaym", "newspaper", "onlineformurl", "pubdate", "submitdocumentlink"]
JOB_CURRENCY = {"en": "HKD$", "tc": "港幣", "sc": "港币"}
JOB_OTHERS = {"en": "Others", "tc": "其他", "sc": "其他"}


@check("hk-jobs", "government vacancies in three languages")
def _():
    # About 1.2 MB in all. Passes with any set of posts, including none: the skill documents an empty list.
    listed = (ROOT / "hk-jobs" / "SKILL.md").read_text(encoding="utf-8")
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).replace(tzinfo=None)
    ids = {}
    for lang in ("en", "tc", "sc"):
        raw = fetch(CSB_JOBS.format(lang))
        need(raw.startswith(b"\xef\xbb\xbf"), f"{lang}: no byte order mark any more; update hk-jobs")
        need(len(raw) < 3_000_000, f"{lang}: file is now {len(raw)} bytes; update the size in hk-jobs")
        common = json.loads(raw.decode("utf-8-sig")).get("common")
        need(isinstance(common, list) and [list(part) for part in common] == [["vacancies"], ["timestamp"], ["language"]],
             f"{lang}: common is no longer [vacancies, timestamp, language]")
        jobs, stamp = common[0]["vacancies"], common[1]["timestamp"]
        need(common[2]["language"] == lang and isinstance(jobs, list), f"{lang}: language {common[2]['language']!r}")
        need(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", stamp), f"{lang}: timestamp format {stamp!r}")
        age = now - dt.datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")
        need(dt.timedelta(hours=-1) < age < dt.timedelta(hours=36), f"{lang}: timestamp {stamp} is not recent Hong Kong time")
        ids[lang] = [job.get("jobid") for job in jobs]
        day_before = (dt.datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S") - dt.timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        for job in jobs:
            where = f"{lang} job {job.get('jobid')}"
            need(sorted(job) == JOB_KEYS, f"{where}: keys differ from the skill: {sorted(set(job) ^ set(JOB_KEYS))}")
            need(isinstance(job["jobid"], int) and isinstance(job["jobname"], str) and job["jobname"].strip(), f"{where}: jobid or jobname")
            need(isinstance(job["deptnamejve"], str) and job["deptnamejve"], f"{where}: no department")
            need(re.fullmatch(r"\d{4}-\d\d-\d\d", job["pubdate"]), f"{where}: pubdate {job['pubdate']!r}")
            need(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", job["enddate"]), f"{where}: enddate {job['enddate']!r}")
            # Year-round posts read 2099-12-31 23:59:00; expired posts are dropped (one day of slack for the hourly refresh).
            need(job["enddate"] >= day_before, f"{where}: enddate {job['enddate']} is well before the timestamp {stamp}")
            need(job["enddate"][:4] < "2099" or job["enddate"] == "2099-12-31 23:59:00", f"{where}: unexpected far date {job['enddate']}")
            for flag in ("iscs", "isgf340", "isonlineform", "isapplyemail", "issubmitdocument"):
                need(job[flag] in ("Y", "N"), f"{where}: {flag} is {job[flag]!r}")
            for pay, currency in (("minpaym", "ccym"), ("minpayh", "ccyh"), ("minpayd", "ccyd")):
                amount = job[pay]
                need(amount is None or (isinstance(amount, (int, float)) and amount > 0), f"{where}: {pay} is {amount!r}")
                need(job[currency] == (None if amount is None else JOB_CURRENCY[lang]), f"{where}: {currency} is {job[currency]!r} with {pay} {amount!r}")
            need(isinstance(job["entrypay"], str) and isinstance(job["entreq"], str) and isinstance(job["duties"], str), f"{where}: text fields")
            need(isinstance(job["expfrom"], int) and (job["expto"] is None or isinstance(job["expto"], (int, float))), f"{where}: expfrom/expto")
            need(job["jobnature"] is None, f"{where}: jobnature is now filled ({job['jobnature']!r}); document it in hk-jobs")
            for unused in ("applyemail", "onlineformurl", "submitdocumentlink", "division", "depturl", "benefit", "newspaper"):
                need(isinstance(job[unused], str), f"{where}: {unused} is {job[unused]!r}, the skill says text or an empty string")
            need(isinstance(job["academic"], list) and all(isinstance(a, str) for a in job["academic"]), f"{where}: academic")
            for level in job["academic"]:
                if level.startswith(JOB_OTHERS[lang]):
                    need(re.match(r"Others  : |其他: ", level), f"{where}: 'Others' value is now written {level!r}")
                elif lang != "sc":
                    need(f"| `{level}` |" in listed or f"| `{level}` |\n" in listed, f"{where}: academic level {level!r} is not in hk-jobs/SKILL.md")
    need(ids["en"] == ids["tc"] == ids["sc"], "the three language files no longer hold the same posts in the same order")
    need(len(ids["en"]) == len(set(ids["en"])), "jobid is not unique")


@check("hk-jobs", "attachment download link")
def _():
    jobs = json.loads(fetch(CSB_JOBS.format("en")).decode("utf-8-sig"))["common"][0]["vacancies"]
    with_file = [job for job in jobs if job["attachfilename"]]
    if with_file:  # no post has an attachment on some days; then there is nothing to download
        body = fetch(f"https://csboa.csb.gov.hk/csboa/jve/JVE_003_download.action?jobid={with_file[0]['jobid']}")
        need(len(body) > 1000 and not body.lstrip().lower().startswith((b"<!doctype", b"<html")),
             f"attachment of job {with_file[0]['jobid']} is {len(body)} bytes or an HTML page")


# --------------------------------------------------------------------------- dataset discovery (hk-open-data)
@check("hk-open-data", "catalogue search (package_search)")
def _():
    raw = fetch(CKAN + "package_search?q=bus&fl=name,title&rows=5")
    need(len(raw) < 5000, f"fl=name,title answer is {len(raw)} bytes")
    d = json.loads(raw)
    need(d.get("success") is True, f"package_search: {str(d)[:120]}")
    result = d["result"]
    has_keys(result, ["count", "results"], "package_search result")
    need(result["count"] >= 5 and len(result["results"]) == 5, f"q=bus: count {result['count']}, {len(result['results'])} results")
    need(all(sorted(r) == ["name", "title"] for r in result["results"]), f"fl=name,title returned keys {sorted(result['results'][0])}")
    page2 = fetch_json(CKAN + "package_search?q=bus&fl=name,title&rows=5&start=5")["result"]["results"]
    need(page2 and not {r["name"] for r in page2} & {r["name"] for r in result["results"]}, "start=5 does not page")

    def count(query: str, base: str = CKAN) -> int:
        answer = fetch_json(base + "package_search?rows=0&" + query)["result"]
        need(answer["results"] == [], "rows=0 returned results")
        return answer["count"]

    need(count("") > 1000, "the catalogue holds fewer than 1000 datasets")
    need(count("q=ferry+timetable") < min(count("q=ferry"), count("q=timetable")), "two keywords no longer narrow the search")
    need(0 < count("fq=groups:health") < count(""), "fq=groups:health does not filter")
    need(0 < count("fq=organization:hk-td+res_format:CSV") < count("fq=organization:hk-td"), "fq=organization and res_format do not combine")
    provider = fetch_json(CKAN + "package_search?fq=organization:hk-td&fl=name,title&rows=20")["result"]["results"]
    need(provider and all(r["name"].startswith("hk-td-") for r in provider), "fq=organization:hk-td returned other providers")
    # Without fl each result carries its resources: that is why the section insists on fl. One small dataset is enough to see it.
    whole = fetch_json(CKAN + "package_search?q=name:hospital-hadata-ae-waiting-time&rows=1")["result"]["results"]
    need(whole and "resources" in whole[0], "a result without fl no longer carries resources")
    # Chinese: English words work on tc-data, a Chinese word only as a whole title or through a title wildcard.
    tc = CKAN.replace("/en-data/", "/tc-data/")
    zh = fetch_json(tc + "package_search?q=hospital&fl=name,title&rows=5")["result"]["results"]
    need(zh and all(re.search(r"[一-鿿]", r["title"]) for r in zh), "tc-data search did not return Chinese titles")
    word = urllib.parse.quote("急症室")
    wild = fetch_json(tc + f"package_search?q=title:*{word}*&fl=name,title&rows=20")["result"]
    need(any(r["name"] == "hospital-hadata-ae-waiting-time" for r in wild["results"]), "title wildcard no longer finds the A&E dataset")
    need(count("q=" + word, tc) < wild["count"], "a bare Chinese keyword now matches as well as the wildcard; update the section")
    need(count("q=" + urllib.parse.quote("急症室等候時間"), tc) >= 1, "the full Chinese title no longer matches")
    need(b"Request Rejected" in fetch(CKAN + "package_search?q=bus&rows=abc"), "a malformed request is no longer answered with the 'Request Rejected' page")


@check("hk-open-data", "dataset details (package_show, package_list)")
def _():
    dataset = "hospital-hadata-ae-waiting-time"
    d = fetch_json(CKAN + f"package_show?id={dataset}")
    need(d.get("success") is True, "package_show did not succeed")
    show = d["result"]
    has_keys(show, ["name", "title", "notes", "organization", "update_frequency", "data_dictionary", "resources"], "package_show result")
    need(show["organization"].get("title") == "Hospital Authority" and show["data_dictionary"].startswith("https://"), "organization.title or data_dictionary")
    urls = set()
    for res in show["resources"]:
        has_keys(res, ["name", "format", "url", "is_api", "inLanguage"], "resource")
        need(res["is_api"] in ("Y", "N"), f"is_api is {res['is_api']!r}")
        if "portal.csdi.gov.hk/geoportal" in res["url"]:
            need(res["format"] == "API", f"a CSDI portal page now has format {res['format']!r}")
        urls.add(res["url"])
    need("https://www.ha.org.hk/opendata/aed/aedwtdata2-en.json" in urls, "the A&E JSON file is no longer among the resources")
    need(any(res["format"] == "JSON" and res["inLanguage"] == "zh-Hant" for res in show["resources"]), "no JSON resource marked zh-Hant")
    for lang in ("tc", "sc"):
        other = fetch_json(CKAN.replace("/en-data/", f"/{lang}-data/") + f"package_show?id={dataset}")["result"]
        need(re.search(r"[一-鿿]", other["title"]) and {res["url"] for res in other["resources"]} == urls, f"{lang}-data: title or resource URLs differ")
    try:
        fetch(CKAN + "package_show?id=no-such-dataset-xyz", retries=0)
        need(False, "an unknown dataset id did not answer HTTP 404")
    except Broken as e:
        need(str(e) == "HTTP 404", f"unknown dataset id: {e}")
    # The officially supported way to list everything: about 150 KB of ids.
    names = fetch_json(CKAN + "package_list")["result"]
    need(isinstance(names, list) and len(names) > 1000 and dataset in names, "package_list is not the full list of dataset ids")
    need("hk-td-tis_5-real-time-parking-vacancy-data" in names, "the example id in the section is gone from package_list")


@check("hk-open-data", "change feed of data files")
def _():
    # Three feeds of about 200 KB each.
    for lang in ("en", "tc", "sc"):
        body = fetch_text(f"https://data.gov.hk/filestore/feeds/data_rss_{lang}.xml")
        need('<rss version="2.0">' in body and xml_value(body, "lastBuildDate"), f"{lang}: not an RSS 2.0 feed with lastBuildDate")
        if lang == "en":
            need("past 14 days" in (xml_value(body, "description") or ""), "the feed no longer describes itself as covering the past 14 days")
        stamps = []
        for item in xml_items(body, "item"):  # a quiet fortnight could leave no items
            need(all(xml_value(item, tag) is not None for tag in ("title", "link", "description", "pubDate")), f"{lang}: item lacks a documented tag")
            need(re.fullmatch(rf"https://data\.gov\.hk/{lang}-data/dataset/[^/]+/resource/[0-9a-f-]{{36}}", xml_value(item, "link")),
                 f"{lang}: link format {xml_value(item, 'link')!r}")
            stamps.append(dt.datetime.strptime(xml_value(item, "pubDate"), "%a, %d %b %Y %H:%M:%S %z"))
        need(stamps == sorted(stamps, reverse=True), f"{lang}: items are no longer newest first")
        need(all(s.utcoffset() == dt.timedelta(0) for s in stamps), f"{lang}: pubDate is no longer in GMT")
        if stamps:
            need(dt.datetime.now(dt.timezone.utc) - stamps[-1] < dt.timedelta(days=21), f"{lang}: oldest item {stamps[-1]} is older than the stated window")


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


# --------------------------------------------------------------------------- traffic: roadworks, cameras, speed camera housings
RW_FILE = "https://resource.data.one.gov.hk/td/roadworks-location/get_all_the_roadworks."
RW_REFERENCE = ROOT / "hk-traffic" / "references" / "roadworks.md"
RW_TEXT = ["datasource", "workstype", "district", "roadname", "locdesc", "bound", "lane", "remark", "worksstatus", "disclaimer"]
RW_KEYS = ["roadworks_id", "starttime", "endtime", "latitude", "longitude", "lastupdatetime"] + [f + s for f in RW_TEXT for s in ("", "_tc", "_sc")]
RW_STATUS = {"In Progress": ("進行中", "进行中"), "Under Preparation": ("預備中", "预备中")}  # the only values in the specification
RW_STAMP = "%Y-%m-%d %H:%M"


def rw_row(r, where: str, listed: str) -> tuple[dt.datetime, dt.datetime]:
    """Check one roadworks row against what hk-traffic documents; returns its works period."""
    has_keys(r, RW_KEYS, where)
    need(isinstance(r["roadworks_id"], str) and r["roadworks_id"].isdigit(), f"{where}: roadworks_id {r['roadworks_id']!r} is not a string of digits")
    where = f"roadworks {r['roadworks_id']}"
    for key in RW_KEYS[6:]:  # district was null once; every other text field has always been a string
        need(isinstance(r[key], str) or (r[key] is None and key.startswith("district")), f"{where}: {key} is {r[key]!r}")
    need(r["worksstatus"] in RW_STATUS, f"{where}: undocumented worksstatus {r['worksstatus']!r}")
    need((r["worksstatus_tc"], r["worksstatus_sc"]) == RW_STATUS[r["worksstatus"]],
         f"{where}: worksstatus_tc/_sc {r['worksstatus_tc']!r} {r['worksstatus_sc']!r}")
    for key in ("starttime", "endtime"):
        need(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", r[key]), f"{where}: {key} {r[key]!r} is not YYYY-MM-DD HH:MM")
    need(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", r["lastupdatetime"]), f"{where}: lastupdatetime {r['lastupdatetime']!r}")
    start, end = (dt.datetime.strptime(r[k], RW_STAMP) for k in ("starttime", "endtime"))
    need(start < end, f"{where}: endtime {r['endtime']} is not after starttime {r['starttime']}")
    need(isinstance(r["latitude"], float) and isinstance(r["longitude"], float) and in_hong_kong(r["latitude"], r["longitude"]),
         f"{where}: position {r['latitude']!r}, {r['longitude']!r} is not a WGS84 point in Hong Kong")
    need(r["roadname"] and r["locdesc"], f"{where}: roadname or locdesc is empty; the skill matches a road against them")
    for key in ("workstype", "lane"):  # the value tables in the reference file
        need(not r[key] or f"`{r[key]}`" in listed, f"{where}: {key} {r[key]!r} is not listed in hk-traffic/references/roadworks.md")
        need(r[key + "_tc"] in listed, f"{where}: {key}_tc {r[key + '_tc']!r} is not listed in hk-traffic/references/roadworks.md")
    need(r["workstype"], f"{where}: workstype is empty")
    return start, end


@check("hk-traffic", "roadworks list")
def _():
    listed = RW_REFERENCE.read_text(encoding="utf-8")
    rows = fetch_json(RW_FILE + "json")
    need(isinstance(rows, list), f"the roadworks file is no longer a plain list: {type(rows).__name__}")  # [] is normal
    now = dt.datetime.now(HKT).replace(tzinfo=None)
    slack = dt.timedelta(minutes=30)
    for i, r in enumerate(rows):
        start, end = rw_row(r, f"row {i}", listed)
        where = f"roadworks {r['roadworks_id']} ({r['worksstatus']}, {r['starttime']} to {r['endtime']})"
        # The skill reads the status as the planned period: listed at most 12 hours ahead, In Progress from starttime, gone after endtime.
        if r["worksstatus"] == "Under Preparation":
            need(now - slack <= start <= now + dt.timedelta(hours=12) + slack, f"{where} does not start within 12 hours of {now:%Y-%m-%d %H:%M}")
        else:
            need(start <= now + slack, f"{where} is In Progress before its starttime at {now:%Y-%m-%d %H:%M}")
        need(now <= end + 2 * slack, f"{where} is still listed after its endtime at {now:%Y-%m-%d %H:%M}")
    geo = fetch_json(RW_FILE + "geojson")
    need(geo.get("type") == "FeatureCollection" and isinstance(geo.get("features"), list), f"the GeoJSON file is not a FeatureCollection: {sorted(geo)}")
    for f in geo["features"]:
        has_keys(f, ["geometry", "properties"], "GeoJSON feature")
        rw_row(f["properties"], "GeoJSON feature", listed)
        need(f["geometry"] == {"type": "Point", "coordinates": [f["properties"]["longitude"], f["properties"]["latitude"]]},
             f"GeoJSON geometry {f['geometry']} is not the Point [longitude, latitude] of its properties")
    # The live list is often empty or short, and the skill sends agents to the archive: one copy a day, a few days can be missing.
    target = urllib.parse.quote(RW_FILE + "json", safe="")
    versions = fetch_json(f"https://api.data.gov.hk/v1/historical-archive/list-file-versions?url={target}"
                          f"&start={HK_TODAY - dt.timedelta(days=7):%Y%m%d}&end={HK_TODAY - dt.timedelta(days=1):%Y%m%d}")
    stamps = versions.get("timestamps")
    need(isinstance(stamps, list) and stamps, "the archive has no copy of the roadworks file for the past week")
    need(len(stamps) <= 14, f"{len(stamps)} archived copies in 7 days; hk-traffic says about one a day")
    old = fetch_json(f"https://api.data.gov.hk/v1/historical-archive/get-file?url={target}&time={stamps[-1]}")
    need(isinstance(old, list), "the archived roadworks copy is not a list")
    for i, r in enumerate(old):
        rw_row(r, f"archived {stamps[-1]} row {i}", listed)


TDCAM_LIST = "https://static.data.gov.hk/td/traffic-snapshot-images/code/Traffic_Camera_Locations_{}.{}"
TDCAM_IMAGE = "https://tdcctv.data.one.gov.hk/{}.JPG"
TDCAM_LAYER = "td_rcd_1638952287148_39267"
TDCAM_REFERENCE = ROOT / "hk-traffic" / "references" / "traffic-cameras.md"
TDCAM_TAGS = ["key", "region", "district", "description", "easting", "northing", "latitude", "longitude", "url"]
TDCAM_REGIONS = {"En": {"Hong Kong Island", "Kowloon", "New Territories"}, "Tc": {"香港島", "九龍", "新界"}, "Sc": {"香港岛", "九龙", "新界"}}


def tdcam_list(lang: str) -> list[dict[str, str]]:
    """The camera list of one language, read the way hk-traffic does: UTF-8 XML matched as text."""
    url = TDCAM_LIST.format(lang, "xml")
    raw = fetch(url)
    need(raw.startswith(b"<?xml") and 200_000 < len(raw) < 1_000_000,
         f"{url}: {len(raw)} bytes starting {raw[:8]!r}; the skill says UTF-8 without a BOM, about 400 KB")
    body = raw.decode("utf-8")
    need("<image-list>" in body, f"{url}: root element is not <image-list>")
    rows = []
    for chunk in xml_items(body, "image"):
        row = {t: xml_value(chunk, t) for t in TDCAM_TAGS}
        need(all(row.values()), f"{url}: camera {row.get('key')} has no {[t for t in TDCAM_TAGS if not row[t]]}")
        rows.append(row)
    need(600 < len(rows) < 1600, f"{url}: {len(rows)} cameras; the skill says about a thousand")
    return rows


def tdcam_get(url: str):
    """Body and response headers of one picture. fetch() only returns the body."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.read(), resp.headers
    except urllib.error.HTTPError as e:
        if e.code in (400, 404, 410):
            raise Broken(f"HTTP {e.code}") from e
        raise Unreachable(f"HTTP {e.code}") from e
    except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError, OSError) as e:
        raise Unreachable(repr(e)) from e


def tdcam_size(body: bytes):
    """(width, height) of a JPEG or GIF, None for anything else."""
    if body[:4] == b"GIF8":
        return int.from_bytes(body[6:8], "little"), int.from_bytes(body[8:10], "little")
    i = 2
    while body[:2] == b"\xff\xd8" and i + 9 < len(body) and body[i] == 0xFF:
        marker, length = body[i + 1], int.from_bytes(body[i + 2:i + 4], "big")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):  # a start-of-frame segment
            return int.from_bytes(body[i + 7:i + 9], "big"), int.from_bytes(body[i + 5:i + 7], "big")
        i += 2 + length
    return None


@check("hk-traffic", "traffic camera list")
def _():
    lists = {lang: tdcam_list(lang) for lang in ("En", "Tc", "Sc")}
    keys = [r["key"] for r in lists["En"]]
    need(len(set(keys)) == len(keys), "a camera key appears twice in the list")
    wrong_url = 0
    for lang, rows in lists.items():
        need([r["key"] for r in rows] == keys, f"the {lang} list does not hold the same cameras in the same order as the En list")
        for r in rows:
            where = f"{lang} camera {r['key']}"
            need(re.fullmatch(r"[A-Z0-9]+", r["key"]), f"{where}: key is not upper-case letters and digits")
            need(f"[{r['key']}]" in r["description"], f"{where}: description {r['description']!r} does not carry the key in square brackets")
            need(r["region"] in TDCAM_REGIONS[lang], f"{where}: undocumented region {r['region']!r}")
            need(lang == "En" or r["district"].endswith("區" if lang == "Tc" else "区"), f"{where}: district {r['district']!r}")
            need(in_hong_kong(r["latitude"], r["longitude"]), f"{where}: position {r['latitude']}, {r['longitude']} outside Hong Kong")
            need(r["easting"].isdigit() and r["northing"].isdigit(), f"{where}: easting/northing {r['easting']!r} {r['northing']!r}")
            linked = re.fullmatch(re.escape(TDCAM_IMAGE.format("@")).replace("@", "([A-Z0-9]+)"), r["url"])
            need(linked and linked.group(1) in keys, f"{where}: url {r['url']!r} is not the picture of a listed camera")
            wrong_url += lang == "En" and linked.group(1) != r["key"]
    # The skill builds the link from the key because a couple of url values point at another camera. More than a few would be a new pattern.
    need(wrong_url <= 5, f"{wrong_url} cameras have a url that names another camera; the skill says two")
    need(any("&amp;" in r["district"] for r in lists["En"]), "no &amp; left in the English list; the skill unescapes it")
    # The CSV variant, as the reference file describes it.
    raw = fetch(TDCAM_LIST.format("En", "csv"))
    need(raw.startswith(b"\xff\xfe\xff\xfe"), f"the camera CSV starts {raw[:6]!r}, not with two UTF-16 byte order marks")
    table = list(csv.reader(io.StringIO(raw.decode("utf-16").lstrip("\ufeff")), delimiter="\t"))
    need(table[0] == TDCAM_TAGS, f"camera CSV header is {table[0]}")
    need([row[0] for row in table[1:]] == keys, "the camera CSV does not hold the same cameras as the XML")
    need(table[1][4].endswith(".0"), f"easting in the CSV is {table[1][4]!r}; the reference says it has a .0")
    # The CSDI copy: sub-layers 0, 1 and 2, key in key_, and it may lag the list by a few cameras.
    for layer in ("0", "1", "2"):
        fields = {f["name"] for f in csdi_layer(TDCAM_LAYER, layer).get("fields") or []}
        need({"key_", "region", "district", "description", "url"} <= fields, f"CSDI camera layer {layer} has fields {sorted(fields)}")
    count = csdi_count(TDCAM_LAYER, where="1=1")
    need(abs(count - len(keys)) <= 50, f"the CSDI camera layer has {count} rows against {len(keys)} in the list")


@check("hk-traffic", "traffic camera pictures")
def _():
    cards = set(re.findall(r'`"([0-9A-F]{32})"`', TDCAM_REFERENCE.read_text(encoding="utf-8")))
    need(len(cards) == 2, f"expected the two No Service ETag values in hk-traffic/references/traffic-cameras.md, found {len(cards)}")
    keys = [r["key"] for r in tdcam_list("En")]
    newest = None
    for key in keys[::len(keys) // 8][:8]:
        body, headers = tdcam_get(TDCAM_IMAGE.format(key))
        where = f"picture {key}.JPG"
        need((headers.get("Content-Type") or "").startswith("image/jpeg"), f"{where}: Content-Type {headers.get('Content-Type')!r}")
        digest = hashlib.md5(body).hexdigest().upper()
        need((headers.get("ETag") or "").strip('W/"') == digest, f"{where}: ETag {headers.get('ETag')!r} is not the MD5 of the body")
        need(tdcam_size(body) == (320, 240), f"{where}: size {tdcam_size(body)}, starts {body[:4]!r}; the skill says 320 x 240")
        if body[:4] == b"GIF8":  # a real picture is a JPEG; the GIF is one of the two No Service cards
            need(digest in cards, f"{where}: a GIF that is not the documented No Service card (ETag {digest}, {len(body)} bytes)")
        else:
            need(2_000 < len(body) < 300_000, f"{where}: {len(body)} bytes")
        try:
            written = dt.datetime.strptime(headers.get("Last-Modified") or "", "%a, %d %b %Y %H:%M:%S GMT")
        except ValueError:
            raise Broken(f"{where}: Last-Modified {headers.get('Last-Modified')!r}") from None
        newest = max(newest or written, written)
    age = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - newest
    need(dt.timedelta(minutes=-5) < age < dt.timedelta(minutes=30), f"the newest of 8 pictures was written {age} ago; the skill says every minute or two")
    for bad in ("NOSUCHCAMERA", keys[0].lower()):  # the skill says unknown and lower-case names answer HTTP 404
        try:
            fetch(TDCAM_IMAGE.format(bad), retries=0)
        except Broken as e:
            need(str(e) == "HTTP 404", f"{bad}.JPG answered {e}, not HTTP 404")
        else:
            raise Broken(f"{bad}.JPG now returns a picture; the skill says HTTP 404")


SEC_CSV = "https://www.td.gov.hk/datagovhk_td/locations-of-sec/resources/locations_of_sec.csv"
SEC_LAYER = "td_rcd_1671693428549_89372"
SEC_COLUMNS = ["No.", "Sites (English)", "Sites (Traditional Chinese)", "Sites (Simplified Chinese)", "Remarks"]
SEC_POPUP = ["SEC_ID", "SITE_DESC_ENG", "SITE_DESC_CHI", "SITE_DESC_SCHI", "REMARKS", "CRE_DATE", "LAST_UPD_DATE", "X_COOR", "Y_COOR"]


def sec_popup(feature, where: str) -> dict[str, str]:
    """The attributes of one housing, which the CSDI layer keeps as an HTML table in PopupInfo."""
    has_keys(feature.get("properties"), ["PopupInfo"], where)
    site = dict(re.findall(r"<th>(\w+)</th>\s*<td>(.*?)</td>", feature["properties"]["PopupInfo"] or "", flags=re.S))
    has_keys(site, SEC_POPUP, f"{where} PopupInfo")
    geometry = feature.get("geometry") or {}
    need(geometry.get("type") == "Point" and lon_lat_in_hk(*geometry["coordinates"][:2]), f"{where}: geometry {geometry} is not a point in Hong Kong")
    return site


@check("hk-traffic", "speed camera housings: CSV and CSDI layer")
def _():
    raw = fetch(SEC_CSV)
    need(raw.startswith(b"\xef\xbb\xbf"), f"the CSV starts {raw[:4]!r}; the skill says UTF-8 with a byte order mark")
    table = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    need(table[0] == SEC_COLUMNS, f"CSV header is {table[0]}")
    rows = table[1:]
    need(80 < len(rows) < 400, f"{len(rows)} rows; the skill says about 160")
    need([r[0] for r in rows] == [str(n) for n in range(1, len(rows) + 1)], "No. no longer runs from 1 without gaps")
    for r in rows:
        need(len(r) == 5 and r[1].strip() and r[2].strip() and r[3].strip(), f"site {r[0]}: a description is missing: {r}")
        need(r[1] == r[1].upper(), f"site {r[0]}: English text is not upper case: {r[1]!r}")
        need(r[4] == "", f"site {r[0]} now has a remark, {r[4]!r}: document what remarks say")
    need(any("L/P" in r[1] and "燈柱" in r[2] for r in rows), "no row has L/P in English with 燈柱 in Chinese; the skill explains L/P that way")
    # The CSDI layer gives the coordinates. The skill says SEC_ID is the CSV's No. with the same text.
    layer = csdi_query(SEC_LAYER, where="1=1", outFields="PopupInfo")
    need(not layer.get("exceededTransferLimit"), "the CSDI layer no longer returns every housing in one call")
    english = {r[0]: r[1].strip() for r in rows}
    sites = {}
    for f in layer.get("features") or []:
        site = sec_popup(f, "CSDI housing")
        sites[site["SEC_ID"]] = site
        need(re.fullmatch(r"\d{8}", site["CRE_DATE"]) and re.fullmatch(r"\d{8}", site["LAST_UPD_DATE"]),
             f"housing {site['SEC_ID']}: dates {site['CRE_DATE']!r} {site['LAST_UPD_DATE']!r}")
    both = set(sites) & set(english)
    need(len(both) >= 0.9 * max(len(sites), len(english)), f"the CSV has {len(english)} sites and the layer {len(sites)}, only {len(both)} share a number")
    differ = [n for n in both if sites[n]["SITE_DESC_ENG"].strip() != english[n]]
    need(len(differ) <= 0.1 * len(both), f"{len(differ)} sites read differently in the CSV and the layer, e.g. No. {differ[:3]}")
    # The two queries in the reference file: housings near a point, and on a road by name.
    near = csdi_query(SEC_LAYER, **csdi_near(*MONG_KOK_XY, 1500), outFields="PopupInfo")
    need(isinstance(near.get("features"), list), "the distance query has no features list")
    for f in near["features"]:
        sec_popup(f, "housing near Mong Kok")
        away = csdi_metres(f["geometry"]["coordinates"], MONG_KOK_XY)
        need(away < 1600, f"a housing {away:.0f} m away came back for distance=1500")
    road = csdi_query(SEC_LAYER, where="PopupInfo LIKE '%TOLO HIGHWAY%'", outFields="PopupInfo")
    in_csv = sum("TOLO HIGHWAY" in text for text in english.values())
    found = road.get("features") or []
    need(in_csv and abs(len(found) - in_csv) <= 2, f"the LIKE query found {len(found)} Tolo Highway housings, the CSV has {in_csv}")
    for f in found:
        need("TOLO HIGHWAY" in sec_popup(f, "Tolo Highway housing")["SITE_DESC_ENG"], "the LIKE query returned a housing on another road")


# --------------------------------------------------------------------------- housing: courts and shopping centres; finance: money service operators
HA_COURT_KEYS = ["estate_name", "district_name", "region_name", "map_latitude", "map_longitude", "sold_under", "year_of_completion",
                 "type_of_block", "no_of_blocks", "name_of_block", "no_of_flats", "gross_floor_area_of_flt", "saleable_area_of_flats",
                 "initial_sale_price", "owners_corporation", "reg_management_office", "property_management", "carpark_management",
                 "court_website", "further_information"]
HA_SHOP_KEYS = ["estate_name", "district_name", "region_name", "map_latitude", "map_longitude", "year_of_completion", "no_of_floor",
                "total_lettable_area", "property_management", "carpark_management", "shopping_centre_website", "further_information"]
HA_FACTORY_KEYS = ["estate_name", "district_name", "region_name", "map_latitude", "map_longitude", "type_of_estate", "year_of_completion",
                   "no_of_blocks", "name_of_block", "no_of_rental_flats", "storey", "factory_estate_office", "property_management",
                   "carpark_management", "flatted_factories_website"]
HA_REGIONS = {"en": {"Hong Kong Island", "Kowloon", "New Territories"}, "tc": {"香港島", "九龍", "新界"}}
HA_AREA_RANGE = r"\d+(\.\d+)? - \d+(\.\d+)?"


def ha_rows(dataset: str, keys: list[str]) -> dict[str, list[dict]]:
    """The three language versions of one Housing Authority list, checked for the points every list shares."""
    out = {"en": fetch_json(HA_PSI + dataset)["data"]}
    for lang in ("tc", "sc"):
        out[lang] = fetch_json(HA_PSI + f"{dataset}/{lang}/json")["data"]
        need(len(out[lang]) == len(out["en"]), f"{dataset}: {lang} has {len(out[lang])} rows, en has {len(out['en'])}")
    for lang, rows in out.items():
        for i, r in enumerate(rows):
            need(set(r) == set(keys), f"{dataset} {lang}: keys changed: {sorted(set(r) ^ set(keys))}")
            need(all(isinstance(v, str) for v in r.values()), f"{dataset} {lang}: a value is no longer a string: {r['estate_name']}")
            need(in_hong_kong(r["map_latitude"], r["map_longitude"]), f"{dataset}: {r['estate_name']} at {r['map_latitude']},{r['map_longitude']}")
            need((r["map_latitude"], r["map_longitude"]) == (out["en"][i]["map_latitude"], out["en"][i]["map_longitude"]),
                 f"{dataset}: row {i} of {lang} is not the same place as row {i} of en; the languages no longer line up")
            need(not any("," in v for v in r.values()), f"{dataset} {lang}: {r['estate_name']} has a comma; hk-housing says the export removes them")
    need(rejected(HA_PSI + f"{dataset}/xx/json"), f"{dataset}: an unknown language code was not rejected with HTTP 400")
    need(fetch(HA_PSI + f"{dataset}/en/csv").decode("utf-8-sig").startswith("estate_name,"), f"{dataset}: /en/csv no longer starts with the key names")
    need(b"<estate_name>" in fetch(HA_PSI + f"{dataset}/en/xml")[:400] or not out["en"], f"{dataset}: /en/xml no longer holds the rows as XML")
    return out


@check("hk-housing", "HOS, PSPS and GSH courts")
def _():
    rows = ha_rows("hos-courts", HA_COURT_KEYS)
    en, tc = rows["en"], rows["tc"]
    need(len(en) > 100, f"only {len(en)} courts")
    need(len({c["estate_name"] for c in en}) == len(en), "a court now has more than one row; hk-housing says one row per court")
    for c in en:
        name = c["estate_name"]
        need(c["region_name"] in HA_REGIONS["en"], f"{name}: undocumented region_name {c['region_name']!r}")
        need(c["owners_corporation"] in ("Formed", "Not Yet Formed"), f"{name}: undocumented owners_corporation {c['owners_corporation']!r}")
        need(c["no_of_blocks"].isdigit(), f"{name}: no_of_blocks {c['no_of_blocks']!r}")
        # Same conversions as the recipes in hk-housing/SKILL.md.
        need(c["no_of_flats"].replace(" ", "").isdigit(), f"{name}: no_of_flats {c['no_of_flats']!r}")
        price = re.fullmatch(r"(\d+) - (\d+)", c["initial_sale_price"])
        need(price and 10000 < int(price.group(1)) <= int(price.group(2)), f"{name}: initial_sale_price {c['initial_sale_price']!r}")
        need(re.fullmatch(HA_AREA_RANGE, c["saleable_area_of_flats"]), f"{name}: saleable_area_of_flats {c['saleable_area_of_flats']!r}")
        need(c["gross_floor_area_of_flt"] == "-" or re.fullmatch(HA_AREA_RANGE, c["gross_floor_area_of_flt"]),
             f"{name}: gross_floor_area_of_flt {c['gross_floor_area_of_flt']!r}")
        need(re.search(r"(19|20)\d\d", c["year_of_completion"]), f"{name}: year_of_completion {c['year_of_completion']!r} has no year")
        need(c["court_website"] in ("-", "", "N/A"), f"{name}: court_website now holds {c['court_website']!r}; hk-housing says no row has an address")
        need(c["sold_under"].strip(), f"{name}: sold_under is empty")
    need(any(c["gross_floor_area_of_flt"] == "-" for c in en), "no court has '-' as gross floor area any more")
    need(any(" " in c["no_of_flats"] for c in en) and any(re.fullmatch(r"\d{4,}", c["no_of_flats"]) for c in en),
         "no_of_flats is no longer written both with and without a space as thousands separator")
    need(any(not c["year_of_completion"].isdigit() for c in en), "every year_of_completion is one year now")
    need(any(re.fullmatch(r"\d+[A-D](  \d+[A-D])+", c["sold_under"]) for c in en), "no sold_under lists several phases like '20A  21A'")
    need("Sha Tin" in {c["district_name"] for c in en} and "沙田" in {c["district_name"] for c in tc}, "district names are no longer 'Sha Tin' / '沙田'")
    need({c["region_name"] for c in tc} <= HA_REGIONS["tc"], f"Chinese region_name values: {sorted({c['region_name'] for c in tc})}")
    need({c["owners_corporation"] for c in tc} <= {"已成立", "未成立"}, "Chinese owners_corporation values changed")
    # How the skill tells PSPS and GSH courts from the rest.
    psps = [i for i, c in enumerate(en) if "Private Sector" in c["type_of_block"] or "PSPS" in c["type_of_block"]]
    need(len(psps) > 10 and all("私人" in tc[i]["type_of_block"] for i in psps),
         "PSPS courts are no longer marked in type_of_block (en 'Private Sector' or 'PSPS', tc '私人')")
    green_en = {i for i, c in enumerate(en) if "Green Form" in c["sold_under"]}
    green_tc = {i for i, c in enumerate(tc) if "綠" in c["sold_under"]}
    need(green_tc and green_en <= green_tc, f"'綠' in the Chinese sold_under misses GSH rows that 'Green Form' finds: {sorted(green_en - green_tc)}")
    need(not set(psps) & green_tc, "a court is marked both PSPS and GSH")
    found = [c for c in tc if "天頌" in c["estate_name"]]
    need(len(found) == 1 and found[0]["district_name"] == "元朗" and found[0]["year_of_completion"] == "1999",
         f"the example court 天頌苑 no longer reads as in hk-housing: {found}")
    need(fetch(HA_PSI + "hos-court").strip() == b"", "a wrong dataset name no longer returns an empty body")


@check("hk-housing", "Housing Authority shopping centres and flatted factories")
def _():
    rows = ha_rows("shopping-centres", HA_SHOP_KEYS)
    en, tc = rows["en"], rows["tc"]
    need(10 < len(en) < 200, f"{len(en)} shopping centres; hk-housing says a few dozen")
    for s in en:
        need(s["region_name"] in HA_REGIONS["en"], f"{s['estate_name']}: undocumented region_name {s['region_name']!r}")
        need(re.fullmatch(r"(19|20)\d\d", s["year_of_completion"]), f"{s['estate_name']}: year_of_completion {s['year_of_completion']!r}")
        need(s["shopping_centre_website"] == "", f"{s['estate_name']}: shopping_centre_website now holds {s['shopping_centre_website']!r}")
        need(re.search(r"\d", s["total_lettable_area"]) and s["no_of_floor"] and s["property_management"], f"{s['estate_name']}: a value is empty")
    need(any(not re.fullmatch(r"[\d.]+", s["total_lettable_area"]) for s in en), "total_lettable_area is a plain number on every row now")
    with_carpark = [s for s in en if s["carpark_management"] not in ("", "-")]
    need(with_carpark and len(with_carpark) < len(en), "carpark_management no longer tells centres with an operator from those without")
    need("觀塘" in {s["district_name"] for s in tc}, "the Chinese district_name is no longer like '觀塘'")
    need({s["region_name"] for s in tc} <= HA_REGIONS["tc"], f"Chinese region_name values: {sorted({s['region_name'] for s in tc})}")
    # The list may shrink to nothing when the last factory estate is cleared: only the shape is promised.
    for f in ha_rows("flatted-factory", HA_FACTORY_KEYS)["en"]:
        need(f["no_of_rental_flats"].isdigit(), f"{f['estate_name']}: no_of_rental_flats {f['no_of_rental_flats']!r} is not a plain number")


MSO_CSV = "https://eservices.customs.gov.hk/MSOS/wsrh/003s1?"
MSO_CSDI = "customs_rcd_1635473247018_94930"
MSO_COLUMNS = ["Name of Licensee (English)", "Name of Licensee (Chinese)", "Branch Name (English)", "Branch Name (Chinese)",
               "Address (English only)", "Address Type (English)", "Address Type (Chinese)", "As at (Date)"]
# The third value is in the data dictionary and in an archived copy, not in the live file of December 2026.
MSO_ADDRESS_TYPES = {"Specified Premises": "指明處所", "Correspondence Address": "通訊地址", "Temporary Premises": "臨時處所"}
MSO_DATE = r"(\d\d)/(\d\d)/(\d{4})"


def mso_csv(query: str) -> list[list[str]]:
    body = fetch(MSO_CSV + query)
    need(body.startswith(b"\xef\xbb\xbf"), f"{query}: the file no longer starts with a byte order mark: {body[:60]!r}")
    return list(csv.reader(io.StringIO(body.decode("utf-8-sig"))))


def mso_norm(text: str) -> str:
    """The name matching of the lookup recipe in hk-finance/SKILL.md."""
    words = re.sub(r"[^0-9A-Z一-鿿]+", " ", text.upper()).split()
    return " ".join(w for w in words if w not in ("LIMITED", "LTD", "COMPANY", "CO"))


@check("hk-finance", "licensed money service operators (CSV register)")
def _():
    table = mso_csv("request_locale=en&format=csv")
    need(table[0] == MSO_COLUMNS, f"columns changed: {table[0]}")
    rows = table[1:]
    need(len(rows) > 200 and all(len(r) == 8 for r in rows), f"{len(rows)} rows, or a row without 8 columns")
    listed = (ROOT / "hk-finance" / "SKILL.md").read_text(encoding="utf-8")
    for en, tc in sorted({(r[5], r[6]) for r in rows}):
        need(MSO_ADDRESS_TYPES.get(en) == tc, f"undocumented address type {en!r} / {tc!r}")
    for en, tc in MSO_ADDRESS_TYPES.items():
        need(f"| `{en}` | `{tc}` |" in listed, f"address type {en} / {tc} is not in the table of hk-finance/SKILL.md")
    dates = {r[7] for r in rows}
    need(len(dates) == 1 and re.fullmatch(MSO_DATE, rows[0][7]), f"As at (Date) is not one DD/MM/YYYY value: {sorted(dates)[:3]}")
    d, m, y = (int(x) for x in re.fullmatch(MSO_DATE, rows[0][7]).groups())
    age = (HK_TODAY - dt.date(y, m, d)).days
    need(0 <= age <= 10, f"the register is as at {rows[0][7]}, {age} days ago; hk-finance says it is updated daily")
    names = [r[0] for r in rows]
    need(all(n and n == n.upper() for n in names) and all(r[4] and r[4] == r[4].upper() for r in rows), "a name or address is empty or not in capitals")
    need(names == sorted(names), "the rows are no longer sorted by licensee name")
    endings = sum(r[4].rstrip(" .").endswith(("HONG KONG", "KOWLOON", "NEW TERRITORIES")) for r in rows)
    need(endings > len(rows) * 0.97, f"only {endings} of {len(rows)} addresses end in HONG KONG, KOWLOON or NEW TERRITORIES")
    by_licensee: dict[str, list[list[str]]] = {}
    for r in rows:
        by_licensee.setdefault(r[0], []).append(r)
    need(max(len(v) for v in by_licensee.values()) > 5, "no licensee has several rows; hk-finance says one row per address")
    for name, own in by_licensee.items():
        if any(r[5] == "Correspondence Address" for r in own):
            need(len(own) == 1, f"{name}: a correspondence address row next to other rows; hk-finance says it is one or the other")
            need(own[0][2] == "" and own[0][3] == "", f"{name}: a correspondence address row with a branch name")
    no_chinese = sum(r[1] == "" for r in rows) / len(rows)
    need(0.1 < no_chinese < 0.6, f"{no_chinese:.0%} of rows have no Chinese licensee name; hk-finance says about a third")
    need(any(" TRADING AS " in n for n in names) and any(re.search(r"\bLTD\b", n) for n in names) and any("LIMITED" in n for n in names),
         "names are no longer written with TRADING AS, LIMITED and LTD")
    # The lookup recipe: a shop name finds its row whatever the case and the spelling of Limited.
    shop = next(r for r in rows if r[3] and "LIMITED" in r[0])
    for needle in (shop[3], shop[0].lower().replace("limited", "Ltd.")):
        need(any(mso_norm(needle) in mso_norm(v) for r in rows if r is shop for v in r[:4]), f"the lookup recipe does not find {needle!r}")
    need(not any(mso_norm("no such money changer 0000") in mso_norm(v) for r in rows for v in r[:4]), "the lookup recipe matches a name that is not there")
    # Other request_locale and format values.
    zh = mso_csv("request_locale=zh_TW&format=csv")
    need(zh[0] != MSO_COLUMNS and re.search(r"[一-鿿]", zh[0][0]), f"zh_TW column headings are not Chinese: {zh[0]}")
    need(all(re.fullmatch(r"\d{4}年\d{1,2}月\d{1,2}日", r[7]) for r in zh[1:]), f"zh_TW date format: {zh[1][7]!r}")
    if zh[1][7] == f"{y}年{m}月{d}日":  # not while the daily update is running between the two requests
        need([r[:7] for r in zh[1:]] == [r[:7] for r in rows], "the zh_TW file no longer holds the same rows as the English one")
    need(mso_csv("request_locale=zh_CN&format=csv")[0] == zh[0], "zh_CN no longer returns the zh_TW file")
    need(mso_csv("request_locale=xx&format=csv")[0] == MSO_COLUMNS, "an unknown request_locale no longer returns the English file")
    need(b"Name of Licensee" not in fetch(MSO_CSV + "request_locale=en&format=json")[:300], "format=json now returns data; document it")


@check("hk-finance", "money service operators on the CSDI Portal")
def _():
    fields = ["Name_of_Licensee_English", "Name_of_Licensee_Chinese", "Branch_Name_English", "Branch_Name_Chinese", "Address_English_only",
              "Address_Type_English", "Address_Type_Chinese", "As_at_Date", "latitude", "longitude"]
    has = {f["name"] for f in csdi_layer(MSO_CSDI)["fields"]}
    need(set(fields) <= has, f"layer fields changed: missing {sorted(set(fields) - has)}")
    everything = csdi_query(MSO_CSDI, "json", where="1=1", outFields=",".join(fields), returnGeometry="false")
    need(not everything.get("exceededTransferLimit"), "the layer no longer fits in one response")
    rows = [f["attributes"] for f in everything["features"]]
    in_csv = len(mso_csv("request_locale=en&format=csv")) - 1
    need(abs(len(rows) - in_csv) <= max(20, in_csv // 20), f"the layer has {len(rows)} rows, the CSV {in_csv}; hk-finance says they are the same rows")
    for r in rows:
        need(MSO_ADDRESS_TYPES.get(r["Address_Type_English"]) == r["Address_Type_Chinese"], f"undocumented address type {r['Address_Type_English']!r}")
        need(re.fullmatch(MSO_DATE, r["As_at_Date"]), f"As_at_Date {r['As_at_Date']!r}")
        need(isinstance(r["latitude"], (int, float)) and isinstance(r["longitude"], (int, float)), f"coordinates are not numbers: {r['Address_English_only']}")
        need(r["Name_of_Licensee_English"] and "" not in r.values(), f"an empty string where hk-finance says null: {r}")
    need(any(r["Branch_Name_Chinese"] is None for r in rows), "no null Branch_Name_Chinese any more")
    need(sum(in_hong_kong(r["latitude"], r["longitude"]) for r in rows) > len(rows) * 0.99, "many coordinates are outside Hong Kong")
    points: dict[tuple, int] = {}
    for r in rows:
        points[(r["latitude"], r["longitude"])] = points.get((r["latitude"], r["longitude"]), 0) + 1
    shared = sum(n for n in points.values() if n > 1) / len(rows)
    need(0.2 < shared < 0.8, f"{shared:.0%} of rows share a point with another row; hk-finance says about half")
    # The query of the skill: licensed premises within 300 m of Mong Kok.
    near = csdi_query(MSO_CSDI, where="Address_Type_English<>'Correspondence Address'", outFields=",".join(fields[:5] + ["As_at_Date"]),
                      **csdi_near(*MONG_KOK_XY, 300))["features"]
    need(near, "no licensed premises within 300 m of Mong Kok")
    for f in near:
        need(csdi_metres(f["geometry"]["coordinates"], MONG_KOK_XY) < 320, f"a result is outside the 300 m radius: {f['properties']['Address_English_only']}")
        need(set(f["properties"]) == set(fields[:5] + ["As_at_Date"]), f"outFields did not limit the properties: {sorted(f['properties'])}")
    need(csdi_count(MSO_CSDI, where="Name_of_Licensee_English LIKE '%LIMITED%'") > 100, "LIKE '%LIMITED%' no longer finds the company names")
    need(csdi_count(MSO_CSDI, where="Name_of_Licensee_English LIKE '%limited%'") == 0, "LIKE is no longer case-sensitive; update hk-finance")
    bad = fetch_json(CSDI_REST.format(MSO_CSDI, 0) + "/query?f=json&where=NoSuchField%3D1")
    need("error" in bad, "a bad where clause no longer returns an error object")


# --------------------------------------------------------------------------- heat stress at work warning (hk-weather)
HSWW = HKO + "hsww.php?lang={}"
HSWW_KEYS = ["desc", "warningLevel", "actionCode", "effectiveTime", "issueTime"]
HSWW_LEVELS = {"AMBER", "RED", "BLACK"}  # from the Labour Department / HKO data dictionary; none seen live


def hsww_state(lang: str):
    """None when no warning is reported, else (warningLevel, actionCode, effectiveTime) after checking the documented shape."""
    d = fetch_json(HSWW.format(lang))
    need(isinstance(d, dict) and set(d) <= {"hsww"}, f"hsww {lang}: expected {{}} or a single 'hsww' object, got {str(d)[:120]}")
    if not d:
        return None
    w = d["hsww"]
    has_keys(w, HSWW_KEYS, f"hsww {lang}")
    need(w["actionCode"] in ("ISSUE", "CANCEL"), f"hsww {lang}: undocumented actionCode {w['actionCode']!r}")
    need(w["warningLevel"] in HSWW_LEVELS or (w["actionCode"] == "CANCEL" and w["warningLevel"] == ""),
         f"hsww {lang}: undocumented warningLevel {w['warningLevel']!r} with actionCode {w['actionCode']!r}")
    need(isinstance(w["desc"], str) and w["desc"].strip(), f"hsww {lang}: desc is not a non-empty string")
    for key in ("effectiveTime", "issueTime"):
        need(re.fullmatch(HK_ISO_RE, str(w[key])), f"hsww {lang}: {key} is not ISO 8601 with +08:00: {w[key]!r}")
    return w["warningLevel"], w["actionCode"], w["effectiveTime"]


@check("hk-weather", "heat stress at work warning (hsww.php)")
def _():
    for attempt in range(2):  # a warning can be issued between two of the calls: look twice before failing
        states = [hsww_state(lang) for lang in ("en", "tc", "sc")]
        if len(set(states)) == 1:
            break
    need(len(set(states)) == 1, f"hsww: the en, tc and sc responses disagree: {states}")
    # an unknown lang is documented as answered (in English) with HTTP 200, not as an error
    need(isinstance(fetch_json(HSWW.format("xx")), dict), "hsww with an unknown lang no longer returns a JSON object")
    # the skill says this warning is not one of the Observatory's warnsum entries
    summary = fetch_json(HKO + "weather.php?dataType=warnsum&lang=en")
    need(isinstance(summary, dict), "warnsum is not an object")
    for key, item in summary.items():
        need("HSWW" not in key.upper() and "heat stress" not in str(item.get("name", "")).lower(),
             f"warnsum now carries the Heat Stress at Work Warning under {key!r}: the skill says it does not")


# --------------------------------------------------------------------------- beach water quality (hk-facilities)
BEACH_RSS = "https://cd.epic.epd.gov.hk/beachpsi/{}/beach2.rss"
BEACH_REF = ROOT / "hk-facilities" / "references" / "beach-water-quality.md"
BEACH_ITEM_TAGS = ["title", "link", "description", "pubDate", "guid"]
BEACH_TITLE = {
    "en": (r"(.+?) water quality was rated as (.+)", "en"),
    "tc": (r"(.+?)的水質被評為(.+)", "zh"),
    "sc": (r"(.+?)的水质被评为(.+)", "zh_cn"),
}
BEACH_GRADE = {"Good(Grade 1)", "Fair(Grade 2)", "Poor(Grade 3)", "Very Poor(Grade 4)", "Good(Not graded in winter months)"}
BEACH_PUBDATE = "%a, %d %b %Y %H:%M:%S"  # no zone in the feed; Hong Kong time


def beach_feed(lang: str) -> tuple[str, list[dict]]:
    """Channel text and one dict per item of the EPD beach grading feed, after checking the documented layout."""
    body = fetch_text(BEACH_RSS.format(lang))
    if "<rss" not in body:
        # the documented failure mode: an HTML error page with HTTP 200. The feed itself has not changed
        raise Unreachable(f"beach feed {lang}: the host returned an error page instead of the feed: {body[:80]!r}")
    chunks = xml_items(body, "item")
    need(chunks, f"beach feed {lang}: no <item> at all (every copy of 2026 listed at least the six winter beaches)")
    pattern, link_lang = BEACH_TITLE[lang]
    items = []
    for chunk in chunks:
        row = {tag: xml_value(chunk, tag) for tag in BEACH_ITEM_TAGS}
        need(all(row.values()), f"beach feed {lang}: an item lacks one of {BEACH_ITEM_TAGS}: {chunk[:120]!r}")
        m = re.fullmatch(pattern, row["title"])
        need(m, f"beach feed {lang}: title is not '<beach> ... <rating>': {row['title']!r}")
        row["name"], row["rating"] = m.groups()
        link = re.fullmatch(r"https://cd\.epic\.epd\.gov\.hk/EPICDI/beach/gradingreport/(\w+)/\?lang=(\w+)", row["link"])
        need(link and link.group(2) == link_lang, f"beach feed {lang}: link is not .../gradingreport/<CODE>/?lang={link_lang}: {row['link']!r}")
        row["code"] = link.group(1)
        items.append(row)
    return body.split("<item>")[0], items


@check("hk-facilities", "EPD beach water quality grading (RSS)")
def _():
    reference = BEACH_REF.read_text(encoding="utf-8")
    skill = (ROOT / "hk-facilities" / "SKILL.md").read_text(encoding="utf-8")
    channel, en = beach_feed("en")
    need(xml_value(channel, "language") == "en-us", "beach feed en: channel language is no longer en-us")
    stamp = xml_value(channel, "pubDate")
    try:
        built = dt.datetime.strptime(stamp or "", BEACH_PUBDATE)
    except ValueError:
        raise Broken(f"beach feed: channel pubDate is not like 'Fri, 11 Dec 2026 14:41:07' (no zone): {stamp!r}") from None
    now = dt.datetime.now(HKT).replace(tzinfo=None)
    need(now - dt.timedelta(days=45) < built < now + dt.timedelta(minutes=30),
         f"beach feed: pubDate {stamp!r} is not a recent Hong Kong time (now {now:%Y-%m-%d %H:%M})")
    lcsd = {f["properties"]["NAME_EN"] for f in fetch_json(LCSD.format("beaches"))["features"]}
    for row in en:
        need(row["pubDate"] == stamp, f"beach feed: item pubDate {row['pubDate']!r} differs from the channel's {stamp!r}; the skill says it is one build time")
        need(row["rating"] in BEACH_GRADE, f"beach feed: undocumented rating {row['rating']!r} for {row['name']!r}")
        need(f"`{row['rating']}`" in skill, f"beach rating {row['rating']!r} is not listed in hk-facilities/SKILL.md")
        need(f"| `{row['code']}` | {row['name'].strip()} |" in reference,
             f"beach {row['code']} {row['name']!r} is not in references/beach-water-quality.md: a new beach or a renamed one")
        need(row["name"].strip() in lcsd or row["code"] == "DB",
             f"beach name {row['name']!r} no longer equals a NAME_EN of the LCSD beaches file; the skill gives that as the matching rule")
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row["description"].replace("&lt;", "<").replace("&gt;", ">"))
        need(len(cells) == 10, f"beach {row['code']}: description is no longer a table of 10 cells: {row['description'][:160]!r}")
        northing, lat, easting, lon = cells[3], cells[5], cells[7], cells[9]
        need(re.fullmatch(r"8\d{5}\.\d", northing) and re.fullmatch(r"8\d{5}\.\d", easting), f"beach {row['code']}: grid position {northing!r}, {easting!r}")
        dms = [re.findall(r"\d+", value) for value in (lat, lon)]
        need(all(len(parts) == 3 for parts in dms), f"beach {row['code']}: latitude/longitude are not three numbers each: {lat!r}, {lon!r}")
        lat_deg, lon_deg = (int(d) + int(m) / 60 + int(s) / 3600 for d, m, s in dms)
        need(in_hong_kong(lat_deg, lon_deg), f"beach {row['code']}: {lat!r}, {lon!r} is not in Hong Kong")
    need(len({row["code"] for row in en}) == len(en), "beach feed: a beach code appears twice")
    for lang, expected in (("tc", "zh-tw"), ("sc", "zh-cn")):
        other_channel, other = beach_feed(lang)
        need(xml_value(other_channel, "language") == expected, f"beach feed {lang}: channel language is not {expected}")
        if xml_value(other_channel, "pubDate") != stamp:
            continue  # rebuilt between the two calls: the lists may differ for a moment
        need([row["code"] for row in other] == [row["code"] for row in en], f"beach feed {lang}: beach codes do not line up with the English feed")
        for row in other:
            need(f"`{row['rating']}`" in reference, f"beach feed {lang}: rating {row['rating']!r} is not in references/beach-water-quality.md")
            if lang == "tc":
                need(f"| `{row['code']}` | " in reference and f"| {row['name']} |" in reference,
                     f"beach feed tc: {row['code']} {row['name']!r} is not in the reference table")
    need("Invalid Access" in fetch_text(BEACH_RSS.format("xx")),
         "a wrong language in the beach feed path no longer returns 'Invalid Access / Page Not Found !'")


# --------------------------------------------------------------------------- library computers (hk-facilities)
HKPL_PC = "https://sls.hkpl.gov.hk/api/cfm-admin-service/open-api/library/selectLibraryPageInfoForPSI?"
HKPL_KEYS = ["libraryCode", "libraryDisplayName", "district", "address", "telephone", "email", "isOpen", "lastUpdateDate", "sessionList"]
HKPL_STAMP = "%Y-%m-%d %H:%M:%S"  # Hong Kong time, no zone


def hkpl_time(value, where: str) -> dt.datetime:
    try:
        return dt.datetime.strptime(value, HKPL_STAMP)
    except (TypeError, ValueError):
        raise Broken(f"{where} is not 'YYYY-MM-DD hh:mm:ss': {value!r}") from None


@check("hk-facilities", "public library computer workstations (availability by session)")
def _():
    libraries = fetch_json(HKPL_PC + "language=en-US&sizePerPage=9999")
    need(isinstance(libraries, list) and len(libraries) > 30,
         f"sizePerPage=9999 should return every library (more than one page of 30): {str(libraries)[:120]}")
    codes = [lib.get("libraryCode") for lib in libraries]
    need(len(set(codes)) == len(codes) and "HKCL" in codes, "library codes repeat, or HKCL (used in the skill's example) is gone")
    now = dt.datetime.now(HKT).replace(tzinfo=None)
    for lib in libraries:
        code = lib.get("libraryCode")
        has_keys(lib, HKPL_KEYS, f"library {code}")
        need(isinstance(lib["isOpen"], bool), f"library {code}: isOpen is not a boolean: {lib['isOpen']!r}")
        built = hkpl_time(lib["lastUpdateDate"], f"library {code}: lastUpdateDate")
        need(abs(now - built) < dt.timedelta(hours=2),
             f"library {code}: lastUpdateDate {lib['lastUpdateDate']} is not Hong Kong time near now ({now:%Y-%m-%d %H:%M})")
        need(isinstance(lib["sessionList"], list) and len(lib["sessionList"]) <= 2,
             f"library {code}: sessionList is not a list of at most two sessions: {str(lib['sessionList'])[:160]}")
        previous = None
        for session in lib["sessionList"]:
            has_keys(session, ["sessionStart", "sessionEnd", "workstationGroup"], f"library {code}: session")
            start = hkpl_time(session["sessionStart"], f"library {code}: sessionStart")
            end = hkpl_time(session["sessionEnd"], f"library {code}: sessionEnd")
            need(start < end and end - start <= dt.timedelta(hours=1),
                 f"library {code}: session {session['sessionStart']} to {session['sessionEnd']} is not at most one hour")
            need(previous is None or start >= previous, f"library {code}: sessions are not in time order")
            need(start.date() == built.date(), f"library {code}: session {session['sessionStart']} is not on the day of lastUpdateDate {lib['lastUpdateDate']}")
            previous = end
            need(isinstance(session["workstationGroup"], list), f"library {code}: workstationGroup is not a list")
            for group in session["workstationGroup"]:
                has_keys(group, ["groupId", "groupName", "availableWktNumber"], f"library {code}: workstation group")
                free = group["availableWktNumber"]
                need(isinstance(free, int) and not isinstance(free, bool) and free >= 0,
                     f"library {code}: availableWktNumber is not a count: {free!r}")
        if code == "MKL":  # the test entry the skill tells agents to skip
            need((lib["libraryDisplayName"] or "").strip() == "Mock Library", f"MKL is no longer the 'Mock Library' test entry: {lib['libraryDisplayName']!r}")

    first_page = fetch_json(HKPL_PC + "language=en-US")
    need([lib["libraryCode"] for lib in first_page] == codes[:30], "without sizePerPage the API no longer returns just the first 30 libraries")
    one = fetch_json(HKPL_PC + "language=en-US&sizePerPage=9999&libraryCode=HKCL")
    need(len(one) == 1 and one[0]["libraryCode"] == "HKCL" and "Central Library" in (one[0]["libraryDisplayName"] or ""),
         f"libraryCode=HKCL: {str(one)[:160]}")
    need(fetch_json(HKPL_PC + "language=en-US&sizePerPage=9999&libraryCode=NOSUCH") == [], "an unknown libraryCode no longer returns []")

    chinese = fetch_json(HKPL_PC + "sizePerPage=9999&libraryCode=HKCL")
    need(len(chinese) == 1 and chinese[0]["libraryDisplayName"] == "香港中央圖書館",
         f"without language the answer is no longer Traditional Chinese: {str(chinese)[:160]}")
    for lang in ("zh-HK", "zh-CN"):
        other = fetch_json(HKPL_PC + f"language={lang}&sizePerPage=9999")
        need(len(other) == len(codes) and all(lib["libraryDisplayName"] for lib in other), f"language={lang}: libraries or names are missing")
    wrong = fetch_json(HKPL_PC + "language=en&sizePerPage=9999&libraryCode=HKCL")
    need(len(wrong) == 1 and wrong[0]["libraryDisplayName"] is None and wrong[0]["address"] is None,
         f"an unsupported language value no longer returns null names: {str(wrong)[:160]}")


# --------------------------------------------------------------------------- hospital: family medicine clinic quota
FMC_QUOTA = "https://www.ha.org.hk/pas_gopc/pas_gopc_avg_quota_pdf/g0_9uo7a_p-{}.json"
FMC_CATALOGUE = "https://data.gov.hk/en-data/api/3/action/package_show?id=hospital-hadata-fmc-quota"
FMC_LIST = "https://www.ha.org.hk/opendata/facility-fmc.json"
# The page hk-hospital links to shows this content in a frame.
FMC_BOOKING_PAGE = "https://www.ha.org.hk/visitor/ha_view_content.asp?Parent_ID=10042&Content_ID=10052&Dimension=100&Lang=ENG&Ver=HTML&Change_Page=1"
FMC_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
FMC_KEYS = ["Period", "District", "Clinic", "Doctor Consultation Sessions"] + FMC_DAYS
# Permissible values from the Hospital Authority's data specification.
FMC_DISTRICTS = {"Central & Western", "Eastern", "Islands", "Kowloon City", "Kwai Tsing", "Kwun Tong", "North", "Sai Kung", "Sham Shui Po",
                 "Shatin", "Southern", "Tai Po", "Tsuen Wan", "Tuen Mun", "Wan Chai", "Wong Tai Sin", "Yau Tsim Mong", "Yuen Long"}
FMC_NA = {"en": "N/A", "tc": "不適用", "sc": "不适用"}
FMC_SESSION = {"en": r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun|to|and|AM|PM|Evening|Public Holiday|[(), ])+",
               "tc": r"(?:星期|[一二三四五六日]|至|及|上午|下午|晚上|公眾假期|[()、, ])+"}
# What the skill tells agents to search for in the session text: English word -> the Chinese one.
FMC_WANT = {"Evening": "晚上", "Sun": "日(", "Public Holiday": "公眾假期"}


def fmc_quota(lang: str) -> list[dict]:
    """The quota file. Its path segment looks generated and a wrong path answers HTTP 200 with an HTML page, so say where it went."""
    url = FMC_QUOTA.format(lang)
    try:
        rows = fetch_json(url)
    except Broken as e:
        try:
            now = [r["url"] for r in fetch_json(FMC_CATALOGUE)["result"]["resources"] if r["url"].endswith(".json")]
        except (Broken, Unreachable, KeyError, TypeError):
            now = "could not be read"
        raise Broken(f"the clinic quota file is gone from {url} ({e}). The catalogue (hospital-hadata-fmc-quota) lists {now}: "
                     "update the three addresses in hk-hospital and FMC_QUOTA") from e
    need(isinstance(rows, list) and len(rows) >= 50, f"{url} is not a list of clinics")
    return rows


def fmc_session_days(text: str) -> set[str]:
    """Weekdays named in an English session text: 'Mon to Fri (AM) Sat (AM)' -> the six of them."""
    names = [d[:3] for d in FMC_DAYS]
    found = set(re.findall("|".join(names), text))
    for a, b in re.findall(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun) to (Mon|Tue|Wed|Thu|Fri|Sat|Sun)", text):
        found |= set(names[names.index(a):names.index(b) + 1])
    return found


@check("hk-hospital", "family medicine clinic quota")
def _():
    listed = (ROOT / "hk-hospital" / "SKILL.md").read_text(encoding="utf-8")
    rows = fmc_quota("en")
    for r in rows:
        need(isinstance(r, dict) and list(r) == FMC_KEYS, f"row keys changed: {list(r) if isinstance(r, dict) else r}")
        where = r["Clinic"]
        need(isinstance(where, str) and where == where.strip() and where, f"odd clinic name {where!r}")
        need(isinstance(r["Period"], dict) and list(r["Period"]) == ["from", "to"], f"{where}: Period is {r['Period']!r}")
        need(all(isinstance(v, str) and re.fullmatch(r"\d{8}", v) for v in r["Period"].values()), f"{where}: Period is not two YYYYMMDD strings: {r['Period']}")
        need(r["District"] in FMC_DISTRICTS and f"`{r['District']}`" in listed, f"{where}: district {r['District']!r} is not in the skill")
        sessions = r["Doctor Consultation Sessions"]
        need(isinstance(sessions, str) and re.fullmatch(FMC_SESSION["en"], sessions), f"{where}: session text has undocumented words: {sessions!r}")
        for day in FMC_DAYS:
            need(isinstance(r[day], str) and re.fullmatch(r"\d+\.\d|N/A", r[day]), f"{where}: {day} is {r[day]!r}, not text with one decimal or N/A")
        # The skill says N/A marks a weekday without a session.
        with_quota = {day[:3] for day in FMC_DAYS if r[day] != "N/A"}
        need(with_quota == fmc_session_days(sessions), f"{where}: quota on {sorted(with_quota)} but sessions read {sessions!r}")
    need(len({r["Clinic"] for r in rows}) == len(rows), "a clinic appears twice")
    periods = {(r["Period"]["from"], r["Period"]["to"]) for r in rows}
    need(len(periods) == 1, f"more than one period in the file: {sorted(periods)}")
    start, end = (dt.datetime.strptime(v, "%Y%m%d").date() for v in periods.pop())
    need((end - start).days == 27, f"the period {start} to {end} is not four weeks")
    need(0 <= (HK_TODAY - end).days <= 45, f"the period ends {end}: the file is no longer replaced weekly")
    for word in FMC_WANT:
        need(any(word in r["Doctor Consultation Sessions"] for r in rows), f"no clinic has {word!r} in its sessions; the recipe filters on it")

    # Chinese files: English keys, the same rows in the same order, translated values.
    chinese = {lang: fmc_quota(lang) for lang in ("tc", "sc")}
    for lang, zh in chinese.items():
        need(len(zh) == len(rows) and all(list(r) == FMC_KEYS for r in zh), f"-{lang}.json no longer mirrors the English file")
        for en, r in zip(rows, zh):
            need(r["Period"] == en["Period"], f"-{lang}.json: rows are in another order than the English file")
            for day in FMC_DAYS:
                need(r[day] == (FMC_NA[lang] if en[day] == "N/A" else en[day]), f"-{lang}.json {r['Clinic']} {day}: {r[day]!r} against English {en[day]!r}")
            in_chinese = re.search(r"[一-鿿]", r["Clinic"]) and r["District"].endswith("區" if lang == "tc" else "区")
            need(in_chinese, f"-{lang}.json: clinic {r['Clinic']!r} or district {r['District']!r} is not translated")
            if lang == "tc":
                text = r["Doctor Consultation Sessions"]
                need(re.fullmatch(FMC_SESSION["tc"], text), f"Chinese session text has undocumented words: {text!r}")
                for word, zh_word in FMC_WANT.items():
                    need((word in en["Doctor Consultation Sessions"]) == (zh_word in text), f"{r['Clinic']}: {word!r} and {zh_word!r} do not line up: {text!r}")
    tc_districts = {r["District"] for r in chinese["tc"]}
    need({"中西區", "沙田區", "觀塘區"} <= tc_districts, f"Chinese district names changed: {sorted(tc_districts)}")
    need(FMC_NA["tc"] in listed and FMC_NA["sc"] in listed, "the Chinese N/A texts are not in the skill")

    # The join the skill documents: the name in the clinic list starts with the name in the quota file.
    places = fetch_json(FMC_LIST)
    for p in places:
        has_keys(p, ["institution_eng", "institution_tc", "address_eng", "address_tc", "latitude", "longitude"], "facility-fmc.json")
    for quota_rows, field in ((rows, "institution_eng"), (chinese["tc"], "institution_tc")):
        for r in quota_rows:
            match = [p for p in places if p[field].startswith(r["Clinic"])]
            need(len(match) == 1, f"{r['Clinic']!r} matches {len(match)} names in facility-fmc.json ({field}); the prefix join in hk-hospital no longer works")
            need(in_hong_kong(match[0]["latitude"], match[0]["longitude"]), f"{r['Clinic']}: coordinates outside Hong Kong")

    # The skill says a wrong path answers HTTP 200 with an HTML page, not HTTP 404.
    try:
        wrong = fetch(FMC_QUOTA.format("xx"), retries=0)
    except Broken as e:
        raise Broken(f"a wrong path now answers {e}; correct the edge case in hk-hospital") from e
    need(b"404 Not Found" in wrong and not wrong.lstrip().startswith(b"["), f"a wrong path now answers {wrong[:80]!r}")
    # The address in the skill must be the one the catalogue lists (the path may be regenerated).
    try:
        catalogue = [r["url"] for r in fetch_json(FMC_CATALOGUE)["result"]["resources"]]
    except Unreachable:
        catalogue = None
    if catalogue is not None:
        need(FMC_QUOTA.format("en") in catalogue, f"the catalogue now lists {[u for u in catalogue if u.endswith('.json')]}; update hk-hospital")


@check("hk-hospital", "family medicine clinic booking page")
def _():
    # hk-hospital quotes how appointments are made from this page. It is a web page, not data: only the quoted phrases are checked.
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fetch(FMC_BOOKING_PAGE).decode("utf-8", "replace")))
    for phrase in ("Family Medicine Clinics (formerly known as General Out-patient Clinics)", "available in the next 24 hours",
                   "FMC Telephone Appointment System", "Book FMC", "HA Go", "arranged by clinic staff"):
        need(phrase in text, f"the Hospital Authority's clinic page no longer says {phrase!r}; reread it and correct 'How appointments are made'")


# --------------------------------------------------------------------------- parking: government office car parks
GPA_FILE = "https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_{}.{}"
GPA_LAYER = "gpa_rcd_1633339555031_86884"
GPA_REFERENCE = ROOT / "hk-parking" / "references" / "gpa-car-parks.md"
# Column names exactly as served: three of the English ones carry a stray space.
GPA_COLUMNS = {
    "ENG": ["Car Park Name", "District ", "Car Park Address ", "Vehicle Type", "Car Park Size(include disable parking spaces)", "Height Restriction(m)",
            "Opening Hours", "Standard Chargers", "Standard cum Medium-speed Chargers", "Medium-speed Chargers", " Quick Chargers",
            "No. of Disable Parking Spaces", "Park Fee Information", "Car Park Enquiry Hotline(if available)", "Car Park Web Site(if available)"],
    "TC": ["停車場名稱", "區域", "停車場地址", "車輛類型", "停車場規模(含殘疾人士停車位)", "高度限制(米)", "開放時間", "標準充電器", "標準兼中速充電器", "中速充電器",
           "快速充電器", "殘疾人士停車位數量", "停車收費資料", "停車場查詢熱線(如適用)", "停車場網站(如適用)"],
    "SC": ["停车场名称", "区域", "停车场地址", "车辆类型", "停车场规模(含残疾人士停车位)", "高度限制(米)", "开放时间", "标准充电器", "标准兼中速充电器", "中速充电器",
           "快速充电器", "残疾人士停车位数量", "停车收费数据", "停车场查询热线(如适用)", "停车场网站(如适用)"],
}
GPA_COUNT_COLUMNS = [7, 8, 9, 10, 11]  # the four charger columns and the disabled spaces
GPA_LAYER_FIELDS = ["property_name", "property_address", "district", "opening_hours", "number_of_car_parking_spaces_by_type", "parking_fee_information"]


def gpa_loose_json(body: bytes):
    """Decode the GPA .json file the way hk-parking says it has to be decoded: without the BOM and with strict=False."""
    try:
        return json.loads(body.decode("utf-8-sig"), strict=False)
    except ValueError as e:
        raise Broken(f"not JSON even with strict=False: {body[:80]!r}") from e


def gpa_key(name: str) -> str:  # same normalisation as hk-parking/SKILL.md
    s = re.sub(r"\s*\([^)]*\)\s*$", "", name.lower())
    s = re.sub(r"\b(public )?car ?park( of)?\b", "", s)
    return re.sub(r"[^a-z0-9]", "", s)


def gpa_key_tc(name: str) -> str:  # same normalisation as hk-parking/references/gpa-car-parks.md
    s = re.sub(r"\s*[(（][^)）]*[)）]\s*$", "", name)
    return re.sub(r"\s|公眾停車場|停車場", "", s)


def gpa_rows(lang: str) -> list[dict[str, str]]:
    """The CSV with stripped column names and values, as the recipe in the skill reads it."""
    rows = fetch_csv(GPA_FILE.format(lang, "csv"))
    need(10 <= len(rows) <= 40, f"psi-t-cp_{lang}.csv has {len(rows)} rows; the skill calls it a list of about twenty car parks")
    return [{k.strip(): v.strip() for k, v in r.items()} for r in rows]


@check("hk-parking", "government office car parks: CSV and JSON files")
def _():
    skill = (ROOT / "hk-parking" / "SKILL.md").read_text(encoding="utf-8")
    listed = GPA_REFERENCE.read_text(encoding="utf-8")
    need("references/gpa-car-parks.md" in skill, "hk-parking/SKILL.md no longer links to references/gpa-car-parks.md")
    for lang, columns in GPA_COLUMNS.items():
        rows = fetch_csv(GPA_FILE.format(lang, "csv"))
        need(10 <= len(rows) <= 40, f"psi-t-cp_{lang}.csv has {len(rows)} rows; the skill calls it a list of about twenty car parks")
        for r in rows:
            need(list(r) == columns, f"psi-t-cp_{lang}.csv columns changed: {list(r)}")
            need(all(isinstance(v, str) for v in r.values()), f"psi-t-cp_{lang}.csv: a row is shorter or longer than the header: {r}")
            for i in (0, 2, 6, 12):  # name, address, opening hours, fees
                need(r[columns[i]].strip(), f"psi-t-cp_{lang}.csv: empty {columns[i]!r} for {r[columns[0]]!r}")
            for i in GPA_COUNT_COLUMNS:
                need(re.fullmatch(r"\d+", r[columns[i]].strip()), f"psi-t-cp_{lang}.csv {r[columns[0]]!r}: {columns[i]!r} is {r[columns[i]]!r}, not a count")
            need("$" in r[columns[12]], f"psi-t-cp_{lang}.csv {r[columns[0]]!r}: no $ amount in the fee text")
        if lang != "SC":
            missing = [c for c in columns if f"`{c}`" not in listed]
            need(not missing, f"columns not in references/gpa-car-parks.md: {missing}")

        # The skill warns that the .json twin is not valid JSON. If this starts failing the provider
        # has fixed the file: drop the warning and the strict=False advice from hk-parking.
        body = fetch(GPA_FILE.format(lang, "json"))
        need(body.startswith(b"\xef\xbb\xbf"), f"psi-t-cp_{lang}.json no longer starts with a byte order mark; update the warning in hk-parking")
        try:
            json.loads(body.decode("utf-8-sig"))
            strict_ok = True
        except ValueError:
            strict_ok = False
        need(not strict_ok, f"psi-t-cp_{lang}.json is now valid JSON (no raw line breaks in strings); the warning in hk-parking can go")
        need(gpa_loose_json(body) == rows, f"psi-t-cp_{lang}.json no longer holds the same rows as the CSV")

    en = gpa_rows("ENG")
    # "More than half take the public only at night, at weekends and on public holidays", and some are open all day.
    night = sum("Night-time" in r["Opening Hours"] for r in en)
    need(night * 2 > len(en), f"only {night} of {len(en)} car parks have night-time hours; correct the sentence in hk-parking")
    need(any(r["Opening Hours"].startswith("24 Hours") for r in en), "no car park is listed as '24 Hours' any more")
    need(len(gpa_rows("TC")) == len(en) == len(gpa_rows("SC")), "the three language files no longer list the same number of car parks")
    # The reference file says a query string is ignored and the file name is case-sensitive.
    plain = fetch(GPA_FILE.format("ENG", "csv"))
    need(fetch(GPA_FILE.format("ENG", "csv") + "?district=x") == plain, "a query string now changes the CSV; the file may have gained parameters")
    try:
        fetch(GPA_FILE.format("eng", "csv"), retries=0)
        lower = "a file"
    except Broken as e:
        lower = str(e)
    need(lower == "HTTP 404", f"psi-t-cp_eng.csv (lower case) now answers {lower}; correct references/gpa-car-parks.md")


@check("hk-parking", "government office car parks: CSDI layer and join to the vacancy API")
def _():
    en, tc = gpa_rows("ENG"), gpa_rows("TC")
    base = CSDI_QUERY.format(GPA_LAYER)
    feats = fetch_json(base + "where=1%3D1&outFields=*&outSR=4326&f=json").get("features")
    need(isinstance(feats, list) and feats, "the CSDI layer returned no car parks")
    for f in feats:
        a = f["attributes"]
        has_keys(a, [f"{lang}_{field}" for lang in ("en", "tc", "sc") for field in GPA_LAYER_FIELDS], "CSDI attributes")
        need(in_hong_kong(f["geometry"]["y"], f["geometry"]["x"]), f"{a['en_property_name']}: coordinates outside Hong Kong")
        need("Medium-speed Chargers:" in a["en_number_of_car_parking_spaces_by_type"], f"{a['en_property_name']}: counts are no longer spelled out in words")
    # The reference file says how the layer's names relate to the files' names.
    for r in en:
        match = [f for f in feats if f["attributes"]["en_property_name"].endswith(r["Car Park Name"])]
        need(len(match) == 1, f"{r['Car Park Name']!r} is the end of {len(match)} en_property_name values in the CSDI layer")
    for r in tc:
        match = [f for f in feats if f["attributes"]["tc_property_name"].startswith(r["停車場名稱"])]
        need(len(match) == 1, f"{r['停車場名稱']!r} is the start of {len(match)} tc_property_name values in the CSDI layer")
    lat, lon = MONG_KOK
    near = fetch_json(base + RADIUS.format(lat=lat, lon=lon, m=1500) + "&outFields=en_property_name,tc_property_name,tc_opening_hours&outSR=4326&f=json")
    for f in first(near.get("features"), "car parks within 1500 m of the example point") and near["features"]:
        metres = ((f["geometry"]["y"] - lat) * 110767) ** 2 + ((f["geometry"]["x"] - lon) * 103003) ** 2
        need(metres ** 0.5 < 1600, f"{f['attributes']['en_property_name']} is {metres ** 0.5:.0f} m away, outside the 1500 m radius")
    need(len(near["features"]) < len(feats), "the radius filter returned every car park")

    # Name join to the vacancy API, with the two key functions the skill gives.
    for rows, column, lang, key in ((en, "Car Park Name", "en_US", gpa_key), (tc, "停車場名稱", "zh_TW", gpa_key_tc)):
        info = fetch_json(PARK + "data=info&lang=" + lang)["results"]
        by_key: dict[str, list[dict]] = {}
        for p in info:
            by_key.setdefault(key(p["name"]), []).append(p)
        matched = {r[column]: by_key[key(r[column])][0] for r in rows if len(by_key.get(key(r[column]), [])) == 1}
        unmatched = [r[column] for r in rows if r[column] not in matched]
        need(len(unmatched) <= 2, f"{lang}: {len(unmatched)} of {len(rows)} car parks no longer match one name in the vacancy API: {unmatched}")
        if lang == "en_US":
            # What this list adds: the vacancy API has no opening hours or fees for these car parks.
            with_hours = [n for n, p in matched.items() if "openingHours" in p]
            need(len(with_hours) * 2 < len(matched), f"the vacancy API now has openingHours for {with_hours}; say so in hk-parking")
            # By position: each CSDI point has a vacancy API car park close by (the fallback for the one that does not match by name).
            far = []
            for f in feats:
                nearest = min(((p["latitude"] - f["geometry"]["y"]) * 110767) ** 2 + ((p["longitude"] - f["geometry"]["x"]) * 103003) ** 2 for p in info) ** 0.5
                if nearest > 200:
                    far.append((f["attributes"]["en_property_name"], round(nearest)))
            need(len(far) <= 2, f"CSDI points with no vacancy API car park within 200 m: {far}")
            vacancy = {p["park_Id"] for p in fetch_json(PARK + "data=vacancy")["results"]}
            need(sum(p["park_Id"] in vacancy for p in matched.values()) >= len(matched) - 2, "the matched car parks are missing from data=vacancy")


# --------------------------------------------------------------------------- food safety
CFS_ALERT = "https://www.cfs.gov.hk/filemanager/foodalert/{}/{}.xml"
CFS_LANGS = {"english": "Centre for Food Safety: Food Alert / Allergy Alerts", "tc_chi": "食物安全中心:食物警報 / 致敏物警報",
             "sc_chi": "食物安全中心:食物警报 / 致敏物警报"}
CFS_PUBDATE = r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun), \d\d (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4} \d\d:\d\d:\d\d GMT"
CFS_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CFS_ITEM_TAGS = ["title", "description", "link", "pubDate"]


def cfs_alert_rows(body: str, lang: str, where: str) -> list[tuple[str, str]]:
    """Check one alert file against hk-food-safety/SKILL.md. Returns (pubDate, link without the language folder) per item."""
    need('<rss version="2.0">' in body, f"{where}: not an RSS 2.0 document")
    channel = re.sub(r"<item>.*?</item>", "", body, flags=re.S)
    need(xml_value(channel, "title") == CFS_LANGS[lang], f"{where}: channel title is now {xml_value(channel, 'title')!r}")
    channel_tags = re.findall(r"<(\w+)[ >]", channel)
    need(channel_tags == ["rss", "channel", "title", "link", "description", "language", "image", "title", "url", "link"],
         f"{where}: channel tags changed (the skill says nothing in the file tells when it was updated): {channel_tags}")
    need(f"/{lang}/whatsnew/whatsnew_fa/whatsnew_fa.html" in (xml_value(channel, "link") or ""), f"{where}: channel link is no longer the list of alerts")
    items = xml_items(body, "item")
    need(len(items) == 10, f"{where}: {len(items)} items, the skill says each file holds the 10 newest alerts")
    rows, days, midnight = [], [], 0
    for item in items:
        tags = re.findall(r"<(\w+)>", re.sub(r"<!\[CDATA\[.*?\]\]>", "", item, flags=re.S))
        need(tags == CFS_ITEM_TAGS, f"{where}: item tags are now {tags}")
        for tag in CFS_ITEM_TAGS:
            need(f"<{tag}><![CDATA[" in item, f"{where}: <{tag}> is no longer a CDATA section")
        title, desc, link, pub = (xml_value(item, tag) for tag in CFS_ITEM_TAGS)
        need(title.strip(), f"{where}: an item has an empty title")
        need(re.fullmatch(CFS_PUBDATE, pub), f"{where}: pubDate format changed: {pub!r}")
        hour, minute, second = (int(x) for x in pub[17:25].split(":"))
        when = dt.datetime(int(pub[12:16]), CFS_MONTHS.index(pub[8:11]) + 1, int(pub[5:7]), hour, minute, second) + dt.timedelta(hours=8)
        days.append(when)
        midnight += pub.endswith("16:00:00 GMT")
        start = link.rfind("http")  # documented oddity: the site address written in front of the real link; drop it
        doubled = link[:start] == "http://www.cfs.gov.hk"
        link = link[start:]
        alert = re.fullmatch(rf"http://www\.cfs\.gov\.hk/{lang}/whatsnew/whatsnew_fa/(\d{{4}})_\d+\.html", link)
        press = re.fullmatch(rf"https?://www\.cfs\.gov\.hk/{lang}/press/(\d{{8}})_\d+\.html", link)
        if alert:
            need(desc.strip(), f"{where}: alert page item without product details: {link}")
            need(int(alert.group(1)) == when.year, f"{where}: year in {link} differs from pubDate + 8 hours ({when})")
        elif press:
            need(press.group(1) == when.strftime("%Y%m%d"), f"{where}: date in {link} is not pubDate + 8 hours ({when}): the time zone note is wrong")
        else:
            need(doubled, f"{where}: undocumented kind of link {link!r}")
        if desc.strip():
            need(re.search(r"<p>|<br", desc) and re.search(r"[:：]", desc), f"{where}: description is no longer HTML lines of 'Label: value': {desc[:80]!r}")
        rows.append((pub, re.sub(rf"/{lang}/", "/LANG/", link) if alert or press else ""))
    need(days == sorted(days, reverse=True), f"{where}: items are no longer newest first")
    need(midnight * 2 >= len(items), f"{where}: pubDate is no longer midnight Hong Kong time written as 16:00:00 GMT")
    return rows


def cfs_alert_file(name: str) -> None:
    rows = {}
    for lang in CFS_LANGS:
        url = CFS_ALERT.format(lang, name)
        raw = fetch(url)
        need(raw.startswith(b"\xef\xbb\xbf"), f"{url}: no longer starts with a UTF-8 byte order mark")
        rows[lang] = cfs_alert_rows(raw.decode("utf-8-sig", "replace"), lang, url)
    need(rows["english"] == rows["tc_chi"] == rows["sc_chi"], "the three language files no longer hold the same alerts in the same order")
    try:
        fetch(CFS_ALERT.format("en", name), retries=0)
        answer = "HTTP 200"
    except Broken as e:
        answer = str(e)
    need(answer == "HTTP 404", f"an unknown language folder now answers {answer}, the skill says HTTP 404")


@check("hk-food-safety", "food alerts: the Centre's RSS feed")
def _():
    cfs_alert_file("foodalert")


@check("hk-food-safety", "food alerts: open-data copy")
def _():
    cfs_alert_file("foodalert_datagovhk")


# --------------------------------------------------------------------------- doc URLs
URL_RE = re.compile(r"https?://[^\s)\"'`<>|\\]+")
# Links to this project itself (badges, issue forms) say nothing about the data providers.
SELF_LINKS = ("https://github.com/samsonllam/hk-open-data-skills",)
# Not a data provider, and it answers HTTP 403 to every script: checking it can only ever SKIP.
BLOCKS_SCRIPTS = ("https://www.npmjs.com/",)
STRICT_RETRY_PAUSE = 60  # seconds before --strict tries the unreachable checks again


def doc_urls() -> dict[str, list[str]]:
    """Every fetchable URL in the markdown files -> the files that mention it.

    Skipped: templates (`{STOP_ID}`), shell substitutions (`$(date ...)`), links to
    this repository, links to sites that refuse scripts (BLOCKS_SCRIPTS), and API base
    paths, i.e. URLs that are only a prefix of a longer URL in the docs.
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
        if url.startswith(SELF_LINKS + BLOCKS_SCRIPTS):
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
    ap.add_argument("--strict", action="store_true", help="try unreachable checks once more, then treat them as failures")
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
        again = [i for i, r in enumerate(results) if r[0] == "SKIP"] if args.strict else []
        if again:  # a second look after a pause: one bad minute at a provider is not an outage
            print(f"{len(again)} unreachable, trying again in {STRICT_RETRY_PAUSE} s", flush=True)
            time.sleep(STRICT_RETRY_PAUSE)
            for i, result in zip(again, pool.map(lambda i: run_one(*jobs[i]), again)):
                results[i] = result

    order = {"FAIL": 0, "SKIP": 1, "PASS": 2}
    for status, skill, name, detail in sorted(results, key=lambda r: (order[r[0]], r[1], r[2])):
        print(f"{status}  {skill:14} {name}" + (f"\n      {detail}" if detail else ""))
    counts = {s: sum(r[0] == s for r in results) for s in order}
    print(f"\n{counts['PASS']} passed, {counts['FAIL']} failed, {counts['SKIP']} skipped (unreachable)")
    if args.strict and counts["SKIP"]:
        print("--strict: the skipped checks were unreachable twice and count as failures")

    if args.report:
        lines = [f"Endpoint check on {dt.date.today()}: {counts['PASS']} passed, {counts['FAIL']} failed, {counts['SKIP']} skipped.", ""]
        titles = {"FAIL": "FAIL", "SKIP": "SKIP"}
        if args.strict:
            titles["SKIP"] = "SKIP (unreachable twice; the docs may be right, but nothing was checked)"
        for status in ("FAIL", "SKIP"):
            rows = [r for r in results if r[0] == status]
            if rows:
                lines += [f"### {titles[status]}", ""] + [f"- **{r[1]}** — {r[2]}: `{r[3]}`" for r in rows] + [""]
        lines.append("Run `python3 scripts/check_endpoints.py` locally to reproduce.")
        Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")

    return 1 if counts["FAIL"] or (args.strict and counts["SKIP"]) else 0


if __name__ == "__main__":
    sys.exit(main())
