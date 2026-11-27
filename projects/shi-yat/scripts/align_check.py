"""Quick lyric-offset check: transcribe short excerpts with segment timestamps.

usage: align_check.py <wav> <offset_seconds> [...]  (pairs)
env:   WHISPER  model name or local folder (default ../../tools/models/whisper-small)
"""
import os, sys
import librosa
from faster_whisper import WhisperModel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
model = WhisperModel(os.environ.get("WHISPER", os.path.join(ROOT, "..", "..", "tools", "models", "whisper-small")),
                     device="cpu", compute_type="int8")
args = sys.argv[1:]
for wav, off in zip(args[::2], args[1::2]):
    # decode here: the venv's PyAV is newer than faster_whisper's decode_audio expects
    audio, _ = librosa.load(wav, sr=16000, mono=True)
    segs, _ = model.transcribe(audio, language="zh", beam_size=1, vad_filter=False, word_timestamps=True,
                               initial_prompt="張天賦 世一 歌詞")
    for s in segs:
        w0 = s.words[0].start if s.words else s.start
        print(f"{w0 + float(off):7.2f} {s.end + float(off):7.2f} {s.text.strip()}", flush=True)
