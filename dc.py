"""Dixon-Coles (1997) attack/defence Poisson model with low-score correction and exponential time decay."""
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln

XI, YEARS, MAXG = 0.0019, 5, 10   # decay/day (~1y half-life), history window, goal grid size

def _tau(x, y, lh, la, rho):
    t = np.ones_like(lh)
    t = np.where((x == 0) & (y == 0), 1 - lh * la * rho, t); t = np.where((x == 0) & (y == 1), 1 + lh * rho, t)
    t = np.where((x == 1) & (y == 0), 1 + la * rho, t);      t = np.where((x == 1) & (y == 1), 1 - rho, t)
    return t

def fit(df, ref_date):
    ref = pd.Timestamp(ref_date)
    d = df[df.played & (df.Date < ref) & (df.Date >= ref - pd.Timedelta(days=365 * YEARS))]
    teams = sorted(set(d.HomeTeam) | set(d.AwayTeam)); ix = {t: i for i, t in enumerate(teams)}; n = len(teams)
    hi, ai = d.HomeTeam.map(ix).values, d.AwayTeam.map(ix).values
    x, y = d.FTHG.values, d.FTAG.values; w = np.exp(-XI * (ref - d.Date).dt.days.values)
    lg = gammaln(x + 1) + gammaln(y + 1)
    def unpack(p): return p[:n] - p[:n].mean(), p[n:2 * n], p[2 * n], p[2 * n + 1], p[2 * n + 2]
    def nll(p):
        att, dfn, home, mu, rho = unpack(p)
        lh, la = np.exp(mu + att[hi] + dfn[ai] + home), np.exp(mu + att[ai] + dfn[hi])
        ll = x * np.log(lh) - lh + y * np.log(la) - la - lg + np.log(np.maximum(_tau(x, y, lh, la, rho), 1e-9))
        return -(w * ll).sum() + 0.5 * 0.05 * ((att ** 2).sum() + (dfn ** 2).sum())   # light ridge for thin samples
    p0 = np.zeros(2 * n + 3); p0[2 * n] = 0.25; p0[2 * n + 1] = 0.2
    r = minimize(nll, p0, method="L-BFGS-B", bounds=[(None, None)] * (2 * n + 2) + [(-0.25, 0.25)], options=dict(maxiter=200))
    att, dfn, home, mu, rho = unpack(r.x)
    return dict(ix=ix, att=att, dfn=dfn, home=home, mu=mu, rho=rho)

def lambdas(m, homes, aways):
    g = lambda t, a: np.array([a[m["ix"][x]] if x in m["ix"] else 0.0 for x in t])   # unseen team = average
    lh = np.exp(m["mu"] + g(homes, m["att"]) + g(aways, m["dfn"]) + m["home"])
    la = np.exp(m["mu"] + g(aways, m["att"]) + g(homes, m["dfn"]))
    return lh, la

def grid(lh, la, rho):
    k = np.arange(MAXG)
    ph = np.exp(-lh + k * np.log(lh) - gammaln(k + 1)); pa = np.exp(-la + k * np.log(la) - gammaln(k + 1))
    G = np.outer(ph, pa)
    G[0, 0] *= 1 - lh * la * rho; G[0, 1] *= 1 + lh * rho; G[1, 0] *= 1 + la * rho; G[1, 1] *= 1 - rho
    return G / G.sum()

def probs(m, homes, aways):
    lh, la = lambdas(m, homes, aways)
    out = []
    for a, b in zip(lh, la):
        G = grid(a, b, m["rho"]); out.append([np.tril(G, -1).sum(), np.trace(G), np.triu(G, 1).sum()])
    return np.array(out), lh, la

if __name__ == "__main__":
    import time, features
    df = features.load(); t = time.time(); m = fit(df, df.Date.max() + pd.Timedelta(days=1))
    print(f"fit {time.time() - t:.1f}s  home adv {m['home']:.3f} rho {m['rho']:.3f}")
    s = pd.Series(m["att"] - m["dfn"], index=m["ix"]).sort_values(ascending=False); print(s.head(5).round(2).to_dict(), "MU", round(s["Man United"], 2))
    print(probs(m, ["Man United"], ["Brentford"])[0].round(3))
