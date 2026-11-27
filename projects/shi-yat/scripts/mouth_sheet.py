"""Close-up sheets of a region over time, to check whether faces move their mouths -> work/qc/mouth_<id>.jpg

usage: mouth_sheet.py <shot_id> <x0> <y0> <x1> <y1>   (crop as fractions of the frame), 16 frames over the clip
"""
import os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sid, box = sys.argv[1], [float(v) for v in sys.argv[2:6]]
cap = cv2.VideoCapture(os.path.join(ROOT, "work", "clips", f"{sid}.mp4"))
n, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS)
tiles = []
for k in np.linspace(0, n - 1, 16).astype(int):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(k))
    ok, f = cap.read()
    h, w = f.shape[:2]
    c = cv2.resize(f[int(box[1] * h):int(box[3] * h), int(box[0] * w):int(box[2] * w)], (400, 300))
    cv2.putText(c, f"{k / fps:.1f}", (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    tiles.append(c)
out = os.path.join(ROOT, "work", "qc", f"mouth_{sid}.jpg")
cv2.imwrite(out, np.vstack([np.hstack(tiles[r * 4:r * 4 + 4]) for r in range(4)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
print(out)
