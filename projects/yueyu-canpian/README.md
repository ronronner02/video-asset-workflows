# 粵語殘片 — Music Video

Output: `粵語殘片_MV_1080p.mp4` (1920×1080, 24 fps, H.264 + AAC 320k, 4:36).

- `docs/concept.md`: interpretation of the song, the chosen direction (Chungking Express), and the structure.
- `docs/storyboard.md`: the 62-shot storyboard, timed to the lyrics (generated from `scripts/storyboard.py`).

## Pipeline

```
scripts/storyboard.py   shot list + lyrics  -> work/shots.json, docs/storyboard.md
scripts/gen_image.py    one still via gw/gpt-image-2 (edits endpoint when character refs are passed)
scripts/gen_all.py      all missing stills, 4 in parallel, resumable  -> work/frames/
scripts/depth.py        Depth-Anything-V2 depth maps                   -> work/depth/
scripts/render.py       2.5D parallax camera, step-printing, era grades, film artefacts,
                        bilingual subtitles, title/end cards, mux with the song
```

Run from this project folder with `../../tools/venv/Scripts/python.exe -I scripts/<name>.py` (shared venv at the workspace root). Image generation
reads the API key from the `HTAI_KEY` environment variable. The proxy comes from `HTTP(S)_PROXY`.

Useful render flags: `--still 12 63 89` (single graded frames to `work/stills/`), and
`--preview 56 72` (a short clip to `work/preview_56_72.mp4`).

## Notes

- `陈奕迅 - 粤语残片.flac` cannot be decoded: its header is not a valid FLAC stream, so the
  file looks encrypted or corrupted. The video uses `陈奕迅+-+粤语残片.mp3` (320 kbps) instead. Replace
  `work/song.wav` with a clean lossless decode and rerun the final mux step to upgrade the audio.
- Character consistency comes from four reference portraits in `work/refs/` (boy, girl, man,
  woman). Each shot passes the relevant references to the edits endpoint.
- Lyric timings come from the published LRC. Subtitles are Traditional Chinese with an English
  translation.
