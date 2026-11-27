"""Transcribe each clip's generated audio to tell invented dialogue from ambience flagged by speech_scan.py.

usage: speech_words.py [shot_id ...]   (default: every clip on disk)
Prints the recognised words and Whisper's no-speech probability per segment. Real dialogue gives words with a low
no-speech probability; crowd noise, rain and score give nothing or a high one.
"""
import os, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
model = WhisperModel(os.path.join(ROOT, "..", "..", "tools", "models", "whisper-small"), device="cpu",
                     compute_type="int8")
ids = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(os.path.join(ROOT, "work", "clips")) if f.endswith(".mp4"))
for sid in ids:
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "work", "clips", f"{sid}.mp4"), "-vn",
                          "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    segs, info = model.transcribe(audio, beam_size=1, vad_filter=False)
    parts = [f"[{g.start:.1f}-{g.end:.1f} p={g.no_speech_prob:.2f}] {g.text.strip()}" for g in segs]
    print(f"{sid} ({info.language} {info.language_probability:.2f}): {' | '.join(parts) or '-'}", flush=True)
