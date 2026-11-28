// Palette swap helper: keep a club's hue but move its lightness until it has >= 3:1 contrast on BOTH the dark (#0D0D0D) and cream (#F5F0E6) surfaces.
export const INK = "#0D0D0D", CREAM = "#F5F0E6";
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
const lin = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
export const lum = (h) => { const [r, g, b] = rgb(h).map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
function toHsl(h) {
  const [r, g, b] = rgb(h), max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2, d = max - min;
  let s = 0, hh = 0;
  if (d) { s = d / (1 - Math.abs(2 * l - 1)); hh = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4; hh *= 60; if (hh < 0) hh += 360; }
  return [hh, s, l];
}
function fromHsl(h, s, l) {
  const c = (1 - Math.abs(2 * l - 1)) * s, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m = l - c / 2;
  const [r, g, b] = h < 60 ? [c, x, 0] : h < 120 ? [x, c, 0] : h < 180 ? [0, c, x] : h < 240 ? [0, x, c] : h < 300 ? [x, 0, c] : [c, 0, x];
  return "#" + [r, g, b].map((v) => Math.round((v + m) * 255).toString(16).padStart(2, "0")).join("");
}
// Scan lightness (hue and saturation kept) and take the value nearest the original that meets every contrast rule.
function fit(base, rules, maxL = 0.98) {
  const [h, s, l0] = toHsl(base); let best = null;
  for (let l = 0.02; l <= maxL; l += 0.005) {
    const c = fromHsl(h, s, l);
    if (rules.every(([bg, min]) => contrast(c, bg) >= min) && (!best || Math.abs(l - l0) < Math.abs(best.l - l0))) best = { l, c };
  }
  return best ? best.c : base;
}
export const mix = (a, b, t) => "#" + [1, 3, 5].map((i) => Math.round(parseInt(a.slice(i, i + 2), 16) * t + parseInt(b.slice(i, i + 2), 16) * (1 - t)).toString(16).padStart(2, "0")).join("");
const onText = (bg) => (contrast(bg, CREAM) >= contrast(bg, INK) ? CREAM : INK);

// hero = a dark shade of the club's main colour; pop = its bright trim colour, readable on that hero; acc = the club colour readable on cream.
export function palette({ main, pop, acc }) {
  const [h, s] = toHsl(main), hero = fromHsl(h, Math.min(s, 0.75), 0.13);
  const a = fit(acc || main, [[CREAM, 3]]), p = fit(pop, [[hero, 4.5]], 0.8), dot = fit(main, [[hero, 3]], 0.8);   // dot = the club's own colour, readable on the hero (pitch nodes)
  // neutral bar segments on the hero: the loss colour is whichever neutral contrasts most with the club's trim colour, so the win segment always reads as the win
  const draw = mix(CREAM, hero, 0.2), loss = [0.45, 0.85].map((t) => mix(CREAM, hero, t)).sort((x, y) => contrast(p, y) - contrast(p, x))[0];
  return { hero, acc: a, onAcc: onText(a), pop: p, onPop: onText(p), draw, loss, dot };
}
