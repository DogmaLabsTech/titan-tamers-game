"""Trees and bushes made of leaf cards: one plant is one mesh of painted cards and round limbs that show tiles of one
picture (a Sheet), drawn by the game's leaf shader (look_leaves.gdshaderinc). Shared by Shellport's builder
(assets/story/places/shellport/blender/build_plants.py) and the other towns' (build_trees.py here).

Run only inside headless Blender. The cards' normals point out from their puff and from the whole crown, so a crown is lit
as one soft shape. Each corner carries how sunny it is (0 deep in the shade, 1 on the sunny tops): in all three colour
channels when the plant has no `tint` (the picture holds its colours), or in the alpha, with the tint in the colour
(look_leaves_tinted.gdshader), so one neutral picture serves every kind of tree.
"""

import math
import random
from typing import NamedTuple

import bmesh
import bpy
from mathutils import Matrix, Vector

UP = Vector((0.0, 0.0, 1.0))
GOLDEN = 2.39996


class Sheet(NamedTuple):
    """A square picture of `size` pixels: {tile: (column, row)} of its `tile` px tiles, {bark: (top row, height)}, the
    pixels of bark to a metre of limb, and the function that gives the material that shows it."""

    size: float
    tile: float
    cells: dict
    barks: dict
    texel: float
    material: object


class Plant:
    """One plant's mesh, in Blender axes (z up, south is -y). A builder gives its picture (`sheet`); `tint` (linear RGB)
    colours what is modelled next."""

    sheet: Sheet
    tint: tuple | None = None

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
        self.place = Matrix.Translation(Vector((x, -south, 0.0))) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4)

    def _face(self, verts: list, uvs: list, suns: list) -> None:
        f = self.bm.faces.new(verts)
        f.smooth = True
        for loop, (u, v), s in zip(f.loops, uvs, suns):
            loop[self.uv].uv = (u, 1.0 - v)
            s = max(0.0, min(1.0, s))
            loop[self.colour] = (s, s, s, 1.0) if self.tint is None else (*self.tint, s)

    def _vert(self, at: Vector, normal: Vector):
        self.normals.append((self.place.to_3x3() @ normal).normalized())
        return self.bm.verts.new(self.place @ at)

    def limb(self, path: list, radii: list, bark: str, sides: int = 6, sun: tuple = (0.45, 0.8)) -> None:
        """A round limb along `path`, `radii` at each point, in the bark row `bark`; `sun` at its foot and its end."""
        top, tall = self.sheet.barks[bark]
        texel, side_px = self.sheet.texel, self.sheet.size
        gone = [0.0]
        for a, b in zip(path, path[1:]):
            gone.append(gone[-1] + (b - a).length)
        shift = self.rng.uniform(0.0, max(1.0 - gone[-1] * texel / side_px, 0.0))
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
                rows = [(top + 2 + (tall - 4) * (1.0 - abs(1.0 - 2.0 * j / sides))) / side_px for j in (k, k + 1)]
                u = [min(shift + g * texel / side_px, 0.999) for g in (gone[i], gone[i + 1])]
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

    def _tile(self, tile: str, spots: tuple, flip: bool = False) -> list:
        col, row = self.sheet.cells[tile]
        wide = self.sheet.tile / self.sheet.size
        edge = 0.006
        return [((col + edge + (1.0 - u if flip else u) * (1.0 - 2.0 * edge)) * wide, (row + edge + v * (1.0 - 2.0 * edge)) * wide) for u, v in spots]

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
        me.materials.append(self.sheet.material())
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
