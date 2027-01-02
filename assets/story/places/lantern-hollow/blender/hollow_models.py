"""Builds Lantern Hollow's own models in headless Blender as assets/story/places/lantern-hollow/<name>.glb.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P assets/story/places/lantern-hollow/blender/hollow_models.py -- \
      --out assets/story/places/lantern-hollow --blend-dir <scratch folder> [--only lantern-tree,moon-cap]

Then blender/imports.sh gives each its .import (the town pieces' import: vertex colours, "Glow", "Glass").
Shapes and colours are our own. Origins are at the middle on the ground. Everything here grows: soft round
shapes, dark blue-green leaves, warm lantern light, cool mushroom light. Each model has its triangle budget.
- lantern-flower: a lamp-tall bent stem; its "Bulb" (a node of its own, the origin at the stem's end) hangs
  closed and dark until the tamer comes (scripts/story/hollow_lanterns.gd lights it).
- lantern-tree: the old tree in the north, lanterns in its branches, a hollow between its roots.
"""

import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../../scripts/story/blender"))
import rock_kit  # noqa: E402
from hearth_kit import GLASS, GLOW, Model, args, at, export, tris  # noqa: E402

BARK = ["4a3b46", "56465a", "3c3040"]
BARK_LIGHT = "6d5a70"
LEAF_DEEP = "235c6c"
LEAF_SHADE = "123848"
LEAF = ["236468", "2c7872", "215a6c"]
LEAF_LIGHT = "5cb8a8"
STEM = "3f7d62"
AMBER = "ffb347"
AMBER_DEEP = "ff9430"
CYAN = "4fe3ff"
PINK = "ff7ad1"
VIOLET = "a77bff"
STONE = ["7b8098", "8b90a8", "6b7088"]
MOSS = ["3f7a4e", "559460"]


def leafy(m: Model, middle: tuple, size: float, rng: random.Random, count: int = 9, flat: float = 0.7, tufts: float = 2.0) -> None:
    """A soft crown: a dark heart with clumps of leaves round it, lighter where the sky falls on them, and a rough edge of leaves."""
    rock_kit.crown(m, middle, (size * 0.9, size * 0.9 * flat, size * 0.9), (LEAF_SHADE, LEAF_DEEP, LEAF[0]), rng.randrange(1 << 30), LEAVES, 2.2, 1, 0.06)
    for k in range(count):
        a = 2.4 * k + rng.uniform(-0.3, 0.3)
        high = (k + 0.5) / count
        out = size * 0.62 * math.sqrt(max(1.0 - high * high, 0.05))
        spot = (middle[0] + math.cos(a) * out, middle[1] + size * flat * (high * 0.95 - 0.12), middle[2] + math.sin(a) * out)
        big = size * rng.uniform(0.44, 0.56)
        rock_kit.crown(m, spot, (big, big * 0.8, big), (LEAF_DEEP, LEAF[k % 3], LEAF_LIGHT if high > 0.4 else LEAF[1]), rng.randrange(1 << 30), LEAVES, 2.0, 2 if size > 1.5 and high > 0.5 else 1, 0.12)
    for k in range(int(count * tufts)):
        a = 2.4 * k + rng.uniform(-0.4, 0.4)
        high = rng.uniform(-0.1, 0.85)
        out = size * math.sqrt(max(1.0 - high * high, 0.1)) * 0.97
        spot = (middle[0] + math.cos(a) * out, middle[1] + size * flat * high, middle[2] + math.sin(a) * out)
        m.leaf_fan(spot, 3, size * 0.24, size * 0.13, LEAF_LIGHT if high > 0.45 else LEAF[k % 3], droop=0.5, seed=k, rise=0.45)


# Where the old stone and the bark lie across the painted picture (build_stone_paint.py: old).
STONE_ACROSS, BARK_ACROSS, LEAVES = (0.0, 0.25), (0.2525, 0.4975), (0.5, 1.0, 0.0, 1.0)


def limb(m: Model, line: list, wide: list, tone: int, sides: int = 9, lobes: float = 0.12, twist: float = 0.0, end: bool = False, foot: float = 0.9) -> None:
    """A trunk, a root or a branch along `line`, round and whole, in the old trees' bark."""
    r = rock_kit.Rock(int(abs(line[-1][0] * 91 + line[-1][2] * 37 + line[-1][1] * 13) * 100) + tone)
    r.tube(line, wide, (BARK[2], BARK[tone], BARK_LIGHT), sides, BARK_ACROSS, 2.6, 1, lobes, twist, end, foot)
    r.into(m)


def lantern(m: Model, hang: tuple, drop: float, size: float, colour: str = AMBER) -> None:
    """A paper-lantern fruit on its stalk."""
    x, y, z = hang
    m.rod((x, y, z), (x, y - drop, z), 0.02, BARK[2], 4)
    m.ball((x, y - drop - size * 0.9, z), size, colour, (1.0, 1.15, 1.0), 10, slot=GLOW)
    m.cylinder((x, y - drop - size * 0.05, z), size * 0.62, size * 0.28, BARK[0], top=size * 0.16, sides=8)
    for k in range(5):
        a = 2 * math.pi * k / 5
        m.rod((x + math.cos(a) * size * 0.45, y - drop - size * 0.02, z + math.sin(a) * size * 0.45),
              (x + math.cos(a) * size * 1.02, y - drop - size * 0.85, z + math.sin(a) * size * 1.02), 0.012, BARK[0], 3)


def lantern_tree() -> list:
    m = Model("LanternTree", seed=2)
    rng = random.Random(2)
    # The trunk: three thick strands wound round each other, and roots that spread wide.
    for s in range(3):
        line, wide = [], []
        for k in range(10):
            t = k / 9.0
            a = 2.1 * s + t * 2.6
            r = 0.62 * (1.0 - t * 0.45)
            line.append((math.cos(a) * r, t * 4.9 - 0.2, math.sin(a) * r))
            wide.append((0.76 - 0.36 * t) * (1.0 + 0.35 * max(1.0 - t * 5.0, 0.0)))
        limb(m, line, wide, s, 12, 0.07, 0.35)
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.15, 0.15)
        if abs(math.sin(a) - 1.0) < 0.12:
            continue          # the hollow between the roots, facing south
        far = rng.uniform(2.3, 3.5)
        line, wide = [(math.cos(a) * 0.45, 1.5, math.sin(a) * 0.45)], [0.42]
        for j in range(1, 7):
            t = j / 6.0
            bend = a + 0.35 * t + 0.16 * math.sin(t * 6.0 + k)
            out = 0.6 + (far - 0.6) * t
            line.append((math.cos(bend) * out, 1.15 * (1.0 - t) ** 1.9 + 0.06 * math.sin(t * 7.0 + k) - 0.09 * t, math.sin(bend) * out))
            wide.append(0.4 * (1.0 - t * 0.74))
        limb(m, line, wide, k % 3, 8, 0.1, 0.0, True, 0.5)
    m.ball((0.0, 0.75, 1.02), 0.62, "150f1a", (0.8, 1.15, 0.45), 12)
    # Branches out to the crowns, the crowns, and lanterns under their rims.
    crowns = [((0.0, 6.6, -0.6), 2.5), ((-2.7, 5.4, 0.3), 1.8), ((2.8, 5.5, 0.1), 1.85), ((-1.3, 5.6, 1.9), 1.35), ((1.6, 5.7, 1.8), 1.3),
              ((-1.7, 6.1, -2.3), 1.6), ((2.0, 6.2, -2.2), 1.6)]
    for middle, size in crowns:
        low, high = (middle[0] * 0.08, 3.9, middle[2] * 0.08), (middle[0] * 0.85, middle[1] - size * 0.25, middle[2] * 0.85)
        limb(m, [low, ((low[0] + high[0]) * 0.42, low[1] + (high[1] - low[1]) * 0.62, (low[2] + high[2]) * 0.42), high], [0.34, 0.25, 0.15], 1, 8, 0.05, foot=0.0)
        leafy(m, middle, size, rng, 7, 0.62, 1.4)
    spots = [(-3.5, 1.4), (-2.3, 2.3), (-0.9, 3.0), (0.6, 3.1), (2.2, 2.5), (3.6, 1.3), (-4.1, 0.0), (4.3, -0.1)]
    for k, (x, z) in enumerate(spots):
        lantern(m, (x, 4.9 - 0.12 * (k % 3), z), 0.5 + 0.35 * (k % 3), 0.27 + 0.05 * (k % 2), AMBER if k % 3 else AMBER_DEEP)
    return [rock_kit.finish(m, reach=0.8, deep=0.45, rays=14)]


def lantern_flower() -> list:
    m = Model("Stem", seed=4)
    rng = random.Random(4)
    # A bent stem up and over (towards the camera), three broad leaves at its foot.
    last = (0.0, 0.0, 0.0)
    curve = []
    for k in range(1, 12):
        t = k / 11.0
        a = math.pi * max(t - 0.45, 0.0) / 0.55
        p = (0.0, 2.3 * min(t / 0.62, 1.0) ** 0.9 + 0.38 * math.sin(a) - 0.12 * max(t - 0.8, 0.0) * 5.0, 0.42 * (1.0 - math.cos(a)))
        curve.append(p)
        m.rod(last, p, 0.095 - 0.045 * t, STEM, 5)
        m.ball(p, 0.096 - 0.045 * t, STEM, (1.0, 1.0, 1.0), 5)
        last = p
    m.leaf_fan((0.0, 0.05, 0.0), 6, 0.95, 0.42, LEAF_LIGHT, droop=0.55, seed=3, rise=0.62)
    m.leaf_fan((0.0, 0.03, 0.0), 5, 0.6, 0.3, LEAF[1], droop=0.3, seed=9, rise=0.9)
    m.ball((0.0, 0.0, 0.0), 0.26, MOSS[0], (1.2, 0.5, 1.2), 9, lumpy=0.15)
    end = curve[-1]
    m.cylinder((end[0], end[1] - 0.1, end[2]), 0.2, 0.16, STEM, top=0.06, sides=8)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.quad_slab([(end[0], end[1] - 0.02, end[2]),
                     (end[0] + math.cos(a - 0.4) * 0.26, end[1] - 0.16, end[2] + math.sin(a - 0.4) * 0.26),
                     (end[0] + math.cos(a) * 0.46, end[1] - 0.2, end[2] + math.sin(a) * 0.46),
                     (end[0] + math.cos(a + 0.4) * 0.26, end[1] - 0.16, end[2] + math.sin(a + 0.4) * 0.26)], 0.02, LEAF_LIGHT)
    stem = m.finish()
    b = Model("Bulb", seed=5)
    b.ball((0.0, -0.46, 0.0), 0.4, AMBER, (1.0, 1.12, 1.0), 10, slot=GLOW)
    for k in range(6):
        a = 2 * math.pi * k / 6
        b.ball((math.cos(a) * 0.22, -0.52, math.sin(a) * 0.22), 0.27, "ffc56a" if k % 2 else "ffa83a", (0.85, 1.35, 0.85), 7, slot=GLOW)
    b.cylinder((0.0, -1.0, 0.0), 0.05, 0.14, "fff0c0", top=0.09, sides=8, slot=GLOW)
    bulb = b.finish()
    bulb.data.materials[0].name = "Lantern"   # lit by hollow_lanterns.gd, not with the lamps (DayCycle)
    bulb.location = at(*end)
    return [stem, bulb]


def cap(m: Model, x: float, z: float, tall: float, wide: float, colour: str, dots: str, lean: float, rng: random.Random) -> None:
    """One mushroom: a pale leaning stalk, a round dark cap with a bright rim and glowing dots."""
    top = (x + lean, tall, z + lean * 0.4)
    m.rod((x, -0.05, z), top, wide * 0.17, "c9c4dc", 7)
    m.ball((x, 0.0, z), wide * 0.24, "aaa5c4", (1.0, 0.7, 1.0), 8)
    m.dome((top[0], top[1] - wide * 0.12, top[2]), wide, colour, 4, 13, squash=0.62)
    m.cylinder((top[0], top[1] - wide * 0.2, top[2]), wide * 0.72, wide * 0.09, dots, top=wide * 0.99, sides=13, slot=GLOW)
    for k in range(7):
        a = 2.4 * k + rng.uniform(-0.2, 0.2)
        up = 0.25 + 0.62 * (k / 6.0)
        r = wide * math.cos(math.asin(up))
        spot = (top[0] + math.cos(a) * r, top[1] - wide * 0.12 + wide * 0.62 * up, top[2] + math.sin(a) * r)
        m.ball(spot, wide * (0.13 - 0.006 * k), dots, (1.0, 0.55, 1.0), 5, slot=GLOW)


def moon_cap() -> list:
    m = Model("MoonCap", seed=1)
    rng = random.Random(1)
    cap(m, 0.0, 0.0, 1.45, 0.78, "3a4f9a", CYAN, 0.1, rng)
    cap(m, 0.85, 0.42, 0.85, 0.5, "45429a", CYAN, 0.12, rng)
    cap(m, -0.66, 0.55, 0.6, 0.38, "3a5aa6", CYAN, -0.08, rng)
    for k in range(4):
        m.ball((rng.uniform(-0.8, 1.0), 0.0, rng.uniform(-0.3, 0.8)), rng.uniform(0.2, 0.34), MOSS[k % 2], (1.3, 0.4, 1.2), 8, lumpy=0.15)
    return [m.finish()]


def rose_cap() -> list:
    m = Model("RoseCap", seed=8)
    rng = random.Random(8)
    cap(m, 0.0, 0.0, 0.62, 0.42, "8a3f8f", PINK, 0.06, rng)
    cap(m, -0.5, 0.2, 0.42, 0.3, "7a3f9a", PINK, -0.05, rng)
    cap(m, 0.34, 0.46, 0.3, 0.22, "96459a", PINK, 0.04, rng)
    return [m.finish()]


def night_tree() -> list:
    """The edge wood's tree: a stout trunk under wide dark crowns."""
    m = Model("NightTree", seed=6)
    rng = random.Random(6)
    limb(m, [(0.0, -0.1, 0.0), (0.03, 0.35, 0.02)] + [(0.12 * math.sin(k * 1.3), k * 0.85, 0.1 * math.cos(k * 1.7)) for k in range(1, 5)], [0.62, 0.42, 0.35, 0.3, 0.25, 0.2], 0, 9, 0.12)
    for k in range(5):
        a = 2 * math.pi * k / 5
        limb(m, [(math.cos(a) * 0.12, 0.55, math.sin(a) * 0.12), (math.cos(a) * 0.5, 0.16, math.sin(a) * 0.5), (math.cos(a + 0.2) * 0.98, -0.07, math.sin(a + 0.2) * 0.98)], [0.2, 0.15, 0.06], 1, 6, 0.0, foot=0.5)
    leafy(m, (0.0, 4.5, 0.0), 1.9, rng, 7, 0.72, 0.8)
    leafy(m, (-1.0, 3.6, 0.5), 1.15, rng, 4, 0.66, 0.5)
    leafy(m, (1.0, 3.7, -0.4), 1.2, rng, 4, 0.66, 0.5)
    return [rock_kit.finish(m, reach=0.8, deep=0.45, rays=14)]


def thicket() -> list:
    """The edge's undergrowth, 3.4 m along x: bushes of uneven size and depth, ferns before and between them."""
    m = Model("Thicket", seed=12)
    rng = random.Random(12)
    for x, z, size, flat in ((-1.3, 0.1, 0.85, 0.95), (-0.35, -0.45, 1.1, 1.05), (0.65, 0.3, 0.7, 0.8), (1.45, -0.2, 0.95, 1.0)):
        leafy(m, (x, size * 0.4, z), size, rng, 3, flat, 0.7)
    for k, (x, z) in enumerate(((-0.75, 0.75), (0.2, 0.7), (1.25, 0.8), (-1.6, -0.7), (0.5, -0.9))):
        m.leaf_fan((x, 0.05, z), 6, 0.7 - 0.05 * k, 0.17, LEAF_LIGHT if k % 3 else MOSS[1], droop=0.55, seed=k, rise=0.85)
    return [rock_kit.finish(m, reach=0.7, deep=0.38, rays=14)]


def bush() -> list:
    """One bush that steps out of the thicket, so the wood's edge is no straight line."""
    m = Model("Bush", seed=13)
    rng = random.Random(13)
    leafy(m, (0.0, 0.34, 0.0), 0.8, rng, 6, 0.8, 1.2)
    leafy(m, (0.75, 0.2, 0.25), 0.45, rng, 4, 0.75, 1.0)
    for k in range(3):
        a = 2.1 * k + 0.6
        m.leaf_fan((math.cos(a) * 0.8, 0.04, math.sin(a) * 0.8), 5, 0.5, 0.15, LEAF_LIGHT, droop=0.55, seed=k, rise=0.8)
    return [rock_kit.finish(m, reach=0.7, deep=0.38, rays=14)]


def step_stone(shines: bool = False) -> list:
    """A flat stone with a star let into it; on some the star still shines."""
    m = Model("StepStone", seed=9)
    # A flat stone, broken round, a hollow worn in its middle.
    r = rock_kit.Rock(91)
    sides = 11
    reach = [0.5 * r.rng.uniform(0.88, 1.08) for _ in range(sides)]
    low, body, high = (rock_kit.colour(c) for c in ("454a5e", STONE[1], "a9aec4"))

    def ring(grow: float, up: float) -> list:
        return [at(math.cos(2 * math.pi * k / sides) * reach[k] * grow, up, math.sin(2 * math.pi * k / sides) * reach[k] * grow) for k in range(sides)]
    foot, lip, rim, dish = ring(1.04, -0.08), ring(1.0, 0.025), ring(0.86, 0.05), ring(0.72, 0.035)

    def spot(p) -> tuple:
        return (0.125 + p.x * 0.17, 0.42 + p.y * 0.34)
    middle = at(0.0, 0.035, 0.0)
    for k in range(sides):
        n = (k + 1) % sides
        out = [(foot[q] - at(0.0, -0.08, 0.0)).normalized() for q in (k, n)]
        up = at(0.0, 1.0, 0.0)
        r._out([foot[k], foot[n], lip[n], lip[k]], [low, low, body, body], [out[0], out[1], out[1] + up * 0.3, out[0] + up * 0.3], [(0.02 + 0.015 * k, 0.8), (0.035 + 0.015 * k, 0.8), (0.035 + 0.015 * k, 0.83), (0.02 + 0.015 * k, 0.83)])
        r._out([lip[k], lip[n], rim[n], rim[k]], [body, body, high, high], [out[0] + up, out[1] + up, up, up], [spot(p) for p in (lip[k], lip[n], rim[n], rim[k])])
        r._out([rim[k], rim[n], dish[n], dish[k]], [high, high, body, body], [up] * 4, [spot(p) for p in (rim[k], rim[n], dish[n], dish[k])])
        r._out([dish[k], dish[n], middle], [body, body, body], [up] * 3, [spot(p) for p in (dish[k], dish[n], middle)])
    r.into(m)
    for k in range(5):
        a0 = 2 * math.pi * k / 5
        tip = (math.sin(a0) * 0.27, math.cos(a0) * 0.27)
        left = (math.sin(a0 - math.pi / 5) * 0.11, math.cos(a0 - math.pi / 5) * 0.11)
        right = (math.sin(a0 + math.pi / 5) * 0.11, math.cos(a0 + math.pi / 5) * 0.11)
        m.quad_slab([(0.0, 0.058, 0.0), (left[0], 0.058, -left[1]), (tip[0], 0.058, -tip[1]), (right[0], 0.058, -right[1])], 0.01, "1fa0cc" if shines else "a9dbe8", GLOW if shines else 0)
    for k in range(4):
        a = 1.7 * k + 0.4
        m.ball((math.cos(a) * 0.5, 0.0, math.sin(a) * 0.5), 0.15, MOSS[k % 2], (1.3, 0.45, 1.3), 7, lumpy=0.15)
    return [rock_kit.finish(m, deep=0.45)]


def water_lantern() -> list:
    """Lily pads with a small floating light."""
    m = Model("WaterLantern", seed=10)
    for x, z, r in ((0.0, 0.0, 0.42), (0.62, 0.2, 0.3), (0.2, -0.56, 0.26)):
        m.cylinder((x, 0.03, z), r, 0.03, "2f7a5c", top=r * 0.96, sides=14)
    for ring, (count, out, tall, colour) in enumerate(((8, 0.26, 0.12, "ff9ad8"), (6, 0.16, 0.2, "ffc2e6"))):
        for k in range(count):
            a = 2 * math.pi * k / count + ring * 0.3
            m.quad_slab([(0.0, 0.07, 0.0), (math.cos(a - 0.3) * out * 0.7, 0.07 + tall * 0.6, math.sin(a - 0.3) * out * 0.7),
                         (math.cos(a) * out, 0.07 + tall, math.sin(a) * out), (math.cos(a + 0.3) * out * 0.7, 0.07 + tall * 0.6, math.sin(a + 0.3) * out * 0.7)], 0.015, colour)
    m.ball((0.0, 0.17, 0.0), 0.1, "ffd98a", detail=8, slot=GLOW)
    return [m.finish()]


def fireflies() -> list:
    m = Model("Fireflies", seed=13)
    rng = random.Random(13)
    for k in range(26):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0.8, 4.4)
        m.ball((math.cos(a) * r, rng.uniform(0.7, 2.5), math.sin(a) * r), rng.uniform(0.028, 0.05), "fff07a" if k % 4 else "b8ffd0", detail=4, slot=GLOW, smooth=False)
    return [m.finish()]


def moon_flowers() -> list:
    """A low drift of small night flowers, for the grass."""
    m = Model("MoonFlowers", seed=14)
    rng = random.Random(14)
    for k in range(8):
        a, r = 2.4 * k, 0.16 + 0.11 * k
        x, z = math.cos(a) * r, math.sin(a) * r
        tall = rng.uniform(0.2, 0.38)
        m.rod((x, 0.0, z), (x, tall, z), 0.012, STEM, 3)
        for j in range(5):
            b = 2 * math.pi * j / 5
            m.quad_slab([(x, tall, z), (x + math.cos(b - 0.5) * 0.06, tall + 0.02, z + math.sin(b - 0.5) * 0.06), (x + math.cos(b) * 0.11, tall + 0.01, z + math.sin(b) * 0.11),
                         (x + math.cos(b + 0.5) * 0.06, tall + 0.02, z + math.sin(b + 0.5) * 0.06)], 0.008, ["d9c8ff", "bfe9ff", "ffd6ef"][k % 3])
        m.ball((x, tall + 0.03, z), 0.028, "fff2b0", detail=5, slot=GLOW)
    for k in range(5):
        m.leaf_fan((rng.uniform(-0.8, 0.8), 0.0, rng.uniform(-0.8, 0.8)), 5, 0.26, 0.06, STEM, droop=0.4, seed=k + 20, rise=1.1)
    return [m.finish()]


def old_stone() -> list:
    """A standing stone from the gate's builders, a crest's star cut in its face."""
    m = Model("OldStone", seed=15)

    def body() -> None:
        # Its body in three worn drums that do not quite sit true, and the capstone.
        for k, (y, tall, wide, deep, slip) in enumerate(((0.22, 0.6, 0.86, 0.56, 0.0), (0.82, 0.62, 0.8, 0.5, 0.025), (1.38, 0.52, 0.77, 0.48, -0.015))):
            m.box((slip, y, slip * 0.6), (wide, tall, deep), ("9aa0ba", "a6acc4", "8c92ac")[k], 0.07)
        m.box((0.0, 1.76, 0.0), (0.94, 0.24, 0.62), "aeb4cc", 0.06)
    m.tilted(5.0, (0.0, 0.0, 0.0), body, "z")
    rock_kit.lay(m, 0, None, 15, 2.6, across=STONE_ACROSS, aspect=2.0)
    for k in range(5):
        a = 2 * math.pi * k / 5
        r1, r2 = 0.26, 0.11
        pts = [(0.0, 1.15), (math.sin(a - math.pi / 5) * r2, 1.15 + math.cos(a - math.pi / 5) * r2), (math.sin(a) * r1, 1.15 + math.cos(a) * r1),
               (math.sin(a + math.pi / 5) * r2, 1.15 + math.cos(a + math.pi / 5) * r2)]
        m.plate(pts, 0.2, 0.275, CYAN, GLOW)
    green = len(m.parts)
    for k in range(6):
        a = 1.1 * k
        m.ball((math.cos(a) * 0.46, 0.0, math.sin(a) * 0.34), 0.24, MOSS[k % 2], (1.2, 0.6, 1.1), 8, lumpy=0.18)
    m.ball((0.1, 1.9, 0.0), 0.26, MOSS[1], (1.5, 0.35, 1.1), 8, lumpy=0.18)
    rock_kit.lay(m, green, None, 16, 1.6, across=(0.5, 1.0), aspect=2.0)      # the moss is painted too: the crowns' small leaves
    return [rock_kit.finish(m, deep=0.45)]


MODELS = {"lantern-tree": (lantern_tree, 16000), "lantern-flower": (lantern_flower, 2600), "moon-cap": (moon_cap, 1700), "rose-cap": (rose_cap, 1500),
          "night-tree": (night_tree, 3200), "thicket": (thicket, 2600), "bush": (bush, 1400), "step-stone": (step_stone, 400), "star-stone": (lambda: step_stone(True), 400), "water-lantern": (water_lantern, 500),
          "fireflies": (fireflies, 700), "moon-flowers": (moon_flowers, 1600), "old-stone": (old_stone, 800)}


def main() -> None:
    a = args()
    wanted = [n for n in a.only.split(",") if n] or list(MODELS)
    for name in wanted:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build, budget = MODELS[name]
        obs = build()
        total = sum(tris(ob) for ob in obs)
        if total > budget:
            raise SystemExit("%s: %d triangles, over its %d" % (name, total, budget))
        export(obs, os.path.join(a.out, name + ".glb"), os.path.join(a.blend_dir, name + ".blend"))


main()
