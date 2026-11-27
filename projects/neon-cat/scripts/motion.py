"""Beat-sync retiming: find each clip's motion hits and map them onto beats. Writes work/timing.json.

A "hit" is a sharp stop in the character's motion: high deceleration of the camera-compensated optical-flow energy.
For each clip the script picks a monotone, piecewise-linear map from output time to source time with one control
point per beat. Each beat lands on a source frame with a strong hit, and the playback speed stays within bounds and
near the clip's mean speed.
  master clips: both ends are fixed (source 0 -> beat 0, source end -> beat 8) so the chained take stays
                seamless across clip boundaries.
  inserts:      start and end are free; the span covers the insert's beats.
usage: motion.py [shot_id ...]   (default: every clip whose timing is missing or older than the clip)
"""
import json, os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIPS = os.path.join(ROOT, "work", "clips")
TIMING = os.path.join(ROOT, "work", "timing.json")


def energy(path):
    """Per-frame character motion: flow magnitude minus its median (removes most camera motion)."""
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    prev, e = None, [0.0]
    while True:
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(f, (216, 384)), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            fl -= np.median(fl.reshape(-1, 2), 0)
            m = np.linalg.norm(fl, axis=2)
            e.append(float(np.percentile(m, 97)))
        prev = g
    return np.array(e), fps


def hits(e):
    """Hit strength per frame: smoothed deceleration (energy dropping fast), normalised to 0..1."""
    k = np.array([1, 2, 3, 2, 1], float)
    s = np.convolve(e, k / k.sum(), "same")
    dec = np.maximum(0, -np.gradient(s))
    dec = np.convolve(dec, np.array([1, 2, 1]) / 4, "same")
    # credit the frame where the motion has nearly stopped (a beat after the drop starts)
    h = np.roll(dec, 2)
    h[:2] = 0
    return h / (h.max() + 1e-9)


def solve(h, fps, beats, beat, fixed_end, vmin=1.0, vmax=1.75, lam=1.2):
    """DP over beat control points -> source frame per beat (len beats+1)."""
    n = len(h)
    end = n - 1
    mean = end / fps / (beats * beat) if fixed_end else None
    lo, hi = vmin * beat * fps, vmax * beat * fps        # frames per beat
    starts = [0] if fixed_end else list(range(0, n))
    best, back = {}, []
    for s0 in starts:
        best[s0] = 0.0
    for k in range(1, beats + 1):
        nb, bk = {}, {}
        for s, v in best.items():
            for t in range(int(np.ceil(s + lo)), min(end, int(s + hi)) + 1):
                sp = (t - s) / fps / beat
                ref = mean if mean else 1.3
                score = v + h[t] - lam * (sp - ref) ** 2
                if k == beats and fixed_end and t != end:
                    continue
                if t not in nb or score > nb[t]:
                    nb[t], bk[t] = score, s
        best = nb
        back.append(bk)
        if not best:
            return None
    t = max(best, key=best.get)
    path = [t]
    for bk in reversed(back):
        t = bk[t]
        path.append(t)
    return [p / fps for p in reversed(path)]


def main():
    cfg = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
    beat = cfg["beat"]
    timing = json.load(open(TIMING)) if os.path.exists(TIMING) else {}
    only = set(sys.argv[1:])
    for s in cfg["shots"]:
        clip = os.path.join(CLIPS, f"{s['id']}.mp4")
        if not os.path.exists(clip) or (only and s["id"] not in only):
            continue
        if not only and s["id"] in timing and timing[s["id"]].get("mtime") == os.path.getmtime(clip):
            continue
        e, fps = energy(clip)
        h = hits(e)
        fixed = s["kind"] == "master"
        nb = s["beats"] + (0 if fixed else 0)
        pts = solve(h, fps, nb, beat, fixed)
        if pts is None:  # bounds too tight for this clip: fall back to constant speed over the whole clip
            pts = list(np.linspace(0, (len(e) - 1) / fps, nb + 1))
        sp = np.diff(pts) / beat
        timing[s["id"]] = dict(src=[round(p, 4) for p in pts], fps=fps, mtime=os.path.getmtime(clip),
                               hit=[round(float(h[int(round(p * fps))]), 2) for p in pts])
        print(f"{s['id']}: src {pts[0]:.2f}-{pts[-1]:.2f}s speed {sp.min():.2f}-{sp.max():.2f} "
              f"hits {timing[s['id']]['hit']}", flush=True)
    json.dump(timing, open(TIMING, "w"), indent=1)


if __name__ == "__main__":
    main()
