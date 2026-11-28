// Match simulator: the scoreline comes from the Dixon-Coles grid; scorers, assists and cards are allocated from each player's season rates and an assumed lineup.
// Illustrative by design: lineups are unknown until about an hour before kickoff, and goal and card minutes are generic (there is no event-time data).
import { mulberry32 } from "./model.js";

function poisson(l, rnd) { const L = Math.exp(-l); let k = 0, p = 1; do { k++; p *= rnd(); } while (p > L); return k - 1; }
function picker(weights) { let s = 0; const c = weights.map((w) => (s += w)); return (rnd) => { const u = rnd() * s; let lo = 0, hi = c.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (c[m] < u) lo = m + 1; else hi = m; } return lo; }; }

function prepTeam(club, sim) {
  const sq = club.squad, st = sq.filter((p) => p.role === "start"), sb = sq.filter((p) => p.role === "sub"), sumS = (k, L) => L.reduce((a, p) => a + p[k], 0) || 1;
  // a goal goes to the assumed XI with probability `cover` (learned in the backtest: about 75%), otherwise to a substitute or an unexpected starter
  const mix = (k) => sq.map((p) => (p.role === "start" ? (p[k] / sumS(k, st)) * (sb.length ? sim.cover : 1) : (p[k] / sumS(k, sb)) * (1 - sim.cover)));
  const nz = (w) => { const t = w.reduce((a, b) => a + b, 0) || 1; return w.map((x) => x / t); };
  const ws = nz(mix("w")), wa = nz(mix("a")), ys = nz(sq.map((p) => p.y + 1e-9)), rs = nz(sq.map((p) => p.r + 1e-9));
  return { sq, club, ws, wa, ys, rs, scorer: picker(ws), assister: picker(wa), yellow: picker(ys), red: picker(rs) };
}
// Minutes: drawn from the league-wide distribution (API-Football events, data/minutes.json) when it exists, else a generic first/second-half split.
const cumMin = (d) => { let s = 0; return d.map((v) => (s += v)); };
function minuteOf(sim, type, rnd, second) {
  const d = sim.minutes?.[type]; if (!d) return rnd() < second ? 46 + Math.floor(rnd() * 45) : 1 + Math.floor(rnd() * 45);
  const c = cumMin(d), u = rnd() * c[c.length - 1]; let i = 0; while (i < c.length - 1 && c[i] < u) i++; return i + 1;
}
const quantileMin = (d, q) => { const c = cumMin(d); let i = 0; while (i < c.length - 1 && c[i] < q * c[c.length - 1]) i++; return i + 1; };

function playOne(G, H, A, sim, rnd, cum) {
  const u = rnd(); let lo = 0, hi = cum.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (cum[m] < u) lo = m + 1; else hi = m; }
  const n = G.length, goals = [Math.floor(lo / n), lo % n], teams = [H, A], events = [];
  teams.forEach((T, side) => {
    for (let g = 0; g < goals[side]; g++) {
      const s = T.scorer(rnd); let a = null;
      if (rnd() < sim.assisted) { for (let tries = 0; tries < 6 && (a === null || a === s); tries++) a = T.assister(rnd); if (a === s) a = null; }
      events.push({ min: minuteOf(sim, "goal", rnd, 0.55), side, type: "goal", p: s, a });
    }
    for (let c = poisson(T.club.yellowsPerMatch ?? 2, rnd); c > 0; c--) events.push({ min: minuteOf(sim, "yellow", rnd, 0.6), side, type: "yellow", p: T.yellow(rnd) });
    for (let c = poisson(T.club.redsPerMatch ?? 0.06, rnd); c > 0; c--) events.push({ min: minuteOf(sim, "red", rnd, 0.65), side, type: "red", p: T.red(rnd) });
  });
  return { goals, events: events.sort((x, y) => x.min - y.min) };
}
const cumOf = (G) => { const f = G.flat(); let s = 0; return f.map((v) => (s += v)); };

const pois = (k, m) => { let f = 1; for (let i = 2; i <= k; i++) f *= i; return Math.exp(-m) * Math.pow(m, k) / f; };
// Probability of exactly this game: the score from the grid, times for each goal its scorer and assister (or none), times the number of yellows and reds and who got them. Minutes are not included.
function gameProb(G, T, r, sim) {
  let detail = 1;
  T.forEach((t, side) => {
    const ev = r.events.filter((e) => e.side === side);
    ev.filter((e) => e.type === "goal").forEach((e) => { detail *= t.ws[e.p] * (e.a == null ? 1 - sim.assisted : (sim.assisted * t.wa[e.a]) / (1 - t.wa[e.p] || 1)); });
    [["yellow", t.club.yellowsPerMatch ?? 2, t.ys], ["red", t.club.redsPerMatch ?? 0.06, t.rs]].forEach(([k, m, w]) => { const L = ev.filter((e) => e.type === k); detail *= pois(L.length, m); L.forEach((e) => { detail *= w[e.p]; }); });
  });
  return { pScore: G[r.goals[0]][r.goals[1]], pGame: G[r.goals[0]][r.goals[1]] * detail };
}

export function simulateGame(G, homeClub, awayClub, sim, rnd) {
  const H = prepTeam(homeClub, sim), A = prepTeam(awayClub, sim), r = playOne(G, H, A, sim, rnd, cumOf(G)), T = [H, A];
  return { goals: r.goals, ...gameProb(G, T, r, sim), events: r.events.map((e) => ({ min: e.min, side: e.side, type: e.type, player: T[e.side].sq[e.p].name, assist: e.a == null ? null : T[e.side].sq[e.a].name })) };
}

// Many games: per-player chance to score, assist or be booked, plus team card totals. Same allocation as a single game.
export function simulateMany(G, homeClub, awayClub, sim, n = 4000, seed = 11) {
  const H = prepTeam(homeClub, sim), A = prepTeam(awayClub, sim), T = [H, A], cum = cumOf(G), rnd = mulberry32(seed);
  const stat = T.map((t) => ({ goal: t.sq.map(() => 0), assist: t.sq.map(() => 0), yellow: t.sq.map(() => 0), red: t.sq.map(() => 0), yellows: 0, goals: 0, unassisted: 0, anyRed: 0 }));
  let redGames = 0;
  for (let k = 0; k < n; k++) {
    const r = playOne(G, H, A, sim, rnd, cum), seen = T.map(() => ({ goal: new Set(), assist: new Set(), yellow: new Set(), red: new Set() })); let reds = 0;
    r.events.forEach((e) => {
      const s = stat[e.side], z = seen[e.side];
      if (e.type === "goal") { s.goals++; z.goal.add(e.p); if (e.a == null) s.unassisted++; else z.assist.add(e.a); }
      else if (e.type === "yellow") { s.yellows++; z.yellow.add(e.p); } else { z.red.add(e.p); reds++; }
    });
    seen.forEach((z, i) => { z.goal.forEach((p) => stat[i].goal[p]++); z.assist.forEach((p) => stat[i].assist[p]++); z.yellow.forEach((p) => stat[i].yellow[p]++); z.red.forEach((p) => stat[i].red[p]++); });
    if (reds) redGames++;
  }
  return { n, redGame: redGames / n, teams: T.map((t, i) => ({ players: t.sq.map((p, j) => ({ name: p.name, pos: p.pos, role: p.role, goal: stat[i].goal[j] / n, assist: stat[i].assist[j] / n, yellow: stat[i].yellow[j] / n })),
    goals: stat[i].goals / n, yellows: stat[i].yellows / n, unassisted: stat[i].goals ? stat[i].unassisted / stat[i].goals : 0 })) };
}

// Exact average over every possible game (no sampling noise). A team's goal count g comes from the grid; each goal is scored by player j with share ws[j] and assisted
// (never by the scorer) with share wa[j]; cards are Poisson, so a player is booked with chance 1-exp(-mean*share). Matches simulateMany as n grows (see the test).
export function exactAverage(G, homeClub, awayClub, sim) {
  const marg = [G.map((row) => row.reduce((a, b) => a + b, 0)), G[0].map((_, j) => G.reduce((a, row) => a + row[j], 0))];
  const nz = (w) => { const t = w.reduce((a, b) => a + b, 0) || 1; return w.map((x) => x / t); };
  let pNoRed = 1;
  const teams = [homeClub, awayClub].map((club, side) => {
    const T = prepTeam(club, sim), sq = T.sq, st = sq.filter((p) => p.role === "start"), sb = sq.filter((p) => p.role === "sub");
    const sum = (k, L) => L.reduce((a, p) => a + p[k], 0) || 1, mix = (k) => nz(sq.map((p) => (p.role === "start" ? (p[k] / sum(k, st)) * (sb.length ? sim.cover : 1) : (p[k] / sum(k, sb)) * (1 - sim.cover))));
    const ws = mix("w"), wa = mix("a"), ys = nz(sq.map((p) => p.y + 1e-9)), rs = nz(sq.map((p) => p.r + 1e-9));
    const atLeast = (q) => marg[side].reduce((a, pg, g) => a + pg * (1 - Math.pow(1 - q, g)), 0); // P(at least one of g goals has this property)
    const ym = club.yellowsPerMatch ?? 2, rm = club.redsPerMatch ?? 0.06; pNoRed *= Math.exp(-rm);
    return { goals: marg[side].reduce((a, pg, g) => a + pg * g, 0), yellows: ym, unassisted: 1 - sim.assisted,
      players: sq.map((p, j) => { const qa = sim.assisted * ws.reduce((a, w, s) => (s === j ? a : a + (w * wa[j]) / (1 - wa[s] || 1)), 0); return { name: p.name, pos: p.pos, role: p.role, goal: atLeast(ws[j]), assist: atLeast(qa), yellow: 1 - Math.exp(-ym * ys[j]) }; }) };
  });
  return { redGame: 1 - pNoRed, teams };
}

// The "average game" as a readable timeline: the likeliest score, each goal given to the likeliest scorer and assister, and the expected number of yellows to the most card-prone players.
// Deterministic, so it is a summary of the averages, not a random draw. Minutes are the league-wide quantiles of real goal and card times when minutes.json exists, else evenly spread.
export function typicalGame(agg, goals, minutes) {
  const events = [];
  agg.teams.forEach((t, side) => {
    const top = (k, skip) => [...t.players].filter((p) => p.name !== skip).sort((a, b) => b[k] - a[k]);
    const scorer = top("goal")[0], assister = top("assist", scorer?.name)[0];
    for (let g = 0; g < goals[side]; g++) events.push({ min: minutes?.goal ? quantileMin(minutes.goal, (g + 1) / (goals[side] + 1)) : Math.round((90 * (g + 1)) / (goals[side] + 1)) + (side ? 3 : 0), side, type: "goal", player: scorer.name, assist: t.unassisted < 0.5 ? assister.name : null });
    top("yellow").slice(0, Math.round(t.yellows)).forEach((p, i) => events.push({ min: minutes?.yellow ? quantileMin(minutes.yellow, (i + 1) / (Math.round(t.yellows) + 1)) : 30 + 22 * i + (side ? 7 : 0), side, type: "yellow", player: p.name }));
  });
  return { goals, events: events.sort((a, b) => a.min - b.min) };
}

// Chance of exactly a given game (the average timeline): same calculation as for a sampled game, with players looked up by name.
export function gameChance(G, homeClub, awayClub, sim, game) {
  const T = [prepTeam(homeClub, sim), prepTeam(awayClub, sim)], idx = (side, n) => T[side].sq.findIndex((p) => p.name === n);
  return gameProb(G, T, { goals: game.goals, events: game.events.map((e) => ({ side: e.side, type: e.type, p: idx(e.side, e.player), a: e.assist ? idx(e.side, e.assist) : null })) }, sim);
}
