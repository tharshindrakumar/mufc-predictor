// "Edges": situations in the coming gameweek where one side has a context advantage over its opponent: rest, fixture load, away miles travelled in the last 14 days, and the trip to this game.
// Only what affects this week counts: later fixtures (for example a long run of away games ahead) are not an advantage now.
// Each gap is scaled by this week's typical gap of the same kind, so different kinds can be ranked together. Context only: these are not forecasts.
// The smallest raw gap worth a headline; smaller ones are listed as small print only.
export const MIN = { rest: 2, load: 2, recent: 150, trip: 150 };

export function edges(data) {
  const gw = Math.min(...data.fixtures.map((f) => f.gw ?? 99)), fx = data.fixtures.filter((f) => f.gw === gw && f.ctx);
  const rows = []; // one entry per side per fixture and kind
  const add = (kind, team, opp, g, text) => { if (Number.isFinite(g)) rows.push({ kind, team, opp, g, text }); };
  for (const f of fx) {
    // the results file can lag by days, so take the stricter of its all-competition numbers and the fixture list's league-only numbers
    const mix = (c, e) => ({ rest: Math.min(c?.rest_all ?? Infinity, e?.rest ?? Infinity), load: Math.max(c?.games_14d_all ?? 0, e?.load ?? 0), miles14: e?.miles14 ?? 0, trip: e?.trip ?? 0 });
    const H = mix(f.ctx.home, f.edge?.home), A = mix(f.ctx.away, f.edge?.away); if (!Number.isFinite(H.rest) || !Number.isFinite(A.rest)) continue;
    for (const [t, o, a, b] of [[f.home, f.away, H, A], [f.away, f.home, A, H]]) {
      add("rest", t, o, a.rest - b.rest, `${t} have ${a.rest} days' rest against ${o}'s ${b.rest}`);
      add("load", t, o, b.load - a.load, `${t} have played ${a.load} games in 14 days against ${o}'s ${b.load}`);
      add("recent", t, o, b.miles14 - a.miles14, `${t} travelled ${a.miles14} miles to away games in the last 14 days, ${o} ${b.miles14}`);
      add("trip", t, o, b.trip - a.trip, `${o} travel ${b.trip} miles to this game, ${t} stay at home`);
    }
  }
  const rms = {};
  for (const kind of ["rest", "load", "recent", "trip"]) { const g = rows.filter((r) => r.kind === kind).map((r) => r.g); rms[kind] = Math.sqrt(g.reduce((s, x) => s + x * x, 0) / (g.length || 1)) || 1; }
  const out = rows.filter((r) => r.g > 0).map((r) => ({ ...r, z: r.g / rms[r.kind], gw, big: r.g >= MIN[r.kind] })).sort((x, y) => y.z - x.z);
  const seen = new Set(); // one edge per side per fixture: its biggest
  return out.filter((r) => { const k = r.team + r.opp; if (seen.has(k)) return false; seen.add(k); return true; });
}
