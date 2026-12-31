"""Paints the townsfolk (build_folk.py): one colour and one normal texture a person, worked out spot by spot in numpy.
Every spot of the texture knows where on the person it lies, which way it faces, how deep in a crease and how high on a
fold it is, and is painted like a painter would: broad brush patches, warm shade in the folds, light on their ridges, seams,
stitches, blush, strands of hair. Nothing is photographic (docs/art-style.md).

Each part is painted nearly white and takes its colour from the mesh (people_kit.REGIONS, PeoplePaint), so one texture
dresses many people; only eyes, mouth, buttons and prints are painted in their own colours.
"""

import math

import numpy as np

from folk_fabric import Weave
from folk_mesh import REGIONS, Piece
from folk_sdf import ease, unit, vec

LEVEL = {"skin": 0.84, "hair": 0.62, "fixed": 1.0}
CLOTH_LEVEL = 0.84


def level_of(region: str) -> float:
    return LEVEL.get(region, CLOTH_LEVEL)


def lin(code: str) -> np.ndarray:
    c = np.array([int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1.0 / 2.4) - 0.055)


def smooth(a: float, b: float, x):
    return ease((x - a) / (b - a))


def noise(p: np.ndarray, size: float, seed: int = 0) -> np.ndarray:
    """Soft random patches about `size` across, -1 to 1."""
    q = p / size + 1000.0
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3.0 - 2.0 * f)
    k = p.shape[1]
    out = np.zeros(len(p))
    for corner in range(2 ** k):
        bits = np.array([(corner >> b) & 1 for b in range(k)])
        c = i + bits
        h = seed * 374761393 + 668265263 * c[:, 0]
        for b, prime in zip(range(1, k), (2147483647, 1274126177)):
            h = h + prime * c[:, b]
        h = (h ^ (h >> 13)) * 1274126177 & 0x7FFFFFFF
        h = (h ^ (h >> 16)) & 0xFFFF
        w = np.prod(np.where(bits, f, 1.0 - f), axis=1)
        out += w * (h / 32767.5 - 1.0)
    return out


class Texels:
    """The texture's spots that lie on the mesh."""

    def __init__(self, size: int, piece_uv: list, pieces: list) -> None:
        self.size = size
        self.mark = np.full((size, size), -1, dtype=np.int32)
        self.tri = np.zeros((size, size), dtype=np.int32)
        self.w = np.zeros((size, size, 3), dtype=np.float32)
        for n, (uv, piece) in enumerate(zip(piece_uv, pieces)):
            corners = uv.reshape(-1, 3, 2) * size  # per triangle corner
            for t, c in enumerate(corners):
                x0, y0 = np.floor(c.min(0) - 0.5).astype(int)
                x1, y1 = np.ceil(c.max(0) + 0.5).astype(int)
                x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
                if x1 < x0 or y1 < y0:
                    continue
                (ax, ay), (bx, by), (cx, cy) = c
                area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
                if abs(area) < 1e-9:
                    continue
                xs, ys = np.arange(x0, x1 + 1) + 0.5, (np.arange(y0, y1 + 1) + 0.5)[:, None]
                w0 = ((bx - xs) * (cy - ys) - (cx - xs) * (by - ys)) / area
                w1 = ((cx - xs) * (ay - ys) - (ax - xs) * (cy - ys)) / area
                w2 = 1.0 - w0 - w1
                on = (w0 >= -1e-3) & (w1 >= -1e-3) & (w2 >= -1e-3)
                if not on.any():
                    continue
                yy, xx = np.nonzero(on)
                self.mark[yy + y0, xx + x0] = n
                self.tri[yy + y0, xx + x0] = t
                self.w[yy + y0, xx + x0] = np.stack([w0[yy, xx], w1[yy, xx], w2[yy, xx]], -1)

    def of(self, n: int) -> tuple:
        yy, xx = np.nonzero(self.mark == n)
        return yy, xx, self.tri[yy, xx], self.w[yy, xx].astype(float)


def spread(image: np.ndarray, have: np.ndarray, far: int = 12) -> np.ndarray:
    """Runs the paint on past the edges of its islands."""
    from scipy.ndimage import distance_transform_edt
    d, (iy, ix) = distance_transform_edt(~have, return_indices=True)
    return image[iy, ix]


def leg_of(piece: Piece) -> np.ndarray:
    """How far each point goes with one leg alone: 1 with the right one, -1 with the left one, 0 with both or neither."""
    much = {s: sum((w for k, w in (piece.bones or {}).items() if k.endswith(s) and k.startswith(("thigh", "shin", "foot"))), np.zeros(len(piece.points))) for s in (".R", ".L")}
    return much[".R"] - much[".L"]


def creases(pieces: list, count: int = 52000, rays: int = 30, far: float = 0.11, strides: bool = False) -> tuple:
    """How open the person's surface is at many points spread over it: (points, normals, 0 in a deep crease to 1 in the open, which piece
    each lies on, how far it goes with one leg alone). What only some wear (Piece.choice) shades itself and what everybody wears, but leaves
    no dark print on those who go without it. strides: one leg does not shade the other. Thinned, the inner sides of wide trousers run a
    little through each other, and what is dark there shows as a stain as soon as they part."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dice = np.random.default_rng(5)
    all_p, all_f, base = [], [], 0
    for p in pieces:
        all_p.append(p.points)
        all_f.append(p.faces + base)
        base += len(p.points)
    points, faces = np.concatenate(all_p), np.concatenate(all_f)
    normals = np.concatenate([p.normals for p in pieces])
    choice = [getattr(p, "choice", "") for p in pieces]
    worn_with = ["" if c.endswith("_a") else c for c in choice]
    leg = np.concatenate([leg_of(p) for p in pieces]) if strides else np.zeros(len(points))
    trees, legs = {}, {}
    for who in dict.fromkeys(worn_with):
        there = [f for f, c in zip(all_f, choice) if not c or c == who or (c.endswith("_a") and c[:-1] + "b" != who)]
        trees[who] = BVHTree.FromPolygons(points.tolist(), np.concatenate(there).tolist())
        legs[who] = leg[np.concatenate(there)].mean(1).tolist()
    a, b, c = (points[faces[:, i]] for i in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    boost = np.concatenate([np.full(len(p.faces), p.detail ** 2) for p in pieces])
    pick = dice.choice(len(faces), count, p=area * boost / (area * boost).sum())
    u, v = dice.random((2, count))
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    at = a[pick] + (b - a)[pick] * u[:, None] + (c - a)[pick] * v[:, None]
    flat = unit(np.cross(b - a, c - a))[pick]
    n = unit(normals[faces[pick, 0]] * (1 - u - v)[:, None] + normals[faces[pick, 1]] * u[:, None] + normals[faces[pick, 2]] * v[:, None])
    k = np.arange(rays) + 0.5
    phi, z = k * 2.399963, np.sqrt(1.0 - k / rays)
    local = np.stack([np.cos(phi) * np.sqrt(1 - z * z), np.sin(phi) * np.sqrt(1 - z * z), z], -1)
    out = np.empty(count)
    helper = np.where(np.abs(flat[:, 2:3]) < 0.9, vec(0, 0, 1.0), vec(1.0, 0, 0))
    t = unit(np.cross(helper, flat))
    bt = np.cross(flat, t)
    start = at + flat * 0.0012
    casts = [trees[who].ray_cast for who in worn_with]
    of = np.repeat(np.arange(len(pieces)), [len(p.faces) for p in pieces])[pick]
    on_leg = leg[faces[pick]].mean(1)
    other = (-on_leg).tolist()
    for i in range(count):
        cast, theirs, across = casts[of[i]], legs[worn_with[of[i]]], other[i]
        ways = local[:, :1] * t[i] + local[:, 1:2] * bt[i] + local[:, 2:] * flat[i]
        s = Vector(start[i])
        shut = 0.0
        for w in ways.tolist():
            _at, _way, hit, d = cast(s, w, far)
            if d is not None:
                shut += (1.0 - (d / far) ** 0.8) * (1.0 - max(across * theirs[hit], 0.0) if across else 1.0)
        out[i] = 1.0 - shut / rays
    owner = np.repeat(np.arange(len(pieces)), [len(p.faces) for p in pieces])
    return at, n, out, owner[pick], on_leg


class Spots:
    """What the painter knows about each spot of one piece."""

    def __init__(self, piece: Piece, tri, w, open_: np.ndarray, person) -> None:
        f = piece.faces[tri]
        mix = lambda v: (v[f] * (w[:, :, None] if v.ndim == 2 else w)).sum(1)
        self.piece, self.person = piece, person
        self.p = mix(piece.points)
        self.n = unit(mix(piece.normals))
        self.uv = mix(piece.uv) if piece.uv is not None else None
        self.extra = {k: mix(v.astype(float)) for k, v in piece.extra.items()}
        self.open = open_
        self.fold = np.zeros(len(tri))  # -1 down in a fold to 1 up on its ridge
        self.high_n = self.n
        self.carved = 0.0  # how much of high_n a painter wants in the normal texture
        if hasattr(piece, "high"):
            from scipy.spatial import cKDTree
            hp, hf, hn, soft = piece.high
            relief = getattr(piece, "relief", None)
            if relief is None:
                relief = piece.relief = relief_of(hp, hf, hn)
            turned = getattr(piece, "sides", 0.006)  # how much it counts to which side a spot looks: thin cloth is not to read its folds off its lining
            d, i = cKDTree(np.concatenate([hp, hn * turned], 1)).query(np.concatenate([self.p, self.face_way(piece, tri) * turned], 1), k=3, workers=-1)
            ww = 1.0 / np.maximum(d, 1e-5)
            ww /= ww.sum(1)[:, None]
            self.fold = (relief[i] * ww).sum(1)
            self.high_n = unit((hn[i] * ww[:, :, None]).sum(1))
            if "inside" in piece.extra:
                back = self.extra["inside"] > 0.5
                self.high_n[back] *= -1.0
                self.fold[back] *= -1.0

    def face_way(self, piece: Piece, tri) -> np.ndarray:
        q = piece.points[piece.faces]
        n = unit(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]))[tri]
        return -n if False else np.where((self.extra["inside"] > 0.5)[:, None], -n, n) if "inside" in self.extra else n

    def __len__(self) -> int:
        return len(self.p)


def relief_of(points, faces, normals, rounds: int = 22, deep: float = 0.0042) -> np.ndarray:
    import folk_cloth as cloth
    e = cloth.edges_of(faces)
    count = np.zeros(len(points))
    np.add.at(count, e.ravel(), 1)
    q = points.copy()
    out = np.zeros(len(points))
    for k in range(rounds):
        total = np.zeros_like(q)
        np.add.at(total, e[:, 0], q[e[:, 1]])
        np.add.at(total, e[:, 1], q[e[:, 0]])
        q = 0.4 * q + 0.6 * total / np.maximum(count, 1)[:, None]
        if k == 4:
            out += ((points - q) * normals).sum(1) / (deep * 0.35) * 0.35
    out += ((points - q) * normals).sum(1) / deep
    return np.clip(out, -1.0, 1.0)


# ---------------------------------------------------------------- the painter's hand

WARM = vec(0.80, 0.52, 0.45)
"""What a crease in skin multiplies the paint by at full depth: rosy, never grey."""
PLUM = vec(0.56, 0.45, 0.56)
"""The same for cloth."""


def shade(c: np.ndarray, amount, tint) -> np.ndarray:
    a = np.clip(np.asarray(amount), 0.0, 1.0)[..., None]
    return c * (1.0 - a + a * np.asarray(tint))


def lay(c: np.ndarray, over, amount) -> np.ndarray:
    a = np.clip(np.asarray(amount), 0.0, 1.0)[..., None]
    return c * (1.0 - a) + np.asarray(over) * a


def brushed(s: Spots, big: float = 0.05, much: float = 0.05) -> np.ndarray:
    return 1.0 + much * (0.6 * noise(s.p, big, 3) + 0.4 * noise(s.p, big * 0.38, 9))


def spot(s: Spots, at, r) -> np.ndarray:
    """1 at `at` (from the head's middle; both sides), fading out over the half sizes r."""
    q = (np.abs(s.head) * vec(1, 0, 0) + s.head * vec(0, 1, 1) - np.asarray(at)) / np.asarray(r)
    return np.exp(-(q * q).sum(1))


def skin(s: Spots) -> np.ndarray:
    face = s.person.face
    if face.whiskers > 0.0 and s.piece.name.split(".")[0] in ("head", "neck", "ear", "rim", "scalp"):  # the shopkeeper's
        import folk_keeper_face
        return folk_keeper_face.skin(s)
    c = np.ones((len(s), 3)) * brushed(s, 0.045, 0.022)[:, None]
    neck = s.piece.name.startswith("neck")
    shut = 1.0 - s.open
    c = shade(c, shut * (0.45 if neck else 0.85), WARM)
    if neck:  # it is always in the head's shade
        c *= 1.13
    up = s.n[:, 2]
    c *= (1.0 + 0.035 * up)[:, None]
    red = vec(1.02, 0.74, 0.68)
    kind = s.piece.paint
    if kind in ("skin", "ear", "rim") and s.piece.name.split(".")[0] in ("head", "ear", "rim", "neck", "scalp"):
        ex, ez = face.eye
        b = face.blush
        c = shade(c, 0.62 * b * spot(s, (0.0560, 0.080, -0.0440), (0.0230, 0.05, 0.0155)), red)
        c = shade(c, 0.34 * b * spot(s, (0.0, 0.112, -0.0385 + face.nose_up), (0.0150, 0.03, 0.0100)), red)
        # The eye's hollow, the lid's fold and the soft shade under the brow.
        c = shade(c, 0.24 * spot(s, (ex - 0.016, 0.09, ez + 0.012), (0.0120, 0.05, 0.0140)), vec(0.86, 0.62, 0.58))
        c = shade(c, 0.20 * spot(s, (ex + 0.004, 0.09, ez + 0.0235), (0.0260, 0.05, 0.0070)), vec(0.88, 0.62, 0.56))
        x, z = (np.abs(s.head[:, 0]) - ex) / face.eye_wide, s.head[:, 2] - ez
        front = s.head[:, 1] > 0.03
        top, low = face.lids(np.clip(x, -1, 1))
        crease = top + 0.0056 + 0.0010 * x
        line = np.exp(-(((z - crease) / 0.0010) ** 2)) * smooth(-1.05, -0.5, x) * (1.0 - smooth(0.85, 1.12, x)) * front
        c = shade(c, 0.62 * line, vec(0.66, 0.40, 0.36))
        under = np.exp(-(((z - low + 0.0012) / 0.0011) ** 2)) * smooth(-0.9, 0.3, x) * (1.0 - smooth(0.8, 1.05, x)) * front
        c = shade(c, 0.50 * under, vec(0.62, 0.38, 0.35))
        c = shade(c, 0.13 * spot(s, (ex, 0.09, ez - 0.0220), (0.0200, 0.05, 0.0050)), vec(0.86, 0.66, 0.66))
        # The nose: a soft shade beside and under it, light along its top.
        nu, ns = face.nose_up, face.nose
        c = shade(c, 0.52 * spot(s, (0.0075 * ns, 0.103, -0.0490 + nu), (0.0092 * ns, 0.03, 0.0038)), vec(0.72, 0.42, 0.36))
        c = shade(c, 0.85 * spot(s, (0.0062 * ns, 0.106, -0.0475 + nu), (0.0026 * ns, 0.02, 0.0014)), vec(0.50, 0.25, 0.23))
        c = shade(c, 0.26 * spot(s, (0.0160 * ns, 0.095, -0.0390 + nu), (0.0046 * ns, 0.03, 0.0085)), vec(0.80, 0.55, 0.49))
        c = shade(c, 0.16 * spot(s, (0.0125, 0.095, -0.0100 + nu), (0.0050, 0.03, 0.0170)), vec(0.84, 0.62, 0.56))
        c *= (1.0 + 0.085 * spot(s, (0.0, 0.118, -0.0335 + nu), (0.0050 * ns, 0.03, 0.0055)))[:, None]
        # The lips: a breath of rose, the line between them, the shade under the lower one.
        mz, mw = face.mouth_at, face.mouth_wide
        u = s.head[:, 0] / mw
        line_z = mz + face.smile * u * u
        dz = s.head[:, 2] - line_z
        inside = (1.0 - smooth(0.80, 1.04, np.abs(u))) * front
        full = np.sqrt(np.clip(1.0 - u * u, 0.0, 1.0)) * (0.55 + 0.45 * face.lips)
        lips = inside * (smooth(-0.0086, -0.0062, dz / np.maximum(0.55 + 0.45 * full, 0.1)) * (1.0 - smooth(0.0042, 0.0060, dz / np.maximum(0.5 + 0.5 * full, 0.1))))
        c = shade(c, 0.62 * lips, vec(0.90, 0.56, 0.55))
        c = shade(c, face.rouge * lips, vec(0.90, 0.42, 0.44))
        c = shade(c, 0.95 * np.exp(-((dz / 0.00115) ** 2)) * (1.0 - smooth(0.96, 1.16, np.abs(u))) * front, vec(0.46, 0.20, 0.19))
        c = shade(c, 0.24 * spot(s, (0.0, 0.10, mz - 0.0132), (0.0130, 0.03, 0.0030)), vec(0.78, 0.52, 0.48))
        c = shade(c, 0.30 * spot(s, (mw + 0.0026, 0.095, mz + face.smile + 0.0004), (0.0032, 0.03, 0.0034)), vec(0.72, 0.46, 0.42))
        if s.person.capped:  # the brim's shade, soft, over the brows only
            c = shade(c, 0.42 * smooth(0.018, 0.050, s.head[:, 2]) * (s.head[:, 1] > 0.0), vec(0.74, 0.50, 0.48))
        # Under the jaw it is darker; the brow is lighter.
        c = shade(c, (0.08 if neck else 0.24) * smooth(-0.085, -0.135, s.head[:, 2]) * smooth(-0.235, -0.150, s.head[:, 2]) * (1.0 - smooth(0.02, 0.09, s.head[:, 1]) * 0.55), vec(0.80, 0.60, 0.56))
        c *= (1.0 + 0.030 * spot(s, (0.0, 0.10, 0.045), (0.05, 0.06, 0.03)))[:, None]
        # Where the hair grows the skin takes its shade.
        import folk_hair
        root = smooth(-0.010, 0.012, s.head[:, 2] - folk_hair.hairline(s.head, **s.person.hairline)) if s.piece.name.startswith("head") else 0.0
        c = shade(c, 0.70 * root, vec(0.52, 0.36, 0.32))
        if s.piece.name == "head" and (face.lines > 0.0 or face.stubble > 0.0):
            c = aged(s, c, face)
        if face.freckles > 0.0 and s.piece.name == "head":
            c = freckled(s, c, face.freckles)
        if kind == "ear":
            c = shade(c, 0.40, red)
            c = shade(c, 0.45 * (1.0 - s.extra["hollow"]), vec(0.74, 0.44, 0.40))
        if kind == "rim":
            lip = s.extra["lip"]
            c = shade(c, 0.45 * (1 - lip), vec(0.86, 0.58, 0.54))
            c = shade(c, 0.85 * lip, vec(0.62, 0.30, 0.29))
        if s.person.one_neck and s.piece.name in ("head", "neck"):
            import folk_finish
            c = folk_finish.one_neck(s, c)
    elif kind == "hand":
        q = s.extra["local"]
        tips = smooth(-0.098, -0.128, q[:, 2])
        c = shade(c, 0.42 * tips + 0.30 * np.exp(-(((q[:, 2] + 0.066) / 0.010) ** 2)) * (q[:, 0] > 0) + 0.18 * (q[:, 0] < -0.004), red)
        c = nails(q, c)
    else:
        from folk_body import F
        q = s.p * vec(1, 1, 1)
        ax = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], -1)
        for at, r, much in ((F.elbow + vec(0, -0.02, 0), 0.040, 0.32), (F.knee + vec(0, 0.03, 0), 0.050, 0.34), (F.wrist, 0.03, 0.14)):
            c = shade(c, much * np.exp(-(((ax - at) ** 2).sum(1)) / r ** 2), red)
    return c


def stroke(s: Spots, path: list, wide: float) -> np.ndarray:
    """1 along a drawn line (both sides of the face), thin at its ends."""
    q = np.stack([np.abs(s.head[:, 0]), s.head[:, 2]], -1)
    pts = np.array(path, dtype=float)
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    best, along = np.full(len(q), 9.0), np.zeros(len(q))
    for a, b, l in zip(pts, pts[1:], long):
        ab = b - a
        t = np.clip(((q - a) @ ab) / (ab @ ab), 0.0, 1.0)
        d = np.linalg.norm(q - a - t[:, None] * ab, axis=1)
        near = d < best
        best = np.where(near, d, best)
        along = np.where(near, (l + t * np.linalg.norm(ab)) / long[-1], along)
    return np.exp(-((best / (wide * (0.35 + 0.65 * np.sin(np.clip(along, 0, 1) * math.pi)))) ** 2)) * (s.head[:, 1] > 0.03)


def aged(s: Spots, c: np.ndarray, face) -> np.ndarray:
    """An older face's lines, soft as a brush's: beside the nose and mouth, at the eyes' corners, under them, on the brow."""
    deep = vec(0.70, 0.45, 0.41)
    k = face.lines
    ex, ez, w = *face.eye, face.eye_wide
    n = face.nose
    if k > 0.0:
        c = shade(c, 0.62 * k * stroke(s, [(0.0175 * n, -0.0400), (0.0235 * n, -0.0480), (0.0310, -0.0590), (0.0345, -0.0690)], 0.0016), deep)
        c = shade(c, 0.22 * k * stroke(s, [(0.0195 * n, -0.0400), (0.0265 * n, -0.0480), (0.0345, -0.0590), (0.0385, -0.0700)], 0.0050), deep)
        for a, b in (((ex + w + 0.0050, ez + 0.0060), (ex + w + 0.0150, ez + 0.0115)), ((ex + w + 0.0058, ez + 0.0010), (ex + w + 0.0170, ez + 0.0010)), ((ex + w + 0.0045, ez - 0.0040), (ex + w + 0.0140, ez - 0.0100))):
            c = shade(c, 0.55 * k * stroke(s, [a, b], 0.0011), deep)
        c = shade(c, 0.50 * k * stroke(s, [(ex - w * 0.78, ez - 0.0170), (ex - w * 0.2, ez - 0.0235), (ex + w * 0.5, ez - 0.0215), (ex + w * 0.95, ez - 0.0140)], 0.0014), deep)
        for z, half in ((0.0560, 0.030), (0.0650, 0.036)):
            c = shade(c, 0.42 * k * stroke(s, [(0.0, z - 0.0012), (half * 0.5, z + 0.0008), (half, z - 0.0010)], 0.0013), deep)
    if face.stubble > 0.0:
        from folk_grownups import BEARD_TOP
        turn = np.degrees(np.abs(np.arctan2(s.head[:, 0], s.head[:, 1] + 0.012)))
        jaw = smooth(0.006, -0.010, s.head[:, 2] - np.interp(turn, *BEARD_TOP)) * smooth(94.0, 80.0, turn)
        lip = spot(s, (0.012, 0.10, face.mouth_at + 0.0125), (0.018, 0.04, 0.0055))
        c = shade(c, face.stubble * np.maximum(jaw, lip) * (0.85 + 0.25 * noise(s.head, 0.0016, 81)), vec(0.66, 0.60, 0.62))
    return c


def whiskered(s: Spots, c: np.ndarray, face) -> np.ndarray:
    """A short beard on the skin: single hairs, close where it is full, scattered where it runs out, in the shade of their roots."""
    import folk_keeper as keeper
    much = np.clip(face.whiskers * keeper.whiskers(face, s.head), 0.0, 1.0)
    x, z = s.head[:, 0], s.head[:, 2]
    m, w = face.mouth_at, face.mouth_wide
    lip = smooth(m - 0.004, m + 0.004, z) * smooth(1.5 * w, 1.1 * w, np.abs(x))
    # Which way they lie: down, a little back along the jaw; out and down over the lip.
    lean = np.where(x < 0, -1.0, 1.0) * (lip * 1.15 * smooth(0.0, 0.3 * w, np.abs(x)) + (1.0 - lip) * 0.30 * smooth(0.0, 0.05, np.abs(x)))
    run = np.stack([np.sin(lean), -np.cos(lean)], -1)
    round_ = np.arctan2(x, s.head[:, 1] + 0.012) * 0.105  # the face laid flat, or the hairs would draw out on the jaw's side
    q = np.stack([round_, z], -1)
    q -= np.where((lip > 0.5)[:, None], np.stack([np.sign(x) * w * 0.8, np.full(len(x), m + 0.007)], -1), np.array([0.0, m]))  # turned about a place near them
    full = smooth(0.42, 0.85, much)
    q = q + 0.0011 * (1.0 - np.maximum(full, lip))[:, None] * np.stack([noise(s.head, 0.0052, 108), noise(s.head, 0.0052, 109)], -1)  # on the cheek no two lie quite alike
    along, across = (q * run).sum(1), q[:, 0] * -run[:, 1] + q[:, 1] * run[:, 0]
    hairs = np.zeros(len(s))
    for seed, wide in ((101, 0.00068), (102, 0.00056), (103, 0.00080)):
        n = noise(np.stack([across / wide, along / (wide * 6.5)], -1) + seed * 3.7, 1.0, seed)
        hairs = np.maximum(hairs, smooth(0.70 - 0.95 * much, 0.88 - 0.95 * much, n))
    stubble = np.zeros(len(s))
    for seed, wide in ((104, 0.00046), (105, 0.00052)):  # short and fine
        n = noise(np.stack([across / wide, along / (wide * 2.8)], -1) + seed * 3.7, 1.0, seed)
        stubble = np.maximum(stubble, smooth(0.52 - 0.80 * much, 0.92 - 0.80 * much, n))
    thick = np.maximum(full, lip)
    hairs = hairs * thick + 0.62 * stubble * (1.0 - thick)
    c = shade(c, 0.70 * smooth(0.0, 0.55, much) * (1.0 - thick), vec(0.52, 0.56, 0.66))  # stubble's grey shade under the skin
    c = shade(c, 0.92 * much * thick, vec(0.17, 0.27, 0.42))
    return shade(c, hairs * smooth(0.02, 0.16, much) * (0.66 + 0.34 * much), vec(0.060, 0.080, 0.110))


def whisker(s: Spots) -> np.ndarray:
    t = s.extra["along"]
    return np.ones((len(s), 3)) * (1.0 + 0.19 * t)[:, None]


def acetate(s: Spots) -> np.ndarray:
    """Thick, dark, half-matt frames: a soft light on their upper edges."""
    c = np.ones((len(s), 3)) * lin("1f2123")
    c = lay(c, lin("70757a"), 0.80 * smooth(0.45, 1.0, s.extra["edge"]) * smooth(-0.20, 0.70, s.n[:, 2]))
    return lay(c, lin("44474a"), 0.50 * smooth(0.5, 1.0, s.n[:, 1]) * smooth(-0.02, 0.02, s.head[:, 2] - 0.4 * s.head[:, 0] * s.lamp))


def strands(s: Spots) -> np.ndarray:
    """Hair laid lock by lock (folk_keeper.Strands): every lock dark at its root and its edges, light along its back, ruled with fine hairs."""
    e = s.extra
    n, lock, kind = len(s), np.round(e["lock"]), np.round(e["kind"])
    u, v = e["across"] * e["wide"], e["along"] * e["long"]
    at = np.stack([u + lock * 0.37, v * 0.050 + lock * 0.13], -1)  # a hair keeps its shade far down the lock
    fine, thin, broad = noise(at, 0.0011, 13), noise(at, 0.00065, 14), noise(at, 0.0036, 15)
    step = 0.0004
    slope = (noise(at + vec(step, 0), 0.0024, 16) - noise(at - vec(step, 0), 0.0024, 16)) * 1.0 + (noise(at + vec(step, 0), 0.0011, 13) - noise(at - vec(step, 0), 0.0011, 13)) * 0.5
    s.high_n = unit(s.n - e["side"] * (0.55 * slope)[:, None])
    a = np.abs(e["across"])
    back = np.where(kind > 0, 1.0 - smooth(0.30, 1.0, a), 0.25)
    own = np.sin(lock * 12.9898) * 43758.5453
    own = own - np.floor(own)
    tone = np.where(kind > 0, 0.105 + 0.085 * back + 0.05 * own + 0.03 * (kind > 2), 0.075)
    tone = tone * (1.0 + 0.60 * fine + 0.35 * thin + 0.55 * broad)
    tone *= 1.0 - 0.80 * (1.0 - smooth(0.02, 0.40, e["along"])) * (kind > 0) * (kind < 4)
    tone *= 1.0 - 0.45 * smooth(0.80, 1.0, a) * (kind > 0)
    # The light of the room lies in a band where the lock turns over, broken by the hairs.
    h = unit(vec(0.0, 0.45, 0.89)[None])[0]
    turn = np.abs(e["way"] @ h)
    band = np.exp(-(((turn - 0.18 + 0.10 * broad) / 0.24) ** 2)) * smooth(0.25, 0.85, s.n @ h) * back
    tone += 0.85 * band * (0.25 + 0.75 * smooth(0.05, 0.35, e["along"])) * np.clip(0.55 + 0.9 * fine + 0.6 * thin, 0.0, 1.6)
    c = np.maximum(tone, 0.02)[:, None] * np.ones((n, 3))
    return np.minimum(shade(c, (1.0 - s.open) * 0.95, vec(0.30, 0.28, 0.30)), 1.6)


def freckled(s: Spots, c: np.ndarray, much: float) -> np.ndarray:
    dice = np.random.default_rng(11)
    for _ in range(34):
        side = dice.choice([-1.0, 1.0])
        x, z = side * abs(dice.normal(0.036, 0.017)), dice.normal(-0.0350, 0.0065)
        r = dice.uniform(0.0008, 0.0015)
        d = np.hypot(s.head[:, 0] - x, (s.head[:, 2] - z) * 1.15)
        c = shade(c, much * dice.uniform(0.35, 0.65) * (1.0 - smooth(r * 0.6, r * 1.5, d)) * (s.head[:, 1] > 0.04), vec(0.70, 0.46, 0.36))
    return c


def nails(q: np.ndarray, c: np.ndarray) -> np.ndarray:
    import folk_body
    ends = [(path[-1], path[-1] - path[-2], r[-1], vec(1.0, 0, 0)) for path, r in folk_body.finger_paths()]
    path, r = folk_body.thumb_path()
    ends.append((path[-1], path[-1] - path[-2], r[-1], vec(0.55, 0.85, 0)))
    for at, way, r, back in ends:
        way = unit(way[None])[0]
        back = unit((back - way * (back @ way))[None])[0]
        side = np.cross(way, back)
        d = q - (at + way * r * 0.15)
        on = (d @ back) > r * 0.35
        e = np.sqrt(((d @ way) / (r * 0.85)) ** 2 + ((d @ side) / (r * 0.62)) ** 2)
        inside = (1.0 - smooth(0.88, 1.02, e)) * on
        rim = np.exp(-(((e - 1.02) / 0.12) ** 2)) * on
        c = shade(c, 0.35 * rim, vec(0.72, 0.46, 0.42))
        c = lay(c, vec(1.14, 0.98, 0.98), 0.60 * inside)
    return c


def eye(s: Spots) -> np.ndarray:
    face = s.person.face
    x, z = s.extra["ball"][:, 0], s.extra["ball"][:, 1]
    white = lin("f3ede4")
    c = np.ones((len(s), 3)) * white
    u = np.clip(x / face.eye_wide, -1, 1)
    top, low = face.lids(u)
    # The lids' shade on the ball, bluish-warm, and pink corners.
    c = shade(c, 0.72 * smooth(0.0092, 0.0004, top - z), vec(0.55, 0.50, 0.60))
    c = shade(c, 0.30 * smooth(0.004, 0.0, z - low), vec(0.80, 0.66, 0.66))
    c = shade(c, 0.55 * smooth(0.78, 1.0, -u) + 0.35 * smooth(0.82, 1.0, u), vec(0.95, 0.66, 0.62))
    # The iris: big, a touch towards the nose and up under the lid.
    cx, cz, big = -0.0022, 0.0006 + 0.35 * (face.eye_up - face.eye_low) * 0.5, face.iris_big or 0.0166 * face.eye_up / 0.0195
    dx, dz = x - cx, z - cz
    r = np.hypot(dx, dz) / big
    a = np.arctan2(dz, dx)
    ring, light, dark = (lin(k) for k in face.iris)
    fibre = 0.5 + 0.5 * np.sin(a * 23.0 + 1.7 * np.sin(a * 5.0)) * smooth(0.30, 0.65, r) * (1.0 - smooth(0.80, 0.98, r))
    iris = np.ones((len(s), 3)) * ring
    iris = lay(iris, light, 0.92 * smooth(0.30, -0.85, dz / big) * smooth(0.30, 0.52, r) * (0.72 + 0.28 * fibre))
    iris = lay(iris, light * 1.25, 0.45 * np.exp(-(((dz / big + 0.60) / 0.22) ** 2 + (dx / big / 0.48) ** 2)))
    iris = lay(iris, dark, 0.80 * smooth(0.25, 0.95, dz / big))
    iris = lay(iris, dark * 0.75, smooth(0.80, 0.97, r))
    iris = lay(iris, lin("120a08"), 1.0 - smooth(0.42, 0.49, r))
    c = lay(c, iris, 1.0 - smooth(0.965, 1.035, r))
    glint = 1.0 - smooth(0.88, 1.08, np.hypot((s.lamp * dx / big - 0.30) / 0.235, (dz / big - 0.40) / 0.265))
    small = 1.0 - smooth(0.80, 1.10, np.hypot((s.lamp * dx / big + 0.36) / 0.115, (dz / big + 0.42) / 0.125))
    c = lay(c, vec(1.0, 1.0, 1.0), glint)
    if face.glints > 1:
        c = lay(c, vec(1.0, 0.98, 0.95), 0.80 * small)
    return c


def cloth(s: Spots, deep: float = 1.0, stitch: bool = True, pattern=None) -> np.ndarray:
    c = np.ones((len(s), 3)) * brushed(s, 0.085, 0.035)[:, None]
    if pattern is not None:
        c = c * pattern
    valley, ridge = np.clip(-s.fold, 0, 1), np.clip(s.fold, 0, 1)
    c = shade(c, 0.46 * deep * valley ** 1.3, PLUM)
    c *= (1.0 + 0.080 * deep * ridge)[:, None]
    c = shade(c, (1.0 - s.open) * 0.82, PLUM)
    c *= (1.0 + 0.060 * s.n[:, 2] + 0.020 * s.n[:, 1])[:, None]
    if stitch and "rim" in s.extra:
        d = s.extra["rim"]
        c = seam(c, d - 0.0125, s.p, 0.55)
    if "inside" in s.extra:
        c = shade(c, 0.45 * s.extra["inside"], vec(0.72, 0.64, 0.72))
    return c


def seam(c: np.ndarray, d: np.ndarray, p: np.ndarray, much: float = 0.6, dash: bool = True) -> np.ndarray:
    """A sewn line where d is 0: a soft groove with pale stitches beside it."""
    c = shade(c, much * 0.55 * np.exp(-((d / 0.0013) ** 2)), PLUM)
    if dash:
        run = np.sin((p[:, 0] * 0.9 + p[:, 1] * 1.1 + p[:, 2] * 1.0) * 2 * math.pi / 0.0085)
        c = lay(c, c * 1.0 + 0.16, much * 0.8 * np.exp(-(((d - 0.0026) / 0.0008) ** 2)) * smooth(-0.35, 0.15, run))
    return c


def ribbed(s: Spots, count: float = 40.0) -> np.ndarray:
    u, v = s.extra["band"][:, 0], s.extra["band"][:, 1]
    wave = 0.5 + 0.5 * np.cos(u * count * 2 * math.pi)
    c = np.ones((len(s), 3)) * brushed(s, 0.05, 0.03)[:, None]
    c = shade(c, 0.34 * (1.0 - wave) ** 1.4 * smooth(0.02, 0.14, v), PLUM)
    c = shade(c, (1.0 - s.open) * 0.80, PLUM)
    return c * (1.0 + 0.05 * s.n[:, 2])[:, None]


def rolled(s: Spots, turned: bool = False) -> np.ndarray:
    c = np.ones((len(s), 3)) * brushed(s, 0.04, 0.06)[:, None]
    v = s.extra["band"][:, 1]
    c = shade(c, (1.0 - s.open) * 0.80, PLUM)
    c = shade(c, 0.30 * noise(s.p, 0.018, 21).clip(0, 1), PLUM)
    c = seam(c, (v - 0.27) * 0.05, s.p, 0.7)
    if turned:
        c *= (0.92 + 0.06 * np.sin((s.p[:, 0] + s.p[:, 1] - s.p[:, 2]) * 2 * math.pi / 0.0042))[:, None]
    return c * (1.0 + 0.05 * s.n[:, 2])[:, None]


def jeans(s: Spots, worn: bool = True) -> np.ndarray:
    c = cloth(s, 1.15 if worn else 0.85, False)
    q = np.stack([np.abs(s.p[:, 0]), s.p[:, 1], s.p[:, 2]], -1)
    # Worn pale on the thighs' and knees' fronts and the seat, softly.
    pale = np.exp(-(((q[:, 0] - 0.078) / 0.034) ** 2 + ((q[:, 2] - 0.600) / 0.120) ** 2)) * smooth(0.0, 0.05, q[:, 1]) * 0.75
    pale += np.exp(-(((q[:, 0] - 0.080) / 0.030) ** 2 + ((q[:, 2] - 0.408) / 0.050) ** 2)) * smooth(0.0, 0.05, q[:, 1]) * 0.55
    pale += np.exp(-(((q[:, 0] - 0.060) / 0.040) ** 2 + ((q[:, 2] - 0.765) / 0.060) ** 2)) * smooth(0.0, -0.06, q[:, 1]) * 0.45
    c = lay(c, c * vec(1.16, 1.14, 1.09) + vec(0.035, 0.045, 0.055), 0.75 * pale * worn * (0.85 + 0.3 * noise(s.p, 0.012, 4)))
    # Seams down the outside and the inside of each leg, the fly, the front pockets, the back pockets.
    side = q[:, 1] + 0.006
    outer = np.where(q[:, 0] > 0.074 + 0.012 * smooth(0.8, 0.5, q[:, 2]), side, 1.0)
    c = seam(c, outer, s.p, 0.9)
    inner = np.where((q[:, 0] < 0.060) & (q[:, 2] < 0.70), side, 1.0)
    c = seam(c, inner, s.p, 0.6)
    front = q[:, 1] > 0.0
    c = seam(c, np.where(front & (q[:, 2] > 0.70), s.p[:, 0] - 0.001, 1.0), s.p, 0.8)
    fly = np.abs(np.hypot(s.p[:, 0] - 0.001, np.maximum(0.765 - s.p[:, 2], 0.0)) - 0.022)
    c = seam(c, np.where(front & (s.p[:, 0] > 0) & (s.p[:, 2] > 0.735), fly, 1.0), s.p, 0.7)
    pocket = np.hypot((q[:, 0] - 0.128) / 1.0, (q[:, 2] - 0.850) / 1.35) - 0.056
    c = seam(c, np.where(front & (q[:, 2] > 0.76), pocket, 1.0), s.p, 0.9)
    bx, bz = np.abs(q[:, 0] - 0.060) - 0.034, np.maximum(q[:, 2] - 0.800, 0.722 + 0.25 * np.abs(q[:, 0] - 0.060) * 0.5 - q[:, 2])
    back = np.maximum(bx, bz)
    c = seam(c, np.where(~front, back, 1.0), s.p, 0.9)
    return c


def motif(s: Spots) -> np.ndarray:
    """What is printed all over a coat or a shirt (person.motif). Paint can only darken the colour a part has in the mesh, so
    there the part has the print's light ink, and this lays the cloth's own darker colour (person.motif_ground) round it."""
    from folk_fabric import frac, laid_out
    ground = np.minimum(lin(s.person.motif_ground) / np.maximum(lin(s.person.colours["top"]), 1e-3), 1.0)
    n = len(s)
    ink, deep = np.zeros(n), np.zeros(n)
    if s.piece.name in ("top", "sleeves"):
        u, v = laid_out(s.p, s.person.on_sleeve(s.p))
        if s.person.motif == "waves":  # rows of rollers with their foam
            step, long = 0.056, 0.070
            row = np.floor(v / step)
            x = frac(u / long + 0.5 * (row % 2)) - 0.5
            y = (frac(v / step) - 0.5) * step
            crest = 0.0095 * np.cos(x * 2 * math.pi) + 0.0030 * np.cos(x * 4 * math.pi + 0.9)
            deep = 0.62 * smooth(0.0010, -0.0010, y - crest) * smooth(-0.0250, -0.0060, y)
            for off, wide, much in ((0.0, 0.0022, 1.0), (-0.0072, 0.0013, 0.75), (-0.0128, 0.0010, 0.45)):
                ink = np.maximum(ink, much * (1.0 - smooth(wide * 0.8, wide * 1.2, np.abs(y - crest - off))))
            curl = np.hypot((x - 0.13) * long, y - 0.0080)
            ink = np.maximum(ink, 0.9 * (1.0 - smooth(0.0010, 0.0017, np.abs(curl - 0.0052))) * (y > 0.0035))
        elif s.person.motif == "stars":  # a night sky: small stars, a few big ones, paler towards the hem
            for step, big, seed in ((0.0440, 0.0066, 1), (0.0250, 0.0026, 2)):
                i, j = np.floor(u / step), np.floor(v / step)
                h = i * 127.1 + j * 311.7 + seed * 74.7
                hx, hy, hz = (frac(np.sin(h * k) * 43758.5453) for k in (1.0, 1.37, 2.11))
                x, y = u - (i + 0.25 + 0.5 * hx) * step, v - (j + 0.25 + 0.5 * hy) * step
                r = big * (0.60 + 0.50 * hz)
                a, d = np.arctan2(x, y), np.hypot(x, y)
                points = np.abs(frac(a / (2 * math.pi) * (5.0 if seed == 1 else 4.0)) - 0.5) * 2.0
                ink = np.maximum(ink, (hz > 0.25) * (1.0 - smooth(0.90, 1.08, d / (r * (0.40 + 0.60 * points ** 1.3)))))
            deep = 0.45 * smooth(1.05, 0.55, s.p[:, 2]) + 0.12 * noise(s.p, 0.09, 95)
    c = np.ones((n, 3)) * ground
    c = shade(c, deep, vec(0.50, 0.42, 0.80) if s.person.motif == "stars" else vec(0.30, 0.50, 0.74))
    return lay(c, vec(1.0, 1.0, 1.0), ink)


def check_of(s: Spots):
    """A check that runs with the cloth: round and down the body, round and along each sleeve (None on a plain shirt)."""
    if not s.person.check:
        return None
    q = s.p
    ax = np.abs(q[:, 0])
    from folk_body import F
    arm = s.person.on_sleeve(s.p)
    side = np.where(q[:, 0] < 0, -1.0, 1.0)
    m = np.stack([ax, q[:, 1], q[:, 2]], -1)
    along = (m - F.shoulder) @ unit((F.elbow - F.shoulder)[None])[0]
    round_ = np.arctan2(m[:, 1] - (F.shoulder[1] + (F.elbow - F.shoulder)[1] * along / 0.222), (m[:, 0] - F.shoulder[0] - (F.elbow - F.shoulder)[0] * along / 0.222)) * 0.055
    u = np.where(arm > 0.5, round_, np.arctan2(q[:, 0], q[:, 1] + 0.0) * 0.125)
    v = np.where(arm > 0.5, along, q[:, 2])
    step = 0.047
    wide = lambda t, at, half: 1.0 - smooth(half * 0.92, half * 1.08, np.abs((t / step + at) % 1.0 - 0.5) * step)
    a, b = wide(u, 0.0, 0.0105), wide(v, 0.0, 0.0105)
    fine_a, fine_b = wide(u, 0.5, 0.0016), wide(v, 0.5, 0.0016)
    pattern = np.ones((len(s), 3))
    pattern = shade(pattern, 0.52 * a, vec(0.36, 0.40, 0.46))
    pattern = shade(pattern, 0.52 * b, vec(0.36, 0.40, 0.46))
    pattern = lay(pattern, vec(1.30, 1.24, 1.06), 0.55 * np.maximum(fine_a, fine_b))
    return pattern


def shirt(s: Spots) -> np.ndarray:
    """A sturdy checked shirt."""
    q = s.p
    ax = np.abs(q[:, 0])
    pattern = check_of(s)
    c = cloth(s, 0.95, True, pattern)
    # The shoulder's yoke and the sleeve's seam.
    yoke = np.where(q[:, 1] < 0, q[:, 2] - 1.150, q[:, 2] - 1.185 - 0.0)
    c = seam(c, np.where(ax < 0.145, yoke, 1.0), s.p, 0.6)
    armhole = (np.stack([ax, q[:, 1], q[:, 2]], -1) - vec(0.139, 0, 1.18)) @ unit(vec(0.96, 0.0, -0.26)[None])[0]
    c = seam(c, np.where(q[:, 2] > 1.04, armhole, 1.0), s.p, 0.75)
    return c


def hoodie(s: Spots) -> np.ndarray:
    q = s.p
    ax = np.abs(q[:, 0])
    c = cloth(s, 1.0, False)
    armhole = (np.stack([ax, q[:, 1], q[:, 2]], -1) - vec(0.143, 0, 1.18)) @ unit(vec(0.96, 0.0, -0.26)[None])[0]
    if s.piece.paint == "top":
        c = seam(c, np.where(q[:, 2] > 1.02, armhole, 1.0), s.p, 0.75)
        # The pocket for both hands, sewn on.
        low, high = 0.812, 0.918
        side = (ax - np.interp(q[:, 2], [low, low + 0.030, high], [0.094, 0.094, 0.056]))
        box = np.maximum(side, np.maximum(q[:, 2] - high, low - q[:, 2]))
        front = q[:, 1] > 0.02
        c = seam(c, np.where(front, box, 1.0), s.p, 1.0)
        c = shade(c, 0.32 * np.exp(-((np.maximum(box, 0.0) / 0.0050) ** 2)) * (box > 0) * front, PLUM)
        mouth = np.abs(side) * (q[:, 2] > low + 0.030)
        c = shade(c, 0.55 * np.exp(-((mouth / 0.0032) ** 2)) * (q[:, 2] > low + 0.030) * (q[:, 2] < high) * front, PLUM)
    else:
        c = seam(c, np.where(q[:, 1] < -0.09, s.p[:, 0], 1.0), s.p, 0.6)
    return c


def printed(s: Spots) -> np.ndarray:
    """The picture on a shirt's front (person.print_kind), in two inks: what the cloth's colour is multiplied by."""
    pattern = np.ones((len(s), 3))
    if s.person.print_paint is None:
        return pattern
    a, b = s.person.print_paint
    k = s.person.print_size
    x, z = s.p[:, 0] / k, (s.p[:, 2] - s.person.print_at) / k
    front = s.p[:, 1] > 0.02
    kind = s.person.print_kind
    blob = lambda u, v, ru, rv, soft=0.05: 1.0 - smooth(1.0 - soft, 1.0 + soft, np.hypot((x - u) / ru, (z - v) / rv))
    if kind == "hills":  # three hills under a sun
        in_disc = 1.0 - smooth(0.0365, 0.0377, np.hypot(x, z))
        far_hill = 1.0 - smooth(-0.0006, 0.0006, z - (0.004 - 1.05 * np.abs(x - 0.011) + 0.0045 * np.exp(-(((x - 0.011) / 0.004) ** 2)) * -1.0))
        near_hill = 1.0 - smooth(-0.0006, 0.0006, z - (-0.007 - 0.80 * np.abs(x + 0.013)))
        sun = 1.0 - smooth(0.0072, 0.0082, np.hypot(x + 0.011, z - 0.017))
        ink = np.ones((len(s), 3)) * b
        ink = lay(ink, vec(1.10, 1.06, 0.98), sun)
        ink = lay(ink, a * 1.35, far_hill)
        ink = lay(ink, a, near_hill)
        return lay(pattern, ink, in_disc * front)
    if kind == "paw":  # a paw's print
        pad = np.maximum(blob(0.0, -0.012, 0.0190, 0.0150), np.maximum(blob(0.0105, -0.0175, 0.0100, 0.0095), blob(-0.0105, -0.0175, 0.0100, 0.0095)))
        toes = np.max([blob(u, v, 0.0066, 0.0088) for u, v in ((-0.0215, 0.0065), (-0.0080, 0.0160), (0.0080, 0.0160), (0.0215, 0.0065))], 0)
        return lay(lay(pattern, a, pad * front), b, toes * front)
    if kind == "bolt":  # a flash in a ring
        ring = 1.0 - smooth(0.0030, 0.0036, np.abs(np.hypot(x, z) - 0.0320))
        corners = np.array([(0.0060, 0.0250), (-0.0125, -0.0030), (-0.0020, -0.0030), (-0.0070, -0.0250), (0.0130, 0.0045), (0.0025, 0.0045)])
        inside = np.zeros(len(s), bool)
        for (x0, z0), (x1, z1) in zip(corners, np.roll(corners, -1, 0)):
            inside ^= ((z0 > z) != (z1 > z)) & (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0)
        flash = inside.astype(float)
        return lay(lay(pattern, a, ring * front), b, flash * front)
    if kind == "cogs":  # a big and a small cog that turn each other
        def cog(u, v, r, teeth, start):
            far, at = np.hypot(x - u, z - v), np.arctan2(z - v, x - u)
            rim = r * (1.0 + 0.15 * np.tanh(4.0 * np.cos(teeth * at + start)))
            return (1.0 - smooth(-0.0005, 0.0005, far - rim)) * smooth(0.36 * r, 0.36 * r + 0.0010, far) * front
        return lay(lay(pattern, a, cog(0.0110, -0.0080, 0.0215, 8, 0.0)), b, cog(-0.0215, 0.0150, 0.0132, 6, 0.6))
    if kind == "leaf":  # a sprig of three leaves
        out = pattern
        for turn, u, v, ink in ((0.0, 0.0, 0.010, a), (0.85, 0.0135, -0.004, b), (-0.85, -0.0135, -0.004, b)):
            co, si = math.cos(turn), math.sin(turn)
            along, across = (x - u) * si + (z - v) * co, (x - u) * co - (z - v) * si
            t = np.clip((along + 0.0180) / 0.0360, 0, 1)
            leaf = 1.0 - smooth(-0.0005, 0.0005, np.abs(across) - 0.0115 * np.sin(t ** 0.8 * math.pi) ** 0.9 * (np.abs(along) < 0.0180))
            vein = 1.0 - smooth(0.0004, 0.0009, np.abs(across))
            out = lay(out, ink, leaf * front * (np.abs(along) < 0.0180))
            out = lay(out, ink * 1.7 + 0.05, 0.6 * vein * leaf * front)
        stem = (1.0 - smooth(0.0007, 0.0012, np.abs(x))) * (z < -0.006) * (z > -0.030)
        return lay(out, b, stem * front)
    raise ValueError(kind)


def tee(s: Spots) -> np.ndarray:
    return cloth(s, 0.8, False, printed(s))


def armhole_of(s: Spots) -> np.ndarray:
    m = np.stack([np.abs(s.p[:, 0]), s.p[:, 1], s.p[:, 2]], -1)
    return np.where(s.p[:, 2] > 1.03, (m - vec(0.141, 0, 1.18)) @ unit(vec(0.96, 0.0, -0.26)[None])[0], 1.0)


def plain_top(s: Spots) -> np.ndarray:
    """A T-shirt or a plain top: its print, the sleeves' seam, a stitched hem."""
    c = cloth(s, 0.85, True, printed(s) if s.piece.region == "top" else None)
    return seam(c, armhole_of(s), s.p, 0.65, False)


def jumper(s: Spots) -> np.ndarray:
    """Stripes that run round the body and the sleeves, in darker ink (person.stripes: how far apart, how wide, how many dark
    bands of one step, the ink)."""
    pattern = printed(s) if s.piece.name == "top" and s.person.print_on == "top" else np.ones((len(s), 3))
    if s.person.stripes is not None:
        from folk_body import F
        step, wide, ink = s.person.stripes
        m = np.stack([np.abs(s.p[:, 0]), s.p[:, 1], s.p[:, 2]], -1)
        arm = s.person.on_sleeve(s.p)
        along = (m - F.shoulder) @ unit((F.elbow - F.shoulder)[None])[0]
        v = np.where(arm > 0.5, along + 0.012, 1.205 - s.p[:, 2])
        d = np.abs((v / step) % 1.0 - 0.5) * step
        pattern = lay(pattern, np.asarray(ink), 1.0 - smooth(wide * 0.5 - 0.0004, wide * 0.5 + 0.0004, d))
    if s.piece.name == "vest" and s.person.diamonds is not None:  # rows of diamonds with a thin line through them
        u, v = np.arctan2(s.p[:, 0], s.p[:, 1]) * 0.150 / 0.052, (s.p[:, 2] - 0.80) / 0.078
        du, dv = np.abs((u + 0.5) % 1.0 - 0.5), np.abs((v + 0.5) % 1.0 - 0.5)
        ink = np.asarray(s.person.diamonds)
        pattern = lay(pattern, ink, 1.0 - smooth(0.485, 0.515, du + dv))
        lines = np.minimum(np.abs(((u + v + 0.5) % 1.0) - 0.5), np.abs(((u - v + 0.5) % 1.0) - 0.5))
        pattern = lay(pattern, ink * 0.75, 0.8 * (1.0 - smooth(0.018, 0.034, lines)))
    c = cloth(s, 0.85, True, pattern)
    knit = np.cos(s.p[:, 2] * 2 * math.pi / 0.0052)
    c *= (1.0 + 0.012 * knit)[:, None]
    return seam(c, armhole_of(s), s.p, 0.65, False)


def jacket(s: Spots) -> np.ndarray:
    c = cloth(s, 1.0, True)
    c *= (1.0 + 0.010 * noise(s.p, 0.006, 41))[:, None]
    q = s.p
    ax = np.abs(q[:, 0])
    c = seam(c, armhole_of(s), q, 0.95)
    c = seam(c, np.where(ax < 0.138, np.where(q[:, 1] < 0, q[:, 2] - 1.128, q[:, 2] - 1.114), 1.0), q, 0.9)
    for x0, lean in ((0.072, 0.10), (0.104, 0.16)):  # the long seams down the front from the pockets
        c = seam(c, np.where((q[:, 1] > 0.02) & (q[:, 2] < 1.050) & (ax < 0.15), ax - x0 + lean * (1.050 - q[:, 2]) * 0.35, 1.0), q, 0.7)
    return seam(c, np.where((q[:, 1] < -0.02) & (q[:, 2] < 1.128) & (ax < 0.12), ax - 0.055 - 0.05 * (q[:, 2] - 0.8), 1.0), q, 0.7)


def vest(s: Spots) -> np.ndarray:
    c = np.ones((len(s), 3)) * brushed(s, 0.05, 0.04)[:, None]
    valley = 1.0 - np.abs(np.sin(s.p[:, 2] * math.pi / 0.066)) ** 0.7
    c = shade(c, 0.60 * valley ** 1.6 * (s.p[:, 2] < 1.215), PLUM)
    pucker = noise(np.stack([np.arctan2(s.p[:, 0], s.p[:, 1]) * 0.14, s.p[:, 2] * 0.25, 0 * s.p[:, 0]], -1), 0.0075, 51)
    c = shade(c, 0.30 * np.clip(pucker, 0, 1) * valley ** 0.6, PLUM)
    c = shade(c, (1.0 - s.open) * 0.85, PLUM)
    return c * (1.0 + 0.10 * s.n[:, 2])[:, None]


def glass(s: Spots) -> np.ndarray:
    """Goggles' glass: dark at the edge, the sky in it, a streak of light."""
    u, v = s.uv[:, 0], s.uv[:, 1]
    c = np.ones((len(s), 3)) * (0.72 + 0.35 * smooth(-0.02, 0.02, v))[:, None]
    return lay(c, vec(1.5, 1.5, 1.5), 0.85 * np.exp(-(((u + v * 0.55 + 0.004) / 0.0030) ** 2)) + 0.6 * np.exp(-(((u + v * 0.55 - 0.004) / 0.0013) ** 2)))


def zipper(s: Spots) -> np.ndarray:
    u, z = s.extra["zip"][:, 0], s.extra["zip"][:, 1]
    c = plain(s)
    teeth = 0.5 + 0.5 * np.sign(np.sin(z * 2 * math.pi / 0.0052))
    c = shade(c, 0.55 * (np.abs(u) < 0.30) * (1.0 - teeth), vec(0.35, 0.32, 0.36))
    return shade(c, 0.45 * np.exp(-(((np.abs(u) - 0.42) / 0.08) ** 2)), PLUM)


def denim(s: Spots) -> np.ndarray:
    """A bib, a strap, a belt of the same cloth as what they are sewn to, with stitches along their edges."""
    c = np.ones((len(s), 3)) * (1.0 + 0.012 * noise(s.p, 0.005, 61) + 0.05 * s.n[:, 2])[:, None]
    c = shade(c, (1.0 - s.open) * 0.38, PLUM)  # little: a belt lies in the shade of what bags over it all round
    if "stitch" in s.extra:
        c = seam(c, s.extra["stitch"] - 0.0042, s.p, 0.85)
    if "band" in s.extra:
        v = s.extra["band"][:, 1]
        c = seam(c, (v - 0.36) * 0.05, s.p, 0.7)
    return c


def apron(s: Spots) -> np.ndarray:
    c = plain(s)
    c = shade(c, 0.16 * np.clip(noise(s.p * vec(1.0, 1.0, 0.12), 0.030, 33), 0, 1), PLUM)  # it falls in a few long soft folds
    return seam(c, s.extra["stitch"] - 0.0060, s.p, 0.85)


def knitted_edge(s: Spots) -> np.ndarray:
    """A cardigan's ribbed border: ribs across it."""
    c = plain(s)
    along = s.uv[:, 1] if s.uv is not None else s.p[:, 2]
    c = shade(c, 0.30 * (0.5 - 0.5 * np.cos(along * 2 * math.pi / 0.0062)) ** 1.4, PLUM)
    return shade(c, 0.35 * smooth(0.0030, 0.0, s.extra["stitch"]), PLUM)


def knit_cap(s: Spots) -> np.ndarray:
    c = plain(s)
    turn = np.arctan2(s.head[:, 0], s.head[:, 1] + 0.018)
    return shade(c, 0.32 * (0.5 - 0.5 * np.cos(turn * 44.0)) ** 1.5 * smooth(0.150, 0.120, s.head[:, 2]), PLUM)


def sock(s: Spots) -> np.ndarray:
    c = plain(s)
    z = s.p[:, 2]
    c *= (0.97 + 0.03 * np.cos(np.arctan2(np.abs(s.p[:, 0]) - 0.081, s.p[:, 1]) * 34.0))[:, None]
    if s.person.sock_ink is not None:
        top = s.person.sock_top
        for at in (0.024, 0.038):
            c = lay(c, c * np.asarray(s.person.sock_ink), 1.0 - smooth(0.0042, 0.0050, np.abs(z - top + at)))
    for at, h in ((0.112, 0.004), (0.130, 0.004), (0.150, 0.0035)):
        c = shade(c, 0.28 * np.exp(-(((z - at - 0.006 * s.n[:, 1]) / h) ** 2)), PLUM)
    return c


def cap_cloth(s: Spots) -> np.ndarray:
    c = plain(s)
    turn = np.arctan2(s.head[:, 0], s.head[:, 1] + 0.016)
    from folk_styles import cap_rim
    six = np.abs(((turn / (2 * math.pi) * 6.0) % 1.0) - 0.5) * (2 * math.pi / 6.0) * np.hypot(s.head[:, 0], s.head[:, 1] + 0.016)
    six = (np.pi / 6.0) * np.hypot(s.head[:, 0], s.head[:, 1] + 0.016) - six
    c = seam(c, six, s.p, 0.8)
    c = seam(c, s.head[:, 2] - cap_rim(turn) - 0.013, s.p, 0.6)
    return c


def brim(s: Spots) -> np.ndarray:
    c = plain(s)
    r = np.hypot(s.head[:, 0], s.head[:, 1] + 0.016)
    for at in (0.150, 0.164, 0.178, 0.192):
        c = seam(c, r - at, s.p, 0.45)
    return c


def badge(s: Spots) -> np.ndarray:
    """The patch on a cap: a leaf in a ring (person.badge_ink)."""
    c = plain(s)
    u, v = s.extra["badge"][:, 0], s.extra["badge"][:, 1]
    r = np.hypot(u, v)
    ink = np.asarray(s.person.badge_ink)
    c = lay(c, c * ink, 1.0 - smooth(0.035, 0.050, np.abs(r - 0.86)))
    co = math.sqrt(0.5)
    along, across = (u + v) * co, (u - v) * co
    t = np.clip((along + 0.64) / 1.28, 0, 1)
    leaf = (1.0 - smooth(-0.02, 0.02, np.abs(across) - 0.36 * np.sin(t ** 0.8 * math.pi) ** 0.9)) * (np.abs(along) < 0.64)
    vein = (1.0 - smooth(0.018, 0.040, np.abs(across))) * (np.abs(along) < 0.70)
    c = lay(c, c * ink, leaf)
    return lay(c, plain(s), vein * leaf)


def skirt(s: Spots) -> np.ndarray:
    lift, down = s.extra["pleat"], s.extra["down"]
    c = np.ones((len(s), 3)) * brushed(s, 0.08, 0.045)[:, None]
    c = shade(c, 0.72 * (1.0 - smooth(0.0, 0.62, lift)) * (0.35 + 0.65 * down), PLUM)
    c *= (1.0 + 0.10 * smooth(0.72, 1.0, lift))[:, None]
    c = shade(c, (1.0 - s.open) * 0.75, PLUM)
    return c


def plain(s: Spots) -> np.ndarray:
    c = np.ones((len(s), 3)) * brushed(s, 0.05, 0.035)[:, None]
    c = shade(c, (1.0 - s.open) * 0.80, PLUM)
    return c * (1.0 + 0.05 * s.n[:, 2])[:, None]


def pocket(s: Spots) -> np.ndarray:
    c = plain(s)
    c = shade(c, 0.22 * np.clip(noise(s.p, 0.03, 31), 0, 1), PLUM)
    if "stitch" in s.extra:
        c = seam(c, s.extra["stitch"] - 0.0042, s.p, 0.75)
    return c


def leggings(s: Spots) -> np.ndarray:
    c = plain(s)
    from folk_body import F
    knee = np.exp(-(((s.p[:, 2] - F.knee[2]) / 0.045) ** 2))
    c *= (1.0 + 0.10 * knee * (s.n[:, 1] > 0) * np.clip(s.n[:, 1], 0, 1))[:, None]
    for z, h in ((0.112, 0.004), (0.128, 0.004), (0.145, 0.0035)):
        c = shade(c, 0.35 * np.exp(-(((s.p[:, 2] - z - 0.006 * s.n[:, 1]) / h) ** 2)), PLUM)
    return shade(c, 0.25 * np.exp(-(((s.p[:, 2] - F.knee[2] + 0.01) / 0.012) ** 2)) * (s.n[:, 1] < -0.2), PLUM)


def shoe(s: Spots) -> np.ndarray:
    q = s.extra["shoe"]
    c = np.ones((len(s), 3)) * brushed(s, 0.03, 0.05)[:, None]
    c = shade(c, (1.0 - s.open) * 0.85, PLUM)
    c *= (1.0 + 0.10 * s.n[:, 2])[:, None]
    x, y, z = q[:, 0] - 0.003, q[:, 1], q[:, 2]
    style = s.person.shoes
    # Scuffed a little lighter on the toe and at the heel, darker where it meets the sole.
    c = shade(c, 0.34 * smooth(0.036, 0.024, z), PLUM)
    c *= (1.0 + 0.07 * smooth(0.085, 0.125, y) * (0.6 + 0.8 * noise(q, 0.012, 91)))[:, None]
    bend = np.exp(-(((y - 0.078 + 0.10 * np.abs(x)) / 0.0024) ** 2)) + 0.7 * np.exp(-(((y - 0.088 + 0.14 * np.abs(x)) / 0.0020) ** 2))
    if style in ("slip", "strap"):
        c = shade(c, 0.26 * bend * (z > 0.035), PLUM)  # where the foot bends it
        heel = y + 0.022 + 0.30 * (z - 0.05)
        c = panel(c, np.where(z > 0.02, heel, 1.0), s.p)
        if style == "slip":  # the elastic at its sides
            side = np.maximum(np.abs(y - 0.022) - 0.018 * smooth(0.040, 0.080, z), 0.040 - z)
            on = (1.0 - smooth(-0.001, 0.001, side)) * (np.abs(x) > 0.024)
            c = shade(c, 0.55 * on, vec(0.45, 0.42, 0.48))
            c = shade(c, 0.45 * on * (0.5 + 0.5 * np.cos(y * 2 * math.pi / 0.0036)), vec(0.5, 0.48, 0.55))
            return panel(c, np.where(z > 0.03, y - 0.055 - 0.4 * np.abs(x), 1.0), s.p)
        return c
    # The eyestay's edge beside the laces, the heel's counter, the panel over the toes, the tongue between the laces.
    stay = np.abs(x) - (0.0225 + 0.10 * np.clip(0.075 - y, 0, 0.1) * 0.25)
    c = panel(c, np.where((y < 0.086) & (y > -0.004) & (z > 0.045), stay, 1.0), s.p)
    heel = y + 0.022 + 0.30 * (z - 0.05)
    c = panel(c, np.where(z > 0.02, heel, 1.0), s.p)
    mud = z - 0.040 - 0.016 * smooth(0.050, 0.110, y) - 0.010 * smooth(0.0, -0.05, y)
    c = panel(c, np.where(y > -0.018, mud, 1.0), s.p)
    tongue = (np.abs(x) < 0.0170) & (y < 0.082) & (z > 0.045)
    c = shade(c, 0.34 * tongue, PLUM)
    eyelets, rings = 0.0, 0.0
    for ly in (0.074, 0.060, 0.046, 0.032):
        d = np.hypot(np.abs(x) - 0.0195, y - ly + 0.004)
        eyelets = np.maximum(eyelets, 1.0 - smooth(0.0018, 0.0024, d))
        rings = np.maximum(rings, np.exp(-(((d - 0.0032) / 0.0008) ** 2)))
    c = lay(c, vec(1.05, 1.02, 0.95), 0.55 * rings * (z > 0.045))
    return lay(c, vec(0.22, 0.20, 0.22), eyelets * (z > 0.045))


def panel(c: np.ndarray, d: np.ndarray, p: np.ndarray) -> np.ndarray:
    """One piece of a shoe laid over the next where d is 0: a dark step, and two rows of stitches on the upper one."""
    c = shade(c, 0.60 * np.exp(-((np.maximum(-d, 0.0) / 0.0012) ** 2)) * (d < 0.0006) * (d > -0.004), PLUM)
    run = np.sin((p[:, 0] * 0.9 + p[:, 1] * 1.1 + p[:, 2] * 1.0) * 2 * math.pi / 0.0052)
    rows = np.exp(-(((d - 0.0022) / 0.0006) ** 2)) + np.exp(-(((d - 0.0044) / 0.0006) ** 2))
    return lay(c, c * 1.05 + 0.24, 0.70 * np.clip(rows, 0, 1) * smooth(-0.3, 0.2, run))


def sole(s: Spots) -> np.ndarray:
    """Rubber: its line of colour, a groove, small ribs round the toe and the heel."""
    c = np.ones((len(s), 3)) * brushed(s, 0.03, 0.03)[:, None]
    c = shade(c, (1.0 - s.open) * 0.45, vec(0.62, 0.56, 0.60))
    z = s.p[:, 2]
    from folk_body import shoe_axes
    at, turn = shoe_axes()
    q = (np.stack([np.abs(s.p[:, 0]), s.p[:, 1], z], -1) - at) @ turn
    round_ = np.arctan2(q[:, 0] - 0.003, q[:, 1] - np.clip(q[:, 1], -0.020, 0.090))
    ends = np.maximum(smooth(0.092, 0.108, q[:, 1]), smooth(-0.026, -0.040, q[:, 1]))
    ribs = (0.5 + 0.5 * np.cos(round_ * 46.0)) ** 2
    c = shade(c, 0.34 * ribs * ends * (z < 0.0185) * (z > 0.004), PLUM)
    c = lay(c, np.asarray(s.person.sole_line), 1.0 - smooth(0.0010, 0.0017, np.abs(z - 0.0205)))
    return shade(c, 0.36 * np.exp(-(((z - 0.0050) / 0.0014) ** 2)), PLUM)


def hair(s: Spots) -> np.ndarray:
    """Strands: each lock lighter along its ridge and at its tip, dark at its root and between the locks, a soft band of sky light on
    top. Where locks melt together their paint does too."""
    n = len(s)
    total, tone, edge, sheen = np.full(n, 1e-9), np.zeros(n), np.zeros(n), np.zeros(n)
    h = unit(vec(0.0, 0.62, 0.78)[None])[0]
    facing = smooth(0.50, 0.95, np.clip(s.high_n @ h, 0, 1))
    for i, idx, d, across, along, way in s.person.hair.over(s.head):
        w = np.exp(-np.clip(d + 0.004, 0.0, 1.0) / 0.0011)
        strand = np.stack([across * 3.6 + i * 7.31, along * 1.2 + i * 5.7], -1)
        fine = noise(strand, 0.30, 13) * 0.55 + noise(strand * np.array([2.1, 1.0]), 0.30, 14) * 0.45
        broad = noise(strand, 1.05, 15)
        hairs = noise(strand * np.array([5.2, 1.6]), 0.30, 16)  # single hairs over the strands
        tone[idx] += w * (0.36 * fine + 0.17 * hairs + 0.13 * broad + 0.05 * math.sin(i * 2.4) - 0.07 * (1.0 - smooth(0.0, 0.35, along)) + 0.09 * smooth(0.55, 1.0, along))
        edge[idx] += w * smooth(0.60, 1.05, np.abs(across))
        turn = np.abs(way @ h)
        sheen[idx] += w * np.exp(-(((turn + 0.12 * fine - 0.14) / 0.25) ** 2)) * (0.75 + 0.7 * fine + 0.5 * hairs)
        total[idx] += w
    share = np.clip(total / 0.02, 0.0, 1.0)
    if s.person.hair.short:  # cropped: fine coils instead of strands, thinner at the sides
        fine = noise(s.head, 0.0032, 71) * 0.6 + noise(s.head, 0.0017, 72) * 0.5
        side = 1.0 - smooth(0.030, 0.062, s.head[:, 2] + 0.02 * (np.abs(s.head[:, 0]) < 0.05))
        c = np.ones((n, 3)) * (1.0 + 0.34 * fine + 0.16 * side)[:, None]
        c = lay(c, c + vec(0.16, 0.13, 0.11), 0.7 * facing * (0.6 + 0.6 * fine))
        return np.minimum(shade(c, (1.0 - s.open) * 0.85, vec(0.46, 0.36, 0.38)), 1.6)
    tone, edge, sheen = tone / total * share, edge / total * share, sheen / total * share * facing
    c = np.ones((n, 3)) * (1.0 + tone)[:, None]
    c = shade(c, 0.45 * edge, vec(0.58, 0.46, 0.46))
    c = shade(c, 0.62 * np.clip(-s.fold, 0, 1), vec(0.46, 0.36, 0.40))
    c *= (1.0 + 0.16 * np.clip(s.fold, 0, 1))[:, None]
    c = shade(c, (1.0 - s.open) * 0.90, vec(0.46, 0.36, 0.38))
    return np.minimum(lay(c, c * 1.10 + vec(0.62, 0.52, 0.42), 0.80 * np.clip(sheen, 0, 1)), 1.6)


def brow(s: Spots) -> np.ndarray:
    u, v = s.uv[:, 0], s.uv[:, 1]
    line = noise(np.stack([u * 900 * 0.25 + v * 700, v * 0 + u * 60], -1), 1.0, 5)
    return np.ones((len(s), 3)) * (0.92 + 0.13 * line)[:, None]


def flat(code: str):
    return lambda s: shade(np.ones((len(s), 3)) * lin(code), (1.0 - s.open) * 0.45, vec(0.7, 0.55, 0.6))


def tooth(s: Spots) -> np.ndarray:
    c = np.ones((len(s), 3)) * lin("fbf4ea")
    return shade(c, 0.40 * smooth(0.010, 0.018, np.abs(s.head[:, 0])), vec(0.7, 0.55, 0.55))


def cap(s: Spots) -> np.ndarray:
    """The toe's rubber or leather: a sewn edge, a few scuffs."""
    c = np.ones((len(s), 3)) * brushed(s, 0.03, 0.04)[:, None]
    c = shade(c, (1.0 - s.open) * 0.45, vec(0.62, 0.56, 0.60))
    c *= (1.0 + 0.06 * s.n[:, 2])[:, None]
    c = shade(c, 0.12 * np.clip(noise(s.p, 0.009, 92), 0, 1), PLUM)
    if "edge" in s.extra:
        c = shade(c, 0.45 * smooth(0.10, 0.0, s.extra["edge"]), PLUM)
        run = np.sin(s.extra["along"] * 2 * math.pi * 17.0)
        c = lay(c, c * 0.72, 0.75 * np.exp(-(((s.extra["edge"] - 0.20) / 0.035) ** 2)) * smooth(-0.3, 0.2, run))
    return shade(c, 0.25 * smooth(0.040, 0.026, s.p[:, 2]), PLUM)


HANDS = {"skin": skin, "ear": skin, "rim": skin, "hand": skin, "eye": eye, "dark": flat("1f1210"), "hollow": flat("4a1719"), "tongue": flat("cf6a62"), "tooth": tooth,
         "top": hoodie, "hood": hoodie, "shirt": shirt, "under": tee, "jeans": jeans, "skirt": skirt, "skirt_in": lambda s: shade(plain(s), 0.6 * np.ones(len(s)), PLUM), "pocket": pocket, "rib": ribbed,
         "rolled": rolled, "tee": plain_top, "plain_top": plain_top, "jumper": jumper, "jacket": jacket, "vest": vest, "zip": zipper, "chino": lambda s: jeans(s, False), "joggers": lambda s: jeans(s, False),
         "bib": denim, "apron": apron, "strap_knit": knitted_edge, "knit_cap": knit_cap, "strap": denim, "belt": denim, "sock": sock, "cap_cloth": cap_cloth, "brim": brim, "badge": badge, "frame": plain, "plain": plain, "collar_round": pocket, "brass": flat("c99a45"),
          "turnup": lambda s: rolled(s, True), "collar": lambda s: shade(cloth(s, 0.6), 0.42 * np.ones(len(s)), vec(0.50, 0.56, 0.60)), "leggings": leggings, "shoe": shoe, "shoe_lining": plain, "sole": sole, "cap": cap, "lace": plain, "cord": plain,
         "hair": hair, "strands": strands, "whisker": whisker, "acetate": acetate, "brow": brow, "glass": glass, "button": flat("5b3a26"), "button_dark": flat("6a666c"), "scrunchie": plain}
CLOTH = {"top": "fleece", "hood": "fleece", "shirt": "cotton", "under": "jersey", "tee": "jersey", "plain_top": "jersey", "jumper": "knit", "jacket": "denim", "vest": "nylon", "jeans": "denim", "chino": "chino",
         "joggers": "chino", "turnup": "denim", "skirt": "chino", "bib": "denim", "strap": "denim", "belt": "denim", "apron": "cotton", "cap_cloth": "cotton", "brim": "cotton", "knit_cap": "cable", "scrunchie": "velvet",
         "collar": "cotton", "collar_round": "cotton", "rolled": "cotton", "pocket": "cotton", "shoe": "canvas", "denim": "denim", "hide": "leather"}
"""What each kind of piece is made of (folk_fabric.CLOTHS), where the person does not say otherwise (Person.cloths)."""
LEGS = ("jeans", "chino", "joggers", "turnup")


def cloth_of(piece: Piece, person) -> str:
    kind = person.cloths.get(piece.name.split(".")[0], person.cloths.get(piece.paint, CLOTH.get(piece.paint, "")))
    if piece.paint == "pocket" and "pocket" not in person.cloths:  # as what it is sewn on
        kind = person.cloths.get(person.outer, CLOTH.get(person.outer, kind))
    if kind == "canvas":
        kind = "cotton" if person.shoes in ("trainer", "strap", "slip") else "leather"
    return kind


RELIEF = {"top": 0.15, "hood": 0.25, "shirt": 0.28, "under": 0.22, "jeans": 0.32, "hair": 0.85, "strands": 0.85, "tee": 0.22, "plain_top": 0.22, "jumper": 0.18, "jacket": 0.28, "chino": 0.25, "joggers": 0.28, "vest": 0.45, "skirt": 0.25, "denim": 0.22}
"""How much of the folds' own shape goes into the normal texture."""


def paint(pieces: list, uvs: list, size: int, person) -> tuple:
    """(colour, normal) as (size, size, 3) pictures, 0 to 1, the colour in sRGB, the first row at the bottom."""
    from scipy.spatial import cKDTree
    texels = Texels(size, uvs, pieces)
    strides = bool(person.hands)
    at, an, all_open, owner, on_leg = creases(pieces, strides=strides)
    colour = np.zeros((size, size, 3))
    normal = np.zeros((size, size, 3)) + vec(0.5, 0.5, 1.0)
    for n, piece in enumerate(pieces):
        yy, xx, tri, w = texels.of(n)
        if len(yy) == 0:
            continue
        f = piece.faces[tri]
        p = (piece.points[f] * w[:, :, None]).sum(1)
        nn = unit((piece.normals[f] * w[:, :, None]).sum(1))
        # Only the piece's own points tell: what lies right under it is dark, and would shine through as stains.
        mine = np.nonzero(owner == n)[0]
        if len(mine) < 24:
            mine = np.arange(len(at))
        open_ = all_open[mine]
        turned = 0.040 if "back" in piece.extra else 0.012  # of thin cloth only its own side: the dark inside of a fold is a stain outside
        near, spot = [at[mine], an[mine] * turned], [p, nn * turned]
        if strides:  # nor may it look over to the other leg: that one's lining looks the same way as this one's inner side, 2 cm behind it
            near.append(on_leg[mine][:, None] * 0.040)
            spot.append((leg_of(piece)[f] * w).sum(1)[:, None] * 0.040)
        d, i = cKDTree(np.concatenate(near, 1)).query(np.concatenate(spot, 1), k=8, workers=-1)
        ww = 1.0 / (d + 0.0015)
        s = Spots(piece, tri, w, (open_[i] * ww).sum(1) / ww.sum(1), person)
        s.head = person.in_head(s.p)
        s.lamp = -1.0 if piece.name.endswith(".R") else 1.0  # the light in both eyes lies on the same side
        painted = (person.hands.get(piece.paint) or HANDS[piece.paint])(s)
        if person.motif and piece.region == "top":
            painted = painted * motif(s)
        made_of = cloth_of(piece, person)
        weave = None
        if made_of:
            arm = np.zeros(len(yy)) if piece.name.split(".")[0] in ("vest", "skirt", "shoe", "apron", "bib") or piece.paint in LEGS else person.on_sleeve(s.p)
            weave = Weave(made_of, s.p, arm, piece.paint in LEGS)
            painted = weave.painted(painted, PLUM)
        colour[yy, xx] = painted * level_of(piece.region)
        much = s.carved or RELIEF.get(piece.paint, 0.0)
        if much > 0.0 or weave is not None:
            uv = uvs[n].reshape(-1, 3, 2)[tri]
            q = piece.points[f]
            e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
            d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
            det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
            t = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * np.sign(det)[:, None]
            t = unit(t - s.n * (t * s.n).sum(1)[:, None])
            b = np.cross(s.n, t) * np.sign(det)[:, None]
            want = unit(s.n * (1.0 - much) + s.high_n * much)
            if weave is not None:
                want = unit(want - t * weave.slope(t)[:, None] - b * weave.slope(b)[:, None])
            normal[yy, xx] = np.stack([(want * t).sum(1), (want * b).sum(1), np.maximum((want * s.n).sum(1), 0.2)], -1) * 0.5 + 0.5
    have = texels.mark >= 0
    print("FOLK paint: %.0f %% of the texture is used" % (100.0 * have.mean()))
    return srgb(spread(colour, have)), spread(normal, have)
