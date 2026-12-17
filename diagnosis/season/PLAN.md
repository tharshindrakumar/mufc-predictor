# Season outcome model: how likely is United's relegation, and could they come back?

Fan project, not betting advice. Written before any result was computed.

## Questions
1. How likely is United to finish in the bottom three of the 2026/27 Premier League?
2. If relegated, how likely is a return within 1, 2, 3, 5 and 10 years?
3. So how likely is the "Blackburn outcome": relegated now, and still out ten years on?

## Method
| Step | What | Output |
|---|---|---|
| Data | Refresh `data/matches.csv` (football-data.co.uk, as the repo already does). Fetch E0 files for 1993-2009 for the history part. | results 1993-2026 |
| Simulator | Dixon-Coles team strengths (`dc.py`, fit only on matches before the checkpoint). Remaining fixtures = every home/away pairing not yet played. Simulate goals as Poisson (with the DC low-score correction), 20,000 seasons, count points and goal difference. | finishing-position and bottom-three probabilities per club |
| Backtest | Same simulator for seasons 2013-2025, from the point where every club had played 15 games (where 2026/27 is now), using only earlier data. Compare predicted bottom-three probability with what happened. | Brier score vs baselines, calibration table |
| Sensitivity | United's strength under three assumptions: model default, slower decay (long-run quality), faster decay (this season's form). | three relegation probabilities, not one |
| Return history | For every club relegated from the PL since 1993-94: first later season in which it is back in the PL (E0 membership), censored at 2026. | return curve with Wilson 95% intervals |
| Combine | P(relegated now) x P(back within k years), and P(relegated now) x P(still out after 10 years). | headline numbers with ranges |

## Pre-registered claims and rules
- **S1 (the simulator is worth trusting):** its Brier score for "finishes bottom three" beats both baselines (a constant 3/20 for everyone, and a logistic on current points per game alone). Supported if it beats both; if not, the United number is reported with that warning in the first line.
- **S2 (return is not the norm):** fewer than half of relegated clubs are back within 3 years.
- **S3 (the Blackburn outcome is a minority path):** fewer than a quarter of relegated clubs are still out after 10 years.
- **S4:** no threshold. The combined United figures are reported with the sensitivity range and a clear statement of what the history cannot see (parachute payments, wage bills, club size).

## Limits stated up front
- About 11 to 14 games played: strength estimates lean on the previous five seasons.
- About 100 relegations in the history, so rates carry wide intervals.
- The history treats every relegated club as typical. United is not.
- Parameter uncertainty in the strengths is not propagated; the sensitivity runs are a rough stand-in.

## Order of work
Sync repo and data, then simulator with tests, then backtest, then history, then combine and report. One commit per step. Nothing is pushed without a request.
