# 你按下了发送 / You Pressed Send

A 2:21 narrated animated knowledge short. A "晚安" (good night) sent at 11 p.m. in Shanghai crosses the Pacific
under the sea and lights up a phone in Los Angeles at 8 a.m., in under half a second. Inspired by the reference
`assets/reference/video_你按下了开机键 你只按下了一个键..._top_0_2.mp4`.

Output: `You_Pressed_Send_1080p.mp4` (1920×1080, 30 fps, H.264 + AAC 320k).

- `docs/concept.md`: reference analysis, story, facts used, picture, narration, music and sound design.
- `docs/storyboard.md`: the 15-shot storyboard with timings, timeline station, location, counter value, camera,
  sound cues, picture and narration (generated from `scripts/storyboard.py`).

## Pipeline

```
scripts/storyboard.py  shots, prompts, narration, HUD data       -> work/shots.json, work/lines.json, docs/storyboard.md
scripts/tts.py         narration per line (edge-tts)             -> work/tts/*.wav, durations.json
scripts/storyboard.py  run again: shot timing from the real narration lengths
scripts/gen_image.py   one still via the htai91 image endpoint (IMG_MODEL, IMG_SIZE)
scripts/gen_all.py     all missing stills, 4 in parallel          -> work/frames/   (args: images to regenerate)
scripts/sheet.py       labelled contact sheet of the stills       -> work/sheet.jpg
scripts/depth.py       Depth-Anything-V2 depth maps               -> work/depth/
scripts/audio.py       score (GM soundfont) + procedural SFX + narration, ducked -> work/mix.wav
scripts/render.py      parallax, gold pulses and radio rings, HUD, callouts, subtitles, end card, mux
```

Run from this folder with `../../tools/venv/Scripts/python.exe -I scripts/<name>.py`.
Image generation reads the key from `HTAI_KEY` and the proxy from `HTTP(S)_PROXY`. The stills in this cut were
made with `IMG_MODEL=m365/flux-3`, because `gw/gpt-image-2` returned HTTP 502 for the whole session. TTS needs the
proxy too, and the `edge-tts` package (installed into the shared venv).
Shared assets: `../../shared/fonts` (Noto Sans SC, Noto Serif SC, Cinzel, Playfair Display) and
`../../shared/soundfonts/FluidR3_GM.sf2`.

Render flags: `--still 21.5 92 137.5` writes frames to `work/stills/`; `--preview 40 60` writes a clip;
`--workers 3` is the default.

Per-shot layout (light paths, radio rings, callout anchors and positions) is the `lay(...)` table near the top of
`render.py`. Points are in picture coordinates and are projected through the camera every frame. HUD and callouts
are drawn as small regions rather than full-frame layers. Only per-shot and per-line layers are cached, and the
caches are cleared per segment (`docs/solutions/performance-issues/per-frame-overlay-cache-memory-leak.md`). The
elapsed-time counter and the leader lines are drawn fresh every frame.
