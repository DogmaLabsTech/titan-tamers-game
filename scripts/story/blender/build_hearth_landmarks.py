"""Builds Hearthfield's landmarks in headless Blender, as
assets/story/places/hearth/<name>.glb: in the town the depot (ticket office, platform, canopy), the
caboose, the clock tower, the mural wall, Garden Park's footbridge and culvert arch, and the deer arch
(the gate); in Whisper Meadow the fishing dock, the picnic shelter, the deer lookout and the fossil dig
(with its tent, sieve table, bones and the mastodon in the bank).

Run from the repo root:
  blender -b --factory-startup -P scripts/story/blender/build_hearth_landmarks.py -- \
      --out assets/story/places/hearth --blend-dir <scratch folder> [--only caboose,clock-tower]

Each model's origin is its middle on the ground, its front facing south (+z); HearthTown (scripts/story/
hearth_town.gd) says where it stands, how it is turned and what it blocks. A model may have more mesh
nodes than its body: the clock tower's hands ("HourHand0".."MinuteHand3", each turning round its face's
middle), and in the wild area separate parts ("Part*") whose origin is their own foot, so the scene can
stand each on the rolling ground where it is. Legs, posts and walls reach well below the origin, so they
meet the ground where it falls away. The deer arch is skinned like the plain town gate (build_gate.py; bones "frame",
"door_left", "door_right"): scripts/story/gate.gd swings its doors.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hearth_kit import *  # noqa: E402,F401,F403
from hearth_kit import Model, args, at, export, GLOW  # noqa: E402

RAIL_TOP = 0.45          # HearthTown.RAIL_TOP: the other half's rails
RAIL_GAUGE = 1.0
PLATFORM_TOP = 0.3       # HearthTown.PLATFORM_TOP
POST_X = 1.92            # TownLayout.GATE_POST_X
HINGE_X = 1.6
# The arch's deer is drawn at this size, so its wings top out near 4.9 m.
DEER_SCALE = 0.62
GATE_WIDE = 4.5


def part(m: Model, name: str, foot: tuple) -> bpy.types.Object:
    """Finishes `m` as a separate part whose origin is `foot` (Godot, from the landmark's middle)."""
    ob = m.finish()
    ob.name = name
    ob.data.transform(Matrix.Translation(-at(*foot)))
    ob.location = at(*foot)
    return ob


# ================================================================ the depot
def depot() -> list:
    m = Model("Depot", seed=21)
    px0, px1, pz0, pz1 = -4.5, 4.5, -1.25, 1.25
    # The platform: a limestone edge, old planks, a painted yellow line along the rail side.
    m.span((px0, px1), (-0.3, PLATFORM_TOP - 0.06), (pz0, pz1), LIMESTONE_DARK)
    m.span((px0 - 0.03, px1 + 0.03), (PLATFORM_TOP - 0.1, PLATFORM_TOP - 0.04), (pz1 - 0.25, pz1 + 0.03), LIMESTONE)
    planks = ["9a7a5a", "8a6a4c", "a8886a"]
    for k in range(22):
        x = px0 + 0.05 + k * (px1 - px0 - 0.1) / 22
        m.span((x, x + (px1 - px0 - 0.1) / 22 - 0.02), (PLATFORM_TOP - 0.06, PLATFORM_TOP), (pz0 + 0.02, pz1 - 0.25), planks[k % 3])
    m.span((px0, px1), (PLATFORM_TOP - 0.04, PLATFORM_TOP - 0.035), (pz1 - 0.2, pz1 - 0.1), "f2c83a")
    # The ticket office (x -3.5 .. 0.5): brick, limestone sills, market-green trim, a slate roof with a
    # cross gable on the rail side holding the "Hearthfield" board, a chimney.
    ox0, ox1, oz0, oz1, top = -3.5, 0.5, -1.15, 1.15, 2.9
    m.span((ox0, ox1), (PLATFORM_TOP, top), (oz0, oz1), BRICK)
    m.span((ox0 - 0.03, ox1 + 0.03), (PLATFORM_TOP, PLATFORM_TOP + 0.3), (oz0 - 0.03, oz1 + 0.03), BRICK_DARK)
    m.span((ox0 - 0.04, ox1 + 0.04), (top - 0.14, top), (oz0 - 0.04, oz1 + 0.04), GREEN)
    for (x0, x1) in ((-3.2, -2.5), (-0.3, 0.2)):
        m.span((x0, x1), (1.0, 2.3), (oz1 - 0.03, oz1 + 0.005), WINDOW, GLOW)
        m.span((x0 - 0.06, x1 + 0.06), (0.94, 1.0), (oz1, oz1 + 0.08), LIMESTONE)
        m.span((x0 - 0.06, x1 + 0.06), (2.3, 2.38), (oz1, oz1 + 0.05), LIMESTONE)
        m.span(((x0 + x1) / 2 - 0.015, (x0 + x1) / 2 + 0.015), (1.0, 2.3), (oz1, oz1 + 0.02), GREEN)
        m.span((x0 - 0.0, x1), (1.63, 1.67), (oz1, oz1 + 0.02), GREEN)
    # The ticket window with bars, a little shelf and a bell, its sign "Tickets".
    tx = -1.5
    m.span((tx - 0.45, tx + 0.45), (1.05, 1.95), (oz1 - 0.03, oz1 + 0.005), WINDOW, GLOW)
    m.span((tx - 0.52, tx + 0.52), (1.95, 2.03), (oz1, oz1 + 0.06), LIMESTONE)
    m.span((tx - 0.55, tx + 0.55), (0.98, 1.05), (oz1, oz1 + 0.22), WOOD)
    for k in range(7):
        bx = tx - 0.39 + k * 0.13
        m.span((bx - 0.01, bx + 0.01), (1.05, 1.95), (oz1 + 0.01, oz1 + 0.03), IRON)
    m.cylinder((tx + 0.38, 1.05, oz1 + 0.12), 0.06, 0.05, BRASS, top=0.03, sides=8)
    m.ball((tx + 0.38, 1.12, oz1 + 0.12), 0.015, BRASS, detail=6)
    m.sign("Tickets", (tx, 2.18, oz1), 0.7, 0.2, GREEN, BUTTER)
    # The door on the town side and a bench-height timetable board by the ticket window.
    m.span((-2.2, -1.4), (PLATFORM_TOP, 2.3), (oz0 - 0.005, oz0 + 0.03), GREEN)
    m.sign("Trains soon!", (-0.9 + 1.25, 1.45, oz1), 0.5, 0.36, "1f2a33", WHITE, edge=GREEN, depth=0.03)
    # The roof: slate, its ridge east-west, a cross gable over the ticket window, green brackets.
    m.roof((ox0 - 0.35, ox1 + 0.35), (oz0 - 0.4, oz1 + 0.4), top - 0.05, 3.95, 0.08, SLATE, along="x")
    m.gable((tx - 0.9, tx + 0.9), top, 3.75, (oz1 - 0.1, oz1 + 0.02), BRICK)
    m.roof((tx - 1.05, tx + 1.05), (oz1 - 0.6, oz1 + 0.35), top - 0.08, 3.8, 0.07, SLATE_DARK, along="z")
    m.sign("Hearthfield", (tx, 3.17, oz1 + 0.02), 1.3, 0.3, GREEN, BUTTER, edge=WHITE, depth=0.04)
    for bx in (ox0 + 0.1, ox1 - 0.1, tx - 0.75, tx + 0.75):
        m.plate([(bx - 0.05, top - 0.05), (bx + 0.05, top - 0.05), (bx + 0.05, top - 0.45)], oz1, oz1 + 0.35, GREEN)
    m.span((-0.9, -0.4), (3.2, 4.4), (-0.55, -0.05), BRICK)
    m.span((-0.95, -0.35), (4.4, 4.48), (-0.6, 0.0), LIMESTONE)
    # The long canopy east and west of the office: green standing-seam roof on green iron posts with
    # curly brackets, a sawtooth valance, a station clock hanging under it.
    cy = 3.0
    for (x0, x1) in ((px0, ox0), (ox1, px1)):
        m.quad_slab([(x0, cy + 0.2, pz0 - 0.1), (x1, cy + 0.2, pz0 - 0.1), (x1, cy, pz1 + 0.25), (x0, cy, pz1 + 0.25)], 0.06, GREEN)
        n = max(int((x1 - x0) / 0.3), 1)
        for k in range(n + 1):
            sx = x0 + k * (x1 - x0) / n
            m.rod((sx, cy + 0.27, pz0 - 0.1), (sx, cy + 0.07, pz1 + 0.25), 0.012, GREEN_DARK, sides=3)
        for k in range(n):
            vx = x0 + (k + 0.5) * (x1 - x0) / n
            m.plate([(vx - 0.14, cy), (vx + 0.14, cy), (vx, cy - 0.2)], pz1 + 0.22, pz1 + 0.25, WHITE)
        m.span((x0, x1), (cy - 0.03, cy + 0.02), (pz1 + 0.2, pz1 + 0.25), GREEN_DARK)
    for pxx in (px0 + 0.15, -4.0 + 1.2, 1.9, 3.2, px1 - 0.15):
        if ox0 - 0.2 < pxx < ox1 + 0.2:
            continue
        m.cylinder((pxx, PLATFORM_TOP, pz1 - 0.45), 0.07, cy - PLATFORM_TOP, GREEN, sides=8)
        m.cylinder((pxx, PLATFORM_TOP, pz1 - 0.45), 0.11, 0.25, GREEN_DARK, sides=8, smooth=False)
        m.rod((pxx, cy - 0.5, pz1 - 0.45), (pxx, cy, pz1 - 0.05), 0.025, GREEN, sides=4)
        m.rod((pxx, cy - 0.5, pz1 - 0.45), (pxx, cy, pz0 + 0.1), 0.025, GREEN, sides=4)
    # The station clock under the canopy (lit at night).
    ckx = 2.55
    m.rod((ckx, cy, pz1 - 0.45), (ckx, cy - 0.35, pz1 - 0.45), 0.02, IRON, sides=4)
    for face in (1, -1):
        m.turned(0.0 if face > 0 else 180.0, (ckx, 0.0, pz1 - 0.45), lambda: (
            m.disc((ckx, cy - 0.62, pz1 - 0.4), 0.26, 0.04, GREEN, sides=14),
            m.disc((ckx, cy - 0.62, pz1 - 0.36), 0.21, 0.01, "fffbea", sides=14, slot=GLOW),
            m.span((ckx - 0.012, ckx + 0.012), (cy - 0.63, cy - 0.47), (pz1 - 0.35, pz1 - 0.34), IRON),
            m.span((ckx - 0.012, ckx + 0.1), (cy - 0.633, cy - 0.607), (pz1 - 0.35, pz1 - 0.34), IRON)))
    # A luggage scale and a mail sack by the office's east wall, a lamp on the office's corner.
    m.span((0.65, 1.05), (PLATFORM_TOP, PLATFORM_TOP + 0.08), (-0.2, 0.2), IRON)
    m.span((0.82, 0.88), (PLATFORM_TOP, PLATFORM_TOP + 1.0), (-0.2, -0.14), IRON)
    m.disc((0.85, PLATFORM_TOP + 1.05, -0.14), 0.12, 0.03, "fffbea", sides=10)
    m.ball((1.35, PLATFORM_TOP + 0.25, -0.6), 0.28, "c9b48a", squash=(1.0, 0.9, 0.8), detail=8, smooth=False)
    m.rod((ox1 + 0.02, 2.4, oz1 - 0.1), (ox1 + 0.3, 2.5, oz1 - 0.1), 0.02, IRON, sides=4)
    m.cylinder((ox1 + 0.3, 2.25, oz1 - 0.1), 0.09, 0.22, GREEN, top=0.05, sides=8)
    m.ball((ox1 + 0.3, 2.25, oz1 - 0.1), 0.06, WINDOW, detail=6, slot=GLOW)
    return [m.finish()]


# ================================================================ the caboose
def caboose() -> list:
    m = Model("Caboose", seed=22)
    L, W = 4.4, 2.3
    deck = RAIL_TOP + 0.6
    # Two trucks on the rails: wheels, side frames, axle boxes.
    for tx in (-1.45, 1.45):
        for side in (-1, 1):
            z = side * RAIL_GAUGE / 2
            for wx in (tx - 0.45, tx + 0.45):
                m.cylinder((wx, RAIL_TOP + 0.3, z - 0.05), 0.3, 0.1, IRON, sides=12, axis="south")
            m.span((tx - 0.75, tx + 0.75), (RAIL_TOP + 0.18, RAIL_TOP + 0.42), (z + side * 0.06, z + side * 0.14), "1c1e20")
            for wx in (tx - 0.45, tx + 0.45):
                m.span((wx - 0.1, wx + 0.1), (RAIL_TOP + 0.22, RAIL_TOP + 0.42), (z + side * 0.14, z + side * 0.2), "333638")
        m.span((tx - 0.3, tx + 0.3), (RAIL_TOP + 0.42, deck - 0.05), (-0.55, 0.55), "1c1e20")
    # The frame, the end platforms with rails, steps and the couplers.
    m.span((-L / 2 - 0.55, L / 2 + 0.55), (deck - 0.16, deck), (-W / 2, W / 2), "1c1e20")
    for side in (-1, 1):
        ex = side * (L / 2 + 0.3)
        m.span((ex - 0.25, ex + 0.25), (deck, deck + 0.04), (-W / 2 + 0.05, W / 2 - 0.05), WOOD_DARK)
        m.span((side * (L / 2 + 0.55) - 0.03, side * (L / 2 + 0.55) + 0.03), (deck, deck + 0.95), (-W / 2 + 0.05, W / 2 - 0.05), "1c1e20")
        m.span((side * (L / 2 + 0.55) - 0.04, side * (L / 2 + 0.55) + 0.04), (deck + 0.9, deck + 0.96), (-W / 2, W / 2), "f2c83a")
        for k in range(5):
            z = -W / 2 + 0.25 + k * (W - 0.5) / 4
            m.span((side * (L / 2 + 0.55) - 0.015, side * (L / 2 + 0.55) + 0.015), (deck, deck + 0.9), (z - 0.015, z + 0.015), "1c1e20")
        for z in (-W / 2 + 0.12, W / 2 - 0.12):
            m.span((ex - 0.2, ex + 0.2), (deck - 0.45, deck - 0.41), (z - 0.1, z + 0.1), "1c1e20")
            m.span((ex - 0.2, ex + 0.2), (deck - 0.8, deck - 0.76), (z - 0.1, z + 0.1), "1c1e20")
            m.span((ex - 0.22, ex - 0.19), (deck - 0.82, deck), (z - 0.1, z + 0.1), "1c1e20")
            m.span((ex + 0.19, ex + 0.22), (deck - 0.82, deck), (z - 0.1, z + 0.1), "1c1e20")
        m.span((side * (L / 2 + 0.55), side * (L / 2 + 0.85)), (deck - 0.35, deck - 0.2), (-0.1, 0.1), "333638")
    # The brake wheel on the east platform, the lantern on the west one (lit at night).
    m.rod((L / 2 + 0.45, deck, 0.4), (L / 2 + 0.45, deck + 1.15, 0.4), 0.025, "1c1e20", sides=4)
    m.ring((L / 2 + 0.45, deck + 1.15, 0.4), 0.2, 0.02, "1c1e20", sides=10, tube_sides=3, axis="up")
    m.span((-L / 2 - 0.62, -L / 2 - 0.5), (deck + 0.9, deck + 1.0), (0.55, 0.67), "1c1e20")
    m.span((-L / 2 - 0.7, -L / 2 - 0.48), (deck + 1.0, deck + 1.28), (0.5, 0.72), RED, )
    m.span((-L / 2 - 0.705, -L / 2 - 0.475), (deck + 1.05, deck + 1.23), (0.53, 0.69), "ffd27a", GLOW)
    m.cylinder((-L / 2 - 0.59, deck + 1.28, 0.61), 0.08, 0.1, "1c1e20", top=0.02, sides=6)
    # The red body with its windows (lit at night), a door at each end, the yellow lettering stripe.
    top = deck + 2.0
    m.span((-L / 2, L / 2), (deck, top), (-W / 2, W / 2), RED)
    for z in (-W / 2, W / 2):
        s = 1 if z > 0 else -1
        for wx in (-1.3, 0.0, 1.3):
            if wx == 0.0:
                continue
            m.span((wx - 0.28, wx + 0.28), (deck + 0.95, deck + 1.6), (z - s * 0.01, z + s * 0.012) if s > 0 else (z - 0.012, z + 0.01), WINDOW, GLOW)
            m.span((wx - 0.33, wx + 0.33), (deck + 0.9, deck + 0.95), (z, z + s * 0.05) if s > 0 else (z - 0.05, z), WHITE)
        m.span((-L / 2 + 0.1, L / 2 - 0.1), (deck + 0.35, deck + 0.55), (z, z + s * 0.012) if s > 0 else (z - 0.012, z), "f2c83a")
    for z in (-W / 2, W / 2):
        s_ = 1 if z > 0 else -1
        for k in range(15):
            bx = -L / 2 + 0.15 + k * (L - 0.3) / 14
            if any(abs(bx - wx) < 0.36 for wx in (-1.3, 1.3)):
                m.span((bx - 0.012, bx + 0.012), (deck + 0.55, deck + 0.9), (z, z + s_ * 0.01) if s_ > 0 else (z - 0.01, z), RED_DARK)
                m.span((bx - 0.012, bx + 0.012), (deck + 1.6, top - 0.05), (z, z + s_ * 0.01) if s_ > 0 else (z - 0.01, z), RED_DARK)
            else:
                m.span((bx - 0.012, bx + 0.012), (deck + 0.55, top - 0.05), (z, z + s_ * 0.01) if s_ > 0 else (z - 0.01, z), RED_DARK)
        for gx in (-L / 2 + 0.1, L / 2 - 0.1):
            m.span((gx - 0.015, gx + 0.015), (deck + 0.6, deck + 1.5), (z + s_ * 0.03 - 0.015, z + s_ * 0.03 + 0.015), "f2c83a")
    m.words("Rail Line No. 1", (0.0, deck + 0.45, W / 2 + 0.012), 0.16, RED_DARK, 0.006, max_width=2.6)
    m.words("Rail Line No. 1", (0.0, deck + 0.45, -W / 2 - 0.012), 0.16, RED_DARK, 0.006, max_width=2.6, turn=180.0)
    for side in (-1, 1):
        ex = side * L / 2
        m.span((ex - 0.01, ex + 0.01) if side < 0 else (ex - 0.01, ex + 0.01), (deck, deck + 1.85), (-0.38, 0.38), RED_DARK)
        m.span((ex + side * 0.005 - 0.012, ex + side * 0.005 + 0.012), (deck + 1.0, deck + 1.6), (-0.25, 0.25), WINDOW, GLOW)
    # The roof, its walkway, ladders at the ends, the lookout cupola with lit windows.
    m.roof((-L / 2 - 0.6, L / 2 + 0.6), (-W / 2 - 0.12, W / 2 + 0.12), top, top + 0.22, 0.05, "6b2a22", along="x")
    m.span((-L / 2 - 0.5, L / 2 + 0.5), (top + 0.27, top + 0.3), (-0.18, 0.18), WOOD_DARK)
    cx0, cx1 = -0.75, 0.75
    m.span((cx0, cx1), (top + 0.2, top + 0.95), (-W / 2 + 0.05, W / 2 - 0.05), RED)
    for z in (-W / 2 + 0.05, W / 2 - 0.05):
        s = 1 if z > 0 else -1
        for wx in (-0.38, 0.38):
            m.span((wx - 0.22, wx + 0.22), (top + 0.42, top + 0.82), (z - 0.012, z + 0.012), WINDOW, GLOW)
    for side in (-1, 1):
        m.span((side * 0.75 - 0.01, side * 0.75 + 0.01), (top + 0.42, top + 0.82), (-0.55, 0.55), WINDOW, GLOW)
    m.roof((cx0 - 0.15, cx1 + 0.15), (-W / 2 - 0.05, W / 2 + 0.05), top + 0.95, top + 1.12, 0.05, "6b2a22", along="x")
    m.cylinder((0.3, top + 1.1, -0.3), 0.07, 0.3, "1c1e20", sides=6)
    m.cylinder((0.3, top + 1.4, -0.3), 0.12, 0.07, "1c1e20", top=0.04, sides=6)
    for side in (-1, 1):
        lx = side * (L / 2 + 0.02)
        for z in (-0.3, 0.3):
            m.span((lx - 0.015, lx + 0.015) if side > 0 else (lx - 0.015, lx + 0.015), (deck + 0.2, top + 0.3), (z - 0.015, z + 0.015), "1c1e20")
        for k in range(8):
            m.span((lx, lx + side * 0.05) if side > 0 else (lx - 0.05, lx), (deck + 0.3 + k * 0.25, deck + 0.32 + k * 0.25), (-0.3, 0.3), "1c1e20")
    return [m.finish()]


# ================================================================ the clock tower
def clock_tower() -> list:
    m = Model("ClockTower", seed=23)
    h = 1.1
    base_top, clock_top, cornice_top, belfry_top = 5.0, 6.6, 6.85, 8.25
    m.span((-h - 0.08, h + 0.08), (0.0, 0.45), (-h - 0.08, h + 0.08), LIMESTONE_DARK)
    m.span((-h, h), (0.45, base_top), (-h, h), BRICK)
    # The stone plaque at its foot, on the plinth in front of the blind door.
    m.span((-0.7, 0.7), (0.0, 0.42), (h + 0.08, h + 0.3), LIMESTONE_DARK)
    m.sign("Learn. Play. Grow.", (0.0, 0.25, h + 0.3), 1.2, 0.26, LIMESTONE, NAVY, depth=0.03)
    # Limestone quoins up the corners, string courses, a blind arched door and two slit windows.
    for k in range(10):
        y = 0.55 + k * 0.45
        w = 0.32 if k % 2 == 0 else 0.22
        for (cx, cz) in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            m.span((cx * h - (w if cx > 0 else -0.02) if cx > 0 else -h - 0.02, cx * h + 0.02 if cx > 0 else -h + w),
                   (y, y + 0.3), (cz * h - (0.02 if cz < 0 else w) if cz > 0 else -h - 0.02, h + 0.02 if cz > 0 else -h + w), LIMESTONE)
    for y in (2.6, base_top - 0.1):
        m.span((-h - 0.05, h + 0.05), (y, y + 0.12), (-h - 0.05, h + 0.05), LIMESTONE)
    m.arched_pane(0.0, 0.45, 0.9, 1.7, h - 0.02, h + 0.004, GREEN_DARK)
    m.arch(0.0, 1.7, 0.45, 0.58, h, h + 0.05, LIMESTONE, sides=6)
    for y in (3.1,):
        for (face, piv) in ((0.0, (0, 0, 0)), (90.0, (0, 0, 0)), (-90.0, (0, 0, 0)), (180.0, (0, 0, 0))):
            m.turned(face, piv, lambda y=y: m.arched_pane(0.0, y, 0.24, y + 0.9, h - 0.02, h + 0.004, WINDOW, GLOW, sides=4))
    # The clock stage: limestone, a blue-and-gold clock face on all four sides (lit at night).
    m.span((-h - 0.05, h + 0.05), (base_top, clock_top), (-h - 0.05, h + 0.05), LIMESTONE)
    for face in (0.0, 90.0, 180.0, 270.0):
        m.turned(face, (0.0, 0.0, 0.0), lambda: (
            m.disc((0.0, 5.8, h + 0.05), 0.68, 0.05, GOLD, sides=20),
            m.disc((0.0, 5.8, h + 0.1), 0.6, 0.02, NAVY, sides=20),
            m.disc((0.0, 5.8, h + 0.12), 0.52, 0.015, "fffbea", sides=20, slot=GLOW),
            [m.span((0.46 * math.sin(k * math.pi / 6) - 0.02, 0.46 * math.sin(k * math.pi / 6) + 0.02),
                    (5.8 + 0.46 * math.cos(k * math.pi / 6) - 0.04, 5.8 + 0.46 * math.cos(k * math.pi / 6) + 0.04),
                    (h + 0.135, h + 0.145), NAVY) for k in range(12)]))
    m.span((-h - 0.15, h + 0.15), (clock_top, cornice_top), (-h - 0.15, h + 0.15), LIMESTONE)
    for k in range(9):
        for face in (0.0, 90.0, 180.0, 270.0):
            m.turned(face, (0.0, 0.0, 0.0), lambda k=k: m.span((-h + 0.05 + k * 0.26, -h + 0.15 + k * 0.26), (clock_top - 0.12, clock_top),
                                                            (h + 0.05, h + 0.12), LIMESTONE_DARK))
    # The open white belfry with a bell, the verdigris dome and a gold finial.
    bh = h - 0.15
    for (cx, cz) in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        m.span((cx * bh - 0.13, cx * bh + 0.13), (cornice_top, belfry_top), (cz * bh - 0.13, cz * bh + 0.13), WHITE)
    for face in (0.0, 90.0, 180.0, 270.0):
        m.turned(face, (0.0, 0.0, 0.0), lambda: (
            m.arch(0.0, belfry_top - 0.65, 0.6, 0.72, bh - 0.05, bh + 0.05, WHITE, sides=6),
            m.span((-bh, bh), (cornice_top, cornice_top + 0.35), (bh - 0.04, bh + 0.04), WHITE)))
    m.span((-bh - 0.15, bh + 0.15), (belfry_top - 0.05, belfry_top + 0.12), (-bh - 0.15, bh + 0.15), WHITE)
    m.span((-0.06, 0.06), (belfry_top - 0.2, belfry_top), (-0.06, 0.06), IRON)
    m.cylinder((0.0, cornice_top + 0.75, 0.0), 0.36, 0.55, BRASS, top=0.18, sides=12)
    m.ball((0.0, cornice_top + 0.73, 0.0), 0.07, BRASS, detail=6)
    m.cylinder((0.0, belfry_top + 0.12, 0.0), 0.95, 0.12, VERDIGRIS_DARK, sides=16)
    m.dome((0.0, belfry_top + 0.24, 0.0), 0.88, VERDIGRIS, rings=4, sides=16, squash=1.05)
    m.cylinder((0.0, belfry_top + 1.1, 0.0), 0.08, 0.2, GOLD, sides=8)
    m.ball((0.0, belfry_top + 1.35, 0.0), 0.08, GOLD, detail=8)
    m.cylinder((0.0, belfry_top + 1.4, 0.0), 0.015, 0.25, GOLD, sides=4)
    body = m.finish()
    # The hands: one hour and one minute hand per face, each an object whose origin is its face's middle.
    hands = []
    for i, face in enumerate((0.0, 90.0, 180.0, 270.0)):
        for kind, length, width, depth in (("HourHand", 0.3, 0.05, 0.16), ("MinuteHand", 0.44, 0.035, 0.175)):
            hm = Model("%s%d" % (kind, i))
            hm.plate([(-width / 2, -0.06), (width / 2, -0.06), (width / 2 * 0.6, length), (0.0, length + 0.04), (-width / 2 * 0.6, length)],
                     h + depth - 0.01, h + depth, NAVY)
            hm.cylinder((0.0, 0.0, h + depth - 0.01), 0.04, 0.012, GOLD, sides=8, axis="south")
            ob = hm.finish()
            rot = Matrix.Rotation(math.radians(face), 4, "Z")
            ob.data.transform(rot)
            ob.location = at(0.0, 5.8, 0.0)
            hands.append(ob)
    return [body] + hands


# ================================================================ the mural wall
def mural_wall() -> list:
    m = Model("MuralWall", seed=24)
    L, H, T = 10.0, 2.4, 0.5
    f = T / 2
    m.span((-L / 2, L / 2), (0.0, H), (-T / 2, T / 2), BRICK)
    m.span((-L / 2 - 0.03, L / 2 + 0.03), (0.0, 0.2), (-T / 2 - 0.03, T / 2 + 0.03), BRICK_DARK)
    # The brick cap, with a few bricks missing.
    gaps = {3, 11, 12, 26}
    for k in range(34):
        if k in gaps:
            continue
        x = -L / 2 + k * L / 34
        m.span((x + 0.01, x + L / 34 - 0.01), (H, H + 0.1), (-T / 2 - 0.04, T / 2 + 0.04), BRICK_LIGHT if k % 3 else BRICK_DARK)
    # The mural, painted on the town side: a sky, blue mountains, the red caboose on its rails, a
    # winged deer leaping, three friendly titans, the sun, and the painters' handprints.
    z = f
    m.span((-L / 2 + 0.2, L / 2 - 0.2), (0.3, H - 0.1), (z, z + 0.004), "9fd2ec")
    m.span((-L / 2 + 0.2, L / 2 - 0.2), (0.3, 0.75), (z + 0.004, z + 0.008), "7cbf4a")
    for (cx, w, top, col) in ((-3.6, 3.2, 2.05, "4d6fb5"), (-1.2, 3.6, 2.2, "3d5ea3"), (1.8, 3.4, 1.95, "5a7fc0"), (3.9, 2.4, 1.75, "4d6fb5")):
        m.plate([(max(cx - w / 2, -L / 2 + 0.2), 0.75), (min(cx + w / 2, L / 2 - 0.2), 0.75), (cx, top)], z + 0.008, z + 0.012, col)
        m.plate([(cx - 0.25, top - 0.22), (cx + 0.25, top - 0.22), (cx, top)], z + 0.012, z + 0.016, WHITE)
    m.disc((3.6, 1.95, z + 0.008), 0.28, 0.006, "ffd640", sides=14)
    # The caboose on its rails.
    cx, cy = -2.6, 0.62
    m.span((cx - 1.1, cx + 1.1), (cy - 0.04, cy), (z + 0.016, z + 0.02), "333638")
    m.span((cx - 0.75, cx + 0.75), (cy + 0.12, cy + 0.62), (z + 0.016, z + 0.02), RED)
    m.span((cx - 0.3, cx + 0.3), (cy + 0.62, cy + 0.82), (z + 0.016, z + 0.02), RED)
    for wx in (-0.45, 0.0, 0.45):
        m.span((cx + wx - 0.1, cx + wx + 0.1), (cy + 0.35, cy + 0.5), (z + 0.02, z + 0.024), "ffe2a0")
    m.span((cx - 0.7, cx + 0.7), (cy + 0.2, cy + 0.26), (z + 0.02, z + 0.024), "f2c83a")
    for wx in (-0.45, 0.45):
        m.disc((cx + wx, cy + 0.1, z + 0.02), 0.1, 0.006, "1c1e20", sides=10)
    # The winged deer, leaping.
    dx, dy = 0.6, 1.25
    deer = "b8774a"
    m.plate([(dx - 0.45, dy - 0.05), (dx + 0.35, dy - 0.05), (dx + 0.45, dy + 0.18), (dx - 0.4, dy + 0.18)], z + 0.016, z + 0.02, deer)
    m.plate([(dx + 0.3, dy + 0.1), (dx + 0.45, dy + 0.12), (dx + 0.62, dy + 0.48), (dx + 0.5, dy + 0.52)], z + 0.016, z + 0.02, deer)
    m.plate([(dx + 0.5, dy + 0.44), (dx + 0.8, dy + 0.5), (dx + 0.78, dy + 0.58), (dx + 0.52, dy + 0.6)], z + 0.016, z + 0.02, deer)
    for (a, b) in (((dx - 0.4, dy), (dx - 0.75, dy - 0.3)), ((dx - 0.3, dy), (dx - 0.5, dy - 0.38)),
                   ((dx + 0.3, dy), (dx + 0.6, dy - 0.32)), ((dx + 0.2, dy), (dx + 0.35, dy - 0.4))):
        m.plate([(a[0] - 0.03, a[1]), (a[0] + 0.03, a[1]), (b[0] + 0.02, b[1]), (b[0] - 0.02, b[1])], z + 0.016, z + 0.02, deer)
    for (a, b) in (((dx + 0.58, dy + 0.58), (dx + 0.5, dy + 0.8)), ((dx + 0.64, dy + 0.58), (dx + 0.72, dy + 0.8))):
        m.plate([(a[0] - 0.015, a[1]), (a[0] + 0.015, a[1]), (b[0] + 0.01, b[1]), (b[0] - 0.01, b[1])], z + 0.016, z + 0.02, "6b4a2a")
    for k, (lift, reach) in enumerate(((0.75, -0.2), (0.6, 0.05), (0.45, 0.25))):
        m.plate([(dx - 0.1, dy + 0.15), (dx + 0.15, dy + 0.15), (dx + reach + 0.1, dy + lift), (dx + reach - 0.35, dy + lift - 0.05)],
                z + 0.02 + 0.002 * k, z + 0.024 + 0.002 * k, ["fffbea", "f4ecd6", "e8dcc4"][k])
    # Three friendly titans (our own round shapes): a leafy green one, a blue drop, an ember-orange one.
    for (tx, col, ear) in ((2.3, "6fbf3a", "3f7a22"), (3.15, "4aa6e0", "2a6fa8"), (4.0, "f28c3c", "c4552a")):
        m.disc((tx, 0.95, z + 0.016), 0.3, 0.006, col, sides=12)
        m.plate([(tx - 0.22, 1.12), (tx - 0.08, 1.2), (tx - 0.2, 1.42)], z + 0.016, z + 0.02, ear)
        m.plate([(tx + 0.08, 1.2), (tx + 0.22, 1.12), (tx + 0.2, 1.42)], z + 0.016, z + 0.02, ear)
        for ex in (-0.1, 0.1):
            m.disc((tx + ex, 1.0, z + 0.022), 0.05, 0.004, WHITE, sides=8)
            m.disc((tx + ex, 1.0, z + 0.026), 0.025, 0.004, "1c1e20", sides=6)
        m.plate([(tx - 0.08, 0.86), (tx + 0.08, 0.86), (tx, 0.8)], z + 0.022, z + 0.026, "7a2a3a")
    # The painters' handprints at the bottom corner.
    for k, col in enumerate(("e1383f", "ffd640", "2f6bb5", "f56bad")):
        hx_, hy = -4.5 + k * 0.26, 0.38 + 0.06 * (k % 2)
        m.disc((hx_, hy, z + 0.008), 0.07, 0.004, col, sides=8)
        for fi in range(4):
            a = math.radians(55 + fi * 25)
            m.plate([(hx_ + math.cos(a) * 0.06 - 0.012, hy + math.sin(a) * 0.06), (hx_ + math.cos(a) * 0.06 + 0.012, hy + math.sin(a) * 0.06),
                     (hx_ + math.cos(a) * 0.12, hy + math.sin(a) * 0.12)], z + 0.008, z + 0.012, col)
    return [m.finish()]


# ================================================================ Garden Park: footbridge and culvert
def footbridge() -> list:
    m = Model("Footbridge", seed=25)
    half_w, half_l = 0.8, 1.7
    # The deck: limestone slabs, level with the lawn at the ends and a hand higher in the middle.
    n = 8
    for k in range(n):
        z0 = -half_l + k * 2 * half_l / n
        z1 = z0 + 2 * half_l / n
        lift = lambda z: 0.08 * (1.0 - (z / half_l) ** 2)  # noqa: E731
        m.quad_slab([(-half_w, lift(z0) - 0.04, z0), (half_w, lift(z0) - 0.04, z0), (half_w, lift(z1) - 0.04, z1 - 0.01),
                     (-half_w, lift(z1) - 0.04, z1 - 0.01)], 0.045, LIMESTONE if k % 2 else "ddd0b6")
    # The stone arch underneath (in the creek's dip) and its spandrels.
    for side in (-1, 1):
        x0, x1 = side * half_w - 0.02, side * half_w + side * 0.02
        m.turned(90.0, (0.0, 0.0, 0.0), lambda x0=x0, x1=x1: m.arch(0.0, -0.75, 0.75, 0.95, min(x0, x1), max(x0, x1), "b7ab95", sides=6))
    m.span((-half_w, half_w), (-0.45, -0.04), (-half_l, -0.95), "b7ab95")
    m.span((-half_w, half_w), (-0.45, -0.04), (0.95, half_l), "b7ab95")
    # The parapets: limestone blocks with a cap, a little higher in the middle.
    for side in (-1, 1):
        x = side * (half_w + 0.15)
        for k in range(5):
            z0 = -half_l + k * 2 * half_l / 5
            z1 = z0 + 2 * half_l / 5 - 0.02
            top = 0.55 + 0.08 * (1.0 - (((z0 + z1) / 2) / half_l) ** 2)
            m.span((x - 0.15, x + 0.15), (-0.45, top), (z0, z1), LIMESTONE_DARK if k % 2 else LIMESTONE)
            m.span((x - 0.18, x + 0.18), (top, top + 0.08), (z0 - 0.01, z1 + 0.01), LIMESTONE)
        for e in (-half_l - 0.12, half_l + 0.12):
            m.span((x - 0.18, x + 0.18), (0.0, 0.8), (e - 0.12, e + 0.12), LIMESTONE)
            m.ball((x, 0.86, e), 0.12, LIMESTONE_DARK, detail=8)
    return [m.finish()]


def culvert() -> list:
    m = Model("Culvert", seed=26)
    # A low stone face across the hedge with an arch where the creek comes in.
    w, h = 2.6, 1.15
    m.span((-w / 2, -0.85), (-0.45, h), (-0.25, 0.25), LIMESTONE_DARK)
    m.span((0.85, w / 2), (-0.45, h), (-0.25, 0.25), LIMESTONE_DARK)
    m.span((-0.85, 0.85), (0.4, h), (-0.25, 0.25), LIMESTONE_DARK)
    m.arch(0.0, 0.0, 0.62, 0.85, 0.25, 0.3, LIMESTONE, sides=7)
    m.plate([(-0.1, 0.92), (0.1, 0.92), (0.07, 0.62), (-0.07, 0.62)], 0.3, 0.34, LIMESTONE)
    m.span((-0.62, 0.62), (-0.45, 0.6), (-0.3, -0.25), HALL)
    m.span((-w / 2 - 0.05, w / 2 + 0.05), (h, h + 0.1), (-0.3, 0.3), LIMESTONE)
    for k in range(6):
        x = -w / 2 + 0.2 + k * (w - 0.4) / 5
        if abs(x) < 0.9:
            continue
        m.span((x - 0.18, x + 0.18), (0.3 + 0.2 * (k % 2), 0.32 + 0.2 * (k % 2)), (0.25, 0.26), "b7ab95")
    return [m.finish()]


# ================================================================ the deer arch (the gate)
def deer_arch() -> list:
    frame = Model("frame-part", seed=27)
    for side in (-1, 1):
        x = side * POST_X
        frame.span((x - 0.36, x + 0.36), (0.0, 0.25), (-0.32, 0.32), LIMESTONE_DARK)
        frame.span((x - 0.3, x + 0.3), (0.25, 2.85), (-0.28, 0.28), LIMESTONE)
        for y in (0.95, 1.95):
            frame.span((x - 0.32, x + 0.32), (y, y + 0.08), (-0.3, 0.3), LIMESTONE_DARK)
        frame.span((x - 0.34, x + 0.34), (2.85, 2.97), (-0.32, 0.32), LIMESTONE_DARK)
        # A lantern on each post (lit at night).
        frame.span((x - 0.1, x + 0.1), (2.97, 3.05), (-0.1, 0.1), IRON)
        frame.span((x - 0.11, x + 0.11), (3.05, 3.37), (-0.11, 0.11), "ffd27a", GLOW)
        for (cx, cz) in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            frame.span((x + cx * 0.11 - 0.015, x + cx * 0.11 + 0.015), (3.05, 3.37), (cz * 0.11 - 0.015, cz * 0.11 + 0.015), IRON)
        frame.cylinder((x, 3.37, 0.0), 0.17, 0.14, IRON, top=0.02, sides=4, smooth=False)
        frame.ball((x, 3.53, 0.0), 0.03, IRON, detail=6)
    # The iron arch between the posts, its scroll with the park's name, and the leaping winged deer.
    span = POST_X - 0.3
    frame.arch(0.0, 2.55, span - 0.04, span + 0.04, -0.03, 0.03, GREEN, sides=12, start=math.radians(25), end=math.radians(155))
    frame.arch(0.0, 2.35, span + 0.12, span + 0.2, -0.03, 0.03, GREEN, sides=12, start=math.radians(30), end=math.radians(150))
    for k in range(9):
        a = math.radians(32 + k * 14.5)
        frame.rod((math.cos(a) * (span + 0.04) * 0.98, 2.55 + math.sin(a) * (span + 0.0), 0.0),
                  (math.cos(a) * (span + 0.14), 2.35 + math.sin(a) * (span + 0.14), 0.0), 0.015, GREEN, sides=4)
    top = 2.55 + span
    frame.span((-1.25, 1.25), (top - 0.5, top - 0.12), (-0.04, 0.04), GREEN)
    for side in (-1, 1):
        frame.cylinder((side * 1.25, top - 0.31, -0.06), 0.13, 0.12, GREEN_DARK, sides=10, axis="south")
    frame.span((-1.2, 1.2), (top - 0.47, top - 0.15), (0.04, 0.05), "e8e0c0")
    frame.words("Whisper Meadow", (0.0, top - 0.31, 0.05), 0.2, GREEN_DARK, 0.01, max_width=2.2)
    frame.span((-1.2, 1.2), (top - 0.47, top - 0.15), (-0.05, -0.04), "e8e0c0")
    frame.words("Whisper Meadow", (0.0, top - 0.31, -0.05), 0.2, GREEN_DARK, 0.01, max_width=2.2, turn=180.0)
    # The deer (flat wrought iron, both sides painted), mid-leap on the arch, wings swept up.
    dy = top + 0.1
    iron = GREEN_DARK

    def draw_deer() -> None:
        deer = [((-0.55, dy + 0.2), (0.25, dy + 0.2), (0.35, dy + 0.45), (-0.5, dy + 0.42)),
                ((0.2, dy + 0.35), (0.35, dy + 0.38), (0.52, dy + 0.75), (0.38, dy + 0.78)),
                ((0.4, dy + 0.7), (0.72, dy + 0.74), (0.7, dy + 0.84), (0.42, dy + 0.86))]
        for q in deer:
            frame.plate(list(q), -0.025, 0.025, iron)
        for (a, b) in (((-0.5, dy + 0.25), (-0.95, dy - 0.05)), ((-0.38, dy + 0.25), (-0.62, dy - 0.08)),
                       ((0.2, dy + 0.25), (0.6, dy - 0.02)), ((0.1, dy + 0.25), (0.3, dy - 0.1))):
            frame.rod((a[0], a[1], 0.0), (b[0], b[1], 0.0), 0.03, iron, sides=4)
        for (a, b) in (((0.5, dy + 0.84), (0.4, dy + 1.1)), ((0.58, dy + 0.84), (0.68, dy + 1.12)), ((0.45, dy + 1.0), (0.32, dy + 1.05)),
                       ((0.63, dy + 1.0), (0.78, dy + 1.03))):
            frame.rod((a[0], a[1], 0.0), (b[0], b[1], 0.0), 0.018, iron, sides=4)
        for k, (lift, reach) in enumerate(((1.15, -0.45), (0.95, -0.1), (0.75, 0.15))):
            frame.plate([(-0.15, dy + 0.42), (0.15, dy + 0.42), (reach + 0.15, dy + lift), (reach - 0.4, dy + lift - 0.08)], -0.02 + 0.006 * k,
                        0.02 + 0.006 * k, [GOLD, BRASS, GOLD][k])
        frame.rod((-0.3, top - 0.12, 0.0), (-0.3, dy + 0.2, 0.0), 0.025, iron, sides=4)
        frame.rod((0.15, top - 0.12, 0.0), (0.15, dy + 0.2, 0.0), 0.025, iron, sides=4)
    frame.scaled(DEER_SCALE, (0.0, top - 0.12, 0.0), draw_deer)
    frame_ob = frame.finish()
    # The two iron doors (each built round its hinge, moving with its bone).
    doors = []
    for side in (-1, 1):
        d = Model("door-part-%d" % side)
        hx = side * HINGE_X
        w = HINGE_X - 0.02
        for y in (0.25, 1.05, 1.95):
            d.span((min(hx, hx - side * w), max(hx, hx - side * w)), (y, y + 0.07), (-0.04, 0.04), GREEN)
        for k in range(12):
            x = hx - side * (0.08 + k * (w - 0.1) / 11)
            topy = 2.05 + 0.25 * math.sin(math.pi * (k / 11)) * (1 if side else 1)
            d.span((x - 0.018, x + 0.018), (0.1, topy), (-0.018, 0.018), GREEN)
            d.cylinder((x, topy, 0.0), 0.035, 0.08, GOLD, top=0.0, sides=4, smooth=False)
        d.span((hx - 0.04, hx + 0.04), (0.08, 2.15), (-0.04, 0.04), GREEN_DARK)
        d.ring((hx - side * w / 2, 1.5, 0.0), 0.22, 0.02, GREEN, sides=10, tube_sides=3)
        for k in range(6):
            a = 2 * math.pi * k / 6
            d.rod((hx - side * w / 2, 1.5, 0.0), (hx - side * w / 2 + 0.2 * math.cos(a), 1.5 + 0.2 * math.sin(a), 0.0), 0.012, GREEN, sides=3)
        doors.append(d.finish())
    return skin_join("deer-arch", frame_ob, doors[0], doors[1])


def skin_join(name: str, frame_ob, left_ob, right_ob) -> list:
    """Joins the arch's three parts into one mesh on the gate's three-bone skeleton."""
    for ob, bone in ((frame_ob, "frame"), (left_ob, "door_left"), (right_ob, "door_right")):
        g = ob.vertex_groups.new(name=bone)
        g.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in (frame_ob, left_ob, right_ob):
        ob.select_set(True)
    bpy.context.view_layer.objects.active = frame_ob
    bpy.ops.object.join()
    mesh = bpy.context.view_layer.objects.active
    mesh.name = name
    arm = bpy.data.armatures.new(name + "-rig")
    rig = bpy.data.objects.new(name + "-rig", arm)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    root = arm.edit_bones.new("frame")
    root.head, root.tail = Vector((0, 0, 0)), Vector((0, 0, 1))
    for side, bname in ((-1.0, "door_left"), (1.0, "door_right")):
        b = arm.edit_bones.new(bname)
        b.head, b.tail = Vector((side * HINGE_X, 0, 0)), Vector((side * HINGE_X, 0, 1))
        b.parent = root
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.parent = rig
    mod = mesh.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    return [mesh, rig]


def export_skinned(obs: list, path: str, blend: str) -> int:
    mesh, rig = obs
    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                              export_texcoords=True, export_animations=False, export_skins=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    t = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    print("HEARTH-MODEL %s tris=%d" % (os.path.basename(path), t))
    return t


# ================================================================ Whisper Meadow
def dock() -> list:
    """From the path's side (x +1.5) west over the water to x -1.5. The middle's ground is 0.45 m below
    the shore end's; the deck stands level a little above the shore (local 0.5)."""
    m = Model("Dock", seed=31)
    deck = 0.5
    grey = ["9a8f80", "a89c8a", "8c8172"]
    for k in range(13):
        x = -1.5 + k * 3.0 / 13
        m.span((x + 0.01, x + 3.0 / 13 - 0.01), (deck - 0.05, deck), (-0.7, 0.7), grey[k % 3])
    for z in (-0.62, 0.62):
        m.span((-1.5, 1.6), (deck - 0.2, deck - 0.05), (z - 0.06, z + 0.06), WOOD_DARK)
        for x in (-1.4, -0.3, 0.8):
            m.cylinder((x, -1.2, z), 0.08, deck + 1.2 + (0.35 if x < -1 else 0.0), WOOD_DARK, sides=8)
    # The life ring on its post, and the sign.
    m.cylinder((-1.4, deck, 0.75), 0.06, 1.1, WOOD, sides=6)
    m.ring((-1.4, deck + 0.8, 0.83), 0.2, 0.06, WHITE, sides=12, tube_sides=4)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.span((-1.4 + 0.2 * math.cos(a) - 0.04, -1.4 + 0.2 * math.cos(a) + 0.04), (deck + 0.8 + 0.2 * math.sin(a) - 0.04, deck + 0.8 + 0.2 * math.sin(a) + 0.04),
               (0.83 - 0.07, 0.83 + 0.07), RED)
    m.cylinder((1.35, -1.0, 0.85), 0.05, 2.3, WOOD, sides=6)
    m.sign("Lake", (1.35, 1.2, 0.9), 0.7, 0.24, WOOD, WHITE, depth=0.04)
    m.sign("No fish? Try again!", (1.35, 0.92, 0.9), 0.75, 0.2, "1f2a33", WHITE, edge=WOOD, depth=0.03)
    # A coil of rope and a bait bucket at the end.
    m.ring((-0.9, deck + 0.03, -0.35), 0.14, 0.035, "c9a87a", sides=10, tube_sides=3, axis="up")
    m.cylinder((-1.05, deck, 0.3), 0.1, 0.18, "5fa0c8", top=0.12, sides=8)
    return [m.finish()]


def picnic_shelter() -> list:
    m = Model("PicnicShelter", seed=32)
    hx, hz, eave, ridge = 2.0, 1.5, 2.45, 3.2
    m.span((-hx - 0.1, hx + 0.1), (-0.4, 0.06), (-hz - 0.1, hz + 0.1), "b7b0a2")
    for (cx, cz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.span((cx * 1.85 - 0.09, cx * 1.85 + 0.09), (-0.4, eave), (cz * 1.35 - 0.09, cz * 1.35 + 0.09), WOOD)
        m.rod((cx * 1.85, eave - 0.5, cz * 1.35), (cx * 1.4, eave, cz * 1.35), 0.04, WOOD, sides=4)
    for z in (-1.35, 1.35):
        m.span((-hx, hx), (eave - 0.2, eave), (z - 0.08, z + 0.08), WOOD_DARK)
    for x in (-1.85, 1.85):
        m.span((x - 0.08, x + 0.08), (eave - 0.2, eave), (-hz, hz), WOOD_DARK)
    # A green metal hip roof.
    m.roof((-hx - 0.3, hx + 0.3), (-hz - 0.3, hz + 0.3), eave - 0.05, ridge, 0.05, GREEN, along="x")
    for gx in (-hx - 0.3, hx + 0.3):
        m.side_plate([(-hz - 0.3, eave - 0.05), (hz + 0.3, eave - 0.05), (0.0, ridge)], gx - 0.03, gx + 0.03, GREEN_DARK)
    for k in range(9):
        x = -hx - 0.2 + k * (2 * hx + 0.4) / 8
        for e in (-hz - 0.3, hz + 0.3):
            m.rod((x, eave + 0.0, e), (x, ridge + 0.05, 0.0), 0.014, GREEN_DARK, sides=3)
    m.span((-hx - 0.3, hx + 0.3), (ridge + 0.03, ridge + 0.1), (-0.05, 0.05), GREEN_DARK)
    # Two picnic tables under it.
    for tx in (-0.9, 0.9):
        m.span((tx - 0.8, tx + 0.8), (0.72, 0.77), (-0.38, 0.38), WOOD)
        for z in (-0.6, 0.6):
            m.span((tx - 0.8, tx + 0.8), (0.42, 0.46), (z - 0.13, z + 0.13), WOOD)
        for lx in (tx - 0.6, tx + 0.6):
            m.rod((lx, 0.06, -0.62), (lx, 0.75, 0.0), 0.035, WOOD_DARK, sides=4)
            m.rod((lx, 0.06, 0.62), (lx, 0.75, 0.0), 0.035, WOOD_DARK, sides=4)
            m.span((lx - 0.03, lx + 0.03), (0.4, 0.44), (-0.72, 0.72), WOOD_DARK)
    # A gingham cloth and a basket on one table; the chalk sign on a post.
    m.span((-1.4, -0.4), (0.77, 0.78), (-0.3, 0.3), "e05a5a")
    for k in range(4):
        m.span((-1.4 + k * 0.25 + 0.06, -1.4 + k * 0.25 + 0.12), (0.78, 0.785), (-0.3, 0.3), WHITE)
    m.span((-1.0, -0.7), (0.78, 0.95), (-0.12, 0.12), "c9a35e")
    m.arch(-0.85, 0.95, 0.13, 0.15, -0.015, 0.015, "a0783e", sides=5)
    m.span((1.9, 2.0), (0.06, 1.1), (0.4, 0.5), WOOD)
    m.sign("No fish? Try again!", (1.95, 1.0, 0.5), 0.62, 0.42, "1f2a33", WHITE, edge=WOOD, depth=0.03)
    return [m.finish()]


def deer_lookout() -> list:
    """A wooden platform 2 m up on four legs, a rail round it, a ladder up its front (south; it is turned
    to face west over the meadow)."""
    m = Model("DeerLookout", seed=33)
    hw, top = 0.95, 2.0
    for (cx, cz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.span((cx * hw - 0.08, cx * hw + 0.08), (-1.0, top + 1.0), (cz * hw - 0.08, cz * hw + 0.08), WOOD_DARK)
    for (a, b) in (((-hw, 0.0, -hw), (hw, top - 0.2, -hw)), ((hw, 0.0, hw), (-hw, top - 0.2, hw)),
                   ((-hw, 0.0, hw), (-hw, top - 0.2, -hw)), ((hw, 0.0, -hw), (hw, top - 0.2, hw))):
        m.rod(a, b, 0.035, WOOD, sides=4)
    for k in range(8):
        x = -hw - 0.05 + k * (2 * hw + 0.1) / 8
        m.span((x + 0.01, x + (2 * hw + 0.1) / 8 - 0.01), (top - 0.08, top), (-hw - 0.05, hw + 0.05), "a07a52" if k % 2 else "8a6642")
    for y in (top + 0.5, top + 0.95):
        for (xs, zs) in (((-hw, hw), (-hw - 0.05, -hw + 0.02)), ((-hw - 0.05, -hw + 0.02), (-hw, hw)), ((hw - 0.02, hw + 0.05), (-hw, hw)),
                         ((-hw, -0.35), (hw - 0.02, hw + 0.05)), ((0.35, hw), (hw - 0.02, hw + 0.05))):
            m.span(xs, (y, y + 0.06), zs, WOOD)
    m.sign("Quiet! Deer about", (-0.65, top + 0.72, hw + 0.05), 0.55, 0.2, GREEN, WHITE, depth=0.03)
    # The ladder up the front, through the gap in the rail.
    for x in (-0.25, 0.25):
        m.rod((x, -0.6, hw + 0.75), (x, top + 0.9, hw + 0.05), 0.035, WOOD, sides=4)
    for k in range(8):
        f = (k + 1) / 9
        z = hw + 0.75 - 0.7 * f
        y = -0.6 + (top + 1.5) * f
        m.span((-0.25, 0.25), (y - 0.025, y + 0.025), (z - 0.03, z + 0.03), WOOD)
    # A pair of binoculars left on the rail, and a little roof of shingles.
    m.cylinder((-0.3, top + 1.01, -hw), 0.04, 0.12, IRON, sides=6, axis="south")
    m.cylinder((-0.2, top + 1.01, -hw), 0.04, 0.12, IRON, sides=6, axis="south")
    for (cx, cz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.span((cx * hw - 0.04, cx * hw + 0.04), (top + 1.0, top + 1.9), (cz * hw - 0.04, cz * hw + 0.04), WOOD_DARK)
    m.roof((-hw - 0.25, hw + 0.25), (-hw - 0.25, hw + 0.25), top + 1.85, top + 2.35, 0.05, "6b5a44", along="x")
    return [m.finish()]


def fossil_dig() -> list:
    """The dig against the fossil bank (the cliff's front is 3.5 m north of the middle): a plank-walled
    pit with a string grid over a whole mastodon skeleton, its finds flagged, and separate parts each on its own ground: the sieve
    table, the bones on a tarp, the white tent, and the mastodon's skull and tusks in the bank."""
    m = Model("FossilDig", seed=34)
    hx, hz = 2.5, 2.0
    wall_top, floor = 0.55, 0.28
    # The plank walls (reaching down into the slope), the earth floor inside, a ladder.
    for (xs, zs) in (((-hx, hx), (-hz - 0.08, -hz)), ((-hx, hx), (hz, hz + 0.08)), ((-hx - 0.08, -hx), (-hz, hz)), ((hx, hx + 0.08), (-hz, hz))):
        m.span(xs, (-0.9, wall_top), zs, WOOD)
        m.span((xs[0] - 0.02, xs[1] + 0.02), (wall_top, wall_top + 0.05), (zs[0] - 0.02, zs[1] + 0.02), WOOD_DARK)
    for (cx, cz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.span((cx * hx - 0.08, cx * hx + 0.08), (-0.9, wall_top + 0.25), (cz * hz - 0.08, cz * hz + 0.08), WOOD_DARK)
    m.span((-hx, hx), (-0.9, floor), (-hz, hz), EARTH)
    # Earth layers in the floor: darker squares already dug, lighter ones not yet.
    for i in range(5):
        for j in range(4):
            if (i + j) % 2:
                continue
            x0, z0 = -hx + i * 1.0, -hz + j * 1.0
            m.span((x0 + 0.05, x0 + 0.95), (floor, floor + 0.01), (z0 + 0.05, z0 + 0.95), EARTH_DARK if (i * j) % 3 else "8f6b47")
    # The white string grid on little pegs.
    for i in range(1, 5):
        x = -hx + i * 1.0
        m.span((x - 0.006, x + 0.006), (wall_top + 0.04, wall_top + 0.05), (-hz, hz), WHITE)
    for j in range(1, 4):
        z = -hz + j * 1.0
        m.span((-hx, hx), (wall_top + 0.04, wall_top + 0.05), (z - 0.006, z + 0.006), WHITE)
    # The find: a whole mastodon lying on its side, half out of the earth (about 4 m nose to tail): a
    # skull with two long curved tusks at the west, the backbone's row of knobs, its ribs fanned south,
    # the shoulder and hip blades and four long legs. Big enough to read from the game's camera.
    f0 = floor + 0.05
    spine = [(-0.95 + 0.3 * k, -0.75 - 0.22 * math.sin(math.pi * k / 10.0)) for k in range(11)]
    for k, (bx, bz) in enumerate(spine):
        m.ball((bx, f0 + 0.04, bz), 0.12 - 0.004 * k, BONE, squash=(0.8, 0.9, 1.1), detail=6, smooth=False)
    for k in range(8):
        bx, bz = spine[k + 1]
        reach = 1.0 + 0.22 * math.sin(math.pi * k / 7.0)
        prev = (bx, f0 + 0.05, bz + 0.08)
        for s_ in range(1, 5):
            f = s_ / 4.0
            p = (bx - 0.2 * math.sin(f * 2.4), f0 + 0.05 + 0.24 * math.sin(math.pi * f), bz + 0.08 + reach * f)
            m.rod(prev, p, 0.045, BONE if k % 2 else "e6dac0", sides=4)
            prev = p
    m.ball((-1.45, f0 + 0.12, -0.6), 0.42, BONE, squash=(1.05, 0.6, 0.95), detail=8, smooth=False)
    m.ball((-1.8, f0 + 0.1, -0.35), 0.24, "f6eedb", squash=(1.2, 0.6, 0.9), detail=6, smooth=False)
    m.ball((-1.4, f0 + 0.32, -0.42), 0.09, EARTH_DARK, squash=(1.0, 0.5, 1.0), detail=6, smooth=False)
    for (z0, bend) in ((-0.25, 0.75), (-0.5, 0.35)):
        prev = (-1.85, f0 + 0.12, z0)
        for s_ in range(1, 7):
            f = s_ / 6.0
            p = (-1.85 - 0.42 * math.sin(f * 2.6), f0 + 0.12 + 0.08 * f, z0 + bend * 1.9 * f)
            m.rod(prev, p, 0.085 - 0.055 * f, "fbf5e6", sides=6)
            prev = p
    for (bx, bz, kx, kz, ex, ez) in ((-0.55, -0.35, -0.75, 0.75, -0.35, 1.55), (-0.2, -0.35, 0.05, 0.95, -0.1, 1.7),
                                     (1.9, -0.55, 1.75, 0.45, 2.1, 1.25), (1.6, -0.5, 1.2, 0.55, 1.35, 1.4)):
        m.rod((bx, f0, bz), (kx, f0 + 0.03, kz), 0.07, BONE, sides=5)
        m.rod((kx, f0 + 0.03, kz), (ex, f0, ez), 0.055, "e6dac0", sides=5)
        for p in ((bx, f0, bz), (kx, f0 + 0.03, kz), (ex, f0, ez)):
            m.ball(p, 0.1, BONE, detail=6, smooth=False)
    for s_ in range(4):
        m.ball((2.1 + 0.09 * s_, f0, -0.62 + 0.16 * s_), 0.06, BONE, detail=5, smooth=False)
    for k, (fx, fz) in enumerate(((-1.0, -0.4), (0.7, 0.3), (1.8, -0.8), (-0.3, 1.5), (-2.0, 1.0))):
        m.rod((fx, floor, fz), (fx, floor + 0.4, fz), 0.008, IRON, sides=3)
        m.plate([(fx, floor + 0.4), (fx + 0.12, floor + 0.35), (fx, floor + 0.3)], fz - 0.004, fz + 0.004, RED if k % 2 else "ffd640")
    # A ladder leaning in at the south-west corner, and a bucket.
    for x in (-hx + 0.25, -hx + 0.6):
        m.rod((x, floor, -hz + 0.9), (x, wall_top + 0.6, hz + 0.25), 0.03, WOOD, sides=4)
    for k in range(5):
        f = (k + 1) / 6
        m.span((-hx + 0.25, -hx + 0.6), (floor + (wall_top + 0.6 - floor) * f - 0.02, floor + (wall_top + 0.6 - floor) * f + 0.02),
               (-hz + 0.9 + (hz - 0.65 + hz) * f - 0.03, -hz + 0.9 + (hz - 0.65 + hz) * f + 0.03), WOOD)
    m.cylinder((1.9, floor, 1.4), 0.15, 0.25, "5fa0c8", top=0.18, sides=8)
    m.sign("Fossil Dig", (-3.8, 1.25, 3.9), 0.9, 0.3, WOOD, WHITE, depth=0.04)
    m.sign("Dig slow. Look close.", (-3.8, 0.92, 3.9), 0.9, 0.22, "f4f1ea", EARTH_DARK, depth=0.03)
    m.span((-3.84, -3.76), (-0.6, 1.4), (3.82, 3.9), WOOD_DARK)
    body = m.finish()
    parts = [body]
    # The sieve table with brushes and buckets (its foot at local (-2.8, 2.7)).
    s = Model("PartSieve")
    sx, sz = -2.8, 2.7
    s.span((sx - 0.6, sx + 0.6), (0.72, 0.78), (sz - 0.3, sz + 0.3), WOOD)
    for (cx, cz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        s.span((sx + cx * 0.54 - 0.03, sx + cx * 0.54 + 0.03), (-0.5, 0.72), (sz + cz * 0.24 - 0.03, sz + cz * 0.24 + 0.03), WOOD_DARK)
    s.span((sx - 0.35, sx + 0.15), (0.78, 0.9), (sz - 0.2, sz + 0.2), WOOD_DARK)
    s.span((sx - 0.32, sx + 0.12), (0.84, 0.85), (sz - 0.17, sz + 0.17), "b0b0a8")
    for k in range(3):
        s.rod((sx + 0.25 + k * 0.08, 0.79, sz - 0.1), (sx + 0.25 + k * 0.08, 0.79, sz + 0.15), 0.012, "c4724a" if k % 2 else WOOD, sides=4)
        s.span((sx + 0.25 + k * 0.08 - 0.02, sx + 0.25 + k * 0.08 + 0.02), (0.78, 0.82), (sz + 0.15, sz + 0.22), "f2e6c8")
    for k in range(2):
        s.cylinder((sx - 0.45 + k * 0.55, -0.3, sz + 0.5), 0.15, 0.6, "5fa0c8" if k else "f2c83a", top=0.18, sides=8)
    parts.append(part(s, "PartSieve", (sx, 0.0, sz)))
    # The bones laid out on a blue tarp (local (-1.4, 2.5)).
    t = Model("PartTarp")
    tx, tz = -1.4, 2.6
    t.span((tx - 0.75, tx + 0.75), (-0.05, 0.02), (tz - 0.45, tz + 0.45), "3f6fb0")
    for (bx, bz, l, a) in ((-0.4, -0.2, 0.5, 10), (0.1, 0.1, 0.35, -40), (0.45, -0.15, 0.3, 80), (-0.2, 0.25, 0.4, 0)):
        aa = math.radians(a)
        p0 = (tx + bx - math.cos(aa) * l / 2, 0.06, tz + bz - math.sin(aa) * l / 2)
        p1 = (tx + bx + math.cos(aa) * l / 2, 0.06, tz + bz + math.sin(aa) * l / 2)
        t.rod(p0, p1, 0.035, BONE, sides=5)
        t.ball(p0, 0.06, BONE, detail=6, smooth=False)
        t.ball(p1, 0.06, BONE, detail=6, smooth=False)
    t.ball((tx + 0.5, 0.1, tz + 0.25), 0.12, BONE, squash=(1.3, 0.8, 1.0), detail=8, smooth=False)
    parts.append(part(t, "PartTarp", (tx, 0.0, tz)))
    # The white tent with blue stripes, open at its front (local (4.4, 1.0)).
    w = Model("PartTent")
    ex, ez = 4.4, 1.0
    for k in range(6):
        x0 = ex - 1.25 + k * 2.5 / 6
        col = CANVAS if k % 2 == 0 else "3f7cc0"
        w.quad_slab([(x0, 1.3, ez - 1.25), (x0 + 2.5 / 6, 1.3, ez - 1.25), (x0 + 2.5 / 6, 2.4, ez), (x0, 2.4, ez)], 0.02, col)
        w.quad_slab([(x0, 2.4, ez), (x0 + 2.5 / 6, 2.4, ez), (x0 + 2.5 / 6, 1.3, ez + 1.25), (x0, 1.3, ez + 1.25)], 0.02, col)
    for side in (-1, 1):
        w.side_plate([(ez - 1.25, 1.3), (ez + 1.25, 1.3), (ez, 2.4)], ex + side * 1.25 - 0.01, ex + side * 1.25 + 0.01, CANVAS)
    w.side_plate([(ez - 1.25, -0.6), (ez + 1.25, -0.6), (ez + 1.25, 1.32), (ez - 1.25, 1.32)], ex + 1.24, ex + 1.26, CANVAS)
    w.span((ex - 1.25, ex + 1.25), (-0.6, 1.32), (ez - 1.26, ez - 1.24), CANVAS)
    for (cx, cz) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        w.span((ex + cx * 1.22 - 0.03, ex + cx * 1.22 + 0.03), (-0.6, 1.32), (ez + cz * 1.22 - 0.03, ez + cz * 1.22 + 0.03), "c0c0b8")
    w.span((ex - 1.0, ex - 0.3), (0.0, 0.72), (ez - 0.9, ez - 0.4), WOOD)
    w.span((ex - 0.9, ex - 0.4), (0.72, 0.9), (ez - 0.8, ez - 0.5), "f2e6c8")
    w.cylinder((ex + 0.6, 0.0, ez - 0.7), 0.25, 0.5, "c4724a", sides=8)
    w.span((ex - 1.25, ex - 0.4), (1.3, 1.32), (ez + 1.2, ez + 1.25), CANVAS)
    parts.append(part(w, "PartTent", (ex, 0.0, ez)))
    # The mastodon skull and tusks, half out of the layered bank (the cliff's front at local z -3.5).
    k = Model("PartMastodon")
    mx, mz = 1.0, -3.4
    # A mastodon's skull: a high domed crown, a broad face, the trunk's root, two long curved tusks
    # (friendly: no dark eye holes), half out of the rock.
    k.ball((mx, 1.55, mz - 0.1), 0.6, BONE, squash=(1.15, 1.05, 0.75), detail=10, smooth=False, lumpy=0.05)
    k.ball((mx, 1.25, mz + 0.25), 0.45, BONE, squash=(1.05, 1.0, 0.8), detail=8, smooth=False)
    k.cylinder((mx, 0.75, mz + 0.42), 0.16, 0.45, "f6eedb", top=0.12, sides=8)
    for side in (-1, 1):
        prev = (mx + side * 0.22, 1.0, mz + 0.45)
        for s_ in range(1, 7):
            f = s_ / 6
            p = (mx + side * (0.22 + 0.45 * f), 1.0 - 0.55 * math.sin(f * 1.8) + 0.75 * f * f, mz + 0.45 + 1.1 * f)
            k.rod(prev, p, 0.09 - 0.05 * f, "f6eedb", sides=6)
            prev = p
    # Chips of rock round it, as if just dug free.
    for (dx, dy) in ((-0.7, 0.5), (0.75, 0.6), (-0.4, 2.15), (0.5, 2.1)):
        k.ball((mx + dx, dy, mz + 0.1), 0.14, "c4a77e", detail=5, smooth=False)
    # A few more bones and a rib row in the bank beside it, and an old brush.
    for r in range(5):
        x = mx - 1.9 + r * 0.22
        k.rod((x, 0.5, mz - 0.1), (x + 0.12, 1.0, mz + 0.12), 0.03, BONE, sides=4)
    k.rod((mx + 1.6, 0.4, mz - 0.1), (mx + 2.3, 0.55, mz + 0.15), 0.05, BONE, sides=5)
    parts.append(part(k, "PartMastodon", (mx, 0.0, mz)))
    return parts


# ================================================================ the passing train
def train() -> list:
    """The passenger train that passes behind the south hedge (HearthLife): a green and black steam
    engine with a brass dome and a cowcatcher, its tender heaped with coal, two butter-yellow coaches
    with lit windows and a red caboose. Heads east (+x); the engine's nose is at x = 0, the origin
    on the ground under it."""
    m = Model("Train", seed=61)
    black, dark = "1c1e20", "2b2f33"

    def wheels(xs: tuple, r: float) -> None:
        for x in xs:
            for side in (-1, 1):
                z = side * RAIL_GAUGE / 2
                m.cylinder((x, RAIL_TOP + r, z - 0.05), r, 0.1, black, sides=10, axis="south")
                m.cylinder((x, RAIL_TOP + r, z + side * 0.05 - 0.02), r * 0.35, 0.04, RED, sides=6, axis="south")

    # The engine: frame, boiler, smokebox, stack, domes, headlight, cab, cowcatcher, side rods.
    m.span((-4.6, -0.3), (1.0, 1.16), (-0.75, 0.75), black)
    m.cylinder((-3.4, 1.85, 0.0), 0.62, 2.6, GREEN, sides=14, axis="east")
    m.cylinder((-0.85, 1.85, 0.0), 0.64, 0.5, black, sides=14, axis="east")
    for x in (-3.0, -2.2, -1.4):
        m.cylinder((x, 1.85, 0.0), 0.64, 0.06, BRASS, sides=14, axis="east")
    m.cylinder((-0.65, 2.4, 0.0), 0.14, 0.45, black, sides=10)
    m.cylinder((-0.65, 2.85, 0.0), 0.16, 0.3, black, top=0.32, sides=10)
    m.cylinder((-0.65, 3.15, 0.0), 0.33, 0.05, BRASS, sides=10)
    for x, r in ((-1.75, 0.24), (-2.65, 0.28)):
        m.cylinder((x, 2.4, 0.0), r, 0.2, BRASS, sides=10)
        m.dome((x, 2.6, 0.0), r, BRASS, rings=2, sides=10)
    m.span((-0.5, -0.2), (2.35, 2.7), (-0.17, 0.17), RED)
    m.cylinder((-0.2, 2.52, 0.0), 0.13, 0.04, "ffd27a", sides=10, axis="east", slot=GLOW)
    m.span((-4.6, -3.3), (1.16, 2.15), (-0.95, 0.95), GREEN_DARK)
    for (cx, cz) in ((-4.55, -0.9), (-4.55, 0.9), (-3.35, -0.9), (-3.35, 0.9)):
        m.span((cx - 0.06, cx + 0.06), (2.15, 2.9), (cz - 0.06, cz + 0.06), GREEN_DARK)
    m.span((-4.4, -3.5), (2.2, 2.75), (-0.88, 0.88), "ffcf80", GLOW)
    m.roof((-4.85, -3.1), (-1.12, 1.12), 2.9, 3.15, 0.07, RED_DARK, along="x")
    m.span((-4.62, -3.28), (1.5, 1.6), (-0.97, 0.97), GOLD)
    for k in range(5):
        z = -0.6 + k * 0.3
        m.rod((-0.3, 1.05, z * 0.8), (0.0, RAIL_TOP + 0.08, z), 0.035, RED, sides=4)
    m.span((-0.35, -0.2), (0.95, 1.15), (-0.85, 0.85), RED)
    wheels((-3.9, -3.1, -2.3), 0.42)
    wheels((-1.2, -0.7), 0.26)
    for side in (-1, 1):
        z = side * 0.62
        m.span((-3.9, -1.5), (RAIL_TOP + 0.38, RAIL_TOP + 0.46), (z - 0.03, z + 0.03), "c8ccd0")
        m.span((-1.5, -0.8), (RAIL_TOP + 0.3, RAIL_TOP + 0.62), (z - 0.14, z + 0.14), dark)
    # The tender.
    m.span((-7.0, -5.0), (0.95, 1.1), (-0.8, 0.8), black)
    m.span((-6.95, -5.05), (1.1, 2.0), (-0.9, 0.9), GREEN)
    m.span((-6.97, -5.03), (1.75, 1.85), (-0.92, 0.92), GOLD)
    for k in range(9):
        m.ball((-6.6 + (k % 5) * 0.32, 2.0, -0.4 + (k % 3) * 0.4), 0.3, "24262a", squash=(1.0, 0.7, 1.0), detail=5, smooth=False, lumpy=0.1)
    wheels((-6.6, -6.1, -5.5), 0.28)
    # Two coaches: butter yellow over green, a row of lit windows each side, a clerestory roof.
    for x1 in (-7.5, -13.1):
        x0 = x1 - 5.2
        m.span((x0, x1), (0.95, 1.1), (-0.85, 0.85), black)
        m.span((x0 + 0.1, x1 - 0.1), (1.1, 1.75), (-1.0, 1.0), GREEN_DARK)
        m.span((x0 + 0.1, x1 - 0.1), (1.75, 2.75), (-1.0, 1.0), BUTTER)
        m.span((x0 + 0.08, x1 - 0.08), (1.72, 1.8), (-1.02, 1.02), WHITE)
        for k in range(7):
            wx = x0 + 0.55 + k * 0.685
            m.span((wx - 0.22, wx + 0.22), (1.95, 2.5), (-1.012, 1.012), "ffcf80", GLOW)
        # The roof is what the game's steep camera sees most: green with gold edges, a cream raised middle
        # with lit panes along it, and brass vents.
        m.roof((x0 - 0.05, x1 + 0.05), (-1.15, 1.15), 2.75, 3.0, 0.07, GREEN, along="x")
        for z in (-1.15, 1.15):
            m.span((x0 - 0.06, x1 + 0.06), (2.78, 2.86), (z - 0.05, z + 0.05), GOLD)
        m.span((x0 + 0.5, x1 - 0.5), (2.95, 3.2), (-0.38, 0.38), "ffcf80", GLOW)
        m.span((x0 + 0.4, x1 - 0.4), (3.2, 3.28), (-0.5, 0.5), "f4ecd4")
        for k in range(4):
            m.cylinder((x0 + 1.0 + k * 1.07, 3.28, 0.0), 0.13, 0.14, BRASS, top=0.09, sides=8)
        for k in range(9):
            sx = x0 + 0.3 + k * (x1 - x0 - 0.6) / 8
            m.span((sx - 0.025, sx + 0.025), (3.27, 3.3), (-0.5, 0.5), GREEN_DARK)
        wheels((x0 + 0.6, x0 + 1.2, x1 - 1.2, x1 - 0.6), 0.27)
    # The caboose at the end, its cupola and a red lantern.
    m.span((-22.2, -18.7), (0.95, 1.1), (-0.85, 0.85), black)
    m.span((-21.9, -19.0), (1.1, 2.6), (-1.0, 1.0), RED)
    for wx in (-21.2, -19.7):
        m.span((wx - 0.25, wx + 0.25), (1.75, 2.25), (-1.012, 1.012), "ffcf80", GLOW)
    m.roof((-22.25, -18.65), (-1.15, 1.15), 2.6, 2.82, 0.07, RED_DARK, along="x")
    m.span((-20.95, -19.95), (2.7, 3.3), (-0.8, 0.8), RED)
    m.span((-20.97, -19.93), (2.95, 3.2), (-0.6, 0.6), "ffcf80", GLOW)
    m.span((-21.1, -19.8), (3.3, 3.38), (-0.92, 0.92), RED_DARK)
    wheels((-21.6, -21.0, -19.9, -19.3), 0.27)
    for x in (-4.8, -7.25, -12.9, -18.5):
        m.span((x - 0.3, x + 0.3), (1.0, 1.08), (-0.08, 0.08), dark)
    return [m.finish()]


# ================================================================ the winged deer (Whisper Meadow)
def winged_deer() -> list:
    """The park's statue: a bronze deer leaping off a limestone rock, its wings spread wide and gold,
    over a round bed of flowers. 3.4 m to the wing tips; the rock's foot reaches below the origin."""
    m = Model("WingedDeer", seed=62)
    bronze, high = "8c6a3e", "a9854f"
    m.cylinder((0.0, -0.6, 0.0), 1.15, 0.72, LIMESTONE_DARK, sides=14)
    m.cylinder((0.0, 0.1, 0.0), 1.02, 0.06, EARTH_DARK, sides=14)
    for k in range(14):
        a = 2 * math.pi * k / 14
        m.ball((0.84 * math.cos(a), 0.2, 0.84 * math.sin(a)), 0.16, LEAF if k % 2 else LEAF_LIGHT, squash=(1.0, 0.7, 1.0), detail=5, smooth=False)
        m.ball((0.88 * math.cos(a + 0.2), 0.32, 0.88 * math.sin(a + 0.2)), 0.07, [REDBUD, GOLD, BLOSSOM, "7a4fa8"][k % 4], detail=5, smooth=False)
    m.cylinder((0.0, 0.1, 0.0), 0.62, 0.75, LIMESTONE, top=0.5, sides=8, smooth=False)
    m.span((-0.36, 0.36), (0.35, 0.62), (0.5, 0.6), BRASS)
    # The deer, body rising to the east (+x): hind legs on the rock, front legs tucked.
    body = [(-0.45, 1.5), (-0.1, 1.65), (0.28, 1.85)]
    for (x, y), r in zip(body, (0.25, 0.25, 0.27)):
        m.ball((x, y, 0.0), r, bronze, squash=(1.25, 1.0, 0.85), detail=10)
    m.rod((0.4, 1.95, 0.0), (0.72, 2.45, 0.0), 0.13, bronze, sides=8)
    m.ball((0.78, 2.52, 0.0), 0.15, bronze, squash=(1.2, 0.95, 0.85), detail=8)
    m.rod((0.82, 2.5, 0.0), (1.08, 2.42, 0.0), 0.075, high, sides=6)
    for side in (-1, 1):
        z = side * 0.13
        m.rod((-0.5, 1.4, z), (-0.72, 1.1, z), 0.09, bronze, sides=6)
        m.rod((-0.72, 1.1, z), (-0.3, 0.82, z), 0.05, bronze, sides=6)
        m.rod((0.4, 1.75, z), (0.78, 1.62, z), 0.065, bronze, sides=6)
        m.rod((0.78, 1.62, z), (0.62, 1.34, z), 0.045, bronze, sides=6)
        m.rod((0.72, 2.62, side * 0.06), (0.6, 2.95, side * 0.22), 0.03, GOLD, sides=5)
        m.rod((0.6, 2.95, side * 0.22), (0.74, 3.22, side * 0.3), 0.022, GOLD, sides=4)
        m.rod((0.63, 2.86, side * 0.18), (0.86, 2.98, side * 0.26), 0.02, GOLD, sides=4)
        # The wings: five long feathers each, fanned up and back.
        for k in range(5):
            f = k / 4.0
            root = (0.2 - 0.12 * k, 1.95, side * 0.14)
            tip = (0.1 - 1.15 * f, 3.3 - 1.0 * f, side * (0.95 + 0.35 * math.sin(math.pi * f)))
            m.rod(root, tip, 0.095 - 0.008 * k, GOLD if k % 2 == 0 else BRASS, sides=4)
    m.rod((-0.68, 1.6, 0.0), (-0.88, 1.8, 0.0), 0.07, high, sides=5)
    return [m.finish()]


BUILDERS = {
    "depot": depot,
    "caboose": caboose,
    "clock-tower": clock_tower,
    "mural-wall": mural_wall,
    "footbridge": footbridge,
    "culvert": culvert,
    "deer-arch": deer_arch,
    "dock": dock,
    "picnic-shelter": picnic_shelter,
    "deer-lookout": deer_lookout,
    "fossil-dig": fossil_dig,
    "train": train,
    "winged-deer": winged_deer,
}


def main() -> None:
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    only = [n for n in a.only.split(",") if n]
    for name, build in BUILDERS.items():
        if only and name not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        obs = build()
        bpy.context.view_layer.update()
        path = os.path.join(a.out, name + ".glb")
        blend = os.path.join(a.blend_dir, name + ".blend")
        if name == "deer-arch":
            export_skinned(obs, path, blend)
        else:
            export(obs, path, blend)


main()
