"""The v2 context features: manager tenure, Europe-aware congestion, streaks, the ban rule, and no look-ahead."""
import numpy as np, pandas as pd
import features, injuries
from test_core import build_L, synth

def test_ban_rule_thresholds():
    assert [injuries.ban_target(g) for g in (1, 12, 19, 20, 32, 33, 37, 38)] == [5, 5, 5, 10, 10, 15, 15, None]
    assert injuries.at_risk(4, 900, "a", 12) and not injuries.at_risk(4, 900, "a", 20) and injuries.at_risk(9, 900, "a", 20)
    assert not injuries.at_risk(4, 120, "a", 12)          # barely plays: not a real worry

def test_manager_tenure_counts_days_and_matches_since_the_change(tmp_path, monkeypatch):
    L, df = build_L(synth()); team = "A"; first = L[L.team == team].date.min()
    pd.DataFrame(dict(team=[team, team], manager=["Old", "New"], start=[first - pd.Timedelta(days=100), first + pd.Timedelta(days=60)], end=["", ""])).to_csv(tmp_path / "managers.csv", index=False)
    monkeypatch.setattr(features, "DATA", tmp_path); L = features.add_managers(L); a = L[L.team == team].reset_index(drop=True)
    assert a.mgr_days.iloc[0] == 100                       # day 0 of our data, 100 days into the old spell
    new = a[a.date >= first + pd.Timedelta(days=60)]; assert new.mgr_n.iloc[0] == 0 and new.mgr_n.iloc[1] == 1   # first match in charge, then the second

def test_europe_congestion_counts_upcoming_and_past_european_games(tmp_path, monkeypatch):
    L, df = build_L(synth()); team = "A"; t = L[L.team == team].reset_index(drop=True); d0 = t.date.iloc[10]
    pd.DataFrame(dict(team=[team, team], date=[d0 + pd.Timedelta(days=3), d0 - pd.Timedelta(days=2)], comp=["champions-league"] * 2, away=[0, 1])).to_csv(tmp_path / "europe.csv", index=False)
    monkeypatch.setattr(features, "DATA", tmp_path); L = features.add_europe(L); r = L[(L.team == team) & (L.date == d0)].iloc[0]
    assert r.eu_next4 == 1 and r.eu_last3 == 1 and r.eu_away_last3 == 1 and r.games_7d_all >= 1

def test_streaks_and_style_features_never_see_their_own_result():
    df = synth(); k = 150
    alt = df.copy(); alt.loc[k, ["FTHG", "FTAG", "HS", "HST"]] = [9, 0, 40, 20]
    cols = ["unbeaten", "winless", "bogey", "h2h_last_gd", "vs_lowblock", "park_gap", "opp_park_10"]
    a, b = (features.add_style(build_L(x)[0]) for x in (df, alt))
    pd.testing.assert_frame_equal(a[a.mid <= k].sort_values(["mid", "team"])[cols].reset_index(drop=True), b[b.mid <= k].sort_values(["mid", "team"])[cols].reset_index(drop=True))
    one = a[a.team == "A"].sort_values("date"); pts = one.pts.values; run = 0
    for i, v in enumerate(one.unbeaten.values):             # recompute the unbeaten run by hand from the earlier results
        assert v == run; run = run + 1 if pts[i] >= 1 else 0
