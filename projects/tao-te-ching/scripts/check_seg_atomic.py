"""Regression check: a segment that fails mid-render must not leave a file that counts as finished.

1. A render_segment whose frame drawing fails partway must leave nothing at the segment path.
2. A 0-byte segment left by a killed worker must be re-rendered by an --only run, not reused.
usage: check_seg_atomic.py   (draws plain frames, no clips needed; takes a few seconds)
"""
import os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import render as R

fails = []
tmp = tempfile.mkdtemp(prefix="seg_atomic_")
i = min(range(len(R.SHOTS)), key=lambda k: R.SHOTS[k]["t1"] - R.SHOTS[k]["t0"])  # shortest shot
blank = np.zeros((R.H, R.W, 3), np.uint8)
R.make_srcs = lambda: (None, None)

# 1. worker dies after a few frames
calls = {"n": 0}


def dying_frame(fi, get):
    calls["n"] += 1
    if calls["n"] > 5:
        raise MemoryError("simulated allocation failure")
    return blank


R.render_frame = dying_frame
path = os.path.join(tmp, "dying.mp4")
try:
    R.render_segment((i, path))
    fails.append("render_segment swallowed the failure")
except MemoryError:
    pass
if os.path.exists(path):
    fails.append(f"failed segment left {os.path.getsize(path)} bytes at its final path")

# 2. a 0-byte leftover must not count as done
R.render_frame = lambda fi, get: blank
empty = os.path.join(tmp, "empty.mp4")
open(empty, "wb").close()
if R.seg_done(empty):
    fails.append("0-byte segment counts as done")
R.render_segment((i, empty))
if not R.seg_done(empty):
    fails.append("successful render_segment did not produce a finished segment")
leftovers = [f for f in os.listdir(tmp) if f not in ("empty.mp4",)]
if leftovers:
    fails.append(f"temporary files left behind: {leftovers}")

shutil.rmtree(tmp, ignore_errors=True)
print("FAIL\n  " + "\n  ".join(fails) if fails else "ok: failed segments leave no file; 0-byte segments re-render")
sys.exit(1 if fails else 0)
