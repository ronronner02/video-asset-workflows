"""Compositor for "The Use of Nothing" -> Tao_Te_Ching_Ch11_1080p.mp4 (1920x1080, 30 fps, H.264 + AAC).

Every shot is either a generated clip (work/clips/<id>.mp4, 2560x1440 at 24 fps) or drawn here (the title S04
and the silence S14). On top: a shared rice-paper grain and vignette per tone, ink-bleed or dissolve
transitions that finish exactly on the cut (cuts sit on beats), the station label (top left), the chapter text
as vertical columns in traditional characters revealed one character at a time, the 49-character reveal (S03),
small information overlays for the atom (S10) and the sugar cube (S11), bilingual subtitles with 空/无/無 in
vermilion, and the end card.

usage: render.py [--workers 3] [--still t ...] [--preview a b] [--only S10 S15 ...]
Overlays are small patches composited into their own box; only per-line and per-glyph patches are cached, and
the caches are cleared per shot (docs/solutions/performance-issues/per-frame-overlay-cache-memory-leak.md).
"""
import argparse, json, math, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
FONTS = os.path.join(ROOT, "..", "..", "shared", "fonts")
W, H, FPS = 1920, 1080, 30
OUT = os.path.join(ROOT, "Tao_Te_Ching_Ch11_1080p.mp4")

DATA = json.load(open(os.path.join(WORK, "shots.json"), encoding="utf-8"))
SHOTS = DATA["shots"]
SHOT = {s["id"]: s for s in SHOTS}
END = DATA["end"]
CLASSIC49 = DATA["classic"]
LINES = json.load(open(os.path.join(WORK, "lines.json"), encoding="utf-8"))
DURS = json.load(open(os.path.join(WORK, "tts", "durations.json"), encoding="utf-8"))

INK = (32, 28, 24)
CREAM = (242, 234, 216)
VERM = (190, 52, 36)
GOLD = (232, 196, 128)

# incoming transition per shot: (kind, seconds); the transition ends exactly on the shot's start
TRANS = {"S02": ("dissolve", 0.5), "S03": ("dissolve", 0.5), "S04": ("cut", 0), "S05": ("ink", 0.7),
         "S06": ("dissolve", 0.5), "S07": ("dissolve", 0.5), "S08": ("ink", 0.6), "S09": ("ink", 0.9),
         "S10": ("dissolve", 0.6), "S11": ("dissolve", 0.6), "S12": ("ink", 0.7), "S13": ("dissolve", 0.7),
         "S14": ("cut", 0), "S15": ("cut", 0), "S16": ("dissolve", 1.1)}


def font(name, size, var=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if var:
        f.set_variation_by_name(var)
    return f


F_ZH = lambda: font("NotoSerifSC-VF.ttf", 40, "Medium")
F_EN = lambda: font("CormorantGaramond-Italic.ttf", 31)
F_KAI = lambda size: font("LXGWWenKaiTC-Medium.ttf", size)
F_CIN = lambda size: font("Cinzel.ttf", size)

# ------------------------------------------------------------------------------------------------
# shared textures


def smooth_noise(seed, scale, shape=(H, W)):
    rng = np.random.default_rng(seed)
    small = rng.random((shape[0] // scale + 2, shape[1] // scale + 2)).astype(np.float32)
    big = cv2.resize(small, (shape[1] + 2 * scale, shape[0] + 2 * scale), interpolation=cv2.INTER_CUBIC)
    big = big[scale:scale + shape[0], scale:scale + shape[1]]
    return (big - big.min()) / (big.max() - big.min() + 1e-6)


def load_paper():
    im = cv2.imread(os.path.join(ROOT, "source-assets", "paper.png"))[:, :, ::-1].astype(np.float32) / 255
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    return im


_tex = {}


def tex():
    if not _tex:
        paper = load_paper()
        lum = paper.mean(2, keepdims=True)
        _tex["paper"] = paper
        _tex["grain_paper"] = (lum / lum.mean())  # multiplicative fiber texture, mean 1
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.68)) ** 2)
        _tex["vig"] = np.clip((r - 0.55) / 0.75, 0, 1)[..., None] ** 1.6
        n1 = smooth_noise(3, 90) * 0.75 + smooth_noise(5, 24) * 0.25
        _tex["inkmask"] = n1
        rng = np.random.default_rng(9)
        _tex["grain"] = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    return _tex


def grade(img, tone, fi):
    t = tex()
    if tone in ("paper", "warm"):
        k = 0.45 if tone == "paper" else 0.3
        img = img * (1 + k * (t["grain_paper"] - 1))
        vcol = np.array([0.42, 0.36, 0.28], np.float32)
        img = img * (1 - 0.30 * t["vig"]) + vcol * 0.30 * t["vig"] * img
    else:
        img = img * (1 + 0.18 * (t["grain_paper"] - 1))
        img = img * (1 - 0.45 * t["vig"])
    g = cv2.resize(t["grain"][fi % 6], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    img = img + g * (0.010 if tone != "dark" else 0.014)
    return img


# ------------------------------------------------------------------------------------------------
# picture sources


class Clip:
    def __init__(self, sid):
        path = os.path.join(WORK, "clips", f"{sid}.mp4")
        self.still = None
        if not os.path.exists(path):  # preview before the clip exists: the key frame with a slow push-in
            print(f"note: {sid} has no clip yet, using its key frame", file=sys.stderr)
            im = cv2.imread(os.path.join(WORK, "frames", f"{sid}.png"))
            self.still = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)[:, :, ::-1].astype(np.float32) / 255
            self.n, self.fps = 10 ** 6, 24
            return
        self.cap = cv2.VideoCapture(path)
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 24
        self.pos, self.last = -1, None

    def get(self, ct, speed=1.0):
        """Frame at clip time ct; with speed < 1 the clip is slowed and neighbouring frames are blended."""
        if self.still is not None:
            return zoom(self.still, 1 + 0.006 * ct)
        if speed < 0.999:
            x = ct * speed * self.fps
            k0 = int(np.clip(math.floor(x), 0, self.n - 1))
            f = x - math.floor(x)
            a = self.get(k0 / self.fps)
            if f < 0.02 or k0 >= self.n - 1:
                return a
            b = self.get((k0 + 1) / self.fps)
            return a * (1 - f) + b * f
        k = int(np.clip(round(ct * self.fps), 0, self.n - 1))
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


def ink_glyph_mask(ch, size, cx, cy):
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    d.text((cx, cy), ch, font=F_KAI(size), fill=255, anchor="mm")
    return np.asarray(im).astype(np.float32) / 255


def brush_mask(height, cx, cy):
    """The generated brush-calligraphy 無 (source-assets/wu_mask.png, ink density 0-1) placed on a full frame."""
    m = cv2.imread(os.path.join(ROOT, "source-assets", "wu_mask.png"), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    w = int(m.shape[1] * height / m.shape[0])
    m = cv2.resize(m, (w, height), interpolation=cv2.INTER_CUBIC)
    out = np.zeros((H, W), np.float32)
    x0, y0 = cx - w // 2, cy - height // 2
    out[y0:y0 + height, x0:x0 + w] = m
    return out


_proc = {}


def proc_title(u):
    """S04: the character 無 bleeds onto rice paper on the lift, then the title settles beneath it."""
    t = tex()
    if "title" not in _proc:
        g = brush_mask(620, W // 2, 440)
        grow = cv2.GaussianBlur(g, (0, 0), 16)
        grow /= grow.max()
        _proc["title"] = (grow, cv2.GaussianBlur(g, (0, 0), 20), g)
    grow, halo, g = _proc["title"]
    z = 1.0 + 0.025 * u / 5.3
    paper = zoom(t["paper"], z)
    p = 1 - math.exp(-u / 0.55)  # fast bloom, slow settle
    # the threshold falls from the stroke spines outward; never below ~0.05 so blank paper stays blank
    # the ink spreads from the heaviest strokes outward (a wide blur of the glyph swept by a falling threshold)
    thr = np.maximum(0.98 - 1.0 * p + (t["inkmask"] - 0.5) * 0.10, 0.0)
    core = np.clip((grow - thr) / 0.10, 0, 1) * g
    bleed = np.clip(halo * 1.5, 0, 1) * min(1, u / 0.9) * 0.16
    a = np.clip(core * 0.97 + bleed * (1 - core), 0, 1)
    a = zoom(a, z)[..., None]
    ink = np.array(INK, np.float32) / 255
    return paper * (1 - a) + ink * a


def proc_silence(u):
    """S14: blank paper in the score's silence; one ink drop lands and spreads."""
    t = tex()
    img = t["paper"].copy()
    land = 0.55
    if u > land:
        v = u - land
        r = 140 * (1 - math.exp(-v / 0.32)) + 6
        if "drop" not in _proc:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            ang = np.arctan2(yy - 470, xx - 960)
            ring = smooth_noise(17, 4, (1, 400))[0]  # irregular capillary edge as a function of angle
            idx = ((ang + np.pi) / (2 * np.pi) * 399).astype(int)
            wob = 1 + 0.16 * (ring[idx] - 0.5) + 0.04 * np.sin(ang * 13 + 0.4)
            _proc["drop"] = np.sqrt((xx - 960) ** 2 + (yy - 470) ** 2) / wob
        d = _proc["drop"]
        core = np.clip((r - d) / 2.5, 0, 1)
        dens = 0.55 + 0.45 * np.clip(1 - d / (r + 1e-3), 0, 1) ** 0.6
        rim = np.exp(-((d - r) / 5) ** 2) * 0.25
        a = np.clip(core * dens * 0.92 + rim * (d < r + 8), 0, 1) * (1 - 0.15 * (t["inkmask"] - 0.5))
        a = a[..., None]
        img = img * (1 - a) + np.array(INK, np.float32) / 255 * a
    return img


def zoom(img, z):
    if abs(z - 1) < 1e-4:
        return img
    M = np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H / 2]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


class Source:
    """One shot's picture as a function of global time (graded)."""

    def __init__(self, s):
        self.s = s
        self.x = TRANS.get(s["id"], ("cut", 0))[1]
        self.clip = Clip(s["id"]) if s["kind"] == "clip" else None
        self.speed = 1.0
        if self.clip:
            need = s["dur"] + self.x  # seconds of picture this shot shows, including its incoming transition
            self.speed = min(1.0, (self.clip.n - 1) / self.clip.fps / need)

    def frame(self, t, fi):
        u = t - self.s["t0"] + self.x  # local time from the moment the shot first appears
        if self.clip:
            img = self.clip.get(u, self.speed)
        elif self.s.get("title"):
            img = proc_title(t - self.s["t0"])
        else:
            img = proc_silence(t - self.s["t0"])
        return grade(img, self.s["tone"], fi)


def transition(a, b, kind, p):
    if kind == "dissolve":
        e = p * p * (3 - 2 * p)
        return a * (1 - e) + b * e
    m = tex()["inkmask"]
    al = np.clip((p * 1.35 - m) / 0.12, 0, 1)
    edge = al * (1 - al) * 4
    al = al[..., None]
    out = a * (1 - al) + b * al
    return out * (1 - 0.35 * edge[..., None])


# ------------------------------------------------------------------------------------------------
# overlays


def patch_from(im):
    a = np.asarray(im).astype(np.float32) / 255
    return a  # (h, w, 4) premultiplied later


def text_img(draw_fn, size, halo=None, halo_r=6, halo_a=0.55):
    """Render via draw_fn(ImageDraw) on a transparent canvas; optional soft halo of colour `halo`."""
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im))
    a = np.asarray(im).astype(np.float32) / 255
    if halo is not None:
        al = a[..., 3]
        hal = cv2.GaussianBlur(cv2.dilate(al, np.ones((3, 3))), (0, 0), halo_r) * halo_a
        hal = np.clip(hal * 1.6, 0, halo_a)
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
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    p = patch[y0 - y:y1 - y, x0 - x:x1 - x]
    a = p[..., 3:4] * alpha
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + p[..., :3] * a


_cache = {}


def cached(key, fn):
    if key not in _cache:
        _cache[key] = fn()
    return _cache[key]


def ink_weight(img, box, sid):
    """How much of the text to draw in ink (1) rather than cream (0), from the live picture under the text.

    Clips can change brightness mid-shot (S05 dives into the dark hub), so this is measured every frame on the
    picture before the text goes on, and the two versions are blended rather than switched.
    """
    if SHOT[sid]["tone"] == "dark":
        return 0.0
    x0, y0, x1, y1 = box
    lum = float(img[max(y0, 0):y1:4, max(x0, 0):x1:4].mean())
    return float(np.clip((lum - 0.44) / 0.08, 0, 1))


def scheme(dark):
    """(text colour, halo colour): ink with a paper halo, or cream with a dark halo."""
    return (INK, (246, 240, 226)) if dark else (CREAM, (10, 8, 6))


def over2(img, key, make, x, y, alpha, w):
    """Composite the ink and cream versions of a patch, weighted by w (see ink_weight)."""
    for dark, k in ((True, w), (False, 1 - w)):
        if alpha * k > 0.004:
            p = cached(key + (dark,), lambda: make(dark))
            pp = p[0] if isinstance(p, tuple) else p
            over(img, pp, x(pp) if callable(x) else x, y(pp) if callable(y) else y, alpha * k)


HL = set("空无無")


SUBBOX = (520, 935, 1400, 1035)


def subtitle_patch(ln, dark):
    zh, en = ln["zh"], ln["en"]
    fz, fe = F_ZH(), F_EN()
    col, halo = scheme(dark)
    wz = sum(fz.getlength(c) for c in zh) + 3 * (len(zh) - 1)
    we = fe.getlength(en)
    w = int(max(wz, we)) + 60
    hgt = 112

    def draw(d):
        x = (w - wz) / 2
        for c in zh:
            fill = VERM if c in HL else col
            d.text((x, 6), c, font=fz, fill=fill + (255,))
            x += fz.getlength(c) + 3
        d.text(((w - we) / 2, 62), en, font=fe, fill=col + (255,), stroke_width=1 if col == INK else 0,
               stroke_fill=col + (90,))

    return text_img(draw, (w, hgt), halo=halo, halo_r=9 if col == INK else 7,
                    halo_a=0.6 if col == CREAM else 0.88), w, hgt


def draw_subtitles(img, t):
    for i, ln in enumerate(LINES):
        a0 = ln["t"] - 0.12
        a1 = ln["t"] + DURS[ln["id"]] + 0.45
        if i + 1 < len(LINES):
            a1 = min(a1, LINES[i + 1]["t"] - 0.08)
        a1 = min(a1, SHOT[ln["shot"]]["t1"])  # never carry a line across a cut
        if not (a0 <= t <= a1):
            continue
        al = min(1, (t - a0) / 0.2, (a1 - t) / 0.2)
        wk = ink_weight(img, SUBBOX, ln["shot"])
        over2(img, ("sub", ln["id"]), lambda dark: subtitle_patch(ln, dark), lambda p: (W - p.shape[1]) // 2,
              928, al, wk)


def label_patch(sid, dark):
    zh, en = SHOT[sid]["label"]
    col, halo = scheme(dark)
    fe, fz = F_CIN(21), font("NotoSerifSC-VF.ttf", 17, "Regular")

    def draw(d):
        d.line([(0, 22), (38, 22)], fill=col + (200,), width=1)
        x = 52
        for c in en:
            d.text((x, 10), c, font=fe, fill=col + (235,))
            x += fe.getlength(c) + 2.5
        d.text((52, 44), zh, font=fz, fill=col + (205,))

    return text_img(draw, (620, 80), halo=halo, halo_r=5, halo_a=0.45)


def draw_label(img, t, s):
    if not s.get("label"):
        return
    x = TRANS.get(s["id"], ("cut", 0))[1]
    a0, a1 = s["t0"] + 0.3, s["t1"] - 0.35
    if not (a0 <= t <= a1):
        return
    al = min(1, (t - a0) / 0.5, (a1 - t) / 0.4)
    wk = ink_weight(img, (40, 30, 560, 140), s["id"])
    over2(img, ("label", s["id"]), lambda dark: label_patch(s["id"], dark), 58, 44, al, wk)


def glyph_patch(ch, size, col, halo):
    f = F_KAI(size)
    pad = 14
    return text_img(lambda d: d.text((pad + size / 2, pad + size / 2), ch, font=f, fill=col + (255,), anchor="mm"),
                    (size + 2 * pad, size + 2 * pad), halo=halo, halo_r=8, halo_a=0.55)


def seal_patch(text, size=54):
    """A small vermilion seal with paper-eaten edges; white characters stacked vertically."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=5, fill=VERM + (235,))
    n = len(text)
    f = F_KAI(int(size * (0.62 if n == 1 else 0.40)))
    for i, c in enumerate(text):
        cy = size / 2 if n == 1 else size * (0.29 + 0.42 * i)
        d.text((size / 2, cy), c, font=f, fill=(246, 236, 220, 255), anchor="mm")
    a = np.asarray(im).astype(np.float32) / 255
    rng = np.random.default_rng(len(text) * 7 + size)
    erode = cv2.GaussianBlur(rng.random((size, size)).astype(np.float32), (0, 0), 1.2)
    a[..., 3] *= np.clip((erode - 0.18) * 3, 0, 1)
    return a


def columns_for(text):
    parts = [p for p in text.replace("。", "，").split("，") if p]
    return parts


def draw_classic(img, t, s):
    if not s.get("classic"):
        return
    cols = columns_for(s["classic"])
    size, step_y, step_x = 58, 70, 86
    total = sum(len(c) for c in cols)
    x_right = 1792
    top = 176
    box = (x_right - step_x * len(cols), top - 20, x_right + 50, top + step_y * max(len(c) for c in cols))
    a1 = s["t1"] - 0.25
    start = s["t0"] + (0.6 if s["id"] != "S15" else 3.0)
    if t > a1 + 0.01 or t < start:
        return
    fade_out = min(1, (a1 - t) / 0.45)
    wk = ink_weight(img, box, s["id"])
    k = 0
    for ci, c in enumerate(cols):
        x = x_right - ci * step_x
        for ri, ch in enumerate(c):
            tc = start + k * 0.085
            al = np.clip((t - tc) / 0.35, 0, 1) * fade_out
            if al > 0:
                rise = int((1 - al) * 10)
                over2(img, ("g", ch, size), lambda dark: glyph_patch(ch, size, *scheme(dark)),
                      lambda p: x - p.shape[1] // 2, lambda p: top + ri * step_y - p.shape[0] // 2 + rise, al, wk)
            k += 1
    # seal under the last column once the text is complete
    ts = start + total * 0.085 + 0.2
    if t >= ts:
        last = len(cols) - 1
        sp = cached(("seal", "老子"), lambda: seal_patch("老子"))
        sa = min(1, (t - ts) / 0.15) * fade_out
        over(img, sp, x_right - last * step_x - 27, top + len(cols[last]) * step_y - 10, sa)


def draw_reveal49(img, t, s):
    """S03: the whole chapter, 7 columns of 7, appears; then everything except the four 無 sinks back."""
    if not s.get("reveal49"):
        return
    size, step_y, step_x = 50, 62, 74
    x_right, top = 1800, 150
    wk = ink_weight(img, (x_right - 7 * step_x, top - 30, x_right + 40, top + 7 * step_y), s["id"])
    start = s["t0"] + 0.35
    focus = s["t0"] + 3.4
    a_end = s["t1"]
    if t < start:
        return
    for i, ch in enumerate(CLASSIC49):
        ci, ri = divmod(i, 7)
        x, y = x_right - ci * step_x, top + ri * step_y
        al = float(np.clip((t - start - i * 0.055) / 0.3, 0, 1))
        f = float(np.clip((t - focus) / 0.6, 0, 1))
        cx_, cy_ = (lambda p: x - p.shape[1] // 2), (lambda p: y - p.shape[0] // 2)
        if ch == "無":
            over2(img, ("g", ch, size), lambda dark: glyph_patch(ch, size, *scheme(dark)), cx_, cy_, al * (1 - f), wk)
            p1 = cached(("g", ch, size, "verm"), lambda: glyph_patch(ch, size, VERM, (246, 240, 226)))
            over(img, p1, x - p1.shape[1] // 2, y - p1.shape[0] // 2, al * f)
        else:
            over2(img, ("g", ch, size), lambda dark: glyph_patch(ch, size, *scheme(dark)), cx_, cy_,
                  al * (1 - 0.78 * f), wk)


def tag_patch(zh, en, col, halo, zsize=30, esize=20, align="l"):
    fz, fe = font("NotoSerifSC-VF.ttf", zsize, "Medium"), F_CIN(esize)
    wz, we = fz.getlength(zh), sum(fe.getlength(c) + 2 for c in en)
    w = int(max(wz, we)) + 24
    hh = zsize + esize + 30

    def draw(d):
        xz = 12 if align == "l" else w - 12 - wz
        d.text((xz, 4), zh, font=fz, fill=col + (255,))
        x = 12 if align == "l" else w - 12 - we
        for c in en:
            d.text((x, zsize + 14), c, font=fe, fill=col + (220,))
            x += fe.getlength(c) + 2

    return text_img(draw, (w, hh), halo=halo, halo_r=6, halo_a=0.5)


def leader(img, p0, p1, al, col):
    """Thin leader line with a small dot at p0 (drawn fresh; it is cheap)."""
    if al <= 0:
        return
    x0, y0 = min(p0[0], p1[0]) - 8, min(p0[1], p1[1]) - 8
    x1, y1 = max(p0[0], p1[0]) + 8, max(p0[1], p1[1]) + 8
    im = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    a = (p0[0] - x0, p0[1] - y0)
    b = (p1[0] - x0, p1[1] - y0)
    m = (a[0] + (b[0] - a[0]) * min(1, al * 1.4), a[1] + (b[1] - a[1]) * min(1, al * 1.4))
    d.line([a, m], fill=col + (210,), width=2)
    d.ellipse([a[0] - 4, a[1] - 4, a[0] + 4, a[1] + 4], outline=col + (230,), width=2)
    over(img, np.asarray(im).astype(np.float32) / 255, x0, y0, min(1, al * 2))


def draw_hud(img, t, s):
    hud = s.get("hud")
    if not hud:
        return
    u = t - s["t0"]
    fade_out = min(1, (s["t1"] - 0.3 - t) / 0.4)
    if fade_out <= 0:
        return
    if hud == "atom":
        a1 = np.clip((u - 0.6) / 0.5, 0, 1) * fade_out
        p = cached(("tag", "atom"), lambda: tag_patch("原子 ≈ 一座体育场", "ATOM ≈ A STADIUM", GOLD, (8, 8, 20)))
        leader(img, (452, 350), (330, 236), a1, GOLD)
        over(img, p, 150, 160, a1)
        a2 = np.clip((u - 3.0) / 0.5, 0, 1) * fade_out
        p = cached(("tag", "nuc"), lambda: tag_patch("原子核 ≈ 一粒豌豆", "NUCLEUS ≈ A PEA", GOLD, (8, 8, 20)))
        leader(img, (972, 528), (1210, 380), a2, GOLD)
        over(img, p, 1200, 300, a2)
        a3 = np.clip((u - 6.3) / 0.4, 0, 1) * fade_out
        if a3 > 0:
            full = "99.9999999999996"
            n = int(np.clip((u - 6.3) / 1.1, 0, 1) * (len(full) - 4)) + 4
            txt = full[:n] + "%"
            f = F_CIN(64)
            pw = int(f.getlength(full + "%")) + 40
            pp = cached(("pct", txt), lambda: text_img(
                lambda d: d.text((pw / 2, 40), txt, font=f, fill=GOLD + (255,), anchor="mm"), (pw, 84),
                halo=(8, 8, 20), halo_r=8, halo_a=0.6))
            over(img, pp, (W - pw) // 2, 690, a3)
            pe = cached(("tag", "empty"), lambda: tag_patch("是空的", "EMPTY", GOLD, (8, 8, 20), 26, 18))
            over(img, pe, (W - pe.shape[1]) // 2, 776, a3)
    elif hud == "sugar":
        a1 = np.clip((u - 0.7) / 0.4, 0, 1) * fade_out
        if a1 > 0:
            v = 8_000_000_000 * (1 - math.exp(-max(0, u - 0.7) / 0.7))
            v = 8_000_000_000 if u > 3.6 else v
            txt = f"{int(v):,}"
            f = F_CIN(58)
            pw = int(f.getlength("8,000,000,000")) + 40
            # the count changes every frame: draw it fresh, never cache it
            pp = text_img(lambda d: d.text((pw - 20, 38), txt, font=f, fill=GOLD + (255,), anchor="rm"), (pw, 80),
                          halo=(8, 8, 20), halo_r=8, halo_a=0.6)
            over(img, pp, 1760 - pw, 200, a1)
            pt = cached(("tag", "people"), lambda: tag_patch("人", "PEOPLE", GOLD, (8, 8, 20), 28, 18, "r"))
            over(img, pt, 1760 - pt.shape[1], 282, a1)
        a2 = np.clip((u - 3.9) / 0.5, 0, 1) * fade_out
        p = cached(("tag", "cube"), lambda: tag_patch("≈ 一块方糖", "≈ ONE SUGAR CUBE", GOLD, (8, 8, 20), 30, 20, "r"))
        over(img, p, 1760 - p.shape[1], 370, a2)


def draw_title(img, t, s):
    if not s.get("title"):
        return
    u = t - s["t0"]
    a = np.clip((u - 1.3) / 0.8, 0, 1) * min(1, (s["t1"] - t) / 0.3)
    if a > 0:
        f = font("NotoSerifSC-VF.ttf", 62, "SemiBold")
        txt = "无之以为用"
        sp = 22
        w = int(sum(f.getlength(c) for c in txt) + sp * (len(txt) - 1)) + 40

        def d1(d):
            x = 20
            for c in txt:
                d.text((x, 6), c, font=f, fill=INK + (255,))
                x += f.getlength(c) + sp

        p = cached(("title1",), lambda: text_img(d1, (w, 90), halo=(246, 240, 226), halo_a=0.4))
        over(img, p, (W - w) // 2, 800 - int((1 - a) * 12), a)
        fe = F_CIN(24)
        en = "THE USE OF NOTHING"
        we = int(sum(fe.getlength(c) + 6 for c in en)) + 40

        def d2(d):
            x = 20
            for c in en:
                d.text((x, 4), c, font=fe, fill=INK + (230,))
                x += fe.getlength(c) + 6

        p2 = cached(("title2",), lambda: text_img(d2, (we, 40)))
        over(img, p2, (W - we) // 2, 900, np.clip((u - 1.8) / 0.7, 0, 1) * a)
    ts = 2.14  # seal lands four beats after the lift
    if u > ts:
        v = u - ts
        sc = 1 + 0.35 * math.exp(-v / 0.06)
        sp_ = cached(("seal", "道", 92), lambda: seal_patch("道", 92))
        size = int(92 * sc)
        p = cv2.resize(sp_, (size, size), interpolation=cv2.INTER_LINEAR)
        over(img, p, 1262 - size // 2, 640 - size // 2, min(1, v / 0.05) * min(1, (s["t1"] - t) / 0.3))


def draw_silence(img, t, s):
    if not s.get("silence"):
        return
    u = t - s["t0"]
    a = np.clip((u - 1.0) / 0.5, 0, 1)
    if a <= 0:
        return
    f = F_KAI(40)
    txt = "此时无声胜有声"
    w = int(sum(f.getlength(c) + 10 for c in txt)) + 40
    p = cached(("sil1",), lambda: text_img(lambda d: [d.text((20 + i * (f.getlength("此") + 10), 4), c, font=f,
                                                              fill=(VERM if c == "无" else INK) + (255,))
                                                       for i, c in enumerate(txt)], (w, 60)))
    over(img, p, (W - w) // 2, 690, a)
    fe = F_EN()
    en = "Here, silence says more than sound.  — Bai Juyi"
    we = int(fe.getlength(en)) + 40
    p2 = cached(("sil2",), lambda: text_img(lambda d: d.text((20, 2), en, font=fe, fill=INK + (220,)), (we, 44)))
    over(img, p2, (W - we) // 2, 758, np.clip((u - 1.3) / 0.5, 0, 1))


def draw_endcard(img, t, s):
    if not s.get("endcard"):
        return
    u = t - s["t0"]
    a = np.clip((u - 5.1) / 0.9, 0, 1)
    if a <= 0:
        return
    f = font("NotoSerifSC-VF.ttf", 58, "SemiBold")
    txt = "无之以为用"
    sp = 20
    w = int(sum(f.getlength(c) for c in txt) + sp * (len(txt) - 1)) + 40

    def d1(d):
        x = 20
        for c in txt:
            d.text((x, 6), c, font=f, fill=INK + (255,))
            x += f.getlength(c) + sp

    p = cached(("end1",), lambda: text_img(d1, (w, 86), halo=(246, 240, 226), halo_a=0.5))
    over(img, p, (W - w) // 2, 300, a)
    fz = font("NotoSerifSC-VF.ttf", 22, "Regular")
    fe = F_CIN(19)
    l2, l3 = "《道德经》 第十一章", "TAO TE CHING · CHAPTER XI"
    w2 = int(max(fz.getlength(l2), sum(fe.getlength(c) + 4 for c in l3))) + 40

    def d2(d):
        d.text((w2 / 2, 18), l2, font=fz, fill=INK + (230,), anchor="mm")
        x = (w2 - sum(fe.getlength(c) + 4 for c in l3)) / 2
        for c in l3:
            d.text((x, 44), c, font=fe, fill=INK + (210,))
            x += fe.getlength(c) + 4

    p2 = cached(("end2",), lambda: text_img(d2, (w2, 76), halo=(246, 240, 226), halo_a=0.4))
    over(img, p2, (W - w2) // 2, 398, np.clip((u - 5.5) / 0.8, 0, 1))
    sp_ = cached(("seal", "道", 70), lambda: seal_patch("道", 70))
    over(img, sp_, (W + w) // 2 + 6, 306, np.clip((u - 6.2) / 0.2, 0, 1))


def overlays(img, t):
    for s in SHOTS:
        if s["t0"] - 1.5 <= t <= s["t1"] + 0.1:
            draw_label(img, t, s)
            draw_classic(img, t, s)
            draw_reveal49(img, t, s)
            draw_hud(img, t, s)
            draw_title(img, t, s)
            draw_silence(img, t, s)
            draw_endcard(img, t, s)
    draw_subtitles(img, t)


# ------------------------------------------------------------------------------------------------


def shot_at(t):
    for i, s in enumerate(SHOTS):
        if s["t0"] <= t < s["t1"]:
            return i
    return len(SHOTS) - 1


def render_frame(fi, srcs):
    t = fi / FPS
    i = shot_at(t)
    s = SHOTS[i]
    img = srcs(i).frame(t, fi)
    if i + 1 < len(SHOTS):
        nxt = SHOTS[i + 1]
        kind, x = TRANS.get(nxt["id"], ("cut", 0))
        if x > 0 and t >= s["t1"] - x:
            img = transition(img, srcs(i + 1).frame(t, fi), kind, (t - (s["t1"] - x)) / x)
    overlays(img, t)
    fade_end = 1.4
    if t > END - fade_end:
        img = img * max(0, (END - t) / fade_end) ** 1.3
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
    # Encode to a side file and rename only after ffmpeg succeeds: if the frame loop dies, ffmpeg still
    # finalizes whatever frames it got, and at the real path that short file would pass for a finished segment.
    part = path[:-4] + ".part.mp4"
    _cache.clear()
    _proc.clear()
    s = SHOTS[i]
    f0 = int(math.ceil(s["t0"] * FPS - 1e-6))
    f1 = int(math.ceil(s["t1"] * FPS - 1e-6)) if i + 1 < len(SHOTS) else int(round(END * FPS))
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
    todo = [j for j in jobs if not a.only or SHOTS[j[0]]["id"] in a.only or not seg_done(j[1])]
    # longest shots first so the pool stays busy to the end
    todo.sort(key=lambda j: -SHOTS[j[0]]["dur"])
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
