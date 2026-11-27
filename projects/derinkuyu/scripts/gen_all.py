"""Generate every missing still in work/frames (4 in parallel, resumable).

Character references (work/refs/<name>.png) are generated first; shots listing refs then use the edits
endpoint so the girl and the 1963 man stay consistent. Card backgrounds come from the `cards` table.
usage: gen_all.py [name ...]   (names force-regenerate just those images)
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
data = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
only = set(sys.argv[1:])
for d in ("frames", "refs", "prompts"):
    os.makedirs(os.path.join(ROOT, "work", d), exist_ok=True)


def run(job):
    name, prompt, refs, folder = job
    out = os.path.join(ROOT, "work", folder, f"{name}.png")
    if (os.path.exists(out) and name not in only) or (only and name not in only):
        return
    pf = os.path.join(ROOT, "work", "prompts", f"{name}.txt")
    open(pf, "w", encoding="utf-8").write(prompt)
    refs = [os.path.join(ROOT, "work", "refs", f"{r}.png") for r in refs]
    r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "gen_image.py"), out, pf, *refs],
                       capture_output=True, text=True)
    print(name, (r.stdout + r.stderr).strip().splitlines()[-1:], flush=True)


ref_jobs = [(k, v, [], "refs") for k, v in data["refs"].items()]
jobs = [(s["image"], s["prompt"], s["refs"], "frames") for s in data["shots"] if s.get("prompt")]
jobs += [(k, v, [], "frames") for k, v in data["cards"].items()]
with ThreadPoolExecutor(4) as ex:
    list(ex.map(run, ref_jobs))
    list(ex.map(run, jobs))
