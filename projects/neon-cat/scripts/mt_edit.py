"""Edit decision for the motion-transfer chorus: which clip plays each beat, and the framing. -> work/mt_edit.json

usage: mt_edit.py            (pose features are cached in work/pose/feat_<clip>.npy)

Ten clips follow the same continuous choreography skeleton (work/pose/chorus.npz): C0-C5 (mt_gen.py, fresh starts
every phrase) and K1-K4 (mt_chain.py, started from other points). Each depicts skeleton time
start + c - lag, where c is clip time and lag was measured by pose (mt_posesync.py). A clip is usable from 0.8 s
in (before that it is still easing out of its first frame) to 0.1 s before its end.
First-frame chaining is unreliable in this mode, so the cut is an edit, like a multi-camera broadcast:
  - a dynamic programme over beats picks one clip per beat interval;
  - a cut costs CUT plus the pose distance between the outgoing and incoming clip at that beat (DWPose features:
    wrists and elbows relative to the shoulders), so cuts land where the two takes match;
  - a cut whose pose distance is still large switches the framing (full <-> punch-in) and reads as a camera
    change; a well-matched cut keeps the framing and is near-invisible.
"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mt_posesync import clip_feats, feat  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT, NB, HOLD, FPS = 0.4617, 48, 1.5, 24
LEAD_IN, TAIL = 0.8, 0.1
CUT = 0.6                 # cost of any cut, in pose-distance units (typical matched distance ~0.5-1.0)
MATCH = 1.0               # cuts with pose distance above this switch framing


def clips():
    lag = json.load(open(os.path.join(ROOT, "work", "mt_lag.json")))
    chain = json.load(open(os.path.join(ROOT, "work", "mt_chain.json")))
    out = []
    for k in range(6):
        out.append(dict(name=f"C{k}", file=f"C{k}.mp4", start=k * 8 * BEAT, lag=lag[f"C{k}"]["lag"], seconds=5))
    for k in range(1, 5):
        l = chain[str(k)]
        out.append(dict(name=f"K{k}", file=l["file"], start=l["start"], lag=l["lag"], seconds=l["seconds"]))
    return out


def features(c):
    path = os.path.join(ROOT, "work", "pose", f"feat_{c['name']}.npy")
    if not os.path.exists(path):
        F = clip_feats(os.path.join(ROOT, "work", "clips_mt", c["file"]))
        np.save(path, np.array([f if f is not None else np.full(8, np.nan) for f in F]))
    return np.load(path)


def main():
    cs = clips()
    Ksk = np.load(os.path.join(ROOT, "work", "pose", "chorus.npz"))["k"]
    for c in cs:
        c["F"] = features(c)
        # pose-based lag from the cached features (same measure as mt_posesync.lag_of)
        a0 = int(round(c["start"] * FPS))
        best, best_d = 0, 9e9
        for L in range(-6, 30):
            d = [np.linalg.norm(c["F"][t + L] - feat(Ksk[a0 + t])) for t in range(len(c["F"]))
                 if 0 <= t + L < len(c["F"]) and not np.isnan(c["F"][t + L]).any() and a0 + t < len(Ksk)]
            if len(d) > len(c["F"]) * 0.5 and np.median(d) < best_d:
                best, best_d = L, float(np.median(d))
        c["lag"] = best / FPS
        print(f"{c['name']}: lag {c['lag']:+.3f}s pose dist {best_d:.2f}", flush=True)
    T = NB * BEAT + HOLD
    n_int = int(np.ceil(T / BEAT))          # beat intervals, the last one runs into the hold

    def valid(c, b):
        t0, t1 = b * BEAT, min((b + 1) * BEAT, T)
        c0, c1 = t0 - c["start"] + c["lag"], t1 - c["start"] + c["lag"]
        return c0 >= LEAD_IN and c1 <= c["seconds"] - TAIL

    def pose_at(c, t):
        i = int(round((t - c["start"] + c["lag"]) * FPS))
        win = c["F"][max(0, i - 1):i + 2]
        win = win[~np.isnan(win).any(1)]
        return win.mean(0) if len(win) else None

    def dist(a, b, t):
        pa, pb = pose_at(a, t), pose_at(b, t)
        return 2.0 if pa is None or pb is None else float(np.linalg.norm(pa - pb))

    INF = 1e9
    # the opening interval may use C0's lead-in (the video starts on a burst)
    cost = [[INF] * len(cs) for _ in range(n_int)]
    back = [[-1] * len(cs) for _ in range(n_int)]
    for j, c in enumerate(cs):
        if c["name"] == "C0" or valid(c, 0):
            cost[0][j] = 0
    for b in range(1, n_int):
        for j, c in enumerate(cs):
            if not (valid(c, b) or (c["name"] == "C0" and b * BEAT + c["lag"] < LEAD_IN)):
                continue
            best, arg = INF, -1
            for i, p in enumerate(cs):
                if cost[b - 1][i] >= INF:
                    continue
                v = cost[b - 1][i] + (0 if i == j else CUT + dist(p, c, b * BEAT))
                if v < best:
                    best, arg = v, i
            cost[b][j], back[b][j] = best, arg
    j = int(np.argmin(cost[-1]))
    seq = [j]
    for b in range(n_int - 1, 0, -1):
        j = back[b][j]
        seq.append(j)
    seq = seq[::-1]
    # segments + framing
    segs, frame = [], "full"
    for b, j in enumerate(seq):
        if not segs or segs[-1]["clip"] != cs[j]["name"]:
            d = dist(cs[seq[b - 1]], cs[j], b * BEAT) if segs else 0.0
            if segs and d > MATCH:
                frame = "punch" if frame == "full" else "full"
            segs.append(dict(clip=cs[j]["name"], file=cs[j]["file"], start=cs[j]["start"], lag=cs[j]["lag"],
                             from_beat=b, cut_dist=round(d, 3), framing=frame))
    for s in segs:
        print(f"beat {s['from_beat']:2d}  {s['clip']}  dist {s['cut_dist']:.2f}  {s['framing']}")
    json.dump(dict(segments=segs, beat=BEAT, beats=NB, hold=HOLD), open(os.path.join(ROOT, "work", "mt_edit.json"),
                                                                       "w"), indent=1)


if __name__ == "__main__":
    main()
