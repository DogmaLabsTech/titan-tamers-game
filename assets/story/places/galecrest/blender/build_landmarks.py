"""Galecrest's landmarks and backdrops, in headless Blender.

Run from the repo root:
  blender -b --factory-startup -P assets/story/places/galecrest/blender/build_landmarks.py -- [names...]
Writes assets/story/places/galecrest/models/<name>.glb.

Landmarks (gale-sign, theatre, depot, guitar-statue, windpump, cave-knoll) have their origin on the
ground at the spot gale_layout.gd gives, their front to +z (south). Backdrops (grandstand, track-bank,
rail-yard, hill-houses, ridge) are built in the place's own coordinates (origin = the place's origin), so
the game sets them at (0, 0, 0). Parts that turn are their own meshes with their origin on their axle:
the windpump's "Wheel" (turns about z) and the ridge's "Rotor1".."Rotor5" (turn about z).
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mathutils as mu  # noqa: E402
import bmesh  # noqa: E402
import bpy  # noqa: E402
from bkit import COSTS, ROOT, C, Part, at, export, hip_roof, reset  # noqa: E402

OUT = os.path.join(ROOT, "assets", "story", "places", "galecrest", "models")

STEEL = C("8a929c")
STEEL_DARK = C("5c636c")
INK = C("1d1d22")
CHALK = C("f4f1ea")
BRASS = C("f2c14e")
BULB = C("ffc04a")
# Deep neon: pale ones clip to white when they glow at night.
CYAN = C("12c4ff")
PINK = C("ff2a8c")
VIOLET = C("5b4b8a")
WEST_BLUE = C("2f5d9e")
EAST_RED = C("c8402f")
CREAM = C("e8dcc2")
CREAM_DARK = C("d6cbb2")
LIME = C("efe3c6")
GRANITE = C("c8c4bc")
GRANITE_DARK = C("9a968e")
BRICK = C("a5523b")
WOOD = C("7a5236")
WOOD_DARK = C("5a3a26")
GLASS = C("ffb03c")
GLASS_DARK = C("3a4a5a")
BARK = C("5a4030")
HALL = C("1a1412")
GRASS = C("6f9a4e")
GRASS_LIGHT = C("7fae58")
NEON_BLUE = C("2468ff")
NEON_RED = C("ff2a1c")
# How high the sign arch's board starts (m): low enough that the word does not hide
# under the screen's top buttons.
BOARD_FOOT = 3.3
# The race bowl floodlight masts on the track bank: x, the z of each, the lamp head's height and tilt down.
FLOOD_X = 21.0
FLOOD_Z = (-12.0, -1.0, 10.0)
FLOOD_H = 9.0
FLOOD_TILT = math.radians(35)
# The floodlight cones' colour at the lamp and at the ground (added light, so dim colours: a soft haze).
BEAM_TOP = (0.55, 0.52, 0.42)
BEAM_FOOT = (0.05, 0.05, 0.04)
# Neon caught on the wet ground at night, on the same "Beam" material: [x, y, z, half sizes x and z, colour].
# Added light in one strong colour each, so Galecrest's night is pink, blue and cyan whatever the bloom does.
WASH_SIDES = 14
WASH_PINK = (0.95, 0.1, 0.42)
WASH_CYAN = (0.04, 0.55, 0.9)
WASH_BLUE = (0.06, 0.2, 1.0)
WASH_RED = (1.0, 0.12, 0.06)
WASH_VIOLET = (0.5, 0.12, 0.95)
NEON_WASHES = [
    (-2.6, 0.06, 12.4, 3.0, 2.2, WASH_BLUE), (2.6, 0.06, 12.4, 3.0, 2.2, WASH_RED),  # the GALECREST arch's posts
    (0.0, 0.065, 9.6, 2.6, 1.5, WASH_PINK),
    (-9.4, 0.06, -11.0, 4.6, 2.4, WASH_PINK), (-5.4, 0.065, -11.4, 2.0, 1.8, WASH_VIOLET),  # the theatre
    (8.6, 0.06, -4.3, 4.4, 2.0, WASH_CYAN), (4.6, 0.065, -6.4, 1.8, 2.6, WASH_PINK), (12.6, 0.065, -6.4, 1.8, 2.6, WASH_PINK),  # the gym
    (-3.6, 0.06, -8.0, 1.6, 1.5, WASH_VIOLET), (-7.6, 0.06, -3.4, 3.0, 1.2, WASH_CYAN),  # the jukebox, the record shop
    (8.6, 0.06, 8.3, 2.4, 1.2, (0.05, 0.75, 0.45)), (-7.5, 0.06, 8.0, 2.2, 1.1, WASH_RED),  # the clinic's heart, the inn
    (-9.5, 0.06, 13.4, 3.6, 1.6, WASH_PINK), (-12.8, 0.06, -49.0, 2.6, 2.0, WASH_CYAN),  # the busker's lights, the cave
    # Windy Pass's storm glass (GaleLayout.WILD "storm-glass").
    (4.9, 0.06, -30.4, 2.4, 2.0, WASH_CYAN), (-7.6, 0.06, -34.8, 2.2, 1.8, WASH_VIOLET), (14.6, 0.06, -38.6, 3.0, 2.4, WASH_CYAN),
    (6.4, 0.06, -44.2, 2.0, 1.6, WASH_VIOLET), (-4.4, 0.06, -20.4, 2.0, 1.6, WASH_CYAN),
]
RIDGE_GREENS = [C("46703a"), C("4f7a3e"), C("5a8444"), C("668e4a")]


def guitar_outline(lower_y: float, lower_r: float, upper_r: float, height: float) -> list:
    """An acoustic guitar body's outline [(x, up)...]: a lower bout (circle round lower_y), a waist and an
    upper bout, from its foot at lower_y - lower_r up `height`."""
    foot = lower_y - lower_r
    upper_y = foot + height - upper_r
    pts = []
    n = 14
    for k in range(n + 1):
        y = foot + height * k / n
        lo = math.sqrt(max(lower_r ** 2 - (y - lower_y) ** 2, 0.0)) if y <= lower_y + lower_r else 0.0
        hi = math.sqrt(max(upper_r ** 2 - (y - upper_y) ** 2, 0.0)) if y >= upper_y - upper_r else 0.0
        waist = 0.62 * upper_r
        w = max(lo, hi, waist if lower_y < y < upper_y else 0.0)
        pts.append((max(w, 0.02), y))
    right = [(w, y) for w, y in pts]
    left = [(-w, y) for w, y in reversed(pts)]
    return right + left


def spun(outline: list, a: float) -> list:
    """`outline` [(x, up)...] turned by `a` radians in its own plane (a blade round its hub)."""
    c, s = math.cos(a), math.sin(a)
    return [(x * c - y * s, x * s + y * c) for x, y in outline]


def ring_bulbs(m: Part, cx: float, cy: float, w: float, h: float, plane: mu.Matrix, step: float = 0.32, r: float = 0.05) -> None:
    """Bulbs round a w x h rectangle on the plane of `plane` (Blender matrix; local x across, z up)."""
    pts = []
    nx = max(2, int(w / step))
    ny = max(2, int(h / step))
    for i in range(nx + 1):
        x = -w / 2 + w * i / nx
        pts += [(x, h / 2), (x, -h / 2)]
    for j in range(1, ny):
        y = -h / 2 + h * j / ny
        pts += [(-w / 2, y), (w / 2, y)]
    for x, y in pts:
        p = plane @ mu.Vector((cx + x, -0.05, cy + y))
        m.bulb((p.x, p.z, -p.y), r, BULB)


# ====================================================================== the sign arch
def gale_sign() -> list:
    """The arch over Line Street. Its board sits low (from BOARD_FOOT up) so the word GALECREST reads
    below the screen's top buttons from the game camera at the town's start."""
    m = Part()
    half = 2.75
    foot = BOARD_FOOT
    post = foot + 1.1  # the posts' height over their granite feet
    for sx in (-1, 1):
        x = sx * half
        # Granite foot with a state disc on its south face.
        m.box((x, 0.3, 0), (0.7, 0.6, 0.7), GRANITE)
        m.box((x, 0.62, 0), (0.78, 0.06, 0.78), GRANITE_DARK)
        disc = mu.Matrix.Rotation(math.pi / 2, 4, "X")
        m.cyl((x, 0.32, 0.36), 0.22, 0.03, WEST_BLUE if sx < 0 else EAST_RED, seg=14, m=disc)
        if sx > 0:
            m.cyl((x, 0.32, 0.376), 0.15, 0.01, CHALK, seg=14, m=disc)
            for k in range(3):
                a = math.pi / 2 + 2 * math.pi * k / 3
                star = []
                for i in range(10):
                    rr = 0.045 if i % 2 == 0 else 0.018
                    t = math.pi / 2 + i * math.pi / 5
                    star.append((rr * math.cos(t), rr * math.sin(t)))
                m.prism_at(star, 0.01, WEST_BLUE, (x + math.cos(a) * 0.07, 0.32 + math.sin(a) * 0.07, 0.388))
        else:
            m.cyl((x, 0.32, 0.376), 0.12, 0.01, CHALK, seg=12, m=disc)
            m.cyl((x, 0.32, 0.382), 0.07, 0.01, WEST_BLUE, seg=12, m=disc)
        # The lattice post, iron collars every 0.9 m.
        rungs = 5
        m.lattice((x, 0.65, 0), post, 0.17, 0.14, [STEEL], r=0.035, rungs=rungs, braces=False)
        for k in range(rungs):
            y0 = 0.65 + post * k / rungs
            m.rod((x - 0.16, y0, 0.16), (x + 0.16, y0 + post / rungs, 0.16), 0.02, STEEL)
        y = 0.9
        while y < post + 0.5:
            m.box((x, y, 0), (0.42, 0.08, 0.42), INK)
            y += 0.9
        m.box((x, post + 0.7, 0), (0.5, 0.1, 0.5), INK)
        m.ball((x, post + 0.85, 0), 0.14, BRASS, seg=10)
        # A neon tube up the post's south face (West blue west, East red east).
        m.bar((x, 0.7, 0.2), (x, foot - 0.1, 0.2), 0.03, NEON_BLUE if sx < 0 else NEON_RED, sides=4, glow=True)
    # Two cross girders under the board.
    m.beam((-half, foot - 0.15, 0), (half, foot - 0.15, 0), 0.14, 0.18, STEEL_DARK)
    m.beam((-half, foot + 1.6, -0.5), (half, foot + 1.6, -0.5), 0.12, 0.12, STEEL_DARK)
    # The board: 6.4 x 1.8 from BOARD_FOOT up, tilted back 30 degrees.
    tilt = math.radians(30)
    cy = foot + 0.9 * math.cos(tilt)
    cz = -0.9 * math.sin(tilt)
    plane = mu.Matrix.Translation(at(0, cy, cz)) @ mu.Matrix.Rotation(-tilt, 4, "X")
    m.board((0, cy, cz), 6.4, 1.8, INK, "", CHALK, 0.5, depth=0.12, frame=STEEL, tilt=tilt)
    m.words("GALECREST", plane @ mu.Matrix.Translation((0.0, -0.07, 0.28)), 0.82, CHALK, 5.2, thick=0.03, glow=True)
    m.words("WEST \u2605 EAST", plane @ mu.Matrix.Translation((0.0, -0.07, -0.32)), 0.3, BRASS, 2.4, glow=True)
    m.words("HOLD ON TO YOUR HAT", plane @ mu.Matrix.Translation((0.0, -0.07, -0.6)), 0.24, CYAN, 5.0, glow=True)
    ring_bulbs(m, 0.0, 0.0, 6.2, 1.62, plane, step=0.31)
    # A pink neon tube under "GALECREST", between it and the line under it.
    pa = plane @ mu.Vector((-2.3, -0.09, -0.08))
    pb = plane @ mu.Vector((2.3, -0.09, -0.08))
    m.bar((pa.x, pa.z, -pa.y), (pb.x, pb.z, -pb.y), 0.025, PINK, sides=4, glow=True)
    return [m.mesh("Body")]


# ====================================================================== the theatre facade
def theatre() -> list:
    m = Part()
    w, d = 8.0, 2.6
    front = 1.3
    top = 7.2
    # The main block and its gable roof to 8.2 m.
    m.box((0, 0.15, 0), (w + 0.2, 0.3, d + 0.2), CREAM_DARK)
    m.box((0, top / 2, -0.05), (w, top, d - 0.1), LIME)
    roof_red = C("8a3a3a")
    m.prism_at([(-w / 2 - 0.2, 0), (w / 2 + 0.2, 0), (0, 1.25)], d + 0.2, roof_red, (0, top - 0.05, -0.05))
    m.prism_at([(-w / 2 + 0.3, 0), (w / 2 - 0.3, 0), (0, 0.9)], 0.1, LIME, (0, top + 0.05, front - 0.05))
    m.cyl((0, top + 0.45, front + 0.02), 0.28, 0.06, BRASS, seg=16, m=mu.Matrix.Rotation(math.pi / 2, 4, "X"))
    # A cornice and a frieze band.
    m.box((0, top - 0.2, front + 0.05), (w + 0.2, 0.3, 0.2), CREAM)
    m.box((0, 5.0, front + 0.02), (w, 0.16, 0.1), CREAM)
    # Four round cream columns on bases, with capitals, holding the porch beam.
    for x in (-2.7, -0.9, 0.9, 2.7):
        m.box((x, 0.2, front + 0.45), (0.6, 0.4, 0.6), CREAM_DARK)
        m.cyl((x, 0.4 + 2.15, front + 0.45), 0.22, 4.3, CREAM, r2=0.19, seg=12)
        m.box((x, 4.8, front + 0.45), (0.56, 0.2, 0.56), CREAM_DARK)
    m.box((0, 5.05, front + 0.45), (6.4, 0.3, 0.7), CREAM)
    # Tall arched windows upstairs (lit at night) and three doors behind the columns.
    for x in (-2.7, -0.9, 0.9, 2.7):
        m.box((x, 6.0, front + 0.01), (0.8, 1.4, 0.06), CREAM_DARK)
        m.box((x, 6.0, front + 0.05), (0.6, 1.2, 0.03), GLASS, glow=True)
        m.cyl((x, 6.6, front + 0.05), 0.3, 0.03, GLASS, seg=10, m=mu.Matrix.Rotation(math.pi / 2, 4, "X"), glow=True)
    for x in (-1.8, 0.0, 1.8):
        m.box((x, 1.2, front + 0.02), (1.1, 2.3, 0.06), C("6a2030"))
        m.box((x, 1.2, front + 0.05), (0.04, 2.2, 0.03), BRASS)
        m.box((x, 2.55, front + 0.04), (1.1, 0.3, 0.04), GLASS, glow=True)
    # The vertical sign "THEATER" on a violet board up the middle, bulbs round it.
    vb = (0, 6.15, front + 0.35)
    m.box(vb, (0.9, 2.4, 0.16), VIOLET)
    for k, letter in enumerate("THEATER"):
        m.words(letter, mu.Matrix.Translation(at(0, 7.2 - k * 0.31, front + 0.44)), 0.28, PINK, 0.4, glow=True)
    for k in range(9):
        y = 5.05 + k * 2.2 / 8
        for sx in (-1, 1):
            m.bulb((sx * 0.5, y, front + 0.44), 0.04, BULB)
    # The marquee over the porch: a box, chasing bulbs round its face, pink words.
    mq = (0, 3.65, front + 1.0)
    m.box(mq, (5.6, 0.9, 0.7), VIOLET)
    m.box((0, 3.15, front + 1.0), (5.8, 0.1, 0.8), BRASS)
    m.box((0, 4.15, front + 1.0), (5.8, 0.1, 0.8), BRASS)
    m.box((0, 3.65, front + 1.36), (5.1, 0.6, 0.02), CHALK)
    m.words("TONIGHT:", mu.Matrix.Translation(at(0, 3.82, front + 1.38)), 0.2, INK, 2.0)
    m.words("THE STORM SONG", mu.Matrix.Translation(at(0, 3.52, front + 1.38)), 0.26, PINK, 4.6, glow=True)
    plane = mu.Matrix.Translation(at(0, 3.65, front + 1.36))
    ring_bulbs(m, 0.0, 0.0, 5.4, 0.8, plane, step=0.3, r=0.04)
    for sx in (-1, 1):
        m.rod((sx * 2.6, 4.2, front + 1.2), (sx * 2.6, 5.0, front + 0.1), 0.025, INK)
    # Night neon: cyan tubes along the marquee's top and bottom edges, pink
    # ones up the vertical sign's sides.
    for y in (3.08, 4.22):
        m.tube([(-2.85, y, front + 1.42), (2.85, y, front + 1.42)], CYAN, r=0.03)
    for sx in (-1, 1):
        m.tube([(sx * 0.47, 4.95, front + 0.45), (sx * 0.47, 7.35, front + 0.45)], PINK, r=0.025)
    # Two poster cases with our own titans' silhouettes (Zaplet, Gustling).
    for sx, col, shape in ((-1, C("ffe24a"), "zap"), (1, C("9fd8f0"), "gust")):
        x = sx * 3.55
        m.box((x, 1.6, front + 0.04), (0.8, 1.3, 0.08), BRASS)
        m.box((x, 1.6, front + 0.09), (0.66, 1.14, 0.02), col)
        if shape == "zap":
            m.ball((x, 1.55, front + 0.11), 0.18, INK, sq=(1.0, 1.0, 0.2), seg=8)
            m.prism_at([(-0.05, 0.0), (0.1, 0.16), (0.02, 0.16), (0.12, 0.34), (-0.07, 0.12), (0.0, 0.12)], 0.02, INK, (x + 0.12, 1.66, front + 0.11))
            for s in (-1, 1):
                m.prism_at([(0, 0), (s * 0.1, 0.18), (s * 0.02, 0.02)], 0.02, INK, (x + s * 0.1, 1.68, front + 0.11))
        else:
            m.ball((x, 1.5, front + 0.11), 0.16, INK, sq=(1.3, 0.8, 0.2), seg=8)
            for s in (-1, 1):
                m.prism_at([(0, 0), (s * 0.32, 0.2), (s * 0.22, -0.02)], 0.02, INK, (x + s * 0.12, 1.52, front + 0.11))
        m.box((x, 2.08, front + 0.1), (0.66, 0.16, 0.02), INK)
        m.words("NOW", mu.Matrix.Translation(at(x, 2.08, front + 0.115)), 0.11, CHALK, 0.5)
    # Side walls' pilasters.
    for sx in (-1, 1):
        m.box((sx * (w / 2 - 0.1), top / 2, front - 0.05), (0.3, top, 0.2), CREAM)
    return [m.mesh("Body")]


# ====================================================================== the depot
def depot() -> list:
    m = Part()
    sand = C("d8b07a")
    roof = C("5e3a2a")
    w, d, wall = 6.4, 3.0, 2.6
    m.box((0, 0.15, 0), (w + 0.4, 0.3, d + 0.3), GRANITE)
    m.box((0, wall / 2 + 0.3, 0), (w, wall, d), sand)
    # Board-and-batten lines on the walls.
    for i in range(17):
        x = -w / 2 + 0.2 + i * (w - 0.4) / 16
        m.box((x, wall / 2 + 0.3, d / 2 + 0.01), (0.05, wall, 0.02), C("c49a64"))
    m.box((0, 1.1, d / 2 + 0.02), (w, 0.08, 0.03), roof)
    # Hipped roof to 4.1 m with wide eaves and brackets.
    hip_roof(m, (0, wall + 0.3, 0), w + 0.6, d + 0.6, 1.2, w - d, roof)
    for x in (-2.6, -1.3, 0.0, 1.3, 2.6):
        m.beam((x, wall + 0.0, d / 2), (x, wall + 0.35, d / 2 + 0.45), 0.08, 0.08, WOOD_DARK)
    # Canopy out to the north (z -2.3: towards the town, where the conductor stands) on two iron posts.
    can_z0, can_z1 = -d / 2, -2.3
    m.box((0, 2.98, (can_z0 + can_z1) / 2), (6.2, 0.08, abs(can_z1 - can_z0)), roof)
    m.box((0, 2.85, can_z1), (6.2, 0.18, 0.06), C("e8d4a8"))
    for i in range(20):
        m.box((-3.0 + i * 0.316, 2.72, can_z1), (0.12, 0.12, 0.04), C("e8d4a8"))
    for x in (-2.6, 2.6):
        m.cyl((x, 1.45, can_z1 + 0.15), 0.06, 2.9, INK, seg=8)
        m.beam((x, 2.4, can_z1 + 0.15), (x, 2.9, can_z0 - 0.3), 0.05, 0.05, INK)
    # The platform under the canopy (wood), a step down at its edge.
    m.box((0, 0.17, (can_z0 + can_z1) / 2), (6.4, 0.06, abs(can_z1 - can_z0) + 0.1), C("8a6a4a"))
    # A roof sign tilted to the south, so "DEPOT" reads from the game camera.
    m.board((0, wall + 1.1, 0.75), 2.2, 0.5, C("2a3a5e"), "DEPOT", CHALK, 0.34, depth=0.06, frame=BRASS, tilt=0.6)
    for x in (-0.8, 0.8):
        m.rod((x, wall + 0.75, 0.6), (x, wall + 0.95, 0.65), 0.03, INK)
    # Windows, a ticket window and doors.
    for x in (-2.3, 2.3):
        m.box((x, 1.7, d / 2 + 0.02), (0.9, 1.1, 0.05), WOOD_DARK)
        m.box((x, 1.7, d / 2 + 0.05), (0.7, 0.9, 0.02), GLASS, glow=True)
    m.box((-0.8, 1.3, d / 2 + 0.03), (1.0, 2.0, 0.05), C("3a5a4a"))
    m.box((0.6, 1.6, d / 2 + 0.03), (1.0, 0.8, 0.05), WOOD_DARK)
    m.box((0.6, 1.6, d / 2 + 0.06), (0.8, 0.6, 0.02), GLASS, glow=True)
    m.box((0.6, 1.15, d / 2 + 0.15), (1.1, 0.06, 0.25), WOOD)
    for x in (-2.3, 2.3):
        m.box((x, 1.7, -d / 2 - 0.02), (0.9, 1.1, 0.05), WOOD_DARK)
        m.box((x, 1.7, -d / 2 - 0.05), (0.7, 0.9, 0.02), GLASS, glow=True)
    m.box((0, 1.3, -d / 2 - 0.03), (1.0, 2.0, 0.05), C("3a5a4a"))
    # The "DEPOT" board under the roof's edge.
    m.board((0, 2.5, d / 2 + 0.06), 2.0, 0.42, C("2a3a5e"), "DEPOT", CHALK, 0.3, depth=0.05, frame=BRASS)
    # A chimney.
    m.box((1.8, 4.1, -0.4), (0.4, 1.0, 0.4), BRICK)
    # Platform lamps on the canopy posts.
    for x in (-2.6, 2.6):
        m.bulb((x, 2.6, can_z1 + 0.02), 0.09, BULB)
    return [m.mesh("Body")]


# ====================================================================== the guitar statue
def guitar_statue() -> list:
    m = Part()
    body = C("d98432")
    body_dark = C("a85a1e")
    neck = C("3a2418")
    m.box((0, 0.3, 0), (1.2, 0.6, 1.2), GRANITE)
    m.box((0, 0.63, 0), (1.3, 0.06, 1.3), GRANITE_DARK)
    # The brass plate (its words, "Home of the Storm Song", are the game's Label3D: too small
    # to model; here two engraved lines and a little note).
    m.box((0, 0.3, 0.605), (0.7, 0.24, 0.02), BRASS)
    for y in (0.35, 0.25):
        m.box((0.05, y, 0.617), (0.48, 0.03, 0.006), C("8a6a2a"))
    m.ball((-0.26, 0.28, 0.617), 0.025, C("8a6a2a"), sq=(1.2, 1.0, 0.3), seg=6)
    m.box((-0.24, 0.33, 0.617), (0.008, 0.1, 0.006), C("8a6a2a"))
    # The body: a figure-eight outline (lower bout, waist, upper bout), standing upright, facing south,
    # with a darker rim behind it.
    flat = mu.Matrix.Rotation(math.pi / 2, 4, "X")
    outline = guitar_outline(1.45, 0.78, 0.58, 2.36)
    m.prism_at(outline, 0.3, body, (0, 0.0, 0))
    m.prism_at([(x * 1.04, 1.45 + (y - 1.45) * 1.02) for x, y in outline], 0.24, body_dark, (0, -0.02, -0.04))
    # The sound hole, a bridge and the strings.
    m.cyl((0, 2.15, 0.165), 0.2, 0.01, INK, seg=16, m=flat)
    m.cyl((0, 2.15, 0.162), 0.25, 0.01, CREAM, seg=16, m=flat)
    m.box((0, 1.25, 0.18), (0.5, 0.08, 0.04), neck)
    for i in range(6):
        x = -0.1 + i * 0.04
        m.rod((x, 1.25, 0.2), (x * 0.6, 4.65, 0.13), 0.005, CHALK)
    # The neck and head, six brass tuning pegs.
    m.box((0, 3.75, 0.06), (0.2, 2.0, 0.12), neck)
    m.box((0, 4.95, 0.05), (0.32, 0.65, 0.1), neck)
    for k in range(3):
        for sx in (-1, 1):
            m.cyl((sx * 0.2, 4.75 + k * 0.2, 0.05), 0.04, 0.1, BRASS, seg=6, m=mu.Matrix.Rotation(math.pi / 2, 4, "Y"))
    for k in range(10):
        m.box((0, 2.95 + k * 0.17, 0.125), (0.2, 0.012, 0.01), BRASS)
    return [m.mesh("Body")]


# ====================================================================== Dot's windpump
def windpump() -> list:
    m = Part()
    m.box((0, 0.1, 0), (1.3, 0.2, 1.3), GRANITE)
    m.lattice((0, 0.2, 0), 6.8, 0.5, 0.14, [STEEL], r=0.035, rungs=6)
    m.box((0, 7.0, 0), (0.4, 0.2, 0.4), STEEL_DARK)
    # The tail vane (blue) out the back.
    m.rod((0, 7.3, -0.2), (0, 7.3, -1.7), 0.03, STEEL_DARK)
    m.box((0, 7.35, -1.8), (0.03, 0.8, 1.0), WEST_BLUE)
    # The pump rod down the middle (it bobs: its own mesh), the plate "Dot's Mill" on the foot.
    m.board((0, 0.5, 0.67), 0.9, 0.3, CREAM, "Dot's Mill", C("6a3a2a"), 0.14, depth=0.04)
    m.cyl((0, 0.9, 0.35), 0.1, 1.2, STEEL_DARK, seg=8)
    m.box((0, 1.4, 0.75), (0.08, 0.08, 0.7), STEEL_DARK)
    body = m.mesh("Body")
    # The 16-blade wheel, 2.8 m across, its own mesh with its origin on the hub (turns about z).
    w = Part()
    hub_z = 0.35
    w.cyl((0, 0, 0.0), 0.16, 0.25, STEEL_DARK, seg=10, m=mu.Matrix.Rotation(math.pi / 2, 4, "X"))
    for k in range(16):
        a = 2 * math.pi * k / 16
        col = EAST_RED if k % 2 == 0 else CHALK
        # A blade: a flat quad from r 0.4 to 1.4.
        w.prism_at(spun([(-0.08, 0.4), (0.08, 0.4), (0.15, 1.4), (-0.15, 1.4)], a), 0.03, col, (0, 0, 0))
    for rr in (0.4, 1.38):
        pts = [at(math.cos(2 * math.pi * k / 16) * rr, math.sin(2 * math.pi * k / 16) * rr, 0.03) for k in range(17)]
        for a, b in zip(pts, pts[1:]):
            w.rod((a.x, a.z, -a.y), (b.x, b.z, -b.y), 0.02, STEEL_DARK)
    wheel = w.mesh("Wheel")
    wheel.location = at(0, 7.3, hub_z)
    return [body, wheel]


# ====================================================================== the cave knoll
def cave_knoll() -> list:
    rng = random.Random(52)
    m = Part()
    # Stacked limestone slabs make the knoll (9 x 4.8 x 5), darker tops.
    layers = [(9.0, 5.0, 1.2), (8.0, 4.4, 1.1), (6.6, 3.8, 1.0), (5.0, 3.0, 0.9), (3.2, 2.0, 0.6)]
    y = 0.0
    for i, (w, d, h) in enumerate(layers):
        for j in range(3):
            sw = w / 3 + rng.uniform(-0.2, 0.3)
            x = -w / 2 + (j + 0.5) * w / 3 + rng.uniform(-0.2, 0.2)
            z = rng.uniform(-0.25, 0.25) - i * 0.12
            m.box((x, y + h / 2, z), (sw, h, d + rng.uniform(-0.3, 0.3)), C("a99f88") if (i + j) % 2 else C("958b76"), bevel=0.08, segments=1,
                  turn=rng.uniform(-0.08, 0.08))
            m.box((x, y + h + 0.03, z), (sw - 0.1, 0.06, d - 0.1 + rng.uniform(-0.2, 0.1)), C("7f9060"), turn=rng.uniform(-0.08, 0.08))
        y += h
    # Grass and a few shrubs on top.
    m.box((0, y + 0.1, -0.5), (3.0, 0.2, 1.8), C("5f8040"), bevel=0.08, segments=1)
    for k in range(6):
        m.nub((rng.uniform(-1.4, 1.4), y + 0.35, rng.uniform(-1.2, 0.2)), 0.35, C("7a9a50"))
    # The mouth porch at (+1.2, +2.5): lintel, jambs, a dark mouth, stalactites, crystals.
    mx, mz = 1.2, 2.5
    m.box((mx, 0.05, mz - 0.4), (3.6, 0.1, 1.6), C("8a806c"))
    m.box((mx, 1.5, mz - 0.9), (2.4, 2.8, 0.2), C("15131c"))
    for sx in (-1, 1):
        m.box((mx + sx * 1.6, 1.5, mz - 0.4), (0.8, 3.0, 1.2), C("9c927c"), bevel=0.06, segments=1, turn=sx * 0.06)
    m.box((mx, 3.05, mz - 0.35), (4.0, 0.5, 1.3), C("b0a58c"), bevel=0.06, segments=1)
    m.box((mx, 3.33, mz - 0.35), (3.8, 0.06, 1.2), C("8a806c"))
    for k in range(9):
        x = mx - 1.1 + k * 0.275
        m.cyl((x, 2.8 - 0.25, mz + 0.15), 0.06, 0.25 + 0.15 * (k % 3), C("d8ccb0"), r2=0.0, seg=5,
              m=mu.Matrix.Rotation(math.pi, 4, "X"))
    for x, h, tilt in ((-0.6, 0.7, 0.2), (0.0, 1.0, -0.1), (0.55, 0.55, 0.3)):
        m.cyl((mx + x, h / 2, mz - 0.75), 0.13, h, CYAN, r2=0.0, seg=5, glow=True,
              m=mu.Matrix.Rotation(tilt, 4, "Y"))
    m.board((mx, 3.55, mz + 0.1), 1.5, 0.4, WOOD, "THE CAVE", CHALK, 0.24, depth=0.05, tilt=0.3)
    m.board((mx + 2.3, 0.9, mz + 0.2), 0.8, 0.36, CREAM, "Bats asleep.\nShh!", INK, 0.1, depth=0.04)
    m.box((mx + 2.3, 0.4, mz + 0.18), (0.08, 0.8, 0.06), WOOD_DARK)
    # The spring's trickle starts at the mouth.
    m.box((mx - 0.8, 0.02, mz + 0.5), (0.25, 0.02, 1.2), C("5fa8d8"), glow=False)
    return [m.mesh("Body")]


# ====================================================================== backdrops
def rock_arch() -> list:
    """Windy Pass's natural bridge: a limestone arch 4.6 m wide and 3.4 m tall that wind and water cut
    through the ridge, flat-bedded like the ledges, moss and ferns on top, a few icicle-like drips of
    cream stone under the span, a small sign "Wind Arch". Front to +z; the opening runs along x."""
    rng = random.Random(71)
    m = Part()
    # Weathered stone, its top mossy (cream blows out to white in the noon sun).
    lime, lime_dark, top = C("a99f88"), C("958b76"), C("7f9060")
    moss = C("5a8040")
    # The two legs: stacked slabs, wider at the foot.
    for sx in (-1, 1):
        y = 0.0
        for i in range(5):
            h = rng.uniform(0.42, 0.55)
            w = 1.5 - i * 0.12
            m.box((sx * (2.3 + w / 2 - 0.25), y + h / 2, rng.uniform(-0.08, 0.08)), (w, h, 1.6 - i * 0.05),
                  lime if i % 2 == 0 else lime_dark, turn=rng.uniform(-0.05, 0.05))
            y += h
    # The span: blocks along a flattened half circle from leg to leg.
    n = 9
    for k in range(n):
        t0 = math.pi * k / n
        t1 = math.pi * (k + 1) / n
        tm = (t0 + t1) / 2
        x = -math.cos(tm) * 2.55
        y = 2.2 + math.sin(tm) * 1.1
        m.box((x, y + 0.35, 0.0), (5.1 / n + 0.35, 0.75, 1.45), lime if k % 2 else lime_dark,
              turn=0.0)
    m.box((0, 4.0, 0.0), (6.4, 0.22, 1.5), top)
    for k in range(7):
        m.nub((rng.uniform(-2.8, 2.8), 4.12, rng.uniform(-0.5, 0.5)), rng.uniform(0.2, 0.32), moss)
    for k in range(5):
        x = rng.uniform(-1.6, 1.6)
        m.cyl((x, 2.3 - 0.15, rng.uniform(-0.4, 0.4)), 0.07, 0.3, lime_dark, r2=0.0, seg=5,
              m=mu.Matrix.Rotation(math.pi, 4, "X"))
    for sx in (-1, 1):
        for k in range(4):
            a = k * 1.4
            base = (sx * 3.1, 0.0, 0.85)
            m.bar(base, (base[0] + math.cos(a) * 0.45, 0.5, base[2] + math.sin(a) * 0.25), 0.035, C("4f8a36"), sides=3)
    m.board((-3.3, 0.9, 1.05), 1.0, 0.32, C("6a4a32"), "Wind Arch", CHALK, 0.16, depth=0.04)
    m.rod((-3.3, 0.0, 1.0), (-3.3, 0.75, 1.0), 0.03, C("5a3a26"))
    return [m.mesh("Body")]


def grandstand() -> list:
    """Thunder Bowl: x 22..35, z -40..12; seven stepped rows rising east, back wall, canopy,
    the banner, four light towers at x 37."""
    m = Part()
    z0, z1 = -40.0, 12.0
    zl = z1 - z0
    zc = (z0 + z1) / 2
    white = C("b9b4aa")
    grey = C("6c727c")
    m.box((22.4, 0.6, zc), (0.8, 1.2, zl), grey)
    for i in range(7):
        x = 23.0 + i * 1.6
        top = 1.2 + (i + 1) * 1.15
        m.box((x + 0.8, top / 2, zc), (1.6, top, zl), grey)
        # Seats: a red or white band on each step's front.
        m.box((x + 0.35, top + 0.2, zc), (0.5, 0.4, zl - 0.4), EAST_RED if i % 2 == 0 else white)
        # Aisles every 6.5 m (grey stairs cut through the seats).
        for k in range(8):
            m.box((x + 0.35, top + 0.21, z0 + 3.25 + k * 6.5), (0.52, 0.42, 0.8), grey)
    m.box((34.6, 5.25, zc), (0.8, 10.5, zl), C("6e747c"))
    # The canopy over the top rows, with tiny flags along its edge.
    m.beam((30.5, 10.2, z0), (30.5, 10.2, z1), 0.3, 0.3, white)
    m.box((32.6, 10.45, zc), (4.4, 0.2, zl), white)
    for k in range(9):
        z = z0 + 2 + k * 6.0
        m.rod((30.5, 8.2, z), (30.5, 10.2, z), 0.08, white)
        m.rod((30.5, 10.5, z), (30.5, 11.4, z), 0.03, INK)
        m.prism_at([(0, 0), (0.0, -0.5), (0.7, -0.25)], 0.03, EAST_RED if k % 2 else C("ffe24a"), (30.5, 11.4, z), turn=math.pi / 2)
    # The banner "THUNDER BOWL" facing west, on the canopy front, bulbs above and below.
    bplane = mu.Matrix.Translation(at(30.3, 9.4, -14.0)) @ mu.Matrix.Rotation(-math.pi / 2, 4, "Z")
    m.board((30.3, 9.4, -14.0), 18.0, 1.6, C("ffe24a"), "", INK, 1.0, depth=0.1, turn=-math.pi / 2)
    m.words("THUNDER BOWL", bplane @ mu.Matrix.Translation((0, -0.06, 0)), 1.25, INK, 17.0, thick=0.04)
    for k in range(30):
        z = -22.7 + k * 0.6
        for yy in (8.5, 10.3):
            m.bulb((30.2, yy, z), 0.09, BULB)
    # The press box over the top rows: a long glass front facing the town, lit at night.
    m.box((33.6, 12.0, -14.0), (2.2, 2.6, 20.0), C("6e747c"))
    m.box((32.47, 12.1, -14.0), (0.04, 1.3, 19.0), GLASS, glow=True)
    for k in range(11):
        m.box((32.44, 12.1, -23.5 + k * 1.9), (0.06, 1.4, 0.1), INK)
    m.box((33.6, 13.4, -14.0), (2.5, 0.2, 20.4), white)
    # Four light towers 18 m tall at x 37 with lamp heads facing west.
    for z in (-34.0, -18.0, -2.0, 12.0):
        m.box((37, 0.3, z), (1.2, 0.6, 1.2), grey)
        m.lattice((37, 0.6, z), 16.4, 0.45, 0.2, [STEEL], r=0.06, rungs=6, braces=False)
        m.box((37, 17.6, z), (0.3, 1.8, 3.2), INK)
        for i in range(5):
            for j in range(3):
                m.bulb((36.8, 17.0 + j * 0.55, z - 1.2 + i * 0.6), 0.2, C("fff6d0"))
    return [m.mesh("Body")]


def track_bank() -> list:
    """The banked track slice beside the east wall: x 16.6..21.5, z -15.5..14, rising 1.2 m east,
    a red-and-white kerb strip at its foot, a white fence on its top edge."""
    m = Part()
    z0, z1 = -15.5, 14.0
    zl = z1 - z0
    zc = (z0 + z1) / 2
    asphalt = C("55595f")
    # The slope as a prism (side view), with lane lines.
    bm = bmesh.new()
    pts = [(16.6, 0.0), (21.5, 0.0), (21.5, 1.2), (16.6, 0.06)]
    front = [bm.verts.new(at(x, y, z1)) for x, y in pts]
    back = [bm.verts.new(at(x, y, z0)) for x, y in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for k in range(4):
        bm.faces.new((front[k], back[k], back[(k + 1) % 4], front[(k + 1) % 4]))
    m.add(bm, asphalt)
    for x in (18.4, 20.1):
        y = 0.06 + (x - 16.6) * 1.14 / 4.9 + 0.012
        m.box((x, y, zc), (0.1, 0.02, zl), C("e8e4d8"))
    # The kerb strip: red and white blocks along the foot.
    n = int(zl / 1.0)
    for k in range(n):
        m.box((16.85, 0.08, z0 + 0.5 + k * zl / n), (0.5, 0.16, zl / n - 0.02), EAST_RED if k % 2 == 0 else C("f4f1ea"))
    # The catch fence on top.
    m.box((21.5, 1.3, zc), (0.2, 0.2, zl), C("c8ccd2"))
    for k in range(16):
        z = z0 + k * zl / 15
        m.rod((21.5, 1.2, z), (21.5, 3.6, z), 0.05, C("c8ccd2"))
    m.rod((21.5, 3.6, z0), (21.5, 3.6, z1), 0.05, C("c8ccd2"))
    m.rod((21.5, 2.4, z0), (21.5, 2.4, z1), 0.03, C("c8ccd2"))
    # Race Bowl floodlight masts on the bank, lit at night: a lattice up to a head of 4 x 3 lamps facing
    # west and down over the track and the town's east edge. Their light cones are
    # flood-beams.glb (the "Beam" material).
    for z in FLOOD_Z:
        foot = 0.06 + (FLOOD_X - 16.6) * 1.14 / 4.9
        m.box((FLOOD_X, foot + 0.2, z), (0.8, 0.4, 0.8), C("9aa0a8"))
        m.lattice((FLOOD_X, foot + 0.4, z), FLOOD_H - foot - 0.8, 0.3, 0.12, [STEEL, STEEL_DARK], r=0.04, rungs=5, braces=False)
        head = mu.Matrix.Translation(at(FLOOD_X - 0.15, FLOOD_H, z)) @ mu.Matrix.Rotation(-math.pi / 2, 4, "Z") @ mu.Matrix.Rotation(-FLOOD_TILT, 4, "X")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=mu.Matrix.Diagonal((2.0, 0.25, 1.3, 1.0)))
        m.add(bm, INK, False, head)
        for i in range(4):
            for j in range(3):
                pnt = head @ mu.Vector((-0.72 + i * 0.48, -0.16, -0.4 + j * 0.4))
                m.bulb((pnt.x, pnt.z, -pnt.y), 0.17, C("fff6d0"))
        m.rod((FLOOD_X, FLOOD_H - 0.5, z - 0.9), (FLOOD_X, FLOOD_H - 0.5, z + 0.9), 0.04, STEEL_DARK)
    return [m.mesh("Body")]


def town_shadows() -> list:
    """The shadows of the theatre, the gateway and the track bank, as plain shapes in the place's own
    coordinates. Their letters, bulbs and kerb blocks cost 6,000 triangles in each shadow pass, even in the wild,
    where none of the three is in the picture. The .import files draw this as a shadow only and turn the
    three models' own shadows off. A model of its own, because a fight's backdrop (the theatre, the gateway) turns
    the shadows of all its meshes off, which would show a shadow-only mesh. Named "Shadow", so the game keeps
    it out of the see-through fade (BuildingList.SHADOW_NODE)."""
    s = Part()
    # The theatre at (-9.4, -14.2): its block, roof, columns, porch beam, marquee and sign.
    tx, tz = -9.4, -14.2
    s.box((tx, 3.6, tz), (8.0, 7.2, 2.6), LIME)
    s.prism_at([(-4.2, 0), (4.2, 0), (0, 1.25)], 2.8, LIME, (tx, 7.15, tz - 0.05))
    for x in (-2.7, -0.9, 0.9, 2.7):
        s.box((tx + x, 2.45, tz + 1.75), (0.42, 4.9, 0.42), LIME)
    s.box((tx, 5.05, tz + 1.75), (6.4, 0.3, 0.7), LIME)
    s.box((tx, 3.65, tz + 2.3), (5.8, 1.1, 0.8), LIME)
    s.box((tx, 6.15, tz + 1.65), (0.9, 2.4, 0.16), LIME)
    # The gateway at (0, -16): its piers, bar and board.
    for sx in (-1, 1):
        s.box((sx * 2.8, 2.2, -16.0), (1.25, 4.4, 1.25), LIME)
    s.box((0, 3.6, -16.0), (4.4, 0.1, 0.1), LIME)
    s.box((0, 3.1, -15.94), (3.1, 0.62, 0.2), LIME)
    # The track bank's fence and floodlight masts.
    z0, z1 = -15.5, 14.0
    for k in range(16):
        z = z0 + k * (z1 - z0) / 15
        s.rod((21.5, 1.2, z), (21.5, 3.6, z), 0.05, STEEL)
    for y in (2.4, 3.6):
        s.rod((21.5, y, z0), (21.5, y, z1), 0.05, STEEL)
    for z in FLOOD_Z:
        s.lattice((FLOOD_X, 0.0, z), FLOOD_H - 0.4, 0.3, 0.12, [STEEL], r=0.04, rungs=3, braces=False)
        s.box((FLOOD_X - 0.15, FLOOD_H, z), (1.1, 0.9, 2.0), STEEL)
    return [s.mesh("Shadow")]


def flood_beams() -> list:
    """The floodlights' cones of light: one soft cone from each lamp head (the track bank's masts and the
    grandstand's towers), open at the bottom, brightest at the lamp and fading to the ground (vertex
    colours BEAM_TOP to BEAM_FOOT), on the "Beam" material (a light
    beam: see-through, adding light, strong only at night, as the game's Beam convention draws it).
    Built in the place's own coordinates. The game draws "Beam" as light at night only (docs/world-kit.md)."""
    obs = []
    heads = []
    for z in FLOOD_Z:
        heads.append(((FLOOD_X - 0.3, FLOOD_H, z), (FLOOD_X - 3.6, 0.6, z), 0.7, 2.4))
    for z in (-34.0, -18.0, -2.0, 12.0):
        heads.append(((36.7, 17.6, z), (28.5, 5.5, z), 1.0, 4.5))
    # (The gym's corner masts have none: from the game camera over the gym's door their cones filled the
    # whole view; their lamps glow and bloom.)
    bm = bmesh.new()
    seg = 10
    for top, bottom, r0, r1 in heads:
        a, b = mu.Vector(at(*top)), mu.Vector(at(*bottom))
        axis = (b - a).normalized()
        side = axis.cross(mu.Vector((0, 0, 1)))
        if side.length < 1e-4:
            side = mu.Vector((1, 0, 0))
        side.normalize()
        up = side.cross(axis).normalized()
        ring0 = [bm.verts.new(a + (side * math.cos(t) + up * math.sin(t)) * r0) for t in [2 * math.pi * k / seg for k in range(seg)]]
        ring1 = [bm.verts.new(b + (side * math.cos(t) + up * math.sin(t)) * r1) for t in [2 * math.pi * k / seg for k in range(seg)]]
        for k in range(seg):
            bm.faces.new((ring0[k], ring0[(k + 1) % seg], ring1[(k + 1) % seg], ring1[k]))
    cones = len(bm.verts)
    washes = []
    for cx, cy, cz, rx, rz, colour in NEON_WASHES:
        hub = bm.verts.new(at(cx, cy, cz))
        washes.append(colour)
        rim = [bm.verts.new(at(cx + rx * math.cos(t), cy, cz + rz * math.sin(t))) for t in [2 * math.pi * k / WASH_SIDES for k in range(WASH_SIDES)]]
        for k in range(WASH_SIDES):
            bm.faces.new((hub, rim[(k + 1) % WASH_SIDES], rim[k]))
    me = bpy.data.meshes.new("Beam")
    bm.to_mesh(me)
    bm.free()
    # The kit's material (its base colour from the vertex colours, so the glTF export keeps them).
    from room_kit import material
    mat = material("Beam")
    mat.use_backface_culling = False
    me.materials.append(mat)
    attr = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    colours = []
    for k in range(cones):
        colours += list(BEAM_TOP if (k // seg) % 2 == 0 else BEAM_FOOT) + [1.0]
    for colour in washes:  # strongest in the middle, nothing at the rim
        colours += list(colour) + [1.0] + [0.0, 0.0, 0.0, 1.0] * WASH_SIDES
    attr.data.foreach_set("color", colours)
    ob = bpy.data.objects.new("Beam", me)
    bpy.context.scene.collection.objects.link(ob)
    obs.append(ob)
    return obs


def rail_yard() -> list:
    """South: ballast z 16.5..34 (x -40..40), two rails at z 18.0 and 19.6 on sleepers, eight freight
    cars along z 18.8 and a red caboose with a lit cupola at x 10.2."""
    m = Part()
    ballast = C("7c7466")
    m.box((0, 0.04, 25.25), (80, 0.08, 17.5), ballast)
    for z in (18.0, 19.6):
        m.box((0, 0.2, z), (80, 0.1, 0.08), C("8a8a90"))
        m.box((0, 0.13, z), (80, 0.06, 0.14), C("5a5a60"))
    for k in range(100):
        x = -40 + 0.4 + k * 0.8
        m.box((x, 0.1, 18.8), (0.24, 0.08, 2.4), C("4a3a30"))
    # A second spur further south (empty track) for depth.
    for z in (25.0, 26.6):
        m.box((0, 0.2, z), (80, 0.1, 0.08), C("8a8a90"))
    colours = [C("3e5a8a"), C("7a3a2a"), C("4a6a3a"), C("8a6a2a"), C("6a3a5a"), C("3e5a8a"), C("7a3a2a"), C("4a6a3a")]
    for k, x in enumerate((-26.0, -20.5, -15.0, -9.5, -4.0, 16.0, 21.5, 27.0)):
        col = colours[k]
        dark = tuple(c * 0.7 for c in col)
        m.box((x, 0.55, 18.8), (5.0, 0.3, 1.6), INK)
        for sx in (-1, 1):
            for wz in (18.1, 19.5):
                m.cyl((x + sx * 1.6, 0.4, wz), 0.3, 0.1, INK, seg=8, m=mu.Matrix.Rotation(math.pi / 2, 4, "X"))
        m.box((x, 1.85, 18.8), (5.2, 2.3, 2.2), col)
        m.box((x, 3.05, 18.8), (5.3, 0.1, 2.3), dark)
        for i in range(5):
            m.box((x - 2.0 + i, 1.85, 19.91), (0.06, 2.2, 0.03), dark)
        # The sliding door and its handle, ladders at the ends.
        m.box((x, 1.7, 19.93), (1.5, 1.9, 0.05), dark)
        m.box((x + 0.6, 1.7, 19.97), (0.06, 0.3, 0.04), STEEL)
        for sx in (-1, 1):
            for j in range(5):
                m.box((x + sx * 2.62, 0.9 + j * 0.4, 19.7), (0.04, 0.04, 0.4), STEEL)
    # The caboose: red, a cupola with a lit window, railings on the end platforms.
    x = 10.2
    m.box((x, 0.55, 18.8), (5.4, 0.3, 1.6), INK)
    for sx in (-1, 1):
        m.cyl((x + sx * 1.7, 0.4, 18.1), 0.3, 0.1, INK, seg=8, m=mu.Matrix.Rotation(math.pi / 2, 4, "X"))
        m.cyl((x + sx * 1.7, 0.4, 19.5), 0.3, 0.1, INK, seg=8, m=mu.Matrix.Rotation(math.pi / 2, 4, "X"))
    m.box((x, 1.8, 18.8), (4.2, 2.2, 2.2), EAST_RED)
    m.box((x, 2.98, 18.8), (4.5, 0.16, 2.4), INK)
    m.box((x, 3.4, 18.8), (1.4, 0.8, 1.6), EAST_RED)
    m.box((x, 3.85, 18.8), (1.6, 0.1, 1.8), INK)
    for wx in (x - 0.35, x + 0.35):
        m.box((wx, 3.45, 19.62), (0.45, 0.4, 0.03), GLASS, glow=True)
    for wx in (x - 1.3, x + 1.3):
        m.box((wx, 2.0, 19.92), (0.6, 0.6, 0.03), GLASS, glow=True)
    for sx in (-1, 1):
        m.box((x + sx * 2.45, 0.72, 18.8), (0.6, 0.06, 2.0), INK)
        m.rod((x + sx * 2.7, 0.75, 17.9), (x + sx * 2.7, 1.6, 17.9), 0.03, CHALK)
        m.rod((x + sx * 2.7, 0.75, 19.7), (x + sx * 2.7, 1.6, 19.7), 0.03, CHALK)
        m.rod((x + sx * 2.7, 1.6, 17.9), (x + sx * 2.7, 1.6, 19.7), 0.03, CHALK)
    return [m.mesh("Body")]


def hill_houses(front: bool = False) -> list:
    """West (the first terrace, `front`, is a model of its own: only it shows from the street): four terraces
    rising west from x -20 (1.3 m each) over z -18..22, a street of houses on each, facing the town (east).
    Six kinds of house, so no row repeats one box: a ranch with a long porch, a two-storey with a chimney, a
    bungalow with a gable porch, a cape with dormers, a gambrel barn-house and a narrow shotgun with
    a tin roof; their walls, roofs, doors and trims vary; picket or rail fences, mailboxes, round trees and pines in the gardens,
    a car or a pickup in some drives, a washing line, lit windows."""
    rng = random.Random(27)
    m = Part()
    walls = [C("f0e6cc"), C("f2dc8a"), C("a8d0ee"), C("f4c4a0"), C("b8e8cc"), C("e8e4dc"), C("d8b8a0"), C("c8d8b8")]
    roofs = [C("3e5a8a"), C("6a4a32"), C("8a3a30"), C("4a5a4a"), C("5a5a62"), C("2e3038")]
    doors = [C("c8402f"), C("2f5d9e"), C("2f6a4a"), C("f2c14e"), C("5a3a26")]
    cars = [C("c8402f"), C("2f5d9e"), C("e8e4dc"), C("f2c14e"), C("4a7a4a"), C("8a8a90")]
    trim = C("f4f1ea")

    def window(x, y, z, w=0.45, h=0.5):
        m.box((x + 0.01, y, z), (0.03, h + 0.08, w + 0.08), trim)
        m.box((x + 0.03, y, z), (0.03, h, w), GLASS, glow=True)

    def door(x, y0, z, colour):
        m.box((x + 0.02, y0 + 0.47, z), (0.04, 0.95, 0.5), colour)
        m.box((x + 0.03, y0 + 0.05, z), (0.3, 0.1, 0.7), C("b4aa98"))

    def gable(x, y, z, w, d, h, colour, over=0.15):
        m.prism_at([(-w / 2 - over, 0), (w / 2 + over, 0), (0, h)], d + 0.3, colour, (x, y, z), turn=math.pi / 2)

    def house(kind, x, top, z):
        wall = walls[rng.randrange(len(walls))]
        roof = roofs[rng.randrange(len(roofs))]
        dcol = doors[rng.randrange(len(doors))]
        front = x + 1.2  # the east face
        if kind == "ranch":
            w, d, h = 3.4, 2.2, 1.6
            m.box((x, top + h / 2, z), (d, h, w), wall)
            hip_roof(m, (x, top + h, z), d + 0.4, w + 0.4, 0.8, w - 1.2, roof)
            m.box((front + 0.45, top + 0.06, z), (0.9, 0.12, w), C("b4aa98"))
            m.box((front + 0.45, top + h - 0.05, z), (1.0, 0.08, w + 0.1), roof)
            for k in range(4):
                m.box((front + 0.85, top + h / 2, z - w / 2 + 0.2 + k * (w - 0.4) / 3), (0.08, h, 0.08), trim)
            window(front - 0.1, top + 0.9, z - 1.0, 0.7)
            window(front - 0.1, top + 0.9, z + 1.1, 0.5)
            door(front - 0.1, top, z + 0.2, dcol)
        elif kind == "two-storey":
            w, d, h = 2.6, 2.2, 3.0
            m.box((x, top + h / 2, z), (d, h, w), wall)
            gable(x, top + h, z, w, d, 1.2, roof)
            for yy in (0.9, 2.2):
                window(front - 0.1, top + yy, z - 0.7)
                window(front - 0.1, top + yy, z + 0.7)
            door(front - 0.1, top, z, dcol)
            m.box((front + 0.25, top + 1.05, z), (0.55, 0.06, 1.0), roof)
            m.box((x - 0.3, top + h + 1.0, z + 0.8), (0.32, 1.2, 0.32), BRICK)
        elif kind == "bungalow":
            w, d, h = 2.8, 2.4, 1.7
            m.box((x, top + h / 2, z), (d, h, w), wall)
            gable(x, top + h, z, w, d, 1.0, roof)
            # A front gable porch on two thick posts, over the door.
            m.box((front + 0.5, top + 0.08, z - 0.4), (1.0, 0.16, 1.4), C("b4aa98"))
            for dz in (-1.0, 0.2):
                m.box((front + 0.9, top + 0.75, z + dz), (0.16, 1.5, 0.16), trim)
            m.prism_at([(-0.85, 0), (0.85, 0), (0, 0.6)], 1.2, roof, (front + 0.55, top + 1.5, z - 0.4))
            window(front - 0.1, top + 0.95, z + 0.9, 0.6)
            door(front - 0.1, top, z - 0.4, dcol)
        elif kind == "cape":
            w, d, h = 3.0, 2.4, 1.3
            m.box((x, top + h / 2, z), (d, h, w), wall)
            gable(x, top + h, z, w, d, 1.7, roof, over=0.1)
            for dz in (-0.8, 0.8):
                m.box((front - 0.35, top + h + 0.55, z + dz), (0.6, 0.7, 0.6), wall)
                m.prism_at([(-0.38, 0), (0.38, 0), (0, 0.35)], 0.7, roof, (front - 0.35, top + h + 0.9, z + dz), turn=math.pi / 2)
                window(front - 0.05, top + h + 0.55, z + dz, 0.3, 0.35)
            window(front - 0.1, top + 0.7, z - 0.9)
            window(front - 0.1, top + 0.7, z + 0.9)
            door(front - 0.1, top, z, dcol)
        elif kind == "gambrel":
            w, d, h = 2.8, 2.4, 1.5
            barn = C("a83a2a") if rng.random() < 0.6 else wall
            m.box((x, top + h / 2, z), (d, h, w), barn)
            m.prism_at([(-w / 2 - 0.15, 0), (w / 2 + 0.15, 0), (w / 2 - 0.25, 0.8), (0, 1.3), (-w / 2 + 0.25, 0.8)], d + 0.3,
                       C("4a4a52"), (x, top + h, z), turn=math.pi / 2)
            m.box((front + 0.02, top + 0.7, z), (0.04, 1.2, 1.0), trim)
            m.box((front + 0.04, top + 0.7, z), (0.03, 1.1, 0.06), trim)
            window(front - 0.1, top + h + 0.5, z, 0.5, 0.45)
            door(front - 0.1, top, z + 0.95, dcol)
        else:  # shotgun: narrow and deep, a tin roof, a little porch
            w, d, h = 1.7, 2.6, 2.0
            m.box((x, top + h / 2, z), (d, h, w), wall)
            gable(x, top + h, z, w, d, 0.8, C("a0a6ae"), over=0.1)
            for k in range(4):
                m.box((x, top + h + 0.42, z - 0.6 + k * 0.4), (d + 0.3, 0.02, 0.03), C("7a8088"))
            m.box((front + 0.35, top + 0.06, z), (0.7, 0.12, w), C("b4aa98"))
            m.box((front + 0.35, top + 1.7, z), (0.8, 0.06, w + 0.1), C("a0a6ae"))
            for dz in (-0.7, 0.7):
                m.box((front + 0.65, top + 0.85, z + dz), (0.06, 1.7, 0.06), trim)
            window(front - 0.1, top + 1.0, z - 0.45, 0.4, 0.8)
            door(front - 0.1, top, z + 0.35, dcol)

    def yard(x0, top, z):
        """The front garden: a fence, a mailbox, and now and then a car or a pickup in the drive."""
        fx = x0 - 0.35
        if rng.random() < 0.6:
            for k in range(5):
                m.box((fx, top + 0.3, z - 1.5 + k * 0.75), (0.05, 0.6, 0.09), trim)
            m.box((fx, top + 0.45, z - 0.0), (0.04, 0.05, 3.2), trim)
        else:
            for k in range(3):
                m.box((fx, top + 0.35, z - 1.5 + k * 1.5), (0.1, 0.7, 0.1), WOOD)
            for yy in (0.25, 0.55):
                m.box((fx, top + yy, z), (0.05, 0.06, 3.0), WOOD)
        m.box((fx + 0.15, top + 0.5, z + 1.75), (0.05, 1.0, 0.05), WOOD_DARK)
        m.box((fx + 0.15, top + 1.05, z + 1.75), (0.32, 0.2, 0.2), roofs[rng.randrange(len(roofs))])

    def car(x, top, z, pickup):
        col = cars[rng.randrange(len(cars))]
        m.box((x, top + 0.35, z), (1.7, 0.4, 0.8), col)
        if pickup:
            m.box((x + 0.4, top + 0.75, z), (0.7, 0.42, 0.75), col)
            m.box((x + 0.76, top + 0.75, z), (0.02, 0.3, 0.6), GLASS_DARK)
            m.box((x - 0.45, top + 0.6, z), (0.8, 0.1, 0.76), C("3a3a42"))
        else:
            m.box((x, top + 0.72, z), (1.0, 0.36, 0.74), col)
            m.box((x + 0.51, top + 0.72, z), (0.02, 0.28, 0.6), GLASS_DARK)
        for dx in (-0.55, 0.55):
            for dz in (-0.42, 0.42):
                m.cyl((x + dx, top + 0.17, z + dz), 0.17, 0.1, INK, seg=5, m=mu.Matrix.Rotation(math.pi / 2, 4, "X"))

    kinds = ["ranch", "two-storey", "bungalow", "cape", "gambrel", "shotgun"]
    for t in (range(1) if front else range(1, 4)):
        x0 = -20.0 - t * 3.6
        top = 1.3 * (t + 1)
        m.box((x0 - 1.8, top / 2, 2.0), (3.6, top, 44.0), RIDGE_GREENS[t])
        m.box((x0 - 0.05, top - 0.12, 2.0), (0.1, 0.24, 44.0), C("8a7a5a"))
        for k in range(9):
            z = -14.0 + k * 4.0 + rng.uniform(-0.3, 0.3)
            if (k + t) % 3 == 2:
                # A garden lot: a big round tree or two pines, and a swing or a bench.
                if rng.random() < 0.5:
                    m.cyl((x0 - 1.8, top + 0.6, z), 0.12, 1.2, BARK, seg=4)
                    m.ball((x0 - 1.8, top + 1.8, z), 1.0, C("4f7a36"), sq=(1.0, 0.85, 1.0), seg=5, lumpy=0.12)
                else:
                    for dz in (-0.8, 0.9):
                        m.cyl((x0 - 1.8, top + 0.9, z + dz), 0.55, 1.8, C("2f5a3a"), r2=0.05, seg=5)
                m.box((x0 - 0.9, top + 0.25, z + 1.2), (0.4, 0.5, 1.1), WOOD)
                continue
            kind = kinds[(k * 5 + t * 2 + rng.randrange(2)) % len(kinds)]
            house(kind, x0 - 2.1, top, z)
            yard(x0, top, z)
            if rng.random() < 0.45:
                car(x0 - 0.8, top, z + 1.6 if kind != "ranch" else z - 1.9, rng.random() < 0.4)
            if rng.random() < 0.35:
                m.ball((x0 - 3.3, top + 1.3, z - 1.6), 0.6, C("5e8a3e"), seg=4, lumpy=0.1)
        if t == 0:
            for k in range(4):
                z = -12.0 + k * 9.0
                m.rod((x0 - 0.3, top, z), (x0 - 0.3, top + 1.6, z), 0.03, WOOD_DARK)
                m.rod((x0 - 0.3, top, z + 2.6), (x0 - 0.3, top + 1.6, z + 2.6), 0.03, WOOD_DARK)
                m.rod((x0 - 0.3, top + 1.55, z), (x0 - 0.3, top + 1.55, z + 2.6), 0.01, CHALK)
                for i in range(4):
                    m.box((x0 - 0.3, top + 1.3, z + 0.4 + i * 0.6), (0.02, 0.45, 0.35), walls[(i + k) % 5])
    return [m.mesh("Body")]


def woods(m: Part, rng: random.Random, height, count: int, xs: tuple, zs: tuple) -> None:
    """`count` trees on the hill height(x, z), thickest low down: spruce, and round trees in green and russet."""
    made = 0
    while made < count:
        x, z = rng.uniform(*xs), rng.uniform(*zs)
        y = height(x, z) - 0.15
        if y < 0.2 or (y > 8.0 and rng.random() < 0.6):
            continue
        s = rng.uniform(0.8, 1.35)
        if made % 3:
            m.cyl((x, y + 1.6 * s, z), 1.0 * s, 3.2 * s, C("1f4428") if made % 2 else C("2a5630"), r2=0.02, seg=5)
        else:
            m.ball((x, y + 1.5 * s, z), 1.2 * s, (C("3d6a2c"), C("94602a"), C("7a3c26"), C("54802f"))[rng.randrange(4)], sq=(1.1, 0.9, 1.1), seg=5, lumpy=0.14)
        made += 1


def ridge(west: bool = False) -> list:
    """North (or the west arm, a model of its own: from the wild's path only one shows): Windy Pass
    itself, a rolling mountain (flat terraces would read as green slabs in fog). One faceted sheet from
    z -57.5 climbing to a broken crest 9 to 13 m up near z -72 and falling away behind; the lower arm runs down the wild's
    west side; the faces coloured by height and slope: deep woods, russet and gold autumn shoulders, limestone where it is
    steep. Woods of spruce and round trees, and five white wind turbines on the crest, each turbine's blades their own mesh "RotorN"
    (origin on the hub). No part of it can be walked to."""
    m = Part()
    rng = random.Random(6 if west else 5)

    def lump(x, z, size, k):
        return mu.noise.noise(mu.Vector((x / size + k * 7.3, z / size - k * 3.1, k * 1.7)))

    def height(x, z):
        """The north ridge's height (m) at (x, z)."""
        t = (-57.5 - z) / 14.5
        rise = max(0.0, min(1.0, t)) ** 0.85 if t <= 1.0 else max(0.0, 1.0 - (t - 1.0) * 1.05)
        crest = 10.2 + 3.2 * lump(x, 0.0, 15.0, 1) + 2.0 * lump(x, 0.0, 6.0, 2) - 0.05 * abs(x)
        return max(0.0, rise * crest * (1.0 + 0.55 * lump(x, z, 7.0, 3)) + 0.9 * lump(x, z, 3.5, 4) * min(1.0, t * 3))

    def arm(x, z):
        """The west arm's: it climbs away from the wild's ledges."""
        t = max(0.0, min(1.0, (-22.5 - x) / 11.0))
        return max(0.0, t * (5.4 + 3.4 * lump(x, z, 11.0, 5)) * min(1.0, (z + 60.0) / 4.0 + 1.0) * min(1.0, (-19.0 - z) / 5.0))

    greens = [C("244a26"), C("2f5c2c"), C("3d6e30"), C("547f34")]
    autumn = [C("8c5228"), C("94742e")]
    cliff = C("8a7e66")

    def blend(a, b, k):
        return tuple(u + (v - u) * k for u, v in zip(a, b))

    def sheet(xs, zs, fn):
        pts = [[(x + rng.uniform(-0.5, 0.5), z) for x in xs] for z in zs]
        ups = [[fn(x, z) for x, z in row] for row in pts]
        for j in range(len(zs) - 1):
            for i in range(len(xs) - 1):
                quad = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                tri = ((0, 1, 2), (0, 2, 3)) if (i + j) % 2 else ((0, 1, 3), (1, 2, 3))
                for three in tri:
                    corner = [(pts[quad[k][0]][quad[k][1]][0], ups[quad[k][0]][quad[k][1]], pts[quad[k][0]][quad[k][1]][1]) for k in three]
                    if max(c[1] for c in corner) < 0.02:
                        continue
                    a, b, c = (mu.Vector(at(*p)) for p in corner)
                    up = abs((b - a).cross(c - a).normalized().z)
                    mid = [sum(c2[k] for c2 in corner) / 3 for k in range(3)]
                    # Woods darken the hollows, paler grass up top, broad russet shoulders: each colour runs into
                    # the next (a random colour per face reads as patchwork).
                    tone = lump(mid[0], mid[2], 13.0, 6)
                    step = max(0.0, min(2.99, mid[1] / 4.0 + 0.8 * lump(mid[0], mid[2], 5.0, 7)))
                    col = blend(greens[int(step)], greens[int(step) + 1], step - int(step))
                    col = blend(col, blend(autumn[0], autumn[1], 0.5 + lump(mid[0], mid[2], 4.0, 8)), max(0.0, min(0.75, (tone - 0.08) * 4.0)))
                    col = blend(col, cliff, max(0.0, min(0.9, (0.6 - up) * 6.0)))
                    lit = rng.uniform(0.95, 1.05)
                    col = tuple(v * lit for v in col)
                    bm = bmesh.new()
                    f = bm.faces.new([bm.verts.new(v) for v in (a, b, c)])
                    f.normal_update()
                    if f.normal.z < 0:
                        f.normal_flip()
                    m.add(bm, col, recalc=False)

    if west:
        sheet([-40.0, -36.5, -33.5, -30.5, -28.0, -25.5, -22.4], [-61.0 + 3.4 * k for k in range(13)], arm)
        woods(m, rng, arm, 20, (-38, -25), (-57, -23))
        return [m.mesh("Body")]
    sheet([-46 + 2.5 * k for k in range(38)], [-57.4, -59.2, -61.2, -63.4, -65.6, -67.8, -70.0, -72.0, -74.4, -78.0, -84.0], height)
    woods(m, rng, height, 58, (-44, 44), (-75, -59.5))
    rotors = []
    for n, (x, z) in enumerate([(-27, -71.5), (1, -72), (27, -71.5), (-13, -66), (14, -66.5)], start=1):
        base = height(x, z) - 0.6
        m.cyl((x, base + 8.75, z), 0.45, 17.5, C("e4e6e6"), r2=0.25, seg=8)
        m.box((x, base + 17.6, z - 0.3), (0.8, 0.7, 1.6), C("e4e6e6"))
        m.bulb((x, base + 18.05, z - 0.5), 0.16, C("ff2a1c"))
        r = Part()
        r.ball((0, 0, 0.3), 0.32, C("e4e6e6"), seg=8)
        for k in range(3):
            a = 2 * math.pi * k / 3
            r.prism_at(spun([(-0.25, 0.2), (0.25, 0.2), (0.12, 5.2), (-0.05, 5.2)], a), 0.12, C("e4e6e6"), (0, 0, 0.35))
        ob = r.mesh("Rotor%d" % n)
        ob.location = at(x, base + 17.6, z + 0.55)
        rotors.append(ob)
    return [m.mesh("Body")] + rotors


BUILDERS = {
    "gale-sign": gale_sign, "theatre": theatre, "depot": depot, "guitar-statue": guitar_statue,
    "windpump": windpump, "cave-knoll": cave_knoll, "grandstand": grandstand, "track-bank": track_bank, "town-shadows": town_shadows,
    "rail-yard": rail_yard, "hill-houses": hill_houses, "ridge": ridge, "ridge-west": lambda: ridge(True), "hill-front": lambda: hill_houses(True), "flood-beams": flood_beams, "rock-arch": rock_arch,
}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name in argv or list(BUILDERS):
        reset()
        obs = BUILDERS[name]()
        print("COSTS %s %s" % (name, sorted(COSTS.items(), key=lambda kv: -kv[1])))
        export(obs, os.path.join(OUT, "%s.glb" % name))


if __name__ == "__main__":
    main()
