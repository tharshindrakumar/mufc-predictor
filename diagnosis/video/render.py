"""Draw tracked pitch positions as coloured dots with trails on a plain white pitch. No video pixels are used."""
import cv2
import numpy as np
import pandas as pd
from pitch import PITCH_L, PITCH_W

SCALE, PAD = 10, 30                       # pixels per metre, border in pixels
TEAM_BGR = {0: (168, 95, 31), 1: (30, 96, 209), -1: (110, 110, 110)}   # team A blue, team B orange, others grey (BGR)
LINE = (190, 190, 190)

def _px(x, y): return int(PAD + x * SCALE), int(PAD + y * SCALE)

def pitch_canvas():
    """White canvas with the pitch markings in light grey."""
    c = np.full((int(PITCH_W * SCALE) + 2 * PAD, int(PITCH_L * SCALE) + 2 * PAD, 3), 255, np.uint8)
    rect = lambda a, b: cv2.rectangle(c, _px(*a), _px(*b), LINE, 2, cv2.LINE_AA)
    rect((0, 0), (PITCH_L, PITCH_W)); cv2.line(c, _px(PITCH_L / 2, 0), _px(PITCH_L / 2, PITCH_W), LINE, 2, cv2.LINE_AA)
    cv2.circle(c, _px(PITCH_L / 2, PITCH_W / 2), int(9.15 * SCALE), LINE, 2, cv2.LINE_AA)
    for s in (0, 1):   # penalty areas (16.5 x 40.3 m) and six-yard boxes (5.5 x 18.3 m)
        for depth, width in ((16.5, 40.32), (5.5, 18.32)):
            x0, x1 = (0, depth) if s == 0 else (PITCH_L - depth, PITCH_L)
            rect((x0, (PITCH_W - width) / 2), (x1, (PITCH_W + width) / 2))
    return c

def render(tracks, out_path, fps=25, trail=25):
    """tracks: DataFrame with frame, track_id, team (0, 1, or -1 for referee/other), x, y (metres). Writes an mp4 and returns the frame count."""
    base = pitch_canvas(); h, w = base.shape[:2]
    out = cv2.VideoWriter(str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    by_id = {k: g.sort_values("frame") for k, g in tracks.groupby("track_id")}
    frames = range(int(tracks.frame.min()), int(tracks.frame.max()) + 1)
    for f in frames:
        img = base.copy()
        for g in by_id.values():
            recent = g[(g.frame <= f) & (g.frame > f - trail)]
            if recent.empty or recent.frame.iloc[-1] != f: continue   # draw only tracks present in this frame
            col = TEAM_BGR[int(recent.team.iloc[-1])]
            pts = np.array([_px(x, y) for x, y in zip(recent.x, recent.y)], np.int32)
            if len(pts) > 1: cv2.polylines(img, [pts], False, col, 2, cv2.LINE_AA)
            cv2.circle(img, tuple(pts[-1]), 8, col, -1, cv2.LINE_AA); cv2.circle(img, tuple(pts[-1]), 8, (255, 255, 255), 1, cv2.LINE_AA)
        out.write(img)
    out.release()
    return len(frames)
