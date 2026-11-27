"""Make an anchor end frame as a camera move on the shot's own key frame -> work/frames/<id>_end.png.

usage: end_crop.py <shot_id> <zoom> <dx> <dy>
zoom > 1 pushes in; dx/dy shift the crop center as a fraction of the frame (dy < 0 = camera rises, so the
picture moves down). Image edits are not available for the image model, so an anchored clip is pinned between
the key frame and a cropped version of it: the model supplies the motion inside, the crop fixes the camera
path and stops the picture from drifting off.
"""
import os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sid, z, dx, dy = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
im = Image.open(os.path.join(ROOT, "work", "frames", f"{sid}.png")).convert("RGB")
w, h = im.size
cw, ch = w / z, h / z
cx = min(max(w / 2 + dx * w, cw / 2), w - cw / 2)
cy = min(max(h / 2 + dy * h, ch / 2), h - ch / 2)
box = (round(cx - cw / 2), round(cy - ch / 2), round(cx + cw / 2), round(cy + ch / 2))
im.crop(box).resize((w, h), Image.LANCZOS).save(os.path.join(ROOT, "work", "frames", f"{sid}_end.png"))
print(sid, box)
