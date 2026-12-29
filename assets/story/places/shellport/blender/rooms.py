"""The furnished rooms inside Shellport's four enterable buildings, seen when a building is cut away over the tamer
(the rooms one enters stay the shared ones). build_houses.py puts them in its houses.

They are built with shell_kit's shapes and drawn from the shared painted sheet (scripts/story/blender/house_paint.py).
"""

import math

import shell_kit as kit
from shell_kit import Model
from house_kit import House

GOLD = "d9b45a"
CREAM = "f2ede2"
DARK_TIMBER = "6e5a46"
OAK = "af7244"
HONEY = "da9d5c"
PINE = "835239"
AQUA = "399d9c"
CORAL = "dd624e"
LINEN = "fff6df"
## shell_kit's bands, as the shared sheet calls them.
BAND = {"plain": "plaster", "board": "grain", "grain": "grain", "bark": "grain", "leaf": "plaster", "stone": "plaster", "block": "plaster", "shingle": "grain"}


class Room(Model):
    """A shell_kit Model whose parts go into `house`, indoors."""

    def __init__(self, house: House, seed: int) -> None:
        super().__init__("Room", seed)
        self.house = house

    def add(self, bm, hex_code: str, slot: int = 0, smooth: bool | None = False, form: str = "thin", **_shading) -> None:
        sides = sorted((max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3)), reverse=True)
        band = BAND[self.paint or kit.band_for(hex_code, form, sides)]
        self.house.indoors = True
        self.house.add(bm, hex_code, band, soft=5.0 if smooth is False else 60.0)
        self.house.indoors = False


def inlay(m: Model, x: float, y: float, z: float, w: float, d: float, colour: str, diamond=False) -> None:
    """A single upward face on a solid backing, for floors, textiles and painted details."""
    a, b = w / 2, d / 2
    corners = [(0, b), (a, 0), (0, -b), (-a, 0)] if diamond else [(-a, b), (a, b), (a, -b), (-a, -b)]
    m.quad([(x + u, y, z + v) for u, v in corners], colour, two_sided=False)


def room(m: Model, door: tuple, hall: float, half: float, back: float, front: float, base: float, top: float, wall: str, stone: bool = False) -> float:
    """The room's four walls, seen from inside, and its floor round the dark hall (`hall` deep) behind the `door`
    [x, wall z, width]. Returns the walking height."""
    x, z, width = door
    stop = z - hall - 0.03
    left, right = x - width / 2 - 0.03, x + width / 2 + 0.03
    m.paint = "plain"
    m.quad([(-half, base, back), (half, base, back), (half, top, back), (-half, top, back)], wall, two_sided=False)
    for s in (-1, 1):
        ends = (front, back) if s < 0 else (back, front)
        m.quad([(s * half, base, ends[0]), (s * half, base, ends[1]), (s * half, top, ends[1]), (s * half, top, ends[0])], wall, two_sided=False)
    for a, b in ((-half, left), (right, half)):
        m.quad([(b, base, front), (a, base, front), (a, top, front), (b, top, front)], wall, two_sided=False)
    for a, b, near in ((-half, half, stop), (-half, left, front), (right, half, front)):
        far = back if near == stop else stop
        inlay(m, (a + b) / 2, base, (far + near) / 2, b - a, near - far, PINE)
    m.paint = ""
    m.box((0, 2.08, back + 0.05), (half * 2, 0.12, 0.1), PINE)
    # Stagger the joints and stop short of the dark hall, even on split courses.
    y = base + 0.012
    m.paint = "block" if stone else "board"
    colours = ("c6b29a", "b2aba0", "b9a58d", "b8b4aa") if stone else ("d6a36e", "dfa973", "ca915e", "d69b69")
    for start, end in ((back, stop), (stop, front)):
        runs = [(-half, half)] if end == stop else [(-half, left), (right, half)]
        rows = max(1, round((end - start) / (0.74 if stone else 0.32)))
        depth = (end - start) / rows
        for r in range(rows):
            for a, b in runs:
                while a < b - 0.03:
                    length = m.rng.uniform(0.8, 1.3) if stone else m.rng.uniform(1.65, 2.9)
                    if a + length > b - 0.45:
                        length = b - a
                    inlay(m, a + length / 2, y, start + depth * (r + 0.5), length - 0.018, depth - 0.014, m.rng.choice(colours))
                    a += length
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
