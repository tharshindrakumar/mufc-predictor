"""Usage: python predict.py --opp Arsenal --venue away --date 2026-12-19 [--odds H D A] [--kickoff 17:30] [--ref "M Oliver"] [--backtest]
Ensemble of: market (Shin de-vigged), Elo+pi ratings, regularised logit, gradient boosting (fundamentals / +market), Dixon-Coles.
Ensemble weights are LEARNED from walk-forward out-of-sample log loss (cached in data/weights.json; --backtest refreshes)."""
import argparse, datetime as dt, json, re, warnings
import numpy as np, pandas as pd
from scipy.optimize import minimize
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import dc, features
from config import *
warnings.filterwarnings("ignore")

CONTEXT = ["month", "dow", "hour", "xmas", "game_w", "ref_homewin", "ref_cards", "ref_fouls", "temp", "rain", "wind", "travel_km", "derby",
           "h_rest", "a_rest", "h_games_7d", "a_games_7d", "h_games_14d", "a_games_14d", "h_games_30d", "a_games_30d",
           "h_elo", "a_elo", "d_elo", "h_pi", "a_pi"]
MARKET = ["p_h", "p_d", "p_a"]
MKT_EXTRA = MARKET + ["sharp_gap_h", "odds_spread_h", "odds_spread_a", "p_over25", "ah", "overround"]
RATINGS = ["d_elo", "d_pi", "d_pi_all"]
NOMKT = ["ratings", "logit", "gbm", "dc"]
WITHMKT = ["mkt", "ratings", "logit", "gbm", "logit+mkt", "gbm+mkt", "dc"]

# v2 inputs: manager tenure, Europe-aware congestion/rotation, low-block style, bogey/revenge, streaks. USE_V2 is decided by ablate.py (see reports/ablation.json).
V2_TOKENS = ("tag_", "opp_tag_", "vs_tag_", "ref_club", "mgr_", "games_7d_all", "games_14d_all", "rest_all", "eu_", "post_break", "park_10", "opp_park_10", "vs_lowblock", "vs_other", "park_gap", "bogey", "h2h_last_gd", "unbeaten", "winless")
USE_V2 = False   # ablate.py: no group of v2 inputs improved out-of-sample log loss (all differences >= 0), so the live model stays v1
def is_v2(c): return re.sub(r"^(d|h|a)_", "", c).startswith(V2_TOKENS)
def fund_cols(df, v2=None):
    v2 = USE_V2 if v2 is None else v2
    base = [c for c in df if c.startswith("d_") and c not in RATINGS] + [c for c in CONTEXT if c in df]
    extra = [c for c in df if re.match(r"^(h|a)_", c) and is_v2(c)] if v2 else []
    return [c for c in dict.fromkeys(base + extra) if v2 or not is_v2(c)]
LR = lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=0.05, max_iter=3000))
GB = lambda: HistGradientBoostingClassifier(max_iter=150, learning_rate=0.04, max_depth=3, l2_regularization=5, random_state=0)
def specs(df):
    f = fund_cols(df)
    return {"ratings": (LR, RATINGS), "logit": (LR, f), "gbm": (GB, f), "logit+mkt": (LR, f + MKT_EXTRA), "gbm+mkt": (GB, f + MKT_EXTRA)}

def fit_weights(Ps, y):
    A, idx = np.stack(Ps), np.arange(len(y))
    def loss(t):
        w = np.exp(t - t.max()); w /= w.sum()
        return -np.log(np.clip(np.tensordot(w, A, 1)[idx, y], 1e-9, 1)).mean()
    t = minimize(loss, np.zeros(len(Ps)), method="Nelder-Mead", options=dict(maxiter=3000, xatol=1e-4, fatol=1e-8)).x
    w = np.exp(t - t.max()); return w / w.sum()

def metrics(p, y, mu):
    oh = np.eye(3)[y]
    return dict(logloss=log_loss(y, p, labels=[0, 1, 2]), brier=((p - oh) ** 2).sum(1).mean(), acc=(p.argmax(1) == y).mean(),
                mu_logloss=log_loss(y[mu], p[mu], labels=[0, 1, 2]))

def backtest(df, n_seasons=5):
    played = df[df.played & df.p_h.notna()]
    seasons = sorted(played.Season.unique())[-n_seasons:]
    P, ys, ss, mus = {}, [], [], []
    for S in seasons:
        tr, te = played[played.Season < S], played[played.Season == S]
        out = {"mkt": te[MARKET].values, "prior": np.tile(np.bincount(tr.y.astype(int), minlength=3) / len(tr), (len(te), 1))}
        for name, (mk, c) in specs(df).items(): out[name] = mk().fit(tr[c], tr.y.astype(int)).predict_proba(te[c])
        dcp = np.zeros((len(te), 3))
        for _, g in te.groupby([te.Date.dt.year, te.Date.dt.month]):   # refit Dixon-Coles monthly, no look-ahead
            m = dc.fit(df, g.Date.min()); dcp[te.index.get_indexer(g.index)] = dc.probs(m, g.HomeTeam.values, g.AwayTeam.values)[0]
        out["dc"] = dcp
        for k, v in out.items(): P.setdefault(k, []).append(v)
        ys.append(te.y.astype(int).values); ss += [S] * len(te); mus.append(te.mu.values == 1)
        print("backtest season", S, flush=True)
    P = {k: np.vstack(v) for k, v in P.items()}; y, ss, mu = np.concatenate(ys), np.array(ss), np.concatenate(mus)
    for key, names in (("ens_nomkt", NOMKT), ("ens_mkt", WITHMKT)):   # leave-one-season-out weights = honest ensemble estimate
        e = np.zeros((len(y), 3))
        for S in seasons:
            tr = ss != S; w = fit_weights([P[n][tr] for n in names], y[tr]); e[ss == S] = np.tensordot(w, np.stack([P[n][ss == S] for n in names]), 1)
        P[key] = e
    W = {"nomkt": dict(zip(NOMKT, fit_weights([P[n] for n in NOMKT], y).round(4).tolist())),
         "mkt": dict(zip(WITHMKT, fit_weights([P[n] for n in WITHMKT], y).round(4).tolist())), "seasons": [int(s) for s in seasons]}
    json.dump(W, open(DATA / "weights.json", "w"), indent=1)
    T = pd.DataFrame({k: metrics(P[k], y, mu) for k in ["prior", "mkt", "ratings", "logit", "gbm", "dc", "logit+mkt", "gbm+mkt", "ens_nomkt", "ens_mkt"]}).T.round(4)
    ll = lambda k: -np.log(np.clip(P[k][np.arange(len(y)), y], 1e-9, 1))
    d = ll("ens_mkt") - ll("mkt"); d2 = ll("ens_nomkt") - ll("ratings")
    txt = [f"Walk-forward backtest, seasons {W['seasons']} ({len(y)} matches; last season partial). Lower logloss/brier = better.", T.to_string(),
           f"\nens_mkt - mkt logloss: {d.mean():+.4f} ± {d.std() / np.sqrt(len(d)):.4f} (negative = ensemble beats bookmakers)",
           f"ens_nomkt - ratings logloss: {d2.mean():+.4f} ± {d2.std() / np.sqrt(len(d2)):.4f}",
           "\nLearned ensemble weights (fit on all backtest seasons):", json.dumps({k: v for k, v in W.items() if k != "seasons"}, indent=1)]
    bins = pd.cut(P["ens_mkt"][:, 0], [0, .2, .35, .5, .65, .8, 1]); cal = pd.DataFrame({"pred": P["ens_mkt"][:, 0], "actual": (y == 0)}).groupby(bins).agg(n=("pred", "size"), pred=("pred", "mean"), actual=("actual", "mean"))
    txt += ["\nCalibration of ensemble home-win prob:", cal.round(3).to_string()]
    f = fund_cols(df); tr = played[played.Season < seasons[-2]]; te = played[played.Season >= seasons[-2]]
    m = GB().fit(tr[f], tr.y.astype(int))
    imp = permutation_importance(m, te[f], te.y.astype(int), scoring="neg_log_loss", n_repeats=3, random_state=0, n_jobs=-1)
    I = pd.Series(imp.importances_mean, index=f).sort_values(ascending=False)
    txt += [f"\nPermutation importance (logloss increase when shuffled; holdout {seasons[-2]}-{seasons[-1]}): top 25 of {len(I)}, "
            f"{int((I <= 0).sum())} features are noise (<=0)", (I.head(25) * 1000).round(2).to_string() + "   (x1e-3)"]
    (REPORTS / "backtest.txt").write_text("\n".join(txt))
    json.dump(dict(n=int(len(y)), seasons=W["seasons"], table=T.to_dict("index"), weights={k: v for k, v in W.items() if k != "seasons"},
                   delta_mkt=[float(d.mean()), float(d.std() / np.sqrt(len(d)))], delta_ratings=[float(d2.mean()), float(d2.std() / np.sqrt(len(d2)))],
                   calibration=cal.reset_index(drop=True).to_dict("list"), importance=I.head(25).to_dict(), n_noise=int((I <= 0).sum()), n_features=int(len(I))),
              open(REPORTS / "backtest.json", "w"), indent=1)
    return "\n".join(txt)

def safe_name(s): return re.sub(r"[^\w.-]+", "_", s)   # team names come from remote feeds: never let them shape a path

def pick_fixture(df, home, away, date):
    """The one unplayed row for exactly this fixture. (Taking the last unplayed row was wrong once other upcoming fixtures were in the table.)"""
    up = df[(~df.played) & (df.HomeTeam == home) & (df.AwayTeam == away) & (df.Date == pd.Timestamp(date))]
    if len(up) != 1: raise SystemExit(f"expected one upcoming row for {home} v {away} on {date}, found {len(up)}")
    return up

def fmt(p): return f"H {p[0]:.1%}  D {p[1]:.1%}  A {p[2]:.1%}"

def team_card(df, team, before):
    last = df[(df.played) & (df.Date < before) & ((df.HomeTeam == team) | (df.AwayTeam == team))].tail(10)
    out, st = [], {k: [] for k in ("shots", "sot", "shots_against", "corners", "fouls", "yellows")}
    for r in last.itertuples():
        h = r.HomeTeam == team; gf, ga = (r.FTHG, r.FTAG) if h else (r.FTAG, r.FTHG)
        out.append(f"{'W' if gf > ga else 'D' if gf == ga else 'L'} {int(gf)}-{int(ga)} {'v' if h else '@'} {r.AwayTeam if h else r.HomeTeam}")
        for k, (a, b) in dict(shots=("HS", "AS"), sot=("HST", "AST"), shots_against=("AS", "HS"), corners=("HC", "AC"), fouls=("HF", "AF"), yellows=("HY", "AY")).items():
            st[k].append(getattr(r, a if h else b))
    return out, {k: np.nanmean(v) for k, v in st.items()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--opp"); ap.add_argument("--venue", choices=["home", "away"])   # opponent of the focus team, or...
    ap.add_argument("--home"); ap.add_argument("--away")                              # ...any fixture in the league
    ap.add_argument("--team", default=TEAM, help="focus team for the headline probability (default: Man United)")
    ap.add_argument("--date", required=True); ap.add_argument("--odds", nargs=3, type=float, help="bookmaker H D A decimal odds (home/draw/away)")
    ap.add_argument("--kickoff", default="15:00"); ap.add_argument("--ref")
    ap.add_argument("--skip-backtest", action="store_true", help="use cached ensemble weights"); ap.add_argument("--backtest", action="store_true")
    a = ap.parse_args(); dt.date.fromisoformat(a.date)   # reject anything that is not YYYY-MM-DD
    if a.home and a.away: h, aw = a.home, a.away
    elif a.opp and a.venue: h, aw = (a.team, a.opp) if a.venue == "home" else (a.opp, a.team)
    else: raise SystemExit("give --opp and --venue (for --team), or --home and --away")
    focus = a.team if a.team in (h, aw) else h
    row = dict(Date=a.date, Time=a.kickoff, HomeTeam=h, AwayTeam=aw, Referee=a.ref)
    if a.odds: row.update(dict(zip(["B365H", "B365D", "B365A"], a.odds)))
    pd.DataFrame([row]).to_csv(DATA / "upcoming.csv", index=False)
    try:
        df = features.build()
        up = pick_fixture(df, h, aw, a.date); date = up.Date.iloc[0]
        for t in (h, aw):
            if t not in set(df.HomeTeam): raise SystemExit(f"unknown team {t!r}; names: {sorted(set(df.HomeTeam))}")
        out = [f"# {h} v {aw}  ({a.date}, {a.kickoff})\n"]
        if a.backtest or not (DATA / "weights.json").exists(): out += [backtest(df), ""]
        W = json.load(open(DATA / "weights.json"))
        played = df[df.played & df.p_h.notna()]; has_mkt = up[MARKET].notna().all(axis=None)
        base = {}
        for name, (mk, c) in specs(df).items():
            if "mkt" in name and not has_mkt: continue
            base[name] = mk().fit(played[c], played.y.astype(int)).predict_proba(up[c])[0]
        if has_mkt: base["mkt"] = up[MARKET].values[0]
        m = dc.fit(df, date); dp, lh, la = dc.probs(m, up.HomeTeam.values, up.AwayTeam.values); base["dc"] = dp[0]; lh, la = lh[0], la[0]
        w = W["mkt" if has_mkt else "nomkt"]
        final = sum(w[k] * base[k] for k in w)
        out.append(f"## Ensemble ({'with' if has_mkt else 'NO'} market odds){'' if has_mkt else ' — weaker: supply --odds when available'}")
        for k in w: out.append(f"{k:>10} (w={w[k]:.2f}): {fmt(base[k])}")
        out.append(f"{'ENSEMBLE':>10}        : {fmt(final)}")
        mi = 0 if focus == h else 2
        lg = np.log(final[mi] / (1 - final[mi])) + (GTA6_PRIOR_LOGIT * up.game_w.iloc[0] if focus == TEAM else 0)
        out.append(f"\n{focus} win prob (final): {1 / (1 + np.exp(-lg)):.1%}" + ("  [includes manual game-distraction prior]" if GTA6_PRIOR_LOGIT and focus == TEAM else ""))
        G = dc.grid(lh, la, m["rho"]); i, j = np.unravel_index(G.argmax(), G.shape); tot = np.add.outer(range(dc.MAXG), range(dc.MAXG))
        out.append(f"Expected goals (Dixon-Coles): {h} {lh:.2f} - {la:.2f} {aw} | likeliest {i}-{j} ({G[i, j]:.1%}) | O2.5 {G[tot > 2].sum():.1%}"
                   + (f" (market {up.p_over25.iloc[0]:.1%})" if pd.notna(up.p_over25.iloc[0]) else "") + f" | BTTS {G[1:, 1:].sum():.1%} | {h} clean sheet {G[:, 0].sum():.1%}")
        r = up.iloc[0]
        out += ["\n## Context",
                f"Elo: {h} {r.h_elo:.0f}, {aw} {r.a_elo:.0f} (home +65) | pi-rating home/away-specific: {r.h_pi:+.2f} v {r.a_pi:+.2f} | travel {r.travel_km:.0f} km{' | DERBY' if r.derby else ''}",
                f"Rest days: {h} {r.h_rest:.0f}, {aw} {r.a_rest:.0f} | league games last 14d: {r.h_games_14d:.0f} v {r.a_games_14d:.0f} (league only; see all-competition line in run.py)",
                *([f"MU manager: {r.mu_mgr}, day {r.mu_mgr_days:.0f}{' (interim)' if r.mu_interim else ''}"] if TEAM in (h, aw) else []),
                f"Game-launch distraction weight: {r.game_w:.2f} (GTA VI {[d for d, n, _ in GAME_RELEASES if n == 'GTA VI'][0]}, window {GAME_WINDOW_DAYS}d) — no statistically supported effect in history (analysis.py)",
                f"Referee: {a.ref or 'unknown'}" + (f" (hist home-win {r.ref_homewin:.0%}, cards/game {r.ref_cards:.1f})" if pd.notna(r.ref_homewin) else "")]
        for t in (h, aw):
            form, st = team_card(df, t, date)
            out += [f"\n### {t} — last 10 league (oldest→latest): " + ", ".join(form), "  per-game avg: " + ", ".join(f"{k} {v:.1f}" for k, v in st.items())]
        h2h = df[df.played & (((df.HomeTeam == h) & (df.AwayTeam == aw)) | ((df.HomeTeam == aw) & (df.AwayTeam == h)))].tail(8)
        out.append(f"\n### Head-to-head (last {len(h2h)}): " + ", ".join(f"{x.Date:%b%y} {x.HomeTeam} {int(x.FTHG)}-{int(x.FTAG)} {x.AwayTeam}" for x in h2h.itertuples()))
        text = "\n".join(out); print(text)
        (REPORTS / safe_name(f"{a.date}_{h}_v_{aw}.md")).write_text(text)
    finally:
        (DATA / "upcoming.csv").unlink(missing_ok=True)   # one-shot input

if __name__ == "__main__":
    main()
