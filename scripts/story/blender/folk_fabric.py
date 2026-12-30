"""What the townsfolk's clothes are made of (build_folk.py): knitted loops, denim's slanting threads, a sweatshirt's soft
nap, woven cotton, quilted nylon, leather. A cloth is a height over the garment, worked out from where a spot lies on the
person, so that its threads run round and down the body, the sleeves and the legs. folk_paint.py lays its shade in the
colour and its slope in the normal texture; both fade out by themselves far away (mipmaps), so no cloth ever flickers.
"""

import math

import numpy as np

import folk_body as body
from folk_sdf import ease, unit, vec

F = body.F


def laid_out(p: np.ndarray, arm: np.ndarray) -> tuple:
    """(round, along) in metres: where a spot lies on the cloth, along the threads. arm: 1 on a sleeve."""
    side = np.where(p[:, 0] < 0.0, -1.0, 1.0)
    m = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], -1)
    # The body and a skirt: round the middle, down.
    u, v = np.arctan2(p[:, 0], p[:, 1] + 0.004) * 0.128, p[:, 2].copy()
    # A sleeve: round its own bone, along it.
    way = unit((F.elbow - F.shoulder)[None])[0]
    a = np.cross(way, vec(0.0, 1.0, 0.0))
    a /= np.linalg.norm(a)
    b = np.cross(way, a)
    lower = unit((F.wrist - F.elbow)[None])[0]
    q = m - F.shoulder
    along = q @ way
    past = along > np.linalg.norm(F.elbow - F.shoulder)
    q2 = m - F.elbow
    along2 = q2 @ lower + np.linalg.norm(F.elbow - F.shoulder)
    off = np.where(past[:, None], q2 - (q2 @ lower)[:, None] * lower, q - along[:, None] * way)
    turn = np.arctan2(off @ a, off @ b) * 0.052
    on = arm > 0.5
    u = np.where(on, turn * side, u)
    v = np.where(on, -np.where(past, along2, along), v)
    return u, v


def round_leg(p: np.ndarray) -> tuple:
    """The same on trousers: round each leg below the crotch, round the hips above it."""
    m = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], -1)
    x = np.interp(m[:, 2], [F.ankle[2], F.knee[2], F.hip[2]], [F.ankle[0], F.knee[0], F.hip[0]])
    leg = np.arctan2(m[:, 0] - x, m[:, 1]) * 0.066
    hip = np.arctan2(m[:, 0], m[:, 1]) * 0.115
    return np.where(m[:, 2] < 0.70, leg, hip) * np.where(p[:, 0] < 0.0, -1.0, 1.0), m[:, 2]


def frac(x: np.ndarray) -> np.ndarray:
    return x - np.floor(x)


def grain(u: np.ndarray, v: np.ndarray, size: float, seed: int) -> np.ndarray:
    from folk_paint import noise
    return noise(np.stack([u, v], -1), size, seed)


# Each cloth: its height at (u, v), 0 in its grooves to 1 on its threads.

def knit(u, v, wide: float = 0.0074, tall: float = 0.0058):
    """Stockinette: columns of little V's."""
    c = u / wide
    x = np.abs(frac(c) - 0.5) * 2.0  # 0 in the column's middle, 1 between two columns
    leg = 0.5 + 0.5 * np.cos(2.0 * math.pi * (v / tall - 0.62 * x))
    ridge = np.sin(np.clip(x * 0.86 + 0.10, 0.0, 1.0) * math.pi) ** 0.7
    return ridge * (0.35 + 0.65 * leg)


def cable(u, v, wide: float = 0.0115):
    """A chunky jumper's broad ribs with their loops."""
    c = frac(u / wide)
    ridge = np.sin(c * math.pi) ** 0.8
    x = np.abs(c - 0.5) * 2.0
    leg = 0.5 + 0.5 * np.cos(2.0 * math.pi * (v / 0.0078 - 0.55 * x))
    return ridge * (0.45 + 0.55 * leg)


def twill(u, v, step: float = 0.0036):
    """Denim and chino: fine slanting ribs, uneven threads."""
    slant = 0.5 + 0.5 * np.sin(2.0 * math.pi * (u + v * 0.72) / step)
    slub = grain(u * 6.0, v * 0.45, 0.010, 5) * 0.5 + grain(u * 7.0, v * 0.6, 0.0042, 6) * 0.5
    return np.clip(0.5 + 0.34 * (slant - 0.5) * 2.0 + 0.30 * slub, 0.0, 1.0)


def fleece(u, v):
    """A sweatshirt: soft flecks and hardly any thread."""
    fleck = grain(u, v * 0.55, 0.0030, 7) * 0.6 + grain(u, v, 0.0075, 8) * 0.4
    rib = 0.5 + 0.5 * np.cos(2.0 * math.pi * u / 0.0034)
    return np.clip(0.5 + 0.42 * fleck + 0.16 * (rib - 0.5), 0.0, 1.0)


def cotton(u, v, step: float = 0.0040):
    """Woven cotton: over and under."""
    a, b = np.sin(2.0 * math.pi * u / step), np.sin(2.0 * math.pi * v / step)
    return np.clip(0.5 + 0.26 * a * b + 0.10 * (np.abs(a) - np.abs(b)) + 0.20 * grain(u * 3.0, v, 0.009, 9), 0.0, 1.0)


def jersey(u, v):
    """A T-shirt: fine upright ribs, softly uneven."""
    return np.clip(0.5 + 0.22 * np.cos(2.0 * math.pi * u / 0.0032) + 0.30 * grain(u, v * 0.5, 0.0060, 10), 0.0, 1.0)


def nylon(u, v):
    """A smooth shell with a fine check woven in against tears."""
    line = np.maximum(np.exp(-(((frac(u / 0.0125) - 0.5) * 0.0125 / 0.0007) ** 2)), np.exp(-(((frac(v / 0.0125) - 0.5) * 0.0125 / 0.0007) ** 2)))
    return np.clip(0.42 + 0.50 * line + 0.10 * grain(u, v, 0.004, 11), 0.0, 1.0)


def leather(u, v):
    """Fine pebbles and a few long creases."""
    pebble = np.abs(grain(u, v, 0.0034, 12)) * 0.7 + np.abs(grain(u, v, 0.0078, 13)) * 0.5
    return np.clip(1.0 - 0.75 * np.exp(-((pebble / 0.16) ** 2)), 0.0, 1.0)


def velvet(u, v):
    """Close pile, brushed in broad soft swathes."""
    return np.clip(0.5 + 0.34 * grain(u, v * 0.4, 0.022, 14) + 0.18 * grain(u, v, 0.0030, 15), 0.0, 1.0)


CLOTHS = {  # its height, how dark its grooves are, how light its threads, how deep it is in the normal texture (m)
    "knit": (knit, 0.42, 0.090, 0.0016),
    "cable": (cable, 0.46, 0.100, 0.0026),
    "denim": (twill, 0.44, 0.170, 0.0008),
    "chino": (twill, 0.27, 0.090, 0.0007),
    "fleece": (fleece, 0.30, 0.090, 0.0008),
    "cotton": (cotton, 0.30, 0.090, 0.0007),
    "jersey": (jersey, 0.20, 0.060, 0.0005),
    "nylon": (nylon, 0.20, 0.090, 0.0005),
    "leather": (leather, 0.36, 0.080, 0.0006),
    "velvet": (velvet, 0.34, 0.140, 0.0004),
}


class Weave:
    """One garment's cloth over the spots of one piece: `height`, and its slope along any way on the surface."""

    def __init__(self, kind: str, points: np.ndarray, arm: np.ndarray, legs: bool = False) -> None:
        self.at, self.dark, self.light, self.deep = CLOTHS[kind]
        self.kind, self.arm, self.legs = kind, arm, legs
        self.points = points
        self.height = self.over(points)

    def over(self, p: np.ndarray) -> np.ndarray:
        u, v = round_leg(p) if self.legs else laid_out(p, self.arm)
        return self.at(u, v)

    def slope(self, way: np.ndarray, step: float = 0.0006) -> np.ndarray:
        """How steeply (m per m) the cloth rises along `way` (N, 3)."""
        return (self.over(self.points + way * step) - self.over(self.points - way * step)) * self.deep / (2.0 * step)

    def painted(self, c: np.ndarray, tint: np.ndarray) -> np.ndarray:
        """The colour with the cloth's own shade in it."""
        h = self.height[:, None]
        low = self.dark * (1.0 - h)
        return c * (1.0 - low + low * tint) * (1.0 + self.light * h)
