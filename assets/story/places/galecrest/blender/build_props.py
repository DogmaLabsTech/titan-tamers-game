"""Galecrest's props, trees and small pieces, in headless Blender.

Run from the repo root:
  blender -b --factory-startup -P assets/story/places/galecrest/blender/build_props.py -- [names...]
Writes assets/story/places/galecrest/models/<name>.glb, one mesh each ("Body"), origin on the ground at
the middle of its footprint, front to +z (south). Parts that move are their own mesh with their origin on
their axle: the weather mast's "Cups" (turn about up), the windsock "Sock" and the flag "Flag" (swing about
up). Glass, bulbs and neon are on the "Glow" material.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mathutils as mu  # noqa: E402
import props_more  # noqa: E402
from bkit import COSTS, ROOT, C, Part, at, export, hip_roof, reset  # noqa: E402

OUT = os.path.join(ROOT, "assets", "story", "places", "galecrest", "models")

INK = C("1d1d22")
CHALK = C("f4f1ea")
BRASS = C("f2c14e")
BRASS_DARK = C("b8902e")
BULB = C("ffc04a")
# Deep neon: pale ones clip to white when they glow at night.
CYAN = C("12c4ff")
PINK = C("ff2a8c")
WEST_BLUE = C("2f5d9e")
WEST_DARK = C("23477a")
EAST_RED = C("c8402f")
EAST_DARK = C("9a2f22")
CREAM = C("e8dcc2")
CREAM_DARK = C("d6cbb2")
# The town wall's coping: buff sandstone (cream reads as Hearthfield's white kerbs from above).
CAP = C("a38a66")
GRANITE = C("c8c4bc")
GRANITE_DARK = C("9a968e")
BRICK = C("a5523b")
BRICK_DARK = C("7e3a2a")
WOOD = C("8a5a36")
WOOD_DARK = C("5a3a26")
WOOD_GREY = C("9a8a72")
STEEL = C("8a929c")
STEEL_DARK = C("5c636c")
IRON = C("2a2a30")
GLASS = C("ffb03c")
LEAF = C("4f7a36")
LEAF_LIGHT = C("5e8a3e")
PINE = C("2f5a3a")
PINE_LIGHT = C("3a6a42")
BARK = C("5a4030")
HAY = C("d8b45a")
HAY_DARK = C("b8923e")
# The ridge's limestone, weathered, its tops mossy (cream ones read as white stairs).
LIME = C("a99f88")
LIME_MID = C("b8ae96")
LIME_TOP = C("7f9060")
SAGE = C("7f9c5a")
FLAT = mu.Matrix.Rotation(math.pi / 2, 4, "X")
SIDE = mu.Matrix.Rotation(math.pi / 2, 4, "Y")


def one(m: Part) -> list:
    return [m.mesh("Body")]


# ------------------------------------------------------------------ street furniture
def lamp_west() -> list:
    """The West lamp: a blue fluted pole, a round lantern globe, 3.9 m."""
    m = Part()
    m.cyl((0, 0.2, 0), 0.2, 0.4, WEST_DARK, r2=0.14, seg=10)
    m.cyl((0, 1.9, 0), 0.07, 3.0, WEST_BLUE, r2=0.055, seg=8)
    for y in (0.55, 3.3):
        m.cyl((0, y, 0), 0.1, 0.08, BRASS, seg=8)
    m.cyl((0, 3.45, 0), 0.14, 0.12, WEST_DARK, seg=8)
    m.ball((0, 3.68, 0), 0.24, C("fff2c8"), seg=10, glow=True)
    m.cyl((0, 3.93, 0), 0.12, 0.08, WEST_DARK, r2=0.04, seg=8)
    return one(m)


def lamp_east() -> list:
    """The East lamp: a red pole with a hook arm and a brass bell shade, 3.4 m."""
    m = Part()
    m.cyl((0, 0.18, 0), 0.18, 0.36, EAST_DARK, r2=0.13, seg=10)
    m.cyl((0, 1.75, 0), 0.065, 2.9, EAST_RED, seg=8)
    pts = [(0, 3.15, 0)] + [(0.42 * math.sin(t), 3.15 + 0.32 * (1 - math.cos(t)) * 0.8, 0)
                             for t in [math.pi / 2 * k / 5 for k in range(1, 6)]] + [(0.7, 3.4, 0)]
    for a, b in zip(pts, pts[1:]):
        m.bar(a, b, 0.04, EAST_RED, sides=6)
    m.cyl((0.7, 3.25, 0), 0.24, 0.22, BRASS, r2=0.06, seg=10)
    m.ball((0.7, 3.12, 0), 0.12, C("fff2c8"), seg=8, glow=True)
    m.box((0, 0.9, 0.07), (0.1, 0.18, 0.02), BRASS)
    return one(m)


def hydrant(colour: tuple, dark: tuple) -> list:
    m = Part()
    m.cyl((0, 0.05, 0), 0.17, 0.1, dark, seg=10)
    m.cyl((0, 0.35, 0), 0.12, 0.55, colour, seg=10)
    m.ball((0, 0.62, 0), 0.13, BRASS, sq=(1.0, 0.6, 1.0), seg=10)
    m.cyl((0, 0.72, 0), 0.04, 0.06, BRASS, seg=6)
    for sx in (-1, 1):
        m.cyl((sx * 0.15, 0.42, 0), 0.05, 0.1, BRASS, seg=6, m=SIDE)
    m.cyl((0, 0.4, 0.14), 0.065, 0.1, BRASS, seg=6, m=FLAT)
    return one(m)


def parking_meter() -> list:
    m = Part()
    m.cyl((0, 0.55, 0), 0.035, 1.1, STEEL_DARK, seg=6)
    m.box((0, 1.25, 0), (0.18, 0.3, 0.14), STEEL, bevel=0.03, segments=1)
    m.ball((0, 1.42, 0), 0.1, STEEL, sq=(1.0, 0.6, 0.75), seg=8)
    m.box((0, 1.3, 0.072), (0.12, 0.09, 0.01), C("cfeaf2"), glow=True)
    m.box((0, 1.16, 0.072), (0.03, 0.06, 0.01), INK)
    return one(m)


def traffic_signal() -> list:
    """Two poles, a wire across and a hanging head with three lamps. Origin at the head's foot point
    (0, -1); poles at (-2.5, -1.9) and (2.5, 1.9) from it."""
    m = Part()
    for x, z in ((-2.5, -1.9), (2.5, 1.9)):
        m.cyl((x, 0.1, z), 0.14, 0.2, STEEL_DARK, seg=8)
        m.cyl((x, 2.7, z), 0.07, 5.4, STEEL, seg=8)
        m.ball((x, 5.42, z), 0.08, STEEL, seg=6)
    m.rod((-2.5, 5.3, -1.9), (0, 5.0, 0), 0.015, INK)
    m.rod((0, 5.0, 0), (2.5, 5.3, 1.9), 0.015, INK)
    m.rod((0, 5.0, 0), (0, 4.75, 0), 0.02, INK)
    m.box((0, 4.2, 0), (0.36, 1.1, 0.3), C("2a3020"), bevel=0.03, segments=1)
    for k, col in enumerate((C("ff3a2a"), C("ffc22a"), C("3ae07a"))):
        y = 4.55 - k * 0.34
        for sz in (-1, 1):
            m.cyl((0, y, sz * 0.16), 0.11, 0.03, col, seg=10, m=FLAT, glow=k == 2)
            m.box((0, y + 0.1, sz * 0.2), (0.26, 0.03, 0.08), C("2a3020"))
    return one(m)


def photo_sign() -> list:
    """An A-board: "Stand on both sides!" with a blue and a red footprint."""
    m = Part()
    for sz in (-1, 1):
        m.box((0, 0.55, sz * 0.18), (0.8, 1.1, 0.04), WOOD_DARK)
    m.board((0, 0.62, 0.24), 0.74, 0.9, CHALK, "", INK, 0.1, depth=0.02, tilt=0.2)
    plane = mu.Matrix.Translation(at(0, 0.62, 0.24)) @ mu.Matrix.Rotation(-0.2, 4, "X")
    m.words("Stand on", plane @ mu.Matrix.Translation((0, -0.012, 0.28)), 0.13, INK, 0.65)
    m.words("both sides!", plane @ mu.Matrix.Translation((0, -0.012, 0.12)), 0.13, INK, 0.65)
    for sx, col in ((-1, WEST_BLUE), (1, EAST_RED)):
        p = plane @ mu.Vector((sx * 0.14, -0.012, -0.18))
        m.ball((p.x, p.z, -p.y), 0.07, col, sq=(0.7, 1.2, 0.15), seg=8)
    return one(m)


def bench(trim: tuple) -> list:
    """A park bench: wood slats on iron sides painted in the half's colour."""
    m = Part()
    for sx in (-1, 1):
        x = sx * 0.75
        m.box((x, 0.22, 0.05), (0.06, 0.44, 0.5), trim)
        m.box((x, 0.65, -0.18), (0.06, 0.5, 0.06), trim)
        m.box((x, 0.5, 0.05), (0.06, 0.05, 0.45), trim)
    for k in range(3):
        m.box((0, 0.46, -0.12 + k * 0.14), (1.62, 0.04, 0.11), WOOD)
    for k in range(2):
        m.box((0, 0.64 + k * 0.16, -0.21), (1.62, 0.11, 0.04), WOOD)
    m.box((0, 0.88, -0.2), (0.3, 0.06, 0.02), BRASS)
    return one(m)


def flower_tree(petal: tuple, petal_light: tuple, seed: int) -> list:
    """A small flowering street tree (dogwood white, redbud pink) in a granite planter ring, crown 2.4 m."""
    rng = random.Random(seed)
    m = Part()
    m.cyl((0, 0.2, 0), 0.6, 0.4, GRANITE, seg=10)
    m.cyl((0, 0.41, 0), 0.52, 0.02, C("5a3a28"), seg=10)
    m.cyl((0, 1.1, 0), 0.08, 1.4, BARK, r2=0.06, seg=6)
    for k in range(3):
        a = k * 2.1
        m.rod((0, 1.6, 0), (math.cos(a) * 0.5, 2.1, math.sin(a) * 0.5), 0.04, BARK)
    for k in range(8):
        a = k * 2.4
        r = 0.2 + 0.1 * k
        m.ball((math.cos(a) * r, 2.45 - 0.07 * k + rng.uniform(-0.1, 0.1), math.sin(a) * r), rng.uniform(0.46, 0.6),
               petal if k % 3 else petal_light, seg=6, lumpy=0.15)
    for k in range(5):
        a = rng.uniform(0, 6.28)
        m.nub((math.cos(a) * 0.9, 1.95, math.sin(a) * 0.9), 0.25, LEAF_LIGHT)
    return one(m)


def iris_planter() -> list:
    m = Part()
    m.box((0, 0.3, 0), (1.3, 0.6, 0.6), CREAM, bevel=0.04, segments=1)
    m.box((0, 0.62, 0), (1.36, 0.06, 0.66), CREAM_DARK)
    m.box((0, 0.6, 0), (1.18, 0.02, 0.48), C("4a3020"))
    rng = random.Random(9)
    for k in range(9):
        x = -0.48 + k * 0.12
        z = rng.uniform(-0.15, 0.15)
        for j in range(2):
            m.rod((x + j * 0.04, 0.6, z), (x + j * 0.04 + rng.uniform(-0.1, 0.1), 1.0, z), 0.015, C("3f7a3a"))
        if k % 2 == 0:
            m.nub((x, 1.05, z), 0.07, C("6a4ad0"), sq=(1.0, 1.3, 1.0))
            m.nub((x + 0.04, 1.0, z + 0.03), 0.05, C("f2c82e"))
    return one(m)


def cafe_table() -> list:
    """A round cafe table with a blue-and-white striped umbrella."""
    m = Part()
    m.cyl((0, 0.03, 0), 0.25, 0.06, IRON, seg=10)
    m.cyl((0, 0.38, 0), 0.03, 0.7, IRON, seg=6)
    m.cyl((0, 0.74, 0), 0.38, 0.04, CHALK, seg=14)
    m.cyl((0, 1.4, 0), 0.025, 1.4, CHALK, seg=6)
    n = 8
    for k in range(n):
        a0 = 2 * math.pi * k / n
        a1 = 2 * math.pi * (k + 1) / n
        col = WEST_BLUE if k % 2 == 0 else CHALK
        import bmesh
        bm = bmesh.new()
        for lift in (0.0, -0.01):
            top = bm.verts.new(at(0, 2.35 + lift, 0))
            p0 = bm.verts.new(at(math.cos(a0) * 1.2, 1.95 + lift, math.sin(a0) * 1.2))
            p1 = bm.verts.new(at(math.cos(a1) * 1.2, 1.95 + lift, math.sin(a1) * 1.2))
            bm.faces.new((top, p0, p1) if lift == 0.0 else (top, p1, p0))
        m.add(bm, col, recalc=False)
        m.box((math.cos((a0 + a1) / 2) * 1.12, 1.88, math.sin((a0 + a1) / 2) * 1.12), (0.9, 0.14, 0.02), col,
              turn=-(a0 + a1) / 2 + math.pi / 2)
    m.ball((0, 2.38, 0), 0.05, BRASS, seg=6)
    return one(m)


def cafe_chair() -> list:
    m = Part()
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.rod((sx * 0.17, 0, sz * 0.17), (sx * 0.17, 0.45, sz * 0.17), 0.018, IRON)
    m.cyl((0, 0.46, 0), 0.22, 0.03, WEST_BLUE, seg=10)
    m.box((0, 0.7, -0.19), (0.38, 0.32, 0.03), WEST_BLUE)
    for sx in (-1, 1):
        m.rod((sx * 0.17, 0.45, -0.17), (sx * 0.17, 0.86, -0.19), 0.018, IRON)
    return one(m)


def bike_rack() -> list:
    m = Part()
    for k in range(3):
        x = -0.6 + k * 0.6
        pts = [(x - 0.22, 0, 0)] + [(x - 0.22 * math.cos(t), 0.55 + 0.22 * math.sin(t), 0) for t in
                                     [math.pi * i / 6 for i in range(7)]] + [(x + 0.22, 0, 0)]
        for a, b in zip(pts, pts[1:]):
            m.bar(a, b, 0.025, STEEL, sides=5)
    m.box((0, 0.02, 0), (1.7, 0.04, 0.2), GRANITE_DARK)
    # One bike parked (red frame, two wheels).
    for x in (-0.95, -0.05):
        m.cyl((x, 0.32, 0.22), 0.3, 0.03, INK, seg=12, m=FLAT)
        m.cyl((x, 0.32, 0.22), 0.24, 0.035, C("e8e4dc"), seg=12, m=FLAT)
    m.rod((-0.95, 0.32, 0.22), (-0.5, 0.6, 0.22), 0.025, EAST_RED)
    m.rod((-0.5, 0.6, 0.22), (-0.05, 0.32, 0.22), 0.025, EAST_RED)
    m.rod((-0.5, 0.6, 0.22), (-0.35, 0.82, 0.22), 0.02, EAST_RED)
    m.box((-0.62, 0.68, 0.22), (0.2, 0.04, 0.08), INK)
    return one(m)


def mailbox() -> list:
    m = Part()
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.box((sx * 0.2, 0.12, sz * 0.2), (0.06, 0.24, 0.06), WEST_DARK)
    m.box((0, 0.7, 0), (0.48, 0.9, 0.48), WEST_BLUE)
    m.cyl((0, 1.15, 0), 0.24, 0.48, WEST_BLUE, seg=12, m=SIDE)
    m.box((0, 0.95, 0.245), (0.3, 0.05, 0.02), CHALK)
    m.box((0, 0.6, 0.245), (0.26, 0.2, 0.01), C("e8e4dc"))
    m.words("MAIL", mu.Matrix.Translation(at(0, 0.6, 0.256)), 0.09, WEST_BLUE, 0.24)
    return one(m)


def record_crate() -> list:
    m = Part()
    m.box((0, 0.35, 0), (0.7, 0.04, 0.5), WOOD_DARK)
    for sx in (-1, 1):
        m.rod((sx * 0.3, 0, -0.2), (sx * 0.3, 0.35, -0.2), 0.02, WOOD_DARK)
        m.rod((sx * 0.3, 0, 0.2), (sx * 0.3, 0.35, 0.2), 0.02, WOOD_DARK)
    m.box((0, 0.48, 0), (0.62, 0.22, 0.42), WOOD)
    cols = [C("e05a3a"), C("3ab0d0"), C("f2c14e"), C("6a4ad0"), C("2fbf71"), C("ff4fa3"), C("f4f1ea")]
    for k in range(7):
        m.box((-0.27 + k * 0.09, 0.66, 0.0 + (k % 2) * 0.02), (0.03, 0.32, 0.32), cols[k], turn=0.0)
    return one(m)


def chalkboard(words: tuple) -> list:
    """An A-frame chalkboard with two lines of words."""
    m = Part()
    for sz in (-1, 1):
        m.beam((-0.32, 0, sz * 0.25), (-0.32, 1.0, sz * 0.05), 0.04, 0.04, WOOD_DARK)
        m.beam((0.32, 0, sz * 0.25), (0.32, 1.0, sz * 0.05), 0.04, 0.04, WOOD_DARK)
    m.board((0, 0.55, 0.15), 0.62, 0.8, C("2a3a32"), "", CHALK, 0.1, depth=0.02, frame=WOOD, tilt=0.2)
    plane = mu.Matrix.Translation(at(0, 0.55, 0.15)) @ mu.Matrix.Rotation(-0.2, 4, "X")
    for k, line in enumerate(words):
        m.words(line, plane @ mu.Matrix.Translation((0, -0.012, 0.16 - k * 0.2)), 0.12, CHALK, 0.55)
    m.box((0.0, 0.2, 0.22), (0.4, 0.02, 0.02), C("f2c82e"))
    return one(m)


def jukebox() -> list:
    """Pink with a cyan arched top, glowing; "Play a song!" on its front."""
    m = Part()
    m.box((0, 0.65, 0), (0.9, 1.3, 0.6), C("e8378a"), bevel=0.05, segments=1)
    m.cyl((0, 1.3, 0), 0.45, 0.6, CYAN, seg=16, m=FLAT, glow=True)
    m.cyl((0, 1.3, 0.02), 0.36, 0.6, C("ffd1ea"), seg=16, m=FLAT, glow=True)
    m.box((0, 0.95, 0.31), (0.6, 0.35, 0.02), C("ffe7a0"), glow=True)
    for k in range(5):
        m.box((-0.2 + k * 0.1, 0.95, 0.325), (0.04, 0.28, 0.01), INK)
    m.box((0, 0.45, 0.305), (0.7, 0.4, 0.02), INK)
    for k in range(7):
        m.box((0, 0.3 + k * 0.05, 0.318), (0.62, 0.02, 0.01), C("b8902e"))
    m.board((0, 1.55, 0.36), 0.62, 0.18, INK, "Play a song!", CYAN, 0.09, depth=0.02, glow_words=True)
    for sx in (-1, 1):
        m.box((sx * 0.43, 0.65, 0.2), (0.05, 1.2, 0.05), CYAN, glow=True)
    return one(m)


def rope_post() -> list:
    m = Part()
    m.cyl((0, 0.03, 0), 0.18, 0.06, BRASS_DARK, seg=10)
    m.cyl((0, 0.5, 0), 0.04, 0.9, BRASS, seg=8)
    m.ball((0, 0.98, 0), 0.07, BRASS, seg=8)
    return one(m)


def rope() -> list:
    """A red velvet rope, 1.2 m between two posts (its ends at x -0.6 and 0.6), sagging."""
    m = Part()
    pts = [(-0.6 + 1.2 * k / 6, 0.88 - 0.16 * math.sin(math.pi * k / 6), 0) for k in range(7)]
    for a, b in zip(pts, pts[1:]):
        m.bar(a, b, 0.03, C("b0202a"), sides=5, caps=False)
    return one(m)


def popcorn_cart() -> list:
    m = Part()
    m.box((0, 0.55, 0), (1.2, 0.6, 0.7), EAST_RED, bevel=0.03, segments=1)
    for sx in (-1, 1):
        m.cyl((sx * 0.45, 0.2, 0.0), 0.2, 0.06, INK, seg=10, m=SIDE)
        m.cyl((sx * 0.45, 0.2, 0.0), 0.08, 0.07, BRASS, seg=6, m=SIDE)
    m.box((0, 1.25, 0), (1.0, 0.8, 0.6), C("fff2c8"), glow=True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box((sx * 0.5, 1.25, sz * 0.3), (0.05, 0.8, 0.05), EAST_RED)
    for k in range(16):
        m.nub((-0.35 + (k % 8) * 0.1, 0.95 + (k // 8) * 0.1, 0.05 * (k % 3 - 1)), 0.06, C("fff0b0"))
    m.box((0, 1.7, 0), (1.2, 0.1, 0.8), EAST_RED)
    m.cyl((0, 1.9, 0), 0.6, 0.3, CHALK, r2=0.1, seg=8)
    m.board((0, 0.6, 0.36), 0.8, 0.26, CHALK, "POPCORN", EAST_RED, 0.14, depth=0.02)
    m.rod((0.6, 0.5, 0), (1.0, 0.9, 0), 0.025, STEEL)
    return one(m)


def tyre_stack() -> list:
    m = Part()
    for k in range(4):
        m.cyl((0, 0.14 + k * 0.26, 0), 0.36, 0.24, C("26262c"), seg=12)
        m.cyl((0, 0.14 + k * 0.26, 0), 0.2, 0.25, C("e8e4dc") if k % 2 == 0 else C("3a3a42"), seg=8)
    return one(m)


def checker_flag() -> list:
    """A checker flag on a pole: the flag is its own mesh "Flag" (origin on the pole, swings about up)."""
    m = Part()
    m.cyl((0, 0.05, 0), 0.15, 0.1, STEEL_DARK, seg=8)
    m.cyl((0, 1.5, 0), 0.03, 3.0, STEEL, seg=6)
    m.ball((0, 3.03, 0), 0.05, BRASS, seg=6)
    body = m.mesh("Body")
    f = Part()
    for i in range(4):
        for j in range(3):
            f.box((0.12 + i * 0.22, -0.11 - j * 0.22, 0), (0.22, 0.22, 0.02), INK if (i + j) % 2 == 0 else CHALK)
    flag = f.mesh("Flag")
    flag.location = at(0, 2.9, 0)
    return [body, flag]


def pit_barrier() -> list:
    m = Part()
    m.box((0, 0.42, 0), (0.95, 0.84, 0.45), EAST_RED, bevel=0.04, segments=1)
    m.box((0, 0.42, 0.226), (0.5, 0.84, 0.01), C("f4f1ea"))
    m.box((0, 0.42, -0.226), (0.5, 0.84, 0.01), C("f4f1ea"))
    return one(m)


def weather_mast() -> list:
    """A mast with spinning cups ("Cups", turns about up) and a windsock ("Sock", swings about up)."""
    m = Part()
    m.box((0, 0.1, 0), (0.5, 0.2, 0.5), GRANITE)
    m.cyl((0, 2.0, 0), 0.05, 3.8, STEEL, seg=6)
    m.rod((0, 3.4, 0), (0.0, 3.4, -0.6), 0.025, STEEL)
    m.box((0, 0.9, 0.08), (0.3, 0.4, 0.12), CHALK)
    body = m.mesh("Body")
    c = Part()
    c.cyl((0, 0.06, 0), 0.03, 0.12, STEEL_DARK, seg=6)
    for k in range(3):
        a = 2 * math.pi * k / 3
        c.rod((0, 0.1, 0), (math.cos(a) * 0.35, 0.1, math.sin(a) * 0.35), 0.012, STEEL_DARK)
        c.cyl((math.cos(a) * 0.35, 0.1, math.sin(a) * 0.35), 0.07, 0.1, CHALK, r2=0.0, seg=6,
              m=mu.Matrix.Rotation(-a, 4, "Z") @ SIDE)
    cups = c.mesh("Cups")
    cups.location = at(0, 3.9, 0)
    s = Part()
    for k in range(5):
        r0 = 0.18 - k * 0.025
        r1 = 0.18 - (k + 1) * 0.025
        s.cyl((0.12 + k * 0.17, 0, 0), r0, 0.17, EAST_RED if k % 2 == 0 else CHALK, r2=r1, seg=8, m=mu.Matrix.Rotation(-math.pi / 2, 4, "Y"))
    sock = s.mesh("Sock")
    sock.location = at(0, 3.4, -0.6)
    return [body, cups, sock]


def instrument_box() -> list:
    m = Part()
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.rod((sx * 0.25, 0, sz * 0.2), (sx * 0.25, 0.8, sz * 0.2), 0.025, CHALK)
    m.box((0, 1.05, 0), (0.62, 0.5, 0.5), CHALK)
    for k in range(4):
        m.box((0, 0.88 + k * 0.1, 0.255), (0.56, 0.04, 0.02), C("d8d4cc"))
    hip_roof(m, (0, 1.3, 0), 0.72, 0.6, 0.2, 0.3, CHALK)
    m.board((0, 0.6, 0.24), 0.5, 0.3, WEST_BLUE, "Wind today:", CHALK, 0.06, depth=0.02)
    m.words("LOTS!", mu.Matrix.Translation(at(0, 0.53, 0.255)), 0.1, C("ffe24a"), 0.4)
    return one(m)


def busker_stage() -> list:
    m = Part()
    m.box((0, 0.2, 0), (2.6, 0.4, 1.6), WOOD_DARK)
    for k in range(9):
        m.box((-1.15 + k * 0.29, 0.41, 0), (0.27, 0.02, 1.58), WOOD if k % 2 else C("9a6a42"))
    m.box((0, 0.2, 0.81), (2.62, 0.38, 0.02), C("6a2030"))
    for k in range(9):
        m.box((-1.2 + k * 0.3, 0.2, 0.825), (0.12, 0.36, 0.01), BRASS if k % 2 else C("6a2030"))
    m.box((0, 0.08, 1.0), (0.9, 0.16, 0.4), WOOD_DARK)
    return one(m)


def speaker_box() -> list:
    m = Part()
    m.box((0, 0.45, 0), (0.5, 0.9, 0.42), INK, bevel=0.03, segments=1)
    for y, r in ((0.3, 0.17), (0.7, 0.1)):
        m.cyl((0, y, 0.21), r, 0.02, C("4a4a52"), seg=12, m=FLAT)
        m.cyl((0, y, 0.22), r * 0.35, 0.02, STEEL, seg=8, m=FLAT)
    return one(m)


def mic_stand() -> list:
    m = Part()
    for k in range(3):
        a = 2 * math.pi * k / 3
        m.rod((0, 0.25, 0), (math.cos(a) * 0.28, 0, math.sin(a) * 0.28), 0.015, INK)
    m.rod((0, 0.25, 0), (0, 1.5, 0), 0.015, STEEL)
    m.ball((0, 1.58, 0.03), 0.05, STEEL_DARK, sq=(1.0, 1.4, 1.0), seg=8)
    return one(m)


def guitar_case() -> list:
    """An open guitar case on the ground with a few coins in it."""
    m = Part()
    m.cyl((0, 0.06, 0.2), 0.3, 0.12, INK, seg=12)
    m.cyl((0, 0.06, -0.25), 0.22, 0.12, INK, seg=12)
    m.box((0, 0.06, -0.62), (0.18, 0.12, 0.5), INK)
    m.cyl((0, 0.125, 0.2), 0.26, 0.01, C("c0303a"), seg=12)
    m.cyl((0, 0.125, -0.25), 0.18, 0.01, C("c0303a"), seg=12)
    m.box((0, 0.3, -0.25), (0.6, 0.5, 0.03), INK, turn=0.0)
    for k in range(5):
        m.cyl((-0.1 + k * 0.06, 0.135, 0.15 + (k % 2) * 0.08), 0.03, 0.01, BRASS, seg=6)
    return one(m)


def hay_bale() -> list:
    m = Part()
    m.box((0, 0.25, 0), (0.95, 0.5, 0.5), HAY, bevel=0.06, segments=1)
    for x in (-0.25, 0.25):
        m.box((x, 0.25, 0), (0.03, 0.52, 0.52), HAY_DARK)
    rng = random.Random(3)
    for k in range(6):
        m.rod((rng.uniform(-0.4, 0.4), 0.5, rng.uniform(-0.2, 0.2)),
              (rng.uniform(-0.5, 0.5), 0.56, rng.uniform(-0.3, 0.3)), 0.01, HAY_DARK)
    return one(m)


def light_pole() -> list:
    m = Part()
    m.cyl((0, 0.1, 0), 0.14, 0.2, WOOD_DARK, seg=8)
    m.cyl((0, 1.6, 0), 0.06, 3.2, WOOD_DARK, r2=0.05, seg=6)
    m.rod((-0.2, 3.1, 0), (0.2, 3.1, 0), 0.03, WOOD_DARK)
    m.bulb((0, 3.25, 0), 0.07, BULB)
    return one(m)


def station_clock() -> list:
    m = Part()
    m.cyl((0, 0.12, 0), 0.22, 0.24, IRON, seg=10)
    m.cyl((0, 1.5, 0), 0.06, 2.6, IRON, seg=8)
    m.box((0, 2.85, 0), (0.12, 0.1, 0.12), IRON)
    m.cyl((0, 3.2, 0), 0.36, 0.14, IRON, seg=16, m=FLAT)
    for sz in (-1, 1):
        m.cyl((0, 3.2, sz * 0.075), 0.3, 0.01, C("fff8e0"), seg=16, m=FLAT, glow=True)
        for k in range(12):
            a = 2 * math.pi * k / 12
            m.box((math.sin(a) * 0.25, 3.2 + math.cos(a) * 0.25, sz * 0.082), (0.025, 0.05, 0.01), INK)
        m.beam((0, 3.2, sz * 0.085), (0.0, 3.4, sz * 0.085), 0.025, 0.012, INK)
        m.beam((0, 3.2, sz * 0.088), (0.14, 3.2, sz * 0.088), 0.02, 0.012, INK)
    m.ball((0, 3.6, 0), 0.06, BRASS, seg=6)
    return one(m)


def luggage_cart() -> list:
    m = Part()
    m.box((0, 0.42, 0), (1.5, 0.06, 0.8), WOOD)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.cyl((sx * 0.55, 0.2, sz * 0.42), 0.2, 0.05, IRON, seg=10, m=FLAT)
    m.rod((0.75, 0.42, 0), (1.25, 0.9, 0), 0.025, IRON)
    m.rod((1.25, 0.9, -0.2), (1.25, 0.9, 0.2), 0.025, IRON)
    trunks = [((-0.35, 0.65, 0.0), (0.7, 0.4, 0.6), C("7a3a2a")), ((0.38, 0.6, 0.05), (0.6, 0.3, 0.5), C("2f5d9e")),
              ((-0.3, 0.97, 0.0), (0.5, 0.26, 0.42), C("4a6a3a")), ((0.35, 0.85, 0.0), (0.36, 0.2, 0.3), C("d8b07a"))]
    for c, s, col in trunks:
        m.box(c, s, col, bevel=0.02, segments=1)
        m.box((c[0], c[1], c[2] + s[2] / 2 + 0.005), (s[0] * 0.9, 0.04, 0.01), BRASS)
    return one(m)


def timetable_board() -> list:
    m = Part()
    for sx in (-1, 1):
        m.cyl((sx * 0.45, 0.9, 0), 0.04, 1.8, IRON, seg=6)
    m.board((0, 1.45, 0.02), 1.0, 0.6, C("2a3a5e"), "", CHALK, 0.1, depth=0.04, frame=BRASS)
    m.words("Next train:", mu.Matrix.Translation(at(0, 1.55, 0.05)), 0.13, CHALK, 0.85)
    m.words("soon!", mu.Matrix.Translation(at(0, 1.33, 0.05)), 0.16, C("ffe24a"), 0.85)
    return one(m)


def wall_pier() -> list:
    """A brick pier (0.8 m square, 1.4 m) with a cream cap and a cream globe lamp."""
    m = Part()
    m.box((0, 0.7, 0), (0.8, 1.4, 0.8), BRICK)
    for y in (0.35, 0.7, 1.05):
        m.box((0, y, 0), (0.82, 0.03, 0.82), BRICK_DARK)
    m.box((0, 1.45, 0), (0.92, 0.1, 0.92), CAP)
    m.cyl((0, 1.55, 0), 0.12, 0.1, CREAM_DARK, seg=8)
    m.ball((0, 1.78, 0), 0.2, C("ffc04a"), seg=8, glow=True)
    return one(m)


def wall_piece() -> list:
    """A 2 m piece of the town wall: brick, 1.0 m high, 0.6 m thick, cream cap."""
    m = Part()
    m.box((0, 0.5, 0), (2.0, 1.0, 0.6), BRICK)
    m.box((0, 0.33, 0.301), (2.0, 0.03, 0.01), BRICK_DARK)
    m.box((0, 0.66, 0.301), (2.0, 0.03, 0.01), BRICK_DARK)
    m.box((0, 0.33, -0.301), (2.0, 0.03, 0.01), BRICK_DARK)
    m.box((0, 0.66, -0.301), (2.0, 0.03, 0.01), BRICK_DARK)
    m.box((0, 1.04, 0), (2.02, 0.08, 0.7), CAP)
    return one(m)


def railing_piece() -> list:
    """A 2 m piece of the south side: a 0.45 m brick base and a black iron railing on top."""
    m = Part()
    m.box((0, 0.225, 0), (2.0, 0.45, 0.5), BRICK)
    m.box((0, 0.47, 0), (2.02, 0.05, 0.56), CAP)
    m.rod((-1.0, 1.4, 0), (1.0, 1.4, 0), 0.025, IRON)
    m.rod((-1.0, 0.6, 0), (1.0, 0.6, 0), 0.02, IRON)
    for k in range(10):
        x = -0.9 + k * 0.2
        m.rod((x, 0.5, 0), (x, 1.5, 0), 0.015, IRON)
        m.cyl((x, 1.53, 0), 0.025, 0.06, IRON, r2=0.0, seg=4)
    return one(m)


def gateway() -> list:
    """The north opening: piers 1.2 m square, 4.2 m tall at x +-2.8, an iron bar at 3.6 m and the
    "WINDY PASS" board."""
    m = Part()
    for sx in (-1, 1):
        x = sx * 2.8
        m.box((x, 2.1, 0), (1.2, 4.2, 1.2), BRICK)
        for y in [0.5 + 0.5 * k for k in range(8)]:
            m.box((x, y, 0), (1.22, 0.03, 1.22), BRICK_DARK)
        m.box((x, 4.28, 0), (1.36, 0.16, 1.36), CAP)
        m.box((x, 0.15, 0), (1.32, 0.3, 1.32), CAP)
        m.ball((x, 4.6, 0), 0.3, C("ffc04a"), seg=8, glow=True)
        m.cyl((x, 4.38, 0), 0.16, 0.08, CREAM_DARK, seg=8)
    m.beam((-2.2, 3.6, 0), (2.2, 3.6, 0), 0.1, 0.1, IRON)
    for k in range(9):
        x = -2.0 + k * 0.5
        m.rod((x, 3.6, 0), (x, 3.95, 0), 0.015, IRON)
        m.ball((x, 3.98, 0), 0.03, IRON, seg=4)
    m.board((0, 3.1, 0.06), 3.0, 0.6, C("2f4a2a"), "WINDY PASS", CHALK, 0.34, depth=0.06, frame=BRASS, tilt=0.35)
    for sx in (-1, 1):
        m.rod((sx * 1.2, 3.55, 0), (sx * 1.2, 3.35, 0.06), 0.015, IRON)
    return one(m)


# ------------------------------------------------------------------ the wild
def split_rail_fence() -> list:
    """A 1.6 m zig-zag split-rail piece, 1.1 m tall."""
    m = Part()
    for sx in (-1, 1):
        m.box((sx * 0.8, 0.55, sx * 0.12), (0.12, 1.1, 0.12), WOOD_GREY)
    for k in range(3):
        y = 0.3 + k * 0.33
        m.beam((-0.85, y, -0.12), (0.85, y + 0.04, 0.12), 0.08, 0.1, C("a89878") if k % 2 else WOOD_GREY)
    return one(m)


def edging_stone() -> list:
    m = Part()
    m.box((0, 0.07, 0), (0.32, 0.14, 0.24), LIME)
    m.box((0, 0.142, 0), (0.28, 0.01, 0.2), LIME_TOP)
    return one(m)


def outcrop(scale: float, seed: int) -> list:
    """Flat-bedded limestone: stacked slabs, cream with darker tops."""
    rng = random.Random(seed)
    m = Part()
    y = 0.0
    for i in range(3 if scale > 1 else 2):
        w = (1.8 - i * 0.4) * scale
        d = (1.4 - i * 0.3) * scale
        h = rng.uniform(0.3, 0.45) * scale
        m.box((rng.uniform(-0.1, 0.1), y + h / 2, rng.uniform(-0.1, 0.1)), (w, h, d), LIME, bevel=0.05, segments=1,
              turn=rng.uniform(-0.3, 0.3))
        m.box((rng.uniform(-0.05, 0.05), y + h + 0.015, 0), (w * 0.9, 0.03, d * 0.88), LIME_TOP, turn=rng.uniform(-0.3, 0.3))
        y += h
    for k in range(3):
        a = rng.uniform(0, 6.28)
        m.nub((math.cos(a) * 0.9 * scale, 0.17, math.sin(a) * 0.7 * scale), 0.18, SAGE)
    return one(m)


def sumac() -> list:
    """A staghorn sumac: a low red crown of lumps on leaning stems, three dark cones (about 220 triangles:
    many stand in the wild)."""
    rng = random.Random(17)
    m = Part()
    for k in range(3):
        a = k * 2.1
        m.rod((0, 0, 0), (math.cos(a) * 0.3 + 0.2, 0.9, math.sin(a) * 0.3), 0.04, C("6a4030"))
    reds = [C("a83426"), C("bc5426"), C("8c2a24"), C("c46c30")]
    for k in range(5):
        a = k * 1.257 + rng.uniform(-0.3, 0.3)
        m.ball((math.cos(a) * 0.42 + 0.2, 0.85 + rng.uniform(-0.2, 0.25), math.sin(a) * 0.4), rng.uniform(0.34, 0.46),
               reds[k % 4], seg=5, lumpy=0.2)
    for k in range(3):
        m.cyl((0.1 + k * 0.2, 1.35, rng.uniform(-0.2, 0.2)), 0.07, 0.28, C("6a1a1c"), r2=0.01, seg=4)
    return one(m)


def flowers(petal: tuple, seed: int, tall: float) -> list:
    rng = random.Random(seed)
    m = Part()
    # A clump of leaves at the foot, then stems with flower heads (each a few petals' worth).
    for k in range(4):
        a = k * 1.571 + rng.uniform(-0.4, 0.4)
        m.nub((math.cos(a) * 0.33, 0.12, math.sin(a) * 0.33), 0.28, C("4a7a32"), sq=(1.0, 0.5, 1.0))
    for k in range(9):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0, 0.6)
        x, z = math.cos(a) * r, math.sin(a) * r
        h = tall * rng.uniform(0.7, 1.15)
        m.rod((x, 0, z), (x + 0.12, h, z), 0.015, C("4a7a32"))
        m.nub((x + 0.12, h, z), 0.14, petal, sq=(1.0, 0.6, 1.0))
    return one(m)


def picnic_table() -> list:
    m = Part()
    for k in range(4):
        m.box((0, 0.74, -0.33 + k * 0.22), (1.8, 0.05, 0.2), WOOD)
    for sz in (-1, 1):
        m.box((0, 0.44, sz * 0.62), (1.8, 0.05, 0.26), WOOD)
        for sx in (-1, 1):
            m.beam((sx * 0.7, 0, sz * 0.75), (sx * 0.7, 0.74, sz * 0.05), 0.06, 0.08, WOOD_DARK)
    return one(m)


def lightning_tree() -> list:
    """A split, scorched oak: a stout trunk torn in two at 1.6 m, each half reaching out with its own
    branches and a few hardy leaf clumps, a yellow scar down the split."""
    m = Part()
    scorch = C("2a2420")
    bark = C("4a3a30")
    m.cyl((0, 0.2, 0), 0.75, 0.4, scorch, r2=0.5, seg=8)
    m.cyl((0, 1.0, 0), 0.5, 1.6, bark, r2=0.42, seg=8)
    rng = random.Random(4)
    for side in (-1, 1):
        base = (side * 0.18, 1.7, 0.0)
        top = (side * 1.7, 4.4, side * 0.3)
        m.bar(base, top, 0.3, bark if side > 0 else scorch, sides=7)
        for k, (t, reach, rise) in enumerate(((0.45, 1.3, 0.9), (0.75, 1.0, 1.1), (1.0, 0.8, 0.9))):
            p = tuple(base[i] + (top[i] - base[i]) * t for i in range(3))
            q = (p[0] + side * reach * (0.6 if k == 1 else 1.0), p[1] + rise, p[2] + (0.7 if k % 2 else -0.6))
            m.bar(p, q, 0.11, scorch, sides=5)
            m.ball(q, 0.5, C("4a6a3a") if k % 2 else C("5a7a3e"), seg=6, lumpy=0.2)
        # Splinters at the tear.
        for k in range(3):
            m.cyl((side * 0.12 + rng.uniform(-0.1, 0.1), 1.75, rng.uniform(-0.2, 0.2)), 0.06, 0.5, C("c8b080"), r2=0.0, seg=4)
    pts = [(0.0, 0.4, 0.45), (0.1, 0.9, 0.44), (-0.04, 1.3, 0.42), (0.05, 1.75, 0.3)]
    for a, b in zip(pts, pts[1:]):
        m.bar(a, b, 0.06, C("ffe24a"), sides=4, glow=True)
    return one(m)


def kite() -> list:
    """A pink kite with a cyan tail (caught in a pine: its tail hangs down)."""
    m = Part()
    m.prism_at([(0, -0.45), (0.3, 0), (0, 0.35), (-0.3, 0)], 0.02, PINK, (0, 0, 0))
    m.rod((0, -0.45, 0.012), (0, 0.35, 0.012), 0.01, WOOD_DARK)
    m.rod((-0.3, 0, 0.012), (0.3, 0, 0.012), 0.01, WOOD_DARK)
    pts = [(0, -0.45, 0)] + [(0.08 * math.sin(k * 1.3), -0.45 - k * 0.22, 0) for k in range(1, 7)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        m.rod(a, b, 0.008, CHALK)
        m.prism_at([(-0.05, 0), (0.05, 0), (0, -0.06)], 0.01, CYAN, b)
    return one(m)


def drinking_fountain() -> list:
    m = Part()
    m.cyl((0, 0.45, 0), 0.22, 0.9, GRANITE, r2=0.18, seg=10)
    m.cyl((0, 0.95, 0), 0.3, 0.12, GRANITE, seg=12)
    m.cyl((0, 1.0, 0), 0.24, 0.04, C("8fbbe0"), seg=12)
    m.bar((0.0, 1.0, 0), (0.0, 1.12, 0.08), 0.025, BRASS)
    m.ball((0.0, 1.13, 0.09), 0.035, BRASS, seg=6)
    m.box((0.0, 0.3, 0.6), (0.3, 0.3, 0.3), GRANITE_DARK)
    return one(m)


def feed_sack() -> list:
    m = Part()
    m.ball((0, 0.3, 0), 0.32, C("c8a878"), sq=(1.0, 1.1, 0.7), seg=10, ground=0.0)
    m.cyl((0, 0.66, 0), 0.08, 0.1, C("a88a5a"), r2=0.12, seg=6)
    m.box((0, 0.32, 0.23), (0.3, 0.16, 0.01), EAST_RED)
    return one(m)


def signpost() -> list:
    """The travel signpost in Galecrest's style: a brown post, two white old rail trail finger boards (the game puts
    the words on them) and a small trail-blaze diamond on top."""
    m = Part()
    m.box((0, 1.25, 0), (0.14, 2.5, 0.14), C("6a4a32"))
    m.box((0, 0.05, 0), (0.4, 0.1, 0.4), C("8a7a6a"))
    for k, (y, d) in enumerate(((2.05, 1), (1.65, -1))):
        m.prism_at([(0, -0.15), (0.95 * d, -0.15), (1.1 * d, 0), (0.95 * d, 0.15), (0, 0.15)] if d > 0 else
                   [(0, 0.15), (0.95 * d, 0.15), (1.1 * d, 0), (0.95 * d, -0.15), (0, -0.15)], 0.05, CHALK, (0, y, 0.09))
    m.prism_at([(0, -0.12), (0.12, 0), (0, 0.12), (-0.12, 0)], 0.04, C("2f6a3a"), (0, 2.68, 0))
    m.prism_at([(0, -0.07), (0.07, 0), (0, 0.07), (-0.07, 0)], 0.045, CHALK, (0, 2.68, 0))
    return one(m)


def trail_sign() -> list:
    m = Part()
    m.box((0, 0.7, 0), (0.1, 1.4, 0.1), WOOD_DARK)
    m.board((0, 1.35, 0.07), 0.9, 0.4, C("ffd23a"), "Hold your hat!", INK, 0.11, depth=0.04, tilt=0.25)
    return one(m)


# ------------------------------------------------------------------ trees
def oak() -> list:
    """A round town oak: crown 3.4 m across."""
    rng = random.Random(31)
    m = Part()
    m.cyl((0, 1.2, 0), 0.22, 2.4, BARK, r2=0.16, seg=8)
    for k in range(3):
        a = k * 2.1
        m.bar((0, 2.0, 0), (math.cos(a) * 0.8, 2.9, math.sin(a) * 0.8), 0.09, BARK, sides=5)
    for k in range(9):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.3, 1.2)
        m.ball((math.cos(a) * r, 3.3 + rng.uniform(-0.5, 0.6), math.sin(a) * r), rng.uniform(0.8, 1.1),
               LEAF if k % 2 else LEAF_LIGHT, seg=8, lumpy=0.12)
    return one(m)


def pine_bent() -> list:
    """A wind-bent pine leaning east (+x): stacked cones on a curved trunk."""
    m = Part()
    pts = [(0.0, 0.0, 0.0), (0.15, 1.5, 0.0), (0.5, 3.0, 0.0), (1.0, 4.4, 0.0), (1.5, 5.5, 0.0)]
    for a, b in zip(pts, pts[1:]):
        m.bar(a, b, 0.16, BARK, sides=6)
    for k, (y, r, h) in enumerate(((1.6, 1.5, 1.6), (2.7, 1.25, 1.5), (3.7, 1.0, 1.4), (4.6, 0.7, 1.2), (5.3, 0.4, 1.0))):
        x = 0.1 + (y / 5.5) ** 1.6 * 1.5
        m.cyl((x + 0.25, y + h / 2, 0), r, h, PINE if k % 2 == 0 else PINE_LIGHT, r2=0.05, seg=7,
              scale=(1.25, 1.0))
    return one(m)


def drain_grate() -> list:
    m = Part()
    m.box((0, 0.008, 0), (0.36, 0.016, 0.6), C("3a3a40"))
    for k in range(6):
        m.box((0, 0.018, -0.25 + k * 0.1), (0.3, 0.006, 0.04), C("1a1a1e"))
    return one(m)


# ------------------------------------------------------------------ Windy Pass
WALNUT_BARK = C("4a3a30")
WALNUT_LEAF = C("3f6a2e")
WALNUT_LEAF_LIGHT = C("6a8f3a")
WALNUT_HULL = C("8aa83a")
WALNUT_SHELL = C("6a4a2a")


def walnut() -> list:
    """A black walnut: a tall straight grey-brown trunk, branches fanning high, a broad open crown of
    small leaf clumps (lighter on top), a few green nuts hanging under it. Crown about 5 m across."""
    rng = random.Random(41)
    m = Part()
    m.cyl((0, 1.5, 0), 0.26, 3.0, WALNUT_BARK, r2=0.19, seg=8)
    for k in range(5):
        a = k * 1.26 + 0.3
        m.bar((0, 2.6, 0), (math.cos(a) * 1.5, 3.9 + (k % 2) * 0.4, math.sin(a) * 1.5), 0.08, WALNUT_BARK, sides=5)
    # Bark ridges: a few dark strips up the trunk.
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        m.box((math.cos(a) * 0.23, 1.4, math.sin(a) * 0.23), (0.05, 2.6, 0.05), C("3a2c24"), turn=a)
    for k in range(11):
        a = k * 2.4
        r = 0.35 + 0.16 * k
        y = 4.1 + rng.uniform(-0.4, 0.7) - r * 0.15
        light = y > 4.3
        m.ball((math.cos(a) * r, y, math.sin(a) * r), rng.uniform(0.8, 1.05), WALNUT_LEAF_LIGHT if light else WALNUT_LEAF,
               sq=(1.15, 0.7, 1.15), seg=5, lumpy=0.14)
    for k in range(6):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.8, 1.8)
        m.nub((math.cos(a) * r, 3.35, math.sin(a) * r), 0.09, WALNUT_HULL)
    return one(m)


def walnut_basket() -> list:
    """A woven basket heaped with walnuts, a wooden rake leaning on it, nuts spilled on the grass."""
    rng = random.Random(43)
    m = Part()
    m.cyl((0, 0.22, 0), 0.34, 0.44, C("b8925a"), r2=0.28, seg=8)
    for k in range(2):
        m.cyl((0, 0.12 + k * 0.2, 0), 0.31 + k * 0.03, 0.04, C("8a6a3a"), seg=8)
    m.ball((0, 0.44, 0), 0.3, WALNUT_SHELL, sq=(1.0, 0.45, 1.0), seg=6, lumpy=0.25)
    for k in range(7):
        a = rng.uniform(0, 6.28)
        m.nub((math.cos(a) * rng.uniform(0.25, 0.55) + 0.2, 0.05, math.sin(a) * rng.uniform(0.25, 0.5) + 0.15), 0.06,
              WALNUT_HULL if k % 2 else WALNUT_SHELL)
    m.bar((-0.36, 0.0, 0.25), (-0.12, 1.25, -0.05), 0.025, WOOD, sides=4)
    m.box((-0.42, 0.04, 0.32), (0.45, 0.04, 0.08), WOOD_DARK, turn=0.6)
    return one(m)


def walnut_drop() -> list:
    """Fallen walnuts and a few yellow leaflets under a walnut tree (a flat scatter, 1.6 m across)."""
    rng = random.Random(47)
    m = Part()
    for k in range(10):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.1, 0.8)
        m.nub((math.cos(a) * r, 0.04, math.sin(a) * r), 0.055, WALNUT_HULL if k % 3 else WALNUT_SHELL)
    for k in range(8):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.2, 0.9)
        m.box((math.cos(a) * r, 0.008, math.sin(a) * r), (0.16, 0.012, 0.05), C("e0c040") if k % 2 else C("c8a838"),
              turn=rng.uniform(0, 3.1))
    return one(m)


def whirligig(blades: tuple, seed: int) -> list:
    """A wind whirligig on a post: a four-bladed pinwheel turned to the wind, a tail fin, a little
    weather cock bead on top. Windy Pass's wind made visible (Galecrest's storm feel)."""
    rng = random.Random(seed)
    m = Part()
    h = 1.6 + rng.uniform(-0.2, 0.3)
    m.cyl((0, h / 2, 0), 0.035, h, WOOD_GREY, seg=5)
    m.box((0, 0.06, 0), (0.22, 0.12, 0.22), WOOD_DARK)
    m.beam((-0.45, h + 0.05, 0), (0.15, h + 0.05, 0), 0.05, 0.05, WOOD_DARK)
    m.prism_at([(0, 0), (0.0, 0.32), (-0.32, 0.05)], 0.02, blades[1], (-0.45, h + 0.05, 0), turn=math.pi / 2)
    for k in range(4):
        a = k * math.pi / 2 + 0.3
        tip = (math.cos(a) * 0.42, math.sin(a) * 0.42)
        side = (math.cos(a + 0.6) * 0.22, math.sin(a + 0.6) * 0.22)
        bm_pts = [(0.0, 0.0), tip, side]
        m.prism_at(bm_pts, 0.02, blades[k % 2], (0.2, h + 0.05, 0.0), turn=math.pi / 2)
    m.ball((0.22, h + 0.05, 0), 0.05, BRASS, seg=6)
    return one(m)


def limestone_shelf() -> list:
    """A shelf of flat-bedded limestone stepping out of the slope: three wide thin slabs, each set back,
    moss and a fern tuft on the steps, a crack down the front. About 3 x 1.8 m, 1.2 m tall."""
    rng = random.Random(53)
    m = Part()
    y = 0.0
    for i, (w, d, h) in enumerate(((3.0, 1.8, 0.42), (2.5, 1.35, 0.4), (1.7, 0.9, 0.38))):
        m.box((rng.uniform(-0.1, 0.1), y + h / 2, -i * 0.22), (w, h, d), LIME if i % 2 == 0 else LIME_MID,
              bevel=0.05, segments=1, turn=rng.uniform(-0.08, 0.08))
        m.box((0, y + h + 0.012, -i * 0.22 - 0.05), (w * 0.92, 0.025, d * 0.85), LIME_TOP)
        for k in range(2):
            m.nub((rng.uniform(-w / 2 + 0.3, w / 2 - 0.3), y + h + 0.06, d / 2 - i * 0.22 - 0.15), 0.14, SAGE)
        y += h
    m.box((0.35, 0.55, 0.91), (0.04, 0.9, 0.02), C("b8ac94"))
    for k in range(5):
        a = k * 1.25
        m.bar((-1.25, 0.0, 0.75), (-1.25 + math.cos(a) * 0.4, 0.45, 0.75 + math.sin(a) * 0.3), 0.03, C("4f8a36"), sides=3)
    return one(m)


# ------------------------------------------------------------------ the wild's edge
def ledge(height: float, seed: int) -> list:
    """A limestone ledge on the wild's edge: a block 3.0 x 1.6 m, uneven layers, a darker top."""
    rng = random.Random(seed)
    m = Part()
    y = 0.0
    layers = 3
    for i in range(layers):
        h = height / layers * rng.uniform(0.85, 1.15) if i < layers - 1 else height - y
        m.box((rng.uniform(-0.08, 0.08), y + h / 2, rng.uniform(-0.06, 0.06)), (3.0 - i * 0.12, h, 1.6 - i * 0.06),
              LIME if i % 2 == 0 else LIME_MID)
        y += h
    m.box((0, height + 0.015, 0), (2.7, 0.03, 1.4), LIME_TOP)
    for k in range(2):
        m.nub((rng.uniform(-1.2, 1.2), height + 0.08, rng.uniform(-0.4, 0.4)), 0.16, SAGE)
    return one(m)


def string_lights(width: float, base: float, drop: float, sag: float, count: int) -> list:
    """A string of bulbs across `width` m, its west end at `base` m and its east `drop` m lower, sagging
    `sag` in the middle; the bulbs brass, cyan and pink in turn. The origin on the
    ground under its middle."""
    m = Part()
    a = (-width / 2, base, 0.0)
    b = (width / 2, base - drop, 0.0)
    pts = []
    for k in range(count + 2):
        t = k / (count + 1)
        pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag * math.sin(math.pi * t), 0.0))
    for p, q in zip(pts, pts[1:]):
        m.rod(p, q, 0.012, IRON)
    for k, p in enumerate(pts[1:-1]):
        m.bulb((p[0], p[1] - 0.09, p[2]), 0.075, (BRASS, CYAN, PINK)[k % 3])
    return one(m)


# ------------------------------------------------------------------ hats (worn on the head: origin on its top)
def checker_cap() -> list:
    m = Part()
    m.ball((0, 0.0, 0), 0.2, INK, seg=8, sq=(1.0, 0.6, 1.0))
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        m.nub((math.cos(a) * 0.15, 0.08, math.sin(a) * 0.15), 0.07, CHALK)
    m.box((0, 0.0, 0.22), (0.3, 0.03, 0.18), EAST_RED)
    return one(m)


def cowboy_hat(colour, band) -> list:
    m = Part()
    m.cyl((0, 0.0, 0), 0.36, 0.04, colour, seg=12, scale=(1.0, 0.85))
    m.cyl((0, 0.12, 0), 0.17, 0.2, colour, r2=0.14, seg=10)
    m.cyl((0, 0.04, 0), 0.172, 0.05, band, seg=10)
    return one(m)


def beret() -> list:
    m = Part()
    m.ball((0.03, 0.02, 0), 0.22, WEST_BLUE, seg=10, sq=(1.0, 0.35, 1.0))
    m.nub((0.03, 0.1, 0), 0.03, WEST_DARK)
    return one(m)


def back_cap() -> list:
    m = Part()
    m.ball((0, 0.0, 0), 0.2, C("ff7a2a"), seg=8, sq=(1.0, 0.6, 1.0))
    m.box((0, 0.0, -0.22), (0.3, 0.03, 0.18), INK)
    return one(m)


def rain_hood() -> list:
    m = Part()
    m.ball((0, -0.08, -0.02), 0.26, C("ffd23a"), seg=10, sq=(1.0, 0.9, 1.0))
    return one(m)


def scarf() -> list:
    """A striped scarf round the neck, its end blowing east."""
    m = Part()
    m.cyl((0, 0.0, 0), 0.2, 0.1, C("e84a3a"), seg=10)
    for k in range(4):
        m.box((0.25 + k * 0.12, -0.02 - k * 0.03, 0.05), (0.12, 0.08, 0.03), C("e84a3a") if k % 2 else CHALK)
    return one(m)


# ------------------------------------------------------------------ flat street pieces (many copies, one draw call)
def line_disc() -> list:
    """A brass disc set in the line (0.44 m), every 2.5 m down Line Street."""
    m = Part()
    m.cyl((0, 0.012, 0), 0.22, 0.024, BRASS, seg=16)
    m.cyl((0, 0.026, 0), 0.15, 0.004, C("f2c870"), seg=12, glow=True)
    return one(m)


def line_strip() -> list:
    """The line: a brass strip set into Line Street down its whole length (32 m), glowing at
    night. It stands just over the painted marks so it reads over the
    crosswalks too."""
    m = Part()
    m.box((0, 0.018, 0), (0.1, 0.036, 31.6), BRASS, glow=True)
    return one(m)


def music_star() -> list:
    """A brass music star set in the west sidewalk (0.6 m)."""
    m = Part()
    outline = []
    for k in range(10):
        r = 0.3 if k % 2 == 0 else 0.13
        a = math.pi / 2 + k * math.pi / 5
        outline.append((r * math.cos(a), r * math.sin(a)))
    import bmesh
    bm = bmesh.new()
    low = [bm.verts.new((x, -z, 0.0)) for x, z in outline]
    high = [bm.verts.new((x, -z, 0.024)) for x, z in outline]
    faces = [bm.faces.new(list(reversed(low))), bm.faces.new(high)]
    for k in range(len(outline)):
        bm.faces.new((low[k], low[(k + 1) % len(outline)], high[(k + 1) % len(outline)], high[k]))
    bmesh.ops.triangulate(bm, faces=faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    m.add(bm, BRASS, False, mu.Matrix.Identity(4))
    return one(m)


BUILDERS = {
    "lamp-west": lamp_west, "lamp-east": lamp_east,
    "hydrant-west": lambda: hydrant(WEST_BLUE, WEST_DARK), "hydrant-east": lambda: hydrant(EAST_RED, EAST_DARK),
    "parking-meter": parking_meter, "traffic-signal": traffic_signal,
    "photo-sign": photo_sign, "bench-west": lambda: bench(WEST_BLUE), "bench-east": lambda: bench(EAST_RED),
    "dogwood": lambda: flower_tree(C("f6f3ea"), C("ffffff"), 1), "redbud": lambda: flower_tree(C("e8a0c8"), C("f0b8d8"), 2),
    "iris-planter": iris_planter, "cafe-table": cafe_table, "cafe-chair": cafe_chair, "bike-rack": bike_rack,
    "mailbox": mailbox, "record-crate": record_crate,
    "chalkboard-songs": lambda: chalkboard(("New songs", "today!")), "chalkboard-sing": lambda: chalkboard(("Sing", "along!")),
    "jukebox": jukebox, "rope-post": rope_post, "rope": rope, "popcorn-cart": popcorn_cart, "tyre-stack": tyre_stack,
    "checker-flag": checker_flag, "pit-barrier": pit_barrier, "weather-mast": weather_mast,
    "instrument-box": instrument_box, "busker-stage": busker_stage, "speaker-box": speaker_box, "mic-stand": mic_stand,
    "guitar-case": guitar_case, "hay-bale": hay_bale, "light-pole": light_pole, "station-clock": station_clock,
    "luggage-cart": luggage_cart, "timetable-board": timetable_board, "wall-pier": wall_pier, "wall-piece": wall_piece,
    "railing-piece": railing_piece, "gateway": gateway, "split-rail-fence": split_rail_fence, "edging-stone": edging_stone,
    "outcrop-big": lambda: outcrop(1.3, 11), "outcrop-small": lambda: outcrop(0.75, 12), "sumac": sumac,
    "flowers-goldenrod": lambda: flowers(C("f2c82e"), 21, 0.6), "flowers-chicory": lambda: flowers(C("6f8fe8"), 22, 0.5),
    "flowers-lace": lambda: flowers(C("f6f3e6"), 23, 0.7), "picnic-table": picnic_table,
    "lightning-tree": lightning_tree, "kite": kite, "drinking-fountain": drinking_fountain, "feed-sack": feed_sack,
    "signpost": signpost, "trail-sign": trail_sign, "oak": oak, "pine-bent": pine_bent, "drain-grate": drain_grate,
    "ledge-low": lambda: ledge(1.5, 31),
    "ledge-high": lambda: ledge(1.9, 32), "string-lights-street": lambda: string_lights(4.6, 3.6, 0.4, 0.6, 13),
    # The busker string hangs from the light poles' crossbars (light_pole: 3.1 m bar, 3.25 m bulb).
    "string-lights-busker": lambda: string_lights(8.6, 3.2, 0.0, 0.8, 13),
    "hat-checker-cap": checker_cap, "hat-straw": lambda: cowboy_hat(C("e8cf8a"), C("8a5a36")),
    "line-disc": line_disc, "music-star": music_star, "line-strip": line_strip,
    "walnut": walnut, "walnut-basket": walnut_basket, "walnut-drop": walnut_drop,
    "whirligig-red": lambda: whirligig((EAST_RED, BRASS), 61), "whirligig-blue": lambda: whirligig((WEST_BLUE, CYAN), 62),
    "limestone-shelf": limestone_shelf, "hat-beret": beret, "hat-back-cap": back_cap, "hat-hood": rain_hood, "hat-scarf": scarf,
    **props_more.BUILDERS,
}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name in argv or list(BUILDERS):
        reset()
        obs = BUILDERS[name]()
        export(obs, os.path.join(OUT, "%s.glb" % name))


if __name__ == "__main__":
    main()
