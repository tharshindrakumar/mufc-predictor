"""H2: is the decline attack or defence? Team xG for/against per game, United vs the league, current season vs 2022-26 (the four seasons 2022-23 to 2025-26)."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DATA, ROOT

HIST = ["2022-23", "2023-24", "2024-25", "2025-26"]   # FPL history has team xG from 2022-23 only
UNITED = {"hist": "Man Utd", "now": "Man United"}      # the two feeds spell the club differently
NOISE_SE = 2   # the xGA rise must be at least this many standard errors of this season's mean xGA (about a 95% bar)

def long_hist(d):
    """FPL player rows -> one row per team per fixture: xg (sum of player xG), goals for/against, xga (the opponent's xg)."""
    t = d.groupby(["fixture", "team"]).agg(xg=("expected_goals", "sum"), home=("was_home", "first"),
                                            hs=("team_h_score", "first"), as_=("team_a_score", "first")).reset_index()
    t["gf"] = t.hs.where(t.home, t.as_); t["ga"] = t.as_.where(t.home, t.hs)
    t = t.merge(t[["fixture", "team", "xg"]].rename(columns={"team": "opp", "xg": "xga"}), on="fixture")
    return t[t.team != t.opp][["team", "xg", "xga", "gf", "ga"]]

def long_now(x):
    """fpl_xg.csv (one row per match) -> the same long layout; unplayed matches dropped."""
    x = x[x.home_goals.notna()]
    h = x.rename(columns={"home": "team", "home_xg": "xg", "away_xg": "xga", "home_goals": "gf", "away_goals": "ga"})
    a = x.rename(columns={"away": "team", "away_xg": "xg", "home_xg": "xga", "away_goals": "gf", "home_goals": "ga"})
    cols = ["team", "xg", "xga", "gf", "ga"]
    return pd.concat([h[cols], a[cols]])

def season_table(t, club):
    """Per-game means for every team, with league rank (1 = best) for attack and defence, then the club's row.
    xga_sd is the game-to-game sd of xG against, used to judge whether a change is bigger than noise.
    Ties share the better rank (1, 2, 2, 4), rather than an average like 2.5 that would then be cut down to 2."""
    g = t.groupby("team").agg(games=("xg", "size"), xg=("xg", "mean"), xga=("xga", "mean"), xga_sd=("xga", "std"),
                              gf=("gf", "mean"), ga=("ga", "mean"))
    g["att_rank"] = g.xg.rank(ascending=False, method="min").astype(int); g["def_rank"] = g.xga.rank(method="min").astype(int)
    return g.loc[club].round(2)

def h2(rows):
    """rows: {season: club row}. Compare the latest season with the mean of the earlier ones.
    Mainly defensive needs both:
      1. the xGA rise is more than twice any xG fall (the pre-written rule in HYPOTHESES.md), and
      2. the xGA rise is real: at least NOISE_SE standard errors of this season's mean xGA (xga_sd / sqrt(games)).
    Without 2, any tiny xGA rise would count whenever attack held up, since twice a zero fall is zero.
    The baseline's own error is left out: it averages four full seasons, so it is much smaller than this season's."""
    seasons = list(rows); now = rows[seasons[-1]]; prev = pd.DataFrame([rows[s] for s in seasons[:-1]]).mean()
    d_att, d_def = now.xg - prev.xg, now.xga - prev.xga     # d_att < 0 = attack worse; d_def > 0 = defence worse
    se = now.xga_sd / now.games ** 0.5
    return dict(xg_change=round(float(d_att), 2), xga_change=round(float(d_def), 2), xga_se=round(float(se), 2),
                mainly_defensive=bool(d_def > 2 * max(-d_att, 0) and d_def >= NOISE_SE * se))

if __name__ == "__main__":
    rows = {s: season_table(long_hist(pd.read_csv(DATA / "fpl_hist" / f"{s}.csv")), UNITED["hist"]) for s in HIST}
    rows["2026-27 (so far)"] = season_table(long_now(pd.read_csv(ROOT / "tracking" / "fpl_xg.csv")), UNITED["now"])
    print(pd.DataFrame(rows).T.to_string()); print(h2(rows))
