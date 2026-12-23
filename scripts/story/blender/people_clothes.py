"""The clothes of the game's people (build_people.py), at the tamer's measures (people_kit.py): tops whose
sleeves grow out of their armholes, trousers and shorts that split at the crotch, skirts, and what goes over
them (a vest, an apron, a shawl, the healer's coat, the gym leader's sash). Every edge that shows (hem, cuff,
collar, brim) is turned under, so cloth has a thickness.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import tamer_body as base
from people_kit import (HIP_X, HIP_Z, PUFF, X, Y, Z, Cage, band, bvh_of, ease, ellipsoid, mirror, mix_weights, oval, plain, ring_angles, soft_box, surface,
                        torso_weights, weigh)
from tamer_body import ELBOW, KNEE_Z, WRIST

SEG = 16
"""Points round a body."""

## A top's rings above its waist: height, half width, half depth, how far forward its middle sits.
CHEST = [(0.968, 0.150, 0.116, 0.003), (1.03, 0.146, 0.113, 0.004), (1.09, 0.147, 0.113, 0.005), (1.14, 0.146, 0.113, 0.004),
         (1.19, 0.142, 0.108, 0.0), (1.236, 0.130, 0.094, -0.004), (1.270, 0.090, 0.077, -0.006), (1.292, 0.066, 0.062, -0.004),
         (1.30, 0.054, 0.054, -0.002)]
HOLE_SHARE = 0.3
SLEEVE_SEG = 10


def hem(kind: str, wide: float) -> list:
    """The rings of a top under the chest, from inside its hem up: (height, half width, half depth, forward, colour)."""
    if kind == "band":  # a jacket or hoodie gathered into a ribbed band
        return [(0.892, 0.128, 0.094, 0.0, "trim"), (0.868, 0.133, 0.099, 0.0, "trim"), (0.870, 0.145, 0.110, 0.0, "trim"),
                (0.902, 0.146, 0.111, 0.0, "trim"), (0.911, 0.149, 0.114, 0.0, "top"), (0.930, 0.160 * wide, 0.124 * wide, 0.002, "top")]
    if kind == "loose":  # a shirt or cardigan hanging over the hips
        return [(0.850, 0.146, 0.110, -0.002, "top"), (0.822, 0.150, 0.114, -0.002, "top"), (0.818, 0.158 * wide, 0.121 * wide, -0.002, "top"),
                (0.832, 0.160 * wide, 0.123 * wide, -0.002, "top"), (0.890, 0.155 * wide, 0.119 * wide, 0.0, "top"), (0.930, 0.151 * wide, 0.117 * wide, 0.002, "top")]
    if kind == "tucked":  # into a belt or waistband
        return [(0.880, 0.116, 0.086, 0.0, "top"), (0.905, 0.126, 0.095, 0.0, "top"), (0.925, 0.143 * wide, 0.110 * wide, 0.002, "top")]
    raise ValueError("no hem called %s" % kind)


def sleeve(length: str) -> list:
    """A sleeve's rings after the armhole, as (centre on the right arm, degrees below level, half size across,
    half size front to back, the arm's share, colour of the band after it)."""
    ex, ey, ez = ELBOW
    wx, wy, wz = WRIST
    out = [((0.1535, 0.0, 1.196), 46.0, 0.054, 0.061, 0.62, "top"), ((0.1715, 0.0, 1.152), 72.0, 0.050, 0.058, 0.94, "top")]
    if length == "short":
        return out + [((0.1785, -0.004, 1.115), 84.0, 0.0510, 0.0580, 1.0, "top"), ((0.1815, -0.005, 1.085), 86.0, 0.0540, 0.0610, 1.0, "trim"),
                      ((0.1825, -0.006, 1.070), 86.0, 0.0545, 0.0615, 1.0, "trim"), ((0.1825, -0.006, 1.067), 86.0, 0.0480, 0.0545, 1.0, "trim"),
                      ((0.1815, -0.005, 1.086), 86.0, 0.0430, 0.0490, 1.0, "trim")]
    out += [((0.1785, -0.004, 1.102), 84.0, 0.0480, 0.0545, 1.0, "top"), ((0.1855, -0.008, 1.05), 86.0, 0.0490, 0.0540, 1.0, "top")]
    if length == "rolled":
        return out + [((ex, ey, ez + 0.012), 87.0, 0.050, 0.0545, 1.0, "top"), ((ex + 0.0008, ey + 0.001, ez - 0.012), 87.0, 0.0515, 0.056, 1.0, "top"),
                      ((ex + 0.0012, ey + 0.001, ez - 0.020), 87.0, 0.047, 0.051, 1.0, "trim"), ((ex + 0.0014, ey + 0.0015, ez - 0.023), 87.0, 0.0535, 0.0575, 1.0, "trim"),
                      ((ex + 0.003, ey + 0.003, ez - 0.058), 87.0, 0.0530, 0.0570, 1.0, "trim"), ((ex + 0.003, ey + 0.003, ez - 0.063), 87.0, 0.0455, 0.0495, 1.0, "trim"),
                      ((ex + 0.002, ey + 0.002, ez - 0.046), 87.0, 0.041, 0.045, 1.0, "trim")]
    return out + [((ex, ey, ez + 0.014), 87.0, 0.0480, 0.0525, 1.0, "top"), ((ex + 0.001, ey, ez - 0.018), 87.0, 0.0480, 0.0525, 1.0, "top"),
                  ((ex + 0.006, ey + 0.003, ez - 0.080), 87.0, 0.0445, 0.0485, 1.0, "top"), ((ex + 0.010, ey + 0.007, ez - 0.145), 87.0, 0.0425, 0.0460, 1.0, "top"),
                  ((wx - 0.002, wy - 0.002, wz + 0.052), 87.0, 0.0405, 0.0440, 1.0, "top"), ((wx - 0.0015, wy - 0.001, wz + 0.042), 87.0, 0.0330, 0.0365, 1.0, "trim"),
                  ((wx - 0.001, wy, wz + 0.038), 87.0, 0.0345, 0.0380, 1.0, "trim"), ((wx, wy, wz + 0.008), 87.0, 0.0330, 0.0365, 1.0, "trim"),
                  ((wx, wy, wz + 0.005), 87.0, 0.0280, 0.0310, 1.0, "trim"), ((wx, wy, wz + 0.022), 87.0, 0.0240, 0.0270, 1.0, "trim")]


def top(sleeves: str = "rolled", bottom: str = "band", wide: float = 1.0) -> bpy.types.Object:
    """One skin from the hem to the neck, the sleeves growing out of its armholes. sleeves: short, rolled or
    long; bottom: band, loose or tucked (hem()); wide: how loose it hangs over the waist."""
    c = Cage("top")
    angles = ring_angles(SEG)
    under = hem(bottom, wide)
    rings = under + [(*r, "top") for r in CHEST]
    low = len(under) + 2
    high = low + 3
    loops = []
    for i, (z, rx, ry, dy, _m) in enumerate(rings):
        row = []
        for k, p in enumerate(oval((0.0, dy, z), X, Y, rx * PUFF, ry * PUFF, angles, 2.25)):
            if low < i < high and k in (0, SEG // 2):
                row.append(None)  # inside an armhole
                continue
            w = torso_weights(p)
            side = "R" if p.x > 0.0 else "L"
            if low <= i <= high and k in (0, 1, SEG - 1, SEG // 2, SEG // 2 - 1, SEG // 2 + 1):
                w = mix_weights(w, {"upper_arm." + side: 1.0}, HOLE_SHARE)
            elif i == high + 1 and k in (0, SEG // 2):
                w = mix_weights(w, {"upper_arm." + side: 1.0}, 0.1)
            row.append(c.vert(p, w))
        loops.append(row)
    for i in range(len(rings) - 1):
        for k in range(SEG):
            if low <= i < high and k in (0, SEG - 1, SEG // 2, SEG // 2 - 1):
                continue
            j = (k + 1) % SEG
            c.face((loops[i][k], loops[i][j], loops[i + 1][j], loops[i + 1][k]), rings[i][4])
    for s, tag, mid in ((1.0, "R", 0), (-1.0, "L", SEG // 2)):
        front, back = (1, SEG - 1) if s > 0 else (SEG // 2 - 1, SEG // 2 + 1)
        before = [loops[high][mid]] + [loops[i][front] for i in range(high, low - 1, -1)] + [loops[low][mid]] + [loops[i][back] for i in range(low, high + 1)]
        colour = "top"
        for centre, down, ru, rv, share, after in sleeve(sleeves):
            a = math.radians(down)
            up = Vector((math.sin(a) * s, 0.0, math.cos(a)))

            def w(p, share=share, tag=tag):
                if share < 1.0:
                    return mix_weights({"chest": 1.0}, {"upper_arm." + tag: 1.0}, share)
                fore = ease((ELBOW[2] + 0.024 - p.z) / 0.048)
                hand = ease((WRIST[2] + 0.018 - p.z) / 0.03) * 0.5
                return {"upper_arm." + tag: 1.0 - fore, "forearm." + tag: fore * (1.0 - hand), "hand." + tag: fore * hand}
            ring = c.loop(oval(mirror(centre, s), up, Y, ru * PUFF, rv * PUFF, ring_angles(SLEEVE_SEG)), w)
            c.bridge(before, ring, colour)
            before, colour = ring, after
    return c.finish()


def bare_arms() -> list:
    """The upper arms under short sleeves, down to where the bare forearm (people_kit.hand) begins."""
    out = []
    ex, ey, ez = ELBOW
    for s, tag in ((-1.0, "L"), (1.0, "R")):
        c = Cage("upper." + tag)

        def w(p, tag=tag):
            fore = ease((ELBOW[2] + 0.024 - p.z) / 0.048)
            return {"upper_arm." + tag: 1.0 - fore, "forearm." + tag: fore}
        before = None
        for centre, ru, rv in (((0.1800, -0.004, 1.120), 0.0390, 0.0430), ((0.1850, -0.007, 1.060), 0.0385, 0.0425), ((ex - 0.001, ey, ez + 0.030), 0.0368, 0.0395),
                               ((ex, ey - 0.002, ez), 0.0358, 0.0385), (tuple(Vector(ELBOW).lerp(Vector(WRIST), 0.13)), 0.0352, 0.0374), (tuple(Vector(ELBOW).lerp(Vector(WRIST), 0.20)), 0.0335, 0.0355)):
            ring = c.loop(oval(mirror(centre, s), X * s, Y, ru * PUFF, rv * PUFF, ring_angles(8, 22.5)), w)
            if before:
                c.bridge(before, ring, "skin")
            before = ring
        out.append(c.finish())
    return out


def near_cloth(bvh, p, lift: float) -> Vector:
    """The place on a garment nearest to `p`, `lift` over its cloth."""
    at, n, _i, _d = bvh.find_nearest(Vector(p))
    if n.dot(Vector((at.x, at.y, 0.02))) < 0.0:
        n = -n
    return at + n * lift


def drape(bvhs: list, p, lift: float) -> Vector:
    """`p`, moved out from the body's middle until it lies `lift` over what the person wears there (the outermost
    of `bvhs`)."""
    p = Vector(p)
    way = Vector((p.x, p.y, 0.0)).normalized()
    far = 0.0
    for bvh in bvhs:
        hit, _n, _i, _d = bvh.ray_cast(Vector((0.0, 0.0, p.z)) + way * 0.6, -way)
        if hit is not None:
            far = max(far, Vector((hit.x, hit.y, 0.0)).dot(way))
    out = Vector((p.x, p.y, 0.0)).length
    return p if out >= far + lift else way * (far + lift) + Z * p.z


def collar(bvh, colour: str = "trim", stand: float = 1.0, points: float = 1.0) -> bpy.types.Object:
    """A shirt's collar: it stands round the neck, folds over and lies flat on the garment, open at the throat, with
    two points in front. stand: how high; points: how long they are (0.5: a round little collar)."""
    c = Cage("collar")
    rows = []
    stations = (0.0, 24.0, 48.0, 72.0, 96.0, 118.0, 137.0, 152.0, 163.0, 171.0)  # degrees round from the back
    for s in (-1.0, 1.0):
        for deg in (stations[::-1] if s < 0.0 else stations[1:]):
            a = math.radians(deg)
            d = Vector((s * math.sin(a), -math.cos(a), 0.0))
            front = ease((deg - 90.0) / 75.0)
            foot = Vector((d.x * 0.0590, d.y * 0.0590 - 0.003 + 0.006 * front, 1.294 - 0.020 * front))
            rise = 0.024 * stand * (1.0 - 0.55 * front)
            edge = foot + d * 0.034 - Z * 0.022
            if deg > 118.0:
                tip = Vector((s * 0.046, 0.108, 1.286 - 0.068 * points))
                throat = Vector((s * 0.010, 0.078, 1.262))
                edge = edge.lerp(tip, ease((deg - 118.0) / 34.0)) if deg <= 152.0 else tip.lerp(throat, (deg - 152.0) / 19.0)
            top_in, top_out = foot + Z * rise, foot + d * 0.0065 + Z * (rise + 0.001)
            upper, under = near_cloth(bvh, edge, 0.0085), near_cloth(bvh, edge.lerp(foot, 0.06), 0.001)
            fold = top_out.lerp(upper, 0.5)
            fold = near_cloth(bvh, fold, max(0.011, 0.011 + 0.006 * (1.0 - front)))
            rows.append(c.loop([foot - d * 0.002 - Z * 0.008, top_in, top_out, fold, upper, under], torso_weights))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour)
    for row in (rows[0], rows[-1]):
        c.fan(row, sum((v.co for v in row), Vector()) / len(row), torso_weights, colour)
    return c.finish()


def neckline(colour: str = "under") -> bpy.types.Object:
    """The shirt beneath, seen at the neck: a soft ring over the top's edge that closes the gap round the neck."""
    c = Cage("neckline")
    before = None
    for z, r, dy in ((1.2550, 0.0600, 0.0), (1.2850, 0.0585, -0.001), (1.3010, 0.0575, -0.002), (1.3075, 0.0552, -0.002), (1.3060, 0.0505, -0.001), (1.3020, 0.0430, 0.0)):
        ring = c.loop(oval((0.0, dy, z), X, Y, r * PUFF, r * PUFF, ring_angles(20)), torso_weights)
        if before:
            c.bridge(before, ring, colour)
        before = ring
    return c.finish(0)


def hood(bvh) -> list:
    """A hoodie's hood lying in soft folds on the back and round the neck, its two cords hanging in front."""
    c = Cage("hood")
    slice_ = [(-0.004, -0.012), (-0.002, 0.018), (0.010, 0.032), (0.028, 0.029), (0.044, 0.006), (0.040, -0.024), (0.018, -0.030)]
    rows = []
    n = 19
    for i in range(n):
        t = -1.0 + 2.0 * i / (n - 1)
        a = math.radians(-90.0 + 172.0 * t)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        back = 1.0 - ease(abs(t) / 0.75)
        front = ease((abs(t) - 0.45) / 0.55)
        foot = Vector((d.x * 0.060, d.y * 0.058 - 0.004 + 0.012 * front, 1.296 - 0.034 * front))
        pts = []
        for k, (out, up) in enumerate(slice_):
            low = 1.0 if k in (4, 5, 6) else 0.0
            pts.append(foot + d * (out * (1.0 + 0.55 * back - 0.45 * front)) + Vector((0.0, -0.012 * back * low, up * (1.0 - 0.42 * front) - 0.055 * back * low)))
        rows.append(c.loop(pts, torso_weights))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, "top")
    for row in (rows[0], rows[-1]):
        c.fan(row, sum((v.co for v in row), Vector()) / len(row), torso_weights, "top")
    bm = bmesh.new()
    for s, end in ((-1.0, 1.150), (1.0, 1.166)):
        pts, nor = [], []
        for x, z in ((0.020, 1.246), (0.025, 1.222), (0.028, 1.190), (0.028, end)):
            q, w = on_body(bvh, s * x, z, 0.004)
            pts.append(q)
            nor.append(w)
        band(bm, pts, nor, 0.0034, 0.0034)
        base._merge(bm, ellipsoid(Matrix.Translation(pts[-1]) @ Matrix.Diagonal((0.0052, 0.0050, 0.0085, 1.0)), 8, 5))
    return [c.finish(), weigh(plain("cords", bm, ["trim"]), torso_weights)]


def on_body(bvh, x: float, z: float, lift: float, side: float = 1.0) -> tuple:
    """A point `lift` over a garment at side offset x and height z, on its front (side 1) or back (-1)."""
    p, n = surface(bvh, (x, 0.0, z), (0.0, side, 0.0))
    return p + n * lift, n


def buttons(bvh, heights: list, colour: str = "metal", x: float = 0.0, size: float = 0.0068) -> bpy.types.Object:
    """A row of small round buttons down the front."""
    bm = bmesh.new()
    for z in heights:
        p, n = on_body(bvh, x, z, 0.0012)
        turn = Vector((0.0, 0.0, 1.0)).rotation_difference(n).to_matrix().to_4x4()
        base._merge(bm, ellipsoid(Matrix.Translation(p) @ turn @ Matrix.Diagonal((size, size, size * 0.5, 1.0)), 8, 4))
    return weigh(plain("buttons", bm, [colour]), torso_weights)


def placket(bvh, low: float, high: float, colour: str = "trim", half: float = 0.011) -> bpy.types.Object:
    """The strip a shirt or coat buttons on, down the front."""
    c = Cage("placket")
    rows = []
    for i in range(9):
        z = low + (high - low) * i / 8.0
        row = []
        for x, lift in ((-half, -0.001), (-half * 0.86, 0.0032), (half * 0.86, 0.0032), (half, -0.001)):
            row.append(on_body(bvh, x, z, lift)[0])
        rows.append(c.loop(row, torso_weights))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour, False)
    return c.finish(0, Y)


def patch(bvh, outline: list, lift: float, colour: str, weights, side: float = 1.0, name: str = "patch") -> bpy.types.Object:
    """A flat piece sewn onto a garment (a pocket, a badge): `outline` in (x, z), its edge turned down to the cloth."""
    c = Cage(name)
    mid = (sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline))
    rows = []
    for share, up in ((1.0, -0.001), (0.985, lift), (0.55, lift * 1.15)):
        rows.append(c.loop([on_body(bvh, mid[0] + (x - mid[0]) * share, mid[1] + (z - mid[1]) * share, up, side)[0] for x, z in outline], weights))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour)
    c.fan(rows[-1], on_body(bvh, mid[0], mid[1], lift * 1.15, side)[0], weights, colour)
    return c.finish(0, Y * side)


def rounded(x: float, z: float, w: float, h: float, drop: float = 0.25) -> list:
    """A pocket's outline round (x, z): straight on top, rounded below."""
    out = [(x - w, z + h), (x - w * 0.33, z + h), (x + w * 0.33, z + h), (x + w, z + h), (x + w, z + h * 0.1), (x + w * 0.96, z - h * (1.0 - drop))]
    out += [(x + w * 0.55, z - h), (x, z - h * 1.06), (x - w * 0.55, z - h), (x - w * 0.96, z - h * (1.0 - drop)), (x - w, z + h * 0.1)]
    return out


def heart(x: float, z: float, r: float) -> list:
    out = []
    for k in range(20):
        t = 2.0 * math.pi * k / 20
        out.append((x + r * math.sin(t) ** 3, z + r * (0.81 * math.cos(t) - 0.31 * math.cos(2 * t) - 0.125 * math.cos(3 * t) - 0.06 * math.cos(4 * t))))
    return out


def leaf(x: float, z: float, r: float, lean: float = 0.5) -> list:
    out = []
    for k in range(16):
        t = 2.0 * math.pi * k / 16
        u, v = r * 0.55 * math.sin(t) * (1.0 + 0.25 * math.cos(t)), r * math.cos(t)
        out.append((x + u * math.cos(lean) + v * math.sin(lean), z - u * math.sin(lean) + v * math.cos(lean)))
    return out


# ---------------------------------------------------------------- legs

def leg_weights(p) -> dict:
    """The hips, thighs and shins' shares of trousers at `p`."""
    down = ease((HIP_Z + 0.055 - p.z) / 0.13)
    right = ease((p.x + 0.04) / 0.08)
    shin = ease((KNEE_Z + 0.042 + 0.10 * p.y - p.z) / 0.084)
    out = {"hips": 1.0 - down * 0.96}
    for tag, share in (("R", right), ("L", 1.0 - right)):
        out["thigh." + tag] = down * 0.96 * share * (1.0 - shin)
        out["shin." + tag] = down * 0.96 * share * shin
    return out


def trousers(length: str = "long", wide: float = 1.0, colour: str = "bottom") -> bpy.types.Object:
    """Trousers in one skin: a pelvis that splits at the crotch into two legs. length: shorts (a turned-up hem
    over the knee), long (gathered a little over the shoe) or tucked (into boots)."""
    c = Cage("trousers")
    pelvis = [(0.935, 0.118, 0.084, 0.0), (0.905, 0.124, 0.090, 0.0), (0.872, 0.130, 0.096, 0.0), (0.83, 0.143, 0.106, -0.003), (0.785, 0.150, 0.111, -0.007), (0.745, 0.152, 0.109, -0.007)]
    rows = [c.loop(oval((0.0, dy, z), X, Y, rx * PUFF, ry * PUFF, ring_angles(SEG), 2.3), leg_weights) for z, rx, ry, dy in pelvis]
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour)
    last = rows[-1]
    crotch = c.loop([(0.0, 0.055, 0.707), (0.0, -0.004, 0.698), (0.0, -0.066, 0.707)], leg_weights)
    q = SEG // 4
    halves = {"R": [last[k % SEG] for k in range(3 * q, 5 * q + 1)] + crotch, "L": [last[k] for k in range(3 * q, q - 1, -1)] + crotch}
    # (height, middle's distance out, half width, half depth, middle forward, colour)
    if length == "shorts":
        legs = [(0.665, 0.0885, 0.0755, 0.090, 0.0, colour), (0.610, 0.0885, 0.0740, 0.086, 0.002, colour), (0.560, 0.0890, 0.0750, 0.086, 0.002, colour),
                (0.541, 0.0892, 0.0755, 0.087, 0.002, colour), (0.538, 0.0892, 0.0790, 0.091, 0.002, colour), (0.508, 0.0895, 0.0800, 0.092, 0.002, colour),
                (0.504, 0.0895, 0.0735, 0.084, 0.002, colour), (0.532, 0.0892, 0.0680, 0.078, 0.002, colour)]
    else:
        w = wide
        legs = [(0.665, 0.0885, 0.0745 * w, 0.088 * w, 0.0, colour), (0.600, 0.0885, 0.0700 * w, 0.081 * w, 0.002, colour), (0.530, 0.0890, 0.0655 * w, 0.075 * w, 0.004, colour),
                (0.478, 0.0890, 0.0635 * w, 0.073 * w, 0.008, colour), (0.430, 0.0890, 0.0615 * w, 0.070 * w, 0.003, colour), (0.360, 0.0890, 0.0620 * w, 0.071 * w, -0.006, colour),
                (0.270, 0.0890, 0.0605 * w, 0.069 * w, -0.004, colour)]
        if length == "tucked":
            legs += [(0.235, 0.0890, 0.0560, 0.062, -0.002, colour), (0.205, 0.0890, 0.0440, 0.048, 0.0, colour)]
        else:
            legs += [(0.180, 0.0890, 0.0600 * w, 0.067 * w, 0.0, colour), (0.132, 0.0890, 0.0615 * w, 0.070 * w, 0.004, colour), (0.106, 0.0890, 0.0630 * w, 0.072 * w, 0.006, colour),
                     (0.092, 0.0890, 0.0620 * w, 0.071 * w, 0.006, colour), (0.090, 0.0890, 0.0560 * w, 0.064 * w, 0.006, colour), (0.112, 0.0890, 0.0520 * w, 0.060 * w, 0.006, colour)]
    for s, tag in ((1.0, "R"), (-1.0, "L")):
        before = halves[tag]
        for z, x, rx, ry, dy, col in legs:
            ring = c.loop(oval((x * s, dy, z), X * s, Y, rx * PUFF, ry * PUFF, ring_angles(12, -120.0)), leg_weights)
            c.bridge(before, ring, col)
            before = ring
    return c.finish()


def skirt_weights(share: float = 0.55):
    """A skirt follows the thighs by `share` on each side and its middle stays with the hips."""
    def weights(p) -> dict:
        down = ease((HIP_Z + 0.02 - p.z) / 0.30)
        out = {"hips": 1.0 - share * down}
        right = ease((p.x + 0.09) / 0.18)
        out["thigh.R"], out["thigh.L"] = share * down * right, share * down * (1.0 - right)
        return out
    return weights


def skirt(length: float = 0.47, flare: float = 1.0, colour: str = "bottom", pleats: int = 8, waist: float = 0.916, band_colour: str = "") -> bpy.types.Object:
    """A skirt from the waist to height `length`, falling in soft pleats that open towards the hem; the hem is
    turned under."""
    c = Cage("skirt")
    w = skirt_weights()
    seg = pleats * 4
    rings = []
    # (height, half width, half depth, depth of the pleats)
    rings.append((waist, 0.131, 0.100, 0.0))
    rings.append((waist - 0.030, 0.134, 0.103, 0.0))
    for t in (0.10, 0.28, 0.5, 0.74, 0.94, 1.0):
        z = (waist - 0.030) + (length - waist + 0.030) * t
        grow = 0.024 * ease(t / 0.35) + 0.058 * flare * t
        rings.append((z, 0.135 + grow, 0.104 + grow * 1.05, 0.0045 + 0.0165 * t * (0.4 + 0.6 * flare)))
    rows = []
    for z, rx, ry, deep in rings:
        pts = []
        for k, deg in enumerate(ring_angles(seg)):
            fold = math.cos(2.0 * math.pi * k / 4.0 + 0.6)
            pts.append(oval((0.0, -0.003, z), X, Y, (rx + deep * fold) * PUFF, (ry + deep * fold) * PUFF, [deg], 2.1)[0])
        rows.append(c.loop(pts, w))
    inner = c.loop([Vector((p.co.x * 0.95, p.co.y * 0.95, p.co.z + 0.004)) for p in rows[-1]], w)
    lining = c.loop([Vector((p.co.x * 0.90, p.co.y * 0.90, p.co.z + 0.05)) for p in rows[-1]], w)
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        c.bridge(a, b, band_colour if band_colour and i == 0 else colour)
    c.bridge(rows[-1], inner, colour)
    c.bridge(inner, lining, colour)
    return c.finish()


def belt(z: float = 0.914, colour: str = "shoes", out: float = 0.0) -> list:
    """A belt round the waist with a metal buckle; out: how much wider than the trousers' waist."""
    c = Cage("belt")
    rows = []
    for dz, thick in ((-0.016, 0.0), (-0.015, 0.006), (0.015, 0.006), (0.016, 0.0)):
        rows.append(c.loop(oval((0.0, 0.0, z + dz), X, Y, (0.130 + out + thick) * PUFF, (0.098 + out + thick) * PUFF, ring_angles(24), 2.25), torso_weights))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour)
    bm = soft_box((0.0, 0.1080 + out, z), (0.019, 0.0035, 0.0165), 1)
    return [c.finish(0), weigh(plain("buckle", bm, ["metal"]), torso_weights)]


def bare_leg(s: float, tag: str, sock_top: float = 0.248) -> bpy.types.Object:
    """Thigh to ankle: a kneecap, a calf that swells at the back, and a sock with a folded top at `sock_top`."""
    c = Cage("leg." + tag)
    shape = [(0.590, 0.060, 0.063, 0.0), (0.530, 0.0565, 0.060, 0.0), (0.495, 0.0520, 0.056, 0.004), (0.466, 0.0510, 0.060, 0.012), (0.434, 0.0465, 0.052, 0.007),
             (0.396, 0.0505, 0.054, -0.005), (0.345, 0.0550, 0.062, -0.013), (0.300, 0.0510, 0.057, -0.011), (0.262, 0.0450, 0.049, -0.006), (0.210, 0.0400, 0.0425, -0.003),
             (0.105, 0.0350, 0.037, 0.0), (0.085, 0.0330, 0.035, 0.0)]

    def at(z: float) -> tuple:
        for a, b in zip(shape, shape[1:]):
            if a[0] >= z >= b[0]:
                t = (a[0] - z) / (a[0] - b[0])
                return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
        return shape[-1][1:]
    rings = [(*r, "skin") for r in shape if r[0] > sock_top + 0.012]
    rx, ry, dy = at(sock_top)
    rings += [(sock_top, rx, ry, dy, "socks"), (sock_top + 0.004, rx + 0.0055, ry + 0.006, dy, "socks"), (sock_top - 0.036, rx + 0.0045, ry + 0.005, dy, "socks"),
              (sock_top - 0.042, rx - 0.0005, ry - 0.0005, dy, "socks")]
    rings += [(*r, "socks") for r in shape if r[0] < sock_top - 0.055]

    def weights(p) -> dict:
        shin = ease((KNEE_Z + 0.042 + 0.10 * p.y - p.z) / 0.078)
        hip = ease((p.z - HIP_Z + 0.02) / 0.06)
        foot = ease((0.128 - p.z) / 0.045)
        return {"thigh." + tag: (1.0 - shin) * (1.0 - hip), "shin." + tag: shin * (1.0 - foot), "foot." + tag: foot, "hips": hip}
    before = None
    for i, (z, rx, ry, dy, _m) in enumerate(rings):
        ring = c.loop(oval((s * HIP_X, dy, z), X, Y, rx * PUFF, ry * PUFF, ring_angles(8, 22.5)), weights)
        if before:
            c.bridge(before, ring, rings[i - 1][4])
        before = ring
    return c.finish()


# ---------------------------------------------------------------- shoes

def shoe(s: float, tag: str, style: str = "trainer") -> list:
    """A chunky shoe: a thick sole and a rounded upper. style: trainer (a padded collar, a tongue, laces), shoe
    (plain, low) or boot (a shaft up the shin with a turned top)."""
    c = Cage("shoe." + tag)
    x0 = s * HIP_X
    n = 14

    def sole_point(deg: float, grow: float) -> Vector:
        """The sole's outline at `deg` (0 the toe, turning outwards), `grow` metres wider."""
        a = math.radians(deg)
        y = 0.038 + (0.122 + grow) * math.copysign(abs(math.cos(a)) ** 0.9, math.cos(a))
        u = (y + 0.084) / 0.244
        half = 0.0395 + 0.0115 * ease((u - 0.25) / 0.4) - 0.004 * ease((u - 0.8) / 0.2)
        x = (half + grow) * math.copysign(abs(math.sin(a)) ** 0.75, math.sin(a))
        inner = -0.005 * ease((u - 0.55) / 0.45) + 0.002  # the big toe side runs straighter
        return Vector((x0 + s * (x + inner), y, 0.0))

    def ankle_point(deg: float, out: float) -> Vector:
        a = math.radians(deg)
        return Vector((x0 + s * (0.0400 + out) * math.sin(a), -0.003 + (0.0440 + out) * math.cos(a), 0.0))
    angles = ring_angles(n)
    foot = "foot." + tag

    def shin_weights(p) -> dict:
        up = ease((p.z - 0.10) / 0.06)
        return {foot: 1.0 - up, "shin." + tag: up}

    def sole_ring(z: float, grow: float) -> list:
        return c.loop([p + Z * (z + 0.010 * ease((p.y - 0.095) / 0.07) * (1.0 - z / 0.06)) for p in (sole_point(d, grow) for d in angles)], foot)
    thick = 0.033 if style == "trainer" else 0.024
    rows = [(sole_ring(0.0, -0.006), "sole"), (sole_ring(0.003, 0.0), "sole"), (sole_ring(thick * 0.55, 0.0015), "sole"), (sole_ring(thick, 0.0), "sole"), (sole_ring(thick + 0.003, -0.0065), "shoes")]
    low = thick + 0.001
    top_z = {"trainer": 0.124, "shoe": 0.104, "boot": 0.128}[style]
    for t, h, puff in ((0.02, 0.24, 0.0), (0.16, 0.50, 0.001), (0.42, 0.70, 0.001), (0.74, 0.87, 0.0), (1.0, 1.0, 0.0)):
        ring = []
        for d in angles:
            a, b = sole_point(d, -0.0045 + puff), ankle_point(d, 0.0)
            toe = ease((math.cos(math.radians(d)) - 0.1) / 0.8)
            p = a.lerp(b, t)
            high = top_z + 0.010 * ease((-math.cos(math.radians(d)) - 0.2) / 0.8)
            p.z = low + (high - low) * h * (1.0 - 0.30 * toe * (1.0 - t))
            ring.append(p)
        rows.append((c.loop(ring, foot), "shoes"))
    if style == "boot":
        ends = [(0.006, 0.165, "shoes"), (0.013, 0.215, "shoes"), (0.016, 0.250, "trim"), (0.023, 0.252, "trim"), (0.022, 0.276, "trim"), (0.015, 0.280, "trim"), (0.009, 0.262, "trim")]
        for out, z, colour in ends:
            rows.append((c.loop([ankle_point(d, out) + Z * z for d in angles], shin_weights), colour))
    else:
        rim = "trim" if style == "trainer" else "shoes"
        rows[-1] = (rows[-1][0], rim)
        for out, z, colour in ((0.005, 0.008, rim), (0.0, 0.015, rim), (-0.006, 0.006, rim), (-0.007, -0.012, rim)):
            ring = [ankle_point(d, out) + Z * (top_z + 0.010 * ease((-math.cos(math.radians(d)) - 0.2) / 0.8) + z) for d in angles]
            rows.append((c.loop(ring, foot), colour))
    for (a, colour), (b, _c) in zip(rows, rows[1:]):
        c.bridge(a, b, colour)
    c.fan(rows[0][0], (x0, 0.035, 0.002), foot, "sole")
    upper = c.finish()
    if style != "trainer":
        return [upper]
    bvh = bvh_of(upper)
    bm = bmesh.new()
    for y, w in ((0.052, 0.021), (0.069, 0.023), (0.086, 0.024)):
        pts, nor = [], []
        for k in range(5):
            u = -1.0 + 0.5 * k
            loc, nrm, _i, _d = bvh.ray_cast(Vector((x0 + w * u, y + 0.004 * abs(u), 0.3)), -Z)
            pts.append(loc)
            nor.append(nrm)
        band(bm, pts, nor, 0.0042, 0.0042)
    laces = weigh(plain("laces." + tag, bm, ["trim"]), foot)
    t = Cage("tongue." + tag)
    rows2 = []
    for y, z, half in ((0.049, 0.119, 0.018), (0.0425, 0.138, 0.019), (0.036, 0.153, 0.016)):
        rows2.append(t.loop([(x0 - half, y - 0.004, z), (x0, y + 0.002, z + 0.002), (x0 + half, y - 0.004, z), (x0 + half * 0.9, y - 0.011, z), (x0 - half * 0.9, y - 0.011, z)], foot))
    for a, b in zip(rows2, rows2[1:]):
        t.bridge(a, b, "shoes")
    t.fan(rows2[-1], (x0, 0.030, 0.158), foot, "shoes")
    return [upper, laces, t.finish(0)]


# ---------------------------------------------------------------- over the rest

def shell(name: str, bvh, rows: list, colour: str, weights, lift: float = 0.007, levels: int = 1) -> bpy.types.Object:
    """A second layer lying `lift` over a garment: `rows` of (degrees round from the front, height) points going
    down, each found by a ray out from the body's middle; its rim is turned under."""
    c = Cage(name)

    def at(deg: float, z: float, up: float) -> Vector:
        a = math.radians(deg)
        d = Vector((math.sin(a), math.cos(a), 0.0))
        p, n = surface(bvh, (0.0, -0.002, z), d)
        flat = Vector((n.x, n.y, 0.0)).normalized()
        return p + flat * up
    grid = [[at(deg, z, lift) for deg, z in row] for row in rows]
    verts = [c.loop(row, weights) for row in grid]
    for a, b in zip(verts, verts[1:]):
        c.bridge(a, b, colour, False)
    # The rim: down to the cloth all the way round.
    edge = verts[0][:] + [row[-1] for row in verts[1:]] + verts[-1][-2::-1] + [row[0] for row in verts[-2:0:-1]]
    spots = rows[0][:] + [row[-1] for row in rows[1:]] + rows[-1][-2::-1] + [row[0] for row in rows[-2:0:-1]]
    under = c.loop([at(deg, z, -0.003) for deg, z in spots], weights)
    c.bridge(edge, under, colour)
    return c.finish(levels)


def vest(bvh, colour: str = "extra") -> list:
    """A buttoned waistcoat over a shirt: a V at the throat, two points below, cut away round the arms."""
    rows = []
    n = 33
    for t in (0.0, 0.10, 0.24, 0.40, 0.60, 0.80, 1.0):
        edge = 1.0 + 26.0 * (1.0 - ease(t / 0.46)) + 7.0 * ease((t - 0.82) / 0.18)  # degrees from the middle in front
        row = []
        for k in range(n):
            deg = (180.0 - edge) * (-1.0 + 2.0 * k / (n - 1)) + 180.0  # from one front edge round the back to the other
            round_ = min(deg, 360.0 - deg)  # from the front, 90 at the side
            side = 1.0 - ease((abs(round_ - 92.0) - 26.0) / 24.0)
            front = 1.0 - ease((round_ - 40.0) / 40.0)
            high = 1.236 - 0.166 * side
            low = 0.912 - 0.026 * front * ease(round_ / 14.0)
            row.append((deg, high + (low - high) * t))
        rows.append(row)
    cloth = shell("vest", bvh, rows, colour, torso_weights, 0.0085)
    return [cloth, buttons(bvh_of(cloth), [0.950, 1.000, 1.050, 1.100], "metal", 0.010, 0.0075)]


def apron(bvh, skirt_bvh=None, low: float = 0.52, bib: bool = True, colour: str = "extra") -> list:
    """An apron: a front that falls from a tied waistband, a bib up the chest held by a neck strap, a pocket and
    a bow behind."""
    parts = []
    w = skirt_weights()

    def over(bvhs, x: float, z: float, lift: float) -> Vector:
        best = None
        for tree in bvhs:
            if tree is None:
                continue
            hit, n, _i, _d = tree.ray_cast(Vector((x, 0.6, z)), Vector((0.0, -1.0, 0.0)))
            if hit is not None and (best is None or hit.y > best[0].y):
                best = (hit, n)
        if best is None:
            raise RuntimeError("apron: nothing under it at %.2f, %.2f" % (x, z))
        return best[0] + (best[1] + Y).normalized() * lift
    c = Cage("apron")
    rows = []
    trees = (skirt_bvh, bvh)
    cols = 11
    for i in range(8):
        t = i / 7.0
        z = 0.922 + (low - 0.922) * t
        half = 0.088 + 0.034 * ease(t / 0.6)
        round_ = ease((t - 0.8) / 0.2)
        row = []
        for k in range(cols):
            u = -1.0 + 2.0 * k / (cols - 1)
            row.append(over(trees, u * half * (1.0 - 0.10 * round_), z + 0.030 * round_ * abs(u) ** 3, 0.009 + 0.004 * t))
        rows.append(row)
    verts = [c.loop(row, w) for row in rows]
    for a, b in zip(verts, verts[1:]):
        c.bridge(a, b, colour, False)
    ring = verts[0][:] + [r[-1] for r in verts[1:]] + verts[-1][-2::-1] + [r[0] for r in verts[-2:0:-1]]
    back = c.loop([v.co - Y * 0.010 for v in ring], w)
    c.bridge(ring, back, colour)
    parts.append(c.finish(1))
    if bib:
        b = Cage("bib")
        rows = []
        for i in range(6):
            t = i / 5.0
            z = 0.930 + (1.165 - 0.930) * t
            half = 0.086 - 0.018 * t
            rows.append(b.loop([over((bvh,), (-1.0 + 2.0 * k / 6) * half, z, 0.008) for k in range(7)], torso_weights))
        for p, q in zip(rows, rows[1:]):
            b.bridge(p, q, colour, False)
        ring = rows[0][:] + [r[-1] for r in rows[1:]] + rows[-1][-2::-1] + [r[0] for r in rows[-2:0:-1]]
        b.bridge(ring, b.loop([v.co - Y * 0.011 for v in ring], torso_weights), colour)
        parts.append(b.finish(1))
        bm = bmesh.new()
        for s in (-1.0, 1.0):
            pts, nor = [], []
            for x, z in ((0.062, 1.155), (0.063, 1.19), (0.062, 1.225), (0.058, 1.255)):
                p = over((bvh,), s * x, z, 0.004)
                pts.append(p)
                nor.append((p - Vector((0.0, 0.0, 1.12))).normalized())
            pts.append(Vector((s * 0.056, 0.020, 1.285)))
            nor.append(Vector((s * 0.3, 0.0, 1.0)))
            band(bm, pts, nor, 0.0115, 0.004)
        parts.append(weigh(plain("apron_straps", bm, [colour]), torso_weights))
    c = Cage("waistband")
    rows = []
    for dz, out in ((-0.017, -0.002), (-0.015, 0.008), (0.015, 0.008), (0.017, -0.002)):
        rows.append(c.loop(oval((0.0, 0.0, 0.922 + dz), X, Y, (0.131 + out) * PUFF, (0.101 + out) * PUFF, ring_angles(24), 2.25), torso_weights))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour)
    parts.append(c.finish(0))
    parts += bow((0.0, -0.118, 0.918), 0.052, colour, "hips", Vector((0.0, -1.0, 0.0)))
    return parts


def bow(at, size: float, colour: str, weights, out: Vector) -> list:
    """A tied bow: two loops, a knot and two tails."""
    at = Vector(at)
    side = Z.cross(out).normalized()
    bm = bmesh.new()
    for s in (-1.0, 1.0):
        m = Matrix.Translation(at + side * (s * size * 0.62) + out * 0.010 + Z * size * 0.10)
        turn = Matrix((side, out, Z)).transposed().to_4x4() @ Matrix.Rotation(math.radians(16.0 * s), 4, "Y")
        part = ellipsoid(m @ turn @ Matrix.Diagonal((size * 0.62, size * 0.24, size * 0.40, 1.0)), 10, 6)
        base._merge(bm, part)
        pts = [at + out * 0.008, at + side * (s * size * 0.35) + out * 0.016 - Z * size * 0.9, at + side * (s * size * 0.62) + out * 0.012 - Z * size * 2.0]
        band(bm, pts, [out] * 3, size * 0.22, 0.004)
    base._merge(bm, ellipsoid(Matrix.Translation(at + out * 0.014) @ Matrix.Diagonal((size * 0.22, size * 0.2, size * 0.22, 1.0)), 8, 6))
    return [weigh(plain("bow", bm, [colour]), weights)]


def shawl(bvh, colour: str = "extra") -> list:
    """A knitted shawl round the shoulders, crossed in front and closed with a brooch, its edge scalloped."""
    c = Cage("shawl")
    n = 28

    def w(p) -> dict:
        out = torso_weights(Vector((p.x, p.y, min(p.z, 1.24))))
        arm = ease((abs(p.x) - 0.12) / 0.08) * 0.85
        return mix_weights(out, {"upper_arm." + ("R" if p.x > 0.0 else "L"): 1.0}, arm)
    rows = []
    for t in (0.0, 0.10, 0.30, 0.55, 0.80, 1.0):
        row = []
        for k in range(n):
            a = 2.0 * math.pi * k / n
            d = Vector((math.sin(a), math.cos(a), 0.0))
            front, back = max(0.0, d.y), max(0.0, -d.y)
            low = 1.105 - 0.055 * front ** 2 - 0.075 * back ** 2 + (0.010 if k % 2 else 0.0) * (1.0 if t == 1.0 else 0.0)
            rx, ry = 0.068 + 0.150 * ease(t / 0.75) ** 0.8, 0.066 + 0.070 * ease(t / 0.7) ** 0.8
            p = drape([bvh], Vector((d.x * rx, d.y * ry - 0.002, 1.306 + (low - 1.306) * t ** 0.92)), 0.006 + 0.012 * ease(t / 0.3))
            if t > 0.0:  # and over the shoulders
                hit, _n, _i, _d = bvh.ray_cast(Vector((p.x, p.y, 1.7)), -Z)
                if hit is not None:
                    p.z = max(p.z, hit.z + 0.015)
            row.append(p)
        rows.append(c.loop(row, w))
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour)
    inner = c.loop([Vector((v.co.x * 0.93, v.co.y * 0.93, v.co.z + 0.012)) for v in rows[-1]], w)
    c.bridge(rows[-1], inner, colour)
    neck = c.loop([Vector((v.co.x * 0.84, v.co.y * 0.84, v.co.z - 0.018)) for v in rows[0]], w)
    c.bridge(neck, rows[0], colour)
    cloth = c.finish()
    tree = bvh_of(cloth)
    p, nor = surface(tree, (0.0, 0.0, 1.205), (0.0, 1.0, 0.0))
    turn = Vector((0.0, 0.0, 1.0)).rotation_difference(nor).to_matrix().to_4x4()
    bm = ellipsoid(Matrix.Translation(p + nor * 0.003) @ turn @ Matrix.Diagonal((0.0155, 0.0155, 0.007, 1.0)), 12, 6)
    return [cloth, weigh(plain("brooch", bm, ["metal"]), torso_weights)]


def scarf(colour: str = "extra") -> list:
    """A thick scarf wound round the neck, one end hanging down the front."""
    c = Cage("scarf")
    n = 18
    rows = []
    for deg in ring_angles(8):
        a = math.radians(deg)
        row = []
        for k in range(n):
            b = 2.0 * math.pi * k / n
            d = Vector((math.sin(b), math.cos(b), 0.0))
            r = 0.071 + 0.024 * math.cos(a) + 0.003 * math.sin(3.0 * b)
            row.append(Vector((d.x * r, d.y * r + 0.004, 1.298 + 0.026 * math.sin(a) - 0.014 * max(0.0, d.y))))
        rows.append(c.loop(row, torso_weights))
    for a, b in zip(rows, rows[1:] + rows[:1]):
        c.bridge(a, b, colour)
    bm = bmesh.new()
    pts = [Vector((0.030, 0.088, 1.285)), Vector((0.040, 0.118, 1.235)), Vector((0.046, 0.128, 1.17)), Vector((0.050, 0.131, 1.10))]
    band(bm, pts, [Vector((0.1, 1.0, 0.1))] * 4, 0.027, 0.010)
    return [c.finish(), weigh(plain("scarf_end", bm, [colour]), torso_weights)]


def coat_tails(bvhs: list, colour: str = "top", low: float = 0.50, trim: str = "trim") -> bpy.types.Object:
    """The long part of a coat from the waist to height `low`, over what is worn under it (`bvhs`), open a little in
    front, with a trimmed hem."""
    c = Cage("coat_tails")
    w = skirt_weights(0.6)
    n = 29
    rows = []
    for z_share, grow in ((0.0, 0.0), (0.12, 0.012), (0.35, 0.030), (0.65, 0.044), (0.91, 0.056), (0.925, 0.057), (1.0, 0.060)):
        z = 0.945 + (low - 0.945) * z_share
        row = []
        for k in range(n):
            u = -1.0 + 2.0 * k / (n - 1)
            deg = 180.0 + (176.5 - 7.0 * z_share) * u
            a = math.radians(deg)
            fold = 0.006 * z_share * math.cos(u * 15.0)
            row.append(drape(bvhs, Vector((math.sin(a) * (0.150 + grow + fold), math.cos(a) * (0.113 + grow + fold) + 0.002, z)), 0.009 + 0.004 * z_share))
        rows.append(c.loop(row, w))
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        c.bridge(a, b, trim if i == len(rows) - 2 else colour, False)
    ring = rows[0][:] + [r[-1] for r in rows[1:]] + rows[-1][-2::-1] + [r[0] for r in rows[-2:0:-1]]
    c.bridge(ring, c.loop([Vector((v.co.x * 0.955, v.co.y * 0.94, v.co.z + 0.002)) for v in ring], w), colour)
    return c.finish()


def braces(bvh, colour: str = "bottom") -> list:
    """Dungarees over a shirt: a bib with a pocket, straps over the shoulders and round buttons."""
    parts = []
    b = Cage("bib")
    rows = []
    for i in range(6):
        t = i / 5.0
        z = 0.915 + (1.145 - 0.915) * t
        half = 0.105 - 0.032 * t
        rows.append(b.loop([on_body(bvh, (-1.0 + 2.0 * k / 6) * half, z, 0.008)[0] for k in range(7)], torso_weights))
    for p, q in zip(rows, rows[1:]):
        b.bridge(p, q, colour, False)
    ring = rows[0][:] + [r[-1] for r in rows[1:]] + rows[-1][-2::-1] + [r[0] for r in rows[-2:0:-1]]
    b.bridge(ring, b.loop([v.co - Y * 0.011 for v in ring], torso_weights), colour)
    bib = b.finish(1)
    parts.append(bib)
    tree = bvh_of(bib)
    parts.append(patch(tree, rounded(0.0, 1.045, 0.042, 0.036), 0.004, colour, torso_weights, name="bib_pocket"))
    bm, knobs = bmesh.new(), bmesh.new()
    for s in (-1.0, 1.0):
        pts, nor = [], []
        for x, z, side in ((0.066, 1.120, 1.0), (0.071, 1.160, 1.0), (0.074, 1.195, 1.0), (0.076, 0.045, 0.0), (0.075, 0.005, 0.0), (0.072, -0.040, 0.0), (0.069, 1.222, -1.0), (0.064, 1.180, -1.0), (0.056, 1.14, -1.0),
                           (0.046, 1.06, -1.0), (0.038, 0.98, -1.0), (0.034, 0.915, -1.0)):
            if side == 0.0:  # over the shoulder: x, y seen from above
                p, n, _i, _d = bvh.ray_cast(Vector((s * x, z, 1.7)), -Z)
                p = p + n * 0.0055
            else:
                p, n = on_body(bvh, s * x, z, 0.0055, side)
            pts.append(p)
            nor.append(n)
        band(bm, pts, nor, 0.0125, 0.0045)
        p, n = on_body(tree, s * 0.064, 1.127, 0.006)
        turn = Vector((0.0, 0.0, 1.0)).rotation_difference(n).to_matrix().to_4x4()
        base._merge(knobs, ellipsoid(Matrix.Translation(p) @ turn @ Matrix.Diagonal((0.0095, 0.0095, 0.0045, 1.0)), 10, 5))
    parts.append(weigh(plain("braces", bm, [colour]), torso_weights))
    parts.append(weigh(plain("brace_buttons", knobs, ["metal"]), torso_weights))
    return parts
