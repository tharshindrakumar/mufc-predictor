import pytest
import numpy as np, pandas as pd
from diagnosis.season import season_sim as ss

def model(teams, att=None):
    n = len(teams); att = np.zeros(n) if att is None else np.array(att, float)
    return dict(ix={t: i for i, t in enumerate(teams)}, att=att, dfn=np.zeros(n), home=0.25, mu=0.2, rho=-0.05)

def season(rows):
    return pd.DataFrame([dict(HomeTeam=h, AwayTeam=a, FTHG=hg, FTAG=ag, played=hg is not None) for h, a, hg, ag in rows])

TEAMS = list("ABCDEF")

def test_remaining_and_table_on_a_tiny_season():
    s = season([("A", "B", 2, 0), ("B", "A", 1, 1), ("C", "A", None, None)])   # C appears only in an unplayed fixture
    assert ("A", "B") not in ss.remaining(s) and ("B", "C") in ss.remaining(s)
    t = ss.table(s); assert (t.loc["A", "pts"], t.loc["A", "gd"], t.loc["B", "pts"]) == (4, 2, 1)

def test_bottom_probabilities_sum_to_n_down_and_strength_matters():
    rows = [(h, a, None, None) for h in TEAMS for a in TEAMS if h != a]
    s = season(rows); tab = ss.table(s)
    pos, teams = ss.simulate(model(TEAMS, att=[0.8, 0, 0, 0, 0, -0.8]), tab, ss.remaining(s), n=4000, seed=1)
    sm = ss.summary(pos, teams, n_down=2)
    assert abs(sm.p_bottom.sum() - 2) < 1e-9                       # exactly two go down in every simulation
    assert sm.loc["F", "p_bottom"] > sm.loc["A", "p_bottom"] + 0.3

def test_finished_season_is_deterministic():
    rows = [("A", "B", 3, 0), ("B", "A", 0, 1), ("A", "C", 1, 0), ("C", "A", 0, 2), ("B", "C", 1, 0), ("C", "B", 0, 0)]
    s = season(rows); pos, teams = ss.simulate(model(list("ABC")), ss.table(s), ss.remaining(s), n=50)
    assert (pos[:, teams.index("A")] == 1).all() and (pos[:, teams.index("C")] == 3).all()

def test_checkpoint_and_final_bottom():
    from diagnosis.season import backtest as bt
    d = pd.date_range("2020-01-01", periods=6)
    s = pd.DataFrame(dict(Date=d, HomeTeam=list("ABCABC"), AwayTeam=list("BCABCA"), FTHG=[1, 0, 2, 1, 0, 3], FTAG=[0, 0, 1, 1, 2, 0]))
    s["played"] = True
    assert bt.checkpoint(s, games=2) == d[2]                        # B reaches 2 games on day 2, A and C on day 3 (index 2)
    assert bt.final_bottom(s, n_down=1) == {"B"}                      # B ends on 2 points, A on 4, C on 10


def test_history_relegations_returns_and_censoring():
    from diagnosis.season import history as h
    mem = {2000: set("ABCD"), 2001: set("ABCE"), 2002: set("ABCD"), 2003: set("ABCE"), 2004: set("ABCE")}   # D down after 2000, back 2002; E up and fine
    rel = h.relegations(mem)
    assert [(r.season, r.club, r.back) for r in rel.itertuples() if r.club == "D"][0] == (2000, "D", 2002)
    assert rel[(rel.club == "C") & (rel.season == 2001)].back.isna().all()                   # C went down after 2001 and never came back
    rr = h.return_rates(rel, last=2004, ks=(1,)); assert rr.n[0] > 0 and 0 <= rr.rate[0] <= 1
    lo, hi = h.wilson(5, 10); assert lo < 0.5 < hi

def test_forecast_logs_once_per_date(tmp_path, monkeypatch):
    from config import DATA
    if not (DATA / "matches.csv").exists(): pytest.skip("needs data/matches.csv (downloaded by run.py, not in the repo)")
    from diagnosis.season import forecast as fc
    monkeypatch.setattr(fc, "LOG", tmp_path / "f.csv")
    first = fc.main(n=300); second = fc.main(n=300)
    assert "to go down" in first and "already logged" in second
    assert len(pd.read_csv(tmp_path / "f.csv")) == 20                   # one row per club, not rewritten
