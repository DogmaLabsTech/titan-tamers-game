"""The tamer's own model for build_tamer.py: the kid's clothes, face, hair, cap and pack, painted into
one texture. (The healer, the gym leaders and the shopkeeper still grow from tamer_body.py; this
module takes the measures and the small mesh tools from there and leaves it as it is.)

Style: docs/art-style.md. Blender axes: x is the tamer's right, y forward, z up; feet on z = 0.

How it is made:
1. Clothes are single cages, not overlapping tubes: the jacket is one skin from the hem to the
   collar whose sleeves grow out of its armholes (Cage), the shorts one skin that splits into two
   legs, the trainers are drawn from the sole's outline up to the ankle. A Subdivision Surface
   rounds them; hems, cuffs and the collar have a real edge with a thickness.
2. The head is a sphere shaped by hand-written bumps (cheeks, brow, eye hollows, nose, lips, chin).
   The eyes are one curved patch each, painted (iris, pupil, lights), so nothing can flicker. Two
   mesh shapes (SHAPES) move the drawn features, no bones, so the budget's 24 hold: `blink` squashes
   the eye and its lashes down onto one soft line, `effort` is the throw's face.
3. Hair is locks with a ridge, laid on the head; what reaches into the cap is held under it
   (under_cap), so no root shows through.
4. Paint (KidPainter): each colour gets soft brush patches, a coloured shade in its creases, light
   edges where the cloth turns, hand-placed folds (FOLDS: short strokes at the elbows, armpits,
   waist and crotch), seams, pockets, piping, the crest and the prints. The folds and seams are
   also in the normal map; the weave is not (its grain tears the toon light's edge).
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import tamer_body as base
from tamer_body import (ELBOW, HEAD_CENTRE, HEAD_HALF, HIP_X, HIP_Z, KNEE_Z, WRIST, Painter, bvh_of, ease, ellipsoid, mirror, oriented, soft_box, surface, weigh)

HX, HY, HZ = HEAD_CENTRE

# ---------------------------------------------------------------- palette


def hexc(code: str) -> tuple:
    """A sRGB hex colour as linear RGB."""
    out = []
    for i in (0, 2, 4):
        c = int(code[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


COLOURS = {name: hexc(code) for name, code in {
    "skin": "e9ae86", "blush": "e58670", "skin_shade": "c07a5c", "skin_light": "f8c89a",
    "jacket": "db7b3e", "yoke": "a9492e", "trim": "f0e4cb", "tee": "3a6377",
    "cap": "b63a33", "cap_under": "702428",
    "shorts": "4a5a80", "sock": "f0e8d8", "sock_band": "d9632b",
    "shoe": "3a7cb4", "shoe_dark": "2a5680", "sole": "eee4d0", "lace": "fbf5e8",
    "hair": "4c2d1d", "hair_light": "9c6840", "hair_dark": "2e1a11",
    "pack": "d8a74c", "leather": "7f4a2b", "roll": "4a8b84", "roll_end": "e9d9b4", "metal": "e2b64c", "bottle": "8fc3cf",
    "eye": "f4efe6", "iris": "3f8f63", "dark": "2a1712", "brow": "3f2417", "lip": "b0523f",
    "ball": "3f7fe0",
}.items()}

SHADE = (0.60, 0.44, 0.50)
"""What a crease multiplies the paint by at full depth: a warm plum, never grey."""

PAINT = {
    "skin": {"var": 0.03, "size": 0.09, "ao": 0.6, "ao_tint": (0.84, 0.50, 0.42), "top": 0.03},
    "jacket": {"var": 0.06, "size": 0.09, "ao": 0.75, "top": 0.07, "grad": (1.1, 0.45, 0.35), "edge": 0.16,
               "relief": "jacket", "depth": 0.0010, "fold_paint": 0.6},
    "tee": {"var": 0.04, "size": 0.05, "ao": 0.6, "top": 0.05},
    "trim": {"var": 0.03, "size": 0.05, "ao": 0.6, "top": 0.04, "relief": "rib", "depth": 0.0016, "fold_paint": 0.35, "edge": 0.06},
    "cap": {"var": 0.05, "size": 0.07, "ao": 0.6, "top": 0.1, "relief": "cap", "depth": 0.0022, "fold_paint": 0.4, "edge": 0.14},
    "shorts": {"var": 0.08, "size": 0.08, "ao": 0.7, "top": 0.06, "grad": (0.70, 0.55, 0.3), "edge": 0.2,
               "relief": "shorts", "depth": 0.0010, "fold_paint": 0.85},
    "sock": {"var": 0.03, "size": 0.04, "ao": 0.6, "top": 0.04, "relief": "rib", "depth": 0.0012, "fold_paint": 0.3},
    "shoe": {"var": 0.05, "size": 0.05, "ao": 0.65, "top": 0.09, "relief": "shoe", "depth": 0.0016, "fold_paint": 0.4, "edge": 0.16},
    "sole": {"var": 0.03, "size": 0.04, "ao": 0.6, "top": 0.03, "relief": "sole", "depth": 0.0016, "fold_paint": 0.35},
    "lace": {"var": 0.02, "size": 0.02, "ao": 0.6, "top": 0.05},
    "hair": {"var": 0.08, "size": 0.014, "stretch": (3.0, 3.0, 0.35), "ao": 0.7, "ao_tint": (0.42, 0.34, 0.36), "top": 0.0,
             "relief": "hair", "depth": 0.0010, "fold_paint": 0.3, "sheen": 0.75},
    "pack": {"var": 0.07, "size": 0.07, "ao": 0.75, "top": 0.09, "relief": "pack", "depth": 0.0022, "fold_paint": 0.4, "edge": 0.2},
    "leather": {"var": 0.08, "size": 0.04, "ao": 0.6, "top": 0.08, "relief": "leather", "depth": 0.0012, "fold_paint": 0.4, "edge": 0.3},
    "roll": {"var": 0.06, "size": 0.05, "ao": 0.7, "top": 0.09, "relief": "roll", "depth": 0.002, "fold_paint": 0.4, "edge": 0.16},
    "roll_end": {"var": 0.03, "size": 0.03, "ao": 0.6, "top": 0.05},
    "metal": {"var": 0.04, "size": 0.02, "ao": 0.5, "top": 0.16, "edge": 0.3},
    "bottle": {"var": 0.03, "size": 0.03, "ao": 0.6, "top": 0.12, "edge": 0.15},
    "eye": {"var": 0.0, "size": 0.02, "ao": 0.0, "top": 0.0},
    "dark": {"var": 0.0, "size": 0.02, "ao": 0.0, "top": 0.0},
    "brow": {"var": 0.05, "size": 0.01, "ao": 0.0, "top": 0.0},
    "lip": {"var": 0.0, "size": 0.02, "ao": 0.0, "top": 0.0},
    "skin_shade": {"var": 0.0, "size": 0.02, "ao": 0.0, "top": 0.0},
    "ball": {"var": 0.05, "size": 0.02, "ao": 0.4, "top": 0.3, "edge": 0.3},
}


# ---------------------------------------------------------------- cages

class Cage:
    """A mesh built point by point, each with its bone weights, its faces each with a colour;
    finish() checks which way the faces look, smooths it and hands back the object."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.bm = bmesh.new()
        self.weights: list = []
        self.mats: list = []

    def vert(self, p, w) -> bmesh.types.BMVert:
        v = self.bm.verts.new(Vector(p))
        w = w(Vector(p)) if callable(w) else w
        self.weights.append({w: 1.0} if isinstance(w, str) else dict(w))
        return v

    def loop(self, pts: list, w) -> list:
        return [self.vert(p, w) for p in pts]

    def mat(self, name: str) -> int:
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def face(self, verts, colour: str) -> None:
        self.bm.faces.new(verts).material_index = self.mat(colour)

    def bridge(self, a: list, b: list, colour: str, closed: bool = True) -> None:
        n = len(a)
        for k in range(n if closed else n - 1):
            j = (k + 1) % n
            self.face((a[k], a[j], b[j], b[k]), colour)

    def fan(self, loop: list, centre, w, colour: str) -> None:
        c = self.vert(centre, w)
        for k in range(len(loop)):
            self.face((loop[k], loop[(k + 1) % len(loop)], c), colour)

    def finish(self, levels: int = 1, front=None) -> bpy.types.Object:
        """`front` (a direction) turns an open sheet's faces to look that way; without it the faces
        look out of the (closed enough) body."""
        self.bm.verts.index_update()
        weights = self.weights
        name = self.name
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if front is not None:
            total = Vector()
            for f in bm.faces:
                total += f.normal * f.calc_area()
            if total.dot(Vector(front)) < 0.0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        elif any(e.is_boundary for e in bm.edges):
            # An open tube has no inside to tell from: its faces look away from its middle (Blender's
            # guess turns the neck inside out).
            middle = sum((f.calc_center_median() * f.calc_area() for f in bm.faces), Vector()) / sum(f.calc_area() for f in bm.faces)
            if sum(f.normal.dot(f.calc_center_median() - middle) * f.calc_area() for f in bm.faces) < 0.0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
                print("TAMER %s: turned the right way out" % name)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(stand_in(m))
        for poly in me.polygons:
            poly.use_smooth = True
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        groups: dict = {}
        for i, w in enumerate(weights):
            total_w = sum(w.values())
            for bone, value in w.items():
                if value <= 0.0:
                    continue
                if bone not in groups:
                    groups[bone] = ob.vertex_groups.new(name=bone)
                groups[bone].add([i], value / total_w, "REPLACE")
        return base.smooth(ob, levels) if levels else ob


def stand_in(name: str) -> bpy.types.Material:
    """A plain stand-in material per colour; the bake turns them all into one painted texture."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True  # always on in Blender 5, needed before
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (*COLOURS[name], 1.0)
    return mat


def plain(name: str, bm: bmesh.types.BMesh, mats: list) -> bpy.types.Object:
    """base.make_object with this module's colours."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(stand_in(m))
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def oval(centre, u, v, ru: float, rv: float, angles: list, power: float = 2.0) -> list:
    """Points of a rounded oval (a superellipse of `power`; 2 is an ellipse) round `centre` in the
    plane of the unit vectors `u` and `v`, at `angles` (degrees from u towards v)."""
    centre, u, v = Vector(centre), Vector(u), Vector(v)
    out = []
    for deg in angles:
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        k = (abs(c) ** power + abs(s) ** power) ** (-1.0 / power)
        out.append(centre + u * (ru * c * k) + v * (rv * s * k))
    return out


def ring_angles(n: int, start: float = 0.0) -> list:
    return [start + 360.0 * k / n for k in range(n)]


X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
## Subdivision pulls a coarse ring in a little; cage rings are this much wider to make up for it.
PUFF = 1.03


def mix_weights(a: dict, b: dict, t: float) -> dict:
    out = {k: v * (1.0 - t) for k, v in a.items()}
    for k, v in b.items():
        out[k] = out.get(k, 0.0) + v * t
    return out


def torso_weights(co) -> dict:
    return base.torso_weights(co)


# ---------------------------------------------------------------- the jacket

## The jacket's rings: height, half width, half depth, how far forward its middle sits.
JACKET = [(0.892, 0.128, 0.094, 0.0, "trim"), (0.868, 0.133, 0.099, 0.0, "trim"), (0.870, 0.145, 0.110, 0.0, "trim"),
          (0.902, 0.146, 0.111, 0.0, "trim"), (0.911, 0.149, 0.114, 0.0, "jacket"), (0.930, 0.160, 0.124, 0.002, "jacket"),
          (0.968, 0.158, 0.122, 0.003, "jacket"), (1.03, 0.149, 0.115, 0.004, "jacket"), (1.09, 0.148, 0.114, 0.005, "jacket"),
          (1.14, 0.146, 0.113, 0.004, "jacket"), (1.19, 0.142, 0.108, 0.0, "jacket"), (1.236, 0.130, 0.094, -0.004, "jacket"),
          (1.270, 0.090, 0.077, -0.006, "jacket"), (1.292, 0.066, 0.062, -0.004, "jacket"), (1.30, 0.054, 0.054, -0.002, "jacket")]
## The rings the armhole spans (from the 9th to the 12th) and how much of the armhole's edge follows the arm.
HOLE = (8, 11)
HOLE_SHARE = 0.3
SLEEVE_SEG = 10


def sleeve_rings(s: float) -> list:
    """The sleeve's rings after the armhole: (centre, way down in degrees below level, half size
    across, half size front to back, the arm's share, colour of the band after it)."""
    ex, ey, ez = ELBOW
    return [((0.1535, 0.0, 1.196), 46.0, 0.054, 0.061, 0.62, "jacket"),
            ((0.1715, 0.0, 1.152), 72.0, 0.050, 0.058, 0.94, "jacket"),
            ((0.1785, -0.004, 1.102), 84.0, 0.0480, 0.0545, 1.0, "jacket"),
            ((0.1855, -0.008, 1.05), 86.0, 0.0495, 0.0545, 1.0, "jacket"),
            ((ex, ey, ez + 0.012), 87.0, 0.050, 0.0545, 1.0, "jacket"),
            ((ex + 0.0008, ey + 0.001, ez - 0.012), 87.0, 0.0525, 0.057, 1.0, "jacket"),
            ((ex + 0.0012, ey + 0.001, ez - 0.026), 87.0, 0.047, 0.051, 1.0, "trim"),
            ((ex + 0.0014, ey + 0.0015, ez - 0.029), 87.0, 0.0535, 0.0575, 1.0, "trim"),
            ((ex + 0.003, ey + 0.003, ez - 0.062), 87.0, 0.0535, 0.0575, 1.0, "trim"),
            ((ex + 0.003, ey + 0.003, ez - 0.066), 87.0, 0.0455, 0.0495, 1.0, "trim"),
            ((ex + 0.002, ey + 0.002, ez - 0.050), 87.0, 0.041, 0.045, 1.0, "trim")]


def jacket() -> bpy.types.Object:
    """One skin from the ribbed hem to the neck, the sleeves growing out of its armholes down to a
    rolled cream cuff under the elbow."""
    c = Cage("jacket")
    seg = 16
    angles = ring_angles(seg)
    low, high = HOLE
    loops = []
    for i, (z, rx, ry, dy, _m) in enumerate(JACKET):
        pts = oval((0.0, dy, z), X, Y, rx * PUFF, ry * PUFF, angles, 2.25)
        row = []
        for k, p in enumerate(pts):
            if low < i < high and k in (0, seg // 2):
                row.append(None)  # inside an armhole
                continue
            w = torso_weights(p)
            side = "R" if p.x > 0.0 else "L"
            if low <= i <= high and k in (0, 1, seg - 1, seg // 2, seg // 2 - 1, seg // 2 + 1):
                w = mix_weights(w, {"upper_arm." + side: 1.0}, HOLE_SHARE)
            elif i == high + 1 and k in (0, seg // 2):
                w = mix_weights(w, {"upper_arm." + side: 1.0}, 0.1)
            row.append(c.vert(p, w))
        loops.append(row)
    for i in range(len(JACKET) - 1):
        for k in range(seg):
            if low <= i < high and k in (0, seg - 1, seg // 2, seg // 2 - 1):
                continue
            j = (k + 1) % seg
            c.face((loops[i][k], loops[i][j], loops[i + 1][j], loops[i + 1][k]), JACKET[i][4])
    for s, tag, mid in ((1.0, "R", 0), (-1.0, "L", seg // 2)):
        front, back = (1, seg - 1) if s > 0 else (seg // 2 - 1, seg // 2 + 1)
        hole = [loops[high][mid]] + [loops[i][front] for i in range(high, low - 1, -1)] + [loops[low][mid]] \
            + [loops[i][back] for i in range(low, high + 1)]
        before = hole
        colour = "jacket"
        for centre, down, ru, rv, share, after in sleeve_rings(s):
            a = math.radians(down)
            up = Vector((math.sin(a) * s, 0.0, math.cos(a)))
            pts = oval(mirror(centre, s), up, Y, ru * PUFF, rv * PUFF, ring_angles(SLEEVE_SEG))
            along = Vector(centre)

            def w(p, share=share, tag=tag, z=along.z):
                out = mix_weights({"chest": 1.0}, {"upper_arm." + tag: 1.0}, share)
                fore = ease((ELBOW[2] + 0.024 - p.z) / 0.048) if share >= 1.0 else 0.0
                if fore > 0.0:
                    out = {"upper_arm." + tag: 1.0 - fore, "forearm." + tag: fore}
                return out
            ring = c.loop(pts, w)
            c.bridge(before, ring, colour)
            before, colour = ring, after
    return c.finish()


def collar() -> bpy.types.Object:
    """A cream collar standing round the back of the neck and folding out into two points in front,
    open over the tee."""
    c = Cage("collar")
    # One slice of the collar: out from the neck's edge (metres), up, for its six corners.
    slice_ = [(0.0, -0.014), (-0.003, 0.016), (0.004, 0.029), (0.014, 0.027), (0.036, -0.005), (0.026, -0.010)]
    rows = []
    n = 17
    for i in range(n):
        t = -1.0 + 2.0 * i / (n - 1)
        a = math.radians(-90.0 + 158.0 * t)  # round the back from one front point to the other
        d = Vector((math.cos(a), math.sin(a), 0.0))
        front = ease((abs(t) - 0.45) / 0.55)
        foot = Vector((d.x * 0.060, d.y * 0.060 - 0.004 + 0.010 * front, 1.296 - 0.020 * front))
        pts = []
        for k, (out, up) in enumerate(slice_):
            tip = front if k in (3, 4) else 0.0
            pts.append(foot + d * (out * (1.0 + 0.35 * tip)) + Vector((0.0, 0.006 * tip, up * (1.0 - 0.45 * front) - 0.030 * tip * (1.0 if k == 4 else 0.2))))
        if i in (0, n - 1):
            # The end closes to the fold's point.
            pts = [pts[4] + (q - pts[4]) * 0.38 - Vector((0.0, 0.0, 0.007)) for q in pts]
        rows.append(c.loop(pts, torso_weights))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, "trim")
    for row in (rows[0], rows[-1]):
        c.fan(row, sum((v.co for v in row), Vector()) / len(row), torso_weights, "trim")
    return c.finish()


def neckline() -> bpy.types.Object:
    """The tee's ribbed neckline, a soft ring over the jacket's top edge: closes the gap between the neck
    and the collar."""
    c = Cage("neckline")
    before = None
    for z, r, dy in ((1.2550, 0.0600, 0.0), (1.2850, 0.0585, -0.001), (1.3010, 0.0575, -0.002), (1.3075, 0.0552, -0.002), (1.3060, 0.0505, -0.001), (1.3020, 0.0430, 0.0)):
        ring = c.loop(oval((0.0, dy, z), X, Y, r * PUFF, r * PUFF, ring_angles(20)), torso_weights)
        if before:
            c.bridge(before, ring, "tee")
        before = ring
    return c.finish(0)


def zip_line(bvh) -> bpy.types.Object:
    """The zip from the tee's point down to the hem, with its pull."""
    c = Cage("zip")
    rows = []
    for z in (ZIP_TOP, 1.13, 1.08, 1.03, 0.98, 0.94, 0.905, 0.872):
        p, n = surface(bvh, (0.0, 0.0, z), (0.0, 1.0, 0.0))
        rows.append(c.loop([p + X * -0.0052 - n * 0.002, p + X * -0.0035 + n * 0.0022, p + X * 0.0035 + n * 0.0022,
                            p + X * 0.0052 - n * 0.002], torso_weights))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, "metal", False)
    p, n = surface(bvh, (0.0, 0.0, ZIP_TOP - 0.008), (0.0, 1.0, 0.0))
    bm = soft_box(p + n * 0.006 - Z * 0.008, (0.0055, 0.003, 0.013), 0)
    pull = weigh(plain("zip_pull", bm, ["metal"]), torso_weights)
    return [c.finish(0, Y), pull]


# ---------------------------------------------------------------- shorts, legs, socks

def shorts() -> bpy.types.Object:
    """Loose shorts in one skin: a pelvis that splits at the crotch into two legs with a turned-up hem."""
    c = Cage("shorts")
    seg = 16

    def weights(p) -> dict:
        down = ease((HIP_Z + 0.055 - p.z) / 0.13)
        right = ease((p.x + 0.04) / 0.08)
        return {"hips": 1.0 - down * 0.96, "thigh.R": down * 0.96 * right, "thigh.L": down * 0.96 * (1.0 - right)}

    pelvis = [(0.905, 0.120, 0.086, 0.0), (0.872, 0.128, 0.094, 0.0), (0.83, 0.143, 0.106, -0.003),
              (0.785, 0.151, 0.112, -0.007), (0.745, 0.153, 0.110, -0.007)]
    rows = [c.loop(oval((0.0, dy, z), X, Y, rx * PUFF, ry * PUFF, ring_angles(seg), 2.3), weights) for z, rx, ry, dy in pelvis]
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, "shorts")
    last = rows[-1]
    crotch = c.loop([(0.0, 0.055, 0.707), (0.0, -0.004, 0.698), (0.0, -0.066, 0.707)], weights)
    q = seg // 4
    halves = {"R": [last[k % seg] for k in range(3 * q, 5 * q + 1)] + crotch,
              "L": [last[k] for k in range(3 * q, q - 1, -1)] + crotch}
    for s, tag in ((1.0, "R"), (-1.0, "L")):
        before = halves[tag]
        # (height, middle's distance out, half width, half depth, middle forward)
        legs = [(0.665, 0.0885, 0.0755, 0.090, 0.0, "shorts"), (0.610, 0.0885, 0.0740, 0.086, 0.002, "shorts"),
                (0.560, 0.0890, 0.0750, 0.086, 0.002, "shorts"), (0.541, 0.0892, 0.0755, 0.087, 0.002, "shorts"),
                (0.538, 0.0892, 0.0790, 0.091, 0.002, "shorts"), (0.508, 0.0895, 0.0800, 0.092, 0.002, "shorts"),
                (0.504, 0.0895, 0.0735, 0.084, 0.002, "shorts"), (0.532, 0.0892, 0.0680, 0.078, 0.002, "shorts")]
        for z, x, rx, ry, dy, colour in legs:
            ring = c.loop(oval((x * s, dy, z), X * s, Y, rx * PUFF, ry * PUFF, ring_angles(12, -120.0)), weights)
            c.bridge(before, ring, colour)
            before = ring
    return c.finish()


def leg(s: float, tag: str) -> bpy.types.Object:
    """Thigh to ankle inside the shorts and the shoe: a kneecap, a calf that swells at the back, and a
    sock with a folded, striped top."""
    c = Cage("leg." + tag)
    # (height, half width, half depth, middle forward, colour of the band below)
    rings = [(0.590, 0.060, 0.063, 0.0, "skin"), (0.530, 0.0565, 0.060, 0.0, "skin"), (0.495, 0.0520, 0.056, 0.004, "skin"),
             (0.466, 0.0510, 0.060, 0.012, "skin"), (0.434, 0.0465, 0.052, 0.007, "skin"), (0.396, 0.0505, 0.054, -0.005, "skin"),
             (0.345, 0.0550, 0.062, -0.013, "skin"), (0.300, 0.0510, 0.057, -0.011, "skin"), (0.262, 0.0450, 0.049, -0.006, "skin"),
             (0.248, 0.0430, 0.046, -0.005, "sock"), (0.252, 0.0485, 0.052, -0.005, "sock"), (0.210, 0.0460, 0.049, -0.003, "sock"),
             (0.202, 0.0405, 0.043, -0.002, "sock"), (0.105, 0.0370, 0.039, 0.0, "sock"), (0.085, 0.0330, 0.035, 0.0, "sock")]

    def weights(p) -> dict:
        # The kneecap keeps its shape: the bend is short, and a little higher in front than behind.
        shin = ease((KNEE_Z + 0.042 + 0.10 * p.y - p.z) / 0.078)
        hip = ease((p.z - HIP_Z + 0.02) / 0.06)
        foot = ease((0.128 - p.z) / 0.045)  # the sock's end stays in the shoe
        return {"thigh." + tag: (1.0 - shin) * (1.0 - hip), "shin." + tag: shin * (1.0 - foot), "foot." + tag: foot, "hips": hip}

    before = None
    for i, (z, rx, ry, dy, _m) in enumerate(rings):
        ring = c.loop(oval((s * HIP_X, dy, z), X, Y, rx * PUFF, ry * PUFF, ring_angles(8, 22.5)), weights)
        if before:
            c.bridge(before, ring, rings[i - 1][4])
        before = ring
    return c.finish()


def shoe(s: float, tag: str) -> list:
    """A chunky low trainer: a thick cream sole with a toe bumper, a rounded blue upper that rises to a
    padded collar, a tongue and three laces."""
    c = Cage("shoe." + tag)
    x0 = s * HIP_X
    n = 14

    def sole_point(deg: float, grow: float) -> Vector:
        """The sole's outline at `deg` (0 the toe, turning outwards), `grow` metres wider."""
        a = math.radians(deg)
        y = 0.038 + (0.126 + grow) * math.copysign(abs(math.cos(a)) ** 0.9, math.cos(a))
        u = (y + 0.088) / 0.252
        half = 0.0395 + 0.0115 * ease((u - 0.25) / 0.4) - 0.004 * ease((u - 0.8) / 0.2)
        x = (half + grow) * math.copysign(abs(math.sin(a)) ** 0.75, math.sin(a))
        inner = -0.005 * ease((u - 0.55) / 0.45) + 0.002  # the big toe side runs straighter
        return Vector((x0 + s * (x + inner), y, 0.0))

    def ankle_point(deg: float, out: float) -> Vector:
        a = math.radians(deg)
        return Vector((x0 + s * (0.0400 + out) * math.sin(a), -0.003 + (0.0440 + out) * math.cos(a), 0.0))

    angles = ring_angles(n)
    foot = "foot." + tag

    def sole_ring(z: float, grow: float) -> list:
        # The toe curls up a touch from the ground.
        return c.loop([p + Z * (z + 0.010 * ease((p.y - 0.095) / 0.07) * (1.0 - z / 0.06)) for p in (sole_point(d, grow) for d in angles)], foot)

    rows = [(sole_ring(0.0, -0.006), "sole"), (sole_ring(0.003, 0.0), "sole"), (sole_ring(0.018, 0.0015), "sole"),
            (sole_ring(0.033, 0.0), "sole"), (sole_ring(0.036, -0.0065), "shoe")]
    # The upper: from the sole's edge in towards the ankle, rounded over the toes.
    for t, h, puff in ((0.02, 0.24, 0.0), (0.16, 0.50, 0.001), (0.42, 0.70, 0.001), (0.74, 0.87, 0.0), (1.0, 1.0, 0.0)):
        ring = []
        for d in angles:
            a, b = sole_point(d, -0.0045 + puff), ankle_point(d, 0.0)
            toe = ease((math.cos(math.radians(d)) - 0.1) / 0.8)
            up = h * (1.0 - 0.30 * toe * (1.0 - t))
            p = a.lerp(b, t)
            top = 0.124 + 0.010 * ease((-math.cos(math.radians(d)) - 0.2) / 0.8)
            p.z = 0.034 + (top - 0.034) * up
            ring.append(p)
        rows.append((c.loop(ring, foot), "shoe"))
    for out, z, colour in ((0.005, 0.008, "trim"), (0.0, 0.015, "trim"), (-0.006, 0.006, "trim"), (-0.007, -0.012, "trim")):
        ring = []
        for d in angles:
            p = ankle_point(d, out)
            p.z = 0.124 + 0.010 * ease((-math.cos(math.radians(d)) - 0.2) / 0.8) + z
            ring.append(p)
        rows[-1] = (rows[-1][0], "trim")
        rows.append((c.loop(ring, foot), colour))
    for (a, colour), (b, _c) in zip(rows, rows[1:]):
        c.bridge(a, b, colour)
    c.fan(rows[0][0], (x0, 0.035, 0.002), foot, "sole")
    upper = c.finish()
    bvh = bvh_of(upper)
    bm = bmesh.new()
    # Three laces across the instep.
    for y, w in ((0.052, 0.021), (0.069, 0.023), (0.086, 0.024)):
        pts, nor = [], []
        for k in range(5):
            u = -1.0 + 0.5 * k
            loc, nrm, _i, _d = bvh.ray_cast(Vector((x0 + w * u, y + 0.004 * abs(u), 0.3)), -Z)
            pts.append(loc)
            nor.append(nrm)
        band(bm, pts, nor, 0.0042, 0.0042)
    laces = weigh(plain("laces." + tag, bm, ["lace"]), foot)
    # The tongue standing up in front of the ankle.
    t = Cage("tongue." + tag)
    rows2 = []
    for y, z, half in ((0.049, 0.119, 0.018), (0.0425, 0.138, 0.019), (0.036, 0.153, 0.016)):
        rows2.append(t.loop([(x0 - half, y - 0.004, z), (x0, y + 0.002, z + 0.002), (x0 + half, y - 0.004, z),
                             (x0 + half * 0.9, y - 0.011, z), (x0 - half * 0.9, y - 0.011, z)], foot))
    for a, b in zip(rows2, rows2[1:]):
        t.bridge(a, b, "shoe")
    t.fan(rows2[-1], (x0, 0.030, 0.158), foot, "shoe")
    return [upper, laces, t.finish(0)]


def band(bm: bmesh.types.BMesh, pts: list, normals: list, half: float, thick: float, closed: bool = False) -> None:
    """A flat strap along `pts`, its back on the surface (`normals` point away from it): six corners
    a slice, so with smooth shading it reads as soft, padded webbing."""
    n = len(pts)
    rows = []
    for i in range(n):
        if closed:
            d = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        else:
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nor = (normals[i] - d * normals[i].dot(d)).normalized()
        side = d.cross(nor)
        h = half
        rows.append([bm.verts.new(pts[i] + side * (h * a) + nor * (thick * b))
                     for a, b in ((-1.0, 0.35), (-0.72, 1.0), (0.72, 1.0), (1.0, 0.35), (0.8, -0.35), (-0.8, -0.35))])
    for i in range(n if closed else n - 1):
        a, b = rows[i], rows[(i + 1) % n]
        for k in range(6):
            bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]))
    if not closed:
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])


# ---------------------------------------------------------------- forearms and hands

def hand(s: float, tag: str) -> list:
    """The bare arm and a kid's hand in one skin, from inside the cuff to the knuckles; four rounded
    fingers side by side and a thumb set on its own mound.
    The arm hangs with the palm facing the thigh (inwards) and the thumb forwards."""
    wx, _wy, wz = WRIST
    c = Cage("arm." + tag)
    e, w = mirror(ELBOW, s), mirror(WRIST, s)

    def weights(p) -> dict:
        return base.weights_at(ELBOW[2] - p.z, [(0.0, "forearm." + tag, 0.034), (0.23, "hand." + tag, 0.015)], "upper_arm." + tag)

    # Rings down the forearm from inside the cuff (share of the way to the wrist, half thickness, half
    # width), then down the palm (below the wrist, half thickness, half width, middle forward).
    rings = [(e.lerp(w, t), ru, rv, 2.0) for t, ru, rv in ((0.10, 0.0345, 0.0365), (0.24, 0.0365, 0.0385), (0.45, 0.0345, 0.0365),
                                                           (0.70, 0.0280, 0.0300), (0.90, 0.0215, 0.0245))]
    rings += [(mirror((wx + 0.002, dy, wz - down), s), thick, wide, power) for down, thick, wide, dy, power in (
        (0.003, 0.0190, 0.0235, 0.0, 2.0), (0.019, 0.0192, 0.0300, 0.002, 2.2), (0.039, 0.0195, 0.0385, 0.003, 2.3),
        (0.058, 0.0178, 0.0388, 0.001, 2.3), (0.069, 0.0135, 0.0315, 0.004, 2.0))]
    before = None
    for at, thick, wide, power in rings:
        ring = c.loop(oval(at, X * s, Y, thick * PUFF, wide * PUFF, ring_angles(8, 22.5), power), weights)
        if before:
            c.bridge(before, ring, "skin")
        before = ring
    c.fan(before, mirror((wx + 0.003, 0.0, wz - 0.074), s), "hand." + tag, "skin")
    parts = [c.finish()]
    # (across the palm, length, how far down the palm it starts: the knuckles lie on an arc)
    for i, (y, length, start) in enumerate(((0.0285, 0.058, 0.060), (0.0095, 0.066, 0.062), (-0.0095, 0.063, 0.060), (-0.0272, 0.052, 0.054))):
        # The knuckle, where the bone `fingers` turns, is 14 mm along.
        root = mirror((wx + 0.003, y, wz - start), s)
        pts = [root]
        d = Vector((0.0, 0.0, -1.0))
        for k, bend in enumerate((13.0, 24.0, 26.0)):
            # Each joint turns the finger further towards the palm (-X on the right hand).
            d = Matrix.Rotation(math.radians(bend * s), 3, "Y") @ d
            pts.append(pts[-1] + d * (length * (0.42, 0.33, 0.25)[k] + (0.014 if k == 0 else 0.0)))
        r = 0.0112 - 0.0007 * abs(i - 1.5)
        rings = [base.Ring(0.0, r, r, "skin")]
        walked = 0.0
        for a, b in zip(pts, pts[1:]):
            walked += (b - a).length
            rings.append(base.Ring(walked - 0.004, r * (1.0 - 0.10 * walked / length), r * 0.94, "skin"))
        rings[-1] = base.Ring(walked, r * 0.8, r * 0.76, "skin")
        parts.append(tube("finger%d.%s" % (i, tag), pts, rings, [(0.014, "fingers." + tag, 0.012)], "hand." + tag, 4))
    b = mirror((wx - 0.006, 0.022, wz - 0.016), s)
    pts = [b, b + mirror((-0.008, 0.022, -0.022), s), b + mirror((-0.014, 0.031, -0.052), s)]
    rings = [base.Ring(0.0, 0.0155, 0.0145, "skin"), base.Ring(0.030, 0.0130, 0.0120, "skin"), base.Ring(0.058, 0.0100, 0.0094, "skin")]
    parts.append(tube("thumb." + tag, pts, rings, [(0.010, "thumb." + tag, 0.010)], "hand." + tag, 5))
    return parts


def tube(name: str, path: list, rings: list, joints: list, first: str, seg: int) -> bpy.types.Object:
    """base.tube (a bending, tapered tube) with this module's colours."""
    ob = base.tube(name, path, rings, joints, first, seg)
    for i, m in enumerate([m.name for m in ob.data.materials]):
        ob.data.materials[i] = stand_in(m)
    return ob


# ---------------------------------------------------------------- the head

def bump(d2: float) -> float:
    return math.exp(-d2)


def skull(u: Vector) -> Vector:
    """The head's surface for a direction `u` (unit), metres from HEAD_CENTRE: a rounder back, soft
    cheeks, a small chin."""
    below = ease(-u.z / 0.95)
    front = ease(u.y * 1.25)
    x = u.x * (1.0 - 0.215 * below ** 1.35)
    y = u.y * (1.0 + 0.07 * ease(-u.y) * ease(u.z + 0.35))
    y *= 1.0 - 0.26 * below * ease(-u.y * 1.6)  # the jaw's back tucks in towards the neck
    y += 0.085 * below * front * (1.0 - abs(u.x))  # the chin comes forward
    z = u.z * (1.0 - 0.10 * ease(-u.z / 0.5))
    # Full cheeks, low and to the front.
    cheek = bump(((abs(u.x) - 0.52) / 0.30) ** 2 + ((u.z + 0.42) / 0.26) ** 2) * front
    x += math.copysign(0.05 * cheek, u.x)
    y += 0.035 * cheek
    return Vector((x * HEAD_HALF[0], y * HEAD_HALF[1], z * HEAD_HALF[2]))


## The eyes: their middle (side offset, height from the head's centre) and half sizes.
EYE_X = 0.0435
EYE_Z = -0.013
EYE_W = 0.0212
EYE_TOP = 0.0200
EYE_LOW = 0.0165


def features(p: Vector) -> float:
    """How far the face stands out (metres, forward) at `p` (from the head's centre): eye hollows, the
    brow, a small nose, lips and chin."""
    ax = abs(p.x)
    front = ease((p.y - 0.03) / 0.05)
    out = 0.0
    out -= 0.0042 * bump(((ax - EYE_X) / 0.026) ** 2 + ((p.z - EYE_Z - 0.002) / 0.022) ** 2)
    out += 0.0022 * bump(((ax - 0.040) / 0.034) ** 2 + ((p.z - 0.030) / 0.013) ** 2)
    # The nose: a soft bridge into a small round tip.
    out += 0.0165 * bump((p.x / 0.0112) ** 2 + ((p.z + 0.044) / (0.0085 if p.z < -0.044 else 0.0145)) ** 2)
    out += 0.0030 * bump((p.x / 0.010) ** 2 + ((p.z + 0.020) / 0.020) ** 2)
    out += 0.0050 * bump((p.x / 0.024) ** 2 + ((p.z + 0.108) / 0.017) ** 2)
    # The mouth: a gentle mound with the lips' line pressed in, a dip under the lower lip, the chin.
    out += 0.0026 * bump((p.x / 0.024) ** 2 + ((p.z + 0.072) / 0.014) ** 2)
    out -= 0.0020 * bump((p.x / 0.017) ** 2 + ((p.z + 0.0725) / 0.0032) ** 2)
    out -= 0.0014 * bump((p.x / 0.016) ** 2 + ((p.z + 0.088) / 0.006) ** 2)
    return out * front


def head() -> bpy.types.Object:
    """The head, its points closer together over the face; what the cap and the hair hide is left out."""
    c = Cage("head")
    around, up = 26, 15
    rows = []
    for j in range(1, up):
        t = math.pi * j / up  # 0 the top
        row = []
        for k in range(around):
            f = 2.0 * k / around - 1.0  # -1 the back, 0 the face's middle, 1 the back again
            a = math.pi * (0.56 * f + 0.44 * f ** 3)
            u = Vector((math.sin(t) * math.sin(a), math.sin(t) * math.cos(a), math.cos(t)))
            row.append(Vector(HEAD_CENTRE) + skull(u) * 1.012)
        rows.append(row)
    keep = [[p.z < HZ + 0.092 and (p.y > HY - 0.03 or p.z < HZ + 0.045 + 0.2 * (p.y - HY)) for p in row] for row in rows]
    verts = [[c.vert(p, "head") if ok else None for p, ok in zip(row, oks)] for row, oks in zip(rows, keep)]
    for a, b in zip(verts, verts[1:]):
        for k in range(around):
            quad = (a[k], a[(k + 1) % around], b[(k + 1) % around], b[k])
            if None not in quad:
                c.face(quad, "skin")
    c.fan(verts[-1], Vector(HEAD_CENTRE) + skull(Vector((0.0, 0.0, -1.0))), "head", "skin")
    loose = [v for v in c.bm.verts if not v.link_faces]
    c.bm.verts.index_update()
    gone = {v.index for v in loose}
    c.weights = [w for i, w in enumerate(c.weights) if i not in gone]
    bmesh.ops.delete(c.bm, geom=loose, context="VERTS")
    # An open bowl: recalculated normals must look out; the front of the face looks forward.
    ob = c.finish(1)
    me = ob.data
    centre = Vector(HEAD_CENTRE)
    if sum((p.center - centre).dot(p.normal) for p in me.polygons) < 0.0:
        me.flip_normals()
    for v in me.vertices:
        v.co.y += features(v.co - centre)
    me.update()
    return ob


def neck() -> bpy.types.Object:
    c = Cage("neck")
    before = None
    for z, r, dy in ((1.250, 0.056, -0.002), (1.290, 0.0475, -0.002), (1.320, 0.0455, 0.0), (1.350, 0.046, 0.002), (1.375, 0.050, 0.004)):
        ring = c.loop(oval((0.0, dy, z), X, Y, r * PUFF, r * PUFF, ring_angles(10)), torso_weights)
        if before:
            c.bridge(before, ring, "skin")
        before = ring
    return c.finish()


def ear(s: float) -> bpy.types.Object:
    """An ear that cups forward: a rim round a hollow (its shade is painted, see EAR_SHADE)."""
    m = Matrix.Translation((0.1090 * s, HY - 0.007, HZ - 0.020)) @ Matrix.Rotation(math.radians(-32.0 * s), 4, "Z") \
        @ Matrix.Rotation(math.radians(6.0 * s), 4, "Y")
    bm = ellipsoid(Matrix.Identity(4), 10, 8)
    for v in bm.verts:
        u = v.co.copy()
        half = Vector((0.0150, 0.0230 * (1.0 + 0.18 * u.z), 0.033))
        p = Vector((u.x * half.x, u.y * half.y, u.z * half.z))
        hollow = bump((u.y / 0.5) ** 2 + ((u.z - 0.1) / 0.55) ** 2) * max(0.0, u.x * s)
        p.x -= s * 0.0065 * hollow
        v.co = m @ p
    return weigh(plain("ear", bm, ["skin"]), "head")


# ---------------------------------------------------------------- the face's drawing

def lid_top(u: float) -> float:
    """The eye opening's upper edge at u (-1 the inner corner, 1 the outer), from the eye's middle."""
    return EYE_TOP * max(0.0, 1.0 - abs(u) ** 2.5) ** 0.55 + 0.0012 * u


def lid_low(u: float) -> float:
    return -EYE_LOW * max(0.0, 1.0 - abs(u) ** 2.3) ** 0.6 + 0.0012 * u


def on_face(bvh, x: float, z: float) -> tuple:
    """The face's surface at side offset x and height z (a ray forward from inside the head)."""
    return surface(bvh, (x, HY - 0.02, z), (0.0, 1.0, 0.0))


## The mesh shapes (face_shapes()): for each, where its points lie at rest and with the shape full on.
## `blink`: the painted eye squashes down onto one soft line, its lashes riding on it; the head's own
## skin lies under the eye, so nothing else has to cover it. `effort`: the throw's face, the brows drawn
## down to the nose and the mouth open. The points sit in the groups `lids` and `effort` until then.
SHAPES: dict = {"blink": [], "effort": []}
SHAPE_GROUPS = {"blink": "lids", "effort": "effort"}
## Where face() put things on the skin, for the paint.
MARKS: dict = {}


def shut_line(u: float) -> float:
    """The line a shut eye is drawn as at u (as lid_top()), from the eye's middle: a soft curve at the
    lower third of the open eye, its corners a little higher."""
    return -0.0014 - 0.0068 * max(0.0, 1.0 - u * u) + 0.010 * max(0.0, abs(u) - 1.0)


def strip(c: Cage, bvh, stations: list, lift: float, colour: str, w, round_: float = 0.0011, shape: str = "", moved: list = ()) -> None:
    """A drawn stroke on the face: `stations` are (x, low edge z, high edge z); it lies `lift` metres
    over the skin and swells `round_` in its middle. With `shape` (SHAPES), `moved` are its stations
    when that shape is full on."""
    def points(x, low, high) -> list:
        out = []
        for t, more in ((0.0, 0.0), (0.5, round_), (1.0, 0.0)):
            p, n = on_face(bvh, x, low + (high - low) * t)
            out.append(p + (n + Y).normalized() * (lift + more))
        return out

    rows = []
    for i, station in enumerate(stations):
        at = points(*station)
        if shape:
            SHAPES[shape] += zip(at, points(*moved[i]))
        rows.append([c.vert(p, SHAPE_GROUPS[shape] if shape else w) for p in at])
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour, False)


## The drawn features' distance (m) off the skin: over 1 mm, or they flicker against it from afar.
EYE_LIFT = 0.0018


def face(bvh) -> list:
    """The painted eyes with their lashes and the crease over them (all of which move in the shape
    `blink`), the brows and a small smile (which move in `effort`)."""
    out = []
    ez = HZ + EYE_Z
    for s in (1.0, -1.0):
        tag = "R" if s > 0 else "L"

        def at(u: float) -> float:
            return s * (EYE_X + EYE_W * u)
        eye = Cage("eye." + tag)
        cols, rows = 12, 5
        grid, shut = [], []
        for i in range(cols + 1):
            u = math.sin(math.pi / 2.0 * (-1.0 + 2.0 * i / cols)) * 0.995
            low, high = lid_low(u), lid_top(u)
            grid.append([on_face(bvh, at(u), ez + low + (high - low) * j / rows)[0] + Y * EYE_LIFT for j in range(rows + 1)])
            shut.append([on_face(bvh, at(u), ez + shut_line(u) + 0.0010 * (j / rows - 0.5))[0] + Y * EYE_LIFT for j in range(rows + 1)])
        for a, b in zip(grid, shut):
            SHAPES["blink"] += zip(a, b)
        off = [min(q.y - on_face(bvh, q.x, q.z)[0].y for a, b in zip(grid, shut) for q in (p.lerp(o, t) for p, o in zip(a, b))) for t in (0.25, 0.5, 0.75, 1.0)]
        print("TAMER blink %s: the eye is at least %s mm off the skin at a quarter, half, three quarters, shut" % (tag, ", ".join("%.1f" % (d * 1000.0) for d in off)))
        verts = [[eye.vert(p, "lids") for p in row] for row in grid]
        for a, b in zip(verts, verts[1:]):
            eye.bridge(a, b, "eye", False)
        out.append(eye.finish(0, Y))
        lash = Cage("lash." + tag)
        st, st_shut = [], []
        for i in range(13):
            u = -1.0 + 2.16 * i / 12
            z = lid_top(max(-0.985, min(0.985, u))) + 0.012 * max(0.0, u - 0.985)
            thick = 0.0022 + 0.0036 * ease((u + 0.95) / 1.5) - 0.0052 * ease((u - 0.86) / 0.3)
            st.append((at(u), ez + z - 0.0016, ez + z - 0.0016 + max(0.0006, thick)))
            half = 0.5 * max(0.0007, 0.0034 - 0.0016 * u * u)
            st_shut.append((at(u), ez + shut_line(u) - half, ez + shut_line(u) + half))
        strip(lash, bvh, st, 0.0030, "dark", None, 0.0014, "blink", st_shut)
        out.append(lash.finish(0, Y))
        marks = Cage("eyemarks." + tag)
        # The fold over the eye, a soft lower lash towards the outer corner, the brow.
        st, st_shut = [], []
        for u, w in ((-0.72, 0.1), (-0.4, 0.8), (0.0, 1.0), (0.4, 1.0), (0.78, 0.8), (1.06, 0.1)):
            for rows_, z in ((st, lid_top(max(-0.96, min(0.96, u * 0.9))) + 0.0062), (st_shut, shut_line(u * 0.9) + 0.0125)):
                rows_.append((at(u), ez + z - 0.0005 * w, ez + z + 0.0011 * w))
        strip(marks, bvh, st, 0.0013, "skin_shade", None, 0.0004, "blink", st_shut)
        st, st_shut = [], []
        for u, w in ((-0.15, 0.15), (0.2, 0.8), (0.55, 1.0), (0.82, 1.0), (0.97, 0.5)):
            st.append((at(u), ez + lid_low(u) - 0.0013 * w, ez + lid_low(u) + 0.0006 * w))
            st_shut.append((at(u), ez + shut_line(u) - 0.0003, ez + shut_line(u) + 0.0003))
        strip(marks, bvh, st, 0.0023, "dark", None, 0.0004, "blink", st_shut)
        st, hard = [], []
        for i in range(7):
            a = -1.0 + i / 3.0
            mid = HZ + 0.0275 + 0.0060 * (1.0 - a * a) + 0.0010 * a
            half = 0.0041 * (1.0 - 0.55 * ease((a + 0.1) / 1.1)) * (0.55 if i == 0 else 1.0) * (0.35 if i == 6 else 1.0)
            st.append((s * (EYE_X + 0.0025 + 0.0215 * a), mid - half, mid + half))
            down = 0.0090 * (0.5 - 0.5 * a) - 0.0020 * (0.5 + 0.5 * a)  # the inner end down, the outer up
            hard.append((s * (EYE_X - 0.0005 + 0.0215 * a), mid - down - half, mid - down + half))
        strip(marks, bvh, st, 0.0016, "brow", None, 0.0018, "effort", hard)
        out.append(marks.finish(0, Y))
    mouth = Cage("mouth")
    st, wide = [], []
    for i in range(9):
        a = -1.0 + 0.25 * i
        z = HZ - 0.0665 + 0.0058 * a * a
        half = 0.0007 + 0.0014 * (1.0 - a * a)
        st.append((0.0195 * a, z - half, z + half))
        round_ = math.sqrt(max(0.0, 1.0 - a * a))
        wide.append((0.0165 * a, HZ - 0.0665 - 0.0100 * round_ - 0.0004, HZ - 0.0645 + 0.0022 * round_ + 0.0004))
    strip(mouth, bvh, st, 0.0015, "lip", None, 0.0002, "effort", wide)
    out.append(mouth.finish(0, Y))
    MARKS["nose"] = on_face(bvh, 0.0, HZ - 0.044)[0]
    MARKS["mouth"] = on_face(bvh, 0.0, HZ - 0.0665)[0]
    MARKS["nose_strokes"] = [(on_face(bvh, x, HZ - 0.044 + z)[0], radius, amount) for x, z, radius, amount in NOSE_STROKE]
    return out


# ---------------------------------------------------------------- the cap

CAP_CENTRE = Vector((HX, HY - 0.008, HZ + 0.016))
## The crown's half sizes at the rim, and how the rim tips (up towards the front).
CAP_HALF = (HEAD_HALF[0] * 1.105, HEAD_HALF[1] * 1.105)
CAP_TILT = 0.2
CAP_RIM = HZ + 0.050


def cap_rim_z(y: float) -> float:
    return CAP_RIM + CAP_TILT * (y - CAP_CENTRE.y)


## The crown's side, from the rim up: (height over the rim, share of the rim's half sizes).
CROWN = [(0.0, 1.0), (0.016, 1.008), (0.040, 0.975), (0.064, 0.865), (0.083, 0.66), (0.0955, 0.38)]
CROWN_TOP = 0.1005


def crown_share(h: float) -> float:
    """The crown's width (share of the rim's) at height `h` over the rim."""
    if h <= 0.0:
        return 1.0
    pts = CROWN + [(CROWN_TOP, 0.0)]
    for (h0, r0), (h1, r1) in zip(pts, pts[1:]):
        if h <= h1:
            return r0 + (r1 - r0) * (h - h0) / (h1 - h0)
    return 0.0


def crown_point(deg: float, h: float, share: float) -> Vector:
    a = math.radians(deg)
    x, y = CAP_HALF[0] * share * math.sin(a), CAP_HALF[1] * share * math.cos(a)
    # The front panels stand up a little fuller than the back (no more: villagers wear hats over it).
    y += 0.002 * ease(math.cos(a)) * math.sin(math.pi * min(1.0, h / 0.09))
    return Vector((CAP_CENTRE.x + x, CAP_CENTRE.y + y, CAP_RIM + CAP_TILT * y * (1.0 - 0.75 * h / CROWN_TOP) + h))


def under_cap(p: Vector) -> Vector:
    """Holds a point of hair that lies above the cap's rim inside the crown (4 % in from it)."""
    h = p.z - cap_rim_z(p.y)
    if h < -0.004:
        return p
    d = Vector((p.x - CAP_CENTRE.x, p.y - CAP_CENTRE.y))
    size = math.sqrt((d.x / CAP_HALF[0]) ** 2 + (d.y / CAP_HALF[1]) ** 2)
    most = max(0.05, crown_share(max(0.0, h)) * 0.94)
    if size > most:
        d *= most / size
    return Vector((CAP_CENTRE.x + d.x, CAP_CENTRE.y + d.y, min(p.z, cap_rim_z(p.y) + CROWN_TOP * 0.8)))


def cap() -> list:
    """A soft cap: full front panels, a curved peak with a rounded edge, a button; the hair stands
    out under its rim all round."""
    c = Cage("cap")
    n = 16
    inner = c.loop([crown_point(d, 0.014, 0.95) for d in ring_angles(n)], "cap")
    lip = c.loop([crown_point(d, -0.002, 0.965) for d in ring_angles(n)], "cap")
    rows = [inner, lip] + [c.loop([crown_point(d, h, r * PUFF) for d in ring_angles(n)], "cap") for h, r in CROWN]
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, "cap")
    c.fan(rows[-1], CAP_CENTRE * 1.0 + Vector((0.0, 0.0, CAP_RIM + CROWN_TOP - CAP_CENTRE.z)), "cap", "cap")
    crown = c.finish()
    # The peak: reaches out in front, its sides curving down.
    p = Cage("cap_peak")
    rows = []
    for i in range(9):
        a = -66.0 + 132.0 * i / 8
        rad = math.radians(a)
        reach = 0.078 * (0.16 + 0.84 * math.cos(rad * 1.25) ** 0.8) if abs(a) < 71.0 else 0.0
        inner_p = crown_point(a, 0.003, 0.965)
        d = Vector((math.sin(rad) * 0.55, math.cos(rad), 0.0)).normalized()
        row = []
        for t in (0.0, 0.5, 1.0):
            r = reach * t
            q = inner_p + d * r
            q.z -= 0.20 * r + 0.020 * (math.sin(rad) ** 2) * t + 0.006 * t * t
            row.append(q)
        under = [q - Z * (0.0075 if t < 2 else 0.0045) for t, q in enumerate(row)]
        rows.append(p.loop(row + under[::-1], "cap"))
    for a, b in zip(rows, rows[1:]):
        p.bridge(a, b, "cap")
    for row in (rows[0], rows[-1]):
        p.face(row, "cap")
    peak = p.finish()
    button = ellipsoid(Matrix.Translation((HX, CAP_CENTRE.y, CAP_RIM + CROWN_TOP + 0.001)) @ Matrix.Diagonal((0.0115, 0.0115, 0.007, 1.0)), 8, 5)
    return [crown, peak, weigh(plain("cap_button", button, ["cap"]), "cap")]


# ---------------------------------------------------------------- hair

def lock(bm: bmesh.types.BMesh, pts: list, half: float, out, flat: float = 0.36) -> None:
    """One lock of hair through `pts` (root to tip): wide at the root's side, swelling a little and
    then running to a point, with a ridge along its outside (`out` points away from the head)."""
    path = []
    n = 6
    p = [Vector(q) for q in pts]
    for i in range(n + 1):
        t = i / n
        # A smooth curve through three control points.
        path.append(p[0] * (1 - t) ** 2 + p[1] * (2 * t * (1 - t)) + p[2] * t ** 2)
    path = [under_cap(q) for q in path]
    rows = []
    for i, q in enumerate(path[:-1]):
        t = i / n
        d = (path[min(i + 1, n)] - path[max(i - 1, 0)])
        d = d.normalized() if d.length > 1e-6 else Vector((0, 0, -1))
        nor = Vector(out)
        nor = (nor - d * nor.dot(d)).normalized()
        side = d.cross(nor)
        w = half * (0.82 + 0.9 * t * (1.0 - t)) * (1.0 - t ** 2.2) ** 0.8
        h = w * flat
        rows.append([bm.verts.new(q + side * (w * a) + nor * (h * b))
                     for a, b in ((-1.0, -0.15), (-0.55, 0.75), (0.0, 1.15), (0.55, 0.75), (1.0, -0.15), (0.0, -0.8))])
    for a, b in zip(rows, rows[1:]):
        for k in range(6):
            bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]))
    tip = bm.verts.new(path[-1])
    for k in range(6):
        bm.faces.new((rows[-1][k], rows[-1][(k + 1) % 6], tip))
    bm.faces.new(rows[0])


def around_head(deg: float, z: float, out: float = 0.0) -> Vector:
    """A point `out` metres off the skull at height z over the head's centre, `deg` round from the
    face's middle (90 is the tamer's right ear)."""
    a = math.radians(deg)
    k = math.sqrt(max(0.05, 1.0 - (z / HEAD_HALF[2]) ** 2))
    return Vector((HX + (HEAD_HALF[0] * k + out) * math.sin(a), HY + (HEAD_HALF[1] * 1.04 * k + out) * math.cos(a), HZ + z))


def hair(bvh) -> list:
    """Tousled hair pushed out by the cap: a swept fringe, locks before and over the ears, and two
    rows round the back that flare out from under the rim."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.0)
    bmesh.ops.transform(bm, verts=bm.verts, matrix=Matrix.Translation((HX, HY - 0.006, HZ + 0.006))
                        @ Matrix.Diagonal((HEAD_HALF[0] * 1.085, HEAD_HALF[1] * 1.10, HEAD_HALF[2] * 1.04, 1.0)))
    normal = Vector((0.0, 0.42, -1.0)).normalized()
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.0, HY + 0.125, HZ + 0.045),
                                 plane_no=normal, clear_outer=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)], sides=0)
    # Hidden inside the crown: only the part near and under the rim is needed.
    high = [v for v in bm.verts if v.co.z - cap_rim_z(v.co.y) > 0.045]
    bmesh.ops.delete(bm, geom=high, context="VERTS")
    for v in bm.verts:
        v.co = under_cap(v.co)
    shell = base.smooth(weigh(plain("hair", bm, ["hair"]), "head"))
    centre = Vector(HEAD_CENTRE)
    bm = bmesh.new()

    def put(points: list, half: float, flat: float = 0.36) -> None:
        lock(bm, points, half, (points[1] - centre), flat)

    # The fringe: seven locks, big and small, swept to the tamer's left (-x) from a parting over
    # the right eye, ending over the brows so both show.
    for x, tip_x, tip_z, half, lift in ((0.070, 0.099, -0.010, 0.020, 0.010), (0.050, 0.080, 0.030, 0.025, 0.013), (0.030, 0.040, 0.047, 0.016, 0.012),
                                        (0.014, -0.018, 0.027, 0.030, 0.017), (-0.022, -0.064, 0.032, 0.029, 0.016), (-0.054, -0.088, 0.016, 0.024, 0.012),
                                        (-0.072, -0.100, -0.016, 0.018, 0.009)):
        # Rooted under the cap, where the skull is left out: on the round it would have.
        wide = HEAD_HALF[0] * math.sqrt(1.0 - (0.078 / HEAD_HALF[2]) ** 2)
        root = around_head(math.degrees(math.asin(x / wide)), 0.078)
        tip, _n = on_face(bvh, max(-0.095, min(0.095, tip_x)), HZ + tip_z)
        mid = (root + tip) * 0.5 + Vector((0.004 if tip_x > x else -0.004, lift + 0.004, 0.010))
        put([root + Y * 0.004, mid, tip + Y * 0.0065], half, 0.34)
    for s in (1.0, -1.0):
        # Before the ear, down to the cheek; over the ear, swept back; behind it, flicking out.
        put([around_head(66.0 * s, 0.060, 0.004), around_head(68.0 * s, 0.010, 0.020), around_head(63.0 * s, -0.058, 0.004)], 0.019)
        put([around_head(80.0 * s, 0.060, 0.004), around_head(84.0 * s, 0.016, 0.026), around_head(80.0 * s, -0.030, 0.012)], 0.019)
        put([around_head(97.0 * s, 0.056, 0.004), around_head(102.0 * s, 0.022, 0.034), around_head(116.0 * s, -0.008, 0.034)], 0.022)
        put([around_head(118.0 * s, 0.040, 0.004), around_head(121.0 * s, -0.002, 0.034), around_head(131.0 * s, -0.040, 0.036)], 0.026)
        put([around_head(140.0 * s, 0.032, 0.004), around_head(142.0 * s, -0.014, 0.036), around_head(151.0 * s, -0.054, 0.032)], 0.028)
        put([around_head(162.0 * s, 0.026, 0.004), around_head(163.0 * s, -0.022, 0.034), around_head(166.0 * s, -0.066, 0.034)], 0.027)
        # The lower row at the nape, closer in.
        put([around_head(126.0 * s, 0.0, 0.0), around_head(126.0 * s, -0.036, 0.018), around_head(121.0 * s, -0.072, 0.012)], 0.024)
        put([around_head(150.0 * s, -0.010, 0.0), around_head(150.0 * s, -0.052, 0.018), around_head(147.0 * s, -0.092, 0.018)], 0.024)
    put([around_head(180.0, 0.024, 0.004), around_head(178.0, -0.026, 0.036), around_head(184.0, -0.076, 0.030)], 0.026)
    put([around_head(178.0, -0.020, 0.0), around_head(177.0, -0.060, 0.018), around_head(172.0, -0.102, 0.016)], 0.024)
    locks = weigh(plain("hair_locks", bm, ["hair"]), "head")
    return [shell, locks]


# ---------------------------------------------------------------- backpack

PACK = Vector((0.0, -0.176, 1.055))
ROLL = Vector((0.0, -0.186, 1.243))
ROLL_R = 0.044


def backpack() -> list:
    """An adventurer's pack: a full, rounded bag with a flap and a leather pocket, a bottle in a side
    pouch, and a rolled blanket strapped on top (bone `pack`)."""
    c = Cage("pack")
    # (height from the middle, half width, half depth, middle forward)
    rows = []
    for z, rx, ry, dy in ((-0.150, 0.098, 0.040, 0.004), (-0.142, 0.114, 0.054, 0.0), (-0.085, 0.121, 0.062, -0.003), (0.0, 0.119, 0.060, -0.002),
                          (0.080, 0.113, 0.055, 0.0), (0.126, 0.104, 0.048, 0.004), (0.142, 0.084, 0.034, 0.006)):
        rows.append(c.loop(oval(PACK + Vector((0.0, dy, z)), X, Y, rx * PUFF, ry * PUFF, ring_angles(12, 15.0), 3.0), "pack"))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, "pack")
    c.fan(rows[0], PACK - Z * 0.153, "pack", "pack")
    c.fan(rows[-1], PACK + Z * 0.145 + Y * 0.006, "pack", "pack")
    parts = [c.finish()]
    # The flap: over the top and down the back (the side away from the body), with a rounded edge.
    f = Cage("pack_flap")
    way = [(0.030, 0.142, 0.092), (-0.008, 0.155, 0.104), (-0.046, 0.143, 0.112), (-0.069, 0.098, 0.117), (-0.073, 0.050, 0.114), (-0.072, 0.020, 0.090)]
    sheet = []
    for i, (y, z, half) in enumerate(way):
        row = []
        for k in range(5):
            u = -1.0 + 0.5 * k
            drop = 0.016 * abs(u) ** 3 if i < 5 else -0.014 * abs(u) ** 2
            tuck = 0.012 * abs(u) ** 4
            row.append(PACK + Vector((half * u, y + (tuck if i > 1 else 0.0), z - drop)))
        sheet.append(row)
    top = [f.loop(r, "pack") for r in sheet]
    low = []
    for i, r in enumerate(sheet):
        inward = Vector((0.0, 0.0, -1.0)) if i < 2 else Vector((0.0, 0.75, -0.66)) if i == 2 else Vector((0.0, 1.0, 0.0))
        low.append(f.loop([q * 1.0 + inward * 0.011 for q in r], "pack"))
    for a, b in zip(top, top[1:]):
        f.bridge(a, b, "pack", False)
    for a, b in zip(low, low[1:]):
        f.bridge(a, b, "pack", False)
    edge_top = top[0] + [r[-1] for r in top[1:]] + top[-1][-2::-1] + [r[0] for r in top[-2:0:-1]]
    edge_low = low[0] + [r[-1] for r in low[1:]] + low[-1][-2::-1] + [r[0] for r in low[-2:0:-1]]
    f.bridge(edge_top, edge_low, "pack")
    parts.append(f.finish())

    def box(name: str, centre: Vector, half: tuple, colour: str, cuts: int = 1, levels: int = 1) -> None:
        ob = weigh(plain(name, soft_box(centre, half, cuts), [colour]), "pack")
        parts.append(base.smooth(ob, levels) if levels else ob)

    box("pack_pocket", PACK + Vector((0.0, -0.064, -0.078)), (0.078, 0.024, 0.050), "leather")
    box("pack_pocket_lid", PACK + Vector((0.0, -0.070, -0.040)), (0.082, 0.024, 0.017), "leather")
    # The strap that holds the flap down, its buckle.
    bm = bmesh.new()
    pts = [PACK + Vector((0.0, -0.0785, 0.075)), PACK + Vector((0.0, -0.0825, 0.040)), PACK + Vector((0.0, -0.0835, 0.006)), PACK + Vector((0.0, -0.093, -0.020))]
    band(bm, pts, [-Y] * 4, 0.0125, 0.0050)
    # The blanket's two straps.
    for x in (-0.062, 0.062):
        ring = [ROLL + Vector((x, (ROLL_R + 0.0015) * math.cos(a), (ROLL_R + 0.0015) * math.sin(a))) for a in (2.0 * math.pi * k / 12 for k in range(12))]
        band(bm, ring, [(q - ROLL - X * x).normalized() for q in ring], 0.0095, 0.0040, closed=True)
    parts.append(weigh(plain("pack_straps", bm, ["leather"]), "pack"))
    box("pack_buckle", PACK + Vector((0.0, -0.0895, 0.030)), (0.0175, 0.0035, 0.0135), "metal", 0, 0)
    # The blanket: a soft roll, its ends a painted spiral.
    r = Cage("roll")
    before = None
    for x, k in ((-0.128, 0.72), (-0.124, 0.95), (-0.092, 1.03), (-0.062, 0.955), (0.0, 1.04), (0.062, 0.955), (0.092, 1.03), (0.124, 0.95), (0.128, 0.72)):
        ring = r.loop([ROLL + Vector((x, ROLL_R * k * math.cos(a), ROLL_R * k * math.sin(a))) for a in (2.0 * math.pi * j / 18 for j in range(18))], "pack")
        if before:
            r.bridge(before, ring, "roll")
        else:
            r.fan(ring, ROLL + X * -0.124, "pack", "roll_end")
        before = ring
    r.fan(before, ROLL + X * 0.124, "pack", "roll_end")
    parts.append(r.finish(0))
    # The pouch and the bottle, on the tamer's left.
    box("pack_pouch", PACK + Vector((-0.128, 0.004, -0.088)), (0.026, 0.036, 0.050), "pack")
    b = Cage("bottle")
    before = None
    at = PACK + Vector((-0.132, 0.004, -0.060))
    prof = [(0.0, 0.0235, "bottle"), (0.070, 0.0235, "bottle"), (0.084, 0.0170, "bottle"), (0.088, 0.0125, "metal"), (0.104, 0.0125, "metal"), (0.107, 0.0095, "metal")]
    for i, (z, rad, _m) in enumerate(prof):
        ring = b.loop(oval(at + Z * z, X, Y, rad, rad, ring_angles(8)), "pack")
        if before:
            b.bridge(before, ring, prof[i - 1][2])
        before = ring
    b.fan(before, at + Z * 0.108, "pack", "metal")
    parts.append(b.finish(0))
    return parts


## Below this height the straps are the thin ones that run back under the arms.
THIN_STRAP_TOP = 1.125


def straps(bvh, coat: bpy.types.Object) -> list:
    """Two wide leather straps from the pack over the shoulders and down the chest, each with a buckle
    where the thin strap takes over that runs back under the arm to the pack's foot."""
    bm = bmesh.new()
    buckles = bmesh.new()
    # The jacket without its sleeves: at rest a sleeve's inner side lies inside the wide body, so the
    # first cloth outwards from the middle would be the sleeve.
    on_arm = {coat.vertex_groups[g + t].index for g in ("upper_arm.", "forearm.") for t in "LR"}
    sleeve = {v.index for v in coat.data.vertices if sum(g.weight for g in v.groups if g.group in on_arm) > HOLE_SHARE + 0.03}
    trunk = [tuple(p.vertices) for p in coat.data.polygons if not sleeve.intersection(p.vertices)]
    cloth = BVHTree.FromPolygons([v.co for v in coat.data.vertices], trunk)
    for s in (-1.0, 1.0):
        pts, nor = [], []
        for k in range(13):
            deg = -34.0 + 226.0 * k / 12
            a = math.radians(deg)
            x = (0.080 + 0.006 * math.cos(a)) * s
            p, n = surface(bvh, (x, 0.0, 1.135), (0.0, math.cos(a), math.sin(a)))
            n = Vector((n.x * 0.5, n.y, n.z)).normalized()
            pts.append(p + n * 0.0035)
            nor.append(n)
        band(bm, pts, nor, 0.0185, 0.0062)
        low, low_nor = [pts[0] + nor[0] * 0.001], [nor[0]]
        for k in range(1, 12):
            t = k / 11.0
            a = math.radians(40.0 + 118.0 * t)
            p, n = surface(cloth, (0.0, 0.0, pts[0].z - 0.006 - 0.125 * ease(t / 0.36)), (s * math.sin(a), math.cos(a), 0.0))
            low.append(p + n * 0.0080)
            low_nor.append(n)
        band(bm, low, low_nor, 0.0085, 0.0040)
        i = 0
        base._merge(buckles, soft_box((0, 0, 0), (0.0215, 0.0125, 0.0045), 0))
        buckles.verts.ensure_lookup_table()
        m = oriented(pts[i] + nor[i] * 0.0072, (1.0, 1.0, 1.0), nor[i], (0.0, 0.0, 1.0))
        for v in buckles.verts[-8:]:
            v.co = m @ v.co

    bmesh.ops.recalc_face_normals(buckles, faces=buckles.faces)
    near = KDTree(len(coat.data.vertices))
    for v in coat.data.vertices:
        near.insert(v.co, v.index)
    near.balance()

    def strap_weights(co) -> dict:
        # On the jacket the straps move exactly as the cloth under them does; the part behind the
        # shoulders eases onto the backpack's bone.
        if co.z < THIN_STRAP_TOP:
            # The body's cloth straight under it.
            hit, _n, face_at, _d = cloth.ray_cast(Vector((0.0, 0.0, co.z)), Vector((co.x, co.y, 0.0)).normalized())
            under = [(1.0 / ((coat.data.vertices[i].co - hit).length + 1e-4), i) for i in trunk[face_at]]
        else:
            under = [(1.0, near.find(co)[1])]
        w: dict = {}
        for share, i in under:
            for g in coat.data.vertices[i].groups:
                bone = coat.vertex_groups[g.group].name
                w[bone] = w.get(bone, 0.0) + g.weight * share / sum(q for q, _i in under)
        if co.y < -0.085:
            w = mix_weights(w, {"pack": 1.0}, ease((-co.y - 0.085) / 0.035))
        return {b: v for b, v in w.items() if v > 0.0}

    return [weigh(plain("straps", bm, ["leather"]), strap_weights), weigh(plain("strap_buckles", buckles, ["metal"]), strap_weights)]


def belt_ball() -> list:
    """A Tamer Ball in its gold ring, clipped to the tamer's left hip under the jacket's hem."""
    at = Vector((-0.080, 0.102, 0.836))
    out = Vector((-0.42, 0.90, 0.05)).normalized()
    m = oriented(at + out * 0.014, (1.0, 1.0, 1.0), out)
    ball = ellipsoid(m @ Matrix.Diagonal((0.0265, 0.0265, 0.0265, 1.0)), 12, 8)
    gem = weigh(plain("belt_ball", ball, ["ball"]), "hips")
    bm = bmesh.new()
    ring = [m @ Vector((0.0265 * math.cos(a), 0.0265 * math.sin(a), 0.004)) for a in (2.0 * math.pi * k / 14 for k in range(14))]
    band(bm, ring, [(q - m.translation).normalized() for q in ring], 0.0045, 0.0032, closed=True)
    top = m @ Vector((0.0, 0.024, 0.0))
    band(bm, [top - out * 0.012 + Z * 0.020, top + Z * 0.012 - out * 0.002, top], [out] * 3, 0.0065, 0.0032)
    return [gem, weigh(plain("belt_ring", bm, ["metal"]), "hips")]


# ---------------------------------------------------------------- the whole kid

## What share of its triangles each part keeps after smoothing (its name before the first dot): the
## smoothing spreads them evenly, this takes them back where the surface is nearly flat or hardly bends.
KEEP = {"jacket": 0.88, "shorts": 0.80, "shoe": 0.50, "leg": 0.62, "finger0": 0.80, "finger1": 0.80, "finger2": 0.80, "finger3": 0.80,
        "cap": 0.82, "cap_peak": 0.70, "pack": 0.70, "pack_flap": 0.60, "pack_pocket": 0.6, "pack_pocket_lid": 0.6, "pack_pouch": 0.6,
        "belt_ring": 0.5, "collar": 0.62, "neck": 0.6, "laces": 0.7}


def thin(ob: bpy.types.Object) -> bpy.types.Object:
    """Takes out the triangles KEEP says the part can do without, the flattest places first."""
    share = KEEP.get(ob.name.split(".")[0], 1.0)
    if share >= 1.0:
        return ob
    mod = ob.modifiers.new("Thin", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = share
    mod.use_collapse_triangulate = False
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob


def build_parts() -> list:
    """Every part of the kid, smoothed and weighted to its bones."""
    coat = jacket()
    head_ob = head()
    parts = [coat, head_ob, neck(), ear(1.0), ear(-1.0), collar(), neckline(), shorts()]
    head_bvh = bvh_of(head_ob)
    parts += face(head_bvh)
    parts += hair(head_bvh)
    parts += cap()
    coat_bvh = bvh_of(coat)
    parts += zip_line(coat_bvh)
    parts += straps(coat_bvh, coat)
    parts += backpack()
    parts += belt_ball()
    for s, tag in ((-1.0, "L"), (1.0, "R")):
        parts.append(leg(s, tag))
        parts += hand(s, tag)
        parts += shoe(s, tag)
    return [thin(p) for p in parts]


FACE_EGG = base.FACE_EGG
FACE_COLOURS = ("skin", "eye", "dark", "brow", "lip", "skin_shade")


def face_shapes(ob: bpy.types.Object) -> dict:
    """The mesh shapes SHAPES tells of. Their groups go into `head` (there are no such bones). Returns
    how many points each moves."""
    head = ob.vertex_groups["head"]
    ob.shape_key_add(name="Basis", from_mix=False)
    moved = {}
    for name, pairs in SHAPES.items():
        group = ob.vertex_groups[SHAPE_GROUPS[name]]
        near = KDTree(len(pairs))
        for i, (co, _to) in enumerate(pairs):
            near.insert(co, i)
        near.balance()
        shape = ob.shape_key_add(name=name, from_mix=False)
        shares = {v.index: g.weight for v in ob.data.vertices for g in v.groups if g.group == group.index and g.weight > 0.0}
        for i, share in shares.items():
            co = ob.data.vertices[i].co
            _at, which, off = near.find(co)
            assert off < 1e-4, "a point of the shape %s is not where face() put it" % name
            shape.data[i].co = co.lerp(pairs[which][1], share)
            head.add([i], share, "ADD")
        shape.value = 0.0
        ob.vertex_groups.remove(group)
        moved[name] = len(shares)
    return moved


## Colours whose shading normals are evened out over their neighbours, how many times over: the shade
## then falls across a garment or a limb in one clean curve, the folds being painted.
EVEN = {"jacket": 14, "shorts": 14, "skin": 5, "sock": 4, "pack": 4, "cap": 5}


def evened(me: bpy.types.Mesh, kind: dict) -> list:
    """Each point's normal averaged with its neighbours' of the same colour, as EVEN says."""
    normals = [v.normal.copy() for v in me.vertices]
    friends: dict = {}
    for e in me.edges:
        a, b = e.vertices
        if kind.get(a) == kind.get(b) and kind.get(a) in EVEN:
            friends.setdefault(a, []).append(b)
            friends.setdefault(b, []).append(a)
    for turn in range(max(EVEN.values())):
        now = {}
        for i, near in friends.items():
            if turn < EVEN[kind[i]]:
                total = normals[i] + sum((normals[k] for k in near), Vector()) / len(near)
                # A hem folded back on itself has neighbours that look the other way: left as it is.
                if total.length > 0.6:
                    now[i] = total.normalized()
        for i, n in now.items():
            normals[i] = n
    return normals


def shading_normals(ob: bpy.types.Object) -> int:
    """The normals the toon light sees: the face (skin, eyes and the drawn lines) takes a smooth
    egg's, so its shade is one clean drawn shape, only the nose keeping some of its own; the hair
    leans towards one round mass, so its locks shade together; cloth and limbs are evened out (EVEN).
    Returns how many points of the face and hair it changed."""
    me = ob.data
    groups = {ob.vertex_groups[g].index for g in ("head", *SHAPE_GROUPS.values())}
    kind: dict = {}
    for poly in me.polygons:
        name = me.materials[poly.material_index].name
        for v in poly.vertices:
            kind[v] = name
    centre = Vector(HEAD_CENTRE)
    even = evened(me, kind)
    normals = []
    changed = 0
    for v in me.vertices:
        n = even[v.index].copy()
        name = kind.get(v.index, "")
        d = v.co - centre
        if name in FACE_COLOURS and any(g.group in groups and g.weight > 0.99 for g in v.groups):
            # Front of the head, not the ears, not under the chin.
            w = ease((d.y + 0.02) / 0.07) * ease((0.092 - abs(d.x)) / 0.02) * ease((d.z + 0.128) / 0.03)
            if name != "skin":
                w = 1.0
            w *= 1.0 - 0.72 * bump((d.x / 0.0110) ** 2 + ((d.z + 0.044) / 0.014) ** 2)
            if w > 0.0:
                egg = Vector((d.x / FACE_EGG[0] ** 2, d.y / FACE_EGG[1] ** 2, d.z / FACE_EGG[2] ** 2)).normalized()
                n = n.lerp(egg, w).normalized()
                changed += 1
        elif name == "hair":
            mass = Vector((d.x / 0.0145, d.y / 0.0165, (d.z + 0.02) / 0.03)).normalized()
            n = n.lerp(mass, 0.5).normalized()
            changed += 1
        normals.append(n)
    me.normals_split_custom_set_from_vertices(normals)
    return changed


# ---------------------------------------------------------------- unwrap

## How much more texture each colour gets than the body's cloth (the face is looked at most).
DETAIL = {"skin": 1.0, "cap": 1.7, "hair": 1.25, "eye": 5.0, "dark": 1.0, "brow": 1.5, "lip": 1.5, "roll_end": 1.3, "leather": 1.2}
FACE_DETAIL = 2.2


def unwrap(ob: bpy.types.Object) -> None:
    """One unwrap for the whole body, the face, eyes, cap and hair scaled up before packing."""
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.003, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    head_group = ob.vertex_groups["head"].index
    uv = me.uv_layers.active.data
    on_head = [any(g.group == head_group and g.weight > 0.99 for g in v.groups) for v in me.vertices]
    for poly in me.polygons:
        name = me.materials[poly.material_index].name
        k = DETAIL.get(name, 1.0)
        if name == "skin" and all(on_head[v] for v in poly.vertices):
            k = FACE_DETAIL
        if k != 1.0:
            for i in poly.loop_indices:
                uv[i].uv = uv[i].uv * k
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.003, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------- the paint

## Hand-placed folds, on the tamer's right (the paint mirrors them): from, to, width, strength.
JACKET_FOLDS = [
    # From the armpit over the chest and the back, inside the elbow, over the hem's ribbing.
    ((0.142, 0.056, 1.130), (0.078, 0.104, 1.070), 0.021, 0.7), ((0.142, -0.055, 1.130), (0.088, -0.097, 1.062), 0.022, 0.55),
    ((0.150, 0.026, 1.055), (0.128, 0.078, 0.975), 0.020, 0.45),
    ((0.052, 0.116, 0.914), (0.046, 0.121, 0.972), 0.012, 0.85), ((0.108, 0.094, 0.914), (0.112, 0.092, 0.982), 0.013, 0.9),
    ((0.150, -0.030, 0.914), (0.150, -0.036, 0.980), 0.013, 0.85), ((0.082, -0.108, 0.914), (0.076, -0.111, 0.976), 0.013, 0.85),
    ((0.150, 0.040, 1.006), (0.220, 0.050, 1.018), 0.012, 1.0), ((0.160, 0.044, 1.046), (0.208, 0.052, 1.062), 0.011, 0.7),
    ((0.232, -0.010, 1.032), (0.206, -0.052, 1.008), 0.012, 0.6), ((0.204, 0.050, 1.196), (0.214, 0.050, 1.112), 0.014, 0.55),
    ((0.203, -0.050, 1.196), (0.212, -0.052, 1.112), 0.014, 0.55),
]
SHORTS_FOLDS = [
    # Out from the crotch, front and back; over the hip; up from the hem.
    ((0.008, 0.106, 0.752), (0.080, 0.110, 0.728), 0.014, 0.9), ((0.012, 0.094, 0.716), (0.056, 0.100, 0.640), 0.014, 0.9),
    ((0.010, -0.112, 0.744), (0.082, -0.107, 0.716), 0.015, 0.9), ((0.014, -0.096, 0.704), (0.066, -0.096, 0.636), 0.014, 0.8),
    ((0.052, 0.112, 0.820), (0.140, 0.064, 0.786), 0.014, 0.5), ((0.152, -0.064, 0.712), (0.154, -0.058, 0.616), 0.014, 0.55),
    ((0.066, 0.092, 0.548), (0.074, 0.094, 0.606), 0.012, 0.65), ((0.126, -0.076, 0.548), (0.130, -0.074, 0.604), 0.012, 0.65),
]
## The jacket's tee shows above this height between its open fronts.
ZIP_TOP = 1.178
## Warm spots on the skin: (centre on the tamer's right, radius, strength); shade spots likewise.
BLUSH = [((0.055, HY + 0.092, HZ - 0.046), 0.034, 0.72), ((0.112, HY - 0.006, HZ - 0.016), 0.030, 0.45),
         ((HIP_X, 0.056, KNEE_Z + 0.012), 0.050, 0.38), ((WRIST[0] + 0.012, 0.0, WRIST[2] - 0.075), 0.032, 0.3),
         ((WRIST[0] - 0.008, 0.0, WRIST[2] - 0.135), 0.036, 0.28), ((ELBOW[0], -0.05, ELBOW[2] - 0.06), 0.045, 0.25)]
EAR_SHADE = [((0.1220, HY - 0.001, HZ - 0.018), 0.0230, 0.5)]
NOSE_STROKE = [(-0.0010, -0.0082, 0.0066, 0.75), (0.0046, -0.0072, 0.0062, 0.75), (0.0084, -0.0020, 0.0052, 0.45), (-0.0062, -0.0066, 0.0042, 0.35)]


class KidPainter(Painter):
    """The bake shader of one colour (see PAINT): brush patches, prints, folds, coloured shade in the
    creases, light on the turned edges; or (build_normal) its relief alone, for the normal map."""

    def __init__(self, mat: bpy.types.Material) -> None:
        super().__init__(mat)
        self.absx = self.math("ABSOLUTE", self.x)
        both = self.node("ShaderNodeCombineXYZ")
        self.link(self.absx, both.inputs[0])
        self.link(self.y, both.inputs[1])
        self.link(self.z, both.inputs[2])
        self.both = both.outputs[0]
        self._relief: dict = {}

    # small maths
    def add(self, *xs):
        out = xs[0]
        for x in xs[1:]:
            out = self.math("ADD", out, x)
        return out

    def mul(self, *xs):
        out = xs[0]
        for x in xs[1:]:
            out = self.math("MULTIPLY", out, x)
        return out

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def both_of(self, *xs):
        out = xs[0]
        for x in xs[1:]:
            out = self.math("MINIMUM", out, x)
        return out

    def any_of(self, *xs):
        out = xs[0]
        for x in xs[1:]:
            out = self.math("MAXIMUM", out, x)
        return out

    def less(self, v, limit: float, soft: float = 0.0006):
        """1 where v < limit, with a drawn (slightly soft) edge."""
        return self.ramp(v, limit + soft, limit - soft)

    def more(self, v, limit: float, soft: float = 0.0006):
        return self.ramp(v, limit - soft, limit + soft)

    def stroke(self, v, half: float, soft: float = 0.0006):
        """1 within `half` of v = 0."""
        return self.less(self.math("ABSOLUTE", v), half, soft)

    def vec(self, op: str, a, b=None, out: str = "Vector"):
        n = self.node("ShaderNodeVectorMath", operation=op)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (tuple, list, Vector)):
                n.inputs[i].default_value = tuple(v)
            else:
                self.link(v, n.inputs[i])
        return n.outputs[out]

    def to_segment(self, a, b, pos=None):
        """The distance from the point being painted to the segment a-b."""
        a, b = Vector(a), Vector(b)
        rel = self.vec("SUBTRACT", pos or self.both, a)
        ab = b - a
        t = self.math("DIVIDE", self.vec("DOT_PRODUCT", rel, ab, "Value"), ab.length_squared)
        t = self.math("MINIMUM", self.math("MAXIMUM", t, 0.0), 1.0)
        scale = self.node("ShaderNodeVectorMath", operation="SCALE")
        scale.inputs[0].default_value = tuple(ab)
        self.link(t, scale.inputs["Scale"])
        return self.vec("LENGTH", self.vec("SUBTRACT", rel, scale.outputs[0]), None, "Value")

    def near_both(self, centre, radius: float):
        """near(), the same on both sides of the body."""
        return self.ramp(self.vec("DISTANCE", self.both, centre, "Value"), radius, 0.0)

    def folds(self, strokes: list):
        """The cloth's folds: a valley along each stroke with a soft ridge either side."""
        out = None
        for a, b, width, amount in strokes:
            d = self.math("DIVIDE", self.to_segment(a, b), width * 2.3)
            r = self.node("ShaderNodeValToRGB")
            ramp = r.color_ramp
            ramp.interpolation = "EASE"
            for at, v in ((0.0, 0.14), (0.50, 0.45), (0.76, 0.525), (1.0, 0.5)):
                e = ramp.elements[0] if at == 0.0 else ramp.elements[-1] if at == 1.0 else ramp.elements.new(at)
                e.position = at
                e.color = (v, v, v, 1.0)
            self.link(d, r.inputs[0])
            h = self.mul(self.math("SUBTRACT", r.outputs[0], 0.5), amount)
            out = h if out is None else self.add(out, h)
        return out

    def ellipse(self, u, v, cu: float, cv: float, ru: float, rv: float, soft: float = 0.05):
        """1 inside an ellipse."""
        a = self.math("DIVIDE", self.sub(u, cu), ru)
        b = self.math("DIVIDE", self.sub(v, cv), rv)
        r = self.math("SQRT", self.add(self.mul(a, a), self.mul(b, b)))
        return self.ramp(r, 1.0 + soft, 1.0 - soft), r

    def crest(self, u, v, r: float):
        """1 on the game's horned crest, `u`, `v` metres from its middle and about `r` tall and wide
        each way: two horns sweeping up from a point, a small diamond between them."""
        side = self.node("ShaderNodeCombineXYZ")
        self.link(self.math("ABSOLUTE", u), side.inputs[0])
        self.link(v, side.inputs[1])
        at, soft = side.outputs[0], r * 0.035
        horn = None
        way = ((0.0, -0.66), (0.40, -0.40), (0.68, 0.04), (0.74, 0.62))
        for (a, b), half in zip(zip(way, way[1:]), (0.200, 0.165, 0.105)):
            part = self.less(self.to_segment((a[0] * r, a[1] * r, 0.0), (b[0] * r, b[1] * r, 0.0), at), half * r, soft)
            horn = part if horn is None else self.any_of(horn, part)
        far = self.add(self.math("DIVIDE", self.math("ABSOLUTE", u), 0.23 * r), self.math("DIVIDE", self.math("ABSOLUTE", self.sub(v, 0.22 * r)), 0.36 * r))
        return self.any_of(horn, self.less(far, 1.0, 0.06))

    # relief
    def height(self, name: str):
        """The relief of colour `name` as a height around 0 (roughly -0.5 to 0.5), or None."""
        if name in self._relief:
            return self._relief[name]
        h = self._height(PAINT[name].get("relief"))
        self._relief[name] = h
        return h

    def _height(self, kind):
        if kind is None:
            return None
        front = self.more(self.y, 0.0, 0.004)
        if kind == "jacket":
            h = self.folds(JACKET_FOLDS)
            # Seams: down the sides and sleeves, round the armholes; the yoke's edge; the pockets.
            side = self.mul(self.stroke(self.y, 0.0014, 0.0012), self.less(self.absx, 0.17, 0.004))
            pocket = self.mul(self.less(self.to_segment((0.056, 0.120, 1.002), (0.094, 0.104, 0.946)), 0.0024, 0.0014), front)
            return self.sub(h, self.mul(self.any_of(side, pocket, self.stroke(self.yoke_line(), 0.0040, 0.0014)), 0.35))
        if kind == "shorts":
            h = self.folds(SHORTS_FOLDS)
            fly = self.mul(self.stroke(self.sub(self.x, 0.004), 0.0014, 0.0012), front, self.more(self.z, 0.765, 0.003))
            return self.sub(h, self.mul(self.any_of(fly, self.cargo_seams()), 0.35))
        if kind == "rib":
            # Ribbing round the body (cuffs, hem, socks) or fanning round the neck.
            angle = self.math("ARCTAN2", self.y, self.sub(self.absx, 0.0))
            arm = self.more(self.absx, 0.165, 0.002)
            round_arm = self.math("ARCTAN2", self.y, self.sub(self.absx, ELBOW[0]))
            round_leg = self.math("ARCTAN2", self.y, self.sub(self.absx, HIP_X))
            low = self.less(self.z, 0.3, 0.01)
            body = self.math("SINE", self.mul(angle, 70.0))
            pick = self.mixf(self.mixf(body, self.math("SINE", self.mul(round_arm, 26.0)), arm), self.math("SINE", self.mul(round_leg, 24.0)), low)
            plain_collar = self.less(self.z, 1.2, 0.004)
            return self.mul(pick, 0.32, plain_collar)
        if kind == "pack":
            return self.mul(self.noise(0.05, detail=2.0), 0.5)
        if kind == "leather":
            return self.mul(self.noise(0.012, detail=3.0), 0.6)
        if kind == "roll":
            return self.mul(self.noise(0.02, (0.4, 1.0, 1.0), 2.0), 0.9)
        if kind == "cap":
            angle = self.cap_angle()
            panels = self.math("ABSOLUTE", self.math("SINE", self.mul(angle, 3.0)))
            h = self.cap_height()
            seam = self.mul(self.ramp(panels, 0.055, 0.0), self.more(h, 0.012, 0.002),
                            self.less(self.y, CAP_CENTRE.y + 0.055, 0.004))
            band_ = self.stroke(self.sub(h, 0.0125), 0.0012, 0.0012)
            return self.mul(self.any_of(seam, band_), -0.8)
        if kind == "shoe":
            stitch = self.stroke(self.sub(self.toe_line(), 0.0), 0.0012, 0.0010)
            return self.mul(stitch, -0.7)
        if kind == "sole":
            groove = self.stroke(self.sub(self.z, 0.0215), 0.0011, 0.0010)
            tread = self.mul(self.math("SINE", self.mul(self.y, 520.0)), self.less(self.z, 0.010, 0.002), 0.3)
            return self.sub(tread, self.mul(groove, 0.7))
        if kind == "hair":
            return self.mul(self.noise(0.010, (4.0, 4.0, 0.30), 2.0), 1.4)
        raise ValueError("no relief called %s" % kind)

    def mixf(self, a, b, fac):
        n = self.node("ShaderNodeMix", data_type="FLOAT")
        self.link(fac, n.inputs[0])
        for i, v in ((2, a), (3, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.link(v, n.inputs[i])
        return n.outputs[0]

    # lines of the pattern pieces
    def yoke_line(self):
        """Height over the yoke's edge: across the chest and back, rising to the sleeve's top."""
        return self.sub(self.z, self.add(1.158, self.mul(self.absx, 0.30)))

    def cargo_seams(self):
        """The outline of the pocket and its flap on the side of each leg."""
        out = self.more(self.absx, 0.135, 0.003)
        du, dv = self.math("ABSOLUTE", self.sub(self.y, 0.004)), self.sub(self.z, 0.632)
        edge = self.sub(self.any_of(self.sub(du, 0.043), self.sub(self.math("ABSOLUTE", dv), 0.043)), 0.0)
        frame = self.stroke(edge, 0.0013, 0.0010)
        flap = self.both_of(self.stroke(self.sub(dv, 0.020), 0.0014, 0.0010), self.less(du, 0.043))
        return self.mul(self.any_of(frame, flap), out)

    def cap_angle(self):
        return self.math("ARCTAN2", self.sub(self.x, CAP_CENTRE.x), self.sub(self.y, CAP_CENTRE.y))

    def cap_height(self):
        """Height over the cap's (tipped) rim."""
        return self.sub(self.z, self.add(CAP_RIM, self.mul(self.sub(self.y, CAP_CENTRE.y), CAP_TILT * 0.8)))

    def toe_line(self):
        """Under 0 on the shoe's cream toe bumper."""
        side = self.sub(self.absx, HIP_X)
        return self.sub(self.add(0.118, self.mul(self.math("ABSOLUTE", side), 0.35), self.mul(self.sub(self.z, 0.05), 0.9)), self.y)

    # colour
    def prints(self, name: str, c):
        """What is drawn on a colour: the yoke and the tee, pockets, stripes, the crest, the eyes."""
        front = self.more(self.y, 0.0, 0.004)
        if name == "jacket":
            line = self.yoke_line()
            c = self.mix(c, COLOURS["yoke"], self.more(line, 0.0))
            c = self.mix(c, COLOURS["trim"], self.stroke(line, 0.0036))
            pocket = self.mul(self.less(self.to_segment((0.056, 0.120, 1.002), (0.094, 0.104, 0.946)), 0.0048), front)
            c = self.mix(c, COLOURS["trim"], pocket)
            c = self.mix(c, COLOURS["trim"], self.mul(self.crest(self.sub(self.x, -0.036), self.sub(self.z, 1.112), 0.0145), front))
            # Between the open fronts, the tee, with the jacket's shade along its edge.
            open_ = self.sub(self.absx, self.mul(self.sub(self.z, ZIP_TOP), 0.46))
            gate = self.mul(front, self.more(self.z, ZIP_TOP - 0.001))
            c = self.mix(c, COLOURS["trim"], self.mul(self.less(open_, 0.0045), gate))
            tee = self.shade(COLOURS["tee"], self.mul(self.ramp(open_, -0.016, 0.0), -0.45))
            c = self.mix(c, tee, self.mul(self.less(open_, 0.0), gate))
            # The jacket's inner edge at the neck, seen past the collar: in the tee's shade.
            around = self.math("SQRT", self.add(self.mul(self.x, self.x), self.mul(self.y, self.y)))
            return self.mix(c, self.shade(COLOURS["tee"], -0.3), self.mul(self.less(around, 0.0640), self.more(self.z, 1.276)))
        if name == "shorts":
            side = self.more(self.absx, 0.135, 0.003)
            du, dv = self.math("ABSOLUTE", self.sub(self.y, 0.004)), self.sub(self.z, 0.632)
            inside = self.mul(self.less(du, 0.043), self.less(self.math("ABSOLUTE", dv), 0.043), side)
            c = self.shade(c, self.mul(inside, 0.12))
            c = self.shade(c, self.mul(self.cargo_seams(), -0.4))
            fly = self.mul(self.stroke(self.sub(self.x, 0.004), 0.0014), front, self.more(self.z, 0.765, 0.003))
            c = self.shade(c, self.mul(fly, -0.4))
            hem = self.mul(self.less(self.z, 0.5395), self.more(self.z, 0.5025))
            return self.shade(c, self.mul(hem, 0.35))
        if name == "sock":
            return self.mix(c, COLOURS["sock_band"], self.any_of(self.stroke(self.sub(self.z, 0.240), 0.0046), self.stroke(self.sub(self.z, 0.224), 0.0046)))
        if name == "shoe":
            toe = self.mul(self.less(self.toe_line(), 0.0), self.less(self.z, 0.082))
            c = self.mix(c, COLOURS["shoe_dark"], self.mul(self.less(self.y, -0.052), self.more(self.z, 0.034)))
            side = self.sub(self.y, self.mul(self.sub(self.z, 0.06), -0.55))
            bars = self.any_of(self.stroke(self.sub(side, 0.020), 0.0052), self.stroke(self.add(side, -0.002), 0.0052))
            c = self.mix(c, COLOURS["trim"], self.mul(bars, self.less(self.z, 0.098), self.more(self.math("ABSOLUTE", self.sub(self.absx, HIP_X)), 0.027, 0.002)))
            c = self.mix(c, COLOURS["sock_band"], self.mul(self.stroke(self.sub(self.absx, HIP_X), 0.0105), self.less(self.y, -0.060), self.more(self.z, 0.062)))
            return self.mix(c, COLOURS["sole"], toe)
        if name == "sole":
            return self.mix(c, COLOURS["sock_band"], self.stroke(self.sub(self.z, 0.0290), 0.0022))
        if name == "cap":
            h = self.cap_height()
            down = self.node("ShaderNodeSeparateXYZ")
            self.link(self.normal, down.inputs[0])
            c = self.mix(c, COLOURS["cap_under"], self.mul(self.ramp(down.outputs["Z"], -0.15, -0.45), self.less(h, 0.012, 0.003)))
            c = self.mix(c, COLOURS["trim"], self.mul(self.stroke(self.sub(h, 0.0125), 0.0024), self.less(self.y, CAP_CENTRE.y + 0.135, 0.002)))
            u, v = self.sub(self.x, CAP_CENTRE.x), self.sub(self.z, CAP_RIM + 0.0215 + 0.0385)
            c = self.mix(c, COLOURS["trim"], self.mul(self.crest(u, v, 0.0265), self.more(self.y, CAP_CENTRE.y + 0.06, 0.002)))
            # Air holes, one a panel.
            wave = self.math("SINE", self.mul(self.cap_angle(), 3.0))
            hole = self.mul(self.more(self.math("ABSOLUTE", wave), 0.992, 0.004), self.stroke(self.sub(h, 0.066), 0.0034, 0.0010))
            return self.mix(c, COLOURS["cap_under"], self.mul(hole, self.less(self.y, CAP_CENTRE.y + 0.05)))
        if name == "leather":
            u, v = self.x, self.sub(self.z, PACK.z - 0.087)
            gate = self.less(self.y, PACK.y - 0.078, 0.001)
            mark = self.crest(u, v, 0.0215)
            return self.mix(c, COLOURS["metal"], self.mul(mark, gate))
        if name == "roll":
            bands = self.any_of(self.stroke(self.sub(self.absx, 0.104), 0.0040), self.stroke(self.sub(self.absx, 0.030), 0.0050), self.stroke(self.sub(self.absx, 0.018), 0.0022))
            return self.mix(c, COLOURS["roll_end"], bands)
        if name == "roll_end":
            du, dv = self.sub(self.y, ROLL.y), self.sub(self.z, ROLL.z)
            r = self.math("SQRT", self.add(self.mul(du, du), self.mul(dv, dv)))
            turn = self.math("DIVIDE", self.math("ARCTAN2", dv, du), 2.0 * math.pi)
            ring = self.math("FRACT", self.add(self.math("DIVIDE", r, 0.0095), turn))
            return self.mix(c, COLOURS["roll"], self.ramp(self.math("ABSOLUTE", self.sub(ring, 0.5)), 0.24, 0.32))
        if name == "ball":
            c = self.mix(c, hexc("9fd0ff"), self.mul(self.ramp(self.z, 0.835, 0.866), 0.6))
            return self.mix(c, (1.0, 1.0, 1.0), self.near((-0.096, 0.143, 0.858), 0.011))
        if name == "eye":
            return self.eye(c)
        return c

    def eye(self, c):
        """The drawn eye: white under the lid's soft shade, a tall iris with a dark rim, dark above
        and glowing below, the pupil and two lights from the same side on both eyes."""
        out = self.sub(self.absx, EYE_X)
        u = self.mul(self.math("SIGN", self.x), out)
        v = self.sub(self.z, HZ + EYE_Z)
        c = self.mix(c, hexc("b9a3a6"), self.mul(self.ramp(v, 0.004, 0.0165), 0.75))
        cu, cv, ru, rv = -0.0012, 0.0006, 0.0140, 0.0178
        rim, far = self.ellipse(out, v, cu, cv, ru, rv, 0.05)
        c = self.mix(c, hexc("16342c"), rim)
        body = self.mix(COLOURS["iris"], hexc("1f5444"), self.ramp(v, -0.002, 0.012))
        body = self.mix(body, hexc("a6e08e"), self.mul(self.ramp(v, -0.003, -0.0135), 0.85))
        c = self.mix(c, body, self.ramp(far, 0.90, 0.80))
        pupil, _f = self.ellipse(out, v, cu, cv + 0.0008, ru * 0.44, rv * 0.50, 0.10)
        c = self.mix(c, hexc("0e1c1a"), pupil)
        big, _f = self.ellipse(u, v, -0.0048, 0.0078, 0.0041, 0.0046, 0.12)
        c = self.mix(c, (1.0, 1.0, 1.0), big)
        small, _f = self.ellipse(u, v, 0.0052, -0.0070, 0.0022, 0.0024, 0.2)
        return self.mix(c, (0.95, 1.0, 0.95), self.mul(small, 0.85))

    def build(self, name: str, image: bpy.types.Image) -> None:
        spec = PAINT[name]
        c = self.mix(COLOURS[name], COLOURS[name], 0.0)
        c = self.prints(name, c)
        stretch = spec.get("stretch", (1.0, 1.0, 1.0))
        if spec["var"]:
            # Brush patches: lighter and warmer, darker and cooler, in two sizes.
            n = self.add(self.mul(self.noise(spec["size"], stretch), 2.0), self.noise(spec["size"] * 0.28, stretch, 2.0))
            tint = self.node("ShaderNodeCombineColor")
            for i, k in enumerate((1.15, 1.0, 0.7)):
                self.link(self.add(1.0, self.mul(n, spec["var"] * k)), tint.inputs[i])
            c = self.mix(c, tint.outputs[0], 1.0, "MULTIPLY")
        if "grad" in spec:
            middle, up, forward = spec["grad"]
            c = self.shade(c, self.add(self.mul(self.sub(self.z, middle), up), self.mul(self.y, forward)))
        relief = self.height(name)
        if relief is not None:
            # Hollows take the coloured shade, ridges catch a little light.
            k = spec["fold_paint"]
            c = self.mix(c, self.mix(c, SHADE, 1.0, "MULTIPLY"), self.mul(self.math("MAXIMUM", self.mul(relief, -1.0), 0.0), 2.2 * k))
            c = self.shade(c, self.mul(self.math("MAXIMUM", relief, 0.0), k))
        if name == "skin":
            for centre, radius, amount in BLUSH:
                c = self.mix(c, COLOURS["blush"], self.mul(self.near_both(centre, radius), amount))
            for centre, radius, amount in EAR_SHADE:
                c = self.mix(c, COLOURS["skin_shade"], self.mul(self.near_both(centre, radius), amount))
            # The face is mostly in the cap's shade: painted a little lighter than the limbs.
            c = self.mix(c, COLOURS["skin_light"], self.mul(self.near(Vector(HEAD_CENTRE) + Vector((0.0, 0.085, -0.025)), 0.125), 0.8))
            tip = MARKS["nose"]
            for at, radius, amount in MARKS["nose_strokes"]:
                c = self.mix(c, COLOURS["skin_shade"], self.mul(self.near(at, radius), amount))
            c = self.mix(c, hexc("f8d2b4"), self.mul(self.near(tip + Vector((-0.0015, 0.001, 0.004)), 0.0048), 0.5))
            low_lip = MARKS["mouth"] + Vector((0.0, 0.0, -0.0085))
            c = self.mix(c, COLOURS["skin_shade"], self.mul(self.near(low_lip, 0.0085), 0.22))
        if name == "hair":
            # Darker at the roots under the cap, lighter towards the tips that stand off the head.
            d = self.vec("SUBTRACT", self.pos, HEAD_CENTRE)
            off = self.vec("LENGTH", self.vec("DIVIDE", d, (0.112, 0.124, 0.138)), None, "Value")
            c = self.mix(c, COLOURS["hair_dark"], self.mul(self.ramp(off, 1.14, 1.0), 0.6))
            c = self.mix(c, COLOURS["hair_light"], self.mul(self.ramp(off, 1.16, 1.42), 0.35))
            band_ = self.add(self.sub(self.z, HZ + 0.050), self.mul(self.sub(self.y, HY), -0.10), self.mul(self.noise(0.012, (1.0, 1.0, 0.3), 1.0), 0.012))
            c = self.mix(c, COLOURS["hair_light"], self.mul(self.ramp(self.math("ABSOLUTE", band_), 0.011, 0.003), 0.55))
        if "sheen" in spec:
            facing = self.vec("DOT_PRODUCT", self.normal, Vector((0.0, 0.25, 0.97)).normalized(), "Value")
            streak = self.add(facing, self.mul(self.noise(0.007, (4.0, 4.0, 0.3), 1.0), 0.30))
            c = self.mix(c, COLOURS["hair_light"], self.mul(self.ramp(streak, 0.30, 0.62), spec["sheen"]))
        if spec["top"]:
            nz = self.node("ShaderNodeSeparateXYZ")
            self.link(self.normal, nz.inputs[0])
            c = self.shade(c, self.mul(nz.outputs["Z"], spec["top"]))
        if spec.get("edge"):
            # Light on the turned edges (cloth folded over, a sole's rim), as a painter picks them out.
            inside = self.node("ShaderNodeAmbientOcclusion", samples=16, only_local=True, inside=True)
            inside.inputs["Distance"].default_value = 0.012
            c = self.shade(c, self.mul(self.ramp(inside.outputs["AO"], 0.92, 0.55), spec["edge"]))
        if spec["ao"]:
            ao = self.node("ShaderNodeAmbientOcclusion", samples=24, only_local=True)
            ao.inputs["Distance"].default_value = 0.07
            open_ = self.ramp(ao.outputs["AO"], 0.12, 0.92)
            if name == "skin":
                # The skin under the painted eye shows in a blink: no crease shade there.
                eye_, _f = self.ellipse(self.sub(self.absx, EYE_X), self.sub(self.z, HZ + EYE_Z), 0.0, 0.0018, EYE_W * 1.12, 0.0215, 0.12)
                open_ = self.math("MAXIMUM", open_, self.mul(eye_, self.ramp(self.y, HY + 0.05, HY + 0.07)))
            soft = self.mix(spec.get("ao_tint", SHADE), (1.0, 1.0, 1.0), open_)
            c = self.mix(c, self.mix((1.0, 1.0, 1.0), soft, spec["ao"]), 1.0, "MULTIPLY")
        emit = self.node("ShaderNodeEmission")
        self.link(c, emit.inputs["Color"])
        self.finish(emit.outputs[0], image)

    def finish(self, shader, image: bpy.types.Image) -> None:
        out = self.node("ShaderNodeOutputMaterial")
        self.link(shader, out.inputs["Surface"])
        tex = self.node("ShaderNodeTexImage")
        tex.image = image
        self.tree.nodes.active = tex

    def build_normal(self, name: str, image: bpy.types.Image) -> None:
        bsdf = self.node("ShaderNodeBsdfPrincipled")
        relief = self.height(name)
        if relief is not None:
            bump_ = self.node("ShaderNodeBump")
            bump_.inputs["Strength"].default_value = 1.0
            bump_.inputs["Distance"].default_value = PAINT[name]["depth"]
            self.link(relief, bump_.inputs["Height"])
            self.link(bump_.outputs["Normal"], bsdf.inputs["Normal"])
        self.finish(bsdf.outputs[0], image)


def bake_paint(ob: bpy.types.Object, name: str, size: int, blend_dir: str) -> bpy.types.Material:
    """Bakes every colour's paint into one texture `<name>-colour` and its relief into one normal map
    `<name>-normal`, then gives the body one matte material with both."""
    return base.bake_paint(ob, name, size, blend_dir, KidPainter)
