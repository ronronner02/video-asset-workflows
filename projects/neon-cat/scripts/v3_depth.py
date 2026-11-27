"""Depth video of the reference cat dance -> work/v3/depth.npy (float16, frames x H x W, relative inverse depth).

usage: v3_depth.py   (reads work/v3/ref24.mp4, the reference at 24 fps, 576x1024)
Depth Anything V2 Small (work/v3/models/da2s), CPU.
"""
import os, sys, time
import cv2
import numpy as np
import torch
from transformers import AutoImageProcessor, AutoModelForDepthEstimation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V3 = os.path.join(ROOT, "work", "v3")
M = os.path.join(V3, "models", "da2s")
torch.set_num_threads(max(1, os.cpu_count() - 2))
proc = AutoImageProcessor.from_pretrained(M)
model = AutoModelForDepthEstimation.from_pretrained(M).eval()

cap = cv2.VideoCapture(os.path.join(V3, "ref24.mp4"))
out, t0 = [], time.time()
while True:
    ok, f = cap.read()
    if not ok:
        break
    rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    with torch.no_grad():
        d = model(**proc(images=rgb, return_tensors="pt")).predicted_depth[0].numpy()
    out.append(cv2.resize(d, (288, 512), interpolation=cv2.INTER_AREA).astype(np.float16))
    if len(out) % 48 == 0:
        print(len(out), f"{time.time() - t0:.0f}s", flush=True)
np.save(os.path.join(V3, "depth.npy"), np.stack(out))
print("done", len(out))
