"""Render the MV: 2.5D parallax camera moves, WKW step-printing, era grades, film artefacts, subtitles.

usage: render.py [--preview SECONDS_START SECONDS_END] [--workers N]
Segments are rendered per shot in parallel, then concatenated and muxed with the song.
"""
import argparse, json, math, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor

import cv2
cv2.setNumThreads(1)  # parallelism comes from worker processes
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1920, 1080, 24
MARGIN = 1.2                    # source canvas is 20% larger than the frame, room for camera moves
SW, SH = int(W * MARGIN), int(H * MARGIN)
BAR = 21                        # letterbox to ~1.85:1
FONT_ZH = "C:/Windows/Fonts/msjhbd.ttc"
FONT_EN = "C:/Windows/Fonts/georgiai.ttf"
FONT_TITLE = os.path.join(ROOT, "..", "..", "shared", "fonts", "LXGWWenKaiTC-Medium.ttf")
AUDIO = os.path.join(ROOT, "work", "song.wav")

DATA = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
SHOTS = DATA["shots"]
BY_ID = {s["id"]: s for s in SHOTS}

# ------------------------------------------------------------------------------------------------
# Assets


def image_path(name):
    p = os.path.join(ROOT, "work", "frames", name + ".png")
    return p if os.path.exists(p) else os.path.join(ROOT, "work", "refs", name + ".png")


_cache = {}


def load_shot_assets(name):
    """Source canvas (float32 RGB, SHxSW) and a smoothed depth map of the same size."""
    if name in _cache:
        return _cache[name]
    img = cv2.cvtColor(cv2.imread(image_path(name), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    h, w = img.shape[:2]
    # centre-crop to 16:9, then scale to the margin canvas
    if w / h > W / H:
        nw = int(h * W / H); x0 = (w - nw) // 2; img = img[:, x0:x0 + nw]
    else:
        nh = int(w * H / W); y0 = (h - nh) // 2; img = img[y0:y0 + nh]
        x0 = 0
    crop_box = img.shape
    img = cv2.resize(img, (SW, SH), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(img, (0, 0), 1.2)
    img = cv2.addWeighted(img, 1.35, blur, -0.35, 0)  # recover a little crispness lost in upscaling
    img = img.astype(np.float32) / 255.0

    dp = os.path.join(ROOT, "work", "depth", name + ".npy")
    if os.path.exists(dp):
        d = np.load(dp).astype(np.float32)
        d = cv2.resize(d, (w, h), interpolation=cv2.INTER_CUBIC)
        if w / h > W / H:
            d = d[:, x0:x0 + crop_box[1]]
        else:
            d = d[y0:y0 + crop_box[0]]
        d = cv2.resize(d, (SW, SH), interpolation=cv2.INTER_LINEAR)
        d = cv2.GaussianBlur(d, (0, 0), 18)  # soft depth hides edge tearing in the warp
    else:
        d = np.full((SH, SW), 0.5, np.float32)
    _cache[name] = (np.clip(img, 0, 1), d)
    return _cache[name]


# ------------------------------------------------------------------------------------------------
# Camera

GX, GY = np.meshgrid(np.arange(W, dtype=np.float32) - W / 2, np.arange(H, dtype=np.float32) - H / 2)


def ease(u):
    return u * u * (3 - 2 * u)


def camera(shot, lt):
    dur = max(shot["end"] - shot["t"], 0.1) + shot.get("_tail", 0)
    u = min(max(lt / dur, 0), 1.2)
    e = 0.15 + 0.85 * ease(min(u, 1)) if u <= 1 else 1 + (u - 1) * 0.6
    amp = 1.6 if shot["step"] else 1.0
    m = shot["motion"]
    z, tx, ty = 1.0, 0.0, 0.0
    if m == "push":
        z = 1.0 + 0.11 * e * amp
    elif m == "pull":
        z = 1.0 + 0.11 * (1 - e) * amp
    elif m in ("pan_l", "pan_r"):
        s = 1 if m == "pan_l" else -1
        tx = s * (150 * e - 75) * amp; z = 1.03
    elif m in ("rise", "sink"):
        s = 1 if m == "sink" else -1
        ty = s * (90 * e - 45) * amp; z = 1.04
    else:
        z = 1.03
    # handheld: a few incommensurate sines with per-shot phases
    rng = np.random.default_rng(abs(hash(shot["id"])) % 2**32)
    ph = rng.uniform(0, 2 * np.pi, 6)
    hh = 5.0 if shot["era"] == "memory" else 2.2
    sx = hh * (math.sin(lt * 1.3 + ph[0]) + 0.5 * math.sin(lt * 3.1 + ph[1]) + 0.25 * math.sin(lt * 7.3 + ph[2]))
    sy = hh * (math.sin(lt * 1.1 + ph[3]) + 0.5 * math.sin(lt * 2.7 + ph[4]) + 0.25 * math.sin(lt * 6.1 + ph[5]))
    rot = math.radians(0.12 if shot["era"] == "memory" else 0.05) * math.sin(lt * 0.9 + ph[0])
    return z, tx + sx, ty + sy, rot


def warp(img, depth, z, tx, ty, rot):
    cos, sin = math.cos(rot), math.sin(rot)
    rx = GX * cos - GY * sin
    ry = GX * sin + GY * cos
    # base mapping (no parallax) to look up depth at the output position
    bx = SW / 2 + rx / z - tx
    by = SH / 2 + ry / z - ty
    d = cv2.remap(depth, bx, by, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    k = 0.45 + 1.1 * d                     # near pixels move more than far pixels
    ze = 1 + (z - 1) * k
    mx = SW / 2 + rx / ze - tx * k
    my = SH / 2 + ry / ze - ty * k
    return cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


# ------------------------------------------------------------------------------------------------
# Grades and film artefacts

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = 1 - 0.55 * (((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2) ** 1.25 * 0.6
VIG = np.clip(VIG, 0, 1)[..., None]


def luma(x):
    return x[..., 0:1] * 0.2126 + x[..., 1:2] * 0.7152 + x[..., 2:3] * 0.0722


def saturate(x, s):
    l = luma(x)
    return l + (x - l) * s


def curve(x, c):
    return np.clip(0.5 + (x - 0.5) * c, 0, 1)


def grade(x, era, rng, f):
    if era in ("present", "crt"):
        x = saturate(x, 0.78)
        l = luma(x)
        x = x + (1 - l) * np.array([-0.025, 0.012, 0.045], np.float32) + l * np.array([-0.01, 0.01, 0.02], np.float32)
        x = curve(x, 1.06) * 0.95 + 0.02
        if era == "crt":
            x = x * (1 + 0.025 * math.sin(f * 2.1) + 0.02 * rng.standard_normal())
    elif era == "memory":
        x = saturate(x, 1.18)
        l = luma(x)
        x = x + (1 - l) ** 2 * np.array([-0.02, 0.035, 0.0], np.float32) + l ** 2 * np.array([0.045, 0.0, -0.04], np.float32)
        x = curve(x, 1.12)
    elif era == "reel":
        x = cv2.GaussianBlur(x, (0, 0), 1.3)
        l = luma(x)
        sep = l * np.array([1.08, 0.94, 0.74], np.float32)
        x = sep * 0.78 + saturate(x, 0.6) * 0.22
        x = 0.07 + curve(x, 0.88) * 0.8
        x = x * (1 + 0.05 * rng.standard_normal())             # projector flicker
    return np.clip(x, 0, 1)


def halation(x, strength):
    small = cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = np.clip((luma(small) - 0.7) / 0.3, 0, 1) * small
    glow = cv2.GaussianBlur(hi, (0, 0), 9)
    glow = cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR)
    return x + glow * np.array([1.0, 0.42, 0.28], np.float32) * strength


def grain(x, amt, rng):
    n = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    l = luma(x)
    return x + n * amt * (0.35 + 1.3 * l * (1 - l) * 2)


def reel_damage(x, rng, f):
    # vertical scratches that persist a few frames, dust specks, gate weave
    srng = np.random.default_rng(f // 5)
    for _ in range(srng.integers(0, 3)):
        cx = int(srng.uniform(0.05, 0.95) * W)
        w = int(srng.integers(1, 3))
        x[:, cx:cx + w] = x[:, cx:cx + w] * 0.6 + 0.4 * (0.85 if srng.random() > 0.5 else 0.1)
    for _ in range(rng.integers(3, 12)):
        cx, cy = int(rng.uniform(0, W)), int(rng.uniform(0, H))
        r = int(rng.integers(1, 5))
        cv2.circle(x, (cx, cy), r, (0.08, 0.07, 0.06) if rng.random() > 0.3 else (0.9, 0.88, 0.8), -1)
    if rng.random() < 0.04:  # occasional hair in the gate
        pts = np.cumsum(rng.normal(0, 6, (14, 2)), axis=0) + rng.uniform(200, 1700, 2)
        cv2.polylines(x, [pts.astype(np.int32)], False, (0.1, 0.09, 0.08), 1, cv2.LINE_AA)
    dy = int(rng.integers(-3, 4))
    return np.roll(x, dy, axis=0)


# ------------------------------------------------------------------------------------------------
# Text overlays

_text_cache = {}


def text_layer(key, draw_fn):
    if key not in _text_cache:
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_fn(ImageDraw.Draw(im))
        a = np.asarray(im).astype(np.float32) / 255.0
        _text_cache[key] = (a[..., :3], a[..., 3:4])
    return _text_cache[key]


def draw_centered(d, y, text, font, fill, stroke=0, stroke_fill=(0, 0, 0, 255), spacing=0):
    if spacing:
        widths = [d.textlength(ch, font=font) for ch in text]
        total = sum(widths) + spacing * (len(text) - 1)
        x = (W - total) / 2
        for ch, cw in zip(text, widths):
            d.text((x, y), ch, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
            x += cw + spacing
    else:
        tw = d.textlength(text, font=font)
        d.text(((W - tw) / 2, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)


def subtitle(ly):
    def fn(d):
        fz = ImageFont.truetype(FONT_ZH, 44)
        fe = ImageFont.truetype(FONT_EN, 30)
        draw_centered(d, H - BAR - 128, ly["zh"], fz, (250, 246, 225, 255), stroke=3, stroke_fill=(10, 10, 10, 230))
        draw_centered(d, H - BAR - 68, ly["en"], fe, (240, 236, 215, 255), stroke=2, stroke_fill=(10, 10, 10, 220))
    return text_layer("sub" + ly["zh"] + ly["en"], fn)


def title_card(text, sub, size=150):
    def fn(d):
        ft = ImageFont.truetype(FONT_TITLE, size)
        fs = ImageFont.truetype(FONT_TITLE, 36)  # subline mixes CJK and Latin
        draw_centered(d, H / 2 - size * 0.75, text, ft, (246, 236, 205, 255), stroke=2,
                      stroke_fill=(40, 20, 10, 200), spacing=int(size * 0.35))
        if sub:
            draw_centered(d, H / 2 + size * 0.55, sub, fs, (230, 220, 195, 255))
    return text_layer("title" + text + sub, fn)


def over(x, layer, alpha):
    rgb, a = layer
    a = a * alpha
    return x * (1 - a) + rgb * a


# ------------------------------------------------------------------------------------------------
# Frame assembly


def shot_frame(shot, lt, f, rng):
    """Graded picture of one shot at local time lt (before global overlays)."""
    img, depth = load_shot_assets(shot["image"])
    if shot["step"]:
        # step-printing: hold every 4th frame and smear it with the previous held frame
        q = 4 / FPS
        t0 = math.floor(lt / q) * q
        a = warp(img, depth, *camera(shot, t0))
        b = warp(img, depth, *camera(shot, max(t0 - q, 0)))
        c = warp(img, depth, *camera(shot, max(t0 - 2 * q, 0)))
        x = a * 0.55 + b * 0.3 + c * 0.15
    else:
        x = warp(img, depth, *camera(shot, lt))
    return grade(x, shot["era"], rng, f)


def render_frame(f):
    T = f / FPS
    i = max(k for k, s in enumerate(SHOTS) if s["t"] <= T + 1e-6)
    s = SHOTS[i]
    rng = np.random.default_rng(f * 7919 + 13)
    lt = T - s["t"]
    x = shot_frame(s, lt, f, rng)
    era = s["era"]
    if s["dissolve"] and lt < s["dissolve"] and i > 0:
        p = SHOTS[i - 1]
        a = ease(lt / s["dissolve"])
        x = x * a + shot_frame(p, T - p["t"], f, rng) * (1 - a)

    if s.get("flash") and lt < 0.25:
        x = x + (1 - lt / 0.25) * np.array([0.55, 0.05, 0.02], np.float32)

    x = halation(x, 0.32 if era == "memory" else 0.22)
    if era == "reel" or (s["dissolve"] and lt < s["dissolve"] and i > 0 and SHOTS[i - 1]["era"] == "reel"):
        x = reel_damage(np.ascontiguousarray(x), rng, f)
    x = x * (VIG if era != "reel" else VIG ** 1.8)
    x = grain(x, {"memory": 0.045, "reel": 0.06}.get(era, 0.035), rng)

    # TV switch-off at the end of the shot that asks for it
    if s.get("crt_off"):
        rem = s["end"] - T
        if rem < 0.9:
            k = 1 - rem / 0.9
            sy = max(1 - k / 0.55, 0.004) if k < 0.55 else 0.004
            sx = 1.0 if k < 0.55 else max(1 - (k - 0.55) / 0.35, 0.002)
            nh, nw = max(int(H * sy), 2), max(int(W * sx), 2)
            small = cv2.resize(x, (nw, nh), interpolation=cv2.INTER_AREA) * (1 + 2.5 * k)
            canvas = np.zeros_like(x)
            y0, x0 = (H - nh) // 2, (W - nw) // 2
            canvas[y0:y0 + nh, x0:x0 + nw] = small
            x = canvas

    # Title card over the CRT shot
    if s.get("title"):
        a = np.clip((lt - 1.0) / 1.5, 0, 1) * np.clip((s["end"] - T) / 0.8, 0, 1)
        if a > 0:
            x = over(x, title_card(s["title"], "陳奕迅  Eason Chan", 150), a)

    # End card: picture fades to black, 劇終 stays, then fades out
    if s.get("end_card"):
        fade = np.clip((T - (DATA["end"] - 7.5)) / 3.0, 0, 1)
        x = x * (1 - fade)
        a = np.clip((T - (DATA["end"] - 9.0)) / 2.0, 0, 1) * np.clip((DATA["end"] - 0.6 - T) / 1.4, 0, 1)
        if a > 0:
            x = over(x, title_card(s["end_card"], "THE END", 180), a)

    for ly in DATA["lyrics"]:
        if ly["t"] <= T < ly["end"]:
            a = min((T - ly["t"]) / 0.2, (ly["end"] - T) / 0.25, 1)
            x = over(x, subtitle(ly), a)

    # fade in from black
    x = x * min(T / 1.5, 1)
    x[:BAR] = 0
    x[H - BAR:] = 0
    return (np.clip(x, 0, 1) * 255 + rng.uniform(0, 1, (1, 1, 1))).astype(np.uint8)


def segment_ok(path, frames):
    if not os.path.exists(path):
        return False
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True)
    return r.stdout.strip() == str(frames)


def render_segment(args):
    f0, f1, path = args
    if segment_ok(path, f1 - f0):  # resumable: keep segments that are already complete
        return path
    _cache.clear()  # a worker handles many shots; keep only the current shot's canvases resident
    # threads capped: many encoders run side by side, and default x264 threading exhausts RAM
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "14",
                          "-threads", "2", "-pix_fmt", "yuv420p", "-x264-params", "keyint=48", path],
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
    ap.add_argument("--out", default=os.path.join(ROOT, "粵語殘片_MV_1080p.mp4"))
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
    # one segment per shot (clipped to the requested range) so dissolves stay inside a segment
    bounds = sorted({f_start, f_end, *[int(round(s["t"] * FPS)) for s in SHOTS if f_start < s["t"] * FPS < f_end]})
    jobs = [(b0, b1, os.path.join(seg_dir, f"seg_{b0:06d}.mp4")) for b0, b1 in zip(bounds, bounds[1:])]
    jobs.sort(key=lambda j: j[0] - j[1])  # longest first for better load balance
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
