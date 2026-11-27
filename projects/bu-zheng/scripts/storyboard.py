"""Shot list for 《不爭》 (Yield), a short drama on Tao Te Ching chapter 22 and Carnegie's "you can't win an
argument": writes work/shots.json, work/lines.json and docs/storyboard.md.

Shot kinds
  ref   characters from work/refs/<name>.jpg, no key frame (Ref2VA)
  hyb   key frame + character refs (Hybrid): the key frame fixes the set and props, the refs fix the person
  i2v   key frame only (I2VA): hands, objects, water, aerials; no recognisable faces
  anchor=True adds an end frame work/frames/<id>_end.png (FL2VA, first and last frame)
  proc  drawn by render.py (slides, phone, cards, title, end card) over a blurred plate from another shot
dur is the edit length; seconds is what the video model generates (5-6 s keeps drift down).
lines: (offset s, speaker, zh, en); a line may run on into the next shot. speaker is shen, shen_in (her inner voice), gu, or none (subtitle only).
Faces of whoever is speaking are kept small, turned away or out of frame: the clips are silent and the voices are
added in the mix, so a visible face must not be seen "not talking" through a line.
card: ("tao", zh, en) is a chapter-22 line set as a vertical calligraphy column; ("dale", zh, en) is the
Carnegie quote set as a book-page epigraph.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NO_TEXT = ("No readable text, no letters or characters on signs, screens or paper, no subtitles, no watermark, "
           "no logo, no seals.")
LOOK = ("Cinematic film still, Jiangnan water-town realism: soft diffused light, muted jade-green and slate-grey "
        "palette with warm aged-wood and lamp tones, faint mist, anamorphic 35mm film grain, shallow depth of field, "
        "photorealistic, natural skin texture, 2.39:1 framing with the subject in the central band. " + NO_TEXT)
SILENT = (" Realistic, natural motion; faces, hair and clothing stay exactly as in the references. Silent scene, "
          "nobody talks, mouths stay closed, no subtitles, no on-screen text, no scene change, no cuts.")
SHEN = ("the young woman with a sleek chin-length black bob in a charcoal-grey wool coat over a black turtleneck")
GU = ("the lean old man with close-cropped white hair and a short white beard in a faded indigo-blue Chinese cotton "
      "jacket with knotted cloth buttons and a red carpenter's pencil behind his ear")
HALL = ("a converted old ancestral hall used as a neighbourhood meeting room at night: dark carved wooden beams, "
        "white plaster walls, cold fluorescent tube lights, rows of folding chairs full of elderly residents in "
        "winter jackets, a projector beam cutting through dust onto a large screen showing a bright architectural "
        "rendering of a riverfront with a long grey concrete flood wall; bare plaster walls and plain dark beams with no banners, no signs, no posters, no calligraphy, no lettering anywhere")
TOWN = ("an old Jiangnan water town on a wide bending river: whitewashed walls and black-tiled roofs, worn granite "
        "steps down to the water, weeping willows, small wooden boats moored along the bank")
HOUSE = ("a two-hundred-year-old timber house standing at the very bend of the river, its open ground floor raised "
         "on dark granite piers so the river can pass beneath it, dark wooden columns and lattice, black tile roof")
SHED = ("an open-sided tiled boat shed on the riverbank beside the old timber house: a half-built wooden boat on "
        "trestles, curled wood shavings on the floor, hand planes and clamps on a worn workbench, the river behind")

# Chapter 22 lines used on screen (received text) with our English.
CH22 = dict(
    bend=("曲則全，枉則直。", "Bend, and stay whole. Yield, and be made straight."),
    low=("窪則盈，敝則新。", "The low ground is filled. What is worn is made new."),
    shine=("不自是，故彰。", "Not insisting he is right, he shines."),
    end=("夫唯不爭，故天下莫能與之爭。", "Because he does not contend, no one under heaven can contend with him."),
)
DALE = ("你赢不了争论。输了，你就输了；赢了，你还是输了。",
        "You can't win an argument. If you lose it, you lose it; and if you win it, you lose it.",
        "戴尔·卡耐基《人性的弱点》", "Dale Carnegie, How to Win Friends and Influence People")
DALE_END = ("在争论中获胜的唯一方法，就是避免争论。",
            "The only way to get the best of an argument is to avoid it.")

# Slides and phone screens are drawn by render.py (the video model cannot draw readable Chinese).
SLIDE_WALL = dict(title=("柳湾片区 · 防洪改造", "WILLOW BEND · FLOOD DEFENCE"), bullets=[
    ("百年一遇洪水位", "4.2 m", "100-year flood level"),
    ("防洪墙顶高程", "4.5 m", "Flood wall crest"),
    ("同意签约", "40 / 41 户", "Households signed")])
SLIDE_GU = dict(title=("柳湾片区 · 透水改造", "WILLOW BEND · LET THE RIVER THROUGH"), bullets=[
    ("底层架空", "石墩透水", "Raised on stone piers"),
    ("河道不收窄", "水来，水走", "Water comes, water goes"),
    ("方法来源", "顾师傅", "Method: Master Gu")])
CHAT = dict(contact="王总", msgs=[
    ("in", "顾家昨晚撤回了同意书。", "Gu withdrew his consent last night."),
    ("in", "41户，就差他一户。", "41 households. He's the only one left."),
    ("in", "一周内搞不定，项目撤销。", "Sort it out within a week, or the project is cancelled."),
    ("out", "明白。", "Understood.")])

SHOTS = [
    # ---------------- cold open: she wins the argument
    dict(id="S01", act="开场", kind="ref", refs=["shen", "gu"], dur=6, seconds=6, amb="hall",
         lines=[(3.9, "gu", "那道墙，不能修。", "That wall must not be built.")],
         video_prompt="Night. " + HALL + ". Seen from behind, " + SHEN + " stands at the front beside the glowing "
                      "projector screen, a dark silhouette against its light, a slim remote in her hand. Far back in "
                      "the audience, small in the frame, " + GU + " slowly rises from his folding chair, and the "
                      "residents around him turn to look. Wide shot from behind her shoulder, slow push-in. "
                      + LOOK + SILENT),
    dict(id="S02", act="开场", kind="ref", refs=["shen"], dur=5, seconds=5, amb="hall",
         lines=[(0.7, "shen", "顾师傅，数据不会说谎。", "Master Gu, the numbers don't lie.")],
         sfx=[(3.6, "click")],
         video_prompt="Night, in " + HALL + ". Over-the-shoulder shot from behind " + SHEN + " at the front of the "
                      "room: the back of her head and her shoulder fill one side of the frame, the rows of seated "
                      "elderly residents soft in the background watching her. She lifts the remote and points it "
                      "at the screen; the projector light flickers across her hair. Static camera. " + LOOK + SILENT),
    dict(id="S03", act="开场", kind="proc", dur=7.5, plate=("S01", 3.0), amb="hall", slide=SLIDE_WALL,
         lines=[(0.3, "shen", "百年一遇的洪水，四点二米。墙，四点五米。",
                 "A once-a-century flood: 4.2 metres. The wall: 4.5."),
                (5.3, "shen", "凭经验，挡不住水。", "Gut feeling won't hold back water.")],
         sfx=[(0.0, "click"), (1.9, "click"), (3.8, "click")]),
    dict(id="S04", act="开场", kind="ref", refs=["gu"], dur=5, seconds=5, amb="hall", sfx=[(0.3, "laugh")],
         video_prompt="Night, in " + HALL + ". " + GU + " stands alone among the seated rows, lit by the cold "
                      "projector light; the residents around him chuckle and shake their heads. He looks down, his "
                      "jaw tight, and slowly sits back down on his folding chair, his big hands resting on his "
                      "knees. Medium shot, static camera. " + LOOK + SILENT),
    dict(id="S05", act="开场", kind="ref", refs=["shen"], dur=4, seconds=5, amb="hall", sfx=[(0.0, "applause")],
         lines=[(1.4, "shen_in", "我赢了。", "I won.")],
         video_prompt="Night, in " + HALL + ". " + SHEN + " stands beside the bright projector screen in profile, "
                      "lowers the remote and lifts her chin with a small satisfied smile, her lips closed, as the "
                      "seated residents in the soft background applaud. Medium close shot from the side, static "
                      "camera. " + LOOK + SILENT),
    # anchored: the Hybrid take spawned a second Gu in the foreground. Start = that take at 2.8 s (one Gu mid-aisle),
    # end = the original key frame (one Gu near the door): same room, one man, motion only away from camera
    dict(id="S06", act="开场", kind="hyb", refs=["gu"], dur=5, seconds=5, amb="rain_door", anchor=True,
         frame_path="work/anchors/S06_start.png",
         prompt=open(os.path.join(ROOT, "prompts", "S06b.txt"), encoding="utf-8").read().strip(),
         video_prompt="Night, inside the old hall after the meeting, looking down the aisle toward the open entrance "
                      "doors and the rain outside. Seen from behind, " + GU + " keeps walking slowly away down the "
                      "aisle, reaches the open doors at the far end of the aisle. He is the only person walking; nobody else "
                      "enters the frame. The hall, the chairs and the seated residents stay exactly as they are. "
                      "Static wide shot." + SILENT),
    dict(id="S07", act="开场", kind="proc", dur=7, plate=("S06", 4.0), title=True, amb="rain_far",
         sfx=[(0.0, "boom")]),
    # ---------------- act 1: winning is losing
    dict(id="S08", act="赢了", kind="i2v", dur=4, seconds=5, amb="morning_river", sfx=[(1.4, "lock")],
         label=("第二天 · 清晨", "THE NEXT MORNING"),
         prompt=open(os.path.join(ROOT, "prompts", "S08c.txt"), encoding="utf-8").read().strip(),
         video_prompt="The old thumb presses the open shackle down into the padlock body until it snaps shut, "
                      "locking the iron chain that runs through both door rings; the hand lets go and slowly "
                      "withdraws out of the frame. The locked padlock and the chain hang still across the seam of "
                      "the two doors. Static close-up." + SILENT),
    # Hybrid on a key frame of the same green-black doors, chain and padlock as S08 (the Ref2VA take invented a
    # different, unlocked door)
    dict(id="S09", act="赢了", kind="hyb", refs=["shen"], dur=5, seconds=5, amb="morning_river",
         sfx=[(0.5, "knock"), (1.4, "knock")],
         prompt=open(os.path.join(ROOT, "prompts", "S09b.txt"), encoding="utf-8").read().strip(),
         video_prompt="Early morning mist at the old green-black double doors chained shut with the black padlock. "
                      + SHEN + ", in profile, knocks twice on the door with her knuckles, waits, lowers her hand, then "
                      "looks down at the phone she takes from her coat pocket (the phone's screen faces away from the "
                      "camera). The doors, chain and padlock stay exactly as they are. Static camera." + SILENT),
    dict(id="S10", act="赢了", kind="proc", dur=7, plate=("S09", 3.0), amb="morning_river", chat=CHAT,
         sfx=[(0.3, "ping"), (1.8, "ping"), (3.3, "ping"), (5.4, "send")]),
    # S11 and S12 are a matched pair on one set: S11 runs from S12's end frame (document out on the step) to S12's
    # start frame (document half under the door), so door, document and printed cover are identical in both.
    dict(id="S11", act="赢了", kind="i2v", dur=5, seconds=5, amb="morning_river", sfx=[(1.2, "paper")],
         anchor=True, frame_path="work/anchors/S12_end.png",
         lines=[(0.8, "shen", "顾师傅，方案我重新算过了，您看一眼。",
                 "Master Gu, I've run the numbers again. Please, just take a look.")],
         video_prompt="A young woman's hand in a charcoal-grey wool coat sleeve with a black knit turtleneck cuff (no white shirt cuff) reaches in from the bottom edge of the "
                      "frame, rests on the thick stitched document with the dark navy printed cover and slowly pushes it across "
                      "the wet granite and in under the gap at the bottom of the door, then withdraws out of the frame. "
                      "Only her hand and sleeve are ever visible. The printed cover stays exactly the same: no new writing, no handwriting, no signature. Static "
                      "ground-level shot." + SILENT),
    # S12 is anchored between two frames of its first take (the slide-out motion was right), each with the printed
    # Chinese cover composited by work/anchors/cover.py, so the model keeps real text instead of inventing script.
    dict(id="S12", act="赢了", kind="i2v", dur=4, seconds=5, amb="morning_river", sfx=[(0.6, "paper")],
         anchor=True, frame_path="work/anchors/S12_start.png",
         prompt="Ground-level macro close-up of the narrow gap under an old dark wooden door on a wet granite "
                "doorstep: a thick bound document with a plain light-grey cover lies half under the door, morning "
                "mist, soft grey light. " + LOOK,
         video_prompt="The thick stitched document with the dark navy printed cover is pushed slowly back out "
                      "from under the door, sliding toward the camera across the wet granite, and stops. The printed "
                      "cover stays exactly the same the whole time: no new writing, no handwriting, no signature. Static macro shot, nobody "
                      "in frame." + SILENT),
    dict(id="S13", act="赢了", kind="ref", refs=["shen"], dur=7, seconds=6, amb="office_rain",
         lines=[(0.6, "shen_in", "我每一条都是对的。", "I was right on every point."),
                (3.6, "shen_in", "那我输在哪儿？", "So where did I lose?")],
         video_prompt="Night, a small temporary site office in an old room, rain on the window. " + SHEN + ", coat "
                      "off, black turtleneck, sits alone at a desk covered with printouts beside a white foam "
                      "architectural model of a riverfront with a long wall, lit by one desk lamp. She stares at the "
                      "model, then rubs her temples with her eyes closed. Medium shot from the side, slow push-in. "
                      + LOOK + SILENT),
    dict(id="S14", act="赢了", kind="i2v", dur=7, seconds=6, amb="rain_river", card=("dale",) + DALE[:2],
         prompt="Night rain falling on a dark wide river: countless rings of ripples on the black water, the blurred "
                "warm reflection of a single distant lamp on the far bank, mist. Moody, minimal. " + LOOK,
         video_prompt="Rain keeps falling on the dark river, ripples spreading and overlapping, the lamp reflection "
                      "trembling. Static camera." + SILENT),
    # ---------------- act 2: bend
    dict(id="S15", act="曲", kind="ref", refs=["shen"], dur=6, seconds=6, amb="dawn_river",
         label=("第三天 · 清晨", "DAY THREE · EARLY MORNING"),
         video_prompt="Dawn, thick white mist over " + TOWN + ". " + SHEN + " walks slowly and alone along the "
                      "riverside stone path under the willows, holding a paper cup, her coat collar up, seen from "
                      "behind, the wide river bending away ahead of her. Slow tracking shot following her. "
                      + LOOK + SILENT),
    dict(id="S16", act="曲", kind="i2v", dur=5, seconds=5, amb="stream", card=("tao",) + CH22["bend"],
         prompt="Close-up of clear river water flowing smoothly around a large dark mossy boulder at a bend, the "
                "current parting softly around it and joining again behind it, silver dawn light on the water, "
                "mist. " + LOOK,
         video_prompt="The clear water keeps flowing around the boulder, parting and rejoining, gentle ripples and "
                      "light glints. Static camera." + SILENT),
    dict(id="S17", act="曲", kind="ref", refs=["gu"], dur=5, seconds=5, amb="shed", sfx=[(0.6, "plane"), (2.6, "plane")],
         video_prompt="Early morning in " + SHED + ". " + GU + " runs a wooden hand plane along a long plank on "
                      "the trestles in long steady strokes, pale curls of wood shaving spilling to the floor, his "
                      "face calm and focused, seen in profile. Medium shot, static camera, mist over the river "
                      "behind. " + LOOK + SILENT),
    dict(id="S18", act="曲", kind="ref", refs=["shen", "gu"], dur=6, seconds=6, amb="shed",
         sfx=[(0.8, "plane"), (3.4, "plane")],
         video_prompt="Early morning in " + SHED + ". " + SHEN + " stops quietly at the open edge of the shed. "
                      "Instead of speaking she sets her drawing tube down and sits on a low wooden stool to watch. "
                      + GU + ", planing a plank at the boat, glances at her once and keeps working. Wide shot, "
                      "static camera, both people seen in profile. " + LOOK + SILENT),
    dict(id="S19", act="曲", kind="i2v", dur=5, seconds=5, amb="shed", sfx=[(0.3, "pour")],
         prompt="Close-up in a wooden boat workshop: a long pale wooden plank clamped over a curved wooden bending "
                "form, a dented old kettle pouring steaming hot water along the plank, thick steam rising in soft "
                "window light, an old man's weathered hand pressing the plank down. " + LOOK,
         video_prompt="Hot water pours along the plank, steam billows up, and the weathered hand presses the "
                      "softened plank so it slowly bends down into the curve of the form. Static close-up."
                      + SILENT),
    dict(id="S20", act="曲", kind="ref", refs=["shen", "gu"], dur=6, seconds=6, amb="shed",
         lines=[(0.4, "gu", "硬掰，会断。", "Force it, and it snaps."),
                (2.9, "gu", "得顺着它的纹。", "You have to go with its grain.")],
         video_prompt="In " + SHED + ", steam rising. " + SHEN + " kneels and presses down the far end of a long "
                      "steaming plank over a curved bending form with both hands, helping; " + GU + ", seen from "
                      "behind, holds the near end and slowly eases it into the curve. Medium shot, static camera. "
                      + LOOK + SILENT),
    dict(id="S21", act="曲", kind="ref", refs=["shen", "gu"], dur=6, seconds=6, amb="river_steps",
         lines=[(0.5, "shen", "顾师傅，那天您想说什么？", "Master Gu, what were you trying to tell us that night?"),
                (3.6, "shen", "我想听听。", "I'd like to hear it.")],
         video_prompt="Morning, the mist lifting. " + SHEN + " and " + GU + " sit side by side on the worn granite "
                      "steps leading down into the river, holding chipped white enamel mugs of tea, seen from behind "
                      "and a little above, looking out over the wide water. Static wide shot. " + LOOK + SILENT),
    dict(id="S22", act="曲", kind="ref", refs=["shen", "gu"], dur=6, seconds=6, amb="house",
         video_prompt="Inside the open ground floor of " + HOUSE + ": dark granite piers and old wooden columns, "
                      "the bright misty river visible beyond. Seen from behind, " + GU + " walks slowly between the "
                      "columns toward the river side, " + SHEN + " following a few steps behind; he stops and lays "
                      "his palm on one thick wooden column. Wide shot, slow push-in. " + LOOK + SILENT),
    dict(id="S23", act="曲", kind="i2v", dur=6, seconds=6, amb="house", marks=True,
         lines=[(0.4, "gu", "五四年，九八年，二零年。", "1954. 1998. 2020."),
                (3.9, "gu", "水都进来过。", "The water came in every time.")],
         prompt="Close-up of a thick old dark wooden column inside an old house, filling the centre of a wide frame, "
                "with exactly three short horizontal notches carved deep into its face, all three inside the middle "
                "half of the picture and evenly spaced: one just above centre, one at centre, one just below "
                "centre; an old man's weathered calloused hand rests flat against the column beside the top notch, "
                "soft grey river light from the side, blurred river behind. " + LOOK,
         # anchored to its own key frame crept 6% closer, so the three notches stay three (render.py MARKS follow it)
         anchor=True,
         video_prompt="The weathered hand rests flat against the column beside the top notch, the fingers moving "
                      "only very slightly; the camera creeps slowly closer. Exactly three carved notches, which stay "
                      "exactly as they are. Static close-up, slow push-in." + SILENT),
    dict(id="S24", act="曲", kind="i2v", dur=6, seconds=6, amb="flood", grade="memory",
         lines=[(0.4, "gu", "进来，又出去。", "It came in, and it went out."),
                (3.0, "gu", "房子一直在。", "And the house is still standing.")],
         prompt="Memory, faded sepia tone: the open ground floor of an old timber house raised on dark granite "
                "piers during a great flood, muddy brown river water flowing calmly and freely beneath it between "
                "the stone piers and wooden columns, the house above standing dry and unharmed, rain falling. "
                "Wide shot. " + LOOK,
         video_prompt="The brown flood water flows steadily between the stone piers and out the other side, "
                      "rain falls, the house stands still above. Static camera." + SILENT),
    dict(id="S25", act="曲", kind="ref", refs=["gu"], dur=6, seconds=6, amb="house",
         lines=[(0.3, "gu", "老辈人盖房子，不跟水争。", "The old builders never fought the water."),
                (3.6, "gu", "你那道墙一挡，水往哪儿去？", "Block it with your wall, and where does the water go?")],
         video_prompt="At the river-side edge of the open ground floor of " + HOUSE + ". " + GU + ", seen from "
                      "behind, slowly raises his arm and points downstream along the river bend toward rows of low "
                      "old houses close to the water. Medium-wide shot from behind him, static camera, misty river "
                      "light. " + LOOK + SILENT),
    # anchored between two frames of its first take (0.0 s and 1.1 s), both in the waterside gallery of S22/S25
    # with the river behind her; after 1.1 s that take drifted into a teahouse interior
    dict(id="S26", act="曲", kind="i2v", dur=5, seconds=5, amb="house",
         anchor=True, frame_path="work/anchors/S26_start.png",
         lines=[(2.4, "shen_in", "……下游。", "...Downstream.")],
         video_prompt="Close-up of " + SHEN + " by the lattice window of the waterside gallery, the river behind "
                      "her. She slowly turns her head to look downstream, her face settling into quiet realization, "
                      "lips closed, eyes glistening. The gallery and the river stay exactly the same. Slow push-in."
                      + SILENT),
    dict(id="S27", act="曲", kind="i2v", dur=5, seconds=5, amb="office_rain", sfx=[(0.4, "pour")],
         lines=[(2.6, "shen_in", "他是对的。", "He was right.")],
         prompt="Night, desk lamp: close-up of a white foam architectural model of a river bend with a long grey "
                "model flood wall on one bank and rows of tiny low white model houses on the opposite bank, a "
                "woman's hand tilting a glass of water over the model's river channel. " + LOOK,
         video_prompt="Water pours from the glass into the model river, hits the long wall, is pushed across and "
                      "spills over the tiny low houses on the opposite bank, flooding them. Static close-up."
                      + SILENT),
    # ---------------- act 3: not contending
    dict(id="S28", act="不爭", kind="i2v", dur=5, seconds=5, amb="office_rain", sfx=[(0.3, "pen"), (2.4, "pen")],
         card=("tao",) + CH22["low"],
         prompt="Night, desk lamp: close-up from above of a large architectural blueprint of a riverfront on a desk, "
                "a woman's hand holding a red pen that has drawn a bold red line crossing out the long flood wall, "
                "pencil sketches of stone piers under houses beginning beside it. " + LOOK,
         video_prompt="The hand draws a second bold red stroke through the wall, then starts sketching small stone "
                      "piers beneath the houses. Static overhead close-up." + SILENT),
    dict(id="S29", act="不爭", kind="ref", refs=["shen", "gu"], dur=6, seconds=6, amb="shed",
         lines=[(0.4, "shen", "那天，是我错了。", "That night, I was wrong."),
                (3.8, "shen", "这是您的办法，您来改。", "This is your method. Please, you correct it.")],
         video_prompt="Daytime in " + SHED + ". Over the shoulder of " + GU + ", seen from behind: " + SHEN + " "
                      "unrolls a large blueprint on the worn workbench beside the half-built boat and smooths it "
                      "flat; he takes the red carpenter's pencil from behind his ear and leans over the drawing to "
                      "mark it, and she leans in beside him, nodding. Medium shot, static camera. " + LOOK + SILENT),
    # S30 and S31 return to the opening's hall: each starts from a frame of the opening take (S01 at 0.4 s, S04 at
    # 0 s), so the room, the crowd and the camera position match; the applause mirrors the laughter in S04.
    dict(id="S30", act="不爭", kind="hyb", refs=["shen"], dur=6, seconds=6, amb="hall_warm",
         frame_path="work/anchors/S30_start.png", label=("一周后 · 晚上", "A WEEK LATER · EVENING"),
         lines=[(0.6, "shen", "这个方案，是顾师傅教我的。", "This plan is one Master Gu taught me.")],
         video_prompt="The same meeting hall a week later. " + SHEN + " stands at the front beside the glowing "
                      "projector screen, turns round to face the seated residents and gestures with an open hand "
                      "toward an old man seated in the front row; the residents turn their heads toward him. The hall, "
                      "the screen and the crowd stay exactly as they are. Static wide shot from the back of the room."
                      + SILENT),
    dict(id="S31", act="不爭", kind="hyb", refs=["gu"], dur=5, seconds=5, amb="hall_warm",
         frame_path="work/anchors/S31_start.png",
         sfx=[(0.2, "applause_warm")], card=("tao",) + CH22["shine"],
         video_prompt="The same meeting hall. " + GU + " stands among the seated elderly residents; they turn toward "
                      "him smiling and start applauding warmly. He looks around, a little embarrassed, and gives a "
                      "small shy smile with his lips closed and a modest nod. Nobody talks. Static medium shot."
                      + SILENT),
    # anchored: the first take "signed" without leaving a mark. Start = key frame with a printed consent form
    # composited on the page, end = the same with Gu's pencil signature on the line (work/anchors/consent.py)
    dict(id="S32", act="不爭", kind="i2v", dur=5, seconds=5, amb="hall_warm", sfx=[(0.8, "pencil")],
         anchor=True, frame_path="work/anchors/S32_start.png",
         prompt="Close-up on an old wooden table in warm sunlight: an old man's weathered hand holding a flat red "
                "carpenter's pencil, about to sign at the bottom of a plain printed document page, a red ink pad "
                "beside it. " + LOOK,
         video_prompt="The weathered hand writes his name slowly and firmly in grey pencil on the signature line of "
                      "the printed form, from left to right, the strokes appearing on the paper as the pencil moves, "
                      "then brings the pencil back to rest at the start of the line. The printed form stays exactly "
                      "the same: no other writing appears. Static close-up." + SILENT),
    # ---------------- epilogue
    dict(id="S33", act="尾声", kind="ref", refs=["shen", "gu"], dur=6, seconds=6, amb="launch",
         label=("一年后", "ONE YEAR LATER"), sfx=[(3.2, "splash")],
         video_prompt="Dawn, golden mist on the river in " + TOWN + ". Seen from behind, " + SHEN + " and " + GU
                      + " push a finished, freshly varnished small wooden boat together down the wet granite steps; "
                      "it slides into the calm water with a gentle splash. Wide shot, static camera. " + LOOK + SILENT),
    dict(id="S34", act="尾声", kind="i2v", dur=7, seconds=6, amb="launch",
         prompt="High aerial view at golden dawn over a wide river bend in an old Jiangnan water town: renewed "
                "whitewashed houses with black-tiled roofs raised on dark stone piers along the bank, the river "
                "flowing freely beneath them, no wall, willows, soft mist on the water, and one small wooden boat "
                "with two tiny figures drifting on the calm river. Ultra-wide. " + LOOK,
         video_prompt="The camera rises slowly and steadily, the small boat drifts along the bend, mist moves over "
                      "the water, dawn light spreads across the roofs. Slow crane up, no cuts." + SILENT),
    dict(id="S35", act="尾声", kind="proc", dur=11, plate=("S34", 5.0), endcard=True, amb="launch"),
]


def main():
    t, shots, lines = 0.0, [], []
    for s in SHOTS:
        s = dict(s, t=round(t, 3), end=round(t + s["dur"], 3), no_frame=s["kind"] == "ref")
        s["mode"] = ("FL2VA" if s.get("anchor") else {"ref": "Ref2VA", "hyb": "Hybrid", "i2v": "I2VA"}.get(s["kind"]))
        s["subs"] = []
        for k, (off, spk, zh, en) in enumerate(s.pop("lines", [])):
            lid = f"{s['id']}_{k}"
            s["subs"].append(dict(id=lid, t=round(s["t"] + off, 3), off=off, speaker=spk, zh=zh, en=en))
            lines.append(dict(id=lid, speaker=spk, zh=zh))
        shots.append(s)
        t += s["dur"]
    work = os.path.join(ROOT, "work")
    os.makedirs(work, exist_ok=True)
    json.dump(dict(shots=shots, end=round(t, 3), chapter=CH22, dale=DALE, dale_end=DALE_END),
              open(os.path.join(work, "shots.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(lines, open(os.path.join(work, "lines.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_md(shots, t)
    gen = [s for s in shots if s["kind"] != "proc"]
    print(f"{len(shots)} shots, {t:.1f} s, {len(gen)} generated clips ({sum(s['seconds'] for s in gen)} s), "
          f"{sum(1 for s in shots if s['kind'] == 'i2v')} key frames, {len(lines)} voice lines")


MODE = dict(ref="Ref2VA (character refs)", hyb="Hybrid (key frame + character refs)", i2v="I2VA (key frame)",
            proc="drawn (render.py)")
WHO = dict(shen="沈知意 Shen", shen_in="沈知意 (inner voice)", gu="顾师傅 Master Gu", none="")


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def beat(s):
    if s.get("video_prompt"):
        txt = s["video_prompt"].split(" Cinematic film still")[0]
        for k, v in (("HALL", HALL), ("TOWN", TOWN), ("HOUSE", HOUSE), ("SHED", SHED)):
            txt = txt.replace(v, k.lower())
        return txt.replace(SHEN, "Shen").replace(GU, "Gu")
    if s.get("slide"):
        return "projector slide: " + s["slide"]["title"][1]
    if s.get("chat"):
        return "phone: messages from her boss"
    return "title card" if s.get("title") else "end card"


def write_md(shots, total):
    md = ["# 《不爭》 Yield · storyboard", "",
          f"Generated by `scripts/storyboard.py`. {len(shots)} shots, {mmss(total)}. 1920×1080, 2.39:1 letterbox, "
          "24 fps. Mandarin voices, Chinese and English subtitles. In the descriptions, Shen is " + SHEN + "; Gu is "
          + GU + "; hall, town, house and shed are the shared location descriptions in the script.", "",
          "| # | Time | Act | Len | Source | Beat |", "|---|---|---|---|---|---|"]
    for s in shots:
        md.append(f"| {s['id']} | {mmss(s['t'])} | {s['act']} | {s['dur']} s | {MODE[s['kind']]} | "
                  f"{beat(s)[:120]} |")
    md += ["", "## Shots", ""]
    for s in shots:
        md.append(f"### {s['id']} · {mmss(s['t'])}–{mmss(s['end'])} · {s['act']}")
        md.append("")
        md.append(f"- **Source:** {MODE[s['kind']]}" + (f", refs {', '.join(s['refs'])}" if s.get("refs") else "")
                  + (", anchored first and last frame (FL2VA)" if s.get("anchor") else "")
                  + (f", generates {s['seconds']} s" if s.get("seconds") else "")
                  + (f", background plate from {s['plate'][0]} at {s['plate'][1]} s" if s.get("plate") else ""))
        if s.get("label"):
            md.append(f"- **Station label:** {s['label'][0]} / {s['label'][1]}")
        if s.get("title"):
            md.append("- **Title:** 《不爭》 YIELD · 《道德經》第二十二章")
        if s.get("endcard"):
            md.append(f"- **End card:** {CH22['end'][0]} / *{CH22['end'][1]}* → {DALE_END[0]} / *{DALE_END[1]}*"
                      " → title")
        if s.get("prompt"):
            md.append(f"- **Key frame:** {s['prompt'].split(' Cinematic film still')[0]}")
        if s.get("video_prompt"):
            md.append(f"- **Action:** {beat(s)}")
        if s.get("slide"):
            sl = s["slide"]
            md.append(f"- **Slide:** {sl['title'][0]} / {sl['title'][1]}: "
                      + "; ".join(f"{a} **{b}** ({c})" for a, b, c in sl["bullets"]))
        if s.get("chat"):
            md.append(f"- **Phone:** chat with {s['chat']['contact']}: "
                      + " / ".join(f"{'←' if d == 'in' else '→'} {zh} (*{en}*)" for d, zh, en in s["chat"]["msgs"]))
        if s.get("marks"):
            md.append("- **Overlay:** the years 1954 / 1998 / 2020 beside the three carved flood notches")
        if s.get("card"):
            kind, zh, en = s["card"]
            md.append(f"- **{'Chapter 22 line' if kind == 'tao' else 'Carnegie epigraph'}:** {zh} / *{en}*")
        for sub in s["subs"]:
            md.append(f"- **{WHO[sub['speaker']]} @ +{sub['off']} s:** {sub['zh']} / *{sub['en']}*")
        sfx = ", ".join(f"{c} @{o}s" for o, c in s.get("sfx", []))
        md.append(f"- **Sound:** {s['amb']}" + (f"; {sfx}" if sfx else ""))
        md.append("")
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md))


if __name__ == "__main__":
    main()
