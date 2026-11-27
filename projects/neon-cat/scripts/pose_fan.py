"""Clean and pad the fan-video skeleton (pose.py fan ... --raw) -> work/pose/fan_pad.npz.

- body and foot points (0-22) under the confidence threshold are interpolated in time from the nearest confident
  frames, then marked confident, so limbs do not blink out during the fast spins;
- hand points (91-132) are dropped: on a cat they are noise;
- PRE seconds of the first pose are prepended and POST seconds of the last pose appended. Every generated clip
  spends its first ~0.8 s easing out of its reference picture and trails its skeleton by ~0.55 s; the lead-in
  pushes that ease-in before the music starts, and the tail covers the end-card hold.
"""
import os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS, PRE, POST, THR = 24, 1.0, 2.0, 0.35

d = np.load(os.path.join(ROOT, "work", "pose", "fan.npz"))
K, S = d["k"].copy(), d["s"].copy()
n = len(K)
for j in range(23):
    ok = S[:, j] > THR
    if ok.sum() < 2:
        continue
    idx = np.arange(n)
    for c in range(2):
        K[:, j, c] = np.interp(idx, idx[ok], K[ok, j, c])
    S[:, j] = 1.0
S[:, 23:] = 0.0
# light temporal smoothing of the interpolated body (5-frame centred mean)
Ks = K.copy()
for i in range(2, n - 2):
    Ks[i, :23] = K[i - 2:i + 3, :23].mean(0)
pre, post = int(PRE * FPS), int(POST * FPS)
K = np.concatenate([np.repeat(Ks[:1], pre, 0), Ks, np.repeat(Ks[-1:], post, 0)])
S = np.concatenate([np.repeat(S[:1], pre, 0), S, np.repeat(S[-1:], post, 0)])
np.savez(os.path.join(ROOT, "work", "pose", "fan_pad.npz"), k=K, s=S)
print("fan_pad", len(K), "frames =", len(K) / FPS, "s (video t = skeleton t -", PRE, ")")
