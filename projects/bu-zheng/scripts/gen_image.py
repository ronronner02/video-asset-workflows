"""Generate one still via the htai91 image endpoint (gk/grok-image-2.0) and center-crop it to 16:9.

usage: gen_image.py <out.png> <prompt-file>
env:   HTAI_KEY, IMG_MODEL (default gk/grok-image-2.0), HTTP(S)_PROXY
The model returns 1152x768 whatever size is asked for, and its "url" field points at the provider's own loopback
address, so the image is requested inline (response_format=b64_json). The uncropped original is kept as
<out>.raw.jpg. The edits endpoint is not available for this model, so there are no reference images.
"""
import base64, io, os, sys, time
import requests
from PIL import Image

API = "https://htai91.com/v1"
KEY = os.environ["HTAI_KEY"]
MODEL = os.environ.get("IMG_MODEL", "gk/grok-image-2.0")
PROXIES = {"https": os.environ.get("HTTPS_PROXY", ""), "http": os.environ.get("HTTP_PROXY", "")}

out, prompt_file = sys.argv[1], sys.argv[2]
prompt = open(prompt_file, encoding="utf-8-sig").read().strip()

for attempt in range(4):
    try:
        t = time.time()
        r = requests.post(f"{API}/images/generations", headers={"Authorization": f"Bearer {KEY}"},
                          json={"model": MODEL, "prompt": prompt, "size": "1536x1024", "n": 1,
                                "response_format": "b64_json"}, proxies=PROXIES, timeout=600)
        if r.status_code != 200:
            raise RuntimeError(f"{r.status_code} {r.text[:300]}")
        data = base64.b64decode(r.json()["data"][0]["b64_json"])
        open(out[:-4] + ".raw.jpg", "wb").write(data)
        im = Image.open(io.BytesIO(data)).convert("RGB")
        w, h = im.size
        ch = round(w * 9 / 16)
        im.crop((0, (h - ch) // 2, w, (h - ch) // 2 + ch)).save(out)
        print(f"ok {out} {w}x{h} {time.time() - t:.0f}s")
        break
    except Exception as e:
        print(f"attempt {attempt} failed: {e}", flush=True)
        time.sleep(10 * (attempt + 1))
else:
    sys.exit(1)
