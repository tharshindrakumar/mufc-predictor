"""How often do relegated Premier League clubs come back, and how fast? Uses E0 membership per season, 1993/94 to now."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import DATA

OLD = DATA / "matches_1993_2009.csv"; KS = (1, 2, 3, 5, 10)

def fetch_old():
    """E0 results for 1993/94-2009/10 from football-data.co.uk (the repo's own source), cached in data/ (gitignored)."""
    if OLD.exists(): return pd.read_csv(OLD)
    import fetch
    fr = []
    for s in range(1993, 2010):
        df = fetch.get_csv(f"https://www.football-data.co.uk/mmz4281/{s % 100:02d}{(s + 1) % 100:02d}/E0.csv")
        if df is None: raise RuntimeError(f"no E0 file for {s}")
        df["Season"] = s; fr.append(df[["Season", "HomeTeam", "AwayTeam"]])
    d = pd.concat(fr); d.to_csv(OLD, index=False); return d

def membership(m):
    """{season: set of clubs that played in the Premier League that season}."""
    return {s: set(g.HomeTeam) | set(g.AwayTeam) for s, g in m.groupby("Season")}

def relegations(mem):
    """One row per relegation: the season it happened after, the club, and the first later season it was back (NaN = not yet)."""
    rows, last = [], max(mem)
    for s in sorted(mem):
        if s == last: continue
        for t in sorted(mem[s] - mem[s + 1]):
            back = next((u for u in range(s + 2, last + 1) if t in mem[u]), np.nan)
            rows.append(dict(season=s, club=t, back=back))
    return pd.DataFrame(rows)

def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)

def return_rates(rel, last, ks=KS):
    """P(back after at most k seasons in the second tier), using only relegations with a full k+1 seasons of follow-up."""
    out = []
    for k in ks:
        r = rel[rel.season + k + 1 <= last]; back = int((r.back <= r.season + k + 1).sum()); lo, hi = wilson(back, len(r))
        out.append(dict(k=k, n=len(r), back=back, rate=back / len(r) if len(r) else np.nan, lo=lo, hi=hi))
    return pd.DataFrame(out)

if __name__ == "__main__":
    m = pd.read_csv(DATA / "matches.csv"); mem = membership(pd.concat([fetch_old(), m[["Season", "HomeTeam", "AwayTeam"]]]))
    rel = relegations(mem); print(len(rel), "relegations,", f"{min(mem)}-{max(mem)}", "| clubs per season:", sorted({len(v) for v in mem.values()}))
    print(return_rates(rel, max(mem)).round(3).to_string(index=False))
    print(rel[rel.back.isna() & (rel.season <= 2015)].to_string(index=False))
