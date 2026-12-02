"""Player "impact points" and a test of what they explain. Evidence first, like the odd-factor tests.
Impact of a player before a match = his points per 90 (FPL points, shrunk toward his position's average) above that average, over his team's last 10 matches of the season.
A usual starter (played 60+ minutes in at least 6 of those 10) with 0 minutes in a match counts as missing; points lost = his impact minus the best bench player's at his position (never below 0).
Absence is a proxy: 0 minutes can also mean rotated, dropped or transferred. History: the public FPL dataset (vaastav/Fantasy-Premier-League), seasons 2020/21 to now, in data/fpl_hist/.
Test: do points lost explain goal difference beyond team strength (pi-ratings), and anything beyond what the bookmakers already price?  python impact.py"""
import json, numpy as np, pandas as pd
from scipy import stats
from config import DATA, REPORTS

FPL = {"Man Utd": "Man United", "Spurs": "Tottenham", "Sheffield Utd": "Sheffield United"}   # FPL name -> results-file name
W, K, MINSTART = 10, 900, 6

def load():
    fs = []
    for p in sorted((DATA / "fpl_hist").glob("20*.csv")):
        d = pd.read_csv(p, low_memory=False, usecols=["name", "position", "team", "minutes", "total_points", "fixture", "was_home", "kickoff_time", "team_h_score", "team_a_score"])
        d["season"] = p.stem; fs.append(d)
    d = pd.concat(fs, ignore_index=True); d["team"] = d.team.replace(FPL); d["date"] = pd.to_datetime(d.kickoff_time.str[:10]); return d

def points_lost(d):
    """One row per team-match with at least W earlier matches that season: points lost to missing usual starters, how many, goals for/against."""
    st = d[d.minutes >= 60]; base = (st.groupby("position").total_points.sum() / st.groupby("position").minutes.sum() * 90).to_dict()
    out = []
    for (season, team), g in d.groupby(["season", "team"]):
        fixes = g.groupby("fixture").date.first().sort_values(); order = list(fixes.index)
        for i in range(W, len(order)):
            win, cur = order[i - W:i], g[g.fixture == order[i]]
            if cur.empty: continue
            hist = g[g.fixture.isin(win)]
            per = hist.groupby("name").agg(pos=("position", "first"), mins=("minutes", "sum"), pts=("total_points", "sum"), starts=("minutes", lambda m: int((m >= 60).sum())))
            per["q"] = ((per.pts + K * per.pos.map(base) / 90) / (per.mins + K) * 90) - per.pos.map(base)   # shrunk points per 90 above position average
            usual = per[per.starts >= MINSTART]; bench = per[(per.starts < MINSTART) & (per.mins >= 90)]
            repl = bench.groupby("pos").q.max().to_dict(); missing = cur[(cur.minutes == 0) & cur.name.isin(usual.index)].name
            lost = sum(max(0.0, usual.q[n] - repl.get(usual.pos[n], 0.0)) for n in missing)
            nr = sum(max(0.0, usual.q[n]) for n in missing); ng = int(sum(usual.q[n] > 0 for n in missing)); ndef = int(sum(usual.pos[n] in ('GK', 'DEF') for n in missing))
            r = cur.iloc[0]; gf, ga = (r.team_h_score, r.team_a_score) if r.was_home else (r.team_a_score, r.team_h_score)
            out.append(dict(season=season, date=r.date, team=team, home=bool(r.was_home), lost=lost, lost_norepl=nr, n_good=ng, n_gkdef=ndef, n_missing=len(missing), gf=gf, ga=ga))
    return pd.DataFrame(out)

def ols(y, X):
    """Coefficients, heteroskedasticity-robust standard errors and p-values (normal approximation)."""
    b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; XtXi = np.linalg.inv(X.T @ X)
    V = XtXi @ (X.T * e ** 2) @ X @ XtXi * len(y) / (len(y) - X.shape[1]); se = np.sqrt(np.diag(V))
    return b, se, 2 * (1 - stats.norm.cdf(np.abs(b / se)))

def matches(tm):
    """Join the two team rows of each match to the results file (pi-ratings, bookmaker probabilities, score)."""
    f = pd.read_csv(DATA / "features.csv", parse_dates=["Date"], low_memory=False); f = f[f.played & f.p_h.notna() & f.d_pi.notna()]
    h, a = tm[tm.home].rename(columns=lambda c: c + "_h" if c not in ("season", "date", "team") else c), tm[~tm.home].rename(columns=lambda c: c + "_a" if c not in ("season", "date", "team") else c)
    h, a = h.rename(columns={"team": "HomeTeam"}), a.rename(columns={"team": "AwayTeam"})
    m = h.merge(a, on=["season", "date"]).drop_duplicates(["HomeTeam", "AwayTeam", "date"])
    m = m.merge(f[["Date", "HomeTeam", "AwayTeam", "d_pi", "p_h", "p_d", "p_a", "FTHG", "FTAG"]], on=["HomeTeam", "AwayTeam"])
    return m[(m.date - m.Date).abs() <= pd.Timedelta(days=1)].drop_duplicates(["HomeTeam", "AwayTeam", "date"])

def main():
    tm = points_lost(load()); m = matches(tm); gd = (m.FTHG - m.FTAG).values.astype(float); n = len(m)
    X = np.column_stack([np.ones(n), m.d_pi, m.lost_h, m.lost_a]); b, se, p = ols(gd, X)
    pts = np.select([m.FTHG > m.FTAG, m.FTHG == m.FTAG], [3, 1], 0) - (3 * m.p_h + m.p_d); X2 = np.column_stack([np.ones(n), m.lost_h - m.lost_a]); b2, se2, p2 = ols(pts.values.astype(float), X2)
    Xc = np.column_stack([np.ones(n), m.d_pi, m.n_missing_h, m.n_missing_a]); bc, sec, pc = ols(gd, Xc)
    var = {}
    for k, (hc, ac) in dict(lost_with_replacement=("lost_h", "lost_a"), lost_without_replacement=("lost_norepl_h", "lost_norepl_a"), missing_count=("n_missing_h", "n_missing_a"),
                            missing_above_average=("n_good_h", "n_good_a"), missing_goalkeepers_defenders=("n_gkdef_h", "n_gkdef_a")).items():
        bb, ss, pp = ols(gd, np.column_stack([np.ones(n), m.d_pi, m[hc], m[ac]])); r2 = 1 - ((gd - np.column_stack([np.ones(n), m.d_pi, m[hc], m[ac]]) @ bb) ** 2).sum() / ((gd - gd.mean()) ** 2).sum()
        var[k] = dict(home=float(bb[2]), home_p=float(pp[2]), away=float(bb[3]), away_p=float(pp[3]), r2=float(r2))
    res = dict(variants=var, matches=int(n), seasons=sorted(m.season.unique().tolist()), mean_lost=float(tm.lost.mean()), share_matches_with_a_missing_starter=float((tm.n_missing > 0).mean()),
               gd_model=dict(home_lost=dict(coef=float(b[2]), se=float(se[2]), p=float(p[2])), away_lost=dict(coef=float(b[3]), se=float(se[3]), p=float(p[3])), pi=float(b[1])),
               count_only=dict(home_missing=dict(coef=float(bc[2]), p=float(pc[2])), away_missing=dict(coef=float(bc[3]), p=float(pc[3]))),
               vs_bookmakers=dict(net_lost_coef=float(b2[1]), se=float(se2[1]), p=float(p2[1])))
    (REPORTS / "impact_test.json").write_text(json.dumps(res, indent=1)); return res, tm

if __name__ == "__main__":
    r, tm = main(); print(json.dumps(r, indent=1)); print(tm.groupby("season").lost.describe().round(2))
