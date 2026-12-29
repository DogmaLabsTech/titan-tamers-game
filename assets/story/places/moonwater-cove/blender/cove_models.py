"""Builds Moonwater Cove's own models in headless Blender as assets/story/places/moonwater-cove/<name>.glb.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P assets/story/places/moonwater-cove/blender/cove_models.py -- \
      --out assets/story/places/moonwater-cove --blend-dir <scratch folder> [--only shell-throne,step-shell]

Then lantern-hollow/blender/imports.sh gives each its .import (the town pieces' import: vertex colours, "Glow", "Glass").
Shapes and colours are our own. Origins are at the middle on the ground. A sea cave by moonlight: round blue rock worn
smooth by the tide, pearl and rose shells, sea plants that shine at their tips. Each model has its triangle budget.
- step-shell: a fan shell lying in a nest of pebbles; its "Plate" (a node of its own) goes down under the foot and
  lights up, its "Pearl" hangs over it until then (scripts/story/tide_shells.gd).
- shell-throne: the great fan shell standing behind the moon pool.
- cavern: the whole cave round the place, seen only from inside: its walls, its roof, and the round hole in the north
  the moon looks through (HOLE; the place's "moon" key hangs the moon behind it).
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

ROCK = ["3d4a74", "46558a", "354066"]
ROCK_LIGHT = "8d94c4"
ROCK_DARK = "2b3157"
MOSS = ["2f8f8a", "3aa79a"]
PEARL = ["f3e6f4", "e2d4f0", "fff4ee"]
ROSE = ["f2a7c3", "e88bb0", "f7c3d3"]
SAND = ["b9b3d0", "9c97bd", "cfc9e0"]
CORAL = ["f0726e", "f58f6c", "e25c86"]
VIOLET = ["8d6be0", "a784f0"]
TEAL = "14d6c4"
PINK = "ff4bab"
BLUE = "2a93ff"
GOLD = "ffb030"
KELP = ["1f6f6a", "2a8a78", "247c86"]


def boulder(m: Model, middle: tuple, size: float, tone: str, rng: random.Random, tall: float = 1.0, detail: int = 12, bands: int = 4, flat: float = 0.62) -> None:
    """A rock the tide has worn: undercut at its foot, its shoulders in soft steps, paler where the moonlight falls."""
    r = rock_kit.Rock(rng.randrange(1 << 30))
    r.worn((middle[0], middle[1] - size * tall * 0.75, middle[2]), (size * rng.uniform(0.98, 1.16), size * tall * 1.7, size * rng.uniform(0.92, 1.12)), (ROCK_DARK, tone, ROCK_LIGHT), detail, bands, picture=2.4, flat=flat, floor=-0.1, lobes=0.17)
    r.into(m)


def fan(m: Model, foot: tuple, size: float, colours: list, ribs: int = 9, lean: float = 0.0, cup: float = 0.22, slot: int = 0, spread: float = 1.25, thick: float = 0.05, rows: int = 4) -> None:
    """A fan shell opened to the sky (lean 0: lying flat, its hinge at `foot`, the fan to the south; 90: standing): one
    folded sheet, a ridge along the middle of every rib, a scalloped rim."""
    turn = math.radians(lean)

    def spot(a: float, r: float, lift: float) -> tuple:
        x, y, z = math.sin(a) * r, lift, math.cos(a) * r * 0.94
        return (foot[0] + x, foot[1] + y * math.cos(turn) + z * math.sin(turn), foot[2] + z * math.cos(turn) - y * math.sin(turn))

    for rib in range(ribs):
        bm = bmesh.new()
        sheets = []
        for under in (0.0, thick):
            grid = []
            for j in range(rows + 1):
                t = j / rows
                line = []
                for k in range(3):
                    a = spread * (2.0 * (rib + k / 2.0) / ribs - 1.0)
                    ridge = size * 0.05 * t if k == 1 else 0.0
                    out = size * (0.1 + 0.9 * t) * (1.0 - 0.2 * (abs(a) / spread) ** 2.5) + (size * 0.05 if k == 1 and j == rows else 0.0)
                    line.append(bm.verts.new(at(*spot(a, out, size * cup * t * t + ridge - under))))
                grid.append(line)
            sheets.append(grid)
        top, low = sheets
        for j in range(rows):
            for k in range(2):
                bm.faces.new((top[j][k], top[j + 1][k], top[j + 1][k + 1], top[j][k + 1]))
                bm.faces.new((low[j][k], low[j][k + 1], low[j + 1][k + 1], low[j + 1][k]))
        for k in range(2):
            bm.faces.new((top[rows][k], low[rows][k], low[rows][k + 1], top[rows][k + 1]))
        for k in (0, 2):
            if (rib == 0 and k == 0) or (rib == ribs - 1 and k == 2):
                for j in range(rows):
                    f = (top[j][k], low[j][k], low[j + 1][k], top[j + 1][k])
                    bm.faces.new(f if k == 0 else f[::-1])
        m.add(bm, colours[rib % len(colours)], slot)
    m.ball(foot, size * 0.17, colours[0], (1.5, 0.7, 0.8), 8, slot=slot)


def step_shell() -> list:
    m = Model("Nest", seed=3)
    rng = random.Random(3)
    for k in range(13):
        a = 2 * math.pi * k / 13 + rng.uniform(-0.1, 0.1)
        r = rng.uniform(0.96, 1.08)
        m.ball((math.cos(a) * r, 0.02, math.sin(a) * r), rng.uniform(0.11, 0.18), [SAND[0], ROCK_LIGHT, PEARL[1]][k % 3], (1.15, 0.6, 1.0), 7)
    m.cylinder((0.0, -0.08, 0.0), 1.0, 0.1, SAND[1], top=0.9, sides=18)
    nest = m.finish()
    p = Model("Plate", seed=4)
    fan(p, (0.0, 0.02, -0.72), 1.56, ["ffb3d6", "ff7fbd", "ffd0e4"], 11, 0.0, 0.07, GLOW, 1.12, 0.07)
    p.ball((0.0, 0.14, -0.66), 0.2, "fff0c8", (1.0, 0.8, 1.0), 10, slot=GLOW)
    plate = p.finish()
    plate.data.materials[0].name = "Shell"    # lit by tide_shells.gd, not with the lamps (DayCycle)
    plate.location = (0.0, 0.0, 0.1)
    b = Model("Pearl", seed=5)
    b.ball((0.0, 0.0, 0.0), 0.17, "ffd9ec", detail=12, slot=GLOW)
    pearl = b.finish()
    pearl.data.materials[0].name = "Shell"
    pearl.location = (0.0, 0.0, 1.0)
    return [nest, plate, pearl]


def shell_throne() -> list:
    """The great fan shell, 5 m tall, standing in rock behind the moon pool, pearls at its foot."""
    m = Model("ShellThrone", seed=2)
    rng = random.Random(2)
    fan(m, (0.0, 0.5, 0.0), 4.9, [PEARL[0], ROSE[2], PEARL[1], ROSE[0]], 13, 80.0, 0.16, 0, 1.12, 0.16, 6)
    # The rim shines where the moon catches it.
    for k in range(14):
        a = 1.12 * (2.0 * k / 13 - 1.0)
        r = 4.9 * (1.0 - 0.2 * (abs(a) / 1.12) ** 2.5) * 1.03
        lift = 4.9 * 0.16
        x, z = math.sin(a) * r, math.cos(a) * r * 0.94
        t = math.radians(80.0)
        m.ball((x, 0.5 + lift * math.cos(t) + z * math.sin(t), z * math.cos(t) - lift * math.sin(t)), 0.13, PINK if k % 2 else TEAL, detail=6, slot=GLOW)
    for x, z, size, tall in ((-2.4, 0.1, 1.35, 0.95), (2.5, 0.0, 1.45, 0.9), (0.0, -0.9, 1.7, 0.8), (-1.2, 0.75, 0.75, 0.75), (1.3, 0.8, 0.8, 0.7), (-3.7, -0.4, 1.0, 1.1), (3.8, -0.5, 1.05, 1.15)):
        boulder(m, (x, 0.2, z), size, ROCK[int(size * 10) % 3], rng, tall)
    for k, (x, z, r) in enumerate(((-0.5, 1.45, 0.24), (0.35, 1.6, 0.3), (0.95, 1.4, 0.19), (-1.1, 1.65, 0.17))):
        m.ball((x, r * 0.8, z), r, PEARL[2] if k % 2 else ROSE[2], detail=10, slot=GLOW)
    return [rock_kit.finish(m)]


def cove_wall() -> list:
    """The foot of the cave's wall, 3.4 m along x: stacks of worn rock, a shining line of sea moss at the old tide's height."""
    m = Model("CoveWall", seed=12)
    rng = random.Random(12)
    for x, y, z, size, tall, detail, bands in ((-0.85, 0.0, -0.05, 1.5, 1.05, 11, 4), (0.85, 0.0, -0.25, 1.2, 1.75, 11, 4), (1.75, 0.0, 0.25, 0.66, 0.55, 9, 3), (0.1, 0.0, 0.72, 0.45, 0.4, 8, 2), (-1.85, 0.0, -0.45, 0.95, 1.5, 8, 3)):
        r = rock_kit.Rock(rng.randrange(1 << 30))
        r.worn((x, -0.1, z), (size * 1.12, tall * 1.18, size), (ROCK_DARK, ROCK[int(abs(x) * 10) % 3], ROCK_LIGHT), detail, bands, picture=2.8, flat=0.62 if tall > 1.5 else 0.72, notch=0.2, lobes=0.2)
        r.into(m)
    for k in range(5):
        x = -1.5 + 0.75 * k
        m.ball((x, 0.34 + 0.16 * math.sin(k * 1.7), 1.0 + 0.14 * math.sin(k * 2.2)), rng.uniform(0.045, 0.075), TEAL if k % 3 else BLUE, detail=5, slot=GLOW)
    return [rock_kit.finish(m, reach=1.1)]


# The cavern in the place's metres: its middle (x, z), half its width and length, the roof's height, and the round hole
# (x, up) in its north side.
CAVE_AT = (0.0, -17.5)
CAVE_HALF = (20.0, 25.0)
CAVE_TALL = 17.0
HOLE = (0.0, 10.6)
HOLE_RADIUS = 6.4


def cavern() -> list:
    m = Model("Cavern", seed=21)
    rng = random.Random(21)
    around, up = 96, 20
    bm = bmesh.new()

    def lump(a: float, t: float) -> float:
        return 0.9 * math.sin(a * 5.0 + t * 3.0) + 0.8 * abs(math.sin(a * 11.0 - t * 4.0 + 1.0)) + 0.6 * abs(math.sin(a * 17.0 + t * 9.0)) + 0.45 * math.sin(t * 26.0 + 2.0 * math.sin(a * 6.0))

    rows, inside = [], set()
    for j in range(up + 1):
        t = j / up
        rise = t * math.pi / 2.0
        line = []
        for k in range(around):
            a = 2.0 * math.pi * k / around
            c, n = math.cos(a), math.sin(a)
            square = (abs(c) ** 4 + abs(n) ** 4) ** -0.25
            shrink = math.cos(rise) ** 0.62 if j < up else 0.0
            x = CAVE_AT[0] + c * square * CAVE_HALF[0] * shrink
            z = CAVE_AT[1] + n * square * CAVE_HALF[1] * shrink
            bulge = lump(a, t) * min(1.0, shrink * 1.5)
            x -= c * bulge
            z -= n * bulge
            y = -0.3 + CAVE_TALL * math.sin(rise) + 0.4 * math.sin(a * 9.0 + j)
            if z < CAVE_AT[1] and abs(x) < 14.0:
                far = math.hypot(x - HOLE[0], y - HOLE[1])
                if far < HOLE_RADIUS + 1.2:
                    if far < HOLE_RADIUS - 0.4:
                        inside.add((j, k))
                    pull = HOLE_RADIUS / max(far, 0.01)
                    x, y = HOLE[0] + (x - HOLE[0]) * pull, HOLE[1] + (y - HOLE[1]) * pull
            line.append(bm.verts.new(at(x, y, z)))
        rows.append(line)
    for j in range(up):
        for k in range(around):
            n = (k + 1) % around
            corners = [(j, k), (j, n), (j + 1, n), (j + 1, k)]
            if sum(c in inside for c in corners) >= 2:
                continue
            bm.faces.new([rows[a][b] for a, b in corners])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02)
    # Close together on the hole's edge they would fold over each other.
    edge = [v for v in bm.verts if v.co.z > 1.0 and abs(math.hypot(v.co.x - HOLE[0], v.co.z - HOLE[1]) - HOLE_RADIUS) < 0.05 and -v.co.y < CAVE_AT[1]]
    bmesh.ops.remove_doubles(bm, verts=edge, dist=0.45)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    middle = at(CAVE_AT[0], 4.0, CAVE_AT[1])
    for f in bm.faces:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - middle) > 0:
            f.normal_flip()
    # What folds over at its edge goes.
    folded = [f for f in bm.faces if -f.calc_center_median().y < CAVE_AT[1] and math.hypot(f.calc_center_median().x - HOLE[0], f.calc_center_median().z - HOLE[1]) < HOLE_RADIUS + 1.6
              and f.normal.dot((middle - f.calc_center_median()).normalized()) < 0.35]
    bmesh.ops.delete(bm, geom=folded, context="FACES")
    # The hole goes through thick rock: its edge runs on outwards, narrowing a little.
    rim = [e for e in bm.edges if e.is_boundary and min(v.co.z for v in e.verts) > 1.0]
    for step in range(2):
        made = bmesh.ops.extrude_edge_only(bm, edges=rim)["geom"]
        rim = [g for g in made if isinstance(g, bmesh.types.BMEdge)]
        for v in [g for g in made if isinstance(g, bmesh.types.BMVert)]:
            v.co += (v.co - middle).normalized() * (1.0 if step == 0 else 2.2)
            v.co.x += (HOLE[0] - v.co.x) * (0.1 if step == 0 else -0.02) + 0.3 * math.sin(v.co.z * 2.1 + step)
            v.co.z += (HOLE[1] - v.co.z) * (0.1 if step == 0 else -0.02) + 0.3 * math.sin(v.co.x * 1.7 + step)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    # Paler round the hole and where the moon falls through it, dark in the far corners.
    hole = at(HOLE[0], HOLE[1], CAVE_AT[1] - CAVE_HALF[1])
    dark, mid, pale = (colour(c) for c in ("39457f", "6374b4", "b7c6f2"))
    r = rock_kit.Rock(21)
    round_, picture = 14, 9.0        # the painted bands go round the cave this many times, and cover this many metres up it

    def laid(p) -> tuple:
        dx, dz = (p.x - CAVE_AT[0]) / CAVE_HALF[0], (-p.y - CAVE_AT[1]) / CAVE_HALF[1]
        far = min((dx ** 4 + dz ** 4) ** 0.25, 1.0)
        return (math.atan2(dz, dx) / (2.0 * math.pi) * round_, (p.z + (1.0 - far) * 17.0 + 0.9 * math.sin(dx * 5.0) * math.cos(dz * 4.0)) / picture)
    for f in bm.faces:
        spots = [laid(v.co) for v in f.verts]
        first = spots[0][0]
        spots = [(u + round_ * round((first - u) / round_), v) for u, v in spots]
        tones = []
        for v in f.verts:
            p, n = v.co, v.normal
            near = max(1.0 - (p - hole).length / 15.0, 0.0) ** 1.4
            look = max(n.z * 0.5 + 0.46 + 0.14 * math.sin(p.x * 0.9 + p.z * 1.3), 0.0)
            # What stands out catches the light, what lies back is dark.
            look *= 0.62 + 0.38 * min(max(0.5 + 0.42 * (middle.xy - p.xy).normalized().dot(n.xy), 0.0), 1.0)
            tones.append(rock_kit.mix(rock_kit.mix(dark, mid, min(look * 1.25, 1.0)), pale, near * 0.9))
        r.face([v.co.copy() for v in f.verts], tones, [v.normal * 0.8 + f.normal * 0.2 for v in f.verts], spots)
    bm.free()
    r.into(m)["rock"] = 0
    # Stone teeth hanging from the roof.
    for k in range(26):
        a, r = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.5, 0.86)
        x, z = CAVE_AT[0] + math.cos(a) * CAVE_HALF[0] * r, CAVE_AT[1] + math.sin(a) * CAVE_HALF[1] * r
        if z < -30.0 and abs(x) < 9.0:
            continue
        shrink = max(abs(math.cos(a)) * r, abs(math.sin(a)) * r)
        roof = CAVE_TALL * math.sin(math.acos(min(shrink ** 1.6, 1.0)))
        long = rng.uniform(1.6, 4.2)
        wide = rng.uniform(0.55, 1.0)
        tooth = rock_kit.Rock(rng.randrange(1 << 30))
        tooth.tube([(x, roof + 0.8, z), (x, roof - long * 0.25, z), (x + 0.08, roof - long * 0.62, z), (x, roof - long, z)], [wide, wide * 0.62, wide * 0.27, 0.05], (ROCK[k % 3], ROCK[k % 3], ROCK_LIGHT), 7, picture=2.6, lobes=0.12, end=False, foot_dark=0.0)
        tooth.into(m)["rock"] = 0
        m.ball((x, roof - long, z), 0.07, TEAL if k % 2 else BLUE, detail=5, slot=GLOW)
    for ob in m.parts:       # no shade is baked here: only what is no rock goes on the plain corner
        ob["rock"] = 1 if "rock" in ob else 0
    rock_kit.plain(m)
    return [m.finish()]


def tide_rock() -> list:
    """A rock that stands in the cave, limpets and a sea star on it."""
    m = Model("TideRock", seed=7)
    rng = random.Random(7)
    boulder(m, (0.0, 0.45, 0.0), 0.74, ROCK[1], rng, 0.95, 14, 5)
    boulder(m, (0.72, 0.2, 0.28), 0.44, ROCK[0], rng, 0.7, 11, 3)
    boulder(m, (-0.62, 0.16, 0.34), 0.36, ROCK[2], rng, 0.6, 10, 3)
    for k in range(7):
        a = 0.9 * k
        m.cylinder((math.cos(a) * 0.6, 0.62 + 0.1 * math.sin(k * 2.0), 0.1 + math.sin(a) * 0.46), 0.085, 0.09, PEARL[k % 3], top=0.02, sides=7)
    return [rock_kit.finish(m)]


def star(m: Model, middle: tuple, size: float, tone: str) -> None:
    x, y, z = middle
    for k in range(5):
        a = 2 * math.pi * k / 5
        for side in (-1, 1):
            low = (x + math.sin(a + side * 0.63) * size * 0.4, y - size * 0.1, z + math.cos(a + side * 0.63) * size * 0.4)
            m.quad_slab([(x, y + size * 0.16, z), low, (x + math.sin(a) * size, y - size * 0.1, z + math.cos(a) * size), (x + math.sin(a) * size * 0.5, y + size * 0.1, z + math.cos(a) * size * 0.5)][::side], 0.02, tone)


def fan_coral() -> list:
    """Two branching corals, rose and orange, their tips alight."""
    m = Model("FanCoral", seed=8)
    rng = random.Random(8)

    def branch(foot: tuple, a: float, long: float, thick: float, tone: str, left: int) -> None:
        end = (foot[0] + math.sin(a) * long, foot[1] + math.cos(a) * long, foot[2] + rng.uniform(-0.09, 0.09))
        m.rod(foot, end, thick, tone, 5)
        m.ball(end, thick * 1.1, tone, detail=5)
        if left == 0:
            m.ball((end[0], end[1] + thick * 0.5, end[2]), thick * 1.35, PINK if tone != CORAL[1] else GOLD, detail=5, slot=GLOW)
            return
        for side in (-1, 1):
            branch(end, a + side * rng.uniform(0.32, 0.55), long * rng.uniform(0.66, 0.82), thick * 0.78, tone, left - 1)
    branch((0.0, 0.0, 0.0), 0.05, 0.5, 0.115, CORAL[0], 3)
    branch((0.62, 0.0, 0.3), 0.2, 0.32, 0.085, CORAL[1], 2)
    branch((-0.55, 0.0, 0.25), -0.2, 0.3, 0.08, CORAL[2], 2)
    for x, z, s in ((0.0, 0.0, 0.28), (0.62, 0.3, 0.2), (-0.55, 0.25, 0.2)):
        m.ball((x, 0.0, z), s, SAND[1], (1.3, 0.5, 1.2), 8, lumpy=0.12)
    return [m.finish()]


def tube_coral() -> list:
    """A cluster of violet tubes, light in their mouths."""
    m = Model("TubeCoral", seed=9)
    for k in range(9):
        a, r = 2.4 * k, 0.1 + 0.075 * k
        x, z, tall = math.cos(a) * r, math.sin(a) * r, 1.0 - 0.085 * k
        w = 0.15 - 0.007 * k
        lean = (math.cos(a) * 0.12, math.sin(a) * 0.12)
        m.rod((x, -0.05, z), (x + lean[0], tall, z + lean[1]), w, VIOLET[k % 2], 9)
        m.cylinder((x + lean[0], tall - 0.02, z + lean[1]), w * 1.12, 0.09, VIOLET[1], top=w * 1.32, sides=9)
        m.cylinder((x + lean[0], tall + 0.05, z + lean[1]), w * 1.05, 0.03, BLUE if k % 2 else TEAL, sides=9, slot=GLOW)
    m.ball((0.0, 0.0, 0.0), 0.5, ROCK[1], (1.4, 0.4, 1.3), 9, lumpy=0.12)
    return [m.finish()]


def sea_flowers() -> list:
    """Low sea flowers on the sand: a ring of soft arms, each with a light at its end."""
    m = Model("SeaFlowers", seed=10)
    rng = random.Random(10)
    for k, (x, z, size, tone, tip) in enumerate(((0.0, 0.0, 0.36, "d86fb0", PINK), (0.62, 0.24, 0.27, "5f8fe0", BLUE), (-0.44, 0.46, 0.24, "3faea6", TEAL))):
        m.cylinder((x, 0.0, z), size * 0.45, size * 0.4, tone, top=size * 0.36, sides=9)
        for j in range(7):
            a = 2 * math.pi * j / 7 + rng.uniform(-0.1, 0.1)
            far = size * rng.uniform(0.85, 1.05)
            mid = (x + math.cos(a) * far * 0.6, size * 0.75, z + math.sin(a) * far * 0.6)
            end = (x + math.cos(a) * far, size * rng.uniform(0.75, 1.0), z + math.sin(a) * far)
            m.rod((x + math.cos(a) * size * 0.2, size * 0.36, z + math.sin(a) * size * 0.2), mid, size * 0.1, tone, 3)
            m.rod(mid, end, size * 0.08, tone, 3)
            m.ball(end, size * 0.13, tip, detail=4, slot=GLOW)
    return [m.finish()]


def pearl_clam() -> list:
    """A big clam half open on its pearl."""
    m = Model("PearlClam", seed=11)
    fan(m, (0.0, 0.16, -0.62), 1.45, [VIOLET[1], "7a5fd0"], 9, 4.0, 0.2, 0, 1.2, 0.07)
    fan(m, (0.0, 0.22, -0.66), 1.4, [VIOLET[0], "9d7cec"], 9, 62.0, 0.12, 0, 1.2, 0.07)
    m.ball((0.0, 0.24, 0.05), 0.62, ROSE[0], (1.2, 0.28, 0.85), 10)
    m.ball((0.0, 0.52, 0.08), 0.27, "ffb0dc", detail=12, slot=GLOW)
    for k in range(5):
        a = 1.25 * k
        m.ball((math.cos(a) * 0.9, 0.0, math.sin(a) * 0.6 - 0.1), 0.2, SAND[k % 3], (1.3, 0.6, 1.1), 7)
    return [m.finish()]


def beach_bits() -> list:
    """What the tide left on the sand: small shells, a sea star, pebbles."""
    m = Model("BeachBits", seed=13)
    rng = random.Random(13)
    star(m, (-0.35, 0.05, 0.1), 0.26, CORAL[0])
    for k, (x, z) in enumerate(((0.35, -0.2), (0.6, 0.35), (-0.1, -0.5))):
        m.turned(70.0 * k + 20.0, (x, 0.0, z), lambda x=x, z=z, k=k: fan(m, (x, 0.05, z - 0.14), 0.3 - 0.03 * k, [ROSE[k], PEARL[k]], 4, 8.0, 0.2, 0, 1.1, 0.02, 1))
    for k in range(5):
        m.ball((rng.uniform(-0.9, 0.9), 0.0, rng.uniform(-0.7, 0.7)), rng.uniform(0.05, 0.11), [SAND[2], ROCK_LIGHT, PEARL[1]][k % 3], (1.2, 0.6, 1.0), 6)
    return [m.finish()]


def kelp() -> list:
    """Long ribbons that stand in the deep part, bent by the sea."""
    m = Model("Kelp", seed=14)
    rng = random.Random(14)
    for k in range(11):
        a, r = 2.4 * k, 0.08 + 0.06 * k
        x, z = math.cos(a) * r, math.sin(a) * r
        tall, wide = rng.uniform(1.1, 2.0), rng.uniform(0.018, 0.028)
        last = None
        for j in range(7):
            t = j / 6.0
            sway = 0.24 * math.sin(t * 4.2 + k) * (0.3 + t) + math.cos(a) * 0.35 * t * t
            w = wide * (0.55 + math.sin(math.pi * min(t + 0.1, 1.0)) * 0.9) * (1.0 if j % 2 else 1.4)
            row = ((x + sway - w, t * tall, z + math.sin(a) * 0.35 * t * t + 0.05), (x + sway + w, t * tall, z + math.sin(a) * 0.35 * t * t - 0.05))
            if last is not None:
                m.quad_slab([last[0], last[1], row[1], row[0]], 0.02, KELP[k % 3] if j < 5 else "5fd0b0")
            last = row
    boulder(m, (0.0, 0.0, 0.0), 0.36, ROCK[2], rng, 0.5, 7)
    return [m.finish()]


def moon_jellies() -> list:
    """Small jellyfish that float round in the air of the cave, as if it were still full of sea."""
    m = Model("MoonJellies", seed=15)
    rng = random.Random(15)
    for k in range(7):
        a, r = 2 * math.pi * k / 7 + rng.uniform(-0.3, 0.3), rng.uniform(1.4, 4.2)
        x, y, z = math.cos(a) * r, rng.uniform(1.3, 2.7), math.sin(a) * r
        size = rng.uniform(0.15, 0.25)
        tone = [BLUE, PINK, TEAL][k % 3]
        m.dome((x, y, z), size, tone, 3, 9, GLOW, 0.8)
        m.cylinder((x, y - size * 0.1, z), size * 0.8, size * 0.12, PEARL[0], top=size, sides=9, slot=GLOW)
        for j in range(5):
            b = 2 * math.pi * j / 5
            m.rod((x + math.cos(b) * size * 0.55, y - size * 0.05, z + math.sin(b) * size * 0.55),
                  (x + math.cos(b + 0.3) * size * 0.4, y - size * rng.uniform(1.4, 2.2), z + math.sin(b + 0.3) * size * 0.4), size * 0.06, tone, 3, GLOW)
    return [m.finish()]


MODELS = {"step-shell": (step_shell, 2600), "shell-throne": (shell_throne, 6500), "cove-wall": (cove_wall, 650), "cavern": (cavern, 9000), "tide-rock": (tide_rock, 1900),
          "fan-coral": (fan_coral, 1600), "tube-coral": (tube_coral, 1200), "sea-flowers": (sea_flowers, 900), "pearl-clam": (pearl_clam, 3200),
          "beach-bits": (beach_bits, 1000), "kelp": (kelp, 1000), "moon-jellies": (moon_jellies, 1200)}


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
