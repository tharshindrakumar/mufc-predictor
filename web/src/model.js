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

// Scenario = user assumptions applied on top of the fitted lambdas. The fitted model has no injury input; the missing-starter effect is the one measured in impact.py
// (about 0.08 goals of goal difference per missing usual starter over 1,675 matches), split evenly between the side's scoring and its opponent's.
export const PER_STARTER = 0.04;
export function scenario(base, { adv = 0, def = 0, own = 0, opp: oppMissing = 0 } = {}) {
  const venue = [1 + adv, 1 - adv / 2];                       // + favours the home side
  const shift = PER_STARTER * (oppMissing - own);              // goals moved from the opponent to the focus side
  const me = Math.max(0.05, (base.muHome ? base.lambdaHome * venue[0] : base.lambdaAway * venue[1]) * Math.exp(-0.3 * def) + shift);
  const you = Math.max(0.05, (base.muHome ? base.lambdaAway * venue[1] : base.lambdaHome * venue[0]) - shift);
  const lh = base.muHome ? me : you, la = base.muHome ? you : me;
  const G = grid(lh, la, base.rho), [h, d, a] = wdl(G);
  return { lh, la, G, mu: base.muHome ? [h, d, a] : [a, d, h], muXG: base.muHome ? lh : la, oppXG: base.muHome ? la : lh };
}

export const mulberry32 = (a) => () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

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

// Summaries that are more useful than "the single most likely score" (which is nearly always 1-1: about 11% likely, so about 89% it is not).
export function summary(G) {
  const best = { h: { p: 0 }, d: { p: 0 }, a: { p: 0 } }, bandH = [0, 0, 0, 0], bandA = [0, 0, 0, 0]; let over25 = 0, btts = 0;
  G.forEach((r, i) => r.forEach((p, j) => {
    const k = i > j ? "h" : i === j ? "d" : "a"; if (p > best[k].p) best[k] = { p, i, j };
    bandH[Math.min(i, 3)] += p; bandA[Math.min(j, 3)] += p; if (i + j > 2) over25 += p; if (i > 0 && j > 0) btts += p;
  }));
  return { best, bandH, bandA, over25, btts };
}

// The score the "average game" shows: the likeliest score inside the likeliest result, except a near-even match (win chances within 5 points) shows its likeliest draw.
export function averageScore(G) {
  const [h, d, a] = wdl(G), best = summary(G).best, k = Math.abs(h - a) < 0.05 ? "d" : h >= d && h >= a ? "h" : a >= d ? "a" : "d";
  return { k, i: best[k].i, j: best[k].j, p: best[k].p, wdl: [h, d, a] };
}
// The n likeliest exact scores, with their chances.
export function topScores(G, n = 3) {
  return G.flatMap((r, i) => r.map((p, j) => ({ i, j, p }))).sort((x, y) => y.p - x.p).slice(0, n);
}
