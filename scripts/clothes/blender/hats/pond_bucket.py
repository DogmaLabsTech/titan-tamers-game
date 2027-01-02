"""The pond bucket: a soft canvas bucket hat with a sloping stitched brim, eyelets, and a patch with a lily pad in flower."""
from hat_kit import *

MOSS, FOREST, SAND, CORAL, INSIDE = map(srgb, ("5f9c48", "3d6e3a", "f2dbac", "f0705a", "5c4a30"))
COLOURS = {  # its other colours (build_hats.py): this one becomes that one
    "lake": "5f9c48>3f88bd 3d6e3a>28597f f0705a>ffbf4a 5c4a30>2f4456",
    "rose": "5f9c48>de7f98 3d6e3a>a84d6a f0705a>3f9d93 5c4a30>5c3440",
    "sunny": "5f9c48>efb63e 3d6e3a>bd7a22 f0705a>2f8d9c 5c4a30>5c4320",
}
TILT = 9.0
CROWN = [(0.0, 0.160), (0.55, 0.152), (0.86, 0.118), (1.00, 0.050), (1.035, 0.024), (1.055, 0.017), (1.076, 0.024), (1.090, 0.050), (1.068, 0.095),
         (1.005, 0.135), (0.895, 0.165), (0.70, 0.185), (0.36, 0.200), (0.12, 0.2045), (0.0, 0.205)]
RIM, SEAM = on_profile(CROWN, [(1.055, 0.017), (0.900, 0.164)])
BRIM = [(1.045, 0.036), (1.060, 0.024), (1.13, 0.008), (1.26, -0.014), (1.375, -0.031), (1.405, -0.034), (1.412, -0.028), (1.396, -0.022), (1.28, -0.003), (1.14, 0.020),
        (1.085, 0.033), (1.060, 0.045)]
EDGE = on_profile(BRIM, [(1.412, -0.029)])[0]

# The broad dents of soft cloth: (which way round, how high, how wide each way, how deep in shares of r)
DENTS = [(0.95, 0.142, 0.70, 0.062, 0.070), (-1.95, 0.150, 0.75, 0.066, 0.085), (2.65, 0.120, 0.70, 0.060, 0.070), (-1.02, 0.085, 0.42, 0.050, 0.030)]
# Folds drawn in the paint: (from: way round, height; to: way round, height; how wide, how dark)
FOLDS = [(0.62, 0.150, 1.25, 0.085, 0.012, 0.20), (1.10, 0.158, 1.62, 0.120, 0.010, 0.15), (-1.55, 0.160, -2.10, 0.100, 0.012, 0.20), (-2.15, 0.160, -2.60, 0.125, 0.010, 0.15),
         (2.35, 0.150, 2.95, 0.100, 0.012, 0.18), (-0.80, 0.060, -1.25, 0.085, 0.010, 0.16)]


def round_off(a):
    return np.mod(a + math.pi, TAU) - math.pi


def dent(turn, z):
    out = 0.0
    for a, h, w, t, deep in DENTS:
        out = out + deep * bump(np.hypot(round_off(turn - a) / w, (z - h) / t), 0, 1)
    return out


def soft(turn, r, z, v, seam=1.0):
    out = ease(v, RIM + 0.02, RIM + 0.12)
    r = r * (1 - dent(turn, z) * out) + 0.006 * np.sin(2 * turn + 0.7) * out * bump(z, 0.12, 0.09)
    # The top is never quite level: it sinks a little, more to one side (level in its very middle, where all the rows meet).
    top = ease(z, 0.150, 0.200) * out
    z = z - top * 0.009 * bump(r, 0, 0.78) * (1 + 0.5 * np.cos(turn - 2.2) * ease(r, 0.02, 0.45)) + top * 0.006 * np.cos(turn - 0.6) * ease(r, 0.02, 0.8)
    return r, z


crown = revolve(CROWN, soft, TILT)


def strokes(turn, z):
    """The broad folds: dark in the fold, a light lip under it."""
    out = 0.0
    for a0, z0, a1, z1, wide, dark in FOLDS:
        x, y = round_off(turn - a0) * 0.18, z - z0
        dx, dy = round_off(a1 - a0) * 0.18, z1 - z0
        long = math.hypot(dx, dy)
        s = (x * dx + y * dy) / long ** 2
        bow = (x * dy - y * dx) / long + 0.008 * np.sin(np.clip(s, 0, 1) * math.pi)
        w = wide * (0.35 + 0.65 * np.sin(np.clip(s, 0, 1) * math.pi))
        end = ease(s, -0.05, 0.30) * ease(s, 1.05, 0.55)
        out = out + dark * end * (np.exp(-np.maximum(bow, 0) ** 2 / (0.6 * w ** 2)) * np.exp(-np.minimum(bow, 0) ** 2 / (0.05 * w ** 2)) - 0.45 * np.exp(-((bow + 0.7 * w) / (0.45 * w)) ** 2))
    return out


def droop(turn, r, z, v):
    e = np.clip((r - 1.08) / 0.33, 0, 1)
    wave = 0.0100 * np.sin(2 * turn + 2.3) + 0.0085 * np.sin(3 * turn - 0.5) + 0.0035 * np.sin(5 * turn + 1.0)
    lift = 0.012 * ease(np.cos(turn), 0.1, 1.0)  # clear of the eyes in front
    return r + e * 0.035 * np.sin(3 * turn + 1.1), z + e ** 1.4 * (wave + lift)


brim = revolve(BRIM, droop, TILT)


def canvas(c, colour, much=0.08):
    """Painted canvas: soft patches, a little stronger than on thin cloth."""
    return c.brushed(colour, much)


def paint_crown(c):
    t = c.turn
    out = c.v > RIM
    L = c.sv.mean()
    base = canvas(c, MOSS)
    z = c.p[..., 2] - HEAD_C[2]
    base = base * (1 + 0.13 * ease(c.v, RIM, 1.0) - 0.14 * ease(c.v, RIM + 0.12, RIM))[..., None]
    base = base * (1 - (1.8 * dent(t, z) + 1.7 * strokes(t, z)) * ease(c.v, RIM + 0.02, RIM + 0.12))[..., None]
    far = t * c.su / TAU
    off = (c.v - SEAM) * L
    # The ring where the top is sewn on: a dip, two full lips and a row of stitches on either side.
    h = -0.0013 * groove(off, 0.0040) + 0.0010 * bump(np.abs(off), 0.0050, 0.0050)
    base = mix(base, base * 0.55, groove(off, 0.0038))
    thread = np.maximum(dashes(off - 0.0072, far), dashes(off + 0.0072, far))
    # Side seams, below the ring only
    for a in (-math.pi / 2 - 0.12, math.pi / 2 + 0.12):
        s = round_off(t - a) * c.su / TAU
        low = (off < 0) & out
        base = mix(base, base * 0.62, groove(s, 0.0034) * low)
        h = h + (-0.0010 * groove(s, 0.0036) + 0.0007 * bump(np.abs(s), 0.0045, 0.0045)) * low
        thread = np.maximum(thread, dashes(np.abs(s) - 0.0060, c.v * L) * (off < -0.010) * out)
    # Two metal eyelets each side
    for a in (-1.82, -1.32, 1.32, 1.82):
        dx, dy = round_off(t - a) * c.su / TAU, off + 0.062
        d = np.where(out, np.hypot(dx, dy), 1)
        ring = bump(d, 0.0068, 0.0040)
        base = mix(base, base * 0.55, ease(d, 0.0125, 0.0090))
        shine = 0.62 + 0.55 * ease((dy - dx * 0.5) / 0.0068, -0.9, 0.9) + 0.5 * bump(d, 0.0068, 0.0016) * ease(dy, 0, 0.004)
        base = mix(base, c.fill(srgb("d9b365")) * shine[..., None], ease(d, 0.0104, 0.0092))
        base = mix(base, c.fill(srgb("2c3a22")), ease(d, 0.0046, 0.0036))
        thread = thread * ease(d, 0.012, 0.014)
        h = h + 0.0014 * ring
    base = mix(base, c.fill(SAND), thread * 0.92 * out)
    h = (h + 0.0004 * thread) * out
    return np.where(out[..., None], base, c.brushed(INSIDE, 0.05)), h


def paint_brim(c):
    top = c.v > EDGE
    L = c.sv.mean()
    away = np.where(top, c.v - EDGE, EDGE - c.v) * L  # metres in from the edge
    far = c.turn * c.su / TAU
    base = np.where(top[..., None], canvas(c, MOSS), c.brushed(SAND, 0.05))
    base = base * np.where(top, 1.05 - 0.14 * ease(away, 0.030, 0.062), 1.0)[..., None]
    thread, h = 0.0, 0.0
    for i in range(3):
        off = away - 0.0170 - i * 0.0150
        thread = np.maximum(thread, dashes(off, far + i * 0.0060, 0.0017, 0.0100, 0.0060))
        h = h - 0.0006 * groove(off, 0.0066)
        base = base * (1 - 0.13 * groove(off, 0.0078))[..., None]
    base = mix(base, np.where(top[..., None], c.fill(SAND), c.fill(srgb("c79a5c"))), thread * np.where(top, 0.92, 0.75))
    # The bound edge
    bind = ease(away, 0.0086, 0.0076)
    base = mix(base, base * 0.6, bump(away, 0.0088, 0.0022))
    base = mix(base, c.brushed(CORAL, 0.05), bind)
    return base, h + 0.0004 * thread + 0.0007 * bind


R = 0.043
AT = -0.40  # the patch sits a little to one side
SPOTS = np.linspace(RIM + 0.02, 0.93, 80)
HEIGHTS = crown(np.full(80, 0.5 + AT / TAU), SPOTS)[:, 2] - HEAD_C[2]


def patch_place(a, b, up=0.102, out=0.0012):
    q = turned(np.stack([a, b, np.zeros_like(a)], -1), -7, "z")  # sewn on by hand, a bit askew
    a, b = q[..., 0], q[..., 1]
    u = 0.5 + (AT + a / 0.180) / TAU
    v = np.interp(up + b, HEIGHTS, SPOTS)
    n, _, _ = facing(crown, u, v)
    return crown(u, v) + n * out


def patch_edge(t):
    c, s = np.cos(t), np.sin(t)
    k = 1.0 / (np.abs(c) ** 3.0 + np.abs(s) ** 3.0) ** (1 / 3.0)
    return R * k * c, R * k * s


patch = pillow(patch_edge, patch_place, 0.0030, edge=0.25)


def paint_patch(c):
    a, b = c.a / R, c.b / R
    d = (np.abs(a) ** 3 + np.abs(b) ** 3) ** (1 / 3)
    ink = c.fill
    base = mix(ink(srgb("2f9fc0")), ink(srgb("6fcbd8")), ease(b, -0.8, 0.8))
    # the lily pad: one round leaf with a notch
    pa, pb = a, b + 0.06
    ang, far = np.arctan2(pb, pa), np.hypot(pa, pb)
    notch = far * (np.abs(round_off(ang + 0.95)) - 0.22)
    pad = np.minimum(0.80 - far, notch)
    base = mix(base, ink(srgb("1d6f93")), 0.55 * ease(np.minimum(0.82 - np.hypot(pa - 0.03, pb + 0.07), 1), -0.02, 0.03))
    base = mix(base, mix(ink(srgb("2f7d3a")), ink(srgb("4fa345")), ease(pb, -0.6, 0.6)), ease(pad, -0.015, 0.02))
    # the flower: five fat petals, seen from above
    fa, fb = a / 1.22, (b + 0.03) / 1.22
    ang, far = np.arctan2(fa, fb), np.hypot(fa, fb)
    k = np.abs(round_off(ang * 5) / 5)  # from the middle of the nearest petal
    x, y = far * np.sin(k), far * np.cos(k) - 0.335
    inside = 1 - np.sqrt((x / 0.205) ** 2 + (y / 0.265) ** 2)
    on = ease(inside, -0.03, 0.05)
    petal = mix(ink(srgb("ff8f86")), ink(srgb("fff1ea")), ease(far, 0.16, 0.50))
    petal = mix(petal, ink(srgb("e8685f")), 0.55 * ease(inside, 0.16, 0.0))
    base = mix(base, petal, on)
    lift = on
    heart = ease(far, 0.185, 0.155)
    base = mix(base, ink(srgb("ffc93c")), heart)
    lift = np.maximum(lift, heart * 1.6)
    ring = ease(d, 0.84, 0.88)
    base = mix(base, ink(CORAL), ring)
    whip = np.sin(np.arctan2(a, b) * 56) * 0.5 + 0.5
    grain = np.sin((a * 0.5 + b) * 85) * 0.5 + 0.5
    g = np.where(d > 0.86, whip, grain)
    base = base * (0.93 + 0.10 * g)[..., None]
    return base, 0.0003 * g + 0.0009 * ring + 0.0004 * lift


TOP = crown(np.array([0.5]), np.array([1.0]))[0]


def button_place(a, b):
    return turned(np.stack([a, b, np.zeros_like(a)], axis=-1), TILT) + TOP + np.array([0, 0, -0.0012])


button = pillow(lambda t: (0.0120 * np.cos(t), 0.0120 * np.sin(t)), button_place, 0.0062, edge=0.9)


def make():
    m = on_profile(CROWN, [(0.55, 0.152), (0.86, 0.118), (1.00, 0.050), (1.055, 0.017), (1.076, 0.024)])
    up = np.linspace(m[4], SEAM, 7)[1:-1]
    e = np.array([0.0, 0.10, 0.25, 0.45, 0.70, 0.88, 0.96, 1.0]) * EDGE
    f = EDGE + (1 - EDGE) * np.array([0.04, 0.12, 0.30, 0.55, 0.75, 0.88, 1.0])
    build("pond-bucket", [
        Part("crown", crown, 60, 0, (0, 0.50, 1, 1), paint_crown, grid_v=[0, *m, *up, SEAM - 0.012, SEAM, SEAM + 0.012, *np.linspace(SEAM, 1, 7)[1:]], even=0.5),
        Part("brim", brim, 72, 0, (0, 0.20, 1, 0.50), paint_brim, grid_v=[*e, *f], even=0.6),
        Part("patch", patch, 36, 0, (0, 0.0, 0.20, 0.20), paint_patch, grid_v=[0.4, 0.5, 0.56, 0.66, 0.8, 1], ao=0.5, still=True),
        Part("button", button, 16, 0, (0.22, 0.0, 0.32, 0.10), lambda c: (c.brushed(CORAL, 0.05), 0), grid_v=[0.3, 0.5, 0.6, 0.75, 1], still=True),
    ], fit=Fit(TILT, 0.017, 0.205, to=0.165, side=0.91, front=0.93, back=0.94, dip=0.75, ahead=14.0))
