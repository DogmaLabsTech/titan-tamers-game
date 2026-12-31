"""More heads of hair for the townsfolk (build_folk.py), out of folk_hair.py's locks: a bob, two puffs, long waves, two
braids, a mop of curls, a short crop, a curtain cut, and what sticks out from under a cap; and what is worn on the head:
a cap, a hair band, glasses. Measured from the head's middle, as folk_head.py.
"""

import math

import numpy as np

import folk_sdf as sdf
from folk_body import lofted, stick
from folk_hair import Hair, Lock, Scalp, cap_of, hairline
from folk_head import Face, ribbon
from folk_mesh import Piece
from folk_sdf import ease, unit, vec


def dice_of(seed: int):
    dice = np.random.default_rng(seed)
    return lambda a, b: float(dice.uniform(a, b))


def curl(at: np.ndarray, out: np.ndarray, big: float, long: float, r, turns: float = 1.35, thick: float = 0.5) -> Lock:
    """A corkscrew curl that grows from `at` along `out`."""
    out = unit(out[None])[0]
    side = unit(np.cross(out, vec(r(-1, 1), r(-1, 1), r(-0.3, 1)))[None])[0]
    up = np.cross(out, side)
    a0, way = r(0, 6.28), 1.0 if r(0, 1) > 0.5 else -1.0
    t = np.linspace(0, 1, 9)
    a = a0 + way * t * turns * 2 * math.pi
    wide = big * (0.75 + 0.35 * np.sin(t * math.pi))
    path = at + (t * long)[:, None] * out + (np.cos(a) * wide)[:, None] * side + (np.sin(a) * wide)[:, None] * up
    return Lock(path, big * thick * 1.25, big * thick, root=0.75, full=0.45, tip=0.70)


def under_fringe(s: Scalp, r, swept: float = 0.0, count: int = 13, off: float = 0.0098, back: float = 62.0, start: float = 0.0) -> list:
    """The hair that grows from the brow's edge, drawn back: it comes out of the cap a finger over the brow's edge, so that the edge itself is the cap's thin one."""
    out = []
    for k in range(count):
        turn = -46.0 + 92.0 * k / (count - 1) + r(-2, 2)
        low = 27.5 + start - abs(turn) * 0.05 + r(-1.5, 1.5)
        out.append(Lock(s.path([(turn, low + 1, -0.0070), (turn * 1.03 - swept * 0.3, low + 7, 0.0012), (turn * 1.12 - swept, low + 18, off * 0.85), (turn * 1.22 - swept * 1.6, 56, off + 0.001), (turn * 1.3 - swept * 2, back, off - 0.002)]),
                        0.0150 * r(0.9, 1.15), 0.0056, root=0.70, full=0.45, tip=0.5))
    return out


def over(s: Scalp, a: np.ndarray, b: np.ndarray, lift: float, more: float = 0.0) -> list:
    """Two places between a and b that lie `lift` over the skull."""
    out = []
    for k in (0.33, 0.67):
        m = a * (1 - k) + b * k
        w = unit((m - vec(0, -0.012, 0.012))[None])[0]
        on = sdf.march(s.face.skull, (vec(0, -0.012, 0.012) + w * 0.2)[None], -w[None], 0.199)[0]
        out.append(on + w * (lift + more * math.sin(k * math.pi)))
    return out


# ---------------------------------------------------------------- girls

def swept_front(s: Scalp, r, part: float) -> list:
    """The front, swept from a side parting to both sides."""
    out = []
    for k, (w1, w2, w3, wide) in enumerate((((-4, 50, 0.0220), (-28, 38, 0.0225), (-62, 14, 0.0160), 0.0190), ((-12, 56, 0.0245), (-42, 45, 0.0245), (-74, 18, 0.0190), 0.0200),
                                            ((22, 49, 0.0210), (38, 37, 0.0215), (62, 13, 0.0160), 0.0180), ((28, 57, 0.0230), (52, 46, 0.0235), (76, 18, 0.0190), 0.0190))):
        out.append(Lock([s.at(part - (2 if k < 2 else -2), 58 + 3 * (k % 2), 0.010), s.at(*w1), s.at(*w2), s.at(*w3)], wide, 0.0095, root=0.5, full=0.48, tip=0.10))
    return out


def bob(face: Face, seed: int = 21, fringe: bool = True) -> Hair:
    """A smooth bob to the chin, its ends turned in, with a full fringe to the brows, or the front swept from a side parting."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    # The curtain round the head: an inner row, then an outer one that hides its gaps.
    for row, (count, off, long) in enumerate(((17, 0.012, 0.0), (18, 0.0195, 0.006))):
        for k in range(count):
            turn = 58.0 + (302.0 - 58.0) * (k + 0.5 * row) / (count - 1 + row) + r(-2, 2)
            a = math.radians(turn)
            side = math.sin(a)
            low = -0.098 - 0.010 * abs(math.cos(a)) * (math.cos(a) < 0) + long * 0.4 + r(-0.003, 0.003)
            wide = vec(0.112 + off * 0.55, 0.118 + off * 0.55, 0)
            on = lambda z, grow=0.0, slip=0.0: vec(math.sin(a + slip) * (wide[0] + grow), -0.014 + math.cos(a + slip) * (wide[1] + grow), z)
            top = s.at(turn + r(-4, 4), 66, off * 0.8)
            slip = r(-0.05, 0.05)
            locks.append(Lock([s.at(turn, 82, off * 0.6), top, s.at(turn, 36, off), on(-0.012, 0.0), on(-0.055, 0.0030, slip * 0.5), on(low, -0.004, slip), on(low - 0.014, -0.020, slip)],
                              0.0225 * r(0.95, 1.08), 0.0080, root=0.55, full=0.62, tip=0.62))
    # The fringe: straight down to the brows, a shade longer at the temples.
    if not fringe:
        locks += under_fringe(s, r, 0.0) + swept_front(s, r, 14.0)
    for row, (count, off) in enumerate(((10, 0.0120), (9, 0.0180)) if fringe else ()):
        for k in range(count):
            turn = -50.0 + 100.0 * (k + 0.5 * row) / (count - 1 + row) + r(-1.5, 1.5)
            low = 11.5 - 5.5 * (abs(turn) / 50.0) ** 2 + r(-1.2, 1.2) + 1.0 * row
            locks.append(Lock([s.at(turn * 0.55, 78, off * 0.8), s.at(turn * 0.86, 58, off + 0.004), s.at(turn, 38, off + 0.004), s.at(turn * 1.02, 24, off + 0.002), s.at(turn * 1.02 + r(-1, 1), low, off * 0.72)],
                              0.0180 * r(0.94, 1.08), 0.0066, root=0.5, full=0.66, tip=0.52))
    # The crown, laid over from a soft parting.
    for turn, up in ((16, 70), (-16, 70), (50, 66), (-50, 66), (95, 64), (-95, 64), (140, 62), (-140, 62), (180, 62)):
        a, b = s.at(turn * 0.3, 86, 0.016), s.at(turn, up - 28, 0.0215)
        locks.append(Lock([a, s.at(turn * 0.9, up, 0.0225), b], 0.0260, 0.0095, root=0.5, full=0.5, tip=0.25))
    return Hair(face, locks, cap_of(face, 0.0080, 0.004, front=0.058))


PUFFS = [vec(s * 0.0850, -0.0400, 0.1060) for s in (1.0, -1.0)]


def puffs(face: Face, seed: int = 31) -> Hair:
    """Two round puffs of tight curls, the hair drawn smooth to them from a middle parting."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    for side, tie in zip((1.0, -1.0), PUFFS):
        base = unit((tie - vec(0, -0.012, 0.012))[None])[0]
        foot = sdf.march(face.skull, (vec(0, -0.012, 0.012) + base * 0.2)[None], -base[None], 0.199)[0]
        starts = [(5, 34), (16, 29), (30, 26), (44, 22), (58, 15), (72, 4), (90, 8), (106, 4), (122, -6), (138, -18), (154, -26), (171, -31), (176, -12), (177, 12), (176, 34), (174, 56), (120, 86), (8, 76), (5, 56)]
        for turn, up in starts:
            a = s.at(side * turn, up - 1.0, -0.004)
            b = foot + unit((a - foot)[None])[0] * 0.012 + base * 0.006
            locks.append(Lock([a, s.at(side * turn, up + (3 if turn > 10 and turn < 170 else 0), 0.0036), *over(s, a, b, 0.0088, 0.002), b], 0.0150 * r(0.92, 1.1), 0.0062, root=0.6, full=0.5, tip=0.45))
        # The puff: curls out from its middle all round.
        middle = foot + base * 0.060
        n = 44
        for k in range(n):
            z = 1.0 - 2.0 * (k + 0.5) / n
            phi = k * 2.399963
            way = vec(math.cos(phi) * math.sqrt(1 - z * z), math.sin(phi) * math.sqrt(1 - z * z), z)
            if way @ base < -0.80:
                continue
            locks.append(curl(middle + way * (0.0345 + r(-0.002, 0.002)), way, 0.0148 * r(0.92, 1.1), 0.0240 * r(0.9, 1.1), r, 1.2, 0.66))
        locks.append(Lock([foot, foot + base * 0.03, middle + base * 0.02], 0.052, 0.052, out=vec(0, 0, 1.0), root=0.8, full=0.6, tip=0.8))
    # Small curls that slip out at the brow and the temples.
    for turn, up in ((-3, 27), (52, 12), (-52, 12), (66, -6), (-66, -6)):
        locks.append(curl(s.at(turn, up, 0.003), s.at(turn, up, 0.02) - s.at(turn, up, 0.0) + vec(0, 0, -0.02), 0.0052, 0.0180, r, 1.2, 0.42))
    hair = Hair(face, locks, cap_of(face, 0.0052, 0.0))
    hair.rays = 420
    hair.reaches = (0.230, 0.265)
    return hair


def puff_ties(region: str = "extra") -> list:
    """A soft ring round the foot of each puff."""
    out = []
    for tie in PUFFS:
        base = unit((tie - vec(0, -0.012, 0.012))[None])[0]
        u = unit(np.cross(base, vec(0, 1.0, 0.2))[None])[0]
        v = np.cross(base, u)
        middle = vec(0, -0.012, 0.012) + base * (np.linalg.norm(tie - vec(0, -0.012, 0.012)) - 0.0190)
        a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
        out.append(stick("scrunchie", middle + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) * 0.0315, [0.0085 + 0.0014 * (k % 2) for k in range(20)], 7, region, "scrunchie", closed=True))
    return out


def waves(face: Face, seed: int = 41) -> Hair:
    """Long loose waves from a side parting, down the back and in front of one shoulder."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    part = 14.0
    # Down the back and the sides, inner row and outer row; the lower half swings (chain "tail").
    for row, (count, off, wide) in enumerate(((10, 0.012, 0.0300), (11, 0.0215, 0.0300))):
        for k in range(count):
            turn = 92.0 + (268.0 - 92.0) * (k + 0.5 * row) / (count - 1 + row)
            a = math.radians(turn)
            wave = 0.0075 + r(-0.002, 0.002)
            grow = lambda z: 0.010 * ease((-0.02 - z) / 0.12) - 0.014 * ease((-0.20 - z) / 0.08)
            on = lambda z, w: vec(math.sin(a) * (0.108 + off * 0.5 + grow(z) * 0.6) + w * math.cos(a), -0.020 + math.cos(a) * (0.112 + off * 0.6 + grow(z)) - w * math.sin(a), z)
            low = -0.258 + 0.040 * (abs(turn - 180.0) / 88.0) ** 2 + r(-0.008, 0.008)
            locks.append(Lock([s.at(turn * 0.98, 78, off * 0.6), s.at(turn, 54, off), s.at(turn, 22, off * 1.02), on(-0.050, wave), on(-0.115, -wave * 1.3), on(-0.185, wave * 1.5), on(low, wave * 0.4)],
                              wide * r(0.95, 1.05), 0.0105, root=0.45, full=0.58, tip=0.05, bones="tail"))
    # In front of the ears: long strands that fall before the shoulders.
    for side, long in ((1.0, 1.0), (-1.0, 0.92)):
        for j, (turn, off, y, x) in enumerate(((58, 0.016, 0.040, 0.1090), (72, 0.0195, 0.012, 0.1180), (84, 0.020, -0.018, 0.1210))):
            w = 0.005 * (1 if j % 2 else -1)
            locks.append(Lock([s.at(part + side * 8, 66, 0.013), s.at(side * turn * 0.8, 50, off + 0.004), s.at(side * turn, 24, off), vec(side * x, y, -0.030), vec(side * (x + 0.004), y + 0.004 + w, -0.090 * long),
                               vec(side * (x - 0.006), y + 0.018 - w, -0.150 * long), vec(side * (x - 0.020), y + 0.032 + w, -0.205 * long)], 0.0205 * r(0.95, 1.05), 0.0100, out=vec(side, 0.35, 0.05), root=0.5, full=0.62, tip=0.16))
    locks += under_fringe(s, r, 0.0)
    locks += swept_front(s, r, part)
    # The crown.
    for turn, up in ((60, 74), (-50, 72), (110, 70), (-100, 70), (150, 68), (-150, 68), (180, 70)):
        locks.append(Lock([s.at(part, 74, 0.013), s.at(turn, up, 0.0230), s.at(turn, up - 28, 0.0235)], 0.0265, 0.0100, root=0.5, full=0.5, tip=0.25))
    hair = Hair(face, locks, cap_of(face, 0.0080))
    hair.low = -0.300
    hair.tails = {"tail": [vec(0, -0.120, -0.045), vec(0, -0.138, -0.120), vec(0, -0.138, -0.195), vec(0, -0.126, -0.275)]}
    return hair


def braids(face: Face, seed: int = 51) -> Hair:
    """Two braids that hang before the shoulders, a middle parting, a few light strands on the brow."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    tails = {}
    for side, name in ((1.0, "tailR"), (-1.0, "tailL")):
        tie = vec(side * 0.1030, -0.0420, -0.0560)
        starts = [(4, 40), (12, 32), (24, 27), (38, 24), (52, 20), (64, 10), (78, 4), (96, 14), (176, 34), (176, 14), (175, -8), (172, -28), (156, -30), (140, -24), (4, 60), (6, 78), (170, 74), (176, 54)]
        for turn, up in starts:
            a = s.at(side * turn, up - 1.0, -0.006 if turn < 100 or up < 0 else 0.004)
            b = tie + unit((a - tie)[None])[0] * 0.008
            locks.append(Lock([a, s.at(side * turn, up + (3 if 10 < turn < 170 else 0), 0.0040), *over(s, a, b, 0.0120, 0.004), b], 0.0215 * r(0.95, 1.08), 0.0080, root=0.6, full=0.5, tip=0.5))
        for turn, up, lift in ((40, 62, 0.018), (80, 58, 0.019), (120, 56, 0.019), (155, 50, 0.018)):  # over the top
            a = s.at(side * 5, 74 if turn < 100 else 70, 0.009)
            b = tie + vec(side * 0.004, 0, 0.012)
            locks.append(Lock([a, s.at(side * turn, up, lift), s.at(side * min(turn, 125), 16, 0.0165), b], 0.0230, 0.0092, root=0.5, full=0.5, tip=0.35))
        # The braid: plaits laid over each other, left and right in turn.
        spine = np.array([tie, vec(side * 0.1150, -0.010, -0.092), vec(side * 0.1110, 0.040, -0.140), vec(side * 0.0980, 0.0850, -0.188), vec(side * 0.0900, 0.0990, -0.240), vec(side * 0.0860, 0.1000, -0.292)])
        from scipy.interpolate import CubicSpline
        at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(spine, axis=0), axis=1))])
        curve = CubicSpline(at, spine)
        n = 11
        step = at[-1] * 0.93 / n
        for k in range(n):
            t = (k + 0.2) * step
            size = 1.0 - 0.32 * (k / n) ** 1.3
            c0, c1, c2 = curve(t), curve(t + step * 1.0), curve(t + step * 2.1)
            way = unit((c2 - c0)[None])[0]
            face_out = unit((vec(side * 0.75, 0.65, 0.0) - way * (vec(side * 0.75, 0.65, 0.0) @ way))[None])[0]
            across = np.cross(way, face_out) * (1.0 if k % 2 else -1.0)
            locks.append(Lock([c0 + across * 0.0165 * size + face_out * 0.001, c1 + across * 0.0150 * size + face_out * 0.0080 * size, c2 - across * 0.0040 * size + face_out * 0.0055 * size], 0.0125 * size, 0.0105 * size,
                              out=face_out, root=0.75, full=0.45, tip=0.35, bones=name))
        locks.append(Lock([curve(at[-1] * f) for f in (0.0, 0.3, 0.6, 0.9)], 0.0125, 0.0110, out=vec(side, 0.4, 0.1), root=0.9, full=0.3, tip=0.6, bones=name))
        end = curve(at[-1] * 0.965)
        for x, y in ((0.0, 0.006), (0.006, -0.003), (-0.006, -0.003)):  # its tuft
            locks.append(Lock([end + vec(0, 0, 0.010), end + vec(x * 1.4, y * 1.4, -0.018), end + vec(x * 0.8, y * 0.8, -0.046)], 0.0090, 0.0075, out=vec(side * 0.3, 1.0, 0), root=0.6, full=0.4, tip=0.08, bones=name))
        tails[name] = [curve(at[-1] * 0.36), curve(at[-1] * 0.62), curve(at[-1] * 0.86), end + vec(0, 0, -0.044)]
        tails[name + ":tie"] = end
    # Light strands on the brow.
    for side in (1.0, -1.0):
        for w1, w2, w3, wide in (((10, 46, 0.018), (30, 33, 0.0185), (50, 14, 0.0110), 0.0125), ((18, 52, 0.020), (44, 42, 0.0205), (66, 14, 0.0135), 0.0135)):
            locks.append(Lock([s.at(side * 3, 58, 0.008)] + [s.at(side * w[0], w[1] + r(-1, 1), w[2]) for w in (w1, w2, w3)], wide, 0.0075, root=0.5, full=0.45, tip=0.06))
    hair = Hair(face, locks, cap_of(face, 0.0070))
    hair.low = -0.370
    hair.ties = [tails.pop("tailR:tie"), tails.pop("tailL:tie")]
    hair.tails = tails
    return hair


def braid_ties(hair: Hair, region: str = "extra") -> list:
    out = []
    a = np.linspace(0, 2 * math.pi, 14, endpoint=False)
    for at in hair.ties:
        out.append(stick("braid_tie", at + vec(0, 0, 0.002) + np.stack([np.cos(a) * 0.0088, np.sin(a) * 0.0080, 0 * a], -1), [0.0046] * 14, 6, region, "scrunchie", closed=True))
    return out


# ---------------------------------------------------------------- boys

def curls(face: Face, seed: int = 61) -> Hair:
    """A mop of springy curls, short over the ears, tumbling on to the brow."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    n = 156
    for k in range(n):
        z = 1.0 - 1.45 * (k + 0.5) / n
        turn = math.degrees(k * 2.399963) % 360.0
        up = math.degrees(math.asin(np.clip(z, -1, 1)))
        t = abs((turn + 180.0) % 360.0 - 180.0)
        line = np.interp(t, [0, 40, 56, 68, 84, 100, 124, 180], [24, 25, 22, 8, 0, 4, -16, -30])
        if up < line:
            continue
        full = ease((up - line) / 40.0) * (1.0 if t < 120 else 0.8)
        at = s.at(turn, up, 0.006 + 0.012 * full)
        way = at - s.at(turn, up, 0.0) + vec(0, 0, -0.004 if up < 45 else 0.0) + vec(0, 0.004, 0) * (t < 60)
        big = 0.0088 + 0.0042 * full
        locks.append(curl(at, way, big * r(0.9, 1.12), (0.014 + 0.014 * full) * r(0.9, 1.15), r))
    # On the brow: curls that hang over the edge.
    for turn, up, down in ((-38, 27, 0.024), (-22, 29, 0.034), (-6, 30, 0.028), (10, 30, 0.036), (26, 29, 0.026), (42, 26, 0.024)):
        at = s.at(turn, up + 6, 0.017)
        locks.append(curl(at, vec(0.002 * turn / 10, 0.55, -1.0), 0.0112, down, r, 1.5))
        locks.append(curl(s.at(turn + 7, up + 16, 0.020), vec(0, 0.9, -0.3), 0.0120, 0.024, r))
    hair = Hair(face, locks, cap_of(face, 0.0125, 0.006))
    hair.rays = 260
    return hair


def crop(face: Face, seed: int = 71) -> Hair:
    """Cut very short: close at the sides, a finger high on top, with a clean edge at the brow."""
    line = dict(front=0.0660, temple=0.0420, burn=-0.016, nape=-0.066)

    def cap(p: np.ndarray) -> np.ndarray:
        turn = np.arctan2(p[:, 0], p[:, 1] + 0.012)
        above = p[:, 2] - hairline(p, **line)
        top = ease((p[:, 2] - 0.052) / 0.040)
        fine = 0.0007 * np.sin(p[:, 0] * 620.0 + 2.0 * np.sin(p[:, 1] * 410.0)) * np.sin(p[:, 1] * 560.0 + 1.7 * np.sin(p[:, 2] * 380.0)) * np.sin(p[:, 2] * 590.0)
        return face.skull(p) - 0.0072 * ease(above / 0.0085) - 0.0100 * top + 0.0040 - fine * (0.5 + top) - 0.0003 * np.sin(turn * 60.0) * 0.0
    hair = Hair(face, [], cap)
    hair.line = line
    hair.short = True
    hair.grid_step = 2
    return hair


def curtains(face: Face, seed: int = 81) -> Hair:
    """Straight hair parted near the middle, falling in two soft wings beside the brow, short at the neck."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    part = 9.0
    for up0, up1, off, count, wide in ((4, -27, 0.0085, 12, 0.0185), (26, -8, 0.0125, 12, 0.0205), (48, 8, 0.0180, 12, 0.0225)):  # the back and the sides
        for k in range(count):
            turn = 82.0 + (278.0 - 82.0) * k / (count - 1) + r(-3, 3)
            side = min(abs(turn - 180.0) / 100.0, 1.0)
            low = up1 + (20.0 * side if up0 == 4 else 0.0) + r(-3, 3)
            locks.append(Lock(s.path([(turn, up0 + 12, off * 0.7), (turn + r(-3, 3), (up0 + low) / 2 + 3, off * 1.15), (turn + r(-4, 4), low, off * 0.6 + 0.002)]), wide * r(0.94, 1.08), 0.0068, root=0.8, full=0.45, tip=0.14))
    for turn, up in ((60, 72), (105, 68), (150, 64), (180, 64), (-150, 64), (-105, 68), (-60, 72)):  # the crown
        locks.append(Lock([s.at(part, 76, 0.013), s.at(turn, up, 0.0265), s.at(turn, up - 30, 0.0245)], 0.0255, 0.0105, root=0.5, full=0.5, tip=0.16))
    locks += under_fringe(s, r, 0.0, off=0.0085)
    # The wings: each lock rises at the parting, bows out over the brow and ends in a point beside the eye.
    for side in (1.0, -1.0):
        for k, (start, mid, low, off, wide) in enumerate(((54, (24, 50), (47, 15), 0.0205, 0.0165), (57, (30, 52), (56, 8), 0.0235, 0.0180), (61, (38, 53), (66, 4), 0.0260, 0.0190), (66, (48, 55), (77, 2), 0.0265, 0.0200), (71, (62, 56), (90, 4), 0.0255, 0.0205))):
            turn1, up1 = mid
            turn2, up2 = low
            locks.append(Lock([s.at(part + side * 1.5, start, 0.010), s.at(part + side * turn1 * 0.45, start + 1.5, off * 0.98), s.at(side * turn1, up1 - 8, off + 0.0035), s.at(side * (turn1 * 0.35 + turn2 * 0.65), up1 * 0.45 + up2 * 0.55, off), s.at(side * turn2 + r(-1.5, 1.5), up2 + r(-1.5, 1.5), 0.0125)],
                              wide * r(0.96, 1.05), 0.0088, root=0.45, full=0.50, tip=0.06))
    for t0, u0, t1, u1, off in ((150, 74, 128, 56, 0.036), (-140, 74, -118, 58, 0.035), (178, 72, 192, 50, 0.036)):
        a, b = s.at(t0, u0, 0.018), s.at(t1, u1, off)
        locks.append(Lock([a, (a + b) / 2 + unit((a + b)[None])[0] * 0.010, b], 0.0110, 0.0065, root=0.8, full=0.35, tip=0.05))
    return Hair(face, locks, cap_of(face, 0.0085, 0.008))


# ---------------------------------------------------------------- the cap, and the hair under it

CAP_TILT = 0.30
"""How far a cap's rim climbs from the back to the front."""


def cap_rim(turn: np.ndarray) -> np.ndarray:
    """The height of a cap's edge at each turn round the head (radians)."""
    return 0.033 + 0.024 * np.cos(turn)


def under_cap(face: Face, seed: int = 91) -> Hair:
    """What shows of a boy's hair under a cap: the sides, the back, a few ends on the brow and before the ears."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    for up0, up1, off, count, wide in ((-3, -28, 0.0085, 12, 0.0190), (2, -15, 0.0125, 12, 0.0200)):
        for k in range(count):
            turn = 78.0 + (282.0 - 78.0) * k / (count - 1) + r(-4, 4)
            side = min(abs(turn - 180.0) / 100.0, 1.0)
            low = up1 + (23.0 * side if up0 == -3 else 14.0 * side) + r(-4, 4)
            flick = r(0.0, 0.006)
            locks.append(Lock(s.path([(turn, up0 + 9 + 14.0 * side, 0.0060), (turn + r(-4, 4), (up0 + 9 + 14.0 * side + low) / 2, off * 1.05), (turn + r(-9, 9), low, off * 0.6 + 0.003 + flick)]), wide * r(0.92, 1.1), 0.0068, root=0.8, full=0.42, tip=0.12))
    for side in (1.0, -1.0):
        locks.append(Lock(s.path([(side * 64, 20, 0.007), (side * 70, 4, 0.0090), (side * 73, -14, 0.0040)]), 0.0110, 0.0052, root=0.9, full=0.3, tip=0.12))
        locks.append(Lock(s.path([(side * 50, 24, 0.006), (side * 60, 12, 0.0095), (side * 66, -2, 0.0060)]), 0.0105, 0.0052, root=0.8, full=0.35, tip=0.08))
    for t0, t1, up in ((-36, -48, 12), (-22, -36, 15), (-6, -20, 14), (14, 4, 17), (32, 40, 15)):
        locks.append(Lock(s.path([(t0, 30, 0.0050), (t0 * 0.7 + t1 * 0.3, 25, 0.0095), (t1, up, 0.0085)]), 0.0135, 0.0060, root=0.8, full=0.40, tip=0.06))
    line = dict(front=0.060)
    return Hair(face, locks, cap_of(face, 0.0040, 0.0, **line))


def cap(face: Face, region: str = "extra", front: str = "trim") -> list:
    """A ball cap: six panels, a button, a curved brim, the edge's thickness."""
    n, rows = 48, 12
    a = np.linspace(-math.pi, math.pi, n, endpoint=False)
    crown = vec(0.0, -0.016, 0.0)
    grid, inner = [], []
    for j in range(rows):
        t = j / (rows - 1)
        z0 = cap_rim(a)
        up = t * math.pi / 2.0
        # A dome a little taller in front, over the skull and the hair pressed under it.
        rx, ry = 0.1200, 0.1370
        tall = 0.118 + 0.006 * np.cos(a)
        rr = np.cos(up) ** 0.62
        seam = 0.0011 * np.exp(-((np.abs(((a / (2 * math.pi) * 6.0) % 1.0) - 0.5) - 0.5) / 0.05) ** 2)
        x = np.sin(a) * (rx * rr - seam)
        y = crown[1] + np.cos(a) * (ry * rr - seam)
        grid.append(np.stack([x, y, z0 * (1 - t) + 0.033 * t + tall * math.sin(up) ** 1.05], -1))
    grid = np.array(grid)
    grid[-1] = grid[-1].mean(0)
    panel = lofted("cap", grid[:-1], None, region, None, 1.0, "cap_cloth")
    top_ring = grid[-2]
    middle = grid[-1][0] + vec(0, 0, 0.0005)
    lid = Piece("cap_top", np.concatenate([top_ring, [middle]]), [(k, (k + 1) % n, n) for k in range(n)], None, region, None, 1.0, "cap_cloth")
    if lid.normals[:, 2].mean() < 0:
        lid.faces, lid.normals = lid.faces[:, ::-1].copy(), -lid.normals
    rel = panel.points - vec(0, -0.016, 0.03)
    if (rel * panel.normals).sum() < 0:
        panel.faces, panel.normals = panel.faces[:, ::-1].copy(), -panel.normals
    out = [panel, lid]
    # The edge turned under, so that no gap shows between cap and hair.
    low = grid[0]
    inward = lambda k, dz: np.stack([low[:, 0] * k, (low[:, 1] + 0.016) * k - 0.016, low[:, 2] + dz], -1)
    edge = lofted("cap_edge", np.array([low, inward(0.988, -0.0022), inward(0.955, 0.0004), inward(0.90, 0.010)]), None, region, None, 0.8, "cap_cloth")
    if edge.normals[:, 2].mean() > 0:
        edge.faces, edge.normals = edge.faces[:, ::-1].copy(), -edge.normals
    out.append(edge)
    # The brim: a curved leaf, thicker than cloth.
    m, k = 21, 7
    half = math.radians(62.0)
    t = np.linspace(-half, half, m)
    rows_top, rows_low = [], []
    for j in range(k):
        f = j / (k - 1)
        reach = 0.062 * np.cos(t / half * math.pi / 2.0) ** 0.62 * f
        x = np.sin(t) * 0.1200 * (1.0 + 0.02 * f)
        y = -0.016 + np.cos(t) * 0.1370 + reach
        z = cap_rim(t) + 0.0025 - 0.013 * f * np.cos(t) - 0.013 * (np.abs(t) / half) ** 2 * f - 0.008 * (np.sin(t) ** 2) * f
        rows_top.append(np.stack([x, y - 0.004 * (f == 0), z + 0.0022 * (1.0 - 0.6 * f ** 4)], -1))
        rows_low.append(np.stack([x, y - 0.004 * (f == 0), z - 0.0022 * (1.0 - 0.6 * f ** 4)], -1))
    top = ribbon("brim", np.array(rows_top), region, 1.0, "brim", vec(0, 0, 1.0))
    under = ribbon("brim_under", np.array(rows_low), region, 0.6, "brim", vec(0, 0, -1.0))
    rim = ribbon("brim_edge", np.array([rows_top[-1], rows_low[-1]]), region, 0.8, "brim", vec(0, 1.0, 0))
    out += [top, under, rim]
    # A round patch in front, and the button.
    out.append(cap_patch(grid, front))
    b = grid[-1][0]
    ring = lambda r_, z: np.stack([b[0] + np.cos(a[::4]) * r_, b[1] + np.sin(a[::4]) * r_, np.full(n // 4, b[2] + z)], -1)
    knob = lofted("cap_knob", np.array([ring(0.0085, -0.001), ring(0.0080, 0.0030), ring(0.0050, 0.0050), ring(0.0002, 0.0055)]), None, front, None, 0.8, "plain")
    if knob.normals[:, 2].mean() < 0:
        knob.faces, knob.normals = knob.faces[:, ::-1].copy(), -knob.normals
    out.append(knob)
    return out


def cap_patch(grid: np.ndarray, region: str) -> Piece:
    """A round badge sewn on the cap's front."""
    from scipy.interpolate import RegularGridInterpolator
    rows, n = grid.shape[:2]
    a = np.linspace(-math.pi, math.pi, n, endpoint=False)
    look = RegularGridInterpolator((np.arange(rows), a), grid, bounds_error=False, fill_value=None)
    m = 24
    b = np.linspace(0, 2 * math.pi, m, endpoint=False)
    at = lambda r_: look(np.stack([4.1 + np.cos(b) * r_ * 2.1, np.sin(b) * r_ * 0.36], -1))
    middle = look(np.array([[4.1, 0.0]]))
    centre = vec(0, -0.016, 0.03)
    out = lambda q, k: q + unit(q - centre) * k
    points = np.concatenate([out(middle, 0.0030), out(at(0.6), 0.0030), out(at(0.93), 0.0030), out(at(1.0), 0.0002)])
    faces = [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)]
    for j in range(2):
        for i in range(m):
            c, d = 1 + j * m + i, 1 + j * m + (i + 1) % m
            faces += [(c, c + m, d + m), (c, d + m, d)]
    piece = Piece("cap_patch", points, faces, None, region, None, 1.3, "badge")
    if (piece.normals * (points - centre)).sum() < 0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    piece.normals = unit(piece.normals * 0.4 + unit(points - centre) * 0.6)
    way = np.concatenate([[[0, 0]], *[np.stack([np.sin(b) * k, np.cos(b) * k], -1) for k in (0.6, 0.93, 1.0)]])
    piece.uv = way * 0.030
    piece.extra["badge"] = way
    return piece


# ---------------------------------------------------------------- small things

def hair_band(face: Face, region: str = "extra", turn: float = 82.0, wide: float = 0.0115, off: float = 0.0335) -> list:
    """A broad cloth band over the crown, from ear to ear."""
    s = Scalp(face)
    n = 21
    rows = []
    a = np.linspace(-1.0, 1.0, n)
    path = np.array([s.at(math.copysign(turn, k) if abs(k) > 1e-6 else turn, 90.0 - 82.0 * abs(k), off - 0.0110 * abs(k) ** 2) for k in a])
    path = path + vec(0, 0.020, 0) * (1.0 - np.abs(a) ** 2)[:, None]
    out_ = unit(path - vec(0, -0.012, 0.0))
    for across, lift in ((-1.0, -0.0060), (-0.94, 0.0000), (-0.4, 0.0022), (0.4, 0.0022), (0.94, 0.0000), (1.0, -0.0060)):
        rows.append(path + vec(0, 1.0, 0) * across * wide + out_ * lift)
    piece = ribbon("band", np.array(rows), region, 1.0, "scrunchie", vec(0, 0, 1.0))
    if (piece.normals * (piece.points - vec(0, -0.012, 0))).sum() < 0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    return [piece]


def glasses(face: Face, region: str = "extra", round_: float = 1.0, thick: float = 1.0, wide: float = 1.0, apart: float = 0.0) -> list:
    """Big round glasses that rest on the nose, their arms over the ears. round_: below 1 the glasses grow square; wide: how much wider
    each is; apart: how much farther (m) from the nose."""
    out = []
    ex, ez = face.eye
    ex += apart
    y = 0.1235
    n = 26 if round_ >= 0.0 else 40
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, si = np.cos(a), np.sin(a)
    p = 2.0 + (1.0 - round_) * 2.0
    rx = 0.0345 * wide * np.abs(c) ** (2 / p) * np.sign(c)
    rz = 0.0305 * np.abs(si) ** (2 / p) * np.sign(si)
    ring = np.stack([ex + 0.0015 + rx, y - 0.0065 * (((rx + apart) / 0.0345) * 0.5 + 0.5) ** 2 * 1.6, ez + 0.0010 + rz], -1)
    rim = stick("glasses.R", ring, [0.00195 * thick] * n, 6, region, "frame", closed=True)
    out += [rim, rim.mirrored("glasses.L")]
    out.append(stick("glasses", np.array([vec(-0.0115, y + 0.0002, ez + 0.0045), vec(-0.005, y + 0.0022, ez + 0.0078), vec(0.005, y + 0.0022, ez + 0.0078), vec(0.0115, y + 0.0002, ez + 0.0045)]), [0.0019 * thick] * 4, 6, region, "frame"))
    arm = stick("glasses.R", np.array([vec(ex + 0.0010 + 0.0345 * wide, y - 0.0100 - 0.012 * (wide - 1.0), ez + 0.0060), vec(0.0915, 0.092, ez + 0.0085), vec(0.1050, 0.045, ez + 0.0090), vec(0.1090, 0.000, ez + 0.0080), vec(0.1080, -0.022, ez + 0.0020)]), [0.0019 * (0.5 + 0.5 * thick)] * 5, 6, region, "frame")
    out += [arm, arm.mirrored("glasses.L")]
    return out


def goggles(face: Face, region: str = "extra", glass: str = "trim") -> list:
    """A flyer's goggles pushed up into the hair: two thick rims with their glasses, a strap round the head."""
    s = Scalp(face)
    out = []
    turns = np.linspace(-180.0, 180.0, 30, endpoint=False)
    path = np.array([s.at(t, 47.0 - 40.0 * (abs(t) / 180.0) ** 0.8, 0.0500 - 0.026 * min(abs(t) / 80.0, 1.0)) for t in turns])
    out.append(stick("strap_goggles", path, [0.0062] * 30, 6, region, "scrunchie", closed=True, flat=0.5))
    for side in (1.0, -1.0):
        at = s.at(side * 17.5, 45.0, 0.0570)
        out_ = unit((at - vec(0, -0.012, 0.012))[None])[0]
        u = unit(np.cross(out_, vec(0, 0, 1.0))[None])[0]
        v = np.cross(u, out_)
        a = np.linspace(0, 2 * math.pi, 22, endpoint=False)
        ring = at + np.cos(a)[:, None] * u * 0.0270 + np.sin(a)[:, None] * v * 0.0225
        out.append(stick("goggle", ring, [0.0056] * 22, 7, region, "frame", closed=True))
        disc = Piece("goggle_glass", np.concatenate([[at + out_ * 0.0040], ring + out_ * 0.0010]), [(0, 1 + k, 1 + (k + 1) % 22) for k in range(22)], None, glass, None, 1.0, "glass")
        if (disc.normals @ out_).sum() < 0:
            disc.faces, disc.normals = disc.faces[:, ::-1].copy(), -disc.normals
        disc.uv = np.concatenate([[[0.0, 0.0]], np.stack([np.cos(a) * 0.027, np.sin(a) * 0.0225], -1)])
        out.append(disc)
    return out
