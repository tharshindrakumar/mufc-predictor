// "Edges": situations in the coming gameweek where one side has a context advantage over its opponent (rest, fixture load, away travel).
// Each gap is scaled by this week's typical gap of the same kind, so different kinds can be ranked together. Context only: these are not forecasts.
const KINDS = [
  { kind: "rest", gap: (a, b) => a.rest - b.rest, text: (a, b, t, o) => `${t} have ${a.rest} days' rest against ${o}'s ${b.rest}` },
  { kind: "load", gap: (a, b) => b.load - a.load, text: (a, b, t, o) => `${t} have played ${a.load} games in 14 days against ${o}'s ${b.load}` },
];

export function edges(data) {
  const gw = Math.min(...data.fixtures.map((f) => f.gw ?? 99)), fx = data.fixtures.filter((f) => f.gw === gw && f.ctx);
  const rows = []; // one entry per side per fixture and kind
  const add = (kind, team, opp, g, text) => { if (Number.isFinite(g)) rows.push({ kind, team, opp, g, text }); };
  for (const f of fx) {
    // the results file can lag by days, so take the stricter of its all-competition numbers and the fixture list's league-only numbers
    const mix = (c, e) => ({ rest: Math.min(c?.rest_all ?? Infinity, e?.rest ?? Infinity), load: Math.max(c?.games_14d_all ?? 0, e?.load ?? 0) });
    const H = mix(f.ctx.home, f.edge?.home), A = mix(f.ctx.away, f.edge?.away); if (!Number.isFinite(H.rest) || !Number.isFinite(A.rest)) continue;
    for (const [t, o, a, b] of [[f.home, f.away, H, A], [f.away, f.home, A, H]]) {
      for (const k of KINDS) add(k.kind, t, o, k.gap(a, b), k.text(a, b, t, o));
      const ta = data.clubs[t]?.travel?.total, tb = data.clubs[o]?.travel?.total;
      if (ta != null && tb != null) add("travel", t, o, tb - ta, `${t} travel ${ta} miles over their next four away games against ${o}'s ${tb}`);
    }
  }
  const rms = {};
  for (const kind of ["rest", "load", "travel"]) { const g = rows.filter((r) => r.kind === kind).map((r) => r.g); rms[kind] = Math.sqrt(g.reduce((s, x) => s + x * x, 0) / (g.length || 1)) || 1; }
  const out = rows.filter((r) => r.g > 0).map((r) => ({ ...r, z: r.g / rms[r.kind], gw })).sort((x, y) => y.z - x.z);
  const seen = new Set(); // one edge per side per fixture: its biggest
  return out.filter((r) => { const k = r.team + r.opp; if (seen.has(k)) return false; seen.add(k); return true; });
}
