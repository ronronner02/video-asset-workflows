import sys
from faster_whisper import WhisperModel
m = WhisperModel(sys.argv[1], device="cpu", compute_type="int8")
import librosa
audio, _ = librosa.load(sys.argv[2], sr=16000)
segs, info = m.transcribe(audio, word_timestamps=False, vad_filter=False, beam_size=5)
for s in segs:
    print(f"{s.start:7.2f} {s.end:7.2f} {s.text}", flush=True)
