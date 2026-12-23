"""Builds the river's and the forest edge's props in headless Blender and exports each as a GLB.

Run from the repo root, Blender 4.2 or newer:
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_river_props.py -- \
      --out assets/story/wild --blend-dir <scratch folder>
Each is also saved as <blend-dir>/<name>.blend for asset checks.

Like build_wild_props.py: one mesh with one vertex-coloured material each (piece_kit), drawn by
scripts/story/prop_rows.gd where scripts/story/wild_layout.gd puts them; origin at the middle of the
footprint on z = 0; Blender's -Y is Godot's +Z (south), Blender's Z is up.
- bridge: the wooden bridge over the river, its length along Blender's Y. Its deck's top follows
  WildLayout.deck_height(): an arch BRIDGE_RISE high in the middle, level with z = 0 at both ends
  (keep LENGTH, WIDTH, RISE and RAIL_AT the same as WildLayout's; tests/story/test_river.gd checks).
  The game walks on its own deck shape made from the same numbers, not on this mesh.
- bank-stones: a few wet stones for the river's banks.
- undergrowth: a low clump of leaves and ferns for the forest's edge.
- treeline: a dark band of treetops, 8 m long along X, far back in the forest.
"""

import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piece_kit  # noqa: E402  (Blender runs this file as a script, so its folder is added by hand)
from nature_kit import UP, Shape, conifer, leaf, mix, soft, stone, times  # noqa: E402

# WildLayout.BRIDGE_LENGTH, BRIDGE_WIDTH, BRIDGE_RISE and the rails' middle (BRIDGE_WIDTH / 2 +
# BRIDGE_RAIL / 2).
LENGTH = 8.0
WIDTH = 3.0
RISE = 0.45
RAIL_AT = 1.62

PLANK = (0.32, 0.147, 0.065)
PLANK_LIGHT = (0.49, 0.258, 0.108)
PLANK_DARK = (0.23, 0.103, 0.052)
BEAM = (0.116, 0.049, 0.026)
POST = (0.26, 0.117, 0.048)
RAIL = (0.40, 0.20, 0.081)


def deck(y: float) -> float:
    """The deck's top `y` metres from the middle along the bridge (WildLayout.deck_height)."""
    share = max(-1.0, min(1.0, 2.0 * y / LENGTH))
    return RISE * (1.0 - share * share)


def deck_slope(y: float) -> float:
    return -8.0 * RISE * y / (LENGTH * LENGTH)


def plank(shape: Shape, rng: random.Random, left: tuple, right: tuple, colour: tuple) -> None:
    """Two cut ends of a board. The long arrises are worn down, the grain bends between them."""
    points, normals, colours = [], [], []
    ends = []
    grain = rng.uniform(0.26, 0.74)
    for sign, (near, far) in ((-1, left), (1, right)):
        x = sign * (WIDTH / 2 + rng.uniform(0.064, 0.106))
        ends.append((x, (near + far) / 2))
        cut = rng.uniform(0.018, 0.038)
        stripe = near + (far - near) * (grain + rng.uniform(-0.08, 0.08))
        # Distance along the bridge, depth under the arch, end inset, normal tilt, colour value.
        profile = [(near, 0.07, 0, -1.8, 0.34), (near, cut, 0, -1.2, 0.87),
                   (near + cut, 0, cut, -0.16, 1.36), (stripe, 0, cut, 0, rng.uniform(0.64, 0.86)),
                   (far - cut, 0, cut, 0.14, 1.15), (far, cut, 0, 1.18, 0.76),
                   (far, 0.07, 0, 1.8, 0.28)]
        for y, down, inset, lean, light in profile:
            points.append((x - sign * inset, y, deck(y) - down))
            normals.append((sign * (0.19 if inset else 0.58), lean - deck_slope(y), 1))
            colours.append(times(colour, light))
    faces = [(j, j + 7, j + 8, j + 1) for j in range(6)]
    # Close the end grain. Leave the underside open.
    for j in range(1, 6):
        faces.extend([(0, j, j + 1), (7, j + 8, j + 7)])
    shape.add(points, faces, colours, normals)

    # Pegs over the two stringers, flush to within 4 mm of the walking surface.
    for sign in (-1, 1):
        x = sign * 1.05 + rng.uniform(-0.02, 0.02)
        y = mix(ends[0], ends[1], (x - ends[0][0]) / (ends[1][0] - ends[0][0]))[1] + rng.uniform(-0.03, 0.03)
        turn = rng.uniform(0.35, 1.1)
        peg = []
        for i in range(4):
            a = turn + i * math.pi / 2
            v = y + math.sin(a) * 0.046
            # Seat one edge in the wood so the peg casts no detached shadow.
            peg.append((x + math.cos(a) * 0.046, v, deck(v) + (0.0004 if i == 0 else 0.004)))
        shape.add(peg, [(0, 1, 2, 3)], [(0.068, 0.033, 0.024)] * 2 + [(0.18, 0.096, 0.05)] * 2,
                  [(0, -deck_slope(y), 1)] * 4)


def timber(shape: Shape, x: float, stations: list, width: float, thick: float, above: float, colour: tuple) -> None:
    """A hewn rail or stringer, continuous along the arch with a lighter, worn top."""
    points, colours, normals, faces = [], [], [], []
    for i, y in enumerate(stations):
        z = deck(y) + above
        for dx, dz, light in [(-1, -thick, 0.4), (-1, 0, 1.35), (1, 0, 1.14), (1, -thick, 0.32)]:
            points.append((x + dx * width / 2, y, z + dz))
            colours.append(times(colour, light))
            normals.append((dx, -deck_slope(y), 1.65 if dz == 0 else -0.18))
        if i:
            for j in range(4 * i - 4, 4 * i - 1):
                faces.append((j, j + 1, j + 5, j + 4))
    shape.add(points, faces, colours, normals)


def post(shape: Shape, x: float, y: float) -> None:
    points, normals, colours, faces = [], [], [], []
    for width, height, colour in [(0.07, -0.06, BEAM), (0.07, 1.094, POST),
                                  (0.09, 1.055, RAIL), (0.064, 1.105, PLANK_LIGHT)]:
        for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            points.append((x + dx * width, y + dy * width, deck(y) + height))
            normals.append((dx, dy, 3.2 if height > 1.1 else 0.25))
            colours.append(times(colour, 1.2 if dx == dy else 0.79))
    for k in (0, 8):
        for i in range(4):
            a, b = k + i, k + (i + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append((12, 13, 14, 15))
    shape.add(points, faces, colours, normals)


def bridge(name: str) -> object:
    shape = Shape()
    rng = random.Random(81)
    planks = 20
    # The two ends of each seam wander together, keeping the gaps clear on tilted planks.
    seams = [(-LENGTH / 2, -LENGTH / 2)]
    for i in range(1, planks):
        y = LENGTH * (i / planks - 0.5) + rng.uniform(-0.034, 0.034)
        skew = rng.uniform(-0.024, 0.024)
        seams.append((y - skew, y + skew))
    seams.append((LENGTH / 2, LENGTH / 2))
    for i in range(planks):
        a, b = seams[i], seams[i + 1]
        near = 0 if i == 0 else 0.011
        far = 0 if i == planks - 1 else 0.011
        colour = PLANK_DARK if i in (3, 11, 16) else mix(PLANK, PLANK_LIGHT, rng.random())
        plank(shape, rng, (a[0] + near, b[0] - far), (a[1] + near, b[1] - far), colour)
    posts = [-LENGTH / 2 + 0.2, -1.9, 0, 1.9, LENGTH / 2 - 0.2]
    for side in (-1, 1):
        stations = [(LENGTH - 0.3) * (k / 8 - 0.5) for k in range(9)]
        timber(shape, side * 1.05, stations, 0.16, 0.2, -0.06, BEAM)
        for y in posts:
            post(shape, side * RAIL_AT, y)
        timber(shape, side * RAIL_AT, posts, 0.08, 0.08, 0.98, RAIL)
        timber(shape, side * RAIL_AT, posts, 0.06, 0.06, 0.52, POST)
        for y in (-LENGTH / 2 + 0.25, LENGTH / 2 - 0.25):
            stone(shape, int(91 + side * 18 + y), (side * 2.0, y, -0.13), (0.26, 0.25, 0.156), 1, moss=-1)
    return shape.finish(name, piece_kit.palette())


def bank_stones(name: str) -> object:
    """Water-worn cobbles, the largest with a patch of moss above the water line."""
    shape = Shape()
    for seed, x, y, a, b, h, angle, light in [
            (101, -0.12, 0.015, 0.31, 0.236, 0.24, -0.28, 0.95),
            (103, 0.245, -0.14, 0.204, 0.154, 0.16, 0.54, 0.74),
            (105, 0.17, 0.205, 0.16, 0.122, 0.125, 0.38, 1.14),
            (107, -0.18, -0.258, 0.125, 0.091, 0.09, -0.17, 0.84)]:
        tones = ((0.055, 0.051, 0.069), times((0.24, 0.222, 0.207), light), times((0.55, 0.53, 0.48), light))
        stone(shape, seed, (x, y, -h * 0.15), (a, b, h / 2), 2, moss=0.74 if seed == 101 else -1,
              turn=angle, cuts=2, sink=0.54, tones=tones, wet=h * 0.48)
    return shape.finish(name, piece_kit.palette())


def undergrowth(name: str) -> object:
    """Long outer fronds hanging over broad leaves and a younger, upright central rosette."""
    shape = Shape()
    rng = random.Random(127)
    heart = (0.005, 0.057, 0.039)
    for i in range(10):
        a = math.tau * i / 10 + rng.uniform(-0.15, 0.15)
        leaf(shape, (0.06 * math.cos(a), 0.06 * math.sin(a), 0), a, rng.uniform(0.48, 0.66),
             rng.uniform(0.24, 0.4), rng.uniform(0.44, 0.59), 0.34, heart, (0.09, 0.38, 0.055), steps=3)
    for i in range(6):
        a = math.tau * (i + 0.39) / 6 + rng.uniform(-0.19, 0.19)
        leaf(shape, (0.03 * math.cos(a), 0.03 * math.sin(a), 0.02), a, rng.uniform(0.54, 0.74), 0.21,
             rng.uniform(0.73, 0.88), rng.uniform(0.28, 0.48), heart, (0.30, 0.61, 0.046), steps=6, jag=0.52)
    for i in range(4):
        a = math.tau * i / 4 + 0.65
        leaf(shape, (0.01 * math.cos(a), 0.01 * math.sin(a), 0), a, 0.25, 0.19, 0.8, 0.06,
             heart, (0.41, 0.69, 0.075))
    return shape.finish(name, piece_kit.palette())


def treeline(name: str) -> object:
    """Five staggered firs and two round crowns in the gaps at the foot of the forest."""
    shape = Shape()
    rng = random.Random(131)
    for i, (x, y, h, r) in enumerate([(-3.13, 0.07, 6.26, 0.96), (-1.68, -0.26, 5.12, 1.06),
                                      (-0.27, 0.21, 7.42, 1.12), (1.48, -0.09, 6.48, 1.15),
                                      (3.1, 0.19, 5.46, 0.97)]):
        dark = (0.004, 0.026, 0.026)
        light = mix((0.024, 0.138, 0.105), (0.13, 0.29, 0.064), (0.35, 0.76, 0.06, 0.58, 0.93)[i])
        first = len(shape.points)
        conifer(shape, rng, (x, y, 0), h, r, 4, 4, dark, light, start=0.035)
        for j in range(first, len(shape.points)):
            p = shape.points[j]
            shape.colours[j] = mix(dark, shape.colours[j], 0.18 + 0.82 * soft(0, h, p.z))
    for x, y, h, turn in [(-2.47, -0.32, 2.77, 0.1), (2.15, -0.28, 3.18, 0.6)]:
        points, colours, normals, faces = [], [], [], []
        for radius, z in [(1.0, 0), (0.93, 0.69)]:
            for i in range(6):
                a = turn + math.tau * i / 6
                d = Vector((math.cos(a), math.sin(a), 0))
                points.append((x + 1.57 * d.x * radius, y + 0.94 * d.y * radius, z * h * rng.uniform(0.88, 1.1)))
                colours.append(mix((0.004, 0.036, 0.023), (0.046, 0.144, 0.049), z))
                normals.append(d + UP * z)
        points.append((x, y, h))
        colours.append((0.095, 0.228, 0.05))
        normals.append(UP)
        for i in range(6):
            j = (i + 1) % 6
            faces.extend([(i, j, j + 6, i + 6), (i + 6, j + 6, 12)])
        shape.add(points, faces, colours, normals)
    return shape.finish(name, piece_kit.palette())


BUILDERS = {
    "bridge": bridge,
    "bank-stones": bank_stones,
    "undergrowth": undergrowth,
    "treeline": treeline,
}


def main() -> None:
    a = piece_kit.args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    for name, build in BUILDERS.items():
        if a.names and name not in a.names:
            continue
        piece_kit.clear_scene()
        piece_kit.export(build(name), a.out, a.blend_dir)


main()
