"""Pose-based lag of motion-transfer clips against their skeleton (replaces the energy correlation of mt_sync.py,
which cannot tell a lag of L from L + one beat because the dance repeats with the beat).

usage: mt_posesync.py <clip.mp4> <skeleton_start_s> [--json key]   -> prints the lag; with --json stores it in
       work/mt_chain.json["<key>"]["lag"] (chain links) or work/mt_lag.json["<key>"] (fresh clips C<k>)
DWPose reads Daju's arms well enough. Each frame's feature is the image-space positions of both wrists and elbows
relative to the shoulder centre, divided by shoulder width; the left/right points are ordered by image x so that
label swaps don't matter. The lag minimises the median feature distance between clip(t + L) and skeleton(t).
"""
import json, os, sys
import cv2
import numpy as np
from rtmlib import Wholebody

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 24
LAGS = np.arange(-6, 30)


def feat(k):
    sh = (k[5] + k[6]) / 2
    w = max(np.linalg.norm(k[5] - k[6]), 1e-3)
    out = []
    for a, b in ((9, 10), (7, 8)):
        p, q = sorted([k[a], k[b]], key=lambda v: v[0])
        out += list((p - sh) / w) + list((q - sh) / w)
    return np.array(out)


_MODEL = None


def clip_feats(path):
    global _MODEL
    if _MODEL is None:
        _MODEL = Wholebody(mode="balanced", backend="onnxruntime", device="cpu")
    cap = cv2.VideoCapture(path)
    F = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        k, s = _MODEL(cv2.resize(f, (540, 960)))
        if len(k) == 0:
            F.append(None)
            continue
        j = int(np.argmax([x[:17].mean() for x in s]))
        F.append(feat(k[j]) if s[j][[5, 6, 7, 8, 9, 10]].min() > 0.3 else None)
    return F


def lag_of(path, start):
    K = np.load(os.path.join(ROOT, "work", "pose", "chorus.npz"))["k"]
    F = clip_feats(path)
    a = int(round(start * FPS))
    best, best_d, table = 0, 9e9, {}
    for L in LAGS:
        d = []
        for t in range(len(F)):
            c = t + L
            if 0 <= c < len(F) and F[c] is not None and a + t < len(K):
                d.append(np.linalg.norm(F[c] - feat(K[a + t])))
        if len(d) > len(F) * 0.5:
            table[L] = float(np.median(d))
            if table[L] < best_d:
                best, best_d = L, table[L]
    return best / FPS, best_d, table


def main():
    clip, start = sys.argv[1], float(sys.argv[2])
    lag, d, table = lag_of(clip, start)
    print(" ".join(f"{L / FPS:+.2f}:{v:.2f}" for L, v in table.items() if L % 2 == 0))
    print(f"lag {lag:+.3f}s dist {d:.3f}")
    if "--json" in sys.argv:
        key = sys.argv[sys.argv.index("--json") + 1]
        if key.startswith("C"):
            p = os.path.join(ROOT, "work", "mt_lag.json")
            js = json.load(open(p))
            js.setdefault(key, {})["lag"] = round(lag, 3)
        else:
            p = os.path.join(ROOT, "work", "mt_chain.json")
            js = json.load(open(p))
            js[key]["lag"] = round(lag, 3)
        js_dump = json.dumps(js, indent=1)
        open(p, "w").write(js_dump)


if __name__ == "__main__":
    main()
