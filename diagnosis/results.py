"""H1: actual points vs points expected from each match's xG (independent Poisson goals)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import poisson
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import ROOT, TEAM

N = 12  # goals above this have negligible probability

def match_probs(hx, ax):
    """(P home win, P draw, P away win) from the two xG values."""
    g = np.arange(N + 1)
    m = np.outer(poisson.pmf(g, hx), poisson.pmf(g, ax))
    return np.tril(m, -1).sum(), np.trace(m), np.triu(m, 1).sum()

def team_games(x, team=TEAM):
    """One row per game for `team`: points, expected points, and the variance of expected points."""
    rows = []
    for r in x[(x.home == team) | (x.away == team)].itertuples():
        pw, pd_, pl = match_probs(r.home_xg, r.away_xg)
        if r.home != team: pw, pl = pl, pw
        gf, ga = (r.home_goals, r.away_goals) if r.home == team else (r.away_goals, r.home_goals)
        pts = 3 * (gf > ga) + (gf == ga)
        e = 3 * pw + pd_
        rows.append(dict(gw=r.gw, opp=r.away if r.home == team else r.home, gf=gf, ga=ga, pts=pts, xpts=e,
                         var=9 * pw + pd_ - e ** 2))
    return pd.DataFrame(rows)

def summary(g):
    """Actual vs expected points, and how many sd apart (the sd is the luck you'd expect from xG alone)."""
    sd = g["var"].sum() ** 0.5
    return dict(games=len(g), pts=int(g.pts.sum()), xpts=round(g.xpts.sum(), 1), sd=round(sd, 1),
                z=round((g.pts.sum() - g.xpts.sum()) / sd, 2))

if __name__ == "__main__":
    g = team_games(pd.read_csv(ROOT / "tracking" / "fpl_xg.csv"))
    g = g[g.gf.notna()]
    print(g.round(2).to_string(index=False)); print(summary(g))
