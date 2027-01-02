"""The townsfolk's hair (build_folk.py): big soft locks laid by hand over the head, melted into one sculpted shape like
clay, with every lock's edge kept. The paint asks where on which lock a point lies (Hair.where) for its strands.
Measured from the head's middle, as folk_head.py.
"""

import math

import numpy as np

import folk_sdf as sdf
from folk_head import Face
from folk_mesh import Piece, thinned
from folk_sdf import ease, join, unit, vec

SAMPLES = 22


class Lock:
    """One lock through `path`: half its width and thickness at its fullest, and how its width runs from root to tip."""

    def __init__(self, path, wide: float, thick: float, out=None, root: float = 0.75, full: float = 0.35, tip: float = 0.10, bones=None, soft: float = 0.0) -> None:
        from scipy.interpolate import CubicSpline
        path = np.asarray(path, dtype=float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        t = np.linspace(0, s[-1], SAMPLES)
        self.at = CubicSpline(s, path)(t) if len(path) > 2 else np.stack([np.interp(t, s, path[:, i]) for i in range(3)], -1)
        self.t = np.linspace(0, 1, SAMPLES)
        self.long = float(np.linalg.norm(np.diff(self.at, axis=0), axis=1).sum())
        way = np.gradient(self.at, axis=0)
        self.way = unit(way)
        away = self.at - vec(0.0, -0.014, 0.0) if out is None else np.tile(np.asarray(out, dtype=float), (SAMPLES, 1)) if np.ndim(out) == 1 else out
        self.out = unit(away - self.way * (away * self.way).sum(1)[:, None])
        if out is not None:
            # Carried along from the tip, where it is sure, so that it never flips where the lock runs the way it faces.
            for i in range(SAMPLES - 2, -1, -1):
                turned = self.out[i + 1] - self.way[i] * (self.out[i + 1] @ self.way[i])
                self.out[i] = turned / max(np.linalg.norm(turned), 1e-9)
        self.side = np.cross(self.way, self.out)
        up = ease(self.t / full)
        down = 1.0 - ease((self.t - full) / (1.0 - full)) ** 1.25
        shape = np.where(self.t < full, root + (1.0 - root) * up, tip + (1.0 - tip) * down)
        self.wide = np.maximum(wide * shape, 0.0015)
        self.thick = thick * (0.35 + 0.65 * shape)
        self.bones = bones

    def reach(self) -> float:
        return float(self.wide.max()) + 0.004

    def near(self, p: np.ndarray, i: np.ndarray | None = None) -> tuple:
        """For each point: its distance to the lock, how far across it lies (-1 to 1), along it (0 to 1) and out of it. i: which of its
        places is the nearest, where that is known."""
        if i is None:
            i = ((p[:, None, :] - self.at[None]) ** 2).sum(-1).argmin(1)
        r = p - self.at[i]
        gap = self.long / (SAMPLES - 1)
        a = (r * self.way[i]).sum(1)
        a_in = np.clip(a, np.where(i == 0, 0.0, -gap), np.where(i == SAMPLES - 1, 0.0, gap))
        t = np.clip(self.t[i] + a_in / self.long, 0, 1)
        k = t * (SAMPLES - 1)
        lo = np.clip(k.astype(int), 0, SAMPLES - 2)
        f = (k - lo)[:, None]
        centre = self.at[lo] * (1 - f) + self.at[lo + 1] * f
        side = self.side[lo] * (1 - f) + self.side[lo + 1] * f
        out = self.out[lo] * (1 - f) + self.out[lo + 1] * f
        w = np.interp(t, self.t, self.wide)
        h = np.interp(t, self.t, self.thick)
        r = p - centre
        s, n = (r * side).sum(1) / w, (r * out).sum(1) / h
        along = (r * self.way[i]).sum(1) / h
        q = np.sqrt(s * s + n * n + along * along)
        # A ridge along its middle: lens-shaped, not round.
        lens = q + 0.10 * np.abs(s) * (n > 0)
        return (lens - 1.0) * h, s, t, n


def seen(points: np.ndarray, faces: np.ndarray, rays: int = 60, far: float = 0.5) -> np.ndarray:
    """Which triangles can be seen from anywhere outside."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist())
    q = points[faces]
    n = unit(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]))
    k = np.arange(rays) + 0.5
    z = 1.0 - 2.0 * k / rays
    ways = np.stack([np.cos(k * 2.399963) * np.sqrt(1 - z * z), np.sin(k * 2.399963) * np.sqrt(1 - z * z), z], -1)
    out = np.zeros(len(faces), bool)
    for i, (at, m) in enumerate(zip(q.mean(1) + n * 0.0008, n)):
        start = Vector(at)
        for w in ways[ways @ m > 0.05].tolist():
            if tree.ray_cast(start, w, far)[0] is None:
                out[i] = True
                break
    return out


def whole(points: np.ndarray, faces: np.ndarray, least: int = 40) -> np.ndarray:
    """The triangles without the crumbs that broke off at the locks' thin ends."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    a, b = faces[:, [0, 1]].ravel(), faces[:, [1, 2]].ravel()
    _, part = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(points),) * 2), directed=False)
    size = np.bincount(part[faces[:, 0]], minlength=part.max() + 1)
    return faces[size[part[faces[:, 0]]] >= least]


class Hair:
    """A head of hair: its locks and the cap under them."""

    def __init__(self, face: Face, locks: list, cap, melt: float = 0.0034) -> None:
        self.face, self.locks, self.cap, self.melt = face, locks, cap, melt
        self.line: dict = {}
        self.low = -0.21  # how far down it hangs
        self.reaches = (0.17, 0.215)  # how far out to the sides and up
        self.tails: dict = {}  # what swings: {its bones' name: four places down it}
        self.tied = False  # its tail springs from TIE
        self.rays = 120  # how many directions are tried to find what nobody can see (tight curls need more)
        self.short = False  # cut so short that it has no locks
        self.beard = False
        self.nape = None  # its dark layer goes on over the back of the neck (folk_manes.to_the_nape): that part of the skin, as a field

    def field_grid(self, low, high, cell: float) -> tuple:
        low, high = np.asarray(low, dtype=float), np.asarray(high, dtype=float)
        n = np.ceil((high - low) / cell).astype(int) + 1
        axes = [low[i] + cell * np.arange(n[i]) for i in range(3)]
        grid = np.full(n, 0.05)
        # The cap, only near the skull.
        step = 1 if self.short else 3
        g = np.stack(np.meshgrid(*[a[::step] for a in axes], indexing="ij"), -1).reshape(-1, 3)
        from scipy.ndimage import zoom
        coarse = self.cap(g).reshape([len(a[::step]) for a in axes])
        from scipy.interpolate import RegularGridInterpolator
        look = RegularGridInterpolator([a[::step] for a in axes], coarse, bounds_error=False, fill_value=0.05)
        for i in range(0, n[0], 24):
            part = np.stack(np.meshgrid(axes[0][i:i + 24], axes[1], axes[2], indexing="ij"), -1)
            grid[i:i + 24] = look(part.reshape(-1, 3)).reshape(part.shape[:3])
        for lock in self.locks:
            pad = lock.reach() + 2.5 * cell
            a = np.maximum(np.floor((lock.at.min(0) - pad - low) / cell).astype(int), 0)
            b = np.minimum(np.ceil((lock.at.max(0) + pad - low) / cell).astype(int) + 1, n)
            part = np.stack(np.meshgrid(*[axes[k][a[k]:b[k]] for k in range(3)], indexing="ij"), -1)
            d = lock.near(part.reshape(-1, 3))[0].reshape(part.shape[:3])
            where = tuple(slice(a[k], b[k]) for k in range(3))
            grid[where] = join(grid[where], d, self.melt)
        return self.filled(grid, cell), low

    def filled(self, grid: np.ndarray, cell: float, wide: float = 0.0095, deep: float = 0.0042) -> np.ndarray:
        """The slits between locks filled up to `deep` under their faces (those narrower than twice `wide`): no eye looks through
        the hair, and the locks keep their edges."""
        from scipy.ndimage import distance_transform_edt
        out = distance_transform_edt(grid > 0.0) * cell
        closed = wide - distance_transform_edt(out < wide) * cell
        return np.minimum(grid, closed + deep)

    def build(self, triangles: int, low=(None, -0.27, None), high=(None, 0.17, None), cell: float = 0.0022) -> Piece:
        from skimage.measure import marching_cubes
        side, top = self.reaches
        grid, low = self.field_grid((-side, low[1], self.low), (side, high[1], top), cell)
        points, faces, normals, _ = marching_cubes(grid, 0.0, spacing=(cell,) * 3)
        points = points + low
        a, b, c = (points[faces[:, i]] for i in range(3))
        from folk_mesh import smooth_normals
        n = smooth_normals(points, faces)
        if (np.cross(b - a, c - a) * (points[faces].mean(1) - vec(0, -0.01, 0))).sum() < 0.0:
            faces, n = faces[:, ::-1].copy(), -n
        # What lies inside the head is never seen.
        inside = self.face.skull(points) < -0.0015
        if self.nape is not None:
            inside |= self.nape(points) < -0.0015
        keep = ~inside[faces].all(1)
        used = np.unique(faces[keep])
        new = np.full(len(points), -1)
        new[used] = np.arange(len(used))
        points, faces, n = points[used], new[faces[keep]], n[used]
        # The hollows between the locks and the cap are never seen: what no ray leaves goes.
        low_p, low_f = thinned(points, faces, int(triangles * 1.9))
        low_f = low_f[seen(low_p, low_f, self.rays)]
        low_f = whole(low_p, low_f)
        used = np.unique(low_f)
        new = np.full(len(low_p), -1)
        new[used] = np.arange(len(used))
        low_p, low_f = thinned(low_p[used], new[low_f], triangles)
        from scipy.spatial import cKDTree
        from folk_mesh import smooth_normals as turn
        _, near = cKDTree(np.concatenate([points, n * 0.006], 1)).query(np.concatenate([low_p, turn(low_p, low_f) * 0.006], 1))
        piece = Piece("hair", low_p, low_f, None, "hair", None, 1.25, "hair")
        # Soft light over the whole shape, with the locks' own turn in it.
        ball = unit(low_p - vec(0, -0.02, -0.02))
        piece.normals = unit(n[near] * 0.75 + ball * 0.25)
        piece.high = (points, faces, n, unit(n * 0.6 + unit(points - vec(0, -0.02, -0.02)) * 0.4))
        return piece

    def over(self, p: np.ndarray):
        """Every lock near the points: (its number, which points, their distance to it, how far across and along it, its strands' way)."""
        for i, lock in enumerate(self.locks):
            pad = lock.reach() + 0.004
            mask = np.nonzero(((p > lock.at.min(0) - pad) & (p < lock.at.max(0) + pad)).all(1))[0]
            for part in np.array_split(mask, max(1, len(mask) // 60000)) if len(mask) else []:
                d, s, t, _n = lock.near(p[part])
                on = d < 0.004
                k = np.clip((t[on] * (SAMPLES - 1)).round().astype(int), 0, SAMPLES - 1)
                yield i, part[on], d[on], s[on], t[on], lock.way[k]

    def where(self, p: np.ndarray) -> tuple:
        """For each point the number of the lock it lies on, how far across and along it, and the way its strands run."""
        best = np.full(len(p), 1.0)
        which = np.full(len(p), -1)
        across, along, way = np.zeros(len(p)), np.zeros(len(p)), np.zeros((len(p), 3))
        for i, lock in enumerate(self.locks):
            pad = lock.reach() + 0.004
            mask = np.nonzero(((p > lock.at.min(0) - pad) & (p < lock.at.max(0) + pad)).all(1))[0]
            if len(mask) == 0:
                continue
            for part in np.array_split(mask, max(1, len(mask) // 60000)):
                d, s, t, _n = lock.near(p[part])
                on = d < best[part]
                idx = part[on]
                best[idx], which[idx], across[idx], along[idx] = d[on], i, s[on], t[on]
                k = np.clip((t[on] * (SAMPLES - 1)).round().astype(int), 0, SAMPLES - 1)
                way[idx] = lock.way[k]
        return which, across, along, way, best


# ---------------------------------------------------------------- laying locks

class Scalp:
    """Places on the head by angles: `turn` round it (0 the nose, 90 the right ear, 180 behind), `up` (90 the crown), and how far off it."""

    def __init__(self, face: Face) -> None:
        self.face = face

    def at(self, turn: float, up: float, off: float = 0.0) -> np.ndarray:
        a, b = math.radians(turn), math.radians(up)
        way = vec(math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))
        centre = vec(0.0, -0.012, 0.012)
        p = sdf.march(self.face.skull, (centre + way * 0.2)[None], -way[None], 0.199)[0]
        return p + sdf.gradient(self.face.skull, p[None])[0] * off

    def path(self, spots: list) -> np.ndarray:
        return np.array([self.at(*s) for s in spots])


def hairline(p: np.ndarray, front: float = 0.066, temple: float = 0.034, burn: float = -0.022, nape: float = -0.070) -> np.ndarray:
    """How high the hair starts at each point's turn round the head."""
    turn = np.degrees(np.abs(np.arctan2(p[:, 0], p[:, 1] + 0.012)))
    return np.interp(turn, [0, 30, 50, 62, 74, 84, 90, 104, 122, 148, 180], [front, front * 0.97, temple + 0.010, temple - 0.014, burn, burn + 0.006, 0.018, 0.012, -0.030, nape * 0.93, nape])


def cap_of(face: Face, thick: float = 0.0065, crown: float = 0.0, **line):
    def cap(p: np.ndarray) -> np.ndarray:
        # It grows out of the skin at the hairline, a little uneven, and is full a finger's width above it.
        turn = np.arctan2(p[:, 0], p[:, 1] + 0.012)
        above = p[:, 2] - hairline(p, **line) + 0.0022 * np.sin(turn * 17.0) + 0.0015 * np.sin(turn * 41.0 + 1.0)
        return face.skull(p) - (thick + 0.004) * ease(above / 0.016) - crown * ease((p[:, 2] - 0.062) / 0.050) + 0.004
    return cap


def tousled(face: Face, seed: int = 4) -> Hair:
    """A boy's thick, wind-blown hair: short sides, a full top swept up and over to one side, a few ends on the brow."""
    s = Scalp(face)
    dice = np.random.default_rng(seed)
    r = lambda a, b: float(dice.uniform(a, b))
    locks = []
    # The sides and the back: short, lying down, in three layers, the upper over the lower.
    for up0, up1, off, count, wide in ((4, -26, 0.0085, 11, 0.0185), (24, -6, 0.0120, 12, 0.0200), (44, 10, 0.0165, 12, 0.0220)):
        for k in range(count):
            turn = 78.0 + (282.0 - 78.0) * k / (count - 1) + r(-4, 4)
            side = min(abs(turn - 180.0) / 100.0, 1.0)
            low = up1 + (24.0 if up0 == 2 and side > 0.72 else 0.0) + r(-4, 4)
            drift = r(-7, 7) + (-6.0 if turn < 180 else 6.0) * side
            locks.append(Lock(s.path([(turn, up0 + 10, off * 0.6), (turn + drift * 0.4, (up0 + low) / 2 + 3, off * 1.15), (turn + drift, low, off * 0.55 + 0.003)]), wide * r(0.92, 1.1), 0.0062, root=0.85, full=0.42, tip=0.14))
    for side in (1.0, -1.0):  # in front of the ears
        locks.append(Lock(s.path([(side * 66, 24, 0.008), (side * 71, 6, 0.0085), (side * 74, -14, 0.0035)]), 0.0105, 0.0050, root=0.9, full=0.3, tip=0.12))
    # The crown's whorl, back a little to his right: locks fan out of it.
    for k in range(8):
        turn = 110.0 + 160.0 * k / 7.0
        locks.append(Lock(s.path([(turn * 0.5 + 90, 76, 0.014), (turn, 60, 0.0270 + r(-0.002, 0.003)), (turn + r(-8, 8), 34, 0.0200)]), 0.0205 * r(0.9, 1.1), 0.0100, root=0.6, full=0.45, tip=0.12))
    # The top: rows from the back to the front, swept forward and over to his left (-x), rising at the front.
    rows = (
        # start turn, up; how high it lifts; end turn, up, off; width
        ((150, 72), 0.036, (-60, 48), 0.026, 0.0215), ((110, 66), 0.034, (-28, 52), 0.034, 0.0220), ((82, 58), 0.032, (4, 54), 0.036, 0.0215),
        ((66, 50), 0.029, (22, 50), 0.030, 0.0190), ((60, 40), 0.024, (38, 38), 0.020, 0.0165),
        ((-150, 70), 0.034, (-72, 34), 0.022, 0.0200), ((-110, 72), 0.036, (-50, 38), 0.027, 0.0205), ((170, 80), 0.040, (-40, 60), 0.036, 0.0215),
        ((60, 74), 0.042, (-22, 44), 0.030, 0.0210), ((44, 64), 0.041, (-6, 44), 0.027, 0.0200), ((34, 56), 0.036, (10, 42), 0.022, 0.0180),
    )
    for (t0, u0), lift, (t1, u1), off, wide in rows:
        a, b = s.at(t0, u0, 0.012), s.at(t1, u1, off)
        mid = unit((a + b)[None] * 0.5 - vec(0, -0.012, 0.012))[0]
        top = sdf.march(face.skull, (vec(0, -0.012, 0.012) + mid * 0.2)[None], -mid[None], 0.199)[0] + mid * lift
        locks.append(Lock([a, a * 0.45 + top * 0.55 + mid * 0.006, top, top * 0.38 + b * 0.62 + mid * 0.008, b], wide, 0.0125, root=0.55, full=0.50, tip=0.14))
    # Under them, from the brow's edge up.
    for k in range(12):
        turn = -42.0 + 84.0 * k / 11.0 + r(-2, 2)
        low = 27.0 - abs(turn) * 0.04 + r(-1.5, 1.5)
        locks.append(Lock(s.path([(turn, low - 1, -0.0110), (turn - 2, low + 3, 0.0034), (turn - 7, low + 14, 0.0098), (turn - 13, 54, 0.0115), (turn - 18, 62, 0.0090)]), 0.0155 * r(0.9, 1.15), 0.0060, root=0.70, full=0.45, tip=0.5))
    # The front: ends that spring up from the hairline and fall over, and the three on the brow.
    for t0, u0, ways in ((30, 50, ((22, 46, 0.026), (8, 38, 0.032), (0, 25, 0.0195))), (14, 54, ((8, 49, 0.032), (-8, 40, 0.036), (-18, 23, 0.0215))), (-4, 56, ((-10, 50, 0.034), (-26, 39, 0.036), (-37, 21, 0.0200))),
                         (-24, 54, ((-30, 48, 0.031), (-46, 35, 0.031), (-57, 16, 0.0165))), (40, 44, ((40, 40, 0.022), (35, 32, 0.026), (29, 20, 0.0165)))):
        locks.append(Lock([s.at(t0, u0, 0.008)] + [s.at(*w) for w in ways], 0.0170, 0.0092, root=0.65, full=0.45, tip=0.08))
    # A few loose ends that break the outline.
    for t0, u0, t1, u1, off in ((140, 74, 118, 60, 0.041), (-120, 76, -96, 56, 0.038), (178, 66, 196, 44, 0.039), (70, 62, 62, 44, 0.043), (-70, 66, -78, 44, 0.040), (20, 72, -4, 60, 0.047), (-40, 72, -58, 58, 0.043)):
        a, b = s.at(t0, u0, 0.018), s.at(t1, u1, off)
        locks.append(Lock([a, (a + b) / 2 + unit((a + b)[None])[0] * 0.012, b], 0.0120, 0.0070, root=0.8, full=0.35, tip=0.05))
    return Hair(face, locks, cap_of(face, 0.0090, 0.012))


TIE = vec(0.0, -0.1290, 0.0700)
"""Where a ponytail is tied."""


def ponytail(face: Face, seed: int = 2) -> Hair:
    """A girl's long hair, drawn back into a high, full ponytail, with a side parting, a swept fringe and two loose
    strands that frame the face."""
    s = Scalp(face)
    dice = np.random.default_rng(seed)
    r = lambda a, b: float(dice.uniform(a, b))
    locks = []
    tie = TIE
    from folk_styles import under_fringe
    locks += under_fringe(s, r)
    # Drawn back to the tie from all round the hairline.
    starts = [(24, 50), (40, 44), (54, 33), (66, 20), (80, 10), (98, 6), (116, -4), (134, -17), (152, -27), (170, -32),
              (-170, -32), (-152, -27), (-134, -17), (-116, -4), (-98, 6), (-80, 10), (-66, 20), (-54, 33), (-42, 43), (-30, 49)]
    for i, (turn, up) in enumerate(starts):
        a = s.at(turn, up, 0.004)
        end_way = unit((a - tie)[None])[0]
        b = tie + end_way * 0.010 + vec(0, -0.004, 0)
        mids = []
        for k in (0.30, 0.62):
            m = a * (1 - k) + b * k
            w = unit((m - vec(0, -0.012, 0.012))[None])[0]
            on = sdf.march(face.skull, (vec(0, -0.012, 0.012) + w * 0.2)[None], -w[None], 0.199)[0]
            mids.append(on + w * (0.0125 + 0.0050 * math.sin(k * math.pi) + r(-0.0010, 0.0012)))
        locks.append(Lock([a, *mids, b], 0.0205 * r(0.92, 1.08), 0.0085, root=0.65, full=0.40, tip=0.50))
    # Over the top, from the parting back.
    for turn, up in ((14, 58), (0, 62), (-14, 60), (30, 62), (-32, 62)):
        a = s.at(turn, up, 0.006)
        b = tie + vec(turn * 0.0002, 0.006, 0.008)
        m1, m2 = s.at(turn * 1.4, 82, 0.0190), s.at(180 - turn * 0.6, 68, 0.0165)
        locks.append(Lock([a, m1, m2, b], 0.0220, 0.0100, root=0.7, full=0.42, tip=0.30))
    # The fringe: from a parting over her right eye, sweeping across the brow to her left and down before the ear; a shorter part to her right.
    part = (17, 57)
    for k, (w1, w2, w3, wide) in enumerate((
            ((4, 50, 0.0220), (-26, 36, 0.0215), (-60, 13, 0.0135), 0.0180), ((-4, 53, 0.0250), (-36, 40, 0.0235), (-68, 14, 0.0150), 0.0185), ((-10, 57, 0.0250), (-44, 46, 0.0235), (-76, 22, 0.0160), 0.0180),
            ((8, 46, 0.0185), (-14, 34, 0.0180), (-44, 19, 0.0120), 0.0150), ((26, 50, 0.0210), (44, 36, 0.0205), (62, 14, 0.0130), 0.0170), ((30, 56, 0.0220), (54, 44, 0.0215), (74, 20, 0.0150), 0.0170))):
        locks.append(Lock([s.at(part[0] - 2 * k, part[1] + k, 0.010), s.at(*w1), s.at(*w2), s.at(*w3)], wide, 0.0092, root=0.55, full=0.48, tip=0.07))
    # Two loose strands down the cheeks, curling in at the end.
    for side, long in ((-1.0, 1.0), (1.0, 0.86)):
        a = s.at(side * 58, 30, 0.012)
        locks.append(Lock([a, vec(side * 0.1080, 0.050, 0.002), vec(side * 0.1125, 0.046, -0.046 * long), vec(side * 0.1050, 0.050, -0.088 * long), vec(side * 0.0930, 0.062, -0.116 * long)],
                          0.0112, 0.0066, out=vec(side, 0.45, 0.0), root=0.55, full=0.42, tip=0.05))
        locks.append(Lock([s.at(side * 64, 26, 0.011), vec(side * 0.1130, 0.030, -0.002), vec(side * 0.1160, 0.024, -0.040 * long), vec(side * 0.1110, 0.024, -0.074 * long)],
                          0.0085, 0.0052, out=vec(side, 0.2, 0.0), root=0.6, full=0.4, tip=0.05))
    # The bundle that goes through the tie.
    locks.append(Lock([tie + vec(0, 0.030, 0.000), tie + vec(0, 0.004, 0.002), tie + vec(0, -0.024, 0.004), tie + vec(0, -0.050, -0.006)], 0.0235, 0.0225, out=vec(0, 0.2, 1.0), root=0.9, full=0.3, tip=0.75, bones="tail"))
    # The tail: full locks that spring up from the tie, fall and swing out at their ends.
    ways = [(0.0, 1.0, 0.0), (0.55, 0.92, 0.1), (-0.55, 0.92, 0.1), (1.0, 0.55, 0.0), (-1.0, 0.55, 0.0), (0.9, -0.05, -0.1), (-0.9, -0.05, -0.1), (0.45, -0.5, -0.2), (-0.45, -0.5, -0.2), (0.0, -0.7, -0.2), (0.3, 0.35, 0.4), (-0.3, 0.35, 0.4)]
    for i, (x, o, _z) in enumerate(ways):
        long = r(0.92, 1.08) * (1.0 if o > 0.3 else 0.86)
        wave = r(-0.010, 0.010)
        base = tie + vec(x * 0.004, 0.016, o * 0.003)
        locks.append(Lock([base, tie + vec(x * 0.014, -0.012, 0.002 + o * 0.010), tie + vec(x * 0.028, -0.040 - 0.010 * max(o, 0), 0.006 + 0.020 * max(o, -0.2)), tie + vec(x * 0.040 + wave, -0.062 - 0.020 * o, -0.030 + 0.012 * o),
                           tie + vec(x * 0.042 - wave, -0.066 - 0.022 * o, -0.105 * long), tie + vec(x * 0.032 + wave, -0.052 - 0.016 * o, -0.175 * long), tie + vec(x * 0.018 + 1.3 * wave, -0.058 - 0.010 * o, -0.235 * long)],
                          0.0225, 0.0135, out=vec(x * 0.8, -0.6 * o - 0.25, 0.12), root=0.26, full=0.44, tip=0.05, bones="tail"))
    hair = Hair(face, locks, cap_of(face, 0.0070))
    hair.tied = True
    hair.tails = {"tail": [TIE + vec(0, -0.020, 0.004), TIE + vec(0, -0.066, -0.050), TIE + vec(0, -0.066, -0.140), TIE + vec(0, -0.056, -0.235)]}
    return hair


def scrunchie(region: str = "extra") -> Piece:
    """The ruffled band round the tie."""
    from folk_body import lofted
    n, m = 30, 9
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    axis = unit(vec(0, -1.0, 0.35))
    u = vec(1.0, 0, 0)
    v = np.cross(axis, u)
    ruffle = 1.0 + 0.16 * np.sin(a * 9.0) + 0.06 * np.sin(a * 4.0 + 1.0)
    rows = []
    for b in np.linspace(0, 2 * math.pi, m):
        r = 0.0225 + 0.0098 * ruffle * (1.0 + np.cos(b)) * 0.75
        h = 0.0118 * np.sin(b) * ruffle
        rows.append(TIE + vec(0, -0.0085, 0.003) + (np.cos(a) * r)[:, None] * u + (np.sin(a) * r)[:, None] * v + h[:, None] * axis)
    piece = lofted("scrunchie", np.array(rows), None, region, None, 1.0, "scrunchie")
    middle = TIE + vec(0, -0.0085, 0.003)
    rel = piece.points - middle
    rel = rel - (rel @ axis)[:, None] * axis
    ring = unit(rel) * 0.031
    if ((rel - ring) * piece.normals).sum() < 0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    return piece
