"""Builds the small Story Mode town props in headless Blender and exports each as a GLB.

Run from the repo root:
  blender -b --factory-startup -P scripts/story/blender/build_props.py -- \
      --out assets/story/props --blend-dir <scratch folder>
Each prop is also saved as <blend-dir>/<name>.blend so an asset check can read it.

Props stand on z = 0 with their origin at the middle of their footprint; their front faces -Y in
Blender, which is +Z (towards the camera) in Godot. Each prop is one mesh with one material whose
colour comes from vertex colours, so the game draws a whole prop (or a whole row of them) in one
call. No textures.

In the style (docs/art-style.md, "Smooth surfaces, no facets"): every block
has softly rounded edges (a small bevel whose normals blend into the faces either side, with the
faces themselves kept flat by face-weighted normals), round parts are smooth-shaded, and each part
is painted a little lighter on top and darker low down, planks and stones each a slightly different
shade, so a prop reads as one soft, painted piece beside the toon-shaded trees and buildings.
"""

import argparse
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# Colours (linear RGB). Our own palette.
WHITE_WOOD = (0.86, 0.84, 0.78)
WOOD = (0.36, 0.2, 0.09)
WOOD_LIGHT = (0.55, 0.34, 0.16)
IRON = (0.08, 0.09, 0.1)
IRON_LIGHT = (0.16, 0.17, 0.19)
# The lamp's glass: PropRows.is_glass() and prop_glow.gdshaderinc find it by this colour (red 0.9 or
# more, green 0.7 or more, blue 0.6 or less); it is painted flat, so every corner stays inside that.
LAMP_GLASS = (1.0, 0.86, 0.45)
STONE = (0.5, 0.48, 0.45)
STONE_DARK = (0.34, 0.33, 0.31)
WATER = (0.1, 0.32, 0.55)
SOIL = (0.2, 0.11, 0.05)
LEAF = (0.12, 0.42, 0.1)
LEAF_LIGHT = (0.24, 0.55, 0.12)
ROOF = (0.6, 0.16, 0.08)
ROPE = (0.62, 0.5, 0.3)
SIGN_PAINT = (0.95, 0.92, 0.82)
PETALS = [(0.9, 0.12, 0.15), (0.96, 0.42, 0.68), (0.95, 0.95, 0.95), (1.0, 0.7, 0.1), (0.55, 0.3, 0.9)]
FLOWER_HEART = (1.0, 0.75, 0.12)
STEM = (0.2, 0.5, 0.15)

# How much lighter a part is at its top than at its foot (painted light from above).
TOP_LIGHT = 0.16


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", required=True)
    return p.parse_args(argv)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def vertex_colour_material() -> bpy.types.Material:
    """One material for every prop: its base colour is the mesh's vertex colour."""
    mat = bpy.data.materials.get("Prop")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("Prop")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    attr = nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mat.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


class Part:
    """One piece of a prop, made in a bmesh: its own colour (with the top-light gradient), its own
    shading (soft-edged block or smooth round), turned into an object by make()."""

    def __init__(self, bm: bmesh.types.BMesh, color: tuple, smooth: bool, flat_paint: bool = False,
                 keep_winding: bool = False) -> None:
        self.bm = bm
        self.keep_winding = keep_winding
        # How far a smooth part's normals lean to the sky (0 its own shape, 1 straight up): a small
        # leaf clump lit like one soft, sunny shape instead of showing its few faces in the toon light.
        self.sky_normals = 0.0
        # A block with no rounded edges (a thin picket, a slim iron bar) keeps plain flat faces.
        self.flat = False
        self.color = color
        self.smooth = smooth
        self.flat_paint = flat_paint

    def make(self, name: str) -> bpy.types.Object:
        me = bpy.data.meshes.new(name)
        if not self.keep_winding:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        for poly in me.polygons:
            poly.use_smooth = self.smooth
        if self.sky_normals > 0.0:
            up = Vector((0.0, 0.0, 1.0))
            me.normals_split_custom_set_from_vertices(
                [tuple((v.normal * (1.0 - self.sky_normals) + up * self.sky_normals).normalized()) for v in me.vertices])
        ob["soft"] = not self.smooth and not self.flat
        paint(ob, self.color, self.flat_paint)
        return ob


def paint(ob: bpy.types.Object, color: tuple, flat: bool = False) -> bpy.types.Object:
    """Paints `ob` in `color` (the "Col" attribute), lighter towards its top, and gives it the
    shared material. `flat` keeps one colour everywhere (the lamp's glass, found by its colour)."""
    me = ob.data
    attr = me.color_attributes.get("Col") or me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    zs = [v.co.z for v in me.vertices]
    low, high = min(zs), max(zs)
    span = max(high - low, 1e-4)
    for poly in me.polygons:
        for li in poly.loop_indices:
            z = me.vertices[me.loops[li].vertex_index].co.z
            k = 1.0 if flat else (1.0 - TOP_LIGHT * 0.6) + TOP_LIGHT * (z - low) / span
            attr.data[li].color = (min(color[0] * k, 1.0), min(color[1] * k, 1.0), min(color[2] * k, 1.0), 1.0)
    me.materials.clear()
    me.materials.append(vertex_colour_material())
    return ob


def shade(rng: random.Random, color: tuple, spread: float = 0.08) -> tuple:
    """`color` a little lighter or darker (each plank or stone its own shade)."""
    k = 1.0 + rng.uniform(-spread, spread)
    return (color[0] * k, color[1] * k, color[2] * k)


def _transform(bm: bmesh.types.BMesh, m: Matrix) -> None:
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)


def block(size: tuple, centre: tuple, color: tuple, round_by: float = 0.012, turn: Matrix | None = None) -> Part:
    """A box with softly rounded edges (a one-step bevel `round_by` wide)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    _transform(bm, Matrix.Diagonal((*size, 1.0)))
    r = min(round_by, min(size) * 0.3)
    if r > 0.0005:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
    m = Matrix.Translation(centre) @ (turn.to_4x4() if turn is not None else Matrix.Identity(4))
    _transform(bm, m)
    part = Part(bm, color, smooth=False)
    part.flat = r <= 0.0005
    return part


def tube(r_bottom: float, r_top: float, height: float, foot: tuple, color: tuple, sides: int = 12,
         axis: Matrix | None = None, cap_round: float = 0.0) -> Part:
    """A smooth round post (a cone when the radii differ), standing on `foot`."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r_bottom, radius2=r_top,
                          depth=height)
    _transform(bm, Matrix.Translation((0.0, 0.0, height / 2.0)))
    if cap_round > 0.0:
        rims = [e for e in bm.edges if all(abs(v.co.z) < 1e-5 or abs(v.co.z - height) < 1e-5 for v in e.verts)
                and not e.is_boundary and len(e.link_faces) == 2
                and abs(e.link_faces[0].normal.z) != abs(e.link_faces[1].normal.z)]
        bmesh.ops.bevel(bm, geom=rims, offset=cap_round, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
    m = Matrix.Translation(foot) @ (axis.to_4x4() if axis is not None else Matrix.Identity(4))
    _transform(bm, m)
    return Part(bm, color, smooth=True)


def ball(radius: float, centre: tuple, color: tuple, squash: float = 1.0, detail: int = 2) -> Part:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
    _transform(bm, Matrix.Translation(centre) @ Matrix.Diagonal((1.0, 1.0, squash, 1.0)))
    return Part(bm, color, smooth=True)


def slab(outline: list, thickness: float, color: tuple, round_by: float = 0.006, place: Matrix | None = None,
         flat_paint: bool = False) -> Part:
    """A flat shape (outline in x, z, counter-clockwise seen from the front) `thickness` deep in y,
    its edges softly rounded. Its front face is at y = 0, its back at y = thickness."""
    bm = bmesh.new()
    front = [bm.verts.new((x, 0.0, z)) for x, z in outline]
    face = bm.faces.new(front)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0.0, thickness, 0.0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if round_by > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=round_by, segments=1, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    if place is not None:
        _transform(bm, place)
    part = Part(bm, color, smooth=False, flat_paint=flat_paint)
    part.flat = round_by <= 0.0
    return part


def ring(outer: float, inner: float, height: float, foot: float, color: tuple, sides: int = 16) -> Part:
    """A round wall (a tube with a top and a bottom), smooth round its sides."""
    bm = bmesh.new()
    rows = []
    for z, r in ((0.0, outer), (height, outer), (height, inner), (0.0, inner)):
        rows.append([bm.verts.new((r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), foot + z))
                     for i in range(sides)])
    for k in range(4):
        a, b = rows[k], rows[(k + 1) % 4]
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return Part(bm, color, smooth=True)


# A ray's way out of a part, for the inside test (not along any axis, so it never runs along a face).
_OUT = Vector((0.31, 0.17, 0.93)).normalized()


def _inside(tree: BVHTree, at: Vector) -> bool:
    """Whether `at` is inside the closed part `tree`."""
    crossings = 0
    start = at.copy()
    while crossings < 64:
        hit = tree.ray_cast(start, _OUT)
        if hit[0] is None:
            break
        crossings += 1
        start = hit[0] + _OUT * 1e-5
    return crossings % 2 == 1


def drop_hidden(parts: list) -> None:
    """Deletes the faces no one can see, so they cost nothing to draw: a face whose whole front (the
    space 2 mm in front of it) is inside another closed part, such as a plank's top under the plank
    above it, and a face lying on the ground looking down. A face lying on a smaller part stays
    (the lamp's roof over its plate: dropping its bottom would open a slit round the plate)."""
    for p in parts:
        if not p.keep_winding:
            bmesh.ops.recalc_face_normals(p.bm, faces=p.bm.faces)
        p.bm.normal_update()
    closed = [(i, BVHTree.FromBMesh(p.bm)) for i, p in enumerate(parts)
              if p.bm.edges and all(e.is_manifold for e in p.bm.edges)]
    for i, p in enumerate(parts):
        gone = []
        for f in p.bm.faces:
            if f.normal.z < -0.99 and all(v.co.z < 0.002 for v in f.verts):
                gone.append(f)
                continue
            points = [v.co + f.normal * 0.002 for v in f.verts] + [f.calc_center_median() + f.normal * 0.002]
            if any(j != i and all(_inside(tree, q) for q in points) for j, tree in closed):
                gone.append(f)
        if gone:
            bmesh.ops.delete(p.bm, geom=gone, context="FACES")
        # Turned outwards above, while still closed: an opened part must not be turned again.
        p.keep_winding = True


def join(name: str, parts: list) -> bpy.types.Object:
    """Joins the parts into one object; blocks keep flat faces with soft edges (face-weighted
    normals), round parts stay smooth. Hidden faces are dropped first (drop_hidden)."""
    drop_hidden(parts)
    # A part wholly hidden has nothing left to draw.
    parts = [p for p in parts if p.bm.faces]
    obs = [p.make("%s%d" % (name, i)) for i, p in enumerate(parts)]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
        if ob["soft"]:
            for poly in ob.data.polygons:
                poly.use_smooth = True
            mod = ob.modifiers.new("Soft", "WEIGHTED_NORMAL")
            mod.mode = "FACE_AREA"
            mod.weight = 100
            mod.keep_sharp = False
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.objects.active = obs[0]
    for ob in obs:
        ob.select_set(True)
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    me.uv_layers[0].name = "UVMap"
    # A box UV from the vertices, so the glTF has texture coordinates (no picture uses them).
    uv = me.uv_layers[0].data
    for poly in me.polygons:
        n = poly.normal
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x, co.z) if abs(n.y) >= max(abs(n.x), abs(n.z)) else ((co.y, co.z) if abs(n.x) >= abs(n.z) else (co.x, co.y))
    return ob


def fence(name: str) -> list:
    """A 2 m piece of white picket fence (rows of pieces line up end to end). 0.9 m tall."""
    rng = random.Random(1)
    parts = [
        block((1.98, 0.05, 0.08), (0.0, 0.03, 0.3), WHITE_WOOD, 0.012),
        block((1.98, 0.05, 0.08), (0.0, 0.03, 0.68), WHITE_WOOD, 0.012),
    ]
    # Pickets stand in front of the rails (their backs 2 mm into them, so they meet) with a pointed top.
    for i in range(5):
        x = -0.8 + 0.4 * i
        outline = [(-0.05, 0.0), (0.05, 0.0), (0.05, 0.8), (0.0, 0.9), (-0.05, 0.8)]
        place = Matrix.Translation((x, -0.023, 0.0))
        # Plain flat faces (as the bench's slim bars): a rounded edge on a slat 3 cm thick does not show.
        parts.append(slab(outline, 0.03, shade(rng, WHITE_WOOD, 0.03), 0.0, place))
    return parts


def lamp_post(name: str) -> list:
    """An iron street lamp, about 3 m tall: a stepped foot, a tapering pole with collars, and a
    lantern of four warm glass panes in an iron frame under a little roof with a knob."""
    parts = [
        tube(0.17, 0.15, 0.1, (0.0, 0.0, 0.0), IRON, sides=8),
        tube(0.12, 0.1, 0.16, (0.0, 0.0, 0.1), IRON, sides=8),
        tube(0.065, 0.048, 2.2, (0.0, 0.0, 0.26), IRON, sides=8),
        tube(0.07, 0.07, 0.05, (0.0, 0.0, 2.36), IRON_LIGHT, sides=8),
        block((0.32, 0.32, 0.05), (0.0, 0.0, 2.485), IRON, 0.015),
    ]
    # The glass: one warm block, painted flat (PropRows.is_glass), inside four thin corner posts.
    glass = block((0.22, 0.22, 0.32), (0.0, 0.0, 2.67), LAMP_GLASS, 0.0)
    glass.flat_paint = True
    parts.append(glass)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(block((0.035, 0.035, 0.34), (sx * 0.115, sy * 0.115, 2.67), IRON, 0.0))
    parts.append(block((0.34, 0.34, 0.04), (0.0, 0.0, 2.85), IRON, 0.012))
    roof = bmesh.new()
    bmesh.ops.create_cone(roof, cap_ends=True, segments=4, radius1=0.25, radius2=0.03, depth=0.15)
    _transform(roof, Matrix.Translation((0.0, 0.0, 2.945)) @ Matrix.Rotation(math.pi / 4.0, 4, "Z"))
    # An un-bevelled pyramid keeps plain flat faces: weighted normals would let its big bottom face
    # turn the corners' normals downwards and render the slopes dark.
    roof_part = Part(roof, IRON, smooth=False)
    roof_part.flat = True
    parts.append(roof_part)
    parts.append(ball(0.04, (0.0, 0.0, 3.05), IRON_LIGHT, detail=0))
    return parts


def flower_bed(name: str) -> list:
    """A planked wooden bed, 2 x 0.9 m, with corner posts, a mound of soil and twelve flowers, each on
    a stem out of a rosette of leaves: a cupped bloom of five rounded petals round a yellow heart."""
    rng = random.Random(2)
    parts = []
    for y in (-0.39, 0.39):
        parts.append(block((1.78, 0.1, 0.12), (0.0, y, 0.07), shade(rng, WOOD_LIGHT), 0.015))
        parts.append(block((1.78, 0.1, 0.12), (0.0, y, 0.19), shade(rng, WOOD_LIGHT), 0.015))
    for x in (-0.94, 0.94):
        parts.append(block((0.1, 0.68, 0.12), (x, 0.0, 0.07), shade(rng, WOOD_LIGHT), 0.015))
        parts.append(block((0.1, 0.68, 0.12), (x, 0.0, 0.19), shade(rng, WOOD_LIGHT), 0.015))
    for x in (-0.95, 0.95):
        for y in (-0.4, 0.4):
            parts.append(block((0.12, 0.12, 0.3), (x, y, 0.15), WOOD, 0.02))
    # The soil: a soft-edged slab filling the bed up to just under the planks' top.
    parts.append(block((1.78, 0.68, 0.2), (0.0, 0.0, 0.12), SOIL, 0.04))
    # Each flower sits on a rosette of leaves turned to the sky (no round clumps: their few faces
    # show in the toon light).
    for i in range(12):
        row, col = divmod(i, 6)
        x = -0.72 + 0.29 * col + (0.12 if row else 0.0)
        y = -0.15 + 0.3 * row
        # The rosettes' rims lie on the soil (its top at 0.22 m); each flower stands on its stem out
        # of the rosette's middle, its bloom a little turned towards the sun or the path.
        parts.append(star((x, y, 0.22), 0.15, 0.06, 7, shade(rng, LEAF if i % 2 else LEAF_LIGHT, 0.06), rng.uniform(0, 1), 0.03))
        lean = Matrix.Rotation(rng.uniform(0.1, 0.3), 3, Vector((math.cos(i * 2.4), math.sin(i * 2.4), 0.0)))
        parts += flower((x, y, 0.22), PETALS[(i * 3 + row) % len(PETALS)], rng.uniform(0, 1), lean)
    return parts


def star(at: tuple, tip: float, notch: float, points: int, color: tuple, turn: float, dome: float) -> Part:
    """A flat star of `points` points turned to the sky (petals, or a rosette of leaves), its middle
    raised by `dome`."""
    bm = bmesh.new()
    centre = bm.verts.new((0.0, 0.0, dome))
    rim = []
    for i in range(points * 2):
        a = math.pi * (i + turn) / points
        r = tip if i % 2 == 0 else notch
        rim.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0.0 if i % 2 == 0 else dome * 0.6)))
    for i in range(points * 2):
        bm.faces.new((centre, rim[i], rim[(i + 1) % (points * 2)]))
    _transform(bm, Matrix.Translation(at))
    # An open fan: its faces are wound to face the sky, kept as they are.
    part = Part(bm, color, smooth=True, keep_winding=True)
    part.sky_normals = 0.5
    return part


def bloom(at: tuple, color: tuple, turn: float, tilt: Matrix) -> Part:
    """A round, cupped flower head 0.2 m across: five rounded petals (a scalloped rim, three points to
    a petal) rising from a short base to a shallow dome, closed and smooth, its foot at `at`."""
    bm = bmesh.new()
    foot = bm.verts.new((0.0, 0.0, 0.0))
    rings = []
    # Each petal: a narrow notch, then two wide points at its rounded end. Two rims: the cup's widest
    # at 4 cm up, and the petals' upturned ends round the heart at 7 cm.
    for scale, z in ((1.0, 0.04), (0.72, 0.07)):
        ring = []
        for i in range(15):
            a = 2.0 * math.pi * (i + turn * 3.0) / 15.0
            r = (0.055 if i % 3 == 0 else 0.1) * scale
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    top = bm.verts.new((0.0, 0.0, 0.06))
    for i in range(15):
        j = (i + 1) % 15
        bm.faces.new((foot, rings[0][j], rings[0][i]))
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
        bm.faces.new((rings[1][i], rings[1][j], top))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    _transform(bm, Matrix.Translation(at) @ tilt.to_4x4())
    return Part(bm, color, smooth=True)


def flower(at: tuple, color: tuple, turn: float, tilt: Matrix) -> list:
    """A flower standing on a thin green stem from the soil (at `at`, up to `at`'s z plus 0.16 to
    0.22 m): a cupped bloom of five rounded petals round a raised yellow heart."""
    x, y, ground = at
    tall = 0.16 + 0.03 * ((int(turn * 97) % 3))
    head = Vector((x, y, ground + tall))
    # The stem's top ends just inside the bloom's foot, its bottom in the soil.
    stem = tube(0.009, 0.007, tall + 0.014, (x, y, ground - 0.01), STEM, sides=4)
    heart = bmesh.new()
    bmesh.ops.create_cone(heart, cap_ends=True, cap_tris=True, segments=5, radius1=0.032, radius2=0.014, depth=0.03)
    _transform(heart, Matrix.Translation(tuple(head)) @ tilt.to_4x4() @ Matrix.Translation((0.0, 0.0, 0.065)))
    return [stem, bloom(tuple(head), color, turn, tilt), Part(heart, FLOWER_HEART, smooth=True)]


def sign(name: str) -> list:
    """A wooden sign post: a square post with a pointed cap and a board of two planks in a frame,
    carrying a raised, painted arrow; 1.7 m tall."""
    rng = random.Random(4)
    parts = [block((0.12, 0.12, 1.62), (0.0, 0.0, 0.81), WOOD, 0.02)]
    cap = bmesh.new()
    bmesh.ops.create_cone(cap, cap_ends=True, segments=4, radius1=0.1, radius2=0.0, depth=0.08)
    _transform(cap, Matrix.Translation((0.0, 0.0, 1.66)) @ Matrix.Rotation(math.pi / 4.0, 4, "Z"))
    cap_part = Part(cap, WOOD, smooth=False)
    cap_part.flat = True  # an un-bevelled pyramid keeps flat faces (as the lamp's roof)
    parts.append(cap_part)
    # Two planks, a little apart in shade, in a darker frame, in front of the post.
    for z in (1.29, 1.51):
        parts.append(block((1.0, 0.05, 0.2), (0.0, -0.085, z), shade(rng, WOOD_LIGHT, 0.06), 0.012))
    for z in (1.17, 1.63):
        parts.append(block((1.1, 0.07, 0.05), (0.0, -0.085, z), WOOD, 0.015))
    for x in (-0.525, 0.525):
        parts.append(block((0.05, 0.07, 0.41), (x, -0.085, 1.4), WOOD, 0.015))
    # The arrow points up (north, the way to the wild area), standing 2.5 cm out of the board.
    arrow = [(-0.07, 0.0), (0.07, 0.0), (0.07, 0.2), (0.17, 0.2), (0.0, 0.38), (-0.17, 0.2), (-0.07, 0.2)]
    parts.append(slab(arrow, 0.026, SIGN_PAINT, 0.006, Matrix.Translation((0.0, -0.135, 1.21))))
    for x in (-0.42, 0.42):
        for z in (1.29, 1.51):
            parts.append(ball(0.014, (x, -0.11, z), IRON_LIGHT, squash=0.6, detail=0))
    return parts


def well(name: str) -> list:
    """A round well, 1.6 m across and 2.57 m tall: a wall of rounded stones in two courses under a
    rim of capstones, water inside, two posts with a winch and its crank, a rope and a bucket, and a
    little shingled roof."""
    rng = random.Random(5)
    parts = [ring(0.66, 0.58, 0.75, 0.0, STONE_DARK, sides=16)]
    # Stones: two courses of 8, the upper turned half a stone, each its own shade.
    for course in range(2):
        for i in range(8):
            a = 2.0 * math.pi * (i + 0.5 * course) / 8.0
            r = 0.71
            turn = Matrix.Rotation(a + math.pi / 2.0, 3, "Z")
            parts.append(block((0.54, 0.16, 0.34), (r * math.cos(a), r * math.sin(a), 0.18 + 0.36 * course),
                               shade(rng, STONE, 0.1), 0.05, turn))
    for i in range(10):
        a = 2.0 * math.pi * (i + 0.25) / 10.0
        turn = Matrix.Rotation(a + math.pi / 2.0, 3, "Z")
        parts.append(block((0.46, 0.26, 0.1), (0.7 * math.cos(a), 0.7 * math.sin(a), 0.79), shade(rng, STONE_DARK, 0.08),
                           0.035, turn))
    parts.append(tube(0.6, 0.6, 0.04, (0.0, 0.0, 0.46), WATER, sides=16))
    # The posts run up through the top shingle rows into the ridge beam (2.47 to 2.57 m) and end
    # inside it at 2.5 m, so the roof sits on them.
    for x in (-0.72, 0.72):
        parts.append(block((0.11, 0.11, 1.68), (x, 0.0, 0.82 + 0.84), WOOD, 0.02))
    winch = Matrix.Rotation(math.pi / 2.0, 3, "Y")
    # The winch runs 1 cm into each post, so the two meet.
    parts.append(tube(0.065, 0.065, 1.35, (-0.675, 0.0, 1.72), WOOD_LIGHT, sides=10, axis=winch, cap_round=0.01))
    # The crank stays inside the well's blocking box (0.85 m from its middle, TownLayout.PROP_BLOCKS).
    parts.append(tube(0.02, 0.02, 0.06, (0.77, 0.0, 1.72), IRON, sides=6, axis=winch))
    parts.append(block((0.04, 0.04, 0.22), (0.82, 0.0, 1.63), IRON, 0.01))
    parts.append(tube(0.012, 0.012, 0.4, (0.0, 0.0, 1.27), ROPE, sides=6))
    parts.append(tube(0.1, 0.13, 0.2, (0.0, 0.0, 1.07), WOOD_LIGHT, sides=12, cap_round=0.01))
    parts.append(tube(0.132, 0.132, 0.03, (0.0, 0.0, 1.21), IRON, sides=12))
    # The roof: two shingled slopes (four rows each, overlapping; the top rows meet at the ridge, so
    # the roof is shut along it) under a ridge beam. Every other row 3 cm shorter, so the rows' ends
    # don't lie in one plane where they overlap.
    for side in (-1.0, 1.0):
        for row, y in enumerate((0.68, 0.48, 0.28, 0.13)):
            tilt = Matrix.Rotation(side * -0.55, 3, "X")
            parts.append(block((1.95 - 0.03 * (row % 2), 0.27, 0.05), (0.0, side * y, 2.10 + (0.68 - y) * 0.6), shade(rng, ROOF, 0.07),
                               0.02, tilt))
    parts.append(block((2.0, 0.12, 0.1), (0.0, 0.0, 2.52), WOOD, 0.02))
    return parts


def bench(name: str) -> list:
    """A wooden park bench, 1.6 m long, seat at 0.45 m: iron sides with arm rests, three seat
    slats and two back slats, each its own shade."""
    rng = random.Random(6)
    parts = []
    for x in (-0.7, 0.7):
        parts.append(block((0.07, 0.07, 0.44), (x, -0.16, 0.22), IRON, 0.0))
        parts.append(block((0.07, 0.07, 0.86), (x, 0.17, 0.43), IRON, 0.0))
        parts.append(block((0.056, 0.4, 0.05), (x, 0.0, 0.405), IRON, 0.0))
        parts.append(block((0.09, 0.42, 0.05), (x, 0.0, 0.66), IRON_LIGHT, 0.0))
        parts.append(block((0.06, 0.06, 0.22), (x, -0.17, 0.55), IRON, 0.0))
    for y in (-0.14, 0.0, 0.14):
        parts.append(block((1.6, 0.12, 0.05), (0.0, y, 0.455), shade(rng, WOOD_LIGHT), 0.015))
    for z in (0.6, 0.76):
        parts.append(block((1.6, 0.05, 0.12), (0.0, 0.205, z), shade(rng, WOOD_LIGHT), 0.015))
    return parts


def export(ob: bpy.types.Object, out_dir: str, blend_dir: str) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    glb = os.path.join(out_dir, ob.name + ".glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="ACTIVE")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, ob.name + ".blend"))
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print("PROP %s tris=%d size=%.2fx%.2fx%.2f" % (ob.name, tris, *ob.dimensions))


BUILDERS = {
    "fence": fence,
    "lamp-post": lamp_post,
    "flower-bed": flower_bed,
    "sign": sign,
    "well": well,
    "bench": bench,
}


def main() -> None:
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    for name, build in BUILDERS.items():
        clear_scene()
        export(join(name, build(name)), a.out, a.blend_dir)


# Only when run as the script (build_hearth_props.py imports the helpers above).
if __name__ == "__main__":
    main()
