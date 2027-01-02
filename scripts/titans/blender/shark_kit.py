"""What Nibula, Cometooth and Galaxodon share, the sharks of the night sky: a skin of nebula with stars in it, a pale belly, gills that glow, a
constellation along each side, fins, teeth, tails of light, and the way they swim through the air. Each builder (build_nibula.py, build_cometooth.py,
build_galaxodon.py) describes one Shark and calls `build`; the parts come from part_kit.py.

They swim, so there is no foot to plant: they hang `floats` metres above the ground and nothing of them ever touches it. Shapes are in units of their
own, `scale` metres each; front is -Y and +X is its own left.

Moves: `idle`: it hangs in the air, a slow wave going down its body. `attack`: it rears back with its mouth wide, shoots forward and snaps it shut.
`hit`: thrown back and rolled over, then it finds its balance. `walk`: it swims, its tail beating from side to side.
"""

import math

import bpy
import numpy as np
from mathutils import Vector

import field_kit as f
import part_kit as pk
import titan_kit as k

NIGHT, FIN, MOUTH, TONGUE, TOOTH, BROW, LIGHT, ICE, ROCK = "night", "fin", "mouth", "tongue", "tooth", "brow", "light", "ice", "rock"
CHAIN = ["head", "body", "tail.1", "tail.2", "tail.3"]


class Shark:
    """One shark. `spine`: (y, z, radius) from its nose to the root of its tail fin; `cuts`: the y where one bone gives way to the next (four);
    `jaw`: [(y, z, radius)] of what is added below its mouth; `mouth`: (y, z, half widths, tip in degrees); `hinge`: (y, z) of its jaw; `teeth`: rows of
    (up or down, how many, how far round, length, radius); `eye`: (at, way, (half width, half height), slant, bulge); `colours`: (deep, cloud, bright,
    belly), `rosy`: how much more of the bright one; `fins`: how big they are; `tail`: the way its tail leaves the body (y, z)."""

    def __init__(self, **told):
        self.brow, self.dome, self.teeth, self.star_line, self.gills, self.streams, self.extra = None, None, (), (), (), 0, []
        self.cell, self.tris, self.rosy = 0.014, 5200, 0.0
        self.__dict__.update(told)
        self.line = pk.curve([(0.0, *p) for p in self.spine], 48)

    def near(self, p: np.ndarray) -> np.ndarray:
        """The middle of its body and how thick it is there, beside each point: (n, 3) of y, z, radius."""
        return np.stack([np.interp(p[:, 1], self.line[:, 1], self.line[:, i]) for i in (1, 2, 3)], 1)

    def at(self, y: float) -> np.ndarray:
        return self.near(np.array([[0.0, y, 0.0]]))[0]

    # ---- shapes
    def trunk(self) -> pk.Shape:
        s = pk.Shape()
        for a, b in zip(self.line, self.line[1:]):
            s.add(pk.rod(a[:3], b[:3], a[3], b[3]), NIGHT, 0.03)
        for a, b in zip(self.jaw, self.jaw[1:]):
            s.add(pk.rod((0, *a[:2]), (0, *b[:2]), a[2], b[2]), NIGHT, 0.12)
        if self.dome:
            s.add(pk.ball(*self.dome), NIGHT, 0.05, both=True)
        return s

    def gape(self) -> tuple:
        y, z, half, tip = self.mouth
        return pk.ball((0, y, z), half, pk.turned(x=tip))

    def body(self) -> pk.Shape:
        s = self.trunk().cut(self.gape(), MOUTH, 0.012)
        if self.brow:
            s.add(pk.ball(*self.brow), BROW, 0.012, both=True)
        return s

    def lip(self, up: int, a: float) -> tuple:
        """Where a tooth stands `a` round its mouth (radians from the front): (the point, the way in)."""
        y, z, half, tip = self.mouth
        turn, trunk = pk.turned(x=tip), self.trunk()
        way = np.array((math.sin(a) * half[0], -math.cos(a) * half[1]))
        t = np.linspace(0.05, 0.999, 240)
        p = np.stack([way[0] * t, way[1] * t, up * half[2] * np.sqrt(1 - t * t)], 1) @ turn.T + (0, y, z)
        out = np.nonzero(trunk.field(p) > -0.035)[0]
        at = p[out[0] if len(out) else -1]
        inward = np.array((-way[0], -way[1], 0.0))
        return at, inward / np.linalg.norm(inward)

    def rows(self, up: int) -> pk.Shape:
        s = pk.Shape()
        for side, count, round_, long, thick in self.teeth:
            if side != up:
                continue
            for i, a in enumerate(np.linspace(-round_, round_, count)):
                at, inward = self.lip(up, a)
                l = long * (1.1 - 0.35 * abs(a) / max(round_, 0.1)) * (1.0 if i % 2 == 0 else 0.76)
                s.add(pk.rod(at + (0, 0, up * thick), at - np.array((0, 0, up * l * 0.45)) + inward * thick * 0.2, thick, thick * 0.74), TOOTH, 0.004)
                s.add(pk.rod(at - np.array((0, 0, up * l * 0.45)) + inward * thick * 0.2, at - np.array((0, 0, up * l)) + inward * thick * 0.7, thick * 0.74, thick * 0.10), TOOTH, 0.004)
        return s

    def spot_on(self, s: int, y: float, h: float, off: float = 1.0) -> np.ndarray:
        """A point on its side, `h` of the way up (-1 its belly, 1 its back)."""
        q = self.at(y)
        a = math.asin(max(-1.0, min(1.0, h)))
        return np.array((s * math.cos(a) * q[2] * off, y, q[1] + math.sin(a) * q[2] * off))

    # ---- paint
    def nebula(self, spot: pk.Spot, belly: bool, seed: float = 0.0) -> None:
        deep, cloud, bright, pale = self.colours
        p = spot.p + seed
        on = (spot.of == NIGHT) | (spot.of == FIN)
        big = pk.NOISE(p + 0.10 * (pk.NOISE(p + 3.1, 0.2)[:, None] - 0.5), 0.52 * self.grain, 3)
        spot.lay(cloud, 0.9 * pk.step(0.46, 0.64, big) * on)
        other = pk.step(0.60 - self.rosy, 0.74 - self.rosy, pk.NOISE(p + 9.7, 0.44 * self.grain, 3))
        spot.lay(bright, 0.85 * other * on, None, np.array(pk.linear(bright)) * 0.16)
        ice = pk.step(0.60, 0.75, pk.NOISE(p + 21.3, 0.50 * self.grain, 3))
        spot.lay("#1290d8", 0.7 * ice * on, None, "#0a3450")
        if belly:
            q = self.near(spot.p)
            h = (spot.p[:, 2] - q[:, 1]) / q[:, 2]
            low = pk.step(-0.20, -0.32, h + 0.07 * (pk.NOISE(spot.p, 0.12) - 0.5)) * (spot.of == NIGHT) * pk.step(self.cuts[3], self.cuts[3] - 0.15, spot.p[:, 1])
            spot.lay(pale, low, 0.5)
            on = on * (1.0 - low)
        for size, r, share in ((0.150, 0.105, 0.55), (0.075, 0.120, 0.70)):
            far, _, own = pk.cells(p, size * self.grain, 3)
            spot.lay("#ffffff", pk.step(r, r * 0.5, far) * (own > share) * on, None, "#cfd6ff")

    def paint(self, spot: pk.Spot) -> None:
        self.nebula(spot, True)
        q, skin = self.near(spot.p), spot.of == NIGHT
        side = np.where(spot.p[:, 0] > 0, 1.0, -1.0)
        h = (spot.p[:, 2] - q[:, 1]) / q[:, 2]
        for i, y in enumerate(self.gills):  # three bent slits, alight inside
            bend = y + 0.22 * q[:, 2] * h * h
            r = np.abs(spot.p[:, 1] - bend) / (0.026 * self.grain)
            tall = pk.step(0.55 - 0.06 * i, 0.42 - 0.06 * i, np.abs(h + 0.02))
            spot.lay("#070624", pk.step(1.5, 1.1, r) * tall * skin)
            spot.lay("#4ff0ff", pk.step(0.85, 0.5, r) * tall * skin, 0.4, "#1ec8e8")
            spot.height -= 0.008 * pk.step(1.4, 0.4, r) * tall * skin
        if self.star_line:
            line, dots = np.full(len(spot.p), 9.0), np.full(len(spot.p), 9.0)
            for s in (1, -1):
                pts = [self.spot_on(s, y, z) for y, z in self.star_line]
                for a, b in zip(pts, pts[1:]):
                    t = np.clip((spot.p - a) @ (b - a) / ((b - a) @ (b - a)), 0.0, 1.0)
                    d = spot.p - a - t[:, None] * (b - a)
                    d = np.hypot(d[:, 1], d[:, 2]) + 9.0 * (side != s)
                    line = np.minimum(line, d)
                for a in pts:
                    d = spot.p - a
                    r = np.hypot(d[:, 1], d[:, 2])
                    dots = np.minimum(dots, r / (1.0 + 0.45 * np.cos(4 * np.arctan2(d[:, 2], d[:, 1]))) + 9.0 * (side != s))
            g = self.grain
            spot.lay("#0a0830", 0.75 * pk.step(0.030 * g, 0.018 * g, line) * skin)
            spot.lay("#ffe9a0", pk.step(0.012 * g, 0.007 * g, line) * skin, None, "#d8a848")
            spot.lay("#0a0830", 0.75 * pk.step(0.052 * g, 0.040 * g, dots) * skin)
            spot.lay("#fff6cc", pk.step(0.036 * g, 0.028 * g, dots) * skin, None, "#ffd878")

    # ---- parts
    def go(self) -> list:
        g = self.fins
        joints = [self.line[0][:3]] + [np.array((0, *self.at(y)[:2])) for y in self.cuts] + [self.line[-1][:3] + self.line[-1][:3] - self.line[-3][:3]]
        chain, (hy, hz) = pk.along(joints, CHAIN, 0.10 * g), self.hinge
        my, mz, _, tip = self.mouth
        slope = math.tan(math.radians(tip))

        def bend(p: np.ndarray) -> dict:
            w = chain(p)
            below = mz + slope * (p[:, 1] - my) - p[:, 2]
            j = pk.step(-0.035 * g, 0.035 * g, below) * pk.step(hy + 0.12 * g, hy - 0.06 * g, p[:, 1])
            w["jaw"], w["head"] = w["head"] * j, w["head"] * (1 - j)
            return w

        out = [pk.Part("Body", "body", "Body", "Body", self.tris, self.body(), self.cell, bend=bend, paint=self.paint)]
        for up, bone in ((1, "head"), (-1, "jaw")):
            row = self.rows(up)
            if row.solids:
                count = sum(r[1] for r in self.teeth if r[0] == up)
                out.append(pk.Part("Upper" if up > 0 else "Lower", bone, f"{'Upper' if up > 0 else 'Lower'} teeth", "Head", count * 64, row, 0.0075 * g))
        if self.tongue:
            out.append(pk.Part("Tongue", "jaw", "Tongue", "Head", 220, pk.Shape().add(pk.ball(*self.tongue), TONGUE), 0.012 * g))
        glow = lambda spot: self.nebula(spot, False, 1.7)
        fine = 0.0105 * g
        y0, z0, r0 = self.at(self.fin_at)
        for s, side in ((1, "L"), (-1, "R")):
            b = np.array((s * r0 * 0.70, y0 - 0.06 * g, z0 - r0 * 0.42))
            out.append(pk.Part(f"Fin{side}", f"fin.{side}", f"{k.side(s)} fin", "Fins", 620, pk.Shape().add(fin(b, b + np.array((s * 0.78, 0.30, -0.44)) * g, (0, 1, 0.1), 0.235 * g, 0.050 * g, 0.28 * g), FIN), fine, paint=glow))
        b = np.array((0, y0 + 0.05 * g, z0 + r0 * 0.75))
        out.append(pk.Part("Dorsal", "body", "Back fin", "Fins", 560, pk.Shape().add(fin(b, b + np.array((0, 0.30, 0.80)) * g, (0, 1, 0), 0.270 * g, 0.055 * g, 0.20 * g), FIN), fine, paint=glow))
        end, way = self.line[-1][:3], np.array((0.0, *self.tail))
        way /= np.linalg.norm(way)
        up = np.array((0, -way[2], way[1]))
        fluke = pk.Shape().add(fin(end - way * 0.05 * g - up * 0.02 * g, end + (way * 0.42 + up * 0.80) * g, way, 0.150 * g, 0.050 * g, 0.12 * g), FIN, 0.02)
        fluke.add(fin(end - way * 0.05 * g + up * 0.02 * g, end + (way * 0.30 - up * 0.50) * g, way, 0.120 * g, 0.045 * g, 0.08 * g), FIN, 0.02)
        y2, z2, r2 = self.at(self.small_at)
        for s in (1, -1):
            b = np.array((s * r2 * 0.6, y2, z2 - r2 * 0.6))
            out.append(pk.Part("Small" + "LR"[s < 0], "tail.1", f"{k.side(s)} small fin", "Fins", 200, pk.Shape().add(fin(b, b + np.array((s * 0.27, 0.16, -0.12)) * g, (0, 1, 0), 0.095 * g, 0.034 * g, 0.10 * g), FIN), fine, paint=glow))
        out.append(pk.Part("Fluke", "tail.3", "Tail fin", "Fins", 800, fluke, fine, paint=glow))
        if self.streams:
            out.append(pk.Part("Comet", "comet", "Comet tail", "Fins", 1500, self.comet(end, way, up), 0.0100 * g, bend=pk.along([end, end + way * 0.55 * g, end + way * 1.3 * g], ["comet", "comet.2"], 0.12 * g), paint=lambda spot: self.shine(spot, end, way)))
        return out + self.extra

    def comet(self, end, way, up) -> pk.Shape:
        rng, s, g = np.random.default_rng(3), pk.Shape(), self.fins
        for i in range(self.streams):
            a = 2 * math.pi * i / self.streams
            off = np.array((math.cos(a), 0, 0)) + up * math.sin(a)
            long, to = rng.uniform(0.60, 0.95) * g, off * rng.uniform(0.10, 0.26) * g
            at = end + off * 0.035 * g
            s.rope([(*at, 0.036 * g), (*(at + way * long * 0.35 + to * 0.6), 0.050 * g), (*(at + way * long * 0.7 + to), 0.034 * g), (*(at + way * long + to * 1.25), 0.003)], LIGHT, 0.004, n=9)
        return s

    def shine(self, spot: pk.Spot, end, way) -> None:
        t = np.clip((spot.p - end) @ way / (1.1 * self.fins), 0.0, 1.0)
        spot.lay("#e8fbff", pk.step(0.30, 0.0, t), 0.4, "#9adfff")
        spot.lay(self.colours[2], 0.8 * pk.step(0.35, 0.95, t), 0.4, self.colours[2])

    # ---- skeleton
    def bones(self) -> list:
        def m(p) -> tuple:
            return tuple(float(v) * self.scale for v in p)
        mid = [np.array((0, *self.at(y)[:2])) for y in self.cuts]
        end, g = self.line[-1][:3], self.fins
        way = np.array((0.0, *self.tail)) / np.linalg.norm(self.tail)
        y0, z0, r0 = self.at(self.fin_at)
        heart = np.array((0, *self.at((self.cuts[0] + self.cuts[1]) / 2)[:2]))
        out = [("root", (0, 0, 0), (0, 0.25, 0), None), ("body", m(heart), m(heart + (0, 0, r0 * 0.8)), "root"), ("head", m(mid[0]), m((0, *self.line[0][1:3])), "body"),
               ("jaw", m((0, *self.hinge)), m((0, self.jaw[0][0], self.jaw[0][1])), "head"), ("tail.1", m(mid[1]), m(mid[2]), "body"), ("tail.2", m(mid[2]), m(mid[3]), "tail.1"),
               ("tail.3", m(mid[3]), m(end + way * 0.4 * g), "tail.2")]
        if self.streams:
            out += [("comet", m(end), m(end + way * 0.55 * g), "tail.3"), ("comet.2", m(end + way * 0.55 * g), m(end + way * 1.1 * g), "comet")]
        for s, side in ((1, "L"), (-1, "R")):
            b = np.array((s * r0 * 0.70, y0, z0 - r0 * 0.42))
            out.append((f"fin.{side}", m(b), m(b + np.array((s * 0.7, 0.3, -0.42)) * g), "body"))
        return out + [(name, m(a), m(b), parent) for name, a, b, parent in getattr(self, "more_bones", [])]


def fin(base, tip, wide, half: float, thin: float, sweep: float) -> tuple:
    """A fin: a thin leaf from `base` to `tip`, broad where it grows, curving back along `wide` (`sweep` at its point)."""
    a, b, w = np.array(base, float), np.array(tip, float), np.array(wide, float)
    up = b - a - w / np.linalg.norm(w) * 0.0
    long = np.linalg.norm(up)
    up /= long
    w = w - up * (w @ up)
    w /= np.linalg.norm(w)
    n = np.cross(up, w)

    def far(p: np.ndarray) -> np.ndarray:
        q = p - a
        z = q @ up
        t = np.clip(z / long, 0.0, 1.0)
        s = np.maximum((1.0 - t ** 1.7) ** 0.75, 0.05)
        side = q @ w - sweep * (t * t - 0.55 * t)  # bows forward, then sweeps back
        r = np.stack([side / (half * s), q @ n / (thin * np.maximum(1.0 - 0.8 * t, 0.12))], 1)
        g = np.stack([r[:, 0] / (half * s), r[:, 1] / (thin * np.maximum(1.0 - 0.8 * t, 0.12))], 1)
        d = np.linalg.norm(r, axis=1)
        flat = d * (d - 1.0) / np.maximum(np.linalg.norm(g, axis=1), 1e-6)
        return np.hypot(np.maximum(flat, 0.0), np.maximum(np.abs(z - long * 0.5) - long * 0.5, 0.0)) + np.minimum(flat, 0.0)
    return far, np.minimum(a, b) - half - sweep, np.maximum(a, b) + half + sweep


# ---- moves -------------------------------------------------------------------------------------
IDLE_FRAMES, HIT_FRAMES = 120, 30


def wave(rot: dict, turn: float, much: float, step: float = 0.9) -> None:
    """A swimmer's wave running down its body, more of it the further back (degrees, about the upright)."""
    for i, (bone, share) in enumerate((("tail.1", 0.55), ("tail.2", 0.85), ("tail.3", 1.15), ("comet", 1.0), ("comet.2", 1.3))):
        x, y, z = rot.get(bone, (0, 0, 0))
        rot[bone] = (x, y, z + much * share * math.sin(turn - step * (i + 1)))


def idle_pose(one: Shark):
    def at(t: float) -> tuple:
        w = 2 * math.pi * t
        b = 0.5 - 0.5 * math.cos(2 * w)
        rot = {"body": (1.5 * math.sin(w), 2.0 * math.sin(w), 1.5 * math.sin(w)), "head": (-1.2 * math.sin(w), -1.0 * math.sin(w), 3.0 * math.sin(w)), "jaw": (-4.0 * b * one.open, 0, 0),
               "fin.L": (0, 9 * math.sin(w - 0.4) + 3, 4 * math.sin(w)), "fin.R": (0, -9 * math.sin(w - 0.4) - 3, 4 * math.sin(w))}
        wave(rot, w, 7.0)
        return one.more(rot, t, 1.0), {"body": (0, 0, 0.030 * math.sin(w))}, {}
    return at


ATTACK_KEYS = [  # (share of the way, turns, body's place in metres for a shark 1 m long, jaw)
    (0.00, {}, (0, 0, 0)),
    (0.12, {"body": (5, 0, 0), "head": (4, 0, 0), "jaw": (-4, 0, 0)}, (0, 0.02, -0.02)),
    (0.32, {"body": (-14, 0, 0), "head": (-16, 0, 0), "jaw": (24, 0, 0), "tail.1": (9, 0, 0), "tail.2": (8, 0, 0), "fin.L": (0, -26, 0), "fin.R": (0, 26, 0)}, (0, 0.13, 0.07)),
    (0.41, {"body": (-15, 0, 0), "head": (-18, 0, 0), "jaw": (28, 0, 0), "tail.1": (10, 0, 0), "tail.2": (9, 0, 0), "fin.L": (0, -30, 0), "fin.R": (0, 30, 0)}, (0, 0.15, 0.08)),
    (0.50, {"body": (6, 0, 0), "head": (5, 0, 0), "jaw": (26, 0, 0), "tail.1": (-6, 0, 0), "tail.2": (-6, 0, 0), "fin.L": (0, 22, 14), "fin.R": (0, -22, -14)}, (0, -0.24, 0.0)),
    (0.56, {"body": (8, 0, 0), "head": (8, 0, 0), "jaw": (-10, 0, 0), "tail.1": (-7, 0, 0), "tail.2": (-8, 0, 0), "fin.L": (0, 24, 16), "fin.R": (0, -24, -16)}, (0, -0.28, -0.01)),
    (0.74, {"body": (1, 0, 0), "head": (1, 0, 0), "jaw": (-6, 0, 0), "tail.1": (2, 0, 0), "fin.L": (0, 4, 3), "fin.R": (0, -4, -3)}, (0, -0.07, -0.01)),
    (0.89, {"body": (-1.5, 0, 0), "head": (-1, 0, 0), "jaw": (1, 0, 0)}, (0, 0.005, 0.005)),
    (1.00, {}, (0, 0, 0)),
]
HIT_KEYS = [
    (0.00, {}, (0, 0, 0)),
    (0.13, {"body": (-12, 9, 6), "head": (-9, 6, 10), "jaw": (10, 0, 0), "tail.1": (-4, 0, -12), "tail.2": (-4, 0, -12), "fin.L": (0, -20, 0), "fin.R": (0, 14, 0)}, (0, 0.14, 0.04)),
    (0.34, {"body": (5, -7, -4), "head": (7, -5, -7), "jaw": (-4, 0, 0), "tail.1": (3, 0, 8), "tail.2": (3, 0, 10), "fin.L": (0, 9, 0), "fin.R": (0, -12, 0)}, (0, 0.08, -0.02)),
    (0.58, {"body": (-2, 4, 2), "head": (-1, 2, 3), "tail.1": (0, 0, -4), "tail.2": (0, 0, -5)}, (0, 0.02, 0.01)),
    (0.80, {"body": (0.5, -1, 0), "head": (0, -1, -1), "tail.2": (0, 0, 1.5)}, (0, 0, 0)),
    (1.00, {}, (0, 0, 0)),
]


def struck(one: Shark, keys: list, frames: int, sweep: float):
    """A move by its key poses, its jaw opening as far as the shark's own does and a beat of the tail going down its body meanwhile."""
    size = one.reach
    laid = [(share * frames, {b: (tuple(v * one.open for v in r) if b == "jaw" else r) for b, r in rot.items()}, {"body": tuple(v * size for v in at)}) for share, rot, at in keys]

    def at(t: float) -> tuple:
        rot, loc, scale = k.keyed(laid, t * frames)
        quiet = math.sin(math.pi * t) ** 2
        wave(rot, 4 * math.pi * t, sweep * quiet)
        return one.more(rot, t, quiet), loc, scale
    return at


def walk_pose(one: Shark):
    def at(t: float) -> tuple:
        w = 2 * math.pi * t
        rot = {"body": (4 + 1.5 * math.cos(2 * w), 4.0 * math.sin(w), 4.0 * math.cos(w)), "head": (-3 - 1.0 * math.cos(2 * w), -2.0 * math.sin(w), -7.0 * math.cos(w - 0.3)), "jaw": (-3 * one.open, 0, 0),
               "fin.L": (0, 6 + 11 * math.sin(w), 6), "fin.R": (0, -6 + 11 * math.sin(w), -6)}
        wave(rot, w + 1.57, 17.0, 0.95)
        return one.more(rot, t, 1.0), {"body": (0.02 * math.sin(w), 0, 0.022 * math.cos(2 * w - 0.5))}, {}
    return at


# ---- all of it ---------------------------------------------------------------------------------
def build(name: str, one: Shark, stuffs: dict, palette: dict, attack: int, walk: int) -> None:
    a, titan_id = k.args(), name.lower()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(palette)
    lift = one.floats / one.scale - one.low
    raise_(one, lift)
    all_ = one.go()
    body, own = pk.build(name, all_, one.scale, angle=50.0)
    bvh, drawn = pk.on(own["Body"]), []
    at, way, size, slant, bulge, white, share = one.eye
    for s in (1, -1):
        from_, to = Vector((s * at[0], at[1], at[2])) * one.scale, Vector((s * way[0], way[1], way[2]))
        eye = k.cartoon_eye(bvh, from_, to, mats, s, size=(size[0] * one.scale, size[1] * one.scale), lid_width=0.005, slant=slant, white=white, iris_share=share, look=(-0.10, 0.0), segs=30, bulge=bulge)
        for ob in eye:
            f.light_flat(ob, k.surface(bvh, from_, to)[1])
        drawn += eye
    print("triangles: skin", len(body.data.polygons), "eyes", sum(len(p.vertices) - 2 for o in drawn for p in o.data.polygons))
    pk.bake(body, titan_id, pk.Paint(body, all_, stuffs, one.scale, a.texture_size), a)
    rig = k.build_rig(name, one.bones())
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    k.attach_parts(body, {"head": drawn})
    k.build_clips(rig, idle_pose(one), k.sampled(struck(one, ATTACK_KEYS, attack, 5.0), attack), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(struck(one, HIT_KEYS, HIT_FRAMES, 4.0), HIT_FRAMES), "walk": k.sampled(walk_pose(one), walk, loop=True)})
    k.finish(titan_id, a, body, rig, drawn)


def raise_(one: Shark, by: float) -> None:
    """The whole of it, that much higher: it is drawn round its own middle and hangs in the air."""
    up = np.array((0.0, 0.0, by))
    one.spine = [(y, z + by, r) for y, z, r in one.spine]
    one.line = one.line + (0, 0, by, 0)
    one.jaw = [(y, z + by, r) for y, z, r in one.jaw]
    one.mouth, one.hinge = (one.mouth[0], one.mouth[1] + by, *one.mouth[2:]), (one.hinge[0], one.hinge[1] + by)
    for name in ("brow", "dome", "tongue"):
        ball = getattr(one, name)
        if ball:
            setattr(one, name, (tuple(np.array(ball[0]) + up), *ball[1:]))
    one.eye = (tuple(np.array(one.eye[0]) + up), *one.eye[1:])
    one.raised(by)


def palette(iris: tuple, pupil: tuple = (0.010, 0.008, 0.030)) -> dict:
    return {"M_Iris": (iris, 0.5, 0.0, 0.0), "M_Pupil": (pupil, 0.5, 0.0, 0.0), "M_Glint": ((1.0, 0.97, 1.0), 0.3, 0.0, 0.0), "M_Dark": ((0.010, 0.006, 0.045), 0.8, 0.0, 0.0)}


def stuffs(deep: str, top: str, under: str) -> dict:
    return {NIGHT: pk.Stuff(deep, top, under, rough=0.30, worn=0.10), FIN: pk.Stuff(deep, top, under, rough=0.32, worn=0.10), MOUTH: pk.Stuff("#c8447e", "#e0608e", "#5a1040", rough=0.35, worn=0.06),
            TONGUE: pk.Stuff("#f06a9c", "#ff94b8", "#b03c70", rough=0.35, worn=0.05), TOOTH: pk.Stuff("#f0ecff", "#ffffff", "#b8aedc", rough=0.2, worn=0.03),
            BROW: pk.Stuff("#16155c", "#3a38a0", "#0a0830", rough=0.35, worn=0.05), LIGHT: pk.Stuff("#7fdcff", "#a8ecff", "#4fc0f0", rough=0.4, glow="#38b4f0", worn=0.03),
            ICE: pk.Stuff("#e0a4e8", "#f8d0ff", "#a070c8", rough=0.4, glow="#3a1c48", worn=0.05), ROCK: pk.Stuff("#a094cc", "#d8ccf4", "#5c5088", rough=0.8, worn=0.15)}


Shark.more = lambda self, rot, t, much: rot
Shark.raised = lambda self, by: None
