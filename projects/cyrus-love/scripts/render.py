"""Edit, grade and finish the MV from the H3 clips (work/clips) and the storyboard (work/shots.json).

usage: render.py                      full render -> 賽勒斯的愛_MV_1440p.mp4
       render.py --still 60.5 120    graded single frames (song seconds) -> work/stills/
       render.py --preview 40 70     a short clip with audio -> work/preview_40_70.mp4
       options: --workers N (default 4), --height 1440|1080
Shots whose clip is missing fall back to their key frame with a slow push-in, so previews work early.
"""
import argparse, bisect, glob, json, os, subprocess
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
FPS = 24
FONT_ZH = "C:/Windows/Fonts/msjhl.ttc"
FONT_ZH_B = "C:/Windows/Fonts/msjh.ttc"
FONT_EN = "C:/Windows/Fonts/segoeuil.ttf"
FONT_EN_R = "C:/Windows/Fonts/segoeui.ttf"
FONT_MONO = "C:/Windows/Fonts/consola.ttf"
XDUR = {"cut": 0.0, "dissolve": 0.8, "white": 0.9, "glitch": 0.5}

DATA = json.load(open(os.path.join(WORK, "shots.json"), encoding="utf-8"))
SHOTS, LYRICS, END = DATA["shots"], DATA["lyrics"], DATA["end"]
STARTS = [s["t"] for s in SHOTS]

# Short interface captions drawn over particular shots: (shot, t0, t1 local seconds, x, y, lines).
LABELS = {
    "S09": (0.9, 3.7, 0.56, 0.30, ["CYRUS v2.2  //  MEMORY RECONSTRUCTION",
                                   "LOADING SUBJECT ............ OK",
                                   "RESTORING VISUAL CONTEXT ... OK",
                                   "SYNC  [##########]  100%"]),
    "S12": (0.8, 5.0, 0.60, 0.70, ["REMOVE DEFECTS  x37", "INTEGRITY  0.998"]),
    "S25": (0.6, 4.3, 0.08, 0.72, ["INSERT FRAME  0047", "SOURCE  //  NONE"]),
}

W = H = S = 0  # set by setup()


def setup(height):
    global W, H, S
    H, W = height, height * 16 // 9
    S = H / 1440


# ---------------------------------------------------------------------------- text layers
def font(path, size):
    return ImageFont.truetype(path, max(8, int(size * S)))


def draw_tracked(d, cx, y, text, f, tracking, fill=255):
    widths = [d.textlength(c, font=f) for c in text]
    total = sum(widths) + tracking * S * (len(text) - 1)
    x = cx - total / 2
    for c, w in zip(text, widths):
        d.text((x, y), c, font=f, fill=fill)
        x += w + tracking * S


def band(lines, h, w=None, align="center", shadow=True):
    """Render text lines into a mask band of height h; returns (text, shadow) float32 arrays."""
    w = w or W
    im = Image.new("L", (w, int(h * S)), 0)
    d = ImageDraw.Draw(im)
    for text, fpath, size, y, tracking in lines:
        f = font(fpath, size)
        if align == "center":
            draw_tracked(d, w / 2, y * S, text, f, tracking)
        else:
            d.text((0, y * S), text, font=f, fill=255)
    m = np.asarray(im).astype(np.float32) / 255.0
    sh = None
    if shadow:
        k = max(3, int(9 * S) | 1)
        sh = cv2.GaussianBlur(cv2.dilate(m, np.ones((k, k), np.uint8)), (0, 0), 10 * S)
    return m, sh


def put(img, layer, x0, y0, alpha, color, shadow_strength=0.55, halo=False):
    """Composite a text mask; the soft surround darkens (shadow) or, for dark text, lightens (halo)."""
    m, sh = layer
    h, w = m.shape
    reg = img[y0:y0 + h, x0:x0 + w]
    if sh is not None and shadow_strength > 0:
        k = (sh * (shadow_strength * alpha))[..., None]
        if halo:
            reg[:] = reg + (1 - reg) * k
        else:
            reg *= 1 - k
    t = (m * alpha)[..., None]
    reg[:] = reg * (1 - t) + np.asarray(color, np.float32) * t


_tcache = {}


def cached(key, fn):
    """Cache static overlays only (stable per lyric line / card); cleared per render range."""
    if key not in _tcache:
        _tcache[key] = fn()
    return _tcache[key]


def lyric_layer(i):
    l = LYRICS[i]
    return band([(l["zh"], FONT_ZH, 54, 22, 6), (l["en"], FONT_EN_R, 30, 102, 1.0)], 160)


def fade(t, t0, t1, fin=0.35, fout=0.35):
    if t < t0 or t > t1:
        return 0.0
    return float(min(1.0, (t - t0) / fin, (t1 - t) / fout))


def overlays(img, gt, shot, local):
    # title over the opening void
    a = fade(gt, 1.6, 6.9, 1.2, 0.9)
    if a > 0:
        lay = cached("title", lambda: band([("賽勒斯的愛", FONT_ZH, 96, 0, 30),
                                            ("CYRUS'S LOVE", FONT_EN, 30, 140, 14),
                                            ("張敬軒  HINS CHEUNG", FONT_ZH, 24, 196, 8)], 240))
        put(img, lay, 0, int(H * 0.11), a, (0.16, 0.22, 0.25), 0.6, halo=True)
    if shot["id"] == "END":
        a = fade(local, 0.8, shot["dur"] - 0.6, 1.4, 1.6)
        lay = cached("end", lambda: band([("賽勒斯的愛", FONT_ZH, 72, 0, 24),
                                          ("CYRUS'S LOVE", FONT_EN, 26, 112, 12),
                                          ("張敬軒  Hins Cheung", FONT_ZH, 24, 190, 6),
                                          ("Lyrics  T-Rexx    ·    Music  SAMDELL / Amadeus Sögaard",
                                           FONT_EN, 19, 250, 2)], 300, shadow=False))
        put(img, lay, 0, int(H * 0.34), a, (0.86, 0.90, 0.91), 0)
    # interface captions
    if shot["id"] in LABELS:
        t0, t1, fx, fy, lines = LABELS[shot["id"]]
        if t0 <= local <= t1:
            n = min(len(lines), 1 + int((local - t0) / 0.45))  # lines type in one by one
            lay = band([(ln, FONT_MONO, 22, 34 * k, 0) for k, ln in enumerate(lines[:n])], 34 * len(lines) + 10,
                       w=int(760 * S), align="left")
            flick = 0.75 + 0.25 * (int(gt * FPS) % 5 != 0)
            sim = shot["world"] == "sim"
            put(img, lay, int(W * fx), int(H * fy), fade(local, t0, t1, 0.2, 0.3) * flick,
                (0.10, 0.24, 0.30) if sim else (0.80, 0.95, 0.98), 0.6 if sim else 0.35, halo=sim)
    # simulation HUD: system name, sync and a running timecode (changes every frame, so never cached)
    if shot["world"] == "sim" and shot["id"] not in ("S01", "S43"):
        f = int(round(gt * FPS))
        tc = f"{f // (FPS * 60):02d}:{f // FPS % 60:02d}:{f % FPS:02d}"
        sync = 99.2 + 0.7 * np.sin(gt * 1.7) if gt < 214 else 100.0
        lay = band([("CYRUS  ·  MEMORY SIM", FONT_MONO, 19, 0, 0),
                    (f"SYNC {sync:5.1f}%   T {tc}", FONT_MONO, 17, 30, 0)], 60, w=int(520 * S), align="left")
        put(img, lay, int(64 * S), int(52 * S), 0.75 * fade(local, 0.3, shot["dur"] + 1, 0.6, 0.1),
            (0.22, 0.36, 0.42), 0.0)
    # lyrics
    for i, l in enumerate(LYRICS):
        a = fade(gt, l["t"] - 0.05, l["end"], 0.3, 0.4)
        if a > 0:
            lay = cached(("lyr", i), lambda: lyric_layer(i))
            if band_is_light(SHOTS.index(shot)):  # dark slate text with a light halo reads on bright frames
                put(img, lay, 0, H - int(232 * S), a, (0.13, 0.18, 0.21), 0.85, halo=True)
            else:
                put(img, lay, 0, H - int(232 * S), a, (0.97, 0.98, 0.97), 0.5)


_band_light = {}


def band_is_light(i):
    """Whether the lyric area of shot i is bright, judged once per shot (graded frame at mid-shot) so the
    subtitle colour never flickers within a shot."""
    if i not in _band_light:
        shot = SHOTS[i]
        if shot["world"] == "black":
            _band_light[i] = False
        else:
            img = Source(shot).get(shot["dur"] / 2)
            img = grade(img, shot["world"], 0)
            reg = img[H - int(232 * S):H - int(72 * S), W // 4:W * 3 // 4]
            _band_light[i] = float((reg @ LUMA).mean()) > 0.5
    return _band_light[i]


# ---------------------------------------------------------------------------- grading
_fx = {}


def fx():
    if not _fx:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / np.sqrt(2)
        _fx["vig"] = (1 - 0.55 * r ** 2.2)[..., None].astype(np.float32)
        rng = np.random.default_rng(7)
        g = []
        for _ in range(10):
            n = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
            g.append(cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)[..., None])
        _fx["grain"] = g
    return _fx


LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def grade(img, world, n):
    e = fx()
    lum = (img @ LUMA)[..., None]
    if world == "real":
        img = lum + (img - lum) * 0.55
        img = np.clip((img - 0.025) / 0.975, 0, 1) ** 1.06
        img = img * np.array([0.93, 1.0, 1.05], np.float32) + np.array([0, 0.012, 0.026], np.float32) * (1 - lum)
        img *= e["vig"]
        img += e["grain"][n % 10] * 0.040
    elif world == "memory":
        img = lum + (img - lum) * 0.12
        img = cv2.GaussianBlur(img, (0, 0), 1.6 * S)
        img = 0.04 + img * 0.9
        img = img * np.array([0.90, 1.0, 1.06], np.float32)
        img *= e["vig"] * (0.97 + 0.03 * np.sin(n * 2.1))
        img += e["grain"][n % 10] * 0.065
    elif world == "sim":
        r, g, b = img[..., 0], img[..., 1], img[..., 2]
        amber = np.clip((r - b - 0.12) * 4, 0, 1) * np.clip((r - g) * 6, 0, 1)
        img = lum + (img - lum) * (0.55 + 0.4 * amber)[..., None]
        img = np.clip((img - 0.03) / 0.97, 0, 1) ** 1.08  # restore some contrast after the model's haze
        img = 0.025 + img * 0.975
        small = cv2.resize(img, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        bloom = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR)
        img = 1 - (1 - img) * (1 - np.clip(bloom - 0.45, 0, 1) * 0.45)
        img = img * np.array([0.98, 1.0, 1.02], np.float32)
        img += e["grain"][n % 10] * 0.022
    return np.clip(img, 0, 1)


def sim_edges(img, n):
    """Dissolve the frame edges into pale voxels, so a clip that drifts toward realism still reads as virtual."""
    e = fx()
    if "edge" not in e:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.minimum(np.minimum(xx, W - 1 - xx) / W, np.minimum(yy, H - 1 - yy) / H * 0.9)
        e["edge"] = np.clip(1 - d / 0.075, 0, 1) ** 2.0
    blocks = []
    for k, size in enumerate((10, 22)):
        # coarse random cells, re-rolled a few times per second, scaled up without smoothing to read as voxels
        rng = np.random.default_rng(n // 5 * 7 + k)
        cell = rng.random((H // size + 1, W // size + 1)).astype(np.float32)
        blocks.append(cv2.resize(cell, (W // size * size + size, H // size * size + size),
                                 interpolation=cv2.INTER_NEAREST)[:H, :W])
    noise = 0.6 * blocks[0] + 0.4 * blocks[1]
    m = (np.clip((e["edge"] * 1.2 - noise * 0.7) * 2.0, 0, 1) * 0.6)[..., None]
    return img * (1 - m) + np.array([0.94, 0.96, 0.97], np.float32) * m


def glitch(img, amount, seed):
    if amount <= 0.01:
        return img
    rng = np.random.default_rng(seed)
    out = img.copy()
    k = int(amount * 30 * S) + 1
    out[..., 0] = np.roll(img[..., 0], k, axis=1)
    out[..., 2] = np.roll(img[..., 2], -k, axis=1)
    for _ in range(int(amount * 16)):
        y = rng.integers(0, H - 10)
        h = int(rng.integers(6, 90) * S) + 2
        out[y:y + h] = np.roll(out[y:y + h], int(rng.normal(0, 220 * S * amount)), axis=1)
    for _ in range(int(amount * 10)):  # pixelated blocks
        bw, bh = int(rng.integers(60, 340) * S), int(rng.integers(20, 120) * S)
        x, y = rng.integers(0, W - bw), rng.integers(0, H - bh)
        blk = out[y:y + bh, x:x + bw]
        out[y:y + bh, x:x + bw] = cv2.resize(cv2.resize(blk, (max(1, bw // 24), max(1, bh // 24))), (bw, bh),
                                             interpolation=cv2.INTER_NEAREST)
    out[::3] *= 1 - 0.25 * amount
    return out


# ---------------------------------------------------------------------------- sources
class Source:
    """Sequential frame reader for one shot's clip, or a slow push-in on its key frame."""

    def __init__(self, shot):
        self.shot = shot
        self.path = os.path.join(WORK, "clips", f"{shot['id']}.mp4")
        retimed = os.path.join(WORK, "retimed", f"{shot['id']}.mp4")
        if os.path.exists(retimed) and os.path.exists(self.path) and                 os.path.getmtime(retimed) > os.path.getmtime(self.path):
            self.path = retimed  # motion-interpolated to the shot's length by retime.py
        self.cap, self.idx, self.frame, self.still = None, -1, None, None
        if os.path.exists(self.path) and not shot.get("still"):
            self.cap = cv2.VideoCapture(self.path)
            self.fps = self.cap.get(cv2.CAP_PROP_FPS) or FPS
            self.count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        elif shot["world"] != "black":
            im = cv2.imread(os.path.join(WORK, "frames", f"{shot['id']}.png"))[..., ::-1]
            self.still = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    def get(self, local):
        if self.shot["world"] == "black":
            return np.zeros((H, W, 3), np.float32)
        if self.cap is None:
            z = 1.0 + 0.05 * local / max(self.shot["dur"], 1)
            M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
            return cv2.warpAffine(self.still, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        clip_len = self.count / self.fps
        if clip_len < self.shot["dur"] + 0.85:
            # short (anchored) clips are slowed to cover the shot plus the next shot's transition
            local *= clip_len / (self.shot["dur"] + 0.9)
        want = min(self.count - 1, max(0, int(local * self.fps)))
        if want < self.idx:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, want)
            self.idx = want - 1
        while self.idx < want:
            ok, fr = self.cap.read()
            if not ok:
                break
            self.idx += 1
            self.frame = fr
        fr = self.frame
        if fr.shape[0] != H:
            fr = cv2.resize(fr, (W, H), interpolation=cv2.INTER_AREA)
        return fr[..., ::-1].astype(np.float32) / 255.0


_src = {}


def source(i):
    if i not in _src:
        _src[i] = Source(SHOTS[i])
    return _src[i]


def shot_frame(i, local, n):
    img = grade(source(i).get(local), SHOTS[i]["world"], n)
    if SHOTS[i]["world"] == "sim" and SHOTS[i]["id"] not in ("S01", "S43"):
        img = sim_edges(img, n)
    return img


def frame(n):
    gt = n / FPS
    i = bisect.bisect_right(STARTS, gt) - 1
    shot = SHOTS[i]
    local = gt - shot["t"]
    img = shot_frame(i, local, n)
    xd = XDUR[shot["xin"]]
    if i == 0 and local < 1.8:
        img *= local / 1.8  # open from black
    elif i > 0 and local < xd:
        p = local / xd
        prev = shot_frame(i - 1, SHOTS[i - 1]["dur"] + local, n)
        if shot["xin"] == "dissolve":
            img = prev * (1 - p) + img * p
        elif shot["xin"] == "white":
            img = prev + (1 - prev) * (p * 2) if p < 0.5 else 1 + (img - 1) * ((p - 0.5) * 2)
        elif shot["xin"] == "glitch":
            base = prev if p < 0.5 else img
            img = glitch(base, 1 - abs(2 * p - 1) * 0.8, n)
    elif shot["world"] in ("real", "sim") and shot["id"] not in ("S01", "S43"):
        # rare two-frame blips: the simulation is never quite stable
        if np.random.default_rng(n // 2 + 1000).random() < 0.012:
            img = glitch(img, 0.3, n)
    overlays(img, gt, shot, local)
    return np.clip(img, 0, 1)


# ---------------------------------------------------------------------------- output
def render_range(args):
    n0, n1, out, height = args
    setup(height)
    _src.clear()
    _tcache.clear()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p",
           "-x264-params", "aq-mode=3", out + ".part.mp4"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write((frame(n) * 255 + 0.5).astype(np.uint8).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg failed on {os.path.basename(out)}")
    os.replace(out + ".part.mp4", out)  # only complete segments get the final name
    return out


_newest_input = None


def segment_ok(path, frames):
    """A finished segment exists, is newer than the storyboard and every source clip, and has the expected
    frame count. (render.py itself is not an input here: edit it, and delete work/segments if the picture
    would change.)"""
    global _newest_input
    if not os.path.exists(path):
        return False
    if _newest_input is None:
        inputs = [os.path.join(WORK, "shots.json")] + glob.glob(os.path.join(WORK, "clips", "*.mp4")) +             glob.glob(os.path.join(WORK, "retimed", "*.mp4"))
        _newest_input = max(os.path.getmtime(p) for p in inputs)
    if os.path.getmtime(path) < _newest_input:
        return False
    got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return got.strip().isdigit() and int(got) == frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", nargs="+", type=float)
    ap.add_argument("--preview", nargs=2, type=float)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--height", type=int, default=1440)
    ap.add_argument("--resume", action="store_true", help="keep complete segments, render only the rest")
    a = ap.parse_args()
    setup(a.height)
    song = os.path.join(WORK, "song.wav")
    if a.still:
        os.makedirs(os.path.join(WORK, "stills"), exist_ok=True)
        for t in a.still:
            out = os.path.join(WORK, "stills", f"{t:07.2f}.jpg")
            cv2.imwrite(out, (frame(int(round(t * FPS)))[..., ::-1] * 255).astype(np.uint8),
                        [cv2.IMWRITE_JPEG_QUALITY, 92])
            print(out)
        return
    seg_dir = os.path.join(WORK, "segments")
    os.makedirs(seg_dir, exist_ok=True)
    if a.preview:
        t0, t1 = a.preview
        tmp = render_range((int(t0 * FPS), int(t1 * FPS), os.path.join(seg_dir, "preview.mp4"), a.height))
        out = os.path.join(WORK, f"preview_{t0:g}_{t1:g}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-ss", str(t0), "-t", str(t1 - t0), "-i", song,
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", out], check=True)
        print(out)
        return
    jobs = []
    for i, s in enumerate(SHOTS):
        n0, n1 = int(round(s["t"] * FPS)), int(round((s["end"]) * FPS))
        jobs.append((n0, n1, os.path.join(seg_dir, f"{i:02d}_{s['id']}.mp4"), a.height))
    jobs.sort(key=lambda j: j[0] - j[1])  # longest first for better packing
    todo = [j for j in jobs if not (a.resume and segment_ok(j[2], j[1] - j[0]))]
    if a.resume:
        print(f"resume: {len(jobs) - len(todo)} complete segments kept, {len(todo)} to render", flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        for out in ex.map(render_range, todo):
            print("segment", os.path.basename(out), flush=True)
    lst = os.path.join(seg_dir, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.basename(j[2])}'\n" for j in sorted(jobs)))
    final = os.path.join(ROOT, f"賽勒斯的愛_MV_{a.height}p.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", song,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest",
                    "-movflags", "+faststart", final], check=True)
    print(final)


if __name__ == "__main__":
    main()
