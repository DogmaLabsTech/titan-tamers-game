"""Long hair for the townsfolk (build_folk.py): bobs, braids, waves, tails, buns and puffs, each with an outline of its own, laid as
broad clumps of different widths over a dark layer (folk_manes.Comb). Measured from the head's middle, as folk_head.py. What hangs
below the ears swings on bones of its own (Hair.tails).
"""

import math

import numpy as np

import folk_sdf as sdf
from folk_body import stick
from folk_hair import Hair, Lock, cap_of
from folk_head import Face
from folk_manes import Clump, Comb, Mane, ball, rounded, under
from folk_sdf import unit, vec
from folk_styles import curl

MIDDLE = vec(0.0, -0.012, 0.012)


def foot_of(face: Face, at: np.ndarray, off: float = 0.004) -> np.ndarray:
    """The place on the skull right under `at`."""
    way = unit((at - MIDDLE)[None])[0]
    return sdf.march(face.skull, (MIDDLE + way * 0.25)[None], -way[None], 0.249)[0] + way * off


def drawn_to(c: Comb, tie: np.ndarray, starts: list, lift: float = 0.0125, wide: float = 0.026, thick: float = 0.0110, root: float = 0.62) -> None:
    """Hair drawn flat over the head to `tie` from each of `starts` (turn, up)."""
    foot = foot_of(c.face, tie)
    for turn, up in starts:
        a = c.s.at(turn, up, -0.002)
        b = foot + unit((a - foot)[None])[0] * 0.012
        far = np.linalg.norm(a - b)
        if far < 0.030:
            continue
        spots = [a]
        for k in (0.30, 0.65):
            m = a * (1.0 - k) + b * k
            spots.append(foot_of(c.face, MIDDLE + (m - MIDDLE), lift * (0.75 + 0.5 * math.sin(k * math.pi)) + 0.035 * max(far - 0.12, 0.0)))
        c.lay(spots + [b + unit((b - MIDDLE)[None])[0] * 0.006], wide * c.r(0.82, 1.16), thick, root=root, full=0.45, tip=0.42)


def swept(c: Comb, part: float, way: float, full: float = 1.0, end: float = 6.0) -> None:
    """A fringe swept over from a parting: way: 1 to his right, -1 to his left; one broad wave, one narrow one over it, a short one back."""
    c.lay([(part, 40, 0.006), (part + way * 14, 50, 0.022 * full), (part + way * 38, 41, 0.027 * full), (part + way * 64, 20, 0.021 * full), (part + way * 80, end, 0.013 * full)], 0.0280, 0.0125, root=0.45, full=0.48, tip=0.12)
    c.lay([(part + way * 2, 50, 0.010), (part + way * 20, 60, 0.030 * full), (part + way * 50, 48, 0.035 * full), (part + way * 78, 24, 0.028 * full), (part + way * 92, 8, 0.018 * full)], 0.0230, 0.0125, root=0.45, full=0.48, tip=0.12)
    c.lay([(part + way * 1, 37, 0.010), (part + way * 9, 44, 0.027 * full), (part + way * 28, 35, 0.031 * full), (part + way * 50, 15, 0.018 * full)], 0.0125, 0.0100, root=0.45, full=0.45, tip=0.08)
    c.lay([(part - way * 2, 41, 0.006), (part - way * 17, 48, 0.022 * full), (part - way * 40, 36, 0.024 * full), (part - way * 58, 14, 0.015 * full)], 0.0230, 0.0120, root=0.45, full=0.48, tip=0.12)


def fringe(c: Comb, low: float = 10.0, wide: float = 50.0, full: float = 1.0) -> None:
    """A thick fringe cut to the brows: clumps of different widths, a few laid over the others."""
    for turn, w, off, short in ((-0.88, 0.0250, 0.0150, 0), (0.90, 0.0240, 0.0150, 1), (-0.50, 0.0290, 0.0190, 0), (0.55, 0.0310, 0.0190, 1), (0.03, 0.0300, 0.0205, 0), (-0.27, 0.0150, 0.0265, 4), (0.32, 0.0170, 0.0260, 3), (0.70, 0.0125, 0.0240, 5)):
        t = turn * wide
        end = low - 6.0 * abs(turn) ** 2 + short + c.r(-1, 1)
        c.lay([(t * 0.45, 74, off * 0.7), (t * 0.74, 56, off * 1.35 * full), (t * 0.92, 38, off * 1.45 * full), (t, 24, off * 1.15 * full), (t * 1.03 + c.r(-2, 2), end, off * 0.62)], w, 0.0115, root=0.50, full=0.62, tip=0.42)


# ---------------------------------------------------------------- bobs

def bell(face: Face, seed: int = 221, wide: float = 0.172, low: float = -0.094, brow: float = 11.0) -> Hair:
    """A bob as wide as a mushroom: it swells out from the crown to the cheeks and turns in under them, with a thick fringe."""
    c = Comb(face, seed)
    c.lining(-30.0, -34.0, 10, 0.0120)
    ring = lambda turn, r, z: vec(math.sin(math.radians(turn)) * r, -0.016 + math.cos(math.radians(turn)) * r * 1.02, z)
    for turn, w, k in ((180, 0.0440, 1.0), (146, 0.0360, 0.98), (-150, 0.0400, 1.0), (112, 0.0420, 1.0), (-116, 0.0360, 0.99), (80, 0.0360, 1.0), (-84, 0.0400, 1.0), (62, 0.0220, 0.95), (-63, 0.0230, 0.96)):
        long = c.r(-0.004, 0.004)
        c.lay([(turn, 80, 0.014), (turn, 58, 0.034), (turn, 32, 0.044), ring(turn, wide * 0.93 * k, 0.012), ring(turn, wide * k, -0.036), ring(turn, wide * 0.93 * k, low + 0.012 + long), ring(turn, wide * 0.76 * k, low - 0.006 + long)], w, 0.0150, root=0.42, full=0.62, tip=0.46)
    for turn, w in ((163, 0.0340), (-165, 0.0340), (129, 0.0340), (-133, 0.0340), (96, 0.0330), (-100, 0.0330), (71, 0.0230), (-73, 0.0230)):  # the dark layer, that fills the gaps
        c.lay([(turn, 62, 0.012), (turn, 30, 0.030), ring(turn, wide * 0.84, 0.008), ring(turn, wide * 0.88, -0.036), ring(turn, wide * 0.80, low + 0.016)], w, 0.0130, dark=0.75, root=0.5, full=0.60, tip=0.60)
    for turn, w, z in ((130, 0.0170, 0.008), (-98, 0.0150, 0.012), (168, 0.0160, 0.004), (-134, 0.0140, 0.010), (96, 0.0140, 0.014)):  # narrower ones over them
        c.lay([(turn, 72, 0.026), (turn, 46, 0.052), ring(turn, wide * 0.99, 0.018), ring(turn, wide * 1.07, -0.034), ring(turn, wide * 0.98, low + 0.010 + z)], w, 0.0115, root=0.42, full=0.55, tip=0.14)
    fringe(c, brow)
    c.front()
    return Mane(face, c.locks, cap_of(face, 0.0090, 0.004, front=0.058), 0.0036, wide + 0.045, 0.215, -0.17, -0.235)


def flicks(face: Face, seed: int = 223, out: float = 0.196, low: float = -0.082) -> Hair:
    """A bob to the jaw whose ends all flick outward, the front swept from a side parting."""
    c = Comb(face, seed)
    c.lining(-30.0, -30.0, 10, 0.0120)
    ring = lambda turn, r, z: vec(math.sin(math.radians(turn)) * r, -0.016 + math.cos(math.radians(turn)) * r, z)
    for turn, w, far, up in ((180, 0.0420, 0.90, 0.0), (148, 0.0340, 0.94, 0.004), (-152, 0.0380, 0.92, 0.0), (116, 0.0380, 0.98, 0.004), (-118, 0.0340, 0.97, 0.0), (88, 0.0340, 1.0, 0.004), (-90, 0.0360, 1.0, 0.002)):
        c.lay([(turn, 78, 0.014), (turn, 56, 0.031), (turn, 28, 0.034), ring(turn, 0.134, 0.000), ring(turn, 0.131, -0.040), ring(turn, 0.148, low - 0.004 + up), ring(turn, out * far, low + 0.014 + up)], w, 0.0145, root=0.45, full=0.62, tip=0.34)
    for turn, w, far, up in ((102, 0.0170, 0.94, 0.030), (-104, 0.0160, 0.95, 0.032), (165, 0.0170, 0.88, 0.030), (-134, 0.0160, 0.90, 0.028)):
        c.lay([(turn, 70, 0.024), (turn, 44, 0.042), ring(turn, 0.143, 0.004), ring(turn, 0.143, -0.030), ring(turn, out * far * 0.95, low + up)], w, 0.0115, root=0.45, full=0.58, tip=0.24)
    swept(c, 16.0, -1.0, 1.05)
    c.both([(60, 34, 0.010), (72, 22, 0.024), vec(0.125, 0.030, -0.002), vec(0.126, 0.030, -0.040), vec(0.146, 0.034, low + 0.002), vec(0.180, 0.030, low + 0.016)], 0.0240, 0.0130, root=0.50, full=0.58, tip=0.28)
    c.front()
    return Mane(face, c.locks, cap_of(face, 0.0090, 0.006, front=0.064), 0.0034, out + 0.03, 0.215, -0.16, -0.235)


def pigtails(face: Face, seed: int = 225, region: str = "extra") -> Hair:
    """Two short thick bunches that spring out over the ears, a full fringe."""
    c = Comb(face, seed)
    c.front()
    hair_ties = []
    for side in (1.0, -1.0):
        tie = vec(side * 0.104, -0.036, 0.040)
        drawn_to(c, tie, [(side * t, u) for t, u in ((3, 44), (30, 30), (54, 20), (176, 40), (177, 14), (174, -12), (164, -30), (138, -22), (112, -4), (4, 72), (178, 72))], 0.0120, 0.026)
        root = foot_of(face, tie, 0.014)
        for a, w in zip(np.linspace(0, 2 * math.pi, 7, endpoint=False), (0.024, 0.030, 0.021, 0.028, 0.032, 0.022, 0.027)):
            y, z = math.cos(a), math.sin(a)
            c.lay([root + vec(0, y * 0.010, z * 0.010), root + vec(side * 0.038, y * 0.034, 0.014 + z * 0.034), root + vec(side * 0.074, y * 0.038, -0.018 + z * 0.032), root + vec(side * 0.086, y * 0.026, -0.070 + z * 0.018), root + vec(side * 0.098, y * 0.010, -0.112)], w, 0.0190, root=0.40, full=0.50, tip=0.12, out=vec(side * 0.4, y, z + 0.1))
        hair_ties.append((root + vec(side * 0.004, 0, 0.001), vec(side, 0.0, 0.25)))
    fringe(c, 12.0, 46.0)
    out = Mane(face, c.locks, cap_of(face, 0.0080, front=0.058), 0.0036, 0.225, 0.205, -0.17)
    out.rings = hair_ties
    return out


# ---------------------------------------------------------------- braids

def plait(spine: list, fat: float, name: str, out, links: int = 9, taper: float = 0.30, tuft: float = 0.050) -> tuple:
    """A thick braid along `spine`: strands laid over each other, left and right in turn; (its locks, where it is tied off). fat: half its width."""
    from scipy.interpolate import CubicSpline
    spine, out = np.array(spine, dtype=float), np.asarray(out, dtype=float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(spine, axis=0), axis=1))])
    curve, long = CubicSpline(s, spine), s[-1]
    step = long / (links + 0.7)
    locks = [under(Lock([curve(long * f) for f in (0.0, 0.33, 0.66, 0.97)], fat * 0.80, fat * 0.66, out=out, root=0.9, full=0.3, tip=0.6, bones=name), 0.7)]
    for k in range(links):
        size = 1.0 - taper * (k / links) ** 1.2
        a, b, c = curve(k * step), curve((k + 1.0) * step), curve(min((k + 2.05) * step, long))
        way = unit((c - a)[None])[0]
        face_ = unit((out - way * (out @ way))[None])[0]
        across = np.cross(way, face_) * (1.0 if k % 2 else -1.0)
        for flip in (1.0, -1.0):  # in front and behind
            locks.append(Lock([a + across * fat * 0.92 * size, b + across * fat * 0.78 * size + face_ * flip * fat * 0.50 * size, c - across * fat * 0.22 * size + face_ * flip * fat * 0.34 * size], fat * 0.74 * size, fat * 0.56 * size, out=face_ * flip, root=0.70, full=0.45, tip=0.35, bones=name))
    end, way = curve(long), unit((curve(long) - curve(long * 0.94))[None])[0]
    face_ = unit((out - way * (out @ way))[None])[0]
    side = np.cross(way, face_)
    for x, y, w in ((0.0, 0.9, 0.62), (0.9, -0.2, 0.55), (-0.9, -0.1, 0.60), (0.1, -0.9, 0.52)):
        off = (side * x + face_ * y) * fat
        locks.append(Lock([end - way * 0.008, end + way * tuft * 0.35 + off * 0.55, end + way * tuft * 0.75 + off * 0.62, end + way * tuft * 1.15 + off * 0.30], fat * w, fat * 0.42, out=unit((off + face_ * 0.01)[None])[0], root=0.55, full=0.45, tip=0.10, bones=name))
    return locks, end, way


def braids_out(face: Face, seed: int = 231, fat: float = 0.0300) -> Hair:
    """Two long thick braids that spring out from behind the ears and hang clear of the shoulders, their ends turned out; a middle
    parting, loose strands on the brow."""
    c = Comb(face, seed)
    c.front()
    tails, ties = {}, []
    for side, name in ((1.0, "tailR"), (-1.0, "tailL")):
        tie = vec(side * 0.100, -0.044, -0.030)
        for k, (t, u, w) in enumerate(((3, 35, 0.0260), (4, 52, 0.0310), (5, 74, 0.0340), (175, 74, 0.0330), (176, 48, 0.0310), (176, 22, 0.0290), (175, -4, 0.0260), (172, -27, 0.0220), (42, 23, 0.0220), (66, 9, 0.0190))):
            drawn_to(c, tie, [(side * t, u)], (0.0110, 0.0155)[k % 2], w, thick=0.0130, root=0.86)
        c.lay([(side * 5, 62, 0.014), (side * 40, 66, 0.024), (side * 74, 42, 0.025), (side * 92, 14, 0.021), tie * vec(1.08, 1, 1)], 0.0180, 0.0125, root=0.60, full=0.45, tip=0.20)
        c.lay([(side * 176, 60, 0.014), (side * 150, 52, 0.024), (side * 122, 28, 0.025), (side * 108, 2, 0.021), tie * vec(1.06, 1.1, 1)], 0.0170, 0.0125, root=0.60, full=0.45, tip=0.20)
        spine = [tie, vec(side * 0.148, -0.022, -0.030), vec(side * 0.192, 0.018, -0.066), vec(side * 0.210, 0.060, -0.128), vec(side * 0.212, 0.086, -0.196), vec(side * 0.232, 0.094, -0.258)]
        locks, end, way = plait(spine, fat, name, vec(side * 0.35, 1.0, 0.25), 9)
        c.locks += locks
        ties.append((end, way))
        tails[name] = [spine[2], spine[3], spine[4], end + way * 0.050]
    for side in (1.0, -1.0):  # loose strands on the brow
        c.lay([(side * 2, 46, 0.014), (side * 20, 50, 0.034), (side * 46, 33, 0.033), (side * 64, 8, 0.021), (side * 70, -16, 0.017)], 0.0190 * c.r(0.92, 1.08), 0.0115, root=0.45, full=0.45, tip=0.10)
        c.lay([(side * 1, 38, 0.012), (side * 11, 41, 0.030), (side * 28, 28, 0.028), (side * 41, 8, 0.013)], 0.0125 * c.r(0.92, 1.08), 0.0100, root=0.45, full=0.45, tip=0.08)
    hair = Mane(face, c.locks, cap_of(face, 0.0075), 0.0032, 0.290, 0.205, -0.36)
    hair.tails, hair.rings = tails, ties
    return hair


def side_braid(face: Face, seed: int = 233, side: float = 1.0, fat: float = 0.0350, low: float = -0.330) -> Hair:
    """One heavy braid that comes round the neck and lies before one shoulder; a swept fringe."""
    c = Comb(face, seed)
    c.front()
    tie = vec(side * 0.092, -0.052, -0.066)
    drawn_to(c, tie, [(side * t, u) for t, u in ((30, 56), (60, 40), (74, 16), (88, -2), (4, 74), (-40, 70), (-90, 64), (-130, 52), (178, 58), (178, 30), (-160, 14), (178, 2), (-150, -14), (176, -26), (150, -34), (-84, 24), (-96, 2), (-120, -16))], 0.0135, 0.029)
    spine = [tie, vec(side * 0.124, -0.010, -0.112), vec(side * 0.116, 0.058, -0.160), vec(side * 0.100, 0.104, -0.220), vec(side * 0.096, 0.122, -0.284), vec(side * 0.098, 0.126, low)]
    locks, end, way = plait(spine, fat, "tail", vec(side * 0.45, 1.0, 0.1), 9)
    c.locks += locks
    swept(c, -side * 16.0, side, 1.05)
    hair = Mane(face, c.locks, cap_of(face, 0.0080), 0.0034, 0.190, 0.210, low - 0.10, -0.20, 0.20)
    hair.tails = {"tail": [spine[2], spine[3], spine[4], end + way * 0.05]}
    hair.rings = [(end, way)]
    return hair


def ring_ties(hair: Hair, region: str = "extra", big: float = 0.0185, thick: float = 0.0080, name: str = "braid_tie") -> list:
    """A thick band round every place where this hair is tied (Hair.rings: place, way)."""
    from folk_manes import tie_ring
    out = []
    for at, way in getattr(hair, "rings", []):
        for piece in tie_ring(np.asarray(at), way, big, region, thick):
            piece.name = name
            out.append(piece)
    return out


# ---------------------------------------------------------------- long and loose

def long_waves(face: Face, seed: int = 241, low: float = -0.400, wide: float = 0.292, part: float = 14.0) -> Hair:
    """Loose waves down to the waist that swell wider and wider and end in big round curls; the front swept from a side parting."""
    c = Comb(face, seed)
    c.lining(-34.0, -30.0, 10, 0.0120)
    c.front()

    def fall(x: float, deep: float, short: float, sway: float, phase: float, end: float) -> list:
        """One clump from the crown to the waist; x: -1 to 1 across; all wind the same way, so that they lie side by side."""
        turn = 180.0 - x * 86.0
        spots = [(turn, 76, 0.012 + 0.4 * deep), (turn, 46, 0.026 + 0.5 * deep), (turn, 12, 0.024 + 0.5 * deep)]
        for t in (0.10, 0.30, 0.50, 0.70, 0.88):
            spread = 0.108 + (wide - 0.108) * t ** 0.85
            spots.append(vec(x * spread + sway * math.sin(2.0 * math.pi * 1.45 * t + phase) * (0.35 + 0.65 * t), -(0.118 + deep - 0.014 * x * x) * (1.0 + 0.30 * t) + 0.010 * abs(x) * (1.0 - t), -0.040 + (low * short + 0.040) * t))
        last = spots[-1]
        way = 1.0 if (x > 0.05 or (abs(x) <= 0.05 and end > 0)) else -1.0
        return spots + [last + vec(way * 0.034 * abs(end), 0.004, 0.10 * low * short), last + vec(way * 0.074 * abs(end), 0.012, 0.045 * low * short)]
    chain = lambda x: "tailR" if x > 0.30 else "tailL" if x < -0.30 else "tail"  # it swings in three parts, or it is a board
    for x in (-0.78, -0.40, 0.0, 0.40, 0.78):  # the dark layer under them
        c.lay(fall(x, -0.012, 0.88, 0.012, 0.6, 0.3), 0.0560, 0.0150, dark=0.85, root=0.5, full=0.70, tip=0.55, bones=chain(x))
    for x, w, short, end in ((-1.0, 0.0480, 0.88, 1.0), (-0.56, 0.0560, 1.0, 0.9), (-0.10, 0.0530, 0.96, -0.6), (0.36, 0.0570, 1.0, 0.8), (0.90, 0.0520, 0.92, 1.0)):
        c.lay(fall(x, 0.004, short, 0.017, 0.4 + 0.5 * x, end), w, 0.0165, root=0.40, full=0.70, tip=0.42, bones=chain(x))
    for x, w, short, end in ((-0.80, 0.0300, 0.80, 1.0), (-0.32, 0.0320, 0.86, -0.8), (0.14, 0.0280, 0.82, 0.8), (0.64, 0.0320, 0.84, 1.0)):  # narrower ones over the gaps
        c.lay(fall(x, 0.018, short, 0.021, 0.9 + 0.5 * x, end), w, 0.0135, root=0.40, full=0.66, tip=0.34, bones=chain(x))
    for side, long, short in ((1.0, 1.0, 0.72), (-1.0, 0.88, 0.88)):  # two fat strands before the shoulders, and a shorter one beside each:
        w = 0.010  # shortest on her right, where a raised arm would drive it through the sleeve
        c.lay([(part + side * 10, 58, 0.014), (side * 52, 48, 0.034), (side * 78, 20, 0.032), vec(side * 0.128, 0.022, -0.036), vec(side * (0.134 + w), 0.040, -0.090 * long), vec(side * (0.128 - w), 0.070, -0.146 * long), vec(side * (0.136 + w), 0.094, -0.200 * long), vec(side * 0.130, 0.106, -0.240 * long), vec(side * 0.152, 0.108, -0.262 * long)], 0.0430, 0.0170, root=0.42, full=0.62, tip=0.36)
        c.lay([(side * 66, 40, 0.024), (side * 90, 14, 0.034), vec(side * 0.146, -0.018, -0.050), vec(side * (0.160 - w), -0.012, -0.120 * short), vec(side * (0.164 + w), 0.000, -0.180 * short), vec(side * 0.170, 0.012, -0.216 * short), vec(side * 0.196, 0.016, -0.226 * short)], 0.0370, 0.0155, root=0.45, full=0.60, tip=0.36)
    swept(c, part, -1.0, 1.10)
    hair = Mane(face, c.locks, cap_of(face, 0.0090, 0.004), 0.0034, wide + 0.080, 0.210, low - 0.08, -0.26, 0.19, 0.0027)
    hair.tails = {name: [vec(x * 0.65, -0.138, -0.080), vec(x * 0.80, -0.156, -0.180), vec(x * 0.93, -0.164, -0.290), vec(x, -0.168, low - 0.01)] for name, x in (("tail", 0.0), ("tailR", 0.170), ("tailL", -0.170))}
    return hair


def over_shoulder(face: Face, seed: int = 243, side: float = 1.0, low: float = -0.360, full: float = 1.0) -> Hair:
    """All her long hair laid over one shoulder: a broad stream of waves in front of it, the other side of the neck bare."""
    c = Comb(face, seed)
    c.lining(-32.0, -24.0, 10, 0.0120)
    c.front()
    for k, (t0, u0, w, x, y, deep) in enumerate(((-150, 60, 0.0330, 0.030, 0.000, 0.0), (180, 56, 0.0360, 0.016, -0.004, 0.2), (150, 60, 0.0340, 0.000, 0.004, 0.4), (120, 58, 0.0360, -0.016, 0.012, 0.7), (92, 54, 0.0340, -0.034, 0.020, 1.0), (72, 50, 0.0250, -0.050, 0.030, 1.1))):
        a = side * t0
        wave = (0.015 if k % 2 else -0.015) * c.r(0.85, 1.15)
        middle = [vec(0.124, -0.050, -0.060), vec(0.146, -0.004, -0.112), vec(0.142, 0.060, -0.168), vec(0.128, 0.098, -0.232), vec(0.126, 0.110, -0.300), vec(0.118, 0.112, low)]
        push = lambda i, w_: vec(side * (middle[i][0] - x * (0.55 + 0.12 * i) * full + w_), middle[i][1] - y - 0.004 * k + (0.030 * (1.0 - deep) if i < 2 else 0.0), middle[i][2] + (0.012 * (k % 3) if i > 3 else 0.0))
        first = [(side * -70, 66, 0.020), (side * -128, 34, 0.030)] if k == 0 else [(a, u0 + 12, 0.018)]
        c.lay(first + [(a, 28 if k else 8, 0.030)] + [push(0, 0.0), push(1, wave), push(2, -wave), push(3, wave), push(4, -wave * 0.8), push(5, wave * 0.4)], w, 0.0160, root=0.45, full=0.66, tip=0.34, bones="tail")
    c.lay([(-side * 62, 34, 0.008), (-side * 84, 20, 0.022), (-side * 112, 2, 0.024), (-side * 146, -14, 0.022), (-side * 176, -24, 0.018)], 0.0280, 0.0125, tip=0.16)
    c.lay([(-side * 50, 50, 0.012), (-side * 84, 42, 0.028), (-side * 122, 24, 0.030), (-side * 160, 2, 0.026), (side * 172, -16, 0.020)], 0.0310, 0.0130, tip=0.16)
    swept(c, -side * 18.0, side, 1.15, 2.0)
    hair = Mane(face, c.locks, cap_of(face, 0.0090, 0.004), 0.0034, 0.225, 0.210, low - 0.05, -0.21, 0.20)
    hair.tails = {"tail": [vec(side * 0.142, 0.030, -0.130), vec(side * 0.134, 0.084, -0.200), vec(side * 0.126, 0.106, -0.280), vec(side * 0.118, 0.112, low)]}
    return hair


# ---------------------------------------------------------------- tails

def tail(c: Comb, spine: list, fat: float, bones: str = "tail", count: int = 8, curl_: float = 0.0, tip: float = 0.12) -> None:
    """A full tail of broad clumps round `spine`: fat: how far (m) they stand off it at its fullest."""
    from scipy.interpolate import CubicSpline
    spine = np.array(spine, dtype=float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(spine, axis=0), axis=1))])
    curve = CubicSpline(s, spine)
    c.locks.append(under(Clump(curve(np.linspace(0, s[-1] * 0.92, 6)), fat * 0.95, fat * 0.85, out=vec(0.1, 0.6, 1.0), root=0.45, full=0.45, tip=0.25, bones=bones), 0.8))
    for k in range(count):
        a = 2 * math.pi * (k + c.r(-0.2, 0.2)) / count
        long = c.r(0.86, 1.05)
        path = []
        for i in range(7):
            t = i / 6.0
            d = min(t * long, 1.03) * s[-1]
            way = unit((curve(min(d + 0.004, s[-1] * 1.04)) - curve(max(d - 0.004, 0.0)))[None])[0]
            u = unit(np.cross(way, vec(0.15, 1.0, 0.1))[None])[0]
            v = np.cross(way, u)
            off = fat * (0.18 + 0.82 * math.sin(min(t / 0.5, 1.0) * math.pi / 2)) * (1.0 - 0.66 * max(0.0, (t - 0.55) / 0.45) ** 1.5)
            turn = a + 0.6 * t + curl_ * t * t
            path.append(curve(d) + (math.cos(turn) * u + math.sin(turn) * v) * off)
        middle = curve(s[-1] * 0.5)
        c.locks.append(Clump(path, fat * (0.58, 0.84, 0.66, 0.92)[k % 4], fat * 0.46, out=unit((path[3] - middle)[None])[0], root=0.34, full=0.46, tip=tip, bones=bones))


def swinging(face: Face, seed: int = 251, side: float = -1.0) -> Hair:
    """A big tail tied high at the back that swings out to one side, wide of the shoulder, its end curled up; a thick fringe."""
    c = Comb(face, seed)
    c.front()
    tie = vec(side * 0.026, -0.122, 0.082)
    drawn_to(c, tie, [(22, 50), (40, 38), (58, 24), (76, 8), (98, 0), (122, -14), (150, -28), (180, -32), (-150, -28), (-122, -14), (-98, 0), (-76, 8), (-58, 24), (-40, 38), (-22, 50), (0, 62)], 0.0135, 0.028)
    root = foot_of(face, tie, 0.018)
    spine = [root, root + vec(side * 0.040, -0.034, 0.030), root + vec(side * 0.104, -0.034, 0.016), root + vec(side * 0.158, -0.018, -0.050), root + vec(side * 0.176, -0.004, -0.130), root + vec(side * 0.196, 0.002, -0.196), root + vec(side * 0.240, 0.004, -0.224)]
    tail(c, spine, 0.0420, count=8, curl_=0.5)
    fringe(c, 12.0, 46.0, 1.05)
    c.both([(56, 30, 0.012), (70, 12, 0.020), vec(0.1120, 0.044, -0.030), vec(0.1080, 0.048, -0.072), vec(0.0960, 0.060, -0.100)], 0.0140, 0.0095, root=0.55, full=0.45, tip=0.10)
    hair = Mane(face, c.locks, cap_of(face, 0.0080, front=0.058), 0.0034, 0.300, 0.215, -0.20, -0.235)
    hair.tails = {"tail": [spine[2], spine[3], spine[4], spine[6]]}
    hair.rings = [(root + vec(side * 0.006, -0.006, 0.004), vec(side * 0.75, -0.65, 0.45))]
    return hair


def low_side(face: Face, seed: int = 253, side: float = 1.0, low: float = -0.310) -> Hair:
    """A low tail tied under one ear, that lies before the shoulder and curls out at its end; soft waves swept off the brow."""
    c = Comb(face, seed)
    c.front()
    tie = vec(side * 0.106, -0.030, -0.070)
    drawn_to(c, tie, [(side * t, u) for t, u in ((34, 54), (62, 38), (78, 14), (4, 74), (-40, 70), (-90, 64), (-130, 52), (178, 58), (178, 30), (-160, 14), (178, 2), (-150, -14), (176, -26), (150, -34), (-84, 24), (-96, 2), (-120, -16), (118, -10), (178, 44), (-156, 42), (148, 60), (120, 56), (-136, 26))], 0.0150, 0.030)
    c.lay([(-side * 96, 64, 0.010), (-side * 136, 54, 0.023), (side * 178, 38, 0.026), (side * 150, 14, 0.024), (side * 126, -8, 0.020)], 0.0380, 0.0130, root=0.60, full=0.50, tip=0.40)
    c.lay([(-side * 104, 34, 0.010), (-side * 136, 24, 0.022), (-side * 172, 10, 0.024), (side * 156, -8, 0.022), (side * 130, -20, 0.018)], 0.0360, 0.0130, root=0.60, full=0.50, tip=0.40)
    root = tie + vec(side * 0.012, 0.004, -0.004)
    foot = foot_of(face, tie, -0.004)
    c.locks.append(under(Lock([foot, (foot + root) / 2, root + (root - foot) * 0.4], 0.0270, 0.0250, root=0.95, full=0.5, tip=0.85), 0.6))
    spine = [root, vec(side * 0.150, 0.004, -0.100), vec(side * 0.158, 0.046, -0.158), vec(side * 0.142, 0.080, -0.220), vec(side * 0.140, 0.092, low + 0.030), vec(side * 0.176, 0.096, low)]
    tail(c, spine, 0.0400, count=7, curl_=0.8, tip=0.14)
    swept(c, -side * 18.0, side, 1.15, 4.0)
    c.lay([(-side * 58, 32, 0.008), (-side * 72, 14, 0.018), vec(-side * 0.1130, 0.036, -0.036), vec(-side * 0.1140, 0.036, -0.080), vec(-side * 0.1010, 0.050, -0.116)], 0.0140, 0.0095, tip=0.10)
    hair = Mane(face, c.locks, cap_of(face, 0.0085, 0.004), 0.0034, 0.235, 0.210, low - 0.05, -0.20, 0.19)
    hair.tails = {"tail": [spine[2], spine[3], spine[4], spine[5]]}
    hair.rings = [(root + vec(side * 0.008, 0.002, -0.008), vec(side * 0.6, 0.25, -0.75))]
    return hair


# ---------------------------------------------------------------- buns and puffs

def bun(c: Comb, at: np.ndarray, big: float, flat: float = 0.86, turns: int = 4) -> None:
    """A bun wound of thick ropes that rise round `at` and meet on its top: big: half its width."""
    way = unit((at - MIDDLE)[None])[0]
    u = unit(np.cross(way, vec(0.2, 1.0, 0.1))[None])[0]
    v = np.cross(way, u)
    c.locks.append(under(Lock([at - way * big * 0.75, at - way * big * 0.2, at + way * big * 0.12], big * 0.62, big * 0.62, out=u, root=0.9, full=0.5, tip=0.8), 0.7))
    for k in range(turns):
        first = 2.0 * math.pi * k / turns + c.r(-0.12, 0.12)
        path = []
        for t in np.linspace(0, 1, 10):
            a = first + t * 3.3
            up = -0.50 + 1.08 * t ** 0.92
            r = big * max(0.70 * math.sqrt(max(1.0 - ((up - 0.02) / 0.60) ** 2, 0.0)), 0.13)
            path.append(at + (math.cos(a) * u + math.sin(a) * v) * r + way * up * big * flat)
        c.locks.append(rounded(Lock(path, big * (0.42, 0.47, 0.40, 0.45)[k % 4], big * 0.30, root=0.55, full=0.45, tip=0.52), True))


def topknot(face: Face, seed: int = 261, at: tuple = (0.0, -0.030, 0.205), big: float = 0.066, front: str = "swept", soft: float = 1.0) -> Hair:
    """All the hair drawn up to one big round bun; front: "swept" (a fringe laid over), "waves" (two soft waves off the brow) or "plain"."""
    c = Comb(face, seed)
    c.front()
    at = vec(*at)
    drawn_to(c, at, [(20, 44), (38, 34), (56, 20), (74, 6), (96, -2), (120, -14), (150, -28), (180, -32), (-150, -28), (-120, -14), (-96, -2), (-74, 6), (-56, 20), (-38, 34), (-20, 44), (0, 36)], 0.0140 * soft, 0.028)
    bun(c, at, big)
    if front == "swept":
        swept(c, 18.0, -1.0, 1.0, 8.0)
    elif front == "waves":
        c.both([(3, 40, 0.006), (18, 48, 0.026), (44, 38, 0.034), (68, 22, 0.032), (92, 12, 0.028), (120, 14, 0.018)], 0.0290, 0.0145, root=0.45, full=0.50, tip=0.16)
        c.both([(4, 52, 0.010), (30, 62, 0.030), (66, 50, 0.036), (100, 38, 0.032), (132, 34, 0.018)], 0.0250, 0.0135, root=0.45, full=0.50, tip=0.16)
    c.both([(58, 28, 0.010), (72, 10, 0.017), vec(0.1100, 0.044, -0.030), vec(0.1090, 0.046, -0.062), vec(0.1000, 0.056, -0.088)], 0.0110, 0.0080, root=0.55, full=0.45, tip=0.10)
    hair = Mane(face, c.locks, cap_of(face, 0.0080), 0.0034, max(0.165, big + 0.02 + abs(at[0])), at[2] + big + 0.03, -0.16, min(-0.20, at[1] - big - 0.03))
    hair.rings = [(foot_of(face, at, 0.010), unit((at - MIDDLE)[None])[0])]
    return hair


def nape_bun(face: Face, seed: int = 275, big: float = 0.054, soft: float = 1.0) -> Hair:
    """Soft waves over the ears, all of it pinned up in a low bun at the nape: a hat fits over it."""
    c = Comb(face, seed)
    c.front()
    at = vec(0.0, -0.134, -0.062)
    over = [(s * t, u) for t, u in ((6, 50), (22, 50), (40, 42), (56, 28), (72, 12), (92, 0), (116, -14), (146, -30), (58, 66), (118, 60), (150, 36), (118, 28)) for s in (1.0, -1.0)]
    drawn_to(c, at, over + [(0, 74), (180, 64), (180, 26)], 0.0110 * soft, 0.030)
    bun(c, at, big)
    c.both([(3, 40, 0.006), (18, 48, 0.020), (44, 38, 0.026), (68, 20, 0.028), (92, 2, 0.026), (122, -14, 0.016)], 0.0290, 0.0140, root=0.45, full=0.50, tip=0.16)
    c.both([(58, 28, 0.010), (74, 6, 0.018), vec(0.1120, 0.034, -0.034), vec(0.1080, 0.030, -0.070)], 0.0120, 0.0085, root=0.55, full=0.45, tip=0.10)
    hair = Mane(face, c.locks, cap_of(face, 0.0075), 0.0034, 0.170, 0.175, -0.16, -0.225)
    hair.rings = [(foot_of(face, at, 0.010), unit((at - MIDDLE)[None])[0])]
    return hair


def two_buns(face: Face, seed: int = 263, big: float = 0.048, fringe_: bool = True) -> Hair:
    """Two round buns high on both sides of the head, like ears of a mouse; a middle parting."""
    c = Comb(face, seed)
    c.front()
    rings = []
    for side in (1.0, -1.0):
        at = vec(side * 0.100, -0.026, 0.150)
        drawn_to(c, at, [(side * t, u) for t, u in ((3, 36), (22, 30), (44, 24), (66, 10), (90, -2), (118, -14), (146, -28), (172, -32), (177, -6), (177, 22), (176, 50), (4, 60))], 0.0130, 0.026)
        bun(c, at, big, 0.85, 4)
        rings.append((foot_of(face, at, 0.010), unit((at - MIDDLE)[None])[0]))
    if fringe_:
        for side in (1.0, -1.0):
            c.lay([(side * 2, 42, 0.010), (side * 18, 46, 0.027), (side * 40, 30, 0.026), (side * 56, 8, 0.013)], 0.0190 * c.r(0.9, 1.1), 0.0110, root=0.45, full=0.45, tip=0.10)
    hair = Mane(face, c.locks, cap_of(face, 0.0078), 0.0034, 0.185, 0.235, -0.16)
    hair.rings = rings
    return hair


def big_puffs(face: Face, seed: int = 265, big: float = 0.092, at: tuple = (0.142, -0.030, 0.118), count: int = 54, ring: float = 0.0170) -> Hair:
    """Two great round puffs of curls high at the sides, the hair drawn smooth to them from a middle parting."""
    c = Comb(face, seed)
    c.front(0.0, 0.0070)
    rings = []
    for side in (1.0, -1.0):
        middle = vec(at[0] * side, at[1], at[2])
        drawn_to(c, middle, [(side * t, u) for t, u in ((3, 34), (20, 29), (42, 23), (62, 12), (84, 2), (110, -6), (138, -20), (166, -32), (177, -12), (177, 14), (176, 42), (5, 58), (176, 70))], 0.0095, 0.022)
        base = unit((middle - MIDDLE)[None])[0]
        for way in ball(count):
            if way @ base < -0.72:
                continue
            c.locks.append(rounded(curl(middle + way * (big - ring * 1.2), way, ring * c.r(0.88, 1.14), ring * c.r(1.5, 2.0), c.r, 1.25, 0.62), True))
        c.locks.append(under(Lock([middle - base * big * 0.75, middle, middle + base * big * 0.4], big * 0.74, big * 0.74, out=vec(0, 0, 1.0), root=0.75, full=0.6, tip=0.8), 0.8))
        rings.append((foot_of(face, middle, 0.008), base))
    for turn, up in ((-3, 27), (52, 12), (-52, 12)):
        c.locks.append(rounded(curl(c.s.at(turn, up, 0.004), c.s.at(turn, up, 0.02) - c.s.at(turn, up, 0.0) + vec(0, 0, -0.02), 0.0080, 0.0200, c.r, 1.2, 0.50), True))
    hair = Mane(face, c.locks, cap_of(face, 0.0055), 0.0038, at[0] + big + 0.02, at[2] + big + 0.02, -0.15)
    hair.rays, hair.rings = 420, rings
    return hair


def crown_puff(face: Face, seed: int = 267, big: tuple = (0.104, 0.104, 0.086), at: tuple = (0.0, -0.034, 0.192), count: int = 60, ring: float = 0.0200) -> Hair:
    """All the curls drawn up into one great puff on top of the head."""
    c = Comb(face, seed)
    c.front(0.0, 0.0070)
    middle, size = vec(*at), vec(*big)
    drawn_to(c, middle, [(18, 40), (38, 30), (58, 16), (80, 2), (104, -4), (132, -18), (160, -30), (180, -32), (-160, -30), (-132, -18), (-104, -4), (-80, 2), (-58, 16), (-38, 30), (-18, 40), (0, 36)], 0.0095, 0.025)
    for way in ball(count):
        if way[2] < -0.70:
            continue
        c.locks.append(rounded(curl(middle + way * (size - ring * 1.2), way, ring * c.r(0.88, 1.14), ring * c.r(1.5, 2.0), c.r, 1.2, 0.62), True))
    c.locks.append(under(Lock([middle - vec(0, 0, size[2] * 0.8), middle, middle + vec(0, 0, size[2] * 0.4)], size[0] * 0.74, size[1] * 0.72, out=vec(0, 1.0, 0.0), root=0.75, full=0.6, tip=0.8), 0.8))
    hair = Mane(face, c.locks, cap_of(face, 0.0055), 0.0038, 0.165, at[2] + big[2] + 0.02, -0.15)
    hair.rays, hair.rings = 420, [(foot_of(face, middle, 0.008), vec(0, -0.15, 1.0))]
    return hair


def band_over(face: Face, region: str = "extra", wide: float = 0.018, off: float = 0.034, turn: float = 84.0, lean: float = 0.020) -> list:
    """A broad soft band over the crown from ear to ear."""
    from folk_hair import Scalp
    s = Scalp(face)
    a = np.linspace(-1.0, 1.0, 19)
    path = np.array([s.at(math.copysign(turn, k) if abs(k) > 1e-6 else turn, 90.0 - 82.0 * abs(k), off - 0.012 * k * k) for k in a]) + vec(0, lean, 0) * (1.0 - a ** 2)[:, None]
    return [stick("band", path, [0.0068] * 19, 8, region, "scrunchie", flat=wide / 0.0068)]


def ties(hair: Hair, region: str = "extra", big: float = 0.0185, thick: float = 0.0080, other: tuple = (0.0185, 0.0080), name: str = "braid_tie") -> list:
    """The bands of both heads of hair a model may have (Hair.rings), each worn with its own only. name: "braid_tie" where they hang on a tail."""
    second = getattr(hair, "other", None)
    own = ring_ties(hair, region, big, thick, name)
    if second is None:
        return own
    for piece in own:
        piece.choice = "hair_a"
    more = ring_ties(second, region, *other, name="bun_tie")
    for piece in more:
        piece.choice = "hair_b"
    return own + more
