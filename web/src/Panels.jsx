import { useEffect, useMemo, useState } from "react";
import { edges } from "./edges";
import { recaps } from "./recap";
import { averageScore, mulberry32, scenario, simulate, summary, topScores, wdl } from "./model";
import { simulateGame, exactAverage, typicalGame, gameChance } from "./sim";

export const pct = (v, d = 1) => `${(v * 100).toFixed(d)}%`;
const mixFg = (n) => `color-mix(in srgb, var(--s-fg) ${n}%, transparent)`;
const ZERO = { adv: 0, def: 0, own: 0, opp: 0 };

/* A closed "Limits" dropdown for every feature: what it cannot do. */
export function Limits({ items }) {
  return (
    <details className="mt-4 text-sm">
      <summary className="f-n text-sm cursor-pointer min-h-10 flex items-center">Limits of this feature</summary>
      <ul className="list-disc pl-5 space-y-1 mt-1">{items.map((t) => <li key={t}>{t}</li>)}</ul>
    </details>
  );
}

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
      <p className="text-sm mt-1" style={{ color: mixFg(70) }}>{hint}</p>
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
        <p className="f-n text-sm">{focus} {focus === f.home ? "v" : "at"} {opp}, GW{f.gw ?? "?"}, {f.date}</p>
      </div>
      <div className="grid md:grid-cols-2 gap-8">
        <div>
          <Slider id="adv" label="Home / away advantage" hint="Shifts the home side's scoring rate up or down. Positive favours the home team." value={s.adv} min={-0.3} max={0.3} step={0.01} fmt={(v) => `${v > 0 ? "+" : ""}${(v * 100).toFixed(0)}%`} onChange={(v) => set("adv", v)} />
          <Slider id="def" label="Opponent defensive rating" hint={`Stronger ${opp} defence lowers ${focus}'s expected goals.`} value={s.def} min={-1} max={1} step={0.05} fmt={(v) => (v > 0 ? "+" : "") + v.toFixed(2)} onChange={(v) => set("def", v)} />
          <Slider id="own" label={`${focus}: usual starters missing`} hint={`Each one lowers ${focus}'s goal difference by about 0.08 goals, measured over 1,675 matches. Feed: ${data.clubs[focus]?.missingStarters ?? "n/a"} of the last XI flagged unavailable.`} value={s.own} min={0} max={5} step={1} fmt={(v) => String(v)} onChange={(v) => set("own", v)} />
          <Slider id="oppmiss" label={`${opp}: usual starters missing`} hint={`Same effect for the opponent. Feed: ${data.clubs[opp]?.missingStarters ?? "n/a"} of the last XI flagged unavailable.`} value={s.opp} min={0} max={5} step={1} fmt={(v) => String(v)} onChange={(v) => set("opp", v)} />
          {data.snapshotDate && (
            <details className="text-sm mb-4" style={{ color: mixFg(80) }}>
              <summary className="font-semibold cursor-pointer min-h-10 flex items-center">Injuries, bans and last match (public feed, {data.snapshotDate})</summary>
              {[[focus, av], [opp, avOpp]].map(([t, L]) => <p key={t}>{t}: {L.length ? L.map((x) => `${x.player} (${x.status === "i" ? "injured" : x.status === "s" ? "suspended" : "doubt"}${x.chance != null ? `, ${x.chance}%` : ""})`).join(", ") : "no flagged players"}</p>)}
              {[[focus, cardsA], [opp, cardsB]].some(([, L]) => L.length) && <p>One booking from a ban ({data.bansRule?.target} yellows{data.bansRule?.nextGw && data.bansRule.nextGw <= 19 ? " before GW19" : ""}): {[[focus, cardsA], [opp, cardsB]].filter(([, L]) => L.length).map(([t, L]) => `${t}: ${L.map((x) => `${x.player} (${x.yellows})`).join(", ")}`).join("; ")}.</p>}
              {lm && <p>Last match, GW{lm.gw}: {lm.home} {lm.score[0]}-{lm.score[1]} {lm.away}{lm.xg[0] != null ? `, xG ${lm.xg[0].toFixed(2)} v ${lm.xg[1].toFixed(2)}` : ""}. {focus} XI: {lm.xi.join(", ")}.</p>}
              <p style={{ color: mixFg(60) }}>Reference only: the fitted forecast does not use injuries or lineups. The missing-starter sliders apply the measured average effect.</p>
            </details>
          )}
          <button onClick={reset} className="f-n text-sm border border-[var(--s-line)] px-3 py-2 hover:bg-[var(--s-fg)] hover:text-[var(--s-bg)]">Reset to fitted baseline</button>
        </div>
        <div aria-live="polite" aria-atomic="true">
          <p className="text-sm mb-1" style={{ color: mixFg(70) }}>Win / draw / loss, {focus}</p>
          <p className="f-n text-2xl md:text-4xl font-bold leading-tight">{pct(w)} / {pct(d)} / {pct(l)}</p>
          <div className="my-4"><WDLBar p={res.mu} h="h-6" /></div>
          <p className="f-n text-lg font-semibold">xG: {res.muXG.toFixed(2)} vs {res.oppXG.toFixed(2)}</p>
          <Outcomes sc={sc} />
          <p className="f-n text-sm mt-3" style={{ color: mixFg(70) }}>
            Fitted baseline win {pct(baseline.mu[0])}. Scenario {dw >= 0 ? "+" : ""}{dw.toFixed(1)} pp.<br />
            Exact from the Dixon-Coles component; the tracked ensemble in the gameweek table differs slightly.
          </p>
        </div>
      </div>
      <ContextTable sc={sc} />
      <Limits items={["The home/away and defence sliders are your assumptions, not learned from data. The missing-starter sliders use one average effect (about 0.08 goals per usual starter, measured over 1,675 matches in 2020/21 to now): it ignores who is missing, apart from that a usual starter is someone who played 60+ minutes in at least 6 of the last 10, and absences were guessed from 0 minutes played.", "Bookmakers already price injuries: after their odds, missing starters explained nothing more (p=0.53). The availability feed is reference only and does not change the forecast.","Travel is straight-line, one way, from ground to ground for each club's next four away games. Real routes, flights and overnight stays are not counted, and it is not used by the forecast.", "Nothing here beats the bookmakers: in the backtest their odds scored better than this model."]} />
    </div>
  );
}

const Card = ({ title, sub, cls, children }) => (
  <article className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 ${cls}`}>
    <h3 className="f-d text-lg">{title}</h3>
    <p className="text-sm mb-4" style={{ color: mixFg(70) }}>{sub}</p>
    {children}
  </article>
);

function Matrix({ sc }) {
  const { res, data, fx: f } = sc, N = 6, G = res.G, max = Math.max(...G.slice(0, N).flatMap((r) => r.slice(0, N)));
  let best = [0, 0]; G.forEach((r, i) => r.forEach((v, j) => { if (v > G[best[0]][best[1]]) best = [i, j]; }));
  const ab = (t) => t.slice(0, 3).toUpperCase();
  return (
    <div className="f-n text-sm">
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
      <p className="mt-3" style={{ color: mixFg(70) }}>Cell = % chance of that scoreline. The single likeliest is {best[0]}-{best[1]} at only {pct(G[best[0]][best[1]])}, so the likeliest score for each result (above) says more. Low-score correction rho = {data.dc.rho.toFixed(3)}.</p>
      <Limits items={["Dixon-Coles assumes the two teams' goals are independent Poisson counts, apart from a small correction for 0-0, 1-0, 0-1 and 1-1.", "The grid stops at 10 goals a side, and ratings come from past results only (no squad, tactics or lineup).", "The single likeliest score is usually 1-1 even when it is only about 11% likely, so read the whole grid."]} />
    </div>
  );
}

function Monte({ sc }) {
  const { sim, res, fx, focus } = sc, mh = focus === fx.home, K = [...Array(9)].map((_, i) => i - 4);
  const get = (k) => (sim.gd[mh ? k : -k] || 0) / sim.n, vals = K.map(get), mx = Math.max(...vals), winMC = mh ? sim.wdl[0] : sim.wdl[2];
  const se = Math.sqrt((winMC * (1 - winMC)) / sim.n);
  return (
    <div className="f-n text-sm">
      <div className="flex items-end gap-1 h-28" role="img" aria-label="Distribution of goal difference over 10,000 simulated matches">
        {vals.map((v, i) => (
          <div key={i} className="flex-1 flex flex-col justify-end items-center h-full">
            <span className="text-sm">{(v * 100).toFixed(0)}</span>
            <div style={{ height: `${(v / mx) * 85}%`, background: K[i] > 0 ? "var(--s-accent)" : K[i] === 0 ? mixFg(40) : mixFg(85) }} className="w-full" />
          </div>
        ))}
      </div>
      <div className="flex gap-1 mt-1">{K.map((k) => <span key={k} className="flex-1 text-center font-bold">{k > 0 ? `+${k}` : k}</span>)}</div>
      <p className="mt-3" style={{ color: mixFg(70) }}>Goal difference for {focus}, 10,000 simulated matches (clipped to +/-4). Simulated win {pct(winMC)} +/- {pct(se)} v exact {pct(res.mu[0])}.</p>
      <Limits items={["It samples the same scoreline grid, so it adds no new information, only a different view. With 10,000 runs each percentage still moves by about half a point between runs."]} />
    </div>
  );
}

function Metrics({ data }) {
  const m = data.backtest.models, rows = [["Our ensemble, no odds", m.ens_nomkt], ["Bookmaker odds", m.mkt], ["Always guess the average", m.prior]], c = data.backtest.calibration;
  return (
    <div className="f-n text-sm">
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
      <Limits items={["The backtest is walk-forward over 2022 to 2026 (1,630 matches, one league): each match is predicted using only earlier data.", "Bookmaker odds beat every model here, and the ensemble without odds is about as good as plain ratings. Small gaps between models are within noise.", "Good past scores do not guarantee future ones."]} />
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
            <button key={g.gw} aria-pressed={g.gw === cur.gw} onClick={() => setSel(g.gw)} className={`f-n text-sm px-3 py-2 min-h-9 border border-[var(--s-line)] ${g.gw === cur.gw ? "bg-[var(--s-fg)] text-[var(--s-bg)] font-bold" : ""}`}>GW{g.gw}</button>
          ))}
        </div>
      </div>
      <p className="text-sm mb-4" style={{ color: mixFg(70) }}>Model probabilities saved before kickoff (no bookmaker odds used). {settled.length ? `${hit} of ${settled.length} played matches called correctly by the top pick.` : "Results appear after full time."}</p>
      <div className="hidden md:grid grid-cols-[1fr_2fr_1fr_auto] gap-x-3 px-2 pb-1 f-n text-sm" style={{ color: mixFg(70) }} aria-hidden="true"><span className="text-right">Home</span><span>Forecast: home win, draw, away win</span><span>Away</span><span className="text-right min-w-24">Result / forecast</span></div>
      <div className="grid gap-2">
        {cur.matches.map((m) => (
          <div key={m.home + m.away} className={`grid grid-cols-[1fr_auto_1fr] md:grid-cols-[1fr_2fr_1fr_auto] items-center gap-x-3 gap-y-2 py-3 px-2 ${focus && (m.home === focus || m.away === focus) ? "outline outline-2 outline-[var(--s-line)]" : "border-b"}`} style={{ borderColor: mixFg(25) }}>
            <span className="text-right font-semibold">{m.home}</span>
            <div className="col-span-3 md:col-span-1 order-last md:order-none"><WDLBar p={m.p} h="h-4" />{m.market && <div className="mt-1" title="Bookmakers (margin removed)"><WDLBar p={m.market} h="h-1.5" /></div>}</div>
            <span className="font-semibold">{m.away}</span>
            <span className="f-n text-sm text-right min-w-24 hidden md:block" style={{ color: mixFg(85) }}>{m.score ? `${m.score[0]}-${m.score[1]}` : m.date.slice(5)}<br />{pct(m.p[0], 0)} / {pct(m.p[1], 0)} / {pct(m.p[2], 0)}</span>
            <span className="f-n text-sm md:hidden col-span-3" style={{ color: mixFg(70) }}>{m.date} {m.score ? `| result ${m.score[0]}-${m.score[1]}` : ""} | {pct(m.p[0], 0)} / {pct(m.p[1], 0)} / {pct(m.p[2], 0)}</span>
          </div>
        ))}
      </div>
      <p className="f-n text-sm mt-3" style={{ color: mixFg(70) }}>Thick bar: model (home win, draw, away win; home win in the accent colour). Thin bar: bookmakers, when their odds are available.</p>
      <details className="mt-6"><summary className="f-d text-xl cursor-pointer min-h-10 flex items-center">Model v bookmaker, season by season</summary><SeasonRecord data={data} /></details>
      <Limits items={["Predictions are frozen before kickoff and settled against Pinnacle odds (Bet365 if missing) from a free results file that can lag by a few days.", "The live record is small: treat it as noise until about 60 matches. The model is not changed mid-season.", "Only the Dixon-Coles part is rebuilt in your browser; the tracked ensemble in the table can differ slightly."]} />
    </section>
  );
}

/* Season by season: the current season is live, finished seasons stay as history. Model v bookmaker on log loss. */
function SeasonRecord({ data }) {
  const S = data.seasons || [], [i, setI] = useState(0);
  if (!S.length) return null;
  const s = S[i] || S[0], gap = s.settled ? s.model.ll - s.market.ll : 0;
  const Tile = ({ k, v, sub }) => <div className="p-3" style={{ border: `1px solid ${mixFg(35)}` }}><p className="text-sm" style={{ color: mixFg(70) }}>{k}</p><p className="f-n text-2xl font-bold">{v}</p><p className="text-sm" style={{ color: mixFg(70) }}>{sub}</p></div>;
  return (
    <div className="mt-8 pt-6" style={{ borderTop: `1px solid ${mixFg(30)}` }}>
      <div className="flex flex-wrap items-baseline justify-between gap-3 mb-3">
        <p className="f-n text-sm font-semibold">Season</p>
        <div className="flex gap-1 flex-wrap" role="group" aria-label="Season">
          {S.map((x, k) => <button key={x.label} aria-pressed={k === i} onClick={() => setI(k)} className={`f-n text-sm px-3 py-2 min-h-9 border border-[var(--s-line)] ${k === i ? "bg-[var(--s-fg)] text-[var(--s-bg)] font-bold" : ""}`}>{x.label} {x.current ? "live" : "history"}</button>)}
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
          <div className="tscroll overflow-x-auto mt-3"><table className="f-n text-sm w-full"><thead><tr style={{ color: mixFg(70) }}><th className="text-left font-normal py-1">Gameweek</th><th className="text-right font-normal">Matches</th><th className="text-right font-normal">Model</th><th className="text-right font-normal">Bookmakers</th><th className="text-right font-normal">Closer</th></tr></thead>
            <tbody>{s.weeks.map((w) => <tr key={w.gw} style={{ borderTop: `1px solid ${mixFg(25)}` }}><td className="py-1">GW{w.gw}</td><td className="text-right">{w.n}</td><td className="text-right">{w.model.toFixed(3)}</td><td className="text-right">{w.market.toFixed(3)}</td><td className="text-right">{w.model < w.market ? "Model" : "Bookmakers"}</td></tr>)}</tbody></table></div>
        </>
      )}
      <p className="f-n text-sm mt-3" style={{ color: mixFg(70) }}>Bookmaker line is Pinnacle (else Bet365) odds from the results file. {s.current ? "Season in progress: treat as noise until about 60 matches." : "Season complete, kept as history."}</p>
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
  kit_clash: "Home and away shirts clash", kit_dist: "Shirt colour difference", alt_home: "Altitude of the home ground", alt_diff: "Altitude v the visitors' ground", d_ref_club_perf: "Referee history with the clubs",
  hour: "Kickoff hour", dow: "Day of week", month: "Month", d_rest: "Rest-day gap", d_games_14d: "Fixture-load gap", ref_homewin: "Referee home-win rate", ref_cards: "Referee card rate" };
export function OddFactors({ data, cls = "" }) {
  const nm = (v) => ODD[v] || (v.startsWith("home_faces_") ? `Home side faces: ${data.tagLabels?.[v.slice(11)] || v}` : v.startsWith("away_faces_") ? `Away side faces: ${data.tagLabels?.[v.slice(11)] || v}` : v);
  const T = data.odd?.tests; if (!T?.length) return null;
  const rows = [...T].sort((a, b) => a.p - b.p), k = rows.length, thr = 0.05 / k, mx = Math.max(-Math.log10(rows[0].p), -Math.log10(thr)) * 1.1, X = (p) => Math.min((-Math.log10(Math.max(p, 1e-12)) / mx) * 100, 100);
  const ok = rows.filter((r) => r.p_bonferroni < 0.05).length, g = rows.find((r) => r.variable === "game_window");
  return (
    <section id="odd" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 className="f-d text-2xl md:text-3xl">Odd factors (just for fun)</h2>
      <p className="text-sm mb-1" style={{ color: mixFg(80) }}>Do things like weather, rest or a blockbuster game launch change results beyond what bookmakers already expected? {k} ideas tested on {data.odd.n.toLocaleString()} league matches.</p>
      <p className="text-sm mb-4"><b>{ok} survive</b> the multiple-testing correction.{g ? ` The game-release window (the "GTA effect") is worth ${g["effect(pts or rho)"] > 0 ? "+" : ""}${g["effect(pts or rho)"].toFixed(2)} points a match, p = ${g.p.toFixed(2)}: nothing there yet.` : ""}</p>
      <p className="text-sm mb-3 flex gap-4 flex-wrap" style={{ color: mixFg(80) }}><span>Thin line: raw p = 0.05</span><span>Thick line: corrected threshold</span><span>Longer bar = stronger evidence</span></p>
      <div className="grid gap-2">{rows.map((r) => (
        <div key={r.variable} className="grid grid-cols-[150px_1fr] md:grid-cols-[250px_1fr] items-center gap-3 text-sm" title={`${nm(r.variable)}: effect ${r["effect(pts or rho)"].toFixed(3)}, p = ${r.p.toFixed(3)}, corrected p = ${r.p_bonferroni.toFixed(2)}`}>
          <span className={r.variable === "game_window" ? "font-bold" : ""}>{nm(r.variable)}</span>
          <span className="relative h-3.5 flex items-center"><i className="block h-full" style={{ width: `${X(r.p)}%`, background: "var(--s-accent)" }} /><u className="absolute -top-1 -bottom-1 w-0 border-l" style={{ left: `${X(0.05)}%`, borderColor: mixFg(70) }} /><s className="absolute -top-1 -bottom-1 w-0 border-l-2" style={{ left: `${X(thr)}%`, borderColor: "var(--s-fg)" }} /></span>
        </div>))}</div>
      <p className="text-sm mt-4" style={{ color: mixFg(75) }}>Treat a single raw p-value as a lead, not a finding: with {k} tests, about {(0.05 * k).toFixed(0)} will look significant by chance.</p>
      <Limits items={["Each test compares results with what the bookmakers expected, then corrects for running many tests at once. Most effects are tiny and none survive that correction.", "A pattern here is a correlation, not a cause, and these factors are for fun: none improved the forecast model."]} />
    </section>
  );
}

/* Tested context for this fixture: shown for interest, not used by the forecast (ablate.py found no group of these improved the forecasts). */
function ContextTable({ sc }) {
  const { fx, focus, data } = sc, c = fx.ctx; if (!c) return null;
  const home = focus === fx.home, A = (home ? c.home : c.away) || {}, B = (home ? c.away : c.home) || {}, opp = home ? fx.away : fx.home;
  const tagText = (L) => (L && L.length ? L.map((k) => data.tagLabels?.[k] || k).join(", ") : "none"), rA = data.clubs[focus]?.rotation, rB = data.clubs[opp]?.rotation, n = (v, d = 0) => (v == null ? "n/a" : Number(v).toFixed(d)), yes = (v) => (v == null ? "n/a" : v > 0 ? "Yes" : "No");
  const trip = (cl) => (cl?.travel?.trips?.length ? `${cl.travel.total} miles (${cl.travel.trips.map((t) => `${t.opp} ${t.mi}`).join(", ")})${data.travelAvg ? `, league average ${data.travelAvg}` : ""}` : "n/a");
  const mgr = (x) => (x.mgr_days == null ? "n/a" : `${Math.round(x.mgr_days)} days${x.mgr_n != null && x.mgr_n < 6 ? `, league match ${x.mgr_n + 1} in charge` : ""}`);
  const lb = (x) => (x.park_gap == null ? "n/a" : `${x.park_gap > 0 ? "+" : ""}${x.park_gap.toFixed(2)}, ${x.park_gap < -0.05 ? "weaker" : x.park_gap > 0.05 ? "stronger" : "about average"}`);
  const rows = [["Manager in charge for", mgr(A), mgr(B)], ["Games in last 7 / 14 days, league and Europe", `${n(A.games_7d_all)} / ${n(A.games_14d_all)}`, `${n(B.games_7d_all)} / ${n(B.games_14d_all)}`],
    ["European match in the next 4 days (rotation risk)", yes(A.eu_next4), yes(B.eu_next4)], ["Back from an international break", yes(A.post_break), yes(B.post_break)],
    ["Changes to the XI in the last match", rA ? `${rA.changes} of 11` : "n/a", rB ? `${rB.changes} of 11` : "n/a"], ["Record v low-block sides, points above Elo expectation", lb(A), lb(B)],
    ["Tactical tags, last 10 matches", tagText(home ? c.tags?.home : c.tags?.away), tagText(home ? c.tags?.away : c.tags?.home)], ["Unbeaten / winless run", `${n(A.unbeaten)} / ${n(A.winless)}`, `${n(B.unbeaten)} / ${n(B.winless)}`],
    ["Looking ahead: travel over the next 4 away games (one way, miles; not an edge this week)", trip(data.clubs[focus]), trip(data.clubs[opp])]];
  return (
    <div className="mt-6 overflow-x-auto"><table className="f-n text-sm w-full" aria-label="Context for this fixture">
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
      <div className="overflow-x-auto"><table className="f-n text-sm w-full" aria-label="Effect of adding each group of inputs on forecast error">
        <thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Group</th><th scope="col" className="text-right font-normal">Extra inputs</th><th scope="col" className="text-right font-normal">Logistic</th><th scope="col" className="text-right font-normal">Boosting</th></tr></thead>
        <tbody>{Object.entries(a.groups).map(([k, v]) => <tr key={k} style={{ borderTop: `1px solid ${mixFg(25)}` }}><th scope="row" className="text-left font-normal py-1.5 pr-3">{names[k] || k}</th><td className="text-right">{v.n_inputs}</td>
          <td className="text-right">{v.logit.diff >= 0 ? "+" : ""}{v.logit.diff.toFixed(4)} ± {v.logit.se.toFixed(4)}</td><td className="text-right">{v.gbm.diff >= 0 ? "+" : ""}{v.gbm.diff.toFixed(4)} ± {v.gbm.se.toFixed(4)}</td></tr>)}
          <tr style={{ borderTop: `2px solid ${mixFg(60)}` }} className="font-bold"><th scope="row" className="text-left py-1.5 pr-3">All together</th><td className="text-right">{a.logit.n_inputs[1] - a.logit.n_inputs[0]}</td><td className="text-right">+{a.logit.diff.toFixed(4)} ± {a.logit.se.toFixed(4)}</td><td className="text-right">+{a.gbm.diff.toFixed(4)} ± {a.gbm.se.toFixed(4)}</td></tr></tbody></table></div>
      <p className="text-sm mt-3"><b>Verdict:</b> none of them helped, and adding them all made the logistic model clearly worse. The live forecast does not use them. They stay as context and as odd factors above.</p>
      <Limits items={["It only asks whether adding an input improved out-of-sample log loss. With about 1,600 matches, a small real effect could be missed, so 'did not help' does not mean 'has no effect'."]} />
    </section>
  );
}

/* The favourite club's record against every tactical style, from the data. */
export function Matchups({ data, sc, cls = "" }) {
  const M = data.favouriteMatchups; if (!M?.rows?.length) return null;
  const c = sc.fx.ctx?.tags, oppTags = (sc.focus === sc.fx.home ? c?.away : c?.home) || [], rows = [...M.rows].sort((a, b) => a.pts - a.exp - (b.pts - b.exp)), pc = (x) => `${Math.round(x * 100)}%`;
  const gap = (r) => r.pts - r.exp, worst = rows[0], best = rows.at(-1), big = Math.max(...rows.map((r) => Math.abs(gap(r))));
  return (
    <section id="matchups" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 className="f-d text-2xl md:text-3xl">How do {M.team} do against each style?</h2>
      <p className="text-sm mb-4" style={{ color: mixFg(80) }}>Style tags come from each opponent's last 10 matches. The gap is points won minus what the bookmakers expected.</p>
      <div className="overflow-x-auto"><table className="f-n text-sm w-full" aria-label="Record against each opponent style">
        <thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Opponent style</th><th scope="col" className="text-right font-normal">Matches</th><th scope="col" className="text-right font-normal">Win / draw / loss</th><th scope="col" className="text-right font-normal">Points</th><th scope="col" className="text-right font-normal">Expected</th><th scope="col" className="text-right font-normal">Gap</th><th scope="col" className="text-left font-normal pl-3">This match</th></tr></thead>
        <tbody>{rows.map((r) => <tr key={r.tag} style={{ borderTop: `1px solid ${mixFg(25)}` }} className={oppTags.includes(r.tag) ? "font-bold" : ""}><th scope="row" className="text-left font-normal py-1.5 pr-3">{r.label}</th><td className="text-right">{r.n}</td><td className="text-right">{pc(r.w)} / {pc(r.d)} / {pc(r.l)}</td><td className="text-right">{r.pts.toFixed(2)}</td><td className="text-right">{r.exp.toFixed(2)}</td><td className="text-right">{gap(r) > 0 ? "+" : ""}{gap(r).toFixed(2)}</td><td className="pl-3">{oppTags.includes(r.tag) ? "Opponent has this tag" : ""}</td></tr>)}</tbody></table></div>
      <p className="text-sm mt-3"><b>Verdict:</b> no style stands out. Worst: {worst.label.toLowerCase()} ({gap(worst).toFixed(2)} points a match). Best: {best.label.toLowerCase()} (+{gap(best).toFixed(2)}). With {rows.length} styles, gaps this small are chance, and "struggles against low blocks" does not show up.</p>
      <Limits items={["Tactical tags are proxies built from each team's last 10 matches of shots, goals, corners, fouls and cards, not from tracking or coaching data. A team can carry several tags.", "Each pairing has only a handful of matches, so the records are noisy and are not used by the forecast."]} />
    </section>
  );
}

/* Simulated match: scorers, assists and cards. A simulation, not a prediction. */
const ICON = { goal: ["Goal", <g key="g"><circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" strokeWidth="1.6" /><circle cx="8" cy="8" r="2.2" fill="currentColor" /></g>], yellow: ["Yellow card", <rect key="y" x="4" y="1.5" width="8" height="13" rx="1.5" fill="#F2C500" />], red: ["Red card", <rect key="r" x="4" y="1.5" width="8" height="13" rx="1.5" fill="#D62828" />] };
// Scoreboard like a live-score card: names and score across the top, then a goals section and a cards section, home on the left and away on the right, each in minute order.
function Timeline({ game, home, away }) {
  const group = (side, types) => { // one entry per player and card/goal type, minutes side by side, ordered by first minute
    const out = [];
    game.events.filter((e) => e.side === side && types.includes(e.type)).forEach((e) => {
      let r = out.find((x) => x.type === e.type && x.player === e.player);
      if (!r) out.push((r = { type: e.type, player: e.player, mins: [], assists: [] }));
      r.mins.push(e.min); if (e.type === "goal") r.assists.push([e.assist || "none", e.min]);
    });
    return out.sort((x, y) => x.mins[0] - y.mins[0]);
  };
  const entry = (r, i, side) => (<li key={i} className={side ? "text-right" : "text-left"}><span className="text-base">{r.player} <span className="font-semibold">{r.mins.map((m) => `${m}'`).join(", ")}</span></span>
    {r.type === "goal" && <span className="block text-sm" style={{ color: mixFg(75) }}>assist: {[...new Set(r.assists.map((x) => x[0]))].map((n) => `${n} ${r.assists.filter((x) => x[0] === n).map((x) => `${x[1]}'`).join(", ")}`).join("; ")}</span>}</li>);
  const section = (types, icon, empty) => { const L = group(0, types), R = group(1, types); return (
    <div className="grid grid-cols-[1fr_2rem_1fr] gap-2 py-3 border-t" style={{ borderColor: mixFg(25) }}>
      <ol className="space-y-2">{L.map((r, i) => entry(r, i, 0))}</ol>
      <div className="pt-0.5">{icon}</div>
      <ol className="space-y-2">{R.map((r, i) => entry(r, i, 1))}</ol>
      {!L.length && !R.length && <p className="col-span-3 text-center text-sm" style={{ color: mixFg(75) }}>{empty}</p>}
    </div>); };
  return (<div className="f-n">
    <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-2 text-center mb-4">
      <p className="text-lg md:text-xl font-semibold">{home}</p>
      <p className="text-4xl md:text-5xl font-bold tabular-nums whitespace-nowrap" aria-live="polite" aria-atomic="true">{game.goals[0]} - {game.goals[1]}</p>
      <p className="text-lg md:text-xl font-semibold">{away}</p>
    </div>
    {section(["goal"], <svg viewBox="0 0 16 16" className="w-5 h-5 mx-auto" role="img" aria-label="Goals">{ICON.goal[1]}</svg>, "No goals")}
    {section(["yellow"], <svg viewBox="0 0 16 16" className="w-5 h-5 mx-auto" role="img" aria-label="Yellow cards">{ICON.yellow[1]}</svg>, "No yellow cards")}
    {game.events.some((e) => e.type === "red") && section(["red"], <svg viewBox="0 0 16 16" className="w-5 h-5 mx-auto" role="img" aria-label="Red cards">{ICON.red[1]}</svg>, "")}
  </div>);
}

const pctFine = (v) => `${(v * 100).toFixed(v < 0.01 ? 2 : 1)}%`;
export function MatchSim({ sc, cls = "" }) {
  const { fx, data, res } = sc, H = data.clubs[fx.home], A = data.clubs[fx.away], ok = !!(H?.squad?.length && A?.squad?.length && data.sim);
  const [seed, setSeed] = useState(0); // 0 = the average view; any other value = one simulated game
  useEffect(() => setSeed(0), [fx.home, fx.away]);
  const agg = useMemo(() => (ok ? exactAverage(res.G, H, A, data.sim) : null), [res, ok, fx.home, fx.away]);
  const game = useMemo(() => (ok && seed ? simulateGame(res.G, H, A, data.sim, mulberry32(seed * 7919 + 13)) : null), [res, seed, ok, fx.home, fx.away]);
  if (!ok) return null;
  const [ph, pd, pa] = wdl(res.G), best = averageScore(res.G), top = [best.k, best.k === "h" ? `${fx.home} win` : best.k === "a" ? `${fx.away} win` : "draw"], pc = (v) => `${Math.round(v * 100)}%`, avg = typicalGame(agg, [best.i, best.j], data.sim.minutes), avgP = gameChance(res.G, H, A, data.sim, avg);
  const bt = data.playerBacktest, skill = bt ? 1 - bt.scorer.brier / bt.scorer.brier_base : null;
  const teams = [[fx.home, agg.teams[0]], [fx.away, agg.teams[1]]];
  return (
    <section id="matchsim" aria-labelledby="matchsim-h" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 id="matchsim-h" className="f-d text-2xl md:text-3xl">Simulated match: scorers, assists and cards</h2>
      <p className="text-sm mb-1" style={{ color: mixFg(80) }}>A simulation, not a prediction. The score comes from the model above and follows the sliders. Scorers, assists and cards are then handed out from season rates and an assumed lineup (the last XI minus injured or suspended players).</p>
      {bt && <details className="text-sm mb-4" style={{ color: mixFg(80) }}><summary className="f-n cursor-pointer min-h-10 flex items-center">How the player layer was tested</summary><p>GW {bt.gameweeks[0]} to {bt.gameweeks.at(-1)}, {bt.player_matches.toLocaleString()} player-matches ({bt.goals} goals): scorer probabilities beat an even split across the lineup by {(skill * 100).toFixed(1)}% on Brier score ({bt.scorer.brier.toFixed(4)} v {bt.scorer.brier_base.toFixed(4)}) and averaged {pc(bt.scorer.mean_pred)} against {pc(bt.scorer.mean_actual)} actual. About {pc(data.sim.cover)} of goals come from the assumed XI. Card rates use position averages, because individual card history did not beat them.</p></details>}
      <div className="grid gap-10 max-w-3xl">
        <div>
          <h3 className="f-d text-xl mb-2">The average game <span className="f-n text-sm font-normal" style={{ color: mixFg(75) }}>(likeliest score and likeliest players)</span></h3>
          <Timeline game={avg} home={fx.home} away={fx.away} />
          <p className="text-sm mt-3" style={{ color: mixFg(85) }}>Chance of exactly this score: <b>{pctFine(avgP.pScore)}</b> (1 in {Math.round(1 / avgP.pScore).toLocaleString()}). Chance of exactly this game, with these scorers, assisters and cards in this order: <b>1 in {Math.round(1 / avgP.pGame).toLocaleString()}</b>. Minutes are not counted.</p>
          <p className="text-sm mt-2" style={{ color: mixFg(85) }}>Likeliest result: <b>{top[1]}</b> ({pc(Math.max(ph, pd, pa))}). This score is the likeliest inside that result{best.k === "d" && Math.abs(ph - pa) < 0.05 ? ", and a near-even match shows its likeliest draw" : ""}.</p>
          <p className="text-sm mt-2" style={{ color: mixFg(85) }}><b>Likeliest exact scores:</b> {topScores(res.G).map((t) => `${t.i}-${t.j} ${pctFine(t.p)}`).join(", ")}. No single score is likely, which is why the percentages matter more than the headline.</p>
          <details className="border-t pt-3 mt-3" style={{ borderColor: mixFg(25) }}>
            <summary className="f-n text-sm cursor-pointer min-h-10 flex items-center">All percentages and cards (table)</summary>
            <p className="text-sm my-2">Expected goals {res.lh.toFixed(2)} v {res.la.toFixed(2)}. About {pc(Math.max(agg.teams[0].unassisted, agg.teams[1].unassisted) || 0)} of goals have no assist. Chance of a red card: {pc(agg.redGame)}.</p>
            {teams.map(([name, t]) => (
              <div key={name} className="overflow-x-auto mb-3"><table className="f-n text-sm w-full" aria-label={`${name}: most likely scorers, assisters and bookings`}>
                <caption className="text-left font-semibold mb-1">{name} <span className="font-normal" style={{ color: mixFg(75) }}>(expected yellows {t.yellows.toFixed(1)})</span></caption>
                <thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Player</th><th scope="col" className="text-right font-normal">Scores</th><th scope="col" className="text-right font-normal">Assists</th><th scope="col" className="text-right font-normal">Booked</th></tr></thead>
                <tbody>{[...t.players].sort((a, b) => b.goal - a.goal).slice(0, 8).map((pl) => <tr key={pl.name} style={{ borderTop: `1px solid ${mixFg(25)}` }}><th scope="row" className="text-left font-normal py-1 pr-2">{pl.name} <span style={{ color: mixFg(70) }}>{pl.pos}{pl.role === "sub" ? ", sub" : ""}</span></th><td className="text-right">{pc(pl.goal)}</td><td className="text-right">{pc(pl.assist)}</td><td className="text-right">{pc(pl.yellow)}</td></tr>)}</tbody></table></div>
            ))}
          </details>
        </div>
        <div>
          <h3 className="f-d text-xl mb-2">{game ? "One simulated game" : "See one possible game"}</h3>
          {game ? (<><Timeline game={game} home={fx.home} away={fx.away} /><p className="text-sm mt-3" style={{ color: mixFg(85) }}>Chance of exactly this score: <b>{pctFine(game.pScore)}</b> (1 in {Math.round(1 / game.pScore).toLocaleString()}). Chance of exactly this game, with these scorers, assisters and cards in this order: <b>1 in {Math.round(1 / game.pGame).toLocaleString()}</b>. Minutes are not counted.</p></>) : <p className="text-sm mb-3">One random game drawn from the same model. Any single game is just one draw: the average above is the real output.</p>}
          <div className="flex flex-wrap gap-2 mt-3">
            <button onClick={() => setSeed((s) => s + 1)} className="f-n text-sm border border-[var(--s-line)] px-4 py-2 min-h-10 hover:bg-[var(--s-fg)] hover:text-[var(--s-bg)]">{game ? "Simulate another game" : "Simulate one game"}</button>
            {game && <button onClick={() => setSeed(0)} className="f-n text-sm border border-[var(--s-line)] px-4 py-2 min-h-10 hover:bg-[var(--s-fg)] hover:text-[var(--s-bg)]">Back to the average</button>}
          </div>
        </div>
      </div>
      <Limits items={["The lineup is a guess (each club's last XI minus injured or suspended players); real lineups come about an hour before kickoff. About 75% of goals come from that XI in the backtest.", "Scorer and assist chances use season rates from the public FPL data. Card chances use position averages, because individual card history did not beat them.", "Minutes are generic until the league-wide minute data is built. There are no penalties, own goals, substitutions or game-state effects, and the exact-game odds ignore minutes.", "The scoreline comes from the model, which the bookmakers beat. This is a simulation, not a prediction."]} />
    </section>
  );
}

/* Most likely score per result, goal bands and totals: a fuller picture than one modal score. */
function Outcomes({ sc }) {
  const { res, fx, focus } = sc, mh = focus === fx.home, opp = mh ? fx.away : fx.home, S = summary(res.G);
  const show = (b) => (b.i == null ? "n/a" : mh ? `${b.i}-${b.j}` : `${b.j}-${b.i}`), pc = (v) => `${Math.round(v * 100)}%`;
  const [bw, bd, bl] = mh ? [S.best.h, S.best.d, S.best.a] : [S.best.a, S.best.d, S.best.h], mine = mh ? S.bandH : S.bandA, theirs = mh ? S.bandA : S.bandH;
  return (
    <div className="f-n text-sm mt-3 space-y-1" style={{ color: mixFg(85) }}>
      <p><b>Likeliest score by result</b> ({focus} first): win {show(bw)} ({pc(bw.p)}), draw {show(bd)} ({pc(bd.p)}), loss {show(bl)} ({pc(bl.p)}).</p>
      <p><b>{focus} goals:</b> 0 {pc(mine[0])}, 1 {pc(mine[1])}, 2 {pc(mine[2])}, 3+ {pc(mine[3])}. <b>{opp}:</b> 0 {pc(theirs[0])}, 1 {pc(theirs[1])}, 2 {pc(theirs[2])}, 3+ {pc(theirs[3])}.</p>
      <p><b>Over 2.5 goals</b> {pc(S.over25)}, <b>both score</b> {pc(S.btts)}.</p>
    </div>
  );
}

/* Just for fun: the frozen "average game" for each fixture, scored against what really happened (python simtrack.py). */
export function SimTrack({ data, cls = "" }) {
  const t = data.simTrack; if (!t) return null;
  const f = (a, b) => (b ? `${a} of ${b}` : "none yet"), p = (a, b) => (b ? ` (${Math.round((a / b) * 100)}%)` : "");
  const cat = (name, c) => [name, `${f(c.hit, c.named)}${p(c.hit, c.named)}`, `${f(c.hit, c.actual)}${p(c.hit, c.actual)}`];
  const rows = [["Scoreline exactly right", f(t.exact, t.n), ""], ["Goal difference right", f(t.gd ?? 0, t.n), ""], ["Result right (win, draw, loss)", f(t.result, t.n), ""], cat("Goals: scorers", t.goals), cat("Assists: assisters", t.assists), cat("Yellow cards", t.yellow),
    ["Red cards (we never predict one)", `right in ${f(t.noRedRight, t.n)} matches`, `${t.red.actual} real red${t.red.actual === 1 ? "" : "s"}`]];
  return (
    <section id="simtrack" aria-labelledby="simtrack-h" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 id="simtrack-h" className="f-d text-2xl md:text-3xl">The average game against real life</h2>
      <p className="text-sm mb-4" style={{ color: mixFg(80) }}>Just for fun, not a model test. Each fixture's average game is frozen before kickoff, then compared with the real match using the public FPL stats. {t.n} scored so far, {t.pending} waiting for their match.</p>
      {t.n > 0 && (<>
        <div className="overflow-x-auto"><table className="f-n text-sm w-full max-w-3xl">
          <thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Category</th><th scope="col" className="text-left font-normal">Our picks that happened</th><th scope="col" className="text-left font-normal">Real ones we picked</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r[0]} style={{ borderTop: `1px solid ${mixFg(25)}` }}><th scope="row" className="text-left font-normal py-1.5 pr-3">{r[0]}</th><td className="pr-3">{r[1]}</td><td>{r[2]}</td></tr>)}</tbody></table></div>
        <details className="mt-4"><summary className="f-n text-sm cursor-pointer min-h-10 flex items-center">Latest matches (table)</summary>
          <div className="overflow-x-auto"><table className="f-n text-sm w-full max-w-3xl"><thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Match</th><th scope="col" className="text-left font-normal">Predicted</th><th scope="col" className="text-left font-normal">Real</th><th scope="col" className="text-left font-normal">Scorers</th><th scope="col" className="text-left font-normal">Assists</th><th scope="col" className="text-left font-normal">Yellows</th></tr></thead>
            <tbody>{t.matches.map((m) => <tr key={`${m.gw}${m.home}`} style={{ borderTop: `1px solid ${mixFg(25)}` }}><th scope="row" className="text-left font-normal py-1 pr-2">{m.home} v {m.away}</th><td>{m.pred_score.join("-")}</td><td>{m.score.join("-")}{m.exact ? " (exact)" : ""}</td><td>{m.goals.hit}/{m.goals.named}</td><td>{m.assists.hit}/{m.assists.named}</td><td>{m.yellow.hit}/{m.yellow.named}</td></tr>)}</tbody></table></div></details>
      </>)}
      <Limits items={["Early percentages are noise: wait for 30 or more matches.", "Own goals are not counted, and matches where a team plays twice in one gameweek are skipped.", "Games are frozen from the daily snapshot, so a same-day kickoff can be frozen a few hours before it starts.", "The average game is a summary of the likeliest players, not a forecast, so low hit rates are normal."]} />
    </section>
  );
}

/* League page headline: the fixture whose schedule favours one side most, from five context stats combined (src/edges.js). */
export function Edges({ data, cls = "" }) {
  const e = edges(data); if (!e.length) return null; const gw = e[0].gw, top = e[0].team ? e[0] : null, more = e.filter((r) => r.team).slice(1, 4);
  const why = (r) => r.parts.map((p) => p.text).join("; ");
  return (
    <section id="edges" aria-labelledby="edges-h" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 id="edges-h" className="f-n text-sm uppercase tracking-wide" style={{ color: mixFg(75) }}>Gameweek {gw}: most favourable schedule</h2>
      {top ? (<>
        <p className="f-d text-2xl md:text-3xl font-extrabold leading-tight mt-1">{top.team} v {top.opp}: the schedule favours {top.team}.</p>
        <p className="text-base mt-2">{top.parts.length} of 5 context stats point their way: {why(top)}.</p>
        {more.length > 0 && <ul className="mt-4 space-y-1 text-sm">{more.map((r) => <li key={r.home}><b>{r.team}</b> v {r.opp}: {why(r)}.</li>)}</ul>}
      </>) : <p className="f-d text-xl md:text-2xl font-extrabold leading-tight mt-1">A quiet week: no match has a meaningful gap in rest, fixture load or travel.</p>}
      <p className="text-sm mt-4" style={{ color: mixFg(75) }}>A gap in the schedule, not a prediction. Team quality is left out, because the forecast already has it. When tested, rest, congestion and travel did not reliably predict results.</p>
      <details className="mt-3"><summary className="f-n text-sm cursor-pointer min-h-10 flex items-center">Every match this week (table)</summary>
        <div className="overflow-x-auto"><table className="f-n text-sm w-full"><thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Match</th><th scope="col" className="text-left font-normal">Schedule favours</th><th scope="col" className="text-left font-normal">Why</th></tr></thead>
          <tbody>{e.map((r) => <tr key={r.home} style={{ borderTop: `1px solid ${mixFg(25)}` }}><th scope="row" className="text-left font-normal py-1 pr-2">{r.home} v {r.away}</th><td className="pr-2">{r.team || "neither"}</td><td>{r.team ? why(r) : "no gap big enough"}</td></tr>)}</tbody></table></div></details>
      <Limits items={["Five stats are combined: days of rest, games in the last 14 days, away miles travelled in the last 14 days, the trip to this game and a European match within 4 days. Later fixtures are not counted, because they do not affect this week.","A stat counts only if its gap is at least 2 days, 2 games, 150 miles or one European match. Each counted gap is scaled against this week's other fixtures, then they are added up, so the order is only meaningful within a week.","Team quality, injuries, form, tactics and European or cup travel are not included. None of these stats has been shown to change results: the odd-factor tests found nothing that survives correction."]} />
    </section>
  );
}

/* Finished matches with the score next to our frozen forecast and average game (FPL provisional results, refreshed by the daily job). */
export function Results({ data, focus = null, cls = "" }) {
  const all = data.results || [], rows = (focus ? all.filter((r) => r.home === focus || r.away === focus) : all).slice(0, 10); if (!rows.length) return null;
  const L = ["home win", "draw", "away win"], sign = (a, b) => (a > b) - (a < b), p = (v) => `${Math.round(v * 100)}%`;
  return (
    <section id="results" aria-labelledby="results-h" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 id="results-h" className="f-d text-2xl md:text-3xl">Played: result against our forecast</h2>
      <p className="text-sm mb-3" style={{ color: mixFg(80) }}>Scores come from the public FPL feed and the forecast was frozen before kickoff. Updated when the daily job runs, so it is not live.</p>
      <div className="overflow-x-auto"><table className="f-n text-sm w-full">
        <thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Match</th><th scope="col" className="text-left font-normal">Result</th><th scope="col" className="text-left font-normal">Forecast (home/draw/away)</th><th scope="col" className="text-left font-normal">Forecast backed</th><th scope="col" className="text-left font-normal">Average game</th></tr></thead>
        <tbody>{rows.map((r) => <tr key={r.gw + r.home} style={{ borderTop: `1px solid ${mixFg(25)}` }}>
          <th scope="row" className="text-left font-normal py-1.5 pr-3">{r.home} v {r.away}</th><td className="pr-3 font-bold">{r.score[0]}-{r.score[1]}</td>
          <td className="pr-3">{r.p ? r.p.map(p).join(" / ") : "n/a"}</td><td className="pr-3">{r.p ? `${L[r.pick]}: ${r.pick === r.actual ? "right" : "wrong"}` : "n/a"}</td>
          <td>{r.avg ? `${r.avg[0]}-${r.avg[1]}: ${r.avg[0] === r.score[0] && r.avg[1] === r.score[1] ? "exact" : r.avg[0] - r.avg[1] === r.score[0] - r.score[1] ? "goal difference right" : sign(r.avg[0], r.avg[1]) === sign(r.score[0], r.score[1]) ? "result right" : "wrong"}` : "n/a"}</td></tr>)}</tbody></table></div>
      <Limits items={["Not live: scores arrive when the daily job runs, so a match can be missing for hours after full time. A provisional result can still change (for example a goal reassigned) before the official record.", "Only matches with a forecast frozen before kickoff show one; older matches show n/a. One match says little about the model: see the forward test for the record against the bookmakers."]} />
    </section>
  );
}

/* Gameweek by gameweek: our frozen forecasts against what happened, and against the bookmakers (src/recap.js). Updates as matches finish. */
export function Recap({ data, cls = "" }) {
  const R = recaps(data); if (!R.length) return null; const last = R[0], done = last.played === last.total;
  const f = (v) => (v == null ? "n/a" : v.toFixed(2)), of = (a, b) => (b ? `${a} of ${b}` : "n/a");
  return (
    <section id="recap" aria-labelledby="recap-h" className={`bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 ${cls}`}>
      <h2 id="recap-h" className="f-d text-2xl md:text-3xl">Gameweek {last.gw} {done ? "recap" : `so far (${last.played} of ${last.total} played)`}</h2>
      <p className="text-base mt-2">We backed the right outcome in <b>{of(last.right, last.played)}</b> matches.{last.odds.n > 0 && ` On the ${last.odds.n} with bookmaker odds: us ${last.odds.ours}, bookmakers ${last.odds.books}.`}{last.avg.n > 0 && ` Average game: ${last.avg.exact} exact, ${last.avg.gd} right goal difference and ${last.avg.result} right result out of ${last.avg.n}.`}</p>
      <div className="overflow-x-auto mt-3"><table className="f-n text-sm w-full max-w-3xl" aria-label="Every gameweek so far">
        <thead><tr style={{ color: mixFg(75) }}><th scope="col" className="text-left font-normal py-1">Gameweek</th><th scope="col" className="text-right font-normal">Right outcome</th><th scope="col" className="text-right font-normal">Us v bookmakers</th><th scope="col" className="text-right font-normal">Log loss, us v books</th><th scope="col" className="text-right font-normal">Right goal difference</th></tr></thead>
        <tbody>{R.map((r) => <tr key={r.gw} style={{ borderTop: `1px solid ${mixFg(25)}` }}><th scope="row" className="text-left font-normal py-1.5">GW{r.gw}{r.played < r.total ? " (so far)" : ""}</th><td className="text-right">{of(r.right, r.played)}</td><td className="text-right">{r.odds.n ? `${r.odds.ours} v ${r.odds.books}` : "n/a"}</td><td className="text-right">{f(r.odds.llOurs)} v {f(r.odds.llBooks)}</td><td className="text-right">{of(r.avg.gd, r.avg.n)}</td></tr>)}</tbody></table></div>
      <Limits items={["One gameweek is about ten matches, so a good or bad week is mostly luck. The season total in the table below is the better guide.", "Lower log loss is better. Bookmaker columns cover only matches whose odds have reached the free results file, which can lag a few days.", "Goal difference is from the simulated average game. Gameweeks 15 and 16 have none, because a bug froze blank scores."]} />
    </section>
  );
}
