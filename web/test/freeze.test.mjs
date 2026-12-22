import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

test("the freeze script gives every fixture a real score", () => {
  const squad = Array.from({ length: 14 }, (_, i) => ({ name: `P${i}`, pos: "MID", role: i < 11 ? "start" : "sub", w: 0.1, a: 0.05, y: 0.02, r: 0.001 }));
  const file = join(mkdtempSync(join(tmpdir(), "freeze-")), "data.json");
  writeFileSync(file, JSON.stringify({ dc: { rho: -0.06 }, sim: { cover: 0.75, assisted: 0.75 }, clubs: { A: { squad }, B: { squad } }, fixtures: [{ home: "A", away: "B", date: "2030-01-01", gw: 1, lambdaHome: 1.6, lambdaAway: 1.2 }] }));
  const out = JSON.parse(execFileSync(process.execPath, [new URL("../scripts/freeze.mjs", import.meta.url).pathname, file, "2029-01-01"]).toString());
  assert.ok(out.goals.every(Number.isInteger), JSON.stringify(out.goals));
});
