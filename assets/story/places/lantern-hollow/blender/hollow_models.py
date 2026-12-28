"""Builds Lantern Hollow's own models in headless Blender as assets/story/places/lantern-hollow/<name>.glb.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P assets/story/places/lantern-hollow/blender/hollow_models.py -- \
      --out assets/story/places/lantern-hollow --blend-dir <scratch folder> [--only lantern-tree,moon-cap]

Then blender/imports.sh gives each its .import (the town pieces' import: vertex colours, "Glow", "Glass").
Shapes and colours are our own. Origins are at the middle on the ground. Everything here grows: soft round
shapes, dark blue-green leaves, warm lantern light, cool mushroom light. Each model has its triangle budget.
- lantern-flower: a lamp-tall bent stem; its "Bulb" (a node of its own, the origin at the stem's end) hangs
  closed and dark until the tamer comes (scripts/story/hollow_lanterns.gd lights it).
- lantern-tree: the old tree in the north, lanterns in its branches, a hollow between its roots.
"""

import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../../scripts/story/blender"))
from hearth_kit import GLOW, Model as BaseModel, args, at, export, tris  # noqa: E402

BARK = ["4a3b46", "56465a", "3c3040"]
BARK_LIGHT = "6d5a70"
LEAF_DEEP = "103449"
LEAF = ["1d717a", "278270", "24597d"]
LEAF_LIGHT = "53ad8e"
STEM = "439776"
AMBER = "ffb347"
AMBER_DEEP = "ff9430"
CYAN = "4fe3ff"
PINK = "ff7ad1"
VIOLET = "a77bff"
STONE = ["7b8098", "8b90a8", "6b7088"]
MOSS = ["206456", "6da355"]


class Model(BaseModel):
    """Brush a cool shadow and a warm top onto each separate mass before joining it."""

    # Original outlines in metres, for the place rows and the camera fade.
    # Each pair is the extent west/east or north/south from the pivot.
    OUTLINES = {
        "Bush": ((1.15647, 1.28861), (1.24751, .94063)),
        "NightTree": ((1.95639, 2.33490), (2.07070, 1.80009)),
        "Thicket": ((2.14952, 2.58474), (1.44013, 1.38904)),
        "LanternTree": ((4.45449, 5.02567), (4.11152, 3.41823)),
        "MoonCap": ((1.11346, 1.50443), (.73431, .99326)),
        "RoseCap": ((.84483, .61371), (.39294, .69440)),
        "Fireflies": ((3.53833, 3.51417), (3.48248, 3.30213)),
    }

    def finish(self):
        ob = super().finish()
        verts = ob.data.vertices
        for axis, (low, high) in enumerate(self.OUTLINES.get(self.name, ())):
            if axis == 1:
                low, high = high, low  # Blender y points north
            lower = -low / min(v.co[axis] for v in verts)
            upper = high / max(v.co[axis] for v in verts)
            for v in verts:
                v.co[axis] *= lower if v.co[axis] < 0 else upper
        return ob

    def add(self, bm, hex_code, slot=0, smooth=False):
        super().add(bm, hex_code, slot, smooth)
        mesh = self.parts[-1].data
        paint = mesh.color_attributes["Color"].data
        heights = [v.co.z for v in mesh.vertices]
        lo, hi = min(heights), max(heights)
        leaves = hex_code in LEAF + MOSS + [LEAF_LIGHT, LEAF_DEEP, STEM]
        for loop in mesh.loops:
            x, y, z = mesh.vertices[loop.vertex_index].co
            height = (z-lo) / max(.005, hi-lo)
            wash = .065 * math.sin(7*x + 4*y + 2*z) + .04 * math.sin(13*y - 9*x)
            value = (.68 + .46*height if leaves else .70 + .46*height) + wash
            if hex_code in BARK or hex_code == STEM:
                # One wash from root to tip, continuous across the joints.
                value = .87 + .22 * min(1, z / 3) + wash
            if hex_code in MOSS:
                value = .68 + .39 * height + wash
            if slot == GLOW:
                value = .83 + .25 * height
            r, g, b, _ = paint[loop.index].color
            paint[loop.index].color = (r*value, g*value, b*(.22+.8*value), 1)


def leafy(m: Model, middle: tuple, size: float, rng: random.Random, count: int = 9, flat: float = 0.7, tufts: float = 2.0) -> None:
    """A soft crown: a dark heart with lumps round it, lighter where the sky falls on them, and a rough edge of leaves."""
    m.ball(middle, size * 0.86, LEAF_DEEP, (1.0, flat, 1.0), 8, lumpy=0.08)
    for k in range(count):
        a = 2.4 * k + rng.uniform(-0.3, 0.3)
        high = (k + 0.5) / count
        out = size * 0.62 * math.sqrt(max(1.0 - high * high, 0.05))
        spot = (middle[0] + math.cos(a) * out, middle[1] + size * flat * (high * 0.95 - 0.12), middle[2] + math.sin(a) * out)
        tone = LEAF_LIGHT if high > 0.72 else LEAF[k % 3]
        m.ball(spot, size * rng.uniform(0.38, 0.5), tone, (1.0, 0.72, 1.0), 7, lumpy=0.13)
    for k in range(int(count * tufts)):
        a = 2.4 * k + rng.uniform(-0.4, 0.4)
        high = rng.uniform(-0.1, 0.85)
        out = size * math.sqrt(max(1.0 - high * high, 0.1)) * 0.70
        spot = (middle[0] + math.cos(a) * out, middle[1] + size * flat * high * .84, middle[2] + math.sin(a) * out)
        m.leaf_fan(spot, 3, size * 0.425, size * 0.20, LEAF_LIGHT if high > 0.45 else LEAF[k % 3], droop=0.7, seed=k, rise=0.68)


def lantern(m: Model, hang: tuple, drop: float, size: float, colour: str = AMBER) -> None:
    """A paper-lantern fruit on its stalk."""
    x, y, z = hang
    m.rod((x, y, z), (x, y - drop, z), 0.02, BARK[2], 4)
    m.ball((x, y - drop - size * 0.9, z), size, colour, (1.0, 1.15, 1.0), 10, slot=GLOW)
    m.cylinder((x, y - drop - size * 0.05, z), size * 0.62, size * 0.28, BARK[0], top=size * 0.16, sides=8)
    # Dark lower calyx and a honey-coloured pendant seed.
    m.cylinder((x, y-drop-size*2.03, z), size*.38, size*.27, "793831", top=size*.64, sides=8)
    m.ball((x, y-drop-size*2.13, z), size*.21, "ffe28a", (1,1.7,1), 6, slot=GLOW)
    for k in range(5):
        a = 2 * math.pi * k / 5
        m.rod((x + math.cos(a) * size * 0.45, y - drop - size * 0.02, z + math.sin(a) * size * 0.45),
              (x + math.cos(a) * size * 1.02, y - drop - size * 0.85, z + math.sin(a) * size * 1.02), .021, "a45524", 3)
        m.rod((x + math.cos(a)*size*1.02, y-drop-size*.85, z + math.sin(a)*size*1.02),
              (x + math.cos(a)*size*.52, y-drop-size*1.84, z + math.sin(a)*size*.52), .021, "a45524", 3)


def lantern_tree() -> list:
    m = Model("LanternTree", seed=2)
    rng = random.Random(2)
    # The trunk: three thick strands wound round each other, and roots that spread wide.
    for s in range(3):
        last = None
        for k in range(10):
            t = k / 9.0
            a = 2.1 * s + t * 2.6
            r = 0.62 * (1.0 - t * 0.45)
            p = (math.cos(a) * r, t * 4.7, math.sin(a) * r)
            if last is not None:
                m.rod(last, p, 0.72 - 0.34 * t, BARK[s], 7)
            m.ball(p, 0.73 - 0.34 * t, BARK[s], (1.0, 1.0, 1.0), 7)
            last = p
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.15, 0.15)
        if abs(math.sin(a) - 1.0) < 0.12:
            continue          # the hollow between the roots, facing south
        far = rng.uniform(2.3, 3.3)
        last = (math.cos(a) * 0.8, 0.9, math.sin(a) * 0.8)
        for j in range(1, 5):
            t = j / 4.0
            p = (math.cos(a + 0.25 * t) * (0.8 + (far - 0.8) * t), 0.9 * (1.0 - t) ** 1.6 - 0.05, math.sin(a + 0.25 * t) * (0.8 + (far - 0.8) * t))
            m.rod(last, p, 0.36 * (1.0 - t * 0.62), BARK[k % 3], 6)
            m.ball(p, 0.35 * (1.0 - t * 0.6), BARK_LIGHT if k % 3 == 0 else BARK[k % 3], (1.0, 0.8, 1.0), 7)
            last = p
    for side in (-1, 1):
        m.leaf_fan((side*.68, .18, 1.05), 6, .73, .22, LEAF_LIGHT, seed=8+side, rise=1.1)
    m.ball((0.0, 0.75, 1.02), 0.62, "150f1a", (0.8, 1.15, 0.45), 12)
    # Branches out to the crowns, the crowns, and lanterns under their rims.
    crowns = [((0.0, 6.6, -0.6), 2.5), ((-2.7, 5.4, 0.3), 1.8), ((2.8, 5.5, 0.1), 1.85), ((-1.3, 5.6, 1.9), 1.35), ((1.6, 5.7, 1.8), 1.3),
              ((-1.7, 6.1, -2.3), 1.6), ((2.0, 6.2, -2.2), 1.6)]
    for middle, size in crowns:
        m.rod((middle[0] * 0.1, 4.2, middle[2] * 0.1), (middle[0] * 0.85, middle[1] - size * 0.25, middle[2] * 0.85), 0.2, BARK[1], 7)
        leafy(m, middle, size, rng, 7, 0.62, 1.4)
    spots = [(-3.5, 1.4), (-2.3, 2.3), (-0.9, 3.0), (0.6, 3.1), (2.2, 2.5), (3.6, 1.3), (-4.1, 0.0), (4.3, -0.1)]
    for k, (x, z) in enumerate(spots):
        anchor = min(crowns, key=lambda c: (c[0][0]-x)**2 + (c[0][2]-z)**2)[0]
        m.rod(anchor, (x, 4.9 - .12*(k%3), z), .085, BARK[0], 5)
        lantern(m, (x, 4.9 - 0.12 * (k % 3), z), 0.5 + 0.35 * (k % 3), 0.27 + 0.05 * (k % 2), AMBER if k % 3 else AMBER_DEEP)
    return [m.finish()]


def lantern_flower() -> list:
    m = Model("Stem", seed=4)
    rng = random.Random(4)
    # A bent stem up and over (towards the camera), three broad leaves at its foot.
    last = (0.0, 0.0, 0.0)
    curve = []
    for k in range(1, 12):
        t = k / 11.0
        a = math.pi * max(t - 0.45, 0.0) / 0.55
        p = (0.0, 2.3 * min(t / 0.62, 1.0) ** 0.9 + 0.38 * math.sin(a) - 0.12 * max(t - 0.8, 0.0) * 5.0, 0.42 * (1.0 - math.cos(a)))
        curve.append(p)
        m.rod(last, p, 0.095 - 0.045 * t, STEM, 5)
        m.ball(p, 0.096 - 0.045 * t, STEM, (1.0, 1.0, 1.0), 5)
        last = p
    m.leaf_fan((0.0, 0.05, 0.0), 6, 0.95, 0.42, LEAF_LIGHT, droop=0.55, seed=3, rise=0.62)
    m.leaf_fan((0.0, 0.03, 0.0), 5, 0.6, 0.3, LEAF[1], droop=0.3, seed=9, rise=0.9)
    m.ball((0.0, 0.0, 0.0), 0.26, MOSS[0], (1.2, 0.5, 1.2), 9, lumpy=0.15)
    for k, side in enumerate((-1, 1)):
        y = .58 + .42 * k
        m.quad_slab([(0, y, 0), (.32*side, y+.08, .22), (.68*side, y+.42, .17), (.31*side, y+.36, -.04)], .024, LEAF_LIGHT)
        m.rod((0, y+.02, 0), (.65*side, y+.42, .17), .018, "aed474", 4)
    end = curve[-1]
    m.cylinder((end[0], end[1] - 0.1, end[2]), 0.2, 0.16, STEM, top=0.06, sides=8)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.quad_slab([(end[0], end[1] - 0.02, end[2]),
                     (end[0] + math.cos(a - 0.4) * 0.26, end[1] - 0.16, end[2] + math.sin(a - 0.4) * 0.26),
                     (end[0] + math.cos(a) * 0.46, end[1] - 0.2, end[2] + math.sin(a) * 0.46),
                     (end[0] + math.cos(a + 0.4) * 0.26, end[1] - 0.16, end[2] + math.sin(a + 0.4) * 0.26)], 0.02, LEAF_LIGHT)
    stem = m.finish()
    b = Model("Bulb", seed=5)
    b.ball((0.0, -0.46, 0.0), 0.4, AMBER, (1.0, 1.12, 1.0), 10, slot=GLOW)
    for k in range(6):
        a = 2 * math.pi * k / 6
        # Fine golden seams lie between the lobes, inside the bulb's closed silhouette.
        seam = a + math.pi / 6
        b.rod((math.cos(seam)*.35, -.29, math.sin(seam)*.35),
              (math.cos(seam)*.36, -.57, math.sin(seam)*.36), .014, "ffe7a3", 4, slot=GLOW)
        b.ball((math.cos(a) * 0.22, -0.52, math.sin(a) * 0.22), 0.27, "ffc56a" if k % 2 else "ffa83a", (0.85, 1.35, 0.85), 7, slot=GLOW)
    b.cylinder((0.0, -1.0, 0.0), 0.05, 0.14, "fff0c0", top=0.09, sides=8, slot=GLOW)
    bulb = b.finish()
    bulb.data.materials[0].name = "Lantern"   # lit by hollow_lanterns.gd, not with the lamps (DayCycle)
    bulb.location = at(*end)
    return [stem, bulb]


def cap(m: Model, x: float, z: float, tall: float, wide: float, colour: str, dots: str, lean: float, rng: random.Random) -> None:
    """One mushroom: a pale leaning stalk, a round dark cap with a bright rim and glowing dots."""
    top = (x + lean, tall, z + lean * 0.4)
    m.rod((x, -0.05, z), top, wide * 0.17, "c3add6", 7)
    m.cylinder((x+lean*.72, tall*.72, z+lean*.288), wide*.33, wide*.15, "eccbec", top=wide*.16, sides=9)
    m.ball((x, 0.0, z), wide * 0.24, "aaa5c4", (1.0, 0.7, 1.0), 8)
    m.dome((top[0], top[1] - wide * 0.12, top[2]), wide, colour, 4, 13, squash=0.62)
    m.cylinder((top[0], top[1] - wide * 0.2, top[2]), wide * 0.885, wide * 0.092, dots, top=wide * 1.0, sides=13, slot=GLOW)
    for k in range(7):
        a = 2.4 * k + rng.uniform(-0.2, 0.2)
        up = 0.25 + 0.62 * (k / 6.0)
        r = wide * math.cos(math.asin(up))
        spot = (top[0] + math.cos(a) * r, top[1] - wide * 0.12 + wide * 0.62 * up, top[2] + math.sin(a) * r)
        # Lay the spots into the curved cap instead of balancing bumps on its surface.
        size = wide * (.122 if k % 3 == 0 else .085)
        m.ball(spot, size, dots, (1, .41, 1), 6, slot=GLOW)
        slope = .62 * r / (wide * up)
        for v in m.parts[-1].data.vertices:
            d = v.co - at(*spot)
            length = 1 / math.hypot(1, slope)
            radial = d.x * math.cos(a) - d.y * math.sin(a)
            # Rotate into the tangent plane and sink the centre into the cap.
            dh = d.z - .018*wide
            shift = (length - 1)*radial + slope*length*dh
            v.co.x += shift * math.cos(a)
            v.co.y -= shift * math.sin(a)
            v.co.z += length * (dh - slope*radial) - d.z


def moon_cap() -> list:
    m = Model("MoonCap", seed=1)
    rng = random.Random(1)
    cap(m, 0.0, 0.0, 1.45, 0.78, "3036a0", CYAN, 0.1, rng)
    cap(m, 0.85, 0.42, 0.85, 0.5, "45429a", CYAN, 0.12, rng)
    cap(m, -0.66, 0.55, 0.6, 0.38, "3a5aa6", CYAN, -0.08, rng)
    for k in range(4):
        m.ball((rng.uniform(-0.8, 1.0), 0.0, rng.uniform(-0.3, 0.8)), rng.uniform(0.2, 0.34), MOSS[k % 2], (1.3, 0.4, 1.2), 8, lumpy=0.15)
    return [m.finish()]


def rose_cap() -> list:
    m = Model("RoseCap", seed=8)
    rng = random.Random(8)
    cap(m, 0.0, 0.0, 0.62, 0.42, "a72a73", PINK, 0.06, rng)
    cap(m, -0.5, 0.2, 0.42, 0.3, "7a3f9a", PINK, -0.05, rng)
    cap(m, 0.34, 0.46, 0.3, 0.22, "ca5089", PINK, 0.04, rng)
    return [m.finish()]


def night_tree() -> list:
    """The edge wood's tree: a stout trunk under wide dark crowns."""
    m = Model("NightTree", seed=6)
    rng = random.Random(6)
    last = (0.0, -0.1, 0.0)
    for k in range(1, 5):
        p = (0.12 * math.sin(k * 1.3), k * 0.85, 0.1 * math.cos(k * 1.7))
        m.rod(last, p, 0.4 - 0.05 * k, BARK[0], 8)
        last = p
    for k in range(5):
        a = 2 * math.pi * k / 5
        m.rod((0.0, 0.35, 0.0), (math.cos(a) * 0.85, -0.05, math.sin(a) * 0.85), 0.14, BARK[1], 6)
    m.leaf_fan((0, .11, 0), 8, .73, .21, LEAF[1], seed=4, rise=1.24)
    leafy(m, (0.0, 4.5, 0.0), 1.9, rng, 7, 0.72, 0.8)
    leafy(m, (-1.0, 3.6, 0.5), 1.15, rng, 4, 0.66, 0.5)
    leafy(m, (1.0, 3.7, -0.4), 1.2, rng, 4, 0.66, 0.5)
    return [m.finish()]


def thicket() -> list:
    """The edge's undergrowth, 3.4 m along x: bushes of uneven size and depth, ferns before and between them."""
    m = Model("Thicket", seed=12)
    rng = random.Random(12)
    for x, z, size, flat in ((-1.3, 0.1, 0.85, 0.95), (-0.35, -0.45, 1.1, 1.05), (0.65, 0.3, 0.7, 0.8), (1.45, -0.2, 0.95, 1.0)):
        leafy(m, (x, size * 0.4, z), size, rng, 3, flat, 0.7)
    for k, (x, z) in enumerate(((-0.75, 0.75), (0.2, 0.7), (1.25, 0.8), (-1.6, -0.7), (0.5, -0.9))):
        m.leaf_fan((x, 0.05, z), 6, 0.7 - 0.05 * k, 0.17, LEAF_LIGHT if k % 3 else MOSS[1], droop=0.55, seed=k, rise=0.85)
    return [m.finish()]


def bush() -> list:
    """One bush that steps out of the thicket, so the wood's edge is no straight line."""
    m = Model("Bush", seed=13)
    rng = random.Random(13)
    leafy(m, (0.0, 0.34, 0.0), 0.8, rng, 6, 0.8, 1.2)
    leafy(m, (0.75, 0.2, 0.25), 0.45, rng, 4, 0.75, 1.0)
    for k in range(3):
        a = 2.1 * k + 0.6
        m.leaf_fan((math.cos(a) * 0.8, 0.04, math.sin(a) * 0.8), 5, 0.5, 0.15, LEAF_LIGHT, droop=0.55, seed=k, rise=0.8)
    return [m.finish()]


def step_stone(shines: bool = False) -> list:
    """A flat stone with a star let into it; on some the star still shines."""
    m = Model("StepStone", seed=9)
    m.cylinder((0.0, -0.1, 0.0), 0.52, 0.15, STONE[1], top=0.46, sides=9)
    m.cylinder((0, .032, 0), .43, .023, "dfaf54" if shines else "818aab", sides=10)
    m.cylinder((0.0, 0.03, 0.0), 0.375, 0.03, "29335f" if shines else "48577d", sides=10)
    for k in range(5):
        a0 = 2 * math.pi * k / 5
        tip = (math.sin(a0) * 0.27, math.cos(a0) * 0.27)
        left = (math.sin(a0 - math.pi / 5) * 0.11, math.cos(a0 - math.pi / 5) * 0.11)
        right = (math.sin(a0 + math.pi / 5) * 0.11, math.cos(a0 + math.pi / 5) * 0.11)
        m.quad_slab([(0.0, 0.058, 0.0), (left[0], 0.058, -left[1]), (tip[0], 0.058, -tip[1]), (right[0], 0.058, -right[1])], 0.01, "2abfef" if shines else "a9cbd6", GLOW if shines else 0)
    for k in range(4):
        a = 1.7 * k + 0.4
        m.ball((math.cos(a) * 0.5, 0.0, math.sin(a) * 0.5), 0.15, MOSS[k % 2], (1.3, 0.45, 1.3), 7, lumpy=0.15)
    return [m.finish()]


def water_lantern() -> list:
    """Lily pads with a small floating light."""
    m = Model("WaterLantern", seed=10)
    for x, z, r in ((0.0, 0.0, 0.42), (0.62, 0.2, 0.3), (0.2, -0.56, 0.26)):
        m.cylinder((x, .03, z), r, .03, "238463", top=r*.96, sides=14)
        for a in (.5, 2.6, 4.7):
            m.quad_slab([(x, .061, z), (x+r*.26*math.cos(a-.29), .061, z+r*.26*math.sin(a-.29)),
                         (x+r*.86*math.cos(a), .061, z+r*.86*math.sin(a)),
                         (x+r*.26*math.cos(a+.29), .061, z+r*.26*math.sin(a+.29))], .003, "74b867")
    for ring, (count, out, tall, colour) in enumerate(((8, 0.31, 0.14, "ef579f"), (6, 0.19, 0.2, "ffbcd5"))):
        for k in range(count):
            a = 2 * math.pi * k / count + ring * 0.3
            m.quad_slab([(0.0, 0.07, 0.0), (math.cos(a - 0.3) * out * 0.7, 0.07 + tall * 0.6, math.sin(a - 0.3) * out * 0.7),
                         (math.cos(a) * out, 0.07 + tall, math.sin(a) * out), (math.cos(a + 0.3) * out * 0.7, 0.07 + tall * 0.6, math.sin(a + 0.3) * out * 0.7)], 0.015, colour)
    m.ball((0.0, 0.17, 0.0), 0.1, "ffd98a", detail=8, slot=GLOW)
    return [m.finish()]


def fireflies() -> list:
    m = Model("Fireflies", seed=13)
    rng = random.Random(13)
    for k in range(26):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0.8, 4.4)
        x, y, z = math.cos(a)*r, rng.uniform(.7, 2.5), math.sin(a)*r
        size = rng.uniform(.028, .05)
        y = min(2.51743 - size*(1.88 if k % 3 == 0 else 1.38), max(.6554 + size*1.38, y))
        m.ball((x,y,z), size, "ffd04a" if k % 4 else "7effc5", (1, 1.38, 1), detail=4, slot=GLOW, smooth=False)
        if k % 3 == 0:
            for side in (-1, 1):
                m.plate([(x,y), (x+side*size*.48,y+size*1.65), (x+side*size*1.77,y+size*1.88)], z-.008, z+.008, "b5edff", GLOW)
    return [m.finish()]


def moon_flowers() -> list:
    """A low drift of small night flowers, for the grass."""
    m = Model("MoonFlowers", seed=14)
    rng = random.Random(14)
    for k in range(8):
        a, r = 2.4 * k, 0.16 + 0.11 * k
        x, z = math.cos(a) * r, math.sin(a) * r
        tall = rng.uniform(0.2, 0.38)
        m.rod((x, 0.0, z), (x, tall, z), 0.012, STEM, 3)
        m.leaf_fan((x, tall*.32, z), 2, .135, .063, LEAF_LIGHT, seed=k, rise=1.0)
        for j in range(5):
            b = 2 * math.pi * j / 5
            m.quad_slab([(x, tall, z), (x + math.cos(b - 0.5) * 0.06, tall + 0.02, z + math.sin(b - 0.5) * 0.06), (x + math.cos(b) * 0.11, tall + 0.01, z + math.sin(b) * 0.11),
                         (x + math.cos(b + 0.5) * 0.06, tall + 0.02, z + math.sin(b + 0.5) * 0.06)], 0.008, ["b99cff", "91eaff", "ff9dc8"][k % 3])
        m.ball((x, tall + 0.02, z), 0.038, "ffb22e", detail=5, slot=GLOW)
    for k in range(5):
        m.leaf_fan((rng.uniform(-0.8, 0.8), 0.0, rng.uniform(-0.8, 0.8)), 5, 0.26, 0.06, STEM, droop=0.4, seed=k + 20, rise=1.1)
    return [m.finish()]


def old_stone() -> list:
    """A standing stone from the gate's builders, a crest's star cut in its face."""
    m = Model("OldStone", seed=15)

    def body() -> None:
        m.box((0.0, 0.85, 0.0), (0.8, 1.9, 0.5), STONE[1], 0.12)
        m.box((0.0, 1.78, 0.0), (0.92, 0.22, 0.6), STONE[2], 0.06)
        m.box((0, .33, 0), (.87, .17, .56), "424866")
        m.box((0, 1.62, 0), (.83, .065, .52), "c9964b")
        m.disc((0, 1.15, .24), .335, .02, "d0903c", 12)
        m.disc((0, 1.15, .255), .298, .013, "27355e", 12)
        m.plate([(0, .48), (.072, .66), (0, .79), (-.072, .66)], .246, .267, "38567a")
        for k in range(5):
            a = 2 * math.pi * k / 5
            r1, r2 = 0.26, 0.11
            pts = [(0.0, 1.15), (math.sin(a - math.pi / 5) * r2, 1.15 + math.cos(a - math.pi / 5) * r2), (math.sin(a) * r1, 1.15 + math.cos(a) * r1),
                   (math.sin(a + math.pi / 5) * r2, 1.15 + math.cos(a + math.pi / 5) * r2)]
            m.plate(pts, 0.2, 0.275, CYAN, GLOW)
    m.tilted(5.0, (0, 0, 0), body, "z")
    for k in range(6):
        a = 1.1 * k
        m.ball((math.cos(a) * 0.46, 0.0, math.sin(a) * 0.34), 0.24, MOSS[k % 2], (1.2, 0.6, 1.1), 8, lumpy=0.18)
    m.ball((0.1, 1.9, 0.0), 0.26, MOSS[1], (1.5, 0.35, 1.1), 8, lumpy=0.18)
    return [m.finish()]


MODELS = {"lantern-tree": (lantern_tree, 16000), "lantern-flower": (lantern_flower, 2600), "moon-cap": (moon_cap, 1700), "rose-cap": (rose_cap, 1500),
          "night-tree": (night_tree, 3200), "thicket": (thicket, 2600), "bush": (bush, 1400), "step-stone": (step_stone, 400), "star-stone": (lambda: step_stone(True), 400), "water-lantern": (water_lantern, 500),
          "fireflies": (fireflies, 700), "moon-flowers": (moon_flowers, 1600), "old-stone": (old_stone, 800)}


def main() -> None:
    a = args()
    wanted = [n for n in a.only.split(",") if n] or list(MODELS)
    for name in wanted:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build, budget = MODELS[name]
        obs = build()
        total = sum(tris(ob) for ob in obs)
        if total > budget:
            raise SystemExit("%s: %d triangles, over its %d" % (name, total, budget))
        export(obs, os.path.join(a.out, name + ".glb"), os.path.join(a.blend_dir, name + ".blend"))


main()
