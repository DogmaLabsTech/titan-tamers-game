"""Driplet's shapes as smooth fields, for build_driplet.py: the raindrop, its flippers and the splash round its point.

Only numbers in here (numpy, no Blender), so a shape can be looked at without a build. Metres; the front faces -Y, the
ground is z 0, +X is its own left; angles go round from the front (0) towards its own left (+90 is +X, 180 the back).
"""

import math

import numpy as np

# A field takes an (n, 3) array of points and gives each one's distance to a surface, negative inside.
class Curve:
    """A smooth curve through (x, y) knots, going on straight past its ends."""

    def __init__(self, knots: list):
        self.x, self.y = (np.array(c, dtype=float) for c in zip(*knots))
        self.m = np.gradient(self.y, self.x)

    def at(self, x: np.ndarray) -> tuple:
        """(value, slope) at each x."""
        i = np.clip(np.searchsorted(self.x, x) - 1, 0, len(self.x) - 2)
        h = self.x[i + 1] - self.x[i]
        u = np.clip((x - self.x[i]) / h, 0.0, 1.0)
        y0, y1, m0, m1 = self.y[i], self.y[i + 1], self.m[i] * h, self.m[i + 1] * h
        y = (2 * u ** 3 - 3 * u ** 2 + 1) * y0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (3 * u ** 2 - 2 * u ** 3) * y1 + (u ** 3 - u ** 2) * m1
        dy = ((6 * u ** 2 - 6 * u) * (y0 - y1) + (3 * u ** 2 - 4 * u + 1) * m0 + (3 * u ** 2 - 2 * u) * m1) / h
        past = x - np.clip(x, self.x[0], self.x[-1])
        return y + past * dy, dy


def ease(lo: float, hi: float, x: np.ndarray) -> np.ndarray:
    """0 at lo, 1 at hi, soft at both ends."""
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def melt(a: np.ndarray, b: np.ndarray, soft) -> np.ndarray:
    """Two shapes run together, the seam filled `soft` metres wide."""
    h = np.clip(0.5 + 0.5 * (b - a) / soft, 0.0, 1.0)
    return b * (1 - h) + a * h - soft * h * (1 - h)


def bumps(theta: np.ndarray, base: float, at: list) -> np.ndarray:
    """A value round the splash: `base` plus soft bumps (degrees from the front towards its own left, height, half width)."""
    out = np.full(np.shape(theta), base, dtype=float)
    for deg, height, half in at:
        d = (theta - math.radians(deg) + math.pi) % math.tau - math.pi
        out = out + height * np.exp(-(d / math.radians(half)) ** 2)
    return out


def tube(p: np.ndarray, path: list, radii: list, steps: int = 18) -> np.ndarray:
    """The distance to a rope along a smooth path through the points, its radius going through `radii`."""
    share = np.linspace(0.0, 1.0, len(path))
    t = np.linspace(0.0, 1.0, steps + 1)
    line = np.stack([Curve(list(zip(share, [q[i] for q in path]))).at(t)[0] for i in range(3)], axis=1)
    thick = Curve(list(zip(np.linspace(0.0, 1.0, len(radii)), radii))).at(t)[0]
    best = np.full(len(p), np.inf)
    for a, b, ra, rb in zip(line, line[1:], thick, thick[1:]):
        ab = b - a
        u = np.clip((p - a) @ ab / (ab @ ab), 0.0, 1.0)
        best = np.minimum(best, np.linalg.norm(p - a - u[:, None] * ab, axis=1) - (ra + (rb - ra) * u))
    return best


# The raindrop: its half width at each height (squared below, which keeps both its ends round).
PROFILE = [(0.055, 0.0), (0.075, 0.112), (0.11, 0.181), (0.16, 0.234), (0.215, 0.264), (0.27, 0.275), (0.33, 0.272), (0.39, 0.253),
           (0.44, 0.224), (0.49, 0.188), (0.54, 0.154), (0.59, 0.123), (0.64, 0.093), (0.685, 0.067), (0.727, 0.0435), (0.757, 0.0255), (0.774, 0.0)]
WIDTH2 = Curve([(z, r * r) for z, r in PROFILE])
DEEP = 0.94  # how deep the drop is from front to back, a share of its width


def lean(z) -> tuple:
    """Where the drop's middle runs at a height: straight up, then the point leans to its own left and back."""
    s = np.clip((z - 0.47) / 0.30, 0.0, 1.3)
    return 0.048 * s ** 2.2, 0.032 * s ** 2


def drop(p: np.ndarray) -> np.ndarray:
    ox, oy = lean(p[:, 2])
    rho2 = (p[:, 0] - ox) ** 2 + ((p[:, 1] - oy) / DEEP) ** 2
    wide2, slope = WIDTH2.at(p[:, 2])
    return (rho2 - wide2) / np.sqrt(4 * rho2 + slope ** 2 + 1e-4)


def skin_at(theta: np.ndarray, z: np.ndarray) -> np.ndarray:
    """How far from the upright axis the drop's skin is, at an angle (0 the front, + its own left) and a height."""
    wide2, _ = WIDTH2.at(z)
    return np.sqrt(np.maximum(wide2, 1e-6) / (np.sin(theta) ** 2 + (np.cos(theta) / DEEP) ** 2))


# The two edges rise and fall separately. The deepest scallop sits off to one side of the face.
FOOT = [(-56, -0.024, 15), (-6, -0.014, 22), (45, -0.022, 13), (67, -0.034, 13), (123, -0.036, 22), (173, -0.015, 17), (-139, -0.036, 19), (-98, -0.012, 13)]
LIP = [(-62, 0.008, 21), (5, -0.030, 19), (26, 0.011, 9), (41, -0.026, 13), (59, -0.015, 11), (91, 0.012, 20), (118, -0.017, 17), (163, -0.024, 21), (-128, -0.022, 20)]

# The whole splash is caught leaning: lower by this towards its own left and front, higher by it on the other side (m).
SLOSH = 0.022
# Drips running down the skin from its lower edge, no two as long: degrees round, how far (m), how thick. The front's stays clear of the brows.
DRIPS = [(-7, 0.014, 0.0250), (66, 0.050, 0.0240), (-60, 0.036, 0.0220), (158, 0.058, 0.0250), (-120, 0.022, 0.0230)]


def slosh(theta):
    return SLOSH * np.cos(theta - math.radians(40))


def wall_at(theta: np.ndarray) -> tuple:
    """Bottom, middle and top of the roll, each (radius from the axis, height)."""
    low, high = bumps(theta, 0.475, FOOT) - slosh(theta), bumps(theta, 0.550, LIP) - slosh(theta)
    foot = skin_at(theta, 0.7 * low + 0.3 * 0.474) + 0.003
    lip = skin_at(theta, high - 0.035) + 0.016 + 0.006 * np.sin(5 * theta + 0.4)
    return (foot, low), ((foot + lip) / 2, (low + high) / 2), (lip, high)


def round_the_axis(theta: float, out: float, up: float, side: float = 0.0) -> np.ndarray:
    return np.array((math.sin(theta) * out + math.cos(theta) * side, -math.cos(theta) * out + math.sin(theta) * side, up))


# A wave is a ribbon with rounded edges. Each row gives distance out, height, sideways
# drift round the roll, full width along the roll and full thickness, all in metres.
WAVES = [
    (-84, [(0.166, 0.535, 0.000, 0.112, 0.042),
           (0.192, 0.585, 0.001, 0.094, 0.042),
           (0.214, 0.634, -0.002, 0.076, 0.042),
           (0.234, 0.676, -0.012, 0.064, 0.042),
           (0.250, 0.702, -0.034, 0.056, 0.041),
           (0.263, 0.699, -0.058, 0.054, 0.046)]),  # curls to the side: the underside of a tip hanging out would be a dark patch
    (73, [(0.163, 0.535, 0.000, 0.112, 0.042),
          (0.195, 0.594, 0.002, 0.096, 0.042),
          (0.219, 0.640, 0.013, 0.076, 0.042),
          (0.249, 0.686, 0.030, 0.062, 0.042),
          (0.284, 0.703, 0.048, 0.054, 0.041),
          (0.306, 0.690, 0.060, 0.053, 0.046)]),
    (-171, [(0.158, 0.533, 0.000, 0.114, 0.042),
            (0.174, 0.566, 0.005, 0.092, 0.042),
            (0.187, 0.590, 0.014, 0.062, 0.038),
            (0.200, 0.606, 0.026, 0.042, 0.032)]),
    (152, [(0.164, 0.524, 0.000, 0.114, 0.042),
           (0.180, 0.555, 0.010, 0.088, 0.040),
           (0.191, 0.574, 0.022, 0.058, 0.036),
           (0.200, 0.585, 0.034, 0.040, 0.031)]),  # the short ones run out to a soft peak: a curled end looks like a knob
    (46, [(0.182, 0.500, 0.000, 0.112, 0.042),
          (0.203, 0.531, 0.010, 0.088, 0.040),
          (0.219, 0.552, 0.020, 0.060, 0.036),
          (0.231, 0.564, 0.030, 0.042, 0.031)]),
    (-29, [(0.158, 0.528, 0.000, 0.100, 0.042),
           (0.168, 0.562, 0.011, 0.072, 0.038),
           (0.178, 0.581, 0.022, 0.046, 0.031)]),
]


# The two big ones have a bone each, so that they whip: its name, and which wave.
TONGUES = {"tongue.R": 0, "tongue.L": 1}


def tongue_line(which: int) -> np.ndarray:
    """The middle line of a wave, as points from its foot to its end."""
    deg, knots = WAVES[which]
    angle = math.radians(deg)
    return np.array([round_the_axis(angle, x, z - float(slosh(angle)), s) for x, z, s, _, _ in knots])


def wave_path(knots: list) -> np.ndarray:
    """Sample the curved centre line and the strip's half width and radius along it."""
    t = np.linspace(0, len(knots) - 1, 4 * (len(knots) - 1) + 1)
    path = np.stack([Curve(list(enumerate(column))).at(t)[0] for column in zip(*knots)], axis=1)
    # Leave room for the round edges on both sides of the strip.
    path[:, 3] = (path[:, 3] - path[:, 4]) / 2
    path[:, 4] /= 2
    return path


def wave_field(out: np.ndarray, z: np.ndarray, side: np.ndarray, path: np.ndarray) -> np.ndarray:
    """Sweep a rounded strip up the wall and over its crest in the radial plane."""
    best = np.full(len(out), np.inf)
    for a, b in zip(path, path[1:]):
        x, y, s = out - a[0], z - a[1], side - a[2]
        dx, dy, ds, dw, dr = b - a
        length2 = dx * dx + dy * dy
        dot = x * dx + y * dy
        u = np.clip(dot / length2, 0, 1)
        # Beyond an edge, project onto that sloping edge instead of the strip's face.
        offset = s - u * ds
        edge = np.copysign(1.0, offset)
        slope = ds + edge * dw
        across = s - edge * a[3]
        outside = np.abs(offset) > a[3] + u * dw
        u = np.where(outside, np.clip((dot + across * slope) / (length2 + slope ** 2), 0, 1), u)
        gap = np.where(outside, across - u * slope, 0)
        distance = np.sqrt((x - u * dx) ** 2 + (y - u * dy) ** 2 + gap ** 2)
        best = np.minimum(best, distance - (a[4] + u * dr))
    return best


def splash_field(p: np.ndarray) -> np.ndarray:
    theta = np.arctan2(p[:, 0], -p[:, 1])
    rho, z = np.hypot(p[:, 0], p[:, 1]), p[:, 2]
    (foot, low), _, (lip, high) = wall_at(theta)

    # A rounded cross section laid along the slope of the head, from the lower scallops to the crest.
    # Thin at the crest and thinner at the foot than in the middle, and never even: a fat round edge looks like icing.
    r = 0.020 + 0.003 * np.sin(3 * theta + 0.7) + 0.002 * np.sin(7 * theta)
    x, y = rho - foot, z - low - r
    dx, dy = lip - foot, melt(high - low - 2 * r, np.full_like(r, 0.022), -0.02)
    t = np.clip((x * dx + y * dy) / (dx * dx + dy * dy), 0.0, 1.0)
    d = np.hypot(x - t * dx, y - t * dy) - r - 0.005 * np.sin(math.pi * t) ** 2

    # Close the middle deep inside the drop so the skin has no hole through it.
    core = np.hypot(np.maximum(rho - 0.121, 0), z - 0.514) - 0.039
    d = melt(d, core, 0.041)
    for deg, knots in WAVES:
        angle = math.radians(deg)
        path = wave_path(knots)
        path[:, 1] -= slosh(angle)
        out = p @ round_the_axis(angle, 1, 0)
        side = p @ round_the_axis(angle, 0, 0, 1)
        # Only evaluate strips close enough to affect the blend, including their rounded edges.
        soft = 0.046
        margin = d + soft + path[:, 4].max()
        x, y, s, w, _ = path.T
        near = ((out > x.min() - margin) & (out < x.max() + margin)
                & (z > y.min() - margin) & (z < y.max() + margin)
                & (side > (s - w).min() - margin) & (side < (s + w).max() + margin))
        d[near] = melt(d[near], wave_field(out[near], z[near], side[near], path), soft)
    for deg, long_, thick in DRIPS:
        angle = np.array([math.radians(deg)])
        top = float(wall_at(angle)[0][1][0])
        path = [round_the_axis(float(angle[0]), float(skin_at(angle, np.array([z_]))[0]) - 0.011, z_) for z_ in (top + 0.03, top - 0.4 * long_, top - long_)]
        near = np.linalg.norm(p - path[1], axis=1) < 0.12
        d[near] = melt(d[near], tube(p[near], path, [1.25 * thick, 1.08 * thick, thick], steps=8), 0.045)
    return d


def arm_level(p: np.ndarray) -> tuple:
    """Where on the splash's arms each point is: (1 on an arm, 0 on the roll; how far up it, 0 to 1; how far from its middle
    line, 1 at its side edge). The paint runs up the arms along this, so that they rise out of the roll as one water."""
    on, along, across = np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p))
    for deg, knots in WAVES:
        angle = math.radians(deg)
        path = wave_path(knots)
        path[:, 1] -= slosh(angle)
        q = np.stack([p @ round_the_axis(angle, 1, 0), p[:, 2], p @ round_the_axis(angle, 0, 0, 1)], axis=1)
        near = ease(0.030, 0.006, wave_field(q[:, 0], q[:, 1], q[:, 2], path))
        fine = np.stack([np.interp(np.linspace(0, len(path) - 1, 200), np.arange(len(path)), column) for column in path.T], axis=1)
        nearest = [np.argmin((some[:, None, 0] - fine[None, :, 0]) ** 2 + (some[:, None, 1] - fine[None, :, 1]) ** 2, axis=1)
                   for some in np.array_split(q, len(q) // 50000 + 1)]  # in pieces: a big picture's points at once take gigabytes
        line = fine[np.concatenate(nearest)]
        top = float(wall_at(np.array([angle]))[2][1][0])
        best = near > on
        on = np.where(best, near, on)
        along = np.where(best, np.clip((q[:, 1] - top) / (path[:, 1].max() - top), 0.0, 1.0), along)
        across = np.where(best, np.abs(q[:, 2] - line[:, 2]) / (line[:, 3] + line[:, 4]), across)
    return on, along, across


def splash_level(p: np.ndarray) -> tuple:
    """(angle round the splash, how far up it: 0 at its foot, 1 at its lip, more on an arm) of each point."""
    theta = np.arctan2(p[:, 0], -p[:, 1])
    (_, low), _, (_, high) = wall_at(theta)
    return theta, (p[:, 2] - low) / (high - low)


def flipper_field(p: np.ndarray) -> np.ndarray:
    """A pair of flattened paddles, narrow where they join the drop and curling out at the ends."""
    x, z = np.abs(p[:, 0]) - 0.235, p[:, 2] - 0.300
    along, across = 0.522 * x - 0.853 * z, 0.853 * x + 0.522 * z
    t = along / 0.14
    across += 0.009 - 0.020 * (t - 0.65) ** 2
    depth = p[:, 1] + 0.045 + 0.027 * t
    width = np.maximum(0.025, 0.031 + 0.024 * t)
    a, b, c = (along - 0.085) / 0.100, across / width, depth / (0.79 * width)
    # Convert the stretched ellipsoid back to metres, even along its thin edge.
    length = np.sqrt(a * a + b * b + c * c)
    slope = np.sqrt((a / 0.100) ** 2 + (b / width) ** 2 + (c / (0.79 * width)) ** 2)
    return (length - 1) * np.maximum(length, 0.1) / np.maximum(slope, 2.0)


# Two of them hang free beside the big arms, as on the card (HANGING: which, where, the arm's end it comes off when it fills up again, and its size). At rest they too lie inside the
# splash, so the model is one piece; every move holds them out (build_driplet.py, fly_drops).
DROP_HOMES = [(-0.167, -0.047, 0.547, 0.023), (-0.075, -0.147, 0.536, 0.019), (0.157, -0.045, 0.517, 0.024),
              (0.163, -0.109, 0.495, 0.021), (0.137, 0.101, 0.511, 0.020), (-0.046, 0.153, 0.545, 0.019)]
HANGING = {0: ((-0.257, 0.077, 0.772), (-0.247, 0.044, 0.712), 1.10), 2: ((0.362, -0.030, 0.628), (0.338, -0.030, 0.660), 0.78)}
