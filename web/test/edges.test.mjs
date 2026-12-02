import test from "node:test";
import assert from "node:assert/strict";
import { edges } from "../src/edges.js";

const ctx = (rest, load) => ({ rest_all: rest, games_14d_all: load });
const stale = { fixtures: [{ gw: 1, home: "A", away: "B", ctx: { home: ctx(11, 1), away: ctx(3, 1) }, edge: { home: { rest: 4, load: 2 }, away: { rest: 3, load: 2 } } }], clubs: {} };
const data = { fixtures: [
  { gw: 5, home: "A", away: "B", ctx: { home: ctx(7, 2), away: ctx(3, 2) } },
  { gw: 5, home: "C", away: "D", ctx: { home: ctx(4, 3), away: ctx(4, 3) } },
  { gw: 6, home: "E", away: "F", ctx: { home: ctx(9, 1), away: ctx(2, 5) } }] , clubs: { A: { travel: { total: 40 } }, B: { travel: { total: 700 } } } };

test("the biggest edge of the coming gameweek leads, and later gameweeks are ignored", () => {
  const e = edges(data);
  assert.equal(e[0].team, "A"); assert.ok(e.every((x) => x.gw === 5));
  assert.ok(e.every((x, i) => i === 0 || e[i - 1].z >= x.z));
  assert.equal(e.filter((x) => x.team === "C" || x.team === "D").length, 0);   // equal sides: no edge
});
test("each side shows only its biggest edge in a fixture", () => assert.equal(new Set(edges(data).map((x) => x.team + x.opp)).size, edges(data).length));

test("a lagging results file cannot invent a rest edge: the fixture list's shorter rest wins", () => {
  assert.equal(edges(stale).find((x) => x.kind === "rest").g, 1);   // 11 v 3 days in the results file, but 4 v 3 once the fixture list is used
});
