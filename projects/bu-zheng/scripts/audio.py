"""Score, sound design and voice mix for 《不爭》 -> work/mix.wav.

Score: an original cue in A minor (pentatonic leaning) at 70 BPM, rendered note by note with the FluidR3 GM
soundfont: piano, strings, cello, a warm pad, koto (standing in for guzheng) and flute (for dizi). It follows the
story: a tight cello pulse for the debate, a hollow chord when she "wins", a lone low piano for the locked door and
the sleepless night, guzheng and flute at the river, a pulse again for the flood in the model, a string swell when
she gives Gu the credit, a warm resolve for the launch at dawn. Sections are anchored to shot starts in
work/shots.json, so re-timing shots keeps the music in step.

Sound design is procedural (meeting-hall room tone and fluorescent hum, rain, river lapping and flowing water,
birds, crowd chuckle, applause, remote clicks, padlock, knocks, wood plane, pouring water, pen and pencil, splash).
Voice lines from tts.py are placed at their subtitle times and duck music and ambience. The clips' native audio is
not used.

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
BPM = 70
BAR = 4 * 60 / BPM
RNG = np.random.default_rng(22)

# ------------------------------------------------------------------------------------------------
# Score

A, B, C, D, E, F, G = 45, 47, 48, 50, 52, 53, 55   # around A2


def chord(root, kind):
    iv = {"maj": (0, 4, 7), "min": (0, 3, 7), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10), "sus2": (0, 2, 7),
          "sus4": (0, 5, 7), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14), "dim": (0, 3, 6)}[kind]
    return [root + i for i in iv]


DEBATE = [chord(A, "min"), chord(A, "sus4"), chord(F, "maj"), chord(E, "sus4")]
HOLLOW = [chord(A, "sus2"), chord(F, "maj7"), chord(A, "sus2"), chord(E, "sus4")]
DARK = [chord(A, "min"), chord(F, "maj7"), chord(D, "min7"), chord(E, "sus4")]
RIVER = [chord(C, "add9"), chord(G, "sus2"), chord(A, "min7"), chord(F, "maj7")]
SWELL = [chord(F, "maj7"), chord(G, "sus2"), chord(A, "min7"), chord(C, "add9")]
DAWN = [chord(C, "add9"), chord(G, "sus2"), chord(F, "maj7"), chord(C, "maj")]

# (shot, offset s, name, progression, intensity, layers)
# layers: pno (arpeggio), pnoL (sparse low piano), mel (piano melody), str, cel (cello), pad, pulse (cello
#         ostinato), timp, koto, shaku (flute melody), hold (one held low note)
SECTIONS = [
    ("S01", 0.0, "debate", DEBATE, 0.50, {"pulse", "pad"}),
    ("S03", 0.0, "slides", DEBATE, 0.72, {"pulse", "pad", "str", "timp"}),
    ("S05", 0.0, "win", HOLLOW, 0.45, {"str", "pad"}),
    ("S06", 0.0, "alone", DARK, 0.26, {"hold"}),
    ("S07", 0.0, "title", RIVER, 0.45, {"koto", "pad", "shaku"}),
    ("S08", 0.0, "locked", DARK, 0.32, {"pnoL", "pad"}),
    ("S10", 0.0, "pressure", DEBATE, 0.50, {"pulse", "pad"}),
    ("S11", 0.0, "door", DARK, 0.30, {"pnoL", "pad"}),
    ("S13", 0.0, "night", DARK, 0.26, {"pnoL"}),
    ("S14", 0.0, "carnegie", DARK, 0.34, {"pnoL", "pad", "mel"}),
    ("S15", 0.0, "dawn_walk", RIVER, 0.40, {"koto", "pad"}),
    ("S16", 0.0, "bend", RIVER, 0.46, {"koto", "pad", "shaku"}),
    ("S17", 0.0, "shed", RIVER, 0.42, {"pno", "pad"}),
    ("S20", 0.0, "grain", RIVER, 0.48, {"pno", "pad", "str"}),
    ("S21", 0.0, "listen", RIVER, 0.40, {"pno", "pad", "shaku"}),
    ("S23", 0.0, "marks", DARK, 0.34, {"pnoL", "pad"}),
    ("S24", 0.0, "memory", DARK, 0.42, {"str", "cel", "pad"}),
    ("S25", 0.0, "question", DEBATE, 0.40, {"pulse", "pad"}),
    ("S26", 0.0, "realize", DARK, 0.24, {"hold"}),
    ("S27", 0.0, "flood", DEBATE, 0.62, {"pulse", "pad", "str", "timp"}),
    ("S28", 0.0, "redraw", SWELL, 0.50, {"pno", "pad"}),
    ("S29", 0.0, "admit", SWELL, 0.50, {"pno", "pad", "str"}),
    ("S30", 0.0, "credit", SWELL, 0.72, {"pno", "mel", "pad", "str", "cel"}),
    ("S31", 0.0, "applause", SWELL, 0.90, {"pno", "mel", "pad", "str", "cel", "shaku"}),
    ("S32", 0.0, "sign", DAWN, 0.55, {"pno", "pad", "koto"}),
    ("S33", 0.0, "launch", DAWN, 0.82, {"pno", "pad", "str", "koto", "shaku"}),
    ("S35", 2.0, "end", DAWN, 0.40, {"pnoL", "pad", "str"}),
]
FADING = ("end", "alone", "night", "realize", "locked")

CH = dict(pno=0, pnoL=1, mel=2, str=3, cel=4, pad=5, pulse=6, timp=7, koto=8, shaku=10, hold=11)
PROG = dict(pno=0, pnoL=0, mel=0, str=49, cel=42, pad=89, pulse=42, timp=47, koto=107, shaku=73, hold=0)
# a simple pentatonic phrase for melody layers: (beat, semitones over the chord root, beats) over two bars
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
            if name in FADING:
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
                    note(tb + k * eighth, CH["pulse"], ch_notes[0] - 12,
                         (42 + 60 * dyn) * (1.2 if k % 4 == 0 else 0.75), eighth * 0.7)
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


def murmur(n):
    """Crowd walla without words: band-limited noise shaped by many slow random syllable envelopes."""
    x = np.zeros(n, np.float32)
    t = np.arange(n) / SR
    for _ in range(14):
        rate = RNG.uniform(3, 6)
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


def lapping(n):
    """River water lapping against stone: low noise swelling in slow irregular waves, with small plips."""
    t = np.arange(n) / SR
    wave = 0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * t + RNG.uniform(0, 6)) * np.sin(2 * np.pi * 0.37 * t + 1.0)
    slosh = bp(noise(n, "pink"), 150, 1400) * wave
    plips = scatter(n, 3, lambda: tone(RNG.uniform(500, 1100), 0.06, 0.02) * RNG.uniform(0.2, 0.7))
    return norm(slosh + 0.3 * plips)


def stream(n):
    """Steady flowing water: broadband rush plus many small gurgles."""
    gurgle = scatter(n, 60, lambda: tone(RNG.uniform(300, 1400), 0.04, 0.012) * RNG.uniform(0.2, 1))
    return norm(bp(noise(n, "pink"), 250, 6000) + 0.5 * gurgle)


def chuckle(dur=2.2):
    """Low crowd chuckle without words: syllable-rate bursts of murmur, dying away."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = np.clip(np.sin(2 * np.pi * 5.5 * t), 0, 1) ** 2 * np.exp(-t / 0.9)
    return norm(murmur(n) * e) * env_ar(n, 0.05, 0.5)


def clap():
    m = int(0.03 * SR)
    return bp(noise(m), 700, 5000) * np.exp(-np.arange(m) / (0.004 * SR))


def applause(dur=4.0, rate=70):
    n = int(dur * SR)
    x = scatter(n, rate, lambda: clap() * RNG.uniform(0.3, 1)) + 0.2 * bp(noise(n, "pink"), 800, 5000)
    return norm(x) * env_ar(n, 0.4, 1.4)


def click():
    m = int(0.05 * SR)
    return norm(bp(noise(m), 2000, 9000) * np.exp(-np.arange(m) / (0.002 * SR)) + 0.3 * tone(3200, 0.05, 0.004))


def lock():
    a = tone(420, 0.5, 0.08) + 0.6 * tone(1130, 0.5, 0.05) + 0.4 * tone(2210, 0.5, 0.03)
    b = bp(noise(int(0.5 * SR)), 300, 4000) * np.exp(-np.arange(int(0.5 * SR)) / (0.01 * SR))
    return norm(a + b)


def knock():
    m = int(0.25 * SR)
    t = np.arange(m) / SR
    return norm(tone(140, 0.25, 0.04) + 0.5 * tone(310, 0.25, 0.02) + 0.4 * lp(noise(m), 1500) * np.exp(-t / 0.01))


def ping(f=1760):
    a, b = tone(f, 0.25, 0.06), tone(f * 1.5, 0.3, 0.08)
    x = np.zeros(int(0.4 * SR), np.float32)
    x[:len(a)] += a
    x[int(0.07 * SR):int(0.07 * SR) + len(b)] += b
    return norm(x)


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
    gurgle = scatter(n, 30, lambda: tone(RNG.uniform(180, 520), 0.05, 0.015) * RNG.uniform(0.3, 1))
    return norm(bp(noise(n, "pink"), 300, 3000) * env_ar(n, 0.15, 0.8) + 0.4 * gurgle)


def plane(dur=1.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = np.sin(np.pi * t / dur) ** 0.6
    shave = bp(noise(n), 1200, 6000) + 0.4 * bp(noise(n), 300, 900)
    return norm(shave * e * (0.8 + 0.2 * np.sin(2 * np.pi * 31 * t)))


def scratch(dur=1.6, lo=2500, hi=8000):
    n = int(dur * SR)
    t = np.arange(n) / SR
    strokes = np.clip(np.sin(2 * np.pi * 2.2 * t) + 0.3, 0, 1)
    return norm(bp(noise(n), lo, hi) * strokes * env_ar(n, 0.05, 0.3))


def paper(dur=1.4):
    n = int(dur * SR)
    return norm(bp(noise(n, "pink"), 1500, 7000) * env_ar(n, 0.2, 0.6))


def splash(dur=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = bp(noise(n, "pink"), 200, 4000) * np.exp(-t / 0.35)
    drops = scatter(n, 25, lambda: tone(RNG.uniform(600, 1800), 0.05, 0.015) * RNG.uniform(0.2, 1)) * np.exp(-t / 0.8)
    return norm(body + 0.5 * drops)


CUES = dict(click=lambda: click() * 0.35, laugh=lambda: chuckle() * 0.6, applause=lambda: applause(4.0, 55) * 0.6,
            applause_warm=lambda: applause(5.0, 90) * 0.75, lock=lambda: lock() * 0.6, knock=lambda: knock() * 0.7,
            ping=lambda: ping() * 0.3, send=lambda: send() * 0.35, paper=lambda: paper() * 0.45,
            plane=lambda: plane() * 0.4, pour=lambda: pour() * 0.5, pen=lambda: scratch(1.6, 1500, 6000) * 0.3,
            pencil=lambda: scratch(2.0, 2500, 8000) * 0.3, splash=lambda: splash() * 0.7, boom=lambda: boom() * 0.45)

AMB = dict(
    hall=lambda n: 0.4 * room(n, 90) + 0.14 * hum(n, 100) + 0.25 * lp(murmur(n), 900) + 0.2 * lp(rain(n, 0.2), 1500),
    rain_door=lambda n: 0.75 * rain(n, 0.6) + 0.2 * room(n, 70),
    rain_far=lambda n: 0.6 * lp(rain(n, 0.3), 3000) + 0.2 * room(n, 60),
    morning_river=lambda n: 0.55 * lapping(n) + 0.25 * room(n, 70) + 0.25 * birds(n, int(0.5 * n / SR)),
    office_rain=lambda n: 0.3 * room(n, 80) + 0.45 * lp(rain(n, 0.4), 2000) + 0.06 * hum(n, 50),
    rain_river=lambda n: 0.8 * rain(n, 0.5) + 0.3 * lapping(n),
    dawn_river=lambda n: 0.5 * lapping(n) + 0.25 * room(n, 60) + 0.35 * birds(n, int(0.8 * n / SR)),
    stream=lambda n: 0.8 * stream(n) + 0.2 * birds(n, int(0.5 * n / SR)),
    shed=lambda n: 0.45 * lapping(n) + 0.3 * room(n, 90) + 0.3 * birds(n, int(0.8 * n / SR)),
    river_steps=lambda n: 0.6 * lapping(n) + 0.35 * birds(n, int(1.0 * n / SR)) + 0.15 * room(n, 60),
    house=lambda n: 0.55 * lp(lapping(n), 1200) + 0.35 * room(n, 70) + 0.15 * birds(n, int(0.3 * n / SR)),
    flood=lambda n: 0.6 * rain(n, 0.9) + 0.6 * stream(n),
    hall_warm=lambda n: 0.4 * room(n, 100) + 0.1 * hum(n, 100) + 0.3 * lp(murmur(n), 1100),
    hall_day=lambda n: 0.4 * room(n, 110) + 0.2 * lp(murmur(n), 1200) + 0.3 * birds(n, int(0.8 * n / SR)),
    launch=lambda n: 0.6 * lapping(n) + 0.4 * birds(n, int(1.2 * n / SR)) + 0.1 * room(n, 60),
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
    """Shen's spoken lines sit in the room; her inner voice is close, dry and warm; Gu is a little further back."""
    tracks = {}
    for spk, chain in dict(
            shen=[HighpassFilter(100), Compressor(threshold_db=-22, ratio=2.5),
                  Reverb(room_size=0.5, damping=0.5, wet_level=0.14, dry_level=0.92, width=0.6)],
            shen_in=[HighpassFilter(110), LowShelfFilter(cutoff_frequency_hz=200, gain_db=2.0),
                     Compressor(threshold_db=-24, ratio=3.0, attack_ms=5, release_ms=120),
                     Reverb(room_size=0.2, damping=0.7, wet_level=0.07, dry_level=0.96, width=0.4)],
            gu=[HighpassFilter(85), LowpassFilter(7500), Compressor(threshold_db=-22, ratio=2.5),
                Reverb(room_size=0.45, damping=0.5, wet_level=0.15, dry_level=0.9, width=0.7)]).items():
        v = np.zeros(N + SR * 4, np.float32)
        for s in DATA["shots"]:
            for sub in s["subs"]:
                if sub["speaker"] != spk:
                    continue
                x, sr = sf.read(os.path.join(ROOT, "work", "tts", f"{sub['id']}.wav"), dtype="float32")
                i = int(sub["t"] * SR)
                v[i:i + len(x)] += x[:len(v) - i] * (0.8 if spk == "shen_in" else 1.0)
        tracks[spk] = Pedalboard(chain)(np.stack([v[:N], v[:N]]).astype(np.float32), SR).T
    v = sum(tracks.values())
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
    music *= 0.2 / rms(music)
    music *= section_gain() * (1 - 0.55 * duck)
    amb *= 0.04 / rms(amb)
    amb *= (1 - 0.4 * duck)
    fx *= 0.06 / rms(fx)
    voice *= 0.21 / rms(voice[voice[:, 0] != 0])
    fade = np.ones(N, np.float32)
    fade[:int(0.5 * SR)] = np.linspace(0, 1, int(0.5 * SR))
    fade[-int(5 * SR):] = np.linspace(1, 0, int(5 * SR)) ** 1.5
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
