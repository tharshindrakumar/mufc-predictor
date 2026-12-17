"""Detect and track players in a video, give each track a team from its kit colour, and save the tracks. Footage stays on this machine.

    python track.py clip.mp4 --calib calib.json --out footage/out
writes tracks.csv (pixels), pitch.csv (metres) and pitch.mp4 (2D animation, no video pixels). Outputs go under footage/ by default: gitignored.
"""
import argparse
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import supervision as sv
from trackers import ByteTrackTracker
import pitch, render

HERE = Path(__file__).parent

def yolo_detector(weights, conf=0.3, device=None):
    """Detector callable: frame -> sv.Detections of people (COCO class 0). device None lets ultralytics pick (e.g. 'mps' on a Mac)."""
    from ultralytics import YOLO
    model = YOLO(str(weights))
    return lambda frame: sv.Detections.from_ultralytics(model(frame, classes=[0], conf=conf, verbose=False, device=device)[0])

def torso_colour(frame, box):
    """Median Lab colour of the shirt area (upper-middle of the box), robust to a bit of grass or arm in the crop."""
    x1, y1, x2, y2 = (int(v) for v in box); h, w = y2 - y1, x2 - x1
    crop = frame[y1 + int(.2 * h): y1 + int(.5 * h), x1 + int(.25 * w): x2 - int(.25 * w)]
    if crop.size == 0: return None
    return np.median(cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).reshape(-1, 3), axis=0)

def assign_teams(colours):
    """colours: {track_id: [Lab colour per sighting]} -> {track_id: 0 or 1} by k-means on each track's median colour.
    shortcut: referees and goalkeepers get forced into one of the two teams; add a third cluster or a distance cut-off if that matters."""
    ids = [k for k, v in colours.items() if len(v)]
    if len(ids) < 2: return {k: 0 for k in ids}
    X = np.float32([np.median(colours[k], axis=0) for k in ids])
    cv2.setRNGSeed(0)
    _, lab, _ = cv2.kmeans(X, 2, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.1), 10, cv2.KMEANS_PP_CENTERS)
    return {k: int(l) for k, l in zip(ids, lab.ravel())}

def track_video(video, detect, stride=1, max_frames=None):
    """Run `detect` on every `stride`-th frame, track with ByteTrack, and return DataFrame(frame, track_id, team, x1, y1, x2, y2)."""
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened(): raise FileNotFoundError(f"cannot open {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    tracker = ByteTrackTracker(frame_rate=fps / stride, track_activation_threshold=0.4, minimum_consecutive_frames=2)
    rows, colours, i = [], {}, -1
    while max_frames is None or i < max_frames - 1:
        ok, frame = cap.read()
        if not ok: break
        i += 1
        if i % stride: continue
        d = tracker.update(detect(frame)); d = d[d.tracker_id != -1]
        for box, tid in zip(d.xyxy, d.tracker_id):
            rows.append(dict(frame=i, track_id=int(tid), x1=box[0], y1=box[1], x2=box[2], y2=box[3]))
            c = torso_colour(frame, box)
            if c is not None: colours.setdefault(int(tid), []).append(c)
    cap.release()
    df = pd.DataFrame(rows, columns=["frame", "track_id", "x1", "y1", "x2", "y2"])
    df.insert(2, "team", df.track_id.map(assign_teams(colours)).fillna(-1).astype(int))
    return df

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("video"); g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--calib", help="JSON with image and pitch points for a static camera (see pitch.load_calibration)")
    g.add_argument("--auto-calib", action="store_true", help="per-frame calibration for a panning camera with PnLCalib (slow: about 2.5 s per calibrated frame)")
    a.add_argument("--calib-every", type=int, default=10, help="with --auto-calib, calibrate every Nth frame and hold in between")
    a.add_argument("--out", default=str(HERE / "footage" / "out")); a.add_argument("--weights", default=str(HERE / "weights" / "yolo26n.pt"))
    a.add_argument("--stride", type=int, default=1); a.add_argument("--max-frames", type=int); a.add_argument("--device")
    o = a.parse_args(); out = Path(o.out); out.mkdir(parents=True, exist_ok=True)
    tr = track_video(o.video, yolo_detector(o.weights, device=o.device), o.stride, o.max_frames); tr.to_csv(out / "tracks.csv", index=False)
    if o.auto_calib:
        import calib
        cap = cv2.VideoCapture(o.video); size = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))); cap.release()
        H = pitch.HomographyTrack(calib.calibrate_video(o.video, calib.Calibrator(size, device=o.device or "mps"), o.calib_every, o.max_frames), hold=3 * o.calib_every)
    else: H = pitch.load_calibration(o.calib)
    pt = pitch.smooth(pitch.merge_tracks(pitch.to_pitch_table(tr, H))); pt.to_csv(out / "pitch.csv", index=False)
    n = render.render(pt, out / "pitch.mp4", fps=25 / o.stride); print(f"{tr.track_id.nunique()} raw tracks -> {pt.track_id.nunique()} after merging, {len(pt)} on-pitch points, {n} frames -> {out}")
