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
export function accentFor(base) {
  const [h, s, l0] = toHsl(base); let best = null;
  for (let l = 0.02; l <= 0.98; l += 0.005) {
    const c = fromHsl(h, s, l);
    if (contrast(c, INK) >= 3 && contrast(c, CREAM) >= 3 && (!best || Math.abs(l - l0) < Math.abs(best.l - l0))) best = { l, c };
  }
  const acc = best ? best.c : base;
  return { acc, on: contrast(acc, CREAM) >= contrast(acc, INK) ? CREAM : INK };   // readable text colour for buttons on the accent
}
