"""Animate storyboard key frames with the Minimax H3 image-to-video endpoint (I2VA, or FL2VA for
"anchor" shots), resumable.

usage: gen_video.py [shot_id ...]   # optional subset; existing clips are skipped unless named
env:   H3_SERVERS="url|key,url|key" (or H3_URL + H3_KEY for one server), H3_UPSCALE (none|2k, default 2k),
       H3_CA (server certificate to pin, default work/server.crt), HTTP(S)_PROXY
Each server runs one job at a time (max_inflight=1), so there is one worker thread per server, all pulling shots
from a shared queue in story order. A job record stores the server it was submitted to, so a resume polls the same one.
"""
import base64, hashlib, io, json, os, queue, sys, threading, time
import requests
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVERS = [tuple(x.split("|")) for x in os.environ.get("H3_SERVERS", "").split(",") if x] or     [(os.environ["H3_URL"], os.environ["H3_KEY"])]
SERVERS = [(u.rstrip("/") + "/v1/videos", k) for u, k in SERVERS]
UPSCALE = os.environ.get("H3_UPSCALE", "2k")
PROXIES = {"https": os.environ.get("HTTPS_PROXY", ""), "http": os.environ.get("HTTP_PROXY", "")}
OUT = os.path.join(ROOT, "work", "clips")
# The server's certificate is self-signed; pin it rather than turning verification off.
CA = os.environ.get("H3_CA", os.path.join(ROOT, "work", "server.crt"))
os.makedirs(OUT, exist_ok=True)


def data_url(path):
    im = Image.open(path).convert("RGB")
    im = im.resize((1376, 774), Image.LANCZOS)  # native 768P width; the server crops to 16:9
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=94)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def request_key(body):
    """Fingerprint of everything that determines the clip: prompt, mode, length, size and both frames."""
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]


def req(method, url, key, **kw):
    for attempt in range(6):
        try:
            r = requests.request(method, url, headers={"Authorization": f"Bearer {key}"}, proxies=PROXIES,
                                 timeout=300, verify=CA, **kw)
            if r.status_code < 500:
                return r
            print(f"  {r.status_code} retry", flush=True)
        except requests.RequestException as e:
            print(f"  {e.__class__.__name__} retry", flush=True)
        time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"{method} {url} kept failing")


def run(s, server):
    API, key = server
    out = os.path.join(OUT, f"{s['id']}.mp4")
    frame = data_url(os.path.join(ROOT, "work", "frames", f"{s['id']}.png"))
    body = dict(prompt=s["video_prompt"], mode="I2VA", seconds=s["seconds"],
                resolution="2K" if UPSCALE == "2k" else "768P", upscale=UPSCALE, input_reference=frame)
    if s.get("anchor"):  # pinned between the key frame and its end frame, so the clip cannot wander off
        end = os.path.join(ROOT, "work", "frames", f"{s['id']}_end.png")
        if not os.path.exists(end):
            raise RuntimeError(f"{s['id']} is anchored but {end} is missing; run gen_end_frames.py")
        body.update(mode="FL2VA", last_frame=data_url(end))
    t0 = time.time()
    job = out + ".job.json"
    if os.path.exists(job):
        # Resume a job submitted before a restart, but only if it was submitted with exactly this request.
        # A stale job file (prompt, mode or frames changed since) would otherwise re-download an old clip.
        old = json.load(open(job))
        old_server = next((x for x in SERVERS if x[0] == old.get("server")), None)
        if old.get("request_key") == request_key(body) and old_server:
            st = req("GET", f"{old_server[0]}/{old['id']}", old_server[1]).json().get("status")
            if st not in (None, "failed", "error", "cancelled"):
                return finish(s, out, old["id"], t0, old_server)
        os.remove(job)
    while True:
        r = req("POST", API, key, json=body)
        js = r.json()
        if "id" in js:
            break
        if "busy" in r.text.lower() or r.status_code == 429:
            time.sleep(20)
            continue
        raise RuntimeError(f"submit {s['id']}: {r.status_code} {r.text[:300]}")
    js["prompt"] = s["video_prompt"]
    js["request_key"] = request_key(body)
    js["server"] = API
    json.dump(js, open(job, "w"))
    finish(s, out, js["id"], t0, server)


def finish(s, out, vid, t0, server):
    API, key = server
    while True:
        time.sleep(15)
        js = req("GET", f"{API}/{vid}", key).json()
        if js.get("status") in ("succeeded", "completed"):
            break
        if js.get("status") in ("failed", "error", "cancelled"):
            raise RuntimeError(f"{s['id']} {json.dumps(js)[:400]}")
    data = req("GET", f"{API}/{vid}/content", key).content
    open(out + ".part", "wb").write(data)
    os.replace(out + ".part", out)
    print(f"ok {s['id']} {s['seconds']}s {js.get('delivery', {}).get('output_size')} {time.time() - t0:.0f}s "
          f"gpu{SERVERS.index(server)}", flush=True)


def main():
    path = os.path.join(ROOT, "work", "shots.json")
    only = set(sys.argv[1:])
    todo = queue.Queue()
    for sid in [s["id"] for s in json.load(open(path, encoding="utf-8"))["shots"]]:
        todo.put(sid)

    def worker(server):
        while True:
            try:
                sid = todo.get_nowait()
            except queue.Empty:
                return
            # re-read per shot so prompt and key-frame edits made while a long queue runs are picked up
            s = next(x for x in json.load(open(path, encoding="utf-8"))["shots"] if x["id"] == sid)
            if "video_prompt" not in s or (only and s["id"] not in only):
                continue
            if os.path.exists(os.path.join(OUT, f"{s['id']}.mp4")) and s["id"] not in only:
                continue
            if not os.path.exists(os.path.join(ROOT, "work", "frames", f"{s['id']}.png")):
                print(f"skip {s['id']}: no key frame yet", flush=True)
                continue
            try:
                run(s, server)
            except Exception as e:
                print(f"FAIL {s['id']}: {e}", flush=True)

    threads = [threading.Thread(target=worker, args=(sv,)) for sv in SERVERS]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


if __name__ == "__main__":
    main()
