"""Builds what the later secret quests' puzzles are made of, in headless Blender, into assets/story/quests/: the goose, the shore's
lamps and boat, pipes to turn, song stones, crates, wind wheels, mirrors, stars, the big pot and the doors to the hidden rooms.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P scripts/story/blender/build_quest_puzzles.py -- --out assets/story/quests --blend-dir <scratch folder> \
      [--only goose,boat]

Godot's axes (x, up, south); a thing's front looks south (+z). Parts the game lights are a mesh "Glow" (or "Lamp0" to "Lamp2"), those
it turns have their own origin: a door's "Door" (its hinge), a wheel's "Blades". A turned piece ("tile-", "wind-wheel", "mirror")
is built as it lies at turn 0 (QuestGrid): a line from north to south, a bend from north to east, a wheel blowing north, a mirror
that throws light from the west (going east) to the north.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from hearth_kit import Model, args, colour, export, tris  # noqa: E402
from quest_kit import COPPER, COPPER_DARK, HOLE, MARK, MOSS, WOOD, WOOD_DARK, lerp, loft, own_origin  # noqa: E402

STONE = ["8b8794", "a09ca8", "77737f"]
IRON = "4a4654"
GOLD = "d9a441"
WHITE = "ffffff"
PLANK = ["b3854f", "c79a63", "a87742", "bd8e57"]
MOST = 4200


def eye(m: Model, x: float, up: float, z: float, size: float, tint: str = MARK, thick: float = 0.014) -> None:
    """The mark of the Hush: a closed eye, on a wall that looks south at z."""
    steps = 9
    pts = [(x + math.cos(math.pi * (0.1 + 0.8 * k / steps)) * size, up - math.sin(math.pi * (0.1 + 0.8 * k / steps)) * size * 0.62) for k in range(steps + 1)]
    for p, q in zip(pts, pts[1:]):
        m.rod((*p, z), (*q, z), thick, tint, 5)
    for k in (2, 4.5, 7):
        a = math.pi * (0.1 + 0.8 * k / steps)
        c, s = math.cos(a), math.sin(a)
        m.rod((x + c * size, up - s * size * 0.62, z), (x + c * size * 1.42, up - s * size * 0.98, z), thick * 0.9, tint, 5)


def disc_up(m: Model, centre: tuple, r: float, thick: float, tint: str, sides: int = 20, top: float = None) -> None:
    m.cylinder(centre, r, thick, tint, top=top, sides=sides, smooth=False)


def stones_round(m: Model, r: float, count: int, size: float, seed: int, moss: bool = True) -> None:
    rng = random.Random(seed)
    for k in range(count):
        a = 2 * math.pi * k / count + rng.uniform(-0.2, 0.2)
        m.ball((math.sin(a) * r, 0.0, math.cos(a) * r), size * rng.uniform(0.8, 1.2), (STONE + (MOSS[:1] if moss else []))[k % (4 if moss else 3)],
               (1.2, 0.7, 1.0), 8, lumpy=0.2)


# ------------------------------------------------------------------ the park
def goose() -> list:
    m = Model("Goose", seed=1)
    white, shade, beak = "fbf8f0", "e6e0d2", "f0953a"
    m.ball((0, 0.42, -0.04), 0.27, white, (0.86, 0.82, 1.25), 18)
    m.ball((0, 0.5, -0.36), 0.13, white, (0.8, 0.8, 1.3), 12)
    m.ball((0, 0.56, -0.5), 0.07, shade, (0.9, 0.7, 1.4), 10)
    for side in (-1, 1):
        m.ball((side * 0.2, 0.46, -0.08), 0.19, shade, (0.4, 0.75, 1.3), 14)
        m.ball((side * 0.225, 0.45, -0.24), 0.12, "d8d1c0", (0.35, 0.6, 1.3), 10)
        m.rod((side * 0.1, 0.02, 0.0), (side * 0.1, 0.24, -0.02), 0.022, beak, 7)
        m.quad_slab([(side * 0.1 - 0.07, 0.0, 0.14), (side * 0.1 + 0.07, 0.0, 0.14), (side * 0.1 + 0.025, 0.0, -0.04), (side * 0.1 - 0.025, 0.0, -0.04)], 0.025, beak)
        m.ball((side * 0.062, 0.985, 0.315), 0.02, "1c1a22", detail=8)
        m.rod((side * 0.03, 1.035, 0.335), (side * 0.085, 1.01, 0.3), 0.009, "8a8494", 5)
    neck = [(0, 0.52, 0.16), (0, 0.66, 0.245), (0, 0.8, 0.25), (0, 0.93, 0.255)]
    for p, q in zip(neck, neck[1:]):
        m.rod(p, q, 0.068, white, 12)
        m.ball(q, 0.069, white, detail=12)
    m.ball((0, 0.965, 0.27), 0.092, white, (0.9, 0.9, 1.15), 14)
    m.cylinder((0, 0.945, 0.34), 0.045, 0.13, beak, top=0.018, sides=10, axis="south")
    return [m.finish()]


# ------------------------------------------------------------------ the harbor
def shore_lamp() -> list:
    m, g = Model("Lamp", seed=2), Model("Glow")
    stones_round(m, 0.2, 7, 0.11, 2)
    m.cylinder((0, 0, 0), 0.075, 1.02, WOOD_DARK, top=0.06, sides=10)
    for up in (0.22, 0.86):
        m.ring((0, up, 0), 0.075, 0.018, GOLD, 14, 5, axis="up")
    disc_up(m, (0, 1.02, 0), 0.2, 0.05, IRON, 8)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.rod((math.sin(a) * 0.165, 1.06, math.cos(a) * 0.165), (math.sin(a) * 0.165, 1.42, math.cos(a) * 0.165), 0.017, IRON, 6)
    m.cylinder((0, 1.42, 0), 0.25, 0.17, "6a3b34", top=0.05, sides=8, smooth=False)
    m.ball((0, 1.62, 0), 0.045, GOLD, detail=10)
    g.ball((0, 1.24, 0), 0.142, WHITE, (1, 1.12, 1), 16)
    return [m.finish(), g.finish()]


def lens(tint: str) -> list:
    m = Model("Lens", seed=3)

    def build() -> None:
        m.ring((0, 0.24, 0), 0.19, 0.03, GOLD, 22, 6)
        m.ball((0, 0.24, 0), 0.175, tint, (1, 1, 0.34), 18)
        m.ball((-0.06, 0.31, 0.05), 0.03, WHITE, (1.3, 0.8, 0.3), 8)
    m.tilted(-14, (0, 0, 0), build)
    return [m.finish()]


def boat() -> list:
    m = Model("Boat", seed=4)
    rows = []
    prof = [(-0.72, 0.2, 0.42), (-0.62, 0.27, 0.36), (-0.3, 0.34, 0.32), (0.1, 0.35, 0.32), (0.45, 0.25, 0.36), (0.66, 0.12, 0.42), (0.8, 0.02, 0.5)]
    for z, half, rim in prof:
        rows.append([(half * math.cos(a), rim if abs(math.sin(a)) < 0.01 else 0.02 + (rim - 0.02) * (1 - math.sin(a)) ** 1.2, z)
                     for a in (math.pi * k / 10 for k in range(11))])
    loft(m, rows, lambda i, j, p: colour("c8453a") if p[1] > 0.22 else colour("f3ead6"), closed=False, flip=True)
    inner = [[(x * 0.88, max(0.1, u), z * 0.94) for x, u, z in row] for row in rows]
    loft(m, inner, lambda i, j, p: lerp(WOOD_DARK, WOOD, 0.6), closed=False)
    for row in (0, 10):
        for a, b in zip(rows, rows[1:]):
            m.rod(a[row], b[row], 0.024, WOOD, 6)
    m.quad_slab([(-0.2, 0.2, -0.74), (0.2, 0.2, -0.74), (0.2, 0.2, -0.7), (-0.2, 0.2, -0.7)], 0.2, "c8453a")
    m.box((0, 0.27, -0.28), (0.6, 0.035, 0.16), WOOD, 0.01)
    m.cylinder((0, 0.1, 0.18), 0.03, 1.35, WOOD_DARK, sides=8)
    sail = [[(0.0, 0.42 + 0.95 * u, 0.2 + 0.0), (0.16 * math.sin(math.pi * u) * 1.0, 0.42 + 0.95 * u, 0.2 - 0.3 * (1 - u)),
             (0.05, 0.42 + 0.95 * u, 0.2 - 0.62 * (1 - u))] for u in (0, 0.25, 0.5, 0.75, 1.0)]
    for flip in (False, True):
        loft(m, sail, lambda i, j, p: colour("f6e7b8") if i % 2 else colour("fbf6ea"), closed=False, flip=flip)
    # Somebody small at the tiller, in a yellow rain hat.
    m.ball((0, 0.44, -0.42), 0.13, "f0c030", (1, 1.1, 0.9), 12)
    m.ball((0, 0.64, -0.41), 0.095, "f0c9a0", detail=12)
    m.ball((0, 0.69, -0.425), 0.105, "f0c030", (1, 0.75, 1), 12, floor=0.68)
    disc_up(m, (0, 0.675, -0.42), 0.15, 0.015, "dba826", 14)
    for side in (-1, 1):
        m.ball((side * 0.035, 0.645, -0.32), 0.012, "1c1a22", detail=6)
    m.rod((0, 0.5, 0.7), (0, 0.72, 0.76), 0.012, IRON, 6)
    m.ball((0, 0.74, 0.77), 0.045, "ffd76a", detail=10, slot=1)
    return [m.finish()]


def buoy() -> list:
    m, g = Model("Buoy", seed=5), Model("Glow")
    g.ball((0, 0.08, 0), 0.17, WHITE, (1, 0.8, 1), 14)
    m.ring((0, 0.09, 0), 0.17, 0.025, "f6f0e2", 16, 5, axis="up")
    m.cylinder((0, 0.17, 0), 0.035, 0.2, "f6f0e2", top=0.02, sides=8)
    m.ball((0, 0.39, 0), 0.035, "f6f0e2", detail=8)
    return [m.finish(), g.finish()]


def water_rock() -> list:
    m = Model("Rock", seed=6)
    for x, up, z, r, t in ((0, 0.05, 0, 0.5, 0), (0.32, 0.0, 0.2, 0.33, 1), (-0.34, 0.0, 0.12, 0.3, 2), (0.06, 0.32, -0.08, 0.32, 1), (-0.1, 0.0, -0.36, 0.26, 0)):
        m.ball((x, up, z), r, STONE[t], (1, 0.95, 1), 9, lumpy=0.32, smooth=False)
    for k in range(5):
        a = k * 1.3
        m.ball((math.sin(a) * 0.28, 0.4 + 0.05 * math.sin(k), math.cos(a) * 0.2 - 0.05), 0.09, MOSS[k % 3], (1.4, 0.5, 1.3), 8, lumpy=0.2)
    m.ring((0, -0.02, 0), 0.68, 0.05, "eaf6fa", 22, 5, axis="up")
    return [m.finish()]


# ------------------------------------------------------------------ the pipes in the ground
def tile(bend: bool) -> list:
    m, g = Model("Tile", seed=7 + bend), Model("Glow")
    disc_up(m, (0, 0, 0), 0.52, 0.07, STONE[0], 24, top=0.49)
    disc_up(m, (0, 0.07, 0), 0.44, 0.012, STONE[2], 24)
    line = [(0.0, -0.56 + 0.56 * k / 4) for k in range(5)] + [(0.56 * k / 4, 0.0) for k in range(1, 5)] if bend else [(0.0, -0.56 + 1.12 * k / 6) for k in range(7)]
    if bend:
        r = 0.3
        line = [(0.0, -0.56), (0.0, -r)] + [(r - r * math.cos(math.pi / 2 * k / 5), -r + r * math.sin(math.pi / 2 * k / 5)) for k in range(1, 6)] + [(0.56, 0.0)]
    up, r = 0.17, 0.115
    for (x0, z0), (x1, z1) in zip(line, line[1:]):
        m.rod((x0, up, z0), (x1, up, z1), r, COPPER, 12)
        g.rod((x0, up + 0.05, z0), (x1, up + 0.05, z1), 0.085, WHITE, 10)
    for x, z in line[1:-1]:
        m.ball((x, up, z), r, COPPER, detail=12)
        g.ball((x, up + 0.05, z), 0.085, WHITE, detail=10)
    for x, z in (line[0], line[-1]):
        axis = "east" if abs(x) > 0.3 else "south"
        off = 0.0 if (x > 0.3 or z > 0.3) else 0.0
        c = (x - (0.09 if axis == "east" else 0), up, z - (0.09 if z > 0.3 else 0) + (0.0 if axis == "south" else 0) + off)
        m.cylinder(c, r + 0.03, 0.09, COPPER_DARK, sides=14, axis=axis)
    return [m.finish(), g.finish()]


def spring() -> list:
    """Where the fresh water comes from: a mossy well head with a wheel. The water leaves south."""
    m = Model("Spring", seed=9)
    m.cylinder((0, 0, 0), 0.46, 0.62, STONE[0], top=0.42, sides=12, smooth=False)
    m.ring((0, 0.63, 0), 0.4, 0.07, STONE[1], 14, 6, axis="up")
    disc_up(m, (0, 0.6, 0), 0.36, 0.02, "58c4e8", 14)
    m.cylinder((0, 0.17, 0.32), 0.13, 0.36, COPPER_DARK, sides=14, axis="south")
    m.ring((0, 0.98, -0.02), 0.2, 0.026, "c8453a", 18, 6)
    for k in range(4):
        a = math.pi * k / 4
        m.rod((math.cos(a) * 0.2, 0.98 + math.sin(a) * 0.2, -0.02), (-math.cos(a) * 0.2, 0.98 - math.sin(a) * 0.2, -0.02), 0.014, "c8453a", 5)
    m.cylinder((0, 0.98, -0.2), 0.03, 0.2, IRON, sides=8, axis="south")
    m.cylinder((0, 0.55, -0.2), 0.035, 0.45, IRON, sides=8)
    stones_round(m, 0.47, 9, 0.12, 9)
    return [m.finish()]


def drain() -> list:
    m, g = Model("Basin", seed=10), Model("Glow")
    m.ring((0, 0.16, 0), 0.4, 0.12, STONE[1], 18, 7, axis="up")
    m.cylinder((0, 0, 0), 0.44, 0.14, STONE[0], sides=18, smooth=False)
    g.cylinder((0, 0.14, 0), 0.34, 0.045, WHITE, sides=18, smooth=False)
    m.ball((0.3, 0.22, 0.26), 0.1, MOSS[0], (1.3, 0.6, 1.2), 8, lumpy=0.2)
    m.leaf_fan((-0.36, 0.2, 0.2), 4, 0.24, 0.08, "7fae4c", seed=3, rise=0.5)
    return [m.finish(), g.finish()]


def song_stone() -> list:
    m, g = Model("Stone", seed=11), Model("Glow")
    m.cylinder((0, -0.04, 0), 0.5, 0.1, STONE[0], top=0.46, sides=8, smooth=False)
    m.ring((0, 0.06, 0), 0.36, 0.02, STONE[2], 20, 4, axis="up")
    g.cylinder((0, 0.05, 0), 0.34, 0.022, WHITE, sides=20, smooth=False)

    def note() -> None:
        m.cylinder((-0.07, 0.066, 0.1), 0.075, 0.014, "4a4654", sides=12, smooth=False)
        m.quad_slab([(-0.015, 0.066, 0.1), (0.015, 0.066, 0.1), (0.015, 0.066, -0.17), (-0.015, 0.066, -0.17)], 0.014, "4a4654")
        m.quad_slab([(0.015, 0.066, -0.17), (0.015, 0.066, -0.1), (0.13, 0.066, -0.03), (0.13, 0.066, -0.09)], 0.014, "4a4654")
    note()
    return [m.finish(), g.finish()]


def song_box() -> list:
    m = Model("SongBox", seed=12)
    m.box((0, 0.36, 0), (0.86, 0.6, 0.6), "4b4668", 0.04)
    m.box((0, 0.69, 0), (0.94, 0.07, 0.68), GOLD, 0.02)
    m.box((0, 0.05, 0), (0.94, 0.1, 0.68), "35314c", 0.02)
    eye(m, 0, 0.43, 0.312, 0.16)
    m.cylinder((0.43, 0.4, 0), 0.035, 0.14, IRON, sides=8, axis="east")
    m.rod((0.56, 0.4, 0), (0.56, 0.6, 0), 0.022, IRON, 6)
    m.ball((0.6, 0.6, 0), 0.05, "c8453a", detail=10)
    prof = [(0.0, 0.05), (0.2, 0.06), (0.36, 0.09), (0.5, 0.15), (0.6, 0.25), (0.66, 0.38), (0.68, 0.46)]
    rows = []
    for t, r in prof:
        cy, cz = 0.72 + t * 0.95, -0.12 + t * 0.62
        rows.append([(math.cos(2 * math.pi * j / 18) * r * (1 + 0.05 * math.sin(j * math.pi)), cy + math.sin(2 * math.pi * j / 18) * r * 0.55,
                      cz + math.sin(2 * math.pi * j / 18) * r * -0.84) for j in range(18)])
    for flip in (False, True):
        loft(m, rows, lambda i, j, p, flip=flip: lerp("8f6fc0", "c8a9ee", i / 6) if flip else lerp("6c4f9e", "a487d6", i / 6), flip=flip)
    return [m.finish()]


# ------------------------------------------------------------------ the pie, the note
def pie_table() -> list:
    m = Model("Table", seed=13)
    for x in (-0.55, 0.55):
        for z in (-0.28, 0.28):
            m.box((x, 0.36, z), (0.08, 0.72, 0.08), WOOD_DARK, 0.01)
    m.box((0, 0.74, 0), (1.4, 0.06, 0.8), WOOD, 0.015)
    m.box((0, 0.775, 0), (1.0, 0.012, 0.84), "f3ead6")
    for z in (-0.421, 0.421):
        m.box((0, 0.66, z), (1.0, 0.23, 0.012), "f3ead6")
        for k in range(5):
            m.box((-0.4 + k * 0.2, 0.66, z * 1.008), (0.07, 0.232, 0.012), "d9574a")
    m.cylinder((0, 0.78, 0), 0.25, 0.06, "c9c4d4", top=0.31, sides=20)
    # The pie, with a big bite gone.
    crust = [(math.cos(a) * 0.27, math.sin(a) * 0.27) for a in (0.9 + (2 * math.pi - 1.5) * k / 16 for k in range(17))]
    for (x0, z0), (x1, z1) in zip(crust, crust[1:]):
        m.quad_slab([(0, 0.83, 0), (x0, 0.83, z0), (x1, 0.83, z1), (0, 0.83, 0.001)], 0.045, "8b2f55")
        m.rod((x0, 0.875, z0), (x1, 0.875, z1), 0.035, "e0a85a", 7)
    for k in range(-2, 3):
        w = math.sqrt(max(0.0, 0.25 ** 2 - (k * 0.09) ** 2))
        m.rod((max(-w, -0.24), 0.885, k * 0.09), (min(w, 0.02), 0.885, k * 0.09), 0.016, "edbd73", 5)
    rng = random.Random(13)
    for _ in range(12):
        m.ball((rng.uniform(0.1, 0.62), 0.79, rng.uniform(-0.3, 0.36)), rng.uniform(0.012, 0.026), "d99f50", detail=6)
    m.ball((0.42, 0.785, 0.12), 0.05, "8b2f55", (1.4, 0.2, 1), 8)
    return [m.finish()]


def note_post() -> list:
    m = Model("Post", seed=14)
    m.cylinder((0, 0, 0), 0.055, 1.05, WOOD_DARK, top=0.045, sides=8)
    m.box((0, 1.05, 0.03), (0.62, 0.5, 0.05), WOOD, 0.015)
    m.quad_slab([(-0.2, 0, 0), (0.2, 0, 0), (0.2, 0, 0.001), (-0.2, 0, 0.001)], 0.001, WOOD)

    def paper() -> None:
        m.box((0, 1.06, 0.062), (0.42, 0.34, 0.01), "f7efd8")
        for k in range(4):
            m.box((-0.03 if k == 3 else 0, 1.15 - k * 0.055, 0.069), (0.24 if k == 3 else 0.32, 0.013, 0.004), "6b6478")
        m.ball((0, 1.21, 0.075), 0.02, "c8453a", detail=8)
    paper()
    eye(m, 0.11, 0.97, 0.072, 0.035, "4b4668", 0.005)
    stones_round(m, 0.12, 5, 0.08, 14)
    return [m.finish()]


# ------------------------------------------------------------------ the doors to the hidden rooms
def mill_hatch() -> list:
    """A low barn door in a frame of its own, to stand against a wall."""
    m = Model("Frame", seed=15)
    m.box((0, 0.98, -0.09), (1.42, 1.96, 0.05), HOLE)
    for side in (-1, 1):
        m.box((side * 0.76, 1.0, 0.0), (0.16, 2.0, 0.24), WOOD_DARK, 0.02)
    m.box((0, 2.05, 0.0), (1.86, 0.18, 0.28), WOOD_DARK, 0.02)
    m.box((0, 0.03, 0.06), (1.6, 0.08, 0.36), STONE[1], 0.02)
    m.cylinder((0, 2.32, -0.02), 0.13, 0.05, "f3ead6", sides=16, axis="south", smooth=False)
    eye(m, 0, 2.34, 0.04, 0.07, "4b4668", 0.009)
    d = Model("Door", seed=16)
    for k in range(5):
        d.box((-0.54 + k * 0.27, 0.99, 0.0), (0.255, 1.84, 0.07), PLANK[k % 4], 0.012)
    for up in (0.3, 1.66):
        d.box((0, up, 0.05), (1.3, 0.13, 0.04), WOOD_DARK, 0.01)
    d.rod((-0.55, 0.36, 0.055), (0.55, 1.6, 0.055), 0.045, WOOD_DARK, 4)
    d.ball((0.52, 0.98, 0.075), 0.045, GOLD, detail=10)
    return [m.finish(), own_origin(d.finish(), (-0.68, 0.0, 0.0))]


def cave_mouth() -> list:
    """Boulders round a dark hole with a curtain of ivy (the "Door")."""
    m = Model("Cave", seed=17)
    rng = random.Random(17)
    m.arched_pane(0, 0, 1.6, 1.1, -0.35, -0.3, HOLE, sides=12)
    for k in range(13):
        a = math.pi * (-0.08 + 1.16 * k / 12)
        r = 1.08 + rng.uniform(-0.06, 0.1)
        up = max(0.12, 1.02 + math.sin(a) * r)
        m.ball((math.cos(a) * r, up if math.sin(a) > 0.05 else 0.35 + 0.3 * (k % 2), rng.uniform(-0.16, 0.06)), rng.uniform(0.3, 0.42), STONE[k % 3], (1, 0.95, 1.1), 9,
               lumpy=0.3, smooth=False)
    for side in (-1, 1):
        m.ball((side * 1.12, 0.2, 0.05), 0.46, STONE[(side + 1) // 2], (0.9, 1.1, 1.0), 9, lumpy=0.3, smooth=False)
        m.ball((side * 1.1, 0.72, -0.05), 0.4, STONE[2], (0.9, 1.0, 1.0), 9, lumpy=0.3, smooth=False)
    for k in range(8):
        a = math.pi * (0.1 + 0.8 * k / 7)
        m.ball((math.cos(a) * 1.15, 1.2 + math.sin(a) * 1.15, 0.12), rng.uniform(0.14, 0.22), MOSS[k % 3], (1.4, 0.6, 1.0), 8, lumpy=0.2)
    d = Model("Door", seed=18)
    for k in range(9):
        x = -0.68 + k * 0.17
        long = 1.3 + 0.18 * math.sin(k * 2.1)
        top = 1.12 + math.sqrt(max(0.0, 0.8 ** 2 - x * x)) - 0.08
        d.rod((x, top, -0.2), (x + 0.03, top - long, -0.17), 0.013, "4c6b34", 4)
        for j in range(7):
            d.ball((x + 0.05 * (1 if j % 2 else -1), top - long * (j + 0.6) / 7, -0.17), 0.055, ["6f9a4a", "86b356", "5c8440"][(j + k) % 3], (1, 0.8, 0.35), 6)
    return [m.finish(), own_origin(d.finish(), (-0.8, 0.0, -0.2))]


def hush_door() -> list:
    """The hideout's round stone door, with the eye on it, in a mossy arch."""
    m = Model("Arch", seed=19)
    m.arched_pane(0, 0, 1.9, 1.05, -0.3, -0.24, HOLE, sides=14)
    m.arch(0, 1.05, 0.95, 1.32, -0.34, 0.16, STONE[0], sides=11)
    for side in (-1, 1):
        for k in range(3):
            m.box((side * 1.135, 0.18 + k * 0.36, -0.09), (0.37, 0.35, 0.5), STONE[(k + side) % 3], 0.03)
    m.box((0, 0.03, 0.1), (2.5, 0.08, 0.6), STONE[2], 0.02)
    for k in range(9):
        a = math.pi * (0.06 + 0.88 * k / 8)
        m.ball((math.cos(a) * 1.3, 1.1 + math.sin(a) * 1.3, 0.0), 0.17 + 0.05 * math.sin(k * 2.2), MOSS[k % 3], (1.4, 0.6, 1.3), 8, lumpy=0.2)
    d = Model("Door", seed=20)
    d.cylinder((0, 1.0, -0.2), 0.96, 0.2, "615d73", sides=26, axis="south", smooth=False)
    d.cylinder((0, 1.0, 0.0), 0.8, 0.05, "716c86", sides=26, axis="south", smooth=False)
    eye(d, 0, 1.12, 0.06, 0.42, MARK, 0.035)
    return [m.finish(), own_origin(d.finish(), (-0.95, 0.0, -0.1))]


# ------------------------------------------------------------------ the storehouse
def crate(top_only: bool = False) -> list:
    m = Model("Crate", seed=21)
    s, up0 = 1.06, (-1.02 if top_only else 0.0)
    m.box((0, up0 + s / 2, 0), (s - 0.08, s - 0.08, s - 0.08), PLANK[2])
    for x in (-1, 1):
        for z in (-1, 1):
            m.box((x * (s / 2 - 0.06), up0 + s / 2, z * (s / 2 - 0.06)), (0.13, s, 0.13), WOOD_DARK, 0.015)
        for up in (0.065, s - 0.065):
            m.box((x * (s / 2 - 0.05), up0 + up, 0), (0.11, 0.13, s - 0.2), WOOD, 0.012)
            m.box((0, up0 + up, x * (s / 2 - 0.05)), (s - 0.2, 0.13, 0.11), WOOD, 0.012)
    for k in range(4):
        m.box((-0.36 + k * 0.24, up0 + s - 0.035, 0), (0.22, 0.05, s - 0.22), PLANK[k], 0.01)
    if not top_only:
        for z in (-1, 1):
            m.rod((-0.4, 0.14, z * 0.5), (0.4, 0.92, z * 0.5), 0.04, WOOD, 4)
            m.rod((z * 0.5, 0.14, -0.4), (z * 0.5, 0.92, 0.4), 0.04, WOOD, 4)
        for z, back in ((0.545, False),):
            eye(m, 0.0, 0.56, z, 0.16, "f3ead6", 0.013)
    return [m.finish()]


def hole() -> list:
    m = Model("Hole", seed=22)
    s = 1.2
    m.quad_slab([(-s / 2, 0.012, -s / 2), (s / 2, 0.012, -s / 2), (s / 2, 0.012, s / 2), (-s / 2, 0.012, s / 2)], 0.004, "0f0c14")
    m.quad_slab([(-0.42, 0.017, -0.42), (0.42, 0.017, -0.42), (0.42, 0.017, 0.42), (-0.42, 0.017, 0.42)], 0.003, "050308")
    for side in (-1, 1):
        for k in range(4):
            j = 0.03 * math.sin(k * 2.7 + side)
            m.box((side * (s / 2 - 0.05), 0.03, -0.45 + k * 0.3), (0.12 + j, 0.05, 0.28), PLANK[k], 0.01)
            m.box((-0.45 + k * 0.3, 0.03, side * (s / 2 - 0.05)), (0.28, 0.05, 0.12 + j), PLANK[(k + 2) % 4], 0.01)
    return [m.finish()]


def lever() -> list:
    m = Model("Lever", seed=23)
    m.box((0, 0.1, 0), (0.5, 0.2, 0.34), IRON, 0.03)
    m.box((0, 0.22, 0), (0.36, 0.05, 0.2), GOLD, 0.01)
    m.rod((0, 0.2, 0), (0.24, 0.86, 0), 0.035, "8a8494", 8)
    m.ball((0.255, 0.9, 0), 0.085, "c8453a", detail=12)
    return [m.finish()]


# ------------------------------------------------------------------ the wind
def kite() -> list:
    m = Model("Kite", seed=24)
    pts = [(0, 0.55), (0.4, 0.12), (0, -0.62), (-0.4, 0.12)]
    tints = ["e8574a", "f2c14e", "4fa3d8", "6fbf73"]
    for k in range(4):
        a, b = pts[k], pts[(k + 1) % 4]
        for z0, z1 in ((0.0, 0.012),):
            m.plate([(0, 0.12), a, b] if k in (0, 3) else [(0, 0.12), a, b], z0, z1, tints[k])
    m.rod((0, 0.55, -0.01), (0, -0.62, -0.01), 0.014, WOOD_DARK, 5)
    m.rod((-0.4, 0.12, -0.01), (0.4, 0.12, -0.01), 0.014, WOOD_DARK, 5)
    for side in (-1, 1):
        m.ball((side * 0.11, 0.2, 0.02), 0.035, "2b2937", (1, 1.2, 0.4), 8)
    for k in range(6):
        a = math.pi * (1.15 + 0.7 * k / 6)
        b = math.pi * (1.15 + 0.7 * (k + 1) / 6)
        m.rod((math.cos(a) * 0.15, 0.09 + math.sin(a) * 0.1, 0.02), (math.cos(b) * 0.15, 0.09 + math.sin(b) * 0.1, 0.02), 0.011, "2b2937", 5)
    last = (0, -0.62, 0)
    for k in range(6):
        nxt = (0.09 * math.sin(k * 1.4), -0.62 - 0.16 * (k + 1), 0.03 * math.cos(k))
        m.rod(last, nxt, 0.008, "f3ead6", 4)
        for side in (-1, 1):
            m.ball((nxt[0] + side * 0.045, nxt[1], nxt[2]), 0.045, tints[k % 4], (1.2, 0.7, 0.4), 6)
        last = nxt
    return [m.finish()]


def kite_stand() -> list:
    m, g = Model("Stand", seed=25), Model("Glow")
    m.cylinder((0, 0, 0), 0.05, 1.5, WOOD_DARK, sides=8)
    m.box((0, 1.5, 0), (0.7, 0.07, 0.09), WOOD, 0.015)
    for side in (-1, 1):
        m.rod((side * 0.3, 1.5, 0), (side * 0.3, 1.68, 0.05), 0.022, WOOD_DARK, 6)
    g.ball((0, 0.98, 0.03), 0.11, WHITE, (1, 1, 0.5), 12)
    m.ring((0, 0.98, 0.03), 0.12, 0.025, GOLD, 16, 5)
    stones_round(m, 0.14, 6, 0.1, 25)
    return [m.finish(), g.finish()]


def wind_wheel() -> list:
    """Blows north: its blades stand in the north, a big arrow on the ground points there."""
    m, g = Model("Wheel", seed=26), Model("Glow")
    disc_up(m, (0, 0, 0), 0.5, 0.07, STONE[0], 20, top=0.47)
    m.cylinder((0, 0.05, 0.1), 0.09, 1.0, "f3ead6", top=0.065, sides=10)
    for up, t in ((0.3, "e8574a"), (0.62, "e8574a")):
        m.cylinder((0, up, 0.1), 0.085, 0.14, t, top=0.078, sides=10)
    m.cylinder((0, 1.12, -0.12), 0.1, 0.36, "4fa3d8", sides=12, axis="south")
    m.ball((0, 1.12, 0.24), 0.1, "4fa3d8", detail=12)
    g.quad_slab([(-0.07, 0.075, -0.1), (0.07, 0.075, -0.1), (0.07, 0.075, -0.3), (-0.07, 0.075, -0.3)], 0.02, WHITE)
    g.quad_slab([(-0.18, 0.075, -0.29), (0.18, 0.075, -0.29), (0.001, 0.075, -0.47), (-0.001, 0.075, -0.47)], 0.02, WHITE)
    b = Model("Blades", seed=27)
    b.cylinder((0, 1.12, -0.2), 0.08, 0.09, GOLD, sides=12, axis="south")
    for k in range(4):
        a = math.pi / 2 * k + 0.3
        c, s = math.cos(a), math.sin(a)
        outline = [(c * 0.07 - s * 0.03, 1.12 + s * 0.07 + c * 0.03), (c * 0.07 + s * 0.03, 1.12 + s * 0.07 - c * 0.03),
                   (c * 0.5 + s * 0.02, 1.12 + s * 0.5 - c * 0.02), (c * 0.46 - s * 0.17, 1.12 + s * 0.46 + c * 0.17)]
        b.plate(outline, -0.185, -0.165, ["e8574a", "f2c14e", "6fbf73", "4fa3d8"][k])
    return [m.finish(), g.finish(), own_origin(b.finish(), (0, 1.12, -0.17))]


# ------------------------------------------------------------------ the snoring cave
def lantern() -> list:
    m, g = Model("Lantern", seed=28), Model("Glow")
    disc_up(m, (0, 0, 0), 0.1, 0.03, IRON, 8)
    disc_up(m, (0, 0.21, 0), 0.11, 0.06, IRON, 8, top=0.04)
    for k in range(4):
        a = math.pi / 4 + math.pi / 2 * k
        m.rod((math.sin(a) * 0.085, 0.02, math.cos(a) * 0.085), (math.sin(a) * 0.085, 0.22, math.cos(a) * 0.085), 0.009, IRON, 5)
    m.ring((0, 0.31, 0), 0.05, 0.01, IRON, 12, 4)
    g.ball((0, 0.12, 0), 0.075, WHITE, (1, 1.15, 1), 10)
    return [m.finish(), g.finish()]


def mirror() -> list:
    """Turn 0: a "/" seen from above (north up): its face runs from south west to north east."""
    m, g = Model("Mirror", seed=29), Model("Glow")
    disc_up(m, (0, 0, 0), 0.36, 0.09, STONE[0], 16, top=0.32)
    m.cylinder((0, 0.08, 0), 0.06, 0.5, GOLD, sides=10)
    for side in (0, 180):
        def face(side=side) -> None:
            m.cylinder((0, 1.0, 0.0), 0.42, 0.04, GOLD, sides=24, axis="south", smooth=False)
            g.cylinder((0, 1.0, 0.035), 0.35, 0.014, "cfe9f6", sides=24, axis="south", smooth=False)
        m.turned(45 + side, (0, 0, 0), lambda: m.cylinder((0, 1.0, 0.0), 0.42, 0.04, GOLD, sides=24, axis="south", smooth=False))
        g.turned(45 + side, (0, 0, 0), lambda: g.cylinder((0, 1.0, 0.035), 0.35, 0.014, WHITE, sides=24, axis="south", smooth=False))
    return [m.finish(), g.finish()]


def dark_post() -> list:
    m = Model("Post", seed=30)
    rng = random.Random(30)
    for k in range(5):
        m.cylinder((rng.uniform(-0.03, 0.03), k * 0.32, rng.uniform(-0.03, 0.03)), 0.42 - 0.03 * k, 0.33, STONE[k % 3], top=0.4 - 0.03 * k, sides=9, smooth=False)
    m.cylinder((0, 1.6, 0), 0.3, 0.4, STONE[1], top=0.03, sides=9, smooth=False)
    return [m.finish()]


def sun_lamp() -> list:
    """Throws its light north."""
    m, g = Model("SunLamp", seed=31), Model("Glow")
    disc_up(m, (0, 0, 0), 0.36, 0.1, STONE[0], 16, top=0.32)
    m.cylinder((0, 0.1, 0), 0.07, 0.65, IRON, sides=10)
    m.cylinder((0, 1.0, -0.26), 0.29, 0.5, GOLD, top=0.2, sides=18, axis="south")
    m.ball((0, 1.0, 0.24), 0.2, GOLD, (1, 1, 0.8), 14)
    g.cylinder((0, 1.0, -0.3), 0.25, 0.05, WHITE, sides=18, axis="south", smooth=False)
    return [m.finish(), g.finish()]


def sun_eye() -> list:
    """What the light should reach: a sun of gold in a stone, looking south."""
    m, g = Model("SunEye", seed=32), Model("Glow")
    m.box((0, 0.8, -0.1), (0.95, 1.6, 0.3), STONE[0], 0.05)
    for k in range(12):
        a = 2 * math.pi * k / 12
        m.rod((math.cos(a) * 0.29, 1.0 + math.sin(a) * 0.29, 0.07), (math.cos(a) * 0.4, 1.0 + math.sin(a) * 0.4, 0.07), 0.026, GOLD, 5)
    m.ring((0, 1.0, 0.06), 0.25, 0.03, GOLD, 22, 6)
    g.ball((0, 1.0, 0.05), 0.22, WHITE, (1, 1, 0.45), 16)
    return [m.finish(), g.finish()]


# ------------------------------------------------------------------ the stars
def map_piece() -> list:
    m = Model("Piece", seed=33)

    def paper() -> None:
        pts = [(-0.24, -0.16), (0.1, -0.2), (0.24, -0.04), (0.18, 0.18), (-0.02, 0.13), (-0.2, 0.2)]
        cx, cz = 0.0, 0.0
        for a, b in zip(pts, pts[1:] + pts[:1]):
            m.quad_slab([(cx, 0.1, cz), (a[0], 0.1, a[1]), (b[0], 0.1, b[1]), (cx, 0.1, cz + 0.001)], 0.012, "efe0b6")
        for x, z in ((-0.1, -0.05), (0.08, 0.04), (0.12, -0.1)):
            m.cylinder((x, 0.112, z), 0.024, 0.008, "4b4668", sides=8, smooth=False)
        m.rod((-0.1, 0.118, -0.05), (0.08, 0.118, 0.04), 0.006, "4b4668", 4)
    m.tilted(28, (0, 0.1, 0), paper)
    stones_round(m, 0.14, 4, 0.08, 33)
    return [m.finish()]


def star_shape(r: float, inner: float = 0.48, turn: float = 0.0) -> list:
    return [(math.sin(math.pi * k / 5 + turn) * (r if k % 2 == 0 else r * inner), -math.cos(math.pi * k / 5 + turn) * (r if k % 2 == 0 else r * inner)) for k in range(10)]


def star_stone(big: bool) -> list:
    m, g = Model("Stone", seed=34), Model("Glow")
    r = 0.42 if big else 0.32
    m.cylinder((0, 0, 0), r + 0.08, 0.16, "6e6a88", top=r + 0.02, sides=10, smooth=False)
    pts = star_shape(r * 0.86)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        g.quad_slab([(0, 0.16, 0), (a[0], 0.16, a[1]), (b[0], 0.16, b[1]), (0, 0.16, 0.001)], 0.05, WHITE)
    return [m.finish(), g.finish()]


# The picture on the map, and the stones round it on the ground (data/story/quests/torn-star-map.json has the same spots, in this order).
STARS = [(-2.2, 1.6), (-3.0, -0.6), (-1.2, -1.9), (0.4, -0.7), (2.1, -1.8), (3.1, 0.2), (1.5, 1.5)]


def star_easel() -> list:
    """The map in its frame: the first star is the big one, a line runs from star to star."""
    m = Model("Easel", seed=35)
    for side in (-1, 1):
        m.rod((side * 0.62, 0.0, 0.12), (side * 0.36, 1.9, -0.04), 0.035, WOOD_DARK, 6)
    m.rod((0, 0.0, -0.55), (0, 1.8, -0.06), 0.035, WOOD_DARK, 6)
    m.box((0, 0.62, 0.09), (1.5, 0.07, 0.14), WOOD, 0.015)
    m.box((0, 1.17, 0.03), (1.62, 1.12, 0.05), WOOD_DARK, 0.02)
    m.box((0, 1.17, 0.062), (1.5, 1.0, 0.02), "2f2b52")
    k = 0.205

    def spot(p: tuple) -> tuple:
        return (p[0] * k, 1.17 - p[1] * k, 0.085)
    for a, b in zip(STARS, STARS[1:]):
        m.rod(spot(a), spot(b), 0.009, "f2d06a", 5)
    for i, p in enumerate(STARS):
        x, up, z = spot(p)
        pts = [(x + u, up - v) for u, v in star_shape(0.085 if i == 0 else 0.05)]
        m.plate([(x, up)] + [pts[0]] + [pts[1]], z - 0.01, z + 0.012, "fff1b0")
        for a, b in zip(pts, pts[1:] + pts[:1]):
            m.plate([(x, up), a, b], z - 0.01, z + 0.012, "fff1b0")
    return [m.finish()]


# ------------------------------------------------------------------ the hideout
def plate(kind: str) -> list:
    """A round stone to stand on, with a picture of who belongs there: a wool hat, a shell, a key, a feather."""
    m = Model("Plate", seed=36)
    m.cylinder((0, 0, 0), 0.6, 0.09, STONE[0], top=0.56, sides=20, smooth=False)
    m.ring((0, 0.09, 0), 0.5, 0.02, GOLD, 26, 4, axis="up")
    up = 0.095

    def flat(points: list, tint: str) -> None:
        cx = sum(p[0] for p in points) / len(points)
        cz = sum(p[1] for p in points) / len(points)
        for a, b in zip(points, points[1:] + points[:1]):
            m.quad_slab([(cx, up, cz), (a[0], up, a[1]), (b[0], up, b[1]), (cx, up, cz + 0.001)], 0.018, tint)
    if kind == "hat":
        flat([(-0.26, 0.12)] + [(math.cos(math.pi * (1 + k / 8)) * 0.26, 0.05 + math.sin(math.pi * (1 + k / 8)) * 0.27) for k in range(9)] + [(0.26, 0.12)], "e0555f")
        flat([(-0.3, 0.08), (0.3, 0.08), (0.3, 0.2), (-0.3, 0.2)], "f6eedd")
        m.ball((0, up + 0.03, -0.27), 0.075, "f6eedd", (1, 0.6, 1), 10)
    elif kind == "shell":
        flat([(0, 0.26)] + [(math.cos(math.pi * (1 + k / 10)) * 0.32, 0.02 + math.sin(math.pi * (1 + k / 10)) * 0.3) for k in range(11)], "f3a7b4")
        for k in range(1, 6):
            a = math.pi * (1 + k / 6)
            m.rod((0, up + 0.022, 0.22), (math.cos(a) * 0.29, up + 0.022, 0.02 + math.sin(a) * 0.27), 0.01, "fbe3e0", 4)
    elif kind == "key":
        m.ring((-0.17, up + 0.01, 0), 0.12, 0.035, GOLD, 18, 5, axis="up")
        m.box((0.1, up + 0.012, 0), (0.4, 0.03, 0.06), GOLD)
        for x in (0.18, 0.27):
            m.box((x, up + 0.012, 0.07), (0.05, 0.03, 0.12), GOLD)
    else:
        spine = [(-0.24 + 0.48 * k / 8, 0.22 - 0.44 * k / 8 - 0.05 * math.sin(math.pi * k / 8)) for k in range(9)]
        for k in range(1, 9):
            (x0, z0), (x1, z1) = spine[k - 1], spine[k]
            w0, w1 = 0.11 * math.sin(math.pi * min(1, (k - 1) / 7.4 + 0.02)), 0.11 * math.sin(math.pi * k / 8.4)
            d = math.hypot(x1 - x0, z1 - z0)
            nx, nz = -(z1 - z0) / d, (x1 - x0) / d
            for s, t in ((1, "6fb7e8"), (-1, "8fd0f4")):
                m.quad_slab([(x0, up, z0), (x1, up, z1), (x1 + nx * w1 * s, up, z1 + nz * w1 * s), (x0 + nx * w0 * s, up, z0 + nz * w0 * s)], 0.018, t)
        for a, b in zip(spine, spine[1:]):
            m.rod((a[0], up + 0.022, a[1]), (b[0], up + 0.022, b[1]), 0.009, "f6f0e2", 4)
    return [m.finish()]


def big_pot() -> list:
    m, g = Model("Pot", seed=37), Model("Glow")
    prof = [(0.45, 0.16), (0.7, 0.24), (0.86, 0.45), (0.88, 0.7), (0.78, 0.93), (0.74, 1.02), (0.84, 1.08), (0.86, 1.13), (0.76, 1.14), (0.7, 1.0)]
    loft(m, [[(math.sin(2 * math.pi * j / 26) * r, u, math.cos(2 * math.pi * j / 26) * r) for j in range(26)] for r, u in prof],
         lambda i, j, p: lerp("35324a", "5a5674", 0.25 + 0.06 * i + 0.25 * max(0.0, math.sin(j * 0.24 + 0.5))))
    m.cylinder((0, 0.12, 0), 0.5, 0.08, "2b2937", sides=16)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        m.rod((math.sin(a) * 0.72, 0.0, math.cos(a) * 0.72), (math.sin(a) * 0.6, 0.35, math.cos(a) * 0.6), 0.06, "2b2937", 8)
    for k in range(5):
        a = 1.26 * k
        m.rod((math.sin(a) * 0.35, 0.03, math.cos(a) * 0.35), (math.sin(a + 2.6) * 0.2, 0.09, math.cos(a + 2.6) * 0.2), 0.05, WOOD_DARK, 6)
    g.cylinder((0, 0.98, 0), 0.73, 0.03, WHITE, sides=24, smooth=False)
    for x, z, r in ((0.25, 0.2, 0.1), (-0.3, 0.05, 0.075), (0.02, -0.32, 0.085), (0.4, -0.18, 0.05)):
        g.ball((x, 1.01, z), r, WHITE, (1, 0.55, 1), 10)
    eye(m, 0, 0.68, 0.885, 0.2)
    m.arch(0, 1.05, 0.92, 1.0, -0.9, -0.78, GOLD, sides=16)
    out = [None, g.finish()]
    for k in range(3):
        a = math.pi * (0.72 - 0.22 * k)
        lamp = Model("Lamp%d" % k)
        c = (math.cos(a) * 0.96, 1.05 + math.sin(a) * 0.96, -0.76)
        lamp.ball(c, 0.13, WHITE, detail=14)
        m.ring((c[0], c[1], c[2] - 0.02), 0.135, 0.025, GOLD, 16, 5)
        out.append(own_origin(lamp.finish(), c))
    out[0] = m.finish()
    return out


def jar() -> list:
    m, g = Model("Jar", seed=38), Model("Glow")
    m.box((0, 0.2, 0), (0.62, 0.4, 0.62), WOOD_DARK, 0.04)
    m.box((0, 0.42, 0), (0.7, 0.06, 0.7), WOOD, 0.015)
    prof = [(0.0, 0.46), (0.2, 0.46), (0.27, 0.54), (0.28, 0.74), (0.22, 0.88), (0.13, 0.95), (0.13, 1.02)]
    loft(g, [[(math.sin(2 * math.pi * j / 18) * r, u, math.cos(2 * math.pi * j / 18) * r) for j in range(18)] for r, u in prof], lambda i, j, p: (1, 1, 1))
    m.ring((0, 0.99, 0), 0.135, 0.025, GOLD, 16, 5, axis="up")
    m.cylinder((0, 1.0, 0), 0.1, 0.1, "a87742", top=0.12, sides=12)
    m.ball((-0.17, 0.76, 0.2), 0.045, WHITE, (0.7, 1.5, 0.4), 8)
    return [m.finish(), g.finish()]


THINGS = {"goose": goose, "shore-lamp": shore_lamp, "lens-red": lambda: lens("f04a40"), "lens-green": lambda: lens("4fcf5e"),
          "lens-blue": lambda: lens("4a9bff"), "boat": boat, "buoy": buoy, "water-rock": water_rock, "tile-line": lambda: tile(False),
          "tile-bend": lambda: tile(True), "spring": spring, "drain": drain, "song-stone": song_stone, "song-box": song_box, "pie-table": pie_table,
          "note-post": note_post, "mill-hatch": mill_hatch, "cave-mouth": cave_mouth, "hush-door": hush_door, "crate": crate,
          "crate-top": lambda: crate(True), "hole": hole, "lever": lever, "kite": kite, "kite-stand": kite_stand, "wind-wheel": wind_wheel,
          "lantern": lantern, "mirror": mirror, "dark-post": dark_post, "sun-lamp": sun_lamp, "sun-eye": sun_eye, "map-piece": map_piece,
          "star-stone": lambda: star_stone(False), "star-first": lambda: star_stone(True), "star-easel": star_easel,
          "plate-hat": lambda: plate("hat"), "plate-shell": lambda: plate("shell"), "plate-key": lambda: plate("key"),
          "plate-feather": lambda: plate("feather"), "big-pot": big_pot, "jar": jar}


def main() -> None:
    a = args()
    for name in (a.only.split(",") if a.only else THINGS):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        obs = THINGS[name]()
        total = sum(tris(ob) for ob in obs)
        print("%s: %d triangles" % (name, total))
        if total > MOST:
            raise SystemExit("%s: %d triangles, over %d" % (name, total, MOST))
        export(obs, os.path.join(a.out, name + ".glb"), os.path.join(a.blend_dir, name + ".blend"))


main()
