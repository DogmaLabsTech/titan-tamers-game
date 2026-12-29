"""Builds Cinder Hollow's landmarks that are buildings out of house_kit's painted
parts, as the four enterable ones are (build_houses.py): the clock tower, the depot and the Star Dome, as
assets/story/places/cinder-hollow/landmarks/<name>.glb with <name>-light.png and <name>-night.png.

Run from the repo root (headless Blender, or bpy as a package):
  python3 assets/story/places/cinder-hollow/blender/build_marks.py --out assets/story/places/cinder-hollow/landmarks \\
      [--only clock-tower] [--quick]
then blender/no_shadows.py and Godot's --import. Each keeps its place, the box it blocks and every named, moving part.
"""

import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_houses import (ARCH, BRASS, BRICK, BRICK_DEEP, COAL_BLACK, COPPER, CREAM, GOLD, IRON, LIMESTONE, STONE, TEAL, TEAL_DEEP,  # noqa: E402
                          WOOD, WOOD_DARK, course, drum, ember, hip_roof, lamplight, pipe, pool, quoin, stone_window, wall, warm_panes)
import bmesh  # noqa: E402
from build_hearth_houses import lantern, pot  # noqa: E402
from house_kit import BEAM, LEAVES_SLOT, House, at, fresh, shade  # noqa: E402

BUDGET = 14000
## The clock dials' middle above the ground (tests/story/test_hollow_models.gd, DIAL_Y).
DIAL_Y = 5.05
VIOLET = "6a5a9c"


def box(h: House, half: float, y: tuple, code: str, paint: str, holes: dict | None = None, origin: float = 0.0) -> None:
    """Four walls round the up axis, `half` m out."""
    for facing in ("south", "east", "north", "west"):
        cut = (holes or {}).get(facing, [])
        place = half if facing in ("south", "east") else -half
        if facing in ("south", "north"):
            wall(h, (-half, half), y, (place, 0), code, paint, cut, facing=facing, origin=origin)
        else:
            wall(h, (place, 0), y, (-half, half), code, paint, cut, facing=facing, origin=origin)


def ring_course(h: House, half: float, y: tuple, out: float, code: str = LIMESTONE, bevel: float = 0.014, inside: float = 0.05) -> None:
    course(h, (-half, half), (-half, half), y, out, code, bevel=bevel, inside=inside)


def ticks(h: House, up: float, z: float, r: float, long: tuple, wide: tuple) -> None:
    """A dial's twelve marks, flat on a south face at `z`; every third longer and wider (the second of `long` and `wide`)."""
    bm = bmesh.new()
    for j in range(12):
        q, k = math.radians(30 * j), 1 if j % 3 == 0 else 0
        way, side = (math.sin(q), math.cos(q)), (math.cos(q), -math.sin(q))
        spots = [(r, -1), (r - long[k], -1), (r - long[k], 1), (r, 1)]
        f = bm.faces.new([bm.verts.new(at(way[0] * d + side[0] * e * wide[k], up + way[1] * d + side[1] * e * wide[k], z)) for d, e in spots])
        f.normal_update()
        if f.normal.dot(at(0, 0, 1)) < 0:
            f.normal_flip()
    h.add(bm, IRON, "plain")


# ---------------------------------------------------------------- the clock tower
def clock_tower() -> tuple:
    """The clock tower on the Circle: a limestone shaft on a round stone bench, four cream dials under little gables, an open
    belfry with a bronze bell, a copper cap. Its eight hands are HourHand<i> and MinuteHand<i>, each with its origin on the
    tower's axis at the dials' height, face i looking out along +z turned i x 90 degrees, pointing at twelve (ClockHands)."""
    h = House("clock-tower", seed=31)
    # ---- the round bench
    drum(h, 0, 0, [(1.14, 0.0), (1.14, 0.42)], STONE, "block", sides=20)
    h.lathe((0, 0.4, 0), [(1.18, 0), (1.24, 0.02), (1.24, 0.09), (1.2, 0.12), (0.7, 0.12)], LIMESTONE, "plaster", sides=20, soft=35)
    h.lathe((0, 0.0, 0), [(1.23, 0), (1.23, 0.08), (1.16, 0.11)], LIMESTONE, "plaster", sides=20, soft=35)
    # ---- the base, with a teal door on the south
    low, top = 0.5, 1.98
    box(h, 0.76, (low, top), STONE, "block", {"south": [(-0.3, 0.3, low, 1.72)]}, origin=low)
    ring_course(h, 0.76, (low, low + 0.12), 0.043)
    ring_course(h, 0.76, (top - 0.02, top + 0.09), 0.09, bevel=0.02, inside=0.24)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for k in range(4):
                long = 0.26 if k % 2 else 0.17
                quoin(h, sx * 0.76, sz * 0.76, sx, sz, (low + 0.13 + 0.33 * k, low + 0.44 + 0.33 * k), (long, 0.43 - long), 0.025, shade(LIMESTONE, 1.05 - 0.05 * (k % 2)), 0.0)
    with h._placed(0.0, 0.76, "south"):
        h.span((-0.28, 0.28), (low, 1.42), (-0.1, -0.05), TEAL, "batten", drop="nb", along=at(0, 1, 0))
        h._pane((-0.28, 0.28), (1.42, 1.44), -0.06, "hall", arch=True)
        h.arch((0, 1.44), 0.27, 0.42, -0.08, 0.05, LIMESTONE, "plaster", sides=9)
        for way in (-1, 1):
            h.span(tuple(sorted((way * 0.27, way * 0.42))), (low, 1.45), (-0.08, 0.05), LIMESTONE, "plaster", bevel=0.012, drop="nb")
            h.rod((0, 1.44, -0.05), (way * 0.19, 1.63, -0.05), 0.012, TEAL, "trim", square=True)
        for u in (0.72, 1.2):
            h.span((-0.28, 0.12), (u, u + 0.05), (-0.055, -0.035), IRON, "metal", drop="n")
        h.rod((0, 1.42, -0.05), (0, 1.7, -0.05), 0.012, TEAL, "trim", square=True)
        h.lathe((0.2, 0.96, -0.05), [(0.024, 0), (0.024, 0.03), (0.0, 0.05)], BRASS, "metal", sides=6, axis="south")
        h.plate([(-0.05, 1.68), (0.05, 1.68), (0.08, 1.93), (-0.08, 1.93)], 0, 0.08, LIMESTONE, "plaster", bevel=0.01)
        h.span((-0.36, 0.36), (low, low + 0.06), (0.0, 0.2), LIMESTONE, "plaster", bevel=0.012, drop="nb")
    for way in (-1, 1):
        lantern(h, way * 0.57, 1.5, 0.785, 0.8)
        lamplight(h, way * 0.57, 1.48, 0.98, 0.36)
    pool(h, 0.0, 0.535, 0.98, (0.75, 0.22))
    # ---- the shaft: a slit window in every side, long and short stones up the corners
    s0, s1, half = top + 0.09, 4.32, 0.6
    slit = [(-0.13, 0.13, 2.62, 3.5)]
    box(h, half, (s0, s1), STONE, "block", {f: slit for f in ("south", "east", "north", "west")}, origin=s0)
    ring_course(h, half, (s0 - 0.02, s0 + 0.1), 0.05)
    for f in ("south", "east", "north", "west"):
        place = half if f in ("south", "east") else -half
        with h._placed(0.0, place, f):
            h._pane((-0.13, 0.13), (2.62, 3.37), -0.06, "lamp", arch=True)
            h.arch((0, 3.37), 0.12, 0.24, -0.08, 0.045, LIMESTONE, "plaster", sides=7)
            for way in (-1, 1):
                h.span(tuple(sorted((way * 0.12, way * 0.2))), (2.62, 3.38), (-0.08, 0.035), LIMESTONE, "plaster", drop="nb")
            h.span((-0.13, 0.13), (2.98, 3.01), (-0.06, -0.035), CREAM, drop="new")
            h.span((-0.26, 0.26), (2.52, 2.625), (-0.08, 0.09), LIMESTONE, "plaster", bevel=0.014, drop="n")
    for sx in (-1, 1):
        for sz in (-1, 1):
            for k in range(6):
                long = 0.24 if k % 2 else 0.15
                quoin(h, sx * half, sz * half, sx, sz, (s0 + 0.11 + 0.31 * k, s0 + 0.4 + 0.31 * k), (long, 0.39 - long), 0.024, shade(LIMESTONE, 1.05 - 0.05 * (k % 2)), 0.0)
    # ---- the clock stage, carried out on corbels
    c0, c1, stage = 4.3, 5.72, 0.7
    for k in range(4):
        with h.turned(90.0 * k):
            for j in range(5):
                a = -0.52 + 0.26 * j
                h.span((a - 0.055, a + 0.055), (4.1, 4.3), (half - 0.01, stage + 0.02), LIMESTONE, "plaster", drop="nt")
    ring_course(h, stage, (4.28, 4.42), 0.05, bevel=0.02, inside=0.12)
    box(h, stage, (4.4, c1), STONE, "block", origin=4.4)
    for sx in (-1, 1):
        for sz in (-1, 1):
            quoin(h, sx * stage, sz * stage, sx, sz, (4.43, c1 - 0.02), (0.14, 0.14), 0.03, shade(LIMESTONE, 1.04))
    for k in range(4):
        with h.turned(90.0 * k):
            z = stage
            h.arch((0, DIAL_Y), 0.45, 0.56, z - 0.01, z + 0.1, GOLD, "metal", sides=16, end=2 * math.pi)
            h.lathe((0, DIAL_Y, z), [(0.46, 0), (0.46, 0.045)], "f7ecd0", "plaster", sides=16, axis="south")
            ticks(h, DIAL_Y, z + 0.05, 0.43, (0.055, 0.1), (0.011, 0.018))
            h.lathe((0, DIAL_Y, z + 0.093), [(0.04, 0), (0.03, 0.02), (0.0, 0.024)], GOLD, "metal", sides=8, axis="south")
            ember(h, (0, DIAL_Y, z + 0.056), (0.44, 0.44), "8a4a12", "c87420", sides=14, slot=BEAM, middle="b8661a")
    ring_course(h, stage, (c1 - 0.02, c1 + 0.1), 0.07, bevel=0.018, inside=0.1)
    ring_course(h, stage, (c1 + 0.1, c1 + 0.19), 0.14, bevel=0.018, inside=0.2)
    # ---- the belfry: four corner piers, round arches between them, the bell
    b0, b1, bel = c1 + 0.19, 6.78, 0.58
    h.span((-0.66, 0.66), (b0 - 0.04, b0), (-0.66, 0.66), "c8b894", "plaster", drop="nsewb")
    for sx in (-1, 1):
        for sz in (-1, 1):
            h.span(tuple(sorted((sx * bel, sx * (bel - 0.2)))), (b0, b1), tuple(sorted((sz * bel, sz * (bel - 0.2)))), STONE, "block", drop="tb", origin=b0)
            h.span(tuple(sorted((sx * (bel + 0.03), sx * (bel - 0.23)))), (b0, b0 + 0.09), tuple(sorted((sz * (bel + 0.03), sz * (bel - 0.23)))), LIMESTONE, "plaster", bevel=0.012, drop="b")
            h.span(tuple(sorted((sx * (bel + 0.03), sx * (bel - 0.23)))), (b1 - 0.42, b1 - 0.34), tuple(sorted((sz * (bel + 0.03), sz * (bel - 0.23)))), LIMESTONE, "plaster", bevel=0.012)
    for k in range(4):
        with h.turned(90.0 * k):
            ring = [(0.38 * math.cos(math.pi * j / 8), b1 - 0.36 + 0.34 * math.sin(math.pi * j / 8)) for j in range(9)]
            h.plate([(0.4, b1 - 0.36), (0.4, b1), (-0.4, b1), (-0.4, b1 - 0.36), *reversed(ring)], bel - 0.16, bel - 0.01, LIMESTONE, "plaster", back=True)
            for (u, v) in ((0.08, 0.11), (0.25, 0.29)):
                h.span((-0.38, 0.38), (b0 + u, b0 + v), (bel - 0.1, bel - 0.06), IRON, "metal", drop="ew")
            for j in range(5):
                a = -0.3 + 0.15 * j
                h.rod((a, b0 + 0.02, bel - 0.08), (a, b0 + 0.27, bel - 0.08), 0.01, IRON, "metal", sides=3)
    h.span((-0.5, 0.5), (b1 - 0.03, b1), (-0.5, 0.5), "bfe0dc", "batten", drop="nsewt")
    h.rod((-0.4, b1 - 0.16, 0), (0.4, b1 - 0.16, 0), 0.04, WOOD_DARK, "grain", square=True)
    h.lathe((0, b0 + 0.36, 0), [(0.3, 0), (0.28, 0.05), (0.21, 0.14), (0.18, 0.32), (0.12, 0.39), (0.04, 0.42), (0.04, 0.48)], "c98f3a", "metal", sides=12, soft=50)
    h.lathe((0, b0 + 0.28, 0), [(0.0, 0), (0.05, 0.03), (0.05, 0.08), (0.02, 0.1)], IRON, "metal", sides=6)
    h.lamp(0, b0 + 0.45, 0, 0.5)
    ring_course(h, bel, (b1 - 0.02, b1 + 0.1), 0.06, bevel=0.016, inside=0.3)
    ring_course(h, bel, (b1 + 0.1, b1 + 0.19), 0.15, bevel=0.018, inside=0.4)
    # ---- the copper cap
    cap = [(0.76, 0.0), (0.74, 0.06), (0.5, 0.28), (0.32, 0.62), (0.13, 1.02), (0.05, 1.14)]
    h.lathe((0, b1 + 0.18, 0), [(r * math.sqrt(2), u) for r, u in cap], COPPER, "metal", sides=4, soft=20)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        for (r0, u0), (r1, u1) in zip(cap[1:], cap[2:]):
            f = math.sqrt(2)
            h.rod((r0 * f * math.sin(a), b1 + 0.18 + u0, r0 * f * math.cos(a)), (r1 * f * math.sin(a), b1 + 0.18 + u1, r1 * f * math.cos(a)), 0.025, shade(COPPER, 1.18), "metal", sides=4)
    h.lathe((0, b1 + 1.28, 0), [(0.05, 0), (0.1, 0.05), (0.1, 0.12), (0.03, 0.18), (0.02, 0.24), (0.0, 0.42)], GOLD, "metal", sides=8)
    # ---- flowers in the bench's ring, a plaque
    for turn, kind in ((-45.0, "daisy"), (45.0, "autumn")):
        with h.turned(turn):
            pot(h, 0.0, 1.0, 0.52, 0.72, "b8654a", kind)
    # ---- the hands
    parts = {}
    for i in range(4):
        for j, (kind, long, wide, out) in enumerate((("HourHand", 0.26, 0.045, 0.764), ("MinuteHand", 0.37, 0.03, 0.779))):
            h.part = 2 + 2 * i + j
            parts[h.part] = ("%s%d" % (kind, i), (0.0, DIAL_Y, 0.0))
            with h.turned(90.0 * i):
                h.plate([(-wide * 0.5, DIAL_Y - 0.07), (wide * 0.5, DIAL_Y - 0.07), (wide * 0.8, DIAL_Y + long * 0.6), (0.0, DIAL_Y + long), (-wide * 0.8, DIAL_Y + long * 0.6)], out, out + 0.012, IRON, "metal")
    h.part = 0
    return h, parts


# ---------------------------------------------------------------- the depot
def depot() -> tuple:
    """The little station: red brick under one wide roof on curved brackets, a gable with a clock on both sides, a bay for the
    ticket clerk on the railway side and the waiting-room doors towards the town."""
    h = House("depot", seed=44)
    hx, hz = 2.92, 1.22
    base, eave, rx, rz = 0.42, 2.78, 3.84, 2.3
    windows = [(f, a, 0.78, 1.05, 1.86, k, True) for f in ("south", "north") for a, k in ((-2.15, "books"), (2.15, "plant"))]
    windows += [("east", 0.0, 0.86, 1.05, 1.86, "cafe", True), ("west", 0.0, 0.86, 1.05, 1.86, "lamp", True)]
    windows += [("north", -1.12, 0.56, 1.05, 1.86, "cafe", False), ("north", 1.12, 0.56, 1.05, 1.86, "lamp", False)]

    def cut(facing: str) -> list:
        return [(a - w / 2, a + w / 2, u, v + (w / 2 if arch else 0.0)) for f, a, w, u, v, _k, arch in windows if f == facing]
    # ---- the walls
    wall(h, (-hx, hx), (base, eave + 0.1), (hz, 0), BRICK, "brick", cut("south"), origin=0.0)
    wall(h, (-hx, hx), (base, eave + 0.1), (-hz, 0), BRICK, "brick", cut("north"), facing="north", origin=0.0)
    wall(h, (hx, 0), (base, eave + 0.1), (-hz, hz), BRICK, "brick", cut("east"), facing="east", origin=0.0)
    wall(h, (-hx, 0), (base, eave + 0.1), (-hz, hz), BRICK, "brick", cut("west"), facing="west", origin=0.0)
    o = 0.07
    for facing, run, place in (("south", (-hx - o, hx + o), hz + o), ("north", (-hx - o, hx + o), -hz - o)):
        wall(h, run, (0.0, base), (place, 0), STONE, "block", facing=facing)
    for way, facing in ((1, "east"), (-1, "west")):
        wall(h, (way * (hx + o), 0), (0.0, base), (-hz - o, hz + o), STONE, "block", facing=facing)
    course(h, (-hx, hx), (-hz, hz), (base - 0.03, base + 0.06), o + 0.02, LIMESTONE)
    course(h, (-hx, hx), (-hz, hz), (2.42, 2.52), 0.045, TEAL, "trim")
    for sx in (-1, 1):
        for sz in (-1, 1):
            for k in range(6):
                long = 0.3 if k % 2 else 0.18
                quoin(h, sx * hx, sz * hz, sx, sz, (base + 0.07 + 0.32 * k, base + 0.37 + 0.32 * k), (long, 0.48 - long), 0.03, shade(LIMESTONE, 1.03 - 0.05 * (k % 2)), 0.0)
    for f, a, w, u, v, kind, arch in windows:
        place = {"south": hz, "north": -hz, "east": hx, "west": -hx}[f]
        stone_window(h, f, a, place, w, (u, v + (0.0 if arch else 0.28)), kind, arch, frame=TEAL if arch else CREAM, sash=CREAM, bars=(1, 1), key=False, brick=0.2)
    # ---- the wide roof on its brackets, a ridge, a chimney
    line = [(0.0, eave - 0.03), (0.55, eave + 0.17), (2.26, eave + 1.34)]
    hip_roof(h, (-rx, rx), (-rz, rz), line, "8a5146", thick=0.11, under="b9d8d2")
    top = eave + 1.34
    h.rod((-rx + 2.2, top + 0.13, 0), (rx - 2.2, top + 0.13, 0), 0.035, "7a463c", "grain", square=True, wide=0.09)
    for way in (-1, 1):
        h.lathe((way * (rx - 2.24), top + 0.08, 0), [(0.1, 0), (0.1, 0.08), (0.04, 0.12), (0.08, 0.2), (0.0, 0.34)], COPPER, "metal", sides=8)
    for side in (1, -1):
        for a in (-2.62, -1.6, 1.6, 2.62):
            z0, z1 = side * hz, side * (hz + 0.86)
            h.rod((a, 2.6, z0), (a, 2.7, z1), 0.045, TEAL_DEEP, "trim", square=True, wide=0.04)
            pts = [(1.86, 0.0), (2.08, 0.1), (2.38, 0.36), (2.62, 0.72)]
            for (u0, d0), (u1, d1) in zip(pts, pts[1:]):
                h.rod((a, u0, z0 + side * (d0 + 0.02)), (a, u1, z0 + side * (d1 + 0.02)), 0.038, TEAL_DEEP, "trim", square=True, wide=0.035)
            h.span((a - 0.075, a + 0.075), (1.74, 1.88), tuple(sorted((z0, z0 + side * 0.1))), LIMESTONE, "plaster")
    for way in (-1, 1):
        for z in (-0.85, 0.85):
            h.rod((way * hx, 2.6, z), (way * (hx + 0.74), 2.7, z), 0.045, TEAL_DEEP, "trim", square=True, wide=0.04)
            pts = [(1.86, 0.0), (2.08, 0.1), (2.38, 0.36), (2.62, 0.62)]
            for (u0, d0), (u1, d1) in zip(pts, pts[1:]):
                h.rod((way * (hx + d0 + 0.02), u0, z), (way * (hx + d1 + 0.02), u1, z), 0.038, TEAL_DEEP, "trim", square=True, wide=0.035)
    h.span((1.5, 1.98), (3.3, 4.5), (-0.62, -0.14), BRICK_DEEP, "brick", drop="b", origin=0.0)
    h.span((1.44, 2.04), (4.36, 4.44), (-0.68, -0.08), ARCH, "plaster", bevel=0.014)
    h.span((1.41, 2.07), (4.48, 4.57), (-0.71, -0.05), LIMESTONE, "plaster", bevel=0.014)
    # ---- a gable with the station clock over each long side
    for turn in (0.0, 180.0):
        with h.turned(turn):
            g0, g1, gz = eave - 0.02, 3.86, 1.72
            h.plate([(-0.92, g0), (0.92, g0), (0.92, g0 + 0.2), (0.0, g1 - 0.02), (-0.92, g0 + 0.2)], gz - 0.12, gz, "f3e6c8", "plaster")
            for way in (-1, 1):
                h.slope((0.35, gz + 0.36), [(0.0, g1), (way * 1.12, g0 + 0.09)], "8a5146", "shingle", 0.09, along="z", lip=False, under="b9d8d2", steps=2)
                h.rod((way * 0.42, 3.36, gz + 0.02), (way * 0.76, 2.98, gz + 0.02), 0.03, TEAL_DEEP, "trim", square=True)
            h.fascia([(0.0, g1), (1.14, g0 + 0.08)], 0.11, gz + 0.32, gz + 0.38, TEAL, low=0.05)
            h.rod((0, g1 + 0.1, 0.35), (0, g1 + 0.1, gz + 0.38), 0.03, "7a463c", "grain", square=True, wide=0.07)
            h.span((-0.95, 0.95), (g0 - 0.06, g0 + 0.05), (gz - 0.14, gz + 0.06), TEAL, "trim", bevel=0.014, drop="n")
            cy = 3.3
            h.arch((0, cy), 0.25, 0.32, gz - 0.01, gz + 0.07, GOLD, "metal", sides=12, end=2 * math.pi)
            h.lathe((0, cy, gz), [(0.26, 0), (0.26, 0.03)], "fbf2da", "plaster", sides=16, axis="south")
            ticks(h, cy, gz + 0.034, 0.235, (0.03, 0.055), (0.006, 0.01))
            h.plate([(-0.012, cy - 0.03), (0.012, cy - 0.03), (0.006, cy + 0.19), (-0.006, cy + 0.19)], gz + 0.034, gz + 0.042, IRON, "metal")
            h.plate([(-0.02, cy - 0.012), (0.11, cy + 0.05), (0.1, cy + 0.07), (-0.03, cy + 0.012)], gz + 0.034, gz + 0.044, IRON, "metal")
            h.sign("Depot", (0.0, 2.58, hz + 0.06), 1.5, 0.34, TEAL_DEEP, "ffe6a6", GOLD, deep=0.05, size=0.29)
    # ---- the doors: a glazed pair towards the town, the ticket window on the railway side
    for turn, ticket in ((180.0, False), (0.0, True)):
        with h.turned(turn):
            z = hz
            for way in (-1, 1):
                h.span(tuple(sorted((way * 0.56, way * 0.7))), (0.0, 2.24), (z - 0.02, z + 0.11), LIMESTONE, "plaster", drop="nb")
            h.span((-0.76, 0.76), (2.18, 2.38), (z - 0.02, z + 0.13), LIMESTONE, "plaster", bevel=0.014, drop="n")
            if ticket:
                h.span((-0.56, 0.56), (0.0, 1.02), (z, z + 0.095), TEAL_DEEP, "batten", drop="nb", along=at(0, 1, 0))
                h.span((-0.66, 0.66), (1.0, 1.07), (z, z + 0.3), WOOD, "grain", bevel=0.014, drop="n")
                with h._placed(0.0, z + 0.08, "south"):
                    h._pane((-0.56, 0.56), (1.07, 2.18), 0.0, "hall")
                    for k in range(1, 4):
                        h.span((-0.56 + 0.28 * k - 0.014, -0.56 + 0.28 * k + 0.014), (1.07, 2.18), (0.0, 0.02), BRASS, "metal", drop="ntb")
                    h.span((-0.56, 0.56), (1.76, 1.8), (0.0, 0.022), BRASS, "metal", drop="new")
                h.sign("Tickets", (0.0, 1.98, z + 0.1), 0.74, 0.22, TEAL_DEEP, "ffe6a6", GOLD, deep=0.03, size=0.17)
                h.lathe((0.42, 1.07, z + 0.2), [(0.055, 0), (0.05, 0.03), (0.02, 0.055), (0.0, 0.07)], BRASS, "metal", sides=8)
            else:
                for way in (-1, 1):
                    with h._placed(way * 0.28, z + 0.08, "south"):
                        h._pane((-0.2, 0.2), (0.92, 1.96), 0.0, "cafe", flip=way > 0)
                        h.span((-0.276, 0.276), (0.0, 0.92), (-0.06, 0.02), TEAL, drop="nb")
                        h.span((-0.17, 0.17), (0.2, 0.76), (0.02, 0.034), shade(TEAL, 1.14), bevel=0.012, drop="n")
                        for (a, b) in ((-0.276, -0.19), (0.19, 0.276)):
                            h.span((a, b), (0.92, 2.2), (-0.06, 0.02), TEAL, drop="nb")
                        h.span((-0.19, 0.19), (1.94, 2.2), (-0.06, 0.02), TEAL, drop="new")
                        h.span((-0.19, 0.19), (1.42, 1.45), (0.0, 0.016), TEAL, drop="new")
                        h.lathe((-way * 0.22, 1.02, 0.02), [(0.014, 0), (0.026, 0.03), (0.0, 0.05)], BRASS, "metal", sides=6, axis="south")
                h.span((-0.8, 0.8), (0.0, 0.07), (z, z + 0.42), LIMESTONE, "plaster", bevel=0.014, drop="nb")
            for way in (-1, 1):
                if not ticket:
                    lantern(h, way * 0.77, 1.9, z + 0.03, 0.8)
                    lamplight(h, way * 0.77, 1.88, z + 0.23, 0.36)
            if not ticket:
                pool(h, 0.0, 0.085, z + 0.24, (0.8, 0.24))
    # ---- a bench and the board on the town side, trunks on the other
    with h.turned(180.0):
        for way in (-1, 1):
            z = hz + 0.3
            for k in range(3):
                h.span((way * 1.95 - 0.5, way * 1.95 + 0.5), (0.45, 0.485), (z - 0.17 + 0.12 * k, z - 0.06 + 0.12 * k), shade(WOOD, 1.0 + 0.06 * k), "grain")
            for k in range(2):
                h.span((way * 1.95 - 0.5, way * 1.95 + 0.5), (0.62 + 0.14 * k, 0.73 + 0.14 * k), (z - 0.22, z - 0.195), shade(WOOD, 1.05), "grain")
            for ax in (way * 1.95 - 0.42, way * 1.95 + 0.42):
                for zz in (z - 0.18, z + 0.16):
                    h.rod((ax, 0.0, zz), (ax, 0.88 if zz < z else 0.46, zz - (0.03 if zz < z else 0)), 0.024, IRON, "metal", square=True)
    for (x, u, w, tall, d, code) in ((2.05, 0.0, 0.6, 0.38, 0.34, "8a4f36"), (2.1, 0.38, 0.46, 0.24, 0.28, TEAL_DEEP)):
        z = hz + 0.12
        h.span((x - w / 2, x + w / 2), (u, u + tall), (z, z + d), code, "grain", bevel=0.018, drop="b")
        for dx in (-w * 0.3, w * 0.3):
            h.span((x + dx - 0.024, x + dx + 0.024), (u, u + tall + 0.006), (z - 0.005, z + d + 0.006), "c89a5c", "grain", drop="b")
    h.span((-2.62, -1.68), (0.42, 0.98), (hz + 0.02, hz + 0.09), WOOD, "grain", bevel=0.014, drop="n")
    h.span((-2.57, -1.73), (0.47, 0.93), (hz + 0.086, hz + 0.096), COAL_BLACK, "plaster", drop="newtb")
    h.words("Trains:", (-2.15, 0.8, hz + 0.096), 0.17, "fff4dc", 0.7)
    h.words("on time!", (-2.15, 0.6, hz + 0.096), 0.17, "fff4dc", 0.7)
    # ---- what grows
    for way in (-1, 1):
        h.tufts((-hz, hz), way * (hx + 0.1), along="z", way=way, kinds=("tuft", "hosta", "autumn"), gap=0.24, size=(0.16, 0.26))
        for z, kind in ((-0.8, "hydrangea"), (0.0, "bush"), (0.8, "autumn")):
            h.bush((way * (hx + 0.17), -0.02, z), 0.2, kind, cards=4, half="w" if way > 0 else "e")
        h.tufts((-hx, -0.8), way * (hz + 0.1), along="x", way=way, kinds=("tuft", "hosta"), gap=0.28, size=(0.14, 0.24))
        h.tufts((0.8, hx), way * (hz + 0.1), along="x", way=way, kinds=("tuft", "hosta"), gap=0.28, size=(0.14, 0.24))
    pipe(h, hx - 0.42, -hz - 0.1, (0.0, 2.7), code=TEAL_DEEP, facing="north", back=0.1)
    return h, {}


# ---------------------------------------------------------------- the Star Dome
def star_dome() -> tuple:
    """The planetarium on the crest: a round limestone hall with gold stars and porthole windows, a white dome of plates with
    its violet slit open to the sky, a columned porch, a brass telescope by the door."""
    h = House("star-dome", seed=52)
    r, up = 3.34, 2.5
    drum(h, 0, 0, [(3.56, 0.0), (3.56, 0.36)], STONE, "block", sides=28)
    h.lathe((0, 0.34, 0), [(3.56, 0), (3.58, 0.03), (3.52, 0.1), (r, 0.12)], LIMESTONE, "plaster", sides=28, soft=35)
    drum(h, 0, 0, [(r, 0.4), (r, up)], "fbf2e0", "block", sides=28)
    for u, out, tall in ((up - 0.42, 0.045, 0.07), (up - 0.02, 0.08, 0.12), (up + 0.1, 0.17, 0.1)):
        h.lathe((0, u, 0), [(r + out - 0.02, 0), (r + out, 0.02), (r + out, tall - 0.02), (r + out - 0.02, tall), (r - 0.2, tall)], LIMESTONE, "plaster", sides=28, soft=35)
    for k in range(28):                                                     # blocks under the cornice
        a = 360.0 * (k + 0.5) / 28
        with h.turned(a):
            h.span((-0.07, 0.07), (up - 0.17, up - 0.02), (r - 0.03, r + 0.06), LIMESTONE, "plaster", drop="ntb")
    # Portholes, piers and gold stars round the wall.
    step = 360.0 / 14
    for k in range(14):
        a = step * k
        if k == 0:
            continue
        with h.turned(a):
            z = r * math.cos(math.pi / 28)
            if k % 2:
                h.round_window(0.0, z, 1.36, 0.36, ("hall", "lamp", "books")[k % 3], frame="f0c25c", sides=14)
            else:
                pts = [(0.17 if j % 2 == 0 else 0.07) for j in range(10)]
                h.plate([(p * math.sin(math.pi * j / 5), 1.36 + p * math.cos(math.pi * j / 5)) for j, p in enumerate(pts)], z - 0.03, z + 0.035, "f4c050", "metal", bevel=0.01)
                for sx, u, s in ((-0.24, 1.72, 0.06), (0.26, 1.02, 0.05)):
                    h.plate([(sx + (s if j % 2 == 0 else s * 0.42) * math.sin(math.pi * j / 4), u + (s if j % 2 == 0 else s * 0.42) * math.cos(math.pi * j / 4)) for j in range(8)], z - 0.03, z + 0.025, "f4c050", "metal")
    # ---- the dome: white plates with raised seams, a violet lined slit running over its top from the front
    base, dr, high = up + 0.2, 3.24, 2.5
    n = 9
    prof = [(dr * math.cos(math.pi / 2 * k / n), high * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    prof[-1] = (0.0, high)
    h.lathe((0, base, 0), prof, "f1efec", "metal", sides=28, soft=60)
    h.lathe((0, base, 0), [(dr + 0.07, 0), (dr + 0.07, 0.1), (dr - 0.05, 0.13)], VIOLET, "metal", sides=28, soft=35)
    for k in range(14):
        a = 2 * math.pi * (k + 0.5) / 14
        if abs(math.sin(a)) < 0.25:
            continue
        for (r0, u0), (r1, u1) in zip(prof[:-1], prof[1:-1]):
            h.rod((r0 * math.sin(a), base + u0 + 0.008, r0 * math.cos(a)), (r1 * math.sin(a), base + u1 + 0.008, r1 * math.cos(a)), 0.022, "dcdbe2", "metal", sides=3)
    h.lathe((0, base + high * math.sin(math.radians(20)), 0), [(dr * math.cos(math.radians(20)) + 0.02, 0), (dr * math.cos(math.radians(20)) + 0.0, 0.05)], "dcdbe2", "metal", sides=28)
    slit = [(dr * math.cos(t), high * math.sin(t)) for t in (math.radians(12 + 118 * k / 14) for k in range(15))]
    wide = 0.42
    for (z0, u0), (z1, u1) in zip(slit, slit[1:]):
        bm = bmesh.new()
        lift = 0.05
        q = [bm.verts.new(at(x, base + u + lift, z)) for x, u, z in ((-wide, u0, z0), (wide, u0, z0), (wide, u1, z1), (-wide, u1, z1))]
        bm.faces.new(q)
        bm.normal_update()
        for f in bm.faces:
            if f.normal.z < 0:
                f.normal_flip()
        h.add(bm, "4a3c86", "metal")
        for sx in (-1, 1):
            h.rod((sx * (wide + 0.05), base + u0 + 0.06, z0), (sx * (wide + 0.05), base + u1 + 0.06, z1), 0.08, "8a78c4", "metal", square=True, wide=0.055)
    shine(h, [(base + u + 0.056, z) for z, u in slit], wide, "6a3cc8")
    for z, u in (slit[0], slit[-1]):
        h.span((-wide - 0.1, wide + 0.1), (base + u - 0.03, base + u + 0.12), (z - 0.05, z + 0.05), "8a78c4", "metal", bevel=0.014)
    rng = random.Random(5)
    for k in range(9):                                                      # stars seen in the slit
        z, u = slit[1 + k]
        x, s = rng.uniform(-0.28, 0.28), rng.uniform(0.035, 0.06)
        slope = math.degrees(math.atan2(u * dr * dr, z * high * high)) if abs(z) > 1e-3 else 90.0
        with h.moved(x, base + u + 0.065, z), h.tilted(slope, (0, 0, 0)):
            h.plate([((s if j % 2 == 0 else s * 0.4) * math.sin(math.pi * j / 4), (s if j % 2 == 0 else s * 0.4) * math.cos(math.pi * j / 4)) for j in range(8)], 0.0, 0.006, "fff0b8", "plain")
    ember(h, (0, 5.95, 0.4), (1.5, 1.4), "000000", "4a2a9c", sides=12, slot=BEAM, middle="24145a")
    # ---- the porch: two columns, a small gable with a star, violet doors
    z0, z1 = 3.1, 4.36
    h.span((-1.0, 1.0), (0.0, 0.1), (z0, 4.52), "ddceb0", "block", bevel=0.014, drop="bn")
    for way in (-1, 1):
        wall(h, (way * 0.86, 0), (0.0, 2.24), (z0, 4.0), "fbf2e0", "block", facing="east" if way > 0 else "west")
        x = way * 0.8
        h.span((x - 0.15, x + 0.15), (0.1, 0.24), (z1 - 0.15, z1 + 0.15), LIMESTONE, "plaster", bevel=0.014, drop="b")
        h.lathe((x, 0.24, z1), [(0.13, 0), (0.135, 0.04), (0.105, 0.08), (0.105, 0.7), (0.09, 1.76), (0.115, 1.8), (0.115, 1.84)], "fdf8ec", "trim", sides=12, soft=50)
        h.span((x - 0.14, x + 0.14), (2.08, 2.2), (z1 - 0.14, z1 + 0.14), LIMESTONE, "plaster", bevel=0.014, drop="t")
        h.span(tuple(sorted((way * 0.52, way * 0.86))), (0.0, 2.24), (3.9, 4.0), "fbf2e0", "block", drop="nb" + ("e" if way > 0 else "w"), origin=0.0)
        h.span(tuple(sorted((way * 0.5, way * 0.62))), (0.1, 2.02), (3.96, 4.05), "f4c050", "trim", bevel=0.012, drop="nb")
    h.span((-0.52, 0.52), (1.98, 2.24), (3.9, 4.0), "fbf2e0", "block", drop="n", origin=0.0)
    h.span((-0.62, 0.62), (1.98, 2.08), (3.96, 4.06), "f4c050", "trim", bevel=0.012, drop="n")
    for way in (-1, 1):
        with h._placed(way * 0.25, 3.94, "south"):
            h.span((-0.245, 0.245), (0.1, 1.98), (-0.05, 0.0), "6a55a8", "trim", drop="nb", along=at(0, 1, 0))
            h.span((-0.17, 0.17), (0.22, 0.86), (0.0, 0.014), "8470c0", "trim", bevel=0.012, drop="n")
            h._pane((-0.17, 0.17), (1.0, 1.84), 0.003, "hall")
            h.span((-0.17, 0.17), (1.4, 1.43), (0.002, 0.016), "8470c0", drop="new")
            for (a, b) in ((-0.2, -0.17), (0.17, 0.2)):
                h.span((a, b), (0.98, 1.86), (0.0, 0.018), "8470c0", drop="n")
            h.lathe((-way * 0.2, 0.93, 0.0), [(0.014, 0), (0.028, 0.03), (0.0, 0.05)], BRASS, "metal", sides=6, axis="south")
    h.span((-1.02, 1.02), (2.2, 2.44), (z0, 4.52), "fdf8ec", "trim", bevel=0.016, drop="nt")
    for way in (-1, 1):
        h.slope((z0, 4.6), [(0.0, 2.98), (way * 1.12, 2.42)], VIOLET, "shingle", 0.08, along="z", lip=False, under="efe6d2", steps=2)
    h.plate([(-0.98, 2.42), (0.98, 2.42), (0.0, 2.95)], 4.34, 4.44, "fbf2e0", "plaster")
    h.fascia([(0.0, 2.98), (1.13, 2.41)], 0.1, 4.55, 4.61, "fdf8ec", low=0.05)
    h.plate([((0.15 if j % 2 == 0 else 0.062) * math.sin(math.pi * j / 5), 2.65 + (0.15 if j % 2 == 0 else 0.062) * math.cos(math.pi * j / 5)) for j in range(10)], 4.44, 4.48, "f4c050", "metal", bevel=0.01)
    h.words("Star Dome", (0.0, 2.32, 4.52), 0.21, "6a55a8", 1.3)
    for way in (-1, 1):
        lantern(h, way * 0.72, 1.62, 4.02, 0.72)
        lamplight(h, way * 0.72, 1.6, 4.2, 0.32)
    pool(h, 0.0, 0.11, 4.25, (0.6, 0.25))
    # ---- the telescope on its plinth, by the door
    h.span((1.52, 2.08), (0.0, 0.16), (4.02, 4.55), LIMESTONE, "plaster", bevel=0.02, drop="b")
    h.span((1.6, 2.0), (0.16, 0.82), (4.1, 4.5), STONE, "block", bevel=0.016, drop="b")
    h.span((1.55, 2.05), (0.8, 0.9), (4.05, 4.55), LIMESTONE, "plaster", bevel=0.018)
    h.rod((1.8, 0.9, 4.3), (1.8, 1.16, 4.3), 0.045, IRON, "metal", sides=8)
    a, b = (1.42, 0.98, 4.3), (2.2, 1.5, 4.3)
    way = [b[i] - a[i] for i in range(3)]
    for t0, t1, rr, code in ((0.0, 0.1, 0.05, IRON), (0.08, 0.5, 0.075, BRASS), (0.46, 0.94, 0.1, "e8b858"), (0.9, 1.0, 0.115, IRON)):
        h.rod(tuple(a[i] + way[i] * t0 for i in range(3)), tuple(a[i] + way[i] * t1 for i in range(3)), rr, code, "metal", sides=10)
    # ---- what grows round the foot
    for k in range(40):
        q = math.radians(9.0 * k + rng.uniform(-3, 3))
        if abs(math.sin(q)) < 0.4 and math.cos(q) > 0:
            continue
        s = rng.uniform(0.18, 0.32)
        h.leaf(rng.choice(("tuft", "hosta", "fern", "lavender", "tuft")), (3.58 * math.sin(q), s * 0.45, 3.58 * math.cos(q)), s * 1.15, s, math.degrees(q) + rng.uniform(-20, 20), -6)
    for q, kind in ((52, "hydrangea"), (118, "bush"), (160, "lavender"), (205, "bush2"), (250, "hydrangea"), (305, "bush")):
        t = math.radians(q)
        h.bush((3.5 * math.sin(t), -0.02, 3.5 * math.cos(t)), 0.26, kind, cards=5)
    return h, {}


def shine(h: House, line: list, half: float, code: str) -> None:
    """Light standing on a band that runs along `line` [(up, south)...], seen at night only."""
    bm = bmesh.new()
    rows = [[bm.verts.new(at(x, u, z)) for x in (-half, half)] for u, z in line]
    for p, q in zip(rows, rows[1:]):
        bm.faces.new((p[0], p[1], q[1], q[0]))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    h.add(bm, code, slot=BEAM, uv=lambda _f, _l: (0.5, 0.5))


BUILDERS = {"clock-tower": clock_tower, "depot": depot, "star-dome": star_dome}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--quick", action="store_true", help="a rough bake, to look at shapes")
    p.add_argument("--blend-dir", default="", help="taken for build_all.sh's sake; nothing is written there")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    over = []
    for name, build in BUILDERS.items():
        if a.only and name not in a.only.split(","):
            continue
        fresh()
        h, parts = build()
        warm_panes(h)
        corner = 0
        for count, slot in zip(h.faces, h.slots):
            if slot == LEAVES_SLOT:
                for q in h.points[corner:corner + count]:
                    q.z = max(q.z, -0.04)
            corner += count
        lo, hi = h.bounds()
        print("HOUSE-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        total = h.export(a.out, name, samples=8 if a.quick else 64, size=512 if a.quick else 1024, lights=True, pieces=parts)
        if total > BUDGET:
            over.append("%s %d > %d" % (name, total, BUDGET))
    if over:
        raise SystemExit("OVER BUDGET: " + "; ".join(over))


if __name__ == "__main__":
    main()
