"""Builds the Star Garden's own models in headless Blender as assets/story/places/star-garden/<name>.glb.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P assets/story/places/star-garden/blender/garden_models.py -- \
      --out assets/story/places/star-garden --blend-dir <scratch folder> [--only isle-0,moon-tree]

Then lantern-hollow/blender/imports.sh gives each its .import (the town pieces' import: vertex colours, "Glow", "Glass").
Shapes and colours are our own. Origins are at the middle on the ground. A garden among the stars: pale marble edged with
gold, midnight-blue rock hanging under it, white trees, flowers that shine. The isles' rims come from the place's own
table (scripts/story/blender/isle_kit.py). Each model has its triangle budget.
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

MARBLE = ["e9e4f2", "dcd5ea", "f4f0f8"]
MARBLE_LOW = "8f8ab8"
GOLD = "efbd4b"
ROCK = ["47498c", "3e3f7e", "53569e"]
ROCK_TOP = "8f93d2"
ROCK_LOW = "2e2660"
# build_stone_paint.py's NIGHT, and where its marble lies up the picture.
NIGHT = 0.62
MARBLE_UP = (0.755, 1.0)
BARK = "efe9f0"
LEAF = ["2f9a78", "45b586", "288a78"]
BLOOM = ["ff9ed2", "ff82bc", "f58ae0"]
STAR = "ffc94a"
CYAN = "4fe3ff"
PINK = "ff7fd0"
MINT = "6cffcf"
VIOLET = "a98bff"
BRASS = "d79a44"

rock_kit.Rock.share = (1.0, 0.5)    # the blossom is on the lower half of night's sheet
BLOSSOM = (0.0, 1.0, 0.0, 0.5)
ISLES = isles(os.path.join(HERE, "../place.gd"))


def shade(m: Model, start: int, low: str, top: float, foot: float, light: str | None = None) -> None:
    """Paints the parts from `start` on darker from height `top` down to `foot`, `light` where they look up."""
    a = colour(low)
    b = colour(light) if light else None
    for ob in m.parts[start:]:
        me = ob.data
        attr = me.color_attributes["Color"]
        for poly in me.polygons:
            up = max(poly.normal.z, 0.0) ** 2 * 0.7 if b else 0.0
            for k in poly.loop_indices:
                z = me.vertices[me.loops[k].vertex_index].co.z
                t = min(max((top - z) / (top - foot), 0.0), 1.0)
                own = attr.data[k].color
                attr.data[k].color = [((own[c] * (1 - up) + (b[c] * up if b else 0.0)) * (1.0 - t) + a[c] * t) for c in range(3)] + [1.0]


def crystal(m: Model, foot: tuple, tip: tuple, wide: float, tone: str, slot: int = GLOW, sides: int = 5) -> None:
    a, b = at(*foot), at(*tip)
    way = b - a
    bm = bmesh.new()
    side = way.orthogonal().normalized()
    up = way.normalized().cross(side)
    rings = []
    for t, r in ((0.0, 0.62), (0.62, 1.0)):
        rings.append([bm.verts.new(a + way * t + (side * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)) * wide * r) for k in range(sides)])
    end = bm.verts.new(b)
    bm.faces.new(rings[0])
    for k in range(sides):
        n = (k + 1) % sides
        bm.faces.new((rings[0][k], rings[0][n], rings[1][n], rings[1][k]))
        bm.faces.new((rings[1][k], rings[1][n], end))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m.add(bm, tone, slot)


def star_shape(m: Model, middle: tuple, size: float, tone: str, thick: float = 0.36, slot: int = GLOW, upright: bool = True, points: int = 5, turn: float = 0.0) -> None:
    """A plump star; upright, facing north and south, or lying flat."""
    bm = bmesh.new()
    x, y, z = middle

    def spot(a: float, r: float, d: float) -> tuple:
        u, v = math.sin(a + turn) * r, math.cos(a + turn) * r
        return at(x + u, y + v, z + d) if upright else at(x + u, y + d, z - v)
    front, back = bm.verts.new(spot(0, 0, thick * size)), bm.verts.new(spot(0, 0, -thick * size))
    line = [bm.verts.new(spot(math.pi * k / points, size * (1.0 if k % 2 == 0 else 0.52), 0.0)) for k in range(points * 2)]
    for k in range(points * 2):
        n = (k + 1) % (points * 2)
        bm.faces.new((front, line[k], line[n]))
        bm.faces.new((back, line[n], line[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m.add(bm, tone, slot)


def isle(number: int) -> list:
    """What hangs under isle `number`: a low marble edge with gold studs round its rim, a root of midnight rock in broken
    steps, crystals that shine under it."""
    m = Model("Isle%d" % number, seed=200 + number)
    it = ISLES[number]
    rng = random.Random(200 + number)
    deep = 2.6 + 0.6 * min(it[2], it[3])
    # The edge: flat blocks that follow the rim.
    angles = around(it, 1.0)
    for k, a in enumerate(angles):
        b = angles[(k + 1) % len(angles)] + (2 * math.pi if k == len(angles) - 1 else 0.0)
        gap = (b - a) * 0.03
        bm = bmesh.new()
        spots = [rim(it, a + gap, 0.34), rim(it, b - gap, 0.34), rim(it, b - gap, -0.12), rim(it, a + gap, -0.12)]
        high = 0.05 if k % 6 else 0.08
        lip = [rim(it, b - gap, -0.05), rim(it, a + gap, -0.05)]
        top = [bm.verts.new(at(x, high, z)) for x, z in spots[:2] + lip]
        worn = [None, None] + [bm.verts.new(at(x, high - 0.07, z)) for x, z in spots[2:]]
        low = [bm.verts.new(at(x, -0.42, z)) for x, z in spots]
        bm.faces.new(top)
        for s in (1, 2, 3):
            n = (s + 1) % 4
            up_s, up_n = worn[s] or top[s], worn[n] or top[n]
            bm.faces.new((low[s], low[n], up_n, up_s) if worn[s] is None or worn[n] is not None else (low[s], low[n], up_n, up_s))
        bm.faces.new((worn[2], worn[3], top[3], top[2]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if top[0].link_faces and sum(f.normal.z for f in bm.faces if len([v for v in f.verts if v in top]) == 4) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        m.add(bm, MARBLE[k % 3])
        if k % 6 == 0:
            x, z = rim(it, (a + b) / 2, 0.1)
            m.ball((x, 0.1, z), 0.09, GOLD, (1.0, 0.7, 1.0), 6)
            m.parts[-1]["gold"] = 1
    rock_kit.lay(m, 0, None, number, 2.6, up=MARBLE_UP)
    for ob in [part for part in m.parts if part.get("gold")]:
        ob["rock"] = 0
    # The root: great splinters of midnight rock that hang close together, the longest in its heart.
    r = rock_kit.Rock(200 + number)
    tones = [rock_kit.times(colour(c), 1.0 / NIGHT) for c in (ROCK_LOW, ROCK[number % 3], ROCK_TOP)]
    for count, less, long, wide, first in ((13, 0.13, (0.3, 0.55), 0.2, 0.0), (8, 0.4, (0.62, 0.86), 0.27, 0.3), (1, 1.0, (1.12, 1.12), 0.36, 0.0)):
        for k in range(count):
            a = 2 * math.pi * (k + first + rng.uniform(-0.15, 0.15)) / count
            x, z = rim(it, a)
            x, z = x * (1.0 - less), z * (1.0 - less)
            reach = wide * (it[2] + it[3]) / 2 * rng.uniform(0.9, 1.15)
            tall = deep * rng.uniform(*long)
            sides = 5
            bm = bmesh.new()
            turn = rng.uniform(0, 6.28)
            rows = []
            for t, w in ((0.0, 1.0), (0.42, rng.uniform(0.72, 0.9))):
                rows.append([bm.verts.new(at(x + math.cos(turn + 2 * math.pi * s / sides) * reach * w * rng.uniform(0.86, 1.1), -0.22 - tall * t * rng.uniform(0.8, 1.2), z + math.sin(turn + 2 * math.pi * s / sides) * reach * w * rng.uniform(0.86, 1.1))) for s in range(sides)])
            # It starts well inside the marble edge and swells out under it, never through it.
            for row, keep in ((rows[0], 0.3), (rows[1], 0.02)):
                for v in row:
                    px, pz = v.co.x, -v.co.y
                    ex, ez = rim(it, math.atan2(pz / it[3], px / it[2]), keep)
                    over = math.hypot(px, pz) / math.hypot(ex, ez)
                    if over > 1.0:
                        v.co.x, v.co.y = px / over, -pz / over
            for v in rows[1]:
                v.co.z = min(v.co.z, -0.62)
            tip = bm.verts.new(at(x * 0.86 + rng.uniform(-0.2, 0.2), -0.22 - tall, z * 0.86 + rng.uniform(-0.2, 0.2)))
            for s in range(sides):
                n = (s + 1) % sides
                bm.faces.new((rows[0][s], rows[1][s], rows[1][n], rows[0][n]))
                bm.faces.new((rows[1][s], tip, rows[1][n]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.normal_update()
            if sum(f.normal.dot(f.calc_center_median() - at(x, -0.22 - tall * 0.3, z)) for f in bm.faces) < 0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces)
                bm.normal_update()
            # What looks at the rock's own heart is never seen.
            if count > 1:
                gone = [f for f in bm.faces if f.normal.dot(at(x, 0.0, z).normalized()) < -0.45]
                bmesh.ops.delete(bm, geom=gone, context="FACES")
            r.take(bm, tones, 5.2, (0.0, 0.74), -0.22 - tall, tall, None, 0.12)
    # The dark heart behind the splinters: no sky shows between two of them.
    for k in range(9):
        a, b = 2 * math.pi * k / 9, 2 * math.pi * (k + 1) / 9
        (ax, az), (bx, bz), (cx, cz), (dx, dz) = rim(it, a, 0.3), rim(it, b, 0.3), [q * 0.84 for q in rim(it, b)], [q * 0.84 for q in rim(it, a)]
        out = at(math.cos((a + b) / 2), -0.3, math.sin((a + b) / 2))
        r._out([at(ax, -0.1, az), at(bx, -0.1, bz), at(cx, -1.25, cz), at(dx, -1.25, dz)], [rock_kit.times(tones[1], 1.5)] * 4, [out] * 4, [(k / 6, 0.1), ((k + 1) / 6, 0.1), ((k + 1) / 6, 0.4), (k / 6, 0.4)])
    r.into(m)
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
        t = rng.uniform(0.18, 0.5)
        x, z = rim(it, a)
        keep = 1.0 - t * 0.62
        foot = (x * keep, -deep * t + 0.1, z * keep)
        long = rng.uniform(1.0, 1.9)
        crystal(m, foot, (foot[0] * 1.12, foot[1] - long, foot[2] * 1.12), rng.uniform(0.14, 0.24), (CYAN, VIOLET, PINK)[k % 3])
    return [rock_kit.finish(m, ground=False, tint=(0.9, 0.9, 1.1))]


def falling_star() -> list:
    m = Model("FallingStar", seed=5)
    star_shape(m, (0.0, 0.0, 0.0), 0.62, STAR, 0.4)
    return [m.finish()]


def moon_tree() -> list:
    """A white tree 4 m tall, its blossom in round clouds, small lights hanging from it."""
    m = Model("MoonTree", seed=24)
    rng = random.Random(24)
    points = [(0.0, -0.1, 0.0), (0.05, 0.3, 0.01), (0.12, 0.8, 0.03), (-0.06, 1.6, -0.04), (0.06, 2.5, 0.0)]
    wood = ("b9b2cc", BARK, "ffffff")
    marble = rock_kit.Rock(24)
    marble.tube(points, [0.3, 0.21, 0.18, 0.14, 0.09], wood, 7, (0.0, 0.0), 1.0, 1, 0.06, end=False)
    clumps = ((0.0, 3.2, 0.0, 0.98, 0), (0.95, 2.6, 0.25, 0.72, 1), (-0.9, 2.75, -0.1, 0.76, 2), (0.15, 2.55, 0.8, 0.62, 0), (-0.2, 2.65, -0.85, 0.66, 1))
    for x, y, z, size, _ in clumps[1:]:
        marble.tube([(-0.05, 1.55, -0.03), (x * 0.45, 1.95 + 0.1 * size, z * 0.45), (x * 0.85, y - 0.15, z * 0.85)], [0.1, 0.075, 0.045], wood, 5, (0.0, 0.0), 1.0, end=False, foot_dark=0.0)
    marble.into(m)["rock"] = 0        # white wood: no picture on it
    for k, (x, y, z, size, tone) in enumerate(clumps):
        rock_kit.crown(m, (x, y, z), (size, size * 0.8, size), ("a868dc", BLOOM[tone], "ffe8f6"), 240 + k, BLOSSOM, 1.5, 2, 0.14)
    for k in range(7):
        a = 2.4 * k
        r = 0.6 + 0.12 * k
        x, z = math.cos(a) * r, math.sin(a) * r
        y = 1.75 + 0.1 * math.sin(k * 2.0)
        m.rod((x, y, z), (x, y + 0.55, z), 0.012, GOLD, 3)
        star_shape(m, (x, y, z), 0.12, (STAR, CYAN, PINK)[k % 3], 0.4)
    for ob in m.parts:
        ob["rock"] = ob.get("rock", 0)
    return [rock_kit.finish(m, deep=0.35)]


def star_lilies() -> list:
    """Tall flowers with stars for blooms."""
    m = Model("StarLilies", seed=25)
    rng = random.Random(25)
    for k in range(7):
        a, r = 2.4 * k, 0.12 + 0.1 * k
        x, z, tall = math.cos(a) * r, math.sin(a) * r, rng.uniform(0.55, 1.05)
        lean = (math.cos(a) * 0.14, math.sin(a) * 0.14)
        m.rod((x, -0.03, z), (x + lean[0], tall, z + lean[1]), 0.026, LEAF[k % 3], 4)
        tone = (CYAN, PINK, "fff0b8", VIOLET)[k % 4]
        star_shape(m, (x + lean[0], tall + 0.03, z + lean[1]), rng.uniform(0.17, 0.24), tone, 0.35, upright=False, turn=k * 0.7, points=6)
        m.ball((x + lean[0], tall + 0.11, z + lean[1]), 0.045, STAR, detail=5, slot=GLOW)
        for s in range(2):
            b = a + 1.5 + 3.0 * s
            m.quad_slab([(x, 0.02, z), (x + math.cos(b - 0.3) * 0.16, 0.2, z + math.sin(b - 0.3) * 0.16), (x + math.cos(b) * 0.36, 0.26, z + math.sin(b) * 0.36), (x + math.cos(b + 0.3) * 0.16, 0.2, z + math.sin(b + 0.3) * 0.16)], 0.02, LEAF[(k + s) % 3])
    return [m.finish()]


def star_bush() -> list:
    """A clipped round bush in a marble ring, little stars in its leaves."""
    m = Model("StarBush", seed=26)
    rng = random.Random(26)
    start = len(m.parts)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        v.co *= 1.0 + 0.045 * math.sin(v.co.x * 11) * math.sin(v.co.y * 11) * math.cos(v.co.z * 9)
        v.co = v.co * 0.72 + at(0.0, 0.68, 0.0)
    m.add(bm, LEAF[1])
    shade(m, start, "174a62", 1.2, 0.0, "7fe0c4")
    m.cylinder((0.0, -0.04, 0.0), 0.62, 0.2, MARBLE[1], top=0.66, sides=14)
    rock_kit.lay(m, -1, None, 6, 1.6, up=MARBLE_UP)
    for k in range(11):
        a, h = 2.4 * k, 0.4 + 0.085 * k
        r = math.sqrt(max(0.72 ** 2 - (h - 0.68) ** 2, 0.01)) * 1.03
        star_shape(m, (math.cos(a) * r, h, math.sin(a) * r), 0.085, (STAR, CYAN, PINK)[k % 3], 0.6, turn=rng.random())
    return [rock_kit.finish(m, deep=0.4)]


def marble_urn() -> list:
    """A marble urn with a fountain of small lights."""
    m = Model("MarbleUrn", seed=27)
    rng = random.Random(27)
    m.box((0.0, 0.1, 0.0), (0.7, 0.24, 0.7), MARBLE[1], 0.04)
    m.cylinder((0.0, 0.2, 0.0), 0.2, 0.26, MARBLE[0], top=0.15, sides=12)
    m.cylinder((0.0, 0.44, 0.0), 0.16, 0.42, MARBLE[2], top=0.46, sides=14)
    rock_kit.lay(m, 0, None, 5, 1.6, up=MARBLE_UP)
    m.cylinder((0.0, 0.84, 0.0), 0.5, 0.07, GOLD, top=0.5, sides=14)
    m.ball((0.0, 0.86, 0.0), 0.4, LEAF[0], (1.0, 0.55, 1.0), 9)
    for k in range(9):
        a = 2.4 * k
        far, tall = rng.uniform(0.2, 0.5), rng.uniform(1.15, 1.6)
        m.rod((math.cos(a) * 0.1, 0.95, math.sin(a) * 0.1), (math.cos(a) * far, tall, math.sin(a) * far), 0.016, LEAF[k % 3], 3)
        m.ball((math.cos(a) * far, tall, math.sin(a) * far), 0.07, (CYAN, STAR, PINK)[k % 3], detail=5, slot=GLOW)
    return [rock_kit.finish(m, deep=0.4)]


def crescent() -> list:
    """The great crescent moon behind the last island's lawn, 6 m tall in a cradle of marble, a star in its arm."""
    m = Model("Crescent", seed=28)
    bm = bmesh.new()
    count, thick = 30, 0.62
    middle = (0.0, 3.55)
    outer, inner = 2.95, 2.45
    shift = 1.05
    rows = []
    for k in range(count + 1):
        a = math.radians(38.0 + 284.0 * k / count)
        x, y = math.cos(a) * outer, math.sin(a) * outer
        # The inner line: a circle moved to the east, met from the middle of the outer one.
        dx, dy = math.cos(a), math.sin(a)
        b = dx * shift
        far = b + math.sqrt(max(b * b - shift * shift + inner * inner, 0.0))
        far = min(far, outer - 0.03)
        full = (outer - far) / (outer - (inner - shift))
        d = thick * math.sqrt(max(full, 0.0)) * 0.9 + 0.03
        ix, iy = dx * far, dy * far
        cx, cy = (x + ix) / 2, (y + iy) / 2
        rows.append([bm.verts.new(at(middle[0] + px, middle[1] + py, pz)) for px, py, pz in ((x, y, 0.0), (cx, cy, d), (ix, iy, 0.0), (cx, cy, -d))])
    for p, q in zip(rows, rows[1:]):
        for s in range(4):
            n = (s + 1) % 4
            bm.faces.new((p[s], p[n], q[n], q[s]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m.add(bm, "ffe9b0", GLOW)
    star_shape(m, (0.75, 3.75, 0.0), 0.62, STAR, 0.4)
    # The cradle.
    for k, (wide, y, deep) in enumerate(((4.6, 0.12, 2.3), (3.7, 0.36, 1.9), (2.9, 0.6, 1.5))):
        m.box((0.0, y, 0.0), (wide, 0.26, deep), MARBLE[k % 3], 0.04)
        rock_kit.lay(m, -1, None, k, 2.4, up=MARBLE_UP)
        m.box((0.0, y + 0.13, deep / 2 + 0.01), (wide * 0.96, 0.05, 0.05), GOLD)
    for side in (-1, 1):
        m.rod((side * 1.25, 0.7, 0.0), (side * 1.75, 1.25, 0.0), 0.2, MARBLE[0], 8)
        m.ball((side * 1.8, 1.35, 0.0), 0.24, GOLD, detail=8)
        m.cylinder((side * 2.7, 0.0, 0.7), 0.2, 1.3, MARBLE[2], top=0.16, sides=10)
        rock_kit.lay(m, -1, None, 9, 1.6, up=MARBLE_UP)
        m.ball((side * 2.7, 1.52, 0.7), 0.26, CYAN if side < 0 else PINK, detail=9, slot=GLOW)
    return [rock_kit.finish(m, deep=0.4)]


def telescope() -> list:
    """A brass telescope on three legs."""
    m = Model("Telescope", seed=29)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        m.rod((math.cos(a) * 0.52, 0.0, math.sin(a) * 0.52), (0.0, 1.05, 0.0), 0.04, "7a4a5c", 6)
    m.ball((0.0, 1.08, 0.0), 0.11, GOLD, detail=8)
    way = (0.45, 0.62, -0.64)
    a = (-way[0] * 0.75, 1.15 - way[1] * 0.75, -way[2] * 0.75)
    for t0, t1, r, tone in ((0.0, 0.5, 0.075, BRASS), (0.42, 1.1, 0.115, "8a5fa8"), (1.02, 1.7, 0.155, BRASS), (1.66, 1.78, 0.185, GOLD)):
        m.rod(tuple(a[c] + way[c] * t0 for c in range(3)), tuple(a[c] + way[c] * t1 for c in range(3)), r, tone, 10)
    return [m.finish()]


def planet(name: str, tones: list, ringed: bool, seed: int) -> list:
    """A small planet, banded, some with a ring: far out between the islands and the stars, 4.4 m up."""
    m = Model(name, seed=seed)
    m.moved((0.0, 4.4, 0.0), lambda: planet_parts(m, tones, ringed, seed))
    return [m.finish()]


def planet_parts(m: Model, tones: list, ringed: bool, seed: int) -> None:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=14, radius=2.0)
    m.add(bm, tones[0], smooth=True)
    ob = m.parts[-1]
    attr = ob.data.color_attributes["Color"]
    cols = [colour(t) for t in tones]
    for poly in ob.data.polygons:
        for k in poly.loop_indices:
            v = ob.data.vertices[ob.data.loops[k].vertex_index].co
            t = 0.5 + 0.5 * math.sin(v.z * 3.4 + 0.5 * math.sin(v.x * 1.6 + seed))
            attr.data[k].color = [cols[0][c] + (cols[1][c] - cols[0][c]) * t for c in range(3)] + [1.0]
    if ringed:
        def build() -> None:
            for r0, r1, tone in ((2.7, 3.2, tones[2]), (3.3, 3.75, tones[1])):
                rbm = bmesh.new()
                inner = [rbm.verts.new(at(math.cos(2 * math.pi * k / 40) * r0, 0.0, math.sin(2 * math.pi * k / 40) * r0)) for k in range(40)]
                outer = [rbm.verts.new(at(math.cos(2 * math.pi * k / 40) * r1, 0.0, math.sin(2 * math.pi * k / 40) * r1)) for k in range(40)]
                for k in range(40):
                    n = (k + 1) % 40
                    rbm.faces.new((inner[k], outer[k], outer[n], inner[n]))
                made = bmesh.ops.duplicate(rbm, geom=rbm.faces[:])["geom"]
                bmesh.ops.reverse_faces(rbm, faces=[g for g in made if isinstance(g, bmesh.types.BMFace)])
                m.add(rbm, tone, GLOW)
        m.tilted(24.0, (0.0, 0.0, 0.0), build)


def star_motes() -> list:
    """Small stars that drift round over a lawn."""
    m = Model("StarMotes", seed=31)
    rng = random.Random(31)
    for k in range(22):
        a, r = rng.uniform(0.0, 2 * math.pi), rng.uniform(1.0, 5.0)
        star_shape(m, (math.cos(a) * r, rng.uniform(0.6, 3.4), math.sin(a) * r), rng.uniform(0.04, 0.08), (STAR, CYAN, PINK, "fff6d8")[k % 4], 0.5, turn=rng.random())
    return [m.finish()]


MODELS = {"falling-star": (falling_star, 40), "moon-tree": (moon_tree, 2100), "star-lilies": (star_lilies, 900), "star-bush": (star_bush, 1700), "marble-urn": (marble_urn, 700),
          "crescent": (crescent, 1100), "telescope": (telescope, 420),
          "planet-ring": (lambda: planet("PlanetRing", ["f08fb8", "ffc9a0", "ffe08a"], True, 1), 900), "planet-blue": (lambda: planet("PlanetBlue", ["3f8fe0", "7fe0e8", MINT], False, 4), 700),
          "star-motes": (star_motes, 460)}
MODELS.update({"isle-%d" % n: ((lambda n=n: isle(n)), 1500) for n in range(len(ISLES))})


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
