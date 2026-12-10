# What has gone wrong at United this season: hypotheses

Written before looking at any result. Season: 2026/27, league only, games played so far.
Sources: `tracking/fpl_xg.csv` (team xG per match, FPL feed), `data/matches.csv` (shots, corners, odds), `config.MU_MANAGERS` (manager dates; Pochettino date is single-source).

| # | Claim | Test | Counts as supported if |
|---|---|---|---|
| H1 | The points shortfall is performance, not luck | actual points vs xG-expected points (Poisson on each match's xG) | actual is within 1 sd of expected, so xG says the results are fair |
| H2 | The decline is mainly defensive | xGA per game this season vs United 2022-2025 (shots conceded where xG is missing) | xGA rise is more than twice the xG fall |
| H3 | Results collapse after conceding first | points per game when conceding first vs not, vs league average | gap larger than the league's gap by more than 0.5 pts/game |
| H4 | The manager change moved the numbers | xG diff per game before vs after the change | any shift larger than the game-to-game sd; with so few games, expect "inconclusive" |

Dropped for lack of data: pressing and transitions (the feed has no event data), set pieces (corners only, no set-piece xG).

Every result gets its sample size. With about 12 games, "inconclusive" is an allowed and likely answer.
