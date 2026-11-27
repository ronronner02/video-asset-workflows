"""Shot list for "The Great Smog": writes work/shots.json (consumed by gen/render/audio) and docs/storyboard.md.

Each shot holds a still (or a procedural card), its duration, a fog density, an optional smog day for the
right-edge day tracker, a chapter marker, camera motion, ambience/SFX cues and the bilingual subtitle lines.
Times are computed from durations.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STYLE = ("Cinematic digital oil painting with photographic realism, rich painterly brushwork, volumetric light, "
         "deep atmospheric perspective, film still, 16:9 composition, no text, no letters, no signage, no watermark, "
         "no logos.")
ERA = "London, December 1952, period-accurate post-war clothing, vehicles and architecture"
INK = ("Minimal elegant ink illustration on warm cream paper, delicate black ink linework with soft grey wash, "
       "lots of empty cream paper around, vintage scientific illustration style, no text, no letters, no numbers.")

# kind: still (generated image) | card (procedural cream infographic) | title | end
# motion: push | pull | pan_l | pan_r | rise | sink | drift
# fog: density of the procedural smog layer (0 clear .. 1 pea-souper); tone: grade (smog | warm | clear)
# day: 5..9 shows the December day tracker; amb: ambience bed; sfx: list of (offset seconds, cue name)
SHOTS = [
    dict(id="S01", dur=7.5, motion="push", amb="city", fog=0.25, tone="smog",
         chapter=("DECEMBER 1952", "伦敦 · 一个寒冷的早晨"),
         sfx=[(0.3, "bell_toll")],
         lines=[("1952年12月，伦敦。", "December 1952. London.", None),
                ("数百万个壁炉，同时烧着煤。", "Millions of fireplaces, all burning coal.", "煤")],
         prompt=f"High aerial view at a cold pale winter dawn over the rooftops of {ERA}: endless rows of soot-blackened "
                "terraced houses, thousands of chimney pots each trailing a thin ribbon of grey coal smoke, the dome of "
                "St Paul's Cathedral rising in the middle distance, the Thames a dull silver curve, a low weak sun "
                "behind a brown-grey haze, muted ochre, umber and slate palette."),
    dict(id="T00", kind="title", dur=6.0, motion="push", amb="city", fog=0.35, tone="smog",
         image="S01", sfx=[(0.2, "boom_soft")], lines=[]),
    dict(id="S02", dur=7.0, motion="push", amb="hearth", fog=0.05, tone="warm",
         chapter=("DECEMBER 1952", "家家户户 · 炉火"),
         sfx=[(0.0, "fire")],
         lines=[("那年冬天格外冷，家家户户把炉火烧得更旺。", "That winter was bitterly cold, and every home stoked its fire higher.", None),
                ("烧的，是最便宜、也最脏的煤。", "And what they burned was the cheapest, dirtiest coal.", "最脏")],
         prompt=f"Interior of a modest working-class terraced house parlour, {ERA}: a glowing open coal fire in a cast "
                "iron grate, a mother in a cardigan shovelling coal from a scuttle, two children in wool jumpers warming "
                "their hands, worn armchair, mantelpiece clock, the small window behind them a flat yellow-grey wall of "
                "fog, warm firelight against cold grey daylight, wisps of smoke curling from the grate."),
    dict(id="S03", dur=7.0, motion="pan_l", amb="street", fog=0.3, tone="smog",
         chapter=("POST-WAR BRITAIN", "劣质煤 · 高硫"),
         sfx=[(0.8, "coal_pour")],
         lines=[("战后的英国，把好煤出口换钱还债，", "Post-war Britain exported its good coal to pay off its debts,", None),
                ("留给自己烧的，是含硫很高的劣质煤。", "and kept the sulphur-rich, low-grade coal to burn at home.", "含硫")],
         prompt=f"A coal merchant's horse-drawn cart in a narrow cobbled street, {ERA}: a coalman with a leather back "
                "guard tipping a sack of crumbly, dusty, low-grade black coal into a pavement coal hole, black dust "
                "billowing, the cart stacked with sacks, the shire horse's breath steaming, soot-stained brick terraces "
                "fading into yellowish haze, cold muted palette with a sickly sulphur tint."),
    dict(id="S04", dur=7.0, motion="pan_r", amb="river", fog=0.3, tone="smog",
         chapter=("THE THAMES", "河畔发电厂"),
         sfx=[(0.5, "foghorn")],
         lines=[("城里的发电厂，也日夜不停地烧着。", "The power stations inside the city burned day and night.", None),
                ("烟一直都在。只是那几天，它走不掉了。", "The smoke was always there. Those few days, it had nowhere to go.", "走不掉")],
         prompt=f"A colossal brick coal-fired power station on the bank of the Thames, {ERA}: tall chimneys pouring thick "
                "dark plumes of smoke that rise and then flatten into a low brown ceiling, coal barges and a small tug "
                "on the dark river below, cranes, the far bank dissolving into haze, a dim orange sun disc, monumental "
                "industrial scale, ochre, rust and charcoal palette."),
    dict(id="S05", dur=7.0, motion="drift", amb="still_air", fog=0.2, tone="smog",
         chapter=("DECEMBER 4", "高气压 · 无风"),
         lines=[("12月4日，一个高气压停在了伦敦上空。", "On December 4th, an anticyclone settled over London.", "高气压"),
                ("没有风。", "There was no wind.", "没有风")],
         prompt=f"Dusk over the perfectly still, mirror-flat Thames near Westminster, {ERA}: the silhouette of the Houses "
                "of Parliament and the clock tower, columns of chimney smoke rising dead straight into motionless air "
                "and then spreading sideways into a flat horizontal layer, as if pressed under an invisible lid, cold "
                "violet and dull amber sky, the first street lamps lit along the embankment, absolute stillness."),
    dict(id="C01", kind="card", card="inversion", dur=9.0, motion="drift", amb="card", image="inversion_ink",
         chapter=("INVERSION", "逆温 · 一只锅盖"),
         sfx=[(0.3, "paper")],
         lines=[("平时，地面的暖空气上升，把烟带走。", "Normally, warm air near the ground rises and carries the smoke away.", None),
                ("这一次，冷空气被一层暖空气压在下面，像盖上了锅盖。", "This time, cold air was trapped under a layer of warm air, like a lid on a pot.", "锅盖")],
         prompt="A wide low panorama of the London skyline along the very bottom of the picture: rows of terraced "
                "rooftops with many chimney pots, the dome of St Paul's, the Parliament clock tower and two industrial "
                "chimneys, drawn small and delicate, the upper four fifths of the paper completely empty. " + INK),
    dict(id="S06", dur=7.0, motion="push", amb="street", fog=0.6, tone="smog", day=5,
         chapter=("DECEMBER 5", "第一天 · 雾来了"),
         sfx=[(0.6, "bus_idle"), (3.5, "cough")],
         lines=[("12月5日，雾来了。", "On December 5th, the fog came.", None),
                ("它不是白色的，而是黄黑色的，人们叫它“豌豆汤”。", "It wasn't white but yellow-black. Londoners called it a pea-souper.", "豌豆汤")],
         prompt=f"A busy street in central London on a December morning, {ERA}: dense yellow-brown fog swallowing "
                "everything beyond twenty meters, a red double-decker bus emerging with dim headlights, men in "
                "overcoats and trilby hats and women in headscarves pressing handkerchiefs and scarves over their "
                "mouths, gas street lamps lit at midday glowing as hazy orange orbs, black silhouettes, eerie sulphur "
                "yellow and sepia palette."),
    dict(id="S07", dur=7.0, motion="push", amb="street_thick", fog=0.75, tone="smog", day=6,
         chapter=("DECEMBER 6", "第二天 · 看不见自己的脚"),
         sfx=[(0.4, "bus_idle"), (2.0, "footsteps")],
         lines=[("能见度跌到几米，有的地方，人看不见自己的脚。", "Visibility fell to a few meters. In places, people could not see their own feet.", "看不见自己的脚"),
                ("公交车停了，售票员举着火把，在车前引路。", "Buses crawled behind conductors walking ahead with flaming torches.", None)],
         prompt=f"Night in an almost impenetrable thick yellow-black fog on a London road, {ERA}: a bus conductor in a "
                "peaked cap and uniform overcoat walking in front of a barely visible red double-decker bus, holding "
                "up a burning paraffin flare that makes a small orange halo, the bus headlights two faint smudges "
                "behind him, kerb stones at his feet vanishing, nothing else visible, claustrophobic, dark umber and "
                "sulphur palette."),
    dict(id="S08", dur=7.0, motion="pull", amb="theatre", fog=0.55, tone="warm", day=6,
         chapter=("SADLER'S WELLS", "剧院 · 停演"),
         sfx=[(0.3, "murmur"), (2.6, "cough"), (4.4, "cough")],
         lines=[("雾钻进了室内。剧院里，后排的观众看不清舞台，", "The fog crept indoors. In the theatre, the back rows could not see the stage,", None),
                ("《茶花女》演到一半，被迫停演。", "and La Traviata was abandoned mid-performance.", "停演")],
         prompt=f"Inside a grand old London opera theatre during a performance, {ERA}: seen from the back of the "
                "stalls, a haze of brownish fog hanging in the auditorium, the brightly lit stage with an opera singer "
                "in a nineteenth-century ball gown reduced to a soft glowing blur, rows of audience members in dark "
                "coats coughing into handkerchiefs, gilded balconies and red velvet seats fading into murk, warm "
                "stage light scattering in the fog."),
    dict(id="S09", dur=7.0, motion="pan_l", amb="hall", fog=0.55, tone="smog", day=7,
         chapter=("EARL'S COURT", "农展会 · 牛"),
         sfx=[(1.0, "cattle")],
         lines=[("农业展会上，获奖的牛开始喘不过气。", "At the Smithfield Show, prize cattle began to struggle for breath.", None),
                ("这时人们才意识到：这雾，是有毒的。", "Only then did people realise: this fog was poisonous.", "有毒")],
         prompt=f"Inside a vast exhibition hall during an agricultural livestock show, {ERA}: prize beef cattle with "
                "rosettes standing in straw pens, heads low, breathing heavily, a stockman in a white coat holding a "
                "sack over one animal's muzzle, other handlers watching anxiously, fog drifting under the high iron "
                "roof girders and dimming the hanging lamps, dusty sepia and grey-green palette."),
    dict(id="S10", dur=7.0, motion="push", amb="ward", fog=0.4, tone="smog", day=8,
         chapter=("DECEMBER 8", "第四天 · 医院"),
         sfx=[(0.8, "cough"), (3.2, "cough"), (5.0, "cough")],
         lines=[("医院挤满了咳嗽、喘不上气的病人。", "Hospitals filled with patients coughing and gasping for air.", "喘不上气"),
                ("救护车开不动，很多人只能摸着路，自己走去。", "Ambulances could not move, so many groped their way there on foot.", None)],
         prompt=f"A crowded hospital ward at night, {ERA}: long rows of iron beds with elderly patients propped up on "
                "pillows struggling to breathe, nurses in white caps and starched aprons moving between them with "
                "enamel bowls, a doctor with a stethoscope bending over a man, extra patients on chairs, tall windows "
                "showing only a yellow-black wall of fog, a faint haze inside under dim lamps, somber and humane."),
    dict(id="C02", kind="card", card="chemistry", dur=9.0, motion="drift", amb="card", image="chem_ink",
         chapter=("EVERY DAY", "每一天的排放"),
         sfx=[(0.3, "paper")],
         lines=[("每一天，伦敦约排出一千吨烟尘，", "Every day, London poured out about 1,000 tonnes of smoke particles,", "一千吨"),
                ("还有三百七十吨二氧化硫，遇到雾，变成了硫酸。", "and 370 tonnes of sulphur dioxide, which met the fog and became sulphuric acid.", "硫酸")],
         prompt="On the left half: a single old London chimney pot on a few roof tiles, its smoke curling upward and "
                "swirling into a large perfect circle that encloses many tiny water droplets with dark soot specks "
                "inside, one small vermilion accent on a droplet, the right half of the paper completely empty. " + INK),
    dict(id="S11", dur=7.0, motion="drift", amb="micro", fog=0.0, tone="smog",
         chapter=("WHY IT KILLED", "毒雾 · 酸性的水滴"),
         sfx=[(0.5, "shimmer")],
         lines=[("雾里的每一颗小水滴，都裹着煤烟和酸。", "Every tiny droplet in the fog carried soot and acid.", None),
                ("雾变薄时，水滴缩小，酸反而越来越浓。", "As the fog thinned, the droplets shrank, and the acid grew stronger.", "越来越浓")],
         prompt="Microscopic macro view of fog suspended in the air: countless translucent amber and yellow water "
                "droplets of varying sizes floating in a dark brown void, each droplet with jagged black soot particles "
                "and tiny crystals trapped inside, some droplets glowing with a faint sickly yellow-green inner light, "
                "shallow depth of field with blurred droplets in the foreground, scientific yet beautiful and ominous."),
    dict(id="S12", dur=7.0, motion="push", amb="body", fog=0.0, tone="smog",
         chapter=("THE LUNGS", "吸进肺里"),
         sfx=[(0.0, "breath")],
         lines=[("吸进去，它们一路钻进肺的最深处。", "Breathed in, they travelled into the deepest corners of the lungs.", "最深处"),
                ("气管发炎、肿胀，痰堵住了呼吸。", "Airways swelled with inflammation, and mucus blocked every breath.", None)],
         prompt="An artistic anatomical painting of a pair of human lungs and the branching bronchial tree seen as if "
                "lit from within against a dark background, the delicate branches like a winter tree, dark soot "
                "particles drifting down into the airways, the smallest branches inflamed in deep red and darkened, "
                "in the style of a luminous classical medical illustration rendered in oil, deep crimson, umber and "
                "dark ochre palette, no labels."),
    dict(id="S13", dur=7.0, motion="push", amb="bedroom", fog=0.2, tone="warm", day=8,
         chapter=("THE MOST VULNERABLE", "老人 · 婴儿 · 病人"),
         sfx=[(0.2, "clock"), (2.4, "cough")],
         lines=[("最先倒下的，是老人、婴儿，", "The first to fall were the elderly and infants,", None),
                ("和本就有心肺病的人。心脏缺氧，衰竭了。", "and those with heart or lung disease. Starved of oxygen, their hearts gave out.", "心脏")],
         prompt=f"A dim bedroom in a London terraced house, {ERA}: a frail old man lying in an iron bed propped on "
                "pillows, eyes closed, breathing with difficulty, his adult daughter sitting beside him holding his hand, "
                "a small oil lamp and a glass of water on the bedside table, a lace-curtained window glowing a flat "
                "sulphur yellow with fog, a faint haze in the room, tender and heartbreaking, chiaroscuro."),
    dict(id="S14", dur=7.0, motion="pan_r", amb="workshop", fog=0.35, tone="smog", day=8,
         chapter=("UNDERTAKERS", "棺材 · 花"),
         sfx=[(0.5, "hammer")],
         lines=[("殡仪馆的棺材不够用了，", "Undertakers ran out of coffins,", "棺材"),
                ("花店里的花，也卖光了。", "and florists sold out of flowers.", None)],
         prompt=f"An undertaker's workshop, {ERA}: plain wooden coffins stacked high against the walls and on trestles, "
                "an exhausted undertaker in a waistcoat and shirtsleeves planing a new lid, wood shavings on the floor, "
                "a few white lilies in a tin bucket, a grimy window glowing with yellow fog, single bare bulb, dust and "
                "haze in the air, solemn umber and grey palette."),
    dict(id="C03", kind="card", card="deaths", dur=8.5, motion="drift", amb="card",
         chapter=("GREATER LONDON", "一周的死亡人数"),
         sfx=[(0.3, "paper"), (3.0, "boom_soft")],
         lines=[("截至12月13日的那一周，大伦敦有4,703人死亡。", "In the week to December 13th, 4,703 people died in Greater London.", "4,703"),
                ("前一年的同一周，是1,852人。", "In the same week a year earlier, the figure was 1,852.", None)]),
    dict(id="S15", dur=7.5, motion="rise", amb="wind", fog=0.45, tone="smog", day=9, fog_lift=True,
         chapter=("DECEMBER 9", "第五天 · 风来了"),
         sfx=[(0.2, "wind_gust"), (4.0, "bell_toll")],
         lines=[("12月9日，西风终于吹来，雾散了。", "On December 9th, a westerly wind finally arrived, and the fog lifted.", None),
                ("但死亡并没有停下。", "But the dying did not stop.", "没有停下")],
         prompt=f"The great fog lifting over the Thames, {ERA}: wind tearing the yellow-grey smog into ragged drifting "
                "veils, the soot-blackened Houses of Parliament and clock tower reappearing, a pale cold winter sun "
                "breaking through, gulls wheeling, the river grey and choppy, grim relief rather than joy, cool steel "
                "and pale gold palette."),
    dict(id="S16", dur=7.5, motion="pan_l", amb="cemetery", fog=0.2, tone="smog",
         chapter=("THE TOLL", "死亡人数"),
         sfx=[(0.6, "bell_toll")],
         lines=[("当时的政府说，大约四千人死于这场雾。", "The government of the day said about 4,000 people died.", "四千"),
                ("后来的研究估计，算上此后几个月，可能多达一万两千人。", "Later research suggests that, counting the months after, it may have been as many as 12,000.", "一万两千")],
         prompt=f"A London cemetery on a grey winter afternoon, {ERA}: long rows of freshly dug graves with mounds of "
                "dark earth, many small groups of mourners in black coats and hats standing at different graves, a "
                "vicar reading, bare black trees, Victorian headstones, low grey sky with a lingering brown haze, "
                "desaturated grey and black palette, quiet grief on a vast scale."),
    dict(id="S17", dur=7.5, motion="push", amb="hearth", fog=0.0, tone="warm",
         chapter=("CLEAN AIR ACT 1956", "清洁空气法"),
         sfx=[(0.6, "paper")],
         lines=[("1956年，英国通过了《清洁空气法》。", "In 1956, Britain passed the Clean Air Act.", "清洁空气法"),
                ("城市划出无烟区，发电厂逐渐迁离市中心。", "Cities created smokeless zones, and power stations were moved away from city centres.", None)],
         prompt="A late-1950s London parlour: a workman in overalls fitting a new modern gas fire into an old fireplace "
                "where the open coal grate has been removed, the family watching, a clear window behind them showing "
                "crisp blue winter sky and rooftops with chimneys no longer smoking, warm hopeful light, 1950s "
                "wallpaper and furniture, gentle optimism."),
    dict(id="S18", dur=7.5, motion="pan_r", amb="modern", fog=0.0, tone="clear",
         chapter=("TODAY", "今天"),
         sfx=[(0.5, "birds")],
         lines=[("今天，伦敦的天空早已放晴。", "Today, the sky over London has long since cleared.", "放晴"),
                ("可在全世界，空气污染每年仍让近七百万人过早死亡。", "Yet worldwide, air pollution still causes nearly seven million premature deaths every year.", "七百万")],
         prompt="Present-day London at golden hour from a high viewpoint on the South Bank: the Thames glittering, St "
                "Paul's Cathedral dome among modern glass towers, clear luminous blue and gold sky with a few soft "
                "clouds, crisp clean air with long sight lines to the horizon, a faint distant haze on the far edge of "
                "the city, serene."),
    dict(id="S19", dur=8.0, motion="push", amb="still_air", fog=0.6, tone="smog",
         chapter=("1952", "雾不是天灾"),
         sfx=[(0.4, "foghorn")],
         lines=[("那场雾，并不是天灾。", "That fog was not a natural disaster.", None),
                ("杀死他们的，是人们自己烧进空气里的东西。", "What killed them was what people themselves had burned into the air.", "自己")],
         prompt=f"A single Victorian gas street lamp glowing in thick yellow-brown fog on an empty cobbled London "
                "pavement at night, 1952, a halo of warm light around it, iron railings fading into murk, a lone "
                "figure in a long coat walking away into the fog at the edge of the light, utterly silent, melancholy."),
    dict(id="E00", kind="end", dur=10.0, motion="drift", amb="end", fog=0.55, tone="smog", image="S19",
         sfx=[(0.5, "bell_toll")], lines=[]),
]

CARDS = {
    "paper": "Blank warm cream handmade paper texture with very subtle fibers, a faint grey ink wash of fog drifting "
             "along the bottom edge, soft vignette, plenty of empty space, traditional ink painting mood, no text.",
}

TITLE = dict(zh="大 烟 雾", en="THE GREAT SMOG · LONDON 1952", sub="一场雾，为什么夺走了数千人的生命？")
END = dict(zh="大 烟 雾", line="谨以此片，纪念那五天里再也无法呼吸的人。",
           en="For those who, in those five days, could breathe no more.", date="5 – 9 DECEMBER 1952")


def main():
    t = 0.0
    out = []
    for s in SHOTS:
        s = dict(s)
        s.setdefault("kind", "still")
        s.setdefault("refs", [])
        s.setdefault("sfx", [])
        s.setdefault("image", s["id"])
        s.setdefault("fog", 0.0)
        s.setdefault("tone", "smog")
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
    json.dump(dict(end=round(t, 3), shots=out, title=TITLE, endcard=END, cards=CARDS),
              open(os.path.join(ROOT, "work", "shots.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# 大烟雾 / The Great Smog — Storyboard", "",
          "Generated from `scripts/storyboard.py`. Total length "
          f"{int(t // 60)}:{t % 60:04.1f}. Kinds: **still** = generated painting animated with a 2.5D parallax camera "
          "under a procedural smog layer; **card** = cream ink infographic in the reference's interlude style; "
          "**title/end** = typographic cards. *Fog* is the smog-layer density; *Day* drives the December day tracker.", "",
          "| # | Time | Day | Fog | Kind | Camera | Ambience / SFX | Picture | Subtitles |",
          "|---|------|-----|-----|------|--------|----------------|---------|-----------|"]
    for s in out:
        sfx = ", ".join(c for _, c in s["sfx"])
        pic = s.get("prompt", "").split(STYLE)[0].split(INK)[0].strip() or {
            "title": "Title card over the S01 rooftops", "end": "End card over the S19 gas lamp",
            "card": f"Procedural chart: {s.get('card')}"}[s["kind"]]
        if s["kind"] == "card":
            pic = f"Infographic card ({s['card']}). " + pic
        subs = "<br>".join(f"{x['zh']} / *{x['en']}*" for x in s["subs"])
        day = f"Dec {s['day']}" if s.get("day") else ""
        md.append(f"| {s['id']} | {int(s['t'] // 60)}:{s['t'] % 60:04.1f} | {day} | {s['fog']:.2f} | {s['kind']} | "
                  f"{s['motion']} | {s['amb']}{'; ' + sfx if sfx else ''} | {pic} | {subs} |")
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(out)} shots, {t:.1f}s")


if __name__ == "__main__":
    main()
