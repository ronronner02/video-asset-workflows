"""Edit, grade and finish the MV from the H3 clips (work/clips) and the storyboard (work/shots.json).

usage: render.py                      full render -> 世一_MV_1440p.mp4
       render.py --still 60.5 120    graded single frames (song seconds) -> work/stills/
       render.py --preview 40 70     a short clip with audio -> work/preview_40_70.mp4
       options: --workers N (default 4), --height 1440|1080, --resume
Shots whose clip is missing fall back to their key frame with a slow push-in, so previews work early.
"""
import argparse, bisect, glob, json, os, subprocess
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
FONTS = os.path.join(ROOT, "..", "..", "shared", "fonts")
FPS = 24
FONT_ZH = os.path.join(FONTS, "LXGWWenKaiTC-Medium.ttf")
FONT_TITLE_EN = os.path.join(FONTS, "Cinzel.ttf")
FONT_EN = "C:/Windows/Fonts/seguisb.ttf"
XDUR = {"cut": 0.0, "dissolve": 0.7, "white": 0.9, "flash": 0.4}
GOLD = np.array([1.0, 0.86, 0.55], np.float32)
# Kiri T's verse: her lines get a warmer tint so the two voices read differently.
HER_VERSE = (105.0, 146.0)

DATA = json.load(open(os.path.join(WORK, "shots.json"), encoding="utf-8"))
SHOTS, LYRICS, END = DATA["shots"], DATA["lyrics"], DATA["end"]
STARTS = [s["t"] for s in SHOTS]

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


def band(lines, h, shadow=True):
    """Render centred text lines into a full-width mask band of height h; returns (text, shadow) float32 arrays."""
    im = Image.new("L", (W, int(h * S)), 0)
    d = ImageDraw.Draw(im)
    for text, fpath, size, y, tracking in lines:
        if text:
            draw_tracked(d, W / 2, y * S, text, font(fpath, size), tracking)
    m = np.asarray(im).astype(np.float32) / 255.0
    sh = None
    if shadow:
        k = max(3, int(13 * S) | 1)
        sh = np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((k, k), np.uint8)), (0, 0), 12 * S) * 1.3, 0, 1)
    return m, sh


def put(img, layer, x0, y0, alpha, color, shadow_strength=0.55):
    m, sh = layer
    h, w = m.shape
    reg = img[y0:y0 + h, x0:x0 + w]
    if sh is not None and shadow_strength > 0:
        reg *= 1 - (sh * (shadow_strength * alpha))[..., None]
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
    return band([(l["zh"], FONT_ZH, 58, 18, 5), (l["en"], FONT_EN, 33, 104, 0.6)], 160)


def fade(t, t0, t1, fin=0.35, fout=0.35):
    if t < t0 or t > t1:
        return 0.0
    return float(min(1.0, (t - t0) / fin, (t1 - t) / fout))


def scrim(cy, ry):
    """Soft dark ellipse behind a title card, so thin type reads over a busy frame."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = ((xx - W / 2) / (W * 0.36)) ** 2 + ((yy - cy * H) / (ry * H)) ** 2
    return np.exp(-d * 1.6)[..., None].astype(np.float32)


def overlays(img, gt, shot, local):
    a = fade(gt, 1.0, 8.4, 1.0, 0.9)
    if a > 0:
        img *= 1 - 0.55 * a * cached("title_scrim", lambda: scrim(0.40, 0.26))
        lay = cached("title", lambda: band([("世一", FONT_ZH, 230, 0, 48),
                                            ("不可一世", FONT_ZH, 54, 278, 30),
                                            ("THE ONE FOR U", FONT_TITLE_EN, 42, 368, 18),
                                            ("MC 張天賦  feat.  Kiri T", FONT_ZH, 36, 444, 6)], 500))
        put(img, lay, 0, int(H * 0.21), a, (1.0, 0.88, 0.58), 0.9)
    if shot["id"] == SHOTS[-1]["id"]:
        a = fade(gt, END - 6.0, END + 1, 1.4, 1.0)
        if a > 0:
            img *= 1 - 0.55 * a * cached("end_scrim", lambda: scrim(0.42, 0.22))
            lay = cached("end", lambda: band([("世一", FONT_ZH, 120, 0, 28),
                                              ("THE ONE FOR U", FONT_TITLE_EN, 28, 160, 12),
                                              ("MC 張天賦  feat.  Kiri T", FONT_ZH, 28, 214, 6),
                                              ("詞 黃偉文    曲 馮允謙 / 陳考威 / JNYBeatz / Kiri T", FONT_ZH, 22,
                                               272, 3)], 320))
            put(img, lay, 0, int(H * 0.30), a, (1.0, 0.92, 0.70), 0.9)
    for i, l in enumerate(LYRICS):
        if l["t"] >= END - 6.5:
            continue  # the end card takes over
        a = fade(gt, l["t"] - 0.05, l["end"], 0.25, 0.35)
        if a > 0:
            lay = cached(("lyr", i), lambda: lyric_layer(i))
            her = HER_VERSE[0] <= l["t"] < HER_VERSE[1]
            put(img, lay, 0, H - int(226 * S), a, (1.0, 0.86, 0.80) if her else (0.99, 0.97, 0.92), 0.95)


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


def bloom(img, thresh, amount, tint):
    small = cv2.resize(img, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    b = cv2.resize(cv2.GaussianBlur(small, (0, 0), 5), (W, H), interpolation=cv2.INTER_LINEAR)
    b = np.clip(b - thresh, 0, 1) * amount * tint
    return 1 - (1 - img) * (1 - b)


def grade(img, world, n):
    e = fx()
    lum = (img @ LUMA)[..., None]
    if world == "day":  # warm Portra: lifted blacks, warm highlights, teal shadows
        img = lum + (img - lum) * 0.92
        img = 0.03 + img * 0.955
        img = img + np.array([0.035, 0.012, -0.025], np.float32) * lum \
            + np.array([-0.012, 0.010, 0.022], np.float32) * (1 - lum)
        img *= 1 - (1 - e["vig"]) * 0.55
        img += e["grain"][n % 10] * 0.030
    elif world == "stage":  # theatrical: contrast, gold highlights, deep red-amber shadows
        img = np.clip((img - 0.035) / 0.965, 0, 1) ** 1.08
        img = img * np.array([1.05, 0.99, 0.88], np.float32) + np.array([0.02, 0.0, -0.01], np.float32) * (1 - lum)
        img = bloom(img, 0.55, 0.55, GOLD)
        img *= e["vig"]
        img += e["grain"][n % 10] * 0.025
    elif world == "cosmos":  # navy night, gold starlight
        img = np.clip(img, 0, 1) ** 1.05
        img = img * (np.array([0.94, 0.97, 1.08], np.float32) * (1 - lum) + np.array([1.04, 1.0, 0.92], np.float32)
                     * lum)
        img = bloom(img, 0.5, 0.6, GOLD)
        img *= 1 - (1 - e["vig"]) * 0.8
        img += e["grain"][n % 10] * 0.020
    return np.clip(img, 0, 1)


def glitter(img, gt, seed):
    """Slowly falling, twinkling gold flecks over ceremony shots (drawn per frame, never cached)."""
    rng = np.random.default_rng(seed)
    k = 90
    x0, y0 = rng.random(k) * W, rng.random(k) * H
    speed = (0.04 + rng.random(k) * 0.08) * H
    sway, ph, size = (8 + rng.random(k) * 22) * S, rng.random(k) * 6.28, 1.2 + rng.random(k) * 2.6
    mask = np.zeros((H, W), np.float32)
    ys = (y0 + gt * speed) % H
    xs = x0 + np.sin(gt * 1.3 + ph) * sway
    tw = 0.45 + 0.55 * np.abs(np.sin(gt * 5.0 + ph * 3))
    for x, y, r, b in zip(xs, ys, size, tw):
        cv2.circle(mask, (int(x), int(y)), max(1, int(r * S + 0.5)), float(b), -1, cv2.LINE_AA)
    mask = mask + cv2.GaussianBlur(mask, (0, 0), 4 * S) * 1.5
    m = np.clip(mask, 0, 1)[..., None] * 0.8
    return img * (1 - m) + GOLD * m


# ---------------------------------------------------------------------------- sources
class Source:
    """Sequential frame reader for one shot's clip, or a slow push-in on its key frame."""

    def __init__(self, shot):
        self.shot = shot
        self.path = os.path.join(WORK, "clips", f"{shot['id']}.mp4")
        retimed = os.path.join(WORK, "retimed", f"{shot['id']}.mp4")
        if os.path.exists(retimed) and os.path.exists(self.path) and \
                os.path.getmtime(retimed) > os.path.getmtime(self.path):
            self.path = retimed  # motion-interpolated to the shot's length by retime.py
        self.cap, self.idx, self.frame, self.still = None, -1, None, None
        if os.path.exists(self.path):
            self.cap = cv2.VideoCapture(self.path)
            self.fps = self.cap.get(cv2.CAP_PROP_FPS) or FPS
            self.count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        else:
            im = cv2.imread(os.path.join(WORK, "frames", f"{shot['id']}.png"))[..., ::-1]
            self.still = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    def get(self, local):
        if self.cap is None:
            z = 1.0 + 0.05 * local / max(self.shot["dur"], 1)
            M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
            return cv2.warpAffine(self.still, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        clip_len = self.count / self.fps
        if clip_len < self.shot["dur"] + 0.85:
            # short clips are slowed to cover the shot plus the next shot's transition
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
    if SHOTS[i]["world"] == "stage":
        img = glitter(img, SHOTS[i]["t"] + local, i)
    return img


def frame(n):
    gt = n / FPS
    i = bisect.bisect_right(STARTS, gt) - 1
    shot = SHOTS[i]
    local = gt - shot["t"]
    img = shot_frame(i, local, n)
    xd = XDUR[shot["xin"]]
    if i == 0 and local < 1.2:
        img *= local / 1.2  # open from black
    elif i > 0 and local < xd:
        p = local / xd
        prev = shot_frame(i - 1, SHOTS[i - 1]["dur"] + local, n)
        if shot["xin"] == "dissolve":
            img = prev * (1 - p) + img * p
        elif shot["xin"] in ("white", "flash"):
            # white: a full white-out; flash: a quick warm gold flash into a ceremony moment
            peak = np.float32(1.0) if shot["xin"] == "white" else GOLD
            k = p * 2 if p < 0.5 else (1 - p) * 2
            base = prev if p < 0.5 else img
            img = base + (peak - base) * (k ** 0.8 * (1.0 if shot["xin"] == "white" else 0.85))
    if gt > END - 1.6:
        img *= max(0.0, (END - gt) / 1.6)  # fade to black at the very end
    overlays(img, gt, shot, local)
    return np.clip(img, 0, 1)


# ---------------------------------------------------------------------------- output
def render_range(args):
    n0, n1, out, height = args
    setup(height)
    _src.clear()
    _tcache.clear()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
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
        inputs = [os.path.join(WORK, "shots.json")] + glob.glob(os.path.join(WORK, "clips", "*.mp4")) + \
            glob.glob(os.path.join(WORK, "retimed", "*.mp4"))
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
        n0, n1 = int(round(s["t"] * FPS)), int(round(s["end"] * FPS))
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
    final = os.path.join(ROOT, f"世一_MV_{a.height}p.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", song,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest",
                    "-movflags", "+faststart", final], check=True)
    print(final)


if __name__ == "__main__":
    main()
