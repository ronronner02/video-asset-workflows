# 世一（不可一世）(The One For U) — Music Video

Song: MC 張天賦 feat. Kiri T. Output: `世一_MV_1440p.mp4` (2560×1440, 24 fps, H.264 + AAC 320k, 4:21).

- `docs/concept.md`: what the song is about and the visual idea, "the world's smallest award ceremony": everyday
  Hong Kong (verses), the same places lit as an awards stage (choruses), and the cosmos (bridge and "宇一").
- `docs/storyboard.md`: the 61-shot storyboard timed to the lyrics (generated from `scripts/storyboard.py`).

## Pipeline

```
scripts/storyboard.py    shot list, prompts, bilingual lyrics          -> work/shots.json, docs/storyboard.md
scripts/gen_image.py     one still via gw/gpt-image-2 (edits endpoint when character refs are passed)
scripts/gen_all.py       all missing key frames, 4 in parallel           -> work/frames/   (args: ids to force)
scripts/gen_end_frames.py end frames for anchored shots (edit of the start frame) -> work/frames/<id>_end.png
scripts/gen_video.py     Minimax H3 image-to-video (I2VA, or FL2VA for anchored shots), 2K, one worker per server
                                                                         -> work/clips/    (args: ids to force)
scripts/run_queue.sh     repeated gen_video passes until every shot has a clip
scripts/retime.py        motion-interpolate clips shorter than their shot -> work/retimed/
scripts/render.py        cut to the song, per-world grade, gold flash/white/dissolve transitions, ceremony glitter,
                         title and end cards, bilingual lyrics (Kiri T's verse tinted), mux
scripts/frame_sheets.py  key-frame review sheets; audit_clips.py / qc_clips.py / speech_scan.py clip QC
scripts/align_check.py   lyric-timing check against the mp3 (local Whisper model in tools/models/whisper-small)
```

Run from this folder with `../../tools/venv/Scripts/python.exe -I scripts/<name>.py`.

Environment:
- `HTAI_KEY` for image generation; `IMG_SIZE=2048x1152` for 16:9 key frames.
- `H3_SERVERS="url|key,url|key"` for video (one entry per GPU server; `H3_URL` + `H3_KEY` also work for one);
  `H3_UPSCALE=2k` (default). Each server runs one job at a time; a job record remembers its server for resume.
- `HTTP(S)_PROXY` for both.

Character references: `work/refs/him.png`, `work/refs/her.png` (fictional leads, not likenesses of the singers).
Lyric timings: the published LRC matched the mp3 with no offset (`work/align.txt`).

## Review record

Every raw clip was audited over its whole length (`audit_clips.py`), not just the span the edit uses, against: same
two leads throughout, no strangers taking over the frame, no invented speech (`speech_scan.py` / `speech_words.py`,
then `mouth_sheet.py` close-ups where generated audio contained words), no burnt-in captions, no scene cuts.
Rejected takes are kept in `work/test/rejected/`:

- S03 v1: a requested yawn became an open-mouthed gape and the crowd vanished. Redone anchored, no yawn.
- S12 key frame v1: a strange couple at the centre of the typhoon street. Now an empty street.
- S23 v1: the camera pushed into a printed rice sack until he left the frame. Redone anchored.
- S32 key frame v1: a stranger with a backpack waited outside the window. Now him, with the sunflower.
- S39 v1: they walked out of frame after 3 s. Redone anchored (end frame v1 had him let go of her; replaced).
- S61 v1: her smooth bob turned curly. Redone anchored with the hairstyle specified.

Accepted after close inspection: S07 (mouth movement is sipping through a straw), S09 (parted lips, no lip-sync),
S11 and S17 (laughing and cheering), S60 (commuters brushing past the lens are the point of the shot).

Render: `scripts/retime.py` first (15 clips plus S61 are motion-interpolated to their shot length), then
`render.py --workers 4` (about 25 minutes at 1440p; workers hold about 750 MB each, encoders up to 1.6 GB).
