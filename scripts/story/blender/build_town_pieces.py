"""Builds the Story Mode town pieces in headless Blender and exports each as a GLB.

Needs Blender 4.2 or newer (made with 5.2; older exporters lack export_vertex_color).
Run from the repo root:
  blender -b --factory-startup -P scripts/story/blender/build_town_pieces.py -- \
      --out assets/story --blend-dir <scratch folder>
Each piece is also saved as <blend-dir>/<name>.blend so an asset check can read it.

Pieces stand on z = 0 with their origin at the middle of their footprint; their front faces -Y in
Blender, which is +Z (towards the camera) in Godot. A cosy toy-town look: chunky parts, flat shading,
bright flat colours. Every piece is one mesh with one shared "Palette" material that takes its colour
from the mesh's vertex colours, so each piece costs Godot one draw call (the iPad budget is 150 for
the whole town). A house is the exception: its window glass and lantern are a second surface with
the "Glow" material (they shine a little), and its front door is a mesh of its own, "Door", whose
origin is the hinge, so the game can swing it open onto a dark doorway (three draw calls a house).
Godot's glTF import keeps the vertex colours but not their use as the base colour, so
scripts/story/piece_import.gd turns that on (and the glow) when Godot imports a piece. No textures.
"""

import argparse
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nature_kit  # noqa: E402
from nature_kit import UP, Shape, bloom, leaf, mix, soft, stem, times  # noqa: E402

# Colours (linear RGB). Our own palette.
TRIM = (0.92, 0.9, 0.84)
FOUNDATION = (0.36, 0.34, 0.33)
STONE = (0.52, 0.5, 0.48)
STONE_LIGHT = (0.68, 0.65, 0.6)
WOOD = (0.36, 0.2, 0.09)
WOOD_LIGHT = (0.66, 0.45, 0.24)
GLASS = (0.55, 0.78, 0.95)
METAL = (0.12, 0.12, 0.14)
GOLD = (0.92, 0.66, 0.16)
LAMP = (1.0, 0.86, 0.38)
SOOT = (0.08, 0.07, 0.07)
PINK = (0.96, 0.36, 0.56)
YELLOW = (0.98, 0.82, 0.2)
WHITE_FLOWER = (0.97, 0.96, 0.92)
BARK_DARK = (0.24, 0.14, 0.07)
LEAF_DARK = (0.11, 0.36, 0.11)
LEAF = (0.18, 0.5, 0.16)
LEAF_LIGHT = (0.32, 0.64, 0.2)
APPLE = (0.86, 0.12, 0.08)

# The two houses: same shape, their own colours.
HOUSES = {
    "house-red": {"walls": (0.93, 0.85, 0.66), "roof": (0.72, 0.16, 0.1), "roof_dark": (0.48, 0.09, 0.06),
                  "shutter": (0.2, 0.46, 0.26), "mailbox": (0.2, 0.36, 0.72)},
    "house-blue": {"walls": (0.96, 0.8, 0.62), "roof": (0.12, 0.3, 0.66), "roof_dark": (0.06, 0.17, 0.44),
                   "shutter": (0.8, 0.56, 0.18), "mailbox": (0.76, 0.16, 0.1)},
}

# House size in metres: footprint WALL_X by WALL_Y (Godot reads the same numbers from
# scripts/story/town_layout.gd for the collision box). Everything but the roof's overhang stays inside
# the footprint: the walls stand at its back and the porch fills its front, so the tamer stops at the
# porch step and never walks into a part of the house.
WALL_X = 5.0
WALL_Y = 4.0
WALL_Z = 2.8
# The walls: x from -WALL_HX to WALL_HX, y from WALL_FRONT (the door side) to WALL_BACK.
WALL_HX = 2.42
WALL_FRONT = -1.42
WALL_BACK = 1.92
WALL_MID = (WALL_FRONT + WALL_BACK) / 2.0
# The roof: its underside rises from the eaves (EAVE_Z, ROOF_OVERHANG past the walls) to the ridge.
# The overhang keeps the roof's edge boards within SeeThrough's house box (footprint + 0.3 m).
ROOF_OVERHANG = 0.22
ROOF_SLOPE = 0.79
EAVE_Z = 2.606
ROOF_THICK = 0.15
ROOF_HX = 2.75
DOOR_X = 0.7
# The doorway: an opening in the front wall from DOOR_X - DOOR_HALF to DOOR_X + DOOR_HALF, from the
# floor (DOOR_FLOOR, just above the foundation) up to DOOR_TOP, with a dark hall DOOR_DEPTH deep behind
# it. The door is DOOR_GAP narrower on each side than the opening, so when it stands open flat against
# the hall's wall the two never touch (no flicker).
DOOR_HALF = 0.5
DOOR_FLOOR = 0.31
DOOR_TOP = 2.05
DOOR_DEPTH = 1.1
DOOR_GAP = 0.02
DOOR_THICK = 0.06
HALL = (0.035, 0.03, 0.03)


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", required=True)
    p.add_argument("names", nargs="*", help="build only these pieces")
    return p.parse_args(argv)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def palette(name: str = "Palette") -> bpy.types.Material:
    """The one material every piece uses: base colour from the vertex colours. "Glow" is the same
    for the parts that shine (Godot adds the glow: scripts/story/piece_import.gd)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nodes = mat.node_tree.nodes
        bsdf = nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.85
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Color"
        mat.node_tree.links.new(colour.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


class Piece:
    """Collects the coloured parts of one piece; `finish` joins them into one mesh."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.parts: list = []
        # A soft piece (the free-standing bush) is smooth-shaded, its normals pointing out from
        # `soft_centre` like the style trees' crowns (docs/art-style.md), so it is lit as one soft
        # rounded shape with its clumps' outlines, not as facets. None keeps the faceted look.
        self.soft_centre: Vector | None = None

    def add(self, bm: bmesh.types.BMesh, color: tuple, glow: bool = False, recalc: bool = True) -> None:
        """Adds a part. `glow` puts it on the Glow material; `recalc` False keeps the faces turned the
        way they were made (a lone face, which has no inside to turn away from)."""
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(palette())
        me.materials.append(palette("Glow"))
        for poly in me.polygons:
            poly.material_index = 1 if glow else 0
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        attr.data.foreach_set("color", [*color, 1.0] * len(me.loops))
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.parts.append(ob)

    def quads(self, faces: list, color: tuple) -> None:
        """Flat faces, each through four corners, sharing the corners they have in common. Each faces
        the way its corners turn anticlockwise."""
        bm = bmesh.new()
        verts: dict = {}
        for corners in faces:
            keys = [tuple(round(c, 5) for c in corner) for corner in corners]
            for k in keys:
                if k not in verts:
                    verts[k] = bm.verts.new(k)
            bm.faces.new([verts[k] for k in keys])
        self.add(bm, color, recalc=False)

    def box(self, size: tuple, centre: tuple, color: tuple, bevel: float = 0.0, turn: Matrix | None = None,
            glow: bool = False) -> None:
        """A box `size` big round `centre`, edges cut by `bevel`, turned by `turn` (a rotation) first."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*size, 1.0)))
        if bevel > 0.0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        if turn is not None:
            bmesh.ops.transform(bm, matrix=turn, verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector(centre), verts=bm.verts)
        self.add(bm, color, glow)

    def blob(self, radius: float, centre: tuple, color: tuple, detail: int = 2, squash: float = 1.0,
             wobble: float = 0.0, seed: int = 0, floor: float | None = None, hidden_in: list | None = None,
             drop_bottom: bool = False) -> None:
        """A faceted ball (a leaf clump, a flower, a fruit). `wobble` pushes its points in and out a
        little so no two clumps look the same; `floor` flattens everything below that height, and
        `drop_bottom` then leaves out the flat bottom (a ball lying on the ground). `hidden_in`, balls
        as (centre, radius), drops the faces wholly inside one of them (inside a neighbouring clump,
        never seen)."""
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
        rng = random.Random(seed)
        for v in bm.verts:
            v.co *= 1.0 + rng.uniform(-wobble, wobble)
            v.co.z *= squash
            v.co += Vector(centre)
            if floor is not None and v.co.z < floor:
                v.co.z = floor
        if floor is not None:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0001)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        if not drop_bottom and not hidden_in:
            self.add(bm, color)
            return
        # Turn the faces outwards while the ball is still closed (an open one can be turned wrong).
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if floor is not None and drop_bottom:
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < floor + 1e-4 for v in f.verts)],
                             context="FACES")
        if hidden_in:
            # The other ball's faces lie up to about 5 % inside its points' radius (80 flat faces) and
            # its points wobble in by up to 5 %: inside 0.85 of its radius is inside it for sure.
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(
                all((v.co - Vector(c)).length < r * 0.85 for v in f.verts) for c, r in hidden_in)], context="FACES")
        self.add(bm, color, recalc=False)

    def cone(self, radius: float, top_radius: float, height: float, base: tuple, color: tuple,
             sides: int = 8, turn: float = 0.0, axis: Matrix | None = None) -> None:
        """A cone or cylinder standing on `base` (its axis turned by `axis` if given)."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=sides, radius1=radius,
                              radius2=top_radius, depth=height)
        bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, height / 2.0)), verts=bm.verts)
        bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(turn, 3, "Z"), verts=bm.verts)
        if axis is not None:
            bmesh.ops.transform(bm, matrix=axis.to_4x4(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector(base), verts=bm.verts)
        self.add(bm, color)

    def tier(self, radius: float, height: float, base: float, color: tuple, tips: int, turn: float) -> None:
        """A pine tier: a cone whose rim zigzags out to `tips` drooping branch tips, its underside
        lifted a little in the middle."""
        bm = bmesh.new()
        rim = []
        for i in range(tips * 2):
            angle = turn + math.pi * i / tips
            tip = i % 2 == 0
            r = radius if tip else radius * 0.74
            rim.append(bm.verts.new((r * math.cos(angle), r * math.sin(angle), base + (-0.08 if tip else 0.06))))
        top = bm.verts.new((0.0, 0.0, base + height))
        under = bm.verts.new((0.0, 0.0, base + 0.14))
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            bm.faces.new((rim[i], rim[j], top))
            bm.faces.new((rim[j], rim[i], under))
        self.add(bm, color)

    def lathe(self, rings: list, color: tuple, sides: int = 8) -> None:
        """A trunk: rings of (height, radius, x, y) from the ground up, closed at both ends."""
        bm = bmesh.new()
        loops = []
        for z, r, x, y in rings:
            loops.append([bm.verts.new((x + r * math.cos(2 * math.pi * i / sides),
                                        y + r * math.sin(2 * math.pi * i / sides), z)) for i in range(sides)])
        for low, high in zip(loops, loops[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                bm.faces.new((low[i], low[j], high[j], high[i]))
        for ring in (loops[0], loops[-1]):
            middle = bm.verts.new(sum((v.co for v in ring), Vector()) / sides)
            for i in range(sides):
                bm.faces.new((ring[i], ring[(i + 1) % sides], middle))
        self.add(bm, color)

    def prism(self, outline: list, x0: float, x1: float, color: tuple, open_side: int | None = None) -> None:
        """An outline of (y, z) points pushed out along x from x0 to x1 (a house's walls with gables).
        `open_side` i leaves out the side between outline points i and i + 1 (the caller fills it)."""
        bm = bmesh.new()
        left = [bm.verts.new((x0, y, z)) for y, z in outline]
        right = [bm.verts.new((x1, y, z)) for y, z in outline]
        ends = [bm.faces.new(left), bm.faces.new(list(reversed(right)))]
        n = len(outline)
        for i in range(n):
            if i == open_side:
                continue
            j = (i + 1) % n
            bm.faces.new((left[i], left[j], right[j], right[i]))
        bmesh.ops.triangulate(bm, faces=ends)
        if open_side is None:
            self.add(bm, color)
            return
        # Open, so it has no inside for Blender to find: turn the faces out by hand (the ends face
        # along -x and +x, the sides away from the outline's middle).
        middle = Vector((0.0, sum(y for y, _ in outline) / n, sum(z for _, z in outline) / n))
        bm.normal_update()
        for f in bm.faces:
            centre = f.calc_center_median()
            out = Vector((centre.x, centre.y - middle.y, centre.z - middle.z)) if abs(f.normal.x) < 0.5 else \
                Vector((centre.x, 0.0, 0.0))
            if f.normal.dot(out) < 0.0:
                f.normal_flip()
        self.add(bm, color, recalc=False)

    def finish(self) -> bpy.types.Object:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in self.parts:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0]
        bpy.ops.object.join()
        ob = bpy.context.active_object
        ob.name = self.name
        ob.data.name = self.name
        if not any(poly.material_index == 1 for poly in ob.data.polygons):
            ob.data.materials.pop(index=1)
        for poly in ob.data.polygons:
            poly.use_smooth = self.soft_centre is not None
        if self.soft_centre is not None:
            me = ob.data
            me.calc_loop_triangles()
            normals = []
            for v in me.vertices:
                out = (v.co - self.soft_centre).normalized()
                normals.append(tuple((out * 0.7 + v.normal * 0.3).normalized()))
            me.normals_split_custom_set_from_vertices(normals)
        ob.data.color_attributes.active_color = ob.data.color_attributes["Color"]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project()
        bpy.ops.object.mode_set(mode="OBJECT")
        # The UV map only satisfies asset checks; export leaves it out (no textures).
        ob.data.uv_layers[0].name = "UVMap"
        return ob


class Wall:
    """Places parts on one outside wall: `a` runs along the wall, `n` is out from its face, z is up.
    The parts stay boxes lined up with the world axes, so a wall's frame needs no turning."""

    def __init__(self, piece: Piece, face: tuple, along: tuple, out: tuple) -> None:
        self.piece = piece
        self.face = Vector(face)
        self.along = Vector(along)
        self.out = Vector(out)

    def box(self, a: tuple, n: tuple, z: tuple, color: tuple, bevel: float = 0.0, glow: bool = False) -> None:
        centre = self.face + self.along * ((a[0] + a[1]) / 2.0) + self.out * ((n[0] + n[1]) / 2.0)
        centre.z = (z[0] + z[1]) / 2.0
        size = (Vector([abs(c) for c in self.along]) * (a[1] - a[0])
                + Vector([abs(c) for c in self.out]) * (n[1] - n[0]))
        size.z = z[1] - z[0]
        self.piece.box(tuple(size), tuple(centre), color, bevel, glow=glow)

    def point(self, a: float, n: float, z: float) -> tuple:
        p = self.face + self.along * a + self.out * n
        return (p.x, p.y, z)


def window(wall: Wall, a: float, z: float, look: dict, flower_box: bool) -> None:
    """A framed window with a cross of glazing bars, a sill and shutters (and a flower box)."""
    # Nothing sticks out more than 0.08 m, so side and back windows stay on the 5 x 4 m footprint.
    wall.box((a - 0.6, a + 0.6), (-0.04, 0.04), (z - 0.55, z + 0.55), TRIM)
    wall.box((a - 0.45, a + 0.45), (0.02, 0.055), (z - 0.4, z + 0.4), GLASS, glow=True)
    wall.box((a - 0.04, a + 0.04), (0.035, 0.075), (z - 0.47, z + 0.47), TRIM)
    wall.box((a - 0.47, a + 0.47), (0.035, 0.08), (z - 0.04, z + 0.04), TRIM)
    wall.box((a - 0.7, a + 0.7), (-0.03, 0.08), (z - 0.61, z - 0.53), TRIM, bevel=0.015)
    for side in (-1.0, 1.0):
        inner, outer = a + side * 0.62, a + side * 0.98
        wall.box((min(inner, outer), max(inner, outer)), (-0.02, 0.05), (z - 0.55, z + 0.55), look["shutter"])
        # Two slats across each shutter.
        for dz in (-0.2, 0.2):
            wall.box((min(inner, outer) + 0.03, max(inner, outer) - 0.03), (0.04, 0.07), (z + dz - 0.03, z + dz + 0.03),
                     look["shutter"])
    if not flower_box:
        return
    wall.box((a - 0.55, a + 0.55), (-0.02, 0.28), (z - 0.85, z - 0.62), WOOD_LIGHT, bevel=0.015)
    for i, da in enumerate((-0.4, -0.2, 0.0, 0.2, 0.4)):
        wall.piece.blob(0.1, wall.point(a + da, 0.15, z - 0.6), LEAF, detail=1, seed=i)
        wall.piece.blob(0.07, wall.point(a + da + 0.08, 0.2, z - 0.52), (PINK, YELLOW)[i % 2], detail=1, seed=i + 9)


def attic_window(wall: Wall, z: float) -> None:
    """A small diamond window high in a gable, with a cross of bars."""
    spin = Matrix.Rotation(math.pi / 4.0, 4, wall.out)
    along = Vector([abs(c) for c in wall.along])
    out = Vector([abs(c) for c in wall.out])

    def part(width: float, height: float, n0: float, n1: float, colour: tuple, glow: bool = False) -> None:
        size = along * width + out * (n1 - n0) + Vector((0.0, 0.0, height))
        wall.piece.box(tuple(size), wall.point(0.0, (n0 + n1) / 2.0, z), colour, turn=spin, glow=glow)

    part(0.46, 0.46, -0.04, 0.06, TRIM)
    part(0.32, 0.32, 0.03, 0.08, GLASS, glow=True)
    part(0.05, 0.36, 0.05, 0.1, TRIM)
    part(0.36, 0.05, 0.05, 0.11, TRIM)


def door_frame(wall: Wall, a: float) -> None:
    """The frame round the doorway (two posts and a lintel) and a lantern beside it. The door itself
    is a piece of its own (door_leaf), so it can swing."""
    # The posts run up into the lintel, which is a little thicker and wider, so none of their faces
    # lies flat on one of the lintel's.
    for a0, a1 in ((a - DOOR_HALF - 0.1, a - DOOR_HALF), (a + DOOR_HALF, a + DOOR_HALF + 0.1)):
        wall.box((a0, a1), (-0.035, 0.045), (0.21, DOOR_TOP + 0.05), TRIM)
    wall.box((a - DOOR_HALF - 0.11, a + DOOR_HALF + 0.11), (-0.04, 0.05), (DOOR_TOP, DOOR_TOP + 0.1), TRIM)
    wall.box((a + 0.66, a + 0.78), (-0.02, 0.12), (1.85, 2.05), LAMP, glow=True)
    wall.box((a + 0.64, a + 0.8), (-0.01, 0.14), (2.04, 2.08), METAL)
    wall.box((a + 0.64, a + 0.8), (-0.01, 0.14), (1.82, 1.86), METAL)


def walls(p: Piece, look: dict) -> None:
    """Foundation, walls with their gables (the front one with the doorway and its dark hall), and
    the white boards at the corners."""
    p.box((WALL_X, WALL_Y - 0.5, 0.3), (0.0, (WALL_BACK + 0.08 + WALL_FRONT - 0.08) / 2.0, 0.15), FOUNDATION,
          bevel=0.02)
    ridge = EAVE_Z + (WALL_MID - (WALL_FRONT - ROOF_OVERHANG)) * ROOF_SLOPE
    top = WALL_Z
    outline = [(WALL_FRONT, 0.2), (WALL_BACK, 0.2), (WALL_BACK, top), (WALL_MID, ridge + 0.025), (WALL_FRONT, top)]
    p.prism(outline, -WALL_HX, WALL_HX, look["walls"], open_side=4)
    doorway(p, look)
    for x in (-WALL_HX, WALL_HX):
        for y in (WALL_FRONT, WALL_BACK):
            p.box((0.14, 0.14, 2.47), (x, y, 0.28 + 2.47 / 2.0), TRIM)


def doorway(p: Piece, look: dict) -> None:
    """The front wall round the doorway, and the dark hall behind it (its faces look inwards)."""
    y, x0, x1 = WALL_FRONT, DOOR_X - DOOR_HALF, DOOR_X + DOOR_HALF
    a = [-WALL_HX, x0, x1, WALL_HX]
    z = [0.2, DOOR_FLOOR, DOOR_TOP, WALL_Z]
    # The wall as a grid of 3 x 3 panels round the opening (the middle one left out).
    p.quads([[(a[i], y, z[j]), (a[i + 1], y, z[j]), (a[i + 1], y, z[j + 1]), (a[i], y, z[j + 1])]
             for i in range(3) for j in range(3) if (i, j) != (1, 1)], look["walls"])
    # The hall reaches a few millimetres past the opening's sides and top, behind the wall, so no
    # gap shows at the edge and its faces never lie in one plane with the door frame's.
    h0, h1, top, back = x0 - 0.005, x1 + 0.005, DOOR_TOP + 0.005, y + DOOR_DEPTH
    p.quads([
        [(h0, y, DOOR_FLOOR), (h0, back, DOOR_FLOOR), (h0, back, top), (h0, y, top)],
        [(h1, back, DOOR_FLOOR), (h1, y, DOOR_FLOOR), (h1, y, top), (h1, back, top)],
        [(h0, y, top), (h0, back, top), (h1, back, top), (h1, y, top)],
        [(h0, y, DOOR_FLOOR), (h1, y, DOOR_FLOOR), (h1, back, DOOR_FLOOR), (h0, back, DOOR_FLOOR)],
        [(h0, back, DOOR_FLOOR), (h1, back, DOOR_FLOOR), (h1, back, top), (h0, back, top)],
    ], HALL)


def door_hinge() -> tuple:
    """Where the door's hinge stands (its origin): the doorway's left side, on the inside face of the
    closed door, at the hall's floor."""
    return (DOOR_X - DOOR_HALF + DOOR_GAP, WALL_FRONT + DOOR_THICK / 2.0, DOOR_FLOOR + 0.005)


def door_leaf(name: str) -> bpy.types.Object:
    """The front door, built round its hinge: it runs along +x and opens by turning about z (inwards,
    into the hall). Two raised panels and a round knob on the outside."""
    p = Piece(name)
    width = 2.0 * (DOOR_HALF - DOOR_GAP)
    height = DOOR_TOP - DOOR_FLOOR - 0.01
    p.box((width, DOOR_THICK, height), (width / 2.0, -DOOR_THICK / 2.0, height / 2.0), WOOD)
    # The panels sink 5 mm into the door, so no face of theirs lies flat on it.
    for z0, z1 in ((0.2, 0.8), (1.0, 1.55)):
        p.box((width - 0.32, 0.035, z1 - z0), (width / 2.0, -DOOR_THICK - 0.0125, (z0 + z1) / 2.0), WOOD_LIGHT)
    p.blob(0.05, (width - 0.12, -DOOR_THICK - 0.04, 0.84), GOLD, detail=1)
    ob = p.finish()
    ob.location = door_hinge()
    return ob


def roof(p: Piece, look: dict) -> float:
    """Two thick roof slabs with rows of tiles, white boards on the edges and a cap on the ridge.
    Returns the height of the roof's top at the ridge."""
    angle = math.atan(ROOF_SLOPE)
    run = WALL_MID - (WALL_FRONT - ROOF_OVERHANG)
    length = run / math.cos(angle) + 0.12
    for side in (-1.0, 1.0):
        turn = Matrix.Rotation(-side * angle, 4, "X")
        # The back slope is a few millimetres narrower, so where the slopes cross at the ridge their
        # ends never lie in one plane (that would flicker).
        hx = ROOF_HX - (0.004 if side > 0 else 0.0)
        eave = Vector((0.0, WALL_MID + side * run, EAVE_Z))

        def slab(x: tuple, u: tuple, t: tuple, color: tuple, side: float = side, turn: Matrix = turn,
                 eave: Vector = eave) -> None:
            local = Vector(((x[0] + x[1]) / 2.0, -side * (u[0] + u[1]) / 2.0, (t[0] + t[1]) / 2.0))
            p.box((x[1] - x[0], u[1] - u[0], t[1] - t[0]), tuple(eave + turn @ local), color, turn=turn)

        slab((-hx, hx), (0.0, length), (0.0, ROOF_THICK), look["roof_dark"])
        # Rows of tiles, with dark gaps between them.
        for u0 in (0.04, 0.6, 1.16, 1.72, 2.28):
            slab((-hx + 0.03, hx - 0.03), (u0, min(u0 + 0.48, length - 0.05)), (0.13, 0.19), look["roof"])
        # The boards along the gable ends and the eave.
        for x0 in (-hx - 0.05, hx - 0.01):
            slab((x0, x0 + 0.06), (-0.02, length - 0.02), (-0.05, 0.22), TRIM)
        slab((-hx - 0.04, hx + 0.04), (-0.05, 0.02), (-0.07, 0.2), TRIM)
    ridge_top = EAVE_Z + run * ROOF_SLOPE + ROOF_THICK / math.cos(angle)
    p.box((2.0 * ROOF_HX + 0.04, 0.26, 0.26), (0.0, WALL_MID, ridge_top - 0.02), look["roof_dark"],
          turn=Matrix.Rotation(math.pi / 4.0, 4, "X"))
    return ridge_top


def chimney(p: Piece) -> None:
    x, y = 1.4, 1.0
    p.box((0.56, 0.56, 1.35), (x, y, 3.2 + 1.35 / 2.0), STONE, bevel=0.02)
    p.box((0.6, 0.6, 0.08), (x, y, 4.14), STONE_LIGHT)
    p.box((0.68, 0.68, 0.12), (x, y, 4.56), STONE_LIGHT, bevel=0.02)
    p.box((0.3, 0.3, 0.06), (x, y, 4.62), SOOT)


def porch(p: Piece, look: dict) -> None:
    """A wooden deck and step in front of the door, two posts holding the eave, a mailbox on the
    right post and a bush on each front corner."""
    front = -WALL_Y / 2.0
    p.box((2.0, 0.6, 0.2), (DOOR_X, (front + 0.02 + WALL_FRONT + 0.02) / 2.0, 0.12), WOOD_LIGHT, bevel=0.015)
    p.box((1.4, 0.16, 0.11), (DOOR_X, front + 0.08, 0.055), WOOD_LIGHT, bevel=0.01)
    post_y = -1.6
    for x in (DOOR_X - 0.9, DOOR_X + 0.9):
        p.box((0.12, 0.12, 2.48), (x, post_y, 0.2 + 2.48 / 2.0), TRIM, bevel=0.01)
    mail_x = DOOR_X + 0.9
    p.box((0.24, 0.16, 0.24), (mail_x, post_y - 0.12, 1.1), look["mailbox"], bevel=0.02)
    p.box((0.03, 0.05, 0.22), (mail_x + 0.13, post_y - 0.12, 1.2), APPLE)
    for x in (-WALL_HX + 0.35, WALL_HX - 0.4):
        bush(p, (x, WALL_FRONT - 0.24, 0.006), 0.6, seed=int(x * 10))


def house(name: str, look: dict) -> list:
    """The house and its front door (a separate object, so it can swing)."""
    p = Piece(name)
    walls(p, look)
    roof(p, look)
    chimney(p)
    porch(p, look)
    front = Wall(p, (0.0, WALL_FRONT, 0.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0))
    door_frame(front, DOOR_X)
    window(front, -1.2, 1.55, look, flower_box=True)
    back = Wall(p, (0.0, WALL_BACK, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    # No flower boxes at the back: they would stick out of the footprint.
    for a in (-1.2, 1.2):
        window(back, a, 1.55, look, flower_box=False)
    for sign in (-1.0, 1.0):
        side = Wall(p, (sign * WALL_HX, WALL_MID, 0.0), (0.0, sign, 0.0), (sign, 0.0, 0.0))
        window(side, 0.0, 1.55, look, flower_box=False)
        attic_window(side, 3.35)
    body = p.finish()
    return [body, door_leaf("Door")]


def bush(p: Piece, at: tuple, scale: float, seed: int) -> None:
    """A round bush of four leaf clumps, flat on the ground, with a few white flowers (the houses'
    small bushes; the free-standing bush is bush_piece)."""
    x, y, z = at
    clumps = [((0.0, 0.0, 0.34), 0.44, LEAF_DARK), ((0.38, 0.1, 0.26), 0.33, LEAF),
              ((-0.34, -0.06, 0.25), 0.32, LEAF), ((0.06, -0.22, 0.46), 0.3, LEAF_LIGHT)]
    for i, ((cx, cy, cz), r, colour) in enumerate(clumps):
        # Each clump flattened at its own height a few millimetres apart (flat bottoms at one
        # height would flicker against each other).
        p.blob(r * scale, (x + cx * scale, y + cy * scale, z + cz * scale), colour, wobble=0.08, seed=seed + i,
               floor=z + 0.004 * i)
    for i, (fx, fy, fz) in enumerate(((0.2, -0.3, 0.52), (-0.25, -0.3, 0.38), (0.48, -0.2, 0.36))):
        p.blob(0.06 * scale, (x + fx * scale, y + fy * scale, z + fz * scale), WHITE_FLOWER, detail=1, seed=seed + 7 + i)


def radial(angle: float) -> Vector:
    return Vector((math.cos(angle), math.sin(angle), 0.0))


def join_rings(sides: int, count: int) -> list:
    """Connect horizontal loops, counterclockwise as seen from above."""
    faces = []
    for k in range(count - 1):
        for i in range(sides):
            a = k * sides + i
            b = k * sides + (i + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    return faces


def trunk(shape: Shape, rings: list, sides: int = 7) -> None:
    """A trunk through `rings`, flared at the root. Stripes of honey-coloured bark fade under the crown."""
    points, colours, normals = [], [], []
    for k, (z, radius, x, y) in enumerate(rings):
        for i in range(sides):
            d = radial(math.tau * i / sides)
            points.append(Vector((x, y, z)) + radius * d)
            normals.append(d + UP * (0.54 if k == 0 else 0.08))
            colour = mix((0.10, 0.043, 0.028), (0.47, 0.22, 0.074), (0.35, 0.96, 0.56)[i % 3])
            colours.append(times(colour, 0.53 if k in (0, len(rings) - 1) else 1.0))
    shape.add(points, join_rings(sides, len(rings)), colours, normals)


def tuft(shape: Shape, rng: random.Random, centre: Vector, radius: float, height: float, sprays: int,
         shade: tuple, green: tuple, sun: tuple) -> None:
    """One billow. Stagger the shoulders and wrap two fans of arched leaves over them."""
    turn = rng.uniform(0, math.tau)
    points, colours, normals = [], [], []
    sides = 6
    for z, reach, twist, light in ((-0.64, 0.77, 0, 0.08), (0.05, 1, 0.35, 0.46), (0.70, 0.71, 0, 0.87)):
        for i in range(sides):
            d = radial(turn + math.tau * i / sides + twist)
            p = d * reach * rng.uniform(0.92, 1.05) + UP * (z + rng.uniform(-0.1, 0.1))
            points.append(centre + d * radius * p.dot(d) + UP * height * p.z)
            normals.append(p)
            colours.append(mix(shade, green, light + rng.uniform(-0.18, 0.16)))
    faces = join_rings(sides, 3)
    for sign, start in ((-1, 0), (1, sides * 2)):
        pole = len(points)
        points.append(centre + UP * (height * sign))
        normals.append(UP * sign)
        colours.append(shade if sign < 0 else mix(green, sun, 0.28))
        for i in range(sides):
            faces.append((start + i, start + (i + sign) % sides, pole))
    shape.add(points, faces, colours, normals)

    # Alternate a longer folded blade with a smaller leaf. Each pair costs six triangles.
    upper = sprays // 3
    for i in range(sprays):
        high = i < upper
        a = turn + rng.uniform(-0.28, 0.28)
        a += math.tau * i / upper if high else math.tau * (i - upper) / (sprays - upper)
        out = radial(a)
        side = UP.cross(out)
        folded = i % 2 == 1
        length = radius * (rng.uniform(0.84, 1.11) if high else rng.uniform(1.14, 1.47))
        width = radius * rng.uniform(0.24, 0.37) * (1 if folded else 0.81)
        base = centre + UP * height * (0.8 if high else 0.36)
        mid = centre + UP * height * (1.06 if high else 0.84) + out * (length * 0.59)
        tip = centre + UP * height * (rng.uniform(0.77, 1.26) if high else rng.uniform(-0.29, 0.51))
        tip += out * length + side * width * rng.uniform(-0.61, 0.61)
        bright = mix(green, sun, rng.uniform(0.6, 1) if high else rng.uniform(0.28, 0.84))
        vein = mix(green, bright, 0.54)
        wing = side * width + out * width * 0.16 + UP * width * rng.uniform(-0.25, 0.25)
        points = [base, mid - wing, tip, mid + wing]
        normals = [UP, UP - side, UP + out, UP + side]
        colours = [mix(shade, green, 0.55 if high else 0.08), times(vein, 0.73), bright, vein]
        if folded:
            points.append(mid + out * length * 0.07 + UP * width * 0.62)
            normals.append(UP + out * 0.4)
            colours.append(times(bright, 1.13))
            faces = [(j, (j + 1) % 4, 4) for j in range(4)]
        else:
            faces = [(0, 1, 3), (1, 2, 3)]
        shape.add(points, faces, colours, normals)


def crown(shape: Shape, seed: int, clumps: list, centre_z: float, reach: float, top: float, sunny: tuple) -> None:
    """Blend each tuft's normals into one canopy and turn the longest leaves down at the outside."""
    first = len(shape.points)
    rng = random.Random(seed)
    for x, y, z, r, h, count, light in clumps:
        shade = (0.009, 0.073, 0.044)
        green = mix((0.024, 0.16, 0.048), sunny, light * 0.54)
        tuft(shape, rng, Vector((x, y, z)), r, h, count, shade, green, mix(green, sunny, 0.54 + light * 0.46))
    for i in range(first, len(shape.points)):
        p = shape.points[i]
        radius = math.hypot(p.x, p.y)
        if radius > reach:
            p.z -= (radius - reach) * 0.55
            p.x *= reach / radius
            p.y *= reach / radius
        p.z = max(0.0, min(p.z, top))
        out = (p - UP * centre_z).normalized()
        shape.normals[i] = (out * 0.69 + shape.normals[i] * 0.31).normalized()
        shape.colours[i] = times(shape.colours[i], 0.68 + 0.32 * soft(centre_z, top, p.z))


def soft_puffs(shape: Shape, seed: int, puffs: list, height: float, deep: tuple, mid: tuple, sunny: tuple) -> None:
    """Rounded leaf masses grown into one another, for a bush whose leaves are painted on by its shader
    (piece_wind.gdshaderinc): each puff (x, y, z, radius, half height) is a soft ball without the parts buried in its
    neighbours or the ground; deep and cool in the creases and low down, sunny on the tops; lit partly as its own
    ball and partly as the whole bush."""
    offset = Vector((seed * 3.1, seed * 1.7, 4.2))

    def inside(p: Vector, k: int) -> float:
        """How deep `p` is in puff `k`: 1 at its middle, 0 on its skin, under 0 outside."""
        x, y, z, r, h = puffs[k]
        return 1.0 - math.sqrt(((p.x - x) / r) ** 2 + ((p.y - y) / r) ** 2 + ((p.z - z) / h) ** 2)

    for k, (x, y, z, r, h) in enumerate(puffs):
        ball, faces = nature_kit._round_box(3)
        points, colours, normals, kept = [], [], [], []
        for u in ball:
            grow = 1.0 + 0.12 * noise.noise(u * 1.9 + offset + Vector((k * 5.0, 0.0, 0.0)))
            p = Vector((x + u.x * r * grow, y + u.y * r * grow, z + u.z * h * grow))
            points.append(Vector((p.x, p.y, max(p.z, 0.0))))
        buried = [max(inside(p, j) for j in range(len(puffs)) if j != k) for p in points]
        for f in faces:
            if all(buried[i] > 0.04 for i in f) or all(points[i].z <= 0.0 for i in f):
                continue
            kept.append(f)
        used = sorted({i for f in kept for i in f})
        index = {i: n for n, i in enumerate(used)}
        for i in used:
            p, u = points[i], ball[i]
            whole = Vector((p.x, p.y, (p.z - height * 0.3) * 1.3)).normalized()
            crease = soft(-0.3, 0.02, buried[i])
            light = max(0.0, min(1.0, 0.5 * (u.z * 0.5 + 0.5) + 0.62 * p.z / height - 0.02)) * (1.0 - 0.6 * crease)
            colours.append(mix(deep, mid, light * 2.0) if light < 0.5 else mix(mid, sunny, light * 2.0 - 1.0))
            normals.append(u * 0.6 + whole * 0.55 + UP * 0.1)
        shape.add([points[i] for i in used], [tuple(index[i] for i in f) for f in kept], colours, normals)


def bush_piece(name: str) -> bpy.types.Object:
    """The free-standing bush: seven soft leaf masses under painted leaves (soft_puffs), its outline broken by single
    leaves, with a few flowers."""
    shape = Shape()
    puffs = [(0.0, 0.02, 0.4, 0.42, 0.36), (-0.36, -0.12, 0.25, 0.3, 0.27), (0.35, -0.14, 0.24, 0.31, 0.26), (0.02, -0.36, 0.2, 0.3, 0.23),
             (0.27, 0.3, 0.27, 0.3, 0.27), (-0.27, 0.29, 0.29, 0.3, 0.28), (0.16, -0.1, 0.5, 0.27, 0.235)]
    deep, mid, sunny = (0.055, 0.17, 0.035), (0.17, 0.4, 0.05), (0.36, 0.62, 0.08)
    soft_puffs(shape, 39, puffs, 0.77, deep, mid, sunny)
    rng = random.Random(40)
    for i in range(17):
        a = 2.39996 * i + rng.uniform(-0.2, 0.2)
        high = 0.12 + 0.5 * (i % 5) / 4.0
        r = 0.5 * math.sqrt(max(1.0 - (high / 0.9) ** 2, 0.0)) + 0.02
        leaf(shape, (r * math.cos(a), r * math.sin(a), high), a, rng.uniform(0.13, 0.17), 0.085, 0.05, 0.05, mix(deep, mid, 0.7),
             mix(mid, sunny, 0.4 + high * 0.8))
    for at, size, turn, colour in [((-0.37, -0.2, 0.53), 0.1, 0.4, WHITE_FLOWER), ((0.2, -0.24, 0.73), 0.105, 0.8, (1.0, 0.58, 0.48)),
                                    ((0.37, 0.2, 0.56), 0.09, 0.0, WHITE_FLOWER), ((-0.05, -0.55, 0.4), 0.095, 1.1, (1.0, 0.58, 0.48))]:
        bloom(shape, at, size, 5, colour, (1.0, 0.49, 0.025), turn)
    # As tall as TownPieces.BUSH_HEIGHT, flowers and all.
    top = max(p.z for p in shape.points)
    for p in shape.points:
        p.z *= 0.78 / top
    return shape.finish(name, palette())


def round_tree(name: str) -> bpy.types.Object:
    shape = Shape()
    trunk(shape, [(0, 0.36, 0, 0), (0.22, 0.25, 0, 0), (1.3, 0.2, 0.02, 0), (2.2, 0.15, 0.05, 0.02)])
    for side in (-1, 1):
        stem(shape, (side * 0.03, 0, 1.45 + 0.08 * side), (side * 0.57, 0, 2.17 + 0.08 * side), 0.08, BARK_DARK, 5)
    clumps = [
        (0, 0, 2.52, 0.98, 0.91, 5, 0.10),
        (0.62, -0.16, 2.32, 0.49, 0.52, 10, 0.34),
        (-0.57, 0.28, 2.40, 0.51, 0.58, 10, 0.41),
        (-0.38, -0.50, 2.42, 0.52, 0.55, 11, 0.45),
        (0.17, 0.59, 2.58, 0.52, 0.58, 10, 0.49),
        (0.24, -0.48, 2.95, 0.55, 0.54, 13, 0.76),
        (0.48, 0.25, 3.04, 0.51, 0.49, 11, 0.69),
        (-0.36, 0.12, 3.12, 0.65, 0.53, 12, 0.86),
        (0.03, -0.03, 3.47, 0.49, 0.39, 13, 1.0),
    ]
    crown(shape, 51, clumps, 2.33, 1.21, 3.895, (0.40, 0.75, 0.105))
    return shape.finish(name, palette())


def pine_tree(name: str) -> bpy.types.Object:
    shape = Shape()
    trunk(shape, [(0, 0.28, 0, 0), (0.2, 0.19, 0, 0), (2, 0.13, 0, 0)])
    rng = random.Random(24)
    # A second ring rounds each skirt over the tips of the boughs.
    for k, (base, r, h, tips) in enumerate([(1.72, 1.15, 1, 8), (2.2, 0.95, 0.95, 6), (2.65, 0.75, 0.85, 5),
                                            (3.05, 0.55, 0.75, 4), (3.4, 0.34, 0.6, 3)]):
        points, colours, normals = [], [], []
        dark = (0.006, 0.07, 0.055)
        light = mix((0.064, 0.34, 0.09), (0.44, 0.69, 0.18), k / 5)
        for shoulder in (False, True):
            for i in range(tips * 2):
                tip = i % 2 == 0
                d = radial(k * 0.58 + math.pi * i / tips)
                length = (0.71 if tip else 0.48) if shoulder else (1 if tip else 0.70)
                z = (0.43 if tip else 0.47) if shoulder else (-0.07 if tip else 0.13)
                points.append(d * r * length * (1 if k == 0 and tip and not shoulder else rng.uniform(0.91, 1.0)) + UP * (base + h * (z + rng.uniform(-0.04, 0.04))))
                value = (0.58 if tip else 0.11) if shoulder else (1.0 if tip else 0.36)
                colours.append(mix(dark, light, value))
                normals.append(d + UP * (0.86 if shoulder else 0.45))
        peak = len(points)
        points.append(UP * (base + h))
        colours.append(light if k == 4 else dark)
        normals.append(UP)
        faces = join_rings(tips * 2, 2)
        for i in range(tips * 2):
            faces.append((2 * tips + i, 2 * tips + (i + 1) % (2 * tips), peak))
        shape.add(points, faces, colours, normals)
    return shape.finish(name, palette())


def apple(shape: Shape, at: tuple, turn: float) -> None:
    """Blush on the lit shoulder, crimson underneath, with a fresh leaf at the stem."""
    centre = Vector(at)
    points, colours, normals = [], [], []
    for k in range(2):
        for i in range(5):
            d = radial(turn + math.tau * i / 5 + k * math.pi / 5)
            n = d * 0.9 + UP * (-0.48 if k == 0 else 0.45)
            points.append(centre + n * 0.154)
            normals.append(n)
            colours.append((0.45, 0.013, 0.024) if k == 0 else mix((0.95, 0.035, 0.02), (1, 0.51, 0.1), -d.x * 0.65))
    points.extend([centre - UP * 0.14, centre + UP * 0.12])
    colours.extend([(0.20, 0.008, 0.027), (0.68, 0.046, 0.01)])
    normals.extend([-UP, UP])
    faces = join_rings(5, 2)
    for i in range(5):
        faces.extend([(i, (i - 1) % 5, 10), (5 + i, 5 + (i + 1) % 5, 11)])
    shape.add(points, faces, colours, normals)
    leaf(shape, centre + UP * 0.115, turn, 0.18, 0.115, 0.08, 0.05, (0.01, 0.09, 0.038), (0.37, 0.64, 0.06))


def fruit_tree(name: str) -> bpy.types.Object:
    shape = Shape()
    trunk(shape, [(0, 0.3, 0, 0), (0.2, 0.21, 0, 0), (1, 0.17, 0.08, 0), (1.8, 0.13, 0.14, 0)])
    stem(shape, (0.06, 0, 1.1), (-0.42, 0, 1.7), 0.07, BARK_DARK, 5)
    clumps = [
        (0.05, 0, 2.19, 1.02, 0.79, 4, 0.23),
        (-0.46, -0.43, 2.19, 0.51, 0.50, 7, 0.46),
        (0.40, -0.42, 2.34, 0.55, 0.52, 7, 0.55),
        (0.59, 0.21, 2.48, 0.49, 0.48, 7, 0.71),
        (-0.21, 0.50, 2.43, 0.55, 0.49, 7, 0.56),
        (-0.45, -0.04, 2.69, 0.56, 0.45, 8, 0.87),
        (0.13, -0.03, 2.78, 0.59, 0.44, 8, 1.0),
    ]
    crown(shape, 71, clumps, 2.04, 1.215, 3.266, (0.59, 0.81, 0.09))
    for at, angle in [((-0.91, -0.46, 2.46), 2.2), ((-0.54, -0.38, 3.06), 0.53),
                      ((-0.24, -0.92, 2.42), 2.6), ((0.38, -0.62, 2.88), -0.22),
                      ((0.95, -0.35, 2.57), 2.84), ((0.5, 0.34, 3.07), -0.7)]:
        apple(shape, at, angle)
    return shape.finish(name, palette())


def export(built: bpy.types.Object | list, out_dir: str, blend_dir: str) -> None:
    """Exports a piece (or a house and its door: the first object names the file). The first
    object's origin stays at the footprint's middle; the others keep theirs (the door's hinge)."""
    obs = built if isinstance(built, list) else [built]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.transform_apply(location=ob is obs[0], rotation=True, scale=True)
        ob.select_set(False)
    for ob in obs:
        ob.select_set(True)
    glb = os.path.join(out_dir, obs[0].name + ".glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                              export_texcoords=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, obs[0].name + ".blend"))
    for ob in obs:
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        print("PIECE %s/%s tris=%d size=%.2fx%.2fx%.2f" % (obs[0].name, ob.name, tris, *ob.dimensions))


def main() -> None:
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    builders = [(n, lambda n=n: house(n, HOUSES[n])) for n in HOUSES]
    builders += [("tree", lambda: round_tree("tree")), ("tree-pine", lambda: pine_tree("tree-pine")),
                 ("tree-fruit", lambda: fruit_tree("tree-fruit")), ("bush", lambda: bush_piece("bush"))]
    for name, build in builders:
        if a.names and name not in a.names:
            continue
        clear_scene()
        export(build(), a.out, a.blend_dir)


main()
