"""Whole-clip audit sheets: every frame range of the raw file, not just what the edit uses -> work/qc/audit_<id>.jpg

usage: audit_clips.py shot_id [...]
Two rows of seven evenly spaced frames, so drift late in a clip (strangers, a real place, a scene cut) is visible.
"""
import os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sid in sys.argv[1:]:
    cap = cv2.VideoCapture(os.path.join(ROOT, "work", "clips", f"{sid}.mp4"))
    n, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS)
    tiles = []
    for k in np.linspace(0, n - 1, 14).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k))
        ok, f = cap.read()
        f = cv2.resize(f, (320, 180))
        cv2.putText(f, f"{sid} {k / fps:.1f}", (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
        tiles.append(f)
    out = os.path.join(ROOT, "work", "qc", f"audit_{sid}.jpg")
    cv2.imwrite(out, np.vstack([np.hstack(tiles[:7]), np.hstack(tiles[7:])]), [cv2.IMWRITE_JPEG_QUALITY, 82])
    print(out)
