"""Tracking plumbing on a synthetic video with a fake detector: stable ids and team split by kit colour. No real footage involved."""
import sys
from pathlib import Path
import numpy as np, pytest
cv2 = pytest.importorskip("cv2"); sv = pytest.importorskip("supervision"); pytest.importorskip("trackers")
sys.path.insert(0, str(Path(__file__).parent.parent / "diagnosis" / "video"))
import track

RED, BLUE = (40, 40, 220), (220, 60, 40)                                   # BGR
def truth(f):   # four 'players': two red, two blue, drifting right at different speeds
    return [(20 + 2 * f, 40, 60 + 2 * f, 140, RED), (30 + 3 * f, 200, 70 + 3 * f, 300, RED),
            (400 - 2 * f, 60, 440 - 2 * f, 160, BLUE), (380 - 3 * f, 220, 420 - 3 * f, 320, BLUE)]

@pytest.fixture
def clip(tmp_path):
    p = tmp_path / "c.mp4"; w = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"mp4v"), 25, (640, 360))
    for f in range(40):
        img = np.full((360, 640, 3), (60, 140, 60), np.uint8)               # grass
        for x1, y1, x2, y2, c in truth(f): cv2.rectangle(img, (x1, y1), (x2, y2), c, -1)
        w.write(img)
    w.release(); return p

def test_tracks_are_stable_and_teams_follow_kit_colour(clip):
    n = iter(range(10**6))
    def detect(frame):   # fake detector: knows the truth for the frame it is on
        b = truth(next(n)); return sv.Detections(xyxy=np.float32([x[:4] for x in b]), confidence=np.full(len(b), .9), class_id=np.zeros(len(b), int))
    df = track.track_video(clip, detect)
    assert df.track_id.nunique() == 4                                         # no id switches or fragments
    first = df.sort_values("frame").groupby("track_id").first()
    red, blue = first[first.x1 < 100].team, first[first.x1 > 300].team       # tracks start on the left (red) or right (blue)
    assert len(red) == len(blue) == 2 and red.nunique() == blue.nunique() == 1 and red.iloc[0] != blue.iloc[0]

def test_assign_teams_handles_tiny_inputs():
    assert track.assign_teams({}) == {} and track.assign_teams({7: [np.float32([1, 2, 3])]}) == {7: 0}

def test_missing_video_raises(tmp_path):
    with pytest.raises(FileNotFoundError): track.track_video(tmp_path / "nope.mp4", lambda f: None)
