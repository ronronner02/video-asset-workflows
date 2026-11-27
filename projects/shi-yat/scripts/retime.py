"""Slow short clips to fill their shot with motion-interpolated frames -> work/retimed/<id>.mp4 (resumable).

usage: retime.py [shot_id ...]   (default: every shot whose clip is shorter than the shot needs)
The anchored clips are 5 s, but many shots run 6-13 s. Stretching them in the edit repeats each source frame
2-3 times, which reads as stutter. ffmpeg's motion-compensated interpolation (minterpolate) synthesises the
in-between frames instead. render.py uses work/retimed/<id>.mp4 when it is newer than the clip.
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
HANDLE = 0.9  # the next shot's transition still shows this one, as in render.py
OUT = os.path.join(WORK, "retimed")
os.makedirs(OUT, exist_ok=True)


def clip_seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout
    return float(out)


def job(s):
    clip = os.path.join(WORK, "clips", f"{s['id']}.mp4")
    out = os.path.join(OUT, f"{s['id']}.mp4")
    need = s["dur"] + HANDLE
    have = clip_seconds(clip)
    if have >= need - 0.05:
        return f"{s['id']}: long enough ({have:.1f}s for {need:.1f}s)"
    if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(clip) and s["id"] not in only:
        return f"skip {s['id']}"
    factor = need / have
    vf = (f"setpts={factor:.4f}*PTS,"
          "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-an", "-filter:v", vf, "-c:v", "libx264",
                        "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", out + ".part.mp4"],
                       capture_output=True, text=True)
    if r.returncode:
        return f"{s['id']}: FAILED {r.stderr.strip()[-200:]}"
    os.replace(out + ".part.mp4", out)
    return f"{s['id']}: {have:.1f}s -> {clip_seconds(out):.2f}s ({1 / factor:.2f}x)"


data = json.load(open(os.path.join(WORK, "shots.json"), encoding="utf-8"))
only = set(sys.argv[1:])
todo = [s for s in data["shots"] if "video_prompt" in s and (not only or s["id"] in only)
        and os.path.exists(os.path.join(WORK, "clips", f"{s['id']}.mp4"))]
# One at a time: each minterpolate process holds several full 1440p frames, and four in parallel exhausted
# 16 GB of RAM.
with ThreadPoolExecutor(1) as ex:
    for msg in ex.map(job, todo):
        if "long enough" not in msg:
            print(msg, flush=True)
