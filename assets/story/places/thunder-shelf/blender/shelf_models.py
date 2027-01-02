"""Builds Thunder Shelf's own models in headless Blender as assets/story/places/thunder-shelf/<name>.glb.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P assets/story/places/thunder-shelf/blender/shelf_models.py -- \
      --out assets/story/places/thunder-shelf --blend-dir <scratch folder> [--only wind-stone,cloud]

Then lantern-hollow/blender/imports.sh gives each its .import (the town pieces' import: vertex colours, "Glow", "Glass").
Shapes and colours are our own. Origins are at the middle on the ground. Rocks that float in a storm: cliffs of six-sided
stone pillars, amber lightning caught in crystals, trees and flowers the wind has combed. Each model has its budget.
- isle-0 ... isle-5: each isle's cliffs, to the rim the game walks on (isle_kit.py reads the "isles" key of place.gd).
- wind-stone: a carved stone with a wheel the wind turns (its "Rotor") beside a ring of stone on the ground (its "Ring"
  lights up; scripts/story/wind_stones.gd). The way it blows is its model's north.
- wind-ring: the ring alone, where the wind sets the tamer down.
- cloud: one bank of the storm (drawn many times in its own shader, scripts/story/storm_clouds.gd).
"""

import math
import os
import random
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../../../scripts/story/blender"))
import rock_kit  # noqa: E402
from isle_kit import around, isles, rim  # noqa: E402
from hearth_kit import GLOW, Model, args, at, colour, export, tris  # noqa: E402

STONE = ["7a759a", "6c688e", "8882a2"]
STONE_TOP = "a8a3b4"
STONE_LOW = "443c66"
BARK = "5a4a58"
LEAF = ["3f8f86", "57a892", "2f7478"]
AMBER = "ffb62e"
SPARK = "ffe45c"
SKY = "49e0ff"
CREAM = "f3ead6"
COTTON = ["f6f0ff", "e4dcfa", "fff6ec"]
ROPE = "c98f5a"
RED = "e8603c"
TEAL = "2fb5a8"
GOLD = "e8b23a"

rock_kit.Rock.share = (0.5, 1.0)    # the leaves are on the right half of slate's sheet
LEAVES = (0.5, 1.0, 0.0, 1.0)
FACE_SHARE = rock_kit.FACE / rock_kit.SIDE    # one column's face, for the wind trees' bark
ISLES = isles(os.path.join(HERE, "../place.gd"))


# The isles' grass, where it runs out over the stone.
GRASS = "2a5a50"


def pillar(m: Model, x: float, z: float, wide: float, top: float, long: float, tone: str, turn: float, cap: str = STONE_TOP, seen: tuple | None = None, tilt: float = 0.06, sides: int = 6, low_at: float | None = None, grass: bool = False, open_: bool = False) -> None:
    """A six-sided stone pillar hanging from `top`, its underside broken to a point. `seen`: the way (x, z) it is looked at
    from (a cliff's outside): the sides that face the rock are left out. `low_at`: the height at which it is all in the dark.
    `grass`: the ground's grass runs out over its inner edge. `open_`: its top lies under the ground, so it needs none."""
    r = rock_kit.Rock(int(abs(x * 131 + z * 71 + top * 17 + long * 7) * 100) & 0xFFFF)
    r.column(x, z, wide, top - long * 0.72, top, (STONE_LOW, tone, cap), turn, sides, tilt, seen=seen, point=long * 0.28, low_at=low_at, cap=not open_, worn=0.0 if open_ else 0.05,
             grass=(colour(GRASS), 0.0, 0.0) if grass else None)
    r.into(m)


def crystal(m: Model, foot: tuple, tip: tuple, wide: float, tone: str, slot: int = GLOW, sides: int = 5) -> None:
    """A crystal from `foot` to its point `tip`."""
    a, b = at(*foot), at(*tip)
    way = b - a
    bm = bmesh.new()
    side = way.orthogonal().normalized()
    up = way.normalized().cross(side)
    rings = []
    for t, r in ((0.0, 0.62), (0.62, 1.0), ):
        rings.append([bm.verts.new(a + way * t + (side * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)) * wide * r) for k in range(sides)])
    end = bm.verts.new(b)
    bm.faces.new(rings[0])
    for k in range(sides):
        n = (k + 1) % sides
        bm.faces.new((rings[0][k], rings[0][n], rings[1][n], rings[1][k]))
        bm.faces.new((rings[1][k], rings[1][n], end))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m.add(bm, tone, slot)


def isle(number: int) -> list:
    """The cliffs of isle `number`: a ring of pillars at its rim, thick and thin, some broken off low; a longer one under it, the
    rock's root in hanging pillars, and lightning caught in crystals below."""
    m = Model("Isle%d" % number, seed=100 + number)
    it = ISLES[number]
    rng = random.Random(100 + number)
    deep = 2.2 + 0.55 * min(it[2], it[3])
    low = -deep * 0.85
    for k, a in enumerate(around(it, 0.76)):
        x, z = rim(it, a, 0.2)
        thick = (0.46, 0.6, 0.5, 0.42, 0.56)[k % 5] * rng.uniform(0.94, 1.08)
        top = rng.choice((0.03, 0.05, 0.07, 0.1, 0.12)) if k % 5 else 0.15
        # Its top is nearly level and never under the lawn: that leaves a jagged line, or a dark slot below the turf.
        pillar(m, x, z, thick, top, rng.uniform(1.0, 2.9), STONE[k % 3], rng.uniform(0, 1), seen=(x, z), low_at=low, grass=True, tilt=0.03)
        # Stumps that stand out from the cliff, lower down.
        if k % 6 == 3:
            x, z = rim(it, a + 0.03, -0.1)
            pillar(m, x, z, rng.uniform(0.3, 0.38), rng.uniform(-0.95, -0.5), rng.uniform(1.0, 1.8), STONE[(k + 1) % 3], rng.uniform(0, 1), seen=(x, z), low_at=low, tilt=0.16)
    for k, a in enumerate(around(it, 1.25, 1.1)):
        x, z = rim(it, a, 1.1)
        pillar(m, x, z, rng.uniform(0.7, 0.9), -0.6, rng.uniform(2.4, 0.62 * deep + 1.9), STONE[(k + 1) % 3], rng.uniform(0, 1), seen=(x, z), low_at=low, open_=True)
    # A dark heart behind them, so that no gap between two shows the sky on the other side.
    core = rock_kit.Rock(300 + number)
    dark = colour(STONE_LOW)
    for k in range(14):
        a, b = 2 * math.pi * k / 14, 2 * math.pi * (k + 1) / 14
        (ax, az), (bx, bz), (cx, cz), (dx, dz) = rim(it, a, 0.5), rim(it, b, 0.5), rim(it, b, 0.72), rim(it, a, 0.72)
        out = at(math.cos((a + b) / 2), -0.2, math.sin((a + b) / 2))
        core._out([at(ax, -0.1, az), at(bx, -0.1, bz), at(cx, -2.3, cz), at(dx, -2.3, dz)], [rock_kit.times(dark, 0.6)] * 2 + [rock_kit.times(dark, 0.45)] * 2, [out] * 4,
                  [(0.02, 0.1), (0.17, 0.1), (0.17, 0.5), (0.02, 0.5)])
    core.into(m)
    # The root: thick pillars that hang down in the middle, the longest in its heart.
    for k in range(9):
        a, far = 2.4 * k, 0.0 if k == 0 else (0.34 if k < 4 else 0.62)
        x, z = rim(it, a)
        x, z = x * far, z * far
        pillar(m, x, z, 0.26 * min(it[2], it[3]) * rng.uniform(0.9, 1.1), -1.0, deep * (1.15 - 0.75 * far) * rng.uniform(0.9, 1.1), STONE[k % 3], rng.uniform(0, 1), low_at=low, sides=6, open_=True)
    for k in range(5):
        a = 2 * math.pi * k / 5 + rng.uniform(-0.4, 0.4)
        x, z = rim(it, a, 0.5)
        y = -rng.uniform(1.0, 1.9)
        for j in range(3):
            lean = rng.uniform(-0.5, 0.5)
            tip = (x * 1.06 + math.cos(a + lean) * 0.4, y - rng.uniform(0.7, 1.3), z * 1.06 + math.sin(a + lean) * 0.4)
            crystal(m, (x + 0.2 * j * math.sin(a), y, z - 0.2 * j * math.cos(a)), tip, rng.uniform(0.1, 0.17), AMBER if (k + j) % 3 else SPARK)
    return [rock_kit.finish(m, reach=0.7, ground=False)]


def ring(m: Model) -> None:
    """The stone ring on the ground: a round of low slabs."""
    for k in range(12):
        a = 2 * math.pi * k / 12
        m.turned(-math.degrees(a), (0.0, 0.0, 0.0), lambda k=k: m.box((1.16, 0.04, 0.0), (0.36, 0.14 + 0.03 * (k % 2), 0.52), STONE[k % 3] if k % 3 else STONE_TOP, 0.04))
    rock_kit.clad(m, seed=3)


def swirl(name: str) -> bpy.types.Object:
    """The three-armed wind sign that lights up inside the ring, flat on the ground."""
    s = Model(name, seed=6)
    for arm in range(3):
        turn = 2 * math.pi * arm / 3
        last = None
        for j in range(9):
            t = j / 8.0
            a = turn + t * 2.5
            r = 0.1 + 0.74 * t
            w = 0.125 * (1.0 - t * 0.55)
            row = ((math.cos(a) * (r - w), 0.05, math.sin(a) * (r - w)), (math.cos(a) * (r + w), 0.05, math.sin(a) * (r + w)))
            if last is not None:
                s.quad_slab([last[0], last[1], row[1], row[0]], 0.03, "ffffff", GLOW)
            last = row
    s.cylinder((0.0, 0.05, 0.0), 0.14, 0.035, "ffffff", sides=10, slot=GLOW, smooth=False)
    ob = s.finish()
    ob.data.materials[0].name = "Wind"  # lit by wind_stones.gd, not with the lamps (DayCycle)
    return ob


def wind_ring() -> list:
    m = Model("WindRing", seed=5)
    ring(m)
    return [rock_kit.finish(m, reach=0.4), swirl("Swirl")]


STONE_AT = (1.75, 0.0, -0.55)
HUB = 2.45


def wind_stone() -> list:
    m = Model("WindStone", seed=4)
    ring(m)
    x, _, z = STONE_AT
    for k, (y, w, d, h, tone) in enumerate(((0.16, 0.92, 0.78, 0.34, STONE[1]), (0.44, 0.72, 0.6, 0.3, STONE_TOP), (1.35, 0.56, 0.46, 1.6, STONE[0]), (2.24, 0.7, 0.58, 0.24, STONE_TOP), (2.62, 0.5, 0.42, 0.56, STONE[2]))):
        m.box((x, y, z), (w, h, d), tone, 0.07)
        rock_kit.clad(m, -1, seed=int(y * 100))
    # A band of gold and three small sails round its neck, the wind sign cut on its front and back.
    m.box((x, 2.02, z), (0.62, 0.1, 0.52), GOLD, 0.02)
    for side in (-1, 1):
        for k in range(3):
            m.ball((x, 0.95 + 0.36 * k, z + side * 0.235), 0.095, SKY, (1.0, 1.0, 0.35), 8, slot=GLOW)
    m.rod((x, HUB, z - 0.5), (x, HUB, z + 0.42), 0.06, GOLD, 8)
    m.cylinder((x, 2.9, z), 0.27, 0.34, RED, top=0.02, sides=4)
    r = Model("Rotor", seed=8)
    r.ball((0.0, 0.0, 0.0), 0.15, GOLD, (1.0, 1.0, 0.8), 10)
    for k in range(5):
        a = 2 * math.pi * k / 5
        c, n = math.cos(a), math.sin(a)

        def spot(far: float, across: float, out: float) -> tuple:
            return (c * far - n * across, n * far + c * across, out)
        tone = [CREAM, TEAL, CREAM, RED, TEAL][k]
        bm = bmesh.new()
        front = [spot(0.12, -0.05, 0.02), spot(0.5, -0.1, 0.05), spot(0.98, -0.02, 0.02), spot(0.92, 0.3, -0.12), spot(0.5, 0.36, -0.15), spot(0.14, 0.1, -0.04)]
        for lift, flip in ((0.015, False), (-0.015, True)):
            verts = [bm.verts.new(at(p[0], p[1], p[2] + lift)) for p in front]
            for q in ((0, 1, 5), (1, 4, 5), (1, 2, 3), (1, 3, 4)):
                tri = [verts[i] for i in q]
                bm.faces.new(tri[::-1] if flip else tri)
        r.add(bm, tone)
        r.rod(spot(0.1, 0.0, 0.0), spot(0.98, -0.02, 0.0), 0.025, GOLD, 4)
    rock_kit.plain(r)
    rotor = r.finish()
    rotor.location = at(x, HUB, z + 0.5)
    return [rock_kit.finish(m, reach=0.5), swirl("Swirl"), rotor]


def cloud() -> list:
    """A heaped storm cloud, 10 m along x: round puffs piled on each other, painted by its shader (white here)."""
    m = Model("Cloud", seed=1)
    rng = random.Random(31)
    for x, y, z, r, detail in ((0.0, 0.9, 0.0, 2.5, 16), (-2.9, 0.4, 0.2, 2.0, 14), (3.0, 0.5, -0.1, 2.1, 14), (-1.3, 2.7, 0.0, 1.75, 14), (1.4, 2.5, 0.1, 1.6, 12), (0.0, 3.9, -0.1, 1.3, 12),
                               (-4.9, -0.2, 0.0, 1.4, 10), (5.0, -0.1, 0.1, 1.4, 10), (-3.1, 1.9, 0.5, 1.15, 10), (3.1, 2.0, 0.5, 1.1, 10), (0.4, 1.1, 1.6, 1.45, 10)):
        m.ball((x + rng.uniform(-0.1, 0.1), y, z), r, "ffffff", (1.0, 0.92, 0.9), detail, floor=-1.3)
    for ob in m.parts:  # Its north is never seen (storm_clouds.gd turns its south to the place).
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y > 0.45 or f.normal.z < -0.9], context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
    return [m.finish()]


def storm_spire() -> list:
    """The great crystal lightning has built behind the guardian's floor: 7 m tall, pillars of stone at its foot."""
    m = Model("StormSpire", seed=21)
    rng = random.Random(21)
    for k in range(26):
        a, r = 2.4 * k, 0.5 + 0.13 * k
        tall = max(3.0 - 0.1 * k + rng.uniform(-0.3, 0.4), 0.25)
        pillar(m, math.cos(a) * r * 1.25, math.sin(a) * r * 0.62, rng.uniform(0.38, 0.5), tall, tall + 0.4, STONE[k % 3], rng.uniform(0, 1))
    for foot, tip, wide, tone in (((0.0, 1.8, 0.0), (0.25, 7.4, -0.1), 0.72, SPARK), ((-0.7, 1.6, 0.1), (-1.9, 5.6, 0.0), 0.44, AMBER), ((0.8, 1.5, 0.0), (2.1, 5.1, 0.2), 0.42, AMBER),
                                  ((-0.2, 1.8, 0.4), (-0.6, 4.4, 1.3), 0.3, SPARK), ((1.6, 1.0, 0.3), (3.0, 3.1, 0.5), 0.26, SPARK), ((-1.7, 1.0, 0.2), (-3.2, 3.3, 0.4), 0.27, SPARK), ((0.4, 1.6, 0.5), (1.0, 3.6, 1.4), 0.22, AMBER)):
        crystal(m, foot, tip, wide, tone, sides=6)
    return [rock_kit.finish(m)]


def storm_crystal() -> list:
    """Lightning caught in crystals on the ground."""
    m = Model("StormCrystal", seed=22)
    rng = random.Random(22)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        pillar(m, math.cos(a) * 0.42, math.sin(a) * 0.36, 0.26, rng.uniform(0.14, 0.34), 0.5, STONE[k % 3], a)
    for x, z, tx, tz, tall, wide, tone in ((0.0, 0.0, 0.08, -0.05, 1.25, 0.2, SPARK), (0.26, 0.05, 0.5, 0.12, 0.85, 0.14, AMBER), (-0.24, 0.08, -0.48, 0.2, 0.78, 0.13, AMBER), (0.05, -0.24, 0.1, -0.5, 0.62, 0.11, SPARK), (-0.05, 0.26, -0.1, 0.5, 0.5, 0.1, SPARK)):
        crystal(m, (x, 0.1, z), (tx, tall, tz), wide, tone)
    return [rock_kit.finish(m)]


def pillars() -> list:
    """Stone pillars standing in steps."""
    m = Model("Pillars", seed=23)
    rng = random.Random(23)
    for k, (x, z, tall) in enumerate(((0.0, 0.0, 1.5), (0.62, 0.2, 1.05), (-0.58, 0.22, 1.2), (0.05, 0.66, 0.6), (-0.3, -0.58, 0.85), (0.52, -0.46, 1.32), (1.12, -0.12, 0.42), (-1.1, -0.1, 0.5), (-0.62, 0.86, 0.26))):
        pillar(m, x, z, 0.37, tall, tall + 0.3, STONE[k % 3], 0.1 * rng.random())
    return [rock_kit.finish(m)]


def wind_tree() -> list:
    """A tree the wind has combed to one side (its leaves stream to the east), 3.6 m tall."""
    m = Model("WindTree", seed=24)
    rng = random.Random(24)
    points = [(0.0, -0.1, 0.0), (-0.12, 0.8, 0.05), (0.05, 1.6, 0.0), (0.5, 2.3, -0.05), (1.15, 2.75, 0.0)]
    r = rock_kit.Rock(24)
    bark = ("3a2f3e", BARK, "8a7686")
    r.tube([(0.0, -0.15, 0.0), (-0.05, 0.25, 0.02)] + points[1:], [0.34, 0.23, 0.19, 0.155, 0.12, 0.08], bark, 8, (0.0, FACE_SHARE), 1.6, 1, 0.08, end=False)
    r.tube([points[2], (0.42, 1.72, 0.26), (0.75, 1.8, 0.5)], [0.1, 0.08, 0.05], bark, 6, (0.0, FACE_SHARE), 1.6, 1, 0.0, end=False, foot_dark=0.0)
    r.tube([points[3], (0.58, 2.7, -0.2), (0.6, 3.05, -0.35)], [0.09, 0.07, 0.05], bark, 6, (0.0, FACE_SHARE), 1.6, 1, 0.0, end=False, foot_dark=0.0)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        r.tube([(0.0, 0.2, 0.0), (math.cos(a) * 0.3, 0.05, math.sin(a) * 0.3), (math.cos(a + 0.2) * 0.62, -0.06, math.sin(a + 0.2) * 0.62)], [0.12, 0.08, 0.03], bark, 5, (0.0, FACE_SHARE), 1.6, end=False)
    r.into(m)
    for k, (x, y, z, size, long) in enumerate(((1.35, 2.9, 0.0, 0.62, 1.9), (0.75, 3.25, -0.3, 0.55, 1.8), (1.05, 1.95, 0.55, 0.42, 1.8), (2.1, 2.75, 0.15, 0.5, 1.9), (1.7, 3.3, 0.2, 0.42, 1.9), (0.4, 2.75, 0.3, 0.42, 1.7))):
        rock_kit.crown(m, (x, y, z), (size * 1.1, size * 0.72, size * 1.12), ("1f5560", LEAF[int(size * 100) % 3], "a4dcae"), 240 + k, LEAVES, 1.8, 2, 0.12, long - 0.9)
    return [rock_kit.finish(m, deep=0.4, reach=0.7)]


def paint_up(m: Model, part: int, light: str) -> None:
    """Paints a part's faces that look up lighter."""
    me = m.parts[part].data
    pale = colour(light)
    attr = me.color_attributes["Color"]
    for poly in me.polygons:
        t = min(max(poly.normal.z * 0.8 + 0.1, 0.0), 1.0) * 0.75
        for k in poly.loop_indices:
            c = attr.data[k].color
            attr.data[k].color = [c[i] + (pale[i] - c[i]) * t for i in range(3)] + [1.0]


def cloud_flowers() -> list:
    """Flowers like tufts of cloud on bent stalks, a spark in some."""
    m = Model("CloudFlowers", seed=25)
    rng = random.Random(25)
    for k in range(7):
        a, r = 2.4 * k, 0.1 + 0.1 * k
        x, z = math.cos(a) * r, math.sin(a) * r
        tall = rng.uniform(0.32, 0.62)
        top = (x + 0.16, tall, z)
        m.rod((x, -0.03, z), (x + 0.03, tall * 0.6, z), 0.018, LEAF[1], 3)
        m.rod((x + 0.03, tall * 0.6, z), top, 0.016, LEAF[1], 3)
        size = rng.uniform(0.085, 0.13)
        if k % 3 == 0:
            m.ball(top, size * 0.95, SPARK if k % 2 else SKY, detail=6, slot=GLOW)
        else:
            m.ball(top, size, COTTON[k % 3], (1.25, 0.9, 1.1), 6, lumpy=0.12)
            m.ball((top[0] + size * 0.9, top[1] + 0.01, top[2]), size * 0.66, COTTON[(k + 1) % 3], (1.2, 0.9, 1.0), 5)
    return [m.finish()]


def wind_flags() -> list:
    """A bent pole with small bright flags streaming from its rope (to the east)."""
    m = Model("WindFlags", seed=26)
    m.rod((0.0, -0.1, 0.0), (0.12, 1.5, 0.0), 0.055, BARK, 7)
    m.rod((0.12, 1.5, 0.0), (0.42, 2.7, 0.0), 0.045, BARK, 7)
    m.ball((0.42, 2.74, 0.0), 0.09, GOLD, detail=8)
    for k in range(4):
        y = 2.5 - 0.36 * k
        x = 0.36 - 0.075 * k
        long = 0.85 - 0.08 * k
        tone = [RED, CREAM, TEAL, GOLD][k]
        last = None
        for j in range(5):
            t = j / 4.0
            w = 0.13 * (1.0 - t)
            mid = (x + long * t, y + 0.07 * math.sin(t * 5.0 + k), 0.09 * math.sin(t * 6.0 + k * 1.7))
            row = ((mid[0], mid[1] + w + 0.004, mid[2]), (mid[0], mid[1] - w - 0.004, mid[2]))
            if last is not None:
                bm = bmesh.new()
                for lift in (0.006, -0.006):
                    v = [bm.verts.new(at(p[0], p[1], p[2] + lift)) for p in (last[0], last[1], row[1], row[0])]
                    bm.faces.new(v if lift > 0 else v[::-1])
                m.add(bm, tone)
            last = row
    for k in range(4):
        a = 2 * math.pi * k / 4
        m.ball((math.cos(a) * 0.16, 0.0, math.sin(a) * 0.16), 0.14, STONE[k % 3], (1.1, 0.8, 1.0), 6)
    rock_kit.plain(m)
    return [m.finish()]


def drift_rocks() -> list:
    """Small rocks that float round, crystals in some."""
    m = Model("DriftRocks", seed=27)
    rng = random.Random(27)
    for k in range(9):
        a, r = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2), rng.uniform(4.2, 7.6)
        x, y, z = math.cos(a) * r, rng.uniform(-2.6, 1.6), math.sin(a) * r
        size = rng.uniform(0.25, 0.62)
        for j in range(3):
            pillar(m, x + math.cos(2.1 * j) * size * 0.62, z + math.sin(2.1 * j) * size * 0.62, size * 0.62, y + 0.12 * j, size * rng.uniform(1.6, 2.6), STONE[(k + j) % 3], a + j)
        if k % 2 == 0:
            crystal(m, (x, y - size, z), (x + 0.1, y - size * 3.4, z), size * 0.3, AMBER if k % 4 else SPARK)
    return [rock_kit.finish(m, ground=False)]


MODELS = {"wind-stone": (wind_stone, 1700), "wind-ring": (wind_ring, 900), "cloud": (cloud, 1400), "storm-spire": (storm_spire, 1200), "storm-crystal": (storm_crystal, 300),
          "pillars": (pillars, 400), "wind-tree": (wind_tree, 1000), "cloud-flowers": (cloud_flowers, 900), "wind-flags": (wind_flags, 500), "drift-rocks": (drift_rocks, 1100)}
for n in range(len(ISLES)):
    MODELS["isle-%d" % n] = (lambda n=n: isle(n), 4000)


def main() -> None:
    a = args()
    wanted = [n for n in a.only.split(",") if n] or list(MODELS)
    for name in wanted:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build, budget = MODELS[name]
        obs = build()
        total = sum(tris(ob) for ob in obs)
        print("%s: %d triangles of %d" % (name, total, budget))
        if total > budget:
            raise SystemExit("%s: %d triangles, over its %d" % (name, total, budget))
        export(obs, os.path.join(a.out, name + ".glb"), os.path.join(a.blend_dir, name + ".blend"))


main()
