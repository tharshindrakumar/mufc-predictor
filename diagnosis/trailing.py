"""H3 (proxy): points per game when trailing at half-time, United vs the league. Goal minutes carry no side, so 'conceded first' is not measurable."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DATA, TEAM

NOW, BASE = 2026, range(2022, 2026)   # matches.csv Season = start year; baseline is the four full seasons 2022-23 to 2025-26
GAP = 0.5        # pre-written rule: United's points per game when trailing is more than 0.5 below the league's
NOISE_SE = 2     # a sample can only settle the 0.5 rule if 2 standard errors of United's points per game are under 0.5

def team_games(m):
    """One row per team per played match: season, team, half-time goal diff and points, from that team's side."""
    m = m[m.HTHG.notna() & m.FTHG.notna()]
    h = pd.DataFrame(dict(season=m.Season, team=m.HomeTeam, ht=m.HTHG - m.HTAG, ft=m.FTHG - m.FTAG))
    a = pd.DataFrame(dict(season=m.Season, team=m.AwayTeam, ht=m.HTAG - m.HTHG, ft=m.FTAG - m.FTHG))
    g = pd.concat([h, a]); g["pts"] = 3 * (g.ft > 0) + (g.ft == 0)
    return g

def trailing(g, seasons, team=None):
    """Games, points per game and how many were won or drawn, when behind at half-time."""
    t = g[g.season.isin(seasons) & (g.ht < 0)]
    if team: t = t[t.team == team]
    return dict(games=len(t), ppg=round(float(t.pts.mean()), 2) if len(t) else None, not_lost=int((t.pts > 0).sum()),
                sd=round(float(t.pts.std()), 2) if len(t) > 1 else None)

def h3(g, team=TEAM):
    """United now vs the league in 2022-26. The standard error of United's points per game uses the league's
    game-to-game sd (United's own few games give a poor sd). If 2 standard errors exceed the 0.5 gap the rule
    looks for, the sample is too small to tell either way, so the verdict is "inconclusive" (supported=None)."""
    u, lg = trailing(g, [NOW], team), trailing(g, BASE)
    gap = None if u["ppg"] is None else round(u["ppg"] - lg["ppg"], 2)
    se = None if not u["games"] or lg["sd"] is None else round(lg["sd"] / u["games"] ** 0.5, 2)
    if gap is None or se is None or NOISE_SE * se > GAP:
        verdict, supported = "inconclusive", None
    else:
        supported = bool(gap < -GAP); verdict = "supported" if supported else "not supported"
    return dict(united_now=u, united_2022_26=trailing(g, BASE, team), league_2022_26=lg, gap=gap, se=se,
                verdict=verdict, supported=supported)

if __name__ == "__main__":
    print(h3(team_games(pd.read_csv(DATA / "matches.csv"))))
