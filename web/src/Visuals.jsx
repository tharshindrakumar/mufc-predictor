import { useEffect, useRef, useState } from "react";

// Only ink #0D0D0D, the club accent and cream #F5F0E6 plus alpha mixes of them.
const INK = "#0D0D0D", RED = "var(--dot, var(--s-accent))", CREAM = "#F5F0E6";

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
    <div className="bg-[#0D0D0D]/85 p-3">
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
    </div>
  );
}
