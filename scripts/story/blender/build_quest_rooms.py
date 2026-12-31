"""Builds the rooms only the secret quests lead to (scripts/story/quests/quest_room.gd), in headless Blender, into
assets/story/quests/room-<id>.glb: the storehouse where up is down, the snoring cave and the Hush's hideout, with the eggs on its
shelves (shelf-eggs-gray, shelf-eggs-warm).

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P scripts/story/blender/build_quest_rooms.py -- --out assets/story/quests --blend-dir <scratch folder> \
      [--only room-den]

Godot's axes (x, up, south), from the middle of the floor; the way in is in the middle of the south side. The walls are single
skins that look inwards, so the one between the camera and the tamer never hides the room. What blocks is quest_room.gd's: a
piece moved here moves there too.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from hearth_kit import Model, args, colour, export, tris  # noqa: E402
from quest_kit import HOLE, MARK, MOSS, WOOD, WOOD_DARK, lerp, loft  # noqa: E402

GOLD = "d9a441"
PAPER = "f3ead6"
TALL = 3.5
DOOR = 0.8
MOST = 34000


def shade(tint: tuple, k: float) -> tuple:
    return tuple(min(1.0, max(0.0, c * k)) for c in tint)


def quad(m: Model, a: tuple, b: tuple, c: tuple, d: tuple, low: tuple, high: tuple = None) -> None:
    """a, b along the bottom (left to right as seen), c, d along the top above them."""
    high = high or low
    loft(m, [[c, d], [a, b]], lambda i, j, p: low if i else high, closed=False, smooth=False, flip=True)


def sides(w: float, d: float) -> list:
    """The four walls as (from, to) from left to right, seen from inside; the south one in two, round the way in."""
    x, z = w / 2, d / 2
    return [((-x, -z), (x, -z)), ((x, -z), (x, z)), ((x, z), (DOOR, z)), ((-DOOR, z), (-x, z)), ((-x, z), (-x, -z))]


def boards(m: Model, w: float, d: float, wide: float, tints: list, seed: int, tall: float = TALL, foot: float = 0.82) -> None:
    rng = random.Random(seed)
    for (x0, z0), (x1, z1) in sides(w, d):
        long = math.hypot(x1 - x0, z1 - z0)
        n = max(1, round(long / wide))
        for k in range(n):
            u, v = k / n, (k + 1) / n
            tint = shade(colour(rng.choice(tints)), rng.uniform(0.94, 1.05))
            p, q = (x0 + (x1 - x0) * u, z0 + (z1 - z0) * u), (x0 + (x1 - x0) * v, z0 + (z1 - z0) * v)
            quad(m, (p[0], 0, p[1]), (q[0], 0, q[1]), (p[0], tall, p[1]), (q[0], tall, q[1]), shade(tint, foot), tint)


def floor_boards(m: Model, w: float, d: float, wide: float, tints: list, seed: int) -> None:
    rng = random.Random(seed)
    n = round(w / wide)
    for k in range(n):
        x0, x1 = -w / 2 + w * k / n + 0.012, -w / 2 + w * (k + 1) / n - 0.012
        z = -d / 2
        while z < d / 2:
            z1 = min(d / 2, z + rng.uniform(1.6, 3.4))
            tint = shade(colour(rng.choice(tints)), rng.uniform(0.93, 1.05))
            loft(m, [[(x0, 0.0, z), (x1, 0.0, z)], [(x0, 0.0, z1 - 0.02), (x1, 0.0, z1 - 0.02)]], lambda i, j, p: tint, closed=False, smooth=False, flip=True)
            z = z1
    under(m, w, d, "3b2a20")


def under(m: Model, w: float, d: float, tint: str) -> None:
    loft(m, [[(-w / 2 - 0.1, -0.012, -d / 2 - 0.1), (w / 2 + 0.1, -0.012, -d / 2 - 0.1)], [(-w / 2 - 0.1, -0.012, d / 2 + 0.1), (w / 2 + 0.1, -0.012, d / 2 + 0.1)]],
         lambda i, j, p: colour(tint), closed=False, smooth=False, flip=True)


def rim(m: Model, w: float, d: float, tint: str, tall: float = TALL, thick: float = 0.16, three: bool = True) -> None:
    """The top edge of the back and side walls."""
    x, z = w / 2, d / 2
    m.box((0, tall + 0.05, -z - thick / 2), (w + 2 * thick, 0.12, thick + 0.06), tint, 0.02)
    if three:
        for side in (-1, 1):
            m.box((side * (x + thick / 2), tall + 0.05, 0), (thick + 0.06, 0.12, d), tint, 0.02)


def ceiling(m: Model, w: float, d: float, wide: float, tints: list, seed: int, up: float = TALL) -> None:
    """Boards overhead that only show from below."""
    rng = random.Random(seed)
    n = round(w / wide)
    for k in range(n):
        x0, x1 = -w / 2 + w * k / n, -w / 2 + w * (k + 1) / n
        tint = shade(colour(rng.choice(tints)), rng.uniform(0.94, 1.05))
        loft(m, [[(x0, up, -d / 2), (x1, up, -d / 2)], [(x0, up, d / 2), (x1, up, d / 2)]], lambda i, j, p: tint, closed=False, smooth=False)


def door_mat(m: Model, d: float, tint: str, line: str) -> None:
    m.box((0, 0.012, d / 2 - 0.55), (1.5, 0.024, 0.9), tint, 0.008)
    m.box((0, 0.018, d / 2 - 0.55), (1.26, 0.024, 0.66), line, 0.008)


def closed_eye(m: Model, x: float, up: float, z: float, size: float, tint: str, thick: float, over: bool = False) -> None:
    """The mark of the Hush on the north wall (`over`: standing on its head)."""
    s = -1 if over else 1
    steps = 12
    pts = [(x + math.cos(math.pi * (0.1 + 0.8 * k / steps)) * size, up - s * math.sin(math.pi * (0.1 + 0.8 * k / steps)) * size * 0.62) for k in range(steps + 1)]
    for p, q in zip(pts, pts[1:]):
        m.rod((*p, z), (*q, z), thick, tint, 5)
    for k in (2.4, 6, 9.6):
        a = math.pi * (0.1 + 0.8 * k / steps)
        c, n = math.cos(a), math.sin(a)
        m.rod((x + c * size, up - s * n * size * 0.62, z), (x + c * size * 1.42, up - s * n * size * 0.98, z), thick * 0.9, tint, 5)


# ------------------------------------------------------------------ up is down
def on_head(m: Model, x: float, z: float, tall: float, turn: float, build) -> None:
    """What `build` makes standing at the origin, `tall` high, standing on its head at x, z."""
    m.moved((x, 0, z), lambda: m.turned(turn, (0, 0, 0), lambda: m.tilted(180, (0, tall / 2, 0), build)))


def table(m: Model, w: float, d: float, tall: float, tint: str) -> None:
    m.box((0, tall - 0.04, 0), (w, 0.08, d), tint, 0.02)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.cylinder((sx * (w / 2 - 0.1), 0, sz * (d / 2 - 0.1)), 0.035, tall - 0.08, WOOD_DARK, top=0.055, sides=8)
            m.ball((sx * (w / 2 - 0.1), 0.03, sz * (d / 2 - 0.1)), 0.055, WOOD_DARK, detail=8)


def chair(m: Model, tint: str) -> None:
    m.box((0, 0.45, 0), (0.46, 0.06, 0.44), WOOD, 0.015)
    m.box((0, 0.5, 0.01), (0.4, 0.06, 0.38), tint, 0.025)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.cylinder((sx * 0.19, 0, sz * 0.18), 0.024, 0.43, WOOD_DARK, top=0.03, sides=7)
        m.rod((sx * 0.19, 0.45, -0.2), (sx * 0.17, 0.98, -0.25), 0.026, WOOD_DARK, 7)
    for up in (0.66, 0.8, 0.94):
        m.box((0, up, -0.235), (0.36, 0.07, 0.03), WOOD, 0.01)


def tall_clock(m: Model) -> None:
    m.box((0, 0.14, 0), (0.62, 0.28, 0.42), WOOD_DARK, 0.03)
    m.box((0, 0.85, 0), (0.46, 1.16, 0.32), WOOD, 0.02)
    m.box((0, 0.85, 0.165), (0.26, 0.86, 0.02), HOLE)
    m.rod((0, 1.24, 0.18), (0.06, 0.66, 0.18), 0.014, GOLD, 6)
    m.ball((0.065, 0.6, 0.18), 0.075, GOLD, (1, 1, 0.4), 12)
    m.box((0, 1.72, 0), (0.62, 0.62, 0.42), WOOD_DARK, 0.03)
    m.disc((0, 1.72, 0.215), 0.24, 0.02, PAPER, sides=20)
    m.ring((0, 1.72, 0.225), 0.24, 0.022, GOLD, 20, 5)
    for k in range(12):
        a = math.pi * k / 6
        m.box((math.sin(a) * 0.19, 1.72 + math.cos(a) * 0.19, 0.235), (0.02, 0.02, 0.012), "4b4668")
    m.rod((0, 1.72, 0.24), (0.09, 1.79, 0.24), 0.012, "2b2937", 5)
    m.rod((0, 1.72, 0.24), (-0.03, 1.88, 0.24), 0.009, "2b2937", 5)
    m.ball((0, 2.08, 0), 0.08, GOLD, detail=10)


def dresser(m: Model, w: float, tint: str, seed: int) -> None:
    rng = random.Random(seed)
    m.box((0, 0.55, 0), (w, 1.1, 0.46), tint, 0.025)
    for r in range(3):
        for s in (-1, 1):
            m.box((s * w / 4, 0.24 + r * 0.32, 0.235), (w / 2 - 0.08, 0.26, 0.03), WOOD, 0.012)
            m.ball((s * w / 4, 0.24 + r * 0.32, 0.265), 0.03, GOLD, detail=8)
    m.box((0, 1.13, 0), (w + 0.08, 0.06, 0.54), WOOD_DARK, 0.015)
    for k in range(3):
        x = -w / 3 + k * w / 3
        m.cylinder((x, 1.16, 0), 0.08, 0.17, ["c8453a", "4a9bff", "f0c030"][k], top=0.05 + 0.03 * rng.random(), sides=12)


def bed(m: Model) -> None:
    m.box((0, 0.3, 0), (1.1, 0.18, 1.9), WOOD, 0.02)
    m.box((0, 0.46, 0.0), (1.02, 0.18, 1.8), PAPER, 0.06)
    m.box((0, 0.5, 0.28), (1.08, 0.18, 1.26), "8a6fae", 0.06)
    m.box((0, 0.6, -0.68), (0.7, 0.14, 0.36), "ffffff", 0.06)
    for z, up in ((-0.96, 1.0), (0.96, 0.7)):
        m.box((0, up / 2 + 0.1, z), (1.14, up - 0.2, 0.07), WOOD_DARK, 0.02)
        for s in (-1, 1):
            m.cylinder((s * 0.55, 0, z), 0.045, up, WOOD_DARK, sides=8)
            m.ball((s * 0.55, up + 0.03, z), 0.065, GOLD, detail=8)


def window_over(m: Model, x: float, z: float, turn: float) -> None:
    """A window on its head: the sill is on top and its curtains fall up."""
    def build() -> None:
        m.box((0, 1.62, 0.02), (1.0, 1.0, 0.04), "a9dcf2")
        for dx, dy, r in ((-0.2, -0.24, 0.14), (0.0, -0.28, 0.18), (0.2, -0.25, 0.13)):
            m.ball((dx, 1.62 + dy, 0.03), r, "ffffff", (1.2, 0.8, 0.12), 10)
        for s in (-1, 1):
            m.box((s * 0.52, 1.62, 0.05), (0.08, 1.12, 0.1), PAPER, 0.015)
            m.box((0, 1.62 + s * 0.52, 0.05), (1.12, 0.08, 0.1), PAPER, 0.015)
            for k in range(4):
                m.cylinder((s * (0.36 + 0.07 * k), 1.02 + 0.03 * (k % 2), 0.11), 0.05, 1.05 - 0.09 * (3 - k), "c8453a", top=0.03, sides=8)
        m.box((0, 1.62, 0.05), (0.045, 1.0, 0.06), PAPER)
        m.box((0, 1.62, 0.05), (1.0, 0.045, 0.06), PAPER)
        m.box((0, 2.24, 0.1), (1.3, 0.07, 0.22), WOOD, 0.015)
        m.rod((-0.72, 1.02, 0.12), (0.72, 1.02, 0.12), 0.025, GOLD, 8)
    m.moved((x, 0, z), lambda: m.turned(turn, (0, 0, 0), build))


def picture_over(m: Model, x: float, z: float, kind: int) -> None:
    def build() -> None:
        m.box((0, 0, 0), (0.86, 0.7, 0.05), GOLD, 0.015)
        m.box((0, 0, 0.03), (0.72, 0.56, 0.02), ["bfe3ef", "f4d9a8", "cfe8b8"][kind])
        if kind == 0:  # a house and a tree
            m.box((0, -0.2, 0.045), (0.72, 0.16, 0.012), "7fb356")
            m.box((-0.1, -0.05, 0.05), (0.24, 0.2, 0.012), "c8453a")
            m.quad_slab([(-0.26, 0.05, 0.05), (0.06, 0.05, 0.05), (-0.1, 0.19, 0.05), (-0.1, 0.19, 0.05)], 0.012, "6a3b34")
            m.ball((0.2, 0.05, 0.045), 0.1, "5c8440", (1, 1, 0.12), 10)
            m.box((0.2, -0.07, 0.045), (0.03, 0.12, 0.012), WOOD_DARK)
        elif kind == 1:  # somebody very serious in a hood
            m.ball((0, -0.26, 0.045), 0.24, "5b5870", (1, 0.8, 0.1), 14)
            m.ball((0, 0.02, 0.045), 0.17, "3d3a4e", (1, 1.1, 0.1), 14)
            m.ball((0, 0.0, 0.055), 0.115, "f0c9a0", (1, 1.05, 0.1), 14)
            for s in (-1, 1):
                m.rod((s * 0.07, 0.03, 0.07), (s * 0.025, 0.03, 0.07), 0.007, "1c1a22", 4)
            m.rod((-0.03, -0.055, 0.07), (0.03, -0.055, 0.07), 0.006, "a0553f", 4)
        else:  # a pear
            m.ball((0, -0.08, 0.045), 0.16, "f0c030", (1, 0.95, 0.12), 14)
            m.ball((0, 0.08, 0.045), 0.1, "f0c030", (1, 1, 0.14), 14)
            m.rod((0, 0.16, 0.05), (0.03, 0.24, 0.05), 0.012, WOOD_DARK, 5)
    m.moved((x, 1.78, z), lambda: m.tilted(180, (0, 0, 0), build, "z"))


def storehouse() -> list:
    w, d = 9.6, 15.6
    m = Model("Room", seed=101)
    floor_boards(m, w, d, 0.4, ["b98d60", "ad8155", "c4996b"], 1)
    boards(m, w, d, 0.42, ["c9a77c", "bf9b6f", "d1b186"], 2)
    rim(m, w, d, WOOD_DARK)
    door_mat(m, d, "8a6fae", "b7a2d6")
    # The beams of a ceiling lie on the floor, and its lamp grows up out of it.
    for z in (-4.6, 5.4):
        for s in (-1, 1):
            m.box((s * 4.2, 0.05, z), (1.1, 0.1, 0.24), WOOD_DARK, 0.02)
    # Overhead is the floor: boards, a rug, and a table laid for tea, all on their heads.
    ceiling(m, w, d, 0.4, ["a87b52", "9d7049", "b3865a"], 21)
    m.box((0, TALL - 0.012, -3.4), (5.0, 0.02, 3.2), "c8453a", 0.006)
    m.box((0, TALL - 0.02, -3.4), (4.4, 0.02, 2.6), "f0c987", 0.006)
    m.box((0, TALL - 0.028, -3.4), (4.0, 0.02, 2.2), "c8453a", 0.006)

    def tea() -> None:
        table(m, 1.7, 1.0, 0.72, "c98f5a")
        for x, tint in ((-0.4, "4a9bff"), (0.35, "f0c030")):
            m.cylinder((x, 0.72, 0.1), 0.06, 0.09, tint, top=0.075, sides=12)
        m.ball((0.0, 0.84, -0.1), 0.13, "ffffff", (1, 0.85, 1), 14)
        m.rod((0.1, 0.84, -0.1), (0.24, 0.93, -0.1), 0.022, "ffffff", 7)
        m.moved((-1.2, 0, 0), lambda: m.turned(90, (0, 0, 0), lambda: chair(m, "4fae6a")))
        m.moved((1.2, 0, 0), lambda: m.turned(-90, (0, 0, 0), lambda: chair(m, "4fae6a")))
    m.moved((0, 0, -3.4), lambda: m.tilted(180, (0, TALL / 2, 0), tea))
    # What bars the way: a heap of furniture on its head, left and right of the gap (rows 5 and 6 of the crates' floor).
    for s in (-1, 1):
        m.box((s * 2.7, 0.05, -0.6), (4.1, 0.1, 2.34), "8f6a45", 0.02)
    on_head(m, -1.55, -0.6, 0.78, 4, lambda: table(m, 1.7, 1.2, 0.78, "c98f5a"))
    on_head(m, -3.6, -0.72, 1.2, 90, lambda: bed(m))
    on_head(m, -1.5, 0.28, 0.98, -20, lambda: chair(m, "c8453a"))
    on_head(m, 1.35, -0.2, 0.98, 25, lambda: chair(m, "4a9bff"))
    on_head(m, 1.3, -1.25, 0.98, 170, lambda: chair(m, "f0c030"))
    on_head(m, 2.75, -0.55, 1.33, 0, lambda: dresser(m, 1.3, "7f9a8a", 5))
    on_head(m, 4.1, -0.6, 2.16, -30, lambda: tall_clock(m))
    # The barrel in the crates' floor.
    m.cylinder((2.4, 0, 3.6), 0.36, 0.42, WOOD, top=0.44, sides=16)
    m.cylinder((2.4, 0.42, 3.6), 0.44, 0.42, WOOD, top=0.36, sides=16)
    for up, r in ((0.12, 0.395), (0.42, 0.445), (0.72, 0.395)):
        m.ring((2.4, up, 3.6), r, 0.022, "4a4654", 18, 5, axis="up")
    m.box((2.4, 0.85, 3.6), (0.5, 0.02, 0.5), "9a6f42")
    # The walls.
    z = -d / 2 + 0.03
    for k, x in enumerate((-3.5, 0.0, 3.5)):
        picture_over(m, x, z, k)
    closed_eye(m, 0.0, 2.62, z + 0.02, 0.24, "4b4668", 0.022, over=True)
    for s in (-1, 1):
        window_over(m, s * (w / 2 - 0.01), 3.2, -90 * s)
        window_over(m, s * (w / 2 - 0.01), -4.6, -90 * s)
    # A lamp for a ceiling, standing up in the corners.
    for x, zz in ((-4.1, 6.6), (4.1, -6.9)):
        m.cylinder((x, 0, zz), 0.16, 0.05, GOLD, sides=14)
        m.rod((x, 0, zz), (x, 0.9, zz), 0.022, GOLD, 7)
        m.cylinder((x, 0.9, zz), 0.12, 0.28, "f6e7b8", top=0.32, sides=16, slot=1)
    return [m.finish()]


# ------------------------------------------------------------------ the snoring cave
ROCK = ["6f6880", "615b74", "7c7590", "68617a"]


def rock_wall(m: Model, w: float, d: float, tall: float, seed: int) -> None:
    rng = random.Random(seed)
    for (x0, z0), (x1, z1) in sides(w, d):
        long = math.hypot(x1 - x0, z1 - z0)
        out = ((z1 - z0) / long, -(x1 - x0) / long)
        n = max(2, round(long / 0.7))
        rows = []
        for r in range(7):
            up = tall * (1 - r / 6)
            row = []
            for k in range(n + 1):
                # Two walls share the line in their corner, and the foot stands a
                # little on the floor: no sky shows between them.
                end = k in (0, n)
                bulge = rng.uniform(-0.05, 0.28) + 0.1 * (1 - r / 6)
                if end or r == 6:
                    bulge = 0.0 if end else -0.06
                row.append((x0 + (x1 - x0) * k / n + out[0] * -bulge * -1 * (1 if r else 0.3), up + (0.1 if r == 0 and end else rng.uniform(-0.12, 0.2) if r == 0 else -0.1 if r == 6 else 0),
                            z0 + (z1 - z0) * k / n + out[1] * bulge * (1 if r else 0.3)))
            rows.append(row)
        tint = {}
        loft(m, rows, lambda i, j, p: tint.setdefault((i, j), lerp(rng.choice(ROCK), "5f8a52" if i <= 1 else "433d54", (0.55 if i == 0 else 0.25) if i <= 1 else 0.12 * i * rng.uniform(0.3, 1.0))),
             closed=False, smooth=False, flip=True)


def rock_floor(m: Model, w: float, d: float, seed: int, low: str, high: str, path: str) -> None:
    rng = random.Random(seed)
    nx, nz = round(w / 0.8), round(d / 0.8)
    tint = {}

    def paint(i: int, j: int, p: tuple) -> tuple:
        key = (i, j)
        if key not in tint:
            base = lerp(low, high, rng.random())
            trod = max(0.0, 1.0 - abs(p[0] + 0.5 * math.sin(p[2] * 0.5)) / 1.5)
            tint[key] = tuple(base[c] + (colour(path)[c] - base[c]) * trod * 0.8 for c in range(3))
        return tint[key]
    loft(m, [[(-w / 2 + w * j / nx, 0.0, -d / 2 + d * i / nz) for j in range(nx + 1)] for i in range(nz + 1)], paint, closed=False, flip=True)


def rock_roof(m: Model, w: float, d: float, seed: int) -> None:
    rng = random.Random(seed)
    nx, nz = round(w / 1.0), round(d / 1.0)
    tint = {}
    loft(m, [[(-w / 2 + w * j / nx, TALL + (0.55 if 0 < j < nx else -0.12) + rng.uniform(-0.3, 0.2), -d / 2 + d * i / nz) for j in range(nx + 1)] for i in range(nz + 1)],
         lambda i, j, p: tint.setdefault((i, j), lerp("3f3950", "544d68", rng.random())), closed=False, smooth=False)
    for k in range(16):
        x, z, long = rng.uniform(-w / 2 + 0.6, w / 2 - 0.6), rng.uniform(1.0, d / 2 - 0.6), rng.uniform(0.4, 0.9)
        m.cylinder((x, TALL + 0.35 - long, z), 0.02, long, ROCK[k % 4], top=0.17, sides=7, smooth=False)


def mushroom(m: Model, x: float, z: float, size: float, tint: str) -> None:
    m.cylinder((x, 0, z), 0.05 * size, 0.3 * size, PAPER, top=0.04 * size, sides=8)
    m.dome((x, 0.27 * size, z), 0.2 * size, tint, 4, 12)


def ridge(m: Model, x0: float, x1: float, z: float, seed: int, tall: float) -> None:
    rng = random.Random(seed)
    n = max(3, round((x1 - x0) / 0.55))
    for k in range(n):
        x = x0 + (x1 - x0) * (k + 0.5) / n
        up = tall * rng.uniform(0.75, 1.05)
        m.ball((x, up * 0.32, z + rng.uniform(-0.1, 0.1)), 0.5, ROCK[k % 4], (0.95, up / 0.75, 0.95), 9, lumpy=0.3, smooth=False)
        if k % 2 == 0:
            m.ball((x + 0.1, up * 0.93, z), 0.2, MOSS[k % 3], (1.5, 0.45, 1.2), 8, lumpy=0.2)


def cone(m: Model, x: float, z: float, tall: float, r: float, tint: str) -> None:
    m.cylinder((x, 0, z), r, tall * 0.55, tint, top=r * 0.55, sides=8, smooth=False)
    m.cylinder((x, tall * 0.55, z), r * 0.55, tall * 0.45, ROCK[2], top=0.02, sides=8, smooth=False)


def den() -> list:
    w, d = 10.0, 20.0
    m = Model("Room", seed=102)
    rock_floor(m, w, d, 3, "524b63", "625a74", "94806a")
    under(m, w, d, "4a4350")
    rock_wall(m, w, d, TALL + 1.1, 4)
    rock_roof(m, w, d, 6)
    for z, seed in ((4.4, 5), (0.2, 7)):
        ridge(m, -5.0, -1.3, z, seed, 1.0)
        ridge(m, 1.3, 5.0, z, seed + 1, 1.0)
    rng = random.Random(9)
    for x, z in ((-4.5, 8.9), (4.4, 8.6), (-4.6, 3.0), (4.55, 5.6), (-4.5, -9.2), (4.5, -9.3), (4.6, -0.9), (-4.6, -0.9)):
        cone(m, x, z, rng.uniform(0.8, 1.5), rng.uniform(0.24, 0.34), ROCK[rng.randrange(4)])
    for x, z, s, t in ((-4.2, 8.2, 1.2, "62e0d0"), (4.0, 9.2, 0.9, "b58cff"), (4.2, 3.2, 1.3, "62e0d0"), (-4.3, 1.3, 1.0, "b58cff"), (4.3, 1.2, 1.1, "62e0d0"),
                       (-4.3, -8.4, 1.4, "b58cff"), (4.2, -8.5, 1.2, "62e0d0"), (-4.4, 5.6, 1.0, "62e0d0"), (-3.9, 8.7, 0.7, "62e0d0"), (3.8, -9.1, 0.8, "b58cff")):
        mushroom(m, x, z, s, t)
    # Beds of straw where the sleepers lie, and the mark over the far end.
    for x in (-3.1, 3.1):
        m.cylinder((x, 0, -8.5), 0.95, 0.08, "d9b45f", top=0.85, sides=16, smooth=False)
        m.ring((x, 0.1, -8.5), 0.86, 0.09, "c79a45", 18, 5, axis="up")
    closed_eye(m, 0.0, 2.1, -d / 2 + 0.42, 0.62, MARK, 0.045)
    return [m.finish()]


# ------------------------------------------------------------------ the hideout
def egg(m: Model, x: float, up: float, z: float, size: float, tint: str, dot: str = "6d6a78") -> None:
    m.ball((x, up + 0.13 * size, z), 0.11 * size, tint, (1, 1.28, 1), 10)
    m.ball((x - 0.03 * size, up + 0.17 * size, z + 0.085 * size), 0.018 * size, dot, detail=6)


BASKETS = ((3.4, -5.7, 0.55), (4.5, -5.5, 0.42))
SHELVES = ((-4.6, -0.4, 20), (0.8, 4.8, 30))


def on_shelves(put) -> None:
    """put(x, up, z, rng) for every egg's place on the hideout's shelves."""
    for side in (-1, 1):
        for z0, z1, seed in SHELVES:
            rng = random.Random(seed + side)
            long, mid = z1 - z0, (z0 + z1) / 2
            n = round(long / 0.42)
            for up in (0.12, 0.6, 1.08):
                for k in range(n):
                    z = z0 + long * (k + 0.5) / n
                    if abs(z - mid) >= 0.12:
                        put(side * 5.06, up + 0.06, z, rng)


def shelf_eggs(woken: bool) -> list:
    """All the eggs on the hideout's shelves, as one piece: gray and cold, or awake in every colour."""
    m = Model("Eggs", seed=104)
    cold, warm = ["9d9aa6", "8f8c9a", "a9a6b2"], ["f7d9a0", "a9dcf2", "cfe8b8", "f6b8c4", "d9c6f2", "ffd76a"]

    def put(x: float, up: float, z: float, rng) -> None:
        egg(m, x, up, z, rng.uniform(1.0, 1.18), rng.choice(warm if woken else cold), "ffffff" if woken else "6d6a78")
    on_shelves(put)
    rng = random.Random(40)
    for x, z, r in BASKETS:
        for e in range(3):
            a = 2.1 * e
            put(x + math.cos(a) * r * 0.42, 0.34, z + math.sin(a) * r * 0.42, rng)
    return [m.finish()]


def shelf_of_eggs(m: Model, x: float, z0: float, z1: float, side: int) -> None:
    long, mid = z1 - z0, (z0 + z1) / 2
    m.box((x + side * 0.28, 0.72, mid), (0.05, 1.44, long), "4b4159", 0.01)
    for z in (z0, z1, mid):
        m.box((x, 0.72, z), (0.6, 1.44, 0.07), "5e5270", 0.015)
    for up in (0.12, 0.6, 1.08):
        m.box((x, up, mid), (0.62, 0.06, long), "6e6184", 0.012)
        n = round(long / 0.42)
        for k in range(n):
            z = z0 + long * (k + 0.5) / n
            if abs(z - mid) < 0.12:
                continue
            m.cylinder((x - side * 0.04, up + 0.03, z), 0.15, 0.06, "d9b45f", top=0.17, sides=9)
    m.box((x, 1.46, mid), (0.66, 0.06, long + 0.08), "4b4159", 0.012)


def hideout() -> list:
    w, d = 11.0, 14.0
    m = Model("Room", seed=103)
    rng = random.Random(11)
    n, k = 11, 14
    for i in range(n):
        for j in range(k):
            x, z = -w / 2 + w * (i + 0.5) / n, -d / 2 + d * (j + 0.5) / k
            tint = shade(lerp("8d86a0", "a39bb6", rng.random()), 1.05 if (i + j) % 2 else 0.93)
            loft(m, [[(x - 0.485, 0, z - 0.485), (x + 0.485, 0, z - 0.485)], [(x - 0.485, 0, z + 0.485), (x + 0.485, 0, z + 0.485)]], lambda a, b, p: tint, closed=False, smooth=False, flip=True)
    under(m, w, d, "5b546e")
    boards(m, w, d, 1.0, ["8a7fa6", "8479a0", "9186ad"], 12, foot=0.78)
    for (x0, z0), (x1, z1) in sides(w, d)[:2] + sides(w, d)[4:]:
        mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
        ew = abs(z1 - z0) > 0.1
        inward = (-math.copysign(0.03, mx) if ew else 0, 0 if ew else 0.03)
        size = (0.06, 0.24, d) if ew else (w, 0.24, 0.06)
        m.box((mx + inward[0], 0.12, mz + inward[1]), size, "4b4159", 0.012)
        m.box((mx + inward[0], 1.95, mz + inward[1]), (size[0], 0.09, size[2]), "c9b8e6", 0.012)
    rim(m, w, d, "4b4159")
    ceiling(m, w, d, 1.1, ["6d6388", "665c80"], 31)
    for z in (-4.7, -2.3, 0.1, 2.5, 4.9):
        m.box((0, TALL - 0.09, z), (w, 0.18, 0.2), "4b4159", 0.02)
    door_mat(m, d, "5b5870", "ece7ff")
    # A round rug with the eye on it, round the pot.
    m.cylinder((0, 0.002, -0.6), 2.75, 0.012, "5e4f86", sides=36, smooth=False)
    m.cylinder((0, 0.012, -0.6), 2.5, 0.008, "7764a6", sides=36, smooth=False)
    m.ring((0, 0.02, -0.6), 2.25, 0.03, "ffd76a", 40, 4, axis="up")
    for side in (-1, 1):
        for z0, z1, _seed in SHELVES:
            shelf_of_eggs(m, side * 5.1, z0, z1, side)
        # Lamps like little moons.
        for z in (0.2, 5.6):
            m.cylinder((side * 5.1, 0, z), 0.12, 0.05, GOLD, sides=12)
            m.rod((side * 5.1, 0, z), (side * 5.1, 1.7, z), 0.022, GOLD, 7)
            m.ball((side * 5.1, 1.85, z), 0.17, "fff2c0", detail=14, slot=1)
    # The wall at the end: a banner with the mark, a board of notes, a map of nests.
    z = -d / 2 + 0.05
    m.box((0, 1.75, z), (2.3, 1.9, 0.04), "3d3a5e", 0.01)
    m.box((0, 2.72, z + 0.03), (2.6, 0.09, 0.08), GOLD, 0.02)
    closed_eye(m, 0.0, 1.95, z + 0.05, 0.72, MARK, 0.05)
    for side in (-1, 1):
        m.box((side * 3.1, 1.6, z), (1.7, 1.15, 0.05), WOOD_DARK, 0.015)
        m.box((side * 3.1, 1.6, z + 0.03), (1.54, 1.0, 0.02), "d9b48a" if side < 0 else "bfe3ef")
    for a, b, tint in ((-3.55, 1.82, PAPER), (-3.1, 1.72, "f6e7b8"), (-2.68, 1.85, "ffd9d0"), (-3.42, 1.36, "d8ecd0"), (-2.85, 1.32, PAPER)):
        m.box((a, b, z + 0.045), (0.32, 0.3, 0.012), tint)
        m.ball((a, b + 0.12, z + 0.055), 0.022, "c8453a", detail=6)
        for line in range(3):
            m.box((a, b + 0.04 - 0.06 * line, z + 0.055), (0.22, 0.012, 0.004), "6d6a78")
    m.ball((3.0, 1.55, z + 0.045), 0.42, "8fc46a", (1.35, 0.85, 0.03), 14, lumpy=0.25)
    for a, b in ((2.7, 1.7), (3.15, 1.75), (3.35, 1.45), (2.85, 1.38), (3.05, 1.55)):
        m.rod((a - 0.05, b - 0.05, z + 0.07), (a + 0.05, b + 0.05, z + 0.07), 0.012, "c8453a", 5)
        m.rod((a - 0.05, b + 0.05, z + 0.07), (a + 0.05, b - 0.05, z + 0.07), 0.012, "c8453a", 5)
    # The doctor's desk, with books, a tea cup and a lamp.
    m.moved((-3.3, 0, -5.6), lambda: table(m, 1.9, 0.9, 0.8, "8a6fae"))
    for i, tint in enumerate(("c8453a", "4a9bff", "4fae6a")):
        m.box((-3.9, 0.83 + 0.07 * i, -5.6), (0.42 - 0.03 * i, 0.07, 0.3), tint, 0.01)
    m.cylinder((-3.1, 0.8, -5.5), 0.06, 0.1, "ffffff", top=0.075, sides=12)
    m.box((-3.45, 0.81, -5.45), (0.3, 0.012, 0.38), PAPER)
    m.cylinder((-2.65, 0.8, -5.75), 0.1, 0.03, GOLD, sides=12)
    m.rod((-2.65, 0.8, -5.75), (-2.65, 1.12, -5.75), 0.018, GOLD, 6)
    m.ball((-2.65, 1.2, -5.75), 0.11, "fff2c0", detail=12, slot=1)
    # Baskets of straw waiting, by the other side.
    for x, zz, r in BASKETS:
        m.cylinder((x, 0, zz), r * 0.8, 0.36, WOOD, top=r, sides=14)
        m.ring((x, 0.36, zz), r, 0.045, WOOD_DARK, 18, 5, axis="up")
        m.cylinder((x, 0.3, zz), r * 0.92, 0.08, "d9b45f", top=r * 0.8, sides=14)
    return [m.finish()]


ROOMS = {"room-storehouse": storehouse, "room-den": den, "room-hideout": hideout, "shelf-eggs-gray": lambda: shelf_eggs(False),
         "shelf-eggs-warm": lambda: shelf_eggs(True)}


def main() -> None:
    a = args()
    for name in (a.only.split(",") if a.only else ROOMS):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        obs = ROOMS[name]()
        total = sum(tris(ob) for ob in obs)
        print("%s: %d triangles" % (name, total))
        if total > MOST:
            raise SystemExit("%s: %d triangles, over %d" % (name, total, MOST))
        export(obs, os.path.join(a.out, name + ".glb"), os.path.join(a.blend_dir, name + ".blend"))


main()
