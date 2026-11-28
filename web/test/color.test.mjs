import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { palette, contrast, CREAM } from "../src/color.js";


const data = JSON.parse(readFileSync(new URL("../public/data.json", import.meta.url)));

test("every club palette (and the league one) is readable: accent on cream, trim on the hero, button text, and the win segment stands out from the loss segment", () => {
  for (const [name, col] of [["League", data.leagueColors], ...Object.entries(data.clubs).map(([n, c]) => [n, c.colors])]) {
    const p = palette(col);
    assert.ok(contrast(p.acc, CREAM) >= 3, `${name}: accent on cream`);
    assert.ok(contrast(p.pop, p.hero) >= 4.5, `${name}: trim on hero`);
    assert.ok(contrast(p.dot, p.hero) >= 3, `${name}: pitch dots on hero`);
    assert.ok(contrast(CREAM, p.hero) >= 10, `${name}: text on hero`);
    assert.ok(contrast(p.onPop, p.pop) >= 3.5 && contrast(p.onAcc, p.acc) >= 3.5, `${name}: button text`);
    assert.ok(contrast(p.pop, p.loss) >= 1.5 && contrast(p.pop, p.draw) >= 1.5, `${name}: win segment must stand out from the loss segment on the hero`);
  }
});
