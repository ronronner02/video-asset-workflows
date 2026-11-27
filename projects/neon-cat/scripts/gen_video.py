"""Generate the clips on the H3 video endpoint, serially and resumably.

usage: gen_video.py [shot_id ...]   # default: every missing clip, in work/shots.json order (M01, inserts, M02..)
       gen_video.py --redo M05      # regenerate M05 (and nothing else; later chained clips must be redone too)
env:   H3_KEY, H3_URL (video endpoint), H3_UPSCALE (none|2k, default 2k),
       H3_CA (default work/server.crt)

Modes (see scripts/storyboard.py):
  M01            Ref2VA from the character sheets
  M02..M10       Hybrid: the previous master clip's last frame + the character sheets, so the take is continuous
  I01..I05       Hybrid: a zoomed crop of the master frame at the insert's cut-in beat + the character sheets, so
                 the close-up continues the same pose on the same stage (needs the master's work/timing.json entry;
                 run motion.py first). Passing an M01 stage frame as a Ref2VA reference made the model copy that
                 frame's wide composition instead.
The server runs one job at a time. A job record stores a fingerprint of the full request body, and a saved job is
resumed only if the request is unchanged (docs/solutions/design-patterns/image-to-video-start-end-frame-anchoring.md).
"""
import base64, hashlib, io, json, os, subprocess, sys, time
import cv2
import numpy as np
import requests
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ["H3_URL"].rstrip("/") + "/v1/videos"
KEY = os.environ["H3_KEY"]
UPSCALE = os.environ.get("H3_UPSCALE", "2k")
CA = os.environ.get("H3_CA", os.path.join(ROOT, "work", "server.crt"))
OUT = os.path.join(ROOT, "work", "clips")
FRAMES = os.path.join(ROOT, "work", "frames")
REFS = [os.path.join(ROOT, "work", "refs", f) for f in ("daju_front.png", "daju_turn.png")]
os.makedirs(OUT, exist_ok=True)
os.makedirs(FRAMES, exist_ok=True)


def data_url(path, frame=False):
    im = Image.open(path).convert("RGB")
    if frame:
        im = im.resize((768, 1366), Image.LANCZOS)
    else:
        im.thumbnail((1376, 1376), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=94)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def grab(clip, out, at=None):
    """Write one frame of a clip: the last frame, or the frame at `at` seconds."""
    pos = ["-sseof", "-0.06"] if at is None else ["-ss", str(at)]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *pos, "-i", clip, "-frames:v", "1", out], check=True)
    return out


def cat_box(img):
    """Bounding box of Daju: the orange of his fur and jacket (HSV hue 5-25, saturated, bright)."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (5, 120, 110), (25, 255, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    ys, xs = np.where(m > 0)
    x0, x1 = np.percentile(xs, [1, 99])
    y0, y1 = np.percentile(ys, [0.5, 99.5])
    return x0, y0, x1, y1


def insert_start(s):
    """Close-up start frame: the master frame at the insert's cut-in beat, cropped to 9:16 around Daju."""
    cfg = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
    tm_path = os.path.join(ROOT, "work", "timing.json")
    tm = json.load(open(tm_path)) if os.path.exists(tm_path) else {}
    if s["over"] not in tm:
        return None
    master = next(x for x in cfg["shots"] if x["id"] == s["over"])
    src = tm[s["over"]]["src"]
    src_t = src[min(s["beat"] - master["beat"], len(src) - 1)]
    full = grab(os.path.join(OUT, f"{s['over']}.mp4"), os.path.join(FRAMES, f"{s['id']}_master.png"), at=src_t)
    img = cv2.imread(full)
    H, W = img.shape[:2]
    x0, y0, x1, y1 = cat_box(img)
    cw = min(W, 0.88 * (x1 - x0))
    ch = cw * 16 / 9
    top = y0 - 0.12 * ch if s.get("crop") != "feet" else y1 + 0.06 * ch - ch
    left = int(np.clip((x0 + x1) / 2 - cw / 2, 0, W - cw))
    top = int(np.clip(top, 0, H - ch))
    crop = img[top:top + int(ch), left:left + int(cw)]
    out = os.path.join(FRAMES, f"{s['id']}_start.png")
    cv2.imwrite(out, cv2.resize(crop, (1440, 2560), interpolation=cv2.INTER_CUBIC))
    return out


def request_key(body):
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]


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


def build(s):
    body = dict(prompt=s["prompt"], seconds=s["seconds"], ratio="9:16",
                resolution="2K" if UPSCALE == "2k" else "768P", upscale=UPSCALE)
    refs = list(REFS)
    if s["kind"] == "master" and s["mode"] == "Hybrid":
        prev = os.path.join(OUT, f"{s['chain_from']}.mp4")
        if not os.path.exists(prev):
            return None
        start = grab(prev, os.path.join(FRAMES, f"{s['id']}_start.png"))
        body.update(mode="Hybrid", input_reference=data_url(start, frame=True))
    elif s["kind"] == "insert":
        if not os.path.exists(os.path.join(OUT, f"{s['over']}.mp4")):
            return None
        start = insert_start(s)
        if start is None:
            return None
        body.update(mode="Hybrid", input_reference=data_url(start, frame=True))
    else:
        body["mode"] = "Ref2VA"
    body["reference_images"] = [data_url(r) for r in refs]
    return body


def run(s):
    out = os.path.join(OUT, f"{s['id']}.mp4")
    body = build(s)
    if body is None:
        print(f"skip {s['id']}: its source clip is missing", flush=True)
        return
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
    js.update(prompt=s["prompt"], request_key=request_key(body), mode_sent=body["mode"])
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
    if os.path.exists(out):  # keep the replaced take for comparison
        os.replace(out, out[:-4] + f".old{int(time.time())}.mp4")
    open(out + ".part", "wb").write(data)
    os.replace(out + ".part", out)
    print(f"ok {s['id']} {js.get('mode')} {js.get('delivery', {}).get('output_size')} {time.time() - t0:.0f}s",
          flush=True)


def main():
    args = sys.argv[1:]
    redo = "--redo" in args
    only = [a for a in args if a != "--redo"]
    shots = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))["shots"]
    # the chain in order, then the inserts (each needs its master clip and that clip's timing)
    order = [s for s in shots if s["kind"] == "master"] + [s for s in shots if s["kind"] == "insert"]
    for s in order:
        if only and s["id"] not in only:
            continue
        if os.path.exists(os.path.join(OUT, f"{s['id']}.mp4")) and not redo:
            continue
        try:
            run(s)
        except Exception as e:
            print(f"FAIL {s['id']}: {e}", flush=True)
            if s["kind"] == "master":
                break  # the rest of the chain depends on this clip


if __name__ == "__main__":
    main()
