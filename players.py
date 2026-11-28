"""Player-level inputs for the match simulator, from the public Fantasy Premier League feed (current season only).
Per gameweek we cache each player's goals, assists, expected goals/assists, cards and minutes; rates are shrunk towards the position average so
players with few minutes do not get extreme values. The simulator and its backtest (player_backtest.py) both use these functions."""
import json
import numpy as np, pandas as pd, requests
from config import DATA, ROOT
from nextgame import HEADERS, RENAME

POS = {1: "GK", 2: "DEF", 3: "MID", 4: "FWD"}
LIVE = DATA / "fpl_live"
K = 270            # minutes of position-average "prior" mixed into every player's rate (three full matches)
get = lambda path: requests.get(f"https://fantasy.premierleague.com/api/{path}", timeout=40, headers=HEADERS).json()

def meta(boot):
    teams = {t["id"]: RENAME.get(t["name"], t["name"]) for t in boot["teams"]}
    return {e["id"]: dict(team=teams[e["team"]], name=e["web_name"], pos=e["element_type"], status=e["status"], chance=e["chance_of_playing_next_round"]) for e in boot["elements"]}

def refresh_live(boot):
    """Cache every finished gameweek's per-player stats (finished gameweeks never change)."""
    LIVE.mkdir(parents=True, exist_ok=True); n = 0
    for ev in boot["events"]:
        f = LIVE / f"gw{ev['id']}.json"
        if ev["finished"] and not f.exists():
            els = get(f"event/{ev['id']}/live/")["elements"]
            f.write_text(json.dumps([dict(id=e["id"], s={k: e["stats"].get(k) for k in ("minutes", "goals_scored", "assists", "expected_goals", "expected_assists", "yellow_cards", "red_cards", "starts")}) for e in els])); n += 1
    return n

def cumulative(upto):
    """Per-player totals over gameweeks 1..upto."""
    cum = {}
    for gw in range(1, upto + 1):
        f = LIVE / f"gw{gw}.json"
        if not f.exists(): continue
        for e in json.loads(f.read_text()):
            s, c = e["s"], cum.setdefault(e["id"], dict(min=0, xg=0.0, xa=0.0, g=0, a=0, y=0, r=0))
            c["min"] += s["minutes"] or 0; c["xg"] += float(s["expected_goals"] or 0); c["xa"] += float(s["expected_assists"] or 0)
            c["g"] += s["goals_scored"] or 0; c["a"] += s["assists"] or 0; c["y"] += s["yellow_cards"] or 0; c["r"] += s["red_cards"] or 0
    return cum

def priors(cum, m):
    """Position-average per-90 rates over players with at least 450 minutes."""
    out = {}
    for pos in POS:
        ids = [i for i, c in cum.items() if m[i]["pos"] == pos and c["min"] >= 450] or list(cum)
        mins = max(sum(cum[i]["min"] for i in ids), 1)
        out[pos] = {k: sum(cum[i][k] for i in ids) / mins * 90 for k in ("xg", "xa", "y", "r")}
    return out

def rate(c, prior, key):
    c = c or dict(min=0, xg=0, xa=0, y=0, r=0)
    return (c[key] + prior[key] * K / 90) / (c["min"] + K) * 90

def squad(team, m, cum, pri, last_xi):
    """Assumed lineup: the team's last XI minus anyone injured or suspended, topped up from the next players (by minutes) in the same position; plus five likely substitutes."""
    pool = {i: p for i, p in m.items() if p["team"] == team}
    out_ = lambda i: pool[i]["status"] in ("i", "s", "u", "n") or (pool[i]["chance"] == 0)
    by_name = {}
    for i, p in pool.items():
        if p["name"] not in by_name or cum.get(i, {}).get("min", 0) > cum.get(by_name[p["name"]], {}).get("min", 0): by_name[p["name"]] = i
    xi = [by_name[n] for n in last_xi if n in by_name and not out_(by_name[n])]
    pos_need = {pos: sum(1 for n in last_xi if n in by_name and pool[by_name[n]]["pos"] == pos) for pos in POS}
    rest = sorted([i for i in pool if i not in xi and not out_(i)], key=lambda i: -cum.get(i, {}).get("min", 0))
    for pos in POS:   # replace missing starters like for like
        while sum(1 for i in xi if pool[i]["pos"] == pos) < pos_need[pos]:
            nxt = next((i for i in rest if pool[i]["pos"] == pos), None)
            if nxt is None: break
            xi.append(nxt); rest.remove(nxt)
    while len(xi) < min(11, len(last_xi)) and rest: xi.append(rest.pop(0))   # no like-for-like cover: next best by minutes, so the XI always has eleven
    subs = rest[:5]; rows = []
    for role, ids, f in (("start", xi, 0.9), ("sub", subs, 0.25)):
        for i in ids:
            p, c = pool[i], cum.get(i); pr = priors_pos = pri[pool[i]["pos"]]
            rows.append(dict(id=i, name=p["name"], pos=POS[p["pos"]], role=role, w=round(max(rate(c, pr, "xg"), 0.002 if p["pos"] == 1 else 0.01) * f / 90, 5), a=round(max(rate(c, pr, "xa"), 0.002) * f / 90, 5),
                             y=round(pr["y"] * f / 90, 5), r=round(pr["r"] * f / 90, 6)))   # cards: position averages (player_backtest.py: individual card history did not beat them)
    return rows

def last_xi(xg_csv, team):
    z = pd.read_csv(xg_csv); z = z[(z.home == team) | (z.away == team)].sort_values("kickoff")
    if not len(z): return []
    r = z.iloc[-1]; return [s.split(":")[0] for s in str(r.home_xi if r.home == team else r.away_xi).split(";") if s]
