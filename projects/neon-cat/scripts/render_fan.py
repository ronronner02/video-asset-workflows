"""Render the fan-choreography cut: Daju_NEON_1080x1920.mp4 (replaces the earlier versions' output name).

usage: render_fan.py                    full render
       render_fan.py --still 3.2 12     frames to work/stills/fan_<t>.jpg
       render_fan.py --preview 0 8      work/preview_fan.mp4 with sound
Inputs: work/fan_edit.json (fan_edit.py), work/clips_fan/F<k>.mp4, the fan video's audio.

Picture: the edit's clip per beat interval, read at clip time t + PRE - start + lag. Framing: "full", or a
punch-in where the edit switched camera. On top of that a virtual camera keeps the picture moving: a slow push-in
through each segment, a zoom punch on every bar's downbeat, and a gentle sway. Light follows the music (render.py's
bloom, beat pulse, strobes on the last two bars). The take ends on the neon 开心大桔 logo while the last beat rings
out.
"""
import json, os, subprocess, sys
import cv2
import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = R.W, R.H, 30
ED = json.load(open(os.path.join(ROOT, "work", "fan_edit.json")))
SEGS, PRE, BEAT, B0, MUSIC, HOLD = ED["segments"], ED["pre"], ED["beat"], ED["b0"], ED["music"], ED["hold"]
TOTAL = MUSIC + HOLD
# framing alternates at every cut (a cut on the action between two "cameras"); the finale is a full shot
for _i, _s in enumerate(SEGS):
    _s["framing"] = "full" if (_i % 2 == 0 or _i == len(SEGS) - 1) else "punch"
BEATS = list(np.arange(B0, MUSIC, BEAT))
BAR0 = 0                   # which beat (mod 4) is the bar's downbeat; set from the onset strength in music()
R.NB, R.BEAT = MUSIC / BEAT, BEAT      # render.end_card starts at NB * BEAT = MUSIC
OUT = os.path.join(ROOT, "Daju_NEON_1080x1920.mp4")
SRC_AUDIO = os.path.join(ROOT, "..", "..", "assets", "reference", "video_Neon A2O lite 王炸..._0.mp4")
PUNCH_Z, PUNCH_Y = 1.28, 0.42


class Clips:
    def __init__(self):
        self.cache = {}

    def get(self, name):
        if name not in self.cache:
            while len(self.cache) >= 2:
                self.cache.pop(next(iter(self.cache)))
            cap = cv2.VideoCapture(os.path.join(ROOT, "work", "clips_fan", name))
            fr = []
            while True:
                ok, f = cap.read()
                if not ok:
                    break
                fr.append(cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA))
            self.cache[name] = (fr, cap.get(cv2.CAP_PROP_FPS) or 24)
        return self.cache[name]


def env(t, times, decay):
    v = 0.0
    for x in times:
        if 0 <= t - x < 6 * decay:
            v = max(v, np.exp(-(t - x) / decay))
    return v


def camera(t, seg, nxt_t):
    """Zoom, vertical anchor and x offset of the virtual camera at time t inside a segment."""
    base = PUNCH_Z if seg["framing"] == "punch" else 1.0
    span = max(nxt_t - seg["t"], 0.5)
    push = 1 + 0.06 * min(1.0, (t - seg["t"]) / span)        # slow push-in through the segment
    bars = [b for i, b in enumerate(BEATS) if (i - BAR0) % 4 == 0]
    punch = 1 + 0.07 * env(t, bars, 0.11)                      # kick on each bar
    sway = 14 * np.sin(2 * np.pi * t / (8 * BEAT))             # one slow sway per two bars
    return base * push * punch, (PUNCH_Y if seg["framing"] == "punch" else 0.5), sway


def frame(t, clips):
    i = max(j for j, s in enumerate(SEGS) if s["t"] <= t + 1e-6)
    seg = SEGS[i]
    nxt = SEGS[i + 1]["t"] if i + 1 < len(SEGS) else TOTAL
    fr, fps = clips.get(seg["file"])
    c = t + PRE - seg["start"] + seg["lag"]
    img = fr[int(np.clip(round(c * fps), 0, len(fr) - 1))]
    z, ay, dx = camera(t, seg, nxt)
    M = cv2.getRotationMatrix2D((W / 2, H * ay), 0, z)
    M[0, 2] += dx
    img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    bars = [b for j, b in enumerate(BEATS) if (j - BAR0) % 4 == 0]
    on_beat, on_bar = env(t, BEATS, 0.12), env(t, bars, 0.2)
    strobe_t = BEATS[-8:]
    strobe = env(t, strobe_t, 0.05)
    out = R.bloom(img, 0.16 + 0.22 * on_bar + 0.45 * strobe)
    out *= 1 + 0.035 * on_beat + 0.05 * on_bar + 0.22 * strobe
    out += 255 * 0.16 * strobe * np.array([1.0, 0.97, 0.95], np.float32)
    out *= R.vignette()
    out = R.end_card(out, t)
    knee = 210.0
    over = np.maximum(out - knee, 0)
    out = np.where(out > knee, knee + 45 * (1 - np.exp(-over / 45)), out)
    return np.clip(out, 0, 255).astype(np.uint8)


def music():
    """The fan video's track to MUSIC s, then the last beat ringing out (render.py / audio.py method)."""
    global BAR0
    raw = os.path.join(ROOT, "work", "audio", "fan.wav")
    if not os.path.exists(raw):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC_AUDIO, "-vn", "-ac", "2", "-ar", "48000", raw],
                       check=True)
    x, sr = sf.read(raw)
    # bar downbeat: the beat phase (mod 4) with the strongest low-end onsets
    mono = x.mean(1)
    e = np.array([np.abs(mono[int(b * sr):int(b * sr) + int(0.06 * sr)]).mean() for b in BEATS])
    BAR0 = int(np.argmax([e[p::4].mean() for p in range(4)]))
    main = x[:int(MUSIC * sr)].copy()
    main[-int(0.03 * sr):] *= np.linspace(1, 0, int(0.03 * sr))[:, None]
    last = x[int((MUSIC - BEAT) * sr):int(MUSIC * sr)]
    n = int((HOLD + 0.6) * sr)
    rng = np.random.default_rng(7)
    ir = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / sr / 0.55)[:, None]
    wet = np.stack([np.convolve(last[:, c], ir[:, c])[len(last):len(last) + n] for c in range(2)], 1)
    wet = np.pad(wet, ((0, n - len(wet)), (0, 0)))
    wet *= 0.5 * np.abs(main).max() / (np.abs(wet).max() + 1e-9) * np.linspace(1, 0, n)[:, None] ** 1.5
    out = np.concatenate([main, np.zeros((n, 2))])
    out[len(main):len(main) + n] += wet
    out = out[:int(TOTAL * sr)]
    out *= 0.97 / np.abs(out).max()
    path = os.path.join(ROOT, "work", "music_fan.wav")
    sf.write(path, out.astype(np.float32), sr)
    return path


def main():
    a = sys.argv[1:]
    clips = Clips()
    wav = music()
    if a and a[0] == "--still":
        os.makedirs(os.path.join(ROOT, "work", "stills"), exist_ok=True)
        for s in a[1:]:
            cv2.imwrite(os.path.join(ROOT, "work", "stills", f"fan_{float(s):06.2f}.jpg"), frame(float(s), clips),
                        [cv2.IMWRITE_JPEG_QUALITY, 92])
        return
    t_a, t_b, out = 0.0, TOTAL, OUT
    if a and a[0] == "--preview":
        t_a, t_b, out = float(a[1]), float(a[2]), os.path.join(ROOT, "work", "preview_fan.mp4")
    n = int(round((t_b - t_a) * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-ss", f"{t_a:.3f}", "-t", f"{t_b - t_a:.3f}", "-i", wav, "-c:v", "libx264", "-preset",
           "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "320k",
           "-shortest", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(t_a + i / FPS, clips).tobytes())
        if i % 150 == 0:
            print(f"  {t_a + i / FPS:6.2f}s", flush=True)
    p.stdin.close()
    p.wait()
    print("wrote", out, "bar downbeat phase", BAR0)


if __name__ == "__main__":
    main()
