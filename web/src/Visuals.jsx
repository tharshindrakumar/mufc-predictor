import { useEffect, useRef, useState } from "react";
import { pct } from "./Panels";
// Four original hero illustrations. Only ink #0D0D0D, red #DA291C and cream #F5F0E6 plus alpha mixes of them.
const INK = "#0D0D0D", RED = "#DA291C", CREAM = "#F5F0E6";
const pent = (cx, cy, r, rot) => [...Array(5)].map((_, k) => [cx + r * Math.cos(rot + (k * 2 * Math.PI) / 5), cy + r * Math.sin(rot + (k * 2 * Math.PI) / 5)]);
const pts = (a) => a.map((p) => p.join(",")).join(" ");

/* 1. Vintage stitched leather ball, red telemetry rings and a cream probability ticket */
export function BallTicket({ mu, xg, home, away }) {
  const c = [230, 235], center = pent(...c, 50, -Math.PI / 2);
  const outer = [...Array(5)].map((_, k) => { const a = -Math.PI / 2 + (k * 2 * Math.PI) / 5; return pent(c[0] + 128 * Math.cos(a), c[1] + 128 * Math.sin(a), 46, a + Math.PI / 2); });
  const seams = [];
  center.forEach((v, k) => { const a = -Math.PI / 2 + (k * 2 * Math.PI) / 5; seams.push([v, [c[0] + 82 * Math.cos(a), c[1] + 82 * Math.sin(a)]]); });
  outer.forEach((P, k) => { const Q = outer[(k + 1) % 5]; let best = [1e9]; P.forEach((p) => Q.forEach((q) => { const d = Math.hypot(p[0] - q[0], p[1] - q[1]); if (d < best[0]) best = [d, p, q]; })); seams.push([best[1], best[2]]); });
  return (
    <svg viewBox="0 0 560 520" className="w-full h-auto floaty" role="img" aria-label="Floating stitched leather football with telemetry rings and a matchday probability ticket">
      <defs>
        <clipPath id="ballclip"><circle cx={c[0]} cy={c[1]} r="150" /></clipPath>
        <radialGradient id="shade" cx=".35" cy=".3" r=".85"><stop offset="0" stopColor={INK} stopOpacity="0" /><stop offset=".6" stopColor={INK} stopOpacity=".12" /><stop offset="1" stopColor={INK} stopOpacity=".55" /></radialGradient>
        <filter id="blur14" x="-60%" y="-150%" width="220%" height="400%"><feGaussianBlur stdDeviation="14" /></filter><filter id="blur3"><feGaussianBlur stdDeviation="3" /></filter>
        <filter id="tshadow" x="-20%" y="-20%" width="150%" height="170%"><feDropShadow dx="8" dy="14" stdDeviation="9" floodColor={INK} floodOpacity=".35" /></filter>
      </defs>
      <ellipse cx="240" cy="468" rx="140" ry="20" fill={INK} opacity=".35" filter="url(#blur14)" />
      <g className="spin"><circle cx={c[0]} cy={c[1]} r="188" fill="none" stroke={RED} strokeWidth="1.5" strokeDasharray="3 7" />
        {[...Array(48)].map((_, k) => { const a = (k * Math.PI * 2) / 48; return <line key={k} x1={c[0] + 196 * Math.cos(a)} y1={c[1] + 196 * Math.sin(a)} x2={c[0] + (k % 4 ? 202 : 212) * Math.cos(a)} y2={c[1] + (k % 4 ? 202 : 212) * Math.sin(a)} stroke={RED} strokeWidth="1.2" />; })}</g>
      <g className="spinr"><circle cx={c[0]} cy={c[1]} r="172" fill="none" stroke={RED} strokeWidth="2.5" strokeDasharray="90 40 10 40" /></g>
      <circle cx={c[0]} cy={c[1]} r="150" fill={CREAM} stroke={INK} strokeWidth="1.5" />
      <g clipPath="url(#ballclip)">
        {outer.map((P, k) => <polygon key={k} points={pts(P)} fill={INK} />)}
        <polygon points={pts(center)} fill={INK} />
        {seams.map(([a, b], k) => <line key={k} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke={INK} strokeWidth="2" />)}
        {seams.map(([a, b], k) => <line key={"s" + k} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke={CREAM} strokeWidth="1" strokeDasharray="3 3" />)}
        {[center, ...outer].map((P, k) => <polygon key={"t" + k} points={pts(P)} fill="none" stroke={RED} strokeWidth="1.2" strokeDasharray="2 3" transform={`translate(${(c[0] - P[0][0]) * 0},0)`} />)}
        <circle cx={c[0]} cy={c[1]} r="150" fill="url(#shade)" />
        <ellipse cx="170" cy="165" rx="48" ry="26" fill={CREAM} opacity=".7" filter="url(#blur14)" transform="rotate(-30 170 165)" />
      </g>
      <circle cx={c[0]} cy={c[1]} r="150" fill="none" stroke={INK} strokeWidth="2" />
      <g transform="translate(272 322) rotate(-5)" filter="url(#tshadow)">
        <path d="M0 0h250v54a10 10 0 0 0 0 20v54H0v-54a10 10 0 0 0 0-20z" fill={CREAM} stroke={INK} strokeWidth="1" />
        <line x1="172" y1="8" x2="172" y2="120" stroke={INK} strokeWidth="1" strokeDasharray="3 3" />
        <text x="14" y="22" fontFamily="JetBrains Mono, monospace" fontSize="9" fill={INK}>MATCHDAY PROBABILITY</text>
        <text x="14" y="46" fontFamily="Playfair Display, serif" fontSize="19" fontWeight="900" fill={INK}>{home.toUpperCase()}</text>
        <text x="14" y="64" fontFamily="Playfair Display, serif" fontSize="12" fontStyle="italic" fill={INK}>v {away.toUpperCase()}</text>
        <text x="14" y="92" fontFamily="JetBrains Mono, monospace" fontSize="13" fontWeight="700" fill={INK}>{pct(mu[0])} / {pct(mu[1])} / {pct(mu[2])}</text>
        <text x="14" y="112" fontFamily="JetBrains Mono, monospace" fontSize="10" fill={INK}>xG {xg[0].toFixed(2)} vs {xg[1].toFixed(2)}</text>
        <g transform="translate(182 14) rotate(-6)"><rect width="56" height="24" fill="none" stroke={RED} strokeWidth="2" /><text x="28" y="16" fontFamily="JetBrains Mono, monospace" fontSize="10" fontWeight="700" fill={RED} textAnchor="middle">ADMIT 1</text></g>
        {[...Array(15)].map((_, k) => <rect key={k} x={182 + k * 3.7} y="56" width={k % 3 ? 1.4 : 2.4} height="48" fill={INK} />)}
      </g>
    </svg>
  );
}

/* 2. Glassmorphic floodlit match card with a glowing red rim and live bars */
export function GlassCard({ mu, f, xg, curve }) {
  const mx = Math.max(...curve), path = curve.map((v, i) => `${i ? "L" : "M"}${(i / (curve.length - 1)) * 300},${70 - (v / mx) * 60}`).join(" ");
  const rows = [["WIN", mu[0], "var(--red)"], ["DRAW", mu[1], "color-mix(in srgb, var(--cream) 45%, transparent)"], ["LOSS", mu[2], "color-mix(in srgb, var(--cream) 85%, transparent)"]];
  return (
    <div className="relative mx-auto max-w-md" style={{ perspective: 1000 }}>
      <div aria-hidden className="absolute -inset-24 glowp" style={{ background: "radial-gradient(60% 55% at 50% 30%, color-mix(in srgb, var(--cream) 22%, transparent), transparent 70%), radial-gradient(40% 40% at 50% 70%, color-mix(in srgb, var(--red) 40%, transparent), transparent 70%)" }} />
      <div className="relative floaty rounded-3xl p-6 backdrop-blur-xl" style={{ transform: "rotateX(6deg) rotateY(-8deg)", background: "color-mix(in srgb, var(--cream) 7%, transparent)", border: "1px solid color-mix(in srgb, var(--cream) 28%, transparent)", boxShadow: "0 0 0 1px color-mix(in srgb, var(--red) 70%, transparent), 0 0 60px color-mix(in srgb, var(--red) 45%, transparent), inset 0 1px 0 color-mix(in srgb, var(--cream) 40%, transparent)" }}>
        <div className="flex justify-between items-center f-n text-[11px] text-[var(--cream)]"><span className="flex items-center gap-2"><i className="inline-block w-2 h-2 rounded-full bg-[var(--red)] glowp" />LIVE MODEL</span><span>GW{f.gw ?? "?"} {f.date}</span></div>
        <p className="f-d text-2xl font-extrabold mt-3 text-[var(--cream)]">{f.home} <span className="text-[var(--red)]">v</span> {f.away}</p>
        <div className="mt-5 space-y-3">{rows.map(([n, v, col]) => (
          <div key={n}><div className="flex justify-between f-n text-xs text-[var(--cream)] mb-1"><span>{n}</span><span className="font-bold">{pct(v)}</span></div>
            <div className="h-2.5 rounded-full overflow-hidden" style={{ background: "color-mix(in srgb, var(--cream) 10%, transparent)" }}><div className="h-full rounded-full relative overflow-hidden" style={{ width: pct(v), background: col, boxShadow: n === "WIN" ? "0 0 14px var(--red)" : "none", transition: "width .3s" }}><span className="absolute inset-0" style={{ background: "linear-gradient(90deg, transparent, color-mix(in srgb, var(--cream) 50%, transparent), transparent)", animation: "shimmer 2.6s linear infinite" }} /></div></div></div>
        ))}</div>
        <svg viewBox="0 0 300 80" className="w-full mt-5" aria-hidden><path d={path + " L300,75 L0,75Z"} fill="color-mix(in srgb, var(--red) 25%, transparent)" /><path d={path} fill="none" stroke="var(--red)" strokeWidth="2" style={{ filter: "drop-shadow(0 0 6px var(--red))" }} /></svg>
        <p className="f-n text-[11px] text-[var(--cream)] mt-1">xG {xg[0].toFixed(2)} vs {xg[1].toFixed(2)}. Curve: goal-difference distribution.</p>
      </div>
    </div>
  );
}

/* 3. Isometric tactical pitch. Click: the camera pans from 3D isometric to a flat top-down view with both full formations in their own halves.
   Formation shapes come from config.py (hand-maintained), 3D-view positions are illustrative: the model has no lineup or shot data. */
// Where a coach would put people: pairs sit central, back fours have wide full-backs, front threes spread wider than midfield threes.
const SP = { 1: [0], 2: [-9, 9], 3: [-15, 0, 15], 4: [-24, -8, 8, 24], 5: [-28, -14, 0, 14, 28] };
const lay = (shape, [x0, x1]) => {   // x0 = own goal line, x1 = front line (pitch coordinates, so the sign gives the attacking direction)
  const L = [1, ...shape.split("-").map(Number)], n = L.length, fwd = Math.sign(x1 - x0);
  return L.flatMap((c, i) => {
    const ys = c === 3 && i === n - 1 ? [-19, 0, 19] : SP[c] || [...Array(c)].map((_, j) => -28 + (56 / (c - 1)) * j);
    return ys.map((y) => { let x = x0 + (x1 - x0) * (i / (n - 1)); if (i === 1 && c >= 4 && Math.abs(y) > 20) x += 4 * fwd; if (i === n - 1 && c === 3 && Math.abs(y) > 15) x -= 3 * fwd; return [x, y]; });
  });
};
export function IsoPitch({ fm }) {
  const mu = fm?.mu || { team: "Man United", shape: "4-2-3-1", assumed: true }, opp = fm?.opp || { team: "Opposition", shape: "4-4-2", assumed: true };
  const [e, setE] = useState(0), [open, setOpen] = useState(false), raf = useRef(0), cur = useRef(0);
  useEffect(() => () => cancelAnimationFrame(raf.current), []);
  const go = (to) => {
    cancelAnimationFrame(raf.current);
    const from = cur.current, t0 = performance.now(), dur = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 1000;
    const step = (now) => {
      const k = dur ? Math.min((now - t0) / dur, 1) : 1, ease = k < 0.5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2;
      cur.current = from + (to - from) * ease; setE(cur.current); if (k < 1) raf.current = requestAnimationFrame(step);
    };
    raf.current = requestAnimationFrame(step);
  };
  const toggle = () => { setOpen(!open); go(open ? 0 : 1); };
  const S = 4.4, TS = 4.9, C = Math.sqrt(3) / 2, lerp = (a, b) => a + (b - a) * e;
  const P = (x, y, z = 0) => { const i = [(x - y) * C * S + 330, (x + y) * 0.5 * S - z * S * 0.95 + 222], t = [x * TS + 330, y * TS + 238]; return [lerp(i[0], t[0]), lerp(i[1], t[1])]; };
  const q = (...a) => a.map((p) => p.join(",")).join(" "), stripes = [...Array(12)];
  const line = (a, b, w = 1, o = 0.8) => <line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke={CREAM} strokeWidth={w} strokeOpacity={o} />;
  const ring = [...Array(40)].map((_, k) => P(9.15 * Math.cos((k / 40) * 6.283), 9.15 * Math.sin((k / 40) * 6.283)));
  const shots = [[34, -6, 52.5, 0, 3.4], [30, 10, 52.5, 2, 2.4], [38, 4, 52.5, -1, 2.8]];
  const muT = lay(mu.shape, [-47, -6]), muIso = lay(mu.shape, [-46, 22]), oppT = lay(opp.shape, [47, 6]), oppIso = (SP[+opp.shape.split("-")[0]] || SP[4]).map((y) => [36, y]), tag = (t) => `${t.team.toUpperCase()} ${t.shape} (${({ last_match: "LAST MATCH", predicted: "PREDICTED", confirmed: "CONFIRMED" })[t.source] || "ASSUMED"})`;
  const at = (a, b, z) => P(lerp(a[0], b[0]), lerp(a[1], b[1]), z * (1 - e));   // dot position morphs from the 3D layout to the formation
  return (
    <svg viewBox="0 0 660 470" className="w-full h-auto floaty cursor-pointer" style={{ animationPlayState: e > 0 ? "paused" : "running" }} role="button" tabIndex={0} aria-pressed={open}
      aria-label={`Pitch graphic. Activate to switch between isometric and top-down views of the formations: ${mu.team} ${mu.shape} in red, ${opp.team} ${opp.shape} in grey`}
      onClick={toggle} onKeyDown={(ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); toggle(); } }}>
      <defs><filter id="g6"><feGaussianBlur stdDeviation="6" /></filter><filter id="sh" x="-30%" y="-100%" width="160%" height="300%"><feGaussianBlur stdDeviation="16" /></filter>
        <marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill={RED} /></marker>
        <marker id="ar2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill={CREAM} fillOpacity=".7" /></marker></defs>
      <g opacity={e}><circle cx="46" cy="22" r="6" fill={RED} stroke={CREAM} strokeWidth="1.2" /><text x="60" y="26" fontFamily="JetBrains Mono, monospace" fontSize="12" fontWeight="700" fill={CREAM}>{tag(mu)}</text>
        <circle cx="46" cy="44" r="6" fill={CREAM} fillOpacity=".5" stroke={CREAM} strokeOpacity=".6" strokeWidth="1.2" /><text x="60" y="48" fontFamily="JetBrains Mono, monospace" fontSize="12" fill={CREAM} fillOpacity=".75">{tag(opp)}</text></g>
      <ellipse cx="330" cy="415" rx="250" ry="28" fill="#000" opacity={0.55 * (1 - e)} filter="url(#sh)" />
      <polygon points={q(P(-56, -38, -4), P(56, -38, -4), P(56, 38, -4), P(-56, 38, -4))} fill={CREAM} fillOpacity=".06" />
      <polygon points={q(P(-56, 38, -4), P(56, 38, -4), P(56, 38, 0), P(-56, 38, 0))} fill={CREAM} fillOpacity=".18" />
      <polygon points={q(P(56, -38, -4), P(56, 38, -4), P(56, 38, 0), P(56, -38, 0))} fill={CREAM} fillOpacity=".1" />
      {stripes.map((_, i) => { const x0 = -52.5 + (105 * i) / 12, x1 = x0 + 105 / 12; return <polygon key={i} points={q(P(x0, -34), P(x1, -34), P(x1, 34), P(x0, 34))} fill={CREAM} fillOpacity={i % 2 ? 0.05 : 0.11} />; })}
      {[[-52.5, -34, 52.5, -34], [52.5, -34, 52.5, 34], [52.5, 34, -52.5, 34], [-52.5, 34, -52.5, -34], [0, -34, 0, 34]].map(([a, b, c, d], i) => <g key={i}>{line(P(a, b), P(c, d), 1.4)}</g>)}
      {[-1, 1].map((s) => [[s * 52.5, -20, s * 36, -20], [s * 36, -20, s * 36, 20], [s * 36, 20, s * 52.5, 20]].map(([a, b, c, d], i) => <g key={s + "" + i}>{line(P(a, b), P(c, d))}</g>))}
      <polyline points={q(...ring, ring[0])} fill="none" stroke={CREAM} strokeOpacity=".8" />
      {[[-1, RED, "ar", mu.team, 1], [1, CREAM, "ar2", opp.team, -1]].map(([side, col, mk, name, dirn]) => {   // attack-direction arrows just outside each touchline
        const y = side * 43, a = P(-28 * dirn, y), b = P(28 * dirn, y), lab = P(-28 * dirn, y + side * 5);
        return <g key={mk} opacity={1 - e}><line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke={col} strokeOpacity={col === RED ? 0.95 : 0.6} strokeWidth="3" strokeLinecap="round" markerEnd={`url(#${mk})`} />
          <text x={lab[0]} y={lab[1]} fontFamily="JetBrains Mono, monospace" fontSize="10" fill={CREAM} fillOpacity=".8" textAnchor={dirn > 0 ? "start" : "end"}>{name.toUpperCase()} ATTACK</text></g>;
      })}
      {oppT.map((t, i) => { const s = oppIso[i] || t, p = at(s, t, 1); return <circle key={"o" + i} cx={p[0]} cy={p[1]} r="5.5" fill={CREAM} fillOpacity={0.5 * e} stroke={CREAM} strokeOpacity={i < oppIso.length ? 0.9 : e} strokeWidth="1.5" opacity={i < oppIso.length ? 1 : e} />; })}
      {muT.map((t, i) => { const p = at(muIso[i] || t, t, 1); return <g key={i}><circle cx={p[0]} cy={p[1]} r={10} fill={RED} opacity=".55" filter="url(#g6)" className="glowp" style={{ animationDelay: `${i * 0.25}s` }} /><circle cx={p[0]} cy={p[1]} r="5.5" fill={RED} stroke={CREAM} strokeWidth="1.5" /></g>; })}
      <text x="40" y="462" fontFamily="JetBrains Mono, monospace" fontSize="10" fill={CREAM} fillOpacity=".75">{open ? "CLICK AGAIN FOR THE 3D VIEW. SHAPE SOURCE IS LABELLED. NOT MODEL OUTPUT." : "CLICK THE PITCH FOR THE TOP-DOWN FORMATIONS. ARROWS SHOW EACH TEAM'S DIRECTION OF ATTACK."}</text>
    </svg>
  );
}

/* 4. Faceted metallic trophy in red and black with a dramatic studio shadow */
export function Trophy() {
  const g = (id, a) => <linearGradient id={id} x1="0" x2="1" y1="0" y2="1">{a.map(([o, c, op], i) => <stop key={i} offset={o} stopColor={c} stopOpacity={op} />)}</linearGradient>;
  const bands = [[80, 140, 160, 180], [140, 200, 180, 200], [200, 260, 200, 220], [260, 320, 220, 240]];
  return (
    <svg viewBox="0 0 400 560" className="w-full h-auto floaty" role="img" aria-label="Faceted metallic red and black trophy">
      <defs>
        {g("m1", [[0, INK, 1], [0.45, RED, 1], [0.6, CREAM, 0.7], [0.68, RED, 1], [1, INK, 1]])}{g("m2", [[0, RED, 1], [0.5, INK, 1], [0.58, CREAM, 0.55], [1, INK, 1]])}
        {g("m3", [[0, INK, 1], [0.4, INK, 1], [0.55, RED, 1], [1, INK, 1]])}{g("m4", [[0, RED, 1], [0.3, CREAM, 0.8], [0.45, RED, 1], [1, INK, 1]])}
        <filter id="blur18"><feGaussianBlur stdDeviation="18" /></filter>
      </defs>
      <polygon points="120,500 330,470 420,530 250,548" fill="#000" opacity=".6" filter="url(#blur18)" />
      <polygon points="150,470 160,470 330,520 300,545" fill="#000" opacity=".25" />
      {[["M60,150 C10,150 10,260 100,270", "M60,172 C34,176 34,242 96,252"], ["M340,150 C390,150 390,260 300,270", "M340,172 C366,176 366,242 304,252"]].map(([a, b], i) => <g key={i}><path d={a} fill="none" stroke={INK} strokeWidth="16" strokeLinecap="round" /><path d={a} fill="none" stroke="url(#m1)" strokeWidth="9" strokeLinecap="round" /><path d={b} fill="none" stroke={CREAM} strokeOpacity=".35" strokeWidth="1.5" /></g>)}
      {bands.map(([x0, x1, y0, y1], i) => <polygon key={i} points={`${x0},60 ${x1},60 ${y1},300 ${y0},300`} fill={`url(#m${(i % 2) + 1})`} stroke={INK} strokeWidth="1.5" />)}
      <polygon points="80,60 320,60 310,76 90,76" fill={CREAM} fillOpacity=".85" stroke={INK} strokeWidth="1.5" />
      <polygon points="200,150 240,190 200,230 160,190" fill={CREAM} stroke={INK} strokeWidth="2" /><polygon points="200,166 224,190 200,214 176,190" fill={RED} />
      <polygon points="160,300 240,300 215,326 185,326" fill="url(#m3)" stroke={INK} strokeWidth="1.5" />
      <polygon points="188,326 212,326 218,392 182,392" fill="url(#m4)" stroke={INK} strokeWidth="1.5" /><polygon points="200,338 222,358 200,378 178,358" fill="url(#m2)" stroke={INK} strokeWidth="1.5" />
      <polygon points="130,392 270,392 300,432 100,432" fill="url(#m2)" stroke={INK} strokeWidth="1.5" /><polygon points="130,392 270,392 262,402 138,402" fill={CREAM} fillOpacity=".7" />
      <polygon points="80,432 320,432 332,474 68,474" fill="url(#m3)" stroke={INK} strokeWidth="1.5" /><polygon points="80,432 320,432 324,442 76,442" fill={RED} />
      <polygon points="96,300 100,300 104,470 100,470" fill={CREAM} fillOpacity=".0" />
    </svg>
  );
}
