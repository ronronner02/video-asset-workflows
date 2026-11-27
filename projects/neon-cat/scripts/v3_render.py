"""Final render of the single-take v3 video: one generated take + the reference's music, no cuts.

usage: v3_render.py <take.mp4> <out.mp4> [--audio-offset s]
The take is one 15 s Ref2VA pass driven by the reference dance from REF_START, so the reference's own music from
REF_START (+ --audio-offset, positive = later music, to correct a measured lag) is already in sync with it.
Video: scaled to 1080x1920 (Lanczos), H.264 High CRF 15, the take's own frame rate. Audio: 30 ms fade-in,
FADE s fade-out at the end, AAC 320k.
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_AUDIO = os.path.join(ROOT, "work", "audio", "fan.wav")
REF_START, FADE = 6.6, 0.9


def main():
    take, out = sys.argv[1], sys.argv[2]
    off = float(sys.argv[sys.argv.index("--audio-offset") + 1]) if "--audio-offset" in sys.argv else 0.0
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                take], capture_output=True, text=True, check=True).stdout)
    af = f"afade=t=in:d=0.03,afade=t=out:st={dur - FADE:.3f}:d={FADE}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", take, "-ss", f"{REF_START + off:.3f}", "-t", f"{dur:.3f}",
                    "-i", SRC_AUDIO, "-map", "0:v:0", "-map", "1:a:0",
                    "-vf", "scale=1080:1920:flags=lanczos,setsar=1", "-c:v", "libx264", "-profile:v", "high",
                    "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    "-af", af, "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest", out], check=True)
    print("wrote", out, f"{dur:.2f} s")


if __name__ == "__main__":
    main()
