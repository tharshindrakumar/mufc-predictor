"""Write the real model numbers the React app shows to web/public/data.json (and docs/quant/data.json if built). Run by run.py daily.
Contains every upcoming logged fixture with its Dixon-Coles scoring rates, per-club extras, the backtest and the season records."""
import datetime as dt, json
import numpy as np, pandas as pd
import dc, features, track
from features import TAGS
from config import *

def travel(clubs, n=4):
    """Each club's next `n` away trips: straight-line, one-way miles from its own ground to the host's, from the whole-season fixture list. Not used by the forecast."""
    try: d = track.feed()
    except Exception: return {}, None   # no network: the app just hides the row
    d = d[d.when > pd.Timestamp.now("UTC").tz_localize(None)].sort_values("when")
    d = d.assign(mi=[features.haversine(STADIUMS[h], STADIUMS[a]) / 1.609344 if h in STADIUMS and a in STADIUMS else np.nan for h, a in zip(d.home, d.away)])
    out = {}
    for t in clubs:
        g = d[d.away == t].head(n); out[t] = dict(total=round(float(g.mi.sum())), trips=[dict(opp=r.home, date=f"{r.when:%Y-%m-%d}", mi=round(float(r.mi))) for r in g.itertuples()])
    full = [v["total"] for v in out.values() if len(v["trips"]) == n]
    return out, (round(float(np.mean(full))) if full else None)

def recent_results(n=20):
    """Finished matches (FPL provisional results, same day) next to our frozen forecast and the average game. Empty if the feed is unreachable."""
    try:
        import fpl_xg; from nextgame import RENAME
        b = fpl_xg.get("bootstrap-static/"); t = {x["id"]: RENAME.get(x["name"], x["name"]) for x in b["teams"]}; fxs = fpl_xg.get("fixtures/")
    except Exception: return []
    lg = track.read_log(); P = {(r.home, r.away): (r.p_h, r.p_d, r.p_a) for r in lg.itertuples()}
    sp = {}
    sf = ROOT / "tracking/sim_predictions.jsonl"
    if sf.exists():
        for line in sf.read_text().splitlines():
            if line.strip(): r = json.loads(line); sp[(r["home"], r["away"])] = r["goals"]
    out = []
    for f in sorted((f for f in fxs if (f.get("finished") or f.get("finished_provisional")) and f["team_h_score"] is not None), key=lambda f: f["kickoff_time"], reverse=True)[:n]:
        h, a = t[f["team_h"]], t[f["team_a"]]; hg, ag = f["team_h_score"], f["team_a_score"]; res = 0 if hg > ag else 1 if hg == ag else 2; p = P.get((h, a))
        out.append(dict(gw=f["event"], date=f["kickoff_time"][:10], home=h, away=a, score=[hg, ag], actual=res, p=[float(x) for x in p] if p else None,
                        pick=int(np.argmax(p)) if p else None, avg=sp.get((h, a))))
    return out

def main():
    df = features.load(); log = track.read_log(); today = utc_today()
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
    ft = pd.read_csv(DATA / "features.csv", parse_dates=["Date"], low_memory=False) if (DATA / "features.csv").exists() else pd.DataFrame()
    CTX = ["mgr_days", "mgr_n", "games_7d_all", "games_14d_all", "eu_next4", "eu_last3", "eu_away_last3", "rest_all", "post_break", "park_gap", "unbeaten", "winless", "h2h_last_gd", "bogey"]
    try: feed = track.feed()
    except Exception: feed = None   # no network: edges then rely on the (older) results file alone
    def sched(r):
        """Days since each side's previous league game and games in the last 14 days, from the whole-season fixture list (it does not lag behind results the way the results file does). League only: the app takes the stricter of this and the all-competition context."""
        if feed is None: return None
        k = feed[(feed.home == r.home) & (feed.away == r.away) & (feed.match_date == r.match_date)]
        if not len(k): return None
        ko = k.iloc[0].when
        def side(t):
            prev = feed[((feed.home == t) | (feed.away == t)) & (feed.when < ko)].when
            recent = feed[(feed.away == t) & (feed.when < ko) & (feed.when >= ko - pd.Timedelta(days=14))]   # away trips of the last 14 days, one-way straight-line miles
            mi = lambda h, a: features.haversine(STADIUMS[h], STADIUMS[a]) / 1.609344 if h in STADIUMS and a in STADIUMS else 0.0
            return dict(rest=float((ko - prev.max()).days) if len(prev) else None, load=int((prev >= ko - pd.Timedelta(days=14)).sum()),
                        miles14=round(sum(mi(h, a) for h, a in zip(recent.home, recent.away))), trip=round(mi(r.home, r.away)) if t == r.away else 0)
        return dict(home=side(r.home), away=side(r.away))
    def ctx(r):
        q = ft[(ft.Date == r.match_date) & (ft.HomeTeam == r.home) & (ft.AwayTeam == r.away)] if len(ft) else ft
        if not len(q): return None
        q = q.iloc[0]; g = lambda p: {c: (None if pd.isna(q[f"{p}_{c}"]) else round(float(q[f"{p}_{c}"]), 3)) for c in CTX if f"{p}_{c}" in q}
        tg = lambda p: [k for k in TAGS if f"{p}_tag_{k}" in q and q[f"{p}_tag_{k}"] == 1]
        return dict(home=g("h"), away=g("a"), tags=dict(home=tg("h"), away=tg("a")))
    fixtures = [dict(edge=sched(r), ctx=ctx(r), home=r.home, away=r.away, date=f"{r.match_date:%Y-%m-%d}", gw=None if pd.isna(r.gw) else int(r.gw), p=[float(r.p_h), float(r.p_d), float(r.p_a)],
                     lambdaHome=float(lh[i]), lambdaAway=float(la[i]), elo=[float(elo.get(r.home, 0)), float(elo.get(r.away, 0))]) for i, r in enumerate(up.itertuples())]

    fxx = ROOT / "tracking/fpl_xg.csv"; z = pd.read_csv(fxx) if fxx.exists() else pd.DataFrame()
    teams = sorted(set(log.home) | set(log.away) | (set(z.home) | set(z.away) if len(z) else set()))
    snaps = sorted((ROOT / "tracking/injuries").glob("*.json")); inj = json.loads(snaps[-1].read_text()) if snaps else []
    fj = json.loads((ROOT / "tracking/formations.json").read_text()) if (ROOT / "tracking/formations.json").exists() else {}
    def avail(t):
        r = sorted([x for x in inj if x["team"] == t and x["status"] in ("i", "d", "s")], key=lambda x: -x["minutes"])[:8]
        return [dict(player=x["player"], status=x["status"], chance=x["chance"], news=x["news"]) for x in r]
    def cards(t): return [dict(player=x["player"], yellows=x["yellows"], banAt=x["ban_at"]) for x in inj if x["team"] == t and x.get("risk")]
    def rotation(t):
        if not len(z): return None
        q = z[(z.home == t) | (z.away == t)].sort_values("kickoff").tail(2)
        if len(q) < 2: return None
        xi = [{s.split(":")[0] for s in str(r.home_xi if r.home == t else r.away_xi).split(";")} for r in q.itertuples()]
        return dict(changes=len(xi[1] - xi[0]), lastGw=int(q.iloc[-1].gw))
    def last(t):
        if not len(z): return None
        q = z[(z.home == t) | (z.away == t)].sort_values("kickoff")
        if not len(q): return None
        q = q.iloc[-1]; mine = q.home == t
        return dict(gw=int(q.gw), home=q.home, away=q.away, score=[int(q.home_goals), int(q.away_goals)], xg=[None if pd.isna(q.home_xg) else float(q.home_xg), None if pd.isna(q.away_xg) else float(q.away_xg)],
                    xi=[s.split(":")[0] for s in str(q.home_xi if mine else q.away_xi).split(";") if s])
    clubs = {t: dict(colors=CLUB_COLORS.get(t, LEAGUE_COLORS), elo=float(elo.get(t, 0)), availability=avail(t), cards=cards(t), rotation=rotation(t), lastMatch=last(t)) for t in teams}
    formations = {t: {"shape": DEFAULT_FORMATION, "source": "assumed", "note": "default shape, not a prediction", **fj.get(t, {})} for t in teams}
    nj = json.load(open(REPORTS / "niche.json")) if (REPORTS / "niche.json").exists() else None
    def lowblock(team):
        d = ft[ft.played & ((ft.HomeTeam == team) | (ft.AwayTeam == team))].copy() if len(ft) else ft
        if not len(d): return None
        home = d.HomeTeam == team; d["opp"] = np.where(home, d.a_park_10, d.h_park_10); pw = np.where(home, d.p_h, d.p_a); d["exp"] = 3 * pw + d.p_d
        d["pts"] = np.where(d.FTHG == d.FTAG, 1, np.where((d.FTHG > d.FTAG) == home, 3, 0)); d = d[d.opp.notna() & d.exp.notna()]
        rec = lambda m: (lambda x: dict(n=int(len(x)), w=float((x.pts == 3).mean()), d=float((x.pts == 1).mean()), l=float((x.pts == 0).mean()), pts=float(x.pts.mean()), exp=float(x.exp.mean())) if len(x) >= 8 else None)(d[m])
        return dict(team=team, allLow=rec(d.opp > 0.10), allOther=rec(d.opp <= 0.10), sinceLow=rec((d.opp > 0.10) & (d.Season >= 2022)), sinceOther=rec((d.opp <= 0.10) & (d.Season >= 2022)), extreme=rec(d.opp > 0.25))
    def matchups(team):
        d = ft[ft.played & ((ft.HomeTeam == team) | (ft.AwayTeam == team))].copy() if len(ft) else ft
        if not len(d): return None
        home = d.HomeTeam == team; pw = np.where(home, d.p_h, d.p_a); d["exp"] = 3 * pw + d.p_d
        d["pts"] = np.where(d.FTHG == d.FTAG, 1, np.where((d.FTHG > d.FTAG) == home, 3, 0)); out = []
        for k, (label, _) in TAGS.items():
            m = np.where(home, d[f"a_tag_{k}"], d[f"h_tag_{k}"]) == 1; x = d[m & d.exp.notna()]
            if len(x) >= 12: out.append(dict(tag=k, label=label, n=int(len(x)), w=float((x.pts == 3).mean()), d=float((x.pts == 1).mean()), l=float((x.pts == 0).mean()), pts=float(x.pts.mean()), exp=float(x.exp.mean())))
        return dict(team=team, rows=out)
    ab = json.load(open(REPORTS / "ablation.json")) if (REPORTS / "ablation.json").exists() else None
    # match simulator inputs: FPL season rates, assumed lineups (last XI minus injured/suspended), card means from the last 20 league matches
    import players
    boot = players.get("bootstrap-static/"); pm = players.meta(boot); players.refresh_live(boot)
    last_done = max((e["id"] for e in boot["events"] if e["finished"]), default=0); cum = players.cumulative(last_done); pri = players.priors(cum, pm)
    mm = pd.read_csv(DATA / "matches.csv", parse_dates=["Date"]).sort_values("Date")
    lg = mm.tail(380); lgy, lgr = float((lg.HY + lg.AY).mean() / 2), float((lg.HR + lg.AR).mean() / 2)   # league average cards per team per match
    def cardmeans(t):   # 20 matches is noisy: pull the team's own average 40% of the way to the league average
        x = mm[(mm.HomeTeam == t) | (mm.AwayTeam == t)].tail(20); hm = x.HomeTeam == t
        return dict(yellowsPerMatch=float(0.6 * np.where(hm, x.HY, x.AY).mean() + 0.4 * lgy), redsPerMatch=float(0.6 * np.where(hm, x.HR, x.AR).mean() + 0.4 * lgr))
    for t in clubs:
        lx = players.last_xi(ROOT / "tracking/fpl_xg.csv", t); clubs[t]["squad"] = players.squad(t, pm, cum, pri, lx); clubs[t].update(cardmeans(t))
        clubs[t]["missingStarters"] = sum(1 for a in clubs[t].get("availability", []) if a.get("chance") == 0 and a["player"] in lx)   # last-match XI players the feed rules out
    tr, tr_avg = travel(clubs)
    for t, v in tr.items(): clubs[t]["travel"] = v
    tg = sum(c["g"] for c in cum.values()); ta = sum(c["a"] for c in cum.values())
    pbf = REPORTS / "player_backtest.json"; pb = json.load(open(pbf)) if pbf.exists() else None
    bt = json.load(open(REPORTS / "backtest.json")); keep = ["prior", "mkt", "ratings", "logit", "gbm", "dc", "ens_nomkt"]
    stf = ROOT / "tracking/sim_track.json"
    out = dict(results=recent_results(), travelAvg=tr_avg, simTrack=(json.loads(stf.read_text()) if stf.exists() else None), generated=dt.datetime.now().isoformat(timespec="minutes"), favourite=FAVOURITE, leagueColors=LEAGUE_COLORS, assumedColours=sorted(t for t, c in CLUB_COLORS.items() if c.get("src") != "wikipedia"), snapshotDate=snaps[-1].stem if snaps else None,
               fixtures=fixtures, dc=dict(rho=float(m["rho"]), homeAdv=float(m["home"]), xi=dc.XI, years=dc.YEARS), clubs=clubs, formations=formations,
               backtest=dict(n=bt["n"], seasons=bt["seasons"], models={k: bt["table"][k] for k in keep}, calibration=bt["calibration"], weights=bt["weights"]["nomkt"]),
               gameweeks=gws, seasons=seasons, sim=dict(minutes=(json.loads((DATA / "minutes.json").read_text()) if (DATA / "minutes.json").exists() else None), cover=(pb or {}).get("lineup_goal_share", 0.75), assisted=min(float(ta / tg), 0.80) if tg else 0.75), playerBacktest=pb, favouriteLowBlock=lowblock(FAVOURITE), favouriteMatchups=matchups(FAVOURITE), tagLabels={k: v[0] for k, v in TAGS.items()}, ablation=ab, bansRule=dict(target=inj[0]["ban_at"] if inj else None, nextGw=inj[0]["next_gw"] if inj else None), odd=None if nj is None else dict(n=nj["n_league"], tests=nj["league"]))
    for p in (ROOT / "web/public/data.json", ROOT / "docs/quant/data.json"):
        if p.parent.exists(): p.write_text(json.dumps(out, indent=1))
    return out

if __name__ == "__main__":
    o = main(); print(len(o["fixtures"]), "fixtures,", len(o["clubs"]), "clubs;", o["clubs"]["Man United"]["lastMatch"]["score"] if o["clubs"].get("Man United") else "")
