# 賽勒斯的愛 (Cyrus's Love) — MV Concept

Song: Hins Cheung (張敬軒), "賽勒斯的愛". Lyrics by T-Rexx; music by SAMDELL and Amadeus Sögaard. Released 2022. Length 4:09, about 70 BPM.
Source audio: `assets/audio/张敬轩+-+赛勒斯的爱.mp3`. Lyric timings come from the published LRC (`work/lyrics.lrc`).

## What the song is about

A man ended a relationship he should never have ended ("錯分的手"). He regrets it every day, but the regret
cannot change anything ("遺憾亦不可變改"). He only learned how good she was after she was gone. So he does
what his era allows: he **dives into a simulated space and rebuilds her**. He restores the way she looked at
him and "removes the broken defects". Inside the simulation, time stops ("停留在這分秒間"). Partings stop
existing ("從無聚散的界限"). A love made of code "cannot be overturned" or "cut". He can edit in one more
kiss. Above all, he can finally say the **"對不起" (sorry)** he never dared say in real life.

By the bridge he has made his choice: let love live in the void. He no longer needs to see the mad real
world, because feeling her is enough. In the last chorus he says goodbye to "the whole universe". He no
longer cares what is real or fake. He only wants what he lost to be saved.
Then the song ends on the same three lines it started with. **It is a loop.**

Hins sings the virtual world in **falsetto** and the real world in **chest voice**. Listeners have noted
this, and it gives the MV its editing rule:

> **Chest voice → reality. Falsetto → the simulation.** The voice decides which world we are in.

### Emotional core

**A second chance that can only exist in a simulation is still a real apology.** The song does not
judge him. It is tender and a little frightening, the way it would feel to watch someone you love choose
a beautiful room with no door. Most viewers have an unsaid "sorry" of their own. The MV should make them
feel it, not lecture them about technology.

### Who is Cyrus?

The song never says. In the MV, **CYRUS is the name of the memory-reconstruction system**. It appears on
the interface, the headset, and the boot screen, and it is the "voice" that rebuilds her. The title
becomes "the love that Cyrus makes possible". The final shot leaves a second reading open: from the
outside, the man has become a pattern inside Cyrus too.

## Visual direction

The user's suggestion fits the song closely: **low saturation, cyber-metaverse, weaving between virtual and
real.** I kept it and made it more specific.

| | **Reality** (chest voice) | **Simulation** (falsetto) |
| --- | --- | --- |
| Place | A small high-rise flat in Hong Kong at night, wet streets, an MTR platform, rain | The same places, *reconstructed from his memory* |
| Light | Cold blue-grey, sodium spill, monitor glow, deep shadows | High-key and pale, pearl-white mist, soft bloom, slight overexposure |
| Colour | Desaturated teal-grey, crushed blacks | Almost monochrome ivory and pale cyan |
| Texture | Heavy film grain, rain streaks, handheld | Clean but **unfinished**: the edges of the world fall apart into wireframe, point clouds and drifting voxels, because he only remembers the middle of each scene |
| Camera | Static, or slow and heavy | Floating, weightless glides |

- **One accent colour: faded amber.** Her scarf, the sunset in the photo he keeps, and the warm light she
  gives off in the simulation. Everything else stays desaturated. Amber means *her*.
- **Border-crossing transitions:** datamosh smears, pixel-sorting, scan-line tears and a brief white-out
  when he puts the headset on or takes it off. These cuts fall where the vocal switches between chest
  voice and falsetto.
- **Recurring motifs**
  - **Hands.** In reality his hand closes on empty air. In the simulation he holds hers ("捉緊你的手").
  - **The unsaid sorry.** The real breakup happened on a rainy MTR platform. She walked away and he said
    nothing. In the simulation he rebuilds that exact platform and says it.
  - **Editing.** A translucent timeline UI: scrubbing, "remove defect" (cracks heal), and "insert frame"
    (a kiss that never happened, "編輯多一吻").
  - **The loop.** The first and last shots mirror each other.

## Story structure

| Time | Section | Voice | What we see |
| --- | --- | --- | --- |
| 0:00–0:15 | Intro "停留在這分秒間…" | falsetto | A white void. Particles form a woman's silhouette, then the frame glitches to black. Title. |
| 0:15–0:42 | Verse 1 "錯分的手…" | chest | Reality: rainy night flat, an old photo, the empty side of the bed, her mug. Flashback to the breakup on the MTR platform. |
| 0:42–0:58 | Pre-chorus "如若潛入跨空間…" | rising | He puts on the CYRUS headset. Boot screen. He dives: the room dissolves into data. |
| 0:58–1:27 | Chorus 1 | falsetto | The simulation: the same platform, pale and luminous. She turns around. Hands meet. "對不起" — he finally says it. |
| 1:27–2:08 | Verse 2 "同遊在這分秒間…" | mixed | Memory places rebuilt: the rooftop and the ferry at dusk. The edit UI. "編輯多一吻". Glitches appear at the edges. |
| 2:08–2:24 | "重造全部珍惜的片段…" | rising | Fragments are reassembled. A flicker of reality: his real body, slumped, the headset glowing. |
| 2:24–2:53 | Chorus 2 | falsetto | Brighter. Dancing on a rebuilt street at night. The real world intrudes more and more often. |
| 2:53–3:19 | Bridge "到異空間也好…" | chest→falsetto | His choice. The real city goes mad and silent around him. He sits in the chair and closes his eyes. |
| 3:19–3:47 | Final chorus "告別全宇宙…" | full | He walks into the white with her. The real flat empties out, and the screen reads RUNNING. |
| 3:47–4:09 | Outro (loop) | falsetto | The first shot again, now with two silhouettes. The light pulses once and goes to black. |

## Production method

1. **Character references.** Generate portraits of the man and the woman with `gw/gpt-image-2`. Every
   key frame passes them through the edits endpoint so the faces stay consistent.
2. **Key frames.** Generate one 16:9 still per shot from the storyboard prompts.
3. **Motion.** Animate each still with the Minimax H3 image-to-video endpoint (`I2VA`, `input_reference`).
   The prompts describe the camera move and subject action. Clips are 4–15 s long and deliver 2K where
   time allows.
4. **Edit and finish.** In Python with ffmpeg: cut clips to lyric and beat timing, apply a shared grade for
   each world (reality is cold and grainy; the simulation is high-key with bloom), add glitch transitions
   at world crossings, and add a minimal HUD and bilingual subtitles (Traditional Chinese + English). Mux
   with the original song.
