"""Score + sound design for the underground city.

The reference's music is a gentle cinematic piece: piano eighth-note arpeggios over strings and pads,
~112 BPM, tonal centre F (minor, leaning on Db/Eb), mostly harmonic with light percussion and a quiet
breakdown before the last swell. This script writes an original cue in that idiom from a GM soundfont,
coloured for Anatolia: a ney-like flute line, a Phrygian Gb (b2) over F, and frame-drum pulses in the
raid section. Ambience beds and SFX are synthesized procedurally; everything is mixed to work/mix.wav.

usage: audio.py            (needs work/shots.json)
"""
import json, os
import numpy as np
import soundfile as sf
import tinysoundfont
from pedalboard import Pedalboard, Reverb, LowpassFilter, HighpassFilter, Compressor, Limiter, Gain
from scipy import ndimage, signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF2 = os.path.join(ROOT, "..", "..", "shared", "soundfonts", "FluidR3_GM.sf2")
SR = 48000
DATA = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
DUR = DATA["end"]
N = int(DUR * SR)
BPM = 112
BEAT = 60 / BPM
BAR = 4 * BEAT
RNG = np.random.default_rng(85)

# ------------------------------------------------------------------------------------------------
# Score

F, Gb, G, Ab, A, Bb, B, C, Db, D, Eb, E = 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64  # around F3


def chord(root, kind):
    iv = {"maj": (0, 4, 7), "min": (0, 3, 7), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10),
          "sus2": (0, 2, 7), "sus4": (0, 5, 7), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14)}[kind]
    return [root + i for i in iv]


WONDER = [chord(Db, "maj7"), chord(Ab, "add9"), chord(Eb, "sus2"), chord(F, "madd9")]
EARTH = [chord(F, "madd9"), chord(Db, "maj7"), chord(Eb, "sus2"), chord(C, "sus4")]
DEEP = [chord(F, "min"), chord(Gb, "maj7"), chord(Db, "add9"), chord(C, "sus4")]     # Phrygian b2 = descent
WAR = [chord(F, "min"), chord(Gb, "maj"), chord(Eb, "min"), chord(C, "sus4")]
LIFT = [chord(Db, "maj7"), chord(Eb, "sus2"), chord(F, "madd9"), chord(Ab, "add9")]

# Sections are anchored to story beats (seconds); each picks a progression and the active layers.
# intensity drives velocities; layers: pno (arp), pnoL (sparse low piano), str, cel (cello/bass),
# pad, choir, ney (flute melody), drum (frame-drum pulse), timp, bell (single celesta notes)
SECTIONS = [
    (0.0, "intro", EARTH, 0.25, {"pnoL", "pad"}),
    (14.0, "title", WONDER, 0.45, {"pno", "pad", "ney"}),
    (27.0, "carve", EARTH, 0.55, {"pno", "pad", "str", "cel"}),
    (50.0, "levels", WONDER, 0.6, {"pno", "pad", "str", "cel", "ney"}),
    (85.0, "air", LIFT, 0.62, {"pno", "pad", "str", "cel"}),
    (100.0, "deep", DEEP, 0.68, {"pno", "pad", "cel", "str", "choir"}),
    (114.5, "raid", WAR, 0.85, {"pno", "pad", "cel", "str", "drum", "timp"}),
    (143.5, "tunnel", DEEP, 0.75, {"pno", "pad", "cel", "str", "drum", "choir"}),
    (150.5, "wait", EARTH, 0.35, {"pnoL", "pad", "ney"}),
    (164.5, "empty", DEEP, 0.12, {"bell", "pad"}),
    (172.0, "found", LIFT, 0.85, {"pno", "pad", "cel", "str", "choir", "ney"}),
    (187.0, "coda", WONDER, 0.4, {"pno", "pad", "str"}),
]

CH = dict(pno=0, pnoL=1, str=2, cel=3, pad=4, choir=5, ney=6, timp=7, bell=8, drum=10)
PROG = dict(pno=0, pnoL=0, str=49, cel=42, pad=89, choir=52, ney=77, timp=47, bell=8, drum=0)
VOL = dict(pno=1.0, pnoL=0.9, str=0.55, cel=0.6, pad=0.45, choir=0.35, ney=0.7, timp=0.5, bell=0.8, drum=0.6)


def build_events():
    """List of (time, kind, ch, key, vel) with kind in on/off."""
    ev = []

    def note(t, ch, key, vel, dur):
        vel = int(np.clip(vel, 1, 127))
        ev.append((t, 1, ch, key, vel))
        ev.append((t + dur, 0, ch, key, 0))

    bounds = [s[0] for s in SECTIONS] + [DUR]
    arp = [0, 2, 1, 3, 4, 2, 3, 1]  # index into the spread chord tones
    for si, (t0, name, prog, inten, layers) in enumerate(SECTIONS):
        t1 = bounds[si + 1]
        nbars = max(int(round((t1 - t0) / BAR)), 1)
        bar_len = (t1 - t0) / nbars           # stretch bars so sections land exactly on their beats
        eighth = bar_len / 8
        for b in range(nbars):
            tb = t0 + b * bar_len
            ch_notes = prog[b % len(prog)]
            u = b / max(nbars - 1, 1)
            # gentle crescendo inside a section, ritard feel at the end of the last bar
            dyn = inten * (0.85 + 0.25 * u)
            if name in ("wait", "coda", "intro"):
                dyn = inten * (1.0 - 0.5 * u)
            spread = sorted({n + 12 * o for n in ch_notes for o in (1, 2)})[:6]
            if "pno" in layers:
                for k in range(8):
                    key = spread[arp[k] % len(spread)]
                    accent = 1.12 if k in (0, 4) else 1.0
                    note(tb + k * eighth + RNG.normal(0, 0.006), CH["pno"], key,
                         (52 + 50 * dyn) * accent * VOL["pno"] + RNG.normal(0, 3), eighth * 2.4)
                if name in ("found",) and b % 2 == 1:  # melody fragment on top
                    for k, step in enumerate((7, 5, 4, 2)):
                        note(tb + k * 2 * eighth, CH["pno"], ch_notes[0] + 24 + step, 70 + 40 * dyn, eighth * 3)
            if "pnoL" in layers:
                note(tb, CH["pnoL"], ch_notes[0] - 12, 40 + 50 * dyn, bar_len * 1.5)
                note(tb + 3 * eighth, CH["pnoL"], ch_notes[-1] + 12, 30 + 40 * dyn, bar_len)
            if "str" in layers:
                for n in ch_notes[:3]:
                    note(tb, CH["str"], n + 12, (40 + 60 * dyn) * VOL["str"] * 1.6, bar_len * 1.02)
            if "cel" in layers:
                note(tb, CH["cel"], ch_notes[0] - 12, (45 + 60 * dyn) * VOL["cel"] * 1.6, bar_len * 1.02)
            if "pad" in layers:
                for n in ch_notes:
                    note(tb, CH["pad"], n, (30 + 60 * dyn) * VOL["pad"] * 1.8, bar_len * 1.05)
            if "choir" in layers and b % 2 == 0:
                for n in ch_notes[:3]:
                    note(tb, CH["choir"], n + 12, (35 + 60 * dyn) * VOL["choir"] * 2, bar_len * 2.02)
            if "ney" in layers and b % 2 == 0:
                # breathy Phrygian phrase over two bars: F G-flat A-flat ... falling back to F
                phrase = [(0, 0, 3), (3, 1, 1), (4, 3, 2), (6, 1, 2), (8, 0, 4), (12, -2, 2), (14, 0, 2)]
                deg = {-2: Eb, 0: F, 1: Gb, 3: Ab}
                for st, dg, ln in phrase:
                    note(tb + st * eighth, CH["ney"], deg[dg] + 12, (60 + 40 * dyn) * VOL["ney"] * 1.4,
                         ln * eighth * 0.95)
            if "drum" in layers:
                # frame-drum pattern: kick for the low doum, side stick for the tek
                for k, (st, key, v) in enumerate(((0, 36, 1.0), (3, 37, 0.6), (4, 36, 0.8), (6, 37, 0.7))):
                    note(tb + st * eighth, CH["drum"], key, (60 + 50 * dyn) * v * VOL["drum"] * 1.4, eighth)
            if "timp" in layers and b % 2 == 0:
                note(tb, CH["timp"], ch_notes[0] - 24 if ch_notes[0] - 24 >= 36 else ch_notes[0] - 12,
                     45 + 50 * dyn, bar_len)
            if "bell" in layers and b == 0:
                note(tb + 2.5, CH["bell"], F + 24, 80, 4.0)  # the single light in the dark
    ev.sort(key=lambda e: (e[0], e[1]))
    return ev


def render_score():
    syn = tinysoundfont.Synth(samplerate=SR, gain=-3)
    sfid = syn.sfload(SF2)
    for name, ch in CH.items():
        syn.program_select(ch, sfid, 128 if name == "drum" else 0, PROG[name], is_drums=name == "drum")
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
    board = Pedalboard([HighpassFilter(35), Reverb(room_size=0.85, damping=0.45, wet_level=0.33, dry_level=0.72,
                                                    width=1.0), Compressor(threshold_db=-18, ratio=2.0)])
    return board(out.T, SR).T


# ------------------------------------------------------------------------------------------------
# Sound design helpers (all mono -> stereo at the end)

T = np.arange(N) / SR


def noise(n, color="white", rng=RNG):
    x = rng.standard_normal(n).astype(np.float32)
    if color == "pink":
        b, a = [0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400]
        x = signal.lfilter(b, a, x).astype(np.float32)
    elif color == "brown":
        x = signal.lfilter([1], [1, -0.999], x).astype(np.float32)  # leaky integrator ~ brown noise
    return x / (np.abs(x).max() + 1e-9)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="low", fs=SR, output="sos"), x).astype(np.float32)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="high", fs=SR, output="sos"), x).astype(np.float32)


def env_adsr(n, a, r):
    e = np.ones(n, np.float32)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na) if na else 1
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def norm(x):
    return x / (np.abs(x).max() + 1e-9)


def waves(n):
    x = lp(noise(n, "pink"), 1800)
    t = np.arange(n) / SR
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * t / 6.5) ** 2 * (0.7 + 0.3 * np.sin(2 * np.pi * t / 2.3))
    return norm(x * swell)


def bubble(f0=600, dur=0.12, amp=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 2.5 * t / dur)          # rising pitch: a bubble shrinking as it pops free
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (dur * 0.35)) * amp).astype(np.float32)


def bubbles(n, rate, fmin=300, fmax=1600, rng=RNG):
    x = np.zeros(n, np.float32)
    for _ in range(int(rate * n / SR)):
        b = bubble(rng.uniform(fmin, fmax), rng.uniform(0.04, 0.18), rng.uniform(0.2, 1.0))
        i = rng.integers(0, max(n - len(b), 1))
        x[i:i + len(b)] += b[:n - i]
    return x


def rumble(n, f=60):
    return norm(lp(noise(n, "brown"), f, 4))


def hum(n, f0=55):
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f0 * k * t + k) / k for k in (1, 2, 3))
    return (x * (0.8 + 0.2 * np.sin(2 * np.pi * 0.13 * t))).astype(np.float32) / 2


def ping(f=1450, dur=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.35) + 0.4 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t / 0.15)
    return (x * env_adsr(n, 0.004, 0.2)).astype(np.float32)


def creak(dur=1.6, f0=90, rng=RNG):
    # metal stress: a slowly gliding, stick-slip-modulated resonance
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.35 * np.sin(np.pi * t / dur)) * (1 + 0.02 * rng.standard_normal(n).cumsum() / np.sqrt(n))
    pulses = (np.sin(2 * np.pi * np.cumsum(f) / SR) > 0.6).astype(np.float32)
    x = bp(pulses + 0.3 * noise(n), f0 * 0.8, f0 * 6)
    return norm(x) * env_adsr(n, dur * 0.3, dur * 0.4)


def boom(dur=4.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 38 + 30 * np.exp(-t / 0.4)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 1.4) + 0.3 * lp(noise(n), 200) * np.exp(-t / 0.6)
    return norm(x.astype(np.float32)) * env_adsr(n, 0.01, 1.0)


def winch(dur=4.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    motor = np.sin(2 * np.pi * np.cumsum(110 + 25 * np.sin(2 * np.pi * 0.7 * t)) / SR)
    clank = np.zeros(n, np.float32)
    for k in np.arange(0.2, dur, 0.33):
        i = int(k * SR); m = min(int(0.08 * SR), n - i)
        clank[i:i + m] += bp(noise(m), 1500, 5000) * np.exp(-np.arange(m) / SR / 0.015)
    return norm(0.5 * motor + 0.6 * clank + 0.2 * bp(noise(n), 200, 1200)) * env_adsr(n, 0.3, 0.8)


def splash(dur=3.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = hp(noise(n), 300) * np.exp(-t / 0.35) + lp(noise(n), 400) * np.exp(-t / 0.8)
    return norm(x + 0.5 * bubbles(n, 25, 200, 900)) * env_adsr(n, 0.005, 1.2)


def underwater_whoosh(dur=3.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = lp(noise(n, "pink"), 500) * np.sin(np.pi * t / dur) ** 2
    return norm(x + 0.8 * bubbles(n, 60, 250, 1200) * np.exp(-t / 0.9))


def shimmer(dur=4.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for k in range(18):
        f = RNG.choice([F, Ab, C, Eb]) + 36 + 12 * RNG.integers(0, 2)
        hz = 440 * 2 ** ((f - 69) / 12)
        i = int(RNG.uniform(0, dur - 1.5) * SR)
        m = int(1.5 * SR)
        tt = np.arange(m) / SR
        x[i:i + m] += np.sin(2 * np.pi * hz * tt) * np.exp(-tt / 0.5) * RNG.uniform(0.3, 1)
    return norm(x) * env_adsr(n, 0.5, 1.0)


def click_train(dur=4.0):
    # sperm whale echolocation: sharp broadband clicks, irregular spacing
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    t = 0.1
    while t < dur - 0.05:
        i = int(t * SR); m = int(0.006 * SR)
        x[i:i + m] += bp(noise(m), 2000, 12000) * np.hanning(m)
        t += RNG.uniform(0.35, 0.9) if RNG.random() > 0.3 else RNG.uniform(0.05, 0.12)
    return norm(x)


def whale_moan(dur=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 70 + 40 * np.sin(np.pi * t / dur) + 8 * np.sin(2 * np.pi * 3 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(f * 2) / SR)
    return norm(x.astype(np.float32)) * env_adsr(n, 1.5, 2.0)


def lights(on=True, dur=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    clunk = lp(noise(n), 900) * np.exp(-t / 0.05)
    buzz = np.sin(2 * np.pi * 120 * t) * (np.exp(-t / 0.6) if not on else (1 - np.exp(-t / 0.2)) * np.exp(-t / 0.8))
    tone = np.sin(2 * np.pi * np.cumsum(np.full(n, 1.0) * (2400 if on else 1800) * (1 + (t if on else -t) * 0.3)) / SR) * np.exp(-t / 0.25)
    return norm(clunk + 0.25 * buzz + 0.12 * tone) * env_adsr(n, 0.002, 0.3)


def landing(dur=4.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * np.cumsum(45 + 25 * np.exp(-t / 0.1)) / SR) * np.exp(-t / 0.45)
    silt = lp(noise(n, "pink"), 700) * np.exp(-((t - 0.8) / 0.9) ** 2)
    return norm(thud + 0.6 * silt) * env_adsr(n, 0.005, 1.0)


def paper(dur=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = hp(noise(n), 1500) * (np.sin(np.pi * t / dur) ** 3) * (0.6 + 0.4 * (RNG.random(n) > 0.97))
    return norm(x) * 0.6


def vent_roar(n):
    t = np.arange(n) / SR
    x = lp(noise(n, "brown"), 180) + 0.35 * bp(noise(n), 300, 1500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.4 * t))
    return norm(x)


def hammer(dur=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * np.cumsum(80 + 60 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.12)
    crack = bp(noise(n), 800, 5000) * np.exp(-t / 0.04)
    return norm(thud + 0.7 * crack) * env_adsr(n, 0.001, 0.2)


def chisel(dur=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ring = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((2900, 0.05), (4700, 0.03), (6100, 0.02)))
    grit = bp(noise(n), 2000, 9000) * np.exp(-t / 0.03)
    return norm(0.6 * ring + grit + 0.4 * lp(noise(n), 300) * np.exp(-t / 0.05)) * env_adsr(n, 0.001, 0.1)


def crumble(dur=2.5):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for _ in range(60):
        i = int(RNG.uniform(0, dur * 0.7) * SR); m = int(RNG.uniform(0.01, 0.05) * SR)
        x[i:i + m] += bp(noise(m), 300, 4000) * np.hanning(m) * RNG.uniform(0.2, 1)
    return norm(x + 0.3 * lp(noise(n, "pink"), 500) * np.exp(-np.arange(n) / SR / 0.8))


def wind(n, lo=150, hi=900, rate=0.12):
    t = np.arange(n) / SR
    x = bp(noise(n, "pink"), lo, hi)
    gust = 0.55 + 0.45 * np.sin(2 * np.pi * rate * t + 1) * np.sin(2 * np.pi * rate * 0.37 * t)
    return norm(x * gust)


def drip(dur=1.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 1200 * (1 + 1.2 * np.clip(t / 0.03, 0, 1))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05)).astype(np.float32) * env_adsr(n, 0.001, 0.05)


def bell(f0=880, dur=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f0 * r * t) * np.exp(-t / d)
            for r, a, d in ((1, 1, 0.8), (2.76, 0.5, 0.4), (5.4, 0.25, 0.2), (0.5, 0.3, 1.0)))
    return norm(x.astype(np.float32)) * env_adsr(n, 0.002, 0.3)


def goat_bell():
    return np.concatenate([bell(1350, 0.6), bell(1420, 0.5) * 0.7, bell(1380, 0.9) * 0.5])


def hooves(dur=5.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    t = 0.0
    while t < dur - 0.1:
        for off in (0, 0.07, 0.17, 0.24):          # gallop: four beats per stride
            i = int((t + off) * SR); m = int(0.05 * SR)
            if i + m < n:
                x[i:i + m] += lp(noise(m), 400) * np.exp(-np.arange(m) / SR / 0.012) * RNG.uniform(0.5, 1)
        t += 0.36 + RNG.uniform(-0.02, 0.02)
    tt = np.arange(n) / SR
    return norm(x) * np.clip(tt / dur * 1.5, 0, 1) * env_adsr(n, 0.5, 0.8)


def footsteps(dur=5.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for _ in range(int(dur * 7)):
        i = int(RNG.uniform(0, dur - 0.2) * SR); m = int(0.12 * SR)
        x[i:i + m] += (bp(noise(m), 200, 2500) * np.exp(-np.arange(m) / SR / 0.03)) * RNG.uniform(0.3, 1)
    return norm(x) * env_adsr(n, 0.4, 0.8)


def stone_roll(dur=3.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    grind = lp(noise(n, "brown"), 220, 4) * (0.7 + 0.3 * np.sin(2 * np.pi * 2.2 * t))
    grit = bp(noise(n), 500, 2500) * (RNG.random(n) > 0.995) * 4
    return norm(grind + 0.2 * lp(grit, 3000)) * env_adsr(n, 0.4, 0.6)


def murmur(n):
    # low indistinct voices: band-passed noise with syllable-rate envelopes
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for k in range(4):
        rate = RNG.uniform(3, 5)
        syl = np.clip(np.sin(2 * np.pi * rate * t + RNG.uniform(0, 6)), 0, 1) ** 2
        syl *= np.clip(np.sin(2 * np.pi * 0.2 * t + k), 0, 1)
        x += bp(noise(n), 250 + 60 * k, 900 + 100 * k) * syl
    return norm(x)


def fire(n):
    crack = np.zeros(n, np.float32)
    for _ in range(int(n / SR * 9)):
        i = RNG.integers(0, n - 400)
        crack[i:i + 200] += hp(noise(200), 2000) * RNG.uniform(0.2, 1)
    return norm(0.6 * lp(noise(n, "pink"), 300) + crack)


CUES = dict(
    hammer=lambda: hammer() * 0.9,
    crumble=lambda: crumble() * 0.7,
    wind_gust=lambda: wind(int(4 * SR), 200, 1400, 0.25) * env_adsr(int(4 * SR), 0.8, 2.0) * 0.7,
    drip=lambda: drip() * 0.35,
    boom_soft=lambda: boom(5.0) * 0.9,
    chisel=lambda: chisel() * 0.55,
    rope=lambda: creak(2.0, 160) * 0.35,
    rubble=lambda: crumble(2.0) * 0.5,
    paper=lambda: paper(),
    goat_bell=lambda: goat_bell() * 0.3,
    fire=lambda: fire(int(5 * SR)) * env_adsr(int(5 * SR), 1.0, 2.0) * 0.3,
    wind_shaft=lambda: wind(int(6 * SR), 100, 700, 0.15) * env_adsr(int(6 * SR), 1.5, 2.5) * 0.7,
    bucket=lambda: np.concatenate([creak(1.2, 140) * 0.3, drip(0.6) * 0.6, drip(0.6) * 0.4]),
    murmur=lambda: murmur(int(5 * SR)) * env_adsr(int(5 * SR), 1.5, 2.0) * 0.3,
    hooves=lambda: hooves(6.5) * 0.5,
    bell=lambda: bell(523, 3.0) * 0.45,
    footsteps=lambda: footsteps(6.0) * 0.45,
    stone_roll=lambda: stone_roll() * 0.8,
    stone_thud=lambda: landing(3.0) * 0.9,
    torch=lambda: fire(int(3 * SR)) * env_adsr(int(3 * SR), 0.3, 1.0) * 0.4,
)

# Ambience beds per shot (gain): underground spaces share a low room tone, with wind near shafts.
ROOM = lambda n: lp(noise(n, "brown"), 90, 4)
AMB = dict(
    house=lambda n: 0.3 * ROOM(n) + 0.1 * wind(n, 300, 1200, 0.1),
    cave=lambda n: 0.45 * ROOM(n) + 0.12 * wind(n, 120, 500, 0.08),
    plain=lambda n: 0.5 * wind(n, 200, 2500, 0.1) + 0.05 * hp(noise(n), 5000),
    stable=lambda n: 0.4 * ROOM(n) + 0.12 * wind(n, 120, 500, 0.08),
    kitchen=lambda n: 0.35 * ROOM(n) + 0.3 * fire(n),
    shaft=lambda n: 0.3 * ROOM(n) + 0.45 * wind(n, 90, 700, 0.12),
    well=lambda n: 0.45 * ROOM(n) + 0.05 * hum(n, 62),
    hall=lambda n: 0.35 * ROOM(n) + 0.25 * murmur(n),
    church=lambda n: 0.5 * ROOM(n) + 0.08 * hum(n, 44),
    crowd=lambda n: 0.3 * ROOM(n) + 0.35 * murmur(n),
    tense=lambda n: 0.55 * ROOM(n) + 0.06 * hum(n, 41),
    tunnel=lambda n: 0.4 * ROOM(n) + 0.3 * wind(n, 80, 400, 0.06),
    empty=lambda n: 0.35 * ROOM(n) + 0.25 * wind(n, 150, 900, 0.05),
    today=lambda n: 0.25 * ROOM(n) + 0.35 * wind(n, 200, 1500, 0.1),
    card=lambda n: 0.05 * lp(noise(n, "pink"), 3000),
    end=lambda n: 0.45 * wind(n, 200, 2500, 0.1),
)
DRIP_AMB = {"cave", "well", "church", "tense", "tunnel", "empty"}


def render_fx():
    fx = np.zeros(N + SR * 8, np.float32)
    amb = np.zeros(N + SR * 8, np.float32)
    xf = 1.2
    for s in DATA["shots"]:
        a, b = int(max(s["t"] - xf, 0) * SR), int(min(s["end"] + xf, DUR) * SR)
        n = b - a
        bed = AMB[s["amb"]](n) * env_adsr(n, xf, xf)
        amb[a:b] += bed
        if s["amb"] in DRIP_AMB:   # sparse water drips mark the underground spaces
            for k in np.arange(RNG.uniform(1.0, 2.5), s["dur"], RNG.uniform(2.2, 3.4)):
                p = drip(1.0) * RNG.uniform(0.08, 0.16)
                i = int((s["t"] + k) * SR)
                fx[i:i + len(p)] += p[:len(fx) - i]
        for off, cue in s["sfx"]:
            c = CUES[cue]()
            i = int((s["t"] + off) * SR)
            fx[i:i + len(c)] += c[:len(fx) - i]
    fx, amb = fx[:N], amb[:N]
    stereo = lambda x, w: np.stack([x, np.roll(x, int(w * SR))], 1)
    # stone rooms: short bright early reflections, long dark tail
    board_amb = Pedalboard([Reverb(room_size=0.7, wet_level=0.25, dry_level=0.8, width=1.0)])
    board_fx = Pedalboard([Reverb(room_size=0.8, damping=0.35, wet_level=0.3, dry_level=0.8, width=1.0)])
    return board_amb(stereo(amb, 0.011).T, SR).T, board_fx(stereo(fx, 0.004).T, SR).T


def section_gain():
    """Smooth per-sample music gain following the story arc (section intensity -> dB)."""
    g = np.zeros(N, np.float32)
    bounds = [x[0] for x in SECTIONS] + [DUR]
    for (t0, _, _, inten, _), t1 in zip(SECTIONS, bounds[1:]):
        g[int(t0 * SR):int(t1 * SR)] = -16 + 16 * inten
    k = int(2.0 * SR)  # 2 s glide between sections
    g = ndimage.uniform_filter1d(g, k, mode="nearest")
    return (10 ** (g / 20)).astype(np.float32)[:, None]


def main():
    music = render_score()
    amb, fx = render_fx()

    def rms(x):
        return np.sqrt(np.mean(x ** 2)) + 1e-9
    music *= 0.16 / rms(music)
    music *= section_gain()
    amb *= 0.05 / rms(amb)
    fx *= 0.05 / rms(fx)
    fade = np.ones(N, np.float32)
    fade[:int(1.0 * SR)] = np.linspace(0, 1, int(1.0 * SR))
    fade[-int(4 * SR):] = np.linspace(1, 0, int(4 * SR)) ** 1.5
    mix = (music + amb + fx) * fade[:, None]
    mix = Pedalboard([Compressor(threshold_db=-20, ratio=1.6, attack_ms=40, release_ms=400),
                      Limiter(threshold_db=-3.0, release_ms=120)])(mix.T.astype(np.float32), SR).T
    mix *= 10 ** (-1.0 / 20) / np.abs(mix).max()   # true-peak safety: normalise to -1 dBFS
    os.makedirs(os.path.join(ROOT, "work", "audio"), exist_ok=True)
    sf.write(os.path.join(ROOT, "work", "audio", "music.wav"), music, SR)
    sf.write(os.path.join(ROOT, "work", "audio", "sfx.wav"), amb + fx, SR)
    sf.write(os.path.join(ROOT, "work", "mix.wav"), mix, SR, subtype="PCM_24")
    print("wrote work/mix.wav", mix.shape[0] / SR, "s peak", float(np.abs(mix).max()))


if __name__ == "__main__":
    main()
