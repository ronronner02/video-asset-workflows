"""Lag of a generated take behind its control video, from silhouette motion.

usage: v3_lag.py <take.mp4> <control.mp4>   -> prints the lag in seconds (positive = the take is late)
The camera is fixed, so the temporal median of the take is a clean plate and |frame - plate| gives Daju's mask.
The control's mask is its non-black pixels. Per frame, both give the mask's centroid x, top y and width; the lag
maximises the correlation of the frame-to-frame changes of these features, within +-0.75 s. A whole-take lag and
the lag of each third are printed (a drift shows up as different thirds).
"""
import sys
import cv2
import numpy as np

FPS = 24


def read(path, size=(208, 368)):
    cap = cv2.VideoCapture(path)
    out = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        out.append(cv2.resize(f, size, interpolation=cv2.INTER_AREA).astype(np.float32))
    return np.stack(out)


def feats(masks):
    F = []
    for m in masks:
        ys, xs = np.nonzero(m)
        if len(xs) < 20:
            F.append(F[-1] if F else [0, 0, 0])
            continue
        F.append([xs.mean(), np.percentile(ys, 2), np.percentile(xs, 95) - np.percentile(xs, 5)])
    F = np.array(F, np.float32)
    d = np.diff(F, axis=0)
    return (d - d.mean(0)) / (d.std(0) + 1e-6)


def best_lag(a, b, rng=18):
    """Lag L (frames) maximising corr(a[t + L], b[t])."""
    scores = []
    for L in range(-rng, rng + 1):
        if L >= 0:
            x, y = a[L:], b[:len(a) - L]
        else:
            x, y = a[:L], b[-L:]
        n = min(len(x), len(y))
        scores.append((x[:n] * y[:n]).mean())
    return int(np.argmax(scores)) - rng, max(scores)


def main():
    take, ctrl = read(sys.argv[1]), read(sys.argv[2])
    plate = np.median(take[::3], axis=0)
    mt = [cv2.morphologyEx((np.abs(f - plate).max(2) > 40).astype(np.uint8), cv2.MORPH_OPEN,
                           np.ones((5, 5), np.uint8)) for f in take]
    mc = [(f.max(2) > 30).astype(np.uint8) for f in ctrl]
    n = min(len(mt), len(mc))
    a, b = feats(mt[:n]), feats(mc[:n])
    L, s = best_lag(a, b)
    print(f"whole: {L / FPS:+.3f} s (score {s:.2f})")
    k = len(a) // 3
    for i in range(3):
        L, s = best_lag(a[i * k:(i + 1) * k], b[i * k:(i + 1) * k])
        print(f"third {i}: {L / FPS:+.3f} s (score {s:.2f})")


if __name__ == "__main__":
    main()
