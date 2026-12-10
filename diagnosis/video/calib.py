"""Per-frame pitch calibration for panning broadcast cameras, using PnLCalib (GPL-2.0+, https://github.com/mguti97/PnLCalib).
PnLCalib is not part of this repo: clone it to external/PnLCalib and put its SV_kp and SV_lines weights (CC BY 4.0) in weights/.
Cite: Gutiérrez-Pérez and Agudo, PnLCalib (CVIU 2026) and the 'No Bells, Just Whistles' paper it extends."""
import importlib.util
import sys
from pathlib import Path
import cv2
import matplotlib
matplotlib.use("Agg")
import torch
import torchvision.transforms as T
import yaml
import pitch

HERE = Path(__file__).parent
PNL = HERE / "external" / "PnLCalib"

def _load_pnl(device):
    sys.path.insert(0, str(PNL))   # its modules import `model` and `utils` by bare name
    spec = importlib.util.spec_from_file_location("pnl_inference", PNL / "inference.py")
    pnl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pnl)
    pnl.device, pnl.transform2 = device, T.Resize((540, 960))   # globals its inference() expects its __main__ to define
    return pnl

class Calibrator:
    """frame (BGR array) -> 3x3 image-to-pitch homography, or None when too little of the pitch is visible.
    About 2.5 s per frame on Apple 'mps' (both models), so call it on every Nth frame and hold the result (see calibrate_video)."""
    def __init__(self, size, weights=HERE / "weights", device="mps", pnl_refine=True, kp_threshold=0.3434, line_threshold=0.7867):
        weights = Path(weights); self.pnl, self.size, self.opts = _load_pnl(device), size, (kp_threshold, line_threshold, pnl_refine)
        cfg, cfg_l = (yaml.safe_load(open(PNL / "config" / n)) for n in ("hrnetv2_w48.yaml", "hrnetv2_w48_l.yaml"))
        self.model = self._build(self.pnl.get_cls_net, cfg, weights / "SV_kp", device)
        self.model_l = self._build(self.pnl.get_cls_net_l, cfg_l, weights / "SV_lines", device)
        self.cam = self.pnl.FramebyFrameCalib(iwidth=size[0], iheight=size[1], denormalize=True)

    @staticmethod
    def _build(net, cfg, path, device):
        m = net(cfg); m.load_state_dict(torch.load(path, map_location=device)); return m.to(device).eval()

    def __call__(self, frame):
        d = self.pnl.inference(self.cam, frame, self.model, self.model_l, *self.opts)
        if d is None: return None
        H = pitch.homography_from_projection(self.pnl.projection_from_cam_params(d))
        return H if pitch.plausible(H, self.size) else None

def calibrate_video(video, calibrator, every=5, max_frames=None):
    """Calibrate every `every`-th frame; returns {frame_index: H} for the frames that worked (feed to pitch.HomographyTrack)."""
    cap = cv2.VideoCapture(str(video)); hs, i = {}, -1
    while max_frames is None or i < max_frames - 1:
        ok, frame = cap.read()
        if not ok: break
        i += 1
        if i % every == 0 and (H := calibrator(frame)) is not None: hs[i] = H
    cap.release(); return hs
