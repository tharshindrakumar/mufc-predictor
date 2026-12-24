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
                         var=9 * pw + pd_ - e ** 2, pw=pw, pd=pd_, pl=pl))
    return pd.DataFrame(rows)

def points_distribution(g):
    """Exact probability of each season points total if every result were drawn from its xG win/draw/loss chances.
    Index = total points. Built by convolving the games one at a time, so no normal approximation is needed."""
    dist = np.array([1.0])
    for r in g.itertuples():
        step = np.zeros(4); step[0], step[1], step[3] = r.pl, r.pd, r.pw
        dist = np.convolve(dist, step)
    return dist

def summary(g):
    """Actual vs expected points. sd and z are the normal-approximation view (sd = the luck you'd expect from xG alone).
    p_low is the exact one-sided p-value: the chance, under the xG model, of a total this low or lower.
    p_two is the two-sided version (double the smaller tail, capped at 1). 'significant' uses the usual 5% two-sided level."""
    sd = g["var"].sum() ** 0.5
    dist, pts = points_distribution(g), int(g.pts.sum())
    p_low, p_high = dist[:pts + 1].sum(), dist[pts:].sum()
    p_two = min(1.0, 2 * min(p_low, p_high))
    return dict(games=len(g), pts=pts, xpts=round(float(g.xpts.sum()), 1), sd=round(float(sd), 1),
                z=round(float((pts - g.xpts.sum()) / sd), 2), p_low=round(float(p_low), 3), p_two=round(float(p_two), 3),
                significant=bool(p_two < 0.05))

if __name__ == "__main__":
    g = team_games(pd.read_csv(ROOT / "tracking" / "fpl_xg.csv"))
    g = g[g.gf.notna()]
    print(g.round(2).to_string(index=False)); print(summary(g))
