"""Contact sheet of the key frames (16:9 crops, labelled) -> work/sheet.jpg, for review.

usage: sheet.py [image ...]     # default: every frame in work/frames
"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
names = sys.argv[1:] or sorted(os.path.splitext(os.path.basename(p))[0]
                                for p in glob.glob(os.path.join(ROOT, "work", "frames", "*.png")))
tw, th, cols = 640, 360, 3
rows = (len(names) + cols - 1) // cols
sheet = Image.new("RGB", (tw * cols, th * rows), (0, 0, 0))
f = ImageFont.truetype(os.path.join(ROOT, "..", "..", "shared", "fonts", "Cinzel.ttf"), 28)
for k, n in enumerate(names):
    im = Image.open(os.path.join(ROOT, "work", "frames", n + ".png")).convert("RGB")
    w, h = im.size
    ch = int(w * 9 / 16)
    im = im.crop((0, (h - ch) // 2, w, (h - ch) // 2 + ch)).resize((tw, th), Image.LANCZOS)
    ImageDraw.Draw(im).text((12, 8), n, font=f, fill=(255, 220, 140))
    sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
sheet.save(os.path.join(ROOT, "work", "sheet.jpg"), quality=88)
print(len(names), "frames")
