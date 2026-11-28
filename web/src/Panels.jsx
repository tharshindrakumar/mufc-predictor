import { useEffect, useMemo, useState } from "react";
import { scenario, simulate } from "./model";

export const pct = (v, d = 1) => `${(v * 100).toFixed(d)}%`;
const mixFg = (n) => `color-mix(in srgb, var(--s-fg) ${n}%, transparent)`;
const ZERO = { adv: 0, def: 0, inj: 0 };

export function useScenario(data, fx, focus) {
  const [s, setS] = useState(ZERO);
  useEffect(() => setS(ZERO), [fx.home, fx.away]);   // new fixture, back to the fitted baseline
  const base = useMemo(() => ({ lambdaHome: fx.lambdaHome, lambdaAway: fx.lambdaAway, rho: data.dc.rho, muHome: focus === fx.home }), [data, fx, focus]);
  const res = useMemo(() => scenario(base, s), [base, s]);
  const baseline = useMemo(() => scenario(base, ZERO), [base]);
  const sim = useMemo(() => simulate(res.G, 10000, 7), [res]);
  return { s, set: (k, v) => setS((p) => ({ ...p, [k]: v })), reset: () => setS(ZERO), res, baseline, sim, data, fx, focus };
}

export const WDLBar = ({ p, h = "h-4" }) => (
  <div className={`flex gap-[2px] ${h} w-full`} role="img" aria-label={`Win ${pct(p[0])}, draw ${pct(p[1])}, loss ${pct(p[2])}`}>
    {[["var(--s-accent)", p[0]], ["var(--s-draw)", p[1]], ["var(--s-loss)", p[2]]].map(([c, v], i) => (
      <div key={i} style={{ flex: Math.max(v, 0.004), background: c, transition: "flex .25s" }} />
    ))}
  </div>
);

function Slider({ id, label, hint, value, min, max, step, fmt, onChange }) {
  return (
    <div className="mb-5">
      <div className="flex justify-between items-baseline gap-3">
        <label htmlFor={id} className="font-semibold text-sm">{label}</label>
        <output htmlFor={id} className="f-n text-sm font-bold">{fmt(value)}</output>
      </div>
      <input id={id} type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(+e.target.value)} />
      <p className="text-xs mt-1" style={{ color: mixFg(70) }}>{hint}</p>
    </div>
  );
}

export function Sandbox({ sc, cls = "" }) {
  const { s, set, reset, res, baseline, data, fx: f, focus } = sc, opp = focus === f.home ? f.away : f.home, av = data.clubs[focus]?.availability || [], avOpp = data.clubs[opp]?.availability || [], lm = data.clubs[focus]?.lastMatch, cardsA = data.clubs[focus]?.cards || [], cardsB = data.clubs[opp]?.cards || [];
  const [w, d, l] = res.mu, dw = (w - baseline.mu[0]) * 100;
  return (
    <div id="sandbox" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2 mb-6">
        <h2 className="f-d text-2xl md:text-3xl">Prediction sandbox</h2>
        <p className="f-n text-xs">{focus} {focus === f.home ? "v" : "at"} {opp}, GW{f.gw ?? "?"}, {f.date}</p>
      </div>
      <div className="grid md:grid-cols-2 gap-8">
        <div>
          <Slider id="adv" label="Home / away advantage" hint="Shifts the home side's scoring rate up or down. Positive favours the home team." value={s.adv} min={-0.3} max={0.3} step={0.01} fmt={(v) => `${v > 0 ? "+" : ""}${(v * 100).toFixed(0)}%`} onChange={(v) => set("adv", v)} />
          <Slider id="def" label="Opponent defensive rating" hint={`Stronger ${opp} defence lowers ${focus}'s expected goals.`} value={s.def} min={-1} max={1} step={0.05} fmt={(v) => (v > 0 ? "+" : "") + v.toFixed(2)} onChange={(v) => set("def", v)} />
          <Slider id="inj" label="Key squad injury impact" hint={`Your assumption: the model has no injury data. Cuts ${focus}'s attack up to 25%, lifts the opponent's up to 15%.`} value={s.inj} min={0} max={1} step={0.05} fmt={(v) => `${(v * 100).toFixed(0)}%`} onChange={(v) => set("inj", v)} />
          {data.snapshotDate && (
            <div className="text-xs mb-4" style={{ color: mixFg(80) }}>
              <p className="font-semibold">Public availability feed, {data.snapshotDate}</p>
              {[[focus, av], [opp, avOpp]].map(([t, L]) => <p key={t}>{t}: {L.length ? L.map((x) => `${x.player} (${x.status === "i" ? "injured" : x.status === "s" ? "suspended" : "doubt"}${x.chance != null ? `, ${x.chance}%` : ""})`).join(", ") : "no flagged players"}</p>)}
              {[[focus, cardsA], [opp, cardsB]].some(([, L]) => L.length) && <p>One booking from a ban ({data.bansRule?.target} yellows{data.bansRule?.nextGw && data.bansRule.nextGw <= 19 ? " before GW19" : ""}): {[[focus, cardsA], [opp, cardsB]].filter(([, L]) => L.length).map(([t, L]) => `${t}: ${L.map((x) => `${x.player} (${x.yellows})`).join(", ")}`).join("; ")}. A booking would rule the player out of the following game.</p>}
              {lm && <p>Last match, GW{lm.gw}: {lm.home} {lm.score[0]}-{lm.score[1]} {lm.away}{lm.xg[0] != null ? `, xG ${lm.xg[0].toFixed(2)} v ${lm.xg[1].toFixed(2)}` : ""}. {focus} XI: {lm.xi.join(", ")}.</p>}
              <p style={{ color: mixFg(60) }}>Reference only: the model does not use injuries or lineups yet.</p>
            </div>
          )}
          <button onClick={reset} className="f-n text-xs border border-[var(--s-line)] px-3 py-2 hover:bg-[var(--s-fg)] hover:text-[var(--s-bg)]">Reset to fitted baseline</button>
        </div>
        <div aria-live="polite" aria-atomic="true">
          <p className="text-xs mb-1" style={{ color: mixFg(70) }}>Win / draw / loss, {focus}</p>
          <p className="f-n text-2xl md:text-4xl font-bold leading-tight">{pct(w)} / {pct(d)} / {pct(l)}</p>
          <div className="my-4"><WDLBar p={res.mu} h="h-6" /></div>
          <p className="f-n text-lg font-semibold">xG: {res.muXG.toFixed(2)} vs {res.oppXG.toFixed(2)}</p>
          <p className="f-n text-xs mt-3" style={{ color: mixFg(70) }}>
            Fitted baseline win {pct(baseline.mu[0])}. Scenario {dw >= 0 ? "+" : ""}{dw.toFixed(1)} pp.<br />
            Exact from the Dixon-Coles component; the tracked ensemble in the gameweek table differs slightly.
          </p>
        </div>
      </div>
      <ContextTable sc={sc} />
    </div>
  );
}

const Card = ({ title, sub, cls, children }) => (
  <article className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 ${cls}`}>
    <h3 className="f-d text-lg">{title}</h3>
    <p className="text-xs mb-4" style={{ color: mixFg(70) }}>{sub}</p>
    {children}
  </article>
);

function Matrix({ sc }) {
  const { res, data, fx: f } = sc, N = 6, G = res.G, max = Math.max(...G.slice(0, N).flatMap((r) => r.slice(0, N)));
  let best = [0, 0]; G.forEach((r, i) => r.forEach((v, j) => { if (v > G[best[0]][best[1]]) best = [i, j]; }));
  const ab = (t) => t.slice(0, 3).toUpperCase();
  return (
    <div className="f-n text-xs">
      <table className="w-full text-center border-collapse" aria-label="Scoreline probabilities in percent: rows are home goals, columns are away goals">
        <thead><tr>
          <th scope="col" className="text-left font-normal py-1" style={{ color: mixFg(75) }}>{ab(f.home)}\{ab(f.away)}</th>
          {[...Array(N)].map((_, j) => <th scope="col" key={j} className="font-bold">{j}</th>)}
        </tr></thead>
        <tbody>{G.slice(0, N).map((r, i) => (
          <tr key={i}>
            <th scope="row" className="font-bold text-left">{i}</th>
            {r.slice(0, N).map((v, j) => (
              <td key={j} className="py-1.5" style={{ background: `color-mix(in srgb, var(--s-accent) ${Math.round((v / max) * 40)}%, transparent)`, outline: i === best[0] && j === best[1] ? "2px solid var(--s-fg)" : "none", outlineOffset: -2 }}>
                {v >= 0.01 ? (v * 100).toFixed(1) : ""}
              </td>
            ))}
          </tr>
        ))}</tbody>
      </table>
      <p className="mt-3" style={{ color: mixFg(70) }}>Cell = % chance of that scoreline. Most likely {best[0]}-{best[1]} ({pct(G[best[0]][best[1]])}). Low-score correction rho = {data.dc.rho.toFixed(3)}.</p>
    </div>
  );
}

function Monte({ sc }) {
  const { sim, res, fx, focus } = sc, mh = focus === fx.home, K = [...Array(9)].map((_, i) => i - 4);
  const get = (k) => (sim.gd[mh ? k : -k] || 0) / sim.n, vals = K.map(get), mx = Math.max(...vals), winMC = mh ? sim.wdl[0] : sim.wdl[2];
  const se = Math.sqrt((winMC * (1 - winMC)) / sim.n);
  return (
    <div className="f-n text-xs">
      <div className="flex items-end gap-1 h-28" role="img" aria-label="Distribution of goal difference over 10,000 simulated matches">
        {vals.map((v, i) => (
          <div key={i} className="flex-1 flex flex-col justify-end items-center h-full">
            <span className="text-xs">{(v * 100).toFixed(0)}</span>
            <div style={{ height: `${(v / mx) * 85}%`, background: K[i] > 0 ? "var(--s-accent)" : K[i] === 0 ? mixFg(40) : mixFg(85) }} className="w-full" />
          </div>
        ))}
      </div>
      <div className="flex gap-1 mt-1">{K.map((k) => <span key={k} className="flex-1 text-center font-bold">{k > 0 ? `+${k}` : k}</span>)}</div>
      <p className="mt-3" style={{ color: mixFg(70) }}>Goal difference for {focus}, 10,000 simulated matches (clipped to +/-4). Simulated win {pct(winMC)} +/- {pct(se)} v exact {pct(res.mu[0])}.</p>
    </div>
  );
}

function Metrics({ data }) {
  const m = data.backtest.models, rows = [["Our ensemble, no odds", m.ens_nomkt], ["Bookmaker odds", m.mkt], ["Always guess the average", m.prior]], c = data.backtest.calibration;
  return (
    <div className="f-n text-xs">
      <table className="w-full text-left" aria-label="Backtest log-loss, Brier score and accuracy by model">
        <thead><tr style={{ color: mixFg(70) }}><th className="pb-1 font-normal">Model</th><th className="font-normal text-right">Brier</th><th className="font-normal text-right">Log-loss</th></tr></thead>
        <tbody>{rows.map(([n, v], i) => (
          <tr key={n} className={i === 0 ? "font-bold" : ""} style={{ borderTop: `1px solid ${mixFg(30)}` }}><td className="py-1.5">{n}</td><td className="text-right">{v.brier.toFixed(3)}</td><td className="text-right">{v.logloss.toFixed(3)}</td></tr>
        ))}</tbody>
      </table>
      <svg viewBox="0 0 120 120" className="w-28 h-28 mt-3 mx-auto" role="img" aria-label="Calibration: predicted versus actual home-win rate">
        <line x1="10" y1="110" x2="110" y2="10" stroke="currentColor" strokeOpacity=".4" />
        {c.pred.map((p, i) => <circle key={i} cx={10 + p * 100} cy={110 - c.actual[i] * 100} r={2 + Math.sqrt(c.n[i]) / 6} fill="var(--s-accent)" />)}
      </svg>
      <p className="mt-2" style={{ color: mixFg(70) }}>Chart: across = predicted home-win chance, up = how often it happened; dots on the line mean honest probabilities. Walk-forward, {data.backtest.n.toLocaleString()} matches, seasons {data.backtest.seasons[0]} to {data.backtest.seasons.at(-1)}. Brier is the 3-outcome sum of squares. Bookmakers still lead.</p>
    </div>
  );
}

export function Validation({ sc, cardCls = "", gridCls = "" }) {
  return (
    <section id="validation" aria-labelledby="validation-h" className={`grid md:grid-cols-3 ${gridCls}`}>
      <h2 id="validation-h" className="sr-only">Model checks for this fixture</h2>
      <Card title="Dixon-Coles scoreline matrix" sub="Poisson goals with the low-score correction" cls={cardCls}><Matrix sc={sc} /></Card>
      <Card title="10,000-run Monte Carlo" sub="Browser simulation of the same scoreline grid" cls={cardCls}><Monte sc={sc} /></Card>
      <Card title="Backtested metrics" sub="Out-of-sample, never tuned on test season" cls={cardCls}><Metrics data={sc.data} /></Card>
    </section>
  );
}

/* Every Premier League match in the logged gameweeks: frozen pre-kickoff probabilities, plus the result once played. */
export function Gameweeks({ data, cls = "", focus = null }) {
  const gws = data.gameweeks || [];
  const first = gws.find((g) => g.matches.some((m) => !m.score)) || gws.at(-1);
  const [sel, setSel] = useState(first?.gw);
  if (!gws.length) return null;
  const cur = gws.find((g) => g.gw === sel) || gws[0], settled = cur.matches.filter((m) => m.score);
  const hit = settled.filter((m) => { const [h, a] = m.score, pick = m.p.indexOf(Math.max(...m.p)); return pick === (h > a ? 0 : h === a ? 1 : 2); }).length;
  return (
    <section id="gameweeks" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-3 mb-4">
        <h2 className="f-d text-2xl md:text-3xl">Every match, gameweek by gameweek</h2>
        <div className="flex gap-1 flex-wrap" role="group" aria-label="Gameweek">
          {gws.map((g) => (
            <button key={g.gw} aria-pressed={g.gw === cur.gw} onClick={() => setSel(g.gw)} className={`f-n text-xs px-3 py-2 min-h-9 border border-[var(--s-line)] ${g.gw === cur.gw ? "bg-[var(--s-fg)] text-[var(--s-bg)] font-bold" : ""}`}>GW{g.gw}</button>
          ))}
        </div>
      </div>
      <p className="text-xs mb-4" style={{ color: mixFg(70) }}>Model probabilities saved before kickoff (no bookmaker odds used). {settled.length ? `${hit} of ${settled.length} played matches called correctly by the top pick.` : "Results appear after full time."}</p>
      <div className="grid gap-1.5">
        {cur.matches.map((m) => (
          <div key={m.home + m.away} className={`grid grid-cols-[1fr_auto_1fr] md:grid-cols-[1fr_2fr_1fr_auto] items-center gap-x-3 gap-y-1 py-2 px-2 ${focus && (m.home === focus || m.away === focus) ? "outline outline-2 outline-[var(--s-line)]" : "border-b"}`} style={{ borderColor: mixFg(25) }}>
            <span className="text-right font-semibold text-sm">{m.home}</span>
            <div className="col-span-3 md:col-span-1 order-last md:order-none"><WDLBar p={m.p} h="h-3.5" />{m.market && <div className="mt-1" title="Bookmakers (margin removed)"><WDLBar p={m.market} h="h-1.5" /></div>}</div>
            <span className="font-semibold text-sm">{m.away}</span>
            <span className="f-n text-xs text-right min-w-24 hidden md:block" style={{ color: mixFg(85) }}>{m.score ? `${m.score[0]}-${m.score[1]}` : m.date.slice(5)}<br />{pct(m.p[0], 0)} / {pct(m.p[1], 0)} / {pct(m.p[2], 0)}</span>
            <span className="f-n text-xs md:hidden col-span-3" style={{ color: mixFg(70) }}>{m.date} {m.score ? `| result ${m.score[0]}-${m.score[1]}` : ""} | {pct(m.p[0], 0)} / {pct(m.p[1], 0)} / {pct(m.p[2], 0)}</span>
          </div>
        ))}
      </div>
      <p className="f-n text-xs mt-3" style={{ color: mixFg(70) }}>Thick bar: model (home win, draw, away win; home win in the accent colour). Thin bar: bookmakers, when their odds are available.</p>
      <SeasonRecord data={data} />
    </section>
  );
}

/* Season by season: the current season is live, finished seasons stay as history. Model v bookmaker on log loss. */
function SeasonRecord({ data }) {
  const S = data.seasons || [], [i, setI] = useState(0);
  if (!S.length) return null;
  const s = S[i] || S[0], gap = s.settled ? s.model.ll - s.market.ll : 0;
  const Tile = ({ k, v, sub }) => <div className="p-3" style={{ border: `1px solid ${mixFg(35)}` }}><p className="text-xs" style={{ color: mixFg(70) }}>{k}</p><p className="f-n text-2xl font-bold">{v}</p><p className="text-xs" style={{ color: mixFg(70) }}>{sub}</p></div>;
  return (
    <div className="mt-8 pt-6" style={{ borderTop: `1px solid ${mixFg(30)}` }}>
      <div className="flex flex-wrap items-baseline justify-between gap-3 mb-3">
        <h3 className="f-d text-xl">Model v bookmaker, season by season</h3>
        <div className="flex gap-1 flex-wrap" role="group" aria-label="Season">
          {S.map((x, k) => <button key={x.label} aria-pressed={k === i} onClick={() => setI(k)} className={`f-n text-xs px-3 py-2 min-h-9 border border-[var(--s-line)] ${k === i ? "bg-[var(--s-fg)] text-[var(--s-bg)] font-bold" : ""}`}>{x.label} {x.current ? "live" : "history"}</button>)}
        </div>
      </div>
      {!s.settled ? <p className="text-sm">No matches scored yet. {s.logged} predictions are saved before kickoff and get scored after full time.</p> : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            <Tile k="Model log-loss" v={s.model.ll.toFixed(3)} sub={`Brier ${s.model.brier.toFixed(3)}, accuracy ${pct(s.model.acc, 0)}`} />
            <Tile k="Bookmaker log-loss" v={s.market.ll.toFixed(3)} sub={`Brier ${s.market.brier.toFixed(3)}, accuracy ${pct(s.market.acc, 0)}`} />
            <Tile k={gap < 0 ? "Model ahead by" : "Bookmakers ahead by"} v={Math.abs(gap).toFixed(3)} sub="log-loss, lower is better" />
            <Tile k="Closer match by match" v={`${s.closer} / ${s.settled}`} sub="matches where the model's probability for the result was higher" />
          </div>
          <div className="tscroll overflow-x-auto mt-3"><table className="f-n text-xs w-full"><thead><tr style={{ color: mixFg(70) }}><th className="text-left font-normal py-1">Gameweek</th><th className="text-right font-normal">Matches</th><th className="text-right font-normal">Model</th><th className="text-right font-normal">Bookmakers</th><th className="text-right font-normal">Closer</th></tr></thead>
            <tbody>{s.weeks.map((w) => <tr key={w.gw} style={{ borderTop: `1px solid ${mixFg(25)}` }}><td className="py-1">GW{w.gw}</td><td className="text-right">{w.n}</td><td className="text-right">{w.model.toFixed(3)}</td><td className="text-right">{w.market.toFixed(3)}</td><td className="text-right">{w.model < w.market ? "Model" : "Bookmakers"}</td></tr>)}</tbody></table></div>
        </>
      )}
      <p className="f-n text-xs mt-3" style={{ color: mixFg(70) }}>Bookmaker line is Pinnacle (else Bet365) odds from the results file. {s.current ? "Season in progress: treat as noise until about 60 matches." : "Season complete, kept as history."}</p>
    </div>
  );
}

/* Odd factors: the fun side project. Do weather, rest, a blockbuster game launch, Christmas... move results beyond what the bookmakers already price in? */
const ODD = { game_window: "Big game release window (GTA, RDR2, EA FC)", game_w: "Game-release closeness", xmas: "Christmas period", windy: "Windy day", cold: "Cold day", rainy: "Rainy day", derby: "Local derby",
  home_short_rest: "Home side on short rest", away_short_rest: "Away side on short rest", evening_ko: "Evening kickoff", travel_km: "Travel distance", temp: "Temperature", rain: "Rainfall", wind: "Wind speed",
  home_new_mgr: "Home side: new manager (45 days)", away_new_mgr: "Away side: new manager (45 days)", home_long_mgr: "Home manager 4+ years in post", away_long_mgr: "Away manager 4+ years in post",
  home_euro_soon: "Home side has Europe within 4 days", away_euro_soon: "Away side has Europe within 4 days", home_euro_trip: "Home side just back from a European away trip", away_euro_trip: "Away side just back from a European away trip",
  home_post_break: "Home side back from an international break", away_post_break: "Away side back from an international break", home_vs_lowblock: "Home side faces a low block", home_lowblock_struggler: "Home side vs low block, usually struggles",
  home_revenge: "Home side revenge game (lost by 3+ last time)", away_revenge: "Away side revenge game (lost by 3+ last time)", fullmoon: "Full moon", fri13: "Friday the 13th", clock_change: "Clock-change weekend",
  h_bogey: "Home side's bogey-team record", h_unbeaten: "Home side unbeaten run", a_unbeaten: "Away side unbeaten run", h_winless: "Home side winless run", a_winless: "Away side winless run", d_games_7d_all: "Games in 7 days gap (incl. Europe)",
  hour: "Kickoff hour", dow: "Day of week", month: "Month", d_rest: "Rest-day gap", d_games_14d: "Fixture-load gap", ref_homewin: "Referee home-win rate", ref_cards: "Referee card rate" };
export function OddFactors({ data, cls = "" }) {
  const T = data.odd?.tests; if (!T?.length) return null;
  const rows = [...T].sort((a, b) => a.p - b.p), k = rows.length, thr = 0.05 / k, mx = Math.max(-Math.log10(rows[0].p), -Math.log10(thr)) * 1.1, X = (p) => Math.min((-Math.log10(Math.max(p, 1e-12)) / mx) * 100, 100);
  const ok = rows.filter((r) => r.p_bonferroni < 0.05).length, g = rows.find((r) => r.variable === "game_window");
  return (
    <section id="odd" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 className="f-d text-2xl md:text-3xl">Odd factors (just for fun)</h2>
      <p className="text-sm mb-1" style={{ color: mixFg(80) }}>Do things like weather, rest or a blockbuster game launch change results beyond what bookmakers already expected? {k} ideas tested on {data.odd.n.toLocaleString()} league matches.</p>
      <p className="text-sm mb-4"><b>{ok} survive</b> the multiple-testing correction.{g ? ` The game-release window (the "GTA effect") is worth ${g["effect(pts or rho)"] > 0 ? "+" : ""}${g["effect(pts or rho)"].toFixed(2)} points a match, p = ${g.p.toFixed(2)}: nothing there yet.` : ""}</p>
      <p className="text-xs mb-3 flex gap-4 flex-wrap" style={{ color: mixFg(80) }}><span>Thin line: raw p = 0.05</span><span>Thick line: corrected threshold</span><span>Longer bar = stronger evidence</span></p>
      <div className="grid gap-2">{rows.map((r) => (
        <div key={r.variable} className="grid grid-cols-[150px_1fr] md:grid-cols-[250px_1fr] items-center gap-3 text-sm" title={`${ODD[r.variable] || r.variable}: effect ${r["effect(pts or rho)"].toFixed(3)}, p = ${r.p.toFixed(3)}, corrected p = ${r.p_bonferroni.toFixed(2)}`}>
          <span className={r.variable === "game_window" ? "font-bold" : ""}>{ODD[r.variable] || r.variable}</span>
          <span className="relative h-3.5 flex items-center"><i className="block h-full" style={{ width: `${X(r.p)}%`, background: "var(--s-accent)" }} /><u className="absolute -top-1 -bottom-1 w-0 border-l" style={{ left: `${X(0.05)}%`, borderColor: mixFg(70) }} /><s className="absolute -top-1 -bottom-1 w-0 border-l-2" style={{ left: `${X(thr)}%`, borderColor: "var(--s-fg)" }} /></span>
        </div>))}</div>
      <p className="text-xs mt-4" style={{ color: mixFg(75) }}>Treat a single raw p-value as a lead, not a finding: with {k} tests, about {(0.05 * k).toFixed(0)} will look significant by chance.</p>
    </section>
  );
}

/* Tested context for this fixture: shown for interest, not used by the forecast (ablate.py found no group of these improved the forecasts). */
function ContextTable({ sc }) {
  const { fx, focus, data } = sc, c = fx.ctx; if (!c) return null;
  const home = focus === fx.home, A = (home ? c.home : c.away) || {}, B = (home ? c.away : c.home) || {}, opp = home ? fx.away : fx.home;
  const rA = data.clubs[focus]?.rotation, rB = data.clubs[opp]?.rotation, n = (v, d = 0) => (v == null ? "n/a" : Number(v).toFixed(d)), yes = (v) => (v == null ? "n/a" : v > 0 ? "Yes" : "No");
  const mgr = (x) => (x.mgr_days == null ? "n/a" : `${Math.round(x.mgr_days)} days${x.mgr_n != null && x.mgr_n < 6 ? `, league match ${x.mgr_n + 1} in charge` : ""}`);
  const lb = (x) => (x.park_gap == null ? "n/a" : `${x.park_gap > 0 ? "+" : ""}${x.park_gap.toFixed(2)}, ${x.park_gap < -0.05 ? "weaker" : x.park_gap > 0.05 ? "stronger" : "about average"}`);
  const rows = [["Manager in charge for", mgr(A), mgr(B)], ["Games in last 7 / 14 days, league and Europe", `${n(A.games_7d_all)} / ${n(A.games_14d_all)}`, `${n(B.games_7d_all)} / ${n(B.games_14d_all)}`],
    ["European match in the next 4 days (rotation risk)", yes(A.eu_next4), yes(B.eu_next4)], ["Back from an international break", yes(A.post_break), yes(B.post_break)],
    ["Changes to the XI in the last match", rA ? `${rA.changes} of 11` : "n/a", rB ? `${rB.changes} of 11` : "n/a"], ["Record v low-block sides, points above Elo expectation", lb(A), lb(B)],
    ["Unbeaten / winless run", `${n(A.unbeaten)} / ${n(A.winless)}`, `${n(B.unbeaten)} / ${n(B.winless)}`]];
  return (
    <div className="mt-6 overflow-x-auto"><table className="f-n text-xs w-full" aria-label="Context for this fixture">
      <caption className="text-left font-semibold mb-1">Context for this fixture <span className="font-normal" style={{ color: mixFg(75) }}>(tested, not used by the forecast)</span></caption>
      <thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Factor</th><th scope="col" className="text-left font-normal">{focus}</th><th scope="col" className="text-left font-normal">{opp}</th></tr></thead>
      <tbody>{rows.map(([k, a, b]) => <tr key={k} style={{ borderTop: `1px solid ${mixFg(25)}` }}><th scope="row" className="text-left font-normal py-1 pr-3">{k}</th><td className="pr-3">{a}</td><td>{b}</td></tr>)}</tbody></table></div>
  );
}

/* Did the new ideas help the model? An honest negative result. */
export function Ablation({ data, cls = "" }) {
  const a = data.ablation; if (!a?.groups) return null;
  const names = { managers: "Manager tenure and bounce", europe_rotation: "Europe, rotation and congestion", style_bogey_revenge: "Low-block style, bogey teams, revenge", streaks: "Unbeaten and winless runs" };
  return (
    <section id="ablation" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 className="f-d text-2xl md:text-3xl">Did the new ideas improve the forecasts?</h2>
      <p className="text-sm mb-4" style={{ color: mixFg(80) }}>Each group was added to the model and tested on {a.logit.n.toLocaleString()} unseen matches. A negative number would mean better forecasts (log-loss change, plus or minus one standard error).</p>
      <div className="overflow-x-auto"><table className="f-n text-xs w-full" aria-label="Effect of adding each group of inputs on forecast error">
        <thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Group</th><th scope="col" className="text-right font-normal">Extra inputs</th><th scope="col" className="text-right font-normal">Logistic</th><th scope="col" className="text-right font-normal">Boosting</th></tr></thead>
        <tbody>{Object.entries(a.groups).map(([k, v]) => <tr key={k} style={{ borderTop: `1px solid ${mixFg(25)}` }}><th scope="row" className="text-left font-normal py-1.5 pr-3">{names[k] || k}</th><td className="text-right">{v.n_inputs}</td>
          <td className="text-right">{v.logit.diff >= 0 ? "+" : ""}{v.logit.diff.toFixed(4)} ± {v.logit.se.toFixed(4)}</td><td className="text-right">{v.gbm.diff >= 0 ? "+" : ""}{v.gbm.diff.toFixed(4)} ± {v.gbm.se.toFixed(4)}</td></tr>)}
          <tr style={{ borderTop: `2px solid ${mixFg(60)}` }} className="font-bold"><th scope="row" className="text-left py-1.5 pr-3">All together</th><td className="text-right">{a.logit.n_inputs[1] - a.logit.n_inputs[0]}</td><td className="text-right">+{a.logit.diff.toFixed(4)} ± {a.logit.se.toFixed(4)}</td><td className="text-right">+{a.gbm.diff.toFixed(4)} ± {a.gbm.se.toFixed(4)}</td></tr></tbody></table></div>
      <p className="text-sm mt-3"><b>Verdict:</b> none of them helped, and adding them all made the logistic model clearly worse. The live forecast does not use them. They stay as context and as odd factors above.</p>
    </section>
  );
}

/* The favourite club's record against low blocks, from the data. */
export function LowBlock({ data, cls = "" }) {
  const L = data.favouriteLowBlock; if (!L?.sinceLow) return null;
  const pc = (x) => `${Math.round(x * 100)}%`, row = (label, r) => r && <tr key={label} style={{ borderTop: `1px solid ${mixFg(25)}` }}><th scope="row" className="text-left font-normal py-1.5 pr-3">{label}</th><td className="text-right">{r.n}</td><td className="text-right">{pc(r.w)} / {pc(r.d)} / {pc(r.l)}</td><td className="text-right">{r.pts.toFixed(2)}</td><td className="text-right">{r.exp.toFixed(2)}</td></tr>;
  const gap = L.sinceLow.pts - L.sinceLow.exp;
  return (
    <section id="lowblock" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 className="f-d text-2xl md:text-3xl">Do {L.team} struggle against low blocks?</h2>
      <p className="text-sm mb-4" style={{ color: mixFg(80) }}>A low block here means an opponent whose recent shots conceded outweigh the shots it takes by more than 10%. It is a shot-based label, so it flags sitting-deep teams but may miss a tactically organised one.</p>
      <div className="overflow-x-auto"><table className="f-n text-xs w-full" aria-label="Record against low-block opponents">
        <thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Opponent type</th><th scope="col" className="text-right font-normal">Matches</th><th scope="col" className="text-right font-normal">Win / draw / loss</th><th scope="col" className="text-right font-normal">Points a match</th><th scope="col" className="text-right font-normal">Bookmakers expected</th></tr></thead>
        <tbody>{row("Low block, all seasons", L.allLow)}{row("Low block, since 2022/23", L.sinceLow)}{row("Extreme low block, all seasons", L.extreme)}{row("Everyone else, since 2022/23", L.sinceOther)}</tbody></table></div>
      <p className="text-sm mt-3"><b>Verdict:</b> {gap < -0.15 ? "there is some sign of underperformance, but" : "no evidence of a problem."} Since 2022/23 they take {L.sinceLow.pts.toFixed(2)} points a match against these sides, against {L.sinceLow.exp.toFixed(2)} expected by the bookmakers. They look worse against everyone else. Losing to a low block is memorable, which makes it feel more common than it is.</p>
    </section>
  );
}
