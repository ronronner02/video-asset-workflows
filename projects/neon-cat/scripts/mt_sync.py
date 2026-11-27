"""Measure each motion-transfer clip's lag behind its skeleton -> work/mt_lag.json.

The generated dance can trail the skeleton that drove it. The script compares motion-energy curves: optical-flow
energy of the clip (motion.energy) and joint speed of the skeleton (body points of work/pose/chorus.npz over the
clip's 5 s window). It takes the shift in [-0.25, 1.1] s with the best normalised correlation. render_mt.py plays
each clip from that offset, so the moves land where the skeleton (and so the music) has them.
usage: mt_sync.py [k ...]
"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motion  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT, PHRASE, FPS = 0.4617, 8, 24
LAGS = np.arange(-6, 27)          # frames at 24 fps
PRIOR = 0.6


def z(x):
    x = np.convolve(x, np.ones(3) / 3, "same")
    return (x - x.mean()) / (x.std() + 1e-9)


def main():
    d = np.load(os.path.join(ROOT, "work", "pose", "chorus.npz"))
    K = d["k"][:, :17]
    path = os.path.join(ROOT, "work", "mt_lag.json")
    lag = json.load(open(path)) if os.path.exists(path) else {}
    ks = [int(a) for a in sys.argv[1:]] or range(6)
    for k in ks:
        clip = os.path.join(ROOT, "work", "clips_mt", f"C{k}.mp4")
        if not os.path.exists(clip):
            continue
        e, fps = motion.energy(clip)
        a = int(round(k * PHRASE * BEAT * FPS))
        sk = np.r_[0, np.linalg.norm(np.diff(K[a:a + len(e)], axis=0), axis=2).mean(1)]
        n = min(len(e), len(sk))
        ce, cs = z(e[:n]), z(sk[:n])
        best, best_v = 0, -9
        for L in LAGS:   # clip(t + L) ~ skeleton(t)
            if L >= 0:
                v = np.mean(ce[L:n] * cs[:n - L])
            else:
                v = np.mean(ce[:n + L] * cs[-L:n])
            v -= 0.25 * abs(L / FPS - PRIOR)   # the model's lag is ~0.6 s; prefer it over a distant twin peak
            if v > best_v:
                best, best_v = L, v
        lag[f"C{k}"] = dict(lag=round(best / FPS, 3), corr=round(float(best_v), 3),
                            corr0=round(float(np.mean(ce * cs)), 3))
        print(f"C{k}: lag {best / FPS:+.2f}s corr {best_v:.2f} (at 0: {np.mean(ce * cs):.2f})", flush=True)
    json.dump(lag, open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
