"""Render "You Pressed Send": 2.5D parallax stills, the travelling gold message pulse, radio rings, gold dust,
and the reference's HUD (journey timeline, current location, recipient's screen state, elapsed-time counter,
callouts with leader lines, gold figures with seal stamps, inset panels) over narrated bilingual subtitles.

usage: render.py [--preview T0 T1] [--still T ...] [--workers N] [--out PATH]
Segments are rendered per shot in parallel, concatenated, then muxed with work/mix.wav.

Overlays are drawn as small regions (x0, y0, rgb, alpha) rather than full-frame layers, so per-frame HUD parts
(counter, leader lines, pulses) stay cheap. Only per-shot or per-line layers are cached, and caches are cleared
per segment (docs/solutions/performance-issues/per-frame-overlay-cache-memory-leak.md).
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
STATIONS, GROUPS = DATA["stations"], DATA["groups"]
XF = 0.8                        # transition length between shots

WHITE = (246, 242, 233)
GOLD = (233, 188, 104)
GOLD_HI = (255, 230, 168)
GOLD_DEEP = (170, 118, 44)
GREY = (128, 124, 116)
SEAL = (178, 30, 28)
PULSE = np.array([1.0, 0.78, 0.42], np.float32)


def font(name, size, var=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if var:
        f.set_variation_by_name(var)
    return f


SANS = lambda size, w="Bold": font("NotoSansSC-VF.ttf", size, w)
SERIF = lambda size, w="Bold": font("NotoSerifSC-VF.ttf", size, w)
EN_IT = lambda size: font("PlayfairDisplay-Italic.ttf", size, "Italic")
CAPS = lambda size, w="Regular": font("Cinzel.ttf", size, w)

# ------------------------------------------------------------------------------------------------
# Per-shot layout: everything positioned on the picture. Points are (u, v) in the 16:9 picture (0..1) and are
# projected through the camera each frame, so pulses stay on their cables and leader lines on their targets.
#   streams: light pulses flowing along a path  (path, speed in path-lengths/s, count, width, t0)
#   rings:   radio waves expanding from a point (centre, direction "out"/"in", t0, t1, aspect)
#   callouts: label (anchor -> text box), big (gold figure), panel (inset), each with an appearance time
#             given as seconds into the shot or "L<k>" = when narration line k starts
#   wake:    seconds into the shot when the recipient's phone lights up (S13)

LAYOUT = {}


def lay(sid, **kw):
    LAYOUT[sid] = kw


lay("S01", rings=[dict(c=(0.525, 0.56), t0=3.3, t1=3.5, period=1.0, life=1.3, r0=10, r1=220, gain=1.0)],
    callouts=[dict(kind="message", at="L0", at_xy=(1190, 560), title="即将发送", note="23:00", meta="2 个字")])
lay("S02", rings=[dict(c=(0.56, 0.44), t0=0.4, period=0.9, life=2.4, r0=60, r1=1100, aspect=0.28, gain=0.3)],
    callouts=[dict(kind="label", at="L2", anchor=(0.50, 0.50), at_xy=(170, 600), title="电容变化 ΔC",
                   sub="手指分走电荷 · 定位触点", en="the grid locates your touch")])
_chip = [[(0.47, 0.42), (0.46, 0.55), (0.46, 0.75)], [(0.42, 0.40), (0.25, 0.44), (0.20, 0.58)],
         [(0.57, 0.40), (0.68, 0.45), (0.70, 0.62)], [(0.50, 0.25), (0.53, 0.12), (0.58, 0.02)],
         [(0.43, 0.30), (0.30, 0.25), (0.12, 0.27)]]
lay("S03", streams=[dict(path=p, speed=0.7, count=2, width=2.5, t0=0.6 + 0.2 * k, tail=0.3) for k, p in enumerate(_chip)],
    callouts=[dict(kind="bytes", at="L0", enc="L1", at_xy=(1300, 300))])
lay("S04", rings=[dict(c=(0.29, 0.10), t0=0.9, period=0.7, life=2.8, r0=20, r1=1500, arc=(-75, 95), gain=0.5)],
    callouts=[dict(kind="label", at="L0", until="L1", at_xy=(1160, 420), title="无线电波", sub="常见频段 0.7 – 3.5 GHz",
                   en="billions of oscillations every second"),
              dict(kind="label", at="L1", anchor=(0.30, 0.38), at_xy=(780, 560), title="边框就是天线",
                   sub="金属边框分成几段 · 兼作天线", en="the metal frame doubles as the antenna")])
lay("S05", rings=[dict(c=(0.21, 0.20), t0=0.2, t1=3.6, dir="in", period=0.8, life=2.2, r0=20, r1=1300, arc=(-80, 80),
                       gain=0.7)],
    streams=[dict(path=[(0.21, 0.28), (0.215, 0.6), (0.22, 1.0)], speed=0.8, count=3, width=3, t0=3.6, tail=0.3)],
    callouts=[dict(kind="label", at="L0", anchor=(0.21, 0.30), at_xy=(660, 420), title="基站",
                   sub="几百米外的楼顶 · 接收无线电波", en="a rooftop base station")])
_fib = [[(0.14, 0.40), (0.30, 0.40), (0.62, 0.53)], [(0.14, 0.43), (0.32, 0.45), (0.57, 0.63)],
        [(0.14, 0.38), (0.35, 0.38), (0.68, 0.58)], [(0.14, 0.41), (0.30, 0.46), (0.47, 0.64)],
        [(0.14, 0.39), (0.33, 0.42), (0.55, 0.47)]]
lay("S06", streams=[dict(path=p, speed=1.3, count=3, width=2, t0=0.3 + 0.15 * k, tail=0.22, gain=1.2)
                    for k, p in enumerate(_fib)],
    callouts=[dict(kind="bits", at="L1", at_xy=(1320, 620)),
              dict(kind="big", at="L2", at_xy=(1310, 250), cap="单模光纤 · 纤芯直径", value="9 µm",
                   foot="一根头发约 80 µm")])
lay("S07", streams=[dict(path=[(0.13, 0.28), (0.20, 0.36), (0.27, 0.46), (0.36, 0.54), (0.46, 0.56), (0.58, 0.55),
                               (0.68, 0.52), (0.745, 0.46)], speed=0.45, count=2, width=3.5, t0=0.4, tail=0.25)],
    callouts=[dict(kind="big", at="L1", at_xy=(1080, 250), cap="跨洲的数据流量", value="> 95%", stamp="文献",
                   foot="走海底光缆 · 卫星只占一小部分")])
lay("S08", streams=[dict(path=[(0.0, 0.70), (0.2, 0.64), (0.4, 0.595), (0.55, 0.555), (0.7, 0.50), (0.78, 0.45)],
                         speed=0.5, count=3, width=3.5, t0=0.3, tail=0.22, gain=1.2)],
    callouts=[dict(kind="label", at="L0", until="L1", anchor=(0.14, 0.665), at_xy=(380, 420), title="海底光缆",
                   sub="直径约 2 厘米 · 水深约 4000 米", en="about as thick as a garden hose"),
              dict(kind="big", at="L1", at_xy=(700, 200), cap="光在玻璃中的速度", value="200,000 km/s",
                   foot="约为真空中光速的 2/3")])
lay("S09", streams=[dict(path=[(0.0, 0.43), (0.15, 0.46), (0.27, 0.49)], speed=0.5, count=2, width=2, t0=0.3,
                         tail=0.3, gain=0.35),
                    dict(path=[(0.75, 0.575), (0.85, 0.58), (1.0, 0.585)], speed=0.5, count=2, width=4.5, t0=0.3,
                         tail=0.3, gain=1.4)],
    callouts=[dict(kind="label", at="L1", anchor=(0.50, 0.50), at_xy=(1060, 250), title="中继器",
                   sub="每隔 50 – 100 公里 · 把光重新放大", en="a repeater re-amplifies the fading light")])
lay("S10", streams=[dict(path=[(0.10, 0.36), (0.2, 0.33), (0.45, 0.29), (0.62, 0.31), (0.77, 0.38), (0.89, 0.445)],
                         speed=0.3, once=True, width=3, t0=1.6, tail=1.0, gain=1.3)],
    callouts=[dict(kind="label", at=1.4, anchor=(0.11, 0.345), at_xy=(150, 560), title="上海", sub="晚上 11:00",
                   size=34),
              dict(kind="label", at=4.6, anchor=(0.89, 0.45), at_xy=(1800, 620), side="l", title="洛杉矶",
                   sub="早上 8:00", size=34),
              dict(kind="big", at="L1", at_xy=(700, 560), cap="约 10,000 公里", value="0.05 秒",
                   foot="眨一次眼约 0.1 – 0.4 秒")])
lay("S11", streams=[dict(path=p, speed=0.6, count=3, width=3, t0=0.3, tail=0.25) for p in
                    ([(0.5, 0.48), (0.43, 0.37), (0.38, 0.22), (0.33, 0.08), (0.31, 0.0)],
                     [(0.5, 0.48), (0.56, 0.37), (0.62, 0.22), (0.67, 0.08), (0.69, 0.0)])],
    callouts=[dict(kind="label", at="L0", anchor=(0.52, 0.47), at_xy=(1240, 560), title="找到收件人",
                   sub="查到对方的设备 · 发出推送通知", en="it finds the recipient's phone")])
lay("S12", rings=[dict(c=(0.20, 0.06), t0=0.8, period=0.9, life=3.0, r0=60, r1=1500, arc=(20, 160), aspect=0.55,
                       gain=0.35)],
    callouts=[dict(kind="label", at="L0", anchor=(0.19, 0.36), at_xy=(800, 440), title="光 → 无线电波",
                   sub="最后一段路 · 又回到空中", en="the last stretch, back through the air")])
lay("S13", wake=2.0, rings=[dict(c=(0.625, 0.555), t0=2.0, t1=3.2, period=0.6, life=1.6, r0=20, r1=500, aspect=0.45,
                                 gain=0.9)],
    callouts=[dict(kind="message", at=2.4, at_xy=(250, 470), title="新消息", note="08:00", meta="来自上海")])
lay("S14", recap="L2",
    callouts=[dict(kind="big", at="L0", at_xy=(130, 330), cap="从按下，到亮屏", value="< 0.5 秒", stamp="示意",
                   foot="典型量级")])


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


# ------------------------------------------------------------------------------------------------
# Camera

GX, GY = np.meshgrid(np.arange(W, dtype=np.float32) - W / 2, np.arange(H, dtype=np.float32) - H / 2)


def ease(u):
    u = min(max(u, 0), 1)
    return u * u * (3 - 2 * u)


def camera(shot, lt):
    dur = shot["dur"] + XF
    e = ease(lt / dur) * 0.8 + 0.2 * (lt / dur)
    m = shot["motion"]
    z, tx, ty = 1.0, 0.0, 0.0
    if m == "push":
        z = 1.0 + 0.11 * e
    elif m == "pull":
        z = 1.12 - 0.11 * e
    elif m in ("pan_l", "pan_r"):
        s = 1 if m == "pan_l" else -1
        tx = s * (150 * e - 75); z = 1.04
    elif m in ("rise", "sink"):
        s = -1 if m == "sink" else 1
        ty = s * (100 * e - 50); z = 1.05 + 0.03 * e
    else:
        z = 1.02 + 0.04 * e
    ph = (sum(map(ord, shot["id"])) % 97) / 97 * 2 * np.pi
    tx += 2.5 * math.sin(lt * 0.35 + ph) + 1.0 * math.sin(lt * 0.9 + ph * 2)
    ty += 2.0 * math.sin(lt * 0.29 + ph * 3) + 0.8 * math.sin(lt * 0.8 + ph)
    wake = LAYOUT.get(shot["id"], {}).get("wake")
    if wake is not None and 0 < lt - XF - wake < 0.7:   # the phone buzzes: a short tremor
        k = 1 - (lt - XF - wake) / 0.7
        tx += 3.5 * k * math.sin((lt - wake) * 2 * math.pi * 23)
        ty += 1.5 * k * math.sin((lt - wake) * 2 * math.pi * 31)
    rot = math.radians(0.10) * math.sin(lt * 0.25 + ph)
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


def project(shot, cam, uv):
    """Picture point (u, v) -> output pixel under the current camera (inverse of warp(), rotation ignored)."""
    z, tx, ty, _ = cam
    _, depth = load_assets(shot["image"])
    sx, sy = uv[0] * SW, uv[1] * SH
    d = float(depth[int(np.clip(sy, 0, SH - 1)), int(np.clip(sx, 0, SW - 1))])
    k = 0.5 + d
    ze = 1 + (z - 1) * k
    return W / 2 + (sx - SW / 2 + tx * k) * ze, H / 2 + (sy - SH / 2 + ty * k) * ze


# ------------------------------------------------------------------------------------------------
# Look

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
RAD = np.sqrt(((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2)
VIG = np.clip(1 - 0.36 * RAD ** 2.2, 0, 1)[..., None]
# constant shades behind the HUD strip and the subtitles (constant, so they never pump)
LOWER = (1 - 0.55 * np.clip((YY - 720) / 300, 0, 1) ** 1.2)[..., None]
UPPER = (1 - 0.45 * np.clip((190 - YY) / 190, 0, 1) ** 1.5)[..., None]


def luma(x):
    return x[..., 0:1] * 0.2126 + x[..., 1:2] * 0.7152 + x[..., 2:3] * 0.0722


def grade(x, tone):
    """Graphite blacks and gold highlights everywhere; the abyss keeps a cold blue floor, dawn runs warm."""
    x = np.clip(x, 0, 1)  # cubic resampling overshoots slightly below 0
    l = luma(x)
    if tone == "night":
        x = l + (x - l) * 0.95
        x = x + l ** 1.6 * np.array([0.05, 0.02, -0.05], np.float32)
        x = x * (1 - (1 - l) ** 4 * np.array([0.10, 0.10, 0.06], np.float32))
    elif tone == "abyss":
        x = l + (x - l) * 1.0
        x = x + (1 - l) ** 3 * np.array([-0.012, 0.0, 0.018], np.float32)
        x = x + l ** 1.8 * np.array([0.06, 0.025, -0.05], np.float32)
    else:
        x = l + (x - l) * 1.04
        x = x + l ** 1.4 * np.array([0.05, 0.022, -0.035], np.float32)
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x) * 0.35 + x * 0.65     # gentle S-curve


def bloom(x, s):
    small = cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = np.clip((luma(small) - 0.55) / 0.45, 0, 1) * small
    g = cv2.resize(cv2.GaussianBlur(hi, (0, 0), 9), (W, H), interpolation=cv2.INTER_LINEAR)
    return x + g * s


def grain(x, amt, rng):
    n = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return x + n * amt


def dust(x, shot, lt):
    """Gold dust drifting through the frame (marine snow in the abyss); deterministic per shot."""
    rng = np.random.default_rng(sum(map(ord, shot["id"])) * 31)
    abyss = shot["tone"] == "abyss"
    n = 110 if abyss else 70
    layer = np.zeros((H // 2, W // 2), np.float32)
    px, py = rng.uniform(0, W, n), rng.uniform(0, H, n)
    sp = rng.uniform(4, 16, n)
    r = rng.uniform(0.5, 2.2, n)
    br = rng.uniform(0.15, 1.0, n) * (0.6 + 0.4 * np.sin(lt * rng.uniform(0.5, 2.0, n) + rng.uniform(0, 6, n)))
    for i in range(n):
        if abyss:  # marine snow sinks
            yy = (py[i] + sp[i] * lt * 1.2) % (H + 40) - 20
            xx = (px[i] + 8 * math.sin(lt * 0.3 + i)) % W
        else:      # dust rises slowly on warm air
            yy = (py[i] - sp[i] * lt * 0.6 + 10 * math.sin(lt * 0.3 + i)) % (H + 40) - 20
            xx = (px[i] + sp[i] * lt * 0.4 + 14 * math.sin(lt * 0.25 + i * 1.7)) % W
        cv2.circle(layer, (int(xx * 2), int(yy * 2)), max(int(r[i] * 2), 1), float(max(br[i], 0)), -1,
                   cv2.LINE_AA, shift=2)
    layer = cv2.resize(cv2.GaussianBlur(layer, (0, 0), 0.8), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    col = np.array([0.55, 0.62, 0.70], np.float32) if abyss else np.array([0.95, 0.75, 0.42], np.float32)
    return x + layer * col * 0.45


# ------------------------------------------------------------------------------------------------
# Light: message pulses along paths and radio rings (drawn at half resolution, blurred, added)


def path_points(shot, cam, path, n=120):
    pts = np.array([project(shot, cam, p) for p in path], np.float32)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, seg[-1], n)
    return np.stack([np.interp(s, seg, pts[:, 0]), np.interp(s, seg, pts[:, 1])], 1)


def light(x, shot, lt, cam):
    L = LAYOUT.get(shot["id"], {})
    if not L.get("streams") and not L.get("rings"):
        return x
    acc = np.zeros((H // 2, W // 2), np.float32)
    for st in L.get("streams", []):
        t = lt - st.get("t0", 0)
        if t <= 0:
            continue
        fade = ease(t / 0.6) * (1 - ease((t - st.get("life", 99)) / 0.6))
        if fade <= 0:
            continue
        pts = path_points(shot, cam, st["path"], 240) / 2
        n = len(pts)
        for k in range(st.get("count", 1)):
            head = ((t * st["speed"] + k / st.get("count", 1)) % 1.4) / 1.0  # 0..1.4: off the end, then again
            if st.get("once"):
                head = min(t * st["speed"], 1.25)
            tail = st.get("tail", 0.25)
            for j in range(n):
                s = j / (n - 1)
                dlt = head - s
                if 0 <= dlt < tail:
                    a = (1 - dlt / tail) ** 2.2
                    cv2.circle(acc, (int(pts[j, 0] * 4), int(pts[j, 1] * 4)), int(st.get("width", 3) * 4 * (0.4 + 0.6 * a)),
                               float(a * fade * st.get("gain", 1.0)), -1, cv2.LINE_AA, shift=2)
            if st.get("once"):
                break
    for rg in L.get("rings", []):
        t = lt - rg.get("t0", 0)
        if t <= 0 or t > rg.get("t1", 99):
            continue
        cx, cy = project(shot, cam, rg["c"])
        period, life = rg.get("period", 0.9), rg.get("life", 2.6)
        for k in range(int(t / period) + 1):
            age = t - k * period
            if not 0 <= age < life:
                continue
            u = age / life
            if rg.get("dir") == "in":
                u = 1 - u
            r = (rg.get("r0", 20) + rg.get("r1", 700) * u) / 2
            a = math.sin(math.pi * min(age / life, 1)) * (1 - u * 0.5) * rg.get("gain", 0.8)
            ang = rg.get("arc", (0, 360))
            cv2.ellipse(acc, (int(cx / 2 * 4), int(cy / 2 * 4)), (int(r * 4), int(r * rg.get("aspect", 1.0) * 4)),
                        rg.get("tilt", 0), ang[0], ang[1], float(a), 2 * 4, cv2.LINE_AA, shift=2)
    core = cv2.GaussianBlur(acc, (0, 0), 1.2)
    glow = cv2.GaussianBlur(acc, (0, 0), 9)
    g = cv2.resize(core * 0.9 + glow * 2.2, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return x + g * PULSE


# ------------------------------------------------------------------------------------------------
# Overlay regions: (x0, y0, rgb, alpha) drawn with PIL on a canvas only as big as needed

_tcache = {}


def region(box, fn, halo=0.0):
    """halo: strength of a soft dark shadow spread under everything drawn, for legibility on bright pictures."""
    x0, y0, x1, y1 = [int(v) for v in box]
    im = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fn(d, im, x0, y0)
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb, al = a[..., :3], a[..., 3:4]
    if halo:
        sh = cv2.GaussianBlur(cv2.dilate(al[..., 0], np.ones((9, 9), np.uint8)), (0, 0), 14)
        h, w = sh.shape
        edge = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]),
                                np.minimum(np.arange(w), np.arange(w)[::-1])).astype(np.float32)
        sh = sh * np.clip(edge / 24.0, 0, 1)  # feather so the region's border never shows
        sh = np.clip(sh * 2.2, 0, 1)[..., None] * halo
        out = al + sh * (1 - al)
        rgb = rgb * al / np.maximum(out, 1e-6)
        al = out
    return x0, y0, rgb, al


def cached(key, box, fn, halo=0.0):
    """Only for overlays whose key is stable for a whole shot or line."""
    if key not in _tcache:
        _tcache[key] = region(box, fn, halo)
    return _tcache[key]


def blit(x, layer, a=1.0, add=False):
    if a <= 0.003:
        return x
    x0, y0, rgb, al = layer
    h, w = al.shape[:2]
    sx0, sy0 = max(-x0, 0), max(-y0, 0)
    ex, ey = min(w, W - x0), min(h, H - y0)
    if ex <= sx0 or ey <= sy0:
        return x
    dst = x[y0 + sy0:y0 + ey, x0 + sx0:x0 + ex]
    al = al[sy0:ey, sx0:ex] * a
    if add:
        dst += rgb[sy0:ey, sx0:ex] * al
    else:
        dst *= 1 - al
        dst += rgb[sy0:ey, sx0:ex] * al
    return x


def spaced(d, xy, text, f, fill, tracking, anchor="l", shadow=None):
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor == "c":
        x -= total / 2
    elif anchor == "r":
        x -= total
    for ch, cw in zip(text, widths):
        if shadow:
            d.text((x + 1, y + 2), ch, font=f, fill=shadow)
        d.text((x, y), ch, font=f, fill=fill)
        x += cw + tracking
    return total


def gold_text(im, xy, text, f, tracking=0, anchor="l", shadow=True):
    """Metallic gold lettering: a vertical light-to-deep gradient through a text mask, with a soft dark halo."""
    mask = Image.new("L", im.size, 0)
    md = ImageDraw.Draw(mask)
    widths = [md.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor == "c":
        x -= total / 2
    elif anchor == "r":
        x -= total
    cx = x
    for ch, cw in zip(text, widths):
        md.text((cx, y), ch, font=f, fill=255)
        cx += cw + tracking
    bb = mask.getbbox()
    if not bb:
        return total
    y0, y1 = bb[1], bb[3]
    grad = np.zeros((im.size[1], im.size[0], 3), np.float32)
    t = np.clip((np.arange(im.size[1]) - y0) / max(y1 - y0, 1), 0, 1)[:, None]
    stops = [(0.0, GOLD_HI), (0.45, GOLD), (0.55, GOLD_DEEP), (1.0, GOLD)]
    for c in range(3):
        grad[..., c] = np.interp(t, [s for s, _ in stops], [col[c] for _, col in stops])
    m = np.asarray(mask).astype(np.float32) / 255
    if shadow:
        sh = cv2.GaussianBlur(m, (0, 0), max(f.size / 18, 2))
        base = np.asarray(im).astype(np.float32)
        a0 = base[..., 3:4] / 255
        sa = (sh * 0.75)[..., None]
        out_a = sa + a0 * (1 - sa)
        out_rgb = (base[..., :3] * a0 * (1 - sa)) / np.maximum(out_a, 1e-6)
        im.paste(Image.fromarray(np.concatenate([out_rgb, out_a * 255], 2).clip(0, 255).astype(np.uint8)))
    base = np.asarray(im).astype(np.float32)
    a0 = base[..., 3:4] / 255
    ma = m[..., None]
    out_a = ma + a0 * (1 - ma)
    out_rgb = (grad * ma + base[..., :3] * a0 * (1 - ma)) / np.maximum(out_a, 1e-6)
    im.paste(Image.fromarray(np.concatenate([out_rgb, out_a * 255], 2).clip(0, 255).astype(np.uint8)))
    return total


def seal(d, x, y, text, size=46):
    """Red seal stamp, as the reference marks a sourced figure."""
    d.rounded_rectangle([x, y, x + size, y + size * 1.25], radius=5, fill=(*SEAL, 235))
    f = SERIF(int(size * 0.42), "Black")
    for k, ch in enumerate(text[:2]):
        d.text((x + size / 2, y + size * 0.36 + k * size * 0.5), ch, font=f, fill=(250, 236, 220, 255), anchor="mm")


# ---- HUD: journey timeline -----------------------------------------------------------------------

TL_X0, TL_X1, TL_Y = 110, 1390, 64


def station_x(i):
    return TL_X0 + (TL_X1 - TL_X0) * i / (len(STATIONS) - 1)


def timeline_layer(cur, prog, sweep=None):
    """cur: lit station; prog: progress line position in station units; sweep: recap highlight position."""
    def fn(d, im, ox, oy):
        fg, fl = SANS(17, "Medium"), SANS(20, "Medium")
        for name, a, b in GROUPS:
            xa, xb = station_x(a) - 50, station_x(b) + 50
            on = cur >= a
            col = (*GOLD, 220) if on else (*GREY, 150)
            spaced(d, ((xa + xb) / 2 - ox, 22 - oy), name, fg, col, 3, anchor="c")
            d.line([(xa + 14 - ox, 48 - oy), (xb - 14 - ox, 48 - oy)], fill=(*col[:3], 90 if on else 60), width=1)
        d.line([(TL_X0 - ox, TL_Y - oy), (TL_X1 - ox, TL_Y - oy)], fill=(*GREY, 110), width=2)
        if prog > 0:
            xe = station_x(min(prog, len(STATIONS) - 1))
            d.line([(TL_X0 - ox, TL_Y - oy), (xe - ox, TL_Y - oy)], fill=(*GOLD, 235), width=2)
        for i, nm in enumerate(STATIONS):
            x = station_x(i) - ox
            y = TL_Y - oy
            hl = sweep is not None and abs(sweep - i) < 0.6
            if i == cur or hl:
                for r, a in ((16, 40), (11, 70)):
                    d.ellipse([x - r, y - r, x + r, y + r], fill=(*GOLD_HI, a))
                d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(*GOLD_HI, 255))
                f, col = SANS(22, "Bold"), (*GOLD_HI, 255)
            elif i < cur:
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(*GOLD, 230))
                f, col = fl, (*GOLD, 200)
            else:
                d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(*GREY, 170), width=1)
                f, col = fl, (*GREY, 170)
            spaced(d, (x, y + 16), nm, f, col, 2, anchor="c", shadow=(0, 0, 0, 150))
    return region((40, 0, 1460, 130), fn, 0.4)


# ---- HUD: current location, recipient screen, elapsed counter ---------------------------------------


def location_layer(loc):
    def fn(d, im, ox, oy):
        d.line([(112 - ox, 138 - oy), (112 - ox, 212 - oy)], fill=(*GOLD, 255), width=3)
        spaced(d, (128 - ox, 134 - oy), "当前位置", SANS(18, "Medium"), (*WHITE, 200), 3, shadow=(0, 0, 0, 140))
        gold_text(im, (127 - ox, 156 - oy), loc[0], SANS(40, "Bold"), 2)
        spaced(d, (129 - ox, 214 - oy), loc[1], CAPS(15), (*WHITE, 150), 4, shadow=(0, 0, 0, 140))
    return cached(("loc", loc[0]), (70, 110, 780, 260), fn, 0.45)


def screen_layer(lit):
    def fn(d, im, ox, oy):
        x, y = 1530 - ox, 26 - oy
        d.rounded_rectangle([x, y, x + 34, y + 60], radius=6, outline=(*WHITE, 200), width=2,
                            fill=(*GOLD_HI, 200) if lit else (8, 8, 10, 230))
        if lit:
            d.rounded_rectangle([x + 6, y + 18, x + 28, y + 30], radius=4, fill=(60, 44, 20, 230))
        spaced(d, (x + 52, y + 2), "对方手机此刻", SANS(17, "Medium"), (*WHITE, 190), 2, shadow=(0, 0, 0, 140))
        if lit:
            gold_text(im, (x + 51, y + 24), "亮了", SANS(30, "Bold"), 3)
        else:
            spaced(d, (x + 52, y + 24), "黑屏", SANS(30, "Bold"), (*WHITE, 235), 3, shadow=(0, 0, 0, 160))
    return cached(("screen", lit), (1490, 0, 1910, 104), fn, 0.45)


def clock_layer(v):
    """The elapsed-time counter changes every frame, so it is drawn fresh (never cached)."""
    def fn(d, im, ox, oy):
        spaced(d, (1531 - ox, 112 - oy), "已用时 · 示意", SANS(16, "Medium"), (*WHITE, 170), 2, shadow=(0, 0, 0, 140))
        gold_text(im, (1529 - ox, 132 - oy), f"{v:.3f}", SERIF(46, "Bold"), 1)
        d.text((1700 - ox, 150 - oy), "秒", font=SANS(22, "Medium"), fill=(*WHITE, 200))
    return region((1490, 100, 1910, 210), fn, 0.45)


# ---- Subtitles ----------------------------------------------------------------------------------


def subtitle_layer(sub):
    def fn(d, im, ox, oy):
        fz, fe = SANS(52, "Bold"), EN_IT(29)
        text, key = sub["zh"], sub.get("hl")
        tracking = 4
        widths = [d.textlength(ch, font=fz) for ch in text]
        total = sum(widths) + tracking * (len(text) - 1)
        x = (W - total) / 2 - ox
        y = 868 - oy
        i0 = text.index(key) if key and key in text else -1
        for i, ch in enumerate(text):
            for dx, dy, a in ((0, 3, 150), (2, 4, 90), (0, 0, 60)):
                d.text((x + dx, y + dy), ch, font=fz, fill=(0, 0, 0, a))
            if not (i0 <= i < i0 + len(key or "")):
                d.text((x, y), ch, font=fz, fill=(*WHITE, 255))
            x += widths[i] + tracking
        if i0 >= 0:
            xk = (W - total) / 2 - ox + sum(widths[:i0]) + tracking * i0
            gold_text(im, (xk, y), key, fz, tracking)
        tw = d.textlength(sub["en"], font=fe)
        d.text(((W - tw) / 2 + 1 - ox, 950 + 2 - oy), sub["en"], font=fe, fill=(0, 0, 0, 160))
        d.text(((W - tw) / 2 - ox, 950 - oy), sub["en"], font=fe, fill=(*WHITE, 225))
    return cached(("sub", sub["id"]), (0, 850, W, 1010), fn)


# ---- Callouts -----------------------------------------------------------------------------------


def label_box(c):
    def fn(d, im, ox, oy):
        x, y = c["at_xy"]
        x -= ox; y -= oy
        right = c.get("side", "r") == "l"
        anc = "r" if right else "l"
        gold_text(im, (x, y), c["title"], SANS(c.get("size", 30), "Bold"), 2, anchor=anc)
        if c.get("sub"):
            spaced(d, (x, y + c.get("size", 30) * 1.45), c["sub"], SANS(19, "Medium"), (*WHITE, 215), 2, anchor=anc,
                   shadow=(0, 0, 0, 160))
        if c.get("en"):
            fe = EN_IT(18)
            tw = d.textlength(c["en"], font=fe)
            ty = y + c.get("size", 30) * 1.45 + (28 if c.get("sub") else 0)
            d.text((x - tw if right else x, ty), c["en"], font=fe, fill=(*WHITE, 170))
    x, y = c["at_xy"]
    w = 640
    return cached(("label", c["title"], c["at_xy"]), (x - w if c.get("side") == "l" else x - 10, y - 20,
                                                      x + 10 if c.get("side") == "l" else x + w, y + 140), fn, 0.55)


def big_box(c):
    def fn(d, im, ox, oy):
        x, y = c["at_xy"]
        x -= ox; y -= oy
        if c.get("cap"):
            spaced(d, (x, y), c["cap"], SANS(22, "Medium"), (*WHITE, 235), 3, shadow=(0, 0, 0, 160))
        tw = gold_text(im, (x - 4, y + 34), c["value"], SERIF(c.get("size", 96), "Bold"), 2)
        if c.get("stamp"):
            seal(d, x + tw + 18, y + 40, c["stamp"])
        if c.get("foot"):
            spaced(d, (x, y + 34 + c.get("size", 96) * 1.32), c["foot"], SANS(19, "Medium"), (*WHITE, 190), 2,
                   shadow=(0, 0, 0, 160))
    x, y = c["at_xy"]
    return cached(("big", c["value"], c["at_xy"]), (x - 40, y - 40, x + 920, y + 280), fn, 0.5)


def panel_bg(d, x0, y0, x1, y1, title, note=None):
    d.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=(14, 12, 10, 205), outline=(*GOLD, 150), width=1)
    d.text((x0 + 18, y0 + 12), title, font=SANS(22, "Bold"), fill=(*GOLD, 255))
    if note:
        f = SANS(15, "Medium")
        d.text((x1 - 18 - d.textlength(note, font=f), y0 + 18), note, font=f, fill=(*WHITE, 160))


def panel_bytes(c, lt):
    """S03: 晚安 -> UTF-8 -> six bytes, revealed byte by byte; then the bytes scramble as they are encrypted."""
    t = lt - c["t"]

    def fn(d, im, ox, oy):
        x0, y0 = c["at_xy"][0] - ox, c["at_xy"][1] - oy
        panel_bg(d, x0, y0, x0 + 560, y0 + 250, "编码 · UTF-8", "每个汉字 3 个字节")
        rows = [("晚", ["E6", "99", "9A"]), ("安", ["E5", "AE", "89"])]
        enc = ease((t - c.get("enc", 99)) / 0.8)
        rng = np.random.default_rng(int(t * 12))
        for r, (ch, bs) in enumerate(rows):
            y = y0 + 64 + r * 74
            gold_text(im, (x0 + 22, y), ch, SANS(44, "Bold"), 0)
            d.text((x0 + 86, y + 12), "→", font=SANS(28, "Medium"), fill=(*WHITE, 200))
            for k, b in enumerate(bs):
                p = ease((t - 0.4 - (r * 3 + k) * 0.22) / 0.3)
                if p <= 0:
                    continue
                if enc > 0 and rng.random() < enc:
                    b = f"{rng.integers(0, 256):02X}"
                bx = x0 + 140 + k * 128
                d.rounded_rectangle([bx, y + 2, bx + 110, y + 56], radius=6, outline=(*GOLD, int(200 * p)), width=1,
                                    fill=(40, 30, 14, int(160 * p)))
                d.text((bx + 55, y + 29), b, font=SERIF(32, "Bold"), fill=(*GOLD_HI, int(255 * p)), anchor="mm")
        if enc > 0:
            d.text((x0 + 22, y0 + 214), "已加密 · 只有对方能解开", font=SANS(18, "Medium"), fill=(*GOLD_HI, int(255 * enc)))
    return region((c["at_xy"][0] - 10, c["at_xy"][1] - 10, c["at_xy"][0] + 580, c["at_xy"][1] + 270), fn)


def panel_bits(c, lt):
    """S06: light on = 1, light off = 0, a row of cells blinking past."""
    t = lt - c["t"]

    def fn(d, im, ox, oy):
        x0, y0 = c["at_xy"][0] - ox, c["at_xy"][1] - oy
        panel_bg(d, x0, y0, x0 + 520, y0 + 168, "光的开关", "示意")
        bits = "1110011010011001100110101110010110101110"
        off = int(t * 9)
        for k in range(16):
            b = bits[(k + off) % len(bits)]
            bx = x0 + 22 + k * 30
            on = b == "1"
            d.rounded_rectangle([bx, y0 + 62, bx + 22, y0 + 100], radius=3,
                                fill=(*GOLD_HI, 255) if on else (40, 36, 30, 255))
            d.text((bx + 11, y0 + 116), b, font=SERIF(18, "Bold"), fill=(*GOLD, 230) if on else (*GREY, 200),
                   anchor="mm")
        d.text((x0 + 22, y0 + 134), "亮 = 1   暗 = 0", font=SANS(18, "Medium"), fill=(*WHITE, 210))
    return region((c["at_xy"][0] - 10, c["at_xy"][1] - 10, c["at_xy"][0] + 540, c["at_xy"][1] + 190), fn)


def panel_message(c, lt):
    """A message card: the text of the message itself (the screens in the pictures stay unreadable)."""
    def fn(d, im, ox, oy):
        x0, y0 = c["at_xy"][0] - ox, c["at_xy"][1] - oy
        panel_bg(d, x0, y0, x0 + 330, y0 + 170, c.get("title", "消息"), c.get("note"))
        d.rounded_rectangle([x0 + 22, y0 + 62, x0 + 200, y0 + 140], radius=18, fill=(*GOLD, 235))
        d.text((x0 + 111, y0 + 100), "晚安", font=SANS(40, "Bold"), fill=(30, 22, 10, 255), anchor="mm")
        d.text((x0 + 214, y0 + 118), c.get("meta", ""), font=SANS(16, "Medium"), fill=(*WHITE, 170))
    return cached(("msg", c["at_xy"], c.get("title")), (c["at_xy"][0] - 10, c["at_xy"][1] - 10,
                                                       c["at_xy"][0] + 350, c["at_xy"][1] + 190), fn)


PANELS = dict(bytes=panel_bytes, bits=panel_bits, message=panel_message)


def leader_layer(p0, p1, prog):
    """A thin gold line from the target to the label with a ring on the target; grows with prog."""
    xs, ys = sorted([p0[0], p1[0]]), sorted([p0[1], p1[1]])

    def fn(d, im, ox, oy):
        ax, ay = p0[0] - ox, p0[1] - oy
        bx, by = p1[0] - ox, p1[1] - oy
        ex, ey = ax + (bx - ax) * prog, ay + (by - ay) * prog
        d.ellipse([ax - 9, ay - 9, ax + 9, ay + 9], outline=(*GOLD_HI, 230), width=2)
        d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(*GOLD_HI, 255))
        d.line([(ax, ay), (ex, ey)], fill=(*GOLD_HI, 220), width=2)
    return region((xs[0] - 14, ys[0] - 14, xs[1] + 14, ys[1] + 14), fn)


def line_start(shot, at):
    if isinstance(at, str) and at.startswith("L"):
        return shot["subs"][int(at[1:])]["t"] - shot["t"]
    return at


def callouts(x, shot, lt, cam, ov):
    for c in LAYOUT.get(shot["id"], {}).get("callouts", []):
        t0 = line_start(shot, c.get("at", 0))
        t1 = line_start(shot, c["until"]) if "until" in c else 1e9
        out = (1 - ease((lt - t1) / 0.4)) * ov
        a = ease((lt - t0) / 0.5) * out
        if a <= 0:
            continue
        c = dict(c, t=t0)
        if isinstance(c.get("enc"), str):
            c["enc"] = line_start(shot, c["enc"]) - t0
        if c["kind"] == "label":
            if c.get("anchor"):
                p0 = project(shot, cam, c["anchor"])
                p1 = (c["at_xy"][0] + (8 if c.get("side") == "l" else -14), c["at_xy"][1] + 20)
                x = blit(x, leader_layer(p0, p1, ease((lt - t0) / 0.6)), a)
            x = blit(x, label_box(c), ease((lt - t0 - 0.35) / 0.5) * out)
        elif c["kind"] == "big":
            x = blit(x, big_box(c), a)
        else:
            x = blit(x, PANELS[c["kind"]](c, lt), a)
    return x


# ---- Title / end card ---------------------------------------------------------------------------


def end_layer():
    def fn(d, im, ox, oy):
        t = DATA["title"]
        gold_text(im, (W / 2 - ox, 330 - oy), t["zh"], SANS(132, "Black"), 26, anchor="c")
        d.line([(W / 2 - 230 - ox, 540 - oy), (W / 2 + 230 - ox, 540 - oy)], fill=(*GOLD, 200), width=1)
        spaced(d, (W / 2 - ox, 566 - oy), t["en"], CAPS(30, "Regular"), (*WHITE, 235), 12, anchor="c",
               shadow=(0, 0, 0, 160))
        spaced(d, (W / 2 - ox, 632 - oy), t["sub"], SANS(30, "Medium"), (*WHITE, 225), 8, anchor="c",
               shadow=(0, 0, 0, 160))
        fe = EN_IT(24)
        tw = d.textlength(t["sub_en"], font=fe)
        d.text((W / 2 - tw / 2 - ox, 684 - oy), t["sub_en"], font=fe, fill=(*WHITE, 190))
    return cached(("end",), (0, 280, W, 740), fn)


# ------------------------------------------------------------------------------------------------
# Frame assembly


def picture(shot, lt, extra_zoom=1.0):
    img, depth = load_assets(shot["image"])
    cam = list(camera(shot, lt))
    cam[0] *= extra_zoom
    x = warp(img, depth, *cam)
    x = grade(x, shot["tone"])
    wake = LAYOUT.get(shot["id"], {}).get("wake")
    if wake is not None:  # the screen lights the room a touch when the phone wakes
        p = ease((lt - XF - wake) / 0.25) * (1 - 0.5 * ease((lt - XF - wake - 0.3) / 1.5))
        x = x * (1 + 0.10 * p)
    return x, cam


def shot_index(T):
    return max(k for k, s in enumerate(SHOTS) if s["t"] <= T + 1e-6)


def clock_value(i, T):
    s = SHOTS[i]
    prev = SHOTS[i - 1]["clock"] if i > 0 else 0.0
    span = max(s["subs"][-1]["end"] - s["t"], 1.0) if s["subs"] else s["dur"]
    u = ease((T - s["t"] - 0.3) / span)
    return prev + (s["clock"] - prev) * u


def render_frame(f):
    T = f / FPS
    i = shot_index(T)
    s = SHOTS[i]
    rng = np.random.default_rng(f * 7919 + 13)
    lt = T - s["t"]
    if i > 0 and lt < XF:
        # push-through transition: the outgoing shot zooms on as it dissolves, the incoming settles in
        a = ease(lt / XF)
        x, cam = picture(s, lt + XF, 1.0 + 0.05 * (1 - a))
        p = SHOTS[i - 1]
        xp, camp = picture(p, T - p["t"] + XF, 1.0 + 0.10 * a)
        xp = light(dust(xp, p, T - p["t"]), p, T - p["t"], camp)
        x = light(dust(x, s, lt), s, lt, cam)
        x = x * a + xp * (1 - a)
        x = x * (1 + 0.12 * math.sin(math.pi * a))    # a soft flare through the cut
    else:
        x, cam = picture(s, lt + XF)
        x = light(dust(x, s, lt), s, lt, cam)

    x = bloom(x, 0.32)
    x = x * VIG * LOWER * UPPER
    x = grain(x, 0.018, rng)

    is_end = s["kind"] == "end"
    end_t = s["subs"][-1]["end"] - s["t"] + 0.8 if is_end else 1e9
    hud = ease(T / 1.2) * (1 - ease((lt - end_t) / 1.0))
    ov = min(ease(lt / 0.6), 1)
    if hud > 0:
        cur = s["station"]
        prev = SHOTS[i - 1]["station"] if i > 0 else -1
        prog = prev + (cur - prev) * ease((lt - 0.2) / 1.0)
        sweep = None
        rc = LAYOUT.get(s["id"], {}).get("recap")
        if rc is not None:
            t0 = line_start(s, rc)
            if 0 <= lt - t0 < 2.6:
                sweep = (lt - t0) / 2.2 * (len(STATIONS) - 1)
        x = blit(x, timeline_layer(cur, max(prog, 0), sweep), hud)
        x = blit(x, location_layer(tuple(s["loc"])), hud * ov)
        wake = LAYOUT.get(s["id"], {}).get("wake")
        lit = i > [k for k, q in enumerate(SHOTS) if "wake" in LAYOUT.get(q["id"], {})][0] or \
            (wake is not None and lt >= wake)
        x = blit(x, screen_layer(lit), hud)
        x = blit(x, clock_layer(clock_value(i, T)), hud)
        x = callouts(x, s, lt, cam, hud)
    for sub in s["subs"]:
        if sub["t"] - 0.15 <= T < sub["end"] + 0.35:
            a = min((T - sub["t"] + 0.15) / 0.25, (sub["end"] + 0.35 - T) / 0.3, 1)
            x = blit(x, subtitle_layer(sub), ease(a))
    if is_end:
        a = ease((lt - end_t - 0.4) / 1.6) * ease((s["end"] - 1.0 - T) / 1.5)
        x = x * (1 - 0.45 * ease((lt - end_t) / 2.0))
        x = blit(x, end_layer(), a)
        x = x * ease((s["end"] - T) / 2.2)

    x = x * ease(T / 1.2)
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
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=os.path.join(ROOT, "You_Pressed_Send_1080p.mp4"))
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
    audio = ["-ss", f"{t0}", "-t", f"{t1 - t0}", "-i", AUDIO] if os.path.exists(AUDIO) else []
    amap = ["-map", "1:a", "-c:a", "aac", "-b:a", "320k"] if audio else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, *audio,
                    "-map", "0:v", *amap, "-c:v", "copy", "-movflags", "+faststart", "-shortest", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
