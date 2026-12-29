"""The townsfolk's pieces while they are made (build_folk.py): Piece, a triangle mesh in numpy with everything it needs
(normals, texture places, which colour part each point is, bone weights, mesh shapes), and the way to and from Blender.
"""

import bpy
import numpy as np

REGIONS = ["fixed", "skin", "hair", "top", "bottom", "trim", "shoes", "extra", "under", "socks", "brow"]
"""The parts of a person that take a colour of their own, as in people_kit.py and PeoplePaint.PARTS."""


class Piece:
    def __init__(self, name: str, points, faces, normals=None, region: str = "skin", bones=None, detail: float = 1.0, paint: str = "") -> None:
        self.name = name
        self.points = np.asarray(points, dtype=float).reshape(-1, 3)
        self.faces = cleaned(np.asarray(faces, dtype=int).reshape(-1, 3))
        self.normals = smooth_normals(self.points, self.faces) if normals is None else np.asarray(normals, dtype=float)
        self.region = region  # its colour part
        self.paint = paint or region  # how folk_paint.py paints it
        self.uv = None  # (N, 2) in metres, or None: laid flat later
        self.detail = detail  # how much finer its texture is than the rest
        self.shapes: dict = {}  # name: (N, 3) moved points
        self.bones = {}  # bone: (N,) weights
        self.extra: dict = {}  # name: (N,) or (N, k) numbers the paint reads
        if isinstance(bones, str):
            self.bones = {bones: np.ones(len(self.points))}
        elif callable(bones):
            self.bones = bones(self.points)
        elif bones:
            self.bones = bones

    def mirrored(self, name: str = "") -> "Piece":
        """The same on the other side (x turned round); bones .R and .L trade names."""
        flip = np.array([-1.0, 1.0, 1.0])
        out = Piece(name or self.name, self.points * flip, self.faces[:, ::-1], self.normals * flip, self.region, None, self.detail, self.paint)
        swap = lambda n: n[:-1] + {"R": "L", "L": "R"}[n[-1]] if n.endswith((".R", ".L")) else n
        out.bones = {swap(n): w.copy() for n, w in self.bones.items()}
        out.shapes = {n: s * flip for n, s in self.shapes.items()}
        out.extra = {n: v.copy() for n, v in self.extra.items()}
        out.uv = None if self.uv is None else self.uv * np.array([-1.0, 1.0])
        return out


def smooth_normals(points, faces) -> np.ndarray:
    n = np.zeros_like(points)
    a, b, c = (points[faces[:, i]] for i in range(3))
    f = np.cross(b - a, c - a)
    for i in range(3):
        np.add.at(n, faces[:, i], f)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def to_blender(piece: Piece, name: str = "") -> bpy.types.Object:
    me = bpy.data.meshes.new(name or piece.name)
    me.from_pydata(piece.points.tolist(), [], piece.faces.tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if piece.uv is not None:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", piece.uv[piece.faces.ravel()].ravel())
    ob = bpy.data.objects.new(name or piece.name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def from_blender(ob: bpy.types.Object) -> tuple:
    """The object's mesh with its modifiers on, as (points, triangles)."""
    graph = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(graph).to_mesh()
    me.calc_loop_triangles()
    points = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", points)
    faces = np.empty(len(me.loop_triangles) * 3, dtype=int)
    me.loop_triangles.foreach_get("vertices", faces)
    m = np.array(ob.matrix_world)
    return points.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3], faces.reshape(-1, 3)


def cleaned(faces) -> np.ndarray:
    """Without triangles that lie on a line or are there twice (Blender's edit mode hangs on them)."""
    f = np.asarray(faces)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    _, first = np.unique(np.sort(f, axis=1), axis=0, return_index=True)
    return f[np.sort(first)]


def thinned(points, faces, triangles: int) -> tuple:
    """The mesh with about `triangles` triangles left (Blender's Decimate)."""
    if len(faces) <= triangles:
        return points, faces
    ob = to_blender(Piece("thin", points, faces, np.zeros_like(points)))
    mod = ob.modifiers.new("thin", "DECIMATE")
    mod.ratio = triangles / len(faces)
    out = from_blender(ob)
    bpy.data.objects.remove(ob)
    return out[0], cleaned(out[1])


def charts(piece: Piece, calm: int = 6, least: int = 14) -> tuple:
    """Lays a piece flat in a few large patches, each seen from its own side: (the place of every triangle's corners in metres
    (F, 3, 2), which patch each triangle is in). Blender's own smart projection breaks folded cloth and hair into thousands."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    p, f = piece.points, piece.faces
    n = len(f)
    # Triangles that share an edge (by place, so that doubled points still join).
    _, same = np.unique(np.round(p, 6), axis=0, return_inverse=True)
    g = same.ravel()[f]
    if "inside" in piece.extra:  # a garment's inside is laid out by itself, or its patches fall on the outside's
        g = g + (piece.extra["inside"][f].min(1) > 0.5)[:, None] * (same.max() + 1)
    e = np.sort(np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]), axis=1)
    owner = np.tile(np.arange(n), 3)
    key = e[:, 0].astype(np.int64) * (g.max() + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    k, o = key[order], owner[order]
    pair = np.nonzero(k[1:] == k[:-1])[0]
    a, b = o[pair], o[pair + 1]
    q = p[f]
    cross = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    size = np.linalg.norm(cross, axis=1)
    own = cross / np.maximum(size, 1e-12)[:, None]
    soft = cross.copy()
    for _ in range(calm):
        more = soft.copy()
        np.add.at(more, a, soft[b])
        np.add.at(more, b, soft[a])
        soft = more
        soft /= np.maximum(np.linalg.norm(soft, axis=1), 1e-12)[:, None] / np.maximum(size, 1e-9)[:, None]
    soft = soft / np.maximum(np.linalg.norm(soft, axis=1), 1e-12)[:, None]
    ways = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if abs(x) + abs(y) + abs(z) == 1], dtype=float)
    fit = soft @ ways.T + 0.35 * own @ ways.T
    label = fit.argmax(1)
    for _ in range(8):  # the neighbours' vote
        vote = fit * 0.9
        np.add.at(vote, (a, label[b]), 0.8)
        np.add.at(vote, (b, label[a]), 0.8)
        vote[(own @ ways.T) < 0.05] -= 3.0  # never seen from behind
        label = vote.argmax(1)
    for _ in range(6):
        on = label[a] == label[b]
        _, part = connected_components(coo_matrix((np.ones(on.sum()), (a[on], b[on])), shape=(n, n)), directed=False)
        count = np.bincount(part)
        small = count[part] < least
        if not small.any():
            break
        vote = np.zeros((n, len(ways)))
        np.add.at(vote, (a, label[b]), np.where(count[part[b]] >= least, 1.0, 0.05))
        np.add.at(vote, (b, label[a]), np.where(count[part[a]] >= least, 1.0, 0.05))
        total = np.zeros((count.size, len(ways)))
        np.add.at(total, part, vote)
        total[np.arange(count.size)[:, None], np.arange(len(ways))] += 1e-6 * np.zeros(len(ways))
        best = total.argmax(1)
        label = np.where(small & (total[part].sum(1) > 0), best[part], label)
    on = label[a] == label[b]
    _, part = connected_components(coo_matrix((np.ones(on.sum()), (a[on], b[on])), shape=(n, n)), directed=False)
    uv = np.zeros((n, 3, 2))
    for c in range(part.max() + 1):
        mine = part == c
        way = cross[mine].sum(0)
        way /= max(np.linalg.norm(way), 1e-12)
        side = np.cross((0.0, 0.0, 1.0) if abs(way[2]) < 0.9 else (0.0, 1.0, 0.0), way)
        side /= np.linalg.norm(side)
        up = np.cross(way, side)
        uv[mine] = np.stack([q[mine] @ side, q[mine] @ up], -1)
    return uv, part
