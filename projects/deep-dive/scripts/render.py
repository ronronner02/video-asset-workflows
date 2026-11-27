"""Render the dive: 2.5D parallax stills, depth-based water grade, particles, reference-style typography.

usage: render.py [--preview T0 T1] [--still T ...] [--workers N]
Segments are rendered per shot in parallel, concatenated, then muxed with work/mix.wav.
"""
import argparse, json, math, os, subprocess
from concurrent.futures import ProcessPoolExecutor

import cv2
cv2.setNumThreads(1)  # parallelism comes from worker processes
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "..", "..", "shared", "fonts")
W, H, FPS = 1920, 1080, 30
MARGIN = 1.2
SW, SH = int(W * MARGIN), int(H * MARGIN)
AUDIO = os.path.join(ROOT, "work", "mix.wav")
DATA = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
SHOTS = DATA["shots"]
XF = 0.9                        # cross-dissolve length between shots

CREAM = (247, 240, 224)
GOLD = (201, 164, 98)
CORAL = (236, 150, 120)         # highlight colour for the key word, as in the reference
INK = (40, 34, 28)
VERMILION = (196, 72, 52)


def font(name, size, var=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if var:
        f.set_variation_by_name(var)
    return f


ZH = lambda size, w="Regular": font("NotoSerifSC-VF.ttf", size, w)
EN_IT = lambda size: font("PlayfairDisplay-Italic.ttf", size, "Italic")
CAPS = lambda size, w="Bold": font("Cinzel.ttf", size, w)

# ------------------------------------------------------------------------------------------------
# Assets


def image_path(name):
    return os.path.join(ROOT, "work", "frames", name + ".png")


_cache = {}


def fit_canvas(img):
    h, w = img.shape[:2]
    if w / h > W / H:
        nw = int(h * W / H); x0 = (w - nw) // 2; img = img[:, x0:x0 + nw]
    else:
        nh = int(w * H / W); y0 = (h - nh) // 2; img = img[y0:y0 + nh]
    return img


def load_assets(name):
    if name in _cache:
        return _cache[name]
    img = cv2.cvtColor(cv2.imread(image_path(name), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    img = fit_canvas(img)
    img = cv2.resize(img, (SW, SH), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(img, (0, 0), 1.2)
    img = cv2.addWeighted(img, 1.3, blur, -0.3, 0).astype(np.float32) / 255.0
    dp = os.path.join(ROOT, "work", "depth", name + ".npy")
    if os.path.exists(dp):
        d = np.load(dp).astype(np.float32)
        d = fit_canvas(cv2.resize(d, (cv2.imread(image_path(name)).shape[1], cv2.imread(image_path(name)).shape[0])))
        d = cv2.GaussianBlur(cv2.resize(d, (SW, SH)), (0, 0), 16)
    else:
        d = np.full((SH, SW), 0.5, np.float32)
    _cache[name] = (np.clip(img, 0, 1), d)
    return _cache[name]


# ------------------------------------------------------------------------------------------------
# Camera

GX, GY = np.meshgrid(np.arange(W, dtype=np.float32) - W / 2, np.arange(H, dtype=np.float32) - H / 2)


def ease(u):
    u = min(max(u, 0), 1)
    return u * u * (3 - 2 * u)


def camera(shot, lt):
    dur = shot["dur"] + XF
    e = ease(lt / dur) * 0.85 + 0.15 * (lt / dur)
    m = shot["motion"]
    z, tx, ty = 1.0, 0.0, 0.0
    if m == "push":
        z = 1.0 + 0.10 * e
    elif m == "pull":
        z = 1.10 - 0.10 * e
    elif m in ("pan_l", "pan_r"):
        s = 1 if m == "pan_l" else -1
        tx = s * (140 * e - 70); z = 1.03
    elif m in ("rise", "sink"):
        # "sink" = the camera descends, so the picture moves up
        s = -1 if m == "sink" else 1
        ty = s * (100 * e - 50); z = 1.04 + 0.03 * e
    else:
        z = 1.02 + 0.03 * e
    # slow underwater sway
    ph = (sum(map(ord, shot["id"])) % 97) / 97 * 2 * np.pi
    tx += 6 * math.sin(lt * 0.45 + ph) + 2.5 * math.sin(lt * 1.1 + ph * 2)
    ty += 5 * math.sin(lt * 0.37 + ph * 3) + 2 * math.sin(lt * 0.9 + ph)
    rot = math.radians(0.25) * math.sin(lt * 0.3 + ph)
    return z, tx, ty, rot


def warp(img, depth, z, tx, ty, rot):
    cos, sin = math.cos(rot), math.sin(rot)
    rx = GX * cos - GY * sin
    ry = GX * sin + GY * cos
    bx = SW / 2 + rx / z - tx
    by = SH / 2 + ry / z - ty
    d = cv2.remap(depth, bx, by, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    k = 0.5 + 1.0 * d
    ze = 1 + (z - 1) * k
    mx = SW / 2 + rx / ze - tx * k
    my = SH / 2 + ry / ze - ty * k
    return cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


# ------------------------------------------------------------------------------------------------
# Look

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
RAD = np.sqrt(((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2)
VIG = np.clip(1 - 0.32 * RAD ** 2.2, 0, 1)[..., None]


def luma(x):
    return x[..., 0:1] * 0.2126 + x[..., 1:2] * 0.7152 + x[..., 2:3] * 0.0722


def water_grade(x, depth):
    """Gentle filmic grade; slightly cooler and denser with depth, highlights kept warm."""
    k = min(depth / 1000.0, 1.0)
    l = luma(x)
    x = l + (x - l) * (1.08 - 0.12 * k)
    x = x + (1 - l) ** 2 * np.array([-0.02, 0.0, 0.03], np.float32) * (0.5 + k)
    x = x + l ** 2 * np.array([0.03, 0.015, -0.02], np.float32)
    x = np.clip(x, 0, 1)
    return x ** (1.0 + 0.06 * k)


def caustics(t, strength):
    """Moving light ripples near the surface (cheap: low-res sum of sines)."""
    w, h = W // 8, H // 8
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    c = (np.sin(xx * 0.21 + t * 1.3 + np.sin(yy * 0.17 + t * 0.7) * 2.2) *
         np.sin(yy * 0.19 - t * 1.1 + np.sin(xx * 0.13 - t * 0.5) * 2.0))
    c = np.clip(c, 0, 1) ** 3
    c = cv2.resize(c, (W, H), interpolation=cv2.INTER_CUBIC)
    fall = np.clip(1.2 - YY / H * 1.4, 0, 1)
    return (c * fall * strength)[..., None]


def bloom(x, s):
    small = cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = np.clip((luma(small) - 0.62) / 0.38, 0, 1) * small
    g = cv2.resize(cv2.GaussianBlur(hi, (0, 0), 8), (W, H), interpolation=cv2.INTER_LINEAR)
    return x + g * s


def grain(x, amt, rng):
    n = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return x + n * amt


# Particles: marine snow (falls, drifts) and rising bubbles; deterministic per shot.
def particles(x, shot, lt, depth):
    rng = np.random.default_rng(sum(map(ord, shot["id"])) * 31)
    amb = shot["amb"]
    if amb in ("card", "end") or shot["kind"] == "title":
        return x
    if amb in ("surface", "shallow", "ascent"):
        n, rise, size, alpha = 70, True, (1.5, 5.5), 0.45
    elif shot.get("lights_off"):
        n, rise, size, alpha = 120, False, (1.0, 3.0), 0.5
    else:
        n, rise, size, alpha = 260 if depth >= 1000 else 150, False, (0.8, 3.2), 0.6
    layer = np.zeros((H, W), np.float32)
    px, py = rng.uniform(0, W, n), rng.uniform(0, H, n)
    sp = rng.uniform(8, 40, n)
    r = rng.uniform(*size, n)
    br = rng.uniform(0.25, 1.0, n)
    for i in range(n):
        if rise:
            yy = (py[i] - sp[i] * 2.2 * lt) % (H + 40) - 20
            xx = px[i] + 8 * math.sin(lt * 1.5 + i)
        else:
            yy = (py[i] + sp[i] * lt * 0.6) % (H + 40) - 20
            xx = px[i] + 14 * math.sin(lt * 0.4 + i * 1.7) - lt * 6
            xx %= W
        if rise:
            cv2.circle(layer, (int(xx * 4), int(yy * 4)), max(int(r[i] * 4), 3), float(br[i]), 2, cv2.LINE_AA, shift=2)
        else:
            cv2.circle(layer, (int(xx * 4), int(yy * 4)), int(r[i] * 4), float(br[i]), -1, cv2.LINE_AA, shift=2)
    layer = cv2.GaussianBlur(layer, (0, 0), 0.8)[..., None]
    tint = np.array([0.85, 0.93, 1.0], np.float32)
    if shot.get("lights_off"):  # only snow inside the remaining glow is visible
        k = np.clip(1 - (lt - 2.6) / 0.8, 0.15, 1)
        layer = layer * k
    return x + layer * tint * alpha


# ------------------------------------------------------------------------------------------------
# Typography (reference: gold rule + spaced caps + small CJK caption top-left;
# centred CJK line with one coral keyword, ornament rule, italic English below)

_tcache = {}


def draw_layer(fn):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), im)
    a = np.asarray(im).astype(np.float32) / 255.0
    return a[..., :3], a[..., 3:4]


def text_layer(key, fn):
    """Cache static overlays only: each entry is a full-frame float layer (~32 MB)."""
    if key not in _tcache:
        _tcache[key] = draw_layer(fn)
    return _tcache[key]


def spaced(d, xy, text, f, fill, tracking, anchor_center=False, shadow=True):
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2
    for ch, cw in zip(text, widths):
        if shadow:
            d.text((x + 1, y + 2), ch, font=f, fill=(0, 0, 0, 110))
        d.text((x, y), ch, font=f, fill=fill)
        x += cw + tracking
    return total


def star(d, cx, cy, r, fill, n=12):
    for k in range(n):
        a = k * math.pi / (n / 2)
        d.line([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))], fill=fill, width=2)


def chapter_layer(top, sub, dark):
    def fn(d, im):
        col = (*INK, 255) if dark else (*CREAM, 255)
        d.line([(110, 131), (180, 131)], fill=(*GOLD, 255), width=2)
        spaced(d, (202, 92), top, CAPS(36), col, 6, shadow=not dark)
        spaced(d, (202, 145), sub, ZH(22, "Medium"), (*col[:3], 220), 5, shadow=not dark)
    return text_layer(("ch", top, sub, dark), fn)


def subtitle_layer(sub, dark):
    def fn(d, im):
        fz, fe = ZH(48, "Medium"), EN_IT(30)
        base = (*INK, 255) if dark else (*CREAM, 255)
        hl = (*VERMILION, 255) if dark else (*CORAL, 255)
        text, key = sub["zh"], sub.get("hl")
        tracking = 7
        widths = [d.textlength(ch, font=fz) for ch in text]
        total = sum(widths) + tracking * (len(text) - 1)
        x = (W - total) / 2
        y = 846
        hi = set()
        if key and key in text:
            i0 = text.index(key)
            hi = set(range(i0, i0 + len(key)))
        for i, (ch, cw) in enumerate(zip(text, widths)):
            if not dark:
                for dx, dy in ((0, 2), (1, 2), (2, 3)):
                    d.text((x + dx, y + dy), ch, font=fz, fill=(0, 0, 0, 120))
            d.text((x, y), ch, font=fz, fill=hl if i in hi else base)
            x += cw + tracking
        # ornament rule
        cy = 934
        lc = (*GOLD, 200)
        d.line([(W / 2 - 115, cy), (W / 2 - 22, cy)], fill=lc, width=1)
        d.line([(W / 2 + 22, cy), (W / 2 + 115, cy)], fill=lc, width=1)
        star(d, W / 2, cy, 7, (*hl[:3], 230))
        tw = d.textlength(sub["en"], font=fe)
        if not dark:
            d.text(((W - tw) / 2 + 1, 956 + 2), sub["en"], font=fe, fill=(0, 0, 0, 120))
        d.text(((W - tw) / 2, 956), sub["en"], font=fe, fill=(*base[:3], 225))
    return text_layer(("sub", sub["zh"], dark), fn)


def gauge_layer(depth_m):
    """Right-edge depth gauge: hairline scale 0-6000 m with a marker and readout."""
    def fn(d, im):
        x, y0, y1 = W - 92, 190, 820
        d.line([(x, y0), (x, y1)], fill=(*CREAM, 90), width=1)
        for m in range(0, 6001, 500):
            y = y0 + (y1 - y0) * m / 6000
            ln = 14 if m % 1000 == 0 else 7
            d.line([(x - ln, y), (x, y)], fill=(*CREAM, 120 if m % 1000 == 0 else 70), width=1)
            if m % 1000 == 0:
                lab = f"{m // 1000}k" if m else "0"
                tw = d.textlength(lab, font=CAPS(14, "Regular"))
                d.text((x - 22 - tw, y - 9), lab, font=CAPS(14, "Regular"), fill=(*CREAM, 120))
        y = y0 + (y1 - y0) * min(depth_m, 6000) / 6000
        d.polygon([(x + 4, y), (x + 14, y - 6), (x + 14, y + 6)], fill=(*CORAL, 240))
        txt = f"{int(round(depth_m)):,} M"
        f = CAPS(18, "Bold")
        tw = d.textlength(txt, font=f)
        d.text((x - tw / 2 + 4, y1 + 22), txt, font=f, fill=(*CREAM, 230))
        lab = "DEPTH"
        f2 = CAPS(12, "Regular")
        d.text((x - d.textlength(lab, font=f2) / 2 + 4, y1 + 50), lab, font=f2, fill=(*CREAM, 140))
    # the readout changes almost every frame while descending, so this layer is never cached
    return draw_layer(fn)


def over(x, layer, a):
    rgb, al = layer
    al = al * a
    return x * (1 - al) + rgb * al


# ------------------------------------------------------------------------------------------------
# Procedural cream cards (the reference's ink/paper interludes)

def paper_bg():
    if "paper" not in _cache:
        p = image_path("zones_paper")
        if os.path.exists(p):
            img = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
            img = cv2.resize(fit_canvas(img), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        else:
            img = np.ones((H, W, 3), np.float32) * np.array(CREAM, np.float32) / 255
        _cache["paper"] = img
    return _cache["paper"]


def zones_card(lt):
    """Ink diagram of the five ocean zones; the dive line draws itself down to 6,000 m."""
    x = paper_bg().copy()
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    top, bot = 200, 790          # 0 m .. 11,000 m, piecewise scale so the shallow zones stay readable
    marks = [0, 200, 1000, 4000, 6000, 11000]
    ys = [top, top + 60, top + 170, top + 390, top + 470, bot]

    def ymap(m):
        return float(np.interp(m, marks, ys))

    left, right = 330, 1500
    shades = [18, 34, 55, 80, 108]
    for i, (zh, en, a, b) in enumerate(DATA["zones"]):
        p = ease((lt - 0.25 * i) / 0.8)
        if p <= 0:
            continue
        y0, y1 = ymap(a), ymap(b)
        g = shades[i]
        d.rectangle([left, y0, left + (right - left) * p, y1], fill=(28, 58, 88, int(g * p)))
        d.line([(left - 20, y0), (right, y0)], fill=(*INK, int(150 * p)), width=1)
        f = ZH(28, "SemiBold")
        d.text((left - 30 - d.textlength(zh, font=f), (y0 + y1) / 2 - 22), zh, font=f, fill=(*INK, int(255 * p)))
        fe = EN_IT(18)
        d.text((left - 30 - d.textlength(en, font=fe), (y0 + y1) / 2 + 10), en, font=fe, fill=(*INK, int(200 * p)))
        lab = f"{a:,} m"
        d.text((right + 18, y0 - 10), lab, font=CAPS(16, "Regular"), fill=(*INK, int(200 * p)))
    d.text((right + 18, bot - 10), "11,000 m", font=CAPS(16, "Regular"), fill=(*INK, 200))
    # dive path: vermilion line from 0 to 6,000 m
    p = ease((lt - 1.8) / 4.0)
    if p > 0:
        xd = 920
        yend = ymap(6000 * p)
        d.line([(xd, top), (xd, yend)], fill=(*VERMILION, 255), width=4)
        d.ellipse([xd - 9, yend - 9, xd + 9, yend + 9], fill=(*VERMILION, 255))
        star(d, xd, yend, 16 if p >= 1 else 0, (*VERMILION, 255))
        if p >= 1:
            d.text((xd + 26, yend - 18), "6,000 m", font=CAPS(26, "Bold"), fill=(*VERMILION, 255))
    a = np.asarray(im).astype(np.float32) / 255
    return x * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]


def pressure_card(shot, lt):
    """Ink illustration multiplied onto the paper on the left, the counter on the right."""
    if "pressure" not in _cache:
        ink = cv2.cvtColor(cv2.imread(image_path(shot["image"])), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        h, w = ink.shape[:2]
        ink = ink[:, int(w * 0.22):int(w * 0.78)]
        paper_tone = np.median(ink.reshape(-1, 3), axis=0)
        ink = np.clip(ink / paper_tone, 0, 1)            # paper -> white, so multiply leaves only the ink
        nh = 760
        ink = cv2.resize(ink, (int(ink.shape[1] * nh / ink.shape[0]), nh), interpolation=cv2.INTER_AREA)
        _cache["pressure"] = ink
    ink = _cache["pressure"]
    x = paper_bg().copy()
    z = 1.0 + 0.04 * ease(lt / (shot["dur"] + XF))
    ink_z = cv2.resize(ink, None, fx=z, fy=z, interpolation=cv2.INTER_LINEAR)
    ih, iw = ink_z.shape[:2]
    x0, y0 = 620 - iw // 2, 800 - ih
    sx0, sy0 = max(-x0, 0), max(-y0, 0)
    x[max(y0, 0):y0 + ih, max(x0, 0):x0 + iw] *= ink_z[sy0:, sx0:]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = ease((lt - 0.8) / 2.5)
    a = int(255 * min(p * 3, 1))
    f = CAPS(150, "Bold")
    txt = f"{int(600 * p)}"
    d.text((1480 - d.textlength(txt, font=f), 330), txt, font=f, fill=(*VERMILION, a))
    d.text((1505, 395), "KG / CM²", font=CAPS(30, "Regular"), fill=(*INK, a))
    d.text((1505, 445), "每平方厘米", font=ZH(26, "Medium"), fill=(*INK, int(a * 0.8)))
    d.line([(1150, 560), (1720, 560)], fill=(*GOLD, int(a * 0.8)), width=1)
    d.text((1150, 585), "≈ 600 个大气压  ·  600 atmospheres", font=ZH(24, "Regular"), fill=(*INK, int(a * 0.75)))
    al = np.asarray(im).astype(np.float32) / 255
    return x * (1 - al[..., 3:4]) + al[..., :3] * al[..., 3:4]


# ------------------------------------------------------------------------------------------------
# Title / end cards


def title_layer(kind):
    def fn(d, im):
        if kind == "title":
            t = DATA["title"]
            f = ZH(150, "Bold")
            spaced(d, (W / 2, 330), t["zh"], f, (*CREAM, 255), 40, anchor_center=True)
            d.line([(W / 2 - 140, 530), (W / 2 - 26, 530)], fill=(*GOLD, 220), width=1)
            d.line([(W / 2 + 26, 530), (W / 2 + 140, 530)], fill=(*GOLD, 220), width=1)
            star(d, W / 2, 530, 11, (*CORAL, 255))
            spaced(d, (W / 2, 560), t["en"], CAPS(30, "Regular"), (*CREAM, 235), 10, anchor_center=True)
            spaced(d, (W / 2, 620), t["sub"], ZH(32, "Regular"), (*CREAM, 225), 8, anchor_center=True)
        else:
            e = DATA["endcard"]
            spaced(d, (W / 2, 380), e["zh"], ZH(110, "Bold"), (*CREAM, 255), 30, anchor_center=True)
            spaced(d, (W / 2, 560), e["line"], ZH(38, "Regular"), (*CREAM, 240), 8, anchor_center=True)
            fe = EN_IT(30)
            tw = d.textlength(e["en"], font=fe)
            d.text(((W - tw) / 2, 625), e["en"], font=fe, fill=(*CREAM, 210))
    return text_layer(("title", kind), fn)


# ------------------------------------------------------------------------------------------------
# Frame assembly


def depth_at(T):
    """Continuous depth readout: interpolate between shot depths across each shot."""
    for i, s in enumerate(SHOTS):
        if s["t"] <= T < s["end"]:
            nxt = SHOTS[i + 1]["depth"] if i + 1 < len(SHOTS) else s["depth"]
            if s["id"] == "S24":  # the ascent: count back up to the surface
                return s["depth"] * (1 - ease((T - s["t"]) / s["dur"]))
            if nxt > s["depth"] and s["kind"] == "still":
                u = (T - s["t"]) / s["dur"]
                return s["depth"] + (nxt - s["depth"]) * ease(max(u - 0.4, 0) / 0.6)
            return s["depth"]
    return 0


def picture(shot, lt, T):
    if shot["kind"] == "card" and shot["card"] == "zones":
        return zones_card(lt), True
    if shot["kind"] == "card":
        return pressure_card(shot, lt), True
    img, depth = load_assets(shot["image"])
    x = warp(img, depth, *camera(shot, lt + (6.0 if shot["kind"] == "end" else 0)))
    dm = depth_at(T)
    x = water_grade(x, dm if shot["kind"] == "still" else 0)
    if shot["amb"] in ("surface", "shallow") or shot["kind"] in ("title", "end"):
        x = x + caustics(T, 0.10 if shot["amb"] == "surface" else 0.06) * np.array([0.8, 0.95, 1.0], np.float32)
    if shot.get("lights_off"):
        # lights die at 2.6 s, then a single bioluminescent spark blooms at 5 s
        k = np.clip((lt - 2.6) / 0.35, 0, 1)
        flick = 1.0 if lt < 2.3 else (0.55 + 0.45 * math.sin(lt * 70)) if lt < 2.6 else 1
        x = x * flick * (1 - 0.97 * k)
        s = np.clip((lt - 5.0) / 1.2, 0, 1)
        if s > 0:
            r2 = ((XX - W * 0.58) ** 2 + (YY - H * 0.44) ** 2)
            glow = np.exp(-r2 / (2 * (18 + 60 * s) ** 2)) * 1.2 + np.exp(-r2 / (2 * 6.0 ** 2)) * 1.5
            pulse = 0.8 + 0.2 * math.sin(lt * 3)
            x = x + (glow * s * pulse)[..., None] * np.array([0.35, 0.8, 1.0], np.float32)
    return particles(x, shot, lt, dm), False


def shot_index(T):
    return max(k for k, s in enumerate(SHOTS) if s["t"] <= T + 1e-6)


def render_frame(f):
    T = f / FPS
    i = shot_index(T)
    s = SHOTS[i]
    rng = np.random.default_rng(f * 7919 + 13)
    lt = T - s["t"]
    x, paper = picture(s, lt + XF, T)
    # cross-dissolve: previous shot continues for XF seconds under this one
    if i > 0 and lt < XF:
        p = SHOTS[i - 1]
        xp, paper_p = picture(p, T - p["t"] + XF, T)
        a = ease(lt / XF)
        x = x * a + xp * (1 - a)
        paper = paper if a > 0.5 else paper_p

    x = bloom(x, 0.25 if not paper else 0.05)
    if not paper:
        x = x * VIG
    x = grain(x, 0.018 if not paper else 0.01, rng)

    # overlays fade with the dissolve so text never pops
    fade_in = ease(lt / 0.6)
    fade_out = ease((s["end"] - T) / 0.5) if i + 1 < len(SHOTS) else 1
    ov = min(fade_in, fade_out)
    if s.get("chapter"):
        x = over(x, chapter_layer(*s["chapter"], paper), ov)
    if s["kind"] == "still":
        x = over(x, gauge_layer(depth_at(T)), ov * 0.9)
    for sub in s["subs"]:
        if sub["t"] <= T < sub["end"]:
            a = min((T - sub["t"]) / 0.3, (sub["end"] - T) / 0.3, 1)
            x = over(x, subtitle_layer(sub, paper), ease(a))
    if s["kind"] == "title":
        a = ease((lt - 0.4) / 1.5) * ease((s["end"] - T) / 1.0)
        x = x * (1 - 0.35 * a)
        x = over(x, title_layer("title"), a)
    if s["kind"] == "end":
        a = ease((lt - 1.0) / 2.0) * ease((s["end"] - 1.2 - T) / 1.5)
        x = x * (1 - 0.45 * ease((lt - 0.5) / 2.0))
        x = over(x, title_layer("end"), a)
        x = x * ease((s["end"] - T) / 2.5)

    x = x * ease(T / 1.5)
    return (np.clip(x, 0, 1) * 255 + rng.uniform(0, 1, (1, 1, 1))).astype(np.uint8)


# ------------------------------------------------------------------------------------------------


def segment_ok(path, frames):
    if not os.path.exists(path):
        return False
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True)
    return r.stdout.strip() == str(frames)


def render_segment(args):
    f0, f1, path = args
    if segment_ok(path, f1 - f0):
        return path
    _cache.clear()  # a worker renders many segments; keep only the current one's assets and text resident
    _tcache.clear()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15",
                          "-threads", "2", "-pix_fmt", "yuv420p", "-x264-params", "keyint=60", path],
                         stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(render_frame(f).tobytes())
    p.stdin.close()
    if p.wait() != 0 or not segment_ok(path, f1 - f0):
        raise RuntimeError(f"segment {path} failed")
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", nargs=2, type=float)
    ap.add_argument("--workers", type=int, default=max(os.cpu_count() // 2, 2))
    ap.add_argument("--out", default=os.path.join(ROOT, "Deep_Dive_6000m_1080p.mp4"))
    ap.add_argument("--still", type=float, nargs="*")
    a = ap.parse_args()

    if a.still:
        os.makedirs(os.path.join(ROOT, "work", "stills"), exist_ok=True)
        for t in a.still:
            cv2.imwrite(os.path.join(ROOT, "work", "stills", f"t{t:06.2f}.jpg"),
                        cv2.cvtColor(render_frame(int(t * FPS)), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
        return

    t0, t1 = a.preview if a.preview else (0, DATA["end"])
    f_start, f_end = int(round(t0 * FPS)), int(math.ceil(t1 * FPS))
    seg_dir = os.path.join(ROOT, "work", "segments")
    os.makedirs(seg_dir, exist_ok=True)
    bounds = sorted({f_start, f_end, *[int(round(s["t"] * FPS)) for s in SHOTS if f_start < s["t"] * FPS < f_end]})
    jobs = [(b0, b1, os.path.join(seg_dir, f"seg_{b0:06d}_{b1:06d}.mp4")) for b0, b1 in zip(bounds, bounds[1:])]
    jobs.sort(key=lambda j: j[0] - j[1])
    with ProcessPoolExecutor(a.workers) as ex:
        for done in ex.map(render_segment, jobs):
            print("segment", os.path.basename(done), flush=True)
    jobs.sort()
    lst = os.path.join(seg_dir, "list.txt")
    with open(lst, "w", encoding="utf-8") as fh:
        for j in jobs:
            fh.write(f"file '{j[2]}'\n")
    out = a.out if not a.preview else os.path.join(ROOT, "work", f"preview_{t0:.0f}_{t1:.0f}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-ss", f"{t0}", "-t", f"{t1 - t0}", "-i", AUDIO,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
