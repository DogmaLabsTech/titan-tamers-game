"""The richer paint of the townsfolk (folk_paint.py), for whoever has `hands=finish.HANDS`: cloth whose folds, seams and edges read
across a street, patterns of their own, hair that is dark at its roots and between its clumps, and faces with a nose's shade, warm cheeks
and a clear mouth. Each painter here takes a piece's spots (folk_paint.Spots) and gives what the part's own colour is multiplied by.
"""

import math

import numpy as np

import folk_paint as paint
import folk_prints as prints
from folk_body import F
from folk_paint import PLUM, WARM, Spots, brushed, lay, lin, noise, shade, smooth
from folk_sdf import vec

DEEP = vec(0.44, 0.34, 0.50)
"""What a deep fold in cloth multiplies the colour by: cooler and darker than PLUM, so that it is still there from afar."""
ROOTS = vec(0.40, 0.31, 0.38)
"""The same for the hair under the clumps."""


# ---------------------------------------------------------------- cloth

def stitches(c: np.ndarray, d: np.ndarray, p: np.ndarray, much: float = 0.8, step: float = 0.0125, dash: bool = True) -> np.ndarray:
    """A sewn line where d (m) is 0, big enough to be seen: a dark groove, and a row of pale stitches beside it."""
    c = shade(c, much * 0.62 * np.exp(-((d / 0.0021) ** 2)), PLUM)
    c = shade(c, much * 0.22 * np.exp(-((d / 0.0065) ** 2)), PLUM)
    if dash:
        run = np.sin((p[:, 0] * 0.9 + p[:, 1] * 1.1 + p[:, 2] * 1.0) * 2 * math.pi / step)
        c = lay(c, c * 1.05 + 0.20, much * 0.85 * np.exp(-(((d - 0.0048) / 0.0013) ** 2)) * smooth(-0.45, 0.05, run))
    return c


def arm_line(s: Spots) -> tuple:
    """How far down the arm a spot lies (m), and which way round it (0 in front)."""
    from folk_layers import arm_at
    q = s.p.copy()
    q[:, 0] = np.abs(q[:, 0])
    a, _r, w = arm_at(q)
    return a, w


def creased(s: Spots, much: float = 1.0) -> np.ndarray:
    """0 to 1: the folds a brush would draw where cloth gathers: over the inside of the elbow and from the armpit."""
    from folk_layers import UPPER
    arm = s.person.on_sleeve(s.p)
    a, w = arm_line(s)
    out = np.zeros(len(s))
    for k, wide in ((-0.030, 0.0034), (-0.010, 0.0042), (0.012, 0.0040), (0.034, 0.0032)):
        line = a - UPPER - k * (1.0 + 0.55 * np.abs(w)) - 0.004 * np.sin(w * 2.0 + k * 90.0)
        out = np.maximum(out, np.exp(-((line / wide) ** 2)) * (1.0 - smooth(0.7, 2.1, np.abs(w))) * (arm > 0.4))
    side = np.abs(s.p[:, 0]) - 0.128
    for lean, long, wide in ((0.95, 0.085, 0.0036), (0.35, 0.070, 0.0042), (-0.25, 0.055, 0.0034)):
        # from the armpit, in and down over the chest and the back
        d = np.stack([-side, s.p[:, 2] - 1.085], -1)
        along, across = d @ np.array([math.cos(lean), -math.sin(lean)]), d @ np.array([math.sin(lean), math.cos(lean)])
        out = np.maximum(out, np.exp(-(((across + 0.10 * along) / wide) ** 2)) * smooth(0.002, 0.022, along) * (1.0 - smooth(long * 0.35, long, along)) * (arm < 0.5) * 0.62)
    return np.clip(out * much, 0.0, 1.0)


def fabric(s: Spots, deep: float = 1.0, pattern=None, hem: float = 0.0165, folds: bool = True) -> np.ndarray:
    """Cloth with body: soft patches of its colour, dark in every fold, lit along the ridges and along each cut edge, a sewn hem."""
    c = np.ones((len(s), 3)) * brushed(s, 0.11, 0.050)[:, None]
    if pattern is not None:
        c = c * pattern
    valley, ridge = np.clip(-s.fold, 0, 1), np.clip(s.fold, 0, 1)
    c = shade(c, 0.70 * deep * valley ** 1.15, DEEP)
    c *= (1.0 + 0.11 * deep * ridge)[:, None]
    if folds:
        c = shade(c, 0.40 * deep * creased(s), DEEP)
    shut = np.clip(1.0 - s.open, 0.0, 1.0)
    c = shade(c, np.clip(1.10 * shut, 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)
    c *= (1.0 + 0.085 * s.n[:, 2] + 0.020 * s.n[:, 1])[:, None]
    if "rim" in s.extra:
        d, back = s.extra["rim"], s.extra.get("back", 0.0 * shut)
        c *= (1.0 + 0.15 * np.exp(-((d / 0.0042) ** 2)) * (back < 0.5))[:, None]
        if hem > 0.0:
            c = stitches(c, np.where(back < 0.5, d - hem, 1.0), s.p, 0.75)
        c = shade(c, 0.70 * back, DEEP)
    return c


def armhole(s: Spots) -> np.ndarray:
    return paint.armhole_of(s)


def pattern_of(s: Spots):
    """What is printed all over this piece (Person.pattern), or None."""
    name = s.piece.name.split(".")[0]
    own = s.person.pattern.get(name) or (s.person.pattern.get("top") if name in ("sleeves", "pocket", "flap", "hood") and s.piece.region == "top" else None)
    return prints.printed(s, own, s.piece.region) if own else None


def waving(s: Spots) -> np.ndarray:
    """person.block: the top in two tones, the lower one behind a wavy edge with a pale line along it: ("waves", height, ink, line)."""
    kind, at, ink, line = s.person.block
    turn = np.arctan2(s.p[:, 0], s.p[:, 1])
    arm = s.person.on_sleeve(s.p) > 0.5
    a, w = arm_line(s)
    from folk_layers import UPPER
    z = np.where(arm, at + (UPPER * 0.80 - a), s.p[:, 2])
    u = np.where(arm, w * 0.055, turn * 0.150)
    if kind == "waves":
        edge = at + 0.0190 * np.sin(u * 2 * math.pi / 0.157) + 0.0050 * np.sin(u * 4 * math.pi / 0.157 + 0.9)
    else:
        edge = at + 0.0
    d = z - edge
    out = lay(np.ones((len(s), 3)), np.asarray(ink), 1.0 - smooth(-0.0010, 0.0010, d))
    for off, wide in line[1]:
        out = lay(out, np.asarray(line[0]), 1.0 - smooth(wide * 0.5 - 0.0008, wide * 0.5 + 0.0008, np.abs(d - off)))
    return out


def top(s: Spots) -> np.ndarray:
    """A hoodie or any thick top, with its pattern (person.block, person.pattern, or a print on its front)."""
    front = s.piece.name in ("top", "sleeves", "pocket")
    pattern = waving(s) if s.person.block and front else pattern_of(s)
    if s.person.print_paint is not None and s.piece.region == s.person.print_on and s.piece.name in ("top", "tee"):
        pattern = paint.printed(s) if pattern is None else pattern * paint.printed(s)
    c = fabric(s, 1.0, pattern)
    if s.piece.name == "top":
        c = stitches(c, armhole(s), s.p, 0.75)
    return c


def jacket(s: Spots) -> np.ndarray:
    """A jacket, a coat or an open shirt: its print, the sleeves' seam, a yoke across the shoulders, one long seam down each side."""
    c = fabric(s, 1.05, pattern_of(s))
    q, ax = s.p, np.abs(s.p[:, 0])
    out = s.extra["back"] < 0.5 if "back" in s.extra else np.ones(len(s), bool)
    c = stitches(c, np.where(out, armhole(s), 1.0), q, 0.8)
    c = stitches(c, np.where(out & (ax < 0.140), np.where(q[:, 1] < 0, q[:, 2] - 1.130, q[:, 2] - 1.118), 1.0), q, 0.8)
    return stitches(c, np.where(out & (q[:, 2] < 1.030) & (s.person.on_sleeve(q) < 0.5), q[:, 1] + 0.004, 1.0), q, 0.6, dash=False)


def jumper(s: Spots) -> np.ndarray:
    """Heavy knitting: its cables or bands (person.pattern), soft and without any sewn hem."""
    return fabric(s, 1.05, pattern_of(s), 0.0)


def vest(s: Spots) -> np.ndarray:
    """Quilting: dark in the sewn valleys between its fat pads."""
    c = fabric(s, 1.1, pattern_of(s))
    return shade(c, 0.35 * np.clip(-s.fold - 0.25, 0, 1), DEEP)


def skirt(s: Spots) -> np.ndarray:
    """A skirt or a dress's lower half: its print, dark deep in the folds, a sewn hem."""
    return fabric(s, 1.10, pattern_of(s), 0.0200, False)


def denim(s: Spots) -> np.ndarray:
    """Dungarees and work clothes: every edge sewn twice, pale along the edges and the ridges where it has worn."""
    c = fabric(s, 1.0, pattern_of(s), 0.0110, False)
    if "rim" in s.extra:
        back = s.extra.get("back", np.zeros(len(s)))
        c = stitches(c, np.where(back < 0.5, s.extra["rim"] - 0.0180, 1.0), s.p, 0.75)
    return c


def collar(s: Spots) -> np.ndarray:
    c = np.ones((len(s), 3)) * brushed(s, 0.05, 0.045)[:, None]
    c = shade(c, np.clip(1.10 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)
    c *= (1.0 + 0.09 * s.n[:, 2] + 0.02 * s.n[:, 1])[:, None]
    if "rim" in s.extra:
        c *= (1.0 + 0.14 * np.exp(-((s.extra["rim"] / 0.004) ** 2)))[:, None]
        c = stitches(c, s.extra["rim"] - 0.0088, s.p, 0.75)
    return c


def leather(s: Spots) -> np.ndarray:
    """A thick hide: cloudy, scuffed pale along its edges, sewn twice."""
    c = np.ones((len(s), 3)) * (1.0 + 0.10 * noise(s.p, 0.060, 51) + 0.035 * noise(s.p, 0.012, 52) + 0.08 * s.n[:, 2])[:, None]
    c = shade(c, 0.40 * np.clip(noise(s.p * vec(1.0, 1.0, 0.5), 0.045, 53) - 0.15, 0, 1), DEEP)
    c = shade(c, 0.55 * np.clip(-s.fold, 0, 1), DEEP)
    c = shade(c, np.clip(1.0 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)
    d = s.extra.get("stitch", s.extra.get("rim"))
    if d is not None:
        c *= (1.0 + 0.45 * np.exp(-((d / 0.0036) ** 2)) * (0.7 + 0.3 * noise(s.p, 0.02, 54)))[:, None]
        for at in (0.0110, 0.0185):
            c = stitches(c, d - at, s.p, 0.75)
    if "back" in s.extra:
        c = shade(c, 0.6 * s.extra["back"], DEEP)
    return c


def strap(s: Spots) -> np.ndarray:
    c = np.ones((len(s), 3)) * (1.0 + 0.05 * noise(s.p, 0.03, 55) + 0.08 * s.n[:, 2])[:, None]
    c = shade(c, np.clip(0.9 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)
    return stitches(c, s.extra["stitch"] - 0.0042, s.p, 0.8) if "stitch" in s.extra else c


def scarf(s: Spots) -> np.ndarray:
    """A heavy woollen scarf: broad ribs, dark in its folds, two bands of the other ink near its ends (Person.pattern "scarf")."""
    c = fabric(s, 1.0, pattern_of(s), 0.0, False)
    turn = np.arctan2(s.p[:, 0], s.p[:, 1]) * 0.10 + s.p[:, 0] * 0.4
    c = shade(c, 0.20 * (0.5 + 0.5 * np.cos((turn + 0.25 * s.p[:, 2]) * 2 * math.pi / 0.0125)), PLUM)
    if "stitch" in s.extra:
        low = s.p[:, 2] - s.piece.points[:, 2].min()
        for at in (0.045, 0.075):
            c = shade(c, 0.60 * (1.0 - smooth(0.0085, 0.0100, np.abs(low - at))), DEEP)
        c = shade(c, 0.5 * (low < 0.020) * (np.cos(s.p[:, 0] * 2 * math.pi / 0.0085) < 0.1), DEEP)  # its fringe
    return c


def bag(s: Spots) -> np.ndarray:
    """A bag's canvas: its flap's edge dark under it, sewn all round."""
    c = fabric(s, 0.9, pattern_of(s), 0.0, False)
    if "stitch" in s.extra:
        c = stitches(c, s.extra["stitch"], s.p, 0.9)
    return c


def knitted(s: Spots) -> np.ndarray:
    """A thick knitted border: ribs along it."""
    d = s.extra["stitch"] if "stitch" in s.extra else s.p[:, 2]
    c = np.ones((len(s), 3)) * brushed(s, 0.05, 0.04)[:, None]
    c = shade(c, 0.42 * (0.5 - 0.5 * np.cos(d * 2 * math.pi / 0.0062)) * (d > 0.002), PLUM)
    return shade(c, np.clip(0.95 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.4 + PLUM * 0.6) * (1.0 + 0.07 * s.n[:, 2])[:, None]


def kite(s: Spots) -> np.ndarray:
    """A paper kite: its four fields light and dark in turn, a band along its edges, a ring where its sticks cross."""
    u, v = s.extra["sail"].T
    c = np.ones((len(s), 3)) * brushed(s, 0.10, 0.030)[:, None]
    c = shade(c, 0.48 * smooth(-0.004, 0.004, u * v), DEEP)
    rim = 1.0 - np.abs(u) - np.abs(v)  # 0 along its edges
    c = shade(c, 0.45 * smooth(0.115, 0.095, rim) * smooth(0.045, 0.060, rim), DEEP)
    c = shade(c, 0.40 * smooth(0.020, 0.0, np.abs(np.hypot(u, v * 1.15) - 0.24)), DEEP)
    return shade(c, np.clip(0.7 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)


def netting(s: Spots) -> np.ndarray:
    """A net: light cords crossing, deep shade between them."""
    x, y, deep = s.extra["mesh"].T
    a, b = (x + y) / 0.030, (x - y) / 0.030
    cords = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b))) * 0.030
    c = np.ones((len(s), 3)) * brushed(s, 0.05, 0.020)[:, None]
    c = shade(c, 0.74 * smooth(0.0032, 0.0050, cords), DEEP)
    return shade(c, np.clip(0.8 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)


def hide(s: Spots) -> np.ndarray:
    """A smith's apron and its pocket: dark, scuffed leather sewn with a light thread as thick as string: twice along each edge, two seams down
    the front, a row of zigzags over the hem. Its part's colour is the thread's: the leather is laid darker."""
    scuffs = np.clip(noise(s.p * vec(1.0, 1.0, 0.45), 0.050, 53) - 0.10, 0, 1)
    c = np.ones((len(s), 3)) * vec(0.375, 0.350, 0.340) * (1.0 + 0.16 * noise(s.p, 0.075, 51) + 0.05 * noise(s.p, 0.012, 52) + 0.10 * s.n[:, 2] + 0.35 * scuffs)[:, None]
    c = shade(c, 0.60 * np.clip(-s.fold, 0, 1), DEEP)
    c = shade(c, np.clip(0.9 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)
    front = s.extra.get("back", np.zeros(len(s))) < 0.5
    x, z = s.p[:, 0], s.p[:, 2]

    def sewn(c: np.ndarray, d: np.ndarray, where, run: np.ndarray, half: float = 0.0017) -> np.ndarray:
        """A groove where d (m) is 0, its stitches in it. run: how far along it (m)."""
        c = shade(c, 0.60 * np.exp(-((d / 0.0042) ** 2)) * where, DEEP)
        return lay(c, np.full(3, 1.50), 0.95 * (1.0 - smooth(half, half + 0.0009, np.abs(d))) * where * smooth(-0.55, -0.15, np.sin(run * 2 * math.pi / 0.0150)))
    along = x * 0.95 + z * 1.05 + s.p[:, 1] * 0.9
    d = s.extra.get("rim", s.extra.get("stitch"))
    if d is not None:
        c *= (1.0 + 0.60 * np.exp(-((d / 0.0036) ** 2)))[:, None]
        for at in (0.0120, 0.0195):
            c = sewn(c, d - at, front, along)
    if s.piece.name.split(".")[0] == "apron":
        inner = front * (d > 0.026) if d is not None else front
        for at in (0.0935, 0.1035):
            c = sewn(c, np.abs(x) - at, inner * (z < 0.885) * (z > 0.533), z)
        low, high = 0.478, 0.526
        for at in (low, high):
            c = lay(c, np.full(3, 1.40), 0.95 * (1.0 - smooth(0.0020, 0.0030, np.abs(z - at))) * inner)
        turn = np.arctan2(x, s.p[:, 1]) * 0.185
        saw = np.abs(((turn / 0.046) % 1.0) * 2.0 - 1.0)  # 0 to 1 and back
        d_ = (z - (low + 0.010 + (high - low - 0.020) * saw)) * 0.72
        c = lay(c, np.full(3, 1.50), 0.95 * (1.0 - smooth(0.0026, 0.0036, np.abs(d_))) * inner * (z > low) * (z < high))
    return c


def loaf(s: Spots) -> np.ndarray:
    """New bread in its own colours: a golden crust, pale where it was cut across before it was baked."""
    c = np.ones((len(s), 3)) * lin("cf8a3e") * (1.0 + 0.16 * noise(s.p, 0.045, 61) + 0.14 * s.n[:, 2])[:, None]
    if "along" in s.extra:
        a = s.extra["along"]
        cut = np.abs((a * 5.2 + 5.0 * s.p[:, 1] + 0.5) % 1.0 - 0.5)
        there = smooth(0.12, 0.20, a) * smooth(1.0, 0.90, a) * smooth(-0.35, 0.05, s.n[:, 1] + 0.6 * s.n[:, 2])
        c = shade(c, 0.45 * np.exp(-(((cut - 0.17) / 0.045) ** 2)) * there, vec(0.55, 0.38, 0.30))
        c = lay(c, lin("f4d79a"), 0.95 * (1.0 - smooth(0.085, 0.130, cut)) * there)
        c = shade(c, 0.45 * smooth(0.90, 1.0, a), vec(0.60, 0.42, 0.32))
    return shade(c, np.clip(0.9 * (1.0 - s.open), 0.0, 1.0), vec(0.50, 0.32, 0.30))


def petals(s: Spots) -> np.ndarray:
    """A sunflower's petals in their own yellow: orange at the heart, pale at their tips."""
    r = s.extra["petal"]
    c = lay(np.ones((len(s), 3)) * lin("f7b526"), lin("d9781c"), 0.85 * smooth(0.62, 0.30, r))
    c = lay(c, lin("ffd95a"), 0.80 * smooth(0.68, 1.0, r))
    return shade(c, np.clip(0.7 * (1.0 - s.open), 0.0, 1.0), vec(0.62, 0.42, 0.34))


def in_own(code: str, much: float = 0.12, size: float = 0.030):
    """A plain thing in a colour of its own, a little cloudy."""
    def painter(s: Spots) -> np.ndarray:
        c = np.ones((len(s), 3)) * lin(code) * (1.0 + much * noise(s.p, size, 63) + 0.16 * s.n[:, 2])[:, None]
        return shade(c, np.clip(0.95 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.6 + PLUM * 0.4)
    return painter


def wing(s: Spots) -> np.ndarray:
    """A butterfly's wing out of cloth: light in the middle, dark ribs that fan out from the back, a dark border with pale dots, a great eye."""
    u, v, d = s.extra["wing"].T
    c = np.ones((len(s), 3)) * brushed(s, 0.09, 0.07)[:, None]
    far, way = np.hypot(u - 0.02, v), np.arctan2(v, u - 0.02)
    c = shade(c, 0.35 * smooth(0.10, 0.02, far), DEEP)
    c *= (1.0 + 0.30 * np.exp(-(((far - 0.24) / 0.10) ** 2)))[:, None]
    ribs = np.abs(np.sin(way * 5.6 + 0.5)) * far / 5.6
    c = shade(c, 0.72 * (1.0 - smooth(0.0016, 0.0036, ribs)) * smooth(0.05, 0.08, far), DEEP)
    for x, z, r in ((0.375, 0.270, 0.052), (0.275, -0.165, 0.040)):
        q = np.hypot(u - x, v - z)
        c = lay(c, vec(0.30, 0.22, 0.32), 1.0 - smooth(r, r + 0.003, q))
        c = lay(c, np.full(3, 1.55), 1.0 - smooth(r * 0.66, r * 0.66 + 0.003, q))
        c = lay(c, vec(0.30, 0.22, 0.32), 1.0 - smooth(r * 0.30, r * 0.30 + 0.002, q))
    c = lay(c, vec(0.30, 0.22, 0.32), smooth(-0.0330, -0.0290, d))
    dots = np.hypot(d + 0.0150, ((way * far / 0.042) % 1.0 - 0.5) * 0.042)
    c = lay(c, np.full(3, 1.55), (1.0 - smooth(0.0068, 0.0085, dots)) * smooth(0.12, 0.16, far))
    return shade(c, np.clip(0.8 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)


def straw(s: Spots) -> np.ndarray:
    """Plaited straw: fine rings round the brim and the crown, cloudy, dark where the brim goes over into the crown."""
    q = s.head if len(s.head) else s.p
    r = np.hypot(q[:, 0], q[:, 1] + 0.016)
    along = np.where(np.abs(s.n[:, 2]) > 0.6, r, q[:, 2])
    turn = np.arctan2(q[:, 0], q[:, 1] + 0.016)
    c = np.ones((len(s), 3)) * brushed(s, 0.05, 0.07)[:, None]
    c = shade(c, 0.42 * (0.5 - 0.5 * np.cos(along * 2 * math.pi / 0.0125)) ** 2, DEEP)
    c = shade(c, 0.16 * (0.5 + 0.5 * np.cos(turn * 60.0 + 3.1 * np.floor(along / 0.0125))), DEEP)
    c = shade(c, 0.55 * np.clip(-s.fold, 0, 1), DEEP)
    return shade(c, np.clip(1.0 - s.open, 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)


def glove(s: Spots) -> np.ndarray:
    """A thick glove: creased over the knuckles, a seam round the thumb."""
    c = np.ones((len(s), 3)) * (1.0 + 0.10 * noise(s.p, 0.018, 57) + 0.06 * s.n[:, 2])[:, None]
    c = shade(c, np.clip(0.95 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)
    if "local" in s.extra:
        z = s.extra["local"][:, 2]
        for at in (-0.030, -0.064, -0.082):
            c = shade(c, 0.40 * np.exp(-(((z - at) / 0.0024) ** 2)), DEEP)
    return c


def hood(s: Spots) -> np.ndarray:
    c = fabric(s, 1.0, None, 0.0, False)
    return stitches(c, np.where(s.p[:, 1] < -0.09, s.p[:, 0], 1.0), s.p, 0.8)


def trousers(s: Spots) -> np.ndarray:
    """Shorts and trousers: the seams down their sides, the fly, folds from the crotch and behind the knee."""
    c = fabric(s, 1.05, None, 0.0165, False)
    q = np.stack([np.abs(s.p[:, 0]), s.p[:, 1], s.p[:, 2]], -1)
    crotch = np.zeros(len(s))
    for lean, long in ((0.25, 0.085), (0.70, 0.075), (1.10, 0.060)):
        d = np.stack([q[:, 0], q[:, 2] - 0.690], -1)
        along, across = d @ np.array([math.cos(lean), math.sin(lean)]), d @ np.array([-math.sin(lean), math.cos(lean)])
        crotch = np.maximum(crotch, np.exp(-((across / 0.0036) ** 2)) * smooth(0.004, 0.016, along) * (1.0 - smooth(long * 0.4, long, along)) * (q[:, 1] > 0.0))
    knee = np.zeros(len(s))
    for k in (-0.020, 0.002, 0.024):
        knee = np.maximum(knee, np.exp(-(((q[:, 2] - F.knee[2] - k + 0.10 * (q[:, 1] + 0.03)) / 0.0036) ** 2)) * smooth(0.010, -0.030, q[:, 1]))
    c = shade(c, 0.42 * np.maximum(crotch, knee), DEEP)
    side = q[:, 1] + 0.006
    leg = np.interp(q[:, 2], [F.ankle[2], F.knee[2], F.hip[2]], [F.ankle[0], F.knee[0], F.hip[0]])
    c = stitches(c, np.where(q[:, 0] > leg + 0.010, side, 1.0), s.p, 0.8)
    front = q[:, 1] > 0.0
    c = stitches(c, np.where(front & (q[:, 2] > 0.70), s.p[:, 0] - 0.001, 1.0), s.p, 0.7, dash=False)
    slant = (q[:, 0] - 0.105) * 0.78 + (q[:, 2] - 0.800) * 0.62  # the pockets' mouths
    return stitches(c, np.where(front & (q[:, 2] > 0.755) & (q[:, 2] < 0.866) & (q[:, 0] > 0.05), slant, 1.0), s.p, 0.9)


def pocket(s: Spots) -> np.ndarray:
    pattern = waving(s) if s.person.block and s.piece.name == "pocket" and s.piece.region == "top" else pattern_of(s)
    c = np.ones((len(s), 3)) * brushed(s, 0.05, 0.045)[:, None]
    if pattern is not None:
        c = c * pattern
    c = shade(c, np.clip(1.10 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.5 + PLUM * 0.5)
    c *= (1.0 + 0.085 * s.n[:, 2])[:, None]
    if "stitch" in s.extra:
        c *= (1.0 + 0.13 * np.exp(-((s.extra["stitch"] / 0.004) ** 2)))[:, None]
        c = stitches(c, s.extra["stitch"] - 0.0100, s.p, 0.85)
    return c


def rib(s: Spots, count: float = 0.0) -> np.ndarray:
    """A knitted band: broad ribs that are still there from afar, dark where it goes under the cloth over it."""
    u, v = s.extra["band"][:, 0], s.extra["band"][:, 1]
    round_ = np.linalg.norm(np.ptp(s.p[:, :2], axis=0)) * 2.2 if len(s) else 1.0
    n = count or max(10.0, round(round_ / 0.0165))
    wave = 0.5 + 0.5 * np.cos(u * n * 2 * math.pi)
    c = np.ones((len(s), 3)) * brushed(s, 0.05, 0.03)[:, None]
    c = shade(c, 0.52 * (1.0 - wave) ** 1.3 * smooth(0.02, 0.14, v), PLUM)
    c = shade(c, 0.95 * smooth(0.86, 0.96, v), DEEP)  # its inside: one looks up a dark sleeve
    c = shade(c, np.clip(1.05 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.4 + PLUM * 0.6)
    return c * (1.0 + 0.07 * s.n[:, 2])[:, None]


def rolled(s: Spots) -> np.ndarray:
    """A sleeve's or a leg's rolled end: turns of cloth, one over the other."""
    v = s.extra["band"][:, 1]
    c = np.ones((len(s), 3)) * brushed(s, 0.04, 0.06)[:, None]
    c = shade(c, 0.34 * noise(s.p, 0.020, 21).clip(0, 1), PLUM)
    c = shade(c, 0.55 * np.exp(-(((v - 0.42 - 0.03 * noise(s.p, 0.03, 22)) / 0.035) ** 2)), DEEP)
    c = shade(c, 0.95 * smooth(0.86, 0.96, v), DEEP)  # its inside: one looks up a dark sleeve
    c = shade(c, np.clip(1.05 * (1.0 - s.open), 0.0, 1.0), DEEP * 0.4 + PLUM * 0.6)
    return stitches(c, (v - 0.24) * 0.05, s.p, 0.8) * (1.0 + 0.07 * s.n[:, 2])[:, None]


def belt(s: Spots) -> np.ndarray:
    c = np.ones((len(s), 3)) * (1.0 + 0.020 * noise(s.p, 0.006, 61) + 0.06 * s.n[:, 2])[:, None]
    c = shade(c, np.clip(0.60 * (1.0 - s.open), 0.0, 1.0), PLUM)
    if "stitch" in s.extra:
        c = stitches(c, s.extra["stitch"] - 0.0046, s.p, 0.8)
    if "band" in s.extra:
        v = s.extra["band"][:, 1]
        for at in (0.30, 0.56):
            c = stitches(c, (v - at) * 0.05, s.p, 0.6)
    return c


def sock(s: Spots) -> np.ndarray:
    c = paint.sock(s)
    return shade(c, np.clip(0.5 * (1.0 - s.open), 0.0, 1.0), DEEP)


def shoe(s: Spots) -> np.ndarray:
    c = paint.shoe(s)
    return shade(c, np.clip(0.45 * (1.0 - s.open), 0.0, 1.0), DEEP)


def sole(s: Spots) -> np.ndarray:
    """Dark towards the ground, so that a foot stands and does not float."""
    c = paint.sole(s)
    return shade(c, 0.62 * smooth(0.0100, 0.0005, s.p[:, 2]), vec(0.34, 0.28, 0.36))


# ---------------------------------------------------------------- skin, eyes and hair

def one_neck(s: Spots, c: np.ndarray) -> np.ndarray:
    """One tone over the head's end and the neck: dark in the jaw's fold, lighter and lighter down to the collar, with no line where the
    two pieces meet (for anybody: Person.one_neck)."""
    z = s.head[:, 2]
    tone = np.ones((len(s), 3)) * paint.brushed(s, 0.045, 0.022)[:, None]
    tone = shade(tone, 0.50 * smooth(-0.190, -0.100, z) + 0.06, vec(0.72, 0.47, 0.43))
    if s.piece.name.startswith("neck"):
        low = smooth(-0.160, -0.205, z)  # the collar's own shade, at its foot only
        return shade(tone, np.clip(0.75 * low * (1.0 - s.open), 0.0, 1.0), vec(0.70, 0.44, 0.40))
    wide = np.hypot(s.head[:, 0], s.head[:, 1] + 0.012)
    much = smooth(-0.100, -0.122, z) * (1.0 - smooth(0.050, 0.064, wide))
    return c * (1.0 - much)[:, None] + tone * much[:, None]


def shaved(s: Spots, c: np.ndarray) -> np.ndarray:
    """Stubble at the sides and in the neck, darker and darker up to the hair (Hair.fade), and one thin line cut through it."""
    at, low, high = s.person.hair.fade
    turn = np.degrees(np.abs(np.arctan2(s.head[:, 0], s.head[:, 1] + 0.012)))
    z = s.head[:, 2] + 0.0010 * noise(s.head, 0.008, 67)
    low = np.interp(turn, at, low)
    tall = np.interp(turn, at, high) - 0.012 - low  # up to where the hair begins to cover it; before the temples there is none
    k = np.clip((z - low) / np.maximum(tall, 0.004), 0.0, 1.0) ** 0.62 * smooth(0.002, 0.014, tall)
    k = k * (1.0 + 0.10 * noise(s.head, 0.0026, 68))
    line = z - (0.0360 - 0.00022 * (turn - 60.0))
    k = k * (1.0 - 0.85 * (1.0 - smooth(0.0015, 0.0027, np.abs(line))) * smooth(60.0, 65.0, turn) * smooth(138.0, 130.0, turn))
    return shade(c, 0.93 * k, vec(0.22, 0.17, 0.16))


def skin(s: Spots) -> np.ndarray:
    face = s.person.face
    c = paint.skin(s)
    kind, name = s.piece.paint, s.piece.name.split(".")[0]
    red = vec(1.03, 0.66, 0.58)
    spot = lambda at, r: paint.spot(s, at, r)
    if kind in ("skin", "ear", "rim") and name in ("head", "ear", "rim", "neck", "scalp"):
        ex, ez = face.eye
        nu, ns, b = face.nose_up, face.nose, face.blush
        front = s.head[:, 1] > 0.03
        if name in ("head", "rim"):
            # Cheeks: warm, wide, with a lighter apple in the middle of them.
            c = shade(c, 0.50 * b * spot((0.0590, 0.078, -0.0430), (0.0260, 0.05, 0.0185)), red)
            c *= (1.0 + 0.045 * spot((0.0500, 0.090, -0.0350), (0.0120, 0.05, 0.0090)))[:, None]
            # The nose: a clear small shade under its tip that runs up one side, and a light on the tip.
            c = shade(c, 0.62 * spot((0.0, 0.104, -0.0508 + nu), (0.0125 * ns, 0.03, 0.0036)), vec(0.62, 0.34, 0.31))
            c = shade(c, 0.40 * spot((0.0135 * ns, 0.098, -0.0430 + nu), (0.0046 * ns, 0.03, 0.0080)), vec(0.72, 0.44, 0.39))
            side = np.exp(-(((s.head[:, 0] - 0.0105) / 0.0046) ** 2 + ((s.head[:, 2] + 0.016 - nu) / 0.0200) ** 2)) * front  # the bridge, away from the lamp
            c = shade(c, 0.30 * side, vec(0.76, 0.50, 0.45))
            c *= (1.0 + 0.10 * spot((0.0, 0.118, -0.0345 + nu), (0.0056 * ns, 0.03, 0.0056)))[:, None]
            # The eye lies in a soft hollow, and the brow throws a little shade.
            c = shade(c, 0.26 * spot((ex, 0.09, ez + 0.0245), (0.0270, 0.05, 0.0075)), vec(0.80, 0.52, 0.47))
            c = shade(c, 0.20 * spot((ex + 0.002, 0.09, ez - 0.0205), (0.0225, 0.05, 0.0048)), vec(0.82, 0.56, 0.54))
            # The mouth: its line firm to both corners, the lower lip full, a shade under it.
            mz, mw = face.mouth_at, face.mouth_wide
            u = s.head[:, 0] / mw
            dz = s.head[:, 2] - (mz + face.smile * u * u)
            c = shade(c, 0.80 * np.exp(-(((dz + 0.0004) / 0.00165) ** 2)) * (1.0 - smooth(1.00, 1.20, np.abs(u))) * front, vec(0.42, 0.17, 0.17))
            c = shade(c, 0.40 * np.exp(-(((dz + 0.0062) / 0.0034) ** 2)) * (1.0 - smooth(0.45, 0.85, np.abs(u))) * front, vec(0.95, 0.60, 0.58))
            c = shade(c, 0.34 * spot((0.0, 0.10, mz - 0.0142), (0.0150, 0.03, 0.0032)), vec(0.70, 0.44, 0.40))
            c = shade(c, 0.34 * spot((mw + 0.0034, 0.095, mz + face.smile + 0.0006), (0.0036, 0.03, 0.0040)), vec(0.66, 0.40, 0.36))
        if name == "ear":
            c = shade(c, 0.20, red)
        elif getattr(s.person.hair, "fade", None) and name in ("head", "scalp", "neck"):
            c = shaved(s, c)
        if name in ("neck", "head"):
            c = one_neck(s, c)
    else:  # arms, legs and hands: rosy at the joints, dark between the fingers
        c = shade(c, np.clip(0.55 * (1.0 - s.open), 0.0, 1.0), WARM * 0.8)
        if kind == "hand":
            z = s.extra["local"][:, 2]
            c = shade(c, 0.22 * np.exp(-(((z + 0.064) / 0.012) ** 2)), red)
    return c


def eye(s: Spots) -> np.ndarray:
    """A bigger iris, a deep pupil, a bright window and a small light below: eyes that are seen from afar."""
    face = s.person.face
    x, z = s.extra["ball"][:, 0], s.extra["ball"][:, 1]
    c = np.ones((len(s), 3)) * lin("f7f2ea")
    top, low = face.lids(np.clip(x / face.eye_wide, -1, 1))
    c = shade(c, 0.80 * smooth(0.0100, 0.0008, top - z), vec(0.46, 0.42, 0.56))
    c = shade(c, 0.25 * smooth(0.004, 0.0, z - low), vec(0.80, 0.66, 0.66))
    u = np.clip(x / face.eye_wide, -1, 1)
    c = shade(c, 0.50 * smooth(0.78, 1.0, -u) + 0.35 * smooth(0.84, 1.0, u), vec(0.95, 0.66, 0.62))
    cx, cz, big = -0.0020, 0.0010 + 0.35 * (face.eye_up - face.eye_low) * 0.5, 0.0182 * face.eye_up / 0.0200
    dx, dz = x - cx, z - cz
    r, a = np.hypot(dx, dz) / big, np.arctan2(dz, dx)
    ring, light, dark = (lin(k) for k in face.iris)
    fibre = 0.5 + 0.5 * np.sin(a * 19.0 + 1.6 * np.sin(a * 5.0)) * smooth(0.34, 0.65, r) * (1.0 - smooth(0.80, 0.96, r))
    iris = np.ones((len(s), 3)) * ring
    iris = lay(iris, light * 1.10, 0.95 * smooth(0.38, -0.80, dz / big) * smooth(0.34, 0.56, r) * (0.70 + 0.30 * fibre))
    iris = lay(iris, light * 1.55 + 0.02, 0.60 * np.exp(-(((dz / big + 0.62) / 0.20) ** 2 + (dx / big / 0.50) ** 2)))
    iris = lay(iris, dark, 0.85 * smooth(0.20, 0.95, dz / big))
    iris = lay(iris, dark * 0.55, smooth(0.78, 0.94, r))
    iris = lay(iris, lin("0c0605"), 1.0 - smooth(0.46, 0.53, r))
    c = lay(c, iris, 1.0 - smooth(0.965, 1.030, r))
    glint = 1.0 - smooth(0.90, 1.06, np.hypot((s.lamp * dx / big - 0.33) / 0.280, (dz / big - 0.40) / 0.310))
    small = 1.0 - smooth(0.80, 1.10, np.hypot((s.lamp * dx / big + 0.40) / 0.140, (dz / big + 0.44) / 0.150))
    return lay(lay(c, vec(1.0, 1.0, 1.0), glint), vec(1.0, 0.98, 0.95), 0.90 * small)


def hair(s: Spots) -> np.ndarray:
    """Clumps over a darker layer: what lies deep between them, near the head, or in the lower rows (Lock.under) is dark; the clumps'
    backs and tips are light."""
    if getattr(s.piece, "choice", "") == "hair_b":  # the other head of hair this model can have
        own = s.person.hair
        s.person.hair = own.other
        try:
            return _hair(s)
        finally:
            s.person.hair = own
    return _hair(s)


def _hair(s: Spots) -> np.ndarray:
    c = paint.hair(s)
    n = len(s)
    if getattr(s.person.hair, "fade", None):  # cut to a block of small tufts: light on each, dark between them
        tufts = np.clip(0.75 * np.clip(-s.fold, 0, 1) + 0.80 * smooth(0.88, 0.40, s.open), 0.0, 0.95)
        return np.minimum(shade(c, tufts, ROOTS) * (1.0 + 0.42 * np.clip(s.fold, 0, 1) + 0.12 * s.n[:, 2])[:, None], 1.6)
    if not s.person.hair.locks:  # cut to a shape: the close sides are the dark layer
        close = 1.0 - smooth(0.040, 0.085, s.head[:, 2])
        return np.minimum(shade(c, np.clip(0.55 * close + 0.60 * smooth(0.80, 0.34, s.open), 0.0, 0.95), ROOTS) * (1.0 + 0.12 * (1.0 - close))[:, None], 1.6)
    total, low, back, end = np.full(n, 1e-9), np.zeros(n), np.zeros(n), np.zeros(n)
    for i, idx, d, across, along, _way in s.person.hair.over(s.head):
        w = np.exp(-np.clip(d + 0.004, 0.0, 1.0) / 0.0016)
        low[idx] += w * getattr(s.person.hair.locks[i], "under", 0.0)
        back[idx] += w * (1.0 - smooth(0.10, 0.85, np.abs(across)))
        end[idx] += w * smooth(0.45, 1.0, along)
        total[idx] += w
    share = np.clip(total / 0.02, 0.0, 1.0)
    low, back, end = low / total * share, back / total * share, end / total * share
    between = 1.0 - share  # the cap itself
    deep = smooth(0.80, 0.34, s.open)
    # The layer under the clumps has strands of its own, that run back from the brow and down from the crown.
    turn = np.arctan2(s.head[:, 0], s.head[:, 1] + 0.012)
    up = np.arctan2(s.head[:, 2], np.hypot(s.head[:, 0], s.head[:, 1] + 0.012))
    strand = noise(np.stack([turn * 0.22 * np.cos(up) + 0.0 * up, 0.012 * up], -1), 0.0042, 81) * 0.6 + noise(np.stack([turn * 0.22 * np.cos(up), 0.010 * up + 0.3], -1), 0.0019, 82) * 0.4
    dark = np.clip(low + between, 0.0, 1.0)
    c = shade(c, np.clip(0.62 * deep + 0.92 * low + 0.94 * between, 0.0, 0.98) * np.clip(1.0 + 0.40 * strand * dark, 0.0, 1.25), ROOTS)
    c = shade(c, 0.40 * np.clip(-s.fold, 0, 1), ROOTS)
    lit = back * (1.0 - low) * (1.0 - 0.8 * deep)
    c *= (1.0 + 0.16 * lit + 0.10 * end * (1.0 - deep))[:, None]
    return np.minimum(c, 1.6)


HANDS = {"skin": skin, "ear": skin, "rim": skin, "hand": skin, "eye": eye, "hair": hair, "top": top, "hood": hood, "tee": top, "plain_top": top, "chino": trousers, "pocket": pocket, "rib": rib, "rolled": rolled,
         "belt": belt, "sock": sock, "shoe": shoe, "sole": sole, "jacket": jacket, "shirt": jacket, "under": top, "jumper": jumper, "vest": vest, "collar": collar, "bib": leather, "strap": strap, "strap_knit": knitted,
         "glove": glove, "scarf": scarf, "bag": bag, "straw": straw, "skirt": skirt, "denim": denim, "kite": kite, "netting": netting, "hide": hide, "loaf": loaf, "petals": petals, "wing": wing, "stalk": in_own("7c9a4c"), "leaf": in_own("5f8a45", 0.30, 0.022), "reed": in_own("84502c", 0.20, 0.012)}
"""Who paints what, before folk_paint.HANDS is asked."""


def armpit(s: Spots) -> np.ndarray:
    """0 to 1: the trunk's side and the inside of the arm beside it. While they are sculpted the arm hangs close by and the two shade each
    other; alive it is on a hip or in the air, and the black patch baked there would look like a hole."""
    from folk_layers import UPPER, arm_at
    q = s.p.copy()
    q[:, 0] = np.abs(q[:, 0])
    a, r, _w = arm_at(q)
    middle = np.where(a > UPPER, F.elbow[0] + (a - UPPER) * F.hand_way[0], F.shoulder[0] + a * (F.elbow[0] - F.shoulder[0]) / UPPER)
    return smooth(0.014, -0.010, q[:, 0] - middle) * smooth(0.150, 0.105, r) * smooth(0.070, 0.100, q[:, 0]) * smooth(0.025, 0.055, a) * smooth(0.44, 0.34, a)


def aired(hand):
    """A painter that knows the arm will move (armpit)."""
    def painter(s: Spots) -> np.ndarray:
        s.open = 1.0 - (1.0 - s.open) * (1.0 - 0.80 * armpit(s))
        return hand(s)
    return painter


HANDS = {name: aired(hand) for name, hand in HANDS.items()}
