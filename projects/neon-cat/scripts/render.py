"""Render 大桔 · NEON: retimed clips on the beat grid, light FX on the music, neon logo end card, mux.

usage: render.py                      -> Daju_NEON_1080x1920.mp4
       render.py --still 12.5 30.1    -> work/stills/<t>.jpg
       render.py --preview 13 22      -> work/preview.mp4 (with sound)
Reads work/shots.json, work/timing.json (motion.py), work/clips/*.mp4, work/music.wav.

Timeline: master clip k plays over beats 8k..8k+8 through its timing map (a monotone cubic through one control
point per beat, so speed changes are smooth and motion hits land on beats). An insert replaces the master over its
beat window. I05 continues through the end hold and freezes if it runs out of frames.
"""
import json, os, subprocess, sys
from collections import OrderedDict
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
FONT = os.path.join(ROOT, "..", "..", "shared", "fonts", "NotoSansSC-VF.ttf")
OUT = os.path.join(ROOT, "Daju_NEON_1080x1920.mp4")

CFG = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
BEAT, NB, HOLD = CFG["beat"], CFG["beats"], CFG["end_hold"]
TOTAL = NB * BEAT + HOLD
SHOTS = {s["id"]: s for s in CFG["shots"]}
MASTERS = [s for s in CFG["shots"] if s["kind"] == "master"]
INSERTS = [s for s in CFG["shots"] if s["kind"] == "insert"]
LAST_INSERT = INSERTS[-1]["id"]

# beat FX plan (beat indices from the cut start)
PUNCH = {8: 1.05, 9: 1.035, 10: 1.05, 11: 1.035, 12: 1.05, 13: 1.035, 14: 1.05, 15: 1.035, 32: 1.10}
DROP = 32                     # chorus drop: white burst
STROBE = range(64, 80)        # "Flashing neon": a flash on every beat
GLITCH_CUTS = True            # RGB split on the frame of each insert cut


class Clips:
    """Frames of each clip at output size, loaded on demand, a few clips kept in memory."""

    def __init__(self, keep=3):
        self.cache, self.keep = OrderedDict(), keep

    def frames(self, sid):
        if sid in self.cache:
            self.cache.move_to_end(sid)
            return self.cache[sid]
        cap = cv2.VideoCapture(os.path.join(ROOT, "work", "clips", f"{sid}.mp4"))
        fr = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            fr.append(cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA))
        self.cache[sid] = fr
        while len(self.cache) > self.keep:
            self.cache.popitem(last=False)
        return fr


def timing_maps():
    tm = json.load(open(os.path.join(ROOT, "work", "timing.json")))
    maps = {}
    for s in CFG["shots"]:
        if s["id"] not in tm:
            continue
        src = tm[s["id"]]["src"]
        x = [i * BEAT for i in range(len(src))]
        maps[s["id"]] = (PchipInterpolator(x, src, extrapolate=True), tm[s["id"]]["fps"], x[-1], src[-1])
    return maps


def source_at(t, maps):
    """(shot id, source time, is first frame of a cut) for output time t."""
    b = t / BEAT
    for s in INSERTS:
        end = s["beat"] + s["beats"]
        if s["id"] == LAST_INSERT:
            end = 1e9
        if s["beat"] <= b < end and s["id"] in maps:
            f, fps, span, last = maps[s["id"]]
            lt = t - s["beat"] * BEAT
            st = float(f(min(lt, span))) + max(0.0, lt - span)   # past the beat window: real time
            return s["id"], st, abs(lt) < 0.5 / FPS
    k = min(int(b // 8), len(MASTERS) - 1)
    s = MASTERS[k]
    lt = t - s["beat"] * BEAT
    if s["id"] not in maps:
        return None, 0, False
    f, fps, span, last = maps[s["id"]]
    return s["id"], float(f(min(lt, span))), abs(lt) < 0.5 / FPS


def beat_env(t, beats, decay):
    """Envelope that jumps at each listed beat and decays exponentially."""
    b = t / BEAT
    v = 0.0
    for k in beats:
        dt = (b - k) * BEAT
        if 0 <= dt < 6 * decay:
            v = max(v, np.exp(-dt / decay))
    return v


def bloom(img, amount):
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    lum = small.max(2, keepdims=True)
    hi = small * np.clip((lum - 190) / 65, 0, 1)
    g = cv2.GaussianBlur(hi, (0, 0), 9) + cv2.GaussianBlur(hi, (0, 0), 25)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    return img.astype(np.float32) + amount * g


def zoom(img, z):
    if z <= 1.001:
        return img
    M = cv2.getRotationMatrix2D((W / 2, H * 0.45), 0, z)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def rgb_split(img, px):
    out = img.copy()
    out[:, px:, 2] = img[:, :-px, 2]
    out[:, :-px, 0] = img[:, px:, 0]
    return out


VIG = None


def vignette():
    global VIG
    if VIG is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H * 0.47) / (H * 0.62)) ** 2)
        VIG = np.clip(1.08 - 0.35 * r ** 2, 0.62, 1.0)[..., None]
    return VIG


# ---------- end card: the 开心大桔 logo lit as a neon sign ----------
LOGO = None


def logo_layers():
    global LOGO
    if LOGO is None:
        m = cv2.imread(os.path.join(ROOT, "work", "refs", "logo_mask.png"), 0)
        lw = int(W * 0.78)
        m = cv2.resize(m, (lw, int(m.shape[0] * lw / m.shape[1])), interpolation=cv2.INTER_AREA)
        pad = 90
        m = cv2.copyMakeBorder(m, pad, pad, pad, pad, cv2.BORDER_CONSTANT, 0).astype(np.float32) / 255
        edge = np.clip(cv2.dilate(m, np.ones((9, 9), np.uint8)) - cv2.erode(m, np.ones((9, 9), np.uint8)), 0, 1)
        core = cv2.erode(m, np.ones((5, 5), np.uint8))
        orange = np.array([0x34, 0x75, 0xf2], np.float32)          # #f27534 in BGR
        amber = np.array([0x1d, 0xb1, 0xfc], np.float32)           # #fcb11d
        cream = np.array([0xd8, 0xf1, 0xff], np.float32)
        glow = (cv2.GaussianBlur(m, (0, 0), 14)[..., None] * orange * 1.6 +
                cv2.GaussianBlur(m, (0, 0), 40)[..., None] * orange * 1.2)
        tube = core[..., None] * (amber * 0.55 + cream * 0.45) + edge[..., None] * orange
        LOGO = (glow, tube, np.clip(m + cv2.GaussianBlur(m, (0, 0), 30) * 0.8, 0, 1))
    return LOGO


def neon_on(t0, t):
    """Neon ignition: two quick flickers, then steady with a faint hum."""
    dt = t - t0
    if dt < 0:
        return 0.0
    seq = [(0.00, 0.06, 0.9), (0.06, 0.12, 0.1), (0.12, 0.17, 1.0), (0.17, 0.26, 0.25), (0.26, 99, 1.0)]
    for a, b, v in seq:
        if a <= dt < b:
            return v * (1 - 0.04 * np.sin(dt * 47)) if dt > 0.26 else v
    return 1.0


def text_patch(txt, size, color):
    font = ImageFont.truetype(FONT, size)
    font.set_variation_by_axes([600])
    w = int(font.getlength(txt)) + 20
    im = Image.new("L", (w, size + 30), 0)
    ImageDraw.Draw(im).text((10, 5), txt, font=font, fill=255)
    a = np.asarray(im, np.float32)[..., None] / 255
    return a, np.array(color, np.float32)


CREDIT = None


def end_card(img, t):
    global CREDIT
    t0 = NB * BEAT
    if t < t0:
        return img
    p = min(1.0, (t - t0) / 0.5)
    img = img * (1 - 0.35 * p)                          # dim the picture behind the sign
    glow, tube, alpha = logo_layers()
    lv = neon_on(t0 + 0.08, t)
    h, w = alpha.shape
    x0, y0 = (W - w) // 2, int(H * 0.70) - h // 2
    roi = img[y0:y0 + h, x0:x0 + w]
    roi[:] = roi * (1 - 0.55 * lv * alpha[..., None]) + lv * (glow + tube)
    if CREDIT is None:
        CREDIT = text_patch("Music: A2O LITE《NEON》", 34, (235, 235, 235))
    a, col = CREDIT
    ca = min(1.0, max(0.0, (t - t0 - 0.4) / 0.4)) * 0.85
    ch, cw = a.shape[:2]
    cx, cy = (W - cw) // 2, H - 210
    img[cy:cy + ch, cx:cx + cw] = img[cy:cy + ch, cx:cx + cw] * (1 - ca * a) + ca * a * col
    return img


# ---------- per-clip colour match toward M01 (the chain can drift) ----------
def clip_stats(frames):
    lab = [cv2.cvtColor(f[::8, ::8], cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32) for f in frames[::12]]
    lab = np.concatenate(lab)
    return lab.mean(0), lab.std(0) + 1e-3


STATS = {}


def match(img, sid, clips):
    if "M01" not in STATS:
        STATS["M01"] = clip_stats(clips.frames("M01"))
    if sid not in STATS:
        STATS[sid] = clip_stats(clips.frames(sid))
    (m0, s0), (m1, s1) = STATS["M01"], STATS[sid]
    if sid == "M01":
        return img
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    k = 0.5   # half-strength: pull drift back without flattening each shot's own light
    lab = (lab - m1) * (1 + k * (s0 / s1 - 1)) + m1 + k * (m0 - m1)
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def frame(t, clips, maps):
    sid, st, cut = source_at(t, maps)
    if sid is None:
        return np.zeros((H, W, 3), np.uint8)
    fr = clips.frames(sid)
    fps = maps[sid][1]
    i = int(np.clip(round(st * fps), 0, len(fr) - 1))
    img = match(fr[i], sid, clips)
    b = t / BEAT
    # zoom punches on the drum hits and the chorus drop
    z = 1.0
    for k, amt in PUNCH.items():
        dt = (b - k) * BEAT
        if 0 <= dt < 0.3:
            z = max(z, 1 + (amt - 1) * np.exp(-dt / 0.09))
    img = zoom(img, z)
    if GLITCH_CUTS and cut and sid.startswith("I"):
        img = rgb_split(img, 10)
    # light: a pulse on every beat (stronger on the bar), bloom, drop burst, strobes
    on_beat = beat_env(t, range(0, NB), 0.12)
    on_bar = beat_env(t, range(0, NB, 4), 0.2)
    pulse = 0.035 * on_beat + 0.05 * on_bar
    drop = beat_env(t, [DROP], 0.22)
    strobe = beat_env(t, STROBE, 0.05)
    out = bloom(img, 0.16 + 0.22 * on_bar + 0.7 * drop + 0.45 * strobe)
    out *= 1 + pulse + 0.25 * strobe
    out += 255 * (0.32 * drop + 0.18 * strobe) * np.array([1.0, 0.97, 0.95], np.float32)
    out *= vignette()
    out = end_card(out, t)
    # soft knee above 210 so flashes roll off instead of clipping flat; mid-tones untouched
    knee = 210.0
    over = np.maximum(out - knee, 0)
    out = np.where(out > knee, knee + 45 * (1 - np.exp(-over / 45)), out)
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    args = sys.argv[1:]
    maps = timing_maps()
    clips = Clips()
    if args and args[0] == "--still":
        os.makedirs(os.path.join(ROOT, "work", "stills"), exist_ok=True)
        for a in args[1:]:
            cv2.imwrite(os.path.join(ROOT, "work", "stills", f"{float(a):06.2f}.jpg"), frame(float(a), clips, maps),
                        [cv2.IMWRITE_JPEG_QUALITY, 92])
        return
    t_a, t_b, out = 0.0, TOTAL, OUT
    if args and args[0] == "--preview":
        t_a, t_b = float(args[1]), float(args[2])
        out = os.path.join(ROOT, "work", "preview.mp4")
    n = int(round((t_b - t_a) * FPS))
    music = os.path.join(ROOT, "work", "music.wav")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-ss", f"{t_a:.3f}", "-t", f"{t_b - t_a:.3f}", "-i", music,
           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
           "-c:a", "aac", "-b:a", "320k", "-shortest", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(t_a + i / FPS, clips, maps).tobytes())
        if i % 150 == 0:
            print(f"  {t_a + i / FPS:6.2f}s", flush=True)
    p.stdin.close()
    p.wait()
    print("wrote", out)


if __name__ == "__main__":
    main()
