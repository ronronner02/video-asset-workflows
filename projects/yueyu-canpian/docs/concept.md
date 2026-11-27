# 粵語殘片 (Faded Cantonese Reel) — MV Concept

Song: Eason Chan, "粵語殘片" (lyrics: Chow Pok-yin; music: CY Kong / Eason Chan), 4:36.

## What the song is about

A man in his thirties is clearing out his flat to move. In the mess he finds his old
white summer school shirt with a ketchup stain next to the school badge. The stain sends him
back to his first date. He was a shaking, clumsy teenager. In a fast-food restaurant he
squirted sauce everywhere, and she quickly handed him napkins and wiped his shirt. That one
brush of her hand felt like the biggest event in the world.

The title means the late-night reruns of old black-and-white Cantonese films on Hong Kong TV:
scratched, faded, a bit silly, and still loved. That is how he sees the memory now. The
embarrassment has turned into a warm story. The point of the song is not regret for the girl.
It mourns a kind of heartbeat that cannot be felt twice. Every later love hit "a little
shallower". He wonders whether she is well, who she married, and whether she ever thinks of
"that ugly kid". In the end he packs the shirt into a box and lets the memory "become
history". He will only see her again if fate allows it.

Emotional core: **the gap between a ridiculous, ordinary moment and how precious it becomes
once it can never happen again.** The tone is tender and wry, not tragic.

## Why the Chungking Express direction (not the painterly one)

- The song is literally about watching your past as an **old Hong Kong film**. A cinematic,
  Hong Kong film language *is* the song's metaphor. The painterly cartoon style suits a
  fable-like song like 《我不難過》, but here it would lose that idea.
- Chungking Express is built from the same things: a snack bar, uniforms, someone cleaning
  out an apartment, memory and expiry dates, missed chances in a crowd.
- WKW's visual grammar maps cleanly onto the song's two times:
  - **Present (2006):** cold blue-cyan, still and quiet. A man alone with boxes.
  - **Memory (1990s):** saturated fluorescent green + sodium orange, handheld, step-printed
    smears. It is noisy and alive.
  - **"Faded midnight reel":** the memory replayed on a CRT TV. It is sepia, scratched and
    flickering. The film grows warmer as it fades.
- **Ketchup red** is the one colour thread across all three: the stain, the sauce packet, the
  red umbrella, the neon.

## Structure

| Time | Section | Visual movement |
| --- | --- | --- |
| 0:00–0:14 | Intro | Dawn over Hong Kong, an empty flat, boxes. Old-film title card. |
| 0:14–0:43 | Verse 1 | Moving-day chaos → the shirt → the stain. The window light turns green. |
| 0:43–1:24 | Verse 1b | First date: waiting, shaking hands, the sauce explosion, napkins, the touch. |
| 1:24–1:52 | Chorus 1 | Night, CRT TV: the memory as a faded reel. He laughs. Running in neon rain. |
| 1:52–2:05 | Interlude | Closing time at the snack bar; the man at the window; the clock. |
| 2:05–2:45 | Verse 2 | Later loves blur by (step-printed). Each one "shallower". He imagines her now. |
| 2:45–3:15 | Chorus 2 | The reel again; dawn rooftop; Star Ferry at night pulling away. |
| 3:15–3:26 | "Hu…" | Her looking back under the red umbrella; sunrise across the empty room. |
| 3:26–3:43 | Bridge | Movers, the van. He folds the shirt and boxes it. The TV switches off. |
| 3:43–4:12 | Final chorus | The flat is empty. He steps into the crowd and passes a woman — is it her? |
| 4:12–4:36 | Outro | The same snack-bar corner today, empty table. 「劇終」. |

## Production method

1. 16:9 key frames are generated with `gw/gpt-image-2`. Character-locked reference
   portraits (boy, girl, adult man) are passed through the edits endpoint for consistency.
2. Each still is animated as 2.5D. A Depth-Anything V2 depth map drives parallax for
   push-ins, drifts and pans, plus handheld shake. WKW-style **step-printing** (frame
   hold + smear) is used on the memory and crowd shots.
3. Per-era colour grades, halation, film grain, gate weave, vignette and flicker are
   applied, plus a CRT treatment for the "midnight reel" shots.
4. Bilingual subtitles in the classic Hong Kong film style (Traditional Chinese + English).
   Cuts are timed to the lyric lines.
