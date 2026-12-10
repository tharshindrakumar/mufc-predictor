"""H3 (proxy): points per game when trailing at half-time, United vs the league. Goal minutes carry no side, so 'conceded first' is not measurable."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DATA, TEAM

NOW, BASE = 2026, range(2022, 2026)   # matches.csv Season = start year; baseline is the four full seasons before the current one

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
    return dict(games=len(t), ppg=round(t.pts.mean(), 2) if len(t) else None, not_lost=int((t.pts > 0).sum()))

def h3(g, team=TEAM):
    u, lg = trailing(g, [NOW], team), trailing(g, BASE)
    gap = None if u["ppg"] is None else round(u["ppg"] - lg["ppg"], 2)
    return dict(united_now=u, united_2022_25=trailing(g, BASE, team), league_2022_25=lg, gap=gap,
                supported=None if gap is None else bool(gap < -0.5))

if __name__ == "__main__":
    print(h3(team_games(pd.read_csv(DATA / "matches.csv"))))
