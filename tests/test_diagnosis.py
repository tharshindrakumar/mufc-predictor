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
    r = lambda xg, xga: pd.Series(dict(xg=xg, xga=xga, xga_sd=0.8, games=16))   # se 0.2, so the noise bar is 0.4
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
    assert trailing(g, [2026], "X") == dict(games=2, ppg=0.5, not_lost=1, sd=0.71)   # points 1 and 0: sd sqrt(0.5)
    assert trailing(g, [2026], "Y")["games"] == 0                                                      # Y led both at the break


# ---- Known values, worked out by hand ----

import math
import pytest

def test_match_probs_known_values():
    # Away side with 0 xG never scores, so P(draw) = P(home scores 0) = e^-1.
    assert match_probs(1.0, 0.0) == pytest.approx((1 - math.exp(-1), math.exp(-1), 0.0), abs=1e-9)
    # Equal xG of 1: P(draw) = e^-2 * sum 1/(k!)^2 = e^-2 * I0(2) = 0.3085083; the rest splits evenly.
    w, d, l = match_probs(1.0, 1.0)
    assert d == pytest.approx(0.3085083, abs=1e-6) and w == pytest.approx((1 - d) / 2, abs=1e-9) and l == pytest.approx(w, abs=1e-12)

def test_expected_points_and_variance_known_values():
    # xG 1.0 vs 0.0: E = 3(1-1/e) + 1/e = 3 - 2/e; Var = 9(1-1/e) + 1/e - E^2 = 4/e - 4/e^2.
    x = pd.DataFrame([dict(gw=1, home="Man United", away="B", home_goals=1, away_goals=0, home_xg=1.0, away_xg=0.0)])
    r = team_games(x).iloc[0]
    assert r.pts == 3
    assert r.xpts == pytest.approx(3 - 2 / math.e, abs=1e-9)
    assert r["var"] == pytest.approx(4 / math.e - 4 / math.e ** 2, abs=1e-9)

def _games(*probs_and_pts):
    rows = []
    for (pw, pd_, pl), pts in probs_and_pts:
        e = 3 * pw + pd_
        rows.append(dict(pw=pw, pd=pd_, pl=pl, pts=pts, xpts=e, var=9 * pw + pd_ - e ** 2))
    return pd.DataFrame(rows)

def test_points_distribution_and_exact_p_values():
    from diagnosis.results import points_distribution
    # Game 1: 3 or 1 points, half each. Game 2: 3, 1 or 0 points with 0.2, 0.3, 0.5.
    # Listing the six pairs: 1 = 1+0 (.25), 2 = 1+1 (.15), 3 = 3+0 (.25), 4 = 1+3 or 3+1 (.10 + .15), 6 = 3+3 (.10).
    g = _games(((0.5, 0.5, 0.0), 1), ((0.2, 0.3, 0.5), 1))
    dist = points_distribution(g)
    assert dist == pytest.approx([0, 0.25, 0.15, 0.25, 0.25, 0, 0.10])
    s = summary(g)                          # actual total 2 points
    assert s["pts"] == 2 and s["xpts"] == 2.9
    assert s["p_low"] == pytest.approx(0.40) and s["p_two"] == pytest.approx(0.80) and s["significant"] is False
    # Var = (9*.5 + .5 - 2^2) + (9*.2 + .3 - .9^2) = 1.0 + 1.29; z = (2 - 2.9) / sqrt(2.29) = -0.59
    assert s["sd"] == 1.5 and s["z"] == -0.59

def test_h1_flags_a_real_shortfall():
    # Ten games each 90% win, 10% loss, all lost: P(0 points) = 0.1^10, so p is tiny.
    from diagnosis.results import points_distribution
    g = _games(*[((0.9, 0.0, 0.1), 0)] * 10)
    assert points_distribution(g)[0] == pytest.approx(1e-10, rel=1e-9)
    s = summary(g)
    assert s["p_low"] == 0.0 and s["significant"] is True        # rounded to 3 places

def _dated(before, after):
    d = pd.date_range("2026-09-01", periods=len(before), freq="7D").append(pd.date_range("2026-11-13", periods=len(after), freq="7D"))
    return pd.DataFrame(dict(date=d, xgd=before + after))

def test_manager_pooled_sd_and_welch_known_values():
    from diagnosis.manager import split
    # Before 1, 0, 2 (mean 1, sd 1); after -1, -2, 0 (mean -1, sd 1). Pooled sd = 1, shift = -2.
    # Welch t = -2 / sqrt(1/3 + 1/3) = -2.449 with 4 df; two-sided p from the t(4) formula = 0.0705.
    s = split(_dated([1.0, 0.0, 2.0], [-1.0, -2.0, 0.0]), "2026-11-13")
    assert (s["shift"], s["pooled_sd"]) == (-2.0, 1.0)
    assert s["welch_p"] == pytest.approx(0.0705, abs=5e-4)
    assert s["verdict"] == "shift within game-to-game noise"     # bigger than the sd, but p > 0.05

def test_manager_pooled_sd_ignores_the_shift_itself():
    from diagnosis.manager import split
    # Tight spread (sd 0.1 both sides) around a 2-goal shift: pooled sd 0.1, t about -24.5, so a real shift.
    # The sd of all six games together would be about 1.1, which is the mistake the old code made.
    s = split(_dated([1.0, 1.1, 0.9], [-1.0, -1.1, -0.9]), "2026-11-13")
    assert s["pooled_sd"] == 0.1 and s["welch_p"] < 0.001
    assert s["verdict"].startswith("shift larger than game-to-game sd")

def test_h2_needs_a_rise_bigger_than_noise():
    from diagnosis.attackdef import h2
    r = lambda xg, xga, sd=0.8, n=16: pd.Series(dict(xg=xg, xga=xga, xga_sd=sd, games=n))
    # se = 0.8 / sqrt(16) = 0.2, so the bar is 0.4.
    out = h2({"a": r(1.5, 1.0), "b": r(1.5, 1.8)})
    assert out == dict(xg_change=0.0, xga_change=0.8, xga_se=0.2, mainly_defensive=True)
    assert h2({"a": r(1.5, 1.7), "b": r(1.5, 1.8)})["mainly_defensive"] is False   # +0.1 is noise (old rule said True)
    assert h2({"a": r(1.5, 1.0), "b": r(0.8, 1.8)})["mainly_defensive"] is False   # xG fell 0.7; 0.8 is not twice that

def test_season_table_ranks_ties_to_the_better_place():
    from diagnosis.attackdef import season_table
    t = pd.DataFrame(dict(team=["A", "A", "B", "B", "C", "C"], xg=[2, 2, 2, 2, 1, 1], xga=[1, 3, 0.5, 0.5, 2, 2],
                          gf=[1] * 6, ga=[1] * 6))
    assert (season_table(t, "A").att_rank, season_table(t, "B").att_rank, season_table(t, "C").att_rank) == (1, 1, 3)
    a = season_table(t, "A")
    assert (a.xga, a.def_rank, a.xga_sd) == (2.0, 2, 1.41)       # xGA 1 and 3: mean 2, sd sqrt(2)

def _trail(season, home, result):
    """One match where `home` is behind at half-time, then draws ('D') or loses ('L')."""
    return dict(Season=season, HomeTeam=home, AwayTeam="Opp", HTHG=0, HTAG=1, FTHG=1 if result == "D" else 0, FTAG=1)

def test_h3_inconclusive_when_the_sample_is_too_small():
    from diagnosis.trailing import team_games as tg, h3
    # League 2022-26 trailing: points 1, 1, 1, 0 -> mean 0.75, sd 0.5. United now: 3 games, all lost.
    league = [_trail(2022, "P", "D"), _trail(2023, "P", "D"), _trail(2024, "Q", "D"), _trail(2025, "Q", "L")]
    out = h3(tg(pd.DataFrame(league + [_trail(2026, "Man United", "L")] * 3)), team="Man United")
    assert out["league_2022_26"] == dict(games=4, ppg=0.75, not_lost=3, sd=0.5)
    assert out["gap"] == -0.75 and out["se"] == 0.29                # 0.5 / sqrt(3); 2 se = 0.58 > 0.5
    assert (out["verdict"], out["supported"]) == ("inconclusive", None)
    out = h3(tg(pd.DataFrame(league + [_trail(2026, "Man United", "L")] * 4)), team="Man United")
    assert out["se"] == 0.25 and (out["verdict"], out["supported"]) == ("supported", True)   # 2 se = 0.5, not above it
