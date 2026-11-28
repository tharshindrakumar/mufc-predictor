"""Real team xG per match and the starting XIs for the current season, from the public Fantasy Premier League feed.
FPL publishes player xG per gameweek for the current season only, so this file starts at gameweek 1 of the season and grows daily."""
import pandas as pd, requests
from config import ROOT
from nextgame import HEADERS, RENAME

OUT = ROOT / "tracking" / "fpl_xg.csv"
POS = {1: "GK", 2: "DEF", 3: "MID", 4: "FWD"}
get = lambda path: requests.get(f"https://fantasy.premierleague.com/api/{path}", timeout=40, headers=HEADERS).json()

def aggregate(live, players, teams, fixtures, gw):
    """live: event/<gw>/live elements; players: bootstrap elements; teams: id -> name; fixtures: fixtures of the gameweek. A team with two matches in one gameweek gets xG left blank (not separable)."""
    meta = {p["id"]: p for p in players}; xg, xi, n = {}, {}, {}
    for f in fixtures:
        for t in (f["team_h"], f["team_a"]): n[t] = n.get(t, 0) + 1
    for e in live:
        p = meta[e["id"]]; s = e["stats"]; t = p["team"]
        xg[t] = xg.get(t, 0.0) + float(s.get("expected_goals") or 0)
        if s.get("starts"): xi.setdefault(t, []).append(f"{p['web_name']}:{POS[p['element_type']]}")
    rows = []
    for f in fixtures:
        if not f["finished"]: continue
        h, a = f["team_h"], f["team_a"]; ok = n[h] == 1 and n[a] == 1
        rows.append(dict(gw=gw, kickoff=f["kickoff_time"], home=RENAME.get(teams[h], teams[h]), away=RENAME.get(teams[a], teams[a]), home_goals=f["team_h_score"], away_goals=f["team_a_score"],
                         home_xg=round(xg.get(h, 0), 2) if ok else None, away_xg=round(xg.get(a, 0), 2) if ok else None, home_xi=";".join(xi.get(h, [])), away_xi=";".join(xi.get(a, []))))
    return rows

def main():
    b = get("bootstrap-static/"); teams = {t["id"]: t["name"] for t in b["teams"]}
    old = pd.read_csv(OUT) if OUT.exists() else pd.DataFrame(); done = set(old.gw) if len(old) else set(); new = []
    for ev in b["events"]:
        if ev["finished"] and ev["id"] not in done:
            new += aggregate(get(f"event/{ev['id']}/live/")["elements"], b["elements"], teams, get(f"fixtures/?event={ev['id']}"), ev["id"])
    if new: pd.concat([old, pd.DataFrame(new)]).to_csv(OUT, index=False)
    return len(new)

if __name__ == "__main__":
    print(main(), "matches added")
