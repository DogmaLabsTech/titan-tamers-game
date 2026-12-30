"""More clothes for the townsfolk (build_folk.py), out of folk_clothes.py's cloth and bands: T-shirts, jumpers, shorts, a
pinafore and dungarees with straps, a dress, an open jacket, a quilted vest, long socks. Everything stands as folk_body.Frame
does and is made for the right side or whole.
"""

import math

import numpy as np

import folk_body as body
import folk_clothes as wear
import folk_cloth as cloth
import folk_sdf as sdf
from folk_body import F, X, Y, Z, lofted, skin_weights, stick
from folk_clothes import NECK_MIDDLE, band, both, collider, loop_near, patch, sewn_top, shot_on, sleeve_end, worn
from folk_head import ribbon
from folk_mesh import Piece, smooth_normals, thinned
from folk_sdf import cut, ease, ellipsoid, join, unit, vec


def neckband(p, f, region: str = "trim", tall: float = 0.013, near: tuple = (0.885, 0.91)) -> Piece:
    return band("neckline", (loop_near(p, f, NECK_MIDDLE - vec(0, 0, 0.03)) - NECK_MIDDLE) * vec(near[0], near[1], 1.0) + NECK_MIDDLE, Z, tall, 0.0036, region, 28, turned_in=0.004)


def tucked(p: np.ndarray, at: float, waist: tuple = (0.0960, 0.0800)) -> np.ndarray:
    """Drawn in under `at` to the `waist` (half its width and depth), so that it bags a little over what it is tucked into."""
    out = p.copy()
    trunk = np.abs(p[:, 0]) < 0.19
    r = np.sqrt((p[:, 0] / waist[0]) ** 2 + ((p[:, 1] + 0.003) / waist[1]) ** 2)
    share = ease((at - p[:, 2]) / 0.022) * trunk
    k = 1.0 - share * (1.0 - np.minimum(1.0 / np.maximum(r, 1e-6), 1.0))
    out[:, 0] *= k
    out[:, 1] = (p[:, 1] + 0.003) * k - 0.003
    return out


def tee(over: int = 3, reach: float = 0.70, hem: float = 0.722, region: str = "top", paint: str = "tee", tuck: float = 0.0, triangles: int = 2500, trim: str = "trim") -> list:
    """A roomy T-shirt worn by itself, its hem loose over the hips."""
    p, f = sewn_top(0.018, 0.050 if not tuck else 0.037, (0.013, 0.023, 0.0), reach, hem, 0.0655, over=over, bend=9.0, weight=0.8, neck_low=0.006)
    if tuck:
        p, f = cloth.cut_away(tucked(p, tuck), f, np.where(np.abs(p[:, 0]) < 0.19, tuck - 0.040 - p[:, 2], -1.0))
    top = worn("top", p, f, region, triangles, even=0.80, paint=paint, lining=0.030)
    return [top, neckband(p, f, trim)]


def jumper(over: int = 1, tuck: float = 0.0, region: str = "top", paint: str = "jumper", triangles: int = 2900) -> list:
    """A knitted jumper with ribbed cuffs, neck and hem."""
    low = 0.772 if not tuck else 0.760
    p, f = sewn_top(0.018, 0.030, (0.011, 0.017, 0.017), 1.93, low, 0.0650, 0.040 if not tuck else 0.0, 0.022, (1.02, 0.80), bend=11.0, over=over, neck_low=0.004)
    out = []
    if tuck:
        p, f = cloth.cut_away(tucked(p, tuck), f, np.where(np.abs(p[:, 0]) < 0.19, tuck - 0.040 - p[:, 2], -1.0))
    else:
        p, f = cloth.cut_away(p, f, 0.785 - p[:, 2])
        rim = loop_near(p, f, vec(0, 0, 0.77)).copy()
        p = p * (vec(1.0, 1.0, 1.0) + vec(0.095, 0.095, 0.0) * wear.bagged(p)[:, None] * (np.abs(p[:, 0]) < 0.19)[:, None])
        out.append(band("hem", rim * vec(1.035, 1.045, 0) + vec(0, -0.003, 0.770), -Z, 0.042, 0.0048, "trim", 40, grow=0.0030))
    end, way = sleeve_end(1.93)
    top = worn("top", p, f, region, triangles, even=0.84, paint=paint)
    cuff = band("cuff.R", loop_near(p, f, end), way, 0.034, 0.0044, "trim", 20)
    return [top, neckband(p, f, "trim", 0.016), cuff, cuff.mirrored("cuff.L")] + out


def plain_hoodie() -> list:
    """The hoodie without its star, over shorts."""
    return [p for p in wear.hoodie(3) if p.name != "emblem"]


def split(piece: Piece, value: np.ndarray) -> tuple:
    """The piece in two along the line where `value` is 0 (below 0 first), everything its points carry kept."""
    v = np.where(np.abs(value) < 1e-6, 1e-6, value)
    n, made, extra_a, extra_b, extra_t, low, high = len(v), {}, [], [], [], [], []

    def on_edge(a, b) -> int:
        key = (min(a, b), max(a, b))
        if key not in made:
            made[key] = n + len(made)
            a, b = key
            extra_a.append(a)
            extra_b.append(b)
            extra_t.append(v[a] / (v[a] - v[b]))
        return made[key]
    for f in piece.faces.tolist():
        under = [v[i] < 0.0 for i in f]
        if all(under) or not any(under):
            (low if under[0] else high).append(tuple(f))
            continue
        for k in range(3):
            if under[k] != under[(k + 1) % 3] and under[k] != under[(k + 2) % 3]:
                a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]
                p, q = on_edge(a, b), on_edge(a, c)
                (low if under[k] else high).append((a, p, q))
                (high if under[k] else low).extend([(p, b, c), (p, c, q)])
                break
    a, b, t = np.array(extra_a, int), np.array(extra_b, int), np.array(extra_t)

    def grown(x: np.ndarray) -> np.ndarray:
        s = t[:, None] if x.ndim == 2 else t
        return np.concatenate([x, x[a] * (1 - s) + x[b] * s])
    out = []
    for faces in (low, high):
        one = Piece(piece.name, grown(piece.points), faces, unit(grown(piece.normals)), piece.region, {k: grown(w) for k, w in piece.bones.items()}, piece.detail, piece.paint)
        one.extra = {k: grown(x) for k, x in piece.extra.items()}
        one.high = piece.high
        out.append(one)
    return tuple(out)


def two_toned(top: Piece, region: str) -> list:
    """The top's sleeves in another part's colour, cut along the seam from the neck to the armpit."""
    q = np.stack([np.abs(top.points[:, 0]), top.points[:, 1], top.points[:, 2]], -1)
    seam = (q - vec(0.064, 0, 1.235)) @ unit(vec(0.90, 0.0, 0.42))
    below = 1.045 - q[:, 2]
    arm = sum(w for k, w in top.bones.items() if k.split(".")[0] in ("upper_arm", "forearm", "hand"))
    value = np.where(below > 0.0, np.where(arm > 0.5, 1.0, -1.0) * np.maximum(np.abs(arm - 0.5), 0.05) * 0.1, seam)
    trunk, sleeves = split(top, value)
    sleeves.name, sleeves.region = "sleeves", region
    return [trunk, sleeves]


# ---------------------------------------------------------------- below the waist

def shorts(end: float = 0.482, paint: str = "chino") -> list:
    """Wide shorts to the knee, a stitched hem."""
    p, f, _ = sdf.solid(wear.shorts_field, (-0.24, -0.20, end - 0.03), (0.24, 0.20, 0.96), 0.0095)
    p, f = cloth.cut_away(p, f, end - p[:, 2])
    p, f = cloth.cut_away(p, f, p[:, 2] - 0.872)
    p, f = cloth.even(p, f, 0.0115)
    pins = ease((p[:, 2] - 0.835) / 0.02)
    out = cloth.fall(p, f, [collider()], pins, p.copy(), frames=30, pull=20, bend=14.0, stiff=18.0, weight=0.9)
    p = cloth.relaxed(out, f, 1)
    return [worn("shorts", p, f, "bottom", 1150, even=0.80, paint=paint, lining=0.075, thick=0.0045)]


def bare_legs(top: float = 0.540, low: float = 0.070) -> list:
    leg = body.bare_leg(top, low, "skin", None, "leg", "skin", 12)
    return [leg, leg.mirrored("leg.L")]


def long_socks(top: float = 0.330, region: str = "socks") -> list:
    """Socks to under the knee, a rib at their edge."""
    field = lambda p: body.leg_field(p) - 0.0030
    sock = body.bare_leg(top, 0.070, region, field, "sock", "sock", 11)
    a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    at = F.ankle + (F.knee - F.ankle) * ((top - F.ankle[2]) / (F.knee[2] - F.ankle[2]))
    loop = np.stack([np.sin(a), np.cos(a), 0 * a], -1)
    start = vec(at[0], at[1], top) + loop * 0.10
    ring = sdf.march(field, start, -loop, 0.099)
    edge = band("sock_edge.R", ring + vec(0, 0, 0.004) + loop * 0.0002, Z, 0.030, 0.0034, "trim", 20)
    return [sock, sock.mirrored("sock.L"), edge, edge.mirrored("sock_edge.L")]


def waistband(p, f, z: float = 0.872, tall: float = 0.030, region: str = "bottom") -> Piece:
    return lit_flat(band("waist", loop_near(p, f, vec(0, 0, z)) * vec(1.0, 1.0, 1.0), Z, tall, 0.0050, region, 40, "belt"))


def lit_flat(belt: Piece) -> Piece:
    """A belt takes its light from the side alone: its lower edge would draw a dark line round the waist."""
    belt.normals = unit(belt.normals * vec(1.0, 1.0, 0.15) + vec(0, 0, 0.05))
    return belt


# ---------------------------------------------------------------- a bib and its straps

def on_cloth(on: Piece, path: np.ndarray, rounds: int = 0) -> tuple:
    """The path laid on the garment: points and normals."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    hp, hf = on.high[0], on.high[1]
    hp = cloth.relaxed(hp, hf, rounds) if rounds else hp
    tree = BVHTree.FromPolygons(hp.tolist(), hf.tolist())
    at, nor = [], []
    for q in path:
        a, n, _i, _d = tree.find_nearest(Vector(q))
        a, n = np.array(a), np.array(n)
        n = n if n @ (q - vec(0, -0.005, min(q[2], 1.10))) > 0 else -n
        at.append(a)
        nor.append(n)
    at, nor = np.array(at), np.array(nor)
    for _ in range(3):
        at[1:-1] = at[1:-1] * 0.5 + (at[:-2] + at[2:]) * 0.25
        nor[1:-1] = nor[1:-1] * 0.5 + (nor[:-2] + nor[2:]) * 0.25
    at = np.array([tree.find_nearest(Vector(q))[0][:] for q in at])  # smoothing pulls it under the cloth
    return at, unit(nor)


def strap(on: Piece, path: list, wide: float, region: str = "bottom", lift: float = 0.0048, name: str = "strap", paint: str = "strap", n: int = 26) -> Piece:
    """A flat band sewn along `path` over the garment."""
    from scipy.interpolate import CubicSpline
    path = np.array(path)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    path = CubicSpline(s, path)(np.linspace(0, s[-1], n))
    at, up = on_cloth(on, path)
    way = unit(np.gradient(at, axis=0))
    side = unit(np.cross(way, up))
    rows = [at + side * w * wide + up * h for w, h in ((-1.0, -0.0010), (-0.98, lift * 0.75), (-0.80, lift), (0.0, lift * 1.05), (0.80, lift), (0.98, lift * 0.75), (1.0, -0.0010))]
    piece = ribbon(name, np.array(rows), region, 1.0, paint, vec(0, 0, 1.0))
    if (piece.normals * np.tile(up, (7, 1))).sum() < 0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    piece.extra["stitch"] = np.repeat(np.array([0.0, 0.1, 0.25, 1.0, 0.25, 0.1, 0.0]) * wide, n)
    piece.bones = skin_weights(piece.points, np.zeros(len(piece.points)))
    return piece


def bib(top: Piece, region: str = "bottom", low: float = 0.886, high: float = 1.062, pocket: bool = True) -> list:
    """What makes trousers dungarees and a skirt a pinafore: a bib, two straps over the shoulders, their buttons."""
    front = patch("bib", top, [(-0.090, low), (0.090, low), (0.066, high), (-0.066, high)], region, 0.0080, 15, 14, "bib", (0.914, 0.0960))
    front.high = (front.points, front.faces, front.normals, front.normals)
    out = [front]
    # The shirt right under it is never seen.
    x, y, z = top.points.T
    under = (y > 0.03) & (np.abs(x) < 0.055) & (z > 0.890) & (z < high - 0.014)
    top.faces = top.faces[~under[top.faces].all(1)]
    if pocket:
        carrier = Piece("carrier", front.points, front.faces, front.normals, region)
        carrier.high = (front.points, front.faces, front.normals, front.normals)
        pk = patch("bibpocket", carrier, [(-0.036, 0.955), (0.036, 0.955), (0.036, 1.018), (-0.036, 1.018)], region, 0.0030, 6, 5, "pocket")
        out.append(pk)
    for s in (1.0, -1.0):
        path = [vec(s * 0.050, 0.135, high - 0.028), vec(s * 0.055, 0.130, high + 0.030), vec(s * 0.066, 0.085, 1.200), vec(s * 0.074, 0.030, 1.262), vec(s * 0.074, -0.030, 1.268), vec(s * 0.066, -0.090, 1.210), vec(s * 0.046, -0.125, 1.090), vec(s * 0.026, -0.130, 0.970), vec(s * 0.010, -0.125, 0.878)]
        out.append(strap(top, path, 0.0135, region, 0.0052 if s > 0 else 0.0066))
        at, n = on_cloth(top, np.array([path[0] + vec(0, 0, 0.006)]))
        out.append(wear.button(at[0] + n[0] * 0.0098, n[0], 0.0088, "fixed", "brass"))
    return out


def dungarees() -> list:
    """Dungarees over a striped jumper."""
    under = jumper(0, 0.902)
    legs = wear.jeans()
    p, f = legs[0].high[0], legs[0].high[1]
    return under + legs + [waistband(p, f)] + bib(under[0])


def swing_skirt(top: float = 0.872, hem: float = 0.560, folds: int = 9, region: str = "bottom", line: bool = True, deep: float = 0.024, open_: float = 1.0) -> list:
    """A skirt that swings out in a few soft folds."""
    n = folds * 8
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ts = np.array([0.0, 0.14, 0.32, 0.52, 0.72, 0.86, 0.94, 1.0])
    wave = np.cos(a * folds + 0.5 * np.sin(a * 2.0 + 0.7))
    lift = 0.5 + 0.5 * wave
    rows = []
    for t in ts:
        z = top + (hem - top) * t
        wide = np.array([0.104, 0.088]) + np.array([0.076, 0.080]) * open_ * t ** 0.85
        r = deep * ease((t - 0.06) / 0.94) * (lift - 0.35) + 0.004 * t * np.sin(a * 3.0 + 1.1)
        rows.append(np.stack([np.sin(a) * (wide[0] + r), np.cos(a) * (wide[1] + r) - 0.003, np.full(n, z) + 0.004 * t * lift], -1))
    rows = np.array(rows)
    outer = lofted("skirt", rows, None, region, wear.skirt_weights, 1.0, "skirt")
    if (outer.normals[:, :2] * outer.points[:, :2]).sum() < 0:
        outer.faces, outer.normals = outer.faces[:, ::-1].copy(), -outer.normals
    bell = unit(outer.points * vec(1.0, 1.25, 0.0) + vec(0, 0, 0.045))
    outer.normals = unit(outer.normals * 0.45 + bell * 0.55)
    outer.extra["pleat"] = np.tile(np.append(lift, lift[0]) * 0.75 + 0.1, len(ts))
    outer.extra["down"] = np.repeat(ts, n + 1)
    inside = [rows[7][::2]]
    for t in (0.97, 0.80, 0.50):
        wide = np.array([0.104, 0.088]) + np.array([0.076, 0.080]) * open_ * t ** 0.85 - 0.004 - 0.35 * deep * t
        inside.append(np.stack([np.sin(a[::2]) * wide[0], np.cos(a[::2]) * wide[1] - 0.003, np.full(len(a[::2]), top + (hem - top) * t)], -1))
    lining = lofted("skirt_in", np.array(inside), None, region, wear.skirt_weights, 0.4, "skirt_in")
    if (lining.normals[:, :2] * lining.points[:, :2]).sum() > 0:
        lining.faces, lining.normals = lining.faces[:, ::-1].copy(), -lining.normals
    out = [outer, lining]
    if line:
        row = np.arange(len(outer.points)) // (n + 1)
        in_band = (row[outer.faces].min(1) == 5) & (row[outer.faces].max(1) == 6)
        band_ = Piece("skirt_line", outer.points, outer.faces[in_band], outer.normals, "trim", outer.bones, 1.0, "skirt")
        band_.uv, band_.extra = outer.uv, dict(outer.extra)
        outer.faces = outer.faces[~in_band]
        out.append(band_)
    return out


def pinafore() -> list:
    """A pinafore over a T-shirt."""
    under = tee(0, 0.72, 0.780, tuck=0.908, triangles=2300)
    skirt = swing_skirt()
    ring = np.stack([np.sin(np.linspace(0, 2 * math.pi, 40, endpoint=False)) * 0.106, np.cos(np.linspace(0, 2 * math.pi, 40, endpoint=False)) * 0.090 - 0.003, np.full(40, 0.880)], -1)
    return under + skirt + [lit_flat(band("waist", ring, Z, 0.034, 0.0052, "bottom", 40, "belt"))] + bib(under[0])


def dress() -> list:
    """A short-sleeved dress with a soft swinging skirt, a sash and a round collar."""
    p, f = sewn_top(0.013, 0.024, (0.013, 0.024, 0.0), 0.60, 0.870, 0.0640, over=0, bend=9.0, weight=0.8, neck_low=0.004)
    p = tucked(p, 0.925, (0.1040, 0.0880))
    top = worn("top", p, f, "top", 2300, even=0.82, paint="plain_top", lining=0.030)
    turn = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    ring = np.stack([np.sin(turn) * 0.1085, np.cos(turn) * 0.0925 - 0.003, np.full(40, 0.892)], -1)
    sash = lit_flat(band("sash", ring, Z, 0.042, 0.0058, "extra", 40, "belt"))
    skirt = swing_skirt(0.885, 0.520, 11, "top", True, 0.024, 1.12)
    return [top, sash] + skirt + round_collar(top) + bow(sash)


def round_collar(on: Piece, region: str = "trim", pointed: bool = False) -> list:
    """Two leaves that lie on the chest and round the neck, round in front or, a shirt's, pointed."""
    n = 25
    a = np.linspace(-1.0, 1.0, n) * (math.pi - (0.21 if pointed else 0.0))
    # From the front's middle round the back to the front again (a = 0 behind).
    rows = []
    rise = 1.0 - ease((np.abs(a) - 1.6) / 1.4)
    ring = lambda r, z: np.stack([np.sin(a) * r * 1.04, -np.cos(a) * r - 0.004, np.full(n, z)], -1)
    end = ease((math.pi - np.abs(a)) / 0.42) ** 0.6
    inner = ring(0.0560, 1.250) - vec(0, 0, 1.0) * ((1.0 - rise) * 0.024)[:, None] + vec(0, 1.0, 0) * ((1.0 - rise) * 0.018)[:, None]
    wide = 0.032 + 0.024 * ease((np.abs(a) - 1.9) / 1.15) if pointed else 0.040 * end + 0.004
    for share, lift in ((0.0, 0.0010), (0.06, 0.0060), (0.35, 0.0070), (0.70, 0.0066), (0.94, 0.0056), (1.0, 0.0002)):
        way = unit(np.stack([np.sin(a) * 1.0, -np.cos(a) * 1.0, np.full(n, -0.55)], -1))
        at, nn = on_cloth(on, inner + way * (wide * share)[:, None])
        keep = inner + way * (wide * share)[:, None]
        spot = at if share > 0.0 else at * 0.4 + keep * 0.6
        rows.append(spot + nn * (lift * (1.25 if pointed else 1.0)))
    rows = np.array(rows)
    piece = ribbon("collar_round", rows, region, 1.1, "collar_round", vec(0, 0, 1.0))
    if (piece.normals * (piece.points - vec(0, -0.004, 1.12))).sum() < 0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    piece.extra["stitch"] = np.repeat(np.array([0.02, 0.02, 0.014, 0.010, 0.0025, 0.0]), n)
    w = skin_weights(piece.points, np.zeros(len(piece.points)))
    piece.bones = {k: v * 0.4 for k, v in w.items()}
    piece.bones["chest"] = piece.bones.get("chest", 0.0) + 0.6
    return [piece]


def bow(sash: Piece, region: str = "extra") -> list:
    """The sash's bow, behind."""
    back = sash.points[sash.points[:, 1].argmin()]
    at = vec(0.0, back[1] - 0.006, 0.892)
    out = []
    for s in (1.0, -1.0):
        loop = np.array([at, at + vec(s * 0.022, -0.016, 0.016), at + vec(s * 0.052, -0.014, 0.016), at + vec(s * 0.056, -0.008, -0.010), at + vec(s * 0.026, -0.010, -0.010), at + vec(s * 0.002, -0.002, 0.0)])
        out.append(stick("bow_back", loop, [0.007, 0.011, 0.012, 0.0115, 0.009, 0.006], 7, region, "scrunchie", flat=0.45))
        out.append(stick("bow_back", np.array([at + vec(0, -0.004, 0), at + vec(s * 0.016, -0.014, -0.040), at + vec(s * 0.028, -0.026, -0.092)]), [0.006, 0.010, 0.0115], 6, region, "scrunchie", flat=0.35))
    out.append(stick("bow_back", np.array([at + vec(0, -0.006, 0.010), at + vec(0, -0.010, 0), at + vec(0, -0.006, -0.010)]), [0.007, 0.010, 0.007], 7, region, "scrunchie"))
    for piece in out:
        piece.bones = skin_weights(piece.points, np.zeros(len(piece.points)))
    return out


# ---------------------------------------------------------------- worn over a T-shirt

def jacket_front(p: np.ndarray) -> np.ndarray:
    half = 0.040 + 0.012 * np.clip((1.16 - p[:, 2]) / 0.40, 0.0, 1.0)
    return np.where(p[:, 1] > 0.0, half - np.abs(p[:, 0]), -1.0)


def jacket(triangles: int = 2900) -> list:
    """A short jacket worn open: ribbed cuffs, a band round its hem, a folded collar, two chest pockets."""
    p, f = sewn_top(0.028, 0.044, (0.015, 0.021, 0.021), 1.92, 0.800, 0.060, 0.0, 0.026, (1.0, 0.82), jacket_front, 2, bend=15.0, weight=0.7, frames=36)
    top = worn("top", p, f, "top", triangles, lining=0.055, even=0.78, paint="jacket")
    end, way = sleeve_end(1.92)
    cuff = band("cuff.R", loop_near(p, f, end), way, 0.036, 0.0050, "top", 20, "belt")
    out = [top, cuff, cuff.mirrored("cuff.L")]
    # The band along the hem: from one front edge round the back to the other.
    low = p[p[:, 2] < p[:, 2].min() + 0.016]
    a = np.arctan2(low[:, 0], low[:, 1])
    order = np.argsort(np.abs(a))
    first = np.abs(a).min() + 0.03
    turn = np.concatenate([np.linspace(first, 2 * math.pi - first, 40)])
    full = np.where(a < 0, a + 2 * math.pi, a)
    k = np.argsort(full)
    r = np.interp(turn, full[k], np.hypot(low[:, 0], low[:, 1])[k])
    for _ in range(4):
        r[1:-1] = 0.5 * r[1:-1] + 0.25 * (r[:-2] + r[2:])
    z = p[:, 2].min()
    ring = np.stack([np.sin(turn), np.cos(turn), 0 * turn], -1)
    rows = [ring * (r + o)[:, None] + vec(0, 0, z + h) for h, o in ((0.012, -0.0040), (0.013, 0.0045), (0.006, 0.0062), (-0.022, 0.0050), (-0.030, 0.0030), (-0.029, -0.0030), (-0.010, -0.0045))]
    hem = ribbon("hem", np.array(rows), "top", 1.0, "belt", vec(0, 0, 1.0))
    mid = hem.points.reshape(7, 40, 3)[2]
    if (hem.normals.reshape(7, 40, 3)[2] * mid * vec(1, 1, 0)).sum() < 0:
        hem.faces, hem.normals = hem.faces[:, ::-1].copy(), -hem.normals
    hem.bones = skin_weights(hem.points, np.zeros(len(hem.points)))
    hem.extra["band"] = np.stack([np.tile(np.linspace(0, 1, 40), 7), np.repeat(np.linspace(0, 1, 7), 40)], -1)
    out.append(hem)
    for s in (1.0, -1.0):
        c = [(0.066, 1.050), (0.110, 1.050), (0.110, 1.104), (0.066, 1.104)]
        c = [(s * x, z_) for x, z_ in (c if s > 0 else [c[1], c[0], c[3], c[2]])]
        out.append(patch("pocket", top, c, "top", 0.0032, 5, 5, "pocket"))
        g = [(0.063, 1.086), (0.113, 1.086), (0.113, 1.110), (0.063, 1.110)]
        g = [(s * x, z_) for x, z_ in (g if s > 0 else [g[1], g[0], g[3], g[2]])]
        out.append(patch("flap", top, g, "top", 0.0060, 5, 3, "pocket"))
        at, n = shot_on(top.high[0], top.high[1], np.array([(s * 0.088, 0.3, 1.092)]), np.array([(0, -1.0, 0)]))
        if not np.isnan(at).any():
            m = n[0] if n[0][1] > 0 else -n[0]
            out.append(wear.button(at[0] + m * 0.0064, m, 0.0056, "fixed", "brass"))
    spots = [(-(0.040 + 0.012 * max(0.0, min(1.0, (1.16 - z_) / 0.40))) - 0.012, z_) for z_ in (1.140, 1.050, 0.960, 0.870)]
    at, n = shot_on(top.high[0], top.high[1], np.array([(x, 0.3, z_) for x, z_ in spots]), np.tile(vec(0, -1.0, 0), (len(spots), 1)))
    for q, m in zip(at, n):
        if not np.isnan(q).any():
            m = m if m[1] > 0 else -m
            out.append(wear.button(q + m * 0.0004, m, 0.0056, "fixed", "brass"))
    out.append(wear.shirt_collar(top))
    return out


def vest(quilted: bool = True) -> list:
    """A quilted vest, zipped half way, over a long-sleeved shirt; or, not quilted, the knitted waistcoat alone."""
    under = jumper(1, 0.862, "under", "plain_top", 2300) if quilted else []
    under = [p for p in under if p.name != "hem"]
    for p in under:
        if p.region == "trim":
            p.region = "under"
    rolls = 0.066

    def field(p: np.ndarray) -> np.ndarray:
        q = both(p)
        d = ellipsoid(q, (0.0, -0.002, 1.090), (0.112 + 0.040, 0.080 + 0.045, 0.200))
        d = join(d, ellipsoid(q, (0.0, 0.001, 0.850), (0.102 + 0.046, 0.086 + 0.046, 0.330)), 0.070)
        d = join(d, sdf.capsule(q, (0.030, -0.010, 1.205), F.shoulder + vec(-0.012, 0, 0.004), 0.062, 0.056), 0.050)
        # The collar that stands round the neck.
        ring = np.hypot(q[:, 0], q[:, 1] + 0.006)
        if quilted:
            d = join(d, np.maximum(ring - 0.082, np.abs(p[:, 2] - 1.245) - 0.030), 0.022)
        z = p[:, 2] + 0.05 * q[:, 1] * 0.0
        puff = np.abs(np.sin(z * math.pi / rolls)) ** 0.62 if quilted else 0.10
        hole = sdf.capsule(q, F.shoulder + vec(0.016, 0.0, -0.016), F.elbow, 0.0640, 0.0700)
        edge = ease((hole - 0.002) / 0.030) * ease((np.abs(p[:, 0]) - 0.075 * ease((z - 1.085) / 0.17) + 0.030 * (p[:, 1] < 0.0) + 0.5 * (z < 1.075)) / 0.030)
        d = d - (0.0060 + 0.0070 * puff) * edge * ease((1.232 - z) / 0.02) - quilted * 0.0070 * ease((z - 1.225) / 0.02) * np.abs(np.sin((z - 1.222) * math.pi / 0.040)) ** 0.6
        # Out: the arms' holes, the neck, what is under the hem, the front's opening above the zip.
        d = cut(d, hole, 0.012)
        d = np.maximum(d, q[:, 0] - 0.166)
        d = cut(d, sdf.capsule(p, vec(0, -0.008, 1.180), vec(0, -0.008, 1.40), 0.064, 0.070), 0.008)
        v = np.abs(p[:, 0]) - 0.075 * ease((z - 1.085) / 0.17) - 0.0005
        d = np.maximum(d, -np.maximum(np.maximum(v, -p[:, 1] + 0.01), 1.085 - z)) if True else d
        return np.maximum(d, 0.752 - z)
    p, f, n = sdf.solid(field, (-0.22, -0.20, 0.74), (0.22, 0.20, 1.31), 0.0058)
    # Without its underside and what lies in the arms' holes behind the edge: those are hidden.
    low, lf = thinned(p, f, 3100)
    hole = (both(low) - F.shoulder) @ unit(vec(0.96, 0.0, -0.22))
    nn = sdf.gradient(field, low, 0.003)
    piece = Piece("vest", low, lf, None, "top", None, 1.0, "vest" if quilted else "jumper")
    soft = smooth_normals(low, piece.faces)
    piece.normals = unit(nn * 0.45 + soft * 0.35 + unit(low * vec(1, 1, 0) + vec(0, 0, 0.02)) * 0.20)
    piece.high = (p, f, n, n)
    piece.bones = skin_weights(low, np.zeros(len(low)))
    arm = [k for k in piece.bones if k.split(".")[0] in ("upper_arm", "forearm", "hand")]
    for k in arm:  # it stays on the chest when an arm is lifted
        piece.bones["chest"] = piece.bones.get("chest", 0.0) + piece.bones[k] * 0.75
        piece.bones[k] = piece.bones[k] * 0.25
    if not quilted:
        return [piece]
    z = np.linspace(0.762, 1.082, 18)
    start = np.stack([0 * z, 0 * z + 0.30, z], -1)
    at = sdf.march(field, start, np.tile(vec(0, -1.0, 0), (len(z), 1)), 0.25)
    at[:, 1] = np.max([np.pad(at[:, 1], 2, mode="edge")[k:k + len(z)] for k in range(5)], 0)
    at[:, 1] = np.convolve(np.pad(at[:, 1], 2, mode="edge"), [0.1, 0.2, 0.4, 0.2, 0.1], "valid")
    rows = [at + vec(x, y, 0) for x, y in ((-0.0085, -0.006), (-0.0080, 0.0016), (-0.0030, 0.0022), (0.0030, 0.0022), (0.0080, 0.0016), (0.0085, -0.006))]
    zip_ = ribbon("zip", np.array(rows), "extra", 1.1, "zip", vec(0, 1.0, 0))
    zip_.bones = skin_weights(zip_.points, np.zeros(len(zip_.points)))
    zip_.extra["zip"] = np.stack([np.repeat([-1.0, -0.94, -0.36, 0.36, 0.94, 1.0], len(z)), np.tile(z, 6)], -1)
    pull = stick("zip_pull", np.array([at[-1] + vec(0, 0.003, 0.002), at[-1] + vec(0, 0.0055, -0.012), at[-1] + vec(0, 0.0050, -0.024)]), [0.0030, 0.0036, 0.0030], 6, "extra", "plain")
    pull.bones = skin_weights(pull.points, np.zeros(len(pull.points)))
    return under + [piece, zip_, pull]


def polo() -> list:
    """A short-sleeved shirt with a soft pointed collar and two buttons."""
    top = tee(1, 0.62, 0.755, paint="plain_top")
    out = [top[0]] + round_collar(top[0], "top", True)
    edge = strap(top[0], [vec(0.0, 0.16, 1.196), vec(0.0, 0.16, 1.160), vec(0.0, 0.16, 1.120), vec(0.0, 0.16, 1.085)], 0.0125, "extra", 0.0022, "placket", "strap", 10)
    out.append(edge)
    at, n = shot_on(top[0].high[0], top[0].high[1], np.array([(0.0, 0.3, z) for z in (1.165, 1.120)]), np.tile(vec(0, -1.0, 0), (2, 1)))
    for q, m in zip(at, n):
        if not np.isnan(q).any():
            m = m if m[1] > 0 else -m
            out.append(wear.button(q + m * 0.0024, m, 0.0050))
    return out


def striped_tee() -> list:
    return tee(paint="jumper")


def chinos() -> list:
    """Trousers gathered in a cuff at the ankle."""
    return wear.jeans(False)
