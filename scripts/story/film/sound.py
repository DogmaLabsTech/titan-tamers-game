# The music and sound from the graduation to the waking (part two of the film); joined to the star's own in one track, film.wav.
from place import HERE

src_ = open(HERE + '/sound_star.py').read()
Z0 = 400 / 24 - 1.0
END_ = 1656 / 24 - Z0 + 0.6
exec(src_[: src_.index('# -- head ends')])  # the star's instruments and tools, for this part's length
s1 = src_[src_.index('# -- tools\n') : src_.index('# -- tools end')]
Z = lambda film: film - Z0  # film seconds -> this part's seconds
GR, CL, PR, GW, GF, LP, FT, CS, TH, RE, BA, CA, CK, FR, BL, GY, SU, KN, WK, WB, WC, EN = [
    Z(v / 24)
    for v in (400, 534, 476, 614, 646.2, 694, 738, 760, 802, 816.2, 844, 867.5, 914, 920, 970, 1114, 1184, 1272, 1364, 1430, 1568, 1656)
]
fx = np.zeros((N, 2))
wn = lambda s: rng.normal(0, 1, int(s * SR))
exec(s1)
mix = {}
bt = (LP - GR) / 24
b = lambda k: GR + k * bt
C2, D2, E2, Fs2, G2, A2, B2 = 36, 38, 40, 42, 43, 45, 47
# ---- graduation: a bright march, 24 beats; the growing falls on beat 20
prog = [
    (0, 4, (D3, Fs3, A3, D4), D2),
    (4, 4, (G3 - 12, B3, D4, G4), G2),
    (8, 4, (B3 - 12, D4, Fs4, B4), B2),
    (12, 4, (A3, Cs4, E4, A4), A2),
    (16, 2, (G3, B3, D4, G4), G2),
    (18, 2, (A3, Cs4, E4, A4), A2),
    (20, 4, (D3, A3, D4, Fs4, A4), D2),
]
S = []
P_ = []
B_ = []
for k, l, ns, r in prog:
    S += chord(ns, b(k), l * bt * 0.96, 92 if k < 16 else 104)
    B_ += [(b(k + i), bt * 0.8, r + (0 if i % 2 == 0 else 7), 92) for i in range(l)]
    if k < 20:
        P_ += [(b(k + i + 0.5), bt * 0.4, n + 12, 74) for i in range(l) for n in ns[1:4]]
mel = [
    (0, 1, D5),
    (1, 0.5, A4),
    (1.5, 0.5, D5),
    (2, 1.5, Fs5),
    (3.5, 0.5, E5),
    (4, 1.5, D5),
    (5.5, 0.5, B4),
    (6, 2, G5),
    (8, 1, Fs5),
    (9, 0.5, D5),
    (9.5, 0.5, Fs5),
    (10, 1.5, B5),
    (11.5, 0.5, A5),
    (12, 1.5, E5),
    (13.5, 0.5, Cs5),
    (14, 2, A5),
    (16, 0.5, B4),
    (16.5, 0.5, D5),
    (17, 1, G5),
    (18, 0.5, Cs5),
    (18.5, 0.5, E5),
    (19, 1, A5),
    (20, 0.75, D6),
    (20.75, 0.25, A5),
    (21, 1, D6),
    (22, 0.5, Cs6),
    (22.5, 0.5, D6),
    (23, 1, Fs5 + 12),
]
M = [(b(k), l * bt * 0.94, n, 100 if k < 16 else 112) for k, l, n in mel]
up = lambda L, d, v=0: [(t, l, n + d, vv + v) for t, l, n, vv in L]
strs = list(S)
horn = up([m for m in M], -12, -4)[:]
trp = [m for m in M if m[0] < b(4) or m[0] >= b(16)]
flute = [m for m in M]
glk = [m for m in M]
drumL = []
for k in range(24):
    drumL += (
        [(b(k), 0.2, 36, 92 if k % 2 == 0 else 0), (b(k) + bt / 2, 0.1, 42, 50)]
        + ([(b(k), 0.1, 38, 78)] if k % 2 else [])
        + ([(b(k) + bt * 0.75, 0.1, 38, 44)] if k % 4 == 3 else [])
    )
drumL = (
    [d for d in drumL if d[3] > 0]
    + [(b(18) + i * bt / 6, 0.1, 38, int(38 + 72 * i / 12)) for i in range(12)]
    + [(b(0), 2, 49, 104), (b(20), 3, 49, 118), (b(20), 2, 57, 90)]
)
timp = [(b(k), 0.5, D3 - 12, 96) for k in (0, 2, 20, 21, 22, 23)] + [
    (b(18) + i * bt / 8, 0.1, A2, int(40 + 70 * i / 16)) for i in range(16)
]
# ---- the wild one: hush, leap, fight, the throw, the ball, the click
strs += chord((B2 + 12, D4, Fs4), LP, 0.6, 54) + chord((E3, G3, B3, E4), LP + 0.62, 1.15, 104)
trem = chord((Fs4, B4), LP, 0.62, 70) + chord((G4, B4, E5), LP + 0.6, 1.2, 108)
ost = []
st = 0.1041667
for i in range(int((TH - FT) / st)):
    r = (B2, B2, D3, B2, Fs3, B2, D3, B2)[i % 8] + (0 if i < 13 else 3 if i < 18 else 0)
    ost.append((FT + i * st, st * 0.8, r, 88 + (16 if i % 4 == 0 else 0) + min(i, 14)))
for i in range(int((BA - TH) / st)):
    r = (E3, E3, G3, E3, B3, E3, G3, A3)[i % 8]
    ost.append((TH + i * st, st * 0.8, r, 92 + (14 if i % 4 == 0 else 0)))
strs += (
    chord((B2, Fs3, B3, D4), CS, 1.6, 112) + chord((E3, B3, E4, G4), TH, 0.6, 104) + chord((A2, E3, A3, Cs4), TH + 0.6, BA - TH - 0.6, 112)
)
horn += [
    (FT, 0.4, B3, 96),
    (FT + 0.42, 0.2, B3, 92),
    (FT + 0.62, 0.3, D4, 104),
    (CS, 1.0, Fs4, 118),
    (CS + 1.0, 0.6, D4, 100),
    (TH, 0.3, E4, 104),
    (TH + 0.3, 0.3, G4, 108),
    (TH + 0.6, 1.1, A4, 118),
]
drumL += [(FT + i * st * 2, 0.1, 41 if i % 2 else 36, 84 + (20 if i % 4 == 0 else 0)) for i in range(int((BA - FT) / (st * 2)))] + [
    (CS, 2, 49, 120),
    (LP + 0.62, 1.5, 57, 96),
    (TH, 2, 57, 92),
]
timp += [(CS, 1, B2, 124), (TH, 0.6, E3, 110), (TH + 0.6, 1, A2, 116)]
strs += chord((G3, D4, A4), BA, 0.98, 52) + chord((G3, B3, D4, Fs4, A4), CA, 0.95, 88) + chord((A3, E4, A4), CA + 0.95, 1.0, 56)
cel = [(BA + i * 0.16, 1.0, n, 72) for i, n in enumerate((A5, Fs5 + 12, D6, A5 + 12, Fs5 + 12, D6))] + [
    (CA + i * 0.07, 1.2, n, 92 - 2 * i) for i, n in enumerate((D5, Fs5, A5, D6, Fs5 + 12, A5 + 12, D6 + 12))
]
jg = [(0, 0.10, D5), (0.12, 0.10, Fs5), (0.24, 0.10, A5), (0.36, 0.55, D6)]
trp += [(CK + t, l, n, 108) for t, l, n in jg]
glk += [(CK + t, l, n + 12, 112) for t, l, n in jg]
horn += [(CK + t, l, n - 12, 104) for t, l, n in jg]
drumL += [(CK, 2, 57, 88), (CK + 0.36, 2, 49, 96)]
strs += (
    chord((D3, A3, D4, Fs4), CK, 0.95, 96)
    + chord((G3, B3, D4, G4), CK + 0.95, 0.7, 92)
    + chord((A3, Cs4, E4, A4), CK + 1.65, BL - CK - 1.65, 98)
)
flute += [(CK + 0.95, 0.35, B5, 84), (CK + 1.3, 0.35, D6, 88), (CK + 1.65, 0.6, E5 + 12, 92)]
# ---- four blows: a bar of 1.5 s each, the blow on .58
seq = ((B2, (B3, D4, Fs4, B4)), (C2 + 12 + 1, (Cs4, E4, G4, Cs5)), (D3, (D4, Fs4, A4, D5)), (E3, (E4, G4 + 1, B4, E5)))
for k, (r, ns) in enumerate(seq):
    t0 = BL + 1.5 * k
    h_ = t0 + 0.58
    for i in range(16):
        t = t0 + i * 0.09375
        ost.append((t, 0.075, r + (0, 0, 12, 0, 7, 0, 12, 0)[i % 8], 96 + (18 if i % 4 == 0 else 0)))
    strs += chord(ns, h_, 0.86, 120) + chord(ns[:2], t0, 0.5, 80)
    horn += [(h_, 0.84, ns[2], 122), (h_, 0.84, ns[0], 112), (t0, 0.25, ns[0], 92), (t0 + 0.28, 0.25, ns[1], 98)]
    trp += [(h_, 0.6, ns[3], 104 + 3 * k)]
    trem += chord(ns[1:], t0, 0.56, 96)
    drumL += (
        [(h_, 2, 49 if k % 2 == 0 else 57, 122), (h_, 0.4, 36, 124)]
        + [(t0 + i * 0.1875, 0.1, (41, 43, 45, 47)[i % 4], 74 + 6 * i) for i in range(4)]
        + [(h_ + 0.1875 * (i + 1), 0.1, 41, 84) for i in range(4)]
    )
    timp += [(h_, 0.8, r if r > B2 else r, 124)]
# ---- five gyms, then the summit
for i, n in enumerate((D5, Fs5, A5, B5, D6)):
    t = GY + 0.22 + 0.42 * i
    cel += [(t, 2.4, n, 112), (t, 2.4, n + 12, 84)]
    glk += [(t, 2, n, 96)]
    horn += [(t, 0.38, n - 24, 82 + 6 * i)]
    timp += [(t, 0.4, A2, 70 + 8 * i)]
strs += chord((A2, E3, A3, Cs4), GY, 1.5, 70) + chord((A2, E3, A3, Cs4, E4), GY + 1.5, SU - GY - 1.52, 96)
trem += chord((E4, A4, Cs5), GY, SU - GY - 0.03, 96)
drumL += [(GY + 1.6 + i * 0.0675, 0.06, 38, int(26 + 80 * i / 19)) for i in range(19)]
q = (KN - SU) / 8
m2 = [(0, 1, D4), (1, 0.5, A4), (1.5, 0.5, B4), (2, 1.5, D5), (3.5, 0.5, Cs5), (4, 0.75, B4), (4.75, 0.25, Cs5), (5, 1, E5), (6, 2.4, Fs5)]
horn += [(SU + k * q, l * q * 0.97, n, 122) for k, l, n in m2] + [(SU + k * q, l * q * 0.97, n - 12, 112) for k, l, n in m2]
trp += [(SU + k * q, l * q * 0.97, n, 100) for k, l, n in m2 if k >= 2]
su = [
    (0, 2, (D3, A3, D4, Fs4, A4), D2),
    (2, 2, (G3 - 12, D4, G4, B4), G2),
    (4, 1, (B3 - 12, Fs3, D4, B4), B2),
    (5, 1, (A3 - 12, E4, A4, Cs5), A2),
    (6, 2.6, (D3, A3, D4, Fs4, A4, D5), D2),
]
choir = []
for k, l, ns, r in su:
    strs += chord(ns, SU + k * q, l * q * 0.98, 122)
    choir += chord([n for n in ns if n >= A3], SU + k * q, l * q * 0.98, 122)
    B_ += [(SU + k * q, l * q * 0.95, r, 116), (SU + k * q, l * q * 0.95, r + 12, 100)]
    timp += [(SU + k * q, 1, r if r >= D2 + 2 else r + 12, 118)]
drumL += [(SU, 3, 49, 124), (SU + 2 * q, 2, 57, 100), (SU + 6 * q, 3, 49, 118)]
harp = [(SU - 0.28 + i * 0.03, 1.2, n, 84 + 2 * i) for i, n in enumerate((D3, Fs3, A3, D4, Fs4, A4, D5, Fs5, A5, D6))]
# ---- "it could be you": only a harp, a bell and a breath of strings
soft = []
lull = [(0, 0.55, D5), (0.6, 0.35, A4), (0.95, 0.35, B4), (1.3, 0.9, D5), (2.25, 0.35, E5), (2.6, 1.2, Fs5)]
soft += chord((G3, D4, B4), KN, 1.9, 60) + chord((A3, E4, Cs5), KN + 1.9, 1.9, 62)
cel += [(KN + 0.15 + t, l + 1, n + 12, 70) for t, l, n in lull]
harp += [(KN + i * 0.24, 1.4, n, 58) for i, n in enumerate((G3, D4, G4, B4, D5, B4, G4, D4, A3, E4, A4, Cs5, E5, A5, Cs6, E5 + 12))]
choir += chord((Cs5, E5, A5), KN + 2.3, 1.7, 72)
# ---- morning: the tune as a lullaby, a flute that wakes slowly
wq = 0.62
mo = [(1.0, 2, D5), (3, 1, A4), (4, 1, B4), (5, 3, D5), (8, 1, Cs5), (9, 1.5, B4), (10.5, 0.5, Cs5), (11, 2.5, A4)]
harp += [
    (WK + 0.35 + i * wq / 2, 1.8, n, 54)
    for i, n in enumerate(
        [D3, A3, D4, Fs4, A4, Fs4, D4, A3]
        + [G3, D4, G4, B4, D5, B4, G4, D4]
        + [B2 + 0, Fs3, B3, D4, Fs4, D4, B3, Fs3]
        + [A2, E3, A3, Cs4, E4, Cs4, A3, E3]
    )
]
flute += [(WK + 0.35 + k * wq, l * wq * 0.95, n, 62) for k, l, n in mo]
soft += (
    chord((D3, A3, Fs4), WK + 0.6, 2.4, 46)
    + chord((G3, D4, B4), WK + 2.85, 2.4, 50)
    + chord((B2, Fs3, D4), WK + 5.3, 1.9, 50)
    + chord((A2, E3, Cs4), WK + 7.2, 2.0, 54)
)
harp += [(WC + 0.1 + i * 0.21, 1.5, n, 58) for i, n in enumerate((G3, B3, D4, G4, A3, Cs4, E4, A4))]
soft += chord((G3, D4, B4), WC, 0.95, 58) + chord((A3, E4, Cs5), WC + 0.95, 1.15, 62) + chord((D3, A3, D4, Fs4, A4), WC + 2.12, 1.9, 80)
T_ = WC + 2.12
flute += [(WC + 0.95, 0.5, Cs5, 66), (WC + 1.5, 0.55, E5, 72), (T_, 1.7, Fs5, 84)]
cel += [(T_ + i * 0.09, 2, n, 84) for i, n in enumerate((D5, Fs5, A5, D6, Fs5 + 12))]
glk += [(T_ + 0.36, 2, D6, 76)]
mix['strings'] = stem('strings', 48, strs) * 1.0
mix['slow'] = stem('slow', 49, soft + [x for x in strs if x[1] > 0.9]) * 0.75
mix['trem'] = stem('trem', 44, trem) * 0.6
mix['ost'] = stem('ost', 48, ost) * 0.62
mix['cello'] = stem('cello', 42, ost) * 0.5
mix['pizz'] = stem('pizz', 45, P_) * 0.8
mix['horns'] = stem('horns', 60, horn) * 0.95
mix['trumpet'] = stem('trumpet', 56, trp) * 0.5
mix['choir'] = stem('choir', 52, choir) * 0.9
mix['bass'] = stem('bass', 43, B_) * 0.9
mix['tuba'] = stem('tuba', 58, B_) * 0.35
mix['flute'] = stem('flute', 73, flute) * 0.62
mix['harp'] = stem('harp', 46, harp) * 1.2
mix['cel'] = stem('cel', 8, cel) * 0.95
mix['glock'] = stem('glock', 9, glk) * 0.34
mix['timp'] = stem('timp', 47, timp) * 0.95
mix['drums'] = stem('drums', 48, drumL, bank=128) * 0.62
mix['tai'] = (
    stem('tai', 116, [(CS, 1, 43, 127), (GF, 1, 43, 120)] + [(BL + 1.5 * k + 0.58, 1, 41 + k, 127) for k in range(4)] + [(SU, 1, 43, 120)])
    * 0.9
)
mix['rev'] = stem('rev', 119, [(GF - 1.4, 1.4, 60, 100), (CS - 0.9, 0.9, 60, 80), (SU - 1.5, 1.5, 60, 112), (KN + 2.4, 1.5, 60, 60)]) * 0.7


# ======== effects
def noise(t0, l, lo_, hi_, g, shape, p0=0, p1=0):
    n = int(l * SR)
    a = np.arange(n) / n
    y = band(rng.normal(0, 1, n), lo_, hi_) * np.interp(a, *zip(*shape))
    pn = p0 + (p1 - p0) * a
    i = max(0, int(t0 * SR))
    k = min(n, N - i)
    fx[i : i + k, 0] += (y * np.cos((pn + 1) * np.pi / 4))[:k] * g
    fx[i : i + k, 1] += (y * np.sin((pn + 1) * np.pi / 4))[:k] * g


def claps(t0, l, g, rate):
    for _ in range(int(l * rate)):
        t = t0 + l * rng.random()
        n = int(0.045 * SR)
        a = np.arange(n) / SR
        f = rng.uniform(900, 2200)
        put(
            fx,
            band(rng.normal(0, 1, n), f * 0.6, f * 1.7) * np.exp(-a / 0.010),
            t,
            g * rng.uniform(0.3, 1) * np.interp(t - t0, [0, 0.4, l * 0.7, l], [0.2, 1, 1, 0.1]),
            rng.uniform(-0.9, 0.9),
        )


claps(GR - 0.3, 3.6, 0.060, 95)
claps(GF + 0.15, 2.0, 0.060, 90)
claps(PR + 1.7, 0.9, 0.035, 60)


def crowd(t0, l, g, vs=14):  # young voices cheering: gliding vowels, far off
    for _ in range(vs):
        n = int(l * SR * rng.uniform(0.6, 1))
        a = np.arange(n) / n
        f0 = rng.uniform(300, 520) * (1 + 0.25 * np.sin(np.pi * a**0.6)) * (1 + 0.012 * np.sin(2 * np.pi * rng.uniform(5, 7) * a * l))
        ph = 2 * np.pi * np.cumsum(f0) / SR
        x = sum(np.sin(ph * h_) / h_ for h_ in range(1, 9))
        x = band(x, 650, 1300) + 0.45 * band(x, 2100, 3400) + 0.05 * band(rng.normal(0, 1, n), 900, 4000)
        put(fx, x * np.sin(np.pi * a**0.7) ** 1.3, t0 + rng.uniform(0, 0.25), g * rng.uniform(0.4, 1), rng.uniform(-0.8, 0.8))


crowd(GR, 1.7, 0.010)
crowd(GF + 0.1, 1.5, 0.012)


def pop(t0, g, p):
    n = int(0.12 * SR)
    a = np.arange(n) / SR
    put(fx, (low(rng.normal(0, 1, n), 900) * 2 * np.exp(-a / 0.018) + high(rng.normal(0, 1, n), 2500) * 0.4 * np.exp(-a / 0.03)), t0, g, p)


for t, p in ((GR + 0.12, -0.6), (GR + 0.3, 0.6), (GR + 1.2, -0.3)):
    pop(t, 0.16, p)


def boom(t0, g, f0=30, f1=62, d=0.7, p=0):
    n = int(2.6 * SR)
    a = np.arange(n) / SR
    f = f0 + f1 * np.exp(-a / 0.12)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-a / d) * np.minimum(a / 0.003, 1)
    put(
        fx,
        np.tanh(
            (s * 1.2 + low(rng.normal(0, 1, n), 240) * np.exp(-a / 0.35) * 1.4 + high(rng.normal(0, 1, n), 1500) * np.exp(-a / 0.05) * 0.4)
            * 1.2
        ),
        t0,
        g,
        p,
    )


def zap(t0, l, g, p=0, f=95):
    n = int(l * SR)
    a = np.arange(n) / SR
    sq = np.sign(np.sin(2 * np.pi * f * a + 6 * np.sin(2 * np.pi * 31 * a))) * (rng.random(n // 240 + 2).repeat(240)[:n] > 0.35)
    x = band(sq + 0.8 * rng.normal(0, 1, n) * (rng.random(n // 96 + 2).repeat(96)[:n] > 0.6), 500, 7000)
    put(fx, x * np.minimum(a / 0.004, 1) * np.exp(-a / (l * 0.45)), t0, g, p)


def cry(t0, f0, f1, l, g, p=0, rough=0, lo_=500, hi_=3200):
    n = int(l * SR)
    a = np.arange(n) / n
    f = f0 + (f1 - f0) * np.sin(np.pi * a**0.7)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * h_) / h_**1.2 for h_ in range(1, 10))
    x *= 1 + rough * np.sin(2 * np.pi * 38 * a * l + 3 * np.sin(2 * np.pi * 11 * a * l))
    x = band(x, lo_, hi_) + 0.14 * band(rng.normal(0, 1, n), lo_, hi_ * 1.5)
    put(fx, x * np.minimum(a / 0.06, 1) * np.minimum((1 - a) / 0.3, 1), t0, g, p)


# the growing
twinkle(GF - 1.0, 1.2, 0.03, 0, 30)
whoosh(GF - 1.1, 1.15, 0.16, -0.6, 0.3, 300, 3200)
boom(GF, 0.40)
noise(GF, 1.6, 200, 2400, 0.10, ((0, 1), (0.15, 0.5), (1, 0)))
cry(GF + 0.28, 120, 190, 0.95, 0.17, 0, 0.65, 140, 1500)
twinkle(GF + 0.05, 1.4, 0.035, 0, 30)
cry(GW + 0.35, 520, 760, 0.16, 0.05)
cry(GW + 0.62, 560, 820, 0.14, 0.045)
# the wild one
noise(LP + 0.10, 0.32, 1500, 7000, 0.10, ((0, 0), (0.3, 1), (1, 0)), -0.3, 0.1)
noise(LP + 0.48, 0.26, 1500, 8000, 0.17, ((0, 0), (0.3, 1), (1, 0)), 0, 0.1)
zap(LP + 0.72, 0.9, 0.05, 0.1)
cry(LP + 0.74, 620, 980, 0.34, 0.085, 0.05)
whoosh(LP + 0.62, 0.9, 0.10, 0, 0.1, 500, 1800)
for i in range(6):
    thump(FT + 0.05 + i * 0.135, 150, 0.055, -0.5 if i % 2 else 0.5)
zap(FT + 0.1, 0.8, 0.03, 0.5)
cry(FT + 0.45, 300, 430, 0.25, 0.07, -0.4, 0.3, 300, 2400)
boom(CS, 0.62)
zap(CS, 0.7, 0.10, 0.3)
noise(CS, 0.7, 400, 5000, 0.20, ((0, 1), (0.2, 0.35), (1, 0)))
noise(CS + 0.35, 0.6, 300, 2200, 0.07, ((0, 0), (0.3, 1), (1, 0)), 0.2, 0.6)
for i in range(4):
    noise(CS + 1.0 + i * 0.21, 0.13, 900, 3600, 0.030, ((0, 0), (0.4, 1), (1, 0)), 0.5, 0.5)
whoosh(RE - 0.30, 0.42, 0.17, -0.3, 0.2, 500, 2600)
whoosh(RE, 0.55, 0.20, 0.1, -0.2, 900, 4200)
whoosh(BA, 0.98, 0.055, -0.7, 0.1, 600, 1500)
for i in range(6):
    whoosh(BA + i * 0.155, 0.13, 0.045, -0.5 + i * 0.1, -0.4 + i * 0.1, 1200, 2600)
# caught
pop(CA, 0.16, 0)
twinkle(CA, 1.3, 0.05, 0, 46)
noise(CA, 0.9, 900, 9000, 0.09, ((0, 0.4), (0.35, 1), (1, 0)))
whoosh(CA + 0.08, 0.55, 0.13, 0.2, 0, 3200, 500)
thump(CA + 0.92, 120, 0.20, -0.05)
thump(CA + 1.22, 130, 0.10, -0.05)
noise(CA + 0.92, 0.2, 1500, 7000, 0.06, ((0, 1), (1, 0)))
for t, g in ((CA + 1.50, 0.09), (CA + 1.70, 0.09)):
    n = int(0.06 * SR)
    a = np.arange(n) / SR
    put(fx, np.sin(2 * np.pi * 640 * a) * np.exp(-a / 0.012) + band(rng.normal(0, 1, n), 800, 3000) * np.exp(-a / 0.008) * 0.6, t, g, -0.05)
n = int(0.9 * SR)
a = np.arange(n) / SR
put(
    fx,
    (np.sin(2 * np.pi * 1760 * a) + 0.6 * np.sin(2 * np.pi * 2637 * a) + 0.3 * np.sin(2 * np.pi * 3520 * a)) * np.exp(-a / 0.22),
    CK,
    0.075,
    0,
)
n = int(0.05 * SR)
a = np.arange(n) / SR
put(fx, band(rng.normal(0, 1, n), 1500, 6000) * np.exp(-a / 0.006), CK - 0.01, 0.20, 0)
twinkle(CK, 1.0, 0.04, 0, 24)
cry(FR + 0.35, 640, 900, 0.20, 0.06, 0.3)
cry(FR + 0.62, 700, 980, 0.18, 0.055, 0.3)
cry(FR + 1.15, 420, 640, 0.16, 0.05, -0.3)
# four blows
B4_ = [BL + 1.5 * k for k in range(4)]
whoosh(B4_[0] + 0.05, 0.5, 0.16, -0.7, 0, 300, 1400)
noise(B4_[0] + 0.25, 1.05, 180, 3800, 0.34, ((0, 0), (0.3, 1), (0.6, 0.7), (1, 0)), -0.6, 0.5)
noise(B4_[0] + 0.60, 0.7, 1500, 9000, 0.12, ((0, 1), (0.4, 0.5), (1, 0)), 0.3, 0.5)
boom(B4_[0] + 0.58, 0.55)
cry(B4_[0] + 0.12, 150, 230, 0.4, 0.11, -0.5, 0.7, 140, 1500)
cry(B4_[1] + 0.05, 170, 260, 0.40, 0.12, 0.5, 0.7, 140, 1700)
noise(B4_[1] + 0.28, 1.1, 60, 900, 1.1, ((0, 0), (0.25, 1), (0.65, 0.8), (1, 0)), 0.6, -0.4)
noise(B4_[1] + 0.28, 1.1, 900, 5200, 0.10, ((0, 0), (0.3, 1), (0.7, 0.6), (1, 0)), 0.6, -0.4)
boom(B4_[1] + 0.58, 0.58)
for _ in range(90):
    n = int(0.012 * SR)
    put(
        fx,
        high(rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR / 0.0025), 1200),
        B4_[1] + 0.3 + rng.random() * 1.1,
        0.10 * rng.random() ** 2,
        rng.uniform(-0.6, 0.6),
    )
for i in range(5):
    whoosh(B4_[2] + 0.12 + 0.07 * i, 0.42, 0.085, -0.7, 0.3, 500 + 120 * i, 2600)
noise(B4_[2] + 0.15, 1.25, 2500, 9000, 0.085, ((0, 0), (0.3, 1), (0.7, 0.8), (1, 0)), -0.7, 0.7)
boom(B4_[2] + 0.58, 0.52, 36, 60, 0.5)
cry(B4_[2] + 0.62, 210, 150, 0.45, 0.10, 0.4, 0.8, 160, 1700)
zap(B4_[3] + 0.08, 0.5, 0.06, 0.5, 70)
zap(B4_[3] + 0.50, 0.9, 0.17, 0, 110)
zap(B4_[3] + 0.56, 0.7, 0.14, -0.4, 62)
boom(B4_[3] + 0.58, 0.70)
n = int(1.2 * SR)
a = np.arange(n) / SR
put(
    fx,
    high(rng.normal(0, 1, n), 900) * (np.exp(-a / 0.03) + 0.35 * np.exp(-a / 0.25) * (rng.random(n // 500 + 2).repeat(500)[:n])),
    B4_[3] + 0.565,
    0.30,
    0,
)
# gyms and the summit
for i in range(5):
    t = GY + 0.22 + 0.42 * i
    p = -0.7 + 0.35 * i
    thump(t, 85, 0.17, p)
    twinkle(t, 0.8, 0.04, p, 14)
    n = int(0.05 * SR)
    put(fx, band(rng.normal(0, 1, n), 700, 3000) * np.exp(-np.arange(n) / SR / 0.008), t - 0.02, 0.13, p)
noise(SU - 0.2, 4.2, 150, 900, 0.16, ((0, 0), (0.1, 1), (0.6, 0.7), (1, 0)), -0.5, 0.5)
whoosh(SU + 1.3, 0.5, 0.06, 0, 0.2, 500, 1800)
# the light, then the room: birds, a breath, the quilt
twinkle(KN + 1.68, 1.0, 0.045, -0.25, 22)
twinkle(KN + 2.6, 1.7, 0.035, 0, 34)
noise(KN + 2.7, 1.6, 2500, 9000, 0.045, ((0, 0), (0.8, 1), (1, 0)))


def bird(t0, p, g, k0):
    for j in range(rng.integers(2, 5)):
        l = rng.uniform(0.05, 0.10)
        n = int(l * SR)
        a = np.arange(n) / n
        f = k0 * (1 + 0.18 * np.sin(np.pi * a * rng.uniform(0.8, 2.2))) * (1 + 0.05 * j)
        put(fx, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * a) ** 1.2, t0 + j * rng.uniform(0.10, 0.14), g, p)


for i in range(15):
    bird(WK + 0.3 + i * 0.80 + rng.random() * 0.3, rng.uniform(-0.9, 0.9), rng.uniform(0.008, 0.022), rng.uniform(2500, 4300))
for i in range(2):
    noise(WK + 0.4 + i * 1.6, 1.3, 260, 1300, 0.022, ((0, 0), (0.45, 1), (0.6, 0.3), (1, 0)))


def yawn(t0, l, g):  # a sleepy breath with a little voice in it
    n = int(l * SR)
    a = np.arange(n) / n
    f = np.interp(a, [0, 0.25, 0.6, 1], [270, 350, 300, 190])
    ph = 2 * np.pi * np.cumsum(f) / SR
    v = sum(np.sin(ph * h_) / h_**1.7 for h_ in range(1, 8))
    br = rng.normal(0, 1, n)
    x = 0.5 * band(v, 350, 1100) + 0.10 * band(v, 1500, 2600) + 0.20 * band(br, 500, 1800) + 0.06 * band(br, 2000, 5000)
    put(fx, x * np.sin(np.pi * a**0.8) ** 1.4, t0, g, 0)


yawn(WB + 4.35, 1.25, 0.070)
noise(WC - 0.12, 0.55, 400, 3500, 0.055, ((0, 0), (0.3, 1), (1, 0)), -0.1, 0.1)
for i in range(4):
    noise(WC + 0.75 + i * 0.385 / 1.0, 0.16, 1200, 4200, 0.018, ((0, 0), (0.5, 1), (1, 0)))
for t in (2.50, 2.78):
    n = int(0.05 * SR)
    a = np.arange(n) / SR
    put(fx, np.sin(2 * np.pi * (900 + 3000 * a) * a) * np.exp(-a / 0.012), WC + t, 0.035, 0)
# ======== the hall, the balance, the join
n = int(2.6 * SR)
a = np.arange(n) / SR
ir = np.stack([low(rng.normal(0, 1, n), 5200, 1) * np.exp(-a / 0.62) * np.minimum(a / 0.012, 1) for _ in range(2)], 1)
ir = high(ir.T, 160).T
ir /= np.sqrt((ir**2).sum(0))


def hall(x, w):
    return x + w * np.stack([fftconvolve(x[:, c], ir[:, c])[:N] for c in (0, 1)], 1)


music = hall(sum(mix.values()), 0.42)
fxh = hall(fx, 0.18)
tt = np.arange(N) / SR
music *= 0.17 / np.sqrt((music[int(SU * SR) : int((SU + 3.3) * SR)] ** 2).mean())


def level(x, t0, t1):
    return 20 * np.log10(np.sqrt((x[int(t0 * SR) : int(t1 * SR)] ** 2).mean()) + 1e-9)


SEC = [
    ('grad', GR, LP, -19.5),
    ('leap', LP, FT, -20),
    ('fight', FT, BA, -18),
    ('ball', BA, CK, -23.5),
    ('friend', CK, BL, -19.5),
    ('blows', BL, GY, -17),
    ('gyms', GY, SU, -20),
    ('summit', SU, KN, -16.5),
    ('you', KN, WK, -20.5),
    ('morning', WK, WC, -25.5),
    ('up', WC, EN, -23.5),
]
gt = []
gv = []
for nm, t0, t1, want in SEC:
    d = want - level(music, t0, t1)
    d = float(np.clip(d, -14, 16))
    gt += [t0 + 0.12, t1 - 0.12]
    gv += [d, d]
    print(nm, 'music', round(level(music, t0, t1), 1), '->', want, 'fx', round(level(fxh, t0, t1), 1))
music *= 10 ** (np.interp(tt, gt, gv) / 20)[:, None]
duck = np.ones(N)
for h_, d in [(CS, 0.45), (GF, 0.35)] + [(x + 0.58, 0.42) for x in B4_]:
    duck *= 1 - d * np.exp(-np.maximum(tt - h_, 0) / 0.22) * (tt >= h_)
out = music * duck[:, None] + fxh * 1.0
wv = wave.open('snd/star2.wav')
s1_ = np.frombuffer(wv.readframes(wv.getnframes()), np.int16).reshape(-1, 2) / 32767.0
T = int((1656 / 24 + 0.6) * SR)
full = np.zeros((T, 2))
cut = 400 / 24
k = min(len(s1_), T)
e1 = np.interp(np.arange(k) / SR, [0, cut - 0.55, cut + 0.35], [1, 1, 0])
full[:k] += s1_[:k] * e1[:, None] * 1.0
i = int(Z0 * SR)
m_ = min(N, T - i)
e2 = np.interp(tt[:m_], [0, GR - 0.35, GR], [0, 0, 1])
full[i : i + m_] += out[:m_] * e2[:, None] * 1.35
full = high(full.T, 28).T
tl = np.arange(T) / SR
full *= np.interp(tl, [0, 1656 / 24 - 0.55, 1656 / 24 + 0.25], [1, 1, 0])[:, None]
pk = np.abs(full).max()
lim = 0.80
g_ = np.abs(full).max(1)
from scipy.ndimage import maximum_filter1d, uniform_filter1d

env_ = uniform_filter1d(maximum_filter1d(g_, int(0.012 * SR)), int(0.012 * SR))
red = np.minimum(1, lim / np.maximum(env_, 1e-6))
full *= uniform_filter1d(red, int(0.02 * SR))[:, None]
full = np.clip(full, -0.84, 0.84)
print('peak before', round(float(pk), 2), 'after', round(float(np.abs(full).max()), 2))
for nm, t0, t1, _ in [('star', Z(0), Z(16), 0)] + SEC:
    print(nm, 'mix', round(level(full, t0 + Z0, t1 + Z0), 1), end='  ')
with wave.open('snd/film.wav', 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((full * 32767).astype('<i2').tobytes())
