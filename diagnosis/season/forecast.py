"""Daily job step: freeze today's season forecast (every club's bottom-three probability) into tracking/season_forecast.csv.
Append-only: one block per last-played date, so a forecast is never rewritten after the fact."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import ROOT, TEAM
from diagnosis.season import season_sim as ss

LOG = ROOT / "tracking" / "season_forecast.csv"

def main(n=20000):
    m = ss.load_matches(); season = m[m.Season == m.Season.max()]; asof = season[season.played].Date.max().date().isoformat()
    old = pd.read_csv(LOG) if LOG.exists() else pd.DataFrame()
    if len(old) and asof in set(old["asof"]): return f"season forecast: {asof} already logged"
    sm, _, tab = ss.fit_and_simulate(m, season, n=n, seed=0)
    rows = sm[["p_bottom", "mean_place"]].round(4).join(tab[["pts"]]).reset_index(names="team")
    rows.insert(0, "logged", pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")); rows.insert(0, "asof", asof)
    pd.concat([old, rows]).to_csv(LOG, index=False)
    u = rows[rows.team == TEAM].iloc[0]
    return f"season forecast {asof}: {TEAM} {u.p_bottom:.0%} to go down, mean place {u.mean_place:.1f}"

if __name__ == "__main__":
    print(main())
