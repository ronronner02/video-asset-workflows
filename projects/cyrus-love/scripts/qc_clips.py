"""Contact sheets for reviewing H3 clips -> work/qc/<id>.jpg

usage: qc_clips.py [shot_id ...]   (default: every clip on disk)
Row 1: four frames across the part of the clip the edit uses.
Rows 2+: the lower 30% of the frame every 1/3 s over that same span, because the model sometimes burns in
subtitles when a prompt mentions speech, and they can flash for less than a second.
"""
import json, os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
XDUR = {"cut": 0.0, "dissolve": 0.8, "white": 0.9, "glitch": 0.5}

shots = json.load(open(os.path.join(WORK, "shots.json"), encoding="utf-8"))["shots"]
os.makedirs(os.path.join(WORK, "qc"), exist_ok=True)
only = set(sys.argv[1:])
for i, s in enumerate(shots):
    path = os.path.join(WORK, "clips", f"{s['id']}.mp4")
    if (only and s["id"] not in only) or not os.path.exists(path):
        continue
    cap = cv2.VideoCapture(path)
    fps, count = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    # the next shot's transition reads this clip past its own duration
    nxt = shots[i + 1]["xin"] if i + 1 < len(shots) else "cut"
    used = min(count / fps, s["dur"] + XDUR[nxt])
    frames = []
    for k in range(int(used * fps)):
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    def label(img, t):
        cv2.putText(img, f"{t:.2f}", (6, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        return img

    top = []
    for k in np.linspace(0, len(frames) - 1, 4).astype(int):
        top.append(label(cv2.resize(frames[k], (480, 270)), k / fps))
    rows = [np.hstack(top)]
    strips = []
    for k in range(0, len(frames), max(1, int(fps / 3))):
        f = frames[k]
        strip = f[int(f.shape[0] * 0.70):]
        strips.append(label(cv2.resize(strip, (480, int(480 * strip.shape[0] / strip.shape[1]))), k / fps))
    while len(strips) % 4:
        strips.append(np.zeros_like(strips[0]))
    rows += [np.hstack(strips[k:k + 4]) for k in range(0, len(strips), 4)]
    out = os.path.join(WORK, "qc", f"{s['id']}.jpg")
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])
    print(out, f"used {used:.2f}s of {count / fps:.2f}s")
