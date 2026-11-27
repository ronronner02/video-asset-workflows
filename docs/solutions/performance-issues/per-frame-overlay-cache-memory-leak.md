---
title: "Per-frame overlay cached by value leaks a full-frame layer every frame"
date: 2026-10-11
category: docs/solutions/performance-issues/
module: projects/deep-dive renderer
problem_type: performance_issue
component: tooling
symptoms:
  - "numpy _ArrayMemoryError (Unable to allocate 23.7 MiB) raised in render worker during full render"
  - "Full renders exhaust 16 GB RAM; fewer workers only delays the failure"
  - "Error location varies (blamed frame is wherever the allocation finally fails)"
root_cause: memory_leak
resolution_type: code_fix
severity: high
source_refs:
  - "projects/deep-dive/scripts/render.py:224 (draw_layer) and :231 (text_layer cache)"
  - "projects/deep-dive/scripts/render.py:301-324 (gauge_layer, now uncached)"
  - "projects/deep-dive/scripts/render.py:558-559 (per-segment cache clear)"
  - "projects/deep-dive/scripts/check_render_memory.py (regression guard: fails over 150 MB growth)"
  - "Measured in session: 1807 MB growth over 57 frames before fix, 31-32 MB after"
invalidation_condition: "Re-check if render.py changes its overlay caching (text_layer/_tcache), adds another overlay whose content varies per frame, changes frame resolution or layer dtype, or if check_render_memory.py is removed or its frame range no longer covers a shot whose depth readout changes."
tags: [memory-leak, cache, render, numpy, multiprocessing, overlay, video]
---

# Per-frame overlay cached by value leaks a full-frame layer every frame

## Problem
The deep-dive renderer cached every text overlay as a full-frame float layer keyed by its content. The depth gauge's key was the current depth, which changes almost every frame while the camera descends or rises, so each frame added a new ~32 MB entry that was never evicted. Full renders ran out of memory on a 16 GB machine.

## Symptoms
- `numpy._core._exceptions._ArrayMemoryError: Unable to allocate 23.7 MiB for an array with shape (1080, 1920, 3)`, raised from `over()` while compositing the chapter label.
- With 9 workers, ffmpeg/x264 failed with `Cannot allocate memory` and `malloc of size ... failed`. A 4-worker run was stopped by the host for low system memory, and a later run hit the numpy error above.
- The traceback pointed at the chapter label, which was innocent: it was simply the next allocation after memory ran out.

## What Didn't Work
- **Lowering the worker count (9 → 4 → 2 suggested).** This only delays the failure. The growth is per worker and unbounded, so any long descent shot eventually exhausts memory regardless of worker count.
- **Reading the traceback frame as the cause.** The failing allocation is a victim; the leak is in a different function.

## Solution
Cache only overlays whose content is stable across many frames, draw per-frame overlays fresh, and bound the cache's lifetime.

Before (`render.py`):

```python
def text_layer(key, fn):
    if key not in _tcache:
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ...
        _tcache[key] = (a[..., :3], a[..., 3:4])
    return _tcache[key]

def gauge_layer(depth_m):
    ...
    q = int(round(depth_m / 5) * 5)  # cache in 5 m steps
    return text_layer(("gauge", q), fn)
```

After:

```python
def draw_layer(fn):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), im)
    a = np.asarray(im).astype(np.float32) / 255.0
    return a[..., :3], a[..., 3:4]

def text_layer(key, fn):
    """Cache static overlays only: each entry is a full-frame float layer (~32 MB)."""
    if key not in _tcache:
        _tcache[key] = draw_layer(fn)
    return _tcache[key]

def gauge_layer(depth_m):
    ...
    # the readout changes almost every frame while descending, so this layer is never cached
    return draw_layer(fn)

def render_segment(args):
    ...
    _cache.clear()  # a worker renders many segments; keep only the current one's assets and text resident
    _tcache.clear()
```

## Why This Works
A cache keyed by content is only bounded if the set of distinct keys is small. Chapter labels and subtitles have one key per shot or line, so they are reused for dozens to hundreds of frames. The gauge had a distinct key for nearly every frame of any shot where depth interpolates (descents and the ascent), so its cache was effectively an append-only log of frames. Each entry is a float32 RGB layer plus an alpha layer at 1920×1080 (about 31.6 MB measured), and `ProcessPoolExecutor` workers are long-lived, so the entries also survived across segments.

Drawing the gauge per frame costs one small PIL draw plus a conversion, which is cheap next to the depth warp. Clearing `_tcache` at segment start bounds even the legitimate cache to one segment's worth of static overlays.

## Prevention
- **Rule of thumb:** before caching anything keyed by a value, ask how many distinct keys one render produces. If the key depends on time, frame number, or an interpolated quantity, do not cache it.
- **Bound long-lived caches in pool workers.** Any module-level cache in a `ProcessPoolExecutor` worker persists across tasks; clear it per task (here, per segment) alongside the existing asset cache.
- **Regression guard:** `projects/deep-dive/scripts/check_render_memory.py` renders 57 frames of the ascent shot (S24, where depth changes every frame) after a warm-up and fails if private memory grows more than 150 MB. It failed at 1807 MB before the fix and passes at about 31 MB after. Run it after changing overlay or caching code:

  ```
  ../../tools/venv/Scripts/python.exe -I scripts/check_render_memory.py
  ```

- **Worker sizing:** with the leak fixed, the full render completed with `--workers 3` on 16 GB. Each worker still holds several full-resolution float canvases, so check free memory before raising the count.

## Related Issues
- `projects/yueyu-canpian/scripts/render.py` uses the same `text_layer` caching pattern, but keys only by subtitle and title text, which are stable per line, so it does not show this leak. Adding any per-frame overlay there would reintroduce it.
