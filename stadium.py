"""Original isometric stadium illustration (SVG). Not used by the current landing page; kept for reuse."""
import math, random
import numpy as np

S, C = 3.3, math.sqrt(3) / 2          # iso scale, cos30
RED, RED_D, RED_DD, YEL = "#E1251B", "#B4190F", "#7C100B", "#FFD23F"
CHALK, T0, T1, T2, T3 = "#F2F7F9", "#062B3A", "#0A4A63", "#0F5068", "#0A3446"

def stadium_svg():
    pts, els, rnd = [], [], random.Random(7)
    def P(x, y, z):
        p = ((x - y) * C * S, (x + y) * .5 * S - z * S * .95); pts.append(p); return p
    def poly(ps, fill, op=1, stroke=None, sw=.6):
        s = f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in ps)}" fill="{fill}"' + (f' fill-opacity="{op}"' if op != 1 else "")
        return s + (f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' if stroke else "") + "/>"
    def line(a, b, col, w=.8, op=1): els.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{col}" stroke-width="{w}" stroke-opacity="{op}" stroke-linecap="round"/>')
    def box(x0, x1, y0, y1, z0, z1, top, fy, fx):   # visible faces only: +y, +x, top
        els.append(poly([P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)], fy))
        els.append(poly([P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)], fx))
        els.append(poly([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], top))

    # floating base
    box(-104, 66, -86, 52, -5, 0, T1, T3, "#07293A")
    # pitch: 105 x 68, striped
    n = 14
    for i in range(n):
        x0 = -52.5 + 105 * i / n; x1 = x0 + 105 / n
        els.append(poly([P(x0, -34, .05), P(x1, -34, .05), P(x1, 34, .05), P(x0, 34, .05)], "#148F8A" if i % 2 else "#107F7C"))
    W = "#F2F7F9"
    def rect(x0, x1, y0, y1, w=.9):
        c = [P(x0, y0, .1), P(x1, y0, .1), P(x1, y1, .1), P(x0, y1, .1)]
        for a, b in zip(c, c[1:] + c[:1]): line(a, b, W, w, .85)
    rect(-52.5, 52.5, -34, 34, 1.1); line(P(0, -34, .1), P(0, 34, .1), W, .9, .85)
    for sg in (-1, 1):
        rect(sg * 52.5, sg * (52.5 - 16.5), -20.15, 20.15); rect(sg * 52.5, sg * (52.5 - 5.5), -9.15, 9.15)
    ring = [P(9.15 * math.cos(a), 9.15 * math.sin(a), .1) for a in np.linspace(0, 2 * math.pi, 40)]
    for a, b in zip(ring, ring[1:] + ring[:1]): line(a, b, W, .9, .85)

    def stand(axis, base, l0, l1, prof, roof, cap_end=True):
        pt = (lambda l, d, z: P(l, -(base + d), z)) if axis == "x" else (lambda l, d, z: P(-(base + d), l, z))
        def quad(da, za, db, zb): return [pt(l0, da, za), pt(l1, da, za), pt(l1, db, zb), pt(l0, db, zb)]
        for kind, (da, za), (db, zb) in prof:
            if kind == "seat":
                els.append(poly(quad(da, za, db, zb), RED))
                rows = max(4, int((db - da) / 1.1))
                for k in range(1, rows):
                    t = k / rows; line(pt(l0, da + (db - da) * t, za + (zb - za) * t), pt(l1, da + (db - da) * t, za + (zb - za) * t), RED_D, .55, .8)
                for l in np.arange(l0 + 5, l1, 8.5): line(pt(l, da, za), pt(l, db, zb), RED_DD, .6, .55)
                for _ in range(int((l1 - l0) * (db - da) * .11)):
                    l, t = rnd.uniform(l0 + .5, l1 - .5), rnd.uniform(.05, .95); x, y = pt(l, da + (db - da) * t, za + (zb - za) * t)
                    col = rnd.choices([RED_DD, "#3b0a07", CHALK, YEL], [5, 3, 1.1, 1])[0]
                    els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r=".95" fill="{col}" fill-opacity=".85"/>')
            else:
                els.append(poly(quad(da, za, db, zb), T2 if kind == "wall" else T3))
        if cap_end:   # visible end profile
            outline = [(0, 0), (0, prof[0][1][1]), *[p for _, _, p in prof], (prof[-1][2][0] + 6, prof[-1][2][1] + 1), (prof[-1][2][0] + 6, 0)]
            els.append(poly([pt(l1, d, z) for d, z in outline], T3, 1, "#052233", .5))
        rd0, rd1, rz0, rz1 = roof   # cantilever roof: front face, trim, top
        els.append(poly([pt(l0, rd0, rz0), pt(l1, rd0, rz0), pt(l1, rd0, rz1), pt(l0, rd0, rz1)], "#DCE8EE"))
        els.append(poly([pt(l0, rd0, rz0), pt(l1, rd0, rz0), pt(l1, rd0, rz0 + .9), pt(l0, rd0, rz0 + .9)], YEL))
        els.append(poly([pt(l0, rd0, rz1), pt(l1, rd0, rz1), pt(l1, rd1, rz1), pt(l0, rd1, rz1)], CHALK))
        for l in np.arange(l0 + 8, l1, 16): line(pt(l, rd0, rz1), pt(l, rd1, rz1), "#B9CCD6", .6, .8)
        els.append(poly([pt(l1, rd0, rz0), pt(l1, rd1, rz0), pt(l1, rd1, rz1), pt(l1, rd0, rz1)], "#9FB6C2"))

    tall = [("seat", (0, 1), (12, 11)), ("conc", (12, 11), (15, 11)), ("wall", (15, 11), (15, 15)), ("seat", (15, 15), (33, 34))]
    short = [("seat", (0, 1), (10, 9)), ("conc", (10, 9), (12, 9)), ("wall", (12, 9), (12, 12)), ("seat", (12, 12), (26, 27))]
    stand("y", 59, -40, 40, short, (16, 30, 29, 31))      # west (behind the goal)
    stand("x", 41, -58, 58, tall, (20, 38, 37, 39.5))     # north (the long main stand)
    # advertising boards (yellow) round the pitch
    box(-52.5, 52.5, -36.4, -35.4, 0, 1.6, YEL, "#E6B92C", "#C99B19"); box(-54.5, -53.5, -34, 34, 0, 1.6, YEL, "#E6B92C", "#C99B19")
    box(-52.5, 52.5, 35.4, 36.4, 0, 1.6, YEL, "#E6B92C", "#C99B19"); box(53.5, 54.5, -34, 34, 0, 1.6, YEL, "#E6B92C", "#C99B19")
    # near sides are cut away so the pitch stays visible: low wall only
    box(-58, 58, 41, 45, 0, 3.2, RED_D, RED_DD, "#5d0c08"); box(60, 64, -40, 45, 0, 3.2, RED_D, RED_DD, "#5d0c08")

    xs, ys = [p[0] for p in pts], [p[1] for p in pts]; pad = 30
    x0, y0, x1, y1 = min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + 70
    cx = (min(xs) + max(xs)) / 2
    shadow = f'<ellipse cx="{cx:.0f}" cy="{max(ys) + 38:.0f}" rx="{(max(xs) - min(xs)) * .42:.0f}" ry="26" fill="#000" fill-opacity=".4" filter="url(#b)"/>'
    return (f'<svg viewBox="{x0:.0f} {y0:.0f} {x1 - x0:.0f} {y1 - y0:.0f}" role="img" aria-label="Illustration of a football stadium in isometric view, red seats, white roofs">'
            f'<defs><filter id="b" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="14"/></filter></defs>{shadow}<g>{"".join(els)}</g></svg>')
