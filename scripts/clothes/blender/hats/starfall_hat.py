"""The starfall hat: a tall soft pointed hat that slumps over to one side, dusk-coloured, with a wide wavy brim, a teal sash
with a comet clasp, and a golden star hanging from its tip."""
from hat_kit import *

PLUM, VIOLET, MAGENTA, CORAL, GLOW = map(srgb, ("2a1049", "451a78", "6a1f76", "cf4d78", "ffab62"))
TEAL, SEA, PALE, GOLD, AMBER, UNDER = map(srgb, ("22a39f", "12666f", "fff2cf", "f8bf3c", "c9791f", "2f9fa2"))
COLOURS = {  # its other colours (build_hats.py): this one becomes that one
    "ember": "2a1049>3f0f18 451a78>7c1f22 6a1f76>a8321f cf4d78>e8762f ffab62>ffd064 22a39f>3f4f8f 12666f>262f62 2f9fa2>4a5a9c 5a2688>6a1c28 8b3a9e>b0442c",
    "moss": "2a1049>12301f 451a78>1f5a3a 6a1f76>3a7d42 cf4d78>8fbc50 ffab62>efe28a 22a39f>8a55a8 12666f>52306e 2f9fa2>8f62ad 5a2688>1f5a3a 8b3a9e>4f9450",
    "rose": "2a1049>5a1640 451a78>9c2f6c 6a1f76>c94f86 cf4d78>f08aac ffab62>ffd9c4 22a39f>5b50a8 12666f>38307a 2f9fa2>6a60b4 5a2688>7a2560 8b3a9e>c25a90",
}
TILT = 8.0

# ---------------------------------------------------------------- the brim, with the hat's inside

BRIM = [(0.0, 0.156), (0.55, 0.144), (0.90, 0.095), (1.01, 0.040), (1.045, 0.018), (1.12, 0.007), (1.30, -0.002), (1.47, -0.008),
        (1.535, -0.007), (1.565, 0.002), (1.550, 0.013), (1.510, 0.015), (1.45, 0.008), (1.30, 0.010), (1.13, 0.019), (1.03, 0.036)]
M_IN, M_UNDER, M_EDGE, M_ROLL, M_TOP = on_profile(BRIM, [(1.01, 0.040), (1.12, 0.007), (1.565, 0.002), (1.48, 0.011), (1.13, 0.019)])


def wavy(turn, r, z, v):
    out = ease(r, 1.05, 1.56)
    lift = 0.017 * np.sin(2 * turn + 0.9) + 0.010 * np.sin(3 * turn - 0.5) + 0.004 * np.sin(5 * turn + 0.4)
    lift = lift * (1 - 0.7 * ease(np.cos(turn), 0.35, 0.95))  # in front it runs level over the brows
    lift = lift - 0.020 * ease(np.cos(turn), 0.55, 1.0) + 0.008 * ease(-np.cos(turn), 0.3, 1.0)
    return r + out * (0.05 * np.sin(2 * turn - 0.6) * 0.6), z + out * lift


brim = revolve(BRIM, wavy, TILT)


def paint_brim(c):
    far = ease(c.v, M_TOP + 0.05, M_EDGE)
    top = mix(c.brushed(mix(MAGENTA, CORAL, 0.30), 0.07), c.brushed(CORAL, 0.06), ease(far, 0.0, 0.5))
    top = mix(top, c.brushed(GLOW, 0.05), ease(far, 0.45, 1.0))
    long = c.sv.mean()
    # The underside: teal, with rows of quilting stitches going round.
    under = c.brushed(UNDER, 0.07) * (0.80 + 0.28 * ease(c.v, M_UNDER, M_EDGE))[..., None]
    side = c.v < M_EDGE - 0.012
    base = np.where(side[..., None], under, top)
    along_u = c.turn * c.su.mean() / TAU
    thread = 0
    for q in (0.22, 0.5, 0.78):
        thread = np.maximum(thread, dashes((c.v - (M_UNDER + q * (M_EDGE - M_UNDER))) * long, along_u))
    base = mix(base, c.fill(mix(UNDER, PALE, 0.45)), thread * 0.6)
    hem = groove((c.v - M_ROLL) * long, 0.006)
    base = mix(base, base * np.array([0.80, 0.62, 0.70]), hem * 0.8)
    line = dashes((c.v - M_ROLL) * long - 0.006, along_u, 0.0013, 0.0075, 0.005)
    base = mix(base, c.fill(PALE), line * 0.8)
    # Inside, a dark lining and sweatband: nothing bright may wink through the side hair.
    base = mix(base, c.brushed(srgb("241a33"), 0.05), ease(c.v, M_UNDER + 0.016, M_UNDER - 0.012))
    return base, 0.0004 * thread + 0.0004 * line - 0.0006 * hem


# ---------------------------------------------------------------- the slumping cone

SPINE = np.array([(0, 0, 0.022), (0, -0.001, 0.068), (-0.004, -0.006, 0.114), (-0.015, -0.016, 0.160), (-0.013, -0.036, 0.206), (0.020, -0.058, 0.238),
                  (0.070, -0.078, 0.244), (0.116, -0.094, 0.220), (0.146, -0.104, 0.182), (0.174, -0.112, 0.156), (0.204, -0.118, 0.154)])
WIDE = np.array([0.178, 0.167, 0.147, 0.114, 0.086, 0.068, 0.053, 0.041, 0.031, 0.019, 0.006])
_t = np.linspace(0, 1, 801)
_c = spline(np.column_stack([SPINE, WIDE]) * (1, 1, 1, 0.8), _t)
_mid, _wide = _c[:, :3], _c[:, 3] / 0.8
_way = unit(np.gradient(_mid, axis=0))
_x = np.zeros_like(_mid)
_x[0] = (1, 0, 0)
for _i in range(1, len(_t)):  # carried along without twisting
    _q = _x[_i - 1] - _way[_i] * np.dot(_x[_i - 1], _way[_i])
    _x[_i] = _q / np.linalg.norm(_q)
_y = np.cross(_way, _x)
# Soft folds: where along the cone, how deep, on which side (turn), how wide.
FOLDS = [(0.225, 0.14, 1.9, 0.050), (0.355, 0.20, -1.2, 0.052), (0.49, 0.20, 0.7, 0.048), (0.62, 0.19, -0.6, 0.042), (0.75, 0.17, 0.4, 0.034), (0.86, 0.12, -0.3, 0.026)]


def at(table, v):
    return np.stack([np.interp(v, _t, table[:, d]) for d in range(table.shape[1])], axis=-1)


def creases(turn, v):
    """How deep the soft folds are here (0..1 of the radius): each a slanted crease, deepest on one side, round between."""
    deep = 0
    for where, much, side, wide in FOLDS:
        near = 0.5 + 0.5 * np.cos(turn - side)
        line = where + 0.030 * np.cos(turn - side - 0.9)
        deep = deep + much * (0.18 + 0.82 * near ** 1.4) * np.exp(-((v - line) / wide) ** 2 * 1.6)
    return deep


def cone(u, v, off=0.0, folds=1.0):
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    turn = (u - 0.5) * TAU
    r = np.interp(v, _t, _wide)
    fit = ease(v, 0.30, 0.02)
    r = r * (1 - fit) + fit * r * head_oval(turn) / 0.1735
    r = r * (1.055 - folds * creases(turn, v)) + off
    r = r * np.sqrt(np.clip(1 - ((v - 0.97) / 0.03).clip(0, 1) ** 2, 0, 1))
    p = at(_mid, v) + at(_x, v) * (-np.sin(turn) * r)[..., None] + at(_y, v) * (np.cos(turn) * r)[..., None]
    return turned(p + HEAD_C, TILT, "x", HEAD_C)


SPARKS = [(0.50, 0.60, 6.5), (0.36, 0.655, 4.6), (0.66, 0.70, 5.2), (0.52, 0.765, 5.4), (0.28, 0.79, 5.0), (0.80, 0.63, 5.8), (0.10, 0.70, 5.5),
          (0.92, 0.79, 4.6), (0.63, 0.545, 4.0), (0.40, 0.87, 4.0), (0.72, 0.86, 4.0), (0.22, 0.57, 4.4), (0.97, 0.58, 4.4)]


def spark(c, u0, v0, mm):
    """A four-pointed twinkle on the cloth: 0..1."""
    p0 = c.part.fn(np.array([u0]), np.array([v0]))[0]
    e = 2e-3
    right = unit(c.part.fn(np.array([u0 + e]), np.array([v0]))[0] - p0)
    up = unit(c.part.fn(np.array([u0]), np.array([v0 + e]))[0] - p0)
    d = (c.p - p0) / (mm * 1e-3)
    a, b = d @ right, d @ up
    near = np.linalg.norm(d, axis=-1)
    q = np.sqrt(np.abs(a)) + np.sqrt(np.abs(b))
    return np.where(near < 1.3, ease(q, 1.10, 0.90), 0.0), np.where(near < 2.2, ease(near, 2.0, 0.2), 0.0)


def paint_cone(c):
    v = c.v
    base = mix(c.brushed(mix(MAGENTA, CORAL, 0.35), 0.08), c.brushed(MAGENTA, 0.08), ease(v, 0.10, 0.26))
    base = mix(base, c.brushed(VIOLET, 0.09), ease(v, 0.20, 0.50))
    base = mix(base, c.brushed(PLUM, 0.10), ease(v, 0.48, 0.86))
    deep = creases(c.turn, v)
    base = mix(base, base * np.array([0.60, 0.48, 0.66]), ease(deep, 0.06, 0.24) * 0.75)
    base = base * (1 + 0.16 * ease(deep, 0.06, 0.0))[..., None]
    for u0, v0, mm in SPARKS:
        star, halo = spark(c, u0, v0, mm)
        base = mix(base, c.fill(mix(VIOLET, srgb("f2a0dc"), 0.5)), halo * 0.35)
        base = mix(base, c.fill(PALE), star)
    return base, 0


# ---------------------------------------------------------------- the sash and its clasp


def sash_at(u, v, off):
    return cone(u, 0.018 + 0.118 * np.asarray(v), off, 1.0)


SASH = [(0.0, -0.004), (0.035, 0.0035), (0.10, 0.0068), (0.32, 0.0078), (0.5, 0.0092), (0.72, 0.0070), (0.90, 0.0056), (0.965, 0.0030), (1.0, -0.004)]


def sash(u, v):
    q = np.asarray(SASH)
    turn = (np.asarray(u) - 0.5) * TAU
    slide = 0.10 * np.sin(turn * 2 + 0.5) * bump(np.asarray(v), 0.5, 0.45)
    s = spline(q, np.clip(np.asarray(v) + slide, 0, 1))
    k = np.clip(np.asarray(v), 0, 1)
    return sash_at(u, k + 0.02 * np.sin(turn + 0.6) * np.sin(k * math.pi), s[..., 1])


def paint_sash(c):
    slide = 0.10 * np.sin(c.turn * 2 + 0.5) * bump(c.v, 0.5, 0.45)
    w = c.v + slide
    dip = np.exp(-((w - 0.33) / 0.05) ** 2) + np.exp(-((w - 0.70) / 0.05) ** 2)
    base = mix(c.brushed(TEAL, 0.08), c.brushed(SEA, 0.06), np.clip(dip, 0, 1) * 0.55)
    base = base * (1 + 0.10 * bump(w, 0.52, 0.16) + 0.08 * bump(w, 0.86, 0.12))[..., None]
    for q in (0.10, 0.90):
        base = mix(base, c.fill(GOLD), ease(np.abs(c.v - q), 0.036, 0.024))
    return base, -0.0010 * dip


CLASP_U = 0.5 + 0.085
_o = sash_at(np.array([CLASP_U]), np.array([0.5]), 0.010)[0]
_n, _, _ = facing(lambda u, v: sash_at(u, v, 0.010), np.array([CLASP_U]), np.array([0.5]))
_n = _n[0]
_r = unit(np.cross((0, 0, 1), _n))
_u = np.cross(_n, _r)


def clasp_place(a, b):
    return _o + _r * a[..., None] + _u * b[..., None] - _n * (2.2 * a ** 2)[..., None]


CLASP = 0.037
clasp = pillow(lambda t: (CLASP * np.cos(t), CLASP * np.sin(t)), clasp_place, 0.0065, edge=0.22)


def star_reach(ang, waist=0.50, soft=0.10, points=5):
    """How far a star's edge is from its middle (1 at the points), at `ang` from the top; soft rounds the points."""
    half = math.pi / points
    t = np.abs(np.mod(ang + half, 2 * half) - half)
    t = half * (np.sqrt((t / half) ** 2 + soft ** 2) - soft) / (math.sqrt(1 + soft ** 2) - soft)
    return (waist * math.sin(half) / (waist * np.sin(half - t) + np.sin(t))) * (1 - 0.16 * bump(t, 0, half * 0.5) * soft / 0.1)


def star_far(a, b, r, lean=0.0):
    """Inside (+) or outside (-) a star."""
    return r * star_reach(np.arctan2(a, b) + lean) - np.hypot(a, b)


def paint_clasp(c):
    a, b = c.a / CLASP, c.b / CLASP
    d = np.hypot(a, b)
    # The comet: a fat star up on the right; its tail, three soft streaks, sweeps down from it to the left.
    sa, sb = a - 0.27, b - 0.22
    star = star_far(sa, sb, 0.58, 0.12)
    way = math.radians(214)
    s = sa * math.cos(way) + sb * math.sin(way)
    w = -sa * math.sin(way) + sb * math.cos(way) + 0.20 * np.maximum(s, 0) ** 2
    tail = np.full_like(a, -1.0)
    for shift, long, wide in ((0.27, 0.86, 0.120), (-0.03, 1.12, 0.150), (-0.33, 0.84, 0.115)):
        k = np.clip(1 - s / long, 0, 1)
        tail = np.maximum(tail, np.where((s > 0) & (s < long), wide * k ** 0.55, -1) - np.abs(w - shift * (0.55 + 0.45 * k)))
    tail = np.where(d < 0.82, tail, -1)
    sign = np.maximum(star, tail)
    ring = ease(d, 0.80, 0.85)
    sky = mix(c.fill(srgb("5a2688")), c.fill(srgb("8b3a9e")), ease(b, 0.6, -0.8))
    gold = mix(c.fill(GOLD), c.fill(srgb("ffe08a")), ease(b, -0.5, 0.8))
    edge = ease(sign, -0.07, -0.02) * (1 - ring)
    base = mix(sky, sky * 0.55, edge)
    base = mix(base, c.fill(mix(GOLD, CORAL, 0.25)), ease(sign, -0.02, 0.02))
    base = mix(base, sky * 0.5, ease(star, -0.075, -0.05))
    base = mix(base, mix(gold, c.fill(PALE), 0.55), ease(star, -0.02, 0.02))
    base = mix(base, gold, ring)
    base = mix(base, c.fill(AMBER), ease(d, 0.965, 1.0) * 0.6 + bump(d, 0.82, 0.05) * 0.5)
    return base, 0.0010 * ring + 0.0008 * ease(sign, -0.05, 0.05)


# ---------------------------------------------------------------- the star at its tip

TIP = cone(np.array([0.5]), np.array([0.985]))[0]
R = 0.040
HANG = TIP + np.array([0.004, -0.001, -0.058])
cap = [TIP + np.array([-0.010, 0.001, 0.002]), TIP + np.array([0.001, 0, 0.002]), TIP + np.array([0.004, 0, -0.006]), HANG + np.array([0, 0, R * 0.70])]
cord = tube(cap, lambda v: 0.0030 + 0 * v, up=(0, 1, 0))
YAW = math.radians(38)


def star_place(a, b):
    x, y = math.cos(YAW), math.sin(YAW)
    return HANG + np.stack([-a * x, a * y, b], axis=-1)


def star_edge(t):
    r = R * star_reach(math.pi / 2 - t, 0.47, 0.05)
    return r * np.cos(t), r * np.sin(t)


star = pillow(star_edge, star_place, 0.0125, edge=0.8)


def paint_star(c):
    a, b = c.a / R, c.b / R
    ang = np.arctan2(a, b)
    ridge = np.cos(5 * ang) * ease(np.hypot(a, b), 0.05, 0.5)
    base = mix(c.brushed(GOLD, 0.03), c.fill(srgb("ffe693")), ease(b + 0.35 * a, -0.4, 0.8) * 0.8)
    base = mix(base, c.fill(AMBER), ease(b, -0.2, -1.0) * 0.35)
    return base * (1 + 0.08 * ridge)[..., None], 0.0006 * ridge


def make():
    build("starfall-hat", [
        Part("cone", cone, 40, 0, (0, 0.50, 1, 1), paint_cone, grid_v=np.concatenate([np.linspace(0, 0.9, 32), [0.93, 0.955, 0.97, 0.985, 0.995, 1]]), even=0.5),
        Part("brim", brim, 60, 0, (0, 0.20, 1, 0.50), paint_brim, even=0.4,
             grid_v=[0, M_IN * 0.5, M_IN, M_UNDER, (M_UNDER + M_EDGE) / 2 - 0.02, M_EDGE - 0.05, M_EDGE - 0.02, M_EDGE, M_EDGE + 0.02, M_ROLL - 0.015, M_ROLL, M_ROLL + 0.03,
                     (M_ROLL + M_TOP) / 2 + 0.01, M_TOP, 1]),
        Part("sash", sash, 48, 0, (0, 0.10, 1, 0.20), paint_sash, grid_v=[0, 0.035, 0.10, 0.22, 0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.90, 0.965, 1], even=0.6),
        Part("clasp", clasp, 32, 0, (0, 0, 0.10, 0.10), paint_clasp, grid_v=[0.42, 0.5, 0.54, 0.58, 0.64, 0.72, 0.84, 1], ao=0.4, still=True),
        Part("star", star, 40, 0, (0.10, 0, 0.30, 0.10), paint_star, grid_v=[0, .15, .3, .4, .46, 0.5, .54, .6, .7, .85, 1], ao=0.4, even=0.3, still="star"),
        Part("cord", cord, 8, 8, (0.30, 0, 0.36, 0.10), lambda c: (c.brushed(GOLD, 0.03), 0), still="star"),
    ], fit=Fit(TILT, 0.007, 0.120, to=0.100, side=0.905, front=0.93, back=0.935, ahead=14.0))
