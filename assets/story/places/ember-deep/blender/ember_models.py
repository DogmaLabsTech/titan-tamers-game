"""Builds Ember Deep's own models in headless Blender as assets/story/places/ember-deep/<name>.glb.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P assets/story/places/ember-deep/blender/ember_models.py -- \
      --out assets/story/places/ember-deep --blend-dir <scratch folder> [--only heart-crystal,deep-wall]

Then lantern-hollow/blender/imports.sh gives each its .import (the town pieces' import: vertex colours, "Glow", "Glass").
Shapes and colours are our own. Origins are at the middle on the ground. A cave deep in the mountain: dark plum basalt in
six-sided columns, warm crystals, slow lava. Each model has its triangle budget.
- push-crystal: a great crystal on a round stone foot; its "Crystal" (a node of its own) goes from ember to ice
  (scripts/story/push_crystals.gd).
- crystal-seat: the stone seat it is pushed into at the end of its groove.
- cavern: the whole cave round the place, seen only from inside; lava-falls: what runs down its walls where the rivers
  end (FALLS), drawn by lava_fall.gdshader.
"""

import math
import os
import random
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../../scripts/story/blender"))
import rock_kit  # noqa: E402
from hearth_kit import GLOW, Model, args, at, colour, export, tris  # noqa: E402

ROCK = ["6a4a66", "5a3f5e", "78546e"]
ROCK_TOP = "c6938a"
ROCK_LOW = "a04c38"
LAVA = "ff6a1c"
HOT = "ffb52e"
ROSE = "ff4f7a"
VIOLET = "b45cff"
IRON = "4a4660"
WOOD = ["8a5a3c", "7a4c34"]
# Where the rivers end in the cave's walls (z), each a fall of lava on both sides: the place's "lava" key.
FALLS = [-12.6, -22.4, -31.4]


def column(m: Model, x: float, z: float, wide: float, tall: float, tone: str, turn: float, foot: float = -0.1, tilt: float = 0.12, lean: tuple = (0.0, 0.0), sides: int = 6) -> None:
    """A six-sided column of basalt, its top broken a little aslant."""
    r = rock_kit.Rock(int((x * 131 + z * 71 + tall * 17) * 100) & 0xFFFF)
    r.column(x, z, wide, foot, tall, (ROCK_LOW, tone, ROCK_TOP), turn, sides, tilt, lean=lean, worn=0.05)
    r.into(m)


def crystal(m: Model, foot: tuple, tip: tuple, wide: float, tone: str, slot: int = GLOW, sides: int = 6) -> None:
    """A crystal from `foot` to its point `tip`."""
    a, b = at(*foot), at(*tip)
    way = b - a
    bm = bmesh.new()
    side = way.orthogonal().normalized()
    up = way.normalized().cross(side)
    rings = []
    for t, r in ((0.0, 0.66), (0.66, 1.0)):
        rings.append([bm.verts.new(a + way * t + (side * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)) * wide * r) for k in range(sides)])
    end = bm.verts.new(b)
    bm.faces.new(rings[0])
    for k in range(sides):
        n = (k + 1) % sides
        bm.faces.new((rings[0][k], rings[0][n], rings[1][n], rings[1][k]))
        bm.faces.new((rings[1][k], rings[1][n], end))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m.add(bm, tone, slot)


def rock(m: Model, middle: tuple, size: float, tone: str, rng: random.Random, tall: float = 1.0) -> None:
    """A piece broken off a column, leaning where it fell."""
    column(m, middle[0], middle[2], size, middle[1] + size * tall * 0.85, tone, rng.uniform(0, 1), -0.1, 0.42, (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12)), 5)


def push_crystal() -> list:
    rng = random.Random(3)
    f = Model("Foot", seed=3)
    f.cylinder((0.0, 0.0, 0.0), 0.72, 0.2, ROCK[2], top=0.68, sides=16)
    f.tilted(90.0, (0.0, 0.2, 0.0), lambda: f.ring((0.0, 0.2, 0.0), 0.64, 0.06, "e8b23a", 16, 4))
    for k in range(6):
        a = math.pi * k / 3
        f.box((math.cos(a) * 0.5, 0.27, math.sin(a) * 0.5), (0.18, 0.2, 0.18), ROCK[k % 3], 0.03)
    rock_kit.clad(f, 0, 1)
    rock_kit.clad(f, 2)
    foot = rock_kit.finish(f)
    c = Model("Crystal", seed=4)
    crystal(c, (0.0, 0.15, 0.0), (0.05, 2.05, -0.04), 0.42, "ffffff")
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.4
        far = rng.uniform(0.5, 0.62)
        crystal(c, (math.cos(a) * 0.24, 0.15, math.sin(a) * 0.24), (math.cos(a) * far, rng.uniform(0.95, 1.45), math.sin(a) * far), rng.uniform(0.19, 0.24), "e6e6ee" if k % 2 else "f4f4ff")
    body = c.finish()
    body.data.materials[0].name = "Ember"    # lit by push_crystals.gd, not with the lamps (DayCycle)
    return [foot, body]


def crystal_seat() -> list:
    """A round seat of stone with four claws, open to the south where the crystal comes in."""
    m = Model("CrystalSeat", seed=5)
    m.cylinder((0.0, -0.06, 0.0), 1.15, 0.1, ROCK[2], top=1.05, sides=20)
    m.tilted(90.0, (0.0, 0.05, 0.0), lambda: m.ring((0.0, 0.05, 0.0), 0.92, 0.05, "e8b23a", 20, 4))
    for a in (35.0, 145.0, 205.0, 335.0):
        x, z = math.cos(math.radians(a)) * 1.06, -math.sin(math.radians(a)) * 1.06
        m.rod((x, -0.05, z), (x * 1.04, 0.62, z * 1.04), 0.14, ROCK[0], 6)
        m.rod((x * 1.04, 0.58, z * 1.04), (x * 0.84, 0.98, z * 0.84), 0.1, ROCK[2], 6)
        rock_kit.clad(m, -2)
        m.ball((x * 0.84, 1.0, z * 0.84), 0.09, HOT, detail=6, slot=GLOW)
    rock_kit.clad(m, 0, 1)
    return [rock_kit.finish(m)]


def deep_wall() -> list:
    """The foot of the cave's wall, 3.4 m along x: columns in steps, a crack of lava light between them."""
    m = Model("DeepWall", seed=12)
    rng = random.Random(12)
    for k in range(6):
        column(m, -1.45 + 0.58 * k, 0.45 + 0.16 * math.sin(k * 2.0), 0.36, (0.8, 1.55, 0.6, 1.2, 1.9, 0.7)[k], ROCK[k % 3], rng.random())
        column(m, -1.6 + 0.62 * k, -0.35, 0.44, (2.2, 3.1, 1.8, 3.5, 2.6, 2.9)[k], ROCK[(k + 1) % 3], rng.random())
    for x, tall in ((-0.9, 0.7), (0.62, 0.95)):
        crystal(m, (x, 0.0, 0.85), (x + 0.12, tall, 1.05), 0.13, (HOT, ROSE)[x > 0], sides=5)
    return [rock_kit.finish(m)]


CAVE_AT = (0.0, -19.0)
CAVE_HALF = (20.0, 27.0)
CAVE_TALL = 15.0


def spot(a: float, t: float, less: float = 0.0) -> tuple:
    """A point of the cave's wall: `a` round it, `t` up it (0 to 1), `less` metres in front of it."""
    rise = t * math.pi / 2.0
    c, n = math.cos(a), math.sin(a)
    square = (abs(c) ** 4 + abs(n) ** 4) ** -0.25
    shrink = math.cos(rise) ** 0.6 if t < 1.0 else 0.0
    x, z = c * square * CAVE_HALF[0] * shrink, n * square * CAVE_HALF[1] * shrink
    lump = 0.9 * math.sin(a * 5.0 + t * 3.0) + 0.7 * abs(math.sin(a * 13.0)) + 0.6 * abs(math.sin(a * 21.0 + t * 2.0)) + 0.5 * math.sin(t * 24.0)
    lump = lump * min(1.0, shrink * 1.5) + less
    return (CAVE_AT[0] + x - c * lump, -0.4 + CAVE_TALL * math.sin(rise), CAVE_AT[1] + z - n * lump)


def lava_light(p) -> tuple:
    """The cave wall's colour at a point: lit from below by the lava, dim and violet towards the roof."""
    low, mid, high = (colour(c) for c in ("d8683c", "64384f", "32214a"))
    t = min(max(p.z / 11.0, 0.0), 1.0)
    fall = max(1.0 - min(abs(-p.y - z) for z in FALLS) / 5.0, 0.0) * (1.0 - t) * (1.0 if abs(p.x) > 9.0 else 0.0)
    near = 0.42 * math.exp(-((p.z / 3.4) ** 2)) + fall * 0.5
    return rock_kit.mix(rock_kit.mix(mid, high, t), low, near)


def cavern() -> list:
    """The cave: walls of giant columns, broken off in ledges, that lean in to a roof of hanging columns' ends."""
    m = Model("Cavern", seed=21)
    rng = random.Random(21)
    r = rock_kit.Rock(21)
    face, side = rock_kit.FACE, rock_kit.SIDE
    count, steps = 62, (0.0, 0.1, 0.2, 0.3, 0.41, 0.54, 0.8)
    cuts = [2.0 * math.pi * (k + rng.uniform(-0.26, 0.26)) / count for k in range(count)]
    # How far each column stands out (m) up to where it broke, and how far above.
    stand = [(rng.uniform(-0.25, 0.4), rng.uniform(-1.5, -0.8), rng.choice((1, 2, 2, 3, 3, 4, 9))) for _ in range(count)]
    # Where lava runs down the wall it has eaten a cleft: the columns behind it stand back, whole.
    for z in FALLS:
        for way in (-1.0, 1.0):
            lava = math.atan2((z - CAVE_AT[1]) / CAVE_HALF[1], way) % (2.0 * math.pi)
            for k in range(count):
                mid = (cuts[k] + cuts[(k + 1) % count] + (2.0 * math.pi if k + 1 >= count else 0.0)) / 2
                away = abs((mid - lava + math.pi) % (2.0 * math.pi) - math.pi)
                if away < 0.24:
                    stand[k] = (-0.95, -0.95, 9)
                elif away < 0.4:
                    stand[k] = (min(stand[k][0], -0.1), *stand[k][1:])      # nor do its neighbours lean before it

    def out(k: int, j: int) -> float:
        return stand[k % count][0 if j < stand[k % count][2] else 1]

    def wall(k: int, j: int, edge: int) -> object:
        a = cuts[(k + edge) % count] + (2.0 * math.pi if k + edge >= count else 0.0)
        return at(*spot(a, steps[j + 0], out(k, j)))
    middle = at(CAVE_AT[0], 4.0, CAVE_AT[1])

    def inwards(points: list, tones: list, spots: list, look=None) -> None:
        n = (points[1] - points[0]).cross(points[2] - points[0]).normalized()
        way = look if look is not None else middle - sum(points, points[0] * 0.0) / len(points)
        if n.dot(way) < 0:
            points, tones, spots, n = points[::-1], tones[::-1], spots[::-1], -n
        r.face(points, tones, [n] * len(points), spots)
    for k in range(count):
        first, lift, own = rng.randrange(2), rng.random(), rng.uniform(0.84, 1.12)
        u0, u1 = (first * face + 1) / side, ((first + 2) * face - 1) / side
        run = 0.0
        a0, a1 = cuts[k], cuts[(k + 1) % count] + (2.0 * math.pi if k + 1 >= count else 0.0)
        for j in range(len(steps) - 1):
            here = out(k, j)
            quad = [at(*spot(a0, steps[j], here)), at(*spot(a1, steps[j], here)), at(*spot(a1, steps[j + 1], here)), at(*spot(a0, steps[j + 1], here))]
            tall = (quad[3] - quad[0]).length
            dense = 2 * face / side / max((quad[1] - quad[0]).length, 1.6)
            tones = [rock_kit.times(lava_light(p), own) for p in quad]
            inwards(quad, tones, [(u0, lift + run * dense), (u1, lift + run * dense), (u1, lift + (run + tall) * dense), (u0, lift + (run + tall) * dense)])
            # The side it shows beside a neighbour that stands further back.
            for edge, other in ((0, k - 1), (1, k + 1)):
                back = out(other, j)
                if here - back > 0.005:
                    a = a1 if edge else a0
                    strip = [at(*spot(a, steps[j], here)), at(*spot(a, steps[j], back)), at(*spot(a, steps[j + 1], back)), at(*spot(a, steps[j + 1], here))]
                    look = at(*spot(a + (0.05 if edge else -0.05), steps[j], here)) - at(*spot(a, steps[j], here))
                    part = min((here - back) / 0.8, 1.0) * face / side
                    inwards(strip, [rock_kit.times(lava_light(p), own * (0.8 if n in (0, 3) else 0.5)) for n, p in enumerate(strip)],
                            [(u0, lift + run * dense), (u0 + part, lift + run * dense), (u0 + part, lift + (run + tall) * dense), (u0, lift + (run + tall) * dense)], look)
            run += tall
            # The ledge where it broke.
            if j + 1 < len(steps) - 1 and out(k, j + 1) < here - 0.1:
                ledge = [at(*spot(a0, steps[j + 1], here)), at(*spot(a1, steps[j + 1], here)), at(*spot(a1, steps[j + 1], out(k, j + 1))), at(*spot(a0, steps[j + 1], out(k, j + 1)))]
                c = 4 * face / side
                inwards(ledge, [rock_kit.times(rock_kit.mix(lava_light(p), colour(ROCK_TOP), 0.35), own) for p in ledge], [(c + 0.02, 0.02), (c + 0.23, 0.02), (c + 0.23, 0.14), (c + 0.02, 0.14)], at(0.0, 1.0, 0.0))
    # The roof: columns' ends, some hanging lower than others.
    wide = 2.05
    rows = int(CAVE_HALF[1] * 2 / (wide * 1.5)) + 2
    for i in range(rows):
        for n in range(int(CAVE_HALF[0] * 2 / (wide * 1.7321)) + 2):
            x = -CAVE_HALF[0] + wide * 1.7321 * (n + 0.5 * (i % 2))
            z = -CAVE_HALF[1] + wide * 1.5 * i
            far = ((abs(x) / CAVE_HALF[0]) ** 4 + (abs(z) / CAVE_HALF[1]) ** 4) ** 0.25
            mine = math.atan2(z / CAVE_HALF[1], x / CAVE_HALF[0])
            falls = min(abs((mine - math.atan2((f - CAVE_AT[1]) / CAVE_HALF[1], way) + math.pi) % (2.0 * math.pi) - math.pi) for f in FALLS for way in (-1.0, 1.0))
            if far > (0.46 if falls * far * 23.0 < 4.2 else 0.88):
                continue          # nothing hangs before the lava that comes down there
            roof = -0.4 + CAVE_TALL * math.sin(math.acos(min(far ** (1.0 / 0.6), 1.0)))
            down = roof - rng.choice((0.0, 0.2, 0.5, 0.9, 1.6, 2.4)) * rng.uniform(0.7, 1.2)
            ring = [at(CAVE_AT[0] + x + math.cos(math.pi * (q + 0.5) / 3) * wide * 1.01, down, CAVE_AT[1] + z + math.sin(math.pi * (q + 0.5) / 3) * wide * 1.01) for q in range(6)]
            own, turn, which = rng.uniform(0.8, 1.2), rng.uniform(0, 6.28), rng.randrange(4)
            c = rock_kit.CAP / 2
            spots = [((4 * face + c + math.cos(turn + math.pi * q / 3) * (c - 5)) / side, 1.0 - (which * 2 * c + c + math.sin(turn + math.pi * q / 3) * (c - 5)) / side) for q in range(6)]
            tone = rock_kit.times(rock_kit.mix(lava_light(ring[0]), colour("5a3454"), 0.4), own)
            inwards(ring, [tone] * 6, spots, at(0.0, -1.0, 0.0))
            for q in range(6):
                p0, p1 = ring[q], ring[(q + 1) % 6]
                mid = (p0 + p1) / 2 - at(CAVE_AT[0] + x, down, CAVE_AT[1] + z)
                if mid.dot(at(CAVE_AT[0], down, CAVE_AT[1] + 4.0) - p0) < -6.0:
                    continue          # it looks away from the place
                high = at(0.0, 2.2, 0.0)
                strip = rng.randrange(3)
                inwards([p0, p1, p1 + high, p0 + high], [rock_kit.times(tone, 0.95)] * 2 + [rock_kit.times(tone, 0.45)] * 2,
                        [(strip * face / side, 0.1), ((strip + 2) * face / side, 0.1), ((strip + 2) * face / side, 0.55), (strip * face / side, 0.55)], mid)
    r.into(m)
    # Crystals hang from the roof in clusters.
    for k in range(12):
        a, t = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.25, 0.75)
        x, z = CAVE_AT[0] + math.cos(a) * CAVE_HALF[0] * t, CAVE_AT[1] + math.sin(a) * CAVE_HALF[1] * t
        shrink = max(abs(math.cos(a)) * t, abs(math.sin(a)) * t)
        roof = CAVE_TALL * math.sin(math.acos(min(shrink ** 1.65, 1.0))) - 0.8
        for s in range(3):
            b = 2.1 * s + a
            crystal(m, (x + math.cos(b) * 0.3, roof + 0.4, z + math.sin(b) * 0.3), (x + math.cos(b) * 0.9, roof - rng.uniform(1.4, 2.9), z + math.sin(b) * 0.9), rng.uniform(0.28, 0.42), (HOT, ROSE, VIOLET)[(k + s) % 3], sides=5)
    rock_kit.plain(m)
    return [m.finish()]


def lava_falls() -> list:
    """Lava that runs down both walls where the rivers end: one sheet each, its colours its place in it (red: across, green:
    up), for lava_fall.gdshader."""
    m = Model("LavaFalls", seed=30)
    across, up = 6, 11
    for z in FALLS:
        for side in (-1.0, 1.0):
            a = math.atan2((z - CAVE_AT[1]) / CAVE_HALF[1], side)
            bm = bmesh.new()
            rows = []
            for j in range(up + 1):
                t = 0.62 * j / up
                wide = 0.1 * (1.0 - 0.5 * j / up)
                rows.append([(bm.verts.new(at(*spot(a + wide * (2.0 * k / across - 1.0) + 0.012 * math.sin(j * 1.1 + z), t, 0.35 + 0.35 * math.sin(math.pi * k / across)))), k / across, j / up) for k in range(across + 1)])
            here = {v: (r, g) for row in rows for v, r, g in row}
            spots = [(v.co.copy(), rg) for v, rg in here.items()]
            for p, q in zip(rows, rows[1:]):
                for k in range(across):
                    bm.faces.new((p[k][0], p[k + 1][0], q[k + 1][0], q[k][0]))
            m.add(bm, "ffffff", smooth=True)
            me = m.parts[-1].data
            attr = me.color_attributes["Color"]
            for loop in me.loops:
                at_ = me.vertices[loop.vertex_index].co
                r, g = min(spots, key=lambda s: (s[0] - at_).length)[1]
                attr.data[loop.index].color = (r, g, 0.0, 1.0)
    return [m.finish()]


def heart_crystal() -> list:
    """The mountain's heart: a crystal 5.5 m tall behind the guardian, others leaning on it, in a nest of columns."""
    m = Model("HeartCrystal", seed=22)
    rng = random.Random(22)
    crystal(m, (0.0, 0.2, 0.0), (0.2, 5.6, -0.2), 0.95, "ff7a2e")
    for x, z, tx, ty, tz, wide, tone in ((-0.8, 0.1, -2.1, 4.1, -0.1, 0.6, ROSE), (0.9, 0.0, 2.3, 3.7, 0.1, 0.58, HOT), (-0.4, 0.6, -1.1, 2.6, 1.2, 0.42, HOT), (0.6, 0.6, 1.2, 2.2, 1.3, 0.4, ROSE),
                                       (-1.6, -0.2, -3.4, 2.5, 0.1, 0.42, VIOLET), (1.7, -0.2, 3.5, 2.2, 0.0, 0.4, VIOLET)):
        crystal(m, (x, 0.1, z), (tx, ty, tz), wide, tone)
    for k in range(15):
        a = math.pi * k / 14
        x, z = math.cos(a) * 2.9 * rng.uniform(0.85, 1.1), math.sin(a) * 1.25 * rng.uniform(0.8, 1.15) - 0.1
        column(m, x, z, rng.uniform(0.34, 0.46), rng.uniform(0.35, 1.15), ROCK[k % 3], rng.random())
    return [rock_kit.finish(m)]


def ember_crystals() -> list:
    """Crystals that grow in the cave's floor."""
    m = Model("EmberCrystals", seed=23)
    rng = random.Random(23)
    for k in range(4):
        a = 1.6 * k + 0.3
        rock(m, (math.cos(a) * 0.42, 0.02, math.sin(a) * 0.36), rng.uniform(0.2, 0.3), ROCK[k % 3], rng, 0.7)
    for x, z, tx, tz, tall, wide, tone in ((0.0, 0.0, 0.08, -0.05, 1.3, 0.2, HOT), (0.24, 0.05, 0.52, 0.12, 0.9, 0.15, LAVA), (-0.22, 0.08, -0.5, 0.2, 0.82, 0.14, ROSE), (0.05, -0.22, 0.1, -0.52, 0.66, 0.12, ROSE), (-0.05, 0.24, -0.12, 0.52, 0.52, 0.11, HOT)):
        crystal(m, (x, 0.05, z), (tx, tall, tz), wide, tone, sides=5)
    return [rock_kit.finish(m)]


def violet_crystals() -> list:
    """The cooler ones, violet and rose."""
    m = Model("VioletCrystals", seed=24)
    rng = random.Random(24)
    for k in range(3):
        a = 2.1 * k
        rock(m, (math.cos(a) * 0.36, 0.02, math.sin(a) * 0.32), rng.uniform(0.2, 0.28), ROCK[k % 3], rng, 0.7)
    for x, z, tx, tz, tall, wide, tone in ((0.0, 0.0, -0.1, -0.05, 1.05, 0.21, VIOLET), (0.22, 0.05, 0.56, 0.1, 0.66, 0.14, ROSE), (-0.2, 0.1, -0.5, 0.26, 0.6, 0.13, "8f7bff"), (0.0, -0.2, 0.2, -0.46, 0.5, 0.11, VIOLET)):
        crystal(m, (x, 0.05, z), (tx, tall, tz), wide, tone, sides=5)
    return [rock_kit.finish(m)]


def columns() -> list:
    """Basalt columns standing in steps."""
    m = Model("Columns", seed=25)
    rng = random.Random(25)
    for k, (x, z, tall) in enumerate(((0.0, 0.0, 1.9), (0.64, 0.2, 1.3), (-0.6, 0.22, 1.5), (0.05, 0.68, 0.7), (-0.3, -0.6, 1.1), (0.54, -0.48, 1.62), (1.16, -0.12, 0.5), (-1.14, -0.1, 0.62), (-0.64, 0.88, 0.32))):
        column(m, x, z, 0.38, tall, ROCK[k % 3], 0.1 * rng.random())
    return [rock_kit.finish(m)]


def lava_pot() -> list:
    """A small pool of lava in a rim of stones, a bubble standing in it."""
    m = Model("LavaPot", seed=26)
    rng = random.Random(26)
    m.cylinder((0.0, 0.0, 0.0), 0.86, 0.14, LAVA, sides=14, slot=GLOW)
    m.cylinder((0.05, 0.12, 0.0), 0.5, 0.04, HOT, sides=12, slot=GLOW)
    m.dome((0.2, 0.13, -0.12), 0.2, "ffd85a", 3, 9, GLOW, 0.8)
    m.dome((-0.3, 0.13, 0.22), 0.12, HOT, 3, 8, GLOW, 0.8)
    for k in range(11):
        a = 2 * math.pi * k / 11
        rock(m, (math.cos(a) * 0.98, 0.08, math.sin(a) * 0.98), rng.uniform(0.24, 0.36), ROCK[k % 3], rng, rng.uniform(0.8, 1.2))
    return [rock_kit.finish(m)]


def fire_ferns() -> list:
    """Plants that like it hot: curled fronds, a spark at each tip."""
    m = Model("FireFerns", seed=27)
    rng = random.Random(27)
    for k in range(9):
        a = 2.4 * k
        tall, far = rng.uniform(0.45, 0.8), rng.uniform(0.28, 0.5)
        last = (math.cos(a) * 0.06, 0.0, math.sin(a) * 0.06)
        for j in range(1, 5):
            t = j / 4
            here = (math.cos(a) * far * t, tall * math.sin(t * 2.0) / 0.91, math.sin(a) * far * t)
            m.rod(last, here, 0.035 * (1.2 - t * 0.6), ("a8324a", "d8553c")[k % 2], 4)
            last = here
        m.ball((last[0], last[1], last[2]), 0.065, HOT if k % 3 else ROSE, detail=5, slot=GLOW)
    rock_kit.plain(m)
    return [m.finish()]


def crystal_cart() -> list:
    """A miner's cart full of crystals, on a bit of rail."""
    m = Model("CrystalCart", seed=28)
    for z in (-0.38, 0.38):
        m.box((0.0, 0.06, z), (2.6, 0.08, 0.09), IRON)
    for k in range(5):
        m.box((-1.05 + 0.52 * k, 0.02, 0.0), (0.2, 0.07, 1.15), WOOD[k % 2])
    for x in (-0.45, 0.45):
        for z in (-0.4, 0.4):
            m.tilted(90.0, (x, 0.28, z), lambda x=x, z=z: m.cylinder((x, 0.23, z), 0.2, 0.1, IRON, sides=12))
    m.box((0.0, 0.5, 0.0), (1.45, 0.16, 0.86), IRON, 0.02)
    for k in range(3):
        y = 0.66 + 0.2 * k
        grow = 0.05 * k
        m.box((0.0, y, 0.44 + grow), (1.5 + grow * 2, 0.18, 0.07), WOOD[k % 2])
        m.box((0.0, y, -0.44 - grow), (1.5 + grow * 2, 0.18, 0.07), WOOD[k % 2])
        m.box((0.74 + grow, y, 0.0), (0.07, 0.18, 0.9 + grow * 2), WOOD[(k + 1) % 2])
        m.box((-0.74 - grow, y, 0.0), (0.07, 0.18, 0.9 + grow * 2), WOOD[(k + 1) % 2])
    for x, z, tall, tone in ((-0.45, 0.1, 1.55, HOT), (-0.1, -0.2, 1.75, ROSE), (0.25, 0.12, 1.6, VIOLET), (0.52, -0.1, 1.45, HOT), (0.05, 0.25, 1.4, LAVA)):
        crystal(m, (x, 0.9, z), (x * 1.25, tall, z * 1.6), 0.17, tone, sides=5)
    rock_kit.plain(m)
    return [m.finish()]


def sparks() -> list:
    """Sparks that drift round in the warm air."""
    m = Model("Sparks", seed=29)
    rng = random.Random(29)
    for k in range(26):
        a, r = rng.uniform(0.0, 2 * math.pi), rng.uniform(0.8, 4.6)
        m.ball((math.cos(a) * r, rng.uniform(0.7, 3.6), math.sin(a) * r), rng.uniform(0.022, 0.05), (HOT, LAVA, "ffe08a")[k % 3], detail=4, slot=GLOW)
    return [m.finish()]


MODELS = {"push-crystal": (push_crystal, 900), "crystal-seat": (crystal_seat, 700), "deep-wall": (deep_wall, 420), "cavern": (cavern, 5200), "lava-falls": (lava_falls, 900), "heart-crystal": (heart_crystal, 800),
          "ember-crystals": (ember_crystals, 260), "violet-crystals": (violet_crystals, 220), "columns": (columns, 260), "lava-pot": (lava_pot, 700), "fire-ferns": (fire_ferns, 700),
          "crystal-cart": (crystal_cart, 900), "sparks": (sparks, 900)}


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
