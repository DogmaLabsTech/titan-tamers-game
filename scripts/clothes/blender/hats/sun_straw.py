"""The sun straw: a wide straw hat plaited in rings, with a braided edge and a dotted sea-blue band tied in a bow at one side."""
from hat_kit import *

GOLD, HONEY, PALE, DEEP, EDGING, SEA, WHITE = map(srgb, ("efc05a", "dc9f3f", "f9dc8e", "8f5a26", "bb7a30", "2389b8", "fdf8ea"))
COLOURS = {  # its other colours (build_hats.py): this one becomes that one
    "meadow": "2389b8>3a9c5c 0f557c>1f5f38",
    "lavender": "2389b8>8a64c0 0f557c>4f3280",
    "toasted": "efc05a>c48a4c dc9f3f>a56c34 f9dc8e>e0b27a 8f5a26>5a3518 bb7a30>7c4a22 c9b45c>a88c4c fff0b8>f0cfa0 2389b8>f0b23c 0f557c>a8691c 965820>5f3718 e8b25c>b98448 6b3f1c>46280f",
}
TILT = 7.0
CROWN = [(0.0, 0.162), (0.55, 0.152), (0.88, 0.108), (1.00, 0.050), (1.035, 0.026), (1.058, 0.017), (1.082, 0.024), (1.092, 0.050), (1.068, 0.095),
         (0.985, 0.137), (0.80, 0.172), (0.46, 0.197), (0.14, 0.2045), (0.0, 0.205)]
RIM = on_profile(CROWN, [(1.058, 0.017)])[0]
BRIM = [(1.045, 0.036), (1.062, 0.025), (1.13, 0.013), (1.30, 0.002), (1.50, -0.003), (1.625, 0.002), (1.640, 0.007), (1.625, 0.011), (1.50, 0.006), (1.30, 0.011), (1.15, 0.022),
        (1.092, 0.034), (1.060, 0.050)]
LIP = 1.640
EDGE = on_profile(BRIM, [(LIP, 0.007)])[0]
RING = 0.0255  # how wide a plait is
STRAND = 0.0205  # how far apart its strands are


def round_off(a):
    return np.mod(a + math.pi, TAU) - math.pi


def breathe(turn, r, z, v):
    # Hand made: not quite round, the top a little sunk to one side.
    out = ease(v, RIM + 0.02, RIM + 0.15)
    r = r * (1 + 0.010 * out * np.sin(2 * turn + 0.5) + 0.007 * out * np.sin(3 * turn + 2.0))
    return r, z + out * ease(z, 0.13, 0.21) * 0.005 * np.cos(turn - 1.0) * r


crown = revolve(CROWN, breathe, TILT)


def wavy(turn, r, z, v=None):
    e = np.clip((r - 1.09) / (LIP - 1.09), 0, 1.05)
    wave = 0.0125 * np.sin(2 * turn + 2.5) + 0.0110 * np.sin(3 * turn - 0.6) + 0.0040 * np.sin(5 * turn + 1.4)
    front = ease(np.cos(turn), 0.25, 1.0)
    curl = 0.016 * e ** 4 * (1 + 0.35 * np.sin(3 * turn + 1.0)) * (1 - 0.7 * front)
    wave = wave * (1 - 0.5 * front) - 0.030 * front  # in front it dips, so the band shows
    droop = -0.014 * ease(np.abs(np.sin(turn)), 0.4, 1.0) * e  # the sides hang a little
    return r + e * 0.030 * np.sin(3 * turn + 0.4), z + e ** 1.5 * wave + curl + droop


brim = revolve(BRIM, wavy, TILT)


def hashed(*k):
    """A number 0..1 for every strand."""
    h = np.zeros_like(np.asarray(k[0], float))
    for q, m in zip(k, (12.9898, 78.233, 37.719)):
        h = h + np.asarray(q, float) * m
    return np.mod(np.sin(h) * 43758.5453, 1.0)


def plait(c, far, about, first=0.0, seed=0):
    """Rings of plaited straw. far: metres along the profile; about(ring's middle in metres) -> metres round there.
    Every ring is a flat braid: strands lean in from both edges and pass over and under in its middle. (colour, height)."""
    y = (far - first) / RING
    ring = np.floor(y)
    fy = y - ring
    count = np.maximum(np.round(about(first + (ring + 0.5) * RING) / STRAND), 7)
    x = c.u * count + hashed(ring, 0 * ring, 0 * ring + seed)
    half = (fy > 0.5).astype(float)
    t = np.where(half > 0, (fy - 0.5) * 2, 1 - fy * 2)  # 0 in the braid's middle, 1 at its edge
    s = x + 0.95 * t - 0.5 * half
    k = np.mod(np.floor(s), count)
    q = np.mod(s, 1.0) - 0.5  # across the strand
    # each strand: round across, diving under its neighbour in the middle, tucked in at the edge
    full = np.sqrt(np.clip(1 - (q / 0.50) ** 2, 0, 1))
    way = ease(t, -0.02, 0.35) * 0.45 + 0.55
    way = way * np.sqrt(np.clip(1 - np.clip((t - 0.62) / 0.42, 0, 1) ** 2, 0, 1))
    h = full * way
    tone = hashed(k, ring * 2 + half, 0 * k + seed)
    other = hashed(k, ring * 2 + half, 0 * k + seed + 5)
    base = mix(c.fill(GOLD), c.fill(HONEY), ease(tone, 0.45, 1.0) * 0.55)
    base = mix(base, c.fill(PALE), ease(tone, 0.42, 0.0) * 0.50)
    base = mix(base, c.fill(srgb("c9b45c")), (other > 0.90) * 0.25)  # a greener straw here and there
    base = base * (1 + 0.10 * c.noise(0.07, seed) + 0.03 * c.noise(0.02, seed + 1))[..., None]
    base = base * (1 + 0.03 * np.sin(q * 16 + tone * 9))[..., None]  # the straw's own fibres
    # painted light along the upper side of each strand, shade in between
    base = mix(base, c.fill(srgb("fff0b8")), 0.28 * np.exp(-((q - 0.10) / 0.13) ** 2) * way)
    base = mix(base, c.fill(DEEP), 0.50 * ease(h, 0.42, 0.02))
    base = mix(base, base * np.array([0.72, 0.56, 0.42]), 0.45 * ease(q, -0.18, -0.48))
    # one ring lies over the next: a soft shade along its lower side
    base = mix(base, base * np.array([0.74, 0.58, 0.44]), 0.55 * ease(fy, 0.74, 1.0) + 0.25 * ease(fy, 0.10, 0.0))
    return base, 0.0005 * h


OVAL = float(np.mean(head_oval(np.linspace(0, TAU, 720))))


def girth(profile):
    """How long round a ring is, by metres along the profile."""
    v = np.linspace(0, 1, 2001)
    rz = spline(np.asarray(profile, float) * (HEAD_R[1], 1.0), v)
    r = rz[:, 0] / HEAD_R[1]
    round_ = TAU * (OVAL * np.minimum(r, 1) + np.maximum(r - 1, 0) * HEAD_R[1])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rz, axis=0), axis=1))])
    return s, round_


CS, CG = girth(CROWN)
BS, BG = girth(BRIM)


def paint_crown(c):
    out = c.v > RIM
    long = CS[-1]
    # rings count from the top's middle, so the last one closes in a neat round
    base, h = plait(c, (1 - c.v) * long, lambda s: np.interp(long - s, CS, CG))
    base = base * (1 + 0.10 * ease(c.v, RIM, 1.0) - 0.10 * ease(c.v, RIM + 0.16, RIM))[..., None]
    sweat = c.brushed(srgb("5a3c22"), 0.06)  # dark inside, so no light speck shows between the locks
    return np.where(out[..., None], base, sweat), np.where(out, h, 0)


def paint_brim(c):
    long = BS[-1]
    top = c.v > EDGE
    away = np.abs(c.v - EDGE) * long
    ring_at = lambda s: np.interp(EDGE * long + s, BS, BG)
    base, h = plait(c, away, ring_at, seed=3)
    low, hl = plait(c, away, ring_at, seed=8)
    low = low * np.array([0.90, 0.82, 0.74])
    base = np.where(top[..., None], base, low)
    base = base * np.where(top, 1.05 - 0.17 * ease(away, 0.050, 0.095), 1.0)[..., None]
    return base, np.where(top, h, hl)


# The edge: a round braid drawn along the brim's lip.
CORDS = 72


def lip(u):
    turn = (np.asarray(u, float) - 0.5) * TAU
    r, z = wavy(turn, np.full_like(turn, LIP - 0.004), np.full_like(turn, 0.0065))
    far = head_oval(turn) + (r - 1) * HEAD_R[1]
    p = np.stack([-far * np.sin(turn), far * np.cos(turn), z], -1) + HEAD_C
    return turned(p, TILT, "x", HEAD_C), turn


def edge(u, v):
    p, turn = lip(u)
    out = turned(np.stack([-np.sin(turn), np.cos(turn), 0 * turn], -1), TILT)
    up = turned(np.stack([0 * turn, 0 * turn, 1 + 0 * turn], -1), TILT)
    a = np.asarray(v, float) * TAU - math.pi  # v = 0.5 looks outwards; the seam lies inside the brim
    r = 0.0072 * (1 + 0.09 * np.cos(TAU * (np.asarray(u) * CORDS / 2)) + 0.05 * np.sin(5 * turn))
    return p + out * (r * np.cos(a))[..., None] + up * (r * 1.02 * np.sin(a))[..., None]


def paint_edge(c):
    s = c.u * CORDS + 1.6 * np.abs(np.mod(c.v * 2, 1.0) - 0.5) * 2
    k = np.floor(s)
    q = np.mod(s, 1.0) - 0.5
    h = np.sqrt(np.clip(1 - (q / 0.5) ** 2, 0, 1))
    tone = hashed(np.mod(k, CORDS), np.floor(c.v * 2), 0 * k)
    base = mix(c.fill(EDGING), c.fill(srgb("965820")), 0.8 * tone) * (1 + 0.08 * np.sin(q * 24 + tone * 7))[..., None]
    base = mix(base, c.fill(srgb("e8b25c")), 0.45 * np.exp(-((q - 0.12) / 0.15) ** 2))
    base = mix(base, c.fill(srgb("6b3f1c")), 0.8 * ease(h, 0.55, 0.05))
    return base, 0.0013 * h


# The band and its bow
BAND = [(1.080, 0.026), (1.104, 0.028), (1.122, 0.036), (1.117, 0.052), (1.106, 0.066), (1.090, 0.073), (1.060, 0.072)]


def loose(turn, r, z, v):
    q, _ = breathe(turn, r, np.zeros_like(r), np.ones_like(r))
    return q, z + 0.0020 * np.sin(2 * turn + 0.3) * ease(v, 0.1, 0.6)


band = revolve(BAND, loose, TILT)


def dotted(c, x, y, pace=0.0190, size=0.0044):
    """White dots in staggered rows over sea blue. x, y in metres."""
    base = c.brushed(SEA, 0.07)
    row = np.round(y / (pace * 0.5))
    dx = np.mod(x / pace + 0.5 * np.mod(row, 2) + 0.5, 1.0) - 0.5
    d = np.hypot(dx * pace, y - row * pace * 0.5)
    on = ease(d, size + 0.0005, size - 0.0005)
    return mix(base, c.fill(WHITE), on), 0.0002 * on


def paint_band(c):
    L = c.sv.mean()
    y = (c.v - 0.56) * L
    n = 60
    base, h = dotted(c, c.u * n * 0.0190, y)
    hem = np.minimum(c.v - 0.14, 0.90 - c.v) * L
    base = mix(base, base * 0.70, groove(hem - 0.004, 0.003) * 0.7)
    base = base * (1 + 0.10 * ease(c.v, 0.2, 0.9))[..., None]
    return base, h - 0.0005 * groove(hem - 0.004, 0.003)


AT = -0.60  # where the knot sits (the hero's right, towards the front)
_u = np.array([0.5 + AT / TAU])
KNOT = band(_u, np.array([0.60]))[0] + turned(np.array([0, 0, 0.005]), TILT)
OUT = facing(band, _u, np.array([0.55]))[0][0]
UP = turned(np.array([0, 0, 1.0]), TILT)
OUT = unit(OUT - UP * np.dot(OUT, UP))
RIGHT = np.cross(UP, OUT)


def loop(side, lean):
    """One of the bow's loops: a puffed drop, narrow at the knot, standing off the crown towards its end."""
    long, high = 0.038, 0.027
    ca, sa = math.cos(lean), math.sin(lean)

    def outline(t):
        c, s = np.cos(t), np.sin(t)
        a = long * c
        tight = 0.42 + 0.58 * ease(c * side, -1.05, 0.25)
        return a, high * tight * np.sign(s) * np.abs(s) ** 0.85

    def place(a, b):
        x = side * long * 0.88 + a
        y = b + side * x * sa / ca
        k = np.abs(x)
        n = 0.011 + 0.16 * k - 3.0 * k ** 2 + 0.0035 * np.cos(b / high * 2.0)
        return KNOT + RIGHT * x[..., None] + UP * y[..., None] + OUT * n[..., None]

    def thick(s, a, b):
        return 0.0100 * (0.55 + 0.45 * ease(a * side, -long, long * 0.2))
    fn = pillow(outline, place, thick, edge=0.8)
    fn.side, fn.long, fn.high = side, long, high
    return fn


def paint_loop(c):
    fn = c.part.fn
    a, b = c.a * fn.side / fn.long, c.b / fn.high
    base, h = dotted(c, c.a, c.b, 0.0190, 0.0044)
    # gathers running out from the knot, and the dark mouth of the loop at its lower side
    ang = np.arctan2(b, a + 1.25)
    pull = ease(a, 0.35, -0.95)
    fold = np.exp(-((ang - 0.20) / 0.075) ** 2) + np.exp(-((ang + 0.24) / 0.075) ** 2) + 0.6 * np.exp(-((ang + 0.01) / 0.05) ** 2)
    base = mix(base, base * np.array([0.38, 0.50, 0.62]), np.clip(fold * pull, 0, 1) * 0.75)
    base = base * (1 + 0.14 * ease(b, -0.7, 0.8))[..., None]
    rim = ease(np.abs(c.v - 0.5), 0.17, 0.07)
    base = mix(base, c.fill(srgb("0f557c")), rim * 0.80)
    return base, h - 0.0010 * fold * pull


def knot_place(a, b):
    n = 0.0165 - 22 * a ** 2 - 8 * b ** 2
    return KNOT + RIGHT * a[..., None] + UP * b[..., None] + OUT * n[..., None]


knot = pillow(lambda t: (0.0135 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.75, 0.0160 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.75), knot_place, 0.0085, edge=0.9)


def paint_knot(c):
    a = c.a / 0.0135
    base = c.brushed(SEA, 0.06) * 1.04
    fold = np.exp(-((a - 0.35 + 0.15 * c.b / 0.0160) / 0.14) ** 2) + np.exp(-((a + 0.38) / 0.14) ** 2)
    return mix(base, base * np.array([0.40, 0.52, 0.64]), 0.6 * fold), -0.0008 * fold


TOPS = np.linspace(EDGE, 0.985, 200)
REACH = spline(np.asarray(BRIM) * (HEAD_R[1], 1.0), TOPS)[:, 0] / HEAD_R[1]


def tail(side, long=0.078, wide=0.0135):
    """A short end of the band: down from the knot, then lying out over the brim."""

    def outline(t):
        c, s = np.cos(t), np.sin(t)
        a = wide * np.sign(c) * np.abs(c) ** 0.45
        b = 0.5 * long * np.sign(s) * np.abs(s) ** 0.45
        return a, b + np.where(s < 0, 0.010 * (1 - np.abs(a) / wide) * np.abs(s) ** 2, 0)  # a swallow's tail

    def place(a, b):
        s = 0.5 - b / long
        x = side * (0.005 + 0.040 * np.maximum(s, 0) ** 1.1) + a * (0.45 + 0.55 * ease(s, 0, 0.4))
        # off the knot
        p = KNOT + RIGHT * x[..., None] - UP * (0.040 * s)[..., None] + OUT * (0.008 + 0.055 * s)[..., None]
        # and on the brim, with a soft wave in it
        r = 1.125 + np.maximum(s, 0) * (long - 0.012) / HEAD_R[1]
        u = 0.5 + (AT + x / (r * HEAD_R[1])) / TAU
        v = np.interp(-r, -REACH, TOPS)
        n, _, _ = facing(brim, u, v)
        lie = brim(u, v) + n * (0.0036 + 0.0040 * np.sin(np.clip(s, 0, 1) * 7.5 + side) ** 2 * ease(s, 0.2, 0.6))[..., None]
        return mix(p, lie, ease(s, 0.05, 0.42))
    fn = pillow(outline, place, 0.0026, edge=0.25)
    fn.wide = wide
    return fn


def paint_tail(c):
    base, h, w = c.brushed(SEA, 0.07), 0, c.part.fn.wide  # plain: dots would break up where it bends
    base = mix(base, base * 0.72, ease(np.abs(c.a) / w, 0.80, 0.98) * 0.7)
    base = base * (1 - 0.22 * ease(c.b, 0.004, 0.032))[..., None]
    return base, h


def make():
    m = on_profile(CROWN, [(0.55, 0.152), (1.00, 0.050), (1.058, 0.017), (1.082, 0.024)])
    e = np.array([0.0, 0.10, 0.28, 0.50, 0.72, 0.88, 0.97, 1.0]) * EDGE
    f = EDGE + (1 - EDGE) * np.array([0.03, 0.12, 0.28, 0.50, 0.72, 0.88, 1.0])
    ring = [0.18, 0.34, 0.5, 0.58, 0.7, 0.85, 1]
    build("sun-straw", [
        Part("crown", crown, 52, 0, (0, 0.62, 1, 1), paint_crown, grid_v=[0, *m, *np.linspace(m[-1], 1, 13)[1:]], even=0.5),
        Part("brim", brim, 80, 0, (0, 0.17, 1, 0.62), paint_brim, grid_v=[*e, *f], even=0.6),
        Part("edge", edge, 96, 0, (0, 0.13, 1, 0.17), paint_edge, grid_v=[0.10, 0.26, 0.42, 0.58, 0.74, 0.90], ao=0.5, even=0.7),
        Part("band", band, 52, 0, (0, 0.08, 1, 0.13), paint_band, grid_v=[0, 0.14, 0.32, 0.55, 0.78, 0.92, 1], even=0.5),
        Part("loop_l", loop(-1, -0.28), 26, 0, (0, 0, 0.18, 0.08), paint_loop, grid_v=ring, ao=0.6, still="bow"),
        Part("loop_r", loop(1, 0.28), 26, 0, (0.18, 0, 0.36, 0.08), paint_loop, grid_v=ring, ao=0.6, still="bow"),
        Part("tail_l", tail(-1), 32, 0, (0.36, 0, 0.54, 0.08), paint_tail, grid_v=[0, 0.25, 0.44, 0.5, 0.56, 0.75, 1], ao=0.6, still="bow"),
        Part("tail_r", tail(1, 0.066), 32, 0, (0.54, 0, 0.72, 0.08), paint_tail, grid_v=[0, 0.25, 0.44, 0.5, 0.56, 0.75, 1], ao=0.6, still="bow"),
        Part("knot", knot, 18, 0, (0.72, 0, 0.82, 0.08), paint_knot, grid_v=ring, ao=0.5, still="bow"),
    ], fit=Fit(TILT, 0.017, 0.205, to=0.168, side=0.905, front=0.93, back=0.94, ahead=14.0))
