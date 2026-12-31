"""The sky goggles: an old flyer's cap of soft leather panels, lined with fleece that curls out round its rim and its ear flaps, and big round
goggles pushed up on the front."""
from hat_kit import *

LEATHER, LEATHER_LOW, DARK, CREAM, BRASS, THREAD, TEAL, ORANGE = map(srgb, (
    "503428", "3c241e", "2e1b18", "fff1d2", "f2b944", "f3c98e", "17a0a6", "ff9a3d"))
COLOURS = {  # its other colours (build_hats.py): this one becomes that one
    "navy": "503428>2f4a70 3c241e>22365a 2e1b18>161f36",
    "tan": "503428>b57a44 3c241e>8f5a30 2e1b18>4a2a1a",
    "forest": "503428>3f6048 3c241e>2c4636 2e1b18>18281f",
}
TILT = 8.0
CAP = [(0.0, 0.152), (0.55, 0.143), (0.90, 0.098), (1.02, 0.055), (1.035, 0.020), (1.060, 0.012), (1.085, 0.020), (1.095, 0.055), (1.070, 0.100),
       (0.970, 0.147), (0.76, 0.185), (0.42, 0.209), (0.0, 0.217)]
IN, RIM, OUT, WALL = on_profile(CAP, [(1.035, 0.020), (1.060, 0.012), (1.085, 0.020), (1.095, 0.055)])

# The ear flaps: how far round they are (from the front), half as wide, how long.
FLAP, HALF, LONG = 1.60, 0.66, 0.126


def flap(turn):
    x = np.clip(np.abs((np.abs(turn) - FLAP) / HALF), 0, 1)
    return ease(x, 1.02, 0.36) ** 0.9


# u is spread so the flaps' steep sides get more faces.
_t = np.linspace(-math.pi, math.pi, 4001)
_w = 1 + 1.2 * (bump(np.abs(_t), FLAP - HALF * 0.6, 0.35) + bump(np.abs(_t), FLAP + HALF * 0.6, 0.35))
_c = np.concatenate([[0], np.cumsum((_w[1:] + _w[:-1]) / 2)])
_c /= _c[-1]


def way(u):
    return np.interp(u, _c, _t)


def seam_off(x, turn):
    """How far (shares) from the nearest seam: two run front to back over the top, one down each side."""
    return np.minimum(np.abs(np.abs(x) - 0.33), np.where(np.abs(x) > 0.33, np.abs(np.abs(turn) - FLAP) * 1.0, 9))


def shape(turn, r, z, v):
    d = flap(turn)
    low = ease(z, 0.075, 0.010)
    out = ease(v, WALL, WALL + 0.12)
    dip = np.exp(-(seam_off(r * np.sin(turn), turn) / 0.075) ** 2)
    # soft gathers where the flaps begin
    r = r + out * (0.012 - 0.026 * dip) * ease(r, 0.0, 0.3)
    r = r + low * d * (0.040 - 0.022 * low)
    return r, z - LONG * d * low


_cap = revolve(CAP, shape, TILT)


def cap(u, v):
    return _cap(way(u) / TAU + 0.5, v)


def untilt(p):
    return turned(p, -TILT, "x", HEAD_C) - HEAD_C


EAR = _cap(np.array([0.5 + FLAP / TAU, 0.5 - FLAP / TAU]), np.array([WALL - 0.022] * 2))


def paint_cap(c):
    t = way(c.u)
    q = untilt(c.p)
    out = c.v > RIM
    base = c.brushed(LEATHER, 0.13, 0.07)
    # Soft leather: a warm glow on what is raised, darker low and near seams.
    base = mix(base, c.brushed(LEATHER_LOW, 0.10), 0.55 * ease(q[..., 2], 0.05, -0.10))
    base = base * (1 + 0.08 * ease(q[..., 2], 0.08, 0.20))[..., None]
    prof = spline(np.asarray(CAP) * (HEAD_R[1], 1.0), c.v)
    r = prof[..., 0] / HEAD_R[1]
    x = r * np.sin(t)
    o1 = (np.abs(x) - 0.33) * HEAD_R[1]
    slope = np.sqrt(np.clip(1 - np.clip(c.n[..., 0], -0.95, 0.95) ** 2, 0.1, 1))
    o1 = o1 / slope
    o2 = np.where(np.abs(x) > 0.33, (np.abs(t) - FLAP) * np.hypot(q[..., 0], q[..., 1]), 9)
    o2 = np.where(q[..., 2] > -0.012, o2, 9)
    off = np.minimum(np.abs(o1), np.abs(o2))
    puff = ease(off, 0.0, 0.030)
    base = base * (0.84 + 0.20 * puff)[..., None]
    g = groove(off, 0.0045)
    base = mix(base, base * 0.50, g)
    along1, along2 = q[..., 1] * 1.15 + 0.3 * q[..., 2], q[..., 2] * 1.2
    thread = np.maximum(dashes(np.abs(o1) - 0.0062, along1, 0.0013, 0.0075, 0.0045), dashes(np.abs(o2) - 0.0062, along2, 0.0013, 0.0075, 0.0045) * (np.abs(o1) > 0.009))
    thread = thread * (1 - ease(q[..., 2], 0.082, 0.074) * ease(np.cos(t), 0.70, 0.80))  # none peep out under the goggles
    h = -0.0013 * g + 0.0006 * bump(off, 0.006, 0.005)
    # The ear pads: a stitched round with small holes.
    for e in EAR:
        w = c.p - e
        a, b = w[..., 1], w[..., 2]
        d = np.where(np.sign(c.p[..., 0]) == np.sign(e[0]), np.hypot(a, b), 1.0)
        pad = ease(d, 0.0305, 0.0285)
        base = mix(base, c.brushed(LEATHER * 1.22, 0.08), pad)
        base = mix(base, base * 0.55, ease(np.abs(d - 0.0300), 0.0022, 0.0006))
        thread = np.where(d < 0.033, dashes(d - 0.0245, np.arctan2(a, b) * 0.0245, 0.0013, 0.0075, 0.0045), thread)
        holes = np.minimum(d, np.hypot(np.abs(np.mod(np.arctan2(a, b) + math.pi / 6, math.pi / 3) - math.pi / 6) * d, d - 0.0125))
        base = mix(base, c.fill(DARK * 0.5), ease(holes, 0.0034, 0.0024))
        h = np.where(d < 0.033, 0.0012 * pad - 0.0012 * ease(holes, 0.0040, 0.0020), h)
    base = mix(base, c.fill(THREAD), thread * 0.92)
    h = h + 0.0004 * thread
    wool, dent = curls(c.u * 90, c.v * 46, 90, 46)
    lining = c.brushed(CREAM * 0.86, 0.05) * (0.72 + 0.30 * dent)[..., None]
    return np.where(out[..., None], base, lining), np.where(out, h * ease(c.v, 0.985, 0.94), 0.0008 * dent)


# ---- fleece

def curls(x, y, nx, ny, seed=3):
    """Cells of a loose grid nx by ny that closes on itself: (which, 0 between them to 1 on top, round)."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    rng = np.random.default_rng(seed)
    jx, jy = rng.uniform(0.16, 0.84, (ny, nx)), rng.uniform(0.16, 0.84, (ny, nx))
    f1 = np.full(np.shape(x), 9.0); who = np.zeros(np.shape(x), int)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a, b = i + di, j + dj
            m, n = np.mod(a, nx), np.mod(b, ny)
            d = np.hypot(a + jx[n, m] - x, b + jy[n, m] - y)
            near = d < f1
            who = np.where(near, n * nx + m, who)
            f1 = np.where(near, d, f1)
    return who, np.clip(1 - (f1 / 0.80) ** 2, 0, 1)


def nap(c, way, fine, long, seed=3):
    """Fine soft strands lying along `way`: 0..1 (noise drawn out along the pile)."""
    t = unit(way - c.n * np.sum(way * c.n, axis=-1, keepdims=True))
    steps = int(np.ceil(long / fine))
    a = sum(noise(c.p + t * (long * ((k + 0.5) / steps - 0.5)), fine, seed) for k in range(steps)) / steps ** 0.5
    b = sum(noise(c.p + t * (long * 1.5 * (k / 3 - 0.5)), fine * 2.6, seed + 1) for k in range(4)) / 2
    return np.clip(0.5 + 0.55 * a + 0.50 * b, 0, 1)


def trim_line(u):
    p = cap(u, np.full(np.shape(u), RIM))
    e = 0.004
    t = unit(cap(np.mod(u + e, 1), np.full(np.shape(u), RIM)) - cap(np.mod(u - e, 1), np.full(np.shape(u), RIM)))
    q = p - HEAD_C
    out = unit(np.stack([q[..., 0], q[..., 1], np.zeros_like(q[..., 0])], axis=-1))
    out = unit(out - t * np.sum(out * t, -1, keepdims=True))
    return p, out, np.cross(out, t)


def trim_roll(u, v):
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    p, out, up = trim_line(u)
    a = v * TAU  # from the top, inwards, under, out
    front = ease(np.cos(way(u)), 0.55, 0.95)
    # long, lazy waves, no lumps
    k = 1.0 + 0.045 * np.sin(u * TAU * 17 + 1.6 * np.sin(u * TAU * 3) + np.cos(a)) + 0.03 * np.sin(u * TAU * 29 + 2.0 * np.sin(a))
    o, w = 0.0150 * k, (0.0190 + 0.005 * front) * k
    return p + out * (0.0045 - o * np.sin(a))[..., None] + up * (0.007 + 0.005 * front + w * np.cos(a))[..., None]


TRIM_ROUND, TRIM_ROWS = 132, np.linspace(0, 1, 8)
trim = ruffled(trim_roll, TRIM_ROUND, TRIM_ROWS[:-1], 0.0030, 5, lambda u, v: 1 - 0.75 * bump(np.abs(way(u)), FLAP, HALF * 0.75))


def paint_trim(c):
    # Combed lamb's wool: fine strands fall over the roll in slow waves.
    e = 4e-3
    over = unit(trim_roll(c.u, c.v + e) - trim_roll(c.u, c.v - e))
    along_it = unit(trim_roll(np.mod(c.u + e, 1), c.v) - trim_roll(np.mod(c.u - e, 1), c.v))
    sway = 1.5 * c.noise(0.026, 61) + 0.7 * c.noise(0.012, 62)
    h = nap(c, over + along_it * sway[..., None], 0.0022, 0.015)
    lock = 0.5 + 0.5 * c.noise(0.016, 63)
    base = c.brushed(CREAM * 0.97, 0.02) * (0.93 + 0.13 * (h - 0.5) + 0.07 * lock)[..., None]
    base = mix(base, base * np.array([1.0, 0.87, 0.74]), 0.40 * ease(h, 0.45, 0.1) + 0.30 * ease(lock, 0.42, 0.10))
    return base, 0.00035 * h + 0.0003 * lock


# ---- the goggles
def spot(turn, r, z, lean=0.0, look=1.0):
    """A place on the cap: its middle, and right, up and out as seen from outside (lean: degrees it looks up; look: share of the turn it faces)."""
    o = float(head_oval(np.array(turn))) + (r - 1) * HEAD_R[1]
    at = np.array([-o * math.sin(turn), o * math.cos(turn), z]) + HEAD_C
    f = turn * look
    right, out = np.array([-math.cos(f), -math.sin(f), 0]), np.array([-math.sin(f), math.cos(f), 0])
    l = math.radians(lean)
    up = np.array([0, 0, 1.0]) * math.cos(l) - out * math.sin(l)
    out = np.cross(right, up)
    def put(a, b, n):
        p = at + np.multiply.outer(a, right) + np.multiply.outer(b, up) + np.multiply.outer(n, out)
        return turned(p, TILT, "x", HEAD_C)
    return put


EYE_TURN, EYE_Z = 0.290, 0.097
LEFT, RIGHT = [spot(s * EYE_TURN, 1.10, EYE_Z, 7.0, 0.62) for s in (1, -1)]  # the hero's left and right
RING = [(r * 1.08, n * 1.04) for r, n in [(0.0360, -0.030), (0.0405, -0.012), (0.0410, 0.002), (0.0425, 0.0045), (0.0465, 0.0065), (0.0478, 0.0115), (0.0455, 0.0165), (0.0405, 0.0178), (0.0368, 0.0155), (0.0355, 0.0095)]]
CUP = along(RING, [(0.0451, 0.0037)])[0]


def ring(put):
    def fn(u, v):
        t = np.asarray(u, float) * TAU
        q = spline(RING, v)
        return put(-q[..., 0] * np.sin(t), q[..., 0] * np.cos(t), q[..., 1])
    return fn


def brass(c, up, side=0.0):
    """Bright brass, drawn: light above, a warm dark band, a glint."""
    base = mix(c.fill(BRASS * np.array([0.60, 0.42, 0.34])), c.fill(BRASS), ease(up, -0.75, 0.05))
    base = mix(base, c.fill(srgb("ffe08a")), 0.8 * ease(up, 0.30, 0.75))
    return mix(base, c.fill(srgb("fffbe6")), ease(up + 0.25 * side, 0.93, 0.99))


def paint_ring(put):
    zero = put(np.zeros(1), np.zeros(1), np.zeros(1))[0]
    up = put(np.zeros(1), np.ones(1), np.zeros(1))[0] - zero
    right = put(np.ones(1), np.zeros(1), np.zeros(1))[0] - zero
    out = put(np.zeros(1), np.zeros(1), np.ones(1))[0] - zero
    def paint(c):
        nu, nr, no = c.n @ up, c.n @ right, c.n @ out
        base = brass(c, nu * 0.8 + no * 0.42 - nr * 0.30)
        q = spline(RING, c.v)
        # small rivets round the rim
        a = (np.mod(c.u * 8 + 0.5, 1) - 0.5) / 8 * TAU * 0.0455
        dot = np.hypot(a, q[..., 0] - 0.0467) + 9 * (q[..., 1] < 0.013)
        base = mix(base, base * np.array([0.55, 0.42, 0.36]), ease(dot, 0.0040, 0.0028))
        base = mix(base, c.fill(srgb("ffe9a6")), ease(dot, 0.0026, 0.0018))
        cup = c.brushed(DARK * 1.5, 0.10)
        metal = ease(c.v, CUP - 0.01, CUP + 0.005)
        return mix(cup, base, metal), 0.0006 * ease(dot, 0.0032, 0.0014) * metal
    return paint


GLASS = 0.0400


def lens(put):
    return pillow(lambda t: (GLASS * np.cos(t), GLASS * np.sin(t)), lambda a, b: put(a, b, 0.0105 + 0 * a), 0.0078, edge=1.0)


def paint_lens(c):
    a, b = c.a / GLASS, c.b / GLASS
    d = np.hypot(a, b)
    base = mix(c.fill(srgb("ffb648")), c.fill(srgb("ff7f45")), ease(b, -0.55, -0.20))
    base = mix(base, c.fill(srgb("2fc4bd")), ease(b, -0.28, 0.18))
    base = mix(base, c.fill(srgb("0d6f93")), ease(b, 0.15, 0.85))
    base = base * (1 - 0.42 * ease(d, 0.72, 1.0))[..., None]  # the rim's shade in the glass
    # light low in the glass, where it comes through
    base = mix(base, c.fill(srgb("ffe9a0")), 0.55 * ease(np.abs(d - 0.76), 0.12, 0.0) * ease(-b, 0.45, 0.85))
    white = c.fill(srgb("fbfffb"))
    s = a * 0.80 + -b * 0.60  # across the slanted light, + down right
    w = a * 0.60 + b * 0.80
    bar = ease(np.abs(s + 0.40), 0.150, 0.125) * ease(np.abs(w - 0.02), 0.62, 0.58) + ease(np.abs(s + 0.08), 0.060, 0.038) * ease(np.abs(w - 0.05), 0.68, 0.64)
    bar = bar * ease(d, 0.84, 0.80)
    base = mix(base, white, np.clip(bar, 0, 1) * (0.50 + 0.42 * ease(b, -0.5, 0.7)))
    base = mix(base, white, 0.9 * ease(np.hypot(a - 0.44, b + 0.42), 0.115, 0.085))
    base = mix(base, white, 0.8 * ease(np.hypot(a - 0.58, b + 0.22), 0.060, 0.040))
    return base, 0.0


_in = 0.0430
bridge = tube([LEFT(np.array(-_in), np.array(0.003), np.array(0.006)), (LEFT(np.array(-0.0505), np.array(0.0075), np.array(0.0105)) + RIGHT(np.array(0.0505), np.array(0.0075), np.array(0.0105))) / 2,
               RIGHT(np.array(_in), np.array(0.003), np.array(0.006))], lambda v: 0.0058 + 0.0022 * np.abs(2 * v - 1) ** 2, flat=0.8)

STRAP = [(1.050, 0.089), (1.075, 0.0745), (1.110, 0.0750), (1.120, 0.080), (1.1165, 0.096), (1.103, 0.1015), (1.070, 0.1020), (1.050, 0.092)]
_strap = revolve(STRAP, lambda t, r, z, v: (r + 0.010, z - 0.004 * ease(-np.cos(t), 0, 1)), TILT)
SMID = on_profile(STRAP, [(1.1185, 0.088)])[0]


def paint_strap(c):
    y = (c.v - SMID) * c.sv.mean()
    far = c.turn * c.su / TAU
    base = c.brushed(LEATHER_LOW * 0.80, 0.10, 0.05) * (1 + 0.25 * ease(np.abs(y), 0.010, 0.0))[..., None]
    base = mix(base, base * 0.6, ease(np.abs(y), 0.0105, 0.0125))
    thread = dashes(np.abs(y) - 0.0082, far, 0.0012, 0.0070, 0.0045)
    # holes near the buckle
    a = (c.turn - BUCKLE) * c.su / TAU
    for k in range(1, 5):
        d = np.hypot(a - 0.020 - 0.0125 * k, y)
        base = mix(base, c.fill(BRASS), ease(np.abs(d - 0.0030), 0.0012, 0.0005))
        base = mix(base, c.fill(DARK * 0.3), ease(d, 0.0028, 0.0020))
    return mix(base, c.fill(THREAD), thread * 0.9), 0.0004 * thread


BUCKLE = -1.45
at_buckle = spot(BUCKLE, 1.140, 0.0855)


def hugging(put, bend=0.175):
    return lambda a, b, n: put(a, b, n - a * a / (2 * bend))


def loop(put, wide, high, rad, k=0.55):
    """A round wire bent to a soft rectangle."""
    def fn(u, v):
        t, f = np.asarray(u, float) * TAU, np.asarray(v, float) * TAU
        path = lambda t: (wide * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** k, high * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** k)
        a, b = path(t)
        l = np.maximum(np.hypot(a / wide ** 2, b / high ** 2), 1e-9)
        na, nb = a / wide ** 2 / l, b / high ** 2 / l
        return put(a + rad * np.cos(f) * na, b + rad * np.cos(f) * nb, rad * np.sin(f))
    return fn


buckle = loop(hugging(at_buckle), 0.0155, 0.0175, 0.0030)
prong = tube([hugging(at_buckle)(np.array(a), np.array(0.0), np.array(n)) for a, n in ((-0.015, 0.0025), (0.0, 0.0035), (0.0165, 0.0035))], 0.0021)


def paint_metal(c):
    return brass(c, c.n[..., 2] * 0.75 + 0.35 + 0.1 * np.abs(c.n[..., 0])), 0


# ---- the strap ends at the flaps
def tab_parts(side):
    put = spot(side * FLAP, 1.0, 0.0)
    base = 0.170
    line = np.array([(-0.052, 0.1925 - base), (-0.085, 0.202 - base), (-0.108, 0.2165 - base), (-0.135, 0.2155 - base), (-0.166, 0.2015 - base)])  # height, out
    mid, long, wide = 0.0, 0.118, 0.0115

    def place(a, b):
        q = spline(line, np.clip(0.5 - b / long, 0, 1))
        return put(a, q[..., 0], q[..., 1] - a * a / 0.36)

    def edge(t):
        k = 0.45
        c, s = np.cos(t), np.sin(t)
        return wide * np.sign(c) * np.abs(c) ** k, long / 2 * np.sign(s) * np.abs(s) ** (k * 0.8)
    strap = pillow(edge, place, 0.0030, edge=0.12)
    n = 0.0085
    knob = pillow(lambda t: (n * np.cos(t), n * np.sin(t)), lambda a, b: place(a, b - long / 2 + 0.0165) + 0.0028 * _out(put), 0.0042, edge=0.6)

    def paint(c):
        base = c.brushed(LEATHER_LOW * 0.95, 0.10, 0.04)
        far = np.minimum(wide - np.abs(c.a), long / 2 - np.abs(c.b))
        thread = dashes(far - 0.0032, c.b, 0.0011, 0.0062, 0.0042) * (c.v > 0.5) * (np.abs(c.b) < long / 2 - 0.004)
        base = mix(base, base * 0.6, ease(far, 0.0016, 0.0))
        return mix(base, c.fill(THREAD), thread * 0.9), 0.0004 * thread

    def paint_knob(c):
        a, b = c.a / n, c.b / n
        d = np.hypot(a, b)
        base = brass(c, 0.55 * b - 0.3 * a + 0.30)
        base = mix(base, base * np.array([0.6, 0.45, 0.36]), ease(np.abs(d - 0.68), 0.16, 0.05))
        base = mix(base, c.fill(srgb("fffbe6")), ease(np.hypot(a + 0.22, b - 0.26), 0.24, 0.14))
        return base, 0
    return strap, paint, knob, paint_knob


def _out(put):
    return unit(put(np.array(0.0), np.array(0.0), np.array(1.0)) - put(np.array(0.0), np.array(0.0), np.array(0.0)))


def make():
    marks = on_profile(CAP, [(0.55, 0.143), (0.90, 0.098)])
    low = on_profile(CAP, [(1.02, 0.055)])[0]
    rows = [0, *marks, *np.linspace(low, IN, 5), RIM, *np.linspace(OUT, WALL, 5), *np.linspace(WALL, 1, 10)[1:]]
    parts = [
        Part("cap", cap, 58, 0, (0, 0.42, 1, 1), paint_cap, grid_v=rows, even=0.2, ao=0.75),
        Part("trim", trim, TRIM_ROUND, 7, (0, 0.30, 1, 0.42), paint_trim, ao=0.45, even=0.3),
        Part("strap", _strap, 48, 0, (0, 0.24, 1, 0.30), paint_strap, grid_v=[0.12, 0.34, SMID - 0.09, SMID + 0.09, 0.72, 0.88], ao=0.6),
        Part("bridge", bridge, 10, 6, (0.80, 0.0, 0.90, 0.06), lambda c: paint_metal(c), ao=0.5, still="glasses"),
        Part("buckle", buckle, 20, 5, (0.52, 0.0, 0.72, 0.06), paint_metal, ao=0.4, still=True),
        Part("prong", prong, 6, 3, (0.73, 0.0, 0.79, 0.06), paint_metal, ao=0.4, still=True),
    ]
    for i, put in enumerate((LEFT, RIGHT)):
        parts.append(Part("ring%d" % i, ring(put), 26, 0, (0.52, 0.06 + 0.09 * i, 1, 0.15 + 0.09 * i), paint_ring(put),
                          grid_v=[along(RING, [RING[k]])[0] for k in range(1, len(RING))], ao=0.5, still="glasses"))
        parts.append(Part("lens%d" % i, lens(put), 28, 0, (0.25 * i, 0.0, 0.25 * i + 0.25, 0.115), paint_lens, grid_v=[0.5, 0.58, 0.7, 0.85, 1], ao=0.25, top=0.0, still="glasses"))
        strap, paint, knob, paint_knob = tab_parts(1 if i == 0 else -1)
        parts.append(Part("tab%d" % i, strap, 24, 0, (0.25 * i, 0.12, 0.25 * i + 0.25, 0.235), paint, grid_v=[0, 0.3, 0.46, 0.5, 0.54, 0.7, 1], ao=0.5, still=True))
        parts.append(Part("knob%d" % i, knob, 14, 0, (0.90 + 0.05 * i, 0.0, 0.95 + 0.05 * i, 0.06), paint_knob, grid_v=[0.4, 0.5, 0.6, 0.75, 1], ao=0.4, still=True))
    build("sky-goggles", parts, fit=Fit(TILT, 0.012, 0.217, to=0.168, side=0.90, front=0.925, back=0.93, hug=1.0))
