"""Shared steps for the item models (scripts/items/blender/build_items.py): shapes made with bmesh,
a painted look baked into one colour texture, and the GLB export.

Blender axes: z up, the front faces -y (Godot's +z, towards the camera). Every item stands on the
ground with its origin at the bottom middle, so it can sit on a shelf, a hand or the battle field.

How an item is painted (docs/art-style.md, "Surface and texture"): each part has a Paint, a soft
colour chain (darker low, lighter high, mottling in three sizes, a lighter side towards the sun, and
on cut crystal each facet shaded flat by the way it faces the sun) plus soft shade baked into creases
(ambient occlusion). All parts are joined into one mesh, unwrapped, and the paint is baked (Cycles,
CPU) into one colour texture. The final materials only say how the surface shines: Paint (matte,
roughness 0.8), Gem (roughness 0.45), Gold (metal, roughness 0.35) and Glass (see-through, no
texture). Hard edges (crystal facets, rims) stay crisp; round parts are smooth shaded.
"""

import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

V = Vector
UV_MARGIN = 0.02
SMOOTH_ANGLE = math.radians(48)
# The light the paint leans towards (the game's sun: high, from the left and the front).
SUN_DIR = V((-0.45, -0.55, 0.7)).normalized()


def hexc(h: str) -> tuple:
    """sRGB hex -> linear RGBA, as Blender's colour sockets take it."""
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


class Paint:
    """How one part is painted and how it shines. base, low and high are sRGB hex: the colour, the
    colour it eases to at the bottom of the part and at the top. mottle: how strong the soft
    patches are; facets: how far facets turned from the sun darken to `low` (cut crystal); sun: how much lighter the
    side facing the sun is; finish: Paint, Gem, Gold or Glass; smooth: smooth shading."""

    def __init__(self, name: str, base: str, low: str = "", high: str = "", mottle: float = 0.06,
                 facets: float = 0.0, sun: float = 0.08, ao: float = 0.5, finish: str = "Paint",
                 smooth: bool = True, grain: float = 1.0, scale: float = 1.0):
        self.name, self.base = name, base
        self.low, self.high = low or base, high or base
        self.mottle, self.facets, self.sun, self.ao = mottle, facets, sun, ao
        self.finish, self.smooth, self.grain, self.scale = finish, smooth, grain, scale


FINISHES = {  # name: (roughness, metallic, specular)
    "Paint": (0.8, 0.0, 0.3),
    "Gem": (0.45, 0.0, 0.25),
    "Gold": (0.35, 0.75, 0.5),
}


class Item:
    """One item being built: its parts (bmesh + Paint) until join()."""

    def __init__(self, item_id: str):
        self.id = item_id
        self.parts: list = []

    def add(self, bm: bmesh.types.BMesh, paint: Paint) -> None:
        # Bevels and fans can leave points on top of each other and faces with no area: weld them.
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        me = bpy.data.meshes.new(f"{self.id}-{paint.name}-{len(self.parts)}")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = paint.smooth
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.collection.objects.link(ob)
        self.parts.append((ob, paint))

    def join(self) -> bpy.types.Object:
        """One object; each face's material slot is its part's bake material (made here)."""
        bake_mats = {}
        for ob, paint in self.parts:
            if paint.name not in bake_mats:
                bake_mats[paint.name] = (bake_material(paint), paint)
            ob.data.materials.append(bake_mats[paint.name][0])
        for ob in bpy.context.view_layer.objects:
            ob.select_set(False)
        for ob, _ in self.parts:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0][0]
        bpy.ops.object.join()
        body = bpy.context.view_layer.objects.active
        body.name = body.data.name = self.id
        # Round parts smooth, hard edges (rims, facets) crisp.
        body.data.set_sharp_from_angle(angle=SMOOTH_ANGLE)
        self.paints = {m.name: p for m, p in bake_mats.values()}
        return body


# ---- shapes ------------------------------------------------------------------------------------
def lathe(profile: list, seg: int = 32, radius_fn=None, phase: float = 0.0) -> bmesh.types.BMesh:
    """Turns a profile [(r, z), ...] round the z axis. A point with r == 0 becomes one pole vertex,
    so a profile from the axis to the axis makes a closed shape; one that does not touch the axis
    is closed into a ring (last point joined back to the first). radius_fn(r, z, angle) may change
    each point's radius (a reeded edge)."""
    bm = bmesh.new()
    rings = []
    closed_ring = profile[0][0] > 0 and profile[-1][0] > 0
    for r, z in profile:
        if r <= 1e-9:
            rings.append([bm.verts.new((0.0, 0.0, z))])
            continue
        ring = []
        for i in range(seg):
            a = phase + 2 * math.pi * i / seg
            rr = radius_fn(r, z, a) if radius_fn else r
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rings.append(ring)
    pairs = list(zip(rings, rings[1:]))
    if closed_ring:
        pairs.append((rings[-1], rings[0]))
    for a, b in pairs:
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def place(bm: bmesh.types.BMesh, m: Matrix) -> bmesh.types.BMesh:
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def sphere(centre, half, segs=(24, 12)) -> bmesh.types.BMesh:
    """An ellipsoid with semi-axes half (x, y, z)."""
    u, v = segs
    prof = [(0.0, -1.0)] + [(math.sin(math.pi * k / v), -math.cos(math.pi * k / v)) for k in range(1, v)] + [(0.0, 1.0)]
    bm = lathe(prof, u)
    return place(bm, Matrix.Translation(V(centre)) @ Matrix.Diagonal((half[0], half[1], half[2], 1.0)))


def tube(points: list, radii: list, sides: int = 8, cap_start: bool = True, cap_end: bool = True) -> bmesh.types.BMesh:
    """A tube along points with a radius at each point; the ends closed by a pole (a radius of 0
    at an end makes a point)."""
    bm = bmesh.new()
    rings = []
    n = len(points)
    prev_side = None
    for k, (p, r) in enumerate(zip(points, radii)):
        p = V(p)
        d = (V(points[min(k + 1, n - 1)]) - V(points[max(k - 1, 0)])).normalized()
        side = prev_side if prev_side is not None else (d.cross(V((0, 0, 1))) if abs(d.z) < 0.95 else d.cross(V((1, 0, 0))))
        side = (side - d * side.dot(d)).normalized()
        prev_side = side
        up = d.cross(side).normalized()
        if r <= 1e-9:
            rings.append([bm.verts.new(p)])
            continue
        rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * i / sides) + up * math.sin(2 * math.pi * i / sides)) * r)
                      for i in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            if len(a) == 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[i], b[0], a[j]))
            else:
                bm.faces.new((a[i], b[i], b[j], a[j]))
    for ring, want in ((rings[0], cap_start), (rings[-1], cap_end)):
        if want and len(ring) > 1:
            c = bm.verts.new(sum((v.co for v in ring), V()) / len(ring))
            for i in range(sides):
                bm.faces.new((ring[i], ring[(i + 1) % sides], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def prism(outline: list, y0: float, y1: float, bevel: float = 0.0, segments: int = 2) -> bmesh.types.BMesh:
    """A flat shape (outline [(x, z), ...] counter-clockwise seen from the front) between y0 and y1
    (front is -y), its caps fanned from the middle, its edges rounded by `bevel`."""
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for x, z in outline]
    back = [bm.verts.new((x, y1, z)) for x, z in outline]
    n = len(outline)
    cx = sum(x for x, _ in outline) / n
    cz = sum(z for _, z in outline) / n
    cf, cb = bm.verts.new((cx, y0, cz)), bm.verts.new((cx, y1, cz))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
        bm.faces.new((front[j], front[i], cf))
        bm.faces.new((back[i], back[j], cb))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        rim = [e for e in bm.edges if (cf not in e.verts and cb not in e.verts)
               and ((e.verts[0] in front and e.verts[1] in front) or (e.verts[0] in back and e.verts[1] in back))]
        bmesh.ops.bevel(bm, geom=rim, offset=bevel, segments=segments, affect="EDGES", clamp_overlap=True, profile=0.5)
    return bm


def box(centre, size, bevel: float = 0.0, segments: int = 2, rot: Matrix | None = None) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segments, affect="EDGES", clamp_overlap=True, profile=0.5)
    m = Matrix.Translation(V(centre))
    if rot is not None:
        m = m @ rot
    return place(bm, m)


def heart_outline(size: float, n: int = 28) -> list:
    """A heart, point down, about `size` wide, centred on (0, 0): [(x, z), ...] counter-clockwise."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 34 * size, (z + 2.5) / 34 * size))
    pts.reverse()  # the formula runs clockwise
    return pts


def horned_t(item: Item, paint: Paint, s: float, y_front: float, depth: float, z0: float = 0.0) -> None:
    """Our own horned T, the game's mark (as on the gym and the home): a stem, a bar whose two arms
    curl up as horns. s: its height; stands on the plane y = y_front, raised `depth` towards -y."""
    y0, y1 = y_front - depth, y_front + depth * 0.5
    b = s * 0.03
    # The stem, the bar and the horns overlap: each stands a little proud of the one before, so no
    # two faces lie in one plane (they would flicker).
    item.add(place(prism([(-0.13 * s, -0.5 * s), (0.13 * s, -0.5 * s), (0.13 * s, 0.2 * s), (-0.13 * s, 0.2 * s)], y0, y1, b),
                   Matrix.Translation(V((0, 0, z0)))), paint)
    item.add(place(prism([(-0.48 * s, 0.12 * s), (0.48 * s, 0.12 * s), (0.48 * s, 0.34 * s), (-0.48 * s, 0.34 * s)], y0, y1, b),
                   Matrix.Translation(V((0, -0.0006, z0)))), paint)
    for side in (-1, 1):
        horn = [(0.0, 0.0), (0.1, 0.0), (0.16, 0.2), (0.12, 0.42), (0.04, 0.5), (0.05, 0.3), (0.02, 0.12)]
        out = [(side * (0.36 + x) * s, (0.2 + z) * s) for x, z in horn]
        if side < 0:
            out.reverse()
        item.add(place(prism(out, y0, y1, b), Matrix.Translation(V((0, -0.0003, z0)))), paint)


# ---- paint -------------------------------------------------------------------------------------
class Nodes:
    def __init__(self, mat: bpy.types.Material):
        self.tree = mat.node_tree
        self.tree.nodes.clear()

    def node(self, kind: str, **inputs):
        n = self.tree.nodes.new(kind)
        for k, v in inputs.items():
            if k.startswith("_"):
                setattr(n, k[1:], v)
            else:
                n.inputs[k].default_value = v
        return n

    def link(self, a, b) -> None:
        self.tree.links.new(a, b)

    def math(self, op: str, a, b=None, c=None):
        n = self.node("ShaderNodeMath", _operation=op)
        for sock, val in zip(n.inputs, (a, b, c)):
            if val is None:
                continue
            if isinstance(val, (int, float)):
                sock.default_value = val
            else:
                self.link(val, sock)
        return n.outputs[0]

    def mix(self, a, b, fac, blend: str = "MIX"):
        n = self.node("ShaderNodeMix", _data_type="RGBA", _blend_type=blend)
        for sock, val in ((n.inputs[6], a), (n.inputs[7], b), (n.inputs[0], fac)):
            if isinstance(val, (int, float)):
                sock.default_value = val
            elif isinstance(val, tuple):
                sock.default_value = val
            else:
                self.link(val, sock)
        return n.outputs[2]


def bake_material(paint: Paint) -> bpy.types.Material:
    """The bake shader for one Paint: emits the painted colour (see the module's docstring)."""
    mat = bpy.data.materials.new(f"Bake-{paint.name}")
    nd = Nodes(mat)
    geo = nd.node("ShaderNodeNewGeometry")
    tex = nd.node("ShaderNodeTexCoord")
    # Low to high: the generated coordinate, 0 at the bottom of the whole item and 1 at its top.
    sep = nd.node("ShaderNodeSeparateXYZ")
    nd.link(tex.outputs["Generated"], sep.inputs[0])
    height = sep.outputs[2]
    col = nd.mix(hexc(paint.low), hexc(paint.base), nd.math("MINIMUM", nd.math("MULTIPLY", height, 2.0), 1.0))
    col = nd.mix(col, hexc(paint.high), nd.math("MAXIMUM", nd.math("SUBTRACT", nd.math("MULTIPLY", height, 2.0), 1.0), 0.0))
    # Mottling in three sizes (object space, so it does not stretch with the unwrap).
    pos = geo.outputs["Position"]
    for scale, amount in ((40.0, 1.0), (140.0, 0.55), (600.0, 0.3 * paint.grain)):
        noise = nd.node("ShaderNodeTexNoise", Scale=scale * paint.scale, Detail=2.0, Roughness=0.5)
        nd.link(pos, noise.inputs["Vector"])
        f = nd.math("MULTIPLY", nd.math("SUBTRACT", noise.outputs["Fac"], 0.5), 2.0 * paint.mottle * amount)
        col = nd.mix(col, (1, 1, 1, 1), nd.math("MAXIMUM", f, 0.0), "SCREEN")
        col = nd.mix(col, (0, 0, 0, 1), nd.math("MAXIMUM", nd.math("MULTIPLY", f, -1.0), 0.0))
    dot = nd.node("ShaderNodeVectorMath", _operation="DOT_PRODUCT")
    nd.link(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = SUN_DIR
    # Cut crystal: each flat facet takes one tone by the way it faces, so the cut reads at a glance:
    # facets turned from the sun go towards the deep colour (a deeper core), those facing it stay.
    if paint.facets > 0:
        away = nd.math("SUBTRACT", 1.0, nd.math("MAXIMUM", nd.math("ADD", nd.math("MULTIPLY", dot.outputs["Value"], 0.5), 0.5), 0.0))
        col = nd.mix(col, hexc(paint.low), nd.math("MULTIPLY", away, paint.facets))
    # Lighter towards the sun.
    col = nd.mix(col, (1, 1, 1, 1), nd.math("MULTIPLY", nd.math("MAXIMUM", dot.outputs["Value"], 0.0), paint.sun), "SCREEN")
    # Soft shade in creases.
    if paint.ao > 0:
        ao = nd.node("ShaderNodeAmbientOcclusion", Distance=0.012, _samples=16, _only_local=False)
        shade = nd.math("MULTIPLY", nd.math("SUBTRACT", 1.0, ao.outputs["AO"]), paint.ao)
        col = nd.mix(col, nd.mix(col, (0.18, 0.08, 0.06, 1.0), 0.6, "MULTIPLY"), shade)
    emit = nd.node("ShaderNodeEmission")
    nd.link(col, emit.inputs["Color"])
    out = nd.node("ShaderNodeOutputMaterial")
    nd.link(emit.outputs[0], out.inputs["Surface"])
    return mat


def bake(body: bpy.types.Object, paints: dict, item_id: str, size: int, blend_dir: str) -> bpy.types.Image:
    """Unwraps the joined body and bakes every part's paint into one colour texture; then gives
    each face its finish material (Paint, Gem, Gold or Glass)."""
    for o in bpy.context.view_layer.objects:
        o.select_set(o is body)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=UV_MARGIN, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")

    img = bpy.data.images.new(f"{item_id}-colour", size, size, alpha=False)
    for mat in body.data.materials:
        n = mat.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = img
        mat.node_tree.nodes.active = n
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.render.bake.margin = 8
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_selected_to_active = False
    result = bpy.ops.object.bake(type="EMIT")
    if result != {"FINISHED"}:
        raise RuntimeError(f"bake failed: {result}")
    os.makedirs(blend_dir, exist_ok=True)
    img.filepath_raw = os.path.join(os.path.abspath(blend_dir), img.name + ".png")
    img.file_format = "PNG"
    img.save()

    finals = {}
    order = []
    for mat in body.data.materials:
        fin = paints[mat.name].finish
        if fin not in finals:
            finals[fin] = final_material(item_id, fin, img)
            order.append(fin)
    remap = [order.index(paints[m.name].finish) for m in body.data.materials]
    bake_mats = list(body.data.materials)
    face_slots = [remap[p.material_index] for p in body.data.polygons]
    body.data.materials.clear()
    for fin in order:
        body.data.materials.append(finals[fin])
    for p, s in zip(body.data.polygons, face_slots):
        p.material_index = s
    for m in bake_mats:
        bpy.data.materials.remove(m)
    return img


def final_material(item_id: str, finish: str, img: bpy.types.Image) -> bpy.types.Material:
    mat = bpy.data.materials.new(f"M_{finish}")
    mat.use_backface_culling = True
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    if finish == "Glass":
        bsdf.inputs["Base Color"].default_value = hexc("e6f6fa")
        bsdf.inputs["Roughness"].default_value = 0.06
        bsdf.inputs["Alpha"].default_value = 0.16
        mat.surface_render_method = "BLENDED"
        return mat
    rough, metal, spec = FINISHES[finish]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Specular IOR Level"].default_value = spec
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def clean_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export(body: bpy.types.Object, out: str) -> None:
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob is body)
    bpy.context.view_layer.objects.active = body
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
        export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT",
        export_image_format="AUTO", export_vertex_color="NONE", export_animations=False,
        export_extras=False, export_cameras=False, export_lights=False)
