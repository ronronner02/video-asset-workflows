"""Single source of truth for the MV storyboard.

Running this writes work/shots.json (consumed by gen_all / gen_video / render) and docs/storyboard.md.
Times are seconds on the mp3 timeline; lyric cues come from work/lyrics.lrc (published LRC).
"""
import json, math, os, re
import opencc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
END = 249.34

STYLE = {
    "real": ("35mm cinematic film still, Hong Kong at night, low-saturation teal-grey palette, cold blue-grey "
             "light with faint sodium spill, deep crushed shadows, heavy film grain, rain, quiet and lonely, "
             "anamorphic lens, shallow depth of field, realistic, 16:9 widescreen frame."),
    "memory": ("faded 35mm flashback film still, Hong Kong night, almost black-and-white with a cold cyan tint, "
               "rain, soft motion blur, heavy grain, realistic, 16:9 widescreen frame."),
    "sim": ("cinematic film still inside a reconstructed virtual memory: high-key pale ivory and soft cyan light, "
            "almost monochrome, soft bloom and luminous haze, slightly overexposed, the edges of the scene are "
            "unfinished and dissolve into fine white wireframe lines, point clouds and drifting voxel particles, "
            "ethereal and calm, the only warm colour is a faded amber, realistic people, 16:9 widescreen frame."),
}
NO_TEXT = " No subtitles, no captions, no watermark, no logos, no readable text unless described."
# Any mention of speaking makes the model add dialogue and burn in subtitles, so motion prompts stay silent.
VIDEO_TAIL = (" Cinematic, realistic, subtle natural motion, faces stay consistent, no cuts. Silent scene, nobody "
              "talks, no dialogue, no subtitles, no captions, no on-screen text.")
# The model tends to "clean up" the virtual look into an ordinary real place within a second or two.
SIM_TAIL = (" The whole clip stays inside a pale luminous virtual reconstruction: the soft white haze, floating "
            "particles and dissolving wireframe edges remain visible until the last frame; it never turns into an "
            "ordinary real room or street; the characters' identity and clothing stay consistent.")

MAN, WOMAN = "man", "woman"

# world: real | memory | sim  (decides grade).  xin: transition into this shot
# (cut | dissolve | glitch | white).  motion: prompt for the image-to-video model.
# still: no video clip; the edit animates the key frame with a slow push-in (S01, approved by the user as the
#        opening in work/preview_0_20.mp4).
# anchor: generate between two pinned frames (H3 FL2VA): the key frame and an end key frame showing the action
#         completed (`end_state`). The clip cannot drift away from the shot, and it moves in one direction only; pinning
#         both ends to the same frame made every action play forward and then backward. Clips stay short (<= 5 s).
SHOTS = [
    # ---- Intro: falsetto, the simulation ----------------------------------------------------
    dict(id="S01", t=0.0, world="sim", xin="white", refs=[], title=True, still=True,
         desc="Infinite white void. Drifting particles slowly gather into the silhouette of a woman.",
         prompt="An infinite pale white void with soft cyan haze. Thousands of tiny glowing white particles and "
                "voxels drift and begin to gather into the faint translucent silhouette of a standing woman, seen "
                "from a distance, her outline made of light points. Minimal, vast, quiet.",
         motion="Particles drift slowly toward the distant figure; she remains a faint, faceless, translucent outline "
                "made only of light points, never becoming a solid person; very slow push-in."),
    dict(id="S02", t=7.73, world="real", xin="glitch", refs=[MAN],
         desc="Extreme close-up of his eye in the dark; a tiny pale holographic woman reflected in it.",
         prompt="Extreme close-up of the eye of the man from the reference image in a dark room, cold monitor "
                "light on his skin, in the reflection of his iris a tiny glowing pale holographic figure of a woman. "
                "Wet eyelashes, tired.",
         motion="Very slow push-in on the eye; he blinks once slowly; the reflected glow flickers."),
    # ---- Verse 1: chest voice, reality -----------------------------------------------------
    dict(id="S03", t=15.77, world="real", xin="cut", refs=[MAN],
         desc="錯分的手 — Wide: a tiny high-rise flat at night, rain on the window, he sits on the floor against the bed.",
         prompt="Wide shot of a small cramped Hong Kong high-rise apartment at night, rain streaming down a large "
                "window full of blurred city lights, the man from the reference image sits alone on the floor leaning "
                "against the bed, knees up, lit only by the cold city glow.",
         motion="Static camera, rain streaks run down the glass, city lights shimmer, he lowers his head slightly."),
    dict(id="S04", t=20.83, world="real", xin="cut", refs=[MAN, WOMAN],
         desc="如今一再悔改 — His fingers hold a printed photo: the two of them on a rooftop at amber sunset.",
         prompt="Close-up of a man's hands holding a small printed photograph; the photo shows the man and the woman "
                "from the reference images smiling together on a Hong Kong rooftop at amber sunset, her amber scarf "
                "blowing. The room around the hands is dark blue-grey, the photo is the only warm colour.",
         motion="His thumb gently brushes across her face in the photo; slow rack focus onto the photo."),
    dict(id="S05", t=25.61, world="real", xin="dissolve", refs=[],
         desc="遺憾亦不可變改 — The empty side of the bed; her amber scarf folded on the pillow; two mugs, one dusty.",
         prompt="The empty half of a double bed in a dark apartment at night, a neatly folded faded amber knitted "
                "scarf lying on the pillow, on the bedside table two ceramic mugs, one of them dusty and unused, "
                "rain shadows sliding across the sheets.",
         motion="Slow lateral dolly along the bed; rain shadows slide over the sheets."),
    dict(id="S06", t=30.33, world="memory", xin="glitch", refs=[MAN, WOMAN],
         desc="你的好又充斥我腦海 — Flashback: the breakup on a rainy MTR platform; she steps into the train.",
         prompt="Flashback: a Hong Kong MTR station platform at night, the woman from the second reference image in "
                "her cream coat and amber scarf walks away from the man from the first reference image and steps into "
                "a waiting train, he stands frozen holding a closed umbrella, fluorescent light, the few passengers "
                "are blurred.",
         motion="She steps into the train without looking back; the man stays frozen; slight handheld drift."),
    dict(id="S07", t=34.31, world="memory", xin="cut", refs=[MAN],
         desc="偏偏當失去 — Close on him on the platform, lips parted, the word unsaid; the train's lights streak past his face.",
         prompt="Close-up of the man from the reference image on the MTR platform at night, lips slightly parted as "
                "if about to speak but silent, eyes wet, the lights of a departing train streaking across his face "
                "in long horizontal blurs.",
         motion="The train pulls away, its window lights streak faster and faster across his still face; his lips "
                "stay closed."),
    dict(id="S08", t=39.24, world="real", xin="glitch", refs=[],
         desc="才念舊不懂節哀 — On the desk: a sleek matte headset, a thin line of light with the word CYRUS.",
         prompt="On a dark wooden desk in a dim apartment at night, a sleek matte graphite virtual-reality headset "
                "with a thin glowing pale cyan light strip, the small engraved word \"CYRUS\" on its side, beside it a "
                "cold cup of coffee and the printed photograph face down. Rain light on the wall.",
         motion="Slow push-in toward the headset; its thin light strip begins to pulse softly."),
    # ---- Pre-chorus: the dive ------------------------------------------------------------
    dict(id="S09", t=42.32, world="real", xin="cut", refs=[MAN],
         desc="如若 潛入跨空間裏面 — He lowers the headset over his eyes; the visor lights up pale cyan.",
         prompt="Medium close-up of the man from the reference image sitting in a chair in his dark apartment, "
                "lowering a sleek graphite VR headset over his eyes with both hands, a thin pale cyan light strip "
                "glowing on the visor and lighting his cheekbones.",
         motion="He slowly lowers the headset over his eyes; the visor light brightens; he exhales."),
    dict(id="S10", anchor=True, t=46.0, world="sim", xin="white", refs=[MAN],
         desc="The flat dissolves into a point cloud around him; white light floods in from where the walls were.",
         prompt="The man from the reference image sits in a chair in the centre of his small apartment, seen from "
                "behind at a three-quarter angle, wearing a VR headset; the walls, bed, desk and window around him "
                "break apart into millions of glowing white points and thin wireframe lines that float outward, "
                "bright white light pouring through the gaps. He and the chair are still solid.",
         end_state="the walls, bed, desk and window have almost entirely dissolved into floating white points and thin wireframe lines drifting outward; he and his chair remain solid at the centre of a nearly white void",
         motion="The room disintegrates into floating points that drift outward; white light floods in; slow push."),
    dict(id="S11", t=49.68, world="sim", xin="dissolve", refs=[WOMAN],
         desc="還原甜蜜視線 — The MTR platform, rebuilt in pearl white; at the far end, her back, amber scarf.",
         prompt="The same MTR station platform reconstructed as a pale luminous virtual memory, pearl white and soft "
                "cyan, the far walls unfinished and dissolving into wireframe and floating voxels, at the far end of "
                "the platform the woman from the reference image stands with her back to camera, her faded amber "
                "scarf the only colour.",
         motion="Very slow floating dolly forward along the platform; voxels drift upward around her."),
    dict(id="S12", t=53.04, world="sim", xin="cut", refs=[MAN],
         desc="移除殘破缺點 — His hand sweeps over a cracked translucent wall; the cracks heal into light.",
         prompt="Close-up of the hand of the man from the reference image raised toward a translucent glass-like wall "
                "covered in dark cracks, inside a pale luminous virtual space, the cracks under his palm healing into "
                "lines of soft white light, fragments floating back into place.",
         motion="His hand sweeps slowly across; the cracks seal into light and the floating fragments reassemble."),
    # ---- Chorus 1: falsetto, the simulation --------------------------------------------------
    dict(id="S13", t=58.67, world="sim", xin="cut", refs=[WOMAN],
         desc="我願能以後 — She turns around; she smiles at him like nothing ever happened.",
         prompt="Medium close-up of the woman from the reference image on a pale luminous reconstructed train "
                "platform, turning back over her shoulder toward camera with a soft warm smile, her hair lifting "
                "weightlessly, amber scarf, glowing particles around her, soft bloom.",
         motion="She slowly turns around and smiles; her hair floats weightlessly; particles drift."),
    dict(id="S14", t=61.8, world="sim", xin="cut", refs=[],
         desc="捉緊你的手 — Two hands reach across the white and clasp; particles swirl around them.",
         prompt="Close-up of a man's hand and a woman's hand holding each other like lovers, all ten fingers "
                "fully interlaced, palms pressed together, seen from the side, not a handshake, in a pale luminous "
                "white void, her cream coat sleeve, his charcoal knit sleeve, a soft swirl of glowing particles "
                "spiralling around the joined hands.",
         motion="The interlaced fingers slowly tighten their hold; particles spiral around the joined hands; "
                "slow orbit."),
    dict(id="S15", anchor=True, t=65.28, world="sim", xin="dissolve", refs=[MAN, WOMAN],
         desc="到沒人世外 一起擁抱永久 — Wide: the two of them on a white platform floating in infinite space; a train made of light slides past.",
         prompt="Very wide shot: the man and the woman from the reference images embrace on a pale luminous train "
                "platform that floats in an infinite white void, the rails and the station dissolve into wireframe at "
                "the edges, a ghostly train made of translucent light slides past them.",
         end_state="the camera has risen higher and further back: the embracing couple is smaller in the frame, and the translucent train of light has passed by and is fading away into the white",
         motion="A ghostly translucent train made only of white light glides slowly past behind them and stays "
                "translucent; the platform keeps floating in the white void and its edges keep dissolving into "
                "wireframe; the camera cranes slowly up and away."),
    dict(id="S16", anchor=True, t=73.26, world="real", xin="glitch", refs=[MAN],
         desc="從前講好的… — Reality intrudes: from behind, his real body slumped in the chair, headset glowing, rain outside.",
         prompt="Wide shot from behind and slightly to one side of a high-backed chair in a small dark apartment at "
                "night: the man from the reference image slumped in it, only the back of his head, his shoulder, his "
                "hand on the armrest and the glowing pale cyan light strip of his VR headset visible, his face turned "
                "away toward a large rain-streaked window full of blurred city lights, a cold cup of coffee on the "
                "desk beside him. His face and mouth are not visible.",
         end_state="his hand has slid from the armrest and hangs limp at his side; the headset light strip glows a little brighter; the rain streaks on the window have moved",
         motion="Static camera. Rain runs down the window; the headset light pulses softly; his hand on the armrest "
                "twitches once."),
    dict(id="S17", anchor=True, t=77.18, world="sim", xin="glitch", refs=[MAN, WOMAN],
         desc="只盼親手可挽救 — Over his shoulder: she looks up at him patiently on the white platform.",
         prompt="Over-the-shoulder shot from behind the man from the first reference image: the back of his head and "
                "his charcoal knit shoulder out of focus in the foreground, facing the woman from the second reference "
                "image who stands very close and looks up at him patiently with a soft, forgiving expression, on a "
                "pale luminous platform, soft bloom and cyan haze, particles in the air. His face and mouth are not "
                "visible.",
         end_state="she has lowered her eyes for a moment with a small, tender, forgiving smile",
         motion="Static camera. She gazes up at him and slowly nods once; her hair stirs; particles drift past."),
    dict(id="S18", t=80.17, world="sim", xin="cut", refs=[MAN, WOMAN],
         desc="那對不起…最終可開口 — He finally says it. She lifts her hand to his cheek.",
         prompt="Close-up of the man from the first reference image speaking softly, tears on his cheek, the hand of "
                "the woman from the second reference image gently touching his face, pale luminous white light, "
                "soft bloom, tender.",
         motion="Her hand gently rests on his cheek; he slowly closes his eyes and a tear falls; lips closed."),
    # ---- Verse 2: memories rebuilt -------------------------------------------------------
    dict(id="S19", anchor=True, t=86.98, world="sim", xin="white", refs=[MAN, WOMAN],
         desc="同遊在這分秒間 — The rooftop from the photo, rebuilt: amber sunset, the far skyline is wireframe.",
         prompt="The man and the woman from the reference images sitting side by side on a Hong Kong rooftop ledge "
                "at a pale amber sunset, reconstructed as a virtual memory: the near rooftop is detailed, the distant "
                "skyline is unfinished white wireframe and floating voxels, soft haze.",
         end_state="she now rests her head on his shoulder with her eyes closed and he leans his cheek against her hair; the sun has sunk a little lower",
         motion="Slow lateral dolly; she leans her head on his shoulder; wireframe towers shimmer."),
    dict(id="S20", anchor=True, t=93.38, world="sim", xin="dissolve", refs=[MAN, WOMAN],
         desc="模擬讓愛不會給刪減 — From behind at the Star Ferry railing at dusk; he puts his arm around her and she "
              "points across a harbour made of shimmering voxels.",
         prompt="Shot from behind the man and the woman from the reference images as they stand side by side at the "
                "railing of an old green-and-white Star Ferry at dusk, the backs of their heads, his charcoal knit "
                "sweater, her cream coat and faded amber scarf, Victoria Harbour ahead of them reconstructed as a "
                "virtual memory: the water made of shimmering pale voxels, the skyline dissolving into point clouds, "
                "pale ivory and cyan light. Their faces are not visible.",
         end_state="he has put his arm around her shoulders and she has raised one hand to point across the harbour at "
                   "the dissolving skyline; the skyline has drifted to the right as the ferry moves on; her scarf "
                   "blows sideways in the wind",
         motion="Static camera from behind them. The ferry glides; the voxel water ripples and sparkles; he slowly puts "
                "his arm around her shoulders and she lifts a hand to point across the harbour; her scarf flutters."),
    dict(id="S21", t=101.44, world="sim", xin="cut", refs=[MAN, WOMAN],
         desc="共你約定新世界抱緊 — Walking hand in hand down a pale street; shop signs float upward as particles.",
         prompt="The man and the woman from the reference images walking hand in hand away from camera down a quiet "
                "Hong Kong street reconstructed as a pale luminous virtual memory, the overhanging shop signs blank "
                "and dissolving upward into floating white particles, soft cyan haze.",
         motion="Tracking shot following them; particles from the signs float upward."),
    dict(id="S22", anchor=True, t=106.47, world="sim", xin="cut", refs=[WOMAN],
         desc="如這雋永氣氛 — Close: she laughs, hair in soft light.",
         prompt="Close-up of the woman from the reference image laughing freely, eyes creased, strands of hair across "
                "her face, high-key pale light, strong soft bloom, glowing particles, amber scarf.",
         end_state="she has brushed her hair back from her face with one hand and looks off to the side, still laughing softly",
         motion="She laughs and brushes hair from her face; soft bloom flickers; slow drift."),
    dict(id="S23", t=111.08, world="real", xin="glitch", refs=[],
         desc="如幻象偏偏最真 — Reality: his real hand reaches into the dark air and closes on nothing.",
         prompt="Close-up of a man's hand reaching out into empty dark air in a dim apartment at night, fingers "
                "about to close on nothing, cold blue light from a monitor, rain shadows on the wall, dust in the air.",
         motion="The hand slowly closes on empty air and trembles."),
    dict(id="S24", anchor=True, t=115.66, world="sim", xin="glitch", refs=[MAN, WOMAN],
         desc="共你渡每一秒似永生 — They slow-dance in a white version of his flat; furniture half-built.",
         prompt="The man and the woman from the reference images slow-dancing close together in a pale luminous "
                "reconstruction of his small apartment, the furniture only half-built from white wireframe, a large "
                "window of soft white light behind them.",
         end_state="the slow dance has turned them a quarter turn: her face is now visible over his shoulder, eyes closed, smiling",
         motion="They sway slowly in a close slow dance; the camera orbits gently around them."),
    dict(id="S25", t=120.15, world="sim", xin="cut", refs=[MAN, WOMAN],
         desc="編輯多一吻 — A translucent timeline floats in the air; a new frame is inserted: a kiss.",
         prompt="A large translucent holographic video-editing timeline floating in a pale luminous void, a row of "
                "glowing film frames showing the man and the woman from the reference images, one new bright frame "
                "being inserted into the row showing them kissing, his hand touching the floating interface.",
         motion="His hand drags a glowing frame into the timeline; the frames slide apart to make room."),
    dict(id="S26", t=124.67, world="sim", xin="white", refs=[MAN, WOMAN],
         desc="讓美夢數位裏重溫 — The kiss: two silhouettes against a bright window, a faint digital shimmer.",
         prompt="The man and the woman from the reference images kissing in silhouette against a huge bright white "
                "window, soft bloom, a faint digital shimmer and scanline glitter along their outlines.",
         motion="Gentle kiss; light flares softly; a faint shimmer runs along their outlines."),
    dict(id="S27", anchor=True, t=128.03, world="sim", xin="dissolve", refs=[MAN],
         desc="重造全部珍惜的片段 — Hundreds of floating translucent memory panels orbit him as he rebuilds them.",
         prompt="The man from the reference image standing in a vast pale void surrounded by hundreds of floating "
                "translucent glowing panels, each showing a faded memory image of a couple, the panels slowly "
                "orbiting and assembling into a sphere around him.",
         end_state="the camera has pulled back: the sphere of memory panels has fully closed around him and he stands small at its centre",
         motion="The memory panels orbit and assemble around him; the camera slowly pulls back."),
    dict(id="S28", t=135.15, world="real", xin="glitch", refs=[],
         desc="人如何近或遠 — Exterior: a wall of thousands of windows in the rain; one glows cyan.",
         prompt="Night exterior of a massive dense Hong Kong public-housing tower wall with thousands of small "
                "windows in the rain, almost all dark grey, one single window glowing pale cyan, rain haze, "
                "low-saturation teal-grey.",
         motion="Very slow push-in toward the single cyan window; rain falls."),
    dict(id="S29", t=138.68, world="real", xin="cut", refs=[],
         desc="仍留存這愛戀 — His phone on the desk lights up: unanswered messages from her, months old.",
         prompt="A smartphone lying face up on a dark desk at night beside the face-down printed photograph and a "
                "cold coffee cup, the phone screen glowing with a blurred list of old unread chat messages, cold "
                "blue light, rain shadows.",
         motion="The phone screen glows then slowly dims; rain shadows drift across the desk."),
    # ---- Chorus 2 ------------------------------------------------------------------------
    dict(id="S30", anchor=True, t=144.38, world="sim", xin="white", refs=[MAN, WOMAN],
         desc="我願能以後 捉緊你的手 — They run hand in hand down a pale neon street; light trails stream past.",
         prompt="The man and the woman from the reference images running hand in hand toward camera down a Hong Kong "
                "street at night reconstructed as a pale luminous virtual memory, desaturated neon signs glowing "
                "softly, long streaks of white light trailing past them, she laughs.",
         end_state="they have run much closer to the camera, now a medium shot, both laughing, their hands still joined, light streaks behind them",
         motion="They run toward camera hand in hand; light streaks stream past; tracking backward."),
    dict(id="S31", anchor=True, t=151.23, world="sim", xin="cut", refs=[MAN, WOMAN],
         desc="到沒人世外 一起擁抱永久 — He lifts her into an embrace; the world blooms white around them.",
         prompt="The man from the first reference image lifting the woman from the second into a joyful embrace on a "
                "pale luminous street, spinning, her amber scarf flying, the surroundings blooming into pure white "
                "light and particles.",
         end_state="he has finished spinning her and holds her close, her feet back on the ground, their foreheads touching, her scarf settling",
         motion="He spins her slowly in an embrace; the background blooms into white light."),
    dict(id="S32", anchor=True, t=158.63, world="sim", xin="glitch", refs=[WOMAN],
         desc="從前講好的… — The first sign the simulation cannot hold: as she smiles, one side of her dissolves into "
              "light dust that drifts away and is gone.",
         prompt="Close-up of the woman from the reference image alone in a pale luminous white space, smiling softly "
                "toward someone just off camera, her face, hair and amber scarf completely intact, a few tiny motes "
                "of light in the air around her. Nobody else and no other hands in the frame.",
         end_state="clearly and visibly, the whole right half of her body - her right cheek, right eye, the right side of her hair, her right shoulder and that end of her scarf - is gone, turned into a stream of fine glowing white dust blowing away to the right and fading out into the light, leaving empty bright space where it was; her left half is still solid and she is still smiling softly",
         motion="Static camera. Her right side slowly dissolves into fine glowing dust that streams away and vanishes "
                "into the light; the dust never comes back and she never reassembles; she keeps smiling softly. "
                "Nobody else and no hands enter the frame."),
    dict(id="S33", t=162.66, world="real", xin="glitch", refs=[MAN],
         desc="只盼可親手挽救 — Reality: a tear runs out from under the headset visor.",
         prompt="Extreme close-up of the lower face of the man from the reference image wearing a graphite VR headset "
                "with a glowing pale cyan strip, a single tear running out from under the visor down his cheek, dark "
                "room, cold light.",
         motion="A tear slowly rolls down his cheek from under the visor; his jaw tightens."),
    dict(id="S34", anchor=True, t=165.50, world="sim", xin="glitch", refs=[MAN, WOMAN],
         desc="每句收於心中的句子可開口 — Back on the white platform: he talks, she listens, nodding, holding both his hands.",
         prompt="The man and the woman from the reference images standing on the pale luminous reconstructed MTR "
                "platform, holding both of each other's hands, looking into each other's eyes, she smiles gently, the doors of a "
                "translucent train of light open behind them.",
         end_state="she has lowered her eyes with a shy, gentle smile, still holding both his hands; the translucent doors of the train of light behind them now stand open",
         motion="Locked-off static camera, no camera movement. They hold both hands and look at each other; she nods "
                "slowly with a gentle smile; the translucent doors of the train of light slide open behind them."),
    # ---- Bridge: the choice ----------------------------------------------------------------
    dict(id="S35", anchor=True, t=173.09, world="real", xin="glitch", refs=[],
         desc="到異空間也好 — Real Hong Kong at night: rain, umbrellas, traffic, screens, noise.",
         prompt="Wide high-angle shot of a crowded Hong Kong crossing at night in heavy rain, hundreds of people with "
                "dark umbrellas, red taxis, giant glaring advertising screens, chaotic and indifferent, desaturated "
                "teal-grey, harsh.",
         end_state="the crowd has moved on: the umbrellas have flowed further across the crossing and the taxis have moved; the camera position is exactly the same",
         motion="Locked-off static high-angle camera, the view never changes. Crowds and umbrellas surge across the "
                "crossing; taxis pass; the screens glow with abstract blurred light, no signs, letters or logos "
                "appear."),
    dict(id="S36", t=180.31, world="real", xin="cut", refs=[],
         desc="瘋癲的世界 都不必看到 — Faces lit by phones in a packed train; nobody looks up.",
         prompt="Inside a packed Hong Kong MTR train carriage at night, every passenger staring down at a glowing "
                "phone screen, faces lit cold blue, expressionless, motion-blurred, desaturated, oppressive.",
         motion="The carriage sways; blurred passengers scroll their phones; the lights flicker."),
    dict(id="S37", t=187.18, world="real", xin="glitch", refs=[MAN],
         desc="以後愛在虛無 — In his flat he sits back, lowers the headset again, and closes his eyes, calm now.",
         prompt="The man from the reference image sitting back in a chair in his dark apartment, calmly lowering a "
                "graphite VR headset with a glowing cyan strip over his eyes, a faint peaceful smile, rain-light "
                "on the wall, the room bare.",
         motion="He calmly lowers the headset and leans back; the visor light brightens; a peaceful exhale."),
    dict(id="S38", anchor=True, t=192.28, world="sim", xin="white", refs=[MAN, WOMAN],
         desc="只需感覺你 多好 — Pure white. Her hand on his cheek; his eyes closed, smiling.",
         prompt="Close-up in pure soft white light: the man from the first reference image with eyes closed and a "
                "peaceful smile, the hand of the woman from the second reference image resting on his cheek, her "
                "face close to his, glowing particles, overexposed, serene.",
         end_state="their foreheads now rest together, both with eyes closed and peaceful smiles, a little more light blooming around them",
         motion="She gently rests her forehead against his; both smile with closed eyes; light breathes."),
    # ---- Final chorus ----------------------------------------------------------------------
    dict(id="S39", t=199.35, world="sim", xin="cut", refs=[MAN, WOMAN],
         desc="我願能以後 捉緊你的手 — They walk together along a path of light toward a vast white horizon.",
         prompt="Wide shot from behind: the man and the woman from the reference images walking hand in hand along a "
                "narrow glowing path of light toward a vast white horizon, streams of data particles rising around "
                "them like slow snow falling upward.",
         motion="They walk away hand in hand along the path of light; particles rise; camera follows slowly."),
    dict(id="S40", anchor=True, t=205.84, world="sim", xin="dissolve", refs=[MAN, WOMAN],
         desc="告別全宇宙 — The city and the sky behind them dissolve into a galaxy of particles.",
         prompt="Epic wide shot: the tiny figures of the man and the woman from the reference images standing on a "
                "floating fragment of rooftop, behind them the whole Hong Kong skyline and night sky disintegrating "
                "into a vast swirling galaxy of white and pale cyan particles, a faint amber glow.",
         end_state="the skyline behind them has dissolved much further into the swirling galaxy of particles and the camera is slightly further back; the two tiny figures still stand on the floating fragment",
         motion="One continuous extreme wide shot that never cuts or moves closer: the two tiny figures stay tiny and "
                "still on the floating rooftop fragment while the skyline behind them slowly disintegrates into a "
                "swirling galaxy of particles; very slow drift backward. No close-ups, no other people, no interior."),
    dict(id="S41", anchor=True, t=214.28, world="real", xin="glitch", refs=[MAN],
         desc="遺忘幾多虛假幾多真相 — Reality, colder: from behind, he sits motionless facing a monitor that reads CYRUS · RUNNING.",
         prompt="Wide shot from directly behind a chair in a dark, bare apartment at night: the man from the reference "
                "image sits motionless in it, only the back of his head, his shoulders and the glowing pale cyan strap "
                "of his VR headset visible; in front of him a monitor shows a minimal pale cyan interface with the "
                "words \"CYRUS\" and \"RUNNING\"; dust hangs in the monitor light; rain on the window beside it, cold "
                "and still. His face and mouth are not visible.",
         end_state="the camera has crept slightly closer to him; the dust has drifted and the rain streaks have moved; the monitor still reads CYRUS RUNNING",
         motion="Static camera. Completely still; dust drifts through the monitor light; rain runs down the glass; "
                "the headset light strip pulses slowly."),
    dict(id="S42", anchor=True, t=220.53, world="sim", xin="white", refs=[MAN, WOMAN],
         desc="再次廝守 多麼苦也不肯鬆手 — They walk away together into the white, hand in hand, and do not let go.",
         prompt="Wide shot from behind of the man and the woman from the reference images walking slowly away "
                "together into a vast pale luminous white space, holding hands, her faded amber scarf the only colour, "
                "glowing particles drifting upward around them. Their hands are small in the frame.",
         end_state="they have walked further away into the white and are smaller in the frame, still holding hands, "
                   "and she has leaned her head against his shoulder as they walk",
         motion="Static camera. They walk slowly away into the white, hand in hand; she leans her head against his "
                "shoulder; particles drift upward around them. Nobody else enters the frame."),
    dict(id="S43", anchor=True, t=227.60, world="sim", xin="dissolve", refs=[],
         desc="停留在這分秒間 — The white void of the opening, now two particle silhouettes side by side. Pulse, fade.",
         prompt="An infinite pale white void with soft cyan haze, two faint translucent silhouettes of a man and a "
                "woman made of tiny glowing particles standing side by side holding hands in the distance, particles "
                "drifting. Minimal, vast, quiet.",
         end_state="the camera has pulled further back: the two particle silhouettes are smaller in the vast white void, still standing side by side holding hands",
         motion="Very slow pull-back; the two particle silhouettes stand still holding hands; particles drift."),
    dict(id="END", t=241.0, world="black", xin="dissolve", refs=[], card=True,
         desc="Black. 「賽勒斯的愛」 Hins Cheung — end card as the last notes fade."),
]

# English translations of each lyric line (simplified-Chinese key as in the LRC).
EN = {
    "停留在这分秒间": "Stay here, in this very second",
    "遗忘实际的界限": "Forget where the real world ends",
    "模拟让爱不会给 推翻": "In simulation, love can't be overturned",
    "模拟让爱不会给推翻": "In simulation, love can't be overturned",
    "错分的手该早已放开": "The hand I wrongly let go — I should have let it go long ago",
    "如今一再悔改": "Yet I keep repenting",
    "遗憾亦不可变改": "Regret can't change a thing",
    "你的好又充斥我脑海": "Your goodness floods my mind again",
    "偏偏当失去": "Only once you were gone",
    "才念旧不懂节哀": "did I long for the past, unable to grieve",
    "如若 潜入跨空间里面": "If I dive into a space beyond space",
    "还原甜蜜视线": "Restore the sweetness in your eyes",
    "移除残破缺点": "Remove every broken flaw",
    "我愿能以后 捉紧你的手": "I want, from now on, to hold your hand tight",
    "到没人世外 一起拥抱永久": "Somewhere beyond the world, to hold forever together",
    "从前讲好的给不到的我错失的": "What we promised, what I couldn't give, what I missed",
    "只盼亲手可挽救": "I only hope to save it with my own hands",
    "只盼可亲手挽救": "I only hope to save it with my own hands",
    "那对不起 不敢讲最终可开口": "That \"sorry\" I never dared say — at last I can say it",
    "同游在这分秒间": "Wandering together in this second",
    "从无聚散的界限": "Where meeting and parting don't exist",
    "模拟让爱不会给删减": "In simulation, love can't be cut",
    "共你约定新世界抱紧": "I promise you a new world, held tight",
    "如这隽永气氛": "Like this lasting air",
    "如幻象偏偏最真": "An illusion that feels the most real",
    "共你渡每一秒似永生": "Every second with you is like eternity",
    "编辑多一吻": "Edit in one more kiss",
    "让美梦数位里重温": "Relive the sweet dream in digits",
    "重造全部珍惜的片段": "Rebuild every moment I treasure",
    "人如何近或远": "However near or far we are",
    "仍留存这爱恋": "this love remains",
    "每句收于心中的句子可开口": "Every sentence kept in my heart can finally be spoken",
    "到异空间也好": "Even in another dimension",
    "疯癫的世界": "This mad world",
    "都不必看到": "I'd never have to see",
    "以后爱在虚无": "From now on, love lives in the void",
    "只需感觉你 多好": "All I need is to feel you — how good that is",
    "告别全宇宙 一起拥抱永久": "Farewell to the whole universe, hold forever together",
    "遗忘几多虚假几多真相 我只想": "Forget how much is false, how much is true — I only want",
    "失去的都可挽救": "everything I lost to be saved",
    "再次厮守 多么苦也不肯松手": "To be together again — however hard, I won't let go",
}


def load_lyrics():
    cc = opencc.OpenCC("s2hk")
    lines = []
    for raw in open(os.path.join(ROOT, "work", "lyrics.lrc"), encoding="utf-8"):
        m = re.match(r"\[(\d+):(\d+\.\d+)\](.*)", raw.strip())
        if not m or ":" in m.group(3):
            continue  # credits lines ("作词 : ...")
        t = int(m.group(1)) * 60 + float(m.group(2))
        zh = m.group(3).strip()
        lines.append(dict(t=round(t, 2), zh=cc.convert(zh).replace("裡", "裏"), en=EN[zh]))
    for i, l in enumerate(lines):
        nxt = lines[i + 1]["t"] if i + 1 < len(lines) else 241.0
        l["end"] = round(min(nxt - 0.15, l["t"] + 7.0), 2)
    return lines


def main():
    lyrics = load_lyrics()
    shots = []
    for i, s in enumerate(SHOTS):
        s = dict(s)
        s["end"] = SHOTS[i + 1]["t"] if i + 1 < len(SHOTS) else END
        s["dur"] = round(s["end"] - s["t"], 2)
        if "prompt" in s and not s.get("still"):
            s["full_prompt"] = f"{s['prompt']} {STYLE[s['world']]}{NO_TEXT}"
            s["video_prompt"] = s["motion"] + VIDEO_TAIL + (SIM_TAIL if s["world"] == "sim" else "")
            if s.get("end_state"):
                s["end_prompt"] = (f"The same shot as the first reference image a few seconds later: same camera "
                                   f"framing, same people, same clothing, same place and lighting. Now "
                                   f"{s['end_state']}. "
                                   f"{STYLE[s['world']]}{NO_TEXT}")
            # a little longer than the shot so transitions have handles; anchored clips stay short (they drift
            # less), and the edit slows them to fit when the shot is longer
            s["seconds"] = max(4, min(15, math.ceil(s["dur"] + 1.0)))
            if s.get("anchor"):
                s["seconds"] = min(s["seconds"], 5)
        s["lyrics"] = [l["zh"] for l in lyrics if s["t"] - 0.3 <= l["t"] < s["end"] - 0.3]
        shots.append(s)
    os.makedirs(os.path.join(ROOT, "work"), exist_ok=True)
    json.dump(dict(shots=shots, lyrics=lyrics, end=END), open(os.path.join(ROOT, "work", "shots.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)

    world_name = {"real": "Reality", "memory": "Flashback", "sim": "Simulation", "black": "—"}
    md = ["# 賽勒斯的愛 — Storyboard", "",
          f"{len(shots)} shots over {END:.0f} s. Generated by `scripts/storyboard.py`; do not edit by hand.", "",
          "World decides the grade: **Reality** is cold teal-grey with grain, **Flashback** is almost monochrome, "
          "**Simulation** is high-key ivory/cyan with bloom. `In` is the transition into the shot; `glitch` marks "
          "a crossing between worlds.", "",
          "| # | Time | Dur | World | In | Refs | Lyric | Picture |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in shots:
        mm = f"{int(s['t'] // 60)}:{s['t'] % 60:05.2f}"
        md.append(f"| {s['id']} | {mm} | {s['dur']:.1f}s | {world_name[s['world']]} | {s['xin']} | "
                  f"{', '.join(s['refs']) or '—'} | {' / '.join(s['lyrics']) or '—'} | {s['desc']} |")
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(shots)} shots, {len(lyrics)} lyric lines")


if __name__ == "__main__":
    main()
