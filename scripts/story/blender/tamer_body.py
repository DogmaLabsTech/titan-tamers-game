"""The tamer's body for build_tamer.py: every part of the kid, smoothed and painted into one texture.

Style: docs/art-style.md (stylised realism, natural kid proportions, smooth surfaces, soft painted
colour). Blender axes: x is the tamer's right, y forward, z up; feet on z = 0, about 1.6 m to the
top of the cap.

How the body is made:
1. Parts are low-poly cages: the torso, legs, arms and fingers are lofted tubes (rings along a
   path) whose skin follows two bones near each joint; head, hands, shoes, cap, hair and backpack
   are shaped boxes and spheres. Each part gets a Subdivision Surface (applied), so curved parts
   show no facets, and its bone weights are smoothed with it.
2. Face details (eyes, lid lines, brows, mouth) and the backpack straps are placed on the smoothed
   surface by casting rays at it, so they sit on the skin, never floating or sunk. The face's
   shading normals are a smooth egg's (face_normals), so the toon light draws one clean shade.
3. The joined body is unwrapped once (the face gets twice the texture detail) and every part's
   paint is baked into one colour texture: its colour, a soft mottled brush variation, warm blush
   on cheeks, ears, knees and knuckles, the nose's small shade, a sheen on the hair, a little light from above and soft shade in the
   creases. One material, one draw call.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------- measures (metres)
ANKLE_Z = 0.10
KNEE_Z = 0.45
HIP_Z = 0.80
HIP_X = 0.09
SHOULDER = (0.165, 0.0, 1.25)
ELBOW = (0.19, -0.012, 1.0)
WRIST = (0.205, 0.0, 0.77)
HEAD_CENTRE = (0.0, 0.012, 1.45)
## Half sizes of the skull (side to side, front to back, up and down): about 5.7 heads to the
## kid's height, natural rather than chibi (a kid of about ten, as in the style references).
HEAD_HALF = (0.112, 0.122, 0.138)
## The torso tube runs up from here (the bottom of the shorts).
TORSO_BASE = 0.70

# ---------------------------------------------------------------- palette (linear RGB; sRGB hex in docs/art-style.md)
COLOURS = {
    "skin": (0.807, 0.456, 0.283),      # e8b491
    "blush": (0.76, 0.262, 0.188),      # e28c78
    "jacket": (0.672, 0.138, 0.034),    # d66834
    "trim": (0.838, 0.76, 0.604),       # ece2cc
    "cap": (0.445, 0.029, 0.025),       # b2302c
    "shorts": (0.042, 0.068, 0.156),    # 3a4a6e
    "sock": (0.838, 0.791, 0.68),       # ece6d7
    "shoe": (0.051, 0.181, 0.352),      # 4076a0
    "sole": (0.791, 0.73, 0.61),        # e6decd
    "hair": (0.021, 0.009, 0.005),      # 281810  (dark, so it frames the face)
    "hair_light": (0.13, 0.058, 0.026), # 65442d  (the painted sheen on the locks)
    "pack": (0.644, 0.352, 0.061),      # d2a046
    "strap": (0.223, 0.093, 0.032),     # 825632
    "white": (0.871, 0.84, 0.776),      # f0ece4
    "iris": (0.105, 0.27, 0.105),       # 5b8e5b  (a clear hazel green)
    "dark": (0.013, 0.008, 0.007),      # 1e1614
    "mouth": (0.305, 0.08, 0.061),      # 965046
}

## How each colour is painted in the bake: mottling (amount, size in metres, stretch), soft shade
## in creases (share of the ambient occlusion; skin's shade is warm, `ao_tint`), light from above
## (share), a soft colour change over the garment (`grad`: middle height, change per metre up, per
## metre forward), a darker top (`fall`: from height, to height, amount; the lids' shade on the
## eyes), and the surface relief baked into both textures (`relief`, see Painter.height): fabric
## weave, folds where cloth bunches, seams, hair strands, cap panels; `depth` is how deep the
## relief is (metres) in the normal map and `fold_paint` how much darker its hollows are painted.
## Fabric is mottled more than skin; hair is streaked downwards.
PAINT = {
    "skin": {"var": 0.045, "size": 0.09, "ao": 0.5, "ao_tint": (0.86, 0.52, 0.42), "top": 0.04},
    "jacket": {"var": 0.08, "size": 0.07, "ao": 0.55, "top": 0.06, "grad": (1.1, 0.4, 0.4),
               "relief": "jacket", "depth": 0.004, "fold_paint": 0.5},
    "trim": {"var": 0.05, "size": 0.05, "ao": 0.5, "top": 0.05, "relief": "rib", "depth": 0.0015, "fold_paint": 0.3},
    "cap": {"var": 0.08, "size": 0.05, "ao": 0.6, "top": 0.08, "relief": "cap", "depth": 0.0025, "fold_paint": 0.45},
    "shorts": {"var": 0.1, "size": 0.06, "ao": 0.5, "top": 0.06, "grad": (0.76, 0.5, 0.3),
               "relief": "shorts", "depth": 0.004, "fold_paint": 0.55},
    "sock": {"var": 0.05, "size": 0.04, "ao": 0.5, "top": 0.04, "relief": "rib", "depth": 0.001, "fold_paint": 0.25},
    "shoe": {"var": 0.08, "size": 0.04, "ao": 0.5, "top": 0.08, "relief": "shoe", "depth": 0.0015, "fold_paint": 0.4},
    "sole": {"var": 0.05, "size": 0.04, "ao": 0.5, "top": 0.03},
    "hair": {"var": 0.07, "size": 0.012, "stretch": (3.0, 3.0, 0.35), "ao": 0.45, "top": 0.0,
             "relief": "hair", "depth": 0.0008, "fold_paint": 0.15, "sheen": 0.5},
    "pack": {"var": 0.1, "size": 0.06, "ao": 0.55, "top": 0.07, "relief": "canvas", "depth": 0.0015, "fold_paint": 0.3},
    "strap": {"var": 0.08, "size": 0.05, "ao": 0.4, "top": 0.05, "relief": "canvas", "depth": 0.001, "fold_paint": 0.3},
    "white": {"var": 0.02, "size": 0.02, "ao": 0.25, "top": 0.0, "fall": "eye", "fall_amount": 0.22},
    "iris": {"var": 0.1, "size": 0.004, "ao": 0.0, "top": 0.0, "fall": "eye", "fall_amount": 0.7, "glow": 0.45},
    "dark": {"var": 0.0, "size": 0.02, "ao": 0.0, "top": 0.0},
    "mouth": {"var": 0.04, "size": 0.02, "ao": 0.2, "top": 0.0},
}

## Warm spots on the skin: (centre, radius, strength).
_HX, _HY, _HZ = HEAD_CENTRE
BLUSH = [((0.052, _HY + 0.085, _HZ - 0.035), 0.032, 0.35), ((-0.052, _HY + 0.085, _HZ - 0.035), 0.032, 0.35),
         ((0.108, _HY - 0.004, _HZ - 0.012), 0.03, 0.4),
         ((-0.108, _HY - 0.004, _HZ - 0.012), 0.03, 0.4), ((HIP_X, 0.04, KNEE_Z), 0.05, 0.3),
         ((-HIP_X, 0.04, KNEE_Z), 0.05, 0.3), ((WRIST[0] + 0.01, 0.0, WRIST[2] - 0.09), 0.04, 0.25),
         ((-WRIST[0] - 0.01, 0.0, WRIST[2] - 0.09), 0.04, 0.25)]


def mirror(point, s: float) -> Vector:
    """A right-side point moved to the side `s` (-1 is the tamer's left, -X)."""
    return Vector((point[0] * s, point[1], point[2]))


def ease(x: float) -> float:
    """0 to 1 with a soft start and end (x outside 0..1 is held at the ends)."""
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


# ---------------------------------------------------------------- objects, weights, smoothing

def material(name: str) -> bpy.types.Material:
    """A plain stand-in material per colour; the bake turns them all into one painted texture."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True  # always on in Blender 5, needed before
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (*COLOURS[name], 1.0)
    return mat


def make_object(name: str, bm: bmesh.types.BMesh, mats: list) -> bpy.types.Object:
    """A smooth-shaded object from a bmesh whose faces index `mats` (colour names)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(material(m))
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def weigh(ob: bpy.types.Object, weights) -> bpy.types.Object:
    """Bone weights for every vertex: a bone name (rigid), or a function of the vertex position
    returning {bone: weight}."""
    groups = {}
    for v in ob.data.vertices:
        w = {weights: 1.0} if isinstance(weights, str) else weights(v.co)
        for bone, value in w.items():
            if bone not in groups:
                groups[bone] = ob.vertex_groups.new(name=bone)
            groups[bone].add([v.index], value, "REPLACE")
    return ob


def smooth(ob: bpy.types.Object, levels: int = 1) -> bpy.types.Object:
    """Applies a Subdivision Surface: curved parts show no facets; weights are smoothed with it."""
    mod = ob.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob


def bvh_of(ob: bpy.types.Object) -> BVHTree:
    return BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())


def surface(bvh: BVHTree, inside, direction) -> tuple:
    """Where a ray from a point inside a part leaves it: (point, normal). Fails the build on a miss."""
    loc, nrm, _i, _d = bvh.ray_cast(Vector(inside), Vector(direction).normalized())
    if loc is None:
        raise RuntimeError("no surface from %s towards %s" % (tuple(inside), tuple(direction)))
    return loc, nrm


# ---------------------------------------------------------------- shapes (bmesh)

def oriented(centre, half, normal, up=(0.0, 0.0, 1.0)) -> Matrix:
    """A matrix placing a unit shape: local z along `normal`, local y towards `up`, scaled by half."""
    z = Vector(normal).normalized()
    x = Vector(up).cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(centre)
    return m @ Matrix.Diagonal((*half, 1.0))


def ellipsoid(m: Matrix, seg: int = 12, rings: int = 8, mat: int = 0) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    for f in bm.faces:
        f.material_index = mat
    return bm


def soft_box(centre, half, cuts: int = 2, shape=None) -> bmesh.types.BMesh:
    """A box cage with `cuts` loops per edge (smoothing rounds it like soft fabric or rubber);
    `shape(u)` may move each cage point given its place u in [-1, 1]^3."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        u = v.co.copy()
        p = shape(u) if shape else Vector((u.x * half[0], u.y * half[1], u.z * half[2]))
        v.co = Vector(centre) + p
    return bm


def strand(bm: bmesh.types.BMesh, points: list, radii: list, seg: int = 6, flat: float = 1.0,
           normal_hint=(0.0, 0.0, 1.0), closed: bool = False, mat: int = 0) -> list:
    """A tube along `points` (radius per point; `flat` squashes it along the hint normal), framed by
    parallel transport so it never twists. Open strands get pointed ends. Returns its rings."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    rings = []
    normal = Vector(normal_hint)
    for i, p in enumerate(pts):
        if closed:
            d = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        else:
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        normal = (normal - d * normal.dot(d)).normalized()
        side = d.cross(normal)
        r = radii[i]
        rings.append([bm.verts.new(p + side * (r * math.cos(2 * math.pi * k / seg))
                                   + normal * (r * flat * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
    count = n if closed else n - 1
    for i in range(count):
        a, b = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k])).material_index = mat
    if not closed:
        for ring, tip, flip in ((rings[0], pts[0] - (pts[1] - pts[0]).normalized() * radii[0], True),
                                (rings[-1], pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1], False)):
            end = bm.verts.new(tip)
            for k in range(seg):
                tri = (end, ring[(k + 1) % seg], ring[k]) if flip else (end, ring[k], ring[(k + 1) % seg])
                bm.faces.new(tri).material_index = mat
    return rings


# ---------------------------------------------------------------- the bending tubes

class Ring:
    """One ring of a tube: `s` metres along its path, half widths rx (side to side) and ry (front to
    back), its centre moved dy forward, and the colour of the band from this ring to the next."""

    def __init__(self, s: float, rx: float, ry: float, mat: str, dy: float = 0.0) -> None:
        self.s, self.rx, self.ry, self.mat, self.dy = s, rx, ry, mat, dy


def along(path: list, s: float) -> tuple:
    """The point `s` metres along a polyline, and the direction of travel there (smoothed at corners)."""
    walked = 0.0
    for i in range(len(path) - 1):
        a, b = Vector(path[i]), Vector(path[i + 1])
        seg = (b - a).length
        if s <= walked + seg or i == len(path) - 2:
            u = (s - walked) / seg
            d = (b - a).normalized()
            # Within 3 cm of a corner the ring turns half way, so rings there do not cross.
            if i > 0 and (s - walked) < 0.03:
                d = (d + (a - Vector(path[i - 1])).normalized()).normalized()
            elif i < len(path) - 2 and (walked + seg - s) < 0.03:
                d = (d + (Vector(path[i + 2]) - b).normalized()).normalized()
            return a + (b - a) * u, d
        walked += seg
    raise ValueError("empty path")


def weights_at(s: float, joints: list, first: str) -> dict:
    """Bone weights at `s` along a tube. `joints` lists (s, bone after it, half width) in order: the
    skin eases from the bone before to the bone after over s +- half width."""
    bone = first
    for at, after, half in joints:
        if s < at - half:
            return {bone: 1.0}
        if s <= at + half:
            w = ease((s - (at - half)) / (2.0 * half))
            return {bone: 1.0 - w, after: w} if 0.0 < w < 1.0 else {after if w >= 1.0 else bone: 1.0}
        bone = after
    return {bone: 1.0}


## Subdivision pulls a coarse ring in a little; the cage rings are this much wider to make up for it.
SHRINK = 1.03


def tube(name: str, path: list, rings: list, joints: list, first: str, seg: int) -> bpy.types.Object:
    """A closed tube along `path` through `rings`, skinned to the bones in `joints`, smoothed."""
    order = list(dict.fromkeys(r.mat for r in rings))
    bm = bmesh.new()
    loops, weights = [], []
    up = Vector((0.0, 1.0, 0.0))
    for r in rings:
        centre, n = along(path, r.s)
        side = up.cross(n).normalized()
        fwd = n.cross(side).normalized()
        centre = centre + fwd * r.dy
        loops.append([bm.verts.new(centre + side * (r.rx * SHRINK * math.cos(2 * math.pi * k / seg))
                                   + fwd * (r.ry * SHRINK * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
        weights.append(weights_at(r.s, joints, first))
    ends = [bm.verts.new(along(path, rings[i].s)[0]) for i in (0, -1)]
    for i in range(len(rings) - 1):
        for k in range(seg):
            a, b = loops[i][k], loops[i][(k + 1) % seg]
            c, d = loops[i + 1][(k + 1) % seg], loops[i + 1][k]
            bm.faces.new((a, b, c, d)).material_index = order.index(rings[i].mat)
    for end, loop, ring in ((ends[0], loops[0], rings[0]), (ends[1], loops[-1], rings[-2])):
        for k in range(seg):
            bm.faces.new((end, loop[(k + 1) % seg], loop[k])).material_index = order.index(ring.mat)
    bm.verts.index_update()
    loop_ids = [[v.index for v in loop] for loop in loops]
    end_ids = [v.index for v in ends]
    ob = make_object(name, bm, order)
    groups = {}
    for ids, w in list(zip(loop_ids, weights)) + [([end_ids[0]], weights[0]), ([end_ids[1]], weights[-1])]:
        for bone, value in w.items():
            if bone not in groups:
                groups[bone] = ob.vertex_groups.new(name=bone)
            groups[bone].add(ids, value, "REPLACE")
    return smooth(ob)


## The torso's joints along its tube (s from TORSO_BASE up): the skin eases between the bones there.
TORSO_JOINTS = [(0.22, "spine", 0.06), (0.38, "chest", 0.07), (0.59, "neck", 0.025), (0.66, "head", 0.02)]


def torso_weights(co) -> dict:
    return weights_at(co.z - TORSO_BASE, TORSO_JOINTS, "hips")


def torso() -> bpy.types.Object:
    """Hips (shorts) to the neck in one tube; the jacket's cream hem hangs over the shorts."""
    # A loose jacket and baggy shorts (wider than the body under them), as kids' clothes hang.
    t = [(0.0, 0.06, 0.05, "shorts", 0.0), (0.02, 0.124, 0.092, "shorts", 0.0),
         (0.06, 0.154, 0.106, "shorts", -0.008), (0.12, 0.16, 0.108, "shorts", -0.01),
         (0.17, 0.155, 0.104, "shorts", -0.004), (0.19, 0.15, 0.1, "trim", 0.0),
         (0.19, 0.162, 0.113, "trim", 0.0), (0.215, 0.161, 0.112, "jacket", 0.0),
         (0.26, 0.156, 0.109, "jacket", 0.004), (0.33, 0.157, 0.111, "jacket", 0.006),
         (0.40, 0.165, 0.117, "jacket", 0.01), (0.47, 0.168, 0.116, "jacket", 0.008),
         (0.53, 0.16, 0.107, "jacket", 0.002), (0.57, 0.133, 0.092, "jacket", -0.004),
         (0.60, 0.085, 0.07, "skin", -0.004), (0.605, 0.054, 0.052, "skin", 0.0),
         (0.66, 0.05, 0.048, "skin", 0.0), (0.70, 0.048, 0.046, "skin", 0.0)]
    rings = [Ring(*r) for r in t]
    return tube("torso", [(0.0, 0.0, TORSO_BASE), (0.0, 0.0, TORSO_BASE + 0.72)], rings, TORSO_JOINTS, "hips", 12)


def leg(s: float, tag: str) -> bpy.types.Object:
    """From inside the shorts to the ankle: thigh, a knee that shows, a calf, a cream sock."""
    top = 0.86
    t = [(0.86, 0.08, "shorts", 0.0), (0.80, 0.094, "shorts", 0.0), (0.69, 0.092, "shorts", 0.0),
         (0.575, 0.088, "shorts", 0.0),
         (0.575, 0.061, "skin", 0.0), (0.53, 0.059, "skin", 0.002), (0.48, 0.054, "skin", 0.006),
         (0.45, 0.051, "skin", 0.004), (0.415, 0.051, "skin", -0.003), (0.37, 0.055, "skin", -0.008),
         (0.31, 0.053, "skin", -0.006), (0.2, 0.037, "skin", 0.0),
         (0.17, 0.036, "sock", 0.0), (0.17, 0.04, "sock", 0.0), (0.12, 0.039, "sock", 0.0),
         (0.1, 0.036, "sock", 0.0)]
    rings = [Ring(top - z, r, r * 1.04, m, dy) for z, r, m, dy in t]
    joints = [(top - HIP_Z, "thigh." + tag, 0.05), (top - KNEE_Z, "shin." + tag, 0.06)]
    x = s * HIP_X
    return tube("leg." + tag, [(x, 0.0, top), (x, 0.0, 0.1)], rings, joints, "hips", 8)


def arm_path(s: float) -> tuple:
    top = mirror((0.12, 0.0, 1.28), s)
    path = [top, mirror(SHOULDER, s), mirror(ELBOW, s), mirror(WRIST, s), mirror((0.207, 0.0, 0.75), s)]
    shoulder = (Vector(SHOULDER) - Vector((0.12, 0.0, 1.28))).length
    elbow = shoulder + (Vector(ELBOW) - Vector(SHOULDER)).length
    wrist = elbow + (Vector(WRIST) - Vector(ELBOW)).length
    return path, shoulder, elbow, wrist


def arm(s: float, tag: str) -> bpy.types.Object:
    """From the top of the shoulder through the elbow to the wrist; the sleeve is rolled up just
    under the elbow, with a cream cuff."""
    path, shoulder, elbow, wrist = arm_path(s)
    # A loose sleeve (wider than the arm in it), rolled to a cuff below the elbow.
    t = [(0.0, 0.032, "jacket"), (0.02, 0.054, "jacket"), (shoulder, 0.06, "jacket"), (shoulder + 0.06, 0.058, "jacket"),
         (shoulder + 0.13, 0.056, "jacket"), (elbow - 0.03, 0.054, "jacket"), (elbow, 0.054, "jacket"),
         (elbow + 0.025, 0.055, "trim"), (elbow + 0.025, 0.059, "trim"), (elbow + 0.05, 0.058, "trim"),
         (elbow + 0.05, 0.041, "skin"), (elbow + 0.09, 0.042, "skin"), (elbow + 0.15, 0.036, "skin"),
         (wrist - 0.02, 0.031, "skin"), (wrist + 0.02, 0.028, "skin")]
    rings = [Ring(a, r, r, m) for a, r, m in t]
    joints = [(shoulder - 0.005, "upper_arm." + tag, 0.04), (elbow, "forearm." + tag, 0.04),
              (wrist, "hand." + tag, 0.015)]
    return tube("arm." + tag, path, rings, joints, "chest", 8)


# ---------------------------------------------------------------- hands and feet

def hand(s: float, tag: str) -> list:
    """A palm, four relaxed fingers that curl towards it (bone fingers.*) and a thumb (thumb.*).
    The arm hangs with the palm facing the thigh (inwards) and the thumb forwards."""
    wx, _wy, wz = WRIST
    palm_c = mirror((wx + 0.003, 0.0, wz - 0.047), s)

    def palm_shape(u):
        # Wider at the knuckles than at the wrist, thinner at the edges.
        width = 0.036 + 0.006 * (1.0 - u.z) / 2.0
        return Vector((u.x * 0.017 * (1.0 - 0.25 * abs(u.y)), u.y * width, u.z * 0.046))

    palm = make_object("palm." + tag, soft_box(palm_c, None, 1, palm_shape), ["skin"])
    parts = [smooth(weigh(palm, "hand." + tag), 1)]
    knuckle_z = wz - 0.088
    for i, (y, length) in enumerate(((0.026, 0.06), (0.009, 0.066), (-0.009, 0.063), (-0.025, 0.052))):
        root = mirror((wx + 0.003, y, knuckle_z + 0.014), s)
        pts = [root]
        d = Vector((0.0, 0.0, -1.0))
        for k, bend in enumerate((12.0, 22.0, 26.0)):
            # Each joint turns the finger further towards the palm (-X on the right hand).
            d = Matrix.Rotation(math.radians(bend * s), 3, "Y") @ d
            pts.append(pts[-1] + d * (length * (0.42, 0.33, 0.25)[k] + (0.014 if k == 0 else 0.0)))
        r = 0.0088 - 0.0008 * abs(i - 1.5)
        rings = [Ring(0.0, r, r, "skin")]
        walked = 0.0
        for a, b in zip(pts, pts[1:]):
            walked += (b - a).length
            rings.append(Ring(walked - 0.004, r * (1.0 - 0.12 * walked / length), r * 0.92, "skin"))
        rings[-1] = Ring(walked, r * 0.8, r * 0.75, "skin")
        parts.append(tube("finger%d.%s" % (i, tag), pts, rings, [(0.014, "fingers." + tag, 0.012)], "hand." + tag, 4))
    base = mirror((wx - 0.008, 0.03, wz - 0.03), s)
    pts = [base, base + mirror((-0.006, 0.018, -0.022), s), base + mirror((-0.012, 0.026, -0.045), s)]
    rings = [Ring(0.0, 0.012, 0.011, "skin"), Ring(0.03, 0.0105, 0.0095, "skin"), Ring(0.052, 0.008, 0.0075, "skin")]
    parts.append(tube("thumb." + tag, pts, rings, [(0.008, "thumb." + tag, 0.008)], "hand." + tag, 5))
    return parts


def shoe(s: float, tag: str) -> list:
    """A rounded kid's trainer: blue upper, cream sole and a cream strap over the instep."""
    x = s * HIP_X

    def upper_shape(u):
        y = -0.082 + (u.y + 1.0) / 2.0 * 0.24  # heel to toe
        toe = ease((y - 0.05) / 0.11)  # 0 at the instep, 1 at the toe
        top = 0.125 - 0.075 * ease(y / 0.15) - 0.01 * ease((-0.03 - y) / 0.05)
        z = 0.016 + (u.z + 1.0) / 2.0 * (top - 0.016)
        half_w = 0.047 - 0.008 * toe - 0.006 * ease((-0.03 - y) / 0.05)
        return Vector((u.x * half_w, y, z))

    upper = make_object("shoe." + tag, soft_box((x, 0.0, 0.0), None, 1, upper_shape), ["shoe"])
    parts = [smooth(weigh(upper, "foot." + tag), 1)]

    def sole_shape(u):
        y = -0.088 + (u.y + 1.0) / 2.0 * 0.252
        toe = ease((y - 0.06) / 0.1)
        return Vector((u.x * (0.051 - 0.008 * toe), y, (u.z + 1.0) / 2.0 * 0.03))

    sole = make_object("sole." + tag, soft_box((x, 0.0, 0.0), None, 1, sole_shape), ["sole"])
    parts.append(smooth(weigh(sole, "foot." + tag), 1))
    bm = bmesh.new()
    pts = [(x + 0.052 * math.cos(a), 0.055 + 0.012 * math.sin(a), 0.074 + 0.03 * math.sin(a))
           for a in (math.radians(d) for d in range(-10, 191, 40))]
    strand(bm, pts, [0.009] * len(pts), 4, flat=0.35, normal_hint=(0.0, 1.0, 0.4))
    parts.append(smooth(weigh(make_object("strap." + tag, bm, ["trim"]), "foot." + tag)))
    return parts


# ---------------------------------------------------------------- head, face, hair, cap

def head() -> bpy.types.Object:
    """A skull that is rounder at the back, with a narrower jaw and a soft chin."""
    hx, hy, hz = HEAD_CENTRE
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
    for v in bm.verts:
        u = v.co.copy()
        below = ease(-u.z / 0.9)
        x = u.x * (1.0 - 0.22 * below)
        y = u.y * (1.0 + 0.08 * ease(-u.y) * ease(u.z + 0.3))
        y += 0.12 * below * ease(u.y) * (1.0 - abs(u.x))  # chin and jaw forward
        z = u.z
        v.co = Vector((hx + x * HEAD_HALF[0] * SHRINK, hy + y * HEAD_HALF[1] * SHRINK, hz + z * HEAD_HALF[2] * SHRINK))
    return smooth(weigh(make_object("head", bm, ["skin"]), "head"))


def on_face(bvh: BVHTree, x: float, z: float) -> tuple:
    """The face's surface at side offset x and height z (a ray forward from inside the head)."""
    return surface(bvh, (x, HEAD_CENTRE[1] - 0.02, z), (0.0, 1.0, 0.0))


## The eyes: their middle (side offset, height from the head's centre) and the white's half
## sizes (wide, tall, deep). Big, clear eyes that read from the game camera, as in the style.
EYE_X = 0.046
EYE_Z = -0.006
EYE_HALF = (0.0235, 0.0255, 0.008)
## Where face() put the nose's tip and the mouth (on the skin), for the paint: the nose is painted
## only (a small shade under its tip and a light dot on it), with no modelled ball.
MARKS = {}


def face(bvh: BVHTree) -> list:
    """Drawn-style eyes (a big white, a tall hazel-green iris darker at the top, a pupil, two catch
    lights, a bold dark upper lid line that runs past the outer corner and flicks up, a short lower
    lid stroke), short simple brows in the hair's colour, ears and a small closed smile. The nose is
    painted, not modelled (MARKS)."""
    hx, hy, hz = HEAD_CENTRE
    bm = bmesh.new()
    mats = ["white", "iris", "dark", "hair", "mouth", "skin"]
    for s in (-1.0, 1.0):
        p, n = on_face(bvh, EYE_X * s, hz + EYE_Z)
        n = (n + Vector((0.0, 0.25, 0.0))).normalized()
        side = Vector((0.0, 0.0, 1.0)).cross(n).normalized()
        up = n.cross(side)
        # White and iris get 16 sides: their outlines are drawn lines in a close-up.
        _merge(bm, ellipsoid(oriented(p - n * 0.0035, EYE_HALF, n), 16, 8, 0))
        # `side` points to the tamer's left (-X) on both eyes, so `out` points away from the nose;
        # the irises look a touch inwards and sit a little high, under the lid line.
        out = side * -s
        look = p - out * 0.0012 + up * 0.0008
        _merge(bm, ellipsoid(oriented(look + n * 0.0028, (0.0138, 0.0192, 0.0038), n), 16, 8, 1))
        # Each layer's front sits at least 1.5 mm over the one below, so none flickers through.
        _merge(bm, ellipsoid(oriented(look + n * 0.0058 + up * 0.0004, (0.0064, 0.0094, 0.0022), n), 10, 6, 2))
        # Catch lights from the same side on both eyes: a big one high, a small one low.
        _merge(bm, ellipsoid(oriented(look + n * 0.0076 + up * 0.0072 + side * 0.0042, (0.0034, 0.0032, 0.0018), n), 6, 4, 0))
        _merge(bm, ellipsoid(oriented(look + n * 0.0072 - up * 0.0085 - side * 0.0038, (0.0015,) * 3, n), 6, 4, 0))
        # The upper lid line: bold and dark over the top of the eye, thickest towards the outer
        # corner, running past it and flicking up a little (a = 1).
        top = EYE_HALF[1] * 0.93
        lash = [p + out * (0.026 * a) + up * (top * (1.0 - 0.36 * a * a) + 0.0014 + 0.004 * max(0.0, a - 0.7) / 0.3)
                + n * (0.0016 - 0.0052 * a * a) for a in (-0.95, -0.6, -0.2, 0.2, 0.6, 1.0, 1.18)]
        strand(bm, lash, [0.0016, 0.0034, 0.0041, 0.0045, 0.0048, 0.0038, 0.0012], 5, flat=0.5, normal_hint=up, mat=2)
        lid = [p + out * (0.014 * a + 0.006) - up * (top * (1.0 - 0.32 * a * a) + 0.0006) + n * (0.0008 - 0.003 * a * a)
               for a in (-0.4, 0.2, 0.7, 1.05)]
        strand(bm, lid, [0.0005, 0.0009, 0.001, 0.0005], 4, flat=0.6, normal_hint=up, mat=4)
        brow = []
        for a in (-1.0, -0.33, 0.33, 1.0):
            bp, bn = on_face(bvh, (EYE_X + 0.004 + 0.019 * a) * s, hz + 0.051 + 0.004 * (1.0 - a * a) - 0.003 * a)
            brow.append(bp + bn * 0.0016)
        strand(bm, brow, [0.0022, 0.0032, 0.003, 0.0014], 5, flat=0.45, normal_hint=(0.0, 1.0, 0.3), mat=3)
        ear = Matrix.Rotation(math.radians(-14.0 * s), 4, "Z")
        _merge(bm, ellipsoid(Matrix.Translation((0.107 * s, hy - 0.004, hz - 0.016)) @ ear
                             @ Matrix.Diagonal((0.017, 0.026, 0.035, 1.0)), 10, 8, 5))
    MARKS["nose"] = on_face(bvh, 0.0, hz - 0.04)[0]
    mouth = []
    for a in (-1.0, -0.5, 0.0, 0.5, 1.0):
        mp, mn = on_face(bvh, 0.011 * a, hz - 0.072 + 0.0026 * a * a)
        mouth.append(mp + mn * 0.0004)
    MARKS["mouth"] = mouth[2]
    strand(bm, mouth, [0.0009, 0.0016, 0.0018, 0.0016, 0.0009], 5, flat=0.55, normal_hint=(0.0, 1.0, 0.0), mat=4)
    ob = weigh(make_object("face", bm, mats), "head")
    return [ob]


def _merge(into: bmesh.types.BMesh, part: bmesh.types.BMesh) -> None:
    """Copies `part` (with its face materials) into `into` and frees it."""
    me = bpy.data.meshes.new("tmp")
    part.to_mesh(me)
    part.free()
    into.from_mesh(me)
    bpy.data.meshes.remove(me)


def lock(bm: bmesh.types.BMesh, root, d, length: float, r: float, curl, flat: float, hint) -> None:
    """One pointed lock of hair from `root` along `d`, its tip curling towards `curl` (a vector added
    more and more towards the tip), flattened along `hint` (the scalp's normal)."""
    d = Vector(d).normalized()
    curl = Vector(curl)
    pts = [Vector(root) + d * (length * t) + curl * (length * t * t) for t in (0.0, 0.35, 0.7, 1.0)]
    strand(bm, pts, [r, r * 0.86, r * 0.52, r * 0.1], 4, flat=flat, normal_hint=hint)


def hair(bvh: BVHTree) -> list:
    """A cap of hair over the skull down to a hairline (forehead, over the ears, the nape), and
    chunky, pointed, slightly curling locks where the cap lets hair show: a swept fringe under the
    peak, tufts pushed out over the ears by the cap's band, two locks each side framing the face
    down to the jaw, and a row at the nape. The bake paints strands and a sheen along every lock."""
    hx, hy, hz = HEAD_CENTRE
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.0)
    # A little wider than the skull all round (smoothing pulls it in), so it shows over the forehead.
    bmesh.ops.transform(bm, verts=bm.verts, matrix=Matrix.Translation((hx, hy - 0.004, hz + 0.007))
                        @ Matrix.Diagonal((HEAD_HALF[0] * 1.09, HEAD_HALF[1] * 1.09, HEAD_HALF[2] * 1.05, 1.0)))
    # The hairline: a plane from low on the forehead (under the fringe) through just above the ears
    # down to the nape; only what lies above it stays.
    normal = Vector((0.0, 0.36, -1.0)).normalized()
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                 plane_co=(0.0, hy + 0.125, hz + 0.035), plane_no=normal, clear_outer=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)], sides=0)
    shell = smooth(weigh(make_object("hair", bm, ["hair"]), "head"))
    bm = bmesh.new()
    centre = Vector(HEAD_CENTRE)
    # The fringe: five chunky locks under the peak, swept a little to the kid's left, the middle
    # ones longest, pointed tips over the brows.
    for i, x in enumerate((-0.06, -0.031, -0.002, 0.027, 0.056)):
        p, n = on_face(bvh, x, hz + 0.068)
        length = (0.05, 0.062, 0.066, 0.058, 0.046)[i]
        lock(bm, p + n * 0.009, Vector((-0.3, 0.42, -1.0)), length, 0.024, Vector((-0.08, 0.12, 0.0)), 0.36, n)
    for s in (-1.0, 1.0):
        # A tuft pushed out over the ear by the cap's band, curling up at the tip.
        root = Vector((0.104 * s, hy - 0.03, hz + 0.046))
        lock(bm, root, Vector((0.75 * s, -0.25, -0.55)), 0.054, 0.026, Vector((0.05 * s, 0.0, 0.18)), 0.5,
             root - centre)
        # The locks that frame the face: one in front of the ear down to the jaw, curving in a
        # little at its tip, and a shorter one just behind it.
        root = Vector((0.098 * s, hy + 0.05, hz + 0.034))
        lock(bm, root, Vector((0.1 * s, 0.2, -1.0)), 0.088, 0.022, Vector((-0.07 * s, 0.1, 0.0)), 0.4, root - centre)
        root = Vector((0.106 * s, hy + 0.018, hz + 0.036))
        lock(bm, root, Vector((0.2 * s, 0.05, -1.0)), 0.07, 0.02, Vector((-0.03 * s, 0.06, 0.0)), 0.42, root - centre)
    # The nape: a row of locks, the outer ones flicking outwards.
    for x in (-0.055, 0.0, 0.055):
        root = Vector((x, hy - 0.1, hz - 0.02 + 0.012 * abs(x) / 0.066))
        lock(bm, root, Vector((0.25 * x / 0.066, -0.4, -1.0)), 0.056, 0.024,
             Vector((0.25 * x / 0.066, -0.15, 0.06)), 0.45, root - centre)
    tufts = smooth(weigh(make_object("hair_locks", bm, ["hair"]), "head"))
    return [shell, tufts]


def cap() -> list:
    """A soft cap: crown over the hair, sitting a little lower at the back, a curved peak, a button."""
    hx, hy, hz = HEAD_CENTRE
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
    bmesh.ops.transform(bm, verts=bm.verts, matrix=Matrix.Translation((hx, hy - 0.008, hz + 0.016))
                        @ Matrix.Diagonal((HEAD_HALF[0] * 1.12, HEAD_HALF[1] * 1.1, HEAD_HALF[2] * 1.06, 1.0)))
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                 plane_co=(0.0, hy, hz + 0.05), plane_no=Vector((0.0, -0.22, 1.0)).normalized(),
                                 clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)], sides=0)
    crown = smooth(weigh(make_object("cap", bm, ["cap"]), "cap"))
    # The peak: a curved band in front, sloping down, built as a thin solid. Its inner edge starts
    # 4 mm inside the crown's rim (found on the crown's ellipsoid at the rim's height).
    centre = Vector((hx, hy - 0.008, hz + 0.016))
    half = Vector((HEAD_HALF[0] * 1.12, HEAD_HALF[1] * 1.1, HEAD_HALF[2] * 1.06))
    bm = bmesh.new()
    grid = []
    for i in range(9):
        a = math.radians(-70.0 + 140.0 * i / 8)
        d = Vector((math.sin(a), math.cos(a), 0.0))
        z = hz + 0.05 + 0.22 * HEAD_HALF[1] * 1.1 * math.cos(a) - 0.006
        left = max(0.05, 1.0 - ((z - centre.z) / half.z) ** 2)
        rim = math.sqrt(left / ((d.x / half.x) ** 2 + (d.y / half.y) ** 2)) - 0.004
        row = []
        for out in (0.0, 0.035, 0.072):
            reach = out * (0.3 + 0.7 * math.cos(a) ** 2)
            p = centre + d * (rim + reach)
            row.append(bm.verts.new((p.x, p.y, z - 0.3 * reach)))
        grid.append(row)
    faces = [bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
             for i in range(8) for j in range(2)]
    bmesh.ops.solidify(bm, geom=faces, thickness=0.009)
    peak = smooth(weigh(make_object("cap_peak", bm, ["cap"]), "cap"))
    button = ellipsoid(Matrix.Translation((hx, hy - 0.006, hz + HEAD_HALF[2] * 1.06 + 0.018)) @ Matrix.Diagonal((0.012, 0.012, 0.008, 1.0)), 8, 6)
    knob = weigh(make_object("cap_button", button, ["cap"]), "cap")
    return [crown, peak, knob]


# ---------------------------------------------------------------- backpack and straps

PACK_CENTRE = (0.0, -0.179, 1.06)


def backpack() -> list:
    """A soft mustard backpack with a flap, a front pocket and a buckle (bone `pack`)."""
    cx, cy, cz = PACK_CENTRE
    body = make_object("pack", soft_box(PACK_CENTRE, (0.12, 0.06, 0.15), 1), ["pack"])
    flap = make_object("pack_flap", soft_box((cx, cy - 0.006, cz + 0.105), (0.124, 0.064, 0.05), 1), ["pack"])
    pocket = make_object("pack_pocket", soft_box((cx, cy - 0.06, cz - 0.05), (0.082, 0.022, 0.06), 1), ["strap"])
    buckle = make_object("pack_buckle", soft_box((cx, cy - 0.072, cz + 0.06), (0.022, 0.008, 0.03), 0), ["trim"])
    return [smooth(weigh(o, "pack"), 1) for o in (body, flap, pocket, buckle)]


def straps(bvh: BVHTree) -> list:
    """Two straps from the backpack over the shoulders and down the chest, lying on the jacket."""
    bm = bmesh.new()
    ids = []
    for s in (-1.0, 1.0):
        pts = []
        for deg in range(-30, 196, 28):
            a = math.radians(deg)
            p, n = surface(bvh, (0.092 * s, 0.0, 1.14), (0.0, math.cos(a), math.sin(a)))
            pts.append(p + n * 0.007)
        before = len(bm.verts)
        strand(bm, pts, [0.021] * len(pts), 4, flat=0.28, normal_hint=(0.0, 1.0, 0.0), mat=0)
        ids.append((before, len(bm.verts)))
    ob = make_object("straps", bm, ["strap"])

    def strap_weights(co) -> dict:
        # The part behind the shoulders eases onto the backpack's bone.
        w = torso_weights(co)
        if co.y < -0.09:
            share = ease((-co.y - 0.09) / 0.04)
            w = {bone: v * (1.0 - share) for bone, v in w.items()}
            w["pack"] = w.get("pack", 0.0) + share
        return {b: v for b, v in w.items() if v > 0.0}

    return [smooth(weigh(ob, strap_weights))]


def jacket_details(bvh: BVHTree) -> list:
    """A cream rolled collar round the neck and a zip down the front."""
    bm = bmesh.new()
    collar = [(0.073 * math.cos(a), 0.066 * math.sin(a) - 0.004, 1.298 + 0.006 * math.sin(a))
              for a in (2 * math.pi * i / 12 for i in range(12))]
    strand(bm, collar, [0.016] * 12, 4, flat=0.8, normal_hint=(0.0, 0.0, 1.0), closed=True)
    zip_pts = []
    for z in (1.27, 1.2, 1.12, 1.04, 0.96, 0.905):
        p, n = surface(bvh, (0.0, 0.0, z), (0.0, 1.0, 0.0))
        zip_pts.append(p + n * 0.0035)
    strand(bm, zip_pts, [0.006] * len(zip_pts), 4, flat=0.4, normal_hint=(0.0, 1.0, 0.0))
    return [smooth(weigh(make_object("collar_zip", bm, ["trim"]), torso_weights))]


# ---------------------------------------------------------------- the whole kid

def build_parts() -> list:
    """Every part of the kid, smoothed and weighted to its bones."""
    parts = []
    body = torso()
    parts.append(body)
    head_ob = head()
    parts.append(head_ob)
    head_bvh = bvh_of(head_ob)
    parts += face(head_bvh)
    parts += hair(head_bvh)
    parts += cap()
    torso_bvh = bvh_of(body)
    parts += jacket_details(torso_bvh)
    parts += straps(torso_bvh)
    parts += backpack()
    for s, tag in ((-1.0, "L"), (1.0, "R")):
        parts.append(arm(s, tag))
        parts.append(leg(s, tag))
        parts += hand(s, tag)
        parts += shoe(s, tag)
    return parts


def join(parts: list, name: str) -> bpy.types.Object:
    """Joins the parts into one mesh, printing each part's triangles (for the budget)."""
    count = {}
    for o in parts:
        key = o.name.split(".")[0].rstrip("0123456789")
        count[key] = count.get(key, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print("TAMER parts: " + ", ".join("%s %d" % kv for kv in sorted(count.items(), key=lambda kv: -kv[1])))
    for o in bpy.context.view_layer.objects:
        o.select_set(o in parts)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    return ob


## The face's shading normals come from this smooth egg (half sizes, metres, about the head's
## centre) instead of the modelled skull, so the toon light's shade falls across the face in one
## clean drawn shape (no shade line along the jaw or the cheek's small bumps).
FACE_EGG = (0.112, 0.118, 0.13)


def face_normals(ob: bpy.types.Object) -> int:
    """Gives the face's skin (the head's front, between the ears) the smooth egg's normals as custom
    normals, easing back to the modelled ones towards the sides and under the chin. Returns how many
    points it changed."""
    me = ob.data
    head = ob.vertex_groups["head"].index
    skin = me.materials.find("skin")
    on_skin = set()
    for poly in me.polygons:
        if poly.material_index == skin:
            on_skin.update(poly.vertices)
    centre = Vector(HEAD_CENTRE)
    normals = []
    changed = 0
    for v in me.vertices:
        n = v.normal.copy()
        if v.index in on_skin and any(g.group == head and g.weight > 0.99 for g in v.groups):
            d = v.co - centre
            # Front of the head, not the ears, not under the chin.
            w = ease((d.y + 0.02) / 0.07) * ease((0.088 - abs(d.x)) / 0.02) * ease((d.z + 0.125) / 0.03)
            if w > 0.0:
                egg = Vector((d.x / FACE_EGG[0] ** 2, d.y / FACE_EGG[1] ** 2, d.z / FACE_EGG[2] ** 2)).normalized()
                n = n.lerp(egg, w).normalized()
                changed += 1
        normals.append(n)
    me.normals_split_custom_set_from_vertices(normals)
    return changed


# ---------------------------------------------------------------- unwrap and paint bake

## The face, hair and cap get this many times the texture detail of the rest (they are looked at most).
HEAD_DETAIL = 2.0


def unwrap(ob: bpy.types.Object) -> None:
    """One unwrap for the whole body, the head's islands scaled up before packing."""
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    head_groups = {g.index for g in ob.vertex_groups if g.name in ("head", "cap")}
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    deform = bm.verts.layers.deform.active
    uv = bm.loops.layers.uv.active
    for f in bm.faces:
        if all(sum(w for g, w in v[deform].items() if g in head_groups) > 0.99 for v in f.verts):
            for loop in f.loops:
                loop[uv].uv *= HEAD_DETAIL
    bm.to_mesh(ob.data)
    bm.free()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.004, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


## Where cloth bunches into folds (centre, radius in metres): elbows, armpits, the jacket's waist
## over its hem, the shorts at the hips and crotch, and their hems.
JACKET_FOLDS = [(mirror(ELBOW, s), 0.075) for s in (-1.0, 1.0)] + \
    [(mirror((0.15, 0.0, 1.17), s), 0.07) for s in (-1.0, 1.0)] + [((0.0, 0.0, 0.93), 0.14)]
SHORTS_FOLDS = [((0.0, 0.05, 0.74), 0.1), ((0.0, -0.05, 0.76), 0.1)] + \
    [(mirror((HIP_X + 0.04, 0.0, 0.62), s), 0.08) for s in (-1.0, 1.0)]
## The nose's painted shade and light.
NOSE_SHADE = (0.56, 0.24, 0.15)
## The nose's shade as a short stroke of soft spots (offset from the tip, radius, strength): under
## the tip, and up the side away from the sun.
NOSE_STROKE = [((-0.002, -0.003, -0.0065), 0.0045, 0.55), ((0.0025, -0.003, -0.0062), 0.005, 0.7),
               ((0.0065, -0.003, -0.0045), 0.0045, 0.6), ((0.0072, -0.003, 0.002), 0.0035, 0.35)]
NOSE_LIGHT = (0.98, 0.7, 0.55)
## The eye's height (for the lid shade on the white and the iris).
EYE_HEIGHT = HEAD_CENTRE[2] + EYE_Z


class Painter:
    """Builds one colour's bake shader: colour, mottling, blush, garment colour change, relief
    (folds, seams, weave, strands), light from above, crease shade; or (build_normal) just the relief
    as a bumped surface, for the normal map."""

    def __init__(self, mat: bpy.types.Material) -> None:
        self.tree = mat.node_tree
        self.tree.nodes.clear()
        self.pos = self.node("ShaderNodeTexCoord").outputs["Object"]
        self.normal = self.node("ShaderNodeNewGeometry").outputs["Normal"]
        xyz = self.node("ShaderNodeSeparateXYZ")
        self.link(self.pos, xyz.inputs[0])
        self.x, self.y, self.z = xyz.outputs["X"], xyz.outputs["Y"], xyz.outputs["Z"]

    def node(self, kind: str, **props):
        n = self.tree.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b) -> None:
        self.tree.links.new(a, b)

    def math(self, op: str, a, b=None):
        n = self.node("ShaderNodeMath", operation=op)
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                self.link(x, n.inputs[i])
        return n.outputs[0]

    def mix(self, a, b, fac, mode: str = "MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=mode, clamp_result=True)
        if isinstance(fac, (int, float)):
            n.inputs["Factor"].default_value = fac
        else:
            self.link(fac, n.inputs["Factor"])
        for sock, x in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(x, (tuple, list)):
                sock.default_value = (*x, 1.0)
            else:
                self.link(x, sock)
        return n.outputs[2]

    def grey(self, v):
        n = self.node("ShaderNodeCombineColor")
        for i in range(3):
            self.link(v, n.inputs[i])
        return n.outputs[0]

    def noise(self, size: float, stretch=(1.0, 1.0, 1.0), detail: float = 3.0):
        scale = self.node("ShaderNodeVectorMath", operation="MULTIPLY")
        self.link(self.pos, scale.inputs[0])
        scale.inputs[1].default_value = tuple(st / size for st in stretch)
        n = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Detail"].default_value = detail
        n.inputs["Distortion"].default_value = 0.4
        self.link(scale.outputs[0], n.inputs["Vector"])
        return self.math("SUBTRACT", n.outputs["Fac"], 0.5)

    def shade(self, colour, v):
        """Multiplies the colour by 1 + v (a value socket)."""
        return self.mix(colour, self.grey(self.math("ADD", 1.0, v)), 1.0, "MULTIPLY")

    def ramp(self, v, start: float, end: float):
        """0 at `start`, 1 at `end`, eased between (either way round)."""
        r = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self.link(v, r.inputs["Value"])
        r.inputs["From Min"].default_value = start
        r.inputs["From Max"].default_value = end
        return r.outputs["Result"]

    def near(self, centre, radius: float):
        """1 at `centre`, easing to 0 at `radius` metres from it."""
        d = self.node("ShaderNodeVectorMath", operation="DISTANCE")
        self.link(self.pos, d.inputs[0])
        d.inputs[1].default_value = tuple(centre)
        return self.ramp(d.outputs["Value"], radius, 0.0)

    def zones(self, spots: list):
        """The largest of near(centre, radius) over `spots`."""
        out = None
        for centre, radius in spots:
            m = self.near(centre, radius)
            out = m if out is None else self.math("MAXIMUM", out, m)
        return out

    def waves(self, scale: float, direction: str = "Z", distortion: float = 6.0):
        """Soft wavy bands round the body (cloth folds), -0.5 to 0.5."""
        w = self.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction=direction, wave_profile="SIN")
        self.link(self.pos, w.inputs["Vector"])
        w.inputs["Scale"].default_value = scale
        w.inputs["Distortion"].default_value = distortion
        w.inputs["Detail"].default_value = 2.0
        w.inputs["Detail Scale"].default_value = 1.5
        return self.math("SUBTRACT", w.outputs["Fac"], 0.5)

    def line(self, v, width: float):
        """1 along v = 0 (a seam), fading out `width` metres either side."""
        return self.ramp(self.math("ABSOLUTE", v), width, 0.0)

    def height(self, name: str):
        """The relief of colour `name` as a height around 0 (metres-free, roughly -0.5 to 0.5):
        - jacket: fine weave, folds bunched at the elbows, armpits and waist, side seams;
        - shorts: weave, folds at the hips, crotch and hems, side seams down the legs;
        - rib: ribbing on cuffs, collar and socks; canvas: a coarse weave (backpack, straps);
        - cap: six panels with seams meeting at the button, weave;
        - shoe: a stitched line round the upper above the sole, a fine mesh;
        - hair: strands running down each lock.
        None for a colour with no relief."""
        kind = PAINT[name].get("relief")
        if kind is None:
            return None
        weave = self.math("MULTIPLY", self.noise(0.0025, detail=1.0), 0.25)
        if kind in ("jacket", "shorts"):
            spots, scale = (JACKET_FOLDS, 14.0) if kind == "jacket" else (SHORTS_FOLDS, 12.0)
            # Faint everywhere, deep where the cloth bunches.
            folds = self.math("MULTIPLY", self.waves(scale), self.math("ADD", 0.07, self.math("MULTIPLY", self.zones(spots), 1.3)))
            # Side seams: where the garment's side turns from front to back (y = 0, out at the sides).
            side = self.ramp(self.math("ABSOLUTE", self.x), 0.09 if kind == "jacket" else 0.1, 0.12 if kind == "jacket" else 0.13)
            seam = self.math("MULTIPLY", self.line(self.y, 0.004), side)
            return self.math("SUBTRACT", self.math("ADD", folds, weave), self.math("MULTIPLY", seam, 0.7))
        if kind == "rib":
            return self.math("ADD", self.math("MULTIPLY", self.waves(55.0, "X", 0.5), 0.6), weave)
        if kind == "canvas":
            return self.math("MULTIPLY", self.noise(0.004, detail=1.0), 0.6)
        if kind == "cap":
            hx, hy, hz = HEAD_CENTRE
            angle = self.math("ARCTAN2", self.math("SUBTRACT", self.x, hx), self.math("SUBTRACT", self.y, hy))
            panels = self.math("ABSOLUTE", self.math("SINE", self.math("MULTIPLY", angle, 3.0)))
            crown = self.ramp(self.z, hz + 0.06, hz + 0.09)
            seam = self.math("MULTIPLY", self.ramp(panels, 0.06, 0.0), crown)
            return self.math("SUBTRACT", weave, self.math("MULTIPLY", seam, 0.8))
        if kind == "shoe":
            stitch = self.line(self.math("SUBTRACT", self.z, 0.036), 0.0025)
            return self.math("SUBTRACT", self.math("MULTIPLY", self.noise(0.002, detail=1.0), 0.4), self.math("MULTIPLY", stitch, 0.6))
        if kind == "hair":
            return self.math("MULTIPLY", self.noise(0.012, (4.0, 4.0, 0.35), 2.0), 1.2)
        raise ValueError("no relief called %s" % kind)

    def build(self, name: str, image: bpy.types.Image) -> None:
        spec = PAINT[name]
        c = COLOURS[name]
        stretch = spec.get("stretch", (1.0, 1.0, 1.0))
        colour = self.shade(c, self.math("MULTIPLY", self.noise(spec["size"], stretch), 2.0 * spec["var"]))
        colour = self.shade(colour, self.math("MULTIPLY", self.noise(spec["size"] * 0.25, stretch, 2.0), spec["var"]))
        if "grad" in spec:
            # Lighter towards the shoulders and the front, darker low and at the back.
            middle, up, forward = spec["grad"]
            colour = self.shade(colour, self.math("ADD", self.math("MULTIPLY", self.math("SUBTRACT", self.z, middle), up),
                                                  self.math("MULTIPLY", self.y, forward)))
        relief = self.height(name)
        if relief is not None:
            colour = self.shade(colour, self.math("MULTIPLY", relief, spec["fold_paint"]))
        if name == "skin":
            for centre, radius, amount in BLUSH:
                colour = self.mix(colour, COLOURS["blush"], self.math("MULTIPLY", self.near(centre, radius), amount))
            # The nose, drawn rather than modelled: a small warm shade under its tip, to one side,
            # and a soft light dot on the tip.
            tip = MARKS["nose"]
            for offset, radius, amount in NOSE_STROKE:
                colour = self.mix(colour, NOSE_SHADE, self.math("MULTIPLY", self.near(tip + Vector(offset), radius), amount))
            colour = self.mix(colour, NOSE_LIGHT, self.math("MULTIPLY", self.near(tip + Vector((-0.002, 0.002, 0.003)), 0.004), 0.35))
        if "glow" in spec:
            # Light gathers in the lower half of the iris, as in a drawn eye.
            colour = self.mix(colour, tuple(min(1.0, c * 3.2) for c in COLOURS[name]),
                              self.math("MULTIPLY", self.ramp(self.z, EYE_HEIGHT - 0.002, EYE_HEIGHT - 0.016), spec["glow"]))
        if "sheen" in spec:
            # A painted sheen: a clean lighter stripe along each lock where it faces up and out to
            # the light (spotted noise here reads as dirt, not shine).
            facing = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
            self.link(self.normal, facing.inputs[0])
            facing.inputs[1].default_value = Vector((0.0, 0.55, 0.84)).normalized()
            band = self.ramp(facing.outputs["Value"], 0.66, 0.9)
            colour = self.mix(colour, COLOURS["hair_light"], self.math("MULTIPLY", band, spec["sheen"]))
        if "fall" in spec:
            # The lid's shade over the top of the eye.
            colour = self.shade(colour, self.math("MULTIPLY", self.ramp(self.z, EYE_HEIGHT - 0.004, EYE_HEIGHT + 0.016),
                                                  -spec["fall_amount"]))
        if spec["top"]:
            nz = self.node("ShaderNodeSeparateXYZ")
            self.link(self.normal, nz.inputs[0])
            colour = self.shade(colour, self.math("MULTIPLY", nz.outputs["Z"], spec["top"]))
        if spec["ao"]:
            ao = self.node("ShaderNodeAmbientOcclusion", samples=16, only_local=True)
            ao.inputs["Distance"].default_value = 0.06
            if "ao_tint" in spec:
                # Warm shade: skin goes rosy in its creases, never grey.
                shade = self.mix(spec["ao_tint"], (1.0, 1.0, 1.0), ao.outputs["AO"])
                soft = self.mix((1.0, 1.0, 1.0), shade, spec["ao"])
            else:
                soft = self.grey(self.math("ADD", 1.0 - spec["ao"], self.math("MULTIPLY", ao.outputs["AO"], spec["ao"])))
            colour = self.mix(colour, soft, 1.0, "MULTIPLY")
        emit = self.node("ShaderNodeEmission")
        self.link(colour, emit.inputs["Color"])
        out = self.node("ShaderNodeOutputMaterial")
        self.link(emit.outputs[0], out.inputs["Surface"])
        tex = self.node("ShaderNodeTexImage")
        tex.image = image
        self.tree.nodes.active = tex

    def build_normal(self, name: str, image: bpy.types.Image) -> None:
        """A plain surface bumped by the colour's relief (flat where it has none), for the normal bake."""
        bsdf = self.node("ShaderNodeBsdfPrincipled")
        relief = self.height(name)
        if relief is not None:
            bump = self.node("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 1.0
            bump.inputs["Distance"].default_value = PAINT[name]["depth"]
            self.link(relief, bump.inputs["Height"])
            self.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
        out = self.node("ShaderNodeOutputMaterial")
        self.link(bsdf.outputs[0], out.inputs["Surface"])
        tex = self.node("ShaderNodeTexImage")
        tex.image = image
        self.tree.nodes.active = tex


def _bake(ob: bpy.types.Object, kind: str) -> None:
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    result = bpy.ops.object.bake(type=kind)
    if result != {"FINISHED"}:
        raise RuntimeError("%s bake failed: %s" % (kind.lower(), result))


def _save(image: bpy.types.Image, blend_dir: str) -> None:
    import os
    os.makedirs(blend_dir, exist_ok=True)
    image.filepath_raw = os.path.join(os.path.abspath(blend_dir), image.name + ".png")
    image.file_format = "PNG"
    image.save()


def bake_paint(ob: bpy.types.Object, name: str, size: int, blend_dir: str, painter=None, margin: int = 8) -> bpy.types.Material:
    """Bakes every colour's paint into one texture `<name>-colour` and its relief (cloth folds,
    seams, weave, hair strands) into one normal map `<name>-normal`, then gives the body one
    material with both: soft and matte, like painted cloth and skin. `painter` is the class that
    makes each colour's shader (Painter; the tamer has its own, tamer_hero.KidPainter); `margin`: how many pixels its
    paint runs on past each piece, so the smaller copies drawn from afar do not mix in what lies next to it."""
    painter = painter or Painter
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.bake.margin = margin
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_selected_to_active = False
    image = bpy.data.images.new(name + "-colour", size, size, alpha=False)
    for mat in ob.data.materials:
        painter(mat).build(mat.name, image)
    scene.cycles.samples = 16
    _bake(ob, "EMIT")
    _save(image, blend_dir)
    normal = bpy.data.images.new(name + "-normal", size, size, alpha=False)
    normal.colorspace_settings.name = "Non-Color"
    for mat in ob.data.materials:
        painter(mat).build_normal(mat.name, normal)
    scene.cycles.samples = 4
    scene.render.bake.normal_space = "TANGENT"
    _bake(ob, "NORMAL")
    _save(normal, blend_dir)
    old = list(ob.data.materials)
    body = bpy.data.materials.new("M_Tamer")
    body.use_nodes = True  # always on in Blender 5, needed before
    body.use_backface_culling = True
    bsdf = next(n for n in body.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Specular IOR Level"].default_value = 0.2
    tex = body.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    body.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    ntex = body.node_tree.nodes.new("ShaderNodeTexImage")
    ntex.image = normal
    nmap = body.node_tree.nodes.new("ShaderNodeNormalMap")
    body.node_tree.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    body.node_tree.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    ob.data.materials.clear()
    ob.data.materials.append(body)
    for poly in ob.data.polygons:
        poly.material_index = 0
    for mat in old:
        bpy.data.materials.remove(mat)
    return body
