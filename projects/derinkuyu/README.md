# 地下之城 / The City Beneath

A 3:17 animated knowledge short about Derinkuyu, the underground city of Cappadocia: how it was carved,
how its levels, storerooms and ventilation worked, and why it served as a refuge.

Output: `Derinkuyu_City_Beneath_1080p.mp4` (1920×1080, 30 fps, H.264 + AAC 320k).

- `docs/concept.md`: style analysis of the reference video, the story arc, the facts used, and the music and sound design.
- `docs/storyboard.md`: the 27-shot storyboard with timings, depths, camera moves, grades, SFX cues and subtitles.

## Pipeline

```
scripts/storyboard.py  shot list, prompts, subtitles     -> work/shots.json, docs/storyboard.md
scripts/gen_image.py   one still via gw/gpt-image-2 (edits endpoint when character refs are passed)
scripts/gen_all.py     character refs, then all missing stills, 4 in parallel -> work/refs/, work/frames/
scripts/depth.py       Depth-Anything-V2 depth maps       -> work/depth/
scripts/audio.py       original score (GM soundfont) + procedural ambience/SFX -> work/mix.wav
scripts/render.py      2.5D parallax, light grades, dust and lamp flicker, ink cards, typography, mux
```

Run from this folder with `../../tools/venv/Scripts/python.exe -I scripts/<name>.py`.
Image generation reads the key from `HTAI_KEY` and the proxy from `HTTP(S)_PROXY`.
Shared assets: `../../shared/fonts` (Noto Serif SC, Cinzel, Playfair Display) and
`../../shared/soundfonts/FluidR3_GM.sf2`.

Render flags: `--still 46.5 98.5` writes graded frames to `work/stills/`; `--preview 40 60` writes a clip;
`--workers 3` is a safe count on a 16 GB machine. After changing overlay or caching code, run
`scripts/check_render_memory.py` (see `docs/solutions/performance-issues/per-frame-overlay-cache-memory-leak.md`).

`work/refs/girl.png` and `work/refs/man.png` are the character sheets that keep the Byzantine-era girl and the
1963 man consistent across shots.
