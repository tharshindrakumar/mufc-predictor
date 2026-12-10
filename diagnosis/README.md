# What has gone wrong at United this season (2026/27, first 12 league games)

**Headline: the defence.** United concede 2.06 xG per game, 19th of 20 clubs, up from 1.29 (4th) last season. Chances created are fine (1.76 xG per game, 5th), but they have 8 points against about 14.5 expected from their xG.

![United have fewer points than their chances suggest](charts/h1_points_vs_expected.png)
![Chances created held up; chances conceded jumped](charts/h2_attack_defence.png)

## Findings

Hypotheses and pass rules were written first: [HYPOTHESES.md](HYPOTHESES.md).

| | Question | Result |
|---|---|---|
| H1 | Is the points gap just luck? | **Not supported.** 8 points vs 14.5 expected, 1.6 sd below. Partly bad finishing (1.17 goals per game from 1.76 xG) and goals conceded (2.25) above even a poor xGA. |
| H2 | Is it mainly defensive? | **Supported.** xGA is up about 0.7 per game on the 2022-26 average while xG is up slightly. |
| H3 | Do results collapse when behind? | **Inconclusive.** 0 points from 3 games trailing at half-time, against 0.48 per game for the league and 0.75 for United in 2022-25. Three games cannot say. |
| H4 | Did the manager change move things? | **Inconclusive.** Only 2 games since the change. The slide started earlier: the xG difference was negative in four straight games from 10 to 31 October. |

## Limits

- **12 games.** Everything here is noisy. One game, the 5-2 win over Ipswich (5.15 xG), lifts the average attacking xG from a median of 1.21 to 1.76.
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

Numbers are as of 2026-11-28 and change as games are played.
