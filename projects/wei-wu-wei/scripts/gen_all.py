"""Generate every missing key frame (i2v and hyb shots) in work/frames, 4 in parallel, resumable.

usage: gen_all.py [shot_id ...]   # named shots are regenerated even if they exist
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
data = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
only = set(sys.argv[1:])
os.makedirs(os.path.join(ROOT, "work", "frames"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "work", "prompts"), exist_ok=True)
jobs = [(s["id"], s["prompt"]) for s in data["shots"] if s.get("prompt")]


def run(job):
    sid, prompt = job
    out = os.path.join(ROOT, "work", "frames", f"{sid}.png")
    if (os.path.exists(out) and sid not in only) or (only and sid not in only):
        return
    pf = os.path.join(ROOT, "work", "prompts", f"{sid}.txt")
    open(pf, "w", encoding="utf-8").write(prompt)
    r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "gen_image.py"), out, pf],
                       capture_output=True, text=True)
    print(sid, (r.stdout + r.stderr).strip().splitlines()[-1:], flush=True)


with ThreadPoolExecutor(4) as ex:
    list(ex.map(run, jobs))
