import { useEffect, useState } from "react";
import { Gameweeks, Sandbox, Validation, WDLBar, pct, useScenario } from "./Panels";
import { BallTicket, GlassCard, IsoPitch, Trophy } from "./Visuals";

const TABS = [[1, "01 // Retro Matchday Program"], [2, "02 // Floodlight Terminal"], [3, "03 // Tactical Whiteboard (Default)"], [4, "04 // Swiss Brutalist Grid"]];
const HEADLINE = "Quantifying Matchday Risk at Old Trafford.";
// Edited from the brief: the repo uses a Dixon-Coles Poisson goals model and a shot-based xG proxy; Monte Carlo is the in-browser view.
const SUB = "A statistical forecasting engine combining a Dixon-Coles Poisson goals model, a shot-based expected-goals (xG) proxy, and Elo and pi-ratings to model Manchester United's Premier League fixtures, with a 10,000-run Monte Carlo view of every scoreline.";

const Cta = ({ href, children, cls }) => <a href={href} className={`inline-block px-5 py-3 font-bold text-sm ${cls}`}>{children}</a>;
const Foot = ({ data, cls }) => <footer className={`px-6 py-6 text-xs f-n ${cls}`}>Unofficial fan project, not affiliated with any club. Not betting advice. Numbers from the repository model, exported {data.generated.replace("T", " ")}. <a className="underline" href="../dashboard.html">Live scoring dashboard</a></footer>;

function ControlBar({ t, setT }) {
  return (
    <nav aria-label="Design comparison" className="sticky top-0 z-50 bg-[#0D0D0D] text-[#F5F0E6] border-b border-[#F5F0E6]/25">
      <div className="flex items-center gap-1 overflow-x-auto px-2 py-2 f-n text-xs md:text-sm">
        <span className="hidden md:block px-3 font-bold tracking-wide">DESIGN COMPARISON</span>
        {TABS.map(([id, label]) => (
          <button key={id} onClick={() => setT(id)} aria-pressed={t === id} className={`whitespace-nowrap px-3 py-2 border ${t === id ? "bg-[#DA291C] border-[#DA291C] text-[#F5F0E6] font-bold" : "border-[#F5F0E6]/30 hover:border-[#F5F0E6]"}`}>{label}</button>
        ))}
      </div>
    </nav>
  );
}

const useCommon = ({ data, sc }) => {
  const f = data.fixture, mh = f.muHome;
  const curve = [...Array(9)].map((_, i) => (sc.sim.gd[mh ? i - 4 : 4 - i] || 0) / sc.sim.n);
  return { sc, f, mu: sc.res.mu, xg: [sc.res.muXG, sc.res.oppXG], curve };
};

/* 01: printed matchday programme */
function Retro(props) {
  const { data } = props, { sc, f, mu, xg } = useCommon(props);
  return (
    <div data-theme="1" className="surf-cream bg-[var(--cream)] text-[var(--ink)] f-b min-h-screen">
      <header className="max-w-6xl mx-auto px-6 pt-8"><div className="border-y border-[var(--ink)] py-1"><div className="border-y border-[var(--ink)] flex justify-between items-center py-2 f-n text-xs"><span>RED DEVIL QUANT</span><span>OFFICIAL PROGRAMME OF THE MODEL, GAMEWEEK {f.gw ?? "?"}</span><span>{f.date}</span></div></div></header>
      <section className="max-w-6xl mx-auto px-6 py-12 grid md:grid-cols-2 gap-10 items-center">
        <div>
          <span className="inline-block -rotate-3 border-2 border-[var(--red)] text-[var(--red)] f-n font-bold text-xs px-3 py-1 mb-5">MATCHDAY EDITION, NO. {f.gw ?? "?"}</span>
          <h1 className="f-d font-black text-5xl md:text-7xl leading-[0.98]">{HEADLINE}</h1>
          <p className="mt-6 text-lg max-w-xl border-l border-[var(--ink)] pl-4">{SUB}</p>
          <div className="mt-8 flex gap-3 flex-wrap"><Cta href="#sandbox" cls="bg-[var(--red)] text-[var(--cream)]">Run the sandbox</Cta><Cta href="#validation" cls="border border-[var(--ink)]">Read the validation</Cta></div>
        </div>
        <BallTicket mu={mu} xg={xg} home={f.home} away={f.away} />
      </section>
      <div className="max-w-6xl mx-auto px-6 pb-14"><Sandbox sc={sc} cls="border border-[var(--ink)]" /><Validation sc={sc} gridCls="mt-8" cardCls="border border-[var(--ink)] md:-ml-px" /><div className="mt-8"><Gameweeks data={data} cls="border border-[var(--ink)]" /></div></div>
      <Foot data={data} cls="border-t border-[var(--ink)]" />
    </div>
  );
}

/* 02: dark terminal, floodlight glow */
function Floodlight(props) {
  const { data } = props, { sc, f, mu, xg, curve } = useCommon(props), glass = "rounded-2xl backdrop-blur border border-[var(--cream)]/20 bg-[var(--cream)]/[0.04]";
  return (
    <div data-theme="2" className="surf-ink bg-[var(--ink)] text-[var(--cream)] f-b min-h-screen relative overflow-hidden">
      <div aria-hidden className="absolute inset-x-0 top-0 h-[700px]" style={{ background: "radial-gradient(50% 60% at 50% 0%, color-mix(in srgb, var(--cream) 18%, transparent), transparent 70%)" }} />
      <header className="relative max-w-6xl mx-auto px-6 pt-8 flex justify-between f-n text-xs"><span className="font-bold text-[var(--red)]">RED DEVIL QUANT</span><span>TERMINAL // {f.date} // GW{f.gw ?? "?"}</span></header>
      <section className="relative max-w-4xl mx-auto px-6 pt-14 pb-10 text-center">
        <h1 className="f-d font-extrabold text-4xl md:text-6xl leading-[1.05]">{HEADLINE}</h1>
        <p className="mt-5 text-[var(--cream)]/75 max-w-2xl mx-auto">{SUB}</p>
        <div className="mt-7 flex gap-3 justify-center flex-wrap"><Cta href="#sandbox" cls="bg-[var(--red)] text-[var(--cream)] rounded-full shadow-[0_0_28px_var(--red)]">Run the sandbox</Cta><Cta href="#validation" cls="rounded-full border border-[var(--cream)]/40">Read the validation</Cta></div>
      </section>
      <section className="relative max-w-6xl mx-auto px-6 pb-12"><GlassCard mu={mu} f={f} xg={xg} curve={curve} /></section>
      <div className="relative max-w-6xl mx-auto px-6 pb-14"><Sandbox sc={sc} cls={glass} /><Validation sc={sc} gridCls="mt-6 gap-6" cardCls={glass} /><div className="mt-6"><Gameweeks data={data} cls={glass} /></div></div>
      <Foot data={data} cls="relative border-t border-[var(--cream)]/15" />
    </div>
  );
}

/* 03: black hero into cream bento grid (default) */
function Whiteboard(props) {
  const { data } = props, { sc, f, mu } = useCommon(props), m = data.backtest.models, cell = "border border-[var(--ink)] bg-[var(--cream)] text-[var(--ink)] p-5";
  return (
    <div data-theme="3" className="f-b min-h-screen bg-[var(--cream)]">
      <section className="surf-ink bg-[var(--ink)] text-[var(--cream)]" style={{ backgroundImage: "linear-gradient(color-mix(in srgb, var(--cream) 6%, transparent) 1px, transparent 1px), linear-gradient(90deg, color-mix(in srgb, var(--cream) 6%, transparent) 1px, transparent 1px)", backgroundSize: "48px 48px" }}>
        <div className="max-w-6xl mx-auto px-6 py-4 f-n text-xs flex justify-between"><span className="font-bold">RED DEVIL QUANT</span><span>{f.home} v {f.away}, {f.date}</span></div>
        <div className="max-w-6xl mx-auto px-6 pt-10 pb-16 grid md:grid-cols-[1fr_1.1fr] gap-8 items-center">
          <div>
            <h1 className="f-d font-extrabold text-4xl md:text-6xl leading-[1.04]">{HEADLINE}</h1>
            <p className="mt-5 text-[var(--cream)]/80 max-w-xl">{SUB}</p>
            <div className="mt-7 flex gap-3 flex-wrap"><Cta href="#sandbox" cls="bg-[var(--red)] text-[var(--cream)]">Run the sandbox</Cta><Cta href="#validation" cls="border border-[var(--cream)]">Read the validation</Cta></div>
            <div className="mt-8 f-n text-sm max-w-sm"><p className="mb-2 text-[var(--cream)]/70">Man United win / draw / loss</p><WDLBar p={mu} h="h-3" /><p className="mt-2 font-bold">{pct(mu[0])} / {pct(mu[1])} / {pct(mu[2])}</p></div>
          </div>
          <IsoPitch fm={data.formations} />
        </div>
      </section>
      <section className="surf-cream max-w-6xl mx-auto px-6 py-12 text-[var(--ink)]">
        <div className="grid md:grid-cols-4 gap-0">
          <div className="md:col-span-3 md:row-span-2"><Sandbox sc={sc} cls="border border-[var(--ink)]" /></div>
          <div className={`${cell} md:-ml-px`}><p className="text-xs">Log-loss, our ensemble</p><p className="f-n text-3xl font-bold">{m.ens_nomkt.logloss.toFixed(3)}</p><p className="text-xs mt-1">Bookmakers {m.mkt.logloss.toFixed(3)}</p></div>
          <div className={`${cell} md:-ml-px md:-mt-px`}><p className="text-xs">Backtested matches</p><p className="f-n text-3xl font-bold">{data.backtest.n.toLocaleString()}</p><p className="text-xs mt-1">Elo {Math.round(f.elo[0])} v {Math.round(f.elo[1])}</p></div>
        </div>
        <Validation sc={sc} gridCls="mt-0" cardCls="border border-[var(--ink)] md:-ml-px md:-mt-px first:ml-0" />
        <div className="mt-8"><Gameweeks data={data} cls="border border-[var(--ink)]" /></div>
      </section>
      <Foot data={data} cls="border-t border-[var(--ink)] text-[var(--ink)]" />
    </div>
  );
}

/* 04: Swiss brutalist poster */
function Brutalist(props) {
  const { data } = props, { sc, f, mu } = useCommon(props), m = data.backtest.models;
  const items = [`LOG-LOSS ${m.ens_nomkt.logloss.toFixed(3)} V BOOKMAKERS ${m.mkt.logloss.toFixed(3)}`, `BACKTEST N=${data.backtest.n}`, `LAMBDA ${f.home.slice(0, 3).toUpperCase()} ${data.dc.lambdaHome.toFixed(2)} / ${f.away.slice(0, 3).toUpperCase()} ${data.dc.lambdaAway.toFixed(2)}`, `RHO ${data.dc.rho.toFixed(3)}`, `ELO ${Math.round(f.elo[0])} V ${Math.round(f.elo[1])}`, `WIN ${pct(mu[0])} DRAW ${pct(mu[1])} LOSS ${pct(mu[2])}`, `GW${f.gw ?? "?"} ${f.date}`];
  const tick = [...items, ...items].map((s, i) => <span key={i} className="px-6">{s} //</span>);
  return (
    <div data-theme="4" className="f-b min-h-screen bg-[var(--cream)] p-3 md:p-4">
      <div className="border-[10px] border-[var(--cream)] bg-[var(--ink)]">
        <div className="bg-[var(--ink)] text-[var(--cream)] overflow-hidden border-b-[10px] border-[var(--cream)] py-2 f-n text-xs md:text-sm"><div className="marquee">{tick}</div></div>
        <section className="relative grid md:grid-cols-[1.25fr_1fr] overflow-hidden">
          <div aria-hidden className="absolute inset-0 flex items-center justify-center pointer-events-none select-none f-d leading-[0.82] text-[26vw] md:text-[17vw] text-[var(--cream)]/[0.12] text-center z-20">UNITED<br />BY DATA</div>
          <div className="surf-red bg-[var(--red)] text-[var(--cream)] p-6 md:p-10 relative z-10 border-b-[10px] md:border-b-0 md:border-r-[10px] border-[var(--cream)]">
            <p className="f-n text-xs mb-6">RED DEVIL QUANT / {f.date}</p>
            <h1 className="f-d text-4xl md:text-6xl leading-[0.98] uppercase">{HEADLINE}</h1>
            <p className="mt-6 max-w-lg font-semibold">{SUB}</p>
            <div className="mt-8 flex gap-3 flex-wrap"><Cta href="#sandbox" cls="bg-[var(--ink)] text-[var(--cream)]">Run the sandbox</Cta><Cta href="#validation" cls="border-2 border-[var(--cream)]">Read the validation</Cta></div>
          </div>
          <div className="surf-ink bg-[var(--ink)] text-[var(--cream)] p-6 relative z-10 min-h-[420px] flex items-center justify-center"><div className="w-3/4 md:w-4/5 md:-ml-24 relative"><Trophy /></div></div>
        </section>
        <div id="sandbox-wrap" className="border-t-[10px] border-[var(--cream)]"><Sandbox sc={sc} cls="surf-ink" /></div>
        <Validation sc={sc} gridCls="border-t-[10px] border-[var(--cream)]" cardCls="odd:surf-red even:surf-ink md:border-r-[10px] last:border-r-0 border-[var(--cream)] border-b-[10px] md:border-b-0" />
        <div className="surf-red border-t-[10px] border-[var(--cream)]"><Gameweeks data={data} /></div>
        <Foot data={data} cls="surf-ink bg-[var(--ink)] text-[var(--cream)] border-t-[10px] border-[var(--cream)]" />
      </div>
    </div>
  );
}

const FALLBACK = { dc: { lambdaHome: 1.5, lambdaAway: 1.2, rho: -0.05 }, fixture: { muHome: true } };   // hooks need a value before data.json arrives

export default function App() {
  const compare = new URLSearchParams(location.search).has("compare");   // 03 is the main page; ?compare shows the 4-theme switcher
  const [t, setT] = useState(() => (compare ? +(location.hash.match(/t=(\d)/)?.[1] || 3) : 3));
  const [data, setData] = useState(null), [err, setErr] = useState("");
  const sc = useScenario(data || FALLBACK);
  useEffect(() => { fetch("./data.json").then((r) => r.json()).then(setData).catch((e) => setErr(String(e))); }, []);
  useEffect(() => { if (compare) history.replaceState(null, "", `${location.search}#t=${t}`); }, [t, compare]);
  const Page = { 1: Retro, 2: Floodlight, 3: Whiteboard, 4: Brutalist }[t];
  return (
    <>
      {compare && <ControlBar t={t} setT={setT} />}
      {data ? <Page key={t} data={data} sc={sc} /> : <p className="p-10 text-[#F5F0E6] f-n">{err ? `Could not load data.json: ${err}. Run python export_web.py.` : "Loading model data..."}</p>}
    </>
  );
}
