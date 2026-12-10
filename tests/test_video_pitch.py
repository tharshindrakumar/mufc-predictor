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
