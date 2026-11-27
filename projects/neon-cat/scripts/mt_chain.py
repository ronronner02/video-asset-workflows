"""Chained motion-transfer clips: one continuous take of the NEON chorus. -> work/clips_mt/K<k>.mp4, work/mt_chain.json

usage: mt_chain.py [k ...]     (default: every missing link in order; naming k regenerates it, and the links
                               after it must be regenerated too because each starts on its predecessor's frame)
env:   H3_KEY, H3_URL, H3_CA

Link 0 is C0 from mt_gen.py: it starts from the standing reference picture, so its dance trails the skeleton by
about 0.6 s while it eases out of that pose. Each later link k:
  - cuts in at beat CUTS[k] (output time t_k);
  - <Picture 1> is the previous link's frame at t_k. In this mode the first reference image becomes the first frame,
    so the join is seamless;
  - <Picture 2> is the canonical front view of Daju (work/mt/daju_3d_a.png). Without it, a side or back view as
    the first frame lets the model reinvent his face (goggles over the eyes, eyebrows);
  - <Video 1> is the skeleton from t_k + LEAD. Every clip, chained or fresh, trails its skeleton by ~0.55 s
    (measured by pose, mt_posesync.py; the motion-energy correlation of mt_sync.py has twin peaks a beat apart),
    so driving the link that far ahead makes its first frame, and everything after it, line up with the music.
The lag of every link is then measured by pose and stored; render_mt.py plays each link from it.
"""
import base64, io, json, os, subprocess, sys, time
import numpy as np
import requests
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mt_posesync import lag_of  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ["H3_URL"].rstrip("/") + "/v1/videos"
KEY = os.environ["H3_KEY"]
CA = os.environ.get("H3_CA", os.path.join(ROOT, "work", "server.crt"))
CLIPS = os.path.join(ROOT, "work", "clips_mt")
SEG = os.path.join(ROOT, "work", "pose", "seg")
CANON = os.path.join(ROOT, "work", "mt", "daju_3d_a.png")
STATE = os.path.join(ROOT, "work", "mt_chain.json")
BEAT, FPS = 0.4617, 24
NB, HOLD = 48, 1.5
CUTS = [0, 9, 19, 29, 39]          # beat where each link takes over
LEAD = 0.55
PROMPT = ("以 <Picture 1> 作为首帧继续画面，角色的外观（脸、大眼睛、毛色、黑色毛线帽、帽子上方的橙色护目镜、橙色DAJU夹克、"
          "黑色工装短裤、橙白运动鞋）严格保持与 <Picture 2> 一致，护目镜始终戴在帽子上方，不遮住眼睛，没有眉毛，表情开心。"
          "角色严格跟随 <Video 1> 中骨架的姿态、编舞动作和节奏跳舞。<Video 1> 只是动作骨架参考，画面中不要出现骨架线条或"
          "黑色背景。保持 <Picture 1> 的霓虹舞台背景，只有一个角色，全身入镜，镜头固定。")


def img_url(path, frame_at=None, clip=None):
    if clip:
        tmp = path
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{frame_at:.4f}", "-i", clip, "-frames:v", "1", tmp],
                       check=True)
    im = Image.open(path).convert("RGB")
    im.thumbnail((832, 1472), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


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


def clip_time(link, t):
    """Clip time of link at output time t: frames depict skeleton time start + c - lag."""
    return t - link["start"] + link["lag"]


def run(k, state):
    prev = state[str(k - 1)]
    t_k = CUTS[k] * BEAT
    c_prev = clip_time(prev, t_k)
    first = os.path.join(SEG, f"K{k}_first.png")
    pic1 = img_url(first, c_prev, os.path.join(CLIPS, prev["file"]))
    start = t_k + LEAD
    last = k == len(CUTS) - 1
    seconds = 6 if last else 5
    seg = os.path.join(SEG, f"K{k}.mp4")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "pose_render.py"), "chorus", "--start",
                    f"{start:.4f}", "--dur", str(seconds), "--out", seg], check=True, stdout=subprocess.DEVNULL)
    body = dict(mode="ref2va", seconds=seconds, size="416x736", steps=8, upscale="2k", prompt=PROMPT,
                reference_images=[pic1, img_url(CANON)],
                reference_videos=["data:video/mp4;base64," + base64.b64encode(open(seg, "rb").read()).decode()])
    t0 = time.time()
    while True:
        r = req("POST", API, json=body)
        js = r.json()
        if "id" in js:
            break
        if r.status_code == 429 or "busy" in r.text.lower():
            time.sleep(20)
            continue
        raise RuntimeError(f"K{k}: {r.status_code} {r.text[:300]}")
    jid = js["id"]
    while True:
        time.sleep(15)
        js = req("GET", f"{API}/{jid}").json()
        if js.get("status") in ("succeeded", "completed"):
            break
        if js.get("status") in ("failed", "error", "cancelled"):
            raise RuntimeError(f"K{k} {json.dumps(js)[:400]}")
    out = os.path.join(CLIPS, f"K{k}.mp4")
    if os.path.exists(out):
        os.replace(out, out[:-4] + f".old{int(time.time())}.mp4")
    open(out, "wb").write(req("GET", f"{API}/{jid}/content").content)
    lag, corr, _ = lag_of(out, start)
    state[str(k)] = dict(file=f"K{k}.mp4", cut_beat=CUTS[k], start=round(start, 4), lag=round(lag, 3),
                         corr=round(corr, 3), seconds=seconds, job=jid, first_from=f"{prev['file']}@{c_prev:.3f}s")
    json.dump(state, open(STATE, "w"), indent=1)
    print(f"ok K{k} lag {lag:+.2f}s corr {corr:.2f} {time.time() - t0:.0f}s", flush=True)


def main():
    lag0 = json.load(open(os.path.join(ROOT, "work", "mt_lag.json")))["C0"]["lag"]
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    state["0"] = dict(file="C0.mp4", cut_beat=0, start=0.0, lag=lag0, seconds=5)
    only = [int(a) for a in sys.argv[1:]]
    for k in range(1, len(CUTS)):
        if only and k not in only:
            continue
        if not only and str(k) in state and os.path.exists(os.path.join(CLIPS, state[str(k)]["file"])):
            continue
        try:
            run(k, state)
        except Exception as e:
            print(f"FAIL K{k}: {e}", flush=True)
            break


if __name__ == "__main__":
    main()
