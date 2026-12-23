"""Builds Shellport's own trees and plants into
assets/story/places/shellport/plants/, and the thickets of them that are landmarks (bank-plants, valley-forest).

Run from the repo root in headless Blender:
  blender -b --factory-startup --python-exit-code 1 -P assets/story/places/shellport/blender/build_plants.py -- \
      --out assets/story/places/shellport [--only sycamore,hemlock] [--blend-dir <scratch>]

Each is a tree kind in place.gd's "trees" (a res:// model: drawn by ModelRows, one MultiMesh per
model; it blocks at its trunk unless told not to), its origin at the trunk's foot. Every plant is one
mesh of leaf cards and round limbs that show tiles of one picture (paint/plants.png, build_paint.py;
shell_kit.py's CELLS and BARKS), drawn by the game's leaf shader (shell_plant_import.gd sets it). The
cards' normals point out from their puff and from the whole crown, so a crown is lit as one soft
shape; vertex colour red is how far up and out a corner is (0 deep in the shade, 1 on the sunny tops).
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shell_kit as kit  # noqa: E402

UP = Vector((0.0, 0.0, 1.0))
GOLDEN = 2.39996
TILE = 256.0 / kit.SHEET
## Pixels of bark to a metre of limb.
BARK_TEXEL = 130.0


class Plant:
    """One plant's mesh, in Blender axes (z up, south is -y)."""

    def __init__(self, name: str, seed: int) -> None:
        self.name = name
        self.rng = random.Random(seed)
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.colour = self.bm.loops.layers.float_color.new("Color")
        self.normals: list = []
        self.place = Matrix()

    def put(self, x: float, south: float, turn: float = 0.0, size: float = 1.0) -> None:
        """What is modelled next stands at Godot (x, south), turned `turn` degrees, `size` times as big: a
        thicket is many plants in one mesh."""
        self.place = Matrix.Translation(kit.at(x, 0.0, south)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4)

    def _face(self, verts: list, uvs: list, suns: list) -> None:
        f = self.bm.faces.new(verts)
        f.smooth = True
        for loop, (u, v), s in zip(f.loops, uvs, suns):
            loop[self.uv].uv = (u, 1.0 - v)
            s = max(0.0, min(1.0, s))
            loop[self.colour] = (s, s, s, 1.0)

    def _vert(self, at: Vector, normal: Vector):
        self.normals.append((self.place.to_3x3() @ normal).normalized())
        return self.bm.verts.new(self.place @ at)

    def limb(self, path: list, radii: list, bark: str, sides: int = 6, sun: tuple = (0.45, 0.8)) -> None:
        """A round limb along `path`, `radii` at each point, in the bark row `bark`; `sun` at its foot and its end."""
        top, tall = kit.BARKS[bark]
        gone = [0.0]
        for a, b in zip(path, path[1:]):
            gone.append(gone[-1] + (b - a).length)
        shift = self.rng.uniform(0.0, max(1.0 - gone[-1] * BARK_TEXEL / kit.SHEET, 0.0))
        side = Vector((1.0, 0.0, 0.0))
        rings = []
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            side = (side - d * side.dot(d)).normalized()
            other = d.cross(side)
            ring = []
            for k in range(sides + 1):
                a = k * math.tau / sides
                out = side * math.cos(a) + other * math.sin(a)
                ring.append(self._vert(p + out * radii[i], out))
            rings.append(ring)
        for i in range(len(path) - 1):
            for k in range(sides):
                # Up one half of the row and down the other, so the seam meets itself.
                rows = [(top + 2 + (tall - 4) * (1.0 - abs(1.0 - 2.0 * j / sides))) / kit.SHEET for j in (k, k + 1)]
                u = [min(shift + g * BARK_TEXEL / kit.SHEET, 0.999) for g in (gone[i], gone[i + 1])]
                s = [sun[0] + (sun[1] - sun[0]) * g / max(gone[-1], 1e-4) for g in (gone[i], gone[i + 1])]
                self._face([rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k]],
                           [(u[0], rows[0]), (u[0], rows[1]), (u[1], rows[1]), (u[1], rows[0])], [s[0], s[0], s[1], s[1]])

    def card(self, middle: Vector, face: Vector, up: Vector, size: tuple, tile: str, light) -> None:
        """A flat leaf card round `middle`, facing `face`, its picture's top toward `up`; `light(corner)`
        gives a corner's (normal, sun)."""
        face = face.normalized()
        y = (up - face * up.dot(face)).normalized()
        x = y.cross(face)
        if self.rng.random() < 0.5:
            flip = True
        else:
            flip = False
        corners = [middle - x * size[0] / 2 - y * size[1] / 2, middle + x * size[0] / 2 - y * size[1] / 2,
                   middle + x * size[0] / 2 + y * size[1] / 2, middle - x * size[0] / 2 + y * size[1] / 2]
        lit = [light(c) for c in corners]
        self._face([self._vert(c, n) for c, (n, _s) in zip(corners, lit)], self._tile(tile, ((0, 1), (1, 1), (1, 0), (0, 0)), flip),
                   [s for _n, s in lit])

    @staticmethod
    def _tile(tile: str, spots: tuple, flip: bool = False) -> list:
        col, row = kit.CELLS[tile]
        edge = 0.006
        return [((col + edge + (1.0 - u if flip else u) * (1.0 - 2.0 * edge)) * TILE, (row + edge + v * (1.0 - 2.0 * edge)) * TILE) for u, v in spots]

    def strip(self, path: list, across: Vector, width: float, tile: str, suns: tuple, lift: Vector = UP, share: float = 1.0) -> None:
        """A long card bent along `path` (a bough, a frond): the tile's foot at its start, its top at the end;
        `across` its side direction, `share` how much of the tile's width it shows."""
        n = len(path) - 1
        flip = self.rng.random() < 0.5
        rows = []
        for i, p in enumerate(path):
            d = (path[min(i + 1, n)] - path[max(i - 1, 0)]).normalized()
            normal = across.cross(d)
            if normal.z < 0:
                normal = -normal
            normal = normal * 0.6 + lift * 0.4 + d * 0.35 * i / n
            rows.append([self._vert(p + across * width * s / 2, normal + across * s * 0.45) for s in (-1, 1)])
        for i in range(n):
            t0, t1 = 1.0 - i / n, 1.0 - (i + 1) / n
            low, high = 0.5 - share / 2, 0.5 + share / 2
            s0, s1 = (suns[0] + (suns[1] - suns[0]) * j / n for j in (i, i + 1))
            self._face([rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]],
                       self._tile(tile, ((low, t0), (high, t0), (high, t1), (low, t1)), flip), [s0, s0, s1, s1])

    def heart(self, middle: Vector, half: tuple, tile: str, sun: float = 0.0) -> None:
        """The closed dark inside of a crown, so no sky shows through between its cards."""
        made = bmesh.new()
        bmesh.ops.create_icosphere(made, subdivisions=1, radius=1.0)
        verts = [self._vert(middle + Vector((v.co.x * half[0], v.co.y * half[1], v.co.z * half[2])), v.co.copy()) for v in made.verts]
        made.verts.index_update()
        for f in made.faces:
            self._face([verts[v.index] for v in f.verts], self._tile(tile, ((0.4, 0.55), (0.6, 0.55), (0.5, 0.4))), [sun] * 3)
        made.free()

    def crown(self, puffs: list, cards: int, size: float, tiles: list, low: float = -0.35, tilt: float = 0.15) -> None:
        """Leaf cards over rounded puffs ([middle, radius]): from each puff's top down to `low` of its
        radius, upright, facing out; more light on the tops and the south side (the camera's)."""
        middle = sum((c for c, _r in puffs), Vector()) / len(puffs)
        floor = min(c.z - r for c, r in puffs)
        roof = max(c.z + r for c, r in puffs)
        for centre, r in puffs:
            turn = self.rng.uniform(0.0, math.tau)

            def light(p: Vector) -> tuple:
                own = (p - centre).normalized()
                whole = p - middle
                sun = -0.1 + 0.6 * (own.z * 0.5 + 0.5) + 0.6 * (p.z - floor) / (roof - floor)
                return own * 0.7 + Vector((whole.x, whole.y, whole.z * 1.2)).normalized() * 0.45 + UP * 0.18, sun

            for k in range(cards):
                z = 1.0 - (1.0 - low) * (k + 0.35) / cards
                a = turn + k * GOLDEN
                flat = math.sqrt(max(1.0 - z * z, 0.0))
                d = Vector((flat * math.cos(a), flat * math.sin(a), z))
                p = centre + d * r * self.rng.uniform(0.66, 0.92)
                face = d + Vector((self.rng.uniform(-0.25, 0.25), self.rng.uniform(-0.25, 0.25) - 0.25, tilt))
                spin = self.rng.uniform(-0.5, 0.5)
                up = Vector((math.sin(spin), 0.45 * math.cos(spin), math.cos(spin)))
                s = size * self.rng.uniform(0.85, 1.15) * r
                self.card(p, face, up, (s, s), tiles[self.rng.randrange(len(tiles))], light)

    def finish(self) -> bpy.types.Object:
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(kit.material(kit.PALETTE))
        me.color_attributes.active_color = me.color_attributes["Color"]
        me.normals_split_custom_set_from_vertices(self.normals)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        return ob


def bent(a: Vector, b: Vector, steps: int, bow: Vector) -> list:
    """Points from `a` to `b`, bowed out by `bow` in the middle."""
    return [a.lerp(b, i / steps) + bow * math.sin(math.pi * i / steps) for i in range(steps + 1)]


def taper(a: float, b: float, steps: int) -> list:
    return [a + (b - a) * i / steps for i in range(steps + 1)]


# ===================================================================== broad-leaved trees
def _roots(p: Plant, bark: str, thick: float, count: int) -> None:
    for k in range(count):
        a = k * math.tau / count + p.rng.uniform(-0.3, 0.3)
        out = Vector((math.cos(a), math.sin(a), 0.0))
        p.limb([out * thick * 0.4 + UP * thick * 1.6, out * thick * 1.3 + UP * thick * 0.4, out * thick * 2.5 - UP * 0.08],
               [thick * 0.5, thick * 0.36, thick * 0.12], bark, sides=4, sun=(0.4, 0.2))


def _sycamore(name: str, seed: int, fork: Vector, puffs: list) -> list:
    p = Plant(name, seed)
    foot = Vector((0.0, 0.0, -0.1))
    p.limb(bent(foot, fork, 5, Vector((-0.12, 0.06, 0.0))), [0.36, 0.28, 0.25, 0.23, 0.21, 0.19], "sycamore", sides=7, sun=(0.45, 0.6))
    _roots(p, "sycamore", 0.26, 3)
    for centre, r in puffs:
        end = centre + UP * r * 0.25
        start = fork - UP * p.rng.uniform(0.05, 0.4)
        bow = Vector((end.x - start.x, end.y - start.y, 0.0)) * 0.12 - UP * 0.15
        p.limb(bent(start, end, 2, bow), [0.15, 0.1, 0.03], "sycamore", sides=4, sun=(0.55, 0.5))
    middle = sum((c for c, _r in puffs), Vector()) / len(puffs)
    p.heart(middle, (1.25, 1.15, 0.7), "sycamore-a")
    p.crown(puffs, 12, 1.34, ["sycamore-a", "sycamore-b"])
    return [p.finish()]


def sycamore() -> list:
    """A sycamore about 7 m tall: a mottled white trunk that forks at 2.9 m into pale limbs, each into its
    own rounded puff of broad leaves with gaps of sky between, the highest in the middle."""
    return _sycamore("Sycamore", 3, Vector((0.2, -0.1, 2.9)), [
        (Vector((0.15, 0.15, 5.75)), 1.25), (Vector((1.45, -0.5, 4.75)), 1.1), (Vector((-1.35, -0.35, 4.95)), 1.12),
        (Vector((0.35, 1.45, 4.8)), 1.05), (Vector((0.05, -1.45, 4.2)), 0.95), (Vector((-1.0, 1.1, 4.2)), 0.8)])


def sycamore_lean() -> list:
    """A river sycamore leaning out over the water (to the east, a little south, as modelled: turn
    it to aim the crown), wider and lower, its crown thrown to one side."""
    return _sycamore("SycamoreLean", 13, Vector((1.3, -0.5, 2.6)), [
        (Vector((2.0, -0.5, 4.9)), 1.2), (Vector((3.3, -1.0, 4.1)), 1.08), (Vector((0.6, 0.1, 4.5)), 1.05),
        (Vector((1.9, 1.0, 4.2)), 1.0), (Vector((1.8, -2.0, 3.8)), 0.92)])


def river_birch() -> list:
    """A river birch about 5.5 m tall: three thin leaning trunks of peeling cream-pink bark, airy
    puffs of small light leaves up them."""
    p = Plant("RiverBirch", 4)
    puffs = []
    for a, lean, high in ((0.3, 1.0, 4.7), (2.4, 0.85, 5.0), (4.3, 1.1, 4.4)):
        out = Vector((math.cos(a), math.sin(a), 0.0))
        top = out * lean + UP * high
        p.limb(bent(out * 0.12 - UP * 0.08, top, 5, -out * 0.22), taper(0.1, 0.03, 5), "birch", sides=6, sun=(0.5, 0.85))
        puffs.append((top + UP * 0.1, 0.8))
        turned = Vector((math.cos(a + 0.9), math.sin(a + 0.9), 0.0))
        puffs.append((out * lean * 0.75 + turned * 0.75 + UP * (high - 1.25), 0.68))
        p.limb([out * lean * 0.6 + UP * (high - 2.0), out * lean * 0.75 + turned * 0.6 + UP * (high - 1.2)], [0.04, 0.015], "birch", sides=4)
    p.crown(puffs, 12, 1.4, ["birch"], low=-0.6)
    return [p.finish()]


# ===================================================================== hemlocks
def _hemlock(name: str, seed: int, height: float, tiers: int, wide: float) -> list:
    p = Plant(name, seed)
    p.limb(bent(Vector((0, 0, -0.1)), Vector((0.05, 0.0, height * 0.94)), 4, Vector((0.05, 0.03, 0.0))), taper(0.19, 0.02, 4), "hemlock", sides=6, sun=(0.3, 0.5))
    _roots(p, "hemlock", 0.17, 3)
    for t in range(tiers):
        k = t / (tiers - 1)
        y = height * (0.17 + 0.75 * k)
        reach = height * wide * (1.0 - k) ** 0.8 + height * 0.055
        count = max(3, round(7 - 4 * k))
        a0 = t * 1.1 + p.rng.uniform(-0.2, 0.2)
        for s in range(count):
            a = a0 + s * math.tau / count + p.rng.uniform(-0.14, 0.14)
            r = reach * p.rng.uniform(0.84, 1.12)
            out = Vector((math.cos(a), math.sin(a), 0.0))
            y0 = y + p.rng.uniform(-0.08, 0.08)
            # Out and a little up, then hanging down at the tip.
            path = [out * 0.04 + UP * (y0 + 0.02 * r), out * r * 0.55 + UP * (y0 + 0.05 * r), out * r + UP * (y0 - r * (0.24 + 0.1 * (1 - k)))]
            tip = 0.62 + 0.42 * k
            p.strip(path, Vector((-out.y, out.x, 0.0)), r * (0.98 + 0.25 * k), "bough-a" if s % 2 else "bough-b", (0.05 + 0.25 * k, tip))
    # The leader, bent over at its top as a hemlock's is.
    top = height * 0.9
    p.strip([Vector((0.02, 0, top)), Vector((0.08, 0.0, top + height * 0.1)), Vector((0.32, -0.05, top + height * 0.13))], Vector((0.0, 1.0, 0.0)), 0.42, "bough-a", (0.7, 1.0))
    p.strip([Vector((0.02, 0, top)), Vector((0.08, 0.0, top + height * 0.1)), Vector((0.3, 0.0, top + height * 0.12))], Vector((0.75, 0.66, 0.0)).normalized(), 0.36, "bough-b", (0.7, 1.0))
    return [p.finish()]


def hemlock() -> list:
    """A hemlock about 7.5 m tall: tiers of feathery boughs that hang at their tips (dark blue-green,
    light new growth) and the bent leader at its top."""
    return _hemlock("Hemlock", 5, 7.5, 8, 0.27)


def hemlock_young() -> list:
    """A young hemlock about 4.5 m tall, fuller for its size, for the gorge's understorey."""
    return _hemlock("HemlockYoung", 15, 4.5, 6, 0.32)


# ===================================================================== shrubs and small plants
def _bush(p: Plant, flowers: str, lift: float = 0.0) -> None:
    if lift:
        # On a bank: leaves reach down over its top so no gap shows.
        skirt = [(Vector((0.55 * math.cos(a), 0.55 * math.sin(a), lift + 0.12)), 0.42) for a in (0.4, 2.5, 4.6)]
        p.crown(skirt, 5, 1.7, ["rhodo"], low=-0.2)
    p.heart(UP * (lift + 0.45), (0.6, 0.56, 0.42), "rhodo")
    puffs = [(Vector((-0.25, 0.12, lift + 0.66)), 0.56), (Vector((0.36, 0.0, lift + 0.6)), 0.5), (Vector((0.0, -0.36, lift + 0.44)), 0.5)]
    p.crown(puffs, 7, 1.55, ["rhodo"], low=-0.45)
    # Heads of blossom over the leaves, on the tops and the sunny side.
    middle = UP * (lift + 0.4)
    for k in range(8):
        a = k * GOLDEN + 0.4
        z = 0.95 - 0.09 * k
        d = Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a) - 0.12, z)).normalized()
        at = middle + Vector((d.x * 0.86, d.y * 0.82, d.z * 0.8))
        s = p.rng.uniform(0.62, 0.8)
        # Every head looks up, where it is seen from (a bush may be turned any way): edge on it would be a sliver.
        p.card(at, d * 0.5 + UP * 0.95, Vector((p.rng.uniform(-0.6, 0.6), 0.5, 1.0)), (s, s), flowers,
               lambda c: ((c - middle).normalized() + UP * 0.2, 0.55 + 0.5 * (c.z - lift) / 1.2))


def rhododendron() -> list:
    """A rhododendron about 1.7 m round: long dark leaves with heads of pink blossom."""
    p = Plant("Rhododendron", 6)
    _bush(p, "pink")
    return [p.finish()]


def laurel() -> list:
    """A mountain laurel: as the rhododendron, its blossom white."""
    p = Plant("Laurel", 7)
    _bush(p, "white")
    return [p.finish()]


def fern_clump() -> list:
    """A clump of arching fern fronds, about 1.1 m across, for the cliffs' feet and the banks."""
    p = Plant("FernClump", 8)
    for k in range(9):
        a = k * GOLDEN
        out = Vector((math.cos(a), math.sin(a), 0.0))
        long = p.rng.uniform(0.5, 0.68)
        high = 0.48 if k > 5 else 0.3
        path = [Vector((0, 0, -0.02)), out * long * 0.42 + UP * high, out * long * (0.85 if k > 5 else 1.0) + UP * (high * 0.72)]
        p.strip(path, Vector((-out.y, out.x, 0.0)), 0.36, "fern", (0.15, 1.0), share=0.72)
    return [p.finish()]


def cattails() -> list:
    """Cattails at a river's edge: long bending blades and brown heads, 1.4 m tall."""
    p = Plant("Cattails", 9)
    for k in range(4):
        a = k * math.pi / 4 + 0.2
        side = Vector((math.cos(a), math.sin(a), 0.0))
        off = Vector((-side.y, side.x, 0.0)) * p.rng.uniform(-0.14, 0.14)
        high = p.rng.uniform(1.15, 1.45)
        middle = Vector((0, 0, 0.5))
        p.card(off + UP * (high / 2 - 0.05), Vector((-side.y, side.x, 0.0)) * (1 if side.x > 0 else -1), UP, (high * 0.95, high), "reeds",
               lambda c: ((c - middle).normalized() * 0.5 + UP * 0.8, 0.1 + 0.75 * c.z))
    return [p.finish()]


def _tuft(name: str, seed: int, tile: str, cards: int, size: float) -> list:
    p = Plant(name, seed)
    for k in range(cards):
        a = k * GOLDEN + 0.3
        at = Vector((math.cos(a), math.sin(a), 0.0)) * 0.34 * math.sqrt(k / cards)
        # Leaning back a little, toward the camera's high eye, and turned only a little from it.
        face = Vector((math.sin((k - cards / 2) * 0.55), -1.0, 0.38))
        s = size * p.rng.uniform(0.82, 1.12)
        p.card(at + UP * s * 0.42, face, UP, (s, s), tile, lambda c: (UP + Vector((c.x, c.y, 0.0)) * 0.3, 0.12 + 0.95 * c.z / size))
    return [p.finish()]


def meadow() -> list:
    """A clump of meadow flowers 0.9 m tall: long grass, purple joe-pye weed, yellow daisies."""
    return _tuft("Meadow", 21, "meadow", 4, 0.95)


def tuft() -> list:
    """A tuft of long grass 0.6 m tall, for walls' feet, banks and the gorge's meadow."""
    return _tuft("Tuft", 22, "tuft", 4, 0.66)


# ===================================================================== plants no one walks among: thickets of many in a mesh
def bank_plants() -> list:
    """The rhododendrons and laurels on the town's two earth banks (their feet 1.2 m up; x +-16, z -15 to 14)
    and along the Tide River's far side, in the place's metres (stands at (0, 0)): each bush its own shape. A mesh
    for each stretch, so a view draws only those it sees; they cast no shadow (shell_plant_import.gd)."""
    out = []
    for side in (-1, 1):
        for part, first, last in (("North", 0, 9), ("South", 9, 18)):
            p = Plant("Banks%s%s" % ("West" if side < 0 else "East", part), 60 + side * 7 + first)
            for k in range(first, last):
                p.put(side * (15.95 + 0.1 * (k % 2)), -15.0 + 1.7 * k, 47.0 * k, 1.05 + 0.06 * (k % 3))
                _bush(p, "white" if k % 3 == 2 else "pink", 1.2 / (1.05 + 0.06 * (k % 3)))
            out.append(p.finish())
    p = Plant("FarBank", 91)
    for k in range(20):
        x = -35.0 + 3.6 * k
        if abs(x) > 5.0:
            p.put(x, 29.2 + 0.5 * math.sin(k * 2.3), 61.0 * k, 1.2 + 0.1 * (k % 3))
            _bush(p, "white" if k % 4 == 3 else "pink")
    out.append(p.finish())
    return out


## The blocks of forest round the place: {stretch: [(x, z, turn)]}, each about 9 m square.
FOREST = {
    "WestNorth": [
        (-26.0, -62.8, 0.0), (-27.12, -54.18, 83.0), (-24.51, -46.03, 166.0), (-26.87, -36.37, 249.0),
        (-36.44, -63.22, 27.0), (-33.73, -43.91, 110.0),
    ],
    "WestSouth": [
        (-26.33, -25.44, 332.0), (-24.69, -15.33, 55.0), (-27.42, -6.94, 138.0), (-25.43, 1.36, 221.0),
        (-25.35, 11.33, 304.0), (-35.25, -26.19, 193.0), (-35.94, -8.19, 276.0), (-33.5, 11.56, 359.0),
    ],
    "EastNorth": [
        (27.06, -63.04, 82.0), (26.09, -53.55, 165.0), (24.83, -45.44, 248.0), (27.48, -36.69, 331.0),
        (35.73, -63.93, 109.0), (33.54, -43.83, 192.0),
    ],
    "EastSouth": [
        (25.2, -26.19, 54.0), (25.58, -15.41, 137.0), (27.35, -6.22, 220.0), (24.62, 1.83, 303.0),
        (26.49, 10.86, 26.0), (36.22, -25.44, 275.0), (34.84, -7.87, 358.0), (34.0, 10.97, 81.0),
    ],
    "North": [
        (-14.0, -67.49, 202.0), (-5.0, -64.56, 175.0), (4.0, -67.14, 148.0), (13.0, -65.37, 121.0),
    ],
    "South": [
        (-30.0, 38.98, 210.0), (-20.0, 35.17, 20.0), (-10.0, 38.09, 190.0), (10.0, 35.91, 170.0),
        (20.0, 38.83, 340.0), (30.0, 35.02, 150.0),
    ],
}


## The long west and east stretches part here (z): a view of the trail then leaves out the forest beside the town.
FOREST_CUT = -11.0


def valley_forest() -> list:
    """The valley's forest past the place's edges, in the place's metres (stands at (0, 0)): hemlocks of mixed
    heights and round sycamore crowns, of few big cards, seen from afar. A mesh for each stretch; no shadows."""
    out = []
    for zone, blocks in FOREST.items():
        p = Plant("Forest" + zone, 100 + len(zone) + len(blocks))
        north, south = p, None
        if zone in ("WestSouth", "EastSouth"):
            # The same trees as in one stretch: both halves draw from the one row of random numbers.
            south = Plant("Forest" + zone.replace("South", "Town"), 0)
            south.rng = north.rng
        for x, z, turn in blocks:
            p = south if south is not None and z > FOREST_CUT else north
            spots: list = []
            while len(spots) < 8:
                at = (p.rng.uniform(-4.3, 4.3), p.rng.uniform(-4.3, 4.3))
                if all(math.dist(at, other) > 2.3 for other in spots):
                    spots.append(at)
            for k, (dx, dz) in enumerate(spots):
                p.put(x + dx, z + dz, turn + 40.0 * k)
                if k < 6:
                    _far_hemlock(p, p.rng.uniform(5.5, 9.5))
                else:
                    high = p.rng.uniform(3.9, 5.0)
                    p.crown([(UP * high, 2.0)], 10, 1.15, ["sycamore-a", "sycamore-b"], low=-0.3)
        out.extend(half.finish() for half in (north, south) if half is not None)
    return out


def _far_hemlock(p: Plant, h: float) -> None:
    for t in range(4):
        share = t / 3
        y = h * (0.09 + 0.7 * share)
        r = h * 0.27 * (1.0 - share) + h * 0.1
        count = 4 if t < 3 else 3
        for s in range(count):
            a = t * 0.8 + s * math.tau / count
            out = Vector((math.cos(a), math.sin(a), 0.0))
            p.strip([UP * (y + r * 0.8), out * r + UP * (y - r * 0.2)], Vector((-out.y, out.x, 0.0)), r * 1.5,
                    "bough-a" if s % 2 else "bough-b", (0.1 + 0.4 * share, 0.6 + 0.4 * share))


kit.run({
    "sycamore": sycamore, "sycamore-lean": sycamore_lean, "river-birch": river_birch, "hemlock": hemlock,
    "hemlock-young": hemlock_young, "rhododendron": rhododendron, "laurel": laurel, "fern-clump": fern_clump,
    "cattails": cattails, "meadow": meadow, "tuft": tuft,
}, "plants")
kit.run({"bank-plants": bank_plants, "valley-forest": valley_forest}, "landmarks")
