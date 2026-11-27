# 世一（不可一世）(The One For U) — MV Concept

Song: MC 張天賦 (MC Cheung Tinfu) feat. Kiri T, "世一（不可一世）", the duet version on *This is MC (Deluxe)* (2023).
Lyrics by 黃偉文 (Wyman Wong); music by 馮允謙, 陳考威, JNYBeatz and Kiri T. Length 4:21, about 143 BPM.
Source audio: `assets/audio/MC+张天赋&amp;amp;Kiri+T+-+世一（不可一世）.mp3`. Lyric timings come from a published LRC
(`work/lyrics.lrc`), checked against this file.

## What the song is about

「世一」 is Hong Kong slang for "number one in the world". People use it for athletes, for food, for anything.
Wyman Wong's lyric takes this boast and turns it into a vow.

- **He never wanted a trophy.** Being ranked first is a burden ("被封榜首 很難負荷"), because everyone wants to
  knock you down. He is content with an ordinary life and has never wanted any championship
  ("從未要冠軍的什麼").
- **The one ranking he will fight for is "the one who loves you most".** For that he breaks the humility his
  parents taught him: "愛你 非要第一 不可". The duet's title, 不可一世 ("arrogant beyond measure"), is a pun on
  this line: he insists on being *number one*, and on nothing else.
- **He became better for her.** He learned to be good at things only so he would not let her down
  ("才學做達人 唯求沒有辜負你"). When the world turns into a whirlpool he will carry her through it, light
  and easy.
- **Kiri T answers, and she is not convinced.** Her verse (1:45–2:22) is the partner's point of view. "世一"
  is a trendy word, and buzzwords used carelessly have "the form but not the spirit" ("有形無神"). Is he
  just following the trend? "I wish you really mean it." Then the turn: "其實我 好想信吧" (honestly, I want
  to believe it). She asks him to make good on these cheesy words one day.
- **The bridge raises the stakes past reason.** He is a take-it-easy person who rarely gets excited about
  anything ("我性格注重養生"). She is the only thing that gives him a competitive spirit, enough to soar
  up to the moon and sing love songs there.
- **The last chorus outgrows the planet.** "世界太細了 請頒個宇一給我": the world is too small, so give him
  "number one in the universe". Heaven favours him and sends a star to shine on him. The final image the
  lyric gives us: **"明明極黑的我 能鍍金只因你"**. He is plainly a nobody, "pitch dark", and he is gilded
  only because she chose him.

### Emotional core

**The only trophy that matters is handed to you by one person.** The song is warm and self-mocking. A
shy, ordinary man borrows the language of champions and ceremonies, which he has no use for, to say a
simple thing. The joke is that he means it. The MV should make viewers smile at the grandiosity and then
feel the sincerity underneath: being chosen by someone is the greatest honour an ordinary life gets.

## Visual direction: "The world's smallest award ceremony"

The MV stages love as an **awards ceremony that takes place in ordinary life**. Two fictional leads (not
likenesses of the singers):

- **Him.** An ordinary, slightly shy young Hong Kong man in his late twenties. Messy black hair, a plain navy
  work jacket over a white T-shirt. Nobody notices him.
- **Her.** A bright young woman in her late twenties with a short bob and a mustard-yellow cardigan. She is
  playful, a little sceptical, and has a sharp sense of humour.

The recurring prop is **a homemade medal**: a bottle cap wrapped in gold foil on a red ribbon. She hangs it
on him in the first chorus. It is the only gold he ever earns, and by the end it outshines everything.

### Three looks

| Look | When | Grade |
| --- | --- | --- |
| **Everyday** | Verses: Hong Kong streets, MTR, cha chaan teng, a tiny flat | Warm 35mm film, Kodak Portra palette: soft daylight, cream, teal shadows, gentle grain |
| **Ceremony** | Choruses: the same everyday places turned into award stages | Theatrical spotlight, warm gold and deep red, drifting gold confetti, lens flares |
| **Cosmos** | Bridge and final chorus: the moon, the star, "宇一" | Deep navy night, gold starlight, fireworks |

**Editing rule:** each chorus line "請頒個世一給我" cuts from an everyday moment to the same place lit as a
stage. The world never changes. Only the light does, because she is looking at him.

### Story structure

1. **Intro (0:00–0:18): "Everyone's a champion."** A Hong Kong morning rush: crowds race. A shop window is
   full of cheap gold trophies. He is the one person walking slowly.
2. **Verse 1 (0:18–0:58): "I never wanted to be first."** He loses races he never joined: the last seat on
   the minibus, the queue. He doesn't care. Then the private training: he learns to cook from a phone video
   and burns it, tries again, and carries an umbrella for her through a typhoon-wind street ("世界縱化作漩渦").
3. **Chorus 1 (0:58–1:45): the first ceremony.** In the cha chaan teng she hangs the foil medal on him.
   Spotlight, confetti. His parents in the background shake their heads ("謙虛些"). Rival suitors with
   bouquets lose comically ("高手全都輸給我"). "For you" ×3: a small montage of everyday care.
4. **Kiri T's verse (1:45–2:22): her doubt.** Her point of view. Gold "No.1" signs and trophies in every shop
   window; the word is everywhere and means nothing. She watches him through a rainy window and tests him.
   He shows up anyway, soaked. "其實我 好想信吧": she lets herself smile.
5. **Chorus 2 (2:26–2:57): proof over time.** The same couple across seasons and small moments.
6. **Bridge (3:00–3:26): "To the moon."** The lazy guy in a folding chair suddenly finds a fighting spirit.
   He climbs a winners' podium whose steps keep going up, over the city and into the night sky, and lands on
   the moon, where he plays the guitar to the Earth.
7. **Final chorus (3:26–4:15): "宇一".** A cosmic award ceremony: the stars are the audience, one star
   becomes his spotlight, fireworks bloom ("花火"). "明明極黑的我": he stands as a dark silhouette; she
   touches his chest and gold spreads through him. He is gilded.
8. **Outro "For you" ×3:** back on a Hong Kong rooftop at night, the foil medal around his neck, harbour
   fireworks, the two of them walking away. Title card.

### Practical rules for generation

These come from the previous MV (`docs/solutions/design-patterns/image-to-video-start-end-frame-anchoring.md`):

- Frame faces from the side, from behind or over the shoulder, with closed-mouth smiles. Visible faces
  invite the video model to invent dialogue and lip-sync.
- Drift-prone shots are anchored between a start frame and an end frame showing the action completed
  (FL2VA, clips of 5 s or less).
- Avoid close-ups of interlaced hands and other hand-heavy macros.
- No readable text in generated images. The title, lyrics and any signage text are drawn by the renderer.
