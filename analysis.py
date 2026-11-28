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
    # v2 ideas: managers, rotation/Europe, tactical style, streaks, revenge/bogey, plus the fun calendar factors
    d["home_new_mgr"] = (d.h_mgr_days <= 45).astype(float).where(d.h_mgr_days.notna()); d["away_new_mgr"] = (d.a_mgr_days <= 45).astype(float).where(d.a_mgr_days.notna())
    d["home_long_mgr"] = (d.h_mgr_days >= 1460).astype(float).where(d.h_mgr_days.notna()); d["away_long_mgr"] = (d.a_mgr_days >= 1460).astype(float).where(d.a_mgr_days.notna())
    d["home_euro_soon"] = (d.h_eu_next4 > 0).astype(int); d["away_euro_soon"] = (d.a_eu_next4 > 0).astype(int)
    d["home_euro_trip"] = (d.h_eu_away_last3 > 0).astype(int); d["away_euro_trip"] = (d.a_eu_away_last3 > 0).astype(int)
    d["home_post_break"] = d.h_post_break; d["away_post_break"] = d.a_post_break
    d["home_vs_lowblock"] = (d.a_park_10 > 0.10).astype(float).where(d.a_park_10.notna())          # the home side faces a low block
    d["home_lowblock_struggler"] = ((d.a_park_10 > 0.10) & (d.h_park_gap < -0.10)).astype(float).where(d.a_park_10.notna() & d.h_park_gap.notna())
    d["home_revenge"] = (d.h_h2h_last_gd <= -3).astype(float).where(d.h_h2h_last_gd.notna()); d["away_revenge"] = (d.a_h2h_last_gd <= -3).astype(float).where(d.a_h2h_last_gd.notna())
    lf = ["game_window", "evening_ko", "home_short_rest", "away_short_rest", "rainy", "windy", "cold", "xmas", "derby", "home_new_mgr", "away_new_mgr", "home_long_mgr", "away_long_mgr",
          "home_euro_soon", "away_euro_soon", "home_euro_trip", "away_euro_trip", "home_post_break", "away_post_break", "home_vs_lowblock", "home_lowblock_struggler",
          "home_revenge", "away_revenge", "fullmoon", "fri13", "clock_change"]
    ln = ["game_w", "temp", "rain", "wind", "hour", "dow", "month", "d_rest", "d_games_14d", "travel_km", "ref_homewin", "ref_cards", "h_bogey", "h_unbeaten", "a_unbeaten", "h_winless", "a_winless", "d_games_7d_all"]
    from features import TAGS   # tactical tags: does a style matchup move results beyond the bookmakers' view?
    d["d_ref_club_perf"] = d.h_ref_club_perf - d.a_ref_club_perf
    for k in TAGS: d[f"home_faces_{k}"] = d[f"a_tag_{k}"]; d[f"away_faces_{k}"] = d[f"h_tag_{k}"]
    lf += [f"home_faces_{k}" for k in TAGS] + [f"away_faces_{k}" for k in TAGS] + ["kit_clash"]
    ln += ["kit_dist", "alt_home", "alt_diff", "d_ref_club_perf"]
    txt = ["# Niche-variable tests vs bookmaker expectation\n", run_tests(d, lf, ln, "LEAGUE-WIDE (home team's points vs market)")]
    league_R = run_tests.last
    mu = d[d.mu == 1].copy()
    pw = np.where(mu.mu_home == 1, mu.p_h, mu.p_a)
    mu["resid"] = np.where(mu.FTHG == mu.FTAG, 1, np.where((mu.FTHG > mu.FTAG) == (mu.mu_home == 1), 3, 0)) - (3 * pw + mu.p_d)
    mu["new_manager_60d"] = (mu.mu_mgr_days <= 60).astype(int); mu["home"] = mu.mu_home
    mu["opp_lowblock"] = np.where(mu.mu_home == 1, mu.a_park_10, mu.h_park_10) > 0.10
    mu["mu_new_mgr"] = mu.mu_mgr_days <= 45
    mu["mu_euro_soon"] = np.where(mu.mu_home == 1, mu.h_eu_next4, mu.a_eu_next4) > 0
    mu["mu_post_break"] = np.where(mu.mu_home == 1, mu.h_post_break, mu.a_post_break) > 0
    for k in TAGS: mu[f"opp_{k}"] = np.where(mu.mu_home == 1, mu[f"a_tag_{k}"], mu[f"h_tag_{k}"]) > 0
    mu["short_rest"] = (np.where(mu.mu_home == 1, mu.h_rest, mu.a_rest) <= 3).astype(int)
    lb = mu[np.where(mu.mu_home == 1, mu.a_park_10, mu.h_park_10) == np.where(mu.mu_home == 1, mu.a_park_10, mu.h_park_10)]
    mu_note = (f"\nMan United v low-block opponents (shots conceded outweigh shots taken by >10%): {int(lb.opp_lowblock.sum())} matches, "
               f"{lb.resid[lb.opp_lowblock].mean():+.3f} points per match v bookmaker expectation, against {lb.resid[~lb.opp_lowblock].mean():+.3f} v everyone else.")
    txt += ["\n" + run_tests(mu, ["game_window", "evening_ko", "short_rest", "new_manager_60d", "mu_interim", "rainy", "windy", "cold", "xmas", "home", "opp_lowblock", "mu_new_mgr", "mu_euro_soon", "mu_post_break", *[f"opp_{k}" for k in TAGS]],
                            ["game_w", "mu_mgr_days", "temp", "rain", "wind", "hour", "dow", "month", "ref_homewin", "ref_cards"], "MAN UNITED ONLY"), mu_note]
    import json
    json.dump(dict(league=league_R.to_dict("records"), mu=run_tests.last.to_dict("records"), n_league=int(len(d)), n_mu=int(len(mu))),
              open(REPORTS / "niche.json", "w"), indent=1)
    txt = "\n".join(txt); print(txt); (REPORTS / "niche_variable_tests.txt").write_text(txt)

if __name__ == "__main__":
    main()
