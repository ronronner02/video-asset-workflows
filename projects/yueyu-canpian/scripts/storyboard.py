"""Single source of truth for the MV storyboard.

Running this writes work/shots.json (consumed by generate/render) and docs/storyboard.md.
Times are seconds on the mp3 timeline; lyric cues come from the published LRC.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STYLE = {
    "present": ("35mm film still, cinematography by Christopher Doyle in the style of Wong Kar-wai's "
                "Chungking Express, Hong Kong 2006, cold blue-cyan light, muted palette, quiet, lonely, "
                "shallow depth of field, Kodak film grain, slight halation, 16:9 cinematic frame."),
    "memory": ("35mm film still, cinematography by Christopher Doyle in the style of Wong Kar-wai's "
               "Chungking Express, Hong Kong mid-1990s, saturated fluorescent green and sodium-orange light, "
               "neon reflections, handheld camera, slight motion smear, heavy film grain, halation, "
               "16:9 cinematic frame."),
}
NO_TEXT = " No subtitles, no captions, no watermark, no logos, no readable foreground text."

# Character references (generated once in work/refs).
BOY, GIRL, MAN, WOMAN = "boy", "girl", "man", "woman"

# era: present | memory | reel (memory regraded as a faded midnight film) | crt
# motion: push | pull | pan_l | pan_r | rise | sink | static ; step: WKW step-printing
SHOTS = [
    # ---- Intro -------------------------------------------------------------------------------
    dict(id="S01", t=0.0, era="present", motion="push", dissolve=0, refs=[],
         desc="Dawn over a wall of dense Hong Kong housing blocks; mist, one lit window.",
         prompt="Wide shot at blue dawn of a dense wall of old Hong Kong residential tower blocks, "
                "countless small windows and air-conditioners, laundry poles, thin mist, a single window lit warm."),
    dict(id="S02", t=4.6, era="present", motion="pan_r", dissolve=1.0, refs=[],
         desc="Inside the small flat: half-packed cardboard boxes, blinds striping the dawn light, an old CRT TV on the floor.",
         prompt="Interior of a small cramped Hong Kong apartment at dawn, half-packed cardboard boxes stacked everywhere, "
                "venetian blinds casting stripes of cold light, dust floating, an old CRT television sitting on the floor, "
                "nobody in the room."),
    dict(id="S03", t=9.4, era="crt", motion="push", dissolve=0.8, refs=[], title="粵語殘片",
         desc="The CRT TV glowing with a scratched black-and-white old Cantonese film. Title card fades in.",
         prompt="Close shot of an old 1980s CRT television in a dark room, its curved screen glowing with a scratched "
                "black-and-white 1960s Cantonese melodrama film frame, scan lines, blue glow on the floorboards."),
    # ---- Verse 1 -----------------------------------------------------------------------------
    dict(id="S04", t=14.63, era="present", motion="push", dissolve=0.8, refs=[MAN],
         desc="乔迁那日打扫废物 — The man tapes up a box, sleeves pushed up, dust in the light.",
         prompt="The man from the reference image kneeling on the floor of his small apartment, sealing a cardboard "
                "moving box with packing tape, dust floating in shafts of cold morning light."),
    dict(id="S05", t=19.85, era="present", motion="pan_l", step=True, refs=[MAN],
         desc="家居仿似开战 — Wide: the flat is a war zone of junk; he stands in the middle of it.",
         prompt="Wide shot of a chaotic small Hong Kong apartment mid-move: piles of old magazines, cassette tapes, "
                "clothes, lamps, boxes everywhere like a battlefield; the man from the reference image stands in the middle, "
                "hands on hips, overwhelmed."),
    dict(id="S06", t=22.72, era="present", motion="push", refs=[BOY],
         desc="无意发现当天 — His hands pull a folded white shirt from the bottom of an old box.",
         prompt="Close-up of a man's hands pulling a folded white short-sleeve school shirt out from the bottom of an old "
                "cardboard box full of yellowed school notebooks; the same embroidered school badge as the shirt in the "
                "reference image is visible."),
    dict(id="S07", t=25.64, era="present", motion="rise", refs=[MAN, BOY],
         desc="穿返学夏季衬衣 — He holds the school shirt up against the window light.",
         prompt="The man from the first reference image holding up a small white short-sleeve secondary school summer "
                "shirt (same school badge as the second reference) against a bright window, the light shining through "
                "the thin cotton, his face half in shadow, quietly surprised."),
    dict(id="S08", t=29.96, era="present", motion="push", refs=[BOY],
         desc="奇怪却是茄汁污垢 — Macro: an old faded ketchup stain beside the embroidered badge.",
         prompt="Extreme macro close-up of white cotton school shirt fabric: an old faded reddish-brown ketchup stain right "
                "next to the small embroidered school badge on the chest pocket (same badge as reference), cotton weave "
                "texture, soft window light."),
    dict(id="S09", t=33.06, era="present", motion="pull", refs=[MAN, BOY],
         desc="渗在这衬衣布章外边 — He sits back against the boxes with the shirt in his lap; a half-smile appears.",
         prompt="The man from the first reference image sitting on the floor leaning against stacked moving boxes, the old "
                "white school shirt in his lap, a slow embarrassed half-smile spreading on his face as he remembers; "
                "a green neon glow from outside begins to tint the window."),
    dict(id="S10", t=37.04, era="memory", motion="push", refs=[BOY],
         desc="极其大意 / 为何如此 — 1990s: the boy in a tiny bathroom, nervously fixing his tie and hair before the date.",
         prompt="The schoolboy from the reference image in a tiny Hong Kong bathroom lit by a flickering green fluorescent "
                "tube, nervously combing his hair and straightening his tie in a small cracked mirror, his reflection visible."),
    dict(id="S11", t=43.31, era="memory", motion="pan_r", step=True, refs=[BOY],
         desc="想那日初次约会 — He waits outside the fast-food place at night, checking his watch; the crowd smears past.",
         prompt="Night street in Mong Kok: the schoolboy from the reference image stands still outside a brightly lit "
                "fast-food restaurant, nervously checking his wristwatch, while the crowd rushes past him in a blur of "
                "motion; neon signs overhead."),
    dict(id="S12", t=48.22, era="memory", motion="push", refs=[BOY],
         desc="心惊手震胆颤 — Close-up: his shaking hands carrying a plastic tray with burgers, drinks and ketchup sachets.",
         prompt="Close-up of a teenage boy's trembling hands in white school shirt sleeves carrying a red plastic fast-food "
                "tray with two burgers, fries, paper cups and a pile of ketchup sachets, fluorescent light."),
    dict(id="S13", t=51.01, era="memory", motion="pull", refs=[GIRL],
         desc="忙里泄露各种的丑态像丧尸 — She arrives and smiles at him.",
         prompt="The schoolgirl from the reference image arriving at the fast-food restaurant, standing by a window table, "
                "smiling and waving a little shyly, neon from the street behind her."),
    dict(id="S14", t=54.5, era="memory", motion="pan_l", step=True, refs=[BOY, GIRL],
         desc="He stands up too fast, knocks the cup over, stiff as a zombie.",
         prompt="The schoolboy (first reference) jumping up stiffly from his seat and knocking over a paper cup of soda, "
                "arms flailing awkwardly like a zombie, while the schoolgirl (second reference) watches in surprise; "
                "inside a 1990s fast-food restaurant."),
    dict(id="S15", t=58.02, era="memory", motion="push", refs=[BOY, GIRL],
         desc="而尴尬是快餐厅里 — Wide: the two at a window table in the green-lit fast-food restaurant.",
         prompt="Wide shot of a 1990s Hong Kong fast-food restaurant at night bathed in green fluorescent light, plastic "
                "seats and ketchup dispensers; the schoolboy (first reference) and schoolgirl (second reference) sit "
                "opposite each other at a small window table, a little stiff, both looking at their food."),
    dict(id="S16", t=61.44, era="memory", motion="push", refs=[BOY],
         desc="我误把浆汁四周乱溅 — The ketchup sachet bursts; red sauce explodes over his white shirt.",
         prompt="Comedy moment in a 1990s fast-food restaurant: the schoolboy from the reference squeezes a small "
                "tomato ketchup packet a bit too hard and a squirt of ketchup lands on the front pocket of his white school "
                "shirt and on the tray of fries, he looks down at it with a comically shocked face, playful slapstick, "
                "fluorescent light."),
    dict(id="S17", t=65.15, era="memory", motion="pull", refs=[BOY, GIRL],
         desc="骇人场面相当讽刺 — He freezes, sauce-splattered; she covers her mouth, trying not to laugh.",
         prompt="Lighthearted moment at a fast-food table: the schoolboy (first reference) sits embarrassed with a small "
                "ketchup smudge on his white shirt pocket and a tray of fries, while the schoolgirl (second reference) covers "
                "her mouth with her hand, giggling, her eyes sparkling with amusement."),
    dict(id="S18", t=70.01, era="memory", motion="push", refs=[GIRL],
         desc="你及时递上餐纸 — Her hand reaches across the table holding a wad of paper napkins.",
         prompt="Close-up over the table: the schoolgirl's hand (pale blue uniform sleeve, from the reference) reaching "
                "across, holding out a wad of thin white paper napkins, ketchup smeared on the tabletop, warm and green light."),
    dict(id="S19", t=74.23, era="memory", motion="push", refs=[BOY, GIRL],
         desc="去为我清洗衬衣 — She leans over and dabs his shirt; his face turns red.",
         prompt="The schoolgirl (second reference) leaning over the table and gently dabbing the ketchup stain on the "
                "schoolboy's white shirt with a paper napkin; the schoolboy (first reference) sits rigid, blushing deeply, "
                "staring at her."),
    dict(id="S20", t=77.54, era="memory", motion="push", refs=[BOY],
         desc="刹那间身体的触碰 — Extreme close-up: her fingertips on his shirt, just beside the badge.",
         prompt="Extreme close-up: a girl's fingertips holding a paper napkin pressed against a white school shirt right "
                "beside the embroidered school badge (same badge as reference), a red ketchup stain, shallow focus."),
    dict(id="S21", t=81.0, era="memory", motion="static", step=True, refs=[BOY],
         desc="大件事 — His face, frozen; the whole restaurant smears past around him.",
         prompt="Close-up of the schoolboy from the reference, completely frozen, eyes wide, heart pounding, while the "
                "fast-food restaurant crowd around him blurs into streaks of motion."),
    # ---- Chorus 1 ----------------------------------------------------------------------------
    dict(id="S22", t=84.06, era="present", motion="push", dissolve=1.0, refs=[MAN],
         desc="今天看这段历史 — Night. The man sits among boxes, lit only by the CRT's blue glow.",
         prompt="Night, the man from the reference sitting on the floor among moving boxes in a dark apartment, lit only by "
                "the flickering blue glow of an old CRT television in front of him, the school shirt in his hands."),
    dict(id="S23", t=87.10, era="reel", motion="push", image="S15",
         desc="像褪色午夜残片 — The fast-food scene replayed as a faded, scratched midnight film."),
    dict(id="S24", t=90.87, era="present", motion="push", refs=[MAN],
         desc="笑话情节此刻变窝心故事 — He laughs quietly at himself, eyes wet in the TV light.",
         prompt="Close-up of the man from the reference laughing softly to himself, eyes glistening, face lit by flickering "
                "blue television light in a dark room, tender and amused."),
    dict(id="S25", t=94.5, era="reel", motion="push", image="S17",
         desc="Reel: she is laughing behind her hand."),
    dict(id="S26", t=98.18, era="memory", motion="pan_r", step=True, refs=[BOY, GIRL],
         desc="现时大了那种心跳难重演 — The two run through neon rain, his school bag held over her head.",
         prompt="The schoolboy (first reference) and the schoolgirl (second reference) running and laughing through a "
                "rainy neon-lit Hong Kong street at night, he holds his school bag over her head as an umbrella, puddles "
                "reflecting red and green neon, motion blur."),
    dict(id="S27", t=103.90, era="memory", motion="push", refs=[GIRL],
         desc="极灿烂时光 — Close-up: her rain-wet face in neon light, looking at him.",
         prompt="Close-up of the schoolgirl from the reference, rain-wet hair, her face lit by red and green neon, looking "
                "at someone off-camera with a shy bright smile, raindrops glowing."),
    dict(id="S28", t=107.04, era="memory", motion="pull", refs=[BOY, GIRL],
         desc="一去难再遇上一次 — She waves from inside a red minibus as it pulls away; he stands in the rain.",
         prompt="Night: the schoolgirl (second reference) waving from the window of a departing red-and-cream Hong Kong "
                "public light bus, while the schoolboy (first reference) stands alone on the wet pavement waving back, "
                "tail lights streaking."),
    # ---- Interlude ---------------------------------------------------------------------------
    dict(id="S29", t=112.0, era="memory", motion="push", dissolve=1.0, refs=[],
         desc="Closing time: the snack bar half-shuttered, an empty table, one ketchup bottle under a flickering tube.",
         prompt="A small Hong Kong fast-food restaurant at closing time, the metal roller shutter half pulled down, an empty "
                "window table with a single red ketchup bottle and crumpled paper napkins, one green fluorescent tube "
                "flickering, no people."),
    dict(id="S30", t=117.0, era="present", motion="pan_l", refs=[MAN],
         desc="The man at his window at night, rain on the glass, city lights beyond.",
         prompt="The man from the reference standing at his apartment window at night looking out, rain running down the "
                "glass, the blurred lights of Hong Kong tower blocks beyond, his reflection faint in the glass."),
    dict(id="S31", t=121.5, era="present", motion="static", step=True, refs=[],
         desc="A cheap wall clock; the second hand stutters. Time passing.",
         prompt="Close-up of a cheap old wall clock on a peeling apartment wall at night, the second hand caught "
                "mid-motion, blue light, a calendar beside it."),
    # ---- Verse 2 -----------------------------------------------------------------------------
    dict(id="S32", t=125.81, era="present", motion="push", dissolve=0.8, refs=[MAN],
         desc="怎努力都想不起 — He sifts through a shoebox of faded photos; the faces have washed out.",
         prompt="The man from the reference sitting cross-legged sifting through a shoebox of old faded photographs, "
                "the faces in the photos washed out by time, cold lamp light."),
    dict(id="S33", t=130.33, era="memory", motion="push", refs=[BOY, GIRL],
         desc="初恋怎会改变 — A faded photo-booth strip of the two teenagers.",
         prompt="Close-up of a faded, slightly curled 1990s photo-booth strip lying on a wooden floor, showing four small "
                "frames of the schoolboy (first reference) and schoolgirl (second reference) making silly faces "
                "and smiling, edges yellowed."),
    dict(id="S34", t=132.98, era="present", motion="pan_r", step=True, refs=[MAN],
         desc="情侣数字我屈指一算 — Later loves as a smear: him in a bar beside a woman whose face is out of focus.",
         prompt="The man from the reference in his mid-twenties at a dim bar counter with a woman whose face is out of "
                "focus, both looking in different directions, red and amber bar light, smoky, motion smear."),
    dict(id="S35", t=139.59, era="present", motion="pan_l", refs=[MAN],
         desc="奇怪却是每恋一次 — On a night bus; reflected in the window, a couple kissing. He looks away.",
         prompt="The man from the reference sitting on the upper deck of a Hong Kong double-decker bus at night, head "
                "against the window, the reflection of a young couple kissing faint in the glass, city lights streaking."),
    dict(id="S36", t=143.66, era="present", motion="sink", refs=[],
         desc="震撼总逐渐变得越浅 — A raindrop in a neon puddle; the ripples grow fainter.",
         prompt="Close-up of a single raindrop hitting a dark puddle on a Hong Kong street at night, concentric ripples "
                "spreading and fading, reflecting a blurred red neon sign."),
    dict(id="S37", t=147.5, era="memory", motion="push", refs=[GIRL],
         desc="令人动心只得那次 — His point of view across the table: she smiles at him.",
         prompt="Point of view across a fast-food table: the schoolgirl from the reference resting her chin on her hand, "
                "smiling warmly straight at the camera, soft warm and green light, shallow focus."),
    dict(id="S38", t=151.89, era="present", motion="push", refs=[WOMAN],
         desc="有没捱坏了身子 — Imagined: her now, in her thirties, alone in an office late at night.",
         prompt="The woman from the reference working late alone in a Hong Kong office at night, tired, rubbing her eyes "
                "under a desk lamp, rows of empty desks behind her, cold fluorescent light."),
    dict(id="S39", t=156.21, era="present", motion="rise", refs=[],
         desc="会为哪位披嫁衣 — Imagined: a bride seen from behind through a doorway, face never shown.",
         prompt="A bride in a white wedding dress seen from behind through a half-open doorway, short dark hair, her face "
                "not visible, soft backlight, petals on the floor, dreamy and distant."),
    dict(id="S40", t=159.38, era="present", motion="push", refs=[WOMAN],
         desc="你有否挂念当天这丑小子 — Her at a rainy window with a mug, a small private smile.",
         prompt="The woman from the reference standing at a rain-streaked window holding a mug, looking out at the city, "
                "a small private smile as if remembering something silly, cold blue light."),
    # ---- Chorus 2 ----------------------------------------------------------------------------
    dict(id="S41", t=165.65, era="present", motion="pan_r", dissolve=0.8, refs=[MAN],
         desc="今天看那段历史 — On the rooftop at night among laundry lines, the city around him.",
         prompt="The man from the reference standing on the rooftop of an old Hong Kong building at night among flapping "
                "laundry lines and water tanks, the glittering city and towers all around him."),
    dict(id="S42", t=168.80, era="reel", motion="push", image="teens",
         desc="像褪色午夜残片 — Reel: the two at the snack counter."),
    dict(id="S43", t=172.34, era="reel", motion="pull", image="S16",
         desc="笑话情节此刻变窝心故事 — Reel: the ketchup explosion, now just funny."),
    dict(id="S44", t=176.0, era="present", motion="push", refs=[MAN],
         desc="He smiles on the rooftop, wind in his hair.",
         prompt="Close-up of the man from the reference on a night rooftop, wind in his hair, a warm unguarded smile, "
                "city lights bokeh behind."),
    dict(id="S45", t=180.23, era="memory", motion="rise", step=True, refs=[BOY, GIRL],
         desc="现时大了那种心跳难重演 — The Mid-Levels escalator: he rides up looking back at her, a few steps below.",
         prompt="Night on the Hong Kong Central-Mid-Levels outdoor escalator: the schoolboy (first reference) riding up, "
                "turning to look back at the schoolgirl (second reference) a few steps below him, both smiling, "
                "neon and apartment windows, motion blur of passers-by."),
    dict(id="S46", t=185.78, era="memory", motion="push", refs=[BOY, GIRL],
         desc="极灿烂时光 — Fireworks over Victoria Harbour; their silhouettes on the promenade.",
         prompt="Silhouettes of a teenage boy and girl in school uniforms seen from behind on the Tsim Sha Tsui "
                "promenade, watching fireworks burst over Victoria Harbour, colours reflected on the water."),
    dict(id="S47", t=188.88, era="memory", motion="pull", refs=[BOY, GIRL],
         desc="一去难再遇上一次 — The Star Ferry pulls away; she is on deck, he is on the pier, the gap widening.",
         prompt="Night: a green-and-white Star Ferry pulling away from the pier, the schoolgirl (second reference) on the "
                "deck looking back, the schoolboy (first reference) small on the pier, dark water widening between them."),
    # ---- Hu… ---------------------------------------------------------------------------------
    dict(id="S48", t=195.87, era="memory", motion="push", dissolve=1.0, step=True, refs=[GIRL],
         desc="Hu… — Under a red umbrella in the rain she turns back to look at the camera.",
         prompt="The schoolgirl from the reference under a red umbrella in the rain on a neon Hong Kong street at night, "
                "turning back over her shoulder to look straight at the camera, a soft unreadable smile."),
    dict(id="S49", t=201.0, era="present", motion="pan_r", dissolve=1.2, refs=[MAN],
         desc="Sunrise floods the bare flat; he has fallen asleep among the boxes, the shirt on his chest.",
         prompt="Golden sunrise flooding a small bare Hong Kong apartment, dust glowing in the light, the man from the "
                "reference asleep on the floor among moving boxes with a white school shirt on his chest."),
    # ---- Bridge ------------------------------------------------------------------------------
    dict(id="S50", t=206.12, era="present", motion="push", refs=[MAN],
         desc="在混乱杂物当中找到 — He kneels amid the clutter, holding the shirt to his chest.",
         prompt="The man from the reference kneeling amid the clutter of a half-packed apartment in morning light, holding "
                "the old white school shirt against his chest, eyes closed."),
    dict(id="S51", t=210.60, era="present", motion="push", image="S08",
         desc="失去的往事 — The stain and the badge again, now in warm sun."),
    dict(id="S52", t=213.06, era="present", motion="sink", step=True, refs=[],
         desc="但现在杂物与我 — Movers carry boxes down a narrow green-painted stairwell.",
         prompt="Two movers carrying cardboard boxes down a narrow old Hong Kong tenement stairwell with green-painted "
                "walls and a metal gate, morning light, motion blur."),
    dict(id="S53", t=216.42, era="present", motion="pan_l", refs=[],
         desc="举家将会搬迁 — A small moving truck on a busy street, the last boxes going in.",
         prompt="A small white moving truck parked on a busy old Hong Kong street in the morning, its back open, the last "
                "cardboard boxes being loaded, trams and shop signs behind."),
    dict(id="S54", t=219.37, era="present", motion="push", refs=[MAN, BOY],
         desc="让记念成历史 — He folds the shirt neatly, lays it in a box and closes the lid.",
         prompt="Close-up of the man's hands (first reference) carefully folding the small white school shirt with the "
                "embroidered badge (second reference) and laying it into a cardboard box, about to close the lid, soft light."),
    # ---- Final chorus ------------------------------------------------------------------------
    dict(id="S55", t=223.94, era="crt", motion="push", dissolve=1.0, crt_off=True, refs=[],
         desc="想想那旧时日子 — The CRT alone in the empty flat; it switches off to a single dot.",
         prompt="An old CRT television alone on the bare floor of a completely empty Hong Kong apartment, its screen "
                "glowing with a faded black-and-white film image, bare walls, morning light."),
    dict(id="S56", t=228.87, era="reel", motion="push", image="S19",
         desc="像褪色午夜残片 — Reel: her dabbing his shirt, one last time."),
    dict(id="S57", t=232.94, era="present", motion="pull", refs=[MAN],
         desc="任何情节今天多一种意义 — Keys in hand, he looks back once at the empty flat.",
         prompt="The man from the reference standing in the doorway of a completely empty apartment with keys in his hand, "
                "looking back once at the bare room, late afternoon light."),
    dict(id="S58", t=239.64, era="present", motion="static", step=True, refs=[MAN],
         desc="现时大了那种心跳难重演 — Causeway Bay crossing at dusk; the crowd streaks, he alone is sharp.",
         prompt="The man from the reference standing still in the middle of a huge Causeway Bay pedestrian crossing at "
                "dusk while the crowd streams past him in motion blur, neon signs lighting up."),
    dict(id="S59", t=245.78, era="present", motion="pan_r", step=True, refs=[WOMAN],
         desc="极爆裂场面 — A woman with a short bob passes through the crowd; their shoulders almost brush.",
         prompt="In a dense crowd crossing a Hong Kong street at dusk, the woman from the reference walks past the camera, "
                "her face half-turned, as if she almost recognised someone; neon and motion blur."),
    dict(id="S60", t=248.78, era="present", motion="push", refs=[MAN],
         desc="想再遇确实靠天意 — He turns back. She is gone into the crowd.",
         prompt="The man from the reference turning around in the middle of a busy Hong Kong crowd at dusk, searching "
                "faces behind him, everyone else a blur, a gentle resigned smile."),
    # ---- Outro -------------------------------------------------------------------------------
    dict(id="S61", t=255.0, era="present", motion="push", dissolve=1.5, refs=[],
         desc="The old snack-bar corner today: an empty window table under a green tube, rain outside.",
         prompt="Present-day night: an empty window table in a small old Hong Kong fast-food restaurant under a green "
                "fluorescent tube, a single ketchup bottle, rain on the window, neon outside, nobody there."),
    dict(id="S62", t=264.0, era="reel", motion="pull", dissolve=2.0, image="teens", end_card="劇終",
         desc="The first image returns as a reel, fading to black. 「劇終」."),
]
END = 276.15

LYRICS = [  # (start, traditional Chinese, English)
    (14.63, "喬遷那日打掃廢物", "Moving day, clearing out the junk"),
    (19.85, "家居彷似開戰", "the flat looks like a war zone"),
    (22.72, "無意發現當天", "and by chance I find"),
    (25.64, "穿返學夏季襯衣", "the summer shirt I wore to school"),
    (29.96, "奇怪卻是茄汁污垢", "strangely, there's a ketchup stain"),
    (33.06, "滲在這襯衣布章外邊", "soaked in just beside the badge"),
    (37.04, "極其大意", "so careless"),
    (39.82, "為何如此", "how did it happen?"),
    (43.31, "想那日初次約會", "I think back to our first date"),
    (48.22, "心驚手震膽顫", "heart racing, hands shaking"),
    (51.01, "忙裡洩露各種的醜態像喪屍", "flustered, I stumbled about like a zombie"),
    (58.02, "而尷尬是快餐廳裡", "and the awkward part — in that fast-food place"),
    (61.44, "我誤把漿汁四周亂濺", "I sprayed sauce everywhere"),
    (65.15, "駭人場面相當諷刺", "a horror scene, so absurd"),
    (70.01, "你及時遞上餐紙", "you quickly handed me napkins"),
    (74.23, "去為我清洗襯衣", "and wiped my shirt clean"),
    (77.54, "剎那間身體的觸碰大件事", "that split-second touch was a big deal"),
    (84.06, "今天看這段歷史", "today, looking back on this history"),
    (87.10, "像褪色午夜殘片", "like a faded midnight reel"),
    (90.87, "笑話情節此刻變窩心故事", "the joke has become a heart-warming story"),
    (98.18, "現時大了那種心跳難重演", "grown up now, that heartbeat can't be replayed"),
    (103.90, "極燦爛時光", "such dazzling days"),
    (107.04, "一去難再遇上一次", "once gone, they never come again"),
    (125.81, "怎努力都想不起", "however hard I try, I can't recall"),
    (130.33, "初戀怎會改變", "how first love changed"),
    (132.98, "情侶數字我屈指一算大概知", "counting lovers on my fingers, I roughly know"),
    (139.59, "奇怪卻是每戀一次", "strange how with every love"),
    (143.66, "震撼總逐漸變得越淺", "the jolt grows a little fainter"),
    (147.50, "令人動心只得那次", "only that once was my heart truly moved"),
    (151.89, "有沒捱壞了身子", "have you worn yourself out?"),
    (156.21, "會為哪位披嫁衣", "who will you wear the wedding dress for?"),
    (159.38, "你有否掛念當天這醜小子", "do you ever miss that awkward kid?"),
    (165.65, "今天看那段歷史", "today, looking back on that history"),
    (168.80, "像褪色午夜殘片", "like a faded midnight reel"),
    (172.34, "笑話情節此刻變窩心故事", "the joke has become a heart-warming story"),
    (180.23, "現時大了那種心跳難重演", "grown up now, that heartbeat can't be replayed"),
    (185.78, "極燦爛時光", "such dazzling days"),
    (188.88, "一去難再遇上一次", "once gone, they never come again"),
    (206.12, "在混亂雜物當中找到", "in the clutter I found"),
    (210.60, "失去的往事", "a past I had lost"),
    (213.06, "但現在雜物與我", "but now the clutter and I"),
    (216.42, "舉家將會搬遷", "are moving out for good"),
    (219.37, "讓記念成歷史", "let the memory become history"),
    (223.94, "想想那舊時日子", "thinking of those old days"),
    (228.87, "像褪色午夜殘片", "like a faded midnight reel"),
    (232.94, "任何情節今天多一種意義", "every scene now carries one more meaning"),
    (239.64, "現時大了那種心跳難重演", "grown up now, that heartbeat can't be replayed"),
    (245.78, "極爆裂場面", "that explosive scene"),
    (248.78, "想再遇確實靠天意", "meeting again is up to fate"),
]


def build():
    shots = []
    for i, s in enumerate(SHOTS):
        s = dict(s)
        s["end"] = SHOTS[i + 1]["t"] if i + 1 < len(SHOTS) else END
        s.setdefault("image", s["id"])
        s.setdefault("step", False)
        s.setdefault("dissolve", 0)
        if "prompt" in s:
            style_era = "memory" if s["era"] in ("memory", "reel") else "present"
            s["full_prompt"] = s["prompt"] + " " + STYLE[style_era] + NO_TEXT
        shots.append(s)
    lyrics = [dict(t=t, end=min(LYRICS[i + 1][0] if i + 1 < len(LYRICS) else t + 6, t + 6.5) - 0.15,
                   zh=zh, en=en) for i, (t, zh, en) in enumerate(LYRICS)]
    os.makedirs(os.path.join(ROOT, "work"), exist_ok=True)
    json.dump(dict(shots=shots, lyrics=lyrics, end=END),
              open(os.path.join(ROOT, "work", "shots.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# 粵語殘片 — Storyboard", "",
          "Generated from `scripts/storyboard.py`. Era key: **present** = 2006, cold blue; "
          "**memory** = 1990s, green/orange neon, handheld; **reel** = memory replayed as a faded, scratched "
          "midnight film; **crt** = the old TV set. Step = WKW step-printing (frame hold and smear).", "",
          "| # | Time | Era | Camera | Shot |", "| --- | --- | --- | --- | --- |"]
    for s in shots:
        cam = s["motion"] + (" + step" if s["step"] else "") + (f", dissolve {s['dissolve']}s" if s["dissolve"] else "")
        reuse = f" *(re-uses {s['image']})*" if s["image"] != s["id"] else ""
        md.append(f"| {s['id']} | {s['t']:.2f}–{s['end']:.2f} | {s['era']} | {cam} | {s['desc']}{reuse} |")
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(len(shots), "shots,", sum(1 for s in shots if "prompt" in s), "to generate")


if __name__ == "__main__":
    build()
