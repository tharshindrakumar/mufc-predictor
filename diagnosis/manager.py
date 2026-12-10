"""H4: did xG difference per game move after the manager change? Split the current season at the latest manager start in config."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import MU_MANAGERS, ROOT, TEAM

MIN_GAMES = 3   # shortcut: below this per side a before/after gap says nothing; raise it if you want a real test

def xg_diff(x, team=TEAM):
    """One row per played game: kickoff date and the team's xG minus xG against."""
    g = x[((x.home == team) | (x.away == team)) & x.home_goals.notna()]
    d = (g.home_xg - g.away_xg).where(g.home == team, g.away_xg - g.home_xg)
    return pd.DataFrame(dict(date=pd.to_datetime(g.kickoff, utc=True).dt.tz_localize(None).dt.normalize(), xgd=d.values))

def split(g, cutoff):
    """Before/after the cutoff date: games, mean xG diff, sd, and a verdict. Games on the cutoff day count as after."""
    b, a = g[g.date < pd.Timestamp(cutoff)].xgd, g[g.date >= pd.Timestamp(cutoff)].xgd
    s = lambda v: dict(games=len(v), mean=round(v.mean(), 2) if len(v) else None, sd=round(v.std(), 2) if len(v) > 1 else None)
    out = dict(cutoff=str(cutoff), before=s(b), after=s(a))
    out["verdict"] = "inconclusive: too few games on one side" if min(len(b), len(a)) < MIN_GAMES else \
        ("shift larger than game-to-game sd" if abs(a.mean() - b.mean()) > g.xgd.std() else "shift within game-to-game noise")
    return out

if __name__ == "__main__":
    g = xg_diff(pd.read_csv(ROOT / "tracking" / "fpl_xg.csv"))
    print(g.round(2).to_string(index=False)); print(split(g, MU_MANAGERS[-1][0]))
