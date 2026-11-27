# 地下之城 / The City Beneath — Concept

## The question

"Deep underground, a city capable of housing thousands lies hidden." The film tells the story of
Derinkuyu in Cappadocia, central Turkey. It is framed by the 1963 rediscovery: a man knocks through a
wall of his house, feels cold air, and finds a stairway down. Between those two moments the film
answers three questions in order. How was it dug (soft volcanic tuff, generations of hand carving)?
How did people live in it (stables, presses, storerooms, kitchen, ventilation, wells, hall, church)?
And why did they need it (raids on the open plateau, and a refuge sealed by rolling stone doors)?

## What we took from the reference

The reference (`assets/reference/video_Vibe知识大赏｜《opus家族..._top_0_2.mp4`, 2:57) is a knowledge
short made from painted stills and on-screen text, with no narration:

| Element | Reference | This film |
|---|---|---|
| Pictures | Painterly, photoreal "digital oil" stills, slow 2.5D camera moves, gentle dissolves | Same: gpt-image-2 stills, depth-map parallax, 0.9 s dissolves |
| Palette | Warm cave ochre opening (hand paintings by firelight), amber interiors | Lamp-lit honey tuff throughout; cool daylight only through shafts |
| Chapter marker | Gold hairline, spaced serif caps (`II CENTURY BCE`), small CJK caption | Same; the caps carry the era or the depth (`–55 M`) |
| Subtitles | Centered CJK serif line with one coral keyword, star ornament on a rule, English italic below | Same, one highlighted keyword per line |
| Interludes | Cream ink-on-paper diagrams with a vermilion accent and a vertical title with seal (家谱) | Three cream cards: the 85 m cross-section, the breathing city (airflow + 13 °C), the rolling stone door (500 kg) |
| Arc | Bookended (cave wall opens and closes), title card early, quiet beat before the final swell | Bookended by the wall and the plateau; title at 14 s; "the city sleeps" quiet beat before the rediscovery swell |
| Music | Gentle cinematic piano arpeggios over strings and pad, ~112 BPM, tonal centre F | Original cue in the same idiom, coloured for Anatolia (see below) |

One addition from the companion piece `projects/deep-dive`: a thin gauge on the right edge
reads metres below ground while we descend level by level, and counts back up to 0 in the last shot.

Two recurring characters keep the film human. A Byzantine-era village girl in a vermilion headscarf
appears in the stable, the hall, the evacuation and the long wait. The 1963 man opens and closes the
story. Both come from generated reference sheets (`work/refs/`), so every shot with them goes through
the edits endpoint.

## Story arc (197 s)

1. **The wall (0–20 s).** 1963: a sledgehammer, cold air, a stairway down; title.
2. **Tuff (20–41 s).** The Cappadocian plateau and Erciyes volcano; soft rock that hardens in air;
   generations digging and hauling rubble up a shaft.
3. **The levels (41–114 s).** Cross-section card (about 85 m deep, "a skyscraper turned upside
   down"), then down level by level: stables (–5 m), vaulted hall (–10 m), presses (–15 m),
   storerooms (–20 m), kitchen (–30 m), ventilation shaft (–40 m), the breathing-city card,
   wells that never reach the surface (–55 m), and the cross-shaped church at –85 m.
4. **Refuge (114–164 s).** Raiders on the plain at dusk; the village vanishes underground; the
   rolling stone door and its card; a raider forced to stoop through the narrow passages; families
   waiting in the dark; the tunnel said to lead toward Kaymaklı.
5. **Sleep and return (164–197 s).** 1923, the city empties; 1963, the man stands in the dark with his
   lantern; looking up the main shaft into morning light ("not to escape the world, but to survive
   its worst years"); end card over the plateau.

Facts stick to widely cited figures and say "about", "may" or "is said to" where sources differ:
about 85 m deep with roughly 18 levels, of which 8 are open today (the cross-section shows those 8);
more than 50 ventilation shafts; around 13 °C year round; rolling doors of up to 500 kg and 1–1.5 m
across, movable only from inside; capacity estimates up to about 20,000 people with livestock;
earliest digging possibly from around the 8th–7th century BCE (Phrygian period), with major expansion
in the Byzantine era (780–1180 CE raids); an approximately 8 km tunnel reportedly toward Kaymaklı;
more than 200 underground settlements in Cappadocia; the last users left in 1923 (the population
exchange); rediscovered in 1963 during a house renovation.

## Music and sound

**Score.** An original cue written note by note in `scripts/audio.py` and rendered with the FluidR3
GM soundfont, then given a large hall reverb. It stays in F at 112 BPM to match the reference, with
piano eighth-note arpeggios throughout. Strings, cello, pad and choir enter as we go deeper. For
Anatolia it adds a breathy ney-like flute phrase that leans on the Phrygian G-flat (the flat second
over F), and the raid section adds a frame-drum doum–tek pulse with timpani over an F minor /
G-flat / E-flat minor progression. The music thins to sparse low piano for the long wait, then to a
single celesta note while the city sleeps. The full ensemble, with the flute melody, returns for
the 1963 rediscovery and the light at the top of the shaft, then fades into a coda. Section
boundaries land on story beats, and bars stretch slightly so they line up exactly.

**Sound design.** All of it is synthesized procedurally: sledgehammer blows and crumbling plaster,
a cold wind gust from the hole, iron chisel strikes, rope creak and rubble, goat bells, kitchen
fire, the wind moaning down the shafts, a bucket in the well, murmuring voices in the hall, galloping
hooves and a village bell, many footsteps on stone stairs, the grinding roll and thud of the stone
door, a torch, and paper rustles for the cards. Each underground space has a low stone room tone,
with sparse water drips in the caves.
