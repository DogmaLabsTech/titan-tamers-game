"""Builds Hearthfield's own small props in headless Blender and exports
each as a GLB: the downtown lamps, the market, the depot strip's carts and churns, the porch garden's
mailbox and little library, the Greenhouse gardens, and the wild area's bluebird boxes, canoe and
fossil-dig tables.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_hearth_props.py -- \
      --out assets/story/props --wild-out assets/story/wild --blend-dir <scratch folder>

The same make as build_props.py (whose helpers this imports): props stand on z = 0 with their origin at
the middle of their footprint, the front faces -Y (south, towards the camera, in Godot), one mesh with
one vertex-coloured material, soft edges, lighter on top. Their blocking boxes are TownLayout.PROP_BLOCKS
and WildLayout.PROP_BLOCKS: keep the parts below head height (1.6 m) inside them. Warm glass (the lamp
globes, the string bulbs) is painted flat in build_props.LAMP_GLASS, so it glows at night (PropRows.GLOWS).
"""

import argparse
import math
import os
import random
import sys

import bmesh
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_props as bp  # noqa: E402  (Blender runs this file as a script; its folder is added by hand)
from build_props import Part, ball, block, join, shade, slab, star, tube  # noqa: E402


def lin(hex_colour: str) -> tuple:
    """A sRGB hex colour as the linear RGB the vertex colours take."""
    out = []
    for i in (0, 2, 4):
        c = int(hex_colour.lstrip("#")[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


# The palette.
BRICK = lin("a5442e")
BRICK_DARK = lin("7e3222")
LIMESTONE = lin("e8dcc4")
GREEN = lin("2f6b4f")
GREEN_DARK = lin("214c38")
BUTTER = lin("f2c85b")
WHITE = lin("f7f3ea")
RED = lin("c8322b")
VERDIGRIS = lin("5fa39a")
GRAVEL = lin("c9ae84")
BLOSSOM_PINK = lin("d9579b")
BLOSSOM_WHITE = lin("fff4f6")
CREEK = lin("3e8fa8")
NAVY = lin("24458f")
GOLD = lin("f0c030")
WOOD = bp.WOOD
WOOD_LIGHT = bp.WOOD_LIGHT
WOOD_GREY = lin("8a7d6b")
IRON = bp.IRON
STEEL = lin("8e959c")
SOIL = bp.SOIL
LEAF = bp.LEAF
LEAF_LIGHT = bp.LEAF_LIGHT
STRAW = lin("e3c47a")
DENIM = lin("4a6fa5")
APPLE = lin("c0262b")
APPLE_GREEN = lin("8fb43a")
PUMPKIN = lin("e07b24")
JAR = lin("e9a43c")
CANVAS = lin("f1ece0")
BRONZE = lin("8c6a3e")
BONE = lin("efe6d2")
TARP = lin("3a6fb0")
GLASS = bp.LAMP_GLASS
PAPER = [lin("ffd34d"), lin("6ec6ff"), lin("ff8fb1"), lin("9be37a"), lin("ffffff")]


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--wild-out", required=True)
    p.add_argument("--blend-dir", required=True)
    p.add_argument("--only", default="")
    return p.parse_args(argv)


def flat_glass(size: tuple, centre: tuple) -> Part:
    glass = block(size, centre, GLASS, 0.0)
    glass.flat_paint = True
    return glass


def globe(r: float, centre: tuple) -> Part:
    g = ball(r, centre, GLASS, detail=1)
    g.flat_paint = True
    return g


def pyramid(r: float, height: float, foot: tuple, color: tuple, sides: int = 4, turn: float = math.pi / 4.0) -> Part:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=0.0, depth=height)
    bp._transform(bm, Matrix.Translation((foot[0], foot[1], foot[2] + height / 2.0)) @ Matrix.Rotation(turn, 4, "Z"))
    part = Part(bm, color, smooth=False)
    part.flat = True
    return part


def striped_awning(width: float, depth: float, high: float, low: float, colour: tuple, y_back: float) -> list:
    """A sloped canvas awning in stripes of `colour` and white, from `high` at its back (y_back) down
    to `low` at its front, with a scalloped valance."""
    parts = []
    stripes = 6
    rise = high - low
    tilt = math.atan2(rise, depth)
    along = math.hypot(rise, depth)
    for i in range(stripes):
        x = -width / 2.0 + width * (i + 0.5) / stripes
        c = colour if i % 2 == 0 else WHITE
        parts.append(block((width / stripes + 0.004, along, 0.03), (x, y_back - depth / 2.0, (high + low) / 2.0), c, 0.004,
                           Matrix.Rotation(-tilt, 3, "X")))
        parts.append(block((width / stripes - 0.02, 0.02, 0.14), (x, y_back - depth - 0.01, low - 0.07), c, 0.006))
    return parts


# ---------------------------------------------------------------- downtown


def lamp_downtown(name: str, banner: bool = False) -> list:
    """Main Street's lamp: a fluted green iron post on a round foot, a cross arm with two white-warm
    globes, a hanging basket of flowers, and (on Main Street) a blue-and-gold banner. 3.4 m tall."""
    rng = random.Random(11)
    parts = [
        tube(0.2, 0.17, 0.14, (0.0, 0.0, 0.0), GREEN_DARK, sides=10),
        tube(0.13, 0.1, 0.3, (0.0, 0.0, 0.14), GREEN, sides=10),
        tube(0.07, 0.055, 2.5, (0.0, 0.0, 0.44), GREEN, sides=8),
        tube(0.085, 0.085, 0.06, (0.0, 0.0, 1.1), GREEN_DARK, sides=8),
        tube(0.08, 0.08, 0.06, (0.0, 0.0, 2.9), GREEN_DARK, sides=8),
        block((0.95, 0.06, 0.06), (0.0, 0.0, 2.98), GREEN_DARK, 0.01),
    ]
    for x in (-0.42, 0.42):
        parts.append(tube(0.05, 0.07, 0.08, (x, 0.0, 3.01), GREEN_DARK, sides=8))
        parts.append(globe(0.16, (x, 0.0, 3.22)))
        parts.append(ball(0.03, (x, 0.0, 3.4), GREEN_DARK, detail=0))
    parts.append(ball(0.05, (0.0, 0.0, 3.05), GREEN_DARK, detail=0))
    # The hanging basket off a short arm to the east.
    parts.append(block((0.38, 0.04, 0.04), (0.2, 0.0, 2.55), GREEN_DARK, 0.0))
    parts.append(tube(0.12, 0.16, 0.14, (0.36, 0.0, 2.2), WOOD, sides=8))
    for i in range(7):
        a = i * 2.0 * math.pi / 7.0
        parts.append(ball(0.07, (0.36 + 0.12 * math.cos(a), 0.12 * math.sin(a), 2.36 + 0.02 * (i % 2)),
                          shade(rng, bp.PETALS[i % len(bp.PETALS)] if i % 2 else LEAF_LIGHT, 0.05), detail=0))
    for x in (0.26, 0.46):
        parts.append(block((0.012, 0.012, 0.36), (x, 0.0, 2.39), IRON, 0.0))
    if banner:
        # Two short arms and the banner between them, to the west, facing the street; all of it above
        # the tamer's head (1.75 m), so the lamp's blocking box stays the post's.
        for z in (2.72, 1.8):
            parts.append(block((0.5, 0.03, 0.03), (-0.25, 0.0, z), GREEN_DARK, 0.0))
        parts.append(block((0.42, 0.015, 0.86), (-0.28, 0.0, 2.27), NAVY, 0.004))
        parts.append(block((0.42, 0.02, 0.1), (-0.28, 0.0, 1.88), GOLD, 0.004))
        parts.append(slab([(-0.1, 0.0), (0.1, 0.0), (0.1, 0.12), (0.0, 0.22), (-0.1, 0.12)], 0.012, GOLD, 0.0,
                          Matrix.Translation((-0.28, -0.012, 2.28))))
    return parts


def lamp_banner(name: str) -> list:
    return lamp_downtown(name, True)


def bench_green(name: str, carved: bool = False) -> list:
    """A park bench in market-green iron with warm slats, 1.6 m (the town's, recoloured; the platform's
    has a deep back board for its carved name)."""
    rng = random.Random(12)
    parts = []
    for x in (-0.7, 0.7):
        parts.append(block((0.07, 0.07, 0.44), (x, -0.16, 0.22), GREEN_DARK, 0.0))
        parts.append(block((0.07, 0.07, 0.86), (x, 0.17, 0.43), GREEN_DARK, 0.0))
        parts.append(block((0.056, 0.4, 0.05), (x, 0.0, 0.405), GREEN, 0.0))
        parts.append(block((0.09, 0.42, 0.05), (x, 0.0, 0.66), GREEN, 0.0))
        parts.append(block((0.06, 0.06, 0.22), (x, -0.17, 0.55), GREEN_DARK, 0.0))
    for y in (-0.14, 0.0, 0.14):
        parts.append(block((1.6, 0.12, 0.05), (0.0, y, 0.455), shade(rng, WOOD_LIGHT), 0.015))
    if carved:
        parts.append(block((1.6, 0.06, 0.3), (0.0, 0.205, 0.7), shade(rng, WOOD_LIGHT), 0.015))
        # The carved letters: a darker groove band.
        parts.append(block((1.1, 0.01, 0.08), (0.0, 0.172, 0.7), WOOD, 0.0))
    else:
        for z in (0.6, 0.76):
            parts.append(block((1.6, 0.05, 0.12), (0.0, 0.205, z), shade(rng, WOOD_LIGHT), 0.015))
    return parts


def bench_park(name: str) -> list:
    return bench_green(name)


def platform_bench(name: str) -> list:
    return bench_green(name, True)


def bike_rack(name: str) -> list:
    """A green hoop rack (three hoops on a rail) with one red bike leaning in it. 1.6 m long."""
    parts = [block((1.6, 0.06, 0.04), (0.0, 0.0, 0.02), GREEN_DARK, 0.0)]
    for x in (-0.6, 0.0, 0.6):
        for side in (-1.0, 1.0):
            parts.append(block((0.04, 0.04, 0.72), (x + side * 0.2, 0.0, 0.36), GREEN, 0.0))
        parts.append(tube(0.02, 0.02, 0.44, (x - 0.22, 0.0, 0.72), GREEN, sides=6, axis=Matrix.Rotation(math.pi / 2, 3, "Y")))
    # The bike: two wheels (flat rings of blocks), a frame and bars, across the middle hoop.
    for wx in (-0.5, 0.5):
        for k in range(10):
            a = k * 2.0 * math.pi / 10.0
            parts.append(block((0.2, 0.03, 0.04), (wx + 0.31 * math.cos(a), -0.12, 0.33 + 0.31 * math.sin(a)), IRON, 0.0,
                               Matrix.Rotation(-a - math.pi / 2, 3, "Y")))
    parts.append(block((0.9, 0.04, 0.05), (0.0, -0.12, 0.62), RED, 0.0))
    parts.append(block((0.6, 0.04, 0.05), (-0.18, -0.12, 0.48), RED, 0.0, Matrix.Rotation(0.6, 3, "Y")))
    parts.append(block((0.05, 0.04, 0.4), (0.42, -0.12, 0.6), RED, 0.0))
    parts.append(block((0.04, 0.4, 0.04), (0.44, -0.12, 0.82), IRON, 0.0))
    parts.append(block((0.22, 0.1, 0.05), (-0.3, -0.12, 0.78), IRON, 0.02))
    return parts


def news_box(name: str) -> list:
    """A blue newspaper box on short legs with a window and a coin slot. 1 m tall."""
    parts = [block((0.48, 0.42, 0.62), (0.0, 0.0, 0.62), NAVY, 0.02)]
    for x in (-0.18, 0.18):
        for y in (-0.15, 0.15):
            parts.append(block((0.04, 0.04, 0.32), (x, y, 0.16), IRON, 0.0))
    parts.append(block((0.38, 0.02, 0.22), (0.0, -0.215, 0.72), lin("dfe8ee"), 0.0))
    parts.append(block((0.4, 0.02, 0.06), (0.0, -0.215, 0.88), GOLD, 0.0))
    parts.append(block((0.5, 0.44, 0.04), (0.0, 0.0, 0.95), NAVY, 0.01))
    return parts


def hydrant(name: str) -> list:
    """A yellow fire hydrant with a dome, two side nozzles and a chain. 0.75 m."""
    yellow = lin("f2c230")
    return [
        tube(0.17, 0.17, 0.06, (0.0, 0.0, 0.0), yellow, sides=10),
        tube(0.12, 0.11, 0.5, (0.0, 0.0, 0.06), yellow, sides=10),
        tube(0.15, 0.15, 0.05, (0.0, 0.0, 0.54), yellow, sides=10),
        ball(0.12, (0.0, 0.0, 0.6), yellow, squash=0.8, detail=1),
        tube(0.03, 0.02, 0.06, (0.0, 0.0, 0.69), yellow, sides=6),
        tube(0.05, 0.05, 0.12, (0.1, 0.0, 0.38), RED, sides=6, axis=Matrix.Rotation(math.pi / 2, 3, "Y")),
        tube(0.05, 0.05, 0.12, (-0.1, 0.0, 0.38), RED, sides=6, axis=Matrix.Rotation(-math.pi / 2, 3, "Y")),
        tube(0.065, 0.065, 0.1, (0.0, -0.1, 0.3), yellow, sides=8, axis=Matrix.Rotation(math.pi / 2, 3, "X")),
    ]


def trash_bin(name: str) -> list:
    """A green slatted bin with a domed lid. 1 m tall."""
    rng = random.Random(13)
    parts = [tube(0.26, 0.26, 0.06, (0.0, 0.0, 0.0), GREEN_DARK, sides=10)]
    for k in range(10):
        a = k * 2.0 * math.pi / 10.0
        parts.append(block((0.13, 0.03, 0.8), (0.24 * math.cos(a), 0.24 * math.sin(a), 0.46), shade(rng, GREEN, 0.06), 0.008,
                           Matrix.Rotation(a + math.pi / 2, 3, "Z")))
    parts.append(tube(0.24, 0.24, 0.72, (0.0, 0.0, 0.08), GREEN_DARK, sides=10))
    parts.append(ball(0.29, (0.0, 0.0, 0.86), GREEN_DARK, squash=0.4, detail=1))
    parts.append(ball(0.04, (0.0, 0.0, 0.98), GOLD, detail=0))
    return parts


def redbud(at: tuple, height: float, rng: random.Random, colour: tuple = BLOSSOM_PINK) -> list:
    """A small blossom tree: a forked dark trunk and a crown of pink blossom clumps."""
    x, y, z = at
    parts = [tube(0.07, 0.05, height * 0.5, (x, y, z), lin("4a3428"), sides=6)]
    for k in range(3):
        a = k * 2.0 * math.pi / 3.0 + 0.4
        parts.append(tube(0.04, 0.025, height * 0.35, (x, y, z + height * 0.45), lin("4a3428"), sides=5,
                          axis=Matrix.Rotation(0.55, 3, "Y") @ Matrix.Rotation(a, 3, "Z")))
    for k in range(9):
        a = k * 2.0 * math.pi / 9.0
        r = 0.45 + 0.25 * (k % 3) / 2.0
        c = shade(rng, colour if k % 4 else LEAF_LIGHT, 0.08)
        parts.append(ball(0.3 + 0.06 * (k % 2), (x + r * math.cos(a), y + r * math.sin(a), z + height * (0.78 + 0.08 * (k % 3))),
                          c, squash=0.75, detail=1))
    parts.append(ball(0.42, (x, y, z + height * 0.95), shade(rng, colour, 0.05), squash=0.7, detail=1))
    return parts


def brick_course(width: float, depth: float, height: float, centre_z: float, rng: random.Random) -> list:
    """A low brick box wall: courses of bricks round a rectangle, with a limestone cap."""
    parts = []
    rows = max(1, int(height / 0.11))
    for r in range(rows):
        z = 0.055 + r * 0.11
        off = 0.12 if r % 2 else 0.0
        for side in (-1.0, 1.0):
            n = int(width / 0.24)
            for i in range(n):
                bx = -width / 2.0 + 0.12 + i * 0.24 + off
                if bx > width / 2.0 - 0.06:
                    continue
                parts.append(block((0.22, 0.1, 0.09), (bx, side * (depth / 2.0 - 0.05), z), shade(rng, BRICK, 0.12), 0.01))
            m = int((depth - 0.2) / 0.24)
            for i in range(m):
                bz = -depth / 2.0 + 0.22 + i * 0.24 + off
                if bz > depth / 2.0 - 0.15:
                    continue
                parts.append(block((0.1, 0.22, 0.09), (side * (width / 2.0 - 0.05), bz, z), shade(rng, BRICK, 0.12), 0.01))
    parts.append(block((width - 0.06, depth - 0.06, height - 0.04), (0.0, 0.0, (height - 0.04) / 2.0), BRICK_DARK, 0.0))
    for side in (-1.0, 1.0):
        parts.append(block((width + 0.06, 0.14, 0.06), (0.0, side * (depth / 2.0 - 0.04), height + 0.03), LIMESTONE, 0.01))
        parts.append(block((0.14, depth - 0.2, 0.06), (side * (width / 2.0 - 0.04), 0.0, height + 0.03), LIMESTONE, 0.01))
    return parts


def brick_planter(name: str) -> list:
    """A square brick planter 1.3 m across with a limestone cap, soil, daffodils and a redbud tree."""
    rng = random.Random(14)
    parts = [block((1.3, 1.3, 0.48), (0.0, 0.0, 0.24), BRICK, 0.02)]
    for side in (-1.0, 1.0):
        parts.append(block((1.4, 0.14, 0.06), (0.0, side * 0.63, 0.51), LIMESTONE, 0.01))
        parts.append(block((0.14, 1.12, 0.06), (side * 0.63, 0.0, 0.51), LIMESTONE, 0.01))
    # Brick courses drawn as darker grooves on the front and sides.
    for z in (0.12, 0.24, 0.36):
        parts.append(block((1.31, 1.31, 0.012), (0.0, 0.0, z), BRICK_DARK, 0.0))
    parts.append(block((1.12, 1.12, 0.06), (0.0, 0.0, 0.5), SOIL, 0.01))
    for k in range(6):
        a = k * math.pi / 3.0 + 0.3
        parts.append(star((0.4 * math.cos(a), 0.4 * math.sin(a), 0.53), 0.09, 0.04, 6, lin("ffd23f"), k * 0.2, 0.03))
    parts += redbud((0.0, 0.0, 0.5), 2.4, rng)
    return parts


def planter_wall(name: str) -> list:
    """A 2 m piece of low brick planter wall (0.55 m) with a limestone cap and hydrangeas on top; the
    pieces line up end to end (they replace the shop's fence rows)."""
    rng = random.Random(15)
    parts = [block((1.98, 0.5, 0.5), (0.0, 0.0, 0.25), BRICK, 0.015)]
    for z in (0.11, 0.22, 0.33):
        parts.append(block((1.99, 0.51, 0.012), (0.0, 0.0, z), BRICK_DARK, 0.0))
    parts.append(block((2.0, 0.58, 0.05), (0.0, 0.0, 0.525), LIMESTONE, 0.01))
    for k in range(5):
        x = -0.8 + 0.4 * k
        c = lin("7d9be0") if k % 2 == 0 else lin("e08ac0")
        parts.append(ball(0.17, (x, 0.0, 0.66), shade(rng, LEAF, 0.08), squash=0.7, detail=1))
        parts.append(ball(0.12, (x + 0.03, -0.04, 0.76), shade(rng, c, 0.08), squash=0.8, detail=1))
    return parts


def chalkboard(name: str) -> list:
    """An A-frame chalkboard easel ("Fresh today!", the words are a Label3D). 1 m tall."""
    tilt = 0.2
    parts = []
    for side in (-1.0, 1.0):
        rot = Matrix.Rotation(side * tilt, 3, "X")
        y = side * 0.1
        parts.append(block((0.56, 0.035, 0.92), (0.0, y, 0.46), WOOD_LIGHT, 0.012, rot))
        parts.append(block((0.48, 0.04, 0.72), (0.0, y - side * 0.008, 0.5), lin("2a3230"), 0.0, rot))
    parts.append(block((0.3, 0.02, 0.03), (0.0, -0.13, 0.62), WHITE, 0.0, Matrix.Rotation(-tilt, 3, "X")))
    parts.append(block((0.22, 0.02, 0.03), (0.0, -0.11, 0.5), WHITE, 0.0, Matrix.Rotation(-tilt, 3, "X")))
    return parts


def easel_board(name: str) -> list:
    return chalkboard(name)


# ---------------------------------------------------------------- market


def market_stall(name: str, awning: tuple, goods: str) -> list:
    """A wooden market stall 2.4 m wide: four posts, a counter with crates of goods, a striped awning
    sloping to the front (its name board is HearthScenery.BOARDS')."""
    rng = random.Random(16)
    parts = []
    for x in (-1.1, 1.1):
        for y in (-0.6, 0.6):
            parts.append(block((0.09, 0.09, 2.2 if y > 0 else 1.95), (x, y, 1.1 if y > 0 else 0.975), WOOD, 0.0))
    parts.append(block((2.3, 0.9, 0.06), (0.0, -0.15, 0.85), shade(rng, WOOD_LIGHT), 0.015))
    for z in (0.25, 0.5):
        parts.append(block((2.3, 0.04, 0.2), (0.0, -0.58, z), shade(rng, WOOD_LIGHT), 0.01))
    parts.append(block((2.3, 0.04, 0.6), (0.0, 0.6, 0.55), shade(rng, WOOD_LIGHT, 0.04), 0.01))
    parts += striped_awning(2.6, 1.6, 2.25, 1.85, awning, 0.75)
    for i in range(4):
        x = -0.85 + i * 0.57
        parts.append(block((0.48, 0.36, 0.14), (x, -0.25, 0.95), shade(rng, WOOD_LIGHT, 0.1), 0.0))
        for k in range(4):
            gx = x - 0.15 + 0.1 * k
            if goods == "apples":
                c = APPLE if (i + k) % 3 else APPLE_GREEN
                parts.append(ball(0.05, (gx, -0.25 + 0.06 * ((k % 2) * 2 - 1), 1.05), shade(rng, c, 0.08), detail=0))
            else:
                c = bp.PETALS[(i * 2 + k) % len(bp.PETALS)]
                parts.append(tube(0.01, 0.01, 0.25, (gx, -0.25, 1.0), bp.STEM, sides=4))
                parts.append(ball(0.06, (gx, -0.25, 1.27), shade(rng, c, 0.06), squash=0.7, detail=0))
    if goods == "apples":
        for k in range(4):
            parts.append(tube(0.05, 0.05, 0.12, (-0.9 + 0.25 * k, 0.25, 0.88), JAR, sides=6))
            parts.append(tube(0.052, 0.052, 0.03, (-0.9 + 0.25 * k, 0.25, 1.0), WHITE, sides=6))
    else:
        for k in range(3):
            parts.append(tube(0.12, 0.09, 0.3, (-0.7 + 0.7 * k, 0.25, 0.88), lin("b5633a"), sides=8))
            parts.append(ball(0.17, (-0.7 + 0.7 * k, 0.25, 1.3), shade(rng, bp.PETALS[k + 1], 0.05), squash=0.8, detail=1))
    return parts


def stall_apples(name: str) -> list:
    return market_stall(name, GREEN, "apples")


def stall_flowers(name: str) -> list:
    return market_stall(name, BUTTER, "flowers")


def apple_crates(name: str) -> list:
    """Three slatted crates of apples, two below and one on top. 0.9 x 0.7 m."""
    rng = random.Random(17)
    parts = []
    for x, z in ((-0.22, 0.0), (0.22, 0.0), (0.0, 0.3)):
        for side in (-1.0, 1.0):
            for k in range(2):
                parts.append(block((0.42, 0.03, 0.1), (x, side * 0.2, z + 0.07 + 0.13 * k), shade(rng, WOOD_LIGHT, 0.1), 0.0))
                parts.append(block((0.03, 0.38, 0.1), (x + side * 0.2, 0.0, z + 0.07 + 0.13 * k), shade(rng, WOOD_LIGHT, 0.1), 0.0))
        parts.append(block((0.38, 0.38, 0.03), (x, 0.0, z + 0.02), WOOD, 0.0))
        for k in range(4):
            parts.append(ball(0.07, (x - 0.09 + 0.18 * (k % 2), -0.09 + 0.18 * (k // 2), z + 0.25), shade(rng, APPLE if k % 3 else APPLE_GREEN, 0.08), detail=0))
    return parts


def pumpkins(name: str) -> list:
    """Pumpkins of three sizes and two wicker baskets of gourds. 1 x 0.8 m."""
    rng = random.Random(18)
    parts = []
    for x, y, r in ((-0.3, 0.1, 0.22), (0.1, 0.2, 0.17), (0.32, -0.15, 0.13), (-0.05, -0.2, 0.12)):
        parts.append(ball(r, (x, y, r * 0.8), shade(rng, PUMPKIN, 0.08), squash=0.75, detail=1))
        parts.append(tube(0.02, 0.015, 0.07, (x, y, r * 1.5), lin("4f6b2a"), sides=5))
    for x in (-0.38, 0.38):
        parts.append(tube(0.14, 0.17, 0.18, (x, 0.28 if x > 0 else -0.25, 0.0), STRAW, sides=8))
        parts.append(ball(0.07, (x, 0.28 if x > 0 else -0.25, 0.2), shade(rng, lin("e6c84a"), 0.1), detail=0))
    return parts


def hay_bale(name: str) -> list:
    """A rectangular hay bale with two twine bands and a little price sign on a stick."""
    rng = random.Random(19)
    parts = [block((1.1, 0.6, 0.5), (0.0, 0.0, 0.25), STRAW, 0.06)]
    for x in (-0.3, 0.3):
        parts.append(block((0.03, 0.62, 0.52), (x, 0.0, 0.25), lin("b4954e"), 0.01))
    for k in range(6):
        parts.append(block((0.2, 0.02, 0.02), (rng.uniform(-0.45, 0.45), rng.uniform(-0.25, 0.25), 0.505), lin("f0dc9a"), 0.0,
                           Matrix.Rotation(rng.uniform(0, 3), 3, "Z")))
    parts.append(block((0.025, 0.025, 0.5), (0.35, 0.0, 0.7), WOOD, 0.0))
    parts.append(block((0.3, 0.03, 0.2), (0.35, -0.02, 0.92), WHITE, 0.008))
    parts.append(pumpkin_small((-0.25, -0.05, 0.5), rng))
    return parts


def pumpkin_small(at: tuple, rng: random.Random) -> Part:
    return ball(0.12, (at[0], at[1], at[2] + 0.09), shade(rng, PUMPKIN, 0.06), squash=0.75, detail=1)


def picnic_table(name: str) -> list:
    """A wooden picnic table with its two benches joined on A-legs, 1.8 m long, 1.5 m deep."""
    rng = random.Random(20)
    parts = []
    for y in (-0.12, 0.0, 0.12):
        parts.append(block((1.8, 0.11, 0.05), (0.0, y * 1.6, 0.74), shade(rng, WOOD_LIGHT), 0.012))
    for side in (-1.0, 1.0):
        for y in (0.05, -0.05):
            parts.append(block((1.8, 0.11, 0.04), (0.0, side * (0.58 + y), 0.44), shade(rng, WOOD_LIGHT), 0.012))
    for x in (-0.65, 0.65):
        parts.append(block((0.06, 1.4, 0.06), (x, 0.0, 0.38), WOOD, 0.01))
        for side in (-1.0, 1.0):
            parts.append(block((0.06, 0.06, 0.82), (x, side * 0.25, 0.37), WOOD, 0.01, Matrix.Rotation(side * -0.5, 3, "X")))
    return parts


def string_bulbs(name: str) -> list:
    """Not placed alone: a single warm bulb on a socket, for the string lights (StringLights)."""
    return [globe(0.05, (0.0, 0.0, -0.06)), tube(0.02, 0.02, 0.04, (0.0, 0.0, -0.02), IRON, sides=6)]


# ---------------------------------------------------------------- depot strip


def luggage_cart(name: str) -> list:
    """A long wooden baggage cart on four iron wheels with a handle, carrying two trunks."""
    rng = random.Random(21)
    parts = [block((1.6, 0.8, 0.06), (0.0, 0.0, 0.42), shade(rng, WOOD_LIGHT), 0.015)]
    for x in (-0.8, 0.8):
        parts.append(block((0.04, 0.8, 0.25), (x, 0.0, 0.55), WOOD, 0.01))
    for x in (-0.55, 0.55):
        for y in (-0.42, 0.42):
            parts.append(tube(0.18, 0.18, 0.05, (x, y, 0.2), IRON, sides=10, axis=Matrix.Rotation(math.pi / 2, 3, "X")))
    parts.append(block((0.5, 0.04, 0.04), (1.05, 0.0, 0.62), IRON, 0.0, Matrix.Rotation(-0.5, 3, "Y")))
    for x, w, h, c in ((-0.35, 0.65, 0.42, lin("7a3b28")), (0.38, 0.55, 0.32, lin("3f5a7a"))):
        parts.append(block((w, 0.45, h), (x, 0.0, 0.45 + h / 2.0), c, 0.03))
        parts.append(block((w + 0.02, 0.47, 0.04), (x, 0.0, 0.45 + h * 0.75), lin("b08d4a"), 0.0))
        parts.append(block((0.04, 0.47, h + 0.02), (x - w * 0.3, 0.0, 0.45 + h / 2.0), lin("b08d4a"), 0.0))
    return parts


def water_tank(name: str) -> list:
    """A wooden railroad water tank on four legs with iron hoops, a conical roof and a spout. 4.4 m."""
    rng = random.Random(22)
    parts = []
    for x in (-0.6, 0.6):
        for y in (-0.6, 0.6):
            parts.append(block((0.16, 0.16, 2.0), (x, y, 1.0), WOOD, 0.015))
    parts.append(block((1.4, 0.06, 0.06), (0.0, -0.6, 1.0), WOOD, 0.0, Matrix.Rotation(0.95, 3, "Y")))
    parts.append(block((1.5, 1.5, 0.1), (0.0, 0.0, 2.05), WOOD, 0.01))
    parts.append(tube(0.85, 0.82, 1.5, (0.0, 0.0, 2.1), shade(rng, lin("8a5a3a"), 0.04), sides=12))
    for z in (2.3, 2.8, 3.3):
        parts.append(tube(0.87, 0.87, 0.05, (0.0, 0.0, z), IRON, sides=12))
    roof = bmesh.new()
    bmesh.ops.create_cone(roof, cap_ends=True, segments=12, radius1=1.0, radius2=0.05, depth=0.7)
    bp._transform(roof, Matrix.Translation((0.0, 0.0, 3.95)))
    rp = Part(roof, lin("5c6670"), smooth=False)
    rp.flat = True
    parts.append(rp)
    parts.append(tube(0.08, 0.08, 0.9, (0.0, -0.8, 2.6), IRON, sides=6, axis=Matrix.Rotation(-1.1, 3, "X")))
    return parts


def milk_churns(name: str) -> list:
    """Three grey milk churns, one a little apart. 0.9 x 0.6 m."""
    parts = []
    for x, y in ((-0.28, 0.0), (0.05, 0.08), (0.34, -0.1)):
        parts.append(tube(0.15, 0.15, 0.45, (x, y, 0.0), STEEL, sides=10))
        parts.append(tube(0.15, 0.07, 0.14, (x, y, 0.45), STEEL, sides=10))
        parts.append(tube(0.08, 0.08, 0.08, (x, y, 0.59), lin("a9b0b6"), sides=10))
        parts.append(tube(0.16, 0.16, 0.03, (x, y, 0.2), lin("6f777e"), sides=10))
    return parts


def crossbuck(name: str) -> list:
    """A railroad crossing sign: a white post, the white-and-black X ("Rail Road", a Label3D), and two
    red lamps on a black bar that blink when the train sound plays. 3.2 m tall."""
    parts = [
        tube(0.12, 0.12, 0.12, (0.0, 0.0, 0.0), lin("8c8c88"), sides=8),
        tube(0.06, 0.06, 3.0, (0.0, 0.0, 0.1), WHITE, sides=8),
        ball(0.07, (0.0, 0.0, 3.12), WHITE, detail=0),
    ]
    for a in (0.62, -0.62):
        rot = Matrix.Rotation(a, 3, "Y")
        parts.append(block((1.3, 0.04, 0.22), (0.0, -0.08, 2.65), WHITE, 0.01, rot))
        parts.append(block((1.31, 0.03, 0.035), (0.0, -0.085, 2.65 + 0.085), IRON, 0.0, rot))
        parts.append(block((1.31, 0.03, 0.035), (0.0, -0.085, 2.65 - 0.085), IRON, 0.0, rot))
    parts.append(block((0.9, 0.06, 0.08), (0.0, -0.06, 1.95), IRON, 0.01))
    for x in (-0.36, 0.36):
        parts.append(tube(0.15, 0.15, 0.05, (x, -0.06, 1.95), IRON, sides=12, axis=Matrix.Rotation(math.pi / 2, 3, "X")))
        lens = tube(0.1, 0.1, 0.03, (x, -0.11, 1.95), lin("e8242a"), sides=12, axis=Matrix.Rotation(math.pi / 2, 3, "X"))
        lens.flat_paint = True
        parts.append(lens)
        parts.append(block((0.3, 0.12, 0.03), (x, -0.13, 2.1), IRON, 0.0, Matrix.Rotation(0.4, 3, "X")))
    parts.append(block((0.5, 0.03, 0.28), (0.0, -0.07, 1.45), WHITE, 0.008))
    return parts


def buffer_stop(name: str) -> list:
    """A buffer stop at a track's end: a red beam with two round buffers on a black steel frame."""
    parts = [block((1.8, 0.3, 0.35), (0.0, 0.0, 0.85), RED, 0.02)]
    for x in (-0.55, 0.55):
        parts.append(tube(0.12, 0.12, 0.25, (x, -0.15, 0.85), IRON, sides=10, axis=Matrix.Rotation(math.pi / 2, 3, "X")))
        parts.append(tube(0.16, 0.16, 0.04, (x, -0.4, 0.85), lin("d8d4c8"), sides=10, axis=Matrix.Rotation(math.pi / 2, 3, "X")))
        parts.append(block((0.1, 0.9, 0.1), (x, 0.3, 0.45), IRON, 0.0, Matrix.Rotation(-0.75, 3, "X")))
        parts.append(block((0.1, 0.1, 0.7), (x, 0.0, 0.35), IRON, 0.0))
    parts.append(block((1.8, 0.04, 0.06), (0.0, -0.152, 0.96), WHITE, 0.0))
    return parts


def handcar(name: str) -> list:
    """A rail handcar: a plank deck on four flanged wheels, a pump with a see-saw handle."""
    rng = random.Random(23)
    parts = [block((1.0, 1.5, 0.06), (0.0, 0.0, 0.42), shade(rng, WOOD_LIGHT), 0.015)]
    for x in (-0.36, 0.36):
        for y in (-0.5, 0.5):
            parts.append(tube(0.2, 0.2, 0.06, (x, y, 0.22), IRON, sides=12, axis=Matrix.Rotation(math.pi / 2, 3, "Y")))
    parts.append(block((0.3, 0.3, 0.5), (0.0, 0.0, 0.7), RED, 0.02))
    parts.append(block((0.06, 0.06, 0.6), (0.0, 0.0, 1.2), IRON, 0.0))
    parts.append(block((0.08, 1.4, 0.06), (0.0, 0.0, 1.5), IRON, 0.0, Matrix.Rotation(0.12, 3, "X")))
    for y in (-0.7, 0.7):
        parts.append(block((0.7, 0.05, 0.05), (0.0, y, 1.5 - y * 0.12), lin("b08d4a"), 0.0))
    return parts


def mile_post(name: str) -> list:
    """A trail mile post: a square butter-yellow post with a green cap band ("Mile 0", a Label3D). 1.2 m."""
    return [
        block((0.22, 0.22, 1.1), (0.0, 0.0, 0.55), BUTTER, 0.02),
        block((0.24, 0.24, 0.1), (0.0, 0.0, 1.0), GREEN, 0.015),
        pyramid(0.17, 0.12, (0.0, 0.0, 1.1), GREEN),
        block((0.18, 0.012, 0.3), (0.0, -0.112, 0.7), WHITE, 0.0),
    ]


def flower_barrel(name: str) -> list:
    """Half a whisky barrel of petunias and trailing ivy. 0.7 m across."""
    rng = random.Random(24)
    parts = [tube(0.33, 0.36, 0.5, (0.0, 0.0, 0.0), shade(rng, WOOD_LIGHT, 0.04), sides=12)]
    for z in (0.08, 0.4):
        parts.append(tube(0.355, 0.36, 0.04, (0.0, 0.0, z), IRON, sides=12))
    parts.append(tube(0.31, 0.31, 0.04, (0.0, 0.0, 0.47), SOIL, sides=12))
    for k in range(8):
        a = k * 2.0 * math.pi / 8.0
        r = 0.2 if k % 2 else 0.1
        c = bp.PETALS[k % len(bp.PETALS)] if k % 3 else LEAF_LIGHT
        parts.append(ball(0.11, (r * math.cos(a), r * math.sin(a), 0.6), shade(rng, c, 0.06), squash=0.7, detail=1))
    for k in range(3):
        a = k * 2.1 + 0.5
        parts.append(block((0.06, 0.04, 0.3), (0.34 * math.cos(a), 0.34 * math.sin(a), 0.38), LEAF, 0.01))
    return parts


# ---------------------------------------------------------------- Tree Street


def mailbox(name: str) -> list:
    """A green mailbox on a white post with its red flag up. 1.2 m."""
    return [
        block((0.1, 0.1, 1.0), (0.0, 0.0, 0.5), WHITE, 0.015),
        block((0.34, 0.12, 0.04), (0.0, 0.0, 0.98), WHITE, 0.01),
        block((0.24, 0.48, 0.2), (0.0, 0.0, 1.1), GREEN, 0.02),
        tube(0.12, 0.12, 0.48, (0.0, 0.24, 1.2), GREEN, sides=10, axis=Matrix.Rotation(math.pi / 2, 3, "X")),
        block((0.02, 0.04, 0.24), (0.13, 0.05, 1.3), RED, 0.0),
        block((0.02, 0.12, 0.07), (0.13, 0.1, 1.39), RED, 0.0),
    ]


def little_library(name: str) -> list:
    """A little free library: a small house-shaped box of books with a glass door on a post. 1.55 m."""
    rng = random.Random(25)
    parts = [block((0.1, 0.1, 1.0), (0.0, 0.0, 0.5), WOOD, 0.015)]
    parts.append(block((0.6, 0.42, 0.45), (0.0, 0.0, 1.22), RED, 0.015))
    parts.append(block((0.48, 0.02, 0.34), (0.0, -0.21, 1.22), lin("c9e6ee"), 0.0))
    for k in range(6):
        parts.append(block((0.06, 0.2, 0.18 + 0.04 * (k % 2)), (-0.18 + 0.07 * k, -0.08, 1.15), shade(rng, PAPER[k % 5], 0.1), 0.0))
    for side in (-1.0, 1.0):
        parts.append(block((0.46, 0.5, 0.03), (side * 0.18, 0.0, 1.55), lin("4a5560"), 0.01, Matrix.Rotation(side * 0.7, 3, "Y")))
    parts.append(ball(0.025, (0.2, -0.23, 1.22), GOLD, detail=0))
    return parts


def tire_swing(name: str) -> list:
    """A tyre hanging on a rope from the oak's branch (the branch stub is part of it). 2.8 m."""
    parts = []
    for k in range(10):
        a = k * 2.0 * math.pi / 10.0
        parts.append(block((0.2, 0.18, 0.12), (0.3 * math.cos(a), 0.0, 0.6 + 0.3 * math.sin(a)), lin("2b2b2b"), 0.03,
                           Matrix.Rotation(-a, 3, "Y")))
    parts.append(block((0.025, 0.025, 1.95), (0.0, 0.0, 1.88), bp.ROPE, 0.0))
    parts.append(tube(0.1, 0.07, 1.2, (-0.6, 0.0, 2.85), lin("6b5a4e"), sides=6, axis=Matrix.Rotation(math.pi / 2 - 0.15, 3, "Y")))
    return parts


def birdbath(name: str) -> list:
    """A stone birdbath: a fluted pillar under a wide shallow bowl of water, a little bird on its rim."""
    stone = lin("bdb8ac")
    return [
        tube(0.22, 0.2, 0.08, (0.0, 0.0, 0.0), stone, sides=10),
        tube(0.09, 0.07, 0.62, (0.0, 0.0, 0.08), stone, sides=8),
        tube(0.12, 0.33, 0.12, (0.0, 0.0, 0.7), stone, sides=12),
        tube(0.3, 0.3, 0.012, (0.0, 0.0, 0.81), CREEK, sides=12),
        ball(0.04, (0.28, 0.0, 0.86), lin("4f7fc8"), squash=0.9, detail=0),
        ball(0.025, (0.3, 0.0, 0.9), lin("4f7fc8"), detail=0),
    ]


def clothes_line(name: str) -> list:
    """Two T posts 3 m apart with a line between them and two sheets pegged on it. 1.9 m tall."""
    rng = random.Random(26)
    parts = []
    for x in (-1.5, 1.5):
        parts.append(block((0.07, 0.07, 1.9), (x, 0.0, 0.95), WOOD_GREY, 0.01))
        parts.append(block((0.07, 0.6, 0.06), (x, 0.0, 1.85), WOOD_GREY, 0.01))
    for y in (-0.25, 0.25):
        parts.append(block((3.0, 0.01, 0.01), (0.0, y, 1.84), WHITE, 0.0))
    for x, c, y in ((-0.7, WHITE, -0.25), (0.55, lin("9cc8ee"), 0.25)):
        parts.append(block((0.95, 0.02, 0.9), (x, y, 1.38), shade(rng, c, 0.03), 0.0))
        parts.append(block((0.95, 0.03, 0.08), (x, y, 1.08), shade(rng, c, 0.05), 0.0))
    return parts


def dog_house(name: str) -> list:
    """A red dog house with a white-trimmed arched door and a sleeping titan plush on a cushion."""
    parts = [block((0.9, 1.0, 0.7), (0.0, 0.0, 0.35), RED, 0.02)]
    for side in (-1.0, 1.0):
        parts.append(block((0.62, 1.1, 0.04), (side * 0.27, 0.0, 0.88), lin("4a5560"), 0.01, Matrix.Rotation(side * 0.75, 3, "Y")))
    parts.append(slab([(-0.45, 0.0), (0.45, 0.0), (0.0, 0.43)], 0.04, RED, 0.0, Matrix.Translation((0.0, -0.5, 0.7))))
    parts.append(block((0.42, 0.02, 0.48), (0.0, -0.505, 0.26), lin("2a2420"), 0.0))
    parts.append(block((0.5, 0.03, 0.05), (0.0, -0.51, 0.52), WHITE, 0.0))
    parts.append(block((0.5, 0.45, 0.08), (0.0, -0.72, 0.04), lin("8fb4d8"), 0.03))
    parts.append(ball(0.16, (0.0, -0.72, 0.18), lin("f2b872"), squash=0.7, detail=1))
    parts.append(ball(0.1, (0.12, -0.8, 0.24), lin("f2b872"), detail=1))
    for x in (0.07, 0.17):
        parts.append(ball(0.035, (x, -0.8, 0.34), lin("e08a5a"), detail=0))
    return parts


# ---------------------------------------------------------------- park, gardens, college


def drinking_fountain(name: str) -> list:
    """A green iron drinking fountain with a bowl and a step for little ones. 1 m."""
    return [
        block((0.5, 0.3, 0.12), (0.0, -0.12, 0.06), lin("bdb8ac"), 0.02),
        tube(0.12, 0.09, 0.8, (0.0, 0.05, 0.0), GREEN, sides=8),
        tube(0.12, 0.22, 0.12, (0.0, 0.05, 0.8), GREEN_DARK, sides=10),
        tube(0.19, 0.19, 0.01, (0.0, 0.05, 0.92), CREEK, sides=10),
        tube(0.015, 0.015, 0.06, (0.0, 0.05, 0.92), STEEL, sides=5),
    ]


def veg_bed(name: str) -> list:
    """A raised wooden veg bed, 2 x 0.9 m: rows of lettuces and a bean frame of canes along its back."""
    rng = random.Random(27)
    parts = []
    for y in (-0.42, 0.42):
        parts.append(block((2.0, 0.08, 0.32), (0.0, y, 0.16), shade(rng, WOOD_LIGHT), 0.012))
    for x in (-0.96, 0.96):
        parts.append(block((0.08, 0.76, 0.32), (x, 0.0, 0.16), shade(rng, WOOD_LIGHT), 0.012))
    parts.append(block((1.84, 0.76, 0.04), (0.0, 0.0, 0.29), SOIL, 0.0))
    for k in range(6):
        x = -0.75 + 0.3 * k
        parts.append(star((x, -0.18, 0.31), 0.13, 0.06, 6, shade(rng, lin("8ec94a"), 0.08), k * 0.3, 0.07))
    for k in range(5):
        x = -0.8 + 0.4 * k
        for side in (-1.0, 1.0):
            parts.append(block((0.02, 0.02, 1.2), (x + side * 0.08, 0.22, 0.85), lin("c8b080"), 0.0, Matrix.Rotation(side * 0.08, 3, "Y")))
        parts.append(ball(0.12, (x, 0.22, 0.85), shade(rng, LEAF, 0.08), squash=1.6, detail=1))
    parts.append(block((1.7, 0.02, 0.02), (0.0, 0.22, 1.42), lin("c8b080"), 0.0))
    return parts


def rose_arch(name: str) -> list:
    """A white trellis arch with climbing roses over the gym's door path; 2.5 m tall, 2.2 m wide (its
    posts stand outside the path; nothing of it blocks below head height over the path)."""
    rng = random.Random(28)
    parts = []
    for x in (-1.05, 1.05):
        for y in (-0.22, 0.22):
            parts.append(block((0.06, 0.06, 2.2), (x, y, 1.1), WHITE, 0.0))
        for z in (0.7, 1.4, 2.0):
            parts.append(block((0.04, 0.5, 0.03), (x, 0.0, z), WHITE, 0.0))
    for k in range(9):
        a = math.pi * k / 8.0
        x = -1.05 * math.cos(a)
        z = 2.2 + 0.35 * math.sin(a)
        for y in (-0.22, 0.22):
            parts.append(block((0.3, 0.05, 0.05), (x, y, z), WHITE, 0.0, Matrix.Rotation(math.cos(a) * 0.6, 3, "Y")))
    for k in range(11):
        a = math.pi * k / 10.0
        x = -1.05 * math.cos(a)
        z = 2.2 + 0.38 * math.sin(a)
        parts.append(ball(0.14, (x, rng.uniform(-0.2, 0.2), z), shade(rng, LEAF, 0.1), squash=0.8, detail=0))
        if k % 2 == 0:
            parts.append(ball(0.06, (x, -0.24, z - 0.05), shade(rng, lin("e64a6a"), 0.08), detail=0))
    for x in (-1.05, 1.05):
        for k in range(3):
            parts.append(ball(0.13, (x, rng.uniform(-0.15, 0.15), 0.5 + 0.6 * k), shade(rng, LEAF, 0.1), squash=1.3, detail=0))
            parts.append(ball(0.05, (x, -0.22, 0.6 + 0.6 * k), shade(rng, lin("e64a6a"), 0.08), detail=0))
    return parts


def wheelbarrow(name: str, soil: bool = False) -> list:
    """A green wheelbarrow, with two watering cans beside it (or full of soil in the wild dig)."""
    parts = [
        tube(0.18, 0.18, 0.07, (0.55, 0.0, 0.18), IRON, sides=10, axis=Matrix.Rotation(math.pi / 2, 3, "X")),
        block((0.8, 0.55, 0.3), (0.0, 0.0, 0.48), GREEN, 0.04),
        block((0.7, 0.45, 0.04), (0.0, 0.0, 0.62), SOIL if soil else GREEN_DARK, 0.0),
    ]
    for y in (-0.2, 0.2):
        parts.append(block((1.2, 0.04, 0.04), (-0.05, y, 0.38), WOOD, 0.0, Matrix.Rotation(0.15, 3, "Y")))
        parts.append(block((0.04, 0.04, 0.3), (-0.3, y, 0.15), IRON, 0.0))
    if not soil:
        for x, c in ((-0.35, lin("5aa0d8")), (0.1, lin("e0b030"))):
            parts.append(tube(0.12, 0.11, 0.25, (x, -0.55, 0.0), c, sides=10))
            parts.append(block((0.3, 0.03, 0.03), (x + 0.2, -0.55, 0.2), c, 0.0, Matrix.Rotation(-0.6, 3, "Y")))
            parts.append(block((0.2, 0.03, 0.03), (x, -0.55, 0.32), c, 0.0))
    else:
        parts.append(ball(0.25, (0.0, 0.0, 0.62), SOIL, squash=0.4, detail=1))
        parts.append(block((0.05, 0.05, 0.8), (-0.1, 0.1, 0.9), WOOD, 0.0, Matrix.Rotation(0.4, 3, "Y")))
    return parts


def wheelbarrow_cans(name: str) -> list:
    return wheelbarrow(name)


def wheelbarrow_soil(name: str) -> list:
    return wheelbarrow(name, True)


def sunflowers(name: str) -> list:
    """A row of five sunflowers along 1.75 m (two pieces make a 3.5 m row), 1.8 m tall."""
    rng = random.Random(29)
    parts = []
    for k in range(5):
        x = -0.7 + 0.35 * k
        h = 1.5 + 0.12 * ((k * 7) % 3)
        parts.append(tube(0.025, 0.018, h, (x, 0.0, 0.0), bp.STEM, sides=5))
        for z in (0.5, 0.95):
            parts.append(block((0.22, 0.12, 0.02), (x + 0.08, 0.0, z), LEAF_LIGHT, 0.0, Matrix.Rotation(0.4, 3, "Y")))
        head = Matrix.Translation((x, -0.05, h)) @ Matrix.Rotation(1.25, 4, "X")
        petals = star((0.0, 0.0, 0.0), 0.2, 0.11, 12, shade(rng, lin("ffcf2a"), 0.05), k * 0.1, 0.0)
        bp._transform(petals.bm, head)
        parts.append(petals)
        parts.append(tube(0.09, 0.09, 0.04, (x, -0.06, h), lin("5a3418"), sides=10, axis=Matrix.Rotation(1.25 + math.pi, 3, "X")))
    return parts


def scarecrow(name: str) -> list:
    """A kind scarecrow on a pole: a checked shirt, overalls, straw tufts, a smile and a straw hat."""
    parts = [
        block((0.07, 0.07, 1.9), (0.0, 0.05, 0.95), WOOD, 0.01),
        block((1.0, 0.06, 0.06), (0.0, 0.05, 1.42), WOOD, 0.01),
        block((0.42, 0.24, 0.42), (0.0, 0.0, 1.3), RED, 0.05),
        block((0.4, 0.25, 0.3), (0.0, 0.0, 1.0), DENIM, 0.05),
        block((0.9, 0.18, 0.16), (0.0, 0.0, 1.42), RED, 0.04),
        ball(0.17, (0.0, 0.0, 1.66), lin("e9d3a2"), detail=1),
        ball(0.025, (-0.06, -0.15, 1.7), IRON, detail=0),
        ball(0.025, (0.06, -0.15, 1.7), IRON, detail=0),
        block((0.1, 0.02, 0.02), (0.0, -0.16, 1.61), lin("8a3a2a"), 0.0),
        tube(0.32, 0.32, 0.03, (0.0, 0.0, 1.77), STRAW, sides=12),
        tube(0.16, 0.13, 0.16, (0.0, 0.0, 1.78), STRAW, sides=10),
        tube(0.165, 0.165, 0.04, (0.0, 0.0, 1.8), RED, sides=10),
    ]
    for x in (-0.48, 0.48):
        parts.append(block((0.08, 0.05, 0.14), (x, -0.02, 1.36), STRAW, 0.01))
    for x in (-0.1, 0.1):
        parts.append(block((0.12, 0.18, 0.4), (x, 0.0, 0.7), DENIM, 0.03))
    return parts


def notice_kiosk(name: str) -> list:
    """A round college notice kiosk with bright posters and a little green dome. 2.3 m tall."""
    rng = random.Random(30)
    parts = [
        tube(0.4, 0.4, 0.12, (0.0, 0.0, 0.0), lin("bdb8ac"), sides=12),
        tube(0.34, 0.34, 1.8, (0.0, 0.0, 0.12), GREEN_DARK, sides=12),
        tube(0.42, 0.42, 0.08, (0.0, 0.0, 1.92), GREEN, sides=12),
        ball(0.34, (0.0, 0.0, 2.0), VERDIGRIS, squash=0.6, detail=1),
        ball(0.05, (0.0, 0.0, 2.24), GOLD, detail=0),
    ]
    for k in range(9):
        a = k * 2.0 * math.pi / 9.0
        z = 0.6 + 0.45 * (k % 3)
        parts.append(block((0.26, 0.012, 0.34), (0.345 * math.cos(a), 0.345 * math.sin(a), z), shade(rng, PAPER[k % 5], 0.05), 0.0,
                           Matrix.Rotation(a + math.pi / 2, 3, "Z")))
    return parts


def reading_statue(name: str) -> list:
    """A bronze-look statue of a child sitting and reading a book, on a limestone plinth. 1.8 m."""
    return [
        block((0.85, 0.85, 0.9), (0.0, 0.0, 0.45), LIMESTONE, 0.03),
        block((0.95, 0.95, 0.08), (0.0, 0.0, 0.94), LIMESTONE, 0.02),
        block((0.5, 0.012, 0.2), (0.0, -0.426, 0.55), BRONZE, 0.0),
        block((0.38, 0.3, 0.16), (0.0, 0.05, 1.06), BRONZE, 0.04),
        block((0.32, 0.22, 0.38), (0.0, 0.08, 1.32), BRONZE, 0.05),
        ball(0.14, (0.0, 0.06, 1.62), BRONZE, detail=1),
        block((0.32, 0.18, 0.12), (0.0, -0.18, 1.1), BRONZE, 0.03),
        block((0.3, 0.12, 0.04), (0.0, -0.12, 1.32), lin("a88654"), 0.01, Matrix.Rotation(-0.6, 3, "X")),
        block((0.08, 0.2, 0.08), (-0.15, -0.06, 1.3), BRONZE, 0.02, Matrix.Rotation(0.5, 3, "X")),
        block((0.08, 0.2, 0.08), (0.15, -0.06, 1.3), BRONZE, 0.02, Matrix.Rotation(0.5, 3, "X")),
    ]


# ---------------------------------------------------------------- wild area


def bluebird_box(name: str) -> list:
    """A bluebird box on a post: a small wooden box with a round hole and a sloped roof. 1.5 m."""
    return [
        block((0.06, 0.06, 1.25), (0.0, 0.0, 0.62), WOOD_GREY, 0.0),
        block((0.18, 0.18, 0.26), (0.0, -0.02, 1.36), WOOD_LIGHT, 0.01),
        block((0.05, 0.01, 0.05), (0.0, -0.115, 1.42), lin("1c1410"), 0.0),
        block((0.26, 0.26, 0.03), (0.0, -0.02, 1.52), WOOD, 0.0, Matrix.Rotation(0.2, 3, "X")),
    ]


def canoe(name: str) -> list:
    """A red canoe pulled up on the shore, a paddle across it. 3.2 m long."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=1.0)
    bp._transform(bm, Matrix.Translation((0.0, 0.0, 0.2)) @ Matrix.Diagonal((1.6, 0.38, 0.28, 1.0)))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.32], context="VERTS")
    hull = Part(bm, RED, smooth=True)
    return [
        hull,
        block((3.0, 0.62, 0.02), (0.0, 0.0, 0.31), lin("3a2a22"), 0.0),
        block((0.08, 0.7, 0.03), (0.0, 0.0, 0.33), WOOD_LIGHT, 0.0),
        block((1.4, 0.05, 0.03), (0.3, 0.05, 0.36), WOOD_LIGHT, 0.0, Matrix.Rotation(0.3, 3, "Z")),
        block((0.12, 0.25, 0.03), (0.95, 0.25, 0.36), WOOD_LIGHT, 0.01, Matrix.Rotation(0.3, 3, "Z")),
    ]


def bbq_grill(name: str) -> list:
    """A park grill: a black box on a post with a grate and a lid. 1.1 m."""
    return [
        tube(0.06, 0.06, 0.8, (0.0, 0.0, 0.0), IRON, sides=6),
        block((0.6, 0.4, 0.18), (0.0, 0.0, 0.88), IRON, 0.01),
        block((0.56, 0.36, 0.02), (0.0, 0.0, 0.98), lin("5c5c5c"), 0.0),
        block((0.6, 0.04, 0.3), (0.0, 0.2, 1.1), IRON, 0.01, Matrix.Rotation(-0.3, 3, "X")),
    ]


def duck(name: str) -> list:
    """A little duck for the splash pool: a brown body, a green head, an orange bill."""
    return [
        ball(0.12, (0.0, 0.0, 0.06), lin("8a6a4a"), squash=0.7, detail=1),
        ball(0.06, (0.09, 0.0, 0.16), lin("2f7a3a"), detail=1),
        block((0.06, 0.04, 0.02), (0.16, 0.0, 0.15), lin("f0a020"), 0.008),
        block((0.08, 0.1, 0.04), (-0.12, 0.0, 0.1), lin("6a4a30"), 0.02, Matrix.Rotation(-0.5, 3, "Y")),
    ]


# ---------------------------------------------------------------- gardens, the depot, the animals


ZINNIA = [lin("d8402f"), lin("f08a24"), lin("f2c040"), lin("c83a78"), lin("7a4fa8")]


def garden_fence(name: str) -> list:
    """A 2 m piece of painted picket fence: butter-yellow pointed pickets on two market-green rails
    between square green posts with gold caps (Hearthfield's own; the other towns' fences are white
    or plain)."""
    parts = []
    for x in (-0.92, 0.92):
        parts.append(block((0.12, 0.12, 0.96), (x, 0.0, 0.48), GREEN, 0.0))
        parts.append(pyramid(0.11, 0.14, (x, 0.0, 0.96), GOLD))
    for z in (0.28, 0.66):
        parts.append(block((2.0, 0.05, 0.08), (0.0, 0.035, z), GREEN, 0.0))
    for k in range(8):
        x = -0.735 + 0.21 * k
        tall = 0.72 + 0.08 * math.sin(math.pi * k / 7.0)
        parts.append(block((0.13, 0.035, tall), (x, -0.01, tall / 2.0 + 0.04), BUTTER, 0.0))
        parts.append(block((0.092, 0.034, 0.092), (x, -0.01, tall + 0.04), BUTTER, 0.0, Matrix.Rotation(math.pi / 4.0, 3, "Y")))
    return parts


def flower_border(name: str, seed: int = 41) -> list:
    """A 2 m flower border: dark soil behind a low edge of bricks laid on their corners, zinnias,
    coneflowers and leafy clumps in two rows. Ankle to knee high: the tamer walks through it."""
    rng = random.Random(seed)
    parts = [block((1.96, 0.5, 0.07), (0.0, 0.0, 0.035), SOIL, 0.0)]
    for k in range(10):
        x = -0.9 + k * 0.2
        for y in (-0.27, 0.27):
            parts.append(block((0.14, 0.07, 0.14), (x, y, 0.06), shade(rng, BRICK if k % 3 else BRICK_DARK, 0.1), 0.0,
                               Matrix.Rotation(0.5, 3, "Y")))
    for k in range(9):
        x = -0.84 + k * 0.21
        y = -0.1 if k % 2 else 0.12
        h = rng.uniform(0.24, 0.34) + (0.1 if y > 0 else 0.0)
        parts.append(ball(0.14, (x, y, 0.13), shade(rng, LEAF if k % 2 else LEAF_LIGHT, 0.1), squash=0.8, detail=0))
        for j in range(2):
            c = ZINNIA[(k * 2 + j * 3) % len(ZINNIA)]
            parts.append(ball(0.075, (x + (j - 0.5) * 0.13, y + rng.uniform(-0.04, 0.04), h - 0.05 * j), shade(rng, c, 0.06), squash=0.55, detail=1))
    return parts


def signal_post(name: str) -> list:
    """A railroad semaphore: a white post with a black foot, a red arm with a white stripe, its lamp
    and lens box, a ladder and a ball on top. 4 m."""
    red, black = RED, lin("1c1e20")
    parts = [
        # Its foot is as narrow as the bank between the rail and the slope.
        block((0.4, 0.2, 0.12), (0.0, 0.0, 0.06), LIMESTONE, 0.01),
        block((0.13, 0.13, 0.9), (0.0, 0.0, 0.55), black, 0.0),
        block((0.12, 0.12, 2.9), (0.0, 0.0, 2.4), WHITE, 0.0),
        ball(0.1, (0.0, 0.0, 3.92), GOLD, detail=1),
        # The arm, raised "clear" (it points up and out), and its lens box.
        block((1.0, 0.05, 0.2), (0.5, -0.1, 3.62), red, 0.0, Matrix.Rotation(-0.6, 3, "Y")),
        block((0.12, 0.055, 0.2), (0.74, -0.1, 3.785), WHITE, 0.0, Matrix.Rotation(-0.6, 3, "Y")),
        block((0.34, 0.07, 0.2), (-0.14, -0.1, 3.2), black, 0.0, Matrix.Rotation(-0.6, 3, "Y")),
        tube(0.07, 0.07, 0.03, (-0.22, -0.13, 3.14), lin("38b060"), sides=8, axis=Matrix.Rotation(math.pi / 2.0, 3, "X")),
        tube(0.07, 0.07, 0.03, (-0.06, -0.13, 3.25), red, sides=8, axis=Matrix.Rotation(math.pi / 2.0, 3, "X")),
    ]
    for x in (-0.14, 0.14):
        parts.append(block((0.025, 0.025, 2.9), (x, -0.14, 1.6), black, 0.0))
    for k in range(9):
        parts.append(block((0.28, 0.02, 0.02), (0.0, -0.14, 0.35 + 0.31 * k), black, 0.0))
    return parts


def station_sign(name: str) -> list:
    """The station's name board: a market-green board with a cream face leaning back between two posts
    with brass balls ("Hearthfield", the words are a Label3D). 2.8 m wide, 1.2 m tall."""
    lean = Matrix.Rotation(-0.6, 3, "X")
    parts = []
    for x in (-1.36, 1.36):
        parts.append(block((0.1, 0.1, 1.15), (x, 0.0, 0.57), GREEN_DARK, 0.0))
        parts.append(ball(0.07, (x, 0.0, 1.2), GOLD, detail=1))
    parts.append(block((2.62, 0.05, 0.64), (0.0, 0.0, 0.75), GREEN, 0.0, lean))
    parts.append(block((2.46, 0.056, 0.5), (0.0, -0.003, 0.752), lin("f4ecd4"), 0.0, lean))
    return parts


def baggage(name: str) -> list:
    """A pile waiting for the train: two leather trunks, a hat box, a carpet bag and a tabby cat
    asleep on top. 1.5 x 0.8 m."""
    rng = random.Random(44)
    brown, tabby = lin("7a4a2a"), lin("c98a48")
    parts = [
        block((0.8, 0.46, 0.4), (-0.28, 0.05, 0.2), brown, 0.02),
        block((0.6, 0.4, 0.32), (-0.34, 0.06, 0.56), lin("2f5a6b"), 0.02),
        tube(0.2, 0.2, 0.24, (0.4, 0.12, 0.0), lin("d9579b"), sides=10),
        tube(0.215, 0.215, 0.05, (0.4, 0.12, 0.22), WHITE, sides=10),
        block((0.42, 0.22, 0.26), (0.36, -0.24, 0.14), lin("8e3a4a"), 0.04),
        block((0.2, 0.04, 0.05), (0.36, -0.24, 0.3), lin("3a2418"), 0.01),
    ]
    for x in (-0.56, 0.0):
        parts.append(block((0.04, 0.48, 0.42), (x, 0.05, 0.2), BRONZE, 0.0))
    for x in (-0.52, -0.16):
        parts.append(block((0.035, 0.42, 0.34), (x, 0.06, 0.56), GOLD, 0.0))
    # The cat, curled up: a round body, a head with two ears, a tail round its paws.
    parts.append(ball(0.17, (-0.34, 0.06, 0.8), tabby, squash=0.6, detail=1))
    parts.append(ball(0.085, (-0.22, -0.03, 0.84), shade(rng, tabby, 0.1), detail=1))
    for x in (-0.26, -0.18):
        parts.append(pyramid(0.035, 0.07, (x, -0.02, 0.9), tabby))
    parts.append(block((0.26, 0.05, 0.05), (-0.36, -0.1, 0.75), lin("8a5a2c"), 0.015, Matrix.Rotation(0.3, 3, "Z")))
    return parts


def pigeon(name: str) -> list:
    """A pigeon standing (head towards +X): a blue-grey body, a green-purple neck, pink feet, folded
    wings with two dark bars. 0.3 m long."""
    grey, dark = lin("8fa0b4"), lin("4a5668")
    return [
        ball(0.1, (0.0, 0.0, 0.14), grey, squash=0.85, detail=1),
        block((0.16, 0.12, 0.04), (-0.12, 0.0, 0.13), dark, 0.0, Matrix.Rotation(0.2, 3, "Y")),
        block((0.16, 0.2, 0.07), (-0.03, 0.0, 0.17), lin("a9b6c6"), 0.02),
        block((0.025, 0.204, 0.072), (-0.06, 0.0, 0.17), dark, 0.0),
        tube(0.055, 0.04, 0.1, (0.075, 0.0, 0.17), lin("4f8a78"), sides=6),
        ball(0.045, (0.09, 0.0, 0.29), dark, detail=1),
        block((0.05, 0.02, 0.018), (0.145, 0.0, 0.285), lin("e8d8c0"), 0.0),
        block((0.02, 0.015, 0.08), (0.0, 0.035, 0.04), lin("d0606a"), 0.0),
        block((0.02, 0.015, 0.08), (0.0, -0.035, 0.04), lin("d0606a"), 0.0),
    ]


def pigeon_wings(name: str) -> list:
    """A flying pigeon's two spread wings, flat through the middle (HearthLife beats them by folding
    the copy up and down): pale grey with dark tips, white under the shoulders."""
    parts = []
    for side in (-1.0, 1.0):
        parts.append(block((0.16, 0.2, 0.018), (0.0, side * 0.12, 0.02), lin("a9b6c6"), 0.0))
        parts.append(block((0.12, 0.18, 0.016), (-0.03, side * 0.29, 0.05), lin("4a5668"), 0.0))
    return parts


def butterfly(name: str) -> list:
    """A butterfly: two pairs of white wings (each copy has its own colour) and a dark body. 0.2 m across."""
    parts = [block((0.02, 0.14, 0.02), (0.0, 0.0, 0.0), lin("2a2420"), 0.0)]
    for side in (-1.0, 1.0):
        parts.append(block((0.12, 0.1, 0.006), (side * 0.075, 0.04, 0.005), WHITE, 0.0, Matrix.Rotation(side * 0.3, 3, "Z")))
        parts.append(block((0.09, 0.07, 0.006), (side * 0.06, -0.045, 0.003), lin("f4e4c0"), 0.0, Matrix.Rotation(-side * 0.3, 3, "Z")))
    return parts


DEER_TAN = lin("a8794f")
DEER_DARK = lin("6e4a30")
DEER_LIGHT = lin("f0e2c8")
# Where a deer's head and neck turn (HearthLife.DEER_NECK): x forward, z up.
DEER_NECK = (0.42, 0.98)


def deer_body(name: str) -> list:
    """A white-tailed deer without its head (the head is its own model, so it can graze and look up):
    a deep chest, a dark back, a pale belly, long legs with dark hooves and the white tail flag. Its
    front faces +X. 1.0 m at the back."""
    parts = [
        ball(0.27, (0.0, 0.0, 0.84), DEER_TAN, detail=2),
        ball(0.28, (0.24, 0.0, 0.86), DEER_TAN, detail=2),
        ball(0.27, (-0.28, 0.0, 0.85), DEER_TAN, detail=2),
        ball(0.2, (0.0, 0.0, 0.7), DEER_LIGHT, squash=0.7, detail=1),
        ball(0.16, (0.46, 0.0, 0.88), DEER_LIGHT, detail=1),
        block((0.72, 0.1, 0.06), (-0.02, 0.0, 1.1), DEER_DARK, 0.02),
        block((0.1, 0.1, 0.24), (-0.55, 0.0, 0.98), DEER_LIGHT, 0.03, Matrix.Rotation(0.5, 3, "Y")),
        block((0.05, 0.08, 0.2), (-0.57, 0.0, 1.03), DEER_DARK, 0.02, Matrix.Rotation(0.5, 3, "Y")),
    ]
    # Pale spots along both flanks.
    for side in (-1.0, 1.0):
        for k in range(4):
            parts.append(ball(0.028, (-0.3 + 0.15 * k, side * 0.22, 0.98 - 0.02 * (k % 2)), DEER_LIGHT, squash=0.8, detail=0))
    for x, lean in ((-0.32, 0.1), (0.3, -0.04)):
        for y in (-0.13, 0.13):
            parts.append(tube(0.04, 0.075, 0.62, (x - lean * 0.6, y, 0.04), DEER_TAN, sides=6, axis=Matrix.Rotation(lean, 3, "Y")))
            parts.append(tube(0.045, 0.04, 0.09, (x - lean * 0.6, y, 0.0), lin("2a2420"), sides=6))
    return parts


def deer_head(name: str, antlers: bool = False) -> list:
    """A deer's neck and head, its origin where the neck turns (DEER_NECK), looking up and ahead (+X);
    the stag's has antlers."""
    parts = [
        tube(0.16, 0.1, 0.46, (-0.02, 0.0, -0.06), DEER_TAN, sides=8, axis=Matrix.Rotation(0.5, 3, "Y")),
        tube(0.1, 0.07, 0.34, (0.1, 0.0, -0.02), DEER_LIGHT, sides=6, axis=Matrix.Rotation(0.55, 3, "Y")),
        ball(0.13, (0.23, 0.0, 0.4), DEER_TAN, detail=2),
        block((0.24, 0.12, 0.12), (0.36, 0.0, 0.35), DEER_TAN, 0.04, Matrix.Rotation(0.25, 3, "Y")),
        ball(0.05, (0.48, 0.0, 0.33), lin("2a2420"), detail=1),
        ball(0.05, (0.38, 0.0, 0.29), DEER_LIGHT, squash=0.6, detail=1),
    ]
    for side in (-1.0, 1.0):
        parts.append(block((0.05, 0.2, 0.1), (0.16, side * 0.18, 0.5), DEER_DARK, 0.02, Matrix.Rotation(-side * 0.5, 3, "X")))
        parts.append(ball(0.024, (0.31, side * 0.1, 0.43), lin("17120f"), detail=0))
        if antlers:
            horn = lin("d8c49a")
            parts.append(tube(0.026, 0.02, 0.34, (0.18, side * 0.06, 0.5), horn, sides=5, axis=Matrix.Rotation(-side * 0.6, 3, "X")))
            parts.append(tube(0.022, 0.008, 0.36, (0.18, side * 0.25, 0.77), horn, sides=5, axis=Matrix.Rotation(0.75, 3, "Y")))
            parts.append(tube(0.018, 0.006, 0.24, (0.18, side * 0.25, 0.77), horn, sides=5, axis=Matrix.Rotation(-0.5, 3, "Y")))
            parts.append(tube(0.018, 0.006, 0.2, (0.2, side * 0.16, 0.64), horn, sides=5, axis=Matrix.Rotation(0.8, 3, "Y")))
            parts.append(tube(0.016, 0.006, 0.2, (0.34, side * 0.26, 0.94), horn, sides=5))
    return parts


def deer_stag_head(name: str) -> list:
    return deer_head(name, antlers=True)


TOWN = {
    "lamp-downtown": lamp_downtown,
    "lamp-banner": lamp_banner,
    "bench-park": bench_park,
    "platform-bench": platform_bench,
    "bike-rack": bike_rack,
    "news-box": news_box,
    "hydrant": hydrant,
    "trash-bin": trash_bin,
    "brick-planter": brick_planter,
    "planter-wall": planter_wall,
    "chalkboard": chalkboard,
    "stall-apples": stall_apples,
    "stall-flowers": stall_flowers,
    "apple-crates": apple_crates,
    "pumpkins": pumpkins,
    "hay-bale": hay_bale,
    "picnic-table": picnic_table,
    "string-bulb": string_bulbs,
    "luggage-cart": luggage_cart,
    "water-tank": water_tank,
    "milk-churns": milk_churns,
    "crossbuck": crossbuck,
    "buffer-stop": buffer_stop,
    "handcar": handcar,
    "mile-post": mile_post,
    "flower-barrel": flower_barrel,
    "mailbox": mailbox,
    "little-library": little_library,
    "tire-swing": tire_swing,
    "birdbath": birdbath,
    "clothes-line": clothes_line,
    "dog-house": dog_house,
    "drinking-fountain": drinking_fountain,
    "veg-bed": veg_bed,
    "rose-arch": rose_arch,
    "wheelbarrow-cans": wheelbarrow_cans,
    "sunflowers": sunflowers,
    "scarecrow": scarecrow,
    "notice-kiosk": notice_kiosk,
    "reading-statue": reading_statue,
    "duck": duck,
    "garden-fence": garden_fence,
    "flower-border": flower_border,
    "signal-post": signal_post,
    "station-sign": station_sign,
    "baggage": baggage,
    "pigeon": pigeon,
    "pigeon-wings": pigeon_wings,
    "butterfly": butterfly,
    "deer-body": deer_body,
    "deer-head": deer_head,
    "deer-stag-head": deer_stag_head,
}
WILD = {
    "bluebird-box": bluebird_box,
    "canoe": canoe,
    "bbq-grill": bbq_grill,
    "wheelbarrow-soil": wheelbarrow_soil,
    "mile-post": mile_post,
    "sign-post": bp.sign,
}


def main() -> None:
    a = args()
    for folder in (a.out, a.wild_out, a.blend_dir):
        os.makedirs(folder, exist_ok=True)
    only = set(a.only.split(",")) if a.only else set()
    for builders, out in ((TOWN, a.out), (WILD, a.wild_out)):
        for name, build in builders.items():
            if only and name not in only:
                continue
            bp.clear_scene()
            bp.export(join(name, build(name)), out, a.blend_dir)


if __name__ == "__main__":
    main()
