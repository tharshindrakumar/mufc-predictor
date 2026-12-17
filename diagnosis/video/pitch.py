"""Pitch geometry: map image points to pitch metres with a homography, and take a player's foot point from a box."""
import cv2
import numpy as np

PITCH_L, PITCH_W = 105.0, 68.0   # metres; shortcut: fixed size, real pitches vary (100-110 x 64-75), fine for a demo

# Landmarks in pitch metres (x along the length, y across), used as calibration targets. Add more as the keypoint detector needs them.
CORNERS = np.array([[0, 0], [PITCH_L, 0], [PITCH_L, PITCH_W], [0, PITCH_W]], dtype=np.float32)

def homography(img_pts, pitch_pts):
    """3x3 matrix mapping image pixels to pitch metres. Needs 4+ matching points; with more than 4 RANSAC drops bad ones."""
    img, pit = np.asarray(img_pts, np.float32), np.asarray(pitch_pts, np.float32)
    if len(img) < 4 or len(img) != len(pit): raise ValueError("need 4 or more matching points")
    H, _ = cv2.findHomography(img, pit, cv2.RANSAC if len(img) > 4 else 0, 3.0)
    if H is None: raise ValueError("points do not define a homography (collinear?)")
    return H

def to_pitch(H, pts):
    """Map Nx2 image points to Nx2 pitch metres."""
    p = np.asarray(pts, np.float32).reshape(-1, 1, 2)
    return cv2.perspectiveTransform(p, H).reshape(-1, 2)

def foot_points(xyxy):
    """Bottom-centre of each box (Nx4 x1,y1,x2,y2): where the player touches the ground, which is what the homography is valid for."""
    b = np.asarray(xyxy, np.float32).reshape(-1, 4)
    return np.stack([(b[:, 0] + b[:, 2]) / 2, b[:, 3]], axis=1)

def inside(pts, margin=3.0):
    """Mask of points on the pitch (plus a margin in metres); filters out the crowd and bad projections."""
    p = np.asarray(pts).reshape(-1, 2)
    return (p[:, 0] > -margin) & (p[:, 0] < PITCH_L + margin) & (p[:, 1] > -margin) & (p[:, 1] < PITCH_W + margin)

def load_calibration(path):
    """Homography from a JSON file {"image": [[x, y], ...], "pitch": [[x, y], ...]}: 4+ pixel points and the same spots in pitch metres.
    shortcut: one fixed homography, so it only suits a static wide camera; a panning broadcast camera needs per-frame calibration."""
    import json
    c = json.load(open(path)); return homography(c["image"], c["pitch"])

def to_pitch_table(tracks, H):
    """Image-space tracks (frame, track_id, team, x1, y1, x2, y2) -> pitch metres (frame, track_id, team, x, y), dropping points off the pitch.
    H is one 3x3 matrix (static camera) or a callable frame -> matrix or None (per-frame calibration; frames with None are dropped)."""
    import pandas as pd
    cols, parts = ["frame", "track_id", "team"], []
    for f, g in (tracks.groupby("frame") if callable(H) else [(None, tracks)]):
        h = H(f) if callable(H) else H
        if h is None: continue
        xy = to_pitch(h, foot_points(g[["x1", "y1", "x2", "y2"]].to_numpy()))
        t = g[cols].copy(); t["x"], t["y"] = xy[:, 0], xy[:, 1]; parts.append(t[inside(xy)])
    return pd.concat(parts).reset_index(drop=True) if parts else pd.DataFrame(columns=cols + ["x", "y"])

def merge_tracks(pt, max_gap=40, vmax=9.0, slack=2.0):
    """Stitch broken identities: a track that ends and a same-team track that starts `max_gap` frames or fewer later, close enough that a
    player at `vmax` m/s (plus `slack` m of noise) could cover it, are one player. Greedy by distance, one successor and one predecessor each."""
    if pt.empty: return pt
    pt = pt.sort_values(["track_id", "frame"]); g = pt.groupby("track_id")
    first, last = g.first(), g.last(); fps = 25.0; pairs = []
    for a, ra in last.iterrows():
        for b, rb in first.iterrows():
            gap = rb.frame - ra.frame
            if a == b or ra.team != rb.team or not 0 < gap <= max_gap: continue
            d = float(np.hypot(ra.x - rb.x, ra.y - rb.y))
            if d <= vmax * gap / fps + slack: pairs.append((d, a, b))
    nxt, prev, parent = {}, set(), {t: t for t in first.index}
    find = lambda t: t if parent[t] == t else find(parent[t])
    for d, a, b in sorted(pairs):
        if a in nxt or b in prev or find(a) == find(b): continue
        nxt[a] = b; prev.add(b); parent[find(b)] = find(a)
    out = pt.copy(); out["track_id"] = out.track_id.map(find); return out.sort_values(["frame", "track_id"]).reset_index(drop=True)

def smooth(pt, window=7):
    """Centred rolling mean of each track's x and y over `window` frames (detection noise, magnified 25x per second, otherwise looks like running)."""
    pt = pt.sort_values(["track_id", "frame"]).copy()
    for c in ("x", "y"): pt[c] = pt.groupby("track_id")[c].transform(lambda v: v.rolling(window, center=True, min_periods=1).mean())
    return pt.sort_values(["frame", "track_id"]).reset_index(drop=True)

class HomographyTrack:
    """Per-frame homography from sparse calibrations {frame: H}. Between two calibrations no more than `hold` frames apart it blends them
    linearly (the camera pans smoothly, so holding the last one makes every position lag the pan); after the last one, or across a gap,
    it holds the latest earlier calibration for up to `hold` frames. Blending normalised homographies is exact for small moves."""
    def __init__(self, hs, hold=30): self.hs, self.hold, self.frames = hs, hold, np.array(sorted(hs))
    def __call__(self, frame):
        i = np.searchsorted(self.frames, frame, side="right") - 1
        if i < 0 or frame - self.frames[i] > self.hold: return None
        f0 = int(self.frames[i]); H0 = self.hs[f0]
        if i + 1 < len(self.frames) and (f1 := int(self.frames[i + 1])) - f0 <= self.hold:
            t = (frame - f0) / (f1 - f0); return (1 - t) * H0 + t * self.hs[f1]
        return H0

def plausible(H, size):
    """Reject calibrations that put the middle of the image far off the pitch or are not finite (a bad fit, not a camera move)."""
    if H is None or not np.isfinite(H).all(): return False
    w, h = size; p = to_pitch(H, [[w / 2, h / 2], [w / 2, h * 0.9]])
    return bool(np.isfinite(p).all() and (p[:, 0] > -30).all() and (p[:, 0] < PITCH_L + 30).all() and (p[:, 1] > -30).all() and (p[:, 1] < PITCH_W + 30).all())

def homography_from_projection(P):
    """Image -> pitch (0..105 x 0..68 m) homography from a 3x4 camera projection P, as PnLCalib returns per frame.
    P maps pitch-centred coordinates (x - 52.5, y - 34, z, 1) to pixels; players stand on z = 0, so drop the z column and invert."""
    P = np.asarray(P, float); G = P[:, [0, 1, 3]]                    # ground-plane map: (xc, yc, 1) -> pixels
    shift = np.array([[1, 0, PITCH_L / 2], [0, 1, PITCH_W / 2], [0, 0, 1.0]])   # centred -> corner-origin metres
    H = shift @ np.linalg.inv(G)
    return H / H[2, 2]
