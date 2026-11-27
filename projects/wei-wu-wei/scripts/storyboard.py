"""Shot list for 《味無味》 (Tao Te Ching, chapter 63), a short drama: writes work/shots.json, work/lines.json and
docs/storyboard.md.

Shot kinds
  ref   characters from work/refs/<name>.jpg, no key frame (Ref2VA)
  hyb   key frame + character refs (Hybrid)
  i2v   key frame only (I2VA)
  proc  drawn by render.py (phone screens, title, end card) over a blurred plate from another shot
dur is the edit length; seconds is what the video model generates (>= dur, 4..6 s keeps drift down).
lines: (offset s, speaker, zh, en); speaker is lin (inner voice), zhou, or none (subtitle only).
card: a chapter line set as a vertical calligraphy column (zh, en), shown over the shot.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NO_TEXT = ("No readable text, no letters or characters on signs or screens, no subtitles, no watermark, no logo, "
           "no seals.")
LOOK = ("Cinematic film still, Wong Kar-wai inspired color: deep teal shadows, warm amber tungsten highlights, "
        "magenta neon accents, anamorphic 35mm film grain, shallow depth of field, photorealistic, natural skin "
        "texture, 2.39:1 framing with the subject in the central band. " + NO_TEXT)
SILENT = (" Realistic, natural motion; faces, hair and clothing stay exactly as in the references. Silent scene, "
          "nobody talks, mouths stay closed, no subtitles, no on-screen text, no scene change, no cuts.")
ALLEY = ("a narrow old alley in a southern Chinese city at night in light rain, wet stone ground, one bare warm "
         "tungsten bulb hanging from a wire over a small steel wonton cart with a big steaming soup pot, two folding "
         "tables and red plastic stools, only soft blurred teal and magenta neon glow far behind reflecting in puddles; plain weathered walls with no signboards, no shop signs, no lettering, no posters")
ZHOU = ("the thin old vendor with short grey hair and white stubble, in a faded navy-blue work jacket with rolled "
        "sleeves, a stained white apron and a white towel over his shoulder")
LIN = ("the young woman with shoulder-length straight black hair in an oversized beige trench coat over a white "
       "shirt")
PHONE = "the phone's screen faces away from the camera, only its glow is visible"

# Chapter 63 lines used on screen (received text) with our English.
CH63 = [("為無為，事無事，味無味。", "Act without forcing. Work without fuss. Taste the tasteless."),
        ("大小多少，報怨以德。", "Great from small, many from few. Answer resentment with kindness."),
        ("圖難於其易，為大於其細。", "Tackle the hard while it is easy; do the great while it is small."),
        ("天下大事，必作於細。", "The great affairs of the world begin in small things.")]

# Phone screens are drawn by render.py (the video model cannot draw readable Chinese). App, handles and posts
# are invented. ui: type + content; render.py lays them out.
POST = dict(app="食探", user="小林不加班", title="【避雷】巷子里那家馄饨，千万别去",
            body="汤跟白开水一样，一点味道都没有。老板全程黑脸，问话不理人，桌子油乎乎的。踩雷了，姐妹们别去！")
SHOTS = [
    # ---------------- cold open: the storm, before we know why
    dict(id="S01", act="开场", kind="proc", dur=6, plate=("S02", 1.0), amb="crowd",
         ui=dict(type="post", post=POST, likes=(1200, 108000), comments=[
             "已拉黑", "这种店怎么还开着", "坐标发一下，我去看看", "支持曝光！", "今晚去他店里直播"]),
         sfx=[(0.3, "buzz"), (2.0, "pings"), (4.0, "pings")]),
    dict(id="S02", act="开场", kind="ref", refs=["zhou"], dur=5, seconds=5, amb="crowd",
         video_prompt="Night, light rain, " + ALLEY + ". A crowd of young people in raincoats stands around the "
                      "small wonton stall holding up glowing phones with bright flashlights pointed at " + ZHOU + ", "
                      "who keeps his head down and calmly folds wontons under the bulb, blinking in the glare. "
                      "Medium-wide shot, handheld, slow push-in. " + LOOK + SILENT),
    dict(id="S03", act="开场", kind="i2v", dur=4, seconds=5, amb="crowd", sfx=[(0.5, "shutter"), (1.6, "shutter")],
         prompt="Extreme close-up macro of an old man's weathered wrinkled hands folding a small wonton on a steel "
                "counter dusted with flour, a small bowl of pork filling and a stack of thin wrappers beside them, "
                "harsh white phone flashlight glare and flash flares sweep across the hands from outside the frame, "
                "warm tungsten light behind, steam drifting. " + LOOK,
         video_prompt="The old hands keep folding the wonton slowly and steadily, pinching the edges closed; white "
                      "flash glares flicker across them. Static macro shot." + SILENT),
    dict(id="S04", act="开场", kind="proc", dur=7, plate=("S03", 3.0), title=True, amb="rain_far",
         sfx=[(0.0, "boom")]),
    # ---------------- act 1: three days earlier
    dict(id="S05", act="三天前", kind="ref", refs=["lin"], dur=5, seconds=5, amb="office_night",
         label=("三天前 · 晚上十一点", "THREE DAYS EARLIER · 11 P.M."),
         video_prompt="Night, a large empty open-plan office with rows of dark desks, only one desk lamp and a "
                      "computer monitor still on. " + LIN + " sits alone at the desk, an ID lanyard round her neck, "
                      "rubs her tired eyes, then closes the laptop and leans back exhausted. Cold blue monitor light on "
                      "her face, city lights through the window behind. Medium shot, slow push-in. " + LOOK + SILENT),
    dict(id="S06", act="三天前", kind="ref", refs=["lin"], dur=5, seconds=5, amb="rain_alley",
         video_prompt="Night, light rain. " + LIN + " walks away from the camera down " + ALLEY + ", without an "
                      "umbrella, hunched, her canvas tote on her shoulder, toward the small warm glow of the stall far "
                      "ahead. Seen from behind, slow tracking shot following her. " + LOOK + SILENT),
    dict(id="S07", act="三天前", kind="ref", refs=["lin", "zhou"], dur=6, seconds=6, amb="stall",
         video_prompt="Night, light rain, " + ALLEY + ". " + LIN + " sits down on a red plastic stool at the folding "
                      "table, looking at her phone (" + PHONE + "). Behind the cart, " + ZHOU + " silently drops a "
                      "handful of wontons into the big boiling pot and stirs them with a long ladle, steam billowing "
                      "into the bulb light. Medium-wide shot, static camera. " + LOOK + SILENT),
    dict(id="S08", act="三天前", kind="i2v", dur=4, seconds=5, amb="stall", sfx=[(0.6, "pour")],
         prompt="Close-up of a ladle pouring clear golden broth over plump wontons in a white porcelain bowl on a "
                "steel counter, only a few chopped green scallions floating in the completely clear pale golden broth, no chili, no red flakes, no oil, thick steam glowing in warm "
                "tungsten light, rain bokeh in teal and magenta behind. " + LOOK,
         video_prompt="The ladle pours the clear broth into the bowl, the wontons sway and float up, steam rises "
                      "thickly. Static close-up." + SILENT),
    dict(id="S09", act="三天前", kind="ref", refs=["lin"], dur=5, seconds=5, amb="stall",
         lines=[(1.6, "lin", "淡得跟白开水一样。", "Bland as plain boiled water.")],
         video_prompt="Night, at a folding table under a warm bulb in a rainy alley. " + LIN + " eats a spoonful of "
                      "wonton soup from a white bowl without looking at it, her eyes fixed on the phone in her other "
                      "hand (" + PHONE + "), then frowns slightly and pushes the bowl away a little. Close medium "
                      "shot, static camera, steam drifting. " + LOOK + SILENT),
    dict(id="S10", act="三天前", kind="i2v", dur=4, seconds=5, amb="stall",
         prompt="Close-up on a folding table at night: an old man's weathered hand gently slides a small glass jar of "
                "deep red homemade chili oil with chili flakes toward a white bowl of plain wonton soup in completely clear pale broth with only a few green scallions, no chili in the bowl; in the soft "
                "background a young woman's hand in a beige trench-coat sleeve holds a glowing phone, ignoring it. Warm tungsten light, rain "
                "bokeh. " + LOOK,
         video_prompt="The old hand slowly slides the jar of chili oil a little closer to the bowl and withdraws; "
                      "the young woman's hand with the phone does not move. Static close-up." + SILENT),
]

SHOTS += [
    dict(id="S11", act="三天前", kind="ref", refs=["lin", "zhou"], dur=5, seconds=5, amb="stall",
         sfx=[(1.2, "shutter_flash")],
         video_prompt="Night, light rain, " + ALLEY + ". " + LIN + " stands up from the stool, quickly photographs "
                      "the bowl of soup with her phone (a bright flash), leaves some money on the table and walks off "
                      "into the rain. Behind the steaming cart " + ZHOU + " looks up and watches her go, still holding "
                      "the ladle. Medium-wide shot, static camera. " + LOOK + SILENT),
    dict(id="S12", act="三天前", kind="ref", refs=["lin"], dur=5, seconds=5, amb="room_night",
         sfx=[(0.5, "typing")],
         video_prompt="Night, a small dark rented bedroom, rain streaks on the window. " + LIN + ", still in her "
                      "work shirt, lies curled on her side in bed, her face lit cold blue by the phone she holds "
                      "close (" + PHONE + "); she types fast with her thumb, jaw set, eyes hard. Close shot, static "
                      "camera. " + LOOK + SILENT),
    dict(id="S13", act="三天前", kind="proc", dur=6, plate=("S12", 2.0), amb="room_night",
         ui=dict(type="compose", post=POST), sfx=[(0.2, "typing"), (4.9, "send")]),
    dict(id="S14", act="三天前", kind="ref", refs=["lin"], dur=5, seconds=5, amb="room_night",
         card=("輕諾必寡信，多易必多難。", "Promise lightly and trust thins; take all things lightly and much grows hard."),
         sfx=[(0.8, "buzz_soft"), (2.4, "buzz_soft"), (3.6, "buzz_soft")],
         video_prompt="Night, a small dark bedroom. " + LIN + " is asleep in her clothes in bed in the background, "
                      "softly out of focus. In the foreground on the bedside table a phone lies face down and its edges "
                      "light up again and again with a cold glow, vibrating slightly. Static close shot, rain shadows "
                      "on the wall. " + LOOK + SILENT),
    # ---------------- act 2: the snowball
    dict(id="S15", act="发酵", kind="proc", dur=6, plate=("S14", 1.0), amb="room_night",
         label=("第二天", "THE NEXT DAY"),
         ui=dict(type="avalanche", post=POST, likes=(108000, 1020000), comments=[
             "黑心店，查查卫生", "老板拽什么拽", "已举报", "坐标：老城区梧桐巷", "去他那儿刷差评",
             "这种人就该关门", "冲！", "转发了", "看他还敢不敢", "@本地美食 曝光一下"]),
         sfx=[(0.0, "pings"), (1.5, "pings"), (3.0, "pings"), (4.5, "pings")]),
    dict(id="S16", act="发酵", kind="ref", refs=["zhou"], dur=5, seconds=5, amb="crowd",
         video_prompt="Night, light rain, " + ALLEY + ". A young man in a black jacket livestreams with a phone on a "
                      "selfie stick and a small ring light, his back to the camera, pointing it at the stall; strangers "
                      "with umbrellas crowd behind him filming. Behind the cart " + ZHOU + " keeps his head down and "
                      "ladles soup, silent. Medium shot over the streamer's shoulder, handheld. " + LOOK + SILENT),
    dict(id="S17", act="发酵", kind="ref", refs=["zhou"], dur=6, seconds=6, amb="rain_alley",
         card=("大小多少。", "Great from small, many from few."),
         video_prompt="Night, heavier rain, " + ALLEY + ", completely empty of customers: the red stools are stacked "
                      "and wet. " + ZHOU + " stands alone under the single bulb, which sways slightly in the wind, "
                      "seen from behind and in profile, slowly wiping an empty table with his towel, then he stops and "
                      "sits down on a stool with his back to the camera, looking down the empty alley; he never turns "
                      "toward the camera. Wide shot, static camera, long lens. " + LOOK + SILENT),
    # ---------------- act 3: the turn
    dict(id="S18", act="反转", kind="hyb", refs=["zhou"], dur=5, seconds=5, amb="dawn_kitchen",
         label=("凌晨四点", "4 A.M."),
         prompt="Before dawn, 4 a.m., a tiny cramped old kitchen with peeling green walls lit by one bare bulb: a thin "
                "old man with short grey hair and white stubble in a faded navy-blue work jacket and white apron "
                "stands over a huge steel stockpot of simmering broth with pork bones, chicken frames and dried "
                "shrimp, patiently skimming the grey foam off the surface with a ladle; dark blue night outside a small "
                "window; thick steam. Medium close shot. " + LOOK,
         video_prompt="The old man slowly and carefully skims the foam from the simmering stockpot and taps the "
                      "ladle on the rim; steam rises; he is calm and focused. Static camera, slow push-in." + SILENT),
    dict(id="S19", act="反转", kind="proc", dur=8, plate=("S18", 2.0), amb="dawn_kitchen",
         ui=dict(type="expose", post=dict(app="食探", user="梧桐巷老邻居",
                                          title="那碗“白开水”，周伯熬了三十年",
                                          body="周伯每天凌晨四点起来熬汤，骨头熬六个钟头，不放味精。清洁工来吃，"
                                               "他从不收钱。他左耳听不见，不是不理人。"),
                 likes=(3000, 860000),
                 comments=["我哭了", "原来是这样", "那个发避雷帖的出来道歉！", "人肉她"]),
         sfx=[(0.0, "pings"), (3.0, "pings"), (6.0, "pings")]),
    dict(id="S20", act="反转", kind="proc", dur=6, plate=("S21", 2.0), amb="office_day",
         ui=dict(type="doxx", user="小林不加班", comments=[
             "扒到了，她叫林*，在XX公司上班", "这是她的照片", "去她公司评论区", "这种人不配有好日子",
             "她也该尝尝这滋味", "已转发给她领导"]),
         sfx=[(0.0, "pings"), (1.2, "pings"), (2.4, "pings"), (3.6, "pings"), (4.8, "pings")]),
    dict(id="S21", act="反转", kind="ref", refs=["lin"], dur=5, seconds=5, amb="office_day",
         video_prompt="Day, a bright open-plan office. " + LIN + " with an ID lanyard sits at her desk staring at her "
                      "screen, frozen. In the soft background two colleagues glance over at her through a glass wall, "
                      "lean together whispering behind a hand, and look away. Medium shot, static camera, cold daylight "
                      "with a teal tint. " + LOOK + SILENT),
    dict(id="S22", act="反转", kind="ref", refs=["lin"], dur=7, seconds=7, amb="room_night",
         lines=[(0.6, "lin", "原来一句话，打出来的时候那么轻……", "A sentence weighs nothing when you type it..."),
                (4.0, "lin", "落到一个人身上，那么重。", "...and so much when it lands on someone.")],
         sfx=[(0.4, "buzz_soft"), (2.0, "buzz_soft"), (4.2, "buzz_soft")],
         video_prompt="Night, a small dark bedroom lit only by the cold glow from a phone lying face down on the "
                      "floor. " + LIN + " sits on the floor against the bed, hugging her knees, her "
                      "face half hidden in her arms, eyes wet and open, staring at nothing. The phone keeps lighting up "
                      "and buzzing on the floor. Close medium shot, static camera. " + LOOK + SILENT),
]

SHOTS += [
    # ---------------- climax: the second bowl
    dict(id="S23", act="回到巷子", kind="ref", refs=["lin"], dur=5, seconds=5, amb="rain_alley",
         video_prompt="Late night, light rain. " + LIN + " in her beige trench coat walks slowly "
                      "toward the camera down " + ALLEY + ", hesitant, her hands in her pockets, her eyes down; the warm "
                      "bulb of the stall glows behind the camera onto her face. Slow backward tracking shot. "
                      + LOOK + SILENT),
    dict(id="S24", act="回到巷子", kind="ref", refs=["lin", "zhou"], dur=6, seconds=6, amb="stall",
         video_prompt="Late night, light rain, " + ALLEY + ", the stall is closing: the stools are stacked. " + ZHOU +
                      " is stacking the last stool when he notices " + LIN + " standing at the edge of the light. He "
                      "looks at her for a moment, then quietly takes one red stool back off the stack and sets it down "
                      "at the table for her. Medium-wide shot, static camera. " + LOOK + SILENT),
    dict(id="S25", act="回到巷子", kind="ref", refs=["lin", "zhou"], dur=6, seconds=6, amb="stall",
         lines=[(2.6, "lin", "对不起……", "I'm sorry...")],
         video_prompt="Late night under the warm bulb at the folding table. " + LIN + " sits on the red stool with her "
                      "head bowed, hands in her lap. " + ZHOU + " sets a steaming white bowl of wonton soup and a small "
                      "glass jar of red chili oil in front of her, then stands beside the table. She does not look "
                      "up. Medium shot, static camera, steam in the light. " + LOOK + SILENT),
    dict(id="S26", act="回到巷子", kind="i2v", dur=5, seconds=5, amb="stall", sfx=[(0.8, "drip")],
         card=("味無味。", "Taste the tasteless."),
         lines=[(0.4, "zhou", "上回你没放辣油。", "Last time you skipped the chili oil."),
                (2.6, "zhou", "我自己炸的。", "I make it myself.")],
         prompt="Extreme macro close-up looking down into a white porcelain bowl of clear golden wonton broth: a single "
                "spoonful of deep red chili oil is just touching the surface and blooming outward in glossy red "
                "ribbons, the reflection of a warm bare bulb glowing on the broth, two plump wontons and green "
                "scallions below, steam. " + LOOK,
         video_prompt="The red chili oil spreads slowly across the clear broth in swirling ribbons, the bulb's "
                      "reflection trembles, steam rises. Static overhead macro, very slow." + SILENT),
    dict(id="S27", act="回到巷子", kind="ref", refs=["lin"], dur=7, seconds=7, amb="stall",
         lines=[(1.2, "lin", "原来不是汤没有味道，", "It wasn't that the soup had no taste."),
                (4.0, "lin", "是我没尝。", "I never tasted it.")],
         video_prompt="Late night under a warm bulb. Close-up of " + LIN + " slowly sipping broth from a white "
                      "porcelain spoon, holding the spoon with both hands, eyes closed; a single tear runs down her "
                      "cheek; she lowers the spoon and keeps her eyes closed, breathing out. Steam in the warm light, "
                      "rain bokeh behind. Static close-up. " + LOOK + SILENT),
    dict(id="S28", act="回到巷子", kind="ref", refs=["lin", "zhou"], dur=6, seconds=6, amb="rain_alley",
         card=("報怨以德。", "Answer resentment with kindness."),
         video_prompt="Late night, light rain, high wide angle looking down on " + ALLEY + ": under the single warm "
                      "bulb two small figures, " + LIN + " eating slowly at the folding table and " + ZHOU + " sitting "
                      "down on a stool across from her, the only light in the dark wet alley; steam drifts up past the "
                      "bulb. Slow crane up. " + LOOK + SILENT),
    # ---------------- resolution
    dict(id="S29", act="尾声", kind="proc", dur=7, plate=("S28", 3.0), amb="rain_far",
         ui=dict(type="repost", old=POST, post=dict(app="食探", user="小林不加班", title="我错了",
                                                    body="那天是我最累、最没耐心的一天。周伯的汤，要慢慢喝。"),
                 likes=(0, 37)),
         sfx=[(0.8, "delete"), (5.6, "send")]),
    dict(id="S30", act="尾声", kind="hyb", refs=["zhou"], dur=5, seconds=5, amb="dawn_alley",
         label=("凌晨四点", "4 A.M."),
         prompt="Pre-dawn blue hour in a narrow old alley, the wonton stall under its single warm bulb: a thin old man "
                "with short grey hair in a faded navy-blue work jacket, white apron and a towel on his shoulder lifts "
                "the lid off the big steel soup pot and a huge cloud of white steam bursts up into the bulb light; deep "
                "blue sky glow at the far end of the alley. Medium shot. " + LOOK,
         video_prompt="The old man lifts the pot lid and a great cloud of steam billows up and glows in the bulb "
                      "light, drifting upward; he looks into the pot, calm. Static camera." + SILENT),
    dict(id="S31", act="尾声", kind="i2v", dur=7, seconds=7, amb="dawn_alley",
         card=CH63[3],
         prompt="High crane shot at dawn above the tiled rooftops of an old southern Chinese neighborhood: deep in a "
                "narrow alley far below, one tiny warm bulb glows over a small food stall and a thin column of white "
                "steam rises from it into the cool blue morning air, the first warm sunlight touching the rooftops and "
                "distant towers. Ultra-wide. " + LOOK,
         video_prompt="The camera rises slowly and steadily higher above the rooftops, the tiny steam column keeps "
                      "rising from the alley, dawn light spreads across the roofs. Slow crane up, no cuts." + SILENT),
    dict(id="S32", act="尾声", kind="proc", dur=8, plate=("S31", 5.5), endcard=True, amb="dawn_alley"),
]


def main():
    t, shots, lines = 0.0, [], []
    for s in SHOTS:
        s = dict(s, t=round(t, 3), end=round(t + s["dur"], 3), no_frame=s["kind"] == "ref")
        s["subs"] = []
        for k, (off, spk, zh, en) in enumerate(s.pop("lines", [])):
            lid = f"{s['id']}_{k}"
            s["subs"].append(dict(id=lid, t=round(s["t"] + off, 3), off=off, speaker=spk, zh=zh, en=en))
            lines.append(dict(id=lid, speaker=spk, zh=zh))
        shots.append(s)
        t += s["dur"]
    work = os.path.join(ROOT, "work")
    os.makedirs(work, exist_ok=True)
    json.dump(dict(shots=shots, end=round(t, 3), chapter=CH63), open(os.path.join(work, "shots.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(lines, open(os.path.join(work, "lines.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_md(shots, t)
    gen = [s for s in shots if s["kind"] != "proc"]
    print(f"{len(shots)} shots, {t:.1f} s, {len(gen)} generated clips ({sum(s['seconds'] for s in gen)} s), "
          f"{sum(1 for s in shots if s['kind'] in ('i2v', 'hyb'))} key frames, {len(lines)} voice lines")


MODE = dict(ref="Ref2VA (character refs)", hyb="Hybrid (key frame + refs)", i2v="I2VA (key frame)",
            proc="drawn (render.py)")
UI_DESC = dict(post="phone: the 避雷 post, likes climbing, angry comments rising",
               compose="phone: she types the post, then taps 发布",
               avalanche="phone: the post goes viral, the comment flood turns into a mob",
               expose="phone: the neighbour's post about 周伯 reverses the story",
               doxx="phone: the mob turns on her (name half-masked, workplace, photo)",
               repost="phone: she deletes the old post and writes a short new one")


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def write_md(shots, total):
    md = ["# 《味無味》 storyboard", "",
          f"Generated by `scripts/storyboard.py`. {len(shots)} shots, {mmss(total)}. 1920×1080, 2.39:1 letterbox, "
          "24 fps. Mandarin voice, Chinese and English subtitles.", "",
          "| # | Time | Act | Len | Source | Beat |", "|---|---|---|---|---|---|"]
    for s in shots:
        beat = (s.get("video_prompt") or UI_DESC.get(s.get("ui", {}).get("type"), "")
                or ("title card" if s.get("title") else "end card")).split(". ")[0:2]
        beat = ". ".join(beat)[:110]
        md.append(f"| {s['id']} | {mmss(s['t'])} | {s['act']} | {s['dur']} s | {MODE[s['kind']]} | {beat} |")
    md += ["", "## Shots", ""]
    for s in shots:
        md.append(f"### {s['id']} · {mmss(s['t'])}–{mmss(s['end'])} · {s['act']}")
        md.append("")
        md.append(f"- **Source:** {MODE[s['kind']]}" + (f", refs {', '.join(s['refs'])}" if s.get("refs") else "")
                  + (f", generates {s['seconds']} s" if s.get("seconds") else "")
                  + (f", background plate from {s['plate'][0]} at {s['plate'][1]} s" if s.get("plate") else ""))
        if s.get("label"):
            md.append(f"- **Station label:** {s['label'][0]} / {s['label'][1]}")
        if s.get("title"):
            md.append("- **Title:** 《味無味》, then 《道德經》第六十三章 · 為無為，事無事，味無味")
        if s.get("endcard"):
            md.append("- **End card:** 天下大事，必作於細 → 一条评论，打出来很轻，落下去很重 → fiction notice, 12377 report line")
        if s.get("prompt"):
            md.append(f"- **Key frame:** {s['prompt'].split(' Cinematic film still')[0]}")
        if s.get("video_prompt"):
            md.append(f"- **Action:** {s['video_prompt'].split(' Cinematic film still')[0].split(' Realistic, natural')[0]}")
        if s.get("ui"):
            ui = s["ui"]
            md.append(f"- **Screen:** {UI_DESC[ui['type']]}")
            p = ui.get("post")
            if p:
                md.append(f"  - @{p['user']}：**{p['title']}** {p['body']}")
            if ui.get("likes"):
                md.append(f"  - likes {ui['likes'][0]:,} → {ui['likes'][1]:,}")
            if ui.get("comments"):
                md.append("  - comments: " + " / ".join(ui["comments"]))
        if s.get("card"):
            md.append(f"- **Chapter line:** {s['card'][0]} / *{s['card'][1]}*")
        for sub in s["subs"]:
            who = {"lin": "林晓 (inner voice)", "zhou": "周伯 (off screen)"}.get(sub["speaker"], "")
            md.append(f"- **{who} @ +{sub['off']} s:** {sub['zh']} / *{sub['en']}*")
        sfx = ", ".join(f"{c} @{o}s" for o, c in s.get("sfx", []))
        md.append(f"- **Sound:** {s['amb']}" + (f"; {sfx}" if sfx else ""))
        md.append("")
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md))


if __name__ == "__main__":
    main()
