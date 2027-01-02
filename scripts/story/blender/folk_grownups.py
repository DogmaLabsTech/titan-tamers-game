"""Hair, beards and clothes of the grown-up townsfolk (build_folk.py): buns, a parting, a bald crown, short curls, beards and
moustaches; a cardigan, a long skirt with its apron, a collared shirt, a waistcoat, a roll-neck, a fisherman's cap. Out of
folk_hair.py's locks and folk_wardrobe.py's cloth, on the same measures.
"""

import math

import numpy as np

import folk_clothes as wear
import folk_sdf as sdf
import folk_wardrobe as robe
from folk_body import Z, lofted, skin_weights
from folk_clothes import band, sewn_top, sleeve_end, worn
from folk_hair import Hair, Lock, Scalp, cap_of
from folk_head import Face, ribbon
from folk_mesh import Piece
from folk_sdf import ease, unit, vec
from folk_styles import curl, dice_of, over, under_fringe

CROWN = vec(0, -0.012, 0.012)


# ---------------------------------------------------------------- hair

def bun(face: Face, seed: int = 101, at: tuple = (178.0, 30.0), big: float = 0.044, part: float = 0.0, loose: bool = True, soft: float = 1.0) -> Hair:
    """The hair drawn back into a coiled bun; at: where it sits (turn, up); loose: a strand before each ear; part: where the
    front is parted (degrees from the middle)."""
    s, r = Scalp(face), dice_of(seed)
    foot = s.at(at[0], at[1], 0.004)
    way = unit((foot - CROWN)[None])[0]
    locks = list(under_fringe(s, r, 0.0))
    for turn, up in ((24, 50), (40, 44), (54, 33), (66, 20), (80, 10), (98, 6), (116, -4), (134, -17), (152, -27), (170, -32), (-170, -32), (-152, -27), (-134, -17), (-116, -4), (-98, 6), (-80, 10), (-66, 20), (-54, 33), (-42, 43), (-30, 49)):
        a = s.at(turn, up, 0.004)
        b = foot + unit((a - foot)[None])[0] * 0.012
        locks.append(Lock([a, *over(s, a, b, 0.0125 * soft, 0.005 * soft), b], 0.0205 * r(0.94, 1.08), 0.0085, root=0.65, full=0.42, tip=0.50))
    # The front, from the parting to both sides and back.
    for side in (1.0, -1.0):
        for j, (t1, u1, t2, u2) in enumerate(((14, 54, 58, 40), (12, 62, 74, 50), (9, 70, 100, 54), (6, 78, 130, 58))):
            a, b = s.at(part + side * 3, 50 + 8 * j, 0.007), foot + vec(side * 0.012, 0.004, 0.006)
            locks.append(Lock([a, s.at(part * 0.6 + side * t1 * 1.5, u1, 0.0215 * soft), s.at(side * t2, u2, 0.0205 * soft), b], 0.0225, 0.0095, root=0.55, full=0.45, tip=0.35))
    # The bun: a core and three coils laid round it.
    u = unit(np.cross(way, vec(1.0, 0.1, 0))[None])[0]
    v = np.cross(way, u)
    middle = foot + way * big * 0.62
    locks.append(Lock([foot - way * 0.004, foot + way * big * 0.5, foot + way * big * 1.05], big * 0.86, big * 0.86, out=u, root=0.95, full=0.5, tip=0.55))
    for k, (out_, h, thick, start, turns) in enumerate(((0.80, -0.20, 0.42, 0.4, 0.98), (0.66, 0.26, 0.40, 2.6, 0.95), (0.33, 0.62, 0.36, 4.4, 0.92))):
        t = np.linspace(0, 1, 11)
        a = start + t * turns * 2 * math.pi
        radius = big * (out_ - 0.10 * t)
        path = middle + (np.cos(a) * radius)[:, None] * u + (np.sin(a) * radius)[:, None] * v + (big * (h + 0.14 * t))[:, None] * way
        locks.append(Lock(path, big * thick, big * thick * 0.80, out=None, root=0.7, full=0.4, tip=0.45))
    if loose:
        for side, long in ((-1.0, 1.0), (1.0, 0.85)):
            locks.append(Lock([s.at(side * 58, 30, 0.012), vec(side * 0.1080, 0.050, 0.002), vec(side * 0.1115, 0.046, -0.040 * long), vec(side * 0.1030, 0.050, -0.076 * long), vec(side * 0.0940, 0.060, -0.098 * long)],
                              0.0098, 0.0060, out=vec(side, 0.45, 0.0), root=0.55, full=0.42, tip=0.05))
    hair = Hair(face, locks, cap_of(face, 0.0070))
    hair.reaches = (0.170, 0.250)
    hair.rays = 200
    return hair


def parted(face: Face, seed: int = 111, part: float = 30.0, high: float = 1.0, long: float = 0.0) -> Hair:
    """Short, combed over from a side parting (on the other side below 0); high: how far the front rises; long: how much farther (0 to 1) it falls beside the
    brow and into the neck."""
    s, r = Scalp(face), dice_of(seed)
    locks, other, part = [], part < 0.0, abs(part)
    for up0, up1, off, count, wide in ((4, -25, 0.0075, 12, 0.0190), (24, -8, 0.0110, 12, 0.0205), (42, 10, 0.0150, 12, 0.0220)):  # the back and the sides
        for k in range(count):
            turn = 80.0 + (280.0 - 80.0) * k / (count - 1) + r(-3, 3)
            side = min(abs(turn - 180.0) / 100.0, 1.0)
            low = up1 - 7.0 * long * (up0 == 4) + (21.0 * side if up0 == 4 else 0.0) + r(-2, 2)
            back = (1.0 if turn < 180 else -1.0) * 9.0 * side
            locks.append(Lock(s.path([(turn - back, up0 + 13, off * 0.7), (turn, (up0 + low) / 2 + 3, off * 1.12), (turn + back * 0.8, low, off * 0.6 + 0.002)]), wide * r(0.94, 1.08), 0.0062, root=0.8, full=0.45, tip=0.20))
    for side in (1.0, -1.0):
        locks.append(Lock(s.path([(side * 64, 26, 0.008), (side * 70, 8, 0.0080), (side * 74, -13 - 6 * long, 0.0032)]), 0.0110, 0.0048, root=0.9, full=0.3, tip=0.20))
    locks += under_fringe(s, r, 8.0, off=0.0090)
    # Over the top: from the parting to the far side, one behind the other; the front ones rise and roll over.
    for k, (u0, t1, u1, lift, t2, u2, off) in enumerate(((47, 6, 47, 0.026 * high, -44 - 8 * long, 30 - 13 * long, 0.0185), (54, 2, 56, 0.031 * high, -58 - 6 * long, 30 - 14 * long, 0.0215), (62, -8, 65, 0.031 * high, -74, 28 - 8 * long, 0.0225),
                                                         (70, -34, 74, 0.029, -92, 30, 0.0220), (77, -90, 78, 0.028, -116, 32, 0.0210), (82, -140, 74, 0.027, -146, 34, 0.0205), (82, 180, 72, 0.027, 180, 34, 0.0200))):
        locks.append(Lock([s.at(part, u0, 0.007), s.at((part + t1) / 2 if k < 3 else part, u0 + 4 if k < 3 else 80, lift * 0.80), s.at(t1, u1, lift), s.at(t2, u2, off)], 0.0240 * r(0.96, 1.05), 0.0105, root=0.55, full=0.5, tip=0.22))
    # The near side of the parting, combed down and back.
    for u0, t1, u1, t2, u2 in ((48, 48, 40, 74, 20), (56, 58, 48, 92, 26), (64, 72, 56, 112, 30), (73, 98, 62, 138, 33), (80, 135, 64, 160, 34)):
        locks.append(Lock([s.at(part + 3, u0, 0.007), s.at(t1, u1, 0.0185), s.at(t2, u2, 0.0180)], 0.0215 * r(0.95, 1.05), 0.0085, root=0.55, full=0.5, tip=0.22))
    if other:
        for lock in locks:
            for v in (lock.at, lock.way, lock.out):
                v[:, 0] *= -1.0
            lock.side = np.cross(lock.way, lock.out)
    return Hair(face, locks, cap_of(face, 0.0080, 0.010))


def bald(face: Face, seed: int = 121, thick: float = 1.0) -> Hair:
    """A bald crown and a soft wreath of hair from ear to ear round the back."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    for up0, up1, off, count, wide in ((2, -26, 0.0090, 13, 0.0190), (16, -9, 0.0135, 13, 0.0205), (27, 6, 0.0125, 14, 0.0190)):
        for k in range(count):
            turn = 78.0 + (282.0 - 78.0) * k / (count - 1) + r(-3, 3)
            side = min(abs(turn - 180.0) / 100.0, 1.0)
            low = up1 + (24.0 * side if up0 == 2 else 0.0) + r(-3, 3)
            back = (1.0 if turn < 180 else -1.0) * 10.0 * side
            locks.append(Lock(s.path([(turn - back, up0 + 7 - 4 * side, off * 0.2), (turn, (up0 + low) / 2 + 3, off * 1.15 * thick), (turn + back, low, off * 0.7 * thick + 0.003)]), wide * r(0.92, 1.1), 0.0076 * thick, root=0.6, full=0.5, tip=0.22))
    for side in (1.0, -1.0):
        locks.append(Lock(s.path([(side * 68, 20, 0.002), (side * 72, 4, 0.0090), (side * 75, -15, 0.0040)]), 0.0125, 0.0060, root=0.6, full=0.4, tip=0.25))

    def cap(p: np.ndarray) -> np.ndarray:
        turn = np.degrees(np.abs(np.arctan2(p[:, 0], p[:, 1] + 0.012)))
        top = np.interp(turn, [0, 66, 74, 95, 130, 180], [-0.30, -0.30, 0.050, 0.056, 0.062, 0.066])
        low = np.interp(turn, [0, 74, 84, 90, 104, 122, 148, 180], [0.0, -0.022, -0.016, 0.018, 0.012, -0.030, -0.065, -0.070])
        on = ease((top - p[:, 2]) / 0.016) * ease((p[:, 2] - low) / 0.012)
        return face.skull(p) - 0.0105 * on + 0.004
    hair = Hair(face, locks, cap)
    hair.line = dict(front=0.40, temple=0.40, burn=0.20, nape=-0.070)
    return hair


def short_curls(face: Face, seed: int = 131, big: float = 1.0) -> Hair:
    """Soft round curls set close all over the head, to the ears and the nape."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    n = 132
    for k in range(n):
        z = 1.0 - 1.50 * (k + 0.5) / n
        turn = math.degrees(k * 2.399963) % 360.0
        up = math.degrees(math.asin(np.clip(z, -1, 1)))
        t = abs((turn + 180.0) % 360.0 - 180.0)
        line = np.interp(t, [0, 40, 56, 68, 84, 100, 124, 180], [29, 28, 22, 4, -10, -8, -22, -32])
        if up < line:
            continue
        full = ease((up - line) / 34.0)
        at = s.at(turn, up, 0.010 + 0.010 * full)
        way = at - s.at(turn, up, 0.0) + vec(0, 0, -0.012 if up < 40 else 0.0) + vec(0, -0.004, 0)
        locks.append(curl(at, way, (0.0122 + 0.0026 * full) * big * r(0.92, 1.1), (0.012 + 0.010 * full) * r(0.9, 1.1), r, 1.05, 0.60))
    locks += under_fringe(s, r, 0.0, off=0.0110)
    for turn, up in ((-40, 34), (-24, 38), (-8, 40), (8, 40), (24, 38), (40, 34), (56, 24), (-56, 24)):  # rolled back from the brow
        locks.append(curl(s.at(turn, up, 0.016), vec(0.1 * math.sin(math.radians(turn)), 0.5, 0.6), 0.0142 * big, 0.018, r, 1.1, 0.62))
    hair = Hair(face, locks, cap_of(face, 0.0125, 0.006))
    hair.rays = 220
    return hair


def under_beanie(face: Face, seed: int = 141) -> Hair:
    """What shows under a cap pulled over the ears' tops: the sides and the nape."""
    s, r = Scalp(face), dice_of(seed)
    locks = []
    for up0, up1, off, count, wide in ((2, -28, 0.0085, 13, 0.0185), (6, -14, 0.0120, 13, 0.0195)):
        for k in range(count):
            turn = 78.0 + (282.0 - 78.0) * k / (count - 1) + r(-4, 4)
            side = min(abs(turn - 180.0) / 100.0, 1.0)
            low = up1 + (24.0 * side if up0 == 2 else 12.0 * side) + r(-3, 3)
            locks.append(Lock(s.path([(turn, up0 + 9, 0.0055), (turn + r(-3, 3), (up0 + low) / 2 + 2, off * 1.05), (turn + r(-7, 7), low, off * 0.7 + 0.003)]), wide * r(0.92, 1.1), 0.0070, root=0.8, full=0.42, tip=0.18))
    for side in (1.0, -1.0):
        locks.append(Lock(s.path([(side * 66, 18, 0.006), (side * 71, 4, 0.0092), (side * 74, -16, 0.0045)]), 0.0125, 0.0058, root=0.9, full=0.3, tip=0.22))
    return Hair(face, locks, cap_of(face, 0.0040, 0.0, front=0.060))


# ---------------------------------------------------------------- beards

def moustache(face: Face, r, full: float = 1.0, long: float = 0.034, droop: float = 0.0) -> list:
    out = []
    mz = face.mouth_at
    for side in (1.0, -1.0):
        for lift, wide, k in ((0.0040, 0.0092, 1.0), (0.0066, 0.0070, 0.82)):
            x = np.array([0.0012, long * 0.42, long * 0.80, long * 1.02 * k + 0.001])
            z = mz + np.array([0.0158, 0.0142, 0.0100 - droop * 0.4, 0.0058 - droop])
            p = face.on_front(x, z, face.skull)
            q = np.maximum(p, face.on_front(x, z))
            q[:, 1] += np.array([0.0030, lift, lift * 0.9, 0.0030]) * full
            out.append(Lock(q * vec(side, 1.0, 1.0), wide * full, 0.0052 * full, out=vec(side * 0.25, 1.0, 0.0), root=0.75, full=0.40, tip=0.10))
    return out


BEARD_TOP = ([0, 14, 24, 34, 46, 60, 72, 84, 180], [-0.0890, -0.0885, -0.0840, -0.0720, -0.0600, -0.0440, -0.0100, 0.0100, 0.0100])
"""How high a beard grows at each turn round the face (degrees)."""


def bearded(hair: Hair, long: float = 0.022, seed: int = 151, full: float = 1.0, lip: bool = True, span: float = 78.0, edge: float = 16.0, close: float = 0.0, lower: float = 0.0) -> Hair:
    """The same head with a beard along its jaw and a moustache; long: how far it hangs under the chin; span, edge: how far
    round the jaw (degrees) its locks and its last shade go; close, lower: how much closer (m)
    it is cut and how much lower (m) it starts."""
    face, r = hair.face, dice_of(seed)
    s = Scalp(face)
    locks = []
    for row, (down, off, wide) in enumerate(((0.35, 0.0085, 0.0165), (0.0, 0.0120, 0.0170))):
        count = 17 - row
        for k in range(count):
            turn = -78.0 + 156.0 * (k + 0.0 * row) / (count - 1) + r(-1.5, 1.5)
            if abs(turn) > span:  # only a tuft on the chin
                continue
            t = abs(turn)
            top = np.interp(t, *BEARD_TOP) - lower - down * 0.030
            a = s.at(turn, math.degrees(math.atan2(top - CROWN[2], 0.105)), 0.0)
            chin = 1.0 - ease((t - 20.0) / 62.0)
            low = -0.126 + 0.034 * ease((t - 45.0) / 40.0) + (0.010 if span < 40.0 else 0.0)
            mid = s.at(turn * 0.98, math.degrees(math.atan2((top * 0.45 + low * 0.55) - CROWN[2], 0.100)), off * full)
            end = mid * vec(0.86 - 0.12 * chin, 0.95, 0.0) + vec(0, 0.002 * chin, low - 0.004 - long * (0.15 + 0.85 * chin))
            locks.append(Lock([a, (a + mid) / 2 + unit((mid - CROWN)[None])[0] * 0.003 * full, mid, end], wide * r(0.94, 1.1), 0.0078 * full, root=0.6, full=0.5, tip=0.22 if long > 0.03 else 0.35))
    locks += moustache(face, r, full * 0.9, 0.027, -0.002) if lip else []
    head_cap = hair.cap

    def cap(p: np.ndarray) -> np.ndarray:
        turn = np.degrees(np.abs(np.arctan2(p[:, 0], p[:, 1] + 0.012)))
        on = ease((np.interp(turn, *BEARD_TOP) - lower - p[:, 2]) / 0.010) * ease((span + edge - turn) / 8.0) * ease((p[:, 2] + 0.150) / 0.010)
        return np.minimum(head_cap(p), face.skull(p) - (0.0095 - close) * on + 0.004)
    hair.locks, hair.cap, hair.beard = hair.locks + locks, cap, True
    hair.low = min(hair.low, -0.150 - long)
    return hair


def with_moustache(hair: Hair, full: float = 1.0, long: float = 0.036, droop: float = 0.0, seed: int = 161) -> Hair:
    hair.locks = hair.locks + moustache(hair.face, dice_of(seed), full, long, droop)
    return hair


# ---------------------------------------------------------------- worn on the head

def beanie(face: Face, region: str = "extra", rim: str = "extra") -> list:
    """A knitted fisherman's cap with a rolled edge."""
    n, rows = 44, 11
    a = np.linspace(-math.pi, math.pi, n, endpoint=False)
    low = 0.040 + 0.016 * np.cos(a)
    grid = []
    for t in np.linspace(0.0, 1.0, rows):
        up = t * math.pi / 2.0
        rr = np.cos(up) ** 0.55
        crease = 1.0 + 0.012 * t * np.cos(a * 6.0)
        grid.append(np.stack([np.sin(a) * 0.1185 * rr * crease, -0.018 + np.cos(a) * 0.1345 * rr * crease - 0.006 * t, low * (1 - t) + 0.040 * t + 0.112 * math.sin(up)], -1))
    grid = np.array(grid)
    dome = lofted("cap", grid[:-1], None, region, None, 1.0, "knit_cap")
    if ((dome.points - vec(0, -0.018, 0.03)) * dome.normals).sum() < 0:
        dome.faces, dome.normals = dome.faces[:, ::-1].copy(), -dome.normals
    ring = grid[-2]
    lid = Piece("cap_top", np.concatenate([ring, [grid[-1].mean(0)]]), [(k, (k + 1) % n, n) for k in range(n)], None, region, None, 1.0, "knit_cap")
    if lid.normals[:, 2].mean() < 0:
        lid.faces, lid.normals = lid.faces[:, ::-1].copy(), -lid.normals
    edge = band("cap_roll", grid[0] + vec(0, 0, 0.012), Z, 0.036, 0.0058, rim, 44, "rib", grow=0.0, turned_in=0.030)
    return [dome, lid, edge]


# ---------------------------------------------------------------- clothes

def cardigan_front(p: np.ndarray) -> np.ndarray:
    half = 0.016 + 0.052 * ease((p[:, 2] - 1.02) / 0.20)
    return np.where(p[:, 1] > 0.0, half - np.abs(p[:, 0]), -1.0)


def cardigan(hem: float = 0.700, over_: int = 2, flare: float = 0.0, triangles: int = 2900) -> list:
    """A long knitted jacket (or, flared, a coat), worn open over a shirt: an edge down both fronts and round the neck, two pockets."""
    p, f = sewn_top(0.027, 0.046, (0.014, 0.020, 0.021), 1.92, hem, 0.062, 0.0, 0.026, (1.0, 0.82), cardigan_front, over_, bend=13.0 if not flare else 34.0, weight=0.7 if not flare else 0.5, frames=36, flare=flare)
    if flare:  # a coat of firm cloth: it hangs smooth below the waist
        for loop in robe.cloth.rims_of(f):  # its hem runs level and even
            q = p[loop].copy()
            low = ease((hem + 0.095 - q[:, 2]) / 0.045)[:, None]
            q[:, 2] = q[:, 2] * (1.0 - low[:, 0]) + (hem + 0.012) * low[:, 0]
            for _ in range(60):
                q = q * (1.0 - low * 0.5) + (np.roll(q, 1, 0) + np.roll(q, -1, 0)) * 0.25 * low
            p[loop] = q
        calm = robe.cloth.relaxed(p, f, 26)
        low = ease((0.900 - p[:, 2]) / 0.10)[:, None] 
        p = p * (1.0 - low) + calm * low
    top = worn("top", p, f, "top", triangles, lining=0.055, even=0.80, paint="jumper")
    end, way = sleeve_end(1.92)
    cuff = band("cuff.R", wear.loop_near(p, f, end), way, 0.036, 0.0048, "top", 20, "rib")
    out = [top, cuff, cuff.mirrored("cuff.L")]
    half = lambda z: 0.016 + 0.052 * float(ease((z - 1.02) / 0.20)) + 0.010
    down = [1.190, 1.140, 1.080, 1.010, 0.930, 0.850] + ([0.780] if hem > 0.65 else [0.780, 0.700, 0.630]) + [hem + 0.008]
    right = [vec(half(z), 0.16, z) for z in down]
    neck = [vec(0.0700, 0.034, 1.236), vec(0.0660, -0.030, 1.262), vec(0.0, -0.066, 1.270), vec(-0.0660, -0.030, 1.262), vec(-0.0700, 0.034, 1.236)]
    left = [q * vec(-1.0, 1.0, 1.0) for q in right[::-1]]
    edge = robe.strap(top, right[::-1] + neck + left[::-1], 0.0125, "trim", 0.0056, "edge", "strap_knit", 64)
    out.append(edge)
    for s in (1.0, -1.0):
        c = [(0.050, 0.770), (0.112, 0.770), (0.112, 0.838), (0.050, 0.838)]
        c = [(s * x, z) for x, z in (c if s > 0 else [c[1], c[0], c[3], c[2]])]
        out.append(wear.patch("pocket", top, c, "top", 0.0040, 6, 6, "pocket"))
    return out


def neck_stand(p, f, region: str) -> Piece:
    return band("neckline", (wear.loop_near(p, f, wear.NECK_MIDDLE - vec(0, 0, 0.03)) - wear.NECK_MIDDLE) * vec(0.90, 0.92, 1.0) + wear.NECK_MIDDLE + vec(0, 0, 0.006), Z, 0.026, 0.0034, region, 28, "belt", turned_in=0.008)


def seen_in_front(pieces: list) -> list:
    """Of a shirt under a cardigan only what its opening shows: the front, and the collar."""
    out = []
    for piece in pieces:
        if piece.name.startswith("cuff"):
            continue
        if piece.name in ("under", "top"):
            x, y, z = piece.points.T
            keep = (np.abs(x) < 0.060 + 0.022 * ease((z - 1.02) / 0.16)) & (y > -0.02) | (z > 1.205) & (np.abs(x) < 0.070)
            piece.faces = piece.faces[keep[piece.faces].all(1)]
        elif piece.name.startswith("collar"):  # its ends lie under the coat
            keep = np.abs(piece.points[:, 0]) < 0.068
            piece.faces = piece.faces[keep[piece.faces].all(1)]
        out.append(piece)
    return out


def shirt(region: str = "top", over_: int = 1, paint: str = "plain_top", hem: float = 0.745, tuck: float = 0.0, reach: float = 1.93, buttons: bool = True) -> list:
    """A buttoned shirt with a folded collar and cuffs."""
    p, f = sewn_top(0.018, 0.034, (0.012, 0.018, 0.018), reach, hem, 0.0600, 0.0, 0.022 if reach > 1.0 else 0.0, (1.0, 0.82), over=over_, bend=11.0, weight=0.8, neck_low=0.004)
    if tuck:
        p, f = robe.cloth.cut_away(robe.tucked(p, tuck), f, np.where(np.abs(p[:, 0]) < 0.19, tuck - 0.040 - p[:, 2], -1.0))
    top = worn("top" if region == "top" else "under", p, f, region, 2700, even=0.82, paint=paint, lining=0.030 if not tuck else 0.0)
    out = [top, neck_stand(p, f, region)] + robe.round_collar(top, region, True)
    if reach > 1.0:
        end, way = sleeve_end(reach)
        cuff = band("cuff.R", wear.loop_near(p, f, end), way, 0.034, 0.0044, region, 20, "belt" if reach > 1.6 else "rolled", grow=0.002)
        out += [cuff, cuff.mirrored("cuff.L")]
    if buttons:
        spots = [z for z in (1.165, 1.105, 1.045, 0.985, 0.925, 0.865, 0.805) if z > (tuck or hem) + 0.02]
        at, n = wear.shot_on(top.high[0], top.high[1], np.array([(0.0, 0.3, z) for z in spots]), np.tile(vec(0, -1.0, 0), (len(spots), 1)))
        for q, m in zip(at, n):
            if not np.isnan(q).any():
                out.append(wear.button(q + (m if m[1] > 0 else -m) * 0.0004, m if m[1] > 0 else -m, 0.0052))
    return out


def roll_neck(tuck: float = 0.0) -> list:
    """A soft jumper with a high rolled neck."""
    out = [p for p in robe.jumper(1 if not tuck else 0, tuck) if p.name != "neckline"]
    top = out[0]
    ring = wear.loop_near(top.high[0], top.high[1], wear.NECK_MIDDLE - vec(0, 0, 0.03))
    middle = wear.NECK_MIDDLE
    roll = band("neckline", (ring - middle) * vec(0.90, 0.93, 0.6) + middle + vec(0, 0, 0.004), Z, 0.044, 0.0070, "top", 30, turned_in=0.030)
    return out + [roll]


def long_skirt(hem: float = 0.330, region: str = "bottom") -> list:
    """A full skirt to the calf, and the shins under it."""
    return robe.swing_skirt(0.872, hem, 10, region, False, 0.030, 1.30)


def apron(under: Piece, skirt: Piece, region: str = "extra", low: float = 0.90) -> list:
    """An apron over a skirt: its bib and straps, a wide leaf that hangs before the skirt, its band and the bow behind."""
    rows = 8
    around = len(skirt.points) // rows
    grid = skirt.points.reshape(rows, around, 3)
    a = np.linspace(0, 2 * math.pi, around)
    a = np.where(a > math.pi, a - 2 * math.pi, a)
    pick = np.argsort(a)
    pick = pick[(a[pick] > -1.02) & (a[pick] < 1.02)]
    grid = grid[:, pick]
    out_ = unit(grid * vec(1.0, 1.25, 0.0))
    calm = grid.copy()  # it hangs calmer than the skirt under it
    r = np.hypot(grid[..., 0], grid[..., 1])
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    big = uniform_filter1d(maximum_filter1d(r, 7, axis=1, mode="nearest"), 7, axis=1, mode="nearest")
    calm[..., :2] = grid[..., :2] * (np.maximum(big, r) / r)[..., None]
    top, floor = calm[0, :, 2].mean(), calm[-1, :, 2].min()
    t = np.linspace(0.0, low, 9)
    at = np.linspace(0.0, 1.0, rows)
    share = (top - calm[:, :, 2].mean(1)) / (top - floor)
    leaf = np.array([[np.array([np.interp(v, share, calm[:, j, c]) for c in range(3)]) for j in range(len(pick))] for v in t])
    lift = 0.0075
    side = np.array([[np.interp(v, share, out_[:, j, c]) for c in range(3)] for v in t for j in range(len(pick))]).reshape(leaf.shape)
    leaf = leaf[:, ::2] + side[:, ::2] * lift
    side = side[:, ::2]
    # Its edges are turned in on to the skirt.
    rowsx = np.concatenate([leaf[:, :1] - side[:, :1] * lift * 1.1, leaf, leaf[:, -1:] - side[:, -1:] * lift * 1.1], 1)
    rowsx = np.concatenate([rowsx, rowsx[-1:] - np.concatenate([side[-1:, :1], side[-1:], side[-1:, -1:]], 1) * lift * 1.1], 0)
    piece = ribbon("apron", rowsx, region, 1.0, "apron", vec(0, 1.0, 0.1))
    n, k = rowsx.shape[:2]
    wide = np.linalg.norm(np.diff(leaf[4], axis=0), axis=1).sum()
    u = np.concatenate([[0.0], np.linspace(0, 1, k - 2), [1.0]])
    v = np.concatenate([np.linspace(0, 1, n - 1), [1.0]])
    piece.extra["stitch"] = np.minimum(np.minimum(np.tile(u, n), 1 - np.tile(u, n)) * wide, (1 - np.repeat(v, k)) * (top - floor) * low)
    piece.extra["pleat"] = np.full(n * k, 0.8)
    piece.normals = unit(piece.normals * 0.5 + unit(piece.points * vec(1.0, 1.25, 0.0) + vec(0, 0, 0.045)) * 0.5)
    piece.bones = wear.skirt_weights(piece.points)
    turn = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    ring = np.stack([np.sin(turn) * 0.1085, np.cos(turn) * 0.0925 - 0.003, np.full(40, 0.884)], -1)
    belt = robe.lit_flat(band("waist", ring, Z, 0.036, 0.0058, region, 40, "belt"))
    out = [piece, belt] + robe.bib(under, region)
    bow = robe.bow(belt, region)
    return out + bow


def waistcoat(shirt_: list | None = None) -> list:
    """A knitted waistcoat with a deep neck over a collared shirt."""
    under = shirt_ or shirt("under", 1, tuck=0.0, hem=0.800)
    return under + robe.vest(quilted=False)


def bow_tie(on: Piece, region: str = "extra") -> list:
    from folk_body import stick
    y = 0.086
    at = vec(0.0, y, 1.196)
    out = []
    for s in (1.0, -1.0):
        out.append(stick("bowtie", np.array([at, at + vec(s * 0.012, 0.004, 0.001), at + vec(s * 0.030, -0.002, 0.0), at + vec(s * 0.033, -0.004, 0.0)]), [0.0060, 0.0105, 0.0150, 0.0140], 8, region, "scrunchie", flat=0.45))
    out.append(stick("bowtie", np.array([at + vec(0, 0.004, 0.009), at + vec(0, 0.008, 0.0), at + vec(0, 0.004, -0.009)]), [0.0060, 0.0080, 0.0060], 7, region, "scrunchie"))
    for piece in out:
        piece.bones = {"chest": np.ones(len(piece.points))}
    return out
