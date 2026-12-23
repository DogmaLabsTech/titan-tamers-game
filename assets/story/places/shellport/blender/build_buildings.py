"""Builds Shellport's four enterable buildings and their cutaway interiors: the Mill Gym,
the River Shop, the River Inn and the Clinic, into assets/story/places/shellport/buildings/.

Run from the repo root in headless Blender:
  blender -b --factory-startup --python-exit-code 1 -P assets/story/places/shellport/blender/build_buildings.py -- \
      --out assets/story/places/shellport [--only gym,shop] [--blend-dir <scratch>]

The contract (as the shared buildings', docs/world-kit.md "buildings"): origin at the middle of the
footprint on the ground, the door facing +z (south); the door is its own mesh "Door", its origin on
the hinge (the doorway's west side, on the inside face of the shut door), built along +x, opening by
turning about up into a dark hall; window glass on the "Glow" material. Each fits its FOOTPRINT and
its door stands at DOOR (x across, z of the door's wall): the numbers place.gd gives the kit (a test,
tests/story/test_place_shellport.gd, checks the models against them). The rooms inside stay the shared ones.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shell_kit as kit  # noqa: E402
from shell_kit import GLOW, Model  # noqa: E402

# footprint [x, height, z], door [x, wall z], door width: mirrored in place.gd's "buildings".
FOOTPRINT = {"gym": (8.2, 8.3, 7.95), "shop": (6.5, 4.9, 4.5), "inn": (5.93, 6.2, 4.46), "clinic": (5.4, 8.2, 5.99)}
DOOR = {"gym": (0.0, 3.575, 1.6), "shop": (1.5, 1.687, 1.0), "inn": (0.7, 1.0, 1.0), "clinic": (0.0, 2.0, 1.1)}

HALL = "1a1412"
## How far the dark behind a door reaches in: no farther than the door opens over, or it stands as a black block in
## the cut-away room.
HALL_DEEP = 0.55
CREAM = "f2ede2"
CREAM_TRIM = "e9e0c8"
IRON = "2b2b2e"
GOLD = "d9b45a"
SILVER = "a8a293"
DARK_TIMBER = "6e5a46"
CEDAR = ["7a5636", "6b4a30", "86603e", "7e5a3a"]
STONE = ["9b9184", "8d98a1", "a49a8b", "857c71", "b39a7a"]
MORTAR = "5f6a70"
GLASS = "ffcc77"


def door_parts(m: Model, door: tuple, height: float, frame: str, depth: float) -> None:
    """The dark hall behind a doorway and the frame round it."""
    x, wall, width = door
    hall = HALL_DEEP
    m.span((x - width / 2, x + width / 2), (0.0, height), (wall - hall, wall - depth + 0.01), "38291f")
    m.span((x - width / 2 - 0.1, x - width / 2), (0.0, height + 0.1), (wall - depth, wall + 0.04), frame)
    m.span((x + width / 2, x + width / 2 + 0.1), (0.0, height + 0.1), (wall - depth, wall + 0.04), frame)
    m.span((x - width / 2 - 0.1, x + width / 2 + 0.1), (height, height + 0.12), (wall - depth, wall + 0.05), frame)


def door_leaf(door: tuple, height: float, colour: str, plank: str, depth: float, extra=None) -> object:
    """The door: planks across its width along +x from the hinge, built round its own origin."""
    x, wall, width = door
    m = Model("Door")
    w = width - 0.04
    n = max(int(w / 0.18), 3)
    for i in range(n):
        x0 = w * i / n
        m.span((x0 + 0.004, x0 + w / n - 0.004), (0.0, height - 0.02), (0.0, 0.06), colour if i % 2 else plank)
    if extra:
        extra(m, w, height)
    ob = m.finish()
    ob.location = kit.at(x - width / 2 + 0.02, 0.0, wall - depth + 0.03)
    return ob


def window(m: Model, x: float, y0: float, y1: float, z: float, w: float, frame: str, sill: str,
           muntin: str = IRON, facing: str = "south", panes: int = 2) -> None:
    """A window on a wall face at `z` (facing south), or at x = `z` facing east/west: frame, glowing
    glass, a cross of glazing bars and a sill."""
    def put(cx: float, cy: float, cz: float, size: tuple, hex_code: str, slot: int = 0) -> None:
        if facing == "south":
            m.box((cx, cy, cz), size, hex_code, slot=slot)
        else:
            sign = 1.0 if facing == "east" else -1.0
            m.box((z + sign * (cz - zz), cy, cx), (size[2], size[1], size[0]), hex_code, slot=slot)
    zz = z
    h = y1 - y0
    put(x, (y0 + y1) / 2, z + 0.01, (w, h, 0.04), GLASS, GLOW)
    put(x, (y0 + y1) / 2, z + 0.05, (0.05, h, 0.03), muntin)
    for k in range(1, panes):
        put(x, y0 + h * k / panes, z + 0.05, (w, 0.05, 0.03), muntin)
    put(x - w / 2 - 0.05, (y0 + y1) / 2, z + 0.05, (0.1, h + 0.2, 0.08), frame)
    put(x + w / 2 + 0.05, (y0 + y1) / 2, z + 0.05, (0.1, h + 0.2, 0.08), frame)
    put(x, y1 + 0.05, z + 0.05, (w + 0.2, 0.1, 0.08), frame)
    put(x, y0 - 0.06, z + 0.1, (w + 0.3, 0.08, 0.2), sill)


def cedar_roof(m: Model, eave: float, ridge: float, back: float, front: float) -> None:
    """Overlap whole shingle courses. Each foot kicks up just clear of the course below."""
    m.paint = "shingle"
    for s in (-1, 1):
        for i in range(10):
            low = (i + m.rng.uniform(-0.055, 0.055)) / 10
            high = min((i + 1.2) / 10, 1)
            x, y = s * 4.15 * (1 - low), eave + (ridge - eave) * low + 0.055
            u, v = s * 4.15 * (1 - high), eave + (ridge - eave) * high
            m.slab([(x, y, back), (x, y, front), (u, v, front), (u, v, back)], 0.074, CEDAR[(i + s) % 4])
    m.paint = ""
    m.beam((0, ridge + 0.07, back - 0.07), (0, ridge + 0.07, front + 0.07), 0.19, DARK_TIMBER)
    for s in (-1, 1):
        m.beam((s * 4.14, eave, back), (s * 4.14, eave, front), 0.17, PINE)
        for i in range(9):
            z = back + (i + 0.5) * (front - back) / 9
            m.beam((s * 4.2, eave - 0.21, z), (s * 3.79, eave + 0.15, z), 0.13, PINE)
        for z in (back, front):
            m.beam((s * 4.18, eave - 0.05, z), (0, ridge, z), 0.16, CREAM_TRIM)


def tin_slope(m: Model, start: float, end: float, foot: tuple, peak: tuple, shades: tuple,
              fold: str, trim: str, sheets: int, across=False) -> None:
    """Standing-seam pans. The ridge coordinate runs along z, or x for the inn and porch roofs."""
    def point(u, t, lift=0):
        v = foot[0] + t * (peak[0] - foot[0])
        y = foot[1] + t * (peak[1] - foot[1]) + lift
        return (u, y, v) if across else (v, y, u)

    step = (end - start) / sheets
    m.paint = "plain"
    m.beam(point(start, 0, -0.04), point(end, 0, -0.04), 0.155, trim)
    for i in range(sheets):
        a = start + i * step
        b = a + step
        t = m.rng.uniform(-0.02, 0.002)
        lip = m.rng.uniform(0, 0.023)
        m.slab([point(a, t, lip), point(b, t, lip), point(b, 1), point(a, 1)], 0.066, m.rng.choice(shades))
        if i:
            m.beam(point(a, t, 0.09), point(a, 1, 0.09), 0.07, fold)
    m.paint = ""
    for u in (start, end):
        m.beam(point(u, -0.025, 0.042), point(u, 1, 0.042), 0.17, trim)
    for i in range(sheets):
        u = start + step * (i + 0.5)
        m.beam(point(u, -0.023, -0.14), point(u, 0.24, -0.14), 0.116, trim)


def gable_tin(m: Model, back: float, front: float, half: float, eave: float, ridge: float,
              shades: tuple, seam: str, count: int) -> None:
    for s in (-1, 1):
        tin_slope(m, back, front, (s * half, eave), (0, ridge), shades, seam, CREAM_TRIM, count)
    m.paint = "plain"
    m.beam((0, ridge + 0.09, back - 0.08), (0, ridge + 0.09, front + 0.08), 0.21, seam)
    m.paint = ""


def vane(m: Model, z: float) -> None:
    """Gilded arrow and a split tail on the hoist hood, below the main ridge cap."""
    m.cylinder((0, 7.56, z), 0.04, 0.79, DARK_TIMBER, sides=6)
    m.blob((0, 8.34, z), 0.087, GOLD)
    m.beam((-0.66, 8.1, z), (0.67, 8.1, z), 0.053, GOLD)
    m.quad([(0.43, 8.31, z), (0.84, 8.1, z), (0.43, 7.89, z)], GOLD)
    for s in (-1, 1):
        m.quad([(-0.61, 8.1, z), (-0.32, 8.1, z), (-0.48, 8.1 + s * 0.2, z), (-0.8, 8.1 + s * 0.2, z)], CORAL)


def stone_courses(m: Model, x0: float, x1: float, y0: float, y1: float, z: float, rows: int,
                  face: str = "south") -> None:
    """Inset fieldstones with slanted shoulders and a few proud quoins."""
    height = (y1 - y0) / rows
    m.paint = "block"
    for r in range(rows):
        x = x0
        while x < x1 - 0.05:
            w = m.rng.uniform(0.41, 0.77)
            if x + w > x1 - 0.24:
                w = x1 - x
            bottom = y0 + height * r + 0.012
            top = bottom + height - 0.024
            left, right = x + 0.012, x + w - 0.012
            outline = [(left, bottom), (right, bottom + m.rng.uniform(0, 0.025)),
                       (right - m.rng.uniform(0, 0.06), top), (left + m.rng.uniform(0, 0.045), top - 0.01)]
            if face == "south":
                points = [(a, b, z + 0.012) for a, b in outline]
            else:
                sign = 1 if face == "east" else -1
                points = [(z + 0.012 * sign, b, a) for a, b in outline[::-sign]]
            colour = m.rng.choice(STONE)
            if face == "south" and (x == x0 or x + w >= x1 - 0.05 or m.rng.random() < 0.29):
                m.slab([(a, b, z - 0.006) for a, b, _ in points], m.rng.uniform(0.04, 0.072), colour)
            else:
                m.quad(points, colour, two_sided=False)
            x += w
    m.paint = ""


def border(m: Model, kind: str, half: float, base: float, back: float, eave: float, colour: str) -> None:
    x, z, width = DOOR[kind]
    for s in (-1, 1):
        edge = x + s * (width / 2 + 0.11)
        m.span((edge, s * (half + 0.08)), (base, base + 0.115), (z, z + 0.09), colour)
        m.span((s * half, s * (half + 0.085)), (base, base + 0.115), (back, z), colour)
        m.span((s * (half - 0.075), s * (half + 0.065)), (base, eave), (back - 0.045, back + 0.1), colour)
        stone_courses(m, back, z, 0, base, s * (half + 0.05), 1, "east" if s > 0 else "west")
        stone_courses(m, *sorted((edge, s * half)), 0, base, z, 1)


def flowers(m: Model, x: float, y: float, z: float, count: int) -> None:
    """A flared lip and two colours of flowers spilling over the sill."""
    w = count * 0.22
    m.box((x, y - 0.13, z + 0.205), (w, 0.23, 0.31), "ae593e")
    m.box((x, y - 0.045, z + 0.21), (w + 0.07, 0.09, 0.36), "dc8151")
    for i in range(count):
        px = x + (i - (count - 1) / 2) * 0.22
        pz = z + (0.32 if i % 2 else 0.24)
        m.blob((px, y + 0.02, pz), 0.17, ("719e43", "4d914e")[i % 2], squash=(1.19, 0.81, 1))
        m.paint = "plain"
        m.blob((px, y + m.rng.uniform(0.12, 0.19), pz + 0.06), 0.108, ("fff4bd", "ff816b", "f5b840")[i % 3])
        m.paint = ""


def battens(m: Model, x0: float, x1: float, y0: float, y_top, z: float, step: float, hex_code: str,
            face: str = "south", width: float = 0.06) -> None:
    """Vertical boards over a wall (y_top a number, or a function of x for a gable's slope)."""
    n = max(int((x1 - x0) / step), 1)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        top = y_top(x) if callable(y_top) else y_top
        if top - y0 < 0.05:
            continue
        if face == "south":
            m.box((x, (y0 + top) / 2, z + 0.02), (width, top - y0, 0.04), hex_code)
        else:
            sign = 1.0 if face == "east" else -1.0
            m.box((z + sign * 0.02, (y0 + top) / 2, x), (0.04, top - y0, width), hex_code)


# ===================================================================== cutaway rooms
OAK = "af7244"
HONEY = "da9d5c"
PINE = "835239"
AQUA = "399d9c"
CORAL = "dd624e"
LINEN = "fff6df"


def inlay(m: Model, x: float, y: float, z: float, w: float, d: float, colour: str, diamond=False) -> None:
    """A single upward face on a solid backing, for floors, textiles and painted details."""
    a, b = w / 2, d / 2
    corners = [(0, b), (a, 0), (0, -b), (-a, 0)] if diamond else [(-a, b), (a, b), (a, -b), (-a, -b)]
    m.quad([(x + u, y, z + v) for u, v in corners], colour, two_sided=False)


def room(m: Model, kind: str, half: float, back: float, front: float, base: float, top: float, wall: str) -> float:
    """Hollow shell behind the facade. Return the walking height above the solid plinth."""
    stone = kind == "gym"
    m.span((-half, half), (base, top), (back, back + 0.12), wall)
    for s in (-1, 1):
        m.span((s * (half - 0.12), s * half), (base, top), (back + 0.12, front), wall)
    m.box((0, 2.08, back + 0.15), (half * 2 - 0.24, 0.12, 0.1), PINE)
    # Stagger the joints and stop short of the dark hall, even on split courses.
    x, z, width = DOOR[kind]
    stop = z - HALL_DEEP - 0.02
    y = base + 0.012
    m.paint = "block" if stone else "board"
    colours = ("c6b29a", "b2aba0", "b9a58d", "b8b4aa") if stone else ("d6a36e", "dfa973", "ca915e", "d69b69")
    for start, end in ((back + 0.12, stop), (stop, front)):
        runs = [(-half + 0.12, half - 0.12)] if end == stop else [(-half + 0.12, x - width / 2), (x + width / 2, half - 0.12)]
        rows = max(1, round((end - start) / (0.74 if stone else 0.32)))
        depth = (end - start) / rows
        for r in range(rows):
            for left, right in runs:
                while left < right - 0.03:
                    length = m.rng.uniform(0.8, 1.3) if stone else m.rng.uniform(1.65, 2.9)
                    if left + length > right - 0.45:
                        length = right - left
                    inlay(m, left + length / 2, y, start + depth * (r + 0.5), length - 0.018,
                          depth - 0.014, m.rng.choice(colours))
                    left += length
    m.paint = ""
    return y


def rug(m: Model, x: float, y: float, z: float, w: float, d: float, dye: str) -> None:
    m.paint = "plain"
    m.box((x, y + 0.014, z), (w, 0.028, d), dye)
    for s in (-1, 1):
        inlay(m, x, y + 0.032, z + s * (d / 2 - 0.09), w, 0.045, LINEN)
        for i in range(9):
            inlay(m, x + (i - 4) * w / 9, y + 0.005, z + s * (d / 2 + 0.035), w / 17, 0.085, LINEN)
    for i in (-1, 0, 1):
        inlay(m, x + i * w * 0.29, y + 0.034, z, w * 0.22, d * 0.48, LINEN, True)
        inlay(m, x + i * w * 0.29, y + 0.038, z, w * 0.12, d * 0.27, GOLD, True)
    m.paint = ""


def bed(m: Model, x: float, y: float, z: float, colour: str, cot=False) -> None:
    frame = "619c9b" if cot else PINE
    m.box((x, y + 0.26, z), (1.04, 0.52, 1.78), frame)
    m.box((x, y + 0.52, z - 0.92), (1.1, 0.96, 0.1), frame)
    m.box((x, y + 0.56, z), (1.07, 0.21, 1.76), LINEN, bevel=0.08)
    m.paint = "plain"
    m.box((x, y + 0.735, z - 0.62), (0.79, 0.2, 0.4), "fffefa", bevel=0.085)
    m.box((x, y + 0.665, z + 0.25), (1.11, 0.19, 1.33), "fffefa" if cot else colour, bevel=0.055)
    m.box((x, y + 0.765, z - 0.31), (1.09, 0.075, 0.18), colour if cot else LINEN)
    if cot:
        inlay(m, x, y + 0.765, z + 0.56, 1.02, 0.11, colour)
        inlay(m, x, y + 0.766, z + 0.7, 1.02, 0.04, colour)
    else:
        for i in range(4):
            for j in range(4):
                patch = (LINEN, GOLD, colour, "f7b488")[(i + j * 3) % 4]
                inlay(m, x + (i - 1.5) * 0.25, y + 0.765, z - 0.07 + j * 0.26, 0.235, 0.245, patch)
    m.paint = ""


def table(m: Model, x: float, y: float, z: float, w: float, d: float) -> None:
    for s in (-1, 1):
        m.box((x + s * (w / 2 - 0.1), y + 0.37, z), (0.12, 0.74, d - 0.12), PINE)
    m.box((x, y + 0.79, z), (w, 0.12, d), HONEY)


def shop_goods(m: Model, y: float) -> None:
    rug(m, 1.31, y, -0.49, 1.57, 1.17, AQUA)
    # Three shelves of labelled boxes and capped tins.
    m.box((-0.83, y + 0.82, -1.88), (3.64, 1.64, 0.12), PINE)
    for x in (-2.6, -0.82, 0.94):
        m.box((x, y + 0.82, -1.65), (0.09, 1.64, 0.43), OAK)
    for j in range(3):
        h = y + 0.16 + j * 0.55
        m.box((-0.83, h, -1.64), (3.7, 0.08, 0.5), HONEY)
        for i in range(8):
            x = -2.36 + i * 0.42 + (0.12 if i >= 4 else 0)
            tint = (CORAL, GOLD, AQUA, LINEN, "7fac61")[(i + 2 * j) % 5]
            if (i + j) % 3:
                m.box((x, h + 0.19, -1.61), (0.32, 0.3, 0.29), tint)
                m.quad([(x - 0.085, h + 0.14, -1.46), (x + 0.085, h + 0.14, -1.46),
                        (x + 0.085, h + 0.24, -1.46), (x - 0.085, h + 0.24, -1.46)], LINEN, two_sided=False)
            else:
                m.cylinder((x, h + 0.04, -1.61), 0.14, 0.35, tint, sides=8)
                m.cylinder((x, h + 0.39, -1.61), 0.12, 0.05, GOLD, sides=8)
    m.box((-1.23, y + 0.43, 0.06), (2.61, 0.86, 0.62), "408887")
    m.box((-1.23, y + 0.92, 0.06), (2.76, 0.12, 0.77), HONEY)
    m.box((-0.45, y + 1.07, 0.04), (0.54, 0.18, 0.46), "476072")
    m.box((-0.45, y + 1.25, -0.09), (0.44, 0.23, 0.17), "405467")
    m.box((-0.45, y + 1.27, 0.002), (0.33, 0.12, 0.025), "b9ecd5")
    for i in range(4):
        m.box((-0.6 + i * 0.1, y + 1.18, 0.135), (0.068, 0.05, 0.11), GOLD if i == 3 else CREAM)
    # Three turns of hawser on the counter.
    m.paint = "plain"
    last = (-1.82, y + 1.02, 0.06)
    for i in range(1, 37):
        angle = math.tau * i / 12
        radius = 0.1 + 0.235 * i / 36
        end = (-1.92 + radius * math.cos(angle), y + 1.02, 0.06 + radius * math.sin(angle))
        m.beam(last, end, 0.078, "f6cd83" if i % 2 else "eab469", round_sides=4)
        last = end
    m.paint = ""
    for s in (-1, 1):
        m.box((2.01, y + 0.31, -1.49 + s * 0.29), (1.09, 0.62, 0.075), OAK)
        m.box((2.01 + s * 0.51, y + 0.31, -1.49), (0.075, 0.62, 0.51), HONEY)
        m.box((2.01, y + 0.55, -1.49 + s * 0.34), (1.15, 0.085, 0.055), PINE)
    for i in (-1, 0, 1):
        x = 2.01 + i * 0.2
        m.beam((x, y, -1.49), (x + i * 0.26, y + 1.46, -1.49), 0.073, HONEY)
        m.box((x + i * 0.26, y + 1.45, -1.49), (0.28, 0.59, 0.11), (CORAL, GOLD, AQUA)[i], roll=11 * i, bevel=0.045)


def inn_furniture(m: Model, y: float) -> None:
    rug(m, -0.02, y, -0.95, 1.84, 1.5, CORAL)
    bed(m, -1.65, y, -0.81, CORAL)
    bed(m, 1.77, y, -0.81, AQUA)
    table(m, 0.63, y, -1.42, 0.78, 0.65)
    m.cylinder((0.63, y + 0.85, -1.42), 0.18, 0.08, GOLD, sides=8)
    m.cylinder((0.63, y + 0.93, -1.42), 0.065, 0.36, PINE, sides=6)
    m.paint = "plain"
    m.cylinder((0.63, y + 1.22, -1.42), 0.28, 0.35, "ffbd61", top=0.16, sides=10, smooth=False)
    m.cylinder((0.63, y + 1.57, -1.42), 0.14, 0.01, LINEN, sides=10)
    # A pot-bellied stove with a brass-edged fire door.
    m.cylinder((-0.59, y, -1.48), 0.34, 0.69, "4b5962", top=0.28, sides=9)
    m.cylinder((-0.59, y + 0.69, -1.48), 0.33, 0.07, "75818a", sides=9)
    m.cylinder((-0.59, y + 0.76, -1.6), 0.11, 0.68, "485563", sides=7)
    m.beam((-0.59, y + 1.4, -1.6), (-0.59, y + 1.4, -1.83), 0.22, "485563", round_sides=7)
    m.box((-0.59, y + 0.35, -1.18), (0.39, 0.36, 0.08), GOLD)
    m.box((-0.59, y + 0.35, -1.13), (0.29, 0.26, 0.04), "eb7044")
    m.paint = ""


def ward(m: Model, y: float) -> None:
    rug(m, 0, y, -0.41, 1.5, 1.96, "60babb")
    for x in (-1.55, 1.55):
        bed(m, x, y, -1.59, AQUA, cot=True)
    # Medicine cupboard with a teal cross and brass knobs.
    m.box((0, y + 0.78, -2.43), (1.26, 1.56, 0.5), "589590")
    for s in (-1, 1):
        m.box((s * 0.295, y + 0.8, -2.16), (0.56, 1.39, 0.07), CREAM)
        m.cylinder((s * 0.09, y + 0.58, -2.125), 0.05, 0.065, GOLD, axis="south", sides=7)
    m.box((0, y + 1.1, -2.11), (0.51, 0.16, 0.04), AQUA)
    m.box((0, y + 1.1, -2.105), (0.16, 0.51, 0.04), AQUA)
    table(m, 1.42, y, 0.02, 1.35, 0.68)
    m.box((1.27, y + 0.87, 0.02), (0.39, 0.04, 0.51), AQUA, yaw=12)
    m.box((1.27, y + 0.9, 0.02), (0.32, 0.03, 0.44), LINEN, yaw=12)
    m.box((1.57, y + 0.87, 0.02), (0.04, 0.04, 0.37), CORAL, yaw=-17)
    for i in range(2):
        x = 1.86 + i * 0.06
        z = -0.1 + i * 0.26
        m.cylinder((x, y + 0.85, z), 0.1, 0.26, (AQUA, CORAL)[i], sides=8)
        m.cylinder((x, y + 1.11, z), 0.075, 0.06, LINEN, sides=8)
    m.cylinder((-1.59, y, 0), 0.24, 0.55, "ce6b4c", top=0.35, sides=9)
    m.cylinder((-1.59, y + 0.52, 0), 0.38, 0.1, "ec9356", sides=9)
    for i in range(7):
        a = i * math.tau / 7
        x, z = -1.59 + 0.28 * math.sin(a), 0.28 * math.cos(a)
        h = y + 0.89 + 0.14 * (i % 3)
        m.beam((-1.59, y + 0.59, 0), (x, h, z), 0.056, "609651")
        m.blob((x, h, z), 0.23, ("7cb956", "4f9b66", "a1ca57")[i % 3], squash=(1, 1.37, 1))


def millworks(m: Model, y: float) -> None:
    rug(m, -0.14, y, 1.15, 2.12, 1.26, "497f9c")
    for z in (-2.17, -0.87):
        m.box((0, y + 0.13, z), (4.7, 0.26, 0.23), PINE)
    for x in (-1.27, 1.27):
        for s in (-1, 1):
            m.box((x + s * 0.6, y + 0.315, -1.52), (0.25, 0.15, 2.06), HONEY)
        m.paint = "stone"
        m.cylinder((x, y + 0.39, -1.52), 0.96, 0.29, "d5c7ac", sides=16, smooth=False)
        m.paint = ""
        m.cylinder((x, y + 0.68, -1.52), 0.21, 0.058, DARK_TIMBER, sides=8)
        # Swept dressing grooves radiating out from the eye of the stone.
        for i in range(12):
            a = i * math.tau / 12
            m.quad([(x + r * math.cos(a + da), y + 0.685, -1.52 + r * math.sin(a + da))
                    for r, da in ((0.24, 0), (0.9, 0.34), (0.9, 0.27))], "95826d", two_sided=False)
    # Delivery trough and raised cheeks.
    for x in (-0.44, 0.44):
        m.beam((x, y + 0.69, -3.33), (x, y + 0.21, -0.61), 0.13, PINE)
        m.box((x, y + 0.33, -3.27), (0.13, 0.66, 0.13), OAK)
    m.slab([(-0.43, y + 0.54, -3.33), (0.43, y + 0.54, -3.33),
            (0.43, y + 0.06, -0.61), (-0.43, y + 0.06, -0.61)], 0.11, HONEY)
    # Horizontal wooden spur gear with an iron axle and inset spokes.
    gx, gz = 2.15, 1.32
    m.cylinder((gx, y, gz), 0.25, 0.72, DARK_TIMBER, sides=8)
    m.cylinder((gx, y + 0.28, gz), 0.94, 0.21, OAK, sides=16)
    m.cylinder((gx, y + 0.49, gz), 0.75, 0.018, PINE, sides=16)
    for i in range(3):
        m.box((gx, y + 0.53 + i * 0.01, gz), (1.68, 0.11, 0.15), HONEY, yaw=i * 60)
    for i in range(14):
        a = i * math.tau / 14
        m.box((gx + math.cos(a), y + 0.385, gz + math.sin(a)), (0.3, 0.19, 0.22), HONEY, yaw=-math.degrees(a))
    m.cylinder((gx, y + 0.72, gz), 0.15, 0.045, "65727c", sides=8)
    for i, (x, z) in enumerate(((-2.91, 0.56), (-2.08, 0.67), (-2.57, 1.27), (-2.99, 1.87), (-1.84, 1.62))):
        m.paint = "plain"
        m.blob((x, y + 0.27, z), 0.415, ("f5db9f", "fff1cf")[i % 2], floor=y, wobble=0.06)
        m.cylinder((x, y + 0.56, z), 0.073, 0.195, "ead19e", top=0.16, sides=6)
        m.cylinder((x, y + 0.626, z), 0.122, 0.054, CORAL, sides=6)
    m.paint = ""


# ===================================================================== the Mill Gym
def gym() -> list:
    """The Mill Gym: an old timber grist mill on a stone base, its gable to the camera, a hoist hood
    (lucam) over the big double door with a rope, pulley and sack, a blue "Mill Gym" board with a wave
    crest, flour dust on the sill and a small handprint on the door. The wheel stands outside it (its
    own landmark, mill-wheel.glb)."""
    m = Model("Gym", 1216)
    x_wall, z_back, z_front = 3.85, -3.85, 3.575
    base_top, eave, ridge = 1.3, 5.0, 8.3
    dx, wall, dw = DOOR["gym"]
    door_h = 2.55
    # Stone base (mortar core, then the stones) and the silver timber above it.
    m.span((-x_wall - 0.04, x_wall + 0.04), (0.0, base_top), (z_back - 0.04, z_front - 0.3), MORTAR)
    for xs in ((-x_wall - 0.04, dx - dw / 2), (dx + dw / 2, x_wall + 0.04)):
        m.span(xs, (0.0, base_top), (z_front - 0.3, z_front), MORTAR)
        stone_courses(m, xs[0], xs[1], 0.0, base_top, z_front, 4)
    for side, face in ((x_wall + 0.04, "east"), (-x_wall - 0.04, "west")):
        stone_courses(m, z_back, z_front, 0.0, base_top, side, 4, face=face)
    floor = room(m, "gym", x_wall, z_back, z_front - 0.3, base_top, eave, SILVER)
    millworks(m, floor)
    for xs in ((-x_wall, dx - dw / 2), (dx + dw / 2, x_wall)):
        m.span(xs, (base_top, eave), (z_front - 0.3, z_front), SILVER)
    m.span((dx - dw / 2, dx + dw / 2), (door_h + 0.12, eave), (z_front - 0.3, z_front), SILVER)
    m.prism((-x_wall, x_wall), eave, ridge, (z_back, z_front), SILVER)
    # A water table (a dark ledge) between stone and wood, and the board lines.
    for side in (-1, 1):
        m.span((side * 0.91, side * 3.93), (1.28, 1.4), (z_front, z_front + 0.08), DARK_TIMBER)
        m.span((side * x_wall, side * 3.93), (1.28, 1.4), (z_back, z_front), DARK_TIMBER)
    slope = (ridge - eave) / x_wall
    for i in range(-9, 10):
        x = i * 0.42
        start = 3.54 if abs(x) < 1.33 else base_top + 0.1
        m.span((x - 0.03, x + 0.03), (start, ridge - abs(x) * slope - 0.1), (z_front, z_front + 0.024), DARK_TIMBER)
    for side, face in ((x_wall, "east"), (-x_wall, "west")):
        battens(m, z_back, z_front, base_top + 0.1, eave - 0.05, side, 0.45, DARK_TIMBER, face=face)
    door_parts(m, DOOR["gym"], door_h, DARK_TIMBER, 0.3)
    for s in (-1, 1):
        m.box((3.8 * s, 3.18, z_front + 0.04), (0.19, 3.62, 0.13), DARK_TIMBER)
        flowers(m, s * 2.55, 1.59, z_front, 5)
    m.box((dx, 2.684, z_front + 0.08), (2.03, 0.165, 0.18), PINE)
    # Eight small cream-framed windows: two low and two high at the front, two on each side.
    for wx in (-2.55, 2.55):
        window(m, wx, 1.75, 2.75, z_front, 0.7, CREAM, CREAM_TRIM)
    for wx in (-2.0, 2.0):
        window(m, wx, 3.55, 4.4, z_front, 0.62, CREAM, CREAM_TRIM)
    for side, face in ((x_wall, "east"), (-x_wall, "west")):
        for wz in (-1.9, 1.3):
            window(m, wz, 2.3, 3.25, side, 0.66, CREAM, CREAM_TRIM, facing=face)
    # The cedar-shingle roof (steep), the ridge cap and fascia boards.
    cedar_roof(m, eave - 0.26, ridge + 0.06, z_back - 0.35, z_front + 0.35)
    # The lucam: a hoist hood over the door, its own small gable roof, rope, pulley and a sack.
    lz0, lz1 = z_front, z_front + 0.75
    m.span((-1.0, 1.0), (5.35, 6.75), (lz0, lz1 - 0.05), SILVER)
    m.span((-0.62, 0.62), (5.35, 6.55), (lz1 - 0.06, lz1 - 0.02), HALL)
    # A warm lamp and hay in the loft's opening, so the darkest spot in town is a friendly one.
    m.blob((0.36, 5.5, lz1 - 0.02), 0.2, "e0bd62", squash=(1.3, 0.8, 0.5), wobble=0.25, detail=0)
    m.blob((-0.38, 5.47, lz1 - 0.02), 0.16, "d2ab50", squash=(1.2, 0.8, 0.5), wobble=0.25, detail=0)
    m.box((-0.34, 6.12, lz1), (0.2, 0.28, 0.08), "ffd27a", slot=GLOW)
    m.box((-0.34, 6.3, lz1), (0.26, 0.06, 0.12), IRON)
    m.prism((-1.15, 1.15), 6.75, 7.55, (lz0, lz1 + 0.15), SILVER)
    for side in (-1, 1):
        m.slab([(side * 1.25, 6.68, lz0), (side * 1.25, 6.68, lz1 + 0.2), (0.0, 7.6, lz1 + 0.2), (0.0, 7.6, lz0)], 0.06, CEDAR[1])
    vane(m, lz1 - 0.03)
    m.span((-1.05, 1.05), (5.25, 5.38), (lz0, lz1 + 0.1), DARK_TIMBER)
    m.beam((0.0, 6.4, lz0), (0.0, 6.4, lz1 + 0.35), 0.12, DARK_TIMBER)
    m.cylinder((-0.04, 6.22, lz1 + 0.3), 0.14, 0.08, IRON, axis="x", sides=10)
    m.beam((0.0, 6.2, lz1 + 0.3), (0.0, 5.25, lz1 + 0.3), 0.025, "c9b98f", round_sides=4)
    # Hoisted up under the hood: lower, it would hang over the sign as the camera sees it.
    m.blob((0.0, 5.0, lz1 + 0.3), 0.26, "e8e0cc", squash=(0.85, 1.25, 0.8), wobble=0.08, detail=1)
    m.box((0.0, 5.32, lz1 + 0.3), (0.12, 0.08, 0.12), "c9b98f")
    # The blue sign board with a carved wave crest, under the lucam.
    m.box((0.0, 3.15, z_front + 0.05), (2.5, 0.72, 0.08), "3d6fa0", bevel=0.02)
    m.box((0.0, 3.15, z_front + 0.03), (2.66, 0.86, 0.04), CREAM_TRIM)
    m.words("Mill Gym", (0.22, 3.15, z_front + 0.09), 0.42, CREAM, 0.009, max_width=1.75)
    m.cylinder((-0.98, 3.15, z_front + 0.09), 0.26, 0.04, CREAM, axis="south", sides=14)
    for k in range(3):
        m.ball((-1.1 + 0.12 * k, 3.1 + 0.04 * (k % 2), z_front + 0.14), 0.07, "3d8fa0", squash=(1.2, 0.6, 0.4), segments=8)
    # The stone sill before the door, dusted with flour.
    m.span((dx - dw / 2 - 0.25, dx + dw / 2 + 0.25), (0.0, 0.12), (z_front, z_front + 0.38), STONE[0])
    for k in range(6):
        m.blob((dx - 0.6 + 0.24 * k, 0.12, z_front + 0.12 + 0.04 * (k % 3)), 0.09, "f4f0e4", squash=(1.2, 0.12, 0.8), wobble=0.2)
    # A loading ledge along the east side, a ladder on the west.
    m.span((x_wall, x_wall + 0.25), (1.35, 1.45), (-3.2, 2.8), DARK_TIMBER)
    for k in range(9):
        y = 0.4 + k * 0.45
        m.span((-x_wall - 0.12, -x_wall - 0.05), (y, y + 0.05), (-2.85, -2.35), DARK_TIMBER)
    for z in (-2.85, -2.35):
        m.span((-x_wall - 0.14, -x_wall - 0.06), (0.1, 4.4), (z - 0.03, z + 0.03), DARK_TIMBER)

    def leaf_extra(d: Model, w: float, h: float) -> None:
        for y in (0.35, h - 0.45):
            d.span((0.05, w - 0.05), (y, y + 0.12), (0.06, 0.09), "5a4a3a")
        d.beam((0.08, 0.5, 0.075), (w / 2 - 0.05, h - 0.5, 0.075), 0.1, "5a4a3a")
        d.beam((w - 0.08, 0.5, 0.075), (w / 2 + 0.05, h - 0.5, 0.075), 0.1, "5a4a3a")
        d.span((w / 2 - 0.02, w / 2 + 0.02), (0.05, h - 0.05), (0.06, 0.1), HALL)
        for y in (0.5, h - 0.6):
            d.span((0.0, 0.32), (y, y + 0.06), (0.09, 0.11), IRON)
        d.cylinder((w / 2 + 0.16, 1.15, 0.09), 0.06, 0.05, IRON, axis="south", sides=8)
        # A small floury handprint: a palm and four fingers.
        d.box((w / 2 + 0.38, 1.25, 0.1), (0.1, 0.11, 0.008), "f4f0e4")
        for f in range(4):
            d.box((w / 2 + 0.34 + f * 0.028, 1.35, 0.1), (0.018, 0.08, 0.008), "f4f0e4")
    return [m.finish(), door_leaf(DOOR["gym"], door_h, "7a5636", "7a6650", 0.3, leaf_extra)]


# ===================================================================== the River Shop
def shop() -> list:
    """The River Shop: a paddle-and-tackle outfitter in forest-green board and batten with a tall
    flat false front (cream trim), a silver tin roof, a porch on cream posts, a canoe
    hung under the east eave; close up: a carved spotted trout over the door, fishing flies pinned in
    the window and a bell on a spring over the door."""
    m = Model("Shop", 1217)
    green, green_dark = "2f5a3c", "24472f"
    x0, x1, z_back, z_front = -2.95, 2.95, -2.1, 1.687
    plinth, eave, ridge = 0.25, 3.2, 4.3
    dx, wall, dw = DOOR["shop"]
    door_h = 2.25
    m.span((x0 - 0.05, x1 + 0.05), (0.0, plinth), (z_back - 0.05, z_front), STONE[1])
    floor = room(m, "shop", x1, z_back, z_front - 0.15, plinth, eave, green)
    shop_goods(m, floor)
    m.prism((x0, x1), eave, ridge, (z_back, z_front - 0.15), green)
    for side, face in ((x1, "east"), (x0, "west")):
        battens(m, z_back, z_front - 0.15, plinth, eave - 0.03, side, 0.36, green_dark, face=face)
    # The false front: a tall flat face, stepped at the top, with cream trim.
    ff_z = z_front - 0.15
    win_x0, win_x1, win_y0, win_y1 = -2.35, 0.25, 0.85, 2.25
    pieces = [((-3.1, win_x0), (plinth, 4.45)), ((win_x1, dx - dw / 2), (plinth, 4.45)),
              ((dx + dw / 2, 3.1), (plinth, 4.45)), ((win_x0, win_x1), (plinth, win_y0)),
              ((win_x0, win_x1), (win_y1, 4.45)), ((dx - dw / 2, dx + dw / 2), (door_h + 0.12, 4.45))]
    for xs, ys in pieces:
        m.span(xs, ys, (ff_z, z_front), green)
    m.span((-1.3, 1.3), (4.45, 4.9), (ff_z, z_front), green)
    for left, right in ((-2.93, -2.59), (0.44, 0.86), (2.17, 2.9)):
        battens(m, left, right, plinth, 2.75, z_front, 0.34, green_dark)
    border(m, "shop", x1, plinth, z_back, eave, CREAM_TRIM)
    flowers(m, -1.05, 0.7, z_front, 8)
    for xs in ((-3.15, -3.0), (3.0, 3.15)):
        m.span(xs, (plinth, 4.5), (ff_z - 0.02, z_front + 0.06), CREAM)
    m.span((-3.2, 3.2), (4.4, 4.52), (ff_z - 0.02, z_front + 0.08), CREAM)
    m.span((-1.4, 1.4), (4.85, 4.97), (ff_z - 0.02, z_front + 0.08), CREAM)
    for xs in ((-1.42, -1.3), (1.3, 1.42)):
        m.span(xs, (4.45, 4.9), (ff_z - 0.02, z_front + 0.06), CREAM)
    # The name board.
    m.box((0.0, 3.72, z_front + 0.05), (4.4, 0.78, 0.07), "1f3d29", bevel=0.02)
    m.words("River Shop", (0.0, 3.72, z_front + 0.09), 0.5, CREAM, 0.03, max_width=4.0)
    # The big display window: glass, frame and pinned fishing flies.
    m.span((win_x0, win_x1), (win_y0, win_y1), (z_front - 0.06, z_front - 0.03), GLASS, slot=GLOW)
    for xs in ((win_x0 - 0.1, win_x0), (win_x1, win_x1 + 0.1), (-1.08, -1.02)):
        m.span(xs, (win_y0 - 0.05, win_y1 + 0.05), (z_front - 0.03, z_front + 0.04), CREAM)
    m.span((win_x0 - 0.1, win_x1 + 0.1), (win_y1, win_y1 + 0.1), (z_front - 0.03, z_front + 0.05), CREAM)
    m.span((win_x0 - 0.2, win_x1 + 0.2), (win_y0 - 0.1, win_y0), (z_front - 0.03, z_front + 0.15), CREAM)
    flies = ["e8742f", "e8c13a", "3d8fa0", "e07aa6", "9a3f2e", "f3ecef"]
    for k in range(12):
        fx = win_x0 + 0.2 + (k % 6) * 0.4 + (0.1 if k >= 6 else 0.0)
        fy = 1.5 + (0.38 if k < 6 else 0.0)
        m.box((fx, fy, z_front - 0.01), (0.07, 0.04, 0.02), flies[k % len(flies)])
        m.quad([(fx, fy, z_front), (fx + 0.066, fy - 0.045, z_front), (fx + 0.05, fy, z_front)], "e8e4c6", two_sided=False)
    door_parts(m, DOOR["shop"], door_h, CREAM, 0.15)
    tin = ("afbfbe", "c8d3d0", "c0cbc9", "b4c5c6")
    gable_tin(m, z_back - 0.25, ff_z - 0.02, 3.2, 3.13, ridge + 0.06, tin, "788f95", 8)
    # The porch: a deck, cream posts and a tin shed roof.
    m.span((-3.15, 3.2), (0.0, 0.22), (z_front, 2.25), "9a7650")
    for k in range(12):
        x = -3.1 + k * 0.53
        m.span((x, x + 0.02), (0.221, 0.225), (z_front, 2.25), "7a5636")
    for px in (-2.95, 0.55, 2.55):
        m.span((px - 0.07, px + 0.07), (0.22, 2.78), (2.05, 2.19), CREAM)
    m.span((-3.15, 3.2), (2.72, 2.86), (2.02, 2.22), CREAM)
    tin_slope(m, -3.22, 3.22, (2.36, 2.86), (z_front, 3.08), tin, "788f95", CREAM_TRIM, 10, across=True)
    # The carved trout over the door, painted with spots.
    tx, ty, tz = dx, 2.55, z_front + 0.07
    m.ball((tx, ty, tz), 0.42, "9aa86a", squash=(1.0, 0.3, 0.12), segments=12)
    m.ball((tx, ty - 0.04, tz + 0.01), 0.36, "e8a088", squash=(1.0, 0.12, 0.1), segments=10)
    m.quad([(tx - 0.4, ty, tz), (tx - 0.62, ty + 0.15, tz), (tx - 0.62, ty - 0.15, tz)], "8a965a")
    for k in range(7):
        m.ball((tx - 0.25 + k * 0.08, ty + 0.03 + 0.03 * (k % 2), tz + 0.045), 0.018, "3a3a2a", segments=6)
    m.ball((tx + 0.3, ty + 0.02, tz + 0.04), 0.025, IRON, segments=6)
    # A bell on a spring over the door.
    m.beam((dx + 0.38, 2.42, z_front + 0.02), (dx + 0.38, 2.3, z_front + 0.12), 0.015, IRON)
    m.cylinder((dx + 0.38, 2.14, z_front + 0.12), 0.06, 0.14, GOLD, top=0.025, sides=10)
    # The canoe hung under the east eave on two brackets.
    for z in (-1.4, 1.0):
        m.span((2.95, 3.22), (2.55, 2.62), (z - 0.03, z + 0.03), IRON)
    m.ball((3.08, 2.42, -0.2), 1.7, "d8642f", squash=(0.11, 0.08, 1.0), segments=14)
    m.ball((3.08, 2.36, -0.2), 1.62, "e8c13a", squash=(0.1, 0.03, 0.98), segments=12)
    # Side windows.
    window(m, 0.0, 1.0, 2.0, x0, 0.8, CREAM, CREAM, facing="west")
    window(m, -0.6, 1.0, 2.0, x1, 0.8, CREAM, CREAM, facing="east")

    def leaf_extra(d: Model, w: float, h: float) -> None:
        d.span((0.2, w - 0.2), (1.2, 1.9), (0.06, 0.075), GLASS, slot=GLOW)
        d.span((0.15, w - 0.15), (1.15, 1.2), (0.06, 0.09), CREAM)
        d.span((0.15, w - 0.15), (1.9, 1.95), (0.06, 0.09), CREAM)
        d.cylinder((w - 0.14, 1.0, 0.07), 0.04, 0.05, GOLD, axis="south", sides=8)
    return [m.finish(), door_leaf(DOOR["shop"], door_h, "3d8fa0", "357e8e", 0.15, leaf_extra)]


# ===================================================================== the River Inn
def inn() -> list:
    """The River Inn: a log lodge in two honey tones with cream chinking, a green metal roof over a
    deep porch on log posts, a river-stone chimney; close up: dovetail notches at the corners, a pink
    patchwork quilt over the porch rail, a paddle-shaped "River Inn" sign and two rocking chairs."""
    m = Model("Inn", 1218)
    logs = ["a7743f", "8a5d32"]
    x0, x1, z_back, z_front = -2.5, 2.5, -2.0, 1.0
    base, top = 0.3, 2.9
    dx, wall, dw = DOOR["inn"]
    door_h = 2.2
    courses = 10
    h = (top - base) / courses
    r = h * 0.56
    m.span((x0 - 0.15, x1 + 0.15), (0.0, base), (z_back - 0.15, z_front + 0.05), STONE[1])
    floor = room(m, "inn", x1 - 0.05, z_back + 0.05, z_front - 0.22, base, top, "efe3c6")
    inn_furniture(m, floor)
    for xs in ((x0, dx - dw / 2), (dx + dw / 2, x1)):
        m.span(xs, (base, top), (z_front - 0.22, z_front - 0.13), "efe3c6")
    openings = [(-2.0, -0.85, 1.0, 2.05), (dx - dw / 2, dx + dw / 2, 0.0, door_h), (1.55, 2.2, 1.0, 2.05)]
    for c in range(courses):
        y = base + h * (c + 0.5)
        col = logs[c % 2]
        # Front logs along x, broken round the window and door openings; the ends run past the corners.
        cuts = [x0 - 0.22]
        for a, b, lo, hi in openings:
            if lo < y < hi:
                cuts += [a, b]
        cuts.append(x1 + 0.22)
        for k in range(0, len(cuts), 2):
            if cuts[k + 1] - cuts[k] > 0.05:
                m.cylinder((cuts[k], y, z_front - 0.12), r, cuts[k + 1] - cuts[k], col, axis="x", sides=7)
        # Side logs along z, a half log up (the dovetail weave), and a squared end at each corner.
        yz = y + (h / 2 if c % 2 else 0.0)
        if yz < top:
            for side in (x0, x1):
                m.cylinder((side, yz, z_back - 0.18), r, z_front - z_back + 0.3, logs[(c + 1) % 2], axis="south", sides=7)
                m.box((side, yz, z_front + 0.12), (2 * r * 0.95, 2 * r * 0.9, 0.06), "c79a62")
        for side in (x0 - 0.22, x1 + 0.22):
            m.box((side, y, z_front - 0.12), (0.06, 2 * r * 0.9, 2 * r * 0.95), "c79a62")
    # Gable ends (boards) east and west, the roof over the porch, its seams and a ridge cap.
    ridge_y, ridge_z = 4.55, -0.55
    # Take the end boards right up to the underside of the overhanging roof.
    m.span((x0, x1), (top, 3.48), (z_back, z_front - 0.08), logs[1])
    m.prism((x0, x1), 3.48, ridge_y, (z_back - 0.08, z_front - 0.02), logs[0], along="x")
    for foot in ((2.23, 2.72), (-2.23, 3.4)):
        tin_slope(m, -2.85, 2.85, foot, (ridge_z, ridge_y), ("589167", "56885d", "65996c", "50835b"),
                  "366349", "865a38", 11, across=True)
    m.beam((-2.94, ridge_y + 0.09, ridge_z), (2.94, ridge_y + 0.09, ridge_z), 0.2, "396849")
    # The windows and the door's frame.
    for a, b, lo, hi in (openings[0], openings[2]):
        window(m, (a + b) / 2, lo + 0.06, hi - 0.06, z_front - 0.1, b - a - 0.12, "e8dcc0", "8a5d32")
    door_parts(m, DOOR["inn"], door_h, "8a5d32", 0.25)
    m.box((dx, 2.34, z_front), (1.48, 0.15, 0.23), HONEY)
    for s in (-1, 1):
        m.span((s * 2.49, s * 2.69), (base - 0.05, base + 0.07), (z_back - 0.16, z_front), PINE)
        stone_courses(m, z_back, z_front, 0, base, s * 2.65, 1, "east" if s > 0 else "west")
    # The river-stone chimney on the west end, with a cap.
    cx, cz = -2.68, -0.6
    # Stone laid on stone, narrower as it goes up: each course a little out of true, big stones turned at its corners.
    m.paint = "block"
    rng = m.rng
    y, k = 0.0, 0
    while y < 5.99:
        tall = min(rng.uniform(0.3, 0.42), 6.0 - y)
        if 6.0 - y - tall < 0.2:
            tall = 6.0 - y
        wide = 0.36 - 0.1 * kit.eased(y / 3.4)
        deep = 0.52 - 0.14 * kit.eased(y / 3.4)
        split = rng.uniform(-0.25, 0.25) * deep + (0.18 if k % 2 else -0.18)
        for z0, z1 in ((cz - deep, cz + split), (cz + split, cz + deep)):
            push = rng.uniform(0.0, 0.035)
            m.box((cx, y + tall / 2, (z0 + z1) / 2), ((wide + push) * 2, tall - 0.012, z1 - z0 + push - 0.012), STONE[rng.randrange(len(STONE))],
                  yaw=rng.uniform(-1.5, 1.5))
        y += tall
        k += 1
    m.paint = ""
    m.span((cx - 0.34, cx + 0.34), (6.0, 6.12), (cz - 0.44, cz + 0.44), "6f7478")
    m.span((cx - 0.16, cx + 0.16), (6.0, 6.2), (cz - 0.22, cz + 0.22), HALL)
    # The porch: a plank deck, log posts, a rail broken at the door.
    m.span((-2.9, 2.9), (0.0, 0.28), (z_front - 0.1, 2.2), "8a6a46")
    for k in range(10):
        z = z_front + k * 0.12
        m.span((-2.9, 2.9), (0.281, 0.285), (z, z + 0.015), "6b5034")
    posts = (-2.75, -0.35, 1.55, 2.75)
    for px in posts:
        m.cylinder((px, 0.28, 2.05), 0.12, 2.42, "8a5d32", sides=8)
    m.cylinder((-2.95, 2.7, 2.05), 0.13, 5.9, "a7743f", axis="x", sides=8)
    for a, b in ((-2.75, -0.35), (1.55, 2.75)):
        m.cylinder((a, 1.15, 2.05), 0.06, b - a, "a7743f", axis="x", sides=6)
        m.cylinder((a, 0.65, 2.05), 0.05, b - a, "8a5d32", axis="x", sides=6)
    # The pink patchwork quilt over the west rail.
    quilt = ["e07aa6", "f3ecef", "c95a8a", "3d8fa0", "f5b8d0", "e8c13a"]
    for i in range(8):
        for j in range(3):
            m.box((-2.55 + i * 0.26 + 0.13, 1.05 - j * 0.2, 2.13), (0.25, 0.19, 0.03), quilt[(i * 2 + j * 3) % len(quilt)])
    m.box((-1.5, 1.19, 2.05), (2.12, 0.05, 0.22), quilt[0])
    # Two rocking chairs on the deck (dark logs).
    for cxr in (-2.0, -0.95):
        cz2 = 1.55
        for sx in (-0.22, 0.22):
            m.beam((cxr + sx, 0.29, cz2 - 0.3), (cxr + sx, 0.36, cz2 + 0.28), 0.05, "4a3a2a")
            m.beam((cxr + sx, 0.36, cz2 - 0.2), (cxr + sx, 1.05, cz2 - 0.28), 0.05, "4a3a2a")
            m.beam((cxr + sx, 0.36, cz2 + 0.15), (cxr + sx, 0.62, cz2 + 0.15), 0.05, "4a3a2a")
        m.span((cxr - 0.25, cxr + 0.25), (0.55, 0.62), (cz2 - 0.22, cz2 + 0.22), "6b5034")
        m.slab([(cxr - 0.24, 0.65, cz2 - 0.24), (cxr + 0.24, 0.65, cz2 - 0.24), (cxr + 0.24, 1.05, cz2 - 0.3),
                (cxr - 0.24, 1.05, cz2 - 0.3)], 0.04, "6b5034")
    # The paddle-shaped sign hanging from the porch beam, and a lantern by the door.
    px, py, pz = 2.15, 2.15, 2.12
    for sx in (-0.35, 0.35):
        m.beam((px + sx, 2.6, pz), (px + sx, py + 0.24, pz), 0.02, IRON)
    m.ball((px, py, pz), 0.62, "c49a5a", squash=(1.0, 0.36, 0.06), segments=12)
    m.box((px + 0.72, py, pz), (0.42, 0.07, 0.07), "a7743f")
    m.words("River Inn", (px, py + 0.05, pz + 0.04), 0.2, "3a2a1a", 0.007, max_width=0.95)
    m.words("Rest here.", (px, py - 0.13, pz + 0.04), 0.1, "3a2a1a", 0.007, max_width=0.6)
    m.box((dx + 0.75, 1.75, z_front - 0.03), (0.16, 0.26, 0.14), IRON)
    m.box((dx + 0.75, 1.75, z_front + 0.0), (0.12, 0.18, 0.12), GLASS, slot=GLOW)

    def leaf_extra(d: Model, w: float, h: float) -> None:
        for y in (0.45, h - 0.5):
            d.span((0.05, w - 0.05), (y, y + 0.1), (0.06, 0.085), "6b4428")
        d.span((0.25, w - 0.25), (1.35, 1.85), (0.06, 0.075), GLASS, slot=GLOW)
        d.cylinder((w - 0.14, 1.0, 0.07), 0.04, 0.05, IRON, axis="south", sides=8)
    return [m.finish(), door_leaf(DOOR["inn"], door_h, "8a5d32", "7a5030", 0.25, leaf_extra)]


# ===================================================================== the Clinic
def clinic() -> list:
    """The Clinic: white clapboard with fine board lines, a sky-blue tin roof, a small cupola with a
    trout weathervane, teal shutters, a porch with steps and a ramp, a red heart sign and its
    "Medical Center" board; close up: a chalk heart and "Get well!" drawn on the ramp and a first-aid
    box hung by the door."""
    m = Model("Clinic", 1219)
    blue, teal, heart = "7fa6c4", "3d8fa0", "e2524f"
    x_wall, z_back, z_front = 2.45, -2.9, 2.0
    plinth, eave, ridge = 0.4, 3.4, 5.5
    dx, wall, dw = DOOR["clinic"]
    door_h = 2.6
    m.span((-x_wall - 0.05, x_wall + 0.05), (0.0, plinth), (z_back - 0.05, z_front), "b8b0a2")
    floor = room(m, "clinic", x_wall, z_back, z_front - 0.15, plinth, eave, CREAM)
    ward(m, floor)
    for xs in ((-x_wall, dx - dw / 2), (dx + dw / 2, x_wall)):
        m.span(xs, (plinth, eave), (z_front - 0.15, z_front), CREAM)
    m.span((dx - dw / 2, dx + dw / 2), (door_h + 0.12, eave), (z_front - 0.15, z_front), CREAM)
    m.prism((-x_wall, x_wall), eave, ridge, (z_back, z_front), CREAM)
    # Clapboard lines on the front and the east side.
    slope = (ridge - eave) / x_wall
    y = plinth + 0.2
    while y < ridge - 0.2:
        half = x_wall if y < eave else (ridge - y) / slope
        gaps = ((-half, dx - dw / 2 - 0.1), (dx + dw / 2 + 0.1, half)) if y < door_h + 0.15 else ((-half, half),)
        for xs in gaps:
            if xs[1] - xs[0] > 0.1:
                m.span(xs, (y, y + 0.025), (z_front, z_front + 0.02), "d9d3c6")
        if y < eave:
            for side in (x_wall, -x_wall):
                m.span((side - 0.015, side + 0.015), (y, y + 0.025), (z_back, z_front), "d9d3c6")
        y += 0.22
    for side in (-1, 1):
        m.span((side * x_wall - 0.08, side * x_wall + 0.08), (plinth, eave), (z_front - 0.02, z_front + 0.06), "ffffff")
    border(m, "clinic", x_wall, plinth, z_back, eave, "b7d9d0")
    m.box((0, 2.76, z_front + 0.07), (1.57, 0.14, 0.15), teal)
    # Windows with teal shutters (front, both sides).
    for wx in (-1.55, 1.55):
        flowers(m, wx, 0.99, z_front, 5)
        window(m, wx, 1.15, 2.45, z_front, 0.8, "ffffff", "ffffff", panes=3)
        for sx in (-0.62, 0.62):
            m.box((wx + sx, 1.8, z_front + 0.05), (0.32, 1.45, 0.05), teal)
            for k in range(6):
                m.box((wx + sx, 1.2 + k * 0.23, z_front + 0.08), (0.26, 0.03, 0.02), "2f7484")
    for side, face in ((x_wall, "east"), (-x_wall, "west")):
        for wz in (-1.5, 0.6):
            window(m, wz, 1.3, 2.5, side, 0.75, "ffffff", "ffffff", facing=face, panes=3)
    door_parts(m, DOOR["clinic"], door_h, "ffffff", 0.15)
    # The sky-blue tin roof, its seams, and the cupola with the trout weathervane.
    sky = (blue, "8ebad3", "85afcc", "95bfd9")
    gable_tin(m, z_back - 0.3, z_front + 0.3, x_wall + 0.29, eave - 0.2, ridge + 0.065, sky, "557fa1", 10)
    cy = ridge - 0.3
    m.span((-0.42, 0.42), (cy, cy + 0.95), (-0.85, -0.01), CREAM)
    for k in range(4):
        m.span((-0.3, 0.3), (cy + 0.25 + k * 0.15, cy + 0.3 + k * 0.15), (-0.01, 0.02), "8a9aa8")
    pyramid_top = cy + 1.65
    for a, b in (((-0.55, -1.0), (0.55, -1.0)), ((0.55, -1.0), (0.55, 0.15)), ((0.55, 0.15), (-0.55, 0.15)), ((-0.55, 0.15), (-0.55, -1.0))):
        m.quad([(a[0], cy + 0.95, a[1]), (b[0], cy + 0.95, b[1]), (0.0, pyramid_top, -0.42)], blue)
    m.cylinder((0.0, pyramid_top - 0.05, -0.42), 0.025, 0.85, GOLD, sides=6)
    vy = pyramid_top + 0.55
    for d, (ax, az) in {"N": (0.0, -0.3), "S": (0.0, 0.3), "E": (0.3, 0.0), "W": (-0.3, 0.0)}.items():
        m.beam((0.0, vy - 0.25, -0.42), (ax, vy - 0.25, -0.42 + az), 0.02, IRON)
    m.ball((0.0, vy, -0.42), 0.42, GOLD, squash=(1.0, 0.32, 0.06), segments=10)
    m.quad([(-0.38, vy, -0.42), (-0.62, vy + 0.16, -0.42), (-0.62, vy - 0.16, -0.42)], GOLD)
    m.ball((0.24, vy + 0.03, -0.39), 0.03, IRON, segments=6)
    # The heart sign on the gable and the "Medical Center" board over the porch.
    m.cylinder((0.0, 4.98, z_front + 0.02), 0.32, 0.05, "ffffff", axis="south", sides=16)
    for sx in (-0.1, 0.1):
        m.ball((sx, 5.03, z_front + 0.08), 0.12, heart, squash=(1.0, 1.0, 0.35), segments=8)
    m.box((0.0, 4.93, z_front + 0.08), (0.2, 0.2, 0.06), heart, yaw=0.0, roll=45.0)
    # The porch: a deck before the door, steps west, a ramp east, white posts and a blue roof.
    m.span((-1.35, 1.35), (0.0, plinth), (z_front, 2.97), "c9c2b4")
    for k, (xa, ya) in enumerate(((-1.95, 0.27), (-2.5, 0.135))):
        m.span((xa, xa + 0.6), (0.0, ya), (z_front, 2.97), "b8b0a2")
    ramp_x0, ramp_x1 = 1.35, 2.68
    m.slab([(ramp_x0, plinth, z_front + 0.05), (ramp_x1, 0.02, z_front + 0.05), (ramp_x1, 0.02, 2.95), (ramp_x0, plinth, 2.95)], 0.04, "c9c2b4")
    m.span((ramp_x0, ramp_x1), (0.0, 0.03), (z_front + 0.05, 2.95), "a8a090")
    m.beam((ramp_x0, plinth + 0.85, 2.92), (ramp_x1, 0.85, 2.92), 0.05, "ffffff")
    for rx in (ramp_x0 + 0.05, ramp_x1 - 0.05):
        m.span((rx - 0.03, rx + 0.03), (0.0, plinth + 0.85), (2.89, 2.95), "ffffff")
    # Chalk on the ramp: a heart and "Get well!".
    rk = (plinth - 0.02) / (ramp_x1 - ramp_x0)
    for k in range(10):
        t = k / 10 * math.tau
        hx = 0.16 * math.sin(t) ** 3
        hz = -(0.13 * math.cos(t) - 0.05 * math.cos(2 * t) - 0.02 * math.cos(3 * t))
        x = 2.25 + hx
        m.box((x, plinth - (x - ramp_x0) * rk + 0.045, 2.2 + hz), (0.05, 0.006, 0.05), "ffffff", roll=-math.degrees(math.atan(rk)))
    m.words("Get well!", (1.95, plinth - (1.95 - ramp_x0) * rk + 0.04, 2.65), 0.17, "ffffff", 0.006, flat=True,
            max_width=1.05)
    for px in (-1.25, 1.25):
        m.span((px - 0.06, px + 0.06), (plinth, 3.0), (2.8, 2.92), "ffffff")
    tin_slope(m, -1.55, 1.55, (3.06, 3.0), (z_front, 3.25), sky, "6696b3", CREAM_TRIM, 6, across=True)
    m.box((0.0, 3.85, z_front + 0.05), (2.3, 0.5, 0.06), "ffffff", bevel=0.015)
    m.box((0.0, 3.85, z_front + 0.02), (2.42, 0.62, 0.04), "2e5e8e")
    m.words("Medical Center", (0.0, 3.85, z_front + 0.08), 0.26, "2e5e8e", 0.025, max_width=2.1)
    # The first-aid box by the door (white, a red heart on it).
    m.box((-1.0, 1.45, z_front + 0.07), (0.34, 0.28, 0.12), "ffffff", bevel=0.01)
    for sx in (-0.03, 0.03):
        m.ball((-1.0 + sx, 1.47, z_front + 0.135), 0.04, heart, squash=(1.0, 1.0, 0.3), segments=8)
    m.box((-1.0, 1.43, z_front + 0.135), (0.07, 0.07, 0.02), heart, roll=45.0)

    def leaf_extra(d: Model, w: float, h: float) -> None:
        d.span((0.2, w - 0.2), (1.4, 2.25), (0.06, 0.075), GLASS, slot=GLOW)
        for y in (0.4, 1.0):
            d.span((0.15, w - 0.15), (y, y + 0.4), (0.06, 0.08), "2f7484")
        d.cylinder((w - 0.14, 1.05, 0.07), 0.04, 0.05, GOLD, axis="south", sides=8)
    return [m.finish(), door_leaf(DOOR["clinic"], door_h, teal, "368196", 0.15, leaf_extra)]


kit.run({"gym": gym, "shop": shop, "inn": inn, "clinic": clinic}, "buildings")
