"""Score, sound design and voice mix for 《味無味》 -> work/mix.wav.

Score: an original cue in D minor (pentatonic leaning) at 72 BPM, rendered note by note with the FluidR3 GM
soundfont: piano, strings, cello, a warm pad, koto and shakuhachi for colour. It follows the story: a tense low
pulse for the pile-on, a lone piano for the tired night, near-silence when the post is published and again when
she breaks down, shakuhachi for the 4 a.m. truth, a string swell for the second bowl, a warm resolve at dawn.
Sections are anchored to shot starts in work/shots.json, so re-timing shots keeps the music in step.

Sound design is procedural (rain, boiling pot, crowd murmur, phone buzzes and pings, shutters, typing, room
tone, dawn birds). Voice lines from tts.py are placed at their subtitle times and duck music and ambience.
The clips' native audio is not used: it sometimes contains invented speech (see speech_scan.py).

usage: audio.py            (needs work/shots.json and work/tts/*.wav)
"""
import json, os
import numpy as np
import soundfile as sf
import tinysoundfont
from pedalboard import Pedalboard, Reverb, HighpassFilter, LowpassFilter, Compressor, Limiter, LowShelfFilter
from scipy import ndimage, signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF2 = os.path.join(ROOT, "..", "..", "shared", "soundfonts", "FluidR3_GM.sf2")
SR = 48000
DATA = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
SHOT_T = {s["id"]: s["t"] for s in DATA["shots"]}
DUR = DATA["end"]
N = int(DUR * SR)
BPM = 72
BAR = 4 * 60 / BPM
RNG = np.random.default_rng(63)

# ------------------------------------------------------------------------------------------------
# Score

D, E, F, G, A, Bb, C = 50, 52, 53, 55, 57, 58, 48   # around D3


def chord(root, kind):
    iv = {"maj": (0, 4, 7), "min": (0, 3, 7), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10), "sus2": (0, 2, 7),
          "sus4": (0, 5, 7), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14), "dim": (0, 3, 6)}[kind]
    return [root + i for i in iv]


NIGHT = [chord(D, "madd9"), chord(Bb - 12, "maj7"), chord(F, "add9"), chord(C, "sus2")]
TENSE = [chord(D, "min"), chord(D, "sus4"), chord(Bb - 12, "maj"), chord(A - 12, "sus4")]
DARK = [chord(D, "min"), chord(Bb - 12, "maj7"), chord(G - 12, "min7"), chord(A - 12, "sus4")]
TRUTH = [chord(F, "add9"), chord(C, "sus2"), chord(D, "min7"), chord(Bb - 12, "maj7")]
SWELL = [chord(Bb - 12, "maj7"), chord(C, "sus2"), chord(D, "min7"), chord(F, "add9")]
DAWN = [chord(F, "add9"), chord(C, "sus2"), chord(Bb - 12, "maj7"), chord(F, "maj")]

# (shot, offset s, name, progression, intensity, layers)
# layers: pno (arpeggio), pnoL (sparse low piano), mel (piano melody), str, cel (cello), pad, pulse (cello
#         ostinato), timp, koto, shaku (shakuhachi melody), hold (one held low note)
SECTIONS = [
    ("S01", 0.0, "storm", TENSE, 0.70, {"pulse", "pad", "timp", "str"}),
    ("S04", 0.0, "title", NIGHT, 0.45, {"koto", "pad", "shaku"}),
    ("S05", 0.0, "night", NIGHT, 0.40, {"pnoL", "pad"}),
    ("S07", 0.0, "stall", NIGHT, 0.46, {"pno", "pad"}),
    ("S12", 0.0, "type", DARK, 0.34, {"pnoL", "pad"}),
    ("S13", 0.0, "send", DARK, 0.30, {"hold"}),
    ("S14", 0.0, "buzz", DARK, 0.40, {"pnoL", "pad", "pulse"}),
    ("S15", 0.0, "viral", TENSE, 0.85, {"pulse", "pad", "timp", "str", "cel"}),
    ("S17", 0.0, "empty", DARK, 0.36, {"pnoL", "pad"}),
    ("S18", 0.0, "truth", TRUTH, 0.50, {"shaku", "pad", "koto"}),
    ("S19", 3.0, "flip", TENSE, 0.80, {"pulse", "pad", "str", "timp"}),
    ("S20", 0.0, "doxx", TENSE, 0.95, {"pulse", "pad", "str", "cel", "timp"}),
    ("S21", 0.0, "frozen", DARK, 0.22, {"hold"}),
    ("S22", 0.0, "heavy", DARK, 0.30, {"pnoL"}),
    ("S23", 0.0, "return", NIGHT, 0.40, {"pno", "pad"}),
    ("S26", 0.0, "taste", SWELL, 0.62, {"pno", "pad", "str", "koto"}),
    ("S27", 0.0, "tear", SWELL, 0.78, {"pno", "mel", "pad", "str", "cel"}),
    ("S28", 0.0, "kind", SWELL, 0.92, {"pno", "mel", "pad", "str", "cel", "shaku"}),
    ("S29", 0.0, "repost", DAWN, 0.45, {"pno", "pad"}),
    ("S30", 0.0, "dawn", DAWN, 0.70, {"pno", "pad", "str", "koto", "shaku"}),
    ("S32", 2.0, "end", DAWN, 0.40, {"pnoL", "pad", "str"}),
]

CH = dict(pno=0, pnoL=1, mel=2, str=3, cel=4, pad=5, pulse=6, timp=7, koto=8, shaku=10, hold=11)
PROG = dict(pno=0, pnoL=0, mel=0, str=49, cel=42, pad=89, pulse=42, timp=47, koto=107, shaku=77, hold=0)
# a simple pentatonic phrase (scale steps over the chord root, in semitones) for melody layers
# (beat, semitones over the chord root, beats) over two bars
PHRASE = [(0, 7, 1.5), (1.5, 5, 0.5), (2, 3, 1.0), (3, 0, 1.0), (4, 3, 1.5), (5.5, 5, 0.5), (6, 7, 2.0)]


def build_events():
    """List of (time, on, ch, key, vel)."""
    ev = []

    def note(t, ch, key, vel, dur):
        vel = int(np.clip(vel, 1, 127))
        ev.append((max(t, 0), 1, ch, int(key), vel))
        ev.append((max(t, 0) + dur, 0, ch, int(key), 0))

    starts = [SHOT_T[s] + o for s, o, *_ in SECTIONS] + [DUR]
    arp = [0, 2, 1, 3, 4, 2, 3, 1]
    for si, (_, _, name, prog, inten, layers) in enumerate(SECTIONS):
        t0, t1 = starts[si], starts[si + 1]
        nbars = max(int(round((t1 - t0) / BAR)), 1)
        bar_len = (t1 - t0) / nbars           # stretch bars so sections land exactly on their shots
        beat, eighth = bar_len / 4, bar_len / 8
        for b in range(nbars):
            tb = t0 + b * bar_len
            ch_notes = prog[b % len(prog)]
            u = b / max(nbars - 1, 1)
            dyn = inten * (0.85 + 0.25 * u)
            if name in ("end", "frozen", "heavy", "empty"):
                dyn = inten * (1.0 - 0.4 * u)
            spread = sorted({n + 12 * o for n in ch_notes for o in (1, 2)})[:6]
            if "pno" in layers:
                for k in range(8):
                    note(tb + k * eighth + RNG.normal(0, 0.008), CH["pno"], spread[arp[k] % len(spread)],
                         (40 + 46 * dyn) * (1.1 if k in (0, 4) else 1.0) + RNG.normal(0, 3), eighth * 2.6)
            if "pnoL" in layers:
                note(tb, CH["pnoL"], ch_notes[0], 36 + 46 * dyn, bar_len * 1.5)
                note(tb + 5 * eighth, CH["pnoL"], ch_notes[-1] + 12, 28 + 36 * dyn, bar_len)
            for lay, octv, ch in (("mel", 24, "mel"), ("shaku", 24, "shaku")):
                if lay in layers and b % 2 == 0:
                    for bt, step, ln in PHRASE:
                        note(tb + bt * beat, CH[ch], ch_notes[0] + octv + step, 58 + 46 * dyn, ln * beat * 1.05)
            if "koto" in layers:
                for k in (0, 3, 5):
                    note(tb + k * eighth, CH["koto"], spread[(k + b) % len(spread)] + 12, 52 + 40 * dyn, beat * 2)
            if "str" in layers:
                for n in ch_notes[:3]:
                    note(tb, CH["str"], n + 12, (40 + 60 * dyn) * 0.9, bar_len * 1.02)
            if "cel" in layers:
                note(tb, CH["cel"], ch_notes[0] - 12, (45 + 60 * dyn) * 0.95, bar_len * 1.02)
            if "pad" in layers:
                for n in ch_notes:
                    note(tb, CH["pad"], n, (30 + 60 * dyn) * 0.8, bar_len * 1.05)
            if "pulse" in layers:   # cello ostinato on the root, eighths, accent on 1 and 3
                for k in range(8):
                    note(tb + k * eighth, CH["pulse"], ch_notes[0] - 12, (42 + 60 * dyn) * (1.2 if k % 4 == 0 else 0.75),
                         eighth * 0.7)
            if "timp" in layers and b % 2 == 0:
                note(tb, CH["timp"], ch_notes[0] - 12, 45 + 50 * dyn, bar_len)
            if "hold" in layers and b == 0:
                note(tb, CH["hold"], ch_notes[0] - 12, 40, (t1 - t0) * 1.1)
    ev.sort(key=lambda e: (e[0], e[1]))
    return ev


def render_score():
    syn = tinysoundfont.Synth(samplerate=SR, gain=-3)
    sfid = syn.sfload(SF2)
    for name, ch in CH.items():
        syn.program_select(ch, sfid, 0, PROG[name])
    out = np.zeros((N + SR * 6, 2), np.float32)
    pos = 0
    for t, on, ch, key, vel in build_events() + [(DUR + 5.0, 0, 0, 0, 0)]:
        tgt = min(int(t * SR), len(out))
        if tgt > pos:
            buf = np.frombuffer(syn.generate(tgt - pos), dtype=np.float32).reshape(-1, 2)
            out[pos:pos + len(buf)] = buf
            pos = tgt
        if on:
            syn.noteon(ch, key, vel)
        else:
            syn.noteoff(ch, key)
    out = out[:N]
    board = Pedalboard([HighpassFilter(35), Reverb(room_size=0.9, damping=0.5, wet_level=0.36, dry_level=0.7,
                                                    width=1.0), Compressor(threshold_db=-18, ratio=2.0)])
    return board(out.T, SR).T


def section_gain():
    g = np.zeros(N, np.float32)
    starts = [SHOT_T[s] + o for s, o, *_ in SECTIONS] + [DUR]
    for (_, _, _, _, inten, _), t0, t1 in zip(SECTIONS, starts, starts[1:]):
        g[int(t0 * SR):int(t1 * SR)] = -18 + 18 * inten
    g = ndimage.uniform_filter1d(g, int(1.2 * SR), mode="nearest")
    return (10 ** (g / 20)).astype(np.float32)[:, None]


# ------------------------------------------------------------------------------------------------
# Sound design (mono; stereo at the end)


def noise(n, color="white"):
    x = RNG.standard_normal(n).astype(np.float32)
    if color == "pink":
        b, a = [0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400]
        x = signal.lfilter(b, a, x).astype(np.float32)
    elif color == "brown":
        x = signal.lfilter([1], [1, -0.999], x).astype(np.float32)
    return x / (np.abs(x).max() + 1e-9)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x).astype(np.float32)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="low", fs=SR, output="sos"), x).astype(np.float32)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="high", fs=SR, output="sos"), x).astype(np.float32)


def norm(x):
    return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)


def env_ar(n, a, r):
    e = np.ones(n, np.float32)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def tone(hz, dur, decay):
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * hz * t) * np.exp(-t / decay)).astype(np.float32)


def scatter(n, rate, make):
    x = np.zeros(n, np.float32)
    for _ in range(int(rate * n / SR)):
        e = make()
        i = RNG.integers(0, max(n - len(e), 1))
        x[i:i + len(e)] += e[:n - i]
    return x


def rain(n, heavy=0.5):
    hiss = bp(noise(n, "pink"), 800, 9000) * (0.7 + 0.3 * heavy)
    drops = scatter(n, 40 + 80 * heavy, lambda: bp(noise(int(0.012 * SR)), 1500, 7000) * RNG.uniform(0.2, 1))
    gutter = lp(noise(n, "brown"), 400) * 0.4
    return norm(hiss + 0.5 * drops + gutter)


def boil(n):
    bub = scatter(n, 30, lambda: tone(RNG.uniform(180, 520), 0.05, 0.015) * RNG.uniform(0.3, 1))
    return norm(0.6 * bub + 0.5 * lp(noise(n, "brown"), 300) + 0.15 * bp(noise(n, "pink"), 2000, 6000))


def murmur(n):
    """Crowd walla without words: band-limited noise shaped by many slow random syllable envelopes."""
    x = np.zeros(n, np.float32)
    for _ in range(14):
        rate = RNG.uniform(3, 6)
        t = np.arange(n) / SR
        e = np.clip(np.sin(2 * np.pi * rate * t + RNG.uniform(0, 6)) * np.sin(2 * np.pi * 0.3 * t + RNG.uniform(0, 6)),
                    0, 1)
        f0 = RNG.uniform(300, 900)
        x += bp(noise(n, "pink"), f0, f0 * 2.2) * e
    return norm(lp(x, 2500))


def room(n, f=80):
    return norm(lp(noise(n, "brown"), f, 4))


def hum(n, f0=50.0):
    t = np.arange(n) / SR
    return norm(sum(np.sin(2 * np.pi * f0 * k * t) / k for k in (1, 2, 3)).astype(np.float32))


def birds(n, count):
    x = np.zeros(n, np.float32)
    dur = n / SR
    for _ in range(count):
        m = int(RNG.uniform(0.05, 0.14) * SR)
        tt = np.arange(m) / SR
        f = RNG.uniform(2800, 5200) * (1 + RNG.uniform(-0.3, 0.3) * tt / tt[-1])
        i = int(RNG.uniform(0, max(dur - 0.2, 0.1)) * SR)
        x[i:i + m] += (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(m) * RNG.uniform(0.2, 1))[:n - i]
    return norm(x)


def buzz(dur=1.0, f=172):
    n = int(dur * SR)
    t = np.arange(n) / SR
    gate = ((t < 0.35) | ((t > 0.5) & (t < 0.85))).astype(np.float32)
    gate = ndimage.uniform_filter1d(gate, int(0.01 * SR))
    motor = np.sign(np.sin(2 * np.pi * f * t)) * 0.4 + np.sin(2 * np.pi * f * t)
    rattle = bp(noise(n), 1500, 5000) * (np.sin(2 * np.pi * f * t) > 0.95)
    return norm(lp((motor + 0.5 * rattle).astype(np.float32), 2500) * gate)


def ping(f=1760):
    a, b = tone(f, 0.25, 0.06), tone(f * 1.5, 0.3, 0.08)
    x = np.zeros(int(0.4 * SR), np.float32)
    x[:len(a)] += a
    x[int(0.07 * SR):int(0.07 * SR) + len(b)] += b
    return norm(x)


def pings(dur=1.4, count=6):
    x = np.zeros(int(dur * SR), np.float32)
    for k in range(count):
        p = ping(RNG.choice([1568, 1760, 2093, 2349])) * RNG.uniform(0.4, 1)
        i = int(RNG.uniform(0, dur - 0.4) * SR)
        x[i:i + len(p)] += p
    return norm(x)


def shutter():
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    x = bp(noise(n), 1500, 8000) * np.exp(-t / 0.006)
    x[int(0.06 * SR):] += (bp(noise(n), 1000, 6000) * np.exp(-t / 0.01))[:n - int(0.06 * SR)]
    return norm(x)


def typing(dur=4.0):
    n = int(dur * SR)
    taps = scatter(n, 7, lambda: bp(noise(int(0.02 * SR)), 2000, 7000) * np.exp(-np.arange(int(0.02 * SR)) / (0.003 * SR)))
    return norm(taps)


def send():
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    f = 600 * 2 ** (2 * t / 0.3)
    return norm(np.sin(2 * np.pi * np.cumsum(np.minimum(f, 2400)) / SR) * np.exp(-t / 0.12))


def boom(dur=5.0, f=36):
    n = int(dur * SR)
    t = np.arange(n) / SR
    fr = f + 30 * np.exp(-t / 0.4)
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 1.6) + 0.3 * lp(noise(n), 200) * np.exp(-t / 0.7)
    return norm(x) * env_ar(n, 0.01, 1.0)


def pour(dur=2.5):
    n = int(dur * SR)
    return norm(bp(noise(n, "pink"), 300, 3000) * env_ar(n, 0.15, 0.8) + 0.4 * boil(n))


def drip():
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    f = 900 + 1400 * np.exp(-t / 0.02)
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.15))


def delete():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    f = 1200 * 2 ** (-2 * t / 0.4)
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.15) + 0.2 * bp(noise(n), 2000, 6000) * np.exp(-t / 0.05))


CUES = dict(buzz=lambda: buzz() * 0.8, buzz_soft=lambda: lp(buzz(), 900) * 0.5, pings=lambda: pings() * 0.3,
            shutter=lambda: shutter() * 0.6, shutter_flash=lambda: shutter() * 0.7, typing=lambda: typing() * 0.35,
            send=lambda: send() * 0.4, boom=lambda: boom() * 0.9, pour=lambda: pour() * 0.6,
            drip=lambda: drip() * 0.45, delete=lambda: delete() * 0.4)

AMB = dict(
    crowd=lambda n: 0.5 * rain(n, 0.4) + 0.45 * murmur(n) + 0.25 * boil(n),
    rain_far=lambda n: 0.6 * lp(rain(n, 0.3), 3000) + 0.2 * room(n, 60),
    rain_alley=lambda n: 0.85 * rain(n, 0.6) + 0.15 * room(n, 70),
    stall=lambda n: 0.6 * rain(n, 0.4) + 0.45 * boil(n) + 0.06 * hum(n, 50),
    office_night=lambda n: 0.35 * room(n, 90) + 0.12 * hum(n, 50) + 0.08 * bp(noise(n, "pink"), 200, 1200),
    office_day=lambda n: 0.35 * room(n, 110) + 0.3 * lp(murmur(n), 1200) + 0.1 * hum(n, 50),
    room_night=lambda n: 0.3 * room(n, 70) + 0.4 * lp(rain(n, 0.3), 1800),
    dawn_kitchen=lambda n: 0.55 * boil(n) + 0.25 * room(n, 80) + 0.08 * hum(n, 50),
    dawn_alley=lambda n: 0.35 * boil(n) + 0.3 * room(n, 70) + 0.35 * birds(n, int(1.2 * n / SR)),
)


def render_fx():
    fx = np.zeros(N + SR * 8, np.float32)
    amb = np.zeros(N + SR * 8, np.float32)
    xf = 0.6
    for s in DATA["shots"]:
        a, b = int(max(s["t"] - xf, 0) * SR), int(min(s["end"] + xf, DUR) * SR)
        n = b - a
        amb[a:b] += AMB[s["amb"]](n) * env_ar(n, xf, xf)
        for off, cue in s.get("sfx", []):
            c = CUES[cue]()
            i = int((s["t"] + off) * SR)
            fx[i:i + len(c)] += c[:len(fx) - i]
    fx, amb = fx[:N], amb[:N]
    stereo = lambda x, w: np.stack([x, np.roll(x, int(w * SR))], 1)
    board_amb = Pedalboard([Reverb(room_size=0.5, damping=0.6, wet_level=0.18, dry_level=0.85, width=1.0)])
    board_fx = Pedalboard([Reverb(room_size=0.6, damping=0.5, wet_level=0.2, dry_level=0.85, width=1.0)])
    return board_amb(stereo(amb, 0.011).T, SR).T, board_fx(stereo(fx, 0.003).T, SR).T


def render_voice():
    """林晓's inner voice is close and dry; 周伯 sits a little back in the alley."""
    tracks = {}
    for spk, chain in dict(
            lin=[HighpassFilter(110), LowShelfFilter(cutoff_frequency_hz=200, gain_db=1.5),
                 Compressor(threshold_db=-24, ratio=3.0, attack_ms=5, release_ms=120),
                 Reverb(room_size=0.18, damping=0.7, wet_level=0.06, dry_level=0.96, width=0.4)],
            zhou=[HighpassFilter(90), LowpassFilter(7000), Compressor(threshold_db=-22, ratio=2.5),
                  Reverb(room_size=0.45, damping=0.5, wet_level=0.16, dry_level=0.9, width=0.7)]).items():
        v = np.zeros(N + SR * 4, np.float32)
        for s in DATA["shots"]:
            for sub in s["subs"]:
                if sub["speaker"] != spk:
                    continue
                x, sr = sf.read(os.path.join(ROOT, "work", "tts", f"{sub['id']}.wav"), dtype="float32")
                i = int(sub["t"] * SR)
                v[i:i + len(x)] += x[:len(v) - i]
        tracks[spk] = Pedalboard(chain)(np.stack([v[:N], v[:N]]).astype(np.float32), SR).T
    v = tracks["lin"] + tracks["zhou"]
    env = ndimage.uniform_filter1d(np.abs(v[:, 0]), int(0.25 * SR))
    duck = np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
    duck = ndimage.uniform_filter1d(duck, int(0.4 * SR))[:, None]
    return v, duck


def main():
    music = render_score()
    amb, fx = render_fx()
    voice, duck = render_voice()

    def rms(x):
        return np.sqrt(np.mean(x ** 2)) + 1e-9
    music *= 0.13 / rms(music)
    music *= section_gain() * (1 - 0.55 * duck)
    amb *= 0.05 / rms(amb)
    amb *= (1 - 0.4 * duck)
    fx *= 0.06 / rms(fx)
    voice *= 0.21 / rms(voice[voice[:, 0] != 0])
    fade = np.ones(N, np.float32)
    fade[:int(0.5 * SR)] = np.linspace(0, 1, int(0.5 * SR))
    fade[-int(4 * SR):] = np.linspace(1, 0, int(4 * SR)) ** 1.5
    mix = (music + amb + fx + voice) * fade[:, None]
    mix = Pedalboard([Compressor(threshold_db=-18, ratio=1.8, attack_ms=20, release_ms=300),
                      Limiter(threshold_db=-2.0, release_ms=120)])(mix.T.astype(np.float32), SR).T
    mix *= 10 ** (-1.0 / 20) / np.abs(mix).max()
    os.makedirs(os.path.join(ROOT, "work", "audio"), exist_ok=True)
    sf.write(os.path.join(ROOT, "work", "audio", "music.wav"), music, SR)
    sf.write(os.path.join(ROOT, "work", "audio", "sfx.wav"), amb + fx, SR)
    sf.write(os.path.join(ROOT, "work", "audio", "voice.wav"), voice, SR)
    sf.write(os.path.join(ROOT, "work", "mix.wav"), mix, SR, subtype="PCM_24")
    print("wrote work/mix.wav", round(mix.shape[0] / SR, 2), "s peak", float(np.abs(mix).max()))


if __name__ == "__main__":
    main()
