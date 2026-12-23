"""Builds the wild area's props in headless Blender and exports each as a GLB.

Run from the repo root, Blender 4.2 or newer:
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_wild_props.py -- \
      --out assets/story/wild --blend-dir <scratch folder> [name ...]
Each is also saved as <blend-dir>/<name>.blend for asset checks. Names build only those.

Props stand on z = 0 with their origin at the middle of their footprint; the front faces -Y (south,
towards the camera, in Godot). Each is one mesh with one vertex-coloured material, soft-shaded, its shapes and
paint from nature_kit.py, drawn many to a MultiMesh by scripts/story/prop_rows.gd. Their blocking boxes are
WildLayout.PROP_BLOCKS: keep the parts below head height (1.6 m) inside them. (Story Mode draws rock-big and
rock-small as the style's own rocks, look_props.py, made by the same function.)
"""

import math
import os
import random
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nature_kit as kit  # noqa: E402  (Blender runs this file as a script, so its folder is added by hand)
import piece_kit  # noqa: E402
from nature_kit import UP, Shape, mix, soft, times  # noqa: E402

BARK = (0.2, 0.115, 0.06)
BARK_LIGHT = (0.36, 0.225, 0.125)
BARK_DARK = (0.07, 0.038, 0.022)
WOOD_CUT = (0.72, 0.5, 0.26)
WOOD_RING = (0.4, 0.24, 0.11)
STEM = (0.09, 0.22, 0.03)
LEAF_LOW = (0.05, 0.15, 0.02)
LEAF_HIGH = (0.3, 0.48, 0.08)
REED_LOW = (0.08, 0.16, 0.03)
REED_HIGH = (0.5, 0.56, 0.16)
CATTAIL = (0.2, 0.085, 0.035)
CATTAIL_LIGHT = (0.38, 0.18, 0.075)
PETALS = [(0.93, 0.9, 0.84), (0.95, 0.6, 0.08), (0.88, 0.2, 0.42), (0.42, 0.3, 0.86), (0.93, 0.9, 0.84), (0.95, 0.42, 0.55)]
HEART = (0.95, 0.62, 0.08)
TOADSTOOL = (0.72, 0.13, 0.07)
TOADSTOOL_STEM = (0.8, 0.72, 0.58)
CLIFF_TONES = ((0.055, 0.05, 0.068), (0.21, 0.188, 0.165), (0.4, 0.36, 0.3))
TURF_LOW = (0.045, 0.13, 0.02)
TURF_HIGH = (0.21, 0.36, 0.04)


def finish(shape: Shape, name: str) -> object:
    return shape.finish(name, piece_kit.palette())


def rock_big(name: str) -> object:
    """A big mossy boulder, 1.75 x 1.45 m, 1.15 m tall, with two smaller stones leaning on it."""
    s = Shape()
    kit.stone(s, 3, (-0.05, 0.05, 0.0), (0.8, 0.62, 0.56), 8, moss=0.6, turn=0.2)
    kit.stone(s, 8, (0.58, -0.38, 0.0), (0.29, 0.26, 0.24), 5, moss=0.25, turn=0.8)
    kit.stone(s, 11, (-0.62, -0.42, 0.0), (0.2, 0.18, 0.14), 4, moss=0.1, turn=0.3)
    return finish(s, name)


def rock_small(name: str) -> object:
    """A small stone pair, 0.8 x 0.7 m, 0.45 m tall."""
    s = Shape()
    kit.stone(s, 21, (-0.08, 0.04, 0.0), (0.3, 0.26, 0.21), 5, moss=0.4)
    kit.stone(s, 23, (0.24, -0.16, 0.0), (0.14, 0.13, 0.1), 3, moss=0.0)
    return finish(s, name)


def log(name: str) -> object:
    """A fallen log, 2.5 m long, half a metre thick: ridged bark, moss along its top in broken patches, cut ends
    with rings, a branch stub and three toadstools."""
    s = Shape()
    sides, rings, half = 18, 13, 1.2
    offset = Vector((7.3, 2.1, 9.4))
    points, faces, colours = [], [], []
    mid = 0.245
    for k in range(rings):
        t = k / (rings - 1)
        x = -half + 2.0 * half * t
        # A little bend, a swell where the branch was, a rim where the bark stands proud of the cut.
        bend = 0.03 * math.sin(t * math.pi)
        r_here = (0.245 - 0.025 * t) * (1.0 + 0.05 * math.sin(k * 1.9 + 0.4) + 0.12 * math.exp(-((x - 0.32) / 0.22) ** 2))
        for i in range(sides):
            a = 2.0 * math.pi * i / sides
            ridge = noise.noise(Vector((x * 0.9, math.cos(a) * 3.2, math.sin(a) * 3.2)) + offset)
            r = r_here * (1.0 + 0.16 * ridge)
            p = Vector((x, r * math.cos(a) + bend, mid + r * math.sin(a)))
            p.z = max(p.z, 0.0)
            points.append(p)
            groove = soft(-0.35, 0.35, ridge)
            c = mix(BARK_DARK, mix(BARK, BARK_LIGHT, 0.3 + 0.7 * soft(0.1, 0.45, ridge)), 0.25 + 0.75 * groove)
            c = times(c, 0.45 + 0.55 * soft(0.0, 0.3, p.z))
            patch = noise.noise(Vector((x * 1.7, a, 0.0)) + offset)
            lie = soft(0.35, 0.6, math.sin(a) * 0.75 + patch * 0.8)
            colours.append(mix(c, mix(kit.MOSS, kit.MOSS_LIGHT, 0.55 + ridge), lie))
    for k in range(rings - 1):
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((k * sides + i, k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i))
    normals = kit.smooth_normals(points, faces)
    if normals[sides // 4].z < 0.0:
        faces = [tuple(reversed(f)) for f in faces]
        normals = [-n for n in normals]
    s.add(points, faces, colours, normals)
    # The cut ends: bark rim, pale wood, a ring, the heart.
    for end, sign in ((0, -1.0), (rings - 1, 1.0)):
        rim = points[end * sides:(end + 1) * sides]
        middle = sum(rim, Vector()) / sides
        way = Vector((sign, 0.0, 0.0))
        caps, cap_colours = [], []
        for share, colour in ((1.0, BARK_DARK), (0.88, WOOD_CUT), (0.62, WOOD_RING), (0.55, WOOD_CUT), (0.3, WOOD_RING), (0.24, WOOD_CUT)):
            for p in rim:
                caps.append(middle + (p - middle) * share + way * 0.004)
                cap_colours.append(colour)
        caps.append(middle + way * 0.004)
        cap_colours.append(WOOD_RING)
        cap_faces = []
        for band in range(5):
            for i in range(sides):
                j = (i + 1) % sides
                cap_faces.append((band * sides + i, band * sides + j, (band + 1) * sides + j, (band + 1) * sides + i))
        for i in range(sides):
            cap_faces.append((5 * sides + i, 5 * sides + (i + 1) % sides, len(caps) - 1))
        if kit._face_way(caps, cap_faces).dot(way) < 0.0:
            cap_faces = [tuple(reversed(f)) for f in cap_faces]
        s.add(caps, cap_faces, cap_colours, [way] * len(caps))
    kit.stem(s, (0.3, 0.02, 0.42), (0.36, -0.1, 0.72), 0.055, BARK_LIGHT, sides=7)
    knob = [Vector((0.36, -0.1, 0.72)) + Vector((math.cos(2 * math.pi * i / 7), math.sin(2 * math.pi * i / 7), 0.0)) * 0.055 for i in range(7)]
    s.add(knob + [Vector((0.36, -0.1, 0.725))], [(i, (i + 1) % 7, 7) for i in range(7)], [WOOD_RING] * 7 + [WOOD_CUT], [UP] * 8)
    for x, y, tall, r in ((-0.52, -0.16, 0.13, 0.075), (-0.38, -0.2, 0.09, 0.055), (-0.64, -0.12, 0.08, 0.05)):
        foot = Vector((x, y, 0.36))
        kit.stem(s, foot, foot + UP * tall, r * 0.32, TOADSTOOL_STEM, sides=5)
        cap, cap_n, cap_c = [], [], []
        for ring, (share, lift) in enumerate(((1.0, 0.0), (0.72, 0.45), (0.0, 0.68))):
            for i in range(8 if share else 1):
                a = 2 * math.pi * i / 8
                d = Vector((math.cos(a), math.sin(a), 0.0))
                cap.append(foot + UP * (tall + lift * r) + d * r * share)
                cap_n.append(d * share + UP * (0.45 + lift))
                cap_c.append(times(TOADSTOOL, 0.75) if ring == 0 else mix(TOADSTOOL, (0.95, 0.85, 0.75), 0.75 if (i % 3 == 0 and ring == 1) else 0.08))
        cap_f = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [(8 + i, 8 + (i + 1) % 8, 16) for i in range(8)]
        s.add(cap, cap_f, cap_c, cap_n)
    return finish(s, name)


def flowers(name: str) -> object:
    """A clump of wild flowers, about 1 m across: open blooms in mixed colours on stems of mixed heights over a
    cushion of leaves."""
    s = Shape()
    rng = random.Random(41)
    for i in range(12):
        kit.leaf(s, (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 0.0), 2.0 * math.pi * i / 12 + rng.uniform(-0.2, 0.2),
                 rng.uniform(0.24, 0.4), rng.uniform(0.07, 0.1), rng.uniform(0.12, 0.2), 0.12, LEAF_LOW, LEAF_HIGH)
    for i in range(11):
        a = 2.4 * i + rng.uniform(-0.2, 0.2)
        r = 0.43 * math.sqrt((i + 0.5) / 11.0)
        x, y = r * math.cos(a), r * math.sin(a)
        tall = rng.uniform(0.3, 0.5) * (1.05 - 0.5 * r)
        head = (x * 1.12, y * 1.12, tall)
        kit.stem(s, (x * 0.6, y * 0.6, 0.0), head, 0.009, STEM)
        kit.bloom(s, head, rng.uniform(0.075, 0.105), 5 + i % 2, PETALS[i % len(PETALS)], HEART if i % 3 else (0.5, 0.2, 0.05),
                  a, cup=rng.uniform(0.15, 0.4), tilt=(x * 0.5, y * 0.5 - 0.3))
    return finish(s, name)


def reeds(name: str) -> object:
    """Reeds for the pond's edge, about 0.9 m across: long arching blades and four cattails rising from a low
    cushion of leaves."""
    s = Shape()
    rng = random.Random(51)
    for i in range(17):
        a = 2.4 * i + rng.uniform(-0.25, 0.25)
        r = 0.25 * math.sqrt(i / 17.0)
        kit.leaf(s, (r * math.cos(a), r * math.sin(a), -0.1), a, rng.uniform(0.14, 0.34), rng.uniform(0.05, 0.075),
                 rng.uniform(0.75, 1.15), rng.uniform(0.0, 0.25), REED_LOW, times(REED_HIGH, rng.uniform(0.8, 1.1)), steps=3, both=True, widest=0.3)
    for i in range(7):
        a = 2.0 * math.pi * i / 7.0 + 0.3
        kit.leaf(s, (0.08 * math.cos(a), 0.08 * math.sin(a), 0.0), a, rng.uniform(0.3, 0.42), 0.075, 0.2, 0.16, LEAF_LOW, LEAF_HIGH)
    for i in range(4):
        a = 2.0 * math.pi * i / 4.0 + 0.5
        x, y = 0.13 * math.cos(a), 0.13 * math.sin(a)
        tall = 0.92 + 0.11 * i
        kit.stem(s, (x, y, -0.1), (x * 1.5, y * 1.5, tall + 0.1), 0.01, REED_HIGH)
        points, colours, normals, faces = [], [], [], []
        for ring, (z, rr) in enumerate(((-0.21, 0.018), (-0.17, 0.037), (-0.03, 0.037), (0.0, 0.016))):
            for k in range(6):
                t = 2.0 * math.pi * k / 6
                d = Vector((math.cos(t), math.sin(t), 0.0))
                points.append(Vector((x * 1.42, y * 1.42, tall + z)) + d * rr)
                colours.append(mix(CATTAIL, CATTAIL_LIGHT, ring / 3.0))
                normals.append(d + UP * (0.8 if ring == 3 else 0.15))
        for ring in range(3):
            for k in range(6):
                j = (k + 1) % 6
                faces.append((ring * 6 + k, ring * 6 + j, ring * 6 + 6 + j, ring * 6 + 6 + k))
        s.add(points, faces, colours, normals)
    return finish(s, name)


def _block(s: Shape, rng: random.Random, low: tuple, high: tuple, front: float, back: float, tone: float, mossy: float) -> None:
    """One block of the cliff: a leaning front broken into two planes by a ridge, worn edges all round it, its sides
    and a mossy top going back into the rock. Its front points out -Y; 23 triangles.
    `low` and `high` are its bottom and top edges, each (left x, right x, left z, right z)."""
    dark, middle, light = CLIFF_TONES
    w, h = low[1] - low[0], (high[2] + high[3] - low[2] - low[3]) / 2.0
    cut = min(w, h) * rng.uniform(0.1, 0.17)
    lean = rng.uniform(0.02, 0.1) * h
    ridge_low, ridge_high = rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.7)
    turn = rng.uniform(-0.16, 0.16) * w

    def jog(k: float) -> float:
        return rng.uniform(-k, k)

    def at(u: float, v: float, y: float) -> Vector:
        """The point `u` across and `v` up the block's slanting outline (0 to 1 each), at depth `y`."""
        x = (low[0] + (low[1] - low[0]) * u) * (1.0 - v) + (high[0] + (high[1] - high[0]) * u) * v
        z = (low[2] + (low[3] - low[2]) * u) * (1.0 - v) + (high[2] + (high[3] - high[2]) * u) * v
        return Vector((x, y, z))

    cu, cv = cut / w, cut / h
    # The front: low left, low ridge, low right, high right, high ridge, high left.
    face = [at(cu + jog(0.03), cv + jog(0.02), front + turn), at(ridge_low, cv * 0.8, front - 0.12 * w), at(1.0 - cu + jog(0.03), cv + jog(0.02), front - turn),
            at(1.0 - cu * 1.3 + jog(0.04), 1.0 - cv * rng.uniform(0.8, 1.8), front - turn + lean), at(ridge_high, 1.0 - cv * rng.uniform(0.5, 1.2), front - 0.08 * w + lean),
            at(cu * 1.3 + jog(0.04), 1.0 - cv * rng.uniform(0.8, 1.8), front + turn + lean)]
    rim = [at(0.0, 0.0, front + cut * 1.5), at(ridge_low, 0.0, front + cut * 1.2), at(1.0, 0.0, front + cut * 1.5),
           at(1.0, 1.0, front + cut * 1.5 + lean), at(ridge_high, 1.0 + 0.4 * cv * rng.random(), front + cut * 1.3 + lean), at(0.0, 1.0, front + cut * 1.5 + lean)]
    rear = [at(0.0, 0.0, back), at(1.0, 0.0, back), at(1.0, 1.0, back), at(0.0, 1.0, back)]
    left, right = Vector((-0.42, -1.0, 0.1)), Vector((0.42, -1.0, 0.1))
    body = mix(middle, light, tone)
    points = face + rim + rear
    faces = [(0, 1, 4, 5), (1, 2, 3, 4),  # the two planes
             (6, 7, 1, 0), (7, 8, 2, 1), (8, 9, 3, 2), (9, 10, 4, 3), (10, 11, 5, 4), (11, 6, 0, 5),  # worn edges
             (12, 6, 11, 15), (8, 13, 14, 9), (11, 10, 9, 14, 15)]  # sides and top
    normals = [left, Vector((0, -1, 0.0)), right, right + UP * 0.35, Vector((0, -1, 0.35)), left + UP * 0.35,
               Vector((-0.8, -0.7, -0.4)), Vector((0, -0.8, -0.6)), Vector((0.8, -0.7, -0.4)), Vector((0.6, -0.5, 0.75)), Vector((0, -0.45, 0.9)), Vector((-0.6, -0.5, 0.75)),
               Vector((-1, 0, 0)), Vector((1, 0, 0)), UP, UP]
    edge = mix(body, light, 0.75)
    moss = mix(kit.MOSS, kit.MOSS_LIGHT, 0.75)
    top = mix(edge, moss, mossy)
    colours = [mix(body, dark, 0.4), mix(body, dark, 0.22), mix(body, dark, 0.34), mix(body, light, 0.3), mix(body, light, 0.55), mix(body, light, 0.4),
               mix(body, dark, 0.92), mix(body, dark, 0.85), mix(body, dark, 0.92), mix(top, dark, 0.2), top, mix(top, dark, 0.2),
               dark, dark, mix(moss, dark, 0.35), mix(moss, dark, 0.35)]
    s.add(points, faces, colours, normals)


def cliff(name: str) -> object:
    """One piece of the rock cliff, 7.2 m wide, 3.2 m deep, 4.9 m tall: broken columns of leaning blocks, each stepping
    back on the one under it, with moss on the ledges and deep dark cracks between; a turf lip hanging over the top
    and fallen stones at the foot. Pieces stand side by side; their end columns stand back, so the row reads as
    buttresses."""
    s = Shape()
    rng = random.Random(64)
    wide, tall = 6.5, 4.55
    tops, feet = [], []
    widths = [0.8, 1.55, 0.7, 1.05, 1.6, 0.95]
    starts = [-wide / 2.0 - 0.08 + sum(widths[:k]) for k in range(len(widths) + 1)]
    # Each crack between two columns wanders sideways as it climbs.
    lean = [0.0] + [rng.uniform(-0.2, 0.2) for _ in widths[1:]] + [0.0]
    levels = [[1.5, 3.3], [1.2, 2.2, 3.75], [2.5], [0.8, 1.9, 3.4], [1.65, 3.05], [1.05, 2.75]]

    def crack(k: int, z: float) -> float:
        return starts[k] + lean[k] * math.sin(z / tall * 2.6) + 0.06 * math.sin(z * 2.3 + k)

    for k in range(len(widths)):
        ends = 0.36 if k in (0, len(widths) - 1) else 0.0
        front = -1.5 + ends + [0.1, -0.22, 0.3, 0.12, -0.3, 0.05][k]
        feet.append(front)
        z = [-0.05, -0.05]
        for cut in levels[k] + [tall + 0.04]:
            slant = rng.uniform(-0.3, 0.3) * widths[k] if cut < tall else 0.0
            to = [cut - slant, cut + slant]
            _block(s, rng, (crack(k, z[0]) + 0.015, crack(k + 1, z[1]) - 0.015, z[0], z[1]), (crack(k, to[0]) + 0.015, crack(k + 1, to[1]) - 0.015, to[0], to[1]),
                   front, 0.6, rng.uniform(0.0, 0.7), rng.uniform(0.35, 1.0))
            front += rng.uniform(0.08, 0.34)
            z = [to[0] - 0.03, to[1] - 0.03]
        tops.append((starts[k], starts[k + 1], front - 0.2))
    # The dark behind each crack: a narrow strip just behind both its columns, in front of the ground that climbs
    # behind the rock.
    for k in range(len(widths) + 1):
        a, b = max(k - 1, 0), min(k, len(widths) - 1)
        foot, head = max(feet[a], feet[b]) + 0.2, max(tops[a][2], tops[b][2]) + 0.35
        low, high = crack(k, 0.0) if k < len(widths) else starts[k], starts[k]
        # At the piece's ends its top stays inside the turf: beside a lower piece it would stand up out of the grass.
        left, right = max(high - 0.3, -wide / 2.0), min(high + 0.3, wide / 2.0)
        s.add([Vector((low - 0.3, foot, -0.1)), Vector((low + 0.3, foot, -0.1)), Vector((right, head, tall)), Vector((left, head, tall))], [(0, 1, 2, 3)],
              [times(CLIFF_TONES[0], 0.6)] * 4, [Vector((0, -1, 0))] * 4)
    # The turf: flat ground behind, a rounded rim, and tufts hanging down over the rock.
    offset = Vector((3.1, 8.2, 5.5))
    turf, turf_c, turf_n, turf_f = [], [], [], []
    steps = 34
    # Locks of grass of uneven length: long ones between short ones, never the same twice in a row.
    hangs = [0.14, 0.34, 0.2, 0.62, 0.26, 0.12, 0.4, 0.5, 0.18, 0.3, 0.72, 0.24, 0.1]
    for row in range(4):
        for i in range(steps + 1):
            x = -wide / 2.0 - 0.05 + (wide + 0.1) * i / steps
            rim = sum(t[2] * max(0.0, 1.0 - max(t[0] - x, x - t[1], 0.0) / 0.35) for t in tops) / max(sum(max(0.0, 1.0 - max(t[0] - x, x - t[1], 0.0) / 0.35) for t in tops), 1e-3)
            sway = 0.12 * noise.noise(Vector((x * 1.3, 0.0, 2.0)) + offset)
            if row == 0:
                p, c, n = Vector((x, 1.65, tall + 0.06)), mix(TURF_LOW, TURF_HIGH, 0.55), UP
            elif row == 1:
                p, c, n = Vector((x, rim + 0.25, tall + 0.14 + sway)), mix(TURF_LOW, TURF_HIGH, 0.85), UP + Vector((0, -0.2, 0))
            elif row == 2:
                p, c, n = Vector((x, rim - 0.16 - sway, tall + 0.02)), TURF_HIGH, UP * 0.7 + Vector((0, -0.7, 0))
            else:
                hang = hangs[i % len(hangs)] * (0.8 + 0.4 * rng.random())
                # The locks lean with the wind; the ends of a piece keep their place, so pieces join.
                side = 0.0 if i in (0, steps) else rng.uniform(-0.02, 0.1)
                p, c, n = Vector((x + side, rim - 0.2 - sway - 0.1 * hang, tall - hang)), mix(TURF_LOW, TURF_HIGH, 0.55 - 0.5 * hang), UP * 0.5 + Vector((0, -0.8, 0))
            turf.append(p)
            turf_c.append(times(c, 0.88 + 0.24 * rng.random()))
            turf_n.append(n)
    for row in range(3):
        for i in range(steps):
            a = row * (steps + 1) + i
            turf_f.append((a + steps + 1, a + steps + 2, a + 1, a))
    s.add(turf, turf_f, turf_c, turf_n)
    for k, (x, y, r) in enumerate(((-2.35, -1.75, 0.42), (-1.65, -1.95, 0.22), (1.15, -1.85, 0.32), (2.6, -1.6, 0.45))):
        kit.stone(s, 200 + k, (x, y, 0.0), (r, r * 0.8, r * 0.75), 3 if r > 0.25 else 2, moss=0.45, turn=k * 1.1, tones=CLIFF_TONES)
    # The whole face stands back, so no block leans out past the wall that stops the tamer (WildLayout.cliff_box()).
    for p in s.points:
        if p.y < 1.6:
            p.y += 0.6
    return finish(s, name)


BUILDERS = {
    "rock-big": rock_big,
    "rock-small": rock_small,
    "log": log,
    "flowers": flowers,
    "reeds": reeds,
    "cliff": cliff,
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
