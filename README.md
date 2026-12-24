# Premier League Match Predictor (Man United focus)

[![tests](https://github.com/tharshindrakumar/mufc-predictor/actions/workflows/ci.yml/badge.svg)](https://github.com/tharshindrakumar/mufc-predictor/actions)

**Live:** [interactive app](https://tharshindrakumar.github.io/mufc-predictor/), [model spec](https://tharshindrakumar.github.io/mufc-predictor/about.html), [scoring dashboard](https://tharshindrakumar.github.io/mufc-predictor/dashboard.html)

A forecasting pipeline for every Premier League match that freezes its predictions before kickoff and scores them against bookmaker odds. A scheduled GitHub Actions job refreshes the data, logs forecasts, settles results and redeploys the site. Manchester United gets the extra detail. Unofficial fan project, not betting advice, not affiliated with any club or league.

## Does it beat the bookmakers?

**No.** In the backtest the bookmakers are better. The live test is too short to say either way.

**Live forward test**, 50 matches (gameweeks 12 to 16, as of 22 December 2026; current numbers in [`tracking/summary.md`](tracking/summary.md)):

| | This model | Bookmakers |
|---|---|---|
| Log loss (lower is better) | 1.032 | 1.043 |
| Right outcome picked | 44% | 46% |

The paired log loss difference is 0.011 in the model's favour with a standard error of 0.023, so it is noise. The live model uses no odds.

## Backtest (walk-forward, 1,630 matches, seasons 2022–2026)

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
- Bookmaker odds are the strongest single predictor. Stacking gave them a weight of 1.0, so adding the models to the odds gained nothing.
- The ensemble without odds beats every single non-market model, but only just (0.986 v 0.988 for ratings alone, within noise).
- 56 of 108 features are noise on permutation importance. Elo difference carries far more signal than anything else.
- Probabilities are well calibrated: matches predicted at 57% for a home win were won 58% of the time.

## Testing the odd ideas
Manager changes, European congestion, travel, weather, referees, kit clashes, altitude, full moons and video game releases were all built as variables and tested against what the bookmakers expected.

- **76 league-wide tests, none survives correction for multiple testing** (`analysis.py`).
- Adding the factor groups did not improve forecasts (`ablate.py`), so the live model ignores them. The app shows them as context only.
- Missing usual starters do matter: about 0.08 goals of goal difference each over 1,675 matches. A player "impact" weighting did no better than a plain count, and the count adds nothing once bookmaker odds are included (`impact.py`).

## What else is here
- **App** (`web/`, React, Vite, Tailwind): league and club views, a what-if sandbox, a match simulator, results against forecasts, and a note on each feature saying what it cannot do.
- **Match simulator:** scorelines come from the Dixon-Coles grid; scorers, assists and cards from public FPL season rates and an assumed lineup. The simulated "average game" is also frozen before kickoff and scored against what happened (`simtrack.py`).
- **[United diagnosis](diagnosis/README.md):** why the 2026/27 season went wrong, with hypotheses and pass rules written first.
- **[Season simulator](diagnosis/season/README.md):** relegation odds from 20,000 simulated seasons, backtested on 2013 to 2025.
- **Video tracking** (`diagnosis/video/`, experimental): detects and tracks players in a clip and maps them to pitch coordinates. Unit tested; no accuracy figures yet. Needs its own `requirements.txt`, and depends on Ultralytics, which is AGPL-licensed.
- **SoccerNet data** (gated, non-commercial research only): used only by the video track. No footage or match-level coordinate files are committed; see [diagnosis/README.md](diagnosis/README.md#video-track-data-use-and-credits) for the terms and citations.

## Pipeline

```
run.py          daily job: fetch -> features -> forecasts -> settle -> app data -> commit
fetch.py        results and odds (football-data.co.uk, 2010 on), stadium weather (Open-Meteo)
features.py     Elo, pi-ratings, form, venue, head-to-head, rest, travel and the context variables
dc.py           Dixon-Coles attack/defence model with time decay
predict.py      walk-forward backtest, learned ensemble weights, win/draw/loss and scoreline
track.py        forward test: log before kickoff, score against de-vigged odds
export_web.py   data for the app
```

The daily job is [`.github/workflows/daily.yml`](.github/workflows/daily.yml). It fails loudly if a step breaks.

## Quickstart
```bash
pip install -r requirements.txt -r requirements-dev.txt
python fetch.py                        # first run downloads the data (rate-limited, resumable)
python predict.py --backtest --home Arsenal --away "Man City" --date 2026-12-26 --team Arsenal
python run.py                          # the full daily job; note it commits and pushes at the end
pytest
cd web && npm install && npm test && npm run build
```

All core data is free and needs no key. Two optional keys, each in an environment variable or a gitignored file in `data/`: `ODDS_API_KEY` (upcoming odds) and `APIFOOTBALL_KEY` (goal and card minutes).

## How the evaluation stays honest
- Rolling features use only earlier matches. A unit test rewrites a result and checks that no feature of that match or an earlier one changes.
- Splits are by time only, and ensemble weights are scored leave-one-season-out.
- Forecasts are logged before kickoff, and the model is not changed mid-season.
- **A known gap:** from 3 to 22 December 2026 a bug froze blank scores for the simulated average game, so gameweeks 15 and 16 are missing from that side tracker. Win/draw/loss forecasts were not affected.

## Limitations
- The forecast model has no lineup, injury or player input. Those appear only in the simulator and the what-if sandbox.
- The expected-goals input to the model is a shot-based proxy.
- Only Premier League teams are rated; European and cup opponents are not.
- Lineups and formations in the app are assumed, not confirmed.
