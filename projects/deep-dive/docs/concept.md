# 深渊 / Six Thousand Meters Down — Concept

## The question

"What would we see if we dove 6,000 meters into the ocean?" The film answers it as one continuous
descent in a crewed submersible, from sunrise on the surface to the abyssal plain, then turns the
lights off. Six thousand meters is not an arbitrary target. It is roughly the depth where most of the
world's seafloor lies, so reaching it means seeing what most of the planet's surface looks like.

## What we took from the reference

The reference (`assets/reference/video_Vibe知识大赏｜《opus家族..._top_0_2.mp4`, 2:57) is a knowledge
short built from painted stills and on-screen text, with no narration:

| Element | Reference | This film |
|---|---|---|
| Pictures | Painterly, photoreal "digital oil" stills, slow 2.5D camera moves, gentle dissolves | Same: gpt-image-2 stills, depth-map parallax, 0.9 s dissolves |
| Chapter marker | Gold hairline, spaced serif caps (`II CENTURY BCE`), small CJK caption | Same layout; the caps carry the depth (`1,000 M`) |
| Subtitles | Centered CJK serif line with one coral keyword, small star ornament on a rule, English italic below | Same, with one highlighted keyword per line |
| Interludes | Cream ink-on-paper diagrams (I Ching, punch cards, family tree) with a vermilion accent | Two cream cards: the five ocean zones and the 6,000 m pressure |
| Arc | Bookended (cave wall opens and closes), title card early, quiet beat before the final swell | Bookended by the surface; title at 7 s; "lights off" silence before the reprise |
| Music | Gentle cinematic piano arpeggios over strings and pad, ~112 BPM, tonal centre F, mostly harmonic, quiet breakdown near the end | Original cue in the same idiom (see below) |

One addition the reference does not have: a thin depth gauge on the right edge that tracks the
descent continuously. It anchors every creature to a depth without extra text.

## Story arc (201 s)

1. **Surface (0–20 s).** Sunlight, the title, the submersible lifted off the mother ship.
2. **Sunlight zone (20–41 s).** Red disappears first; sardine bait ball and whale shark.
3. **Twilight zone (41–69 s).** Sunlight runs out at 200 m; zones card; vertical migration,
   barreleye, vampire squid.
4. **Midnight zone (69–103 s).** Floodlights on at 1,000 m; bioluminescence, anglerfish,
   sperm whale vs giant squid, dumbo octopus.
5. **Oases (103–124 s).** Black smoker and tube worms (chemosynthesis), whale fall.
6. **Abyss (124–158 s).** Marine snow, sea pigs, tripod fish, manganese nodules, touchdown at 6,000 m.
7. **The weight and the dark (158–174 s).** Pressure card; all lights off, then a single
   bioluminescent spark.
8. **Beyond and back (174–201 s).** The trench drops on to 11,000 m; ascent with the line
   "our maps of Mars are sharper than our maps of our own seafloor"; end card over the surface.

Facts are kept to well-established figures: 71% ocean cover, ~3,700 m average depth, 200 m and
1,000 m light boundaries, ~600 kg/cm² (≈600 atm) at 6,000 m, ~400 °C vent fluid, hadal trenches to
~11,000 m, and roughly three quarters of midwater animals being bioluminescent.

## Music and sound

**Score.** An original cue written note by note in `scripts/audio.py` and rendered with the
FluidR3 GM soundfont, then given a large hall reverb. It stays in F (Db–Ab–Eb–Fm colours, as
in the reference) at 112 BPM. Piano eighth-note arpeggios run throughout. Strings, cello, pad, choir,
glockenspiel and timpani enter as the dive deepens. The progression darkens to F minor in the
twilight and takes a Neapolitan Gb colour for the pressure of the abyss. It lifts at touchdown and
drops to a single celesta note when the lights go off. The full ensemble returns for the trench
and ascent, then thins to a coda. Section boundaries land on story beats, and bars are stretched
slightly so they line up exactly.

**Sound design.** All of it is synthesized procedurally: surface waves, bubbles, a crane winch and
splash, the descent whoosh, low pressure rumble with hull creaks, a sonar ping whose pitch falls with
depth, floodlight relays switching on and off, bioluminescent shimmer, sperm whale clicks, a whale
moan, the vent roar, the silt-cloud landing thud and paper rustles for the cards. Each shot also gets
an ambience bed that cross-fades with the picture.
