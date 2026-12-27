# The music and sound of the falling star: an orchestra from the FluidR3 GM sound font (MIT), effects made here from noise and sines.
from place import HERE, WORK
import numpy as np, mido, subprocess, os, sys, wave
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
T2 = 83 / 24
HIT = T2 + 66 / 24
T3 = T2 + 78 / 24
T4 = T3 + 114 / 24 - 8 / 24
END = globals().get('END_', T4 + 101 / 24 + 4.0)
N = int(END * SR)
rng = np.random.default_rng(4)
SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
os.chdir(WORK)


def stem(name, prog, notes, cc=None, bank=0, gain=0.6):
    """notes: (start s, length s, midi note, velocity); cc: [(time, expression 0-127)]"""
    m = mido.MidiFile(ticks_per_beat=960)
    tr = mido.MidiTrack()
    m.tracks.append(tr)
    ch = 9 if bank == 128 else 0
    ev = []
    if bank != 128:
        ev.append((0, 0, mido.Message('program_change', channel=ch, program=prog)))
    else:
        ev.append((0, 0, mido.Message('program_change', channel=9, program=prog)))
    for t, l, n, v in notes:
        ev.append((t, 2, mido.Message('note_on', channel=ch, note=int(n), velocity=int(max(1, min(127, v))))))
        ev.append((t + l, 1, mido.Message('note_off', channel=ch, note=int(n))))
    if cc:
        ts = np.arange(0, END, 0.03)
        vs = np.interp(ts, [c[0] for c in cc], [c[1] for c in cc])
        ev += [(t, 0, mido.Message('control_change', channel=ch, control=11, value=int(v))) for t, v in zip(ts, vs)]
    ev.sort(key=lambda e: (e[0], e[1]))
    last = 0
    for t, _, msg in ev:
        k = int(round(t * 1920))
        msg.time = k - last
        last = k
        tr.append(msg)  # 120 bpm: 1920 ticks a second
    p = 'snd/%s' % name
    m.save(p + '.mid')
    subprocess.run(
        ['fluidsynth', '-ni', '-q', '-g', str(gain), '-r', str(SR), '-R', '0', '-C', '0', '-F', p + '.wav', SF, p + '.mid'],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    with wave.open(p + '.wav') as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2) / 32768.0
    out = np.zeros((N, 2))
    k = min(N, len(a))
    out[:k] = a[:k]
    return out


def band(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)


def low(x, f, o=2):
    return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)


def high(x, f, o=2):
    return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)


def put(out, x, t, g=1, pan=0):
    i = int(t * SR)
    if i < 0:
        x = x[-i:]
        i = 0
    k = min(len(x), N - i)
    if k > 0:
        out[i : i + k, 0] += x[:k] * g * np.cos((pan + 1) * np.pi / 4) * 1.2
        out[i : i + k, 1] += x[:k] * g * np.sin((pan + 1) * np.pi / 4) * 1.2


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-np.maximum(t - a, 0) / d)


D3, E3, Fs3, G3, A3, B3, Cs4, D4, E4, Fs4, G4, A4, B4, Cs5, D5, E5, Fs5, G5, A5, B5, Cs6, D6 = [
    50 + k for k in (0, 2, 4, 5, 7, 9, 11, 12, 14, 16, 17, 19, 21, 23, 24, 26, 28, 29, 31, 33, 35, 36)
]


def chord(ns, t, l, v):
    return [(t, l, n, v) for n in ns]


# -- head ends
mix = {}
# strings: a hush, a climb, the blaze, the glow
S = (
    chord([D3, A3, Fs4], 0, 2.0, 52)
    + chord([B3 - 12, Fs3, D4], 1.95, 1.95, 58)
    + chord([G3 - 12, D3, B3, D4], T2, 1.0, 78)
    + chord([A3 - 12, E3, Cs4, E4], T2 + 0.95, 0.95, 88)
    + chord([B3 - 12, Fs3, D4, Fs4], T2 + 1.85, 0.9, 100)
)
S += (
    chord([D3, A3, D4, Fs4, A4], T3 - 0.45, 1.55, 108)
    + chord([G3 - 12, D3, B3, D4, G4], T3 + 1.05, 1.35, 104)
    + chord([B3 - 12, Fs3, B3, D4, Fs4], T3 + 2.35, 1.1, 104)
    + chord([A3 - 12, E3, A3, Cs4, E4], T3 + 3.4, 1.05, 100)
)
S += (
    chord([G3 - 12, D3, B3, D4], T4, 1.05, 86)
    + chord([A3 - 12, E3, Cs4, E4], T4 + 1.0, 0.98, 90)
    + chord([D3 - 12, A3 - 12, D3, A3, D4, Fs4], T4 + 1.94, 4.6, 92)
)
ex = [
    (0, 38),
    (1.3, 58),
    (T2, 78),
    (HIT - 0.2, 127),
    (HIT + 0.02, 30),
    (T3, 112),
    (T3 + 2.3, 122),
    (T3 + 4.4, 100),
    (T4, 80),
    (T4 + 1.9, 108),
    (T4 + 4, 84),
    (END, 0),
]
mix['strings'] = stem('strings', 48, S, ex) * 1.0
mix['slow'] = stem('slow', 49, S, ex) * 0.7
mix['trem'] = (
    stem(
        'trem',
        44,
        chord([D4, Fs4, A4], 1.5, 2.4, 60)
        + chord([B4, D5], T2, 0.97, 84)
        + chord([Cs5, E5], T2 + 0.95, 0.93, 96)
        + chord([D5, Fs5], T2 + 1.85, 0.9, 112),
        [(0, 0), (1.5, 14), (T2, 74), (HIT - 0.1, 127), (HIT + 0.03, 0), (END, 0)],
    )
    * 0.75
)
C = (
    chord([Fs4, A4], 1.9, 1.9, 50)
    + chord([D4, G4, B4], T2, 0.97, 80)
    + chord([E4, A4, Cs5], T2 + 0.95, 0.93, 95)
    + chord([Fs4, B4, D5], T2 + 1.85, 0.9, 112)
    + chord([D4, Fs4, A4, D5], T3 - 0.45, 1.5, 118)
    + chord([D4, G4, B4, D5], T3 + 1.05, 1.3, 112)
    + chord([D4, Fs4, B4, Fs5], T3 + 2.35, 1.1, 112)
    + chord([Cs4, E4, A4, E5], T3 + 3.4, 1.0, 108)
    + chord([D4, G4, B4], T4, 1.02, 84)
    + chord([E4, A4, Cs5], T4 + 1.0, 0.95, 90)
    + chord([D4, Fs4, A4, D5, Fs5], T4 + 1.94, 4.4, 96)
)
mix['choir'] = (
    stem(
        'choir',
        52,
        C,
        [
            (0, 0),
            (1.9, 20),
            (T2, 64),
            (HIT - 0.1, 125),
            (HIT + 0.03, 40),
            (T3, 118),
            (T3 + 4.4, 104),
            (T4, 84),
            (T4 + 2, 112),
            (T4 + 4.2, 84),
            (END, 0),
        ],
    )
    * 0.95
)
H = [
    (T3 - 0.45, 0.5, D4, 108),
    (T3 + 0.05, 0.5, A4, 112),
    (T3 + 0.55, 0.5, B4, 112),
    (T3 + 1.05, 0.9, D5, 118),
    (T3 + 1.95, 0.4, Cs5, 108),
    (T3 + 2.35, 0.7, B4, 112),
    (T3 + 3.05, 0.35, Cs5, 108),
    (T3 + 3.4, 1.05, E5, 120),
] + [(T4 + 1.94, 0.45, A4, 96), (T4 + 2.4, 0.45, B4, 98), (T4 + 2.86, 2.6, D5, 108)]
H += [(t, l, n - 12, v - 8) for t, l, n, v in H]
mix['horns'] = (
    stem('horns', 60, H + chord([B3 - 12, Fs3], T2, 0.97, 70) + chord([Cs4, A3], T2 + 0.95, 0.93, 84) + chord([D4, B3], T2 + 1.85, 0.9, 98))
    * 0.95
)
mix['trumpet'] = (
    stem(
        'trumpet',
        56,
        [
            (T3 + 1.05, 0.9, D5, 84),
            (T3 + 1.95, 0.4, Cs5, 78),
            (T3 + 2.35, 0.7, B4, 82),
            (T3 + 3.05, 0.35, Cs5, 78),
            (T3 + 3.4, 1.05, E5, 92),
            (T4 + 2.86, 2.2, Fs5, 72),
        ],
    )
    * 0.34
)
bass = [
    (0, 1.9, D3 - 12, 46),
    (1.95, 1.9, B3 - 24, 52),
    (T2, 0.95, G3 - 24, 84),
    (T2 + 0.95, 0.9, A3 - 24, 94),
    (T2 + 1.85, 0.9, B3 - 24, 106),
    (T3 - 0.45, 1.5, D3 - 12, 116),
    (T3 + 1.05, 1.3, G3 - 24, 112),
    (T3 + 2.35, 1.05, B3 - 24, 112),
    (T3 + 3.4, 1.0, A3 - 24, 110),
    (T4, 1, G3 - 24, 86),
    (T4 + 1, 0.95, A3 - 24, 90),
    (T4 + 1.94, 4.4, D3 - 24, 100),
]
mix['bass'] = stem('bass', 43, bass + [(t, l, n + 12, v - 6) for t, l, n, v in bass], ex) * 0.9
mix['tuba'] = stem('tuba', 58, [x for x in bass if x[0] >= T2]) * 0.4
# harp and bells: the night's little tune, then a note for each light that lands and each crest
h = [(0.25 + i * 0.23, 1.4, n, 46 + 3 * i) for i, n in enumerate((D4, A4, D5, Fs5, A5, Fs5, D5))] + [
    (1.95 + i * 0.2, 1.4, n, 54 + 3 * i) for i, n in enumerate((B3, Fs4, B4, D5, Fs5, B5, D6, Fs5 + 12))
]
for j, (b, ns) in enumerate(
    ((T2, (G3, B3, D4, G4, B4, D5)), (T2 + 0.95, (A3, Cs4, E4, A4, Cs5, E5)), (T2 + 1.85, (B3, D4, Fs4, B4, D5, Fs5)))
):
    h += [(b + i * 0.155, 0.8, n, 70 + 8 * j + 2 * i) for i, n in enumerate(ns)]
gl = [D3, E3, Fs3, A3, B3, D4, E4, Fs4, A4, B4, D5, E5, Fs5, A5, B5, D6]
h += [(T3 - 0.3 + i * 0.034, 1.2, n, 74 + 2 * i) for i, n in enumerate(gl)] + [
    (T4 + 2.35 + i * 0.05, 1.8, n, 66 + i) for i, n in enumerate(gl + [D6 + 2, D6 + 4, D6 + 7])
]
mix['harp'] = stem('harp', 46, h) * 1.25
LAND = [(T3 + 2.35, A4), (T3 + 2.55, D5), (T3 + 2.75, Fs5), (T3 + 2.95, B5), (T3 + 3.15, D6)]
CR = [(T4 + x, n) for x, n in zip((0.10, 0.62, 1.10, 1.54, 1.94), (D5, Fs5, A5, B5, D6))]
be = [(t, 2.5, n, 104) for t, n in LAND] + [(t, 3, n, 108) for t, n in CR] + [(T4 + 3.3, 3, Fs5 + 12, 70), (T4 + 3.75, 3, A5 + 12, 60)]
mix['cel'] = stem('cel', 8, [(t, l, n, v) for t, l, n, v in be] + [(0.6, 1.5, A5, 46), (1.05, 1.5, Fs5, 44), (2.6, 1.5, D6, 50)]) * 0.95
mix['glock'] = stem('glock', 9, be) * 0.55
mix['tub'] = stem('tub', 14, [(t, 3, n - 12, 84) for t, n in CR] + [(T3 - 0.45, 4, D4, 100)]) * 0.42
# drums
roll = [
    (t, 0.12, D3 - 12 if t < HIT - 0.9 else A3 - 12, int(28 + 96 * max(0, (t - T2 - 0.4) / (HIT - T2 - 0.4)) ** 1.6))
    for t in np.arange(T2 + 0.4, HIT - 0.03, 0.062)
]
mix['timp'] = (
    stem(
        'timp',
        47,
        roll
        + [
            (HIT, 1.5, D3 - 12, 127),
            (T3 + 1.05, 0.8, G3 - 12, 112),
            (T3 + 2.35, 0.8, B3 - 12, 112),
            (T3 + 3.4, 0.8, A3 - 12, 116),
            (T3 + 3.9, 0.3, A3 - 12, 100),
            (T3 + 4.15, 0.3, A3 - 12, 108),
            (T4 + 1.94, 2, D3 - 12, 112),
        ],
    )
    * 1.0
)
mix['taiko'] = (
    stem(
        'taiko',
        116,
        [
            (HIT, 1, 48, 127),
            (HIT, 1, 41, 127),
            (T3 + 1.05, 1, 45, 108),
            (T3 + 1.7, 0.5, 48, 80),
            (T3 + 2.35, 1, 45, 112),
            (T3 + 3.0, 0.5, 48, 84),
            (T3 + 3.4, 1, 43, 116),
            (T4 + 1.94, 1, 43, 104),
        ],
    )
    * 0.9
)
mix['cym'] = stem('cym', 48, [(HIT, 3, 49, 120), (T3 + 1.05, 2, 57, 84), (T4 + 1.94, 3, 49, 88)], bank=128) * 0.7
mix['rev'] = stem('rev', 119, [(HIT - 1.55, 1.55, 60, 112), (T4 + 0.55, 1.4, 60, 64)]) * 0.7
# effects
fx = np.zeros((N, 2))
wn = lambda s: rng.normal(0, 1, int(s * SR))
air = low(wn(END), 380) * 0.22 + band(wn(END), 500, 1400) * 0.02
tt = np.arange(len(air)) / SR
air *= (0.7 + 0.3 * np.sin(tt * 0.9)) * np.interp(tt, [0, 0.4, T2, HIT, T4, END - 1, END], [0, 1, 1, 0.3, 0.6, 0.5, 0])
fx[:, 0] += air[:N] * 0.45
fx[:, 1] += np.roll(air, 900)[:N] * 0.45
sea = band(wn(END), 200, 2600)
sea *= (0.35 + 0.65 * np.sin(tt * 0.75 + 0.4) ** 2) * np.interp(
    tt, [0, 0.3, T2 - 0.1, T2 + 0.2, HIT - 0.5, HIT, T4, T4 + 0.5, END - 1, END], [0, 0.12, 0.12, 0.3, 0.15, 0, 0, 0.2, 0.16, 0]
)
fx += np.stack([sea, np.roll(sea, 2100)], 1)[:N] * 0.05
for k in range(11):  # crickets
    t0 = 0.1 + k * 0.34 + rng.random() * 0.08
    n = int(0.17 * SR)
    a = np.arange(n) / SR
    x = np.sin(2 * np.pi * 4300 * a + 0.3 * np.sin(2 * np.pi * 60 * a)) * (np.sin(2 * np.pi * 31 * a) > 0.1) * np.hanning(n)
    put(fx, low(x, 6500), t0, 0.016 * (1 if t0 < 2.4 else 0.5), -0.6 if k % 2 else 0.7)
for k in range(60):  # the ear flames crackle
    t0 = rng.random() * T2
    n = int(0.012 * SR)
    put(fx, high(rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR / 0.0022), 1500), t0, 0.05 * rng.random() ** 2, -0.3)


def yip(t0, f0, f1, l, g):  # the pup's small gasp
    n = int(l * SR)
    a = np.arange(n) / n
    f = f0 + (f1 - f0) * a**0.6
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * h_) / h_**1.4 for h_ in range(1, 7))
    x = band(x, 500, 3200) + 0.10 * band(rng.normal(0, 1, n), 900, 4000)
    put(fx, x * np.sin(np.pi * a) ** 0.7 * (1 + 0.1 * np.sin(a * 70)), t0, g, -0.1)


yip(1.75, 430, 760, 0.16, 0.055)
yip(2.84, 520, 900, 0.22, 0.06)
# the star tears across the sky: noise and a falling tone that swell to the blow
l = HIT - T2 - 0.0
n = int(l * SR)
a = np.arange(n) / n
x = np.zeros(n)
src = rng.normal(0, 1, n + SR)
for lo_, hi_, w0, w1 in ((90, 400, 0.2, 1.0), (400, 1500, 0.5, 1.0), (1500, 5200, 0.5, 0.55)):
    x += band(src, lo_, hi_)[SR // 2 : SR // 2 + n] * (w0 + (w1 - w0) * a**2)
f = 1500 * (1 - a) ** 1.2 + 120
x = x * 0.55 + 0.16 * np.sin(2 * np.pi * np.cumsum(f) / SR) * (1 - a) ** 0.4
x *= 0.04 + 0.96 * a**2.6
x *= 1 + 0.25 * np.sin(2 * np.pi * (9 + 22 * a) * a * l)
pan = np.interp(a, [0, 1], [0.85, -0.1])
i = int(T2 * SR)
fx[i : i + n, 0] += x * 0.36 * np.cos((pan + 1) * np.pi / 4)
fx[i : i + n, 1] += x * 0.36 * np.sin((pan + 1) * np.pi / 4)
n = int(2.4 * SR)
a = np.arange(n) / SR  # the light that comes over the pup
put(fx, band(rng.normal(0, 1, n), 700, 6000) * np.interp(a, [0, 2.1, 2.4], [0, 1, 0]) ** 2, 1.4, 0.02, 0.5)
# the blow
n = int(4.2 * SR)
a = np.arange(n) / SR
f = 30 + 62 * np.exp(-a / 0.16)
sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-a / 0.95) * np.minimum(a / 0.004, 1)
body = low(rng.normal(0, 1, n), 220) * np.exp(-a / 0.55) * 3.0
crack = high(rng.normal(0, 1, n), 1400) * np.exp(-a / 0.07) * 0.5
rum = low(rng.normal(0, 1, n), 90) * np.exp(-a / 1.3) * 3.5
put(fx, np.tanh((sub * 1.2 + body * 0.5 + crack + rum * 0.45) * 1.3), HIT, 0.62)


# -- tools
def whoosh(t0, l, g, p0, p1, f0=700, f1=2600):
    n = int(l * SR)
    a = np.arange(n) / n
    s = rng.normal(0, 1, n)
    y = band(s, f0 * 0.5, f0 * 1.6) * (1 - a) + band(s, f1 * 0.5, f1 * 1.6) * a
    y *= np.sin(np.pi * a**1.6) ** 1.5
    pn = p0 + (p1 - p0) * a
    i = int(t0 * SR)
    k = min(n, N - i)
    fx[i : i + k, 0] += (y * np.cos((pn + 1) * np.pi / 4))[:k] * g
    fx[i : i + k, 1] += (y * np.sin((pn + 1) * np.pi / 4))[:k] * g


def thump(t0, f, g, p):
    n = int(1.3 * SR)
    a = np.arange(n) / SR
    y = (
        np.sin(2 * np.pi * np.cumsum(f * (1 + 1.4 * np.exp(-a / 0.05))) / SR) * np.exp(-a / 0.32)
        + low(rng.normal(0, 1, n), 500) * np.exp(-a / 0.12) * 1.2
    )
    put(fx, np.tanh(y * 1.2), t0, g, p)


def twinkle(t0, l, g, p, cn=26):
    for _ in range(cn):
        n = int(0.5 * SR)
        a = np.arange(n) / SR
        fr = rng.choice([1174.7, 1480, 1760, 1975.5, 2349.3, 2960, 3520, 3951]) * rng.choice([1, 2])
        put(
            fx,
            np.sin(2 * np.pi * fr * a) * np.exp(-a / 0.09) * np.minimum(a / 0.002, 1),
            t0 + rng.random() ** 1.6 * l,
            g * rng.random(),
            np.clip(p + rng.normal(0, 0.35), -1, 1),
        )


# -- tools end
for k, ((t, _), p) in enumerate(zip(LAND, (0, -0.6, 0.6, -0.45, 0.5))):
    whoosh(T3 + 0.15 + 0.12 * k, t - T3 - 0.1 - 0.12 * k, 0.10, 0, p)
    thump(t, 62 + 7 * k, 0.26, p)
    twinkle(t, 0.9, 0.035, p, 16)
twinkle(T3 + 0.05, 1.8, 0.05, 0, 46)
for k, ((t, _), p) in enumerate(zip(CR, (-0.55, -0.25, 0, 0.3, 0.55))):
    whoosh(t - 0.44, 0.46, 0.11, p - 0.4, p, 900, 3400)
    thump(t, 98, 0.13, p)
    twinkle(t, 0.8, 0.04, p, 16)
twinkle(T4 + 2.3, 2.4, 0.032, 0, 40)
# a wide hall, made of dying noise
n = int(2.6 * SR)
a = np.arange(n) / SR
ir = np.stack([low(rng.normal(0, 1, n), 5200, 1) * np.exp(-a / 0.62) * np.minimum(a / 0.012, 1) for _ in range(2)], 1)
ir = high(ir.T, 160).T
ir /= np.sqrt((ir**2).sum(0))


def hall(x, w):
    return x + w * np.stack([fftconvolve(x[:, c], ir[:, c])[:N] for c in (0, 1)], 1)


music = hall(sum(mix.values()), 0.50)
fxh = hall(fx, 0.22)
duck = 1 - 0.45 * np.exp(-np.maximum(np.arange(N) / SR - HIT, 0) / 0.35) * (np.arange(N) / SR >= HIT)
print({k: round(float(np.sqrt((v**2).mean())), 4) for k, v in mix.items()}, 'fx', float(np.sqrt((fx**2).mean())))
music *= 0.17 / np.sqrt((music[int(T3 * SR) : int((T3 + 4) * SR)] ** 2).mean())
out = music * duck[:, None] + fxh * 0.95
ride = 10 ** (
    np.interp(np.arange(N) / SR, [0, T2 - 1.2, HIT - 1.2, HIT - 0.05, HIT, T4 - 0.6, T4 + 0.8, END], [11, 9, 4, 1, 0, 0, 4, 4.5]) / 20
)
out *= ride[:, None]
out = high(out.T, 28).T
fade = np.interp(np.arange(N) / SR, [0, 0.25, END - 1.5, END], [0, 1, 1, 0])
out = out * fade[:, None]
pk = np.abs(out).max()
out = np.tanh(out * 1.12) / np.tanh(max(1.12 * pk, 1.0)) * 0.93
for x0, x1, nm in ((0, T2, '1'), (T2, HIT, '2'), (HIT, HIT + 0.6, 'hit'), (T3, T4, '3'), (T4, END, '4')):
    s_ = out[int(x0 * SR) : int(x1 * SR)]
    print(nm, 'rms dB', round(20 * np.log10(np.sqrt((s_**2).mean())), 1), 'peak', round(float(np.abs(s_).max()), 2))
with wave.open('snd/star2.wav', 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((out * 32767).astype('<i2').tobytes())
