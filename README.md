# Premier League Match Predictor (Man United focus)

[![tests](https://github.com/tharshindrakumar/mufc-predictor/actions/workflows/ci.yml/badge.svg)](https://github.com/tharshindrakumar/mufc-predictor/actions)

**Live:** [interactive app](https://tharshindrakumar.github.io/mufc-predictor/), [model spec](https://tharshindrakumar.github.io/mufc-predictor/about.html), [scoring dashboard](https://tharshindrakumar.github.io/mufc-predictor/dashboard.html). Pages rebuild from `docs/` each time the daily run pushes.

An end-to-end forecasting pipeline for every Premier League match, with Manchester United as the flagship case (daily briefing, manager-tenure features, club-specific tests): automated data ingestion, ~110 leakage-controlled
features, five model families, an ensemble whose weights are learned from walk-forward out-of-sample log loss, and a daily briefing that
detects the next fixture and attaches fresh news. Unofficial fan project, not betting advice.

## Results (walk-forward backtest, 1,630 matches, seasons 2022–2026)

Every model is trained only on matches before the season it predicts (Dixon-Coles refit monthly). Lower log loss is better.

| Model | Log loss | Accuracy |
|---|---|---|
| Class-frequency prior | 1.068 | 44.4% |
| Elo + pi-ratings (logit) | 0.988 | 52.8% |
| Dixon-Coles (time-decayed) | 0.994 | 52.5% |
| Regularised logit, ~100 features | 0.993 | 52.6% |
| Gradient boosting, ~100 features | 1.002 | 51.9% |
| **Ensemble, no odds (learned weights)** | **0.986** | 52.3% |
| Bookmaker odds (Shin de-vigged) | 0.970 | 54.1% |
| Ensemble + odds | 0.970 | 53.9% |

**Findings**
- Bookmaker odds are the strongest single predictor; stacking got a learned weight of 1.0 on them and added nothing. The ensemble without odds
  beats every single non-market model, but only slightly (0.986 vs 0.988 for ratings alone, within noise).
- Permutation importance on a held-out period: 56 of 108 features are noise. Elo difference alone carries ~20x the signal of the next feature.
- Predicted probabilities are well calibrated (e.g. matches predicted 57% home-win were won 58% of the time).
- Niche-variable tests (`analysis.py`): ~20 hypotheses tested on all 6,190 league matches and again on Man United alone, *relative to bookmaker
  expectation*: a "blockbuster game release distracts players" window (GTA V, RDR2, EA FC, GTA VI), weather, kickoff time, rest, travel, derbies,
  Christmas, referee, manager tenure. None survives Bonferroni correction (strongest: home teams underperform the market over Christmas, raw p=0.005,
  corrected p=0.10). The GTA VI effect itself is untestable (no post-release outcomes yet).

Full tables: [`reports/backtest.txt`](reports/backtest.txt), [`reports/niche_variable_tests.txt`](reports/niche_variable_tests.txt).

## Dashboard
`python dashboard.py` writes a self-contained `docs/index.html` (no JS libraries; light/dark; mobile-friendly; table view under every chart) from the repo's result files;
`run.py` refreshes it daily. Publish `docs/` with GitHub Pages and put the URL at the top of this README.

## Quant app (React + Tailwind)
`web/` is a Vite + React + Tailwind v4 single-page app. It opens on a league overview (club picker, every match by gameweek, season record, power ratings, a what-if sandbox for any fixture). Picking a club re-colours the page and points the sandbox at that club's next game; Man United, the favourite, also gets the full tactical board (click the pitch for top-down formations).
Club palettes come from each club's 2026/27 home kit (the hero is the shirt colour, the trim is the kit's secondary colour; `src` in `config.py` marks which clubs' colours are stated in kit coverage and which are assumed from traditional kits). Colours are nudged only as far as needed for readable text and tested for contrast. `cd web && npm install && npm run build` writes `docs/quant/`; `python export_web.py` (run daily by `run.py`) refreshes `docs/quant/data.json` without a rebuild. Share a club with `?club=Arsenal`.
Seasons roll over on 1 July: the tracker keeps logging the current season live and earlier seasons stay as history (model v bookmaker) in `tracking/summary.md` and the app.
Formations come from `tracking/formations.json` (set with `set_formation.py`, labelled by source).

## Pipeline

```
fetch.py      football-data.co.uk results + odds (2010→), Open-Meteo stadium weather
features.py   Elo, pi-ratings, rolling form (3/5/10 + EWM), venue splits, H2H, rest/congestion, xG proxy, finishing luck,
              2nd-half goals, referee, travel/derby, Shin de-vigged market + O/U + Asian handicap, manager tenure, game-release windows
dc.py         Dixon-Coles attack/defence model with exponential time decay and low-score correction
predict.py    walk-forward backtest -> learned ensemble weights (leave-one-season-out) -> calibrated W/D/L, xG, scoreline, O2.5, BTTS
analysis.py   hypothesis tests of niche variables against bookmaker-adjusted results (league-wide + Man United)
nextgame.py   next-fixture detection (all competitions) + Google News headlines tagged for injury/suspension/manager/transfer
dashboard.py  static recruiter-facing dashboard (docs/index.html)
run.py        one command: refresh -> next game -> prediction -> news briefing (reports/latest.md); cron-friendly
```

## Quickstart
```bash
pip install -r requirements.txt
python fetch.py                       # first run downloads weather for ~40 grounds (rate-limited, resumable)
python run.py --no-weather            # daily briefing for the next league game
python predict.py --opp Arsenal --venue away --date 2026-12-20 [--odds H D A] [--backtest]   # Man United fixture
python predict.py --home Arsenal --away "Man City" --date 2026-11-29 --team Arsenal              # any league fixture
pip install -r requirements-dev.txt && pytest
```

## Engineering notes
- **Leakage control:** every rolling feature is `shift(1)`-ed; a unit test rewrites a match result and asserts that no feature of that match
  (or earlier ones) changes, while later ones do.
- **Honest evaluation:** time-ordered splits only; ensemble weights are scored leave-one-season-out so the reported ensemble number isn't fit on itself.
- **Multiple testing:** niche-variable p-values are Bonferroni-corrected.
- Hand-maintained context (managers, game releases, stadium coordinates, prior assumptions) lives in `config.py`.

## Context factors, tested (evidence first)
Manager tenure and bounce (Wikidata), Europe-aware congestion and rotation proxies (fixturedownload European feeds), card accumulation (FPL), bogey teams, revenge games, streaks, referee history with a club, shirt-colour clashes, stadium altitude and fun calendar factors (full moon, Friday 13th, clock changes) are built as variables and tested against the bookmakers in `analysis.py` (76 league-wide tests, none survive the multiple-testing correction).
`ablate.py` then tests whether adding each group improves the forecasts: it does not, so the live model stays v1 and the factors are shown as context. Result: `reports/ablation.json`.

## Tactical styles and the match simulator
- **Tactical tags:** every team carries any number of 14 style tags (deep block, dominates shots, counter-attacking, set-piece heavy, physical, leaky, tight, open or cagey games, fast starters, late finishers...) derived from its last 10 matches' shots, goals, corners, fouls and cards (football-data has no possession or passing data). Each club's record against every style is compared with what the bookmakers expected; no style stands out.
- **Match simulator:** the scoreline comes from the Dixon-Coles grid (and follows the sandbox sliders); scorers, assists and cards are allocated from each player's season rates in the public FPL data and an assumed lineup. It is a simulation, not a prediction. `player_backtest.py` backtests the player layer on this season's finished gameweeks (`reports/player_backtest.json`): scorer probabilities beat an even split across the lineup; card rates use position averages because individual card history did not beat them.

## Optional free data sources
- **Weather forecast** (Open-Meteo, no key), **ground altitude** (Open-Meteo elevation), **managers** (Wikidata), **European fixtures** (fixturedownload.com), **FPL feed** (injuries, cards, xG, XIs and player rates): all keyless.
- **The Odds API** (free key you create yourself): put it in `ODDS_API_KEY` or `data/odds_api.key`; upcoming odds then show as a thin bookmaker bar in the app. Skipped cleanly without a key.
- **API-Football** (free key you create yourself): put it in `APIFOOTBALL_KEY` or `data/apifootball.key`. `minutes.py` pools real goal and card minutes (one request per match, about 90 a run, cached; a few days to build up) into one league-wide distribution that places events in the simulated games. Skipped cleanly without a key.
- **FPL history** (public dataset, vaastav/Fantasy-Premier-League, 2020/21 onwards, downloaded into `data/fpl_hist/`, not committed): `impact.py` tests whether missing usual starters, weighted by a player "impact" score, explain goal difference beyond team strength. Result in `reports/impact_test.json`: a simple count of missing starters matters (about 0.08 goals each), the impact weighting did not beat the count, and nothing is left over once bookmaker odds are included.
- **Average game v real life** (just for fun): `simtrack.py` freezes the app's average game (score, scorers, assisters, yellows) for each upcoming fixture before kickoff in `tracking/sim_predictions.jsonl`, then scores it against the public FPL per-match stats once the match is played: scoreline, goals, assists, yellow and red cards. It uses the app's own JavaScript (`web/scripts/freeze.mjs`), so it needs Node on the machine.
- **SoccerNet** (gated, non-commercial research only): used only by the video track in `diagnosis/`. No footage or match-level coordinate files are committed; see [diagnosis/README.md](diagnosis/README.md#video-track-data-use-and-credits) for the terms and citations.

## Limitations
- No lineups, injuries, player-level data, squad age or per-match xG (Understat/FBref block automated access); xG is a shot-based proxy.
- Premier League opponents only; European/cup opponents are not rated (the briefing flags this and predicts the next league game).
- Upcoming-match odds are only available when football-data.co.uk has published them or you pass `--odds`; without odds, expect roughly
  ratings-level accuracy, not market-level.
- News is surfaced as tagged headlines for a human; it does not feed the model (no way to validate it historically with free data).
- Manager dates in `config.py` were compiled from news searches; verify before relying on them.
