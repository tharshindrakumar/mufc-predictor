// Context gaps for the coming gameweek: for each fixture, which side the schedule favours, built from five stats (rest, fixture load, away miles travelled in the last 14 days,
// the trip to this game, and a European match within 4 days). Team quality is left out on purpose: the forecast already has it, and it would crown the strongest side every week.
// Only what affects this week counts (later fixtures do not). A gap counts only if it passes MIN; each counted gap is scaled by this week's typical gap of its kind and the scaled gaps are added.
// Context only: none of these stats has been shown to change results.
export const MIN = { rest: 2, load: 2, recent: 150, trip: 150, eu: 1 };
const CAP = 2.5, KINDS = ["rest", "load", "recent", "trip", "eu"];

// each stat as a gap that is positive when the HOME side is favoured, plus the sentence for whichever side is favoured
const STATS = {
  rest: (H, A) => [H.rest - A.rest, (f, o, a, b) => `${f} have ${a.rest} days' rest to ${o}'s ${b.rest}`],
  load: (H, A) => [A.load - H.load, (f, o, a, b) => `${f} have played ${a.load} games in 14 days to ${o}'s ${b.load}`],
  recent: (H, A) => [A.miles14 - H.miles14, (f, o, a, b) => `${f} travelled ${a.miles14} miles to away games in the last 14 days to ${o}'s ${b.miles14}`],
  trip: (H, A) => [A.trip - H.trip, (f, o, a, b) => `${o} travel ${b.trip} miles to this game`],
  eu: (H, A) => [A.eu - H.eu, (f, o) => `${o} have a European match within 4 days`],
};

export function edges(data) {
  const gw = Math.min(...data.fixtures.map((f) => f.gw ?? 99)), rows = [];
  for (const f of data.fixtures.filter((x) => x.gw === gw && x.ctx)) {
    // the results file can lag by days, so take the stricter of its all-competition numbers and the fixture list's league-only numbers
    const mix = (c, e) => ({ rest: Math.min(c?.rest_all ?? Infinity, e?.rest ?? Infinity), load: Math.max(c?.games_14d_all ?? 0, e?.load ?? 0), miles14: e?.miles14 ?? 0, trip: e?.trip ?? 0, eu: c?.eu_next4 ? 1 : 0 });
    const H = mix(f.ctx.home, f.edge?.home), A = mix(f.ctx.away, f.edge?.away); if (!Number.isFinite(H.rest) || !Number.isFinite(A.rest)) continue;
    rows.push({ f, H, A, gaps: Object.fromEntries(KINDS.map((k) => [k, STATS[k](H, A)[0]])) });
  }
  const rms = Object.fromEntries(KINDS.map((k) => [k, Math.sqrt(rows.reduce((s, r) => s + r.gaps[k] ** 2, 0) / (rows.length || 1)) || 1]));
  return rows.map(({ f, H, A, gaps }) => {
    const parts = KINDS.filter((k) => Math.abs(gaps[k]) >= MIN[k]).map((k) => ({ kind: k, z: Math.max(-CAP, Math.min(CAP, gaps[k] / rms[k])), gap: gaps[k] }));
    const score = parts.reduce((s, p) => s + p.z, 0), homeFav = score >= 0, [fav, opp, a, b] = homeFav ? [f.home, f.away, H, A] : [f.away, f.home, A, H];
    const mine = parts.filter((p) => (p.z >= 0) === homeFav).sort((x, y) => Math.abs(y.z) - Math.abs(x.z)).map((p) => ({ ...p, text: STATS[p.kind](homeFav ? H : A, homeFav ? A : H)[1](fav, opp, a, b) }));
    return { gw, home: f.home, away: f.away, team: parts.length && score !== 0 ? fav : null, opp, score: Math.abs(score), parts: mine };
  }).sort((x, y) => y.score - x.score);
}
