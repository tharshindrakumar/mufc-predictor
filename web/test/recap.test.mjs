import test from "node:test";
import assert from "node:assert/strict";
import { recaps } from "../src/recap.js";

test("a gameweek recap counts our picks, the bookmakers' and the average game, using the FPL score while the results file lags", () => {
  const data = {
    gameweeks: [{ gw: 1, matches: [
      { home: "A", away: "B", p: [0.6, 0.2, 0.2], market: [0.3, 0.2, 0.5], score: [2, 0] },
      { home: "C", away: "D", p: [0.2, 0.2, 0.6], market: null, score: null },
      { home: "E", away: "F", p: [0.5, 0.3, 0.2], market: null, score: null }] }, { gw: 2, matches: [{ home: "A", away: "C", p: [1, 0, 0], market: null, score: null }] }],
    results: [{ gw: 1, home: "C", away: "D", score: [1, 2], avg: [0, 1] }],
  };
  const [r, ...rest] = recaps(data);
  assert.equal(rest.length, 0);                                   // nothing played in gameweek 2
  assert.deepEqual([r.played, r.total, r.right], [2, 3, 2]);
  assert.deepEqual([r.odds.n, r.odds.ours, r.odds.books], [1, 1, 0]);
  assert.deepEqual(r.avg, { n: 1, exact: 0, gd: 1, result: 1 });
});
