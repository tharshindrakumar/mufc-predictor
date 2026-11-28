"""Player layer: shrinkage towards the position average, and the assumed lineup."""
import players

PRI = {p: dict(xg=0.2, xa=0.1, y=0.15, r=0.005) for p in (1, 2, 3, 4)}; PRI[1] = dict(xg=0.0, xa=0.0, y=0.05, r=0.001)   # keepers do not score

def test_rates_shrink_towards_the_position_average():
    assert abs(players.rate(None, PRI[3], "xg") - 0.2) < 1e-9                       # no data: the prior
    few = players.rate(dict(min=90, xg=2.0, xa=0, y=0, r=0), PRI[3], "xg"); many = players.rate(dict(min=2700, xg=27.0, xa=0, y=0, r=0), PRI[3], "xg")
    assert 0.2 < few < many < 0.9                                                  # 90 minutes of 2 xG is barely trusted; 2700 minutes of 27 xG (0.9 a game) is, almost

def test_lineup_replaces_unavailable_starters_like_for_like_and_adds_subs():
    pool = {i: dict(team="T", name=f"p{i}", pos=(1 if i == 1 else 2 if i < 6 else 3 if i < 10 else 4), status="a", chance=None) for i in range(1, 18)}
    pool[3]["status"] = "i"                                                         # a defender is injured
    cum = {i: dict(min=1000 - 10 * i, xg=1.0, xa=0.5, g=1, a=1, y=1, r=0) for i in pool}
    sq = players.squad("T", pool, cum, PRI, [f"p{i}" for i in range(1, 12)])
    starters = [p for p in sq if p["role"] == "start"]
    assert len(starters) == 11 and "p3" not in [p["name"] for p in sq]               # injured player out, still eleven
    pool2 = {**pool, 18: dict(team="T", name="spare", pos=2, status="a", chance=None)}   # with a spare defender, the swap is like for like
    sq2 = players.squad("T", pool2, {**cum, 18: dict(min=900, xg=0.5, xa=0.2, g=0, a=0, y=0, r=0)}, PRI, [f"p{i}" for i in range(1, 12)])
    assert sum(p["pos"] == "DEF" and p["role"] == "start" for p in sq2) == 4
    assert sum(p["role"] == "sub" for p in sq) == 5 and all(p["w"] > 0 for p in sq)
    cum[1] = dict(min=1000, xg=0.0, xa=0.0, g=0, a=0, y=0, r=0); sqk = players.squad("T", pool, cum, PRI, [f"p{i}" for i in range(1, 12)])
    assert next(p for p in sqk if p["pos"] == "GK")["w"] < min(p["w"] for p in sqk if p["pos"] != "GK" and p["role"] == "start")   # keepers almost never score
