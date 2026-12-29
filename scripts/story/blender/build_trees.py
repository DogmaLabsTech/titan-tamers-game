"""Builds the trees and bushes of Cinder Hollow, Galecrest and Starfall Summit from leaf cards (plant_kit.py) with the towns'
tree picture (tree_sheet.py), one GLB each, into the places' own folders. Shellport's are build_plants.py's.

Run from the repo root in headless Blender (never a live window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_trees.py -- [--only maple,fir-full]

Each plant is one mesh with one material ("Plants", scripts/story/plant_import.gd: look_leaves_tinted.gdshader), its origin
at the foot of its trunk; the place files size and turn each copy. Seen from the low camera, so a crown is as full from
below and from every side as from above. Colours are linear RGB tints of a nearly white picture.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plant_kit  # noqa: E402
import tree_sheet  # noqa: E402
from plant_kit import GOLDEN, UP, bent, taper  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
HOLLOW = "assets/story/places/cinder-hollow/trees"
GALECREST = "assets/story/places/galecrest/models"
SUMMIT = "assets/story/places/starfall-summit"


def c(hex_code: str) -> tuple:
    """An sRGB hex colour as the linear tint the shader multiplies."""
    out = []
    for i in (0, 2, 4):
        v = int(hex_code[i:i + 2], 16) / 255.0
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def tints(*codes: str) -> list:
    return [c(code) for code in codes]


BARK, BARK_DARK, BARK_GREY, BARK_PALE = c("98724e"), c("6e5038"), c("ab8f6c"), c("f6e8cc")
TWIG = c("ac9070")
MAPLE = tints("d8391f", "ee5a26", "b92a20", "f27a30")
OAK_ORANGE = tints("e87a1e", "f59a2c", "cf5a1a", "f7b844")
GOLD = tints("f2b92c", "fcd24a", "dc9420", "f7c638")
YELLOW = tints("f7d640", "ffe66a", "e6b52c", "f0e05a")
HICKORY = tints("e6a92c", "f6c648", "c8851f", "d9a638")
GREEN = tints("5f9a34", "78b03c", "4a8230", "8dbd46")
WALNUT = tints("7fae3c", "98c04a", "5f9234", "b0c654")
SUMAC = tints("b8463a", "cc6244", "94383a", "d07c4c")
FIR = tints("3f7f68", "4b8d70", "387262")
FIR_DARK = tints("3c7458", "48825e", "34664e")
PINE = tints("4f8a52", "609a56", "437a4c")
RHODO = tints("6aa85c", "7ebc62", "5a9a62")
RHODO_OLIVE = tints("93b456", "a8c662", "80a454")
RHODO_BLUE = tints("62a486", "74b692", "569680")
MAGENTA = tints("f0559e", "ff86c2", "dc3f8c")
PURPLE = tints("b066dc", "cc8cf0", "9a50c8")
PALE = tints("ffc6da", "fff0f2", "ffb0cc")
DUSK = tints("9a80ea", "b8a4f6", "8468d8")
FLAME = tints("ff8a34", "ffb648", "ff6e2c")
DOGWOOD = tints("fff4e8", "fffaf4", "f8dce0", "ffe9e4")
REDBUD = tints("f05fb2", "fb8ccb", "e04c9f")
REDBUD_LOW, DOGWOOD_LOW = tints("e650a4", "f06cba"), tints("f6cfdc", "fbe0e2", "eec4d8")


class Plant(plant_kit.Plant):
    sheet = tree_sheet.SHEET

    def finish(self) -> bpy.types.Object:
        for vert in self.bm.verts:  # a low spray's corner lies on the ground, never under it
            vert.co.z = max(vert.co.z, -0.015)
        return super().finish()

    def pick(self, colours: list) -> tuple:
        """One of `colours`, a little lighter or darker: no two sprays of leaves are quite alike."""
        k = self.rng.uniform(0.9, 1.06)
        return tuple(min(v * k, 1.0) for v in colours[self.rng.randrange(len(colours))])

    def wood(self, path: list, radii: list, bark: str, tint: tuple, sides: int = 6, sun: tuple = (0.45, 0.8)) -> None:
        self.tint = tint
        self.limb(path, radii, bark, sides, sun)

    def dark(self, middle: Vector, half: tuple, tile: str, tint: tuple, share: float = 0.5) -> None:
        """The closed dark heart of a crown (`share` of its leaves' colour): no sky shows through between its sprays."""
        self.tint = tuple(v * share for v in tint)
        self.heart(middle, half, tile, 0.05)

    def leaves(self, puffs: list, cards: int, size: float, tiles: list, colours: list, low: float = -0.75, depth: tuple = (0.68, 0.95), least: float = 0.0) -> None:
        """Sprays of leaves over rounded puffs ([middle, radius] or [middle, radius, colours]), as full from every
        side: from each puff's top down to `low` of its radius, upright, leaning out. `least` is how sunny the deepest
        leaf still is: thin blossom lets the light through."""
        middle = sum((p[0] for p in puffs), Vector()) / len(puffs)
        floor = min(p[0].z - p[1] for p in puffs)
        roof = max(p[0].z + p[1] for p in puffs)
        for puff in puffs:
            centre, r = puff[0], puff[1]
            own_colours = puff[2] if len(puff) > 2 else colours
            turn = self.rng.uniform(0.0, math.tau)
            favourite = self.rng.randrange(len(own_colours))

            def light(p: Vector) -> tuple:
                own = (p - centre).normalized()
                whole = p - middle
                sun = -0.12 + 0.62 * (own.z * 0.5 + 0.5) + 0.62 * (p.z - floor) / (roof - floor)
                return own * 0.7 + Vector((whole.x, whole.y, whole.z * 1.2)).normalized() * 0.45 + UP * 0.15, max(sun, least)

            for k in range(cards):
                z = 1.0 - (1.0 - low) * (k + 0.35) / cards
                a = turn + k * GOLDEN
                flat = math.sqrt(max(1.0 - z * z, 0.0))
                d = Vector((flat * math.cos(a), flat * math.sin(a), z))
                p = centre + d * r * self.rng.uniform(*depth)
                face = d + Vector((self.rng.uniform(-0.3, 0.3), self.rng.uniform(-0.3, 0.3), self.rng.uniform(-0.1, 0.25)))
                spin = self.rng.uniform(-0.55, 0.55)
                # The spray's own top stays up; on the crown's top, where up is out, it points away from the middle.
                up = Vector((math.cos(a), math.sin(a), 0.0)) * (0.9 if z > 0.75 else 0.1) + Vector((math.sin(spin) * -math.sin(a), math.sin(spin) * math.cos(a), math.cos(spin)))
                s = size * self.rng.uniform(0.86, 1.1) * r * (0.84 if z > 0.55 else 1.0)
                self.tint = self.pick([own_colours[favourite]] if self.rng.random() < 0.55 else own_colours)
                self.card(p, face, up, (s, s), tiles[self.rng.randrange(len(tiles))], light)


def _roots(p: Plant, bark: str, tint: tuple, thick: float, count: int, down: float = 0.0) -> None:
    for k in range(count):
        a = k * math.tau / count + p.rng.uniform(-0.3, 0.3)
        out = Vector((math.cos(a), math.sin(a), 0.0))
        p.wood([out * thick * 0.35 + UP * thick * 1.7, out * thick * 1.25 + UP * thick * 0.45, out * thick * 2.5 - UP * down],
               [thick * 0.52, thick * 0.38, thick * 0.1], bark, tint, sides=4, sun=(0.45, 0.25))


def broad(name: str, seed: int, fork: Vector, thick: float, puffs: list, bark: str, bark_tint: tuple, tiles: list, colours: list, cards: int = 13,
          size: float = 1.35, heart: tuple = (0.62, 0.62, 0.5), bend: float = 0.1, roots: int = 4, low: float = -0.75, least: float = 0.0) -> list:
    """A broad-leaved tree: a trunk with flared roots to its `fork`, a limb into every puff of leaves; `least` as in leaves()."""
    p = Plant(name, seed)
    foot = Vector((0.0, 0.0, 0.0))
    p.wood(bent(foot, fork, 4, Vector((-bend, bend * 0.6, 0.0))), [thick * k for k in (1.3, 1.0, 0.88, 0.8, 0.74)], bark, bark_tint, sides=7, sun=(0.4, 0.55))
    _roots(p, bark, bark_tint, thick, roots)
    for puff in puffs:
        centre, r = puff[0], puff[1]
        start = fork - UP * p.rng.uniform(0.05, 0.45)
        end = centre + UP * r * 0.2
        bow = Vector((end.x - start.x, end.y - start.y, 0.0)) * 0.14 - UP * 0.12
        p.wood(bent(start, end, 2, bow), [thick * 0.55, thick * 0.36, thick * 0.1], bark, bark_tint, sides=4, sun=(0.5, 0.4))
    middle = sum((q[0] for q in puffs), Vector()) / len(puffs)
    reach = max((q[0] - middle).length for q in puffs)
    p.dark(middle, tuple(reach * h + 0.25 for h in heart), tiles[0], colours[-2], 0.5 + 0.7 * least)
    p.leaves(puffs, cards, size, tiles, colours, low, least=least)
    return [p.finish()]


def v(x: float, south: float, up: float) -> Vector:
    return Vector((x, -south, up))


# ===================================================================== Cinder Hollow's autumn woods
def oak_autumn() -> list:
    """An autumn oak, 6 m: a broad, round crown in oranges on a short, thick trunk."""
    return broad("OakAutumn", 61, v(0.05, 0.0, 2.3), 0.27, [
        (v(0.0, 0.0, 4.75), 1.25), (v(1.3, 0.35, 4.0), 1.0), (v(-1.3, -0.25, 4.1), 1.02), (v(0.35, -1.3, 3.95), 0.95),
        (v(-0.35, 1.25, 3.85), 0.95), (v(0.95, 1.15, 3.35), 0.7), (v(-1.05, -1.1, 3.4), 0.7)],
        "ridged", BARK, ["lobed-a", "lobed-b"], OAK_ORANGE)


def maple() -> list:
    """A red maple, 5.6 m, taller than wide, every spray its own red."""
    return broad("Maple", 11, v(0.0, 0.05, 2.35), 0.17, [
        (v(0.05, 0.0, 4.85), 0.82), (v(0.62, 0.25, 4.05), 0.8), (v(-0.6, -0.15, 4.15), 0.8), (v(0.15, -0.62, 3.6), 0.76),
        (v(-0.2, 0.62, 3.5), 0.76), (v(0.1, 0.05, 3.1), 0.62)],
        "smooth", BARK_GREY, ["lobed-b", "lobed-a"], MAPLE, cards=12, heart=(0.5, 0.5, 0.75))


def pear() -> list:
    """A small ornamental pear, 3.2 m, a tidy gold oval."""
    return broad("Pear", 21, v(0.0, 0.0, 1.3), 0.09, [
        (v(0.0, 0.0, 2.72), 0.5), (v(0.34, 0.16, 2.2), 0.5), (v(-0.32, -0.12, 2.25), 0.5), (v(0.02, -0.3, 1.8), 0.44), (v(-0.04, 0.32, 1.78), 0.44)],
        "smooth", BARK_GREY, ["round-a", "round-b"], GOLD, cards=10, size=1.5, heart=(0.4, 0.4, 0.7), roots=3, least=0.3)


def poplar() -> list:
    """A tulip poplar, 8.7 m: a tall straight trunk, a high narrow crown in clear yellow."""
    return broad("Poplar", 31, v(0.05, 0.0, 5.2), 0.2, [
        (v(0.02, 0.0, 7.95), 0.62), (v(0.16, 0.06, 7.1), 0.86), (v(-0.26, 0.14, 6.15), 0.95), (v(0.32, 0.16, 5.75), 0.95),
        (v(0.0, -0.36, 5.55), 0.95)],
        "ridged", BARK_GREY, ["lobed-a", "lobed-b"], YELLOW, cards=11, size=1.6, heart=(0.42, 0.42, 0.85), bend=0.05, least=0.42)


def sycamore_gold() -> list:
    """The river's sycamore, 7.2 m: a pale patchy trunk that shows between wide, open puffs of gold."""
    return broad("SycamoreGold", 41, v(0.1, 0.05, 3.1), 0.24, [
        (v(0.05, 0.0, 6.15), 1.05), (v(1.35, 0.2, 5.1), 1.0), (v(-1.3, -0.3, 5.3), 1.02), (v(0.3, -1.2, 5.0), 0.9), (v(-0.3, 1.15, 4.7), 0.85)],
        "patchy", BARK_PALE, ["lobed-b", "lobed-a"], HICKORY, cards=12, heart=(0.4, 0.4, 0.3), bend=0.18, least=0.3)


def hickory() -> list:
    """A hickory, 6 m: a straight grey trunk, a round crown of long compound leaves in old gold."""
    return broad("Hickory", 51, v(0.0, 0.0, 2.75), 0.19, [
        (v(0.05, 0.0, 5.15), 0.95), (v(0.95, 0.3, 4.4), 0.92), (v(-0.95, -0.2, 4.5), 0.92), (v(0.1, -0.95, 4.2), 0.85), (v(-0.2, 0.95, 4.05), 0.85)],
        "ridged", BARK_GREY, ["leaflet", "round-a", "leaflet"], GOLD, cards=14, size=1.42, least=0.3)


# ===================================================================== firs and pines
def conifer(name: str, seed: int, height: float, wide: float, tiers: int, boughs: tuple, colours: list, bark_tint: tuple, thick: float, first: float = 0.1,
            droop: float = 0.62, lean: Vector = Vector(), one_side: float = 0.0, bare: float = 0.0) -> list:
    """A pointed fir: tiers of flat boughs (boughs[0] in the lowest, boughs[1] near the top) that swing out and up a little at
    their tips, each tier shading the one below; `one_side` (0 to 1) is how far the wind has stripped its west side."""
    p = Plant(name, seed)
    top = height * (1.0 - bare)

    def spine(z: float) -> Vector:
        return lean * (z / height) ** 1.6 + UP * z

    p.wood([spine(0.0), spine(height * 0.3), spine(height * 0.65), spine(height * 0.95)], [thick * 1.25, thick * 0.85, thick * 0.5, thick * 0.12], "plates", bark_tint, sides=6, sun=(0.3, 0.45))
    _roots(p, "plates", bark_tint, thick, 3)
    for t in range(tiers):
        k = t / (tiers - 1)
        y = height * first + (top - height * first) * (0.12 + 0.81 * k)
        step = (top - height * first) * 0.93 / (tiers - 1)
        reach = wide * ((1.0 - k) ** 0.9 * 1.16 + 0.1)
        count = max(3, round(boughs[0] + (boughs[1] - boughs[0]) * k))
        start = t * 1.13 + p.rng.uniform(-0.2, 0.2)
        for s in range(count):
            a = start + s * math.tau / count + p.rng.uniform(-0.12, 0.12)
            out = Vector((math.cos(a), math.sin(a), 0.0))
            r = reach * p.rng.uniform(0.86, 1.1) * (1.0 - one_side * max(-out.x, 0.0) ** 0.7 * 0.8) * (1.0 + 0.25 * one_side * max(out.x, 0.0))
            root = spine(y + p.rng.uniform(-0.05, 0.05) * height * 0.1)
            # Down from the trunk and out, its tip lifting: from a low camera each bough shows its face, not its edge.
            drop = max(r * droop, step * 1.75)
            path = [root + out * 0.02 + UP * step * 0.3, root + out * r * 0.55 - UP * drop * 0.5, root + out * r - UP * drop * 0.86]
            p.tint = p.pick(colours)
            p.strip(path, Vector((-out.y, out.x, 0.0)), r * (0.84 + 0.3 * k), "bough-a" if (s + t) % 2 else "bough-b", (0.15 + 0.3 * k, 0.8 + 0.2 * k))
    # A dark cone inside, so the sky never shows through between the boughs.
    p.tint = tuple(q * 0.62 for q in colours[0])
    if one_side == 0.0:
        rim = [p._vert(spine(height * first * 1.2) + Vector((math.cos(j * math.tau / 7), math.sin(j * math.tau / 7), 0.0)) * wide * 0.36, Vector((math.cos(j * math.tau / 7), math.sin(j * math.tau / 7), 0.3))) for j in range(7)]
        tip = p._vert(spine(height * 0.93), UP)
        for j in range(7):
            p._face([rim[j], rim[(j + 1) % 7], tip], p._tile("bough-a", ((0.45, 0.7), (0.55, 0.7), (0.5, 0.55))), [0.0, 0.0, 0.35])
    if bare == 0.0:
        for turn in (0.0, math.pi / 2):
            across = Vector((math.cos(turn), math.sin(turn), 0.0))
            p.tint = p.pick(colours)
            p.strip([spine(height * 0.82), spine(height * 1.0) + UP * height * 0.03], across, height * 0.05, "bough-a", (0.6, 1.0))
    return p


def pine_dark() -> list:
    """A dark ridge spruce, 7.5 m, so the fire tower and the dome stand out before it."""
    return [conifer("PineDark", 71, 7.5, 1.75, 9, (7, 3), FIR_DARK, BARK_DARK, 0.17).finish()]


def fir_full() -> list:
    """A full spruce-fir of Starfall Summit, 5.6 m, wide at its foot."""
    return [conifer("FirFull", 59, 5.55, 1.5, 8, (7, 3), FIR, BARK_DARK, 0.15).finish()]


def fir_slim() -> list:
    """A tall narrow fir, 7 m."""
    return [conifer("FirSlim", 58, 6.95, 1.12, 10, (6, 3), FIR, BARK_DARK, 0.14, droop=0.8).finish()]


def fir_young() -> list:
    """A young fir, 2.7 m, bushy to the ground."""
    return [conifer("FirYoung", 60, 2.7, 0.78, 6, (6, 3), FIR + tints("5fa07c"), BARK_DARK, 0.06, first=0.06).finish()]


def fir_flagged() -> list:
    """A wind-flagged spruce of the high balds: its boughs reach only east (+x), its top is bare and grey."""
    p = conifer("FirFlagged", 72, 4.6, 1.35, 8, (6, 4), FIR, BARK_DARK, 0.13, first=0.14, lean=Vector((0.18, 0.0, 0.0)), one_side=1.0, bare=0.12)
    p.wood([Vector((0.13, 0.0, 3.7)), Vector((0.2, 0.02, 4.72))], [0.05, 0.012], "smooth", TWIG, sides=4, sun=(0.7, 1.0))
    for k in range(5):
        z = 1.3 + 0.6 * k
        p.wood([Vector((0.03 + 0.02 * k, 0.0, z)), Vector((-0.34 + 0.03 * k, 0.1 * (-1) ** k, z + 0.12))], [0.022, 0.006], "smooth", TWIG, sides=3, sun=(0.6, 0.7))
    return [p.finish()]


def pine_bent() -> list:
    """A wind-bent pine of Windy Pass, 6.2 m, leaning east (+x): a bare curved trunk, tufted needles held in flat clouds."""
    p = Plant("PineBent", 35)
    path = [v(0, 0, 0), v(0.12, 0, 1.5), v(0.45, 0.05, 3.0), v(0.95, 0, 4.4), v(1.45, -0.05, 5.5)]
    p.wood(path, [0.24, 0.18, 0.15, 0.11, 0.05], "plates", c("b0764e"), sides=6, sun=(0.4, 0.7))
    _roots(p, "plates", c("b0764e"), 0.18, 3)
    clouds = [(v(1.85, 0.0, 5.75), 0.78), (v(0.55, 0.45, 4.95), 0.7), (v(1.95, -0.4, 4.5), 0.72), (v(0.05, -0.5, 3.9), 0.62), (v(1.5, 0.6, 3.6), 0.6)]
    for centre, r in clouds:
        z = min(max(centre.z - 0.7, 1.5), 5.2)
        k = next(i for i in range(4) if path[i].z <= z <= path[i + 1].z)
        root = path[k].lerp(path[k + 1], (z - path[k].z) / (path[k + 1].z - path[k].z))
        p.wood([root, root.lerp(centre, 0.6) - UP * 0.12, centre], [0.07, 0.045, 0.015], "plates", c("b0764e"), sides=4)
        # A cloud of needles is flat: wide sprays round a thin middle.
        for j in range(15):
            a = j * GOLDEN
            q = math.sqrt((j + 0.5) / 15)
            d = Vector((math.cos(a) * q * 1.35, math.sin(a) * q * 1.35, 0.42 * (1.0 - q * q) - 0.05))
            face = Vector((math.cos(a), math.sin(a), 0.25 + p.rng.uniform(-0.2, 0.5) + (0.9 if q < 0.45 else 0.0)))
            s = r * p.rng.uniform(1.15, 1.45)
            p.tint = p.pick(PINE)
            p.card(centre + d * r, face, UP + Vector((math.cos(a), math.sin(a), 0.0)) * 0.35, (s, s), "needles",
                   lambda q: ((q - centre).normalized() * 0.6 + UP * 0.6, 0.35 + 0.55 * (q.z - centre.z) / r + 0.12 * (centre.z - 3.6)))
    return [p.finish()]


# ===================================================================== Galecrest
def oak_green() -> list:
    """Galecrest's round town oak: a crown 3.6 m across in fresh greens."""
    return broad("OakGreen", 32, v(0.0, 0.0, 2.05), 0.21, [
        (v(0.0, 0.0, 3.95), 0.98), (v(0.95, 0.2, 3.4), 0.85), (v(-0.92, -0.2, 3.45), 0.86), (v(0.2, -0.95, 3.25), 0.82), (v(-0.2, 0.95, 3.2), 0.82),
        (v(0.75, 0.85, 2.85), 0.55), (v(-0.8, -0.8, 2.85), 0.55)],
        "ridged", BARK, ["lobed-a", "round-a", "lobed-b"], GREEN, cards=12)


def walnut() -> list:
    """A black walnut, 5.2 m: a straight dark trunk, limbs fanning high, a broad open crown of long compound leaves,
    green nuts hanging under it."""
    puffs = [(v(0.0, 0.0, 4.2), 0.88)]
    for k in range(6):
        a = k * math.tau / 6 + 0.3
        far = 1.45 + 0.2 * (k % 2)
        puffs.append((v(math.cos(a) * far, math.sin(a) * far, 3.6 + 0.22 * (k % 2)), 0.8))
    p = Plant("Walnut", 41)
    fork = v(0.0, 0.0, 2.5)
    p.wood(bent(v(0, 0, 0), fork, 4, Vector((0.06, 0.03, 0.0))), [0.34, 0.26, 0.23, 0.21, 0.19], "ridged", BARK_DARK, sides=7, sun=(0.4, 0.55))
    _roots(p, "ridged", BARK_DARK, 0.26, 4)
    for centre, r in puffs:
        p.wood(bent(fork - UP * p.rng.uniform(0.0, 0.4), centre, 2, Vector((centre.x, centre.y, 0.0)) * 0.12), [0.13, 0.085, 0.025], "ridged", BARK_DARK, sides=4, sun=(0.5, 0.45))
    p.leaves(puffs, 13, 1.55, ["leaflet"], WALNUT, low=-0.6)
    for k in range(7):
        a = k * 2.2
        far = p.rng.uniform(0.9, 1.7)
        p.dark(v(math.cos(a) * far, math.sin(a) * far, 3.02 + 0.12 * (k % 3)), (0.075, 0.075, 0.085), "round-a", c("d2e676"))
    return [p.finish()]


BUILDS = {
    HOLLOW: {"oak": oak_autumn, "maple": maple, "pear": pear, "poplar": poplar, "sycamore": sycamore_gold, "hickory": hickory, "pine-dark": pine_dark},
    GALECREST: {"oak": oak_green, "pine-bent": pine_bent, "walnut": walnut},
    SUMMIT: {"fir-full": fir_full, "fir-slim": fir_slim, "fir-young": fir_young, "fir-flagged": fir_flagged},
}


# ===================================================================== bushes
def bush(name: str, seed: int, mounds: list, stems: bool = False) -> list:
    """A rhododendron or azalea from its mounds: each (x, south, foot, radius, height, leaves, blossom colours, heads, blossom
    tile). Long leaves to the ground, round heads of flowers looking out from its tops and sides."""
    p = Plant(name, seed)
    for x, south, foot, r, tall, leaves, flowers, heads, tile in mounds:
        base = v(x, south, foot)
        if stems:
            joint = v(x * 0.35 + p.rng.uniform(-0.12, 0.12), south * 0.35 + p.rng.uniform(-0.12, 0.12), foot * 0.5)
            p.wood([v(x * 0.08, south * 0.08, 0.0), joint, base + UP * tall * 0.4], [0.085, 0.065, 0.03], "smooth", TWIG, sides=5)
        middle = base + UP * tall * 0.45
        p.dark(middle, (r * 0.68, r * 0.68, tall * 0.42), "rhodo", leaves[0])

        def light(q: Vector) -> tuple:
            d = Vector(((q.x - middle.x) / r, (q.y - middle.y) / r, (q.z - middle.z) / (tall * 0.55)))
            return d.normalized() + UP * 0.2, 0.12 + 0.72 * (q.z - foot) / tall

        count = max(8, round(19 * min(r / 0.75, 1.25)))
        for k in range(count):
            z = 1.0 - 1.62 * (k + 0.4) / count
            a = seed + k * GOLDEN
            flat = math.sqrt(max(1.0 - z * z, 0.0))
            d = Vector((flat * math.cos(a), flat * math.sin(a), z))
            at = middle + Vector((d.x * r * 0.78, d.y * r * 0.78, d.z * tall * 0.44))
            s = min(r, 0.8) * p.rng.uniform(1.0, 1.25)
            at.z = max(at.z, foot + s * 0.36)
            p.tint = p.pick(leaves)
            p.card(at, d + Vector((0.0, 0.0, 0.15)), UP + Vector((math.cos(a), math.sin(a), 0.0)) * (0.9 if z > 0.7 else 0.2), (s, s), "rhodo", light)
        for k in range(heads):
            z = 0.93 - 1.0 * k / max(heads, 1)
            a = seed * 1.7 + k * GOLDEN
            flat = math.sqrt(max(1.0 - z * z, 0.0))
            d = Vector((flat * math.cos(a), flat * math.sin(a), z))
            at = middle + Vector((d.x * r * 0.98, d.y * r * 0.98, d.z * tall * 0.58))
            s = min(r, 0.8) * p.rng.uniform(0.6, 0.78) * (1.35 if tile == "blossom" else 1.0)
            p.tint = p.pick(flowers)
            p.card(at, d + UP * 0.25, UP + Vector((math.cos(a), math.sin(a), 0.0)) * (0.9 if z > 0.7 else 0.0), (s, s), tile,
                   lambda q: ((q - middle).normalized() + UP * 0.35, 0.72 + 0.28 * z))
    return [p.finish()]


def rhodo_dome() -> list:
    """The place's signature bush: a round magenta dome with a smaller one leaning on its shoulder."""
    return bush("RhodoDome", 56, [(-0.15, -0.1, 0.0, 0.92, 1.22, RHODO, MAGENTA, 15, "truss"), (0.6, 0.42, 0.0, 0.58, 0.85, RHODO_OLIVE, MAGENTA, 8, "truss")])


def rhodo_catawba() -> list:
    """The purple Catawba rhododendron: a tall two-headed bush, one head well over the other."""
    return bush("RhodoCatawba", 70, [(0.3, -0.1, 0.0, 0.72, 1.62, RHODO_BLUE, PURPLE, 14, "truss"), (-0.45, 0.1, 0.0, 0.62, 1.1, RHODO, PURPLE, 9, "truss"),
                                     (0.25, 0.55, 0.0, 0.42, 0.62, RHODO_BLUE, PURPLE, 4, "truss")])


def rhodo_blush() -> list:
    """A low one spreading sideways in three uneven mounds, pale pink and white."""
    return bush("RhodoBlush", 71, [(-0.5, -0.1, 0.0, 0.68, 0.78, RHODO_OLIVE, PALE, 10, "truss"), (0.35, 0.15, 0.0, 0.72, 0.66, RHODO, PALE, 10, "truss"),
                                   (0.95, -0.25, 0.0, 0.42, 0.5, RHODO_OLIVE, PALE, 4, "truss")])


def rhodo_thicket() -> list:
    """A drift of rhododendron 4.6 m long (along x): bushes grown into one another, purple running into magenta and pale pink."""
    return bush("RhodoThicket", 83, [(-1.7, 0.15, 0.0, 0.62, 0.72, RHODO_OLIVE, PALE, 6, "truss"), (-0.85, -0.2, 0.0, 0.92, 1.25, RHODO_BLUE, PURPLE, 10, "truss"),
                                     (0.25, 0.25, 0.0, 0.72, 0.8, RHODO, PURPLE, 7, "truss"), (1.05, -0.15, 0.0, 0.86, 1.08, RHODO, MAGENTA, 9, "truss"),
                                     (1.85, 0.2, 0.0, 0.52, 0.6, RHODO_OLIVE, MAGENTA, 5, "truss")])


def rhodo_old() -> list:
    """An old rhododendron gone leggy: grey stems twisting up and out to four clouds of leaves, you can see through under them."""
    return bush("RhodoOld", 84, [(-0.75, 0.1, 0.95, 0.62, 0.55, RHODO_BLUE, DUSK, 6, "truss"), (0.55, -0.25, 1.35, 0.7, 0.6, RHODO, DUSK, 7, "truss"),
                                 (0.15, 0.6, 0.78, 0.5, 0.48, RHODO_OLIVE, DUSK, 5, "truss"), (-0.1, -0.3, 1.75, 0.52, 0.55, RHODO_BLUE, DUSK, 6, "truss")], stems=True)


def rhodo_sprig() -> list:
    """A young one, knee high, with a few heads of flowers."""
    return bush("RhodoSprig", 85, [(0.0, 0.0, 0.0, 0.4, 0.46, RHODO_OLIVE, PALE, 5, "truss"), (0.32, 0.2, 0.0, 0.26, 0.3, RHODO, PALE, 3, "truss")])


def azalea_bush() -> list:
    """A flame azalea: airy light green crowns under clouds of small orange and gold blossom."""
    return bush("AzaleaBush", 57, [(-0.14, -0.06, 0.1, 0.52, 0.8, RHODO_OLIVE, FLAME, 13, "blossom"), (0.32, 0.22, 0.04, 0.4, 0.6, RHODO_OLIVE, FLAME, 8, "blossom")])


BUILDS[SUMMIT].update({"rhodo-dome": rhodo_dome, "rhodo-catawba": rhodo_catawba, "rhodo-blush": rhodo_blush, "rhodo-thicket": rhodo_thicket,
                     "rhodo-old": rhodo_old, "rhodo-sprig": rhodo_sprig, "azalea-bush": azalea_bush})


# ===================================================================== small plants (Galecrest joins them into its sets; Hearthfield's bush)
def fern() -> list:
    """A clump of arching fern fronds, about 1.1 m across."""
    p = Plant("Fern", 55)
    for k in range(9):
        a = k * GOLDEN
        out = Vector((math.cos(a), math.sin(a), 0.0))
        long, high = p.rng.uniform(0.5, 0.68), 0.5 if k > 5 else 0.32
        p.tint = p.pick(tints("5f9a3a", "79b048", "4c8636"))
        p.strip([Vector((0, 0, -0.01)), out * long * 0.42 + UP * high, out * long * (0.85 if k > 5 else 1.0) + UP * high * 0.62], Vector((-out.y, out.x, 0.0)), 0.36, "frond", (0.2, 1.0), share=0.72)
    return [p.finish()]


def shrub_berry() -> list:
    """A low round bush with clusters of red berries."""
    p = Plant("ShrubBerry", 83)
    puffs = [(v(-0.2, 0.05, 0.42), 0.46), (v(0.32, -0.1, 0.36), 0.4), (v(0.05, 0.3, 0.3), 0.34)]
    p.dark(v(0.03, 0.05, 0.36), (0.42, 0.36, 0.3), "round-a", GREEN[2])
    p.leaves(puffs, 10, 1.45, ["round-a", "round-b"], GREEN, low=-0.55)
    for k in range(9):
        a = k * GOLDEN
        z = 0.75 - 0.055 * k
        d = Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
        p.dark(v(0.04, 0.06, 0.4) + Vector((d.x * 0.62, d.y * 0.56, d.z * 0.5)), (0.05, 0.05, 0.05), "truss", c("ff5a48"))
    return [p.finish()]


def shrub_azalea() -> list:
    """A low flame azalea in flower."""
    return bush("ShrubAzalea", 84, [(-0.18, 0.0, 0.0, 0.46, 0.76, RHODO_OLIVE, FLAME, 9, "blossom"), (0.3, 0.12, 0.0, 0.4, 0.6, RHODO_OLIVE, FLAME, 6, "blossom")])


def sumac() -> list:
    """A staghorn sumac: leaning bare stems under a flat red crown of long compound leaves, dark cones standing in it."""
    p = Plant("Sumac", 17)
    puffs = []
    for k in range(3):
        a = k * 2.1 + 0.3
        head = v(math.cos(a) * 0.42 + 0.15, math.sin(a) * 0.42, 1.12 + 0.14 * k)
        p.wood([v(0.0, 0.0, 0.0), v(math.cos(a) * 0.16 + 0.05, math.sin(a) * 0.16, 0.55), head], [0.055, 0.042, 0.02], "smooth", c("8a5c4a"), sides=4)
        puffs.append((head, 0.44))
    p.leaves(puffs, 9, 1.75, ["leaflet"], SUMAC, low=-0.3)
    for head, _r in puffs:
        p.dark(head + UP * 0.34, (0.055, 0.055, 0.15), "truss", c("a83a34"))
    return [p.finish()]


def flowers(name: str, seed: int, petals: list, tall: float) -> list:
    """A clump of meadow flowers `tall` m high: leaves at the foot, small heads crowded on thin stems."""
    p = Plant(name, seed)
    leaf = tints("5f9438", "78a848")
    for k in range(4):
        a = k * GOLDEN
        out = Vector((math.cos(a), math.sin(a), 0.0))
        p.tint = p.pick(leaf)
        p.strip([out * 0.05, out * 0.24 + UP * 0.24, out * 0.46 + UP * 0.16], Vector((-out.y, out.x, 0.0)), 0.26, "frond", (0.15, 0.8), share=0.8)
    for k in range(7):
        a = k * GOLDEN + 0.8
        q = 0.4 * math.sqrt((k + 0.4) / 7)
        foot = Vector((math.cos(a) * q * 0.6, math.sin(a) * q * 0.6, 0.0))
        head = Vector((math.cos(a) * q * 1.25, math.sin(a) * q * 1.25, tall * p.rng.uniform(0.78, 1.15)))
        p.wood([foot, head], [0.012, 0.007], "smooth", leaf[0], sides=3, sun=(0.2, 0.8))
        s = p.rng.uniform(0.24, 0.32)
        for turn in (0.0, math.pi / 2):
            p.tint = p.pick(petals)
            p.card(head, Vector((math.cos(a + turn), math.sin(a + turn), 0.7)), UP, (s, s * 0.8), "blossom", lambda q: (UP + (q - head) * 1.5, 0.75 + (q.z - head.z)))
    return [p.finish()]


def flower_crown(name: str, seed: int, petals: list, under: list) -> list:
    """The trunk and crown of a small flowering street tree (its planter ring is Galecrest's own piece)."""
    puffs = [(v(0.0, 0.0, 2.55), 0.52), (v(0.55, 0.12, 2.2), 0.48), (v(-0.5, -0.18, 2.25), 0.48), (v(0.12, -0.55, 2.05), 0.44), (v(-0.15, 0.52, 2.05), 0.44)]
    p = Plant(name, seed)
    fork = v(0.02, 0.0, 1.45)
    p.wood(bent(v(0, 0, 0.38), fork, 2, Vector((0.05, 0.0, 0.0))), [0.085, 0.07, 0.06], "smooth", c("7a5c4c"), sides=6)
    for centre, r in puffs:
        p.wood([fork - UP * 0.06, fork.lerp(centre, 0.55) - UP * 0.08, centre], [0.042, 0.03, 0.01], "smooth", c("7a5c4c"), sides=4)
    p.dark(v(0.05, 0.0, 2.25), (0.5, 0.48, 0.32), "blossom", under[0], 0.85)
    p.leaves(_blossom_puffs(puffs, petals, under), 9, 1.5, ["blossom"], petals, low=-0.8, least=0.55)
    return [p.finish()]


def split_oak() -> list:
    """Galecrest's lightning tree: an oak torn in two at 1.6 m, one half scorched, six sprays of leaves left on it."""
    p = Plant("Leaves", 4)
    scorch, bark = c("4a4038"), c("7a5c44")
    p.wood([v(0, 0, 0), v(0.02, 0.0, 0.8), v(0.0, 0.0, 1.75)], [0.58, 0.48, 0.44], "ridged", bark, sides=8, sun=(0.4, 0.55))
    _roots(p, "ridged", bark, 0.5, 5)
    for side in (-1, 1):
        base, top = v(side * 0.16, 0.0, 1.55), v(side * 1.7, side * 0.3, 4.4)
        tint = bark if side > 0 else scorch
        p.wood(bent(base, top, 3, v(side * 0.2, 0.0, -0.25)), [0.32, 0.25, 0.19, 0.12], "ridged", tint, sides=6, sun=(0.45, 0.6))
        for k, (t, reach, rise) in enumerate(((0.45, 1.3, 0.9), (0.75, 0.6, 1.1), (1.0, 0.8, 0.9))):
            start = base.lerp(top, t)
            end = start + v(side * reach, 0.7 if k % 2 else -0.6, rise)
            p.wood([start, end], [0.11, 0.035], "ridged", tint, sides=4, sun=(0.5, 0.6))
            p.leaves([(end, 0.62)], 9, 1.45, ["lobed-a", "lobed-b"], GREEN, low=-0.5, depth=(0.45, 0.8))
    return [p.finish()]


## The colours a wood on a far hill mixes: {kind: tints}.
WOODS = {"pine": FIR_DARK, "green": GREEN, "red": MAPLE, "orange": OAK_ORANGE, "gold": GOLD}


def far_wood(name: str, seed: int, trees: list) -> bpy.types.Object:
    """The trees of a far hillside in one mesh, each (x, south, foot, size, kind of WOODS): a few big sprays round a dark
    heart, or a pointed fir of three tiers, no trunk to see from so far."""
    p = Plant(name, seed)
    for x, south, foot, size, kind in trees:
        base = v(x, south, foot)
        colours = WOODS[kind]
        if kind == "pine":
            tall = 3.4 * size
            turn = p.rng.uniform(0.0, math.tau)
            p.tint = tuple(q * 0.6 for q in colours[0])
            rim = [p._vert(base + UP * tall * 0.1 + Vector((math.cos(j * math.tau / 5), math.sin(j * math.tau / 5), 0.0)) * tall * 0.17, Vector((math.cos(j * math.tau / 5), math.sin(j * math.tau / 5), 0.3))) for j in range(5)]
            tip = p._vert(base + UP * tall * 0.95, UP)
            for j in range(5):
                p._face([rim[j], rim[(j + 1) % 5], tip], p._tile("bough-a", ((0.45, 0.7), (0.55, 0.7), (0.5, 0.55))), [0.05, 0.05, 0.4])
            for t in range(3):
                k = t / 2
                for j in range(5 - t):
                    a = turn + t * 0.7 + j * math.tau / (5 - t)
                    out = Vector((math.cos(a), math.sin(a), 0.0))
                    r = tall * (0.36 - 0.2 * k)
                    p.tint = p.pick(colours)
                    p.strip([base + UP * tall * (0.44 + 0.29 * k), base + out * r + UP * tall * (0.02 + 0.27 * k)], Vector((-out.y, out.x, 0.0)), r * 1.5, "bough-b", (0.2 + 0.3 * k, 0.6 + 0.4 * k))
        else:
            middle = base + UP * 0.95 * size
            p.wood([Vector((base.x, base.y, max(base.z, 0.4))), middle], [0.2 * size, 0.12 * size], "ridged", BARK_DARK, sides=3)
            p.dark(middle, (0.8 * size, 0.8 * size, 0.85 * size), "round-a", colours[-2])
            side = p.rng.choice((-1.0, 1.0))
            p.leaves([(middle, 1.1 * size)], 6, 1.5, ["lobed-a", "round-b"], colours, low=-0.5, depth=(0.6, 0.85), least=0.2)
            p.leaves([(middle + v(side * 1.15 * size, 0.2 * size, -0.3 * size), 0.75 * size)], 3, 1.75, ["round-b"], colours, low=-0.4, depth=(0.5, 0.8), least=0.2)
    return p.finish()


def _blossom_puffs(puffs: list, colours: list, under: list) -> list:
    """The lower half of a blossom crown's puffs in their shaded colours."""
    middle = sum(q.z for q, _r in puffs) / len(puffs)
    return [(q, r, under if q.z < middle else colours) for q, r in puffs]


def tub_flowers() -> list:
    """What grows in Starfall Summit's half barrel (its top 0.42 m up): a small rhododendron in flower."""
    return bush("TubFlowers", 89, [(0.0, 0.0, 0.4, 0.42, 0.52, RHODO, MAGENTA, 9, "truss")])


def kind_crown(name: str, seed: int, tiles: list, colours: list, cards: int = 11, flowers_too: list | None = None, under: list | None = None) -> list:
    """A crown alone, in the place and at the size of the style's own (look_props.py's Tree_FarCrown: 6 m tall, its trunk forking
    at 2.9 m): Hearthfield's coloured town trees wear it over the style's trunk (StoryTrees)."""
    puffs = [(v(0.1, 0.1, 5.05), 0.98), (v(1.15, 0.15, 4.55), 0.88), (v(-1.05, -0.1, 4.5), 0.92), (v(0.15, -0.95, 4.3), 0.84), (v(0.0, 1.05, 4.2), 0.84), (v(0.75, 0.85, 3.85), 0.62)]
    p = Plant(name, seed)
    blossom = "blossom" in tiles
    p.dark(v(0.1, 0.05, 4.45), (1.0, 0.85, 0.8), tiles[0], colours[-1], 0.85 if blossom else 0.5)
    p.leaves(_blossom_puffs(puffs, colours, under) if under else puffs, cards, 1.5, tiles, colours, low=-0.7, least=0.55 if blossom else 0.0)
    if flowers_too:
        p.leaves([(q, r * 1.12) for q, r in puffs], 2, 0.42, ["truss"], flowers_too, low=0.0, depth=(0.95, 1.0))
    return [p.finish()]


def planter_redbud() -> list:
    """The small redbud in Main Street's brick planters, 2.5 m over the soil: PropRows stands it in the planter."""
    p = Plant("PlanterRedbud", 95)
    foot, fork = v(0.0, 0.0, 0.46), v(0.05, 0.0, 1.6)
    p.wood(bent(foot, fork, 2, v(-0.06, 0.03, 0.0)), [0.1, 0.075, 0.06], "smooth", BARK_DARK, sides=5)
    puffs = [(v(0.05, 0.0, 2.55), 0.5), (v(0.5, 0.15, 2.3), 0.42), (v(-0.4, 0.2, 2.25), 0.44), (v(0.0, -0.45, 2.2), 0.42)]
    for centre, r in puffs:
        p.wood([fork - UP * 0.1, centre], [0.045, 0.015], "smooth", BARK_DARK, sides=3)
    p.dark(v(0.03, 0.0, 2.32), (0.46, 0.42, 0.34), "blossom", REDBUD[-1], 0.85)
    p.leaves(_blossom_puffs(puffs, REDBUD, REDBUD_LOW), 9, 1.5, ["blossom"], REDBUD, low=-0.7, least=0.55)
    return [p.finish()]


def hearth_bush() -> list:
    """Hearthfield's free-standing bush, 1.36 m wide and 0.78 m tall: small leaves to the ground, a few white and pink flowers."""
    p = Plant("Bush", 39)
    puffs = [(v(0.0, -0.02, 0.44), 0.33), (v(-0.34, 0.12, 0.27), 0.29), (v(0.34, 0.14, 0.27), 0.29), (v(0.02, 0.36, 0.24), 0.27), (v(0.22, -0.32, 0.28), 0.28), (v(-0.24, -0.3, 0.29), 0.28)]
    p.dark(v(0.0, 0.0, 0.28), (0.42, 0.42, 0.26), "round-a", GREEN[2], 0.7)
    p.leaves(puffs, 9, 1.42, ["round-a", "round-b"], tints("4f9a48", "62ac4c", "438a4a", "74b850"), low=-0.6, depth=(0.6, 0.8), least=0.25)
    for k, (x, south, up) in enumerate(((-0.4, 0.26, 0.5), (0.16, 0.3, 0.62), (0.44, -0.14, 0.52), (-0.1, 0.6, 0.34), (-0.42, -0.3, 0.5), (0.3, -0.5, 0.4), (0.0, 0.05, 0.72), (-0.5, 0.05, 0.42), (0.5, 0.25, 0.42))):
        at = v(x, south, up)
        p.tint = c("fff4f0") if k % 2 else c("ff9cb4")
        p.card(at, Vector((at.x, at.y, 0.45)), UP, (0.27, 0.27), "blossom", lambda q: (at.normalized() + UP * 0.3, 0.95))
    ob = p.finish()
    top, reach = max(q.co.z for q in ob.data.vertices), max(max(abs(q.co.x), abs(q.co.y)) for q in ob.data.vertices)
    for q in ob.data.vertices:
        q.co.z *= 0.78 / top if q.co.z > 0 else 1.0
        q.co.x *= 0.68 / reach
        q.co.y *= 0.68 / reach
    return [ob]


BUILDS["assets/story"] = {"bush": hearth_bush}
BUILDS["assets/story/plants"] = {
    "planter-redbud": planter_redbud,
    "crown-maple": lambda: kind_crown("CrownMaple", 91, ["lobed-a", "lobed-b"], tints("6aa036", "84b644", "558a32", "98c050")),
    "crown-dogwood": lambda: kind_crown("CrownDogwood", 92, ["blossom"], DOGWOOD, under=DOGWOOD_LOW),
    "crown-redbud": lambda: kind_crown("CrownRedbud", 93, ["blossom"], REDBUD, under=REDBUD_LOW),
    # One far tree each, for the wood behind a battle field: a dozen cards where a near tree has a hundred.
    "far-pine": lambda: [far_wood("FarPine", 95, [(0.0, 0.0, 0.0, 2.1, "pine")])],
    "far-green": lambda: [far_wood("FarGreen", 96, [(0.0, 0.0, 0.0, 2.2, "green")])],
    "far-gold": lambda: [far_wood("FarGold", 97, [(0.0, 0.0, 0.0, 2.2, "gold")])],
    "far-orange": lambda: [far_wood("FarOrange", 98, [(0.0, 0.0, 0.0, 2.2, "orange")])],
    "crown-magnolia": lambda: kind_crown("CrownMagnolia", 94, ["rhodo"], tints("3f7a44", "4f8a4c", "356a40"), flowers_too=DOGWOOD),
}


def export(obs: list, path: str) -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_materials="EXPORT",
                              export_vertex_color="MATERIAL", export_texcoords=True, export_normals=True, export_animations=False)
    corners = [ob.matrix_world @ vert.co for ob in obs for vert in ob.data.vertices]
    lo, hi = [min(q[i] for q in corners) for i in range(3)], [max(q[i] for q in corners) for i in range(3)]
    count = sum(len(f.vertices) - 2 for ob in obs for f in ob.data.polygons)
    print("TREES %s tris=%d x %.2f..%.2f up %.2f..%.2f south %.2f..%.2f" % (os.path.basename(path), count, lo[0], hi[0], lo[2], hi[2], -hi[1], -lo[1]))


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else []
    for folder, builders in BUILDS.items():
        for name, build in builders.items():
            if only and name not in only:
                continue
            bpy.ops.wm.read_factory_settings(use_empty=True)
            export(build(), os.path.join(ROOT, folder, name + ".glb"))


if __name__ == "__main__":
    main()
