"""Key-frame review sheets: 3x3 labelled grids of work/frames -> work/sheets/frames_<first>-<last>.jpg

usage: frame_sheets.py [shot_id ...]   (default: every key frame on disk, end frames included)
"""
import glob, os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(ROOT, "work", "sheets"), exist_ok=True)
paths = sorted(glob.glob(os.path.join(ROOT, "work", "frames", "*.png")))
if sys.argv[1:]:
    paths = [p for p in paths if os.path.basename(p).split(".")[0].split("_")[0] in sys.argv[1:]]
for k in range(0, len(paths), 9):
    tiles = []
    for p in paths[k:k + 9]:
        im = cv2.resize(cv2.imread(p), (640, 360), interpolation=cv2.INTER_AREA)
        cv2.putText(im, os.path.basename(p)[:-4], (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 4)
        cv2.putText(im, os.path.basename(p)[:-4], (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
        tiles.append(im)
    tiles += [np.zeros_like(tiles[0])] * (9 - len(tiles))
    sheet = np.vstack([np.hstack(tiles[r * 3:r * 3 + 3]) for r in range(3)])
    names = [os.path.basename(p)[:-4] for p in paths[k:k + 9]]
    out = os.path.join(ROOT, "work", "sheets", f"frames_{names[0]}-{names[-1]}.jpg")
    cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(out)
