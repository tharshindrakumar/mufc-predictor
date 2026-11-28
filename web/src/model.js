// Dixon-Coles scoreline grid, what-if scenario and Monte Carlo, ported from dc.py so the browser reproduces the Python model.
const MAXG = 10;
const pois = (l) => { const p = [Math.exp(-l)]; for (let k = 1; k < MAXG; k++) p.push((p[k - 1] * l) / k); return p; };

export function grid(lh, la, rho) {
  const ph = pois(lh), pa = pois(la), G = ph.map((a) => pa.map((b) => a * b));
  G[0][0] *= 1 - lh * la * rho; G[0][1] *= 1 + lh * rho; G[1][0] *= 1 + la * rho; G[1][1] *= 1 - rho;   // low-score correction
  const s = G.flat().reduce((a, b) => a + b, 0);
  return G.map((r) => r.map((v) => v / s));
}

export function wdl(G) {
  let h = 0, d = 0, a = 0;
  G.forEach((r, i) => r.forEach((v, j) => { if (i > j) h += v; else if (i === j) d += v; else a += v; }));
  return [h, d, a];
}

// Scenario = user assumptions applied on top of the fitted lambdas. They are NOT learned from data (the model has no injury input).
export function scenario(base, { adv, def, inj }) {
  const venue = [1 + adv, 1 - adv / 2];                       // + favours the home side
  const mu = Math.exp(-0.3 * def) * (1 - 0.25 * inj), opp = 1 + 0.15 * inj;   // stronger opposing defence / key players out
  const lh = base.lambdaHome * venue[0] * (base.muHome ? mu : opp), la = base.lambdaAway * venue[1] * (base.muHome ? opp : mu);
  const G = grid(lh, la, base.rho), [h, d, a] = wdl(G);
  return { lh, la, G, mu: base.muHome ? [h, d, a] : [a, d, h], muXG: base.muHome ? lh : la, oppXG: base.muHome ? la : lh };
}

const mulberry32 = (a) => () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

export function simulate(G, n = 10000, seed = 7) {
  const flat = G.flat(), cum = []; flat.reduce((s, v, i) => (cum[i] = s + v), 0);
  const rnd = mulberry32(seed), gd = {}; let h = 0, d = 0, a = 0;
  for (let k = 0; k < n; k++) {
    const u = rnd(); let lo = 0, hi = cum.length - 1;
    while (lo < hi) { const m = (lo + hi) >> 1; if (cum[m] < u) lo = m + 1; else hi = m; }
    const x = Math.floor(lo / MAXG), y = lo % MAXG, diff = x - y;
    gd[diff] = (gd[diff] || 0) + 1; if (diff > 0) h++; else if (diff === 0) d++; else a++;
  }
  return { n, gd, wdl: [h / n, d / n, a / n] };
}
