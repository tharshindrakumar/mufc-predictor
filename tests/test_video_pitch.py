"""Pitch projection and 2D renderer on synthetic points. Skipped where the video environment (OpenCV) is not installed."""
import sys
from pathlib import Path
import numpy as np, pandas as pd, pytest
cv2 = pytest.importorskip("cv2")
sys.path.insert(0, str(Path(__file__).parent.parent / "diagnosis" / "video"))
import pitch, render

# A camera looking down the pitch from the stand: pitch metres -> image pixels, built from four known correspondences.
IMG = np.array([[200, 300], [1700, 300], [1900, 900], [0, 900]], np.float32)   # far-left, far-right, near-right, near-left

def test_homography_recovers_known_points():
    H = pitch.homography(IMG, pitch.CORNERS)
    assert np.allclose(pitch.to_pitch(H, IMG), pitch.CORNERS, atol=1e-2)
    mid = pitch.to_pitch(H, [[950, 600]])[0]            # a point inside the quad lands inside the pitch
    assert pitch.inside(mid)[0] and 0 < mid[0] < pitch.PITCH_L

def test_homography_needs_four_points():
    with pytest.raises(ValueError): pitch.homography(IMG[:3], pitch.CORNERS[:3])

def test_foot_point_is_box_bottom_centre_and_inside_filters_crowd():
    assert np.allclose(pitch.foot_points([[10, 20, 30, 60]]), [[20, 60]])
    assert list(pitch.inside([[50, 30], [50, 90], [-20, 10]])) == [True, False, False]

def test_render_writes_one_frame_per_frame_and_draws_team_colours(tmp_path):
    rows = [dict(frame=f, track_id=i, team=i % 2, x=10 + 3 * i + 0.2 * f, y=10 + 2 * i) for f in range(30) for i in range(22)]
    out = tmp_path / "t.mp4"
    assert render.render(pd.DataFrame(rows), out, fps=10) == 30
    cap = cv2.VideoCapture(str(out)); ok, img = cap.read(); cap.release()
    assert ok and img.shape[0] > 700 and (img.min(axis=2) < 200).any()      # not blank: dots and lines were drawn


def test_to_pitch_table_projects_foot_points_and_drops_off_pitch(tmp_path):
    import json
    f = tmp_path / "c.json"; f.write_text(json.dumps(dict(image=IMG.tolist(), pitch=pitch.CORNERS.tolist())))
    H = pitch.load_calibration(f)
    tr = pd.DataFrame(dict(frame=[0, 0], track_id=[1, 2], team=[0, 1], x1=[900, 900], y1=[400, 0], x2=[1000, 1000], y2=[600, 100]))   # 2nd box's feet are far above the pitch
    t = pitch.to_pitch_table(tr, H)
    assert list(t.track_id) == [1] and 0 < t.x[0] < pitch.PITCH_L and 0 < t.y[0] < pitch.PITCH_W

def _camera(c=(0.0, -60.0, 30.0), f=900.0, size=(1920, 1080)):
    """3x4 projection for a camera at c (pitch-centred metres) looking at the centre spot, like a broadcast gantry."""
    c = np.array(c); fwd = -c / np.linalg.norm(c); right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    R = np.stack([right, np.cross(fwd, right), fwd]); K = np.array([[f, 0, size[0] / 2], [0, f, size[1] / 2], [0, 0, 1.0]])
    return K @ np.hstack([R, (-R @ c)[:, None]])

def test_homography_from_projection_round_trips_pitch_points():
    P = _camera()
    pit = np.array([[10, 10], [52.5, 34], [95, 60], [30, 50]], float)       # points on the pitch, corner-origin metres
    centred = np.hstack([pit - [52.5, 34], np.zeros((4, 1)), np.ones((4, 1))])
    img = (P @ centred.T).T; img = img[:, :2] / img[:, 2:3]
    assert ((img > 0) & (img < [1920, 1080])).all()                         # the camera really sees them
    assert np.allclose(pitch.to_pitch(pitch.homography_from_projection(P), img), pit, atol=1e-3)

def test_homography_track_holds_last_good_until_stale():
    A, B = np.eye(3), 2 * np.eye(3)
    h = pitch.HomographyTrack({10: A, 40: B}, hold=15)
    assert h(5) is None and h(10) is A and h(24) is A and h(26) is None and h(40) is B and h(50) is B

def test_homography_track_blends_between_close_calibrations():
    A, B = np.eye(3), 3 * np.eye(3)
    h = pitch.HomographyTrack({10: A, 30: B}, hold=25)
    assert np.allclose(h(10), A) and np.allclose(h(20), 2 * np.eye(3)) and np.allclose(h(30), B) and np.allclose(h(40), B)

def test_plausible_rejects_nonsense():
    H = pitch.homography(IMG, pitch.CORNERS)
    assert pitch.plausible(H, (1920, 1080))
    assert not pitch.plausible(None, (1920, 1080)) and not pitch.plausible(np.full((3, 3), np.nan), (1920, 1080))
    assert not pitch.plausible(np.array([[1, 0, 500], [0, 1, 500], [0, 0, 1.0]]), (1920, 1080))   # image centre 500 m away

def test_to_pitch_table_accepts_per_frame_homographies():
    H = pitch.homography(IMG, pitch.CORNERS)
    tr = pd.DataFrame(dict(frame=[0, 1], track_id=[1, 1], team=[0, 0], x1=[900, 900], y1=[400, 400], x2=[1000, 1000], y2=[600, 600]))
    t = pitch.to_pitch_table(tr, lambda f: H if f == 0 else None)           # frame 1 has no calibration
    assert list(t.frame) == [0]

def test_smooth_reduces_jitter_but_keeps_the_path():
    f = np.arange(40); x = f * 0.2 + np.where(f % 2, 0.3, -0.3)               # steady run plus +-0.3 m detection noise
    t = pd.DataFrame(dict(frame=f, track_id=1, team=0, x=x, y=0.0))
    s = pitch.smooth(t, window=7)
    assert np.abs(np.diff(s.x)).max() < np.abs(np.diff(t.x)).max() and abs(s.x.iloc[20] - 4.0) < 0.2

def test_merge_tracks_joins_a_broken_identity_but_not_other_teams_or_far_jumps():
    def seg(tid, team, f0, f1, x0, y0=30.0): return pd.DataFrame(dict(frame=range(f0, f1), track_id=tid, team=team, x=x0 + 0.1 * np.arange(f1 - f0), y=y0))
    broken = pd.concat([seg(1, 0, 0, 20, 50), seg(2, 0, 25, 45, 52.5)])        # same player: 5-frame gap, 0.6 m apart
    assert pitch.merge_tracks(broken).track_id.nunique() == 1
    assert pitch.merge_tracks(pd.concat([seg(1, 0, 0, 20, 50), seg(2, 1, 25, 45, 52.5)])).track_id.nunique() == 2   # other team
    assert pitch.merge_tracks(pd.concat([seg(1, 0, 0, 20, 50), seg(2, 0, 25, 45, 80.0)])).track_id.nunique() == 2   # 28 m in 0.2 s
    two = pd.concat([seg(1, 0, 0, 20, 50), seg(2, 0, 0, 20, 50, y0=40.0), seg(3, 0, 25, 45, 52.5), seg(4, 0, 25, 45, 52.5, y0=40.0)])
    m = pitch.merge_tracks(two); assert m.track_id.nunique() == 2 and not m.duplicated(["frame", "track_id"]).any()   # two players, each joined to the nearer one
