"""Whole-clip audit sheets: frames from the full length of each raw clip -> work/qc/audit_<id>.jpg

usage: audit_clips.py [--dir work/clips] shot_id [...]
Three rows of five evenly spaced frames at 384x216, so faces, hands and late drift (strangers, a cut, burned-in
text) are visible.
"""
import argparse, os
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--dir", default=os.path.join(ROOT, "work", "clips"))
ap.add_argument("ids", nargs="+")
a = ap.parse_args()
os.makedirs(os.path.join(ROOT, "work", "qc"), exist_ok=True)
for sid in a.ids:
    cap = cv2.VideoCapture(os.path.join(a.dir, f"{sid}.mp4"))
    n, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS)
    tiles = []
    for k in np.linspace(0, n - 1, 15).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k))
        ok, f = cap.read()
        f = cv2.resize(f, (384, 216)) if ok else np.zeros((216, 384, 3), np.uint8)
        cv2.putText(f, f"{sid} {k / fps:.1f}", (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
        tiles.append(f)
    out = os.path.join(ROOT, "work", "qc", f"audit_{sid}.jpg")
    cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + 5]) for i in (0, 5, 10)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(out)
