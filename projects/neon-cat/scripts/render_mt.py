"""Render the motion-transfer cut: Daju_NEON_chorus_1080x1920.mp4.

usage: render_mt.py                     full render
       render_mt.py --still 1.0 18.5    frames to work/stills/
       render_mt.py --preview 0 8       work/preview_mt.mp4 with sound
Clip C<k> (mt_gen.py) plays 1:1 from phrase k's downbeat: the skeleton that drove it is in time with the music.
The generated dance trails its skeleton by about 0.6 s, so each clip is read ahead by its lag from mt_sync.py. Cuts fall on the downbeats (hard cuts), and each clip is scaled to C0's framing of Daju. After the last beat,
C5 keeps playing under the neon logo end card (freezing if it runs out). Light FX come from render.py: a pulse on
every beat, a burst on the first chorus downbeat, a zoom punch at the post-chorus, and strobes on "Flashing neon".
"""
import json, os, subprocess, sys
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402  (bloom, zoom, vignette, beat_env, end_card)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = R.W, R.H, 30
BEAT, PHRASE, NCLIP = 0.4617, 8, 6
NB = PHRASE * NCLIP               # 48 beats: chorus (0-31) + post-chorus "Flashing neon" (32-47)
HOLD = 1.5
TOTAL = NB * BEAT + HOLD
SONG_T0 = 59.61
R.NB, R.BEAT = NB, BEAT           # the end card starts after beat NB
XF = 0                            # hard cut on the downbeat (a crossfade ghosts two takes of one pose)
OUT = os.path.join(ROOT, "Daju_NEON_chorus_1080x1920.mp4")
STROBE = range(32, 48)
_lag = os.path.join(ROOT, "work", "mt_lag.json")
LAG = json.load(open(_lag)) if os.path.exists(_lag) else {}
# Daju's framing per clip (median orange-mask box: feet line, height, centre), from the QC pass. Every clip is
# scaled about his feet to C0's framing so his size and position do not jump at the cuts.
_fr = os.path.join(ROOT, "work", "mt_frame.json")
FRAMING = json.load(open(_fr)) if os.path.exists(_fr) else {}
# Chained take (mt_chain.py): link k takes over at its cut beat and is read at t - start + lag. Chained links share
# framing (each starts on its predecessor's frame), so the per-clip framing correction is not applied to them.
_ch = os.path.join(ROOT, "work", "mt_chain.json")
CHAIN = json.load(open(_ch)) if os.path.exists(_ch) else {}
CHAIN = [CHAIN[str(i)] for i in range(len(CHAIN)) if str(i) in CHAIN and
         os.path.exists(os.path.join(ROOT, "work", "clips_mt", CHAIN[str(i)]["file"]))]
if len(CHAIN) < 2:
    CHAIN = []
# Edit decision (mt_edit.py) takes precedence: per-beat clip choice from all ten takes, with framing switches.
_ed = os.path.join(ROOT, "work", "mt_edit.json")
EDIT = json.load(open(_ed))["segments"] if os.path.exists(_ed) else []
PUNCH_Z, PUNCH_Y = 1.25, 0.40       # punch-in framing: zoom about Daju's upper body
PUNCH = {0: 1.08, 32: 1.08}


class Clips:
    def __init__(self):
        self.cache = {}

    def get(self, k):
        if k not in self.cache:
            while len(self.cache) >= 3:
                self.cache.pop(next(iter(self.cache)))
            name = k if isinstance(k, str) else (CHAIN[k]["file"] if CHAIN else f"C{k}.mp4")
            cap = cv2.VideoCapture(os.path.join(ROOT, "work", "clips_mt", name))
            fr = []
            while True:
                ok, f = cap.read()
                if not ok:
                    break
                fr.append(cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA))
            if FRAMING and str(k) in FRAMING and not CHAIN and not EDIT:
                ref, me = FRAMING["0"], FRAMING[str(k)]
                sc = ref["height"] / me["height"]
                M = np.float32([[sc, 0, ref["cx"] - sc * me["cx"]], [0, sc, ref["bottom"] - sc * me["bottom"]]])
                fr = [cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                      for f in fr]
            self.cache[k] = (fr, cap.get(cv2.CAP_PROP_FPS) or 24)
        return self.cache[k]

    def at(self, k, lt):
        """Frame of clip k at skeleton time lt, shifted by the clip's measured lag (mt_sync.py)."""
        fr, fps = self.get(k)
        if CHAIN:
            lt = lt - CHAIN[k]["start"] + CHAIN[k]["lag"]      # lt is output time in chain mode
        else:
            lt += LAG.get(f"C{k}", {}).get("lag", 0.0)
        return fr[int(np.clip(round(lt * fps), 0, len(fr) - 1))]


def frame(t, clips):
    if EDIT:
        seg = [s for s in EDIT if s["from_beat"] * BEAT <= t + 1e-6][-1]
        fr, fps = clips.get(seg["file"])
        c = t - seg["start"] + seg["lag"]
        img = fr[int(np.clip(round(c * fps), 0, len(fr) - 1))]
        if seg["framing"] == "punch":
            M = cv2.getRotationMatrix2D((W / 2, H * PUNCH_Y), 0, PUNCH_Z)
            img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return finish(img, t)
    if CHAIN:
        k = max(i for i, l in enumerate(CHAIN) if l["cut_beat"] * BEAT <= t + 1e-6)
        img = clips.at(k, t)
        return finish(img, t)
    k = min(int(t // (PHRASE * BEAT)), NCLIP - 1)
    lt = t - k * PHRASE * BEAT
    img = clips.at(k, lt)
    # crossfade into the next clip over the frames just before its downbeat
    nxt = (k + 1) * PHRASE * BEAT
    if k + 1 < NCLIP and nxt - t < XF / FPS:
        a = 1 - (nxt - t) * FPS / (XF + 1)
        img = cv2.addWeighted(img, 1 - a, clips.at(k + 1, t - nxt), a, 0)
    return finish(img, t)


def finish(img, t):
    b = t / BEAT
    z = 1.0
    for kb, amt in PUNCH.items():
        dt = (b - kb) * BEAT
        if 0 <= dt < 0.35:
            z = max(z, 1 + (amt - 1) * np.exp(-dt / 0.1))
    img = R.zoom(img, z)
    on_beat = R.beat_env(t, range(0, NB), 0.12)
    on_bar = R.beat_env(t, range(0, NB, 4), 0.2)
    drop = R.beat_env(t, [0], 0.25)
    strobe = R.beat_env(t, STROBE, 0.05)
    out = R.bloom(img, 0.16 + 0.22 * on_bar + 0.7 * drop + 0.45 * strobe)
    out *= 1 + 0.035 * on_beat + 0.05 * on_bar + 0.25 * strobe
    out += 255 * (0.30 * drop + 0.18 * strobe) * np.array([1.0, 0.97, 0.95], np.float32)
    out *= R.vignette()
    out = R.end_card(out, t)
    knee = 210.0
    over = np.maximum(out - knee, 0)
    out = np.where(out > knee, knee + 45 * (1 - np.exp(-over / 45)), out)
    return np.clip(out, 0, 255).astype(np.uint8)


def music():
    """Music: the stage audio from SONG_T0 for NB beats, ringing out under the end card (audio.py's method)."""
    path = os.path.join(ROOT, "work", "music_mt.wav")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "audio.py"), str(SONG_T0), str(NB),
                    str(HOLD), path], check=True)
    return path


def main():
    a = sys.argv[1:]
    clips = Clips()
    if a and a[0] == "--still":
        os.makedirs(os.path.join(ROOT, "work", "stills"), exist_ok=True)
        for s in a[1:]:
            cv2.imwrite(os.path.join(ROOT, "work", "stills", f"mt_{float(s):06.2f}.jpg"), frame(float(s), clips),
                        [cv2.IMWRITE_JPEG_QUALITY, 92])
        return
    t_a, t_b, out = 0.0, TOTAL, OUT
    if a and a[0] == "--preview":
        t_a, t_b, out = float(a[1]), float(a[2]), os.path.join(ROOT, "work", "preview_mt.mp4")
    wav = music()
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
    print("wrote", out)


if __name__ == "__main__":
    main()
