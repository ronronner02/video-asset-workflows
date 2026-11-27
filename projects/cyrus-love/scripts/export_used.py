"""Export each shot's footage exactly as the edit uses it (trim, span retiming, reverse, crop), ungraded and
silent -> work/used/<id>.mp4. The raw files in work/clips are full generator output, often with unusable tails;
this is the set to review for what actually reaches the MV.

usage: export_used.py [shot_id ...]   (default: every shot with a clip)
"""
import os, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script dir from sys.path
import render  # noqa: E402

FPS = render.FPS
render.setup(720)
OUT = os.path.join(render.WORK, "used")
os.makedirs(OUT, exist_ok=True)
only = set(sys.argv[1:])
for i, s in enumerate(render.SHOTS):
    if s["world"] == "black" or (only and s["id"] not in only):
        continue
    if not os.path.exists(os.path.join(render.WORK, "clips", f"{s['id']}.mp4")):
        continue
    nxt = render.SHOTS[i + 1]["xin"] if i + 1 < len(render.SHOTS) else "cut"
    length = s["dur"] + render.XDUR[nxt]  # the next shot's transition still shows this one
    src = render.Source(s)
    out = os.path.join(OUT, f"{s['id']}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                          f"{render.W}x{render.H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for n in range(int(round(length * FPS))):
        p.stdin.write((np.clip(src.get(n / FPS), 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    p.stdin.close()
    p.wait()
    print(f"{s['id']}  {length:5.2f}s", flush=True)
