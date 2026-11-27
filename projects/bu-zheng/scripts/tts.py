"""Voice lines: one neural-TTS clip per line -> work/tts/<line>.wav and work/tts/durations.json.

usage: tts.py [line_id ...]     # named lines are re-synthesized even if they exist
env:   HTTP(S)_PROXY
Voices per speaker: 沈知意 speaks crisply (Xiaoxiao), her inner voice is slower and quieter (Xiaoxiao, slowed),
顾师傅 is an older, lower voice (Yunjian slowed with the pitch lowered). Durations are measured after trimming silence; render.py checks each line ends inside its shot.
"""
import asyncio, json, os, subprocess, sys

import edge_tts
import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work", "tts")
VOICES = dict(shen=("zh-CN-XiaoxiaoNeural", "-2%", "+0Hz"), shen_in=("zh-CN-XiaoxiaoNeural", "-16%", "-4Hz"),
              gu=("zh-CN-YunjianNeural", "-22%", "-15Hz"))
SR = 48000
os.makedirs(OUT, exist_ok=True)


async def synth(text, mp3, speaker):
    voice, rate, pitch = VOICES[speaker]
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch,
                               proxy=os.environ.get("HTTPS_PROXY") or None).save(mp3)


def trim(path):
    x, sr = sf.read(path, dtype="float32")
    if x.ndim > 1:
        x = x.mean(1)
    env = np.convolve(np.abs(x), np.ones(480) / 480, mode="same")
    on = np.nonzero(env > 0.01)[0]
    a, b = max(on[0] - int(0.03 * sr), 0), min(on[-1] + int(0.15 * sr), len(x))
    x = x[a:b]
    f = np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / (0.01 * sr))
    sf.write(path, x * f, sr)
    return len(x) / sr


def main():
    lines = json.load(open(os.path.join(ROOT, "work", "lines.json"), encoding="utf-8"))
    only = set(sys.argv[1:])
    dpath = os.path.join(OUT, "durations.json")
    durs = json.load(open(dpath, encoding="utf-8")) if os.path.exists(dpath) else {}
    for ln in lines:
        wav = os.path.join(OUT, f"{ln['id']}.wav")
        if os.path.exists(wav) and ln["id"] in durs and ln["id"] not in only:
            continue
        mp3 = wav[:-4] + ".mp3"
        asyncio.run(synth(ln["zh"].replace("……", "，"), mp3, ln["speaker"]))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", str(SR), wav], check=True)
        os.remove(mp3)
        durs[ln["id"]] = round(trim(wav), 3)
        print(ln["id"], ln["speaker"], durs[ln["id"]], ln["zh"], flush=True)
    json.dump(durs, open(dpath, "w", encoding="utf-8"), indent=1)
    print("total speech", round(sum(durs.values()), 1), "s")


if __name__ == "__main__":
    main()
