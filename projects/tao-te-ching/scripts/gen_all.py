"""Generate every missing still in work/frames (4 in parallel, resumable).

usage: gen_all.py [image ...]   # named images are regenerated even if they exist
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
data = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
only = set(sys.argv[1:])
os.makedirs(os.path.join(ROOT, "work", "frames"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "work", "prompts"), exist_ok=True)

jobs = [(s["image"], s["prompt"]) for s in data["shots"] if s.get("prompt")]


def run(job):
    name, prompt = job
    out = os.path.join(ROOT, "work", "frames", f"{name}.png")
    if (os.path.exists(out) and name not in only) or (only and name not in only):
        return
    pf = os.path.join(ROOT, "work", "prompts", f"{name}.txt")
    open(pf, "w", encoding="utf-8").write(prompt)
    r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "gen_image.py"), out, pf],
                       capture_output=True, text=True)
    print(name, (r.stdout + r.stderr).strip().splitlines()[-1:], flush=True)


with ThreadPoolExecutor(4) as ex:
    list(ex.map(run, jobs))
