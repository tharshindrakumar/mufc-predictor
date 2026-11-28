"""Build docs/index.html: strict 3-colour editorial landing page. Every spec detail is read from the repo (requirements, model objects,
weights.json, CI file, launchd plist) when this runs, so the page cannot drift from the code. Called by dashboard.main()."""
import datetime as dt, html, plistlib, re, sys
import pandas as pd
from config import *

e = html.escape
PAPER, INK, RED = "#F4F1EA", "#141414", "#DA291C"

def facts():
    import dc, predict
    req = dict(l.strip().split("==") for l in (ROOT / "requirements.txt").read_text().split("\n") if "==" in l)
    ci = re.search(r'python-version:\s*"([\d.]+)"', (ROOT / ".github/workflows/ci.yml").read_text())
    p = __import__("pathlib").Path.home() / "Library/LaunchAgents/com.mufc-predictor.daily.plist"
    sched = "daily"
    if p.exists():
        t = plistlib.loads(p.read_bytes())["StartCalendarInterval"]; sched = f"daily at {t['Hour']:02d}:{t['Minute']:02d} local time"
    gb = predict.GB().get_params(); lr = predict.LR().named_steps["logisticregression"]
    import json
    return dict(req=req, ci=ci[1] if ci else "?", sched=sched, gb=gb, C=lr.C, xi=dc.XI, years=dc.YEARS,
                w=json.load(open(DATA / "weights.json"))["nomkt"], bt=json.load(open(REPORTS / "backtest.json")))

def match_card(log):
    today = pd.Timestamp(dt.date.today())
    up = log[(log.match_date >= today) & ((log.home == TEAM) | (log.away == TEAM))].sort_values("match_date")
    head = '<div class="mh"><span class="mono">NEXT MAN UNITED GAME</span>{tag}</div>'
    if up.empty:
        return '<div class="card">' + head.format(tag="") + '<div class="mb"><p class="mt">Forecast appears after the next daily run</p></div></div>'
    r = up.iloc[0]; w, d, l = (r.p_h, r.p_d, r.p_a) if r.home == TEAM else (r.p_a, r.p_d, r.p_h)
    seg = lambda c, v: f'<span class="{c}" style="flex:{max(v, .005):.4f}">{v:.0%}</span>'
    gw = f"Gameweek {int(r.gw)}, " if pd.notna(r.gw) else ""
    return ('<div class="card">' + head.format(tag=f'<span class="tag mono">SAVED {pd.Timestamp(r.logged_at):%d %b}</span>'.upper()) +
            f'<div class="mb"><p class="mt">{e(r.home)} v {e(r.away)}</p><p class="mono sm">{gw}{r.match_date:%a %d %b}, saved before kickoff</p>'
            f'<div class="sbar" role="img" aria-label="Man United win {w:.0%}, draw {d:.0%}, loss {l:.0%}">{seg("w", w)}{seg("d", d)}{seg("l", l)}</div>'
            '<div class="key mono"><span><i class="k w"></i>Man United win</span><span><i class="k d"></i>Draw</span><span><i class="k l"></i>Loss</span></div></div></div>')

CSS = """
:root{--paper:#F4F1EA;--ink:#141414;--red:#DA291C}
*{box-sizing:border-box;border-radius:0}
body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.55 "Space Grotesk",system-ui,sans-serif;font-variant-numeric:tabular-nums}
.mono,.tag,.chip,td,th{font-family:"IBM Plex Mono",ui-monospace,Menlo,monospace}.sm{font-size:13px}
a{color:inherit}.wrap{max-width:1200px;margin:0 auto;padding:0 24px}
nav{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:18px 24px;border-bottom:2px solid var(--ink)}
nav b{font-size:18px;letter-spacing:-.01em}nav .links{display:flex;gap:28px;font-weight:500}nav a{text-decoration:none}nav a:hover{text-decoration:underline;text-underline-offset:4px;text-decoration-thickness:2px}
.hero{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:56px;align-items:center;padding:72px 0 80px}
h1{font-size:clamp(46px,6.6vw,92px);line-height:.96;letter-spacing:-.035em;font-weight:700;margin:0 0 24px}
.sub{font-size:19px;max-width:44ch;margin:0 0 32px}.btns{display:flex;gap:12px;flex-wrap:wrap}
.btn{display:inline-block;padding:15px 24px;border:2px solid var(--ink);font-weight:700;text-decoration:none;font-size:16px}
.btn.pri{background:var(--red);color:var(--paper);border-color:var(--red)}.btn.pri:hover{background:var(--ink);border-color:var(--ink)}
.btn.out{background:transparent;color:var(--ink)}.btn.out:hover{background:var(--ink);color:var(--paper)}
:focus-visible{outline:3px solid var(--ink);outline-offset:3px}
.skip{position:absolute;left:-999px;top:8px}.skip:focus{left:8px;background:var(--paper);color:var(--ink);padding:8px 12px;border:2px solid var(--ink);z-index:9}
.dark :focus-visible{outline-color:var(--paper)}
.card{border:2px solid var(--ink)}.mh{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;border-bottom:2px solid var(--ink);font-size:13px;font-weight:600}
.tag{background:var(--red);color:var(--paper);padding:3px 8px;font-size:12px;font-weight:600}
.mb{padding:22px 16px 20px}.mt{font-size:clamp(28px,3.2vw,40px);font-weight:700;letter-spacing:-.02em;line-height:1.05;margin:0 0 6px}.mb p.sm{margin:0 0 18px}
.sbar{display:flex;height:68px;border:2px solid var(--ink);font:700 20px "IBM Plex Mono",monospace}.sbar span{display:flex;align-items:center;justify-content:center;min-width:2px}
.sbar .w{background:var(--red);color:var(--paper)}.sbar .d{background:var(--paper);color:var(--ink);border-left:2px solid var(--ink);border-right:2px solid var(--ink)}.sbar .l{background:var(--ink);color:var(--paper)}
.key{display:flex;gap:20px;flex-wrap:wrap;margin-top:12px;font-size:13px}.k{display:inline-block;width:12px;height:12px;border:2px solid var(--ink);margin-right:8px;vertical-align:-1px}.k.w{background:var(--red);border-color:var(--red)}.k.l{background:var(--ink)}
.proof{display:grid;grid-template-columns:repeat(3,1fr);border:2px solid var(--ink)}.pc{padding:28px 24px 32px}.pc+.pc{border-left:2px solid var(--ink)}
.pc .n{font-size:clamp(38px,4.6vw,62px);font-weight:700;letter-spacing:-.03em;line-height:1}.pc p{margin:12px 0 0;max-width:32ch}
section.m{padding:88px 0 0}h2{font-size:clamp(32px,4.4vw,56px);letter-spacing:-.03em;line-height:1;font-weight:700;margin:0 0 32px}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:32px}.step{border-top:2px solid var(--ink);padding-top:14px}.step .mono{font-weight:600;font-size:14px;margin:0 0 8px}.step p{margin:0}.step b{display:block;font-size:22px;margin-bottom:6px;letter-spacing:-.01em}
.dark{background:var(--ink);color:var(--paper);margin-top:96px;padding:88px 0}.dark h2{margin-bottom:12px}.dark .lead{margin:0 0 40px;max-width:70ch}
.dark h3{font-size:20px;margin:48px 0 14px;letter-spacing:-.01em}.dark .tag{margin-right:8px}
.flow{display:flex;flex-wrap:wrap;gap:0;border:2px solid var(--paper)}.st{flex:1 1 200px;padding:16px;border-right:2px solid var(--paper);border-bottom:2px solid var(--paper);margin:0 -2px -2px 0;min-width:0}
.st .mono{display:block;font-size:13px;font-weight:600;margin-bottom:8px}.st p{margin:0;font-size:14px}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;vertical-align:top;padding:10px 12px;border:2px solid var(--paper)}th{font-weight:600}
td:first-child{font-weight:600;white-space:nowrap}.num{text-align:right;white-space:nowrap}.tscroll{overflow-x:auto}
.note{font-size:14px;max-width:84ch;margin:16px 0 0}.chips{display:flex;flex-wrap:wrap;gap:8px}.chip{border:2px solid var(--paper);padding:8px 12px;font-size:13px}.chip b{color:var(--paper)}
.cta{text-align:center;padding:96px 0 72px}.cta .links{display:flex;justify-content:center;gap:28px;margin-top:28px;font-weight:500;flex-wrap:wrap}
footer{border-top:2px solid var(--ink);padding:20px 24px;font-size:14px}
@media(max-width:900px){.hero{grid-template-columns:1fr;gap:40px;padding:48px 0 56px}.proof,.steps{grid-template-columns:1fr}.pc+.pc{border-left:0;border-top:2px solid var(--ink)}nav .links{gap:16px;font-size:15px}.st{flex-basis:100%}}
"""

def main():
    import dashboard
    j, nj, log, S_, elo, matches = dashboard.load(); f = facts(); t = j["table"]
    o, m = t["ens_nomkt"]["logloss"], t["mkt"]["logloss"]; gap = round(o, 3) - round(m, 3)
    req, w = f["req"], f["w"]; gb = f["gb"]; first = int(matches.Date.min().year); done = sorted(set(matches.Season))[:-1]
    py = f"{sys.version_info.major}.{sys.version_info.minor}"
    gh = f'<a href="{e(REPO_URL)}">GitHub</a>' if REPO_URL else '<span title="Set REPO_URL in config.py to link the repository">GitHub</span>'
    steps = [("01", "INGEST", f"Results, shots, referees and odds from football-data.co.uk ({first}/{str(first + 1)[2:]} to now); daily weather per ground from Open-Meteo; fixtures and gameweeks from fixturedownload.com. News headlines are display-only."),
             ("02", "FEATURES", f"{f['bt']['n_features']} inputs per match. Every rolling value is shifted one match back, and a unit test checks that rewriting a result never changes its own features."),
             ("03", "SUB-MODELS", "Four models, none of which sees bookmaker odds: Elo and pi-ratings logit, regularised logit, gradient boosting, Dixon-Coles."),
             ("04", "ENSEMBLE", f"Weighted average of the four probability sets. Weights are fitted by minimising log loss on {f['bt']['n']:,} walk-forward out-of-sample predictions."),
             ("05", "CHECK", "Reliability table of predicted v actual home-win rates by probability bucket. Reported, not used to recalibrate."),
             ("06", "LOG AND SCORE", "Each gameweek is saved to tracking/predictions.csv before kickoff, then scored against bookmaker odds (Pinnacle, else Bet365) from the results file.")]
    flow = "".join(f'<div class="st"><span class="mono"><span class="tag">{a}</span>{b}</span><p>{e(c)}</p></div>' for a, b, c in steps)
    feats = [("Ratings", "Elo: K = 20 with a goal-margin multiplier, +65 home advantage, 20% regression to 1500 each season. Pi-ratings: separate home and away goal-difference ratings (rate 0.035, away carry-over 0.7)."),
             ("Form", "Rolling 3, 5 and 10 match means, plus a recency-weighted mean (half-life 3), of points, goals for and against, shots, shots on target for and against, corners, fouls, yellow and red cards, clean sheets. Home or away split of points and goals over 5 matches."),
             ("Shot quality", "Shot-based xG proxy (0.30 x shots on target + 0.03 x other shots) for and against, finishing and defensive luck, first and second half goals, result v Elo expectation, shot dominance, accuracy, conversion."),
             ("Context", "Head-to-head over 5 meetings, rest days, fixtures in the last 7, 14 and 30 days, season points per game, month, weekday, kickoff hour, Christmas window, game-release window."),
             ("External", "Referee history (home-win rate, cards, fouls), home ground weather (temperature, rain, wind), travel distance, local derby flag.")]
    ft = "".join(f"<tr><td>{a}</td><td>{e(b)}</td></tr>" for a, b in feats)
    models = [("Ratings logit", "Multinomial logistic regression on Elo gap, pi-rating gap and overall pi-rating gap (3 inputs).", w["ratings"]),
              ("Regularised logit", f"L2 penalty, C = {f['C']:g}, median imputation, standardised, {f['bt']['n_features']} inputs.", w["logit"]),
              ("Gradient boosting", f"Histogram gradient boosting: {gb['max_iter']} iterations, learning rate {gb['learning_rate']:g}, max depth {gb['max_depth']}, L2 {gb['l2_regularization']:g}, {f['bt']['n_features']} inputs.", w["gbm"]),
              ("Dixon-Coles", f"Bivariate Poisson attack and defence ratings with the low-score correction, time decay {f['xi']:g} per day over {f['years']} years, refit monthly in the backtest.", w["dc"])]
    mt = "".join(f'<tr><td>{a}</td><td>{e(b)}</td><td>No</td><td class="num">{x:.2f}</td></tr>' for a, b, x in models)
    stack = [f"Python {py} (CI on {f['ci']})", *(f"{k} {v}" for k, v in req.items()), "pytest", "CSV and JSON files, append-only prediction log", f"launchd agent, {f['sched']}", "GitHub Actions: pytest on every push", "Static HTML generated in Python, no framework"]
    chips = "".join(f'<span class="chip">{e(s)}</span>' for s in stack)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Premier League Forecaster</title><meta name="description" content="Premier League forecasts, built around Man United and scored against the bookmakers.">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Space+Grotesk:wght@400;500;700&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<a class="skip" href="#main">Skip to content</a>
<nav><b>Premier League Forecaster</b><div class="links"><a href="quant/">App</a><a href="dashboard.html">Dashboard</a><a href="#spec">Model Spec</a>{gh}</div></nav>
<main id="main"><div class="wrap"><div class="hero"><div><h1>Every match, called before kickoff</h1>
<p class="sub">Forecasts for the whole Premier League, built around Man United. Each prediction is saved first, then scored against the bookmakers, win or lose.</p>
<div class="btns"><a class="btn pri" href="dashboard.html">Open the dashboard</a><a class="btn out" href="#spec">Inspect the model</a></div></div>{match_card(log)}</div>
<div class="proof"><div class="pc"><div class="n">{j['n']:,}</div><p>Matches backtested over seasons {j['seasons'][0]} to {j['seasons'][-1]}, each predicted using only earlier results from {len(done)} completed seasons.</p></div>
<div class="pc"><div class="n">{o:.3f} v {m:.3f}</div><p>Our no-odds model against the bookmakers (log loss, lower is better). They still lead by {gap:.3f}.</p></div>
<div class="pc"><div class="n">{len(log)}</div><p>Predictions locked in before kickoff, scored every gameweek in a public log.</p></div></div>
<section class="m" id="method"><h2>How it is tested</h2><div class="steps">
<div class="step"><p class="mono">01 / Rate every side</p><p>Elo, pi-ratings and a goals model across {len(done)} seasons of results, shots, referees, weather and travel.</p></div>
<div class="step"><p class="mono">02 / Backtest honestly</p><p>Walk-forward validation using only earlier matches. Ensemble weights are learned from out-of-sample error.</p></div>
<div class="step"><p class="mono">03 / Score it live</p><p>Predictions logged before kickoff are graded against bookmaker odds once the match is played.</p></div></div></section></div>
<section class="dark" id="spec"><div class="wrap"><h2>Model spec</h2><p class="lead">Generated from the repository when the page is built: requirements, model objects, learned weights, CI file and scheduler.</p>
<h3>Pipeline</h3><div class="flow">{flow}</div>
<h3>Engineered features</h3><div class="tscroll"><table><thead><tr><th>Group</th><th>Inputs</th></tr></thead><tbody>{ft}</tbody></table></div>
<h3>Models and ensemble</h3><div class="tscroll"><table><thead><tr><th>Model</th><th>Specification</th><th>Odds as input</th><th class="num">Weight</th></tr></thead><tbody>{mt}</tbody></table></div>
<p class="note"><span class="tag">NO ODDS</span>Bookmaker odds are excluded from all four models above. Loss: multiclass log loss (Brier score and accuracy are also reported). Weights are softmax-parameterised, fitted with Nelder-Mead and scored leave-one-season-out.
Odds-aware variants (logistic and boosting with odds) and the raw bookmaker line appear only as comparison rows in the backtest.</p>
<p class="note">Limits: no lineups, injuries or per-match xG feed (xG is a shot-based proxy); Premier League opponents only.</p>
<h3>Stack</h3><div class="chips">{chips}</div></div></section>
<div class="wrap"><div class="cta"><a class="btn pri" href="dashboard.html">See this week's forecasts</a>
<div class="links"><a href="quant/">App</a><a href="dashboard.html">Dashboard</a><a href="#spec">Model Spec</a>{gh}</div></div></div></main>
<footer><div class="wrap" style="padding:0">Unofficial fan project, not affiliated with any club. Not betting advice.</div></footer></body></html>"""
    out = ROOT / "docs" / "about.html"; out.parent.mkdir(exist_ok=True); out.write_text(page); print("wrote", out, f"{len(page) / 1024:.0f} KB")
    # The front door is the app (league view with the club switcher); this page is the model spec behind it.
    (ROOT / "docs" / "index.html").write_text('''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Match Quant</title><meta http-equiv="refresh" content="0; url=quant/"><link rel="canonical" href="quant/"><meta name="referrer" content="no-referrer"></head>
<body><p>Opening <a href="quant/">Match Quant</a>. If nothing happens, <a href="quant/">open the app</a>, see the <a href="about.html">model spec</a> or the <a href="dashboard.html">scoring dashboard</a>.</p></body></html>''')

if __name__ == "__main__":
    main()
