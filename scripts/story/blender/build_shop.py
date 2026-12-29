"""Builds Benny's Card Shop for Story Mode in headless Blender: the cottage shop outside and the
collector's den inside, as game models (assets/story/buildings/shop/).

Needs Blender 4.2 or newer (made with 5.3). Run from the repo root:
  blender -b --factory-startup -P scripts/story/blender/build_shop.py -- \
      --out assets/story/buildings/shop --blend-dir <scratch folder>
Writes outside.glb, inside.glb and building.json into --out, and outside.blend and inside.blend
into --blend-dir (for asset checks).

The design: outside a cottage shop (teal
shingle roof, a window of card packs, a striped awning, the "Benny's Cards" sign on the roof, an
OPEN sign on the arched maroon door), inside a collector's den (two rows of cards on the back
wall round a "Benny's" sign, a pack table lit by a ring of floor lights, the counter, a supply
shelf and three glass-topped cases holding the four supplies: Potion, Big Potion, Wake-Up Berry,
Lucky Charm). Our own shapes and colours throughout.

The building contract (shared by every building):
- Metres, Godot axes: y up, +z south (towards the camera). In Blender that is z up, -y south; the
  helpers below take Godot (x, up, south) and turn it round.
- outside.glb: origin at the middle of the footprint on the ground (the shop is moved back to
  balance the awning and step at its front), the door facing +z. The door is
  its own mesh, "Door", its origin on the hinge (the doorway's west side, on the inside face of the
  shut door); it opens by turning about y into a dark hall, as scripts/story/house_life.gd swings
  it. The window glass is on the "Glow" material (scripts/story/day_cycle.gd lights it at night).
  Everything fits inside 6.5 x 4.5 m (x by z).
- inside.glb: origin at the middle of the floor; the room is 9 x 7 m with 3 m walls at the back and
  sides, no front wall, a low kerb along the front with a door gap in its middle. Empty nodes for
  the game: Card1..Card20 (the middle of each card's face, facing +z: a card is CARD_W x CARD_H),
  TitanSpot1..TitanSpot2, Npc (behind the counter, where Benny stands) and Counter (in front of
  it, where the player talks to him). The Npc spot is empty in the model: the game puts Benny there.
- building.json: footprint [x, height, z], door [x, z], room [9, 7], blocks [[cx, cz, w, d(, corner radius)], ...]
  (furniture the tamer cannot walk through, the front kerbs included) and spots {npc, counter}.

Materials (at most six a model): "Palette" (colour from the vertex colours, like the town pieces:
Godot's scripts/story/piece_import.gd turns that on), "Glow" (the same, shining a little), "Pack"
(the Silver Crest pack picture, assets/pack/silver-crest.png) and, inside, "Room" and "Palette" with baked
pictures of their paint and lamplight (room_paint.py, room_finish.py) and "CardBack" (the card
back, assets/pack/card-back.png, on every card frame until the game puts cards there). The GLBs
point at those two pictures where they are (../../../pack/...): no copy is made. Round parts are
smooth-shaded with enough sides that no facets show; boxes are flat.

Every random choice comes from a fixed seed, so a rebuild makes the same shapes, sizes and
building.json; Blender's glTF exporter may still write the triangles in another order (the GLB's
bytes differ, its contents do not). tests/story/test_building_shop.gd checks the contract.
"""

import argparse
import json
import math
import os
import random
import shutil
import struct
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import room_finish  # noqa: E402
import room_kit  # noqa: E402
import room_paint  # noqa: E402
import room_parts  # noqa: E402
from room_finish import Lamp  # noqa: E402
from room_kit import Kit  # noqa: E402

# ---------------------------------------------------------------- sizes (metres, Godot axes)
# Outside: the walls, the roof and the door.
WALL_HX = 2.8
WALL_FRONT = 1.7
WALL_BACK = -1.7
WALL_THICK = 0.12
PLINTH_TOP = 0.24
WALL_TOP = 3.15
ROOF_SLOPE = 0.95
ROOF_OVER_FRONT = 0.4
ROOF_HX = 3.2
RIDGE_Y = WALL_TOP + WALL_FRONT * ROOF_SLOPE
EAVE_Z = WALL_FRONT + ROOF_OVER_FRONT
EAVE_Y = WALL_TOP - ROOF_OVER_FRONT * ROOF_SLOPE
DOOR_X = 1.5
DOOR_HALF = 0.55
DOOR_GAP = 0.02
DOOR_THICK = 0.06
DOOR_RECT = 1.47
DOOR_SPRING = PLINTH_TOP + DOOR_RECT
HALL_BACK = 0.45
WINDOW_X = -1.05
WINDOW_Y = 1.4
WINDOW_W = 2.3
WINDOW_H = 1.3
FOOTPRINT_LIMIT = (6.5, 4.5)
# Inside: the room (contract) and the card frames.
ROOM_W = 9.0
ROOM_D = 7.0
ROOM_H = 3.0
DOOR_GAP_HALF = 1.0
CARD_W = 0.46
CARD_H = 0.642
CARD_ROWS_Y = (2.3, 1.42)
CARD_XS = [-3.9 + 0.6 * i for i in range(5)] + [1.5 + 0.6 * i for i in range(5)]
COUNTER_Z = -2.0
COUNTER_W = 2.2
TABLE_Z = 0.6                   # 0.95 m clear of the counter for the walk to the Counter spot
TABLE_R = 1.15                  # the table top's radius
NPC_SPOT = (0.0, -2.85)
COUNTER_SPOT = (0.0, -1.05)
TITAN_SPOTS = [(-2.8, 1.6), (-3.3, 0.3)]

# ---------------------------------------------------------------- colours (sRGB hex, our own)
CREAM_WALL = "f3e3bd"
TIMBER = "7a4a2a"
STONE = "c5c0b8"
STONE_DARK = "a39d94"
TEALS = ["2e7d74", "2a7269", "358a80"]
MAROON = "7c2a30"
GOLD = "e0b050"
CREAM = "f6e7bd"
FRAME_WHITE = "f4efe0"
HALL_DARK = "1a1412"
WINDOW_LIGHT = "ffe2a0"
DOOR_GROOVE = "5a1c22"
KNOB = "ffd640"
OPEN_BOARD = "8a2f55"
OPEN_TEXT = "ffc4dc"
BARREL = "a8774a"
HOOP = "6b4024"
LEAVES = ["3f7a22", "528c29", "6aa232"]
FLOWERS = ["f56bad", "f7f5e6", "ffd640"]
PACK_SILVER = "c9d2de"
POTION_RED = "e1383f"
POTION_BLUE = "3873ce"
POTION_GLASS = "d9f1f6"
CORK = "8a5a36"
BERRY = "8a4fd0"
BERRY_LEAF = "57991a"
CHARM = "ffd640"
CHARM_STEM = "d2a046"

# Material slots, in this order on every part.
PALETTE, GLOW, PACK, CARD_BACK = 0, 1, 2, 3
MATERIAL_NAMES = ["Palette", "Glow", "Pack", "CardBack"]
PICTURES = {PACK: "assets/pack/silver-crest.png", CARD_BACK: "assets/pack/card-back.png"}
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

RNG = random.Random(1213)


def at(x: float, up: float, south: float) -> Vector:
    """A Godot point (x, up, south) in Blender's axes."""
    return Vector((x, -south, up))


def colour(hex_code: str) -> tuple:
    """Vertex colours hold sRGB values, as the town pieces do (piece_import.gd reads them as sRGB)."""
    return tuple(int(hex_code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", required=True)
    return p.parse_args(argv)


# ---------------------------------------------------------------- materials
def material(slot: int) -> bpy.types.Material:
    name = MATERIAL_NAMES[slot]
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    if slot in (PALETTE, GLOW):
        vc = nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Color"
        mat.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.6
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(REPO, PICTURES[slot]), check_existing=True)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# ---------------------------------------------------------------- parts
class Model:
    """Collects the parts of one mesh; `finish` joins them. Each part is a bmesh in Blender axes."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.parts: list = []

    def add(self, bm: bmesh.types.BMesh, hex_code: str, slot: int = PALETTE, smooth: bool | None = False) -> None:
        """Adds a part coloured `hex_code`. `smooth` True or False shades every face so; None keeps
        each face's own flag (set where the part was made). Faces on a picture material keep the
        UVs they were given; the rest get a box projection (only asset checks read those)."""
        bm.normal_update()
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            if f.material_index not in (PACK, CARD_BACK):
                f.material_index = slot
                n = f.normal
                axis = max(range(3), key=lambda i: abs(n[i]))
                a, b = [i for i in range(3) if i != axis]
                for loop in f.loops:
                    loop[uv].uv = (loop.vert.co[a] * 0.25, loop.vert.co[b] * 0.25)
            if smooth is not None:
                f.smooth = smooth
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        for s in range(len(MATERIAL_NAMES)):
            me.materials.append(material(s))
        # Picture faces are white, so Godot (which multiplies the vertex colour in) shows the
        # picture as it is.
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        tint = [*colour(hex_code), 1.0]
        corner = [tint] * len(me.loops)
        for poly in me.polygons:
            if poly.material_index in (PACK, CARD_BACK):
                for li in poly.loop_indices:
                    corner[li] = [1.0, 1.0, 1.0, 1.0]
        attr.data.foreach_set("color", [c for rgba in corner for c in rgba])
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.parts.append(ob)

    # Shapes. Positions and sizes are Godot (x, up, south).
    def box(self, centre: tuple, size: tuple, hex_code: str, bevel: float = 0.0, tilt_x: float = 0.0,
            slot: int = PALETTE) -> None:
        """A box `size` big round `centre`; `tilt_x` leans it about x (radians; its south edge drops
        for a positive tilt)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[2], size[1], 1.0)))
        if bevel > 0.0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        if tilt_x:
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(tilt_x, 3, "X"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(*centre), verts=bm.verts)
        self.add(bm, hex_code, slot)

    def span(self, x: tuple, y: tuple, z: tuple, hex_code: str, slot: int = PALETTE) -> None:
        """A box from x[0] to x[1], y[0] to y[1], z[0] to z[1] (Godot)."""
        self.box(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2),
                 (x[1] - x[0], y[1] - y[0], z[1] - z[0]), hex_code, slot=slot)

    def cylinder(self, base: tuple, radius: float, height: float, hex_code: str, top: float | None = None,
                 sides: int = 32, axis: str = "up", slot: int = PALETTE) -> None:
        """A cylinder (or a cone, with `top`) standing on `base`, along `axis` ("up" or "south").
        The round side is smooth, the caps flat."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=sides, radius1=radius,
                              radius2=radius if top is None else top, depth=height)
        bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, height / 2.0)), verts=bm.verts)
        if axis == "south":
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(*base), verts=bm.verts)
        along = Vector((0, 0, 1)) if axis == "up" else Vector((0, -1, 0))
        for f in bm.faces:
            f.normal_update()
            f.smooth = abs(f.normal.dot(along)) < 0.9
        self.add(bm, hex_code, slot, smooth=None)

    def ball(self, centre: tuple, radius: float, hex_code: str, squash: tuple = (1.0, 1.0, 1.0),
             detail: int = 24, slot: int = PALETTE, lumpy: float = 0.0) -> None:
        """A smooth sphere; `squash` scales Godot (x, up, south)."""
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=detail, v_segments=detail // 2, radius=radius)
        for v in bm.verts:
            if lumpy:
                v.co *= 1.0 + lumpy * math.sin(v.co.x * 9.1 + v.co.y * 7.3) * math.cos(v.co.z * 8.7)
            v.co.x *= squash[0]
            v.co.y *= squash[2]
            v.co.z *= squash[1]
            v.co += at(*centre)
        self.add(bm, hex_code, slot, smooth=True)

    def plate(self, outline: list, z0: float, z1: float, hex_code: str, curved: int = 0,
              slot: int = PALETTE) -> None:
        """A flat shape facing south: `outline` is a convex list of (x, up) points (anticlockwise
        seen from the south), standing from z0 back to z1 forward. Side faces between the first
        `curved` points' edges are smooth (an arch's round edge)."""
        bm = bmesh.new()
        back = [bm.verts.new(at(x, u, z0)) for x, u in outline]
        front = [bm.verts.new(at(x, u, z1)) for x, u in outline]
        n = len(outline)
        centre_f = bm.verts.new(at(sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n, z1))
        centre_b = bm.verts.new(at(sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n, z0))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((front[i], front[j], centre_f))
            bm.faces.new((back[j], back[i], centre_b))
            side = bm.faces.new((back[i], back[j], front[j], front[i]))
            side.smooth = i < curved
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, hex_code, slot, smooth=None)

    def arch_frame(self, cx: float, spring: float, r_in: float, half_out: float, top_out: float,
                   z0: float, z1: float, hex_code: str, round_out: bool = False, sides: int = 24) -> None:
        """The part above an arched opening: from a half circle of radius `r_in` round (cx, spring)
        out to a rectangle (half width `half_out`, up to `top_out`), or out to a half circle of
        radius `half_out` when `round_out`. Stands from z0 back to z1 forward."""
        bm = bmesh.new()
        inner_f, inner_b, outer_f, outer_b = [], [], [], []
        angles = [math.pi * i / sides for i in range(sides + 1)]
        if not round_out:
            # A ray through each top corner, so the outline keeps its corners.
            corner = math.atan2(top_out - spring, half_out)
            angles = sorted(set(angles + [corner, math.pi - corner]))
        for a in angles:
            d = Vector((math.cos(a), math.sin(a)))
            if round_out:
                o = d * half_out
            else:
                # Where the ray from the centre meets the rectangle.
                tx = half_out / abs(d.x) if abs(d.x) > 1e-6 else 1e9
                ty = (top_out - spring) / d.y if d.y > 1e-6 else 1e9
                o = d * min(tx, ty)
            inner_f.append(bm.verts.new(at(cx + d.x * r_in, spring + d.y * r_in, z1)))
            inner_b.append(bm.verts.new(at(cx + d.x * r_in, spring + d.y * r_in, z0)))
            outer_f.append(bm.verts.new(at(cx + o.x, spring + o.y, z1)))
            outer_b.append(bm.verts.new(at(cx + o.x, spring + o.y, z0)))
        last = len(angles) - 1
        for i in range(last):
            j = i + 1
            bm.faces.new((inner_f[i], outer_f[i], outer_f[j], inner_f[j]))
            bm.faces.new((inner_b[j], outer_b[j], outer_b[i], inner_b[i]))
            rim = bm.faces.new((inner_b[i], inner_f[i], inner_f[j], inner_b[j]))
            rim.smooth = True
            out = bm.faces.new((outer_f[i], outer_b[i], outer_b[j], outer_f[j]))
            out.smooth = round_out
        for end in (0, last):
            bm.faces.new((inner_f[end], inner_b[end], outer_b[end], outer_f[end]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, hex_code, smooth=None)

    def picture(self, centre: tuple, w: float, h: float, depth: float, slot: int, back_hex: str) -> None:
        """A thin board whose south face shows the picture of `slot` (the rest `back_hex`)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, depth, h, 1.0)))
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            f.normal_update()
            if f.normal.y < -0.9:
                f.material_index = slot
                for loop in f.loops:
                    loop[uv].uv = (loop.vert.co.x / w + 0.5, loop.vert.co.z / h + 0.5)
        bmesh.ops.translate(bm, vec=at(*centre), verts=bm.verts)
        self.add(bm, back_hex)

    def face(self, centre: tuple, w: float, h: float, slot: int) -> None:
        """Only the picture of `slot`, facing south, its middle at `centre`."""
        bm = bmesh.new()
        uv = bm.loops.layers.uv.verify()
        f = bm.faces.new([bm.verts.new(at(centre[0] + a * w, centre[1] + b * h, centre[2])) for a, b in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))])
        f.material_index = slot
        for loop, spot in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            loop[uv].uv = spot
        self.add(bm, CREAM)

    def tile(self, quad: list, normal: Vector, thick: float, hex_code: str) -> None:
        """A roof tile: the quad (Blender points) and a copy `thick` along `normal`."""
        bm = bmesh.new()
        low = [bm.verts.new(p) for p in quad]
        high = [bm.verts.new(p + normal * thick) for p in quad]
        bm.faces.new(high)
        bm.faces.new(list(reversed(low)))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((low[i], low[j], high[j], high[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, hex_code)

    def words(self, text: str, centre: tuple, size: float, hex_code: str, depth: float,
              max_width: float = 0.0) -> None:
        """Raised letters facing south, their back at centre's z, `depth` thick."""
        cu = bpy.data.curves.new("words", "FONT")
        cu.body = text
        cu.size = size
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.extrude = depth / 2.0
        cu.resolution_u = 3
        ob = bpy.data.objects.new("words", cu)
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.update()
        scale = 1.0
        if max_width and ob.dimensions.x > max_width:
            scale = max_width / ob.dimensions.x
        dg = bpy.context.evaluated_depsgraph_get()
        me = ob.evaluated_get(dg).to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        ob.evaluated_get(dg).to_mesh_clear()
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        # The font's own UV layer has another name: drop it, so the join keeps one UV map.
        for layer in list(bm.loops.layers.uv.values()):
            bm.loops.layers.uv.remove(layer)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.scale(bm, vec=Vector((scale, scale, 1.0)), verts=bm.verts)
        # Stand the letters up (their face turns to -y, Godot's south) and sit their back on z.
        bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(centre[0], centre[1], centre[2] + depth / 2.0), verts=bm.verts)
        self.add(bm, hex_code)

    def finish(self) -> bpy.types.Object:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in self.parts:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0]
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = self.name
        ob.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()
        ob.data.color_attributes.active_color = ob.data.color_attributes["Color"]
        ob.data.uv_layers[0].name = "UVMap"
        return ob


def empty(name: str, x: float, up: float, south: float) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.2
    ob.location = at(x, up, south)
    bpy.context.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- the four supplies
def potion(m: Model, x: float, up: float, south: float, s: float = 1.0, liquid: str = POTION_RED) -> None:
    m.ball((x, up + 0.125 * s, south), 0.13 * s, liquid, detail=20)
    m.cylinder((x, up + 0.22 * s, south), 0.045 * s, 0.13 * s, POTION_GLASS, sides=16)
    m.cylinder((x, up + 0.34 * s, south), 0.055 * s, 0.06 * s, CORK, sides=16)


def supply(m: Model, kind: int, x: float, up: float, south: float, s: float = 1.0) -> None:
    """0 Potion, 1 Big Potion, 2 Wake-Up Berry, 3 Lucky Charm, standing on `up`."""
    if kind == 0:
        potion(m, x, up, south, s)
    elif kind == 1:
        potion(m, x, up, south, 1.45 * s, POTION_BLUE)
    elif kind == 2:
        for dx, du in ((-0.08, 0.08), (0.08, 0.08), (0.0, 0.2)):
            m.ball((x + dx * s, up + du * s, south), 0.09 * s, BERRY, detail=16)
        m.ball((x + 0.05 * s, up + 0.305 * s, south), 0.06 * s, BERRY_LEAF, squash=(1.4, 0.4, 1.0), detail=16)
    else:
        m.cylinder((x, up, south), 0.015 * s, 0.11 * s, CHARM_STEM, sides=8)
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            m.ball((x + 0.085 * s * math.cos(a), up + (0.17 + 0.085 * math.sin(a)) * s, south), 0.085 * s,
                   CHARM, squash=(1.0, 1.0, 0.45), detail=16)


def pack(m: Model, x: float, bottom: float, south: float, tall: float) -> None:
    """The Silver Crest pack standing on `bottom`, its picture facing south, its back at `south`."""
    w = tall * 0.6
    m.box((x, bottom + tall * 0.48, south + 0.02), (w * 0.98, tall * 0.96, 0.04), PACK_SILVER)
    m.picture((x, bottom + tall / 2, south + 0.045), w, tall, 0.012, PACK, PACK_SILVER)


# ---------------------------------------------------------------- outside
def roof(m: Model) -> None:
    """Two thick slopes of overlapping teal shingles, a ridge cap and the gable ends."""
    for side in (1, -1):
        eave = at(-ROOF_HX, EAVE_Y, side * EAVE_Z), at(ROOF_HX, EAVE_Y, side * EAVE_Z)
        ridge = at(-ROOF_HX, RIDGE_Y, 0.0), at(ROOF_HX, RIDGE_Y, 0.0)
        normal = (eave[1] - eave[0]).cross(ridge[0] - eave[0]).normalized()
        if normal.z < 0:
            normal.negate()
        # The slab: its underside runs through the wall top's outer edge.
        bm = bmesh.new()
        q = [eave[0], eave[1], ridge[1] + Vector((0, 0, 0.0)), ridge[0]]
        low = [bm.verts.new(p) for p in q]
        high = [bm.verts.new(p + normal * 0.09) for p in q]
        bm.faces.new(high)
        bm.faces.new(list(reversed(low)))
        for i in range(4):
            bm.faces.new((low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        m.add(bm, TEALS[1])
        rows = 8
        base = normal * 0.09
        for i in range(rows):
            t0, t1 = i / rows, min(1.0, (i + 1.25) / rows)
            a0, b0 = eave[0].lerp(ridge[0], t0) + base, eave[1].lerp(ridge[1], t0) + base
            a1, b1 = eave[0].lerp(ridge[0], t1) + base, eave[1].lerp(ridge[1], t1) + base
            count = 15
            shift = 0.5 * (i % 2)
            for k in range(count + (i % 2)):
                u0 = max(0.0, (k - shift) / count) + 0.003
                u1 = min(1.0, (k + 1 - shift) / count) - 0.003
                if u1 - u0 < 0.02:
                    continue
                quad = [a0.lerp(b0, u0) + normal * 0.05, a0.lerp(b0, u1) + normal * 0.05,
                        a1.lerp(b1, u1) - normal * 0.004, a1.lerp(b1, u0) - normal * 0.004]
                m.tile(quad, normal, 0.035, RNG.choice(TEALS))
    m.box((0.0, RIDGE_Y + 0.13, 0.0), (2 * ROOF_HX + 0.1, 0.2, 0.28), TIMBER, bevel=0.03)
    # Gable ends, standing on the side walls.
    for side in (1, -1):
        x0, x1 = sorted((side * (WALL_HX - WALL_THICK + 0.005), side * (WALL_HX - 0.005)))
        bm = bmesh.new()
        pts = [(WALL_BACK, WALL_TOP - 0.02), (WALL_FRONT, WALL_TOP - 0.02), (0.0, RIDGE_Y + 0.03)]
        a = [bm.verts.new(at(x0, u, z)) for z, u in pts]
        b = [bm.verts.new(at(x1, u, z)) for z, u in pts]
        bm.faces.new(a)
        bm.faces.new(list(reversed(b)))
        for i in range(3):
            j = (i + 1) % 3
            bm.faces.new((a[i], a[j], b[j], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        m.add(bm, CREAM_WALL)


def front_wall(m: Model) -> None:
    z0, z1 = WALL_FRONT - WALL_THICK, WALL_FRONT
    left, right = DOOR_X - DOOR_HALF, DOOR_X + DOOR_HALF
    inner = WALL_HX - WALL_THICK + 0.01
    m.span((-inner, left), (PLINTH_TOP - 0.02, DOOR_SPRING), (z0, z1), CREAM_WALL)
    m.span((right, inner), (PLINTH_TOP - 0.02, DOOR_SPRING), (z0, z1), CREAM_WALL)
    m.span((-inner, left - 0.3), (DOOR_SPRING, WALL_TOP), (z0, z1), CREAM_WALL)
    m.span((right + 0.3, inner), (DOOR_SPRING, WALL_TOP), (z0, z1), CREAM_WALL)
    m.arch_frame(DOOR_X, DOOR_SPRING, DOOR_HALF, DOOR_HALF + 0.3, WALL_TOP, z0, z1, CREAM_WALL)
    # The dark hall behind the doorway (the door swings into it).
    m.span((left, right), (PLINTH_TOP - 0.02, PLINTH_TOP + 0.005), (HALL_BACK, z0), HALL_DARK)
    m.span((left - 0.06, left), (PLINTH_TOP - 0.02, DOOR_SPRING + DOOR_HALF + 0.05), (HALL_BACK, z0), HALL_DARK)
    m.span((right, right + 0.06), (PLINTH_TOP - 0.02, DOOR_SPRING + DOOR_HALF + 0.05), (HALL_BACK, z0), HALL_DARK)
    m.span((left - 0.06, right + 0.06), (DOOR_SPRING + DOOR_HALF + 0.05, DOOR_SPRING + DOOR_HALF + 0.11),
           (HALL_BACK, z0), HALL_DARK)
    m.span((left - 0.06, right + 0.06), (PLINTH_TOP - 0.02, DOOR_SPRING + DOOR_HALF + 0.11),
           (HALL_BACK - 0.06, HALL_BACK), HALL_DARK)
    # The door's white arched frame, standing on the wall's face.
    for x0, x1 in ((left - 0.12, left + 0.005), (right - 0.005, right + 0.12)):
        m.span((x0, x1), (PLINTH_TOP - 0.01, DOOR_SPRING), (z1, z1 + 0.08), FRAME_WHITE)
    m.arch_frame(DOOR_X, DOOR_SPRING, DOOR_HALF - 0.005, DOOR_HALF + 0.12, 0.0, z1, z1 + 0.08, FRAME_WHITE,
                 round_out=True)


def walls(m: Model) -> None:
    m.span((-WALL_HX - 0.15, WALL_HX + 0.15), (0.0, PLINTH_TOP), (WALL_BACK - 0.15, WALL_FRONT + 0.15), STONE)
    inner = WALL_HX - WALL_THICK + 0.01
    m.span((-inner, inner), (PLINTH_TOP - 0.02, WALL_TOP), (WALL_BACK, WALL_BACK + WALL_THICK), CREAM_WALL)
    for side in (1, -1):
        x0, x1 = sorted((side * (WALL_HX - WALL_THICK), side * WALL_HX))
        m.span((x0, x1), (PLINTH_TOP - 0.025, WALL_TOP - 0.005), (WALL_BACK - 0.01, WALL_FRONT + 0.01), CREAM_WALL)
    front_wall(m)
    # Timber posts on the front.
    for x in (-WALL_HX + 0.06, 0.45, WALL_HX - 0.06):
        m.span((x - 0.08, x + 0.08), (PLINTH_TOP - 0.01, WALL_TOP - 0.01), (WALL_FRONT - 0.02, WALL_FRONT + 0.06), TIMBER)
    # The door step.
    m.span((DOOR_X - 0.62, DOOR_X + 0.62), (0.0, 0.13), (WALL_FRONT + 0.15, WALL_FRONT + 0.45), STONE_DARK)


def shop_window(m: Model) -> None:
    """The big window: warm light behind four Silver Crest packs, a timber frame and a sill."""
    x, y, w, h = WINDOW_X, WINDOW_Y, WINDOW_W, WINDOW_H
    z = WALL_FRONT
    m.span((x - w / 2, x + w / 2), (y - h / 2, y + h / 2), (z - 0.02, z + 0.02), WINDOW_LIGHT, slot=GLOW)
    for i in range(4):
        pack(m, x - w / 2 + (i + 0.5) * w / 4, y - h / 2 + 0.12, z + 0.015, h * 0.68)
    bar = 0.09
    m.span((x - w / 2 - bar, x + w / 2 + bar), (y + h / 2, y + h / 2 + bar), (z - 0.02, z + 0.14), TIMBER)
    m.span((x - w / 2 - bar, x + w / 2 + bar), (y - h / 2 - bar, y - h / 2), (z - 0.02, z + 0.14), TIMBER)
    for x0 in (x - w / 2 - bar, x + w / 2):
        m.span((x0, x0 + bar), (y - h / 2, y + h / 2), (z - 0.02, z + 0.14), TIMBER)
    m.span((x - w / 2 - 0.15, x + w / 2 + 0.15), (y - h / 2 - bar - 0.14, y - h / 2 - bar + 0.005), (z - 0.02, z + 0.24), TIMBER)


def awning(m: Model) -> None:
    """Maroon and cream stripes sloping out over the window, a scalloped edge hanging from them."""
    w, n = WINDOW_W + 0.4, 6
    top, drop, depth = 2.62, 0.24, 0.47
    tilt = math.atan2(drop, depth)
    length = math.hypot(drop, depth) + 0.04
    for i in range(n):
        cx = WINDOW_X - w / 2 + (i + 0.5) * w / n
        hex_code = MAROON if i % 2 == 0 else CREAM
        m.box((cx, top - drop / 2, WALL_FRONT + depth / 2), (w / n, 0.06, length), hex_code, tilt_x=tilt)
        r = w / n / 2
        outline = [(cx + r * math.cos(math.pi + math.pi * k / 16), top - drop - 0.01 + r * 0.55 * math.sin(math.pi + math.pi * k / 16))
                   for k in range(17)]
        m.plate(outline, WALL_FRONT + depth - 0.03, WALL_FRONT + depth + 0.01, hex_code, curved=16)


def sign_board(m: Model, x: float, y: float, z: float, w: float, tall: float, text: str) -> None:
    """A gold-edged maroon board with cream letters, its back at z."""
    m.box((x, y, z + 0.05), (w + 0.12, tall + 0.12, 0.1), GOLD, bevel=0.03)
    m.box((x, y, z + 0.11), (w, tall, 0.06), MAROON, bevel=0.015)
    m.words(text, (x, y, z + 0.13), tall * 0.55, CREAM, 0.03, max_width=w - 0.2)


def outside_body() -> bpy.types.Object:
    m = Model("ShopOutside")
    walls(m)
    roof(m)
    shop_window(m)
    awning(m)
    # The roof sign: two struts hold it off the shingles.
    sign_z = WALL_FRONT + 0.22
    sign_y = 3.62
    sign_board(m, 0.0, sign_y, sign_z, 3.5, 0.8, "Benny's Cards")
    # Off the shingles' edges (a strut face on a tile's side would flicker).
    for x in (-1.1, 1.1):
        m.span((x - 0.06, x + 0.06), (sign_y - 0.42, sign_y - 0.28), (0.9, sign_z + 0.02), TIMBER)
    # Two barrels by the west wall with a Big Potion and a Potion on them.
    for z, kind in ((1.9, 1), (1.42, 0)):
        bx = -WALL_HX - 0.17
        m.cylinder((bx, 0.003, z), 0.2, 0.62, BARREL, sides=28)
        for hy in (0.12, 0.48):
            m.cylinder((bx, hy, z), 0.207, 0.04, HOOP, sides=28)
        supply(m, kind, bx, 0.62, z, 0.9)
    # A flowering bush by the east corner.
    for dx, dz, r in ((0.0, 0.0, 0.3), (-0.3, 0.06, 0.2), (0.22, -0.1, 0.22)):
        m.ball((2.78 + dx, r * 0.75, 1.92 + dz), r, RNG.choice(LEAVES), detail=20, lumpy=0.06)
    # Flowers sit on the middle clump's surface.
    for k in range(7):
        a, b = 0.5 + k * 0.33, 0.5 + 0.35 * math.sin(k * 1.7)
        d = Vector((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)))
        m.ball((2.78 + d.x * 0.29, 0.225 + d.y * 0.29, 1.92 + d.z * 0.29), 0.045, FLOWERS[k % 3], detail=10)
    return m.finish()


def door_hinge() -> tuple:
    """The hinge (the door's origin): the doorway's west side, on the inside face of the shut door,
    at the sill."""
    return (DOOR_X - DOOR_HALF + DOOR_GAP, PLINTH_TOP + 0.01, WALL_FRONT - WALL_THICK + 0.04)


def door_leaf() -> bpy.types.Object:
    """The arched maroon door, built round its hinge: it runs along +x and opens by turning about
    the up axis into the hall. Three grooves and a gold knob on the outside."""
    m = Model("Door")
    width = 2 * (DOOR_HALF - DOOR_GAP)
    r = width / 2
    rect = DOOR_SPRING - door_hinge()[1]
    outline = [(r + r * math.cos(math.pi * k / 20), rect + r * math.sin(math.pi * k / 20)) for k in range(21)]
    outline += [(0.0, 0.0), (width, 0.0)]
    m.plate(outline, 0.0, DOOR_THICK, MAROON, curved=20)
    for i in (-1, 0, 1):
        gx = r + i * width / 3.4
        m.span((gx - 0.015, gx + 0.015), (0.12, rect + 0.3 - abs(i) * 0.12), (DOOR_THICK - 0.01, DOOR_THICK + 0.008), DOOR_GROOVE)
    m.ball((width - 0.16, 0.95, DOOR_THICK + 0.035), 0.05, KNOB, detail=16)
    # The OPEN sign hangs on the door: higher up, the eave hides the wall from the follow camera.
    m.box((r, 1.32, DOOR_THICK + 0.012), (0.56, 0.26, 0.03), OPEN_BOARD, bevel=0.012)
    m.words("OPEN", (r, 1.32, DOOR_THICK + 0.024), 0.17, OPEN_TEXT, 0.02, max_width=0.46)
    ob = m.finish()
    ob.location = at(*door_hinge())
    return ob


# ---------------------------------------------------------------- inside
# The inside is painted (room_paint.py), lit (room_finish.py) and furnished from the parts the four rooms
# share (room_parts.py). Two painted meshes, Room (floor, walls, rug) and Den (what stands and hangs
# there), are baked and then joined with the pictures (Pack, CardBack) into the one ShopInside mesh.
SIZE = (ROOM_W, ROOM_D)
WAINSCOT = 0.94
DEN_WOOD = room_kit.C("8a5634")
DEN_DARK = room_kit.C("5a3422")
DEN_PAPER = room_kit.C("4a3a6c")
DEN_BOARDS = (room_kit.C("7d5239"), room_kit.C("6f4833"), room_kit.C("895b3e"))
VELVET = room_kit.C("8c2a34")
TEAL = room_kit.C("2f6a72")
TEAL_LIGHT = room_kit.C("4f8f94")
BRASS = room_parts.BRASS
THREAD = room_kit.C("e6c98a")
IVORY = room_kit.C("f1e6cd")
DEN_PAINT = {DEN_WOOD: "wood", DEN_DARK: "wood", VELVET: "fabric", BRASS: "metal"}
RC = room_kit.C


def den_room(k: Kit) -> list:
    """The floor, the rug, and the walls: walnut panelling under a plum paper with small gold marks, a gold
    line and a crown moulding, posts where the room opens. Returns the lamps on them."""
    room_parts.planks(k, SIZE, DEN_BOARDS, 1214)
    # The walls' backs, for the sun's shadow (their faces lie just behind the papered ones).
    k.box((0.0, ROOM_H / 2, -ROOM_D / 2 - 0.16), (ROOM_W + 0.58, ROOM_H, 0.3), DEN_DARK, 0.0, segments=1)
    for side in (-1, 1):
        k.box((side * (ROOM_W / 2 + 0.16), ROOM_H / 2, 0.05), (0.3, ROOM_H - 0.01, ROOM_D + 0.1), DEN_DARK, 0.0, segments=1)
        x0 = side * (DOOR_GAP_HALF + (ROOM_W / 2 + 0.29 - DOOR_GAP_HALF) / 2)
        wide = ROOM_W / 2 + 0.29 - DOOR_GAP_HALF
        k.box((x0, 0.13, ROOM_D / 2), (wide - 0.02, 0.26, 0.2), DEN_WOOD, 0.02, segments=2)
        k.box((x0, 0.28, ROOM_D / 2), (wide, 0.05, 0.235), DEN_DARK, 0.02, segments=2)
    room_parts.wall_faces(k, SIZE, WAINSCOT, ROOM_H, 0.0, DEN_PAPER, "paper-diamond")
    room_parts.wall_faces(k, SIZE, 0.0, WAINSCOT, 0.02, DEN_WOOD, "wood")
    room_parts.panels(k, SIZE, 0.29, 0.8, 0.02, (9, 6), DEN_WOOD, 0.1)
    room_parts.skirting(k, SIZE, DEN_DARK, 0.2, 0.06)
    room_parts.rail(k, SIZE, WAINSCOT, DEN_DARK, 0.06)
    room_parts.cornice(k, SIZE, ROOM_H, DEN_DARK, BRASS, 0.06, deep=0.095)
    room_parts.corner_posts(k, SIZE, ROOM_H, DEN_WOOD, DEN_DARK)
    room_parts.round_rug(k, 0.0, TABLE_Z, 1.86, 1.22, VELVET, RC("5a1f35"), (BRASS, TEAL_LIGHT), THREAD, 18)
    room_parts.mat(k, 0.0, ROOM_D / 2 - 0.45, 1.3, 0.6, RC("a5322f"), THREAD)
    return []


def titan_ball(k: Kit, x: float, up: float, z: float, r: float, top: tuple, turn: float = 0.0) -> None:
    """A titan ball: a coloured half over a pale one, a dark seam and a button towards the room."""
    m = Matrix.Translation(room_kit.at(x, up + r, z))
    k.lathe([(0.0, r)] + [(r * math.cos(a), r * math.sin(a)) for a in (1.1, 0.65, 0.12)], top, seg=14, m=m)
    k.lathe([(r * math.cos(a), r * math.sin(a)) for a in (-0.12, -0.65, -1.1)] + [(0.0, -r)], IVORY, seg=14, m=m)
    k.lathe([(r * 0.99, r * 0.13), (r * 1.03, r * 0.1), (r * 1.03, -r * 0.1), (r * 0.99, -r * 0.13)], room_parts.IRON, seg=14, m=m)
    k.disc((x + r * 0.98 * math.sin(turn), up + r, z + r * 0.98 * math.cos(turn)), r * 0.26, r * 0.16, BRASS, seg=10, turn=turn, paint="metal")


def flask(k: Kit, x: float, up: float, z: float, s: float, liquid: tuple) -> None:
    """A round flask, its drink glowing a little, a pale neck, a cork and a paper tag."""
    m = Matrix.Translation(room_kit.at(x, up, z))
    with k.shining(0.14):
        k.lathe([(0.0, 0.0), (0.07 * s, 0.0), (0.118 * s, 0.055 * s), (0.128 * s, 0.11 * s), (0.1 * s, 0.185 * s), (0.045 * s, 0.225 * s)], liquid, seg=12, m=m)
    k.lathe([(0.045 * s, 0.225 * s), (0.04 * s, 0.3 * s), (0.052 * s, 0.31 * s), (0.052 * s, 0.33 * s), (0.0, 0.33 * s)], RC("d9f1f6"), seg=9, m=m)
    k.cyl((x, up + 0.35 * s, z), 0.036 * s, 0.06 * s, RC("b98a58"), seg=8)
    k.lathe([(0.13 * s, 0.09 * s), (0.131 * s, 0.14 * s)], IVORY, seg=12, m=m)


def den_pack(k: Kit, m: Model, x: float, bottom: float, z: float, tall: float) -> None:
    """The Silver Crest pack standing on `bottom`: its foil body, and its picture facing south."""
    w = tall * 0.6
    k.box((x, bottom + tall * 0.49, z + 0.02), (w * 0.97, tall * 0.97, 0.05), RC(PACK_SILVER), 0.016, segments=1, paint="metal")
    m.face((x, bottom + tall / 2, z + 0.052), w, tall, PACK)


def den_supply(k: Kit, kind: int, x: float, up: float, z: float, s: float = 1.0) -> None:
    """0 Potion, 1 Big Potion, 2 Wake-Up Berry, 3 Lucky Charm, standing on `up`."""
    if kind == 0:
        flask(k, x, up, z, s, RC("d8343a"))
    elif kind == 1:
        flask(k, x, up, z, 1.4 * s, RC("3873ce"))
    elif kind == 2:
        for dx, dz, du in ((-0.075, 0.02, 0.075), (0.075, 0.0, 0.075), (0.0, -0.04, 0.17)):
            k.ball((x + dx * s, up + du * s, z + dz * s), 0.082 * s, RC("8a4fd0"), seg=10)
        for a in (0.4, 2.4, 4.4):
            k.ball((x + 0.05 * s * math.cos(a), up + 0.255 * s, z - 0.04 * s + 0.05 * s * math.sin(a)), 0.05 * s, room_parts.LEAVES[1], sq=(1.0, 0.25, 0.7), seg=8)
    else:
        k.cyl((x, up + 0.02 * s, z), 0.07 * s, 0.04 * s, DEN_DARK, seg=16, bevel=0.006)
        k.cyl((x, up + 0.08 * s, z), 0.01 * s, 0.1 * s, BRASS, seg=6, paint="metal")
        for n in range(4):
            a = n * math.pi / 2 + math.pi / 4
            k.ball((x + 0.066 * s * math.cos(a), up + (0.2 + 0.066 * math.sin(a)) * s, z), 0.066 * s, RC("f2c33a"), sq=(1.0, 1.0, 0.4), seg=10, paint="metal")


def den_cards(k: Kit, m: Model) -> tuple:
    """Twenty cards in slim gold frames on the back wall, a picture light over each half, round the lit
    "Benny's" sign. Returns each card face's middle and the lamps."""
    back = -ROOM_D / 2
    spots = []
    for y in CARD_ROWS_Y:
        for x in CARD_XS:
            kk = Kit(painted=True, paint_of=DEN_PAINT)
            room_parts.plate(kk, (x - CARD_W / 2 - 0.055, x + CARD_W / 2 + 0.055), (y - CARD_H / 2 - 0.055, y + CARD_H / 2 + 0.055), 0.0, 0.045, BRASS, "metal", 0.02)
            room_parts.plate(kk, (x - CARD_W / 2 - 0.028, x + CARD_W / 2 + 0.028), (y - CARD_H / 2 - 0.028, y + CARD_H / 2 + 0.028), 0.042, 0.008, IVORY, "plain", 0.004)
            room_parts.pour(k, kk, room_parts.on_wall("back", 0.0, SIZE))
            m.face((x, y, back + 0.056), CARD_W, CARD_H, CARD_BACK)
            spots.append((x, y, back + 0.056))
    lamps = []
    hung = Kit(painted=True, paint_of=DEN_PAINT)
    for side in (-1, 1):
        x = side * (CARD_XS[5] + CARD_XS[9]) / 2
        hung.cyl((x, 2.76, 0.17), 0.028, 2.7, BRASS, seg=10, paint="metal", m=Matrix.Rotation(math.pi / 2, 4, "Y"))
        with hung.shining(0.95):
            hung.box((x, 2.738, 0.172), (2.6, 0.014, 0.03), room_parts.SHADE_LIT, 0.0, segments=1)
        for dx in (-1.0, 1.0):
            hung.tube([room_kit.at(x + dx, 2.8, 0.0), room_kit.at(x + dx, 2.83, 0.1), room_kit.at(x + dx, 2.77, 0.165)], 0.009, BRASS, sides=5, paint="metal")
        for dx in (-0.8, 0.0, 0.8):
            lamps.append(Lamp((x + dx, 2.68, back + 0.24), (1.0, 0.78, 0.5), 0.2, 0.1))
    # The sign: a carved board in a gold frame, lit bulbs round it.
    y, w, h = 2.4, 1.42, 0.6
    hung.box((0.0, y, 0.035), (w + 0.12, h + 0.12, 0.07), DEN_DARK, 0.03, segments=2)
    hung.box((0.0, y, 0.06), (w + 0.02, h + 0.02, 0.05), BRASS, 0.015, segments=1, paint="metal")
    hung.box((0.0, y, 0.07), (w - 0.08, h - 0.08, 0.05), RC("8c2a34"), 0.012, segments=1, paint="wood")
    hung.text("Benny's", (0.0, y - 0.01, 0.1), 0.4, RC("ffe6a6"), 1.12, thick=0.025)
    n = 18
    for i in range(n):
        t = 2 * (w + h) * i / n
        edge = [(-w / 2 + t, h / 2)] if t < w else [(w / 2, h / 2 - (t - w))] if t < w + h else [(w / 2 - (t - w - h), -h / 2)] if t < 2 * w + h else [(-w / 2, -h / 2 + (t - 2 * w - h))]
        with hung.shining(0.95):
            hung.ball((edge[0][0], y + edge[0][1], 0.095), 0.026, RC("ffe9b8"), seg=6)
    room_parts.pour(k, hung, room_parts.on_wall("back", 0.0, SIZE))
    lamps.append(Lamp((0.0, 2.2, back + 0.45), (1.0, 0.74, 0.42), 0.32, 0.2))
    return spots, lamps


def den_counter(k: Kit, m: Model) -> list:
    """The counter: a teal panelled front between fluted corner posts on a dark foot, a thick rounded walnut
    top, a brass rail; on it the till, a green reading lamp, a bell and a stand of packs."""
    z, w = COUNTER_Z, COUNTER_W
    front = z + 0.375
    k.box((0.0, 0.07, z), (w - 0.06, 0.14, 0.7), DEN_DARK, 0.02, segments=1)
    k.box((0.0, 0.53, z), (w - 0.02, 0.82, 0.73), TEAL, 0.02, segments=2, paint="wood")
    k.box((0.0, 1.0, z), (w + 0.16, 0.09, 0.9), DEN_WOOD, 0.035, segments=3)
    k.box((0.0, 0.935, z), (w + 0.06, 0.05, 0.8), DEN_DARK, 0.015, segments=1)
    for i in range(3):
        x = -0.68 + i * 0.68
        for grow, thick, c in ((0.0, 0.018, TEAL_LIGHT), (-0.045, 0.026, TEAL)):
            kk = Kit(painted=True)
            room_parts.plate(kk, (x - 0.27 - grow, x + 0.27 + grow), (0.24 - grow, 0.84 + grow), 0.0, thick, c, "wood", 0.012)
            room_parts.pour(k, kk, Matrix.Translation(room_kit.at(0.0, 0.0, front - 0.012)))
        k.lathe([(0.0, 0.0), (0.05, 0.0), (0.05, 0.012), (0.0, 0.014)], BRASS, seg=14, paint="metal",
                m=Matrix.Translation(room_kit.at(x, 0.54, front + 0.012)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    for side in (-1, 1):
        k.box((side * (w / 2 - 0.05), 0.53, front - 0.02), (0.1, 0.82, 0.08), DEN_WOOD, 0.02, segments=2)
    k.tube([room_kit.at(x, 0.2, front + 0.06) for x in (-w / 2 + 0.08, 0.0, w / 2 - 0.08)], 0.017, BRASS, sides=8, paint="metal")
    for x in (-0.95, 0.0, 0.95):
        k.tube([room_kit.at(x, 0.2, front + 0.06), room_kit.at(x, 0.17, front - 0.02)], 0.012, BRASS, sides=6, paint="metal")
    back = -ROOM_D / 2
    for side in (1, -1):
        sx = side * (w / 2 - 0.15)
        long_ = z - 0.3 - back
        k.box((sx, 0.48, back + long_ / 2), (0.3, 0.94, long_ - 0.02), TEAL, 0.015, segments=1, paint="wood")
        k.box((sx, 0.995, back + long_ / 2 - 0.02), (0.38, 0.08, long_ - 0.06), DEN_WOOD, 0.025, segments=2)
    # The till: an old brass one on a wooden drawer, its keys in rows, a little lit price window.
    top, rx = 1.045, -w / 2 + 0.46
    k.box((rx, top + 0.06, z), (0.5, 0.12, 0.42), DEN_DARK, 0.015, segments=2)
    k.box((rx, top + 0.06, z + 0.212), (0.42, 0.075, 0.012), DEN_WOOD, 0.005, segments=1)
    k.ball((rx, top + 0.06, z + 0.225), 0.016, BRASS, seg=8, paint="metal")
    k.box((rx, top + 0.2, z - 0.05), (0.44, 0.18, 0.28), RC("b03a2e"), 0.05, segments=3, paint="plain")
    k.box((rx, top + 0.34, z - 0.08), (0.36, 0.16, 0.16), RC("b03a2e"), 0.035, segments=2, paint="plain")
    with k.shining(0.7):
        k.box((rx, top + 0.35, z + 0.0), (0.27, 0.085, 0.012), RC("a6ecd0"), 0.0, segments=1)
    for row in range(3):
        for i in range(4):
            k.cyl((rx - 0.105 + i * 0.07, top + 0.165 + row * 0.03, z + 0.17 - row * 0.045), 0.02, 0.05, IVORY if (i + row) % 3 else RC("d2a046"), seg=6)
    # The bell and the lamp.
    k.cyl((-0.12, top + 0.01, z + 0.25), 0.06, 0.02, DEN_DARK, seg=18)
    k.lathe([(0.055, 0.0), (0.05, 0.025), (0.03, 0.047), (0.0, 0.052)], BRASS, seg=16, paint="metal", m=Matrix.Translation(room_kit.at(-0.12, top + 0.02, z + 0.25)))
    k.cyl((-0.12, top + 0.08, z + 0.25), 0.009, 0.02, BRASS, seg=8, paint="metal")
    # A tray of packs, stepped.
    k.box((0.55, top + 0.025, z + 0.03), (0.94, 0.05, 0.32), DEN_DARK, 0.012, segments=2)
    k.box((0.55, top + 0.06, z - 0.06), (0.9, 0.04, 0.12), DEN_WOOD, 0.01, segments=1)
    for i, dx in enumerate((-0.3, 0.0, 0.3)):
        den_pack(k, m, 0.55 + dx, top + 0.05, z - 0.01 + (0.03 if i == 1 else 0.0), 0.38 + (0.06 if i == 1 else 0.0))
    return []


def den_table(k: Kit, m: Model) -> list:
    """The pack table: a turned foot, a round top with a gold rim and an inlaid star, the big pack on a lit
    stand; ten small lamps in brass cups on the floor round it."""
    z = TABLE_Z
    at_ = Matrix.Translation(room_kit.at(0.0, 0.0, z))
    k.lathe([(0.0, 0.03), (0.52, 0.03), (0.54, 0.06), (0.5, 0.1), (0.3, 0.13), (0.22, 0.18), (0.2, 0.26), (0.27, 0.31), (0.34, 0.36), (0.6, 0.39)], DEN_DARK, seg=36, m=at_, paint="wood")
    k.lathe([(0.6, 0.39), (1.02, 0.4), (1.1, 0.42), (1.13, 0.455), (1.1, 0.5), (1.06, 0.512)], DEN_WOOD, seg=56, m=at_, paint="wood")
    k.lathe([(1.06, 0.508), (1.05, 0.52), (1.0, 0.52), (0.985, 0.51)], BRASS, seg=56, m=at_, paint="metal")
    k.lathe([(0.99, 0.51), (0.0, 0.51)], TEAL, seg=56, m=at_, paint="fabric")
    star = [(p[0], z - p[1]) for p in room_parts.star_points(0.0, 0.0, 0.9, 10, 0.62)]
    room_parts.floor_poly(k, star, 0.5125, RC("3c7f86"))
    room_parts.floor_poly(k, [(p[0], z - p[1]) for p in room_parts.star_points(0.0, 0.0, 0.66, 10, 0.68, math.pi / 10)], 0.514, THREAD)
    room_parts.floor_poly(k, [(p[0], z - p[1]) for p in room_parts.star_points(0.0, 0.0, 0.62, 10, 0.68, math.pi / 10)], 0.5155, TEAL)
    k.lathe([(0.44, 0.51), (0.44, 0.535), (0.42, 0.55), (0.0, 0.55)], DEN_DARK, seg=36, m=at_, paint="wood")
    with k.shining(0.9):
        k.lathe([(0.445, 0.518), (0.452, 0.526), (0.445, 0.534)], room_parts.SHADE_LIT, seg=36, m=at_)
    den_pack(k, m, 0.0, 0.55, z - 0.05, 1.1)
    lamps = [Lamp((0.0, 0.62, z + 0.42), (1.0, 0.8, 0.5), 0.09, 0.1), Lamp((0.0, 0.62, z - 0.42), (1.0, 0.8, 0.5), 0.07, 0.1)]
    for i in range(10):
        a = 2 * math.pi * i / 10
        x, s = math.cos(a) * 1.35, z + math.sin(a) * 1.35
        here = Matrix.Translation(room_kit.at(x, 0.0, s))
        k.lathe([(0.1, 0.02), (0.1, 0.038), (0.07, 0.046), (0.064, 0.036)], BRASS, seg=12, m=here, paint="metal")
        k.lathe([(0.068, 0.036), (0.055, 0.058), (0.0, 0.074)], RC("ffd27a"), seg=10, m=here, glow=True)
        lamps.append(Lamp((x, 0.13, s), (1.0, 0.72, 0.36), 0.03, 0.05))
    return lamps


def den_shelf(k: Kit) -> list:
    """The supply shelf: a walnut bookcase with a carved top, boarded back, a lamp under its head, the
    supplies on three boards with a price tag each, and baskets of berries below."""
    x, z, w = -3.6, -1.1, 1.5
    k.box((x, 0.98, z - 0.02), (w - 0.06, 1.82, 0.05), DEN_WOOD, 0.0, segments=1, paint="boards")
    for side in (1, -1):
        k.box((x + side * (w / 2 - 0.02), 0.96, z + 0.19), (0.08, 1.9, 0.44), DEN_WOOD, 0.015, segments=2)
        k.box((x + side * (w / 2 - 0.02), 0.96, z + 0.412), (0.05, 1.6, 0.014), DEN_DARK, 0.005, segments=1)
    k.box((x, 0.09, z + 0.18), (w + 0.1, 0.16, 0.46), DEN_DARK, 0.015, segments=2)
    k.box((x, 1.9, z + 0.2), (w + 0.08, 0.07, 0.5), DEN_DARK, 0.025, segments=2)
    crest = [(-0.62, 0.0), (0.62, 0.0), (0.56, 0.06), (0.34, 0.08), (0.2, 0.17), (0.0, 0.21), (-0.2, 0.17), (-0.34, 0.08), (-0.56, 0.06)]
    k.prism(crest, 0.05, DEN_WOOD, Matrix.Translation(room_kit.at(x, 1.93, z + 0.36)), paint="wood")
    k.disc((x, 2.03, z + 0.42), 0.055, 0.03, BRASS, seg=16, paint="metal")
    with k.shining(0.9):
        k.box((x, 1.85, z + 0.33), (w - 0.3, 0.02, 0.05), room_parts.SHADE_LIT, 0.0, segments=1)
    for row, kinds in enumerate(((0, 0, 1), (2, 2, 3), (3, 1, 2))):
        up = 0.3 + row * 0.56
        k.box((x, up, z + 0.19), (w - 0.1, 0.05, 0.42), DEN_WOOD, 0.012, segments=1)
        for i, kind in enumerate(kinds):
            den_supply(k, kind, x + (i - 1) * 0.42, up + 0.025, z + 0.2, 0.86 if kind == 1 else 1.0)
            k.box((x + (i - 1) * 0.42, up + 0.0, z + 0.408), (0.13, 0.055, 0.008), IVORY, 0.0, segments=1)
            k.box((x + (i - 1) * 0.42, up + 0.004, z + 0.414), (0.08, 0.01, 0.003), RC("8c2a34"), 0.0, segments=1)
    return [Lamp((x - 0.35, 1.8, z + 0.34), (1.0, 0.76, 0.45), 0.12, 0.08), Lamp((x + 0.35, 1.8, z + 0.34), (1.0, 0.76, 0.45), 0.12, 0.08)]


def den_cases(k: Kit) -> tuple:
    """Three show cases along the east wall: a panelled foot, a lit glass box in a brass frame with cards and
    titan balls on velvet inside, two supplies on top. Returns their blocks and lamps."""
    blocks, lamps = [], []
    for n, z in enumerate((-0.6, 0.9, 2.2)):
        k.box((3.7, 0.05, z), (0.74, 0.1, 1.02), DEN_DARK, 0.012, segments=1)
        k.box((3.7, 0.33, z), (0.78, 0.48, 1.08), DEN_WOOD, 0.02, segments=2)
        turn = Matrix.Translation(room_kit.at(3.31, 0.0, z)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
        kk = Kit(painted=True, paint_of=DEN_PAINT)
        for dx in (-0.26, 0.26):
            room_parts.plate(kk, (dx - 0.22, dx + 0.22), (0.16, 0.5), -0.004, 0.016, DEN_DARK, "wood", 0.012)
            room_parts.plate(kk, (dx - 0.18, dx + 0.18), (0.2, 0.46), 0.008, 0.012, DEN_WOOD, "wood", 0.012)
        # Behind the glass: velvet, three cards standing, a ball between them; all of it lit.
        with kk.shining(0.34):
            room_parts.poly(kk, [(-0.5, 0.58), (0.5, 0.58), (0.5, 0.97), (-0.5, 0.97)], 0.0, RC("7e3350"), "fabric")
            for i, c in enumerate(("e2574a", "4b87d6", "5da85a")):
                cx = -0.32 + i * 0.32
                room_parts.poly(kk, [(cx - 0.1, 0.62), (cx + 0.1, 0.62), (cx + 0.1, 0.9), (cx - 0.1, 0.9)], 0.004, RC("f3dfa6"), "plain")
                room_parts.poly(kk, [(cx - 0.085, 0.64), (cx + 0.085, 0.64), (cx + 0.085, 0.885), (cx - 0.085, 0.885)], 0.006, RC(c), "plain")
                room_parts.poly(kk, room_parts.star_points(cx, 0.775, 0.06, 5 + (i + n) % 3, 0.5), 0.008, RC("fff3cf"), "plain")
                room_parts.poly(kk, [(cx - 0.07, 0.655), (cx + 0.07, 0.655), (cx + 0.07, 0.69), (cx - 0.07, 0.69)], 0.008, RC("f3dfa6"), "plain")
        # A streak of light on the pane.
        with kk.shining(0.3):
            room_parts.poly(kk, [(-0.44, 0.6), (-0.36, 0.6), (-0.2, 0.95), (-0.28, 0.95)], 0.0095, RC("a7b7cf"), "plain")
        for a, b in (((-0.54, -0.5), (0.56, 0.99)), ((0.5, 0.54), (0.56, 0.99)), ((-0.5, 0.5), (0.56, 0.59)), ((-0.5, 0.5), (0.96, 0.99))):
            room_parts.plate(kk, a, b, 0.0, 0.022, BRASS, "metal", 0.006)
        room_parts.pour(k, kk, turn)
        k.box((3.71, 0.775, z), (0.76, 0.41, 1.07), DEN_DARK, 0.0, segments=1)
        k.box((3.7, 1.0, z), (0.8, 0.05, 1.12), BRASS, 0.015, segments=2, paint="metal")
        with k.shining(0.12):
            k.box((3.7, 1.02, z), (0.7, 0.03, 1.02), RC("bfe0ea"), 0.008, segments=1)
        for i in range(2):
            kind = (2 * n + i) % 4
            k.cyl((3.7, 1.045, z - 0.24 + i * 0.48), 0.15, 0.03, VELVET, seg=20, bevel=0.008)
            den_supply(k, kind, 3.7, 1.06, z - 0.24 + i * 0.48, 0.85 if kind == 1 else 1.0)
        blocks.append([3.7, z, 0.85, 1.15])
        lamps.append(Lamp((3.22, 0.78, z), (1.0, 0.76, 0.5), 0.05, 0.1))
    return blocks, lamps


def den_walls(k: Kit) -> list:
    """What hangs on the side walls: a curtained window, shelves of binders, boxes, balls and a cup, framed
    pictures, and wall lamps."""
    lamps = [room_parts.window(k, "left", 1.55, SIZE, 1.25, 1.3, 2.35, DEN_WOOD, VELVET, BRASS, (3, 2), seed=3, tie=BRASS)]
    for wall, along in (("left", 0.05), ("left", 2.95), ("right", -1.55), ("right", 2.95), ("left", -3.05)):
        lamps.append(room_parts.sconce(k, wall, along, SIZE, 1.75))
    kk = Kit(painted=True, paint_of=DEN_PAINT)
    rng = random.Random(5)
    # The long shelf over the show cases (it reads left to right as north to south: the wall is east).
    room_parts.shelf(kk, 0.0, 1.95, 3.3, 0.2, DEN_WOOD, DEN_DARK)
    room_parts.books(kk, -1.6, -0.95, 1.95, 0.02, 0.3, rng)
    for i, c in enumerate(("c8443a", "3f78c4", "5da04a", "e0a63a")):
        titan_ball(kk, -0.72 + i * 0.25, 1.95, 0.11, 0.095, RC(c))
    for i, (c, w) in enumerate((("2e7d74", 0.22), ("b2302c", 0.2), ("3a5f9c", 0.24))):
        bx = 0.42 + i * 0.27
        room_parts.plate_box(kk, (bx - w / 2, bx + w / 2), (1.95, 2.16), (0.03, 0.17), RC(c), "plain")
        room_parts.poly(kk, room_parts.star_points(bx, 2.055, 0.065), 0.172, RC("f3dfa6"), "plain")
    kk.lathe([(0.0, 0.0), (0.06, 0.0), (0.06, 0.05), (0.02, 0.07), (0.018, 0.12), (0.07, 0.17), (0.09, 0.27), (0.096, 0.28), (0.08, 0.27), (0.0, 0.2)], BRASS, seg=18,
             paint="metal", m=Matrix.Translation(room_kit.at(1.42, 1.95, 0.11)))
    room_parts.pour(k, kk, room_parts.on_wall("right", 0.8, SIZE))
    # A framed picture: a mountain at sunset, over a small shelf.
    for wall, along, w, h, seed in (("left", -2.0, 0.95, 0.66, 1), ("right", -2.55, 0.95, 0.72, 2)):
        kk = Kit(painted=True, paint_of=DEN_PAINT)
        y = 1.98
        room_parts.frame(kk, 0.0, y, w, h, BRASS, None, 0.05, 0.04, "metal")
        room_parts.landscape(kk, 0.0, y, w, h, "sunset" if seed == 1 else "lake")
        room_parts.pour(k, kk, room_parts.on_wall(wall, along, SIZE))
    kk = Kit(painted=True, paint_of=DEN_PAINT)
    room_parts.shelf(kk, 0.0, 1.36, 1.5, 0.2, DEN_WOOD, DEN_DARK)
    room_parts.books(kk, -0.7, -0.05, 1.36, 0.02, 0.26, rng)
    titan_ball(kk, 0.12, 1.36, 0.11, 0.09, RC("8a4fd0"))
    room_parts.potted(kk, 0.36, 1.36, 0.11, 0.075, RC("c4724a"), 8, 4)
    titan_ball(kk, 0.6, 1.36, 0.11, 0.09, RC("e0a63a"))
    room_parts.pour(k, kk, room_parts.on_wall("left", -2.0, SIZE))
    kk = Kit(painted=True, paint_of=DEN_PAINT)
    flags = [RC("b03a3a"), RC("e0b050"), RC("2f7a80"), RC("efe2c4")]
    room_parts.bunting(kk, -1.1, 1.2, 2.72, 0.16, 0.03, flags)
    room_parts.pour(k, kk, room_parts.on_wall("right", 0.7, SIZE))
    return lamps


def inside_body(blend_dir: str) -> tuple:
    room_paint.LIT_EDGES = True
    k, den, m = Kit(painted=True, paint_of=DEN_PAINT), Kit(painted=True, paint_of=DEN_PAINT), Model("ShopInside")
    lamps = den_room(k)
    cards, more = den_cards(den, m)
    lamps += more + den_counter(den, m) + den_table(den, m) + den_shelf(den)
    case_blocks, more = den_cases(den)
    lamps += more + den_walls(den)
    room_parts.tall_plant(den, -4.0, 2.8, (0.36, 0.32), RC("b9683f"), 3)
    # The lamp under the ceiling over the table (RoomShell draws it, with the beams).
    lamps.append(Lamp((0.0, 2.76, TABLE_Z), (1.0, 0.76, 0.45), 2.4, 0.15))
    pictures = m.finish()
    for name in ("Palette", "Glow"):  # The painted meshes' own have these names.
        spare = bpy.data.materials.get(name)
        if spare is not None:
            bpy.data.materials.remove(spare)
    painted = [k.mesh("Room"), den.mesh("Den")]
    gone = room_finish.cull(painted)
    print("SHOP inside: %d hidden faces taken out" % gone)
    room_finish.finish(painted, blend_dir, "Den", lamps, (ROOM_W / 2, ROOM_D / 2), dim=0.78, lift=1.0)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [pictures, *painted]:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = pictures
    bpy.ops.object.join()
    body = pictures
    nodes = [body]
    for i, (x, y, z) in enumerate(cards):
        nodes.append(empty("Card%d" % (i + 1), x, y, z))
    for i, (x, z) in enumerate(TITAN_SPOTS):
        nodes.append(empty("TitanSpot%d" % (i + 1), x, 0.0, z))
    nodes.append(empty("Npc", NPC_SPOT[0], 0.0, NPC_SPOT[1]))
    nodes.append(empty("Counter", COUNTER_SPOT[0], 0.0, COUNTER_SPOT[1]))
    hz = ROOM_D / 2
    kerb_w = ROOM_W / 2 - DOOR_GAP_HALF
    blocks = [
        [0.0, COUNTER_Z, COUNTER_W + 0.2, 0.95],
        *[[side * (COUNTER_W / 2 - 0.15), (-ROOM_D / 2 + COUNTER_Z - 0.3) / 2, 0.4, COUNTER_Z - 0.3 + ROOM_D / 2]
          for side in (-1, 1)],
        [0.0, TABLE_Z, 2 * TABLE_R, 2 * TABLE_R, TABLE_R],
        [-3.6, -0.9, 1.65, 0.6],
        *case_blocks,
        [-4.0, 2.8, 0.65, 0.65, 0.325],
        [-(DOOR_GAP_HALF + kerb_w / 2), hz, kerb_w, 0.24],
        [DOOR_GAP_HALF + kerb_w / 2, hz, kerb_w, 0.24],
    ]
    return nodes, blocks


# ---------------------------------------------------------------- export
def point_at_pictures(glb: str, out_dir: str) -> None:
    """Rewrites the GLB so its pictures are links to the repo's own files (../../../pack/<name>),
    as seen from `out_dir` where it will live, instead of copies inside it."""
    with open(glb, "rb") as f:
        data = f.read()
    magic, version, _length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2
    json_len, json_type = struct.unpack_from("<I4s", data, 12)
    assert json_type == b"JSON"
    doc = json.loads(data[20:20 + json_len])
    bin_off = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<I4s", data, bin_off)
    assert bin_type == b"BIN\x00"
    blob = data[bin_off + 8:bin_off + 8 + bin_len]
    out_dir = os.path.abspath(out_dir)
    dropped = set()
    for image in doc.get("images", []):
        name = image.get("name", "")
        path = next((p for p in PICTURES.values() if os.path.splitext(os.path.basename(p))[0] == name), None)
        if path is None:
            if name.endswith(("-colour", "-light")):
                continue  # The inside's own baked pictures stay in the GLB.
            raise SystemExit("build_shop: unknown picture %s in %s" % (name, glb))
        dropped.add(image.pop("bufferView"))
        image.pop("mimeType", None)
        image["uri"] = os.path.relpath(os.path.join(REPO, path), out_dir).replace(os.sep, "/")
    views, remap, new_blob = [], {}, bytearray()
    for i, view in enumerate(doc["bufferViews"]):
        if i in dropped:
            continue
        chunk = blob[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
        while len(new_blob) % 4:
            new_blob.append(0)
        view["byteOffset"] = len(new_blob)
        new_blob += chunk
        remap[i] = len(views)
        views.append(view)
    while len(new_blob) % 4:
        new_blob.append(0)
    doc["bufferViews"] = views
    doc["buffers"][0]["byteLength"] = len(new_blob)
    for acc in doc.get("accessors", []) + doc.get("images", []):
        if "bufferView" in acc:
            acc["bufferView"] = remap[acc["bufferView"]]
    text = json.dumps(doc, separators=(",", ":")).encode()
    while len(text) % 4:
        text += b" "
    total = 12 + 8 + len(text) + 8 + len(new_blob)
    with open(glb, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(text), b"JSON"))
        f.write(text)
        f.write(struct.pack("<I4s", len(new_blob), b"BIN\x00"))
        f.write(new_blob)


def export(obs: list, path: str, blend: str, out_dir: str, painted: bool = False) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        if ob.type == "MESH":
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.transform_apply(location=ob is obs[0], rotation=True, scale=True)
            ob.select_set(False)
    for ob in obs:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="ACTIVE" if painted else "MATERIAL",
                              export_texcoords=True, export_normals=True, export_image_format="JPEG" if painted else "AUTO",
                              export_jpeg_quality=90)
    point_at_pictures(path, out_dir)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    for ob in obs:
        if ob.type == "MESH":
            tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
            print("SHOP %s/%s tris=%d materials=%d size=%.2fx%.2fx%.2f" % (
                os.path.basename(path), ob.name, tris, len(ob.data.materials), *ob.dimensions))


def bounds(obs: list) -> tuple:
    """The Godot-axes box (min, max) round every mesh vertex of `obs`."""
    lo, hi = [1e9] * 3, [-1e9] * 3
    for ob in obs:
        if ob.type != "MESH":
            continue
        for v in ob.data.vertices:
            w = ob.matrix_world @ v.co
            g = (w.x, w.z, -w.y)
            for i in range(3):
                lo[i] = min(lo[i], g[i])
                hi[i] = max(hi[i], g[i])
    return lo, hi


def up_to(v: float, step: float = 0.05) -> float:
    return round(math.ceil(v / step - 1e-6) * step, 2)


def main() -> None:
    """Builds both models and building.json into a scratch folder, checks the limits, and only then
    copies all three into --out, so a failed check never leaves a half-rebuilt set."""
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    stage = os.path.join(a.blend_dir, "stage")
    os.makedirs(stage, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    outside = [outside_body(), door_leaf()]
    # The door's location reaches matrix_world only after an update.
    bpy.context.view_layer.update()
    # The origin goes to the middle of the footprint: the awning and step stand out further at the
    # front than the plinth at the back, so the whole shop moves back to balance them.
    lo, hi = bounds(outside)
    dx, dz = -(lo[0] + hi[0]) / 2, -(lo[2] + hi[2]) / 2
    for ob in outside:
        ob.location += at(dx, 0.0, dz)
    bpy.context.view_layer.update()
    lo, hi = bounds(outside)
    footprint = [up_to(max(-lo[0], hi[0]) * 2), up_to(hi[1]), up_to(max(-lo[2], hi[2]) * 2)]
    if footprint[0] > FOOTPRINT_LIMIT[0] or footprint[2] > FOOTPRINT_LIMIT[1]:
        raise SystemExit("build_shop: the outside is %.2f x %.2f, over %s" % (footprint[0], footprint[2], FOOTPRINT_LIMIT))
    export(outside, os.path.join(stage, "outside.glb"), os.path.join(a.blend_dir, "outside.blend"), a.out)

    RNG.seed(1214)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    inside, blocks = inside_body(a.blend_dir)
    export(inside, os.path.join(stage, "inside.glb"), os.path.join(a.blend_dir, "inside.blend"), a.out, painted=True)

    info = {
        "footprint": footprint,
        "door": [round(DOOR_X + dx, 3), round(WALL_FRONT + dz, 3)],
        "room": [ROOM_W, ROOM_D],
        "blocks": [[round(v, 3) for v in b] for b in blocks],
        "spots": {"npc": list(NPC_SPOT), "counter": list(COUNTER_SPOT)},
    }
    with open(os.path.join(stage, "building.json"), "w") as f:
        f.write(json.dumps(info, indent=1) + "\n")
    for name in ("outside.glb", "inside.glb", "building.json"):
        shutil.copyfile(os.path.join(stage, name), os.path.join(a.out, name))
    room_paint.take_out_textures(os.path.join(a.out, "inside.glb"), a.out)
    print("SHOP building.json %s" % json.dumps(info))


main()
