# Video Asset Workflows

This repository collects the scripts, storyboards, source assets, and production notes behind 11 animation and music-video projects.

## Start here

- [Asset workflow](docs/asset-workflow.md) traces the path from the storyboard to key frames, clips, quality review, and the final edit.
- [Start and end frame anchoring](docs/solutions/design-patterns/image-to-video-start-end-frame-anchoring.md) shows how to control continuity and direction in generated clips.
- [Overlay cache memory leak](docs/solutions/performance-issues/per-frame-overlay-cache-memory-leak.md) explains how dynamic overlays caused memory growth during rendering and how the fix was checked.

## Projects

| Project | Workflow |
| --- | --- |
| [Six Thousand Meters Down](projects/deep-dive/README.md) | Layered stills, depth maps, and animated overlays |
| [The City Beneath](projects/derinkuyu/README.md) | Illustrated underground-city documentary |
| [The Great Smog](projects/great-smog/README.md) | Historical animation, parallax, and layered sound design |
| [You Pressed Send](projects/press-send/README.md) | Narration-driven timing and an animated network journey |
| [The Use of Nothing](projects/tao-te-ching/README.md) | Beat-aligned storyboard, key-frame anchoring, calligraphy, and paper textures |
| [Yield](projects/bu-zheng/README.md) | Character references, handwritten prompts, and composited prop textures |
| [Wei Wu Wei](projects/wei-wu-wei/docs/storyboard.md) | Narrated adaptation of chapter 63 of the *Tao Te Ching* |
| [Cyrus?s Love](projects/cyrus-love/README.md) | Lyric-aligned generation, anchored clips, and retiming |
| [The One For U](projects/shi-yat/README.md) | Lyric timing, clip queues, and quality review |
| [Cantonese Fragments](projects/yueyu-canpian/README.md) | Transcription, key stills, depth maps, and a lyric edit |
| [Daju ? NEON](projects/neon-cat/README.md) | Dance reference, pose tracking, and beat-aligned editing |

Source audio, reference footage, rendered videos, generated work files, fonts, and local tool installations stay in the production workspace. See each project?s notes for its local inputs and dependencies.
