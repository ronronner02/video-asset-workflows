"""Compute a cached depth map (work/depth/<name>.npy, 0=far 1=near) for every frame/ref image."""
import glob, os, sys
import numpy as np
from PIL import Image
from transformers import pipeline

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out_dir = os.path.join(ROOT, "work", "depth")
os.makedirs(out_dir, exist_ok=True)
pipe = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf")

paths = glob.glob(os.path.join(ROOT, "work", "frames", "*.png")) + [os.path.join(ROOT, "work", "refs", "teens.png")]
for p in sorted(paths):
    name = os.path.splitext(os.path.basename(p))[0]
    out = os.path.join(out_dir, name + ".npy")
    if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(p) and name not in sys.argv[1:]:
        continue
    d = np.asarray(pipe(Image.open(p).convert("RGB"))["predicted_depth"], dtype=np.float32).squeeze()
    lo, hi = np.percentile(d, 2), np.percentile(d, 98)
    np.save(out, np.clip((d - lo) / (hi - lo + 1e-6), 0, 1).astype(np.float16))
    print("depth", name, flush=True)
