"""H4: did xG difference per game move after the manager change? Split the current season at the latest manager start in config."""
import sys
from pathlib import Path
import pandas as pd
from scipy.stats import ttest_ind
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import MU_MANAGERS, ROOT, TEAM

MIN_GAMES = 3   # below this per side there is too little to estimate a spread, so the verdict is "inconclusive"
ALPHA = 0.05    # two-sided level for Welch's t-test

def xg_diff(x, team=TEAM):
    """One row per played game: kickoff date and the team's xG minus xG against."""
    g = x[((x.home == team) | (x.away == team)) & x.home_goals.notna()]
    d = (g.home_xg - g.away_xg).where(g.home == team, g.away_xg - g.home_xg)
    return pd.DataFrame(dict(date=pd.to_datetime(g.kickoff, utc=True).dt.tz_localize(None).dt.normalize(), xgd=d.values))

def pooled_sd(b, a):
    """Game-to-game sd within each period, pooled. Using the sd of all games together would count the shift itself as noise."""
    nb, na = len(b), len(a)
    return (((nb - 1) * b.var() + (na - 1) * a.var()) / (nb + na - 2)) ** 0.5

def split(g, cutoff):
    """Before/after the cutoff date: games, mean xG diff, sd, the pooled within-period sd, Welch's t-test and a verdict.
    Games on the cutoff day count as after. The pre-written rule (HYPOTHESES.md) is a shift larger than the game-to-game sd;
    the Welch p-value is reported beside it so a shift is only called real if it is also unlikely to be noise."""
    b, a = g[g.date < pd.Timestamp(cutoff)].xgd, g[g.date >= pd.Timestamp(cutoff)].xgd
    s = lambda v: dict(games=len(v), mean=round(float(v.mean()), 2) if len(v) else None, sd=round(float(v.std()), 2) if len(v) > 1 else None)
    out = dict(cutoff=str(cutoff), before=s(b), after=s(a))
    if min(len(b), len(a)) < MIN_GAMES:
        out["verdict"] = "inconclusive: too few games on one side"
        return out
    shift, sd = a.mean() - b.mean(), pooled_sd(b, a)
    p = ttest_ind(a, b, equal_var=False).pvalue
    out.update(shift=round(float(shift), 2), pooled_sd=round(float(sd), 2), welch_p=round(float(p), 3))
    out["verdict"] = "shift larger than game-to-game sd and unlikely to be noise" if abs(shift) > sd and p < ALPHA else \
        "shift within game-to-game noise"
    return out

if __name__ == "__main__":
    g = xg_diff(pd.read_csv(ROOT / "tracking" / "fpl_xg.csv"))
    print(g.assign(xgd=g.xgd.round(2)).to_string(index=False)); print(split(g, MU_MANAGERS[-1][0]))
