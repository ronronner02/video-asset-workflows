"""Score, sound design and narration mix for "You Pressed Send" -> work/mix.wav.

Score: an original cue in D (B minor leaning) at 92 BPM, rendered note by note with the FluidR3 GM soundfont.
It follows the journey: a lone piano at night, a ticking celesta pulse inside the phone (the counter is
running), strings as the signal becomes light, a dark modal stretch on the sea floor, a full swell as the
light crosses the Pacific, near-silence before the recipient's phone buzzes, then a warm resolve in D major.
Sections are anchored to shot starts in work/shots.json, so re-timing the narration keeps the music in step.

Sound design is procedural (taps, chirps, radio sweeps, surf, deep booms, sonar, server fans, a phone buzz,
birds). Narration clips from tts.py are placed at their subtitle times and duck the music and ambience.

usage: audio.py            (needs work/shots.json and work/tts/*.wav)
"""
import json, os
import numpy as np
import soundfile as sf
import tinysoundfont
from pedalboard import Pedalboard, Reverb, HighpassFilter, Compressor, Limiter, LowShelfFilter
from scipy import ndimage, signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF2 = os.path.join(ROOT, "..", "..", "shared", "soundfonts", "FluidR3_GM.sf2")
SR = 48000
DATA = json.load(open(os.path.join(ROOT, "work", "shots.json"), encoding="utf-8"))
SHOT_T = {s["id"]: s["t"] for s in DATA["shots"]}
DUR = DATA["end"]
N = int(DUR * SR)
BPM = 92
BAR = 4 * 60 / BPM
RNG = np.random.default_rng(2300)

# ------------------------------------------------------------------------------------------------
# Score

D, E, Fs, G, A, B = 50, 52, 54, 55, 57, 59   # around D3


def chord(root, kind):
    iv = {"maj": (0, 4, 7), "min": (0, 3, 7), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10),
          "sus2": (0, 2, 7), "sus4": (0, 5, 7), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14)}[kind]
    return [root + i for i in iv]


NIGHT = [chord(B - 12, "madd9"), chord(G - 12, "maj7"), chord(D, "add9"), chord(A - 12, "sus4")]
DEEP = [chord(B - 12, "min"), chord(G - 12, "maj7"), chord(E - 12, "min7"), chord(Fs - 12, "sus4")]
LIFT = [chord(G - 12, "maj7"), chord(A - 12, "maj"), chord(B - 12, "min7"), chord(D, "add9")]
HOME = [chord(D, "add9"), chord(A - 12, "sus2"), chord(B - 12, "min7"), chord(G - 12, "maj7")]

# (shot, offset s, name, progression, intensity, layers)
# layers: pno (arp), pnoL (sparse low piano), cele (celesta pulse), harp, str, cel (low strings), pad, choir, timp
SECTIONS = [
    ("S01", 0.0, "intro", NIGHT, 0.40, {"pnoL", "pad"}),
    ("S02", 0.0, "touch", NIGHT, 0.50, {"pno", "pad"}),
    ("S03", 0.0, "chip", NIGHT, 0.56, {"pno", "pad", "cele"}),
    ("S05", 0.0, "city", NIGHT, 0.58, {"pno", "pad", "str", "cel", "cele"}),
    ("S06", 0.0, "light", NIGHT, 0.68, {"pno", "pad", "str", "cel", "harp"}),
    ("S07", 0.0, "shore", DEEP, 0.55, {"pno", "pad", "str", "cel"}),
    ("S08", 0.0, "abyss", DEEP, 0.42, {"pnoL", "pad", "choir", "cel"}),
    ("S09", 0.0, "repeater", DEEP, 0.55, {"pno", "pad", "choir", "cel", "cele"}),
    ("S10", 0.0, "cross", LIFT, 0.95, {"pno", "pad", "str", "cel", "choir", "timp", "harp"}),
    ("S11", 0.0, "server", NIGHT, 0.60, {"pno", "pad", "str", "cele"}),
    ("S12", 0.0, "dawn", LIFT, 0.60, {"pno", "pad", "str", "harp"}),
    ("S13", 0.0, "hush", HOME, 0.14, {"pnoL"}),
    ("S13", 2.6, "wake", HOME, 0.40, {"pno", "pad"}),
    ("S14", 0.0, "recap", LIFT, 0.85, {"pno", "pad", "str", "cel", "choir", "timp"}),
    ("S15", 0.0, "home", HOME, 0.62, {"pno", "pad", "str", "cel", "harp"}),
    ("S15", 6.0, "end", HOME, 0.32, {"pnoL", "pad", "str"}),
]

CH = dict(pno=0, pnoL=1, cele=2, harp=3, str=4, cel=5, pad=6, choir=7, timp=8)
PROG = dict(pno=0, pnoL=0, cele=8, harp=46, str=49, cel=42, pad=89, choir=52, timp=47)
VOL = dict(pno=1.0, pnoL=0.9, cele=0.45, harp=0.55, str=0.55, cel=0.6, pad=0.45, choir=0.35, timp=0.5)


def build_events():
    """List of (time, on, ch, key, vel)."""
    ev = []

    def note(t, ch, key, vel, dur):
        vel = int(np.clip(vel, 1, 127))
        ev.append((t, 1, ch, key, vel))
        ev.append((t + dur, 0, ch, key, 0))

    starts = [SHOT_T[s] + o for s, o, *_ in SECTIONS] + [DUR]
    arp = [0, 2, 1, 3, 4, 2, 3, 1]
    for si, (_, _, name, prog, inten, layers) in enumerate(SECTIONS):
        t0, t1 = starts[si], starts[si + 1]
        nbars = max(int(round((t1 - t0) / BAR)), 1)
        bar_len = (t1 - t0) / nbars           # stretch bars so sections land exactly on their shots
        eighth = bar_len / 8
        for b in range(nbars):
            tb = t0 + b * bar_len
            ch_notes = prog[b % len(prog)]
            u = b / max(nbars - 1, 1)
            dyn = inten * (0.85 + 0.25 * u)
            if name in ("hush", "end", "abyss"):
                dyn = inten * (1.0 - 0.4 * u)
            spread = sorted({n + 12 * o for n in ch_notes for o in (1, 2)})[:6]
            if "pno" in layers:
                for k in range(8):
                    key = spread[arp[k] % len(spread)]
                    accent = 1.12 if k in (0, 4) else 1.0
                    note(tb + k * eighth + RNG.normal(0, 0.006), CH["pno"], key,
                         (46 + 50 * dyn) * accent * VOL["pno"] + RNG.normal(0, 3), eighth * 2.4)
                if name in ("cross", "recap", "home") and b % 2 == 1:   # a rising motif on top
                    for k, step in enumerate((0, 2, 4, 7)):
                        note(tb + k * 2 * eighth, CH["pno"], ch_notes[0] + 24 + step, 66 + 40 * dyn, eighth * 3)
            if "pnoL" in layers:
                note(tb, CH["pnoL"], ch_notes[0], 38 + 50 * dyn, bar_len * 1.5)
                note(tb + 3 * eighth, CH["pnoL"], ch_notes[-1] + 12, 30 + 40 * dyn, bar_len)
            if "cele" in layers:   # the ticking pulse: sixteenths on two alternating high notes
                for k in range(16):
                    key = spread[(k % 2) * 3 % len(spread)] + 24
                    note(tb + k * eighth / 2, CH["cele"], key, (34 + 30 * dyn) * (1.25 if k % 4 == 0 else 0.8),
                         eighth * 0.6)
            if "harp" in layers:
                for k in range(4):
                    note(tb + k * 2 * eighth + eighth, CH["harp"], spread[(k * 2 + 1) % len(spread)] + 12,
                         50 + 35 * dyn, eighth * 4)
            if "str" in layers:
                for n in ch_notes[:3]:
                    note(tb, CH["str"], n + 12, (40 + 60 * dyn) * VOL["str"] * 1.6, bar_len * 1.02)
            if "cel" in layers:
                note(tb, CH["cel"], ch_notes[0] - 12 if ch_notes[0] - 12 >= 28 else ch_notes[0],
                     (45 + 60 * dyn) * VOL["cel"] * 1.6, bar_len * 1.02)
            if "pad" in layers:
                for n in ch_notes:
                    note(tb, CH["pad"], n, (30 + 60 * dyn) * VOL["pad"] * 1.8, bar_len * 1.05)
            if "choir" in layers and b % 2 == 0:
                for n in ch_notes[:3]:
                    note(tb, CH["choir"], n + 12, (35 + 60 * dyn) * VOL["choir"] * 2, bar_len * 2.02)
            if "timp" in layers and b % 2 == 0:
                note(tb, CH["timp"], ch_notes[0] - 12 if ch_notes[0] - 12 >= 36 else ch_notes[0], 45 + 50 * dyn, bar_len)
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
    board = Pedalboard([HighpassFilter(35), Reverb(room_size=0.88, damping=0.45, wet_level=0.34, dry_level=0.72,
                                                    width=1.0), Compressor(threshold_db=-18, ratio=2.0)])
    return board(out.T, SR).T


def section_gain():
    g = np.zeros(N, np.float32)
    starts = [SHOT_T[s] + o for s, o, *_ in SECTIONS] + [DUR]
    for (_, _, _, _, inten, _), t0, t1 in zip(SECTIONS, starts, starts[1:]):
        g[int(t0 * SR):int(t1 * SR)] = -16 + 16 * inten
    g = ndimage.uniform_filter1d(g, int(1.6 * SR), mode="nearest")
    return (10 ** (g / 20)).astype(np.float32)[:, None]


# ------------------------------------------------------------------------------------------------
# Sound design helpers (mono; stereo at the end)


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


def env_adsr(n, a, r):
    e = np.ones(n, np.float32)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na) if na else 1
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def norm(x):
    return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)


def tone(hz, dur, decay, phase=0.0):
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * np.cumsum(np.broadcast_to(hz, t.shape)) / SR + phase) * np.exp(-t / decay)).astype(np.float32)


def scatter(n, rate, make):
    x = np.zeros(n, np.float32)
    for _ in range(int(rate * n / SR)):
        e = make()
        i = RNG.integers(0, max(n - len(e), 1))
        x[i:i + len(e)] += e[:n - i]
    return x


def rumble(n, f=60):
    return norm(lp(noise(n, "brown"), f, 4))


def hum(n, f0=50.0):
    t = np.arange(n) / SR
    return norm(sum(np.sin(2 * np.pi * f0 * k * t) / k for k in (1, 2, 3, 5)).astype(np.float32))


def traffic(n):
    t = np.arange(n) / SR
    return norm(lp(noise(n, "brown"), 260, 4) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 7.3) * np.sin(2 * np.pi * t / 3.1)))


def surf(n):
    t = np.arange(n) / SR
    swell = np.clip(np.sin(2 * np.pi * t / 6.5), 0, 1) ** 2 + 0.25
    return norm(lp(noise(n, "pink"), 1800) * swell + 0.3 * hp(noise(n), 4000) * swell ** 3)


def birds(dur=6.0, count=14):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for _ in range(count):
        m = int(RNG.uniform(0.05, 0.14) * SR)
        tt = np.arange(m) / SR
        f = RNG.uniform(2800, 5200) * (1 + RNG.uniform(-0.3, 0.3) * tt / tt[-1])
        i = int(RNG.uniform(0, dur - 0.2) * SR)
        x[i:i + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(m) * RNG.uniform(0.2, 1)
    return norm(x)


# ---- cues


def tap():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    click = bp(noise(n), 2000, 7000) * np.exp(-t / 0.004)
    body = np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.03) * 0.5
    return norm(click + body)


def whoosh(dur, f0, f1, rise=True):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise(n, "pink")
    out = np.zeros(n, np.float32)
    hop = int(0.02 * SR)
    for i in range(0, n, hop):  # sweep a band-pass across the noise
        u = i / n
        fc = f0 * (f1 / f0) ** u
        seg = x[i:i + hop]
        out[i:i + hop] = bp(seg, max(fc * 0.7, 30), min(fc * 1.4, SR / 2 - 100), 1)
    shape = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** (1.5 if rise else 0.8)
    return norm(lp(out, 9000) * shape)


def chirps(dur=1.2, count=10):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for k in range(count):
        f = RNG.choice([1760, 2093, 2349, 2637, 3136])
        m = int(0.045 * SR)
        i = int(k * (dur - 0.06) / count * SR)
        x[i:i + m] += tone(f, 0.045, 0.02) * RNG.uniform(0.4, 1)
    return norm(x)


def lock():
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    x = bp(noise(n), 1200, 6000) * np.exp(-t / 0.006)
    x[int(0.07 * SR):] += (bp(noise(n), 800, 4000) * np.exp(-t / 0.008))[:n - int(0.07 * SR)]
    x += np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.12) * 0.8
    return norm(x)


def zap(dur=1.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 400 * (12 ** np.clip(t / 0.5, 0, 1))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.5) * 0.5 + hp(noise(n), 5000) * np.exp(-t / 0.2) * 0.3
    return norm(x) * env_adsr(n, 0.005, 0.6)


def crash(dur=4.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = np.clip(t / 0.6, 0, 1) * np.exp(-np.clip(t - 0.6, 0, None) / 1.4)
    return norm(lp(noise(n, "pink"), 2500) * e + 0.4 * hp(noise(n), 3000) * e ** 2)


def dive(dur=3.0):
    n = int(dur * SR)
    x = whoosh(dur, 3000, 120) * 0.8
    bub = scatter(n, 18, lambda: tone(RNG.uniform(400, 1200) * np.linspace(1, 1.6, int(0.05 * SR)), 0.05, 0.02))
    return norm(x + 0.25 * bub * np.linspace(0.2, 1, n))


def boom(dur=5.0, f=38):
    n = int(dur * SR)
    t = np.arange(n) / SR
    fr = f + 30 * np.exp(-t / 0.4)
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 1.6) + 0.3 * lp(noise(n), 200) * np.exp(-t / 0.7)
    return norm(x) * env_adsr(n, 0.01, 1.0)


def sonar(dur=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 1250 * t) * np.exp(-t / 0.9) * np.clip(t / 0.01, 0, 1)
    return norm(x.astype(np.float32))


def power_up(dur=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 110 * 2 ** (2.5 * t / dur)
    x = sum(np.sin(2 * np.pi * np.cumsum(f * k) / SR) / k for k in (1, 2, 3)) * (t / dur) ** 1.5
    return norm(lp(x.astype(np.float32), 3000)) * env_adsr(n, 0.05, 0.3)


def swell(dur=3.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (hp(noise(n), 2500) * 0.6 + bp(noise(n, "pink"), 300, 3000)) * (t / dur) ** 3
    return norm(x) * env_adsr(n, 0.0, 0.08)


def shimmer(dur=4.0):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    for _ in range(14):
        key = RNG.choice([D, Fs, A, B]) + 36
        hz = 440 * 2 ** ((key - 69) / 12)
        i = int(RNG.uniform(0, dur - 1.5) * SR)
        x[i:i + int(1.5 * SR)] += tone(hz, 1.5, 0.5) * RNG.uniform(0.3, 1)
    return norm(x) * env_adsr(n, 0.5, 1.0)


def buzz():
    """Phone vibration: two short buzzes of a ~170 Hz motor, rattling faintly on wood."""
    n = int(1.3 * SR)
    t = np.arange(n) / SR
    gate = ((t < 0.38) | ((t > 0.55) & (t < 0.93))).astype(np.float32)
    gate = ndimage.uniform_filter1d(gate, int(0.01 * SR))
    motor = np.sign(np.sin(2 * np.pi * 172 * t)) * 0.4 + np.sin(2 * np.pi * 172 * t)
    rattle = bp(noise(n), 1500, 5000) * (np.sin(2 * np.pi * 172 * t) > 0.95)
    return norm(lp((motor + 0.5 * rattle).astype(np.float32), 2500) * gate)


def chime():
    a = tone(440 * 2 ** ((A + 24 - 69) / 12), 1.6, 0.5)
    b = tone(440 * 2 ** ((D + 36 - 69) / 12), 1.6, 0.6)
    x = np.zeros(int(1.9 * SR), np.float32)
    x[:len(a)] += a
    x[int(0.14 * SR):int(0.14 * SR) + len(b)] += b
    return norm(x)


CUES = dict(
    boom_soft=lambda: boom(5.0) * 0.7,
    tap=lambda: tap() * 0.7,
    whoosh_out=lambda: whoosh(1.4, 300, 6000) * 0.45,
    shimmer=lambda: shimmer(4.0) * 0.35,
    data_chirp=lambda: chirps(1.2, 10) * 0.25,
    bytes=lambda: chirps(1.6, 6) * 0.22,
    lock=lambda: lock() * 0.55,
    radio_whoosh=lambda: whoosh(2.2, 200, 4000) * 0.45,
    light_zap=lambda: zap() * 0.45,
    wave_crash=lambda: crash() * 0.5,
    dive=lambda: dive() * 0.55,
    deep_boom=lambda: boom(6.0, 30) * 0.9,
    sonar=lambda: sonar() * 0.3,
    power_up=lambda: power_up() * 0.4,
    swell=lambda: swell(3.2) * 0.5,
    buzz=lambda: buzz() * 0.8,
    chime=lambda: chime() * 0.35,
)

AMB = dict(
    room_night=lambda n: 0.3 * rumble(n, 90) + 0.25 * traffic(n) + 0.03 * hp(noise(n), 5000),
    micro=lambda n: 0.35 * rumble(n, 70) + 0.08 * hum(n, 50) + 0.04 * hp(noise(n), 7000),
    city_night=lambda n: 0.55 * traffic(n) + 0.25 * bp(noise(n, "pink"), 300, 1500),
    tunnel=lambda n: 0.4 * rumble(n, 110) + 0.12 * hum(n, 50) + 0.1 * scatter(n, 0.6, lambda: tone(1800, 0.2, 0.05)),
    shore=lambda n: 0.8 * surf(n) + 0.1 * rumble(n, 60),
    abyss=lambda n: 0.7 * rumble(n, 45) + 0.08 * lp(noise(n, "pink"), 400),
    space=lambda n: 0.25 * rumble(n, 50) + 0.05 * bp(noise(n, "pink"), 2000, 6000),
    servers=lambda n: 0.5 * bp(noise(n, "pink"), 150, 3000) + 0.2 * hum(n, 60),
    morning=lambda n: 0.25 * traffic(n) + 0.35 * birds(n / SR, int(2.5 * n / SR)),
    bedroom_morning=lambda n: 0.2 * rumble(n, 80) + 0.3 * birds(n / SR, int(1.5 * n / SR)),
)


def render_fx():
    fx = np.zeros(N + SR * 8, np.float32)
    amb = np.zeros(N + SR * 8, np.float32)
    xf = 1.0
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
    board_amb = Pedalboard([Reverb(room_size=0.5, damping=0.6, wet_level=0.18, dry_level=0.85, width=1.0)])
    board_fx = Pedalboard([Reverb(room_size=0.85, damping=0.4, wet_level=0.32, dry_level=0.78, width=1.0)])
    return board_amb(stereo(amb, 0.011).T, SR).T, board_fx(stereo(fx, 0.004).T, SR).T


def render_voice():
    v = np.zeros(N + SR * 4, np.float32)
    for s in DATA["shots"]:
        for sub in s["subs"]:
            x, sr = sf.read(os.path.join(ROOT, "work", "tts", f"{sub['id']}.wav"), dtype="float32")
            i = int(sub["t"] * SR)
            v[i:i + len(x)] += x[:len(v) - i]
    v = v[:N]
    board = Pedalboard([HighpassFilter(90), LowShelfFilter(cutoff_frequency_hz=220, gain_db=2.0),
                        Compressor(threshold_db=-22, ratio=3.0, attack_ms=5, release_ms=120),
                        Reverb(room_size=0.25, damping=0.7, wet_level=0.07, dry_level=0.95, width=0.5)])
    v = board(np.stack([v, v]).astype(np.float32), SR).T
    env = ndimage.uniform_filter1d(np.abs(v[:, 0]), int(0.25 * SR))
    duck = np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
    duck = ndimage.uniform_filter1d(duck, int(0.4 * SR))[:, None]   # smooth attack and release
    return v, duck


def main():
    music = render_score()
    amb, fx = render_fx()
    voice, duck = render_voice()

    def rms(x):
        return np.sqrt(np.mean(x ** 2)) + 1e-9
    music *= 0.15 / rms(music)
    music *= section_gain() * (1 - 0.5 * duck)
    amb *= 0.04 / rms(amb)
    amb *= (1 - 0.35 * duck)
    fx *= 0.05 / rms(fx)
    voice *= 0.2 / rms(voice[voice[:, 0] != 0]) if np.any(voice) else 1
    fade = np.ones(N, np.float32)
    fade[:int(0.8 * SR)] = np.linspace(0, 1, int(0.8 * SR))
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
    print("wrote work/mix.wav", mix.shape[0] / SR, "s peak", float(np.abs(mix).max()))


if __name__ == "__main__":
    main()
