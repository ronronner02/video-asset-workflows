"""Choreography skeleton from the stage video: work/pose/<name>.mp4 (+ .npz with the keypoints).

usage: pose.py <name> <start_s> <dur_s> [--src video] [--raw]
--src: another source video (default: the stage video). --raw: keep the source framing (scaled to 576x1024)
instead of normalising every frame; for a single dancer filmed by a fixed camera (the fan cat video).
The motion-reference model copies whatever a reference video shows (people, set, hats), so it gets only motion: an
OpenPose-style skeleton on black. NEON's chorus is danced in unison, so at each moment the most prominent dancer in
shot carries the choreography, and the skeleton runs on across the broadcast's camera cuts:
  - per frame, DWPose (rtmlib Wholebody, CPU) finds everyone; keep the dancer with the largest confident body,
    preferring the one nearest the previous pick (re-pick freely after a cut);
  - normalise: hips to a fixed point, torso length to a fixed size, so cuts and zooms do not make the figure jump;
  - in close-ups the legs are out of frame: keep the last seen legs (relative to the hips);
  - draw body + hands (no face) on 576x1024 black at the source frame rate, lightly smoothed.
"""
import os, sys
import cv2
import numpy as np
from rtmlib import Wholebody

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "..", "..", "assets", "reference", "01eadc9f5334d36c01037001a16dd04309_258.mp4")
W, H = 576, 1024
HIP = np.array([W * 0.5, H * 0.56])
TORSO = H * 0.20          # shoulder-centre to hip-centre in the output
FPS = 24

# COCO-17 body + 6 foot points (17-22); hands are 91-111 (left) and 112-132 (right)
LIMBS = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14),
         (14, 16), (0, 5), (0, 6), (0, 1), (0, 2), (1, 3), (2, 4), (15, 17), (15, 19), (16, 20), (16, 22)]
COLORS = [(255, 0, 0), (255, 85, 0), (255, 170, 0), (255, 255, 0), (170, 255, 0), (85, 255, 0), (0, 255, 0),
          (0, 255, 85), (0, 255, 170), (0, 255, 255), (0, 170, 255), (0, 85, 255), (0, 0, 255), (85, 0, 255),
          (170, 0, 255), (255, 0, 255), (255, 0, 170), (255, 0, 85), (0, 170, 255), (0, 170, 255),
          (0, 85, 255), (0, 85, 255)]
HAND = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (0, 9), (9, 10), (10, 11), (11, 12),
        (0, 13), (13, 14), (14, 15), (15, 16), (0, 17), (17, 18), (18, 19), (19, 20)]
LEGS = [13, 14, 15, 16, 17, 18, 19, 20, 21, 22]
THR = 0.35


def body_score(k, s):
    vis = s[:17] > THR
    if vis[[5, 6, 11, 12]].sum() < 4:
        return 0
    pts = k[:17][vis]
    h = pts[:, 1].max() - pts[:, 1].min()
    return h * (0.6 + 0.4 * vis.mean())


def main():
    name, t0, dur = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    src = sys.argv[sys.argv.index("--src") + 1] if "--src" in sys.argv else SRC
    raw = "--raw" in sys.argv
    out_dir = os.path.join(ROOT, "work", "pose")
    os.makedirs(out_dir, exist_ok=True)
    model = Wholebody(mode="balanced", backend="onnxruntime", device="cpu")
    cap = cv2.VideoCapture(src)
    cap.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000)
    src_fps = cap.get(cv2.CAP_PROP_FPS)
    n_src = int(round(dur * src_fps))
    prev_small, prev_hip, legs = None, None, None
    seq = []
    need = set(np.clip(np.round(np.arange(int(round(dur * FPS))) * src_fps / FPS).astype(int), 0, n_src - 1))
    for i in range(n_src):
        ok, f = cap.read()
        if not ok:
            break
        if i not in need:  # only the frames the 24 fps output samples
            seq.append(None)
            continue
        small = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (64, 36)).astype(np.float32)
        cut = prev_small is None or np.abs(small - prev_small).mean() > 22
        prev_small = small
        kps, scs = model(f)
        best, best_v = None, 0
        for k, s in zip(kps, scs):
            v = body_score(k, s)
            if v and prev_hip is not None and not cut:
                d = np.linalg.norm((k[11] + k[12]) / 2 - prev_hip) / f.shape[1]
                v *= np.exp(-d / 0.08)
            if v > best_v:
                best, best_v = (k, s), v
        if best is None:
            seq.append(seq[-1] if seq else None)
            continue
        k, s = best
        if raw:   # fixed camera: keep the framing, just scale the source frame to the output canvas
            seq.append((k * np.array([W / f.shape[1], H / f.shape[0]]), s.copy()))
            prev_hip = (k[11] + k[12]) / 2
            continue
        prev_hip = (k[11] + k[12]) / 2
        sh = (k[5] + k[6]) / 2
        scale = TORSO / max(np.linalg.norm(sh - prev_hip), 1)
        nk = (k - prev_hip) * scale + HIP
        ns = s.copy()
        if (s[[13, 14, 15, 16]] > THR).all():
            legs = nk[LEGS] - HIP
        elif legs is not None:
            nk[LEGS] = HIP + legs
            ns[LEGS] = 1.0
        seq.append((nk, ns))
        if i % 24 == 0:
            print(f"  {t0 + i / src_fps:6.2f}s people={len(kps)} cut={cut}", flush=True)
    # resample to FPS and smooth (3-frame centred mean on visible points)
    n_out = int(round(dur * FPS))
    idx = np.clip(np.round(np.arange(n_out) * src_fps / FPS).astype(int), 0, len(seq) - 1)
    frames = [seq[j] for j in idx]
    first = next(x for x in frames if x is not None)
    frames = [x if x is not None else first for x in frames]
    K = np.stack([x[0] for x in frames])
    S = np.stack([x[1] for x in frames])
    Ks = K.copy()
    Ks[1:-1] = (K[:-2] + K[1:-1] + K[2:]) / 3
    np.savez(os.path.join(out_dir, f"{name}.npz"), k=Ks, s=S)
    vw = cv2.VideoWriter(os.path.join(out_dir, f"{name}_raw.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    for k, s in zip(Ks, S):
        img = np.zeros((H, W, 3), np.uint8)
        for (a, b), c in zip(LIMBS, COLORS):
            if s[a] > THR and s[b] > THR:
                cv2.line(img, tuple(map(int, k[a])), tuple(map(int, k[b])), c[::-1], 7, cv2.LINE_AA)
        for j in range(23):
            if s[j] > THR:
                cv2.circle(img, tuple(map(int, k[j])), 6, (255, 255, 255), -1, cv2.LINE_AA)
        for base in (91, 112):
            for a, b in HAND:
                if s[base + a] > THR and s[base + b] > THR:
                    cv2.line(img, tuple(map(int, k[base + a])), tuple(map(int, k[base + b])), (255, 160, 60), 2,
                             cv2.LINE_AA)
        vw.write(img)
    vw.release()
    raw = os.path.join(out_dir, f"{name}_raw.mp4")
    os.system(f'ffmpeg -v error -y -i "{raw}" -c:v libx264 -crf 18 -pix_fmt yuv420p '
              f'"{os.path.join(out_dir, name + ".mp4")}"')
    os.remove(raw)
    print("wrote", name, len(Ks), "frames")


if __name__ == "__main__":
    main()
