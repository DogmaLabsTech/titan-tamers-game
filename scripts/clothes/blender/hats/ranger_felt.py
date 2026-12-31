"""The ranger felt: a child explorer's soft mossy hat with a round crown, a wide floppy brim sewn round in cream, a plaited leather
band with a sprig of leaves tucked in it, and a round star pin."""
from hat_kit import *

FELT, FELT_LOW, LEATHER, CREAM, BERRY, LINING = map(srgb, ("8a8549", "616035", "6b3d26", "f8ecd0", "cf4037", "4a3322"))
LEAF, LEAF_LIGHT, LEAF_DEEP = map(srgb, ("5fa63a", "a5d65a", "2f7034"))
COLOURS = {  # its other colours (build_hats.py): this one becomes that one
    "chestnut": "8a8549>a9693c 616035>7c4527 6b3d26>3a2620",
    "slate": "8a8549>5f7c9c 616035>3f5874 6b3d26>8a5430",
    "plum": "8a8549>8f5078 616035>653457 6b3d26>4a2b22",
}
TILT, ROLL = 8.0, 2.0  # the front up, and a little down over the hero's right ear
WIDE = 1.700  # the brim's edge
CROWN = [(0.0, 0.150), (0.55, 0.141), (0.90, 0.100), (1.02, 0.045), (1.045, 0.022), (1.085, 0.011), (1.28, 0.006), (1.58, 0.002), (1.690, 0.0035), (WIDE, 0.0090),
         (1.690, 0.0145), (1.58, 0.0145), (1.28, 0.017), (1.145, 0.022), (1.102, 0.036), (1.094, 0.070), (1.060, 0.110), (0.965, 0.148), (0.80, 0.175), (0.55, 0.193), (0.25, 0.201), (0.0, 0.202)]
IN, UNDER, EDGE, OVER, FOOT, WALL = on_profile(CROWN, [(1.045, 0.022), (1.085, 0.011), (WIDE, 0.0090), (1.58, 0.0145), (1.102, 0.036), (1.060, 0.110)])


def round_off(a):
    return np.mod(a + math.pi, TAU) - math.pi


def felt(turn, r, z, v):
    s, c = np.sin(turn), np.cos(turn)
    k = np.clip((r - 1.08) / (WIDE - 1.08), 0, 1.02)
    # The brim: soft and floppy. It hangs at the sides, dips in front so its top shows, and its edge goes in slow waves.
    wave = 0.0130 * np.sin(3 * turn + 0.5) + 0.0085 * np.sin(2 * turn - 0.9) + 0.0050 * np.sin(5 * turn + 1.9)
    hang = -0.020 * np.abs(s) ** 2 - 0.016 * ease(s, 0.2, 1.0) - 0.033 * ease(c, 0.15, 1.0) - 0.004 * ease(-c, 0.1, 1.0)
    level = 1 - 0.75 * ease(c, 0.35, 0.95)  # in front the edge runs level over the brows
    dz = k ** 1.5 * wave * level + k ** 1.4 * hang
    r = r + 0.035 * k * np.sin(3 * turn + 2.0)
    z = z + dz
    # The crown: round, with one soft dent a hand has left on top, and never quite even.
    out = ease(v, FOOT, WALL)
    x, y = r * s, r * c
    top = ease(z, 0.13, 0.19) * out
    z = z - top * 0.016 * np.exp(-((x + 0.10) / 0.42) ** 2 - ((y - 0.05) / 0.60) ** 2) + top * 0.007 * np.cos(turn - 2.4) * ease(r, 0.0, 0.7)
    r = r * (1 + out * (0.012 * np.sin(2 * turn + 0.6) + 0.008 * np.sin(3 * turn + 2.2)))
    push = np.exp(-(round_off(turn - 0.62) / 0.42) ** 2 - ((z - 0.140) / 0.040) ** 2)
    r = r - 0.050 * push * out * ease(r, 0.15, 0.6)
    return r, z


def worn(p):
    return turned(turned(p, TILT, "x", HEAD_C), ROLL, "y", HEAD_C)


def on_head(profile):
    shape = revolve(profile, felt, TILT)
    return lambda u, v: turned(shape(u, v), ROLL, "y", HEAD_C)


crown = on_head(CROWN)


def paint_crown(c):
    t = c.turn
    # Felt: soft patches and a short nap, no weave.
    base = c.brushed(FELT, 0.10, 0.09)
    nap = 0.6 * c.noise(0.0045, 5) + 0.4 * c.noise(0.0022, 6)
    base = base * (1 + 0.035 * nap)[..., None]
    low = ease(c.v, WALL + 0.05, FOOT)
    base = mix(base, c.brushed(FELT_LOW, 0.08), 0.42 * low * (c.v > OVER))
    base = base * (1 + 0.08 * ease(c.v, WALL, 1.0))[..., None]
    # Under the brim a shade darker; inside dark, so no light speck shows between the locks.
    under = ease(c.v, EDGE, EDGE - 0.01)
    base = mix(base, c.brushed(FELT_LOW, 0.07), 0.70 * under)
    base = mix(base, c.brushed(LINING, 0.06), ease(c.v, UNDER, UNDER - 0.012))
    # The edge is sewn round by hand in thick cream wool: a cord along the lip and short stitches in from it.
    far = t * c.su / TAU
    to_edge = (c.v - EDGE) * c.sv.mean()
    n = 52
    q = (np.mod(c.u * n, 1.0) - 0.5) * c.su / n
    long = 0.0130
    rib = ease(np.abs(q), 0.0023, 0.0013) * ease(np.abs(to_edge), long + 0.0007, long - 0.0007)
    cord = ease(np.abs(to_edge), 0.0042, 0.0032)
    wool = np.maximum(rib, cord)
    dip = bump(np.abs(q), 0.0, 0.0050) * ease(np.abs(to_edge), long + 0.003, long)
    base = mix(base, base * 0.72, dip * 0.55)
    base = mix(base, c.fill(CREAM * 0.93) * (0.94 + 0.06 * np.sin(far / 0.0022 * TAU))[..., None], wool)
    h = 0.0007 * wool - 0.0004 * dip + 0.00010 * nap
    return base, h * ease(c.v, 0.985, 0.94)  # (round the very top a pixel is too narrow for relief)


# The band: two rows of leather leaves plaited into each other, a cord along each side.
LOW, HIGH = 0.0265, 0.0600
BAND = [(1.06, 0.040), (1.085, LOW + 0.002), (1.122, LOW), (1.144, LOW + 0.004), (1.149, (LOW + HIGH) / 2), (1.134, HIGH - 0.004), (1.110, HIGH), (1.070, HIGH - 0.003), (1.055, 0.046)]
band = on_head(BAND)
BMID = on_profile(BAND, [(1.149, (LOW + HIGH) / 2)])[0]


def paint_band(c):
    y = (c.v - BMID) * c.sv.mean() / 0.0168  # -1..1 across
    far = c.u * 46
    edge = ease(np.abs(y), 0.76, 0.82)
    yy = np.clip(np.abs(y) / 0.76, 0, 1)
    f = np.mod(far + 0.5 * (y > 0) - 0.95 * yy, 1.0) - 0.5
    leaf = np.clip(1 - (f / 0.52) ** 2, 0, 1) ** 0.6 * (0.55 + 0.45 * ease(yy, 0.0, 0.25))
    cord = 0.5 + 0.5 * np.cos((far * 2 + y * 2.2) * TAU / 1.0)
    base = c.brushed(LEATHER, 0.10, 0.05)
    base = base * (0.52 + 0.72 * leaf)[..., None]
    rim = c.brushed(LEATHER * 1.35, 0.05) * (0.74 + 0.32 * cord)[..., None]
    base = mix(base, rim, edge)
    return base, 0.0013 * leaf * (1 - edge) + 0.0009 * edge * (0.4 + 0.6 * cord)


# ---- what sits at the side: a spot on the band, a to the right, b up, n out (metres)
SPOT = -0.72


def side_spot(a, b, n, turn=SPOT, z=0.0430):
    s, c = math.sin(turn), math.cos(turn)
    o = float(head_oval(np.array(turn))) + 0.146 * HEAD_R[1]
    at = np.array([-o * s, o * c, z]) + HEAD_C
    right, up, out = np.array([-c, -s, 0.0]), np.array([0, 0, 1.0]), np.array([-s, c, 0.0])
    p = at + np.multiply.outer(a, right) + np.multiply.outer(b, up) + np.multiply.outer(n, out)
    return worn(p)


def leaf(path, long, wide, trough=0.006):
    """A plump leaf along path (right, up, out from the spot): narrow at its stalk, round in the middle, a soft point; hollow along its rib."""
    path = np.asarray(path, float)

    def half(q):  # how wide at q (0 the stalk's end, 1 the tip)
        return wide * np.sin(math.pi * np.clip(q, 0, 1) ** 0.86) ** 0.72 + 0.0008

    def outline(turn):
        q = 0.5 + 0.5 * np.sin(turn)
        return np.sign(np.cos(turn)) * half(q) * np.minimum(1, np.abs(np.cos(turn)) * 5), (q - 0.5) * long

    def place(a, b):
        q = b / long + 0.5
        e = 2e-2
        m = spline(path, np.clip(q, 0, 1))
        way = unit(spline(path, np.clip(q + e, 0, 1)) - spline(path, np.clip(q - e, 0, 1)))
        over = unit(np.cross(way, np.array([0, 0, 1.0])))
        out = np.cross(over, way)
        a = np.asarray(a)
        x = a / wide
        p = m + over * a[..., None] + out * (trough * (np.sqrt(x * x + 0.03) - 0.17) + 0.0012 * np.sin(q * 9 + 2 * np.sign(a)) * x * x)[..., None]
        return side_spot(p[..., 0], p[..., 1], p[..., 2])
    fn = pillow(outline, place, lambda s, a, b: 0.0026, edge=0.55)
    fn.long, fn.wide = long, wide
    return fn


LEAVES = [  # back (up and behind), middle, front
    leaf([(-0.010, 0.002, 0.004), (-0.032, 0.020, 0.012), (-0.060, 0.036, 0.013), (-0.086, 0.042, 0.004)], 0.090, 0.0205),
    leaf([(-0.002, 0.006, 0.005), (-0.012, 0.032, 0.012), (-0.026, 0.062, 0.009), (-0.034, 0.088, -0.004)], 0.090, 0.0225),
    leaf([(0.006, 0.006, 0.005), (0.018, 0.024, 0.013), (0.029, 0.044, 0.013), (0.034, 0.062, 0.005)], 0.064, 0.0175),
]


def paint_leaf(tone):
    def paint(c):
        fn = c.part.fn
        q = c.b / fn.long + 0.5
        x = c.a / fn.wide
        side = np.abs(x)
        base = mix(c.brushed(LEAF, 0.08, 0.03), c.brushed(LEAF_LIGHT, 0.06, 0.03), ease(q, 0.25, 1.05) * 0.65)
        base = mix(base, base * np.array([0.66, 0.80, 0.72]), 0.60 * ease(x, 0.05, -0.05))  # one half in its own shade
        vein = np.mod((q - 0.30 * side) * 5.2, 1.0) - 0.5
        line = ease(np.abs(vein), 0.10, 0.05) * ease(side, 0.86, 0.66) * ease(q, 0.10, 0.18) * ease(q, 0.93, 0.85)
        rib = ease(np.abs(c.a), 0.0016, 0.0009) * ease(q, 0.97, 0.9)
        base = mix(base, c.fill(LEAF_DEEP), 0.45 * line)
        base = mix(base, c.fill(srgb("d9ee9a")), 0.9 * rib)
        base = mix(base, c.fill(LEAF_DEEP), 0.6 * ease(c.share, 0.93, 0.99))
        base = np.where((c.v < 0.5)[..., None], c.brushed(LEAF_DEEP, 0.05) * 1.3, base)
        return base * tone, 0.0004 * rib - 0.0003 * line
    return paint


# The pin: a round enamel badge, a compass star on berry red.
PIN = 0.0225
pin = pillow(lambda t: (PIN * np.cos(t), PIN * np.sin(t)), lambda a, b: side_spot(a + 0.004, b - 0.003, 0.0095 - (a / 0.05) ** 2 * 0.004), lambda s, a, b: 0.0050, edge=0.45, back=1.3)


def paint_pin(c):
    a, b = c.a / PIN, c.b / PIN
    q = turned(np.stack([a, b, 0 * a], -1), -14, "z")
    a, b = q[..., 0], q[..., 1]
    d = np.hypot(a, b)
    base = c.fill(BERRY) * (1 + 0.15 * b)[..., None]
    x, y = np.abs(a), np.abs(b)
    # a four-pointed star: from the points (0, long) to (waist, waist)
    long, waist = 0.68, 0.17
    hi, lo = np.maximum(x, y), np.minimum(x, y)
    inside = waist * (long - hi) - lo * (long - waist)
    star = ease(inside / long, -0.012, 0.022)
    turn = np.arctan2(b, a) / (TAU / 8)
    dark = np.mod(np.floor(turn), 2)  # each point half light, half shade
    base = mix(base, mix(c.fill(srgb("fff6de")), c.fill(srgb("e8c58a")), dark), star)
    ring = ease(d, 0.80, 0.85)
    base = mix(base, base * 0.62, bump(d, 0.80, 0.07))
    base = mix(base, c.fill(CREAM), ring)
    return base, 0.0005 * star + 0.0006 * ring


def make():
    marks = on_profile(CROWN, [(0.55, 0.141), (0.90, 0.100), (1.045, 0.022), (1.085, 0.011), (1.28, 0.006), (1.45, 0.004), (1.58, 0.002), (1.690, 0.0035), (WIDE, 0.0090),
                               (1.690, 0.0145), (1.58, 0.0145), (1.45, 0.0155), (1.28, 0.017), (1.145, 0.022), (1.102, 0.036)])
    ring = [0, 0.3, 0.44, 0.5, 0.56, 0.7, 0.85, 1]
    build("ranger-felt", [
        Part("crown", crown, 72, 0, (0, 0.40, 1, 1), paint_crown, grid_v=[0, *marks, *np.linspace(marks[-1], 1, 12)[1:]], even=0.6, ao=0.75),
        Part("band", band, 64, 0, (0, 0.31, 1, 0.40), paint_band, grid_v=[0.12, 0.3, 0.42, BMID, 0.66, 0.78, 0.92], ao=0.6),
        *[Part("leaf_%d" % i, fn, 28, 0, (0.22 * i, 0.02, 0.22 * i + 0.22, 0.31), paint_leaf((0.92, 1.0, 1.06)[i]), grid_v=ring, ao=0.4) for i, fn in enumerate(LEAVES)],
        Part("pin", pin, 28, 0, (0.66, 0.06, 0.91, 0.31), paint_pin, grid_v=[0.4, 0.5, 0.56, 0.64, 0.8, 1], ao=0.4, still=True),
    ], fit=Fit(TILT, 0.011, 0.202, to=0.170, side=0.905, front=0.925, back=0.935, ahead=24.0))
