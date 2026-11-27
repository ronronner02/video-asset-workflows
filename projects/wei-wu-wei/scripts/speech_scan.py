"""Find generated dialogue in the clips' native audio -> work/qc/speech.json

usage: speech_scan.py [shot_id ...]   (default: every clip on disk)
The model invents dialogue and lip-syncs to it when a face is visible. Speech found here marks clips whose mouths
must be checked, and clips with speech never contribute native audio to the mix (audio.py reads this report).
Uses the Silero VAD bundled with faster-whisper (offline).
"""
import json, os, subprocess, sys
import numpy as np
from faster_whisper.vad import VadOptions, get_speech_timestamps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
SR = 16000
VAD = VadOptions(threshold=0.6, min_speech_duration_ms=350, min_silence_duration_ms=300, speech_pad_ms=100)

shots = json.load(open(os.path.join(WORK, "shots.json"), encoding="utf-8"))["shots"]
only = set(sys.argv[1:])
os.makedirs(os.path.join(WORK, "qc"), exist_ok=True)
out_path = os.path.join(WORK, "qc", "speech.json")
report = json.load(open(out_path, encoding="utf-8")) if os.path.exists(out_path) else {}
for s in shots:
    clip = os.path.join(WORK, "clips", f"{s['id']}.mp4")
    if (only and s["id"] not in only) or not os.path.exists(clip):
        continue
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le",
                          "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    segs = [(round(g["start"] / SR, 2), round(g["end"] / SR, 2)) for g in get_speech_timestamps(audio, VAD, SR)]
    report[s["id"]] = dict(speech=segs, seconds=round(sum(b - a for a, b in segs), 2),
                           mtime=os.path.getmtime(clip))
    print(s["id"], "speech" if segs else "clean", segs)
json.dump(report, open(out_path, "w", encoding="utf-8"), indent=1)
