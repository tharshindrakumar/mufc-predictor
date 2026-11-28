"""Build docs/index.html: a self-contained dashboard (no JS libs, no network) from the repo's own result files.
Run `python dashboard.py` after run.py; publish docs/ with GitHub Pages or any static host."""
import datetime as dt, html, json, re
import numpy as np, pandas as pd
import track
from config import *

OUT = ROOT / "docs" / "dashboard.html"
TARGET = 60   # settled forward-test matches needed before the comparison means anything
e = html.escape
STAT = dict(elo="Elo rating", pi="Pi-rating", sot="Shots on target", sota="Shots on target conceded", conv="Goal conversion", acc="Shot accuracy",
            fin="Finishing luck", dfn="Defensive luck", xg="Expected goals", xga="Expected goals against", dom="Shot dominance", cs="Clean sheets",
            fh_gf="First-half goals", fh_ga="First-half goals conceded", sh_gf="Second-half goals", sh_ga="Second-half goals conceded",
            pts="Points", gf="Goals scored", ga="Goals conceded", perf="Result vs Elo expectation", ppg_season="Season points per game",
            v_pts="Venue form (points)", v_ga="Venue goals conceded", v_gf="Venue goals scored", sh="Shots", sha="Shots conceded", corn="Corners",
            foul="Fouls", rest="Rest days", h2h_pts="Head-to-head points", h2h_gd="Head-to-head goal diff")
NAMES = dict(travel_km="Travel distance", wind="Wind speed", temp="Temperature", rain="Rainfall", ref_cards="Referee card rate", ref_fouls="Referee foul rate",
             ref_homewin="Referee home-win rate", h_elo="Home Elo", a_elo="Away Elo", a_pi="Away pi-rating", h_pi="Home pi-rating", hour="Kickoff hour",
             dow="Day of week", month="Month", game_w="Game-release window", game_window="Game-release window", evening_ko="Evening kickoff",
             home_short_rest="Home side short rest", away_short_rest="Away side short rest", rainy="Rainy day", windy="Windy day", cold="Cold day",
             xmas="Christmas period", derby="Local derby", d_rest="Rest-day gap", d_games_14d="Fixture-load gap", d_elo="Elo gap",
             home_new_mgr="Home side: new manager (45 days)", away_new_mgr="Away side: new manager (45 days)", home_long_mgr="Home manager 4+ years in post", away_long_mgr="Away manager 4+ years in post",
             home_euro_soon="Home side has Europe within 4 days", away_euro_soon="Away side has Europe within 4 days", home_euro_trip="Home side just back from a European away trip",
             away_euro_trip="Away side just back from a European away trip", home_post_break="Home side back from an international break", away_post_break="Away side back from an international break",
             home_vs_lowblock="Home side faces a low block", home_lowblock_struggler="Home side vs low block, usually struggles", home_revenge="Home side revenge game", away_revenge="Away side revenge game",
             fullmoon="Full moon", fri13="Friday the 13th", clock_change="Clock-change weekend", h_bogey="Home side's bogey-team record", h_unbeaten="Home side unbeaten run", a_unbeaten="Away side unbeaten run",
             h_winless="Home side winless run", a_winless="Away side winless run", d_games_7d_all="Games in 7 days gap (incl. Europe)")
MODELS = dict(prior="Always guess the average", mkt="Bookmaker odds", ratings="Elo + pi-ratings", logit="Logistic regression", gbm="Gradient boosting",
              dc="Dixon-Coles", **{"logit+mkt": "Logit + odds", "gbm+mkt": "Boosting + odds"}, ens_nomkt="Our ensemble (no odds)", ens_mkt="Ensemble + odds")

def pretty(c):
    if c in NAMES: return NAMES[c]
    m = re.match(r"d_(.+?)_(\d+|ewm)$", c)
    if m and m[1] in STAT: return f"{STAT[m[1]]} gap, " + ("recency-weighted" if m[2] == "ewm" else f"last {m[2]}")
    m = re.match(r"d_(.+)$", c)
    return (f"{STAT[m[1]]} gap" if m and m[1] in STAT else c.replace("_", " "))

def load():
    j = json.load(open(REPORTS / "backtest.json")); niche = json.load(open(REPORTS / "niche.json"))
    log = track.read_log(); matches = pd.read_csv(DATA / "matches.csv", parse_dates=["Date"])
    S = track.settle(log, matches)
    elo = pd.read_csv(DATA / "elo_now.csv", index_col=0).elo
    current = set(matches[matches.Date >= matches.Date.max() - pd.Timedelta(days=200)].HomeTeam)
    return j, niche, log, S, elo[elo.index.isin(current)].sort_values(ascending=False), matches

def prob_bar(p, big=False):
    segs = "".join(f'<span class="seg {k}" style="flex:{max(v, .004):.4f}" data-tip="{n}: {v:.1%}">{f"{v:.0%}" if v >= (.1 if big else .16) else ""}</span>'
                   for k, n, v in zip("hda", ("Home win", "Draw", "Away win"), p))
    return f'<div class="pbar{" big" if big else ""}" role="img" aria-label="Home {p[0]:.0%}, draw {p[1]:.0%}, away {p[2]:.0%}">{segs}</div>'

def chips(team, matches, n=10):
    m = matches[(matches.HomeTeam == team) | (matches.AwayTeam == team)].sort_values("Date").tail(n)
    out = []
    for r in m.itertuples():
        h = r.HomeTeam == team; gf, ga = (r.FTHG, r.FTAG) if h else (r.FTAG, r.FTHG)
        k = "W" if gf > ga else "D" if gf == ga else "L"
        out.append(f'<span class="chip {k}" data-tip="{e(r.HomeTeam)} {int(r.FTHG)}-{int(r.FTAG)} {e(r.AwayTeam)}">{k}</span>')
    return "".join(out)

def table(headers, rows):
    th = "".join(f"<th>{e(h)}</th>" for h in headers)
    tr = "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f'<details class="tv"><summary>Table view</summary><div class="tscroll"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div></details>'

def hero(j):
    t = j["table"]; m, o, p = t["mkt"]["logloss"], t["ens_nomkt"]["logloss"], t["prior"]["logloss"]
    gap = round(o, 3) - round(m, 3)
    verdict = (f"Bookmakers still lead by {gap:.3f} log loss. The model gets {(p - o) / (p - m):.0%} of the way from a coin-flip baseline to the market, using no odds at all."
               if gap > 0 else f"The model beats the bookmaker line by {-gap:.3f} log loss in this test.")
    cell = lambda lab, v, cls: f'<div class="sb {cls}"><div class="sbn">{v:.3f}</div><div class="sbl">{lab}</div></div>'
    return (f'<section class="hero"><h1>Can a model beat the bookmakers?</h1>'
            f'<p class="lede">A forecaster for every Premier League match, built to be tested honestly: a {j["n"]:,}-match backtest, and a live record where every prediction is saved before kickoff.</p>'
            f'<div class="board" aria-label="Scoreboard of log loss">{cell("Our model, no odds", o, "ours")}<div class="vs">v</div>{cell("Bookmakers", m, "mkt")}'
            f'<div class="vs">v</div>{cell("Always guess the average", p, "naive")}</div>'
            f'<p class="verdict">{verdict} <span class="muted">Log loss, lower is better. Walk-forward test, seasons {j["seasons"][0]} to {j["seasons"][-1]}.</span></p></section>')

def fixtures(log, matches, elo):
    today = pd.Timestamp(dt.date.today()); up = log[log.match_date >= today].sort_values("match_date")
    if up.empty: return '<section><h2>Next fixtures</h2><p class="muted">Predictions for the next 7 days appear after the next daily run.</p></section>'
    mu = up[(up.home == TEAM) | (up.away == TEAM)].head(1); feat = ""
    if len(mu):
        r = mu.iloc[0]; p = [r.p_h, r.p_d, r.p_a]; mine = r.p_h if r.home == TEAM else r.p_a
        feat = (f'<div class="feature"><div class="ftag">Flagship fixture</div><h3>{e(r.home)} v {e(r.away)}</h3>'
                f'<div class="fdate">{r.match_date:%A %d %B}. Locked in {pd.Timestamp(r.logged_at):%d %b}, before kickoff.</div>{prob_bar(p, True)}'
                f'<div class="legend"><span><i class="k h"></i>Home win</span><span><i class="k d"></i>Draw</span><span><i class="k a"></i>Away win</span></div>'
                f'<p class="fread">Man United win probability <b>{mine:.0%}</b>. Elo {elo.get(r.home, 0):.0f} v {elo.get(r.away, 0):.0f} (home side gets +65).</p>'
                f'<div class="forms"><div><span class="fn">{e(r.home)}</span>{chips(r.home, matches)}</div><div><span class="fn">{e(r.away)}</span>{chips(r.away, matches)}</div></div></div>')
    def row(r): return (f'<div class="fx{" focus" if TEAM in (r.home, r.away) else ""}"><span class="fh">{e(r.home)}</span>{prob_bar([r.p_h, r.p_d, r.p_a])}'
                        f'<span class="fa">{e(r.away)}</span><span class="fd">{r.match_date:%a %d %b}</span></div>')
    groups = [] 
    for g, x in up.groupby(up.gw.fillna(0)):
        head = f'<h3 class="gwh">Gameweek {int(g)}<span>{x.match_date.min():%d %b} to {x.match_date.max():%d %b}</span></h3>' if g else ""
        groups.append(head + '<div class="fxs">' + "".join(row(r) for r in x.itertuples()) + "</div>")
    return (f'<section><h2>Next gameweek</h2><p class="sub">Model probabilities, no bookmaker odds used. Every row was saved before kickoff.</p>{feat}{"".join(groups)}</section>')

def dotplot(j):
    t = j["table"]; rows = sorted(t.items(), key=lambda kv: kv[1]["logloss"]); lo, hi = 0.95, 1.09
    out = []
    for k, v in rows:
        x = (v["logloss"] - lo) / (hi - lo) * 100; kind = "mkt" if k == "mkt" else "naive" if k == "prior" else "ours"
        out.append(f'<div class="dr {kind}{" star" if k == "ens_nomkt" else ""}" data-tip="{MODELS[k]}: log loss {v["logloss"]:.4f}, accuracy {v["acc"]:.1%}">'
                   f'<span class="dl">{MODELS[k]}</span><span class="dt"><i style="left:{x:.1f}%"></i><b style="left:{x:.1f}%">{v["logloss"]:.3f}</b></span></div>')
    ticks = "".join(f'<span style="left:{(x - lo) / (hi - lo) * 100:.1f}%">{x:.2f}</span>' for x in (0.96, 1.00, 1.04, 1.08))
    leg = '<div class="legend"><span><i class="k ours"></i>Our models</span><span><i class="k a"></i>Bookmakers</span><span><i class="k d"></i>Baseline</span></div>'
    tv = table(["Model", "Log loss", "Accuracy"], [(MODELS[k], f"{v['logloss']:.4f}", f"{v['acc']:.1%}") for k, v in rows])
    return f'<div class="card"><h3>Prediction error by model</h3><p class="sub">Log loss: lower is better. Axis starts at 0.95, not zero.</p>{leg}<div class="dots">{"".join(out)}<div class="dax"><span class="dl"></span><span class="dt">{ticks}</span></div></div>{tv}</div>'

def calib(j):
    c = j["calibration"]; n = len(c["pred"]); W = 360; pad = 54; s = W - pad - 26
    X = lambda v: pad + v * s; Y = lambda v: 10 + (1 - v) * s
    grid = "".join(f'<line class="gl" x1="{X(v)}" y1="{Y(0)}" x2="{X(v)}" y2="{Y(1)}"/><line class="gl" x1="{X(0)}" y1="{Y(v)}" x2="{X(1)}" y2="{Y(v)}"/>'
                   f'<text class="ax" x="{X(v)}" y="{Y(0) + 16}" text-anchor="middle">{v:.0%}</text><text class="ax" x="{X(0) - 6}" y="{Y(v) + 4}" text-anchor="end">{v:.0%}</text>' for v in (0, .25, .5, .75, 1))
    dots = "".join(f'<circle class="cd" cx="{X(p):.1f}" cy="{Y(a):.1f}" r="{5 + 7 * np.sqrt(nn / max(c["n"]))/1:.1f}" data-tip="Predicted {p:.0%}, actual {a:.0%} ({nn} matches)"/>'
                    for p, a, nn in zip(c["pred"], c["actual"], c["n"]))
    svg = (f'<svg viewBox="0 0 {W} {W}" role="img" aria-label="Calibration: predicted home-win probability against actual frequency">{grid}'
           f'<line class="diag" x1="{X(0)}" y1="{Y(0)}" x2="{X(1)}" y2="{Y(1)}"/>{dots}'
           f'<text class="ax" x="{X(.5)}" y="{W - 2}" text-anchor="middle">Predicted home-win probability</text>'
           f'<text class="ax" transform="translate(10 {Y(.5)}) rotate(-90)" text-anchor="middle">Actual</text></svg>')
    tv = table(["Predicted", "Actual", "Matches"], [(f"{p:.1%}", f"{a:.1%}", nn) for p, a, nn in zip(c["pred"], c["actual"], c["n"])])
    return f'<div class="card"><h3>Are the probabilities honest?</h3><p class="sub">Matches the model called 57% home wins should be won about 57% of the time. Dots on the line mean it is.</p>{svg}{tv}</div>'

def importance(j):
    imp = j["importance"]; top = list(imp.items())[:12]; mx = max(v for _, v in top)
    rows = "".join(f'<div class="br{" star" if i == 0 else ""}" data-tip="{e(pretty(k))}: log loss rises {v * 1000:.1f} thousandths when shuffled"><span class="bl">{e(pretty(k))}</span>'
                   f'<span class="bt"><i style="width:{max(v, 0) / mx * 100:.1f}%"></i></span></div>' for i, (k, v) in enumerate(top))
    tv = table(["Feature", "Importance (x1000)"], [(pretty(k), f"{v * 1000:.2f}") for k, v in imp.items()])
    return (f'<div class="card"><h3>What the model actually uses</h3><p class="sub">Increase in error when each input is shuffled, held-out seasons. Elo rating gap dominates; '
            f'<b>{j["n_noise"]} of {j["n_features"]}</b> inputs add nothing.</p><div class="bars">{rows}</div>{tv}</div>')

def forward(S, log):
    cur = track.season_of(pd.Timestamp.now()); S = S[S.season == cur] if "season" in S else S
    n, pend = len(S), len(log) - len(S); pct = min(n / TARGET, 1) * 100
    prog = (f'<div class="prog" role="progressbar" aria-valuenow="{n}" aria-valuemin="0" aria-valuemax="{TARGET}"><i style="width:{pct:.1f}%"></i></div>'
            f'<p class="sub"><b>{n}</b> of {TARGET} matches scored. <b>{pend}</b> locked in and waiting for full time.</p>')
    if n == 0:
        body = ('<p class="empty">No results yet. Predictions are saved to a public log before kickoff, then scored against the bookmakers\' closing odds. '
                'The first scores appear after this weekend\'s games.</p>')
    else:
        S = S.sort_values("match_date").reset_index(drop=True); d = (S.ll_model - S.ll_mkt).expanding().mean()
        wk = S.assign(week=S.gw.map(lambda g: f"GW {int(g):02d}") if S.gw.notna().all() else S.match_date.dt.to_period("W-SUN").astype(str)).groupby("week").agg(n=("y", "size"), model=("ll_model", "mean"), market=("ll_mkt", "mean"))
        rows = [(w, int(r.n), f"{r.model:.3f}", f"{r.market:.3f}", "Model" if r.model < r.market else "Bookmakers") for w, r in wk.iterrows()]
        body = (f'<p class="verdict">So far: model {S.ll_model.mean():.3f}, bookmakers {S.ll_mkt.mean():.3f}. Average gap per match {d.iloc[-1]:+.3f} (negative favours the model).'
                f' <span class="muted">Treat it as noise until about {TARGET} matches.</span></p>' + table(["Gameweek", "Matches", "Model", "Bookmakers", "Closer"], rows))
    return f'<section><h2>Live record, {cur}/{str(cur + 1)[2:]}</h2><p class="sub">The test that cannot be tuned after the fact. Finished seasons are kept as history in tracking/summary.md.</p><div class="card">{prog}{body}</div></section>'

def niche(nj):
    R = pd.DataFrame(nj["league"]).sort_values("p"); k = len(R); thr = 0.05 / k; mx = max(-np.log10(R.p.min()), -np.log10(thr)) * 1.1
    X = lambda p: min(-np.log10(max(p, 1e-12)) / mx * 100, 100)
    rows = "".join(f'<div class="nr{" star" if v == "game_window" else ""}" data-tip="{e(pretty(v))}: effect {eff:+.3f}, p = {p:.3f}, corrected p = {pb:.2f}">'
                   f'<span class="bl">{e(pretty(v))}</span><span class="bt"><i style="width:{X(p):.1f}%"></i><u style="left:{X(0.05):.1f}%"></u><s style="left:{X(thr):.1f}%"></s></span></div>'
                   for v, eff, p, pb in zip(R.variable, R["effect(pts or rho)"], R.p, R.p_bonferroni))
    tv = table(["Variable", "Effect", "p", "Corrected p"], [(pretty(a), f"{b:+.3f}", f"{c:.3f}", f"{d:.2f}") for a, b, c, d in zip(R.variable, R["effect(pts or rho)"], R.p, R.p_bonferroni)])
    ok = int((R.p_bonferroni < .05).sum()); g = R[R.variable == "game_window"]
    gta = f" The game-release window (GTA V, RDR2, EA FC and GTA VI launch periods) shows {g['effect(pts or rho)'].iloc[0]:+.2f} points per match, p = {g.p.iloc[0]:.2f}." if len(g) else ""
    return (f'<div class="card"><h3>Do odd factors beat the odds?</h3><p class="sub">{k} ideas tested on {nj["n_league"]:,} league matches against what bookmakers already expected: weather, rest, kickoff time, referee, derbies, Christmas, game launches.'
            f' <b>{ok} survive</b> the multiple-testing correction.{gta}</p>'
            f'<div class="legend"><span><i class="ln u"></i>Raw p = 0.05</span><span><i class="ln s"></i>Corrected threshold</span></div><div class="bars nb">{rows}</div>{tv}</div>')

def power(elo):
    top = elo.head(20); lo, hi = top.min() - 40, top.max()
    rows = "".join(f'<div class="br{" focus" if t == TEAM else ""}" data-tip="{e(t)}: Elo {v:.0f}"><span class="bl">{e(t)}</span><span class="bt"><i style="width:{(v - lo) / (hi - lo) * 100:.1f}%"></i><b>{v:.0f}</b></span></div>' for t, v in top.items())
    tv = table(["Team", "Elo"], [(t, f"{v:.0f}") for t, v in elo.items()])
    return f'<div class="card"><h3>League power ratings</h3><p class="sub">Elo after every result since 2010. Bars start at {lo:.0f}, not zero.</p><div class="bars">{rows}</div>{tv}</div>'

CSS = """
:root{--bg:#f2f4f7;--surface:#fff;--ink:#12161d;--ink2:#4a5260;--muted:#59616f;--rule:#dde1e8;--h:#2a78d6;--a:#eb6834;--d:#9a9a94;--slab:#12161d;--slabink:#f4f6f9;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#0c0f14;--surface:#151a22;--ink:#f0f2f5;--ink2:#b7bfcb;--muted:#8a93a1;--rule:#262d38;--h:#3987e5;--a:#d95926;--d:#8a8a84;--slab:#1d2430;--slabink:#f4f6f9;color-scheme:dark}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
.skip{position:absolute;left:-999px;top:8px}.skip:focus{left:8px;background:var(--surface);color:var(--ink);padding:8px 12px;z-index:9;outline:3px solid var(--ink)}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Schibsted Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px 64px}
header.top{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:20px 0;font-size:14px;color:var(--ink2);flex-wrap:wrap}
header.top b{color:var(--ink);font-weight:700}.pill{border:1px solid var(--rule);background:var(--surface);border-radius:99px;padding:4px 12px}
h1{font-size:clamp(30px,5.5vw,52px);line-height:1.05;letter-spacing:-.02em;margin:8px 0 12px;font-weight:800;max-width:15ch}
h2{font-size:22px;margin:48px 0 4px;letter-spacing:-.01em}h3{font-size:17px;margin:0 0 4px}
.lede{font-size:18px;color:var(--ink2);max-width:60ch;margin:0 0 24px}.sub{color:var(--ink2);font-size:14px;margin:0 0 16px;max-width:72ch}.muted{color:var(--muted)}
.board{display:grid;grid-template-columns:1fr auto 1fr auto 1fr;align-items:center;background:var(--slab);color:var(--slabink);border-radius:16px;padding:24px 20px}
.sb{text-align:center}.sbn{font-size:clamp(34px,7vw,64px);font-weight:800;line-height:1;letter-spacing:-.02em}.sbl{font-size:13px;opacity:.75;margin-top:8px}
.sb.ours .sbn{box-shadow:inset 0 -6px 0 var(--h);display:inline-block;padding-bottom:4px}.sb.mkt .sbn{box-shadow:inset 0 -6px 0 var(--a);display:inline-block;padding-bottom:4px}.sb.naive .sbn{opacity:.55}
.vs{opacity:.4;font-size:14px;padding:0 4px}
.verdict{margin:16px 0 0;max-width:70ch;color:var(--ink)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}.grid2>.card{margin:0}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:14px;padding:20px;margin-top:16px}
.pbar{display:flex;gap:2px;height:28px;border-radius:6px;overflow:hidden;min-width:0}.pbar.big{height:44px;border-radius:8px;font-size:16px}
.seg{display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700;font-size:12px;min-width:2px}.seg.h{background:var(--h)}.seg.d{background:var(--d);color:#fff}.seg.a{background:var(--a)}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--ink2);margin:8px 0}.legend i.k{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.k.h,.k.ours{background:var(--h)}.k.a{background:var(--a)}.k.d{background:var(--d)}
.feature{background:var(--surface);border:1px solid var(--rule);border-left:4px solid var(--ink);border-radius:14px;padding:20px;margin-bottom:16px}
.ftag{font-size:13px;color:var(--ink2);font-weight:600}.feature h3{font-size:24px;margin:4px 0}.fdate{color:var(--ink2);font-size:14px;margin-bottom:12px}.fread{margin:8px 0 12px}
.forms{display:grid;grid-template-columns:1fr 1fr;gap:12px}.fn{display:block;font-size:13px;color:var(--ink2);margin-bottom:4px}
.chip{display:inline-flex;width:24px;height:24px;margin:0 3px 3px 0;border-radius:6px;align-items:center;justify-content:center;font-size:12px;font-weight:700}
.chip.W{background:var(--ink);color:var(--surface)}.chip.D{background:var(--rule);color:var(--ink)}.chip.L{border:1.5px solid var(--ink2);color:var(--ink2)}
.fxs{display:grid;gap:6px}.gwh{margin:22px 0 10px;font-size:18px}.gwh span{margin-left:10px;color:var(--muted);font-weight:400;font-size:14px}.fx{display:grid;grid-template-columns:minmax(80px,1fr) minmax(140px,2fr) minmax(80px,1fr) 84px;gap:12px;align-items:center;padding:8px 12px;background:var(--surface);border:1px solid var(--rule);border-radius:10px;font-size:14px}
.fx.focus{border-color:var(--ink)}.fh{text-align:right;font-weight:600}.fa{font-weight:600}.fd{color:var(--muted);font-size:12px;text-align:right;white-space:nowrap}.fx .pbar{height:22px}
.dots{display:grid;gap:2px}.dr{display:grid;grid-template-columns:minmax(120px,170px) 1fr;gap:12px;align-items:center;min-height:32px;font-size:14px}.dr.star .dl{font-weight:700}
.dl{color:var(--ink2)}.dt{position:relative;height:30px;border-bottom:1px solid var(--rule)}.dt i{position:absolute;top:50%;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;background:var(--h);box-shadow:0 0 0 2px var(--surface)}
.dr.star .dt i{width:16px;height:16px;margin:-8px 0 0 -8px}.dr.mkt .dt i{background:var(--a)}.dr.naive .dt i{background:var(--d)}.dt b{position:absolute;top:50%;transform:translate(14px,-50%);font-weight:600;font-size:13px}
.dax .dt{height:20px;border:0;font-size:12px;color:var(--muted)}.dax .dt span{position:absolute;transform:translateX(-50%)}
.bars{display:grid;gap:6px}.br,.nr{display:grid;grid-template-columns:minmax(120px,210px) 1fr;gap:12px;align-items:center;font-size:14px}.bl{color:var(--ink2)}
.bt{position:relative;height:14px;display:flex;align-items:center}.bt i{display:block;height:100%;background:var(--h);border-radius:0 4px 4px 0}.br.star .bt i,.nr.star .bt i{background:var(--ink)}.br.focus .bt i{background:var(--a)}
.bt b{margin-left:8px;font-size:12px;color:var(--ink2);font-weight:600}.nb .bt i{opacity:.85}
.bt u,.bt s{position:absolute;top:-4px;bottom:-4px;width:0;border-left:1.5px solid var(--muted)}.bt s{border-left:2px solid var(--ink)}
.legend .ln{display:inline-block;width:14px;border-top:1.5px solid var(--muted);margin-right:6px;vertical-align:4px}.legend .ln.s{border-top:2px solid var(--ink)}
svg{width:100%;height:auto;max-width:420px;display:block;margin:0 auto}.gl{stroke:var(--rule);stroke-width:1}.diag{stroke:var(--muted);stroke-width:1.5;stroke-dasharray:0}.ax{fill:var(--muted);font-size:11px}
.cd{fill:var(--h);stroke:var(--surface);stroke-width:2}
.prog{height:10px;background:var(--rule);border-radius:99px;overflow:hidden;margin-bottom:8px}.prog i{display:block;height:100%;background:var(--h)}.empty{margin:8px 0 0;color:var(--ink2)}
details.tv{margin-top:14px;font-size:13px}details.tv summary{cursor:pointer;color:var(--ink2);width:max-content}.tscroll{overflow-x:auto;margin-top:8px}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--rule);white-space:nowrap}th{color:var(--ink2);font-weight:600}
.how{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:16px}.how div{background:var(--surface);border:1px solid var(--rule);border-radius:12px;padding:14px;font-size:14px;color:var(--ink2)}.how b{display:block;color:var(--ink);margin-bottom:4px}
ul.lim{color:var(--ink2);padding-left:20px;max-width:75ch}footer{margin-top:48px;color:var(--muted);font-size:13px}footer a{color:var(--ink)}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--surface);padding:6px 10px;border-radius:8px;font-size:12px;max-width:260px;z-index:9;opacity:0;transition:opacity .08s}
:focus-visible{outline:3px solid var(--h);outline-offset:2px}
@media(max-width:760px){.grid2,.forms,.how{grid-template-columns:1fr}.board{grid-template-columns:1fr 1fr 1fr;padding:18px 8px}.board .vs{display:none}.sbn{font-size:30px}.sbl{font-size:11px}
.fx{grid-template-columns:1fr 1fr;row-gap:6px}.fx .pbar{grid-column:1/-1;order:3}.fh{text-align:left}.fa{text-align:right}.fd{grid-column:1/-1;order:4;text-align:left}
.dr{grid-template-columns:112px 1fr;gap:8px;font-size:13px;min-height:30px}.br,.nr{grid-template-columns:1fr;gap:2px;font-size:13px;margin-bottom:4px}}
@media(prefers-reduced-motion:reduce){#tip{transition:none}}
"""
JS = """const t=document.getElementById('tip');document.addEventListener('pointermove',ev=>{const el=ev.target.closest('[data-tip]');if(!el){t.style.opacity=0;return}
t.textContent=el.dataset.tip;t.style.opacity=1;const w=t.offsetWidth;t.style.left=Math.min(ev.clientX+14,innerWidth-w-8)+'px';t.style.top=(ev.clientY+16)+'px'});
document.addEventListener('pointerleave',()=>t.style.opacity=0)"""

def main():
    j, nj, log, S, elo, matches = load()
    n_pred = len(log)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Premier League Forecaster</title><meta name="description" content="Premier League match forecasts tested against the bookmakers: backtest plus a live, pre-kickoff record.">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><a class="skip" href="#main">Skip to content</a><div class="wrap">
<header class="top"><b><a href="quant/" style="color:inherit;text-decoration:none">Premier League Forecaster</a></b><span class="pill">{n_pred} predictions logged. Updated {dt.datetime.now():%d %b %Y}</span></header>
<main id="main">
{hero(j)}
{fixtures(log, matches, elo)}
<section><h2>How good is it?</h2><p class="sub">Every model is trained only on matches before the season it predicts.</p><div class="grid2">{dotplot(j)}{calib(j)}</div></section>
<section><h2>What is going on inside</h2><div class="grid2">{importance(j)}{power(elo)}</div></section>
{forward(S, log)}
<section><h2>Odd factors</h2><p class="sub">Do weather, rest or a blockbuster game launch change results? Tested against what the bookmakers already knew.</p>{niche(nj)}</section>
<section><h2>How it works</h2><div class="how"><div><b>1. Collect</b>16 seasons of results and odds, plus weather, referees and news</div><div><b>2. Rate</b>Elo, pi-ratings and a Dixon-Coles goals model</div>
<div><b>3. Blend</b>Weights learned from out-of-sample error, not chosen by hand</div><div><b>4. Test</b>Walk-forward backtest, then a live log scored every week</div></div>
<h3 style="margin-top:24px">Limits</h3><ul class="lim"><li>No lineups, injuries or per-match xG in the free data, so expected goals are shot-based estimates.</li>
<li>Only Premier League sides are rated; European games are not predicted.</li><li>Without bookmaker odds the model is weaker than the market, and the tests above show it.</li></ul></section>
</main>
<footer>Unofficial fan project. Not betting advice.{f' <a href="{e(REPO_URL)}">Source code</a>' if REPO_URL else ""}</footer></div><div id="tip" role="tooltip"></div><script>{JS}</script></body></html>"""
    OUT.parent.mkdir(exist_ok=True); OUT.write_text(page); print("wrote", OUT, f"{len(page) / 1024:.0f} KB")
    import landing; landing.main()

if __name__ == "__main__":
    main()
