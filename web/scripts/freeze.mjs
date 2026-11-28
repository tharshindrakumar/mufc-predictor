// Prints the "average game" (the app's default simulator view) for every upcoming fixture as JSON lines, using the same code as the browser. Usage: node scripts/freeze.mjs <data.json> <YYYY-MM-DD>
import { readFileSync } from "node:fs";
import { scenario, summary, wdl } from "../src/model.js";
import { exactAverage, typicalGame } from "../src/sim.js";

const [file, today] = process.argv.slice(2), data = JSON.parse(readFileSync(file, "utf8"));
for (const fx of data.fixtures) {
  const H = data.clubs[fx.home], A = data.clubs[fx.away];
  if (fx.date < today || !H?.squad?.length || !A?.squad?.length || !data.sim) continue;
  const res = scenario({ lambdaHome: fx.lambdaHome, lambdaAway: fx.lambdaAway, rho: data.dc.rho, muHome: true }, { adv: 0, def: 0, inj: 0 });
  const [ph, pd, pa] = wdl(res.G), k = ph >= pd && ph >= pa ? "h" : pa >= pd ? "a" : "d", best = summary(res.G).best[k];
  const g = typicalGame(exactAverage(res.G, H, A, data.sim), [best.i, best.j], data.sim.minutes);
  console.log(JSON.stringify({ home: fx.home, away: fx.away, date: fx.date, gw: fx.gw, goals: g.goals, events: g.events }));
}
