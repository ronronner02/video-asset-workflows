"""Shot list for "You Pressed Send": writes work/shots.json (consumed by gen/tts/render/audio) and
docs/storyboard.md.

A message ("晚安", good night) leaves a phone in Shanghai at 11 p.m. and arrives on a nightstand in Los Angeles
at 8 a.m. Each shot is one generated still with a 2.5D camera move, the reference's gold HUD (journey timeline,
current location, recipient's screen state, an elapsed-time counter) and narrated bilingual subtitles.

Shot timing follows the narration: when work/tts/durations.json exists (written by tts.py) each line gets its
real spoken length, otherwise a reading-speed estimate. Run storyboard.py, tts.py, then storyboard.py again.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STYLE = ("Photorealistic cinematic 3D render in a premium tech-documentary style: deep graphite blacks, brushed "
         "gold and warm amber light, volumetric haze, fine floating gold dust motes, shallow depth of field, "
         "anamorphic lens, high contrast, rich micro detail, 16:9 composition with the lower fifth of the frame "
         "calm and dark. No text, no letters, no numbers, no logos, no UI labels, no watermark.")
SCREEN = ("The chat bubble holds only soft abstract blurred shapes, no legible characters; no other text, "
          "no logos, no watermark.")

# Journey timeline across the top of the frame (the reference's boot-stage strip): groups over stations.
GROUPS = [("你的手机", 0, 2), ("城市", 3, 4), ("太平洋", 5, 5), ("对岸", 6, 8)]
STATIONS = ["触摸屏", "芯片", "天线", "基站", "光纤", "海底光缆", "机房", "基站", "对方手机"]

# station: index into STATIONS lit on this shot (-1 = before the journey starts)
# loc: "current location" tag (zh, en); clock: illustrative elapsed seconds reached by the end of the shot
# tone: grade (night | abyss | dawn); motion: push | pull | pan_l | pan_r | rise | sink | drift
# lead / hold: extra seconds before the first and after the last narration line
# lines: narration (zh, en, highlighted keyword); sfx: (offset s, cue); amb: ambience bed
SHOTS = [
    dict(id="S01", lead=1.4, hold=0.6, station=-1, loc=("上海 · 23:00", "SHANGHAI"), clock=0.0, tone="night", motion="push",
         amb="room_night", sfx=[(0.2, "boom_soft"), (3.35, "tap"), (3.4, "whoosh_out")],
         lines=[("晚上十一点，你按下了发送", "11 p.m. You tap Send.", "发送"),
                ("只是轻轻一下", "Just one light tap.", None)],
         prompt="Over-the-shoulder close shot in a dark bedroom late at night: a person's hand holds a smartphone, "
                "the thumb resting just above the send arrow; the phone screen shows a minimal dark-mode chat with a "
                "single freshly typed short message bubble. Behind, a tall window frames the blurred night skyline of "
                "Shanghai's Lujiazui towers as warm gold bokeh. The screen glow lights the fingers. Intimate and "
                "quiet. " + SCREEN),
    dict(id="S02", lead=1.0, station=0, loc=("触摸屏", "TOUCHSCREEN"), clock=0.016, tone="night", motion="push",
         amb="micro", sfx=[(0.3, "tap"), (1.0, "shimmer")],
         lines=[("可屏幕上，并没有真的按钮", "But there is no real button on the screen.", "按钮"),
                ("玻璃下面，是一张看不见的电极网", "Under the glass lies an invisible grid of electrodes.", "电极网"),
                ("它感觉到，你的手指带走了一点点电荷", "It feels your finger draw away a tiny bit of charge.", "电荷")],
         prompt="Extreme macro of a human fingertip pressing on smartphone cover glass, seen at a low angle; "
                "through the clear glass a fine square grid of thin transparent electrode lines is visible beneath, "
                "glowing soft gold in a circular ripple right under the fingertip and fading to dark graphite "
                "further away; tiny reflections on the glass, black background."),
    dict(id="S03", station=1, loc=("系统芯片", "SYSTEM-ON-CHIP"), clock=0.022, tone="night", motion="pull",
         amb="micro", sfx=[(0.5, "data_chirp"), (1.3, "bytes"), (4.3, "lock")],
         lines=[("芯片把“晚安”两个字，变成六个字节", "The chip turns your two characters into six bytes.", "六个字节"),
                ("再加密、打包，写上收件人的地址", "Then encrypts them, packs them and writes on the address.", "地址")],
         prompt="Inside a smartphone, a cinematic macro of its logic board: dark graphite circuit board with "
                "fine gold traces, the main system-on-chip at the centre glowing warm gold from within, thin gold "
                "light pulses racing out along the traces toward the edges; memory chips, tiny capacitors and "
                "shield cans in razor-sharp detail, darkness around."),
    dict(id="S04", station=2, loc=("天线", "ANTENNA"), clock=0.026, tone="night", motion="pan_r",
         amb="room_night", sfx=[(0.4, "radio_whoosh")],
         lines=[("基带芯片把这串 0 和 1，调制成无线电波", "The modem shapes those 0s and 1s into radio waves,", "无线电波"),
                ("从手机的金属边框，悄悄发了出去", "and they slip out through the phone's metal frame.", "金属边框")],
         prompt="A modern smartphone standing upright on its long edge on a dark wooden desk at night, seen in "
                "three-quarter view so its thin rectangular shape, rounded corners, black glass back and brushed "
                "metal side frame are clearly recognisable; one segment of the metal frame near the top corner, "
                "between two thin antenna gap lines, glows gold from within; a dark bedroom and blurred night window "
                "behind, gold dust drifting, the phone in the left third and lots of empty dark air to its right."),
    dict(id="S05", station=3, loc=("楼顶基站", "BASE STATION"), clock=0.045, tone="night", motion="rise",
         amb="city_night", sfx=[(0.3, "radio_whoosh"), (2.2, "data_chirp")],
         lines=[("几百米外，楼顶的基站接住了它", "A few hundred meters away, a rooftop base station catches it.", "基站"),
                ("把它交给埋在城市地下的光纤", "and hands it to the fiber buried beneath the city.", "光纤")],
         prompt="Night, elevated cinematic angle on the rooftop of a Shanghai high-rise: a cellular base station "
                "mast with rectangular white panel antennas, cable ladders and tiny amber status lights; below and "
                "beyond, the dense city at night in deep blue-black with thousands of warm gold windows and "
                "glowing streets; haze, a calm night sky."),
    dict(id="S06", hold=0.6, station=4, loc=("城市地下 · 光纤", "UNDERGROUND FIBER"), clock=0.055, tone="night",
         motion="push", amb="tunnel", sfx=[(0.3, "light_zap"), (3.0, "shimmer")],
         lines=[("从这里开始，它不再是电流，也不是无线电", "From here on, it is no longer current, nor radio.", None),
                ("而是光", "It is light.", "光"),
                ("在只有头发十分之一粗的玻璃芯里，每秒闪烁上百亿次",
                 "Flickering tens of billions of times a second, in a glass core a tenth as wide as a hair.",
                 "上百亿次")],
         prompt="Underground utility tunnel beneath a city street: a thick bundle of fiber optic cables runs along "
                "cable trays into the distance; in the foreground one cable is cut away to reveal dozens of "
                "hair-thin glass fibers, each glowing gold with streaks of light racing along them; dark concrete, "
                "warm gold rim light, haze, one-point perspective."),
    dict(id="S07", lead=1.0, station=5, loc=("海岸登陆站", "CABLE LANDING"), clock=0.060, tone="night", motion="pan_l",
         amb="shore", sfx=[(0.2, "wave_crash"), (3.2, "dive")],
         lines=[("到了海边，光钻进一根海底光缆", "At the coast, the light dives into a submarine cable.", "海底光缆"),
                ("跨洋的数据，绝大多数走的是海底，不是卫星",
                 "Almost all data between continents travels under the sea, not through satellites.", "不是卫星")],
         prompt="A remote beach at night where a submarine cable comes ashore: a single thick black armoured cable "
                "emerges from a concrete beach manhole, runs down across wet sand and disappears into dark rolling "
                "waves; a thin line of gold light glows along the cable toward the ocean; dark sky with a few stars, "
                "the faint glow of a distant town on the headland."),
    dict(id="S08", lead=1.6, hold=1.0, station=5, loc=("太平洋海底 · 4000 米", "PACIFIC FLOOR · 4,000 M"), clock=0.085, tone="abyss",
         motion="pan_r", amb="abyss", sfx=[(0.2, "deep_boom"), (2.8, "light_zap")],
         lines=[("它只有水管那么粗，躺在几千米深的海底", "No thicker than a garden hose, it lies thousands of meters down.", "几千米"),
                ("光在玻璃里，每秒能跑二十万公里", "In glass, light covers two hundred thousand kilometers a second.", "二十万公里")],
         prompt="The deep ocean floor in near-total darkness: a single submarine fiber-optic cable, about as thick as "
                "a garden hose, lies across a silty abyssal plain and stretches away to the horizon; a streak of "
                "brilliant gold light glows along the cable; blue-black water, marine snow drifting, a lone "
                "deep-sea jellyfish glowing faintly far away."),
    dict(id="S09", hold=1.0, station=5, loc=("中继器", "REPEATER"), clock=0.100, tone="abyss", motion="push",
         amb="abyss", sfx=[(0.6, "sonar"), (3.4, "power_up")],
         lines=[("可再亮的光，走远了也会变暗", "But even the brightest light fades over distance.", "变暗"),
                ("每隔几十公里，一个中继器把它重新点亮", "Every few dozen kilometers, a repeater lights it up again.", "中继器")],
         prompt="On the deep sea floor, a submarine cable repeater: a sleek metal cylindrical pressure housing about "
                "two meters long, tapered at both ends and joined to the cable on each side, half resting in pale "
                "silt; thin rings around its body glow warm gold; the cable on the right glows brighter gold than "
                "on the left; marine snow, deep blue-black darkness."),
    dict(id="S10", lead=1.6, hold=2.4, station=5, loc=("横渡太平洋", "CROSSING THE PACIFIC"), clock=0.115, tone="abyss",
         motion="drift", amb="space", sfx=[(0.2, "deep_boom"), (1.6, "light_zap"), (1.9, "swell")],
         lines=[("一万公里的太平洋", "Ten thousand kilometers of Pacific.", "一万公里"),
                ("它只用了五十毫秒", "It takes fifty milliseconds.", "五十毫秒"),
                ("比你眨一下眼还快", "Faster than the blink of an eye.", "眨一下眼")],
         prompt="View from high orbit over the North Pacific Ocean: the curve of the Earth, the coast of East Asia "
                "on the far left glittering with night city lights, the west coast of North America on the far "
                "right where the sunrise terminator brings a soft dawn glow, the wide dark ocean in between, the "
                "thin blue limb of the atmosphere, stars above; a faint fine gold arc runs across the ocean from "
                "left to right."),
    dict(id="S11", lead=1.0, station=6, loc=("数据中心", "DATA CENTER"), clock=0.140, tone="night", motion="push",
         amb="servers", sfx=[(0.3, "data_chirp"), (2.6, "data_chirp")],
         lines=[("上了岸，一座机房里，服务器查到了收件人", "Ashore, a server in a data center finds the recipient.", "收件人"),
                ("然后，去叫醒那部手机", "Then it goes to wake their phone.", "叫醒")],
         prompt="A vast data center hall: endless aisles of black server racks with thousands of tiny amber and gold "
                "status lights, overhead cable trays with a golden light pulse running along them, polished dark "
                "floor reflecting the lights, symmetric one-point perspective, cool haze."),
    dict(id="S12", lead=1.2, hold=0.8, station=7, loc=("洛杉矶 · 08:00", "LOS ANGELES"), clock=0.185, tone="dawn", motion="pan_r",
         amb="morning", sfx=[(0.4, "radio_whoosh")],
         lines=[("另一座城市的基站，把光又变回无线电波", "In another city, a tower turns the light back into radio waves.", "无线电波")],
         prompt="Early morning in Los Angeles: a cellular tower with panel antennas on a hillside above the city, "
                "golden sunrise light raking across it, palm trees silhouetted, the city below in a soft warm haze "
                "with distant downtown towers; peaceful, luminous."),
    dict(id="S13", lead=2.2, hold=1.4, station=8, loc=("对方的床头", "THEIR NIGHTSTAND"), clock=0.230, tone="dawn", motion="push",
         amb="bedroom_morning", sfx=[(2.0, "buzz"), (2.15, "chime")],
         lines=[("床头柜上，一部手机亮了", "On a nightstand, a phone lights up.", "亮了")],
         prompt="Morning in a calm bedroom: a smartphone lies face-up on a wooden nightstand next to a glass of water, "
                "its screen glowing softly with a single new short message bubble; sheer curtains, warm gold "
                "sunlight streaming in, dust motes floating, shallow depth of field. " + SCREEN),
    dict(id="S14", hold=1.2, station=8, loc=("对方手机", "THEIR PHONE"), clock=0.260, tone="dawn", motion="pull",
         amb="bedroom_morning", sfx=[(0.3, "shimmer"), (2.4, "swell")],
         lines=[("前后，不到半秒", "All of it, in under half a second.", "不到半秒"),
                ("你只按了一下", "You tapped once.", None),
                ("剩下的，是整个世界在接力", "The rest was the whole world, passing it on.", "接力")],
         prompt="Close-up of a smartphone held in two hands in warm morning light, the screen showing a chat with a "
                "single short message bubble that just arrived; the reflection of a bright sunrise window "
                "glides across the glass; soft focus bedroom behind. " + SCREEN),
    dict(id="S15", lead=1.2, station=8, loc=("洛杉矶 · 早上", "LOS ANGELES · MORNING"), clock=0.260, tone="dawn",
         motion="pull", amb="morning", sfx=[(0.5, "swell")], kind="end",
         lines=[("你说的晚安，到那边时", "Your good night arrived", "晚安"),
                ("正好是早上", "just as their morning began.", "早上")],
         prompt="A person seen from behind, standing at a tall window in a quiet apartment, holding a phone loosely "
                "at their side and looking out over Los Angeles at sunrise; golden light floods the room and "
                "outlines their silhouette; hopeful, still."),
]

TITLE = dict(zh="你按下了发送", en="YOU PRESSED SEND", sub="一条消息的半秒旅程", sub_en="A message's half-second journey")

CHARS_PER_SEC = 4.6     # fallback reading speed until real TTS durations exist
LEAD, GAP, TAIL = 0.8, 0.55, 0.9
END_HOLD = 7.0          # end card after the last line


def main():
    dpath = os.path.join(ROOT, "work", "tts", "durations.json")
    durs = json.load(open(dpath, encoding="utf-8")) if os.path.exists(dpath) else {}
    t, out, lines = 0.0, [], []
    for s in SHOTS:
        s = dict(s)
        s.setdefault("kind", "still")
        s.setdefault("image", s["id"])
        s["prompt"] = s["prompt"] + " " + STYLE
        subs, lt = [], s.get("lead", LEAD)
        for k, (zh, en, hl) in enumerate(s["lines"]):
            lid = f"{s['id']}_{k}"
            d = durs.get(lid, len(zh) / CHARS_PER_SEC + 0.3)
            subs.append(dict(id=lid, t=round(t + lt, 3), end=round(t + lt + d, 3), zh=zh, en=en, hl=hl))
            lines.append(dict(id=lid, zh=zh))
            lt += d + GAP
        dur = max(lt - GAP + TAIL + s.get("hold", 0), 4.5) + (END_HOLD if s["kind"] == "end" else 0)
        s["subs"], s["t"], s["dur"], s["end"] = subs, round(t, 3), round(dur, 3), round(t + dur, 3)
        out.append(s)
        t += dur
    os.makedirs(os.path.join(ROOT, "work"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    json.dump(dict(end=round(t, 3), shots=out, title=TITLE, groups=GROUPS, stations=STATIONS),
              open(os.path.join(ROOT, "work", "shots.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(lines, open(os.path.join(ROOT, "work", "lines.json"), "w", encoding="utf-8"), ensure_ascii=False,
              indent=1)

    md = ["# 你按下了发送 / You Pressed Send — Storyboard", "",
          f"Generated from `scripts/storyboard.py`. Total length {int(t // 60)}:{t % 60:04.1f}"
          f"{'' if durs else ' (estimated; run tts.py for real narration timing)'}. "
          "Every shot is a generated still animated with a 2.5D depth-parallax camera, plus the procedural gold "
          "signal, HUD and callouts drawn in `render.py`. *Station* is the lit stop on the journey timeline; "
          "*Clock* is the illustrative elapsed time the counter reaches by the end of the shot.", "",
          "| # | Time | Station | Location | Clock | Camera | Sound | Picture | Narration |",
          "|---|------|---------|----------|-------|--------|-------|---------|-----------|"]
    for s in out:
        st = STATIONS[s["station"]] if s["station"] >= 0 else "—"
        sfx = ", ".join(c for _, c in s["sfx"])
        pic = s["prompt"].split(STYLE)[0].split(SCREEN)[0].strip()
        subs = "<br>".join(f"{x['zh']} / *{x['en']}*" for x in s["subs"])
        md.append(f"| {s['id']} | {int(s['t'] // 60)}:{s['t'] % 60:04.1f} | {st} | {s['loc'][0]} | "
                  f"{s['clock']:.3f} s | {s['motion']} | {s['amb']}; {sfx} | {pic} | {subs} |")
    md += ["", f"End card over S15: **{TITLE['zh']}** / {TITLE['en']} / {TITLE['sub']} — *{TITLE['sub_en']}*."]
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(out)} shots, {t:.1f}s, {'tts' if durs else 'estimated'} timing")


if __name__ == "__main__":
    main()
