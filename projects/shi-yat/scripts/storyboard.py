"""Single source of truth for the MV storyboard.

Running this writes work/shots.json (consumed by gen_all / gen_end_frames / gen_video / render) and docs/storyboard.md.
Times are seconds on the mp3 timeline; lyric cues come from work/lyrics.lrc (published LRC, checked against the mp3
with scripts/align_check.py: no offset).
"""
import json, math, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
END = 261.6

STYLE = {
    "day": ("35mm film still shot on Kodak Portra 400, Hong Kong, warm soft natural light, creamy highlights, gentle "
            "teal shadows, fine film grain, candid and tender, slice-of-life romantic comedy, realistic, 16:9 "
            "widescreen frame."),
    "stage": ("cinematic film still, an ordinary Hong Kong place lit like an awards-ceremony stage: a warm golden "
              "theatrical spotlight from above, deep red and amber shadows around it, gold confetti and glitter "
              "drifting through the beam, soft lens flares, joyful and grand, realistic, 16:9 widescreen frame."),
    "cosmos": ("cinematic film still, dreamlike night sky, deep navy and indigo space full of countless gold stars, "
               "warm golden starlight, soft glow and gentle lens flares, magical realism, realistic people, 16:9 "
               "widescreen frame."),
}
NO_TEXT = " No subtitles, no captions, no watermark, no logos, no readable text unless described."
# Any mention of speaking makes the model add dialogue and burn in subtitles, so motion prompts stay silent.
VIDEO_TAIL = (" Cinematic, realistic, natural motion, faces and clothing stay consistent, no cuts, no scene change. "
              "Silent scene, nobody talks or sings, mouths stay closed, no dialogue, no subtitles, no on-screen text.")
# The model tends to drop theatrical lighting and turn a stage shot back into a plain room.
STAGE_TAIL = (" The golden spotlight and drifting gold confetti remain until the last frame.")

HIM, HER = "him", "her"
MEDAL = "a small homemade medal made from a bottle cap wrapped in shiny gold foil, hanging on a red ribbon"

# world: day | stage | cosmos (decides the grade).  xin: transition into this shot (cut | dissolve | flash | white).
# refs: character reference sheets in work/refs.  motion: prompt for the image-to-video model.
# anchor: generate between two pinned frames (H3 FL2VA): the key frame and an end key frame showing the action
#         completed (`end_state`), so the clip cannot drift and plays in one direction. Anchored clips are <= 5 s.
#         See docs/solutions/design-patterns/image-to-video-start-end-frame-anchoring.md.
SHOTS = [
    # ---- Intro: everyone races to be number one; he walks slowly ---------------------------------------
    dict(id="S01", t=0.0, world="day", xin="cut", refs=[],
         desc="Morning rush: a sea of commuters floods across a Causeway Bay crossing, seen from above.",
         prompt="High-angle wide shot of a busy Hong Kong pedestrian scramble crossing in Causeway Bay on a bright "
                "morning, hundreds of office workers hurrying across in every direction, red and green double-decker "
                "trams and taxis waiting, dense signboards and high-rises, long soft morning shadows.",
         motion="Crowds hurry across the crossing in fast streams; very slow drift of the camera downward."),
    dict(id="S02", t=4.5, world="day", xin="cut", refs=[HIM],
         desc="A trophy shop window crammed with cheap gold cups; in the glass, his reflection strolls past the rushing crowd.",
         prompt="A small old Hong Kong trophy shop window crammed with rows of cheap shiny gold trophies, cups and "
                "medals on red velvet shelves; in the reflection on the glass the man from the reference image strolls "
                "slowly past with his hands in his jacket pockets while blurred commuters rush by.",
         motion="Slow lateral dolly along the window; his reflection strolls calmly while the crowd blurs past."),
    dict(id="S03", t=9.0, world="day", xin="cut", refs=[HIM], anchor=True,
         desc="On a packed MTR escalator everyone runs up the left; he stands still on the right, half asleep.",
         prompt="A long steep MTR station escalator in Hong Kong at morning rush hour, commuters running up the left "
                "side in a blur, the man from the reference image standing still on the right side holding the "
                "handrail, relaxed and sleepy, seen from slightly behind and below, cool station light.",
         # v1 asked for a yawn: he gaped open-mouthed and the crowd vanished (work/test/rejected/S03_v1.mp4)
         end_state="he has ridden further up the escalator, still standing calmly on the right holding the handrail, relaxed, while commuters keep running past him up the left side",
         motion="Commuters dash past him up the left side in a motion blur; he rides calmly upward, relaxed and "
                "still; the camera rides behind him."),
    dict(id="S04", t=13.5, world="day", xin="cut", refs=[HIM],
         desc="The red minibus pulls away full; he arrives a step late, shrugs and smiles.",
         prompt="A Hong Kong street at a red public light bus stop in the morning, a full red-and-cream minibus "
                "pulling away from the kerb, the man from the reference image arriving a step too late, standing on "
                "the pavement with a relaxed shrug and an easy closed-mouth smile, seen in profile.",
         motion="The minibus pulls away; he stops, shrugs lightly and smiles to himself."),
    # ---- Verse 1: he never wanted a trophy, but he trains for her ----------------------------------------
    dict(id="S05", t=18.09, world="day", xin="cut", refs=[HIM],
         desc="被封榜首 很難負荷 — In a cha chaan teng, the wall TV shows a champion swamped by camera flashes; he eats his bun below, unbothered.",
         prompt="Inside a busy old Hong Kong cha chaan teng diner, a small television on the wall shows a sports "
                "champion on a podium swamped by camera flashes and reporters; below it the man from the reference "
                "image sits in a booth calmly eating a pineapple bun with milk tea, not looking up, seen from the "
                "side, green tiles, warm light.",
         motion="Camera flashes flicker on the TV screen; he takes a calm bite of his bun; slow push-in."),
    dict(id="S06", t=21.58, world="day", xin="cut", refs=[HIM],
         desc="人人想擊倒 怎會好過 — Kids shove each other off the top of a playground slide to be king; he walks past with groceries.",
         prompt="A small Hong Kong housing-estate playground in afternoon sun, a group of children jostling and "
                "pushing each other to stand on top of the playground slide, one wearing a paper crown; in the "
                "foreground the man from the reference image walks past carrying a plastic bag of groceries, glancing "
                "at them with amusement, seen from the side.",
         motion="The children push and tumble down the slide playfully; he walks past slowly, amused."),
    dict(id="S07", t=24.57, world="day", xin="dissolve", refs=[HIM],
         desc="平淡夠了 從未要 冠軍的什麼 — On the Star Ferry he leans back on the wooden bench with a milk tea, perfectly content.",
         prompt="On the lower deck of the old green-and-white Star Ferry crossing Victoria Harbour on a sunny "
                "afternoon, the man from the reference image leans back on the wooden reversible bench with a "
                "takeaway milk tea, eyes half closed, content, sunlight and water reflections dancing on him, the "
                "harbour skyline behind, seen from the side.",
         motion="Gentle rocking of the ferry; water reflections ripple over him; he sips and relaxes; slow push."),
    dict(id="S08", t=31.45, world="day", xin="cut", refs=[HER],
         desc="你值得擁有 最浪漫那個 — She appears at the ferry rail: wind in her bob, mustard cardigan glowing in the sun.",
         prompt="The woman from the reference image stands at the rail of the Star Ferry, seen from the side in "
                "three-quarter profile, the harbour wind lifting her short bob, her mustard-yellow cardigan glowing in "
                "the golden afternoon sun, a soft closed-mouth smile, the blue harbour and skyline softly blurred.",
         motion="Wind lifts her hair; she tucks a strand behind her ear and smiles at the water; slow orbit."),
    dict(id="S09", t=34.9, world="day", xin="cut", refs=[HIM],
         desc="才學做達人 — Night, a tiny kitchen: a cooking video on his phone, smoke rising from a burnt omelette.",
         prompt="A tiny cramped Hong Kong flat kitchen at night, the man from the reference image holding a frying "
                "pan with a burnt black omelette, smoke curling up, a phone propped against the wall playing a "
                "cooking video, his face lit from the side, comic dismay with lips pressed together.",
         motion="Smoke curls up from the pan; he waves the smoke away and stares at the burnt egg."),
    dict(id="S10", t=37.59, world="day", xin="cut", refs=[HIM], anchor=True,
         desc="唯求沒有辜負你 陪伴我 — Another try: he slides a perfect golden omelette onto a plate, quietly proud.",
         prompt="The same tiny Hong Kong flat kitchen at night, the man from the reference image tilting a frying pan "
                "over a white plate, a smooth golden omelette starting to slide out of the pan, his face lit from the "
                "side, focused, lips pressed together.",
         end_state="the perfect golden omelette lies on the white plate and he holds up the empty pan with a small, proud, closed-mouth smile",
         motion="He tilts the pan and the golden omelette slides neatly onto the plate; he smiles, proud."),
    dict(id="S11", t=40.23, world="day", xin="cut", refs=[HIM, HER],
         desc="天天當你 孩子般去呵 — At a windy bus stop he drapes his navy jacket over her shoulders and hands her a hot milk tea.",
         prompt="A Hong Kong bus stop on a cool windy evening, the man from the first reference image drapes his navy "
                "jacket over the shoulders of the woman from the second reference image and hands her a paper cup of "
                "hot milk tea, she looks up at him with a surprised, delighted smile, seen from the side, warm street "
                "lights.",
         motion="He settles the jacket on her shoulders; she takes the warm cup in both hands and smiles."),
    dict(id="S12", t=44.84, world="day", xin="cut", refs=[],
         desc="世界縱化作漩渦 — Typhoon wind: umbrellas flip inside out, leaves and paper swirl down a narrow street.",
         # v1 put a strange couple at the centre of the frame; the street must be empty
         prompt="A deserted narrow Hong Kong street during a typhoon with no people at all, fierce wind and slanting "
                "rain, abandoned umbrellas flipped inside out tumbling along the road, leaves, plastic bags and paper "
                "swirling in a spiral through the air, shop shutters rattling, neon signs swinging, dramatic "
                "grey-green storm light.",
         motion="The wind swirls leaves and rain in a spiral vortex down the empty street; abandoned umbrellas "
                "tumble past; no people appear."),
    dict(id="S13", t=48.06, world="day", xin="cut", refs=[HIM, HER],
         desc="有我照顧你 — He holds a big umbrella over her through the storm; she stays dry, he is soaked.",
         prompt="Wide shot from behind: the man from the first reference image holds a large umbrella tilted entirely "
                "over the woman from the second reference image as they walk together down a stormy Hong Kong street, "
                "she is dry in her mustard cardigan, his shoulder and back completely soaked, wind and rain swirling "
                "around them.",
         motion="They walk away from camera through the storm; he keeps the umbrella tilted over her; rain lashes."),
    dict(id="S14", t=53.0, world="day", xin="dissolve", refs=[HIM, HER], anchor=True,
         desc="風輕浪細 瀟洒走過 — They step out of the storm into calm golden light; puddles mirror the clearing sky.",
         prompt="The same Hong Kong street seen from behind the couple: the man from the first reference image and the "
                "woman from the second reference image walk under one umbrella, the storm clouds above them beginning "
                "to break, the first rays of golden sunlight reaching the wet street ahead.",
         end_state="the storm has cleared into calm golden evening light, he has lowered and closed the umbrella, and they stroll on side by side with the wet street and puddles mirroring a glowing sky",
         motion="The clouds part and golden light floods the street; he lowers the umbrella; they stroll on."),
    # ---- Chorus 1: the first ceremony ---------------------------------------------------------------------
    dict(id="S15", t=58.29, world="stage", xin="flash", refs=[HIM, HER], anchor=True,
         desc="說到最愛你 請頒個世一給我 — In the cha chaan teng she hangs a gold-foil bottle-cap medal on him; the diner lights up like a stage.",
         prompt=f"Inside an old Hong Kong cha chaan teng diner at night, the woman from the second reference image "
                f"stands at the booth holding up {MEDAL} with both hands, about to hang it around the neck of the man "
                f"from the first reference image, who sits looking up at her shyly, seen from the side, a golden "
                f"spotlight falling on them.",
         end_state=f"{MEDAL} now hangs around his neck, he looks down at it with a shy proud smile, she claps with delight, and more gold confetti falls through the spotlight",
         motion="She hangs the gold medal around his neck; he looks down at it shyly; confetti falls."),
    dict(id="S16", t=63.38, world="day", xin="cut", refs=[],
         desc="即使爸媽教我 謙虛些不會錯 — His parents at the dinner table, arms folded, shake their heads at him.",
         prompt="A modest Hong Kong family dining table at home at night under a warm hanging lamp, a middle-aged "
                "father with glasses and a newspaper and a middle-aged mother in a floral blouse sit side by side, "
                "both with arms folded, gently shaking their heads with closed-mouth disapproving smiles, looking "
                "toward camera, plates of home cooking.",
         motion="Both parents slowly shake their heads in unison, arms folded; the lamp sways slightly."),
    dict(id="S17", t=67.0, world="stage", xin="flash", refs=[HIM, HER],
         desc="愛你 非要第一 不可 — In the back alley he stands on a podium of stacked milk crates, gold confetti raining; she cheers.",
         prompt=f"A narrow Hong Kong back alley at night behind the diner, the man from the first reference image "
                f"stands on top of three stacked plastic milk crates like a winners' podium, {MEDAL} on his chest, arms "
                f"raised; the woman from the second reference image cheers below, golden spotlight from above, gold "
                f"confetti raining down, seen from a low angle.",
         motion="He raises both fists on the crate podium; gold confetti rains through the spotlight; slow push."),
    dict(id="S18", t=71.86, world="stage", xin="cut", refs=[HER],
         desc="高手全都輸給我 — Three slick rivals with giant bouquets wilt as she walks past them, holding a small bag of egg tarts.",
         prompt="Outside a Hong Kong tenement building entrance at night lit like a stage, three slick young men in "
                "sharp suits hold enormous bouquets of roses toward the woman from the reference image, who walks "
                "past them without a glance, holding a small paper bag of egg tarts, a spotlight following her, the "
                "rivals' faces falling, gold confetti.",
         motion="She walks past the rivals; their huge bouquets slowly droop; the spotlight follows her."),
    dict(id="S19", t=76.74, world="day", xin="cut", refs=[HIM, HER],
         desc="找好知己有我 找好歸宿有我 — On a tenement rooftop among laundry lines, they share one pair of earphones at sunset.",
         prompt="A Hong Kong tenement rooftop at golden sunset, laundry hanging on lines, water tanks, the dense "
                "skyline beyond; the man from the first reference image and the woman from the second reference image "
                "sit side by side on a low ledge sharing a pair of wired earphones, one bud each, heads tilted "
                "together, seen from behind at three-quarter angle.",
         motion="Laundry sways in the breeze; they sway gently to the music, shoulders touching."),
    dict(id="S20", t=80.59, world="day", xin="cut", refs=[HIM, HER],
         desc="平時害羞的我 — He hides his blushing face behind a diner menu; she leans in, grinning.",
         prompt="Inside a cha chaan teng booth, the man from the first reference image hides the lower half of his "
                "blushing face behind a laminated menu, only his embarrassed eyes visible; across the table the woman "
                "from the second reference image leans in on her elbows with a teasing closed-mouth grin, seen from "
                "the side.",
         motion="He slowly raises the menu higher to hide; she leans closer, teasing, eyes sparkling."),
    dict(id="S21", t=84.19, world="day", xin="cut", refs=[HIM, HER], anchor=True,
         desc="求第一因想你 安心倚靠我 — On the late MTR she dozes onto his shoulder; he sits up straight and doesn't dare move.",
         prompt="Inside a quiet MTR train carriage late at night, the man from the first reference image and the "
                "woman from the second reference image sit side by side on the steel bench, she is drowsy with her "
                "eyes closing, starting to tilt toward him, he sits stiffly upright, seen from the side.",
         end_state="she is asleep with her head resting on his shoulder, and he sits perfectly straight and still with a tiny proud smile, the city lights streaking past the window",
         motion="She slowly drifts asleep onto his shoulder; he freezes, upright and careful, then smiles."),
    dict(id="S22", t=89.23, world="day", xin="cut", refs=[HIM],
         desc="變更好的我 — Dawn: he jogs along the harbourfront promenade, the sun rising behind the skyline.",
         prompt="The man from the reference image in a grey hoodie jogging along the Hong Kong harbourfront promenade "
                "at dawn, seen from the side, the sun rising behind the Kowloon skyline across the water, pink and "
                "gold sky, his breath visible.",
         motion="He jogs steadily along the promenade; the camera tracks alongside; the sun rises behind him."),
    dict(id="S23", t=92.6, world="day", xin="cut", refs=[HIM], anchor=True,
         desc="For you — He hauls her heavy shopping bags up the steep stairs of a tong lau.",
         prompt="The narrow steep stairwell of an old Hong Kong tong lau tenement, the man from the reference image "
                "climbing up carrying four heavy shopping bags and a bag of rice, seen from above, determined, "
                "afternoon light through a small window.",
         # v1 pushed in until a printed rice sack filled the frame (work/test/rejected/S23_v1.mp4)
         end_state="he has climbed three steps higher toward the camera, still carrying all the heavy bags, determined, the whole stairwell still visible around him",
         motion="He climbs the stairs step by step toward the camera, carrying the heavy bags; static camera "
                "looking down the stairwell."),
    dict(id="S24", t=95.86, world="day", xin="cut", refs=[HIM],
         desc="For you — Night rain: he waits outside her office tower with a takeaway dinner bag, under the canopy edge.",
         prompt="Night outside a Hong Kong office tower in light rain, the man from the reference image stands by the "
                "entrance under the edge of a canopy holding a takeaway dinner bag, looking up at the lit windows, "
                "rain glittering in the street light, reflections on the wet pavement, seen from behind at "
                "three-quarter angle.",
         motion="Rain glitters through the street light; he shifts on his feet and keeps looking up, patient."),
    dict(id="S25", t=99.39, world="day", xin="cut", refs=[HIM, HER],
         desc="For you — On the minibus he gives her the window seat; sunlight flickers over her sleeping face.",
         prompt="Inside a Hong Kong red minibus in the late afternoon, the woman from the second reference image dozes "
                "in the window seat with her head against the glass, the man from the first reference image beside "
                "her holding his hand up to shade her eyes from the sun, flickering sunlight through the window, seen "
                "from the side.",
         motion="Sunlight flickers through the window; he keeps his hand up to shade her face as the bus rolls."),
    # ---- Verse 2 (Kiri T): her doubt -----------------------------------------------------------------------
    dict(id="S26", t=105.57, world="day", xin="dissolve", refs=[HER],
         desc="唯求和情人 月下互訴 最純靈魂 — Her side: on her small balcony under a full moon, she looks down at the street.",
         prompt="Night, the woman from the reference image leans on the railing of a tiny Hong Kong apartment balcony "
                "among potted plants, a large full moon above the dense tower blocks, she looks down thoughtfully at "
                "the street below, seen from behind at three-quarter angle, cool moonlight and warm window light.",
         motion="Her hair moves in the night breeze; she rests her chin on her folded arms; slow pull-back."),
    dict(id="S27", t=108.69, world="stage", xin="flash", refs=[HER],
         desc="然而流行名詞 亂用就會 有形無神 — A neon street where every sign is a gold trophy; she walks through it, unimpressed.",
         prompt="A dense Hong Kong neon street at night where every hanging neon sign is shaped like a glowing gold "
                "trophy, a gold star or a big number 1, gaudy and repeated over and over; the woman from the reference "
                "image walks through the middle of the street with her hands in her cardigan pockets, unimpressed, "
                "seen from behind.",
         motion="The trophy-shaped neon signs blink and buzz; she walks on slowly, unimpressed; slow tracking."),
    dict(id="S28", t=111.84, world="stage", xin="cut", refs=[HER],
         desc="這演講裏 用「世一」很加分 — A smooth guy toasts with a trophy at a banquet; everyone claps; she sits arms folded.",
         prompt="A loud Hong Kong wedding-banquet hall with round tables and red chandeliers, a smooth young man in a "
                "shiny suit standing on a small stage raising a big gold trophy as a toast, the guests applauding; in "
                "the foreground the woman from the reference image sits with her arms folded and one eyebrow raised, "
                "seen from the side.",
         motion="The guests applaud; the man lifts the trophy higher; she stays still, arms folded, unimpressed."),
    dict(id="S29", t=114.8, world="day", xin="cut", refs=[HER],
         desc="但講真 只想你有份 專一的心 — At the Mong Kok goldfish market she holds up a bag with one single goldfish against the light.",
         prompt="Goldfish Market street in Mong Kok, Hong Kong, walls of plastic bags with fish hanging in rows; the "
                "woman from the reference image holds up one water-filled plastic bag containing a single orange "
                "goldfish against the light, looking at it tenderly, seen in three-quarter profile, glowing aquarium "
                "light.",
         motion="The single goldfish swims in slow circles in the bag; she watches it with a soft smile."),
    dict(id="S30", t=118.51, world="day", xin="cut", refs=[HIM, HER],
         desc="空口講 這位高手 甜蜜到不行 — He proudly presents an absurd tower of desserts; she pokes it with a spoon, sceptical.",
         prompt="Inside a Hong Kong dessert shop, the man from the first reference image proudly presents an absurdly "
                "tall dessert tower piled with whipped cream, mango, sago and wafers on the table; the woman from the "
                "second reference image pokes it with a spoon, one eyebrow raised in sceptical amusement, seen from "
                "the side.",
         motion="The tall dessert tower wobbles as she pokes it; he grins proudly; she tilts her head, doubtful."),
    dict(id="S31", t=122.09, world="day", xin="cut", refs=[HIM, HER],
         desc="擔心 一要做 事實上你不行 — The test: he struggles with a flat-pack wardrobe, screws everywhere; she watches from the doorway.",
         prompt="A small Hong Kong flat, the man from the first reference image sits on the floor surrounded by panels "
                "and screws of a half-assembled flat-pack wardrobe, holding a screwdriver and a crumpled instruction "
                "sheet, puzzled; the woman from the second reference image watches from the doorway with folded arms "
                "and a knowing smile, seen from the side.",
         motion="He turns the instruction sheet upside down, puzzled; a panel slowly tips over; she suppresses a laugh."),
    dict(id="S32", t=125.21, world="day", xin="dissolve", refs=[HER, HIM],
         desc="跟風 因此跟我 大說「世一」嗎 — Inside the diner by a rain-streaked window, chin on hand, she watches the street.",
         prompt="Night, inside a cha chaan teng beside a large window streaked with rain, the woman from the reference "
                "image sits with her chin resting on her hand, looking out at the street, seen from behind over her "
                "shoulder; outside, through the wet glass, the man from the second reference image in his navy jacket "
                "stands still under a street lamp without an umbrella in the rain, holding a single sunflower, "
                "looking toward the window.",
         # v1 put a stranger with a backpack outside; it must be him, waiting
         motion="Raindrops run down the glass; she watches the figure outside, still and thoughtful."),
    dict(id="S33", t=128.12, world="day", xin="cut", refs=[HIM],
         desc="I wish you really mean it — Outside under the street lamp, he waits in the rain, soaked, holding a single sunflower.",
         prompt="Night, a Hong Kong street in steady rain, the man from the reference image stands soaked under a "
                "street lamp holding a single sunflower, hair dripping, looking up at a lit diner window, seen from "
                "the side, rain streaks glowing in the lamp light, neon reflections on the wet road.",
         motion="Rain pours down through the lamp light; he stays, holding the sunflower, patient."),
    dict(id="S34", t=131.5, world="day", xin="cut", refs=[HIM, HER], anchor=True,
         desc="其實我 好想信吧 — She steps out and raises her umbrella over him; she can't help smiling.",
         prompt="Night, rainy Hong Kong street under a street lamp, the woman from the second reference image steps "
                "out of the diner door toward the soaked man from the first reference image, opening a transparent "
                "umbrella, he holds a single sunflower, both seen from the side, neon reflections.",
         end_state="she now holds the transparent umbrella over both of them, standing close, and she lets out a soft closed-mouth smile as he holds out the sunflower to her",
         motion="She steps over and lifts the umbrella over him; he offers the sunflower; she smiles."),
    dict(id="S35", t=137.33, world="day", xin="cut", refs=[HIM, HER],
         desc="來日請 兌現目前 這肉麻說話 — She bites the foil medal like an Olympic champion testing the gold; he laughs.",
         prompt=f"Under a transparent umbrella in the rain at night, the woman from the second reference image holds up "
                f"{MEDAL} that hangs around the neck of the man from the first reference image and pretends to bite it "
                f"like an Olympic champion testing real gold, eyes narrowed playfully; he laughs silently, seen from "
                f"the side, neon reflections.",
         motion="She playfully bites the foil medal to test it; he laughs silently; rain glitters around them."),
    dict(id="S36", t=141.7, world="day", xin="cut", refs=[HIM, HER],
         desc="Oh yeah — Wide: the two walk away under one umbrella down a neon street that shines in the puddles.",
         prompt="Wide shot from behind: the man from the first reference image and the woman from the second reference "
                "image walk away together under one transparent umbrella down a Hong Kong street at night, colourful "
                "neon signs reflected in the puddles, the rain easing.",
         motion="They walk away down the glowing street under the umbrella; neon shimmers in the puddles."),
    # ---- Chorus 2: proof over time -------------------------------------------------------------------------
    dict(id="S37", t=146.16, world="stage", xin="flash", refs=[HIM, HER],
         desc="哪個最愛你 請頒個世一給我 — A night wet market turned awards stage: stall lamps become spotlights, aunties applaud.",
         prompt=f"A Hong Kong wet market at night transformed into an awards stage, the red stall lamps glowing like "
                f"spotlights, fishmongers and aunties in aprons applauding, gold confetti falling; in the middle of the "
                f"aisle the man from the first reference image with {MEDAL} stands beside the woman from the second "
                f"reference image, who raises his hand like a champion, seen from the side.",
         motion="She raises his arm like a champion; the stall-keepers applaud; gold confetti falls."),
    dict(id="S38", t=151.0, world="day", xin="cut", refs=[HER],
         desc="即使爸媽教我 謙虛些不會錯 — Dim sum with his parents: his mother puts food in her bowl; his father gives a reluctant thumbs-up.",
         prompt="A busy Hong Kong dim sum restaurant with bamboo steamers on a round table, the same middle-aged father "
                "with glasses and middle-aged mother in a floral blouse sit with the woman from the reference image; "
                "the mother places a har gow into the young woman's bowl with chopsticks, the father gives a "
                "reluctant thumbs-up, everyone smiling with closed mouths, warm chandelier light.",
         motion="The mother places the dumpling in her bowl; the father raises a reluctant thumbs-up; steam rises."),
    dict(id="S39", t=154.82, world="day", xin="cut", refs=[HIM, HER], anchor=True,
         desc="愛你 非要第一 不可 — Sunrise on Lion Rock: he carries her piggyback up the last steps of the trail.",
         prompt="Sunrise on the hiking trail near the top of Lion Rock, Hong Kong, the man from the first reference "
                "image carries the woman from the second reference image piggyback up the last rocky steps, she "
                "laughs with her arms around his shoulders, the city and harbour far below in golden morning mist, "
                "seen from the side.",
         # v1 walked them out of frame after 3 s (work/test/rejected/S39_v1.mp4)
         end_state="he has reached the flat rocky summit and stands upright in the centre of the frame with her still on his back, his hands still holding her legs, she raises one arm toward the sunrise over the city below, both smiling",
         motion="He carries her up the last steps onto the summit and stands tall in the centre of the frame; the "
                "golden sun rises over the city below; the camera stays still."),
    dict(id="S40", t=159.63, world="stage", xin="flash", refs=[HIM, HER],
         desc="高手全都輸給我 — At a night carnival ring-toss he wins the giant teddy bear while the other players groan.",
         prompt="A Hong Kong harbourfront night carnival game booth with strings of bulbs, the man from the first "
                "reference image has just won the giant teddy bear at ring toss and hands it to the woman from the "
                "second reference image, other players beside them throwing up their hands in defeat, a golden "
                "spotlight, confetti, seen from the side.",
         motion="He hands her the giant teddy bear; the losing players slump; confetti drifts down."),
    dict(id="S41", t=164.65, world="day", xin="cut", refs=[HIM, HER],
         desc="找好知己有我 找好歸宿有我 — They paint the walls of their tiny new flat; a stripe of paint on her nose.",
         prompt="A tiny empty Hong Kong flat in bright morning sun, newspaper on the floor, the man from the first "
                "reference image and the woman from the second reference image in old T-shirts paint a wall a soft "
                "cream colour with rollers, she has a stripe of paint on her nose and laughs, seen from the side.",
         motion="They roll paint onto the wall; he dabs paint on her nose; she laughs."),
    dict(id="S42", t=168.32, world="day", xin="cut", refs=[HIM],
         desc="平時害羞的我 — In the bathroom mirror he practises holding up the gold medal, shy, then grins.",
         prompt=f"A tiny Hong Kong flat bathroom with white tiles, the man from the reference image seen from behind "
                f"over his shoulder holds up {MEDAL} to his chest in front of the mirror, his reflection blushing with "
                f"a shy closed-mouth grin, soft morning light.",
         motion="He straightens the medal on his chest, glances away shyly, then grins at his reflection."),
    dict(id="S43", t=172.16, world="day", xin="cut", refs=[HIM, HER], anchor=True,
         desc="求第一因想你 安心倚靠我 — On the top deck of a tram at dusk she leans her head on his shoulder.",
         prompt="The open front window of the upper deck of a Hong Kong ding ding tram at dusk, the man from the first "
                "reference image and the woman from the second reference image sit side by side on the wooden bench "
                "seen from behind, neon signs and the street sliding past ahead, she is starting to lean toward him.",
         end_state="her head now rests on his shoulder and his head tilts gently against hers, the neon street glowing ahead",
         motion="She leans her head onto his shoulder; he tilts his head against hers; the tram rolls on."),
    dict(id="S44", t=177.1, world="stage", xin="flash", refs=[HIM],
         desc="I'll give you my all — Spotlight in the diner: he spreads his arms as a burst of gold confetti fills the air.",
         prompt=f"Inside the old cha chaan teng at night, transformed into a stage, the man from the reference image "
                f"stands in the aisle with {MEDAL}, arms spread wide, head tilted back, a golden spotlight on him and a "
                f"big burst of gold confetti filling the air, seen from a low angle in three-quarter view.",
         motion="He spreads his arms wide as a burst of gold confetti explodes around him; slow push-in."),
    # ---- Bridge: the lazy guy finds his fighting spirit -----------------------------------------------------
    dict(id="S45", t=180.09, world="day", xin="cut", refs=[HIM],
         desc="其餘競賽 無心競逐王座 — On the rooftop in a folding chair with sunglasses and milk tea, he waves lazily at a marathon below.",
         prompt="A Hong Kong tenement rooftop on a sunny day, the man from the reference image lounges in a cheap "
                "folding beach chair wearing sunglasses and holding a milk tea, lazily waving one hand down toward a "
                "marathon race streaming along the street far below, seen from behind at three-quarter angle.",
         motion="The marathon runners stream along the street below; he waves lazily and sips his drink."),
    dict(id="S46", t=186.65, world="day", xin="cut", refs=[HIM],
         desc="我性格注重養生 — Dawn tai chi with the elderly in the park; he moves in slow motion, half asleep.",
         prompt="A Hong Kong park at dawn, a row of elderly people in loose clothes practising tai chi in unison under "
                "banyan trees, among them the man from the reference image copying their slow movements with sleepy "
                "half-closed eyes, seen from the side, soft morning haze.",
         motion="Everyone moves slowly through the tai chi form; he follows half asleep, a beat behind."),
    dict(id="S47", t=193.18, world="stage", xin="cut", refs=[HIM, HER],
         desc="唯一你可以 激起我 鬥心 — Night rooftop: she points up at a huge full moon; he rips off his jacket, fired up.",
         prompt="A Hong Kong tenement rooftop at night under a huge glowing full moon, the woman from the second "
                "reference image points up at the moon with a playful challenging look, the man from the first "
                "reference image beside her pulls off his navy jacket with sudden determination, a golden spotlight on "
                "them, seen from the side.",
         motion="She points at the moon; he tosses his jacket aside, fired up; the moonlight brightens."),
    dict(id="S48", t=195.89, world="cosmos", xin="white", refs=[HIM], anchor=True,
         desc="才扶搖直上月球上 — Gold podium steps rise from the rooftop into the sky; he climbs toward a giant moon.",
         prompt="Night: a staircase of glowing golden winners'-podium steps rises from a Hong Kong tenement rooftop "
                "into the starry sky toward an enormous full moon, the man from the reference image in a white "
                "T-shirt climbs the first steps, seen from behind, the city lights far below.",
         end_state="he has climbed high up the golden steps, a small figure from behind high above the clouds, the enormous moon now very close above him, the city a tiny glow far below",
         motion="He climbs the glowing golden steps up into the stars toward the giant moon; camera rises with him."),
    dict(id="S49", t=201.3, world="cosmos", xin="dissolve", refs=[HIM],
         desc="唱情歌 — He sits on the edge of the moon with an acoustic guitar, the blue Earth rising before him.",
         prompt="On the grey surface of the moon, the man from the reference image in a white T-shirt sits on a crater "
                "rim seen from behind, playing an acoustic guitar, the beautiful blue Earth hanging in the black sky "
                "in front of him, gold stars all around.",
         motion="He strums the guitar slowly; the blue Earth glows ahead; stars twinkle; slow push-in from behind."),
    # ---- Final chorus: Universe No.1 ------------------------------------------------------------------------
    dict(id="S50", t=206.85, world="cosmos", xin="cut", refs=[],
         desc="世界太細了 請頒個宇一給我 — Extreme wide: Earth small as a marble; the stars gather into a vast golden audience ring.",
         prompt="Extreme wide shot of space: the Earth small as a blue marble, a tiny figure standing on the moon, and "
                "around them thousands of gold stars gathering into a vast glowing ring like the seats of a grand "
                "cosmic auditorium, gold nebula light.",
         motion="The stars swirl slowly into the great golden ring; very slow pull-back."),
    dict(id="S51", t=212.14, world="cosmos", xin="cut", refs=[HIM], anchor=True,
         desc="因天公偏愛我 找一粒星照我 — A single star descends and becomes his spotlight.",
         prompt="On the moon surface at night, the man from the reference image in a white T-shirt stands looking up, "
                "seen from the side, a single bright golden star high above him starting to descend toward him, "
                "the blue Earth on the horizon.",
         end_state="the star now hovers just above him and pours a column of warm golden spotlight down over him, gold sparkles drifting in the beam, his face lit gold and smiling",
         motion="A bright star descends from the sky and becomes a golden spotlight shining down on him."),
    dict(id="S52", t=215.84, world="cosmos", xin="white", refs=[HIM, HER],
         desc="賜我 一世幸福 花火 — Back on Earth: harbour fireworks bloom over the couple's silhouettes on the rooftop.",
         prompt="Night, a Hong Kong rooftop above Victoria Harbour, the silhouettes of the man from the first reference "
                "image and the woman from the second reference image seen from behind, standing close together, huge "
                "golden fireworks blooming over the harbour and skyline, gold sparks reflected on the water.",
         motion="Golden fireworks burst and bloom over the harbour; they lean together; sparks drift down."),
    dict(id="S53", t=219.8, world="cosmos", xin="cut", refs=[],
         desc="花火 — Close: a giant gold firework opens like a medal, sparks falling like confetti.",
         prompt="Close view of an enormous golden firework bursting in the night sky over Hong Kong, its sparks "
                "opening into the shape of a round medal with a ribbon-like trail, golden glitter falling slowly like "
                "confetti, deep navy sky.",
         motion="The golden firework blooms open and its sparks fall slowly like confetti."),
    dict(id="S54", t=223.84, world="stage", xin="flash", refs=[HIM, HER],
         desc="個個也愛你 可惜 誰都輸給我 — On the harbourfront the rivals and champions with trophies line the way and applaud as the couple walks past.",
         prompt=f"The Hong Kong harbourfront promenade at night turned into a red carpet, a crowd of well-dressed men "
                f"holding gold trophies and big bouquets line both sides and applaud, the man from the first reference "
                f"image with {MEDAL} and the woman from the second reference image walk arm in arm down the middle, "
                f"seen from behind, golden spotlights and confetti, fireworks over the harbour.",
         motion="The couple walks down the promenade as the crowd applauds; confetti and fireworks."),
    dict(id="S55", t=228.94, world="cosmos", xin="cut", refs=[HIM, HER],
         desc="很感激這個你 只喜歡這個我 — Close side profile: foreheads touching, eyes closed, gold sparks drifting.",
         prompt="Close-up in side profile of the man from the first reference image and the woman from the second "
                "reference image, foreheads gently touching, both eyes closed and smiling softly with closed mouths, "
                "golden firework sparks drifting behind them, warm gold light on their faces, deep navy night.",
         motion="They rest their foreheads together, eyes closed; gold sparks drift slowly behind them."),
    dict(id="S56", t=232.48, world="cosmos", xin="cut", refs=[HIM],
         desc="明明極黑 的我 — He stands as a pitch-black silhouette against the stars.",
         prompt="Full-body shot of a man standing on a rooftop at night as a completely black silhouette, no detail "
                "visible, against a vast deep-navy sky full of gold stars, the outline matching the man from the "
                "reference image, messy hair, hands at his sides.",
         motion="Stars twinkle around the still black silhouette; very slow push-in."),
    dict(id="S57", t=236.34, world="cosmos", xin="cut", refs=[HIM, HER], anchor=True,
         desc="能鍍金只因你 偏偏選中我 — She touches his chest; gold spreads through his dark silhouette until he shines.",
         prompt="Night rooftop under a starry sky: the man from the first reference image stands as a dark, almost "
                "black silhouette, and the woman from the second reference image, lit warmly, places her palm gently "
                "on his chest, a small glow of gold light beginning to spread from under her hand, seen from the side.",
         end_state="warm gold light has spread through his whole figure so he glows softly like a gilded statue while still clearly himself, she smiles up at him with her hand on his chest, gold sparks around them",
         motion="Gold light spreads from her hand across his whole dark figure until he glows like gold."),
    dict(id="S58", t=241.11, world="stage", xin="flash", refs=[HIM, HER],
         desc="這世一的我 — Rooftop, golden spotlight: the foil medal glints on his chest; she laughs and hugs his arm.",
         prompt=f"A Hong Kong tenement rooftop at night with the harbour skyline behind, a warm golden spotlight on the "
                f"man from the first reference image with {MEDAL} glinting on his chest, the woman from the second "
                f"reference image laughing and hugging his arm, gold confetti, seen from the side.",
         motion="The foil medal glints in the spotlight; she hugs his arm; confetti drifts down."),
    # ---- Outro: For you ------------------------------------------------------------------------------------
    dict(id="S59", t=244.67, world="day", xin="dissolve", refs=[],
         desc="For you — The gold-foil bottle-cap medal rests on the rooftop ledge, catching the first light of morning.",
         prompt=f"Close-up of {MEDAL}, resting on a weathered concrete rooftop ledge at sunrise, it catches the warm "
                f"first light and glints, the Hong Kong harbour softly blurred behind.",
         motion="The foil medal glints as the morning light grows; slow rack focus."),
    dict(id="S60", t=247.82, world="day", xin="cut", refs=[HIM, HER],
         desc="For you — The morning rush again; this time the two of them stroll slowly hand in hand through it.",
         prompt="Wide shot from behind: the busy Causeway Bay scramble crossing on a bright morning, commuters "
                "rushing past in every direction, and in the middle the man from the first reference image and the "
                "woman from the second reference image stroll slowly side by side, holding hands, unhurried.",
         motion="The crowd rushes past them in a blur; the two stroll slowly across, hand in hand."),
    dict(id="S61", t=251.32, world="day", xin="dissolve", refs=[HIM, HER], anchor=True,
         desc="For you — On the Star Ferry deck, sunlit, they sit side by side as the harbour opens up ahead. End title.",
         prompt="Wide shot from behind: on the Star Ferry deck in warm golden late-afternoon light, the man from the "
                "first reference image and the woman from the second reference image sit side by side on the wooden "
                "bench, her head with her smooth straight black chin-length bob resting on his shoulder, the harbour "
                "and skyline opening up ahead, gulls in the sky.",
         # v1 turned her smooth bob into curly hair within a second (work/test/rejected/S61_v1.mp4)
         end_state="the ferry has glided further across the harbour so the skyline is a little closer and the sun a little lower, gulls drift past, and she still rests her head with her smooth straight black bob on his shoulder",
         motion="The ferry glides across the sparkling harbour; she rests on his shoulder, her smooth straight bob "
                "unchanged; gulls drift past."),
]

EN = {
    "被封榜首 很難負荷": "Crowned number one — that's a heavy load to carry",
    "人人想擊倒 怎會好過": "Everyone wants to knock you down — how could that be easy?",
    "平淡夠了 從未要 冠軍的什麼": "A plain life is enough; I never wanted any championship",
    "你值得擁有 最浪漫那個": "But you deserve the most romantic one",
    "才學做達人 唯求沒有辜負你 陪伴我": "So I learned to be good at things, so I'd never let you down for staying by me",
    "天天當你 孩子般去呵": "Every day I'll pamper you like a child",
    "世界縱化作漩渦": "Even if the world turns into a whirlpool",
    "有我照顧你 風輕浪細 瀟洒走過": "I'll take care of you — through gentle wind and calm waves we'll stroll on",
    "說到最愛你 請頒個世一給我": "When it comes to loving you most, give me the World No.1",
    "即使爸媽教我 謙虛些不會錯": "Even though my parents taught me a little modesty never hurts",
    "愛你 非要第一 不可": "Loving you, I simply have to be number one",
    "愛你 非要第一 不可 Yeah": "Loving you, I simply have to be number one",
    "Yeah": "",
    "我愛你愛到 高手全都輸給我": "I love you so much that every pro loses to me",
    "找好知己有我 找好歸宿有我": "Looking for a soulmate? There's me. Looking for a home? There's me",
    "平時害羞的我": "Me, usually so shy",
    "求第一因想你 安心倚靠我": "I want first place so you can lean on me without a worry",
    "變更好的我": "A better me",
    "For you, yeah": "",
    "唯求和情人 月下互訴 最純靈魂": "All I want is to bare our purest souls to each other under the moon",
    "然而流行名詞 亂用就會 有形無神": "But buzzwords, used carelessly, have the form and none of the spirit",
    "這演講裏 用「世一」很加分": "Saying 'World No.1' in a speech scores you points",
    "但講真 只想你有份 專一的心": "But honestly, I just want you to have a faithful heart",
    "空口講 這位高手 甜蜜到不行": "Empty words — this pro is sweet beyond belief",
    "擔心 一要做 事實上你不行": "I worry that when it's time to act, you actually can't",
    "跟風 因此跟我 大說「世一」嗎": "Are you just following the trend, calling me 'World No.1'?",
    "I wish you really mean it 別教我驚詫": "I wish you really mean it — don't give me a nasty surprise",
    "其實我 好想信吧": "Truth is, I really want to believe it",
    "來日請 兌現目前 這肉麻說話 Oh yeah": "Someday, please make good on these cheesy words",
    "哪個最愛你 請頒個世一給我": "Whoever loves you most — give the World No.1 to me",
    "I'll give you my all": "",
    "引你笑乃重要事 其餘競賽 無心競逐王座": "Making you laugh is what matters; other contests — I've no heart for the throne",
    "我性格注重養生 能振奮我的事 不多": "I'm the take-it-easy type; few things get me fired up",
    "唯一你可以 激起我 鬥心": "Only you can stir up my fighting spirit",
    "才扶搖直上月球上 唱情歌": "So I soar straight up to the moon to sing you a love song",
    "世界太細了 請頒個宇一給我": "The world's too small — give me Universe No.1",
    "因天公偏愛我 找一粒星照我": "Because heaven favours me, and sent a star to shine on me",
    "賜我 一世幸福 花火": "Granting me a lifetime of happiness — fireworks",
    "個個也愛你 可惜 誰都輸給我": "Everyone loves you — too bad, they all lose to me",
    "很感激這個你 只喜歡這個我": "So grateful that you like only this me",
    "明明極黑 的我": "Me — plainly pitch-dark",
    "能鍍金只因你 偏偏選中我": "Gilded only because you, of all people, chose me",
    "這世一的我": "This World No.1 me",
}


def load_lyrics():
    lines = []
    for raw in open(os.path.join(ROOT, "work", "lyrics.lrc"), encoding="utf-8"):
        m = re.match(r"\[(\d+):(\d+\.\d+)\](.*)", raw.strip())
        if not m or not m.group(3).strip():
            continue  # the empty closing timestamp
        t = int(m.group(1)) * 60 + float(m.group(2))
        zh = m.group(3).strip()
        lines.append(dict(t=round(t, 2), zh=zh, en=EN[zh]))
    for i, l in enumerate(lines):
        nxt = lines[i + 1]["t"] if i + 1 < len(lines) else 257.0
        l["end"] = round(min(nxt - 0.15, l["t"] + 7.0), 2)
    return lines


def main():
    lyrics = load_lyrics()
    shots = []
    for i, s in enumerate(SHOTS):
        s = dict(s)
        s["end"] = SHOTS[i + 1]["t"] if i + 1 < len(SHOTS) else END
        s["dur"] = round(s["end"] - s["t"], 2)
        s["full_prompt"] = f"{s['prompt']} {STYLE[s['world']]}{NO_TEXT}"
        s["video_prompt"] = s["motion"] + VIDEO_TAIL + (STAGE_TAIL if s["world"] == "stage" else "")
        if s.get("end_state"):
            s["end_prompt"] = (f"The same shot as the first reference image a few seconds later: same camera framing, "
                               f"same people, same clothing, same place and lighting. Now {s['end_state']}. "
                               f"{STYLE[s['world']]}{NO_TEXT}")
        # short clips drift less; a little longer than the shot so transitions have handles, and the edit slows
        # (retime.py) any clip that is shorter than its shot
        s["seconds"] = max(4, min(6, math.ceil(s["dur"] + 1.0)))
        if s.get("anchor"):
            s["seconds"] = min(s["seconds"], 5)
        s["lyrics"] = [l["zh"] for l in lyrics if s["t"] - 0.3 <= l["t"] < s["end"] - 0.3]
        shots.append(s)
    os.makedirs(os.path.join(ROOT, "work"), exist_ok=True)
    json.dump(dict(shots=shots, lyrics=lyrics, end=END), open(os.path.join(ROOT, "work", "shots.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)

    world_name = {"day": "Everyday", "stage": "Ceremony", "cosmos": "Cosmos"}
    md = ["# 世一（不可一世）— Storyboard", "",
          f"{len(shots)} shots over {END:.0f} s. Generated by `scripts/storyboard.py`; do not edit by hand.", "",
          "World decides the grade: **Everyday** is warm Portra film, **Ceremony** is the same place under a gold "
          "spotlight with confetti, **Cosmos** is navy night and gold starlight. `In` is the transition into the "
          "shot; `flash` is a gold flash into a ceremony moment. `A` marks shots anchored between a start and an "
          "end frame.", "",
          "| # | Time | Dur | World | In | A | Refs | Lyric | Picture |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in shots:
        mm = f"{int(s['t'] // 60)}:{s['t'] % 60:05.2f}"
        md.append(f"| {s['id']} | {mm} | {s['dur']:.1f}s | {world_name[s['world']]} | {s['xin']} | "
                  f"{'A' if s.get('anchor') else ''} | {', '.join(s['refs']) or '—'} | "
                  f"{' / '.join(s['lyrics']) or '—'} | {s['desc']} |")
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(shots)} shots, {len(lyrics)} lyric lines")


if __name__ == "__main__":
    main()
