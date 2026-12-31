"""What the townsfolk wear (build_folk.py): each garment falls on the body (folk_cloth.py) and gets its bands, collar,
pockets, buttons and cords; pleated skirts, leggings and socks are laid on by measure. Everything is made for the right
side or whole, standing as folk_body.Frame does.
"""

import math

import numpy as np

import folk_body as body
import folk_cloth as cloth
import folk_sdf as sdf
from folk_body import F, X, Y, Z, lofted, skin_weights, stick, tube_rows
from folk_head import ribbon
from folk_mesh import Piece, smooth_normals, thinned
from folk_sdf import capsule, chain, cut, ease, ellipsoid, join, unit, vec

NECK_MIDDLE = vec(0.0, -0.006, 1.262)


def both(p: np.ndarray) -> np.ndarray:
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return q


_body: list = []


def collider(dressed: int = 0) -> tuple:
    """The body the clothes fall on; dressed: 1 in its jeans, 2 in a T-shirt over them, 3 in wide shorts."""
    if not _body:
        in_jeans = lambda p: join(body.body_field(p), trouser_field(p, 0.013, 0.020, 0.028), 0.01)
        in_tee = lambda p: join(in_jeans(p), np.maximum(top_field(p, 0.016, 0.034, (0.013, 0.016, 0.0), 0.55), 0.745 - p[:, 2]), 0.02)
        in_shorts = lambda p: join(body.body_field(p), np.maximum(shorts_field(p, 0.006), 0.500 - p[:, 2]), 0.01)
        for field in (body.body_field, in_jeans, in_tee, in_shorts):
            _body.append(sdf.solid(field, (-0.42, -0.19, 0.02), (0.42, 0.19, 1.30), 0.012)[:2])
    return _body[dressed]


def rim_distance(points: np.ndarray, faces: np.ndarray) -> np.ndarray:
    from scipy.spatial import cKDTree
    rim = np.concatenate([np.array(l) for l in cloth.rims_of(faces) if len(l) > 8])
    return cKDTree(points[rim]).query(points)[0]


def worn(name: str, points, faces, region: str, triangles: int, even: float = 0.55, lining: float = 0.0, thick: float = 0.0035, detail: float = 1.0, paint: str = "") -> Piece:
    """The fallen cloth as a Piece of about `triangles`: its folds stay in the shape and, finer, in `high` for the paint;
    its shading normals are evened out by `even`, so that the toon light's edge stays clean. lining: how far in from an
    open edge its inside shows."""
    hp, hf = cloth.finer(points, faces, 1)
    hn = smooth_normals(hp, hf)
    calm = cloth.relaxed(hp, hf, 0)
    e = cloth.edges_of(hf)
    soft = hn.copy()
    for _ in range(26):
        total = soft * 2.0
        np.add.at(total, e[:, 0], soft[e[:, 1]])
        np.add.at(total, e[:, 1], soft[e[:, 0]])
        soft = unit(total)
    low, lf = thinned(hp, hf, triangles)
    from scipy.spatial import cKDTree
    _, near = cKDTree(hp).query(low)
    normals = unit(hn[near] * (1.0 - even) + soft[near] * even)
    piece = Piece(name, low, lf, normals, region, None, detail, paint)
    piece.high = (hp, hf, hn, soft)
    piece.extra["rim"] = rim_distance(low, lf)
    part = None
    if region in ("top", "under") and _sleeve:
        d, i = cKDTree(_sleeve[0]).query(low, k=3)
        w = 1.0 / (d + 1e-4)
        part = (_sleeve[1][i] * w).sum(1) / w.sum(1)
    piece.bones = skin_weights(low, part)
    if lining > 0.0:
        piece = lined(piece, lining, thick)
    return piece


def lined(piece: Piece, wide: float, thick: float) -> Piece:
    """The cloth with a thickness at its open edges, and its inside within `wide` of them."""
    n = len(piece.points)
    inner = piece.points - piece.normals * thick
    keep = (piece.extra["rim"][piece.faces] < wide).any(1)
    back = piece.faces[keep][:, ::-1] + n
    edge = []
    for loop in cloth.rims_of(piece.faces):
        for a, b in zip(loop, loop[1:] + loop[:1]):
            edge += [(b, a, a + n), (b, a + n, b + n)]
    out = Piece(piece.name, np.concatenate([piece.points, inner]), np.concatenate([piece.faces, back, np.array(edge)]), np.concatenate([piece.normals, -piece.normals]), piece.region, None, piece.detail, piece.paint)
    out.high = piece.high
    out.extra = {k: np.concatenate([v, v]) for k, v in piece.extra.items()}
    out.extra["inside"] = np.concatenate([np.zeros(n), np.ones(n)])
    out.bones = {k: np.concatenate([w, w]) for k, w in piece.bones.items()}
    used = np.unique(out.faces)
    new = np.full(len(out.points), -1)
    new[used] = np.arange(len(used))
    out.faces = new[out.faces]
    out.points, out.normals = out.points[used], out.normals[used]
    out.extra = {k: v[used] for k, v in out.extra.items()}
    out.bones = {k: w[used] for k, w in out.bones.items()}
    return out


def band(name: str, loop: np.ndarray, way: np.ndarray, tall: float, thick: float, region: str = "trim", around: int = 30, paint: str = "rib", grow: float = 0.0, turned_in: float = 0.014, shut: float = 0.0) -> Piece:
    """A knitted band round an opening: `loop` its middle line, `way` along the limb or body, out of the opening. shut: its inside closes
    round the limb at this radius, so that nobody sees up the sleeve (0: open)."""
    loop = np.asarray(loop)
    middle = loop.mean(0)
    u = unit(np.cross(way, vec(0.3, 0.9, 0.2)))
    v = np.cross(way, u)
    rel = loop - middle
    a = np.arctan2(rel @ v, rel @ u)
    order = np.argsort(a)
    t = np.linspace(-math.pi, math.pi, around, endpoint=False)
    r = np.interp(t, a[order], np.hypot(rel @ u, rel @ v)[order], period=2 * math.pi)
    h = np.interp(t, a[order], (rel @ way)[order], period=2 * math.pi)
    for _ in range(3):
        r = 0.5 * r + 0.25 * (np.roll(r, 1) + np.roll(r, -1))
        h = 0.5 * h + 0.25 * (np.roll(h, 1) + np.roll(h, -1))
    rows = []
    for up, out in ((-0.50, -0.25), (-0.46, 0.70), (-0.25, 1.0), (0.10, 1.0), (0.38, 0.88), (0.50, 0.40), (0.46, -0.45), (0.46 - turned_in / tall, -0.75)):
        rr = r + thick * out + grow * (up + 0.5)
        rows.append(middle + (np.cos(t) * rr)[:, None] * u + (np.sin(t) * rr)[:, None] * v + (h + up * tall)[:, None] * way)
    if shut > 0.0:
        rows.append(middle + (np.cos(t) * shut)[:, None] * u + (np.sin(t) * shut)[:, None] * v - (0.35 * tall) * way)
    piece = lofted(name, np.array(rows), None, region, skin_weights, 1.0, paint)
    outward = piece.points - middle - ((piece.points - middle) @ way)[:, None] * way
    if (outward * piece.normals)[: 5 * (around + 1)].sum() < 0.0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    piece.extra["band"] = np.stack([np.tile(np.linspace(0, 1, around + 1), len(rows)), np.repeat(np.linspace(0, 1, len(rows)), around + 1)], -1)
    return piece


def loop_near(points, faces, spot) -> np.ndarray:
    """The open edge whose middle is nearest `spot`."""
    loops = [np.array(l) for l in cloth.rims_of(faces) if len(l) > 8]
    return min((points[l] for l in loops), key=lambda l: np.linalg.norm(l.mean(0) - spot))


def shot_on(points, faces, start: np.ndarray, way: np.ndarray) -> tuple:
    """Where rays meet the cloth: points and normals (NaN where they miss)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist())
    at, nor = [], []
    for s, w in zip(start, way):
        hit, n, _i, _d = tree.ray_cast(Vector(s), Vector(w))
        at.append(hit[:] if hit else (np.nan,) * 3)
        nor.append(n[:] if hit else (np.nan,) * 3)
    return np.array(at), np.array(nor)


def patch(name: str, on: Piece, corners: list, region: str, thick: float = 0.0030, nx: int = 7, ny: int = 6, paint: str = "", straight: tuple = ()) -> Piece:
    """A pocket sewn on the front: `corners` (x, z), four of them round it from the lower left, laid over the cloth `on`.
    straight: (height, how far forward): from that height down it no longer follows the cloth, but runs to a belt so far out."""
    c = np.array(corners, dtype=float)
    s = np.linspace(0, 1, nx)
    t = np.linspace(0, 1, ny)
    grid = np.array([[(c[0] * (1 - a) + c[1] * a) * (1 - b) + (c[3] * (1 - a) + c[2] * a) * b for a in s] for b in t]).reshape(-1, 2)
    start = np.stack([grid[:, 0], np.full(len(grid), 0.30), grid[:, 1]], -1)
    hp, hf = on.high[0], on.high[1]
    p, n = shot_on(cloth.relaxed(hp, hf, 3), hf, start, np.tile(vec(0, -1.0, 0), (len(start), 1)))
    n = np.where((n[:, 1] < 0)[:, None], -n, n)
    p, n = p.reshape(ny, nx, 3), n.reshape(ny, nx, 3)
    if straight:
        z = p[:, :, 2]
        k = np.argmin(np.where(z[:, 0] >= straight[0], z[:, 0], 9.0))
        down = np.clip((z[k] - z) / (z[k] - z[0]), 0.0, 1.0)
        far = straight[1] * np.sqrt(1.0 - np.clip(p[:, :, 0] / 0.150, -1.0, 1.0) ** 2)
        below = z < z[k]
        p[:, :, 1] = np.where(below, p[k, :, 1] * (1.0 - down) + far * down, p[:, :, 1])
        n = np.where(below[..., None], n[k] * (1.0 - 0.4 * down[..., None]) + vec(0, 0.4, -0.15) * down[..., None], n)
        n = unit(n)
    n = unit(n.mean((0, 1)) * 0.5 + n * 0.5)
    out = p + n * thick
    ring_out = np.concatenate([out[0], out[1:, -1], out[-1, ::-1][1:], out[::-1, 0][1:-1]])
    ring_in = np.concatenate([p[0], p[1:, -1], p[-1, ::-1][1:], p[::-1, 0][1:-1]])
    nn = np.concatenate([n[0], n[1:, -1], n[-1, ::-1][1:], n[::-1, 0][1:-1]])
    face = ribbon(name, out, region, 1.0, paint or region, vec(0, 1.0, 0))
    m = len(ring_out)
    base = len(face.points)
    side = [(base + k, base + (k + 1) % m, base + m + (k + 1) % m) for k in range(m)] + [(base + k, base + m + (k + 1) % m, base + m + k) for k in range(m)]
    points = np.concatenate([face.points, ring_out, ring_in - nn * 0.0015])
    side = np.array(side)
    f = points[side]
    out_way = f.mean(1) - points[:base].mean(0)
    if (np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]) * out_way).sum() < 0:
        side = side[:, ::-1]
    uv = np.concatenate([face.uv, face.uv[:1].repeat(2 * m, 0)])
    edge = np.concatenate([np.minimum(np.minimum(np.tile(s, ny), 1 - np.tile(s, ny)) * np.linalg.norm(c[1] - c[0]), np.minimum(np.repeat(t, nx), 1 - np.repeat(t, nx)) * np.linalg.norm(c[3] - c[0])), np.zeros(2 * m)])
    normals = np.concatenate([face.normals * 0.5 + n.reshape(-1, 3) * 0.5, nn, nn])
    piece = Piece(name, points, np.concatenate([face.faces, side]), unit(normals), region, skin_weights, 1.0, paint or region)
    piece.uv = uv
    piece.extra["stitch"] = edge
    return piece


def button(at: np.ndarray, normal: np.ndarray, r: float = 0.0058, region: str = "fixed", paint: str = "button") -> Piece:
    u = unit(np.cross(normal, vec(0.1, 0.2, 1.0)))
    v = np.cross(normal, u)
    a = np.linspace(0, 2 * math.pi, 10, endpoint=False)
    ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
    rows = [at + ring * r, at + ring * r + normal * 0.0016, at + ring * r * 0.80 + normal * 0.0026, at + ring * r * 0.70 + normal * 0.0019, at + ring * 0.0002 + normal * 0.0019]
    piece = lofted("button", np.array(rows), None, region, skin_weights, 0.8, paint)
    if (piece.normals @ normal).sum() < 0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    return piece


# ---------------------------------------------------------------- tops

def top_field(p: np.ndarray, chest: float, waist: float, sleeve: tuple, reach: float) -> np.ndarray:
    """A top's smooth shape round the body: how much room its chest, waist and sleeves (shoulder, elbow, end) have; reach: how far the sleeve
    goes (1 the elbow, 2 the wrist)."""
    return join(top_trunk(p, chest, waist, sleeve), top_sleeve(p, sleeve, reach), 0.018)


def top_trunk(p: np.ndarray, chest: float, waist: float, sleeve: tuple) -> np.ndarray:
    q = both(p)
    d = ellipsoid(q, (0.0, -0.002, 1.105), (0.112 + chest, 0.080 + chest, 0.165))
    d = join(d, ellipsoid(q, (0.0, 0.001, 0.850), (0.102 + waist, 0.086 + waist, 0.330)), 0.070)
    return join(d, capsule(q, (0.030, -0.010, 1.200), F.shoulder, 0.041 + sleeve[0] * 0.8, 0.040 + sleeve[0]), 0.050)


def top_sleeve(p: np.ndarray, sleeve: tuple, reach: float) -> np.ndarray:
    if reach <= 1.0:
        end = F.shoulder + (F.elbow - F.shoulder) * (reach + 0.35)
        path, radii = [F.shoulder, end], [0.040 + sleeve[0], 0.033 + sleeve[1]]
    else:
        end = F.elbow + (F.wrist - F.elbow) * (reach - 1.0 + 0.30)
        path, radii = [F.shoulder, F.elbow, end], [0.040 + sleeve[0], 0.030 + sleeve[1], 0.024 + sleeve[2]]
    return chain(both(p), path, radii, 0.03)


def sleeve_end(reach: float) -> tuple:
    if reach <= 1.0:
        return F.shoulder + (F.elbow - F.shoulder) * reach, unit(F.elbow - F.shoulder)
    return F.elbow + (F.wrist - F.elbow) * (reach - 1.0), F.hand_way


def sewn_top(chest: float, waist: float, sleeve: tuple, reach: float, hem: float, neck: float, blouse: float = 0.0, gather: float = 0.0, squeeze: tuple = (1.0, 1.0), open_front=None,
             over: int = 0, bend: float = 9.0, weight: float = 0.6, frames: int = 34, cell: float = 0.0115, neck_low: float = 0.0, flare: float = 0.0, shape=None, on_body=None, sleeve_low: float = -1.0) -> tuple:
    """A top after it has fallen: (points, faces). blouse and gather: how much longer than needed the body and the sleeves are
    cut, and so how much they bag over the band and the cuff; squeeze: how much the band and the cuff draw them in;
    open_front(p): below 0 where an open front is cut away; flare: a long coat's skirt opens so far (m) out by its hem; shape: a trunk and a
    sleeve (fields) of its own, for a body of its own, on_body (points, triangles); sleeve_low: what lies so far out below this
    height is a broad hip, not a sleeve."""
    trunk, arm = shape or (lambda p: top_trunk(p, chest, waist, sleeve), lambda p: top_sleeve(p, sleeve, reach))
    field = lambda p: join(trunk(p), arm(p), 0.018)
    if flare > 0.0:
        def field(p: np.ndarray) -> np.ndarray:
            down = np.clip((0.900 - p[:, 2]) / (0.900 - hem), 0.0, 1.3)
            wide, deep = 0.106 + waist * 0.55 + flare * down, 0.092 + waist * 0.55 + flare * down
            q = np.sqrt((p[:, 0] / wide) ** 2 + ((p[:, 1] + 0.003) / deep) ** 2)
            bell = np.maximum((q - 1.0) * np.minimum(wide, deep), p[:, 2] - 0.930)
            return join(top_field(p, chest, waist, sleeve, reach), bell, 0.030)
    p, f, _ = sdf.solid(field, (-0.46, -0.20, hem - blouse - 0.05), (0.46, 0.20, 1.30), 0.010)
    end, way = sleeve_end(reach)
    cut_at = end + way * gather
    low = hem - blouse
    p, f = cloth.cut_away(p, f, low - p[:, 2])
    q = both(p)
    p, f = cloth.cut_away(p, f, np.where((q[:, 0] > 0.155) & (q[:, 2] > sleeve_low), (q - cut_at) @ way, -1.0))
    off = (p - NECK_MIDDLE) * vec(1.0, 1.0, 0.9)
    off[:, 2] += neck_low * ease(p[:, 1] / 0.05)
    p, f = cloth.cut_away(p, f, neck - np.linalg.norm(off, axis=1))
    if open_front is not None:
        p, f = cloth.cut_away(p, f, open_front(p))
    p, f = cloth.even(p, f, cell)
    q, side = both(p), np.where(p[:, 0] < 0, -1.0, 1.0)
    pins, goal = np.zeros(len(p)), p.copy()
    on = p[:, 2] < low + 0.012
    if blouse > 0.0:
        pins[on] = 1.0
        goal[on] = p[on] * vec(squeeze[0], squeeze[0], 1.0) + vec(0, 0, blouse)
    on = (q[:, 0] > 0.155) & (q[:, 2] > sleeve_low) & ((q - cut_at) @ way > -0.012)
    if gather > 0.0:
        pins[on] = 1.0
        axis = end + ((q - end) @ way)[:, None] * way
        g = axis + (q - axis) * squeeze[1] - way * gather
        g[:, 0] *= side
        goal[on] = g[on]
    off = (p - NECK_MIDDLE) * vec(1.0, 1.0, 0.9)
    off[:, 2] += neck_low * ease(p[:, 1] / 0.05)
    pins = np.maximum(pins, ease((neck + 0.020 - np.linalg.norm(off, axis=1)) / 0.012))
    if open_front is not None:
        pins = np.maximum(pins, 0.9 * ease((p[:, 2] - 1.215) / 0.02))
    global _sleeve
    part = ease(0.5 + (trunk(p) - arm(p)) / 0.016)
    out = cloth.fall(p, f, [on_body or collider(over)], pins, goal, frames=frames, pull=20, bend=bend, stiff=15.0, weight=weight)
    out = cloth.relaxed(out, f, 4)
    _sleeve = (out, part)
    return out, f


_sleeve: tuple = ()
"""The last top's points and how much each is a sleeve's, for worn()."""


def bagged(p: np.ndarray) -> np.ndarray:
    """How far a jumper's cloth hangs out over the band at its hem: most just above it, back in to it at the very edge."""
    return ease((0.850 - p[:, 2]) / 0.050) * (1.0 - 0.80 * ease((0.806 - p[:, 2]) / 0.021))


def hoodie(over: int = 0) -> list:
    """A big soft hoodie: bagging over a ribbed band and cuffs, the hood lying on the back, a pocket for both hands."""
    p, f = sewn_top(0.024, 0.036, (0.014, 0.020, 0.021), 1.93, 0.772, 0.066, 0.026, 0.030, (1.02 if over else 0.90, 0.78), bend=10.0, over=over)
    p, f = cloth.cut_away(p, f, 0.785 - p[:, 2])  # the band goes where the pulled edge was
    end, way = sleeve_end(1.93)
    rim = loop_near(p, f, vec(0, 0, 0.77)).copy()
    # The cloth bags a little out over the band, all round.
    p = p * (vec(1.0, 1.0, 1.0) + (0.100 if over else 0.080) * vec(1.0, 1.0, 0.0) * bagged(p)[:, None] * (np.abs(p[:, 0]) < 0.19)[:, None])
    top = worn("top", p, f, "top", 3300, even=0.86, paint="top")
    out = [top, band("hem", rim * (vec(1.035, 1.045, 0) if over else vec(0.935, 0.935, 0)) + vec(0, -0.003, 0.770), -Z, 0.046, 0.0050, "trim", 40, grow=0.0030 if over else 0.0125)]
    cuff = band("cuff.R", loop_near(p, f, end), way, 0.036, 0.0046, "trim", 20)
    out += [cuff, cuff.mirrored("cuff.L")]
    out.append(emblem(top, 0.0, 1.050, 0.046))
    out += hood()
    return out


SIGNS = {  # outlines round the middle (across, up), 1 the farthest: what a badge shows
    "leaf": [(0.0, 1.0), (0.34, 0.62), (0.52, 0.18), (0.46, -0.26), (0.20, -0.62), (0.06, -0.72), (0.05, -1.0), (-0.05, -1.0), (-0.06, -0.72), (-0.20, -0.62), (-0.46, -0.26), (-0.52, 0.18), (-0.34, 0.62)],
    "drop": [(0.0, 1.0), (0.20, 0.52), (0.46, 0.12), (0.62, -0.30), (0.50, -0.72), (0.20, -0.94), (-0.20, -0.94), (-0.50, -0.72), (-0.62, -0.30), (-0.46, 0.12), (-0.20, 0.52)],
    "flame": [(0.06, 1.0), (0.20, 0.58), (0.46, 0.30), (0.52, 0.56), (0.70, 0.06), (0.66, -0.44), (0.36, -0.84), (0.0, -0.95), (-0.36, -0.84), (-0.66, -0.44), (-0.66, 0.02), (-0.44, 0.36), (-0.34, 0.12), (-0.16, 0.54)],
    "bolt": [(0.30, 1.0), (-0.46, -0.04), (-0.06, -0.04), (-0.30, -1.0), (0.50, 0.16), (0.10, 0.16)],
    "heart": [(0.0, 0.50), (0.24, 0.82), (0.58, 0.84), (0.86, 0.56), (0.84, 0.16), (0.52, -0.36), (0.0, -0.90), (-0.52, -0.36), (-0.84, 0.16), (-0.86, 0.56), (-0.58, 0.84), (-0.24, 0.82)],
}


def sign_edge(kind: str, a: np.ndarray) -> np.ndarray:
    """How far a sign's outline lies from its middle at each turn (0 up, going round to the right)."""
    if kind == "star":
        k = np.abs(((a / (2 * math.pi) * 5.0) % 1.0) - 0.5) * 2.0  # 1 at a point, 0 between two
        return 0.60 + 0.40 * k ** 1.25
    corners = np.array(SIGNS[kind])
    far = np.zeros(len(a))
    for p, q in zip(corners, np.roll(corners, -1, 0)):
        d = q - p
        ways = np.stack([np.sin(a), np.cos(a)], -1)
        det = ways[:, 0] * d[1] - ways[:, 1] * d[0]
        det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        t = (p[0] * d[1] - p[1] * d[0]) / det
        u = (p[0] * ways[:, 1] - p[1] * ways[:, 0]) / det
        far = np.where((t > 0) & (u >= -1e-6) & (u <= 1 + 1e-6), np.maximum(far, t), far)
    return far


def emblem(on: Piece, x: float, z: float, r: float, thick: float = 0.0022, kind: str = "star", region: str = "trim") -> Piece:
    """A sign (a big soft star, or one of SIGNS) sewn or pinned on the chest."""
    n = 40
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    edge = r * sign_edge(kind, a)
    spots, normal_mix = [(x, z)], []
    for share in (0.5, 0.90, 1.0):
        spots += [(x + math.sin(t) * e * share, z + math.cos(t) * e * share) for t, e in zip(a, edge)]
    start = np.array([(u, 0.30, v) for u, v in spots])
    hp, hf = on.high[0], on.high[1]
    p, m = shot_on(cloth.relaxed(hp, hf, 3), hf, start, np.tile(vec(0, -1.0, 0), (len(start), 1)))
    m = np.where((m[:, 1] < 0)[:, None], -m, m)
    m = unit(m * 0.5 + m.mean(0) * 0.5)
    lift = np.concatenate([[thick], np.full(n, thick), np.full(n, thick), np.full(n, -0.0006)])
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for j in range(2):
        for i in range(n):
            c, d = 1 + j * n + i, 1 + j * n + (i + 1) % n
            faces += [(c, c + n, d + n), (c, d + n, d)]
    faces = np.array(faces)
    points = p + m * lift[:, None]
    f = points[faces]
    if np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])[:, 1].sum() < 0:
        faces = faces[:, ::-1].copy()
    piece = Piece("emblem", points, faces, m, region, skin_weights, 1.2, "pocket")
    piece.uv = np.array(spots)
    piece.extra["stitch"] = np.concatenate([[r], np.repeat([r * 0.4, r * 0.075, 0.0], n)])
    return piece


def hood() -> list:
    def field(p):
        q = both(p)
        ring = [vec(0.0, 0.082, 1.190), vec(0.034, 0.072, 1.202), vec(0.066, 0.034, 1.228), vec(0.080, -0.012, 1.250), vec(0.062, -0.058, 1.262), vec(0.0, -0.078, 1.264)]
        d = chain(q, ring, [0.0135, 0.0165, 0.0185, 0.0195, 0.0205, 0.0210], 0.012)
        d = join(d, ellipsoid(q, (0.0, -0.102, 1.205), (0.092, 0.034, 0.062)), 0.030)
        d = join(d, ellipsoid(q, (0.0, -0.108, 1.160), (0.060, 0.026, 0.042)), 0.035)
        d = cut(d, ellipsoid(q, (0.0, -0.078, 1.282), (0.058, 0.020, 0.040)), 0.012)
        return d

    p, f, n = sdf.solid(field, (-0.13, -0.17, 1.09), (0.13, 0.12, 1.32), 0.0052)
    # What lies inside the hoodie is not seen.
    hp, hf = p, f
    low, lf = thinned(p, f, 1050)
    piece = Piece("hood", low, lf, sdf.gradient(field, low, 0.003), "top", None, 1.0, "hood")
    piece.high = (hp, hf, n, n)
    w = skin_weights(low)
    chest = 0.75
    piece.bones = {k: v * (1.0 - chest) for k, v in w.items()}
    piece.bones["chest"] = piece.bones.get("chest", 0.0) + chest
    out = [piece]
    for s in (1.0, -1.0):
        path = np.array([vec(s * 0.024, 0.088, 1.196), vec(s * 0.030, 0.112, 1.180), vec(s * 0.032, 0.118, 1.140), vec(s * 0.032 + 0.001, 0.120, 1.128), vec(s * 0.033 + 0.001, 0.121, 1.114 + 0.006 * s)])
        cord = stick("cord", path, [0.0030] * 5, 6, "trim", "cord")
        tip = stick("cordtip", np.array([path[-1] + vec(0, 0, 0.002), path[-1] - vec(0, -0.0005, 0.016)]), [0.0038, 0.0036], 6, "trim", "cord")
        for c in (cord, tip):
            c.bones = {"chest": np.ones(len(c.points))}
        out += [cord, tip]
    return out


def tee() -> list:
    """A T-shirt under an open shirt: only its front, which is seen, with its neckline."""
    p, f = sewn_top(0.013, 0.030, (0.012, 0.016, 0.0), 0.55, 0.752, 0.060, over=1, bend=7.0, weight=0.8, neck_low=0.006)
    p = cloth.relaxed(p, f, 6)
    side = np.maximum(np.abs(p[:, 0]) - 0.112, -p[:, 1])
    p2, f2 = cloth.tidy(*cloth.cut_away(p, f, np.where(p[:, 2] > 1.215, np.minimum(side, 1.215 - p[:, 2]), side)))
    piece = worn("tee", p2, f2, "under", 760, paint="under", lining=0.02)
    return [piece, band("neckline", (loop_near(p, f, NECK_MIDDLE - vec(0, 0, 0.03)) - NECK_MIDDLE) * vec(0.885, 0.91, 1.0) + NECK_MIDDLE, Z, 0.012, 0.0034, "under", 28, turned_in=0.004)]


def shirt_front(p: np.ndarray) -> np.ndarray:
    """Below 0 is kept: cuts an opening down the front, wider at the bottom."""
    half = 0.040 + 0.024 * np.clip((1.16 - p[:, 2]) / 0.40, 0.0, 1.0) ** 0.8
    return np.where(p[:, 1] > 0.0, half - np.abs(p[:, 0]), -1.0)


def overshirt() -> list:
    """A sturdy shirt worn open: sleeves rolled over the elbow, a collar, a chest pocket with a flap, buttons."""
    p, f = sewn_top(0.028, 0.048, (0.015, 0.021, 0.022), 1.30, 0.700, 0.060, 0.0, 0.026, (1.0, 0.93), shirt_front, 2, bend=14.0, weight=0.7, frames=40)
    top = worn("top", p, f, "top", 2900, lining=0.055, even=0.75, paint="shirt")
    end, way = sleeve_end(1.30)
    cuff = band("cuff.R", loop_near(p, f, end), way, 0.040, 0.0056, "top", 20, "rolled", grow=0.003)
    out = [top, cuff, cuff.mirrored("cuff.L")]
    pocket = patch("pocket", top, [(-0.108, 1.055), (-0.064, 1.055), (-0.064, 1.112), (-0.108, 1.112)], "top", 0.0032, 5, 5, "pocket")
    flap = patch("flap", top, [(-0.111, 1.093), (-0.061, 1.093), (-0.061, 1.118), (-0.111, 1.118)], "top", 0.0058, 5, 3, "pocket")
    out += [pocket, flap]
    hp, hf = top.high[0], top.high[1]
    spots = [(-0.086, 1.098)] + [(-(0.040 + 0.024 * max(0.0, min(1.0, (1.16 - z) / 0.40)) ** 0.8) - 0.013, z) for z in (1.150, 1.060, 0.970, 0.880, 0.790)]
    at, n = shot_on(hp, hf, np.array([(x, 0.3, z) for x, z in spots]), np.tile(vec(0, -1.0, 0), (len(spots), 1)))
    for i, (a, m) in enumerate(zip(at, n)):
        if not np.isnan(a).any():
            m = m if m[1] > 0 else -m
            out.append(button(a + m * (0.0062 if i == 0 else 0.0004), m, 0.0062))
    out.append(shirt_collar(top))
    return out


def shirt_collar(on: Piece) -> Piece:
    """A folded collar: up the neck's back, over, and down on the shirt to its two points in front."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    hp, hf = cloth.relaxed(on.high[0], on.high[1], 4), on.high[1]
    tree = BVHTree.FromPolygons(hp.tolist(), hf.tolist())
    n = 25
    a = np.linspace(-1.0, 1.0, n) * math.radians(158.0)  # from the back's middle round to the front
    front = ease((np.abs(a) - 1.0) / 1.75)
    rows = []
    tip = ease((np.abs(a) - 1.9) / 0.85)
    for r, z, dz in ((0.0600, 1.2220, -0.026), (0.0570, 1.2480, -0.026), (0.0590, 1.2620, -0.030), (0.0670, 1.2650, -0.032), (0.0790, 1.2530, -0.034), (0.0900, 1.2330, -0.040), (0.0880, 1.2310, -0.040), (0.0700, 1.2480, -0.036)):
        out = r - 0.0590
        a = np.linspace(-1.0, 1.0, n) * math.radians(158.0 if len(rows) > 1 else 146.0)
        rr = r + 0.006 * tip * (out > 0.015)
        x, y = np.sin(a) * rr * 1.04, -np.cos(a) * rr - 0.004
        zz = z + dz * front - (0.022 * tip if out > 0.025 else 0.007 * tip if out > 0.015 else 0.0)
        x = x + np.sign(a) * (front * 0.006 + tip * max(0.0, out - 0.008) * 0.75)
        y = y + 0.030 * front
        # Its ends stop where the shirt opens.
        x = np.sign(a) * np.maximum(np.abs(x), 0.0425 * ease((y - 0.020) / 0.030))
        row = np.stack([x, y, zz], -1)
        k = len(rows)
        if k >= 4:  # what falls outside lies on the shirt
            for i, p in enumerate(row):
                at, up, _face, _far = tree.find_nearest(Vector(p))
                at, up = np.array(at), np.array(up)
                up = up if up[2] + up[1] * 0.5 > 0 else -up
                row[i] = at + up * {4: 0.0105, 5: 0.0082, 6: -0.0050, 7: -0.0030}[k]
            row[1:-1] = row[1:-1] * 0.5 + (row[:-2] + row[2:]) * 0.25
        rows.append(row)
    rows = np.array(rows)
    for _ in range(5):  # ironed: no crumples along it
        soft = rows.copy()
        soft[:, 1:-1] = rows[:, 1:-1] * 0.4 + (rows[:, :-2] + rows[:, 2:]) * 0.3
        rows[3:] = soft[3:]
    for k, lift in ((4, 0.0095), (5, 0.0078)):  # and back on top of the shirt where that pulled it in
        for i, p in enumerate(rows[k]):
            at, up, _face, _far = tree.find_nearest(Vector(p))
            at, up = np.array(at), np.array(up)
            up = up if up[2] + up[1] * 0.5 > 0 else -up
            rows[k][i] = p + up * max(0.0, lift * 0.7 - (p - at) @ up)
    piece = ribbon("collar", rows, "top", 1.1, "collar", vec(0, 0, 1.0))
    middle = vec(0, -0.004, 1.235)
    fall = piece.points[5 * n:6 * n] - middle
    if (fall * piece.normals[5 * n:6 * n]).sum() < 0.0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    grid = piece.normals.reshape(len(rows), n, 3)  # the light falls on it as on one smooth leaf
    for _ in range(6):
        grid[:, 1:-1] = unit(grid[:, 1:-1] * 2.0 + grid[:, :-2] + grid[:, 2:])
    piece.normals = grid.reshape(-1, 3)
    piece.faces = np.concatenate([piece.faces, piece.faces[:, ::-1]])  # its ends are open: seen from inside too
    w = skin_weights(piece.points)
    piece.bones = {k: v * 0.3 for k, v in w.items()}
    piece.bones["chest"] = piece.bones.get("chest", 0.0) + 0.7
    return piece


# ---------------------------------------------------------------- below the waist

def trouser_field(p: np.ndarray, thigh: float, knee: float, calf: float) -> np.ndarray:
    q = both(p)
    d = ellipsoid(q, (0.0, -0.003, 0.835), (0.110, 0.092, 0.120))
    d = join(d, ellipsoid(q, (0.045, -0.036, 0.775), (0.072, 0.066, 0.075)), 0.050)
    leg = chain(q, [F.hip + vec(0.002, -0.004, 0.0), F.knee + vec(0.002, 0.004, 0), F.ankle + vec(0.002, 0.008, -0.04)], [0.0720 + thigh, 0.0430 + knee, 0.0290 + calf], 0.05)
    d = join(d, leg, 0.034)
    return cut(d, capsule(q, (0.0, -0.2, 0.640), (0.0, 0.2, 0.640), 0.0, 0.0) if False else np.maximum(q[:, 0] - 0.0035, q[:, 2] - 0.690), 0.018)


def shorts_field(p: np.ndarray, grow: float = 0.0) -> np.ndarray:
    """Wide shorts: the trousers' seat, legs that open out to the knee."""
    q = both(p)
    d = ellipsoid(q, (0.0, -0.003, 0.835), (0.112 + grow, 0.094 + grow, 0.120))
    d = join(d, ellipsoid(q, (0.045, -0.036, 0.775), (0.074 + grow, 0.068 + grow, 0.075)), 0.050)
    d = join(d, capsule(q, F.hip + vec(0.002, -0.004, 0.0), vec(0.0870, 0.002, 0.440), 0.0780 + grow, 0.0850 + grow), 0.034)
    return cut(d, np.maximum(q[:, 0] - 0.0035, q[:, 2] - 0.670), 0.018)


def jeans(turned_up: bool = True, triangles: int = 2700) -> list:
    """Loose jeans turned up at the ankles (or left long, gathered in a cuff)."""
    end, longer = (0.128, 0.040) if turned_up else (0.128, 0.045)
    p, f, _ = sdf.solid(lambda q: trouser_field(q, 0.010, 0.017, 0.026), (-0.22, -0.18, end - longer - 0.03), (0.22, 0.18, 0.96), 0.0095)
    p, f = cloth.cut_away(p, f, end - longer - p[:, 2])
    p, f = cloth.cut_away(p, f, p[:, 2] - 0.872)
    p, f = cloth.even(p, f, 0.0115)
    pins, goal = np.zeros(len(p)), p.copy()
    on = p[:, 2] < end - longer + 0.012
    pins[on] = 1.0
    side = np.where(p[:, 0] < 0, -1.0, 1.0)[:, None]
    axis = F.ankle * vec(1, 1, 0) + vec(0, 0.004, 0)
    goal[on] = ((both(p)[on] - axis) * vec(0.93, 0.93, 1.0) + axis) * np.concatenate([side[on], np.ones((on.sum(), 2))], 1) + vec(0, 0, longer)
    pins = np.maximum(pins, ease((p[:, 2] - 0.835) / 0.02))
    out = cloth.fall(p, f, [collider()], pins, goal, frames=34, pull=20, bend=20.0, stiff=18.0, weight=0.9)
    p = cloth.relaxed(out, f, 6)
    legs = worn("jeans", p, f, "bottom", triangles, even=0.75, paint="jeans" if turned_up else "joggers")
    if not turned_up:
        cuff = band("cuff_leg.R", loop_near(p, f, F.ankle + vec(0, 0, 0.05)), -Z, 0.034, 0.0048, "bottom", 22, grow=-0.002)
        return [legs, cuff, cuff.mirrored("cuff_leg.L")]
    turn = band("turnup.R", loop_near(p, f, F.ankle + vec(0, 0, 0.05)), -Z, 0.044, 0.0060, "socks", 24, "turnup", grow=0.002, turned_in=0.030)
    return [legs, turn, turn.mirrored("turnup.L")]


def skirt(top: float = 0.838, hem: float = 0.548, pleats: int = 20) -> list:
    """A pleated skirt: each pleat laid over the next, opening towards the hem, with its inside."""
    per = 5
    n = pleats * per
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rows = []
    inner_rows = []
    phase = np.arange(n) % per / per
    # Along one pleat: up its fold, over its flat front, back under the next.
    lift = np.interp(phase, [0.0, 0.18, 0.40, 0.78, 1.0], [0.0, 1.0, 0.95, 0.70, 0.0])
    slide = np.interp(phase, [0.0, 0.18, 0.78, 1.0], [0.0, -0.10, 0.10, 0.0]) * (2 * math.pi / pleats)
    ts = np.array([0.0, 0.16, 0.36, 0.56, 0.74, 0.845, 0.925, 1.0])
    for t in ts:
        z = top + (hem - top) * t
        wide = np.array([0.094, 0.080]) + np.array([0.086, 0.092]) * t ** 0.95 + 0.006 * ease((t - 0.18) / 0.3)
        deep = 0.0155 * ease((t - 0.10) / 0.9) ** 0.8
        sway = 0.004 * t * np.sin(a * 3.0 + 0.8) + 0.003 * t * np.sin(a * 5.0 + 2.1)
        r = deep * lift + sway
        aa = a + slide * (0.4 + 0.6 * t)
        rows.append(np.stack([np.sin(aa) * (wide[0] + r), np.cos(aa) * (wide[1] + r) - 0.003, np.full(n, z) + 0.004 * t * lift], -1))
    outer = lofted("skirt", np.array(rows), None, "bottom", skirt_weights, 1.0, "skirt")
    if (outer.normals[:, :2] * outer.points[:, :2]).sum() < 0:
        outer.faces, outer.normals = outer.faces[:, ::-1].copy(), -outer.normals
    # The light falls on the skirt as on one soft bell, with a trace of the pleats.
    bell = unit(outer.points * vec(1.0, 1.25, 0.0) + vec(0, 0, 0.045))
    outer.normals = unit(outer.normals * 0.45 + bell * 0.55)
    outer.extra["pleat"] = np.tile(np.append(lift, lift[0]), len(ts))
    outer.extra["down"] = np.repeat(ts, n + 1)
    # Its inside is one smooth bell within all the pleats' folds.
    inside = []
    for t in (0.97, 0.80, 0.50):
        wide = np.array([0.094, 0.080]) + np.array([0.086, 0.092]) * t ** 0.95 - 0.003 - 0.004 * t
        inside.append(np.stack([np.sin(a[::2]) * wide[0], np.cos(a[::2]) * wide[1] - 0.003, np.full(len(a[::2]), top + (hem - top) * t)], -1))
    inside = [np.array(rows)[7][::2]] + inside
    lining = lofted("skirt_in", np.array(inside), None, "bottom", skirt_weights, 0.4, "skirt_in")
    if (lining.normals[:, :2] * lining.points[:, :2]).sum() > 0:
        lining.faces, lining.normals = lining.faces[:, ::-1].copy(), -lining.normals
    # A band near the hem in the trim's colour.
    row = np.arange(len(outer.points)) // (n + 1)
    in_band = (row[outer.faces].min(1) == 5) & (row[outer.faces].max(1) == 6)
    line = Piece("skirt_line", outer.points, outer.faces[in_band], outer.normals, "trim", outer.bones, 1.0, "skirt")
    line.uv, line.extra = outer.uv, dict(outer.extra)
    outer.faces = outer.faces[~in_band]
    return [outer, line, lining]


def skirt_weights(p: np.ndarray, thigh: float = 0.72, calf: float = 0.0) -> dict:
    """A skirt hangs from the hips; lower down each side goes a little with its own leg. thigh: how much, a narrow one more than a wide one.
    calf: how far the back of a long one swings out with the calf, which would come through it at every step."""
    down = ease((0.820 - p[:, 2]) / 0.19)
    right = ease(0.5 + p[:, 0] / 0.250)
    share = thigh * down
    out = {"hips": 1.0 - share, "thigh.R": share * right, "thigh.L": share * (1.0 - right)}
    if calf:
        back = calf * ease((0.500 - p[:, 2]) / 0.22) * ease(0.5 - p[:, 1] / 0.19)
        own = ease(0.5 + p[:, 0] / 0.16)
        out = {bone: w * (1.0 - back) for bone, w in out.items()} | {"shin.R": back * own, "shin.L": back * (1.0 - own)}
    return out


def leggings(region: str = "socks") -> list:
    field = lambda p: body.leg_field(p) - 0.0022 + 0.012 * ease((p[:, 2] - 0.520) / 0.10)  # slimmer where the skirt hides it, so that a lifted leg stays under
    leg = body.bare_leg(0.660, 0.070, region, field, "legging", "leggings", 15)
    return [leg, leg.mirrored("legging.L")]


def sock_roll(z: float = 0.122, region: str = "under") -> list:
    """A soft sock folded down over the shoe's edge."""
    a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    at = F.ankle + (F.knee - F.ankle) * ((z - F.ankle[2]) / (F.knee[2] - F.ankle[2]))
    loop = np.stack([at[0] + np.sin(a) * 0.0375, at[1] + np.cos(a) * 0.0390, np.full(20, z)], -1)
    sock = band("sock.R", loop, Z, 0.032, 0.0052, region, 20, "rib", grow=-0.003)  # turned in at its top: one looks down on it
    return [sock, sock.mirrored("sock.L")]
