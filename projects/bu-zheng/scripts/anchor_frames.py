"""Build first/last anchor frames for prop shots by compositing a bible/props texture into real plate frames.

usage: anchor_frames.py [S11 S12 ...] [--check]
For every shot in ANCHORS: take the plate frame(s), find the prop's corners, replace the prop's face with the
texture (shaded by the plate's own light, so it sits in the scene), hide whatever the scene occludes, and write
work/frames/<start>.png and work/frames/<id>_end.png. --check writes work/qc/anchors_<id>.jpg with the fitted
quads only.

Why: the video model keeps a prop's text only if both pinned frames carry the identical design and the design
leaves no blank area to invent into (docs/video-production-workflow.md, "Props with text").

Plates for the S11/S12 document come from the navy-cover take of S12 (test/rejected/S12_unprinted.mp4): its
cover is a dark navy panel with a pale border, easy to segment in any frame. Both shots share the same two
anchors, mirrored: S12 slides the document out from under the door, S11 pushes it back in.
"""
import os, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
PROPS = os.path.join(ROOT, "bible", "props")

COVER_PLATE = os.path.join(WORK, "test", "rejected", "S12_unprinted.mp4")
# texture-space panel of the navy-cover take (its cover was drawn 1000x1800 with a 60 px border)
TAKE_COVER = np.float32([(0, 0), (1000, 0), (1000, 1800), (0, 1800)])
TAKE_PANEL = np.float32([(60, 60), (940, 60), (940, 1740), (60, 1740)])
# (shot, start plate time, end plate time, texture). Time 0.0 has the far third of the book under the door.
ANCHORS = {"S12": dict(plate=COVER_PLATE, start=0.0, end=4.9, texture="plan_cover", ref=4.9),
           "S11": dict(plate=COVER_PLATE, start=4.9, end=0.0, texture="plan_cover", ref=4.9)}


def read_frame(path, t):
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.set(cv2.CAP_PROP_POS_FRAMES, min(int(round(t * cap.get(cv2.CAP_PROP_FPS))), n - 1))
    ok, f = cap.read()
    cap.release()
    if not ok:
        raise SystemExit(f"cannot read {path} at {t}")
    return f


def panel_quad(f):
    """Corners of the navy panel, ordered TL (spine, far), TR (far), BR (near), BL (spine, near)."""
    b, g, r = [c.astype(np.int16) for c in cv2.split(f)]
    v = np.maximum(np.maximum(b, g), r)
    m = ((b - r > 18) & (v < 150) & (v > 20)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((35, 35), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
    nl, lab, st, _ = cv2.connectedComponentsWithStats(m)
    k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    c = max(cv2.findContours((lab == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0],
            key=cv2.contourArea)
    hull = cv2.convexHull(c)
    for eps in np.linspace(0.004, 0.08, 80):
        ap = cv2.approxPolyDP(hull, eps * cv2.arcLength(hull, True), True)
        if len(ap) <= 4:
            break
    q = ap.reshape(-1, 2).astype(np.float32)
    # order: far edge = the two corners with smallest y; TL is the far corner with smaller x
    far = q[np.argsort(q[:, 1])[:2]]
    near = q[np.argsort(q[:, 1])[2:]]
    tl, tr = far[np.argsort(far[:, 0])]
    bl, br = near[np.argsort(near[:, 0])]
    return np.float32([tl, tr, br, bl]), (lab == k).astype(np.uint8)


def cover_quad(panel):
    """The whole physical cover (texture corners) from the take's navy panel."""
    return cv2.perspectiveTransform(TAKE_COVER[None], cv2.getPerspectiveTransform(TAKE_PANEL, panel))[0]


def full_cover_quad(f, ref_cover, ref_panel):
    """Cover quad in frame f even if its far part is under the door: the panel's near edge (BR, BL) is always
    visible, so move the fully visible reference cover by the similarity transform that maps its near edge onto
    this frame's near edge. Returns (cover quad, door line as two points or None)."""
    panel, _ = panel_quad(f)
    src = np.float32([ref_panel[3], ref_panel[2]])
    dst = np.float32([panel[3], panel[2]])
    M, _ = cv2.estimateAffinePartial2D(src, dst)
    cov = cv2.transform(ref_cover[None], M)[0]
    est_panel = cv2.transform(ref_panel[None], M)[0]
    hidden = np.linalg.norm(panel[0] - panel[3]) < 0.9 * np.linalg.norm(est_panel[0] - est_panel[3])
    return cov, ((panel[0], panel[1]) if hidden else None)


def composite(f, quad, tex, door=None):
    """Replace the prop face inside quad with the texture, lit by the plate."""
    H, W = f.shape[:2]
    th, tw = tex.shape[:2]
    Hm = cv2.getPerspectiveTransform(np.float32([(0, 0), (tw, 0), (tw, th), (0, th)]), quad)
    rgb = cv2.warpPerspective(tex[..., :3], Hm, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    a = cv2.warpPerspective(tex[..., 3], Hm, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    face = np.zeros((H, W), np.uint8)
    cv2.fillPoly(face, [quad.astype(np.int32)], 1)
    if door is not None:                       # keep only the side of the door line facing the camera
        (x0, y0), (x1, y1) = door
        yy, xx = np.mgrid[0:H, 0:W]
        side = (x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0)
        face &= (side > 0).astype(np.uint8)
    a = a * cv2.GaussianBlur(face.astype(np.float32), (0, 0), 1.2)
    # plate light: luminance of the plate's own cover, smoothed, normalised to its median
    fl = f.astype(np.float32) / 255
    lum = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    inside = face > 0
    sm = cv2.GaussianBlur(lum * inside, (0, 0), 25) / np.maximum(cv2.GaussianBlur(inside.astype(np.float32), (0, 0), 25), 1e-4)
    shade = np.clip(sm / max(float(np.median(sm[inside])), 1e-3), 0.6, 1.4)[..., None] if inside.any() else 1.0
    grain = (fl - cv2.GaussianBlur(fl, (0, 0), 1.5)) * 0.6
    out = fl * (1 - a[..., None]) + np.clip(rgb * shade + grain, 0, 1) * a[..., None]
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


def build(sid, check=False):
    spec = ANCHORS[sid]
    tex = cv2.imread(os.path.join(PROPS, spec["texture"] + ".png"), cv2.IMREAD_UNCHANGED)
    tex = cv2.cvtColor(tex, cv2.COLOR_BGRA2RGBA)[..., [2, 1, 0, 3]]   # keep BGR order with alpha last
    ref = read_frame(spec["plate"], spec["ref"])
    ref_panel, _ = panel_quad(ref)
    ref_cover = cover_quad(ref_panel)
    outs, vis = [], []
    for t in (spec["start"], spec["end"]):
        f = read_frame(spec["plate"], t)
        cov, door = full_cover_quad(f, ref_cover, ref_panel)
        outs.append(composite(f, cov, tex, door))
        v = f.copy()
        cv2.polylines(v, [cov.astype(np.int32)], True, (0, 0, 255), 6)
        if door is not None:
            cv2.line(v, tuple(int(x) for x in door[0]), tuple(int(x) for x in door[1]), (0, 255, 255), 6)
        vis += [cv2.resize(v, (960, 540)), cv2.resize(outs[-1], (960, 540))]
    os.makedirs(os.path.join(WORK, "qc"), exist_ok=True)
    cv2.imwrite(os.path.join(WORK, "qc", f"anchors_{sid}.jpg"), np.vstack([np.hstack(vis[:2]), np.hstack(vis[2:])]),
                [cv2.IMWRITE_JPEG_QUALITY, 88])
    if check:
        return
    cv2.imwrite(os.path.join(WORK, "anchors", f"{sid}_start.png"), outs[0])
    cv2.imwrite(os.path.join(WORK, "frames", f"{sid}_end.png"), outs[1])
    print("anchors", sid)


if __name__ == "__main__":
    ids = [a for a in sys.argv[1:] if not a.startswith("--")] or list(ANCHORS)
    os.makedirs(os.path.join(WORK, "anchors"), exist_ok=True)
    for sid in ids:
        build(sid, "--check" in sys.argv)
