"""Parsing tests for the optional data sources, on small hand-made payloads (no network)."""
import fpl_xg, odds_api

def test_odds_api_prefers_pinnacle_and_maps_names():
    ev = [dict(home_team="Manchester United", away_team="Brentford", commence_time="2026-11-28T15:00:00Z", bookmakers=[
        dict(key="bet365", markets=[dict(key="h2h", outcomes=[dict(name="Manchester United", price=2.0), dict(name="Draw", price=3.5), dict(name="Brentford", price=4.0)])]),
        dict(key="pinnacle", markets=[dict(key="h2h", outcomes=[dict(name="Manchester United", price=2.1), dict(name="Draw", price=3.6), dict(name="Brentford", price=3.8)])])])]
    r = odds_api.parse(ev)[0]
    assert (r["HomeTeam"], r["PSH"], r["PSA"]) == ("Man United", 2.1, 3.8)

def test_fpl_xg_sums_players_and_blanks_double_gameweeks():
    players = [dict(id=1, team=1, web_name="A", element_type=4), dict(id=2, team=1, web_name="B", element_type=3), dict(id=3, team=2, web_name="C", element_type=1)]
    live = [dict(id=1, stats=dict(expected_goals="0.6", starts=1)), dict(id=2, stats=dict(expected_goals="0.3", starts=0)), dict(id=3, stats=dict(expected_goals="0.1", starts=1))]
    f = [dict(team_h=1, team_a=2, finished=True, kickoff_time="t", team_h_score=2, team_a_score=0)]
    r = fpl_xg.aggregate(live, players, {1: "Man Utd", 2: "Spurs"}, f, 5)[0]
    assert (r["home"], r["away"], r["home_xg"], r["away_xg"], r["home_xi"]) == ("Man United", "Tottenham", 0.9, 0.1, "A:FWD")
    dgw = f + [dict(team_h=3, team_a=1, finished=True, kickoff_time="t", team_h_score=0, team_a_score=0)]
    assert fpl_xg.aggregate(live, players, {1: "Man Utd", 2: "Spurs", 3: "Wolves"}, dgw, 5)[0]["home_xg"] is None


def test_minutes_parse_and_distribution():
    import minutes
    fx = [{"fixture": {"id": 1}, "events": [{"type": "Goal", "detail": "Normal Goal", "time": {"elapsed": 90, "extra": 4}}, {"type": "Goal", "detail": "Missed Penalty", "time": {"elapsed": 10}},
                                              {"type": "Card", "detail": "Yellow Card", "time": {"elapsed": 33}}, {"type": "Card", "detail": "Red Card", "time": {"elapsed": 70}}, {"type": "subst", "time": {"elapsed": 60}}]}]
    c = minutes.parse(fx); assert c == {"1": [["goal", 90], ["yellow", 33], ["red", 70]]}
    assert minutes.distribution(c) is None                       # too few goals to trust
    big = {str(i): [["goal", 1 + i % 90]] for i in range(400)}; d = minutes.distribution(big)
    assert abs(sum(d["goal"]) - 1) < 0.01 and len(d["goal"]) == 90
