# Video asset workflow

```text
Concept and source audio
  -> storyboard: shot IDs, timing, prompts, narration and overlays
  -> key frames: stills, character references, prop textures and end anchors
  -> motion: image-to-video clips or depth maps and procedural animation
  -> review: contact sheets, clip checks and retiming
  -> edit: grade, subtitles, overlays, sound mix and final render
```

| Stage | Source and commands | Typical local output |
| --- | --- | --- |
| Plan shots | `docs/concept.md`, `docs/storyboard.md`, and `scripts/storyboard.py` | `work/shots.json`, sometimes `work/lines.json` |
| Prepare visuals | `gen_image.py`, `gen_all.py`, and project-specific prompt or texture sources | `work/frames/`, `work/refs/`, and contact sheets |
| Add motion | `gen_video.py` when the project uses generated clips, or `depth.py` for parallax | `work/clips/` or `work/depth/` |
| Check footage | `audit_clips.py`, `sheet.py`, `speech_scan.py`, or `retime.py`, depending on the project | `work/qc/`, `work/sheets/`, or `work/retimed/` |
| Finish | `audio.py` or `tts.py` where applicable, then `render.py` | Audio mix, previews, and final video |

## Source assets to inspect

- [Yield props](../projects/bu-zheng/bible/props/sheet.jpg) are text-bearing textures drawn by [the prop script](../projects/bu-zheng/scripts/props.py). Its [handwritten prompts](../projects/bu-zheng/prompts/) supply three shots in the storyboard generator.
- [The Use of Nothing source assets](../projects/tao-te-ching/source-assets/) show how a generated calligraphy still becomes a renderable ink mask, alongside the paper texture and original still.
- [Cyrus?s Love](../projects/cyrus-love/README.md) documents using different start and end frames to keep a generated shot on theme. [Deep Dive](../projects/deep-dive/README.md) documents the stills-and-depth route.

## Run a storyboard locally

From the repository root, with Python available in PowerShell:

```powershell
Push-Location projects/deep-dive
try {
    python -I scripts/storyboard.py
} finally {
    Pop-Location
}
```

This command generates `work/shots.json` and refreshes `docs/storyboard.md`. Run it in a scratch copy if you want to compare the generated storyboard with the checked-in version. The Cyrus?s Love and The One For U generators also need a local `work/lyrics.lrc` file.

Other pipeline steps use project-specific Python dependencies and tools. Common render dependencies include NumPy, OpenCV, Pillow, and FFmpeg. Existing Windows commands expect the Python environment at `tools/venv`. Put shared fonts in `shared/fonts` under the filenames expected by the renderer, and add the source audio, references, optional models, and soundfonts required by the chosen project. Image and clip generation use local environment variables such as `HTAI_KEY`, `H3_URL`, and `H3_KEY`, with certificate configuration where the project documents it.

Keep handwritten prompts and reusable stills in tracked project folders. Use `work/` for generated files, review outputs, and per-run state. When changing a shot, start with its shot ID and update the storyboard or prompt before regenerating later stages.
