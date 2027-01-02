"""The trail hoodie: a zip-up jacket with a hood for the hero, sewn over his own shirt.

  python3 scripts/clothes/blender/build_hoodie.py [star-jacket]     writes assets/clothes/tops/trail-hoodie.glb (or star-jacket.glb: the same cut with a
  ribbed collar in place of the hood, and sleeves in a colour of their own) and holds/trail-hoodie.json ($HATS_OUT: another folder;
  $HOODIE_HERO: another tamer.glb; $HOODIE_LOOK: another of the LOOKS, written as a picture beside it, colours/<top>--<look>.jpg)

Everything is taken from assets/story/tamer/tamer.glb by rule, so it can be run again on a new hero with the same bones:
the shirt is the largest piece whose points hang on both forearms and the spine; the straps are the pieces that lie close over its shoulders.
The jacket's cloth is that shirt, evened out, a little fuller, and pressed in under the straps; cuffs, hem band, zip, hood, pockets and
strings are parts of the hat kit (hat_kit.py) laid on it. Bone weights and the shapes SHAPES come from the shirt's nearest spot.

The hold (json) says what the hero hides under it: the shirt's points that the jacket covers, by where they are at rest
(TopFit leaves out the triangles that have only such points).
"""

import json
import math
import os
import sys

import bpy
import bmesh  # (only there once bpy is)
import numpy as np
from PIL import Image
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hat_kit as kit
from hat_kit import TAU, Part, bump, dashes, ease, groove, mix, noise, pillow, spline, srgb, tube, unit

NAME = "star-jacket" if "star-jacket" in sys.argv else "trail-hoodie"
JACKET = NAME == "star-jacket"
HERO = os.environ.get("HOODIE_HERO") or os.path.normpath(os.path.join(kit.HERE, "../../../assets/story/tamer/tamer.glb"))
OUT = os.environ.get("HATS_OUT") or os.path.normpath(os.path.join(kit.HERE, "../../../assets/clothes/tops"))
WORK = os.environ.get("HATS_TMP") or bpy.app.tempdir
SHAPES = ("breath", "lift_L", "lift_R", "hem_front", "hem_back")

LOOKS = {
    "mustard": {"body": "e3a02f", "deep": "b9741f", "lining": "f6e7c8", "rib": "263350", "cord": "fbf0d8", "pull": "1f9a96", "teeth": "f3d58a", "patch": "1f9a96"},
    "teal": {"body": "1d8f8c", "deep": "136468", "lining": "f7e6c4", "rib": "263350", "cord": "fdf1d6", "pull": "f08a2c", "teeth": "f2cf7a", "patch": "f08a2c"},
    "berry": {"body": "c2453f", "deep": "8a2a33", "lining": "f7e6c4", "rib": "2b3450", "cord": "fdf1d6", "pull": "f0b23c", "teeth": "f2cf7a", "patch": "1f9a96"},
    # The jackets: "sleeve" and "sleeve_deep" (its folds) are the arms' own.
    "navy": {"body": "2c4a86", "deep": "1b2f5e", "lining": "f6e7c8", "rib": "f0b23c", "cord": "fbf0d8", "pull": "f0b23c", "teeth": "f3d58a", "patch": "f0b23c", "sleeve": "f1e6cc", "sleeve_deep": "c9b48c"},
    "forest": {"body": "2f7a52", "deep": "1c5138", "lining": "f6e7c8", "rib": "f1e6cc", "cord": "2f7a52", "pull": "f08a2c", "teeth": "f3d58a", "patch": "f08a2c", "sleeve": "e9a63a", "sleeve_deep": "bd7c22"},
    "plum": {"body": "6a4596", "deep": "452a69", "lining": "f6e7c8", "rib": "2b3450", "cord": "7fd6cf", "pull": "7fd6cf", "teeth": "e8e2f2", "patch": "7fd6cf", "sleeve": "dfe3ee", "sleeve_deep": "a9b0c8"},
}
OWN_LOOK = "navy" if JACKET else "mustard"
LOOK_NAME = os.environ.get("HOODIE_LOOK", OWN_LOOK)
LOOK = {k: srgb(v) for k, v in LOOKS[LOOK_NAME].items()}

# Measures (metres, the hero at rest; Blender's axes: x his right, y forward, z up).
FULL, FULL_SLEEVE = 0.0105, 0.0085  # how far the jacket stands off the shirt
PIT_Z, SLEEVE_X = 1.055, 0.182      # below the first, what lies past the second is a sleeve
HEM_CUT, CUFF_CUT = 0.766, 0.813    # the cloth ends here, inside the band and the cuffs
BAND = (0.722, 0.784)               # hem band
CUFF = (0.782, 0.838)
OPEN_Z, NECK_Z, OPEN_X = 1.070, 1.235, 0.047  # the zip is open from the first up; half as wide as the third at the second
ARMHOLE = (0.150, 1.170, 0.18)      # with the arms held out: how far from the middle at this height, and how much further for each metre lower
TRIS = 5000
STRAP_DEEP, STRAP_GAP = 0.0115, 0.0030  # the cloth lies this far under a strap's outer face, and at least so far under its inner one
STRAP_NEAR = (0.004, 0.030)             # so close to a strap the cloth moves wholly with it, from the second on with the shirt


# ---------------------------------------------------------------- the hero


class Hero:
    """tamer.glb at rest, taken apart: his shirt (welded), its weights and shapes, the straps and the rest."""

    def __init__(self):
        kit.start()
        bpy.ops.import_scene.gltf(filepath=HERO)
        self.ob = next(o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys)
        self.rig = self.ob.parent
        me = self.ob.data
        self.bones = [g.name for g in self.ob.vertex_groups]
        self.p = np.array([v.co[:] for v in me.vertices])
        self.f = np.array([q.vertices[:] for q in me.polygons])
        self.w = np.zeros((len(self.p), len(self.bones)))
        for v in me.vertices:
            for g in v.groups:
                self.w[v.index, g.group] = g.weight
        self.shapes = {}
        for name in SHAPES:
            key = me.shape_keys.key_blocks.get(name)
            if key is not None:
                self.shapes[name] = np.array([k.co[:] for k in key.data]) - self.p
        self.piece = self.pieces()
        arm = {t: self.w[:, [i for i, b in enumerate(self.bones) if b == "forearm." + t]].sum(1) for t in "LR"}
        spine = self.w[:, self.bones.index("spine")]
        best = [k for k in np.unique(self.piece) if all(q[self.piece == k].max() > 0.5 for q in (arm["L"], arm["R"], spine))]
        self.shirt_id = max(best, key=lambda k: np.sum(self.piece == k))
        self.is_shirt = self.piece == self.shirt_id
        self.shirt_f = self.f[self.is_shirt[self.f[:, 0]]]
        # Straps and pack: what lies outside the shirt and hangs on the chest or the pack.
        pack = self.w[:, self.bones.index("pack")]
        self.over = [k for k in np.unique(self.piece) if k != self.shirt_id and self.carries(k, pack)]
        self.over_f = self.f[np.isin(self.piece[self.f[:, 0]], self.over)]

        self.straps = Straps(self, [k for k in self.over if pack[self.piece == k].mean() < 0.6])

    def carries(self, k, pack):
        return pack[self.piece == k].max() > 0.5

    def pieces(self):
        key, at = {}, np.zeros(len(self.p), int)
        for i, q in enumerate(map(tuple, np.round(self.p * 20000).astype(int))):
            at[i] = key.setdefault(q, len(key))
        up = list(range(len(key)))

        def root(a):
            while up[a] != a:
                up[a] = up[up[a]]
                a = up[a]
            return a
        for a, b, c in at[self.f]:
            r = root(a)
            up[root(b)] = r
            up[root(c)] = r
        self.weld = at
        return np.array([root(a) for a in at])


class Straps:
    """The straps and the buckles on them: where they lie on the shirt, and how they move."""

    def __init__(self, hero, pieces):
        self.h = hero
        faces = lambda ids: hero.f[np.isin(hero.piece[hero.f[:, 0]], ids)]
        near = BVHTree.FromPolygons(hero.p.tolist(), faces(pieces).tolist())
        for k in np.unique(hero.piece):
            q = hero.p[hero.piece == k]
            if k not in pieces and len(q) < 60 and all(near.find_nearest(Vector(a), 0.02)[0] is not None for a in q):
                pieces = pieces + [k]
        self.f = faces(pieces)
        self.tree = BVHTree.FromPolygons(hero.p.tolist(), self.f.tolist())
        # spots all over the outer faces, with the way out
        shirt = BVHTree.FromPolygons(hero.p.tolist(), hero.shirt_f.tolist())
        spots, ways = [], []
        for a, b, c in hero.p[self.f]:
            n = np.cross(b - a, c - a)
            if np.linalg.norm(n) < 1e-8:
                continue
            n = n / np.linalg.norm(n)
            if n @ np.array(shirt.find_nearest(Vector((a + b + c) / 3))[1]) > 0.5:
                for u, v in ((1 / 3, 1 / 3), (0.96, 0.02), (0.02, 0.96), (0.02, 0.02), (0.49, 0.49), (0.49, 0.02), (0.02, 0.49)):
                    spots.append(a * u + b * v + c * (1 - u - v)); ways.append(n)
        self.spots, self.ways = np.array(spots), np.array(ways)

    def hold(self, points, trunk, weights, shapes):
        """The weights and shapes of the cloth's points on the trunk, near a strap turned into the strap's own."""
        h = self.h
        for i in np.nonzero(trunk)[0]:
            q = points[i]
            at, _n, k, far = self.tree.find_nearest(Vector(q), STRAP_NEAR[1])
            if at is None:
                continue
            tri = self.f[k]
            a, b, c = h.p[tri]
            m = np.linalg.lstsq(np.array([b - a, c - a]).T, np.array(at) - a, rcond=None)[0]
            share = np.clip([1 - m.sum(), m[0], m[1]], 0, 1)
            share /= share.sum()
            t = float(ease(far, STRAP_NEAR[1], STRAP_DEEP + STRAP_NEAR[0]))
            weights[i] = weights[i] * (1 - t) + share @ h.w[tri] * t
            for name in shapes:
                shapes[name][i] = shapes[name][i] * (1 - t) + share @ h.shapes[name][tri] * t

    def press(self, p, f):
        """Moves the cloth's points in until it lies deep enough under every spot of the straps."""
        p = p.copy()
        for _ in range(40):
            tree = BVHTree.FromPolygons(p.tolist(), f.tolist())
            move, much = np.zeros_like(p), np.zeros(len(p))
            worst = 0.0
            for s, n in zip(self.spots, self.ways):
                way = Vector(n)
                hit = tree.ray_cast(Vector(s), way, 0.022)  # out through the cloth: it lies over the strap
                over = hit[0] is not None and hit[1].dot(way) > 0.1
                if not over:
                    hit = tree.ray_cast(Vector(s), -way, STRAP_DEEP)
                    if hit[0] is None or hit[1].dot(way) < 0.1:
                        continue
                lack = STRAP_DEEP + (hit[3] if over else -hit[3])
                worst = max(worst, lack)
                tri = f[hit[2]]
                a, b, c = p[tri]
                m = np.linalg.lstsq(np.array([b - a, c - a]).T, np.array(hit[0]) - a, rcond=None)[0]
                share = np.clip([1 - m.sum(), m[0], m[1]], 0, 1)
                for k, w in zip(tri, share):
                    move[k] -= n * lack * w
                    much[k] += w
            if worst < 0.0006:
                break
            p += move / np.maximum(much, 0.35)[:, None]
        print("pressed in under the straps: %.1f mm at most still missing" % (worst * 1000))
        return p


def flood(near, start, allowed):
    seen, edge = set(start), list(start)
    while edge:
        for b in near[edge.pop()]:
            if b not in seen and allowed[b]:
                seen.add(b)
                edge.append(b)
    return seen


def neighbours(n, faces):
    near = [set() for _ in range(n)]
    for f in faces:
        for i in range(len(f)):
            a, b = f[i], f[i - 1]
            near[a].add(b)
            near[b].add(a)
    return near


class Sampler:
    """Weights and shapes of the hero's shirt at the spot nearest to any point; `where`: only the trunk, or one sleeve."""

    def __init__(self, hero):
        self.h = hero
        w = hero.weld
        faces = w[hero.shirt_f]
        p = np.zeros((w.max() + 1, 3))
        p[w] = hero.p
        near = neighbours(len(p), faces)
        used = np.unique(faces)
        low = p[:, 2] < PIT_Z
        self.sleeves = {}
        for tag, s in (("R", 1), ("L", -1)):
            self.sleeves[tag] = flood(near, [i for i in used if p[i, 0] * s > SLEEVE_X and low[i]], low)
        on = {tag: np.isin(np.arange(len(p)), list(q)) for tag, q in self.sleeves.items()}
        fp = p[faces]
        high = fp[..., 2].mean(1) > PIT_Z - 0.03
        self.faces = {"all": np.ones(len(faces), bool), "trunk": ~(on["R"] | on["L"])[faces].any(1)}
        for tag, s in (("R", 1), ("L", -1)):
            self.faces[tag] = on[tag][faces].all(1) | (high & (fp[..., 0].mean(1) * s > 0.12))
        self.trees = {}
        for k, mask in self.faces.items():
            ids = np.nonzero(mask)[0]
            self.trees[k] = (BVHTree.FromPolygons([tuple(q) for q in p], [tuple(int(i) for i in f) for f in faces[ids]]), ids)
        self.p = p

    def __call__(self, points, where="all"):
        tree, ids = self.trees[where]
        h = self.h
        weights = np.zeros((len(points), len(h.bones)))
        shapes = {k: np.zeros((len(points), 3)) for k in h.shapes}
        for i, q in enumerate(points):
            at, _n, k, _d = tree.find_nearest(Vector(q))
            tri = h.shirt_f[ids[k]]
            a, b, c = h.p[tri]
            m = np.array([b - a, c - a]).T
            s, *_ = np.linalg.lstsq(m, np.array(at) - a, rcond=None)
            share = np.clip([1 - s.sum(), s[0], s[1]], 0, 1)
            share /= share.sum()
            weights[i] = share @ h.w[tri]
            for name in shapes:
                shapes[name][i] = share @ h.shapes[name][tri]
        return weights, shapes


# ---------------------------------------------------------------- the cloth


def even_out(values, edges, times, much=0.5, hold=None):
    n = len(values)
    v = np.asarray(values, float).reshape(n, -1).copy()
    count = np.bincount(edges.ravel(), minlength=n)[:, None]
    keep = np.ones(n) if hold is None else 1.0 - hold
    for _ in range(times):
        s = np.zeros_like(v)
        np.add.at(s, edges[:, 0], v[edges[:, 1]])
        np.add.at(s, edges[:, 1], v[edges[:, 0]])
        v += ((s / np.maximum(count, 1) - v) * (much * keep)[:, None])
    return v.reshape(np.shape(values))


def arrays_of(me):
    me.calc_loop_triangles()
    p = np.zeros((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", p.ravel())
    f = np.zeros((len(me.loop_triangles), 3), np.int32)
    me.loop_triangles.foreach_get("vertices", f.ravel())
    return p.astype(float), f


def edges_of(f):
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    return np.unique(e, axis=0)


def normals_of(p, f):
    c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    n = np.zeros_like(p)
    for i in range(3):
        np.add.at(n, f[:, i], c)
    return unit(n)


def mesh_from(name, p, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in p], [], [tuple(int(i) for i in q) for q in f])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cut(p, f, axis_point, normal, faces_in):
    """Cuts the faces `faces_in` (a mask) along a plane and drops what lies on the normal's side."""
    ob = mesh_from("cut", p, f)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    mark = bm.faces.layers.int.new("in")  # (before any face is held on to)
    bm.faces.ensure_lookup_table()
    chosen = [bm.faces[i] for i in np.nonzero(faces_in)[0]]
    for q in chosen:
        q[mark] = 1
    geom = list({v for q in chosen for v in q.verts} | {e for q in chosen for e in q.edges}) + chosen
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=axis_point, plane_no=normal)
    n, o = Vector(normal), Vector(axis_point)
    gone = [q for q in bm.faces if q[mark] and (q.calc_center_median() - o).dot(n) > 0]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 3])
    bm.to_mesh(ob.data)
    bm.free()
    out = arrays_of(ob.data)
    bpy.data.objects.remove(ob)
    return out


FOLDS = [  # on the trunk's right side (mirrored): from, to, width, how strong. Few and broad.
    ((0.152, 0.070, 1.120), (0.050, 0.112, 1.020), 0.017, 0.9), ((0.152, -0.070, 1.120), (0.060, -0.110, 1.030), 0.018, 0.7),
    ((0.168, 0.030, 1.040), (0.115, 0.105, 0.930), 0.015, 0.6),
    ((0.165, 0.050, 0.806), (0.120, 0.115, 0.900), 0.013, 0.8), ((0.045, 0.145, 0.800), (0.062, 0.135, 0.850), 0.010, 0.4),
    ((0.170, -0.040, 0.806), (0.140, -0.095, 0.905), 0.015, 0.8), ((0.080, -0.140, 0.800), (0.050, -0.128, 0.890), 0.013, 0.7),
]
SLEEVE_FOLDS = [  # round the arm: way round (degrees, 0 outwards, 90 the front, 180 the body's side), height, how far each way, slant (metres a degree), width, strength
    (104, 1.012, 74, 0.00034, 0.0095, 1.0), (96, 0.990, 62, -0.00010, 0.0085, 0.9), (100, 0.968, 70, -0.00046, 0.0095, 0.8),
    (-78, 1.034, 60, 0.00030, 0.0110, 0.5),
    (70, 0.868, 62, 0.00020, 0.0085, 0.8), (-50, 0.876, 66, -0.00026, 0.0095, 0.8), (175, 0.864, 55, 0.00022, 0.0085, 0.6), (30, 0.900, 48, -0.00030, 0.0080, 0.45),
    (62, 1.118, 52, 0.00085, 0.0110, 0.6), (-66, 1.112, 52, -0.00085, 0.0110, 0.6),
]


def stroke(k, below):
    """A fold's cut: dark in the valley (+), light on the roll below it (-)."""
    return np.exp(-(k * 1.5) ** 2) - 0.60 * np.exp(-((k - 1.25) * 1.7) ** 2) * (0.5 + 0.5 * below)


def folds(p, sleeve):
    """How deep in a fold's valley (+, to 1) or on the roll beside it (-) a point is. sleeve: 1 where it is on one."""
    q = np.array(p, float)
    q[..., 0] = np.abs(q[..., 0])
    trunk, arm = np.zeros(q.shape[:-1]), np.zeros(q.shape[:-1])
    for a, b, wide, much in FOLDS:
        a, b = np.array(a), np.array(b)
        way = b - a
        t = np.clip(((q - a) @ way) / (way @ way), 0, 1)
        d = (q - (a + t[..., None] * way)) * (1.0, 0.4, 1.0)
        far = np.linalg.norm(d, axis=-1)
        taper = np.sin(math.pi * np.clip(0.10 + 0.90 * t, 0, 1)) ** 0.6
        trunk += much * taper * stroke(far / (wide * (0.55 + 0.45 * taper)), np.clip(-d[..., 2] / np.maximum(far, 1e-6), -1, 1))
    turn = np.degrees(np.arctan2(q[..., 1] + 0.006, q[..., 0] - 0.208))
    for mid, z, long, slant, wide, much in SLEEVE_FOLDS:
        a = np.mod(turn - mid + 180, 360) - 180
        d = q[..., 2] - (z + slant * a + 0.000004 * a * a * np.sign(slant))
        taper = np.cos(np.clip(a / long, -1, 1) * math.pi / 2) ** 0.7
        arm += much * taper * stroke(np.abs(d) / (wide * (0.45 + 0.55 * taper)), np.sign(-d))
    return trunk * (1 - sleeve) + arm * sleeve


def split(hero, held):
    """The numbers that go along with the points, as weights and shapes."""
    b = len(hero.bones)
    return held[:, :b].copy(), {k: held[:, b + 3 * i:b + 3 * i + 3].copy() for i, k in enumerate(hero.shapes)}


def carried(p, f, values, points):
    """The values (one row for each point p) at the spots of the surface nearest to `points`."""
    tree = BVHTree.FromPolygons(p.tolist(), f.tolist())
    out = np.zeros((len(points), values.shape[1]))
    for i, q in enumerate(points):
        at, _n, k, _d = tree.find_nearest(Vector(q))
        a, b, c = p[f[k]]
        m = np.linalg.lstsq(np.array([b - a, c - a]).T, np.array(at) - a, rcond=None)[0]
        share = np.clip([1 - m.sum(), m[0], m[1]], 0, 1)
        out[i] = share @ values[f[k]] / share.sum()
    return out


def arms_up(hero, p, weights, shapes, turn, lift):
    """Where the points lie when both arms are out and up by `turn` degrees, and each point's turn (a matrix)."""
    turn = math.radians(turn)
    p = p + sum(shapes[k] * lift for k in ("lift_L", "lift_R") if k in shapes)
    up, m = p.copy(), np.tile(np.eye(3), (len(p), 1, 1))
    arm = lambda b, tag: b.endswith("." + tag) and b.startswith(("upper_arm", "forearm", "hand"))
    for tag, s in (("R", 1), ("L", -1)):
        c, q = math.cos(turn), -math.sin(turn) * s
        spin = np.array([[c, 0, q], [0, 1, 0], [-q, 0, c]])
        on = weights[:, [i for i, b in enumerate(hero.bones) if arm(b, tag)]].sum(1)
        joint = np.array(hero.rig.data.bones["upper_arm." + tag].head_local)
        up += ((p - joint) @ spin.T + joint - p) * on[:, None]
        m += (spin - np.eye(3)) * on[:, None, None]
    return up, m


class Cloth:
    """The jacket's own cloth: the shirt made fuller and cut open. p, f, n (shading), and label (which piece of the pattern)."""

    def __init__(self, hero, sampler):
        self.h, self.s = hero, sampler
        w = hero.weld
        p, f = sampler.p, w[hero.shirt_f]
        # without the ends that turn in at the neck and the cuffs
        used = np.unique(f)
        inner = (np.hypot(p[:, 0], p[:, 1]) < 0.067) & (p[:, 2] > 1.20)
        f = f[~inner[f].any(1)]
        ids = np.unique(f)
        back = np.zeros(len(p), int)
        back[ids] = np.arange(len(ids))
        ob = mesh_from("shirt", p[ids], back[f])
        # bone weights and shapes go along as numbers on the points, so each new point has its own shirt's
        first = np.zeros(len(p), int)
        first[w] = np.arange(len(w))
        held = np.hstack([hero.w[first[ids]], *[hero.shapes[k][first[ids]] for k in hero.shapes]])
        held = np.pad(held, ((0, 0), (0, -held.shape[1] % 3)))
        for i in range(0, held.shape[1], 3):
            layer = ob.data.attributes.new("held%d" % i, "FLOAT_VECTOR", "POINT")
            layer.data.foreach_set("vector", held[:, i:i + 3].astype(np.float32).ravel())
        sub = ob.modifiers.new("s", "SUBSURF")
        sub.levels = 2
        dep = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dep))
        bpy.data.objects.remove(ob)
        p, f = arrays_of(me)
        self.held = np.zeros((len(p), held.shape[1]), np.float32)
        for i in range(0, held.shape[1], 3):
            row = np.zeros((len(p), 3), np.float32)
            me.attributes["held%d" % i].data.foreach_get("vector", row.ravel())
            self.held[:, i:i + 3] = row
        e = edges_of(f)
        self.held = even_out(self.held, e, 6)
        on = self.sleeve_of(p, e)
        rim = np.zeros(len(p))
        ec = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        uni, cnt = np.unique(ec, axis=0, return_counts=True)
        rim[np.unique(uni[cnt == 1])] = 1.0
        p = even_out(p, e, 14, 0.5, np.maximum(rim, 0.8 * armpit(p)))
        n = unit(even_out(normals_of(p, f), e, 10))
        # how full
        z = p[:, 2]
        d = np.where(on != 0, FULL_SLEEVE, FULL)
        d = d + 0.0075 * bump(z, 0.822, 0.055) * (on == 0) + 0.0080 * bump(z, 0.868, 0.040) * (on != 0)
        # little where sleeve and side face each other
        s = np.sign(p[:, 0])
        facing = np.where(on != 0, -n[:, 0] * s, n[:, 0] * s)
        d = d * (1 - 0.70 * ease(facing, 0.45, 0.85) * ease(z, 1.10, 1.04) * ease(z, 0.80, 0.86))
        d = mix(d, 0.0015, armpit(p))
        # the ends go in under band and cuffs
        d = mix(d, 0.0020, np.where(on != 0, ease(z, 0.842, 0.826), ease(z, 0.800, 0.780)))
        d -= 0.0022 * np.clip(folds(p + n * d[:, None], np.abs(on)), -1, 1)
        d = even_out(d, e, 4)
        cap = self.under(p, n, on == 0)
        k = 0.0022
        d = -k * np.log(np.exp(-d / k) + np.exp(-cap / k))
        d = even_out(d, e, 2)
        p = p + n * np.maximum(d, np.where(cap < 0.0012, -0.012, 0.0012))[:, None]
        p = even_out(p, e, 1, 0.5, rim)
        self.on = on
        self.whole = (p, f)
        # cut: hem, cuffs, the open front
        fs = (on[f] != 0)
        sleeve = fs.all(1)
        zc = p[f][..., 2].mean(1)
        p, f = cut(p, f, (0, 0, HEM_CUT), (0, 0, -1), ~sleeve & (zc < 0.86))
        lay = self.sleeve_of(p, edges_of(f))
        p, f = cut(p, f, (0, 0, CUFF_CUT), (0, 0, -1), (lay[f] != 0).all(1) & (p[f][..., 2].mean(1) < 0.90))
        slope = (NECK_Z - OPEN_Z)
        for side in (1, -1):
            # two cuts make the V: right half and left half of the front
            m = p[f]
            half = (m[..., 0].mean(1) * side >= 0) & (m[..., 1].mean(1) > 0) & (m[..., 2].mean(1) > OPEN_Z - 0.03) & (np.abs(m[..., 0]).max(1) < 0.09)
            if side == 1:  # the middle line first, so each half has its own faces
                p, f = self.halve(p, f)
                m = p[f]
                half = (m[..., 0].mean(1) * side >= 0) & (m[..., 1].mean(1) > 0) & (m[..., 2].mean(1) > OPEN_Z - 0.03) & (np.abs(m[..., 0]).max(1) < 0.09)
            no = Vector((-slope * side, 0.0, OPEN_X)).normalized()
            p, f = cut(p, f, (0, 0, OPEN_Z), no, half)
        self.fine(p, f)

    def hold(self, hero):
        """Weights and shapes of the lighter mesh."""
        return split(hero, self.light_held)

    @staticmethod
    def halve(p, f):
        ob = mesh_from("half", p, f)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(1, 0, 0))
        bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 3])
        bm.to_mesh(ob.data)
        bm.free()
        out = arrays_of(ob.data)
        bpy.data.objects.remove(ob)
        return out

    @staticmethod
    def sleeve_of(p, e):
        """1 on his right sleeve, -1 on the left, 0 the trunk (above the armpits by distance)."""
        near = [[] for _ in p]
        for a, b in e:
            near[a].append(b)
            near[b].append(a)
        low = p[:, 2] < PIT_Z
        on = np.zeros(len(p), int)
        for s in (1, -1):
            on[list(flood(near, [i for i in range(len(p)) if p[i, 0] * s > SLEEVE_X + 0.006 and low[i]], low))] = s
            on[~low & (p[:, 0] * s > seam_x(p[:, 2]))] = s
        return on

    def under(self, p, n, trunk):
        """How far out the cloth may go under straps and pack (metres), rising softly beside them."""
        h = self.h
        tree = BVHTree.FromPolygons([tuple(q) for q in h.p], [tuple(int(i) for i in f) for f in h.over_f])
        cap = np.full(len(p), 9.0)
        low = np.full(len(p), 0.001)
        for i in range(len(p)):
            if p[i, 2] > 0.90:
                hit = tree.ray_cast(Vector(p[i]) - Vector(n[i]) * 0.004, Vector(n[i]), 0.026)
                if hit[0] is not None:
                    cap[i] = hit[3] - 0.004 - 0.0014
                if not trunk[i]:
                    continue
                way, back = Vector(n[i]), 0.014
                start = Vector(p[i]) - way * back
                hit = h.straps.tree.ray_cast(start, way, back + 0.026)
                if hit[0] is not None:
                    inner = hit[3] - back
                    hit = h.straps.tree.ray_cast(start + way * 0.045, -way, 0.045)
                    outer = 0.045 - hit[3] - back if hit[0] is not None else inner
                    cap[i], low[i] = min(inner - STRAP_GAP, outer - STRAP_DEEP), -0.012
        held = np.nonzero(cap < 0.03)[0]
        out = np.full(len(p), 9.0)
        for a in range(0, len(p), 2000):
            far = np.linalg.norm(p[a:a + 2000, None] - p[None, held], axis=-1)
            out[a:a + 2000] = np.min(np.maximum(cap, low)[held][None] + 0.60 * np.maximum(far - 0.003, 0), axis=1)
        return out

    def fine(self, p, f):
        e = edges_of(f)
        n = unit(even_out(normals_of(p, f), e, 7))
        self.fine_p, self.fine_f, self.fine_n = p, f, n
        # the lighter mesh the game gets: thinned out with the arms out, so sleeve and side lie well apart
        whole_p, whole_f = self.whole
        on, held = self.sleeve_of(p, e), np.zeros((len(p), self.held.shape[1]))
        for k in (0, 1, -1):  # (where a sleeve hangs against the side, each takes from its own)
            own = ((self.on[whole_f] == k) | (whole_p[whole_f][..., 2] > PIT_Z - 0.010)).all(1)
            held[on == k] = carried(whole_p, whole_f[own], self.held, p[on == k])
        apart = arms_up(self.h, p, *split(self.h, held), 80, 0.2)[0]
        ob = mesh_from("fine", apart, f)
        m = ob.modifiers.new("d", "DECIMATE")
        m.ratio = TRIS / len(f)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        light, self.f = arrays_of(me)
        all_ = carried(apart, f, np.hstack([p, n, held]), light)
        self.p, self.n, self.light_held = all_[:, :3], unit(all_[:, 3:6]), all_[:, 6:]
        self.lay = self.sleeve_of(self.p, edges_of(self.f))
        self.p = self.h.straps.press(self.p, self.f[(self.lay[self.f] == 0).any(1)])
        self.front = Front(self.whole_front())

    def smooth_armpits(self, hero, weights, shapes):
        """Evens the cloth in the armpits as it lies when the arms are up (hanging, they hide it), and has the light fall on it as it does then."""
        soft = armpit(self.p)
        up, m = arms_up(hero, self.p, weights, shapes, 105, 0.5)
        e = edges_of(self.f)
        even = even_out(up, e, 16, 0.5, 1 - soft)
        u, _, vt = np.linalg.svd(m)
        back = np.swapaxes(u @ vt, 1, 2)  # (turned back, never stretched)
        move = (back @ (even - up)[..., None])[..., 0]
        long = np.linalg.norm(move, axis=1, keepdims=True)
        self.p = self.p + move * np.minimum(1, 0.007 / np.maximum(long, 1e-9))
        n = unit(even_out(normals_of(even, self.f), e, 6))
        n = unit((back @ n[..., None])[..., 0])
        self.n = unit(mix(self.n, n, armpit(self.p, 1.45) * ease(self.p[:, 1], -0.085, -0.055)))  # (not where it shows from behind)

    def whole_front(self):
        p, f = self.whole
        keep = (self.on[f] == 0).all(1) & (p[f][..., 1].mean(1) > 0)
        return p, f[keep]


def armpit(p, wide=1.0):
    """1 in the armpits, 0 a hand's breadth away: there the cloth creases most when an arm goes up."""
    far = np.linalg.norm((p - np.sign(p[:, :1]) * (0.148, 0, 0) - (0, -0.014, 1.080)) / (0.052, 0.088, 0.075), axis=1) / wide
    return ease(far, 1.0, 0.45)


def seam_x(z):
    """How far from the middle the armhole's seam runs."""
    return 0.171 - np.maximum(np.asarray(z) - 1.13, 0.0) * 0.36


class Front:
    """The jacket's front as a smooth height y over (x, z)."""

    def __init__(self, mesh):
        p, f = mesh
        tree = BVHTree.FromPolygons([tuple(q) for q in p], [tuple(int(i) for i in q) for q in f])
        self.x, self.z = np.linspace(-0.165, 0.165, 111), np.linspace(0.70, 1.25, 184)
        y = np.full((len(self.z), len(self.x)), np.nan)
        for j, z in enumerate(self.z):
            for i, x in enumerate(self.x):
                hit = tree.ray_cast(Vector((x, 0.5, z)), Vector((0, -1, 0)), 0.6)
                if hit[0] is not None:
                    y[j, i] = hit[0].y
        for _ in range(80):  # fill the edges
            gap = np.isnan(y)
            if not gap.any():
                break
            q = np.pad(y, 1, constant_values=np.nan)
            near = np.stack([q[1:-1, :-2], q[1:-1, 2:], q[:-2, 1:-1], q[2:, 1:-1]])
            with np.errstate(all="ignore"):
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    y[gap] = np.nanmean(near, axis=0)[gap]
        for _ in range(3):
            q = np.pad(y, 1, mode="edge")
            y = (4 * y + q[1:-1, :-2] + q[1:-1, 2:] + q[:-2, 1:-1] + q[2:, 1:-1]) / 8
        self.y = y

    def __call__(self, x, z, out=0.0):
        """Points on the front, `out` metres before it."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        y = self.look(x, z)
        p = np.stack([x, y, z], -1)
        e = 0.004
        n = unit(np.stack([-(self.look(x + e, z) - self.look(x - e, z)) / (2 * e), np.ones_like(y), -(self.look(x, z + e) - self.look(x, z - e)) / (2 * e)], -1))
        return p + n * np.asarray(out)[..., None] if np.ndim(out) else p + n * out

    def look(self, x, z):
        i = np.clip((x - self.x[0]) / (self.x[1] - self.x[0]), 0, len(self.x) - 1.001)
        j = np.clip((z - self.z[0]) / (self.z[1] - self.z[0]), 0, len(self.z) - 1.001)
        a, b = i.astype(int), j.astype(int)
        s, t = i - a, j - b
        y = self.y
        return (y[b, a] * (1 - s) + y[b, a + 1] * s) * (1 - t) + (y[b + 1, a] * (1 - s) + y[b + 1, a + 1] * s) * t


# ---------------------------------------------------------------- the cloth's place in the picture


BODY_RECT = (0.0, 0.0, 0.70, 0.715)


def lay_flat(cloth, spread):
    """The pattern: front, back, and for each sleeve an outer and an inner piece, unwrapped, upright, side by side. Laid flat as the
    cloth is with the arms held out (`spread`): hanging, the armpits are pressed together and would get too little of the picture."""
    p, f, on = cloth.p, cloth.f, cloth.lay
    mid = p[f].mean(1)
    label = np.where(mid[:, 1] > 0, 0, 1)
    side = np.zeros(len(f), int)
    for s in (1, -1):
        side[(on[f] == s).sum(1) >= 2] = s
    inner = np.zeros(len(f), bool)
    for s in (1, -1):
        axis_y = -0.006
        x = (mid[:, 0] * s - 0.206)
        inner |= (side == s) & (np.abs(np.arctan2(mid[:, 1] - axis_y, x)) > 2.05) & (mid[:, 2] < 1.07)
    label = np.where(side == 1, 2, np.where(side == -1, 3, label))
    label = np.where(inner, label + 2, label)
    ob = mesh_from("flat", spread, f)
    me = ob.data
    me.uv_layers.new(name="UVMap")
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    for e in bm.edges:
        e.seam = len(e.link_faces) != 2 or bool(label[e.link_faces[0].index] != label[e.link_faces[1].index])
    bm.to_mesh(me)
    bm.free()
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros((len(me.loops), 2), np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv.ravel())
    corners = np.array([[l for l in q.loop_indices] for q in me.polygons])
    order = np.array([q.vertices[:] for q in me.polygons])
    uv = uv[corners].astype(float)
    bpy.data.objects.remove(ob)
    # islands (a label may fall into several)
    up = np.arange(len(f))

    def root(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    seen = {}
    for t, q in enumerate(order):
        for i in range(3):
            k = (min(q[i], q[i - 1]), max(q[i], q[i - 1]), label[t])
            if k in seen:
                up[root(t)] = root(seen[k])
            seen[k] = t
    isle = np.array([root(t) for t in range(len(f))])
    boxes = []
    for k in np.unique(isle):
        t = isle == k
        q, a = p[order[t]], uv[t]
        d1, d2 = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
        flat = 0.5 * np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
        w = spread[order[t]]
        real = 0.5 * np.linalg.norm(np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0]), axis=1)
        a = a * math.sqrt(real.sum() / max(flat.sum(), 1e-12))
        x, z = a.reshape(-1, 2), q[..., 2].ravel()
        m = np.linalg.lstsq(np.column_stack([x, np.ones(len(x))]), z, rcond=None)[0][:2]
        ang = math.atan2(m[0], m[1])
        c, s = math.cos(ang), math.sin(ang)
        a = a @ np.array([[c, s], [-s, c]])
        a -= a.reshape(-1, 2).min(0)
        uv[t] = a
        boxes.append([label[t][0], k, *a.reshape(-1, 2).max(0)])
    # two rows: the front with the sleeves' outer pieces, the back with the inner ones; crumbs at the rows' ends
    gap = 0.010
    rows = [[], []]
    for box in sorted(boxes, key=lambda q: (q[3] < 0.1, q[0])):
        rows[0 if box[0] in (0, 2, 3) else 1].append(box)
    wide = max(sum(q[2] + gap for q in row) + gap for row in rows)
    high = sum(max(q[3] for q in row) + gap for row in rows) + gap
    x0, y0, x1, y1 = BODY_RECT
    scale = min((x1 - x0) / wide, (y1 - y0) / high)
    level = gap
    for row in rows:
        at = gap
        for _l, k, w_, _h in row:
            uv[isle == k] = (uv[isle == k] + (at, level)) * scale + (x0, y0)
            at += w_ + gap
        level += max(q[3] for q in row) + gap
    print("cloth: %d triangles, %d pieces, %.0f texels a metre" % (len(f), len(boxes), scale * kit.SIZE))
    cloth.f, cloth.uv, cloth.metre = order, uv, scale * kit.SIZE


class Texels:
    """For every texel of the cloth where it is (p), which way it faces (n) and on which sleeve."""

    def __init__(self, cloth):
        size = kit.SIZE
        h = int(math.ceil(BODY_RECT[3] * size))
        self.p, self.n = np.zeros((h, size, 3)), np.zeros((h, size, 3))
        self.on = np.zeros((h, size))
        self.out = np.zeros((h, size, 3))  # (where it is with the arms held out)
        self.isle = np.full((h, size), -1)
        for t in range(len(cloth.f)):
            a = cloth.uv[t] * size - 0.5
            lo, hi = np.floor(a.min(0)).astype(int), np.ceil(a.max(0)).astype(int) + 1
            lo = np.maximum(lo, 0)
            hi = np.minimum(hi, (size, h))
            x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
            d = (a[1, 1] - a[2, 1]) * (a[0, 0] - a[2, 0]) + (a[2, 0] - a[1, 0]) * (a[0, 1] - a[2, 1])
            if abs(d) < 1e-9:
                continue
            u = ((a[1, 1] - a[2, 1]) * (x - a[2, 0]) + (a[2, 0] - a[1, 0]) * (y - a[2, 1])) / d
            v = ((a[2, 1] - a[0, 1]) * (x - a[2, 0]) + (a[0, 0] - a[2, 0]) * (y - a[2, 1])) / d
            w = 1 - u - v
            ok = (u >= -0.02) & (v >= -0.02) & (w >= -0.02)
            b = np.stack([u, v, w], -1)[ok]
            ids = cloth.f[t]
            yy, xx = y[ok], x[ok]
            self.p[yy, xx] = b @ cloth.p[ids]
            self.n[yy, xx] = b @ cloth.n[ids]
            self.on[yy, xx] = b @ cloth.lay[ids]
            self.out[yy, xx] = b @ cloth.out[ids]
            self.isle[yy, xx] = 1
        self.n = unit(self.n)
        self.real = self.isle >= 0
        # run over the edges
        known = self.real.copy()
        for _ in range(9):
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                k2 = np.roll(known, (dy, dx), (0, 1))
                new = k2 & ~known
                for q in (self.p, self.n, self.on, self.out):
                    q[new] = np.roll(q, (dy, dx), (0, 1))[new]
                known |= new
        self.known = known


def paint_cloth(cloth, shade):
    t = Texels(cloth)
    p, n = t.p, t.n
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    k = noise(p, 0.10, 3) * 0.6 + noise(p, 0.035, 4) * 0.28 + noise(p, 0.009, 5) * 0.12
    # The armhole: a slanting ring, clean only with the arms held out (hanging, the cloth folds along it).
    arm_off = np.abs(t.out[..., 0]) - ARMHOLE[0] - (ARMHOLE[1] - t.out[..., 2]) * ARMHOLE[2]
    arms = ease(arm_off, -0.0007, 0.0007)[..., None]
    c = (LOOK["body"] * (1 - arms) + LOOK.get("sleeve", LOOK["body"]) * arms) * (1 + 0.055 * np.stack([k, 0.9 * k, 0.7 * k], -1))
    # softly darker low down and behind
    low = ease(z, 1.18, 0.80) * 0.5 + ease(y, 0.02, -0.12) * 0.3
    c = c * (1 - 0.13 * low)[..., None]
    # folds: warm dark in the valley, light on the roll
    g = folds(p, np.clip(np.abs(t.on), 0, 1))
    # gathered cloth over the band and the cuffs
    turn = np.arctan2(y, x)
    trunk = np.abs(t.on) < 0.5
    pleat = np.sin(turn * 21 + 1.6 * np.sin(turn * 5 + 1)) * ease(z, 0.832, 0.792) * trunk
    arm = np.arctan2(y + 0.002, ax - 0.206)
    pleat = pleat + np.sin(arm * 9 + np.sin(arm * 3)) * ease(z, 0.892, 0.850) * ~trunk
    g = g + 0.42 * np.clip(pleat, -1, 1)
    c = mix(c, LOOK["deep"] * (1 - arms) + LOOK.get("sleeve_deep", LOOK["deep"]) * arms, np.clip(g, 0, 1) * 0.72)
    c = c * (1 + 0.16 * np.clip(-g, 0, 1))[..., None]
    # seams: round the armholes, down the sides, with a row of stitches beside
    high = z > PIT_Z + 0.004
    side_off = np.where(trunk & ~high, y - 0.0, 9.0)
    dip = np.maximum(groove(arm_off, 0.0042), groove(side_off, 0.0040))
    along_arm = np.arctan2(t.out[..., 1], t.out[..., 2] - ARMHOLE[1]) * 0.060
    thread = dashes(arm_off + 0.0065, along_arm, 0.0010, 0.0062, 0.0040)
    c = c * (1 - 0.34 * dip)[..., None]
    c = mix(c, LOOK["teeth"], thread * 0.75)
    h = -0.0012 * dip + 0.0003 * thread - 0.0009 * np.clip(g, -1, 1)
    sh = shade[: p.shape[0]]
    # what only the hanging arm shades stays light: the arm moves away
    s_ = np.sign(x)
    side = ease(np.where(trunk, n[..., 0] * s_, -n[..., 0] * s_), 0.20, 0.55) * ease(z, 1.075, 1.03)
    side = np.maximum(side, armpit(p.reshape(-1, 3)).reshape(side.shape))
    sh = mix(sh, np.maximum(sh, 0.88), side)
    dark = ease(1 - sh, 0.05, 0.95) * 0.80
    c = c * mix(np.ones(3), kit.SHADE, dark)
    c = c * (1 + 0.10 * np.clip(n[..., 2], -0.6, 1.0))[..., None]
    # relief
    gx = np.gradient(h, axis=1) * cloth.metre
    gy = np.gradient(h, axis=0) * cloth.metre
    nm = unit(np.stack([-gx, -gy, np.ones_like(gx)], -1))
    nm[~t.known] = (0, 0, 1)
    c[~t.known] = LOOK["body"]
    return c, nm


# ---------------------------------------------------------------- the parts laid on


def ring_table(p, centre, turns=72):
    """How far points are from a centre, for each way round (a smooth closed table)."""
    a = np.arctan2(p[:, 1] - centre[1], p[:, 0] - centre[0]) % TAU
    r = np.hypot(p[:, 0] - centre[0], p[:, 1] - centre[1])
    t = np.arange(turns) * TAU / turns
    out = np.array([np.average(r, weights=np.exp(-(((a - q + math.pi) % TAU - math.pi) / 0.10) ** 2) + 1e-9) for q in t])
    return out


def from_table(table, a):
    k = (np.asarray(a) % TAU) / TAU * len(table)
    i = k.astype(int) % len(table)
    s = k - np.floor(k)
    return table[i] * (1 - s) + table[(i + 1) % len(table)] * s


def rib_paint(ribs, colour, lines=()):
    def paint(c):
        w = np.cos(c.u * TAU * ribs)
        out = c.v
        base = c.brushed(colour, 0.05)
        base = base * (0.86 + 0.20 * (w * 0.5 + 0.5))[..., None]
        for at, wide, code in lines:
            base = mix(base, c.fill(code) * (0.90 + 0.12 * (w * 0.5 + 0.5))[..., None], ease(np.abs(out - at), wide, wide * 0.75))
        return base, 0.0011 * np.sqrt(np.clip(w * 0.5 + 0.5, 0, 1))
    return paint


def band_part(cloth):
    """The ribbed band round the hem: from inside its foot, down, round and up under the cloth that bags over it."""
    p = cloth.fine_p
    trunk = np.abs(p[:, 0]) < 0.19
    ring = p[(p[:, 2] < HEM_CUT + 0.010) & trunk]
    # sleeves are cut higher, so all this is the trunk
    table = ring_table(ring, (0, 0))
    lo, hi = BAND
    prof = np.array([(-0.020, lo + 0.030), (-0.014, lo + 0.006), (-0.007, lo), (0.0005, lo + 0.005), (0.0032, lo + 0.018), (0.0040, (lo + hi) / 2), (0.0030, hi - 0.014), (-0.003, hi), (-0.010, hi + 0.004)])

    def fn(u, v):
        a = math.pi / 2 - (np.asarray(u, float) - 0.5) * TAU * -1
        rz = spline(prof, v)
        r = from_table(table, a) + 0.0035 + rz[..., 0]
        return np.stack([r * np.cos(a), r * np.sin(a), rz[..., 1] - 0.004 * np.sin(a)], -1)
    return Part("band", fn, 52, 0, (0, 0.915, 1, 0.995), rib_paint(76, LOOK["rib"], [(0.60, 0.045, LOOK["cord"])]), grid_v=[0, 0.16, 0.26, 0.36, 0.47, 0.62, 0.78, 0.92, 1], ao=0.7, even=0.3)


def cuff_part(cloth, s):
    p = cloth.s.p
    ids = list(cloth.s.sleeves["R" if s > 0 else "L"])
    q = p[ids]
    q = q[(q[:, 2] > 0.793) & (q[:, 2] < 0.822)]
    q = q[np.hypot(q[:, 0] - np.median(q[:, 0]), q[:, 1] - np.median(q[:, 1])) > 0.024]
    centre = ((q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2)
    table = ring_table(q, centre)
    table = 0.4 * table + 0.6 * table.mean()
    lo, hi = CUFF
    prof = np.array([(-0.011, lo + 0.020), (-0.007, lo + 0.004), (-0.001, lo - 0.001), (0.0045, lo + 0.004), (0.0066, lo + 0.015), (0.0072, (lo + hi) / 2), (0.0066, hi - 0.012), (0.002, hi), (-0.004, hi + 0.004)])

    def fn(u, v):
        a = math.pi / 2 + (np.asarray(u, float) - 0.5) * TAU
        rz = spline(prof, v)
        r = from_table(table, a) + rz[..., 0]
        return np.stack([centre[0] + r * np.cos(a), centre[1] + r * np.sin(a), rz[..., 1]], -1)
    rect = (0.71, 0.0, 0.99, 0.065) if s > 0 else (0.71, 0.070, 0.99, 0.135)
    return Part("cuff_" + ("R" if s > 0 else "L"), fn, 22, 0, rect, rib_paint(22, LOOK["rib"], [(0.60, 0.045, LOOK["cord"])]), grid_v=[0, 0.2, 0.3, 0.4, 0.5, 0.65, 0.8, 0.92, 1], ao=0.7, even=0.3)


TOOTH = 0.0062


def zip_paint(long, half, side=0):
    """A cloth tape with chunky teeth down its middle (side 0: closed), or along its inner edge."""
    def paint(c):
        across = (c.u - 0.5) * 2 * half   # metres to the viewer's right
        far = c.v * long
        tape = c.brushed(LOOK["rib"], 0.05)
        if side == 0:
            step = np.floor(far / TOOTH)
            q = np.mod(far, TOOTH) / TOOTH - 0.5
            lean = np.where(np.mod(step, 2) == 0, 1, -1)
            ok = ease(np.abs(across - lean * 0.0008), 0.0044, 0.0036) * ease(np.abs(q), 0.43, 0.32)
            off = np.abs(np.abs(across) - half * 0.76)
        else:
            q = np.mod(far, TOOTH * 1.6) / (TOOTH * 1.6) - 0.5
            at = across * side
            ok = ease(np.abs(at + half * 0.10), 0.0036, 0.0028) * ease(np.abs(q), 0.34, 0.25)
            off = np.abs(at - half * 0.74)
        gold = c.fill(LOOK["teeth"]) * (0.92 + 0.14 * ease(q, -0.4, 0.3))[..., None]
        base = mix(tape * (1 - 0.35 * ease(np.abs(across), 0.0060, 0.0040) * (side == 0))[..., None], gold, ok)
        base = mix(base, c.fill(LOOK["teeth"]), 0.55 * dashes(off, far, 0.0007, 0.005, 0.0035))
        return base, 0.0013 * ok
    return paint


def strip(line, half, out, tuck):
    """A flat band along a line on the cloth: line(v) -> (x, z), half wide, standing `out` before the cloth, its edges tucked in."""
    def fn(front):
        def go(u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            e = 1e-3
            x, z = line(v)
            xa, za = line(np.clip(v - e, 0, 1)); xb, zb = line(np.clip(v + e, 0, 1))
            wx, wz = xb - xa, zb - za
            long = np.maximum(np.hypot(wx, wz), 1e-9)
            # to the viewer's right is -x
            sx, sz = -wz / long, wx / long
            s = (u - 0.5) * 2
            hump = out * np.sqrt(np.clip(1 - np.abs(s) ** 5, 0, 1)) - tuck * np.abs(s) ** 8
            return front(x + sx * s * half, z + sz * s * half, hump)
        return go
    return fn


def zip_parts(cloth):
    front = cloth.front
    lo, hi = BAND[0] + 0.004, OPEN_Z + 0.004
    # Over the band the zip runs on: the front's table there follows the band.
    ys = front.y
    for j, z in enumerate(front.z):
        if z < BAND[1] + 0.012:
            t = float(ease(z, BAND[1] + 0.012, BAND[1] - 0.004))
            ref = np.array([band_y(cloth, x) for x in front.x])
            ys[j] = ys[j] * (1 - t) + ref * t
    parts = []
    half = 0.0092
    line = lambda v: (np.zeros_like(v), lo + (hi - lo) * v)
    parts.append(Part("zip", strip(line, half, 0.0034, 0.002)(front), 6, 0, (0.955, 0.145, 0.995, 0.430), zip_paint(hi - lo, half), grid_v=np.linspace(0, 1, 19), ao=0.5, even=0.0))
    for s in (1, -1):
        long = math.hypot(NECK_Z - OPEN_Z, OPEN_X)
        def edge(v, s=s):
            v = np.asarray(v, float)
            return s * OPEN_X * (0.02 + 1.0 * v), OPEN_Z - 0.004 + (NECK_Z + 0.004 - OPEN_Z) * v
        rect = (0.955, 0.435, 0.995, 0.575) if s > 0 else (0.955, 0.580, 0.995, 0.720)
        # his right edge is on the viewer's left: its teeth look to the viewer's right
        parts.append(Part("edge_%d" % s, strip(edge, 0.0085, 0.0046, 0.004)(front), 6, 0, rect, zip_paint(long, 0.0085, -s), grid_v=np.linspace(0, 1, 11), ao=0.4, even=0.0))
    return parts


def band_y(cloth, x):
    """The band's front at x."""
    fn = cloth.band.fn
    if not hasattr(cloth, "band_line"):
        u = np.linspace(0.2, 0.8, 200)
        q = fn(u, np.full(200, 0.55))
        k = np.argsort(q[:, 0])
        cloth.band_line = (q[k, 0], q[k, 1])
    return np.interp(x, *cloth.band_line)


# The hood lying down: it stands up round the neck, sags behind it and lies plump on the blanket roll.
# For places from the front at his right (0) to the middle behind (0.5; the other half is mirrored) a cross-cut, a closed line through:
# neck, lining low, lining up, RIM, top, corner, hang, TIP, then back underneath: behind the roll, its corner, over it, before it.
# The first three are given by how far they are out from the neck's middle and how high, and the way out (degrees from straight ahead).
HOOD_RIM, HOOD_TIP = 3, 7
HOOD_ROUND = {
    0.0: (27, [(0.080, 1.222), (0.087, 1.228), (0.092, 1.236), (0.099, 1.240), (0.104, 1.236), (0.107, 1.230), (0.107, 1.223), (0.105, 1.217), (0.101, 1.212), (0.096, 1.210), (0.090, 1.212), (0.084, 1.216)]),
    0.10: (53, [(0.078, 1.240), (0.085, 1.255), (0.094, 1.268), (0.106, 1.273), (0.114, 1.269), (0.119, 1.261), (0.121, 1.251), (0.119, 1.241), (0.113, 1.233), (0.104, 1.230), (0.094, 1.231), (0.085, 1.234)]),
    0.20: (88, [(0.078, 1.256), (0.088, 1.273), (0.101, 1.281), (0.117, 1.284), (0.130, 1.278), (0.138, 1.267), (0.141, 1.255), (0.138, 1.245), (0.130, 1.238), (0.119, 1.234), (0.106, 1.234), (0.091, 1.239)]),
}
HOOD_BEHIND = {
    0.27: [(0.071, -0.034, 1.256), (0.081, -0.042, 1.273), (0.096, -0.057, 1.284), (0.112, -0.076, 1.289), (0.126, -0.093, 1.283), (0.134, -0.106, 1.267), (0.134, -0.111, 1.249), (0.126, -0.107, 1.234),
           (0.114, -0.096, 1.228), (0.106, -0.086, 1.226), (0.096, -0.072, 1.228), (0.082, -0.052, 1.236)],
    0.35: [(0.064, -0.050, 1.246), (0.075, -0.070, 1.255), (0.088, -0.098, 1.274), (0.102, -0.126, 1.300), (0.114, -0.154, 1.311), (0.119, -0.180, 1.301), (0.116, -0.200, 1.281), (0.108, -0.206, 1.264),
           (0.102, -0.199, 1.261), (0.098, -0.188, 1.262), (0.092, -0.166, 1.260), (0.082, -0.106, 1.232)],
    0.43: [(0.042, -0.066, 1.245), (0.050, -0.090, 1.246), (0.060, -0.117, 1.268), (0.069, -0.142, 1.304), (0.076, -0.180, 1.326), (0.077, -0.222, 1.315), (0.071, -0.249, 1.280), (0.061, -0.250, 1.244),
           (0.056, -0.238, 1.234), (0.058, -0.221, 1.250), (0.058, -0.188, 1.261), (0.050, -0.122, 1.224)],
    0.5: [(0.0, -0.078, 1.243), (0.0, -0.104, 1.237), (0.0, -0.129, 1.258), (0.0, -0.149, 1.297), (0.0, -0.187, 1.329), (0.0, -0.237, 1.321), (0.0, -0.272, 1.276), (0.0, -0.268, 1.220),
          (0.0, -0.247, 1.213), (0.0, -0.228, 1.246), (0.0, -0.188, 1.261), (0.0, -0.124, 1.220)],
}
HOOD_LIFT = (0.004, 0.0, 0.020)
HOOD_MID = np.array([0.0, -0.004])
ROLL = np.array([-0.186, 1.206])  # the blanket roll's middle (y, z)
ROLL_FREE = 0.0540                # as near as the hood may come to that middle (the roll's bands stand out to 0.0495)


def through(at, values, x):
    """A smooth curve through values given at the places `at`."""
    at, values = np.asarray(at, float), np.asarray(values, float)
    slope = np.gradient(values, at, axis=0)
    i = np.clip(np.searchsorted(at, x, "right") - 1, 0, len(at) - 2)
    long = at[i + 1] - at[i]
    t = ((x - at[i]) / long).reshape((-1,) + (1,) * (values.ndim - 1))
    long = long.reshape(t.shape)
    return (values[i] * (2 * t ** 3 - 3 * t ** 2 + 1) + values[i + 1] * (3 * t ** 2 - 2 * t ** 3)
            + slope[i] * long * (t ** 3 - 2 * t ** 2 + t) + slope[i + 1] * long * (t ** 3 - t ** 2))


def hood_folds(s, q):
    """Three soft folds that swing round the hood's back, -1 (valley) to 1 (roll): s along the rim, q the point of the cut."""
    side = (s - 0.5) * 2
    lean = q + 0.9 * side ** 2 * 3 + 0.25 * np.sin(side * 5 + 0.6)
    return np.sin((lean - 3.9) * TAU / 1.45) * ease(np.abs(side), 0.44, 0.20) * ease(q, 3.5, 4.3) * ease(q, 7.0, 6.3)


def hood_part():
    cuts = {}
    for s, (way, row) in HOOD_ROUND.items():
        a = math.radians(way)
        cuts[s] = [(HOOD_MID[0] + o * math.sin(a), HOOD_MID[1] + o * math.cos(a), z) for o, z in row]
    cuts.update(HOOD_BEHIND)
    for s in [k for k in cuts if k < 0.5]:
        cuts[1 - s] = [(-x, y, z) for x, y, z in cuts[s]]
    place = sorted(cuts)
    table = through(place, np.array([cuts[k] for k in place]), np.linspace(0, 1, 241))  # (places, points, 3)
    m = table.shape[1]

    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        shape = u.shape
        s = np.clip(1 - u.ravel(), 0, 1)  # u to the right seen from outside
        k = s * 240
        i = np.minimum(k.astype(int), 239)
        t = (k - i)[:, None, None]
        cut_ = table[i] * (1 - t) + table[i + 1] * t      # (n, m, 3)
        # closed Catmull-Rom over the cut, evenly by points
        q = hood_at(v.ravel(), m)
        j = np.minimum(q.astype(int), m - 1)
        w = (q - j)[:, None]
        r = np.arange(len(j))
        p0, p1, p2, p3 = (cut_[r, (j + o) % m] for o in (-1, 0, 1, 2))
        p = 0.5 * (2 * p1 + (p2 - p0) * w + (2 * p0 - 5 * p1 + 4 * p2 - p3) * w ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * w ** 3)
        # the folds stand out from the roll it lies on
        out = unit(np.column_stack([np.zeros(len(p)), p[:, 1:] - ROLL]))
        p = p + out * (0.0050 * hood_folds(s, q))[:, None]
        # and nothing dips into it
        off = p[:, 1:] - ROLL
        far = np.linalg.norm(off, axis=1)
        lack = np.maximum(ROLL_FREE - far, 0) * ease(np.abs(p[:, 0]), 0.142, 0.130)
        p[:, 1:] += off * (lack / np.maximum(far, 1e-6))[:, None]
        # the ends close round
        end = np.minimum(s, 1 - s)
        shut = np.sqrt(np.clip(1 - (1 - np.clip(end / 0.022, 0, 1)) ** 2, 0, 1))[:, None]
        mid = cut_.mean(1)
        p = mid + (p - mid) * (0.02 + 0.98 * shut)
        return p.reshape(shape + (3,))

    def paint(c):
        # along the cut: which point of it a pixel is at, and how many metres it is past the rim
        q = hood_at(c.v, m)
        s = 1 - c.u
        inside = np.clip(ease(q, HOOD_RIM + 0.03, HOOD_RIM - 0.03) + ease(q, 11.4, 11.5), 0, 1)
        past = (q - HOOD_RIM) / m * c.sv
        cloth = c.brushed(LOOK["body"], 0.055, 0.09)
        lining = c.brushed(LOOK["lining"], 0.04, 0.07, 9)
        g = hood_folds(s, q)
        w = np.clip(np.sin(s * 34 + 2.2 * np.sin(s * 9) + 0.8 * q), 0, 1) ** 1.5 * ease(np.abs(s - 0.5), 0.42, 0.25)
        cloth = mix(cloth, c.fill(LOOK["deep"]), 0.95 * np.clip(-g, 0, 1) ** 1.2)
        cloth = cloth * (1 + 0.10 * np.clip(g, 0, 1))[..., None]
        lining = mix(lining, c.fill(LOOK["lining"] * np.array([0.72, 0.60, 0.50])), 0.42 * w * ease(q, 2.4, 1.4))
        base = mix(cloth, lining, inside)
        # the rim's hem: a row of stitches beside it, the middle seam behind
        long = s * 0.85
        th = dashes(past - 0.0125, long) * (q < 6)
        base = mix(base, c.fill(LOOK["teeth"]), 0.7 * th)
        rim = groove(past, 0.0040)
        mid = groove((s - 0.5) * c.su, 0.0045) * ease(q, 2.9, 3.1) * ease(q, 8.0, 7.5)
        base = base * (1 - 0.32 * np.maximum(rim, mid))[..., None]
        h = 0.0004 * th - 0.0012 * rim - 0.0012 * mid - 0.0006 * w * inside
        return base, h
    return Part("hood", fn, 52, 0, (0, 0.725, 0.99, 0.910), paint, grid_v=np.linspace(0, 1, 25), ao=0.8, even=0.35)


# The jacket's ribbed collar, for places from the front at his right (degrees from straight ahead): how far out its foot is, how high, and how tall it stands.
COLLAR = [(24, 0.086, 1.222, 0.022), (55, 0.084, 1.238, 0.030), (90, 0.084, 1.249, 0.036), (135, 0.082, 1.248, 0.040), (180, 0.078, 1.243, 0.042)]


def collar_part():
    rows = np.array(COLLAR + [(360 - a, r, z, t) for a, r, z, t in COLLAR[-2::-1]], float)
    # its cut: from inside the foot up over the rim and down outside: how far out, and how high (a share of how tall)
    prof = np.array([(-0.004, -0.35), (-0.005, 0.30), (-0.004, 0.80), (0.0005, 1.0), (0.0055, 0.90), (0.0085, 0.55), (0.0125, 0.15), (0.0185, -0.22), (0.0190, -0.55)])

    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        s = np.clip(1 - u.ravel(), 0, 1)
        at = rows[0, 0] + s * (rows[-1, 0] - rows[0, 0])
        r, z, tall = (np.interp(at, rows[:, 0], rows[:, k]) for k in (1, 2, 3))
        q = spline(prof, 1 - v.ravel())
        end = np.sqrt(np.clip(1 - (1 - np.clip(np.minimum(s, 1 - s) / 0.02, 0, 1)) ** 2, 0, 1))
        out = r + 0.004 + (q[:, 0] - 0.004) * (0.05 + 0.95 * end)
        a = np.radians(at)
        return np.column_stack([HOOD_MID[0] + out * np.sin(a), HOOD_MID[1] + out * np.cos(a), z + tall * (0.35 + (q[:, 1] - 0.35) * (0.05 + 0.95 * end))]).reshape(u.shape + (3,))
    return Part("collar", fn, 44, 0, (0, 0.725, 0.99, 0.910), rib_paint(84, LOOK["rib"], [(0.44, 0.045, LOOK["cord"])]), grid_v=np.linspace(0, 1, 15), ao=0.7, even=0.3)


def hood_at(v, m):
    """The point of the cut at v (up, seen from outside: from under the hood over its outside to the lining)."""
    return np.mod((1 - np.asarray(v, float)) * m + m - 1.0, m)


def string_parts(cloth, hood):
    """The strings of the hood: from its front down over the chest, a knot and an end."""
    front = cloth.front
    out = []
    for s, down in ((1, 1.075), (-1, 1.090)):
        z = np.linspace(1.222, down, 7)
        x = s * (0.0565 + 0.004 * np.sin(np.linspace(0, 2.6, 7)))
        pts = front(x, z, 0.0052)
        pts[0] = pts[0] + np.array([0.002 * s, -0.004, 0.006])
        rect = (0.71, 0.505, 0.75, 0.645) if s > 0 else (0.76, 0.505, 0.80, 0.645)

        def cord(c):
            tw = np.sin((c.v * 0.13 / 0.0065 + c.u) * TAU)
            return c.brushed(LOOK["cord"], 0.03) * (0.90 + 0.12 * tw)[..., None], 0.0006 * tw
        r = lambda v: 0.0043 * np.ones_like(v)
        out.append(Part("cord_%d" % s, outwards(tube(pts, r, up=(0, 1, 0))), 7, 14, rect, cord, ao=0.5))
        # the end: a soft drop of the pull's colour
        a, b = pts[-1], pts[-1] + np.array([0.0008 * s, 0.0012, -0.028])
        mid = [a + (b - a) * t for t in (-0.12, 0.2, 0.5, 0.8, 1.0)]
        rr = lambda v: 0.0074 * np.sqrt(np.clip(1 - np.abs(2 * v - 1) ** 3.2, 0, 1)) + 1e-5
        rect2 = (0.71, 0.650, 0.75, 0.715) if s > 0 else (0.76, 0.650, 0.80, 0.715)

        def end(c):
            line = ease(np.abs(c.v - 0.26), 0.07, 0.05)
            return mix(c.brushed(LOOK["pull"], 0.04), c.fill(LOOK["cord"]), line), 0.0008 * line
        out.append(Part("end_%d" % s, outwards(tube(mid, rr, up=(0, 1, 0))), 9, 8, rect2, end, ao=0.4))
    return out


def pocket_parts(cloth):
    """Two pockets sewn on low at the front, open slantwise at the outside."""
    front = cloth.front
    out = []
    for s in (1, -1):
        cx, cz = 0.074 * s, 0.862
        # corners, a to the viewer's right (-x), b up; drawn for the pocket on his left (viewer's right) and mirrored
        corner = np.array([(-0.049, -0.047), (0.052, -0.047), (0.052, -0.012), (0.022, 0.050), (-0.049, 0.050)])
        if s > 0:
            corner = corner[::-1] * (-1, 1)
        pts = np.vstack([corner, corner[:1]])
        ang = np.linspace(0, TAU, 721)
        rad = np.zeros(721)
        for k, t in enumerate(ang):
            d = np.array([math.cos(t), math.sin(t)])
            hits = []
            for a, b in zip(pts, pts[1:]):
                m = np.array([d, a - b]).T
                if abs(np.linalg.det(m)) > 1e-12:
                    r, q = np.linalg.solve(m, a)
                    if r > 0 and -1e-9 <= q <= 1 + 1e-9:
                        hits.append(r)
            rad[k] = min(hits)
        for _ in range(14):  # round the corners
            q = np.concatenate([rad[-2:-1], rad, rad[1:2]])
            rad = np.minimum(rad, (q[:-2] + 2 * q[1:-1] + q[2:]) / 4) * 0.5 + 0.5 * (q[:-2] + 2 * q[1:-1] + q[2:]) / 4

        def outline(turn, ang=ang, rad=rad):
            r = np.interp(np.mod(turn, TAU), ang, rad)
            return r * np.cos(turn), r * np.sin(turn)

        def place(a, b, cx=cx, cz=cz):
            return front(cx - a, cz + b, 0.0004)
        # the slanted opening stands off a little: the hand goes in there
        la, lb = np.array([0.052, -0.012]), np.array([0.022, 0.050])

        def off_open(a, b, s=s):
            a = a * (-1 if s > 0 else 1)
            way = (lb - la) / np.linalg.norm(lb - la)
            return (a - la[0]) * way[1] - (b - la[1]) * way[0]  # < 0 inside

        def thick(share, a, b, off_open=off_open):
            return 0.0048 + 0.0045 * ease(off_open(a, b), -0.026, -0.002)
        rect = (0.71, 0.145, 0.95, 0.315) if s > 0 else (0.71, 0.322, 0.95, 0.495)

        def paint(c, off_open=off_open, s=s):
            o = off_open(c.a, c.b)
            base = c.brushed(LOOK["body"], 0.055, 0.09, 2) * (1 - 0.045)
            trim = ease(o, -0.0125, -0.0118)
            rib = np.cos((c.b * 0.9 + (c.a * (1 if s > 0 else -1)) * 0.45) * TAU / 0.0042)
            base = mix(base, c.fill(LOOK["rib"]) * (0.92 + 0.13 * rib)[..., None], trim)
            r = np.hypot(c.a, c.b)
            edge = (1 - c.share) * r
            th = dashes(np.where((o < -0.018) & (c.share > 0.7), edge - 0.0050, 9), np.arctan2(c.b, c.a) * 0.055)
            th = np.maximum(th, dashes(o + 0.0165, c.b * 1.12))
            base = mix(base, c.fill(LOOK["teeth"]), 0.75 * th)
            fold = bump(c.b + 0.35 * c.a * (1 if s > 0 else -1), 0.012, 0.016) * ease(o, -0.05, -0.02) * (1 - trim)
            base = mix(base, c.fill(LOOK["deep"]), 0.25 * fold)
            return base, 0.0003 * th + 0.0006 * trim + 0.0004 * rib * trim
        out.append(Part("pocket_%d" % s, pillow(outline, place, thick, edge=0.16, back=0.2), 30, 0, rect, paint, grid_v=[0.44, 0.5, 0.54, 0.62, 0.74, 0.88, 1], ao=0.6, even=0.0))
    return out


def outwards(fn):
    """A tube drawn the other way round if its faces look in."""
    u, v = np.meshgrid(np.linspace(0, 1, 9)[:-1], [0.4, 0.5, 0.6])
    p = fn(u, v)
    n, _, _ = kit.facing(fn, u, v)
    if np.sum(n * (p - p.mean(1, keepdims=True))) >= 0:
        return fn
    return lambda u, v: fn(1 - np.asarray(u, float), v)


def pull_parts(cloth):
    """The slider and its pull, where the zip stands open."""
    front = cloth.front
    z0 = OPEN_Z - 0.002
    slide = pillow(lambda t: (0.0102 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.7, 0.0105 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.7),
                   lambda a, b: front(-a, z0 + b, 0.0040), 0.0046, edge=0.3)
    tag = pillow(lambda t: ((0.0084 + 0.0014 * np.sin(-t)) * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.75, 0.0200 * np.sin(t)),
                 lambda a, b: front(-a, z0 - 0.026 + b, 0.0090), 0.0030, edge=0.4)

    def tag_paint(c):
        d = np.hypot(c.a / 0.0044, (c.b - 0.0125) / 0.0034)
        line = ease(np.abs(c.b + 0.004), 0.0030, 0.0024) * ease(np.abs(c.a), 0.0046, 0.0040)
        return mix(mix(c.brushed(LOOK["pull"], 0.04), c.fill(LOOK["pull"] * 0.45), ease(d, 1.1, 0.8)), c.fill(LOOK["cord"]), line * 0.8), -0.0008 * ease(d, 1.1, 0.8)
    row = [0.35, 0.5, 0.58, 0.72, 1]
    return [Part("slider", slide, 14, 0, (0.81, 0.505, 0.86, 0.555), lambda c: (c.brushed(LOOK["teeth"], 0.03) * 0.92, 0), grid_v=row, ao=0.4),
            Part("tag", tag, 16, 0, (0.87, 0.505, 0.94, 0.555), tag_paint, grid_v=row, ao=0.3)]


def patch_part(cloth):
    """A round patch on his left upper sleeve: one big star over a hill."""
    p, f, n = cloth.fine_p, cloth.fine_f, cloth.fine_n
    keep = (p[f][..., 0] < -0.15).all(1)
    tree = BVHTree.FromPolygons([tuple(q) for q in p], [tuple(int(i) for i in q) for q in f[keep]])
    mid = Vector((-0.45, 0.075, 1.128))
    look = (Vector((-0.196, 0.0, 1.128)) - mid).normalized()
    right = look.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(look)
    size, m = 0.030, 41
    g = np.linspace(-0.035, 0.035, m)
    table = np.zeros((m, m, 3))
    for j, b in enumerate(g):
        for i, a in enumerate(g):
            hit = tree.ray_cast(mid + right * a + up * b, look, 1.0)
            table[j, i] = hit[0]
    for _ in range(6):
        q = np.pad(table, ((1, 1), (1, 1), (0, 0)), mode="edge")
        table[1:-1, 1:-1] = ((q[1:-1, :-2] + q[1:-1, 2:] + q[:-2, 1:-1] + q[2:, 1:-1]) / 4)[1:-1, 1:-1]

    def place(a, b):
        i = np.clip((a - g[0]) / (g[1] - g[0]), 0, m - 1.001)
        j = np.clip((b - g[0]) / (g[1] - g[0]), 0, m - 1.001)
        x, y = i.astype(int), j.astype(int)
        s, t = (i - x)[..., None], (j - y)[..., None]
        q = (table[y, x] * (1 - s) + table[y, x + 1] * s) * (1 - t) + (table[y + 1, x] * (1 - s) + table[y + 1, x + 1] * s) * t
        return q - np.array(look) * 0.0006

    def paint(c):
        a, b = c.a / size, c.b / size
        d = np.hypot(a, b)
        base = mix(srgb("14506e"), srgb("1f86a0"), ease(b, 0.7, -0.5))
        hill = -0.42 + 0.10 * np.sin(a * 3 + 2) - b
        base = mix(base, c.fill(srgb("0f4a47")), ease(hill, -0.02, 0.03))
        # one big star with round tips
        sb = b - 0.06
        turn = np.abs(np.mod(np.arctan2(a, sb) + TAU / 10, TAU / 5) - TAU / 10)
        x, y = np.hypot(a, sb) * np.sin(turn), np.hypot(a, sb) * np.cos(turn)
        r1, r2 = 0.70, 0.36
        ex, ey = r2 * math.sin(TAU / 10), r2 * math.cos(TAU / 10) - r1
        star = -((y - r1) * ex - x * ey) / math.hypot(ex, ey)
        base = mix(base, c.fill(srgb("ffe27a")), ease(star, -0.02, 0.03))
        base = mix(base, c.fill(srgb("fff3c0")), 0.7 * ease(star, 0.10, 0.16))
        ring = ease(d, 0.82, 0.86)
        base = mix(base, c.fill(LOOK["cord"]), ring)
        whip = np.sin(np.arctan2(a, b) * 44) * 0.5 + 0.5
        g_ = np.where(d > 0.84, whip, 0.6)  # (plain cloth: fine lines would flicker over the star)
        return base * (0.93 + 0.09 * g_)[..., None], 0.0003 * g_ + 0.0008 * ring
    return Part("patch", pillow(lambda t: (size * np.cos(t), size * np.sin(t)), place, 0.0024, edge=0.25), 24, 0, (0.81, 0.565, 0.945, 0.715), paint, grid_v=[0.42, 0.5, 0.57, 0.7, 0.85, 1], ao=0.4)


# ---------------------------------------------------------------- putting it together


def hood_hold(hero, sampler, p, faces):
    """The hood hangs on the chest; near the shoulders it gives with them; what lies on the pack goes with the pack."""
    wide = p.copy()  # (the rim lies further in than the shoulder that lifts it)
    wide[:, 0] += np.sign(p[:, 0]) * 0.022 * ease(np.abs(p[:, 0]), 0.06, 0.11)
    w, shapes = sampler(wide, "all")
    b = hero.bones
    chest = np.zeros_like(w)
    chest[:, b.index("chest")] = 1.0
    side = ease(np.abs(p[:, 0]), 0.045, 0.085) * ease(p[:, 1], -0.12, -0.05)
    low = np.maximum(side, ease(p[:, 1], 0.03, 0.07))[:, None]
    w = chest * (1 - low) + w * low
    pack = np.zeros_like(w)
    pack[:, b.index("pack")] = 1.0
    t = ease(p[:, 1], -0.080, -0.136)[:, None]
    for k in shapes:
        shapes[k] = shapes[k] * (1 - t)
    # Arms up: the shoulders push the hood's sides up (the hero's shapes lift_L, lift_R come on with them).
    for name, s in (("lift_R", 1), ("lift_L", -1)):
        if name in shapes:
            shapes[name] = shapes[name] + (side * ease(p[:, 0] * s, 0.05, 0.10) * ease(p[:, 2], 1.215, 1.26))[:, None] * np.array(HOOD_LIFT) * (s, 1, 1)
    e = edges_of(faces)
    rest = ease(p[:, 1], -0.130, -0.138)  # (what lies on the roll keeps to it)
    return even_out(w * (1 - t) + pack * t, e, 6, 0.5, rest), {k: even_out(q, e, 6, 0.5, rest) for k, q in shapes.items()}


def hidden(hero):
    """The shirt's points that the jacket covers: all but those seen through the open front and at the neck. Also how many those are."""
    p = hero.p[hero.is_shirt]
    open_ = np.zeros(len(p), bool)
    slope = OPEN_X / (NECK_Z - OPEN_Z)
    # seen through the open front (with room to spare), or inside the neckline
    wide = np.maximum(p[:, 2] - OPEN_Z, 0) * slope
    open_ |= (p[:, 1] > 0.03) & (p[:, 2] > OPEN_Z - 0.02) & (np.abs(p[:, 0]) < wide + 0.022)
    open_ |= (np.hypot(p[:, 0], p[:, 1]) < 0.105) & (p[:, 2] > 1.215) & (p[:, 1] > 0.015)  # (behind, the hood stands before it)
    # (pressed in under a strap the jacket may lie deeper than the shirt did)
    open_ &= np.array([hero.straps.tree.find_nearest(Vector(q), 0.024)[0] is None for q in p])
    return p[~open_], int(open_.sum())


def main():
    hero = Hero()
    sampler = Sampler(hero)
    cloth = Cloth(hero, sampler)
    lay_flat(cloth, arms_up(hero, cloth.p, *cloth.hold(hero), 80, 0.2)[0])
    cloth.band = band_part(cloth)
    hood = collar_part() if JACKET else hood_part()
    groups = [("trunk", [cloth.band]), ("R", [cuff_part(cloth, 1)]), ("L", [cuff_part(cloth, -1)]), ("trunk", zip_parts(cloth)), ("trunk" if JACKET else "hood", [hood]),
              ("trunk", [] if JACKET else string_parts(cloth, hood)), ("trunk", pocket_parts(cloth)), ("trunk", pull_parts(cloth)), ("L", [patch_part(cloth)])]
    w, sh = cloth.hold(hero)
    hero.straps.hold(cloth.p, cloth.lay == 0, w, sh)
    cloth.smooth_armpits(hero, w, sh)
    cloth.out = arms_up(hero, cloth.p, w, sh, 80, 0.2)[0]
    q = cloth.out[(np.abs(np.abs(cloth.out[:, 0]) - 0.15) < 0.006)]
    print("  armhole: heights %.3f to %.3f, depths %.3f to %.3f" % (q[:, 2].min(), q[:, 2].max(), q[:, 1].min(), q[:, 1].max()))
    # one mesh of it all
    P, F, UV, N, W = [cloth.p], [cloth.f], [cloth.uv], [cloth.n[cloth.f]], []
    S = {k: [] for k in hero.shapes}

    def hold(p, where, faces):
        w, sh = hood_hold(hero, sampler, p, faces) if where == "hood" else sampler(p, where)
        W.append(w)
        for k in S:
            S[k].append(sh[k])
    W.append(w)
    for k in S:
        S[k].append(sh[k])
    count = len(cloth.p)
    parts = []
    for where, some in groups:
        for part in some:
            ob = kit.mesh_of(part.name, [part])
            me = ob.data
            me.calc_loop_triangles()
            p = np.array([v.co[:] for v in me.vertices])
            tri = np.array([t.vertices[:] for t in me.loop_triangles])
            lo = np.array([t.loops[:] for t in me.loop_triangles])
            uv = np.array([l.uv[:] for l in me.uv_layers[0].data])[lo]
            nor = np.array([c.vector[:] for c in me.corner_normals])[lo]
            P.append(p); F.append(tri + count); UV.append(uv); N.append(nor)
            hold(p, where, tri)
            count += len(p)
            parts.append(part)
            print("  %-10s %5d triangles" % (part.name, len(tri)))
            bpy.data.objects.remove(ob)
    P, F, UV, N, W = np.vstack(P), np.vstack(F), np.vstack(UV), np.vstack(N), np.vstack(W)
    S = {k: np.vstack(v) for k, v in S.items()}
    ob = mesh_from("trail_hoodie", P, F)
    me = ob.data
    layer = me.uv_layers.new(name="UVMap")
    order = np.array([l.vertex_index for l in me.loops]).reshape(-1, 3)
    assert (order == F).all()
    layer.data.foreach_set("uv", UV.reshape(-1, 2).astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    # shade: the hero stands inside, without his shirt
    stand = lambda: mesh_from("stand", hero.p, hero.f[~hero.is_shirt[hero.f[:, 0]]])
    hero.ob.hide_render = True
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o not in (ob, hero.ob):
            bpy.data.objects.remove(o)
    kit.head_stand = stand
    shade = kit.bake_shade(ob, kit.SIZE // 2, 0.055)
    colour, normal = kit.paint_all(parts, shade)
    big = kit.blur(np.kron(shade, np.ones((2, 2))), 3)
    c, nm = paint_cloth(cloth, big)
    h = c.shape[0]
    wide = int(BODY_RECT[2] * kit.SIZE)  # (beside it lie the small parts)
    colour[:h, :wide] = kit.to_srgb(c)[:, :wide]
    normal[:h, :wide] = nm[:, :wide] * 0.5 + 0.5
    if LOOK_NAME != OWN_LOOK:  # another colour of the same top: only its picture (TopFit)
        os.makedirs(os.path.join(OUT, "colours"), exist_ok=True)
        path = os.path.join(OUT, "colours", "%s--%s.jpg" % (NAME, LOOK_NAME))
        flat = np.clip(colour[::-1] * 255 + 0.5, 0, 255).astype(np.uint8)
        Image.fromarray(flat).save(path, quality=91)
        print("COLOUR %s" % path)
        return
    material(ob, colour, normal)
    # bones, four at most for a point, and shapes
    top = np.argsort(-W, axis=1)[:, :4]
    small = np.zeros_like(W)
    np.put_along_axis(small, top, np.take_along_axis(W, top, 1), 1)
    small[small < 0.01] = 0
    small /= small.sum(1, keepdims=True)
    for i, b in enumerate(hero.bones):
        g = ob.vertex_groups.new(name=b)
        for v in np.nonzero(small[:, i])[0]:
            g.add([int(v)], float(small[v, i]), "REPLACE")
    ob.shape_key_add(name="Basis", from_mix=False)
    for k, move in S.items():
        key = ob.shape_key_add(name=k, from_mix=False)
        key.data.foreach_set("co", (P + move).astype(np.float32).ravel())
        key.value = 0.0
    me.normals_split_custom_set([tuple(q) for q in N.reshape(-1, 3)])
    ob.parent = hero.rig
    m = ob.modifiers.new("Armature", "ARMATURE")
    m.object = hero.rig
    hero.rig.data.pose_position = "REST"
    if hero.rig.animation_data:
        hero.rig.animation_data_clear()
    for o in bpy.data.objects:
        o.select_set(o in (ob, hero.rig))
    bpy.context.view_layer.objects.active = ob
    os.makedirs(os.path.join(OUT, "holds"), exist_ok=True)
    path = os.path.join(OUT, NAME + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_image_format="JPEG", export_image_quality=92, export_animations=False,
                              export_yup=True, export_skins=True, export_morph=True, export_morph_normal=False, export_rest_position_armature=True)
    under, seen = hidden(hero)
    # in the game's axes, in fifths of a millimetre
    keys = sorted({(int(round(q[0] * 5000)), int(round(q[2] * 5000)), int(round(-q[1] * 5000))) for q in under})
    with open(os.path.join(OUT, "holds", NAME + ".json"), "w") as f:
        json.dump({"hero_points": len(hero.p), "grid": 5000, "under": [c for k in keys for c in k]}, f, separators=(",", ":"))
    print("TOP %s: %d triangles, %d points, %d KB; hides %d of the shirt's spots, leaves %d" % (NAME, len(F), len(P), os.path.getsize(path) // 1024, len(keys), seen))


def material(ob, colour, normal):
    ci = kit.picture(NAME + "-colour", colour, WORK, 92, False)
    ni = kit.picture(NAME + "-normal", normal, WORK, 92, True)
    mat = bpy.data.materials.new("M_Top_trail_hoodie")
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.9
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = ci
    tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    nt = tree.nodes.new("ShaderNodeTexImage")
    nt.image = ni
    nm = tree.nodes.new("ShaderNodeNormalMap")
    tree.links.new(nt.outputs["Color"], nm.inputs["Color"])
    tree.links.new(nm.outputs["Normal"], shader.inputs["Normal"])
    mat.use_backface_culling = True
    ob.data.materials.clear()
    ob.data.materials.append(mat)


if __name__ == "__main__":
    main()
