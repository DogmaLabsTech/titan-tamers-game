"""The townsfolk's pieces while they are made (build_folk.py): Piece, a triangle mesh in numpy with everything it needs
(normals, texture places, which colour part each point is, bone weights, mesh shapes), and the way to and from Blender.
"""

import bpy
import numpy as np

REGIONS = ["fixed", "skin", "hair", "top", "bottom", "trim", "shoes", "extra", "under", "socks", "brow"]
"""The parts of a person that take a colour of their own, as in people_kit.py and PeoplePaint.PARTS."""
CHOICES = ["", "hat", "bag", "scarf", "shawl", "apron", "hand", "back", "hair_a", "hair_b", "over_a", "over_b", "legs_a", "legs_b", "brim"]
"""What a piece belongs to that not everybody of the model wears (PeoplePaint.CHOICES, the same list): the game leaves out what a
person does not have on, so people of one model get outlines of their own in one mesh and one draw. "" is always there. One of
an _a and _b is always worn, the _a when nothing is said; the others only by whom the game gives them to."""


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
        self.choice = ""  # what it belongs to that only some wear (CHOICES)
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
        out.choice = getattr(self, "choice", "")
        out.shapes = {n: s * flip for n, s in self.shapes.items()}
        out.extra = {n: v.copy() for n, v in self.extra.items()}
        out.uv = None if self.uv is None else self.uv * np.array([-1.0, 1.0])
        return out


def by_default(piece: Piece) -> bool:
    """True for what everybody of the model wears when the game says nothing else."""
    choice = getattr(piece, "choice", "")
    return not choice or choice.endswith("_a")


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


def parted(piece: Piece, away: float = -0.25, least: float = 0.00015) -> None:
    """Where the thinning left one corner for two sides of the cloth (between the legs, at the foot of a deep fold) its normal suits only one
    of them, and the large triangles on the other show as a dark wedge with sharp edges. Such a corner gets a twin with their own normal.
    away: how far (as a cosine) a corner looks away from its face; least: how much of such faces (square m) there must be."""
    f, p = piece.faces, piece.points
    flat = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    size = np.linalg.norm(flat, axis=1)
    off = (piece.normals[f] * flat[:, None]).sum(-1) < away * size[:, None]
    much, way = np.zeros(len(p)), np.zeros((len(p), 3))
    np.add.at(much, f[off], np.repeat(0.5 * size[:, None], 3, 1)[off])
    np.add.at(way, f[off], np.repeat(flat[:, None], 3, 1)[off])
    good = np.bincount(f[~off], minlength=len(p)) > 0
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-12)[:, None]
    wrong, twice = np.nonzero((much > least) & ~good)[0], np.nonzero((much > least) & good)[0]
    piece.normals = piece.normals.copy()
    piece.normals[wrong] = way[wrong]
    new = np.arange(len(p))
    new[twice] = len(p) + np.arange(len(twice))
    piece.faces = np.where(off, new[f], f)
    piece.points, piece.normals = np.concatenate([p, p[twice]]), np.concatenate([piece.normals, way[twice]])
    for kept in (piece.shapes, piece.bones, piece.extra):
        for name, numbers in kept.items():
            kept[name] = np.concatenate([numbers, numbers[twice]])


def mended(points: np.ndarray, faces: np.ndarray, most: int = 8, wide: float = 0.030) -> np.ndarray:
    """The faces with small tears closed: rings of at most `most` open edges, no wider than `wide` (m), where a fold's shape jumps or the
    thinning lost a triangle. A garment's own edges are far longer."""
    each = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]).astype(np.int64)
    size = len(points)
    there = each[:, 0] * size + each[:, 1]
    lone = each[~np.isin(each[:, 1] * size + each[:, 0], there)]
    after: dict = {}
    for a, b in lone[:, ::-1]:  # against the way of the faces beside it
        after.setdefault(int(a), []).append(int(b))
    new = []
    for start in list(after):
        while after.get(start):
            ring, at = [start], after[start].pop()
            while at != start and at not in ring and after.get(at):
                ring.append(at)
                at = after[at].pop()
            q = points[ring]
            if at != start or not 3 <= len(ring) <= most or np.linalg.norm(q.max(0) - q.min(0)) > wide:
                continue
            while len(ring) > 3:  # always the corner that is shut by the shortest line
                n = len(ring)
                k = min(range(n), key=lambda i: float(np.linalg.norm(points[ring[i - 1]] - points[ring[(i + 1) % n]])))
                new.append((ring[k - 1], ring[k], ring[(k + 1) % n]))
                ring.pop(k)
            new.append(tuple(ring))
    return np.concatenate([faces, np.array(new, dtype=faces.dtype)]) if new else faces


def seen_flat(q: np.ndarray, cross: np.ndarray, part: np.ndarray) -> tuple:
    """Every patch as it is seen from its own side: its triangles' corners (F, 3, 2) in metres, and how near each is (F, 3)."""
    uv, high = np.zeros((len(q), 3, 2)), np.zeros((len(q), 3))
    for c in range(part.max() + 1):
        mine = part == c
        way = cross[mine].sum(0)
        way /= max(np.linalg.norm(way), 1e-12)
        side = np.cross((0.0, 0.0, 1.0) if abs(way[2]) < 0.9 else (0.0, 1.0, 0.0), way)
        if np.linalg.norm(side) < 1e-12:  # a patch of triangles without any area: anywhere will do, but not "nowhere"
            way, side = np.array((0.0, 0.0, 1.0)), np.array((1.0, 0.0, 0.0))
        side /= np.linalg.norm(side)
        up = np.cross(way, side)
        uv[mine] = np.stack([q[mine] @ side, q[mine] @ up], -1)
        high[mine] = q[mine] @ way
    return uv, high


def lies_under(uv: np.ndarray, high: np.ndarray, part: np.ndarray, step: float = 0.0030, gap: float = 0.0050) -> np.ndarray:
    """Which triangles lie under others of their own patch, more than `gap` (m) deeper, felt every `step` (m)."""
    low = np.full((part.max() + 1, 2), np.inf)
    np.minimum.at(low, part, uv.min(1))
    t = (uv - low[part][:, None]) / step
    first, last = np.ceil(t.min(1)).astype(np.int64), np.floor(t.max(1)).astype(np.int64)
    many = np.maximum(last - first + 1, 0)
    count = many[:, 0] * many[:, 1]
    tri = np.repeat(np.arange(len(uv)), count)
    nth = np.arange(count.sum()) - np.repeat(np.cumsum(count) - count, count)
    x, y = first[tri, 0] + nth % np.maximum(many[tri, 0], 1), first[tri, 1] + nth // np.maximum(many[tri, 0], 1)
    a, b, c = t[tri, 0], t[tri, 1], t[tri, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    area = np.where(np.abs(area) < 1e-9, 1e-9, area)
    v = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / area
    w = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / area
    inside = (v >= 0.0) & (w >= 0.0) & (v + w <= 1.0)
    x, y, tri, v, w = x[inside], y[inside], tri[inside], v[inside], w[inside]
    near = high[tri, 0] * (1.0 - v - w) + high[tri, 1] * v + high[tri, 2] * w
    _, cell = np.unique(np.stack([part[tri], x, y], 1), axis=0, return_inverse=True)
    top = np.full(cell.max() + 1 if len(cell) else 0, -np.inf)
    np.maximum.at(top, cell.ravel(), near)
    hidden = np.bincount(tri, near < top[cell.ravel()] - gap, minlength=len(uv))
    return hidden > 0.5 * np.maximum(np.bincount(tri, minlength=len(uv)), 1)


def charts(piece: Piece, calm: int = 6, least: int = 14, single: bool = False) -> tuple:
    """Lays a piece flat in a few large patches, each seen from its own side: (the place of every triangle's corners in metres
    (F, 3, 2), which patch each triangle is in). Blender's own smart projection breaks folded cloth and hair into thousands.
    single: a patch that lies over itself is taken apart, or two places share their paint (a collar's front the shade under it)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    p, f = piece.points, piece.faces
    n = len(f)
    # Triangles that share an edge (by place, so that doubled points still join).
    _, same = np.unique(np.round(p, 6), axis=0, return_inverse=True)
    g = same.ravel()[f]
    inner = piece.extra.get("inside", piece.extra.get("back"))
    if inner is not None:  # a garment's inside is laid out by itself, or its patches fall on the outside's
        g = g + (inner[f].min(1) > 0.5)[:, None] * (same.max() + 1)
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
    uv, high = seen_flat(q, cross, part)
    for _ in range(4 if single else 0):
        under = lies_under(uv, high, part)
        on = under[a] & under[b] & (part[a] == part[b])
        _, scrap = connected_components(coo_matrix((np.ones(on.sum()), (a[on], b[on])), shape=(n, n)), directed=False)
        under &= np.bincount(scrap, 0.5 * size * under)[scrap] > 0.00015  # crumbs under a cm2 or so aren't worth a patch
        if not under.any():
            break
        whole = part * 2 + under
        on = whole[a] == whole[b]
        _, part = connected_components(coo_matrix((np.ones(on.sum()), (a[on], b[on])), shape=(n, n)), directed=False)
        uv, high = seen_flat(q, cross, part)
    return uv, part
