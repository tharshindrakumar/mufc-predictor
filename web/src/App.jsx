import { useEffect, useRef, useState } from "react";
import { Ablation, Gameweeks, Matchups, Edges, Limits, MatchSim, OddFactors, Recap, Results, SimTrack, Sandbox, Validation, WDLBar, pct, useScenario } from "./Panels";
import { IsoPitch } from "./Visuals";
import { palette } from "./color";

const SUB = "Dixon-Coles scoring rates, Elo and pi-ratings, and a learned ensemble, tested against the bookmakers every gameweek. Pick a club to see its next fixture.";
const Cta = ({ href, onClick, children, cls }) => <a href={href} onClick={onClick} className={`inline-block px-5 py-3 font-bold text-sm cursor-pointer ${cls}`}>{children}</a>;
const PRI = "bg-[var(--pop)] text-[var(--on-pop)]", SEC = "border border-[var(--hero-fg)]";

function TopBar({ data, club, setClub }) {
  const fav = data.favourite, others = Object.keys(data.clubs).filter((c) => c !== fav).sort(), ref = useRef(null);
  useEffect(() => { // the tab bar sticks just under this bar on wide screens, so it needs the height
    const set = () => document.documentElement.style.setProperty("--topbar-h", `${ref.current?.offsetHeight || 56}px`); set();
    const ro = new ResizeObserver(set); ro.observe(ref.current); return () => ro.disconnect();
  }, []);
  return (
    <nav ref={ref} aria-label="Club focus" className="md:sticky top-0 z-50 bg-[var(--hero)] text-[var(--hero-fg)] border-b border-[var(--hero-fg)]/25">
      <div className="max-w-6xl mx-auto px-4 py-2 flex items-center gap-3 flex-wrap f-n text-sm md:text-sm">
        <button onClick={() => setClub("League")} className="font-bold tracking-wide hover:underline min-h-10 px-1">MATCH QUANT</button>
        <label className="flex items-center gap-2 ml-auto"><span className="hidden sm:inline">Focus</span>
          <select aria-label="Focus club" value={club} onChange={(e) => setClub(e.target.value)} className="bg-[var(--hero)] border border-[var(--hero-fg)] px-2 min-h-10 text-[var(--hero-fg)]">
            <option value="League">League overview</option>
            <option value={fav}>★ {fav} (favourite)</option>
            {others.map((c) => <option key={c} value={c}>{c}</option>)}
          </select></label>
        <a className="underline min-h-10 inline-flex items-center" href="../about.html#spec">Model spec</a>
        <a className="underline min-h-10 inline-flex items-center" href="../dashboard.html">Dashboard</a>
      </div>
    </nav>
  );
}

function ClubGrid({ data, setClub }) {
  const fav = data.favourite, names = [fav, ...Object.keys(data.clubs).filter((c) => c !== fav).sort()];
  return (
    <div>
      <p className="f-n text-sm mb-3 text-[var(--hero-fg)]">Pick a club: the page re-colours and points the sandbox at its next game.</p>
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
        {names.map((c) => {
          const { hero: acc } = palette(data.clubs[c].colors);   // the shirt colour identifies the club
          return (
            <button key={c} onClick={() => setClub(c)} aria-label={c === fav ? `${c}, favourite` : c} className={`text-left px-3 py-3 border text-sm flex items-center gap-2 hover:bg-[var(--hero-fg)]/10 ${c === fav ? "border-[var(--hero-fg)] font-bold" : "border-[var(--hero-fg)]/60"}`}>
              <i className="inline-block w-3.5 h-3.5 shrink-0 border border-[var(--hero-fg)]" style={{ background: acc }} />{c === fav ? "★ " : ""}{c}
            </button>
          );
        })}
      </div>
    </div>
  );
}

function ClubVisual({ data, sc, club }) {
  const fx = sc.fx, opp = sc.focus === fx.home ? fx.away : fx.home;
  if (club === data.favourite) return <div><IsoPitch fm={{ mu: { team: club, ...data.formations[club] }, opp: { team: opp, ...data.formations[opp] } }} /><Limits items={["The formations are hand-entered and labelled by source (assumed or last match). They are not model output, and dot positions follow a template for each shape.", "Real shapes change during a match, and the opposition's shape is also an assumption."]} /></div>;
  const lm = data.clubs[club]?.lastMatch;
  return (
    <div className="border border-[var(--hero-fg)]/60 p-5">
      <p className="f-n text-sm text-[var(--hero-fg)]">{sc.focus} {sc.focus === fx.home ? "v" : "at"} {opp}, GW{fx.gw ?? "?"}, {fx.date}</p>
      <p className="f-n text-3xl font-bold mt-2">{pct(sc.res.mu[0])} / {pct(sc.res.mu[1])} / {pct(sc.res.mu[2])}</p>
      <div className="my-4"><WDLBar p={sc.res.mu} h="h-5" /></div>
      <p className="f-n text-sm">xG: {sc.res.muXG.toFixed(2)} vs {sc.res.oppXG.toFixed(2)}. Elo {Math.round(data.clubs[sc.focus].elo)} v {Math.round(data.clubs[opp].elo)}.</p>
      {lm && <p className="f-n text-sm mt-3 text-[var(--hero-fg)]">Last match: {lm.home} {lm.score[0]}-{lm.score[1]} {lm.away}</p>}
    </div>
  );
}

function Ratings({ data, setClub }) {
  const rows = Object.entries(data.clubs).sort((a, b) => b[1].elo - a[1].elo), mx = rows[0][1].elo, mn = rows.at(-1)[1].elo - 40;
  return (
    <div className="bg-[var(--s-bg)] text-[var(--s-fg)] p-5 md:p-8 border border-[var(--ink)] mt-8">
      <h2 className="f-d text-2xl md:text-3xl">League power ratings</h2>
      <p className="text-sm mb-4" style={{ color: "color-mix(in srgb, var(--s-fg) 70%, transparent)" }}>Elo after every result since 2010. Click a club to focus it. Bars start at {Math.round(mn)}, not zero.</p>
      <div className="grid gap-1.5">{rows.map(([c, v]) => (
        <button key={c} onClick={() => setClub(c)} className="grid grid-cols-[120px_1fr] md:grid-cols-[160px_1fr] items-center gap-3 text-left text-sm hover:opacity-80">
          <span className={c === data.favourite ? "font-bold" : ""}>{c === data.favourite ? "★ " : ""}{c}</span>
          <span className="flex items-center"><i className="block h-3.5" style={{ width: `${((v.elo - mn) / (mx - mn)) * 100}%`, background: "var(--s-accent)" }} /><b className="f-n text-sm ml-2">{Math.round(v.elo)}</b></span>
        </button>))}</div>
      <Limits items={["Elo uses results only: no squad, injuries or tactics. K (20), home advantage (+65) and the 20% regression between seasons are fixed settings, not fitted per club.", "Newly promoted clubs start from a default rating, so their first weeks are rough."]} />
    </div>
  );
}

function Main({ data }) {
  const fromUrl = () => { const c = new URLSearchParams(location.search).get("club"); return c && data.clubs[c] ? c : "League"; };
  const [club, setClubState] = useState(fromUrl);
  const setClub = (c) => { setClubState(c); history.pushState(null, "", c === "League" ? location.pathname : `?club=${encodeURIComponent(c)}`); window.scrollTo(0, 0); };   // back button steps through clubs
  useEffect(() => { const f = () => setClubState(fromUrl()); window.addEventListener("popstate", f); return () => window.removeEventListener("popstate", f); }, []);
  const [fxi, setFxi] = useState(0);
  const league = club === "League", fav = club === data.favourite;
  const TABS = [["match", "Match"], ["results", "Results"], ["testing", "How it is tested"], ...(league ? [["ratings", "League ratings"]] : fav ? [["tactics", "Tactics"]] : [])];
  const fromHash = () => location.hash.slice(1);
  const [tabState, setTabState] = useState(fromHash), tabsRef = useRef(null);
  const tab = TABS.some(([k]) => k === tabState) ? tabState : "match";   // a tab that does not exist for this club falls back to the first
  useEffect(() => { const f = () => setTabState(fromHash()); window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f); }, []);
  const go = (t, scroll = true) => {
    setTabState(t); history.replaceState(null, "", `${location.pathname}${location.search}#${t}`);
    if (scroll) requestAnimationFrame(() => tabsRef.current?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" }));
  };
  const onKey = (e) => { const i = TABS.findIndex(([k]) => k === tab), n = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : e.key === "Home" ? 0 : e.key === "End" ? TABS.length - 1 : null; if (n == null) return; e.preventDefault(); const t = TABS[(n + TABS.length) % TABS.length][0]; go(t, false); document.getElementById(`tab-${t}`)?.focus(); };
  const fx = league ? data.fixtures[fxi] : data.fixtures.find((f) => f.home === club || f.away === club) || data.fixtures[0];
  const focus = league ? fx.home : club, opp = focus === fx.home ? fx.away : fx.home;
  const sc = useScenario(data, fx, focus);
  const pal = palette(league ? data.leagueColors : data.clubs[club].colors);
  useEffect(() => {
    const r = document.documentElement.style;
    r.setProperty("--hero", pal.hero); r.setProperty("--hero-fg", pal.fg); r.setProperty("--acc", pal.acc); r.setProperty("--pop", pal.pop); r.setProperty("--on-pop", pal.onPop); r.setProperty("--on-acc", pal.onAcc); r.setProperty("--dot", pal.dot); r.setProperty("--pal-draw", pal.draw); r.setProperty("--pal-loss", pal.loss);
    document.title = league ? "Match Quant: Premier League forecasts" : `${club}: next game | Match Quant`;
  }, [club, pal.hero, pal.fg, pal.acc, pal.pop, pal.onPop, pal.onAcc, pal.draw, pal.loss, pal.dot, league]);
  const m = data.backtest.models, cur = data.seasons[0];
  return (
    <div data-theme="3" className="f-b min-h-screen bg-[var(--cream)]">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-[60] focus:bg-[var(--cream)] focus:text-[var(--ink)] focus:px-3 focus:py-2">Skip to content</a>
      <TopBar data={data} club={club} setClub={setClub} />
      <main id="main">
      <section className="surf-ink bg-[var(--hero)] text-[var(--hero-fg)]" style={{ backgroundImage: "linear-gradient(color-mix(in srgb, var(--hero-fg) 6%, transparent) 1px, transparent 1px), linear-gradient(90deg, color-mix(in srgb, var(--hero-fg) 6%, transparent) 1px, transparent 1px)", backgroundSize: "48px 48px" }}>
        <div className="max-w-6xl mx-auto px-6 pt-12 pb-16 grid md:grid-cols-[1fr_1.1fr] gap-10 items-center">
          <div>
            {fav && <p className="inline-block border border-[var(--hero-fg)] px-3 py-1 f-n text-sm mb-4">★ Favourite club: full tactical board</p>}
            <h1 className="f-d font-extrabold text-4xl md:text-6xl leading-[1.04]">{league ? "Every Premier League match, forecast before kickoff." : `${club}: ${fx.home === club ? "next at home" : "next away"} to ${opp}.`}</h1>
            <p className="mt-5 text-[var(--hero-fg)] max-w-xl">{league ? SUB : `Gameweek ${fx.gw ?? "?"}, ${fx.date}. Adjust the scenario below and the probabilities, scoreline grid and simulation update live.`}</p>
            <div className="mt-7 flex gap-3 flex-wrap"><Cta onClick={() => go("match")} cls={PRI}>Run the sandbox</Cta><Cta onClick={() => go("results")} cls={SEC}>See played matches</Cta>
              {league && <Cta onClick={() => setClub(data.favourite)} cls={SEC}>★ Go to {data.favourite}</Cta>}</div>
            {league && <div className="mt-8 f-n text-sm grid grid-cols-3 gap-4 max-w-md"><div><p className="text-2xl font-bold">{m.ens_nomkt.logloss.toFixed(3)}</p><p className="text-sm text-[var(--hero-fg)]">model log-loss</p></div>
              <div><p className="text-2xl font-bold">{m.mkt.logloss.toFixed(3)}</p><p className="text-sm text-[var(--hero-fg)]">bookmakers</p></div><div><p className="text-2xl font-bold">{cur.logged}</p><p className="text-sm text-[var(--hero-fg)]">predictions locked</p></div></div>}
          </div>
          {league ? <ClubGrid data={data} setClub={setClub} /> : <ClubVisual data={data} sc={sc} club={club} />}
        </div>
      </section>
      <section className="surf-cream max-w-6xl mx-auto px-6 py-10 text-[var(--ink)]">
        <div ref={tabsRef} className="md:scroll-mt-[var(--topbar-h)]" aria-hidden="true" />
        <div role="tablist" aria-label="Sections" className="sticky top-0 md:top-[var(--topbar-h)] z-40 bg-[var(--cream)] flex gap-2 py-3 mb-8 overflow-x-auto border-b border-[var(--ink)]/30 -mx-6 px-6">
          {TABS.map(([k, label]) => (
            <button key={k} id={`tab-${k}`} role="tab" aria-selected={tab === k} aria-controls={`panel-${k}`} tabIndex={tab === k ? 0 : -1} onClick={() => go(k, tabsRef.current?.getBoundingClientRect().top < 0)} onKeyDown={onKey}
              className={`f-n text-sm px-4 min-h-11 shrink-0 border border-[var(--ink)] ${tab === k ? "bg-[var(--ink)] text-[var(--cream)] font-bold" : "hover:bg-[var(--ink)]/10"}`}>{label}</button>))}
        </div>
        <div id="panel-match" role="tabpanel" aria-labelledby="tab-match" hidden={tab !== "match"} className="space-y-8">
          {league && <Edges data={data} cls="border border-[var(--ink)]" />}
          {league && (
            <label className="flex flex-wrap items-center gap-3 f-n text-sm"><span className="font-bold">Fixture</span>
              <select value={fxi} onChange={(e) => setFxi(+e.target.value)} className="border border-[var(--ink)] bg-[var(--cream)] px-2 min-h-10">
                {data.fixtures.map((f, i) => <option key={i} value={i}>GW{f.gw ?? "?"} {f.date}: {f.home} v {f.away}</option>)}</select></label>
          )}
          <Sandbox sc={sc} cls="border border-[var(--ink)]" />
          <MatchSim sc={sc} cls="border border-[var(--ink)]" />
        </div>
        <div id="panel-results" role="tabpanel" aria-labelledby="tab-results" hidden={tab !== "results"} className="space-y-8">
          <Recap data={data} cls="border border-[var(--ink)]" />
          <Results data={data} focus={league ? null : club} cls="border border-[var(--ink)]" />
          <Gameweeks data={data} focus={league ? null : club} cls="border border-[var(--ink)]" />
          <SimTrack data={data} cls="border border-[var(--ink)]" />
        </div>
        <div id="panel-testing" role="tabpanel" aria-labelledby="tab-testing" hidden={tab !== "testing"} className="space-y-8">
          <Validation sc={sc} cardCls="border border-[var(--ink)] md:-ml-px first:ml-0" />
          {league && <OddFactors data={data} cls="border border-[var(--ink)]" />}
          {league && <Ablation data={data} cls="border border-[var(--ink)]" />}
        </div>
        {league && <div id="panel-ratings" role="tabpanel" aria-labelledby="tab-ratings" hidden={tab !== "ratings"}><Ratings data={data} setClub={setClub} /></div>}
        {fav && <div id="panel-tactics" role="tabpanel" aria-labelledby="tab-tactics" hidden={tab !== "tactics"}><Matchups data={data} sc={sc} cls="border border-[var(--ink)]" /></div>}
      </section>
      </main>
      <footer className="border-t border-[var(--ink)] px-6 py-6 text-sm f-n text-[var(--ink)]">Unofficial fan project, not affiliated with any club. Not betting advice. Club colours are the 2026/27 home kit shades from Wikipedia's kit data{data.assumedColours?.length ? `, with estimates where it has no usable value (${data.assumedColours.join(", ")})` : ""}; approximate, a styling choice, not official branding. Numbers from the repository model, exported {data.generated.replace("T", " ")}. <a className="underline" href="../dashboard.html">Live scoring dashboard</a></footer>
    </div>
  );
}

const Msg = ({ children, action }) => <main className="p-10 text-[#F5F0E6] f-n bg-[#0D0D0D] min-h-screen"><p role="status" className="max-w-xl text-base">{children}</p>{action}</main>;

export default function App() {
  const [data, setData] = useState(null), [err, setErr] = useState(false), [tries, setTries] = useState(0);
  useEffect(() => { setErr(false); fetch("./data.json").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(setData).catch(() => setErr(true)); }, [tries]);
  if (err) return <Msg action={<button onClick={() => setTries(tries + 1)} className="mt-4 border border-[#F5F0E6] px-4 py-3 font-bold">Try again</button>}>The forecasts could not be loaded. Check your connection and try again. If it keeps failing, the data file has not been published yet.</Msg>;
  if (!data) return <Msg>Loading the latest forecasts...</Msg>;
  if (!data.fixtures?.length) return <Msg action={<a className="underline mt-4 inline-block" href="../dashboard.html">See past results on the dashboard</a>}>No upcoming matches are logged yet. Forecasts appear here once the next gameweek is within a week of kickoff.</Msg>;
  return <Main data={data} />;
}
