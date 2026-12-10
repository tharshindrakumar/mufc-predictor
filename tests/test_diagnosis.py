import pandas as pd
from diagnosis.results import match_probs, team_games, summary

def test_probs_sum_to_one_and_mirror():
    a = match_probs(1.7, 0.9); b = match_probs(0.9, 1.7)
    assert abs(sum(a) - 1) < 1e-6 and abs(a[0] - b[2]) < 1e-9

def test_expected_points_follow_the_side_and_result():
    x = pd.DataFrame([dict(gw=1, home="Man United", away="B", home_goals=2, away_goals=0, home_xg=2.5, away_xg=0.3),
                      dict(gw=2, home="B", away="Man United", home_goals=1, away_goals=1, home_xg=0.3, away_xg=2.5)])
    g = team_games(x)
    assert list(g.pts) == [3, 1] and (g.xpts > 2).all()   # strong side as home and away
    assert summary(g)["games"] == 2
