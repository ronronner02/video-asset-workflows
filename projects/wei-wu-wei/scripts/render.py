"""Compositor for 《味無味》 -> Wei_Wu_Wei_1080p.mp4 (1920x1080, 24 fps, H.264 + AAC).

Generated shots are work/clips/<id>.mp4 (2560x1440, 24 fps). Drawn shots (phone screens, title, end card) sit on a
blurred, darkened plate taken from another clip. On top: a light film grade with grain, a 2.39:1 letterbox,
station labels (top left), chapter-63 lines as vertical calligraphy columns, bilingual subtitles in the lower bar,
and the end card. Phone UI and all Chinese text are drawn here, because the video model cannot draw readable text.

usage: render.py [--workers 3] [--still t ...] [--preview a b] [--only S10 S15 ...]
Each shot renders as its own segment in a worker process; caches are cleared per segment
(docs/solutions/performance-issues/per-frame-overlay-cache-memory-leak.md).
"""
import argparse, json, math, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
FONTS = os.path.join(ROOT, "..", "..", "shared", "fonts")
W, H, FPS = 1920, 1080, 24
BAR = 138                      # 2.39:1 picture is 803 px tall
OUT = os.path.join(ROOT, "Wei_Wu_Wei_1080p.mp4")

DATA = json.load(open(os.path.join(WORK, "shots.json"), encoding="utf-8"))
SHOTS = DATA["shots"]
SHOT = {s["id"]: s for s in SHOTS}
END = DATA["end"]
DURS = json.load(open(os.path.join(WORK, "tts", "durations.json"), encoding="utf-8"))

CREAM = (240, 230, 210)
RED = (232, 64, 52)
GREY = (150, 150, 156)
# per-shot vertical framing inside the letterbox: 0 = centre, -1 = keep the top, +1 = keep the bottom
FRAME_Y = {}
# incoming transition: (kind, seconds); dissolves borrow the previous clip's frames
TRANS = {"S04": ("white", 0.25), "S05": ("black", 0.6), "S15": ("cut", 0), "S18": ("black", 0.8),
         "S23": ("black", 0.8), "S28": ("dissolve", 1.0), "S30": ("black", 1.0), "S31": ("dissolve", 1.2),
         "S32": ("dissolve", 1.5)}


def font(name, size, var=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if var:
        f.set_variation_by_name(var)
    return f


def sans(size, var="Regular"):
    return font("NotoSansSC-VF.ttf", size, var)


def serif(size, var="Medium"):
    return font("NotoSerifSC-VF.ttf", size, var)


def kai(size):
    return font("LXGWWenKaiTC-Medium.ttf", size)


def ital(size):
    return font("CormorantGaramond-Italic.ttf", size)


_cache = {}


def cached(key, fn):
    if key not in _cache:
        _cache[key] = fn()
    return _cache[key]


def rgba(im):
    return np.asarray(im).astype(np.float32) / 255


def text_patch(draw_fn, size, halo=None, halo_r=6, halo_a=0.6):
    """Render draw_fn(ImageDraw) on a transparent canvas, with an optional soft dark halo for legibility."""
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im))
    a = rgba(im)
    if halo is not None:
        al = a[..., 3]
        hal = np.clip(cv2.GaussianBlur(cv2.dilate(al, np.ones((3, 3))), (0, 0), halo_r) * 1.6, 0, 1) * halo_a
        hc = np.array(halo, np.float32) / 255
        out_a = al + hal * (1 - al)
        rgb = (a[..., :3] * al[..., None] + hc * (hal * (1 - al))[..., None]) / np.maximum(out_a, 1e-6)[..., None]
        a = np.concatenate([rgb, out_a[..., None]], 2)
    return a


def over(img, patch, x, y, alpha=1.0):
    """Alpha-composite patch (h, w, 4, straight alpha) with its top-left at (x, y)."""
    if alpha <= 0.002:
        return
    h, w = patch.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    p = patch[y0 - y:y1 - y, x0 - x:x1 - x]
    a = p[..., 3:4] * alpha
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + p[..., :3] * a


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def window(t, a, b, fi=0.35, fo=0.35):
    """1 inside [a, b] with fades at both ends."""
    if t < a or t > b:
        return 0.0
    return min(1.0, (t - a) / fi if fi else 1, (b - t) / fo if fo else 1)


# ------------------------------------------------------------------------------------------------
# picture sources


class Clip:
    def __init__(self, sid):
        path = os.path.join(WORK, "clips", f"{sid}.mp4")
        self.still = None
        if not os.path.exists(path):  # preview before the clip exists: its key frame, or grey
            print(f"note: {sid} has no clip yet", file=sys.stderr)
            kf = os.path.join(WORK, "frames", f"{sid}.png")
            im = cv2.imread(kf) if os.path.exists(kf) else np.full((H, W, 3), 40, np.uint8)
            self.still = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)[:, :, ::-1].astype(np.float32) / 255
            self.n, self.fps = 10 ** 6, 24
            return
        self.cap = cv2.VideoCapture(path)
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 24
        self.pos, self.last = -1, None

    def get(self, ct, pingpong=False):
        if self.still is not None:
            return self.still.copy()
        k = int(round(ct * self.fps))
        if pingpong:
            m = 2 * (self.n - 1)
            k = k % m
            k = k if k < self.n else m - k
        k = int(np.clip(k, 0, self.n - 1))
        if k < self.pos or k > self.pos + 48:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, k)
            self.pos = k - 1
        while self.pos < k:
            ok, f = self.cap.read()
            if not ok:
                break
            self.pos += 1
            self.last = f
        f = cv2.resize(self.last, (W, H), interpolation=cv2.INTER_AREA)
        return f[:, :, ::-1].astype(np.float32) / 255


def frame_y(img, sid):
    """Shift the picture so the 803 px letterbox window sits where FRAME_Y asks."""
    k = FRAME_Y.get(sid, 0)
    if not k:
        return img
    dy = int(-k * BAR)
    return np.roll(img, dy, axis=0) if dy else img


def tex():
    if "vig" not in _cache:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        _cache["vig"] = np.clip((r - 0.5) / 0.8, 0, 1)[..., None] ** 1.5
        rng = np.random.default_rng(9)
        _cache["grain"] = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(8)]
    return _cache


def grade(img, fi):
    t = tex()
    img = img * (1 - 0.32 * t["vig"])
    # soft highlight roll-off
    img = np.where(img > 0.8, 0.8 + (img - 0.8) * 0.65, img)
    g = cv2.resize(t["grain"][fi % 8], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return img + g * 0.016


def letterbox(img):
    img[:BAR] = 0
    img[H - BAR:] = 0
    return img
