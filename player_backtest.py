"""Backtest the simulator's player layer on this season's finished gameweeks: how good are the 'anytime scorer' and 'yellow card' probabilities?
Team expected goals come from Dixon-Coles fitted before each gameweek; the lineup is the team's previous match XI (what the app would assume); rates use only earlier gameweeks.
Baselines: share of the team's goals split evenly across the outfield lineup (scorers) and a flat position rate (cards). Writes reports/player_backtest.json."""
import json
import numpy as np, pandas as pd
import dc, features, players
from config import *

def brier(p, o): return float(np.mean((np.asarray(p) - np.asarray(o)) ** 2))

def main():
    boot = players.get("bootstrap-static/"); m = players.meta(boot); players.refresh_live(boot)
    xg = pd.read_csv(ROOT / "tracking/fpl_xg.csv", parse_dates=["kickoff"]); df = features.load(); name_id = {}
    for i, p in m.items(): name_id.setdefault((p["team"], p["name"]), []).append(i)
    rec = []; hit = tot = 0   # goals by the assumed lineup / all goals, learned from EARLIER gameweeks only
    for gw in sorted(xg.gw.unique())[3:]:
        rows = xg[xg.gw == gw]; f = players.LIVE / f"gw{gw}.json"
        if not f.exists(): continue
        live = {e["id"]: e["s"] for e in json.loads(f.read_text())}; cum = players.cumulative(gw - 1); pri = players.priors(cum, m)
        model = dc.fit(df, rows.kickoff.min().tz_localize(None).normalize()); lam = {}
        for r in rows.itertuples():
            lh, la = dc.lambdas(model, [r.home], [r.away]); lam[(r.home, r.away)] = (lh[0], la[0])
        cover = hit / tot if tot >= 20 else 0.8; gw_hit = gw_tot = 0
        for r in rows.itertuples():
            for side, team in enumerate((r.home, r.away)):
                prev = xg[(xg.gw < gw) & ((xg.home == team) | (xg.away == team))].sort_values("kickoff")
                if not len(prev): continue
                q = prev.iloc[-1]; names = [s.split(":")[0] for s in str(q.home_xi if q.home == team else q.away_xi).split(";") if s]
                ids = [max(name_id[(team, n)], key=lambda i: cum.get(i, {}).get("min", 0)) for n in names if (team, n) in name_id]
                if len(ids) < 9: continue
                w = np.array([max(players.rate(cum.get(i), pri[m[i]["pos"]], "xg"), 0.002 if m[i]["pos"] == 1 else 0.01) for i in ids]); share = w / w.sum()
                outf = np.array([m[i]["pos"] != 1 for i in ids], float); base = outf / outf.sum(); L = lam[(r.home, r.away)][side]
                gw_tot += sum((live.get(i2) or {}).get("goals_scored") or 0 for i2, p in m.items() if p["team"] == team); gw_hit += sum((live.get(i) or {}).get("goals_scored") or 0 for i in ids)
                for k, i in enumerate(ids):
                    s = live.get(i) or {}; rec.append(dict(gw=int(gw), goal=int((s.get("goals_scored") or 0) > 0), p_goal=1 - np.exp(-L * share[k] * cover), p_goal_base=1 - np.exp(-L * base[k] * cover),
                        yel=int((s.get("yellow_cards") or 0) > 0), p_yel=1 - np.exp(-players.rate(cum.get(i), pri[m[i]["pos"]], "y") * 0.9), pos=m[i]["pos"], p_yel_pos=1 - np.exp(-pri[m[i]["pos"]]["y"] * 0.9), p_yel_mix=1 - np.exp(-0.9 * 0.5 * (players.rate(cum.get(i), pri[m[i]["pos"]], "y") + pri[m[i]["pos"]]["y"]))))
        hit += gw_hit; tot += gw_tot
    d = pd.DataFrame(rec)
    ypos = d.groupby("pos").yel.mean(); d["p_yel_base"] = d.pos.map(ypos)
    bins = pd.cut(d.p_goal, [0, .05, .1, .2, .3, 1]); cal = d.groupby(bins, observed=True).agg(n=("goal", "size"), pred=("p_goal", "mean"), actual=("goal", "mean")).reset_index(drop=True)
    out = dict(lineup_goal_share=float(hit / tot), player_matches=int(len(d)), gameweeks=[int(x) for x in sorted(d.gw.unique())], goals=int(d.goal.sum()), yellows=int(d.yel.sum()),
               scorer=dict(brier=brier(d.p_goal, d.goal), brier_base=brier(d.p_goal_base, d.goal), mean_pred=float(d.p_goal.mean()), mean_actual=float(d.goal.mean())),
               yellow=dict(brier=brier(d.p_yel, d.yel), brier_pos=brier(d.p_yel_pos, d.yel), brier_mix=brier(d.p_yel_mix, d.yel), brier_base=brier(d.p_yel_base, d.yel), mean_pred=float(d.p_yel.mean()), mean_actual=float(d.yel.mean())), calibration=cal.round(4).to_dict("list"))
    (REPORTS / "player_backtest.json").write_text(json.dumps(out, indent=1)); return out

if __name__ == "__main__":
    o = main(); s, y = o["scorer"], o["yellow"]
    print(f"{o['player_matches']} player-matches over GW {o['gameweeks'][0]}-{o['gameweeks'][-1]}: {o['goals']} goals, {o['yellows']} yellows")
    print(f"share of goals scored by the assumed lineup (learned from earlier gameweeks): {o['lineup_goal_share']:.0%}")
    print(f"anytime scorer Brier {s['brier']:.4f} vs even-split baseline {s['brier_base']:.4f} (skill {1 - s['brier'] / s['brier_base']:+.1%}); mean pred {s['mean_pred']:.3f} v actual {s['mean_actual']:.3f}")
    print(f"yellow card Brier: individual {y['brier']:.4f} | position average {y['brier_pos']:.4f} | 50/50 mix {y['brier_mix']:.4f} | static position rate {y['brier_base']:.4f}")
    print(f"yellow card   Brier {y['brier']:.4f} vs position-rate baseline {y['brier_base']:.4f} (skill {1 - y['brier'] / y['brier_base']:+.1%}); mean pred {y['mean_pred']:.3f} v actual {y['mean_actual']:.3f}")
    print("calibration:", list(zip(o["calibration"]["n"], [round(x, 3) for x in o["calibration"]["pred"]], [round(x, 3) for x in o["calibration"]["actual"]])))
