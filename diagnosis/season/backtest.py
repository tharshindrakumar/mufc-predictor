"""Backtest the season simulator: at the point each past season had every club on 15 games, predict who finishes bottom three, then score it."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from sklearn.linear_model import LogisticRegression
from diagnosis.season import season_sim as ss

GAMES, FIRST, OUT = 15, 2013, Path(__file__).parent / "backtest.csv"

def checkpoint(season, games=GAMES):
    """First date by which every club has played at least `games` matches."""
    long = pd.concat([season[["Date", "HomeTeam"]].rename(columns={"HomeTeam": "t"}), season[["Date", "AwayTeam"]].rename(columns={"AwayTeam": "t"})])
    return long.sort_values("Date").groupby("t").Date.apply(lambda d: d.iloc[games - 1]).max()

def final_bottom(season, n_down=3):
    t = ss.table(season).sort_values(["pts", "gd", "gf"], ascending=False)
    return set(t.index[-n_down:])

def run(m, seasons, n=10000):
    rows = []
    for s in seasons:
        full = m[m.Season == s]; d = checkpoint(full); cut = full.copy(); cut.loc[cut.Date > d, "played"] = False
        sm, _, tab = ss.fit_and_simulate(m, cut, n=n, seed=s); down = final_bottom(full)
        games = pd.concat([cut[cut.played].HomeTeam, cut[cut.played].AwayTeam]).value_counts()
        for t in sm.index: rows.append(dict(season=s, team=t, p_model=sm.loc[t, "p_bottom"], ppg=tab.loc[t, "pts"] / games[t], went_down=int(t in down)))
    return pd.DataFrame(rows)

def score(r):
    """Brier score per method. Baselines: constant 3/20; logistic on points per game, fitted leaving out the season being predicted."""
    r = r.copy(); r["p_const"] = 3 / 20; r["p_logit"] = 0.0
    for s in r.season.unique():
        tr, te = r[r.season != s], r.season == s
        r.loc[te, "p_logit"] = LogisticRegression().fit(tr[["ppg"]], tr.went_down).predict_proba(r.loc[te, ["ppg"]])[:, 1]
    b = {k: float(((r[k] - r.went_down) ** 2).mean()) for k in ("p_model", "p_logit", "p_const")}
    cal = r.assign(bin=pd.cut(r.p_model, [0, .05, .15, .35, .65, 1.0], include_lowest=True)).groupby("bin", observed=True).agg(n=("went_down", "size"), predicted=("p_model", "mean"), actual=("went_down", "mean"))
    return b, cal, r

if __name__ == "__main__":
    m = ss.load_matches(); r = run(m, range(FIRST, m.Season.max()))
    b, cal, r = score(r); r.to_csv(OUT, index=False)
    print({k: round(v, 4) for k, v in b.items()}, f"| {r.season.nunique()} seasons, {int(r.went_down.sum())} relegations"); print(cal.round(3).to_string())
