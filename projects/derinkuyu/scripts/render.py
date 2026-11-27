"""Render the underground city: 2.5D parallax stills, light grades, dust and lamp flicker, reference-style typography.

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


def light_grade(x, grade):
    """Filmic grade per light source: oil lamp = warm amber, shaft = cool daylight in warm rock, day/dusk = sun."""
    x = np.clip(x, 0, 1)   # cubic warp overshoots below 0 at hard edges; fractional powers would give NaN
    l = luma(x)
    if grade == "lamp":
        x = l + (x - l) * 1.05
        x = x + (1 - l) ** 2 * np.array([-0.012, -0.004, 0.018], np.float32)   # shadows lean cool-brown
        x = x + l ** 2 * np.array([0.04, 0.018, -0.03], np.float32)          # highlights glow amber
        x = np.clip(x, 0, 1) ** 1.06
    elif grade == "shaft":
        x = x + (1 - l) ** 2 * np.array([-0.015, 0.0, 0.02], np.float32)
        x = x + l ** 2 * np.array([0.01, 0.015, 0.02], np.float32)
        x = np.clip(x, 0, 1) ** 1.04
    elif grade == "dusk":
        x = x + l ** 1.5 * np.array([0.05, 0.0, -0.04], np.float32)
        x = np.clip(x, 0, 1) ** 1.05
    else:
        x = x + l ** 2 * np.array([0.03, 0.015, -0.02], np.float32)
    return np.clip(x, 0, 1)


def flicker(t, seed):
    """Oil-lamp brightness wobble: a few incommensurate sines, about +-4 %."""
    return 1 + 0.025 * math.sin(t * 7.3 + seed) + 0.015 * math.sin(t * 13.1 + seed * 2) + 0.01 * math.sin(t * 23.7)


def bloom(x, s):
    small = cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = np.clip((luma(small) - 0.62) / 0.38, 0, 1) * small
    g = cv2.resize(cv2.GaussianBlur(hi, (0, 0), 8), (W, H), interpolation=cv2.INTER_LINEAR)
    return x + g * s


def grain(x, amt, rng):
    n = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return x + n * amt


# Particles: dust motes drifting in the light; deterministic per shot.
def particles(x, shot, lt):
    rng = np.random.default_rng(sum(map(ord, shot["id"])) * 31)
    if shot["amb"] in ("card",) or shot["kind"] == "title":
        return x
    g = shot["grade"]
    n, size, alpha = {"lamp": (110, (0.8, 2.6), 0.32), "shaft": (180, (0.8, 2.8), 0.45),
                      "day": (40, (0.8, 2.0), 0.18), "dusk": (60, (0.8, 2.2), 0.2)}.get(g, (60, (0.8, 2.2), 0.2))
    layer = np.zeros((H, W), np.float32)
    px, py = rng.uniform(0, W, n), rng.uniform(0, H, n)
    sp = rng.uniform(3, 14, n)
    r = rng.uniform(*size, n)
    br = rng.uniform(0.2, 1.0, n)
    for i in range(n):
        yy = (py[i] + sp[i] * lt * 0.5 + 10 * math.sin(lt * 0.3 + i)) % (H + 40) - 20
        xx = (px[i] + 18 * math.sin(lt * 0.25 + i * 1.7) + lt * 3) % W
        tw = 0.6 + 0.4 * math.sin(lt * (1 + i % 5) + i)   # motes glint as they turn
        cv2.circle(layer, (int(xx * 4), int(yy * 4)), int(r[i] * 4), float(br[i] * tw), -1, cv2.LINE_AA, shift=2)
    layer = cv2.GaussianBlur(layer, (0, 0), 0.9)[..., None]
    if g == "shaft":   # motes only show where light falls: weight by local brightness
        layer = layer * np.clip(luma(x) * 1.6, 0.1, 1)
    tint = np.array([1.0, 0.86, 0.66], np.float32) if g in ("lamp", "dusk") else np.array([0.95, 0.95, 1.0], np.float32)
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
    """Right-edge depth gauge: hairline scale 0-85 m below ground, level ticks, marker and readout."""
    mx = DATA["max_depth"]

    def fn(d, im):
        x, y0, y1 = W - 92, 190, 820
        d.line([(x, y0), (x, y1)], fill=(*CREAM, 90), width=1)
        for m in range(0, mx + 1, 5):
            y = y0 + (y1 - y0) * m / mx
            major = m % 20 == 0 or m == mx
            ln = 14 if major else 6
            d.line([(x - ln, y), (x, y)], fill=(*CREAM, 120 if major else 60), width=1)
            if major:
                lab = f"{m}"
                tw = d.textlength(lab, font=CAPS(14, "Regular"))
                d.text((x - 22 - tw, y - 9), lab, font=CAPS(14, "Regular"), fill=(*CREAM, 120))
        for lm, _, _ in DATA["levels"]:   # small gold dots mark the levels we visit
            y = y0 + (y1 - y0) * lm / mx
            d.ellipse([x + 1 - 2.5, y - 2.5, x + 1 + 2.5, y + 2.5], fill=(*GOLD, 150))
        y = y0 + (y1 - y0) * min(depth_m, mx) / mx
        d.polygon([(x + 4, y), (x + 14, y - 6), (x + 14, y + 6)], fill=(*CORAL, 240))
        txt = f"–{int(round(depth_m))} M" if depth_m >= 0.5 else "0 M"
        f = CAPS(18, "Bold")
        tw = d.textlength(txt, font=f)
        d.text((x - tw / 2 + 4, y1 + 22), txt, font=f, fill=(*CREAM, 230))
        lab = "BELOW GROUND"
        f2 = CAPS(11, "Regular")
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


def seal(d, text, x, y):
    """Vertical title with a small vermilion seal, as on the reference's family-tree cards."""
    f = ZH(44, "SemiBold")
    for k, ch in enumerate(text):
        d.text((x, y + k * 56), ch, font=f, fill=(*INK, 235))
    sy = y + len(text) * 56 + 14
    d.rectangle([x + 4, sy, x + 40, sy + 36], outline=(*VERMILION, 230), width=2)
    d.text((x + 11, sy + 5), "城", font=ZH(22, "Bold"), fill=(*VERMILION, 230))


GROUND = 250          # y of the ground line on the section card
SECT_BOT = 830        # y of the deepest level


def sect_y(m):
    return GROUND + (SECT_BOT - GROUND) * m / DATA["max_depth"]


def section_card(shot, lt):
    """Ink cross-section: ground line, the main shaft, then each level carves itself in, top to bottom."""
    x = paper_bg().copy()
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p0 = ease(lt / 0.8)
    # ground, little houses and a fairy chimney on top
    d.line([(260, GROUND), (1560, GROUND)], fill=(*INK, int(220 * p0)), width=3)
    for hx in (400, 470, 1290, 1360):
        d.rectangle([hx, GROUND - 38, hx + 52, GROUND], outline=(*INK, int(200 * p0)), width=2)
        d.rectangle([hx + 18, GROUND - 20, hx + 32, GROUND], fill=(*INK, int(120 * p0)))
    d.polygon([(1460, GROUND), (1478, GROUND - 90), (1490, GROUND - 110), (1502, GROUND - 90), (1520, GROUND)],
              outline=(*INK, int(200 * p0)))
    # main ventilation shaft
    sx = 900
    ps = ease((lt - 0.6) / 2.0)
    if ps > 0:
        yb = GROUND + (SECT_BOT + 20 - GROUND) * ps
        d.rectangle([sx - 14, GROUND, sx + 14, yb], fill=(*INK, 40), outline=(*INK, 170), width=2)
    # levels: chambers alternate left and right of the shaft, joined to it by a passage
    n = len(DATA["levels"])
    for i, (m, zh, en) in enumerate(DATA["levels"]):
        p = ease((lt - 1.0 - i * 0.45) / 0.7)
        if p <= 0:
            continue
        y = sect_y(m)
        side = -1 if i % 2 == 0 else 1
        w = 230 + 40 * (i % 3)
        x0 = sx + side * 30
        x1 = x0 + side * w * p
        xa, xb = sorted((x0, x1))
        d.rounded_rectangle([xa, y - 22, xb, y + 22], radius=16, fill=(*INK, 28 + int(30 * p)),
                            outline=(*INK, int(190 * p)), width=2)
        d.line([(sx + side * 14, y), (x0, y)], fill=(*INK, int(170 * p)), width=2)
        f, fe = ZH(26, "SemiBold"), EN_IT(17)
        tw = max(d.textlength(zh, font=f), d.textlength(en, font=fe))
        tx = xb + 26 if side > 0 else xa - 26 - tw
        d.text((tx, y - 30), zh, font=f, fill=(*INK, int(255 * p)))
        d.text((tx, y + 2), en, font=fe, fill=(*INK, int(190 * p)))
        lab = f"–{m} m"
        d.text((300 - d.textlength(lab, font=CAPS(16, "Regular")), y - 10), lab, font=CAPS(16, "Regular"),
               fill=(*INK, int(170 * p)))
        d.line([(310, y), (340, y)], fill=(*INK, int(120 * p)), width=1)
    # vermilion depth arrow once the church appears
    pa = ease((lt - 1.0 - n * 0.45) / 0.8)
    if pa > 0:
        ax = 1620
        d.line([(ax, GROUND), (ax, GROUND + (SECT_BOT - GROUND) * pa)], fill=(*VERMILION, 255), width=3)
        if pa >= 1:
            d.polygon([(ax - 9, SECT_BOT - 14), (ax + 9, SECT_BOT - 14), (ax, SECT_BOT + 2)], fill=(*VERMILION, 255))
            d.text((ax + 18, (GROUND + SECT_BOT) / 2 - 30), f"{DATA['max_depth']}", font=CAPS(64, "Bold"),
                   fill=(*VERMILION, 255))
            d.text((ax + 22, (GROUND + SECT_BOT) / 2 + 42), "METERS", font=CAPS(18, "Regular"), fill=(*INK, 220))
    seal(d, shot["seal"], 1760, 110)
    return composite(x, im)


AIR_BLUE = (52, 92, 140)


def air_card(shot, lt):
    """Ink diagram of the ventilation: shafts with moving air, and a thermometer that settles on 13 °C."""
    x = paper_bg().copy()
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p0 = ease(lt / 0.8)
    g, bot = 300, 820
    d.line([(200, g), (1300, g)], fill=(*INK, int(220 * p0)), width=3)
    shafts = [360, 640, 940, 1180]
    for k, sx in enumerate(shafts):
        p = ease((lt - 0.3 - 0.25 * k) / 0.8)
        d.rectangle([sx - 12, g, sx + 12, g + (bot - g) * p], fill=(*INK, 30), outline=(*INK, int(170 * p)), width=2)
    p = ease((lt - 1.0) / 0.8)
    for gy in (430, 560, 690, 790):   # galleries joining the shafts
        d.line([(360, gy), (360 + (1180 - 360) * p, gy)], fill=(*INK, int(110 * p)), width=8)
    # streamlines: fresh air down two shafts, stale air up the others, dashes moving with time
    pf = ease((lt - 1.8) / 0.8)
    if pf > 0:
        for k, sx in enumerate(shafts):
            down = k % 2 == 0
            col = AIR_BLUE if down else VERMILION
            for j in range(9):
                ph = (lt * 60 + j * 60) % 540
                yy = g - 40 + ph if down else bot - ph
                if g - 40 <= yy <= bot - 22:
                    d.line([(sx, yy), (sx, yy + 22)], fill=(*col, int(230 * pf)), width=4)
            ay = g - 70
            tri = [(sx - 10, ay), (sx + 10, ay), (sx, ay + 16)] if down else [(sx - 10, ay + 16), (sx + 10, ay + 16), (sx, ay)]
            d.polygon(tri, fill=(*col, int(230 * pf)))
        d.text((385, 196), "新鲜空气向下", font=ZH(24, "Medium"), fill=(*AIR_BLUE, int(230 * pf)))
        d.text((385, 228), "fresh air down", font=EN_IT(18), fill=(*AIR_BLUE, int(200 * pf)))
        d.text((665, 196), "浑浊空气向上", font=ZH(24, "Medium"), fill=(*VERMILION, int(230 * pf)))
        d.text((665, 228), "stale air up", font=EN_IT(18), fill=(*VERMILION, int(200 * pf)))
    # thermometer: the surface swings between winter and summer, then the column settles on 13
    tx, t0y, t1y = 1560, 260, 780
    pt = ease((lt - 0.8) / 1.0)
    if pt > 0:
        def ty(c):
            return float(np.interp(c, [-20, 40], [t1y - 20, t0y + 20]))

        d.rounded_rectangle([tx - 14, t0y, tx + 14, t1y], radius=14, outline=(*INK, int(200 * pt)), width=2)
        d.ellipse([tx - 28, t1y - 10, tx + 28, t1y + 46], outline=(*INK, int(200 * pt)), width=2,
                  fill=(*VERMILION, int(220 * pt)))
        for c in (-20, 0, 13, 20, 40):
            d.line([(tx + 18, ty(c)), (tx + 32, ty(c))], fill=(*INK, int(160 * pt)), width=1)
            d.text((tx + 40, ty(c) - 11), f"{c}°", font=CAPS(16, "Regular"), fill=(*INK, int(170 * pt)))
        settle = ease((lt - 3.5) / 1.5)
        c = (7.5 + 27.5 * math.sin(lt * 1.6)) * (1 - settle) + 13 * settle
        d.rectangle([tx - 7, ty(c), tx + 7, t1y + 6], fill=(*VERMILION, int(230 * pt)))
        if settle > 0:
            a = int(255 * settle)
            d.text((tx - 250, ty(13) - 44), "13°C", font=CAPS(64, "Bold"), fill=(*VERMILION, a))
            d.text((tx - 245, ty(13) + 32), "全年恒温", font=ZH(22, "Medium"), fill=(*INK, int(a * 0.85)))
            d.text((tx - 245, ty(13) + 64), "all year round", font=EN_IT(18), fill=(*INK, int(a * 0.7)))
    seal(d, shot["seal"], 1760, 110)
    return composite(x, im)


def door_card(shot, lt):
    """Ink illustration multiplied onto the paper on the left, the weight counter on the right."""
    if "door" not in _cache:
        ink = cv2.cvtColor(cv2.imread(image_path(shot["image"])), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        h, w = ink.shape[:2]
        ink = ink[:, int(w * 0.12):int(w * 0.88)]
        paper_tone = np.median(ink.reshape(-1, 3), axis=0)
        ink = np.clip(ink / paper_tone, 0, 1)            # paper -> white, so multiply leaves only the ink
        nh = 720
        ink = cv2.resize(ink, (int(ink.shape[1] * nh / ink.shape[0]), nh), interpolation=cv2.INTER_AREA)
        _cache["door"] = ink
    ink = _cache["door"]
    x = paper_bg().copy()
    z = 1.0 + 0.04 * ease(lt / (shot["dur"] + XF))
    ink_z = cv2.resize(ink, None, fx=z, fy=z, interpolation=cv2.INTER_LINEAR)
    ih, iw = ink_z.shape[:2]
    x0, y0 = 600 - iw // 2, 830 - ih
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + iw, 1100), min(y0 + ih, H)
    x[ya:yb, xa:xb] *= ink_z[ya - y0:yb - y0, xa - x0:xb - x0]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = ease((lt - 0.8) / 2.5)
    a = int(255 * min(p * 3, 1))
    f = CAPS(150, "Bold")
    txt = f"{int(round(500 * p / 10) * 10)}"
    d.text((1480 - d.textlength(txt, font=f), 330), txt, font=f, fill=(*VERMILION, a))
    d.text((1505, 395), "KG", font=CAPS(30, "Regular"), fill=(*INK, a))
    d.text((1505, 445), "最重可达", font=ZH(26, "Medium"), fill=(*INK, int(a * 0.8)))
    d.line([(1150, 560), (1680, 560)], fill=(*GOLD, int(a * 0.8)), width=1)
    d.text((1150, 585), "直径一至一米半 · 1–1.5 m across", font=ZH(24, "Regular"), fill=(*INK, int(a * 0.75)))
    d.text((1150, 630), "只能从内侧推动 · moved only from within", font=ZH(24, "Regular"), fill=(*INK, int(a * 0.75)))
    seal(d, shot["seal"], 1760, 110)
    return composite(x, im)


CARD_FNS = dict(section=section_card, air=air_card, door=door_card)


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
    """Gauge readout: ease toward the next shot's depth late in each shot; an `ascend` shot climbs to 0."""
    for i, s in enumerate(SHOTS):
        if s["t"] <= T < s["end"]:
            if s["depth"] is None:
                return None
            if s.get("ascend"):
                return s["depth"] * (1 - ease((T - s["t"]) / s["dur"]))
            nxt = SHOTS[i + 1]["depth"] if i + 1 < len(SHOTS) else None
            if nxt is not None and nxt > s["depth"]:
                u = (T - s["t"]) / s["dur"]
                return s["depth"] + (nxt - s["depth"]) * ease(max(u - 0.6, 0) / 0.4)
            return s["depth"]
    return None


def picture(shot, lt, T):
    if shot["kind"] == "card":
        return CARD_FNS[shot["card"]](shot, lt), True
    img, depth = load_assets(shot["image"])
    x = warp(img, depth, *camera(shot, lt + (6.0 if shot["kind"] == "end" else 0)))
    x = light_grade(x, shot["grade"])
    if shot["grade"] == "lamp":
        x = x * flicker(T, sum(map(ord, shot["id"])))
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
    dm = depth_at(T)
    if s["kind"] == "still" and dm is not None:
        x = over(x, gauge_layer(dm), ov * 0.9)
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
    ap.add_argument("--out", default=os.path.join(ROOT, "Derinkuyu_City_Beneath_1080p.mp4"))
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
