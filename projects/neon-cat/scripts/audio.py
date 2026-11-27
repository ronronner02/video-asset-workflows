"""Cut the music for the video from the stage recording: work/music.wav.

usage: audio.py                                  (cut from work/shots.json)
       audio.py <song_t0> <beats> <hold> <out>   (any cut, e.g. the motion-transfer chorus)

The climax runs from SONG_T0 for 80 beats (pre-chorus, rap, chorus, post-chorus). It ends on the final "neon", so
the second verse that follows in the recording is cut off. The last beat rings out instead through a synthetic
reverb tail under the end card.
"""
import json, os, subprocess, sys
import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "..", "..", "assets", "reference", "01eadc9f5334d36c01037001a16dd04309_258.mp4")
SR = 48000


def main():
    if len(sys.argv) == 5:
        beat, t0, n, hold, dst = 0.4617, float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    else:
        cfg = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
        beat, t0, n, hold = cfg["beat"], cfg["song_t0"], cfg["beats"], cfg["end_hold"]
        dst = os.path.join(ROOT, "work", "music.wav")
    raw = os.path.join(ROOT, "work", "audio", "cut_raw.wav")
    dur = n * beat
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0 - 0.05:.3f}", "-t", f"{dur + 0.25:.3f}", "-i", SRC,
                    "-vn", "-ac", "2", "-ar", str(SR), raw], check=True)
    x, _ = sf.read(raw)
    x = x[int(0.05 * SR):]                      # drop the safety pre-roll
    main = x[:int(dur * SR)].copy()
    main[:int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[:, None]
    fo = int(0.03 * SR)
    main[-fo:] *= np.linspace(1, 0, fo)[:, None]
    # reverb tail: the last beat convolved with decaying noise, starting where the cut ends
    last = x[int((dur - beat) * SR):int(dur * SR)]
    tail_len = int((hold + 0.6) * SR)
    rng = np.random.default_rng(7)
    t = np.arange(tail_len) / SR
    ir = rng.standard_normal((tail_len, 2)) * np.exp(-t / 0.55)[:, None]
    ir[:, 1] = np.roll(ir[:, 1], 211)
    wet = np.stack([np.convolve(last[:, c], ir[:, c])[:tail_len + len(last)] for c in range(2)], 1)
    wet = np.pad(wet, ((0, 1), (0, 0)))[len(last):len(last) + tail_len]
    wet *= 0.5 * np.abs(main).max() / (np.abs(wet).max() + 1e-9)
    wet *= np.linspace(1, 0, tail_len)[:, None] ** 1.5
    out = np.concatenate([main, np.zeros((tail_len, 2))])
    out[len(main) - int(0.02 * SR):len(main) - int(0.02 * SR) + tail_len] += wet
    out = out[:int((dur + hold) * SR)]
    out *= 0.97 / np.abs(out).max()
    sf.write(dst, out.astype(np.float32), SR)
    print(f"{os.path.basename(dst)} {len(out) / SR:.2f} s")


if __name__ == "__main__":
    main()
