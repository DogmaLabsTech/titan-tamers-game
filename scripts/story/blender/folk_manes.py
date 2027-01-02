"""Big heads of hair for the townsfolk (build_folk.py), each with an outline of its own that is known from across the street: sculpted
clumps over a darker layer, out of folk_hair.py's locks. Measured from the head's middle, as folk_head.py.
"""

import math
from functools import partial

import numpy as np

import folk_sdf as sdf
from folk_hair import Hair, Lock, Scalp, cap_of, hairline
from folk_head import Face
from folk_sdf import ease, ellipsoid, join, unit, vec
from folk_styles import curl, dice_of, over, under_fringe


class Mane(Hair):
    """Hair that reaches farther than folk_hair.Hair looks: side, top, low, back, front: how far each way (a lock that reaches farther is cut
    off flat there, and one looks into it); cell: how finely it is cut."""

    def __init__(self, face: Face, locks: list, cap, melt: float = 0.0034, side: float = 0.17, top: float = 0.215, low: float = -0.21, back: float = -0.27, front: float = 0.17, cell: float = 0.0024) -> None:
        super().__init__(face, locks, cap, melt)
        self.reaches, self.low = (side, top), low
        self.back, self.front, self.cell = back, front, cell
        self.step = 3  # the cap is worked out on every so many-th place

    def build(self, triangles: int, *_same, **_too):
        return super().build(int(triangles * 0.95), (None, self.back, None), (None, self.front, None), self.cell)

    def field_grid(self, low, high, cell: float) -> tuple:
        """As Hair's, but a long lock is only measured in the blocks it runs through, not in the whole box round it."""
        low, high = np.asarray(low, dtype=float), np.asarray(high, dtype=float)
        locks, self.locks = self.locks, []
        n = np.ceil((high - low) / cell).astype(int) + 1
        try:
            grid = self.capped(low, n, cell, self.step)
        finally:
            self.locks = locks
        block = 4
        half = 0.5 * math.sqrt(3.0) * block * cell
        for lock in locks:
            pad = lock.reach() + 2.5 * cell
            a = np.maximum(np.floor((lock.at.min(0) - pad - low) / cell).astype(int), 0) // block
            b = np.minimum(np.ceil((lock.at.max(0) + pad - low) / cell).astype(int) + 1, n)
            spots = np.stack(np.meshgrid(*[np.arange(a[k], (b[k] + block - 1) // block) for k in range(3)], indexing="ij"), -1).reshape(-1, 3)
            middle = low + (spots * block + 0.5 * block) * cell
            far = np.sqrt(((middle[:, None, :] - lock.at[None]) ** 2).sum(-1)).min(1)
            spots = spots[far < pad + half + 0.5 * lock.long / (len(lock.at) - 1)]
            if len(spots) == 0:
                continue
            inner = np.stack(np.meshgrid(*[np.arange(block)] * 3, indexing="ij"), -1).reshape(-1, 3)
            for part in np.array_split(spots, max(1, len(spots) // 800)):
                index = (part[:, None, :] * block + inner[None]).reshape(-1, 3)
                index = index[(index < n).all(1)]
                p = low + index * cell
                d = lock.near(p, ((lock.at ** 2).sum(1) - 2.0 * p @ lock.at.T).argmin(1))[0]
                i, j, k = index.T
                grid[i, j, k] = join(grid[i, j, k], d, self.melt)
        return self.filled(grid, cell), low

    def capped(self, low: np.ndarray, n: np.ndarray, cell: float, step: int = 3) -> np.ndarray:
        """The cap alone, worked out on every third place and drawn in between."""
        from scipy.interpolate import RegularGridInterpolator
        axes = [low[i] + cell * np.arange(n[i]) for i in range(3)]
        rough = [np.append(a[::step], a[::step][-1] + step * cell) for a in axes]
        g = np.stack(np.meshgrid(*rough, indexing="ij"), -1).reshape(-1, 3)
        look = RegularGridInterpolator(rough, self.cap(g).reshape([len(a) for a in rough]))
        grid = np.empty(n)
        for i in range(0, n[0], 24):
            part = np.stack(np.meshgrid(axes[0][i:i + 24], axes[1], axes[2], indexing="ij"), -1)
            grid[i:i + 24] = look(part.reshape(-1, 3)).reshape(part.shape[:3])
        return np.minimum(grid, 0.05)


class Clump(Lock):
    """A lock that may turn right away from the head, as a flicked end or a wing does: which way it faces is taken where that is surest and
    carried along from there to both its ends, so that it never flips on the way."""

    def __init__(self, path, wide: float, thick: float, out=None, **more) -> None:
        super().__init__(path, wide, thick, None, **more)
        away = self.at - vec(0.0, -0.014, 0.0) if out is None else np.tile(np.asarray(out, dtype=float), (len(self.at), 1))
        off = away - self.way * (away * self.way).sum(1)[:, None]
        sure = np.linalg.norm(off, axis=1) / np.maximum(np.linalg.norm(away, axis=1), 1e-9)
        first = int(np.argmax(sure))
        self.out = np.zeros_like(self.at)
        self.out[first] = off[first] / max(np.linalg.norm(off[first]), 1e-9)
        for order in (range(first + 1, len(self.at)), range(first - 1, -1, -1)):
            last = self.out[first]
            for i in order:
                turned = last - self.way[i] * (last @ self.way[i])
                last = self.out[i] = turned / max(np.linalg.norm(turned), 1e-9)
        self.side = np.cross(self.way, self.out)


def rounded(lock: Lock, both: bool = False) -> Lock:
    """Its end (or both its ends) round as a fingertip is, not cut straight across."""
    for root in (False, True) if both else (False,):
        left = (lock.t if root else 1.0 - lock.t) * lock.long
        size = max(float(lock.wide[0 if root else -1]) * 1.2, 0.004)
        k = np.sqrt(np.clip(1.0 - (np.clip(size - left, 0.0, None) / size) ** 2, 0.0, 1.0))
        lock.wide, lock.thick = np.maximum(lock.wide * k, 0.0024), lock.thick * (0.45 + 0.55 * k)
    return lock


class Comb:
    """A head of hair being laid, clump by clump, over the places it passes: (turn round the head, how high, how far off the skull) in
    degrees and metres, or a place of its own (vec). Broad flat clumps of different widths that taper make hair; many alike make ropes."""

    def __init__(self, face: Face, seed: int) -> None:
        self.face, self.s, self.r, self.locks = face, Scalp(face), dice_of(seed), []

    def lay(self, spots: list, wide: float, thick: float = 0.0125, dark: float = 0.0, root: float = 0.55, full: float = 0.50, tip: float = 0.14, **more) -> Lock:
        lock = Clump([p if isinstance(p, np.ndarray) else self.s.at(*p) for p in spots], wide, thick, root=root, full=full, tip=tip, **more)
        if tip > 0.3:
            rounded(lock)
        self.locks.append(under(lock, dark) if dark else lock)
        return lock

    def back(self, side: float, along: float, off: float) -> np.ndarray:
        """A place on the way from the brow over the crown to the nape: side: degrees to his right of the middle; along: 0 straight ahead,
        90 the crown, 180 straight behind."""
        a, b = math.radians(side), math.radians(along)
        x, y, z = math.sin(a), math.cos(a) * math.cos(b), math.cos(a) * math.sin(b)
        return self.s.at(math.degrees(math.atan2(x, y)), math.degrees(math.asin(max(-1.0, min(1.0, z)))), off)

    def both(self, spots: list, wide: float, thick: float = 0.0125, much: float = 0.08, **more) -> None:
        """The same on both sides of the head, a little different on each."""
        for side in (1.0, -1.0):
            own = [p * vec(side, 1, 1) + vec(0, self.r(-0.003, 0.003), self.r(-0.004, 0.004)) if isinstance(p, np.ndarray) else (side * p[0] + self.r(-2, 2), p[1] + self.r(-2, 2), p[2]) for p in spots]
            self.lay(own, wide * self.r(1.0 - much, 1.0 + much), thick, **more)

    def lining(self, low: float = -26.0, side: float = 4.0, count: int = 9, off: float = 0.0105, wide: float = 0.034) -> None:
        """The dark layer: flat short clumps round the sides and the back; low, side: how far down (degrees) they go at the nape and at the ears."""
        for k in range(count):
            turn = 78.0 + 204.0 * k / (count - 1)
            back = math.sin(math.radians((turn - 78.0) / 204.0 * 180.0)) ** 0.7
            end = side + (low - side) * back
            self.lay([(turn, 46, off), (turn, 24, off * 1.1), (turn, 0.45 * 24 + 0.55 * end, off), (turn, end, off * 0.55)], wide, 0.0100, dark=1.0, root=0.7, full=0.45, tip=0.70)

    def cushion(self, high: float, lean: float = 0.0) -> None:
        """What fills a top that stands `high` off the skull, or one sees through beneath its tips. lean: degrees it goes over on its way back."""
        for side, wide in ((-31, 0.044), (31, 0.044), (0, 0.050)):
            self.lay([self.back(side, 42, 0.008), self.back(side + 0.3 * lean, 62, max(high * 0.52, 0.012)), self.back(side + 0.7 * lean, 92, max(high * 0.50, 0.014)), self.back(side + lean, 118, max(high * 0.30, 0.0165)), self.back(side + lean, 138, 0.0125)],
                     wide, max(0.0165, high * 0.40), dark=0.7, root=0.80, full=0.50, tip=0.60)

    def front(self, swept: float = 0.0, off: float = 0.0098) -> None:
        """The dark layer over the brow, drawn back from the hairline."""
        self.locks += [under(l) for l in under_fringe(self.s, self.r, swept, off=off, start=1.0)]


def neck_under(p: np.ndarray) -> np.ndarray:
    """The neck as folk_head.py's mesh has it, from the skull down to its last loop: it widens downwards."""
    return sdf.capsule(p, vec(0.0, -0.012, -0.080), vec(0.0, -0.012, -0.138), 0.0315, 0.0436)


def thick_neck(p: np.ndarray, foot: float = 0.0) -> np.ndarray:
    """A strong man's neck (Person.throat), down into his collar. foot: how wide it gets where it meets the shoulders (its radius, m)."""
    d = sdf.capsule(p, vec(0.0, -0.012, -0.080), vec(0.0, -0.012, -0.178), 0.0325, 0.0515)
    return join(d, sdf.length(p - vec(0.0, -0.012, -0.115 - foot)) - foot, 0.012) if foot else d


NAPE = ((0, 90, 96, 103, 112, 124, 148, 180), (0.30, 0.30, 0.014, -0.022, -0.052, -0.076, -0.099, -0.108))
"""How far down (m under the head's middle) the hair grows at each turn round the head: straight down behind the ear, then in to the neck."""
COLLAR = ((0, 82, 90, 100, 114, 140, 180), (0.30, 0.30, -0.030, -0.108, -0.162, -0.186, -0.192))
"""The same for hair that goes down into the collar (to_the_collar)."""


def to_the_nape(hair: Hair, thick: float = 0.0062) -> Hair:
    """The same head of hair, its dark layer going on from behind the ears down to the nape and two fingers over the neck: from behind no
    skin goes up into the hair."""
    if hair.nape is not None or hair.cap is None:
        return hair
    cap, face, long = hair.cap, hair.face, getattr(hair, "long", None)
    neck = long or neck_under

    def longer(p: np.ndarray) -> np.ndarray:
        turn = np.arctan2(p[:, 0], p[:, 1] + 0.012)
        line = np.interp(np.degrees(np.abs(turn)), *(COLLAR if long else NAPE)) + 0.0024 * np.sin(turn * 23.0) + 0.0016 * np.sin(turn * 47.0 + 1.0)
        on = join(face.skull(p), neck(p), 0.010)
        own = on - (thick + 0.004) * ease((p[:, 2] - line) / 0.018) + 0.004
        return np.minimum(cap(p), np.maximum(own, line - 0.012 - p[:, 2]))
    hair.cap, hair.nape = longer, neck
    hair.low = min(hair.low, -0.215 if long else -0.140)
    return hair


def to_the_collar(hair: Hair, seed: int, foot: float = 0.0) -> Hair:
    """The same head of hair, down to the collar behind, in clumps: between short hair and a great beard one would see a slit of bare neck.
    foot: see thick_neck()."""
    hair.long = partial(thick_neck, foot=foot)
    hair.locks = hair.locks + nape_clumps(hair.face, seed, low=-0.178, high=-0.080, off=0.0105, wide=0.0235, neck=hair.long, most=76.0, count=9)
    return hair


def nape_clumps(face: Face, seed: int, low: float = -0.100, high: float = -0.030, off: float = 0.0085, dark: float = 0.45, wide: float = 0.0200, neck=neck_under, most: float = 58.0, count: int = 7) -> list:
    """Short flat clumps from under the back of the head down to the nape, two rows that lie one over the other, their tips free. most: how far
    round to the sides they go (degrees from behind); count: how many the first row has."""
    r, round_ = dice_of(seed), most
    on = lambda p: join(face.skull(p), neck(p), 0.010)

    def at(turn: float, z: float, away: float) -> np.ndarray:
        a = math.radians(turn)
        way = vec(math.sin(a), math.cos(a), 0.0)
        p = sdf.march(on, (vec(0.0, -0.012, z) + way * 0.2)[None], -way[None], 0.199)[0]
        return p + sdf.gradient(on, p[None])[0] * away
    out = []
    for row, (count, most, top, end) in enumerate(((count, round_, high, low), (count - 1, round_ * 50.0 / 58.0, high + 0.010, 0.45 * high + 0.55 * low))):
        for k in range(count):
            turn = 180.0 - most + 2.0 * most * k / (count - 1) + r(-3.0, 3.0)
            side = abs(turn - 180.0) / round_
            tip = end + 0.030 * side ** 1.6 + r(-0.004, 0.004)
            begin = top + 0.018 * side
            lean = r(-4.0, 4.0) - 5.0 * np.sign(turn - 180.0) * side
            out.append(under(Clump([at(turn, begin, 0.003), at(turn + 0.4 * lean, 0.55 * begin + 0.45 * tip, off * (1.0 + 0.25 * row)), at(turn + lean, tip, 0.0035 + 0.003 * row)], wide * r(0.9, 1.12), 0.0095, root=0.75, full=0.42, tip=0.10), dark * (1.0 - 0.5 * row)))
    return out


def under(lock: Lock, much: float = 1.0) -> Lock:
    """A lock of the lower, darker layer (folk_finish.hair)."""
    lock.under = much
    return lock


def second_hair(face: Face, hair: Hair, locks):
    """The other head of hair that some people of this model wear (Person.hair_b): its piece, to choose from (folk_mesh.CHOICES)."""
    import folk_head as heads
    other = hair.other
    more = other.build(min(getattr(other, "triangles", 3700), 5000))
    locks.choice, more.choice = "hair_a", "hair_b"
    if other.beard:
        more.shapes["talk"] = heads.jaw(more.points, face, (more.points[:, 2] < face.mouth_at - 0.004).astype(float))
    other.cap = None  # it is kept with the pieces, and nothing asks for it any more
    return more


def ball(count: int) -> np.ndarray:
    """`count` ways evenly all round."""
    k = np.arange(count) + 0.5
    z = 1.0 - 2.0 * k / count
    a = k * 2.399963
    return np.stack([np.cos(a) * np.sqrt(1.0 - z * z), np.sin(a) * np.sqrt(1.0 - z * z), z], -1)


# ---------------------------------------------------------------- curls

def cloud(face: Face, seed: int = 61, big: tuple = (0.172, 0.150, 0.140), at: tuple = (0.0, -0.036, 0.050), count: int = 190, ring: float = 0.0190, low: float = -0.056, brow: float = 0.054, turns: float = 1.25) -> Hair:
    """A cloud of springy curls that stands off all round the head: big: half its width, depth and height; at: its middle; ring: how big a
    curl is; low: how far down it goes beside the ears; brow: how far down over the forehead."""
    s, r = Scalp(face), dice_of(seed)
    middle, big = vec(*at), vec(*big)
    core = big - ring * 1.15
    locks = []

    def bare(p: np.ndarray) -> float:
        """Over 0 where the face is."""
        x, y, z = p
        side = abs(x) / 0.112
        line = brow - 0.075 * max(0.0, side - 0.55) / 0.45
        return min((y - 0.034 + 0.030 * side) / 0.02, (line - z) / 0.02)
    for way in ball(count):
        p = middle + way * core
        floor = low - 0.030 * ease(np.array([(-way[1] - 0.1) / 0.6]))[0]
        if p[2] < floor or bare(p) > 0.0:
            continue
        out = unit((way / big)[None])[0]
        size = ring * r(0.86, 1.14)
        locks.append(rounded(curl(p, out + vec(0, 0, -0.22 if p[2] < 0.05 else 0.05), size, size * r(1.5, 2.1), r, turns, 0.60), True))
    # A cloud that sits high ends above the nape: short curls close to the head go on from there to the hairline, or its bare cap shows.
    edge = at[2] - big[2] + ring * 1.4
    for up, many in ((-12, 9), (-25, 8), (-37, 7)):
        for k in range(many):
            turn = 116.0 + 128.0 * k / (many - 1) + r(-4, 4)
            root = s.at(turn, up + r(-2, 2), 0.004)
            if root[2] < edge and root[2] > hairline(root[None])[0] + 0.002:
                off = unit((s.at(turn, up, 0.02) - s.at(turn, up, 0.0))[None])[0]
                locks.append(rounded(curl(root, off + vec(0, 0, -0.75), ring * r(0.62, 0.78), ring * r(1.0, 1.4), r, 1.15, 0.60), True))
    # Over the brow: loose curls that tumble out of the cloud.
    for k, turn in enumerate((-46, -30, -14, 2, 18, 34, 49)):
        root = s.at(turn, 38 + (4 if k % 2 else 0), 0.020)
        locks.append(rounded(curl(root, vec(0.012 * turn / 10.0, 0.62, -0.80), ring * r(0.78, 0.95), r(0.022, 0.034), r, 1.35, 0.62), True))
    # The dark layer under them, from the hairline out.
    locks += [under(l) for l in under_fringe(s, r, 0.0, off=0.0125, start=2.0)]

    def cap(p: np.ndarray) -> np.ndarray:
        q = p.copy()
        head = cap_of(face, 0.0120, 0.006)(p)
        body = ellipsoid(q, middle, core * 1.02)
        side = np.abs(p[:, 0]) / 0.112
        line = brow + 0.012 - 0.075 * np.clip((side - 0.55) / 0.45, 0.0, None)
        body = np.maximum(body, np.minimum((p[:, 1] - 0.030 + 0.030 * side), line - p[:, 2]))  # not over the face
        body = np.maximum(body, low + 0.004 - 0.030 * ease((-p[:, 1] - 0.02) / 0.08) - p[:, 2])
        return np.minimum(head, body)
    hair = Mane(face, locks, cap, 0.0040, big[0] + ring * 1.6, at[2] + big[2] + ring * 1.6, -0.21, at[1] - big[1] - ring * 1.6)
    hair.rays = 260
    return hair


# ---------------------------------------------------------------- straight

def curtains(face: Face, seed: int = 81, low: float = -0.044, full: float = 1.0) -> Hair:
    """A boy's curtains: parted in the middle, each side falls in one round bow from the parting over the temple and ends beside the
    cheekbone, its tips turned a little out; short at the nape, so that the neck is free. low: how far down they reach."""
    c = Comb(face, seed)
    c.lining(-25.0, -8.0)
    c.front()
    out = lambda x, y, z: vec(0.108 + (x - 0.108) * full, y, z)
    # From the parting's front end to the crown: what frames the face, what makes the round side, what lies behind the ear. Their ends
    # close to one round edge.
    c.both([(2, 35, 0.004), (15, 45, 0.021), (37, 37, 0.031), out(0.127, 0.066, 0.024), out(0.136, 0.058, -0.012), out(0.127, 0.062, low - 0.002)], 0.0280, 0.0125, root=0.42, full=0.55, tip=0.32)
    c.both([(5, 74, 0.012), (64, 69, 0.034), (86, 46, 0.038), out(0.146, -0.012, 0.018), out(0.147, -0.014, -0.016), out(0.136, -0.010, low - 0.004)], 0.0380, 0.0135, root=0.50, full=0.55, tip=0.42)
    c.both([(3, 54, 0.010), (30, 61, 0.034), (60, 47, 0.040), out(0.147, 0.030, 0.024), out(0.153, 0.024, -0.014), out(0.146, 0.026, low - 0.002)], 0.0330, 0.0145, root=0.42, full=0.55, tip=0.36)
    c.both([(2, 46, 0.012), (20, 55, 0.034), (45, 44, 0.045), out(0.144, 0.050, 0.026), out(0.153, 0.045, -0.010), out(0.160, 0.046, low + 0.010)], 0.0150, 0.0105, root=0.45, full=0.45, tip=0.16)
    c.both([(152, 80, 0.014), (124, 62, 0.034), (117, 38, 0.034), out(0.132, -0.064, 0.004), out(0.123, -0.073, -0.028), out(0.108, -0.082, low - 0.012)], 0.0340, 0.0130, tip=0.34)
    for turn, wide, low_ in ((180, 0.0400, -28), (150, 0.0300, -25), (-148, 0.0330, -26)):
        c.lay([(turn, 76, 0.016), (turn, 48, 0.034), (turn, 18, 0.029), (turn, -10, 0.017), (turn, low_, 0.007)], wide, 0.0130, tip=0.20)
    c.locks += nape_clumps(face, seed + 1, high=-0.040)
    for turn, wide, low_ in ((166, 0.0200, -20), (-167, 0.0160, -23)):
        c.lay([(turn, 70, 0.022), (turn - 2, 46, 0.043), (turn + 3, 18, 0.038), (turn, low_, 0.018)], wide, 0.0110, tip=0.10)
    return Mane(face, c.locks, cap_of(face, 0.0085, 0.008, front=0.074), 0.0036, 0.200, 0.225, -0.165)


def crest(face: Face, seed: int = 63) -> Hair:
    """Curls piled high on top of the head, close-cut round the sides."""
    return cloud(face, seed, (0.116, 0.134, 0.102), (0.0, -0.014, 0.114), 50, 0.0290, 0.066, 0.066, 1.05)


def spikes(face: Face, seed: int = 85, long: float = 0.046, lean: float = 0.42) -> Hair:
    """Short thick hair that nobody has combed: fat points, the longest over the brow, all blown a little to one side; close at the
    neck. long: how far they stand off; lean: how much they lean to his left."""
    c = Comb(face, seed)
    c.lining(-24.0, 4.0)
    c.front()
    c.locks += nape_clumps(face, seed + 1)
    r = c.r
    for up, count, far, wide in ((2, 11, 0.42, 0.0250), (24, 11, 0.62, 0.0275), (46, 9, 1.00, 0.0300), (72, 5, 1.10, 0.0310)):
        for k in range(count):
            turn = 360.0 * (k + 0.5 * (up in (24, 72))) / count + r(-8, 8)
            back = abs(((turn + 180.0) % 360.0) - 180.0)
            if (up < 40 and back < 60) or (up < 20 and back < 84):
                continue
            a = c.s.at(turn, up, 0.006)
            way = unit((a - vec(0, -0.016, 0.012))[None])[0]
            top = min(max((up - 10.0) / 40.0, 0.0), 1.0)
            fly = unit((way * 0.75 + vec(-lean * (0.4 + 0.6 * top) + r(-0.12, 0.12), 0.16 * top - 0.10, 0.72 * top - 0.42 * (1.0 - top)))[None])[0]
            reach = long * far * r(0.85, 1.15) * (1.20 if up > 40 and back < 70 else 1.0)
            c.lay([a - fly * 0.012, a + way * reach * 0.42 + fly * reach * 0.10, a + way * reach * 0.62 + fly * reach * 0.55, a + way * reach * 0.55 + fly * reach * 1.15], wide * r(0.88, 1.10), 0.0160, root=0.80, full=0.36, tip=0.08)
    for turn, up in ((-34, 36), (-12, 40), (12, 38), (33, 35)):  # a few fall on the brow
        c.lay([(turn + 10, up + 24, 0.016), (turn + 2, up + 9, 0.026), (turn - 7, up - 5, 0.020), (turn - 12, up - 15, 0.010)], 0.0190 * r(0.9, 1.1), 0.0120, root=0.8, full=0.40, tip=0.08)
    return Mane(face, c.locks, cap_of(face, 0.0090, 0.006), 0.0040, 0.180 + 1.6 * (long - 0.046), 0.240 + 2.4 * (long - 0.046), -0.150)


def close_back(c: Comb, nape: float = -25.0, off: float = 0.0165) -> None:
    """Sides and back cut short, in two rows that lie one over the other: under a boy's or a man's fuller top."""
    r = c.r
    for turn, wide, low in ((180, 0.0330, 0), (155, 0.0270, 3), (-152, 0.0300, 1), (130, 0.0250, 8), (-127, 0.0240, 9)):
        c.lay([(turn, 58, off * 0.7), (turn + r(-5, 5), 34, off * 1.1), (turn + r(-5, 5), 8, off * 0.85), (turn + r(-6, 6), nape * 0.5 + low, off * 0.5), (turn + r(-8, 8), nape + low, 0.007)], wide, 0.0115, root=0.60, full=0.45, tip=0.10)
    for side in (1.0, -1.0):
        for t0, u0, u1, u2, k, wide in ((60, 20, 11, -4, 0.65, 0.0170), (57, 34, 27, 9, 0.85, 0.0235)):
            c.lay([(side * t0, u0, 0.004), (side * (t0 + 20), u0, off * k), (side * (t0 + 46), u1, off * k), (side * (t0 + 72), u2, off * k * 0.7), (side * (t0 + 86), u2 - 8, 0.007)], wide * r(0.94, 1.08), 0.0110, root=0.55, full=0.42, tip=0.10)


def quiff(face: Face, seed: int = 87, high: float = 0.080, lean: float = -0.022) -> Hair:
    """Fat points that stand up from the brow, the front ones highest, all leaning a little to one side; short round the ears."""
    c = Comb(face, seed)
    c.lining(-25.0, 0.0)
    c.front()
    close_back(c)
    c.locks += nape_clumps(face, seed + 1)
    r = c.r
    for side, along, up, wide in ((-4, 100, 0.34, 0.0290), (22, 104, 0.30, 0.0260), (-30, 92, 0.34, 0.0260), (32, 78, 0.44, 0.0250), (-36, 72, 0.46, 0.0250), (8, 76, 0.62, 0.0280), (-16, 74, 0.58, 0.0270), (37, 56, 0.56, 0.0240), (-31, 54, 0.70, 0.0250), (15, 53, 0.86, 0.0270), (-8, 51, 0.94, 0.0280),
                                  (36, 38, 0.60, 0.0210), (-41, 38, 0.52, 0.0200), (-23, 35, 0.84, 0.0250), (17, 35, 0.92, 0.0260), (-3, 34, 1.00, 0.0270)):
        a = c.back(side, along, 0.004)
        n = unit((a - vec(0, -0.016, 0.012))[None])[0]
        front = 1.0 if along < 60 else 0.35
        tall = high * up * r(0.92, 1.10)
        over_ = vec(lean * up + side * 0.0004, 0.0, 0.0)
        c.lay([a - n * 0.008, a + n * tall * 0.34 + vec(0, 0.010 * front, 0.004), a + n * tall * 0.30 + over_ * 0.45 + vec(0, 0.016 * front, tall * 0.42), a + n * tall * 0.16 + over_ + vec(0, 0.002 * front - 0.010 * (1.0 - front), tall * 0.98)], wide, 0.0165, root=0.80, full=0.36, tip=0.07)
    return Mane(face, c.locks, cap_of(face, 0.0090, 0.006), 0.0038, 0.170, 0.255, -0.155)


def mop(face: Face, seed: int = 89, low: float = -20.0, full: float = 1.0) -> Hair:
    """A thick mop that falls from the crown on all sides, uncombed, its points over the brows and the ears."""
    c = Comb(face, seed)
    c.lining(-28.0, -6.0)
    c.front()
    c.locks += nape_clumps(face, seed + 1, high=-0.036)
    r = c.r
    for k, (turn, wide) in enumerate(((180, 0.0360), (150, 0.0280), (-148, 0.0320), (118, 0.0310), (-114, 0.0280), (88, 0.0270), (-86, 0.0310), (62, 0.0260), (-60, 0.0240), (38, 0.0270), (-36, 0.0290), (13, 0.0250), (-12, 0.0270))):
        back = min(abs(turn) / 110.0, 1.0)
        end = 9.0 * (1.0 - back) + low * back + r(-4, 4)
        c.lay([(turn, 84, 0.016), (turn + r(-6, 6), 62, 0.034 * full), (turn + r(-6, 6), 38, 0.038 * full), (turn + r(-5, 5), 0.5 * (38 + end), 0.031 * full), (turn + r(-10, 10), end, 0.013)], wide, 0.0140, root=0.45, full=0.55, tip=0.10)
    for turn, wide, end in ((26, 0.0150, 5), (-24, 0.0165, 2), (0, 0.0130, 8), (74, 0.0150, -12), (-74, 0.0160, -8), (132, 0.0170, -14), (-132, 0.0160, -18), (165, 0.0160, -22)):
        c.lay([(turn, 74, 0.030), (turn + r(-8, 8), 50, 0.047 * full), (turn + r(-10, 10), 26, 0.043 * full), (turn + r(-14, 14), end, 0.022)], wide, 0.0115, root=0.45, full=0.48, tip=0.07)
    return Mane(face, c.locks, cap_of(face, 0.0090, 0.006, front=0.060), 0.0036, 0.180, 0.215, -0.170)


FADE = ((0, 45, 56, 62, 68, 84, 97, 104, 112, 124, 148, 180), (0.062, 0.056, 0.046, 0.020, -0.016, -0.014, 0.010, -0.024, -0.052, -0.076, -0.098, -0.104),
        (0.072, 0.068, 0.062, 0.056, 0.052, 0.050, 0.048, 0.046, 0.042, 0.034, 0.020, 0.014))
"""Shaved sides (Hair.fade): at each turn round the head where the stubble starts and where it is as dark as the hair over it."""


def flat_top(face: Face, seed: int = 73, high: float = 0.046) -> Hair:
    """Cut like a hedge: a tall block of tight curls with a flat top, wider above than below, its upper edges round, its surface cloudy (tufts of
    very different size). It grows out of the skin: thin at its lower edge, or it sits on the head like a fur hat. The sides and the nape are
    shaved, darker and darker up to it (Hair.fade, painted on the skin by folk_finish.py)."""
    from scipy.spatial import cKDTree
    line = dict(front=0.0660, temple=0.0560, burn=0.040, nape=0.004)

    def block(p: np.ndarray) -> np.ndarray:
        turn = np.degrees(np.abs(np.arctan2(p[:, 0], p[:, 1] + 0.012)))
        above = p[:, 2] - np.interp(turn, FADE[0], FADE[2]) + 0.012
        close = face.skull(p) - 0.0130 * ease(above / 0.040) + 0.0040
        x, y = p[:, 0], p[:, 1] + 0.016
        wide = 0.780 + 0.270 * ease((p[:, 2] + 0.050) / 0.200)
        wall = ((np.abs(x / 0.104) ** 2.7 + np.abs(y / 0.121) ** 2.7 + 1e-9) ** (1.0 / 2.7) / wide - 1.0) * 0.104 + 0.0150 * (1.0 - ease(above / 0.046))
        lid = p[:, 2] - (0.133 + high + 0.060 * y)
        return join(close, np.maximum(-join(-wall, -lid, 0.082), 0.004 - above), 0.016)
    # Round tufts all over it, large and small.
    r = dice_of(seed)
    ways = ball(500) + np.array([[r(-0.055, 0.055) for _ in range(3)] for _ in range(500)])
    ways = unit(ways[ways[:, 2] > -0.75])
    middle = vec(0.0, -0.016, 0.085)
    spots = sdf.march(block, middle + ways * 0.26, -ways, 0.25)
    turn = np.degrees(np.abs(np.arctan2(spots[:, 0], spots[:, 1] + 0.012)))
    spots = spots[(spots[:, 2] > np.interp(turn, FADE[0], FADE[2]) + 0.004) & (np.abs(block(spots)) < 0.002)]
    turn = np.degrees(np.abs(np.arctan2(spots[:, 0], spots[:, 1] + 0.012)))
    size = np.array([r(0.0, 1.0) for _ in range(len(spots))]) ** 1.5 * 0.0090 + 0.0095
    size *= 0.60 + 0.40 * ease((spots[:, 2] - np.interp(turn, FADE[0], FADE[2])) / 0.040)
    tree = cKDTree(spots - sdf.gradient(block, spots) * (0.62 * size)[:, None])

    def cap(p: np.ndarray) -> np.ndarray:
        d = block(p)
        near = d < 0.030
        out = d.copy()
        far, which = tree.query(p[near], k=2)
        out[near] = join(d[near], join(far[:, 0] - size[which[:, 0]], far[:, 1] - size[which[:, 1]], 0.0040), 0.0040)
        return out
    hair = Mane(face, [], cap, 0.0036, 0.150, 0.245, -0.10, -0.175)
    hair.line, hair.short, hair.step, hair.fade, hair.nape = line, True, 2, FADE, neck_under
    return hair


def ropes(face: Face, seed: int = 75, count: int = 27, long: float = 1.0) -> Hair:
    """Thick twisted locks that spring up from the crown and fall all round to the brow and over the ears; long: 1.6 down to the jaw and wide
    of it."""
    c = Comb(face, seed)
    c.lining(-24.0, 4.0)
    c.front()
    r = c.r
    for k in range(count):
        up = 78.0 - 42.0 * math.sqrt((k + 0.5) / count) - 7.0 * (k % 2)
        turn = math.degrees(k * 2.399963)
        turn = (turn + 180.0) % 360.0 - 180.0
        face_ = max(0.0, 1.0 - abs(turn) / 62.0)
        a = c.s.at(turn, up, 0.002)
        out = unit((a * vec(1, 1, 0) + vec(0, 0.016, 0))[None])[0]
        far = 0.150 - 0.012 * face_ + 0.050 * (long - 1.0) * (1.0 - face_)
        low = 0.078 - 0.060 * (1.0 - face_) - 0.040 * max(0.0, abs(turn) - 100.0) / 80.0 - 0.135 * (long - 1.0) * (1.0 - face_) + r(-0.010, 0.010)
        rise = 0.030 + 0.010 * (up - 38.0) / 46.0
        middle = vec(0, -0.016, 0) + out * (0.6 * far + 0.4 * np.linalg.norm((a + vec(0, 0.016, 0))[:2]))
        end = vec(0, -0.016, 0) + out * far * r(0.92, 1.06)
        c.locks.append(rounded(Lock([a, a + vec(0, 0, rise * 0.7) + out * 0.010, middle * vec(1, 1, 0) + vec(0, 0, max(a[2] + rise * 0.8, low + 0.05)), end * vec(1, 1, 0) + vec(0, 0, 0.5 * (a[2] + low)), end * vec(0.98, 0.98, 0) + vec(0, 0, low)], 0.0150 * r(0.9, 1.12), 0.0138, root=0.85, full=0.45, tip=0.72), True))
    return Mane(face, c.locks, cap_of(face, 0.0085), 0.0028, 0.170 + 0.040 * long, 0.225, -0.165)


# ---------------------------------------------------------------- men's

def combed(face: Face, seed: int, part: float = 26.0, high: float = 0.030, sides: float = 0.018, nape: float = -26.0, back: float = 1.0, wild: float = 0.0, burn: float = 0.0, drift: float = 14.0) -> Hair:
    """Thick hair brushed back from the brow: clumps of different widths that rise at the hairline, roll over the top and end behind the
    crown one over the other, their tips free; the sides brushed back over the ears. part: where the brow's highest wave stands (degrees to
    his right); high: how far the top stands off; sides: how far the sides do; nape: how far down it goes behind; back: how full it is there;
    wild: how far (m) tips stray; burn: how long the hair before the ears is; drift: how far (degrees) the top leans over on its way back."""
    c = Comb(face, seed)
    c.lining(nape - 2.0, -4.0, off=0.0100)
    c.front(-0.4 * drift)
    c.locks += nape_clumps(face, seed + 1, high=-0.032 if nape > -30.0 else -0.046)
    r = c.r
    stray = lambda k=1.0: k * r(0.2, 1.0) * wild
    # Behind first, then the sides, then the top: each row's tips lie over the next one's roots.
    for turn, wide, low in ((180, 0.0330, 0), (156, 0.0270, 3), (-153, 0.0300, 1), (131, 0.0250, 8), (-128, 0.0240, 9)):
        c.lay([(turn, 60, 0.016), (turn + r(-5, 5), 36, 0.026 * back), (turn + r(-5, 5), 10, 0.021 * back), (turn + r(-6, 6), nape * 0.45 + low, 0.013), (turn + r(-8, 8), nape + low, 0.008 + stray())], wide, 0.0120, root=0.60, full=0.45, tip=0.10)
    for side in (1.0, -1.0):
        for t0, u0, u1, u2, off, wide in ((60, 18, 10, -4, 0.75, 0.0165), (58, 30, 24, 6, 1.0, 0.0220), (56, 42, 40, 20, 1.30, 0.0250)):
            c.lay([(side * t0, u0, 0.004), (side * (t0 + 20), u0 + 1, sides * off), (side * (t0 + 48), u1, sides * off * 1.05), (side * (t0 + 76), u2, sides * off * 0.85), (side * (t0 + 92), u2 - 9, sides * off * 0.45 + stray())], wide * r(0.94, 1.08), 0.0115, root=0.55, full=0.42, tip=0.10)
        if burn:
            c.lay([(side * 66, 18, 0.005), (side * 74, 2, 0.0095), (side * 76, -14 * burn, 0.0050)], 0.0135, 0.0070, root=0.85, full=0.35, tip=0.30)
    c.cushion(high, 0.6 * drift * (1.0 if part > 0 else -1.0))
    rows = ((-50, 0.62, 118, 0.0230), (47, 0.66, 122, 0.0240), (-31, 0.86, 128, 0.0270), (30, 0.92, 134, 0.0290), (-11, 1.0, 138, 0.0260), (11, 1.08, 130, 0.0310), (-22, 1.16, 112, 0.0150), (22, 1.22, 106, 0.0165), (1, 1.24, 118, 0.0175))
    for k, (side, lift, end, wide) in enumerate(rows):
        wave = 1.0 + 0.30 * math.exp(-(((side - part) / 24.0) ** 2))
        root = 34.0 if k < 6 else 42.0
        up = high * lift * wave
        lean = lambda t: side * (1.0 - 0.10 * t) + drift * t * (1.0 if part > 0 else -1.0)
        c.lay([c.back(side, root, 0.004 + 0.006 * (k > 5)), c.back(lean(0.15), root + 13, up * 0.86), c.back(lean(0.45), root + 34, up * 1.02), c.back(lean(0.75), 0.45 * (root + 34) + 0.55 * end, up * 0.80), c.back(lean(1.0) + r(-4, 4), end + 6, 0.021 * back + stray(0.5))],
              wide * r(0.95, 1.06), 0.0135, root=0.55, full=0.36, tip=0.09)
    return Mane(face, c.locks, cap_of(face, 0.0085, 0.004), 0.0034, 0.175, max(0.225, 0.175 + 1.5 * high), -0.170)


def ringlets(face: Face, seed: int = 113, big: float = 1.0) -> Hair:
    """Short springy curls that stay close at the sides and tumble over the brow."""
    c = Comb(face, seed)
    c.lining(-24.0, 2.0)
    c.front()
    r = c.r
    for way in ball(96):
        p = vec(0.0, -0.014, 0.020) + way * vec(0.118, 0.128, 0.128) * (1.0 + 0.10 * (big - 1.0))
        turn = abs(math.degrees(math.atan2(p[0], p[1] + 0.012)))
        floor = float(np.interp(turn, [0, 48, 62, 80, 98, 130, 180], [0.074, 0.066, 0.024, 0.020, 0.024, -0.030, -0.054]))
        if p[2] < floor:
            continue
        size = 0.0172 * big * r(0.88, 1.14) * (0.86 if p[2] < 0.03 else 1.0)
        c.locks.append(rounded(curl(p, way + vec(0, 0.25 if turn < 40 else 0.0, -0.10), size, size * r(1.4, 1.9), r, 1.25, 0.62), True))
    for turn in (-34, -17, 1, 18, 36):
        c.locks.append(rounded(curl(c.s.at(turn, 40, 0.018), vec(0.010 * turn / 10.0, 0.66, -0.72), 0.0160 * big * r(0.88, 1.10), r(0.022, 0.030), r, 1.3, 0.60), True))
    hair = Mane(face, c.locks, cap_of(face, 0.0100, 0.004), 0.0036, 0.160, 0.205, -0.150)
    hair.rays = 420
    return hair


def old_salt(face: Face, seed: int = 163) -> Hair:
    """What shows under a knitted cap: grey tufts over the ears and down the neck, and a moustache that reaches past both cheeks."""
    from folk_grownups import under_beanie
    hair = under_beanie(face)
    r = dice_of(seed)
    hair.locks = hair.locks + whiskers(face, r, 0.098, 0.040, 1.75, 0.016)
    s = Scalp(face)
    for side in (1.0, -1.0):
        for turn, up, x, y, z, wide in ((92, 2, 1.0, 0.05, -0.55, 0.0200), (106, 6, 0.9, -0.30, -0.35, 0.0215), (122, -4, 0.8, -0.60, -0.55, 0.0205), (76, -4, 0.9, 0.45, -0.70, 0.0160)):
            a = s.at(side * turn, up, 0.002)
            way = unit(vec(side * x, y, z)[None])[0]
            far = 0.040 * r(0.9, 1.1)
            hair.locks.append(Clump([a, a + way * far * 0.5 + vec(side * 0.008, 0, 0.004), a + way * far + vec(side * 0.006, 0, 0), a + way * far * 1.35 + vec(side * 0.010, 0, 0.006)], wide, 0.0130, root=0.60, full=0.45, tip=0.12))
    hair.front = max(getattr(hair, "front", 0.0) or 0.0, 0.200)
    return hair


def swept_back(face: Face, seed: int = 137) -> Hair:
    """Salt and sun: long on top, blown back from the brow in fat waves, its ends curling out at the neck."""
    c = Comb(face, seed)
    c.lining(-34.0, -10.0, off=0.0115)
    c.front(-6.0)
    r = c.r
    for turn, wide, low in ((180, 0.0360, -0.098), (152, 0.0300, -0.094), (-149, 0.0340, -0.102), (124, 0.0300, -0.082), (-121, 0.0280, -0.078)):
        out = c.s.at(turn, -34, 0.030)
        c.lay([(turn, 58, 0.018), (turn, 30, 0.030), (turn, 2, 0.026), (turn, -22, 0.018), vec(out[0] * 1.02, out[1] * 1.04, low + 0.020), vec(out[0] * 1.34, out[1] * 1.34, low + 0.014)], wide, 0.0135, root=0.55, full=0.50, tip=0.12)
    for side in (1.0, -1.0):
        for t0, u0, u1, u2, off, wide in ((60, 20, 12, -6, 0.017, 0.0190), (58, 34, 26, 4, 0.024, 0.0250)):
            end = c.s.at(side * (t0 + 74), u2 - 12, 0.034)
            c.lay([(side * t0, u0, 0.004), (side * (t0 + 20), u0 + 2, off), (side * (t0 + 46), u1, off * 1.10), (side * (t0 + 66), u2, off), end, end + vec(side * 0.020, -0.004, 0.006)], wide, 0.0125, root=0.55, full=0.42, tip=0.11)
    c.cushion(0.040)
    for k, (side, lift, end, wide) in enumerate(((-48, 0.70, 128, 0.0260), (46, 0.74, 132, 0.0270), (-27, 0.94, 142, 0.0310), (25, 1.02, 148, 0.0330), (-1, 1.10, 152, 0.0320), (-38, 1.14, 118, 0.0165), (13, 1.26, 124, 0.0190), (36, 1.12, 112, 0.0165), (-14, 1.28, 116, 0.0180))):
        up = 0.040 * lift
        root = 33.0 if k < 5 else 40.0
        sway = 7.0 * (1 if k % 2 else -1)
        c.lay([c.back(side, root, 0.004 + 0.006 * (k > 4)), c.back(side + 2, root + 11, up * 1.15), c.back(side * 0.98 + sway, root + 34, up * 0.92), c.back(side * 0.96 - sway * 0.6, 0.45 * (root + 34) + 0.55 * end, up * 0.95), c.back(side * 0.94 + sway * 0.5, end + 8, 0.030)], wide * r(0.95, 1.06), 0.0150, root=0.50, full=0.40, tip=0.10)
    c.lay([c.back(16, 34, 0.010), c.back(22, 30, 0.034), c.s.at(34, 24, 0.040), c.s.at(47, 8, 0.024), c.s.at(52, -6, 0.022)], 0.0120, 0.0095, root=0.45, full=0.45, tip=0.07)  # one strand that will not stay back
    return Mane(face, c.locks, cap_of(face, 0.0085, 0.004), 0.0034, 0.190, 0.220, -0.185)


def windswept(face: Face, seed: int = 139, side: float = -1.0) -> Hair:
    """Hair to the chin that the wind has taken: drawn flat over the head from the windward side, and flying out in one broad wing past the
    other ear, its ends curling up."""
    c = Comb(face, seed)
    c.lining(-30.0, -14.0, off=0.0110)
    c.front(side * 10.0)
    c.cushion(0.026)
    r = c.r
    # Round the nape from the windward side: the wing's lower edge.
    for t0, u0, u1, y, z, far, wide in ((58, 14, -10, -0.050, -0.062, 0.214, 0.0290), (56, 30, 8, -0.062, -0.026, 0.236, 0.0310), (64, 46, 28, -0.070, 0.014, 0.232, 0.0310)):
        c.lay([(-side * t0, u0, 0.005), (-side * (t0 + 26), u0, 0.017), (-side * (t0 + 62), u1, 0.019), (-side * (t0 + 100), u1 - 8, 0.021), (side * (180 - t0 - 16), u1 - 14, 0.024), vec(side * 0.142, y - 0.022, z), vec(side * 0.186, y, z - 0.010), vec(side * far, y + 0.012, z + 0.010)],
              wide, 0.0170, root=0.55, full=0.72, tip=0.28)
    c.lay([(-side * 120, 44, 0.014), (-side * 150, 34, 0.026), (side * 176, 22, 0.028), (side * 146, 12, 0.028), vec(side * 0.140, -0.070, 0.016)], 0.0360, 0.0150, root=0.60, full=0.50, tip=0.40)
    c.lay([(-side * 130, 66, 0.012), (side * 178, 52, 0.027), (side * 140, 38, 0.030), (side * 112, 26, 0.030), vec(side * 0.150, -0.050, 0.052)], 0.0360, 0.0150, root=0.60, full=0.50, tip=0.40)
    # Over the top from the parting: the front ones lie lowest, those of the crown highest.
    for along, up, y, z, far, wide in ((140, 0.021, -0.050, 0.046, 0.226, 0.0310), (118, 0.024, -0.028, 0.078, 0.240, 0.0330), (94, 0.026, -0.004, 0.092, 0.246, 0.0340), (70, 0.027, 0.018, 0.070, 0.240, 0.0330), (48, 0.026, 0.036, 0.038, 0.222, 0.0310), (39, 0.017, 0.044, 0.014, 0.196, 0.0230)):
        c.lay([c.back(-side * 38, along, 0.006), c.back(-side * 20, along + 2, up * 0.90), c.back(side * 8, along + 3, up), c.back(side * 40, along, up), vec(side * 0.132, y + 0.004, z + 0.010), vec(side * 0.184, y - 0.004, z - 0.012), vec(side * far, y - 0.010, z + 0.012)],
              wide * r(0.96, 1.05), 0.0185, root=0.55, full=0.72, tip=0.28)
    # Before the lee ear, past the cheek.
    c.lay([(side * 54, 26, 0.006), (side * 70, 14, 0.020), vec(side * 0.134, 0.018, -0.006), vec(side * 0.164, 0.008, -0.030), vec(side * 0.204, 0.002, -0.022)], 0.0250, 0.0140, root=0.50, full=0.55, tip=0.20)
    # A few narrow ones on top, that fly a little farther.
    for along, y, z, far, rise in ((60, 0.030, 0.060, 0.254, 0.030), (104, -0.016, 0.092, 0.262, 0.028), (128, -0.042, 0.064, 0.248, 0.022)):
        c.lay([c.back(-side * 30, along, 0.020), c.back(side * 2, along + 2, 0.036), c.back(side * 40, along, 0.038), vec(side * 0.146, y, z + 0.016), vec(side * 0.200, y - 0.006, z + 0.006), vec(side * far, y - 0.010, z + rise)], 0.0160, 0.0120, root=0.45, full=0.55, tip=0.14)
    # The windward temple: two strands that lie back over the ear.
    c.lay([(-side * 52, 34, 0.006), (-side * 68, 22, 0.022), (-side * 92, 12, 0.026), (-side * 122, 4, 0.024), (-side * 150, -4, 0.018)], 0.0230, 0.0125, root=0.50, full=0.45, tip=0.16)
    return Mane(face, c.locks, cap_of(face, 0.0085, 0.004), 0.0034, 0.290, 0.200, -0.150)


def silver(face: Face, seed: int = 215) -> Hair:
    """An old man with all his hair still: thick and white, brushed straight back in big waves, with a short round beard."""
    hair = combed(face, seed, 14.0, 0.062, 0.043, -36.0, 1.70, 0.026)
    return great_beard(hair, 0.056, 1.14, 1.20, seed + 1, 0.004, (0.052, 0.014, 1.05, 0.006))


# ---------------------------------------------------------------- drawn back into a tail

def tied_back(face: Face, tie: np.ndarray, seed: int, lift: float = 1.0, part: float = 17.0, loose: float = 1.0, fringe: bool = True) -> list:
    """All the hair drawn back to `tie` from round the hairline, over a dark layer; a fringe swept from a parting, two loose strands."""
    s, r = Scalp(face), dice_of(seed)
    middle = vec(0, -0.012, 0.012)
    locks = [under(l) for l in under_fringe(s, r, 0.0)]
    way = unit((tie - middle)[None])[0]
    foot = sdf.march(face.skull, (middle + way * 0.25)[None], -way[None], 0.249)[0] + way * 0.006
    for turn, up in ((22, 48), (36, 43), (50, 34), (64, 20), (80, 10), (98, 6), (116, -5), (136, -18), (158, -29), (180, -32), (-158, -29), (-136, -18), (-116, -5), (-98, 6), (-80, 10), (-64, 20), (-50, 34), (-36, 43), (-22, 48), (0, 50)):
        a = s.at(turn, up, 0.004)
        if np.linalg.norm(a - foot) < 0.030:
            continue
        b = foot + unit((a - foot)[None])[0] * 0.012
        locks.append(Lock([a, *over(s, a, b, 0.0130 * lift, 0.0055 * lift), b], 0.0225 * r(0.93, 1.08), 0.0095, root=0.62, full=0.42, tip=0.50))
    if fringe:
        for k, (w1, w2, w3, wide) in enumerate((
                ((4, 50, 0.0230), (-26, 36, 0.0230), (-60, 11, 0.0150), 0.0190), ((-4, 54, 0.0265), (-38, 42, 0.0255), (-70, 14, 0.0170), 0.0205),
                ((8, 46, 0.0195), (-14, 33, 0.0195), (-46, 17, 0.0130), 0.0155), ((27, 50, 0.0220), (46, 36, 0.0215), (64, 12, 0.0145), 0.0180), ((30, 57, 0.0240), (56, 45, 0.0235), (76, 18, 0.0165), 0.0185))):
            locks.append(Lock([s.at(part - 2 * k, 57 + k, 0.010), s.at(*w1), s.at(*w2), s.at(*w3)], wide, 0.0102, root=0.55, full=0.48, tip=0.12))
    for side, long in ((-1.0, loose), (1.0, 0.86 * loose)) if loose > 0.0 else ():
        locks.append(Lock([s.at(side * 58, 30, 0.012), vec(side * 0.1090, 0.050, 0.002), vec(side * 0.1145, 0.046, -0.046 * long), vec(side * 0.1080, 0.050, -0.088 * long), vec(side * 0.0960, 0.064, -0.118 * long)],
                          0.0140, 0.0082, out=vec(side, 0.45, 0.0), root=0.55, full=0.42, tip=0.12))
    return locks


def tail_of(tie: np.ndarray, spine: list, fat: float, seed: int, count: int = 11, thick: float = 0.62, end: float = 0.10, spread: float = 1.0, bones: str = "tail") -> list:
    """A full tail of clumps round `spine` (places from the tie on): fat: how far (m) its clumps stand off the spine at its fullest."""
    from scipy.interpolate import CubicSpline
    r = dice_of(seed)
    spine = np.array([tie] + list(spine), dtype=float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(spine, axis=0), axis=1))])
    curve = CubicSpline(s, spine)
    spots = np.linspace(0, s[-1], 7)
    locks = [under(Lock(curve(np.linspace(0, s[-1] * 0.92, 6)), fat * 0.95, fat * 0.95, out=vec(0.1, -0.4, 1.0), root=0.45, full=0.45, tip=0.25, bones=bones), 0.8)]
    for k in range(count):
        a = 2 * math.pi * (k + r(-0.15, 0.15)) / count
        long = r(0.88, 1.06)
        path = []
        for i, d in enumerate(spots * long):
            t = i / 6.0
            at = curve(min(d, s[-1] * 1.04))
            way = unit((curve(min(d + 0.004, s[-1] * 1.05)) - curve(max(d - 0.004, 0.0)))[None])[0]
            u = unit(np.cross(way, vec(0.15, 1.0, 0.1))[None])[0]
            v = np.cross(way, u)
            off = fat * spread * (0.20 + 0.80 * math.sin(min(t / 0.55, 1.0) * math.pi / 2)) * (1.0 - 0.72 * max(0.0, (t - 0.55) / 0.45) ** 1.4)
            turn = a + 0.55 * t
            path.append(at + (math.cos(turn) * u + math.sin(turn) * v) * off)
        path = np.array(path)
        locks.append(Lock(path, fat * r(0.62, 0.76), fat * thick * 0.72, out=unit((path[3] - curve(s[-1] * 0.5))[None])[0], root=0.34, full=0.46, tip=end, bones=bones))
    return locks


def tie_ring(at: np.ndarray, way: np.ndarray, big: float, region: str = "extra", thick: float = 0.0105) -> list:
    """A ruffled band round a tail's root."""
    from folk_body import stick
    way = unit(np.asarray(way, dtype=float)[None])[0]
    u = unit(np.cross(way, vec(0.2, 1.0, 0.15))[None])[0]
    v = np.cross(way, u)
    a = np.linspace(0, 2 * math.pi, 22, endpoint=False)
    return [stick("scrunchie", at + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) * big, [thick + 0.0026 * (k % 2) for k in range(22)], 8, region, "scrunchie", closed=True)]


HIGH = vec(0.010, -0.066, 0.138)
"""Where Hazel's tail is tied: high on the crown, a little to her right."""


def fountain(face: Face, seed: int = 201) -> Hair:
    """A thick tail tied high on the crown: it springs up, bows over to her right and falls beside the ear, seen from the front."""
    locks = tied_back(face, HIGH, seed, 1.05)
    root = HIGH + vec(0.004, -0.006, 0.014)
    spine = [HIGH + vec(0.030, -0.014, 0.052), HIGH + vec(0.084, -0.020, 0.062), HIGH + vec(0.132, -0.018, 0.020), HIGH + vec(0.150, -0.012, -0.054), HIGH + vec(0.142, -0.008, -0.130), HIGH + vec(0.150, -0.006, -0.196)]
    locks += tail_of(root, spine, 0.0400, seed + 1, 12, end=0.12)
    hair = Mane(face, locks, cap_of(face, 0.0070), 0.0034, 0.225, 0.275, -0.20)
    hair.tails = {"tail": [spine[1], spine[2], spine[3], spine[5]]}
    hair.tie = [HIGH + vec(0.004, -0.004, 0.014), vec(0.35, -0.25, 1.0), 0.0270]
    return hair


# ---------------------------------------------------------------- beards

def whiskers(face: Face, r, wide: float = 0.056, drop: float = 0.024, fat: float = 1.0, lift: float = 0.0, tip: float = 0.10) -> list:
    """A moustache that nobody takes for lips: three clumps to each side from under the nose, out over the corners of the mouth. wide: how
    far its tips reach; drop: how far down they hang; lift: how far they turn up again; tip: how blunt they end (1: as wide as at their fullest)."""
    out = []
    top = face.mouth_at + 0.0165
    for side in (1.0, -1.0):
        for row, (up, off, size, long) in enumerate(((0.0000, 0.0105, 1.00, 1.0), (0.0040, 0.0060, 0.86, 0.80), (-0.0052, 0.0060, 0.80, 0.90))):
            x = np.array([0.0022, wide * 0.30, wide * 0.62, wide * 0.86, wide]) * long
            z = top + up + np.array([0.0010, 0.0010, -0.0050, -0.55 * drop, -drop + lift]) * (1.0 if row != 1 else 0.7)
            p = np.maximum(face.on_front(x, z, face.skull), face.on_front(x, z))
            p[:, 1] += np.array([0.35, 1.0, 1.0, 0.80, 0.55]) * off * fat
            out.append(Clump(p * vec(side, 1.0, 1.0), 0.0118 * fat * size * r(0.95, 1.06), 0.0080 * fat, out=vec(side * 0.30, 1.0, 0.15), root=0.55, full=0.42, tip=tip))
    return out


def great_beard(hair: Hair, long: float = 0.11, wide: float = 1.0, full: float = 1.0, seed: int = 171, fore: float = 0.0, moustache: tuple = (0.058, 0.026, 1.0), square: float = 0.0) -> Hair:
    """The same head with a beard that falls over the chest: broad clumps over a dark layer. long: how far it hangs under the chin (m); fore:
    how far it is pushed forward by the chest; square: 0 falls to a point, 1 is cut straight across as wide as the jaw."""
    from folk_grownups import BEARD_TOP, CROWN
    face, r, s = hair.face, dice_of(seed), Scalp(hair.face)
    locks = []
    for row, (down, off, size, short) in enumerate(((0.34, 0.0080, 0.0215, 0.80), (0.0, 0.0150, 0.0225, 1.0), (0.12, 0.0215, 0.0210, 0.90))):
        count = (13, 12, 9)[row]
        most = (80.0, 76.0, 52.0)[row]
        for k in range(count):
            turn = -most + 2.0 * most * k / (count - 1) + r(-2.0, 2.0)
            t = abs(turn)
            top = float(np.interp(t, *BEARD_TOP)) - down * 0.030
            a = s.at(turn, math.degrees(math.atan2(top - CROWN[2], 0.105)), 0.0)
            chin = 1.0 - float(ease(np.array((t - 12.0) / 66.0)))
            low = -0.126 + 0.036 * float(ease(np.array((t - 45.0) / 40.0)))
            mid = s.at(turn * 0.98, math.degrees(math.atan2((top * 0.45 + low * 0.55) - CROWN[2], 0.100)), off * full)
            hang = long * short * ((0.22 + 0.78 * chin ** 0.8) * (1.0 - square) + (0.72 + 0.28 * chin) * square) * r(0.92, 1.06)
            belly = mid * vec(wide * (1.02 + 0.06 * (1.0 - chin)), 1.04, 0.0) + vec(0, 0.004 + 0.55 * fore, low - hang * 0.45)
            end = mid * vec(wide * (0.70 + 0.22 * (1.0 - chin) + 0.24 * square), 0.98, 0.0) + vec(r(-0.004, 0.004), 0.004 + fore, low - hang)
            one = Lock([a, (a + mid) / 2 + unit((mid - CROWN)[None])[0] * 0.004 * full, mid, belly, end], size * r(0.94, 1.1), 0.0110 * full, root=0.50, full=0.55, tip=0.16 + 0.34 * square)
            if square > 0.5:
                rounded(one)
            locks.append(under(one, 0.8) if row == 0 else one)
    locks += whiskers(face, r, *moustache)
    head_cap = hair.cap

    def cap(p: np.ndarray) -> np.ndarray:
        turn = np.degrees(np.abs(np.arctan2(p[:, 0], p[:, 1] + 0.012)))
        on = ease((np.interp(turn, *BEARD_TOP) - p[:, 2]) / 0.010) * ease((94.0 - turn) / 8.0) * ease((p[:, 2] + 0.150) / 0.010)
        return np.minimum(head_cap(p), face.skull(p) - 0.0105 * on + 0.004)
    out = Mane(face, hair.locks + locks, cap, hair.melt, hair.reaches[0], hair.reaches[1], min(hair.low, -0.150 - long * 1.1), front=0.19 + fore)
    out.line, out.short, out.rays, out.beard, out.tails, out.tied = hair.line, hair.short, hair.rays, True, hair.tails, hair.tied
    return out


def wreath(face: Face, seed: int = 211, tuft: float = 0.052) -> Hair:
    """A bald dome with a soft ring of white hair round the back, that stands off over each ear in three broad wisps."""
    from folk_grownups import bald
    base, c = bald(face, seed), Comb(face, seed)
    r = c.r
    for k in range(9):
        turn = 106.0 + 148.0 * k / 8.0
        side, sign = abs(turn - 180.0) / 74.0, 1.0 if turn < 180.0 else -1.0
        c.lay([(turn - sign * 14.0 * side, 27 + r(-2, 2), 0.004), (turn - sign * 4.0 * side, 15, 0.0185), (turn + r(-3, 3), -4, 0.0195), (turn + sign * 5.0 * side + r(-4, 4), -25 + 8 * side, 0.0100)], 0.0315 * r(0.92, 1.08), 0.0130, root=0.50, full=0.45, tip=0.12)
    c.locks += nape_clumps(face, seed + 3, high=-0.040, dark=0.35)
    for side in (1.0, -1.0):
        for turn, up, x, y, z, far, wide in ((82, 25, 0.78, -0.02, 0.66, 1.30, 0.0290), (92, 13, 1.00, -0.12, 0.20, 1.55, 0.0330), (106, 0, 0.92, -0.38, -0.16, 1.20, 0.0290)):
            a = c.s.at(side * turn, up, -0.004)
            way = unit(vec(side * x, y, z)[None])[0]
            long = tuft * far * r(0.95, 1.07)
            c.lay([a, a + way * long * 0.45 + vec(0, 0, 0.008), a + way * long * 0.92 + vec(0, -0.004, 0.012), a + way * long * 1.32 + vec(-side * 0.006, -0.012, 0.004)], wide, 0.0165, root=0.78, full=0.42, tip=0.05)
    out = Mane(face, c.locks, base.cap, 0.0040, 0.115 + tuft * 1.9, 0.19)
    out.line = base.line
    return out


def fisher(face: Face, seed: int = 163) -> Hair:
    """Short thick grey hair combed back close to the head, so that a knitted cap fits over it; it puffs out softly over the ears, and a
    moustache that reaches past both cheeks."""
    hair = combed(face, seed, -20.0, 0.0150, 0.0125, -26.0, 0.74, 0.003, 0.0, 8.0)
    r = dice_of(seed + 2)
    hair.locks = hair.locks + whiskers(face, r, 0.094, 0.036, 1.75, 0.014, 0.42)
    s = Scalp(face)
    for side in (1.0, -1.0):
        for wide, spots in ((0.0330, ((76, 38, 0.004), (87, 18, 0.024), (97, 4, 0.037), (105, -5, 0.047))), (0.0360, ((98, 34, 0.004), (108, 14, 0.025), (116, -1, 0.039), (122, -11, 0.047))),
                            (0.0340, ((120, 28, 0.004), (128, 9, 0.022), (134, -7, 0.032), (138, -17, 0.036)))):
            swell = r(0.90, 1.10)
            hair.locks.append(Clump([s.at(side * (turn + r(-2, 2)), up, off * swell) for turn, up, off in spots], wide, 0.0165, root=0.70, full=0.55, tip=0.14))
    hair.front = 0.200
    return hair


def capped(face: Face, seed: int = 91) -> Hair:
    """folk_styles.under_cap()'s hair, going on down to the nape."""
    from folk_styles import under_cap
    hair = under_cap(face, seed)
    hair.locks = hair.locks + nape_clumps(face, seed + 1, high=-0.034)
    return hair


def shag(face: Face, seed: int = 97, full: float = 1.0, low: float = -0.150) -> Hair:
    """Thick hair to the shoulders that nobody has cut for a year: it falls from the crown in broad clumps, stands off wide beside the neck
    and ends in tips that turn out; a few lie over the brow. full: how far it stands off."""
    c = Comb(face, seed)
    c.lining(-30.0, -12.0, off=0.0115)
    c.front()
    r = c.r
    for turn, wide, drop in ((180, 0.0420, 0.0), (150, 0.0380, 0.006), (-148, 0.0400, -0.004), (120, 0.0380, 0.010), (-118, 0.0370, 0.004), (93, 0.0360, 0.022), (-92, 0.0370, 0.016)):
        a = math.radians(turn)
        out = vec(math.sin(a), math.cos(a), 0.0)
        far = 0.146 * full
        c.lay([(turn, 80, 0.014), (turn + r(-4, 4), 54, 0.036 * full), (turn + r(-4, 4), 24, 0.040 * full), vec(0, -0.016, -0.030) + out * far, vec(0, -0.016, low + drop + 0.030) + out * far * 1.06, vec(0, -0.016, low + drop) + out * far * r(1.12, 1.20)], wide, 0.0180, root=0.45, full=0.62, tip=0.24)
    for turn, wide, drop in ((165, 0.0220, 0.020), (-164, 0.0230, 0.026), (134, 0.0220, 0.030), (-133, 0.0210, 0.022), (106, 0.0210, 0.036), (-105, 0.0220, 0.040)):
        a = math.radians(turn)
        out = vec(math.sin(a), math.cos(a), 0.0)
        far = 0.158 * full
        c.lay([(turn, 70, 0.030), (turn + r(-6, 6), 46, 0.052 * full), (turn + r(-6, 6), 18, 0.054 * full), vec(0, -0.016, -0.040) + out * far, vec(0, -0.016, low + drop) + out * far * r(1.06, 1.16)], wide * 1.15, 0.0140, root=0.45, full=0.58, tip=0.22)
    for side in (1.0, -1.0):  # from the parting past the temples and the cheeks
        for t0, u0, y, low_, wide in ((26, 47, 0.060, -0.052, 0.0260), (48, 45, 0.034, -0.084, 0.0310)):
            c.lay([(side * 8, 62, 0.010), (side * t0, u0, 0.030 * full), vec(side * 0.128 * full, y, 0.022), vec(side * 0.140 * full, y - 0.004, 0.5 * low_), vec(side * 0.150 * full * r(0.96, 1.06), y - 0.002, low_)], wide, 0.0140, root=0.45, full=0.55, tip=0.14)
    for turn, end, wide in ((-22, 12, 0.0210), (-4, 15, 0.0200), (15, 11, 0.0220)):
        c.lay([(turn * 0.5, 74, 0.018), (turn, 50, 0.030), (turn * 1.2, 30, 0.026), (turn * 1.5, end, 0.014)], wide, 0.0120, root=0.50, full=0.45, tip=0.09)
    return Mane(face, c.locks, cap_of(face, 0.0090, 0.006), 0.0038, 0.235 * full, 0.225, low - 0.030, -0.250 * full)
