"""European matches of English clubs (a rotation / congestion signal) from fixturedownload.com's full-competition feeds: Champions League 2017/18+, Europa League 2019/20+,
Conference League 2024/25+. Domestic cups are not available. Past seasons are cached; the current season is refreshed every run -> data/europe.csv (team, date, comp)."""
import json
import pandas as pd, requests
from config import DATA
from nextgame import HEADERS, RENAME

COMPS = {"champions-league": 2017, "europa-league": 2019, "conference-league": 2024}
EXTRA = {"Man Utd": "Man United", "Spurs": "Tottenham", "Wolverhampton": "Wolves", "Nottingham Forest": "Nott'm Forest", "Brighton and Hove Albion": "Brighton", "West Bromwich Albion": "West Brom"}

def season_now():
    t = pd.Timestamp.now(); return t.year if t.month >= 7 else t.year - 1

def clean(name, known):
    n = {**RENAME, **EXTRA}.get(name, name)
    if n in known: return n
    for k in known:   # "Leicester City" -> "Leicester"
        if n.lower().startswith(k.lower() + " ") or n.lower() == k.lower(): return k
    return None

def main():
    m = pd.read_csv(DATA / "matches.csv", usecols=["HomeTeam", "AwayTeam"]); known = sorted(set(m.HomeTeam) | set(m.AwayTeam)); cache = DATA / "europe_cache"; cache.mkdir(exist_ok=True)
    rows = []
    for comp, first in COMPS.items():
        for y in range(first, season_now() + 1):
            f = cache / f"{comp}-{y}.json"
            if y < season_now() and f.exists(): data = json.loads(f.read_text())
            else:
                r = requests.get(f"https://fixturedownload.com/feed/json/{comp}-{y}", timeout=40, headers=HEADERS)
                if r.status_code != 200 or not r.text.startswith("["): continue
                data = r.json(); f.write_text(json.dumps(data))
            for e in data:
                for side in ("HomeTeam", "AwayTeam"):
                    t = clean(e[side], known)
                    if t: rows.append(dict(team=t, date=pd.Timestamp(e["DateUtc"].replace("Z", "")).normalize(), comp=comp, away=int(side == "AwayTeam")))
    d = pd.DataFrame(rows).drop_duplicates().sort_values(["team", "date"]); d.to_csv(DATA / "europe.csv", index=False)
    return f"europe: {len(d)} club-matches, {d.team.nunique()} clubs"

if __name__ == "__main__":
    print(main())
