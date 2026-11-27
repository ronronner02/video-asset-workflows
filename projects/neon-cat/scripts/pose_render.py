"""Re-draw a choreography skeleton (work/pose/<name>.npz from pose.py), optionally retargeted to Daju's build.

usage: pose_render.py <name> [--chibi] [--norepair] [--out <file.mp4>] [--start s] [--dur s] [--size WxH]
--norepair: skip the close-up repair (it assumes pose.py's normalised framing; raw-framing skeletons skip it)
--chibi: the dancer's limbs are rescaled to a big-headed, short-legged mascot (legs 0.55x, arms 0.8x, head 1.7x,
shoulders 1.15x) and the figure is lowered so the feet stay on the same floor line. Joint angles, and so the
choreography, are unchanged; only the bone lengths change.
"""
import os, sys
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pose import LIMBS, COLORS, HAND, THR, W, H, HIP, FPS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# parent of each point in a chain from the hips/shoulders, with the length factor for the bone ending there
CHAINS = {13: (11, .55), 15: (13, .55), 14: (12, .55), 16: (14, .55), 17: (15, .55), 18: (15, .55), 19: (15, .55),
          20: (16, .55), 21: (16, .55), 22: (16, .55), 7: (5, .8), 9: (7, .8), 8: (6, .8), 10: (8, .8)}


def chibi(k):
    k = k.copy()
    hip = (k[11] + k[12]) / 2
    sh = (k[5] + k[6]) / 2
    # wider shoulders
    for j in (5, 6):
        k[j] = sh + (k[j] - sh) * 1.15
    # rebuild limbs outward from the trunk with shortened bones
    old = k.copy()
    for j in (13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 7, 8, 9, 10):
        p, f = CHAINS[j]
        k[j] = k[p] + (old[j] - old[p]) * f
    # hands follow their wrists, scaled down a little
    for base, wr, owr in ((91, 9, old[9]), (112, 10, old[10])):
        k[base:base + 21] = k[wr] + (old[base:base + 21] - owr) * 0.8
    # bigger head above the shoulders
    k[0:5] = sh + (old[0:5] - sh) * 1.7
    k[23:91] = sh + (old[23:91] - sh) * 1.7
    # keep the feet on the original floor line
    feet = [15, 16]
    drop = np.mean(old[feet, 1]) - np.mean(k[feet, 1])
    k[:, 1] += drop * 0.85
    return k


def repair(K, S):
    """Fix close-up frames where the hips were misplaced (the figure balloons: shoulders far too wide for the
    fixed torso length). Shrink such frames about the shoulders to a normal shoulder width, put the hips a torso
    length below, re-attach the last good legs, then smooth each point over 3 frames."""
    from pose import TORSO, LEGS
    K = K.copy()
    S = S.copy()
    legs = None
    for i in range(len(K)):
        k, s = K[i], S[i]
        sh = (k[5] + k[6]) / 2
        shw = np.linalg.norm(k[5] - k[6])
        if shw > 0.9 * TORSO:
            c = 0.7 * TORSO / shw
            k[:] = sh + (k - sh) * c
            sh = (k[5] + k[6]) / 2
            half = (k[6] - k[5]) / 2 * 0.75
            k[11], k[12] = sh + np.array([0, TORSO]) - half, sh + np.array([0, TORSO]) + half
            k[:] += HIP - (k[11] + k[12]) / 2
            if legs is not None:
                k[LEGS] = HIP + legs
                s[LEGS] = 1.0
            s[91:133] = np.minimum(s[91:133], 0.3)   # hands in these frames are mostly noise
        elif (s[[13, 14, 15, 16]] > 0.9).all() or legs is None:
            legs = k[LEGS] - HIP
    Ks = K.copy()
    Ks[1:-1] = (K[:-2] + K[1:-1] + K[2:]) / 3
    return Ks, S


def draw(k, s, size):
    w, h = size
    img = np.zeros((H, W, 3), np.uint8)
    for (a, b), c in zip(LIMBS, COLORS):
        if s[a] > THR and s[b] > THR:
            cv2.line(img, tuple(map(int, k[a])), tuple(map(int, k[b])), c[::-1], 9, cv2.LINE_AA)
    for j in range(23):
        if s[j] > THR:
            cv2.circle(img, tuple(map(int, k[j])), 7, (255, 255, 255), -1, cv2.LINE_AA)
    for base in (91, 112):
        for a, b in HAND:
            if s[base + a] > THR and s[base + b] > THR:
                cv2.line(img, tuple(map(int, k[base + a])), tuple(map(int, k[base + b])), (255, 160, 60), 3,
                         cv2.LINE_AA)
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA) if (w, h) != (W, H) else img


def main():
    a = sys.argv[1:]
    name = a[0]
    opt = lambda f, d: a[a.index(f) + 1] if f in a else d
    d = np.load(os.path.join(ROOT, "work", "pose", f"{name}.npz"))
    K, S = d["k"], d["s"]
    st, du = float(opt("--start", 0)), float(opt("--dur", len(K) / FPS))
    K, S = K[int(round(st * FPS)):int(round((st + du) * FPS))], S[int(round(st * FPS)):int(round((st + du) * FPS))]
    if "--norepair" not in a:
        K, S = repair(K, S)
    size = tuple(map(int, opt("--size", f"{W}x{H}").split("x")))
    out = opt("--out", os.path.join(ROOT, "work", "pose", f"{name}{'_chibi' if '--chibi' in a else ''}.mp4"))
    raw = out[:-4] + "_raw.avi"
    vw = cv2.VideoWriter(raw, cv2.VideoWriter_fourcc(*"MJPG"), FPS, size)
    for k, s in zip(K, S):
        vw.write(draw(chibi(k) if "--chibi" in a else k, s, size))
    vw.release()
    os.system(f'ffmpeg -v error -y -i "{raw}" -c:v libx264 -crf 18 -pix_fmt yuv420p "{out}"')
    os.remove(raw)
    print("wrote", out, len(K), "frames")


if __name__ == "__main__":
    main()
