"""Draws the two charts the report uses: H1 (points vs expected) and H2 (xG for and against by season)."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DATA, ROOT
from diagnosis.results import team_games
from diagnosis.attackdef import HIST, UNITED, long_hist, long_now, season_table

OUT = Path(__file__).parent / "charts"
BLUE, ORANGE, GREY = "#1f5fa8", "#d1601e", "#6b6b6b"   # distinguishable in greyscale and with colour blindness

def h1(x):
    g = team_games(x); g = g[g.gf.notna()]
    n = range(1, len(g) + 1); act, exp = g.pts.cumsum(), g.xpts.cumsum(); sd = g["var"].cumsum() ** 0.5
    f, ax = plt.subplots(figsize=(7, 4))
    ax.fill_between(n, exp - sd, exp + sd, color=BLUE, alpha=0.15, label="Expected ± 1 sd (luck range)")
    ax.plot(n, exp, color=BLUE, lw=2, label="Expected from xG"); ax.plot(n, act, color=ORANGE, lw=2.5, label="Actual")
    ax.text(len(g) + 0.15, act.iloc[-1], f"{int(act.iloc[-1])}", color=ORANGE, va="center", fontweight="bold")
    ax.text(len(g) + 0.15, exp.iloc[-1], f"{exp.iloc[-1]:.1f}", color=BLUE, va="center", fontweight="bold")
    ax.set(xlabel="League games played", ylabel="Cumulative points", title="United have fewer points than their chances suggest", xlim=(0.5, len(g) + 1))
    ax.legend(frameon=False, loc="upper left"); ax.spines[["top", "right"]].set_visible(False)
    f.tight_layout(); f.savefig(OUT / "h1_points_vs_expected.png", dpi=150); plt.close(f)

def h2(rows):
    d = pd.DataFrame(rows).T; w = 0.38; x = range(len(d))
    f, ax = plt.subplots(figsize=(7, 4))
    ax.bar([i - w / 2 for i in x], d.xg, w, color=BLUE, label="xG for (higher is better)")
    ax.bar([i + w / 2 for i in x], d.xga, w, color=ORANGE, label="xG against (lower is better)")
    for i, r in enumerate(d.itertuples()):
        ax.text(i - w / 2, r.xg + 0.03, f"{r.xg:.2f}", ha="center", fontsize=9); ax.text(i + w / 2, r.xga + 0.03, f"{r.xga:.2f}", ha="center", fontsize=9)
        ax.text(i, -0.22, f"rank {int(r.att_rank)} / {int(r.def_rank)}", ha="center", fontsize=8, color=GREY)
    ax.set_xticks(list(x), [s.replace(" (so far)", "*") for s in d.index]); ax.set_ylim(-0.3, 2.4)
    ax.set(ylabel="xG per game", title="Chances created held up; chances conceded jumped"); ax.legend(frameon=False, loc="upper left", ncols=2)
    ax.spines[["top", "right"]].set_visible(False); f.text(0.02, 0.01, f"rank = attack / defence among 20 clubs;  * {int(d.games.iloc[-1])} games so far", fontsize=8, color=GREY)
    f.tight_layout(rect=(0, 0.04, 1, 1)); f.savefig(OUT / "h2_attack_defence.png", dpi=150); plt.close(f)

if __name__ == "__main__":
    x = pd.read_csv(ROOT / "tracking" / "fpl_xg.csv"); h1(x)
    rows = {s: season_table(long_hist(pd.read_csv(DATA / "fpl_hist" / f"{s}.csv")), UNITED["hist"]) for s in HIST}
    rows["2026-27 (so far)"] = season_table(long_now(x), UNITED["now"]); h2(rows)
