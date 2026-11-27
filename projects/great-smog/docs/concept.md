# 大烟雾 / The Great Smog — Concept

## The question

"London was once shrouded in a Great Smog; why did it claim thousands of lives?" The film answers in three
movements: **where the smoke came from** (coal, power stations, a windless anticyclone and an inversion lid),
**what the fog did** (five days, 5–9 December 1952, told through streets, a theatre, a cattle show, a hospital),
and **why it killed** (acid droplets in the lungs, the most vulnerable failing first, the death count). It
closes on the Clean Air Act 1956 and a line about today.

## What we took from the reference

The reference (`assets/reference/video_Vibe知识大赏｜《opus家族..._top_0_2.mp4`, 2:57) is a knowledge short
built from painted stills and on-screen text, with no narration:

| Element | Reference | This film |
|---|---|---|
| Pictures | Painterly, photoreal "digital oil" stills, slow 2.5D camera moves, gentle dissolves | gpt-image-2 stills, depth-map parallax, 0.9 s dissolves |
| Chapter marker | Gold hairline, spaced serif caps (`II CENTURY BCE`), small CJK caption | Same layout; the caps carry the date or place (`DECEMBER 5`, `EARL'S COURT`) |
| Subtitles | Centered CJK serif line with one coral keyword, star ornament on a rule, English italic below | Same, one highlighted keyword per line |
| Interludes | Cream ink-on-paper diagrams with a vermilion accent | Three cream cards: the inversion lid, the daily emissions, the weekly deaths |
| Arc | Bookended, title card early, quiet beat before the final swell | Title at 7.5 s; a near-silent tolling bell under the death chart; swell for the Clean Air Act |
| Music | Gentle cinematic piano arpeggios over strings and pad, ~112 BPM, tonal centre F | Original cue in the same idiom (see below) |

**What is new.** A procedural, depth-aware smog layer rolls through every street shot. It is thicker in the
distance, lit by the scene, yellow-brown rather than white, and its density per shot follows the five days. On
9 December the wind tears it away. A small day tracker (5–9 DEC) on the right edge replaces the reference's era
labels while the fog is down.

## Facts used

Kept to well-documented figures (Met Office case study, Ministry of Health 1954 report, later research):

- 5–9 December 1952; anticyclone and temperature inversion, no wind.
- Post-war Britain exported higher-grade coal; households burned low-grade, high-sulphur coal.
- Per day: ~1,000 t smoke particles, ~370 t sulphur dioxide, which in the fog formed sulphuric acid (the Met
  Office estimate is ~800 t).
- Sadler's Wells *La Traviata* abandoned; Smithfield Show cattle at Earl's Court in distress; bus conductors
  walking ahead with flares; undertakers short of coffins.
- Greater London deaths, week ending 13 December: 4,703, against 1,852 in the same week of 1951.
- Government estimate ~4,000 deaths; later research estimates up to ~12,000, counting the months after.
- Clean Air Act 1956: smokeless zones, power stations moved out of city centres.
- Today: WHO estimates ~7 million premature deaths a year from air pollution.

## Music and sound

**Score.** This is an original cue in `scripts/audio.py`, rendered note by note with the FluidR3 GM soundfont
and given a large hall reverb. It uses the reference's language: piano eighth-note arpeggios, strings, cello,
pad and choir, with tonal centre F. It runs slightly slower (104 BPM) and mostly in F minor. It begins as a
city waltz of Fm–Db–Ab–Eb, thins to a low piano when the wind dies, and turns glassy (glockenspiel) for the
inversion card. A Neapolitan Gb colour builds through the body and coffin shots. The cue then drops to a single
tubular bell under the death chart and lifts into a major-key swell for the Clean Air Act. It settles into a
quiet coda under the gas lamp.

**Sound design.** Everything is procedural: distant 1950s traffic, coal fire crackle, coal pouring into a coal
hole, a Thames foghorn, a bus engine idling, footsteps, synthesized coughs (sparse in the street, dense in the
ward), theatre murmur, cattle, laboured breathing with a heartbeat, a mantel clock, an undertaker's hammer, a
church bell toll, the wind gust that lifts the fog, birds for today, paper rustles for the cards. A heavily
damped reverb keeps it all muffled, the way fog deadens a city.
