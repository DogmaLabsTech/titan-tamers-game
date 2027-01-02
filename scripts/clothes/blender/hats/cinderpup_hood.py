"""The Cinderpup hood: a plush cap of the game's own fire puppy, asleep: folded ears with golden insides, a sleepy face on
the front, a tuft of layered flames on top, and two plaited yarn cords with pompoms."""
from hat_kit import *

FUR, FUR_LOW, FUR_DEEP, EAR, INNER, CREAM = map(srgb, ("e4601a", "ec7422", "cf4a18", "bd3018", "ffc05e", "ffe2b2"))
BROWN, NOSE, BLUSH, RED, FLAME, YELLOW, LINING = map(srgb, ("4a1f16", "3b1a17", "f2603c", "e2481c", "ff9a22", "ffbc3a", "b5532c"))
COLOURS = {  # its other colours (build_hats.py): this one becomes that one
    "ash": "e4601a>6f6a78 ec7422>817b88 cf4a18>545060 b5532c>4a4552 ffe2b2>f2e8dc ee7c2c>8c8692",
    "blue-flame": "e4601a>2f74c8 ec7422>4289d6 cf4a18>2359a8 bd3018>1c4596 ffc05e>9fdcf2 ffe2b2>f0f6f4 f2603c>5fa6e6 e2481c>2560c0 ff9a22>49b6e6 ffbc3a>9fe6f0 b5532c>2a4f86 e84a18>2a78d8 ff9420>46b0ea ffc24c>92e0f2 ffdf9c>dff8f6 ffe684>d2f6f2 ffbe62>a8dcf0 ee7c2c>4a90d8",
    "berry": "e4601a>d2568c ec7422>e0709e cf4a18>b03f76 bd3018>8f2c64 ffc05e>ffc4cc ffe2b2>fff0ea f2603c>ff8fa8 e2481c>b8326e ff9a22>f27fa4 ffbc3a>ffc2b8 b5532c>8c3c62 e84a18>c43c78 ff9420>f284a6 ffc24c>ffc0c0 ffdf9c>ffe8e0 ffe684>ffdcd2 ffbe62>ffc8cc ee7c2c>e47aa4",
}
TILT = 9.0

# ---------------------------------------------------------------- the cap

BODY = [(0.0, 0.158), (0.55, 0.147), (0.90, 0.098), (1.01, 0.040), (1.035, 0.020), (1.07, 0.013), (1.095, 0.020), (1.108, 0.040),
        (1.110, 0.085), (1.050, 0.136), (0.87, 0.180), (0.57, 0.210), (0.26, 0.223), (0.0, 0.226)]
M_IN, M_RIM, M_OUT = on_profile(BODY, [(1.01, 0.040), (1.07, 0.013), (1.108, 0.040)])


def puppy(turn, r, z, v):
    out = ease(v, M_RIM, M_OUT + 0.1)
    # A little broader over the ears, as the puppy's round head.
    side = np.abs(np.sin(turn)) ** 2
    # The seam from the brows over the top to the nape draws the plush in a little.
    seam = out * np.exp(-(r * np.sin(turn) / 0.13) ** 2) * np.maximum(ease(z, 0.165, 0.20), ease(-np.cos(turn), 0.0, 0.5) * ease(z, 0.03, 0.07))
    return r * (1 + 0.018 * side * out * bump(z, 0.09, 0.10)) - 0.016 * seam * ease(r, 0.15, 0.5), z - 0.0035 * seam * ease(r, 0.7, 0.2)


body = revolve(BODY, puppy, TILT)


def lying(c, way):
    """`way` (a direction, or one for every pixel) laid along the surface, with a soft wander."""
    t = unit(way - c.n * np.sum(way * c.n, axis=-1, keepdims=True))
    w = 0.55 * c.noise(0.045, 71) + 0.25 * c.noise(0.018, 72)
    return unit(t + np.cross(c.n, t) * w[..., None])


def nap(c, way, fine=0.0030, long=0.018, seed=3):
    """Short brushed strokes lying along `way`: 0..1 (noise drawn out along the pile)."""
    t = lying(c, way)
    steps = int(np.ceil(long / fine))
    a = sum(noise(c.p + t * (long * ((k + 0.5) / steps - 0.5)), fine, seed) for k in range(steps)) / steps ** 0.5
    b = sum(noise(c.p + t * (long * 1.5 * (k / 3 - 0.5)), fine * 2.6, seed + 1) for k in range(4)) / 2
    return np.clip(0.5 + 0.62 * a + 0.42 * b, 0, 1)


DOWN = np.array([0.0, 0.0, -1.0])


def plush(c, base, seed=3, much=1.0, way=DOWN, h=None):
    """Brushed plush: light tips and warm shade between the strokes."""
    h = nap(c, np.broadcast_to(way, c.p.shape), seed=seed) if h is None else h
    base = base * (1 + much * 0.24 * (h - 0.5))[..., None]
    base = mix(base, base * np.array([0.96, 0.80, 0.74]), ease(h, 0.48, 0.12) * 0.55 * much)
    return base, 0.00030 * h * much


def on_front(a, b, off=0.0015, up=0.094):
    """A spot on the cap's front: a metres to the viewer's right, b up from `up`."""
    turn = np.asarray(a) / 0.192
    v = np.interp(up + np.asarray(b), HEIGHTS, SPOTS)
    p = body(turn / TAU + 0.5, v)
    n, _, _ = facing(body, turn / TAU + 0.5, v)
    return p + n * off


SPOTS = np.linspace(M_OUT - 0.01, 0.95, 90)
HEIGHTS = body(np.full(90, 0.5), SPOTS)[:, 2] - HEAD_C[2]


def arc(a, b, mid, wide, sag, thick):
    """A closed eye: a curve hanging between two ends, thicker in the middle. Above 0 inside."""
    x = (a - mid[0]) / wide
    y = mid[1] - sag * (1 - np.clip(np.abs(x), 0, 1) ** 2.2)
    slope = sag * 2.2 * np.clip(np.abs(x), 0, 1) ** 1.2 / wide
    off = np.abs(b - y) / np.sqrt(1 + slope ** 2)
    end = np.hypot(np.maximum(np.abs(x) - 1, 0) * wide, b - y)
    return thick * (1 - 0.35 * np.clip(np.abs(x), 0, 1) ** 2) - np.where(np.abs(x) <= 1, off, end)


def tongues(c):
    """Fire climbing into the coat from the rim, round the sides and the back: metres inside its edge (+) or outside (-)."""
    up = (c.v - M_OUT) * c.sv.mean()
    x = np.abs(c.turn) / TAU * 13 + 0.5
    k = np.floor(x)
    high = np.array([0.050, 0.074, 0.058, 0.082])[(k % 4).astype(int)] * ease(np.abs(c.turn), 1.15, 1.7) + 0.0005
    t = np.clip(up / high, 0, 1)
    middle = 0.5 + 0.34 * np.sin(t * 2.4) * t - 0.10 * np.sin(t * 4.5)
    wide = 0.56 * (1 - t) ** 0.75 * (1 + 0.35 * t)
    return np.where(up < high, (wide - np.abs(x - k - middle)) * 0.062, -1.0), t


def paint_body(c):
    v = c.v
    nose_at = on_front(np.array([0.0]), np.array([0.0]), 0.0, 0.10)[0]
    h0 = nap(c, c.p - nose_at + 0.25 * DOWN)  # the coat lies back from the nose
    base = mix(c.brushed(FUR_LOW, 0.035, 0.12), c.brushed(FUR, 0.035, 0.12), ease(v, M_OUT, M_OUT + 0.22))
    back = ease(-np.cos(c.turn), -0.1, 0.9)
    base = mix(base, c.brushed(mix(FUR, FUR_DEEP, 0.4), 0.035, 0.12), back * ease(v, M_OUT, M_OUT + 0.2) * 0.8)
    fire, high = tongues(c)
    fire = fire + 0.0034 * (h0 - 0.5)  # the patches' edges are fur too
    lit = mix(c.fill(mix(YELLOW, CREAM, 0.45)), c.fill(mix(FLAME, YELLOW, 0.45)), ease(high, 0.0, 0.9))
    base = mix(base, base * np.array([0.86, 0.66, 0.6]), ease(fire, -0.0045, -0.0005) * 0.7)
    base = mix(base, lit, ease(fire, -0.0008, 0.0008))
    top = np.maximum(ease(-np.cos(c.turn), 0.0, 0.2), ease(v, *np.interp((0.165, 0.180), HEIGHTS, SPOTS))) * ease(v, M_OUT, M_OUT + 0.02)
    seam = np.exp(-(c.p[..., 0] / 0.0024) ** 2) * top
    dip = np.exp(-(c.p[..., 0] / 0.011) ** 2) * top
    base, h = plush(c, base, h=h0)
    base = mix(base, base * np.array([0.78, 0.58, 0.55]), 0.40 * dip + 0.55 * seam)
    h = h - 0.0010 * seam + 0.0003 * ease(fire, -0.0012, 0.0012)
    # The sleeping eyes, stitched on the fur, with a blush under them.
    a = c.turn * 0.192
    b = np.where(v > M_OUT, c.p[..., 2], -9) - on_front(np.array([0.0]), np.array([0.0]), 0.0, EYES_UP)[0, 2]
    b = b + (np.cos(c.turn) - 1) * -0.034  # the tilt lowers the sides
    near = np.abs(c.turn) < 1.0
    line = np.full_like(a, -1.0)
    for s in (-1, 1):
        cheek = np.exp(-(((a - s * 0.080) / 0.018) ** 2 + ((b + 0.024) / 0.0115) ** 2)) * near
        base = mix(base, c.fill(BLUSH), cheek * 0.75)
        line = np.maximum(line, arc(a, b, (s * 0.058, 0.006), 0.0225, 0.0150, 0.0044))
        for k, (dx, dy) in enumerate(((0.0085, 0.0008), (0.0060, 0.0070))):
            p0 = np.array([s * (0.058 + 0.0205 - 0.0065 * k), 0.0020 - 0.0062 * k])
            way = np.array([s * dx, -dy])
            t = np.clip(((a - p0[0]) * way[0] + (b - p0[1]) * way[1]) / (way @ way), 0, 1)
            line = np.maximum(line, 0.0023 - np.hypot(a - p0[0] - t * way[0], b - p0[1] - t * way[1]))
    on = ease(line, -0.0005, 0.0005) * near
    base = mix(base, c.brushed(BROWN, 0.08), on)
    h = h + 0.0006 * ease(line, -0.001, 0.001) * near
    inside = v < M_IN + 0.02
    lining = c.brushed(LINING, 0.05)
    return np.where(inside[..., None], lining, base), np.where(inside, 0, h)


# The rolled rim: cream-gold fleece.
RIM = [(1.02, 0.046), (1.02, 0.018), (1.06, 0.001), (1.12, -0.002), (1.168, 0.014), (1.170, 0.036), (1.135, 0.052), (1.07, 0.054)]
RIM_ROWS, RIM_ROUND = [0, .14, .26, .38, .50, .62, .74, .87, 1], 76
rim = ruffled(revolve(RIM, lambda turn, r, z, v: (r * (1 + 0.006 * np.sin(9 * turn + 1) * bump(v, 0.6, 0.4)), z), TILT), RIM_ROUND, RIM_ROWS, 0.0036, 4,
              lambda u, v: bump(v, 0.55, 0.52))


def paint_rim(c):
    # Longer pile than the coat's: soft locks, falling a little to every side.
    curl = np.stack([c.noise(0.030, 81), c.noise(0.030, 82), 0 * c.u - 1.0], axis=-1)
    h = nap(c, curl, 0.0026, 0.012, 11)
    lock = 0.5 + 0.5 * noise(c.p * (1, 1, 0.6), 0.013, 84)
    base = c.brushed(CREAM, 0.02) * (0.95 + 0.08 * lock)[..., None]
    base, h = plush(c, base, much=0.55, h=h)
    return mix(base, base * np.array([1.0, 0.88, 0.76]), ease(lock, 0.42, 0.10) * 0.35), h * 1.4 + 0.0003 * lock


# ---------------------------------------------------------------- the sleepy face

FACE_W, FACE_H, FACE_UP, EYES_UP = 0.055, 0.037, 0.084, 0.122


def face_flat(u, v):
    """The muzzle's own flat places (laid out in rows and columns, so what is stitched on it stays clean)."""
    x = np.sin((np.asarray(u, float) - 0.5) * math.pi)
    y = np.sin((np.asarray(v, float) - 0.5) * math.pi)
    half = np.sqrt(np.clip(1 - np.abs(x) ** 2.3, 0, 1))
    return FACE_W * x, FACE_H * y * half, x, y


def face(u, v):
    a, b, x, y = face_flat(u, v)
    full = np.sqrt(np.clip((1 - np.abs(x) ** 2.3) * (1 - y ** 2), 0, 1))
    cheeks = 1 + 0.28 * np.exp(-((np.abs(x) - 0.42) / 0.30) ** 2 - ((y + 0.15) / 0.6) ** 2)
    n = facing(body, a / 0.192 / TAU + 0.5, np.interp(FACE_UP + b, HEIGHTS, SPOTS))[0]
    return on_front(a, b, 0.0, FACE_UP) + n * (0.0135 * np.power(full, 0.8) * cheeks - 0.003)[..., None]


def paint_face(c):
    a, b, x, y = face_flat(c.u, c.v)
    base = mix(c.brushed(CREAM, 0.05), c.brushed(INNER, 0.05), ease(b, 0.0, 0.035) * 0.8)
    base, h = plush(c, base, 21, 0.6)
    line = np.full_like(a, -1.0)
    for s in (-1, 1):
        line = np.maximum(line, arc(a, b, (s * 0.0135, -0.0060), 0.0135, 0.0115, 0.0031))
        for dx, dy in ((0.031, -0.003), (0.038, 0.004), (0.037, -0.008)):  # freckles
            line = np.maximum(line, 0.0017 - np.hypot(a - s * dx, b - dy))
    line = np.maximum(line, 0.0022 - np.hypot(a, np.maximum(np.maximum(-0.0075 - b, b - 0.006), 0)))
    base = mix(base, c.brushed(BROWN, 0.08), ease(line, -0.0005, 0.0005))
    return base, h + 0.0006 * ease(line, -0.001, 0.001)


NOSE_AT = 0.014


def nose_edge(t):
    c, s = np.cos(t), np.sin(t)
    return 0.0180 * c * (1 + 0.16 * s), 0.0118 * s - 0.0020 * np.abs(c)


nose = pillow(nose_edge, lambda a, b: on_front(a, b + NOSE_AT, 0.0105, FACE_UP), 0.0090, edge=1.0)


def paint_nose(c):
    base = c.brushed(NOSE, 0.05)
    shine = np.exp(-(((c.a + 0.003) / 0.0052) ** 2 + ((c.b - 0.0038) / 0.0022) ** 2))
    return mix(base, c.fill(srgb("e6a58c")), shine * 0.8), 0


def brow(s):
    def place(a, b):
        return on_front(a + s * 0.050, b + 0.036, 0.0005, EYES_UP)
    def edge(t):
        x, y = 0.0145 * np.cos(t), 0.0090 * np.sin(t)
        lean = -s * 0.30
        return x * math.cos(lean) - y * math.sin(lean), x * math.sin(lean) + y * math.cos(lean)
    return pillow(edge, place, 0.0055, edge=0.8)


# ---------------------------------------------------------------- the ears

# The ear's middle line (outwards from its root, up) and its half widths: up a little, softly over, and down beside the head.
EAR_LINE = np.array([(-0.020, -0.030), (-0.002, 0.012), (0.018, 0.044), (0.046, 0.062), (0.075, 0.056), (0.094, 0.028), (0.102, -0.010), (0.105, -0.046), (0.102, -0.078)])
EAR_WIDE = np.array([0.034, 0.041, 0.047, 0.051, 0.054, 0.056, 0.057, 0.055, 0.048])
EAR_ROOT, EAR_WAY = np.array([0.104, -0.012, 0.160]), math.radians(33)  # which way it falls: from straight out towards the front


def ear(s):
    """One surface: a flat ring drawn along the ear's line, thick and round-edged, a little cupped. u under 0.5 is the inside."""
    away = np.array([s * math.cos(EAR_WAY), math.sin(EAR_WAY), 0.0])
    across = np.array([math.sin(EAR_WAY), -s * math.cos(EAR_WAY), 0.0])
    pts = np.column_stack([EAR_ROOT * (s, 1, 1) + EAR_LINE[:, :1] * away + EAR_LINE[:, 1:] * (0, 0, 1), EAR_WIDE])

    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        q = spline(pts, np.clip(v, 0, 1)); e = 8e-3
        way = unit(spline(pts, np.clip(v + e, 0, 1))[..., :3] - spline(pts, np.clip(v - e, 0, 1))[..., :3])
        mid, wide = q[..., :3], q[..., 3]
        x_way = np.broadcast_to(across, way.shape)
        out = np.cross(x_way, way)
        a = -u * TAU
        tip = np.sqrt(np.clip(1 - ((v - 0.74) / 0.26).clip(0, 1) ** 2, 0, 1))
        x, sa = np.cos(a), np.sin(a)
        thick = 0.0125 * np.sqrt(tip)
        cup = -0.012 * x ** 2 * (wide / 0.05) * tip
        lean = 0.004 * x * ease(v, 0.45, 1.0)  # the front edge hangs a little lower and further out
        p = mid + x_way * (x * wide * tip)[..., None] + out * (sa * thick + cup)[..., None] + np.array([0, 0, 1.0]) * (lean * 0.8)[..., None]
        return turned(p + HEAD_C, TILT, "x", HEAD_C)
    return fn


LICKS = [(-0.62, 0.72, 0.34, 0.16), (0.02, 1.0, 0.36, -0.18), (0.62, 0.66, 0.34, 0.14)]  # where, how high, half as wide, which way it leans


def licks(x, up, grow=0.0):
    """Tongues of flame standing on the ear's end: inside (+) or outside (-). up: 0 where they start, 1 as high as they get."""
    far = grow - up * 0.6 + 0.02
    for where, high, wide, lean in LICKS:
        t = np.clip(up / (high + grow), 0, 1)
        far = np.maximum(far, np.where(up < high + grow, wide * (1 - t) ** 0.8 * (1 + 0.5 * t) - np.abs(x - where - lean * np.sin(t * 3.0)), -1))
    return far


def paint_ear(c):
    inside = c.u < 0.5
    h0 = nap(c, c.part.fn(c.u, np.clip(c.v + 0.02, 0, 1)) - c.part.fn(c.u, np.clip(c.v - 0.02, 0, 1)), seed=31, fine=0.0024, long=0.012)
    side = np.cos(c.u * TAU)
    base = mix(c.brushed(mix(FUR, EAR, 0.55), 0.03), c.brushed(EAR, 0.03), ease(c.v, 0.10, 0.48))
    fuzz = 0.07 * (h0 - 0.5)
    up = (0.84 - c.v) / 0.27
    base = mix(base, c.fill(srgb("e84a18")), ease(licks(side, up - 0.16) + fuzz, -0.10, 0.10))
    base = mix(base, c.fill(srgb("ff9420")), ease(licks(side, up) + fuzz, -0.04, 0.04))
    base = mix(base, c.fill(srgb("ffc24c")), ease(licks(side, up + 0.30) + fuzz, -0.05, 0.05))
    base = mix(base, c.fill(srgb("ffdf9c")), ease(c.v, 0.90, 1.0) * 0.6)
    x = np.abs(side)
    pad = ease(x + 0.4 * fuzz, 0.82, 0.74) * inside * ease(c.v, 0.80, 0.66)
    pale = mix(c.brushed(INNER, 0.03), c.brushed(CREAM, 0.03), ease(x, 0.7, 0.1) * 0.7)
    base = mix(base, base * np.array([0.8, 0.6, 0.6]), bump(x, 0.80, 0.10) * inside * ease(c.v, 0.80, 0.66) * 0.7)
    base = mix(base, pale, pad)
    base, h = plush(c, base, much=0.7, h=h0)
    return base, h - 0.0005 * bump(x, 0.79, 0.09) * inside * ease(c.v, 0.80, 0.66)


# ---------------------------------------------------------------- the flames

TOP = body(np.array([0.5]), np.array([1.0]))[0]


def flame(root, line, wide, deep, turn_to):
    """A plush lick of fire: a fat drop along a bent line, flattened a little, facing turn_to degrees round."""
    pts = np.column_stack([np.asarray(line, float), wide])
    a0 = math.radians(turn_to)
    across = np.array([math.cos(a0), math.sin(a0), 0.0])

    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        q = spline(pts, v); e = 2e-3
        way = unit(spline(pts, np.clip(v + e, 0, 1))[..., :3] - spline(pts, np.clip(v - e, 0, 1))[..., :3])
        x = unit(across - way * np.sum(across * way, -1, keepdims=True))
        y = np.cross(way, x)
        a = u * TAU
        r = q[..., 3] * np.sqrt(np.clip(1 - ((v - 0.88) / 0.12).clip(0, 1) ** 2, 0, 1))
        return root + q[..., :3] + x * (r * np.cos(a))[..., None] + y * (r * deep * np.sin(a))[..., None]
    return fn


ROOT = TOP + np.array([0, -0.006, -0.016])
FLAMES = [
    # name, line, half widths, how deep against wide, facing, colours (low, high)
    ("mid", [(0, -0.004, 0), (0.004, -0.006, 0.034), (-0.005, -0.006, 0.060), (0.000, -0.009, 0.082), (0.013, -0.012, 0.102)], [0.028, 0.041, 0.034, 0.020, 0.003], 0.95, 0, (RED, FLAME)),
    ("left", [(-0.014, 0, 0), (-0.036, 0, 0.026), (-0.046, -0.002, 0.050), (-0.040, -0.004, 0.076)], [0.022, 0.027, 0.020, 0.003], 0.9, 0, (RED, FLAME)),
    ("right", [(0.016, 0, 0), (0.038, 0, 0.022), (0.052, 0, 0.042), (0.058, -0.004, 0.064)], [0.022, 0.026, 0.019, 0.003], 0.9, 0, (RED, FLAME)),
    ("glow", [(0, 0.020, 0.0), (0.003, 0.031, 0.026), (-0.004, 0.030, 0.050), (0.004, 0.020, 0.076)], [0.020, 0.025, 0.019, 0.003], 0.75, 0, (YELLOW, srgb("ffe684"))),
    ("back", [(0, -0.024, 0.0), (0.003, -0.041, 0.026), (-0.004, -0.044, 0.050), (0.004, -0.036, 0.076)], [0.020, 0.025, 0.019, 0.003], 0.75, 0, (FLAME, YELLOW)),
]


def paint_flame(low, high):
    def paint(c):
        up = ease(c.v + 0.06 * c.noise(0.02), 0.28, 0.95)
        base = mix(c.brushed(low, 0.06), c.brushed(high, 0.05), up)
        base, h = plush(c, base, much=0.4, h=nap(c, c.fill(-DOWN), 0.0022, 0.010, 41))
        return base, h
    return paint


# ---------------------------------------------------------------- plaited cords and pompoms


BALL = 0.031


def cord_line(s):
    return [(s * 0.187, -0.004, 1.524), (s * 0.192, 0.000, 1.500), (s * 0.199, 0.008, 1.476), (s * 0.198, 0.018, 1.454), (s * 0.194, 0.024, 1.436)]


def cord(s):
    return tube(cord_line(s), lambda v: 0.0100 - 0.0014 * v, flat=0.75, up=(s, 0, 0))


STRANDS = np.array([CREAM, srgb("ffbe62"), srgb("ee7c2c")])


def paint_cord(c):
    """Three strands of yarn, plaited: they come in from the left and the right by turns."""
    x = np.cos(c.u * TAU)
    far = c.v * 0.112 / 0.0165
    base, h = c.fill(CREAM), np.zeros_like(x)
    best = np.full_like(x, -9.0)
    for s in (-1, 1):
        y = far + (0.5 if s > 0 else 0.0) - 1.05 * np.abs(x) - 0.12
        k = np.floor(y)
        t = y - k - 0.5
        over = 1 - (2 * t) ** 2 - 1.2 * np.maximum(0.12 * np.cos(TAU * t) - x * s, 0) / 0.5  # high in a strand's middle, falling where it dips under
        which = np.mod(2 * k + (1 if s > 0 else 0), 3).astype(int)
        ply = 0.5 + 0.5 * np.cos((t * 3.0 + np.abs(x) * 1.1) * TAU)
        won = over > best
        col = STRANDS[which] * (0.66 + 0.34 * ease(over, 0.0, 0.75) + 0.08 * (ply - 0.5))[..., None]
        base, h, best = np.where(won[..., None], col, base), np.where(won, np.clip(over, 0, 1), h), np.maximum(best, over)
    base = mix(base, base * np.array([0.86, 0.62, 0.56]), ease(h, 0.35, 0.0) * 0.8)
    return base, 0.0007 * h


def ball_way(u, v):
    a, b = (np.asarray(u) - 0.5) * TAU, (np.asarray(v) - 0.5) * math.pi
    return np.stack([-np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)], axis=-1)


BALL_ROWS, BALL_ROUND = np.linspace(0, 1, 13), 20


def ball(s):
    mid = np.array([s * 0.193, 0.026, 1.440 - BALL * 0.86])
    return ruffled(lambda u, v: mid + ball_way(u, v) * BALL * np.array([1, 1, 0.95]), BALL_ROUND, BALL_ROWS, 0.0036, 6 + s, lambda u, v: np.sin(v * math.pi) ** 0.5, 0.55)


def paint_ball(c):
    """Cream yarn, clipped short: ends lying every way, warm between the tufts."""
    curl = np.stack([c.noise(0.0085, 91), c.noise(0.0085, 92), c.noise(0.0085, 93)], axis=-1) + 0.15 * DOWN
    h = nap(c, curl, 0.0017, 0.0075, 90)
    tuft = 0.5 + 0.5 * c.noise(0.0095, 94)
    high = ball_way(c.u, c.v)[..., 2]
    base = mix(c.fill(mix(CREAM, INNER, 0.55)), c.fill(CREAM), ease(high + 0.5 * (tuft - 0.5), -0.9, 0.2))
    base, h = plush(c, base, much=0.7, h=h)
    base = mix(base, base * np.array([1.0, 0.82, 0.62]), ease(tuft, 0.48, 0.16) * 0.6)
    return base, h * 1.2 + 0.0005 * tuft


def make():
    parts = [
        Part("body", body, 48, 0, (0, 0.52, 1, 1), paint_body, grid_v=[0, M_IN * 0.5, M_IN, M_RIM, *np.linspace(M_OUT, 1, 14)]),
        Part("rim", rim, RIM_ROUND, 0, (0, 0.40, 1, 0.52), paint_rim, grid_v=RIM_ROWS),
        Part("face", face, 20, 12, (0, 0.18, 0.40, 0.40), paint_face, ao=0.5),
        Part("nose", nose, 20, 0, (0.40, 0.34, 0.48, 0.40), paint_nose, grid_v=[0.44, 0.5, 0.6, 0.75, 1], ao=0.4),
    ]
    for k, s in enumerate((1, -1)):
        x = 0.40 + 0.30 * k
        parts += [
            Part("ear", ear(s), 20, 0, (x, 0.18, x + 0.30, 0.34), paint_ear, grid_v=np.concatenate([[0, 0.1], np.linspace(0.17, 0.80, 12), [0.86, 0.91, 0.95, 0.98, 1]]), even=0.2, ao=0.6),
            Part("brow", brow(s), 18, 0, (0.48 + 0.08 * k, 0.34, 0.56 + 0.08 * k, 0.40), lambda c: plush(c, c.brushed(INNER, 0.04), 51, 0.5), grid_v=[0.44, 0.5, 0.6, 0.75, 1], ao=0.4),
            Part("cord", cord(s), 8, 9, (0.64 + 0.18 * k, 0.34, 0.82 + 0.18 * k, 0.40), paint_cord, ao=0.6),
            Part("ball", ball(s), BALL_ROUND, 0, (0.16 * k, 0, 0.16 * k + 0.16, 0.18), paint_ball, ao=0.35, grid_v=BALL_ROWS),
        ]
    for k, (name, line, wide, deep, facing_to, (low, high)) in enumerate(FLAMES):
        x = 0.32 + 0.136 * k
        parts.append(Part(name, flame(ROOT, line, wide, deep, facing_to), 14, 0, (x, 0, x + 0.136, 0.18), paint_flame(low, high), grid_v=[0.10, 0.24, 0.38, 0.52, 0.65, 0.77, 0.88, 0.96, 1], ao=0.5, even=0.2))
    build("cinderpup-hood", parts, fit=Fit(TILT, 0.010, 0.200, to=0.170, side=0.90, front=0.92, back=0.93, hug=0.6))
