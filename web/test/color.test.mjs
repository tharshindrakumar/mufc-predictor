import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { palette, contrast, CREAM, INK } from "../src/color.js";

const data = JSON.parse(readFileSync(new URL("../public/data.json", import.meta.url)));

test("every kit palette is readable: text on the hero, accent on cream, buttons, pitch dots and distinct bar segments", () => {
  for (const [name, col] of [["League", data.leagueColors], ...Object.entries(data.clubs).map(([n, c]) => [n, c.colors])]) {
    const p = palette(col);
    assert.ok(contrast(p.fg, p.hero) >= 4.5, `${name}: text on hero`);
    assert.ok(contrast(p.acc, CREAM) >= 3, `${name}: accent on cream`);
    assert.ok(contrast(p.pop, p.hero) >= 3, `${name}: trim on hero`);
    assert.ok(contrast(p.onPop, p.pop) >= 3.5 && contrast(p.onAcc, p.acc) >= 3.5, `${name}: button text`);
    assert.ok(contrast(p.dot, INK) >= 3, `${name}: pitch dots on the dark panel`);
    assert.ok(contrast(p.pop, p.loss) >= 1.3 && contrast(p.pop, p.draw) >= 1.3, `${name}: win segment stands out`);
  }
});
