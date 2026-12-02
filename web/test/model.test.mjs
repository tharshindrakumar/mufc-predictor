import test from "node:test";
import assert from "node:assert/strict";
import { averageScore, topScores, grid, wdl, simulate, scenario } from "../src/model.js";

const base = { lambdaHome: 1.601, lambdaAway: 1.514, rho: -0.0642, muHome: true };

test("grid sums to one and reproduces the Python Dixon-Coles probabilities", () => {
  const G = grid(base.lambdaHome, base.lambdaAway, base.rho), [h, d, a] = wdl(G);
  assert.ok(Math.abs(G.flat().reduce((x, y) => x + y, 0) - 1) < 1e-9);
  assert.ok(Math.abs(h - 0.3931) < 1e-3 && Math.abs(d - 0.2514) < 1e-3 && Math.abs(a - 0.3555) < 1e-3);   // values printed by dc.py
});

test("Monte Carlo is unbiased: mean of 30 runs within 4 standard errors of exact", () => {
  const G = grid(1.36, 1.65, -0.064), exact = wdl(G)[0]; let m = 0;
  for (let s = 1; s <= 30; s++) m += simulate(G, 10000, s).wdl[0];
  assert.ok(Math.abs(m / 30 - exact) < 4 * Math.sqrt((exact * (1 - exact)) / 300000));
});

test("scenario: more missing starters lower United's win probability, a stronger defence does too", () => {
  const b = scenario(base, { adv: 0, def: 0, own: 0, opp: 0 }).mu[0];
  assert.ok(scenario(base, { adv: 0, def: 0, own: 3, opp: 0 }).mu[0] < b && scenario(base, { adv: 0, def: 1, own: 0, opp: 0 }).mu[0] < b);
});

test("average score: likeliest score of the likeliest result, a near-even match shows its draw, top scores are sorted", () => {
  const fav = grid(2.2, 0.8, -0.05), even = grid(1.3, 1.3, -0.05);
  assert.equal(averageScore(fav).k, "h"); assert.ok(averageScore(fav).i > averageScore(fav).j);
  assert.equal(averageScore(even).k, "d"); assert.equal(averageScore(even).i, averageScore(even).j);
  const t3 = topScores(fav); assert.ok(t3[0].p >= t3[1].p && t3[1].p >= t3[2].p && t3.length === 3);
});

test("each missing starter moves 0.08 goals of goal difference, and the expected goals never go below the floor", () => {
  const z = scenario(base, { adv: 0, def: 0, own: 0, opp: 0 }), m = scenario(base, { adv: 0, def: 0, own: 2, opp: 0 });
  assert.ok(Math.abs((z.muXG - z.oppXG) - (m.muXG - m.oppXG) - 0.16) < 1e-9);
  assert.ok(scenario(base, { adv: 0, def: 0, own: 5, opp: 0 }).muXG >= 0.05);
});
