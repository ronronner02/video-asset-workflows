"""Control video from the reference depth (work/v3/depth.npy, 24 fps) -> mp4.

usage: v3_ctrl.py <out.mp4> [--start s] [--dur s] [--full] [--size WxH]
Default: the dancer only. The camera is fixed, so each pixel's background depth is a low temporal percentile of
its depth (the cat passes in front of the wall and floor, never behind them); pixels clearly nearer than their
background are the cat. The cat's depth is drawn in grey on black, near = bright. --full keeps the whole scene.
"""
import os, subprocess, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V3 = os.path.join(ROOT, "work", "v3")
FPS = 24
FLOOR = 0.845  # lowest paw line in the reference frame, as a fraction of its height


def arg(name, default):
    a = sys.argv
    return type(default)(a[a.index(name) + 1]) if name in a else default


def stabilise(D):
    """Depth Anything rescales each frame on its own; map every frame onto the median scene with a per-frame
    affine fit on the side strips (wall and floor at the frame edges, where the cat rarely is)."""
    ref = np.median(D[::4], axis=0)
    w = D.shape[2]
    side = np.zeros(D.shape[1:], bool)
    side[:, :int(0.16 * w)] = side[:, -int(0.16 * w):] = True
    out = np.empty_like(D)
    for i, d in enumerate(D):
        a, b = np.polyfit(d[side], ref[side], 1)
        out[i] = a * d + b
    return out


def fill_holes(m):
    h, w = m.shape
    ff = m.copy()
    mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, mask, (0, 0), 1)
    return m | (1 - ff)


def main():
    out = sys.argv[1]
    start, dur = arg("--start", 0.0), arg("--dur", 5.0)
    W, H = map(int, arg("--size", "416x736").split("x"))
    D = np.load(os.path.join(V3, "depth.npy")).astype(np.float32)
    D = stabilise(D)
    lo, hi = np.percentile(D, 1), np.percentile(D, 99.5)
    full = "--full" in sys.argv
    if not full:
        bg = np.percentile(D, 1, axis=0)
        bg = cv2.GaussianBlur(bg, (0, 0), 3)
    i0 = int(round(start * FPS))
    n = int(round(dur * FPS))
    frames = []
    for i in range(i0, i0 + n):
        d = D[min(i, len(D) - 1)]
        if full:
            g = np.clip((d - lo) / (hi - lo), 0, 1)
        else:
            m = ((d - bg) > 0.08 * (hi - lo)).astype(np.uint8)
            m[int(FLOOR * m.shape[0]):] = 0  # below the paws it is floor
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            n_lab, lab, st, _ = cv2.connectedComponentsWithStats(m)
            if n_lab > 1:  # keep the biggest blob (the cat) and blobs touching it
                big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
                m = (lab == big).astype(np.uint8)
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
            m = fill_holes(m)
            m = cv2.dilate(m, np.ones((3, 3), np.uint8))
            soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
            g = np.clip(0.25 + 0.75 * (d - lo) / (hi - lo), 0, 1) * soft
        frames.append(cv2.resize((g * 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", out],
                         stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(f.tobytes())
    p.stdin.close()
    p.wait()
    print("wrote", out, len(frames), "frames")


if __name__ == "__main__":
    main()
