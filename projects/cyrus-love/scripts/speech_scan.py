"""Find generated dialogue in H3 clips, so we know where on-screen mouths may be moving -> work/qc/speech.json

usage: speech_scan.py [shot_id ...]   (default: every clip on disk)
The MV never uses the clips' audio (render.py muxes only the song), but H3 generates native audio, and when it
invents dialogue the characters usually lip-sync to it. Speech inside the span the edit uses marks the places
to check for talking mouths. Uses the Silero VAD bundled with faster-whisper (offline, no model download).
"""
import json, os, subprocess, sys
import numpy as np
from faster_whisper.vad import VadOptions, get_speech_timestamps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
XDUR = {"cut": 0.0, "dissolve": 0.8, "white": 0.9, "glitch": 0.5}
SR = 16000
# H3's ambience and score trigger short false positives; dialogue lines run longer and score higher.
VAD = VadOptions(threshold=0.6, min_speech_duration_ms=350, min_silence_duration_ms=300, speech_pad_ms=100)

shots = json.load(open(os.path.join(WORK, "shots.json"), encoding="utf-8"))["shots"]
only = set(sys.argv[1:])
out_path = os.path.join(WORK, "qc", "speech.json")
report = json.load(open(out_path, encoding="utf-8")) if os.path.exists(out_path) else {}


def used_window(i, s, clip_len):
    """Seconds of the clip file that reach the edit, as (start, end)."""
    nxt = shots[i + 1]["xin"] if i + 1 < len(shots) else "cut"
    return (0.0, min(clip_len, s["dur"] + XDUR[nxt]))


for i, s in enumerate(shots):
    clip = os.path.join(WORK, "clips", f"{s['id']}.mp4")
    if (only and s["id"] not in only) or not os.path.exists(clip):
        continue
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le",
                          "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    clip_len = len(audio) / SR
    segs = [dict(start=round(g["start"] / SR, 2), end=round(g["end"] / SR, 2))
            for g in get_speech_timestamps(audio, VAD, SR)]
    w0, w1 = used_window(i, s, clip_len)
    in_edit = [g for g in segs if g["end"] > w0 and g["start"] < w1]
    secs = round(sum(min(g["end"], w1) - max(g["start"], w0) for g in in_edit), 2)
    report[s["id"]] = dict(window=[round(w0, 2), round(w1, 2)], speech=segs, in_edit=in_edit, speech_s=secs)
    flag = f"SPEECH {secs:4.1f}s in edit" if in_edit else ("speech outside edit" if segs else "no speech")
    print(f"{s['id']}  {flag:22s} window {w0:4.1f}-{w1:4.1f}  " +
          " ".join(f"[{g['start']}-{g['end']}]" for g in segs), flush=True)

json.dump(report, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
