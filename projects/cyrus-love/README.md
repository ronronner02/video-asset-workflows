# 賽勒斯的愛 (Cyrus's Love) — Music Video

Output: `賽勒斯的愛_MV_1440p.mp4` (2560×1440, 24 fps, H.264 + AAC 320k, 4:09).

- `docs/concept.md`: what the song is about, the real/simulated visual split (chest voice → reality,
  falsetto → simulation), and the story structure.
- `docs/storyboard.md`: the 44-shot storyboard timed to the lyrics (generated from `scripts/storyboard.py`).

## Pipeline

```
scripts/storyboard.py  shot list, prompts, bilingual lyrics     -> work/shots.json, docs/storyboard.md
scripts/gen_image.py   one still via gw/gpt-image-2 (edits endpoint when character refs are passed)
scripts/gen_all.py     all missing key frames, 4 in parallel     -> work/frames/   (args: ids to force)
scripts/gen_video.py   Minimax H3 image-to-video (I2VA), 2K super-resolution, sequential, resumable
                                                                 -> work/clips/    (args: ids to force)
scripts/render.py      cut to the song, per-world grade, glitch/white/dissolve transitions,
                       CYRUS HUD, bilingual lyrics, title/end cards, mux
```

Run from this folder with `../../tools/venv/Scripts/python.exe -I scripts/<name>.py`.

Environment:
- `HTAI_KEY` for image generation; `IMG_SIZE=2048x1152` for 16:9 key frames (the API returns 1672×941).
- `H3_URL`, `H3_KEY` for video; `H3_UPSCALE=2k` (default) requests `resolution=2K, upscale=2k`.
  The two fields must agree, or the API returns "Conflicting resolution and upscale".
- `HTTP(S)_PROXY` for both.

H3 notes: image-to-video uses `mode=I2VA` with the frame as a data URL in `input_reference`.
`seconds` is 4..15. The server runs one job at a time; a 2K clip takes about 8 minutes. The clips
carry generated audio, which the render ignores.

Render flags: `--still 60 122.5` writes graded frames to `work/stills/`; `--preview 40 70` writes a clip
with audio; `--height 1080` renders a lighter 1080p version. A shot without a clip falls back to a slow push
on its key frame, so previews work before every clip exists.

`work/test/rejected/` keeps first-pass assets that were replaced. S01 v1 turned the particle
silhouette into a solid girl in a white dress. S10 v1 did not show him in the dissolving room. S42 v1
read as a handshake.
