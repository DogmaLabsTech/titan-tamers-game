"""The townsfolk's heads (build_folk.py): a sculpted face with real eyelids over round eyes, a small nose, soft lips that
part to teeth and a tongue, ears and a neck. The shape is a distance field (folk_sdf.py); the mesh is laid over it from
points set by hand round the eyes and the mouth, so that lids and lips fold where they should.

Everything here is measured from the head's middle (HEAD); the finished pieces are moved there.
"""

import math

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import folk_sdf as sdf
from folk_mesh import Piece
from folk_sdf import bump, capsule, cut, ease, ellipsoid, join, unit, vec

HEAD = np.array([0.0, 0.010, 1.425])
"""The head's middle, standing: the crown is 0.135 over it, the chin 0.128 under it."""
NECK_AT = -0.136
"""Where the head's skin goes over into the neck's, under HEAD."""


class Face:
    """One face's own measures (metres from the head's middle)."""

    def __init__(self, **own) -> None:
        self.eye = (0.0435, -0.0120)  # the middle of the right eye: across, up
        self.eye_wide, self.eye_up, self.eye_low = 0.0262, 0.0196, 0.0156  # half its width, how far the lids stand from its middle
        self.eye_tilt = 0.0022  # how much higher its outer corner is
        self.ball = 0.0345  # the eyeball's radius
        self.ball_at = 0.0700  # its middle, forward
        self.cheeks, self.jaw, self.chin = 1.0, 1.0, 1.0
        self.short = 0.0  # how much higher (m) the chin and the jaw sit
        self.nose, self.nose_up = 1.0, 0.0
        self.lips = 1.0
        self.mouth_wide, self.smile = 0.0245, 0.0066
        self.mouth_at = -0.0725
        self.lash, self.wing = 1.0, 1.0
        self.brow_thick, self.brow_arch, self.brow_at, self.brow_tilt = 1.0, 1.0, 0.0, 0.0  # tilt: how much higher (m) the outer end is
        self.iris = ("6b4226", "c98f4e", "2c170d")  # its ring, its light lower half, its dark
        self.freckles, self.blush = 0.0, 1.0
        self.lines, self.stubble, self.rouge = 0.0, 0.0, 0.0  # an older face's lines; a shaved beard's shade; colour on the lips
        self.hollow = (1.28, 0.0060)  # the dark behind the lips: how much wider than they, how far (m) its sides lie back
        self.whiskers = 0.0  # a short beard's painted hairs (folk_keeper.whiskers)
        self.neck_at, self.close, self.egg = NECK_AT, 1.0, 1.0  # where the head's skin ends; how far apart its points lie; how much it takes its light like an egg
        self.under = (1.16, 1.36)  # the loops round the neck's on the head, each so many times as wide
        self.iris_big, self.glints = 0.0, 2  # the iris's radius (0: as the lids stand open); the lights in the eye
        for name, value in own.items():
            assert hasattr(self, name), name
            setattr(self, name, value)

    # ------------------------------------------------ the shape

    def skull(self, p: np.ndarray) -> np.ndarray:
        """The head without its small features: what hair and lids are laid on."""
        q = p.copy()
        q[:, 0] = np.abs(q[:, 0])
        d = ellipsoid(q, (0.0, -0.014, 0.030), (0.1010, 0.1160, 0.1060))
        d = join(d, ellipsoid(q, (0.0, 0.014, -0.030), (0.0880 * (0.6 + 0.4 * self.cheeks), 0.0850, 0.0860)), 0.040)
        d = join(d, ellipsoid(q, (0.0, 0.054, -0.0930 - 0.002 * self.chin + self.short), (0.0290 * self.jaw, 0.0320, 0.0270)), 0.050)
        d = join(d, ellipsoid(q, (0.0440 * self.jaw, 0.012, -0.0680 + 0.8 * self.short), (0.0260, 0.0400, 0.0260)), 0.045)  # the jaw's corner, soft
        d = join(d, ellipsoid(q, (0.0480, 0.0590, -0.0520), (0.0335 * self.cheeks, 0.0330 * self.cheeks, 0.0290)), 0.030)  # the cheek's apple
        return d

    def field(self, p: np.ndarray) -> np.ndarray:
        q = p.copy()
        q[:, 0] = np.abs(q[:, 0])
        ex, ez = self.eye
        d = self.skull(p)
        d = cut(d, ellipsoid(q, (ex - 0.001, 0.1230, ez + 0.0010), (0.0300, 0.0230, 0.0215)), 0.030)  # the eye's hollow
        d = join(d, ellipsoid(q, (0.034, 0.0890, ez + 0.0370), (0.0330, 0.0120, 0.0095)), 0.028)  # the brow's ridge
        # The lids lie over the ball.
        lid = sdf.length(q - vec(ex, self.ball_at, ez)) - (self.ball + 0.0014)
        d = join(d, np.maximum(lid, np.abs(q[:, 2] - ez) - 0.030), 0.009)
        # The nose: a bridge that hardly shows, a round tip turned up a little, its two sides.
        n, up = self.nose, self.nose_up
        d = join(d, capsule(q, (0.0, 0.0860, -0.0030), (0.0, 0.1015, -0.0330 + up), 0.0066, 0.0084 * n), 0.020)
        d = join(d, ellipsoid(q, (0.0, 0.1045, -0.0385 + up), (0.0112 * n, 0.0112 * n, 0.0094 * n)), 0.0100)
        d = join(d, ellipsoid(q, (0.0100 * n, 0.0985, -0.0412 + up), (0.0060 * n, 0.0078, 0.0056 * n)), 0.0080)
        d = cut(d, ellipsoid(q, (0.0062 * n, 0.1020, -0.0478 + up), (0.0027, 0.0040, 0.0016)), 0.0045)
        # The mouth: a soft muzzle, the lips' two rolls, the dimple under them, the corners tucked in.
        mz = self.mouth_at
        d = join(d, ellipsoid(q, (0.0, 0.0760, mz + 0.001), (0.0290, 0.0225, 0.0200)), 0.022)
        line = mz + self.smile * (q[:, 0] / self.mouth_wide) ** 2
        w = np.clip(1.0 - (q[:, 0] / (self.mouth_wide * 1.05)) ** 2, 0.0, 1.0)
        full = self.lips
        d = d - 0.0019 * full * w * np.exp(-(((q[:, 2] - line - 0.0036) / 0.0034) ** 2)) * ease((q[:, 1] - 0.05) / 0.03)
        d = d - 0.0027 * full * w ** 1.5 * np.exp(-(((q[:, 2] - line + 0.0044) / 0.0040) ** 2)) * ease((q[:, 1] - 0.05) / 0.03)
        d = d + 0.0016 * bump(q, (0.0, 0.0985, mz - 0.0138), (0.0130, 0.03, 0.0044))
        d = d + 0.0012 * bump(q, (0.0, 0.1000, mz + 0.0150), (0.0032, 0.03, 0.0065))
        d = d + 0.0024 * bump(q, (self.mouth_wide + 0.0024, 0.0900, mz + self.smile), (0.0042, 0.03, 0.0042))
        return d

    def on_front(self, x: np.ndarray, z: np.ndarray, field=None) -> np.ndarray:
        """The skin's points straight ahead of (x, z)."""
        start = np.stack([x, np.full_like(x, 0.17), z], -1)
        return sdf.march(field or self.field, start, np.tile(vec(0.0, -1.0, 0.0), (len(x), 1)), 0.2)

    # ------------------------------------------------ what a face of its own shape gives (folk_keeper_face.py)

    def neck_ring(self, theta: np.ndarray) -> np.ndarray:
        """The head's last loop, all round the neck."""
        return vec(0.0, -0.012, self.neck_at) + np.stack([np.sin(theta), np.cos(theta), np.zeros(NECK_N)], -1) * vec(0.0415, 0.0445, 0.0)

    def ears(self) -> list:
        return ears()

    def lit(self, p: np.ndarray, n: np.ndarray) -> np.ndarray:
        """Which way the skin at p takes the light, where it faces n."""
        return n

    def finished(self, pieces: list) -> list:
        """The head's pieces, with what is their own."""
        return pieces

    # ------------------------------------------------ the eye's opening

    def lids(self, u: np.ndarray) -> tuple:
        """The upper and lower lid's edge at u (-1 the inner corner, 1 the outer), over the eye's middle."""
        lean = self.eye_tilt * u
        top = self.eye_up * np.maximum(0.0, 1.0 - np.abs(u) ** 2.5) ** 0.60 * (1.0 - 0.06 * u) + lean
        low = -self.eye_low * np.maximum(0.0, 1.0 - np.abs(u) ** 2.2) ** 0.68 * (1.0 + 0.08 * u) + lean
        return top, low

    def shut(self, u: np.ndarray) -> np.ndarray:
        """The line the lids meet on, shut."""
        return self.eye_tilt * u - self.eye_low * 0.62 * np.maximum(0.0, 1.0 - np.abs(u) ** 2.0)

    def on_lid(self, x, z, over: float = 0.0014) -> np.ndarray:
        """A point of the lid's round shell (x from the eye's middle outwards, z up from it), measured from the head."""
        r = self.ball + over
        y = np.sqrt(np.maximum(r * r - x * x - z * z, 1e-6))
        return np.stack([self.eye[0] + x, self.ball_at + y, self.eye[1] + z], -1)


# ---------------------------------------------------------------- laying the mesh

MIDDLE = vec(0.0, 0.0, -0.012)
"""Where the head is looked at from when it is laid flat."""


def flat_of(points: np.ndarray) -> np.ndarray:
    """The head laid flat round the nose: how far round it a point is, and which way (radians)."""
    d = unit(points - MIDDLE)
    round_ = np.arccos(np.clip(d[:, 1], -1.0, 1.0))
    way = np.stack([d[:, 0], d[:, 2]], -1)
    return way / np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None] * round_[:, None]


def ways_of(flat: np.ndarray) -> np.ndarray:
    r = np.linalg.norm(flat, axis=1)
    s = np.where(r > 1e-9, np.sin(r) / np.maximum(r, 1e-9), 1.0)
    return np.stack([flat[:, 0] * s, np.cos(r), flat[:, 1] * s], -1)


EYE_N, MOUTH_N, NECK_N = 28, 26, 28
EYE_RINGS = (0.0, 0.0012, 0.0032, 0.0062, 0.0100, 0.0150)
MOUTH_RINGS = (0.0, 0.0013, 0.0034, 0.0066, 0.0110)


def eye_loop(face: Face) -> tuple:
    """The opening's points (x outwards, z up from the eye's middle), its u and whether each is on the upper lid."""
    half = EYE_N // 2
    a = np.linspace(-1.0, 1.0, half + 1)
    u = np.sin(a * math.pi / 2.0) * 0.55 + a * 0.45
    top, low = face.lids(u)
    us = np.concatenate([u, u[1:-1][::-1]])
    z = np.concatenate([top, low[1:-1][::-1]])
    upper = np.concatenate([np.ones(half + 1), np.zeros(half - 1)])
    upper[0] = upper[half] = 0.5
    return us * face.eye_wide, z, us, upper


def rings_round(x, z, offsets, squash: float = 1.0) -> list:
    """Loops round a closed line, each `offset` farther out, rounder with every step."""
    here = np.stack([x, z], -1)
    after, before = np.roll(here, -1, 0), np.roll(here, 1, 0)
    t = after - before
    n = np.stack([t[:, 1], -t[:, 0]], -1)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    middle = here.mean(0)
    if ((here - middle) * n).sum() < 0.0:
        n = -n
    for _ in range(2):
        n = n + 0.5 * (np.roll(n, 1, 0) + np.roll(n, -1, 0))
        n /= np.linalg.norm(n, axis=1)[:, None]
    return [here + n * off * np.array([1.0, squash]) for off in offsets]


def scatter(taken: np.ndarray, seed: int, close: float = 1.0) -> np.ndarray:
    """Points over the rest of the flat head, close together in the face and wide apart behind, none near `taken`; close: how far apart (a share)."""
    dice = np.random.default_rng(seed)
    out = [t for t in taken]
    fresh = []

    def gap(q) -> float:
        r = math.hypot(q[0], q[1])
        near_nose = math.exp(-((q[0] / 0.20) ** 2 + ((q[1] + 0.26) / 0.24) ** 2))
        return (0.088 + 0.16 * float(ease((r - 0.75) / 1.3)) - 0.052 * near_nose) * close

    tries = dice.uniform(-2.75, 2.75, (26000, 2))
    tries = tries[(np.linalg.norm(tries, axis=1) < 2.62) & (tries[:, 0] > -1e-9)]
    # The middle line first, so that the face is the same on both sides.
    line = [np.array([0.0, s]) for s in np.arange(-2.6, 2.61, 0.030)]
    arr = np.array(out)
    for q in line + list(tries):
        g = gap(q)
        if q[0] != 0.0 and q[0] < g * 0.55:
            continue
        if np.min(((arr - q) ** 2).sum(1)) < (g * (0.80 if q[0] != 0.0 else 0.95)) ** 2:
            continue
        more = [q] if q[0] == 0.0 else [q, q * np.array([-1.0, 1.0])]
        arr = np.concatenate([arr, more])
        fresh += more
    return np.array(fresh)


def build_head(face: Face) -> list:
    """The head's skin with its shapes, the eyes, lashes, brows and the inside of the mouth."""
    ex, ez = face.eye
    loop_x, loop_z, loop_u, loop_up = eye_loop(face)
    rings = rings_round(loop_x, loop_z, EYE_RINGS)
    points, tags = [], []  # tag: (what, ring, place in it, side)

    # Round the eyes: the first loops lie on the lids' shell, the outer ones on the face.
    for s in (1.0, -1.0):
        for j, ring in enumerate(rings):
            on_face = face.on_front(ex + ring[:, 0], ez + ring[:, 1])
            shell = face.on_lid(ring[:, 0], ring[:, 1])
            share = float(ease((EYE_RINGS[j] - 0.002) / 0.004))
            p = shell * (1.0 - share) + on_face * share if j < 3 else on_face
            points.append(p * vec(s, 1.0, 1.0))
            tags += [("eye", j, k, s) for k in range(EYE_N)]
    # Round the mouth: a thin slit along the lips' line.
    a = np.linspace(-1.0, 1.0, MOUTH_N // 2 + 1)
    u = np.sin(a * math.pi / 2.0) * 0.6 + a * 0.4
    mu = np.concatenate([u, u[1:-1][::-1]])
    up = np.concatenate([np.ones(len(u)), -np.ones(len(u) - 2)])
    up[0] = up[len(u) - 1] = 0.0
    slit = 0.00010 * np.sqrt(np.maximum(0.0, 1.0 - mu * mu)) * up
    mx = mu * face.mouth_wide
    mz = face.mouth_at + face.smile * mu * mu + slit
    for j, ring in enumerate(rings_round(mx, mz, MOUTH_RINGS)):
        points.append(face.on_front(ring[:, 0], ring[:, 1]))
        tags += [("mouth", j, k, 1.0) for k in range(MOUTH_N)]
    # The neck's top loop.
    theta = np.linspace(0.0, 2.0 * math.pi, NECK_N, endpoint=False)
    neck_points = face.neck_ring(theta)
    points.append(neck_points)
    tags += [("neck", 0, k, 1.0) for k in range(NECK_N)]
    # Loops round it on the head, so that the chin's underside is even.
    loop = flat_of(neck_points)
    for j, wide in enumerate(face.under):
        way = ways_of(loop.mean(0) + (loop - loop.mean(0)) * wide)
        points.append(sdf.march(face.field, MIDDLE + way * 0.2, -way, 0.199))
        tags += [("under", j + 1, k, 1.0) for k in range(NECK_N)]
    points = np.concatenate(points)
    flat = flat_of(points)
    # Outer loops that run into each other (between the eyes, eye and nose) give way.
    keep = np.ones(len(flat), bool)
    for i, tag in enumerate(tags):
        if (tag[0] == "eye" and tag[1] >= 4) or (tag[0] == "mouth" and tag[1] >= 4):
            other = [k for k, t in enumerate(tags) if (t[0], t[1], t[3]) != (tag[0], tag[1], tag[3]) and keep[k] and k != i]
            if np.min(((flat[other] - flat[i]) ** 2).sum(1)) < 0.030 ** 2 or (tag[0] == "eye" and flat[i, 0] * tag[3] < 0.035):
                keep[i] = False
    more = scatter(flat[keep], 7, face.close)
    # Not inside the openings, nor under the neck.
    def inside(q, poly) -> np.ndarray:
        x, y = q[:, 0], q[:, 1]
        hit = np.zeros(len(q), bool)
        for (x1, y1), (x2, y2) in zip(poly, np.roll(poly, -1, 0)):
            cross = (y1 > y) != (y2 > y)
            hit ^= cross & (x < (x2 - x1) * (y - y1) / np.where(y2 == y1, 1e-12, y2 - y1) + x1)
        return hit
    holes = {}
    for i, t in enumerate(tags):
        if t[1] == 0:
            holes.setdefault((t[0], t[3]), []).append(i)
    polys = [flat[h] for h in holes.values()]
    more = more[~np.any([inside(more, poly) for poly in polys], 0)]
    way = ways_of(more)
    placed = sdf.march(face.field, MIDDLE + way * 0.2, -way, 0.199)
    new_index = np.cumsum(keep) - 1
    everything = np.concatenate([flat[keep], more])
    where = np.concatenate([points[keep], placed])
    tags = [t for t, k in zip(tags, keep) if k] + [("skin", 0, 0, 1.0)] * len(more)
    edges = []
    for h in holes.values():
        idx = [int(new_index[i]) for i in h]
        edges += list(zip(idx, idx[1:] + idx[:1]))
    out = delaunay_2d_cdt([Vector(q) for q in everything], edges, [], 0, 1e-7)
    tris = np.array([f for f in out[2] if len(f) == 3])
    from_ = [o[0] if o else -1 for o in out[3]]
    assert len(out[0]) == len(everything), "the flat head's lines cross"
    order = np.array(from_)
    tris = order[tris]
    middle = everything[tris].mean(1)
    tris = tris[~np.any([inside(middle, poly) for poly in polys], 0)]
    # A triangle the wrong way round or a sliver over the back's rim is dropped with the open back.
    a, b, c = (where[tris[:, i]] for i in range(3))
    way = np.cross(b - a, c - a)
    turn = (way * (where[tris].mean(1) - MIDDLE)).sum(1) < 0.0
    tris[turn] = tris[turn][:, ::-1]

    head = Piece("head", where, tris, sdf.gradient(face.field, where), "skin", None, 2.6)
    head.uv = everything * 0.105
    head.extra["flat"] = everything
    lid = close_back(head, face)
    head.tags = tags + [("skin", 0, 0, 1.0)] * (len(head.points) - len(tags))
    rim = rims(head, face, holes_of(head))
    shape_face(head, face)
    shape_piece(rim, head)
    return face.finished([head, rim, lid] + eyes(face) + lashes(face) + brows(face) + mouth_inside(face))


def egg(q: np.ndarray) -> np.ndarray:
    """Which way a smooth egg in the head's place faces: long and shallow below the eyes, so that at noon the jaw stays in the light, as a drawn face's does."""
    return unit((q - vec(0, -0.010, -0.004)) / np.array([0.100, 0.112, 1.0]) ** 2 * vec(1.0, 1.0, 0.0) + np.stack([0 * q[:, 0], 0 * q[:, 0], (q[:, 2] + 0.004) / np.where(q[:, 2] > -0.004, 0.128, 0.215) ** 2], -1))


def holes_of(head: Piece) -> dict:
    out: dict = {}
    for i, t in enumerate(head.tags):
        if t[1] == 0 and t[0] in ("eye", "mouth", "neck"):
            out.setdefault((t[0], t[3]), []).append(i)
    return out


def close_back(head: Piece, face: Face) -> Piece:
    """Shuts the open back of the flat head with a small lid of its own."""
    have = {(int(a), int(b)) for f in head.faces for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))}
    r = np.linalg.norm(head.extra["flat"], axis=1)
    rim = [(a, b) for a, b in have if (b, a) not in have and r[a] > 2.2 and r[b] > 2.2]
    used = sorted({i for e in rim for i in e})
    new = {i: k for k, i in enumerate(used)}
    back = sdf.march(face.field, MIDDLE + vec(0, -0.2, 0)[None], vec(0, 1.0, 0)[None], 0.199)
    lid = Piece("scalp", np.concatenate([head.points[used], back]), [(new[b], new[a], len(used)) for a, b in rim], np.concatenate([head.normals[used], vec(0, -1.0, 0)[None]]), "skin", None, 0.5, "skin")
    lid.uv = lid.points[:, [0, 2]].copy()
    return lid


# ---------------------------------------------------------------- lids and lips

def rims(head: Piece, face: Face, holes: dict) -> Piece:
    """The edges of lids and lips turned in, towards the ball and the teeth: their thickness."""
    points, faces, source, inner = [], [], [], []
    for (what, s), loop in holes.items():
        if what == "neck":
            continue
        n0 = len(points)
        for i in loop:
            p = head.points[i]
            if what == "eye":
                centre = vec(face.eye[0] * s, face.ball_at, face.eye[1])
                q = centre + unit((p - centre)[None])[0] * (face.ball - 0.0006)
                q[2] += 0.0004 * np.sign(face.eye[1] - q[2])
            else:
                q = p + vec(0.0, -0.0075, 0.0)
            points += [p, q]
            source += [i, i]
            inner += [0.0, 1.0]
        m = len(loop)
        for k in range(m):
            a, b = n0 + 2 * k, n0 + 2 * ((k + 1) % m)
            faces += [(a, b, b + 1), (a, b + 1, a + 1)]
    rim = Piece("rim", points, faces, None, "skin", None, 1.0, "rim")
    # Which way round the loops run: the rim must look into the opening.
    first = rim.points[rim.faces].mean(1)
    n = np.cross(rim.points[rim.faces[:, 1]] - rim.points[rim.faces[:, 0]], rim.points[rim.faces[:, 2]] - rim.points[rim.faces[:, 0]])
    for (what, s), loop in holes.items():
        if what == "neck":
            continue
        middle = head.points[loop].mean(0)
        mine = np.isin(np.array(source)[rim.faces[:, 0]], loop)
        if ((middle - first[mine]) * n[mine]).sum() < 0.0:
            rim.faces[mine] = rim.faces[mine][:, ::-1]
    from folk_mesh import smooth_normals
    rim.normals = smooth_normals(rim.points, rim.faces)
    rim.source, rim.inner = np.array(source), np.array(inner)
    rim.extra["lip"] = np.array([1.0 if head.tags[i][0] == "mouth" else 0.0 for i in source])
    return rim


SHAPES = ("blink", "talk", "smile")


def shape_face(head: Piece, face: Face) -> None:
    """The mesh shapes: blink (the lids shut), talk (the jaw drops, the lips part), smile (wider, the cheeks up)."""
    p = head.points
    ex, ez = face.eye
    # blink
    out = p.copy()
    for i, (what, j, k, s) in enumerate(head.tags):
        if what != "eye" or j > 3:
            continue
        x, z = p[i, 0] * s - ex, p[i, 2] - ez
        u = np.clip(x / face.eye_wide, -1.0, 1.0)
        top, low = (float(v) for v in face.lids(np.array(u)))
        meet = float(face.shut(np.array(u)))
        upper = z > 0.5 * (top + low) if abs(u) < 0.985 else None
        if upper is None:
            continue
        crease = (top + EYE_RINGS[3] + 0.0015) if upper else (low - EYE_RINGS[3] - 0.001)
        edge = top if upper else low
        share = np.clip((crease - z) / (crease - edge), 0.0, 1.0)
        # The upper lid comes nearly all the way; the rolled skin above it follows.
        target = z + (meet + (0.0002 if upper else -0.0002) - edge) * share
        onto = face.on_lid(np.array(x), np.array(target), 0.0018 + 0.0006 * share)
        onto = onto * vec(s, 1.0, 1.0)
        mix = float(ease(share * 1.6))
        out[i] = p[i] + (onto - p[i]) * mix
        out[i, 2] = p[i, 2] + (target - z)
    head.shapes["blink"] = out
    head.shapes["talk"] = jaw(p, face, up_down(head, face))
    head.shapes["smile"] = smiled(p, face)


def up_down(head: Piece, face: Face) -> np.ndarray:
    """1 on the lower lip's side of the mouth, 0 on the upper's; by place in the loops, so the slit splits them."""
    out = np.zeros(len(head.points))
    half = MOUTH_N // 2
    line = face.mouth_at + face.smile * (head.points[:, 0] / face.mouth_wide) ** 2
    for i, (what, j, k, s) in enumerate(head.tags):
        if what == "mouth":
            out[i] = 1.0 if k > half else 0.0 if 0 < k < half else 0.35
        else:
            out[i] = float(head.points[i, 2] < line[i])
    return out


def jaw(p: np.ndarray, face: Face, lower: np.ndarray) -> np.ndarray:
    """The mouth open: the lower lip and the chin go down, the upper lip lifts a little, the corners come in."""
    q = p.copy()
    ax = np.abs(p[:, 0]) / face.mouth_wide
    near = np.exp(-((p[:, 2] - face.mouth_at) / 0.040) ** 2) * ease((p[:, 1] - 0.02) / 0.05)
    across = np.exp(-((ax / 1.25) ** 4))
    round_ = np.sqrt(np.clip(1.0 - ax ** 2, 0.0, 1.0))
    lip = np.exp(-((p[:, 2] - face.mouth_at) / 0.012) ** 2)
    drop = lower * near * across * (0.0050 + 0.0062 * round_ * lip + 0.0030 * (1.0 - lip))
    lift = (1.0 - lower) * near * across * 0.0018 * round_ * lip
    q[:, 2] += lift - drop
    q[:, 1] -= 0.0016 * lower * near * across
    q[:, 0] *= 1.0 - 0.10 * near * across * lip
    # The cheeks go with it.
    apple = np.exp(-(((np.abs(p[:, 0]) - 0.046) / 0.022) ** 2 + ((p[:, 2] + 0.046) / 0.018) ** 2)) * ease((p[:, 1] - 0.02) / 0.05)
    q[:, 2] += 0.0024 * apple
    q[:, 1] += 0.0018 * apple
    return q


def smiled(p: np.ndarray, face: Face) -> np.ndarray:
    q = p.copy()
    s = np.sign(p[:, 0])
    ax = np.abs(p[:, 0])
    front = ease((p[:, 1] - 0.02) / 0.05)
    corner = np.exp(-(((ax - face.mouth_wide) / 0.012) ** 2 + ((p[:, 2] - face.mouth_at - face.smile) / 0.012) ** 2)) * front
    q[:, 0] += s * 0.0040 * corner
    q[:, 2] += 0.0040 * corner
    q[:, 1] -= 0.0012 * corner
    apple = np.exp(-(((ax - 0.047) / 0.022) ** 2 + ((p[:, 2] + 0.046) / 0.018) ** 2)) * front
    q[:, 2] += 0.0030 * apple
    q[:, 1] += 0.0022 * apple
    return q


def shape_piece(rim: Piece, head: Piece) -> None:
    for name in SHAPES:
        moved = head.shapes[name] - head.points
        rim.shapes[name] = rim.points + moved[rim.source]


# ---------------------------------------------------------------- eyes, lashes, brows, mouth

def eyes(face: Face) -> list:
    """The two eyeballs' fronts; the paint reads where on them a point is (extra "ball": across, up; metres)."""
    rows, around = 7, 24
    points, faces, ball = [vec(0, face.ball, 0)], [], [(0.0, 0.0)]
    for j in range(1, rows + 1):
        r = 0.0295 * j / rows
        for k in range(around):
            a = 2.0 * math.pi * k / around
            x, z = r * math.cos(a), r * math.sin(a)
            points.append(vec(x, math.sqrt(face.ball ** 2 - r * r), z))
            ball.append((x, z))
    for k in range(around):
        faces.append((0, 1 + k, 1 + (k + 1) % around))
    for j in range(rows - 1):
        for k in range(around):
            a, b = 1 + j * around + k, 1 + j * around + (k + 1) % around
            faces += [(a, a + around, b + around), (a, b + around, b)]
    points = np.array(points)
    out = []
    for s, tag in ((1.0, "R"), (-1.0, "L")):
        eye = Piece("eye." + tag, points + vec(face.eye[0] * s, face.ball_at, face.eye[1]), np.array(faces), points / face.ball, "fixed", None, 4.0, "eye")
        f = eye.points[eye.faces]
        if np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])[:, 1].sum() < 0.0:
            eye.faces = eye.faces[:, ::-1].copy()
        eye.uv = np.array(ball)
        eye.extra["ball"] = np.array(ball) * np.array([s, 1.0])  # across: outwards
        # It draws back while the lids pass over it: they move in straight lines, it is round.
        eye.shapes = {"blink": eye.points - vec(0.0, 0.0048, 0.0)}
        out.append(eye)
    return out


def ribbon(name: str, rows: np.ndarray, region: str, detail: float, paint: str, look: np.ndarray) -> Piece:
    """A strip or slab from rows of points (n, k, 3), its faces turned to `look`."""
    n, k = rows.shape[:2]
    faces = []
    for i in range(n - 1):
        for j in range(k - 1):
            a = i * k + j
            faces += [(a, a + 1, a + k + 1), (a, a + k + 1, a + k)]
    piece = Piece(name, rows.reshape(-1, 3), faces, None, region, None, detail, paint)
    f = piece.points[piece.faces]
    if (np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]) @ look).sum() < 0.0:
        piece.faces = piece.faces[:, ::-1].copy()
        piece.normals = -piece.normals
    u = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(rows[:, k // 2], axis=0), axis=1))])
    v = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(rows[n // 2], axis=0), axis=1))])
    piece.uv = np.stack([np.repeat(u, k), np.tile(v, n)], -1)
    return piece


def lashes(face: Face) -> list:
    """The thick dark line of the upper lashes, standing off the lid's edge, its outer end flicked up; they ride on the lid."""
    out = []
    n = 17
    t = np.linspace(-0.96, 1.0, n)
    u = np.sin(t * math.pi / 2.0) * 0.35 + t * 0.65
    top, _low = face.lids(np.clip(u, -0.985, 0.985))
    meet = face.shut(np.clip(u, -0.985, 0.985))
    thick = (0.0012 + 0.0024 * ease((u + 0.95) / 1.3)) * face.lash
    bold = 0.0021 + 0.0010 * ease((u + 0.95) / 1.3)  # shut, the lashes are what is seen of the eye
    out_ = (0.0012 + 0.0032 * ease((u + 0.8) / 1.5)) * face.lash
    flick = ease((u - 0.72) / 0.28)
    for name, z in (("open", top), ("shut", meet)):
        rows = []
        down = 1.0
        for i in range(n):
            x = u[i] * face.eye_wide + 0.0042 * face.wing * flick[i]
            zz = z[i] + (0.0026 * face.wing * flick[i] if name == "open" else 0.0010 * flick[i])
            base = face.on_lid(np.array(x), np.array(zz), 0.0010 if name == "open" else 0.0046)
            if name == "shut":  # it hangs under the line the lids meet on
                thick[i] = bold[i]
                base = base - vec(0, 0, 0.75 * bold[i])
            end = 1.0 - 0.9 * float(ease((u[i] - 0.90) / 0.10))
            rows.append([base + vec(0, 0.0006, -0.0004), base + vec(0.0004 * flick[i], out_[i] * 0.9 * end, thick[i] * 0.45 * down * end),
                         base + vec(0.0008 * flick[i], out_[i] * 0.75 * end, thick[i] * down * end), base + vec(0, 0.0002, thick[i] * 0.75 * down * end)])
        if name == "open":
            opened = np.array(rows)
        else:
            closed = np.array(rows)
    piece = ribbon("lash.R", opened, "fixed", 1.0, "dark", vec(0, 1.0, 0))
    piece.shapes = {"blink": closed.reshape(-1, 3)}
    out += [piece, piece.mirrored("lash.L")]
    return out


def brows(face: Face) -> list:
    """The brows: a soft slab of hair each, thick at the nose's side, running out to a point."""
    n = 13
    t = np.linspace(0.0, 1.0, n)
    x = 0.0185 + 0.0500 * t
    z = face.eye[1] + 0.0385 + face.brow_at + face.brow_tilt * (t - 0.45) + 0.0068 * face.brow_arch * np.sin(np.clip(t / 0.66, 0, 1) * math.pi / 2.0) - 0.0135 * np.clip(t - 0.62, 0, 1) ** 1.25 * 1.6
    half = 0.0040 * face.brow_thick * (0.62 + 0.38 * np.sin(np.clip(t * 2.4, 0, 1) * math.pi / 2.0)) * (1.0 - 0.86 * ease((t - 0.35) / 0.65))
    rows = []
    for a, lift in ((-1.0, 0.0002), (-0.55, 0.0018), (0.35, 0.0021), (1.0, 0.0002)):
        p = face.on_front(x + 0.0010 * a * (1.0 - t), z + half * a)
        nor = sdf.gradient(face.field, p)
        rows.append(p + nor * lift * face.brow_thick ** 0.5)
    rows = np.stack(rows, 1)
    piece = ribbon("brow.R", rows, "brow", 1.6, "brow", vec(0, 1.0, 0.0))
    lifted = piece.points + vec(0.0, 0.0, 0.0030)
    piece.shapes = {"talk": lifted, "smile": piece.points + vec(0.0, 0.0, 0.0018), "blink": piece.points + vec(0, 0, -0.0009)}
    return [piece, piece.mirrored("brow.L")]


def mouth_inside(face: Face) -> list:
    """Behind the lips: a dark hollow, the upper teeth in one soft piece, a tongue that goes down with the jaw."""
    w, mz = face.mouth_wide, face.mouth_at
    n, m = 9, 5
    u = np.linspace(-face.hollow[0], face.hollow[0], n)  # wider than the lips, so that no corner of an open mouth looks through the head
    front = face.on_front(np.zeros(1), np.array([mz]))[0, 1]
    rows = np.zeros((m, n, 3))
    for i, v in enumerate(np.linspace(1.0, -1.0, m)):
        bow = face.hollow[1] * u * u
        rows[i] = np.stack([u * w * 0.98, front - 0.0095 - bow - 0.0070 * (1.0 - v * v), mz + face.smile * u * u + v * 0.0046 * (1.0 - 0.16 * u * u)], -1)
    hollow = ribbon("hollow", rows, "fixed", 0.6, "hollow", vec(0, 1.0, 0))
    down = hollow.points.copy()
    low = np.repeat(np.linspace(0.0, 1.0, m), n)
    down[:, 2] -= 0.0150 * low
    down[:, 2] += 0.0022 * (1.0 - low)
    hollow.shapes = {"talk": down, "smile": hollow.points * vec(1.10, 1, 1) + vec(0, 0, 0.0012)}
    uu = np.linspace(-1.0, 1.0, 9)
    teeth = np.zeros((3, 9, 3))
    for i, (z, y) in enumerate(((0.0064, -0.0078), (0.0022, -0.0068), (-0.0008, -0.0072))):
        teeth[i] = np.stack([uu * w * 0.80, front + y - 0.0046 * uu * uu, mz + z + 0.0006 + 0.0040 * np.abs(uu) ** 2.6], -1)
    top = ribbon("teeth", teeth, "fixed", 1.0, "tooth", vec(0, 1.0, 0))
    # Behind a shut mouth the teeth wait deeper and higher: from afar, when the lips have few points left, they'd look out between them.
    top.shapes = {"talk": top.points + vec(0, 0, -0.0010)}
    top.points = top.points + vec(0, -0.0040, 0.0095)
    tongue = np.zeros((4, 7, 3))
    ut = np.linspace(-1.0, 1.0, 7)
    for i, (z, y) in enumerate(((-0.0012, -0.0125), (-0.0008, -0.0095), (-0.0020, -0.0075), (-0.0040, -0.0072))):
        tongue[i] = np.stack([ut * w * 0.52, front + y - 0.0030 * ut * ut, mz + z - 0.0010 * ut * ut], -1)
    tongue = ribbon("tongue", tongue, "fixed", 0.6, "tongue", vec(0, 0.7, 0.7))
    tongue.shapes = {"talk": tongue.points + vec(0, 0.0010, -0.0088)}
    return [hollow, top, tongue]


# ---------------------------------------------------------------- ears and neck

def ears(size: float = 1.0, triangles: int = 420) -> list:
    """An ear that cups forward: the rim's roll, the fold inside it and the lobe."""
    tilt = sdf.turned("z", -24.0) @ sdf.turned("y", 7.0) @ sdf.turned("x", -10.0)
    at = vec(0.0985, -0.0120, -0.0165)

    def field(p):
        q = (p - at) @ tilt / size
        q = q - vec(0.0, 0.0, 0.002)
        lean = 1.0 + 0.16 * np.clip(q[:, 2] / 0.03, -1, 1)
        flat = np.stack([q[:, 0], q[:, 1] / lean, q[:, 2] * 0.74], -1)
        ring = np.stack([np.sqrt(flat[:, 1] ** 2 + flat[:, 2] ** 2 + 1e-12) - 0.0165, flat[:, 0] - 0.0052], -1)
        d = np.sqrt((ring ** 2).sum(-1)) - 0.0040
        d = join(d, ellipsoid(q, (-0.0010, 0.0, 0.0), (0.0052, 0.0150, 0.0220)), 0.0060)
        d = join(d, ellipsoid(q, (0.0030, 0.0030, -0.0225), (0.0046, 0.0080, 0.0085)), 0.0060)
        inner = np.stack([np.sqrt((flat[:, 1] + 0.002) ** 2 + (flat[:, 2] - 0.001) ** 2 + 1e-12) - 0.0098, flat[:, 0] - 0.0040], -1)
        d = join(d, np.where(q[:, 1] < 0.006, np.sqrt((inner ** 2).sum(-1)) - 0.0018, 0.02), 0.0040)
        d = join(d, ellipsoid(q, (0.0040, 0.0125, -0.0040), (0.0036, 0.0036, 0.0052)), 0.0040)
        return d * size

    from folk_mesh import thinned
    points, faces, _ = sdf.solid(field, at - 0.040, at + 0.040, 0.0016)
    points, faces = thinned(points, faces, triangles)
    right = Piece("ear.R", points, faces, sdf.gradient(field, points), "skin", None, 1.6, "ear")
    right.extra["hollow"] = np.clip(((points - at) @ tilt)[:, 0] / 0.0095, 0.0, 1.0)
    return [right, right.mirrored("ear.L")]
