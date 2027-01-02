"""What is woven, printed or knitted all over the townsfolk's clothes (Person.pattern, painted by folk_finish.py): leaves, waves, stars,
flowers, checks, stripes, quilting and knitted cables, each big enough to be seen from across a street. Paint can only darken the colour a
part has in the mesh, so a pattern is either darker than its cloth, or the part has the light ink and the cloth round it is laid darker.
"""

import math

import numpy as np

from folk_paint import lay, lin, noise, smooth
from folk_sdf import vec


def turned(u: np.ndarray, v: np.ndarray, a) -> tuple:
    return u * np.cos(a) + v * np.sin(a), v * np.cos(a) - u * np.sin(a)


def strewn(u: np.ndarray, v: np.ndarray, step: float, seed: int, loose: float = 0.5) -> tuple:
    """(across, up, a number of its own from 0 to 1, another) round the nearest of the figures strewn over the cloth, every other row
    half a step on."""
    j = np.floor(v / step)
    i = np.floor(u / step + 0.5 * (j % 2))
    h = i * 127.1 + j * 311.7 + seed * 74.7
    pick = lambda k: np.mod(np.sin(h * k) * 43758.5453, 1.0)
    x = u - (i - 0.5 * (j % 2) + 0.5 + loose * (pick(1.0) - 0.5) * 0.5) * step
    y = v - (j + 0.5 + loose * (pick(1.37) - 0.5) * 0.5) * step
    return x, y, pick(2.11), pick(3.07)


def leaves(u, v, size):
    """Big leaves with their middle rib, tumbled every way: (how much is leaf, how much is rib)."""
    ink, rib = np.zeros(len(u)), np.zeros(len(u))
    for step, long, seed in ((0.066 * size, 0.0300 * size, 3), (0.047 * size, 0.0130 * size, 8)):
        x, y, a, b = strewn(u + 0.013 * seed, v, step, seed, 0.9)
        x, y = turned(x, y, a * 2 * math.pi)
        t = np.clip((y + long) / (2 * long), 0.0, 1.0)
        half = long * 0.47 * np.sin(t ** 0.78 * math.pi) ** 0.85
        on = (1.0 - smooth(-0.0006, 0.0006, np.abs(x) - half)) * (np.abs(y) < long)
        ink = np.maximum(ink, on)
        veins = np.abs(np.mod((y - np.abs(x) * 0.9) / (long * 0.34), 1.0) - 0.5) * long * 0.34
        rib = np.maximum(rib, on * np.maximum(1.0 - smooth(0.0009, 0.0017, np.abs(x)), 0.65 * (1.0 - smooth(0.0004, 0.0012, veins)) * (long > 0.02)))
    return ink, rib


def waves(u, v, size):
    """Rows of big rollers, each with its curl and a thin line of foam under it."""
    step, long = 0.078 * size, 0.105 * size
    row = np.floor(v / step)
    x = np.mod(u / long + 0.5 * (row % 2), 1.0) - 0.5
    y = (np.mod(v / step, 1.0) - 0.5) * step
    crest = 0.0165 * size * np.cos(x * 2 * math.pi) + 0.0050 * size * np.cos(x * 4 * math.pi + 0.9)
    ink = 1.0 - smooth(0.0030 * size, 0.0042 * size, np.abs(y - crest))
    ink = np.maximum(ink, 0.9 * (1.0 - smooth(0.0014 * size, 0.0024 * size, np.abs(y - crest + 0.0135 * size))))
    curl = np.hypot((x - 0.13) * long, y - 0.0115 * size)
    ink = np.maximum(ink, (1.0 - smooth(0.0016 * size, 0.0026 * size, np.abs(curl - 0.0095 * size))) * (y > 0.0040 * size))
    return ink, np.zeros(len(u))


def stars(u, v, size, bare=None, part=0.0):
    """Five-pointed soft stars, big and small. bare: where none may lie (whole stars are left out, never cut);
    part: a number for each stretch of cloth, whose stars repeat on the others."""
    ink = np.zeros(len(u))
    for step, big, seed in ((0.082 * size, 0.0205 * size, 1), (0.046 * size, 0.0062 * size, 2)):
        x, y, a, b = strewn(u + 0.02 * seed, v, step, seed, 0.8)
        x, y = turned(x, y, (a - 0.5) * 0.9)
        r = big * (0.80 + 0.35 * b)
        edge = np.abs(np.mod(np.arctan2(x, y) / (2 * math.pi) * 5.0, 1.0) - 0.5) * 2.0
        star = 1.0 - smooth(0.94, 1.05, np.hypot(x, y) / (r * (0.47 + 0.53 * edge ** 1.25)))
        if bare is not None:  # a is each star's own number
            own = a + part
            star *= ~np.isin(own, np.unique(own[bare & (star > 0.05)]))
        ink = np.maximum(ink, star)
    return ink, np.zeros(len(u))


def flowers(u, v, size):
    """Round flowers of five petals with a middle of another colour."""
    x, y, a, b = strewn(u, v, 0.068 * size, 5, 0.7)
    x, y = turned(x, y, a * 2.0)
    r, w = np.hypot(x, y), np.arctan2(x, y)
    big = 0.0225 * size * (0.85 + 0.3 * b)
    ink = 1.0 - smooth(0.95, 1.05, r / (big * (0.66 + 0.34 * np.abs(np.cos(w * 2.5)) ** 0.7)))
    x2, y2, _a, _b = strewn(u + 0.034 * size, v + 0.034 * size, 0.068 * size, 6, 0.5)
    ink = np.maximum(ink, 0.9 * (1.0 - smooth(0.0048 * size, 0.0058 * size, np.hypot(x2, y2))))
    return ink, 1.0 - smooth(big * 0.24, big * 0.31, r)


def hearts(u, v, size):
    x, y, a, _b = strewn(u, v, 0.074 * size, 9, 0.4)
    x, y = turned(x, y, (a - 0.5) * 0.7)
    k = 0.0170 * size
    x, y = np.abs(x) / k, y / k + 0.10
    f = np.minimum(np.hypot(x - 0.50, y - 0.32) - 0.56, np.maximum((x * 0.78 - y * 0.62) - 0.70, y - 0.35))
    return 1.0 - smooth(-0.03, 0.05, f), np.zeros(len(u))


def dots(u, v, size):
    x, y, _a, _b = strewn(u, v, 0.052 * size, 4, 0.0)
    return 1.0 - smooth(0.0118 * size, 0.0130 * size, np.hypot(x, y)), np.zeros(len(u))


def stripes(u, v, size):
    """Broad bands round the body and round the sleeves."""
    return smooth(-0.04, 0.04, np.sin(v * 2 * math.pi / (0.074 * size))), np.zeros(len(u))


def pinstripes(u, v, size):
    return 1.0 - smooth(0.0014 * size, 0.0024 * size, np.abs(np.mod(u / (0.026 * size), 1.0) - 0.5) * 0.026 * size), np.zeros(len(u))


def checks(u, v, size):
    """A lumberjack's check: broad bands both ways, darkest where they cross, with a fine light line between."""
    step = 0.076 * size
    band = lambda t: 1.0 - smooth(0.0180 * size, 0.0192 * size, np.abs(np.mod(t / step, 1.0) - 0.5) * step)
    fine = lambda t: 1.0 - smooth(0.0010 * size, 0.0020 * size, np.abs(np.mod(t / step + 0.5, 1.0) - 0.5) * step)
    a, b = band(u), band(v)
    return 0.52 * (a + b) - 0.04 * a * b, np.maximum(fine(u), fine(v)) * (1.0 - 0.6 * np.maximum(a, b))


def diamonds(u, v, size):
    """Knitted diamonds, one over the other, with a crossing line."""
    w, h = 0.058 * size, 0.082 * size
    x, y = np.abs(np.mod(u / w, 1.0) - 0.5) * 2.0, np.abs(np.mod(v / h, 1.0) - 0.5) * 2.0
    line = np.abs(np.mod(u / w + v / h + 0.5, 1.0) - 0.5), np.abs(np.mod(u / w - v / h + 0.5, 1.0) - 0.5)
    return 1.0 - smooth(0.92, 1.0, x + y), (1.0 - smooth(0.015, 0.030, np.minimum(*line)))


def bolts(u, v, size):
    """Zigzags right round, as a flash runs."""
    step = 0.120 * size
    zig = np.abs(np.mod(u / (0.064 * size), 1.0) - 0.5) * 0.046 * size
    y = np.mod(v + zig, step) - 0.5 * step
    return 1.0 - smooth(0.0085 * size, 0.0097 * size, np.abs(y)), (1.0 - smooth(0.0014 * size, 0.0024 * size, np.abs(np.abs(y) - 0.0165 * size)))


def cables(u, v, size):
    """A cable knit: (the valleys between its ribs, its twists' crossing)."""
    step = 0.050 * size
    x = (np.mod(u / step, 1.0) - 0.5) * step
    twist = 0.0085 * size * np.sin(v * 2 * math.pi / (0.066 * size))
    ropes = np.minimum(np.abs(x - twist), np.abs(x + twist))
    rope = 1.0 - smooth(0.0030 * size, 0.0062 * size, ropes)
    purl = smooth(0.0165 * size, 0.0205 * size, np.abs(x))
    return np.clip(0.75 * (1.0 - rope) * (1.0 - purl) + 0.95 * purl * (0.55 + 0.45 * np.cos(v * 2 * math.pi / 0.0095)), 0.0, 1.0), np.zeros(len(u))


def patches(u, v, size):
    """Squares sewn on here and there."""
    x, y, a, b = strewn(u + 0.03, v, 0.125 * size, 12, 1.0)
    x, y = turned(x, y, (a - 0.5) * 0.8)
    d = np.maximum(np.abs(x), np.abs(y)) - 0.0230 * size
    return (1.0 - smooth(-0.0006, 0.0006, d)) * (b > 0.35), (1.0 - smooth(0.0008, 0.0018, np.abs(d + 0.0045))) * (b > 0.35) * (np.sin((x + y) * 2 * math.pi / 0.0100) > -0.3)


KINDS = {"leaves": leaves, "waves": waves, "stars": stars, "flowers": flowers, "hearts": hearts, "dots": dots, "stripes": stripes, "pinstripes": pinstripes, "checks": checks, "diamonds": diamonds, "bolts": bolts,
         "cables": cables, "patches": patches}


def printed(s, own: tuple, region: str = "top") -> np.ndarray:
    """What a pattern multiplies its cloth's colour by. own: (kind, size, the figures' ink, the fine lines' ink), or with "" as its first
    ink and a third one, (kind, size, "", the lines' ink, the ground's ink): the figures keep the cloth's own light colour then, and the
    ground round them is laid darker. A sixth, "pits": no star at the armpits, where a raised arm would pull it long."""
    from folk_fabric import laid_out
    kind, size, ink, fine = own[:4]
    u, v = laid_out(s.p, s.person.on_sleeve(s.p))
    pits = {}
    if "pits" in own:
        near = (np.hypot(np.abs(s.p[:, 0]) - 0.122, (s.p[:, 2] - 1.055) * 0.8) < 0.046) & (np.abs(s.p[:, 1] + 0.008) < 0.034)
        pits = dict(bare=near, part=10.0 * (s.person.on_sleeve(s.p) > 0.5) + 20.0 * (s.p[:, 0] > 0.0))
    figure, line = KINDS[kind](u, v, size, **pits)
    cloth = np.maximum(lin(s.person.colours[region]), 1e-3)
    colour = lambda code: np.minimum(lin(code) / cloth, 1.12)
    c = np.ones((len(s), 3))
    if ink == "":
        ground = colour(own[4]) * (1.0 + 0.10 * noise(s.p, 0.05, 71))[:, None]
        c = lay(ground, vec(1.0, 1.0, 1.0), figure)
    else:
        c = lay(c, colour(ink), figure)
    return lay(c, colour(fine), line) if fine else c
