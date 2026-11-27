"""Render the smog film: 2.5D parallax stills under a drifting depth-aware smog layer, reference-style typography,
procedural ink cards (inversion, emissions, deaths), title and end cards.

usage: render.py [--preview T0 T1] [--still T ...] [--workers N] [--out PATH]
Segments are rendered per shot in parallel, concatenated, then muxed with work/mix.wav.
"""
import argparse, json, math, os, subprocess
from concurrent.futures import ProcessPoolExecutor

import cv2
cv2.setNumThreads(1)  # parallelism comes from worker processes
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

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
SMOG = np.array([0.66, 0.56, 0.36], np.float32)   # pea-souper: yellow-brown, not white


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
    raw = cv2.cvtColor(cv2.imread(image_path(name), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    img = cv2.resize(fit_canvas(raw), (SW, SH), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(img, (0, 0), 1.2)
    img = cv2.addWeighted(img, 1.3, blur, -0.3, 0).astype(np.float32) / 255.0
    dp = os.path.join(ROOT, "work", "depth", name + ".npy")
    if os.path.exists(dp):
        d = np.load(dp).astype(np.float32)
        d = fit_canvas(cv2.resize(d, (raw.shape[1], raw.shape[0])))
        d = cv2.GaussianBlur(cv2.resize(d, (SW, SH)), (0, 0), 16)
    else:
        d = np.full((SH, SW), 0.5, np.float32)
    _cache[name] = (np.clip(img, 0, 1), d)
    return _cache[name]


def ink_asset(name, max_w, max_h):
    """Ink illustration on cream paper -> multiply layer cropped to its ink and scaled to fit the box."""
    key = ("ink", name, max_w, max_h)
    if key not in _cache:
        ink = cv2.cvtColor(cv2.imread(image_path(name)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        paper_tone = np.median(ink.reshape(-1, 3), axis=0)
        ink = np.clip(ink / paper_tone, 0, 1)            # paper -> white, so multiply leaves only the ink
        dark = cv2.GaussianBlur((ink.mean(2) < 0.85).astype(np.float32), (0, 0), 3) > 0.05
        ys, xs = np.nonzero(dark)
        pad = 12
        ink = ink[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad]
        s = min(max_w / ink.shape[1], max_h / ink.shape[0])
        ink = cv2.resize(ink, (int(ink.shape[1] * s), int(ink.shape[0] * s)), interpolation=cv2.INTER_AREA)
        # soften the crop edge so no rectangle shows on the paper
        h, w = ink.shape[:2]
        e = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]), np.minimum(np.arange(w), np.arange(w)[::-1]))
        k = np.clip(e / 14.0, 0, 1)[..., None]
        _cache[key] = ink * k + (1 - k)
    return _cache[key]


def multiply_at(x, ink, cx, bottom):
    ih, iw = ink.shape[:2]
    x0, y0 = int(cx - iw / 2), int(bottom - ih)
    sx0, sy0 = max(-x0, 0), max(-y0, 0)
    ex, ey = min(iw, W - x0), min(ih, H - y0)
    x[y0 + sy0:y0 + ey, x0 + sx0:x0 + ex] *= ink[sy0:ey, sx0:ex]
    return x0, y0


# ------------------------------------------------------------------------------------------------
# Camera


GX, GY = np.meshgrid(np.arange(W, dtype=np.float32) - W / 2, np.arange(H, dtype=np.float32) - H / 2)


def ease(u):
    u = min(max(u, 0), 1)
    return u * u * (3 - 2 * u)


def _ease_integral(u):
    """Integral of ease() from 0 to u (continues linearly past 1)."""
    if u <= 0:
        return 0.0
    if u >= 1:
        return 0.5 + (u - 1)
    return u ** 3 - u ** 4 / 2


def camera(shot, lt):
    dur = shot["dur"] + XF
    e = ease(lt / dur) * 0.85 + 0.15 * (lt / dur)
    m = shot["motion"]
    z, tx, ty = 1.0, 0.0, 0.0
    if m == "push":
        z = 1.0 + 0.09 * e
    elif m == "pull":
        z = 1.10 - 0.09 * e
    elif m in ("pan_l", "pan_r"):
        s = 1 if m == "pan_l" else -1
        tx = s * (130 * e - 65); z = 1.03
    elif m in ("rise", "sink"):
        s = -1 if m == "sink" else 1
        ty = s * (90 * e - 45); z = 1.04 + 0.03 * e
    else:
        z = 1.02 + 0.03 * e
    # a slow handheld breath, much calmer than water
    ph = (sum(map(ord, shot["id"])) % 97) / 97 * 2 * np.pi
    tx += 3 * math.sin(lt * 0.35 + ph) + 1.2 * math.sin(lt * 0.9 + ph * 2)
    ty += 2.5 * math.sin(lt * 0.29 + ph * 3) + 1 * math.sin(lt * 0.8 + ph)
    rot = math.radians(0.12) * math.sin(lt * 0.25 + ph)
    return z, tx, ty, rot


def warp(img, depth, z, tx, ty, rot):
    """Returns the warped picture and its warped depth (the smog layer is thicker in the distance)."""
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
    return cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), d


# ------------------------------------------------------------------------------------------------
# Look

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
RAD = np.sqrt(((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2)
VIG = np.clip(1 - 0.34 * RAD ** 2.2, 0, 1)[..., None]
# constant lower shade so cream subtitles stay legible over bright fog (constant, so it never pumps)
LOWER = (1 - 0.42 * np.clip((YY - 760) / 260, 0, 1) ** 1.3)[..., None]


def luma(x):
    return x[..., 0:1] * 0.2126 + x[..., 1:2] * 0.7152 + x[..., 2:3] * 0.0722


def grade(x, tone, fog):
    """smog: desaturated toward sulphur sepia as the fog thickens; warm: firelit interiors; clear: the epilogue."""
    l = luma(x)
    if tone == "smog":
        x = l + (x - l) * (0.92 - 0.35 * fog)
        x = x * (1 + np.array([0.04, 0.0, -0.10], np.float32) * (0.4 + fog))
        x = x + (1 - l) ** 2 * np.array([0.020, 0.012, -0.004], np.float32)
    elif tone == "warm":
        x = l + (x - l) * 1.04
        x = x + l ** 2 * np.array([0.035, 0.012, -0.03], np.float32)
    else:
        x = l + (x - l) * 1.08
        x = x + (1 - l) ** 2 * np.array([-0.01, 0.0, 0.025], np.float32)
    return np.clip(x, 0, 1) ** 1.02


FW, FH = W // 6, H // 6


def _fog_field(seed):
    """Tileable multi-octave noise at low resolution (twice as wide, so it can scroll)."""
    rng = np.random.default_rng(seed)
    f = np.zeros((FH, FW * 2), np.float32)
    for sigma, amp in ((26, 1.0), (11, 0.55), (4.5, 0.25)):
        n = rng.standard_normal((FH, FW * 2)).astype(np.float32)
        n = ndimage.gaussian_filter(n, sigma, mode="wrap")  # periodic, so scrolling never shows a seam
        f += amp * n / (n.std() + 1e-6)
    f = (f - f.min()) / (f.max() - f.min())
    return f


def scroll(f, off):
    """Window of width FW from the periodic field at a fractional horizontal offset (smooth sub-pixel drift)."""
    i = int(math.floor(off))
    fr = off - i
    a = np.roll(f, -(i % f.shape[1]), axis=1)
    return (a[:, :FW] * (1 - fr) + a[:, 1:FW + 1] * fr)


def fog_layer(shot, lt, dmap):
    """Drifting smog: denser with distance, rolling slowly; on the lift shot it thins and races away in the wind."""
    dens = shot["fog"]
    speed = 9.0
    if shot.get("fog_lift"):
        dens = dens * (1 - 0.85 * ease((lt - 1.0) / (shot["dur"] - 1.5)))
    if dens <= 0.01:
        return None
    if "fog" not in _cache:
        _cache["fog"] = (_fog_field(1952), _fog_field(1205))
    f1, f2 = _cache["fog"]
    # speed is in low-res pixels per second; the lift shot accelerates, so integrate rather than multiply
    if shot.get("fog_lift"):
        t0, span = 1.0, shot["dur"] - 1.5
        travel = 9.0 * lt + 70.0 * span * _ease_integral((lt - t0) / span)
    else:
        travel = speed * lt
    n = 0.6 * scroll(f1, travel) + 0.4 * scroll(f2, travel * 0.55 + 40)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    far = 1 - dmap
    a = dens * (0.30 + 0.70 * far ** 0.8) * (0.55 + 0.75 * n)
    return np.clip(a, 0, 0.96)[..., None]


def apply_fog(x, a):
    # fog is lit by the scene: take a very blurred copy of the picture as the light the smog scatters
    small = cv2.resize(x, (W // 16, H // 16), interpolation=cv2.INTER_AREA)
    lit = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (W, H), interpolation=cv2.INTER_LINEAR)
    col = SMOG * (0.35 + 0.9 * luma(lit)) + lit * 0.25
    return x * (1 - a) + col * a


def bloom(x, s):
    small = cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = np.clip((luma(small) - 0.58) / 0.42, 0, 1) * small
    g = cv2.resize(cv2.GaussianBlur(hi, (0, 0), 10), (W, H), interpolation=cv2.INTER_LINEAR)
    return x + g * s


def grain(x, amt, rng):
    n = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return x + n * amt


def particles(x, shot, lt):
    """Soot motes drifting through the air; deterministic per shot."""
    if shot["kind"] in ("card", "title") or shot["amb"] == "modern":
        return x
    rng = np.random.default_rng(sum(map(ord, shot["id"])) * 31)
    n = int(40 + 110 * shot["fog"]) if shot["amb"] not in ("micro", "body") else 70
    layer = np.zeros((H, W), np.float32)
    px, py = rng.uniform(0, W, n), rng.uniform(0, H, n)
    sp = rng.uniform(4, 18, n)
    r = rng.uniform(0.8, 2.6, n)
    br = rng.uniform(0.2, 1.0, n)
    wind = 90 if shot.get("fog_lift") else 0
    for i in range(n):
        yy = (py[i] + sp[i] * lt * 0.4 + 10 * math.sin(lt * 0.3 + i)) % (H + 40) - 20
        xx = (px[i] - sp[i] * lt * 0.8 - wind * lt + 16 * math.sin(lt * 0.25 + i * 1.7)) % W
        cv2.circle(layer, (int(xx * 4), int(yy * 4)), int(r[i] * 4), float(br[i]), -1, cv2.LINE_AA, shift=2)
    layer = cv2.GaussianBlur(layer, (0, 0), 0.9)[..., None]
    # half of them catch the light, the rest are dark soot
    return x + layer * np.array([0.55, 0.48, 0.34], np.float32) * 0.35 - layer * 0.06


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
        fz, fe = ZH(46, "Medium"), EN_IT(29)
        base = (*INK, 255) if dark else (*CREAM, 255)
        hl = (*VERMILION, 255) if dark else (*CORAL, 255)
        text, key = sub["zh"], sub.get("hl")
        tracking = 6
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
                    d.text((x + dx, y + dy), ch, font=fz, fill=(0, 0, 0, 130))
            d.text((x, y), ch, font=fz, fill=hl if i in hi else base)
            x += cw + tracking
        cy = 934
        lc = (*GOLD, 200)
        d.line([(W / 2 - 115, cy), (W / 2 - 22, cy)], fill=lc, width=1)
        d.line([(W / 2 + 22, cy), (W / 2 + 115, cy)], fill=lc, width=1)
        star(d, W / 2, cy, 7, (*hl[:3], 230))
        tw = d.textlength(sub["en"], font=fe)
        if not dark:
            d.text(((W - tw) / 2 + 1, 956 + 2), sub["en"], font=fe, fill=(0, 0, 0, 130))
        d.text(((W - tw) / 2, 956), sub["en"], font=fe, fill=(*base[:3], 225))
    return text_layer(("sub", sub["zh"], dark), fn)


def day_layer(day):
    """Right-edge tracker for the five days of the smog (5-9 December): hairline, five stations, current marker."""
    def fn(d, im):
        x, y0, y1 = W - 96, 300, 700
        d.line([(x, y0), (x, y1)], fill=(*CREAM, 90), width=1)
        f = CAPS(18, "Regular")
        for k, dd in enumerate(range(5, 10)):
            y = y0 + (y1 - y0) * k / 4
            if dd == day:
                d.ellipse([x - 8, y - 8, x + 8, y + 8], outline=(*CORAL, 255), width=2)
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(*CORAL, 255))
                lab, col = str(dd), (*CREAM, 245)
                f2 = CAPS(24, "Bold")
            else:
                r = 3 if dd < day else 3
                d.ellipse([x - r, y - r, x + r, y + r], fill=(*CREAM, 200) if dd < day else None,
                          outline=(*CREAM, 150), width=1)
                lab, col, f2 = str(dd), (*CREAM, 150 if dd < day else 100), f
            tw = d.textlength(lab, font=f2)
            d.text((x - 26 - tw, y - f2.size * 0.62), lab, font=f2, fill=col)
        lab = "DEC"
        f3 = CAPS(13, "Regular")
        d.text((x - d.textlength(lab, font=f3) / 2, y0 - 46), lab, font=f3, fill=(*CREAM, 160))
        d.text((x - d.textlength("1952", font=f3) / 2, y1 + 30), "1952", font=f3, fill=(*CREAM, 140))
    return text_layer(("day", day), fn)


def over(x, layer, a):
    rgb, al = layer
    al = al * a
    return x * (1 - al) + rgb * al


# ------------------------------------------------------------------------------------------------
# Procedural cream cards (the reference's ink/paper interludes)


def paper_bg():
    if "paper" not in _cache:
        p = image_path("paper")
        if os.path.exists(p):
            img = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
            img = cv2.resize(fit_canvas(img), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        else:
            img = np.ones((H, W, 3), np.float32) * np.array(CREAM, np.float32) / 255
        _cache["paper"] = img
    return _cache["paper"]


def composite(x, im):
    a = np.asarray(im).astype(np.float32) / 255
    return x * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]


def wash(x, y0, y1, color, alpha, soft=40):
    """Soft horizontal watercolour band between y0 and y1."""
    m = np.clip(np.minimum(YY[:, :1] - y0, y1 - YY[:, :1]) / soft, 0, 1)
    m = (m * alpha)[..., None] if m.ndim == 2 else m * alpha
    m = np.broadcast_to(m.reshape(H, 1, 1), (H, W, 1))
    return x * (1 - m) + np.array(color, np.float32) / 255 * m


def inversion_card(shot, lt):
    """Smoke rising and dispersing (normal), then a warm lid appears and the smoke is trapped beneath it."""
    x = paper_bg().copy()
    ink = ink_asset(shot["image"], 1500, 300)
    bottom = 790
    x0, y0 = multiply_at(x, ink, W / 2, bottom)
    ih, iw = ink.shape[:2]
    if "roof" not in _cache:  # roofline height per column of the placed skyline
        dark = ink.mean(2) < 0.7
        top = np.where(dark.any(0), dark.argmax(0), ih)
        _cache["roof"] = cv2.GaussianBlur(top.astype(np.float32)[None], (0, 0), 6)[0]
    roof = _cache["roof"]
    lid_y, top_y = 430, 215
    p_lid = ease((lt - 4.6) / 1.2)          # the inversion layer arrives with the second subtitle
    # warm layer above the lid, cold layer under it
    if p_lid > 0:
        x = wash(x, top_y, lid_y, (214, 128, 84), 0.22 * p_lid, 60)
        x = wash(x, lid_y, y0 + 80, (96, 120, 140), 0.16 * p_lid, 50)
        trapped = ease((lt - 5.2) / 4.0)
        x = wash(x, lid_y + 10, y0 + 120, (110, 96, 72), 0.30 * trapped, 70)
    # smoke: puffs emitted from chimneys, drawn into a soft ink density map. Without the lid they rise off the
    # top and thin out; once the lid is down they hit it, flatten and spread sideways, so the layer fills up.
    lid_eff = (top_y - 400) * (1 - p_lid) + lid_y * p_lid
    sm = np.zeros((H // 4, W // 4), np.float32)
    rng = np.random.default_rng(4)
    xs = np.linspace(x0 + iw * 0.08, x0 + iw * 0.92, 11) + rng.uniform(-30, 30, 11)
    for k, sx in enumerate(xs):
        col = int(np.clip(sx - x0, 0, iw - 1))
        by = y0 + roof[col] - 6
        r2 = np.random.default_rng(100 + k)
        for j in range(130):
            te = 0.6 + j * 0.075 + r2.uniform(0, 0.06)
            age = lt - te
            if age <= 0:
                continue
            v = r2.uniform(55, 80)
            y = by - v * age
            xx = sx + 14 * math.sin(age * 1.4 + k + j)
            rad = 7 + 9 * age
            dens = 1.0
            if y < lid_eff:
                over_ = lid_eff - y                  # how far the puff "would" have risen past the lid
                y = lid_eff + 10 + min(over_ * 0.12, 60) + r2.uniform(-8, 8)
                xx = sx + over_ * r2.uniform(0.6, 1.4) * (1 if r2.random() > 0.5 else -1)
                rad = 18 + 0.08 * over_
            if p_lid < 1:  # free air: puffs dissolve as they climb
                dens *= np.clip(1 - (by - y) / (by - top_y + 120), 0, 1) ** (1.2 * (1 - p_lid))
            if dens <= 0.02 or not (0 < xx < W):
                continue
            cv2.circle(sm, (int(xx / 4 * 4), int(y / 4 * 4)), max(int(rad / 4 * 4), 4), float(0.2 * dens), -1,
                       cv2.LINE_AA, shift=2)
    sm = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 3.0), (W, H), interpolation=cv2.INTER_LINEAR)
    sm = np.clip(sm, 0, 0.75)[..., None]
    x = x * (1 - sm) + np.array([0.33, 0.29, 0.24], np.float32) * sm
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # the lid and the labels
    if p_lid > 0:
        a = int(255 * p_lid)
        for xd in range(260, 1660, 26):
            d.line([(xd, lid_y), (xd + 14, lid_y)], fill=(*VERMILION, a), width=3)
        d.text((1680, lid_y - 18), "逆温层", font=ZH(26, "SemiBold"), fill=(*VERMILION, a))
        d.text((1680, lid_y + 16), "INVERSION", font=CAPS(15, "Regular"), fill=(*VERMILION, a))
        d.text((130, top_y + 70), "暖空气", font=ZH(26, "SemiBold"), fill=(*INK, int(a * 0.85)))
        d.text((130, top_y + 106), "warm air", font=EN_IT(20), fill=(*INK, int(a * 0.7)))
        d.text((130, lid_y + 60), "冷空气 · 烟", font=ZH(26, "SemiBold"), fill=(*INK, int(a * 0.85)))
        d.text((130, lid_y + 96), "cold air and smoke", font=EN_IT(20), fill=(*INK, int(a * 0.7)))
    else:
        a = int(255 * ease((lt - 1.4) / 1.0) * (1 - ease((lt - 4.0) / 0.6)))
        # normal day: a rising arrow
        ax = 1700
        d.line([(ax, 640), (ax, 280)], fill=(*INK, a), width=2)
        d.polygon([(ax, 262), (ax - 9, 284), (ax + 9, 284)], fill=(*INK, a))
        d.text((ax - 30 - d.textlength("暖空气上升", font=ZH(24, "Medium")), 430), "暖空气上升",
               font=ZH(24, "Medium"), fill=(*INK, a))
    return composite(x, im)


def chemistry_card(shot, lt):
    """Ink chimney and droplet circle on the left; the daily emission figures count up on the right."""
    x = paper_bg().copy()
    ink = ink_asset(shot["image"], 760, 620)
    z = 1.0 + 0.03 * ease(lt / (shot["dur"] + XF))
    ink_z = cv2.resize(ink, None, fx=z, fy=z, interpolation=cv2.INTER_LINEAR)
    multiply_at(x, ink_z, 560, 800)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rows = [(0.6, 1000, "吨", "烟尘颗粒", "smoke particles", INK),
            (2.6, 370, "吨", "二氧化硫", "sulphur dioxide", INK),
            (5.0, 800, "吨", "硫酸", "sulphuric acid", VERMILION)]
    xr = 1120
    for k, (t0, val, unit, zh, en, col) in enumerate(rows):
        p = ease((lt - t0) / 1.6)
        if p <= 0:
            continue
        a = int(255 * min(p * 3, 1))
        y = 260 + k * 175
        f = CAPS(86, "Bold")
        txt = f"{int(round(val * p)):,}"
        d.text((xr + 300 - d.textlength(txt, font=f), y), txt, font=f, fill=(*col, a))
        d.text((xr + 318, y + 40), unit, font=ZH(30, "Medium"), fill=(*INK, a))
        d.text((xr + 380, y + 14), zh, font=ZH(30, "SemiBold"), fill=(*col, a))
        d.text((xr + 380, y + 58), en, font=EN_IT(22), fill=(*INK, int(a * 0.75)))
        if k == 1:
            d.line([(xr + 20, y + 140), (xr + 640, y + 140)], fill=(*GOLD, int(a * 0.8)), width=1)
    pa = ease((lt - 4.4) / 1.0)
    if pa > 0:  # SO2 + fog -> acid
        a = int(220 * pa)
        d.text((xr + 20, 600 - 28), "+ 雾", font=ZH(26, "Medium"), fill=(*INK, a))
        d.text((xr + 20, 600 + 6), "+ fog", font=EN_IT(19), fill=(*INK, int(a * 0.8)))
        d.line([(xr + 110, 618), (xr + 200, 618)], fill=(*VERMILION, a), width=2)
        d.polygon([(xr + 214, 618), (xr + 198, 610), (xr + 198, 626)], fill=(*VERMILION, a))
    d.text((xr + 20, 206), "每一天", font=ZH(20, "Medium"), fill=(*INK, 170))
    d.text((xr + 96, 210), "PER DAY", font=CAPS(17, "Regular"), fill=(*INK, 150))
    return composite(x, im)


def deaths_card(shot, lt):
    """Two ink bars: deaths in Greater London, week ending 13 December, 1951 vs 1952."""
    x = paper_bg().copy()
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base, top = 760, 250
    scale = (base - top) / 4703
    bars = [(700, 1852, "1951", INK, 0.6), (1220, 4703, "1952", VERMILION, 2.4)]
    d.line([(480, base), (1440, base)], fill=(*INK, 200), width=2)
    for bx, val, year, col, t0 in bars:
        p = ease((lt - t0) / (1.4 if year == "1951" else 2.6))
        if p <= 0:
            continue
        h = val * scale * p
        bw = 190
        # dry-brush look: a solid core with a ragged lighter edge
        d.rectangle([bx - bw / 2, base - h, bx + bw / 2, base], fill=(*col, 215))
        rng = np.random.default_rng(int(val))
        for k in range(int(h / 6)):
            yy = base - k * 6
            j = rng.uniform(2, 9)
            d.line([(bx - bw / 2 - j, yy), (bx - bw / 2, yy)], fill=(*col, 90), width=3)
            d.line([(bx + bw / 2, yy), (bx + bw / 2 + rng.uniform(2, 9), yy)], fill=(*col, 90), width=3)
        f = CAPS(64, "Bold")
        txt = f"{int(round(val * p)):,}"
        d.text((bx - d.textlength(txt, font=f) / 2, base - h - 92), txt, font=f, fill=(*col, 255))
        d.text((bx - d.textlength(year, font=CAPS(30)) / 2, base + 18), year, font=CAPS(30), fill=(*INK, 230))
    pr = ease((lt - 5.4) / 0.9)
    if pr > 0:
        a = int(255 * pr)
        d.text((1360, 380), "× 2.5", font=CAPS(46, "Bold"), fill=(*VERMILION, a))
        d.text((1362, 444), "两倍半", font=ZH(24, "Medium"), fill=(*INK, int(a * 0.8)))
    d.text((480, 190), "截至 12 月 13 日的一周 · 大伦敦死亡人数", font=ZH(22, "Medium"), fill=(*INK, 190))
    d.text((480, 222), "Deaths in Greater London, week ending 13 December", font=EN_IT(18), fill=(*INK, 150))
    return composite(x, im)


CARDS = dict(inversion=inversion_card, chemistry=chemistry_card, deaths=deaths_card)


# ------------------------------------------------------------------------------------------------
# Title / end cards


def title_layer(kind):
    def fn(d, im):
        if kind == "title":
            t = DATA["title"]
            spaced(d, (W / 2, 320), t["zh"], ZH(150, "Bold"), (*CREAM, 255), 40, anchor_center=True)
            d.line([(W / 2 - 150, 530), (W / 2 - 26, 530)], fill=(*GOLD, 220), width=1)
            d.line([(W / 2 + 26, 530), (W / 2 + 150, 530)], fill=(*GOLD, 220), width=1)
            star(d, W / 2, 530, 11, (*CORAL, 255))
            spaced(d, (W / 2, 560), t["en"], CAPS(28, "Regular"), (*CREAM, 235), 9, anchor_center=True)
            spaced(d, (W / 2, 620), t["sub"], ZH(32, "Regular"), (*CREAM, 225), 7, anchor_center=True)
        else:
            e = DATA["endcard"]
            spaced(d, (W / 2, 340), e["zh"], ZH(110, "Bold"), (*CREAM, 255), 30, anchor_center=True)
            spaced(d, (W / 2, 520), e["date"], CAPS(24, "Regular"), (*GOLD, 235), 10, anchor_center=True)
            spaced(d, (W / 2, 590), e["line"], ZH(34, "Regular"), (*CREAM, 240), 6, anchor_center=True)
            fe = EN_IT(28)
            tw = d.textlength(e["en"], font=fe)
            d.text(((W - tw) / 2, 652), e["en"], font=fe, fill=(*CREAM, 210))
    return text_layer(("title", kind), fn)


# ------------------------------------------------------------------------------------------------
# Frame assembly


def picture(shot, lt, T):
    if shot["kind"] == "card":
        return CARDS[shot["card"]](shot, lt), True
    img, depth = load_assets(shot["image"])
    x, dmap = warp(img, depth, *camera(shot, lt + (5.0 if shot["kind"] == "end" else 0)))
    x = grade(x, shot["tone"], shot["fog"])
    a = fog_layer(shot, lt, dmap)
    if a is not None:
        x = apply_fog(x, a)
    return particles(x, shot, lt), False


def shot_index(T):
    return max(k for k, s in enumerate(SHOTS) if s["t"] <= T + 1e-6)


def render_frame(f):
    T = f / FPS
    i = shot_index(T)
    s = SHOTS[i]
    rng = np.random.default_rng(f * 7919 + 13)
    lt = T - s["t"]
    x, paper = picture(s, lt + XF, T)
    if i > 0 and lt < XF:
        p = SHOTS[i - 1]
        xp, paper_p = picture(p, T - p["t"] + XF, T)
        a = ease(lt / XF)
        x = x * a + xp * (1 - a)
        paper = paper if a > 0.5 else paper_p

    x = bloom(x, 0.30 if not paper else 0.04)
    if not paper:
        x = x * VIG * LOWER
    x = grain(x, 0.02 if not paper else 0.01, rng)

    fade_in = ease(lt / 0.6)
    fade_out = ease((s["end"] - T) / 0.5) if i + 1 < len(SHOTS) else 1
    ov = min(fade_in, fade_out)
    if s.get("chapter"):
        x = over(x, chapter_layer(*s["chapter"], paper), ov)
    if s.get("day"):
        x = over(x, day_layer(s["day"]), ov * 0.9)
    for sub in s["subs"]:
        if sub["t"] <= T < sub["end"]:
            a = min((T - sub["t"]) / 0.3, (sub["end"] - T) / 0.3, 1)
            x = over(x, subtitle_layer(sub, paper), ease(a))
    if s["kind"] == "title":
        a = ease((lt - 0.4) / 1.5) * ease((s["end"] - T) / 1.0)
        x = x * (1 - 0.40 * a)
        x = over(x, title_layer("title"), a)
    if s["kind"] == "end":
        a = ease((lt - 1.0) / 2.0) * ease((s["end"] - 1.2 - T) / 1.5)
        x = x * (1 - 0.5 * ease((lt - 0.5) / 2.0))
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
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default=os.path.join(ROOT, "Great_Smog_1952_1080p.mp4"))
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
