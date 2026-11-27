"""Whole-clip audit strips: 12 evenly spaced frames per clip -> work/qc/<id>.jpg (and work/qc/all.jpg).

usage: audit.py [shot_id ...]   (default: every clip)
Check each strip for: Daju on model (beanie + orange goggles, DAJU jacket, cargo shorts, sneakers, striped tail),
a cheerful face with no eyebrows, exactly one character, no text, the same stage, no scene cut.
"""
import json, os, subprocess, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QC = os.path.join(ROOT, "work", "qc")
os.makedirs(QC, exist_ok=True)


def strip(sid):
    clip = os.path.join(ROOT, "work", "clips", f"{sid}.mp4")
    out = os.path.join(QC, f"{sid}.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-vf", "fps=2.4,scale=180:-1,tile=12x1",
                    "-frames:v", "1", out], check=True)
    return out


def main():
    shots = [s["id"] for s in json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))["shots"]]
    ids = [s for s in (sys.argv[1:] or shots) if os.path.exists(os.path.join(ROOT, "work", "clips", f"{s}.mp4"))]
    ims = [Image.open(strip(s)) for s in ids]
    if not ims:
        return
    sheet = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims)))
    y = 0
    for im in ims:
        sheet.paste(im, (0, y))
        y += im.height
    sheet.save(os.path.join(QC, "all.jpg" if not sys.argv[1:] else "_".join(ids) + ".jpg"), quality=88)
    print("audited", " ".join(ids))


if __name__ == "__main__":
    main()
