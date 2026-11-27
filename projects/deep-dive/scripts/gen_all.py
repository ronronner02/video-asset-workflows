"""Generate every missing still in work/frames (4 in parallel, resumable).

Shots with a prompt produce work/frames/<image>.png; shots listing refs use the edits endpoint
so the submersible stays consistent. Card backgrounds come from the `cards` table.
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
data = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
only = set(sys.argv[1:])
os.makedirs(os.path.join(ROOT, "work", "frames"), exist_ok=True)

jobs = [(s["image"], s["prompt"], s["refs"]) for s in data["shots"] if s.get("prompt")]
jobs += [(k, v, []) for k, v in data["cards"].items()]


def run(job):
    name, prompt, refs = job
    out = os.path.join(ROOT, "work", "frames", f"{name}.png")
    if (os.path.exists(out) and name not in only) or (only and name not in only):
        return
    pf = os.path.join(ROOT, "work", "prompts", f"{name}.txt")
    open(pf, "w", encoding="utf-8").write(prompt)
    refs = [os.path.join(ROOT, "work", "refs", f"{r}.png") for r in refs]
    r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "gen_image.py"), out, pf, *refs],
                       capture_output=True, text=True)
    print(name, (r.stdout + r.stderr).strip().splitlines()[-1:], flush=True)


with ThreadPoolExecutor(4) as ex:
    list(ex.map(run, jobs))
