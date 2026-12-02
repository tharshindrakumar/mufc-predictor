import test from "node:test";
import assert from "node:assert/strict";
import { edges } from "../src/edges.js";

const ctx = (rest, load, eu = 0) => ({ rest_all: rest, games_14d_all: load, eu_next4: eu });
const side = (rest, load, miles14 = 0, trip = 0) => ({ rest, load, miles14, trip });
const fx = (gw, home, away, h, a, e) => ({ gw, home, away, ctx: { home: h, away: a }, edge: e });

test("the stats add up: the side favoured on more counted stats leads, later gameweeks are ignored", () => {
  const d = { fixtures: [
    fx(5, "A", "B", ctx(7, 2), ctx(3, 3), { home: side(7, 2, 0, 0), away: side(3, 3, 300, 400) }),   // A: rest, load, recent, trip
    fx(5, "C", "D", ctx(4, 3), ctx(4, 3), { home: side(4, 3), away: side(4, 3) }),                   // equal
    fx(5, "E", "F", ctx(5, 2), ctx(2, 2), { home: side(5, 2), away: side(2, 2) }),                   // E: rest only
    fx(6, "G", "H", ctx(9, 1), ctx(2, 5), { home: side(9, 1), away: side(2, 5) })] , clubs: {} };
  const e = edges(d);
  assert.ok(e.every((x) => x.gw === 5)); assert.equal(e[0].team, "A"); assert.ok(e[0].parts.length >= 3); assert.ok(e[0].score > e[1].score);
  assert.equal(e.find((x) => x.home === "C").team, null);
});
test("small gaps do not count, and a lagging results file cannot invent a rest gap", () => {
  const small = { fixtures: [fx(1, "H", "V", ctx(4, 2), ctx(3, 2), { home: side(4, 2), away: side(3, 2, 40, 60) })], clubs: {} };
  assert.equal(edges(small)[0].team, null);                                                           // 1 day, 40 miles, 60 miles: all below the minimums
  const stale = { fixtures: [fx(1, "A", "B", ctx(11, 1), ctx(3, 1), { home: side(4, 2), away: side(3, 2) })], clubs: {} };
  assert.equal(edges(stale)[0].team, null);                                                           // 11 v 3 days in the results file, but 4 v 3 from the fixture list
});
test("a European match within four days favours the opponent, and parts say who and why", () => {
  const d = { fixtures: [fx(1, "H", "V", ctx(4, 2, 1), ctx(4, 2, 0), { home: side(4, 2), away: side(4, 2) })], clubs: {} };
  const e = edges(d)[0]; assert.equal(e.team, "V"); assert.match(e.parts[0].text, /H have a European match/);
});
