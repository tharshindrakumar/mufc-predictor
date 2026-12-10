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
    """Image-space tracks (frame, track_id, team, x1, y1, x2, y2) -> pitch metres (frame, track_id, team, x, y), dropping points off the pitch."""
    import pandas as pd
    xy = to_pitch(H, foot_points(tracks[["x1", "y1", "x2", "y2"]].to_numpy()))
    t = tracks[["frame", "track_id", "team"]].copy(); t["x"], t["y"] = xy[:, 0], xy[:, 1]
    return t[inside(xy)].reset_index(drop=True)

def homography_from_projection(P):
    """Image -> pitch (0..105 x 0..68 m) homography from a 3x4 camera projection P, as PnLCalib returns per frame.
    P maps pitch-centred coordinates (x - 52.5, y - 34, z, 1) to pixels; players stand on z = 0, so drop the z column and invert."""
    P = np.asarray(P, float); G = P[:, [0, 1, 3]]                    # ground-plane map: (xc, yc, 1) -> pixels
    shift = np.array([[1, 0, PITCH_L / 2], [0, 1, PITCH_W / 2], [0, 0, 1.0]])   # centred -> corner-origin metres
    H = shift @ np.linalg.inv(G)
    return H / H[2, 2]
