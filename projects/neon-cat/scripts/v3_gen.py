"""Submit one H3 job from a JSON spec and download the result (resumable).

usage: v3_gen.py <spec.json> <out.mp4>
spec:  any request field (mode, seconds, size, steps, upscale, prompt, ...) plus
       _imgs: [paths] -> reference_images, _vids: [paths] -> reference_videos, _first: path -> input_reference.
       Relative paths resolve against the spec's folder.
env:   H3_KEY, H3_URL (video endpoint), H3_CA (default work/server.crt)
The job id is kept in <out>.job.json with a hash of the request, so a rerun with the same spec resumes the job.
"""
import base64, hashlib, io, json, os, sys, time
import requests
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ["H3_URL"].rstrip("/") + "/v1/videos"
KEY = os.environ["H3_KEY"]
CA = os.environ.get("H3_CA", os.path.join(ROOT, "work", "server.crt"))


def img(p, max_side=1472):
    im = Image.open(p).convert("RGB")
    im.thumbnail((max_side, max_side), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def vid(p):
    return "data:video/mp4;base64," + base64.b64encode(open(p, "rb").read()).decode()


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


def main():
    spec_path, out = sys.argv[1], sys.argv[2]
    base = os.path.dirname(os.path.abspath(spec_path))
    spec = json.load(open(spec_path, encoding="utf-8"))
    rp = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    body = {k: v for k, v in spec.items() if not k.startswith("_")}
    if "_imgs" in spec:
        body["reference_images"] = [img(rp(p)) for p in spec["_imgs"]]
    if "_vids" in spec:
        body["reference_videos"] = [vid(rp(p)) for p in spec["_vids"]]
    if "_first" in spec:
        body["input_reference"] = img(rp(spec["_first"]))
    key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]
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
        js = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text}
        if "id" in js:
            jid = js["id"]
            json.dump(dict(id=jid, request_key=key, spec=spec), open(job, "w"), ensure_ascii=False)
            print("job", jid, flush=True)
            break
        if r.status_code == 429 or "busy" in r.text.lower():
            time.sleep(20)
            continue
        raise SystemExit(f"submit failed: {r.status_code} {r.text[:400]}")
    while True:
        time.sleep(15)
        js = req("GET", f"{API}/{jid}").json()
        if js.get("status") in ("succeeded", "completed"):
            break
        if js.get("status") in ("failed", "error", "cancelled"):
            raise SystemExit(f"FAILED {os.path.basename(out)} {json.dumps(js)[:600]}")
    data = req("GET", f"{API}/{jid}/content").content
    if os.path.exists(out):
        os.replace(out, out[:-4] + f".old{int(time.time())}.mp4")
    open(out + ".part", "wb").write(data)
    os.replace(out + ".part", out)
    meta = json.load(open(job))
    meta["result"] = js
    json.dump(meta, open(job, "w"), ensure_ascii=False)
    print(f"ok {os.path.basename(out)} {js.get('verified_media')} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
