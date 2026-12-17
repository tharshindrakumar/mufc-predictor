"""Combine the simulator and the history into the headline numbers and two charts; writes results.json next to this file."""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import DATA, TEAM
from diagnosis.season import season_sim as ss, history as hist

HERE, BLUE, ORANGE, GREY = Path(__file__).parent, "#1f5fa8", "#d1601e", "#6b6b6b"
SCEN = {"long-run form (slow decay)": 0.0008, "model default": None, "this season's form (fast decay)": 0.006}

def main(n=20000):
    m = ss.load_matches(); season = m[m.Season == m.Season.max()]; runs = {}
    for name, xi in SCEN.items(): runs[name] = ss.fit_and_simulate(m, season, xi=xi, n=n, seed=7)
    sm, _, tab = runs["model default"]; games = int(((season.HomeTeam == TEAM) | (season.AwayTeam == TEAM))[season.played].sum())
    down = {k: float(v[0].loc[TEAM, "p_bottom"]) for k, v in runs.items()}
    mem = hist.membership(pd.concat([hist.fetch_old(), m[["Season", "HomeTeam", "AwayTeam"]]])); rel = hist.relegations(mem); rr = hist.return_rates(rel, max(mem))
    out_of = {int(r.k): 1 - r.rate for r in rr.itertuples()}; lo = min(down.values()); hi = max(down.values())
    res = dict(games=games, points=int(tab.loc[TEAM, "pts"]), p_down=down, return_rates=rr.round(3).to_dict("records"),
               p_down_and_out_10y=dict(low=lo * out_of[10], high=hi * out_of[10]), p_down_and_back_in_1y=dict(low=lo * rr.rate[0], high=hi * rr.rate[0]),
               bottom=sm[["p_bottom", "mean_place"]].sort_values("p_bottom", ascending=False).head(6).round(3).to_dict("index"), n_relegations=len(rel))
    (HERE / "results.json").write_text(json.dumps(res, indent=1))
    d = sm[["p_bottom"]].sort_values("p_bottom").tail(8)                                              # chart 1: who is in danger
    f, ax = plt.subplots(figsize=(7, 4)); ax.barh(d.index, d.p_bottom, color=[ORANGE if t == TEAM else GREY for t in d.index])
    for y, v in enumerate(d.p_bottom): ax.text(v + 0.01, y, f"{v:.0%}", va="center")
    ax.set(xlim=(0, 1.08), xlabel="Probability of finishing in the bottom three", title=f"Relegation odds after {games} games (model default)")
    ax.spines[["top", "right"]].set_visible(False); f.tight_layout(); (HERE / "charts").mkdir(exist_ok=True); f.savefig(HERE / "charts" / "relegation_odds.png", dpi=150); plt.close(f)
    f, ax = plt.subplots(figsize=(7, 4)); ax.errorbar(rr.k, rr.rate, yerr=[rr.rate - rr.lo, rr.hi - rr.rate], fmt="o-", color=BLUE, capsize=4, lw=2)   # chart 2: coming back
    for r in rr.itertuples(): ax.text(r.k, r.hi + 0.03, f"{r.rate:.0%}\n(n={r.n})", ha="center", fontsize=8)
    ax.set(xlabel="Years after relegation", ylabel="Share back in the Premier League", ylim=(0, 1.0), xticks=list(rr.k), title="Most relegated clubs come back, but slowly")
    ax.spines[["top", "right"]].set_visible(False); f.tight_layout(); f.savefig(HERE / "charts" / "return_after_relegation.png", dpi=150); plt.close(f)
    return res

if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
