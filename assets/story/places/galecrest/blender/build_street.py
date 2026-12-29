"""Builds Galecrest's old theatre and its little train station out of house_kit's painted parts, as
assets/story/places/galecrest/models/{theatre,depot}.glb with their baked shade and night light.

Run from the repo root (headless Blender, or bpy as a package):
  python3 assets/story/places/galecrest/blender/build_street.py [--only theatre,depot] [--quick]

Nobody goes in: they are landmarks. Each stays inside its outline (BOUNDS): the theatre's shadow is drawn by
town-shadows.glb from plain shapes that stand where its block, roof, columns, marquee and sign do (build_landmarks.py).
"""

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_houses import BRASS, CREAM, CYAN, GOLD, INK, OUT, PINK, STONE, EAST_RED, WEST_BLUE, WOOD, WOOD_DARK, dentils, quoins, street_window  # noqa: E402
from street_kit import IRON, Street, arc  # noqa: E402
from house_kit import GLOW, at, fresh, pane_uv, shade  # noqa: E402
from build_hearth_houses import lantern, pot  # noqa: E402

BUDGET = (3000, 14000)
## How far each may reach: x from, x to, highest, z from, z to.
BOUNDS = {"theatre": (-4.21, 4.21, 8.41, -1.51, 2.76), "depot": (-3.52, 3.52, 4.75, -2.39, 1.99)}
VIOLET = "5b4b9a"


def star(r: float, x: float = 0.0, y: float = 0.0, points: int = 5, inner: float = 0.42) -> list:
    return [(x + r * (1 if k % 2 == 0 else inner) * math.sin(math.pi * k / points), y + r * (1 if k % 2 == 0 else inner) * math.cos(math.pi * k / points)) for k in range(points * 2)]


# ====================================================================== the theatre
def theatre() -> Street:
    """The town's old show house: a cream stone front with four columns under a red-roofed brick house, a lit marquee, an
    upright sign with a star on top, two poster cases."""
    h = Street("Body", seed=91)
    cream, cream2, red = "f3e6c6", "fbf3df", "a03c3c"
    hx, back, front, top = 4.0, -1.26, 1.25, 6.95
    brick = "ffe0c8"
    # ---- brick sides and back, a stone front
    ring = [(-hx, back), (-hx, front), (hx, front), (hx, back)]
    h.sweep([(-hx, front - 0.3), (-hx, back), (hx, back), (hx, front - 0.3)][::-1], [(0.08, 0.0), (0.08, 0.36), (0.04, 0.42), (0.0, 0.43)], "f0e6d6", "block")
    for s in (-1, 1):
        windows = [(-0.35, 0.62, 5.0, 6.0, "lamp"), (-0.35, 0.62, 2.2, 3.2, "books")]
        h.wall((s * hx, 0), (0.43, top), (back, front), brick, "brick", [(a - w / 2, a + w / 2, y0, y1) for a, w, y0, y1, _k in windows], facing="east" if s > 0 else "west")
        for a, w, y0, y1, kind in windows:
            street_window(h, a, s * hx, w, (y0, y1), kind, "east" if s > 0 else "west", frame=red)
    backs = [(-2.2, 0.8, 4.4, 5.4, "books"), (0.0, 0.8, 4.4, 5.4, "lamp"), (2.2, 0.8, 4.4, 5.4, "plant")]
    h.wall((-hx, hx), (0.43, top), (back, 0), "f0d2bd", "brick", [(a - w / 2, a + w / 2, y0, y1) for a, w, y0, y1, _k in backs], facing="north", gable=8.05)
    for a, w, y0, y1, kind in backs:
        street_window(h, a, back, w, (y0, y1), kind, "north", frame=red, key=False)
    ups = [(x, 0.62) for x in (-2.75, -1.12, 1.12, 2.75)]
    doors = (-1.8, 0.0, 1.8)
    h.wall((-hx, hx), (0.0, top), (front, 0), cream, "plain", [(x - w / 2, x + w / 2, 5.52, 6.3 + w / 2) for x, w in ups] + [(x - 0.56, x + 0.56, 0.0, 2.8) for x in doors], reveal=0.1)
    h.plate([(-hx, top), (hx, top), (0.0, 8.05)], front - 0.2, front, cream, "plain")
    # Courses cut into the stone under the beam.
    for k in range(6):
        y = 0.62 + k * 0.72
        for a, b in ((-hx + 0.2, -2.42), (-1.2, -0.6), (0.6, 1.2), (2.42, hx - 0.2)):
            h.span((a, b), (y - 0.012, y + 0.012), (front, front + 0.004), shade(cream, 0.78), "plain", drop="nsewtb".replace("s", ""))
    quoins(h, [(-hx, back + 1), (-hx, back), (-hx + 1, back)][::-1], (0.46, top - 0.4), "ecdcb8")
    quoins(h, [(hx, back + 1), (hx, back), (hx - 1, back)], (0.46, top - 0.4), "ecdcb8")
    for s in (-1, 1):                                                  # giant pilasters at the front's corners
        a, b = sorted((s * (hx - 0.42), s * (hx + 0.06)))
        h.span((a, b), (0.0, 0.5), (front - 0.42, front + 0.13), shade(cream, 0.94), "plain", bevel=0.02, drop="nb")
        h.span((a + 0.04, b - 0.04 if s < 0 else b - 0.03), (0.5, 6.5), (front - 0.38, front + 0.09), cream2, "plain", bevel=0.016, drop="ntb")
        h.span((a + 0.11, b - 0.11), (0.9, 6.1), (front + 0.09, front + 0.098), shade(cream, 0.9), "plain", bevel=0.004, drop="n")
        h.span((a, b), (6.42, 6.55), (front - 0.4, front + 0.13), cream2, bevel=0.018, drop="n")
    # ---- the cornice, the pediment with its star, the red roof
    h.sweep([(-hx - 0.02, back), (-hx - 0.02, front + 0.06), (hx + 0.02, front + 0.06), (hx + 0.02, back)], [(0.0, 6.55), (0.05, 6.57), (0.05, 6.72), (0.12, 6.8), (0.12, 6.92), (0.16, 6.95), (0.16, 7.03), (0.0, 7.06)], cream2, "trim")
    dentils(h, (-hx + 0.08, hx - 0.08), (6.6, 6.73), (front + 0.1, front + 0.18), 22, cream2, 0.06)
    line = [(0.0, 8.06), (4.13, 7.0)]
    for way in (1, -1):
        h.slope((back - 0.16, front + 0.14), [(way * o, u) for o, u in line], red, "shingle", 0.1, along="z", under="cdb48c", steps=2)
    h.fascia(line, 0.1, front + 0.1, front + 0.19, cream2, low=0.09)
    h.fascia(line, 0.1, back - 0.19, back - 0.12, cream2, low=0.06)
    h.ridge((back - 0.17, front + 0.16), 0.0, 8.2, shade(red, 0.9), along="z")
    for s in (-1, 1):
        h.plate([(s * 1.35 + x, 7.33 + y) for x, y in star(0.2)], front, front + 0.04, "f7a838", "plaster", bevel=0.008)
        h.lathe((s * 2.35, 7.2, front), [(0.12, 0.0), (0.12, 0.03), (0.07, 0.045)], "f7a838", "metal", sides=10, axis="south")
    # ---- the arched windows upstairs, with little iron balconies
    for x, w in ups:
        h.window(x, front, w, (5.52, 6.3), "lamp" if abs(x) > 2 else "plant", frame=cream2, sash="8a3040", head="arch", bars=(1, 1), casing=0.07, sill=False, deep=0.1, flip=x > 0)
        h.arch((x, 6.3), w / 2, w / 2 + 0.17, front - 0.09, front + 0.03, cream2, "plain", sides=9)
        h.span((x - 0.46, x + 0.46), (5.36, 5.45), (front - 0.03, front + 0.22), cream2, bevel=0.02, drop="n")
        for k in range(7):
            a = x - 0.42 + 0.14 * k
            h.rod((a, 5.45, front + 0.19), (a, 5.75, front + 0.19), 0.011, IRON, "metal", sides=3)
        h.rod((x - 0.44, 5.76, front + 0.19), (x + 0.44, 5.76, front + 0.19), 0.02, IRON, "metal", sides=4)
    # ---- four round columns, and the beam they carry
    cz = front + 0.5
    for x in (-2.7, -0.9, 0.9, 2.7):
        h.span((x - 0.29, x + 0.29), (0.0, 0.22), (cz - 0.29, cz + 0.29), shade(cream, 0.95), "plain", bevel=0.02, drop="b")
        h.lathe((x, 0.22, cz), [(0.28, 0.0), (0.29, 0.06), (0.24, 0.1), (0.255, 0.16), (0.225, 0.2), (0.215, 1.6), (0.185, 4.24), (0.21, 4.28), (0.19, 4.33), (0.27, 4.45)], cream2, "plain", sides=16, soft=55)
        h.span((x - 0.29, x + 0.29), (4.67, 4.79), (cz - 0.29, cz + 0.29), cream2, bevel=0.018)
    beam = [(-3.22, front), (-3.22, cz + 0.3), (3.22, cz + 0.3), (3.22, front)]
    h.sweep(beam, [(-0.5, 4.78), (0.0, 4.78), (0.0, 4.92), (0.03, 4.93), (0.03, 5.06), (0.1, 5.12), (0.1, 5.2), (0.0, 5.23), (-0.7, 5.27)], cream2, "trim")
    h.span((-3.0, 3.0), (5.2, 5.24), (front, cz + 0.1), "b9a98a", "plaster", drop="nsewb")
    h.span((-3.1, 3.1), (4.76, 4.79), (front, cz + 0.1), "8f9ec9", "plaster", drop="nsewt")
    # ---- three pairs of doors, glass over them, a red carpet, a ticket window
    for x in doors:
        z = front - 0.09
        h.span((x - 0.56, x + 0.56), (0.0, 2.32), (z - 0.05, z), "8a2f42", "trim", drop="nb", along=at(0, 1, 0))
        for s in (-1, 1):
            a, b = sorted((x + s * 0.02, x + s * 0.54))
            h.span((a, b), (0.02, 2.28), (z, z + 0.03), "9c3548", "trim", bevel=0.01, drop="nb", along=at(0, 1, 0))
            h.span((a + 0.08, b - 0.08), (0.2, 0.72), (z + 0.03, z + 0.04), "7a2738", "trim", bevel=0.008, drop="n")
            with h.moved((a + b) / 2, 0, z + 0.03):
                h._pane((-0.17, 0.17), (0.9, 2.08), 0.004, "hall")
            h.span((a + 0.07, b - 0.07), (0.05, 0.14), (z + 0.03, z + 0.036), BRASS, "metal", drop="n")
            h.tube([(x + s * 0.07, 0.86, z + 0.03), (x + s * 0.07, 0.88, z + 0.075), (x + s * 0.07, 1.42, z + 0.075), (x + s * 0.07, 1.44, z + 0.03)], 0.014, BRASS, sides=5, paint="metal")
        h.span((x - 0.56, x + 0.56), (2.32, 2.4), (z - 0.04, z + 0.05), cream2, bevel=0.01, drop="n")
        with h._placed(x, z, "south"):
            h._pane((-0.56, 0.56), (2.4, 2.8), 0.0, "cafe")
        for a, b, c, d in ((x - 0.68, x - 0.56, 0.0, 2.92), (x + 0.56, x + 0.68, 0.0, 2.92)):
            h.span((a, b), (c, d), (front - 0.09, front + 0.06), cream2, bevel=0.014, drop="nb")
        h.span((x - 0.72, x + 0.72), (2.8, 2.94), (front - 0.09, front + 0.09), cream2, bevel=0.018, drop="n")
    h.span((-0.55, 0.55), (0.0, 0.014), (front - 0.08, front + 1.42), "b0303c", "plaster", drop="b")
    for s in (-1, 1):
        h.span(tuple(sorted((s * 0.46, s * 0.5))), (0.014, 0.017), (front - 0.08, front + 1.4), "f0c060", "plain", drop="nsewb")
    # ---- the marquee: a lit letter board in a violet and brass box, bulbs, cyan tubes, lamps under it
    mx, mz0, mz1, m0, m1 = 2.8, front + 0.62, front + 1.4, 3.1, 4.24
    h.span((-mx, mx), (m0 + 0.09, m1 - 0.09), (mz0, mz1 - 0.05), VIOLET, "plaster", bevel=0.02, drop="t")
    for y0, y1 in ((m0, m0 + 0.12), (m1 - 0.12, m1)):
        h.span((-mx - 0.06, mx + 0.06), (y0, y1), (mz0 - 0.03, mz1), "f7a838", "metal", bevel=0.02)
    h.span((-mx + 0.02, mx - 0.02), (m0 + 0.12, m1 - 0.12), (mz1 - 0.05, mz1 - 0.02), "3d3278", "plaster", drop="n")
    with h.neon("b98236", 0.12):
        h.flat([(-mx + 0.24, m0 + 0.27), (mx - 0.24, m0 + 0.27), (mx - 0.24, m1 - 0.27), (-mx + 0.24, m1 - 0.27)], mz1 - 0.015, "fdf3dc", "plain")
    h.words("TONIGHT:", (0.0, 3.84, mz1 - 0.018), 0.21, "2a2440", 2.0)
    with h.neon("d81464", 0.2):
        h.words("THE STORM SONG", (0.0, 3.54, mz1 - 0.018), 0.38, "c81f66", 4.7)
    n = 26
    h.bulbs([(-mx + 0.12 + (2 * mx - 0.24) * k / (n - 1), y, mz1 - 0.02) for k in range(n) for y in (m0 + 0.2, m1 - 0.2)], 0.034)
    h.bulbs([(s * (mx - 0.12), m0 + 0.2 + (m1 - m0 - 0.4) * k / 4, mz1 - 0.02) for s in (-1, 1) for k in range(1, 4)], 0.034)
    with h.neon(CYAN, 0.7):
        for y in (m0 - 0.02, m1 + 0.02):
            h.tube([(-mx - 0.03, y, mz0 + 0.1), (-mx - 0.03, y, mz1 + 0.01), (mx + 0.03, y, mz1 + 0.01), (mx + 0.03, y, mz0 + 0.1)], 0.026, "7fdcff", sides=4)
    for s in (-1, 1):                                                  # its two ends
        with h._placed((mz0 + mz1) / 2, s * mx, "east" if s > 0 else "west"):
            with h.neon("ff2478", 0.4):
                h.plate(star(0.26, 0.0, (m0 + m1) / 2), 0.0, 0.03, "ff86b8", "plain")
        h.rod((s * 2.6, m1, mz1 - 0.12), (s * 2.6, 5.1, front + 0.72), 0.024, IRON, "metal")
    h.bulbs([(x, m0 - 0.0, z) for x in (-2.3, -1.38, -0.46, 0.46, 1.38, 2.3) for z in (mz0 + 0.18, mz1 - 0.2)], 0.05, facing="down")
    for x in (-1.8, 0.0, 1.8):
        h.lamp(x, m0 - 0.16, (mz0 + mz1) / 2 - 0.15, 0.9)
    # ---- the upright sign: THEATER in pink on violet, bulbs up its sides, a star on top
    vz, vw, v0, v1 = front + 0.42, 0.52, 5.3, 7.86
    shape = [(-vw, v0 + 0.16), (-vw + 0.16, v0), (vw - 0.16, v0), (vw, v0 + 0.16), (vw, v1 - 0.18), (vw - 0.2, v1), (-vw + 0.2, v1), (-vw, v1 - 0.18)]
    h.plate(shape, vz - 0.12, vz + 0.02, "f7a838", "metal", bevel=0.02, back=True)
    h.plate([(x * 0.84, (v0 + v1) / 2 + (y - (v0 + v1) / 2) * 0.955) for x, y in shape], vz + 0.02, vz + 0.035, "42347c", "plaster")
    with h.neon("ff2f92", 0.5):
        for k, letter in enumerate("THEATER"):
            h.words(letter, (0.0, v1 - 0.33 - k * 0.325, vz + 0.036), 0.33, "ff9cc8", 0.42)
        for s in (-1, 1):
            h.tube([(s * 0.35, v0 + 0.16, vz + 0.045), (s * 0.35, v1 - 0.18, vz + 0.045)], 0.014, "ff86b8", sides=4)
    h.bulbs([(s * (vw - 0.055), v0 + 0.24 + (v1 - v0 - 0.5) * k / 8, vz + 0.022) for s in (-1, 1) for k in range(9)], 0.034)
    for y in (5.5, 6.9):
        h.span((-0.05, 0.05), (y - 0.05, y + 0.05), (front, vz - 0.1), IRON, "metal")
    with h.neon(GOLD, 0.7):
        h.plate(star(0.34, 0.0, 8.03), vz - 0.07, vz + 0.02, "ffd06a", "plain", bevel=0.02, back=True)
    # ---- two poster cases, each with a titan's shape: Zaplet and Gustling
    for s, code, zap in ((-1, "ffe24a", True), (1, "9fd8f0", False)):
        x = s * 3.2 + s * 0.0
        z = front + 0.0
        h.span((x - 0.44, x + 0.44), (0.86, 2.44), (z, z + 0.09), BRASS, "metal", bevel=0.02, drop="n")
        h.flat([(x - 0.36, 0.94), (x + 0.36, 0.94), (x + 0.36, 2.14), (x - 0.36, 2.14)], z + 0.093, code, "plain")
        h.flat([(x - 0.36, 2.16), (x + 0.36, 2.16), (x + 0.36, 2.36), (x - 0.36, 2.36)], z + 0.093, "2a2440", "plain")
        with h.neon("ffc861", 0.3):
            h.words("NOW", (x, 2.26, z + 0.09), 0.16, "fff2d0", 0.5)
        y = 1.5
        if zap:
            h.flat([(x + 0.2 * math.cos(math.pi * k / 7), y + 0.2 * math.sin(math.pi * k / 7)) for k in range(14)], z + 0.097, "2a2440", "plain")
            for e in (-1, 1):
                h.flat([(x + e * 0.06, y + 0.17), (x + e * 0.2, y + 0.42), (x + e * 0.17, y + 0.08)], z + 0.098, "2a2440", "plain")
                h.disc(x + e * 0.07, y + 0.04, z + 0.099, 0.028, code, 6, "plain")
            h.flat([(x + 0.15, y - 0.1), (x + 0.3, y + 0.02), (x + 0.23, y + 0.03), (x + 0.33, y + 0.2), (x + 0.15, y + 0.05), (x + 0.21, y + 0.03)], z + 0.098, "2a2440", "plain")
        else:
            h.flat([(x + 0.2 * math.cos(math.pi * k / 7), y + 0.13 * math.sin(math.pi * k / 7)) for k in range(14)], z + 0.097, "24507a", "plain")
            for e in (-1, 1):
                h.flat([(x + e * 0.1, y + 0.04), (x + e * 0.34, y + 0.3), (x + e * 0.3, y + 0.06), (x + e * 0.16, y - 0.06)], z + 0.098, "24507a", "plain")
                h.disc(x + e * 0.06, y + 0.03, z + 0.099, 0.026, code, 6, "plain")
        for k in range(3):
            h.flat([(x - 0.26 + 0.05 * k, 1.04 + k * 0.07), (x + 0.26 - 0.05 * k, 1.04 + k * 0.07), (x + 0.26 - 0.05 * k, 1.07 + k * 0.07), (x - 0.26 + 0.05 * k, 1.07 + k * 0.07)], z + 0.097, "2a2440", "plain")
        h.gooseneck(x, 2.52, z, IRON, out=0.32, size=0.9)
    # ---- the sides and the back
    h.tube([(hx - 0.5, top, back - 0.07), (hx - 0.5, 0.12, back - 0.07), (hx - 0.5, 0.06, back - 0.12)], 0.05, "7d8790", sides=6, paint="metal")
    with h._placed(0.0, back, "north"):
        h.span((-0.75, 0.75), (0.0, 2.3), (0.0, 0.05), cream2, bevel=0.014, drop="nb")
        for s in (-1, 1):
            a, b = sorted((s * 0.02, s * 0.62))
            h.span((a, b), (0.02, 2.16), (0.05, 0.085), "8a2f42", "trim", bevel=0.012, drop="nb", along=at(0, 1, 0))
        h.words("STAGE DOOR", (0.0, 2.48, 0.0), 0.2, "f6e8c8", 1.4)
    h.tufts((-hx, hx), back - 0.1, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.36, size=(0.14, 0.24))
    for s in (-1, 1):
        h.tufts((back, front - 0.5), s * (hx + 0.1), along="z", way=s, kinds=("tuft", "hosta", "lavender"), gap=0.28, size=(0.16, 0.26))
        pot(h, s * 3.82, front + 0.36, 0.0, 0.95, "8a2f42", "geranium", cards=5)
    return h


# ====================================================================== the depot
def depot() -> Street:
    """The little train station: sand boards on a stone foot, a wide brown hipped roof on brackets, a canopy over the
    platform to the north, its name on the roof for the street and under the eaves for the trains."""
    h = Street("Body", seed=66)
    sand, dark, roof, green, trim = "eec27e", "8f5a38", "8a5640", "3f7a62", "f3e4c2"
    hx, hz, wall = 3.1, 1.42, 2.86
    # ---- walls: boards over a darker wainscot, on stone
    ring = [(-hx, -hz), (-hx, hz), (hx, hz), (hx, -hz)]
    h.sweep(ring, [(0.1, 0.0), (0.1, 0.24), (0.06, 0.3), (0.0, 0.31)], "f0e6d6", "stone", closed=True)
    south = [(-2.3, 0.8, 1.28, 2.2, "lamp"), (0.62, 0.86, 1.34, 2.06, "hall"), (2.3, 0.8, 1.28, 2.2, "cafe")]
    north = [(-2.3, 0.8, 1.28, 2.2, "books"), (2.3, 0.8, 1.28, 2.2, "plant")]
    ends = [(0.0, 0.8, 1.28, 2.2, "lamp")]

    def holes(windows: list) -> list:
        return [(round(a - w / 2, 3), round(a + w / 2, 3), y0, y1) for a, w, y0, y1, _k in windows]
    for facing, run, place, windows in (("south", (-hx, hx), hz, south), ("north", (-hx, hx), -hz, north), ("east", (-hz, hz), hx, ends), ("west", (-hz, hz), -hx, ends)):
        flat = facing in ("south", "north")
        for y, code, paint, cut in (((0.3, 1.06), dark, "batten", []), ((1.06, wall), sand, "batten", holes(windows))):
            h.wall(run if flat else (place, 0), y, (place, 0) if flat else run, code, paint, cut, facing=facing)
        with h._placed(0.0, place, facing):
            h.span((run[0] - 0.03, run[1] + 0.03), (1.02, 1.1), (0.0, 0.05), trim, bevel=0.012, drop="n")
            h.span((run[0] - 0.03, run[1] + 0.03), (wall - 0.2, wall), (0.0, 0.045), trim, drop="n")
        for a, w, y0, y1, kind in windows:
            h.window(a, place, w, (y0, y1), kind, facing=facing, frame=trim, sash=green, bars=(1, 1), casing=0.075, head="cap", box="geranium" if facing == "south" and abs(a) > 2 else "", shutters="")
    for x in (-hx, hx):
        for z in (-hz, hz):
            h.span((x - 0.07, x + 0.07), (0.3, wall), (z - 0.07, z + 0.07), trim, bevel=0.014, drop="tb")
    # ---- the hipped roof, its eaves kicked out on brackets
    out = 0.38
    line = [(out, 2.78), (out - 0.34, 2.92), (-0.5, 3.42), (-hz + 0.03, 3.98)]
    h.sweep(ring, [(o, u + 0.1) for o, u in line], roof, "shingle", closed=True, square=True, soft=30)
    h.sweep(ring, [(-0.1, 2.86), (out - 0.34, 2.82), (out, 2.7), (out, 2.88)][1:], shade(roof, 0.75), "grain", closed=True)
    h.sweep(ring, [(out, 2.7), (0.0, 2.84)], "d9b98a", "grain", closed=True)
    h.ridge((-hx + hz - 0.05, hx - hz + 0.05), 0.0, 4.14, shade(roof, 0.9), along="x")
    for sx in (-1, 1):
        for sz in (-1, 1):
            pts = [(sx * (hx + o), u + 0.115, sz * (hz + o)) for o, u in line]
            h.tube(pts, 0.05, shade(roof, 0.88), sides=4, paint="grain")
        h.lathe((sx * (hx - hz), 4.1, 0.0), [(0.1, 0), (0.05, 0.05), (0.09, 0.14), (0.05, 0.22), (0.0, 0.4)], "f7a838", "metal", sides=8)
    for x in (-2.95, -1.55, -0.14, 1.36, 2.95):
        h.bracket(x, 2.84, hz + 0.02, 0.32, 0.42, 0.07, green)
        h.bracket(x, 2.84, -hz - 0.02, 0.32, 0.42, 0.07, green, "north")
    for z in (-0.95, 0.95):
        h.bracket(z, 2.84, hx + 0.02, 0.32, 0.42, 0.07, green, "east")
        h.bracket(z, 2.84, -hx - 0.02, 0.32, 0.42, 0.07, green, "west")
    cx, cz = 1.75, -0.45                                               # the chimney
    h.span((cx - 0.21, cx + 0.21), (3.3, 4.44), (cz - 0.21, cz + 0.21), "ffffff", "brick", drop="tb")
    h.span((cx - 0.26, cx + 0.26), (4.3, 4.46), (cz - 0.26, cz + 0.26), "ffffff", "brick", bevel=0.014)
    h.lathe((cx, 4.46, cz), [(0.1, 0), (0.08, 0.16), (0.1, 0.18), (0.1, 0.22), (0.06, 0.22)], "cf7a50", "plaster", sides=8, soft=35)
    # ---- the name on the roof, tilted to the street's camera, bulbs round it
    with h.moved(0.0, 3.86, 0.86), h.tilted(24, (0, 0, 0)):
        h.span((-1.15, 1.15), (-0.31, 0.31), (-0.03, 0.05), BRASS, "metal", bevel=0.02)
        h.span((-1.07, 1.07), (-0.23, 0.23), (0.045, 0.056), "24407c", "plaster", drop="nsewtb".replace("s", ""))
        with h.neon("ffc24a", 0.6):
            h.words("DEPOT", (0.0, 0.0, 0.055), 0.4, "ffe9b8", 1.8)
        h.bulbs([(-1.11 + 2.22 * k / 9, s * 0.27, 0.05) for k in range(10) for s in (-1, 1)], 0.026)
    for x in (-0.85, 0.85):
        h.rod((x, 3.3, 0.78), (x, 3.72, 0.84), 0.028, IRON, "metal")
        h.rod((x, 3.75, 0.86), (x, 3.72, 0.35), 0.02, IRON, "metal")
    # ---- the street side: green double doors, a ticket window, the board, lamps
    dx = -0.86
    for zw, facing, x in ((hz, "south", dx), (-hz, "north", 0.0)):
        with h._placed(x, zw, facing):
            h.span((-0.62, 0.62), (0.0, 2.38), (0.0, 0.05), trim, bevel=0.014, drop="nb")
            for s in (-1, 1):
                a, b = sorted((s * 0.015, s * 0.52))
                h.span((a, b), (0.03, 2.2), (0.05, 0.085), green, "trim", bevel=0.01, drop="nb", along=at(0, 1, 0))
                h.span((a + 0.08, b - 0.08), (0.24, 0.92), (0.085, 0.097), shade(green, 0.86), bevel=0.01, drop="n")
                h._pane((a + 0.08, b - 0.08), (1.08, 2.06), 0.088, "hall")
                h.span((a + 0.08, b - 0.08), (1.55, 1.585), (0.088, 0.1), green, drop="new")
                h.ball((s * 0.075, 1.0, 0.11), 0.028, BRASS, "metal", sides=6)
            h.span((-0.68, 0.68), (2.36, 2.46), (0.0, 0.1), trim, bevel=0.018, drop="n")
            for s in (-0.85, 0.85):
                lantern(h, s, 1.92, 0.0, 0.95)
    tx = 0.62
    h.span((tx - 0.6, tx + 0.6), (1.14, 1.2), (hz, hz + 0.26), WOOD, "grain", bevel=0.012, drop="n")
    for k in range(5):
        h.rod((tx - 0.32 + k * 0.16, 1.34, hz + 0.01), (tx - 0.32 + k * 0.16, 1.86, hz + 0.01), 0.011, BRASS, "metal", sides=4)
    h.span((tx - 0.46, tx + 0.46), (2.22, 2.44), (hz + 0.0, hz + 0.05), "24407c", "plaster", bevel=0.012, drop="n")
    h.words("TICKETS", (tx, 2.33, hz + 0.05), 0.15, "ffe9b8", 0.78)
    # ---- the platform and its canopy to the north
    pz, far = -hz, -2.3
    n = 24
    for k in range(n):
        a = -3.2 + k * 6.4 / n
        h.span((a + 0.004, a + 6.4 / n - 0.004), (0.1, 0.18), (far - 0.04, pz), shade("b08a62", h.rng.uniform(0.88, 1.08)), "grain", drop="sb", along=at(0, 0, 1))
    h.span((-3.2, 3.2), (0.0, 0.1), (far - 0.0, pz), "e6dcc8", "stone", drop="tsb")
    h.slope((-3.3, 3.3), [(pz + 0.02, 2.95), (far - 0.05, 2.7)], roof, "shingle", 0.07, along="x", under="e2cfa4", lip=False)
    h.span((-3.3, 3.3), (2.56, 2.74), (far - 0.06, far - 0.02), trim, "trim", drop="t")
    for k in range(22):
        x = -3.3 + 6.6 * (k + 0.5) / 22
        h.plate([(x - 0.13, 2.57), (x - 0.13, 2.5), (x, 2.42), (x + 0.13, 2.5), (x + 0.13, 2.57)], far - 0.055, far - 0.03, trim, back=True)
    for x in (-2.9, -0.98, 0.98, 2.9):
        h.lathe((x, 0.18, far + 0.12), [(0.1, 0), (0.1, 0.08), (0.055, 0.14), (0.05, 1.0), (0.07, 1.04), (0.045, 1.1), (0.042, 2.3), (0.08, 2.4)], green, "metal", sides=8)
        for s in (-1, 1):
            if abs(x + s * 0.4) < 3.2:
                h.tube([(x + s * 0.02, 2.05, far + 0.12), (x + s * 0.1, 2.3, far + 0.12), (x + s * 0.24, 2.46, far + 0.12), (x + s * 0.42, 2.54, far + 0.12)], 0.02, green, sides=4, paint="metal")
    for x in (-1.94, 0.0, 1.94):                                       # hanging lamps
        h.rod((x, 2.45, -1.86), (x, 2.75, -1.86), 0.012, IRON, "metal", sides=4)
        h.lathe((x, 2.33, -1.86), [(0.17, 0), (0.12, 0.07), (0.04, 0.12), (0.03, 0.16)], green, "metal", sides=10, soft=30)
        h.lathe((x, 2.28, -1.86), [(0.0, 0.0), (0.06, 0.02), (0.06, 0.06)], "ffffff", slot=GLOW, sides=6, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
        h.lamp(x, 2.2, -1.86, 0.8)
    with h._placed(0.0, -hz, "north"):
        h.span((-0.95, 0.95), (2.5, 2.76), (0.0, 0.06), "24407c", "plaster", bevel=0.014, drop="n")
        h.words("GALECREST", (0.0, 2.63, 0.06), 0.2, "ffe9b8", 1.6)
        for s in (-1, 1):                                              # benches against the wall
            x = s * 1.5
            for z in (0.12, 0.24, 0.36):
                h.span((x - 0.42, x + 0.42), (0.58, 0.61), (z - 0.05, z + 0.05), WOOD, "grain")
            for y in (0.72, 0.86):
                h.span((x - 0.42, x + 0.42), (y, y + 0.09), (0.03, 0.055), WOOD, "grain", drop="n")
            for a in (x - 0.36, x + 0.36):
                h.rod((a, 0.18, 0.08), (a, 0.58, 0.08), 0.02, IRON, "metal", sides=4)
                h.rod((a, 0.18, 0.36), (a, 0.58, 0.34), 0.02, IRON, "metal", sides=4)
    # ---- trunks by the door, a barrow of milk cans, flowers
    for x, y, w, d, t, code in ((-1.86, 0.0, 0.52, 0.34, 0.34, "7c4a86"), (-1.82, 0.34, 0.42, 0.28, 0.24, "d98a3c")):
        h.span((x - w / 2, x + w / 2), (y, y + t), (hz + 0.12, hz + 0.12 + d), code, "plaster", bevel=0.02)
        for s in (0.22, 0.78):
            m = x - w / 2 + w * s
            h.span((m - 0.02, m + 0.02), (y, y + t + 0.004), (hz + 0.116, hz + 0.124 + d), shade(code, 0.6), "grain")
    for x in (1.42, 1.72):
        h.lathe((x, 0.0, hz + 0.3), [(0.12, 0), (0.12, 0.3), (0.07, 0.4), (0.07, 0.46), (0.095, 0.48), (0.095, 0.52), (0.0, 0.54)], "c3ccd4", "metal", sides=10, soft=35)
    h.tufts((-hx, hx), hz + 0.16, along="x", way=1, kinds=("tuft", "hosta", "lavender"), gap=0.42, size=(0.14, 0.22))
    for s in (-1, 1):
        h.tufts((-hz, hz), s * (hx + 0.17), along="z", way=s, kinds=("tuft", "hosta", "daisy"), gap=0.26, size=(0.16, 0.28))
    h.bush((-hx - 0.12, -0.03, 0.7), 0.18, "hydrangea", cards=4, half="e")
    h.bush((hx + 0.12, -0.03, -0.6), 0.18, "bush2", cards=4, half="w")
    return h


BUILDERS = {"theatre": theatre, "depot": depot}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=OUT)
    p.add_argument("--only", default="")
    p.add_argument("--quick", action="store_true", help="a rough bake, to look at shapes")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    wrong = []
    for name, build in BUILDERS.items():
        if a.only and name not in a.only.split(","):
            continue
        fresh()
        h = build()
        x0, x1, high, z0, z1 = BOUNDS[name]
        for q, slot in ((q, s) for n, s in zip(_starts(h), h.slots) for q in h.points[n[0]:n[1]]):
            if slot == 2:                                              # leaves stay inside the outline
                q.x, q.y = min(max(q.x, x0), x1), min(max(q.y, -z1), -z0)
            q.z = max(q.z, -0.05)
        lo, hi = h.bounds()
        print("HOUSE-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        if lo[0] < x0 or hi[0] > x1 or hi[1] > high or lo[2] < z0 or hi[2] > z1:
            wrong.append("%s is outside its outline" % name)
        total = h.export(a.out, name, None, samples=8 if a.quick else 64, size=512 if a.quick else 1024)
        if not BUDGET[0] <= total <= BUDGET[1]:
            wrong.append("%s has %d triangles, outside %s" % (name, total, BUDGET))
    if wrong:
        raise SystemExit("build_street: " + "; ".join(wrong))


def _starts(h: Street) -> list:
    out, at_ = [], 0
    for n in h.faces:
        out.append((at_, at_ + n))
        at_ += n
    return out


if __name__ == "__main__":
    main()
