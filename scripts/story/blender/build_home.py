"""Builds the player's home in headless Blender: the storybook cottage outside and the tamer's base
inside, as game models, plus the building's facts for the game.

Needs Blender 5.0 or newer (made with 5.3; older ones make materials without nodes). Run from the repo root:
  blender -b --factory-startup -P scripts/story/blender/build_home.py -- \
      --out assets/story/buildings/home --blend-dir <scratch folder>
Writes outside.glb, inside.glb and building.json into --out, and outside.blend and inside.blend into
--blend-dir so an asset check can read them.

The design: outside a storybook cottage, inside the tamer's base.
The building contract every building follows:
- Metres, Godot axes: x east, y up, z south (towards the camera). `at` turns them into Blender's.
- outside.glb: origin at the middle of the footprint on the ground, the door facing +z. The body is
  one mesh with two surfaces, "Palette" (colour from the vertex colours) and "Glow" (window glass and
  the lantern: scripts/story/day_cycle.gd lights them at night). The front door is a mesh of its own,
  "Door", its origin on the hinge (scripts/story/house_life.gd swings it about y, +88 degrees opens
  it inwards into a dark hall).
- inside.glb: origin at the middle of the floor; a room 9 x 7 m with 3 m walls at the back and the
  sides, no front wall, a door gap in the middle of the front. Empty nodes mark what the game fills
  in: Card1..Card4 (the card wall's frames), Badge1..Badge8 (the badge board, empty as built),
  TitanSpot1 (the titan bed), Npc and Counter (nobody stands in the home: a
  visitor would stand behind the planning table, the player in front of it).
- building.json: footprint, door, room, blocks (furniture the tamer cannot walk through) and spots.
Colours are sRGB hex, stored as they are in the vertex colours (see C);
scripts/story/piece_import.gd turns them on when Godot imports the models. Round parts are smooth
shaded (faces meeting at under SMOOTH_ANGLE share normals), boxes stay crisp. The outside has no
textures. The inside is painted (room_paint.py) and lit (room_finish.py): two meshes, Room and Base, each with a
colour texture baked from its vertex colours and its parts' paints and one of its lamplight, carried in
inside.glb (the vertex colours turn white). The bake runs Cycles on the CPU (about three minutes).
"""

import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piece_kit  # noqa: E402  (args and clear_scene)
import room_finish  # noqa: E402  (the inside's light)
import room_kit  # noqa: E402  (the parts the rooms share are built in its Kit)
import room_paint  # noqa: E402  (the inside's paint)
import room_parts  # noqa: E402  (the walls, windows and lamps the rooms share)

RNG = random.Random(7)
# Faces meeting at less than this share their normals (round parts look round); a box's 45 degree
# chamfer stays a crisp edge.
SMOOTH_ANGLE = math.radians(40.0)

# ---------------------------------------------------------------- the home's measures (game axes)
# Footprint limit for the home: 6.0 x 4.5 m. Everything, the roof's overhang and the porch step
# included, stays inside it (tests/story/test_building_home.gd checks the models' bounds).
FOOT_X, FOOT_Z = 6.0, 4.5
WALL_HX = 2.4                 # walls from x -2.4 to 2.4
WALL_FRONT, WALL_BACK = 1.0, -1.8
PLINTH_TOP = 0.35             # stone base; the doorway's floor
FRONT_WALL_TOP = 2.8
RIDGE_Z, RIDGE_Y = -0.4, 4.95
EAVE_RUN = 1.68               # ridge to the back eave, along z (the back eave at z -2.08)
EAVE_FRONT = 1.15             # the front eave, short so the follow camera sees the whole front
ROOF_HX = 2.95
# The doorway: an arch DOOR_W wide, centred on DOOR_X, its top DOOR_TOP; the door is DOOR_GAP
# narrower each side so it never touches the opening.
DOOR_X, DOOR_W, DOOR_TOP = 0.7, 1.0, 2.25
DOOR_GAP, DOOR_THICK = 0.02, 0.06
FRONT_PLATE = 0.1             # the front wall's thickness (z from WALL_FRONT - 0.1 to WALL_FRONT)
HALL_BACK = -0.25
HALL_LIFT = 0.003             # the hall floor over the stone base (under the door, PLINTH_TOP + 0.005)

# Inside: the room (the contract's 9 x 7 m, 3 m walls).
ROOM_W, ROOM_D, ROOM_H = 9.0, 7.0, 3.0


def roof_y(z: float) -> float:
    """The roof plane's height (its underside) over z."""
    return RIDGE_Y - abs(z - RIDGE_Z) * slope()


def slope() -> float:
    """Rise per metre of the main roof: through the front wall's top and the ridge."""
    return (RIDGE_Y - FRONT_WALL_TOP) / (WALL_FRONT - RIDGE_Z)


# ---------------------------------------------------------------- colour and axes
def C(hex_: str, shade: float = 1.0) -> tuple:
    """A colour (sRGB hex) as stored in the vertex colours, times `shade`. Stored as the sRGB
    values themselves: piece_import.gd has Godot read vertex colours as sRGB (stored linear, every
    dark colour comes out near black)."""
    return tuple(min(1.0, int(hex_[i:i + 2], 16) / 255 * shade) for i in (0, 2, 4))


def at(x: float, up: float, south: float) -> Vector:
    """Game axes to Blender's."""
    return Vector((x, -south, up))


# ---------------------------------------------------------------- the kit
def material(name: str) -> bpy.types.Material:
    """Base colour from the vertex colours (Godot's import adds the rest: piece_import.gd)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_backface_culling = True
        nodes = mat.node_tree.nodes
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.85
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Color"
        mat.node_tree.links.new(colour.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


class Kit:
    """Collects coloured parts in game axes; `finish` joins them into one mesh (Palette + Glow).
    A painted kit (the inside) also records each part's paint (PAINTS) and, for wood, the way its
    grain runs; `paint_and_bake` then bakes the painted look into one colour texture."""

    def __init__(self, name: str, painted: bool = False) -> None:
        self.name = name
        self.parts: list = []
        self.painted = painted

    def add(self, bm: bmesh.types.BMesh, colour: tuple, glow: bool = False, recalc: bool = True,
            paint: str | None = None, grain: Vector | None = None) -> None:
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if self.painted:
            if bm.verts.layers.float_vector.get("Quilt") is None:
                bm.verts.layers.float_vector.new("Quilt")
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        if self.painted:
            kind = paint or PAINT_OF.get(colour, "plain")
            me.materials.append(room_paint.bake_material(kind))
            glows = me.attributes.new("glow", "INT", "FACE")
            glows.data.foreach_set("value", [1 if glow else 0] * len(me.polygons))
            way = me.attributes.new("Grain", "FLOAT_VECTOR", "POINT")
            g = (grain.normalized() if grain is not None and grain.length > 0 else Vector((0.0, 0.0, 0.0)))
            way.data.foreach_set("vector", [*g] * len(me.vertices))
        else:
            me.materials.append(material("Palette"))
            me.materials.append(material("Glow"))
            for poly in me.polygons:
                poly.material_index = 1 if glow else 0
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        attr.data.foreach_set("color", [*colour, 1.0] * len(me.loops))
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.parts.append(ob)

    def box(self, c: tuple, size: tuple, colour: tuple, bevel: float = 0.0, rot: tuple = (0.0, 0.0, 0.0),
            glow: bool = False, seg: int = 1, paint: str | None = None) -> None:
        """A box round c (x, up, south), size (x, up, south), edges cut by `bevel`, turned by `rot`
        (a Blender euler). `seg` > 1 rounds the cut edges (soft things:
        bedding, cushions, the backpack); 1 leaves a crisp chamfer (wood, frames)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[2], size[1], 1.0)))
        bevel = min(bevel, min(size) * 0.4)
        if bevel > 0.002:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, profile=0.5, affect="EDGES",
                            clamp_overlap=True)
        self._place(bm, c, rot)
        # Wood grain runs along the box's longest side.
        from mathutils import Euler
        longest = max(range(3), key=lambda i: size[i])
        way = Euler(rot).to_matrix() @ at(*[1.0 if i == longest else 0.0 for i in range(3)])
        self.add(bm, colour, glow, paint=paint, grain=way)

    def frame_box(self, centre: Vector, axes: Matrix, size: tuple, colour: tuple) -> None:
        """A box in Blender space: `axes` columns are its local x, y, z."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*size, 1.0)))
        bmesh.ops.transform(bm, matrix=axes.to_4x4(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=centre, verts=bm.verts)
        self.add(bm, colour)

    def cyl(self, c: tuple, r: float, h: float, colour: tuple, r2: float | None = None, seg: int = 32,
            rot: tuple = (0.0, 0.0, 0.0), glow: bool = False, paint: str | None = None) -> None:
        """An upright cylinder (or cone, r2) round c, turned by `rot`."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                              radius2=r if r2 is None else r2, depth=h)
        if r2 == 0.0:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        self._place(bm, c, rot)
        from mathutils import Euler
        self.add(bm, colour, glow, paint=paint, grain=Euler(rot).to_matrix() @ Vector((0.0, 0.0, 1.0)))

    def disc(self, c: tuple, r: float, colour: tuple, thick: float = 0.08, seg: int = 32, glow: bool = False) -> None:
        """A disc facing south."""
        self.cyl(c, r, thick, colour, seg=seg, rot=(math.pi / 2.0, 0.0, 0.0), glow=glow)

    def ball(self, c: tuple, r: float, colour: tuple, sq: tuple = (1.0, 1.0, 1.0), sub: int = 2,
             lumpy: float = 0.0, glow: bool = False, paint: str | None = None) -> None:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
        for v in bm.verts:
            if lumpy:
                v.co *= 1.0 + RNG.uniform(-lumpy, lumpy)
            v.co = Vector((v.co.x * sq[0], v.co.y * sq[2], v.co.z * sq[1]))
        self._place(bm, c, (0.0, 0.0, 0.0))
        self.add(bm, colour, glow, paint=paint)

    def pillow(self, c: tuple, half: tuple, colour: tuple, square: float = 0.45, paint: str | None = None) -> None:
        """A soft squarish shape (a pillow, a backpack, a cushion): a sphere pushed out towards a
        box (`square` 0 is a ball, nearer 1 a box with round corners), half sizes (x, up, south)."""
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=9, radius=1.0)
        for v in bm.verts:
            q = [math.copysign(abs(a) ** (1.0 - square), a) for a in v.co]
            v.co = Vector((q[0] * half[0], q[1] * half[2], q[2] * half[1]))
        self._place(bm, c, (0.0, 0.0, 0.0))
        self.add(bm, colour, paint=paint)

    def tube(self, points: list, r, colour: tuple, sides: int = 8, loop: bool = False, paint: str | None = None,
             caps: bool = True) -> None:
        """A tube through `points` (game axes); `r` one radius or one per point. A loop closes on
        itself (a rim, a braid); an open tube has its ends closed."""
        radii = list(r) if isinstance(r, (list, tuple)) else [r] * len(points)
        pts = [at(*p) for p in points]
        n = len(pts)
        bm = bmesh.new()
        rings = []
        side0 = None
        for i, p in enumerate(pts):
            if loop:
                d = (pts[(i + 1) % n] - pts[i - 1]).normalized()
            else:
                d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            side = side0 if side0 is not None else d.cross(ref)
            side = (side - d * side.dot(d)).normalized()
            side0 = side
            up = d.cross(side).normalized()
            rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * j / sides) + up * math.sin(2 * math.pi * j / sides)) * radii[i])
                          for j in range(sides)])
        pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if loop else [])
        for a, b in pairs:
            for j in range(sides):
                bm.faces.new((a[j], b[j], b[(j + 1) % sides], a[(j + 1) % sides]))
        if not loop and caps:
            for ring in (rings[0], rings[-1]):
                bm.faces.new(ring)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        self.add(bm, colour, paint=paint, grain=(pts[-1] - pts[0]) if not loop else None)

    def lathe(self, x: float, south: float, profile: list, colour: tuple, seg: int = 32, sq: float = 1.0,
              paint: str | None = None) -> None:
        """Turned round an upright axis at (x, south): profile [(radius, up)] from the bottom up; a
        radius of 0 closes that end. `sq` stretches it along x (an oval)."""
        bm = bmesh.new()
        rings = []
        for r, y in profile:
            if r <= 1e-6:
                rings.append([bm.verts.new(at(x, y, south))])
                continue
            rings.append([bm.verts.new(at(x + r * sq * math.cos(2 * math.pi * j / seg), y, south + r * math.sin(2 * math.pi * j / seg)))
                          for j in range(seg)])
        for a, b in zip(rings, rings[1:]):
            for j in range(seg):
                k2 = (j + 1) % seg
                if len(a) == 1:
                    bm.faces.new((a[0], b[k2], b[j]))
                elif len(b) == 1:
                    bm.faces.new((a[j], a[k2], b[0]))
                else:
                    bm.faces.new((a[j], a[k2], b[k2], b[j]))
        self.add(bm, colour, paint=paint, grain=Vector((0.0, 0.0, 1.0)))

    def plate(self, outline: list, z0: float, z1: float, colour: tuple, glow: bool = False,
              x_off: float = 0.0, paint: str | None = None) -> None:
        """A flat shape: `outline` (x, up) points anticlockwise seen from the south, from z0 to z1."""
        from mathutils.geometry import tessellate_polygon
        bm = bmesh.new()
        front = [bm.verts.new(at(x + x_off, y, z1)) for x, y in outline]
        back = [bm.verts.new(at(x + x_off, y, z0)) for x, y in outline]
        # The faces as triangles (the shape may be concave, like a wall round an arched doorway).
        for tri in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in outline]]):
            bm.faces.new([front[i] for i in tri])
            bm.faces.new([back[i] for i in reversed(tri)])
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((front[i], back[i], back[j], front[j]))
        self.add(bm, colour, glow, paint=paint, grain=Vector((1.0, 0.0, 0.0)))

    def side_plate(self, outline: list, x0: float, x1: float, colour: tuple, open_side: int | None = None) -> None:
        """A flat shape: `outline` (south, up) points, from x0 to x1 (the walls and gables). `open_side`
        i leaves out the side between points i and i + 1; faces then turn out from the middle by hand."""
        bm = bmesh.new()
        a = [bm.verts.new(at(x0, y, z)) for z, y in outline]
        b = [bm.verts.new(at(x1, y, z)) for z, y in outline]
        bm.faces.new(a)
        bm.faces.new(list(reversed(b)))
        n = len(outline)
        for i in range(n):
            if i == open_side:
                continue
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], ngon_method="EAR_CLIP")
        if open_side is None:
            self.add(bm, colour)
            return
        middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        bm.normal_update()
        for f in bm.faces:
            c = f.calc_center_median()
            out = Vector((c.x, 0.0, 0.0)) if abs(f.normal.x) > 0.5 else Vector((0.0, c.y - middle.y, c.z - middle.z))
            if f.normal.dot(out) < 0.0:
                f.normal_flip()
        self.add(bm, colour, recalc=False)

    def _place(self, bm: bmesh.types.BMesh, c: tuple, rot: tuple) -> None:
        from mathutils import Euler
        bmesh.ops.transform(bm, matrix=Euler(rot).to_matrix().to_4x4(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(*c), verts=bm.verts)

    def finish(self) -> bpy.types.Object:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in self.parts:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0]
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = self.name
        ob.data.name = self.name
        if self.painted:
            for poly in ob.data.polygons:
                poly.use_smooth = True
            ob.data.set_sharp_from_angle(angle=SMOOTH_ANGLE)
            ob.data.color_attributes.active_color = ob.data.color_attributes["Color"]
            return ob
        if not any(p.material_index == 1 for p in ob.data.polygons):
            ob.data.materials.pop(index=1)
        for poly in ob.data.polygons:
            poly.use_smooth = True
        ob.data.set_sharp_from_angle(angle=SMOOTH_ANGLE)
        ob.data.color_attributes.active_color = ob.data.color_attributes["Color"]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(island_margin=0.01)
        bpy.ops.object.mode_set(mode="OBJECT")
        # The UV map only satisfies asset checks; export leaves it out (no textures).
        ob.data.uv_layers[0].name = "UVMap"
        return ob


def empty(name: str, c: tuple) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, None)
    ob.location = at(*c)
    ob.empty_display_size = 0.2
    bpy.context.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- shared pieces
CREAM = C("f4efe0")
WOOD_DARK = C("7a4a2a")
WOOD = C("a8774a")
WOOD_MID = C("8a5a36")
GOLD = C("ffd640")
LEAVES = [C("3f7a22"), C("528c29"), C("6aa232")]
FLOWERS = [C("f56bad"), C("f7f5e6"), C("ffd640")]
NAVY = C("2b3566")
LINEN = C("f7f3e8")
WALL = C("d9e2ea")
FLOOR = [C("6f7f9c"), C("7889a8"), C("65748f")]
# The inside's paint for a colour when a part names none (PAINTS).
PAINT_OF = {WOOD_DARK: "wood", room_parts.BRASS: "metal", WOOD: "wood", WOOD_MID: "wood", LINEN: "fabric", WALL: "plaster",
            **{c: "floor" for c in FLOOR}}


# ---------------------------------------------------------------- the inside's paint
# The inside is painted by room_paint.py and lit by room_finish.py, as the other rooms are.
QUILT_CELL = room_paint.QUILT_CELL


def horned_t(k: Kit, x: float, up: float, south: float, s: float = 1.0) -> None:
    """Our own horned T badge, the game's mark."""
    pale = C("e8eef5")
    k.disc((x, up, south), 0.36 * s, NAVY, 0.07)
    k.box((x, up - 0.04 * s, south + 0.06), (0.09 * s, 0.34 * s, 0.05), pale, 0.01)
    k.box((x, up + 0.12 * s, south + 0.06), (0.34 * s, 0.08 * s, 0.05), pale, 0.01)
    for side in (-1, 1):
        k.box((x + side * 0.2 * s, up + 0.21 * s, south + 0.06), (0.07 * s, 0.17 * s, 0.05), pale, 0.01,
              rot=(0.0, side * 0.45, 0.0))


def bush(k: Kit, x: float, south: float, r: float) -> None:
    """Three leafy clumps with flowers on the camera's side."""
    for dx, ds, f in ((0.0, 0.0, 1.0), (-0.7, 0.15, 0.7), (0.7, 0.1, 0.72)):
        k.ball((x + dx * r, r * f * 0.7, south + ds * r), r * f, RNG.choice(LEAVES), sub=3, lumpy=0.05)
    # Flowers half sunk in the big clump's face, round the side the camera sees.
    for i in range(9):
        a, b = 0.3 + i * 2.54 / 8, (0.25, 0.75, 0.5)[i % 3]
        d = Vector((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b))) * r * 0.97
        k.ball((x + d.x, r * 0.7 + d.y, south + d.z), 0.06, FLOWERS[i % 3], sub=1)


def leaf(k: Kit, base: tuple, angle: float, reach: float, rise: float, droop: float, width: float,
         colour: tuple) -> None:
    """One long leaf from `base` (game axes) out along `angle` (radians from +x towards +z):
    rising, then arching over and drooping `droop` at its tip, widest a little past its middle and
    folded along its vein, so it catches the light on one half."""
    n = 9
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
    for a, b in zip(rows, rows[1:]):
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
    k.add(bm, colour, paint="plain", grain=None, recalc=False)


def plant(k: Kit, x: float, south: float) -> None:
    """A leafy house plant in a terracotta pot with a rolled rim: a dozen long leaves arching out
    over it, filling an oval 0.42 m east-west and 0.33 m north-south round the pot (its block)."""
    pot = C("c4724a")
    k.lathe(x, south, [(0.0, 0.0), (0.16, 0.0), (0.19, 0.03), (0.22, 0.33), (0.255, 0.35), (0.265, 0.4),
                       (0.25, 0.43), (0.225, 0.42), (0.215, 0.39), (0.0, 0.39)], pot, seg=32)
    k.cyl((x, 0.395, south), 0.214, 0.01, C("4a3020"), seg=32)
    rng = random.Random(11)
    for i in range(13):
        a = 2 * math.pi * i / 13 + rng.uniform(-0.15, 0.15)
        inner = i % 3 == 0
        # The reach that keeps the tip inside the oval, the leaf's width included.
        edge = 1.0 / math.sqrt((math.cos(a) / 0.4) ** 2 + (math.sin(a) / 0.31) ** 2) - 0.05
        reach = edge * (0.55 if inner else 0.95)
        k_base = (x + 0.04 * math.cos(a), 0.4, south + 0.04 * math.sin(a))
        leaf(k, k_base, a, reach, 0.75 if inner else 0.55, 0.15 if inner else 0.38, 0.07 if inner else 0.085,
             LEAVES[(i + (1 if inner else 0)) % 3])


# ---------------------------------------------------------------- the cottage (outside)
def arch_outline(cx: float, half: float, floor: float, top: float, steps: int = 16) -> list:
    """An arch's points, from its bottom left, up over the round top, to its bottom right."""
    spring = top - half
    pts = [(cx - half, floor)]
    for i in range(steps + 1):
        a = math.pi - math.pi * i / steps
        pts.append((cx + half * math.cos(a), spring + half * math.sin(a)))
    pts.append((cx + half, floor))
    return pts


def roof_slope(k: Kit, eave_a: tuple, eave_b: tuple, ridge_b: tuple, ridge_a: tuple, reds: list,
               rows: int, skip=None, trim: float = 0.0) -> None:
    """A tiled slope: a dark slab and over it staggered rows of tiles, each tilted so its lower edge
    stands proud of the row above (a shingled look). `skip(x, up)` (Blender x and up) leaves tiles out (under a dormer).
    `trim` shortens the slab at both ends, so where two slopes cross at a ridge their ends never lie in
    one plane (that would flicker)."""
    ea, eb, rb, ra = [at(*p) for p in (eave_a, eave_b, ridge_b, ridge_a)]
    u = (eb - ea).normalized()
    v = (ra - ea).normalized()
    n = u.cross(v)
    if n.z < 0.0:
        n.negate()
        u.negate()
        ea, eb, ra, rb = eb, ea, rb, ra
    width, length = (eb - ea).length, (ra - ea).length
    axes = Matrix((u, v, n)).transposed()
    k.frame_box(ea + u * width / 2 + v * length / 2 + n * 0.04, axes, (width - 2 * trim, length, 0.08), reds[-1])
    tilt = Matrix.Rotation(-0.12, 3, "X")
    row = length / rows
    for i in range(rows):
        count = max(1, round(width / 0.5))
        tw = width / count
        for j in range(count + (i % 2)):
            # A tile at a slope's end stops short of it by a little more on every other row, so the
            # end faces of overlapping rows never lie in one plane.
            end = trim + 0.004 * (i % 2)
            u0 = max(end, (j - 0.5 * (i % 2)) * tw)
            u1 = min(width - end, (j + 1 - 0.5 * (i % 2)) * tw)
            if u1 - u0 < 0.08:
                continue
            mid = ea + u * (u0 + u1) / 2 + v * (i + 0.6) * row + n * (0.08 + 0.025 + row * 0.6 * 0.12)
            if skip is not None and skip(mid.x, mid.z):
                continue
            k.frame_box(mid, axes @ tilt, (u1 - u0 - 0.025, row * 1.2, 0.05), RNG.choice(reds[:3]))


def window(k: Kit, x: float, up: float, south: float, w: float = 1.0, h: float = 0.95, shutters: tuple | None = None,
           flowers: bool = True) -> None:
    k.box((x, up, south), (w + 0.16, h + 0.16, 0.1), CREAM)
    k.box((x, up, south + 0.04), (w, h, 0.06), C("ffe2a0"), glow=True)
    k.box((x, up, south + 0.08), (0.06, h - 0.02, 0.05), CREAM, 0.01)
    k.box((x, up, south + 0.083), (w - 0.02, 0.06, 0.056), CREAM, 0.01)
    if shutters:
        for side in (-1, 1):
            k.box((x + side * (w / 2 + 0.27), up, south + 0.05), (0.34, h + 0.1, 0.07), shutters, 0.015)
            for dz in (-0.2, 0.2):
                k.box((x + side * (w / 2 + 0.27), up + dz, south + 0.095), (0.26, 0.05, 0.03), C("246a42"))
    if flowers:
        k.box((x, up - h / 2 - 0.19, south + 0.14), (w + 0.2, 0.2, 0.26), WOOD_MID, 0.02)
        for i in range(9):
            fx = x - w / 2 + i * w / 8
            k.ball((fx, up - h / 2 - 0.06, south + 0.16), 0.07, C("528c29"), sub=1)
            k.ball((fx, up - h / 2 + 0.01, south + 0.2), 0.045, RNG.choice(FLOWERS), sub=1)


def round_window(k: Kit, x: float, up: float, south: float, r: float) -> None:
    k.disc((x, up, south), r + 0.1, CREAM, 0.1)
    k.disc((x, up, south + 0.05), r, C("ffe2a0"), 0.06, glow=True)
    k.box((x, up, south + 0.1), (0.06, r * 2, 0.04), CREAM, 0.01)
    k.box((x, up, south + 0.103), (r * 2, 0.06, 0.046), CREAM, 0.01)


def door_hinge() -> tuple:
    """The door's hinge (its origin), game axes: the doorway's left side, on the inside face of the
    closed door, at the doorway's floor."""
    return (DOOR_X - DOOR_W / 2 + DOOR_GAP, PLINTH_TOP + 0.005, WALL_FRONT - FRONT_PLATE / 2 - DOOR_THICK / 2)


def door_leaf() -> bpy.types.Object:
    """The front door, built round its hinge: an arched plank door running along +x, its outside
    facing +z, with plank lines and a brass knob."""
    k = Kit("Door")
    half = DOOR_W / 2 - DOOR_GAP
    floor, top = 0.0, DOOR_TOP - PLINTH_TOP - 0.005 - DOOR_GAP
    # Local axes: x from the hinge, z out of the house; the leaf from z 0 (inside face) to DOOR_THICK.
    k.plate(arch_outline(half, half, floor, top), 0.0, DOOR_THICK, C("9a5a2e"))
    for i in (-1, 0, 1):
        px = half + i * half * 2 / 3.4
        k.box((px, (top - 0.1) * 0.46, DOOR_THICK + 0.008), (0.03, (top - 0.1) * 0.84, 0.02), C("6b3c1f"))
    k.ball((half * 2 - 0.13, 0.9, DOOR_THICK + 0.04), 0.055, GOLD, sub=2)
    ob = k.finish()
    hx, hy, hz = door_hinge()
    ob.location = at(hx, hy, hz)
    return ob


def outside() -> list:
    k = Kit("Cottage")
    # The reds are deep: under the warm sun and the grade lighter ones read orange.
    reds = [C("d8432a", 0.86), C("c93a24", 0.86), C("e45230", 0.86), C("7a1e10")]
    plaster, stone = C("f3e3bd"), C("c5c0b8")
    # Stone base, a row of stones along its front (not behind the porch).
    k.box((0.0, PLINTH_TOP / 2, (WALL_FRONT + WALL_BACK) / 2), (2 * WALL_HX + 0.2, PLINTH_TOP, WALL_FRONT - WALL_BACK + 0.2), stone, 0.05)
    for i in range(12):
        sx = -WALL_HX + 0.05 + i * 0.425
        if DOOR_X - 1.15 < sx < DOOR_X + 1.15:
            continue
        k.box((sx, 0.18, WALL_FRONT + 0.12), (0.38, 0.26 + RNG.uniform(-0.04, 0.04), 0.06),
              RNG.choice([C("a9a49b"), C("b9b4ab"), C("d3cec5")]), 0.025)
    # Walls: the body (sides with their gables and the back) and the front wall with the arched doorway.
    front_in = WALL_FRONT - FRONT_PLATE
    outline = [(front_in, PLINTH_TOP), (WALL_BACK, PLINTH_TOP), (WALL_BACK, roof_y(WALL_BACK) - 0.01),
               (RIDGE_Z, RIDGE_Y - 0.01), (front_in, roof_y(front_in) - 0.01)]
    k.side_plate(outline, -WALL_HX, WALL_HX, plaster, open_side=4)
    arch = arch_outline(DOOR_X, DOOR_W / 2, PLINTH_TOP, DOOR_TOP)
    wall = [(-WALL_HX, PLINTH_TOP)] + arch + [(WALL_HX, PLINTH_TOP), (WALL_HX, FRONT_WALL_TOP), (-WALL_HX, FRONT_WALL_TOP)]
    k.plate(wall, front_in, WALL_FRONT, plaster)
    # The dark hall behind the doorway: a box with its faces turned inwards, open at the front.
    hall = C("120d0c")
    bm = bmesh.new()
    hz0 = front_in + 0.002
    # Its floor lies just above the stone base's top (and under the door), so the base's pale top never
    # shows in the doorway (with the floor 5 mm under it, the sunlit stone reads as a hole).
    hall_floor, hall_top = PLINTH_TOP + HALL_LIFT, DOOR_TOP + 0.005
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((DOOR_W + 0.01, hz0 - HALL_BACK, hall_top - hall_floor, 1.0)))
    bmesh.ops.translate(bm, vec=at(DOOR_X, (hall_top + hall_floor) / 2, (hz0 + HALL_BACK) / 2), verts=bm.verts)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y < -0.9], context="FACES")
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    k.add(bm, hall, recalc=False)
    # The doorway's sill, through the front wall's thickness, dark too: the stone base under it would
    # show as a pale strip in front of the hall.
    k.box((DOOR_X, hall_floor - 0.001, (front_in + WALL_FRONT) / 2), (DOOR_W + 0.01, 0.002, WALL_FRONT - front_in + 0.004), hall)
    # Timber framing on the front.
    for x in (-WALL_HX, -0.3, 1.55, WALL_HX):
        k.box((x, (PLINTH_TOP + FRONT_WALL_TOP - 0.1) / 2, WALL_FRONT + 0.03), (0.16, FRONT_WALL_TOP - 0.1 - PLINTH_TOP, 0.07), WOOD_DARK)
    k.box((0.0, FRONT_WALL_TOP - 0.09, WALL_FRONT + 0.035), (2 * WALL_HX + 0.1, 0.2, 0.08), WOOD_DARK)
    for x in (-WALL_HX, WALL_HX):
        k.box((x, (PLINTH_TOP + 0.01 + 2.75) / 2, WALL_BACK), (0.16, 2.75 - PLINTH_TOP - 0.01, 0.16), WOOD_DARK)
    # The arched door frame, the badge over it, the lantern.
    outer = arch_outline(DOOR_X, DOOR_W / 2 + 0.12, PLINTH_TOP, DOOR_TOP + 0.12)
    inner = arch_outline(DOOR_X, DOOR_W / 2 - 0.01, PLINTH_TOP, DOOR_TOP - 0.01)
    k.plate(outer + list(reversed(inner)), WALL_FRONT - 0.01, WALL_FRONT + 0.08, CREAM)
    horned_t(k, DOOR_X, 2.53, WALL_FRONT + 0.06, 0.44)
    k.box((DOOR_X + 0.85, 2.0, WALL_FRONT + 0.11), (0.05, 0.05, 0.24), C("3a3434"))
    k.box((DOOR_X + 0.85, 1.95, WALL_FRONT + 0.2), (0.2, 0.05, 0.2), C("3a3434"), 0.01)
    k.ball((DOOR_X + 0.85, 1.8, WALL_FRONT + 0.2), 0.13, C("ffd27a"), sub=2, glow=True)
    # Windows: the big one with shutters and flowers, the small one, one in each gable side, one at the back.
    window(k, -1.35, 1.5, WALL_FRONT + 0.04, shutters=C("2e7d4f"))
    window(k, 1.98, 1.6, WALL_FRONT + 0.04, w=0.5, h=0.75, flowers=False)
    for side in (-1, 1):
        x = side * (WALL_HX + 0.04)
        k.box((x, 1.55, -0.45), (0.1, 0.86, 0.86), CREAM)
        k.box((x + side * 0.03, 1.55, -0.45), (0.06, 0.7, 0.7), C("ffe2a0"), glow=True)
        k.box((x + side * 0.06, 1.55, -0.45), (0.05, 0.68, 0.05), CREAM)
        k.box((x + side * 0.063, 1.55, -0.45), (0.056, 0.05, 0.68), CREAM)
        k.box((side * (WALL_HX + 0.05), 3.4, RIDGE_Z), (0.1, 0.5, 0.5), CREAM, rot=(math.pi / 4, 0.0, 0.0))
        k.box((side * (WALL_HX + 0.08), 3.4, RIDGE_Z), (0.06, 0.36, 0.36), C("ffe2a0"), rot=(math.pi / 4, 0.0, 0.0),
              glow=True)
    k.box((-1.0, 1.55, WALL_BACK - 0.04), (0.86, 0.86, 0.1), CREAM)
    k.box((-1.0, 1.55, WALL_BACK - 0.07), (0.7, 0.7, 0.06), C("ffe2a0"), glow=True)
    # The roof: two tiled slopes, the dormer's out of the front one, a beam on the ridge.
    eave_front, eave_back = EAVE_FRONT, RIDGE_Z - EAVE_RUN
    dormer_x0, dormer_x1 = -2.05, -0.45
    dormer_ridge = 4.62
    dmid = (dormer_x0 + dormer_x1) / 2

    def under_dormer(bx: float, up: float) -> bool:
        """Tiles the dormer covers: over its width, from its front's foot up to its own roof, whose
        height falls from the ridge over its middle to its eaves (a tile above that line stays)."""
        half = (dormer_x1 - dormer_x0) / 2 + 0.15
        off = abs(bx - dmid)
        if off > half - 0.1 or up < FRONT_WALL_TOP + 0.12:
            return False
        return up < 3.92 + (dormer_ridge - 3.92) * (1.0 - off / half) - 0.05

    roof_slope(k, (-ROOF_HX, roof_y(eave_front), eave_front), (ROOF_HX, roof_y(eave_front), eave_front),
               (ROOF_HX, RIDGE_Y, RIDGE_Z), (-ROOF_HX, RIDGE_Y, RIDGE_Z), reds, 8, skip=under_dormer)
    roof_slope(k, (-ROOF_HX, roof_y(eave_back), eave_back), (ROOF_HX, roof_y(eave_back), eave_back),
               (ROOF_HX, RIDGE_Y, RIDGE_Z), (-ROOF_HX, RIDGE_Y, RIDGE_Z), reds, 9, trim=0.004)
    k.box((0.0, RIDGE_Y + 0.17, RIDGE_Z), (2 * ROOF_HX + 0.02, 0.2, 0.26), WOOD_DARK, 0.05)
    # The dormer: a box standing on the front wall's top, its back sunk in the roof.
    dz0, dz1 = WALL_FRONT - 0.04, -0.6
    k.box((dmid, (FRONT_WALL_TOP + 4.0) / 2, (dz0 + dz1) / 2), (dormer_x1 - dormer_x0, 4.0 - FRONT_WALL_TOP, dz0 - dz1), plaster)
    k.plate([(dormer_x0 + 0.05, 4.0), (dormer_x1 - 0.05, 4.0), (dmid, dormer_ridge - 0.06)], dz0 - 0.5, dz0, plaster)
    round_window(k, dmid, 3.42, dz0, 0.34)
    for i, x0 in enumerate((dormer_x0 - 0.15, dormer_x1 + 0.15)):
        roof_slope(k, (x0, 3.92, dz0 + 0.12), (x0, 3.92, dz1), (dmid, dormer_ridge, dz1), (dmid, dormer_ridge, dz0 + 0.12),
                   reds, 4, trim=0.004 * i)
    # Chimney at the back right.
    cz = -1.25
    k.box((1.6, 4.4, cz), (0.6, 1.9, 0.6), C("b56a4c"), 0.04)
    k.box((1.6, 5.4, cz), (0.76, 0.18, 0.76), stone, 0.03)
    k.box((1.6, 5.5, cz), (0.4, 0.04, 0.4), C("2a2222"))
    # Porch deck and step in front of the door, bushes at the front corners.
    k.box((DOOR_X, PLINTH_TOP / 2, WALL_FRONT + 0.42), (1.9, PLINTH_TOP, 0.84), WOOD, 0.03)
    k.box((DOOR_X, 0.09, WALL_FRONT + 1.03), (2.1, 0.18, 0.38), WOOD, 0.02)
    for i in range(4):
        k.box((DOOR_X, PLINTH_TOP + 0.004, WALL_FRONT + 0.1 + i * 0.21), (1.86, 0.01, 0.015), WOOD_MID)
    bush(k, -2.35, WALL_FRONT + 0.6, 0.42)
    bush(k, 2.35, WALL_FRONT + 0.6, 0.42)
    body = k.finish()
    return [body, door_leaf()]


# ---------------------------------------------------------------- the tamer's base (inside)
INSIDE_BLOCKS = [
    # [cx, cz, w, d] (or [cx, cz, w, d, corner radius]) in game axes: furniture the tamer cannot walk through.
    [-2.875, -2.3, 3.25, 2.4],  # the loft, the desk and stool under it
    [-0.9, -0.95, 0.9, 0.8, 0.15],  # the ladder (its rails lean west to the loft)
    [0.3, -0.5, 2.3, 1.5],    # the planning table
    [3.3, 1.05, 2.0, 2.0, 1.0],  # the titan bed (round: its rim reaches 0.98 m)
    [-4.0, 1.6, 0.8, 0.8],    # the crate
    [4.05, 2.8, 0.84, 0.68, 0.3],  # the plant and its leaves (rounded)
    [4.27, -1.2, 0.46, 0.7, 0.12],  # the backpack on its peg (it hangs at the tamer's height)
    [3.0, -3.36, 2.56, 0.28],  # the shelf under the card wall
]
NPC_SPOT = (0.3, -1.65)
COUNTER_SPOT = (0.3, 0.65)


SIZE = (ROOM_W, ROOM_D)
WAINSCOT = 0.94
BOARD_WHITE = C("e9e4da")
STAR_PAPER = C("bcd3e6")
FRAME_WHITE = C("f2ede2")
CURTAIN = C("e9b03e")
CORAL = C("d5533c")
BRASS = room_parts.BRASS


def room(k: room_kit.Kit) -> None:
    """The floor of painted boards, the walls (white boards under a blue paper with small stars, a navy
    rail and skirting, a white crown moulding), posts where the room opens, a low sill each side of the
    front's door gap, the doormat and the rug."""
    W, D, H = ROOM_W, ROOM_D, ROOM_H
    room_parts.planks(k, SIZE, tuple(FLOOR), 7, top=0.02)
    k.box((0.0, H / 2, -D / 2 - 0.16), (W + 0.6, H, 0.3), NAVY, 0.0, segments=1)
    for side in (-1, 1):
        k.box((side * (W / 2 + 0.16), H / 2, 0.02), (0.3, H - 0.01, D), NAVY, 0.0, segments=1)
        x, wide = side * (W / 4 + 0.55), W / 2 - 1.1
        k.box((x, 0.125, D / 2 + 0.1), (wide - 0.02, 0.27, 0.2), BOARD_WHITE, 0.02, segments=2, paint="boards")
        k.box((x, 0.28, D / 2 + 0.1), (wide, 0.05, 0.24), NAVY, 0.02, segments=2, paint="wood")
    room_parts.wall_faces(k, SIZE, WAINSCOT, H, 0.0, STAR_PAPER, "paper-star")
    room_parts.wall_faces(k, SIZE, 0.0, WAINSCOT, 0.02, BOARD_WHITE, "boards")
    room_parts.skirting(k, SIZE, NAVY, 0.2, 0.06)
    room_parts.rail(k, SIZE, WAINSCOT, NAVY, 0.06, 0.06)
    room_parts.cornice(k, SIZE, H, FRAME_WHITE, CORAL, 0.06)
    room_parts.corner_posts(k, SIZE, H, BOARD_WHITE, NAVY)
    # The mat and the rug, over boards 1 cm higher than the other rooms'.
    flat = room_kit.Kit(painted=True)
    room_parts.mat(flat, 0.0, D / 2 - 0.35, 1.3, 0.56, CORAL, C("f6e2bd"))
    room_parts.round_rug(flat, 0.0, 1.42, 1.4, 1.4, C("dfe7ec"), NAVY, (C("e9b03e"), CORAL), C("f3ead6"), 16)
    room_parts.pour(k, flat, Matrix.Translation(at(0.0, 0.011, 0.0)))


def board(k: Kit, x: float, half: float, up: float, side: float, middle: float, z0: float, z1: float,
          colour: tuple) -> None:
    """A bed's head or foot board: `side` high at its ends, rising in one soft curve to `middle`."""
    outline = [(x + half, up)]
    for i in range(13):
        t = i / 12
        bx = x + half - 2 * half * t
        outline.append((bx, up + side + (middle - side) * math.sin(math.pi * t)))
    outline.append((x - half, up))
    k.plate(outline, z0, z1, colour)


def _drape(s: float, half: float, r: float) -> tuple:
    """One way across a draped cloth laid flat: `s` from its middle. On the top (|s| <= half) it
    stays where it is; past the edge it rolls over a rounded edge of radius r and hangs straight
    down. Returns (how far out, how far down)."""
    e = abs(s) - half
    if e <= 0.0:
        return s, 0.0
    side = 1.0 if s > 0 else -1.0
    if e <= r * math.pi / 2:
        a = e / r
        return side * (half + r * math.sin(a)), r - r * math.cos(a)
    # Hanging, it flares out a little (so where two sides meet at a corner no points coincide).
    return side * (half + r + 0.08 * (e - r * math.pi / 2)), r + e - r * math.pi / 2


def quilt(k: Kit, x: float, top: float, head: float, foot: float, half: float, drop: float,
          colour: tuple) -> None:
    """A patchwork quilt lying on a mattress (game axes): its top at `top`, from z `head` to `foot`,
    `half` wide each side of x; it hangs `drop` over both sides and the foot. Each patch puffs up
    between its seams; the stitches are painted along them (the "quilt" paint reads the cloth's flat
    coordinates, kept in the Quilt layer)."""
    r, puff, step = 0.045, 0.022, 0.05
    hang = r * math.pi / 2 + drop - r
    length = foot - head
    us = [-half - hang + i * (2 * (half + hang)) / round(2 * (half + hang) / step) for i in range(round(2 * (half + hang) / step) + 1)]
    vs = [i * (length + hang) / round((length + hang) / step) for i in range(round((length + hang) / step) + 1)]
    bm = bmesh.new()
    flat = bm.verts.layers.float_vector.new("Quilt")
    grid = []
    for v in vs:
        row = []
        for u in us:
            ox, dx = _drape(u, half, r)
            oz, dz = _drape(v - length / 2, length / 2, r)
            # The head end does not hang (the sheet is turned down over it): only the foot rolls.
            if v < length / 2:
                oz, dz = v - length / 2, 0.0
            vert = bm.verts.new(at(x + ox, top - max(dx, dz), head + length / 2 + oz))
            # Patches: whole ones across the top, counted from its west edge.
            vert[flat] = Vector((u + half, v, 0.0))
            row.append(vert)
        grid.append(row)
    for j in range(len(vs) - 1):
        for i in range(len(us) - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bm.normal_update()
    # Every face is wound the same way: turn them all so the top faces up.
    middle = grid[len(vs) // 3][len(us) // 2].link_faces[0]
    if middle.normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()
    cu, cv = QUILT_CELL
    for row in grid:
        for vert in row:
            fu, fv = vert[flat].x / cu, vert[flat].y / cv
            lift = puff * (math.sin(math.pi * (fu % 1.0)) * math.sin(math.pi * (fv % 1.0))) ** 0.6
            vert.co += vert.normal * lift
    k.add(bm, colour, paint="quilt", recalc=False)


def bed(k: Kit, x: float, up: float, south: float, blanket: tuple) -> None:
    """The tamer's bed, its head to the north: short legs on the floor `up`, a frame, a soft
    mattress, a patchwork quilt draped over the sides and the foot with the sheet rolled down over
    its head end, a plump pillow, and curved head and foot boards (the badge on the head)."""
    frame, linen, pillow = WOOD_MID, LINEN, C("fbf6ea")
    for dx in (-0.6, 0.6):
        for dz in (-1.0, 1.0):
            k.box((x + dx, up + 0.08, south + dz), (0.1, 0.16, 0.1), WOOD_DARK, 0.02, seg=2)
    k.box((x, up + 0.25, south - 0.01), (1.35, 0.2, 2.16), frame, 0.03, seg=2)
    k.box((x, up + 0.44, south - 0.03), (1.25, 0.2, 2.0), linen, 0.08, seg=4)
    quilt(k, x, up + 0.555, south - 0.45, south + 0.97, 0.64, 0.19, blanket)
    k.cyl((x, up + 0.585, south - 0.47), 0.055, 1.34, linen, seg=16, rot=(0.0, math.pi / 2, 0.0), paint="fabric")
    k.pillow((x, up + 0.6, south - 0.83), (0.38, 0.1, 0.21), pillow, 0.5, paint="fabric")
    board(k, x, 0.725, up, 0.85, 1.05, south - 1.19, south - 1.07, frame)
    board(k, x, 0.725, up, 0.5, 0.62, south + 1.08, south + 1.2, frame)
    horned_t(k, x, up + 0.8, south - 1.08, 0.5)


# The top of the titan bed's domed cushion, in its middle: TitanSpot1 stands there (a titan's feet).
NEST_TOP = 0.38


def nest(k: Kit, x: float, south: float, colour: tuple) -> None:
    """The titan's bed (as the Medical Center's): a round base with a soft bottom edge, a plump
    rim puffed in eight scallops (its outside at most 0.97 m from the middle, inside its round
    block), and a domed cushion in the middle."""
    k.lathe(x, south, [(0.0, 0.02), (0.72, 0.02), (0.82, 0.05), (0.86, 0.13), (0.82, 0.22), (0.0, 0.22)],
            colour, seg=48, paint="fabric")
    bm = bmesh.new()
    nu, nv, ring = 72, 10, 0.77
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
    k.add(bm, colour, paint="fabric")
    k.lathe(x, south, [(0.64, 0.22), (0.62, 0.29), (0.5, 0.34), (0.3, NEST_TOP - 0.01), (0.0, NEST_TOP)], C("f0dcae"), seg=48,
            paint="fabric")


def backpack(k: Kit, x: float, up: float, south: float) -> None:
    """The tamer's backpack hanging by its loop from a round peg on the east wall (x is the wall's
    face): a soft body, a darker flap with two straps and buckles, a front pocket and side pockets."""
    gold, dark, strap = C("d2a046"), C("b07e30"), C("825632")
    k.cyl((x - 0.08, up + 0.02, south), 0.025, 0.16, WOOD_DARK, seg=12, rot=(0.0, math.pi / 2, 0.0))
    k.ball((x - 0.16, up + 0.02, south), 0.04, WOOD_DARK, sub=2)
    loop = [(x - 0.14, up - 0.06 + 0.1 * math.sin(math.pi * i / 10), south - 0.1 * math.cos(math.pi * i / 10)) for i in range(11)]
    k.tube(loop, 0.014, strap, sides=6)
    k.pillow((x - 0.17, up - 0.43, south), (0.13, 0.34, 0.27), gold, 0.5, paint="fabric")
    k.pillow((x - 0.285, up - 0.25, south), (0.05, 0.16, 0.255), dark, 0.55, paint="fabric")
    for dz in (-0.09, 0.09):
        k.box((x - 0.33, up - 0.39, south + dz), (0.02, 0.22, 0.045), strap, 0.008, seg=2)
        k.box((x - 0.34, up - 0.47, south + dz), (0.025, 0.045, 0.06), GOLD, 0.008, seg=2)
    # The pocket's front 0.4 m off the wall, where its block (INSIDE_BLOCKS) ends less 0.06 m: the
    # block hugs what is seen (tests/story/test_room_walk_home.gd).
    k.pillow((x - 0.34, up - 0.62, south), (0.06, 0.13, 0.18), dark, 0.55, paint="fabric")
    # Side pockets reaching forward to the block's corners (it hugs what is seen there too).
    for side in (-1, 1):
        k.pillow((x - 0.25, up - 0.6, south + side * 0.27), (0.13, 0.12, 0.06), dark, 0.5, paint="fabric")


def toy_ball(k: Kit, x: float, up: float, south: float, r: float) -> None:
    """A Tamer Ball toy (red top, white bottom, a dark band and a white button)."""
    k.ball((x, up, south), r, C("f4efe0"), sub=2, paint="plain")
    k.lathe(x, south, [(r * 1.01, up), (r * 0.98, up + r * 0.25), (r * 0.85, up + r * 0.55),
                       (r * 0.55, up + r * 0.85), (0.0, up + r * 1.01)], C("e1383f"), seg=24)
    k.tube([(x + r * 1.0 * math.cos(2 * math.pi * i / 24), up, south + r * 1.0 * math.sin(2 * math.pi * i / 24)) for i in range(24)],
           r * 0.08, C("2a2a35"), sides=6, loop=True)
    k.disc((x, up, south + r * 0.98), r * 0.22, C("f4efe0"), thick=r * 0.12, seg=16)


def crate(k: Kit, x: float, south: float) -> None:
    """An open toy crate: corner posts, slatted sides with dark gaps, a rim; a Tamer Ball, a plush
    and a rolled poster poke out of it."""
    h, half = 0.6, 0.37
    for dx in (-1, 1):
        for dz in (-1, 1):
            k.box((x + dx * (half - 0.045), h / 2, south + dz * (half - 0.045)), (0.09, h, 0.09), WOOD_DARK, 0.02, seg=2)
    k.box((x, h * 0.45, south), (2 * half - 0.1, h * 0.85, 2 * half - 0.1), C("3e2a1c"))
    for i, y in enumerate((0.1, 0.29, 0.48)):
        for side in (-1, 1):
            k.box((x + side * (half - 0.03), y, south), (0.035, 0.15, 2 * half - 0.12), WOOD, 0.012, seg=2)
            k.box((x, y, south + side * (half - 0.03)), (2 * half - 0.12, 0.15, 0.035), WOOD, 0.012, seg=2)
    for side in (-1, 1):
        k.box((x + side * (half - 0.03), h - 0.02, south), (0.07, 0.05, 2 * half + 0.01), WOOD_MID, 0.015, seg=2)
        k.box((x, h - 0.02, south + side * (half - 0.03)), (2 * half - 0.13, 0.05, 0.07), WOOD_MID, 0.015, seg=2)
    toy_ball(k, x - 0.12, h - 0.02, south + 0.08, 0.13)
    plush = C("7fc4e8")
    k.pillow((x + 0.12, h + 0.04, south - 0.1), (0.15, 0.15, 0.13), plush, 0.15, paint="fabric")
    for side in (-1, 1):
        k.ball((x + 0.12 + side * 0.1, h + 0.17, south - 0.12), 0.05, plush, sub=2, paint="fabric")
        k.ball((x + 0.12 + side * 0.055, h + 0.07, south + 0.025), 0.022, C("1e1614"), sub=1)
    low, high = Vector((x + 0.2, 0.25, south + 0.2)), Vector((x + 0.3, h + 0.28, south + 0.27))
    k.tube([tuple(low), tuple(high)], 0.045, C("f4efe0"), sides=12)
    k.tube([tuple(low.lerp(high, 0.8)), tuple(low.lerp(high, 0.86))], 0.048, C("e1383f"), sides=12)


def play_table(k: Kit, x: float, south: float) -> None:
    """The planning table: a rounded top on an apron and four turned legs, and on it a little
    model of the land: rolling green hills, a river in its valley running to a lake, rock
    mountains with snow on their tops, a few trees, a house and a flag."""
    brown = WOOD_DARK
    k.box((x, 0.6, south), (2.2, 0.1, 1.4), brown, 0.035, seg=2)
    k.box((x, 0.5, south), (2.0, 0.12, 1.2), brown, 0.02, seg=2)
    for dx, dz in ((-0.95, -0.55), (0.95, -0.55), (-0.95, 0.55), (0.95, 0.55)):
        k.lathe(x + dx, south + dz, [(0.0, 0.0), (0.05, 0.0), (0.06, 0.04), (0.045, 0.1), (0.05, 0.3), (0.065, 0.38),
                                     (0.05, 0.45), (0.06, 0.55), (0.0, 0.55)], brown, seg=12)
    # The land: a grid, hills raised and the river's valley sunk.
    river = [(-0.95, -0.35), (-0.55, -0.2), (-0.2, -0.3), (0.15, 0.05), (0.45, 0.2), (0.62, 0.25)]
    hills = [(-0.6, 0.25, 0.22, 0.05), (0.0, -0.35, 0.25, 0.045), (0.5, -0.3, 0.2, 0.04), (-0.3, 0.3, 0.18, 0.035)]

    def river_dist(px: float, pz: float) -> float:
        best = 9.0
        for (ax, az), (bx, bz) in zip(river, river[1:]):
            ab = Vector((bx - ax, bz - az))
            t = max(0.0, min(1.0, Vector((px - ax, pz - az)).dot(ab) / ab.length_squared))
            best = min(best, (Vector((ax, az)) + ab * t - Vector((px, pz))).length)
        return best

    def height(px: float, pz: float) -> float:
        edge = min(1.0 - abs(px) / 1.0, 1.0 - abs(pz) / 0.6) * 8.0
        hgt = sum(hh * math.exp(-((px - hx) ** 2 + (pz - hz) ** 2) / (hr * hr)) for hx, hz, hr, hh in hills)
        hgt -= 0.018 * math.exp(-(river_dist(px, pz) / 0.06) ** 2)
        return 0.022 + hgt * min(1.0, max(0.0, edge))

    bm = bmesh.new()
    nx, nz = 30, 18
    grid = [[bm.verts.new(at(x - 1.0 + 2.0 * i / nx, 0.65 + height(-1.0 + 2.0 * i / nx, -0.6 + 1.2 * j / nz),
                             south - 0.6 + 1.2 * j / nz)) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]))
    k.add(bm, C("8fbf2c"))
    # The river, a ribbon down its valley, and the lake it runs into.
    bm = bmesh.new()
    rows = []
    for i, (px, pz) in enumerate(river):
        a = river[max(i - 1, 0)]
        b = river[min(i + 1, len(river) - 1)]
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        w = 0.035 + 0.01 * i
        rows.append([bm.verts.new(at(x + px - d.y * w * s_, 0.65 + height(px, pz) + 0.006, south + pz + d.x * w * s_)) for s_ in (-1, 1)])
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    k.add(bm, C("52b3d6"))
    k.ball((x + 0.72, 0.655, south + 0.28), 0.17, C("52b3d6"), sq=(1.3, 0.08, 0.85), sub=3)
    for mx, mz, r, tall in ((-0.45, -0.32, 0.17, 0.26), (-0.2, -0.42, 0.13, 0.2), (0.85, -0.38, 0.12, 0.17)):
        y0 = 0.65 + height(mx, mz) - 0.01
        k.lathe(x + mx, south + mz, [(r, y0), (r * 0.75, y0 + tall * 0.35), (r * 0.35, y0 + tall * 0.75), (0.0, y0 + tall)],
                C("a9a49b"), seg=9)
        k.lathe(x + mx, south + mz, [(r * 0.39, y0 + tall * 0.73), (r * 0.2, y0 + tall * 0.88), (0.0, y0 + tall + 0.006)],
                C("f7f5f0"), seg=9)
    trees = [(-0.75, 0.3), (-0.65, 0.42), (-0.4, 0.42), (0.1, 0.35), (0.25, 0.42), (0.6, -0.05), (0.85, 0.0), (-0.85, -0.05)]
    for tx, tz in trees:
        y0 = 0.65 + height(tx, tz)
        k.cyl((x + tx, y0 + 0.02, south + tz), 0.01, 0.05, C("6b4f38"), seg=6)
        k.ball((x + tx, y0 + 0.08, south + tz), 0.045, LEAVES[int((tx + tz) * 10) % 3], sq=(1.0, 1.2, 1.0), sub=2)
    hx, hz = 0.25, -0.1
    y0 = 0.65 + height(hx, hz)
    k.box((x + hx, y0 + 0.035, south + hz), (0.09, 0.07, 0.07), C("f3e3bd"), 0.006, seg=2)
    k.box((x + hx, y0 + 0.085, south + hz), (0.11, 0.05, 0.085), C("c93a24"), 0.008, seg=2)
    fx, fz = 0.0, -0.35
    y0 = 0.65 + height(fx, fz)
    k.cyl((x + fx, y0 + 0.08, south + fz), 0.006, 0.16, C("3a3434"), seg=6)
    k.plate([(x + fx, y0 + 0.16), (x + fx, y0 + 0.11), (x + fx + 0.08, y0 + 0.135)], south + fz - 0.004, south + fz + 0.004,
            C("e1383f"))


def card_wall(k: Kit, x: float, up: float, south: float, count: int, step: float) -> list:
    """Gold frames on the back wall with a shelf under them; each frame's middle is a Card node."""
    spots = []
    for i in range(count):
        px = x + i * step
        k.box((px, up, south), (0.54, 0.76, 0.05), C("d2a046"), 0.02)
        k.box((px, up, south + 0.03), (0.46, 0.68, 0.02), C("ece2cc"))
        spots.append(("Card%d" % (i + 1), (px, up, south + 0.045)))
    mid = x + (count - 1) * step / 2
    k.box((mid, up - 0.45, south + 0.095), (count * step + 0.1, 0.08, 0.26), WOOD_DARK, 0.02)
    return spots


def badge_board(k: Kit, x: float, up: float, south: float) -> list:
    """A navy felt board in a carved frame with eight empty hexagon slots, a brass rim round each (badges
    come with the gyms)."""
    k.box((x, up, south), (2.0, 1.1, 0.08), WOOD_DARK, 0.03, seg=2)
    k.box((x, up + 0.56, south + 0.005), (1.2, 0.07, 0.09), WOOD, 0.02, seg=2)
    k.box((x, up, south + 0.05), (1.82, 0.92, 0.04), NAVY, 0.015, paint="fabric")
    spots = []
    for i in range(8):
        px = x - 0.63 + (i % 4) * 0.42
        pu = up + 0.2 - (i // 4) * 0.4
        k.disc((px, pu, south + 0.074), 0.168, BRASS, 0.02, seg=6)
        k.disc((px, pu, south + 0.08), 0.15, C("1c2344"), 0.03, seg=6)
        spots.append(("Badge%d" % (i + 1), (px, pu, south + 0.1)))
    return spots


def wall_map(k: room_kit.Kit) -> None:
    """The map of the valley (made to hang): a blue sea round green land with a coast line, snow on the
    mountains, woods, a river, towns joined by a dotted way, a compass and pins with a red thread."""
    up, w, h = 1.86, 1.95, 1.15
    room_parts.frame(k, 0.0, up, w, h, WOOD_DARK, C("8fc3cf"), 0.08, 0.055)
    p = room_parts.poly

    def spot(a: float, b: float) -> tuple:
        return (a * w / 2, up + b * h / 2)

    def blob(points: list, grow: float, out: float, c: tuple) -> None:
        n = len(points)
        line = []
        for i in range(n):  # rounded: three points on each corner's curve
            a, b, d = points[i - 1], points[i], points[(i + 1) % n]
            for t in (0.2, 0.5, 0.8):
                q = [((1 - t) ** 2 * (a[j] + b[j]) / 2 + 2 * t * (1 - t) * b[j] + t * t * (b[j] + d[j]) / 2) * grow for j in (0, 1)]
                line.append(spot(*q))
        p(k, line, out, c)

    land = [(-0.86, -0.1), (-0.8, 0.5), (-0.45, 0.78), (-0.1, 0.62), (0.2, 0.84), (0.62, 0.74), (0.86, 0.35), (0.7, 0.02), (0.86, -0.38), (0.5, -0.8),
            (0.12, -0.6), (-0.2, -0.84), (-0.62, -0.68)]
    blob(land, 1.07, 0.0128, C("b9dbd8"))
    blob(land, 1.0, 0.0136, C("f0dfae"))
    blob(land, 0.94, 0.0144, C("a9c46a"))
    blob([(-0.7, 0.05), (-0.6, 0.5), (-0.2, 0.52), (-0.1, 0.1), (-0.4, -0.12)], 1.0, 0.0152, C("86ad4e"))
    blob([(0.15, -0.2), (0.35, 0.1), (0.62, -0.1), (0.66, -0.45), (0.35, -0.6)], 1.0, 0.0152, C("93b858"))
    blob([(0.02, 0.32), (0.25, 0.68), (0.6, 0.6), (0.62, 0.3), (0.3, 0.2)], 1.0, 0.0152, C("cbb98a"))
    # The river to its lake, and hills with snow.
    river = [(0.3, 0.42), (0.12, 0.26), (0.06, 0.02), (-0.1, -0.16), (-0.12, -0.36), (-0.3, -0.5)]
    for a, b in zip(river, river[1:]):
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        nx, ny = -d.y * 0.018, d.x * 0.03
        p(k, [spot(a[0] - nx, a[1] - ny), spot(b[0] - nx, b[1] - ny), spot(b[0] + nx, b[1] + ny), spot(a[0] + nx, a[1] + ny)], 0.016, C("5fa9cc"))
    p(k, room_parts.round_points(*spot(-0.34, -0.52), 0.1, 14, 0.62), 0.0163, C("5fa9cc"))
    for a, b, s in ((0.2, 0.4, 0.13), (0.33, 0.5, 0.17), (0.48, 0.42, 0.14), (0.42, 0.3, 0.1)):
        x, y = spot(a, b)
        p(k, [(x - s * 0.62, y - s * 0.4), (x + s * 0.62, y - s * 0.4), (x, y + s * 0.62)], 0.0168 + s * 0.004, C("8c8494"))
        p(k, [(x, y + s * 0.62), (x - s * 0.2, y + s * 0.28), (x - s * 0.02, y + s * 0.36), (x + s * 0.2, y + s * 0.28)], 0.0178 + s * 0.004, C("fbf8f0"))
    rng = random.Random(3)
    for i in range(16):
        a, b = (rng.uniform(-0.66, -0.24), rng.uniform(0.02, 0.46)) if i < 9 else (rng.uniform(0.25, 0.6), rng.uniform(-0.5, -0.12))
        x, y = spot(a, b)
        p(k, [(x - 0.026, y - 0.02), (x + 0.026, y - 0.02), (x, y + 0.045)], 0.017 + 0.0002 * i, C("4f7f3a") if i % 2 else C("5c8f42"))
    towns = [(-0.56, -0.36), (-0.12, 0.14), (0.24, -0.3), (0.62, 0.12), (0.02, 0.56)]
    for a, b in zip(towns, towns[1:]):
        for t in range(1, 7):
            x, y = spot(a[0] + (b[0] - a[0]) * t / 7, a[1] + (b[1] - a[1]) * t / 7 + 0.05 * math.sin(math.pi * t / 7))
            p(k, room_parts.round_points(x, y, 0.009, 6), 0.0195, C("8a4a2c"))
    for a, b in towns:
        x, y = spot(a, b)
        p(k, [(x - 0.034, y - 0.03), (x + 0.034, y - 0.03), (x + 0.034, y + 0.014), (x - 0.034, y + 0.014)], 0.0198, C("f7ecd2"))
        p(k, [(x - 0.045, y + 0.012), (x + 0.045, y + 0.012), (x, y + 0.055)], 0.0202, CORAL)
        k.ball((x + 0.045, y + 0.07, 0.035), 0.016, C("c5282c"), seg=8)
    p(k, room_parts.star_points(*spot(0.84, -0.74), 0.1, 4, 0.32), 0.0165, C("f7ecd2"))
    p(k, room_parts.star_points(*spot(0.84, -0.74), 0.06, 4, 0.32, math.pi / 4), 0.0162, WOOD_DARK)
    for a, b in ((-0.88, 0.8), (-0.86, -0.82), (0.92, 0.78)):  # waves
        x, y = spot(a, b)
        for j in (-1, 1):
            p(k, [(x - 0.05 + j * 0.02, y + j * 0.02), (x + j * 0.02, y + 0.012 + j * 0.02), (x + 0.05 + j * 0.02, y + j * 0.02), (x + j * 0.02, y + 0.004 + j * 0.02)], 0.013, C("dff0ee"))


def titan_ball(k: room_kit.Kit, x: float, up: float, z: float, r: float, top: tuple) -> None:
    """A titan ball: a coloured half over a pale one, a dark seam and a button towards the room."""
    m = Matrix.Translation(at(x, up + r, z))
    k.lathe([(0.0, r)] + [(r * math.cos(a), r * math.sin(a)) for a in (1.1, 0.65, 0.12)], top, seg=14, m=m)
    k.lathe([(r * math.cos(a), r * math.sin(a)) for a in (-0.12, -0.65, -1.1)] + [(0.0, -r)], C("f1e6cd"), seg=14, m=m)
    k.lathe([(r * 0.99, r * 0.13), (r * 1.03, r * 0.1), (r * 1.03, -r * 0.1), (r * 0.99, -r * 0.13)], room_parts.IRON, seg=14, m=m)
    k.disc((x, up + r, z + r * 0.98), r * 0.26, r * 0.16, BRASS, seg=10, paint="metal")


def dressing(k: room_kit.Kit) -> list:
    """What makes the base lived in: curtained windows, lamps on the desk and over the loft's bed, a string
    of small lights, shelves of books, balls and cups, posters and pennants. Returns the lamps."""
    Lamp = room_finish.Lamp
    lamps = [room_parts.window(k, "left", 0.35, SIZE, 1.15, 1.2, 2.3, FRAME_WHITE, CURTAIN, WOOD_DARK, (2, 2), seed=1, tie=CORAL),
             room_parts.window(k, "right", 0.45, SIZE, 1.15, 1.2, 2.3, FRAME_WHITE, CURTAIN, WOOD_DARK, (2, 2), seed=2, tie=CORAL)]
    # A clip lamp over the bed's head, and the desk's lamp: an arm, a shade, its pool on the desk.
    lamps.append(room_parts.sconce(k, "back", -2.35, SIZE, 2.28, 0.42))
    dx, dz, top = -2.72, -3.1, 0.77
    k.cyl((dx, top + 0.012, dz), 0.085, 0.024, CORAL, seg=18, bevel=0.006)
    k.tube([at(dx, top + 0.02, dz), at(dx + 0.05, top + 0.22, dz - 0.02), at(dx - 0.08, top + 0.38, dz + 0.06)], 0.012, BRASS, sides=6, paint="metal")
    lean = Matrix.Translation(at(dx - 0.13, top + 0.33, dz + 0.1)) @ Matrix.Rotation(0.5, 4, "Y") @ Matrix.Rotation(0.35, 4, "X")
    k.lathe([(0.1, -0.05), (0.095, -0.03), (0.05, 0.06), (0.02, 0.08), (0.0, 0.08)], CORAL, seg=16, m=lean)
    with k.shining(0.95):
        k.lathe([(0.0, -0.035), (0.09, -0.046)], room_parts.SHADE_LIT, seg=16, m=lean)
    lamps.append(Lamp((dx - 0.16, top + 0.25, dz + 0.13), (1.0, 0.72, 0.4), 0.28, 0.05))
    # On the desk: a keyboard, a mug of pencils, an open notebook; over it, notes pinned to the wall.
    k.box((-3.5, top + 0.012, -2.86), (0.46, 0.022, 0.16), C("d9dee6"), 0.006, segments=1)
    for row in range(3):
        k.box((-3.5, top + 0.026, -2.905 + row * 0.044), (0.42, 0.01, 0.032), C("6f7f9c"), 0.003, segments=1)
    k.cyl((-3.98, top + 0.05, -3.05), 0.036, 0.1, C("3f78c4"), seg=12, bevel=0.004)
    for i, c in enumerate(("e0a63a", "c5282c", "4f8f4a")):
        k.tube([at(-3.98 + 0.012 * (i - 1), top + 0.06, -3.05), at(-3.98 + 0.03 * (i - 1), top + 0.17, -3.06 + 0.012 * i)], 0.006, C(c), sides=5)
    k.box((-3.98, top + 0.01, -2.76), (0.26, 0.016, 0.19), C("fbf6ea"), 0.004, segments=1, turn=0.2)
    hung = room_kit.Kit(painted=True)
    for i, (px, py, c) in enumerate(((-4.1, 1.2, "f6d66b"), (-3.02, 1.26, "a8d08d"), (-2.86, 1.06, "f2a7a0"), (-4.16, 1.02, "9cc7e6"))):
        room_parts.poly(hung, [(px - 0.055, py - 0.055), (px + 0.055, py - 0.06), (px + 0.058, py + 0.055), (px - 0.052, py + 0.055)], 0.03, C(c), "plain")
        for j in range(3):
            room_parts.poly(hung, [(px - 0.038, py + 0.025 - j * 0.024), (px + 0.03 - 0.01 * j, py + 0.025 - j * 0.024), (px + 0.03 - 0.01 * j, py + 0.031 - j * 0.024), (px - 0.038, py + 0.031 - j * 0.024)],
                            0.031, WOOD_DARK, "plain")
    room_parts.pour(k, hung, room_parts.on_wall("back", 0.0, SIZE))
    # Small lights strung over the back wall, and along the loft's edge.
    hung = room_kit.Kit(painted=True)
    colours = (C("ffe2a0"), C("ffb27a"), C("ffd9c0"))
    for x0, x1, up, sag, n in ((-1.05, 1.55, 2.7, 0.1, 13), (1.55, 4.35, 2.78, 0.05, 13)):
        line = [(x0 + (x1 - x0) * i / 16, up - sag * 4 * (i / 16) * (1 - i / 16)) for i in range(17)]
        hung.tube([at(a, b, 0.05) for a, b in line], 0.005, room_parts.IRON, sides=4)
        for i in range(n):
            t = (i + 0.5) / n
            with hung.shining(1.0):
                hung.ball((x0 + (x1 - x0) * t, up - sag * 4 * t * (1 - t) - 0.026, 0.05), 0.027, colours[i % 3], sq=(1.0, 1.3, 1.0), seg=6)
        for i in range(4):
            t = (i + 0.5) / 4
            lamps.append(Lamp((x0 + (x1 - x0) * t, up - 0.12, -ROOM_D / 2 + 0.13), (1.0, 0.7, 0.38), 0.075, 0.1))
    room_parts.pour(k, hung, room_parts.on_wall("back", 0.0, SIZE))
    for i in range(9):
        with k.shining(1.0):
            k.ball((-4.2 + i * 0.32, 1.3 - 0.02 * (i % 2), -1.135), 0.026, colours[i % 3], sq=(1.0, 1.3, 1.0), seg=6)
    k.tube([at(-4.36 + i * 0.32, 1.335 - 0.02 * (i % 2), -1.135) for i in range(10)], 0.005, room_parts.IRON, sides=4)
    lamps += [Lamp((x, 1.22, -1.06), (1.0, 0.72, 0.42), 0.05, 0.1) for x in (-3.9, -2.9, -1.9)]
    # The left wall, past the window: a poster of the big game over a shelf.
    rng = random.Random(12)
    w1 = room_kit.Kit(painted=True)
    room_parts.frame(w1, 0.0, 2.18, 0.62, 0.86, NAVY, C("f3d08a"), 0.035, 0.03)
    for i, (r, c) in enumerate(((0.27, "f0b45c"), (0.2, "ec8f4a"), (0.13, "e2653c"))):
        room_parts.poly(w1, room_parts.star_points(0.0, 2.22, r, 12, 0.72, 0.1 * i), 0.0135 + 0.001 * i, C(c))
    room_parts.poly(w1, room_parts.round_points(0.0, 2.22, 0.105, 18), 0.0175, C("f6efdf"))
    room_parts.poly(w1, [(0.105 * math.cos(math.pi * i / 12), 2.22 + 0.105 * math.sin(math.pi * i / 12)) for i in range(13)], 0.0182, C("3f78c4"))
    room_parts.poly(w1, [(-0.107, 2.21), (0.107, 2.21), (0.107, 2.232), (-0.107, 2.232)], 0.0188, room_parts.IRON)
    room_parts.poly(w1, room_parts.round_points(0.0, 2.22, 0.03, 10), 0.0194, C("f6efdf"))
    w1.text("TITANS", (0.0, 1.87, 0.02), 0.13, C("2b3566"), 0.5, thick=0.008)
    room_parts.shelf(w1, 0.0, 1.5, 1.35, 0.145, WOOD, WOOD_DARK)
    room_parts.books(w1, -0.64, -0.16, 1.5, 0.012, 0.25, rng, deep=0.12)
    titan_ball(w1, 0.0, 1.5, 0.078, 0.066, C("c8443a"))
    titan_ball(w1, 0.17, 1.5, 0.078, 0.066, C("4f9a4a"))
    w1.lathe([(0.0, 0.0), (0.045, 0.0), (0.045, 0.035), (0.015, 0.05), (0.013, 0.09), (0.05, 0.13), (0.064, 0.2), (0.068, 0.21), (0.056, 0.2), (0.0, 0.15)], BRASS, seg=16,
             paint="metal", m=Matrix.Translation(at(0.36, 1.5, 0.076)))
    room_parts.potted(w1, 0.55, 1.5, 0.078, 0.05, C("c4724a"), 7, 5)
    room_parts.pour(k, w1, room_parts.on_wall("left", 2.35, SIZE))
    # The right wall: a pennant and a picture by the corner, a picture past the window.
    w2 = room_kit.Kit(painted=True)
    room_parts.poly(w2, [(-0.42, 2.36), (0.5, 2.1), (-0.42, 1.84)], 0.014, CORAL, "fabric")
    room_parts.poly(w2, [(-0.42, 1.82), (-0.36, 1.82), (-0.36, 2.38), (-0.42, 2.38)], 0.0152, C("f3ead6"), "fabric")
    room_parts.poly(w2, room_parts.star_points(-0.16, 2.1, 0.12), 0.0155, C("f6d06a"), "fabric")
    room_parts.pour(k, w2, room_parts.on_wall("right", -2.45, SIZE))
    w3 = room_kit.Kit(painted=True)
    room_parts.frame(w3, 0.0, 1.95, 0.85, 0.62, WOOD, None, 0.05)
    room_parts.landscape(w3, 0.0, 1.95, 0.85, 0.62, "lake")
    room_parts.pour(k, w3, room_parts.on_wall("right", 2.35, SIZE))
    lamps.append(Lamp((1.6, 2.76, 0.6), (1.0, 0.76, 0.46), 2.6, 0.15))  # under the ceiling: RoomShell draws it
    return lamps


def inside(blend_dir: str) -> list:
    """The room as two painted meshes, each with its own baked texture: Room (the floor, walls,
    trims and rugs) and Base (the furniture and what hangs on the walls); then the empties."""
    room_paint.LIT_EDGES = True
    shell = room_kit.Kit(painted=True, paint_of=PAINT_OF)
    room(shell)
    parts = room_kit.Kit(painted=True, paint_of=PAINT_OF)
    lamps = dressing(parts)
    k = Kit("Base", painted=True)
    D = ROOM_D
    brown = WOOD_DARK
    # The loft in the back left corner: a platform on two posts, the bed on it, a rail, a ladder.
    k.box((-2.9, 1.45, -2.3), (3.2, 0.2, 2.4), WOOD, 0.03)
    for x, s in ((-4.35, -1.2), (-1.4, -1.2)):
        k.box((x, 0.72, s), (0.18, 1.45, 0.18), brown, 0.02)
    bed(k, -3.3, 1.55, -2.3, C("d8432a"))
    for x in (-2.4, -1.85, -1.4):
        k.box((x, 1.95, -1.15), (0.08, 0.8, 0.08), brown, 0.02, seg=2)
    k.box((-1.9, 2.34, -1.15), (1.1, 0.08, 0.1), brown, 0.03, seg=2)
    # On the loft beside the bed: a bean bag and a stack of books.
    k.pillow((-1.95, 1.74, -2.55), (0.36, 0.2, 0.34), C("3873ce"), 0.3, paint="fabric")
    for i, (c, w, turn) in enumerate(((C("b2302c"), 0.34, 0.1), (C("2e7d4f"), 0.3, -0.15), (C("d2a046"), 0.28, 0.3))):
        k.box((-1.8, 1.578 + i * 0.065, -1.55), (w, 0.07, w * 0.72), c, 0.01, seg=2, rot=(0.0, 0.0, turn))
    for side in (-0.28, 0.28):
        k.box((-0.95, 0.78, -0.95 + side), (0.08, 1.95, 0.08), brown, 0.025, seg=2, rot=(0.0, -0.42, 0.0))
    for i in range(5):
        k.cyl((-0.6 - i * 0.165, 0.22 + i * 0.32, -0.95), 0.035, 0.62, C("d2a046"), seg=10, rot=(math.pi / 2, 0.0, 0.0),
              paint="wood")
    # The desk under the loft, with a glowing screen and a stool.
    k.box((-3.3, 0.72, -2.95), (1.8, 0.1, 0.8), WOOD, 0.02)
    for x in (-4.1, -2.5):
        k.box((x, 0.36, -2.95), (0.1, 0.62, 0.7), brown)
    k.box((-3.5, 1.05, -3.2), (0.75, 0.5, 0.07), NAVY, 0.02)
    k.box((-3.5, 1.05, -3.155), (0.65, 0.4, 0.03), C("c4edff"), glow=True)
    k.cyl((-3.5, 0.79, -3.2), 0.12, 0.04, NAVY, seg=24)
    k.box((-3.5, 0.84, -3.2), (0.05, 0.1, 0.05), NAVY)
    k.cyl((-3.3, 0.42, -2.3), 0.27, 0.14, C("3873ce"), seg=32)
    k.cyl((-3.3, 0.175, -2.3), 0.07, 0.35, brown, seg=16)
    # The back wall: map, badge board, card wall.
    chart = room_kit.Kit(painted=True, paint_of=PAINT_OF)
    wall_map(chart)
    room_parts.pour(parts, chart, room_parts.on_wall("back", 0.2, SIZE))
    spots = badge_board(k, 3.0, 2.15, -D / 2 + 0.04)
    spots += card_wall(k, 2.1, 0.95, -D / 2 + 0.025, 4, 0.6)
    # The planning table with a little model of the land on it.
    play_table(k, 0.3, -0.5)
    # The titan's bed, the rug, the backpack on its peg, the crate, the plant.
    # Off the table by a 0.9 m walkway (tests/story/test_room_walk_home.gd).
    nest(k, 3.3, 1.05, C("3873ce"))
    backpack(k, ROOM_W / 2, 1.6, -1.2)
    crate(k, -4.0, 1.6)
    plant(k, 4.05, 2.8)
    base, more = k.finish(), parts.mesh("Parts")
    bpy.ops.object.select_all(action="DESELECT")
    more.select_set(True)
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    bpy.ops.object.join()
    nodes = [shell.mesh("Room"), base]
    print("HOME inside: %d hidden faces taken out" % room_finish.cull(nodes))
    room_finish.finish(nodes, blend_dir, "Base", lamps, (ROOM_W / 2, ROOM_D / 2), dim=0.94, lift=0.85)
    for name, c in spots:
        nodes.append(empty(name, c))
    nodes.append(empty("TitanSpot1", (3.3, NEST_TOP, 1.05)))
    nodes.append(empty("Npc", (NPC_SPOT[0], 0.0, NPC_SPOT[1])))
    nodes.append(empty("Counter", (COUNTER_SPOT[0], 0.0, COUNTER_SPOT[1])))
    return nodes


# ---------------------------------------------------------------- export
def export(obs: list, path: str, blend: str, painted: bool = False) -> None:
    """The first object is the body (origin kept at the world's middle); the others keep theirs.
    A painted model takes its textures (JPEG) and UVs along, and its (white) vertex colours."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        if ob.type == "MESH":
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.transform_apply(location=ob is obs[0], rotation=True, scale=True)
            ob.select_set(False)
    for ob in obs:
        ob.select_set(True)
    if painted:
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                                  export_yup=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                                  export_texcoords=True, export_image_format="JPEG", export_jpeg_quality=90,
                                  export_extras=False)
    else:
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                                  export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                                  export_texcoords=False, export_extras=False)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    for ob in obs:
        if ob.type == "MESH":
            tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
            print("PIECE %s/%s tris=%d mats=%d size=%.2fx%.2fx%.2f" % (os.path.basename(path), ob.name, tris,
                                                                      len(ob.data.materials), *ob.dimensions))


def bounds(obs: list) -> tuple:
    """The meshes' bounds in game axes: (min x, max x, min up, max up, min z, max z)."""
    xs, ys, zs = [], [], []
    for ob in obs:
        if ob.type != "MESH":
            continue
        for v in ob.data.vertices:
            w = ob.matrix_world @ v.co
            xs.append(w.x)
            ys.append(w.z)
            zs.append(-w.y)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def main() -> None:
    a = piece_kit.args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    piece_kit.clear_scene()
    built = outside()
    bpy.context.view_layer.update()
    export(built, os.path.join(a.out, "outside.glb"), os.path.join(a.blend_dir, "outside.blend"))
    x0, x1, _, y1, z0, z1 = bounds(built)
    print("BOUNDS outside x %.3f..%.3f up ..%.3f z %.3f..%.3f" % (x0, x1, y1, z0, z1))
    footprint = [round(2 * max(-x0, x1) + 0.005, 2), round(y1 + 0.005, 2), round(2 * max(-z0, z1) + 0.005, 2)]
    piece_kit.clear_scene()
    inside_glb = os.path.join(a.out, "inside.glb")
    export(inside(a.blend_dir), inside_glb, os.path.join(a.blend_dir, "inside.blend"), painted=True)
    room_paint.take_out_textures(inside_glb, a.out)
    facts = {
        "footprint": footprint,
        "door": [DOOR_X, WALL_FRONT],
        "room": [ROOM_W, ROOM_D],
        "blocks": INSIDE_BLOCKS,
        "spots": {"npc": list(NPC_SPOT), "counter": list(COUNTER_SPOT)},
    }
    with open(os.path.join(a.out, "building.json"), "w") as f:
        json.dump(facts, f, indent=1)
        f.write("\n")
    print("FACTS", json.dumps(facts))


main()
