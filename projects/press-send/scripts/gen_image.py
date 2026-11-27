"""Generate one still via the htai91 OpenAI-compatible image endpoint.

usage: gen_image.py <out.png> <prompt-file> [ref.png ...]
env:   HTAI_KEY, IMG_MODEL (default gw/gpt-image-2), IMG_SIZE, HTTP(S)_PROXY
With reference images the edits endpoint is used to keep characters consistent.
"""
import base64, os, sys, time, requests

API = "https://htai91.com/v1"
KEY = os.environ["HTAI_KEY"]
MODEL = os.environ.get("IMG_MODEL", "gw/gpt-image-2")
SIZE = os.environ.get("IMG_SIZE", "1536x1024")
PROXIES = {"https": os.environ.get("HTTPS_PROXY", ""), "http": os.environ.get("HTTP_PROXY", "")}

out, prompt_file, refs = sys.argv[1], sys.argv[2], sys.argv[3:]
prompt = open(prompt_file, encoding="utf-8").read().strip()
headers = {"Authorization": f"Bearer {KEY}"}


def save(js):
    item = js["data"][0]
    if item.get("b64_json"):
        data = base64.b64decode(item["b64_json"])
    else:
        data = requests.get(item["url"], proxies=PROXIES, timeout=120).content
    open(out, "wb").write(data)


for attempt in range(4):
    try:
        t = time.time()
        if refs:
            files = [("image[]", (os.path.basename(r), open(r, "rb"), "image/png")) for r in refs]
            r = requests.post(f"{API}/images/edits", headers=headers, files=files,
                              data={"model": MODEL, "prompt": prompt, "size": SIZE, "n": 1},
                              proxies=PROXIES, timeout=600)
        else:
            r = requests.post(f"{API}/images/generations", headers=headers,
                              json={"model": MODEL, "prompt": prompt, "size": SIZE, "n": 1},
                              proxies=PROXIES, timeout=600)
        if r.status_code != 200:
            raise RuntimeError(f"{r.status_code} {r.text[:300]}")
        save(r.json())
        print(f"ok {out} {time.time() - t:.0f}s")
        break
    except Exception as e:
        print(f"attempt {attempt} failed: {e}", flush=True)
        time.sleep(10 * (attempt + 1))
else:
    sys.exit(1)
