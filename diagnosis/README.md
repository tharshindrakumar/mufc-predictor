# What has gone wrong at United this season (2026/27, first 14 league games)

**Headline: the defence.** United concede 2.00 xG per game, 18th of 20 clubs, up from 1.29 (4th) last season. Chances created are fine (1.76 xG per game, 5th), but they have 11 points against about 17.6 expected from their xG.

![United have fewer points than their chances suggest](charts/h1_points_vs_expected.png)
![Chances created held up; chances conceded jumped](charts/h2_attack_defence.png)

## Findings

Hypotheses and pass rules were written first: [HYPOTHESES.md](HYPOTHESES.md).

| | Question | Result |
|---|---|---|
| H1 | Is the points gap just luck? | **Not supported by the pre-written rule, but not significant either.** 11 points vs 17.6 expected, 1.5 sd below, so outside the 1 sd band the rule set. An exact test (every result drawn from its xG chances) gives an 8% chance of 11 points or fewer (16% two-sided), so luck cannot be ruled out at the usual 5% level. The gap is partly finishing (1.29 goals per game from 1.76 xG), and goals conceded (2.14) are above even a poor xGA (2.00). |
| H2 | Is it mainly defensive? | **Supported, narrowly.** xGA is up about 0.6 per game on the 2022-26 average while xG is up slightly. The rule now also asks that the xGA rise be at least 2 standard errors of this season's mean xGA (0.94 sd over 14 games, so 0.50); 0.6 clears it, but not by much. |
| H3 | Do results collapse when behind? | **Inconclusive.** 0 points from 3 games trailing at half-time, against 0.48 per game for the league and 0.75 for United in 2022-26 (the seasons 2022-23 to 2025-26). Three games cannot say: 2 standard errors of a 3-game average are well over the 0.5 gap the rule looks for, so the code returns "inconclusive". |
| H4 | Did the manager change move things? | **Inconclusive.** 4 games since the change: xG difference averages -0.80 per game against 0.00 in the 10 before. The game-to-game sd within the two periods is 1.53 (2.05 was the sd of the 4 games after the change alone), and Welch's t-test gives p = 0.51, so the shift is within noise. The slide started earlier: the xG difference was negative in four straight games from 10 to 31 October. |

## Limits

- **14 games.** Everything here is noisy. One game, the 5-2 win over Ipswich (5.15 xG), lifts the average attacking xG well above the median of 1.33 (mean 1.76).
- **xG source.** FPL's player xG summed per team, not Opta's model. Not checked against another source.
- **H3 is a proxy.** Goal minutes in the data do not say which side scored, so "conceded first" is approximated by "behind at half-time".
- **Manager date.** The latest manager's start date comes from a single source (see `config.MU_MANAGERS`).
- **No event data.** Pressing, transitions and set-piece xG cannot be tested with these feeds.

## Data and reproduction

`tracking/fpl_xg.csv` (current-season team xG), `data/fpl_hist/` (2022-26 player xG), `data/matches.csv` (results, half-time scores). Run from the repo root:

```bash
python diagnosis/results.py     # H1
python diagnosis/attackdef.py   # H2
python diagnosis/trailing.py    # H3
python diagnosis/manager.py     # H4
python diagnosis/charts.py      # charts
python -m pytest tests/test_diagnosis.py
```

Numbers are as of 2026-12-05 and change as games are played.

## Video track: data use and credits

The video track (detection, tracking and pitch calibration, in `diagnosis/video/`) is built for SoccerNet video and has not been run on real footage yet. It needs SoccerNet's approval of Raw HQ research use first.

What SoccerNet's team agreed by email (12 and 13 Dec 2026):

- SoccerNet data are for **non-commercial research only**. This is an unpaid personal research project.
- A public personal portfolio may report **aggregate findings** (such as team compactness), link to this code, and show a **2D animation of player positions on a plain pitch drawing** with no video frames, clips or broadcaster graphics.
- **Kept out of this repo:** broadcast video, frames, clips or screenshots, and **match-level coordinate files** (per-frame tracks or pitch positions). `.gitignore` blocks video files, `frames/`, `tracks*.csv`, `pitch*.csv` and everything under `diagnosis/video/data/` and `diagnosis/video/output/`. Write all per-match outputs to `diagnosis/video/output/`.

If you use SoccerNet, cite:

- Giancola, S., Amine, M., Dghaily, T. and Ghanem, B. (2018). *SoccerNet: A Scalable Dataset for Action Spotting in Soccer Videos.* CVPR Workshops. arXiv:1804.04527.
- Deliège, A., Cioppa, A., Giancola, S., et al. (2021). *SoccerNet-v2: A Dataset and Benchmarks for Holistic Understanding of Broadcast Soccer Videos.* CVPR Workshops (CVsports). arXiv:2011.13367.
- Cioppa, A., Giancola, S., Deliège, A., et al. (2022). *SoccerNet-Tracking: Multiple Object Tracking Dataset and Benchmark in Soccer Videos.* CVPR Workshops (CVsports). arXiv:2204.06918.
