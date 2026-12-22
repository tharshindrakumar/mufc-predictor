"""Offline tests on synthetic data: the point is to guard against look-ahead leakage and broken maths."""
import numpy as np, pandas as pd
import dc, features
from predict import fit_weights

TEAMS = list("ABCDEF")

def synth(n=240, seed=0, strong="A"):
    rng = np.random.default_rng(seed); rows = []
    for i in range(n):
        h, a = rng.choice(TEAMS, 2, replace=False)
        lh = 1.2 + (0.8 if h == strong else 0); la = 1.0 + (0.8 if a == strong else 0)
        hg, ag = rng.poisson(lh), rng.poisson(la)
        rows.append(dict(Date=pd.Timestamp("2022-08-01") + pd.Timedelta(days=i), Season=2022 + (i >= 190), HomeTeam=h, AwayTeam=a,
                         FTHG=hg, FTAG=ag, HTHG=min(hg, 1), HTAG=min(ag, 1), HS=rng.integers(5, 20), AS=rng.integers(5, 20),
                         HST=rng.integers(1, 8), AST=rng.integers(1, 8), HC=3, AC=3, HF=10, AF=10, HY=1, AY=1, HR=0, AR=0, played=True))
    return pd.DataFrame(rows)

def build_L(df):
    df, _ = features.add_elo(df.copy()); features.add_pi(df)
    return features.team_features(features.long_table(df)), df

def test_no_lookahead_in_team_features():
    df = synth(); k = 150
    alt = df.copy(); alt.loc[k, ["FTHG", "FTAG", "HS", "HST"]] = [9, 0, 40, 20]       # rewrite match k's outcome
    L1, d1 = build_L(df); L2, d2 = build_L(alt)
    cols = [c for c in L1 if c not in features.RAW]
    a = L1[L1.mid <= k].sort_values(["mid", "team"])[cols].reset_index(drop=True)
    b = L2[L2.mid <= k].sort_values(["mid", "team"])[cols].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)                                   # features of match k itself must not see its result
    assert (d1.loc[:k, ["h_elo", "a_elo", "h_pi", "a_pi"]].values == d2.loc[:k, ["h_elo", "a_elo", "h_pi", "a_pi"]].values).all()
    assert not np.allclose(d1.loc[k + 1:, "h_elo"], d2.loc[k + 1:, "h_elo"])   # ...but later matches do (sanity: test has teeth)

def test_shin_devig():
    p = features.shin([2.0, 3.5, 4.0]); prop = (1 / np.array([2.0, 3.5, 4.0])); prop /= prop.sum()
    assert abs(p.sum() - 1) < 1e-9 and p[0] > prop[0]                     # Shin shifts mass to the favourite

def test_dixon_coles_recovers_strong_team_and_probs_sum_to_one():
    df = synth(n=1200, seed=1); df["Date"] = pd.Timestamp("2020-01-01") + pd.to_timedelta(np.arange(len(df)) // 2, "D")
    m = dc.fit(df, df.Date.max() + pd.Timedelta(days=1))
    strength = {t: m["att"][i] - m["dfn"][i] for t, i in m["ix"].items()}
    assert max(strength, key=strength.get) == "A"
    p, lh, la = dc.probs(m, np.array(["A", "B"]), np.array(["B", "A"]))
    assert np.allclose(p.sum(1), 1) and p[0, 0] > p[1, 0]                 # A at home beats B more often than B at home v A

def test_fit_weights_prefers_the_better_model():
    y = np.array([0, 1, 2] * 100); good = np.eye(3)[y] * 0.8 + 0.1; bad = np.full((300, 3), 1 / 3)
    w = fit_weights([good, bad], y)
    assert w[0] > 0.9 and abs(w.sum() - 1) < 1e-9

def test_tracker_settles_and_scores_against_market():
    import track
    log = pd.DataFrame(dict(logged_at="x", match_date=pd.to_datetime(["2026-11-28", "2026-11-29"]), home=["A", "C"], away=["B", "D"],
                            p_h=[.6, .2], p_d=[.2, .3], p_a=[.2, .5]))
    m = pd.DataFrame(dict(Date=pd.to_datetime(["2026-11-28", "2026-11-29"]), HomeTeam=["A", "C"], AwayTeam=["B", "D"], FTHG=[2, 0], FTAG=[0, 1],
                          PSH=[1.8, 3.0], PSD=[3.6, 3.4], PSA=[4.8, 2.4], B365H=np.nan, B365D=np.nan, B365A=np.nan))
    S = track.settle(log, m)
    assert list(S.y) == [0, 2] and np.isclose(S.ll_model.iloc[0], -np.log(.6)) and np.isclose(S[["m_h", "m_d", "m_a"]].sum(axis=1), 1).all()
    assert "current season" in track.summarise(S) and "historical" in track.summarise(track.settle(log.assign(match_date=log.match_date - pd.DateOffset(years=2)), m.assign(Date=m.Date - pd.DateOffset(years=2))))
    assert "model" in track.summarise(S) and "No settled" in track.summarise(S.iloc[:0], pending=3)


def test_simtrack_compare_and_summary():
    import pandas as pd, simtrack
    pred = dict(goals=[2, 1], events=[dict(min=30, side=0, type="goal", player="A", assist="B"), dict(min=60, side=0, type="goal", player="A", assist="B"), dict(min=48, side=1, type="goal", player="W", assist=None),
                                      dict(min=40, side=0, type="yellow", player="C"), dict(min=50, side=1, type="yellow", player="D")])
    row = pd.Series(dict(home_goals=2, away_goals=1, home_scorers="A:1;X:1", away_scorers="Z:1", home_assisters="B:1", away_assisters="", home_yellows="C:1", away_yellows="", home_reds="", away_reds="E:1")).rename(lambda k: k)
    r = simtrack.compare(pred, type("R", (), row.to_dict())())
    assert r["exact"] and r["result"] and r["gd"]
    assert r["goals"] == dict(named=2, hit=1, actual=3, caught=1)     # named A and W; only A scored (X and Z were not named)
    assert r["assists"]["named"] == 1 and r["assists"]["hit"] == 1
    assert r["yellow"]["hit"] == 1 and r["red"] == dict(named=0, hit=0, actual=1, caught=0)
    s = simtrack.summarise([dict(home="H", away="A", gw=1, **r)], pending=3)
    assert s["n"] == 1 and s["pending"] == 3 and s["noRedRight"] == 0 and s["goals"]["hit"] == 1


def test_impact_ols_recovers_known_effects():
    import numpy as np, impact
    r = np.random.default_rng(0); x = r.normal(size=4000); z = r.normal(size=4000); y = 1 + 2 * x - 0.5 * z + r.normal(size=4000)
    b, se, p = impact.ols(y, np.column_stack([np.ones(4000), x, z]))
    assert abs(b[1] - 2) < 0.1 and abs(b[2] + 0.5) < 0.1 and p[2] < 0.001 and se[1] > 0


def test_simtrack_goal_difference_is_right_without_an_exact_score():
    import pandas as pd, simtrack
    row = type("R", (), dict(home_goals=3, away_goals=1, away_scorers="", home_scorers="", home_assisters="", away_assisters="", home_yellows="", away_yellows="", home_reds="", away_reds=""))()
    r = simtrack.compare(dict(goals=[2, 0], events=[]), row)
    assert r["gd"] and not r["exact"] and r["result"]
    assert not simtrack.compare(dict(goals=[1, 0], events=[]), row)["gd"]


def test_simtrack_ignores_blank_frozen_scores(tmp_path, monkeypatch):
    import simtrack
    log = tmp_path / "sim.jsonl"; log.write_text('{"gw":1,"home":"A","away":"B","goals":[null,null],"events":[]}\n')
    xg = tmp_path / "xg.csv"; xg.write_text("gw,home,away,home_xg,home_scorers\n1,A,B,1.0,\n")
    monkeypatch.setattr(simtrack, "LOG", log); monkeypatch.setattr(simtrack, "XG", xg)
    assert simtrack.settle() == []


def test_run_goes_red_only_for_real_failures():
    import run
    ok = ["[minutes skipped: Timeout]", "[tracker] logged 0 new predictions\n# 2026/27", "publish: pushed", "publish: nothing new"]
    bad = ["[tracker failed: boom]", "[dashboard failed: boom]", "[season forecast failed: x]", "publish: push failed: x", "publish: ABORTED, the API key appears",
           "[tracker] logged 0 (logging failed: x) new predictions"]
    assert run.failures(ok) == [] and len(run.failures(ok + bad)) == len(bad)
