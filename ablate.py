"""Do the v2 inputs (managers, Europe/rotation, low-block style, bogey/revenge, streaks) improve out-of-sample forecasts? Walk-forward, no odds.
Writes reports/ablation.json. Only adopt USE_V2 in predict.py if this shows a real gain."""
import json
import numpy as np, pandas as pd
import predict
from config import *

GROUPS = {"managers": ("mgr_",), "europe_rotation": ("games_7d_all", "games_14d_all", "rest_all", "eu_", "post_break"),
          "style_bogey_revenge": ("park_10", "opp_park_10", "vs_lowblock", "vs_other", "park_gap", "bogey", "h2h_last_gd"), "streaks": ("unbeaten", "winless"),
          "tactical_tags": ("tag_", "opp_tag_", "vs_tag_"), "referee_club": ("ref_club",)}

def main():
    df = pd.read_csv(DATA / "features.csv", parse_dates=["Date"], low_memory=False); played = df[df.played & df.p_h.notna()]
    seasons = sorted(played.Season.unique())[-5:]; res = {}
    for name, mk in (("logit", predict.LR), ("gbm", predict.GB)):
        ll = {}
        for v2 in (False, True):
            c = predict.fund_cols(df, v2); out = []
            for S in seasons:
                tr, te = played[played.Season < S], played[played.Season == S]
                p = mk().fit(tr[c], tr.y.astype(int)).predict_proba(te[c]); out.append(-np.log(np.clip(p[np.arange(len(te)), te.y.astype(int)], 1e-9, 1)))
            ll[v2] = np.concatenate(out)
        d = ll[True] - ll[False]
        res[name] = dict(base=float(ll[False].mean()), v2=float(ll[True].mean()), diff=float(d.mean()), se=float(d.std() / np.sqrt(len(d))), n=int(len(d)), n_inputs=[len(predict.fund_cols(df, False)), len(predict.fund_cols(df, True))])
    # each group on its own, added to the v1 inputs
    import re
    grp = {}
    for g, tokens in GROUPS.items():
        extra = [c for c in predict.fund_cols(df, True) if re.sub(r"^(d|h|a)_", "", c).startswith(tokens) and c not in predict.fund_cols(df, False)]
        row = {}
        for name, mk in (("logit", predict.LR), ("gbm", predict.GB)):
            diffs = []
            for S in seasons:
                tr, te = played[played.Season < S], played[played.Season == S]; y = te.y.astype(int).values
                lp = lambda cols: -np.log(np.clip(mk().fit(tr[cols], tr.y.astype(int)).predict_proba(te[cols])[np.arange(len(te)), y], 1e-9, 1))
                diffs.append(lp(predict.fund_cols(df, False) + extra) - lp(predict.fund_cols(df, False)))
            d = np.concatenate(diffs); row[name] = dict(diff=float(d.mean()), se=float(d.std() / np.sqrt(len(d))))
        grp[g] = dict(n_inputs=len(extra), **row)
    res["groups"] = grp
    json.dump(res, open(REPORTS / "ablation.json", "w"), indent=1); return res

if __name__ == "__main__":
    r = main(); g = r.pop("groups")
    for k, v in g.items(): print(f"group {k:22} +{v['n_inputs']:2} inputs | logit {v['logit']['diff']:+.4f} +/- {v['logit']['se']:.4f} | gbm {v['gbm']['diff']:+.4f} +/- {v['gbm']['se']:.4f}   (negative = better)")
    for k, v in r.items(): print(f"{k:6} without v2 {v['base']:.4f} | with v2 {v['v2']:.4f} | diff {v['diff']:+.4f} +/- {v['se']:.4f} (n={v['n']}, inputs {v['n_inputs']})")
