"""Compositor for 《不爭》 -> Bu_Zheng_Yield_1080p.mp4 (1920x1080, 24 fps, H.264 + AAC).

Generated shots are work/clips/<id>.mp4 (2560x1440, 24 fps). Drawn shots (the debate slide, the boss's chat,
title, end card) sit on a blurred, darkened plate taken from another clip. On top: a per-scene grade with grain,
a 2.39:1 letterbox, station labels, chapter-22 lines as vertical calligraphy columns with a seal, the Carnegie
epigraph, flood-year labels on the carved notches, and bilingual subtitles in the lower bar. All readable text is
drawn here, because the video model cannot draw it.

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
BAR = 138                      # 2.39:1 picture is 804 px tall
PT, PB = BAR, H - BAR          # picture top / bottom
OUT = os.path.join(ROOT, "Bu_Zheng_Yield_1080p.mp4")

DATA = json.load(open(os.path.join(WORK, "shots.json"), encoding="utf-8"))
SHOTS = DATA["shots"]
SHOT = {s["id"]: s for s in SHOTS}
END = DATA["end"]
DURS = json.load(open(os.path.join(WORK, "tts", "durations.json"), encoding="utf-8"))
LINES = sorted([dict(sub, shot=s["id"]) for s in SHOTS for sub in s["subs"]], key=lambda x: x["t"])

CREAM = (242, 234, 216)
VERM = (196, 48, 36)
INKC = (28, 26, 24)
SPK_COL = dict(shen=(244, 240, 232), shen_in=(178, 200, 214), gu=(236, 210, 162), none=(220, 220, 220))

# per-shot vertical framing inside the letterbox: 0 = centre, -1 = keep the top, +1 = keep the bottom
FRAME_Y = {}
# incoming transition: (kind, seconds); dissolves borrow the next clip's earlier frames
TRANS = {"S07": ("black", 1.0), "S08": ("black", 1.0), "S14": ("dissolve", 1.0), "S15": ("black", 1.2),
         "S16": ("dissolve", 0.8), "S17": ("dissolve", 0.6), "S24": ("dissolve", 1.0), "S25": ("dissolve", 0.8),
         "S27": ("black", 0.8), "S30": ("black", 0.8), "S33": ("black", 1.2), "S34": ("dissolve", 1.0),
         "S35": ("dissolve", 1.5)}
# picture tone per shot (see grade())
TONE = {}
for sid in ("S01", "S02", "S04", "S05", "S06", "S30", "S31"):
    TONE[sid] = "hall"
for sid in ("S03", "S07", "S13", "S14"):
    TONE[sid] = "night"
for sid in ("S27", "S28"):
    TONE[sid] = "lamp"
TONE["S24"] = "memory"
for sid in ("S29", "S32", "S33", "S34", "S35"):
    TONE[sid] = "warm"
# flood-year labels in S23: (year, shown at s, notch x, notch y) in 1920x1080 picture coordinates of the key frame.
# The clip is anchored to the key frame and to the same frame 6% closer around MARKS_C, so the labels follow that zoom.
MARKS = [("1954", 0.4, 760, 483), ("1998", 1.3, 760, 628), ("2020", 2.2, 760, 778)]
MARKS_C, MARKS_Z = (960, 594), 1.06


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


def cinzel(size):
    return font("Cinzel.ttf", size)


_cache = {}


def cached(key, fn):
    if key not in _cache:
        _cache[key] = fn()
    return _cache[key]


def text_patch(draw_fn, size, halo=None, halo_r=6, halo_a=0.6):
    """Render draw_fn(ImageDraw) on a transparent canvas, with an optional soft halo for legibility."""
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im))
    a = np.asarray(im).astype(np.float32) / 255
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


def window(t, a, b, fi=0.4, fo=0.4):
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

    @property
    def length(self):
        return (self.n - 1) / self.fps

    def get(self, ct):
        if self.still is not None:
            return self.still.copy()
        k = int(np.clip(int(round(ct * self.fps)), 0, self.n - 1))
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
    """Shift the picture so the letterbox window sits where FRAME_Y asks."""
    k = FRAME_Y.get(sid, 0)
    if not k:
        return img
    M = np.float32([[1, 0, 0], [0, 1, -k * BAR]])
    return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)


def zoom(img, z, cx=W / 2, cy=H / 2):
    if abs(z - 1) < 1e-4:
        return img
    M = np.float32([[z, 0, (1 - z) * cx], [0, z, (1 - z) * cy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def tex():
    if "vig" not in _cache:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - H / 2) / (H * 0.5)) ** 2)
        _cache["vig"] = np.clip((r - 0.45) / 0.8, 0, 1)[..., None] ** 1.5
        rng = np.random.default_rng(22)
        _cache["grain"] = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(8)]
    return _cache


# tone: (lift rgb, gain rgb, saturation, vignette)
TONES = dict(
    mist=((0.012, 0.018, 0.020), (0.98, 1.0, 0.99), 0.86, 0.30),
    hall=((0.010, 0.020, 0.032), (0.94, 0.99, 1.04), 0.80, 0.36),
    night=((0.008, 0.016, 0.028), (0.92, 0.98, 1.04), 0.80, 0.40),
    lamp=((0.016, 0.012, 0.010), (1.04, 0.99, 0.92), 0.92, 0.38),
    warm=((0.020, 0.014, 0.008), (1.05, 1.0, 0.92), 0.98, 0.28),
    memory=((0.06, 0.045, 0.025), (0.98, 0.88, 0.70), 0.18, 0.55),
)


def grade(img, sid, fi):
    lift, gain, sat, vig = TONES[TONE.get(sid, "mist")]
    lum = img @ np.array([0.299, 0.587, 0.114], np.float32)
    img = lum[..., None] + (img - lum[..., None]) * sat
    img = img * np.array(gain, np.float32) + np.array(lift, np.float32) * (1 - img)
    img = np.where(img > 0.8, 0.8 + (img - 0.8) * 0.6, img)       # soft highlight roll-off
    t = tex()
    img = img * (1 - vig * t["vig"])
    if TONE.get(sid) == "memory":
        img = img * (0.94 + 0.06 * math.sin(fi * 1.7) * math.sin(fi * 0.53))   # old-film flicker
        img = cv2.GaussianBlur(img, (0, 0), 1.2)
    g = cv2.resize(t["grain"][fi % 8], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return img + g * (0.03 if TONE.get(sid) == "memory" else 0.016)


def plate(sid, at):
    """A blurred, darkened still from another clip, for drawn shots."""
    def make():
        c = Clip(sid)
        im = c.get(at)
        im = cv2.GaussianBlur(im, (0, 0), 9)
        return im * 0.42
    return cached(("plate", sid, at), make).copy()


class Source:
    """One shot's picture as a function of global time (graded, not letterboxed)."""

    def __init__(self, s):
        self.s = s
        self.x = TRANS.get(s["id"], ("cut", 0))[1]
        self.clip = Clip(s["id"]) if s["kind"] != "proc" else None
        self.speed = 1.0
        if self.clip and self.clip.still is None:
            need = s["dur"] + self.x   # seconds of picture this shot shows, including its incoming transition
            self.speed = min(1.0, self.clip.length / need)

    def frame(self, t, fi):
        u = t - self.s["t"] + self.x   # local time from the moment the shot first appears
        if self.clip:
            img = frame_y(self.clip.get(u * self.speed), self.s["id"])
        else:
            img = zoom(plate(*self.s["plate"]), 1.0 + 0.012 * u)
        return grade(img, self.s["id"], fi)


def transition(a, b, kind, p):
    if kind == "dissolve":
        e = ease(p)
        return a * (1 - e) + b * e
    if p < 0.5:
        return a * (1 - ease(p * 2))
    return b * ease(p * 2 - 1)


# ------------------------------------------------------------------------------------------------
# overlays


def draw_label(img, t, s):
    if not s.get("label"):
        return
    a = window(t, s["t"] + 0.5, s["end"] - 0.6, 0.6, 0.6)
    if a <= 0:
        return
    zh, en = s["label"]

    def make():
        fz, fe = serif(32, "SemiBold"), cinzel(20)
        w = int(max(fz.getlength(zh), fe.getlength(en) + 2 * len(en))) + 40

        def draw(d):
            d.line((0, 6, 0, 82), fill=CREAM + (200,), width=2)
            d.text((18, 0), zh, font=fz, fill=CREAM + (255,))
            x = 18
            for c in en:
                d.text((x, 52), c, font=fe, fill=CREAM + (210,))
                x += fe.getlength(c) + 2
        return text_patch(draw, (w, 90), halo=(0, 0, 0), halo_r=8, halo_a=0.45)
    over(img, cached(("label", s["id"]), make), 110, PT + 44, a)


def seal_patch(text, size):
    def draw(d):
        d.rounded_rectangle((2, 2, size - 2, size - 2), radius=6, fill=VERM + (235,))
        f = kai(int(size * 0.42))
        for k, c in enumerate(text):
            col, row = 1 - k // 2, k % 2
            d.text((size * 0.08 + col * size * 0.44, size * 0.06 + row * size * 0.44), c, font=f,
                   fill=(250, 236, 220, 255))
    return text_patch(draw, (size, size))


def draw_tao_card(img, t, s):
    card = s.get("card")
    if not card or card[0] != "tao":
        return
    _, zh, en = card
    t0, t1 = s["t"] + 0.5, s["end"] - 0.3
    if not (t0 - 0.1 <= t <= t1 + 0.4):
        return
    a_all = window(t, t0, t1, 0.3, 0.6)
    gs, step = 58, 70
    x, y = W - 210, PT + 70
    k = 0
    for c in zh:
        if c in "，。":
            y += 26
            continue
        g = cached(("glyph", c), lambda c=c: text_patch(lambda d: d.text((6, 0), c, font=kai(gs), fill=CREAM + (255,)),
                                                        (gs + 12, gs + 20), halo=(0, 0, 0), halo_r=10, halo_a=0.55))
        ga = ease((t - t0 - 0.16 * k) / 0.5) * a_all
        over(img, g, x, y + 8 * (1 - ease((t - t0 - 0.16 * k) / 0.5)), ga)
        y += step
        k += 1
    seal = cached(("seal",), lambda: seal_patch("廿二", 50))
    over(img, seal, x + 10, y + 12, ease((t - t0 - 0.16 * k - 0.2) / 0.3) * a_all)

    def make_en():
        f = ital(32)
        w = int(f.getlength(en)) + 30
        return text_patch(lambda d: d.text((10, 0), en, font=f, fill=CREAM + (235,)), (w, 46), halo=(0, 0, 0),
                          halo_r=8, halo_a=0.5)
    pe = cached(("tao_en", s["id"]), make_en)
    over(img, pe, W - 140 - pe.shape[1], PB - 70, ease((t - t0 - 0.9) / 0.6) * a_all)


def draw_dale_card(img, t, s):
    card = s.get("card")
    if not card or card[0] != "dale":
        return
    _, zh, en = card
    who_zh, who_en = DATA["dale"][2], DATA["dale"][3]
    t0, t1 = s["t"] + 0.6, s["end"] - 0.2
    a = window(t, t0, t1, 0.8, 0.7)
    if a <= 0:
        return

    def make():
        fz, fe, fw, fwe = serif(44, "Medium"), ital(36), serif(24, "Regular"), ital(24)
        parts = zh.split("；")
        rows = [parts[0] + "；", parts[1]] if len(parts) == 2 else [zh]
        w = 1400

        def draw(d):
            y = 0
            for r in rows:
                d.text(((w - fz.getlength(r)) / 2, y), r, font=fz, fill=CREAM + (255,))
                y += 66
            y += 14
            d.text(((w - fe.getlength(en)) / 2, y), en, font=fe, fill=CREAM + (225,))
            y += 66
            who = "—— " + who_zh
            d.text(((w - fw.getlength(who)) / 2, y), who, font=fw, fill=(200, 196, 186, 230))
            d.text(((w - fwe.getlength(who_en)) / 2, y + 36), who_en, font=fwe, fill=(200, 196, 186, 210))
        return text_patch(draw, (w, 330), halo=(0, 0, 0), halo_r=12, halo_a=0.6)
    p = cached(("dale", s["id"]), make)
    over(img, p, (W - p.shape[1]) // 2, PT + (PB - PT - p.shape[0]) // 2 + 8 * (1 - ease((t - t0) / 1.2)), a)


def draw_slide(img, t, s):
    sl = s.get("slide")
    if not sl:
        return
    u = t - s["t"]
    clicks = [o for o, c in s.get("sfx", []) if c == "click"]
    sw, sh = 1240, 660
    x0, y0 = (W - sw) // 2, PT + (PB - PT - sh) // 2
    a = window(t, s["t"] + 0.05, s["end"] - 0.15, 0.3, 0.4)

    def panel():
        def draw(d):
            d.rectangle((0, 0, sw, sh), fill=(236, 240, 244, 255))
            d.rectangle((0, 0, sw, 112), fill=(22, 44, 72, 255))
            d.text((54, 10), sl["title"][0], font=sans(44, "Bold"), fill=(255, 255, 255, 255))
            d.text((56, 80), sl["title"][1], font=cinzel(20), fill=(170, 196, 226, 255))
            d.rectangle((0, sh - 10, sw, sh), fill=(22, 44, 72, 255))
        return text_patch(draw, (sw, sh))
    over(img, cached(("slide", s["id"]), panel), x0, y0, a * 0.97)
    for k, (lab, val, en) in enumerate(sl["bullets"]):
        tk = clicks[k] if k < len(clicks) else 0
        ak = ease((u - tk) / 0.25) * a
        if ak <= 0:
            continue

        def row(lab=lab, val=val, en=en, k=k):
            col = (190, 40, 36) if k == 2 else (22, 44, 72)

            def draw(d):
                d.text((0, 10), lab, font=sans(36, "Medium"), fill=(40, 46, 56, 255))
                d.text((0, 62), en, font=ital(28), fill=(96, 104, 118, 255))
                fv = sans(76, "Bold")
                d.text((1100 - fv.getlength(val), 0), val, font=fv, fill=col + (255,))
                d.line((0, 140, 1100, 140), fill=(200, 206, 214, 255), width=2)
            return text_patch(draw, (1110, 146))
        over(img, cached(("row", s["id"], k), row), x0 + 70, y0 + 150 + k * 160 + 12 * (1 - ease((u - tk) / 0.3)), ak)
    # projector look: faint cool bloom and dust over the slide
    if a > 0:
        reg = img[y0:y0 + sh, x0:x0 + sw]
        reg += a * 0.05 * cv2.GaussianBlur(reg, (0, 0), 25)


def draw_chat(img, t, s):
    chat = s.get("chat")
    if not chat:
        return
    u = t - s["t"]
    a = window(t, s["t"] + 0.05, s["end"] - 0.1, 0.4, 0.5)
    pw, ph = 430, 760
    px, py = 1180, PT + (PB - PT - ph) // 2 + int(30 * (1 - ease(u / 0.6)))
    times = [o for o, c in s.get("sfx", []) if c in ("ping", "send")]

    def phone():
        def draw(d):
            d.rounded_rectangle((0, 0, pw, ph), radius=52, fill=(12, 12, 14, 255))
            d.rounded_rectangle((12, 12, pw - 12, ph - 12), radius=42, fill=(236, 236, 240, 255))
            d.rectangle((12, 60, pw - 12, 136), fill=(246, 246, 248, 255))
            d.text((40, 82), "‹", font=sans(36), fill=(60, 60, 66, 255))
            f = sans(30, "Medium")
            d.text(((pw - f.getlength(chat["contact"])) / 2, 80), chat["contact"], font=f, fill=(20, 20, 24, 255))
            d.line((12, 136, pw - 12, 136), fill=(210, 210, 216, 255), width=1)
            d.rounded_rectangle((pw / 2 - 60, 28, pw / 2 + 60, 50), radius=11, fill=(12, 12, 14, 255))
        return text_patch(draw, (pw, ph))
    over(img, cached(("phone",), phone), px, py, a)
    y = py + 160
    for k, (side, zh, en) in enumerate(chat["msgs"]):
        tk = times[k] if k < len(times) else 0
        ak = ease((u - tk) / 0.2) * a

        def bubble(side=side, zh=zh, en=en):
            fz, fe = sans(27), ital(24)
            bw = int(min(fz.getlength(zh), 300)) + 40
            ew = int(fe.getlength(en))
            w = max(bw, ew) + 10

            def draw(d):
                x = 0 if side == "in" else w - bw
                fill = (255, 255, 255, 255) if side == "in" else (149, 236, 105, 255)
                d.rounded_rectangle((x, 0, x + bw, 56), radius=12, fill=fill)
                d.text((x + 20, 10), zh, font=fz, fill=(20, 20, 24, 255))
                ex = 4 if side == "in" else w - ew - 4
                d.text((ex, 62), en, font=fe, fill=(72, 72, 80, 255))
            return text_patch(draw, (w, 94))
        b = cached(("bubble", k), lambda: bubble())
        bx = px + 34 if side == "in" else px + pw - 34 - b.shape[1]
        if ak > 0:
            over(img, b, bx, y + 10 * (1 - ak), ak)
        y += 112


def draw_marks(img, t, s):
    if not s.get("marks"):
        return
    u = t - s["t"]
    a_all = window(t, s["t"], s["end"] - 0.2, 0.2, 0.5)
    def clip_len():
        c = Clip(s["id"])
        return None if c.still is not None else c.length
    ln = cached(("cliplen", s["id"]), clip_len)
    z = 1 + (MARKS_Z - 1) * min(max(u * min(1.0, ln / s["dur"]) / ln, 0), 1) if ln else 1.0
    for yr, tk, nx, ny in MARKS:
        nx, ny = MARKS_C[0] + (nx - MARKS_C[0]) * z, MARKS_C[1] + (ny - MARKS_C[1]) * z
        ak = ease((u - tk) / 0.35) * a_all
        if ak <= 0:
            continue

        def make(yr=yr):
            f = cinzel(40)

            def draw(d):
                d.text((0, 0), yr, font=f, fill=CREAM + (255,))
                d.line((int(f.getlength(yr)) + 14, 26, int(f.getlength(yr)) + 96, 26), fill=CREAM + (220,), width=2)
            return text_patch(draw, (int(f.getlength(yr)) + 100, 56), halo=(0, 0, 0), halo_r=8, halo_a=0.55)
        p = cached(("mark", yr), make)
        over(img, p, nx - p.shape[1] - 6, ny - 26, ak)


def ink_reveal(p, prog):
    """Reveal a glyph patch like ink soaking in: alpha grows through a blurred noise threshold."""
    m = cached(("inknoise", p.shape[:2]), lambda: cv2.GaussianBlur(
        np.random.default_rng(3).random(p.shape[:2]).astype(np.float32), (0, 0), 6))
    m = (m - m.min()) / (m.max() - m.min() + 1e-6)
    al = np.clip((prog * 1.3 - m) / 0.25, 0, 1)
    q = p.copy()
    q[..., 3] *= al
    return q


def draw_title(img, t, s):
    if not s.get("title"):
        return
    u = t - s["t"]
    fade = window(t, s["t"], s["end"] - 0.15, 0.01, 0.9)
    gs = 180
    xs = [W / 2 - gs - 20, W / 2 + 20]
    for k, c in enumerate("不爭"):
        g = cached(("tglyph", c), lambda c=c: text_patch(lambda d: d.text((10, 0), c, font=kai(gs), fill=CREAM + (255,)),
                                                         (gs + 20, gs + 50), halo=(0, 0, 0), halo_r=14, halo_a=0.5))
        prog = (u - 0.5 - 0.5 * k) / 1.2
        if prog > 0:
            over(img, ink_reveal(g, min(prog, 1.0)), xs[k], PT + 170, fade)
    seal = cached(("tseal",), lambda: seal_patch("廿二", 60))
    over(img, seal, xs[1] + gs + 30, PT + 330, ease((u - 2.0) / 0.25) * fade)

    def sub():
        f1, f2, f3 = cinzel(44), serif(26, "Regular"), ital(26)
        l2 = "取意《道德經》第二十二章 · 卡耐基《人性的弱点》"
        l3 = "After the Tao Te Ching, chapter 22, and Dale Carnegie's How to Win Friends and Influence People"
        w = 1500

        def draw(d):
            x = (w - (f1.getlength("YIELD") + 16 * 4)) / 2
            for c in "YIELD":
                d.text((x, 0), c, font=f1, fill=CREAM + (240,))
                x += f1.getlength(c) + 16
            d.text(((w - f2.getlength(l2)) / 2, 84), l2, font=f2, fill=(214, 208, 196, 235))
            d.text(((w - f3.getlength(l3)) / 2, 128), l3, font=f3, fill=(196, 190, 180, 220))
        return text_patch(draw, (w, 170), halo=(0, 0, 0), halo_r=10, halo_a=0.5)
    p = cached(("tsub",), sub)
    over(img, p, (W - p.shape[1]) // 2, PT + 430, ease((u - 2.4) / 0.8) * fade)


def draw_endcard(img, t, s):
    if not s.get("endcard"):
        return
    u = t - s["t"]
    zh, en = DATA["chapter"]["end"]
    dz, de = DATA["dale_end"]
    who_dale = "—— 戴尔·卡耐基  Dale Carnegie"
    who_tao = "——《道德經》第二十二章  Tao Te Ching, 22"

    def card(rows):
        def make():
            w = 1600
            hgt = sum(r[2] for r in rows)

            def draw(d):
                y = 0
                for text, f, hh, col in rows:
                    d.text(((w - f.getlength(text)) / 2, y), text, font=f, fill=col + (255,))
                    y += hh
            return text_patch(draw, (w, hgt + 20), halo=(0, 0, 0), halo_r=12, halo_a=0.55)
        return make
    soft = (206, 200, 188)
    p1 = cached(("end1",), card([(zh, kai(72), 116, CREAM), (en, ital(36), 64, CREAM), (who_tao, serif(24), 40, soft)]))
    p2 = cached(("end2",), card([(dz, serif(46, "Medium"), 84, CREAM), (de, ital(36), 64, CREAM),
                                 (who_dale, serif(24), 40, soft)]))
    cy = PT + (PB - PT) // 2
    over(img, p1, (W - p1.shape[1]) // 2, cy - p1.shape[0] // 2, window(u, 0.6, 4.6, 0.9, 0.6))
    over(img, p2, (W - p2.shape[1]) // 2, cy - p2.shape[0] // 2, window(u, 5.0, 8.4, 0.8, 0.6))
    gs = 150
    for k, c in enumerate("不爭"):
        g = cached(("tglyph2", c), lambda c=c: text_patch(lambda d: d.text((10, 0), c, font=kai(gs), fill=CREAM + (255,)),
                                                          (gs + 20, gs + 40), halo=(0, 0, 0), halo_r=12, halo_a=0.5))
        over(img, g, W / 2 - gs - 20 + k * (gs + 40), cy - 130, ease((u - 8.8 - 0.25 * k) / 0.7))
    pt = cached(("endyield",), lambda: text_patch(
        lambda d: d.text((0, 0), "Y I E L D", font=cinzel(36), fill=CREAM + (230,)), (300, 56)))
    over(img, pt, (W - cinzel(36).getlength("Y I E L D")) / 2, cy + 70, ease((u - 9.4) / 0.6))


def subtitle_patch(ln):
    zh, en, col = ln["zh"], ln["en"], SPK_COL[ln["speaker"]]
    fz, fe = sans(38, "Medium"), ital(31)
    wz, we = fz.getlength(zh), fe.getlength(en)
    w = int(max(wz, we)) + 40

    def draw(d):
        d.text(((w - wz) / 2, 0), zh, font=fz, fill=col + (255,))
        d.text(((w - we) / 2, 54), en, font=fe, fill=col[:3] + (225,))
    return text_patch(draw, (w, 100))


def draw_subtitles(img, t):
    for i, ln in enumerate(LINES):
        a0 = ln["t"] - 0.1
        a1 = ln["t"] + DURS[ln["id"]] + 0.4
        if i + 1 < len(LINES):
            a1 = min(a1, LINES[i + 1]["t"] - 0.1)
        if not (a0 <= t <= a1):
            continue
        al = min(1, (t - a0) / 0.15, (a1 - t) / 0.2)
        p = cached(("sub", ln["id"]), lambda: subtitle_patch(ln))
        over(img, p, (W - p.shape[1]) // 2, PB + 16, al)


def overlays(img, t):
    for s in SHOTS:
        if s["t"] - 1.5 <= t <= s["end"] + 0.5:
            draw_label(img, t, s)
            draw_tao_card(img, t, s)
            draw_dale_card(img, t, s)
            draw_slide(img, t, s)
            draw_chat(img, t, s)
            draw_marks(img, t, s)
            draw_title(img, t, s)
            draw_endcard(img, t, s)


# ------------------------------------------------------------------------------------------------


def shot_at(t):
    for i, s in enumerate(SHOTS):
        if s["t"] <= t < s["end"]:
            return i
    return len(SHOTS) - 1


def render_frame(fi, srcs):
    t = fi / FPS
    i = shot_at(t)
    s = SHOTS[i]
    img = srcs(i).frame(t, fi)
    if i + 1 < len(SHOTS):
        kind, x = TRANS.get(SHOTS[i + 1]["id"], ("cut", 0))
        if x > 0 and t >= s["end"] - x:
            img = transition(img, srcs(i + 1).frame(t, fi), kind, (t - (s["end"] - x)) / x)
    overlays(img, t)
    img[:PT] = 0
    img[PB:] = 0
    draw_subtitles(img, t)
    if t > END - 1.6:
        img = img * max(0, (END - t) / 1.6) ** 1.3
    if t < 0.6:
        img = img * (t / 0.6)
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def make_srcs():
    pool = {}

    def get(i):
        if i not in pool:
            pool[i] = Source(SHOTS[i])
        return pool[i]

    return get, pool


def seg_done(path):
    """True once render_segment has moved a finished segment into place; a 0-byte leftover does not count."""
    return os.path.exists(path) and os.path.getsize(path) > 0


def render_segment(args):
    i, path = args
    # Encode to a side file and rename only after ffmpeg succeeds, so a crashed segment never passes for done.
    part = path[:-4] + ".part.mp4"
    _cache.clear()
    s = SHOTS[i]
    f0 = int(math.ceil(s["t"] * FPS - 1e-6))
    f1 = int(math.ceil(s["end"] * FPS - 1e-6)) if i + 1 < len(SHOTS) else int(round(END * FPS))
    get, _ = make_srcs()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", part]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fi in range(f0, f1):
            pr.stdin.write(render_frame(fi, get).tobytes())
    except BaseException:
        pr.kill()
        pr.wait()
        if os.path.exists(part):
            os.remove(part)
        raise
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError(f"ffmpeg failed on segment {s['id']}")
    os.replace(part, path)
    return s["id"], f1 - f0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--still", type=float, nargs="*")
    ap.add_argument("--preview", type=float, nargs=2)
    ap.add_argument("--only", nargs="*", help="re-render only these shots' segments, reuse the rest")
    a = ap.parse_args()
    if a.still:
        os.makedirs(os.path.join(WORK, "stills"), exist_ok=True)
        get, _ = make_srcs()
        for t in a.still:
            im = render_frame(int(round(t * FPS)), get)
            p = os.path.join(WORK, "stills", f"t{t:06.2f}.jpg")
            cv2.imwrite(p, im[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
            print(p)
        return
    seg_dir = os.path.join(WORK, "seg")
    os.makedirs(seg_dir, exist_ok=True)
    if a.preview:
        get, _ = make_srcs()
        f0, f1 = int(a.preview[0] * FPS), int(a.preview[1] * FPS)
        p = os.path.join(WORK, "preview.mp4")
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
               str(FPS), "-i", "-", "-ss", str(a.preview[0]), "-i", os.path.join(WORK, "mix.wav"), "-shortest",
               "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", p]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for fi in range(f0, f1):
            pr.stdin.write(render_frame(fi, get).tobytes())
        pr.stdin.close()
        pr.wait()
        print(p)
        return
    jobs = [(i, os.path.join(seg_dir, f"{s['id']}.mp4")) for i, s in enumerate(SHOTS)]
    todo = [j for j in jobs if (a.only and SHOTS[j[0]]["id"] in a.only) or not seg_done(j[1])]
    todo.sort(key=lambda j: -SHOTS[j[0]]["dur"])   # longest first so the pool stays busy to the end
    with ProcessPoolExecutor(a.workers) as ex:
        for sid, n in ex.map(render_segment, todo):
            print("seg", sid, n, flush=True)
    lst = os.path.join(seg_dir, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n".replace("\\", "/") for _, p in jobs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i",
                    os.path.join(WORK, "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "320k", "-movflags", "+faststart", "-shortest", OUT], check=True)
    print(OUT)


if __name__ == "__main__":
    main()
