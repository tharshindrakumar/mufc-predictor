"""Which niche variables explain MU results BEYOND what the bookmakers already price in?
Residual = actual points - bookmaker-expected points. Tests each variable (Spearman for numeric, Welch t for flags)."""
import numpy as np, pandas as pd
from scipy import stats
import features
from config import *

def main():
    df = features.build()
    d = df[df.played & df.p_h.notna()].copy()
    ex = lambda p: 3 * p[0] + p[1]
    mu = d[d.mu == 1].copy()
    pw = np.where(mu.mu_home == 1, mu.p_h, mu.p_a)
    mu["resid"] = np.where(mu.FTHG == mu.FTAG, 1, np.where((mu.FTHG > mu.FTAG) == (mu.mu_home == 1), 3, 0)) - (3 * pw + mu.p_d)
    mu["gta_window"] = (mu.game_w > 0).astype(int)
    mu["evening_ko"] = (mu.hour >= 17).astype(int)
    mu["short_rest"] = (np.where(mu.mu_home == 1, mu.h_rest, mu.a_rest) <= 3).astype(int)
    mu["new_manager_60d"] = (mu.mu_mgr_days <= 60).astype(int)
    mu["rainy"] = (mu.rain >= 2).astype(int); mu["windy"] = (mu.wind >= 40).astype(int); mu["cold"] = (mu.temp <= 4).astype(int)
    mu["home"] = mu.mu_home
    mu["mu_games_14d"] = np.where(mu.mu_home == 1, mu.h_games_14d, mu.a_games_14d)
    flags = ["gta_window", "evening_ko", "short_rest", "new_manager_60d", "mu_interim", "rainy", "windy", "cold", "xmas", "home"]
    nums = ["game_w", "mu_mgr_days", "temp", "rain", "wind", "hour", "dow", "month", "mu_games_14d", "ref_homewin", "ref_cards", "d_elo"]
    rows = []
    for f in flags:
        x = mu[mu[f].notna()]; a, b = x.resid[x[f] == 1], x.resid[x[f] == 0]
        if len(a) > 5 and len(b) > 5:
            rows.append((f, "flag", len(a), a.mean() - b.mean(), stats.ttest_ind(a, b, equal_var=False).pvalue))
    for f in nums:
        x = mu[[f, "resid"]].dropna()
        if len(x) > 30 and x[f].nunique() > 2:
            r, p = stats.spearmanr(x[f], x.resid); rows.append((f, "corr", len(x), r, p))
    R = pd.DataFrame(rows, columns=["variable", "kind", "n_treated/n", "effect(pts or rho)", "p"]).sort_values("p")
    R["p_bonferroni"] = (R.p * len(R)).clip(upper=1)
    txt = (f"MU matches with odds: {len(mu)}; mean residual {mu.resid.mean():+.3f} pts/game\n"
           "effect = mean points-vs-market difference when flag=1 (or Spearman rho for numeric vars)\n"
           f"{len(R)} tests run: expect ~{0.05 * len(R):.1f} 'significant' at p<0.05 by pure chance. Trust p_bonferroni.\n\n"
           + R.round(4).to_string(index=False))
    print(txt); (REPORTS / "niche_variable_tests.txt").write_text(txt)

if __name__ == "__main__":
    main()
