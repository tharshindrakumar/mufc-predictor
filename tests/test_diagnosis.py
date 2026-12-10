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

def test_attack_defence_long_tables_and_h2():
    from diagnosis.attackdef import long_hist, long_now, h2
    d = pd.DataFrame([dict(fixture=1, team="A", expected_goals=1.5, was_home=True, team_h_score=2, team_a_score=0),
                      dict(fixture=1, team="A", expected_goals=0.5, was_home=True, team_h_score=2, team_a_score=0),
                      dict(fixture=1, team="B", expected_goals=0.4, was_home=False, team_h_score=2, team_a_score=0)])
    a = long_hist(d).set_index("team").loc["A"]
    assert (a.xg, a.xga, a.gf, a.ga) == (2.0, 0.4, 2, 0)           # player xG summed, opponent's xG becomes xGA, score by side
    x = pd.DataFrame([dict(home="A", away="B", home_goals=1, away_goals=0, home_xg=1.1, away_xg=0.2)])
    assert len(long_now(x)) == 2
    r = lambda xg, xga: pd.Series(dict(xg=xg, xga=xga))
    assert h2({"a": r(1.5, 1.0), "b": r(1.4, 1.8)})["mainly_defensive"] is True
    assert h2({"a": r(1.5, 1.0), "b": r(0.8, 1.3)})["mainly_defensive"] is False

def test_manager_split_counts_and_flags_small_samples():
    from diagnosis.manager import split
    g = pd.DataFrame(dict(date=pd.to_datetime(["2026-09-01", "2026-09-08", "2026-11-13", "2026-11-20"]), xgd=[1.0, 0.0, -1.0, -2.0]))
    s = split(g, "2026-11-13")
    assert (s["before"]["games"], s["after"]["games"]) == (2, 2)     # the cutoff day counts as after
    assert s["verdict"].startswith("inconclusive")

def test_trailing_at_half_time_uses_each_teams_side():
    from diagnosis.trailing import team_games as tg, trailing
    m = pd.DataFrame([dict(Season=2026, HomeTeam="X", AwayTeam="Y", HTHG=0, HTAG=1, FTHG=1, FTAG=1),   # X trails, draws
                      dict(Season=2026, HomeTeam="Y", AwayTeam="X", HTHG=1, HTAG=0, FTHG=3, FTAG=0)])  # X trails, loses
    g = tg(m)
    assert trailing(g, [2026], "X") == dict(games=2, ppg=0.5, not_lost=1)
    assert trailing(g, [2026], "Y")["games"] == 0                                                      # Y led both at the break
