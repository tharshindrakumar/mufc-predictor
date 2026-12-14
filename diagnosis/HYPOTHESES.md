# What has gone wrong at United this season: hypotheses

Written before looking at any result. Season: 2026/27, league only, games played so far.
Sources: `tracking/fpl_xg.csv` (team xG per match, FPL feed), `data/matches.csv` (shots, corners, odds), `config.MU_MANAGERS` (manager dates; Pochettino date is single-source).

| # | Claim | Test | Counts as supported if |
|---|---|---|---|
| H1 | The points shortfall is performance, not luck | actual points vs xG-expected points (Poisson on each match's xG) | actual is within 1 sd of expected, so xG says the results are fair |
| H2 | The decline is mainly defensive | xGA per game this season vs United 2022-26 (2022-23 to 2025-26) (shots conceded where xG is missing) | xGA rise is more than twice the xG fall |
| H3 | Results collapse when behind | points per game when trailing at half-time, United vs the league (2022-26) | United's points per game is more than 0.5 lower than the league's |
| H4 | The manager change moved the numbers | xG diff per game before vs after the change | any shift larger than the game-to-game sd; with so few games, expect "inconclusive" |

Dropped for lack of data: pressing and transitions (the feed has no event data), set pieces (corners only, no set-piece xG).

Every result gets its sample size. With about 12 games, "inconclusive" is an allowed and likely answer.

H3 changed before any H3 result was seen: the data has goal minutes but not which side scored, so "conceding first" cannot be measured. Trailing at half-time (from `matches.csv`) is the proxy; it is not the same thing, since a team can concede first and level before the break.

Changed after the first results (14 Dec 2026), after a review of the statistics:

- H1: the 1 sd rule stays, and an exact p-value for the points total is reported beside it, so the result is not read as significant when it is not.
- H2: the rule also needs the xGA rise to be at least 2 standard errors of this season's mean xGA. The old rule alone counted any rise at all whenever xG did not fall.
- H3: the code returns "inconclusive" when the sample is too small to settle the 0.5 gap (2 standard errors above 0.5), matching the README.
- H4: "game-to-game sd" now means the sd within the periods before and after, pooled, and Welch's t-test is reported beside it.
