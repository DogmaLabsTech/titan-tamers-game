"""The tamer's own model for build_tamer.py: the kid's clothes, face and pack, painted into one texture. (The healer,
the gym leaders and the shopkeeper are made with tamer_body.py; this module takes the measures and the small mesh
tools from there. The head comes from tamer_head.py, the hair from tamer_hair.py, shirt, joggers and shoes from
tamer_clothes.py.)

Style: docs/art-style.md. Blender axes: x is the tamer's right, y forward, z up; feet on z = 0.

How it is made:
1. The head, the shirt, the joggers and the sneakers have the shape of a stylised base model (tamer_head.py), remodelled for
   the game. Neck, socks, hands and pack are drawn here as cages of points (Cage), rounded by a Subdivision Surface.
2. The eyes are one curved patch each on the head, painted (iris, pupil, lights), so nothing can flicker; lashes, brows
   and mouth are drawn strokes on the skin.
3. What moves without a bone is a mesh shape (mesh_shapes()): the face (SHAPES), the breath, the raised shoulders and the
   shirt's hem. grow_ends() then makes the head as big as a kid's.
4. Shoulders, armpits, arms, chest and hands then go where a child has them: tamer_shape.py and tamer_hands.py say where,
   reshape() writes it down and settle() does it, after the paint's layout is made, so the layout stays the same.
5. Paint (KidPainter): each colour gets soft brush patches, a coloured shade in its creases, light edges where the
   cloth turns, hand-placed folds (SHIRT_FOLDS, JOGGERS_FOLDS: short strokes at the elbows, armpits, waist and crotch),
   seams, stripes, strands of hair and the crest on the pack. The folds and seams are also in the normal map; the weave
   is not (its grain tore the toon light's edge).
"""

import heapq
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import tamer_body as base
import tamer_clothes
import tamer_hair
import tamer_head
import tamer_shape
from tamer_body import (HEAD_CENTRE, HIP_X, KNEE_Z, Painter, bvh_of, ease, mirror, oriented, soft_box, surface, weigh)
from tamer_shape import ELBOW, SHOULDER, WRIST

HX, HY, HZ = HEAD_CENTRE
## What the paint's sums take and give: a node's output, a number or a colour.
Value = bpy.types.NodeSocket | float | tuple | None

# ---------------------------------------------------------------- palette


def hexc(code: str) -> tuple:
    """A sRGB hex colour as linear RGB."""
    out = []
    for i in (0, 2, 4):
        c = int(code[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


COLOURS = {name: hexc(code) for name, code in {
    "skin": "ecb490", "blush": "e58a78", "skin_shade": "c07a5c", "skin_light": "f9cda6", "nostril": "8c4f3e",
    "shirt": "b52234", "stripe": "3f4249", "trim": "393c43",
    "joggers": "2e3759", "sock": "e6e6e4",
    "shoe": "212329", "shoe_cap": "353841", "sole": "4c505b", "lace": "5a5e69", "toggle": "7b808b",
    "hair": "261d1e", "hair_light": "3e3331", "hair_shine": "544948",
    "pack": "d8a74c", "leather": "7f4a2b", "roll": "4a8b84", "roll_end": "e9d9b4", "metal": "e2b64c", "bottle": "8fc3cf",
    "eye": "ebe3da", "iris": "3b2318", "dark": "241512", "brow": "2a1c19", "mouth": "6f3029", "gum": "6b2326", "tongue": "db7a6c", "tooth": "f6efe2",
}.items()}

SHADE = (0.60, 0.44, 0.50)
"""What a crease multiplies the paint by at full depth: a warm plum, never grey."""

PAINT = {
    "skin": {"var": 0.03, "size": 0.09, "ao": 0.5, "ao_tint": (0.86, 0.62, 0.54), "top": 0.03},
    "shirt": {"var": 0.025, "size": 0.09, "ao": 0.75, "top": 0.07, "grad": (1.05, 0.35, 0.3), "edge": 0.07,
              "relief": "shirt", "depth": 0.0010, "fold_paint": 0.6},
    "trim": {"var": 0.03, "size": 0.05, "ao": 0.6, "top": 0.06, "relief": "rib", "depth": 0.0014, "fold_paint": 0.35, "edge": 0.10},
    "joggers": {"var": 0.06, "size": 0.08, "ao": 0.7, "top": 0.06, "grad": (0.50, 0.30, 0.3), "edge": 0.16,
                "relief": "joggers", "depth": 0.0014, "fold_paint": 1.1},
    "sock": {"var": 0.03, "size": 0.04, "ao": 0.5, "top": 0.04, "relief": "rib", "depth": 0.0012, "fold_paint": 0.3},
    "shoe": {"var": 0.05, "size": 0.05, "ao": 0.55, "top": 0.16, "relief": "shoe", "depth": 0.0014, "fold_paint": 0.4, "edge": 0.30},
    "sole": {"var": 0.03, "size": 0.04, "ao": 0.5, "top": 0.12, "relief": "sole", "depth": 0.0016, "fold_paint": 0.35, "edge": 0.35},
    "lace": {"var": 0.02, "size": 0.02, "ao": 0.6, "top": 0.10},
    "toggle": {"var": 0.02, "size": 0.02, "ao": 0.4, "top": 0.16, "edge": 0.2},
    "hair": {"var": 0.02, "size": 0.05, "ao": 0.9, "ao_tint": (0.60, 0.52, 0.54), "top": 0.06, "edge": 0.10},
    "pack": {"var": 0.07, "size": 0.07, "ao": 0.75, "top": 0.09, "relief": "pack", "depth": 0.0022, "fold_paint": 0.4, "edge": 0.2},
    "leather": {"var": 0.08, "size": 0.04, "ao": 0.6, "top": 0.08, "relief": "leather", "depth": 0.0012, "fold_paint": 0.4, "edge": 0.3},
    "roll": {"var": 0.06, "size": 0.05, "ao": 0.7, "top": 0.09, "relief": "roll", "depth": 0.002, "fold_paint": 0.4, "edge": 0.16},
    "roll_end": {"var": 0.03, "size": 0.03, "ao": 0.6, "top": 0.05},
    "metal": {"var": 0.04, "size": 0.02, "ao": 0.5, "top": 0.16, "edge": 0.3},
    "bottle": {"var": 0.03, "size": 0.03, "ao": 0.6, "top": 0.12, "edge": 0.15},
    "eye": {"var": 0.0, "size": 0.02, "ao": 0.0, "top": 0.0},
    "dark": {"var": 0.0, "size": 0.02, "ao": 0.0, "top": 0.0},
    "gum": {"var": 0.0, "size": 0.01, "ao": 0.0, "top": 0.0},
    "tongue": {"var": 0.0, "size": 0.01, "ao": 0.0, "top": 0.0},
    "tooth": {"var": 0.0, "size": 0.01, "ao": 0.0, "top": 0.0},
    "brow": {"var": 0.05, "size": 0.01, "ao": 0.0, "top": 0.0},
    "mouth": {"var": 0.0, "size": 0.02, "ao": 0.0, "top": 0.0},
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

    def vert(self, p: Vector, w: dict | str) -> bmesh.types.BMVert:
        v = self.bm.verts.new(Vector(p))
        w = w(Vector(p)) if callable(w) else w
        self.weights.append({w: 1.0} if isinstance(w, str) else dict(w))
        return v

    def loop(self, pts: list, w: dict | str) -> list:
        return [self.vert(p, w) for p in pts]

    def mat(self, name: str) -> int:
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def face(self, verts: list, colour: str) -> None:
        self.bm.faces.new(verts).material_index = self.mat(colour)

    def bridge(self, a: list, b: list, colour: str, closed: bool = True) -> None:
        n = len(a)
        for k in range(n if closed else n - 1):
            j = (k + 1) % n
            self.face((a[k], a[j], b[j], b[k]), colour)

    def fan(self, loop: list, centre: Vector, w: dict | str, colour: str) -> None:
        c = self.vert(centre, w)
        for k in range(len(loop)):
            self.face((loop[k], loop[(k + 1) % len(loop)], c), colour)

    def finish(self, levels: int = 1, front: Vector | None = None) -> bpy.types.Object:
        """`front` (a direction) turns the faces of open sheets to look that way; without it the faces
        look out of the (closed enough) body."""
        self.bm.verts.index_update()
        weights = self.weights
        name = self.name
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if front is not None:
            # Each sheet by itself: a mouth is several, laid over each other.
            left = set(bm.faces)
            while left:
                sheet, waiting = set(), [left.pop()]
                while waiting:
                    f = waiting.pop()
                    sheet.add(f)
                    beside = {g for e in f.edges for g in e.link_faces if g in left}
                    left -= beside
                    waiting += beside
                if sum((f.normal * f.calc_area() for f in sheet), Vector()).dot(Vector(front)) < 0.0:
                    bmesh.ops.reverse_faces(bm, faces=list(sheet))
        elif any(e.is_boundary for e in bm.edges):
            # An open tube has no inside to tell from: its faces look away from its middle (Blender's
            # guess turned the neck inside out).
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


def oval(centre: Vector, u: Vector, v: Vector, ru: float, rv: float, angles: list, power: float = 2.0) -> list:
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


# ---------------------------------------------------------------- socks and straps

def sock(s: float, tag: str) -> bpy.types.Object:
    """The ankle between the joggers' cuff and the shoe."""
    c = Cage("sock." + tag)

    def weights(p: Vector) -> dict:
        foot = ease((0.150 - p.z) / 0.06)
        return {"shin." + tag: 1.0 - foot, "foot." + tag: foot}

    before = None
    for z, rx, ry, dy in ((0.210, 0.0350, 0.0370, -0.001), (0.160, 0.0355, 0.0375, -0.001), (0.120, 0.0370, 0.0390, 0.0), (0.090, 0.0330, 0.0350, 0.0)):
        ring = c.loop(oval((s * HIP_X, dy, z), X, Y, rx * PUFF, ry * PUFF, ring_angles(10, 18.0)), weights)
        if before:
            c.bridge(before, ring, "sock")
        before = ring
    return c.finish()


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


# ---------------------------------------------------------------- hands

## The hand in its own measures (metres): how far down from the wrist, across the palm towards the thumb, out of its back.
## Each finger: its middle across the palm at the knuckle, how far down it starts (the knuckles lie on an arc), its length
## past the knuckle, its half width, how far it leans outwards (degrees).
FINGERS = [(0.0262, 0.0720, 0.0640, 0.0092, 5.0), (0.0088, 0.0755, 0.0715, 0.0095, 1.5),
           (-0.0088, 0.0735, 0.0670, 0.0092, -2.0), (-0.0254, 0.0680, 0.0530, 0.0083, -6.5)]
JOINTS = (0.0, 0.45, 0.76, 1.0)
"""Where a finger bends, as shares of its length: the knuckle, the two joints, the tip."""
REST_CURL = (9.0, 20.0, 14.0)
"""How far each joint bends at rest (degrees): a loose, open hand."""
THUMB = [(0.0165, 0.0215, -0.0020), (0.0320, 0.0370, -0.0075), (0.0520, 0.0455, -0.0125), (0.0690, 0.0470, -0.0165)]
"""The thumb's joints, from inside the palm to its tip (down, across, out)."""
THUMB_R = (0.0150, 0.0118, 0.0102, 0.0082)


def in_hand(s: float, down: float, across: float, out: float) -> Vector:
    """A place in the hand's own measures as a point of the body at rest (palm to the thigh, thumb forwards), where hand() makes
    it: reshape() then takes the hand to the end of the arm (tamer_shape.HAND_SHIFT)."""
    wx, wy, wz = base.WRIST
    return Vector((s * (wx + 0.003 + out), wy + across, wz - down))


def finger_path(finger: tuple, extra: tuple = (0.0, 0.0, 0.0)) -> list:
    """A finger's joints from knuckle to tip as (down, across, out), bent by REST_CURL and `extra`."""
    across, start, length, _r, lean = finger
    at = Vector((start, across, 0.0))
    way, out = [at.copy()], 0.0
    side = math.tan(math.radians(lean))
    for (a, b), rest, more in zip(zip(JOINTS, JOINTS[1:]), REST_CURL, extra):
        out += math.radians(rest + more)
        step = (b - a) * length
        at = at + Vector((math.cos(out) * step, math.cos(out) * step * side, -math.sin(out) * step))
        way.append(at.copy())
    return way


def hand(s: float, tag: str) -> list:
    """A kid's hand in one skin, from inside the cuff to the fingertips: a palm with a full heel, four fingers that
    grow out of its knuckles, a thumb on its own mound. The arm hangs with the palm facing the thigh (inwards) and the
    thumb forwards."""
    c = Cage("hand." + tag)
    fore, palm, curl = "forearm." + tag, "hand." + tag, "fingers." + tag

    def at(down: float, across: float, out: float, w: dict | str) -> bmesh.types.BMVert:
        return c.vert(in_hand(s, down, across, out), w)

    def weights(down: float) -> dict:
        return base.weights_at(down, [(0.0, palm, 0.015)], fore)

    # Rings of ten: five across the back (little finger to index), five back over the palm. The four columns between
    # them grow into the fingers. (down, half width, back's height, palm's depth, shift towards the thumb)
    columns = (-1.0, -0.5, 0.0, 0.5, 1.0)
    rings = []
    for down, half, back, deep, shift in ((-0.048, 0.0215, 0.0165, 0.0165, 0.0), (-0.020, 0.0200, 0.0155, 0.0155, 0.0), (0.004, 0.0210, 0.0145, 0.0150, 0.0),
                                          (0.022, 0.0285, 0.0150, 0.0175, 0.002), (0.042, 0.0345, 0.0142, 0.0165, 0.002), (0.058, 0.0358, 0.0128, 0.0140, 0.001)):
        round_ = [1.0 - 0.42 * abs(u) ** 2.2 for u in columns]
        row = [at(down, shift + half * u, back * r, weights(down)) for u, r in zip(columns, round_)]
        row += [at(down, shift + half * u, -deep * r, weights(down)) for u, r in zip(columns[::-1], round_[::-1])]
        rings.append(row)
    for a, b in zip(rings, rings[1:]):
        c.bridge(a, b, "skin")
    # The knuckles: the last ring's columns are the fingers' roots; neighbours share the web between them.
    order = FINGERS[::-1]
    web = []
    for i in range(5):
        pair = [order[j] for j in (i - 1, i) if 0 <= j < 4]
        across = sum(f[0] for f in pair) / len(pair) + (0.0 if len(pair) == 2 else (-1.0 if i == 0 else 1.0) * pair[0][3])
        down = sum(f[1] for f in pair) / len(pair) + (0.006 if len(pair) == 2 else -0.002)
        web.append((down, across))
    half_way = {palm: 0.72, curl: 0.28}
    top = [at(d, y, 0.0088, half_way) for d, y in web]
    low = [at(d, y, -0.0096, half_way) for d, y in web]
    c.bridge(rings[-1], top + low[::-1], "skin")
    for i, finger in enumerate(order):
        before = [top[i], top[i + 1], low[i + 1], low[i]]
        path = finger_path(finger)
        r = finger[3]
        lean = Vector((0.0, 1.0, 0.0))
        for t, wide, thick in ((0.16, 1.00, 1.00), (0.40, 1.00, 1.02), (0.52, 0.98, 0.98), (0.72, 0.93, 0.93), (0.82, 0.92, 0.90), (0.96, 0.74, 0.72)):
            # The ring at share t of the finger, square to the bone it lies on; at a joint, half way between two.
            k = max(j for j in range(3) if JOINTS[j] <= t)
            a, b = path[k], path[k + 1]
            p = a + (b - a) * ((t - JOINTS[k]) / (JOINTS[k + 1] - JOINTS[k]))
            d = (b - a).normalized()
            up = Vector((-d.z, 0.0, d.x)).normalized()  # out of the finger's back: `out` is the third measure
            up = Vector((up.x, 0.0, abs(up.z)))
            w = {curl: 1.0} if t > 0.2 else {palm: 0.15, curl: 0.85}
            ring = [at(*(p + lean * (r * PUFF * 1.12 * wide * u) + up * (r * PUFF * 1.12 * thick * v)), w) for u, v in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
            c.bridge(before, ring, "skin")
            before = ring
        c.face(before[::-1], "skin")
    parts = [c.finish()]
    pts = [in_hand(s, *p) for p in THUMB]
    walked, rows = 0.0, []
    for i, (p, r) in enumerate(zip(pts, THUMB_R)):
        walked += (p - pts[i - 1]).length if i else 0.0
        rows.append(base.Ring(walked - (0.003 if i == 3 else 0.0), r, r * 0.92, "skin"))
    parts.append(tube("thumb." + tag, pts, rows, [(0.014, "thumb." + tag, 0.012)], palm, 6))
    return parts


def tube(name: str, path: list, rings: list, joints: list, first: str, seg: int) -> bpy.types.Object:
    """base.tube (a bending, tapered tube) with this module's colours."""
    ob = base.tube(name, path, rings, joints, first, seg)
    for i, m in enumerate([m.name for m in ob.data.materials]):
        ob.data.materials[i] = stand_in(m)
    return ob


# ---------------------------------------------------------------- the face's measures

def bump(d2: float) -> float:
    """A soft hill from a squared distance: 1 in the middle, nothing by about 2."""
    return math.exp(-d2)


## The eyes: their middle (side offset, height from the head's centre) and half sizes.
EYE_X = 0.0484
EYE_Z = -0.0186
EYE_W = 0.0254
EYE_TOP = 0.0172
EYE_LOW = 0.0162
## The middle of the mouth's line and of the nose's tip, from the head's centre.
MOUTH_Z = -0.0825
## The mouth's outline is drawn in so many steps.
MOUTH_STEPS = 14
## Half the closed mouth's width, and how far its corners are drawn up.
MOUTH_W = 0.0275
MOUTH_UP = 0.0088
NOSE_Z = -0.0535
## The brows lie at this height, whole under the fringe; scowling and worried they come down below its edge.
BROW_Z = 0.0265
BROW_COMES = 0.0165


def neck() -> bpy.types.Object:
    """From the shoulders, inside the shirt's wide rib, up to a flare that closes the jaw from below."""
    c = Cage("neck")
    before = None
    for z, r, dy in ((1.226, 0.080, -0.004), (1.246, 0.0705, -0.004), (1.266, 0.0600, -0.003), (1.288, 0.0530, -0.002), (1.302, 0.0600, 0.002), (1.312, 0.0780, 0.006)):
        ring = c.loop(oval((0.0, dy, z), X, Y, r * PUFF, r * PUFF, ring_angles(10)), base.torso_weights)
        if before:
            c.bridge(before, ring, "skin")
        before = ring
    return c.finish()


# ---------------------------------------------------------------- the face's drawing

def lid_top(u: float) -> float:
    """The eye opening's upper edge at u (-1 the inner corner, 1 the outer), from the eye's middle: an almond, highest a
    little inwards of its middle, the outer corner higher than the inner."""
    return EYE_TOP * max(0.0, 1.0 - abs(u) ** 2.1) ** 0.72 * (1.0 - 0.10 * u) + 0.0014 * u


def lid_low(u: float) -> float:
    return -EYE_LOW * max(0.0, 1.0 - abs(u) ** 2.2) ** 0.72 + 0.0014 * u


def on_face(bvh: BVHTree, x: float, z: float) -> tuple:
    """The face's surface at side offset x and height z (a ray forward from inside the head)."""
    return surface(bvh, (x, HY - 0.02, z), (0.0, 1.0, 0.0))


## The face's mesh shapes (mesh_shapes()): for each, where its points lie at rest and with the shape full on.
## The eyes and lashes (group `lids`): `blink`: the painted eye squashes down onto one soft line, its lashes riding on
## it; the head's own skin lies under the eye, so nothing else has to cover it. `joy`: the same onto a line arched up, a
## laughing eye. `glance`: the irises slide GLANCE towards the tamer's right (its minus: to the left), the whites staying put; `peer`: PEER up (its minus: down).
## The brows and the mouth (group `mimic`): `effort`: the throw's face, the brows drawn down to the nose and the mouth
## open. `smile`: a wide open laugh, teeth and tongue showing, the brows up a little. `wow`: brows high, a round mouth.
## `wide` (group `lids`) goes with it: the eyes wide open, the irises as big as ever. `worry`: the brows' inner ends up, the
## mouth's corners down.
MIMIC = ("effort", "smile", "wow", "worry")
LIDS = ("blink", "joy", "glance", "peer", "wide")
SHAPES: dict = {name: [] for name in LIDS + MIMIC}
SHAPE_GROUPS = {name: "lids" if name in LIDS else "mimic" for name in SHAPES}
## How much further the eye opens up, down and sideways (`wide`).
WIDE = (1.18, 1.15, 1.05)
GLANCE = 0.0066
PEER = 0.0046
## Where face() put things on the skin, for the paint.
MARKS: dict = {}


def shut_line(u: float) -> float:
    """The line a shut eye is drawn as at u (as lid_top()), from the eye's middle: a soft curve at the
    lower third of the open eye, its corners a little higher."""
    return -0.0046 - 0.0080 * max(0.0, 1.0 - u * u) + 0.010 * max(0.0, abs(u) - 1.0)


def joy_line(u: float) -> float:
    """The line a laughing eye is drawn as at u, as shut_line(): arched up."""
    return -0.0078 + 0.0125 * max(0.0, 1.0 - u * u) - 0.004 * max(0.0, abs(u) - 1.0)


def across(i: int) -> float:
    """Where station i of the mouth lies, from -1 to 1: closer together at the corners, so an open mouth is round there."""
    return -math.cos(math.pi * i / MOUTH_STEPS)


def strip(c: Cage, bvh: BVHTree, stations: list, lift: float, colour: str, round_: float, moved: dict, lift_moved: float | None = None) -> None:
    """A drawn stroke on the face: `stations` are (x, low edge z, high edge z); it lies `lift` metres
    over the skin and swells `round_` in its middle. `moved`: its stations with each of its shapes (SHAPES) full on,
    `lift_moved` over the skin then (None: `lift`)."""
    def points(x: float, low: float, high: float, lift: float = lift) -> list:
        out = []
        for t, more in ((0.0, 0.0), (0.5, round_), (1.0, 0.0)):
            p, n = on_face(bvh, x, low + (high - low) * t)
            out.append(p + (n + Y).normalized() * (lift + more))
        return out

    rows = []
    for i, station in enumerate(stations):
        at = points(*station)
        for shape, to in moved.items():
            SHAPES[shape] += zip(at, points(*to[i], lift if lift_moved is None else lift_moved))
        rows.append([c.vert(p, SHAPE_GROUPS[next(iter(moved))]) for p in at])
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour, False)


## The drawn features' distance (m) off the skin: over 1 mm, or they flicker against it from afar.
EYE_LIFT = 0.0018


def face(bvh: BVHTree) -> list:
    """The painted eyes with their lashes, the brows and a small smile, and where each goes in its shapes (SHAPES)."""
    out = []
    ez = HZ + EYE_Z
    lines = {"blink": shut_line, "joy": joy_line}
    for s in (1.0, -1.0):
        tag = "R" if s > 0 else "L"

        def at(u: float) -> float:
            return s * (EYE_X + EYE_W * u)
        eye = Cage("eye." + tag)
        cols, rows = 12, 5
        grid = []
        shut = {name: [] for name in lines}
        for i in range(cols + 1):
            u = math.sin(math.pi / 2.0 * (-1.0 + 2.0 * i / cols)) * 0.995
            low, high = lid_low(u), lid_top(u)
            grid.append([on_face(bvh, at(u), ez + low + (high - low) * j / rows)[0] + Y * EYE_LIFT for j in range(rows + 1)])
            for name, line in lines.items():
                shut[name].append([on_face(bvh, at(u), ez + line(u) + 0.0006 * (j / rows - 0.5))[0] + Y * EYE_LIFT for j in range(rows + 1)])
        for name, to in shut.items():
            for a, b in zip(grid, to):
                SHAPES[name] += zip(a, b)
            off = [min(q.y - on_face(bvh, q.x, q.z)[0].y for a, b in zip(grid, to) for q in (p.lerp(o, part) for p, o in zip(a, b))) for part in (0.25, 0.5, 0.75, 1.0)]
            print("TAMER %s %s: the eye is at least %s mm off the skin at a quarter, half, three quarters, shut" % (name, tag, ", ".join("%.1f" % (d * 1000.0) for d in off)))
        for a in grid:
            for q in a:
                u, v = (q.x - s * EYE_X) / EYE_W, (q.z - ez) / (EYE_TOP if q.z > ez else EYE_LOW)
                slid = q.x + GLANCE * max(0.0, 1.0 - u * u) * max(0.0, 1.0 - 0.45 * v * v)
                SHAPES["glance"].append((q, on_face(bvh, slid, q.z)[0] + Y * EYE_LIFT))
                risen = q.z + PEER * max(0.0, 1.0 - 0.45 * u * u) * max(0.0, 1.0 - v * v)
                SHAPES["peer"].append((q, on_face(bvh, q.x, risen)[0] + Y * EYE_LIFT))
                # Wide open the rim goes out, the middle with the iris hardly moves.
                rim = min(1.0, abs(v)) ** 3
                tall = (WIDE[0] if v > 0.0 else WIDE[1]) - 1.0
                SHAPES["wide"].append((q, on_face(bvh, q.x + (q.x - s * EYE_X) * (WIDE[2] - 1.0) * abs(u) ** 2, q.z + (q.z - ez) * tall * rim)[0] + Y * EYE_LIFT))
        verts = [[eye.vert(p, "lids") for p in row] for row in grid]
        for a, b in zip(verts, verts[1:]):
            eye.bridge(a, b, "eye", False)
        out.append(eye.finish(0, Y))
        lash = Cage("lash." + tag)
        st = []
        moved = {name: [] for name in (*lines, "wide")}
        for i in range(13):
            u = -1.0 + 2.12 * i / 12
            z = lid_top(max(-0.985, min(0.985, u)))
            thick = 0.0020 + 0.0038 * ease((u + 1.0) / 1.3) - 0.0042 * ease((u - 0.72) / 0.3)
            st.append((at(u), ez + z - 0.0016, ez + z - 0.0016 + max(0.0006, thick)))
            for name, line in lines.items():
                # The laughing eye is a bold stroke: it must read from the fight's camera.
                half = 0.5 * max(0.0006, 0.0034 - 0.0016 * u * u) * (2.6 if name == "joy" else 1.0)
                moved[name].append((at(u), ez + line(u) - half, ez + line(u) + half))
            rise = max(z, 0.0) * (WIDE[0] - 1.0)
            moved["wide"].append((at(u * WIDE[2]), st[-1][1] + rise, st[-1][2] + rise))
        strip(lash, bvh, st, 0.0030, "dark", 0.0014, moved)
        out.append(lash.finish(0, Y))
        marks = Cage("eyemarks." + tag)
        # A soft lower lash towards the outer corner, the brow (no fold over the eye: it makes the kid look old).
        st = []
        moved = {name: [] for name in (*lines, "wide")}
        for u, w in ((0.20, 0.10), (0.42, 0.5), (0.64, 1.0), (0.84, 1.0), (0.97, 0.5)):
            st.append((at(u), ez + lid_low(u) - 0.0007 * w, ez + lid_low(u) + 0.0004 * w))
            for name, line in lines.items():
                moved[name].append((at(u), ez + line(u) - 0.0003, ez + line(u) + 0.0003))
            drop = lid_low(u) * (WIDE[1] - 1.0)
            moved["wide"].append((at(u * WIDE[2]), st[-1][1] + drop, st[-1][2] + drop))
        strip(marks, bvh, st, 0.0023, "dark", 0.0004, moved)
        st = []
        moved = {name: [] for name in MIMIC}
        for i in range(7):
            a = -1.0 + i / 3.0
            inner = 0.5 - 0.5 * a
            mid = HZ + BROW_Z + 0.0040 * (1.0 - a * a) + 0.0010 * a
            half = 0.0033 * (1.0 - 0.55 * ease((a + 0.1) / 1.1)) * (0.55 if i == 0 else 1.0) * (0.35 if i == 6 else 1.0)
            x = EYE_X + 0.0025 + 0.0215 * a
            st.append((s * x, mid - half, mid + half))
            for name, up, shift in (("effort", 0.0020 - 0.0110 * inner, -0.0030), ("smile", 0.0030, 0.0), ("wow", 0.0115, 0.0), ("worry", 0.0125 * inner - 0.0060 * (1.0 - inner), -0.0020)):
                # (Under the fringe it cannot rise further: the head's skin ends there. Scowling and worried it comes out.)
                up = min(up, 0.0010) if name in ("smile", "wow") else up - BROW_COMES
                moved[name].append((s * (x + shift), mid + up - half, mid + up + half))
        strip(marks, bvh, st, 0.0016, "brow", 0.0018, moved)
        out.append(marks.finish(0, Y))
    mouth = Cage("mouth")
    st = []
    moved = {name: [] for name in MIMIC}
    for i in range(MOUTH_STEPS + 1):
        a = across(i)
        z = HZ + MOUTH_Z + MOUTH_UP * abs(a) ** 2.2
        half = 0.0009 + 0.0009 * (1.0 - a * a)
        st.append((MOUTH_W * a, z - half, z + half))
        round_ = math.sqrt(max(0.0, 1.0 - a * a))
        middle = HZ + MOUTH_Z
        moved["effort"].append((0.0190 * a, middle - 0.0130 * round_ - 0.0004, middle + 0.0024 + 0.0030 * round_))
        # The laugh: a half moon, its upper edge curved up to the corners.
        top = middle + 0.0022 + 0.0085 * a * a
        moved["smile"].append((0.0300 * a, top - 0.0008 - 0.0215 * round_ ** 0.9, top + 0.0008))
        moved["wow"].append((0.0175 * a, middle - 0.0050 - 0.0190 * round_, middle - 0.0042 + 0.0105 * round_))
        frown = middle + 0.0030 - 0.0150 * abs(a) ** 1.8
        moved["worry"].append((0.0205 * a, frown - half * 1.25, frown + half * 1.25))
    strip(mouth, bvh, st, 0.0015, "mouth", 0.0002, moved)
    # What an open mouth shows, shut away behind the mouth's line until then: the dark inside, the tongue, the upper teeth.
    # (On the closed mouth's own line, and narrower than it: anywhere else they show through the skin as dots.)
    def shut_mouth(x: float) -> tuple:
        z = HZ + MOUTH_Z + MOUTH_UP * (abs(x) / MOUTH_W) ** 2.2
        return x, z - 0.0001, z + 0.0001
    shut = [shut_mouth(x * 0.8) for x, _z0, _z1 in st]
    inside = {name: [(x * 0.965, z0 + min(0.0006, (z1 - z0) * 0.3), z1 - min(0.0006, (z1 - z0) * 0.3)) for x, z0, z1 in moved[name]] for name in MIMIC}
    inside["worry"] = [(x * 0.9, z0 + (z1 - z0) * 0.4, z1 - (z1 - z0) * 0.4) for x, z0, z1 in moved["worry"]]
    strip(mouth, bvh, shut, 0.0006, "gum", 0.0002, inside, 0.0021)
    for colour, hidden in (("tongue", 0.0003), ("tooth", 0.0004)):
        shown = {}
        for name in MIMIC:
            shown[name] = []
            for k, (x, z0, z1) in enumerate(inside[name]):
                a, high = across(k), z1 - z0
                if name == "worry" or (name, colour) == ("wow", "tooth"):
                    shown[name].append((x * 0.8, z0 + high * 0.45, z1 - high * 0.45))
                elif colour == "tooth":
                    shown[name].append((x * 0.86, max(z1 - 0.0052, z0 + high * 0.45), z1))
                else:
                    shown[name].append((x * 0.50, z0, z0 + high * 0.42 * (1.0 - a * a)))
        strip(mouth, bvh, [shut_mouth(x * 0.8) for x, _z0, _z1 in shut], hidden, colour, 0.0002, shown, 0.0027)
    out.append(mouth.finish(0, Y))
    MARKS["nose"] = on_face(bvh, 0.0, HZ + NOSE_Z)[0]
    return out


# ---------------------------------------------------------------- backpack

PACK = Vector((0.0, -0.163, 1.022))
ROLL = Vector((0.0, -0.186, 1.206))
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
        ring = r.loop([ROLL + Vector((x, ROLL_R * k * math.cos(a), ROLL_R * k * math.sin(a))) for a in (2.0 * math.pi * j / 22 for j in range(22))], "pack")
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


## A point of the shirt with more than this share of an arm is on a sleeve.
SLEEVE_FROM = 0.33
## Below this height the straps are the thin ones that run back under the arms.
THIN_STRAP_TOP = 1.125


def straps(bvh: BVHTree, top_ob: bpy.types.Object, round_to: float = 192.0, inwards: float = 0.0, lifts: dict = {}) -> list:
    """Two wide leather straps from the pack over the shoulders and down the chest, each with a buckle
    where the thin strap takes over that runs back under the arm to the pack's foot. The wide strap ends `round_to` degrees
    round the shoulder, `inwards` metres nearer the middle there, at the pack.
    `lifts`: how far each point of the shirt goes in a mesh shape, by its name; the straps go along."""
    bm = bmesh.new()
    buckles = bmesh.new()
    # The shirt without its sleeves: at rest a sleeve's inner side lies inside the wide body, so the
    # first cloth outwards from the middle would be the sleeve.
    on_arm = {top_ob.vertex_groups[g + t].index for g in ("upper_arm.", "forearm.") for t in "LR"}
    sleeve = {v.index for v in top_ob.data.vertices if sum(g.weight for g in v.groups if g.group in on_arm) > SLEEVE_FROM}
    trunk = [tuple(p.vertices) for p in top_ob.data.polygons if not sleeve.intersection(p.vertices)]
    cloth = BVHTree.FromPolygons([v.co for v in top_ob.data.vertices], trunk)
    for s in (-1.0, 1.0):
        pts, nor = [], []
        for k in range(13):
            deg = -34.0 + (round_to + 34.0) * k / 12
            a = math.radians(deg)
            x = (0.099 + 0.004 * math.cos(a) - inwards * tamer_shape.ease((deg - 110.0) / (round_to - 110.0))) * s
            p, n = surface(bvh, (x, 0.0, 1.135), (0.0, math.cos(a), math.sin(a)))
            n = Vector((n.x * 0.5, n.y, n.z)).normalized()
            pts.append(p + n * 0.0035)
            nor.append(n)
        for _i in range(2):  # leather bridges the cloth's small dents
            pts = [pts[0]] + [(a + b * 2.0 + c) / 4.0 for a, b, c in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
            nor = [nor[0]] + [(a + b * 2.0 + c).normalized() for a, b, c in zip(nor, nor[1:], nor[2:])] + [nor[-1]]
        for k, (p, n) in enumerate(zip(pts, nor)):  # clear of the cloth over its whole width
            under = [bvh.ray_cast(p + X * off + n * 0.05, -n, 0.09)[0] for off in (-0.0205, -0.010, 0.0, 0.010, 0.0205)]
            pts[k] = p + n * max([0.0] + [(hit - p).dot(n) + 0.0040 for hit in under if hit is not None])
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
    def under(co: Vector) -> list:
        """The points of the body's cloth that hold a strap's point up, each with its share."""
        if co.z < THIN_STRAP_TOP:
            # The body's cloth straight under it.
            hit, _n, face_at, _d = cloth.ray_cast(Vector((0.0, 0.0, co.z)), Vector((co.x, co.y, 0.0)).normalized())
        else:
            hit, _n, face_at, _d = cloth.find_nearest(co)
        shares = [1.0 / ((top_ob.data.vertices[i].co - hit).length + 1e-4) for i in trunk[face_at]]
        return [(share / sum(shares), i) for share, i in zip(shares, trunk[face_at])]

    def at_pack(co: Vector) -> float:
        return ease((-co.y - 0.085) / 0.035)

    def strap_weights(co: Vector) -> dict:
        # On the shirt the straps move exactly as the cloth under them does; the part behind the
        # shoulders eases onto the backpack's bone.
        w: dict = {}
        for share, i in under(co):
            for g in top_ob.data.vertices[i].groups:
                bone = top_ob.vertex_groups[g.group].name
                w[bone] = w.get(bone, 0.0) + g.weight * share
        w = tamer_clothes.mixed(w, {"pack": 1.0}, at_pack(co))
        return {b: v for b, v in w.items() if v > 0.0}

    made = [weigh(plain("straps", bm, ["leather"]), strap_weights), weigh(plain("strap_buckles", buckles, ["metal"]), strap_weights)]
    for ob in made:
        for name, by in lifts.items():
            along = [sum((by[i] * share for share, i in under(v.co)), Vector()) * (1.0 - at_pack(v.co)) for v in ob.data.vertices]
            ob.data.attributes.new(name, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for d in along for c in d])
    return made


# ---------------------------------------------------------------- the whole kid

## What share of its triangles each part keeps after smoothing (its name before the first dot): the
## smoothing spreads them evenly, this takes them back where the surface is nearly flat or hardly bends.
KEEP = {"pack": 0.70, "pack_flap": 0.60, "pack_pocket": 0.6, "pack_pocket_lid": 0.6,
        "pack_pouch": 0.6, "neck": 0.6, "sock": 0.5, "hand": 0.76, "roll": 0.8}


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


## The points of the shirt carry this mark until mesh_shapes() has made their swing (after the bake the colours are one).
CLOTH = "cloth"


def build_parts() -> list:
    """Every part of the kid, smoothed and weighted to its bones."""
    top, trousers, shoes = tamer_clothes.build(stand_in)
    head_ob, ears = tamer_head.build(stand_in("skin"))
    hair = tamer_hair.build(stand_in("hair"))
    parts = [top, head_ob, neck(), ears, hair, trousers, *shoes]
    parts += face(bvh_of(head_ob))
    parts += straps(bvh_of(top), top)
    parts += backpack()
    for s, tag in ((-1.0, "L"), (1.0, "R")):
        parts.append(sock(s, tag))
        parts += hand(s, tag)
    parts = [thin(p) for p in parts]
    marked = top.data.attributes.new(CLOTH, "BOOLEAN", "POINT")
    marked.data.foreach_set("value", [True] * len(top.data.vertices))
    reshape(parts, top)
    return parts


## Where each point of the mesh goes once the paint's layout is made: reshape() writes it down, settle() does it.
PLACE = "place"
## How far each point of the shirt goes in the shapes `lift_L` and `lift_R`, kept on the mesh until mesh_shapes() makes them.
LIFT = "lift_"
## The pack sits this much closer to the slimmer back.
PACK_SHIFT = Vector((0.0, 0.010, 0.0))
## How far round the slimmer shoulder the straps go (degrees), and how far they come in there (metres): behind the pack.
STRAP_TO = 203.0
STRAP_IN = 0.026


def reshape(parts: list, top: bpy.types.Object) -> None:
    """Works out where the points of the shirt (tamer_shape.py), the hands (tamer_hands.py), the straps and
    the pack go, and gives shirt and straps their weights there. The points themselves stay where they are until settle(): the
    paint's layout is made on the shapes as drawn, so it does not depend on the build."""
    import tamer_hands  # it builds on this module

    faces = [tuple(p.vertices) for p in top.data.polygons]
    points = [v.co.copy() for v in top.data.vertices]
    sleeves = tamer_clothes.on_sleeves(top.data)
    fitted = tamer_shape.shirt(points, faces, sleeves)
    on_arm = tamer_shape.on_arm(fitted, faces, sleeves)
    tamer_clothes.weigh_shirt(top, fitted, on_arm)
    lifts = {}
    for s, tag in ((-1.0, "L"), (1.0, "R")):
        lifted = tamer_shape.raised(fitted, faces, on_arm, s)
        by = [lifted[i] - p if i in lifted else Vector() for i, p in enumerate(fitted)]
        top.data.attributes.new(LIFT + tag, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for d in by for c in d])
        lifts[LIFT + tag] = by
    copy = bpy.data.objects.new("fitted", top.data.copy())
    bpy.context.collection.objects.link(copy)
    for group in top.vertex_groups:
        copy.vertex_groups.new(name=group.name)
    copy.data.vertices.foreach_set("co", [c for p in fitted for c in p])
    copy.data.update()
    laid = straps(bvh_of(copy), copy, STRAP_TO, STRAP_IN, lifts)
    places = {top.name: fitted}
    for new in laid:
        old = next(p for p in parts if p.name == new.name.rsplit(".", 1)[0])
        if [tuple(p.vertices) for p in old.data.polygons] != [tuple(p.vertices) for p in new.data.polygons]:
            raise RuntimeError("%s has other faces on the shaped shirt than on the drawn one" % old.name)
        places[old.name] = [v.co.copy() for v in new.data.vertices]
        for name in lifts:
            along = [0.0] * 3 * len(new.data.vertices)
            new.data.attributes[name].data.foreach_get("vector", along)
            old.data.attributes.new(name, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", along)
        names = {g.index: g.name for g in new.vertex_groups}
        weights = [{names[g.group]: g.weight for g in v.groups} for v in new.data.vertices]
        old.vertex_groups.clear()
        hang(old, weights)
    for ob in (copy, *laid):
        bpy.data.objects.remove(ob)
    for s, tag in ((-1.0, "L"), (1.0, "R")):
        hand_ob, thumb_ob = (next(p for p in parts if p.name == name + tag) for name in ("hand.", "thumb."))
        both = [v.co.copy() for ob in (hand_ob, thumb_ob) for v in ob.data.vertices]
        n = len(hand_ob.data.vertices)
        moved = [p + mirror(tamer_shape.HAND_SHIFT, s) for p in tamer_hands.reshaped(both, s, [i >= n for i in range(len(both))])]
        places[hand_ob.name], places[thumb_ob.name] = moved[:n], moved[n:]
    for ob in parts:
        to = places.get(ob.name)
        if to is None:
            on_back = "pack" in ob.vertex_groups
            to = [v.co + PACK_SHIFT * on_back for v in ob.data.vertices]
        ob.data.attributes.new(PLACE, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for p in to for c in p])


def hang(ob: bpy.types.Object, weights: list) -> None:
    """Gives each point of a part its bones' shares."""
    for i, held in enumerate(weights):
        for bone, w in held.items():
            (ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([i], w, "REPLACE")


def settle(ob: bpy.types.Object) -> None:
    """Moves every point to where reshape() wants it."""
    at = [c for d in ob.data.attributes[PLACE].data for c in d.vector]
    ob.data.vertices.foreach_set("co", at)
    ob.data.attributes.remove(ob.data.attributes[PLACE])
    ob.data.update()


FACE_EGG = base.FACE_EGG
## From this high over the head's centre the face's shading normals turn up only this much as fast.
BROW_FROM = -0.020
BROW_UP = 0.15
## The neck and the ears lie in the head's and the hair's shade: their normals look this much down, or the small light over the
## kid at night (DayCycle's, which casts no shadow) lights them while the face stays dark.
SHADED_DOWN = -0.30
NECK_TOP = HZ - 0.105
FACE_COLOURS = ("skin", "eye", "dark", "brow", "mouth", "gum", "tongue", "tooth")


def breathed(p: Vector) -> Vector:
    """How far a point of the body moves with a full breath in: the chest forward, the shoulders up."""
    ribs = math.exp(-((p.z - 1.115) / 0.085) ** 2)
    return Vector((0.050 * p.x * ribs, 0.0150 * ribs * ease((p.y + 0.02) / 0.09) - 0.0025 * ribs * ease((-p.y - 0.02) / 0.06),
                   0.0110 * ease((p.z - 1.04) / 0.16)))


def hem_swung(p: Vector, way: float) -> Vector:
    """How far the shirt's loose hem swings when the body pulls away from it: outwards on the side it swings to
    (`way` 1 the front, -1 the back), lifting as it goes. The far side stays on the body."""
    low = ease((0.985 - p.z) / 0.18) ** 1.4
    out = ease((p.y * way + 0.035) / 0.12) * low
    return Vector((0.0, way * 0.026 * out, 0.009 * out))


def cheek_lifted(p: Vector) -> Vector:
    """How far a point of the face goes when the cheeks bunch up in a laugh (`smile`, `joy`): up and out, towards the eyes."""
    near = math.exp(-((abs(p.x) - 0.056) / 0.019) ** 2 - ((p.z - HZ + 0.054) / 0.017) ** 2) * ease((p.y - HY) / 0.05)
    return Vector((math.copysign(0.0022, p.x), 0.0042, 0.0034)) * near


def mesh_shapes(ob: bpy.types.Object) -> dict:
    """The mesh shapes: those of the face (SHAPES; their groups go into `head`, there are no such bones), and what the clothes do (`breath`: breathed(); `lift_L`, `lift_R`:
    tamer_shape.raised(); `hem_front`, `hem_back`: hem_swung()). Returns how many points each moves."""
    ob.shape_key_add(name="Basis", from_mix=False)
    rest = [v.co.copy() for v in ob.data.vertices]
    names = {g.index: g.name for g in ob.vertex_groups}
    held = [{names[g.group]: g.weight for g in v.groups if g.weight > 0.0} for v in ob.data.vertices]
    moved = {}

    def shape(name: str, to: dict) -> None:
        key = ob.shape_key_add(name=name, from_mix=False)
        for i, co in to.items():
            key.data[i].co = co
        key.value = 0.0
        moved[name] = len(to)

    for name, pairs in SHAPES.items():
        near = KDTree(len(pairs))
        for i, (co, _to) in enumerate(pairs):
            near.insert(co, i)
        near.balance()
        to, used = {}, set()
        for i, groups in enumerate(held):
            share = groups.get(SHAPE_GROUPS[name], 0.0)
            if share > 0.0:
                _at, which, off = near.find(rest[i])
                if off < 1e-4:
                    used.add(which)
                    to[i] = rest[i].lerp(pairs[which][1], share)
        if name in ("smile", "joy"):
            for i, groups in enumerate(held):
                if groups.get("head", 0.0) > 0.99 and cheek_lifted(rest[i]).length > 2e-4:
                    to[i] = rest[i] + cheek_lifted(rest[i])
        assert len(used) > 0.95 * len({tuple(round(c, 5) for c in co) for co, _to in pairs}), "points of the shape %s are not where face() put them" % name
        shape(name, to)
    # What the chest carries breathes: the shirt, the straps on it and the collar, not the pack or the head.
    shape("breath", {i: rest[i] + breathed(rest[i]) * groups["chest"] for i, groups in enumerate(held) if groups.get("chest", 0.0) > 0.0})
    mark = ob.data.attributes[CLOTH]
    cloth = [i for i, d in enumerate(mark.data) if d.value]
    ob.data.attributes.remove(mark)
    for tag in "LR":
        lifted = ob.data.attributes[LIFT + tag]
        by = {i: Vector(d.vector) for i, d in enumerate(lifted.data)}
        shape(LIFT + tag, {i: rest[i] + d for i, d in by.items() if d.length > 1e-5})
        ob.data.attributes.remove(ob.data.attributes[LIFT + tag])
    for name, way in (("hem_front", 1.0), ("hem_back", -1.0)):
        shape(name, {i: rest[i] + hem_swung(rest[i], way) for i in cloth if rest[i].z < 0.985 and not any("arm" in g for g in held[i])})
    head = ob.vertex_groups["head"]
    for group in sorted(set(SHAPE_GROUPS.values())):
        for i, groups in enumerate(held):
            if group in groups:
                head.add([i], groups[group], "ADD")
        ob.vertex_groups.remove(ob.vertex_groups[group])
    return moved


## A young kid's head is big for the body: HEAD_GROW (sideways, front to back, up) from HEAD_FOOT, under the
## chin, set HEAD_DOWN lower on the neck. Done last, so the face, its paint and its shapes are made at the shared measures.
HEAD_GROW = Vector((1.33, 1.33, 1.30))
HEAD_FOOT = Vector((0.0, 0.0, 1.335))
HEAD_DOWN = Vector((0.0, 0.0, -0.056))


## Its hands and shoes too, a little, so they read from the play camera: (bones, how much, from where on the right side).
ENDS_GROW = ((("hand.", "fingers.", "thumb."), 1.08, Vector(WRIST)), (("foot.",), 1.07, Vector((HIP_X, 0.0, 0.0))))


def on_big_head(p: Vector) -> Vector:
    """Where a point of the small head is once grow_ends() has made it big."""
    return HEAD_FOOT + HEAD_DOWN + (p - HEAD_FOOT) * HEAD_GROW


def grow_ends(ob: bpy.types.Object) -> None:
    """Makes the head and all on it bigger (HEAD_GROW), and the hands and shoes (ENDS_GROW), in the mesh and in each of its
    shapes."""
    ends = [({"head", *tamer_hair.SWINGS}, HEAD_GROW, HEAD_FOOT, HEAD_DOWN)]
    for bones, much, centre in ENDS_GROW:
        for tag, s in (("L", -1.0), ("R", 1.0)):
            ends.append(({b + tag for b in bones}, Vector((much, much, much)), mirror(centre, s), Vector()))
    names = {g.index: g.name for g in ob.vertex_groups}
    held = [{names[g.group]: g.weight for g in v.groups} for v in ob.data.vertices]
    for groups, much, centre, down in ends:
        shares = [min(1.0, sum(h.get(g, 0.0) for g in groups)) for h in held]
        for points in [ob.data.vertices] + [k.data for k in ob.data.shape_keys.key_blocks]:
            for i, share in enumerate(shares):
                if share > 0.0:
                    co = points[i].co
                    grown = Vector(centre) + down + (co - Vector(centre)) * much
                    points[i].co = co.lerp(grown, share)


## The neck's flare under the jaw: from the first height (metres) up it goes with the head, wholly at the second; from the third up
## it reaches out to the open edge of the jaw, and lies this much inside it.
JAW_HELD = (1.272, 1.312)
JAW_MEETS = 1.288
JAW_INSIDE = 0.0025


def close_jaw(ob: bpy.types.Object) -> int:
    """The head is open below, and the neck closes it from inside. This lets the neck's top go with the head and meet the jaw's
    edge all round: with the head tipped back (jump, push) one could look past it into the head. After grow_ends() and the small
    joints' weights. The head and its face are left alone. Returns how many points of the neck it moved."""
    me = ob.data
    names = {g.index: g.name for g in ob.vertex_groups}
    held = [{names[g.group]: g.weight for g in v.groups if g.weight > 0.0} for v in me.vertices]
    own = {"spine", "chest", "neck", "shoulder.L", "shoulder.R"}
    faces: dict = {}
    for p in me.polygons:
        for e in p.edge_keys:
            faces[e] = faces.get(e, 0) + 1
    # (A model read back from its file is cut along its paint's seams too: those edges lie higher than the lowest one there.)
    low: dict = {}
    for e, count in faces.items():
        for i in e:
            c = me.vertices[i].co
            if count == 1 and held[i].get("head", 0.0) > 0.99 and 1.26 < c.z < 1.32 and math.hypot(c.x, c.y) < 0.082:
                turn = round(math.atan2(c.x, c.y), 3)
                if turn not in low or c.z < low[turn].z:
                    low[turn] = c.copy()
    edge = sorted(low.items())
    if len(edge) < 12:
        raise SystemExit("close_jaw: the head's open edge has only %d points" % len(edge))
    edge = [(edge[-1][0] - math.tau, edge[-1][1]), *edge, (edge[0][0] + math.tau, edge[0][1])]

    def jaw(turn: float) -> Vector:
        k = next((k for k in range(1, len(edge)) if edge[k][0] >= turn), len(edge) - 1)
        (a, p), (b, q) = edge[k - 1], edge[k]
        return p.lerp(q, (turn - a) / max(b - a, 1e-6))
    shapes = [me.vertices] + [k.data for k in me.shape_keys.key_blocks]
    head = ob.vertex_groups["head"]
    moved = 0
    for v in me.vertices:
        c = v.co.copy()
        if not held[v.index] or not set(held[v.index]) <= own or not JAW_HELD[0] < c.z < JAW_HELD[1] + 0.002 or math.hypot(c.x, c.y) > 0.090:
            continue
        with_head = ease((c.z - JAW_HELD[0]) / (JAW_HELD[1] - JAW_HELD[0]))
        for name, share in held[v.index].items():
            ob.vertex_groups[name].add([v.index], share * (1.0 - with_head), "REPLACE")
        head.add([v.index], with_head, "REPLACE")
        there = jaw(math.atan2(c.x, c.y))
        there = there + Vector((there.x, there.y, 0.0)).normalized() * JAW_INSIDE + Vector((0.0, 0.0, JAW_INSIDE))
        way = (there - c) * ease((c.z - JAW_MEETS) / (JAW_HELD[1] - JAW_MEETS))
        for points in shapes:
            points[v.index].co = points[v.index].co + way
        moved += 1
    return moved


## Colours whose shading normals are evened out over their neighbours, how many times over: the shade
## then falls across a garment or a limb in one clean curve, the folds being painted.
EVEN = {"shirt": 3, "joggers": 3, "skin": 2, "sock": 4, "pack": 4}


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


## The nose looks up no more than this (the height of its normal).
NOSE_UP = -0.10


def shading_normals(ob: bpy.types.Object) -> int:
    """The normals the toon light sees: the face (skin, eyes and the drawn lines) takes a smooth
    egg's, so its shade is one clean drawn shape, only the nose keeping some of its own; the hair
    leans towards one round mass, so its locks shade together; cloth and limbs are evened out (EVEN).
    Returns how many points of the face and hair it changed."""
    me = ob.data
    groups = {ob.vertex_groups[g].index for g in ("head", *SHAPE_GROUPS.values())}
    head = ob.vertex_groups["head"].index
    kind: dict = {}
    for poly in me.polygons:
        name = me.materials[poly.material_index].name
        for v in poly.vertices:
            kind[v] = name
    centre = Vector(HEAD_CENTRE)
    even = evened(me, kind)
    combed = me.attributes[tamer_hair.COMBED].data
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
            w *= 1.0 - 0.85 * bump((d.x / 0.0170) ** 2 + ((d.z - NOSE_Z) / 0.017) ** 2)
            if w > 0.0:
                # The brow does not look up as an egg does: light from above would cut a bright strip across it.
                up = d.z if d.z < BROW_FROM else BROW_FROM + (d.z - BROW_FROM) * BROW_UP
                egg = Vector((d.x / FACE_EGG[0] ** 2, d.y / FACE_EGG[1] ** 2, up / FACE_EGG[2] ** 2)).normalized()
                n = n.lerp(egg, w).normalized()
                if name == "skin":  # or the nose's bridge glows under a lamp overhead
                    n = Vector((n.x, n.y, min(n.z, NOSE_UP))).normalized() if abs(d.x) < 0.03 and d.y > 0.05 and d.z < 0.0 else n
                changed += 1
        if name == "skin" and (v.co.z < 1.0 or (abs(d.x) > 0.088 and d.z > -0.08 and d.y < 0.03)):  # hands and ears, as the neck
            n = Vector((n.x, n.y, min(n.z, SHADED_DOWN))).normalized()
        elif name == "skin" and d.y < 0.05 and d.z < -0.035 and any(g.group == head and g.weight > 0.5 for g in v.groups):
            # Behind the cheek and under the jaw it goes over into the neck's shade, not into a dark patch of its own.
            flat = Vector((v.co.x, v.co.y, 0.0)).normalized() + Vector((0.0, 0.0, 2.0 * SHADED_DOWN))
            n = n.lerp(flat.normalized(), ease((0.05 - d.y) / 0.05) * ease((-0.035 - d.z) / 0.03)).normalized()
        elif name == "skin" and v.co.z < NECK_TOP and math.hypot(v.co.x, v.co.y) < 0.100 and v.co.z > 1.20 and not any(g.group == head and g.weight > 0.5 for g in v.groups):
            n = (Vector((v.co.x, v.co.y, 0.0)).normalized() + Vector((0.0, 0.0, SHADED_DOWN))).normalized()
        elif name == "hair":
            mass = Vector((d.x / 0.0145, d.y / 0.0165, (d.z + 0.02) / 0.03)).normalized()
            n = (combed[v.index].vector.copy() if combed[v.index].vector.length > 0.5 else n).lerp(mass, 0.16).normalized()
            fringe = ease((d.y - 0.045) / 0.030) * ease((0.045 - d.z) / 0.025)  # its thin ends turn every way: a lamp picks them out
            n = n.lerp(Vector((d.x, d.y, -0.02)).normalized(), 0.85 * fringe).normalized()
            changed += 1
        normals.append(n)
    me.normals_split_custom_set_from_vertices(normals)
    me.attributes.remove(me.attributes[tamer_hair.COMBED])
    return changed


# ---------------------------------------------------------------- unwrap

## How much more texture each colour gets than the body's cloth (the face is looked at most).
DETAIL = {"skin": 1.0, "hair": 1.25, "eye": 3.6, "dark": 1.0, "brow": 1.5, "mouth": 1.5, "gum": 0.6, "tongue": 0.6, "tooth": 0.6, "roll_end": 1.3, "leather": 1.2}
FACE_DETAIL = 2.2
## A piece of the paint's layout ends where its surface has turned this many degrees from its middle; a piece
## that lies on itself is cut again with TIGHTER times as many, CUTS times at most.
PIECE_TURN = 60.0
TIGHTER = 0.75
CUTS = 6
## Small boxes and cords unfold in one piece, their sides hanging on their tops.
SMALL_TURN = 100.0
SMALL = ("lace", "toggle", "metal", "leather", "bottle", "tooth")
## Like colours lie together in the texture: dark ones, the striped shirt; all others come last.
GROUPS = (("hair", "joggers", "shoe", "sole", "lace", "toggle", "dark", "brow"), ("shirt", "trim"))
## Between two pieces, as a share of the texture's width (12 of 2048 texels).
PACK_GAP = 0.006
## At most so many texels (on a texture LAYOUT wide) may lie under two faces.
LAYOUT = 1024
SHARED_MOST = 400
## At least so much of the texture is used, or the paint is coarse.
USED_LEAST = 0.45


def shared_texels(me: bpy.types.Mesh) -> tuple:
    """(how many texels of a texture LAYOUT wide lie under more than one face, those faces): they would get each other's paint."""
    uv = me.uv_layers.active.data
    owner: dict = {}
    shared = set()
    faces = set()
    for poly in me.polygons:
        pts = [uv[i].uv * LAYOUT for i in poly.loop_indices]
        for b, c in zip(pts[1:], pts[2:]):
            a = pts[0]
            area = (b - a).cross(c - a)
            if abs(area) < 1e-6:
                continue
            for x in range(math.ceil(min(a.x, b.x, c.x) - 0.5), int(max(a.x, b.x, c.x) + 0.5)):
                for y in range(math.ceil(min(a.y, b.y, c.y) - 0.5), int(max(a.y, b.y, c.y) + 0.5)):
                    p = Vector((x + 0.5, y + 0.5))
                    u, v = (c - b).cross(p - b) / area, (a - c).cross(p - c) / area
                    if min(u, v, 1.0 - u - v) > 0.02 and owner.setdefault((x, y), poly.index) != poly.index:
                        shared.add((x, y))
                        faces |= {poly.index, owner[(x, y)]}
    return len(shared), faces


def used_share(me: bpy.types.Mesh) -> float:
    """How much of the texture the faces cover, 0 to 1."""
    uv = me.uv_layers.active.data
    total = 0.0
    for poly in me.polygons:
        at = [uv[i].uv for i in poly.loop_indices]
        total += abs(sum(p.x * q.y - q.x * p.y for p, q in zip(at, at[1:] + at[:1]))) / 2.0
    return total


def upright(corners: list) -> list:
    """The points of one piece turned so its box is smallest, standing on its short side, its corner at 0, 0."""
    best = None
    for degrees in range(0, 90, 3):
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        turned = [(x * c - y * s, x * s + y * c) for x, y in corners]
        low = min(p[0] for p in turned), min(p[1] for p in turned)
        wide, high = max(p[0] for p in turned) - low[0], max(p[1] for p in turned) - low[1]
        if best is None or wide * high < best[0] * best[1]:
            best = (wide, high, [(x - low[0], y - low[1]) for x, y in turned])
    wide, high, turned = best
    return turned if high >= wide else [(high - y, x) for x, y in turned]


def places(boxes: list, scale: float) -> tuple:
    """(how high they reach, where each box's corner lies): each box in turn where it lies lowest on the ones before."""
    ground = [(0.0, 0.0)]  # steps from left to right: (where it begins, how high it is)
    found = []
    top = 0.0
    for wide, high in boxes:
        w, h = wide * scale + PACK_GAP, high * scale + PACK_GAP
        spot = None
        for x, _ in ground:
            if x + w <= 1.0:
                y = max(level for k, (begins, level) in enumerate(ground)
                        if begins < x + w and (k + 1 == len(ground) or ground[k + 1][0] > x))
                if spot is None or y < spot[1]:
                    spot = (x, y)
        if spot is None:
            return math.inf, []
        x, y = spot
        after = [level for begins, level in ground if begins <= x + w][-1]
        ground = sorted([step for step in ground if not x <= step[0] <= x + w] + [(x, y + h), (x + w, after)])
        found.append((x + PACK_GAP / 2.0, y + PACK_GAP / 2.0))
        top = max(top, y + h)
    return top, found


def pack(me: bpy.types.Mesh, piece: list[int]) -> None:
    """Lays the pieces side by side as large as they fit, PACK_GAP apart, those of like colours together (GROUPS): seen
    from afar the texture is so small that neighbours mix, and red beside navy gave the trousers red specks."""
    uv = me.uv_layers.active.data
    loops: dict = {}
    group: dict = {}
    for poly in me.polygons:
        name = me.materials[poly.material_index].name
        loops.setdefault(piece[poly.index], []).extend(poly.loop_indices)
        group[piece[poly.index]] = next((i for i, names in enumerate(GROUPS) if name in names), len(GROUPS))
    shapes = {k: upright([tuple(uv[i].uv) for i in at]) for k, at in loops.items()}
    boxes = {k: (max(p[0] for p in shape), max(p[1] for p in shape)) for k, shape in shapes.items()}
    order = sorted(shapes, key=lambda k: (group[k], -boxes[k][1]))
    small, large = 0.0, 1.0 / max(wide for wide, _ in boxes.values())
    for _ in range(24):
        middle = (small + large) / 2.0
        if places([boxes[k] for k in order], middle)[0] <= 1.0:
            small = middle
        else:
            large = middle
    for k, (x, y) in zip(order, places([boxes[k] for k in order], small)[1]):
        for i, (px, py) in zip(loops[k], shapes[k]):
            uv[i].uv = (x + px * small, y + py * small)


def pieces(me: bpy.types.Mesh, turns: dict) -> list[int]:
    """Which piece of the paint's layout each face belongs to. A piece grows over its surface, the best facing neighbour
    first, while it turns less than PIECE_TURN degrees from the piece's middle; the top of a lock of hair is one piece. `turns`:
    the degrees for faces that need smaller pieces."""
    normals = [poly.normal.copy() for poly in me.polygons]
    seeds = me.attributes[tamer_hair.SEED].data
    kinds = []
    for poly in me.polygons:
        name = me.materials[poly.material_index].name
        seed = round(max(seeds[v].value for v in poly.vertices), 4) if name == "hair" else 0.0
        kinds.append((name, seed, seed > 0.0 and poly.normal.dot(tamer_hair.facing(poly.center)) < 0.0))
    beside = [[] for _ in me.polygons]
    first: dict = {}
    for poly in me.polygons:
        for key in poly.edge_keys:
            if key in first:
                beside[first[key]].append(poly.index)
                beside[poly.index].append(first[key])
            else:
                first[key] = poly.index
    piece = [-1] * len(me.polygons)
    count = 0
    for start in sorted(range(len(me.polygons)), key=lambda i: -me.polygons[i].area):
        if piece[start] >= 0:
            continue
        middle = normals[start] * me.polygons[start].area
        whole = kinds[start][1] > 0.0 and start not in turns
        turn = math.cos(math.radians(turns.get(start, SMALL_TURN if kinds[start][0] in SMALL else PIECE_TURN)))
        waiting = [(0.0, start)]
        while waiting:
            _, at = heapq.heappop(waiting)
            if piece[at] >= 0 or (not whole and normals[at].dot(middle.normalized()) < turn):
                continue
            piece[at] = count
            middle += normals[at] * me.polygons[at].area
            for other in beside[at]:
                if piece[other] < 0 and kinds[other] == kinds[start]:
                    heapq.heappush(waiting, (-normals[other].dot(middle.normalized()), other))
        count += 1
    return piece


def lay_flat(me: bpy.types.Mesh, piece: list[int]) -> None:
    """Unwraps the active mesh along the borders of its pieces, all at one scale."""
    beside: dict = {}
    for poly in me.polygons:
        for key in poly.edge_keys:
            beside.setdefault(key, set()).add(piece[poly.index])
    for edge in me.edges:
        edge.use_seam = len(beside.get(edge.key, ())) != 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.001)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")


def unwrap(ob: bpy.types.Object) -> None:
    """One unwrap for the whole body, the face, eyes and hair scaled up before packing."""
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    me = ob.data
    head_group = ob.vertex_groups["head"].index
    on_head = [any(g.group == head_group and g.weight > 0.99 for g in v.groups) for v in me.vertices]
    turns: dict = {}
    for _ in range(CUTS):
        piece = pieces(me, turns)
        lay_flat(me, piece)
        uv = me.uv_layers.active.data
        for poly in me.polygons:
            name = me.materials[poly.material_index].name
            k = FACE_DETAIL if name == "skin" and all(on_head[v] for v in poly.vertices) else DETAIL.get(name, 1.0)
            for i in poly.loop_indices:
                uv[i].uv = uv[i].uv * k
        pack(me, piece)
        shared, faces = shared_texels(me)
        used = used_share(me)
        print("TAMER layout: %d pieces, %d texels under two faces, %.0f %% of the texture used" % (max(piece) + 1, shared, used * 100.0))
        if shared <= SHARED_MOST:
            break
        folded = {piece[i] for i in faces}
        for i, k in enumerate(piece):
            if k in folded:
                small = me.materials[me.polygons[i].material_index].name in SMALL
                turns[i] = TIGHTER * turns.get(i, SMALL_TURN if small else PIECE_TURN)
    if shared > SHARED_MOST:
        raise SystemExit("the paint's layout lies on itself: %d texels are shared (at most %d)" % (shared, SHARED_MOST))
    if used < USED_LEAST:
        raise SystemExit("the paint's pieces are too small: they use %.2f of the texture (at least %.2f)" % (used, USED_LEAST))


# ---------------------------------------------------------------- the paint

## Hand-placed folds, on the tamer's right (the paint mirrors them): from, to, width, strength.
SHIRT_FOLDS = [
    # From the armpit over the chest and the back, down the side, over the hem.
    ((0.136, 0.050, 1.108), (0.076, 0.094, 1.050), 0.020, 0.7), ((0.138, -0.052, 1.108), (0.086, -0.086, 1.044), 0.021, 0.55),
    ((0.138, 0.024, 1.030), (0.126, 0.070, 0.945), 0.019, 0.4), ((0.156, 0.046, 0.872), (0.094, 0.110, 0.822), 0.018, 0.6),
    ((0.056, 0.128, 0.765), (0.048, 0.118, 0.852), 0.015, 0.55), ((0.160, -0.038, 0.765), (0.152, -0.047, 0.872), 0.016, 0.6),
    # From the armpit up over the sleeve, inside the elbow and round its back, above the cuff.
    ((0.150, 0.050, 1.100), (0.186, 0.050, 1.150), 0.013, 0.45), ((0.152, -0.056, 1.098), (0.188, -0.056, 1.146), 0.013, 0.4),
    ((0.160, 0.026, 0.972), (0.226, 0.026, 0.984), 0.011, 0.9), ((0.162, 0.028, 0.938), (0.222, 0.030, 0.952), 0.011, 0.75),
    ((0.228, -0.022, 0.992), (0.204, -0.058, 0.972), 0.011, 0.5), ((0.170, 0.032, 0.816), (0.236, 0.028, 0.828), 0.010, 0.7),
    ((0.168, -0.028, 0.838), (0.236, -0.026, 0.830), 0.010, 0.6),
]
JOGGERS_FOLDS = [
    # Out from the crotch, front and back; round the knee; where the cloth bags over the ankle.
    ((0.008, 0.106, 0.725), (0.080, 0.110, 0.701), 0.014, 0.8), ((0.012, 0.094, 0.689), (0.056, 0.100, 0.613), 0.014, 0.8),
    ((0.010, -0.112, 0.717), (0.082, -0.107, 0.689), 0.015, 0.8), ((0.014, -0.096, 0.677), (0.066, -0.096, 0.609), 0.014, 0.7),
    ((0.036, -0.062, 0.476), (0.136, -0.060, 0.446), 0.021, 0.6), ((0.140, -0.052, 0.428), (0.050, -0.070, 0.404), 0.019, 0.5),
    ((0.036, 0.050, 0.404), (0.090, 0.074, 0.388), 0.013, 0.5), ((0.040, 0.046, 0.236), (0.112, 0.062, 0.224), 0.011, 0.9),
    ((0.060, 0.062, 0.262), (0.146, 0.034, 0.250), 0.012, 0.6), ((0.036, -0.052, 0.228), (0.138, -0.054, 0.246), 0.017, 0.6),
    ((0.044, 0.070, 0.500), (0.120, 0.072, 0.478), 0.015, 0.9), ((0.140, 0.040, 0.462), (0.076, 0.074, 0.430), 0.013, 0.7),
    ((0.148, 0.030, 0.330), (0.084, 0.066, 0.296), 0.013, 0.7), ((0.150, 0.010, 0.690), (0.120, 0.080, 0.640), 0.014, 0.6),
]
## The shine lies this far down each lock (0 its root, 1 its tip).
SHINE_AT = 0.36
## The stripes: each band is STRIPE metres high; the first charcoal one starts at STRIPE_FROM.
STRIPE = 0.084
STRIPE_FROM = 0.802
## Further out than this, low down, it is a sleeve.
SLEEVE_X = 0.170
## At the neck: from here up a thin red band, then the charcoal rib. The neck lies RIB_DROP lower at the throat than at the nape.
RED_BAND = 1.2365
RIB_FROM = 1.2475
RIB_DROP = 0.012
## Warm spots on the skin: (centre on the tamer's right, radius, strength); shade spots likewise.
BLUSH = [((0.058, HY + 0.080, HZ - 0.060), 0.038, 1.0), ((0.112, HY - 0.006, HZ - 0.016), 0.030, 0.45),
         ((HIP_X, 0.056, KNEE_Z + 0.012), 0.050, 0.38), ((WRIST[0] + 0.012, 0.0, WRIST[2] - 0.075), 0.032, 0.3),
         ((WRIST[0] - 0.008, 0.0, WRIST[2] - 0.135), 0.036, 0.28), ((ELBOW[0], -0.05, ELBOW[2] - 0.06), 0.045, 0.25)]
EAR_SHADE = [((0.1130, HY - 0.026, HZ - 0.018), 0.0165, 0.90)]
## Drawn on the face, on the tamer's right and mirrored: (sideways, height from the head's centre, half width, half height,
## how soft its edge, colour, strength). The nose's underside with its nostril and the shade beside its wing; the crease a
## smile makes at the mouth's corner; the full lower lid.
FACE_MARKS = [(0.0, NOSE_Z - 0.0108, 0.0150, 0.0046, 0.55, "skin_shade", 0.62), (0.0078, NOSE_Z - 0.0112, 0.0040, 0.0021, 0.5, "nostril", 0.78),
              (0.0182, NOSE_Z - 0.0030, 0.0040, 0.0066, 1.0, "skin_shade", 0.28), (MOUTH_W + 0.0030, MOUTH_Z + MOUTH_UP + 0.0010, 0.0042, 0.0048, 1.0, "skin_shade", 0.26),
              (EYE_X, EYE_Z - EYE_LOW - 0.0050, 0.0190, 0.0030, 1.0, "blush", 0.20)]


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
    def add(self, *xs: Value) -> Value:
        out = xs[0]
        for x in xs[1:]:
            out = self.math("ADD", out, x)
        return out

    def mul(self, *xs: Value) -> Value:
        out = xs[0]
        for x in xs[1:]:
            out = self.math("MULTIPLY", out, x)
        return out

    def sub(self, a: Value, b: Value) -> Value:
        return self.math("SUBTRACT", a, b)

    def both_of(self, *xs: Value) -> Value:
        out = xs[0]
        for x in xs[1:]:
            out = self.math("MINIMUM", out, x)
        return out

    def any_of(self, *xs: Value) -> Value:
        out = xs[0]
        for x in xs[1:]:
            out = self.math("MAXIMUM", out, x)
        return out

    def less(self, v: Value, limit: float, soft: float = 0.0006) -> Value:
        """1 where v < limit, with a drawn (slightly soft) edge."""
        return self.ramp(v, limit + soft, limit - soft)

    def more(self, v: Value, limit: float, soft: float = 0.0006) -> Value:
        return self.ramp(v, limit - soft, limit + soft)

    def stroke(self, v: Value, half: float, soft: float = 0.0006) -> Value:
        """1 within `half` of v = 0."""
        return self.less(self.math("ABSOLUTE", v), half, soft)

    def vec(self, op: str, a: Value, b: Value = None, out: str = "Vector") -> Value:
        n = self.node("ShaderNodeVectorMath", operation=op)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (tuple, list, Vector)):
                n.inputs[i].default_value = tuple(v)
            else:
                self.link(v, n.inputs[i])
        return n.outputs[out]

    def to_segment(self, a: Value, b: Value, pos: Value = None) -> Value:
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

    def near_both(self, centre: Vector, radius: float) -> Value:
        """near(), the same on both sides of the body."""
        return self.ramp(self.vec("DISTANCE", self.both, centre, "Value"), radius, 0.0)

    def folds(self, strokes: list) -> Value:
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

    def ellipse(self, u: Value, v: Value, cu: float, cv: float, ru: float, rv: float, soft: float = 0.05) -> Value:
        """1 inside an ellipse."""
        a = self.math("DIVIDE", self.sub(u, cu), ru)
        b = self.math("DIVIDE", self.sub(v, cv), rv)
        r = self.math("SQRT", self.add(self.mul(a, a), self.mul(b, b)))
        return self.ramp(r, 1.0 + soft, 1.0 - soft), r

    def crest(self, u: Value, v: Value, r: float) -> Value:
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
    def height(self, name: str) -> Value:
        """The relief of colour `name` as a height around 0 (roughly -0.5 to 0.5), or None."""
        if name in self._relief:
            return self._relief[name]
        h = self._height(PAINT[name].get("relief"))
        self._relief[name] = h
        return h

    def _height(self, kind: str) -> Value:
        if kind is None:
            return None
        front = self.more(self.y, 0.0, 0.004)
        if kind == "shirt":
            # Stitches: down the sides, round the armholes, a double row over the hem and the cuffs.
            h = self.folds(SHIRT_FOLDS)
            body = self.less(self.absx, 0.165, 0.004)
            side = self.mul(self.stroke(self.y, 0.0012, 0.0012), body, self.less(self.z, 1.10, 0.004))
            hem = self.mul(self.any_of(self.stroke(self.sub(self.z, 0.7735), 0.0009, 0.0009), self.stroke(self.sub(self.z, 0.7785), 0.0009, 0.0009)), body)
            return self.sub(h, self.mul(self.any_of(side, hem, self.stroke(self.armhole(), 0.0014, 0.0014)), 0.35))
        if kind == "joggers":
            h = self.folds(JOGGERS_FOLDS)
            seam = self.mul(self.stroke(self.add(self.y, -0.002), 0.0012, 0.0012), self.more(self.absx, HIP_X + 0.02, 0.004), self.more(self.z, 0.19, 0.004))
            pocket = self.mul(self.less(self.to_segment((0.100, 0.100, 0.800), (0.140, 0.062, 0.716)), 0.0020, 0.0014), front)
            # The gathered cuff and the cloth pulled together above it.
            turn = self.math("SINE", self.mul(self.math("ARCTAN2", self.y, self.sub(self.absx, HIP_X)), 22.0))
            gather = self.mul(turn, self.add(self.mul(self.less(self.z, 0.186, 0.002), 0.34), self.mul(self.ramp(self.z, 0.222, 0.188), 0.12)))
            return self.sub(self.add(h, gather), self.mul(self.any_of(seam, pocket), 0.35))
        if kind == "rib":
            # Ribbing round the body (cuffs, hem, socks) or fanning round the neck.
            angle = self.math("ARCTAN2", self.y, self.sub(self.absx, 0.0))
            arm = self.more(self.absx, 0.120, 0.002)
            round_arm = self.math("ARCTAN2", self.y, self.sub(self.absx, WRIST[0]))
            round_leg = self.math("ARCTAN2", self.y, self.sub(self.absx, HIP_X))
            low = self.less(self.z, 0.3, 0.01)
            body = self.math("SINE", self.mul(angle, 70.0))
            pick = self.mixf(self.mixf(body, self.math("SINE", self.mul(round_arm, 26.0)), arm), self.math("SINE", self.mul(round_leg, 24.0)), low)
            return self.mul(pick, 0.32)
        if kind == "pack":
            return self.mul(self.noise(0.05, detail=2.0), 0.5)
        if kind == "leather":
            return self.mul(self.noise(0.012, detail=3.0), 0.6)
        if kind == "roll":
            return self.mul(self.noise(0.02, (0.4, 1.0, 1.0), 2.0), 0.9)
        if kind == "shoe":
            stitch = self.stroke(self.toe_line(), 0.0012, 0.0010)
            mesh = self.mul(self.math("SINE", self.mul(self.y, 900.0)), self.math("SINE", self.mul(self.add(self.x, self.z), 900.0)), 0.25)
            return self.sub(self.mul(mesh, self.more(self.toe_line(), 0.002)), self.mul(stitch, 0.7))
        if kind == "sole":
            groove = self.stroke(self.sub(self.z, 0.0215), 0.0011, 0.0010)
            tread = self.mul(self.math("SINE", self.mul(self.y, 520.0)), self.less(self.z, 0.010, 0.002), 0.3)
            return self.sub(tread, self.mul(groove, 0.7))
        raise ValueError("no relief called %s" % kind)

    def mixf(self, a: Value, b: Value, fac: Value) -> Value:
        n = self.node("ShaderNodeMix", data_type="FLOAT")
        self.link(fac, n.inputs[0])
        for i, v in ((2, a), (3, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.link(v, n.inputs[i])
        return n.outputs[0]

    # lines of the pattern pieces
    def armhole(self) -> Value:
        """0 on the seam where a sleeve is sewn on, a slanted line down from the shoulder's end."""
        return self.sub(self.absx, self.sub(0.148, self.mul(self.math("MAXIMUM", self.sub(self.z, 1.10), 0.0), 0.12)))

    def toe_line(self) -> Value:
        """Under 0 on the shoe's toe cap."""
        side = self.sub(self.absx, HIP_X)
        return self.sub(self.add(0.122, self.mul(self.math("ABSOLUTE", side), 0.35), self.mul(self.sub(self.z, 0.05), 0.9)), self.y)

    def noted(self, name: str) -> Value:
        """What the mesh notes on its points under `name`."""
        n = self.node("ShaderNodeAttribute", attribute_name=name, attribute_type="GEOMETRY")
        return n.outputs["Fac"]

    # colour
    def prints(self, name: str, c: Value) -> Value:
        """What is drawn on a colour: the stripes, the shoe's pieces, the eyes."""
        if name == "shirt":
            # Bands by height alone, so they meet from body to sleeve; hand-drawn edges, never quite level.
            up = self.add(self.sub(self.z, STRIPE_FROM), self.mul(self.noise(0.09, (1.0, 1.0, 0.4), 1.0), 0.0018))
            wave = self.sub(self.math("PINGPONG", self.sub(up, STRIPE / 2.0), STRIPE), STRIPE / 2.0)
            c = self.mix(c, COLOURS["stripe"], self.mul(self.less(wave, 0.0, 0.0007), self.more(self.z, STRIPE_FROM - 0.02)))
            # The sleeves hang a little lower than the shirt's stripes begin: charcoal down to the cuff.
            c = self.mix(c, COLOURS["stripe"], self.mul(self.more(self.absx, SLEEVE_X), self.less(self.z, STRIPE_FROM + 0.01)))
            level = self.add(self.z, self.mul(self.ramp(self.y, -0.05, 0.07), RIB_DROP))
            c = self.mix(c, COLOURS["shirt"], self.more(level, RED_BAND, 0.0007))
            return self.mix(c, COLOURS["trim"], self.more(level, RIB_FROM, 0.0007))
        if name == "shoe":
            c = self.mix(c, COLOURS["shoe_cap"], self.less(self.toe_line(), 0.0))
            heel = self.sub(self.add(self.y, 0.030), self.mul(self.sub(self.z, 0.06), -0.45))
            c = self.mix(c, COLOURS["shoe_cap"], self.less(heel, 0.0))
            return self.shade(c, self.mul(self.any_of(self.stroke(heel, 0.0016), self.stroke(self.toe_line(), 0.0016)), 0.55))
        if name == "sole":
            return self.shade(c, self.mul(self.stroke(self.sub(self.z, 0.0300), 0.0018), 0.7))
        if name == "leather":
            u, v = self.x, self.sub(self.z, PACK.z - 0.087)
            gate = self.less(self.y, PACK.y + PACK_SHIFT.y - 0.078, 0.001)
            mark = self.crest(u, v, 0.0215)
            return self.mix(c, COLOURS["metal"], self.mul(mark, gate))
        if name == "roll":
            bands = self.any_of(self.stroke(self.sub(self.absx, 0.104), 0.0040), self.stroke(self.sub(self.absx, 0.030), 0.0050), self.stroke(self.sub(self.absx, 0.018), 0.0022))
            return self.mix(c, COLOURS["roll_end"], bands)
        if name == "roll_end":
            du, dv = self.sub(self.y, ROLL.y + PACK_SHIFT.y), self.sub(self.z, ROLL.z)
            r = self.math("SQRT", self.add(self.mul(du, du), self.mul(dv, dv)))
            turn = self.math("DIVIDE", self.math("ARCTAN2", dv, du), 2.0 * math.pi)
            ring = self.math("FRACT", self.add(self.math("DIVIDE", r, 0.0095), turn))
            return self.mix(c, COLOURS["roll"], self.ramp(self.math("ABSOLUTE", self.sub(ring, 0.5)), 0.24, 0.32))
        if name == "eye":
            return self.eye(c)
        return c

    def eye(self, c: Value) -> Value:
        """The drawn eye: white under the lid's soft shade, a tall iris with a dark rim, dark above
        and glowing below, the pupil and two lights from the same side on both eyes."""
        out = self.sub(self.absx, EYE_X)
        u = self.mul(self.math("SIGN", self.x), out)
        v = self.sub(self.z, HZ + EYE_Z)
        c = self.mix(c, hexc("b9a3a6"), self.mul(self.ramp(v, 0.0060, 0.0190), 0.70))
        cu, cv, ru, rv = -0.0014, 0.0002, 0.0165, 0.0174
        rim, far = self.ellipse(out, v, cu, cv, ru, rv, 0.045)
        c = self.mix(c, hexc("1d100c"), rim)
        body = self.mix(COLOURS["iris"], hexc("26150f"), self.ramp(v, -0.002, 0.0125))
        body = self.mix(body, hexc("7a4a2c"), self.mul(self.ramp(v, -0.0025, -0.0135), 0.75))
        c = self.mix(c, body, self.ramp(far, 0.91, 0.82))
        pupil, _f = self.ellipse(out, v, cu, cv + 0.0008, ru * 0.44, rv * 0.48, 0.10)
        c = self.mix(c, hexc("120a08"), pupil)
        big, _f = self.ellipse(u, v, -0.0052, 0.0064, 0.0043, 0.0046, 0.10)
        c = self.mix(c, (1.0, 1.0, 1.0), big)
        small, _f = self.ellipse(u, v, 0.0052, -0.0062, 0.0020, 0.0020, 0.15)
        return self.mix(c, (1.0, 0.95, 0.88), self.mul(small, 0.85))

    def build(self, name: str, image: bpy.types.Image) -> None:
        spec = PAINT[name]
        c = self.mix(COLOURS[name], COLOURS[name], 0.0)
        c = self.prints(name, c)
        if spec["var"]:
            # Brush patches: lighter and warmer, darker and cooler, in two sizes.
            n = self.add(self.mul(self.noise(spec["size"]), 2.0), self.noise(spec["size"] * 0.28, detail=2.0))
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
            # The fringe shades the face: painted a little lighter than the limbs.
            c = self.mix(c, COLOURS["skin_light"], self.mul(self.near(Vector(HEAD_CENTRE) + Vector((0.0, 0.070, -0.020)), 0.165), 0.8))
            tip = MARKS["nose"]
            front = self.ramp(self.y, HY + 0.045, HY + 0.060)
            for cx, cz, half, tall, soft, colour, amount in FACE_MARKS:
                spot, _f = self.ellipse(self.absx, self.sub(self.z, HZ), cx, cz, half, tall, soft)
                c = self.mix(c, COLOURS[colour], self.mul(spot, front, amount))
            c = self.mix(c, hexc("fbdcc4"), self.mul(self.near(tip + Vector((0.0, 0.001, 0.0040)), 0.0095), 0.65))
        if name == "hair":
            # Strands run down each lock (tamer_hair.py notes where on its lock a point lies), no two locks alike.
            along, across, seed = (self.noted(note) for note in (tamer_hair.ALONG, tamer_hair.ACROSS, tamer_hair.SEED))
            bend = self.mul(self.noise(0.05, detail=1.0), 1.2)
            broad = self.math("SINE", self.add(self.mul(across, 5.0), self.mul(seed, 40.0), bend))
            fine = self.math("SINE", self.add(self.mul(across, 17.0), self.mul(seed, 90.0), self.mul(bend, 2.0)))
            strand = self.add(self.mul(broad, 0.55), self.mul(fine, 0.45))
            c = self.mix(c, COLOURS["hair_light"], self.mul(self.ramp(strand, 0.05, 0.75), self.ramp(along, 1.0, 0.45), 0.75))
            c = self.mix(c, self.mix(c, (0.58, 0.53, 0.56), 1.0, "MULTIPLY"), self.mul(self.ramp(strand, -0.20, -0.80), 0.85))
            # Each lock is dark at its edges and its root, so it stands off the one beside it.
            edge = self.ramp(self.math("ABSOLUTE", across), 0.62, 1.0)
            c = self.mix(c, self.mix(c, (0.42, 0.38, 0.42), 1.0, "MULTIPLY"), self.math("MAXIMUM", edge, self.ramp(along, 0.12, 0.0)))
            # One narrow shine where the lock bends over the crown's edge, its ends ragged with the strands.
            place = self.sub(self.sub(along, SHINE_AT), self.mul(self.add(strand, self.mul(self.sub(seed, 0.5), 1.4)), 0.075))
            shine = self.mul(self.ramp(self.math("ABSOLUTE", place), 0.085, 0.015), self.ramp(strand, -0.35, 0.35), self.sub(1.0, edge))
            c = self.mix(c, COLOURS["hair_shine"], self.mul(shine, 0.75))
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
                # The skin under the painted eye, the brow and the mouth shows when they move: no crease shade there.
                eye_, _f = self.ellipse(self.sub(self.absx, EYE_X), self.sub(self.z, HZ + EYE_Z), 0.0, 0.0, EYE_W * 1.12, EYE_TOP * 1.45, 0.12)
                brow_, _f = self.ellipse(self.sub(self.absx, EYE_X), self.sub(self.z, HZ + 0.0245), 0.0, 0.0, 0.034, 0.0140, 0.12)
                mouth_, _f = self.ellipse(self.x, self.sub(self.z, HZ + MOUTH_Z), 0.0, 0.0, 0.040, 0.0170, 0.12)
                bare = self.math("MAXIMUM", self.math("MAXIMUM", eye_, brow_), mouth_)
                open_ = self.math("MAXIMUM", open_, self.mul(bare, self.ramp(self.y, HY + 0.05, HY + 0.07)))
            if name == "shirt":
                # The armpit is shut at rest and open to the light with an arm up: only a little shade there.
                bare = self.ramp(self.near_both(Vector((SHOULDER[0], 0.0, tamer_shape.PIT_Z)), 0.110), 0.0, 0.45)
                open_ = self.math("MAXIMUM", open_, self.mul(bare, 0.72))
            soft = self.mix(spec.get("ao_tint", SHADE), (1.0, 1.0, 1.0), open_)
            c = self.mix(c, self.mix((1.0, 1.0, 1.0), soft, spec["ao"]), 1.0, "MULTIPLY")
        emit = self.node("ShaderNodeEmission")
        self.link(c, emit.inputs["Color"])
        self.finish(emit.outputs[0], image)

    def finish(self, shader: bpy.types.Node, image: bpy.types.Image) -> None:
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
    return base.bake_paint(ob, name, size, blend_dir, KidPainter, 48)
