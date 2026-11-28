import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { accentFor, contrast, INK, CREAM } from "../src/color.js";

const data = JSON.parse(readFileSync(new URL("../public/data.json", import.meta.url)));

test("every club accent (and the league slate) keeps 3:1 contrast on both surfaces and readable button text", () => {
  for (const base of [data.leagueAccent, ...Object.values(data.clubs).map((c) => c.accent)]) {
    const { acc, on } = accentFor(base);
    assert.ok(contrast(acc, INK) >= 3 && contrast(acc, CREAM) >= 3, `${base} -> ${acc}`);
    assert.ok(contrast(acc, on) >= 3.5, `button text on ${acc}`);
  }
});
