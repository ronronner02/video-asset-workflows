"""Shot list for "The Use of Nothing" (Tao Te Ching, chapter 11): writes work/shots.json, work/lines.json and
docs/storyboard.md.

The picture is cut to the edited reference score (see audio.py): every shot boundary sits on a beat, the title
lands on the score's lift (17.08 s), and the score's own near-silence (93.6-96.29 s) carries the "rest between
notes" beat. Shot boundaries are given as beat indices relative to the lift.

Narration lines carry a start offset inside their shot; tts.py measures the real spoken length and render.py
checks that each line ends before its shot does.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIFT, BEAT = 17.08, 0.53414
END = 113.62  # end of the edited score


def beat(k):
    return round(LIFT + BEAT * k, 3)


NO_TEXT = ("Absolutely no text, no calligraphy, no Chinese characters, no letters, no signature, no red seals, "
           "no stamps, no watermark, no border, no frame.")
PAPER = ("Traditional Chinese ink wash painting (shuimo) on aged cream xuan rice paper with visible paper fibers; "
         "expressive wet-on-wet brushwork, soft graded washes of charcoal and grey ink with restrained accents of "
         "indigo, ochre and a touch of vermilion, faint gold leaf flecks; vast misty negative space (liubai); "
         "cinematic 16:9 widescreen composition with the main subject inside the central horizontal band; "
         "museum-quality masterpiece. " + NO_TEXT)
WARM = ("Chinese ink wash painting on aged rice paper enriched with warm translucent color washes, glowing amber "
        "lamplight, deep soft shadows, delicate gongbi detail on the main subject, cinematic 16:9 widescreen "
        "composition with the main subject inside the central horizontal band, museum-quality masterpiece. "
        + NO_TEXT)
DARK = ("Ink painting on deep indigo-black paper using luminous gold ink and pale silver ink, fine glowing gold dust, "
        "mineral-pigment glow, the brushwork and paper grain of a traditional Chinese ink painting but set in a "
        "cosmic darkness, cinematic 16:9 widescreen composition with the main subject inside the central horizontal "
        "band, museum-quality masterpiece. " + NO_TEXT)
MOTION = (" Keep the traditional Chinese ink painting style, the paper texture, the colors and the composition "
          "exactly as in the image for the whole clip. Slow, calm, continuous cinematic motion in one direction. "
          "No new people, no faces turning to camera, no talking, no text, no scene change.")

# k0/k1: shot start/end as beat indices from the lift (None = fixed time); tone: paper | warm | dark
# kind: clip (key frame animated by the video model) | proc (drawn by render.py)
# anchor: generate FL2VA between the key frame and work/frames/<id>_end.png (made by end_crop.py)
# label: top-left station tag (zh, en); classic: chapter text drawn as vertical columns (traditional characters)
# lines: (offset s, zh, en[, tts rate])
SHOTS = [
    dict(id="S01", t0=0.0, k1=-21, tone="paper", label=("约公元前五〇〇年 · 函谷关", "c. 500 BCE · HANGU PASS"),
         lines=[(0.5, "两千五百年前，一位老人骑着青牛，西出函谷关", "2,500 years ago, an old man rode an ox west through the Hangu Pass.")],
         prompt="A vast misty mountain pass at dawn: an ancient fortified gate tower stands astride a narrow gorge "
                "road between towering cliffs; on the road below, a tiny lone old sage with a long white beard rides "
                "a grey-green water buffalo slowly westward, small in the lower-left third of the frame; layered "
                "mountains dissolve into mist, a pale sun disc low in the sky. Ultra-wide establishing shot. " + PAPER,
         video_prompt="Mist drifts slowly through the gorge, the tiny old sage on the ox walks slowly forward along "
                      "the road, the camera glides slowly forward toward the gate tower." + MOTION),
    dict(id="S02", k0=-21, k1=-10, tone="warm", label=None,
         lines=[(0.3, "守关人请他留下文字", "The gatekeeper begged him to write something down."),
                (2.8, "他写下五千言，就是《道德经》", "He left five thousand characters: the Tao Te Ching.")],
         prompt="Inside an ancient Chinese gatehouse at night, lit by a single small oil lamp: an old sage's wrinkled "
                "hand in a loose grey sleeve holds a slender brush and writes on a row of bound bamboo slips laid "
                "across a low wooden table; an inkstone and the lamp beside them; warm amber light on the bamboo, "
                "deep shadows behind. Close shot, the brush tip touching the bamboo; the marks on the slips are only "
                "soft abstract ink smudges, never readable characters. " + WARM,
         video_prompt="The old hand moves the brush slowly down the bamboo slip, the lamp flame flickers gently, "
                      "the camera pushes in very slowly." + MOTION),
    dict(id="S03", k0=-10, k1=0, tone="paper", label=("《道德经》 · 第十一章", "TAO TE CHING · CHAPTER 11"),
         reveal49=True,
         lines=[(0.4, "其中第十一章，只有四十九个字", "Chapter 11 is just forty-nine characters long."),
                (3.5, "讲的，是“空”", "It is about emptiness.")],
         prompt="A long scroll of bound blank bamboo slips unrolling through drifting clouds above an ink wash "
                "mountain landscape, the pale slips curving across the lower-left part of the frame like a bridge "
                "in the sky, the whole upper-right half of the frame calm empty misty sky, soft morning light. " + PAPER,
         anchor=True, seconds=5,  # take 1 (unanchored): the scroll's end reared up like a serpent
         video_prompt="The bamboo scroll stays still and flat, floating calmly; only the clouds drift slowly past "
                      "it and the mist moves; the camera rises gently." + MOTION),
    dict(id="S04", k0=0, k1=10, tone="paper", kind="proc", title=True, lines=[]),
    dict(id="S05", k0=10, k1=26, tone="paper", label=("车", "THE WHEEL"),
         classic="三十輻共一轂，當其無，有車之用。",
         lines=[(0.4, "三十根辐条，汇向一个车毂", "Thirty spokes meet at a single hub."),
                (3.6, "车毂中间是空的，车轴才能穿过，车才能走", "The hub is hollow, so the axle can pass through, and the cart can roll.")],
         prompt="A massive ancient Chinese Warring States chariot wheel with a dense ring of thirty thin straight "
                "wooden spokes, closely and evenly spaced like the rays of a sun, all converging into a round "
                "central hub that has an empty round hole at its very center, seen exactly face-on and filling the center of "
                "the frame; the chariot body only faintly suggested in pale ink behind it; dust and mist swirl around "
                "the iron-bound rim; a pale road beneath. " + PAPER,
         video_prompt="The great wheel turns slowly and steadily around its empty hub, dust and mist swirl around "
                      "the rim, the camera pushes in slowly toward the hollow hub." + MOTION),
    dict(id="S06", k0=26, k1=42, tone="warm", label=("器", "THE VESSEL"),
         classic="埏埴以為器，當其無，有器之用。",
         lines=[(0.4, "揉捏陶土，做成器皿", "Knead clay into a vessel."),
                (3.0, "我们用的从来不是陶土，而是中间那片空", "What we use is never the clay, but the empty space inside it.")],
         prompt="An ancient potter's two clay-covered hands shaping a wet clay jar on a slowly turning wooden "
                "potter's wheel, seen from a high angle so the dark round hollow opening of the jar is clearly "
                "visible at the center of the frame, wet clay sheen, soft daylight from the side, a few finished "
                "jars standing in the misty background. " + WARM,
         video_prompt="The potter's wheel spins steadily, the hands gently raise the clay walls and the dark hollow "
                      "inside the jar widens, the camera slowly descends toward the opening." + MOTION),
    dict(id="S07", k0=42, k1=58, tone="warm", label=("室", "THE ROOM"),
         classic="鑿戶牖以為室，當其無，有室之用。",
         lines=[(0.4, "凿开门窗，才有房屋", "Cut out a door and windows, and you have a house."),
                (3.2, "光能照进来，人能住进去，靠的都是那份空", "Light can come in and people can live there, all because of the empty space.")],
         prompt="Inside an empty ancient Chinese rammed-earth house with dark timber beams: an open doorway and a "
                "lattice window on the left let broad shafts of golden sunlight pour across the bare earthen floor, "
                "dust motes glowing in the beams; the room otherwise completely empty and quiet. " + WARM,
         video_prompt="The shafts of sunlight slowly sweep across the empty floor as the sun moves, dust motes "
                      "drift in the light, the camera slowly glides into the room." + MOTION),
    dict(id="S08", k0=58, k1=70, tone="paper", label=None,
         classic="故有之以為利，無之以為用。",
         lines=[(0.4, "“有”，带来便利；“无”，才让它有用", "What is there brings the benefit; what is not there makes it useful.")],
         prompt="A single bold circular ink brush stroke, an enso-like circle, on blank cream rice paper, placed in "
                "the left half of the frame: dense wet black ink where the stroke begins, fading into dry-brush "
                "streaks where it ends, the inside of the circle completely empty paper, faint grey mist wash along "
                "the bottom edge; the right half of the frame is empty paper. Minimalist. " + PAPER,
         video_prompt="The wet ink of the circle slowly bleeds and feathers into the paper fibers, faint mist "
                      "drifts along the bottom, the camera drifts slowly to the right." + MOTION),
    dict(id="S09", k0=70, k1=82, tone="dark", label=("两千多年后", "2,000+ YEARS LATER"),
         lines=[(0.3, "两千多年后，物理学家发现", "More than two thousand years later, physicists found"),
                (2.9, "连我们自己，也几乎是空的", "that even we ourselves are almost entirely empty.")],
         prompt="An old weathered human hand, palm open and facing up, painted in luminous gold and pale silver ink "
                "on deep indigo-black paper; the fingertips dissolve into countless tiny glowing gold particles and "
                "faint elliptical orbit rings drifting upward like stardust. " + DARK,
         anchor=True, seconds=5,  # take 1 (unanchored): the hand re-formed into an upright statue hand
         video_prompt="The open hand stays still; glowing gold particles stream up from the fingertips and swirl "
                      "into tiny orbits, the camera pushes slowly in toward the fingertips." + MOTION),
    dict(id="S10", k0=82, k1=98, tone="dark", label=("原子", "THE ATOM"), hud="atom",
         lines=[(0.3, "把一个原子放大成一座体育场", "Blow an atom up to the size of a stadium,"),
                (2.75, "原子核，只有中央一粒豌豆那么大", "and its nucleus is a pea in the middle."),
                (6.4, "其余，几乎全是空的", "Almost everything else is empty.")],
         prompt="An immense dark empty circular stadium seen from high above at a steep angle, its tiered rim drawn "
                "as faint concentric silver ink rings fading into darkness, the vast arena floor utterly empty; at "
                "the exact center a single tiny intensely glowing golden grain the size of a pea; faint thin "
                "elliptical orbit trails of pale blue ink sweep around the vast emptiness. " + DARK,
         anchor=True, seconds=5,  # take 1 (unanchored): turned into a painted crowd and a girl's face after 2 s
         video_prompt="Deep dark space stays empty: the tiny golden grain at the exact center pulses softly and the "
                      "faint silver and blue orbit rings rotate slowly around it, the camera pushes in very slowly. "
                      "Nothing else appears." + MOTION),
    dict(id="S11", k0=98, k1=116, tone="dark", label=("八十亿人", "8 BILLION PEOPLE"), hud="sugar",
         lines=[(0.6, "如果挤掉全人类身体里所有的空", "Squeeze all the empty space out of every human body,"),
                (3.7, "八十亿人，能装进一块方糖", "and all eight billion of us would fit in a sugar cube.")],
         prompt="A single small white sugar cube resting on a dark slate surface, glowing softly from within with "
                "golden light; above it a vast faint crowd of countless tiny human silhouettes painted in silver ink "
                "dissolving into streams of glowing gold particles that spiral down and condense into the cube; "
                "deep indigo-black background. " + DARK,
         video_prompt="Streams of glowing gold particles spiral down from the dissolving silver crowd and pour into "
                      "the sugar cube, which glows brighter, the camera pushes in slowly toward the cube." + MOTION),
    dict(id="S12", k0=116, k1=128, tone="warm", label=("满", "FULL"),
         lines=[(0.4, "可我们总想把一切填满", "Yet we keep trying to fill everything up."),
                (3.0, "杯子满了，就再也倒不进新茶", "Once the cup is full, no new tea will go in.")],
         prompt="An ancient pale celadon teacup on a dark wooden table, warm amber tea pouring into it from the spout "
                "of a dark clay teapot and overflowing, spilling over the rim and spreading across the table; curls "
                "of steam; warm low lamplight. " + WARM,
         video_prompt="Tea keeps pouring into the full cup and overflows steadily, spreading across the table, steam "
                      "curls upward, the camera stays still with a very slow push in." + MOTION),
    dict(id="S13", k0=128, t1=93.6, tone="paper", label=("琴", "THE ZITHER"),
         lines=[(0.5, "就连音乐，也离不开空", "Even music cannot do without emptiness."),
                (6.2, "音符之间的停顿……", "The pause between the notes...")],
         prompt="Close view of an old guqin, a seven-string Chinese zither, lying on a low table in a misty bamboo "
                "pavilion; a scholar's hand in a wide sleeve plucks one string, the vibrating string slightly "
                "blurred, faint concentric ripples of ink-wash sound waves spreading into the misty air. " + PAPER,
         video_prompt="The scholar's hand plucks the string, the string vibrates, soft ink ripples spread outward "
                      "through the mist, then the hand rests flat on the strings, the camera pushes in slowly." + MOTION),
    dict(id="S14", t0=93.6, t1=96.29, tone="paper", kind="proc", silence=True, lines=[]),
    dict(id="S15", t0=96.29, k1=None, t1=104.83, tone="paper", label=("《道德经》 · 第十一章", "TAO TE CHING · CHAPTER 11"),
         classic="故有之以為利，無之以為用。",
         lines=[(0.25, "……让旋律有了呼吸", "...is what lets the melody breathe."),
                (3.0, "有之以为利，无之以为用", "Being gives us the benefit; non-being gives us the use.", "-28%")],
         prompt="Ultra-wide ink wash landscape: a tiny ancient ox-cart with large spoked wheels travels along a "
                "winding road through vast misty mountains and a wide river, enormous empty sky and mist filling "
                "most of the frame, a pale sun. " + PAPER,
         # takes 1-4 grew a foreground pine. Naming "trees or branches" (even negated) and a camera push both
         # seemed to invite it, so the prompt only names what is in frame and the camera is locked off.
         anchor=True, seconds=5,
         video_prompt="Locked-off static camera on a wide open landscape. The tiny ox-cart creeps slowly along the "
                      "winding road far away, mist rolls slowly over the river, the open sky stays calm and "
                      "empty." + MOTION),
    dict(id="S16", t0=104.83, t1=END, tone="paper", label=None, endcard=True,
         lines=[(0.3, "空，不是一无所有", "Emptiness is not nothing at all.", "-16%"),
                (3.0, "而是万物发生的地方", "It is where everything gets room to happen.", "-16%")],
         prompt="An old sage riding a grey-green ox walks away into a sea of white mist, seen from behind, tiny, "
                "almost dissolved into blank rice paper in the lower center; only a few faint pale grey mountain "
                "peaks; a nearly empty composition that is mostly blank paper. " + PAPER,
         # takes 1-4 grew foreground branches or blossoms; same remedy as S15 (name only what is in frame, static)
         anchor=True, seconds=5,
         video_prompt="Locked-off static camera on a nearly blank sheet of rice paper. The tiny old sage on the ox "
                      "walks slowly away into the white mist far away, soft mist drifts, the blank paper stays "
                      "calm and empty." + MOTION),
]

CLASSIC_FULL = "三十輻共一轂當其無有車之用埏埴以為器當其無有器之用鑿戶牖以為室當其無有室之用故有之以為利無之以為用"
assert len(CLASSIC_FULL) == 49, len(CLASSIC_FULL)


def main():
    out = []
    for i, s in enumerate(SHOTS):
        s = dict(s)
        s["t0"] = s["t0"] if "t0" in s else beat(s.pop("k0"))
        if s.get("t1") is None:
            s["t1"] = beat(s["k1"]) if s.get("k1") is not None else SHOTS[i + 1].get("t0", beat(SHOTS[i + 1].get("k0", 0)))
        s.pop("k0", None), s.pop("k1", None)
        s["dur"] = round(s["t1"] - s["t0"], 3)
        s.setdefault("kind", "clip")
        if s["kind"] == "clip":
            s["image"] = s["id"]
            # generated length; render trims it, or slows it with frame blending when it is shorter than the shot
            s["seconds"] = s.get("seconds") or min(10, max(5, int(s["dur"] + 0.99)))
        out.append(s)
    for a, b in zip(out, out[1:]):
        assert abs(a["t1"] - b["t0"]) < 1e-6, (a["id"], a["t1"], b["t0"])
    lines = [dict(id=f"{s['id']}_{j}", shot=s["id"], t=round(s["t0"] + ln[0], 3), zh=ln[1], en=ln[2],
                  **({"rate": ln[3]} if len(ln) > 3 else {}))
             for s in out for j, ln in enumerate(s["lines"])]
    os.makedirs(os.path.join(ROOT, "work"), exist_ok=True)
    json.dump({"shots": out, "end": END, "classic": CLASSIC_FULL}, open(os.path.join(ROOT, "work", "shots.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(lines, open(os.path.join(ROOT, "work", "lines.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# Storyboard: 无之以为用 / The Use of Nothing", "",
          "Tao Te Ching, chapter 11. 16 shots, 1:53.6, cut to the edited reference score (beat 0.534 s; lift at "
          "17.08 s; the score's near-silence at 93.6–96.3 s).", "",
          "> 三十輻共一轂，當其無，有車之用。埏埴以為器，當其無，有器之用。鑿戶牖以為室，當其無，有室之用。"
          "故有之以為利，無之以為用。", "",
          "| Shot | Time | Music | Picture | On-screen text | Narration (zh / en) |", "|---|---|---|---|---|---|"]
    music = {"S01": "intro", "S04": "lift", "S05": "main", "S12": "breakdown", "S13": "build",
             "S14": "silence", "S15": "outro hit"}
    for s in out:
        pic = s.get("prompt", "").split(". ")[0] if s["kind"] == "clip" else (
            "Title: the character 無 bleeds onto rice paper" if s.get("title") else
            "Silence: one ink drop falls onto blank paper and spreads")
        txt = s.get("classic") or ("the 49 characters appear, all but 無 fade" if s.get("reveal49") else
                                   "无之以为用 / THE USE OF NOTHING" if s.get("title") else
                                   "此时无声胜有声" if s.get("silence") else "")
        if s.get("endcard"):
            txt = "《道德经》第十一章 / end card"
        nar = "<br>".join(f"{ln[1]} / *{ln[2]}*" for ln in s["lines"]) or "—"
        md.append(f"| {s['id']} | {s['t0']:.2f}–{s['t1']:.2f} ({s['dur']:.1f} s) | {music.get(s['id'], '')} | "
                  f"{pic} | {txt} | {nar} |")
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(out)} shots, {len(lines)} lines, ends {out[-1]['t1']}")
    for s in out:
        print(s["id"], s["t0"], s["t1"], s["dur"], s.get("seconds", "-"))


if __name__ == "__main__":
    main()
