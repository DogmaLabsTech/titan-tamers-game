"""The tamer's head and ears for tamer_hero.py (the hair on it: tamer_hair.py). Their shape comes from a stylised base
model that is not in this repository (source/tamer-head.glb: only the shapes of the head's parts, no picture, no bones). The finished
head is in assets/story/tamer/tamer.glb.

- The skin is a fresh, even net laid over the base model's face (NET), so it bends, blinks and shades cleanly; over the
  eyes it follows the eyeballs, because our eyes are painted patches lying on it (tamer_hero.face()).
- The ears are its own meshes, with fewer triangles. Its hair only tells what of the skin nobody can see.

Axes and measures as in tamer_body.py: x is the tamer's right, y forward, z up. Here the head still has the size of
the shared measures; tamer_hero.grow_ends() makes it big at the very end."""

import math
import os
from collections.abc import Callable

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from tamer_body import HEAD_CENTRE, ease, weigh

HX, HY, HZ = HEAD_CENTRE
SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "tamer-head.glb")
## The base model is 1 tall and looks along -Y: turned round, its eyes (0.830 up) come to the height ours have.
SIZE = 1.13
EYES_AT = Vector((0.0, 0.0, 0.830))
PLACE = Matrix.Translation((HX, HY - 0.018, HZ - 0.013)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Scale(SIZE, 4) @ Matrix.Translation(-EYES_AT)
## The skin's net: points round the head and rows from top to bottom, both closer together round the nose; then the
## share of its triangles kept (the flat places give theirs up first).
NET = (56, 40)
SKIN_KEEP = 0.62
## The nose's tip: its height from the head's centre and how far it stands out of the hill it sits on (metres).
NOSE_AT = -0.0525
NOSE_OUT = 0.0122
## The share of the ears' triangles kept.
EAR_KEEP = 0.8
## How far the ears stand out, as a share of the source's.
EAR_OUT = 0.62


def load() -> dict:
    """The source's parts by name (skin, eye, lips, hair, brow), each one a bmesh in the tamer's own axes."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=SOURCE)
    parts = {}
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type == "MESH":
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.transform(PLACE @ o.matrix_world)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            parts[o.name] = bm
        bpy.data.objects.remove(o)
    missing = {"skin", "eye", "lips", "hair"} - set(parts)
    if missing:
        raise RuntimeError("%s has no part called %s" % (SOURCE, ", ".join(sorted(missing))))
    return parts


def as_object(name: str, bm: bmesh.types.BMesh, colour: bpy.types.Material) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(colour)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def thinned(ob: bpy.types.Object, share: float) -> bpy.types.Object:
    mod = ob.modifiers.new("Thin", "DECIMATE")
    mod.ratio = share
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob


def cheek(z: float) -> float:
    """How far out the side of the head lies at height z where an ear grows from it."""
    return 0.0953 + 0.28 * (z - HZ)


def by_ear(p: Vector, front: float = 0.002) -> bool:
    return -0.040 < p.y < front and HZ - 0.058 < p.z < HZ + 0.015


def rounder(p: Vector) -> Vector:
    """The source's face is a little long and sharp for the tamer: full round cheeks, and a soft nose with a round tip, some
    width and small wings."""
    front = ease((p.y - HY) / 0.06)
    low = math.exp(-((p.z - HZ + 0.080) / 0.032) ** 2) * ease(abs(p.x) / 0.03)
    apple = math.exp(-((abs(p.x) - 0.054) / 0.022) ** 2 - ((p.z - HZ + 0.060) / 0.020) ** 2) * front
    up = p.z - (HZ + NOSE_AT)
    tip = math.exp(-((p.x / 0.0172) ** 2 + (up / (0.0170 if up > 0.0 else 0.0095)) ** 2) ** 1.4) * front
    wing = math.exp(-((abs(p.x) - 0.0158) / 0.0055) ** 2 - ((up + 0.0035) / 0.0055) ** 2) * front
    return Vector((p.x * (1.0 + 0.085 * low), p.y + NOSE_OUT * tip + 0.0062 * wing + 0.0060 * apple, p.z))


def skin(parts: dict, colour: bpy.types.Material) -> bpy.types.Object:
    """The head's skin: the net of rays from outside on to the source's skin and eyeballs, evened out where the
    lids' edges would leave a step. What the hair always covers is left out (hidden())."""
    outside = [BVHTree.FromBMesh(parts[n]) for n in ("skin", "eye", "lips")]
    middle = Vector((HX, HY - 0.006, HZ - 0.02))
    around, rows = NET
    bm = bmesh.new()
    grid = []
    for j in range(1, rows):
        half = 0.58 if j / rows < 0.58 else 0.42  # the nose is 0.58 of the way down
        u = (j / rows - 0.58) / half
        t = math.pi * (0.58 + half * (0.42 * u + 0.58 * u ** 3))
        row = []
        for k in range(around):
            f = 2.0 * k / around - 1.0  # -1 the back, 0 the face's middle, 1 the back again
            a = math.pi * (0.34 * f + 0.66 * f ** 3)
            way = Vector((math.sin(t) * math.sin(a), math.sin(t) * math.cos(a), math.cos(t)))
            hits = [hit for hit in (tree.ray_cast(middle + way * 0.4, -way, 0.4)[0] for tree in outside) if hit is not None]
            if not hits and way.z > -0.8:  # further down is the open end of the neck
                raise RuntimeError("the source's skin has a hole at %d of %d, %d of %d" % (j, rows, k, around))
            if not hits:
                row.append(None)
                continue
            at = max(hits, key=lambda p: (p - middle).length)
            if by_ear(at):  # the net runs under the ear, not over it
                at.x = math.copysign(min(abs(at.x), cheek(at.z)), at.x)
            row.append(bm.verts.new(at))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for k in range(around):
            quad = (a[k], b[k], b[(k + 1) % around], a[(k + 1) % around])
            if None not in quad:
                bm.faces.new(quad)
    # The source's lips are smoothed away, their groove with them: our mouth is one drawn line on a low, even curve.
    lips = [v for v in bm.verts if v.co.y > HY and abs(v.co.x) < 0.040 and HZ - 0.106 < v.co.z < HZ - 0.066]
    for _i in range(80):
        bmesh.ops.smooth_vert(bm, verts=lips, factor=0.5, use_axis_x=False, use_axis_y=True, use_axis_z=False)
    for v in lips:
        v.co.y += 0.0024 * math.exp(-(v.co.x / 0.034) ** 2 - ((v.co.z - HZ + 0.080) / 0.022) ** 2)
    # The source's nose is a sharp cone: evened out to a low hill, rounder() sets a round tip with wings on it.
    nose = [v for v in bm.verts if v.co.y > HY + 0.05 and abs(v.co.x) < 0.024 and HZ - 0.082 < v.co.z < HZ - 0.012]
    for _i in range(120):
        bmesh.ops.smooth_vert(bm, verts=nose, factor=0.5, use_axis_x=False, use_axis_y=True, use_axis_z=False)
    for v in bm.verts:
        v.co = rounder(v.co)
    lids = [v for v in bm.verts if v.co.y > HY and 0.018 < abs(v.co.x) < 0.075 and abs(v.co.z - (HZ - 0.013)) < 0.030]
    for _i in range(16):
        bmesh.ops.smooth_vert(bm, verts=lids, factor=0.5, use_axis_x=False, use_axis_y=True, use_axis_z=False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum((f.calc_center_median() - middle).dot(f.normal) for f in bm.faces) < 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    # Under the jaw our own neck goes on.
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < HZ - 0.100 and f.calc_center_median().xy.length < 0.056], context="FACES")
    for v in bm.verts:  # the opening's edge as a clean round
        if v.is_boundary and v.co.z < HZ - 0.080 and v.co.xy.length < 0.075:
            v.co.xy = v.co.xy.normalized() * 0.056
    drop_hidden(bm, [BVHTree.FromBMesh(parts["hair"])], spare=lambda p: p.y > HY + 0.03 and p.z < HZ + 0.045 or abs(p.x) > 0.06 and p.y > HY - 0.055 and p.z < HZ + 0.015)
    return weigh(thinned(as_object("head", bm, colour), SKIN_KEEP), "head")


def ways(count: int = 90) -> list:
    """Directions spread evenly over a ball, none of them straight up from below."""
    out = []
    for i in range(count):
        z = 1.0 - 2.0 * (i + 0.5) / count
        a = i * math.pi * (3.0 - math.sqrt(5.0))
        r = math.sqrt(1.0 - z * z)
        out.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    return [w for w in out if w.z > -0.8]


def drop_hidden(bm: bmesh.types.BMesh, over: list, spare: Callable | None = None) -> None:
    """Deletes the faces nobody can see: from which every way out runs into one of `over`. `spare` keeps some."""
    out = ways()
    gone = []
    for f in bm.faces:
        spots = [f.calc_center_median()] + [v.co.copy() for v in f.verts]
        if spare and spare(spots[0]):
            continue
        seen = False
        for p in spots:
            p = p + f.normal * 4e-4
            if any(w.dot(f.normal) > 0.05 and all(t.ray_cast(p, w, 0.5)[0] is None for t in over) for w in out):
                seen = True
                break
        if not seen:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")


def ears(parts: dict, colour: bpy.types.Material) -> bpy.types.Object:
    """The ears, cut out of the source's skin where they leave the side of the head."""
    bm = parts["skin"].copy()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not (by_ear(f.calc_center_median(), -0.001) and abs(f.calc_center_median().x) > cheek(f.calc_center_median().z) + 0.0005)], context="FACES")
    for v in bm.verts:  # flatter to the head than the source's
        side = cheek(v.co.z)
        v.co.x = math.copysign(side + EAR_OUT * (abs(v.co.x) - side), v.co.x)
    return weigh(thinned(as_object("ear", bm, colour), EAR_KEEP), "head")


def build(skin_colour: bpy.types.Material) -> tuple:
    """(skin, ears) as weighted objects."""
    parts = load()
    out = (skin(parts, skin_colour), ears(parts, skin_colour))
    for bm in parts.values():
        if bm.is_valid:
            bm.free()
    return out
