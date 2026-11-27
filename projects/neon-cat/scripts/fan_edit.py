"""Edit decision for the fan-choreography cut -> work/fan_edit.json.

usage: fan_edit.py      (pose features cached in work/pose/featF<k>.npz)

Clips F<k> (fan_gen.py) all follow one continuous skeleton (work/pose/fan_pad.npz, skeleton time = video time +
PRE). Each depicts skeleton time start + c - lag. The lag is measured by pose, matching wrist and elbow positions
against the skeleton (mt_posesync.feat), on every 2nd frame to keep the CPU and memory load low. A clip is usable
from 0.8 s in to 0.1 s before its end. A dynamic programme over the beat grid (fan audio: first beat 0.39 s, period
0.4617 s) picks one clip per beat interval: a cut costs CUT plus the pose distance between the two clips at that
beat, so cuts land where the takes match. A cut that still differs a lot switches the framing (full <-> punch-in),
like a camera change.
"""
import json, os, sys
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mt_posesync import feat  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT, B0, PRE, FPS = 0.4617, 0.39, 1.0, 24
MUSIC, HOLD = 22.0, 1.5
LEAD_IN, TAIL, STEP = 0.8, 0.1, 2
CUT, MATCH = 0.6, 1.0


def grid():
    t = [0.0] + list(np.arange(B0, MUSIC + HOLD, BEAT))
    return [x for x in t if x < MUSIC + HOLD]


def features(k, path):
    cache = os.path.join(ROOT, "work", "pose", f"featF{k}.npz")
    if os.path.exists(cache):
        d = np.load(cache)
        return d["i"], d["f"]
    from rtmlib import Wholebody
    model = Wholebody(mode="balanced", backend="onnxruntime", device="cpu")
    cap = cv2.VideoCapture(path)
    I, F, i = [], [], 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if i % STEP == 0:
            kp, sc = model(cv2.resize(fr, (540, 960)))
            if len(kp):
                j = int(np.argmax([x[:17].mean() for x in sc]))
                if sc[j][[5, 6, 7, 8, 9, 10]].min() > 0.3:
                    I.append(i)
                    F.append(feat(kp[j]))
        i += 1
    del model
    np.savez(cache, i=np.array(I), f=np.array(F))
    return np.array(I), np.array(F)


def main():
    K = np.load(os.path.join(ROOT, "work", "pose", "fan_pad.npz"))["k"]
    clips = []
    for k in range(6):
        p = os.path.join(ROOT, "work", "clips_fan", f"F{k}.mp4")
        if not os.path.exists(p):
            continue
        meta = json.load(open(p[:-4] + ".json"))
        I, F = features(k, p)
        best, best_d = 0.55, 9e9
        # the cat-proportioned skeleton gives noisier pose matches than the human one, so the search stays near
        # the lag every earlier clip showed (~0.55 s) and is pulled toward it
        for L in np.arange(7, 21) / FPS:
            d = [np.linalg.norm(f - feat(K[int(round((meta["start"] + i / FPS - L) * FPS))]))
                 for i, f in zip(I, F) if 0 <= int(round((meta["start"] + i / FPS - L) * FPS)) < len(K)]
            v = np.median(d) + 0.4 * abs(L - 0.55) if len(d) > len(I) * 0.5 else 9e9
            if v < best_d:
                best, best_d = float(L), float(v)
        clips.append(dict(name=f"F{k}", file=f"F{k}.mp4", start=meta["start"], seconds=meta["seconds"], lag=best,
                          I=I, F=F))
        print(f"F{k}: lag {best:+.3f}s pose dist {best_d:.2f} ({len(I)} frames)", flush=True)

    def ctime(c, t):            # clip time showing video time t
        return t + PRE - c["start"] + c["lag"]

    def valid(c, t0, t1):
        # under the end card (after MUSIC) the last pose may hold: render_fan.py freezes past the clip's end
        return ctime(c, t0) >= LEAD_IN and ctime(c, min(t1, MUSIC)) <= c["seconds"] - TAIL

    def pose(c, t):
        fi = ctime(c, t) * FPS
        j = np.argsort(np.abs(c["I"] - fi))[:2]
        j = [x for x in j if abs(c["I"][x] - fi) <= 3]
        return c["F"][j].mean(0) if j else None

    def dist(a, b, t):
        pa, pb = pose(a, t), pose(b, t)
        return 2.0 if pa is None or pb is None else float(np.linalg.norm(pa - pb))

    g = grid() + [MUSIC + HOLD]
    n = len(g) - 1
    INF = 1e9
    cost = [[INF] * len(clips) for _ in range(n)]
    back = [[-1] * len(clips) for _ in range(n)]
    for j, c in enumerate(clips):
        if valid(c, g[0], g[1]):
            cost[0][j] = 0
    for b in range(1, n):
        for j, c in enumerate(clips):
            if not valid(c, g[b], g[b + 1]):
                continue
            for i in range(len(clips)):
                if cost[b - 1][i] >= INF:
                    continue
                v = cost[b - 1][i] + (0 if i == j else CUT + dist(clips[i], c, g[b]))
                if v < cost[b][j]:
                    cost[b][j], back[b][j] = v, i
    j = int(np.argmin(cost[-1]))
    if cost[-1][j] >= INF:
        raise SystemExit("no valid path: some beat interval is covered by no clip")
    seq = [j]
    for b in range(n - 1, 0, -1):
        j = back[b][j]
        seq.append(j)
    seq = seq[::-1]
    segs, framing = [], "full"
    for b, j in enumerate(seq):
        c = clips[j]
        if segs and segs[-1]["clip"] == c["name"]:
            continue
        d = dist(clips[seq[b - 1]], c, g[b]) if segs else 0.0
        if segs and d > MATCH:
            framing = "punch" if framing == "full" else "full"
        segs.append(dict(clip=c["name"], file=c["file"], start=c["start"], lag=round(c["lag"], 3), t=round(g[b], 4),
                         cut_dist=round(d, 3), framing=framing))
    for s in segs:
        print(f"{s['t']:6.2f}s  {s['clip']}  dist {s['cut_dist']:.2f}  {s['framing']}")
    json.dump(dict(segments=segs, pre=PRE, beat=BEAT, b0=B0, music=MUSIC, hold=HOLD),
              open(os.path.join(ROOT, "work", "fan_edit.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
