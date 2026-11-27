# Man United Match Predictor

[![tests](https://github.com/<USER>/<REPO>/actions/workflows/ci.yml/badge.svg)](https://github.com/<USER>/<REPO>/actions)

An end-to-end football forecasting pipeline for Manchester United's Premier League matches: automated data ingestion, ~110 leakage-controlled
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
- Niche-variable tests (`analysis.py`): 22 hypotheses on Man United results *relative to bookmaker expectation*, including a "new blockbuster game
  release distracts young players" window (GTA V, RDR2, EA FC, GTA VI), weather, kickoff time, rest, referee, manager tenure.
  None survives Bonferroni correction. The GTA VI effect itself is untestable (no post-release outcomes yet).

Full tables: [`reports/backtest.txt`](reports/backtest.txt), [`reports/niche_variable_tests.txt`](reports/niche_variable_tests.txt).

## Pipeline

```
fetch.py      football-data.co.uk results + odds (2010→), Open-Meteo stadium weather
features.py   Elo, pi-ratings, rolling form (3/5/10 + EWM), venue splits, H2H, rest/congestion, xG proxy, finishing luck,
              2nd-half goals, referee, travel/derby, Shin de-vigged market + O/U + Asian handicap, manager tenure, game-release windows
dc.py         Dixon-Coles attack/defence model with exponential time decay and low-score correction
predict.py    walk-forward backtest -> learned ensemble weights (leave-one-season-out) -> calibrated W/D/L, xG, scoreline, O2.5, BTTS
analysis.py   hypothesis tests of niche variables against bookmaker-adjusted results
nextgame.py   next-fixture detection (all competitions) + Google News headlines tagged for injury/suspension/manager/transfer
run.py        one command: refresh -> next game -> prediction -> news briefing (reports/latest.md); cron-friendly
```

## Quickstart
```bash
pip install -r requirements.txt
python fetch.py                       # first run downloads weather for ~40 grounds (rate-limited, resumable)
python run.py --no-weather            # daily briefing for the next league game
python predict.py --opp Arsenal --venue away --date 2026-12-20 [--odds H D A] [--backtest]
pip install -r requirements-dev.txt && pytest
```

## Engineering notes
- **Leakage control:** every rolling feature is `shift(1)`-ed; a unit test rewrites a match result and asserts that no feature of that match
  (or earlier ones) changes, while later ones do.
- **Honest evaluation:** time-ordered splits only; ensemble weights are scored leave-one-season-out so the reported ensemble number isn't fit on itself.
- **Multiple testing:** niche-variable p-values are Bonferroni-corrected.
- Hand-maintained context (managers, game releases, stadium coordinates, prior assumptions) lives in `config.py`.

## Limitations
- No lineups, injuries, player-level data, squad age or per-match xG (Understat/FBref block automated access); xG is a shot-based proxy.
- Premier League opponents only; European/cup opponents are not rated (the briefing flags this and predicts the next league game).
- Upcoming-match odds are only available when football-data.co.uk has published them or you pass `--odds`; without odds, expect roughly
  ratings-level accuracy, not market-level.
- News is surfaced as tagged headlines for a human; it does not feed the model (no way to validate it historically with free data).
- Manager dates in `config.py` were compiled from news searches; verify before relying on them.
