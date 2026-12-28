// One summary per gameweek with at least one result: how often the frozen forecast backed the right outcome, against the bookmakers, and how the frozen average game did.
// Scores come from the results file, or from the same-day FPL feed (data.results) while that file lags. Bookmakers are compared only on matches that have their odds.
const outcome = (a, b) => (a > b ? 0 : a === b ? 1 : 2);
const top = (p) => p.indexOf(Math.max(...p));
const mean = (L) => (L.length ? L.reduce((s, x) => s + x, 0) / L.length : null);

export function recaps(data) {
  const fpl = new Map((data.results || []).map((r) => [`${r.gw}|${r.home}|${r.away}`, r]));
  return (data.gameweeks || []).map((g) => {
    const played = g.matches.map((m) => { const r = fpl.get(`${g.gw}|${m.home}|${m.away}`), score = m.score || r?.score; return score && { p: m.p, market: m.market, score, avg: r?.avg, y: outcome(...score) }; }).filter(Boolean);
    const odds = played.filter((m) => m.market), avg = played.filter((m) => m.avg), ll = (L, k) => mean(L.map((m) => -Math.log(Math.max(m[k][m.y], 1e-9))));
    return {
      gw: g.gw, played: played.length, total: g.matches.length,
      right: played.filter((m) => top(m.p) === m.y).length,
      odds: { n: odds.length, ours: odds.filter((m) => top(m.p) === m.y).length, books: odds.filter((m) => top(m.market) === m.y).length, llOurs: ll(odds, "p"), llBooks: ll(odds, "market") },
      avg: { n: avg.length, exact: avg.filter((m) => m.avg[0] === m.score[0] && m.avg[1] === m.score[1]).length, gd: avg.filter((m) => m.avg[0] - m.avg[1] === m.score[0] - m.score[1]).length, result: avg.filter((m) => outcome(...m.avg) === m.y).length },
    };
  }).filter((r) => r.played).sort((a, b) => b.gw - a.gw);
}
