"""Which niche variables explain results BEYOND what the bookmakers already price in?
Residual = actual points - bookmaker-expected points. Run league-wide (home-team view, ~6k matches) and for Man United alone.
Tests each variable (Spearman for numeric, Welch t for flags) with Bonferroni correction."""
import numpy as np, pandas as pd
from scipy import stats
import features
from config import *

def run_tests(x, flags, nums, label):
    rows = []
    for f in flags:
        d = x[x[f].notna()]; a, b = d.resid[d[f] == 1], d.resid[d[f] == 0]
        if len(a) > 5 and len(b) > 5: rows.append((f, "flag", len(a), a.mean() - b.mean(), stats.ttest_ind(a, b, equal_var=False).pvalue))
    for f in nums:
        d = x[[f, "resid"]].dropna()
        if len(d) > 30 and d[f].nunique() > 2:
            r, p = stats.spearmanr(d[f], d.resid); rows.append((f, "corr", len(d), r, p))
    R = pd.DataFrame(rows, columns=["variable", "kind", "n_flagged/n", "effect(pts or rho)", "p"]).sort_values("p")
    R["p_bonferroni"] = (R.p * len(R)).clip(upper=1)
    run_tests.last = R
    return (f"## {label}: {len(x)} matches with odds, mean residual {x.resid.mean():+.3f} pts/game\n"
            f"{len(R)} tests: expect ~{0.05 * len(R):.1f} 'significant' at p<0.05 by chance; trust p_bonferroni.\n" + R.round(4).to_string(index=False))

def main():
    d = features.build(); d = d[d.played & d.p_h.notna()].copy()
    d["resid"] = np.where(d.FTHG > d.FTAG, 3, np.where(d.FTHG == d.FTAG, 1, 0)) - (3 * d.p_h + d.p_d)   # home-team view
    d["game_window"] = (d.game_w > 0).astype(int); d["evening_ko"] = (d.hour >= 17).astype(int)
    d["home_short_rest"] = (d.h_rest <= 3).astype(int); d["away_short_rest"] = (d.a_rest <= 3).astype(int)
    d["rainy"] = (d.rain >= 2).astype(int); d["windy"] = (d.wind >= 40).astype(int); d["cold"] = (d.temp <= 4).astype(int)
    d["d_rest"] = d.h_rest - d.a_rest; d["d_games_14d"] = d.h_games_14d - d.a_games_14d
    lf = ["game_window", "evening_ko", "home_short_rest", "away_short_rest", "rainy", "windy", "cold", "xmas", "derby"]
    ln = ["game_w", "temp", "rain", "wind", "hour", "dow", "month", "d_rest", "d_games_14d", "travel_km", "ref_homewin", "ref_cards"]
    txt = ["# Niche-variable tests vs bookmaker expectation\n", run_tests(d, lf, ln, "LEAGUE-WIDE (home team's points vs market)")]
    league_R = run_tests.last
    mu = d[d.mu == 1].copy()
    pw = np.where(mu.mu_home == 1, mu.p_h, mu.p_a)
    mu["resid"] = np.where(mu.FTHG == mu.FTAG, 1, np.where((mu.FTHG > mu.FTAG) == (mu.mu_home == 1), 3, 0)) - (3 * pw + mu.p_d)
    mu["new_manager_60d"] = (mu.mu_mgr_days <= 60).astype(int); mu["home"] = mu.mu_home
    mu["short_rest"] = (np.where(mu.mu_home == 1, mu.h_rest, mu.a_rest) <= 3).astype(int)
    txt += ["\n" + run_tests(mu, ["game_window", "evening_ko", "short_rest", "new_manager_60d", "mu_interim", "rainy", "windy", "cold", "xmas", "home"],
                            ["game_w", "mu_mgr_days", "temp", "rain", "wind", "hour", "dow", "month", "ref_homewin", "ref_cards"], "MAN UNITED ONLY")]
    import json
    json.dump(dict(league=league_R.to_dict("records"), mu=run_tests.last.to_dict("records"), n_league=int(len(d)), n_mu=int(len(mu))),
              open(REPORTS / "niche.json", "w"), indent=1)
    txt = "\n".join(txt); print(txt); (REPORTS / "niche_variable_tests.txt").write_text(txt)

if __name__ == "__main__":
    main()
