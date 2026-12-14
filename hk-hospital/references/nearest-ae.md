# Nearest A&E with its waiting time

Used by the "Joining to the waiting times" section of [../SKILL.md](../SKILL.md). Prints the distance, the
category III median and the category IV–V median of every hospital with A&E, from a given point.

```python
import json, math, re, urllib.request

def load(url):
    # www.ha.org.hk answers HTTP 403 to Python's default User-Agent, so send one.
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(req).read().decode("utf-8-sig"))

def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())

waits = {key(h["hospName"]): h for h in load("https://www.ha.org.hk/opendata/aed/aedwtdata2-en.json")["waitTime"]}
here = (22.4445, 114.1705)   # the user's latitude, longitude
for h in load("https://www.ha.org.hk/opendata/facility-hosp.json"):
    if h["with_AE_service_eng"] == "Yes":
        metres = math.hypot((h["latitude"] - here[0]) * 110767, (h["longitude"] - here[1]) * 103003)
        w = waits.get(key(h["institution_eng"]), {})
        print(round(metres / 1000, 1), "km", h["institution_eng"], "|", w.get("t3p50"), "|", w.get("t45p50"))
```
