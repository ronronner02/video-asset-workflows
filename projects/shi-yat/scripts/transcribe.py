import json, sys
from faster_whisper import WhisperModel

audio, out = sys.argv[1], sys.argv[2]
try:
    model = WhisperModel("large-v3", device="cuda", compute_type="float16")
    model.transcribe(audio, language="yue", beam_size=1, vad_filter=True).__iter__
except Exception as e:
    print("cuda unavailable, falling back to cpu:", e)
    model = WhisperModel("medium", device="cpu", compute_type="int8")

segs, info = model.transcribe(audio, language="yue", beam_size=5, vad_filter=True,
                              word_timestamps=False,
                              initial_prompt="張天賦 Kiri T 世一 不可一世 歌詞")
res = []
for s in segs:
    res.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()})
    print(f"{s.start:7.2f} {s.end:7.2f} {s.text.strip()}", flush=True)
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
