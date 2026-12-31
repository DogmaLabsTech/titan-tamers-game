"""The townsfolk's bodies (build_folk.py): their joints and bones, how every point follows them, the body under the
clothes (what cloth falls on), hands, bare arms and legs, and shoes. All standing with the arms a little out, so that
sleeves hang well; metres, feet on z = 0, y forward.
"""

import math

import numpy as np

import folk_sdf as sdf
from folk_mesh import Piece, thinned
from folk_sdf import capsule, chain, cut, ease, ellipsoid, join, unit, vec

LEAN = 33.0
"""How far the arms stand out at rest (degrees)."""


class Frame:
    """Where a kid's joints are."""
    hip = vec(0.0740, 0.0, 0.745)
    knee = vec(0.0790, 0.006, 0.408)
    ankle = vec(0.0820, -0.010, 0.078)
    toe = vec(0.0960, 0.105, 0.030)
    shoulder = vec(0.1300, -0.006, 1.192)
    elbow = shoulder + 0.222 * vec(math.sin(math.radians(LEAN)), -0.02, -math.cos(math.radians(LEAN)))
    wrist = elbow + 0.196 * unit(vec(math.sin(math.radians(LEAN - 5.0)), 0.115, -math.cos(math.radians(LEAN - 5.0))))
    hand_way = unit(wrist - elbow)
    hips, spine, chest, neck, head = (vec(0.0, y, z) for y, z in ((0.0, 0.790), (0.0, 0.900), (0.0, 1.045), (-0.008, 1.232), (-0.004, 1.312)))


F = Frame
ARM_TURN = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=float)


def hand_axes() -> np.ndarray:
    """The right hand's own axes as columns: out of the back of the hand, towards the thumb, up the arm."""
    up = -F.hand_way
    thumb = unit(vec(-0.22, 1.0, 0.0) - up * (vec(-0.22, 1.0, 0.0) @ up))
    return np.stack([np.cross(thumb, up), thumb, up], -1)


HAND = hand_axes()


def bones() -> list:
    """(name, head, tail, parent, connected): the names every person of the game has (keeper_kit.bones())."""
    out = [("root", (0, 0, 0), (0, 0.25, 0), None, False), ("hips", F.hips, F.spine, "root", False), ("spine", F.spine, F.chest, "hips", True),
           ("chest", F.chest, F.neck, "spine", True), ("neck", F.neck, F.head, "chest", True), ("head", F.head, F.head + vec(0, 0, 0.25), "neck", True)]
    for s, t in ((-1.0, "L"), (1.0, "R")):
        m = vec(s, 1.0, 1.0)
        knuckles = F.wrist + HAND @ vec(0.0, 0.0, -0.066)
        thumb = F.wrist + HAND @ vec(-0.006, 0.020, -0.020)
        out += [("thigh." + t, F.hip * m, F.knee * m, "hips", False), ("shin." + t, F.knee * m, F.ankle * m, "thigh." + t, True), ("foot." + t, F.ankle * m, vec(F.toe[0], F.toe[1], F.ankle[2]) * m, "shin." + t, True),
                ("upper_arm." + t, F.shoulder * m, F.elbow * m, "chest", False), ("forearm." + t, F.elbow * m, F.wrist * m, "upper_arm." + t, True),
                ("hand." + t, F.wrist * m, knuckles * m, "forearm." + t, True), ("fingers." + t, knuckles * m, (knuckles + HAND @ vec(-0.010, 0, -0.064)) * m, "hand." + t, False),
                ("thumb." + t, thumb * m, (thumb + HAND @ vec(-0.010, 0.022, -0.040)) * m, "hand." + t, False)]
    return [(n, tuple(float(v) for v in a), tuple(float(v) for v in b), p, c) for n, a, b, p, c in out]


# ---------------------------------------------------------------- following the bones

def _along(p, a, b) -> np.ndarray:
    ab = b - a
    return ((p - a) @ ab) / (ab @ ab)


def limb_weights(p: np.ndarray, joints: list, names: list, soft: list) -> dict:
    """Weights down a limb whose bones are `names`, passing over at each of `joints` within `soft` metres."""
    out = {}
    left = np.ones(len(p))
    for i, name in enumerate(names):
        if i == len(names) - 1:
            out[name] = left
            break
        at, before, after = joints[i + 1], joints[i], joints[min(i + 2, len(joints) - 1)]
        way = unit(unit(at - before) + unit(after - at)) if i + 2 < len(joints) else unit(at - before)
        share = ease(0.5 + ((p - at) @ way) / (2.0 * soft[i]))
        out[name] = left * (1.0 - share)
        left = left * share
    return out


def skin_weights(p: np.ndarray, sleeve: np.ndarray | None = None) -> dict:
    """How the body, and what is worn on it, follows the bones. sleeve: 1 where a point is a sleeve's, 0 where it is the body's
    (a garment knows; else it goes by what the point lies on)."""
    out: dict = {}
    z = p[:, 2]
    trunk: dict = {}
    left = np.ones(len(p))
    for name, at, soft in (("hips", F.spine[2], 0.055), ("spine", F.chest[2], 0.060), ("chest", F.neck[2] + 0.012, 0.030), ("neck", F.head[2] + 0.004, 0.028)):
        share = ease(0.5 + (z - at) / (2.0 * soft))
        trunk[name] = left * (1.0 - share)
        left = left * share
    trunk["head"] = left
    rest = np.ones(len(p))
    for s, t in ((1.0, "R"), (-1.0, "L")):
        q = p * vec(s, 1.0, 1.0)
        # The arm: past a slanting plane through the shoulder.
        way = unit(vec(0.93, 0.0, -0.36))
        arm = ease(0.5 + ((q - F.shoulder - vec(0.004, 0, 0)) @ way) / 0.074) * ease((z - 0.55) / 0.02)
        # Under the armpit a point goes with whichever it is part of, the sleeve or the body, not with what is near.
        below = ease((F.shoulder[2] - 0.040 - z) / 0.035)
        if sleeve is None:
            on_arm = chain(q, [F.shoulder, F.elbow, F.wrist + F.hand_way * 0.10], [0.050, 0.044, 0.034], 0.02)
            part = ease(0.5 + (trunk_only(q) - 0.030 - on_arm) / 0.022)
        else:
            part = sleeve * (q[:, 0] > 0.0)
        arm = arm * (1.0 - below * (1.0 - part))
        for name, w in limb_weights(q, [F.shoulder, F.elbow, F.wrist], ["upper_arm.", "forearm.", "hand."], [0.030, 0.016]).items():
            out[name + t] = arm * w
        rest = rest - arm
        # The leg, from the hip's crease down, each on its own side of the middle.
        leg = ease((F.hip[2] + 0.030 - z) / 0.105) * ease(0.5 + q[:, 0] / 0.030)
        for name, w in limb_weights(q, [F.hip, F.knee, F.ankle], ["thigh.", "shin.", "foot."], [0.052, 0.018]).items():
            out[name + t] = leg * w * (1.0 - arm)
        out.setdefault("_legs", np.zeros(len(p)))
        out["_legs"] = out["_legs"] + leg * (1.0 - arm)
    legs = out.pop("_legs")
    over = np.maximum(legs, 1.0)
    for name in list(out):
        if name.split(".")[0] in ("thigh", "shin", "foot"):
            out[name] = out[name] / over
    rest = np.clip(rest - np.minimum(legs, 1.0), 0.0, 1.0)
    for name, w in trunk.items():
        out[name] = rest * w
    return {n: w for n, w in out.items() if w.max(initial=0.0) > 1e-4}


def filled_out(pieces: list, much: float) -> None:
    """Makes a dressed body fuller (or slighter, below 0) by a share: every point moves away from the bone it lies round, so
    that all the layers keep their order. Hands, feet and the neck's top stay."""
    at = {n: (np.array(a), np.array(b)) for n, a, b, _p, _c in bones()}
    crooks = [piece.crook for piece in pieces if getattr(piece, "crook", None) is not None]
    crook = min(crooks) if crooks else None  # how high (m) a sculpted top's sleeves come free of its trunk (folk_layers.Top)

    def moved(p: np.ndarray, hangs: bool = False, bare: bool = False) -> np.ndarray:
        by = np.zeros_like(p)
        for name, w in skin_weights(p, np.zeros(len(p)) if bare else None).items():
            kind = name.split(".")[0]
            if hangs and kind in ("thigh", "shin", "foot"):  # a coat, an apron: round both legs, not round each
                kind = "hips"
            if kind in ("hips", "spine", "chest"):
                away = (p - vec(0.0, -0.004, 0.0)) * vec(1.0, 1.0, 0.0) * ease((1.262 - p[:, 2]) / 0.050)[:, None]
                if crook is not None:  # beside the armpit there is no room: the trunk would come through the sleeve
                    away[:, 0] *= 1.0 - 0.88 * ease((np.abs(p[:, 0]) - 0.075) / 0.050) * ease((p[:, 2] - crook + 0.135) / 0.110)
            elif kind in ("upper_arm", "forearm", "thigh", "shin"):
                a, b = at[name]
                t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0.0, 1.0)
                away = p - a - t[:, None] * (b - a)
                if kind == "upper_arm" and crook is not None:  # nor has the arm towards the trunk
                    away[:, 0] *= np.where(away[:, 0] * p[:, 0] < 0.0, 0.25, 1.0)
                if kind == "forearm":
                    away = away * (1.0 - ease((t - 0.70) / 0.30))[:, None]
                if kind == "shin":
                    away = away * (1.0 - ease((t - 0.75) / 0.25))[:, None]
            else:
                continue
            by += away * w[:, None]
        return p + by * much
    for piece in pieces:
        hangs = getattr(piece, "hangs", False)
        bare = getattr(piece, "sleeveless", False)  # a skirt beside a hand is no sleeve, or it stays narrow and the one under it comes through
        if getattr(piece, "by_arm", 0.0):  # what a hand holds stays in the hand
            continue
        if getattr(piece, "carried", None) is not None:  # a bag keeps its shape: it goes along with the place it hangs at
            far = moved(np.array([piece.carried]), True, True)[0] - piece.carried
            piece.points, piece.carried = piece.points + far, piece.carried + far
            if hasattr(piece, "high"):
                piece.high = (piece.high[0] + far, *piece.high[1:])
            continue
        if getattr(piece, "tied", None) is not None:  # a strap goes with the bag its ends are fastened to: (where that hangs, each point's share)
            hung, share = piece.tied
            far = moved(np.array([hung]), True, True)[0] - hung
            piece.points = moved(piece.points, hangs, bare) * (1.0 - share[:, None]) + (piece.points + far) * share[:, None]
            piece.tied = (hung + far, share)
            continue
        piece.points = moved(piece.points, hangs, bare)
        if hasattr(piece, "high"):
            piece.high = (moved(piece.high[0], hangs, bare), *piece.high[1:])


# ---------------------------------------------------------------- the body under the clothes

def trunk_only(p: np.ndarray) -> np.ndarray:
    """The trunk as three plain eggs: what a loose top hangs round."""
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    d = ellipsoid(q, (0.0, -0.004, 1.105), (0.1120, 0.0800, 0.1650))
    return join(d, ellipsoid(q, (0.0, 0.001, 0.850), (0.1040, 0.0870, 0.3300)), 0.070)


def torso_field(p: np.ndarray) -> np.ndarray:
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    d = ellipsoid(q, (0.0, -0.004, 1.120), (0.1120, 0.0800, 0.1250))
    d = join(d, ellipsoid(q, (0.0, 0.004, 0.955), (0.0940, 0.0760, 0.1200)), 0.060)
    d = join(d, ellipsoid(q, (0.0, -0.004, 0.810), (0.1060, 0.0840, 0.0880)), 0.060)
    d = join(d, ellipsoid(q, (0.048, -0.040, 0.780), (0.054, 0.048, 0.066)), 0.040)
    d = join(d, capsule(q, (0.020, -0.012, 1.225), F.shoulder + vec(-0.004, 0, -0.002), 0.0410, 0.0400), 0.050)
    d = join(d, neck_field(p), 0.040)
    return d


def neck_field(p: np.ndarray) -> np.ndarray:
    return chain(p, [vec(0, -0.010, 1.190), vec(0, -0.008, 1.250), vec(0, -0.004, 1.330)], [0.0480, 0.0435, 0.0440], 0.02)


def arm_field(p: np.ndarray) -> np.ndarray:
    d = capsule(p, F.shoulder, F.elbow, 0.0400, 0.0300)
    d = join(d, ellipsoid(p, F.shoulder * 0.62 + F.elbow * 0.38 + vec(0.004, 0.004, 0), (0.032, 0.034, 0.062)), 0.030)
    mid = F.elbow * 0.70 + F.wrist * 0.30
    d = join(d, chain(p, [F.elbow, mid, F.wrist], [0.0295, 0.0310, 0.0205], 0.02), 0.016)
    return d


def leg_field(p: np.ndarray) -> np.ndarray:
    d = capsule(p, F.hip + vec(-0.004, -0.004, 0.0), F.knee, 0.0720, 0.0430)
    d = join(d, ellipsoid(p, F.knee + vec(0, 0.012, 0.004), (0.036, 0.034, 0.042)), 0.024)
    calf = F.knee * 0.68 + F.ankle * 0.32 + vec(0.002, -0.016, 0)
    d = join(d, chain(p, [F.knee, calf, F.ankle + vec(0, 0.002, 0.02), F.ankle], [0.0400, 0.0420, 0.0275, 0.0290], 0.03), 0.018)
    return d


def body_field(p: np.ndarray) -> np.ndarray:
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    d = join(torso_field(p), arm_field(q), 0.026)
    return join(d, leg_field(q), 0.030)


def tube_rows(field, rows: list, around: int, far: float = 0.16) -> np.ndarray:
    """Loops of points on `field`, each looked for from outside towards a middle: rows of (middle, two unit axes)."""
    a = np.linspace(0.0, 2.0 * math.pi, around, endpoint=False)
    out = []
    for middle, u, v in rows:
        way = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
        out.append(sdf.march(field, middle + way * far, -way, far))
    return np.array(out)


def lofted(name: str, rows: np.ndarray, field, region: str, bones_, detail: float = 1.0, paint: str = "") -> Piece:
    """A closed tube of loops (n, around, 3), its seam's points doubled so that it lies flat."""
    n, k = rows.shape[:2]
    wide = np.concatenate([rows, rows[:, :1]], 1)
    faces = []
    for i in range(n - 1):
        for j in range(k):
            a = i * (k + 1) + j
            faces += [(a, a + 1, a + k + 2), (a, a + k + 2, a + k + 1)]
    points = wide.reshape(-1, 3)
    piece = Piece(name, points, faces, sdf.gradient(field, points) if field else None, region, bones_, detail, paint)
    f = points[piece.faces]
    if (np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]) * piece.normals[piece.faces[:, 0]]).sum() < 0.0:
        piece.faces = piece.faces[:, ::-1].copy()
    girth = np.linalg.norm(np.diff(wide, axis=1), axis=2).sum(1).mean()
    down = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(rows.mean(1), axis=0), axis=1))])
    piece.uv = np.stack([np.tile(np.linspace(0, girth, k + 1), n), np.repeat(down, k + 1)], -1)
    if field is None:
        weld_normals(piece)
    return piece


def weld_normals(piece: Piece) -> None:
    """Points in one place get one normal."""
    _, same = np.unique(np.round(piece.points, 6), axis=0, return_inverse=True)
    same = same.ravel()
    total = np.zeros((same.max() + 1, 3))
    np.add.at(total, same, piece.normals)
    piece.normals = unit(total[same])


X, Y, Z = vec(1, 0, 0), vec(0, 1, 0), vec(0, 0, 1)


def neck_from(loop: np.ndarray) -> Piece:
    """From the head's own last loop (standing) down into the collar."""
    rows = [loop]
    top = loop[:, 2].mean()

    def held(p: np.ndarray) -> dict:  # its first loop goes with the head, or a gap opens
        up = ease((p[:, 2] - 1.236) / (top - 0.003 - 1.236))
        out = {k: w * (1.0 - up) for k, w in skin_weights(p).items()}
        out["head"] = out.get("head", 0.0) + up ** 2
        out["neck"] = out.get("neck", 0.0) + up - up ** 2
        return out
    for z, y, like in zip(np.linspace(top - 0.013, 1.185, 5), (-0.006, -0.007, -0.008, -0.008, -0.008), (0.86, 0.52, 0.20, 0.0, 0.0)):
        row = tube_rows(torso_field if z < 1.24 else neck_field, [(vec(0, y, z), Y, X)], len(loop), 0.12)[0]
        row = vec(0, y, z) + (row - vec(0, y, z)) * (0.84 if z < 1.215 else 1.0)  # well under any shirt
        rows.append(row * (1.0 - like) + (loop * vec(0.985, 0.985, 0.0) + vec(0, 0, z)) * like)  # no step where the head's neck goes over into it
    neck = lofted("neck", np.array(rows), lambda p: join(torso_field(p), neck_field(p), 0.03), "skin", held, 1.2, "skin")
    return neck


def bare_arm(top: float = 0.55, field=None, around: int = 12, down: tuple = (0.0, 0.16, 0.36, 0.60, 0.82, 0.97)) -> Piece:
    """The right arm's skin from `top` (0 the shoulder, 1 the elbow, 2 the wrist) into the hand; field: its shape; down: its rows from the
    elbow (0) to the wrist (1), below 0 over the elbow."""
    field = field or arm_field
    rows = []
    if top <= 1.0:
        for t in np.linspace(top, 1.0, max(2, int(6 * (1.0 - top)) + 1))[:-1]:
            rows.append((F.shoulder + (F.elbow - F.shoulder) * t, F.elbow - F.shoulder))
    else:
        down = (top - 1.0,) + tuple(t for t in down if t > top - 0.95)
    for t in down:
        way = F.wrist - F.elbow if t >= 0.0 else F.elbow - F.shoulder
        rows.append((F.elbow + way * t, way))
    loops = []
    for middle, way in rows:
        way = unit(way)
        u = unit(Y - way * way[1])
        loops.append((middle, u, np.cross(way, u)))
    ringed = tube_rows(field, loops, around, 0.075)
    if top < 1.0:  # thin where the sleeve hides it, so that it never comes through
        for row, (middle, _u, _v), k in zip(ringed, loops, (0.72, 0.86)):
            row[:] = middle + (row - middle) * k
    return lofted("arm.R", ringed, field, "skin", skin_weights, 1.1)


def bare_leg(top: float, low: float, region: str = "skin", field=None, name: str = "leg", paint: str = "", rows: int = 9) -> Piece:
    """The right leg's skin (or a sock on it) between two heights."""
    f = field or leg_field
    loops = []
    for z in np.linspace(top, low, rows):
        a, b = (F.hip, F.knee) if z > F.knee[2] else (F.knee, F.ankle)
        t = (z - a[2]) / (b[2] - a[2])
        loops.append((a + (b - a) * t, Y, X))
    return lofted(name + ".R", tube_rows(f, loops, 16, 0.12), f, region, skin_weights, 1.0, paint)


# ---------------------------------------------------------------- the hand

FINGERS = (  # across the palm, the knuckle's place down it, length, radius, how much its joints bend, how it fans
    (0.0265, -0.0640, 0.0545, 0.0092, (12.0, 20.0, 12.0), 5.0),
    (0.0088, -0.0680, 0.0600, 0.0094, (15.0, 23.0, 14.0), 1.0),
    (-0.0088, -0.0660, 0.0570, 0.0091, (18.0, 27.0, 16.0), -3.0),
    (-0.0250, -0.0600, 0.0460, 0.0084, (22.0, 31.0, 18.0), -8.0),
)


def finger_paths() -> list:
    out = []
    for y, z, long, r, bend, fan in FINGERS:
        at = vec(0.0015, y, z)
        way = sdf.turned("x", fan) @ vec(0, 0, -1.0)
        path, turn = [at], 0.0
        for share, b in zip((0.44, 0.32, 0.24), bend):
            turn += b
            path.append(path[-1] + sdf.turned("y", turn) @ way * long * share)
        out.append((np.array(path), [r * 1.04, r, r * 0.93, r * 0.80]))
    return out


def thumb_path() -> tuple:
    return np.array([(-0.004, 0.0170, -0.0160), (-0.0100, 0.0330, -0.0370), (-0.0150, 0.0400, -0.0560), (-0.0195, 0.0410, -0.0735)]), [0.0146, 0.0118, 0.0104, 0.0086]


def hand_field(q: np.ndarray) -> np.ndarray:
    """The right hand, in its own axes: x out of its back, y towards the thumb, z up the arm."""
    d = capsule(q, (0, 0, 0.022), (0, 0, -0.004), 0.0198, 0.0192)
    d = join(d, ellipsoid(q, (0.0, 0.0, -0.0360), (0.0142, 0.0340, 0.0400)), 0.020)
    d = join(d, ellipsoid(q, (0.0, -0.001, -0.0560), (0.0118, 0.0345, 0.0190)), 0.012)
    d = join(d, ellipsoid(q, (-0.0080, 0.0170, -0.0300), (0.0120, 0.0145, 0.0240)), 0.012)  # the thumb's mound
    d = join(d, ellipsoid(q, (-0.0080, -0.0190, -0.0340), (0.0095, 0.0120, 0.0260)), 0.012)
    for path, radii in finger_paths():
        f = chain(q, path, radii, 0.0030)
        d = join(d, f, 0.0060)
    path, radii = thumb_path()
    d = join(d, chain(q, path, radii, 0.004), 0.0110)
    return d


def hand(triangles: int = 900, shape=None, big: np.ndarray | None = None) -> Piece:
    """The right hand, relaxed, its nails painted (extra "nail"); shape: a hand of their own, `big` times this one (out of its back, across, along)."""
    shape, big = shape or hand_field, vec(1.0, 1.0, 1.0) if big is None else big
    field = lambda p: shape((p - F.wrist) @ HAND)
    points, faces, _ = sdf.solid(shape, vec(-0.060, -0.048, -0.145) * big, vec(0.028, 0.062, 0.010) * big, 0.0017)
    keep = np.all(points[faces][:, :, 2] < 0.0085, axis=1)
    points, faces = thinned(points, faces[keep], triangles)
    nail = np.zeros(len(points))
    piece = Piece("hand.R", points @ HAND.T + F.wrist, faces, None, "skin", None, 1.5, "hand")
    piece.normals = sdf.gradient(field, piece.points)
    points = points / big
    along = {}
    fingers = np.min([capsule_chain_distance(points, path[1:]) - 0.009 for path, _r in finger_paths()], 0)
    down = ease((-0.058 - points[:, 2]) / 0.016)
    tp, _ = thumb_path()
    t_near = ease((0.030 - capsule_chain_distance(points, tp[1:])) / 0.016) * ease((points[:, 1] - 0.022) / 0.012)
    lean = ease(0.5 + points[:, 2] / 0.030 * -1.0)
    along["thumb.R"] = t_near
    along["fingers.R"] = down * (1.0 - t_near)
    left = 1.0 - along["thumb.R"] - along["fingers.R"]
    along["hand.R"] = left * lean
    along["forearm.R"] = left * (1.0 - lean)
    piece.bones = along
    piece.extra["local"] = points
    return piece


def capsule_chain_distance(p, path) -> np.ndarray:
    return np.min([capsule(p, a, b, 0.0, 0.0) for a, b in zip(path, path[1:])], 0)


# ---------------------------------------------------------------- shoes

def shoe_axes() -> tuple:
    """The right shoe's place: its middle on the ground under the ankle, and its axes (columns) turned a little out."""
    return vec(F.ankle[0] + 0.004, F.ankle[1], 0.0), sdf.turned("z", -7.0)


def outline(y: np.ndarray, grow: float = 0.0) -> tuple:
    """A shoe's half widths at y along it (heel -0.062 to toe 0.142): the inner and outer edge (x)."""
    t = (y + 0.062) / 0.204
    round_ = np.sqrt(np.clip(1.0 - (2.0 * np.clip(t, 0, 1) - 1.0) ** 6, 0.0, 1.0))
    wide = 0.0325 + 0.0125 * np.sin(np.clip((t - 0.10) / 0.85, 0, 1) * math.pi) ** 1.2
    lean = 0.0050 * np.sin(np.clip(t, 0, 1) * math.pi)
    return -(wide * round_ + grow) + lean, wide * round_ + grow + lean


def shoe_field(q: np.ndarray, high: float) -> np.ndarray:
    """A trainer's upper (its own axes: y to the toe): a round toe box, the instep rising to a padded collar."""
    d = ellipsoid(q, (0.004, 0.090, 0.036), (0.0435, 0.0540, 0.0345))
    d = join(d, ellipsoid(q, (0.003, 0.040, 0.044), (0.0410, 0.0640, 0.0400)), 0.030)
    d = join(d, ellipsoid(q, (0.0, -0.016, 0.046), (0.0370, 0.0480, 0.0460)), 0.030)
    d = join(d, capsule(q, (0.0, 0.050, 0.058), (0.0, 0.006, high - 0.012), 0.0300, 0.0330), 0.028)
    d = join(d, capsule(q, (0.0, -0.012, 0.050), (0.0, -0.006, high), 0.0370, 0.0365), 0.026)
    d = np.maximum(d, q[:, 2] - high)
    d = np.maximum(d, 0.012 - q[:, 2])
    return d


def shoes(high: float = 0.100, triangles: int = 860, style: str = "trainer", edge: int = 40, cords: int = 5, instep: bool = False) -> list:
    """The right shoe: upper, sole with a lifted toe, toe cap, laces with their bow, a heel tab, the collar's roll. style:
    trainer; strap (two straps for laces); slip (nothing to tie); boot (higher, laced, its cap of the same leather). edge, cords: how many points round the sole and round a lace.
    instep: closed before the roll too. A low shoe is cut off flat a finger's length before it, and with every step one looks in there."""
    at, turn = shoe_axes()
    place = lambda q: q @ turn.T + at
    out = []

    def add(piece: Piece, bone=None) -> Piece:
        piece.points = place(piece.points)
        piece.normals = piece.normals @ turn.T
        piece.bones = {"foot.R": np.ones(len(piece.points))} if bone is None else bone(piece.points)
        out.append(piece)
        return piece

    field = lambda q: shoe_field(q, high)
    points, faces, _ = sdf.solid(field, (-0.055, -0.075, 0.008), (0.060, 0.155, high + 0.006), 0.0026)
    n = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    n = unit(n)
    lid = points[faces][:, :, 2].min(1) > high - 0.0012
    if instep:
        lid &= np.hypot(points[faces][:, :, 0] / 0.0345, (points[faces][:, :, 1] + 0.006) / 0.0365).min(1) < 0.97
    keep = ~(lid | (points[faces][:, :, 2].max(1) < 0.0165))
    points, faces = thinned(points, faces[keep], triangles)
    upper = Piece("shoe.R", points, faces, None, "shoes", None, 1.1, "shoe")
    soft = lambda q: shoe_field(q, 1.0) if False else field(q)
    upper.normals = sdf.gradient(field, points, 0.0015)
    upper.extra["shoe"] = points.copy()
    ankle = lambda p: {"foot.R": 1.0 - 0.55 * ease((p[:, 2] - 0.070) / 0.05), "shin.R": 0.55 * ease((p[:, 2] - 0.070) / 0.05)}
    add(upper, ankle)
    # The sole: rows round its edge, thicker at the heel, the toe lifted a little.
    # Its edge, as many points where it turns as where it runs straight.
    ys = -0.0620 + 0.2040 * (0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, 160)))
    inner, outer = outline(ys, 0.0052)
    end = 0.5 * (inner[[0, -1]] + outer[[0, -1]])
    inner[[0, -1]] = outer[[0, -1]] = end
    ys = 0.040 + (ys - 0.040) * 1.052
    whole = np.concatenate([np.stack([outer, ys], -1), np.stack([inner, ys], -1)[1:-1][::-1]])
    step = np.linalg.norm(np.diff(np.concatenate([whole, whole[:1]]), axis=0), axis=1)
    far = np.concatenate([[0.0], np.cumsum(step)])
    spots = np.linspace(0.0, far[-1], edge, endpoint=False)
    ring = np.stack([np.interp(spots, far, np.append(whole[:, i], whole[0, i])) for i in range(2)], -1)
    for _ in range(2):
        ring = 0.5 * ring + 0.25 * (np.roll(ring, 1, 0) + np.roll(ring, -1, 0))
    lift = 0.0100 * ease((ring[:, 1] - 0.085) / 0.065) + 0.0030 * ease((-0.045 - ring[:, 1]) / 0.02)
    tall = 0.0255 - 0.0040 * ease((ring[:, 1] - 0.0) / 0.10)
    rows = []
    middle = np.array([0.003, 0.040])
    for h, shrink in ((0.0, 0.93), (0.10, 0.985), (0.45, 1.0), (0.82, 0.985), (1.0, 0.955), (1.0, 0.76 if instep else 0.86)):
        xy = middle + (ring - middle) * shrink
        rows.append(np.concatenate([xy, (lift * (1.0 - 0.35 * h) + tall * h)[:, None]], 1))
    sole = lofted("sole.R", np.array(rows), None, "trim", None, 1.0, "sole")
    under = Piece("under.R", np.concatenate([rows[0], [[0.003, 0.040, 0.0]]]), [(k, (k + 1) % len(ring), len(ring)) for k in range(len(ring))], None, "trim", None, 0.4, "sole")
    if under.normals[:, 2].mean() > 0.0:
        under.faces, under.normals = under.faces[:, ::-1].copy(), -under.normals
    under.uv = under.points[:, :2].copy()
    add(sole)
    add(under)
    # The toe cap: a shell over the toes.
    grid = []
    for t in np.linspace(0.0, 1.0, 7):
        a = np.linspace(-1.25, 1.25, 17)
        way = np.stack([np.sin(a), np.cos(a) * (1.0 - 0.4 * t) , np.full(17, 0.02 + 1.10 * t)], -1)
        way = unit(way)
        p = sdf.march(field, vec(0.004, 0.092, 0.022) + way * 0.10, -way, 0.099)
        grid.append(p + sdf.gradient(field, p) * (0.0034 if t < 0.95 else 0.0006))
    from folk_head import ribbon
    cap = ribbon("cap.R", np.array(grid), "shoes" if style == "boot" else "trim", 1.0, "cap", vec(0, 0.7, 0.7))
    cap.normals = unit(sdf.gradient(field, cap.points, 0.004))  # one smooth toe, no facets
    cap.extra["edge"] = 1.0 - np.repeat(np.linspace(0.0, 1.0, 7), 17)
    cap.extra["along"] = np.tile(np.linspace(0.0, 1.0, 17), 7)
    if style != "slip":
        add(cap)
    # The laces: flat bands over the instep, and a bow.
    for i, y in enumerate((0.064, 0.036) if style == "strap" else ()):
        xs = np.linspace(-1.0, 1.0, 11)
        turn_ = xs * 1.30
        rows = []
        for half, lift in ((-1.0, 0.0002), (-0.82, 0.0042), (0.82, 0.0042), (1.0, 0.0002)):
            middle_ = np.stack([np.full(11, 0.003), np.full(11, y + half * 0.0088), np.full(11, 0.036)], -1) - vec(0, 0.004, 0) * np.abs(xs)[:, None]
            way = np.stack([np.sin(turn_), 0 * xs, np.cos(turn_)], -1)
            p = sdf.march(field, middle_ + way * 0.11, -way, 0.109)
            rows.append(p + sdf.gradient(field, p) * lift)
        add(ribbon("shoe_strap.R", np.array(rows), "trim", 0.9, "lace", vec(0, 0.2, 1.0)))
    for i, y in enumerate((0.074, 0.060, 0.046, 0.032) if style in ("trainer", "boot") else ()):
        xs = np.linspace(-1.0, 1.0, 7)
        start = np.stack([0.003 + xs * (0.0185 + 0.001 * i), np.full(7, y) - 0.004 * np.abs(xs), np.full(7, 0.20)], -1)
        p = sdf.march(field, start, np.tile(vec(0, 0, -1.0), (7, 1)), 0.198)
        nn = sdf.gradient(field, p)
        way = unit(np.cross(nn, X))
        rows = np.stack([p + way * 0.0040 + nn * 0.0004, p + way * 0.0026 + nn * 0.0036, p - way * 0.0026 + nn * 0.0036, p - way * 0.0040 + nn * 0.0004], 1)
        add(ribbon("lace%d.R" % i, rows, "trim", 0.8, "lace", vec(0, 0.3, 1.0)))
    p0 = sdf.march(field, vec(0.003, 0.030, 0.20)[None], vec(0, 0, -1.0)[None], 0.198)[0] + vec(0, 0.004, 0.0052)
    for s in (-1.0, 1.0) if style in ("trainer", "boot") else ():
        loop = np.array([p0, p0 + vec(s * 0.013, 0.006, 0.0075), p0 + vec(s * 0.0255, 0.006, 0.0010), p0 + vec(s * 0.018, 0.002, -0.0025), p0 + vec(s * 0.004, 0.0, 0.0)])
        add(stick("bow.R", loop, [0.0024, 0.0030, 0.0032, 0.0028, 0.0022], cords, "trim", "lace"))
        add(stick("tie.R", np.array([p0, p0 + vec(s * 0.010, 0.013, 0.000), p0 + vec(s * 0.017, 0.024, -0.0085)]), [0.0022, 0.0020, 0.0018], cords, "trim", "lace"))
    # A stripe on each side.
    for s in (-1.0, 1.0) if style == "trainer" else ():
        z = np.linspace(0.0245, 0.0700, 6)
        rows = []
        for half in (-1.0, -0.6, 0.6, 1.0):
            y = 0.024 - 0.55 * (z - 0.045) + half * 0.0068
            start = np.stack([np.full(6, 0.003 + s * 0.09), y, z], -1)
            p = sdf.march(field, start, np.tile(vec(-s, 0, 0), (6, 1)), 0.085)
            rows.append(p + sdf.gradient(field, p) * (0.0012 if abs(half) < 0.9 else 0.0001))
        add(ribbon("stripe.R", np.array(rows), "trim", 0.8, "lace", vec(s, 0, 0)))
    # The collar's roll and the heel's tab.
    a = np.linspace(0, 2 * math.pi, 15)[:-1]
    ringp = np.stack([np.sin(a) * 0.0345, -0.006 + np.cos(a) * 0.0365 + 0.006 * (np.cos(a) > 0), high - 0.001 + 0.0090 * np.cos(a) ** 2 * (np.cos(a) > 0) + 0.007 * np.cos(a) ** 2 * (np.cos(a) < 0)], -1)
    add(stick("roll.R", ringp, [0.0062] * 14, 7, "shoes", "shoe_lining", closed=True), ankle)
    return out


def stick(name: str, path: np.ndarray, radii: list, around: int, region: str, paint: str, closed: bool = False, flat: float = 1.0, detail: float = 0.8) -> Piece:
    """A soft cord through `path`."""
    path = np.asarray(path, dtype=float)
    n = len(path)
    if not closed:  # smoother: a curve through the points
        from scipy.interpolate import CubicSpline
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        t = np.linspace(0, s[-1], max(n, 2 * n - 1))
        radii = np.interp(t, s, radii)
        path = CubicSpline(s, path)(t) if n > 2 else np.stack([np.interp(t, s, path[:, i]) for i in range(3)], -1)
        n = len(path)
    rows = []
    side = None
    for i in range(n):
        d = path[(i + 1) % n] - path[i - 1] if closed else path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        d = unit(d)
        if side is None:
            side = unit(np.cross(d, vec(0.13, 0.2, 1.0)))
        side = unit(side - d * (side @ d))
        up = np.cross(d, side)
        a = np.linspace(0, 2 * math.pi, around, endpoint=False)
        r = radii[i]
        rows.append(path[i] + (np.cos(a)[:, None] * side + np.sin(a)[:, None] * up * flat) * r)
    if closed:
        rows.append(rows[0])
    else:
        rows = [np.tile(path[0], (around, 1)) * 0.92 + rows[0] * 0.08] + rows + [np.tile(path[-1], (around, 1)) * 0.92 + rows[-1] * 0.08]
    rows = np.array(rows)
    piece = lofted(name, rows, None, region, None, detail, paint)
    middle = np.repeat(rows.mean(1), around + 1, axis=0)
    if ((piece.points - middle) * piece.normals).sum() < 0.0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    return piece
