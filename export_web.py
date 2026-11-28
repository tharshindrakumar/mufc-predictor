"""Write the real model numbers the React app shows to web/public/data.json (and docs/quant/data.json if built). Run by run.py daily.
Contains every upcoming logged fixture with its Dixon-Coles scoring rates, per-club extras, the backtest and the season records."""
import datetime as dt, json
import pandas as pd
import dc, features, track
from config import *

def main():
    df = features.load(); log = track.read_log(); today = pd.Timestamp(dt.date.today())
    matches = pd.read_csv(DATA / "matches.csv", parse_dates=["Date"]); S = track.settle(log, matches)
    done = {(x.home, x.away, x.match_date): x for x in S.itertuples()}
    oddsf = DATA / "odds_upcoming.csv"; odds = {}
    if oddsf.exists():
        for q in pd.read_csv(oddsf, parse_dates=["Date"]).itertuples(): odds[(q.HomeTeam, q.AwayTeam, q.Date)] = [float(x) for x in features.shin([q.PSH, q.PSD, q.PSA])]
    gws = []
    for g, x in log.groupby("gw"):
        rows = []
        for q in x.sort_values("match_date").itertuples():
            d = done.get((q.home, q.away, q.match_date))
            rows.append(dict(home=q.home, away=q.away, date=f"{q.match_date:%Y-%m-%d}", p=[float(q.p_h), float(q.p_d), float(q.p_a)],
                             score=None if d is None else [int(d.FTHG), int(d.FTAG)], market=odds.get((q.home, q.away, q.match_date)) if d is None else [float(d.m_h), float(d.m_d), float(d.m_a)]))
        gws.append(dict(gw=int(g), matches=rows))
    cur = track.season_of(pd.Timestamp.now()); seasons = []
    for s in sorted(set(log.match_date.map(track.season_of)) | set(S.season), reverse=True):
        g, lg = S[S.season == s], log[log.match_date.map(track.season_of) == s]
        oh = lambda d: pd.get_dummies(d.y).reindex(columns=[0, 1, 2], fill_value=0).values.astype(float)
        rec = dict(label=f"{s}/{str(s + 1)[2:]}", current=bool(s == cur), logged=int(len(lg)), settled=int(len(g)), weeks=[])
        if len(g):
            p, q = g[["p_h", "p_d", "p_a"]].values, g[["m_h", "m_d", "m_a"]].values
            rec.update(model=dict(ll=float(g.ll_model.mean()), brier=float(((p - oh(g)) ** 2).sum(1).mean()), acc=float(g.acc_model.mean())),
                       market=dict(ll=float(g.ll_mkt.mean()), brier=float(((q - oh(g)) ** 2).sum(1).mean()), acc=float(g.acc_mkt.mean())), closer=int((g.ll_model < g.ll_mkt).sum()))
            rec["weeks"] = [dict(gw=int(k), n=int(len(x)), model=float(x.ll_model.mean()), market=float(x.ll_mkt.mean())) for k, x in g.groupby("gw")]
        seasons.append(rec)

    up = log[log.match_date >= today].sort_values(["match_date", "home"])
    up = up if len(up) else log.sort_values("match_date").tail(10)
    m = dc.fit(df, max(up.match_date.min(), today)); lh, la = dc.lambdas(m, up.home.values, up.away.values)
    elo = pd.read_csv(DATA / "elo_now.csv", index_col=0).elo
    fixtures = [dict(home=r.home, away=r.away, date=f"{r.match_date:%Y-%m-%d}", gw=None if pd.isna(r.gw) else int(r.gw), p=[float(r.p_h), float(r.p_d), float(r.p_a)],
                     lambdaHome=float(lh[i]), lambdaAway=float(la[i]), elo=[float(elo.get(r.home, 0)), float(elo.get(r.away, 0))]) for i, r in enumerate(up.itertuples())]

    fxx = ROOT / "tracking/fpl_xg.csv"; z = pd.read_csv(fxx) if fxx.exists() else pd.DataFrame()
    teams = sorted(set(log.home) | set(log.away) | (set(z.home) | set(z.away) if len(z) else set()))
    snaps = sorted((ROOT / "tracking/injuries").glob("*.json")); inj = json.loads(snaps[-1].read_text()) if snaps else []
    fj = json.loads((ROOT / "tracking/formations.json").read_text()) if (ROOT / "tracking/formations.json").exists() else {}
    def avail(t):
        r = sorted([x for x in inj if x["team"] == t], key=lambda x: -x["minutes"])[:8]
        return [dict(player=x["player"], status=x["status"], chance=x["chance"], news=x["news"]) for x in r]
    def last(t):
        if not len(z): return None
        q = z[(z.home == t) | (z.away == t)].sort_values("kickoff")
        if not len(q): return None
        q = q.iloc[-1]; mine = q.home == t
        return dict(gw=int(q.gw), home=q.home, away=q.away, score=[int(q.home_goals), int(q.away_goals)], xg=[None if pd.isna(q.home_xg) else float(q.home_xg), None if pd.isna(q.away_xg) else float(q.away_xg)],
                    xi=[s.split(":")[0] for s in str(q.home_xi if mine else q.away_xi).split(";") if s])
    clubs = {t: dict(colors=CLUB_COLORS.get(t, LEAGUE_COLORS), elo=float(elo.get(t, 0)), availability=avail(t), lastMatch=last(t)) for t in teams}
    formations = {t: {"shape": DEFAULT_FORMATION, "source": "assumed", "note": "default shape, not a prediction", **fj.get(t, {})} for t in teams}
    nj = json.load(open(REPORTS / "niche.json")) if (REPORTS / "niche.json").exists() else None
    bt = json.load(open(REPORTS / "backtest.json")); keep = ["prior", "mkt", "ratings", "logit", "gbm", "dc", "ens_nomkt"]
    out = dict(generated=dt.datetime.now().isoformat(timespec="minutes"), favourite=FAVOURITE, leagueColors=LEAGUE_COLORS, assumedColours=sorted(t for t, c in CLUB_COLORS.items() if c.get("src") != "wikipedia"), snapshotDate=snaps[-1].stem if snaps else None,
               fixtures=fixtures, dc=dict(rho=float(m["rho"]), homeAdv=float(m["home"]), xi=dc.XI, years=dc.YEARS), clubs=clubs, formations=formations,
               backtest=dict(n=bt["n"], seasons=bt["seasons"], models={k: bt["table"][k] for k in keep}, calibration=bt["calibration"], weights=bt["weights"]["nomkt"]),
               gameweeks=gws, seasons=seasons, odd=None if nj is None else dict(n=nj["n_league"], tests=nj["league"]))
    for p in (ROOT / "web/public/data.json", ROOT / "docs/quant/data.json"):
        if p.parent.exists(): p.write_text(json.dumps(out, indent=1))
    return out

if __name__ == "__main__":
    o = main(); print(len(o["fixtures"]), "fixtures,", len(o["clubs"]), "clubs;", o["clubs"]["Man United"]["lastMatch"]["score"] if o["clubs"].get("Man United") else "")
