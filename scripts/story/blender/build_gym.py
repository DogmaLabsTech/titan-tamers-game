"""Builds the first gym (outside and inside) in headless Blender. Its leader is built with the
game's other people (build_people.py).

Needs Blender 5.2 or newer (made with 5.3). Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_gym.py -- \
      --out assets/story/buildings/gym --blend-dir <scratch folder>
Writes outside.glb, inside.glb, building.json and the inside's textures into --out, and saves each
model as <blend-dir>/<name>.blend so an asset check can read it. The inside's bakes are noisy and the
glTF exporter orders triangles differently each run, so their files differ every rebuild; building.json
comes out the same byte for byte. After a rebuild that did not mean to change the outside, take
outside.glb back from git (git checkout) rather than commit a reordered copy.

The design: outside an arena (a round stadium with a navy dome ribbed in
gold, flags on poles, two banners, a GYM sign and two fire bowls at the door) and inside the leader's
hall (red pillars, fire bowls, the leader's dais and throne, the badge board). The hall's plan leads
straight to the leader, past two battles nobody can skip: one straight carpet from the door to the
throne with nothing standing on it, and two fences across the hall, each with a double gate over the carpet; a gym member
stands on the flat mat before each gate (numbered 1 and 2) and the gate opens when they are beaten
(scripts/story/gym_life.gd). Every town's gym is this one room: the gates, the mats, the cloths and
the marks are made so the game can dress it for each gym's type (GymLife.dress): "Accent" is navy
everywhere, "Type" (the mats, the carpet's middle, the columns' banners, the walls' band) takes the type's colour, "Third" (the
columns, the banner, the throne's cloth) goes with it, and of the five Emblem meshes only the type's
own shows (nature's leaf, as made). The building contract every building follows (sizes, node names,
building.json) holds here too; tests/story/test_building_gym.gd checks the gym keeps it.

The outside's materials (at most 6 a model):
  Palette  base colour from the vertex colours, like the town pieces (scripts/story/piece_import.gd
           turns that on when Godot imports the model): stone, walls, wood, cloth, the hall's dark.
  Accent   the type colour (navy): dome, roof band, trims, banners, the door.
  Gold     trim that shines a little: ribs, frames, the sign's letters.
  Glow     the fire in the bowls (vertex colours; piece_import.gd and DayCycle make it shine).
Round parts are smooth shaded (edges sharper than SHARP_ANGLE stay crisp), so they show no facets.
The inside is painted like the home and the Medical Center (see "the inside" below).

Godot axes: y up, +z south (towards the camera). Every helper here takes (x, up, south) in metres and
turns it into Blender's (x, -south, up).
"""

import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gym_crown  # the columns' tops, the fires and the fire mark
import gym_parts  # the gates, posts, fences, benches and marks
import gym_props  # the centrepieces
import room_finish  # the inside's light
import room_paint  # the inside's paint (the home's)
import room_parts  # the walls and windows the rooms share
from room_kit import C, Kit
from room_kit import at as AT

# ---------------------------------------------------------------- colours (sRGB hex)
NAVY, GOLD = "2b3566", "e0b050"
TYPE_GREEN = "5f8a3e"           # nature's, the inside's type colour as made (GymLife.dress changes it)
COLUMNS_RED = "96232f"          # and its third colour: the columns, the banner and the throne's cloth
PALE, STONE, STONE_DARK, RED = "ece6d7", "c5c0b8", "8c877e", "b8303a"
POLE, HALL, WHITE = "6b4f38", "120e10", "e8eef5"
FLAME_DEEP, FLAME, FLAME_TIP = "ff7a2a", "ffb03a", "ff8c32"
SOCKET = "1c2344"

# ---------------------------------------------------------------- the contract's sizes
LIMIT_OUTSIDE = (8.5, 8.0)
ROOM_W, ROOM_D, ROOM_H = 9.0, 12.0, 3.0
DOOR_GAP_HALF = 1.1

# ---------------------------------------------------------------- the arena's measures
# The stadium: a round wall WALL_R about (0, STADIUM_Z) before the model is centred, WALL_H high.
STADIUM_Z = -0.4
WALL_R, WALL_H = 3.45, 3.0
BAND_R = 3.6
DOME_R, DOME_H, DOME_BASE = 2.75, 1.55, 3.25
# The porch: its front at PORCH_FRONT; an arched opening DOOR_HALF either side of the middle, its
# arch about ARCH_Y; behind it a dark hall HALL_HALF either side, HALL_TOP high, back to HALL_BACK.
PORCH_FRONT = 3.5
PORCH_HALF = 1.35
FRAME_DEPTH = 0.25
SLAB_TOP = 0.06
# The stone apron in front of the porch, which the fire bowls stand on, reaches APRON_FRONT.
APRON_FRONT = 3.9
DOOR_HALF = 0.7
ARCH_Y = 1.45
HALL_HALF, HALL_TOP, HALL_BACK = 0.76, 2.2, 1.72
# The door leaf: LEAF_HALF either side of the middle, hinged on its left (-x) edge at the back of the
# arch's frame, so it swings in (HouseLife turns it +88 degrees about y) flat along the hall's wall.
LEAF_HALF, LEAF_THICK = 0.66, 0.05

SHARP_ANGLE = math.radians(40.0)

MATS: dict = {}


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", required=True)
    p.add_argument("--only", choices=["inside", "props"], help="build only the inside (and building.json), or the centrepieces")
    return p.parse_args(argv)


def V(x: float, up: float, south: float) -> Vector:
    return Vector((x, -south, up))


def srgb(h: str) -> tuple:
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def linear(h: str) -> tuple:
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb(h))


# ---------------------------------------------------------------- materials
def material(name: str) -> bpy.types.Material:
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_backface_culling = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.85
    if name in ("Palette", "Glow"):
        # Godot reads these colours as sRGB (piece_import.gd), so they are stored as sRGB too.
        col = nt.nodes.new("ShaderNodeVertexColor")
        col.layer_name = "Color"
        nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    elif name == "Accent":
        bsdf.inputs["Base Color"].default_value = (*linear(NAVY), 1.0)
        bsdf.inputs["Roughness"].default_value = 0.8
    elif name == "Gold":
        bsdf.inputs["Base Color"].default_value = (*linear(GOLD), 1.0)
        bsdf.inputs["Metallic"].default_value = 0.6
        bsdf.inputs["Roughness"].default_value = 0.35
    MATS[name] = m
    return m


# ---------------------------------------------------------------- parts
class Model:
    """Collects the parts of one model; `join` makes them one mesh object."""

    def __init__(self) -> None:
        self.parts: list = []
        # Set while building a part that is moved up later (a banner): keep every face.
        self.keep_bottoms = False

    def add(self, bm: bmesh.types.BMesh, colour: str, mat: str = "Palette", smooth: bool = True,
            colour_of=None, keep_bottom: bool = False) -> None:
        """Adds a part. Faces that face straight down at ground level are dropped (no one sees them,
        and they would sit on the ground's or the floor's own faces). `colour_of(face centre, normal)`
        may give a face its own colour."""
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if not keep_bottom and not self.keep_bottoms:
            low = [f for f in bm.faces if f.normal.z < -0.99 and all(v.co.z < 0.002 for v in f.verts)]
            bmesh.ops.delete(bm, geom=low, context="FACES")
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        for f in bm.faces:
            f.smooth = smooth
        if smooth:
            for e in bm.edges:
                angle = e.calc_face_angle(None)
                e.smooth = angle is not None and angle < SHARP_ANGLE
        face_colours = []
        for f in bm.faces:
            c = colour_of(f.calc_center_median(), f.normal) if colour_of else None
            face_colours.append(srgb(c or colour))
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(material(mat))
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        data = []
        for poly in me.polygons:
            data += [*face_colours[poly.index], 1.0] * poly.loop_total
        attr.data.foreach_set("color", data)
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.parts.append(ob)

    def join(self, name: str) -> bpy.types.Object:
        with bpy.context.temp_override(active_object=self.parts[0], selected_editable_objects=self.parts,
                                       selected_objects=self.parts, object=self.parts[0]):
            bpy.ops.object.join()
        ob = self.parts[0]
        ob.name = name
        ob.data.name = name
        self.parts = []
        return ob


def place(bm: bmesh.types.BMesh, m: Matrix) -> bmesh.types.BMesh:
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


FACE_SOUTH = Matrix.Rotation(math.pi / 2, 4, "X")  # local +Z (a lathe's axis) to Godot +z


def lathe(profile: list, seg: int = 32, turn: float = 0.0, sx: float = 1.0) -> bmesh.types.BMesh:
    """A surface of revolution about local +Z: `profile` is (radius, height) from bottom to top; a
    radius of 0 closes that end in a point. `turn` turns the first point round; `sx` stretches x."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r <= 0.0:
            rings.append([bm.verts.new((0.0, 0.0, z))])
            continue
        ring = []
        for i in range(seg):
            a = turn + 2 * math.pi * i / seg
            ring.append(bm.verts.new((math.cos(a) * r * sx, math.sin(a) * r, z)))
        rings.append(ring)
    for lo, hi in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(lo) == 1:
                bm.faces.new((lo[0], hi[i], hi[j]))
            elif len(hi) == 1:
                bm.faces.new((lo[i], lo[j], hi[0]))
            else:
                bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return bm


def cylinder(r: float, y0: float, y1: float, bevel: float = 0.0, r_top: float | None = None) -> list:
    rt = r if r_top is None else r_top
    if bevel <= 0.0:
        return [(0.0, y0), (r, y0), (rt, y1), (0.0, y1)]
    return [(0.0, y0), (r, y0), (rt, y1 - bevel), (rt - bevel * 0.3, y1 - bevel * 0.3), (rt - bevel, y1), (0.0, y1)]


def at_ground(x: float, south: float, up: float = 0.0) -> Matrix:
    return Matrix.Translation(V(x, up, south))


def box(model: Model, c: tuple, size: tuple, colour: str, mat: str = "Palette", bevel: float = 0.02,
        turn: float = 0.0, keep_bottom: bool = False) -> None:
    """A box `size` (x, up, south) round `c` (x, up, south), turned `turn` about up."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[2], size[1], 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    place(bm, Matrix.Translation(V(*c)) @ Matrix.Rotation(turn, 4, "Z"))
    model.add(bm, colour, mat, smooth=True, keep_bottom=keep_bottom)


def prism(model: Model, outline: list, south0: float, south1: float, colour: str, mat: str = "Palette",
          colour_of=None, turn: float = 0.0, x: float = 0.0) -> None:
    """A flat shape `outline` [(x, up), ...] (counter-clockwise seen from the south) pushed from
    south0 to south1; turned `turn` about up and moved `x` across."""
    bm = bmesh.new()
    front = [bm.verts.new(V(px, py, south1)) for px, py in outline]
    back = [bm.verts.new(V(px, py, south0)) for px, py in outline]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((back[i], back[j], front[j], front[i]))
    place(bm, Matrix.Translation((x, 0.0, 0.0)) @ Matrix.Rotation(turn, 4, "Z"))
    model.add(bm, colour, mat, smooth=True, colour_of=colour_of)


def arc(cx: float, cy: float, r: float, a0: float, a1: float, n: int) -> list:
    return [(cx + math.cos(a0 + (a1 - a0) * i / n) * r, cy + math.sin(a0 + (a1 - a0) * i / n) * r) for i in range(n + 1)]


def text(model: Model, words: str, c: tuple, size: float, depth: float, colour: str, mat: str = "Gold") -> None:
    """Letters in Blender's own built-in font, facing south, centred on `c`."""
    cu = bpy.data.curves.new("words", "FONT")
    cu.body = words
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = depth / 2.0
    ob = bpy.data.objects.new("words", cu)
    bpy.context.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
    place(bm, Matrix.Translation(V(*c)) @ FACE_SOUTH)
    model.add(bm, colour, mat, smooth=False)


def horned_t(model: Model, x: float, up: float, south: float, s: float = 1.0, mat: str = "Accent") -> None:
    """Our own horned T badge, the game's mark: a disc with a white T whose arms curl up as horns."""
    bm = lathe(cylinder(0.36 * s, -0.035, 0.035, bevel=0.015), seg=32)
    model.add(place(bm, Matrix.Translation(V(x, up, south)) @ FACE_SOUTH), NAVY, mat)
    f = south + 0.04
    box(model, (x, up - 0.04 * s, f), (0.09 * s, 0.34 * s, 0.03), WHITE, bevel=0.008)
    box(model, (x, up + 0.12 * s, f + 0.003), (0.34 * s, 0.08 * s, 0.03), WHITE, bevel=0.008)
    for side in (-1, 1):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.07 * s, 0.03, 0.17 * s, 1.0)))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
        place(bm, Matrix.Translation(V(x + side * 0.2 * s, up + 0.21 * s, f + 0.006)) @ Matrix.Rotation(side * 0.45, 4, "Y"))
        model.add(bm, WHITE)


def banner(model: Model, colour: str, mat: str, s: float = 1.0) -> None:
    """A banner hanging from a gold bar, the horned T on it; built round (0, 0, 0) facing south."""
    box(model, (0.0, 0.85 * s, 0.0), (0.9 * s, 0.08, 0.1), GOLD, "Gold", bevel=0.02)
    outline = [(-0.36 * s, 0.82 * s), (-0.36 * s, -0.5 * s), (0.0, -0.85 * s), (0.36 * s, -0.5 * s), (0.36 * s, 0.82 * s)]
    prism(model, outline, -0.025, 0.025, colour, mat)
    horned_t(model, 0.0, 0.0, 0.06, 0.75 * s)


def fire_bowl(model: Model, x: float, south: float, up: float = 0.0) -> None:
    """A stone post, a bowl and three flames, soft teardrops (the flames on Glow)."""
    m = at_ground(x, south, up)
    model.add(place(lathe(cylinder(0.1, -0.03, 0.62), seg=16), m), STONE_DARK)
    bowl = [(0.0, 0.58), (0.18, 0.58), (0.3, 0.76), (0.31, 0.79), (0.27, 0.79), (0.0, 0.74)]
    model.add(place(lathe(bowl, seg=24), m), STONE_DARK)
    # A soft flame is a teardrop (round belly, a long tip): a four-point cone with a kink
    # looks like a paper cut-out.
    for dx, dz, tall, c in ((-0.1, 0.02, 0.35, FLAME_DEEP), (0.02, -0.04, 0.6, FLAME), (0.12, 0.04, 0.42, FLAME_TIP)):
        flame = [(0.0, 0.7), (0.09, 0.71), (0.13, 0.72 + tall * 0.12), (0.125, 0.72 + tall * 0.28),
                 (0.095, 0.72 + tall * 0.48), (0.055, 0.72 + tall * 0.7), (0.02, 0.72 + tall * 0.9), (0.0, 0.72 + tall)]
        model.add(place(lathe(flame, seg=10), at_ground(x + dx, south + dz, up)), c, "Glow")


def empty(name: str, x: float, up: float, south: float) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.2
    ob.location = V(x, up, south)
    bpy.context.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- the outside: the arena
def stadium(model: Model) -> None:
    cz = STADIUM_Z
    m = at_ground(0.0, cz)
    # The round wall, open where the porch stands in front of it (the porch closes the gap).
    gap = math.asin(1.2 / WALL_R)
    seg = 48
    a0, a1 = math.pi / 2 + gap, math.pi / 2 - gap + 2 * math.pi
    bm = bmesh.new()
    lo, hi = [], []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        x, s = math.cos(a) * WALL_R, math.sin(a) * WALL_R
        lo.append(bm.verts.new(V(x, 0.0, s)))
        hi.append(bm.verts.new(V(x, WALL_H, s)))
    for i in range(seg):
        bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
    # An open wall: recalc would not know which way it faces, so turn it to face out here.
    f0 = next(iter(bm.faces))
    f0.normal_update()
    centre = f0.calc_center_median()
    if f0.normal.dot(Vector((centre.x, centre.y, 0.0))) < 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    place(bm, m)
    _add_open(model, bm, PALE)
    # The navy roof band, a grey ring and the dome.
    model.add(place(lathe(cylinder(BAND_R, 2.85, 3.2, bevel=0.06), seg=64), m), NAVY, "Accent")
    model.add(place(lathe(cylinder(2.95, 3.19, 3.38, bevel=0.03), seg=64), m), STONE_DARK)
    dome = [(DOME_R * math.cos(e), DOME_BASE + DOME_H * math.sin(e)) for e in [math.pi / 2 * k / 12 for k in range(12)]]
    dome.append((0.0, DOME_BASE + DOME_H))
    model.add(place(lathe(dome, seg=64), m), NAVY, "Accent")
    # Gold ribs from the rim to a gold boss on top.
    for i in range(16):
        rib(model, 2 * math.pi * i / 16 + math.pi / 16, cz)
    boss = [(0.0, DOME_BASE + DOME_H - 0.06), (0.32, DOME_BASE + DOME_H - 0.04), (0.3, DOME_BASE + DOME_H + 0.04),
            (0.18, DOME_BASE + DOME_H + 0.1), (0.0, DOME_BASE + DOME_H + 0.12)]
    model.add(place(lathe(boss, seg=32), m), GOLD, "Gold")
    # Stone pillars round the wall; flags on the ones at the sides and back.
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.26
        x, s = math.cos(a) * BAND_R, math.sin(a) * BAND_R + cz
        model.add(place(lathe(cylinder(0.17, 0.0, 3.3, bevel=0.05), seg=16), at_ground(x, s)), STONE)
        if math.sin(a) < 0.53:
            model.add(place(lathe(cylinder(0.03, 3.2, 4.65, bevel=0.01), seg=8), at_ground(x, s)), POLE)
            # Each flag flies away from the middle, so the arena stays the same width both sides of its door.
            fly = 0.62 if x > 0.0 else -0.62
            flag = [(0.0, 4.62), (0.0, 4.2), (fly, 4.42)]
            prism(model, flag, s - 0.015, s + 0.015, RED if i % 2 else GOLD, x=x)


def _add_open(model: Model, bm: bmesh.types.BMesh, colour: str) -> None:
    """Adds an open surface whose faces already face the right way (no recalc)."""
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        angle = e.calc_face_angle(None)
        e.smooth = angle is not None and angle < SHARP_ANGLE
    me = bpy.data.meshes.new("part")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material("Palette"))
    attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    attr.data.foreach_set("color", [*srgb(colour), 1.0] * len(me.loops))
    ob = bpy.data.objects.new("part", me)
    bpy.context.collection.objects.link(ob)
    model.parts.append(ob)


def rib(model: Model, az: float, cz: float) -> None:
    """A gold rib along the dome from its rim to the boss: a tube half sunk in the dome."""
    bm = bmesh.new()
    sides, steps, tube = 6, 14, 0.06
    e0, e1 = 0.04, math.pi / 2 - 0.1
    rings = []
    for k in range(steps + 1):
        e = e0 + (e1 - e0) * k / steps
        p = Vector((math.cos(e) * DOME_R * math.cos(az), math.cos(e) * DOME_R * math.sin(az), DOME_BASE + DOME_H * math.sin(e)))
        out = Vector((math.cos(e) * math.cos(az) / DOME_R, math.cos(e) * math.sin(az) / DOME_R, math.sin(e) / DOME_H)).normalized()
        side = Vector((-math.sin(az), math.cos(az), 0.0))
        ring = []
        for j in range(sides):
            t = 2 * math.pi * j / sides
            ring.append(bm.verts.new(p + (out * math.cos(t) + side * math.sin(t)) * tube))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(sides):
            k = (j + 1) % sides
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    # The tube was made in the dome's own frame (x, y across, z up, about the stadium's middle).
    place(bm, Matrix.Translation(V(0.0, 0.0, cz)) @ Matrix.Diagonal((1.0, -1.0, 1.0, 1.0)))
    model.add(bm, GOLD, "Gold")


def porch(model: Model) -> None:
    pf = PORCH_FRONT
    # A stone apron the porch and the fire bowls stand on.
    box(model, (0.0, SLAB_TOP / 2 - 0.01, (pf - 0.6 + APRON_FRONT) / 2), (5.7, SLAB_TOP + 0.02, APRON_FRONT - pf + 0.6), STONE, bevel=0.02)
    # The facade: a frame with an arched opening, a little proud of the body behind it.
    arch = arc(0.0, ARCH_Y, DOOR_HALF, 0.0, math.pi, 16)
    outline = [(-PORCH_HALF - 0.03, 0.0), (-DOOR_HALF, 0.0), (-DOOR_HALF, ARCH_Y)]
    outline += [p for p in reversed(arch)][1:-1]
    outline += [(DOOR_HALF, ARCH_Y), (DOOR_HALF, 0.0), (PORCH_HALF + 0.03, 0.0), (PORCH_HALF + 0.03, 3.03), (-PORCH_HALF - 0.03, 3.03)]
    # reversed(arch) runs from the left (pi) to the right (0) over the top: the outline goes round
    # clockwise seen from the south; prism() takes either way (recalc turns the faces out).
    prism(model, outline, pf - FRAME_DEPTH, pf, PALE)
    # The body behind it, cut by the dark hall the door opens into.
    body = [(-PORCH_HALF, 0.0), (-HALL_HALF, 0.0), (-HALL_HALF, HALL_TOP), (HALL_HALF, HALL_TOP), (HALL_HALF, 0.0),
            (PORCH_HALF, 0.0), (PORCH_HALF, 2.97), (-PORCH_HALF, 2.97)]

    def hall_dark(c: Vector, n: Vector) -> str | None:
        x, up = c.x, c.z
        inside = abs(x) < HALL_HALF + 0.001 and up < HALL_TOP + 0.001
        return HALL if inside and abs(n.y) < 0.5 else None

    prism(model, body, HALL_BACK - 0.03, pf - 0.2, PALE, colour_of=hall_dark)
    # The hall's back and floor (its sides and ceiling are the body's cut faces).
    bm = bmesh.new()
    a = [bm.verts.new(V(x, y, HALL_BACK)) for x, y in ((-HALL_HALF, 0.0), (HALL_HALF, 0.0), (HALL_HALF, HALL_TOP), (-HALL_HALF, HALL_TOP))]
    bm.faces.new(a)
    next(iter(bm.faces)).normal_update()
    if next(iter(bm.faces)).normal.y > 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    _add_open(model, bm, HALL)
    bm = bmesh.new()
    y = SLAB_TOP + 0.006
    a = [bm.verts.new(V(x, y, s)) for x, s in ((-HALL_HALF, HALL_BACK), (-HALL_HALF, pf - 0.2), (HALL_HALF, pf - 0.2), (HALL_HALF, HALL_BACK))]
    bm.faces.new(a)
    next(iter(bm.faces)).normal_update()
    if next(iter(bm.faces)).normal.z < 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    _add_open(model, bm, HALL)
    # A gold arch round the opening.
    outer = arc(0.0, ARCH_Y, DOOR_HALF + 0.13, math.pi, 0.0, 16)
    inner = arc(0.0, ARCH_Y, DOOR_HALF - 0.01, 0.0, math.pi, 16)
    trim = [(-DOOR_HALF - 0.13, SLAB_TOP)] + outer + [(DOOR_HALF + 0.13, SLAB_TOP), (DOOR_HALF - 0.01, SLAB_TOP)] + inner + [(-DOOR_HALF + 0.01, SLAB_TOP)]
    prism(model, trim, pf - 0.01, pf + 0.035, GOLD, "Gold")
    # The sign, the badge over it and the two banners.
    box(model, (0.0, 2.62, pf + 0.01), (2.24, 0.6, 0.06), GOLD, "Gold", bevel=0.02)
    box(model, (0.0, 2.62, pf + 0.04), (2.08, 0.46, 0.04), NAVY, "Accent", bevel=0.01)
    text(model, "GYM", (0.0, 2.6, pf + 0.07), 0.42, 0.03, GOLD)
    horned_t(model, 0.0, 3.5, pf - 0.12, 1.4)
    for x in (-1.95, 1.95):
        # Hung on the round wall, facing out from the stadium's middle.
        turn = math.atan2(x, math.sqrt(WALL_R ** 2 - x ** 2))
        wall_s = STADIUM_Z + math.sqrt(WALL_R ** 2 - x ** 2)
        start = len(model.parts)
        model.keep_bottoms = True
        banner(model, NAVY, "Accent")
        model.keep_bottoms = False
        m = Matrix.Translation(V(x, 1.8, wall_s + 0.03)) @ Matrix.Rotation(turn, 4, "Z")
        for ob in model.parts[start:]:
            ob.data.transform(m)
    for x in (-2.5, 2.5):
        fire_bowl(model, x, APRON_FRONT - 0.36, SLAB_TOP - 0.02)


def door(model: Model) -> bpy.types.Object:
    """The door leaf, its own object with its origin on the hinge."""
    back = PORCH_FRONT - FRAME_DEPTH
    arch = arc(0.0, ARCH_Y, LEAF_HALF, 0.0, math.pi, 16)
    outline = [(-LEAF_HALF, SLAB_TOP + 0.015), (LEAF_HALF, SLAB_TOP + 0.015)] + arch[:-1] + [(-LEAF_HALF, ARCH_Y)]
    prism(model, outline, back - LEAF_THICK / 2, back + LEAF_THICK / 2, NAVY, "Accent")
    for i in (-1, 1):
        box(model, (i * LEAF_HALF / 3.0, 0.95, back + LEAF_THICK / 2 + 0.005), (0.035, 1.5, 0.02), "1c2344", bevel=0.005)
    knob = lathe([(0.0, 0.0), (0.05, 0.005), (0.055, 0.03), (0.03, 0.06), (0.0, 0.065)], seg=16)
    model.add(place(knob, Matrix.Translation(V(LEAF_HALF * 0.65, 1.05, back + LEAF_THICK / 2 - 0.005)) @ FACE_SOUTH), GOLD, "Gold")
    ob = model.join("Door")
    hinge = V(-LEAF_HALF, 0.0, back)
    ob.data.transform(Matrix.Translation(-hinge))
    ob.location = hinge
    return ob


def build_outside(out: str, blend_dir: str) -> dict:
    clear()
    model = Model()
    stadium(model)
    porch(model)
    body = model.join("Gym")
    leaf = door(model)
    # Centre the footprint on the origin.
    bpy.context.view_layer.update()
    lo, hi = bounds([body, leaf])
    shift = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, 0.0))
    body.data.transform(Matrix.Translation(shift))
    leaf.location += shift
    bpy.context.view_layer.update()
    lo, hi = bounds([body, leaf])
    if hi.x - lo.x > LIMIT_OUTSIDE[0] or hi.y - lo.y > LIMIT_OUTSIDE[1]:
        raise SystemExit("the arena is %.2f by %.2f m, over its %.1f by %.1f m footprint" % (hi.x - lo.x, hi.y - lo.y, *LIMIT_OUTSIDE))
    finish(body)
    finish(leaf)
    export([body, leaf], os.path.join(out, "outside.glb"), os.path.join(blend_dir, "outside.blend"))
    report("outside", [body, leaf])
    return {"footprint": [round(hi.x - lo.x, 3), round(hi.z - lo.z, 3), round(hi.y - lo.y, 3)],
            "door": [round(shift.x, 3) + 0.0, round(PORCH_FRONT - shift.y, 3)]}


# ---------------------------------------------------------------- the inside: the leader's hall
# Painted like the home and the Medical Center: scripts/story/blender/room_kit.py
# builds the parts and room_paint.py bakes their paint (wood grain, fabric weave, plaster, soft shade
# where things meet) into three colour textures. The meshes: Room (floor, walls, the carpet's bands);
# Hall (the fences, posts, pillars, dais, throne, benches, the badge case and the sign), with
# what shares its texture and is drawn on its own: Gate1Left.. (one leaf's mesh, used four times),
# Flame1Left.. (one bowl's fire, used at every bowl, on "Glow"), Done1..2 (the gold tick a won mat
# wears), Cape (the leader's, where they stand) and the five Emblem meshes (one shown);
# Trim (every part in navy, on "Accent", as the gates' panels) and Cloth (the mats, the carpet's middle
# the columns' banners and the walls' band, on "Type"): their texture holds only the paint's light and shade, white, and
# each material's base colour tints it, so each colour is one change. Wall-hung things stand at most
# 0.15 m off their wall, and everything else over 0.3 m high stands inside a block
# (tests/story/test_building_gym.gd).
W, D, H = ROOM_W, ROOM_D, ROOM_H
BACK = -D / 2                   # the back wall's face
# The way to the leader: straight up the middle (x 0), CARPET_W wide, from the door to the dais, with
# nothing on it but the two gates (GATE_HALF either side of the middle between their posts). Fence n
# crosses the hall at GATES[n]; before it lies a flat mat with its number, MAT_R to its corners,
# where the gym's member n stands at MEMBERS[n], and to where they step aside at ASIDE[n].
CARPET_W = 1.5
GATES = (1.6, -1.75)
GATE_HALF = 1.15
POST_X = 1.44
# The leaves hang on the backs of their posts, HINGE_X either side of the middle and HINGE_BACK behind
# the fence, and fold flat behind it when open (OPEN_TURN degrees, the right ones mirrored).
HINGE_X, HINGE_BACK = 1.43, 0.34
OPEN_TURN = 177.0
# A member stands far enough before their gate that its padlock shows over their head from the door.
MEMBER_MATS = (3.3, -0.05)
MAT_R = 1.4
MEMBERS = (2.6, -0.75)
ASIDE = ((-2.9, 2.85), (2.9, -0.3))  # by their bench, out of the way
LEADER_MAT, LEADER_MAT_R = -3.3, 1.3
MAT_TOP = 0.022
TICK_R = 0.56
PILLARS = [(x, s) for x in (-4.05, 4.05) for s in (GATES[0], GATES[1], -5.35)]
PILLAR_SIDES = 22
BENCHES = [(-3.95, 3.2), (3.95, 3.2), (-3.95, -0.05), (3.95, -0.05)]
# The plinths for each gym's centrepiece (gym_props.py; GymLife stands it there), CORNER_R round with
# room to walk by: by the door, and either side of the leader.
CORNERS, CORNER_R = [(-3.7, 5.0), (3.7, 5.0), (-3.65, -4.0), (3.65, -4.0)], 0.5
DAIS = (0.0, BACK + 0.55, 3.4, 0.9)
# The two steps up to it: [half as wide, how far they come out, how high].
STEPS = ((1.4, 0.4, 0.2), (1.2, 0.2, 0.4))
STEP_CARPET = CARPET_W
# The leader's two fire bowls, either side of the dais; the others stand on the gates' posts.
BOWLS = [(-2.3, BACK + 0.62), (2.3, BACK + 0.62)]
DAIS_TOP = 0.6
NPC = (0.0, BACK + 0.82)
COUNTER = (0.0, BACK + 1.8)
BADGE_BOARD = (2.9, 2.0)

# The inside's colours (room_kit.C: the hex's own numbers).
I_NAVY = C(NAVY)                # parts in the type colour go on the Trim mesh (see trim_colour)
I_GOLD = C("c4922e")          # deeper than the outside's gold: unlit by metal, it reads pale
I_WALL = C("e6d6b4")
I_FLOOR = (C("a8743f"), C("9a6838"), C("b5804a"))
I_RED = C("96232f")          # the columns, the banner and the throne's cloth: tinted by the gym's third colour
I_RED_SOFT = C("a82a36")
I_WOOD = C("8a5a36")
I_WOOD_DARK = C("5e3a22")
I_TYPE = C("5f8a3e")          # on the Cloth mesh: tinted by the type's colour (nature's green as made)
I_TYPE_DARK = (0.68, 0.68, 0.68)  # a deeper shade of it
I_LINE = C("efe6cc")
I_STONE = C("b9b2a6")
I_STONE_DARK = C("7d776e")
I_COAL_DARK = C("4a3a36")       # the coals of a bowl whose fire is not lit yet
# Deeper than the outside's flames: painted and lit by the glow, the outside's read pale cream.
I_FLAMES = (C("d62400"), C("ff5a00"), C("ff9a08"))
I_WHITE = C(WHITE)
I_SOCKET = C(SOCKET)
INSIDE_PAINT = {I_WALL: "plaster", I_GOLD: "metal", I_WOOD: "wood", I_WOOD_DARK: "wood", I_RED_SOFT: "fabric", I_TYPE: "fabric",
                I_TYPE_DARK: "fabric",
                **{c: "floor" for c in I_FLOOR}}
# The Trim and Cloth meshes' parts are white under the paint; their materials' colour tints them.
TRIM_WHITE = (1.0, 1.0, 1.0)
PARTS_COLOURS = {"navy": I_NAVY, "gold": I_GOLD, "wood": I_WOOD, "wood_dark": I_WOOD_DARK, "stone": I_STONE,
                 "stone_dark": I_STONE_DARK, "coal": I_COAL_DARK, "flames": I_FLAMES, "red_soft": I_RED_SOFT,
                 "type": I_TYPE, "seat": C("d9c59a"), "line": I_LINE, "white": I_WHITE}
# The types' marks, in the order of their meshes (GymLife.LOOKS).
EMBLEMS = ("nature", "water", "fire", "storm", "cosmic")
MARK_COLOURS = {"water": C("9fdcf2"), "fire": C("e8842a")}


class Kits:
    """The painted meshes' kits. `navy` parts go on Trim, type-coloured cloth on Cloth, the red
    columns and cloths on Columns, the marks in `emblem` (one kit a type), the rest where they are
    asked."""

    def __init__(self) -> None:
        self.room = Kit(painted=True, paint_of=INSIDE_PAINT)
        self.hall = Kit(painted=True, paint_of=INSIDE_PAINT)
        self.trim = Kit(painted=True, paint_of=INSIDE_PAINT)
        self.cloth = Kit(painted=True, paint_of=INSIDE_PAINT)
        self.columns = Kit(painted=True, paint_of=INSIDE_PAINT)
        self.emblem = {kind: Kit(painted=True, paint_of=INSIDE_PAINT) for kind in EMBLEMS}

    def mark(self, m: Matrix, s: float, high: float) -> None:
        """The gym's type mark (gold, but a drop is ice blue and a flame orange), `s` tall, painted flat
        `high` in front of the origin and facing south, placed by `m`: each type's own on its Emblem mesh."""
        def paint(outline: list, over: float, colour: tuple) -> None:
            # One layer: these lie millimetres over what they are on, so no edge of them shows.
            bm = bmesh.new()
            corners = [bm.verts.new((x, -high - over, up)) for x, up in outline]
            for tri in tessellate_polygon([[Vector((x, up, 0.0)) for x, up in outline]]):
                a, b, c = (corners[i] for i in tri)
                # Towards the south, whichever way round the cut left it.
                south = (b.co - a.co).cross(c.co - a.co).y < 0.0
                bm.faces.new((a, b, c) if south else (a, c, b))
            kit.add(bm, colour, m=m, paint="plain", grain=m.to_3x3() @ Vector((1.0, 0.0, 0.0)), recalc=False)

        for kind, kit in self.emblem.items():
            paint(gym_crown.fire_outline(s) if kind == "fire" else gym_parts.emblem_outline(kind, s, 9 if s > 0.53 else 6), 0.0,
                  MARK_COLOURS.get(kind, I_GOLD))
            # What tells a leaf from a lump and a drop from a pick: its stem and veins; its gleam; a fire's heart.
            if kind == "nature":
                paint([(-0.035 * s, -0.68 * s), (0.035 * s, -0.68 * s), (0.03 * s, -0.42 * s), (-0.03 * s, -0.42 * s)], -0.0005, I_GOLD)
                paint([(-0.03 * s, -0.42 * s), (0.03 * s, -0.42 * s), (0.0, 0.36 * s)], 0.0025, I_NAVY)
                for side in (-1, 1):
                    paint([(0.0, -0.16 * s), (side * 0.23 * s, 0.08 * s), (0.0, -0.08 * s)], 0.002, I_NAVY)
            elif kind == "fire":
                paint(gym_crown.fire_heart(s), 0.0025, I_LINE)
            elif kind == "water":
                paint([(-0.23 * s, -0.12 * s), (-0.17 * s, -0.27 * s), (-0.08 * s, -0.33 * s), (-0.12 * s, -0.2 * s), (-0.12 * s, -0.05 * s),
                       (-0.17 * s, 0.03 * s)], 0.0025, I_LINE)


def band(r0: float, r1: float, y0: float, y1: float) -> list:
    """A lathe profile for a flat ring from r0 to r1, y0 to y1 high, closed all round."""
    return [(r0, y0), (r1, y0), (r1, y1), (r0, y1), (r0, y0)]


def flat(x: float, up: float, south: float, turn: float = 0.0) -> Matrix:
    """Places a flat mark lying face up at (x, up, south), its tip turned `turn` from north."""
    return Matrix.Translation(AT(x, up, south)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(-math.pi / 2, 4, "X")


def leaf_outline(s: float, n: int = 12) -> list:
    """Our leaf mark: a pointed oval along +up, `s` long, a little wider below its middle."""
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        w = 0.34 * s * math.sin(math.pi * t) ** 0.8 * (1.0 + 0.25 * (0.5 - t))
        right.append((w, -s / 2 + s * t))
        left.append((-w, -s / 2 + s * t))
    return right[:-1] + list(reversed(left))[:-1]


SIZE = (ROOM_W, ROOM_D)
WAINSCOT = 0.96
# High windows in the side walls, between the pillars, over the band in the gym's colour.
WINDOWS = (3.45, -0.08, -3.55)


def room(k: Kits) -> list:
    """The floor, the walls (blocks of pale stone over a panelled wainscot in the gym's navy with gold
    rails), a navy crown moulding over a gold line, posts where the hall opens, high windows, the low front
    kerbs and the carpet. Returns the daylight."""
    room_parts.planks(k.room, SIZE, I_FLOOR, 7)
    # The walls' backs, for the sun's shadow (their faces lie just behind the stone ones).
    k.room.box((0, H / 2, BACK - 0.16), (W + 0.59, H, 0.3), I_WOOD_DARK, 0.0, segments=1)
    for s in (-1, 1):
        k.room.box((s * (W / 2 + 0.16), H / 2, -0.025), (0.3, H - 0.01, D + 0.25), I_WOOD_DARK, 0.0, segments=1)
        x, wide = s * (DOOR_GAP_HALF + (W / 2 - DOOR_GAP_HALF) / 2), W / 2 - DOOR_GAP_HALF
        k.trim.box((x, 0.13, D / 2 + 0.1), (wide - 0.02, 0.26, 0.2), I_NAVY, 0.02, segments=2)
        k.room.box((x, 0.28, D / 2 + 0.1), (wide, 0.045, 0.24), I_GOLD, 0.018, segments=2)
    room_parts.wall_faces(k.room, SIZE, WAINSCOT, H, 0.0, I_WALL, "block")
    room_parts.wall_faces(k.trim, SIZE, 0.0, WAINSCOT, 0.02, I_NAVY, "wood")
    room_parts.panels(k.trim, SIZE, 0.29, 0.84, 0.02, (9, 12), I_NAVY, 0.1)
    room_parts.skirting(k.trim, SIZE, I_NAVY, 0.2, 0.06)
    room_parts.rail(k.room, SIZE, WAINSCOT, I_GOLD, 0.06, 0.07, paint="metal")
    room_parts.cornice(k.trim, SIZE, H, I_NAVY, None, 0.12, deep=0.13)
    room_parts.moulding(k.room, [(0.0, H - 0.285), (0.035, H - 0.28), (0.04, H - 0.26), (0.035, H - 0.24), (0.0, H - 0.236)], SIZE, I_GOLD, "metal", 0.06)
    room_parts.corner_posts(k.room, SIZE, H, I_STONE, I_GOLD, "plain")
    carpet(k)
    return [room_parts.window(k.room, wall, s, SIZE, 1.35, 2.09, 2.59, I_WOOD, None, panes=(3, 1), seed=i + (3 if wall == "left" else 7), sill_out=0.11)
            for wall in ("left", "right") for i, s in enumerate(WINDOWS)]


def carpet(k: Kits) -> None:
    """The way to the leader: one straight navy carpet from the door to the dais, its middle in the
    type's colour between two gold bands, the type's mark woven in at the door."""
    s0, s1 = DAIS[1] + DAIS[3] / 2 + STEPS[0][1] - 0.05, D / 2 - 0.06
    mid, ln = (s0 + s1) / 2, s1 - s0
    k.trim.box((0.0, 0.006, mid), (CARPET_W, 0.012, ln), I_NAVY, 0.004, segments=1, paint="fabric")
    k.cloth.box((0.0, 0.009, mid), (CARPET_W - 0.5, 0.014, ln - 0.1), I_TYPE_DARK, 0.004, segments=1, paint="fabric")
    for side in (-1, 1):
        k.room.box((side * (CARPET_W / 2 - 0.16), 0.010, mid), (0.06, 0.013, ln - 0.06), I_GOLD, 0.003, segments=1, paint="fabric")
    k.trim.lathe([(0.0, 0.01), (0.4, 0.01), (0.4, 0.02), (0.0, 0.02)], I_NAVY, seg=40, paint="fabric",
                 m=Matrix.Translation(AT(0.0, 0.0, D / 2 - 0.6)))
    k.mark(flat(0.0, 0.0195, D / 2 - 0.6), 0.54, 0.006)


def mat(k: Kits, s: float, r: float, number: str = "") -> None:
    """A battle mat lying on the carpet: a flat octagon in the type's colour with a navy rim, a painted
    line inside its edge and, in a round field in its middle, its `number`, or the type's mark."""
    turn = Matrix.Translation(AT(0.0, 0.0, s)) @ Matrix.Rotation(math.pi / 8, 4, "Z")
    # Navy, as the carpet's edges: on the honey floor a gold one would hide a yellow gym's mat.
    k.trim.lathe([(0.0, 0.002), (r, 0.002), (r, MAT_TOP - 0.008), (r - 0.012, MAT_TOP - 0.003), (0.0, MAT_TOP - 0.003)],
                 I_NAVY, seg=8, paint="fabric", m=turn)
    if not number:  # The leader's: a second line, of gold.
        k.hall.lathe(band(r - 0.15, r - 0.09, MAT_TOP - 0.002, MAT_TOP + 0.004), I_GOLD, seg=8, paint="fabric", m=turn)
    k.cloth.lathe([(0.0, 0.004), (r - 0.07, 0.004), (r - 0.07, MAT_TOP - 0.004), (r - 0.08, MAT_TOP), (0.0, MAT_TOP)],
                  I_TYPE, seg=8, m=turn)
    low, high = MAT_TOP - 0.002, MAT_TOP + 0.004
    k.hall.lathe(band(r - 0.24, r - 0.19, low, high), I_LINE, seg=8, paint="plain", m=turn)
    here = Matrix.Translation(AT(0.0, 0.0, s))
    field = 0.52
    if not number:
        k.trim.lathe([(0.0, low), (field + 0.03, low), (field + 0.03, high), (0.0, high)], I_NAVY, seg=40, paint="fabric", m=here)
        k.hall.lathe(band(field, field + 0.06, low, high + 0.003), I_GOLD, seg=40, paint="fabric", m=here)
        k.mark(flat(0.0, high, s), 0.74, 0.005)
    else:
        k.cloth.lathe([(0.0, low), (field, low), (field, high - 0.002), (0.0, high - 0.002)], I_TYPE_DARK, seg=36, m=here)
        k.hall.lathe(band(field - 0.03, field + 0.03, low, high), I_LINE, seg=36, paint="plain", m=here)
        if number == "1":  # The font's is a bare bar: ours has a flag and a foot.
            k.hall.prism(gym_parts.ONE, 0.008, I_LINE, flat(0.0, MAT_TOP + 0.001, s), paint="plain", clip=True)
        else:
            flat_text(k.hall, number, 0.0, MAT_TOP + 0.001, s, 0.86, I_LINE)


def flat_text(kit: Kit, words: str, x: float, up: float, s: float, size: float, colour: tuple) -> None:
    """Letters lying face up on the floor, read from the south."""
    lone = Kit(painted=True)
    lone.text(words, (0.0, 0.0, 0.0), size, colour, 2.0, thick=0.01)
    bm = bmesh.new()
    corners = [bm.verts.new(v) for v in lone.verts]
    for f in lone.faces:
        bm.faces.new([corners[i] for i in f])
    # Standing, facing south; tipped back to lie face up with their tops to the north.
    mid = (min(v.co.z for v in bm.verts) + max(v.co.z for v in bm.verts)) / 2
    m = Matrix.Translation(AT(x, up, s)) @ Matrix.Rotation(-math.pi / 2, 4, "X") @ Matrix.Translation((0.0, 0.0, -mid))
    kit.add(bm, colour, m=m, paint="plain")


def gates(k: Kits) -> list:
    """The two fences with their posts, and the empties the game hangs things on: Member1..2 (where
    each gym member stands) and Aside1..2 (where they step to when beaten)."""
    empties = []
    for i, s in enumerate(GATES):
        for side in (-1, 1):
            gym_parts.gate_post(k, PARTS_COLOURS, side * POST_X, s)
            ends = sorted((side * (POST_X + 0.18), side * (W / 2 - 0.62)))
            gym_parts.fence(k, PARTS_COLOURS, ends[0], ends[1], s)
        empties.append(empty("Member%d" % (i + 1), 0.0, MAT_TOP, MEMBERS[i]))
        empties.append(empty("Aside%d" % (i + 1), ASIDE[i][0], 0.0, ASIDE[i][1]))
    return empties


def pillar(k: Kits, x: float, s: float) -> None:
    """A red column (each gym's third colour), a little swollen at its middle, on a gold base and stone plinth, with two navy bands, under
    a gold capital with a dome in the type's colour."""
    m = Matrix.Translation(AT(x, 0.0, s))
    k.hall.lathe([(0.0, 0.0), (0.33, 0.0), (0.33, 0.1), (0.3, 0.125), (0.0, 0.125)], I_STONE, seg=PILLAR_SIDES, m=m)
    k.hall.lathe([(0.0, 0.12), (0.3, 0.12), (0.295, 0.17), (0.24, 0.25), (0.0, 0.25)], I_GOLD, seg=PILLAR_SIDES, m=m)
    k.columns.lathe([(0.0, 0.24), (0.215, 0.24), (0.225, 1.2), (0.2, 2.66), (0.0, 2.66)], I_RED, seg=PILLAR_SIDES, m=m)
    for y in (0.5, 2.4):
        k.trim.lathe([(0.0, y), (0.23, y), (0.24, y + 0.03), (0.226, y + 0.06), (0.0, y + 0.06)], I_NAVY, seg=PILLAR_SIDES, m=m)
    gym_crown.column_cap(k, PARTS_COLOURS, x, s)


def pillar_banner(k: Kits, x: float, s: float) -> None:
    """The gym's own cloth down a pillar's front, in soft folds, with its mark on a disc: facing the
    way one looks in, so it reads (on the side walls it would show at a slant)."""
    m = Matrix.Translation(AT(x, 0.0, s + 0.25))
    half, top, low = 0.315, 2.34, 1.1
    columns = 10
    bm = bmesh.new()
    rows = []
    for i in range(columns + 1):
        t = i / columns
        deep = -0.03 - 0.022 * math.cos(3 * 2 * math.pi * t)
        foot = low + 0.13 * abs(2 * t - 1) ** 0.8 if i not in (0, columns) else low + 0.13
        rows.append([bm.verts.new((half * (2 * t - 1) * 0.96, deep * 0.4, top)), bm.verts.new((half * (2 * t - 1), deep, foot))])
    for left, right in zip(rows, rows[1:]):
        bm.faces.new((left[1], right[1], right[0], left[0]))
    k.cloth.add(bm, I_TYPE, m=m, paint="fabric", recalc=False)
    rod = [m @ Vector((side * (half + 0.035), -0.02, top)) for side in (-1, 1)]
    k.room.tube(rod, 0.026, I_GOLD, sides=6)
    k.trim.lathe([(0.0, 0.0), (0.25, 0.0), (0.245, 0.014), (0.0, 0.014)], I_NAVY, seg=32, paint="fabric",
                 m=m @ Matrix.Translation((0.0, -0.05, 1.8)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    k.mark(m @ Matrix.Translation((0.0, -0.063, 1.8)), 0.39, 0.01)


def fire_bowl_inside(k: Kits, x: float, s: float) -> None:
    """A stone post on a round foot, a bowl with a gold rim and coals (its fire is a Flames copy)."""
    m = Matrix.Translation(AT(x, 0.0, s))
    k.hall.lathe([(0.0, 0.0), (0.22, 0.0), (0.22, 0.04), (0.15, 0.08), (0.1, 0.1), (0.085, 0.5), (0.12, 0.56), (0.0, 0.56)],
                 I_STONE_DARK, seg=12, m=m)
    k.hall.lathe([(0.0, 0.55), (0.16, 0.56), (0.27, 0.7), (0.29, 0.76), (0.24, 0.76), (0.0, 0.7)], I_STONE, seg=16, m=m)
    k.hall.lathe([(0.25, 0.745), (0.3, 0.75), (0.305, 0.78), (0.27, 0.79), (0.245, 0.77)], I_GOLD, seg=16, m=m)
    k.hall.lathe([(0.0, 0.7), (0.25, 0.72), (0.2, 0.76), (0.0, 0.775)], I_COAL_DARK, seg=16, m=m)


def horned_t_inside(k: Kits, x: float, up: float, south: float, s: float) -> None:
    """The game's mark (as the outside's horned_t): a type-coloured disc with a white T whose arms
    curl up as horns, facing south, its back at `south`."""
    k.trim.cyl((x, up, south + 0.035), 0.36 * s, 0.07, I_NAVY, seg=40, bevel=0.012,
               m=Matrix.Rotation(math.pi / 2, 4, "X"))
    f = south + 0.08
    k.hall.box((x, up - 0.04 * s, f), (0.09 * s, 0.34 * s, 0.03), I_WHITE, 0.01, segments=2)
    k.hall.box((x, up + 0.12 * s, f + 0.003), (0.34 * s, 0.08 * s, 0.03), I_WHITE, 0.01, segments=2)
    for side in (-1, 1):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.07 * s, 0.03, 0.17 * s, 1.0)))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=2, affect="EDGES", clamp_overlap=True)
        k.hall.add(bm, I_WHITE, m=Matrix.Translation(AT(x + side * 0.2 * s, up + 0.21 * s, f + 0.006)) @ Matrix.Rotation(side * 0.45, 4, "Y"),
                   paint="plain")


def dais(k: Kits) -> None:
    """The leader's dais: a wooden platform on a dark plinth, two rounded steps up to it, gold along
    their edges, the carpet running on up over them; the throne on it (behind where the leader
    stands)."""
    cx, cs, w, d = DAIS
    k.hall.box((cx, 0.05, cs), (w, 0.1, d), I_WOOD_DARK, 0.02, segments=2)
    k.hall.box((cx, DAIS_TOP / 2 + 0.03, cs - 0.01), (w - 0.04, DAIS_TOP - 0.08, d - 0.04), I_WOOD, 0.03, segments=2)
    k.hall.box((cx, DAIS_TOP - 0.02, cs), (w, 0.04, d), I_WOOD, 0.015, segments=2)
    front = cs + d / 2
    k.hall.box((cx, DAIS_TOP - 0.03, front - 0.02), (w - 0.01, 0.05, 0.05), I_GOLD, 0.015, segments=2)
    for half, out, high in STEPS:
        step(k, half, front - 0.06, front + out, high)
    # The carpet: a strip over each tread and down each rise, a gold band along both its edges.
    edges = [(front, DAIS_TOP)] + [(front + out, high) for _half, out, high in reversed(STEPS)]
    back = cs - d / 2 + 0.03
    for i, (s, top) in enumerate(edges):
        foot = edges[i + 1][1] if i + 1 < len(edges) else 0.0
        for kit, x, w_, lift, colour in ((k.trim, 0.0, STEP_CARPET, 0.026, I_NAVY), (k.cloth, 0.0, STEP_CARPET - 0.5, 0.029, I_TYPE_DARK),
                                         (k.room, 0.16 - STEP_CARPET / 2, 0.06, 0.031, I_GOLD), (k.room, STEP_CARPET / 2 - 0.16, 0.06, 0.031, I_GOLD)):
            kit.box((x, top + lift / 2, (back + s + lift) / 2), (w_, lift, s + lift - back), colour, 0.0, segments=1, paint="fabric")
            kit.box((x, (top + foot) / 2 + 0.006, s + lift / 2), (w_, top - foot - 0.012, lift), colour, 0.0, segments=1, paint="fabric")
        back = s - 0.02
    for x in (-1.21, 1.21):
        # Either side of the throne, on a cloth of the gym's colour: a winner's cup.
        k.hall.box((x, DAIS_TOP + 0.004, cs + 0.02), (0.8, 0.016, 0.62), I_GOLD, 0.0, segments=1)
        k.cloth.box((x, DAIS_TOP + 0.012, cs + 0.02), (0.7, 0.016, 0.52), I_TYPE, 0.0, segments=1, paint="fabric")
        m = Matrix.Translation(AT(x, DAIS_TOP, cs))
        k.trim.lathe([(0.0, 0.0), (0.17, 0.0), (0.16, 0.13), (0.0, 0.13)], I_NAVY, seg=14, m=m)
        k.hall.lathe([(0.0, 0.12), (0.12, 0.12), (0.05, 0.19), (0.045, 0.26), (0.13, 0.33), (0.19, 0.45), (0.205, 0.6), (0.18, 0.6), (0.14, 0.46),
                      (0.0, 0.4)], I_GOLD, seg=16, m=m)
        for side in (-1, 1):
            k.hall.tube([AT(x + side * r, DAIS_TOP + up, cs) for r, up in ((0.18, 0.55), (0.28, 0.54), (0.27, 0.42), (0.15, 0.37))], 0.02, I_GOLD, sides=5)
    throne(k)


def step(k: Kits, half: float, back: float, front: float, high: float) -> None:
    """A step up to the dais, its front corners rounded, a gold bar along its edge."""
    r = min(0.3, front - back)
    curve = [(half - r + r * math.sin(a), front - r + r * math.cos(a)) for a in [math.pi / 2 * i / 5 for i in range(6)]]
    way = [(half, back)] + curve[::-1] + [(-x, s) for x, s in curve] + [(-half, back)]
    # Lying down: the outline's "up" is north.
    outline = [(x, -s) for x, s in way]
    k.hall.prism(outline[::-1], high, I_WOOD, flat(0.0, 0.0, 0.0), clip=True)
    k.hall.tube([AT(x, high - 0.012, s) for x, s in way], 0.02, I_GOLD, sides=5)


def throne(k: Kits) -> None:
    """The throne behind the leader: an arched back in red cloth framed in gold, a deep seat
    cushion, rounded gold arms and the game's mark over it."""
    back_s, y0, half, top = BACK + 0.2, DAIS_TOP, 0.56, 1.85
    # Its parts stand sunk into the dais's top, each to its own depth (no two bottoms share a plane).
    outline = [(-half, y0 - 0.03), (half, y0 - 0.03), (half, top)] + [(math.cos(a) * half, top + math.sin(a) * half * 0.8)
                                                       for a in [math.pi * i / 16 for i in range(1, 16)]] + [(-half, top)]
    k.hall.prism(outline, 0.14, I_WOOD_DARK, Matrix.Translation(AT(0.0, 0.0, back_s)))
    inner = [(x * 0.86, y0 + 0.28 + (y - y0 - 0.28) * 0.9) for x, y in outline if y > y0]
    inner = [(-half * 0.86, y0 + 0.28), (half * 0.86, y0 + 0.28)] + inner
    k.columns.prism(inner, 0.06, I_RED_SOFT, Matrix.Translation(AT(0.0, 0.0, back_s + 0.14)))
    rim = [(half, y0 + 0.2)] + outline[2:] + [(-half, y0 + 0.2)]
    k.hall.tube([AT(x, y, back_s + 0.16) for x, y in rim], 0.03, I_GOLD, sides=6)
    k.hall.box((0.0, y0 + 0.12, BACK + 0.42), (1.0, 0.28, 0.36), I_WOOD_DARK, 0.04, segments=2)
    k.columns.box((0.0, y0 + 0.31, BACK + 0.42), (0.92, 0.12, 0.36), I_RED_SOFT, 0.05, segments=3)
    for side in (-1, 1):
        k.hall.box((side * 0.53, y0 + 0.295, BACK + 0.41), (0.12, 0.61, 0.34), I_WOOD_DARK, 0.04, segments=2)
        k.hall.box((side * 0.53, y0 + 0.62, BACK + 0.43), (0.16, 0.06, 0.38), I_GOLD, 0.025, segments=2)
    horned_t_inside(k, 0.0, top + half * 0.8 + 0.12, back_s + 0.02, 0.85)


def badge_case(k: Kits) -> list:
    """The badge case on the back wall: a dark wooden frame with a crown moulding and a little shelf,
    a type-coloured cloth back and eight sockets with gold rims (Badge1..8 in front of them). Returns
    the empties."""
    bx, bu = BADGE_BOARD
    k.hall.box((bx, bu, BACK + 0.04), (2.0, 1.1, 0.08), I_WOOD_DARK, 0.03, segments=2)
    k.hall.box((bx, bu + 0.6, BACK + 0.06), (2.12, 0.08, 0.12), I_WOOD, 0.025, segments=2)
    k.hall.box((bx, bu - 0.6, BACK + 0.07), (2.08, 0.06, 0.14), I_WOOD, 0.02, segments=2)
    k.trim.box((bx, bu, BACK + 0.085), (1.82, 0.92, 0.03), I_NAVY, 0.01, segments=2, paint="fabric")
    empties = []
    for i in range(8):
        px = bx - 0.63 + (i % 4) * 0.42
        pu = bu + 0.2 - (i // 4) * 0.4
        k.hall.cyl((px, pu, BACK + 0.11), 0.155, 0.02, I_GOLD, seg=6,
                   m=Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(math.pi / 2, 4, "Z"))
        k.hall.cyl((px, pu, BACK + 0.117), 0.125, 0.02, I_SOCKET, seg=6,
                   m=Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(math.pi / 2, 4, "Z"))
        empties.append(empty("Badge%d" % (i + 1), px, pu, BACK + 0.145))
    return empties


def cloth(k: Kits, kit: Kit, colour: tuple, m: Matrix, w: float, top: float, low: float) -> None:
    """A hanging cloth from a gold rod, its foot cut in two points, `w` wide from `top` down to `low`
    (heights relative to `m`, which places it facing south, its back at the origin)."""
    outline = [(-w / 2, top), (-w / 2, low + 0.12), (-w / 4, low), (0.0, low + 0.1), (w / 4, low), (w / 2, low + 0.12), (w / 2, top)]
    outline = list(reversed(outline))
    # Cut by ear clipping: the notch at its foot is concave (no two triangles overlap there).
    kit.prism(outline, 0.02, colour, m @ Matrix.Translation((0.0, -0.01, 0.0)), paint="fabric", clip=True)
    rod = [m @ Vector((x, -0.04, top + 0.02)) for x in (-w / 2 - 0.08, w / 2 + 0.08)]
    k.room.tube(rod, 0.022, I_GOLD, sides=6)  # in the walls' mesh: it casts no line of shadow
    for end in rod:
        k.room.ball(tuple(Vector((end.x, end.z, -end.y))), 0.042, I_GOLD, seg=6)


def alcove(k: Kits) -> None:
    """Behind the throne: a tall arch in the gym's colour in a gold frame, with gold rays round the game's mark."""
    half, foot, top = 0.7, 0.97, 2.05
    arch = [(half * math.cos(math.pi * i / 20), top + 0.62 * math.sin(math.pi * i / 20)) for i in range(21)]
    room_parts.pour(k.cloth, _flat_kit([(-half, foot), (half, foot), *arch], 0.012, I_TYPE_DARK), Matrix.Translation(AT(0.0, 0.0, BACK)))
    k.hall.tube([AT(x, y, BACK + 0.025) for x, y in [(half, foot), *arch, (-half, foot)]], 0.035, I_GOLD, sides=6)
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        c, sn = math.cos(a), math.sin(a)
        rays = [(0.4 * c - 0.03 * sn, 2.0 + 0.4 * sn + 0.03 * c), (0.4 * c + 0.03 * sn, 2.0 + 0.4 * sn - 0.03 * c), (0.6 * c, 2.0 + (0.6 if i % 2 else 0.54) * sn)]
        room_parts.pour(k.hall, _flat_kit(rays, 0.016, I_GOLD), Matrix.Translation(AT(0.0, 0.0, BACK)))


def _flat_kit(outline: list, out: float, colour: tuple) -> Kit:
    one = Kit(painted=True)
    room_parts.poly(one, outline, out, colour, "fabric" if colour != I_GOLD else "metal")
    return one


def walls(k: Kits) -> None:
    """What hangs on the walls: the red banner with the type's mark and the "GYM" sign on the back
    wall, and a band in the type's colour along each side wall."""
    back = Matrix.Translation(AT(-2.9, 0.0, BACK))
    cloth(k, k.columns, I_RED_SOFT, back, 0.74, 2.75, 1.05)
    k.trim.cyl((-2.9, 2.05, BACK + 0.05), 0.24, 0.05, I_NAVY, seg=32, bevel=0.008, m=Matrix.Rotation(math.pi / 2, 4, "X"))
    k.mark(Matrix.Translation(AT(-2.9, 2.05, BACK + 0.075)), 0.34, 0.012)
    k.hall.box((-1.45, 2.55, BACK + 0.03), (1.3, 0.46, 0.06), I_GOLD, 0.02, segments=2)
    k.trim.box((-1.45, 2.55, BACK + 0.06), (1.16, 0.34, 0.04), I_NAVY, 0.012, segments=2)
    k.hall.text("GYM", (-1.3, 2.54, BACK + 0.085), 0.26, I_GOLD, 0.8, thick=0.02)
    k.mark(Matrix.Translation(AT(-1.84, 2.55, BACK + 0.082)), 0.27, 0.012)
    for side in (-1, 1):
        # A band in the gym's colour along each side wall.
        k.cloth.box((side * (W / 2 - 0.006), 1.62, -0.03), (0.02, 0.5, D - 0.1), I_TYPE, 0.0, segments=1)
        for up in (1.35, 1.89):
            k.room.box((side * (W / 2 - 0.008), up, -0.03), (0.03, 0.045, D - 0.1), I_GOLD, 0.0, segments=1)


def hall(k: Kits) -> tuple:
    """The hall's parts. Returns its empties and its lamps (the windows, and the fires)."""
    lamps = room(k)
    alcove(k)
    for i, s in enumerate(MEMBER_MATS):
        mat(k, s, MAT_R, str(i + 1))
    mat(k, LEADER_MAT, LEADER_MAT_R)
    empties = gates(k)
    for x, s in PILLARS:
        pillar(k, x, s)
        pillar_banner(k, x, s)
    for x, s in BENCHES:
        gym_parts.bench(k, PARTS_COLOURS, x, s, math.pi / 2)
    for x, s in BOWLS:
        fire_bowl_inside(k, x, s)
    for x, s in CORNERS:
        gym_parts.plinth(k, PARTS_COLOURS, x, s)
    dais(k)
    walls(k)
    empties += badge_case(k)
    # The fires' light is nearly white: each town's fires have a colour of their own (GymLife.LOOKS).
    lamps += [room_finish.Lamp((x, up + 0.25, s), (1.0, 0.88, 0.7), 0.85, 0.12) for _name, (x, up, s) in flame_spots()]
    return empties + [empty("Npc", NPC[0], DAIS_TOP, NPC[1]), empty("Counter", COUNTER[0], 0.0, COUNTER[1])], lamps


def blocks() -> list:
    # Round blocks for round furniture (the tamer slides round them): [cx, cz, w, d, corner radius].
    out = [[x, s, 0.68, 0.68, 0.34] for x, s in PILLARS]
    for s in GATES:
        for side in (-1, 1):
            out.append([side * POST_X, s, 0.58, 0.58, 0.29])
            # The fence, from inside its post to inside the pillar at the wall; the open gate's leaf behind it.
            x0, x1 = POST_X, W / 2 - 0.45
            out.append([round(side * (x0 + x1) / 2, 3), s, round(x1 - x0, 3), 0.2])
            out.append([round(side * (HINGE_X + HINGE_X / 2), 3), round(s - HINGE_BACK - 0.05, 3), HINGE_X, 0.2])
    out += [[x, s, 0.46, 1.54] for x, s in BENCHES]
    out += [[round(x, 3), round(s, 3), 0.62, 0.62, 0.31] for x, s in BOWLS]
    out += [[x, s, 2 * CORNER_R, 2 * CORNER_R, CORNER_R] for x, s in CORNERS]
    out.append([round(n, 3) for n in DAIS])
    half, reach, _high = STEPS[0]
    out.append([0.0, round(DAIS[1] + DAIS[3] / 2 + reach / 2, 3), 2 * half, reach])
    return out


def flame_spots() -> list:
    """Where the fires burn: [node name, (x, up, south)]: Flame1Left.. on the gates' posts (the game
    lights them when gate 1 or 2 opens), FlameLeft and FlameRight by the leader (always lit)."""
    out = []
    for i, s in enumerate(GATES):
        for side, name in ((-1, "Left"), (1, "Right")):
            out.append(("Flame%d%s" % (i + 1, name), (side * POST_X, gym_parts.POST_COALS, s)))
    for (x, s), name in zip(BOWLS, ("Left", "Right")):
        out.append(("Flame%s" % name, (x, 0.74, s)))
    return out


def tint(mat: bpy.types.Material, name: str, colour: str) -> None:
    """A white mesh's baked material becomes `name`: its texture (the paint's light and shade on
    white) times `colour`, which the glTF export writes as the base colour factor."""
    mat.name = name
    tree = mat.node_tree
    tex = next(n for n in tree.nodes if n.type == "TEX_IMAGE")
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    mix = tree.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    tree.links.new(tex.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (*linear(colour), 1.0)
    tree.links.new(mix.outputs[2], bsdf.inputs["Base Color"])


# Parts drawn on their own (a gate's leaf, a bowl's fire, each type's marks) are baked with a big mesh,
# so they share its texture, each LIFT over the last (none shades another), then taken out of it.
LIFT = 20.0


def drop_hidden(k: Kits) -> None:
    """Takes out the faces nobody can see: those shut in against another part (a part's foot on the
    floor, its back on a wall, the caps inside a column) and the undersides below the eye. From the
    middle of a face and along its rim, no way out may reach REACH_OUT metres."""
    solid = (k.room, k.hall, k.trim, k.cloth, k.columns)
    verts, faces = [], []
    for kit in solid:
        base = len(verts)
        verts += kit.verts
        faces += [[base + n for n in f] for f in kit.faces]
    tree = BVHTree.FromPolygons(verts, faces)
    for kit in (*solid, *k.emblem.values()):
        keep = [not hidden([kit.verts[n] for n in f], tree) for f in kit.faces]
        for part in ("faces", "colours", "glow", "paints", "lits"):
            setattr(kit, part, [x for x, seen in zip(getattr(kit, part), keep) if seen])
        # The points no face uses any more go too.
        used = sorted({n for f in kit.faces for n in f})
        new = {n: i for i, n in enumerate(used)}
        kit.verts, kit.grains = [kit.verts[n] for n in used], [kit.grains[n] for n in used]
        kit.faces = [[new[n] for n in f] for f in kit.faces]


REACH_OUT = 0.3
UNDERSIDE = 0.95
BIG = 0.4


def hidden(corners: list, tree: BVHTree) -> bool:
    normal = Vector((0.0, 0.0, 0.0))
    for a, b in zip(corners, corners[1:] + corners[:1]):
        normal += a.cross(b)
    if normal.length < 1e-12:
        return False
    area = normal.length / 2
    normal.normalize()
    if normal.z < -0.95 and max(v.z for v in corners) < UNDERSIDE:
        return True
    if area > BIG:
        return False  # Too big to know from a few points (the slab under the floor's grooves).
    mid = sum(corners, Vector((0.0, 0.0, 0.0))) / len(corners)
    across = normal.orthogonal().normalized()
    ways = [normal] + [(normal * up + (across @ Matrix.Rotation(turn * math.pi / 4, 3, normal)) * out).normalized()
                       for up, out in ((1.0, 0.8), (0.35, 1.0)) for turn in range(8)]
    # Right at its rim too: a mat's gold edge is the rim of a plate under the mat.
    rim = corners + [(a + b) / 2 for a, b in zip(corners, corners[1:] + corners[:1])]
    # And halfway in: a step's top has a gold bar over its rim and the next step over its middle.
    inner = [v.lerp(mid, 0.5) for v in rim]
    for spot in [mid] + inner + [v.lerp(mid, min(0.12, 0.012 / max((mid - v).length, 1e-6))) for v in rim]:
        for way in ways:
            if tree.ray_cast(spot + normal * 0.0008, way, REACH_OUT)[0] is None:
                return False
    return True


def merge(into: Kit, kit: Kit, level: int) -> None:
    """Adds `kit`'s parts to `into`, `level` LIFTs up."""
    base = len(into.verts)
    into.verts += [v + Vector((0.0, 0.0, LIFT * level)) for v in kit.verts]
    into.faces += [[base + n for n in f] for f in kit.faces]
    for part in ("grains", "colours", "glow", "paints", "lits"):
        getattr(into, part).extend(getattr(kit, part))


def take_out(ob: bpy.types.Object, level: int, name: str) -> bpy.types.Object:
    """The baked parts `merge` put `level` LIFTs up in `ob`, as an object of their own back at the
    floor, with the materials they use; `ob` keeps the rest."""
    part = ob.copy()
    part.data = ob.data.copy()
    part.name = part.data.name = name
    bpy.context.scene.collection.objects.link(part)
    low, high = LIFT * (level - 0.5), LIFT * (level + 0.5)
    for one, inside in ((ob, False), (part, True)):
        bm = bmesh.new()
        bm.from_mesh(one.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (low <= v.co.z < high) != inside], context="VERTS")
        if inside:
            bmesh.ops.translate(bm, vec=(0.0, 0.0, -LIFT * level), verts=bm.verts)
        bm.to_mesh(one.data)
        bm.free()
    used = sorted({poly.material_index for poly in part.data.polygons})
    kept = [part.data.materials[i] for i in used]
    index = [used.index(poly.material_index) for poly in part.data.polygons]
    part.data.materials.clear()
    for mat in kept:
        part.data.materials.append(mat)
    part.data.polygons.foreach_set("material_index", index)
    return part


def join(obs: list, name: str) -> bpy.types.Object:
    """One object of `obs`, a surface for each of their materials."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = obs[0].data.name = name
    return obs[0]


def copies(ob: bpy.types.Object, spots: list) -> list:
    """Copies of `ob` (one mesh, drawn many times) at [name, (x, up, south), turn]; `ob` itself goes."""
    out = []
    for name, spot, turn in spots:
        one = bpy.data.objects.new(name, ob.data)
        one.location = V(*spot)
        one.rotation_euler = (0.0, 0.0, turn)
        bpy.context.scene.collection.objects.link(one)
        out.append(one)
    bpy.data.objects.remove(ob)
    return out


def gate_leaves() -> list:
    """The four leaves [node name, their hinge, turn], hinged at the posts and standing open, folded
    back behind the fence (as the room blocks them); shut, the left ones turn to 0 and the right ones
    to 180 degrees and meet in the middle (GymLife turns them)."""
    out = []
    for i, s in enumerate(GATES):
        for side, name in ((-1, "Left"), (1, "Right")):
            turn = OPEN_TURN if side < 0 else 180.0 - OPEN_TURN
            out.append(("Gate%d%s" % (i + 1, name), (side * HINGE_X, 0.0, s - HINGE_BACK), math.radians(turn)))
    return out


def build_inside(out: str, blend_dir: str) -> None:
    clear()
    room_paint.LIT_EDGES = True
    k = Kits()
    empties, lamps = hall(k)
    drop_hidden(k)
    # On the Hall mesh: the emblems at levels 1 to 5, a gate leaf at 6, a bowl's fire at 7, a won mat's
    # tick at 8 and the cape's gold at 9; on the Trim mesh: the cloths at 1, the leaf's panels at 2, the
    # columns at 3 and the cape's cloth at 4.
    leaf, tick, worn, fire = Kits(), Kits(), Kits(), Kit(painted=True, paint_of=INSIDE_PAINT)
    gym_parts.gate_leaf(leaf, PARTS_COLOURS, HINGE_X - 0.001)
    drop_hidden(leaf)
    gym_parts.tick_mark(tick, PARTS_COLOURS, TICK_R)
    gym_parts.cape(worn, PARTS_COLOURS)
    gym_crown.flame(fire, PARTS_COLOURS)
    for i, kind in enumerate(EMBLEMS):
        merge(k.hall, k.emblem[kind], i + 1)
    merge(k.hall, leaf.hall, 6)
    merge(k.hall, fire, 7)
    merge(k.hall, tick.hall, 8)
    merge(k.hall, worn.hall, 9)
    merge(k.trim, k.cloth, 1)
    merge(k.trim, leaf.trim, 2)  # the panels, in the trim's colour: a shut gate stands out from the mats
    merge(k.trim, k.columns, 3)
    merge(k.trim, worn.trim, 4)
    k.trim.colours = [c if c == I_TYPE_DARK else TRIM_WHITE for c in k.trim.colours]
    room_ob, hall_ob, trim_ob = obs = [k.room.mesh("Room"), k.hall.mesh("Hall"), k.trim.mesh("Trim")]
    room_finish.finish(obs, blend_dir, "Hall", lamps, (W / 2, D / 2), tinted=("Trim",), dim=0.88, lift=1.0)
    emblems = [take_out(hall_ob, i + 1, "Emblem" + kind.title()) for i, kind in enumerate(EMBLEMS)]
    leaf_ob, fire_ob = take_out(hall_ob, 6, "Gate"), take_out(hall_ob, 7, "Flames")
    tick_ob, gold_ob = take_out(hall_ob, 8, "Tick"), take_out(hall_ob, 9, "CapeGold")
    hall_ob.data.materials.pop(index=1)  # the fire took the Glow with it
    # A fire is soft all round: no edge of it is a crease.
    fire_ob.data.attributes["sharp_edge"].data.foreach_set("value", [False] * len(fire_ob.data.edges))
    cloth_ob, panels_ob = take_out(trim_ob, 1, "Cloth"), take_out(trim_ob, 2, "Panels")
    columns_ob, cape_ob = take_out(trim_ob, 3, "Columns"), take_out(trim_ob, 4, "Cape")
    type_mat, third_mat = trim_ob.data.materials[0].copy(), trim_ob.data.materials[0].copy()
    tint(trim_ob.data.materials[0], "Accent", NAVY)
    for one, mat, name, colour in ((cloth_ob, type_mat, "Type", TYPE_GREEN), (columns_ob, third_mat, "Third", COLUMNS_RED),
                                  (cape_ob, type_mat, "", "")):  # the leader's cape is the gym's own colour
        if name:
            tint(mat, name, colour)
        one.data.materials.clear()
        one.data.materials.append(mat)
    # Worn where the leader stands; the ticks lie on the numbers of the members' mats.
    cape_ob = join([cape_ob, gold_ob], "Cape")
    cape_ob.location = V(NPC[0], DAIS_TOP, NPC[1])
    ticks = copies(tick_ob, [("Done%d" % (i + 1), (0.0, MAT_TOP + 0.006, s), 0.0) for i, s in enumerate(MEMBER_MATS)])
    leaves = copies(join([leaf_ob, panels_ob], "Gate"), gate_leaves())
    fires = copies(fire_ob, [(name, spot, 0.3 * (-1) ** i) for i, (name, spot) in enumerate(flame_spots())])
    obs += [cloth_ob, columns_ob, cape_ob, *emblems, *leaves, *ticks, *fires]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs + empties:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = room_ob
    glb = os.path.join(out, "inside.glb")
    room_paint.export_painted(glb)
    room_paint.take_out_textures(glb, out)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(blend_dir), "inside.blend"))
    report("inside", obs)


def build_props(out: str, blend_dir: str) -> None:
    """The five types' centrepieces (gym_props.py), painted as the hall is, in one file and texture:
    a mesh each, and two that turn, each about its own origin."""
    clear()
    props = Kit(painted=True)
    for i, (_name, shape) in enumerate(gym_props.PIECES):
        kit = Kit(painted=True)
        shape(kit)
        merge(props, kit, i + 1)
    whole = props.mesh("Props")
    room_paint.paint_and_bake([whole], blend_dir, glow_mesh="Props")
    obs = [take_out(whole, i + 1, name) for i, (name, _shape) in enumerate(gym_props.PIECES)]
    bpy.data.objects.remove(whole)
    for ob in obs:
        middle, back, side = gym_props.TURNS.get(ob.name.removesuffix("Turns"), ((0.0, 0.0, 0.0), 0.0, 0.0)) \
            if ob.name.endswith("Turns") else ((0.0, 0.0, 0.0), 0.0, 0.0)
        ob.location = V(*middle)
        ob.rotation_euler = (math.radians(back), math.radians(side), 0.0)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    glb = os.path.join(out, "props.glb")
    room_paint.export_painted(glb)
    room_paint.take_out_textures(glb, out)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(blend_dir), "props.blend"))
    for ob in obs:
        report("props " + ob.name, [ob])


def clear() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


def bounds(obs: list) -> tuple:
    pts = [ob.matrix_world @ v.co for ob in obs for v in ob.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def finish(ob: bpy.types.Object) -> None:
    """A UV map so the asset checks pass (the game reads no texture: export_texcoords is off)."""
    for other in bpy.context.view_layer.objects:
        other.select_set(other == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")


def export(obs: list, glb: str, blend: str) -> None:
    for ob in bpy.data.objects:
        ob.select_set(ob in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=False,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                              export_texcoords=False, export_animations=False, export_skins=False)
    bpy.ops.wm.save_as_mainfile(filepath=blend)


def report(name: str, obs: list) -> None:
    tris = sum(len(p.vertices) - 2 for ob in obs for p in ob.data.polygons)
    mats = sorted({m.name for ob in obs for m in ob.data.materials})
    lo, hi = bounds(obs)
    print("BUILDING %s tris=%d materials=%s size=%.2fx%.2fx%.2f (x, up, z)" % (
        name, tris, ",".join(mats), hi.x - lo.x, hi.z - lo.z, hi.y - lo.y))


def main() -> None:
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    if a.only == "props":
        build_props(a.out, a.blend_dir)
        return
    path = os.path.join(a.out, "building.json")
    if a.only:
        with open(path) as f:
            outside = json.load(f)
    else:
        outside = build_outside(a.out, a.blend_dir)
        build_props(a.out, a.blend_dir)
    build_inside(a.out, a.blend_dir)
    info = {
        "footprint": outside["footprint"],
        "door": outside["door"],
        "room": [ROOM_W, ROOM_D],
        "blocks": blocks(),
        "spots": {"npc": list(NPC), "counter": list(COUNTER)},
    }
    with open(path, "w") as f:
        json.dump(info, f, indent=1)
        f.write("\n")
    print("BUILDING json %s" % json.dumps(info))


if __name__ == "__main__":
    main()
