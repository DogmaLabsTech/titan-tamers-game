"""What every town's buildings are built from: painted walls, thick roofs, framed windows that light up at night, turned
posts, plants, and a baked picture of the soft shade in their corners. Used by the build_*_houses.py scripts.

Run only inside Blender's Python (headless, or bpy as a package). Positions and sizes are Godot's (x, up, south).

A building is one House: parts are added to it with a colour (sRGB hex) and a `paint`, the band of the painted sheet
(house_paint.py) they are drawn with. Walls, roofs and stone run on over a band that tiles; boards take one that is one
board across. House.export() then
- joins it all into one mesh (and "Door", its origin on the hinge) with at most three materials: "Palette" (the trim
  sheet tinted by vertex colour), "Glow" (window panes; DayCycle lights them) and "Leaves" (cut-out leaf cards),
- lays a second UV over everything and bakes how open each spot is to the sky into <name>-light.png: crease shade under
  eaves, sills and boards, a little green bounce at the foot, broad soft patches of tone. The game multiplies it over the
  paint (scripts/story/house_import.gd), so it costs one picture and nothing else at run time,
- bakes the light its windows and lanterns throw on it at night into <name>-night.png, which comes on with the lamps.

Vertex colours hold sRGB values, as every town piece's do. Every random choice comes from the House's seed.
"""

import math
import os
import random

import bpy  # first: as a package it brings bmesh and mathutils
import bmesh
import numpy as np
from mathutils import Matrix, Vector

from house_paint import BANDS, LEAF, LEAVES, PANES, SIZE, TEXEL, TILES

PALETTE, GLOW, LEAVES_SLOT, GLASS = 0, 1, 2, 3
## Only for a building with a fire in it: glowing coals in their vertex colours, and firelight added to what is behind it at night.
EMBER, BEAM = 4, 5
## "Glass" is see-through (a glasshouse's panes): seen from both sides, no part of the baked light.
MATERIALS = ["Palette", "Glow", "Leaves", "Glass", "Glow-ember", "Beam"]
BODY, DOOR = 0, 1
UP = Vector((0.0, 0.0, 1.0))
## Neighbouring faces that meet at less than this are shaded as one round surface (a bevel's corners are 45).
SOFT = 52.0
LIGHT_SIZE = 1024
WHITE = "f7f3ea"
HALL = "1a1412"
## The one light a furnished room inside a house gets, by day and at night (0 to 1).
INDOOR_LIGHT = (0.93, 0.07)
## The lamplight's colour on the walls (house_import.LAMPLIGHT, linear): what a night picture in full colour is lit with.
LAMPLIGHT = (1.0, 0.507, 0.119)
## A building with neon keeps a strip of flat colours along the top of its two baked pictures, this much of their height.
NEON_STRIP = 24 / 1024
## A neon tube shines in a deeper colour than its hex: the tonemap makes bright light pale (DayCycle.GLOW_DEPTH does the same).
NEON_DEPTH = 1.5
## How much brighter than a lit wall it shines, to make its halo: house_import.NEON_GAIN (the walls in the picture are
## darkened by as much, so they stay as they are).
NEON_GAIN = 1.8


def at(x: float, up: float, south: float) -> Vector:
    """A Godot point (x, up, south) in Blender's axes."""
    return Vector((x, -south, up))


def colour(code: str) -> tuple:
    return tuple(int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def shade(code: str, by: float) -> str:
    """`code` lighter (by > 1) or darker."""
    return "".join("%02x" % max(0, min(255, round(int(code[i:i + 2], 16) * by))) for i in (0, 2, 4))


class House:
    def __init__(self, name: str, seed: int = 0) -> None:
        self.name = name
        self.rng = random.Random(seed)
        self.part = BODY
        self.points: list = []      # corner positions
        self.normals: list = []
        self.uvs: list = []
        self.colours: list = []
        self.faces: list = []       # corners per face
        self.slots: list = []
        self.owners: list = []
        self._moves: list = []
        self.lamps: list = []       # (where, how strong): lanterns, for the light baked on the walls at night
        self.indoors = False        # while True, parts are the furnished room inside, seen only when the house is cut away
        self.hidden: list = []      # per face: it is indoors
        self.neons: list = []       # what each face shines at night by itself: (its colour, how much it throws), or None
        self._neon = None

    # ------------------------------------------------------------ putting parts in
    def add(self, bm: bmesh.types.BMesh, code: str, paint: str = "plain", slot: int = PALETTE, up: Vector = UP,
            origin: float = 0.0, soft: float = SOFT, along: Vector | None = None, uv=None, ends: str = "plain",
            colours=None) -> None:
        """Takes a part's faces. `paint`: its band. On a band that tiles, `up` is the way the band's rows climb and
        `origin` how far along it a row starts; the faces that look along `up` (a wall's top) take the band `ends`. On a
        one-board band the grain runs along the part's longest side, or `along`. `uv(face, corner)` lays it by hand."""
        tiles = slot == PALETTE and uv is None and paint in TILES
        if tiles:
            tall = BANDS[paint][1] / TEXEL
            rows = [v.co.dot(up) for v in bm.verts]
            for k in range(math.floor((min(rows) - origin) / tall) + 1, math.ceil((max(rows) - origin) / tall)):
                bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=up * (origin + k * tall), plane_no=up, dist=1e-5)
        bm.normal_update()
        if along is None and uv is None:
            along = self._longest(bm)
        shift = self.rng.random()
        row_shift: dict = {}
        limit = math.cos(math.radians(soft))
        areas = {f: f.calc_area() for f in bm.faces}
        tint = colour(code)
        for f in bm.faces:
            n = f.normal
            lay = uv
            if lay is None:
                lay = self._tiled(f, paint, up, origin, shift, row_shift, ends, along) if tiles else self._board(f, paint, along, shift)
            edgewise = False
            if uv is not None and slot == PALETTE:
                q = [lay(f, loop) for loop in f.loops]
                edgewise = abs(sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))) < 1e-7
            for loop in f.loops:
                total = Vector()
                for g in loop.vert.link_faces:
                    if g.normal.dot(n) >= limit:
                        total += g.normal * areas[g]
                self.points.append(self._moved(loop.vert.co))
                self.normals.append(self._turned(total.normalized() if total.length > 1e-9 else n))
                spot = lay(f, loop) if uv is not None else lay(loop.vert.co)
                if edgewise:                      # a side laid by hand on no width at all would get no way up: a hair of it
                    p = loop.vert.co
                    spot = (spot[0] + p.y * 0.004, spot[1] + p.y * 0.004 - p.x * 0.002)
                self.uvs.append(spot)
                self.colours.append(tint if colours is None else colours(loop.vert.co))
            self.faces.append(len(f.loops))
            self.slots.append(slot)
            self.owners.append(self.part)
            self.hidden.append(self.indoors)
            self.neons.append(self._neon if slot == PALETTE else None)
        bm.free()

    @staticmethod
    def _longest(bm: bmesh.types.BMesh) -> Vector:
        lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
        hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
        size = hi - lo
        axis = Vector()
        axis[max(range(3), key=lambda i: size[i])] = 1.0
        return axis

    def _tiled(self, f, paint: str, up: Vector, origin: float, shift: float, row_shift: dict, ends: str, along: Vector):
        n = f.normal
        climb = up - n * up.dot(n)
        if climb.length < 0.35:
            return self._board(f, ends, along, shift)
        climb.normalize()
        side = climb.cross(n)
        top, tall = BANDS[paint]
        high = tall / TEXEL
        slope = 1.0 / max(climb.dot(up), 0.35)
        row = math.floor((f.calc_center_median().dot(up) - origin) / high)
        slide = row_shift.setdefault(row, _step(paint, shift, self.rng))
        base = origin + row * high

        def lay(p: Vector) -> tuple:
            down = 1.0 - min(max((p.dot(up) - base) / high, 0.0), 1.0)
            return (p.dot(side) * TEXEL / SIZE + slide, 1.0 - (top + down * tall) / SIZE)
        return lay

    def _board(self, f, paint: str, along: Vector, shift: float):
        n = f.normal
        run = along - n * along.dot(n)
        if run.length < 0.35:                     # the board's own end
            run = n.orthogonal()
        run.normalize()
        across = n.cross(run)
        rows = [loop.vert.co.dot(across) for loop in f.loops]
        low, wide = min(rows), max(max(rows) - min(rows), 1e-6)
        if across.dot(UP) < -0.01:                # the painted board's light edge is its upper one
            across, low = -across, -max(rows)
        top, tall = BANDS[paint]
        # A narrow face takes only the band's middle, so its grain is not squeezed.
        part = min(1.0, max(wide * TEXEL * 1.5 / tall, 0.12)) if wide < 0.05 else 1.0
        slide = shift + self.rng.random() * 0.2

        def lay(p: Vector) -> tuple:
            t = 0.5 + (0.5 - (p.dot(across) - low) / wide) * part
            return (p.dot(run) * TEXEL / SIZE + slide, 1.0 - (top + 0.5 + t * (tall - 1)) / SIZE)
        return lay

    def _moved(self, p: Vector) -> Vector:
        for m in reversed(self._moves):
            p = m @ p
        return p.copy()

    def _turned(self, n: Vector) -> Vector:
        for m in reversed(self._moves):
            n = (m.to_3x3().inverted().transposed() @ n).normalized()
        return n.copy()

    def lamp(self, x: float, up: float, south: float, power: float = 1.0) -> None:
        """A lantern's light here, baked on the walls and the porch round it for the night."""
        self.lamps.append((self._moved(at(x, up, south)), power))

    class _Move:
        def __init__(self, house, m) -> None:
            self.house, self.m = house, m

        def __enter__(self) -> None:
            self.house._moves.append(self.m)

        def __exit__(self, *_a) -> None:
            self.house._moves.pop()

    class _Shine:
        def __init__(self, house, neon) -> None:
            self.house, self.neon = house, neon

        def __enter__(self) -> None:
            self.was, self.house._neon = self.house._neon, self.neon

        def __exit__(self, *_a) -> None:
            self.house._neon = self.was

    def neon(self, code: str, throw: float = 1.0) -> "_Shine":
        """`with h.neon("ff2a8c"):` the painted parts added inside (tubes, bulbs, letters) shine in this colour at night and
        throw it on the walls round them, `throw` strong (a big lit face needs less than a tube). No material and no draw of their own: the colour is baked into the night picture."""
        return self._Shine(self, (code, throw))

    def turned(self, degrees: float, x: float = 0.0, south: float = 0.0) -> "_Move":
        """`with h.turned(90, x, z):` parts added inside are turned about the up axis there; 90 turns south to east."""
        p = at(x, 0.0, south)
        return self._Move(self, Matrix.Translation(p) @ Matrix.Rotation(math.radians(degrees), 4, "Z") @ Matrix.Translation(-p))

    def moved(self, x: float, up: float, south: float, scale: float = 1.0) -> "_Move":
        return self._Move(self, Matrix.Translation(at(x, up, south)) @ Matrix.Scale(scale, 4))

    def tilted(self, degrees: float, pivot: tuple, axis: str = "x") -> "_Move":
        """About the x axis (positive: what is up leans north), or "z" (leans west)."""
        p = at(*pivot)
        r = Matrix.Rotation(math.radians(-degrees), 4, "X") if axis == "x" else Matrix.Rotation(math.radians(-degrees), 4, "Y")
        return self._Move(self, Matrix.Translation(p) @ r @ Matrix.Translation(-p))

    # ------------------------------------------------------------ simple shapes
    def span(self, x: tuple, y: tuple, z: tuple, code: str, paint: str = "trim", bevel: float = 0.0, drop: str = "", rounds: int = 1, **how) -> None:
        """A box from x[0] to x[1], y[0] to y[1] (up), z[0] to z[1] (south). `bevel` rounds its edges; `drop` leaves out
        sides nobody sees: any of n, s, e, w, t (top), b (bottom)."""
        bm = bmesh.new()
        size = (x[1] - x[0], z[1] - z[0], y[1] - y[0])
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*size, 1.0)))
        ways = {"n": (0, 1, 0), "s": (0, -1, 0), "e": (1, 0, 0), "w": (-1, 0, 0), "t": (0, 0, 1), "b": (0, 0, -1)}
        bm.normal_update()
        if bevel > 0.0:
            gone = [Vector(ways[d]) for d in drop]
            keep = [e for e in bm.edges if not any(f.normal.dot(g) > 0.9 for f in e.link_faces for g in gone)]
            # An edge between a dropped side and a kept one stays sharp: it lies against something.
            bmesh.ops.bevel(bm, geom=keep, offset=min(bevel, min(size) * 0.45), segments=rounds, affect="EDGES", clamp_overlap=True)
            bm.normal_update()
        if drop:
            gone = [Vector(ways[d]) for d in drop]
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(f.normal.dot(g) > 0.9 for g in gone)], context="FACES")
        bmesh.ops.translate(bm, vec=at((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2), verts=bm.verts)
        self.add(bm, code, paint, **how)

    def lathe(self, foot: tuple, profile: list, code: str, paint: str = "trim", sides: int = 10, axis: str = "up", soft: float = 60.0, **how) -> None:
        """A turned post, pot or knob: `profile` is [(radius, height)...] from `foot` along `axis` (up, south, east)."""
        bm = bmesh.new()
        rings = []
        for r, h in profile:
            if r < 1e-4:
                rings.append([bm.verts.new((0, 0, h))])
            else:
                rings.append([bm.verts.new((r * math.cos(2 * math.pi * (k + 0.5) / sides), r * math.sin(2 * math.pi * (k + 0.5) / sides), h)) for k in range(sides)])
        for a, b in zip(rings, rings[1:]):
            for k in range(sides):
                j = (k + 1) % sides
                corners = [a[k % len(a)], a[j % len(a)], b[j % len(b)], b[k % len(b)]]
                unique = list(dict.fromkeys(corners))
                if len(unique) >= 3:
                    bm.faces.new(unique)
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            if len(ring) > 2:
                bm.faces.new(list(reversed(ring)) if flip else ring)
        if axis == "south":
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
        elif axis == "east":
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(*foot), verts=bm.verts)
        way = {"up": Vector((0, 0, 1)), "south": Vector((0, -1, 0)), "east": Vector((1, 0, 0))}[axis]
        self.add(bm, code, paint, soft=soft, along=way, **how)

    def pole(self, foot: tuple, radius: float, high: float, code: str, paint: str = "trim", sides: int = 8, **how) -> None:
        self.lathe(foot, [(radius, 0.0), (radius, high)], code, paint, sides, **how)

    def ball(self, centre: tuple, radius: float, code: str, paint: str = "plain", sides: int = 8, squash: tuple = (1.0, 1.0, 1.0), **how) -> None:
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=sides, v_segments=max(sides // 2, 3), radius=radius)
        for v in bm.verts:
            v.co = Vector((v.co.x * squash[0], v.co.y * squash[2], v.co.z * squash[1])) + at(*centre)
        self.add(bm, code, paint, soft=80.0, **how)

    def rod(self, a: tuple, b: tuple, radius: float, code: str, paint: str = "plain", sides: int = 5, square: bool = False, wide: float = 0.0, **how) -> None:
        """A bar from Godot point a to b; `square`: a beam 2 * radius thick, `wide` * 2 across (radius when 0)."""
        pa, pb = at(*a), at(*b)
        way = pb - pa
        if way.length < 1e-5:
            return
        bm = bmesh.new()
        if square:
            side = way.cross(UP)
            side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
            top = side.cross(way).normalized()
            w = wide or radius
            rings = [[bm.verts.new(p + side * (w * i) + top * (radius * j)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (pa, pb)]
        else:
            side = way.orthogonal().normalized()
            top = way.normalized().cross(side)
            rings = [[bm.verts.new(p + (side * math.cos(2 * math.pi * k / sides) + top * math.sin(2 * math.pi * k / sides)) * radius) for k in range(sides)] for p in (pa, pb)]
        n = len(rings[0])
        for k in range(n):
            bm.faces.new((rings[0][k], rings[0][(k + 1) % n], rings[1][(k + 1) % n], rings[1][k]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, code, paint, along=way.normalized(), soft=SOFT if square else 80.0, **how)

    def plate(self, outline: list, z0: float, z1: float, code: str, paint: str = "trim", facing: str = "south", bevel: float = 0.0, back: bool = False, **how) -> None:
        """A flat shape `outline` [(x, up)...] standing from z0 to z1; facing "east": [(south, up)...] from x0 to x1.
        Its back is left out unless `back`."""
        bm = bmesh.new()
        put = (lambda a, u, d: at(a, u, d)) if facing == "south" else (lambda a, u, d: at(d, u, a))
        front = [bm.verts.new(put(a, u, z1)) for a, u in outline]
        rear = [bm.verts.new(put(a, u, z0)) for a, u in outline]
        face = bm.faces.new(front)
        bm.faces.new(list(reversed(rear)))
        n = len(outline)
        for i in range(n):
            bm.faces.new((rear[i], rear[(i + 1) % n], front[(i + 1) % n], front[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=list(face.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        if not back:
            bm.normal_update()
            way = (at(0, 0, 1) if facing == "south" else at(1, 0, 0)) * (-1.0 if z1 > z0 else 1.0)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(way) > 0.99], context="FACES")
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        self.add(bm, code, paint, **how)

    def slab(self, corners: list, thick: float, code: str, paint: str = "trim", **how) -> None:
        """A board on four Godot corners (in order round, its lower side), `thick` up."""
        bm = bmesh.new()
        low = [bm.verts.new(at(*c)) for c in corners]
        high = [bm.verts.new(at(c[0], c[1] + thick, c[2])) for c in corners]
        bm.faces.new(low)
        bm.faces.new(high)
        for i in range(4):
            bm.faces.new((low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, code, paint, **how)

    def words(self, text: str, centre: tuple, size: float, code: str, wide: float = 0.0, facing: str = "south", glow: bool = False) -> None:
        """Flat letters a hair in front of `centre`, `size` high, squeezed to `wide`; facing south, east, west or up."""
        cu = bpy.data.curves.new("words", "FONT")
        cu.body, cu.size = text, size
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.fill_mode, cu.resolution_u, cu.offset = "FRONT", 1, size * 0.02
        ob = bpy.data.objects.new("words", cu)
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.update()
        scale = min(1.0, wide / ob.dimensions.x) if wide and ob.dimensions.x > 0 else 1.0
        shown = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        bm = bmesh.new()
        bm.from_mesh(shown.to_mesh())
        shown.to_mesh_clear()
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.scale(bm, vec=(scale, scale, 1.0), verts=bm.verts)
        if facing != "up":
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
            bmesh.ops.translate(bm, vec=(0, -0.006, 0), verts=bm.verts)
            turn = {"south": 0, "east": 90, "west": -90, "north": 180}[facing]
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.radians(turn), 3, "Z"), verts=bm.verts)
        else:
            bmesh.ops.translate(bm, vec=(0, 0, 0.006), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(*centre), verts=bm.verts)
        self.add(bm, code, "plain", slot=GLOW if glow else PALETTE, uv=(lambda f, l: pane_uv("hall", 0.5, 0.35)) if glow else None)

    def sign(self, text: str, centre: tuple, wide: float, tall: float, board: str, letters: str, edge: str, deep: float = 0.05, size: float = 0.0) -> None:
        """A framed board facing south, its back at centre's z."""
        x, y, z = centre
        self.span((x - wide / 2, x + wide / 2), (y - tall / 2, y + tall / 2), (z, z + deep), edge, bevel=0.014, drop="n")
        self.span((x - wide / 2 + 0.035, x + wide / 2 - 0.035), (y - tall / 2 + 0.03, y + tall / 2 - 0.03), (z + deep - 0.004, z + deep + 0.004), board, "grain", drop="nsewtb".replace("s", ""))
        self.words(text, (x, y - tall * 0.02, z + deep + 0.004), size or tall * 0.62, letters, wide - 0.14)

    # ------------------------------------------------------------ walls
    def wall(self, x: tuple, y: tuple, z: tuple, code: str, paint: str, holes: list = (), facing: str = "south", origin: float | None = None, gable: float = 0.0,
             reveal: float = 0.1) -> None:
        """One outside wall face, seen from `facing`, from y[0] to y[1]; for south and north x is its run and z[0] its
        place; for east and west z is its run and x[0] its place. `gable`: it goes on up to a point this high in the
        middle. `holes`: [(from, to, low, high)...] along its run, left open, their sides turned in `reveal`
        (a fifth entry leaves them out: one of several gaps that meet, behind a casing)."""
        flat = facing in ("south", "north")
        run, place = (x, z[0]) if flat else (z, x[0])
        put = (lambda a, u, d=0.0: at(a, u, place + d * (-1 if facing == "south" else 1))) if flat else (lambda a, u, d=0.0: at(place + d * (-1 if facing == "east" else 1), u, a))
        out = {"south": at(0, 0, 1), "north": at(0, 0, -1), "east": at(1, 0, 0), "west": at(-1, 0, 0)}[facing]
        cuts_a = sorted({run[0], run[1], *[h[0] for h in holes], *[h[1] for h in holes]} | ({(run[0] + run[1]) / 2} if gable else set()))
        cuts_u = sorted({y[0], y[1], *[h[2] for h in holes], *[h[3] for h in holes]})
        cuts_u = [u for u in cuts_u if u <= y[1]]
        bm = bmesh.new()
        made: dict = {}

        def v(a: float, u: float):
            key = (round(a, 5), round(u, 5))
            if key not in made:
                made[key] = bm.verts.new(put(a, u))
            return made[key]
        for a0, a1 in zip(cuts_a, cuts_a[1:]):
            for u0, u1 in zip(cuts_u, cuts_u[1:]):
                if any(h[0] < (a0 + a1) / 2 < h[1] and h[2] < (u0 + u1) / 2 < h[3] for h in holes):
                    continue
                bm.faces.new((v(a0, u0), v(a1, u0), v(a1, u1), v(a0, u1)))
        if gable:
            mid = (run[0] + run[1]) / 2
            tops = [a for a in cuts_a]
            for a0, a1 in zip(tops, tops[1:]):
                def top(a: float) -> float:
                    return y[1] + (gable - y[1]) * (1.0 - abs(a - mid) / ((run[1] - run[0]) / 2))
                corners = [v(a0, y[1]), v(a1, y[1])]
                if top(a1) > y[1] + 1e-4:
                    corners.append(v(a1, top(a1)))
                if top(a0) > y[1] + 1e-4:
                    corners.append(v(a0, top(a0)))
                bm.faces.new(corners)
        bm.normal_update()
        for f in bm.faces:
            if f.normal.dot(out) < 0:
                f.normal_flip()
        self.add(bm, code, paint, origin=y[0] if origin is None else origin, soft=10.0)
        for h in holes:
            if reveal <= 0 or len(h) > 4:
                continue
            bm = bmesh.new()
            near = [bm.verts.new(put(a, u)) for a, u in ((h[0], h[2]), (h[1], h[2]), (h[1], h[3]), (h[0], h[3]))]
            far = [bm.verts.new(put(a, u, reveal)) for a, u in ((h[0], h[2]), (h[1], h[2]), (h[1], h[3]), (h[0], h[3]))]
            middle = put((h[0] + h[1]) / 2, (h[2] + h[3]) / 2, reveal / 2)
            for i in range(4):
                if i == 0 and h[2] <= y[0] + 1e-4:      # a doorway has no sill
                    continue
                f = bm.faces.new((near[i], near[(i + 1) % 4], far[(i + 1) % 4], far[i]))
                f.normal_update()
                if f.normal.dot(middle - f.calc_center_median()) < 0:
                    f.normal_flip()
            self.add(bm, WHITE if paint in ("siding", "batten", "scale", "shingle") else code, "trim" if paint in ("siding", "batten", "scale", "shingle") else "plaster", soft=10.0)

    # ------------------------------------------------------------ windows: drawn facing south at (0, 0, 0), then set in place
    def _placed(self, a: float, place: float, facing: str) -> "_Move":
        """The frame of a thing on a wall: its middle at `a` along the wall, the wall's face at `place`."""
        turn = {"south": 0.0, "east": 90.0, "north": 180.0, "west": -90.0}[facing]
        spot = at(a, 0, place) if facing in ("south", "north") else at(place, 0, a)
        return self._Move(self, Matrix.Translation(spot) @ Matrix.Rotation(math.radians(turn), 4, "Z"))

    def window(self, a: float, place: float, wide: float, y: tuple, kind: str = "lamp", facing: str = "south", frame: str = WHITE, bars: tuple = (1, 1), shutters: str = "",
               head: str = "flat", sill: bool = True, box: str = "", casing: float = 0.1, sash: str = "", deep: float = 0.07, flip: bool = False) -> None:
        """A framed window, its middle at `a` along the wall whose face is at `place`; `y` its glass's (low, high).
        `kind`: what is painted behind the glass (house_paint.PANES). `bars`: glazing bars (upright, level). `head`: "flat",
        "cap" (a moulded cap), "peak" (a little gable) or "arch". `shutters`: their colour. `box`: a flower box's leaf card."""
        w, (y0, y1) = wide / 2, y
        sash = sash or frame
        arch = head == "arch"
        with self._placed(a, place, facing):
            self._pane((-w, w), (y0, y1), -deep, kind, arch, flip)
            s = 0.035                                               # the sash
            for sx in (-1, 1):
                self.span(tuple(sorted((sx * w, sx * (w - s)))), (y0, y1), (-deep, -deep + 0.03), sash, drop="n")
            self.span((-w + s, w - s), (y0, y0 + s * 1.3), (-deep, -deep + 0.03), sash, drop="n")
            if not arch:
                self.span((-w + s, w - s), (y1 - s, y1), (-deep, -deep + 0.03), sash, drop="n")
            for k in range(bars[0]):
                bx = -w + wide * (k + 1) / (bars[0] + 1)
                self.span((bx - 0.013, bx + 0.013), (y0 + s, y1 + (w * 0.96 if arch and bars[0] == 1 else 0)), (-deep, -deep + 0.022), sash, drop="ntb")
            for k in range(bars[1]):
                by = y0 + (y1 - y0) * (k + 1) / (bars[1] + 1)
                thick = 0.022 if bars[1] == 1 else 0.013
                self.span((-w + s, w - s), (by - thick, by + thick), (-deep, -deep + 0.026), sash, drop="new")
            c = casing
            for sx in (-1, 1):                                      # the casing, proud of the wall
                self.span(tuple(sorted((sx * w, sx * (w + c)))), (y0 - 0.02, y1 + (0 if arch else 0.0)), (-deep, 0.045), frame, bevel=0.012, drop="nb")
            if arch:
                self.arch((0, y1), w, w + c, -deep, 0.05, frame)
            else:
                self.span((-w - c - 0.02, w + c + 0.02), (y1, y1 + c * 1.1), (-deep, 0.055), frame, bevel=0.012, drop="n")
            if head == "cap":
                self.span((-w - c - 0.07, w + c + 0.07), (y1 + c * 1.1, y1 + c * 1.1 + 0.05), (0, 0.12), frame, bevel=0.016, drop="n")
            elif head == "peak":
                h0 = y1 + c * 1.1
                self.plate([(-w - c - 0.05, h0), (w + c + 0.05, h0), (0, h0 + wide * 0.26)], 0, 0.05, frame, "trim")
                for sx in (-1, 1):
                    self.rod((sx * (w + c + 0.11), h0 + 0.01, 0.055), (0, h0 + wide * 0.26 + 0.05, 0.055), 0.022, frame, "trim", square=True, wide=0.07)
            if sill:
                self.span((-w - c - 0.05, w + c + 0.05), (y0 - 0.085, y0 + 0.006), (-deep, 0.11), frame, bevel=0.014, drop="n")
                self.span((-w - c, w + c), (y0 - 0.17, y0 - 0.085), (0, 0.035), frame, bevel=0.01, drop="nt")
            if shutters:
                sw = max(wide * 0.36, 0.2)
                for sx in (-1, 1):
                    self.shutter(sx * (w + c + 0.03 + sw / 2), (y0 - 0.02, y1 + 0.04), sw, shutters)
            if box:
                self.flower_box(0.0, y0 - 0.1, wide + 0.1, shutters or "7a5236", box)

    def _pane(self, x: tuple, y: tuple, z: float, kind: str, arch: bool = False, flip: bool = False) -> None:
        w, tall = x[1] - x[0], y[1] - y[0] + ((x[1] - x[0]) / 2 if arch else 0)
        outline = [(x[0], y[0]), (x[1], y[0]), (x[1], y[1])]
        if arch:
            outline += [(w / 2 * math.cos(math.pi * k / 8), y[1] + w / 2 * math.sin(math.pi * k / 8)) for k in range(1, 8)]
        outline.append((x[0], y[1]))
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(at(a, u, z)) for a, u in outline])
        bm.normal_update()

        def lay(_f, loop) -> tuple:
            p = loop.vert.co
            t = (p.x - x[0]) / w
            return pane_uv(kind, 1 - t if flip else t, 1 - (p.z - y[0]) / tall)
        if len(outline) > 4:
            bmesh.ops.triangulate(bm, faces=list(bm.faces))
        self.add(bm, "ffffff", slot=GLOW, uv=lay)

    def round_window(self, a: float, place: float, y: float, r: float, kind: str = "hall", facing: str = "south", frame: str = WHITE, sides: int = 16) -> None:
        with self._placed(a, place, facing):
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(at((r + 0.01) * math.cos(2 * math.pi * k / sides), y + (r + 0.01) * math.sin(2 * math.pi * k / sides), 0.012)) for k in range(sides)])
            bm.normal_update()
            bmesh.ops.triangulate(bm, faces=list(bm.faces))
            self.add(bm, "ffffff", slot=GLOW, uv=lambda _f, l: pane_uv(kind, 0.5 + l.vert.co.x / r / 2, 0.5 - (l.vert.co.z - y) / r / 2))
            self.arch((0, y), r, r + 0.09, 0.0, 0.075, frame, sides=sides, start=0.0, end=2 * math.pi)
            self.span((-0.015, 0.015), (y - r, y + r), (0.01, 0.035), frame, drop="ntb")
            self.span((-r, r), (y - 0.015, y + 0.015), (0.01, 0.035), frame, drop="new")

    def arch(self, centre: tuple, r_in: float, r_out: float, z0: float, z1: float, code: str, paint: str = "trim", sides: int = 9, start: float = 0.0, end: float = math.pi,
             blocks: float = 0.0) -> None:
        """A round band facing south round (x, up). `blocks`: made of separate stones with gaps this wide (radians)."""
        cx, cy = centre
        for k in range(sides):
            a0, a1 = start + (end - start) * k / sides + blocks / 2, start + (end - start) * (k + 1) / sides - blocks / 2
            if blocks == 0 and k:
                continue
            steps = [a0, a1] if blocks else [start + (end - start) * i / sides for i in range(sides + 1)]
            whole = not blocks and abs(end - start - 2 * math.pi) < 1e-3
            bm = bmesh.new()
            rings = []
            for a in (steps[:-1] if whole else steps):
                c, s = math.cos(a), math.sin(a)
                rings.append([bm.verts.new(at(cx + c * r, cy + s * r, z)) for r, z in ((r_in, z0), (r_in, z1 - 0.012), (r_in + 0.012, z1), (r_out - 0.012, z1), (r_out, z1 - 0.012), (r_out, z0))])
            count = len(rings)
            for i in range(count if whole else count - 1):
                p, q = rings[i], rings[(i + 1) % count]
                for j in range(5):
                    bm.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
            if not whole:
                for p in (rings[0], rings[-1]):
                    bm.faces.new(p)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            if not blocks:
                middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
                front = max(bm.faces, key=lambda f: f.calc_center_median().dot(at(0, 0, 1)))
                if front.normal.dot(at(0, 0, 1)) < 0:
                    bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
            top, tall = BANDS[paint]
            shift = self.rng.random()

            def lay(_f, loop) -> tuple:
                p = loop.vert.co
                rr = math.hypot(p.x - cx, p.z - cy)
                ang = math.atan2(p.z - cy, p.x - cx) % (2 * math.pi)
                mid = math.atan2(_f.calc_center_median().z - cy, _f.calc_center_median().x - cx) % (2 * math.pi)
                if ang - mid > math.pi:
                    ang -= 2 * math.pi
                elif mid - ang > math.pi:
                    ang += 2 * math.pi
                deep = (z1 + p.y) * 0.5
                t = min(max((r_out - rr + deep) / (r_out - r_in + 0.05), 0.0), 1.0)
                return (ang * r_out * TEXEL / SIZE + shift, 1.0 - (top + 0.5 + t * (tall - 1)) / SIZE)
            self.add(bm, code if not blocks else shade(code, self.rng.uniform(0.93, 1.05)), paint, uv=lay)

    def shutter(self, x: float, y: tuple, wide: float, code: str) -> None:
        """A louvred shutter against a south wall (inside a placed frame), its middle at `x`."""
        top, tall = BANDS["louvre"]
        shift = self.rng.random()
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((wide, 0.035, y[1] - y[0], 1.0)))
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(v.co.y < 0 for v in e.verts)], offset=0.008, segments=1, affect="EDGES")
        bm.normal_update()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y > 0.9], context="FACES")
        bmesh.ops.translate(bm, vec=at(x, (y[0] + y[1]) / 2, 0.0325), verts=bm.verts)
        self.add(bm, code, uv=lambda _f, l: (-l.vert.co.z * TEXEL / SIZE + shift, 1.0 - (top + 0.5 + min(max((l.vert.co.x - x) / wide + 0.5, 0), 1) * (tall - 1)) / SIZE))
        for u in (y[0], y[1] - 0.075, (y[0] + y[1]) / 2 - 0.03):        # rails
            self.span((x - wide / 2 + 0.01, x + wide / 2 - 0.01), (u, u + (0.075 if u != (y[0] + y[1]) / 2 - 0.03 else 0.06)), (0.045, 0.057), code, drop="newtb".replace("t", ""))

    def flower_box(self, a: float, top: float, wide: float, code: str, flowers: str, out: float = 0.0) -> None:
        """A planted box under a south window, its rim at `top`."""
        z0, z1 = 0.035 + out, 0.25 + out
        self.span((a - wide / 2, a + wide / 2), (top - 0.19, top - 0.01), (z0, z1), code, "trim", bevel=0.012, drop="n")
        self.span((a - wide / 2 - 0.02, a + wide / 2 + 0.02), (top - 0.035, top), (z0, z1 + 0.02), shade(code, 1.12), "trim", drop="nb")
        for sx in (-0.34, 0.34):
            self.plate([(-0.02, top - 0.32), (0.02, top - 0.32), (0.02, top - 0.19), (-0.02, top - 0.19)], z0, z0 + 0.1, shade(code, 0.8)) if False else None
            self.span((a + sx * wide - 0.02, a + sx * wide + 0.02), (top - 0.3, top - 0.19), (z0, z0 + 0.09), shade(code, 0.85), drop="nt")
        n = max(int(wide / 0.24), 2)
        for k in range(n):
            x = a - wide / 2 + wide * (k + 0.5) / n + self.rng.uniform(-0.03, 0.03)
            self.leaf(flowers, (x, top + 0.1, (z0 + z1) / 2 + self.rng.uniform(-0.02, 0.05)), 0.42, 0.36, self.rng.uniform(-25, 25), lean=-14)
        for k in range(max(n - 1, 1)):
            x = a - wide / 2 + wide * (k + 0.9) / n
            self.leaf("strand", (x, top - 0.12, z1 + 0.03), 0.3, 0.32, self.rng.uniform(-12, 12), lean=-6)

    # ------------------------------------------------------------ roofs
    def slope(self, run: tuple, profile: list, code: str, paint: str = "shingle", thick: float = 0.12, along: str = "x", under: str = "8a7560", sag: float = 0.0, steps: int = 4,
              lip: bool = True, edge: str = "") -> None:
        """One roof side. `profile`: its line from ridge to eave as [(out, up)...], `out` south (along "x", a ridge running
        east-west) or east (along "z"), so a flared eave is just more points; `run` is the ridge's length on the other
        axis. `sag`: how far the middle hangs. `lip`: a row of loose thick shingles along the eave."""
        put = (lambda a, o, u: at(a, u, o)) if along == "x" else (lambda a, o, u: at(o, u, a))
        top, tall = BANDS[paint] if paint in BANDS else BANDS["metal"]
        row = tall / TEXEL
        # Points along the slope: the profile's own and every row's edge, measured from the eave up.
        lens = [0.0]
        for (o0, u0), (o1, u1) in zip(profile, profile[1:]):
            lens.append(lens[-1] + math.hypot(o1 - o0, u1 - u0))
        whole = lens[-1]

        def spot(d: float) -> tuple:
            for i in range(len(profile) - 1):
                if d <= lens[i + 1] + 1e-6:
                    t = (d - lens[i]) / max(lens[i + 1] - lens[i], 1e-6)
                    return (profile[i][0] + (profile[i + 1][0] - profile[i][0]) * t, profile[i][1] + (profile[i + 1][1] - profile[i][1]) * t)
            return profile[-1]
        marks = {round(d, 5) for d in lens}
        tiling = paint in TILES
        if tiling:
            k = 1
            while whole - k * row > 0.01:
                marks.add(round(whole - k * row, 5))
                k += 1
        marks = sorted(marks)
        cols = [run[0] + (run[1] - run[0]) * i / steps for i in range(steps + 1)]

        def dip(a: float) -> float:
            t = (a - run[0]) / (run[1] - run[0])
            return -sag * 4 * t * (1 - t)
        slides = {}
        sign = 1.0 if (profile[-1][0] - profile[0][0]) > 0 else -1.0
        for d0, d1 in zip(marks, marks[1:]):
            bm = bmesh.new()
            grid = [[bm.verts.new(put(a, spot(d)[0], spot(d)[1] + thick + dip(a))) for a in cols] for d in (d0, d1)]
            for i in range(steps):
                f = bm.faces.new((grid[0][i], grid[0][i + 1], grid[1][i + 1], grid[1][i]))
                f.normal_update()
                if f.normal.z < 0:
                    f.normal_flip()
            r = math.floor((whole - (d0 + d1) / 2) / row)
            slide = slides.setdefault(r, self.rng.random())
            axis = 0 if along == "x" else 1

            def lay(_f, loop, d0=d0, d1=d1, r=r, slide=slide, grid_top=set(grid[0])) -> tuple:
                d = d0 if loop.vert in grid_top else d1
                t = 1.0 - ((whole - d) - r * row) / row if tiling else d / whole
                a = loop.vert.co[axis] * (sign if along == "x" else sign)
                return (a * TEXEL / SIZE + slide, 1.0 - (top + min(max(t, 0.0), 1.0) * tall) / SIZE)
            self.add(bm, code, paint, uv=lay, soft=40.0)
        # Its underside, its two ends and the eave's edge.
        bm = bmesh.new()
        ends = (0.0, *[d for d in lens[1:-1]], whole)
        low = [[bm.verts.new(put(a, *spot(d))) for a in (run[0], (run[0] + run[1]) / 2, run[1])] for d in ends]
        for v in (row_[1] for row_ in low):
            v.co.z += dip((run[0] + run[1]) / 2)
        for p, q in zip(low, low[1:]):
            for i in range(2):
                f = bm.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
                f.normal_update()
                if f.normal.z > 0:
                    f.normal_flip()
        self.add(bm, under, "grain", along=at(0, 0, 1) if along == "x" else at(1, 0, 0))
        bm = bmesh.new()
        for a in run:
            lo = [bm.verts.new(put(a, *spot(d))) for d in ends]
            hi = [bm.verts.new(put(a, spot(d)[0], spot(d)[1] + thick)) for d in ends]
            for i in range(len(ends) - 1):
                f = bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
                f.normal_update()
                way = put(a, 0, 0) - put((run[0] + run[1]) / 2, 0, 0)
                if f.normal.dot(way) < 0:
                    f.normal_flip()
        o, u = spot(whole)
        for a0, a1 in zip(cols, cols[1:]):
            f = bm.faces.new([bm.verts.new(put(a, o, u + h + dip(a))) for a, h in ((a0, 0), (a1, 0), (a1, thick), (a0, thick))])
            f.normal_update()
            if f.normal.dot(put(0, sign, 0) - put(0, 0, 0)) < 0:
                f.normal_flip()
        self.add(bm, edge or shade(code, 0.8), "grain", soft=10.0)
        if lip:
            (o0, u0), (o1, u1) = spot(whole - 0.16), spot(whole)
            way = ((o1 - o0) / 0.16, (u1 - u0) / 0.16)
            a = run[0]
            while a < run[1] - 0.04:
                wide = min(self.rng.uniform(0.26, 0.42), run[1] - a)
                out = self.rng.uniform(0.03, 0.05)
                c = [put(a + 0.006, o0, u0 + thick), put(a + wide - 0.006, o0, u0 + thick),
                     put(a + wide - 0.006, o1 + way[0] * out, u1 + way[1] * out + thick), put(a + 0.006, o1 + way[0] * out, u1 + way[1] * out + thick)]
                bm = bmesh.new()
                hang = dip(a + wide / 2)
                hi = [bm.verts.new(p + UP * (hang + (0.012 if i < 2 else 0.04))) for i, p in enumerate(c)]
                lo = [bm.verts.new(p + UP * (hang - 0.012)) for p in c]
                bm.faces.new(hi)
                for i in (1, 2, 3):
                    bm.faces.new((hi[i], hi[(i + 1) % 4], lo[(i + 1) % 4], lo[i]))
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bm.normal_update()
                if max(bm.faces, key=lambda f: f.calc_area()).normal.z < 0:
                    bmesh.ops.reverse_faces(bm, faces=bm.faces)
                self.add(bm, shade(code, self.rng.uniform(0.9, 1.08)), "grain", along=(c[3] - c[0]).normalized())
                a += wide

    def fascia(self, line: list, high: float, z0: float, z1: float, code: str, low: float = 0.0, mirror: bool = True) -> None:
        """A bent board along a gable's edge, facing south: `line` [(x, up)...] from the peak out, `high` tall over `low` below the
        line, z0 to z1 thick. `mirror`: the other side too, the two meeting in one mitre at the peak."""
        top, tall = BANDS["trim"]
        for way in ((1, -1) if mirror else (1,)):
            shift, run = self.rng.random(), 0.0
            for i, ((xa, ya), (xb, yb)) in enumerate(zip(line, line[1:])):
                step = math.hypot(xb - xa, yb - ya)
                bm = bmesh.new()
                v = [[bm.verts.new(at(way * x, y + d, z)) for z in (z0, z1) for d in (-low, high)] for x, y in ((xa, ya), (xb, yb))]
                quads = [(v[0][2], v[1][2], v[1][3], v[0][3]), (v[0][0], v[0][1], v[1][1], v[1][0]), (v[0][1], v[0][3], v[1][3], v[1][1]), (v[0][0], v[1][0], v[1][2], v[0][2])]
                if i == len(line) - 2:
                    quads.append((v[1][0], v[1][1], v[1][3], v[1][2]))
                for q in quads:
                    bm.faces.new(q)
                bm.normal_update()
                middle = sum((p.co for p in bm.verts), Vector()) / 8
                for f in bm.faces:
                    if f.normal.dot(f.calc_center_median() - middle) < 0:
                        f.normal_flip()
                near = set(v[0])

                def lay(_f, loop, run=run, step=step, near=near, v=v) -> tuple:
                    t = 0.0 if loop.vert in (v[0][1], v[0][3], v[1][1], v[1][3]) else 1.0
                    deep = 0.04 if loop.vert in (v[0][2], v[0][3], v[1][2], v[1][3]) else 0.0
                    return ((run + (0.0 if loop.vert in near else step)) * TEXEL / SIZE + shift, 1.0 - (top + 0.5 + min(max(t * (1 - 0.0) + (deep if t < 0.5 else -deep), 0), 1) * (tall - 1)) / SIZE)
                self.add(bm, code, uv=lay)
                run += step

    def ridge(self, run: tuple, out: float, up: float, code: str, along: str = "x", wide: float = 0.16, drop: float = 0.1, sag: float = 0.0) -> None:
        """Saddle tiles over a ridge, each overlapping the next."""
        put = (lambda a, o, u: at(a, u, o)) if along == "x" else (lambda a, o, u: at(o, u, a))
        n = max(int((run[1] - run[0]) / 0.27), 1)
        for k in range(n):
            a0 = run[0] + (run[1] - run[0]) * k / n
            a1 = run[0] + (run[1] - run[0]) * (k + 1) / n + 0.02
            t = (k + 0.5) / n
            hang = -sag * 4 * t * (1 - t)
            bm = bmesh.new()
            line = [(-wide, -drop), (-0.035, 0.0), (0.035, 0.0), (wide, -drop)]
            rings = [[bm.verts.new(put(a, out + o, up + u + hang + lift)) for o, u in line] + [bm.verts.new(put(a, out + o, up + u + hang + lift - 0.03)) for o, u in reversed(line)]
                     for a, lift in ((a0, 0.0), (a1, 0.022))]
            for j in range(8):
                bm.faces.new((rings[0][j], rings[0][(j + 1) % 8], rings[1][(j + 1) % 8], rings[1][j]))
            for r in rings:
                bm.faces.new((r[0], r[1], r[6], r[7]))
                bm.faces.new((r[1], r[2], r[5], r[6]))
                bm.faces.new((r[2], r[3], r[4], r[5]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            self.add(bm, shade(code, self.rng.uniform(0.93, 1.07)), "grain", along=put(0, 1, 0) - put(0, 0, 0))

    # ------------------------------------------------------------ plants
    def leaf(self, kind: str, centre: tuple, wide: float, tall: float, turn: float = 0.0, lean: float = 0.0, tint: str = "ffffff", bend: float = 0.0, roll: float = 0.0) -> None:
        """One leaf card (house_paint.LEAVES), its middle at `centre`, facing south turned `turn` degrees (90 east);
        `lean` tips its top back (north), `roll` turns it in its own plane, `bend` folds it round."""
        k = LEAVES.index(kind)
        col, row = k % 4, k // 4
        inset = 1.5 / (LEAF * 4)
        m = Matrix.Translation(at(*centre)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-lean), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
        bm = bmesh.new()
        cols = 2 if bend else 1
        rows = []
        for v_ in (0, 1):
            rows.append([bm.verts.new(m @ Vector(((i / cols - 0.5) * wide, bend * (abs(i / cols - 0.5) * 2) ** 2, (v_ - 0.5) * tall))) for i in range(cols + 1)])
        for i in range(cols):
            bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        bm.normal_update()
        where = {v: (i / cols, v_) for v_, r in enumerate(rows) for i, v in enumerate(r)}
        self.add(bm, tint, slot=LEAVES_SLOT, uv=lambda _f, l: ((col + inset * 4 + where[l.vert][0] * (1 - inset * 8)) / 4, 1.0 - (row + inset * 4 + (1 - where[l.vert][1]) * (1 - inset * 8)) / 4))
        # Leaves are lit as one soft mass: mostly from above.
        for i in range(len(self.normals) - 4 * cols, len(self.normals)):
            n = self.normals[i]
            self.normals[i] = (n * 0.55 + UP * 0.75).normalized()

    def vine(self, path: list, kinds: tuple, size: tuple, facing: float = 0.0, spread: float = 0.1, out: float = 0.02, gap: float = 0.14, lift: float = 0.03) -> None:
        """A climber along `path` [(x, up, south)...], thick at its start (cards size[0] big) and thinning to size[1]: cards
        of the `kinds` in every size and turn, strayed by `spread`, lying `out` in front, `facing` degrees (90 east)."""
        lens = [math.dist(a, b) for a, b in zip(path, path[1:])]
        whole = sum(lens)
        side = Vector((math.cos(math.radians(facing)), 0.0, -math.sin(math.radians(facing))))
        front = Vector((math.sin(math.radians(facing)), 0.0, math.cos(math.radians(facing))))
        d = 0.0
        while d < whole:
            t = d / whole
            at_, k = d, 0
            while at_ > lens[k] and k < len(lens) - 1:
                at_ -= lens[k]
                k += 1
            p = Vector(path[k]).lerp(Vector(path[k + 1]), at_ / lens[k])
            s = (size[0] + (size[1] - size[0]) * t) * self.rng.uniform(0.62, 1.2)
            loose = spread * (1.0 - 0.45 * t)
            p = p + side * self.rng.uniform(-loose, loose) + Vector((0, self.rng.uniform(-loose, loose) * 0.6, 0)) + front * (out + lift * self.rng.random())
            self.leaf(self.rng.choice(kinds), tuple(p), s, s * self.rng.uniform(0.85, 1.05), facing + self.rng.uniform(-22, 22) * (1.0 if lift > 0.01 else 0.12),
                      self.rng.uniform(-10, 4) * (1.0 if lift > 0.01 else 0.0), shade("ffffff", self.rng.uniform(0.86, 1.0)), roll=self.rng.uniform(-40, 40))
            d += gap * self.rng.uniform(0.7, 1.35) * (0.6 + 0.8 * s / size[0])

    def bush(self, foot: tuple, r: float, kind: str = "bush", tint: str = "ffffff", cards: int = 6, half: str = "", top: bool = True) -> None:
        """A round bush of crossing cards. `half`: grown against a wall on that side (n, e, s, w): no cards into it."""
        x, u, z = foot
        turns = {"n": (-80, 80), "w": (10, 170), "e": (-170, -10), "s": (100, 260), "": (0, 360 * (cards - 1) / cards)}[half]
        for k in range(cards):
            t = turns[0] + (turns[1] - turns[0]) * k / max(cards - 1, 1) + self.rng.uniform(-10, 10)
            a = math.radians(t)
            size = r * self.rng.uniform(1.75, 2.1)
            d = r * 0.42
            self.leaf(kind, (x + math.sin(a) * d, u + size * 0.41, z + math.cos(a) * d), size, size * 0.92, t, self.rng.uniform(8, 18), shade(tint, self.rng.uniform(0.9, 1.0)))
        if top:
            self.leaf(kind, (x, u + r * 1.35, z), r * 1.7, r * 1.7, self.rng.uniform(0, 90), 78, tint)

    def tufts(self, run: tuple, line: float, along: str = "x", way: float = 1.0, kinds: tuple = ("tuft",), gap: float = 0.3, size: tuple = (0.2, 0.34), foot: float = -0.02) -> None:
        """Grass and flowers growing along a wall's foot, from run[0] to run[1] at `line` on the other axis."""
        a = run[0]
        while a < run[1]:
            s = self.rng.uniform(*size)
            kind = self.rng.choice(kinds)
            o = line + way * self.rng.uniform(0.0, 0.07)
            c = (a, foot + s * 0.5, o) if along == "x" else (o, foot + s * 0.5, a)
            turn = (0 if way > 0 else 180) if along == "x" else (90 if way > 0 else -90)
            self.leaf(kind, c, s * 1.15, s, turn + self.rng.uniform(-30, 30), -8 if along else 0)
            a += gap * self.rng.uniform(0.6, 1.4)

    def hold(self, half_x: float, half_z: float, low: float = 0.12, high: float = 1.7) -> None:
        """Pulls the leaves between a kerb's and a head's height back inside the footprint, so nothing stands in the way."""
        starts = np.concatenate([[0], np.cumsum(self.faces)])
        for i, slot in enumerate(self.slots):
            if slot != LEAVES_SLOT:
                continue
            for k in range(starts[i], starts[i + 1]):
                p = self.points[k]
                if low < p.z < high:
                    p.x, p.y = min(max(p.x, -half_x), half_x), min(max(p.y, -half_z), half_z)

    # ------------------------------------------------------------ the doorway
    def hall(self, door_x: float, half: float, wall: float, deep: float, top: float, thick: float) -> None:
        """The dark hall behind the doorway: its sides look inwards, its front is open."""
        x0, x1 = door_x - half - 0.02, door_x + half + 0.02
        z0, z1 = wall - deep - 0.02, wall - thick - 0.005
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((x1 - x0, z1 - z0, top, 1.0)))
        bmesh.ops.translate(bm, vec=at((x0 + x1) / 2, top / 2 + 0.001, (z0 + z1) / 2), verts=bm.verts)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.normal_update()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y > 0.9], context="FACES")
        self.add(bm, HALL)
        self.span((x0, x1), (0.0, 0.003), (z1 - 0.01, wall), HALL, "plain", drop="nsewb")

    # ------------------------------------------------------------ finishing
    def count(self) -> int:
        return sum(n - 2 for n in self.faces)

    def bounds(self) -> tuple:
        """The Godot box round the body (not the door)."""
        p = np.array([(v.x, v.z, -v.y) for v in self.points])
        owner = np.repeat(self.owners, self.faces)
        p = p[owner == BODY]
        return p.min(0), p.max(0)

    def _mesh(self, name: str, keep: np.ndarray, shift: Vector, light: np.ndarray | None) -> bpy.types.Object:
        """The faces `keep` (one bool each) as an object, its origin at `shift`."""
        counts = np.array(self.faces)
        corner = np.repeat(keep, counts)
        p = np.array(self.points, dtype=np.float32)[corner] - np.array(shift, dtype=np.float32)
        n = np.array(self.normals, dtype=np.float32)[corner]
        uv = np.array(self.uvs, dtype=np.float32)[corner]
        c = np.array(self.colours, dtype=np.float32)[corner]
        # Corners that agree in place share a vertex (the exporter splits them again where the rest differs).
        spots, which = np.unique(np.round(p, 5), axis=0, return_inverse=True)
        kept = counts[keep]
        starts = np.concatenate([[0], np.cumsum(kept)[:-1]])
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(spots))
        me.vertices.foreach_set("co", spots.ravel())
        me.loops.add(len(p))
        me.loops.foreach_set("vertex_index", which.ravel().astype(np.int32))
        me.polygons.add(len(kept))
        me.polygons.foreach_set("loop_start", starts.astype(np.int32))
        slots = np.array(self.slots)[keep]
        used = [s for s in range(len(MATERIALS)) if (slots == s).any()]
        for s in used:
            me.materials.append(material(s))
        me.polygons.foreach_set("material_index", np.array([used.index(s) for s in slots], dtype=np.int32))
        me.update(calc_edges=True)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        me.uv_layers.new(name="Light").data.foreach_set("uv", (light[corner] if light is not None else uv).astype(np.float32).ravel())
        me.uv_layers["UVMap"].active_render = True
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        attr.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1), dtype=np.float32)], axis=1).ravel())
        me.color_attributes.active_color = attr
        me.normals_split_custom_set([tuple(v) for v in n])
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        ob.location = shift
        return ob

    def _bake(self, path: str, night_path: str, samples: int, size: int, ground: bool, tint_foot: bool) -> np.ndarray:
        """Bakes the light picture to `path`; returns the second UV per corner. What is indoors takes no part: it gets one
        even light from a corner of the picture kept free for it."""
        slots, indoors = np.array(self.slots), np.array(self.hidden)
        neon = np.array([c is not None for c in self.neons])
        hues = sorted({c for c in self.neons if c is not None})
        solid = (slots == PALETTE) & ~indoors & ~neon
        spare = 0.016 if indoors.any() else 0.0
        ob = self._mesh("Bake", solid, Vector(), None)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.use_denoising = False
        if scene.world is None:
            scene.world = bpy.data.worlds.new("World")
        extra, tubes = [], []
        panes = self._mesh("Panes", slots == GLOW, Vector(), None) if (slots == GLOW).any() else None
        if ground:
            gm = bpy.data.meshes.new("Ground")
            gm.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
            extra.append(bpy.data.objects.new("Ground", gm))
            bpy.context.collection.objects.link(extra[0])
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        ob.data.uv_layers.active = ob.data.uv_layers["Light"]
        ob.data.uv_layers["Light"].active_render = True
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0032 if hues else 0.0018, area_weight=0.0, correct_aspect=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        if spare:
            laid = np.empty(len(ob.data.loops) * 2, dtype=np.float32)
            ob.data.uv_layers["Light"].data.foreach_get("uv", laid)
            ob.data.uv_layers["Light"].data.foreach_set("uv", laid * (1.0 - spare) + spare)
        if hues:                                  # room for the neon's colours along the top
            made = np.empty(len(ob.data.loops) * 2, dtype=np.float32)
            ob.data.uv_layers["Light"].data.foreach_get("uv", made)
            made[1::2] *= 1.0 - 1.5 * NEON_STRIP      # and a gap, so none of them bleeds into a wall
            ob.data.uv_layers["Light"].data.foreach_set("uv", made)
            for hue in hues:
                tube = self._mesh("Neon", np.array([c == hue for c in self.neons]), Vector(), None)
                tube.data.materials.clear()
                tubes.append((tube, hue))
                extra.append(tube)
        mat = bpy.data.materials.new("BakeMaterial")
        mat.use_nodes = True
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        mat.node_tree.nodes.active = node
        ob.data.materials.clear()
        ob.data.materials.append(mat)

        def bake(kind: str, count: int, **how) -> np.ndarray:
            img = bpy.data.images.new("bake", size, size, float_buffer=True)
            img.colorspace_settings.name = "Non-Color"
            node.image = img
            scene.cycles.samples = count
            bpy.ops.object.bake(type=kind, margin=6, margin_type="EXTEND", use_clear=True, **how)
            out = np.empty(size * size * 4, dtype=np.float32)
            img.pixels.foreach_get(out)
            bpy.data.images.remove(img)
            return out.reshape(size, size, 4)[..., :3]
        scene.world.light_settings.distance = 1.5
        wide = bake("AO", samples)[..., 0]
        scene.world.light_settings.distance = 0.22
        near = bake("AO", samples)[..., 0]
        place = bake("POSITION", 1)
        facing = bake("NORMAL", 1, normal_space="OBJECT") * 2.0 - 1.0
        for picture in (wide, near):
            picture[:] = _smoothed(picture)
        x, y, z = place[..., 0], place[..., 1], place[..., 2]
        # How much light a spot gets: creases first, then the wide soft shade of eaves and porches.
        lit = (1.0 - 0.45 * (1.0 - near)) * (1.0 - 0.52 * (1.0 - wide) ** 1.15)
        patches = 0.5 * np.sin(x * 1.3 + 2.1 * np.sin(z * 0.9 + 1.0) + y * 0.7) + 0.5 * np.sin(y * 1.7 - z * 1.1 + 1.6 * np.sin(x * 0.8 + 2.0))
        lit = lit * (0.965 + 0.017 * patches + 0.02 * np.clip(facing[..., 2], 0, 1))
        rgb = np.stack([lit ** 0.92, lit, lit ** 0.98], axis=-1)      # shade goes warm, never grey
        warm = 0.012 * np.sin(x * 0.9 - z * 1.2 + 0.5) * (1 + 0 * y)
        rgb *= np.stack([1 + warm, np.ones_like(warm), 1 - 1.4 * warm], axis=-1)
        if tint_foot:
            foot = np.clip(1.0 - (z + 0.1 * np.sin(x * 5.3 + y * 4.1) + 0.06 * np.sin(x * 11.0 - y * 9.0)) / 0.62, 0, 1) ** 1.5 * (np.abs(facing[..., 2]) < 0.6)
            rgb = rgb * (1 - foot[..., None] * (1 - np.array([0.76, 0.86, 0.62])))
        corner = int(size * spare * 0.75)
        rgb[:corner, :corner] = INDOOR_LIGHT[0]
        if hues:
            rgb[round(size * (1 - NEON_STRIP)):] = 1.0
        _save(path, rgb)
        # ---- the night: only the lit panes and the lanterns shine
        half = size // 2
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
        if panes is not None:
            glow = bpy.data.materials.new("BakeGlow")
            glow.use_nodes = True
            bsdf = glow.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Emission Color"].default_value = (1, 1, 1, 1)
            bsdf.inputs["Emission Strength"].default_value = 3.0
            panes.data.materials.clear()
            panes.data.materials.append(glow)
        for where, power in self.lamps:
            lamp = bpy.data.lights.new("Lamp", "POINT")
            lamp.energy, lamp.shadow_soft_size = 26.0 * power, 0.12
            extra.append(bpy.data.objects.new("Lamp", lamp))
            extra[-1].location = where
            bpy.context.collection.objects.link(extra[-1])
        size = half
        scene.cycles.max_bounces = scene.cycles.diffuse_bounces = 1
        shone = bake("DIFFUSE", max(samples // 2, 6), pass_filter={"DIRECT", "INDIRECT"}).mean(-1)
        if hues:
            shone = _smoothed_near(shone[..., None], place[::2, ::2])[..., 0]
        else:
            for _ in range(4):
                shone = _smoothed(shone)
        thrown = None
        if hues:                                  # the neon's own light, in its colours, with the lamps out
            for o in [panes, *extra]:
                if o is not None and (o.type == "LIGHT" or o is panes):
                    o.hide_render = True
            for tube, (hue, throw) in tubes:
                shine = bpy.data.materials.new("BakeNeon")
                shine.use_nodes = True
                bsdf = shine.node_tree.nodes["Principled BSDF"]
                bsdf.inputs["Emission Color"].default_value = (*[c ** 2.2 for c in colour(hue)], 1)
                bsdf.inputs["Emission Strength"].default_value = 7.0 * throw
                tube.data.materials.append(shine)
            thrown = bake("DIFFUSE", samples, pass_filter={"DIRECT", "INDIRECT"})
            thrown = _smoothed_near(thrown, place[::2, ::2])
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        emit, tint = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeVertexColor")
        tint.layer_name = "Color"
        links.new(tint.outputs["Color"], emit.inputs["Color"])
        links.new(emit.outputs[0], nodes["Material Output"].inputs["Surface"])
        painted = bake("EMIT", 1) ** 2.2
        lamplit = 1.0 - np.exp(-1.1 * shone[..., None] * painted)
        lamplit[:corner // 2, :corner // 2] = INDOOR_LIGHT[1]
        if hues:                                  # this night picture holds its own colours (the import reads it so)
            lamplit = (lamplit * np.array(LAMPLIGHT) + 1.0 - np.exp(-1.1 * thrown * painted)) / NEON_GAIN
            cell = size * NEON_STRIP
            lamplit[round(size * (1 - NEON_STRIP)):] = 0.0
            for k, (hue, _throw) in enumerate(hues):
                lamplit[round(size * (1 - NEON_STRIP)):, round(k * cell):round((k + 1) * cell)] = [c ** (2.2 * NEON_DEPTH) for c in colour(hue)]
        _save(night_path, np.clip(lamplit, 0, 1) ** (1 / 2.2))
        uv = np.empty(len(ob.data.loops) * 2, dtype=np.float32)
        ob.data.uv_layers["Light"].data.foreach_get("uv", uv)
        out = np.zeros((len(self.points), 2), dtype=np.float32)
        out[np.repeat(solid, self.faces)] = uv.reshape(-1, 2)
        if spare:
            out[np.repeat(indoors, self.faces)] = spare * 0.35
        for k, hue in enumerate(hues):
            out[np.repeat([c == hue for c in self.neons], self.faces)] = ((k + 0.5) * NEON_STRIP, 1.0 - NEON_STRIP / 2)
        for o in [ob, panes, *extra]:
            if o is not None:
                bpy.data.objects.remove(o)
        return out

    def export(self, folder: str, file: str, hinge: tuple | None = None, samples: int = 48, size: int = LIGHT_SIZE, ground: bool = True, foot: bool = True,
               extras: list = (), pieces: dict | None = None, lights: bool = False) -> int:
        """Writes <folder>/<file>.glb and <file>-light.png. `hinge`: the door's (x, up, south); `extras`: other objects to write
        with it (a part with a material of its own); `pieces`: more moving parts, {self.part's number: (name, its origin (x, up,
        south))}, as a clock's hands. `lights`: the body's panes and embers get a mesh of their own, "<name>-light", which needs
        no shadow. Returns the triangles, without the extras'."""
        light = self._bake(os.path.join(folder, file + "-light.png"), os.path.join(folder, file + "-night.png"), samples, size, ground, foot)
        owners = np.array(self.owners)
        if any(c is not None for c in self.neons):                       # tells the import that the night picture holds its own colours
            bsdf = material(PALETTE).node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (1, 1, 1, 1), 1.0
        shining = np.isin(self.slots, (GLOW, EMBER, BEAM)) if lights else np.zeros(len(self.slots), dtype=bool)
        obs = [self._mesh(self.name, (owners == BODY) & ~shining, Vector(), light)]
        if shining.any():
            obs.append(self._mesh(self.name + "-light", (owners == BODY) & shining, Vector(), light))
        if (owners == DOOR).any():
            obs.append(self._mesh("Door", owners == DOOR, at(*hinge), light))
        for number, (name, origin) in (pieces or {}).items():
            obs.append(self._mesh(name, owners == number, at(*origin), light))
        bpy.ops.object.select_all(action="DESELECT")
        for ob in [*obs, *extras]:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.export_scene.gltf(filepath=os.path.join(folder, file + ".glb"), export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                                  export_materials="EXPORT", export_vertex_color="MATERIAL", export_texcoords=True, export_normals=True)
        slots = np.array(self.slots)
        tris = np.array(self.faces) - 2
        print("HOUSE %s tris=%d (palette %d, glow %d, leaves %d; door %d)" % (file, self.count(), *[tris[slots == s].sum() for s in range(3)], tris[owners == DOOR].sum()))
        return self.count()


def _step(paint: str, shift: float, rng: random.Random) -> float:
    """How far a row of a tiling band is slid along, so it does not repeat the row below: only by whole boards, bricks or
    scales where the rows must still meet."""
    if paint in ("siding", "shingle"):
        return rng.random()
    whole = {"scale": 32, "brick": 26}.get(paint, 0)
    return rng.randrange(whole) / whole if whole else shift


def _save(path: str, picture: np.ndarray) -> None:
    high, wide = picture.shape[:2]
    img = bpy.data.images.new("picture", wide, high)
    img.colorspace_settings.name = "sRGB"
    full = np.ones((high, wide, 4), dtype=np.float32)
    full[..., :3] = np.clip(picture, 0, 1)
    img.pixels.foreach_set(full.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def _smoothed(a: np.ndarray) -> np.ndarray:
    """Takes the grain of few samples out, islands' edges being padded already."""
    b = np.pad(a, 1, mode="edge")
    return (b[:-2, :-2] + b[:-2, 2:] + b[2:, :-2] + b[2:, 2:] + 2 * (b[:-2, 1:-1] + b[2:, 1:-1] + b[1:-1, :-2] + b[1:-1, 2:]) + 4 * b[1:-1, 1:-1]) / 16


def _smoothed_near(a: np.ndarray, place: np.ndarray, rounds: int = 5, reach: float = 0.2) -> np.ndarray:
    """The same, but only between texels whose spots on the building lie within `reach` metres: bright neon does not run
    over into the next part's piece of the picture."""
    for _ in range(rounds):
        total, weight = a * 2.0, np.full(a.shape[:2] + (1,), 2.0)
        for axis in (0, 1):
            for step in (1, -1):
                near = np.linalg.norm(np.roll(place, step, axis) - place, axis=-1, keepdims=True) < reach
                total = total + np.roll(a, step, axis) * near
                weight = weight + near
        a = total / weight
    return a


def pane_uv(kind: str, across: float, down: float) -> tuple:
    """Where on the window sheet a spot of a pane of `kind` lies (0 to 1 across, and down from its top)."""
    k = PANES.index(kind)
    inset = 0.006
    return ((k % 4 + inset + across * (1 - 2 * inset)) / 4.0, 1.0 - (k // 4 + inset + down * (1 - 2 * inset)) / 2.0)


def material(slot: int) -> bpy.types.Material:
    name = MATERIALS[slot]
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.use_backface_culling = slot not in (LEAVES_SLOT, GLASS)
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = [0.88, 0.45, 0.9, 0.2, 0.9, 0.9][slot]
        vc = mat.node_tree.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Color"
        mat.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def fresh() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
