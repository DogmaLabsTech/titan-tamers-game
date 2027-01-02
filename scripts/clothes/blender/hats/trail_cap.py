"""The trail cap: six panels, a curved visor with rows of stitches, a round patch with two peaks and a star."""
from hat_kit import *

TEAL, DEEP, CREAM, ORANGE, INSIDE = map(srgb, ("1f8f92", "15686f", "f4e8cc", "ef8a3a", "d9c7a0"))
SUN, CORAL = map(srgb, ("f7c552", "e8683f"))  # the front panels; the visor
COLOURS = {  # its other colours (build_hats.py): this one becomes that one
    "berry": "1f8f92>7a2c6e 15686f>54204f f7c552>f2a3b8 e8683f>c23a6c ef8a3a>ffd9a0 eab94e>e58aa6 d9c7a0>e8c4cc",
    "forest": "1f8f92>2f6e48 15686f>204d36 f7c552>e6d6ac e8683f>9a5a2e ef8a3a>c98a45 eab94e>d6c392",
    "dusk": "1f8f92>2b2f63 15686f>1e2148 f7c552>7480c4 e8683f>f2a63c ef8a3a>ffd68a eab94e>626fb6 d9c7a0>b9bfdc",
}
TILT = 9.0
CROWN = [(0.0, 0.156), (0.55, 0.144), (0.90, 0.095), (1.02, 0.035), (1.035, 0.020), (1.055, 0.015), (1.075, 0.021), (1.085, 0.045),
         (1.060, 0.090), (0.945, 0.134), (0.72, 0.164), (0.38, 0.181), (0.0, 0.186)]
RIM = on_profile(CROWN, [(1.055, 0.015)])[0]


def panels(turn, r, z, v, full=0.018):
    out = ease(v, RIM, RIM + 0.1)
    # Each panel is a little full between its seams; the front stands up.
    r = r * (1 + full * out * np.sin(3 * turn) ** 2)
    front = ease(np.cos(turn), 0.2, 1.0)
    return r + 0.02 * front * bump(z, 0.115, 0.08) * out, z + 0.010 * front * bump(z, 0.115, 0.09) * out


crown = revolve(CROWN, panels, TILT)
smooth = revolve(CROWN, lambda *q: panels(*q, full=0.0), TILT)  # without the seams' dips: what lies on it


def paint_crown(c):
    t = c.turn
    long = c.sv
    k = np.round(t / (TAU / 6))
    off = (t - k * TAU / 6) * c.su / TAU
    front = np.abs(t) < TAU / 6
    base = np.where(front[..., None], c.brushed(SUN, 0.05), c.brushed(TEAL, 0.09))
    base = base * (1 + 0.10 * ease(c.v, RIM, 1.0) - 0.12 * ease(c.v, RIM + 0.10, RIM))[..., None]
    out = c.v > RIM
    far = c.v * long.mean()
    h = -0.0004 * groove(off, 0.004) * out
    thread = np.maximum(dashes(np.abs(off) - 0.0058, far), 0) * out * ease(c.v, 0.985, 0.95)
    hem = (c.v - RIM) * long
    thread = np.maximum(thread, dashes(hem - 0.012, t * c.su / TAU))
    # Eyelets
    for i in range(6):
        a = (i - 2.5) * TAU / 6
        d = np.hypot((np.mod(t - a + math.pi, TAU) - math.pi) * c.su / TAU, c.p[..., 2] - (HEAD_C[2] + 0.140 + 0.010 * math.cos(a)))
        d = np.where(out, d, 1)
        ring = bump(d, 0.0055, 0.0032)
        base = mix(base, c.fill(np.where(abs(a) < TAU / 6, 1, 1) * ORANGE), ease(ring, 0.1, 0.5))
        base = mix(base, c.fill(DEEP * 0.35), ease(d, 0.0036, 0.0026))
        h = h + 0.0009 * ring
    base = mix(base, base * 0.62, groove(off, 0.0035) * out)
    base = mix(base, np.where(front[..., None], c.fill(CORAL), c.fill(CREAM)), thread * 0.9)
    h = h + 0.0004 * thread
    band = c.brushed(INSIDE, 0.05)
    # The strap at the back: an opening under a stitched arch, closed by a tab with a brass slide.
    w, y = np.abs(np.abs(t) - math.pi) * c.su / TAU, (c.v - RIM) * long
    arch = 0.034 - np.hypot(w, np.maximum(y - 0.018, 0) * 1.0)
    base = mix(base, c.fill(DEEP * 0.30), ease(arch, 0.0, 0.002) * out)
    base = mix(base, c.fill(CREAM), dashes(arch + 0.006, np.arctan2(y - 0.018, w) * 0.038) * 0.9 * out)
    tab = ease(np.abs(y - 0.012), 0.0095, 0.0080) * ease(w, 0.040, 0.036)
    base = mix(base, c.brushed(CORAL, 0.05), tab * out)
    base = mix(base, c.fill(CREAM), dashes(np.abs(y - 0.012) - 0.0060, np.sign(np.sin(t)) * w + 1) * tab * 0.8 * out)
    slide = ease(np.maximum(np.abs(y - 0.012) - 0.0115, w - 0.0075), 0.0008, -0.0008) * ease(np.maximum(np.abs(y - 0.012) - 0.0080, w - 0.0042), -0.0008, 0.0008)
    base = mix(base, c.fill(srgb("eab94e")) * (0.8 + 0.4 * ease(y, 0.0, 0.025))[..., None], slide * out)
    h = h * (1 - ease(arch, -0.002, 0.002)) + 0.0006 * tab * out + 0.0006 * slide * out
    return np.where(out[..., None], base, band), h


LONG = 0.104


def visor_long(a):
    """How far the visor reaches out from the crown, a = -1 to 1 from end to end."""
    return LONG * np.clip(np.cos(np.clip(a, -1, 1) * math.pi / 2), 0, 1) ** 0.62


def visor_place(a, b):
    turn = np.clip(a, -1.05, 1.05) * math.radians(66)
    e = b + 0.5
    o = head_oval(turn) * (1.060 - 0.035 * np.abs(np.clip(a, -1, 1)) ** 6)  # its ends tuck in under the crown
    base = turned(np.stack([o * np.sin(turn), o * np.cos(turn), np.full_like(o, 0.027)], axis=-1) + HEAD_C, TILT, "x", HEAD_C)
    x = base[..., 0] * (1 + 0.10 * e)
    y = base[..., 1] - 0.012 + e * (visor_long(a) + 0.012)
    # The front edge is one clean arc, a little lower than where the visor leaves the crown.
    arc = VISOR_Z - 0.020 - (0.27 - np.sqrt(0.27 ** 2 - x ** 2))
    z = mix(base[..., 2], arc, e ** 1.3 * ease(visor_long(a) / LONG, 0.0, 0.85))
    return np.stack([x, y, z], axis=-1)


VISOR_Z = float(turned(np.array([[0, HEAD_R[0] * 1.06, 0.027]]) + HEAD_C, TILT, "x", HEAD_C)[0, 2])
_a = np.linspace(-1, 1, 801)
_far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(visor_place(_a, np.full(801, 0.45)), axis=0), axis=1))])


def visor(u, v):
    """Along the visor from end to end, and from the crown over the top to the front edge and back underneath."""
    a, back = 2 * np.asarray(u, float) - 1, 2 * np.asarray(v, float) - 1
    b = 0.5 - np.abs(back)
    e = 1e-4
    p = visor_place(a, b)
    n = unit(np.cross(visor_place(a + e, b) - visor_place(a - e, b), visor_place(a, b + e) - visor_place(a, b - e)))
    thick = 0.0034 * np.clip(np.abs(back) / 0.05, 0, 1) ** 0.5 * np.clip(1 - np.abs(a) ** 16, 0, 1) ** 0.5
    return p - n * (thick * np.sign(back))[..., None]


def paint_visor(c):
    a, back = 2 * c.u - 1, 2 * c.v - 1
    top = back < 0
    base = np.where(top[..., None], c.brushed(CORAL, 0.08), c.brushed(TEAL, 0.06))
    room = visor_long(a) + 0.012
    in_from_edge = np.abs(back) * room  # metres
    far = np.interp(a, _a, _far)
    thread, quilt = 0, 0
    for i in range(5):
        d = 0.012 + 0.0145 * i
        on = ease(room, d + 0.006, d + 0.022)
        thread = np.maximum(thread, dashes(in_from_edge - d, far, 0.0013, 0.0075, 0.0045) * on)
        quilt = np.maximum(quilt, groove(in_from_edge - d, 0.008) * on)
    base = base * np.where(top, 1 - 0.13 * quilt, 1)[..., None]
    base = mix(base, c.fill(CREAM), thread * 0.8 * top)
    # the rolled edge
    base = mix(base, c.fill(CORAL * 0.62), ease(in_from_edge, 0.0046, 0.0032))
    return base, np.where(top, 0.0003 * thread - 0.0003 * quilt, 0.0)


def star(a, b, size, inner=0.46):
    """How far inside a five-pointed star a spot is, about (over 0 inside)."""
    ang = np.abs(np.mod(np.arctan2(a, b) + math.pi / 5, TAU / 5) - math.pi / 5)
    bx, by = inner * math.cos(math.pi / 5) - 1, inner * math.sin(math.pi / 5)
    edge = by / (np.cos(ang) * by - np.sin(ang) * bx)
    return size * edge - np.hypot(a, b)


def front_at(a, b, up=0.088, out=0.0012):
    """A spot on the crown's front, a metres to the viewer's right and b up from `up`."""
    turn = a / 0.186
    v = np.interp(up + b, HEIGHTS, SPOTS)
    p = smooth(turn / TAU + 0.5, v)
    n, _, _ = facing(smooth, turn / TAU + 0.5, v)
    return p + n * out


SPOTS = np.linspace(RIM + 0.02, 0.93, 80)
HEIGHTS = smooth(np.full(80, 0.5), SPOTS)[:, 2] - HEAD_C[2]
patch = pillow(lambda t: (0.037 * np.cos(t), 0.037 * np.sin(t)), front_at, 0.0028, edge=0.25)


def paint_patch(c):
    a, b = c.a / 0.037, c.b / 0.037
    d = np.hypot(a, b)
    sky = mix(srgb("2a6f95"), srgb("f6b45a"), ease(b, 0.75, -0.35))
    far = np.minimum(np.abs(a + 0.30) * 1.35 - 0.36, 9)
    peak1 = 0.42 - np.abs(a + 0.24) * 1.25
    peak2 = 0.10 - np.abs(a - 0.36) * 1.15
    base = np.array(sky)
    base = mix(base, c.fill(srgb("2d4f73")), ease(peak1 - b, -0.02, 0.02))
    snow = 0.16 + 0.06 * np.sin(a * 24)
    base = mix(base, c.fill(CREAM), ease(peak1 - b, -0.02, 0.02) * ease(b, snow - 0.02, snow + 0.02))
    base = mix(base, c.fill(srgb("1d6f63")), ease(peak2 - b, -0.02, 0.02))
    base = mix(base, c.fill(srgb("164e4d")), ease(-0.36 + 0.06 * np.sin(a * 5) - b, -0.02, 0.02))
    shine = star(a - 0.34, b - 0.36, 0.33)
    base = mix(base, c.fill(srgb("fff3c4")), ease(shine, -0.015, 0.015))
    ring = ease(d, 0.83, 0.87)
    base = mix(base, c.fill(ORANGE), ring)
    # threads
    grain = np.sin((a * 0.5 + b) * 95) * 0.5 + 0.5
    whip = np.sin(np.arctan2(a, b) * 60) * 0.5 + 0.5
    g = np.where(d > 0.85, whip, grain)
    base = base * (0.93 + 0.10 * g)[..., None]
    return base, 0.0003 * g + 0.0009 * ring + 0.0004 * ease(shine, -0.03, 0.03) + 0.0003 * ease(peak1 - b, -0.03, 0.03)


TOP = crown(np.array([0.5]), np.array([1.0]))[0]


def button_place(a, b):
    p = np.stack([a, b, np.zeros_like(a)], axis=-1)
    return turned(p, TILT) + TOP + np.array([0, 0, -0.001])


button = pillow(lambda t: (0.0125 * np.cos(t), 0.0125 * np.sin(t)), button_place, 0.008, edge=0.9)


def rows():
    marks = on_profile(CROWN, [(0.55, 0.144), (0.90, 0.095), (1.02, 0.035), (1.055, 0.015), (1.075, 0.021)])
    return [0, *marks[:3], (marks[2] + marks[3]) / 2, marks[3], marks[4], *np.linspace(marks[4], 1, 14)[1:]]


def make():
    ring = [0, 0.12, 0.24, 0.35, 0.43, 0.475, 0.49, 0.5, 0.51, 0.525, 0.57, 0.65, 0.76, 0.88, 1]
    build("trail-cap", [
        Part("crown", crown, 48, 0, (0, 0.52, 1, 1), paint_crown, grid_v=rows()),
        Part("visor", visor, 40, 0, (0, 0.20, 0.72, 0.52), paint_visor, grid_v=ring),
        Part("patch", patch, 32, 0, (0.74, 0.20, 1, 0.52), paint_patch, grid_v=[0.4, 0.5, 0.56, 0.66, 0.8, 1], ao=0.5, even=0.5, still=True),
        Part("button", button, 14, 0, (0, 0.10, 0.1, 0.2), lambda c: (c.brushed(CORAL, 0.05), 0), grid_v=[0.3, 0.5, 0.6, 0.75, 1], still=True),
    ], fit=Fit(TILT, 0.015, 0.186, to=0.162, side=0.915, front=0.935, back=0.94, ahead=16.0))
