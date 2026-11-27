"""Score + sound design for the smog film.

The reference's music is a gentle cinematic piece: piano eighth-note arpeggios over strings and pads,
~112 BPM, tonal centre F (minor, leaning on Db/Eb), mostly harmonic with light percussion and a quiet
breakdown before the last swell. This cue keeps that idiom and instrumentation but slows to 104 BPM and
sits mostly in F minor: it darkens as the fog thickens, drops to a lone bell for the death toll, and lifts
for the Clean Air Act. Ambience beds and SFX are synthesized procedurally and mixed to work/mix.wav.

usage: audio.py            (needs work/shots.json)
"""
import json, os
import numpy as np
import soundfile as sf
import tinysoundfont
from pedalboard import Pedalboard, Reverb, HighpassFilter, Compressor, Limiter
from scipy import ndimage, signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF2 = os.path.join(ROOT, "..", "..", "shared", "soundfonts", "FluidR3_GM.sf2")
SR = 48000
DATA = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
DUR = DATA["end"]
N = int(DUR * SR)
BPM = 104
BEAT = 60 / BPM
BAR = 4 * BEAT
RNG = np.random.default_rng(1952)

# ------------------------------------------------------------------------------------------------
# Score

F, Gb, G, Ab, A, Bb, B, C, Db, D, Eb, E = 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64  # around F3


def chord(root, kind):
    iv = {"maj": (0, 4, 7), "min": (0, 3, 7), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10),
          "sus2": (0, 2, 7), "sus4": (0, 5, 7), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14)}[kind]
    return [root + i for i in iv]


CITY = [chord(F, "madd9"), chord(Db, "maj7"), chord(Ab, "add9"), chord(Eb, "sus2")]
DARK = [chord(F, "min"), chord(Db, "maj7"), chord(Bb, "min7"), chord(C, "sus4")]
DEEP = [chord(F, "madd9"), chord(Gb, "maj7"), chord(Db, "add9"), chord(C, "sus4")]   # Neapolitan Gb = suffocation
LIFT = [chord(Db, "maj7"), chord(Eb, "sus2"), chord(F, "madd9"), chord(Ab, "add9")]

# Sections anchored to story beats (seconds): progression, intensity, active layers.
# layers: pno (arp), pnoL (sparse low piano), str, cel (cello/bass), pad, choir, timp, bell, glock
SECTIONS = [
    (0.0, "intro", CITY, 0.32, {"pno", "pad"}),
    (7.5, "title", CITY, 0.55, {"pno", "pad", "str"}),
    (13.5, "coal", CITY, 0.48, {"pno", "pad", "str", "cel"}),
    (34.5, "still", DARK, 0.3, {"pnoL", "pad"}),
    (41.5, "inversion", DARK, 0.42, {"pno", "pad", "glock"}),
    (50.5, "fog", DARK, 0.6, {"pno", "pad", "cel", "str", "timp"}),
    (71.5, "poison", DARK, 0.7, {"pno", "pad", "cel", "str", "timp", "choir"}),
    (85.5, "chem", DEEP, 0.5, {"pno", "pad", "glock"}),
    (94.5, "body", DEEP, 0.75, {"pno", "pad", "cel", "str", "choir", "timp"}),
    (115.5, "coffins", DEEP, 0.85, {"pno", "pad", "cel", "str", "choir", "timp"}),
    (122.5, "toll", DARK, 0.14, {"bell"}),
    (131.0, "wind", LIFT, 0.55, {"pno", "pad", "str"}),
    (138.5, "grief", DARK, 0.55, {"pno", "pad", "cel", "str", "choir"}),
    (146.0, "clean", LIFT, 0.9, {"pno", "pad", "cel", "str", "choir", "timp"}),
    (161.0, "coda", CITY, 0.45, {"pno", "pad", "str"}),
    (169.0, "end", CITY, 0.3, {"pnoL", "pad", "str"}),
]

CH = dict(pno=0, pnoL=1, str=2, cel=3, pad=4, choir=5, glock=6, timp=7, bell=8)
PROG = dict(pno=0, pnoL=0, str=49, cel=42, pad=89, choir=52, glock=9, timp=47, bell=14)  # bell = tubular bells
VOL = dict(pno=1.0, pnoL=0.9, str=0.55, cel=0.6, pad=0.45, choir=0.35, glock=0.3, timp=0.5, bell=0.8)


def build_events():
    """List of (time, kind, ch, key, vel) with kind in on/off."""
    ev = []

    def note(t, ch, key, vel, dur):
        vel = int(np.clip(vel, 1, 127))
        ev.append((t, 1, ch, key, vel))
        ev.append((t + dur, 0, ch, key, 0))

    bounds = [s[0] for s in SECTIONS] + [DUR]
    arp = [0, 2, 1, 3, 4, 2, 3, 1]
    for si, (t0, name, prog, inten, layers) in enumerate(SECTIONS):
        t1 = bounds[si + 1]
        nbars = max(int(round((t1 - t0) / BAR)), 1)
        bar_len = (t1 - t0) / nbars           # stretch bars so sections land exactly on their beats
        eighth = bar_len / 8
        for b in range(nbars):
            tb = t0 + b * bar_len
            ch_notes = prog[b % len(prog)]
            u = b / max(nbars - 1, 1)
            dyn = inten * (0.85 + 0.25 * u)
            if name in ("still", "coda", "end"):
                dyn = inten * (1.0 - 0.5 * u)
            spread = sorted({n + 12 * o for n in ch_notes for o in (1, 2)})[:6]
            if "pno" in layers:
                for k in range(8):
                    key = spread[arp[k] % len(spread)]
                    accent = 1.12 if k in (0, 4) else 1.0
                    note(tb + k * eighth + RNG.normal(0, 0.006), CH["pno"], key,
                         (50 + 50 * dyn) * accent * VOL["pno"] + RNG.normal(0, 3), eighth * 2.4)
                if name in ("title", "clean") and b % 2 == 1:  # melody fragment on top
                    for k, step in enumerate((7, 5, 3, 2)):
                        note(tb + k * 2 * eighth, CH["pno"], ch_notes[0] + 24 + step, 70 + 40 * dyn, eighth * 3)
                if name in ("fog", "body", "coffins") and b % 4 == 3:  # falling sigh
                    for k, step in enumerate((8, 7, 5, 3)):
                        note(tb + (4 + k) * eighth, CH["pno"], F + 24 + step, 62 + 35 * dyn, eighth * 2.5)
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
            if "glock" in layers:
                for k in RNG.choice(8, size=2, replace=False):
                    note(tb + k * eighth, CH["glock"], spread[RNG.integers(len(spread))] + 24, 45 + 25 * dyn, eighth * 4)
            if "timp" in layers and b % 2 == 0:
                note(tb, CH["timp"], ch_notes[0] - 24 if ch_notes[0] - 24 >= 36 else ch_notes[0] - 12,
                     45 + 50 * dyn, bar_len)
            if "bell" in layers and b in (0, 2):
                note(tb + 0.4, CH["bell"], F + 12, 70, 5.0)  # a single low bell for the death toll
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
    board = Pedalboard([HighpassFilter(35), Reverb(room_size=0.85, damping=0.5, wet_level=0.33, dry_level=0.72,
                                                    width=1.0), Compressor(threshold_db=-18, ratio=2.0)])
    return board(out.T, SR).T


# ------------------------------------------------------------------------------------------------
# Sound design helpers (mono, stereo at the end)


def noise(n, color="white", rng=RNG):
    x = rng.standard_normal(n).astype(np.float32)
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


def env_adsr(n, a, r):
    e = np.ones(n, np.float32)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na) if na else 1
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def norm(x):
    return x / (np.abs(x).max() + 1e-9)


def scatter(n, rate, make, rng=RNG):
    """Place `rate`-per-second random events built by make() across n samples."""
    x = np.zeros(n, np.float32)
    for _ in range(int(rate * n / SR)):
        e = make()
        i = rng.integers(0, max(n - len(e), 1))
        x[i:i + len(e)] += e[:n - i]
    return x


def rumble(n, f=60):
    return norm(lp(noise(n, "brown"), f, 4))


def traffic(n):
    """Distant 1950s city: low engine drone with slow swells."""
    t = np.arange(n) / SR
    x = lp(noise(n, "brown"), 220, 4) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 7.3) * np.sin(2 * np.pi * t / 3.1))
    return norm(x)


def bell(f0=196.0, dur=6.0, amp=1.0):
    """Struck church bell: inharmonic partials (hum, prime, tierce, quint, nominal) with long decays."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    parts = [(0.5, 1.0, 3.5), (1.0, 0.8, 2.6), (1.2, 0.5, 2.0), (1.5, 0.35, 1.6), (2.0, 0.45, 1.3), (2.6, 0.2, 0.8)]
    x = sum(a * np.sin(2 * np.pi * f0 * r * t + r) * np.exp(-t / d) for r, a, d in parts)
    strike = bp(noise(n), 1500, 6000) * np.exp(-t / 0.02) * 0.3
    return norm((x + strike).astype(np.float32)) * env_adsr(n, 0.002, 1.0) * amp


def foghorn(dur=4.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 110 * (1 + 0.004 * np.sin(2 * np.pi * 5 * t))
    ph = np.cumsum(f) / SR
    saw = 2 * (ph % 1) - 1
    x = lp(saw.astype(np.float32), 600, 4) + 0.3 * lp(np.sign(np.sin(2 * np.pi * ph * 0.5)).astype(np.float32), 300)
    return norm(x) * env_adsr(n, 0.4, 1.6)


def crackle(n, rate=14):
    def pop():
        m = int(RNG.uniform(0.002, 0.012) * SR)
        return (hp(noise(m), 1200) * np.exp(-np.arange(m) / SR / 0.003) * RNG.uniform(0.2, 1)).astype(np.float32)
    return scatter(n, rate, pop)


def fire(n):
    t = np.arange(n) / SR
    roar = lp(noise(n, "pink"), 500) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.6 * t + np.sin(2 * np.pi * 0.23 * t)))
    return norm(0.6 * roar + crackle(n))


def cough(rng=RNG):
    """2-3 harsh bursts: voiced buzz + breath noise through a throat formant, fast attack, short decay."""
    bursts = rng.integers(2, 4)
    out = []
    f0 = rng.uniform(110, 190)
    for k in range(bursts):
        dur = rng.uniform(0.16, 0.26) * (1.0 if k == 0 else 0.8)
        m = int(dur * SR)
        t = np.arange(m) / SR
        buzz = np.sign(np.sin(2 * np.pi * f0 * (1 - 0.3 * t / dur) * t)).astype(np.float32)
        x = bp(noise(m, rng=rng), 350, 2600) * 1.0 + 0.35 * bp(buzz, 300, 1800)
        e = (1 - np.exp(-t / 0.006)) * np.exp(-t / (dur * 0.35))
        out.append(x * e)
        out.append(np.zeros(int(rng.uniform(0.07, 0.16) * SR), np.float32))
    return norm(np.concatenate(out)).astype(np.float32)


def coughs(n, rate):
    return scatter(n, rate, lambda: cough() * RNG.uniform(0.15, 0.6))


def murmur(n):
    """Indoor crowd: many band-limited 'syllable' bursts."""
    def syl():
        m = int(RNG.uniform(0.08, 0.25) * SR)
        f = RNG.uniform(300, 900)
        return (bp(noise(m), f, f * 1.8) * np.hanning(m) * RNG.uniform(0.2, 1)).astype(np.float32)
    return norm(scatter(n, 40, syl) + 0.3 * lp(noise(n, "pink"), 1200))


def footsteps(dur=4.0, rate=1.8):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for t in np.arange(0.1, dur - 0.1, 1 / rate):
        i = int((t + RNG.normal(0, 0.02)) * SR)
        m = int(0.07 * SR)
        x[i:i + m] += (bp(noise(m), 150, 2500) * np.exp(-np.arange(m) / SR / 0.012))[:n - i]
    return norm(x) * env_adsr(n, 0.5, 1.0)


def bus_idle(dur=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    firing = (np.sin(2 * np.pi * 22 * t) > 0.4).astype(np.float32)
    x = lp(firing * noise(n) + 0.4 * np.sin(2 * np.pi * 44 * t), 300, 4)
    return norm(x) * env_adsr(n, 0.6, 1.5)


def cattle(dur=2.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 95 + 50 * np.sin(np.pi * t / dur) ** 0.7
    ph = np.cumsum(f) / SR
    x = sum(np.sin(2 * np.pi * ph * k) / k for k in range(1, 9))
    x = bp(x.astype(np.float32), 200, 1400) + 0.15 * bp(noise(n), 300, 2000)
    return norm(x) * env_adsr(n, 0.25, 0.7)


def breath(dur=6.0):
    """Laboured, wheezing breathing: inhale/exhale noise with a whistle on the inhale."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    cyc = 2.4
    ph = (t % cyc) / cyc
    inhale = np.clip(np.sin(np.pi * ph / 0.45), 0, 1) * (ph < 0.45)
    exhale = np.clip(np.sin(np.pi * (ph - 0.5) / 0.45), 0, 1) * (ph > 0.5) * (ph < 0.95)
    air = bp(noise(n), 500, 3500)
    wheeze = np.sin(2 * np.pi * np.cumsum(900 + 250 * ph) / SR) * 0.12
    x = air * (inhale * 0.9 + exhale * 0.6) + wheeze * inhale
    heart = np.zeros(n, np.float32)
    for k in np.arange(0.2, dur, 0.82):
        for off, a in ((0, 1.0), (0.17, 0.6)):
            i = int((k + off) * SR); m = int(0.12 * SR)
            tt = np.arange(m) / SR
            heart[i:i + m] += (np.sin(2 * np.pi * 48 * tt) * np.exp(-tt / 0.04) * a)[:n - i]
    return norm(x + 0.9 * heart) * env_adsr(n, 0.4, 1.0)


def clock(dur=6.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for k, t in enumerate(np.arange(0.05, dur, 0.5)):
        i = int(t * SR); m = int(0.02 * SR)
        f = 3200 if k % 2 else 2600
        x[i:i + m] += (np.sin(2 * np.pi * f * np.arange(m) / SR) * np.exp(-np.arange(m) / SR / 0.004))[:n - i]
    return norm(x)


def hammer(dur=5.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    t = 0.2
    while t < dur - 0.3:
        i = int(t * SR); m = int(0.25 * SR)
        tt = np.arange(m) / SR
        hit = bp(noise(m), 400, 3000) * np.exp(-tt / 0.02) + 0.5 * np.sin(2 * np.pi * 180 * tt) * np.exp(-tt / 0.05)
        x[i:i + m] += hit[:n - i]
        t += RNG.choice([0.45, 0.45, 0.9, 1.6])
    return norm(x)


def wind(n, gust=False):
    t = np.arange(n) / SR
    g = 0.5 + 0.5 * np.sin(2 * np.pi * t / 5.0) ** 2
    if gust:
        g = np.clip(t / (n / SR) * 1.5, 0, 1) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 1.7))
    x = bp(noise(n, "pink"), 200, 1600) * g + 0.3 * hp(noise(n), 3000) * g ** 2
    return norm(x)


def birds(dur=6.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for _ in range(14):
        m = int(RNG.uniform(0.05, 0.14) * SR)
        tt = np.arange(m) / SR
        f = RNG.uniform(2800, 5200) * (1 + RNG.uniform(-0.3, 0.3) * tt / tt[-1])
        c = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(m)
        i = int(RNG.uniform(0, dur - 0.2) * SR)
        x[i:i + m] += c * RNG.uniform(0.2, 1)
    return norm(x)


def paper(dur=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = hp(noise(n), 1500) * (np.sin(np.pi * t / dur) ** 3) * (0.6 + 0.4 * (RNG.random(n) > 0.97))
    return norm(x) * 0.6


def boom(dur=4.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 38 + 30 * np.exp(-t / 0.4)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 1.4) + 0.3 * lp(noise(n), 200) * np.exp(-t / 0.6)
    return norm(x.astype(np.float32)) * env_adsr(n, 0.01, 1.0)


def shimmer(dur=4.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for _ in range(14):
        f = RNG.choice([F, Ab, C, Eb]) + 36
        hz = 440 * 2 ** ((f - 69) / 12)
        i = int(RNG.uniform(0, dur - 1.5) * SR); m = int(1.5 * SR)
        tt = np.arange(m) / SR
        x[i:i + m] += np.sin(2 * np.pi * hz * tt) * np.exp(-tt / 0.5) * RNG.uniform(0.3, 1)
    return norm(x) * env_adsr(n, 0.5, 1.0)


def coal_pour(dur=3.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    rattle = scatter(n, 160, lambda: (bp(noise(int(0.01 * SR)), 800, 5000) * RNG.uniform(0.1, 1)).astype(np.float32))
    body = lp(noise(n, "pink"), 900)
    return norm((rattle + 0.5 * body) * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.6)


CUES = dict(
    bell_toll=lambda: bell(196.0, 7.0) * 0.55,
    boom_soft=lambda: boom(5.0) * 0.8,
    fire=lambda: fire(int(5 * SR)) * env_adsr(int(5 * SR), 0.5, 2.0) * 0.5,
    coal_pour=lambda: coal_pour(3.0) * 0.6,
    foghorn=lambda: foghorn(4.5) * 0.55,
    paper=lambda: paper(),
    bus_idle=lambda: bus_idle(5.0) * 0.6,
    cough=lambda: cough() * 0.5,
    footsteps=lambda: footsteps(4.5) * 0.45,
    murmur=lambda: murmur(int(3 * SR)) * env_adsr(int(3 * SR), 0.5, 1.5) * 0.3,
    cattle=lambda: cattle(2.6) * 0.45,
    shimmer=lambda: shimmer(4.0) * 0.4,
    breath=lambda: breath(6.5) * 0.6,
    clock=lambda: clock(6.5) * 0.35,
    hammer=lambda: hammer(5.5) * 0.4,
    wind_gust=lambda: wind(int(6 * SR), gust=True) * env_adsr(int(6 * SR), 0.5, 1.5) * 0.8,
    birds=lambda: birds(6.0) * 0.35,
)

AMB = dict(
    city=lambda n: 0.5 * traffic(n) + 0.1 * hp(noise(n), 3500),
    hearth=lambda n: 0.4 * fire(n) + 0.15 * traffic(n),
    street=lambda n: 0.45 * traffic(n) + 0.25 * coughs(n, 0.25),
    street_thick=lambda n: 0.35 * rumble(n, 120) + 0.2 * coughs(n, 0.3),
    river=lambda n: 0.4 * lp(noise(n, "pink"), 700) + 0.3 * traffic(n),
    still_air=lambda n: 0.35 * rumble(n, 90) + 0.06 * hp(noise(n), 5000),
    theatre=lambda n: 0.4 * murmur(n) + 0.25 * coughs(n, 0.5),
    hall=lambda n: 0.35 * murmur(n) + 0.2 * rumble(n, 150),
    ward=lambda n: 0.25 * murmur(n) + 0.35 * coughs(n, 0.7),
    micro=lambda n: 0.4 * rumble(n, 70) + 0.05 * hp(noise(n), 6000),
    body=lambda n: 0.4 * rumble(n, 60),
    bedroom=lambda n: 0.25 * rumble(n, 80) + 0.1 * coughs(n, 0.15),
    workshop=lambda n: 0.3 * rumble(n, 120) + 0.2 * traffic(n),
    wind=lambda n: 0.6 * wind(n),
    cemetery=lambda n: 0.35 * wind(n) + 0.1 * rumble(n, 80),
    modern=lambda n: 0.35 * traffic(n) + 0.2 * lp(noise(n, "pink"), 2500),
    card=lambda n: 0.05 * lp(noise(n, "pink"), 3000),
    end=lambda n: 0.35 * rumble(n, 90),
)


def render_fx():
    fx = np.zeros(N + SR * 8, np.float32)
    amb = np.zeros(N + SR * 8, np.float32)
    xf = 1.2
    for s in DATA["shots"]:
        a, b = int(max(s["t"] - xf, 0) * SR), int(min(s["end"] + xf, DUR) * SR)
        n = b - a
        amb[a:b] += AMB[s["amb"]](n) * env_adsr(n, xf, xf)
        for off, cue in s["sfx"]:
            c = CUES[cue]()
            i = int((s["t"] + off) * SR)
            fx[i:i + len(c)] += c[:len(fx) - i]
    fx, amb = fx[:N], amb[:N]
    stereo = lambda x, w: np.stack([x, np.roll(x, int(w * SR))], 1)
    # fog deadens sound: a damped room on everything, so effects feel muffled and close
    board_amb = Pedalboard([Reverb(room_size=0.6, damping=0.8, wet_level=0.22, dry_level=0.8, width=1.0)])
    board_fx = Pedalboard([Reverb(room_size=0.8, damping=0.7, wet_level=0.3, dry_level=0.78, width=1.0)])
    return board_amb(stereo(amb, 0.011).T, SR).T, board_fx(stereo(fx, 0.004).T, SR).T


def section_gain():
    g = np.zeros(N, np.float32)
    bounds = [x[0] for x in SECTIONS] + [DUR]
    for (t0, _, _, inten, _), t1 in zip(SECTIONS, bounds[1:]):
        g[int(t0 * SR):int(t1 * SR)] = -16 + 16 * inten
    g = ndimage.uniform_filter1d(g, int(2.0 * SR), mode="nearest")
    return (10 ** (g / 20)).astype(np.float32)[:, None]


def main():
    music = render_score()
    amb, fx = render_fx()

    def rms(x):
        return np.sqrt(np.mean(x ** 2)) + 1e-9
    music *= 0.16 / rms(music)
    music *= section_gain()
    amb *= 0.045 / rms(amb)
    fx *= 0.05 / rms(fx)
    fade = np.ones(N, np.float32)
    fade[:int(1.0 * SR)] = np.linspace(0, 1, int(1.0 * SR))
    fade[-int(4 * SR):] = np.linspace(1, 0, int(4 * SR)) ** 1.5
    mix = (music + amb + fx) * fade[:, None]
    mix = Pedalboard([Compressor(threshold_db=-20, ratio=1.6, attack_ms=40, release_ms=400),
                      Limiter(threshold_db=-3.0, release_ms=120)])(mix.T.astype(np.float32), SR).T
    mix *= 10 ** (-1.0 / 20) / np.abs(mix).max()
    os.makedirs(os.path.join(ROOT, "work", "audio"), exist_ok=True)
    sf.write(os.path.join(ROOT, "work", "audio", "music.wav"), music, SR)
    sf.write(os.path.join(ROOT, "work", "audio", "sfx.wav"), amb + fx, SR)
    sf.write(os.path.join(ROOT, "work", "mix.wav"), mix, SR, subtype="PCM_24")
    print("wrote work/mix.wav", mix.shape[0] / SR, "s peak", float(np.abs(mix).max()))


if __name__ == "__main__":
    main()
