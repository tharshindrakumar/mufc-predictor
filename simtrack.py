"""Just for fun: how does the app's "average game" compare with what really happened? Frozen before kickoff (append-only tracking/sim_predictions.jsonl),
scored afterwards against the public FPL per-match stats: scoreline, scorers, assisters, yellow cards, red cards. Not a model test: the average game is a summary of likeliest outcomes."""
import datetime as dt, glob, json, os, shutil, subprocess
import pandas as pd
from config import ROOT

LOG, XG, OUT = ROOT / "tracking" / "sim_predictions.jsonl", ROOT / "tracking" / "fpl_xg.csv", ROOT / "tracking" / "sim_track.json"

def node():
    return shutil.which("node") or next(iter(sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node")))[::-1]), None)   # launchd has a short PATH

def freeze(today=None):
    now = dt.datetime.now(dt.timezone.utc); late = today is None and now.hour >= 11; today = today or now.date().isoformat(); n = node(); data = ROOT / "web/public/data.json"
    if late: today = (now.date() + dt.timedelta(days=1)).isoformat()   # no kickoff times in the data: after 11:00 UTC a same-day game may have started, so only freeze later days
    if not data.exists(): return 0
    if not n: raise RuntimeError("freeze: node not found")
    out = subprocess.run([n, "scripts/freeze.mjs", str(data), today], cwd=ROOT / "web", capture_output=True, text=True, timeout=120)
    if out.returncode: raise RuntimeError(f"freeze: {out.stderr[-300:]}")
    seen = {(r["gw"], r["home"], r["away"]) for r in read_log() if valid(r)}; new = []
    for line in out.stdout.splitlines():
        r = json.loads(line)
        if (r["gw"], r["home"], r["away"]) not in seen: new.append(dict(r, logged_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")))
    if new:
        with open(LOG, "a") as f: f.writelines(json.dumps(r) + "\n" for r in new)
    return len(new)

def read_log():
    return [json.loads(x) for x in LOG.read_text().splitlines() if x.strip()] if LOG.exists() else []

def valid(r):
    return None not in r["goals"]   # 3 to 22 Dec 2026 a bug froze blank scores: those lines stay in the log but count for nothing

def counts(cell):
    out = {}
    for part in (cell.split(";") if isinstance(cell, str) and cell else []):
        name, c = part.rsplit(":", 1); out[name] = int(c)
    return out

def compare(pred, row):
    """One match: pred = frozen average game, row = actual FPL row. Per category: names we picked that happened, and real ones we picked."""
    res = {"score": [int(row.home_goals), int(row.away_goals)], "pred_score": pred["goals"]}
    res["exact"] = res["score"] == res["pred_score"]
    res["gd"] = res["score"][0] - res["score"][1] == pred["goals"][0] - pred["goals"][1]   # right margin, even if the score is not exact
    sign = lambda a, b: (a > b) - (a < b)
    res["result"] = sign(*res["score"]) == sign(*pred["goals"])
    for cat, typ, col in (("goals", "goal", "scorers"), ("assists", "goal", "assisters"), ("yellow", "yellow", "yellows"), ("red", "red", "reds")):
        named, actual = set(), {}
        for side, who in ((0, "home"), (1, "away")):
            for e in pred["events"]:
                if e["side"] == side and e["type"] == typ and (e["assist"] if cat == "assists" else e["player"]): named.add((side, e["assist"] if cat == "assists" else e["player"]))
            actual.update({(side, k): v for k, v in counts(getattr(row, f"{who}_{col}")).items()})
        res[cat] = dict(named=len(named), hit=len(named & set(actual)), actual=len(actual), caught=len(named & set(actual)))
    return res

def settle():
    if not XG.exists(): return None
    xg = pd.read_csv(XG)
    if "home_scorers" not in xg.columns: return None
    rows = []
    for p in filter(valid, read_log()):
        m = xg[(xg.gw == p["gw"]) & (xg.home == p["home"]) & (xg.away == p["away"])]
        if len(m) == 1 and pd.notna(m.iloc[0].home_xg): rows.append(dict(home=p["home"], away=p["away"], gw=p["gw"], **compare(p, m.iloc[0])))   # blank xG marks double gameweeks, not separable
    return rows

def summarise(rows, pending):
    tot = lambda c, k: sum(r[c][k] for r in rows)
    out = dict(n=len(rows), pending=pending, exact=sum(r["exact"] for r in rows), gd=sum(r["gd"] for r in rows), result=sum(r["result"] for r in rows),
               **{c: dict(named=tot(c, "named"), hit=tot(c, "hit"), actual=tot(c, "actual")) for c in ("goals", "assists", "yellow", "red")},
               noRedRight=sum(r["red"]["actual"] == 0 for r in rows), matches=rows[-12:][::-1])
    return out

def main():
    n = freeze(); rows = settle(); log = [r for r in read_log() if valid(r)]
    if rows is None: return f"simtrack: froze {n}, nothing to settle yet"
    OUT.write_text(json.dumps(summarise(rows, len(log) - len(rows)), indent=1)); return f"simtrack: froze {n} new, {len(rows)} settled"

if __name__ == "__main__":
    print(main())
