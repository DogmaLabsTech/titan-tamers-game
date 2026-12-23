"""Galecrest's four enterable buildings, outside only, in headless Blender.

Run from the repo root:
  blender -b --factory-startup -P assets/story/places/galecrest/blender/build_buildings.py -- [names...]
Writes assets/story/places/galecrest/models/<building>-outside.glb for shop, gym, home and medical.

Each keeps its building's contract (assets/story/buildings/<building>/building.json): everything inside
the footprint (x by z, round the origin), the door facing +z on the door plane at the door's x, the door its
own mesh "Door" with its origin on the hinge (the doorway's west side), opening about up into a dark hall;
window glass and bulbs on the "Glow" material. Our own shapes: no real shop, no logos.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bkit import COSTS, ROOT, C, Part, at, bounds, export, hip_roof, reset  # noqa: E402

OUT = os.path.join(ROOT, "assets", "story", "places", "galecrest", "models")

BRICK = C("a5523b")
BRICK_FRONT = C("b25c42")
BRICK_DARK = C("8a4030")
MORTAR = C("c9b8a0")
CREAM = C("e8dcc2")
CREAM_DARK = C("d6cbb2")
WEST_BLUE = C("2f5d9e")
EAST_RED = C("c8402f")
CHALK = C("f4f1ea")
INK = C("1d1d22")
BRASS = C("f2c14e")
# Lamp and window glass in a full amber: it glows its own colour at night (bkit.glow_family "orange"),
# where pale glass blows out to white blocks.
BULB = C("ffc04a")
GLASS = C("ffb03c")
GLASS_COOL = C("8fb9c4")  # unlit glass: sky caught in it
HALL = C("1a1412")
SLATE = C("5a5f6a")
STEEL = C("8a929c")
STEEL_DARK = C("5c636c")
WOOD = C("7a5236")
WOOD_DARK = C("5a3a26")
GREEN_DOOR = C("2f5a4a")
NEON_PINK = C("ff2a8c")
NEON_CYAN = C("12c4ff")
NEON_MINT = C("22d696")


def door_hall(m: Part, x: float, half: float, top: float, front: float, sill: float = 0.0) -> None:
    """The dark hall behind a doorway, room for the door to swing open into it: a back, two sides,
    a ceiling and a floor, all dark (the door turns about its hinge, `half` * 2 wide)."""
    depth = half * 2 + 0.12
    back = front - depth
    w = half * 2 + 0.06
    m.box((x, sill + top / 2, back - 0.02), (w + 0.1, top + 0.1, 0.04), HALL)
    for sx in (-1, 1):
        m.box((x + sx * (w / 2 + 0.02), sill + top / 2, front - depth / 2), (0.04, top + 0.1, depth), HALL)
    m.box((x, sill + top + 0.03, front - depth / 2), (w + 0.1, 0.04, depth), HALL)
    m.box((x, sill + 0.005, front - depth / 2), (w, 0.01, depth), C("2a2220"))


def holed_box(m: Part, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, colour: tuple,
              hole: tuple) -> None:
    """A box with a doorway cut through it from the bottom: hole = (left, right, top)."""
    hl, hr, ht = hole
    m.box(((x0 + hl) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (hl - x0, y1 - y0, z1 - z0), colour)
    m.box(((hr + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - hr, y1 - y0, z1 - z0), colour)
    m.box(((hl + hr) / 2, (ht + y1) / 2, (z0 + z1) / 2), (hr - hl, y1 - ht, z1 - z0), colour)


def door_leaf(name: str, width: float, height: float, colour: tuple, thick: float = 0.06,
              knob=None, glass: bool = False, panels: int = 2) -> Part:
    """A door built round its hinge: x 0..width, up 0..height, z -thick..0."""
    d = Part()
    d.box((width / 2, height / 2, -thick / 2), (width, height, thick), colour)
    if glass:
        d.box((width / 2, height * 0.68, 0.002), (width * 0.62, height * 0.42, 0.012), GLASS, glow=True)
        d.box((width / 2, height * 0.24, 0.004), (width * 0.62, height * 0.26, 0.012), tuple(c * 0.8 for c in colour))
    else:
        for i in range(panels):
            y = height * (0.27 + 0.46 * i)
            d.box((width / 2, y, 0.004), (width * 0.66, height * 0.34, 0.012), tuple(c * 0.82 for c in colour))
    if knob is not None:
        knob(d, width, height)
    else:
        d.ball((width - 0.12, height * 0.46, 0.03), 0.04, BRASS, seg=8)
    return d


def place_door(d: Part, hinge: tuple) -> object:
    ob = d.mesh("Door")
    ob.location = at(*hinge)
    return ob


def quoins(m: Part, x: float, z: float, top: float, colour: tuple, side: int) -> None:
    """Corner stones up a brick corner (alternating long and short), proud of both faces."""
    y = 0.25
    k = 0
    while y < top - 0.25:
        w = 0.42 if k % 2 == 0 else 0.26
        m.box((x - side * (w / 2 - 0.03), y + 0.21, z + 0.015), (w, 0.42, 0.06), colour)
        m.box((x + side * 0.015, y + 0.21, z - (w / 2 - 0.03)), (0.06, 0.42, w), colour)
        y += 0.5
        k += 1


def brick_courses(m: Part, x0: float, x1: float, z: float, y0: float, y1: float, step: float = 0.6) -> None:
    """Thin darker courses across a brick face every `step` metres (reads as brick from the camera)."""
    y = y0 + step
    while y < y1 - 0.1:
        m.box(((x0 + x1) / 2, y, z + 0.006), (x1 - x0, 0.035, 0.012), BRICK_DARK)
        y += step


def window(m: Part, x: float, y: float, z: float, w: float, h: float, frame: tuple, sill: tuple = CREAM,
           lace: bool = False, mullion: bool = True) -> None:
    """A window on a south face at z: frame, glass (Glow), a sill and a lintel."""
    m.box((x, y, z + 0.03), (w + 0.14, h + 0.14, 0.05), frame)
    m.box((x, y, z + 0.055), (w, h, 0.02), GLASS, glow=True)
    if mullion:
        m.box((x, y, z + 0.07), (0.05, h, 0.02), frame)
        m.box((x, y + h * 0.12, z + 0.07), (w, 0.05, 0.02), frame)
    if lace:
        for sx in (-1, 1):
            m.box((x + sx * w * 0.36, y + h * 0.05, z + 0.068), (w * 0.24, h * 0.86, 0.012), CHALK)
        m.box((x, y + h * 0.42, z + 0.07), (w, h * 0.12, 0.012), CHALK)
    m.box((x, y - h / 2 - 0.1, z + 0.08), (w + 0.26, 0.08, 0.16), sill)
    m.box((x, y + h / 2 + 0.1, z + 0.05), (w + 0.26, 0.12, 0.08), sill)


def side_window(m: Part, x: float, y: float, z: float, w: float, h: float, frame: tuple, side: int) -> None:
    """A window on an east (side 1) or west (side -1) face at x."""
    m.box((x + side * 0.03, y, z), (0.05, h + 0.14, w + 0.14), frame)
    m.box((x + side * 0.055, y, z), (0.02, h, w), GLASS, glow=True)
    m.box((x + side * 0.07, y, z), (0.02, h, 0.05), frame)
    m.box((x + side * 0.08, y - h / 2 - 0.1, z), (0.16, 0.08, w + 0.26), CREAM)


# ====================================================================== shop: Records & Radio
def shop() -> list:
    """6.5 x 4.5 footprint, door (1.5, 1.687): a brick store with a stepped false front."""
    m = Part()
    fx, back, front = 3.0, -2.15, 1.687
    wall_top = 4.0
    # Plinth and walls.
    m.box((0, 0.12, (front + back) / 2), (fx * 2 + 0.12, 0.24, front - back + 0.06), CREAM_DARK)
    holed_box(m, -fx, fx, 0.0, wall_top, back, front - 0.06, BRICK, (1.5 - 0.55, 1.5 + 0.55, 2.37))
    # The roof: flat, tar grey, with a cream coping and a little vent box.
    m.box((0, wall_top + 0.04, (front + back) / 2), (fx * 2 - 0.1, 0.08, front - back - 0.1), C("4a4a52"))
    for sx in (-1, 1):
        m.box((sx * (fx - 0.06), wall_top + 0.18, (front + back) / 2), (0.16, 0.36, front - back), CREAM)
    m.box((0, wall_top + 0.18, back + 0.08), (fx * 2, 0.36, 0.16), CREAM)
    m.box((1.4, wall_top + 0.35, -1.1), (0.6, 0.6, 0.6), STEEL_DARK)
    m.box((1.4, wall_top + 0.7, -1.1), (0.7, 0.1, 0.7), STEEL)
    # The false front: brick face, stepped top in three steps, cream cap on each step.
    ff_z = front + 0.0
    steps = [(-3.2, -1.6, 5.1), (-1.6, 1.6, 5.9), (1.6, 3.2, 5.1)]
    # Above the openings the face is whole; below it, piers round the window and the door.
    low = 3.1
    for x0, x1, top in steps:
        m.box(((x0 + x1) / 2, (top + low) / 2, ff_z + 0.08), (x1 - x0, top - low, 0.16), BRICK_FRONT)
        m.box(((x0 + x1) / 2, top + 0.07, ff_z + 0.1), (x1 - x0 + 0.08, 0.14, 0.26), CREAM)
    for x0, x1, y0 in ((-3.2, -2.85, 0.0), (0.65, 0.89, 0.0), (2.11, 3.2, 0.0), (-2.85, 0.65, 0.0)):
        y1 = 0.45 if x0 == -2.85 else low
        m.box(((x0 + x1) / 2, (y0 + y1) / 2, ff_z + 0.08), (x1 - x0, y1 - y0, 0.16), BRICK_FRONT)
    m.box((-1.1, (2.75 + low) / 2, ff_z + 0.08), (3.5, low - 2.75, 0.16), BRICK_FRONT)
    m.box((1.5, (2.9 + low) / 2, ff_z + 0.08), (1.22, low - 2.9, 0.16), BRICK_FRONT)
    # A cornice band and a dentil row under it.
    m.box((0, 4.25, ff_z + 0.2), (6.4, 0.18, 0.12), CREAM)
    for i in range(8):
        m.box((-2.8 + i * 0.8, 4.11, ff_z + 0.2), (0.16, 0.1, 0.1), CREAM_DARK)
    brick_courses(m, -3.2, 3.2, ff_z + 0.16, 0.3, 4.1)
    for sx in (-1, 1):
        quoins(m, sx * 3.2, ff_z + 0.16, 4.1, CREAM, sx)
    # The name board across the top step, tilted a little back so the game camera reads it.
    m.board((0, 4.75, ff_z + 0.25), 4.2, 0.7, INK, "RECORDS & RADIO", CHALK, 0.42, frame=BRASS, tilt=0.25)
    # Upper windows (two, arched heads) above the awning.
    for x in (-1.9, 0.0, 1.9):
        window(m, x, 3.45, ff_z + 0.16, 0.7, 0.75, WEST_BLUE)
    # The big shop window left of the door, full of records.
    wx0, wx1, wy0, wy1 = -2.75, 0.55, 0.55, 2.55
    m.box(((wx0 + wx1) / 2, 0.4, ff_z + 0.2), (wx1 - wx0 + 0.2, 0.3, 0.22), CREAM)
    for y in (wy0 - 0.05, wy1 + 0.05):
        m.box(((wx0 + wx1) / 2, y, ff_z + 0.18), (wx1 - wx0 + 0.16, 0.1, 0.06), WEST_BLUE)
    for x in (wx0 - 0.05, wx1 + 0.05):
        m.box((x, (wy0 + wy1) / 2, ff_z + 0.18), (0.1, wy1 - wy0 + 0.16, 0.06), WEST_BLUE)
    m.box(((wx0 + wx1) / 2, (wy0 + wy1) / 2, ff_z - 0.05), (wx1 - wx0, wy1 - wy0, 0.02), C("ffb84a"), glow=True)
    sleeves = [C("e05a3a"), C("3ab0d0"), C("f2c14e"), C("6a4ad0"), C("2fbf71"), C("f4f1ea"), C("ff4fa3")]
    k = 0
    for row, y in enumerate((0.95, 1.62, 2.22)):
        for i in range(6 - row % 2):
            x = wx0 + 0.32 + i * 0.55 + (0.27 if row % 2 else 0)
            m.box((x, y, ff_z + 0.13), (0.42, 0.42, 0.03), sleeves[k % len(sleeves)])
            m.box((x + 0.05, y + 0.02, ff_z + 0.15), (0.26, 0.26, 0.01), INK)
            k += 1
    # A turntable on a stand in the window's middle-bottom.
    m.box((-1.1, 0.7, ff_z + 0.16), (0.6, 0.14, 0.4), WOOD)
    m.cyl((-1.1, 0.78, ff_z + 0.16), 0.17, 0.03, INK, seg=16)
    m.box((-0.86, 0.82, ff_z + 0.08), (0.03, 0.03, 0.2), STEEL)
    # The window's frame bars (the lit back wall behind the records glows at night).
    m.box((-1.1, (wy0 + wy1) / 2, ff_z + 0.2), (0.06, wy1 - wy0, 0.04), WEST_BLUE)
    m.box(((wx0 + wx1) / 2, wy1 - 0.3, ff_z + 0.2), (wx1 - wx0, 0.05, 0.04), WEST_BLUE)
    # The doorway: a recessed frame, a transom light, the dark hall.
    dx, dhalf, dtop = 1.5, 0.53, 2.35
    m.box((dx, dtop + 0.12, ff_z + 0.17), (dhalf * 2 + 0.3, 0.24, 0.08), WEST_BLUE)
    m.box((dx, dtop + 0.42, ff_z + 0.17), (dhalf * 2 + 0.1, 0.36, 0.04), GLASS, glow=True)
    for sx in (-1, 1):
        m.box((dx + sx * (dhalf + 0.08), dtop / 2, ff_z + 0.17), (0.14, dtop, 0.08), WEST_BLUE)
    door_hall(m, dx, dhalf, dtop, ff_z)
    m.box((dx, 0.05, ff_z + 0.32), (dhalf * 2 + 0.5, 0.1, 0.5), CREAM_DARK)
    # The striped awning (blue and white), over the window and the door.
    import mathutils
    tilt = mathutils.Matrix.Rotation(math.radians(28), 4, "X")
    n = 16
    for i in range(n):
        x = -3.0 + (i + 0.5) * 6.0 / n
        col = WEST_BLUE if i % 2 == 0 else CHALK
        m.beam((x, 3.0, ff_z + 0.18), (x, 2.7, ff_z + 0.5), 6.0 / n + 0.003, 0.04, col)
        # The valance.
        m.box((x, 2.62, ff_z + 0.52), (6.0 / n - 0.02, 0.18, 0.03), col)
    for sx in (-1, 1):
        m.rod((sx * 2.95, 2.7, ff_z + 0.5), (sx * 2.95, 3.0, ff_z + 0.18), 0.02, STEEL_DARK)
    del tilt
    # The guitar blade sign on the east corner, with bulbs.
    gx, gy, gz = 3.12, 3.3, ff_z + 0.05
    m.bar((2.9, 4.0, gz), (3.25, 4.0, gz), 0.025, INK)
    m.bar((2.9, 2.7, gz), (3.25, 2.7, gz), 0.025, INK)
    import mathutils as mu
    side = mu.Matrix.Rotation(math.pi / 2, 4, "Z")
    body = [(0.32 * math.cos(t) * (1.0 if math.sin(t) < 0 else 0.82), 0.32 * math.sin(t) * 1.3 - 0.35)
            for t in [2 * math.pi * k / 18 for k in range(18)]]
    m.prism_at(body, 0.08, BRASS, (gx, gy, gz), turn=math.pi / 2)
    m.prism_at([(-0.05, 0.0), (0.05, 0.0), (0.05, 0.9), (-0.05, 0.9)], 0.09, WOOD_DARK, (gx, gy, gz), turn=math.pi / 2)
    m.prism_at([(-0.09, 0.9), (0.09, 0.9), (0.09, 1.1), (-0.09, 1.1)], 0.1, BRASS, (gx, gy, gz), turn=math.pi / 2)
    del side
    for k in range(14):
        t = 2 * math.pi * k / 14
        m.bulb((gx, gy - 0.35 + 0.46 * math.sin(t) * 1.15, gz + 0.42 * math.cos(t)), 0.035, BULB)
    m.cyl((gx, gy - 0.35, gz), 0.09, 0.1, INK, seg=8, m=mu.Matrix.Rotation(math.pi / 2, 4, "Y"))
    # The radio mast on the roof: a red-and-white lattice, a red light on top (600 tris).
    mx, mz = -1.6, -0.9
    m.box((mx, wall_top + 0.1, mz), (0.7, 0.2, 0.7), STEEL_DARK)
    m.tag = "lattice"
    m.lattice((mx, wall_top + 0.2, mz), 6.4, 0.26, 0.06, [EAST_RED, CHALK], r=0.03, rungs=4)
    m.bar((mx, wall_top + 6.6, mz), (mx, 10.6, mz), 0.025, EAST_RED)
    m.ball((mx, 10.75, mz), 0.09, C("ff3a2a"), seg=6, glow=True)
    for sx in (-1, 1):
        m.rod((mx, wall_top + 3.0, mz), (mx + sx * 1.3, wall_top + 0.05, mz + 0.8), 0.008, INK)
    # Side windows (east wall) and a back door.
    for z in (-1.2, 0.4):
        side_window(m, fx, 2.6, z, 0.7, 0.9, WEST_BLUE, 1)
        side_window(m, -fx, 2.6, z, 0.7, 0.9, WEST_BLUE, -1)
    # Lamps either side of the door (brass) and a mail slot.
    for x in (0.75, 2.25):
        m.box((x, 2.0, ff_z + 0.22), (0.08, 0.16, 0.06), BRASS)
        m.bulb((x, 2.18, ff_z + 0.3), 0.08, BULB)
    body_ob = m.mesh("Body")

    def note_knob(d, w, h):
        # The door handle is a brass music note.
        d.ball((w - 0.16, h * 0.42, 0.03), 0.05, BRASS, sq=(1.2, 0.8, 0.6), seg=8)
        d.box((w - 0.115, h * 0.52, 0.03), (0.02, 0.22, 0.02), BRASS)
        d.box((w - 0.08, h * 0.6, 0.03), (0.07, 0.04, 0.02), BRASS)
    d = door_leaf("Door", dhalf * 2 - 0.04, dtop - 0.02, GREEN_DOOR, glass=True, knob=note_knob)
    door = place_door(d, (dx - dhalf + 0.02, 0.0, ff_z))
    return [body_ob, door]


# ====================================================================== gym: Thunder Dome
def gym() -> list:
    """8.198 x 7.949 footprint, door (0, 3.575): a 16-sided drum, banked roof, gold crown, light masts."""
    import mathutils as mu
    m = Part()
    cz = -0.75
    r = 3.05
    drum_h = 3.4
    sides = 16
    grey = C("d9dde4")
    grey_dark = C("b4bac4")
    navy = C("2d3e66")
    storm = C("ffc21a")  # in the amber glass's glow family: one surface fewer, in each shadow pass too
    # Concrete base ring, the drum, a checker band near its top.
    m.cyl((0, 0.15, cz), r + 0.15, 0.3, grey_dark, seg=sides)
    m.cyl((0, drum_h / 2, cz), r, drum_h, grey, seg=sides)
    m.tag = "checker"
    m.cyl((0, 2.69, cz), r + 0.02, 0.56, CHALK, seg=sides)
    ap = r * math.cos(math.pi / sides) + 0.035
    fw = 2 * r * math.sin(math.pi / sides)
    for j in range(sides):
        phi = 2 * math.pi * (j + 0.5) / sides
        if abs(math.sin(phi)) < 0.4 and math.cos(phi) > 0:
            continue
        for half in (0, 1):
            for row in (0, 1):
                if (half + row) % 2:
                    continue
                off = (half - 0.5) * fw / 2
                x = math.sin(phi) * ap + math.cos(phi) * off
                z = cz + math.cos(phi) * ap - math.sin(phi) * off
                m.box((x, 2.55 + row * 0.28, z), (fw / 2, 0.28, 0.03), INK, turn=phi)
    # Pilasters between panels and tall slit windows.
    for k in range(sides):
        a = 2 * math.pi * (k + 0.5) / sides
        m.box((math.sin(a) * (r + 0.05), 1.2, cz + math.cos(a) * (r + 0.05)), (0.16, 2.1, 0.1), grey_dark, turn=a)
        if k % 2 == 0:
            a2 = 2 * math.pi * k / sides
            if abs(math.sin(a2)) < 0.3 and math.cos(a2) > 0:
                continue
            m.box((math.sin(a2) * (r + 0.03), 1.4, cz + math.cos(a2) * (r + 0.03)), (0.3, 1.2, 0.04), GLASS, turn=a2, glow=True)
            for y in (1.0, 1.3, 1.6, 1.9):
                m.box((math.sin(a2) * (r + 0.05), y, cz + math.cos(a2) * (r + 0.05)), (0.36, 0.07, 0.05), INK, turn=a2)
    # The banked roof: a 16-sided cone from the drum rim up to the crown, navy, with ribs.
    m.cyl((0, drum_h + 0.06, cz), r + 0.2, 0.12, CHALK, seg=sides)
    m.cyl((0, drum_h + 0.12 + 0.69, cz), r + 0.15, 1.38, navy, r2=1.25, seg=sides)
    for k in range(sides):
        a = 2 * math.pi * k / sides
        m.rod((math.sin(a) * (r + 0.16), drum_h + 0.14, cz + math.cos(a) * (r + 0.16)),
              (math.sin(a) * 1.27, 4.9, cz + math.cos(a) * 1.27), 0.05, grey)
    # Night neon: a cyan tube round the drum under the roof's rim and a pink
    # one round the crown's foot, a storm-yellow frame round the entrance block's face.
    m.tube([(math.sin(2 * math.pi * k / sides) * (r + 0.08), drum_h - 0.12, cz + math.cos(2 * math.pi * k / sides) * (r + 0.08))
            for k in range(sides)], NEON_CYAN, r=0.035, closed=True)
    m.tube([(math.sin(2 * math.pi * k / sides) * 1.32, 4.88, cz + math.cos(2 * math.pi * k / sides) * 1.32)
            for k in range(sides)], NEON_PINK, r=0.03, closed=True)
    # The gold glass crown (glows at dusk) and its cap.
    m.cyl((0, 4.9 + 0.3, cz), 1.2, 0.6, BRASS, seg=sides, glow=True)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.box((math.sin(a) * 1.21, 5.2, cz + math.cos(a) * 1.21), (0.06, 0.6, 0.06), grey_dark, turn=a)
    m.cyl((0, 5.55, cz), 1.3, 0.1, grey, seg=sides)
    m.ball((0, 5.6, cz), 0.6, navy, sq=(2.0, 0.5, 2.0), seg=12)
    m.cyl((0, 6.0, cz), 0.05, 0.6, STEEL, seg=6)
    # A storm flag on the cap pole.
    m.prism_at([(0, 0), (0.55, -0.12), (0, -0.3)], 0.02, storm, (0.05, 6.28, cz))
    # The entrance block: dark, with GYM and a yellow lightning bolt, out to the door plane.
    front = 3.575
    ex = 1.45
    holed_box(m, -ex, ex, 0.0, 3.1, cz + r - 0.4, front - 0.05, C("2a2e38"), (-0.58, 0.58, 2.32))
    m.box((0, 3.18, (front + cz + r - 0.4) / 2), (ex * 2 + 0.2, 0.16, front - (cz + r - 0.4) + 0.12), storm)
    door_hall(m, 0, 0.56, 2.3, front - 0.05)
    for sx in (-1, 1):
        m.box((sx * 0.66, 1.2, front - 0.02), (0.14, 2.4, 0.06), storm)
    m.box((0, 2.4, front - 0.02), (1.46, 0.14, 0.06), storm)
    m.tube([(-1.42, 0.3, front + 0.02), (-1.42, 3.05, front + 0.02), (1.42, 3.05, front + 0.02), (1.42, 0.3, front + 0.02)],
           storm, r=0.03)
    # The scoreboard over the door: "WREN vs YOU", with bulbs round it.
    m.board((0, 3.95, front - 0.25), 2.6, 0.95, INK, "", CHALK, 0.3, frame=grey_dark, tilt=0.3)
    sb = mu.Matrix.Translation(at(0, 3.95, front - 0.25)) @ mu.Matrix.Rotation(-0.3, 4, "X")
    m.words("WREN", sb @ mu.Matrix.Translation((-0.68, -0.04, 0.12)), 0.34, storm, 1.0, glow=True)
    m.words("vs", sb @ mu.Matrix.Translation((0.0, -0.04, 0.12)), 0.22, CHALK, 0.4)
    m.words("YOU", sb @ mu.Matrix.Translation((0.7, -0.04, 0.12)), 0.34, NEON_CYAN, 1.0, glow=True)
    m.words("GYM", sb @ mu.Matrix.Translation((0.0, -0.04, -0.27)), 0.24, NEON_PINK, 1.0, glow=True)
    for k in range(12):
        x = -1.2 + k * 2.4 / 11
        m.bulb((x, 3.95 + 0.52 * math.cos(0.3), front - 0.25 - 0.52 * math.sin(0.3) + 0.04), 0.035, BULB)
    # The lightning bolt on the block's face, beside the door.
    bolt = [(0.0, 0.0), (0.22, 0.55), (0.08, 0.55), (0.3, 1.1), (-0.05, 0.45), (0.1, 0.45), (-0.12, 0.0)]
    for sx in (-1, 1):
        m.prism_at([(x * sx, y) for x, y in bolt] if sx > 0 else [(x * sx, y) for x, y in reversed(bolt)],
                   0.05, storm, (sx * 1.15, 0.9, front + 0.03), glow=True)
    # Four light masts at the corners with panel heads of round lamps.
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x, z = sx * 3.62, (3.45 if sz > 0 else -3.5)
        m.box((x, 0.15, z), (0.5, 0.3, 0.5), grey_dark)
        m.tag = "lattice"
        m.lattice((x, 0.3, z), 8.4, 0.16, 0.08, [STEEL, STEEL_DARK], r=0.03, rungs=4, braces=False)
        m.tag = "body"
        face = math.atan2(-0.35 * sx, 1.0)
        m.box((x, 9.2, z), (0.95, 0.8, 0.14), INK, turn=face)
        for i in range(4):
            for j in range(2):
                lx = -0.33 + i * 0.22
                ly = 9.0 + j * 0.38
                off = mu.Vector((lx * math.cos(face), 0.0, -lx * math.sin(face)))
                fwd = mu.Vector((math.sin(face), 0.0, math.cos(face))) * 0.09
                m.bulb((x + off.x + fwd.x, ly, z + off.z + fwd.z), 0.1, C("fff6d0"))
    # Checker bunting from the masts to the crown (small flags).
    for sx in (-1, 1):
        a = mu.Vector((sx * 3.7, 7.5, 3.5))
        b = mu.Vector((0.0, 5.6, cz + 1.2))
        for k in range(1, 9):
            t = k / 9
            p = a.lerp(b, t)
            p.y -= math.sin(math.pi * t) * 0.5
            m.prism_at([(-0.12, 0), (0.12, 0), (0, -0.28)], 0.02, INK if k % 2 else CHALK, (p.x, p.y, p.z), turn=0.0)
    # Tyres stacked by the block (pit-yard feel, inside the footprint).
    for sx in (-1, 1):
        for k in range(3):
            m.cyl((sx * 2.55, 0.14 + k * 0.27, 3.2), 0.36, 0.25, C("26262c"), seg=10)
            m.cyl((sx * 2.55, 0.14 + k * 0.27, 3.2), 0.2, 0.26, C("e8e4dc") if k == 1 else C("3a3a42"), seg=6)
    body_ob = m.mesh("Body")
    dw = 1.12
    d = door_leaf("Door", dw, 2.28, C("39404c"), glass=True)
    d.box((dw / 2, 1.0, 0.01), (dw * 0.9, 0.06, 0.02), STEEL)
    door = place_door(d, (-dw / 2, 0.0, front - 0.05))
    return [body_ob, door]


# ====================================================================== home: the Inn
def home() -> list:
    """5.93 x 4.46 footprint, door (0.7, 1.0): a tall brick hotel, fire escape on the east."""
    import mathutils as mu
    m = Part()
    x0, x1, back, front = -2.8, 2.3, -2.05, 1.0
    top = 5.5
    m.box(((x0 + x1) / 2, 0.15, (front + back) / 2), (x1 - x0 + 0.1, 0.3, front - back + 0.06), CREAM_DARK)
    m.box((0.7, 0.15, front - 0.62), (1.04, 0.3, 1.24), CREAM_DARK)
    holed_box(m, x0, x1, 0.0, top, back, front - 0.04, BRICK, (0.7 - 0.52, 0.7 + 0.52, 2.42))
    brick_courses(m, x0, x1, front - 0.02, 0.3, top - 0.4, 0.55)
    quoins(m, x0, front, top - 0.4, CREAM, -1)
    quoins(m, x1, front, top - 0.4, CREAM, 1)
    # A cream band between the storeys and the cornice with brackets.
    m.box(((x0 + x1) / 2, 2.75, front + 0.04), (x1 - x0 + 0.1, 0.16, 0.12), CREAM)
    m.box(((x0 + x1) / 2, top - 0.15, front + 0.1), (x1 - x0 + 0.3, 0.3, 0.3), CREAM)
    m.box(((x0 + x1) / 2, top + 0.06, (front + back) / 2), (x1 - x0 + 0.3, 0.12, front - back + 0.3), CREAM_DARK)
    for i in range(9):
        x = x0 + 0.2 + i * (x1 - x0 - 0.4) / 8
        m.box((x, top - 0.42, front + 0.08), (0.1, 0.24, 0.16), CREAM)
    # The slate roof: a low hip behind the cornice.
    hip_roof(m, ((x0 + x1) / 2, top + 0.05, (front + back) / 2), x1 - x0 - 0.2, front - back - 0.2, 0.9, 1.6, SLATE)
    # A chimney with a cream cap.
    m.box((x0 + 0.6, top + 0.8, back + 0.6), (0.5, 1.6, 0.5), BRICK_DARK)
    m.box((x0 + 0.6, top + 1.65, back + 0.6), (0.62, 0.12, 0.62), CREAM)
    # The wooden water tank on legs (to 8.3 m).
    tx, tz = -0.9, -0.9
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        m.rod((tx + sx * 0.55, top, tz + sz * 0.55), (tx + sx * 0.5, top + 1.2, tz + sz * 0.5), 0.06, WOOD_DARK)
    m.rod((tx - 0.55, top + 0.6, tz + 0.55), (tx + 0.55, top + 0.6, tz + 0.55), 0.03, WOOD_DARK)
    m.cyl((tx, top + 1.25, tz), 0.85, 0.1, WOOD_DARK, seg=14)
    m.cyl((tx, top + 1.3 + 0.7, tz), 0.78, 1.4, WOOD, seg=14)
    for y in (top + 1.55, top + 2.0, top + 2.45):
        m.cyl((tx, y, tz), 0.8, 0.05, STEEL_DARK, seg=14)
    m.cyl((tx, top + 2.7 + 0.15, tz), 0.84, 0.3, WOOD_DARK, r2=0.1, seg=14)
    # Six windows (four up, two down), lace curtains, window boxes of red geraniums.
    for x in (-2.35, -1.15, 0.15, 1.45):
        window(m, x, 4.0, front, 0.72, 1.1, WEST_BLUE, lace=True)
        m.box((x, 3.28, front + 0.2), (0.86, 0.18, 0.22), WOOD_DARK)
        for k in range(5):
            m.nub((x - 0.34 + k * 0.17, 3.42, front + 0.22), 0.09, C("d8343a") if k % 2 == 0 else C("3e7a32"))
    for x in (-2.1, -0.75):
        window(m, x, 1.55, front, 0.8, 1.3, WEST_BLUE, lace=True)
    # The doorway (x 0.7), a fanlight, a short blue-striped awning and two steps.
    dx, dhalf, dtop = 0.7, 0.5, 2.25
    for sx in (-1, 1):
        m.box((dx + sx * (dhalf + 0.08), dtop / 2 + 0.15, front + 0.05), (0.16, dtop, 0.1), CREAM)
    m.box((dx, dtop + 0.3, front + 0.05), (dhalf * 2 + 0.32, 0.2, 0.1), CREAM)
    m.box((dx, dtop + 0.12, front + 0.04), (dhalf * 2, 0.2, 0.02), GLASS, glow=True)
    door_hall(m, dx, dhalf, dtop, front, 0.15)
    for k, (dz, dy) in enumerate(((front + 0.25, 0.1), (front + 0.55, 0.05))):
        m.box((dx, dy, dz), (dhalf * 2 + 0.5 + k * 0.2, dy * 2, 0.32), CREAM_DARK)
    for i in range(7):
        x = dx - 0.75 + (i + 0.5) * 1.5 / 7
        col = WEST_BLUE if i % 2 == 0 else CHALK
        m.beam((x, 2.95, front + 0.06), (x, 2.6, front + 0.85), 1.5 / 7 + 0.003, 0.04, col)
        m.box((x, 2.53, front + 0.87), (1.5 / 7 - 0.02, 0.14, 0.03), col)
    # The door plate "Rest here" beside the door.
    m.board((dx - 0.78, 1.55, front + 0.05), 0.42, 0.22, BRASS, "Rest here", INK, 0.07)
    # The blade sign "INN" on the east corner with bulbs that chase.
    bx, bz = x1 + 0.08, front - 0.1
    m.bar((x1, 4.6, bz), (bx + 0.1, 4.6, bz), 0.03, INK)
    m.bar((x1, 2.3, bz), (bx + 0.1, 2.3, bz), 0.03, INK)
    m.box((bx + 0.22, 3.45, bz), (0.16, 2.3, 0.62), EAST_RED if False else WEST_BLUE)
    m.box((bx + 0.22, 3.45, bz), (0.18, 2.1, 0.5), INK)
    for k, letter in enumerate("INN"):
        y = 4.15 - k * 0.65
        for s in (-1, 1):
            m.words(letter, mu.Matrix.Translation(at(bx + 0.22 + s * 0.095, y, bz)) @ mu.Matrix.Rotation(-s * math.pi / 2, 4, "Z"),
                    0.5, CHALK, 0.5, glow=True)
    for k in range(10):
        y = 2.45 + k * 2.0 / 9
        for zz in (-0.27, 0.27):
            m.bulb((bx + 0.22, y, bz + zz), 0.035, BULB)
    # The black iron fire escape on the east wall, a cat asleep beside a flower pot.
    fx = x1 + 0.02
    for y in (2.75, 4.65):
        m.box((fx + 0.3, y, -0.5), (0.6, 0.05, 2.2), INK)
        for z in (-1.6, 0.6):
            m.rod((fx + 0.56, y, z), (fx + 0.56, y + 0.9, z), 0.025, INK)
        m.rod((fx + 0.56, y + 0.9, -1.6), (fx + 0.56, y + 0.9, 0.6), 0.025, INK)
        m.rod((fx + 0.56, y + 0.45, -1.6), (fx + 0.56, y + 0.45, 0.6), 0.018, INK)
        for z in [-1.6 + i * 0.367 for i in range(7)]:
            m.rod((fx + 0.56, y, z), (fx + 0.56, y + 0.9, z), 0.012, INK)
    for k in range(9):
        y = 2.75 + (4.65 - 2.75) * k / 8
        z = 0.5 - 1.9 * k / 8
        m.box((fx + 0.3, y, z), (0.5, 0.03, 0.2), INK)
    for s in (-1, 1):
        m.rod((fx + 0.3 + s * 0.25, 2.75, 0.55), (fx + 0.3 + s * 0.25, 4.65, -1.45), 0.025, INK)
    side_window(m, x1, 4.0, -0.5, 0.7, 1.0, WEST_BLUE, 1)
    side_window(m, x0, 4.0, -0.5, 0.7, 1.0, WEST_BLUE, -1)
    side_window(m, x0, 1.5, -0.5, 0.7, 1.0, WEST_BLUE, -1)
    cat = (fx + 0.3, 4.68, 0.25)
    m.ball((cat[0], cat[1] + 0.1, cat[2]), 0.14, C("e08a3a"), sq=(1.0, 0.7, 1.6), seg=8)
    m.ball((cat[0], cat[1] + 0.16, cat[2] + 0.2), 0.08, C("e08a3a"), seg=8)
    for s in (-1, 1):
        m.cyl((cat[0] + s * 0.04, cat[1] + 0.22, cat[2] + 0.22), 0.025, 0.06, C("e08a3a"), r2=0.0, seg=4)
    m.bar((cat[0], cat[1] + 0.05, cat[2] - 0.2), (cat[0] + 0.15, cat[1] + 0.04, cat[2] + 0.1), 0.025, C("c06a2a"), sides=4)
    m.cyl((fx + 0.3, 4.68 + 0.12, -0.15), 0.1, 0.24, C("b0603a"), r2=0.13, seg=8)
    m.ball((fx + 0.3, 4.95, -0.15), 0.13, C("d8343a"), seg=8)
    # Two wall lamps by the door.
    for x in (dx - 0.85, dx + 0.85):
        m.box((x, 2.0, front + 0.06), (0.08, 0.2, 0.06), INK)
        m.bulb((x, 2.2, front + 0.14), 0.08, BULB)
    body_ob = m.mesh("Body")
    d = door_leaf("Door", dhalf * 2 - 0.04, dtop - 0.17, C("2a3f6e"), panels=2)
    door = place_door(d, (dx - dhalf + 0.02, 0.15, front - 0.02))
    return [body_ob, door]


# ====================================================================== medical: the clinic
def medical() -> list:
    """5.4 x 5.99 footprint, door (0, 2.95): a cream art deco box with rounded front corners."""
    import mathutils as mu
    m = Part()
    cream = C("f1ece0")
    cream2 = C("f6f2e8")
    mint = C("9fe0c8")
    mint_dark = C("6fbfa4")
    chrome = C("c8ccd2")
    heart = C("2fbf71")
    hx, back, front, rc = 2.55, -2.95, 2.15, 0.7
    wall_h = 4.2
    # The plan: a box with rounded front corners, as a lathe of quarter circles plus boxes.
    m.box((0, 0.12, (front + back) / 2), (hx * 2 + 0.1, 0.24, front - back + 0.05), C("d8d2c4"))
    m.box((0, wall_h / 2, (back + front - rc) / 2), (hx * 2, wall_h, front - rc - back), cream)
    holed_box(m, -(hx - rc), hx - rc, 0.0, wall_h, front - rc, front, cream, (-0.6, 0.6, 2.36))
    for sx in (-1, 1):
        m.cyl((sx * (hx - rc), wall_h / 2, front - rc), rc, wall_h, cream, seg=20)
    # A mint band under the parapet, round the corners too.
    for y0, h, col, grow in ((wall_h - 0.55, 0.4, mint, 0.03), (wall_h, 0.12, cream2, 0.06)):
        m.box((0, y0 + h / 2, (back + front - rc) / 2), (hx * 2 + grow * 2, h, front - rc - back), col)
        m.box((0, y0 + h / 2, front - rc / 2 + grow / 2), ((hx - rc) * 2, h, rc + grow), col)
        for sx in (-1, 1):
            m.cyl((sx * (hx - rc), y0 + h / 2, front - rc), rc + grow, h, col, seg=20)
    # Stepped parapet to 5.1 m, three steps, the middle highest.
    for w, y0, h in ((hx * 2 - 0.2, wall_h + 0.12, 0.35), (3.0, wall_h + 0.47, 0.3), (1.6, wall_h + 0.77, 0.33)):
        m.box((0, y0 + h / 2, front - 0.35), (w, h, 0.3), cream2)
        m.box((0, y0 + h - 0.03, front - 0.35), (w + 0.06, 0.06, 0.34), mint_dark)
    # The roof membrane: a grey-green tar with seams (a pale one reads as a bare white slab
    # from the gym's door), a painted green cross on a white disc for the clinic, seen from above.
    m.box((0, wall_h + 0.2, (front + back) / 2), (hx * 2 - 0.2, 0.1, front - back - 0.3), C("707a74"))
    for k in range(5):
        m.box((-hx + 0.6 + k * 0.95, wall_h + 0.255, (front + back) / 2 - 0.1), (0.03, 0.012, front - back - 0.6), C("5c6660"))
    m.cyl((-0.9, wall_h + 0.26, 0.9), 0.85, 0.02, cream2, seg=20)
    m.box((-0.9, wall_h + 0.275, 0.9), (1.1, 0.02, 0.34), heart)
    m.box((-0.9, wall_h + 0.275, 0.9), (0.34, 0.02, 1.1), heart)
    # The roof as the game's camera sees it from above: a cream coping round the edge, a mint roof hatch,
    # a skylight, a steel air box with its fan, and two vent pipes.
    roof_y = wall_h + 0.25
    for sx in (-1, 1):
        m.box((sx * (hx - 0.12), roof_y + 0.12, (back + front - rc) / 2), (0.2, 0.24, front - rc - back), cream2)
    m.box((0, roof_y + 0.12, back + 0.12), (hx * 2 - 0.2, 0.24, 0.2), cream2)
    m.box((-1.3, roof_y + 0.1, -1.9), (0.9, 0.2, 0.9), mint_dark)
    m.box((-1.3, roof_y + 0.22, -1.9), (0.7, 0.04, 0.7), mint)
    m.box((0.9, roof_y + 0.12, -0.6), (1.3, 0.24, 1.0), chrome)
    for i in range(3):
        for j in range(2):
            m.box((0.5 + i * 0.4, roof_y + 0.25, -0.82 + j * 0.44), (0.34, 0.03, 0.38), GLASS_COOL)
    m.box((1.5, roof_y + 0.35, -2.1), (0.9, 0.7, 0.7), C("a8b0b8"))
    m.cyl((1.5, roof_y + 0.71, -2.1), 0.28, 0.03, C("5c636c"), seg=10)
    for x, z in ((-0.4, -2.3), (-1.6, -0.2)):
        m.cyl((x, roof_y + 0.25, z), 0.08, 0.5, C("8a929c"), seg=6)
    # Three chrome speed lines wrapping each rounded corner.
    for k in range(3):
        y = 1.6 + k * 0.22
        for sx in (-1, 1):
            cx = sx * (hx - rc)
            pts = []
            for i in range(9):
                a = (math.pi / 2) * i / 8
                pts.append((cx + sx * math.sin(a) * (rc + 0.03), y, front - rc + math.cos(a) * (rc + 0.03)))
            pts = [(cx - sx * 0.8, y, front + 0.03)] + pts + [(sx * (hx + 0.03), y, front - rc - 1.2)]
            for a, b in zip(pts[::2], pts[2::2]):
                m.rod(a, b, 0.035, chrome)
    # Porthole-style windows and banded glass on the front either side of the tower.
    for sx in (-1, 1):
        x = sx * 1.6
        m.cyl((x, 2.6, front + 0.02), 0.42, 0.06, chrome, seg=16, m=mu.Matrix.Rotation(math.pi / 2, 4, "X"))
        m.cyl((x, 2.6, front + 0.05), 0.34, 0.03, GLASS, seg=16, m=mu.Matrix.Rotation(math.pi / 2, 4, "X"), glow=True)
        for k in range(3):
            m.box((x, 0.75 + k * 0.32, front + 0.03), (1.0, 0.24, 0.03), GLASS_COOL)
        m.box((x, 1.24, front + 0.03), (1.16, 1.1, 0.02), chrome)
    for z in (-2.1, -0.6, 0.9):
        for sx in (-1, 1):
            side_window(m, sx * hx, 2.2, z, 0.8, 1.0, mint_dark, sx)
    # The red band "Medical Center" across the front, under the parapet (red).
    for sx in (-1, 1):
        m.box((sx * 1.6, 3.4, front + 0.04), (1.5, 0.3, 0.08), EAST_RED)
    # The glass-block tower over the door, from the band up past the parapet (glows mint at night).
    tz0, tz1, tw = front, 2.95, 0.85
    holed_box(m, -tw - 0.1, tw + 0.1, 0.0, 2.8, tz0 - 0.9, tz1 - 0.04, cream2, (-0.55, 0.55, 2.32))
    door_hall(m, 0, 0.55, 2.3, tz1)
    m.box((0, 2.55, tz1 - 0.02), (1.4, 0.16, 0.06), mint_dark)
    m.board((0, 2.83, tz1 + 0.02), 1.86, 0.36, EAST_RED, "Medical Center", CHALK, 0.24, depth=0.05)
    for sx in (-1, 1):
        m.box((sx * 0.65, 1.2, tz1 - 0.02), (0.14, 2.4, 0.06), mint_dark)
    m.box((0, 4.3, (tz0 + tz1) / 2 - 0.1), (tw * 2, 3.0, tz1 - tz0 - 0.2), cream2)
    for i in range(4):
        for j in range(9):
            x = -0.6 + i * 0.4
            y = 3.0 + j * 0.31
            m.box((x, y, tz1 - 0.12), (0.36, 0.27, 0.06), GLASS_COOL if (i + j) % 3 else NEON_MINT, glow=(i + j) % 3 == 0)
    m.box((0, 5.85, (tz0 + tz1) / 2 - 0.1), (tw * 2 + 0.12, 0.12, tz1 - tz0), mint_dark)
    # The green heart sign on the tower, in neon (never a red cross).
    hp = [(0.0, -0.36)]
    for k in range(13):
        t = math.pi * k / 12
        hp.append((0.36 * math.sin(t) ** 3 + 0.0, 0.29 * math.cos(t) - 0.11 * math.cos(2 * t) - 0.04 * math.cos(3 * t)))
    hp = [(x, y) for x, y in hp[1:]]
    outline = [(-x, y) for x, y in reversed(hp)] + [(x, y) for x, y in hp[1:]]
    outline = [(x * 1.5, y * 1.5) for x, y in outline]
    m.box((0, 4.62, tz1 - 0.08), (1.3, 1.15, 0.04), C("e8f6f2"))
    m.prism_at(outline, 0.08, heart, (0, 4.75, tz1 - 0.02), glow=True)
    # A gentle ramp east of the door with a chrome rail.
    for i in range(6):
        x = 0.95 + i * 0.28
        y = 0.12 - i * 0.02
        m.box((x + 0.14, y / 2, (tz0 + tz1) / 2 + 0.02), (0.29, max(y, 0.02), tz1 - tz0 + 0.04), C("d8d2c4"))
    for z in (tz1 - 0.04,):
        m.bar((0.95, 0.95, z), (2.55, 0.85, z), 0.03, chrome)
        for x in (0.95, 1.75, 2.55):
            m.bar((x, 0.0, z), (x, 0.95 - (x - 0.95) * 0.06, z), 0.025, chrome)
    # Little round wall lamps and a planter of mint shrubs west of the door.
    for x in (-0.95, 0.95):
        m.bulb((x, 2.2, tz1 - 0.04), 0.09, BULB)
    m.box((-1.75, 0.3, 2.55), (1.4, 0.4, 0.5), cream2)
    for k in range(4):
        m.ball((-2.25 + k * 0.33, 0.6, 2.55), 0.2, C("3f8a4a"), seg=8)
    body_ob = m.mesh("Body")
    dw = 1.06
    d = door_leaf("Door", dw, 2.28, C("e8f4f0"), glass=True)
    d.box((dw - 0.1, 1.0, 0.012), (0.04, 0.5, 0.02), chrome)
    door = place_door(d, (-dw / 2, 0.0, tz1 - 0.02))
    return [body_ob, door]


BUILDERS = {"shop": shop, "gym": gym, "home": home, "medical": medical}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = argv or list(BUILDERS)
    for name in names:
        reset()
        obs = BUILDERS[name]()
        lo, hi = bounds(obs)
        print("COSTS %s %s" % (name, sorted(COSTS.items(), key=lambda kv: -kv[1])))
        print("BOUNDS %s x %.2f..%.2f z %.2f..%.2f top %.2f" % (name, lo[0], hi[0], lo[2], hi[2], hi[1]))
        export(obs, os.path.join(OUT, "%s-outside.glb" % name))


if __name__ == "__main__":
    main()
