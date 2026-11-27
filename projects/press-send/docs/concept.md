# 你按下了发送 / You Pressed Send — Concept

## The idea

At 11 p.m. in Shanghai you type 晚安 ("good night") and tap Send. Under half a second later, a phone lights up on
a nightstand in Los Angeles, where it is 8 a.m. The film follows that one message the whole way: touchscreen,
chip, antenna, rooftop base station, fiber under the city, a cable landing on a beach, the Pacific sea floor,
a repeater, a data center, another tower, the other phone. The last line turns it around: your good night
arrived as their morning.

## What we took from the reference

The reference (`assets/reference/video_你按下了开机键 你只按下了一个键..._top_0_2.mp4`, 1:55) explains what happens
after you press a PC's power button. It is one continuous macro journey across a dark motherboard, narrated, with
its point in the last line: *you pressed one key and woke only the first part; the rest woke each other, one
after another, until the desktop lit up in front of you.*

| Element | Reference | This film |
|---|---|---|
| Premise | One everyday press sets off a hidden chain reaction | Same premise, different chain: a message crossing an ocean |
| Look | Graphite-black 3D hardware, brushed gold, glowing gold traces, gold dust, shallow focus | Same palette carried from a phone's insides to a night city, the abyss, orbit and a gold dawn |
| Journey strip | Top timeline of boot stages under group labels (硬件 / 固件 / 系统 / 软件), current stage lit | Nine stations under 你的手机 / 城市 / 太平洋 / 对岸; the line advances on every cut and sweeps end to end on the recap |
| Where are we | "当前位置" tag with a gold bar, top left | Same, with an English caps line under it |
| What you see | "屏幕此刻" monitor icon top right (黑屏 → 登录界面) | "对方手机此刻" (黑屏 → 亮了): the far end's screen stays dark until the message lands |
| Figures | Big gold metallic numbers with a red 文献 seal (`FFFF FFF0`) | `9 µm`, `> 95%` (文献), `200,000 km/s`, `0.05 秒`, `< 0.5 秒` (示意) |
| Insets | Dark glass panels (memory blocks filling up) | UTF-8 bytes of 晚安 scrambling as they are encrypted; light on/off bits; message cards |
| Subtitles | Bold white CJK line with a gold keyword, small English italic below | Same |
| Ending | The opening wide shot again, desktop lit | The recap sweep, then the time-zone turn and the title |

**What is new.** An **elapsed-time counter** (已用时 · 示意) runs under the screen indicator from 0.000 s at the tap
to about 0.26 s at the end, so the 2-minute film is always measured against the real half-second. A procedural
**gold pulse** (the message itself) runs along each cable, fiber and trace, and radio waves ripple out of the
phone and into and out of the towers. Pulses and leader lines are projected through the parallax camera, so
they stay on their objects while the camera moves.

## Facts used

Kept to well-documented, round figures. Times on the counter are illustrative (marked 示意).

- Capacitive touchscreens: a grid of transparent electrodes under the glass. A finger changes the local
  capacitance by drawing away charge, which locates the touch.
- 晚安 in UTF-8 is six bytes: `E6 99 9A E5 AE 89`.
- Phones with metal frames use segments of the frame, split by thin gaps, as antennas. Common cellular bands
  are roughly 0.7–3.5 GHz.
- Single-mode fiber core: about 9 µm. A human hair: roughly 80 µm (it varies a lot). Modern optical links send
  tens of billions of symbols per second.
- Submarine cables carry well over 95% of intercontinental data. Satellites carry a small share.
- A deep-sea cable is about 2 cm across, the size of a garden hose. It lies on the sea floor, about 4,000 m
  down across much of the Pacific.
- Light in glass travels at about 200,000 km/s, about 2/3 of its speed in vacuum. 10,000 km therefore takes
  about 50 ms. A blink lasts roughly 0.1–0.4 s.
- Repeaters re-amplify the light every 50–100 km.
- Shanghai is UTC+8 and Los Angeles is UTC−7 in October (PDT), so 23:00 in Shanghai is 08:00 in Los Angeles.
- A phone-to-phone message across the Pacific typically arrives in well under half a second.

## Picture

Fifteen stills, each animated with a 2.5D depth-parallax camera (Depth-Anything-V2 depth maps). They follow a
colour arc: dark gold night (Shanghai), deeper blue-black (the sea floor and orbit), then warm gold dawn
(Los Angeles). Phone screens are generated with blank chat bubbles. The message text itself appears only in the
HUD cards, so no garbled characters show on screen. Cuts are short push-through dissolves with a soft flare.

## Narration, music and sound

**Narration.** 32 lines of Mandarin neural TTS (zh-CN-YunxiNeural, rate −10%). Shot lengths are laid out from
the measured length of each spoken line, with extra held beats for the ocean crossing, the phone waking and the
ending.

**Score.** An original cue in D / B minor at 92 BPM, rendered with the FluidR3 GM soundfont:
- **Night:** a lone low piano for the opening.
- **Inside the phone:** a piano arpeggio with a ticking celesta pulse, in step with the counter.
- **Fiber:** strings and harp enter as the signal becomes light.
- **Sea floor:** a darker modal stretch with choir.
- **Pacific crossing:** a full swell with timpani.
- **Before the buzz:** near-silence.
- **Recap and ending:** a warm resolve in D major.

**Sound design.** Everything is procedural: the screen tap, a send whoosh, data chirps, an encryption lock click,
radio sweeps, a light zap, surf and a wave crash, the dive into the sea, deep booms, a sonar ping, the repeater
powering up, server-hall fans and hum, morning birds, the two-pulse phone buzz and a notification chime. The
narration ducks the music and ambience.
