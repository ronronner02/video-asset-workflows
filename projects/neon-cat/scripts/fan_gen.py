"""Daju dances the fan video's choreography: work/clips_fan/F<k>.mp4 (+ work/clips_fan/F<k>.json).

usage: fan_gen.py [k ...]      (default: every missing clip; naming k regenerates it)
env:   H3_KEY, H3_URL, H3_CA

Motion source: the fan cat video (one dancer, fixed camera, full body), as a cleaned and padded skeleton
(pose.py fan 0 22 --src <fan video> --raw, then pose_fan.py -> work/pose/fan_pad.npz; skeleton time = video
time + 1.0 s). Each clip is ref2va: <Picture 1> = Daju on the neon stage (also its first frame), <Video 1> = 6 s of
the skeleton from START[k]. The clips overlap. A clip is clean from ~0.8 s in (after the ease-in from the picture)
and trails its skeleton by ~0.55 s, so the edit (fan_edit.py) picks a clip per beat and cuts on beats.
"""
import base64, json, os, subprocess, sys, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ["H3_URL"].rstrip("/") + "/v1/videos"
KEY = os.environ["H3_KEY"]
CA = os.environ.get("H3_CA", os.path.join(ROOT, "work", "server.crt"))
OUT = os.path.join(ROOT, "work", "clips_fan")
SEG = os.path.join(ROOT, "work", "pose", "seg_fan")
PICTURE = os.path.join(ROOT, "work", "mt", "daju_3d_a.png")
START = [0.0, 4.0, 8.0, 12.0, 16.0, 19.0]      # skeleton seconds
SECONDS = 6
PROMPT = ("保持 <Picture 1> 的角色外观和霓虹舞台背景，让角色严格跟随 <Video 1> 中骨架的姿态、编舞动作和节奏跳舞，"
          "完整复刻骨架的每一个动作，动作幅度大、有力、干脆。<Video 1> 只是动作骨架参考，画面中不要出现骨架线条或"
          "黑色背景。只有一个角色，全身入镜，表情开心。")
os.makedirs(OUT, exist_ok=True)
os.makedirs(SEG, exist_ok=True)


def b64(path, mime):
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def req(method, url, **kw):
    for attempt in range(8):
        try:
            r = requests.request(method, url, headers={"Authorization": f"Bearer {KEY}"}, timeout=300, verify=CA,
                                 **kw)
            if r.status_code < 500:
                return r
            print(f"  {r.status_code} retry", flush=True)
        except requests.RequestException as e:
            print(f"  {e.__class__.__name__} retry", flush=True)
        time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"{method} {url} kept failing")


def run(k):
    seg = os.path.join(SEG, f"F{k}.mp4")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "pose_render.py"), "fan_pad", "--norepair",
                    "--start", str(START[k]), "--dur", str(SECONDS), "--out", seg], check=True,
                   stdout=subprocess.DEVNULL)
    body = dict(mode="ref2va", seconds=SECONDS, size="416x736", steps=8, upscale="2k", prompt=PROMPT,
                reference_images=[b64(PICTURE, "image/png")], reference_videos=[b64(seg, "video/mp4")])
    t0 = time.time()
    while True:
        r = req("POST", API, json=body)
        js = r.json()
        if "id" in js:
            break
        if r.status_code == 429 or "busy" in r.text.lower():
            time.sleep(20)
            continue
        raise RuntimeError(f"F{k}: {r.status_code} {r.text[:300]}")
    jid = js["id"]
    while True:
        time.sleep(15)
        js = req("GET", f"{API}/{jid}").json()
        if js.get("status") in ("succeeded", "completed"):
            break
        if js.get("status") in ("failed", "error", "cancelled"):
            raise RuntimeError(f"F{k} {json.dumps(js)[:400]}")
    out = os.path.join(OUT, f"F{k}.mp4")
    if os.path.exists(out):
        os.replace(out, out[:-4] + f".old{int(time.time())}.mp4")
    open(out, "wb").write(req("GET", f"{API}/{jid}/content").content)
    json.dump(dict(start=START[k], seconds=SECONDS, job=jid), open(out[:-4] + ".json", "w"))
    print(f"ok F{k} {time.time() - t0:.0f}s", flush=True)


def main():
    only = [int(a) for a in sys.argv[1:]]
    for k in range(len(START)):
        if only and k not in only:
            continue
        if not only and os.path.exists(os.path.join(OUT, f"F{k}.mp4")):
            continue
        try:
            run(k)
        except Exception as e:
            print(f"FAIL F{k}: {e}", flush=True)


if __name__ == "__main__":
    main()
