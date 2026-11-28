import test from "node:test";
import assert from "node:assert/strict";
import { grid, mulberry32 } from "../src/model.js";
import { simulateGame, simulateMany, exactAverage, typicalGame, gameChance } from "../src/sim.js";

const sq = (n, rate) => Array.from({ length: n }, (_, i) => ({ name: `P${i}`, pos: i === 0 ? "GK" : "MID", role: i < 11 ? "start" : "sub", w: i === 0 ? 0.0001 : rate * (1 + i / 20), a: rate * 0.5, y: 0.02, r: 0.0005 }));
const club = { squad: sq(16, 0.05), yellowsPerMatch: 2, redsPerMatch: 0.1 }, sim = { cover: 0.75, assisted: 0.75 }, G = grid(1.6, 1.2, -0.06);

test("simulated goals average the grid's expected goals, and every goal has a scorer", () => {
  const r = simulateMany(G, club, club, sim, 6000, 5), eh = G.reduce((s, row, i) => s + i * row.reduce((a, b) => a + b, 0), 0);
  assert.ok(Math.abs(r.teams[0].goals - eh) < 0.06, `${r.teams[0].goals} v ${eh}`);
  assert.ok(Math.abs(r.teams[0].players.reduce((s, p) => s + p.goal, 0) / r.teams[0].goals - 1) < 0.6);   // scorer chances summed ~ goals (some multi-goal games)
});

test("assists are never to the scorer, unassisted share matches the setting, and the same seed repeats", () => {
  const g = simulateGame(G, club, club, sim, mulberry32(3)), g2 = simulateGame(G, club, club, sim, mulberry32(3));
  assert.deepEqual(g, g2);
  for (let s = 1; s < 60; s++) simulateGame(G, club, club, sim, mulberry32(s)).events.filter((e) => e.type === "goal").forEach((e) => assert.notEqual(e.assist, e.player));
  const r = simulateMany(G, club, club, sim, 6000, 9); assert.ok(Math.abs(r.teams[0].unassisted - 0.25) < 0.04);
});

test("cards: expected yellows follow the team mean and reds are rare", () => {
  const r = simulateMany(G, club, club, sim, 6000, 7); assert.ok(Math.abs(r.teams[0].yellows - 2) < 0.1 && r.redGame < 0.35);
});

test("the exact average agrees with a large simulation", () => {
  const e = exactAverage(G, club, club, sim), r = simulateMany(G, club, club, sim, 30000, 21);
  assert.ok(Math.abs(e.redGame - r.redGame) < 0.01);
  e.teams[0].players.forEach((p, j) => { const q = r.teams[0].players[j]; for (const k of ["goal", "assist", "yellow"]) assert.ok(Math.abs(p[k] - q[k]) < 0.015, `${p.name} ${k} ${p[k]} v ${q[k]}`); });
});

test("goal minutes follow a supplied distribution", () => {
  const d = Array(90).fill(0); d[79] = 1; const mins = { goal: d };   // all goals at minute 80
  for (let s = 1; s < 20; s++) simulateGame(G, club, club, { ...sim, minutes: mins }, mulberry32(s)).events.filter((e) => e.type === "goal").forEach((e) => assert.equal(e.min, 80));
});

test("exact-game probability: score matches the grid and the full game is rarer", () => {
  for (let s = 1; s < 30; s++) { const g = simulateGame(G, club, club, sim, mulberry32(s)); assert.equal(g.pScore, G[g.goals[0]][g.goals[1]]); assert.ok(g.pGame > 0 && g.pGame <= g.pScore); }
});

test("the average game has an exact-game chance below its score chance", () => {
  const avg = typicalGame(exactAverage(G, club, club, sim), [2, 1]), c = gameChance(G, club, club, sim, avg);
  assert.equal(c.pScore, G[2][1]); assert.ok(c.pGame > 0 && c.pGame < c.pScore);
});
