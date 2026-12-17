"""Monte Carlo of the rest of a Premier League season from Dixon-Coles team strengths (dc.py)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
import dc
from config import DATA, TEAM

def load_matches():
    m = pd.read_csv(DATA / "matches.csv", parse_dates=["Date"]); m["played"] = m.FTHG.notna(); return m

def table(season):
    """Points, goal difference and goals for per team from the played matches of one season (a frame of that season only)."""
    p = season[season.played]; t = {}
    for h, a, hg, ag in zip(p.HomeTeam, p.AwayTeam, p.FTHG, p.FTAG):
        for team, gf, ga in ((h, hg, ag), (a, ag, hg)):
            r = t.setdefault(team, dict(pts=0, gd=0, gf=0)); r["pts"] += 3 * (gf > ga) + (gf == ga); r["gd"] += gf - ga; r["gf"] += gf
    for team in set(season.HomeTeam) | set(season.AwayTeam): t.setdefault(team, dict(pts=0, gd=0, gf=0))
    return pd.DataFrame(t).T.astype(int)

def remaining(season):
    """Every home/away pairing of the season's teams that has not been played yet."""
    teams = sorted(set(season.HomeTeam) | set(season.AwayTeam)); done = set(zip(season[season.played].HomeTeam, season[season.played].AwayTeam))
    return [(h, a) for h in teams for a in teams if h != a and (h, a) not in done]

def simulate(model, tab, fixtures, n=20000, n_down=3, seed=0):
    """Returns (positions, teams): positions[i, j] = finishing place (1 = champion) of teams[j] in simulation i.
    Ties on points are broken by goal difference, then goals for, then a coin flip."""
    rng = np.random.default_rng(seed); teams = list(tab.index); ix = {t: i for i, t in enumerate(teams)}
    pts, gd, gf = (np.tile(tab[c].to_numpy().astype(float), (n, 1)) for c in ("pts", "gd", "gf"))
    if fixtures:
        lh, la = dc.lambdas(model, [f[0] for f in fixtures], [f[1] for f in fixtures])
        for (h, a), x, y in zip(fixtures, lh, la):
            cdf = np.cumsum(dc.grid(x, y, model["rho"]).ravel()); k = np.minimum(np.searchsorted(cdf, rng.random(n)), cdf.size - 1)
            hg, ag = k // dc.MAXG, k % dc.MAXG; i, j = ix[h], ix[a]
            pts[:, i] += 3 * (hg > ag) + (hg == ag); pts[:, j] += 3 * (ag > hg) + (hg == ag)
            gd[:, i] += hg - ag; gd[:, j] += ag - hg; gf[:, i] += hg; gf[:, j] += ag
    score = pts * 1e6 + (gd + 500) * 1e3 + gf + rng.random(pts.shape) * 0.5      # shortcut: no head-to-head tie-break, which the league uses after goal difference
    order = np.argsort(-score, axis=1); positions = np.empty_like(order); rows = np.arange(n)[:, None]
    positions[rows, order] = np.arange(1, len(teams) + 1)[None, :]
    return positions, teams

def summary(positions, teams, n_down=3):
    """Per team: probability of each finishing place, of the bottom `n_down`, and the mean place."""
    n_t = len(teams); pos = pd.DataFrame({t: np.bincount(positions[:, j], minlength=n_t + 1)[1:] / len(positions) for j, t in enumerate(teams)}).T
    pos.columns = range(1, n_t + 1)
    return pd.DataFrame(dict(p_bottom=pos.iloc[:, n_t - n_down:].sum(axis=1), mean_place=(pos * pos.columns).sum(axis=1))).join(pos)

def fit_and_simulate(m, season, xi=None, n=20000, seed=0):
    """Fit Dixon-Coles on matches before the last played day of `season` and simulate what is left. xi overrides the time-decay rate."""
    old = dc.XI
    if xi is not None: dc.XI = xi
    try: model = dc.fit(m, season[season.played].Date.max() + pd.Timedelta(days=1))
    finally: dc.XI = old
    tab = table(season); pos, teams = simulate(model, tab, remaining(season), n=n, seed=seed)
    return summary(pos, teams), model, tab

if __name__ == "__main__":
    import time
    m = load_matches(); season = m[m.Season == m.Season.max()]; t = time.time()
    s, _, tab = fit_and_simulate(m, season, n=5000)
    print(f"{time.time() - t:.0f}s"); print(s[["p_bottom", "mean_place"]].join(tab[["pts"]]).sort_values("p_bottom", ascending=False).head(8).round(3))
