"""Shot list for 《大桔 · NEON》: the 开心大桔 cat Daju dances the climax of A2O LITE's "NEON".

Writes work/shots.json and docs/storyboard.md.

Music: the stage recording, 44.81 s -> 81.76 s (ten 8-count phrases at 130 BPM: pre-chorus, rap, chorus,
post-chorus) plus a held final pose. Times in the shot list are beats from the cut start (one beat = 0.4617 s).

Structure
  master  M01-M10: one continuous take, one clip per 8-count phrase. M01 comes from the character sheets
          (Ref2VA); every later clip starts on the previous clip's last frame (Hybrid: frame + sheets), so pose,
          stage and light run on without a jump. Each 5 s clip plays over one 3.69 s phrase (about 1.35x),
          retimed so its hits land on beats.
  insert  I01-I05: close-ups cut over the master on accents, the way a broadcast cuts to a close camera while the
          dance continues. Each starts from a zoomed crop of the master frame at its cut-in beat (Hybrid), so pose,
          stage and light match at the cut. (Ref2VA with a stage frame as an extra reference copied that frame's
          wide composition and ignored the close-up framing.)
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 0.4617
SONG_T0 = 44.81          # cut start in the stage recording (bar 1 of the pre-chorus)
PHRASE = 8               # beats per master clip

LOOK = ("High-end 3D animated feature film, Pixar-quality CG render, cinematic stage lighting, crisp detail, "
        "smooth fluid animation, vertical 9:16 framing. ")
DAJU = ("the chubby orange cartoon cat Daju exactly as in the reference images: big round head, cream muzzle, huge "
        "glossy dark brown, almost black eyes with white sparkles, clean stylized cartoon fur on the face (no realistic "
        "tabby texture, no eyebrows), black beanie with orange-framed ski goggles on top and a short orange brim at the back, "
        "orange DAJU utility jacket with black shoulder panels and two buckled chest pockets, black cargo shorts, "
        "chunky white-and-orange sneakers, striped orange tail")
STAGE = ("a futuristic neon K-pop stage: glossy black mirror floor, tall magenta and cyan neon tube chevrons and "
         "hexagon frames behind him (abstract shapes only, no letters), spotlight beams through light haze, warm orange rim light on the cat")
TAIL = (" His expression stays cheerful and bright (big happy smile, round eyes, no frowning, no eyebrows). "
        "Daju is the only character. He never talks; no lip-sync. No text, no subtitles, no logos added, "
        "no scene cut.")
CHAIN = (" Continuous shot from the first frame: same stage, same lighting, same character. ")

# id, start beat, beats, section, lyric, camera, choreography (reference move in the stage video), prompt body
MASTER = [
    ("M01", 0, "Pre-chorus", "Here we come / here the drum",
     "Wide, full body, low camera; slow pull-back as he advances",
     "Swagger walk-in, stop in a wide stance and point both paws at the lens (stage 46.8 s)",
     "The stage starts dark; neon tubes snap on one by one behind him. Daju struts toward the camera with a "
     "bouncy swagger, shoulders rolling on every step, then stops in a wide stance, bends his knees and points "
     "both paws straight at the camera with a big bright happy grin. Low camera, full body, the camera slowly pulls back as "
     "he advances."),
    ("M02", 8, "Pre-chorus", "Hit the ground run / they ain't never seen another one",
     "Medium-wide, static, slight push-in",
     "Drum-hit poses: open paws beside the face, side punch with a hip pop, tuck jump, land wide (49.0-51.3 s)",
     "Daju hits a sharp new pose on every drum hit: both paws snap up beside his face with palms open, then a "
     "punch out to the side with a hip pop, then a jump with knees tucked, landing in a wide stance with a "
     "stomp. Fast, snappy, high energy. The camera holds full body and pushes in a little."),
    ("M03", 16, "Rap", "지켜봐 난 Zalpha / 갈라진 new gen",
     "Medium-wide, slow arc to the left",
     "Turns his back, paws on hips, hip sway left-right with the tail swishing (55.5-56.6 s)",
     "Daju spins around to show his back to the camera, plants both paws on his hips and sways his hips left and "
     "right on the beat, his striped tail swishing with each sway, his head bobbing. The camera arcs slowly to the "
     "left behind him, full body."),
    ("M04", 24, "Rap / build", "(rap into the chorus)",
     "Push in to a medium shot, then hold",
     "Look back over the shoulder, spin to face front, paw sweep over the head, sink into a low crouch (57.5-59.0 s)",
     "Daju looks back over his shoulder at the camera with a playful happy smile, spins around to face front, sweeps one paw "
     "up over his head in a wide arc, then sinks down into a low crouch with both paws on his knees, coiled and "
     "ready to explode. The neon lights dim and pulse. The camera pushes in to a medium shot and then pulls back "
     "to show his whole body."),
    ("M05", 32, "Chorus", "We are neon and beyond / see the sparkles in our stones",
     "Wide, camera pulls back fast as he springs up",
     "Signature chorus groove: lean left with both arms swinging across to the left, bounce, mirror right (60.6-62.0 s)",
     "Daju springs up out of the crouch and every neon light on the stage blazes on. He leans his whole body to "
     "the left and swings both arms across to the left with elbows sharp, bounces twice on bent knees, then whips "
     "to the right and swings both arms to the right, bouncing again, big, fast and on the beat. The camera pulls "
     "back to a wide full-body shot."),
    ("M06", 40, "Chorus", "다시 불 붙여 무지갯빛의 불",
     "Camera pushes in from wide to a closer full-body shot",
     "Arm-swing groove travelling forward, alternating sides, big and fast (64.4 s)",
     "Daju dances hard and fast, full of power: he marches forward toward the camera with big bouncy steps, on "
     "every step swinging both arms all the way across his body, left then right, his whole upper body twisting "
     "with each swing, knees pumping, tail whipping side to side, then a quick hop with both fists punching up. "
     "Big, wide, energetic movements that fill the frame. The camera pushes in quickly from the wide shot to a "
     "closer full-body shot, Daju large in frame."),
    ("M07", 48, "Chorus", "We are neon and beyond / see me in a different form",
     "Arc back to the front, medium-wide",
     "One paw over the head with the elbow up, body roll down and up (69.3-71.0 s)",
     "Daju throws one paw up over his head with the elbow pointing up, does a smooth body roll down and back up, "
     "then switches paws and rolls again, hips swaying. The camera arcs back around to face him from the front, "
     "full body."),
    ("M08", 56, "Chorus", "날개 펼쳐 모두 눈치 못 채게",
     "Medium-wide, static",
     "Paws crossed in an X in front of the face, fling open; hop with arms bent overhead (72.2-72.9 s)",
     "Daju crosses both paws in an X in front of his face, then flings them open wide, then hops up with both "
     "arms bent above his head and lands with bent knees, then again. Snappy and bouncy. The camera holds a "
     "full-body shot."),
    ("M09", 64, "Post-chorus", "Flashing neon",
     "Wide, handheld energy, slight push-in",
     "Shoulder shimmy and stomping side steps (75.0-79.6 s)",
     "The neon lights start flashing on and off in rhythm. Daju shimmies his shoulders fast, then stomps side "
     "steps left and right with his paws pumping down by his hips, grinning. The camera pushes in slowly, full "
     "body."),
    ("M10", 72, "Post-chorus", "Flashing neon ... neon",
     "Medium-wide, camera pulls back",
     "Head whip down and up, spin on the spot, finish facing front (76.6, 80.4 s)",
     "Daju whips his head down and back up so his goggles flash, does a quick full spin on the spot, and finishes "
     "facing the camera in a wide stance with one paw raised. The camera pulls back slightly, full body."),
]

# id, start beat, beats, cut over, camera, move, prompt body
INSERTS = [
    ("I01", 6, 2, "M01", "Macro, low on the floor",
     "Sneakers stomping on the floor, the floor lights ripple out (accent before 'Hit the ground run')",
     "Extreme low close-up at floor level: Daju's chunky white-and-orange sneakers stomp down twice on the glossy "
     "black floor, each stomp sending a ring of orange and cyan light rippling out across the floor, the end of "
     "his striped tail swishing behind. Only his shorts, legs and sneakers are in frame."),
    ("I02", 28, 2, "M04", "Close-up, three-quarter",
     "Glance over the shoulder, goggles flash (rap, 57.5 s)",
     "Medium close-up from the waist up, the whole beanie and goggles in frame with space above: Daju turns his head over his shoulder to look into the camera with a playful, "
     "happy smile, a spotlight sweeps across and makes the lenses of his goggles flash."),
    ("I03", 44, 2, "M06", "Close-up, low angle",
     "Pure joy in the middle of the groove (chorus)",
     "Low-angle medium close-up from the waist up, the whole beanie and goggles in frame: Daju bobs to the beat with a huge open-mouthed laugh of pure joy, "
     "arms swinging in and out of frame, neon light bars flaring behind him."),
    ("I04", 56, 3, "M08", "Close-up, frontal",
     "Paws cross in an X in front of the face and fling open (72.2 s)",
     "Frontal medium close-up from the waist up, the whole beanie and goggles in frame: Daju crosses both paws in an X in front of his face, holds for a beat, "
     "then flings them open wide to reveal a dazzling grin, neon light flaring behind him."),
    ("I05", 79, 4, "M10", "Close-up, frontal; holds into the end card",
     "Ending pose: V-sign over one eye, wink (81.2 s)",
     "Frontal medium close-up from the waist up, the whole beanie and goggles in frame with space above: Daju whips his head to the side, then turns to the camera and snaps "
     "one paw into a V-sign held over his right eye, winks with the other eye and grins confidently, and holds "
     "the pose still."),
]


def master_prompt(m, first):
    lead = LOOK + f"On {STAGE}. " + (f"{DAJU[0].upper() + DAJU[1:]}. " if first else
                                    f"{CHAIN}{DAJU[0].upper() + DAJU[1:]} keeps dancing. ")
    return lead + m[6] + TAIL


def insert_prompt(i):
    return (LOOK + "Continuous shot from the first frame, a close camera on the same moment: same stage, same "
            f"lighting, same character. {DAJU[0].upper() + DAJU[1:]}. " + i[6] + TAIL)


def main():
    shots = []
    for k, m in enumerate(MASTER):
        sid, b, sec, lyric, cam, move, _ = m
        shots.append(dict(id=sid, kind="master", beat=b, beats=PHRASE, section=sec, lyric=lyric, camera=cam,
                          move=move, seconds=5, mode="Ref2VA" if k == 0 else "Hybrid",
                          chain_from=None if k == 0 else MASTER[k - 1][0], prompt=master_prompt(m, k == 0)))
    for i in INSERTS:
        sid, b, n, over, cam, move, _ = i
        shots.append(dict(id=sid, kind="insert", beat=b, beats=n, over=over, camera=cam, move=move, seconds=5,
                          mode="Hybrid", crop="feet" if sid == "I01" else "waist", prompt=insert_prompt(i)))
    for s in shots:
        s["t"] = round(s["beat"] * BEAT, 3)
        s["song_t"] = round(SONG_T0 + s["t"], 3)
    total = 80 * BEAT
    os.makedirs(os.path.join(ROOT, "work"), exist_ok=True)
    json.dump(dict(beat=BEAT, song_t0=SONG_T0, beats=80, end_hold=1.6, shots=shots),
              open(os.path.join(ROOT, "work", "shots.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_md(shots, total)
    print(f"{len(shots)} shots, music {total:.2f} s + hold")


def ts(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def write_md(shots, total):
    md = ["# 大桔 · NEON: storyboard", "",
          "开心大桔's cat **Daju** (大桔) dances the climax of A2O LITE's *NEON* on a neon stage, as a 3D-animated "
          "vertical video (1080×1920) for Douyin and Xiaohongshu.", "",
          "## Concept", "",
          "- **Music:** the stage recording from 0:44.81 to 1:21.76. That is the pre-chorus (*Here we come… hit the "
          "ground run*), the rap (*Zalpha / new gen*), the full chorus (*We are neon and beyond*) and the post-chorus "
          "(*Flashing neon*): ten 8-counts at 130 BPM, 36.9 s. The video closes on a 1.6 s hold of the final pose with "
          "the brand end card.",
          "- **Look:** Daju is rendered as a high-end 3D animated character, generated from the IP manual's design "
          "sheet so that the beanie, goggles, DAJU jacket, cargo shorts, sneakers and striped tail stay on model. The "
          "stage takes A2O LITE's sci-fi set (white arches, magenta and cyan neon) and adds the brand's tangerine "
          "orange as a rim light on Daju.",
          "- **Choreography:** each phrase uses the move the group dances at that point on stage (timestamps in the "
          "table), adapted to Daju's short limbs and big head. The adapted moves are bounces, arm swings, hip sways, "
          "poses and jumps rather than deep lunges.",
          "- **Continuity:** the ten phrases are one continuous take. Each clip starts on the last frame of the one "
          "before, so the pose, stage and light never jump. The camera moves inside the take (pull-backs, arcs, "
          "push-ins) for variety. Five close-ups are cut over the take on accents, the way a music-show broadcast "
          "cuts to a close camera while the dance goes on. Each close-up starts from a zoomed crop of the take at "
          "the beat where it cuts in, so it continues the same pose on the same stage.",
          "- **Beat sync:** cuts land on beats. Each phrase clip is retimed so that its motion hits (the frames where "
          "a move stops sharply) land on beats, with the clip's two ends kept fixed so the chain stays seamless. "
          "The light also follows the music: a glow pulse on kicks, a zoom punch on the *hit the ground run* drum "
          "hits, a chorus light burst, and white strobes on every beat of *Flashing neon*.",
          "- **Branding:** the end card freezes the V-sign wink and lights the 开心大桔 logo (from the manual) as a "
          "neon sign, with a small *Music: A2O LITE《NEON》* credit. The generated footage carries no text.", "",
          "## Timeline", "",
          "| Shot | Time | Beats | Section | Lyric | Camera | Move (stage ref) |",
          "|---|---|---|---|---|---|---|"]
    for s in sorted(shots, key=lambda s: (s["beat"], s["kind"] != "master")):
        tag = s["id"] if s["kind"] == "master" else f"↳ {s['id']} (over {s['over']})"
        md.append(f"| {tag} | {ts(s['t'])}–{ts(s['t'] + s['beats'] * BEAT)} | {s['beats']} | "
                  f"{s.get('section', '')} | {s.get('lyric', '')} | {s['camera']} | {s['move']} |")
    md.append(f"| END | {ts(total)}–{ts(total + 1.6)} | | End card | | Freeze on I05 | Neon 开心大桔 logo lights up |")
    md += ["", "## Prompts", ""]
    for s in shots:
        src = ("character sheets (Ref2VA)" if s["mode"] == "Ref2VA" and s["kind"] == "master" else
               f"last frame of {s['chain_from']} + character sheets (Hybrid)" if s["kind"] == "master" else
               f"a {s.get('crop')} crop of {s.get('over')} at its cut-in beat + character sheets (Hybrid)")
        md += [f"### {s['id']} · {ts(s['t'])}", "", f"- **Source:** {src}, 5 s generated, 9:16",
               f"- **Prompt:** {s['prompt']}", ""]
    open(os.path.join(ROOT, "docs", "storyboard.md"), "w", encoding="utf-8").write("\n".join(md))


if __name__ == "__main__":
    main()
