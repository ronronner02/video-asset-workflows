"""Shot list for "Diving 6,000 m": writes work/shots.json (consumed by gen/render/audio) and docs/storyboard.md.

Each shot holds a still (or a procedural card), its duration, the depth readout, a chapter marker,
camera motion, ambience/SFX cues and the bilingual subtitle lines. Times are computed from durations.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STYLE = ("Cinematic digital oil painting with photographic realism, rich painterly brushwork, volumetric light, "
         "deep atmospheric perspective, film still, 16:9 composition, no text, no letters, no watermark, no logos.")
SUB = ("the crewed deep-sea submersible from the reference image (white hull, orange-red top fairing and sail, "
       "round front viewport, two folded manipulator arms, orange ducted stern thrusters, landing skids)")

# kind: still (generated image) | card (procedural cream infographic) | title | end
# motion: push | pull | pan_l | pan_r | rise | sink | drift
# amb: ambience bed for the shot; sfx: list of (offset seconds, cue name)
SHOTS = [
    dict(id="S01", dur=7.0, depth=0, motion="sink", amb="surface",
         chapter=("0 M", "海面 · 出发"),
         sfx=[(0.0, "waves_in")],
         lines=[("地球表面的百分之七十一，是海。", "Seventy-one percent of Earth's surface is ocean.", "七十一"),
                ("它的平均深度，约三千七百米。", "Its average depth is about 3,700 meters.", None)],
         prompt="Looking up from just beneath the ocean surface at golden sunrise: the underside of gently rolling "
                "waves forms a shimmering silver ceiling, Snell's window glowing in the centre, god rays fanning down "
                "into clear turquoise water, a few drifting particles and tiny bubbles, vast empty blue below."),
    dict(id="T00", kind="title", dur=6.0, depth=0, motion="sink", amb="surface",
         image="S01", sfx=[(0.2, "boom_soft")], lines=[]),
    dict(id="S02", dur=7.0, depth=0, motion="push", amb="surface", refs=["sub"],
         chapter=("0 M", "西太平洋 · 母船甲板"),
         sfx=[(0.5, "winch"), (5.6, "splash")],
         lines=[("我们坐进一个直径不到两米的钛合金球。", "We climb into a titanium sphere less than two meters wide.", "钛合金球"),
                ("然后，向下，一直向下。", "And then we go down. All the way down.", None)],
         prompt=f"Dawn at sea: {SUB} hangs from the steel A-frame crane at the stern of a white research mother ship, "
                "about to be lowered onto a calm swell, crew in orange overalls on deck, low warm sun on the horizon, "
                "pastel pink and gold sky reflected in the water, sea spray."),
    dict(id="S03", dur=7.0, depth=10, motion="sink", amb="shallow", refs=["sub"],
         chapter=("10 M", "透光层 · 下潜开始"),
         sfx=[(0.0, "bubbles_big")],
         lines=[("十米。红色最先消失。", "Ten meters. Red is the first color to vanish.", "红色"),
                ("海水吞掉了长波的光，世界开始变蓝。", "Water swallows the long wavelengths. The world turns blue.", None)],
         prompt=f"Just below the surface, {SUB} descends nose-down through bright turquoise water trailing a plume of "
                "silver bubbles, sun rays striking its hull, the orange paint already looking muted and brownish in the "
                "blue light, a small school of fish scattering, the bright rippled surface above."),
    dict(id="S04", dur=7.0, depth=60, motion="pan_l", amb="shallow",
         chapter=("60 M", "透光层 · 阳光之海"),
         lines=[("这里是透光层。", "This is the sunlight zone.", None),
                ("海洋里几乎所有的光合作用，都发生在这薄薄一层。", "Almost all of the ocean's photosynthesis happens in this thin layer.", "光合作用")],
         prompt="Open ocean at sixty meters: a gigantic swirling bait ball of thousands of silver sardines glittering in "
                "slanting sunbeams, a huge spotted whale shark gliding past beneath it, deep sapphire gradient below, "
                "plankton specks catching the light."),
    dict(id="S05", dur=7.0, depth=200, motion="sink", amb="twilight", refs=["sub"],
         chapter=("200 M", "暮光层 · 阳光的尽头"),
         sfx=[(1.0, "creak_soft")],
         lines=[("两百米，阳光走到了尽头。", "Two hundred meters. Sunlight reaches its end.", "尽头"),
                ("植物在这里，再也无法生长。", "No plant can grow down here.", None)],
         prompt=f"{SUB} small in the frame, sinking into deep indigo twilight water, the last faint blue glow fading far "
                "above it, its hull barely lit, floodlights still off, faint silhouettes of jellyfish around it, "
                "overwhelming emptiness, darkness gathering at the bottom of the frame."),
    dict(id="C01", kind="card", card="zones", dur=8.0, depth=200, motion="drift", amb="card",
         chapter=("THE OCEAN", "海洋的五层"),
         sfx=[(0.3, "paper")],
         lines=[("海洋被分成五层。", "The ocean is divided into five zones.", None),
                ("这一次，我们要穿过其中四层。", "Today, we will pass through four of them.", "四层")]),
    dict(id="S06", dur=7.0, depth=450, motion="rise", amb="twilight",
         chapter=("450 M", "暮光层 · 垂直迁徙"),
         lines=[("每天夜里，数十亿生物从这里上浮觅食。", "Every night, billions of creatures rise from here to feed.", None),
                ("地球上规模最大的迁徙，每晚都在发生。", "The largest migration on Earth happens every single night.", "最大的迁徙")],
         prompt="Twilight-zone midwater at dusk, a towering vertical column of countless small lanternfish, krill and "
                "translucent shrimp swimming upward toward a faint blue glow above, tiny blue photophores dotted along "
                "their bellies, a long glowing siphonophore chain drifting diagonally, deep navy darkness."),
    dict(id="S07", dur=6.5, depth=650, motion="push", amb="twilight",
         chapter=("650 M", "暮光层 · 桶眼鱼"),
         lines=[("它的头是透明的。", "Its head is transparent.", "透明"),
                ("一对绿色的眼睛，隔着头顶向上望。", "Two green eyes gaze upward through its own skull.", None)],
         prompt="Close portrait of a barreleye fish (Macropinna microstoma) hovering in black water: a perfectly "
                "transparent dome-shaped head filled with clear fluid, two glowing green tubular eyes inside looking "
                "upward, small mouth, large fins, softly lit by a dim cold light, tiny particles floating."),
    dict(id="S08", dur=6.5, depth=800, motion="drift", amb="twilight",
         chapter=("800 M", "暮光层 · 缺氧带"),
         lines=[("吸血鬼乌贼，名字吓人。", "The vampire squid has a frightening name.", None),
                ("其实，它只吃从上面飘落的海洋雪。", "In truth, it only eats the marine snow drifting down from above.", "海洋雪")],
         prompt="A vampire squid (Vampyroteuthis infernalis) with its dark red webbed cloak spread open like an "
                "umbrella, large deep-blue reflective eyes, glowing blue photophores at its arm tips, drifting in "
                "pitch-black water among slowly falling white specks of marine snow."),
    dict(id="S09", dur=7.0, depth=1000, motion="push", amb="midnight", refs=["sub"],
         chapter=("1,000 M", "午夜层 · 永夜"),
         sfx=[(0.6, "lights_on")],
         lines=[("一千米。从这里开始，再也没有一丝阳光。", "One thousand meters. From here on, no sunlight ever arrives.", "没有一丝阳光"),
                ("水压，是海面的一百倍。", "The pressure is one hundred times that at the surface.", "一百倍")],
         prompt=f"Total darkness: {SUB} has just switched on its floodlights, brilliant white beams cutting long cones "
                "through black water full of drifting particles, the hull lit only by its own lights, nothing else "
                "visible in any direction, deep black vignette."),
    dict(id="S10", dur=7.0, depth=1300, motion="push", amb="midnight",
         chapter=("1,300 M", "午夜层 · 生物发光"),
         sfx=[(0.5, "shimmer")],
         lines=[("但黑暗并不黑。", "But the dark is not dark.", None),
                ("这里大约四分之三的生物，都会自己发光。", "About three quarters of the animals here make their own light.", "自己发光")],
         prompt="View from inside a submersible through a thick round viewport into black water exploding with "
                "bioluminescence: streaks and swirls of electric blue and cyan sparks, a glowing comb jelly with "
                "rainbow-shimmering rows, pulsing jellyfish, a red-glowing siphonophore, like a night sky full of stars; "
                "the dark metal rim of the viewport frames the edge of the image."),
    dict(id="S11", dur=6.5, depth=1600, motion="push", amb="midnight",
         chapter=("1,600 M", "午夜层 · 鮟鱇鱼"),
         sfx=[(1.2, "lure")],
         lines=[("鮟鱇鱼在额前挂一盏灯，", "The anglerfish hangs a lantern before its face", None),
                ("等猎物自己游进嘴里。", "and waits for its prey to swim into its mouth.", "等")],
         prompt="A deep-sea anglerfish (female humpback anglerfish) in pitch-black water, its glowing blue-white lure "
                "dangling on a stalk in front of a huge mouth of needle-like translucent teeth, the lure light softly "
                "illuminating its rough dark skin, a tiny curious fish approaching the light."),
    dict(id="S12", dur=7.0, depth=2000, motion="pan_r", amb="midnight",
         chapter=("2,000 M", "午夜层 · 巨兽之战"),
         sfx=[(0.0, "whale_clicks")],
         lines=[("抹香鲸屏住呼吸，下潜到两千米。", "A sperm whale holds its breath and dives to two thousand meters.", None),
                ("它来这里，猎杀大王乌贼。", "It comes here to hunt the giant squid.", "大王乌贼")],
         prompt="Epic deep-sea battle in darkness: a massive sperm whale locked in combat with a giant squid, long "
                "pale tentacles with suckers wrapped around the whale's huge blocky head, faint scars, swirling "
                "particles, dramatic dim blue rim light, sense of colossal scale."),
    dict(id="S13", dur=6.5, depth=3000, motion="drift", amb="midnight",
         chapter=("3,000 M", "午夜层 · 小飞象章鱼"),
         lines=[("小飞象章鱼，", "The dumbo octopus", None),
                ("扇动一对耳朵一样的鳍，在深海里飞。", "flaps a pair of ear-like fins and flies through the deep.", "飞")],
         prompt="An adorable pale pink dumbo octopus (Grimpoteuthis) hovering gracefully above dark seafloor, its two "
                "large ear-like fins spread, webbed arms flared like a skirt, lit by a soft spotlight from the left, "
                "black background with specks of marine snow."),
    dict(id="S14", dur=7.0, depth=2500, motion="rise", amb="vent", refs=["sub"],
         chapter=("2,500 M", "大洋中脊 · 热液喷口"),
         sfx=[(0.0, "vent_roar")],
         lines=[("海底裂开了口子，喷出四百度的热液。", "The seafloor splits open and pours out water at 400 °C.", "四百度"),
                ("巨大的水压，让它沸腾不起来。", "The crushing pressure keeps it from boiling.", None)],
         prompt=f"A towering black smoker hydrothermal vent chimney on a mid-ocean ridge billowing thick black mineral "
                f"smoke, shimmering heat haze, rough sulfide spires crusted with minerals, lit by the floodlights of "
                f"{SUB} hovering at the right edge of the frame, dark blue-black water."),
    dict(id="S15", dur=7.0, depth=2500, motion="push", amb="vent",
         chapter=("2,500 M", "热液喷口 · 没有阳光的绿洲"),
         lines=[("没有阳光，这里的生命靠化学能活着。", "Without sunlight, life here runs on chemical energy.", "化学能"),
                ("巨型管虫，没有嘴，也没有胃。", "Giant tube worms have no mouth and no stomach.", None)],
         prompt="A dense thicket of giant tube worms (Riftia pachyptila) with long white tubes and vivid blood-red "
                "plumes, surrounded by ghostly white crabs, pale shrimp swarms and mussels, around a shimmering warm "
                "vent, lit by warm submersible floodlights against deep black water, an oasis of life."),
    dict(id="S16", dur=7.0, depth=3200, motion="pan_l", amb="deep",
         chapter=("3,200 M", "深海平原 · 鲸落"),
         sfx=[(0.5, "whale_moan")],
         lines=[("一头鲸死去，缓缓沉到海底。", "A whale dies and slowly sinks to the floor.", None),
                ("它的骨架，能养活一个群落几十年。", "Its skeleton can feed a whole community for decades.", "几十年")],
         prompt="A whale fall on the deep seafloor: the long arched skeleton of a great whale lying on grey sediment, "
                "bones covered in reddish fuzzy bone-eating worms, hagfish, crabs, sleeper sharks and octopus gathered "
                "around, lit by a single soft cone of light from above, marine snow drifting, solemn and beautiful."),
    dict(id="S17", dur=7.5, depth=4000, motion="sink", amb="abyss", refs=["sub"],
         chapter=("4,000 M", "深渊层 · 无尽平原"),
         sfx=[(0.8, "creak_deep")],
         lines=[("四千米，深渊层。", "Four thousand meters. The abyssal zone.", "深渊层"),
                ("水温只有两度，海洋雪终年不停地落下。", "The water is just 2 °C, and marine snow never stops falling.", None)],
         prompt=f"{SUB} seen from behind and above, gliding over an endless flat abyssal plain of fine grey sediment, "
                "its floodlights painting an oval pool of light on the seabed, countless white flakes of marine snow "
                "falling through the beams like a snowstorm, everything beyond the light pure black."),
    dict(id="S18", dur=6.5, depth=4500, motion="pan_r", amb="abyss",
         chapter=("4,500 M", "深渊层 · 海猪"),
         lines=[("一群海猪，在泥地上慢慢地走。", "A herd of sea pigs walks slowly across the mud.", "海猪"),
                ("它们是会走路的海参。", "They are sea cucumbers that walk.", None)],
         prompt="A small herd of translucent pinkish sea pigs (Scotoplanes) walking on stubby tube feet across soft grey "
                "abyssal mud, little leg-like papillae on their backs, trails in the sediment, lit by a warm floodlight "
                "pool, marine snow, black background."),
    dict(id="S19", dur=6.5, depth=5000, motion="push", amb="abyss",
         chapter=("5,000 M", "深渊层 · 三脚架鱼"),
         lines=[("三脚架鱼用长长的鳍，站在海底。", "The tripod fish stands on the seafloor on its long fins.", "站"),
                ("面朝水流，一动不动地等待。", "It faces the current and waits, perfectly still.", None)],
         prompt="Side view of a tripod fish (Bathypterois grallator), a slender elongated grey-brown deep-sea fish about "
                "thirty centimeters long with a fish-shaped body, tail and small eyes, resting motionless on the abyssal "
                "seafloor propped up on three extremely long thin stiff fin rays (two pelvic rays and the lower tail ray) "
                "like a camera tripod, its thin filament-like pectoral fins pointing forward over its head into the "
                "current, fine grey silt, side lighting from a submersible floodlight, marine snow, vast darkness behind. "
                "It is clearly a fish, not a bird or insect."),
    dict(id="S20", dur=6.5, depth=5500, motion="pan_l", amb="abyss",
         chapter=("5,500 M", "深渊层 · 锰结核"),
         lines=[("海底铺满了锰结核。", "The seafloor is paved with manganese nodules.", None),
                ("它们一百万年，只长几毫米。", "They grow just a few millimeters every million years.", "一百万年")],
         prompt="A field of black potato-sized polymetallic manganese nodules scattered densely across pale abyssal "
                "sediment, a delicate white glass sponge on a stalk and a purple brittle star among them, low raking "
                "floodlight creating long shadows, extreme stillness."),
    dict(id="S21", dur=7.5, depth=6000, motion="push", amb="abyss", refs=["sub"],
         chapter=("6,000 M", "深渊平原 · 终点"),
         sfx=[(2.4, "landing")],
         lines=[("六千米。我们到了。", "Six thousand meters. We have arrived.", "到了"),
                ("这是绝大多数海底所在的深度。", "This is the depth where most of the seafloor lies.", None)],
         prompt=f"{SUB} gently touching down on the abyssal seafloor, its landing skids pressing into the silt and "
                "raising a soft billowing cloud of sediment that glows in its floodlights, manipulator arms unfolding, "
                "darkness all around, quiet monumental moment."),
    dict(id="C02", kind="card", card="pressure", dur=8.0, depth=6000, motion="drift", amb="card",
         image="pressure_ink", chapter=("PRESSURE", "六千米的水压"),
         sfx=[(0.3, "paper")],
         lines=[("每平方厘米，承受约六百公斤。", "Every square centimeter bears about 600 kilograms.", "六百公斤"),
                ("就像八个人，站在你的指甲盖上。", "Like eight people standing on your fingernail.", None)],
         prompt="Minimal elegant ink illustration on warm cream paper: a single human fingertip seen from the side, "
                "and standing on its fingernail a neat stack of eight tiny human figures balanced on each other's "
                "shoulders, delicate black ink linework with soft grey wash and one small vermilion accent, lots of "
                "empty cream paper around, vintage scientific illustration style, no text."),
    dict(id="S22", dur=8.0, depth=6000, motion="push", amb="dark", lights_off=True,
         chapter=("6,000 M", "关掉所有的灯"),
         sfx=[(2.6, "lights_off"), (5.0, "spark")],
         lines=[("关掉所有的灯。", "Turn off every light.", None),
                ("然后，黑暗里亮起了一点光。", "And then, in the darkness, a single light appears.", "一点光")],
         prompt="View through the thick round viewport of a submersible at the bottom of the ocean: the floodlit "
                "seafloor of grey silt with a lone pale sea cucumber, marine snow drifting, beyond the light utter black; "
                "the inside of the cabin dim with a faint amber instrument glow on the viewport's metal rim."),
    dict(id="S23", dur=7.5, depth=6000, motion="sink", amb="trench",
         chapter=("BELOW 6,000 M", "超深渊带 · 海沟"),
         sfx=[(0.5, "boom_soft")],
         lines=[("而在六千米之下，海沟还在继续向下，", "Yet below six thousand meters, the trenches keep going down,", None),
                ("直到将近一万一千米。", "to nearly eleven thousand meters.", "一万一千米")],
         prompt="Underwater view at the edge of a colossal hadal ocean trench on the deep seafloor: the flat abyssal "
                "plain of grey sediment abruptly drops into a vast dark canyon whose steep rock walls plunge into absolute "
                "blackness, a pale cone of submersible floodlight grazing the near rim from above, marine snow falling "
                "into the abyss, deep blue-black water, overwhelming sense of depth and scale. Completely uninhabited: "
                "no people, no divers, no vehicles."),
    dict(id="S24", dur=8.0, depth=6000, motion="rise", amb="ascent", refs=["sub"],
         chapter=("6,000 M — 0 M", "上浮"),
         sfx=[(0.3, "ballast")],
         lines=[("人类绘制的火星地图，", "Our maps of Mars", None),
                ("比我们自己的海底，还要清晰。", "are sharper than our maps of our own seafloor.", "还要清晰")],
         prompt=f"Wide vertical-feeling view: {SUB} tiny in the frame, rising upward through an immense column of dark "
                "blue water, its lights a small warm point, far above a faint distant glow of the surface, a few "
                "bioluminescent sparks around, profound sense of solitude and scale."),
    dict(id="E00", kind="end", dur=11.0, depth=0, motion="drift", amb="end", image="S01",
         sfx=[(0.0, "waves_in")], lines=[]),
]

# Shared ink-card prompt for the zones infographic background (drawn over by the renderer).
CARDS = {
    "zones_paper": "Blank warm cream handmade paper texture with very subtle fibers, a faint grey ink wash of gentle "
                   "ocean waves along the top edge and soft fog of ink at the bottom, vignette, plenty of empty space, "
                   "traditional Chinese ink painting mood, no text.",
}

ZONES = [  # name zh, name en, top, bottom (m)
    ("透光层", "Sunlight", 0, 200),
    ("暮光层", "Twilight", 200, 1000),
    ("午夜层", "Midnight", 1000, 4000),
    ("深渊层", "Abyssal", 4000, 6000),
    ("超深渊带", "Hadal", 6000, 11000),
]

TITLE = dict(zh="深 渊", en="SIX THOUSAND METERS DOWN", sub="下潜六千米，我们会看见什么？")
END = dict(zh="深 渊", line="它一直都在那里，等着被看见。", en="It has always been there, waiting to be seen.")


def main():
    t = 0.0
    out = []
    for s in SHOTS:
        s = dict(s)
        s.setdefault("kind", "still")
        s.setdefault("refs", [])
        s.setdefault("sfx", [])
        s.setdefault("image", s["id"])
        s["t"], s["end"] = round(t, 3), round(t + s["dur"], 3)
        # subtitle lines split the shot evenly, leaving a short breath at the start
        n = len(s["lines"])
        subs = []
        if n:
            lead = 0.6
            span = (s["dur"] - lead - 0.4) / n
            for k, (zh, en, hl) in enumerate(s["lines"]):
                a = s["t"] + lead + k * span
                subs.append(dict(t=round(a, 3), end=round(a + span - 0.15, 3), zh=zh, en=en, hl=hl))
        s["subs"] = subs
        if s["kind"] == "still":
            s["prompt"] = s["prompt"] + " " + STYLE
        out.append(s)
        t += s["dur"]
    os.makedirs(os.path.join(ROOT, "work"), exist_ok=True)
    json.dump(dict(end=round(t, 3), shots=out, zones=ZONES, title=TITLE, endcard=END, cards=CARDS),
              open(os.path.join(ROOT, "work", "shots.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# 深渊 / Six Thousand Meters Down — Storyboard", "",
          "Generated from `scripts/storyboard.py`. Total length "
          f"{int(t // 60)}:{t % 60:04.1f}. Kinds: **still** = generated painting animated with a 2.5D parallax camera; "
          "**card** = cream ink infographic in the reference's interlude style; **title/end** = typographic cards.", "",
          "| # | Time | Depth | Kind | Camera | Ambience / SFX | Picture | Subtitles |",
          "|---|------|-------|------|--------|----------------|---------|-----------|"]
    for s in out:
        sfx = ", ".join(c for _, c in s["sfx"])
        pic = s.get("prompt", "").split(STYLE)[0].strip() or {"title": "Title card over the surface shot",
                                                              "end": "End card over the surface shot",
                                                              "card": f"Infographic card: {s.get('card')}"}[s["kind"]]
        if s["kind"] == "card":
            pic = f"Infographic card ({s['card']}). " + pic
        subs = "<br>".join(f"{x['zh']} / *{x['en']}*" for x in s["subs"])
        md.append(f"| {s['id']} | {int(s['t'] // 60)}:{s['t'] % 60:04.1f} | {s['depth']:,} m | {s['kind']} | "
                  f"{s['motion']} | {s['amb']}{'; ' + sfx if sfx else ''} | {pic} | {subs} |")
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(out)} shots, {t:.1f}s")


if __name__ == "__main__":
    main()
