---
title: "Anchor image-to-video clips between two different key frames so they stay on theme and play one way"
date: 2026-10-12
category: docs/solutions/design-patterns/
module: projects/cyrus-love video generation
problem_type: design_pattern
component: tooling
severity: high
source_refs:
  - "projects/cyrus-love/scripts/storyboard.py (anchor/end_state field notes near the SHOTS list; 5 s cap for anchored shots in main())"
  - "projects/cyrus-love/scripts/gen_video.py (run(): FL2VA body with input_reference + last_frame; request_key resume guard)"
  - "projects/cyrus-love/scripts/gen_end_frames.py (end frame generated as an edit of the start key frame)"
  - "projects/cyrus-love/scripts/retime.py (minterpolate retiming, one process at a time)"
  - "projects/cyrus-love/scripts/audit_clips.py"
  - "projects/cyrus-love/scripts/speech_scan.py"
  - "projects/cyrus-love/work/test/rejected/ (drifted, same-frame and redownload takes kept as evidence)"
invalidation_condition: "Re-check if the H3 endpoint changes its FL2VA mode or field names (input_reference, last_frame), if a different video model is adopted, if clips longer than 5 s are generated in anchored mode, or if gen_video.py stops fingerprinting requests before resuming a saved job."
applies_when:
  - "Generating MV or narrative shots with an image-to-video model from a still key frame"
  - "Clips must keep the same characters, setting and visual world for their whole length"
  - "The model supports a first-and-last-frame mode"
  - "Raw generated clips are reviewed directly, not only the trimmed edit"
tags: [image-to-video, video-generation, first-last-frame, fl2va, prompt-drift, key-frames, retiming, minimax-h3]
---

# Anchor image-to-video clips between two different key frames so they stay on theme and play one way

## Context

The Cyrus's Love MV animated 43 still key frames with the Minimax H3 image-to-video endpoint. In plain image-to-video mode (`I2VA`, start frame only), roughly a third of the clips drifted off the shot partway through, typically after 2–4 seconds:

- **Strangers replacing the leads:** a different couple appeared in S43, and S42 turned into a business handshake twice.
- **The virtual world "cleaned up" into a real place:** S15, S24, S30, S34 and S40 became ordinary platforms, streets or bedrooms.
- **Invented dialogue:** the model generated speech and lip-synced to it whenever a face was visible (S16, S17, S20, S41), sometimes in English, and in S17 and S18 it burned in Chinese captions.
- **Scene cuts:** S27 cut to an unrelated beach couple.

Trimming each clip to its clean opening (`span`), playing it in reverse or cropping it hid the drift in the edit. The user rejected that approach: they review the raw clips and judge them against the theme. The first fix, pinning both ends of the clip to the same key frame with the model's first-and-last-frame mode (`FL2VA`), stopped the drift. It introduced a new defect, though: every action played forward and then undid itself. In S19 she leaned onto his shoulder and leaned back off again.

## Guidance

Generate each drift-prone shot between **two different key frames**: the shot's start frame and an **end frame showing the action completed**.

1. **Describe the end state in the storyboard** as a short sentence of what has changed (`end_state`). Keep it a small, physically plausible progression from the start frame: a head now on a shoulder, a camera slightly further back, a city further dissolved.
2. **Generate the end frame as an edit of the start frame**, not from scratch. Pass the start frame as the first reference image, plus the character references, so framing, people, clothing and light carry over (`gen_end_frames.py`):
   ```python
   refs = [start] + [os.path.join(ROOT, "work", "refs", f"{r}.png") for r in s["refs"]]
   ```
   with a prompt like "The same shot as the first reference image a few seconds later: same camera framing, same people, same clothing, same place and lighting. Now {end_state}."
3. **Submit in first-and-last-frame mode** (`gen_video.py`):
   ```python
   if s.get("anchor"):
       end = os.path.join(ROOT, "work", "frames", f"{s['id']}_end.png")
       body.update(mode="FL2VA", last_frame=data_url(end))
   ```
4. **Keep anchored clips short (≤ 5 s)** and slow them to the shot length with motion interpolation rather than frame repetition (`retime.py`, `minterpolate`), one process at a time. Each process holds several full 1440p frames, and four in parallel exhausted 16 GB of RAM.
5. **Frame people who might "talk" from behind or over the shoulder.** Even with anchoring, a visible face invites invented dialogue. Reframing S16, S17, S20 and S41 removed visible speech, where prompt negatives ("silent scene, lips sealed") had failed.
6. **Abandon shots the model can't render, rather than retrying them.** Three attempts at a macro of interlaced fingers failed (two handshakes, then extra fingers). A wide shot of the couple walking away hand in hand carried the same meaning and passed first time.

Before accepting a clip, check the **whole raw clip**, not just the span the edit uses:
- `audit_clips.py`: 14 evenly spaced frames across the full length.
- `speech_scan.py`: offline voice-activity detection to find invented dialogue; then inspect mouths at those timestamps.
- `qc_clips.py`: bottom-of-frame strips every 1/3 s for burned-in captions.

## Why This Matters

- Pinning only the first frame leaves the model free to "improve" the scene toward its training prior. Long clips give it time to do that.
- Pinning both ends to the **same** frame removes the drift but forces a round trip, because the model must end where it started. Any action reads as playing in reverse.
- Two **different** pinned frames give the motion a direction and a destination, so it can't wander and can't undo itself.
- Building the end frame as an edit of the start frame keeps the destination believable. A frame generated from scratch would differ in framing or faces, and the model would morph between them.

In this project the change took the 19 drift-prone shots from roughly a third of clips failing review (with workarounds the user rejected) to all 19 passing a whole-clip audit. Four shots (S16, S17, S20, S41) still needed reframing because of speech, and one (S42) needed redesigning because of hands.

## When to Apply

- Any shot where identity, setting or visual style must hold for the full clip.
- Shots with a clear action arc (lean, turn, approach, dissolve). A static shot can use a near-identical end frame showing only ambient change (rain moved, dust drifted, camera crept closer).
- Not needed for shots that already pass in plain image-to-video mode. In this MV, 23 clips kept their original single-frame takes.
- Pair with a still-image push-in when an approved image needs no motion at all. The opening shot, S01, stays a key frame.

## Examples

**S19 (rooftop), same-frame anchor (rejected):** she leans onto his shoulder, then leans back to where she started.

**S19, start → end anchor (accepted):** she smiles, lowers her head onto his shoulder, settles with her eyes closed, and the clip ends there. End state: "she now rests her head on his shoulder with her eyes closed and he leans his cheek against her hair; the sun has sunk a little lower".

**S43 (closing shot):**
- Plain I2VA: the two silhouettes are replaced by a Western couple in a sunlit field after 8.7 s.
- Anchored: the silhouettes stay in the white void and recede as the camera pulls back.

**A resume pitfall found while switching modes:** `gen_video.py` resumed any saved job record, so after the prompt and mode changed, S32's "redesign" silently re-downloaded the old rejected clip. Two signs gave it away: the clip finished in 104 s against a typical 220–380 s, and its file hash matched the rejected take. The fix is to store a fingerprint of the full request body (prompt, mode, length and both frames) with the job, and resume only when it matches:

```python
old = json.load(open(job))
if old.get("request_key") == request_key(body):
    ...  # resume
os.remove(job)  # otherwise discard the stale record and submit fresh
```

After a mode switch, verify each accepted clip came from a new job: check that the job record's `mode` is `FL2VA` and that the file hash differs from every rejected take.

## Related

- `docs/solutions/performance-issues/per-frame-overlay-cache-memory-leak.md`: another video-pipeline memory limit on the same 16 GB machine (renderer side). The same "check memory before raising parallelism" rule applies to `retime.py`.
