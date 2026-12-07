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
import datetime as dt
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


def fetch(url: str, retries: int = 2) -> bytes:
    last: Exception | None = None
    for attempt in range(retries + 1):
        if attempt:
            time.sleep(3 * attempt)  # back off: several of these APIs rate-limit bursts
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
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


def fetch_json(url: str):
    body = fetch(url)
    try:
        return json.loads(body.decode("utf-8-sig"))
    except ValueError as e:
        raise Broken(f"not JSON: {body[:80]!r}") from e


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
