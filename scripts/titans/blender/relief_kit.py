"""Real relief for a titan's skin: shapes too fine for the game's mesh (locks of fur, folds, plates, the edges of
muscles), worked out on a dense copy of the finished body and baked from it into the normal map, the crease shade and
the lighter ridges (titan_kit.bake_body(..., relief=...)). It costs no triangles in the game. Paint alone reads as
print on clay: the light has nothing to catch.

A relief is a function (co, n) -> heights: numpy arrays of the dense copy's points and normals (n x 3, metres, front
faces -Y, +X the titan's own left) in, how far each point moves out of (+) or into (-) the skin in metres out. Each
maker below gives one; `where` keeps it to a part of the body: a function (co, n) -> 0 to 1 for arrays, or by_point(fn)
for one written for a single point, as a builder's masks are (a bare one raises). fur_clumps looks at the body when it is made:
make it after everything that moves the skin. Keep it 0 on the face, noses, pads and soles, and under
hard parts. together(a, b, ...) adds several up.

    fur = rk.fur_clumps(body, length=0.09, width=0.042, depth=0.007, where=rk.by_point(coat))
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.5, top=0.08, relief=fur)
"""

import math

import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree


def ease(lo: float, hi: float, x):
    """Smoothstep from lo to hi (either way round), for arrays."""
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def by_point(fn):
    """`fn(co, n)` for one Vector at a time, made into one for arrays."""
    def many(co: np.ndarray, n: np.ndarray) -> np.ndarray:
        return np.array([fn(Vector(p), Vector(q)) for p, q in zip(co, n)], dtype=float)
    return many


def together(*reliefs):
    """Several reliefs, one on top of the other. Paint in the grooves (sh.groove) follows the fine ones, not a muscle's swell."""
    def pile(parts):
        return lambda co, n: sum(relief(co, n) for relief in parts)
    out = pile(reliefs)
    out.fine = pile([getattr(relief, "fine", relief) for relief in reliefs if not getattr(relief, "broad", False)] or reliefs)
    out.broad = bool(reliefs) and all(getattr(relief, "broad", False) for relief in reliefs)  # muscles grouped first are still muscles
    return out


def _where(where, co: np.ndarray, n: np.ndarray) -> np.ndarray:
    return np.ones(len(co)) if where is None else np.clip(where(co, n), 0.0, 1.0)


def _hash(cell: np.ndarray, salt: float) -> np.ndarray:
    return np.modf(np.abs(np.sin(cell @ np.array([127.1, 311.7, 74.7]) + salt * 17.3) * 43758.5453))[0]


def noise(p: np.ndarray, salt: float = 0.0) -> np.ndarray:
    """Soft noise, 0 to 1, about one hill a unit of `p`."""
    cell = np.floor(p)
    f = p - cell
    f = f * f * (3.0 - 2.0 * f)
    out = np.zeros(len(p))
    for i in range(8):
        corner = np.array([i & 1, i >> 1 & 1, i >> 2 & 1], dtype=float)
        out += np.prod(np.where(corner > 0, f, 1.0 - f), axis=1) * _hash(cell + corner, salt)
    return out


def combed(co: Vector, n: Vector) -> Vector:
    """The way a coat lies: back along the top, back and down the sides, down the legs and the chest."""
    top = max(0.0, n.z)
    return Vector((0.0, 0.35 + 0.65 * top, -1.0 + 0.8 * top))


def _seeds(body, spacing: float, seed: int) -> list:
    """Points spread evenly over the skin, no two nearer than about `spacing`: [(point, normal)]."""
    rng = np.random.default_rng(seed)
    me = body.data
    me.calc_loop_triangles()
    corners = np.array([[me.vertices[i].co for i in t.vertices] for t in me.loop_triangles])
    normals = np.array([t.normal for t in me.loop_triangles])
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    count = int(area.sum() / 2 / spacing ** 2 * 8)
    which = rng.choice(len(corners), size=count, p=area / area.sum())
    a, b = np.sqrt(rng.random(count)), rng.random(count)
    at = corners[which, 0] * (1 - a)[:, None] + corners[which, 1] * (a * (1 - b))[:, None] + corners[which, 2] * (a * b)[:, None]
    grid: dict = {}
    kept = []
    for p, n in zip(at, normals[which]):
        cell = tuple(np.floor(p / spacing).astype(int))
        near = (q for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)
                for q, _ in grid.get((cell[0] + dx, cell[1] + dy, cell[2] + dz), ()))
        if all(((p - q) ** 2).sum() > spacing ** 2 for q in near):
            grid.setdefault(cell, []).append((p, n))
            kept.append((Vector(p), Vector(n)))
    return kept


def fur_clumps(body, *, length: float = 0.085, width: float = 0.04, depth: float = 0.006, where=None, comb=combed,
               strands: float = 0.3, seed: int = 1):
    """A coat of overlapping pointed locks, `length` by `width` metres, each thick in its middle, its tip lying over the
    root of the next, combed the way comb(co, n) points. `strands` (0 to 1) is how deep the finer strands in a lock are.
    A small titan wants few and big ones (a sixth of its height long): many small ones read as scales."""
    locks = []
    tree_points = []
    rng = np.random.default_rng(seed + 100)
    for p, n in _seeds(body, width * 0.62, seed):
        way = comb(p, n)
        way = way - n * way.dot(n)
        if way.length < 1e-4:
            continue
        way.normalize()
        turn = rng.normal(0.0, 0.2)
        across = n.cross(way)
        way = (way * math.cos(turn) + across * math.sin(turn)).normalized()
        size = 0.78 + 0.44 * rng.random()
        locks.append((*p, *way, *n.cross(way), *n, length * size, width * (0.85 + 0.3 * rng.random()), rng.random()))
        tree_points.append(p + way * (length * size * 0.45))
    lock = np.array(locks)
    tree = KDTree(len(tree_points))
    for i, p in enumerate(tree_points):
        tree.insert(p, i)
    tree.balance()

    def relief(co: np.ndarray, n: np.ndarray) -> np.ndarray:
        share = _where(where, co, n)
        out = np.zeros(len(co))
        there = np.nonzero(share > 0.004)[0]
        if not len(there):
            return out
        many = min(14, len(tree_points))
        near = np.array([[i for _, i, _ in tree.find_n(p, many)] for p in co[there]])
        at, face = co[there], n[there]
        best = np.zeros(len(there))
        for j in range(many):
            one = lock[near[:, j]]
            off = at - one[:, 0:3]
            v = (off * one[:, 3:6]).sum(1) / one[:, 12]
            bend = 0.35 * (one[:, 14] - 0.5) * v * v
            u = (off * one[:, 6:9]).sum(1) / (one[:, 13] * 0.5) - bend
            half = np.clip(1.0 - v, 0.0, 1.0) ** 0.62 * ease(-0.12, 0.3, v)  # full near the root, a long point
            inside = 1.0 - np.abs(u) / np.maximum(half, 1e-3)
            ridge = ease(0.0, 0.55, inside) * (inside > 0) * (v > -0.12) * (v < 1.0)
            fine = 0.5 + 0.5 * np.cos(u * 7.0 + 6.0 * one[:, 14] + v * 1.5)
            over = 0.18 + 0.82 * ease(0.0, 0.8, v)  # flat, thin at its root, its tip lying over the next one's: a tuft and not a cord
            h = ridge * over * (1.0 - strands * 0.4 * fine) * ((face * one[:, 9:12]).sum(1) > 0.2)
            best = np.maximum(best, h) + 0.12 * np.minimum(best, h)
        out[there] = (np.minimum(best, 1.1) - 0.45) * depth * share[there]
        return out
    return relief


def plates(size: float = 0.12, *, gap: float = 0.1, depth: float = 0.008, where=None, flat: float = 0.7, tilt: float = 0.35,
           stretch: tuple = (1.0, 1.0, 1.0), seed: int = 1, lap: float = 0.0):
    """Rock, scales or bark: cells about `size` metres across with a rounded groove (`gap`, a share of the cell) between
    them, each a flat-topped (`flat` 1) or domed (0) plate tipped its own way (`tilt`: chipped rock 1, scales 0.1), so
    each catches the light a little differently. Paint what lies in the grooves (lava, moss) with sh.groove().
    `lap` (0 to 1) lifts every plate's back lower edge, so scales lie over the next ones like roof tiles."""
    def relief(co: np.ndarray, n: np.ndarray) -> np.ndarray:
        share = _where(where, co, n)
        p = co * np.array(stretch) / size + (np.stack([noise(co / size * 1.3, seed + i) for i in range(3)], 1) - 0.5) * 0.5
        cell = np.floor(p)
        first, second = np.full(len(p), 9.0), np.full(len(p), 9.0)
        lean, back = np.zeros(len(p)), np.zeros(len(p))
        for i in range(27):
            c = cell + np.array([i % 3 - 1, i // 3 % 3 - 1, i // 9 - 1])
            spot = c + 0.12 + 0.76 * np.stack([_hash(c, seed + 3 * a) for a in (1, 2, 3)], 1)
            off = p - spot
            d = np.sqrt((off ** 2).sum(1))
            slope = (off * (np.stack([_hash(c, seed + 5 * a) for a in (1, 2, 3)], 1) - 0.5)).sum(1)
            nearer = d < first
            second = np.where(nearer, first, np.minimum(second, d))
            lean = np.where(nearer, slope, lean)
            back = np.where(nearer, off[:, 1] * 0.8 - off[:, 2] * 0.6, back)  # towards the tail and down
            first = np.where(nearer, d, first)
        rim = ease(0.0, gap * 2.0, second - first)
        dome = np.clip(1.0 - first * first, 0.0, 1.0)
        # Tipped a little, never so far that a plate's low side sinks to the groove's floor: sh.groove() would take it for one.
        top = np.clip(flat + (1.0 - flat) * dome + tilt * np.clip(lean * 1.5, -0.4, 0.4) + lap * np.clip(back, -0.5, 0.5), 0.45, 1.6)
        return (rim * top - 0.75) * depth * share
    return relief


def folds(lines: list, *, width: float = 0.02, depth: float = 0.006, where=None, lip: float = 0.5):
    """Creases pressed along `lines` (each a list of points near the skin): under a chin, at an elbow, between toes,
    round the edge of a muscle. `width` metres wide, the skin swelling a little on both sides (`lip`)."""
    pieces = [(np.array(a, dtype=float), np.array(b, dtype=float)) for line in lines for a, b in zip(line, line[1:])]

    def relief(co: np.ndarray, n: np.ndarray) -> np.ndarray:
        far = np.full(len(co), 9.0)
        for a, b in pieces:
            t = np.clip(((co - a) @ (b - a)) / max(((b - a) ** 2).sum(), 1e-9), 0.0, 1.0)
            far = np.minimum(far, np.linalg.norm(co - a - t[:, None] * (b - a), axis=1))
        x = far / width
        return (-np.exp(-(x * 1.6) ** 2) + lip * np.exp(-((x - 1.5) * 1.5) ** 2)) * depth * _where(where, co, n)
    return relief


def muscle(swells: list, *, depth: float = 0.012, crease: float = 0.45, where=None):
    """Muscles and bones under the skin: each swell (centre, half sizes, turn in degrees about x, y, z) pushes the skin
    out by `depth` in its middle and leaves a soft crease (`crease`, a share of it) round its edge: a shoulder, a
    thigh, a cheek, a brow, a rib cage."""
    from mathutils import Euler
    turned = []
    for swell in swells:
        turn = Euler([math.radians(a) for a in (swell[2] if len(swell) > 2 else (0, 0, 0))]).to_matrix()
        turned.append((np.array(swell[0], dtype=float), np.array(turn) / np.array(swell[1], dtype=float)))

    def relief(co: np.ndarray, n: np.ndarray) -> np.ndarray:
        out, rim = np.zeros(len(co)), np.zeros(len(co))
        for centre, axes in turned:
            r = np.linalg.norm((co - centre) @ axes, axis=1)
            out = np.maximum(out, ease(1.0, 0.2, r))
            rim = np.maximum(rim, np.exp(-((r - 1.08) / 0.13) ** 2))
        return (out - crease * rim * ease(0.5, 0.1, out)) * depth * _where(where, co, n)  # no crease across a neighbour's middle
    relief.broad = True
    return relief
