"""Score + sound design for the dive.

The reference's music is a gentle cinematic piece: piano eighth-note arpeggios over strings and pads,
~112 BPM, tonal centre F (minor, leaning on Db/Eb), mostly harmonic with light percussion and a quiet
breakdown before the last swell. This script writes an original cue in that idiom from a GM soundfont,
then synthesizes the ambience beds and SFX procedurally and mixes everything to work/mix.wav.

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
RNG = np.random.default_rng(6000)

# ------------------------------------------------------------------------------------------------
# Score

F, Gb, G, Ab, A, Bb, B, C, Db, D, Eb, E = 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64  # around F3


def chord(root, kind):
    iv = {"maj": (0, 4, 7), "min": (0, 3, 7), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10),
          "sus2": (0, 2, 7), "sus4": (0, 5, 7), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14)}[kind]
    return [root + i for i in iv]


BRIGHT = [chord(Db, "maj7"), chord(Ab, "add9"), chord(Eb, "sus2"), chord(F, "madd9")]
DARK = [chord(F, "min"), chord(Db, "maj7"), chord(Bb, "min7"), chord(C, "sus4")]
DEEP = [chord(F, "madd9"), chord(Gb, "maj7"), chord(Db, "add9"), chord(Eb, "sus4")]   # Neapolitan colour = pressure
LIFT = [chord(Db, "maj7"), chord(Eb, "sus2"), chord(F, "madd9"), chord(Ab, "add9")]

# Sections are anchored to story beats (seconds); each picks a progression and the active layers.
# intensity drives velocities; layers: pno (arp), pnoL (sparse low piano), str, cel (cello/bass),
# pad, choir, glock, timp, bell (single celesta notes)
SECTIONS = [
    (0.0, "intro", BRIGHT, 0.35, {"pno", "pad"}),
    (13.0, "sun", BRIGHT, 0.55, {"pno", "pad", "str"}),
    (41.0, "twilight", DARK, 0.5, {"pno", "pad", "str", "cel"}),
    (69.0, "midnight", DARK, 0.6, {"pno", "pad", "cel", "glock", "timp", "str"}),
    (103.0, "vent", DEEP, 0.7, {"pno", "pad", "cel", "str", "timp", "choir"}),
    (124.0, "abyss", DEEP, 0.78, {"pno", "pad", "cel", "str", "choir", "timp"}),
    (151.0, "arrive", LIFT, 0.95, {"pno", "pad", "cel", "str", "choir", "timp"}),
    (158.5, "still", DARK, 0.3, {"pnoL", "pad"}),
    (169.0, "dark", DARK, 0.12, {"bell"}),
    (174.5, "reprise", LIFT, 0.85, {"pno", "pad", "cel", "str", "choir"}),
    (190.0, "coda", BRIGHT, 0.4, {"pno", "pad", "str"}),
]

CH = dict(pno=0, pnoL=1, str=2, cel=3, pad=4, choir=5, glock=6, timp=7, bell=8)
PROG = dict(pno=0, pnoL=0, str=49, cel=42, pad=89, choir=52, glock=9, timp=47, bell=8)
VOL = dict(pno=1.0, pnoL=0.9, str=0.55, cel=0.6, pad=0.45, choir=0.35, glock=0.35, timp=0.5, bell=0.8)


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
            if name in ("still", "coda"):
                dyn = inten * (1.0 - 0.5 * u)
            spread = sorted({n + 12 * o for n in ch_notes for o in (1, 2)})[:6]
            if "pno" in layers:
                for k in range(8):
                    key = spread[arp[k] % len(spread)]
                    accent = 1.12 if k in (0, 4) else 1.0
                    note(tb + k * eighth + RNG.normal(0, 0.006), CH["pno"], key,
                         (52 + 50 * dyn) * accent * VOL["pno"] + RNG.normal(0, 3), eighth * 2.4)
                if name in ("arrive", "reprise") and b % 2 == 1:  # melody fragment on top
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
            if "glock" in layers:
                for k in RNG.choice(8, size=2, replace=False):
                    note(tb + k * eighth, CH["glock"], spread[RNG.integers(len(spread))] + 24,
                         50 + 30 * dyn, eighth * 4)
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


CUES = dict(
    waves_in=lambda: waves(int(6 * SR)) * env_adsr(int(6 * SR), 1.5, 2.0),
    boom_soft=lambda: boom(5.0) * 0.9,
    winch=lambda: winch(4.5) * 0.5,
    splash=lambda: splash(3.0),
    bubbles_big=lambda: underwater_whoosh(3.5),
    creak_soft=lambda: creak(1.8, 110) * 0.5,
    creak_deep=lambda: creak(2.6, 70) * 0.8,
    lights_on=lambda: lights(True),
    lights_off=lambda: lights(False),
    shimmer=lambda: shimmer(4.0) * 0.45,
    lure=lambda: shimmer(2.5) * 0.3,
    whale_clicks=lambda: click_train(6.5) * 0.45,
    whale_moan=lambda: whale_moan(5.5) * 0.6,
    vent_roar=lambda: vent_roar(int(3 * SR)) * env_adsr(int(3 * SR), 1.0, 1.0) * 0.6,
    landing=lambda: landing(4.0),
    paper=lambda: paper(),
    spark=lambda: ping(2093, 4.0) * 0.4,
    ballast=lambda: np.concatenate([lights(False, 0.8) * 0.5, underwater_whoosh(4.0)]),
)

# Ambience beds per shot (gain) and the sonar ping cadence that marks the descent.
AMB = dict(
    surface=lambda n: 0.55 * waves(n) + 0.15 * hp(noise(n), 4000),
    shallow=lambda n: 0.25 * lp(noise(n, "pink"), 900) + 0.3 * bubbles(n, 4),
    twilight=lambda n: 0.35 * rumble(n, 90) + 0.12 * bubbles(n, 1.2, 200, 700),
    midnight=lambda n: 0.4 * rumble(n, 70) + 0.08 * hum(n, 49),
    vent=lambda n: 0.55 * vent_roar(n) + 0.1 * bubbles(n, 6, 150, 500),
    deep=lambda n: 0.45 * rumble(n, 60) + 0.06 * hum(n, 41),
    abyss=lambda n: 0.5 * rumble(n, 50) + 0.08 * hum(n, 41),
    dark=lambda n: 0.3 * rumble(n, 40),
    trench=lambda n: 0.6 * rumble(n, 35),
    ascent=lambda n: 0.3 * rumble(n, 80) + 0.3 * bubbles(n, 8, 200, 1000),
    card=lambda n: 0.05 * lp(noise(n, "pink"), 3000),
    end=lambda n: 0.5 * waves(n),
)
PING_AMB = {"twilight", "midnight", "deep", "abyss", "trench"}


def render_fx():
    fx = np.zeros(N + SR * 8, np.float32)
    amb = np.zeros(N + SR * 8, np.float32)
    xf = 1.2
    for s in DATA["shots"]:
        a, b = int(max(s["t"] - xf, 0) * SR), int(min(s["end"] + xf, DUR) * SR)
        n = b - a
        bed = AMB[s["amb"]](n) * env_adsr(n, xf, xf)
        if s.get("lights_off"):  # the hum dies with the lights
            k = int((s["t"] + 2.6) * SR) - a
            bed[k:] *= np.linspace(1, 0.25, n - k)
        amb[a:b] += bed
        if s["amb"] in PING_AMB:
            for k in np.arange(1.5, s["dur"], 4.5):
                p = ping(1450 - 2 * min(s["depth"], 6000) / 30) * 0.18
                i = int((s["t"] + k) * SR)
                fx[i:i + len(p)] += p
        for off, cue in s["sfx"]:
            c = CUES[cue]()
            i = int((s["t"] + off) * SR)
            fx[i:i + len(c)] += c[:len(fx) - i]
    fx, amb = fx[:N], amb[:N]
    # far-away space: everything underwater is darker and wetter
    stereo = lambda x, w: np.stack([x, np.roll(x, int(w * SR))], 1)
    board_amb = Pedalboard([Reverb(room_size=0.7, wet_level=0.25, dry_level=0.8, width=1.0)])
    board_fx = Pedalboard([Reverb(room_size=0.92, damping=0.6, wet_level=0.35, dry_level=0.75, width=1.0)])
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
