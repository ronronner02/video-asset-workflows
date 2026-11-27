"""Motion-transfer clips: Daju dances the NEON chorus choreography, phrase by phrase. -> work/clips_mt/C<k>.mp4

usage: mt_gen.py [k ...]        (default: every missing clip; naming k regenerates it)
env:   H3_KEY, H3_URL (video endpoint), H3_CA (default work/server.crt)

Each clip is the server's ref2va mode with <Picture 1> = a 3D Daju frame on the neon stage (work/mt/daju_3d_a.png)
and <Video 1> = 5 s of the choreography skeleton (work/pose/chorus.npz from pose.py, drawn by pose_render.py).
The reference video must be a skeleton on black: given real footage, the model copies the footage (the dancers, the
set, even a hat) instead of moving Daju. Clip k starts on phrase k's downbeat (every 8 beats = 3.69 s) and runs
5 s, so neighbouring clips overlap by 1.3 s. The edit cuts on each downbeat, where the skeleton, and so the pose,
is continuous.
"""
import base64, hashlib, json, os, subprocess, sys, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ["H3_URL"].rstrip("/") + "/v1/videos"
KEY = os.environ["H3_KEY"]
CA = os.environ.get("H3_CA", os.path.join(ROOT, "work", "server.crt"))
OUT = os.path.join(ROOT, "work", "clips_mt")
SEG = os.path.join(ROOT, "work", "pose", "seg")
PICTURE = os.path.join(ROOT, "work", "mt", "daju_3d_a.png")
BEAT, PHRASE, N, SECONDS = 0.4617, 8, 6, 5
PROMPT = ("保持 <Picture 1> 的角色外观和霓虹舞台背景，让角色严格跟随 <Video 1> 中骨架的姿态、编舞动作和节奏跳舞。"
          "<Video 1> 只是动作骨架参考，画面中不要出现骨架线条或黑色背景。只有一个角色，全身入镜，镜头固定。")
os.makedirs(OUT, exist_ok=True)
os.makedirs(SEG, exist_ok=True)


def b64(path, mime):
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def req(method, url, **kw):
    for attempt in range(6):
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
    seg = os.path.join(SEG, f"C{k}.mp4")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "pose_render.py"), "chorus",
                    "--start", f"{k * PHRASE * BEAT:.4f}", "--dur", str(SECONDS), "--out", seg], check=True,
                   stdout=subprocess.DEVNULL)
    body = dict(mode="ref2va", seconds=SECONDS, size="416x736", steps=8, upscale="2k", prompt=PROMPT,
                reference_images=[b64(PICTURE, "image/png")], reference_videos=[b64(seg, "video/mp4")])
    key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]
    out = os.path.join(OUT, f"C{k}.mp4")
    job = out + ".job.json"
    jid = None
    if os.path.exists(job):
        old = json.load(open(job))
        if old.get("request_key") == key and req("GET", f"{API}/{old['id']}").json().get("status") not in (
                None, "failed", "error", "cancelled"):
            jid = old["id"]
    t0 = time.time()
    while jid is None:
        r = req("POST", API, json=body)
        js = r.json()
        if "id" in js:
            jid = js["id"]
            json.dump(dict(id=jid, request_key=key, start=k * PHRASE * BEAT), open(job, "w"))
            break
        if r.status_code == 429 or "busy" in r.text.lower():
            time.sleep(20)
            continue
        raise RuntimeError(f"C{k}: {r.status_code} {r.text[:300]}")
    while True:
        time.sleep(15)
        js = req("GET", f"{API}/{jid}").json()
        if js.get("status") in ("succeeded", "completed"):
            break
        if js.get("status") in ("failed", "error", "cancelled"):
            raise RuntimeError(f"C{k} {json.dumps(js)[:400]}")
    data = req("GET", f"{API}/{jid}/content").content
    if os.path.exists(out):
        os.replace(out, out[:-4] + f".old{int(time.time())}.mp4")
    open(out, "wb").write(data)
    print(f"ok C{k} {js.get('verified_media', {}).get('width')}x{js.get('verified_media', {}).get('height')} "
          f"{time.time() - t0:.0f}s", flush=True)


def main():
    only = [int(a) for a in sys.argv[1:]]
    for k in range(N):
        if only and k not in only:
            continue
        if not only and os.path.exists(os.path.join(OUT, f"C{k}.mp4")):
            continue
        try:
            run(k)
        except Exception as e:
            print(f"FAIL C{k}: {e}", flush=True)


if __name__ == "__main__":
    main()
