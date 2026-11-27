"""Text-bearing prop textures for 《不爭》, drawn exactly -> bible/props/<name>.png

The image model cannot draw readable Chinese and has no reference-image edits, and the video model redraws any
blank area of a prop while it moves (two anchored S12 takes invented a signature in the cover's empty half). So a
prop that carries text is a texture drawn here, filled edge to edge with large type and printed graphics, and the
shot's first and last frames are built by compositing it into real frames (scripts/anchor_frames.py).

Each texture is RGBA in its own flat coordinates; the corners (0,0) (w,0) (w,h) (0,h) map to the prop's TL, TR, BR,
BL in a frame. Ink is straight-alpha colour, so a texture composites over the plate's own paper.

usage: props.py            writes every texture plus bible/props/sheet.jpg
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "..", "..", "shared", "fonts")
OUT = os.path.join(ROOT, "bible", "props")

NAVY = (36, 48, 70)
PAPER = (232, 230, 222)
INK = (34, 32, 30)
GRAPHITE = (58, 58, 62)


def font(name, size, var=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if var:
        f.set_variation_by_name(var)
    return f


def centered(d, y, text, f, fill, w):
    d.text(((w - f.getlength(text)) / 2, y), text, font=f, fill=fill)


def plan_cover(w=1000, h=1800):
    """Shen's bound proposal, revised edition: a full navy cover, title in the top third, and a printed plan of the
    river bend filling the rest (the long wall on the inner bank, the old quarter's houses on both banks), so no
    blank area is left for the video model to write into. 1000x1800 matches the physical cover in the S12 frames."""
    im = Image.new("RGBA", (w, h), PAPER + (255,))
    d = ImageDraw.Draw(im)
    m = 40
    d.rectangle((m, m, w - m, h - m), fill=NAVY + (255,))
    white = (236, 238, 240, 255)
    t = font("NotoSerifSC-VF.ttf", 128, "Bold")
    centered(d, 130, "柳湾片区", t, white, w)
    centered(d, 300, "防洪改造方案", t, white, w)
    centered(d, 490, "修订稿", font("NotoSerifSC-VF.ttf", 84, "SemiBold"), white, w)
    d.line((120, 650, w - 120, 650), fill=white, width=8)
    x0, y0, x1, y1 = 100, 720, w - 100, h - 100
    d.rectangle((x0, y0, x1, y1), outline=white, width=8)

    def bez(p, n=80):
        p = np.array(p, float)
        return [tuple(((1 - u) ** 3 * p[0] + 3 * u * (1 - u) ** 2 * p[1] + 3 * u ** 2 * (1 - u) * p[2]
                       + u ** 3 * p[3]).tolist()) for u in np.linspace(0, 1, n)]
    outer = bez([(x0, y0 + 160), (x0 + 420, y0 + 160), (x1, y0 + 420), (x1 - 40, y1)])
    inner = bez([(x0, y0 + 400), (x0 + 330, y0 + 400), (x1 - 250, y0 + 600), (x1 - 300, y1)])
    d.polygon(outer + inner[::-1], fill=(74, 98, 132, 255))              # the river
    d.line(outer, fill=white, width=8)
    d.line(inner, fill=white, width=8)
    d.line([(x - 4, y + 30) for x, y in inner[10:70]], fill=white, width=22)   # the proposed wall, bold
    # houses: a row along the outer bank (top right), a block of the old quarter inside the bend (bottom left)
    for k in range(6):
        x, y = outer[8 + k * 11]
        d.rectangle((x + 10, y - 120, x + 80, y - 50), outline=white, width=7)
    for r in range(4):
        for c in range(3 - r // 2):
            bx, by = x0 + 40 + c * 120, y0 + 520 + r * 120
            d.rectangle((bx, by, bx + 80, by + 70), outline=white, width=7)
    return im


def consent_form(w=1000, h=1300, signed=False):
    """The consent Gu signs in S32: a white sheet, big printed heading and line, his name in pencil when signed.
    Returned as ink only (transparent paper), because the plate's own sheet of paper stays."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((w / 2 - font("NotoSerifSC-VF.ttf", 150, "Bold").getlength("同意书") / 2, 90), "同意书",
           font=font("NotoSerifSC-VF.ttf", 150, "Bold"), fill=INK + (235,))
    body = font("NotoSerifSC-VF.ttf", 74, "Medium")
    for k, line in enumerate(("柳湾片区", "透水改造方案")):
        d.text((440, 330 + k * 108), line, font=body, fill=INK + (225,))
    sx, sy = 428, 1001                                   # the pencil tip in the S32 key frame, in page coords
    sig = font("LXGWWenKaiTC-Medium.ttf", 120)
    d.line((sx - 20, sy + 8, sx + sig.getlength("顾守川") + 60, sy + 8), fill=INK + (150,), width=4)
    if signed:
        d.text((sx + 10, sy - 128), "顾守川", font=sig, fill=GRAPHITE + (215,))
    return im


TEXTURES = {"plan_cover": plan_cover, "consent_form": lambda: consent_form(signed=False),
            "consent_form_signed": lambda: consent_form(signed=True)}


def main():
    os.makedirs(OUT, exist_ok=True)
    thumbs = []
    for name, make in TEXTURES.items():
        im = make()
        im.save(os.path.join(OUT, f"{name}.png"))
        bg = Image.new("RGBA", im.size, (200, 196, 186, 255))
        bg.alpha_composite(im)
        th = bg.convert("RGB")
        th.thumbnail((420, 560))
        thumbs.append(th)
        print("wrote", name, im.size)
    sheet = Image.new("RGB", (440 * len(thumbs), 580), (24, 24, 26))
    for k, th in enumerate(thumbs):
        sheet.paste(th, (440 * k + 10, 10))
    sheet.save(os.path.join(OUT, "sheet.jpg"), quality=90)


if __name__ == "__main__":
    main()
