# 深渊 / Six Thousand Meters Down

A 3:21 animated short that answers "What would we see if we dove 6,000 meters into the ocean?"

Output: `Deep_Dive_6000m_1080p.mp4` (1920×1080, 30 fps, H.264 + AAC 320k).

- `docs/concept.md`: style analysis of the reference video, the story arc, and the music and sound design.
- `docs/storyboard.md`: the 28-shot storyboard with timings, depths, camera moves, SFX cues and subtitles.

## Pipeline

```
scripts/storyboard.py  shot list, prompts, subtitles     -> work/shots.json, docs/storyboard.md
scripts/gen_image.py   one still via gw/gpt-image-2 (edits endpoint when the submersible ref is passed)
scripts/gen_all.py     all missing stills, 4 in parallel  -> work/frames/   (args: ids to force-regenerate)
scripts/depth.py       Depth-Anything-V2 depth maps       -> work/depth/
scripts/audio.py       original score (GM soundfont) + procedural ambience/SFX -> work/mix.wav
scripts/render.py      2.5D parallax, water grade, particles, cards, typography, mux
```

Run from this folder with `../../tools/venv/Scripts/python.exe -I scripts/<name>.py`.
Image generation reads the key from `HTAI_KEY` and the proxy from `HTTP(S)_PROXY`.
Shared assets: `../../shared/fonts` (Noto Serif SC, Cinzel, Playfair Display) and
`../../shared/soundfonts/FluidR3_GM.sf2`.

Render flags: `--still 9 46 160` writes graded frames to `work/stills/`; `--preview 40 60` writes a clip;
`--workers 4` is the safe ceiling on a 16 GB machine (each worker holds full-res float canvases).

`work/refs/sub.png` is the submersible reference that keeps the vehicle consistent across shots.
`work/test/` keeps the two rejected first-pass stills (S19 looked like a bird; S23 had a diver at 6,000 m).
