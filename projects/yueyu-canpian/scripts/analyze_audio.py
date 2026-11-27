import sys, numpy as np, librosa

y, sr = librosa.load(sys.argv[1], sr=22050, mono=True)
tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
print("duration", len(y) / sr, "tempo", tempo)
rms = librosa.feature.rms(y=y, hop_length=sr // 2)[0]  # 0.5 s windows
# Print a coarse energy curve, 4 s per row, to locate sections.
for i in range(0, len(rms), 8):
    v = rms[i:i + 8].mean()
    print(f"{i / 2:6.1f}s {'#' * int(v * 300)}")
