"""The clothing shop's inside, as assets/clothes/shop-room.glb: a cosy boutique in a travelling wagon that is bigger inside. A round
stand for the hero, a tall mirror in a carved frame, eight hat stands, a cutting table, a bench of folded clothes, warm lanterns.

Run from the repo root (bpy as a package, or headless Blender):
  python3 scripts/clothes/blender/build_shop_room.py [--out assets/clothes/shop-room.glb] [--draft]
--draft paints with few rays: quick, to look at the shapes only.

Metres, the game's axes (x right, y up, the camera looks towards -z). Every part is painted by corner, with its soft shade and the
lamps' warm pools in the paint (shop_kit.py); materials Paint, Metal, GlowLamp, GlowSky are the ones FusionLab.painted() puts on.
Meshes: Room, Ceiling (let it cast no shadow, or the sun stays outside), Goods, MirrorFrame. Empty nodes, their +z the way they look:
Mirror (the middle of its glass, 1.0 by 1.85), Hat1..Hat8 (the middle of each stand's round head).
"""
import argparse
import math
import os
import sys

import bpy  # first: as a package it brings bmesh
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shop_kit  # noqa: E402
from shop_kit import C, FACE_Z, Kit, empty, mix, move, times  # noqa: E402

HONEY, OAK, WALNUT, DARK = C("c4965a"), C("a47645"), C("7e5637"), C("4a3024")
BOARDS = (C("a87e55"), C("9f744b"), C("b18960"), C("976d48"))
CREAM, PAPER, PAPER2, SPRIG = C("f3e7cd"), C("eadcbc"), C("e0cda4"), C("8fae96")
TEAL, DEEP_TEAL, NIGHT_TEAL, PALE_TEAL = C("3c97a0"), C("2a7482"), C("1f5866"), C("98c9c6")
CORAL, DEEP_CORAL, BLUSH = C("dd6a55"), C("b44d42"), C("e8ab99")
GOLD, OLD_GOLD = C("e8bb5c"), C("b5873d")
SAGE, MUSTARD, DUSK, LILAC, ROSE, SAND, LINEN = C("9dbb8b"), C("dfae4c"), C("7f9fc4"), C("b3a0cb"), C("e2a19c"), C("d9bd8f"), C("efe6d2")
INK, LAMP, LAMP_DEEP = C("33303f"), C("fff3c4"), C("ffb546")

BACK, LEFT, RIGHT, FRONT, WALL_FRONT = -2.7, -3.9, 4.3, 5.4, 1.6
MIDDLE, HALF, EAVES, RISE = (LEFT + RIGHT) / 2, (RIGHT - LEFT) / 2, 2.95, 0.85
DADO = 0.96
MIRROR, MIRROR_TURN = (-1.5, 1.08, -0.97), math.atan2(0.646, 0.763)
GLASS = (0.5, 0.925)
SHELF_TOP, HIGH_TOP, COUNTER_TOP, BENCH_TOP = 2.23, 2.41, 0.92, 0.42
HEAD = 0.135
WINDOW = (0.98, 1.99, 0.41)                       # x, y, the glass's radius
# Where each stand is: x, the board it stands on, z, how high the head's middle is over that, turned to
HATS = ((-2.63, HIGH_TOP, -2.385, 0.25, 0.30), (-1.99, HIGH_TOP, -2.385, 0.25, 0.22), (-1.35, HIGH_TOP, -2.385, 0.25, 0.16), (-0.66, SHELF_TOP, -2.385, 0.38, 0.10),
        (0.0, SHELF_TOP, -2.385, 0.30, 0.04), (0.47, COUNTER_TOP, -2.31, 0.30, 0.02), (1.09, COUNTER_TOP, -2.31, 0.35, -0.06), (1.04, BENCH_TOP, -1.22, 0.29, -0.08))


def eaves(x: float) -> float:
    """How high the bowed ceiling is over x."""
    u = (x - MIDDLE) / HALF
    return EAVES + RISE * math.sqrt(max(0.0, 1.0 - u * u))


# --- the shell --------------------------------------------------------------------------------------------------------------


def floor(k: Kit) -> None:
    rng = k.rng
    wide = 0.186
    for i in range(int((RIGHT - LEFT) / wide) + 1):
        x0 = LEFT + i * wide
        x1 = min(x0 + wide, RIGHT)
        z = BACK - rng.uniform(0.0, 1.2)
        while z < FRONT:
            long = rng.uniform(1.0, 2.1)
            a, b = max(z, BACK), min(z + long, FRONT)
            z += long
            if b - a < 0.08:
                continue
            tone = mix(rng.choice(BOARDS), rng.choice(BOARDS), rng.random())
            step = 0.36 if a < 1.5 else 1.3
            n = max(1, round((b - a) / step))
            gap, soft, sink = 0.003, 0.010, 0.007
            across = [(x0 + gap, -sink), (x0 + soft, 0.0), (x1 - soft, 0.0), (x1 - gap, -sink)]

            def top(u: float, v: float, a=a, b=b, across=across) -> Vector:
                p, y = across[min(3, round(u * 3))]
                end = v < 1e-6 or v > 1 - 1e-6
                return Vector((p, y - (0.004 if end else 0.0), a + 0.003 + (b - a - 0.006) * v))
            k.grid(lambda u, v, t=top: t(1 - u, v), 3, n, lambda c, f, t=tone: times(t, 1.0 if f.y > -0.003 else 0.62), grain="z", vary=1.3)
            if a < 1.2:                                                  # long brush strokes along the board, and its nails
                for _ in range(rng.choice((0, 1, 1, 2))):
                    s = rng.uniform(0.25, 0.8)
                    za = rng.uniform(a + 0.03, max(a + 0.04, b - s - 0.03))
                    zb = min(za + s, b - 0.03)
                    x, w = rng.uniform(x0 + 0.035, x1 - 0.035), rng.uniform(0.003, 0.008)
                    ink = times(tone, rng.choice((0.72, 0.78, 1.18)))
                    k.flat([(x - 0.002, za), (x + w, za + s * 0.3), (x + w * 0.6, (za + zb) / 2 + 0.05), (x, zb), (x - w, (za + zb) / 2)], 0.0012, ink)
                for zz in (a + 0.05, b - 0.05):
                    k.flat([((x0 + x1) / 2 + 0.007 * math.cos(t), zz + 0.007 * math.sin(t)) for t in (0, 1.57, 3.14, 4.71)], 0.0014, times(tone, 0.45))
    k.box((RIGHT - LEFT, 0.02, FRONT - BACK), (MIDDLE, -0.03, (FRONT + BACK) / 2), DARK, 0.0, vary=0)


def paper(k: Kit, wide: float, top, m: Matrix, cols: int, rows: int, skip=None, sprigs: float = 1e9) -> None:
    """Striped paper with sprigs, on a wall `wide` long that looks along +z from x = 0; top(x): how high it goes."""
    low = DADO - 0.03
    k.grid(lambda u, v: Vector((u * wide, low + (top(u * wide) - low) * v, 0.0)), cols, rows,
           lambda c, f: mix(PAPER2 if int(f.x / wide * cols) % 2 else PAPER, times(PAPER2, 0.80), (f.y - 2.1) * 0.55), m, vary=0.7, form=0.4)
    step, j = 0.37, 0
    y = low + 0.26
    while y < min(sprigs, 3.6):
        x = 0.17 + (step / 2 if j % 2 else 0.0)
        while x < wide - 0.1:
            if y < top(x) - 0.2 and not (skip and skip(x, y)):
                sprig(k, m @ Matrix.Translation((x, y, 0.004)), 0.8 + 0.25 * k.rng.random(), j)
            x += step
        y += 0.33
        j += 1


def leaf(length: float, wide: float, turn: float, at: tuple = (0.0, 0.0)) -> list:
    pts = [(0, 0), (0.35 * length, wide), (0.75 * length, wide * 0.7), (length, 0), (0.75 * length, -wide * 0.7), (0.35 * length, -wide)]
    c, s = math.cos(turn), math.sin(turn)
    return [(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in pts]


def face(k: Kit, pts: list, colour, m: Matrix, mat: str = "Paint") -> None:
    """A flat painted shape (x, y) that looks along +z."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, 0.0)) for x, y in pts])
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    k.add(bm, colour, mat, m, turn_out=False, form=0.0)


def sprig(k: Kit, m: Matrix, size: float, kind: int) -> None:
    lean = k.rng.uniform(-0.25, 0.25)
    m = m @ Matrix.Rotation(lean, 4, "Z") @ Matrix.Scale(size, 4)
    for turn, long in ((math.pi / 2, 0.075), (math.pi * 0.5 + 0.95, 0.055), (math.pi * 0.5 - 0.95, 0.055)):
        face(k, leaf(long, 0.013, turn, (0.0, -0.02)), mix(PAPER2, SPRIG, 0.62), m)
    face(k, [(0.012 * math.cos(math.tau * i / 6), 0.066 + 0.012 * math.sin(math.tau * i / 6)) for i in range(6)], mix(PAPER2, CORAL, 0.6), m @ Matrix.Translation((0, 0, 0.001)))


def dado(k: Kit, wide: float, m: Matrix, step: float, skip=None) -> None:
    """Upright honey boards under the paper, a foot board and a rail."""
    n = round(wide / step)
    for i in range(n):
        x = (i + 0.5) * wide / n
        if skip and skip(x):
            continue
        tone = mix(OAK, HONEY, 0.05 + 0.45 * k.rng.random())
        w = wide / n
        prof = ((-0.5 * w + 0.002, 0.0), (-0.5 * w + 0.012, 0.012), (0.5 * w - 0.012, 0.012), (0.5 * w - 0.002, 0.0))
        k.grid(lambda u, v, x=x, prof=prof: Vector((x + prof[round(u * 3)][0], 0.05 + 0.9 * v, prof[round(u * 3)][1])), 3, 3, tone, m, grain="y")
    k.box((wide, 0.17, 0.035), (wide / 2, 0.085, 0.028), WALNUT, 0.012, m, (max(2, int(wide / 0.5)), 1, 1), grain="x", skip="-z -y")
    k.box((wide, 0.065, 0.055), (wide / 2, DADO, 0.022), HONEY, 0.018, m, (max(2, int(wide / 0.4)), 1, 1), grain="x", skip="-z")
    k.box((wide, 0.022, 0.034), (wide / 2, DADO - 0.05, 0.016), OAK, 0.009, m, (max(2, int(wide / 0.7)), 1, 1), grain="x", skip="-z +y")


def walls(k: Kit) -> None:
    back = Matrix.Translation((LEFT, 0, BACK))
    wx, wy, wr = WINDOW

    def hidden(x: float, y: float) -> bool:                            # behind the curtain, the window, the shelf
        x += LEFT
        return -1.05 < x < 0.34 or math.hypot(x - wx, y - wy) < wr + 0.19 or (x < 0.45 and y < 2.62) or (x < 2.9 and y < 1.1) or x < -3.2
    paper(k, RIGHT - LEFT, lambda x: eaves(x + LEFT) + 0.03, back, 48, 13, hidden)
    dado(k, RIGHT - LEFT, back, 0.16, lambda x: -2.8 < x + LEFT < 2.9)
    right = Matrix.Translation((RIGHT, 0, BACK)) @ Matrix.Rotation(-math.pi / 2, 4, "Y")
    paper(k, FRONT - BACK, lambda x: EAVES + 0.03, right, 24, 6, lambda x, y: 3.4 < x < 6.0 and y < 2.4 or x > 6.4 or x < 2.6, 2.5)
    dado(k, FRONT - BACK, right, 0.27)
    left = Matrix.Translation((LEFT, 0, WALL_FRONT)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    paper(k, WALL_FRONT - BACK, lambda x: EAVES + 0.03, left, 10, 6, sprigs=0)
    dado(k, WALL_FRONT - BACK, left, 0.43)


def ceiling(k: Kit) -> None:
    """The wagon's bowed roof: painted boards, wooden ribs that come down as posts, a cloth slung between them."""
    n = 26
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        tone = mix(CREAM, PAPER2, 0.2 + 0.5 * k.rng.random()) if i % 2 else mix(PALE_TEAL, CREAM, 0.35)
        def board(u: float, v: float, a0=a0, a1=a1) -> Vector:
            a = a1 + (a0 - a1) * (0.03 + 0.94 * u)
            return Vector((MIDDLE + HALF * math.cos(a), EAVES + RISE * math.sin(a), BACK + (WALL_FRONT - BACK) * v))
        k.grid(board, 2, 7, tone, grain="z", vary=0.8)
    def under(u: float, v: float) -> Vector:
        a = math.pi * (1 - u)
        return Vector((MIDDLE + (HALF + 0.03) * math.cos(a), EAVES + (RISE + 0.03) * math.sin(a), BACK + (WALL_FRONT - BACK) * v))
    k.grid(under, 26, 1, DARK, vary=0)
    n = 20
    for z in (-2.61, -1.6, -0.55, 0.5, 1.52):
        pts = [Vector((MIDDLE + (HALF - 0.07) * math.cos(math.pi * i / n), EAVES + (RISE - 0.07) * math.sin(math.pi * i / n), z)) for i in range(n + 1)]
        bm = bmesh.new()
        lit = bm.verts.layers.float.new("lit")
        rings = []
        for i, p in enumerate(pts):
            out = Vector((math.cos(math.pi * i / n) / HALF, math.sin(math.pi * i / n) / RISE, 0)).normalized()
            ring = []
            for dx, dy, e in ((0.075, -0.09, 0), (0.075, 0.03, 0), (0.055, 0.055, 1), (-0.055, 0.055, 1), (-0.075, 0.03, 0), (-0.075, -0.09, 0)):
                v = bm.verts.new(p - out * dy + Vector((0, 0, dx)))
                v[lit] = e
                ring.append(v)
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for j in range(5):
                bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
        k.add(bm, HONEY, grain="x", vary=0.7)
        for x in (LEFT + 0.07, RIGHT - 0.07) if z < -1 or z > 1 else (RIGHT - 0.07,):
            k.box((0.15, EAVES, 0.15), (x, EAVES / 2, z), HONEY, 0.03, cuts=(1, 5 if x > 0 else 1, 1), grain="y", skip="-z -y +x" if x > 0 else "-z -y -x")
            k.box((0.21, 0.12, 0.21), (x, EAVES - 0.10, z), OAK, 0.03, grain="x", skip="-z")
    for z0, z1, c in ((-1.53, -0.62, CORAL),):      # striped cloths under the roof, hung from rib to rib
        def cloth(u: float, v: float, z0=z0, z1=z1) -> Vector:
            a = math.pi * (0.10 + 0.80 * u)
            sag = 0.10 + 0.24 * math.sin(math.pi * v) * (0.75 + 0.25 * math.cos(u * math.tau * 3))
            return Vector((MIDDLE + (HALF - 0.06 - sag) * math.cos(a), EAVES + (RISE - sag) * math.sin(a), z0 + (z1 - z0) * v))
        k.grid(lambda u, v, f=cloth: f(1 - u, 1 - v), 36, 5, lambda p, f, c=c: mix(c, CREAM, 0.25) if int((math.atan2((f.y - EAVES) / RISE, (f.x - MIDDLE) / HALF) / math.pi - 0.1) / 0.8 * 18) % 2 else CREAM, vary=0.7)


def window(k: Kit) -> None:
    """A round window like a wagon's wheel, a painted sky behind its spokes."""
    x, y, r = WINDOW
    m = move(x, y, BACK) @ FACE_Z
    k.lathe([(r + 0.13, 0.0), (r + 0.135, 0.05), (r + 0.115, 0.085), (r + 0.075, 0.10), (r + 0.05, 0.085), (r + 0.035, 0.09), (r + 0.01, 0.075), (r - 0.012, 0.05), (r - 0.016, 0.02)],
            lambda p, f: HONEY if f.y > 0.03 and math.hypot(f.x, f.z) > r + 0.045 else OAK, m, 40, lit=(3,))
    top, low = C("4f9fdc"), C("f6e3bd")

    def sky(p: Vector, f: Vector) -> tuple:
        t = 0.5 - p.z / r / 2                                           # the lathe's z looks down once it is turned
        return mix(low, mix(C("a9dbe8"), top, (t - 0.45) * 1.9), t * 2.0)
    k.lathe([(r * (1 - i / 7), 0.012) for i in range(8)], sky, m, 28, "GlowSky")
    front = move(x, y, BACK)
    clouds = ((-0.21, -0.02, 0.085), (-0.12, 0.03, 0.105), (-0.01, 0.0, 0.085), (0.07, -0.025, 0.06), (0.17, 0.19, 0.055), (0.24, 0.21, 0.065), (0.31, 0.18, 0.045))
    for i, (cx, cy, cr) in enumerate(clouds):
        flat = -0.35 * cr
        pts = [(cx + cr * math.cos(math.tau * j / 16), max(cy + cr * math.sin(math.tau * j / 16), cy + flat)) for j in range(16)]
        face(k, pts, lambda p, f, a=cy, b=cr: mix(C("cfe0ea"), C("fffaf0"), 0.35 + 0.65 * (p.y - a) / b), front @ Matrix.Translation((0, 0, 0.015 + 0.0012 * i)), "GlowSky")
    hills = [(-0.41 + 0.82 * i / 16, -0.235 + 0.035 * math.sin(i * 0.8) + 0.02 * math.sin(i * 1.9 + 1)) for i in range(17)]
    hills = [p for p in hills if math.hypot(*p) < r] + [(r * 0.999 * math.cos(a), r * 0.999 * math.sin(a)) for a in [-0.62 - (math.pi - 1.24) * i / 14 for i in range(15)]]
    face(k, hills, lambda p, f: mix(C("5f9a72"), C("a9cb8d"), (p.y + 0.36) / 0.17), front @ Matrix.Translation((0, 0, 0.026)), "GlowSky")
    hub = 0.055
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        d = Vector((math.cos(a), math.sin(a), 0))
        path = [d * t + Vector((0, 0, 0.055)) for t in (hub * 0.6, 0.10, 0.16, 0.24, 0.33, r + 0.01)]
        k.tube(path, [0.015, 0.016, 0.024, 0.022, 0.017, 0.019], HONEY, 7, front, caps=False)
    k.lathe([(0.0, 0.02), (hub, 0.02), (hub + 0.006, 0.05), (hub - 0.006, 0.083), (0.03, 0.09), (0.028, 0.102), (0.0, 0.108)], lambda p, f: GOLD if f.y > 0.088 else HONEY, m, 18, lit=(3,))


def bunting(k: Kit, a: Vector, b: Vector, sag: float, n: int, tall: float, colours: tuple) -> None:
    """A string of cloth flags from a to b."""
    def line(t: float) -> Vector:
        p = a.lerp(b, t)
        return p + Vector((0, -sag * 4 * t * (1 - t), 0))
    k.tube([line(i / 24) for i in range(25)], 0.006, CREAM, 5)
    for i in range(n):
        t0, t1 = (i + 0.10) / n, (i + 0.90) / n
        p, q = line(t0), line(t1)
        mid = (p + q) / 2
        lean = k.rng.uniform(-0.03, 0.05)
        c = colours[i % len(colours)]
        def flag(u: float, v: float, p=p, q=q, mid=mid, lean=lean) -> Vector:
            top = p.lerp(q, u)
            tip = mid + Vector((0, -tall, lean))
            s = top.lerp(tip, v * (0.97 if v < 1 else 1.0))
            return s + Vector((0, 0, 0.018 * math.sin(math.pi * u) * math.sin(math.pi * v * 0.9)))
        k.grid(lambda u, v, f=flag: f(1 - u, v), 3, 4, lambda r, f, c=c, y=mid.y: mix(CREAM, c, 1.0) if y - f.y > tall * 0.14 else mix(c, CREAM, 0.75), vary=0.8)


# --- the hero's stand, the mirror -------------------------------------------------------------------------------------------


def podium(k: Kit) -> None:
    def top(p: Vector, f: Vector) -> tuple:
        r = math.hypot(f.x, f.z)
        if f.y < 0.150 or r > 0.66:
            return HONEY if f.y > 0.05 and r > 0.74 or r > 0.66 and f.y > 0.13 else (OAK if f.y > 0.05 else WALNUT)
        return TEAL if r > 0.60 else mix(LINEN, SAND, 0.05) if r > 0.565 else mix(LINEN, SAND, 0.45) if r > 0.2 else mix(LINEN, SAND, 0.38)
    k.lathe([(0.0, 0.0), (0.80, 0.0), (0.815, 0.012), (0.815, 0.035), (0.795, 0.05), (0.73, 0.055), (0.722, 0.07), (0.722, 0.112), (0.735, 0.118), (0.75, 0.128), (0.75, 0.146), (0.735, 0.158),
             (0.715, 0.160), (0.672, 0.160), (0.668, 0.1585), (0.662, 0.160), (0.602, 0.160), (0.598, 0.160), (0.567, 0.160), (0.563, 0.160), (0.42, 0.160), (0.2, 0.160), (0.0, 0.160)], top, seg=40, lit=(3, 11), vary=1.2)
    for i in range(24):
        a = math.tau * i / 24
        k.lathe([(0.0, -0.002), (0.017, 0.0), (0.014, 0.008), (0.0, 0.012)], GOLD, move(0.722 * math.sin(a), 0.090, 0.722 * math.cos(a), a) @ FACE_Z, 6, "Metal")
    spark = [(math.sin(math.tau * i / 16) * (0.17 if i % 4 == 0 else 0.10 if i % 2 == 0 else 0.055), math.cos(math.tau * i / 16) * (0.17 if i % 4 == 0 else 0.10 if i % 2 == 0 else 0.055)) for i in range(16)]
    k.flat([(x * 1.35, z * 1.35) for x, z in spark], 0.1612, mix(SAND, GOLD, 0.6))


def rug(k: Kit) -> None:
    """Woven in rings, its edge in scallops; quiet, so the eye goes up to the hero."""
    m = move(0.12, 0.004, 0.10)
    field, dark = C("7d9f9b"), C("6a8d8b")
    ring = ((1.66, C("b9705f")), (1.53, mix(CREAM, SAND, 0.3)), (1.49, field), (1.44, dark), (1.42, field), (1.12, dark), (1.10, field), (1.05, OLD_GOLD), (1.015, SAND), (0.6, SAND))
    prof = [(1.67, 0.0), (1.67, 0.010), (1.65, 0.017)] + [(r, 0.018) for r, _ in ring[1:]]

    def paint(p: Vector, f: Vector) -> tuple:
        d = math.hypot(f.x, f.z)
        for (hi, c), (lo, _) in zip(ring, ring[1:]):
            if d > lo - 0.004:
                return c
        return SAND

    def scallop(p: Vector) -> Vector:
        d = math.hypot(p.x, p.z)
        g = 1.0 + (0.016 * abs(math.sin(12 * math.atan2(p.z, p.x))) - 0.012 if d > 1.6 else 0.0)
        return Vector((p.x * g, p.y, p.z * g))
    k.lathe(prof, paint, m, 96, vary=1.3, shape=scallop)
    pale, soft = mix(field, CREAM, 0.62), C("c98a78")
    for i in range(20):                                                 # a wreath of leaves and buds in the grey-green ring
        q = m @ Matrix.Rotation(math.tau * i / 20, 4, "Y")
        for turn in (0.0, 0.85, -0.85):
            k.flat([(z, x + 1.215) for x, z in leaf(0.125 if turn == 0 else 0.10, 0.021, turn)], 0.0195, pale, q)
        k.flat([(0.022 * math.cos(t), 1.185 + 0.022 * math.sin(t)) for t in [math.tau * j / 7 for j in range(7)]], 0.0195, CREAM, q)
        k.flat([(0.028 * math.cos(t), 1.27 + 0.028 * math.sin(t)) for t in [math.tau * j / 7 for j in range(7)]], 0.0195, soft, q @ Matrix.Rotation(math.pi / 20, 4, "Y"))
        k.flat([(0.030 * math.cos(t), 1.592 + 0.022 * math.sin(t)) for t in [math.tau * j / 7 for j in range(7)]], 0.0195, mix(BLUSH, CREAM, 0.5), q)


def outline(d: float, r: float = 0.07, arc: int = 5, cuts: tuple = (4, 7)) -> list:
    """Round the glass, `d` outside its edge: (x, y), against the clock seen from the front."""
    hw, hh, rr = GLASS[0] + d, GLASS[1] + d, max(r + d, 0.004)
    out = []
    corners = ((hw - rr, hh - rr, 0.0), (-hw + rr, hh - rr, 0.25), (-hw + rr, -hh + rr, 0.5), (hw - rr, -hh + rr, 0.75))
    for c, (x, y, t) in enumerate(corners):
        for i in range(arc + 1):
            a = math.tau * (t + 0.25 * i / arc)
            out.append((x + rr * math.cos(a), y + rr * math.sin(a)))
        nx, ny, nt = corners[(c + 1) % 4]
        a = math.tau * nt
        p, q = out[-1], (nx + rr * math.cos(a), ny + rr * math.sin(a))
        n = cuts[c % 2]
        out += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(1, n)]
    return out


def mirror(k: Kit) -> None:
    m = move(*MIRROR, MIRROR_TURN)
    prof = ((-0.012, -0.024), (-0.012, 0.006), (-0.004, 0.012), (0.008, 0.008), (0.018, 0.016), (0.034, 0.042), (0.060, 0.050), (0.084, 0.040), (0.098, 0.014), (0.100, -0.020), (0.092, -0.045))
    bm = bmesh.new()
    lit = bm.verts.layers.float.new("lit")
    rings = []
    for j, (d, z) in enumerate(prof):
        ring = [bm.verts.new((x, y, z)) for x, y in outline(d)]
        for v in ring:
            v[lit] = 1.0 if j == 6 else 0.5 if j == 2 else 0.0
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            q = (i + 1) % len(a)
            bm.faces.new((a[i], b[i], b[q], a[q]))
    k.add(bm, lambda p, f: GOLD if 0.0 < f.z < 0.011 and abs(f.x) < 0.52 and abs(f.y) < 0.945 else mix(OAK, WALNUT, 0.62), m=m, turn_out=False, grain="y")
    # a carved cord in the frame's hollow
    path = outline(0.018, cuts=(20, 38), arc=7)
    bm = bmesh.new()
    rings = []
    sides = 6
    n = len(path)
    for i, p in enumerate(path):
        a, b = path[i - 1], path[(i + 1) % n]
        way = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        out = Vector((way.y, -way.x, 0))
        ring = []
        for s in range(sides):
            t = math.tau * s / sides
            w = 0.0125 * (1.0 + 0.34 * math.cos(2 * t - i * math.pi / 2))
            ring.append(bm.verts.new(Vector((p[0], p[1], 0.026)) + out * math.cos(t) * w + Vector((0, 0, math.sin(t) * w))))
        rings.append(ring)
    for i in range(n):
        a, b = rings[i], rings[(i + 1) % n]
        for s in range(sides):
            bm.faces.new((a[s], a[(s + 1) % sides], b[(s + 1) % sides], b[s]))
    k.add(bm, GOLD, "Metal", m)
    back = outline(-0.001, 0.02, 2, (1, 1))
    k.slab(back, 0.02, C("20242c"), m @ Matrix.Translation((0, 0, -0.040)), 0.0)
    k.slab(outline(0.085, 0.07, 3, (1, 2)), 0.02, WALNUT, m @ Matrix.Translation((0, 0, -0.062)), 0.004)
    # the crest: a carved flower between curling leaves
    top = GLASS[1] + 0.085
    arch = [(-0.36, 0.0)] + [(-0.36 + 0.72 * i / 18, 0.012 + 0.085 * math.sin(math.pi * i / 18) ** 1.4) for i in range(19)] + [(0.36, 0.0)]
    k.slab(arch, 0.055, mix(OAK, WALNUT, 0.55), m @ Matrix.Translation((0, top - 0.004, -0.03)), 0.014, grain="x")
    for s in (-1, 1):
        for cx, cy, r0, a0, a1, w in ((0.115, 0.028, 0.030, 4.0, -2.2, 0.012), (0.215, 0.012, 0.022, 3.7, -2.2, 0.009)):
            pts, wide = [], []
            for i in range(13):
                t = i / 12
                a = a0 + (a1 - a0) * t
                r = r0 * (1.15 - 0.85 * t)
                pts.append((s * (cx + r * math.cos(a)), cy + r * math.sin(a), 0.030))
                wide.append(w * (0.45 + 0.75 * math.sin(math.pi * min(1, 0.25 + 0.75 * t))))
            k.tube(pts, wide, GOLD, 6, m @ Matrix.Translation((0, top, 0)), "Metal")
    flower = m @ Matrix.Translation((0, top + 0.040, 0.026))
    for i in range(6):
        a = math.tau * i / 6
        k.ball(0.021, (0.027 * math.cos(a), 0.027 * math.sin(a), 0.004), CORAL, flower, 8, (1.0, 1.0, 0.55))
    k.ball(0.016, (0, 0, 0.012), GOLD, flower, 8, mat="Metal")
    # leaves carved at the lower corners, and the feet
    for s in (-1, 1):
        for a, long in ((math.pi / 2, 0.15), (math.pi / 2 + s * 0.45, 0.10)):
            pts = leaf(long, 0.020, a, (s * 0.556, -GLASS[1] - 0.03))
            k.slab(pts, 0.012, GOLD, m @ Matrix.Translation((0, 0, 0.046)), 0.006, "Metal")
        foot = [(-0.24, 0.0), (0.24, 0.0), (0.245, 0.030), (0.215, 0.055), (0.15, 0.058), (0.085, 0.085), (0.06, 0.155), (0.045, 0.26), (0.0, 0.30), (-0.045, 0.26), (-0.06, 0.155), (-0.085, 0.085), (-0.15, 0.058), (-0.215, 0.055), (-0.245, 0.030)]
        side = m @ Matrix.Translation((s * (GLASS[0] + 0.095) - 0.03 + (0.022 * s), -MIRROR[1], -0.005)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        k.slab(foot, 0.06, mix(OAK, WALNUT, 0.6), side, 0.014, grain="x")
    empty("Mirror", MIRROR, MIRROR_TURN)


# --- furniture --------------------------------------------------------------------------------------------------------------


def hat_stand(k: Kit, i: int) -> None:
    x, base, z, up, turn = HATS[i]
    m = move(x, base, z)
    wood, band = ((HONEY, CORAL), (OAK, TEAL), (HONEY, GOLD))[i % 3]
    neck = up - HEAD + 0.014
    s = neck / 0.16
    prof = [(0.0, 0.0), (0.088, 0.0), (0.094, 0.008), (0.090, 0.020), (0.060, 0.028), (0.034, 0.034), (0.022, 0.034 + 0.02 * s), (0.020, 0.034 + 0.035 * s), (0.034, 0.034 + 0.055 * s), (0.034, 0.034 + 0.068 * s),
            (0.018, 0.034 + 0.085 * s), (0.016, 0.034 + 0.105 * s), (0.028, neck - 0.004), (0.036, neck + 0.006)]
    k.lathe(prof, lambda p, f, a=0.034 + 0.05 * s, b=0.034 + 0.072 * s: band if a < f.y < b else wood, m, 10, lit=(2, 8), grain="y")
    k.ball(HEAD, (0, up, 0), lambda p, f: SAND if f.y < -0.105 else mix(SAND, HONEY, 0.35), m, 16, vary=1.4)
    empty("Hat%d" % (i + 1), (x, base + up, z), turn)


def bracket(k: Kit, x: float, y: float, z: float, deep: float, tall: float, colour) -> None:
    pts = [(0.0, 0.0), (deep, 0.0), (deep, -0.03)]
    pts += [(deep * (1 - t) ** 1.5 * 0.92 + 0.035, -0.035 - (tall - 0.06) * t ** 0.8) for t in [i / 8 for i in range(1, 9)]]
    pts += [(0.045, -tall), (0.0, -tall)]
    k.slab(pts, 0.05, colour, move(x + 0.025, y, z, -math.pi / 2), 0.010)


def shelf(k: Kit) -> None:
    """Two long boards on brackets, where five hats stand: a high one over the mirror, a lower one over the curtain."""
    for x0, x1, top, posts in ((-3.1, -1.05, HIGH_TOP, (-2.95, -2.31, -1.67, -1.14)), (-1.07, 0.40, SHELF_TOP, (0.275,))):
        k.box((x1 - x0, 0.055, 0.46), ((x0 + x1) / 2, top - 0.0275, BACK + 0.24), HONEY, 0.020, cuts=(8, 1, 2), grain="x", skip="-z")
        k.box((x1 - x0 - 0.06, 0.035, 0.40), ((x0 + x1) / 2, top - 0.070, BACK + 0.21), OAK, 0.012, cuts=(6, 1, 1), grain="x", skip="-z +y")
        k.streaks(x1 - x0, 0.05, 14, HONEY, move((x0 + x1) / 2, top - 0.0275, BACK + 0.47))
        for x in posts:
            bracket(k, x, top - 0.085, BACK + 0.012, 0.33, 0.24, OAK)


def curtain(k: Kit) -> None:
    """The fitting room's curtain behind the hero: deep, quiet teal, so his red shirt stands out."""
    x0, x1, z = -0.95, 0.20, BACK + 0.115
    y1 = 2.04
    folds = 11
    def cloth(u: float, v: float) -> Vector:
        a = u * folds * math.tau + 0.7 * math.sin(u * 9.0) + 0.35 * math.sin(v * 3.0 + u * 5)
        deep = 0.020 + 0.022 * (1 - v)
        x = x0 + (x1 - x0) * u + 0.016 * math.sin(2 * a) * (1 - 0.5 * v)
        return Vector((x, 0.03 + (y1 - 0.03) * v, z + deep * math.sin(a) + 0.006 * math.sin(a * 2 + 1)))
    k.grid(cloth, folds * 7, 7, lambda p, f: mix(mix(NIGHT_TEAL, DEEP_TEAL, 0.80 + 0.60 * f.y / 2.0), times(NIGHT_TEAL, 0.55), 0.90 * max(0, (z + 0.022 - p.z) / 0.06)), form=0.3, vary=0.9)
    k.tube([(x0 - 0.02, y1 + 0.03, z), (x1 + 0.02, y1 + 0.03, z)], 0.017, GOLD, 10, mat="Metal")
    for i in range(12):
        x = x0 + (x1 - x0) * (i + 0.5) / 12
        k.tube([(x, y1 + 0.03 + 0.030 * math.cos(math.tau * j / 8), z + 0.030 * math.sin(math.tau * j / 8)) for j in range(8)], 0.006, OLD_GOLD, 4, mat="Metal", closed=True)
    for x in (x0 - 0.075, x1 + 0.075):                                  # a post at either side
        k.box((0.12, SHELF_TOP - 0.09, 0.10), (x, (SHELF_TOP - 0.09) / 2, BACK + 0.06), OAK, 0.022, cuts=(1, 6, 1), grain="y", skip="-z -y")
        k.streaks(0.10, SHELF_TOP - 0.4, 7, OAK, move(x, 1.15, BACK + 0.110), "y")
        k.box((0.16, 0.16, 0.13), (x, 0.08, BACK + 0.07), WALNUT, 0.022, skip="-z -y")
    n = 9                                                                # a scalloped cloth under the shelf's edge
    for i in range(n):
        w = (x1 - x0 + 0.02) / n
        cx = x0 - 0.01 + (i + 0.5) * w
        pts = [(w / 2, 0.0)] + [(w / 2 * math.cos(math.pi * j / 8), -0.055 - 0.06 * math.sin(math.pi * j / 8)) for j in range(9)] + [(-w / 2, 0.0)]
        k.slab(pts, 0.012, mix(DEEP_CORAL, CORAL, 0.35) if i % 2 == 0 else mix(SAND, CREAM, 0.45), move(cx, SHELF_TOP - 0.088, BACK + 0.385), 0.005, steps=1)


def cubbies(k: Kit, x0: float, x1: float, z0: float, z1: float, tall: float, cols: int, rows: int, body, lip: float = 0.05, m: Matrix | None = None) -> list:
    """An open cupboard; returns its cells (x, y, wide, tall), row by row from below."""
    t = 0.036
    deep, zc, foot = z1 - z0, (z0 + z1) / 2, 0.08
    k.box((x1 - x0 - 0.03, foot, deep - 0.05), ((x0 + x1) / 2, foot / 2, zc - 0.02), times(body, 0.6), 0.01, m, (3, 1, 1), skip="-z -y +y")
    k.box((x1 - x0 - 0.01, tall - foot - 0.04, 0.02), ((x0 + x1) / 2, (tall + foot) / 2 - 0.02, z0 + 0.012), times(body, 0.7), 0.004, m, (cols * 2, rows * 2, 1), skip="-z -x +x -y +y")
    for i in range(cols + 1):
        x = x0 + t / 2 + (x1 - x0 - t) * i / cols
        k.box((t + 0.006, tall - 0.05, deep), (x, tall / 2 - 0.005, zc), body, 0.011, m, (1, 4, 1), skip="-z -y +y")
    cells = []
    high = (tall - 0.05 - foot) / rows
    for j in range(rows + 1):
        y = foot + high * j
        if j < rows:
            k.box((x1 - x0 - 0.02, t, deep - 0.012), ((x0 + x1) / 2, y, zc), body, 0.011, m, (cols * 2, 1, 1), skip="-z -x +x")
    for j in range(rows):
        for i in range(cols):
            w = (x1 - x0 - t) / cols
            cells.append((x0 + t / 2 + w * (i + 0.5), foot + high * j + t / 2, w - t, high - t))
    k.box((x1 - x0 + 2 * lip, 0.055, deep + lip), ((x0 + x1) / 2, tall - 0.0275, zc + lip / 2), HONEY, 0.022, m, (int((x1 - x0) / 0.20), 1, 3), grain="x", skip="-z -y")
    k.streaks(x1 - x0, 0.05, int((x1 - x0) * 9), HONEY, (m or Matrix.Identity(4)) @ Matrix.Translation(((x0 + x1) / 2, tall - 0.0275, z1 + lip)))
    k.box((x1 - x0 + 0.02, 0.028, 0.02), ((x0 + x1) / 2, tall - 0.070, z1 + 0.004), GOLD, 0.009, m, (cols, 1, 1), skip="-z +y")
    return cells


def folded(k: Kit, m: Matrix, w: float, h: float, d: float, colour, stripe=None, collar: bool = False, plain: bool = False) -> None:
    """A folded shirt or jumper: two soft layers, their fold to the front."""
    s = k.rng.uniform(0, 9)
    soft = lambda q: (q.x + 0.004 * math.sin(q.z * 21 + s), q.y + 0.10 * h * math.sin(q.x * 13 + s) * (0.5 + q.y / h), q.z + 0.006 * math.sin(q.x * 17 + s))  # noqa: E731
    cut = 7 if stripe else 1
    if plain:
        k.box((w, h, d), (0, h / 2, 0), colour, h * 0.48, m, (1, 1, 1), shape=soft, edge=0.5, skip="-z -y")
        return
    paint = (lambda p, f: stripe if stripe and int((f.x / w + 0.5) * 9 + 9) % 3 == 1 else colour)
    k.box((w, h * 0.54, d), (0, h * 0.27, 0), paint, h * 0.27, m, (cut, 1, 1), shape=soft, edge=0.5, skip="-z -y")
    k.box((w * 0.985, h * 0.52, d * 0.97), (0, h * 0.75, -0.005), paint, h * 0.26, m, (cut, 1, 1), shape=soft, edge=0.5, skip="-z -y")
    if collar:
        top = m @ Matrix.Translation((0, h * 0.995, -d * 0.02))
        pale = mix(colour, CREAM, 0.6)
        k.flat([(-0.036, -d * 0.40), (0.036, -d * 0.40), (0.030, -d * 0.16), (0.0, d * 0.10), (-0.030, -d * 0.16)], 0.003, times(colour, 0.45), top)
        for s in (-1, 1):
            k.box((0.034, 0.012, d * 0.46), (s * 0.034, 0.006, -d * 0.13), pale, 0.0058, top @ Matrix.Rotation(s * -0.20, 4, "Y"), skip="-y")
        for j in range(2):
            k.ball(0.007, (0, 0.004, d * (0.20 + 0.13 * j)), CREAM, top, 6, (1, 0.6, 1))


def stack(k: Kit, x: float, y: float, z: float, w: float, d: float, colours: list, turn: float = 0.0, h: float = 0.052, plain: bool = False) -> float:
    for i, c in enumerate(colours):
        t = h * k.rng.uniform(0.9, 1.15)
        c, stripe = c if isinstance(c[0], tuple) else (c, None)
        folded(k, move(x + k.rng.uniform(-0.006, 0.006), y, z + k.rng.uniform(-0.006, 0.006), turn + k.rng.uniform(-0.05, 0.05)), w * k.rng.uniform(0.95, 1.0), t, d, c, stripe, i == len(colours) - 1 and not plain, plain)
        y += t * 1.0
    return y


def roll(k: Kit, m: Matrix, r: float, long: float, colour, dots=None) -> None:
    """A roll of cloth lying along z, its end with the turns to be seen."""
    n = 3
    prof = [(0.0, 0.0), (0.014, 0.0), (0.018, 0.012), (0.022, 0.012)]
    q = [(0.022, 0.012)]
    for i in range(n):
        a = 0.022 + (r - 0.022) * i / n
        b = 0.022 + (r - 0.022) * (i + 1) / n
        q += [(a + 0.003, 0.004), (b - 0.003, 0.004), (b, 0.010)]
    prof = prof[:2] + q
    ends = [(rr, -yy) for rr, yy in prof][::-1]
    full = [(r, -long)] + ends
    def paint(p: Vector, f: Vector) -> tuple:
        rr = math.hypot(f.x, f.z)
        if f.y < -0.013 or rr > r - 0.001:
            return colour
        return SAND if rr < 0.021 else mix(colour, CREAM, 0.42) if f.y > -0.0052 else times(colour, 0.62)
    k.lathe(full, paint, m @ FACE_Z, 12)
    k.box((0.012, 0.012, long * 0.98), (r * 0.72, -r * 0.62, -long / 2), times(colour, 0.92), 0.005, m, skip="-z +y +x")


def spool(k: Kit, x: float, y: float, z: float, colour, r: float = 0.026, h: float = 0.075) -> None:
    prof = [(0, 0), (r * 1.15, 0), (r * 1.2, 0.006), (r * 1.1, 0.013), (r * 0.8, 0.016), (r * 1.0, 0.021), (r * 1.06, h * 0.5), (r * 1.0, h - 0.021), (r * 0.8, h - 0.016), (r * 1.1, h - 0.013), (r * 1.2, h - 0.006), (r * 1.15, h), (0.008, h), (0.0, h - 0.006)]
    k.lathe(prof, lambda p, f: colour if 0.015 < f.y < h - 0.015 else HONEY, move(x, y, z), 12, lit=(2, 10))


def button(k: Kit, m: Matrix, r: float, colour) -> None:
    k.lathe([(0, 0), (r, 0), (r * 1.04, r * 0.16), (r * 0.92, r * 0.34), (r * 0.72, r * 0.26), (0, r * 0.22)], colour, m, 12, lit=(3,))
    for dx, dz in ((-0.2, -0.2), (0.2, -0.2), (0.2, 0.2), (-0.2, 0.2)):
        k.flat([(r * (dx + 0.11 * math.cos(t)), r * (dz + 0.11 * math.sin(t))) for t in (0, 1.26, 2.5, 3.77, 5.0)], r * 0.26, times(colour, 0.35), m)


def tape(k: Kit, path: list, wide: float) -> None:
    """A tape measure lying along the points, over the table's edge."""
    pts = [Vector(p) for p in path]
    n = len(pts) - 1
    side = Vector((1, 0, 0))
    def at(v: float) -> tuple:
        i = min(int(v * n + 1e-6), n - 1)
        t = v * n - i
        return pts[i].lerp(pts[i + 1], t), (pts[i + 1] - pts[i]).normalized()
    ribs = n * 2
    def strip(u: float, v: float) -> Vector:
        p, _ = at(v)
        return p + side * (u - 0.5) * wide
    k.grid(lambda u, v: strip(1 - u, v), 1, ribs, C("f2c94f"), vary=0.4)
    for i in range(1, ribs):
        p, way = at(i / ribs)
        up = way.cross(Vector((1, 0, 0))).normalized()
        long = wide * (0.62 if i % 4 == 0 else 0.36)
        bm = bmesh.new()
        q = [p + side * (-wide / 2) + up * 0.0012 + way * a + side * b for a, b in ((-0.0022, 0), (-0.0022, long), (0.0022, long), (0.0022, 0))]
        bm.faces.new([bm.verts.new(v) for v in q])
        k.add(bm, INK, turn_out=False, vary=0)


def shoe(k: Kit, m: Matrix, colour, trim=CREAM) -> None:
    """A small soft trainer, its toe towards +z, 0.19 long."""
    L = 0.19
    def width(t: float) -> float:
        return 0.030 + 0.011 * math.sin(math.pi * min(1, max(0, t * 1.02)) ** 1.3) + 0.004 * t
    def round_end(t: float) -> float:
        return math.sqrt(max(0.0, 1 - max(0, (0.16 - t) / 0.16) ** 2)) * math.sqrt(max(0.0, 1 - max(0, (t - 0.76) / 0.24) ** 2))
    pts = [(width(t) * round_end(t), (t - 0.5) * L) for t in [0.008, 0.05, 0.16, 0.35, 0.55, 0.76, 0.88, 0.96, 0.995]]
    ring = [(x, z) for x, z in pts] + [(-x, z) for x, z in reversed(pts)]
    bm = bmesh.new()
    lit = bm.verts.layers.float.new("lit")
    levels = []
    for y, grow, e in ((0.0, 0.94, 0), (0.005, 1.03, 0), (0.018, 1.04, 1), (0.023, 0.98, 0)):
        lv = [bm.verts.new((x * grow, y, z * (1 + (grow - 1) * 0.35))) for x, z in ring]
        for v in lv:
            v[lit] = e
        levels.append(lv)
    for a, b in zip(levels, levels[1:]):
        for i in range(len(ring)):
            q = (i + 1) % len(ring)
            bm.faces.new((a[i], a[q], b[q], b[i]))
    k.add(bm, trim, m=m)
    def high(t: float) -> float:
        return 0.036 + 0.052 * (1 - min(1, max(0, (t - 0.34) / 0.38))) ** 1.25 if t > 0.34 else 0.088 + 0.006 * (0.34 - t) / 0.34
    cols = [0.01, 0.06, 0.18, 0.34, 0.48, 0.62, 0.76, 0.88, 0.96, 0.993]
    def upper(u: float, v: float) -> Vector:
        t = cols[round(v * 9)]
        a = math.pi * u
        c = math.cos(a)
        w = width(t) * round_end(t) * 0.98
        h = high(t) * (0.35 + 0.65 * round_end(t))
        return Vector((-w * math.copysign(abs(c) ** 0.62, c) * (1 - 0.18 * math.sin(a)), 0.020 + (h - 0.0) * math.sin(a) ** 0.62, (t - 0.5) * L))
    def paint(p: Vector, f: Vector) -> tuple:
        t = f.z / L + 0.5
        if t > 0.86:
            return trim
        if f.y > 0.083 and t < 0.34:
            return times(colour, 0.28)
        return mix(colour, CREAM, 0.35) if t < 0.10 else colour
    k.grid(lambda u, v: upper(1 - u, v), 7, 9, paint, m)
    for i in range(3):
        t = 0.46 + 0.095 * i
        y = 0.020 + high(t) + 0.002
        k.tube([(-0.020, y - 0.008, (t - 0.5) * L), (0, y, (t - 0.5) * L), (0.020, y - 0.008, (t - 0.5) * L)], 0.0042, LINEN, 4, m)
    k.tube([(0.024 * math.cos(a), 0.107 + 0.004 * math.cos(a) ** 2, -0.048 + 0.035 * math.sin(a)) for a in [math.tau * i / 12 for i in range(12)]], 0.0075, mix(colour, CREAM, 0.3), 5, m, closed=True)


def backpack(k: Kit, m: Matrix, colour, trim, flap) -> None:
    """A small round backpack that stands on its foot and looks along +z: 0.30 wide, 0.40 tall."""
    def belly(q: Vector) -> tuple:
        t = (q.y + 0.18) / 0.36
        g = 1.0 + 0.10 * math.sin(math.pi * t) - 0.16 * max(0, t - 0.55) / 0.45
        return (q.x * g, q.y, q.z * (1.0 + 0.12 * math.sin(math.pi * t) - 0.10 * max(0, t - 0.5)))
    k.box((0.29, 0.36, 0.17), (0, 0.18, 0), lambda p, f: colour if f.y > -0.13 else trim, 0.070, m, (3, 4, 1), shape=belly, edge=0.3)
    k.box((0.20, 0.145, 0.05), (0, 0.115, 0.105), mix(colour, CREAM, 0.12), 0.024, m, (2, 2, 1), edge=0.8)
    k.box((0.21, 0.050, 0.058), (0, 0.178, 0.107), flap, 0.021, m, (3, 1, 1), edge=0.8)
    k.box((0.034, 0.050, 0.012), (0, 0.158, 0.139), GOLD, 0.005, m, mat="Metal")
    def lid(q: Vector) -> tuple:
        return (q.x * (1 - 0.10 * max(0, q.y) / 0.05), q.y - 2.4 * q.x * q.x * 0.5, q.z)
    k.box((0.285, 0.085, 0.205), (0, 0.335, 0.006), flap, 0.040, m, (4, 1, 1), shape=lid, edge=0.6)
    for s in (-1, 1):
        k.box((0.030, 0.150, 0.012), (s * 0.075, 0.262, 0.112), trim, 0.005, m, (1, 3, 1), shape=lambda q: (q.x, q.y, q.z - 1.6 * max(0, q.y) ** 2))
        k.box((0.040, 0.030, 0.016), (s * 0.075, 0.215, 0.116), GOLD, 0.006, m, mat="Metal")
        k.box((0.055, 0.13, 0.10), (s * 0.160, 0.10, 0.0), mix(colour, CREAM, 0.12), 0.025, m, edge=0.8)
        k.tube([(s * 0.085, 0.33, -0.085), (s * 0.100, 0.27, -0.125), (s * 0.115, 0.15, -0.125), (s * 0.120, 0.05, -0.085)], 0.018, trim, 6, m, flat=0.5)
    k.tube([(0.045 * math.cos(a), 0.375 + 0.050 * math.sin(a), -0.02) for a in [math.pi * i / 8 for i in range(9)]], 0.010, trim, 6, m)


def trousers(k: Kit, m: Matrix, colour) -> None:
    """A pair of trousers on a hanger, seen from the front; m is the hook."""
    k.tube([(0.0, 0.0, 0.0)] + [(0.020 * math.sin(a), -0.022 + 0.022 * math.cos(a), 0) for a in (0.6, 1.4, 2.2, 3.0)] + [(0.0, -0.075, 0)], 0.0045, GOLD, 6, m, "Metal")
    k.tube([(-0.17, -0.125, 0), (-0.09, -0.092, 0), (0, -0.075, 0), (0.09, -0.092, 0), (0.17, -0.125, 0)], 0.013, HONEY, 7, m)
    top = m @ Matrix.Translation((0, -0.125, 0.0))
    k.box((0.285, 0.042, 0.066), (0, -0.018, 0), mix(colour, CREAM, 0.18), 0.017, top, (4, 1, 1))
    def hips(q: Vector) -> tuple:
        return (q.x * (1.0 + 0.10 * (0.1 - q.y) / 0.2), q.y, q.z)
    k.box((0.285, 0.21, 0.074), (0, -0.135, 0), colour, 0.034, top, (4, 3, 1), shape=hips, edge=0.1)
    for s in (-1, 1):
        def leg(q: Vector, s=s) -> tuple:
            t = (0.28 - q.y) / 0.56
            return (q.x * (1.04 - 0.14 * t) + s * 0.012 * t + 0.004 * math.sin(q.y * 19), q.y, q.z * (1 - 0.1 * t) + 0.007 * math.sin(q.y * 14 + s))
        k.box((0.146, 0.56, 0.076), (s * 0.076, -0.46, 0), lambda p, f: colour if f.y > -0.235 else mix(colour, CREAM, 0.30), 0.034, top, (2, 6, 1), shape=leg, edge=0.1)
        k.tube([(s * 0.045, -0.055, 0.0385), (s * 0.075, -0.085, 0.0385), (s * 0.128, -0.095, 0.036)], 0.0035, times(colour, 0.62), 5, top)
        k.box((0.012, 0.05, 0.006), (s * 0.075, -0.018, 0.035), mix(colour, CREAM, 0.3), 0.002, top)
    k.ball(0.010, (0, -0.018, 0.034), GOLD, top, 8, (1, 1, 0.5), "Metal")


def lantern(k: Kit, m: Matrix, size: float = 1.0, pool: float = 0.55) -> None:
    """A wagon lantern that hangs from m: a round glowing glass between brass ribs."""
    q = m @ Matrix.Scale(size, 4)
    k.tube([(0.028 * math.sin(a), -0.028 - 0.028 * math.cos(a), 0) for a in [math.tau * i / 12 for i in range(12)]], 0.0055, GOLD, 6, q, "Metal", closed=True)
    k.lathe([(0.085, -0.115), (0.092, -0.108), (0.078, -0.092), (0.045, -0.076), (0.024, -0.066), (0.016, -0.052), (0.0, -0.050)], TEAL, q, 14, "Metal", lit=(1,))
    glass = [(0.040, -0.270), (0.068, -0.245), (0.080, -0.205), (0.078, -0.160), (0.062, -0.125), (0.045, -0.112)]
    k.lathe(glass, lambda p, f: mix(LAMP_DEEP, LAMP, 1.0 - abs(p.y + 0.195) / 0.085 * 0.8), q, 12, "GlowLamp")
    k.lathe([(0.0, -0.318), (0.030, -0.312), (0.050, -0.300), (0.080, -0.292), (0.086, -0.282), (0.070, -0.268), (0.0, -0.262)], TEAL, q, 14, "Metal", lit=(4,))
    k.ball(0.013, (0, -0.325, 0), GOLD, q, 8, mat="Metal")
    for i in range(5):
        a = math.tau * (i + 0.5) / 5
        k.tube([(r * math.cos(a), y, r * math.sin(a)) for r, y in ((0.076, -0.282), (0.088, -0.240), (0.091, -0.195), (0.084, -0.145), (0.070, -0.108))], 0.0042, GOLD, 5, q, "Metal")
    place = q @ Vector((0, -0.19, 0))
    k.lamps.append((tuple(place), (1.0, 0.62, 0.26), 0.62 * size, pool))


def table_lamp(k: Kit, x: float, y: float, z: float) -> None:
    m = move(x, y, z)
    k.lathe([(0, 0), (0.055, 0), (0.060, 0.010), (0.030, 0.022), (0.016, 0.034), (0.034, 0.060), (0.040, 0.085), (0.026, 0.115), (0.010, 0.130), (0.010, 0.175)], CORAL, m, 16, lit=(6,))
    k.lathe([(0.105, 0.150), (0.062, 0.290)], lambda p, f: mix(LAMP_DEEP, LAMP, 0.75 - 0.5 * abs(p.y - 0.21) / 0.07), m, 20, "GlowLamp")
    k.tube([(0.106 * math.cos(math.tau * i / 20), 0.150, 0.106 * math.sin(math.tau * i / 20)) for i in range(20)], 0.006, CREAM, 6, m, closed=True)
    k.tube([(0.063 * math.cos(math.tau * i / 14), 0.290, 0.063 * math.sin(math.tau * i / 14)) for i in range(14)], 0.005, CREAM, 6, m, closed=True)
    k.lamps.append(((x, y + 0.24, z + 0.02), (1.0, 0.62, 0.26), 0.5, 0.6))


def left_side(k: Kit) -> None:
    """Between the mirror and the hero: a teal cupboard of folded clothes, trousers on a peg board, a backpack on the floor."""
    z0, z1 = BACK + 0.05, -2.22
    cells = cubbies(k, -2.86, -1.09, z0, z1, 0.95, 3, 2, TEAL)
    for i, (x, y, w, h) in enumerate(cells):
        if i % 3 != 2:
            continue
        sets = {2: [SAGE, LINEN, ROSE], 5: [MUSTARD, LINEN, DUSK, SAGE]}
        stack(k, x, y, z1 - 0.21, w * 0.84, 0.34, sets[i], h=0.058, plain=True)
    stack(k, -1.30, 0.95, -2.44, 0.34, 0.30, [ROSE, LINEN, (PALE_TEAL, CREAM)], 0.06, 0.055)
    k.box((0.42, 0.10, 0.03), (-1.27, 1.96, BACK + 0.018), OAK, 0.012, cuts=(2, 1, 1), grain="x")
    for x, c in ((-1.27, DUSK),):
        k.tube([(x, 1.965, BACK + 0.03), (x, 1.968, BACK + 0.075), (x, 1.985, BACK + 0.10)], [0.012, 0.011, 0.016], HONEY, 7)
        trousers(k, move(x, 1.985, BACK + 0.075, 0.05), c)
    backpack(k, move(-0.98, 0.0, -1.72, 0.18, -0.03), SAGE, WALNUT, CORAL)


def right_side(k: Kit) -> None:
    """The cutting table under the window, a bench of clothes in front of it, shoes under that."""
    z0, z1 = BACK + 0.05, -1.86
    cells = cubbies(k, 0.36, 2.8, z0, z1, COUNTER_TOP, 4, 2, TEAL)
    tints = (CORAL, MUSTARD, PALE_TEAL, LILAC, SAGE, DUSK, ROSE, LINEN)
    for n, (x, y, w, h) in enumerate(cells):
        if n < 4:                                                       # hidden behind the bench but for the ends
            stack(k, x, y, z1 - 0.20, w * 0.80, 0.32, [tints[(n * 3) % 8]] * 2, plain=True)
        elif n % 2 == 0:
            r = 0.074
            for j, (dx, dy) in enumerate(((-2.05, 0), (0, 0), (2.05, 0), (-1.02, 1.75), (1.02, 1.75))):
                roll(k, move(x + dx * r, y + r + 0.002 + dy * r, z1 - 0.03 - 0.02 * (j % 3)), r, 0.62, tints[(j * 3 + n) % 8])
        else:
            stack(k, x, y, z1 - 0.22, w * 0.80, 0.34, [tints[(n + 1) % 8], tints[(n + 4) % 8], tints[(n + 6) % 8], tints[(n + 3) % 8]], h=0.050, plain=True)
    top = COUNTER_TOP
    for x, z, c, s in ((0.64, -2.04, CORAL, 1.35), (0.725, -1.95, MUSTARD, 1.7), (0.82, -2.06, TEAL, 1.35), (1.325, -2.0, LILAC, 1.6), (1.415, -1.94, CORAL, 1.25)):
        spool(k, x, top, z, c, 0.027 * s, 0.078 * s)
    for x, z, c, r in ((0.90, -1.90, CORAL, 0.034), (0.985, -1.935, CREAM, 0.029), (1.05, -1.875, TEAL, 0.032), (0.83, -1.865, GOLD, 0.025)):
        button(k, move(x, top + 0.0005, z, 0.4), r, c)
    edge = z1 + 0.05
    drop = [(0, top + 0.004, edge - 0.30), (0.0, top + 0.004, edge - 0.22), (0.0, top + 0.004, edge - 0.12), (0.0, top + 0.004, edge - 0.03), (0.0, top - 0.004, edge + 0.004), (0.0, top - 0.03, edge + 0.010),
            (0.0, top - 0.10, edge + 0.012), (0.004, top - 0.18, edge + 0.013), (0.01, top - 0.26, edge + 0.018)]
    tape(k, [(0.50 + x * 1.0, y, z) for x, y, z in drop], 0.042)
    cushion = move(1.185, top, -1.93, size=1.25)
    k.lathe([(0, 0), (0.042, 0.002), (0.058, 0.022), (0.054, 0.045), (0.030, 0.062), (0.0, 0.056)], CORAL, cushion, 16, shape=lambda p: p * (1 - 0.05 * abs(math.cos(4 * math.atan2(p.z, p.x)))) if p.length > 0 else p)
    for a, long, c in ((0.3, 0.05, CREAM), (2.2, 0.055, GOLD), (4.0, 0.045, PALE_TEAL)):
        p, q = Vector((0.022 * math.cos(a), 0.055, 0.022 * math.sin(a))), Vector((0.045 * math.cos(a), 0.055 + long, 0.045 * math.sin(a)))
        k.tube([p, q], 0.0022, LINEN, 4, cushion, "Metal")
        k.ball(0.008, tuple(q), c, cushion, 7)
    # the bench
    bz, bx0, bx1 = -1.20, 0.36, 2.3
    k.box((bx1 - bx0, 0.055, 0.50), ((bx0 + bx1) / 2, BENCH_TOP - 0.0275, bz), HONEY, 0.022, cuts=(10, 1, 3), grain="x")
    k.streaks(bx1 - bx0, 0.045, 18, HONEY, move((bx0 + bx1) / 2, BENCH_TOP - 0.0275, bz + 0.25))
    n = 12
    w = (bx1 - bx0 - 0.10) / n
    for i in range(n):
        pts = [(w / 2, 0.0)] + [(w / 2 * math.cos(math.pi * j / 6), -0.022 - 0.030 * math.sin(math.pi * j / 6)) for j in range(7)] + [(-w / 2, 0.0)]
        k.slab(pts, 0.018, OAK, move(bx0 + 0.05 + (i + 0.5) * w, BENCH_TOP - 0.052, bz + 0.205), 0.005, steps=1)
    k.box((bx1 - bx0 - 0.12, 0.034, 0.40), ((bx0 + bx1) / 2, 0.088, bz), OAK, 0.012, cuts=(9, 1, 2), grain="x", skip="-z -y")
    for x in (bx0 + 0.07, 1.46, bx1 - 0.07):
        for z in (bz - 0.18, bz + 0.18):
            k.lathe([(0, 0), (0.022, 0), (0.030, 0.012), (0.030, 0.030), (0.022, 0.044), (0.030, 0.060), (0.030, 0.115), (0.020, 0.130), (0.026, 0.165), (0.032, 0.215), (0.026, 0.270), (0.020, 0.300), (0.030, 0.315), (0.030, 0.372)], OAK, move(x, 0, z), 8 if z < bz else 10, grain="y", lit=(9,))
    stack(k, 0.555, BENCH_TOP, bz - 0.01, 0.31, 0.36, [DUSK, LINEN, SAGE, (CREAM, CORAL)], -0.04, 0.056)
    backpack(k, move(1.72, BENCH_TOP, bz - 0.02, -0.12), DUSK, WALNUT, MUSTARD)
    for i, (c, t) in enumerate(((PALE_TEAL, CREAM), (MUSTARD, LINEN), (CORAL, CREAM), (LILAC, LINEN))):
        x = 0.60 + 0.25 * i
        for s in (-1, 1):
            shoe(k, move(x + s * 0.054, 0.105, bz + 0.09, s * 0.05, size=1.18), c, t)


def hung_lights(k: Kit) -> None:
    # by the hero's shoulder, from an iron arm on the curtain's post
    arm = [(0.275, 1.83, BACK + 0.11), (0.275, 1.90, BACK + 0.20), (0.30, 1.955, BACK + 0.28), (0.36, 1.96, BACK + 0.33), (0.385, 1.94, BACK + 0.34)]
    k.tube(arm, 0.010, OLD_GOLD, 7, mat="Metal")
    k.lathe([(0, 0), (0.035, 0.0), (0.030, 0.014), (0, 0.018)], OLD_GOLD, move(0.275, 1.83, BACK + 0.108) @ FACE_Z, 12, "Metal")
    lantern(k, move(0.385, 1.938, BACK + 0.34), 1.0, 1.5)
    for x, z in ((-2.6, -0.55),):              # under the roof's ribs
        y = eaves(x) - 0.13
        k.tube([(x, y + 0.02, z), (x, 2.99, z)], 0.006, OLD_GOLD, 5, mat="Metal")
        lantern(k, move(x, 2.99, z), 1.1, 0.5)


def right_wall(k: Kit) -> None:
    """Calm: the menu stands before it. A picture of a hat, a plant; a curtain farther to the front, for the mirror to see."""
    m = move(2.75, 1.86, BACK + 0.004)
    k.box((0.62, 0.74, 0.03), (0, 0, 0.015), OAK, 0.012, m, (3, 3, 1), grain="y")
    k.box((0.52, 0.64, 0.012), (0, 0, 0.034), LINEN, 0.004, m, (3, 3, 1))
    front = m @ Matrix.Translation((0, 0, 0.0415))
    face(k, [(0.19 * math.cos(math.tau * i / 20), -0.07 + 0.045 * math.sin(math.tau * i / 20)) for i in range(20)], CORAL, front)
    face(k, [(-0.105, -0.055), (0.105, -0.055), (0.10, 0.03), (0.075, 0.10), (0.03, 0.085), (-0.03, 0.085), (-0.075, 0.10), (-0.10, 0.03)], CORAL, front @ Matrix.Translation((0, 0, 0.001)))
    face(k, [(-0.106, -0.055), (0.106, -0.055), (0.104, -0.015), (-0.104, -0.015)], DEEP_TEAL, front @ Matrix.Translation((0, 0, 0.002)))
    pot = move(3.55, 0.0, -2.1)
    k.lathe([(0, 0), (0.13, 0), (0.145, 0.02), (0.185, 0.26), (0.20, 0.27), (0.20, 0.31), (0.185, 0.32), (0.165, 0.30), (0, 0.29)], lambda p, f: CORAL if f.y < 0.26 else BLUSH, pot, 20, lit=(6,))
    for i in range(11):
        a, t = i * 2.4, 0.35 + 0.6 * (i % 4) / 3
        long = 0.62 + 0.16 * (i % 3)
        d = Vector((math.cos(a), 0, math.sin(a)))
        s = Vector((-math.sin(a), 0, math.cos(a)))
        def blade(u: float, v: float, d=d, s=s, t=t, long=long) -> Vector:
            p = d * (0.05 + t * 0.50 * v ** 1.5) + Vector((0, 0.28 + long * (v - 0.35 * t * v ** 3), 0))
            return p + s * (u - 0.5) * 0.13 * math.sin(math.pi * min(1, 0.10 + 0.9 * v)) ** 0.8 + Vector((0, 0.02 * abs(u - 0.5), 0))
        k.grid(blade, 2, 6, lambda p, f: mix(C("3f7a55"), C("8fbf74"), (p.y - 0.35) / 0.7), pot)
    # seen in the mirror only
    z0, z1, x = 1.2, 3.1, RIGHT - 0.12
    def cloth(u: float, v: float) -> Vector:
        a = u * 13 * math.tau
        return Vector((x + (0.03 + 0.02 * (1 - v)) * math.sin(a), 0.04 + 2.2 * v, z0 + (z1 - z0) * u))
    k.grid(cloth, 65, 4, lambda p, f: mix(times(SAND, 0.55), mix(SAND, SAGE, 0.25), 0.3 + 0.3 * f.y / 2 + 6 * (x - p.x)), form=0.3)
    k.tube([(x, 2.27, z0 - 0.1), (x, 2.27, z1 + 0.1)], 0.02, GOLD, 8, mat="Metal")


def build(k: Kit) -> list:
    k.lamps.append(((WINDOW[0], WINDOW[1] - 0.1, BACK + 0.75), (0.75, 0.72, 0.62), 0.55, 0.25))
    k.lamps.append(((0.1, 2.75, 0.9), (1.0, 0.84, 0.62), 2.0, 0.42))
    k.group = "Room"
    floor(k)
    walls(k)
    window(k)
    shelf(k)
    curtain(k)
    podium(k)
    rug(k)
    right_wall(k)
    bunting(k, Vector((0.62, 2.98, BACK + 0.10)), Vector((2.35, 3.02, BACK + 0.10)), 0.20, 9, 0.17, (CORAL, TEAL, MUSTARD, CREAM, ROSE))
    bunting(k, Vector((2.35, 3.02, BACK + 0.10)), Vector((4.12, 2.86, BACK + 0.10)), 0.20, 9, 0.17, (TEAL, MUSTARD, CREAM, ROSE, CORAL))
    k.group = "Ceiling"
    ceiling(k)
    k.group = "Goods"
    left_side(k)
    right_side(k)
    for i in range(8):
        hat_stand(k, i)
    hung_lights(k)
    k.group = "MirrorFrame"
    mirror(k)
    return k.finish()


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="assets/clothes/shop-room.glb")
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args(argv)
    if a.draft:
        shop_kit.AO_RAYS = 10
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k = Kit()
    obs = build(k)
    path = os.path.abspath(a.out)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_texcoords=False, export_normals=True,
                              export_vertex_color="MATERIAL", export_animations=False)
    tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs}
    print("SHOP ROOM", path, os.path.getsize(path), "bytes,", sum(tris.values()), "triangles", tris)


if __name__ == "__main__":
    main()
