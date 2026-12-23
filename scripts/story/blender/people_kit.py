"""What every person of the game but the tamer is made from (build_people.py): the small mesh tools, the
head with its drawn face, the hands and shoes, the paint and the bones. Their clothes are in
people_clothes.py, their hair, beards and glasses in people_hair.py.

Style: docs/art-style.md. Needs Blender 5.0 or newer, headless. Blender axes: x is the person's right, y
forward, z up; feet on z = 0. Everything is built and painted at the tamer's measures (tamer_body.py: a kid of
1.59 m), then grown to the person's own by Build (a taller body, a smaller head, wider shoulders).

Colours: the paint is baked nearly white and each part of a person (skin, hair, top, ...) carries its colour in
the mesh (REGIONS), so the game can dress one model as many people (scripts/story/people_paint.gd) with one
texture and one material. Only the eyes, lips and metal have their own colours in the texture.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

import tamer_body as base
from tamer_body import (ELBOW, HEAD_CENTRE, HEAD_HALF, HIP_X, HIP_Z, KNEE_Z, WRIST, Painter, bvh_of, ease, ellipsoid, mirror, oriented, soft_box, surface, weigh)

HX, HY, HZ = HEAD_CENTRE


def hexc(code: str) -> tuple:
    """A sRGB hex colour as linear RGB."""
    out = []
    for i in (0, 2, 4):
        c = int(code[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


# ---------------------------------------------------------------- the parts' colours

REGIONS = ["fixed", "skin", "hair", "top", "bottom", "trim", "shoes", "extra", "under", "socks", "brow"]
"""The parts of a person that take a colour of their own; a part's number is its place here. "fixed" keeps the
texture's colour (eyes, lips, metal). extra: an apron, vest, shawl or coat; under: the shirt beneath."""

COLOURS = {name: hexc(code) for name, code in {
    "skin": "e9ae86", "hair": "4c2d1d", "top": "db7b3e", "bottom": "4a5a80", "trim": "f0e4cb", "shoes": "7f4a2b",
    "extra": "a9492e", "under": "f0e4cb", "socks": "f0e8d8",
    "brow": "3f2417", "sole": "e6d8bf", "metal": "e2b64c", "eye": "f4efe6", "dark": "2a1712", "lip": "a8584a", "skin_shade": "c07a5c",
    "glass": "cfe6ee", "red": "c8322e",
}.items()}
"""Stand-in colours (what a part looks like before it is dressed) and the fixed parts' own."""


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
            # guess can turn the neck inside out).
            middle = sum((f.calc_center_median() * f.calc_area() for f in bm.faces), Vector()) / sum(f.calc_area() for f in bm.faces)
            if sum(f.normal.dot(f.calc_center_median() - middle) * f.calc_area() for f in bm.faces) < 0.0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
                print("PEOPLE %s: turned the right way out" % name)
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


## The nose's small painted shade: (across, up from its tip, radius, strength).
NOSE_STROKE = [(-0.0010, -0.0082, 0.0066, 0.75), (0.0046, -0.0072, 0.0062, 0.75), (0.0084, -0.0020, 0.0052, 0.45), (-0.0062, -0.0066, 0.0042, 0.35)]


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
    """The head, its points closer together over the face; the crown is left out (hair or a scalp covers it)."""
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
## skin lies under the eye, so nothing else has to cover it. `talk`: the mouth open and the brows a little
## up. The points sit in the groups `lids` and `talk` until then.
SHAPES: dict = {"blink": [], "talk": []}
SHAPE_GROUPS = {"blink": "lids", "talk": "talk"}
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
    `blink`), the brows and a small smile (which move in `talk`)."""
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
        print("PEOPLE blink %s: the eye is at least %s mm off the skin at a quarter, half, three quarters, shut" % (tag, ", ".join("%.1f" % (d * 1000.0) for d in off)))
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
        st, up = [], []
        for i in range(7):
            a = -1.0 + i / 3.0
            mid = HZ + 0.0275 + 0.0060 * (1.0 - a * a) + 0.0010 * a
            half = 0.0041 * (1.0 - 0.55 * ease((a + 0.1) / 1.1)) * (0.55 if i == 0 else 1.0) * (0.35 if i == 6 else 1.0)
            st.append((s * (EYE_X + 0.0025 + 0.0215 * a), mid - half, mid + half))
            up.append((s * (EYE_X + 0.0025 + 0.0215 * a), mid + 0.0050 - half, mid + 0.0050 + half))
        strip(marks, bvh, st, 0.0016, "brow", None, 0.0018, "talk", up)
        out.append(marks.finish(0, Y))
    mouth = Cage("mouth")
    st, wide = [], []
    for i in range(9):
        a = -1.0 + 0.25 * i
        z = HZ - 0.0665 + 0.0058 * a * a
        half = 0.0007 + 0.0014 * (1.0 - a * a)
        st.append((0.0195 * a, z - half, z + half))
        round_ = math.sqrt(max(0.0, 1.0 - a * a))
        wide.append((0.0160 * a, HZ - 0.0650 - 0.0105 * round_ - 0.0004, HZ - 0.0638 + 0.0008 * round_ + 0.0004))
    strip(mouth, bvh, st, 0.0015, "lip", None, 0.0002, "talk", wide)
    out.append(mouth.finish(0, Y))
    MARKS["bvh"] = bvh
    MARKS["nose"] = on_face(bvh, 0.0, HZ - 0.044)[0]
    MARKS["mouth"] = on_face(bvh, 0.0, HZ - 0.0665)[0]
    MARKS["nose_strokes"] = [(on_face(bvh, x, HZ - 0.044 + z)[0], radius, amount) for x, z, radius, amount in NOSE_STROKE]
    return out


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


# ---------------------------------------------------------------- the paint

LEVEL = {"skin": 0.84, "hair": 0.62, "fixed": 1.0}
"""How bright (linear) a part is painted: its colour in the mesh is the true colour over this. Hair is painted
darker, to leave room for its sheen."""
CLOTH_LEVEL = 0.84

SHADE = (0.60, 0.44, 0.50)
"""What a crease multiplies the paint by at full depth: a warm plum, never grey."""

CLOTH = {"var": 0.06, "size": 0.09, "ao": 0.75, "top": 0.07, "edge": 0.16, "depth": 0.0010, "fold_paint": 0.7}
PAINT = {
    "skin": {"var": 0.03, "size": 0.09, "ao": 0.6, "ao_tint": (0.84, 0.50, 0.42), "top": 0.03},
    "hair": {"var": 0.08, "size": 0.014, "stretch": (3.0, 3.0, 0.35), "ao": 0.7, "ao_tint": (0.42, 0.34, 0.36), "top": 0.0, "relief": "hair", "depth": 0.0010,
             "fold_paint": 0.3, "sheen": 0.75},
    "top": {**CLOTH, "relief": "top", "grad": (1.1, 0.45, 0.35)},
    "bottom": {**CLOTH, "relief": "bottom", "grad": (0.60, 0.40, 0.3), "edge": 0.2},
    "extra": {**CLOTH, "relief": "soft", "grad": (0.95, 0.30, 0.25), "edge": 0.22},
    "under": {"var": 0.04, "size": 0.05, "ao": 0.6, "top": 0.05},
    "trim": {"var": 0.03, "size": 0.05, "ao": 0.6, "top": 0.04, "relief": "rib", "depth": 0.0014, "fold_paint": 0.3, "edge": 0.08},
    "socks": {"var": 0.03, "size": 0.04, "ao": 0.6, "top": 0.04, "relief": "rib", "depth": 0.0012, "fold_paint": 0.3},
    "shoes": {"var": 0.07, "size": 0.05, "ao": 0.65, "top": 0.09, "relief": "leather", "depth": 0.0012, "fold_paint": 0.4, "edge": 0.24},
    "sole": {"var": 0.03, "size": 0.04, "ao": 0.6, "top": 0.03},
    "metal": {"var": 0.04, "size": 0.02, "ao": 0.5, "top": 0.16, "edge": 0.3},
    "red": {"var": 0.04, "size": 0.03, "ao": 0.4, "top": 0.08, "edge": 0.2},
    **{name: {"var": 0.0, "size": 0.02, "ao": 0.0, "top": 0.0} for name in ("eye", "dark", "lip", "skin_shade", "brow")},
}

## Hand-placed folds, on the person's right (the paint mirrors them): from, to, width, strength.
TOP_FOLDS = [
    ((0.142, 0.056, 1.130), (0.078, 0.104, 1.070), 0.021, 0.8), ((0.142, -0.055, 1.130), (0.088, -0.097, 1.062), 0.022, 0.6),
    ((0.150, 0.026, 1.055), (0.128, 0.078, 0.975), 0.020, 0.5), ((0.052, 0.116, 0.914), (0.046, 0.121, 0.972), 0.012, 0.8),
    ((0.108, 0.094, 0.914), (0.112, 0.092, 0.982), 0.013, 0.85), ((0.150, -0.030, 0.914), (0.150, -0.036, 0.980), 0.013, 0.8),
    ((0.082, -0.108, 0.914), (0.076, -0.111, 0.976), 0.013, 0.8), ((0.150, 0.040, 1.006), (0.220, 0.050, 1.018), 0.012, 1.0),
    ((0.160, 0.044, 1.046), (0.208, 0.052, 1.062), 0.011, 0.7), ((0.232, -0.010, 1.032), (0.206, -0.052, 1.008), 0.012, 0.6),
    ((0.204, 0.050, 1.196), (0.214, 0.050, 1.112), 0.014, 0.55), ((0.203, -0.050, 1.196), (0.212, -0.052, 1.112), 0.014, 0.55),
    # The lower sleeve: in the crook of the arm and gathered over the cuff.
    ((0.160, 0.046, 0.972), (0.222, 0.050, 0.958), 0.012, 0.9), ((0.168, 0.044, 0.852), (0.226, 0.040, 0.838), 0.010, 0.8), ((0.176, -0.040, 0.846), (0.236, -0.030, 0.862), 0.010, 0.7),
]
BOTTOM_FOLDS = [
    ((0.008, 0.106, 0.752), (0.080, 0.110, 0.728), 0.014, 0.9), ((0.012, 0.094, 0.716), (0.056, 0.100, 0.640), 0.014, 0.9),
    ((0.010, -0.112, 0.744), (0.082, -0.107, 0.716), 0.015, 0.9), ((0.014, -0.096, 0.704), (0.066, -0.096, 0.636), 0.014, 0.8),
    ((0.052, 0.112, 0.820), (0.140, 0.064, 0.786), 0.014, 0.5), ((0.152, -0.064, 0.712), (0.154, -0.058, 0.616), 0.014, 0.55),
    # Behind the knee, over it, and where the cloth breaks on the shoe.
    ((0.046, -0.066, 0.470), (0.130, -0.066, 0.456), 0.013, 0.9), ((0.050, -0.064, 0.436), (0.126, -0.064, 0.420), 0.012, 0.7), ((0.048, 0.080, 0.510), (0.116, 0.078, 0.528), 0.013, 0.5),
    ((0.040, 0.066, 0.158), (0.128, 0.060, 0.146), 0.013, 0.9), ((0.138, -0.030, 0.176), (0.100, -0.066, 0.150), 0.013, 0.7), ((0.046, 0.066, 0.214), (0.118, 0.066, 0.196), 0.012, 0.5),
]
## Warm spots on the skin: (centre on the person's right, radius, strength); shade spots likewise.
BLUSH = [((0.055, HY + 0.092, HZ - 0.046), 0.034, 0.72), ((0.112, HY - 0.006, HZ - 0.016), 0.030, 0.45), ((HIP_X, 0.056, KNEE_Z + 0.012), 0.050, 0.38),
         ((WRIST[0] + 0.012, 0.0, WRIST[2] - 0.075), 0.032, 0.3), ((WRIST[0] - 0.008, 0.0, WRIST[2] - 0.135), 0.036, 0.28), ((ELBOW[0], -0.05, ELBOW[2] - 0.06), 0.045, 0.25)]
EAR_SHADE = [((0.1220, HY - 0.001, HZ - 0.018), 0.0230, 0.5)]
## An old face's lines (a stroke each): from the nose round the mouth, under the eye, at its outer corner, on the brow.
AGE_LINES = [((0.0190, HY + 0.121, HZ - 0.046), (0.0330, HY + 0.111, HZ - 0.066), 0.0040, 0.55), ((0.0290, HY + 0.114, HZ - 0.0370), (0.0560, HY + 0.103, HZ - 0.0400), 0.0032, 0.38),
             ((0.0700, HY + 0.094, HZ - 0.0060), (0.0820, HY + 0.082, HZ + 0.0010), 0.0028, 0.42), ((0.0700, HY + 0.094, HZ - 0.0150), (0.0820, HY + 0.082, HZ - 0.0200), 0.0028, 0.42)]


class Look:
    """What a person's face is like: set before their head is built (people_kit.look)."""

    def __init__(self) -> None:
        self.iris = "6a4a2a"
        self.iris_light = "c99a58"
        self.iris_dark = "3a2414"
        self.age = 0.0
        self.freckles = 0.0
        self.hair_level = LEVEL["hair"]
        self.pattern = {}


look = Look()


class PeoplePainter(Painter):
    """The bake shader of one part (see PAINT): brush patches, folds, seams, coloured shade in the creases and
    light on the turned edges, over a nearly white ground (LEVEL); or (build_normal) its relief alone."""

    def __init__(self, mat: bpy.types.Material) -> None:
        super().__init__(mat)
        self.absx = self.math("ABSOLUTE", self.x)
        both = self.node("ShaderNodeCombineXYZ")
        self.link(self.absx, both.inputs[0])
        self.link(self.y, both.inputs[1])
        self.link(self.z, both.inputs[2])
        self.both = both.outputs[0]
        self._relief: dict = {}

    def mix(self, a, b, fac, mode: str = "MIX"):
        """Painter.mix without its clamp: a light may be brighter than the ground until its level is on (build())."""
        out = super().mix(a, b, fac, mode)
        out.node.clamp_result = False
        return out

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

    def ellipse_at(self, spots: list, soft: float):
        """1 inside any of the round `spots` ((x, z), radius), drawn on the front."""
        out = None
        for (x, z), r in spots:
            d = self.vec("DISTANCE", self.pos, (x, 0.0, z), "Value")
            v = self.ramp(d, r + soft, r - soft)
            out = v if out is None else self.any_of(out, v)
        return out

    def height(self, name: str):
        """The relief of part `name` as a height around 0 (roughly -0.5 to 0.5), or None."""
        if name not in self._relief:
            self._relief[name] = self._height(PAINT[name].get("relief"))
        return self._relief[name]

    def _height(self, kind):
        if kind is None:
            return None
        front = self.more(self.y, 0.0, 0.004)
        if kind == "top":
            side = self.mul(self.stroke(self.y, 0.0014, 0.0012), self.less(self.absx, 0.17, 0.004))
            # The armhole's seam: where the sleeve is set in.
            arm = self.mul(self.stroke(self.sub(self.absx, self.add(0.138, self.mul(self.sub(self.z, 1.19), -0.10))), 0.0016, 0.0012), self.more(self.z, 1.075, 0.004), self.less(self.z, 1.225, 0.004))
            return self.sub(self.folds(TOP_FOLDS), self.mul(self.any_of(side, arm), 0.35))
        if kind == "bottom":
            side = self.mul(self.stroke(self.sub(self.y, -0.004), 0.0015, 0.0012), self.more(self.absx, 0.11, 0.004))
            fly = self.mul(self.stroke(self.sub(self.x, 0.004), 0.0014, 0.0012), front, self.more(self.z, 0.765, 0.003))
            return self.sub(self.folds(BOTTOM_FOLDS), self.mul(self.any_of(side, fly), 0.35))
        if kind == "soft":
            return self.mul(self.noise(0.05, (1.6, 1.6, 0.35), 1.0), 0.8)
        if kind == "rib":
            arm = self.more(self.absx, 0.165, 0.002)
            round_arm = self.math("ARCTAN2", self.y, self.sub(self.absx, ELBOW[0]))
            round_leg = self.math("ARCTAN2", self.y, self.sub(self.absx, HIP_X))
            low = self.less(self.z, 0.3, 0.01)
            body = self.math("SINE", self.mul(self.math("ARCTAN2", self.y, self.absx), 70.0))
            pick = self.mixf(self.mixf(body, self.math("SINE", self.mul(round_arm, 26.0)), arm), self.math("SINE", self.mul(round_leg, 24.0)), low)
            return self.mul(pick, 0.32, self.less(self.z, 1.2, 0.004))
        if kind == "leather":
            return self.mul(self.noise(0.012, detail=3.0), 0.5)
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

    def pattern(self, name: str, c):
        """The cloth's print, in a lighter or darker tone of its own colour (look.pattern: part to kind)."""
        kind = look.pattern.get(name)
        if kind is None:
            return c
        if kind == "stripes":
            wave = self.math("SINE", self.mul(self.z, 2.0 * math.pi / 0.046))
            return self.shade(c, self.mul(self.more(wave, 0.15, 0.10), -0.30))
        if kind == "check":
            u = self.math("SINE", self.mul(self.x, 2.0 * math.pi / 0.052))
            v = self.math("SINE", self.mul(self.z, 2.0 * math.pi / 0.052))
            return self.shade(c, self.mul(self.add(self.more(u, 0.0, 0.08), self.more(v, 0.0, 0.08)), -0.17))
        if kind == "knit":
            u = self.math("SINE", self.mul(self.add(self.math("ARCTAN2", self.y, self.absx)), 34.0))
            v = self.math("SINE", self.mul(self.z, 2.0 * math.pi / 0.020))
            return self.shade(c, self.add(self.mul(u, 0.07), self.mul(v, 0.05)))
        if kind == "border":
            low = self.less(self.z, look.pattern.get(name + "_at", 0.56), 0.0008)
            line = self.stroke(self.sub(self.z, look.pattern.get(name + "_at", 0.56) + 0.022), 0.0045)
            return self.shade(c, self.mul(self.any_of(low, line), -0.34))
        if kind == "dots":
            u = self.math("SINE", self.mul(self.add(self.x, self.mul(self.y, 0.7)), 2.0 * math.pi / 0.044))
            v = self.math("SINE", self.mul(self.z, 2.0 * math.pi / 0.044))
            return self.shade(c, self.mul(self.more(self.mul(u, v), 0.74, 0.08), -0.30))
        if kind == "yoke":
            line = self.sub(self.z, self.add(1.150, self.mul(self.absx, 0.30)))
            c = self.shade(c, self.mul(self.more(line, 0.0), -0.30))
            return self.shade(c, self.mul(self.stroke(line, 0.0036), 0.55))
        raise ValueError("no pattern called %s" % kind)

    def eye(self, c):
        """The drawn eye: white under the lid's soft shade, a tall iris with a dark rim, dark above and glowing
        below, the pupil and two lights from the same side on both eyes."""
        out = self.sub(self.absx, EYE_X)
        u = self.mul(self.math("SIGN", self.x), out)
        v = self.sub(self.z, HZ + EYE_Z)
        k = EYE_TOP / 0.0200
        c = self.mix(c, hexc("b9a3a6"), self.mul(self.ramp(v, 0.004 * k, 0.0165 * k), 0.75))
        cu, cv, ru, rv = -0.0012, 0.0006, 0.0140 * (0.35 + 0.65 * k), 0.0178 * k
        rim, far = self.ellipse(out, v, cu, cv, ru, rv, 0.05)
        c = self.mix(c, tuple(x * 0.35 for x in hexc(look.iris_dark)), rim)
        body = self.mix(hexc(look.iris), hexc(look.iris_dark), self.ramp(v, -0.002, 0.012 * k))
        body = self.mix(body, hexc(look.iris_light), self.mul(self.ramp(v, -0.003, -0.0135 * k), 0.85))
        c = self.mix(c, body, self.ramp(far, 0.90, 0.80))
        pupil, _f = self.ellipse(out, v, cu, cv + 0.0008, ru * 0.44, rv * 0.50, 0.10)
        c = self.mix(c, hexc("0e1c1a"), pupil)
        big, _f = self.ellipse(u, v, -0.0048, 0.0078 * k, 0.0041, 0.0046, 0.12)
        c = self.mix(c, (1.0, 1.0, 1.0), big)
        small, _f = self.ellipse(u, v, 0.0052, -0.0070 * k, 0.0022, 0.0024, 0.2)
        return self.mix(c, (0.95, 1.0, 0.95), self.mul(small, 0.85))

    def skin(self, c):
        ground = COLOURS["skin"]
        blush, shade, light = (tuple(a / g for a, g in zip(hexc(h), ground)) for h in ("e58670", "c07a5c", "f8c89a"))
        for centre, radius, amount in BLUSH:
            c = self.mix(c, blush, self.mul(self.near_both(centre, radius), amount))
        for centre, radius, amount in EAR_SHADE:
            c = self.mix(c, shade, self.mul(self.near_both(centre, radius), amount))
        c = self.mix(c, light, self.mul(self.near(Vector(HEAD_CENTRE) + Vector((0.0, 0.085, -0.025)), 0.125), 0.5))
        for at, radius, amount in MARKS["nose_strokes"]:
            c = self.mix(c, shade, self.mul(self.near(at, radius), amount))
        c = self.mix(c, light, self.mul(self.near(MARKS["nose"] + Vector((-0.0015, 0.001, 0.004)), 0.0048), 0.6))
        c = self.mix(c, shade, self.mul(self.near(MARKS["mouth"] + Vector((0.0, 0.0, -0.0085)), 0.0085), 0.22))
        if look.age > 0.0:
            for a, b, width, amount in AGE_LINES:
                c = self.mix(c, shade, self.mul(self.ramp(self.to_segment(a, b), width, width * 0.25), amount * look.age, self.more(self.y, HY + 0.05)))
        if look.freckles > 0.0:
            for x, z, r in ((0.040, -0.040, 0.0026), (0.052, -0.036, 0.0022), (0.061, -0.043, 0.0026), (0.047, -0.049, 0.0022), (0.030, -0.036, 0.0020), (0.070, -0.036, 0.0020)):
                spot = self.near_both((x, on_face(MARKS["bvh"], x, HZ + z)[0].y, HZ + z), r * 1.6)
                c = self.mix(c, shade, self.mul(self.ramp(spot, 0.2, 0.5), look.freckles))
        return c

    def hair(self, c):
        """Darker at the roots, lighter where it stands off the head, one clean band of sheen."""
        d = self.vec("SUBTRACT", self.pos, HEAD_CENTRE)
        off = self.vec("LENGTH", self.vec("DIVIDE", d, (0.112, 0.124, 0.138)), None, "Value")
        c = self.shade(c, self.mul(self.ramp(off, 1.12, 1.0), -0.35))
        bright = 1.0 / look.hair_level
        c = self.mix(c, (bright, bright * 0.93, bright * 0.86), self.mul(self.ramp(off, 1.16, 1.42), 0.30))
        facing = self.vec("DOT_PRODUCT", self.normal, Vector((0.0, 0.25, 0.97)).normalized(), "Value")
        streak = self.add(facing, self.mul(self.noise(0.007, (4.0, 4.0, 0.3), 1.0), 0.30))
        return self.mix(c, (bright, bright * 0.95, bright * 0.88), self.mul(self.ramp(streak, 0.35, 0.68), 0.70))

    def build(self, name: str, image: bpy.types.Image) -> None:
        spec = PAINT[name]
        region = region_of(name)
        ground = COLOURS[name] if region == "fixed" else (1.0, 1.0, 1.0)
        c = self.pattern(name, self.mix(ground, ground, 0.0))
        if name == "eye":
            c = self.eye(c)
        if spec["var"]:
            # Brush patches: lighter and warmer, darker and cooler, in two sizes.
            stretch = spec.get("stretch", (1.0, 1.0, 1.0))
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
            c = self.skin(c)
        if name == "hair":
            c = self.hair(c)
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
                eye_, _f = self.ellipse(self.sub(self.absx, EYE_X), self.sub(self.z, HZ + EYE_Z), 0.0, 0.0018, EYE_W * 1.12, EYE_TOP * 1.08, 0.12)
                open_ = self.math("MAXIMUM", open_, self.mul(eye_, self.ramp(self.y, HY + 0.05, HY + 0.07)))
            soft = self.mix(spec.get("ao_tint", SHADE), (1.0, 1.0, 1.0), open_)
            c = self.mix(c, self.mix((1.0, 1.0, 1.0), soft, spec["ao"]), 1.0, "MULTIPLY")
        level = level_of(name)
        c = self.mix(c, (level, level, level), 1.0, "MULTIPLY")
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


def region_of(name: str) -> str:
    """The part of a person (REGIONS) a stand-in colour stands for."""
    return name if name in REGIONS else "fixed"


def level_of(name: str) -> float:
    region = region_of(name)
    return look.hair_level if region == "hair" else LEVEL.get(region, CLOTH_LEVEL)


COLOUR_LAYER = "Col"
## Brows are the hair's colour, this much darker (people_paint.gd, BROW).
BROW = 0.8


def colour_parts(ob: bpy.types.Object, dressed: dict) -> None:
    """Writes each face's colour into the mesh: its part's colour from `dressed` ({part: hex}) over the level it
    is painted at, and in the alpha which part it is (its place in REGIONS over 255), for the game to dress it anew."""
    me = ob.data
    layer = me.color_attributes.new(COLOUR_LAYER, "FLOAT_COLOR", "CORNER")
    values = []
    for m in me.materials:
        region = region_of(m.name)
        level = level_of(m.name)
        own = hexc(dressed.get("hair" if region == "brow" else region, "ffffff"))
        c = (1.0, 1.0, 1.0) if region == "fixed" else tuple(min(1.0, x * (BROW if region == "brow" else 1.0) / level) for x in own)
        values.append((*c, REGIONS.index(region) / 255.0))
    for poly in me.polygons:
        for i in poly.loop_indices:
            layer.data[i].color = values[poly.material_index]
    me.color_attributes.active_color = layer


# ---------------------------------------------------------------- shading and unwrapping

FACE_EGG = base.FACE_EGG
FACE_PARTS = ("skin", "eye", "dark", "brow", "lip", "skin_shade")
## Parts whose shading normals are evened out over their neighbours, how many times over: the shade then falls
## across a garment or a limb in one clean curve, the folds being painted.
EVEN = {"top": 12, "bottom": 10, "skin": 5, "socks": 4, "extra": 6}
KEEP = {"top": 0.86, "trousers": 0.80, "shoe": 0.52, "leg": 0.62, "finger0": 0.80, "finger1": 0.80, "finger2": 0.80, "finger3": 0.80, "collar": 0.62, "neck": 0.6, "laces": 0.7,
        "skirt": 0.55, "vest": 0.6, "apron": 0.55, "bib": 0.55, "shawl": 0.6, "hood": 0.62, "coat_tails": 0.6, "scarf": 0.6}
"""What share of its triangles each part keeps after smoothing (its name before the first dot)."""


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
        if name in FACE_PARTS and any(g.group in groups and g.weight > 0.99 for g in v.groups):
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


## How much more texture each part gets than the body's cloth (the face is looked at most).
DETAIL = {"hair": 1.25, "eye": 5.0, "brow": 1.5, "lip": 1.5, "shoes": 0.8, "sole": 0.6, "socks": 0.8}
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
