"""Builds the Medical Center in headless Blender: the glasshouse dome outside, the nursery ward inside.
The healer who stands in it is built with the game's other people (build_people.py). Needs Blender 5.0 or newer (made with 5.3). From the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_medical.py -- \
      --out assets/story/buildings/medical --blend-dir <scratch folder>
Writes outside.glb, inside.glb, building.json and the inside's textures into --out, and
outside.blend and inside.blend into --blend-dir for
asset checks. A rebuild gives the same building.json byte for byte and the same points and
triangle counts, but Blender's glTF exporter lists the triangles in a different order each run
(Blender 5.3) and the Cycles bakes are noisy, so the GLBs and the textures
differ every time: compare building.json and the PIECE lines, not the files' bytes.

The design: outside a glasshouse dome; inside a nursery ward (a bed
and a lamp per titan, the healer's desk, the check-in desk), in red, never green. Our mark is a red
heart with a leaf, never a red cross (a protected emblem).

The building contract (shared by every building): metres, Godot axes (y up, +z south towards the
camera). Blender's -Y is Godot's +Z, Blender's Z is Godot's up; `at(x, up, south)` takes Godot numbers.
- outside.glb: origin at the middle of the footprint on the ground, the door facing +z, inside a
  6.6 x 6.0 m footprint. "Body" (the "Palette" surface, plus window glass on "Glow") and "Door", a mesh
  of its own whose origin is its hinge (it swings in by turning about y, like the town houses' doors).
- inside.glb: origin at the middle of the floor; a 9 x 7 m room with 3 m walls at the back and sides,
  no front wall, only a low kerb each side of the door gap. Empty nodes TitanSpot1..4 (on the beds),
  Npc (behind the check-in desk) and Counter (where the tamer talks to the healer).
- building.json: footprint, door, room, blocks (furniture the tamer cannot walk through: [cx, cz, w, d] or, rounded, [cx, cz, w, d, r]
  in the room's floor plan) and spots, all read from the same numbers as the models.
The outside is coloured by vertex colours on one "Palette" material (Godot turns them on at import:
scripts/story/piece_import.gd); its window glass is on "Glow". Round parts are smooth shaded; edges
sharper than SHARP_ANGLE stay crisp. The inside is painted like the home's
(scripts/story/blender/room_paint.py): two meshes, Room (floor, walls, trims, rug, doormat) and Ward
(beds, screens, lamps, desks, plants, windows), each with a 2048 colour texture baked from its
vertex colours and its parts' paints (wood grain, fabric weave, crease shade), carried in
inside.glb and written next to it as Godot takes them out (inside_room-colour.jpg,
inside_ward-colour.jpg: don't delete them by hand); the bed lamps' bulbs are on "Glow". The bakes run
Cycles on the CPU (about a minute in all).
"""

import json
import math
import os
import random
import sys
from itertools import pairwise

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piece_kit  # args and clear_scene only
import room_paint  # the inside's paint (the home's)

RNG = random.Random(13)
# Edges where faces meet at more than this angle stay crisp; gentler ones are shaded smooth.
SHARP_ANGLE = math.radians(40.0)


# ---------------------------------------------------------------- colours (sRGB hex)
# The reds, pink and floor are a little deep: the game's warm sun and grade
# (LookLight) push lighter ones towards coral and peach.
def C(h: str) -> tuple:
    """A colour from hex. The vertex colours keep the hex's own numbers: Godot reads them as sRGB
    (scripts/story/piece_import.gd sets vertex_color_is_srgb), so they show as written."""
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


PINK = C("e8949e")      # soft panels
DEEP = C("9c1c2c")      # trim, roof, bands
WHITE = C("f6f4ec")
HEART = C("d02838")
SOFT = C("c8404e")      # the door, the red beds
LEAF = C("8e1f2c")      # the heart's leaf, dark red
GLASS = C("9bdcf0")     # the dome
FRAME = C("f4efe0")
GOLD = C("e0b050")
CREAM = C("f6e7bd")
WINDOW = C("ffe2a0")
LAMP = C("ffd27a")
HALL = C("2a1c22")
STONE = C("c5c0b8")
WALL = C("f3e3bd")
FLOOR = (C("a8703f"), C("9a6438"), C("b47e4c"))
CUSHION = C("e8cf9f")
POT = C("c4724a")
BUSH = (C("3f7a22"), C("528c29"), C("6aa232"))
FLOWER = (C("f56bad"), C("f7f5e6"), C("ffd640"))
SKIN = C("e8b491")
HAIR = C("65442d")
EYE = C("1e1614")
POTIONS = (C("e1383f"), C("3873ce"), C("8a4fd0"))
BOTTLE = C("d9f1f6")
BED_WHITE = C("e6d6c8")    # the white beds, warm and a little dark (white blows out under the game's sun)
WOOD = C("b07a48")
WOOD_DARK = C("7a4a2a")
SOIL = C("4a3020")
SKY = C("bfe3f2")
SKY_PALE = C("dff1f8")
# The inside's paint for a colour when a part names none (room_paint.PAINTS).
PAINT_OF = {WALL: "plaster", WOOD: "wood", WOOD_DARK: "wood", CUSHION: "fabric", SOFT: "fabric",
            BED_WHITE: "fabric", **{c: "floor" for c in FLOOR}}

# ---------------------------------------------------------------- the outside's sizes (Godot metres)
FOOTPRINT = (6.6, 6.0)          # the contract's largest footprint (x by z); the band's back and the
                                # porch roof's front each stay 2 cm inside it
DOME_Z = -0.28                  # the dome's middle, north of the footprint's middle (the porch fits in front)
BASE_R, BASE_H = 2.6, 1.1       # the white drum the dome stands on
BAND_R = 2.7                    # the red band round its top
DOME_R, DOME_UP, DOME_SQUASH = 2.5, 1.2, 0.9
PORCH_X, PORCH_BACK, PORCH_FRONT, PORCH_TOP = 1.15, 1.45, 2.95, 2.4
DOOR_HALF, DOOR_SPRING = 0.55, 1.45      # half the doorway's width; where its arch starts
DOOR_THICK, DOOR_GAP = 0.08, 0.012
HALL_BACK = 1.62                # the dark hall behind the door reaches back to here
# ---------------------------------------------------------------- the inside's sizes
W, D, H = 9.0, 7.0, 3.0
KERB_GAP = 2.2                  # the door gap in the front kerb
KERB_W = (W + 0.6 - KERB_GAP) / 2 - 0.005    # each kerb, out to (5 mm short of) the side walls' outer faces
BEDS_Z = -2.3
BED_X = [-3.3 + i * 2.2 for i in range(4)]
NEST_R = 1.0                    # a bed's reach from its middle (the ring of puffs)
CHECK_IN = (-3.4, 0.8, 1.6, 0.8)        # x, z, wide, deep
HEALER_DESK = (3.4, 0.6, 1.5, 0.8)
PLANTS = [(-4.05, 2.8), (4.05, 2.8)]
PLANT_REACH = (0.42, 0.3)       # a plant's leaves reach this far across and front to back (its block's half size)
NPC = (-3.4, -0.15)
COUNTER = (-3.4, 1.75)
NEST_TOP = 0.38                 # the top of a bed's domed cushion, in its middle: TitanSpot stands there
SCREENS_X = (-2.2, 0.0, 2.2)    # the privacy screens between the beds
SCREEN_FRONT, SCREEN_HALF = -1.9, 0.05  # a screen reaches from the back wall to here, this far either side
RUG_STRETCH = 1.3               # the round rug's stretch along x


def at(x: float, up: float, south: float) -> Vector:
    return Vector((x, -south, up))


# ---------------------------------------------------------------- materials
def material(name: str) -> bpy.types.Material:
    """"Palette" or "Glow": base colour from the vertex colours (Godot adds the glow at import)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        if bpy.app.version < (5, 0, 0):
            mat.use_nodes = True  # always on from Blender 5 (and the setting goes in 6)
        mat.use_backface_culling = True
        nodes = mat.node_tree.nodes
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.85
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Color"
        mat.node_tree.links.new(colour.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# ---------------------------------------------------------------- building a mesh from parts
class Kit:
    """Collects coloured parts (each a bmesh in Blender space) and makes one mesh of them."""

    def __init__(self, painted: bool = False) -> None:
        self.verts: list = []
        self.faces: list = []
        self.colours: list = []
        self.glow: list = []
        # A painted kit (the inside) records each face's paint (room_paint.PAINTS) and each point's
        # grain (the way wood grain runs, Blender axes); its meshes are baked by room_paint.
        self.painted = painted
        self.paints: list = []
        self.grains: list = []

    def add(self, bm: bmesh.types.BMesh, colour: tuple, glow: bool = False, m: Matrix | None = None,
            paint: str | None = None, grain: Vector | None = None, recalc: bool = True) -> None:
        """Adds a part; `recalc` turns its faces outwards (an open part, which has no inside to
        turn them by, keeps them as made)."""
        if m is not None:
            bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.verts.index_update()
        base = len(self.verts)
        self.verts += [v.co.copy() for v in bm.verts]
        way = grain.normalized() if grain is not None and grain.length > 1e-9 else Vector((0.0, 0.0, 0.0))
        self.grains += [way] * len(bm.verts)
        kind = paint or PAINT_OF.get(colour, "plain")
        for f in bm.faces:
            self.faces.append([base + v.index for v in f.verts])
            self.colours.append(colour)
            self.glow.append(glow)
            self.paints.append(kind)
        bm.free()

    def mesh(self, name: str) -> bpy.types.Object:
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        if self.painted:
            kinds = sorted(set(self.paints))
            for kind in kinds:
                me.materials.append(room_paint.bake_material(kind))
            me.polygons.foreach_set("material_index", [kinds.index(k) for k in self.paints])
            glows = me.attributes.new("glow", "INT", "FACE")
            glows.data.foreach_set("value", [1 if g else 0 for g in self.glow])
            way = me.attributes.new("Grain", "FLOAT_VECTOR", "POINT")
            way.data.foreach_set("vector", [c for g in self.grains for c in g])
        else:
            me.materials.append(material("Palette"))
            if any(self.glow):
                me.materials.append(material("Glow"))
                me.polygons.foreach_set("material_index", [1 if g else 0 for g in self.glow])
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        flat = []
        for poly in me.polygons:
            flat += [*self.colours[poly.index], 1.0] * poly.loop_total
        attr.data.foreach_set("color", flat)
        me.color_attributes.active_color = attr
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        bm = bmesh.new()
        bm.from_mesh(me)
        sharp = [False] * len(bm.edges)
        for e in bm.edges:
            sharp[e.index] = len(e.link_faces) != 2 or e.calc_face_angle(math.pi) > SHARP_ANGLE
        bm.free()
        layer = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
        layer.data.foreach_set("value", sharp)
        me.validate()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        if self.painted:
            return ob  # room_paint unwraps it for its bake
        # A UV map only for the asset checks; the export leaves it out (no textures).
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
        ob.select_set(False)
        return ob

    # -------------------------------------------------------- shapes (Godot centres, Godot sizes)
    def box(self, c: tuple, size: tuple, colour: tuple, bevel: float = 0.03, segments: int = 3,
            turn: float = 0.0, glow: bool = False, paint: str | None = None) -> None:
        """A box `size` (x wide, tall, z deep) round `c`, its edges rounded by `bevel`, turned by
        `turn` about up. Wood grain runs along its longest side."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[2], size[1], 1.0)))
        b = min(bevel, min(size) * 0.45)
        if b > 0.001:
            bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=b, segments=segments, profile=0.5,
                            affect="EDGES", clamp_overlap=True)
        turned = Matrix.Rotation(turn, 4, "Z")
        longest = max(range(3), key=lambda i: size[i])
        way = turned.to_3x3() @ at(*[1.0 if i == longest else 0.0 for i in range(3)])
        self.add(bm, colour, glow, Matrix.Translation(at(*c)) @ turned, paint=paint, grain=way)

    def cyl(self, c: tuple, r: float, h: float, colour: tuple, r2: float | None = None, seg: int = 48,
            bevel: float = 0.0, m: Matrix | None = None, glow: bool = False, scale: tuple = (1.0, 1.0),
            paint: str | None = None) -> None:
        """An upright cylinder (or cone, to r2 at the top) round `c`; `m` turns it after it is placed
        at the origin. Wood grain runs along its axis."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=seg, radius1=r,
                              radius2=r if r2 is None else r2, depth=h)
        if bevel > 0.0:
            # Only the two rims: edges round a cap's edge (both ends at the same cap, off its middle).
            rims = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6
                    and abs(abs(e.verts[0].co.z) - h / 2) < 1e-5
                    and min(v.co.xy.length for v in e.verts) > 0.5 * min(r, r if r2 is None else r2)]
            bmesh.ops.bevel(bm, geom=rims, offset=bevel, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.scale(bm, vec=(scale[0], scale[1], 1.0), verts=bm.verts)
        mm = m if m is not None else Matrix.Identity(4)
        self.add(bm, colour, glow, Matrix.Translation(at(*c)) @ mm, paint=paint,
                 grain=mm.to_3x3() @ Vector((0.0, 0.0, 1.0)))

    def disc(self, c: tuple, r: float, thick: float, colour: tuple, seg: int = 40, glow: bool = False,
             turn: float = 0.0, paint: str | None = None) -> None:
        """A round plate facing south (turned by `turn` about up)."""
        self.cyl(c, r, thick, colour, seg=seg, glow=glow, paint=paint,
                 m=Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"))

    def ball(self, c: tuple, r: float, colour: tuple, sq: tuple = (1.0, 1.0, 1.0), seg: int = 24,
             lumpy: float = 0.0, glow: bool = False, ground: float | None = None, paint: str | None = None) -> None:
        """A smooth ball squashed by `sq` (x, up, z); `ground` flattens whatever would sink below
        that height onto it."""
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
        if lumpy:
            phase = [RNG.uniform(0, 6.28) for _ in range(3)]
            for v in bm.verts:
                n = v.co.normalized()
                v.co *= 1 + lumpy * math.sin(3 * n.x + phase[0]) * math.sin(3 * n.y + phase[1]) * math.cos(2 * n.z + phase[2])
        bmesh.ops.scale(bm, vec=(sq[0], sq[2], sq[1]), verts=bm.verts)
        if ground is not None:
            for v in bm.verts:
                v.co.z = max(v.co.z, ground - c[1])
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        self.add(bm, colour, glow, Matrix.Translation(at(*c)), paint=paint)

    def lathe(self, profile: list, colour: tuple, seg: int = 32, m: Matrix | None = None, paint: str | None = None,
              stretch: float = 1.0, glow: bool = False) -> None:
        """Turns `profile` [(radius, up), ...] round the up axis (stretched `stretch` times along x,
        an oval); a radius of 0 closes the end. Wood grain runs up it."""
        bm = bmesh.new()
        rings = []
        for r, up in profile:
            if r < 1e-6:
                rings.append([bm.verts.new((0.0, 0.0, up))])
            else:
                rings.append([bm.verts.new((r * stretch * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), up))
                              for k in range(seg)])
        for a, b in pairwise(rings):
            for k in range(seg):
                if len(a) == 1:
                    bm.faces.new((a[0], b[k], b[(k + 1) % seg]))
                elif len(b) == 1:
                    bm.faces.new((a[k], a[(k + 1) % seg], b[0]))
                else:
                    bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        self.add(bm, colour, glow, m, paint=paint, grain=Vector((0.0, 0.0, 1.0)))

    def tube(self, points: list, r, colour: tuple, sides: int = 8, loop: bool = False, paint: str | None = None) -> None:
        """A round bar along `points` (Blender space); `r` one radius or one per point. A loop
        closes on itself (a braid); an open bar has its ends closed. Wood grain runs along it."""
        radii = list(r) if isinstance(r, (list, tuple)) else [r] * len(points)
        n = len(points)
        bm = bmesh.new()
        rings = []
        for i, p in enumerate(points):
            if loop:
                ahead = (points[(i + 1) % n] - points[i - 1]).normalized()
            else:
                ahead = (points[min(i + 1, n - 1)] - points[max(i - 1, 0)]).normalized()
            side = ahead.cross(Vector((0, 0, 1)))
            if side.length < 1e-4:
                side = ahead.cross(Vector((1, 0, 0)))
            side.normalize()
            up = side.cross(ahead).normalized()
            rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)) * radii[i])
                          for k in range(sides)])
        pairs = list(pairwise(rings)) + ([(rings[-1], rings[0])] if loop else [])
        for a, b in pairs:
            for k in range(sides):
                bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        if not loop:
            for ring, tip in ((rings[0], points[0]), (rings[-1], points[-1])):
                centre = bm.verts.new(tip)
                for k in range(sides):
                    bm.faces.new((ring[k], ring[(k + 1) % sides], centre))
        self.add(bm, colour, paint=paint, grain=None if loop else points[-1] - points[0])

    def prism(self, outline: list, thick: float, colour: tuple, m: Matrix, paint: str | None = None,
              clip: bool = False) -> None:
        """A flat shape from `outline` [(x, up), ...] (anticlockwise seen from the south), `thick`
        deep, its back at the origin; `m` places it. `clip` cuts its faces into triangles by ear
        clipping (no two overlap, even at a heart's sharp tip; the inside's hearts)."""
        bm = bmesh.new()
        front = [bm.verts.new((x, -thick, up)) for x, up in outline]
        back = [bm.verts.new((x, 0.0, up)) for x, up in outline]
        n = len(outline)
        if clip:
            for tri in tessellate_polygon([[Vector((x, up, 0.0)) for x, up in outline]]):
                bm.faces.new([front[i] for i in tri])
                bm.faces.new([back[i] for i in reversed(tri)])
        else:
            fr = bm.faces.new(front)
            bk = bm.faces.new(list(reversed(back)))
        for k in range(n):
            bm.faces.new((front[k], back[k], back[(k + 1) % n], front[(k + 1) % n]))
        if not clip:
            bmesh.ops.triangulate(bm, faces=[fr, bk], quad_method="BEAUTY", ngon_method="BEAUTY")
        self.add(bm, colour, False, m, paint=paint, grain=m.to_3x3() @ Vector((1.0, 0.0, 0.0)))

    def arch_band(self, r_in: float, r_out: float, thick: float, colour: tuple, m: Matrix, steps: int = 20) -> None:
        """A half ring (an arch's trim) from r_in to r_out, `thick` deep, standing on its two feet;
        its back at the origin, its front to the south; `m` places it."""
        bm = bmesh.new()
        rings = []
        for k in range(steps + 1):
            t = math.pi * k / steps
            c, sn = math.cos(t), math.sin(t)
            rings.append([bm.verts.new((r * c, y, r * sn)) for r, y in ((r_in, 0.0), (r_out, 0.0), (r_out, -thick), (r_in, -thick))])
        for a, b in pairwise(rings):
            for j in range(4):
                bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
        for end in (rings[0], rings[-1]):
            bm.faces.new(end)
        self.add(bm, colour, False, m)

    def text(self, words: str, c: tuple, size: float, colour: tuple, width: float, thick: float = 0.02) -> None:
        """Raised letters facing south, centred on `c`, at most `width` wide."""
        cu = bpy.data.curves.new("words", "FONT")
        cu.body = words
        cu.size = size
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.extrude = thick / 2
        cu.resolution_u = 3
        ob = bpy.data.objects.new("words", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        k = min(1.0, width / max(ob.dimensions.x, 1e-6))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        bpy.data.meshes.remove(me)
        self.add(bm, colour, False, Matrix.Translation(at(*c)) @ Matrix.Rotation(math.pi / 2, 4, "X")
                 @ Matrix.Diagonal((k, k, 1.0, 1.0)))


# ---------------------------------------------------------------- shared pieces
def heart_outline(s: float, n: int = 44) -> list:
    """Our mark's heart, `s` across, round (0, 0)."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 34 * s, (y + 2.5) / 34 * s))
    out = [pts[0]]
    for p in pts[1:]:
        if (Vector(p) - Vector(out[-1])).length > 1e-4:
            out.append(p)
    return list(reversed(out))


def heart(kit: Kit, x: float, up: float, south: float, s: float, turn: float = 0.0, thick: float = 0.04,
          lying: bool = False, clip: bool = False) -> None:
    """The mark: a red heart with a dark red leaf at its top right, its back at `south`, facing south
    (turned by `turn` about up, so pi faces north); `lying` lays it face up, its back at `up`, its
    top to the north."""
    place = Matrix.Translation(at(x, up, south)) @ Matrix.Rotation(turn, 4, "Z")
    if lying:
        place = place @ Matrix.Rotation(-math.pi / 2, 4, "X")
    kit.prism(heart_outline(s), thick, HEART, place, clip=clip or kit.painted)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=1.0)
    bmesh.ops.scale(bm, vec=(0.19 * s, 0.05 * s, 0.08 * s), verts=bm.verts)
    kit.add(bm, LEAF, False, place @ Matrix.Translation((0.13 * s, -thick * 0.5, 0.5 * s)) @ Matrix.Rotation(-0.75, 4, "Y"))


def bush(kit: Kit, x: float, south: float, r: float) -> None:
    # Each lump's flat foot 3 mm above the last, so no two lie on one another.
    for i, (dx, ds, k) in enumerate(((0.0, 0.0, 1.0), (-0.7, 0.15, 0.7), (0.7, 0.1, 0.72))):
        kit.ball((x + dx * r, r * k * 0.7, south + ds * r), r * k, RNG.choice(BUSH), seg=12, lumpy=0.07, ground=0.003 * i)
    # Flowers sit half sunk in the big lump's skin, on its sunny front.
    middle = Vector((x, r * 0.7, south))
    for _ in range(5):
        a, b = RNG.uniform(0.3, 2.8), RNG.uniform(0.25, 1.0)
        out = Vector((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)))
        kit.ball(tuple(middle + out * r * 0.9), 0.055, RNG.choice(FLOWER), seg=8)


def sign(kit: Kit, x: float, up: float, south: float, w: float, words: str, tall: float) -> None:
    """A red board in a gold frame with cream letters, its front at `south`."""
    kit.box((x, up, south - 0.05), (w + 0.12, tall + 0.12, 0.1), GOLD, 0.03)
    kit.box((x, up, south - 0.01), (w, tall, 0.04), DEEP, 0.012, segments=2)
    kit.text(words, (x, up, south + 0.01), tall * 0.55, CREAM, w - 0.2)


def empty(name: str, x: float, up: float, south: float) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, None)
    ob.location = at(x, up, south)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- outside: the glasshouse dome
def in_porch(p: Vector, margin: float = 0.0) -> bool:
    """Whether Blender point `p` is inside the porch block (where the dome and drum are cut away)."""
    x, south, up = p.x, -p.y, p.z
    return abs(x) < PORCH_X - margin and south > PORCH_BACK + margin and up < PORCH_TOP + 0.22 - margin


def drum(kit: Kit, r: float, y0: float, y1: float, colour: tuple, top_in: float = 0.0, seg: int = 64) -> None:
    """An open ring wall round the dome's middle from y0 to y1, cut where the porch stands; `top_in`
    adds a flat top ring reaching that far in."""
    bm = bmesh.new()
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        mid = at(r * math.sin((a0 + a1) / 2), (y0 + y1) / 2, DOME_Z + r * math.cos((a0 + a1) / 2))
        if abs(mid.x) < PORCH_X - 0.25 and -mid.y > 0:
            continue
        p = [at(r * math.sin(a), y, DOME_Z + r * math.cos(a)) for a, y in ((a0, y0), (a1, y0), (a1, y1), (a0, y1))]
        vs = [bm.verts.new(q) for q in p]
        bm.faces.new(vs)
        if top_in:
            q = [at((r - top_in) * math.sin(a), y1, DOME_Z + (r - top_in) * math.cos(a)) for a in (a1, a0)]
            bm.faces.new((vs[3], vs[2], bm.verts.new(q[0]), bm.verts.new(q[1])))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    # Faces point out (away from the dome's middle).
    for f in bm.faces:
        f.normal_update()
        centre = f.calc_center_median()
        outward = Vector((centre.x, centre.y + DOME_Z, 0.0))
        if f.normal.z < -0.9 or (f.normal.z < 0.9 and f.normal.dot(outward) < 0):
            f.normal_flip()
    kit_add_keep(kit, bm, colour)


def kit_add_keep(kit: Kit, bm: bmesh.types.BMesh, colour: tuple, glow: bool = False, paint: str | None = None) -> None:
    """Adds an open part as it is made (an open shell has no inside to turn its faces by)."""
    kit.add(bm, colour, glow, paint=paint, recalc=False)


def dome(kit: Kit) -> None:
    """The glass dome: a smooth half-ball, cut where the porch stands, with four white ribs."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=56, v_segments=36, radius=DOME_R)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context="VERTS")
    bmesh.ops.scale(bm, vec=(1.0, 1.0, DOME_SQUASH), verts=bm.verts)
    bmesh.ops.translate(bm, vec=at(0, DOME_UP, DOME_Z), verts=bm.verts)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if in_porch(f.calc_center_median(), 0.05)], context="FACES")
    for f in bm.faces:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - at(0, DOME_UP, DOME_Z)) < 0:
            f.normal_flip()
    kit_add_keep(kit, bm, GLASS)
    # The ribs cross at the top: each a little thicker than the last, so their faces never coincide.
    for i in range(4):
        a = math.pi * i / 4
        rib = 0.05 + 0.003 * i
        pts = []
        for k in range(37):
            e = math.pi * k / 36
            px, up = math.cos(e) * (DOME_R + 0.025), math.sin(e) * (DOME_R + 0.025) * DOME_SQUASH
            pts.append(at(px * math.cos(a), DOME_UP + up, DOME_Z + px * math.sin(a)))
        run = []
        for p in pts:
            if in_porch(p, -0.05):
                if len(run) > 2:
                    kit.tube(run, rib, WHITE, sides=6)
                run = []
            else:
                run.append(p)
        if len(run) > 2:
            kit.tube(run, rib, WHITE, sides=6)


def square_point(t: float) -> tuple:
    """Where a ray from the arch's middle at angle `t` meets the square doorway round the arch."""
    c, sn = math.cos(t), math.sin(t)
    k = min(DOOR_HALF / abs(c) if abs(c) > 1e-9 else 1e9, DOOR_HALF / sn if sn > 1e-9 else 1e9)
    return (c * k, DOOR_SPRING + sn * k)


def porch(kit: Kit) -> None:
    """The white entrance block: solid each side of the doorway and over it, a dark hall behind the
    door, an arch over the doorway with a white frame, and a red roof slab."""
    depth = PORCH_FRONT - PORCH_BACK
    mid = (PORCH_FRONT + PORCH_BACK) / 2
    side_w = PORCH_X - DOOR_HALF
    for s in (-1, 1):
        kit.box((s * (DOOR_HALF + side_w / 2), PORCH_TOP / 2, mid), (side_w, PORCH_TOP, depth), WHITE, 0.06)
    top = DOOR_SPRING + DOOR_HALF
    # Over the doorway: reaches into the side blocks past their rounded edges (no slit), its front
    # 2 mm proud of theirs (no two faces on one another).
    kit.box((0, (top + PORCH_TOP) / 2, mid), (2 * DOOR_HALF + 0.16, PORCH_TOP - top, depth + 0.004), WHITE, 0.0)
    # The arch's corners: from the arch out to the square doorway (side blocks and the block over
    # it), a face for each step of the arch at the front, and the arch's inside from the front back to
    # the hall's end, so the hall has a round ceiling.
    bm = bmesh.new()
    zf, zb = PORCH_FRONT, HALL_BACK
    steps = 16
    for k in range(steps):
        t0, t1 = math.pi * k / steps, math.pi * (k + 1) / steps
        a0 = (DOOR_HALF * math.cos(t0), DOOR_SPRING + DOOR_HALF * math.sin(t0))
        a1 = (DOOR_HALF * math.cos(t1), DOOR_SPRING + DOOR_HALF * math.sin(t1))
        o0, o1 = square_point(t0), square_point(t1)
        ring = [a0, a1, o1, o0]
        flat = []
        for p in ring:
            if not flat or (Vector(p) - Vector(flat[-1])).length > 1e-5:
                flat.append(p)
        if (Vector(flat[0]) - Vector(flat[-1])).length < 1e-5:
            flat.pop()
        if len(flat) >= 3:
            bm.faces.new([bm.verts.new(at(x, y, zf)) for x, y in flat])
        bm.faces.new([bm.verts.new(at(*a0, zf)), bm.verts.new(at(*a0, zb)), bm.verts.new(at(*a1, zb)), bm.verts.new(at(*a1, zf))])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for f in bm.faces:
        f.normal_update()
        c = f.calc_center_median()
        if abs(f.normal.y) > 0.9:
            if f.normal.y > 0:
                f.normal_flip()
        elif f.normal.dot(Vector((0.0, c.y, DOOR_SPRING)) - c) < 0:
            f.normal_flip()
    kit_add_keep(kit, bm, WHITE)
    # The dark hall the door opens onto (faces point in), a little inside the porch's walls.
    hx, hz0, hz1, hy = DOOR_HALF - 0.01, HALL_BACK, PORCH_FRONT - 0.02, DOOR_SPRING
    bm = bmesh.new()
    quads = [
        [(-hx, 0.003, hz1), (-hx, 0.003, hz0), (hx, 0.003, hz0), (hx, 0.003, hz1)],            # floor
        [(-hx, 0, hz0), (-hx, top, hz0), (hx, top, hz0), (hx, 0, hz0)],                         # back
        [(-hx, 0, hz1), (-hx, hy, hz1), (-hx, hy, hz0), (-hx, 0, hz0)],                         # left
        [(hx, 0, hz0), (hx, hy, hz0), (hx, hy, hz1), (hx, 0, hz1)],                             # right
    ]
    made = [bm.faces.new([bm.verts.new(at(*p)) for p in q]) for q in quads]
    for f in made:
        f.normal_update()
    if made[0].normal.z < 0:
        made[0].normal_flip()
    for f in made[1:]:
        c = f.calc_center_median()
        if f.normal.dot(at(0, c.z, (hz0 + hz1) / 2) - c) < 0:
            f.normal_flip()
    kit_add_keep(kit, bm, HALL)
    # The door frame: posts and an arch of white trim standing 4 cm proud.
    for s in (-1, 1):
        kit.box((s * (DOOR_HALF + 0.06), DOOR_SPRING / 2, PORCH_FRONT + 0.02), (0.12, DOOR_SPRING, 0.04), FRAME, 0.01, segments=2)
    kit.arch_band(DOOR_HALF, DOOR_HALF + 0.12, 0.04, FRAME, Matrix.Translation(at(0, DOOR_SPRING, PORCH_FRONT)))
    # The roof slab and the sign on it.
    kit.box((0, PORCH_TOP + 0.11, (PORCH_BACK + FOOTPRINT[1] / 2 - 0.02) / 2),
            (2 * PORCH_X + 0.3, 0.22, FOOTPRINT[1] / 2 - 0.02 - PORCH_BACK), DEEP, 0.08)
    sign(kit, 0, PORCH_TOP + 0.49, PORCH_FRONT - 0.15, 2.3, "Medical Center", 0.46)  # its frame sunk 2 cm into the slab


def door_leaf() -> bpy.types.Object:
    """The arched door, built round its hinge: it runs along +x, its outside faces south, and it
    opens by turning about up (inwards, into the hall)."""
    kit = Kit()
    w = 2 * (DOOR_HALF - DOOR_GAP)
    r = w / 2
    spring = DOOR_SPRING - 0.005
    outline = [(0.0, 0.0), (w, 0.0), (w, spring)]
    outline += [(r + r * math.cos(math.pi * k / 24), spring + r * math.sin(math.pi * k / 24)) for k in range(1, 24)]
    outline += [(0.0, spring)]
    kit.prism(outline, DOOR_THICK, SOFT, Matrix.Identity(4))
    for k in (-1, 0, 1):
        x = r + k * w / 3.4
        tall = spring + math.sqrt(max(r * r - (x - r) ** 2, 0.0)) - 0.2
        kit.box((x, 0.1 + tall / 2, DOOR_THICK + 0.008), (0.03, tall, 0.02), DEEP, 0.006, segments=2)
    kit.ball((w - 0.12, 0.95, DOOR_THICK + 0.025), 0.05, GOLD, seg=16)
    ob = kit.mesh("Door")
    ob.location = at(-DOOR_HALF + DOOR_GAP, 0.005, PORCH_FRONT - 0.03 - DOOR_THICK)
    return ob


def round_window(kit: Kit, angle: float, up: float, r: float = 0.28) -> None:
    """A round window in the drum, `angle` round from the front."""
    ra = BASE_R + 0.01
    x, south = ra * math.sin(angle), DOME_Z + ra * math.cos(angle)
    turn = angle
    kit.disc((x, up, south), r + 0.1, 0.08, FRAME, seg=32, turn=turn)
    out = Vector((math.sin(angle), 0.0, math.cos(angle)))
    gx, gz = x + out.x * 0.045, south + out.z * 0.045
    kit.disc((gx, up, gz), r, 0.02, WINDOW, seg=28, glow=True, turn=turn)
    bx, bz = x + out.x * 0.06, south + out.z * 0.06
    for size in ((0.05, 2 * r, 0.03), (2 * r, 0.05, 0.03)):
        kit.box((bx, up, bz), size, FRAME, 0.0, turn=turn)


def mark(kit: Kit) -> None:
    """The red cap on the dome and our mark on a white disc above it, on both faces."""
    top = DOME_UP + DOME_R * DOME_SQUASH
    # Sunk far enough that its rim meets the curving glass (no sky under its edge).
    kit.cyl((0, top + 0.05, DOME_Z), 0.7, 0.3, DEEP, seg=48)
    centre = top + 0.23 + 0.72
    kit.cyl((0, top + 0.3, DOME_Z), 0.12, 0.2, DEEP, seg=24)
    kit.disc((0, centre, DOME_Z), 0.72, 0.12, WHITE, seg=56)
    heart(kit, 0, centre - 0.02, DOME_Z + 0.055, 0.95)
    heart(kit, 0, centre - 0.02, DOME_Z - 0.055, 0.95, turn=math.pi)


def outside() -> list:
    kit = Kit()
    drum(kit, BASE_R, 0.0, BASE_H, WHITE)
    drum(kit, BAND_R, BASE_H - 0.05, BASE_H + 0.15, DEEP, top_in=0.3)
    # A stone footing round the drum.
    drum(kit, BASE_R + 0.06, 0.0, 0.16, STONE, top_in=0.06)
    dome(kit)
    porch(kit)
    for angle in (math.radians(-66), math.radians(-38), math.radians(38), math.radians(66)):
        round_window(kit, angle, 0.62)
    mark(kit)
    for s in (-1, 1):
        bush(kit, s * 1.82, 2.25, 0.46)
    body = kit.mesh("Body")
    return [body, door_leaf()]


# ---------------------------------------------------------------- inside: the nursery ward
def plank(kit: Kit, x: float, south: float, w: float, ln: float, colour: tuple) -> None:
    """One floor board, 2 cm thick with its top at 1 cm, only its top edges cut (they catch the
    light; the rest is never seen). The grain runs along it."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, ln, 0.02, 1.0)))
    top = [e for e in bm.edges if all(v.co.z > 0.0 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=top, offset=0.008, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
    kit.add(bm, colour, m=Matrix.Translation(at(x, 0.0, south)), grain=Vector((0.0, 1.0, 0.0)))


def plank_floor(kit: Kit) -> None:
    """A slab, and over it planks in three woods: each its own board, its edges cut, a hair apart,
    so the grooves between them show (the home's floor)."""
    kit.box((0, -0.15, 0), (W, 0.28, D), FLOOR[0], 0.02, segments=1)
    x = -W / 2
    while x < W / 2 - 1e-6:
        s = -D / 2
        while s < D / 2 - 1e-6:
            ln = min(RNG.uniform(1.3, 2.6), D / 2 - s)
            if D / 2 - (s + ln) < 0.4:
                ln = D / 2 - s
            plank(kit, x + 0.25, s + ln / 2, 0.485, ln - 0.015, RNG.choice(FLOOR))
            s += ln
        x += 0.5


def room(kit: Kit) -> None:
    """The floor, the back and side walls with their trims and skirting, the low front kerbs and
    the doormat. Parts that meet overlap a little, so no two faces lie on one another."""
    plank_floor(kit)
    kit.box((0, H / 2, -D / 2 - 0.15), (W + 0.59, H, 0.3), WALL, 0.02, segments=2)
    for s in (-1, 1):
        kit.box((s * (W / 2 + 0.15), H / 2, -0.025), (0.3, H - 0.01, D + 0.25), WALL, 0.02, segments=2)
        kit.box((s * (W / 2 + 0.15), H + 0.06, 0.0), (0.42, 0.14, D + 0.1), DEEP, 0.03)
        kit.box((s * (W / 2 - 0.035), 0.12, 0), (0.08, 0.24, D - 0.2), DEEP, 0.01, segments=2)
        # A pink rail along each side wall at the beds' panels' top.
        kit.box((s * (W / 2 - 0.02), 2.95 - 0.04, -0.1), (0.04, 0.06, D - 0.5), PINK, 0.012, segments=2)
        kit.box((s * (KERB_GAP / 2 + KERB_W / 2), 0.15, D / 2 + 0.12), (KERB_W, 0.3, 0.24), DEEP, 0.04)
    kit.box((0, H + 0.07, -D / 2 - 0.15), (W + 0.71, 0.14, 0.42), DEEP, 0.03)
    kit.box((0, 0.12, -D / 2 + 0.035), (W - 0.18, 0.24, 0.08), DEEP, 0.01, segments=2)
    kit.box((0, 0.02, D / 2 - 0.35), (1.3, 0.024, 0.6), DEEP, 0.01, segments=2, paint="fabric")
    # The doormat's pale border and our heart woven in its middle.
    for dz in (-0.26, 0.26):
        kit.box((0, 0.034, D / 2 - 0.35 + dz), (1.2, 0.006, 0.03), CREAM, 0.002, segments=1, paint="fabric")
    heart(kit, 0, 0.03, D / 2 - 0.35, 0.3, thick=0.004, lying=True)


def bed_panel(kit: Kit, x: float) -> None:
    """The pink panel behind a bed: a raised panel in a white frame, our heart on a white disc, and
    the titan's chart on a clipboard."""
    back = -D / 2
    kit.box((x, 1.55, back + 0.025), (1.7, 2.5, 0.04), PINK, 0.01, segments=2, paint="plaster")
    for dy in (0.3, 2.8):
        kit.box((x, dy, back + 0.05), (1.78, 0.07, 0.04), FRAME, 0.015, segments=1, paint="wood")
    for dx in (-0.855, 0.855):
        # The sides 4 mm shallower than the top and bottom, so no two faces lie in one plane.
        kit.box((x + dx, 1.55, back + 0.05), (0.07, 2.43, 0.032), FRAME, 0.015, segments=1, paint="wood")
    kit.disc((x, 2.35, back + 0.07), 0.26, 0.06, WHITE, seg=28)
    heart(kit, x, 2.35, back + 0.1, 0.3, thick=0.03)
    # The chart: a wooden clipboard with a cream sheet, a few written lines and a gold clip.
    cx, cy = x - 0.5, 1.2
    kit.box((cx, cy, back + 0.06), (0.3, 0.4, 0.02), WOOD, 0.008, segments=1)
    kit.box((cx, cy - 0.02, back + 0.073), (0.25, 0.32, 0.006), CREAM, 0.002, segments=1)
    for i in range(4):
        kit.box((cx - 0.02 * (i % 2), cy + 0.08 - i * 0.06, back + 0.078), (0.17 - 0.03 * (i % 2), 0.012, 0.004), SOFT, 0.0)
    kit.box((cx, cy + 0.17, back + 0.08), (0.1, 0.04, 0.02), GOLD, 0.006, segments=2)


def wall_lamp(kit: Kit, x: float) -> None:
    """A brass wall lamp over a bed: a round plate on the panel, an arm out and down, a white bell
    shade with a red rim and the glowing bulb under it."""
    back = -D / 2
    y, out = 2.05, 0.42
    kit.disc((x, y, back + 0.055), 0.07, 0.03, GOLD, seg=24)
    sy = y - 0.04
    # The arm runs out from the plate in a low arc and down into the shade's top.
    arm = [at(x, y, back + 0.07)] + [at(x, y + 0.12 * math.sin(math.pi * t), back + 0.07 + (out - 0.07) * t)
                                     for t in (0.25, 0.5, 0.75, 1.0)] + [at(x, sy - 0.005, back + out)]
    kit.tube(arm, 0.014, GOLD, sides=8)
    kit.lathe([(0.03, 0.0), (0.05, -0.02), (0.11, -0.13), (0.125, -0.16), (0.12, -0.17), (0.105, -0.155),
               (0.04, -0.03), (0.0, -0.02)], WHITE, seg=20, m=Matrix.Translation(at(x, sy, back + out)))
    kit.lathe([(0.122, -0.15), (0.13, -0.165), (0.127, -0.18), (0.118, -0.172)], SOFT, seg=20,
              m=Matrix.Translation(at(x, sy, back + out)))
    # The bulb on a short socket down from the shade's top.
    kit.cyl((x, sy - 0.05, back + out), 0.02, 0.07, GOLD, seg=10)
    kit.ball((x, sy - 0.12, back + out), 0.055, LAMP, seg=12, glow=True)


def nest(kit: Kit, x: float, south: float, colour: tuple) -> None:
    """A titan's bed (the home's titan bed): a round base with a soft bottom edge, a plump rim
    puffed in eight scallops (its outside at most 0.97 m from the middle, inside its round block),
    and a domed cushion in the middle, NEST_TOP high."""
    kit.lathe([(0.0, 0.02), (0.72, 0.02), (0.82, 0.05), (0.86, 0.13), (0.82, 0.22), (0.0, 0.22)],
              colour, seg=32, paint="fabric", m=Matrix.Translation(at(x, 0.0, south)))
    bm = bmesh.new()
    nu, nv, ring = 48, 8, 0.77
    grid = []
    for i in range(nu):
        u = 2 * math.pi * i / nu
        tube = 0.2 * (0.84 + 0.16 * abs(math.cos(4 * u)))
        row = []
        for j in range(nv):
            v = 2 * math.pi * j / nv
            rr = ring + tube * math.cos(v)
            row.append(bm.verts.new(at(x + rr * math.cos(u), 0.3 + tube * 0.85 * math.sin(v), south + rr * math.sin(u))))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            a, b = grid[i], grid[(i + 1) % nu]
            bm.faces.new((a[j], b[j], b[(j + 1) % nv], a[(j + 1) % nv]))
    kit.add(bm, colour, paint="fabric")
    kit.lathe([(0.64, 0.22), (0.62, 0.29), (0.5, 0.34), (0.3, NEST_TOP - 0.01), (0.0, NEST_TOP)], CUSHION, seg=32,
              paint="fabric", m=Matrix.Translation(at(x, 0.0, south)))


def screen(kit: Kit, x: float) -> None:
    """A privacy screen between two beds, from the wall to SCREEN_FRONT: a white wooden frame (two
    posts on little feet, a rail top and bottom) round a pink cloth that hangs in soft folds. All
    of it stays SCREEN_HALF either side of x (its block)."""
    back, front = -D / 2 + 0.03, SCREEN_FRONT
    post = 0.055
    for z in (back + post / 2, front - post / 2):
        kit.box((x, 1.06, z), (post, 2.1, post), FRAME, 0.012, segments=1, paint="wood")
        foot = 0.14 if z > back + 0.1 else post + 0.012
        # Each foot 3 mm inside its post's outer face and 2 mm off the floor (no two faces in one plane).
        kit.box((x, 0.032, min(max(z, back + 0.003 + foot / 2), front - 0.003 - foot / 2)), (2 * SCREEN_HALF, 0.06, foot),
                FRAME, 0.015, segments=1, paint="wood")
        kit.ball((x, 2.13, z), 0.04, FRAME, seg=8, paint="wood")
    for y in (0.3, 1.98):
        kit.box((x, y, (back + front) / 2), (0.045, 0.05, front - back - 2 * post + 0.01), FRAME, 0.01, segments=1,
                paint="wood")
    # The cloth: a sheet each side (2 cm apart), waving in soft folds, each facing its own way, so
    # it shows from both sides.
    zs = [back + post + (front - back - 2 * post) * i / 24 for i in range(25)]
    for side in (-1, 1):
        bm = bmesh.new()
        rows = [[bm.verts.new(at(x + side * 0.01 + 0.01 * math.sin(2 * math.pi * i / 6), yy, z)) for i, z in enumerate(zs)]
                for yy in (0.33, 1.95)]
        for i in range(len(zs) - 1):
            bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        bm.normal_update()
        if next(iter(bm.faces)).normal.x * side < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        kit.add(bm, PINK, paint="fabric", recalc=False)


def check_in_desk(kit: Kit, empties: list) -> None:
    """The check-in desk: a red counter with rounded corners on a wooden plinth, a white top that
    overhangs it, its sign at the front; on top a gold desk bell, a clipboard with a pen and a
    little vase of flowers."""
    cx, cz, cw, cd = CHECK_IN
    kit.box((cx, 0.05, cz), (cw - 0.08, 0.1, cd - 0.08), WOOD_DARK, 0.02, segments=1)
    kit.box((cx, 0.55, cz), (cw, 0.92, cd), DEEP, 0.1, segments=2)
    # Two white bands round the counter, just proud of it.
    for y in (0.22, 0.9):
        kit.box((cx, y, cz), (cw + 0.012, 0.04, cd + 0.012), WHITE, 0.012, segments=2)
    kit.box((cx, 1.06, cz), (cw + 0.15, 0.12, cd + 0.1), WHITE, 0.05)
    sign(kit, cx, 0.6, cz + cd / 2 + 0.06, 1.25, "Check in", 0.32)
    top = 1.12
    # The desk bell: a gold dome on a dark round foot, its button on top.
    bx, bz = cx + 0.5, cz + 0.12
    kit.cyl((bx, top + 0.015, bz), 0.075, 0.03, WOOD_DARK, seg=24)
    kit.lathe([(0.07, 0.0), (0.068, 0.02), (0.055, 0.05), (0.03, 0.07), (0.0, 0.075)], GOLD, seg=24,
              m=Matrix.Translation(at(bx, top + 0.03, bz)))
    kit.cyl((bx, top + 0.115, bz), 0.012, 0.03, GOLD, seg=10)
    # The clipboard (sign-in sheet) and a pen beside it.
    kx, kz = cx - 0.2, cz + 0.08
    kit.box((kx, top + 0.006, kz), (0.3, 0.012, 0.4), WOOD, 0.004, segments=1, turn=0.15)
    kit.box((kx, top + 0.014, kz + 0.02), (0.25, 0.004, 0.32), CREAM, 0.001, segments=1, turn=0.15)
    kit.box((kx - 0.025, top + 0.02, kz - 0.17), (0.1, 0.02, 0.035), GOLD, 0.005, segments=2, turn=0.15)
    pen = [at(kx + 0.2, top + 0.008, kz - 0.1), at(kx + 0.24, top + 0.008, kz + 0.1)]
    kit.tube(pen, 0.008, SOFT, sides=6)
    # A little vase with three flowers at the back corner.
    vx, vz = cx - 0.62, cz - 0.2
    kit.lathe([(0.0, 0.0), (0.05, 0.0), (0.065, 0.06), (0.04, 0.13), (0.045, 0.15), (0.0, 0.15)], CREAM, seg=20,
              m=Matrix.Translation(at(vx, top, vz)))
    for i, (dx, dz, tall) in enumerate(((0.0, 0.0, 0.27), (-0.04, 0.02, 0.23), (0.04, -0.01, 0.24))):
        stem = [at(vx, top + 0.12, vz), at(vx + dx, top + tall, vz + dz)]
        kit.tube(stem, 0.006, BUSH[1], sides=5)
        kit.ball((vx + dx, top + tall + 0.015, vz + dz), 0.03, FLOWER[i], seg=8, paint="fabric")
    empties.append(empty("Npc", NPC[0], 0.0, NPC[1]))
    empties.append(empty("Counter", COUNTER[0], 0.0, COUNTER[1]))


def flask(kit: Kit, x: float, up: float, south: float, colour: tuple, s: float = 1.0) -> None:
    """A round potion flask: a glass belly holding its colour, a neck, a lip, a cork."""
    kit.lathe([(0.0, 0.0), (0.06 * s, 0.003), (0.1 * s, 0.05 * s), (0.105 * s, 0.1 * s), (0.08 * s, 0.16 * s),
               (0.035 * s, 0.19 * s), (0.032 * s, 0.25 * s), (0.04 * s, 0.26 * s), (0.04 * s, 0.27 * s),
               (0.0, 0.27 * s)], colour, seg=16, m=Matrix.Translation(at(x, up, south)))
    # A paler glint band round the belly, just proud of it.
    kit.lathe([(0.1035 * s, 0.075 * s), (0.107 * s, 0.1 * s), (0.1 * s, 0.125 * s)], BOTTLE, seg=16,
              m=Matrix.Translation(at(x, up, south)))
    kit.cyl((x, up + 0.29 * s, south), 0.028 * s, 0.05 * s, WOOD, seg=12, bevel=0.005)


def healer_cabinet(kit: Kit) -> None:
    """The healer's cabinet: a white cupboard on four short wooden legs with two doors (gold
    knobs), a wooden top, three potion flasks and a first-aid box with our heart. All of it stays
    inside HEALER_DESK (its block; the knobs just inside its front)."""
    hx, hz, hw, hd = HEALER_DESK
    for dx in (-hw / 2 + 0.1, hw / 2 - 0.1):
        for dz in (-hd / 2 + 0.1, hd / 2 - 0.12):
            kit.cyl((hx + dx, 0.06, hz + dz), 0.03, 0.12, WOOD_DARK, r2=0.035, seg=12)
    kit.box((hx, 0.5, hz - 0.02), (hw - 0.06, 0.78, hd - 0.12), WHITE, 0.04, segments=2)
    front = hz - 0.02 + (hd - 0.12) / 2
    for dx in (-0.355, 0.355):
        kit.box((hx + dx, 0.5, front + 0.006), (0.66, 0.66, 0.016), CREAM, 0.012, segments=1)
        kit.ball((hx + dx * 0.12, 0.62, front + 0.026), 0.022, GOLD, seg=12)
    kit.box((hx, 0.915, hz - 0.02), (hw, 0.05, hd - 0.04), WOOD, 0.015, segments=1)
    top = 0.94
    for i, c in enumerate(POTIONS):
        flask(kit, hx - 0.52 + i * 0.27, top, hz - 0.05 + 0.06 * (i % 2), c, 1.0 - 0.08 * (i % 2))
    # The first-aid box: white with a red lid band and our heart on its front.
    kx, kz = hx + 0.38, hz - 0.03
    kit.box((kx, top + 0.11, kz), (0.42, 0.22, 0.3), WHITE, 0.03, segments=2)
    kit.box((kx, top + 0.2, kz), (0.43, 0.05, 0.31), SOFT, 0.015, segments=2)
    kit.box((kx, top + 0.235, kz), (0.14, 0.025, 0.04), DEEP, 0.01, segments=2)
    heart(kit, kx, top + 0.1, kz + 0.15, 0.13, thick=0.012)


def leaf(kit: Kit, base: tuple, angle: float, reach: float, rise: float, droop: float, width: float,
         colour: tuple) -> None:
    """One long leaf (the home's house plant's) from `base` out along `angle` (radians from +x
    towards +z): rising, arching over, drooping `droop` at its tip, folded along its vein."""
    n = 7
    d = Vector((math.cos(angle), 0.0, math.sin(angle)))
    across = Vector((-math.sin(angle), 0.0, math.cos(angle)))
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        t = i / n
        mid = Vector(base) + d * reach * t + Vector((0.0, rise * math.sin(math.pi * 0.5 * min(1.0, t * 1.6)) - droop * t * t, 0.0))
        w = width * (math.sin(math.pi * t) ** 0.7 if i < n else 0.0) + (0.012 if i == 0 else 0.0)
        if i == n:
            rows.append([bm.verts.new(at(*mid))])
            continue
        fold = Vector((0.0, w * 0.3, 0.0))
        rows.append([bm.verts.new(at(*(mid + across * w))), bm.verts.new(at(*(mid + fold))),
                     bm.verts.new(at(*(mid - across * w)))])
    for a, b in pairwise(rows):
        if len(b) == 1:
            bm.faces.new((a[0], a[1], b[0]))
            bm.faces.new((a[1], a[2], b[0]))
        else:
            bm.faces.new((a[0], a[1], b[1], b[0]))
            bm.faces.new((a[1], a[2], b[2], b[1]))
    bm.normal_update()
    if rows[n // 2][1].link_faces[0].normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.008)
    kit.add(bm, colour, paint="plain", recalc=False)


def plant(kit: Kit, x: float, south: float) -> None:
    """A leafy plant in a terracotta pot with a rolled rim, its leaves arching out over an oval
    PLANT_REACH round the pot (its block)."""
    kit.lathe([(0.0, 0.0), (0.16, 0.0), (0.19, 0.03), (0.22, 0.33), (0.255, 0.35), (0.265, 0.4),
               (0.25, 0.43), (0.225, 0.42), (0.215, 0.39), (0.0, 0.39)], POT, seg=32,
              m=Matrix.Translation(at(x, 0.0, south)))
    kit.cyl((x, 0.395, south), 0.214, 0.01, SOIL, seg=32)
    rng = random.Random(int(1000 * (x + 7)))
    rx, rz = PLANT_REACH
    for i in range(13):
        a = 2 * math.pi * i / 13 + rng.uniform(-0.15, 0.15)
        # Outer leaves at 0 and nearly 180 degrees, so the plant reaches its block's ends east and west.
        inner = i % 3 == 1
        edge = 1.0 / math.sqrt((math.cos(a) / rx) ** 2 + (math.sin(a) / rz) ** 2) - 0.05
        reach = edge * (0.55 if inner else 0.98)
        leaf(kit, (x + 0.04 * math.cos(a), 0.4, south + 0.04 * math.sin(a)), a, reach, 0.75 if inner else 0.55,
             0.15 if inner else 0.38, 0.07 if inner else 0.085, BUSH[(i + (1 if inner else 0)) % 3])


def rug(kit: Kit, x: float, south: float) -> None:
    """The round braided rug, stretched RUG_STRETCH along x: flat rings of red, white and pink and a
    braid over each edge, a soft rope that rises and falls as it twists. Under 0.1 m (walked over)."""
    rings = ((DEEP, 1.4), (CREAM, 1.4 * 0.76), (PINK, 1.4 * 0.52))
    for i, (c, rr) in enumerate(rings):
        kit.lathe([(rr, 0.012), (rr, 0.024 + i * 0.004), (0.0, 0.024 + i * 0.004)], c, seg=48, paint="fabric",
                  stretch=RUG_STRETCH, m=Matrix.Translation(at(x, 0.0, south)))
    for rr, c in ((1.37, DEEP), (1.4 * 0.76, CREAM), (1.4 * 0.52, PINK), (0.3, DEEP)):
        n = 40 if rr > 0.5 else 20
        pts = [at(x + rr * RUG_STRETCH * math.cos(2 * math.pi * i / n), 0.034, south + rr * math.sin(2 * math.pi * i / n))
               for i in range(n)]
        kit.tube(pts, [0.024 + 0.006 * math.cos(math.pi * i / 2) for i in range(n)], c, sides=5, loop=True, paint="fabric")


def side_window(kit: Kit, side: int, south: float, w: float = 1.1, y0: float = 1.75, y1: float = 2.55) -> None:
    """A window high in a side wall (side -1 west, 1 east): the sky in its panes, a white frame with
    a cross, a sill, and pink curtains gathered each side under a rod. High enough that nothing of
    it comes down to where the tamer walks (all above 1.6 m)."""
    wx = side * W / 2
    kit.box((wx - side * 0.01, (y0 + y1) / 2, south), (0.02, y1 - y0, w), SKY, 0.0)
    kit.box((wx - side * 0.026, y1 - (y1 - y0) / 4, south), (0.008, (y1 - y0) / 2 - 0.02, w - 0.04), SKY_PALE, 0.0)
    for dz in (-1, 1):
        kit.box((wx - side * 0.04, (y0 + y1) / 2, south + dz * (w / 2 + 0.04)), (0.08, y1 - y0 + 0.16, 0.08), FRAME, 0.02,
                segments=1, paint="wood")
    for y in (y0 - 0.04, y1 + 0.04):
        kit.box((wx - side * 0.04, y, south), (0.074, 0.076, w + 0.13), FRAME, 0.02, segments=1, paint="wood")
    kit.box((wx - side * 0.035, (y0 + y1) / 2, south), (0.05, y1 - y0, 0.05), FRAME, 0.012, segments=1, paint="wood")
    kit.box((wx - side * 0.033, (y0 + y1) / 2, south), (0.044, 0.05, w), FRAME, 0.012, segments=1, paint="wood")
    kit.box((wx - side * 0.065, y0 - 0.09, south), (0.13, 0.05, w + 0.3), FRAME, 0.015, segments=1, paint="wood")
    kit.cyl((wx - side * 0.1, y1 + 0.15, south), 0.018, w + 0.7, GOLD, seg=10, m=Matrix.Rotation(math.pi / 2, 4, "X"))
    for dz in (-1, 1):
        kit.ball((wx - side * 0.1, y1 + 0.15, south + dz * (w / 2 + 0.36)), 0.035, GOLD, seg=12)
    for dz in (-1, 1):
        bm = bmesh.new()
        rows = []
        for j in range(9):
            t = j / 8
            y = y1 + 0.13 - t * (y1 - y0 + 0.1)
            span = 0.22 + 0.1 * t
            rows.append([bm.verts.new(at(wx - side * (0.035 + 0.03 * (1.0 + math.sin(i / 12 * math.pi * 4)) + 0.02), y,
                                         south + dz * (w / 2 + 0.3 - span * i / 12))) for i in range(13)])
        for ra, rb in pairwise(rows):
            for i in range(12):
                bm.faces.new((ra[i], ra[i + 1], rb[i + 1], rb[i]))
        bm.normal_update()
        if next(iter(bm.faces)).normal.x * side > 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        kit.add(bm, PINK, paint="fabric", recalc=False)


def ward(kit: Kit, empties: list) -> None:
    for i, x in enumerate(BED_X):
        bed_panel(kit, x)
        wall_lamp(kit, x + 0.55)
        nest(kit, x, BEDS_Z, SOFT if i % 2 == 0 else BED_WHITE)
        empties.append(empty(f"TitanSpot{i + 1}", x, NEST_TOP, BEDS_Z))
    for x in SCREENS_X:
        screen(kit, x)
    healer_cabinet(kit)
    check_in_desk(kit, empties)
    for x, s in PLANTS:
        plant(kit, x, s)
    for side in (-1, 1):
        side_window(kit, side, -0.9)


def inside(blend_dir: str) -> list:
    """The ward as two painted meshes, each with its own baked texture: Room (the floor, walls,
    trims, the rug and the doormat) and Ward (the beds, the furniture and what hangs on the walls);
    then the empties."""
    shell = Kit(painted=True)
    room(shell)
    rug(shell, 0.0, 0.9)
    kit = Kit(painted=True)
    empties: list = []
    ward(kit, empties)
    obs = [shell.mesh("Room"), kit.mesh("Ward")]
    room_paint.paint_and_bake(obs, blend_dir, glow_mesh="Ward")
    return obs + empties


def blocks() -> list:
    """What the tamer cannot walk through inside: [cx, cz, w, d(, corner radius)] on the room's floor plan. A bed's
    block reaches back to the wall at its middle (its lamp hangs there); its round corners leave a
    sliver either side at the back, between it and the screens, far too narrow for the tamer. The
    screens between the beds reach back to the wall too."""
    back = -D / 2
    bed_front = BEDS_Z + NEST_R
    # A bed's front is round (the nest), so its block is too: the tamer slides round it.
    out = [[x, (back + bed_front) / 2, 2 * NEST_R, bed_front - back, NEST_R] for x in BED_X]
    out += [[x, (back + SCREEN_FRONT) / 2, 2 * SCREEN_HALF, SCREEN_FRONT - back] for x in SCREENS_X]
    out.append([CHECK_IN[0], CHECK_IN[1], CHECK_IN[2] + 0.15, CHECK_IN[3] + 0.16])
    out.append([HEALER_DESK[0], HEALER_DESK[1], HEALER_DESK[2], HEALER_DESK[3]])
    out += [[x, s, 2 * PLANT_REACH[0], 2 * PLANT_REACH[1], PLANT_REACH[1]] for x, s in PLANTS]
    out += [[s * (KERB_GAP / 2 + KERB_W / 2), D / 2 + 0.12, KERB_W, 0.24] for s in (-1, 1)]
    return [[round(v, 3) for v in b] for b in out]


def export(obs: list, name: str, out_dir: str, blend_dir: str, painted: bool = False) -> None:
    """A painted model (the inside) takes its baked textures (JPEG) and UVs along, written next to
    the GLB as Godot takes them out (room_paint.take_out_textures)."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    glb = os.path.join(out_dir, name + ".glb")
    if painted:
        room_paint.export_painted(glb)
        room_paint.take_out_textures(glb, out_dir)
    else:
        bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True,
                                  export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                                  export_texcoords=False, export_animations=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, name + ".blend"))
    for ob in obs:
        if ob.type == "MESH":
            tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
            dx, dy, dz = ob.dimensions
            print(f"PIECE {name}/{ob.name} tris={tris} mats={len(ob.data.materials)} size={dx:.2f}x{dy:.2f}x{dz:.2f}")


def footprint(obs: list) -> list:
    """[x, height, z]: twice the furthest reach from the middle across and front to back, and the top."""
    reach_x = reach_z = top = 0.0
    for ob in obs:
        if ob.type != "MESH":
            continue
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            reach_x, reach_z, top = max(reach_x, abs(p.x)), max(reach_z, abs(p.y)), max(top, p.z)
    return [round(reach_x * 2, 3), round(top, 3), round(reach_z * 2, 3)]


def main() -> None:
    a = piece_kit.args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    piece_kit.clear_scene()
    outs = outside()
    bpy.context.view_layer.update()
    size = footprint(outs)
    export(outs, "outside", a.out, a.blend_dir)
    piece_kit.clear_scene()
    export(inside(a.blend_dir), "inside", a.out, a.blend_dir, painted=True)
    info = {
        "footprint": size,
        "door": [0.0, PORCH_FRONT],
        "room": [W, D],
        "blocks": blocks(),
        "spots": {"npc": list(NPC), "counter": list(COUNTER)},
    }
    # One field a line, one block a line.
    lines = [f'  "{k}": {json.dumps(v)}' for k, v in info.items() if k != "blocks"]
    blocks_text = ",\n".join("    " + json.dumps(b) for b in info["blocks"])
    lines.insert(3, f'  "blocks": [\n{blocks_text}\n  ]')
    with open(os.path.join(a.out, "building.json"), "w") as f:
        f.write("{\n" + ",\n".join(lines) + "\n}\n")
    print("BUILDING", json.dumps(info))


main()
