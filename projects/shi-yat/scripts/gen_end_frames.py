"""Generate the end key frame for every anchored shot -> work/frames/<id>_end.png (resumable).

usage: gen_end_frames.py [shot_id ...]   # optional subset; existing files are skipped unless named
The end frame is an edit of the shot's start key frame (passed as the first reference), plus the character
references, so composition, people and light carry over and only the described change happens.
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
data = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
only = set(sys.argv[1:])


def job(s):
    out = os.path.join(ROOT, "work", "frames", f"{s['id']}_end.png")
    if os.path.exists(out) and s["id"] not in only:
        return f"skip {s['id']}"
    start = os.path.join(ROOT, "work", "frames", f"{s['id']}.png")
    if not os.path.exists(start):
        return f"{s['id']}: no start key frame"
    pf = os.path.join(ROOT, "work", "prompts", f"{s['id']}_end.txt")
    open(pf, "w", encoding="utf-8").write(s["end_prompt"])
    refs = [start] + [os.path.join(ROOT, "work", "refs", f"{r}.png") for r in s["refs"]]
    r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "gen_image.py"), out, pf, *refs],
                       capture_output=True, text=True)
    lines = (r.stdout + r.stderr).strip().splitlines()
    return f"{s['id']}: {lines[-1] if lines else r.returncode}"


todo = [s for s in data["shots"] if s.get("end_prompt") and (not only or s["id"] in only)]
with ThreadPoolExecutor(4) as ex:
    for msg in ex.map(job, todo):
        print(msg, flush=True)
