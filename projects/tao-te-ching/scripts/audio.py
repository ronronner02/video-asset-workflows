"""Score edit, narration and two small cues -> work/mix.wav (48 kHz stereo).

Score: the audio track of the reference video, cut to fit under two minutes. The track repeats on a 63.78 s
cycle, so it is cut on a beat from 84.57 s straight to the matching beat at 148.35 s (chroma + MFCC similarity of
the following 3 s: 0.81, the best pair that fits). That keeps the intro, the lift at 17.08 s, the main section,
the start of the breakdown, then the last build, the near-silence (source 157.4-160.07 s -> 93.6-96.29 s in the
edit) and the outro. Nothing in the music is altered apart from the splice.

Narration clips from tts.py go in at their line times, lightly compressed with a short room reverb, and duck
the score by DUCK_DB. Cues: a soft brush swish under the title (S04) and one ink drop in the silence (S14).

usage: audio.py            (needs work/shots.json, work/lines.json and work/tts/*.wav)
"""
import glob, json, os, subprocess
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard, Reverb, HighpassFilter, Compressor, Limiter, LowShelfFilter
from scipy import ndimage, signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = glob.glob(os.path.join(ROOT, "..", "..", "assets", "reference", "video_Vibe*"))[0]
SR = 48000
CUT_A, CUT_B, XF = 84.57, 148.35, 0.06
DUCK_DB = -7.5
DATA = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
SHOT = {s["id"]: s for s in DATA["shots"]}
END = DATA["end"]
N = int(round(END * SR))
RNG = np.random.default_rng(11)


def load_ref():
    wav = os.path.join(ROOT, "work", "ref_audio.wav")
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", REF, "-vn", "-ac", "2", "-ar", str(SR), wav], check=True)
    x, sr = sf.read(wav, dtype="float32")
    assert sr == SR
    return x


def score():
    x = load_ref()
    a, b, f = int(CUT_A * SR), int(CUT_B * SR), int(XF * SR)
    # equal-power crossfade centered on both cut points
    t = np.linspace(0, np.pi / 2, 2 * f)[:, None]
    head, tail = x[:a - f], x[b + f:]
    seam = x[a - f:a + f] * np.cos(t) + x[b - f:b + f] * np.sin(t)
    y = np.concatenate([head, seam, tail])
    if len(y) < N:
        y = np.pad(y, ((0, N - len(y)), (0, 0)))
    y = y[:N]
    fade = int(2.5 * SR)
    y[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5
    return y


def swish(dur=1.6):
    """Soft brush-on-paper swish: band-passed noise with a slow swell."""
    n = int(dur * SR)
    noise = RNG.standard_normal(n).astype(np.float32)
    sos = signal.butter(2, [900, 5200], "bandpass", fs=SR, output="sos")
    s = signal.sosfilt(sos, noise)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2 * np.linspace(1, 0.4, n)
    return (s * env * 0.05).astype(np.float32)


def drop():
    """A single water/ink drop: a fast upward sine chirp with a short ring."""
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    f = 700 + 1400 * (1 - np.exp(-t / 0.012))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t / 0.045) * 0.22
    s[: int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))
    return s.astype(np.float32)


def place(buf, clip, t):
    i = int(t * SR)
    j = min(N, i + len(clip))
    if j > i:
        buf[i:j] += clip[: j - i]


def main():
    music = score()
    voice = np.zeros(N, np.float32)
    lines = json.load(open(os.path.join(ROOT, "work", "lines.json"), encoding="utf-8"))
    for ln in lines:
        x, sr = sf.read(os.path.join(ROOT, "work", "tts", f"{ln['id']}.wav"), dtype="float32")
        assert sr == SR
        place(voice, x, ln["t"])
    vchain = Pedalboard([HighpassFilter(85), LowShelfFilter(cutoff_frequency_hz=220, gain_db=1.5),
                         Compressor(threshold_db=-20, ratio=3, attack_ms=5, release_ms=120)])
    voice = vchain(voice[None, :], SR)[0]
    voice = voice / (np.abs(voice).max() + 1e-9) * 0.78
    wet = Pedalboard([Reverb(room_size=0.32, damping=0.6, wet_level=1.0, dry_level=0.0, width=0.8)])(
        np.stack([voice, voice]), SR)
    vst = np.stack([voice, voice]) + 0.13 * wet  # (2, N)

    # duck the score under speech: envelope of voice activity, smoothed (fast attack, slower release)
    act = (ndimage.maximum_filter1d(np.abs(voice), int(0.05 * SR)) > 0.02).astype(np.float32)
    act = ndimage.maximum_filter1d(act, int(0.25 * SR))  # bridge short gaps between words
    k = int(0.25 * SR)
    act = signal.fftconvolve(act, np.hanning(k) / np.hanning(k).sum(), mode="same")
    gain = 10 ** (DUCK_DB * act / 20)
    mus = music.T * gain[None, :] * 0.82

    sfx = np.zeros((2, N), np.float32)
    s4, s14 = SHOT["S04"], SHOT["S14"]
    w = swish()
    for ch, pan in ((0, 0.9), (1, 1.0)):
        buf = np.zeros(N, np.float32)
        place(buf, w * pan, s4["t0"] - 0.35)
        place(buf, drop(), s14["t0"] + 0.55)
        sfx[ch] += buf
    sfx = Pedalboard([Reverb(room_size=0.7, damping=0.4, wet_level=0.45, dry_level=0.8, width=1.0)])(sfx, SR)

    mix = (mus + vst + sfx) * 0.8
    # pedalboard's Limiter ends in a hard clipper at 0 dBFS, so leave it headroom and trim to -1 dBFS peak after
    mix = Pedalboard([Limiter(threshold_db=-3.0, release_ms=150)])(mix.astype(np.float32), SR)
    mix *= 10 ** (-1.0 / 20) / max(np.abs(mix).max(), 1e-9)
    sf.write(os.path.join(ROOT, "work", "mix.wav"), mix.T, SR, subtype="PCM_24")
    rms = 20 * np.log10(np.sqrt((mix ** 2).mean()) + 1e-9)
    print(f"mix {mix.shape[1] / SR:.2f}s rms {rms:.1f} dBFS peak {20 * np.log10(np.abs(mix).max()):.1f} dBFS")


if __name__ == "__main__":
    main()
