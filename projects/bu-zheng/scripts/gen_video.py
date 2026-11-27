"""Animate shots with the H3 video endpoint, resumable.

usage: gen_video.py [shot_id ...]   # optional subset; existing clips are skipped unless named
env:   H3_URL + H3_KEY, H3_UPSCALE (none|2k, default 2k), H3_CA (default work/server.crt),
       SHOTS_FILE (default work/shots.json), CLIPS_DIR (default work/clips), HTTP(S)_PROXY

Mode per shot, from what it supplies:
  key frame only                  -> I2VA
  key frame + end frame (anchor)  -> FL2VA (character refs are dropped: the mode rejects them)
  key frame + character refs      -> Hybrid
  character refs only             -> Ref2VA
Character refs are the sheets in work/refs/<name>.jpg. The server runs one job at a time, so shots run serially
in story order. A job record stores a fingerprint of the full request, and a resume only polls a saved job when
the request is unchanged (docs/solutions/design-patterns/image-to-video-start-end-frame-anchoring.md).
"""
import base64, hashlib, io, json, os, sys, time
import requests
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ["H3_URL"].rstrip("/") + "/v1/videos"
KEY = os.environ["H3_KEY"]
UPSCALE = os.environ.get("H3_UPSCALE", "2k")
PROXIES = {"https": os.environ.get("HTTPS_PROXY", ""), "http": os.environ.get("HTTP_PROXY", "")}
SHOTS_FILE = os.environ.get("SHOTS_FILE", os.path.join(ROOT, "work", "shots.json"))
OUT = os.environ.get("CLIPS_DIR", os.path.join(ROOT, "work", "clips"))
# The server's certificate is self-signed; pin it rather than turning verification off.
CA = os.environ.get("H3_CA", os.path.join(ROOT, "work", "server.crt"))
os.makedirs(OUT, exist_ok=True)


def data_url(path, frame=True):
    im = Image.open(path).convert("RGB")
    if frame:
        im = im.resize((1376, 774), Image.LANCZOS)  # native 768P width; the server crops to 16:9
    else:
        im.thumbnail((1376, 1376), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=94)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def request_key(body):
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]


def req(method, url, **kw):
    for attempt in range(6):
        try:
            r = requests.request(method, url, headers={"Authorization": f"Bearer {KEY}"}, proxies=PROXIES,
                                 timeout=300, verify=CA, **kw)
            if r.status_code < 500:
                return r
            print(f"  {r.status_code} retry", flush=True)
        except requests.RequestException as e:
            print(f"  {e.__class__.__name__} retry", flush=True)
        time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"{method} {url} kept failing")


def build(s):
    frames = os.path.join(ROOT, "work", "frames")
    body = dict(prompt=s["video_prompt"], seconds=s["seconds"],
                resolution="2K" if UPSCALE == "2k" else "768P", upscale=UPSCALE)
    frame = s.get("frame_path") or os.path.join(frames, f"{s['id']}.png")
    refs = [os.path.join(ROOT, "work", "refs", f"{r}.jpg") for r in s.get("refs", [])]
    has_frame = not s.get("no_frame")
    if has_frame:
        body["input_reference"] = data_url(frame)
    # FL2VA takes no reference images (the server answers "expected Hybrid"); anchored shots carry identity in
    # their two frames instead
    if refs and not (has_frame and s.get("anchor")):
        body["reference_images"] = [data_url(r, frame=False) for r in refs]
    if has_frame and s.get("anchor"):
        end = os.path.join(frames, f"{s['id']}_end.png")
        body.update(mode="FL2VA", last_frame=data_url(end))
    elif has_frame and refs:
        body["mode"] = "Hybrid"
    elif has_frame:
        body["mode"] = "I2VA"
    else:
        body.update(mode="Ref2VA", ratio="16:9")
    return body


def run(s):
    out = os.path.join(OUT, f"{s['id']}.mp4")
    body = build(s)
    t0 = time.time()
    job = out + ".job.json"
    if os.path.exists(job):
        old = json.load(open(job))
        if old.get("request_key") == request_key(body):
            st = req("GET", f"{API}/{old['id']}").json().get("status")
            if st not in (None, "failed", "error", "cancelled"):
                return finish(s, out, old["id"], t0)
        os.remove(job)
    while True:
        r = req("POST", API, json=body)
        js = r.json()
        if "id" in js:
            break
        if "busy" in r.text.lower() or r.status_code == 429:
            time.sleep(20)
            continue
        raise RuntimeError(f"submit {s['id']}: {r.status_code} {r.text[:300]}")
    js.update(prompt=s["video_prompt"], request_key=request_key(body), refs=s.get("refs", []))
    json.dump(js, open(job, "w"))
    finish(s, out, js["id"], t0)


def finish(s, out, vid, t0):
    while True:
        time.sleep(15)
        js = req("GET", f"{API}/{vid}").json()
        if js.get("status") in ("succeeded", "completed"):
            break
        if js.get("status") in ("failed", "error", "cancelled"):
            raise RuntimeError(f"{s['id']} {json.dumps(js)[:400]}")
    data = req("GET", f"{API}/{vid}/content").content
    open(out + ".part", "wb").write(data)
    os.replace(out + ".part", out)
    print(f"ok {s['id']} {js.get('mode')} {s['seconds']}s {js.get('delivery', {}).get('output_size')} "
          f"{time.time() - t0:.0f}s", flush=True)


def main():
    only = set(sys.argv[1:])
    ids = [s["id"] for s in json.load(open(SHOTS_FILE, encoding="utf-8-sig"))["shots"]]
    for sid in ids:
        # re-read per shot so prompt and key-frame edits made while a long queue runs are picked up
        s = next(x for x in json.load(open(SHOTS_FILE, encoding="utf-8-sig"))["shots"] if x["id"] == sid)
        if "video_prompt" not in s or (only and sid not in only):
            continue
        if os.path.exists(os.path.join(OUT, f"{sid}.mp4")) and sid not in only:
            continue
        if not s.get("no_frame") and not os.path.exists(s.get("frame_path") or
                                                         os.path.join(ROOT, "work", "frames", f"{sid}.png")):
            print(f"skip {sid}: no key frame yet", flush=True)
            continue
        try:
            run(s)
        except Exception as e:
            print(f"FAIL {sid}: {e}", flush=True)


if __name__ == "__main__":
    main()
