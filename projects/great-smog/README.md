# 大烟雾 / The Great Smog

A 2:59 animated knowledge short that answers "London was once shrouded in a Great Smog; why did it claim
thousands of lives?"

Output: `Great_Smog_1952_1080p.mp4` (1920×1080, 30 fps, H.264 + AAC 320k).

- `docs/concept.md`: style analysis of the reference video, story arc, facts used, music and sound design.
- `docs/storyboard.md`: the 24-shot storyboard with timings, fog density, day tracker, camera moves, SFX cues
  and subtitles (generated from `scripts/storyboard.py`).

## Pipeline

```
scripts/storyboard.py  shot list, prompts, subtitles     -> work/shots.json, docs/storyboard.md
scripts/gen_image.py   one still via gw/gpt-image-2 (IMG_SIZE overrides 1536x1024)
scripts/gen_all.py     all missing stills, 4 in parallel  -> work/frames/   (args: ids to force-regenerate)
scripts/depth.py       Depth-Anything-V2 depth maps       -> work/depth/
scripts/audio.py       original score (GM soundfont) + procedural ambience/SFX -> work/mix.wav
scripts/render.py      2.5D parallax, smog layer, grade, soot motes, ink cards, typography, mux
```

Run from this folder with `../../tools/venv/Scripts/python.exe -I scripts/<name>.py`.
Image generation reads the key from `HTAI_KEY` and the proxy from `HTTP(S)_PROXY`.
Shared assets: `../../shared/fonts` (Noto Serif SC, Cinzel, Playfair Display) and
`../../shared/soundfonts/FluidR3_GM.sf2`.

Render flags: `--still 47 91 127` writes graded frames to `work/stills/`; `--preview 40 60` writes a clip;
`--workers 2` is the default (each worker holds several full-resolution float canvases; check free memory before
raising it). Overlay caching follows `docs/solutions/performance-issues/per-frame-overlay-cache-memory-leak.md`:
only per-line/per-shot text is cached, and caches are cleared per segment.

Card art: `inversion_ink` (skyline) and `chem_ink` (chimney and droplet) are generated ink drawings multiplied
onto `paper`. The smoke, lid, counters and the deaths bar chart are drawn procedurally in `render.py`.
