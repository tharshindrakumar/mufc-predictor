"""Forward test. Each run: (1) freeze predictions for every Premier League game in the next 7 days (append-only, never edited),
(2) settle finished games, (3) score model vs bookmaker (Shin de-vigged Pinnacle/Bet365 from the results file) -> tracking/summary.md.
The model logged here is the NO-ODDS ensemble, so the comparison is 'our fundamentals vs the market'."""
import json
import numpy as np, pandas as pd, requests
import features
from config import *
from nextgame import RENAME, HEADERS

LOG, SUMMARY = ROOT / "tracking" / "predictions.csv", ROOT / "tracking" / "summary.md"
KEY = ["match_date", "home", "away"]

def season_of(ts):
    """Season start year: 2026 means 2026/27 (seasons roll over on 1 July)."""
    ts = pd.Timestamp(ts); return ts.year if ts.month >= 7 else ts.year - 1

def read_log():
    return pd.read_csv(LOG, parse_dates=["match_date"]).reindex(columns=["logged_at", *KEY, "p_h", "p_d", "p_a", "gw"]) if LOG.exists() else pd.DataFrame(columns=["logged_at", *KEY, "p_h", "p_d", "p_a", "gw"])

def feed():
    """Whole-season fixture list with gameweek numbers."""
    r = requests.get(f"https://fixturedownload.com/feed/json/epl-{season_of(pd.Timestamp.now())}", timeout=30, headers=HEADERS); r.raise_for_status()
    d = pd.DataFrame(r.json()); d["when"] = pd.to_datetime(d.DateUtc.str.replace("Z", ""))
    d["home"], d["away"] = d.HomeTeam.replace(RENAME), d.AwayTeam.replace(RENAME); d["gw"] = d.RoundNumber.astype(int)
    return d[["when", "home", "away", "gw"]].assign(match_date=lambda x: x.when.dt.normalize())

def upcoming(d, days=7):
    """Every unplayed fixture of each gameweek that starts within `days`: gameweeks are logged whole."""
    now = pd.Timestamp.utcnow().tz_localize(None)
    return d[d.gw.isin(set(d[(d.when > now) & (d.when <= now + pd.Timedelta(days=days))].gw)) & (d.when > now)]

def log_new(days=7):
    from predict import specs
    import dc
    allfx = feed(); fx = upcoming(allfx, days); old = read_log()
    if old.gw.isna().any():   # rows logged before gameweeks existed: add the number only, predictions untouched
        old = old.drop(columns="gw").merge(allfx[[*KEY, "gw"]], on=KEY, how="left")
    fx = fx[~fx.set_index(KEY).index.isin(old.set_index(KEY).index)]
    if fx.empty:
        LOG.parent.mkdir(exist_ok=True); old.to_csv(LOG, index=False); return 0
    pd.DataFrame(dict(Date=fx.match_date, Time=fx.when.dt.strftime("%H:%M"), HomeTeam=fx.home, AwayTeam=fx.away)).to_csv(DATA / "upcoming.csv", index=False)
    try: import fetch; fetch.forecast(fx.home)   # weather forecast for the coming grounds; failure just leaves the weather inputs blank
    except Exception as ex: print("forecast skipped:", ex)
    try: df = features.build()
    finally: (DATA / "upcoming.csv").unlink(missing_ok=True)
    known = set(df[df.played].HomeTeam)
    bad = fx[~(fx.home.isin(known) & fx.away.isin(known))]
    if len(bad): print("skipping unknown team names:", sorted((set(bad.home) | set(bad.away)) - known))
    fx = fx.drop(bad.index)
    up = df[~df.played].merge(fx, left_on=["Date", "HomeTeam", "AwayTeam"], right_on=KEY)
    W = json.load(open(DATA / "weights.json"))["nomkt"]            # run `predict.py --backtest` once to create it
    played, P = df[df.played & df.p_h.notna()], {}
    for name, (mk, c) in specs(df).items():
        if "mkt" not in name: P[name] = mk().fit(played[c], played.y.astype(int)).predict_proba(up[c])
    m = dc.fit(df, up.Date.min()); P["dc"] = dc.probs(m, up.HomeTeam.values, up.AwayTeam.values)[0]
    p = sum(W[k] * P[k] for k in W)
    new = pd.DataFrame(dict(logged_at=pd.Timestamp.utcnow().isoformat(timespec="seconds"), match_date=up.Date.values, home=up.HomeTeam.values,
                            away=up.AwayTeam.values, p_h=p[:, 0].round(4), p_d=p[:, 1].round(4), p_a=p[:, 2].round(4), gw=up.gw.values))
    LOG.parent.mkdir(exist_ok=True); pd.concat([old, new]).to_csv(LOG, index=False)
    return len(new)

def settle(log, matches):
    """Join frozen predictions to results; market = Shin de-vigged Pinnacle else Bet365 odds from the results file."""
    m = matches.copy(); m["res_date"] = m.Date
    s = log.merge(m, left_on=["home", "away"], right_on=["HomeTeam", "AwayTeam"])
    s = s[((s.res_date - s.match_date).abs() <= pd.Timedelta(days=1)) & s.FTHG.notna()]
    odds = np.where(s[["PSH", "PSD", "PSA"]].isna().any(axis=1).values[:, None], s[["B365H", "B365D", "B365A"]].values, s[["PSH", "PSD", "PSA"]].values)
    mk = np.array([features.shin(o) if not np.isnan(o).any() else [np.nan] * 3 for o in odds.astype(float)]).reshape(-1, 3)
    s = s.assign(y=np.select([s.FTHG > s.FTAG, s.FTHG == s.FTAG], [0, 1], 2), m_h=mk[:, 0], m_d=mk[:, 1], m_a=mk[:, 2])
    p, q, y = s[["p_h", "p_d", "p_a"]].values, s[["m_h", "m_d", "m_a"]].values, s.y.values
    i = np.arange(len(s))
    s["ll_model"], s["ll_mkt"] = -np.log(np.clip(p[i, y], 1e-9, 1)), -np.log(np.clip(q[i, y], 1e-9, 1))
    s["acc_model"], s["acc_mkt"] = p.argmax(1) == y, q.argmax(1) == y
    s["season"] = s.match_date.map(season_of)
    return s.dropna(subset=["ll_mkt"])

def _block(S):
    S = S.assign(week=S.gw.map(lambda g: f"GW {int(g):02d}") if "gw" in S and S.gw.notna().all() else S.match_date.dt.to_period("W-SUN").astype(str))
    agg = lambda g: pd.Series(dict(n=len(g), model_ll=g.ll_model.mean(), mkt_ll=g.ll_mkt.mean(), model_acc=g.acc_model.mean(), mkt_acc=g.acc_mkt.mean(), model_closer=(g.ll_model < g.ll_mkt).sum()))
    wk = S.groupby("week").apply(agg, include_groups=False); wk["winner"] = np.where(wk.model_ll < wk.mkt_ll, "model", "market")
    d = S.ll_model - S.ll_mkt; mu = S[(S.home == TEAM) | (S.away == TEAM)]; t = agg(S)
    return [f"Log loss (lower = better): model {t.model_ll:.3f} vs bookmakers {t.mkt_ll:.3f}; accuracy {t.model_acc:.1%} vs {t.mkt_acc:.1%}; model closer on {int(t.model_closer)}/{len(S)} matches.",
            f"Paired difference (model - bookmakers): {d.mean():+.3f} +/- {d.std() / np.sqrt(len(d)):.3f} (negative = model better; ignore until n > ~100).",
            f"Man United only: {len(mu)} matches, model {mu.ll_model.mean():.3f} vs bookmakers {mu.ll_mkt.mean():.3f}" if len(mu) else "Man United only: none settled yet.",
            "By gameweek:", wk.round(3).to_string()]

def summarise(S, pending=0):
    """One block per season, newest first: the current season is live, earlier ones are kept as history (model v bookmaker)."""
    if S.empty: return f"No settled predictions yet ({pending} pending). Predictions are frozen before kickoff and scored after full time."
    cur, out = season_of(pd.Timestamp.now()), []
    for s, g in sorted(S.groupby("season"), key=lambda kv: -kv[0]):
        out += [f"# {s}/{str(s + 1)[2:]} ({'current season, live' if s == cur else 'historical'}): {len(g)} settled" + (f", {pending} pending" if s == cur else ""), *_block(g), ""]
    return "\n".join(out)

def main():
    try: n = log_new()
    except Exception as ex: n = f"0 (logging failed: {ex})"   # still settle and report on what is already logged
    log = read_log(); matches = pd.read_csv(DATA / "matches.csv", parse_dates=["Date"])
    S = settle(log, matches); text = summarise(S, pending=len(log) - len(S))
    SUMMARY.write_text(text); return f"[tracker] logged {n} new predictions\n{text}"

if __name__ == "__main__":
    print(main())
