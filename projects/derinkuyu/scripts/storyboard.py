"""Shot list for "The City Beneath": writes work/shots.json (consumed by gen/render/audio) and docs/storyboard.md.

Each shot holds a still (or a procedural card), its duration, an optional depth readout (None hides the gauge),
a chapter marker, camera motion, a light grade, ambience/SFX cues and the bilingual subtitle lines.
Times are computed from durations.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STYLE = ("Cinematic digital oil painting with photographic realism, rich painterly brushwork, warm chiaroscuro, "
         "volumetric light and floating dust, film still, 16:9 composition, no text, no letters, no watermark, no logos.")
GIRL = ("the village girl from the reference image (about nine years old, dark braided hair under a faded vermilion-red "
        "wool headscarf, undyed cream linen dress with a brown woollen vest)")
MAN = ("the man from the reference image (Turkish villager in his forties, 1960s, moustache, flat cap, rolled-up white "
       "shirt sleeves, dusty grey trousers)")
TUFF = "hand-carved soft pale honey-beige volcanic tuff rock with visible chisel marks"

# kind: still (generated image) | card (procedural cream infographic) | title | end
# motion: push | pull | pan_l | pan_r | rise | sink | drift
# grade: lamp (warm oil-lamp interior) | day (surface daylight) | shaft (cold daylight falling into the dark) | dusk
# amb: ambience bed; sfx: list of (offset seconds, cue name); depth: metres below ground or None (no gauge)
SHOTS = [
    dict(id="S01", dur=7.0, depth=None, motion="push", grade="lamp", amb="house", refs=["man"],
         chapter=("1963", "土耳其 · 代林库尤"),
         sfx=[(0.8, "hammer"), (2.0, "hammer"), (3.1, "hammer"), (3.5, "crumble"), (3.9, "wind_gust")],
         lines=[("1963年，土耳其中部，一个男人在翻修自家的房子。", "1963, central Turkey. A man is renovating his house.", None),
                ("他敲开一面墙，墙后吹来一阵冷风。", "He breaks through a wall, and cold air rushes out.", "冷风")],
         prompt=f"Inside a humble old stone village house in 1963 lit by a kerosene lantern: {MAN} swings a sledgehammer "
                "and has just broken a ragged hole through a whitewashed plaster wall, chunks of plaster and dust "
                "exploding outward in the lantern light, and behind the hole only deep cold darkness, a faint draft "
                "lifting the dust toward him, rugs, copper pots and a wooden chair in the room."),
    dict(id="S02", dur=7.0, depth=None, motion="push", grade="lamp", amb="cave",
         chapter=("1963", "墙的后面"),
         sfx=[(0.5, "wind_gust"), (3.0, "drip")],
         lines=[("墙的后面，是一段通往地下的台阶。", "Behind the wall, a stairway leads underground.", None),
                ("台阶的尽头，是一座城。", "At the bottom of the stairs lies a city.", "一座城")],
         prompt=f"Point of view through a ragged hole in a broken plaster wall: a narrow stairway of {TUFF} descends "
                "steeply into darkness, lit only by the warm cone of a kerosene lantern held at the edge of the frame, "
                "the passage curving away into blackness below, dust hanging in the air, mysterious and inviting."),
    dict(id="T00", kind="title", dur=6.0, depth=None, motion="push", grade="lamp", amb="cave",
         image="S02", sfx=[(0.2, "boom_soft")], lines=[]),
    dict(id="S03", dur=7.0, depth=None, motion="pan_l", grade="day", amb="plain",
         chapter=("CAPPADOCIA", "卡帕多奇亚 · 火山之地"),
         lines=[("数百万年前，这里的火山接连喷发。", "Millions of years ago, volcanoes here erupted again and again.", None),
                ("厚厚的火山灰，压成了柔软的凝灰岩。", "Thick layers of ash pressed into soft volcanic tuff.", "凝灰岩")],
         prompt="Golden-hour panorama of the Cappadocia plateau in central Anatolia: a valley of pale cream and rose "
                "fairy chimneys and soft eroded tuff cliffs, ancient cave dwellings cut into the rock, a small stone "
                "village with flat roofs in the distance, and on the horizon the vast snow-capped cone of the Erciyes "
                "volcano under a hazy sky, long warm shadows, timeless landscape, no balloons, no modern buildings."),
    dict(id="S04", dur=7.0, depth=None, motion="push", grade="lamp", amb="cave",
         chapter=("TUFF", "凝灰岩 · 先软后硬"),
         sfx=[(0.4, "chisel"), (1.3, "chisel"), (2.1, "chisel"), (3.0, "chisel"), (4.4, "chisel"), (5.3, "chisel")],
         lines=[("刚挖开时，它软得能用铁凿一点点刻出来。", "Freshly cut, it is soft enough to carve with an iron chisel.", None),
                ("接触空气以后，又会慢慢变硬。", "Exposed to air, it slowly hardens.", "变硬")],
         prompt="Extreme close-up of a weathered hand holding a simple iron chisel against a wall of soft pale "
                "honey-beige volcanic tuff, a wooden mallet striking it, flakes and fine powder falling, parallel "
                "chisel grooves in the rock, a small clay oil lamp burning in a niche beside it casting warm "
                "flickering light, ancient times."),
    dict(id="S05", dur=7.0, depth=None, motion="rise", grade="lamp", amb="cave",
         chapter=("C. 800 BCE —", "一代又一代的开凿"),
         sfx=[(0.5, "rope"), (3.4, "rubble")],
         lines=[("最早的开凿，可能始于近三千年前。", "The first digging may have begun nearly three thousand years ago.", None),
                ("此后一代又一代人，不断向下挖。", "Generation after generation kept digging deeper.", "向下")],
         prompt=f"Ancient workers in simple tunics digging a new underground chamber in {TUFF}, one swinging a pick at "
                "the rock face, others filling woven baskets with rubble, a basket being hauled up a narrow vertical "
                "shaft on a rope toward a small square of daylight far above, clay oil lamps in wall niches, warm "
                "amber light, dust in the air."),
    dict(id="C01", kind="card", card="section", dur=9.0, depth=None, motion="drift", grade="card", amb="card",
         chapter=("CROSS-SECTION", "代林库尤剖面"), seal="剖面",
         sfx=[(0.3, "paper")],
         lines=[("它向下延伸约八十五米，", "It reaches down about eighty-five meters,", "八十五米"),
                ("一层叠着一层，像一座倒过来的高楼。", "level upon level, like a skyscraper turned upside down.", None)]),
    dict(id="S06", dur=7.0, depth=5, motion="pan_r", grade="lamp", amb="stable", refs=["girl"],
         chapter=("–5 M", "第一层 · 畜栏"),
         sfx=[(0.6, "goat_bell"), (3.8, "goat_bell")],
         lines=[("离地面最近的一层，留给了牲口。", "The level nearest the surface was kept for the animals.", "牲口"),
                ("它们的气味和热量，都留在最上面。", "Their smell and their warmth stayed at the top.", None)],
         prompt=f"An underground stable carved into {TUFF}: goats, sheep and a donkey in rock-cut stalls with stone "
                f"feeding troughs and straw on the floor, {GIRL} feeding a goat by hand, clay oil lamps in niches, warm "
                "amber light and soft shadows, a low arched passage leading deeper into darkness."),
    dict(id="S12", dur=7.0, depth=10, motion="drift", grade="lamp", amb="hall", refs=["girl"],
         chapter=("–10 M", "第二层 · 拱顶大厅"),
         sfx=[(1.0, "murmur")],
         lines=[("有人在这里上课，有人祈祷，有人生活。", "Here people studied, prayed, and simply lived.", "生活"),
                ("地下，不只是用来躲藏的地方。", "Underground was not only a place to hide.", None)],
         prompt=f"A long barrel-vaulted underground hall carved in {TUFF} with small study rooms opening off both sides, "
                f"an elderly teacher with a scroll and a few children sitting on rock benches, {GIRL} listening "
                "attentively in the foreground, many clay oil lamps in niches, warm golden light and soft dust, "
                "peaceful and scholarly."),
    dict(id="S07", dur=7.0, depth=15, motion="push", grade="lamp", amb="cave",
         chapter=("–15 M", "压榨间"),
         sfx=[(1.0, "drip")],
         lines=[("这里有酿酒的压榨池，也有榨油的石槽。", "Here are presses for wine and stone troughs for oil.", None),
                ("亚麻籽油，点亮了整座城的灯。", "Linseed oil lit every lamp in the city.", "点亮")],
         prompt=f"An ancient rock-cut wine and oil pressing room in {TUFF}: a large carved stone basin with a channel "
                "running into a lower collecting trough, heaps of dark grapes, a heavy wooden press beam, clay amphorae "
                "against the wall, dozens of tiny clay oil lamps glowing in niches, warm amber light, deep shadows."),
    dict(id="S08", dur=7.0, depth=20, motion="pan_l", grade="lamp", amb="cave",
         chapter=("–20 M", "储藏室"),
         lines=[("粮食、葡萄干、橄榄油，堆满了一间间石室。", "Grain, raisins and olive oil filled room after room.", None),
                ("足够全城的人，撑过好几个月。", "Enough to keep the whole city alive for months.", "好几个月")],
         prompt=f"A long underground storage chamber carved into {TUFF}: rows of huge clay storage jars half sunk into "
                "the floor, woven sacks of wheat, strings of dried figs and grapes hanging from wooden pegs, round "
                "storage bins cut into the walls, a single clay oil lamp, warm amber glow fading into darkness."),
    dict(id="S09", dur=7.0, depth=30, motion="rise", grade="lamp", amb="kitchen",
         chapter=("–30 M", "公共厨房"),
         sfx=[(0.5, "fire")],
         lines=[("厨房的穹顶，被几百年的炊烟熏得漆黑。", "Centuries of cooking smoke blackened the kitchen ceiling.", "漆黑"),
                ("烟顺着通风井，悄悄散了出去。", "The smoke slipped away up the ventilation shafts.", None)],
         prompt=f"An underground communal kitchen in {TUFF} with a domed ceiling stained jet-black by centuries of "
                "soot, a round clay tandir oven pit in the floor glowing with embers, flatbread baking on its walls, "
                "smoke curling upward toward a small dark hole in the ceiling, clay pots and copper vessels, women's "
                "hands kneading dough, firelight orange and deep shadow."),
    dict(id="S10", dur=7.0, depth=40, motion="sink", grade="shaft", amb="shaft",
         chapter=("–40 M", "通风井"),
         sfx=[(0.3, "wind_shaft")],
         lines=[("全城有五十多口通风井，直通地面。", "More than fifty shafts run straight up to the surface.", "五十多口"),
                ("新鲜空气，一路送到八十多米深处。", "They carry fresh air down more than eighty meters.", None)],
         prompt=f"Looking straight up a very deep, narrow, perfectly vertical ventilation shaft cut through {TUFF}, at "
                "the top a tiny bright circle of blue sky, a pale cold beam of daylight falling all the way down "
                "through the dust, the shaft walls glowing faintly where the light touches them, at the bottom edge "
                "the warm glow of an oil lamp in a side tunnel, dramatic vertical perspective."),
    dict(id="C02", kind="card", card="air", dur=8.0, depth=None, motion="drift", grade="card", amb="card",
         chapter=("BREATHING", "城市的呼吸"), seal="呼吸",
         sfx=[(0.3, "paper")],
         lines=[("无论地面是酷暑，还是严冬，", "Whether the surface bakes in summer or freezes in winter,", None),
                ("这里常年保持在十三度左右。", "down here it stays around 13 °C all year.", "十三度")]),
    dict(id="S11", dur=7.0, depth=55, motion="push", grade="lamp", amb="well",
         chapter=("–55 M", "水井"),
         sfx=[(1.2, "bucket"), (4.0, "drip")],
         lines=[("有些水井，并不通到地面。", "Some of the wells never reach the surface.", None),
                ("敌人在上面，就没法往水里下毒。", "So an enemy above could not poison the water.", "下毒")],
         prompt=f"A deep round stone well in an underground chamber of {TUFF}, a rope and wooden bucket hanging over "
                "it, the black water far below reflecting a small trembling lamp flame, wet glistening walls, a clay "
                "jug on the rim, warm lamplight above and cold darkness inside the well, intimate and quiet."),
    dict(id="S13", dur=7.5, depth=85, motion="push", grade="lamp", amb="church",
         chapter=("–85 M", "最深处 · 十字形教堂"),
         sfx=[(0.6, "boom_soft")],
         lines=[("八十五米深处，是一座十字形的教堂。", "Eighty-five meters down lies a cross-shaped church.", "十字形"),
                ("最深的地方，留给了信仰。", "The deepest place was kept for faith.", None)],
         prompt=f"The deepest chamber of an underground city: a simple cruciform church hall carved entirely out of "
                f"{TUFF}, four short arms meeting under a low carved ceiling, plain rock-cut pillars and an altar "
                "niche, a few clay oil lamps on the floor casting long warm shadows, utterly silent, sacred and austere, "
                "no people."),
    dict(id="S14", dur=7.0, depth=None, motion="pan_l", grade="dusk", amb="plain",
         chapter=("780 — 1180 CE", "拜占庭 · 战乱年代"),
         sfx=[(0.0, "hooves"), (2.0, "bell")],
         lines=[("可为什么要把城建在地下？", "But why build a city underground?", None),
                ("因为地面上，劫掠者一次又一次地到来。", "Because raiders came across the land again and again.", "劫掠者")],
         prompt="Dusk on the Cappadocian plain: a small medieval stone village with flat roofs in the foreground, "
                "villagers in simple robes hurrying with goats and bundles toward a low doorway in the rock, on the "
                "distant horizon a huge rising dust cloud of approaching horsemen with spears and banners silhouetted "
                "against a blood-orange sunset, fairy chimneys around, tense and ominous."),
    dict(id="S15", dur=7.0, depth=10, motion="sink", grade="lamp", amb="crowd", refs=["girl"],
         chapter=("REFUGE", "避难"),
         sfx=[(0.3, "footsteps")],
         lines=[("警报一响，整个村庄消失在了地下。", "When the alarm sounded, the whole village vanished underground.", None),
                ("据估计，这里最多能容纳约两万人，连同他们的牲口。", "It may have sheltered up to 20,000 people, with their livestock.", "两万人")],
         prompt=f"A stream of medieval villagers - families, elders, children - and goats descending a narrow stairway "
                f"of {TUFF} into the earth by lamplight, {GIRL} in the middle of the line holding a small clay oil "
                "lamp, looking back over her shoulder, bundles and baskets carried on backs, warm flickering light on "
                "worried faces, darkness ahead."),
    dict(id="S16", dur=7.0, depth=15, motion="push", grade="lamp", amb="cave",
         chapter=("THE DOOR", "滚石门"),
         sfx=[(1.2, "stone_roll"), (4.6, "stone_thud")],
         lines=[("每一层的入口，都有一扇圆形的滚石门。", "Each level could be sealed with a round rolling stone door.", "滚石门"),
                ("它只能从里面推动。", "It could only be moved from the inside.", None)],
         prompt=f"Inside a narrow underground tunnel of {TUFF}: two men straining to roll a massive round millstone-"
                "like stone door, taller than a man and thick as a forearm is long, along a carved side groove to seal "
                "the passage, a small hole in the centre of the stone, an oil lamp on the floor lighting them from "
                "below, dust falling, dramatic warm light and heavy shadow."),
    dict(id="C03", kind="card", card="door", dur=8.0, depth=None, motion="drift", grade="card", amb="card",
         image="door_ink", chapter=("THE DOOR", "滚石门"), seal="石门",
         sfx=[(0.3, "paper")],
         lines=[("一扇石门，重达五百公斤。", "A single door could weigh up to 500 kilograms.", "五百公斤"),
                ("里面的人推得动，外面的人却无从下手。", "Movable from within, impossible to grip from without.", None)],
         prompt="Minimal elegant ink illustration on warm cream paper: cross-section of a narrow rock tunnel with a "
                "huge round stone door, like a millstone with a hole in its centre, standing in a carved recess beside "
                "the passage, a small human figure next to it for scale, delicate black ink linework with soft grey "
                "wash and one small vermilion accent, lots of empty cream paper around, vintage archaeological "
                "illustration style, no text."),
    dict(id="S17", dur=7.0, depth=25, motion="push", grade="lamp", amb="tense",
         chapter=("THE TUNNELS", "窄道"),
         sfx=[(0.2, "footsteps"), (3.5, "torch")],
         lines=[("通道又低又窄，只容一人弯腰通过。", "Passages are low and narrow, just wide enough for one stooping person.", None),
                ("闯进来的人，只能一个接一个地走。", "Anyone who broke in had to come through one at a time.", "一个接一个")],
         prompt=f"A very low, narrow, winding underground passage carved in {TUFF}, the silhouette of a medieval "
                "armoured raider stooping awkwardly with a burning torch, squeezing through, his shadow huge on the "
                "curved walls, the passage ahead turning into blackness, a dark side opening in the wall, "
                "claustrophobic, tense, warm torchlight against deep black."),
    dict(id="S18", dur=7.0, depth=40, motion="drift", grade="lamp", amb="hall", refs=["girl"],
         chapter=("–40 M", "地下的日子"),
         sfx=[(0.5, "fire")],
         lines=[("他们在黑暗中等待，有时几天，有时几个月，", "They waited in the dark, for days, sometimes months,", None),
                ("直到地面再次安静下来。", "until the land above fell quiet again.", "安静")],
         prompt=f"A large underground living chamber carved in {TUFF} at night, families resting together on woven "
                f"rugs around small oil lamps, an old woman telling a story, a baby asleep in a mother's arms, {GIRL} "
                "sitting close to the lamp with her knees drawn up, bread and a clay water jug, warm golden pools of "
                "light in deep darkness, tender and quiet."),
    dict(id="S19", dur=7.0, depth=None, motion="push", grade="lamp", amb="tunnel",
         chapter=("TO KAYMAKLI", "通往远方的地道"),
         sfx=[(0.5, "wind_shaft")],
         lines=[("一条长约八公里的地道，据说通往另一座地下城。", "An 8-kilometer tunnel is said to lead to another underground city.", None),
                ("在卡帕多奇亚，这样的地下城有两百多座。", "Cappadocia holds more than two hundred of them.", "两百多座")],
         prompt=f"A long, straight, low underground tunnel of {TUFF} receding to a tiny vanishing point in darkness, "
                "small clay oil lamps placed in wall niches at intervals glowing like a dotted line into the distance, "
                "worn smooth floor, symmetrical one-point perspective, infinite depth, mysterious."),
    dict(id="S20", dur=7.5, depth=None, motion="drift", grade="shaft", amb="empty",
         chapter=("1923", "人去城空"),
         sfx=[(0.5, "wind_shaft")],
         lines=[("1923年，最后一批使用它的居民，离开了这里。", "In 1923, the last people who used it left the region.", None),
                ("这座城，在黑暗中沉睡了四十年。", "The city slept in darkness for forty years.", "四十年")],
         prompt=f"An abandoned underground chamber in {TUFF}, empty and silent, a single pale beam of daylight falling "
                "diagonally from a small shaft in the ceiling onto a dusty floor, a forgotten broken clay jar and an "
                "unlit oil lamp in a niche, cobwebs, fine dust floating in the beam, melancholy cool light, no people."),
    dict(id="S21", dur=7.0, depth=None, motion="push", grade="lamp", amb="cave", refs=["man"],
         chapter=("1963", "重见天日"),
         sfx=[(0.6, "footsteps")],
         lines=[("直到那个男人，推倒了那面墙。", "Until that man broke down the wall.", None),
                ("迎面吹来的冷风，是三千年的呼吸。", "The cold air that met him was three thousand years of breath.", "呼吸")],
         prompt=f"{MAN} holding up a kerosene lantern, standing in awe inside a vast dark underground chamber of {TUFF}, "
                "seen small from behind, his lantern light reaching only a few carved arches, niches and passages "
                "opening in every direction into blackness, a pale shaft of light from the broken wall far behind him, "
                "dust in the air, sense of discovery and immense scale."),
    dict(id="S22", dur=8.0, depth=85, motion="rise", grade="shaft", amb="today", ascend=True,
         chapter=("TODAY", "今天"),
         lines=[("他们向下挖，不是为了逃离这个世界，", "They dug down not to escape the world,", None),
                ("而是为了在最坏的年代，活下去。", "but to survive its worst years.", "活下去")],
         prompt=f"Looking up from the very bottom of the main ventilation shaft of an underground city, the shaft walls "
                f"of {TUFF} rising in a perfect circle, galleries and dark openings of many levels stacked along it, "
                "far above a bright disc of warm morning sky with golden sunlight pouring down in a single radiant "
                "column, dust glittering in the light, hopeful and majestic, no people."),
    dict(id="E00", kind="end", dur=10.0, depth=None, motion="drift", grade="day", amb="end", image="S03",
         sfx=[(0.0, "wind_gust")], lines=[]),
]

# Paper background for the procedural cards (drawn over by the renderer).
CARDS = {
    "paper": "Blank warm cream handmade paper texture with very subtle fibers, a faint grey ink-wash sketch of "
             "Cappadocian fairy chimneys and rolling hills along the very top edge, soft fog of ink at the bottom "
             "corners, vignette, plenty of empty space in the middle, traditional ink painting mood, no text.",
}

# Character references keep the girl and the 1963 man consistent across shots (edits endpoint).
REFS = {
    "girl": "Character reference sheet, full body, front view and three-quarter view side by side on a plain warm grey "
            "background: a Byzantine-era Cappadocian village girl about nine years old, olive skin, large dark eyes, "
            "dark hair in a braid under a faded vermilion-red wool headscarf, undyed cream linen dress with a brown "
            "woollen vest, leather sandals, painterly realistic, soft studio light. No text.",
    "man": "Character reference sheet, full body, front view and three-quarter view side by side on a plain warm grey "
           "background: a Turkish villager in his forties in 1963, moustache, dark flat cap, white shirt with rolled-up "
           "sleeves, dusty grey trousers, worn leather shoes, plaster dust on his clothes, painterly realistic, soft "
           "studio light. No text.",
}

# Cross-section card: levels drawn top to bottom (depth m, zh, en).
LEVELS = [
    (5, "畜栏", "Stables"),
    (10, "拱顶大厅", "Vaulted hall"),
    (15, "压榨间", "Presses"),
    (20, "储藏室", "Storerooms"),
    (30, "厨房", "Kitchen"),
    (40, "起居室", "Living rooms"),
    (55, "水井", "Wells"),
        (85, "十字形教堂", "Church"),
]
MAX_DEPTH = 85

TITLE = dict(zh="地 下 之 城", en="DERINKUYU · THE CITY BENEATH", sub="地底深处，藏着一座能住下数千人的城。")
END = dict(zh="地 下 之 城", line="曾经，黑暗是最安全的地方。", en="Once, the darkness was the safest place of all.")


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
    json.dump(dict(end=round(t, 3), shots=out, levels=LEVELS, max_depth=MAX_DEPTH, title=TITLE, endcard=END,
                   cards=CARDS, refs=REFS),
              open(os.path.join(ROOT, "work", "shots.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# 地下之城 / The City Beneath — Storyboard", "",
          "Generated from `scripts/storyboard.py`. Total length "
          f"{int(t // 60)}:{t % 60:04.1f}. Kinds: **still** = generated painting animated with a 2.5D parallax camera; "
          "**card** = cream ink infographic in the reference's interlude style; **title/end** = typographic cards. "
          "Depth drives the gauge on the right edge (blank = gauge hidden).", "",
          "| # | Time | Depth | Kind | Camera / grade | Ambience / SFX | Picture | Subtitles |",
          "|---|------|-------|------|----------------|----------------|---------|-----------|"]
    for s in out:
        sfx = ", ".join(dict.fromkeys(c for _, c in s["sfx"]))
        pic = s.get("prompt", "").split(STYLE)[0].strip() or {"title": "Title card over the stairway shot",
                                                              "end": "End card over the Cappadocia panorama",
                                                              "card": ""}[s["kind"]]
        if s["kind"] == "card":
            pic = f"Infographic card ({s['card']}). " + pic
        subs = "<br>".join(f"{x['zh']} / *{x['en']}*" for x in s["subs"])
        dep = f"{s['depth']} m" if s["depth"] is not None else ""
        md.append(f"| {s['id']} | {int(s['t'] // 60)}:{s['t'] % 60:04.1f} | {dep} | {s['kind']} | "
                  f"{s['motion']} / {s['grade']} | {s['amb']}{'; ' + sfx if sfx else ''} | {pic} | {subs} |")
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(out)} shots, {t:.1f}s")


if __name__ == "__main__":
    main()
