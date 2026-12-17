# Will United go down, and would they come back?

Fan project, not betting advice. Method and pass rules were written first in [PLAN.md](PLAN.md). Numbers are as of 2026-12-17: 15 games played, United on 11 points. Regenerate with `python diagnosis/season/report.py`.

## Headline
- **United finish in the bottom three in about 18% of simulated seasons** (model default). Depending on how much weight this season's form gets, the range is **18% to 31%**.
- If they go down, **29% of relegated clubs since 1993/94 were back after one year, 44% after three, 52% after five, 67% after ten** (95% intervals in the chart).
- So "relegated and still out ten years on" is roughly **6% to 10%**: the Blackburn outcome is possible but a minority path.

![odds](charts/relegation_odds.png) ![return](charts/return_after_relegation.png)

## How it works
1. **Strengths:** Dixon-Coles attack and defence ratings (the repo's `dc.py`), fitted only on matches before today, with exponential time decay.
2. **Simulation:** every unplayed home/away pairing is simulated 20,000 times (Poisson goals with the low-score correction). Points, goal difference and goals for decide the table.
3. **History:** every club relegated from the Premier League after 1993/94 (100 relegations), and the first later season it was back.

## Does the simulator deserve trust? (S1)
Backtest: for each season 2013-2025, predict the bottom three once every club had played 15 games, using only earlier matches. 13 seasons, 39 relegations.

| Method | Brier score (lower is better) |
|---|---|
| Simulator | **0.068** |
| Logistic on points per game | 0.076 |
| Constant 3/20 | 0.128 |

**S1 supported** on the pre-set rule (beats both baselines). The margin over the points-per-game baseline is small and I did not test its significance with 13 seasons. Calibration is fair in the middle and weaker at the ends: clubs given 65%+ went down 73% of the time (predicted 86%), and clubs given 5-15% went down 19% (predicted 10%).

## Pre-registered claims
| Claim | Result |
|---|---|
| S1: simulator beats both baselines | Supported (see above) |
| S2: fewer than half of relegated clubs are back within 3 years | **Supported**: 44% (34% to 54%) |
| S3: fewer than a quarter are still out after 10 years | **Not supported**: 33% (23% to 44%) were still out. |
| S4: United figures reported with a range | 18% to 31% to go down; 6% to 10% to go down and be out ten years later |

S3 failed, and the headline above uses the real rate, not the guess. Roughly a third of relegated clubs were not back after ten years, so the Blackburn path is less rare than I expected.

## What this cannot see
- **Strength uncertainty is not propagated.** Only 15 games are played, so ratings lean on five seasons of history. The 18% to 31% range is a rough stand-in.
- **The 31% case is aggressive.** Fast decay overweights 15 games of noise. I would quote 18% as the central figure and say it could be higher.
- **Ties** use points, goal difference and goals for, then a coin flip. The league's head-to-head rule is not modelled.
- **United are not a typical relegated club.** The history cannot see parachute payments, wage bills or size, which probably make a quick return likelier. Treat the return rates as a base rate, not a forecast for United.
- Return counts use Premier League membership by season. Clubs that dropped out of the top two tiers count as "not back".

## Data
Premier League results 1993/94-2026/27 from football-data.co.uk, fetched with the repo's own `fetch.py` code. The 1993-2009 file is cached in `data/` (gitignored).
