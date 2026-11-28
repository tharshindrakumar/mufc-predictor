"""Goal and card minutes from API-Football (free key: sign up yourself, then put it in env APIFOOTBALL_KEY or data/apifootball.key, gitignored).
One request per match (the free plan has no batch lookup), so a full season takes about four days of runs. Pools Premier League events into one league-wide minute distribution (data/minutes.json) used by the match simulator. Without a key this does nothing.
The free plan allows about 100 requests a day and, as far as I know, only older seasons, which is fine: goal timing is stable. Progress is cached, so each run adds a few more matches."""
import json, os, time
import requests
from config import DATA, ROOT

BASE, SEASONS, MIN_GOALS = "https://v3.football.api-sports.io", [2023, 2022, 2021], 300
BUDGET = int(os.environ.get("MINUTES_BUDGET", 90))   # requests per run; the free plan allows about 100 a day, so extra daily runs set 0
CACHE, OUT = ROOT / "tracking" / "minutes_events.json", DATA / "minutes.json"   # the cache is tracked in git so a fresh machine (the cloud job) keeps the progress

def parse(fixtures):
    """{fixture id: [[type, minute], ...]}; type goal / yellow / red. Stoppage time folds into minute 45 or 90."""
    out = {}
    for f in fixtures:
        ev = []
        for e in f.get("events") or []:
            m = (e.get("time") or {}).get("elapsed")
            if m is None: continue
            m, d = min(int(m), 90), e.get("detail") or ""
            if e.get("type") == "Goal" and "Missed" not in d: ev.append(["goal", m])
            elif e.get("type") == "Card": ev.append(["red" if "Red" in d or "Second" in d else "yellow", m])
        out[str(f["fixture"]["id"])] = ev
    return out

def distribution(cache):
    """Per type: 90 probabilities (minute 1..90), lightly smoothed. None until there is enough data."""
    res = {}
    for t in ("goal", "yellow", "red"):
        c = [0.0] * 90
        for ev in cache.values():
            for k, m in ev:
                if k == t and 1 <= m <= 90: c[m - 1] += 1
        if t == "goal" and sum(c) < MIN_GOALS: return None
        sm = [sum(c[max(0, i - 2):i + 3]) / len(c[max(0, i - 2):i + 3]) for i in range(90)]
        s = sum(sm) or 1; res[t] = [round(x / s, 5) for x in sm]
    return res

def get(path, key, retry=False, **params):
    r = requests.get(BASE + path, headers={"x-apisports-key": key}, params=params, timeout=30)
    if r.status_code == 429 and not retry: time.sleep(65); return get(path, key, retry=True, **params)
    r.raise_for_status(); j = r.json()
    if j.get("errors") and "rateLimit" in j["errors"] and not retry: time.sleep(65); return get(path, key, retry=True, **params)   # free plan: 10 requests a minute
    if j.get("errors"): raise RuntimeError(str(j["errors"])[:120])   # plan / rate-limit messages; they never contain the key
    return j["response"]

def main():
    key = os.environ.get("APIFOOTBALL_KEY") or ((DATA / "apifootball.key").read_text().strip() if (DATA / "apifootball.key").exists() else "")
    if not key: return "minutes: no key set (optional)"
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}; used = 0
    try:
        for season in SEASONS:
            if used >= BUDGET: break
            ids = [str(f["fixture"]["id"]) for f in get("/fixtures", key, league=39, season=season, status="FT")]; used += 1
            todo = [i for i in ids if i not in cache]
            for i in todo:   # the free plan has no batch (ids) parameter: one request per match
                if used >= BUDGET: break
                cache.update(parse([{"fixture": {"id": i}, "events": get("/fixtures/events", key, fixture=i)}])); used += 1; time.sleep(6.2)   # stay under 10 requests a minute
    except requests.RequestException: msg = "minutes: network error"   # the exception text can hold the URL: never print it
    except RuntimeError as ex: msg = f"minutes: API said {ex}"
    else: msg = ""
    DATA.mkdir(exist_ok=True); CACHE.write_text(json.dumps(cache))
    d = distribution(cache)
    if d: OUT.write_text(json.dumps(d))
    return msg or f"minutes: {len(cache)} matches cached, {'ready' if d else 'not enough yet'}"

if __name__ == "__main__":
    print(main())
