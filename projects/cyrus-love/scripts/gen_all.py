"""Generate every storyboard still that is not yet on disk (resumable).

usage: gen_all.py [shot_id ...]   # optional subset; existing files are skipped unless named
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
data = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
only = set(sys.argv[1:])
os.makedirs(os.path.join(ROOT, "work", "frames"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "work", "prompts"), exist_ok=True)


def job(s):
    out = os.path.join(ROOT, "work", "frames", f"{s['id']}.png")
    if os.path.exists(out) and s["id"] not in only:
        return f"skip {s['id']}"
    pf = os.path.join(ROOT, "work", "prompts", f"{s['id']}.txt")
    open(pf, "w", encoding="utf-8").write(s["full_prompt"])
    refs = [os.path.join(ROOT, "work", "refs", f"{r}.png") for r in s["refs"]]
    r = subprocess.run([PY, "-I", os.path.join(ROOT, "scripts", "gen_image.py"), out, pf, *refs],
                       capture_output=True, text=True)
    return f"{s['id']}: {(r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else r.returncode}"


todo = [s for s in data["shots"] if "full_prompt" in s and (not only or s["id"] in only)]
with ThreadPoolExecutor(4) as ex:
    for msg in ex.map(job, todo):
        print(msg, flush=True)
