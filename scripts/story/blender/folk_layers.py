"""Thick clothes for the townsfolk (build_folk.py): hoodies, jackets, coats, shirts, shorts and trousers sculpted as solid
shells, so that every hem, cuff and open front has a real edge, with their folds pressed in where an elbow, an armpit, a waist or
a knee gathers the cloth; and what is sewn on them so that it stands off: pouches, cargo pockets with flaps, belts with buckles,
rolled cuffs, hoods, collars, braces, aprons. Everything stands as folk_body.Frame does. The outline comes first: a garment is given
by how wide it is at each height, so that who wears it can be told by that alone.
"""

import math

import numpy as np

import folk_clothes as wear
import folk_sdf as sdf
from folk_body import F, X, Y, Z, lofted, skin_weights, stick
from folk_clothes import NECK_MIDDLE, band, both
from folk_mesh import Piece, mended, smooth_normals, thinned
from folk_sdf import capsule, chain, cut, ease, ellipsoid, join, unit, vec

UPPER = float(np.linalg.norm(F.elbow - F.shoulder))
"""How far down the arm the elbow is (m); the wrist is at ARM."""
ARM = UPPER + float(np.linalg.norm(F.wrist - F.elbow))


def through(spots: list, at: np.ndarray) -> np.ndarray:
    """A soft line through (place, value) pairs, level past its ends."""
    from scipy.interpolate import PchipInterpolator
    x, y = np.array(spots, dtype=float).T
    order = np.argsort(x)
    return PchipInterpolator(x[order], y[order])(np.clip(at, x.min(), x.max()))


SPARE = 0.92
"""Of the triangles an outfit asks for, how many its cloth gets: the whole cast has an average to keep."""


def arm_at(q: np.ndarray) -> tuple:
    """Where points lie by the right arm: how far down it from the shoulder (m), how far off its middle, which way round it (radians, 0 in
    front, where the elbow folds)."""
    up, low = unit((F.elbow - F.shoulder)[None])[0], F.hand_way
    a, b = (q - F.shoulder) @ up, (q - F.elbow) @ low
    over = (a - UPPER) + b
    past = over > 0.0
    # Off its middle the two halves disagree at the elbow by up to 4 cm (they overlap inside the bend and gape outside): they meet half way, or
    # every fold breaks there and the cloth tears.
    off = 0.5 * ((a - UPPER) - b) * (1.0 - ease(np.abs(over) / 0.080))
    s = np.where(past, UPPER + b + off, a - off)
    middle = np.where(past[:, None], F.elbow + b[:, None] * low, F.shoulder + np.maximum(a, 0.0)[:, None] * up)
    off = q - middle
    front = unit((Y - up * (Y @ up))[None])[0]
    side = np.cross(up, front)
    return s, sdf.length(off), np.arctan2(off @ side, off @ front)


def column(p: np.ndarray, rows: list) -> np.ndarray:
    """The distance to an oval column; rows: (height, half its width, half its depth, how far forward its middle is)."""
    rows = np.array(rows, dtype=float)
    a, b, y = (through(list(zip(rows[:, 0], rows[:, k])), p[:, 2]) for k in (1, 2, 3))
    dy = p[:, 1] - y
    k = np.sqrt((p[:, 0] / a) ** 2 + (dy / b) ** 2 + 1e-12)
    g = np.sqrt((p[:, 0] / a ** 2) ** 2 + (dy / b ** 2) ** 2 + 1e-12)
    return k * (k - 1.0) / g


def column_front(rows: list, z: float, x: float = 0.0) -> float:
    """How far forward a column() stands at height z, x to the side."""
    a, b, y = (float(through([(r[0], r[k]) for r in rows], np.array([z]))[0]) for k in (1, 2, 3))
    return y + b * math.sqrt(max(0.0, 1.0 - (x / a) ** 2))


# ---------------------------------------------------------------- folds

def gathers(p: np.ndarray, sleeve: tuple | None, hem: float | None, much: float = 1.0, drape: tuple = (), end: float = 0.0, side: float = 0.0) -> tuple:
    """How far folds lift the cloth (m), (on the trunk, on the sleeve): rolls round the inside of the elbow and over the cuff (sleeve: arm_at's
    three), rays from the armpit, bunching over a drawn-in hem (its height), and long soft folds that fall from the waist: drape = (how many, how
    deep at the hem, from which height, to which). Third and fourth: by how much the steepness of these folds stretches a distance measured from
    trunk and sleeve; divided by it, the cloth stays as thick on a fold's flank as on its back, and never tears."""
    q = both(p)
    turn = np.arctan2(p[:, 0], p[:, 1])
    trunk = np.zeros(len(p))
    steep, bent = np.zeros(len(p)), np.zeros(len(p))
    for y in (0.055, -0.060):  # from the armpit across the chest and the back
        d = q - vec(0.125, y, 1.085)
        r, a = np.sqrt((d * d).sum(1)), np.arctan2(d[:, 2] + 0.02, -d[:, 0])
        trunk += 0.0036 * np.exp(-((r / 0.075) ** 2)) * ease((np.hypot(d[:, 0], d[:, 2] + 0.02) - 0.004) / 0.036) * np.cos(a * 4.2 + 0.6) * ease((math.pi - np.abs(a)) / 0.7)  # none into the arm
    # Big soft slanting pulls over chest and belly: the light breaks on them instead of along one straight line.
    slant = p[:, 0] * 17.0 * np.where(p[:, 1] > 0.0, 1.0, -1.0) + (p[:, 2] - 1.0) * 21.0
    trunk += 0.0022 * np.cos(slant + 1.6 * np.sin(p[:, 2] * 13.0 + side)) * ease((1.15 - p[:, 2]) / 0.08) * np.abs(np.cos(turn)) ** 0.7
    if hem is not None:
        up = p[:, 2] - hem
        much_, at = 0.0058 * np.exp(-(((up - 0.040) / 0.042) ** 2)), 2 * math.pi * up / 0.044 + 0.9 * np.sin(turn * 2.0 + side) + 0.8 * np.sin(turn * 5.0 + 1.0 + side)
        trunk += much_ * np.cos(at)
        steep += much_ * np.abs(np.sin(at)) * 2 * math.pi / 0.044
    if drape:
        count, deep, top, low = drape
        down = np.clip((top - p[:, 2]) / (top - low), 0.0, 1.15)
        lean = 0.75 * np.sin((top - p[:, 2]) * 7.0 + 1.7 * np.sin(turn + side)) + 0.7 * np.sin(turn * 2.0 + 0.8 + side)  # none falls straight, no two alike
        one, two = turn * count + lean + 0.4, turn * (count + 2.0) - 1.4 * lean + 1.9
        trunk += deep * down ** 1.2 * (0.80 * np.cos(one) + 0.32 * np.cos(two))
        steep += deep * down ** 1.2 * np.abs(0.80 * count * np.sin(one) + 0.32 * (count + 2.0) * np.sin(two)) / np.maximum(np.hypot(p[:, 0], p[:, 1]), 0.08)
    arm = np.zeros(len(p))
    if sleeve is not None:
        s, _r, w = sleeve
        inner = 0.5 + 0.5 * np.cos(w)
        for tall, far, at in ((0.0050 * np.exp(-(((s - UPPER) / 0.046) ** 2)) * (0.22 + 0.78 * inner), 0.037, 2 * math.pi * (s - UPPER + 0.010 * np.sin(w)) / 0.037 + side),
                              (0.0030 * np.exp(-(((s - 0.070) / 0.050) ** 2)), 0.050, 2 * math.pi * s / 0.050 + 2.0 * w),
                              (0.0055 * np.exp(-(((end - s) / 0.052) ** 2)) * (end > 0.0), 0.034, 2 * math.pi * (end - s) / 0.034 + 0.8 * np.sin(w * 2.0 + side) + 0.6)):
            arm += tall * np.cos(at)
            bent += tall * np.abs(np.sin(at)) * 2 * math.pi / far
    return trunk * much, arm * much, np.sqrt(1.0 + (steep * much) ** 2), np.sqrt(1.0 + (bent * much) ** 2)


# ---------------------------------------------------------------- the shell

def swept(faces: np.ndarray, count: int, least: float = 0.006) -> np.ndarray:
    """Without the crumbs that cutting leaves: loose scraps smaller than this share of the whole."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    a, b = np.concatenate([faces[:, 0], faces[:, 1]]), np.concatenate([faces[:, 1], faces[:, 2]])
    _, part = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(count, count)), directed=False)
    own = part[faces[:, 0]]
    return faces[np.bincount(own, minlength=part.max() + 1)[own] >= least * len(faces)]


def shell(name: str, outer, calm, cuts: list, low, high, thick: float, region: str, triangles: int, paint: str, cell: float = 0.0045, lining: float = 0.045, part=None, even: float = 0.55, weights=None,
          detail: float = 1.0, solid: bool = False, hidden=None, lined=None, inner=None) -> Piece:
    """A garment as a Piece: the solid `outer` hollowed out to `thick`, without what `cuts` take away (each below 0 there), every edge
    rounded. calm: outer without its folds, for a clean light. lining: how far in from an edge its inside is kept; lined(p): where all of it is.
    inner: what its inside follows, where that is not outer: under deep folds a smooth one, or the two walls meet when they are thinned.
    part(p): how much of each point is a sleeve's. solid: not hollowed (its inside is never seen). hidden(p): which places other clothes cover, so
    that they are left out."""
    def field(p: np.ndarray) -> np.ndarray:
        d = outer(p)
        if not solid:
            d = cut(d, (np.maximum(d, inner(p)) if inner else d) + thick, 0.35 * thick)
        for c in cuts:
            d = cut(d, c(p), 0.85 * thick)
        return d
    points, faces, normals = sdf.solid(field, low, high, cell)
    open_ = lambda p: np.min([np.abs(c(p)) for c in cuts], 0) if cuts else np.full(len(p), 9.0)
    middle = points[faces].mean(1)
    deep = outer(middle)
    if solid:  # the flat lids where it was cut are never seen
        keep = np.min([c(middle) for c in cuts], 0) > 0.0025 if cuts else np.ones(len(middle), bool)
    else:
        keep = (deep > -0.62 * thick) | (open_(middle) < lining)
        if lined is not None:
            keep |= lined(middle)
    if hidden is not None:
        keep &= ~hidden(middle)
    faces = mended(points, swept(faces[keep], len(points)), 40, 0.045)
    used = np.unique(faces)
    new = np.full(len(points), -1)
    new[used] = np.arange(len(used))
    points, faces, normals = points[used], new[faces], normals[used]
    lp, lf = thinned(points, faces, int(triangles * SPARE))
    real = upright(sdf.gradient(field, lp, 0.0022), lp, lf)
    soft = sdf.gradient(calm, lp, 0.0040)
    rim = open_(lp)
    back = lining_of(lp, lf, outer, thick) * (not solid)
    soft = np.where((back > 0.5)[:, None], -soft, soft)
    # The lining lies deeper than the cloth is thick: its few large triangles would else come through the outside.
    lp = lp + soft * (0.0065 * back * ease((rim - 0.45 * thick) / 0.010))[:, None]
    edge = np.exp(-((rim / (1.1 * thick)) ** 2))[:, None] * (not solid)
    way = unit(real * (1.0 - even * (1.0 - edge)) + soft * even * (1.0 - edge))
    piece = Piece(name, lp, tidied(lp, lf, way), way, region, None, detail, paint)
    piece.high = (points, faces, normals, normals)
    piece.extra["rim"] = rim
    piece.extra["back"] = back
    piece.bones = weights(lp) if weights else skin_weights(lp, part(lp) if part else None)
    return piece


def upright(normals: np.ndarray, points: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """The normals, but for those that look away from their own faces: these take the faces'. Where the thinning left a point deeper in the cloth
    than half its thickness, the measured normal looks inwards; mixed with a soft one it looks anywhere, and light and paint show a dark dent."""
    flat = smooth_normals(points, faces)
    return np.where(((normals * flat).sum(1) < 0.30)[:, None], flat, normals)


def tidied(points: np.ndarray, faces: np.ndarray, normals: np.ndarray, flat: float = 0.12) -> np.ndarray:
    """The faces without the straws that thinning leaves on broad cloth: a triangle as long as a hand and a few mm high, its middle corner nearly
    on the long side. When the body grows it tips over, and around it light and paint show a dark dent. Its long side goes over to the other
    diagonal, where that makes the pair better; so do faces that already look away from their corners' normals."""
    faces = faces.copy()

    def judged(tri: np.ndarray) -> np.ndarray:
        """How good each is: its height over its longest side by that side's length, below 0 when it is folded over."""
        q = points[tri]
        side = np.linalg.norm(q - np.roll(q, -1, axis=1), axis=2).max(1)
        cross = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        size = np.linalg.norm(cross, axis=1)
        looks = (cross * unit(normals[tri].mean(1))).sum(1) / np.maximum(size, 1e-12)
        return np.where(looks < 0.0, looks - 0.01, size / np.maximum(side, 1e-9) ** 2)
    for _ in range(12):
        good = judged(faces)
        poor = np.nonzero(good < flat)[0]
        owner = {(int(t[k]), int(t[(k + 1) % 3])): i for i, t in enumerate(faces) for k in range(3)}
        done, new = set(), set()
        for i in poor[np.argsort(good[poor], kind="stable")]:
            t = faces[i]
            k = int(np.argmax([np.linalg.norm(points[t[m]] - points[t[(m + 1) % 3]]) for m in range(3)]))
            a, b, c = int(t[k]), int(t[(k + 1) % 3]), int(t[(k + 2) % 3])
            j = owner.get((b, a))
            if j is None or i in done or j in done:
                continue
            d = int([v for v in faces[j] if v != a and v != b][0])
            if d == c or (c, d) in owner or (d, c) in owner or frozenset((c, d)) in new:
                continue
            pair = np.array([[a, d, c], [d, b, c]])
            if judged(pair).min() > min(good[i], good[j]) + 0.004:
                faces[i], faces[j] = pair
                done |= {i, j}
                new.add(frozenset((c, d)))
        if not done:
            break
    return faces


def lining_of(points: np.ndarray, faces: np.ndarray, outer, thick: float) -> np.ndarray:
    """Which points of a thinned garment are its lining (1), and which its cloth (0): what their faces look to says it. How deep they lie says it
    only at the rounded edges: in a fold the thinning leaves points of the cloth itself half its thickness deep."""
    side = (smooth_normals(points, faces) * sdf.gradient(outer, points, 0.0022)).sum(1)
    return np.where(side > 0.25, 0.0, np.where(side < -0.25, 1.0, ease((-outer(points) / thick - 0.45) / 0.25)))


def softened(piece: Piece, weights, rounds: int = 60) -> dict:
    """What the piece follows (weights(p): bone: share), spread along its cloth over about 5 cm: through the fine mesh it was thinned from, so
    that it goes round the crook under an arm and never across from the sleeve to the trunk beside it."""
    from scipy.sparse import csr_matrix
    from scipy.spatial import cKDTree
    points, faces, normals = piece.high[0], piece.high[1], piece.high[2]
    n = len(points)
    a, b = faces[:, [0, 1, 2]].ravel(), faces[:, [1, 2, 0]].ravel()
    near = csr_matrix((np.ones(2 * len(a)), (np.concatenate([a, b]), np.concatenate([b, a]))), shape=(n, n))
    count = np.maximum(np.asarray(near.sum(1)).ravel(), 1.0)
    names = weights(points)
    w = np.stack(list(names.values()), 1)
    for _ in range(rounds):
        w = 0.4 * w + 0.6 * (near @ w) / count[:, None]
    _, at = cKDTree(np.concatenate([points, normals * 0.006], 1)).query(np.concatenate([piece.points, piece.normals * 0.006], 1))
    return {k: w[at, i] for i, k in enumerate(names)}


def carved(name: str, field, low, high, cell: float, triangles: int, region: str, paint: str, bones=skin_weights, detail: float = 1.0) -> Piece:
    """A solid thing (a hood, a pocket, a buckle) as a Piece."""
    points, faces, normals = sdf.solid(field, low, high, cell)
    lp, lf = thinned(points, faces, int(triangles * SPARE))
    way = upright(sdf.gradient(field, lp, cell * 0.6), lp, lf)
    piece = Piece(name, lp, tidied(lp, lf, way), way, region, None, detail, paint)
    piece.high = (points, faces, normals, normals)
    piece.bones = bones(lp) if callable(bones) else {bones: np.ones(len(lp))}
    return piece


def straight_hem(piece: Piece, hem: float, within: float = 0.012) -> Piece:
    """A garment whose hem lies all round at one height: corners that the thinning left a little higher would be nicks in it."""
    low = piece.points[:, 2] < hem + within
    piece.points[low, 2] = np.minimum(piece.points[low, 2], hem + 0.0008)
    return piece


def turned_hem(top: "Top", tall: float = 0.036, thick: float = 0.0052, region: str = "top", around: int = 44, paint: str = "rolled") -> Piece:
    """A sewn hem laid out in even rows over the cut edge of a garment that ends level (straight_hem): the thinned edge alone shows as dark teeth
    where its triangles run round to the inside."""
    loop = top.girdle(top.hem + 0.5 * tall - 0.005, tall, 0.0005, count=around)
    return trunk_only(band("hem", loop, -Z, tall, thick, region, around, paint))


def held(p: np.ndarray, chest: float = 0.75) -> dict:
    """What lies round the neck: it goes with the chest."""
    out = {k: v * (1.0 - chest) for k, v in skin_weights(p, np.zeros(len(p))).items()}
    out["chest"] = out.get("chest", 0.0) + chest
    return out


# ---------------------------------------------------------------- tops, jackets and coats

class Top:
    """One top's pattern. rows: the trunk below the chest, as column() takes it, from the chest down; chest: how much room (m) it has
    there; sleeve: how thick it is down the arm, (m from the shoulder, radius) pairs; reach: where it ends (m down the arm); neck: its hole's radius; front: half the
    open front's width at each height, or () when it is shut; slope: how far (m) the shoulders fall off; calf: how far the back of a long coat
    swings out with the calves (wear.skirt_weights)."""

    def __init__(self, rows: list, sleeve: list, reach: float, hem: float, chest: float = 0.030, neck: float = 0.066, front: tuple = (), thick: float = 0.0085, folds: float = 1.0, drape: tuple = (),
                 gather: bool = False, cuffed: bool = False, slope: float = 0.0, tail: float = 0.0, side: float = 0.0, edge: float = 0.0, melt: float = 0.034, shoulder: float = 0.0, quilt: tuple = (), hole: tuple = (), calf: float = 0.0) -> None:
        self.calf = calf
        self.hole = hole  # a vest's: (half how wide it is, how low and how high it goes): no sleeve, but an oval hole the arm comes out of
        self.quilt = quilt  # fat rolls of down, one over the other: (how tall each is, how deep the sewn valleys between them)
        self.rows, self.sleeve, self.reach, self.hem = rows, sleeve, reach, hem
        self.chest, self.neck, self.front, self.thick = chest, neck, front, thick
        self.folds, self.drape, self.gather, self.cuffed = folds, drape, gather, cuffed
        self.slope, self.tail, self.side, self.edge, self.melt, self.shoulder = slope, tail, side, edge, melt, shoulder
        self.crook = self.leaves()

    def leaves(self) -> float:
        """How far down the arm (m) a sleeve comes free of the trunk: under a child's narrow shirt at once, under a wide one lower down. Parted
        while it still lies in the trunk, a groove gapes in front and behind as soon as the arm moves."""
        s = np.linspace(0.060, 0.160, 21)
        way = unit((F.elbow - F.shoulder)[None])[0]
        inner = F.shoulder + s[:, None] * way + through(self.sleeve, s)[:, None] * unit(np.cross(way, Y)[None])[0] * (1.0 if np.cross(way, Y)[0] < 0.0 else -1.0)
        free = self.trunk(inner) > -0.012
        return min(float(s[free.argmax()]) if free.any() else float(s[-1]), max(0.060, self.reach - 0.045))

    def trunk(self, p: np.ndarray) -> np.ndarray:
        q = both(p)
        c = self.chest
        d = ellipsoid(q, (0.0, -0.002, 1.095), (0.112 + c, 0.080 + c, 0.160))
        d = join(d, np.maximum(column(p, self.rows), p[:, 2] - 1.110), 0.060)
        r = 0.041 + c * 0.42 + self.shoulder
        # From the neck's foot it falls off to the shoulder and rounds over into the arm: level, it is a coat hanger.
        return join(d, capsule(q, (0.030, -0.010, 1.202), F.shoulder - vec(0.006, 0.0, 0.013 + self.slope), r + 0.003, r * 0.88), 0.050)

    def arm(self, p: np.ndarray) -> tuple:
        s, r, w = arm_at(both(p))
        steep = (through(self.sleeve, s + 0.004) - through(self.sleeve, s - 0.004)) / 0.008  # a puffed sleeve draws in so fast that its wall would be half as thick there
        return s, r, w, (r - through(self.sleeve, s) * (1.0 - 0.17 * ease((0.062 - s) / 0.075))) / np.sqrt(1.0 + steep ** 2)

    def halves(self, p: np.ndarray, folds: float = 1.0) -> tuple:
        """The distances to the cloth round the trunk and to the sleeve, and how far the two are apart at each place (0 to 1)."""
        s, r, w, d = self.arm(p)
        a = self.trunk(p)
        if folds * self.folds > 0.0:
            on_trunk, on_arm, steep, bent = gathers(p, (s, r, w), self.hem if self.gather else None, folds * self.folds, self.drape, self.reach if self.cuffed else 0.0, self.side)
            a, d = (a - on_trunk) / steep, (d - on_arm) / bent
        if self.quilt and folds > 0.0:
            tall, deep = self.quilt
            turn = np.arctan2(p[:, 0], p[:, 1])
            roll = np.abs(np.sin(math.pi * (p[:, 2] - self.hem + 0.004 * np.sin(turn * 5.0)) / tall)) ** 0.55
            down = np.abs(np.sin(math.pi * s / (tall * 0.92))) ** 0.55
            flat = ease((sdf.length((p - NECK_MIDDLE) * vec(1.0, 1.0, 0.9)) - self.neck - 0.004) / 0.030)  # no valley under the collar
            a, d = a + folds * deep * (1.0 - roll) * flat, d + folds * deep * (1.0 - down)
        if self.edge > 0.0:  # a hem and a border sewn double: a step up, a finger wide
            a = a - self.edge * (1.0 - ease((np.minimum(self.under(p), self.gap(p)) - 0.022) / 0.004))
            d = d - self.edge * (1.0 - ease((self.reach - s - 0.022) / 0.004))
        if self.hole:
            return a, np.full(len(p), 9.0), np.zeros(len(p))
        # Below the armpit sleeve and trunk are two, or the cloth between them would tear when the arm lifts.
        apart = ease((s - self.crook) / 0.030) * (np.abs(p[:, 0]) > 0.09)
        return a, d * (1.0 - apart) + cut(d, a - 0.0085, 0.010) * apart, apart

    def outer(self, p: np.ndarray, folds: float = 1.0) -> np.ndarray:
        a, d, apart = self.halves(p, folds)
        return join(a, d, self.melt * (1.0 - apart) + 0.0035 * apart)

    def under(self, p: np.ndarray) -> np.ndarray:
        """How far over the hem; tail: how much longer (m) it hangs in front and behind than at the sides."""
        turn = np.arctan2(p[:, 0], p[:, 1])
        beside = max(0.30, max(r[1] for r in self.rows) + 0.055)  # further out there is only a sleeve
        return np.where(np.abs(p[:, 0]) > beside, 1.0, p[:, 2] - self.hem - self.tail * (0.5 - 0.5 * np.cos(2.0 * turn)))

    def gap(self, p: np.ndarray) -> np.ndarray:
        if not self.front:
            return np.full(len(p), 9.0)
        return np.where(p[:, 1] > 0.0, np.abs(p[:, 0]) - through(self.front, p[:, 2]), 9.0)

    def cuts(self) -> list:
        def neck(p: np.ndarray) -> np.ndarray:
            off = (p - NECK_MIDDLE) * vec(1.0, 1.0, 0.9)
            off[:, 2] += 0.006 * ease(p[:, 1] / 0.05)
            return sdf.length(off) - self.neck

        def past(p: np.ndarray) -> np.ndarray:
            s, _r, _w = arm_at(both(p))
            if self.hole:
                half, low, high = self.hole
                oval = np.hypot((p[:, 1] - F.shoulder[1]) / half, (2.0 * p[:, 2] - low - high) / (high - low)) - 1.0
                return np.where(np.abs(p[:, 0]) > 0.100, oval * half, 9.0)
            own = 0.012
            if self.drape:  # its long folds stand off the trunk, and they are its own side too
                _count, deep, top, low = self.drape
                own = own + 1.15 * deep * np.clip((top - p[:, 2]) / (top - low), 0.0, 1.15) ** 1.2
            return np.where(np.abs(p[:, 0]) > 0.135, np.maximum(self.reach - s, own - self.trunk(p)), 9.0)  # never the trunk's own side
        low = lambda p: np.where((np.abs(p[:, 0]) > 0.17) & (arm_at(both(p))[0] > 0.10) & (self.trunk(p) > 0.03), 9.0, self.under(p))
        return [neck, past, low] + ([self.gap] if self.front else [])

    def part(self, p: np.ndarray) -> np.ndarray:
        """How much of each place is the sleeve's. Where a sleeve lies half in the trunk, the trunk's cloth under it stays the trunk's: dragged
        along by the arm it tears open behind."""
        a, d, _apart = self.halves(p)
        part = ease(0.5 + (a - d) / 0.020)
        return part

    def bones(self, p: np.ndarray) -> dict:
        """What it follows; a long one hangs from the hips between both legs."""
        part = self.part(p)
        return coat_weights(p, part, self.calf) if self.hem < 0.72 else skin_weights(p, part)

    def covers(self, p: np.ndarray, deep: float = 0.016) -> np.ndarray:
        """Which places lie well under this garment: `deep` in its cloth and away from its edges."""
        out = (self.outer(p, 0.0) < -deep) & np.all([c(p) > 0.030 for c in self.cuts()], 0)
        if self.hole:  # of what is under a vest the sleeve and the armpit come to light as soon as the arm goes up
            s, r, _w = arm_at(both(p))
            out &= (s < 0.0) | (r > through(self.sleeve, s) + 0.010)
        return out

    def made(self, region: str = "top", triangles: int = 3000, paint: str = "thick", name: str = "top", cell: float = 0.0045, even: float = 0.55, lining: float = 0.045, below=None, solid: bool = False, airy: bool = False) -> Piece:
        """below: another garment worn over this one (or a list of them): what it hides is left out. solid: its inside is never seen. airy: its
        sleeves are short, wide and open: one looks right up them."""
        wide = max(r[1] for r in self.rows) + 0.05
        deep = max(r[2] + abs(r[3]) for r in self.rows) + 0.045
        box = max(0.20, max(r for _s, r in self.sleeve) + 0.40), max(deep, 0.17)
        low = self.hem - self.tail
        if self.reach > UPPER:  # a long sleeve may end lower than a short top
            low = min(low, F.elbow[2] + (self.reach - UPPER) * F.hand_way[2] - 0.05)
        inside = []  # where all of the lining is kept, because one looks right in
        if self.front and self.hem < 0.76:  # from the front at the inside of an open coat's back
            inside.append(lambda p: p[:, 2] < 0.790)
        if self.front:  # and from the side at the inside of the other front, as deep as it stands off
            inside.append(lambda p: self.gap(p) < 0.150)
        if airy:
            inside.append(lambda p: self.part(p) > 0.2)
        piece = shell(name, self.outer, lambda p: self.outer(p, 0.0), self.cuts(), (-max(box[0], wide), -box[1], low - 0.03), (max(box[0], wide), box[1], 1.32), self.thick, region, triangles, paint, cell, lining, self.part, even, self.bones,
                      hidden=(lambda p: np.any([o.covers(p) for o in (below if isinstance(below, (list, tuple)) else [below])], 0)) if below else None, solid=solid,
                      lined=(lambda p: np.any([one(p) for one in inside], 0)) if inside else None,
                      inner=(lambda p: self.outer(p, 0.0) + self.quilt[1]) if self.quilt else None)
        piece.hangs = self.hem < 0.72
        if len(piece.points):
            room = min(1.0, max(0.15, (self.reach - self.crook) / 0.055)) if self.reach > self.crook else 1.0
            piece.bones = softened(piece, self.bones, int(60 * room * room))  # a short sleeve's end is the arm's
            if self.reach > self.crook:
                way = unit((F.elbow - F.shoulder)[None])[0]
                piece.crook = float((F.shoulder + self.crook * way)[2] - through(self.sleeve, np.array([self.crook]))[0] * abs(way[0]))
        return piece

    # ------------------------------------------------ what is sewn to it, by measure

    def cuff(self, tall: float = 0.036, thick: float = 0.0060, region: str = "trim", paint: str = "rib", grow: float = 0.0, squeeze: float = 0.80, around: int = 20, back: float = 0.35, shut: bool = True) -> list:
        """A cuff round both sleeves' ends, `back` of its height over the sleeve. shut: one cannot see up into the sleeve."""
        way = F.hand_way if self.reach > UPPER else unit((F.elbow - F.shoulder)[None])[0]
        middle = F.elbow + (self.reach - UPPER) * F.hand_way if self.reach > UPPER else F.shoulder + self.reach * way
        u = unit((Y - way * (Y @ way))[None])[0]
        v = np.cross(way, u)
        a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
        r = float(through(self.sleeve, np.array([self.reach]))[0]) * squeeze
        loop = middle + (np.cos(a) * r)[:, None] * u + (np.sin(a) * r)[:, None] * v + way * tall * (0.5 - back)
        one = band("cuff.R", loop, way, tall, thick, region, around, paint, grow, shut=min(r - thick, 0.023 if self.reach > UPPER else 0.034) if shut else 0.0)
        one.bones = skin_weights(one.points, np.ones(len(one.points)))  # all of it goes with the arm, also where it touches the trunk
        return [one, one.mirrored("cuff.L")]

    def ring(self, z: float, off: float = 0.0, count: int = 48) -> np.ndarray:
        """A level loop on the outside of the trunk at height z."""
        a = np.linspace(0, 2 * math.pi, count, endpoint=False)
        way = np.stack([np.sin(a), np.cos(a), 0 * a], -1)
        middle = vec(0.0, float(through([(r[0], r[3]) for r in self.rows], np.array([z]))[0]), z)
        return sdf.march(lambda p: column(p, self.rows) if z < 1.05 else self.trunk(p), middle + way * 0.45, -way, 0.449) + way * off

    def girdle(self, z: float, tall: float, off: float = 0.003, over: list | None = None, count: int = 48) -> np.ndarray:
        """A level loop for a belt `tall` high that clears the cloth with its folds, and in front the apron worn over it (its rows)."""
        a = np.linspace(0, 2 * math.pi, count, endpoint=False)
        way = np.stack([np.sin(a), np.cos(a), 0 * a], -1)
        middle = vec(0.0, float(through([(r[0], r[3]) for r in self.rows], np.array([z]))[0]), z)
        far = np.zeros(count)
        for up in (-0.45, 0.0, 0.45):
            at = middle + vec(0, 0, up * tall)
            far = np.maximum(far, np.linalg.norm((sdf.march(lambda p: self.halves(p)[0], at + way * 0.45, -way, 0.449) - at)[:, :2], axis=1))
            if over:
                skin = sdf.march(lambda p: column(p, over), at + way * 0.45, -way, 0.449)
                far = np.where(np.cos(a) > -0.25, np.maximum(far, np.linalg.norm((skin - at)[:, :2], axis=1)), far)
        for _ in range(2):  # over the folds, not into each of them
            far = np.maximum(far, 0.5 * far + 0.25 * (np.roll(far, 1) + np.roll(far, -1)))
        return middle + way * (far + off)[:, None]

    def spot(self, x: float, z: float, back: bool = False) -> tuple:
        """Where on the front (or the back) a thing at (x, z) is sewn: the place and the way out of the cloth."""
        way = -Y if back else Y
        p = sdf.march(self.outer, (vec(x, 0.0, z) + way * 0.40)[None], -way[None], 0.40)
        return p[0], sdf.gradient(self.outer, p, 0.006)[0]

    def collar_line(self, count: int = 32, grow: float = 0.0) -> np.ndarray:
        """The loop round its neck's hole, from the front round."""
        a = np.linspace(0, 2 * math.pi, count, endpoint=False)
        r = self.neck + grow
        low, high = np.full(count, -1.45), np.full(count, 0.9)
        at = lambda up: NECK_MIDDLE + np.stack([np.sin(a) * np.cos(up) * r, np.cos(a) * np.cos(up) * r, np.sin(up) * r / 0.9 - 0.006 / 0.9 * ease(np.cos(a) * np.cos(up) * r / 0.05)], -1)
        for _ in range(26):
            middle = 0.5 * (low + high)
            inside = self.outer(at(middle), 0.0) < 0.0
            low, high = np.where(inside, middle, low), np.where(inside, high, middle)
        return at(0.5 * (low + high))

    def neckband(self, tall: float = 0.020, thick: float = 0.0055, region: str = "trim", around: int = 36, paint: str = "rib", up: float = 0.18) -> Piece:
        """The thick smooth ring sewn round its neck: it takes the cloth's edge between its two sides, all the way round. thick: how far it
        stands over the cloth."""
        loop = self.collar_line(around)
        calm = lambda q: self.outer(q, 0.0)
        for _ in range(4):
            loop = 0.5 * loop + 0.25 * (np.roll(loop, 1, 0) + np.roll(loop, -1, 0))
        n = sdf.gradient(calm, loop, 0.010)
        for _ in range(5):
            n = unit(0.4 * n + 0.3 * (np.roll(n, 1, 0) + np.roll(n, -1, 0)))
        along = unit(np.roll(loop, -1, 0) - np.roll(loop, 1, 0))
        rise = unit(np.cross(n, along))
        rise = rise * np.sign((rise * (NECK_MIDDLE + vec(0, 0, 0.10) - loop)).sum(1))[:, None]  # towards the neck
        half = 0.5 * self.thick + 0.62 * thick
        middle = loop - n * 0.5 * self.thick + rise * tall * up
        rows = [middle + rise * tall * u + n * half * o for u, o in ((-0.50, 0.30), (-0.47, 0.82), (-0.32, 1.0), (0.10, 1.0), (0.36, 0.80), (0.50, 0.15), (0.42, -0.70), (0.0, -1.0), (-0.35, -0.8))]
        piece = lofted("neckline", np.array(rows), None, region, None, 1.0, paint)
        if ((piece.points - np.repeat(np.concatenate([middle, middle[:1]])[None], len(rows), 0).reshape(-1, 3)) * piece.normals).sum() < 0.0:
            piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
        piece.extra["band"] = np.stack([np.tile(np.linspace(0, 1, around + 1), len(rows)), np.repeat(np.linspace(0, 1, len(rows)), around + 1)], -1)
        piece.bones = held(piece.points, 0.55)
        return piece

    def rib(self, tall: float = 0.044, thick: float = 0.0062, region: str = "trim", squeeze: float = 0.93, around: int = 40, paint: str = "rib", drop: float = 0.42) -> Piece:
        """The band the trunk bags over at its hem."""
        loop = (self.ring(self.hem + 0.004) - vec(0, 0, self.hem)) * vec(squeeze, squeeze, 0.0) + vec(0, 0, self.hem - tall * (drop - 0.10))
        return trunk_only(band("hem", loop, -Z, tall, thick, region, around, paint, 0.0))


def collar(top: Top, fall: float = 0.044, point: float = 0.030, at: float = 34.0, thick: float = 0.0090, lift: float = 0.0045, stand: float = 0.010, region: str = "trim", triangles: int = 800, paint: str = "collar", name: str = "collar", over: Top | None = None) -> Piece:
    """A folded collar that lies on the top's shoulders and stands off them: fall: how far (m) down it reaches behind; point: how much
    farther its two points reach in front, at: how far round from the middle (degrees) they are; stand: how high it rises at the neck;
    over: what is worn over the top and lies under the collar all the same (a waistcoat)."""
    spot = NECK_MIDDLE
    loop = top.collar_line(28)
    open_ = max(float(through(top.front, np.array([1.19]))[0]), 0.004) if top.front else 0.004
    loop = np.array([q for q in loop if q[1] < 0.02 or abs(q[0]) > open_])
    rise = lambda q: vec(0, 0, stand * (0.35 + 0.65 * float(ease(np.array(0.5 - q[1] / 0.09)))))

    def away(p: np.ndarray) -> np.ndarray:
        return sdf.length((p - spot) * vec(1.0, 1.0, 0.9)) - top.neck

    def field(p: np.ndarray) -> np.ndarray:
        d = top.outer(p, 0.35)
        if over:
            d = join(d, over.outer(p, 0.35), 0.010)
        far = away(p)
        turn = np.degrees(np.abs(np.arctan2(p[:, 0], p[:, 1] - spot[1])))
        wide = fall + point * np.exp(-(((turn - at) / 24.0) ** 2))
        off = lift + thick + 0.006 * ease(far / 0.05)
        slab = np.maximum(d - off, -(d - off + thick + 0.0015))
        slab = cut(slab, far + 0.004, 0.006)
        slab = cut(slab, wide - far, 0.006)
        front = np.where(p[:, 1] > 0.0, np.abs(p[:, 0]) - open_ - 0.10 * np.maximum(1.20 - p[:, 2], 0.0) - 0.003, 9.0)
        slab = cut(slab, front, 0.006)
        ring = np.array([q + rise(q) for q in loop])
        near = np.sqrt(((p[:, None, :] - ring[None]) ** 2).sum(-1)).min(1) - thick * 0.72
        return join(slab, cut(near, front, 0.006), 0.012)
    wide = fall + point + 0.12
    piece = carved(name, field, (-wide - 0.02, -0.19, 1.05), (wide + 0.02, 0.19, 1.34), 0.0042, triangles, region, paint, held)
    far = away(piece.points)
    turn = np.degrees(np.abs(np.arctan2(piece.points[:, 0], piece.points[:, 1] - spot[1])))
    edge = fall + point * np.exp(-(((turn - at) / 24.0) ** 2)) - far
    front = np.where(piece.points[:, 1] > 0.0, np.abs(piece.points[:, 0]) - open_ - 0.10 * np.maximum(1.20 - piece.points[:, 2], 0.0) - 0.003, 9.0)
    piece.extra["rim"] = np.clip(np.minimum(edge, front), 0.0, 1.0)
    return piece


def trunk_only(piece: Piece) -> Piece:
    """What lies round the trunk stays with it, however near a hand or an elbow hangs."""
    piece.bones = skin_weights(piece.points, np.zeros(len(piece.points)))
    return piece


def without(piece: Piece, gone) -> Piece:
    """The piece without the triangles that lie where gone(p) says."""
    piece.faces = piece.faces[~gone(piece.points[piece.faces].mean(1))]
    return piece


def front_only(piece: Piece, half: list, low: float = -9.0, neck: float = 1.195) -> Piece:
    """Of what is worn under an open jacket only what shows: half: how far to each side at each height (as Top.front, and a little more)."""
    x, y, z = piece.points.T
    keep = (np.abs(x) < through(half, z) + 0.030) & (y > 0.0) & (z > low) | (z > neck) & (np.abs(x) < 0.085)
    piece.faces = piece.faces[keep[piece.faces].all(1)]
    return piece


def burly(pieces: list, much: float = 1.2, start: float = 0.02) -> list:
    """Arms fuller than the slim one everybody has."""
    for piece in pieces:
        s = np.array([-1.0 if piece.name.endswith(".L") else 1.0, 1.0, 1.0])
        q = piece.points * s
        d, _r, _w = arm_at(q)
        up, low = unit((F.elbow - F.shoulder)[None])[0], F.hand_way
        middle = np.where((d > UPPER)[:, None], F.elbow + (d - UPPER)[:, None] * low, F.shoulder + np.maximum(d, 0.0)[:, None] * up)
        k = 1.0 + (much - 1.0) * ease((d - start) / 0.05) * (0.45 + 0.55 * (1.0 - ease((d - ARM + 0.10) / 0.10)))
        piece.points = (middle + (q - middle) * k[:, None]) * s
    return pieces


def pouch(on: Piece, low: float, high: float, wide: float, top: float, region: str = "top", thick: float = 0.0100) -> Piece:
    """The big pocket for both hands on a hoodie's front, thick, its two mouths slanting in."""
    c = [(-wide, low), (wide, low), (top, high), (-top, high)]
    return padded("pocket", on, c, region, thick, 9, 6)


def padded(name: str, on: Piece, corners: list, region: str, thick: float, nx: int = 6, ny: int = 6, paint: str = "pocket", puff: float = 0.5, way: np.ndarray = -Y, start: float = 0.40, bones=skin_weights) -> Piece:
    """A thick patch on the cloth, fuller in its middle: corners (across, up) from the lower left round; way: the way it is pressed
    on: from the front (-Y), or from a side."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    c = np.array(corners, dtype=float)
    fine = 3  # so many times as closely as its own points the cloth under it is felt
    s, t = np.linspace(0, 1, (nx - 1) * fine + 1), np.linspace(0, 1, (ny - 1) * fine + 1)
    way = np.asarray(way, dtype=float)
    across = np.cross(-way, Z) * -1.0  # to the viewer's right when looked at from outside: the wearer's side
    across = unit((across - Z * (across @ Z))[None])[0]
    if way @ Y < -0.5:
        across = X
    hp, hf = on.high[0], on.high[1]
    tree = BVHTree.FromPolygons(hp.tolist(), hf.tolist())
    grid = np.array([[(c[0] * (1 - a) + c[1] * a) * (1 - b) + (c[3] * (1 - a) + c[2] * a) * b for a in s] for b in t])
    felt, n = np.zeros((len(t), len(s), 3)), np.zeros((len(t), len(s), 3))
    for j in range(len(t)):
        for i in range(len(s)):
            at = across * grid[j, i, 0] + Z * grid[j, i, 1] - way * start
            hit, m, _k, _d = tree.ray_cast(Vector(at), Vector(way))
            if hit is None:
                hit, m, _k, _d = tree.find_nearest(Vector(at + way * (start - 0.15)))
            m = np.array(m)
            felt[j, i], n[j, i] = np.array(hit), m if m @ way < 0 else -m
    s, t, p, n = s[::fine], t[::fine], felt[::fine, ::fine], n[::fine, ::fine]
    n = unit(n.mean((0, 1)) * 0.6 + n * 0.4)
    for _ in range(2):  # it lies calmer than the folds under it
        q = p.copy()
        q[1:-1, 1:-1] = 0.4 * p[1:-1, 1:-1] + 0.15 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
        p = q
    for j in range(ny):  # but on the highest of them near by, never in it
        for i in range(nx):
            high = (felt[max(j * fine - 2, 0):j * fine + 3, max(i * fine - 2, 0):i * fine + 3] - p[j, i]) @ n[j, i]
            p[j, i] = p[j, i] + n[j, i] * np.where(high < 0.018, high, 0.0).max(initial=0.0)  # (higher than that is a sleeve before it)
    ss, tt = np.meshgrid(s, t)
    full = (1.0 - puff) + puff * (np.sin(ss * math.pi) * np.sin(tt * math.pi)) ** 0.6 * 1.6
    out = p + n * (thick * full)[..., None]
    loop = lambda g: np.concatenate([g[0], g[1:, -1], g[-1, ::-1][1:], g[::-1, 0][1:-1]])
    middle = out.mean((0, 1))
    rim_out, rim_in, nn = loop(out), loop(felt[::fine, ::fine]), loop(n)
    wide = rim_out + (rim_out - middle) * 0.012 - nn * thick * 0.45  # its side bulges a little
    m = len(rim_out)
    points = np.concatenate([out.reshape(-1, 3), rim_out, wide, rim_in - nn * 0.004])
    base = nx * ny
    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces += [(a, a + 1, a + nx + 1), (a, a + nx + 1, a + nx)]
    for k in range(2):
        for i in range(m):
            a, b = base + k * m + i, base + k * m + (i + 1) % m
            faces += [(a, b, b + m), (a, b + m, a + m)]
    faces = np.array(faces)
    f = points[faces]
    turn = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
    flat = np.arange(len(faces)) < 2 * (nx - 1) * (ny - 1)
    if (turn[flat] @ -way).sum() < 0:
        faces[flat] = faces[flat][:, ::-1]
    if (turn[~flat] * (f[~flat].mean(1) - middle)).sum() < 0:
        faces[~flat] = faces[~flat][:, ::-1]
    side_n = unit(unit(wide - middle) * 0.8 + nn * 0.35)
    piece = Piece(name, points, faces, np.concatenate([unit(n * 0.7 + smooth_grid(out, n) * 0.3).reshape(-1, 3), unit(nn + side_n * 0.7), side_n, side_n]), region, bones, 1.1, paint)
    w, h = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[3] - c[0])
    edge = np.minimum(np.minimum(ss, 1 - ss) * w, np.minimum(tt, 1 - tt) * h).ravel()
    piece.extra["stitch"] = np.concatenate([edge, np.zeros(3 * m)])
    return piece


def smooth_grid(grid: np.ndarray, like: np.ndarray) -> np.ndarray:
    a, b = np.gradient(grid, axis=1), np.gradient(grid, axis=0)
    n = unit(np.cross(a, b))
    return n * np.sign((n * like).sum(-1).mean() or 1.0)


def cargo(on: Piece, z: float, tall: float = 0.105, wide: float = 0.088, thick: float = 0.020, region: str = "bottom", turn: float = 12.0) -> list:
    """A bulging pocket with its flap and button on the outside of each leg."""
    out = []
    a = math.radians(turn)
    way = -vec(math.cos(a), math.sin(a), 0.0)
    across = np.cross(Z, -way)
    if across @ Y > 0:
        across = -across
    middle = 0.0
    box = padded("pocket.R", on, [(middle - wide / 2, z - tall / 2), (middle + wide / 2, z - tall / 2), (middle + wide / 2, z + tall / 2), (middle - wide / 2, z + tall / 2)], region, thick, 5, 5, "pocket", 0.45, way, 0.45)
    flap = padded("flap.R", on, [(middle - wide * 0.55, z + tall * 0.12), (middle + wide * 0.55, z + tall * 0.12), (middle + wide * 0.55, z + tall * 0.62), (middle - wide * 0.55, z + tall * 0.62)], region, thick * 1.28, 5, 3, "pocket", 0.25, way, 0.45)
    knob = flap.points[7] + unit(flap.normals[7:8])[0] * 0.0012
    pin = wear.button(knob, unit(flap.normals[7:8])[0], 0.0074, "fixed", "brass")
    for piece in (box, flap, pin):
        piece.bones = {k: w for k, w in skin_weights(piece.points, np.zeros(len(piece.points))).items()}
        out += [piece, piece.mirrored(piece.name.replace(".R", ".L"))]
    return out


def belt(loop: np.ndarray, tall: float = 0.034, thick: float = 0.0075, region: str = "extra", buckle: str = "brass", around: int = 40, name: str = "waist") -> list:
    """A belt round a loop, its buckle in front."""
    import folk_wardrobe as robe
    strap = trunk_only(robe.lit_flat(band(name, loop, Z, tall, thick, region, around, "belt")))
    strap.hangs = strap.sleeveless = True  # on a stout person's sides it is no part of the arms that hang beside it
    front = loop[loop[:, 1].argmax()] + vec(0, thick * 1.25, 0)
    front[0] = 0.0
    h, w = tall * 0.72, tall * 0.86
    path = front + np.array([(-w, 0, -h), (0, 0.001, -h * 1.03), (w, 0, -h), (w * 1.03, 0, 0), (w, 0, h), (0, 0.001, h * 1.03), (-w, 0, h), (-w * 1.03, 0, 0)])
    frame = stick("button", path, [0.0042] * 8, 6, "fixed", buckle, closed=True)
    pin = stick("button", np.array([front + vec(-w * 0.9, 0.001, 0), front + vec(0, 0.004, 0), front + vec(w * 0.95, 0.002, 0)]), [0.0026] * 3, 5, "fixed", buckle)
    for piece in (frame, pin):
        piece.bones = skin_weights(piece.points, np.zeros(len(piece.points)))
    return [strap, frame, pin]


def fat_hood(wide: float = 1.0, deep: float = 1.0, high: float = 0.0, roll: float = 1.0, triangles: int = 1000, region: str = "top", cords: bool = True) -> list:
    """A heavy hood lying round the neck and on the shoulders: a thick roll in front, a full bag behind that shows beside the neck."""
    def field(p: np.ndarray) -> np.ndarray:
        q = both(p)
        ring = [vec(0.0, 0.092, 1.176), vec(0.040, 0.082, 1.190), vec(0.076 * wide, 0.038, 1.222), vec(0.094 * wide, -0.014, 1.250 + high), vec(0.074 * wide, -0.068, 1.268 + high), vec(0.0, -0.092, 1.272 + high)]
        d = chain(q, ring, [0.0170 * roll, 0.0205 * roll, 0.0250 * roll, 0.0270 * roll, 0.0275 * roll, 0.0270 * roll], 0.014)
        d = join(d, ellipsoid(q, (0.0, -0.118, 1.205 + high * 0.6), (0.112 * wide, 0.044 * deep, 0.078)), 0.034)
        d = join(d, ellipsoid(q, (0.0, -0.126 - 0.010 * deep, 1.140), (0.074 * wide, 0.032 * deep, 0.052)), 0.036)
        d = cut(d, ellipsoid(q, (0.0, -0.092, 1.300 + high), (0.072 * wide, 0.026, 0.052)), 0.014)
        # The seam down its middle and the folds where it lies on the shoulders.
        d = d + 0.0030 * np.exp(-((p[:, 0] / 0.0045) ** 2)) * (p[:, 1] < -0.08)
        return d - 0.0026 * np.cos(np.arctan2(p[:, 0], p[:, 1] + 0.02) * 7.0 + p[:, 2] * 50.0) * (q[:, 0] > 0.03)
    hood = carved("hood", field, (-0.18 * max(wide, 1.0), -0.21, 1.06), (0.18 * max(wide, 1.0), 0.14, 1.36 + high), 0.0056, triangles, region, "hood", held)
    out = [hood]
    for s in (1.0, -1.0) if cords else ():
        path = np.array([vec(s * 0.026, 0.104, 1.186), vec(s * 0.034, 0.128, 1.166), vec(s * 0.037, 0.134, 1.120), vec(s * 0.038, 0.137, 1.080 + 0.012 * s)])
        cord = stick("cord", path, [0.0042] * 4, 6, "trim", "cord")
        tip = stick("cordtip", np.array([path[-1] + vec(0, 0, 0.004), path[-1] - vec(0, -0.0005, 0.020)]), [0.0058, 0.0052], 6, "trim", "cord")
        for c in (cord, tip):
            c.bones = {"chest": np.ones(len(c.points))}
        out += [cord, tip]
    return out


# ---------------------------------------------------------------- below the waist

def leg_only(p: np.ndarray, crotch: float = 0.665, right: np.ndarray | None = None, short: bool = False) -> dict:
    """What trousers follow: the trunk and the legs. Below the crotch each leg's cloth goes with that leg alone, however near the other one
    its inner side comes, or every stride pulls a band of cloth from leg to leg. A wide hem hangs from the shin: if it went with the foot,
    its corner would swing out. right: what belongs to the right leg, else it goes by the side of the middle that a place is on. short: it
    ends at the knee and hangs from the thigh alone, or a bent knee folds its hem up."""
    own = skin_weights(p, np.zeros(len(p)))
    apart, right = ease((crotch - 0.006 - p[:, 2]) / 0.040), p[:, 0] > 0.0 if right is None else right
    for part in ("thigh", "shin", "foot"):
        r, l = own.get(part + ".R", np.zeros(len(p))), own.get(part + ".L", np.zeros(len(p)))
        own[part + ".R"], own[part + ".L"] = r * (1.0 - apart) + (r + l) * apart * right, l * (1.0 - apart) + (r + l) * apart * ~right
    for s in (".R", ".L"):
        if "foot" + s in own:
            foot = own["foot" + s]
            own["foot" + s], own["shin" + s] = 0.15 * foot, own.get("shin" + s, 0.0) + 0.85 * foot
        if short and "shin" + s in own:
            own["thigh" + s] = own["thigh" + s] + own.pop("shin" + s) + own.pop("foot" + s, 0.0)
    return own


class Legs:
    """Shorts or trousers. leg: how thick a leg is at each height, (height, radius) pairs; end: where it ends; out: how far (m)
    its middle moves out by there; seat: how much room (m) the seat has."""

    def __init__(self, leg: list, end: float, out: float = 0.0, seat: float = 0.008, thick: float = 0.0080, folds: float = 1.0, bunch: float = 0.0, crotch: float = 0.665, edge: float = 0.0, waist: tuple = ()) -> None:
        self.waist = waist  # rows (as column() takes them) for what goes up over the waist: dungarees, high trousers
        self.leg, self.end, self.out, self.seat, self.thick, self.folds, self.bunch, self.crotch, self.edge = leg, end, out, seat, thick, folds, bunch, crotch, edge

    def middle(self, z: np.ndarray) -> np.ndarray:
        x = np.interp(z, [F.ankle[2], F.knee[2], F.hip[2]], [F.ankle[0], F.knee[0], F.hip[0]]) + self.out * ease((F.hip[2] - z) / (F.hip[2] - self.end))
        y = np.interp(z, [F.ankle[2], F.knee[2], F.hip[2]], [F.ankle[1] + 0.004, F.knee[1], F.hip[1] - 0.004])
        return np.stack([x, y, z], -1)

    def outer(self, p: np.ndarray, folds: float = 1.0) -> np.ndarray:
        q = both(p)
        g = self.seat
        d = ellipsoid(q, (0.0, -0.003, 0.835), (0.110 + g, 0.092 + g, 0.120))
        d = join(d, ellipsoid(q, (0.045, -0.036, 0.775), (0.072 + g, 0.066 + g, 0.075)), 0.050)
        if self.waist:
            d = join(d, np.maximum(column(p, self.waist) + 0.80 * np.maximum(0.850 - p[:, 2], 0.0), 0.690 - p[:, 2]), 0.050)
        z = np.clip(q[:, 2], self.end - 0.03, F.hip[2])
        off = q - self.middle(z)
        r, a = sdf.length(off), np.arctan2(off[:, 1], off[:, 0])
        leg = r - through(self.leg, z)
        if folds * self.folds > 0.0:
            k = folds * self.folds
            back = 0.5 - 0.5 * np.sin(a)
            leg -= k * 0.0050 * np.exp(-(((q[:, 2] - F.knee[2]) / 0.046) ** 2)) * (0.20 + 0.80 * back) * np.cos(2 * math.pi * (q[:, 2] - F.knee[2] + 0.014 * np.cos(a)) / 0.052)
            leg -= k * 0.0048 * np.exp(-(((q[:, 2] - 0.700) / 0.050) ** 2)) * np.cos(a * 3.0 + (q[:, 2] - 0.70) * 60.0) * ease((q[:, 1] + 0.042) / 0.036)
            leg -= k * 0.0040 * np.clip((0.70 - q[:, 2]) / 0.25, 0.0, 1.0) * np.cos(a * 4.0 + 1.2) * (self.end > 0.30)
            if self.bunch > 0.0:  # trousers too long: they stack up over the shoe
                leg -= k * self.bunch * np.exp(-(((q[:, 2] - self.end - 0.045) / 0.060) ** 2)) * np.cos(2 * math.pi * (q[:, 2] - self.end - 0.026 + 0.012 * np.sin(a + 0.8)) / 0.056)
        if self.edge > 0.0:
            leg = leg - self.edge * (1.0 - ease((q[:, 2] - self.end - 0.026) / 0.004))
        d = join(d, leg, 0.034)
        return cut(d, np.maximum(q[:, 0] - 0.0035, q[:, 2] - self.crotch), 0.018)

    def made(self, triangles: int, paint: str = "chino", region: str = "bottom", name: str = "shorts", top: float = 0.872, hollow: bool = True, lining: float = 0.060) -> Piece:
        wide = max(r for _z, r in self.leg) + self.out + 0.13
        cuts = [lambda p: p[:, 2] - self.end, lambda p: top - p[:, 2]]
        return shell(name, self.outer, lambda p: self.outer(p, 0.0), cuts, (-wide, -0.21, self.end - 0.03), (wide, 0.21, top + 0.03), self.thick, region, triangles, paint, 0.0045, lining, None, 0.55, lambda p: leg_only(p, self.crotch, short=self.end > 0.36), solid=not hollow,
                     lined=(lambda p: p[:, 2] < self.end + 0.150) if self.end > 0.30 else None,  # up a wide short leg one can look
                     inner=(lambda p: self.outer(p, 0.0) + self.folds * self.bunch * np.exp(-(((p[:, 2] - self.end - 0.045) / 0.060) ** 2))) if self.bunch > 0.0 else None)

    def ring(self, z: float, count: int = 48) -> np.ndarray:
        """A level loop round both legs or the waist at height z, on the outside."""
        a = np.linspace(0, 2 * math.pi, count, endpoint=False)
        way = np.stack([np.sin(a), np.cos(a), 0 * a], -1)
        return sdf.march(lambda p: self.outer(p, 0.0), vec(0.0, -0.004, z) + way * 0.40, -way, 0.399)

    def turned(self, tall: float = 0.050, thick: float = 0.0110, region: str = "bottom", paint: str = "rolled", grow: float = 0.004, around: int = 26, name: str = "turnup") -> list:
        """Its end rolled up."""
        a = np.linspace(0, 2 * math.pi, 32, endpoint=False)
        at = self.middle(np.array([self.end]))[0]
        r = float(through(self.leg, np.array([self.end]))[0])
        loop = np.stack([np.maximum(at[0] + np.cos(a) * r, 0.0045 + thick), at[1] + np.sin(a) * r, np.full(32, self.end + tall * 0.30)], -1)
        one = band(name + ".R", loop, -Z, tall, thick, region, around, paint, grow)
        one.bones = leg_only(one.points, self.crotch, np.ones(len(one.points), bool))
        return [one, one.mirrored(name + ".L")]

    def inside(self, sock: str = "socks", shoe: float = 0.100, up: float = 0.040, around: int = 14) -> list:
        """What one sees up a trouser leg when its foot is lifted: a sock out of the shoe (shoe: how high that is; "" where a bare leg shows)
        and dark cloth that shuts the leg `up` over its hem, else one looks through it at the street."""
        a = np.linspace(0, 2 * math.pi, around, endpoint=False) + 0.06
        way = np.stack([np.sin(a), np.cos(a), 0 * a], -1)
        shin = lambda z: F.ankle + (F.knee - F.ankle) * ((z - F.ankle[2]) / (F.knee[2] - F.ankle[2]))
        z = min(max(self.end + up, shoe + 0.012 if sock else 0.0), self.end + 0.052)  # where the leg still has its lining
        high = bool(sock) and shoe > z - 0.006  # a short hem over a high shoe: the shoe itself goes up through it
        sock = "" if high else sock
        middle = self.middle(np.array([z]))[0]
        wall = sdf.march(lambda p: -(self.outer(p) + 0.55 * self.thick), middle + way * 0.004, way, 0.30)  # in the thick of the cloth
        neck = shin(z) + way * vec(0.0350, 0.0365, 1.0) * (1.12 if high else 1.0 if sock else 0.80)
        lid = lofted("leg_lid.R", np.array([wall, neck]), None, "bottom", None, 0.4, "skirt_in")
        if lid.normals[:, 2].mean() > 0.0:
            lid.faces, lid.normals = lid.faces[:, ::-1].copy(), -lid.normals
        out = [lid]
        if sock:
            rows = [shin(t) + way * vec(r, r * 1.04, 1.0) for t, r in ((shoe - 0.022, 0.0240), (shoe + 0.004, 0.0305), (z + 0.002, 0.0350))]  # slim in the shoe, whose sides fall in
            tube = lofted("ankle.R", np.array(rows), None, sock, None, 0.5, "sock")
            if ((tube.points - shin(z)) * tube.normals * vec(1.0, 1.0, 0.0)).sum() < 0.0:
                tube.faces, tube.normals = tube.faces[:, ::-1].copy(), -tube.normals
            out.append(tube)
        for piece in out:
            piece.bones = leg_only(piece.points, self.crotch, np.ones(len(piece.points), bool))
        return out + [piece.mirrored(piece.name[:-1] + "L") for piece in out]


def bib(rows: list, half: list, up: float, low: float, region: str = "bottom", thick: float = 0.0085, paint: str = "denim", triangles: int = 560, behind: bool = False) -> Piece:
    """The front (or, behind, the back) of dungarees: rows: as column(), over the shirt; half: how wide it is at each height."""
    s = -1.0 if behind else 1.0
    cuts = [lambda p: p[:, 2] - low, lambda p: up - p[:, 2], lambda p: through(half, p[:, 2]) - np.abs(p[:, 0]), lambda p: s * p[:, 1] - 0.012]
    wide = max(w for _z, w in half) + 0.03
    deep = max(r[2] + abs(r[3]) for r in rows) + 0.03
    field = lambda p: column(p, rows)
    return shell("bib", field, field, cuts, (-wide, -deep if behind else -0.02, low - 0.03), (wide, 0.02 if behind else deep, up + 0.03), thick, region, triangles, paint, 0.0045, 9.0)


def braces(top: "Top", rows: list, corner: tuple, end: tuple, half: float = 0.0155, thick: float = 0.0075, region: str = "bottom", cross: bool = True, paint: str = "strap") -> list:
    """Two broad straps from a bib's corners (x, z) over the shoulders to the waist behind (x, z), a button on each."""
    x, z = corner
    front = lambda s, x_, z_: vec(s * x_, column_front(rows, z_, x_) + 0.004, z_)
    out = []
    for s in (1.0, -1.0):
        t = -s if cross else s
        back = vec(t * end[0], -0.20, end[1])
        out.append(strap_over(top, [front(s, x, z - 0.022), front(s, x, z + 0.004), vec(s * (x + 0.012), 0.110, 1.165), vec(s * 0.084, 0.010, 1.262), vec(s * 0.056, -0.120, 1.180), vec((0.35 * s + 0.35 * t) * end[0] + 0.012 * s, -0.17, 0.5 * (1.18 + end[1])), back], half, thick, region, "strap", 26, ends=(3, 0), paint=paint))
        out.append(wear.button(front(s, x, z - 0.012) + vec(0, thick + 0.0030, 0), vec(0.10 * s, 1.0, 0.1), 0.0098, "fixed", "brass"))
    return out


def frill(top: "Top", path: list, wide: list, side: float, region: str = "bottom", thick: float = 0.0048, waves: float = 5.0, deep: float = 0.0085, paint: str = "skirt") -> Piece:
    """A gathered frill that stands out from a shoulder strap like a small wing: path: along the strap; wide: how far it stands out there."""
    from scipy.interpolate import CubicSpline
    path, wide = np.array(path, dtype=float), np.array(wide, dtype=float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    t = np.linspace(0, s[-1], 25)
    at, half = CubicSpline(s, path)(t), np.maximum(0.5 * np.interp(t, s, wide), 0.0040)  # it ends in a corner, not in a point
    calm = lambda q: top.outer(q, 0.35)
    for _ in range(4):
        m = sdf.gradient(calm, at, 0.008)
        at = at - m * (calm(at) - 0.007)[:, None]
    n = sdf.gradient(calm, at, 0.014)
    way = unit(np.gradient(at, axis=0))
    out = np.cross(way, n)
    out = unit(out * np.sign(out[:, :1] * side) + n * 0.30 + vec(0, 0, 0.06))  # away from the neck, a little up
    face = unit(np.cross(out, way))
    face = face * np.sign((face * n).sum(1))[:, None]
    wave = np.sin(t / s[-1] * 2.0 * math.pi * waves)
    lift = np.minimum(half * 0.42, deep) * wave
    return tongue("frill", at + out * half[:, None] + face * lift[:, None], face - out * (0.42 * wave)[:, None], half, thick, region, paint, 8, 37)


def stand_up(top: "Top", tall: float = 0.042, fat: float = 0.0130, region: str = "top", paint: str = "vest", lean: float = 0.35, open_: float = 0.020) -> Piece:
    """A fat collar that stands up round the neck, open in front."""
    loop = top.collar_line(40)
    at = np.array([q for q in loop if q[1] < 0.02 or abs(q[0]) > open_])
    at = at[np.argsort(np.arctan2(at[:, 0], -at[:, 1]))]  # from one front edge round the back to the other
    out = unit((at - NECK_MIDDLE) * vec(1.0, 1.0, 0.0))
    path = at + vec(0, 0, tall * 0.34) + out * (0.004 + tall * 0.30 * lean)
    path = path[np.linspace(0, len(path) - 1, 11).round().astype(int)]
    out = out[np.linspace(0, len(out) - 1, 11).round().astype(int)]
    return tongue("collar", path, unit(out - vec(0, 0, lean * 0.5)), tall * 0.5, fat, region, paint, 12, 25, held)


def rolled_neck(top: "Top", tall: float = 0.044, fat: float = 0.0170, region: str = "top", around: int = 36) -> Piece:
    """The neck of a thick jumper: it stands up round the throat and is turned over once."""
    loop = top.collar_line(around)
    for _ in range(3):
        loop = 0.5 * loop + 0.25 * (np.roll(loop, 1, 0) + np.roll(loop, -1, 0))
    out = unit((loop - NECK_MIDDLE) * vec(1.0, 1.0, 0.0))
    rows = np.array([loop + out * o + vec(0, 0, z) for o, z in ((-0.004, -0.006), (-0.010, 0.50 * tall), (-0.013, 0.92 * tall), (-0.006, tall + 0.22 * fat), (0.30 * fat, tall + 0.30 * fat), (0.78 * fat, tall - 0.02 * fat),
                                                               (1.00 * fat, 0.66 * tall), (1.10 * fat, 0.30 * tall), (0.98 * fat, 0.02 * tall), (0.45 * fat, -0.05 * tall))])
    piece = lofted("neckline", rows, None, region, None, 1.0, "rib")
    if ((piece.points - np.repeat(rows.mean(0)[None], len(rows), 0)[:, list(range(around)) + [0]].reshape(-1, 3)) * piece.normals).sum() < 0.0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    piece.extra["band"] = np.stack([np.tile(np.linspace(0, 1, around + 1), len(rows)), np.repeat(np.linspace(0, 1, len(rows)), around + 1)], -1)
    piece.bones = held(piece.points, 0.55)
    return piece


def sash(loop: np.ndarray, tall: float = 0.044, thick: float = 0.0075, region: str = "extra", bow: tuple = (), around: int = 40, on: Top | None = None) -> list:
    """A soft cloth band round the waist, with a bow (x, y, how wide): its loops and its two ends stand off. on: the top it is tied over; where
    it stands off that, over an apron or a skirt, its upper edge goes in to it, else one looks down behind it."""
    out = [trunk_only(band("waist", loop, Z, tall, thick, region, around, "scarf", turned_in=0.004))]
    if on is not None:
        a = np.linspace(0, 2 * math.pi, around, endpoint=False)
        way, middle = np.stack([np.sin(a), np.cos(a), 0 * a], -1), loop.mean(0) + Z * 0.42 * tall
        rel = loop - loop.mean(0)
        wide = np.interp(a, *(k[np.argsort(np.arctan2(rel[:, 0], rel[:, 1]) % (2 * math.pi))] for k in (np.arctan2(rel[:, 0], rel[:, 1]) % (2 * math.pi), sdf.length(rel))), period=2 * math.pi)
        cloth = sdf.length(sdf.march(lambda p: on.outer(p, 0.0), middle + way * 0.40, -way, 0.399) - middle)
        lid = lofted("waist_lid", np.array([middle + way * wide[:, None], middle + Z * 0.002 + way * np.minimum(cloth - 0.006, wide - 0.001)[:, None]]), None, region, skin_weights, 0.4, "scarf")
        if lid.normals[:, 2].mean() < 0.0:
            lid.faces, lid.normals = lid.faces[:, ::-1].copy(), -lid.normals
        out.append(trunk_only(lid))
    if bow:
        x, y, wide = bow
        from folk_hats import ribbon
        way = unit(vec(x, y, 0.0)[None])[0]
        near = loop[np.argmax(loop @ way)]
        for piece in ribbon(near + way * 0.022, wide, region, 0.0, wide * 1.25, way):
            piece.bones = {"hips": np.full(len(piece.points), 0.5), "spine": np.full(len(piece.points), 0.5)}
            out.append(piece)
    return out


def apron(rows: list, half: list, top: float, end: float, thick: float = 0.0095, region: str = "extra", triangles: int = 1500, paint: str = "bib", back: float = -0.020, fall: float = 0.0022, over=None, wave: float = 0.0) -> Piece:
    """A stiff apron with a bib: a slab round the front of the body. rows: as column(); half: how wide it is to each side at each height,
    (height, half its width); back: how far round the sides it goes (y); fall: how deep its soft folds are at the hem; over: a skirt's field (pleated)
    it lies on, fold for fold; wave: how far its lower edge goes up and down."""
    outer = lambda p: column(p, rows) - fall * np.cos(np.arctan2(p[:, 0], p[:, 1]) * 7.0 + 0.5) * np.clip((0.80 - p[:, 2]) / 0.25, 0.0, 1.0)
    if over is not None:
        bib_, gap = outer, thick + 0.0045
        outer = lambda p: join(np.maximum(bib_(p), 0.900 - p[:, 2]), over(p) - gap, 0.020)
    edge = (lambda p: end + wave * np.cos(np.arctan2(p[:, 0], p[:, 1]) * 5.0 + 0.6)) if wave else (lambda p: end)
    cuts = [lambda p: p[:, 2] - edge(p), lambda p: top - p[:, 2], lambda p: through(half, p[:, 2]) - np.abs(p[:, 0]), lambda p: p[:, 1] - back]
    wide = max(r[1] for r in rows) + 0.03 + (0.03 if over is not None else 0.0)
    piece = shell("apron", outer, (lambda p: column(p, rows)) if over is None else outer, cuts, (-wide, back - 0.03, end - wave - 0.03), (wide, max(r[2] + r[3] for r in rows) + 0.03 + (0.03 if over is not None else 0.0), top + 0.03), thick, region, triangles, paint, lining=9.0, weights=hanging)
    piece.extra["stitch"] = np.where(piece.extra["back"] < 0.5, piece.extra["rim"], 1.0)
    piece.hangs = piece.sleeveless = True
    return piece


def pleated(top: float, hem: float, pleats: tuple, lean: float = 0.6):
    """How far a skirt's cloth stands out in its folds; see skirt()."""
    count, deep, sharp = pleats
    k = 0.30 + 2.2 * sharp

    def fold(p: np.ndarray, steep: bool = False) -> np.ndarray:
        """How far the cloth stands out in its folds, or (steep) how much longer that makes the way across it, or a sharp fold's side comes out
        thinner than cloth is and tears."""
        turn = np.arctan2(p[:, 0], p[:, 1])
        down = np.clip((top - 0.020 - p[:, 2]) / (top - 0.020 - hem), 0.0, 1.10)
        at = turn * count + lean * np.sin(turn * 2.0 + 0.7) + 0.5 * lean * down
        w = np.tanh(k * np.cos(at))
        if steep:
            slope = deep * down ** 0.9 * k * np.sin(at) * (1.0 - w * w) / math.tanh(k) * (count + 2.0 * lean * np.cos(turn * 2.0 + 0.7)) / np.maximum(np.hypot(p[:, 0], p[:, 1]), 0.05)
            return np.sqrt(1.0 + slope * slope)
        return deep * down ** 0.9 * w / math.tanh(k)
    return fold


def skirt_field(rows: list, top: float, hem: float, pleats: tuple, lean: float = 0.6):
    """Where skirt()'s cloth lies, for what lies on it (an apron)."""
    fold = pleated(top, hem, pleats, lean)
    return lambda p: (column(p, rows) - fold(p)) / fold(p, True)


def skirt(rows: list, top: float, hem: float, pleats: tuple = (9.0, 0.018, 0.3), thick: float = 0.0085, region: str = "bottom", triangles: int = 1900, paint: str = "skirt", name: str = "skirt", tail: float = 0.0, lean: float = 0.6, edge: float = 0.0014, follow: tuple = (0.72, 0.0)) -> Piece:
    """A skirt of thick cloth. rows: as column(); pleats: (how many folds, how deep at the hem, 0 soft to 1 pressed); tail: how much longer
    it is behind; lean: how unevenly they fall; follow: how far it goes with the thighs and, a long one, with the calves (wear.skirt_weights)."""
    deep = pleats[1]
    fold = pleated(top, hem, pleats, lean)

    under = lambda p: p[:, 2] - hem + tail * (0.5 - 0.5 * np.cos(np.arctan2(p[:, 0], p[:, 1])))
    outer = lambda p: (column(p, rows) - fold(p) - edge * (1.0 - ease((under(p) - 0.024) / 0.004))) / fold(p, True)
    wide, deep_ = max(r[1] for r in rows) + deep + 0.02, max(r[2] + abs(r[3]) for r in rows) + deep + 0.02
    piece = shell(name, outer, lambda p: column(p, rows) - 0.5 * fold(p), [under, lambda p: top - p[:, 2]], (-wide, -deep_, hem - tail - 0.03), (wide, deep_, top + 0.03), thick, region, triangles, paint, 0.0048, 0.075, None, 0.45, lambda p: hanging(p, follow),
                  lined=lambda p: under(p) < 0.230)  # with every stride one looks in under its hem
    piece.hangs = piece.sleeveless = True
    return piece


def hanging(p: np.ndarray, follow: tuple = (0.72, 0.0)) -> dict:
    """What hangs from the waist over both legs: the trunk's above it, between the hips and the thighs below. follow: as in skirt()."""
    high = ease((p[:, 2] - 0.800) / 0.06)
    own, low = skin_weights(p, np.zeros(len(p))), wear.skirt_weights(p, *follow)
    return {k: own.get(k, 0.0) * high + low.get(k, 0.0) * (1.0 - high) for k in set(own) | set(low)}


def behind_arms(p: np.ndarray, follow: float = 0.50) -> dict:
    """What hangs down the back from both shoulders: it goes with the trunk and, low down, with the legs. On the shoulders it follows the arm
    a part of the way (follow), so that it lies on them when the arms hang; below them a raised arm leaves it where it is."""
    out, own = hanging(p), skin_weights(p)
    arms = {k: w * follow * ease((p[:, 2] - 1.070) / 0.070) for k, w in own.items() if k.startswith("upper_arm")}
    out = {k: w for k, w in out.items() if k.split(".")[0] not in ("upper_arm", "forearm", "hand")}
    out["chest"] = out.get("chest", 0.0) + 1.0 - sum(out.values(), np.zeros(len(p)))  # what would be the arms'
    rest = 1.0 - sum(arms.values(), np.zeros(len(p)))
    return {k: w * rest for k, w in out.items()} | arms


def coat_weights(p: np.ndarray, part: np.ndarray | None = None, calf: float = 0.0) -> dict:
    """A long coat's, and what is sewn on it. part: how much of each point is a sleeve's; calf: as in Top."""
    part = np.zeros(len(p)) if part is None else part
    high = np.maximum(ease((p[:, 2] - 0.770) / 0.08), part)
    own, low = skin_weights(p, part), wear.skirt_weights(p, calf=calf)
    return {k: own.get(k, 0.0) * high + low.get(k, 0.0) * (1.0 - high) for k in set(own) | set(low)}


def on_coat(pieces: list, weights=coat_weights) -> list:
    """The pieces, following what they are sewn on: something that hangs over both legs (folk_body.filled_out)."""
    for piece in pieces:
        piece.bones, piece.hangs = weights(piece.points), True
        piece.sleeveless = weights is hanging
    return pieces


def carried(pieces: list, at) -> list:
    """Things that keep their shape on whatever build: they go along with the place `at`, where they hang."""
    for piece in pieces:
        piece.carried = np.array(at, dtype=float)
    return pieces


def chosen(pieces: list, choice: str) -> list:
    """Pieces that not everybody of this model wears (folk_mesh.CHOICES): the game leaves them out for the others."""
    for piece in pieces:
        piece.choice = choice
    return pieces


def tongue(name: str, path, out, wide, thick, region: str, paint: str = "pocket", around: int = 10, n: int = 0, bones=None, detail: float = 1.0, bow: float = 0.0) -> Piece:
    """A thick strip of cloth through `path` (a scarf's end, a ribbon, a strap): out: which way its face looks, one for all or one for
    each place; wide, thick: half its width and its thickness at each place; bow: how far (a share of `wide`) its middle stands out before its
    edges, as cloth does that hangs free."""
    from scipy.interpolate import CubicSpline
    path = np.asarray(path, dtype=float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    n = n or 2 * len(path) - 1
    t = np.linspace(0, s[-1], n)
    out = np.tile(np.asarray(out, dtype=float), (len(path), 1)) if np.ndim(out) == 1 else np.asarray(out, dtype=float)
    at = CubicSpline(s, path)(t) if len(path) > 2 else np.stack([np.interp(t, s, path[:, i]) for i in range(3)], -1)
    face = np.stack([np.interp(t, s, out[:, i]) for i in range(3)], -1)
    half = np.interp(t, s, np.broadcast_to(np.asarray(wide, dtype=float), len(path)))
    way = unit(np.gradient(at, axis=0))
    face = unit(face - way * (face * way).sum(1)[:, None])
    side = np.cross(way, face)
    a = np.linspace(0, 2 * math.pi, around, endpoint=False) + math.pi / around
    x, y = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.45, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.75
    deep = thick if np.ndim(thick) == 0 else np.interp(t, s, np.asarray(thick, dtype=float))[:, None]
    rows = at[:, None, :] + side[:, None, :] * (x[None, :] * half[:, None])[..., None] + face[:, None, :] * (y[None, :] * deep)[..., None]
    if bow:
        rows = rows + face[:, None, :] * (bow * half[:, None] * (0.6 - x[None, :] ** 2))[..., None]
    lid = lambda row, k: row.mean(0) + (row - row.mean(0)) * k
    rows = np.concatenate([[lid(rows[0], 0.06) , rows[0] * 1.0], rows[1:-1], [rows[-1], lid(rows[-1], 0.06)]])
    piece = lofted(name, rows, None, region, None, detail, paint)
    middle = np.repeat(rows.mean(1), around + 1, axis=0)
    if ((piece.points - middle) * piece.normals).sum() < 0.0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    long = np.concatenate([[0.0], t, [t[-1]]])
    edge = np.repeat(np.minimum(long, t[-1] - long), around + 1)
    across = np.tile(np.append(1.0 - np.abs(x), 1.0 - abs(x[0])), len(rows)) * np.repeat(np.concatenate([half[:1], half, half[-1:]]), around + 1)
    piece.extra["stitch"] = np.minimum(edge, across)
    piece.bones = (bones or (lambda p: skin_weights(p, np.zeros(len(p)))))(piece.points)
    return piece


def ridges(p: np.ndarray, way: np.ndarray) -> np.ndarray:
    """For each cell of a grid of places (rows, columns, 3) whether it folds along the diagonal from its upper right to its lower left corner: where
    that one stands out farther (along way) than the other, by half a millimetre at least, as a cell folded along the one that lies deeper cuts
    into what is under it. In a cell that is not convex only one of them leaves both triangles looking outwards: then that one."""
    a, b, c, d = p[:-1, :-1], p[1:, :-1], p[1:, 1:], p[:-1, 1:]
    w = unit(way[:-1, :-1] + way[1:, :-1] + way[1:, 1:] + way[:-1, 1:])

    def outwards(*sides: tuple) -> np.ndarray:
        return np.stack([(unit(np.cross(u, v)) * w).sum(-1) for u, v in sides])
    one, two = outwards((b - a, c - a), (c - a, d - a)), outwards((b - a, d - a), (c - b, d - b))
    turn = np.sign(np.median(one))
    one, two = (one * turn).min(0), (two * turn).min(0)
    return np.where(np.minimum(one, two) > 0.25, (((b + d) - (a + c)) * w).sum(-1) > 0.0010, two > one)


def sheet(name: str, fine: np.ndarray, out: np.ndarray, lined: int, thick: float, region: str, paint: str, step: int = 4) -> Piece:
    """A piece of cloth from a grid of places (rows, columns, 3), `step` times as fine as its triangles are: both its sides lie on the same
    grid, so that they never come through each other, however deep the folds. out: roughly where its outside looks; lined: from which of the
    coarse rows on it has an inside. All round its edge it is turned in."""
    from scipy.spatial import cKDTree
    down, along = np.gradient(fine, axis=0), np.gradient(fine, axis=1)
    normal = unit(np.cross(along, down))
    if (normal * out).sum(2).mean() < 0.0:
        normal = -normal
    p, n = fine[::step, ::step], normal[::step, ::step]
    rows, columns = p.shape[:2]
    at = np.arange(rows * columns).reshape(rows, columns)

    def faces_of(at_: np.ndarray, points: np.ndarray, way: np.ndarray) -> np.ndarray:
        a, b, c, d = at_[:-1, :-1].ravel(), at_[1:, :-1].ravel(), at_[1:, 1:].ravel(), at_[:-1, 1:].ravel()
        other = ridges(points[at_], way[at_]).ravel()[:, None]
        f = np.concatenate([np.where(other, np.stack([a, b, d], 1), np.stack([a, b, c], 1)), np.where(other, np.stack([b, c, d], 1), np.stack([a, c, d], 1))])
        turned = (np.cross(points[f[:, 1]] - points[f[:, 0]], points[f[:, 2]] - points[f[:, 0]]) * way[f[:, 0]]).sum() < 0.0
        return f[:, ::-1] if turned else f
    outside, inside, looks = p.reshape(-1, 3), (p - n * thick).reshape(-1, 3), n.reshape(-1, 3)
    points = np.concatenate([outside, inside])
    normals = np.concatenate([looks, -looks])
    parts = [faces_of(at, outside, looks), faces_of(at[lined:], outside, looks)[:, ::-1] + rows * columns]
    ring = np.concatenate([at[0, :-1], at[:-1, -1], at[-1, :0:-1], at[:0:-1, 0]])
    within = np.concatenate([at[1, :-1], at[:-1, -2], at[-2, :0:-1], at[:0:-1, 1]])
    after, over = np.roll(ring, -1), rows * columns
    rim = np.stack([np.stack([ring, after, after + over], 1), np.stack([ring, after + over, ring + over], 1)], 1)
    looks_ = np.cross(points[rim[:, 0, 1]] - points[rim[:, 0, 0]], points[rim[:, 0, 2]] - points[rim[:, 0, 0]])
    if (looks_ * (points[ring] - points[within])).sum() < 0.0:  # all of it, or at a pointed corner single ones look inwards
        rim = rim[:, :, ::-1]
    faces = np.concatenate(parts + [rim.reshape(-1, 3)])
    used = np.unique(faces)
    new = np.full(len(points), -1)
    new[used] = np.arange(len(used))
    piece = Piece(name, points[used], new[faces], normals[used], region, None, 1.0, paint)
    edge = np.concatenate([fine[0], fine[-1], fine[:, 0], fine[:, -1]])
    tree = cKDTree(edge + np.random.default_rng(3).normal(0.0, 0.0002, edge.shape))
    piece.extra["rim"] = tree.query(piece.points)[0]
    piece.extra["back"] = (used >= over).astype(float)
    # The painter takes a spot's fold from the nearest points of the fine surface: with rows far wider apart than columns that would be one row
    # only, and the shade would jump from row to row.
    gaps = [float(np.median(sdf.length(np.diff(fine, axis=axis)))) for axis in (0, 1)]
    for axis in (0, 1):
        more = int(np.clip(round(gaps[axis] / gaps[1 - axis]), 1, 5))
        at_ = np.linspace(0.0, fine.shape[axis] - 1.0, (fine.shape[axis] - 1) * more + 1)
        low = np.minimum(at_.astype(int), fine.shape[axis] - 2)
        part = (at_ - low).reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
        fine, normal = (np.take(g, low, axis) * (1.0 - part) + np.take(g, low + 1, axis) * part for g in (fine, normal))
    many = np.arange(fine.shape[0] * fine.shape[1]).reshape(fine.shape[:2])
    flat, looks_ = fine.reshape(-1, 3), unit(normal.reshape(-1, 3))
    all_ = faces_of(many, flat, looks_)
    normals = np.concatenate([looks_, -looks_])
    piece.high = (np.concatenate([flat, flat - looks_ * thick]), np.concatenate([all_, all_[:, ::-1] + len(flat)]), normals, normals)
    piece.sides = 0.020  # its flat triangles lie up to 15 mm off this surface, farther than its lining
    return piece


def turned(name: str, loops, region: str, paint: str, first=None, last=None, bones=None, detail: float = 1.0) -> Piece:
    """A closed thing from loops of places (n, around, 3), from its one end to its other, as hats and bags are: first and last close its
    ends (None: the loop's own middle). Thin edges and flat sides stay clean, which carved() and its thinning cannot keep."""
    loops = np.asarray(loops, dtype=float)
    n, k = loops.shape[:2]
    points = np.concatenate([loops.reshape(-1, 3), [loops[0].mean(0) if first is None else first], [loops[-1].mean(0) if last is None else last]])
    i = np.arange(n * k).reshape(n, k)
    j = np.roll(i, -1, 1)
    a, b, c, d = i[:-1].ravel(), j[:-1].ravel(), j[1:].ravel(), i[1:].ravel()
    end = lambda at, x, y: np.stack([np.full(k, at), x, y], 1)
    faces = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1), end(n * k, j[0], i[0]), end(n * k + 1, i[-1], j[-1])])
    q = points[faces] - points.mean(0)
    if (np.cross(q[:, 0], q[:, 1]) * q[:, 2]).sum() < 0.0:
        faces = faces[:, ::-1]
    return Piece(name, points, faces, None, region, bones, detail, paint)


def slab(name: str, half: tuple, corner: float, soft: float, region: str, paint: str = "bag", around: int = 24, full: float = 0.0, back: bool = True, seam: bool = True, lid: bool = False) -> Piece:
    """A flat thing with round corners and soft edges (a bag, its flap, its pocket) round its own middle, its face at +x. half: half its depth (x),
    width (y) and height (z); corner: how round its outline is; soft: how round its edges are; full: how far its face bulges; back: whether
    it has another side (lid: a flat one); seam: sewn all round its face."""
    hx, hy, hz = half
    count = around // 4
    a = (np.arange(count) + 0.5) / count * 0.5 * math.pi
    turn = np.concatenate([a, a + 0.5 * math.pi, a + math.pi, a + 1.5 * math.pi])
    out = np.stack([np.cos(turn), np.sin(turn)], -1)
    side = np.sign(out)

    def loop(x: float, inset: float) -> np.ndarray:
        r = max(corner - inset, 0.10 * corner)
        q = side * np.maximum(np.array([hy, hz]) - inset - r, 0.0) + out * r
        return np.stack([np.full(len(q), x), q[:, 0], q[:, 1]], -1)
    s = math.sqrt(0.5)
    rows = [(-hx, soft, -1.0), (-hx + soft * (1.0 - s), soft * (1.0 - s), -s), (-hx + soft, 0.0, 0.0)] if back else [(-hx, 0.0, 0.0)]
    rows += [(hx - soft, 0.0, 0.0), (hx - soft * (1.0 - s), soft * (1.0 - s), s), (hx, soft, 1.0)]
    if seam or full:
        rows.append((hx + 0.45 * full, soft + 0.016, 1.0))
    piece = turned(name, [loop(x, inset) for x, inset, _tip in rows], region, paint, (-hx, 0.0, 0.0), (hx + full, 0.0, 0.0))
    k = len(turn)
    tip = np.repeat([t for _x, _i, t in rows], k)
    flat = np.tile(out, (len(rows), 1)) * np.sqrt(1.0 - tip ** 2)[:, None]
    piece.normals = np.concatenate([np.stack([tip, flat[:, 0], flat[:, 1]], -1), [[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0]]])
    piece.extra["stitch"] = np.concatenate([np.repeat([inset - soft - 0.0080 if tip_ > 0.99 else -0.05 for _x, inset, tip_ in rows], k), [-0.05, min(hy, hz) - soft - 0.0080 if seam else -0.05]])
    if not seam:
        piece.extra["stitch"][:] = 1.0
    if not (back or lid):  # nobody sees the side it lies on
        piece.faces = piece.faces[(piece.faces != len(rows) * k).all(1)]
    return piece


def set_down(pieces: list, middle: np.ndarray, axes: np.ndarray) -> list:
    """Pieces made round their own middle, turned (axes: their x, y, z as columns) and set down at `middle`."""
    for piece in pieces:
        piece.points, piece.normals = middle + piece.points @ axes.T, piece.normals @ axes.T
        if hasattr(piece, "high"):
            points, faces, n, m = piece.high
            piece.high = (middle + points @ axes.T, faces, n @ axes.T, m @ axes.T)
    return pieces


def scarf(top: "Top", tails: tuple = ((0.050, 0.86),), fat: float = 1.0, region: str = "extra", wide: float = 0.034, choice: str = "scarf", high: float = 0.0, triangles: int = 840, turns: float = 7.0, over: Piece | None = None) -> list:
    """A thick scarf wound round the neck, its ends hanging down in front: tails: (how far to the side, how far down) of each. over: a
    blouse's collar that it hides."""
    from scipy.spatial import cKDTree
    hidden = cKDTree(over.high[0]) if over is not None else None
    def field(p: np.ndarray) -> np.ndarray:
        ring = [vec(0.0, 0.082, 1.196), vec(0.058, 0.060, 1.206), vec(0.088, 0.000, 1.226), vec(0.070, -0.058, 1.240), vec(0.0, -0.082, 1.246)]
        q = both(p) - vec(0, 0, high)
        a = np.arctan2(p[:, 0], p[:, 1])
        d = chain(q, ring, [0.031 * fat, 0.030 * fat, 0.0285 * fat, 0.030 * fat, 0.031 * fat], 0.014)
        turn = [vec(-0.082, -0.020, 1.262), vec(-0.062, 0.052, 1.236), vec(0.004, 0.092, 1.214), vec(0.066, 0.062, 1.232), vec(0.086, -0.012, 1.262)]
        d = join(d, chain(p - vec(0, 0, high), turn, [0.016 * fat, 0.023 * fat, 0.025 * fat, 0.022 * fat, 0.015 * fat], 0.010), 0.007)
        if hidden is not None:
            d = join(d, np.minimum(hidden.query(p, distance_upper_bound=0.05)[0], 0.05) - 0.0100, 0.022)
        return d - 0.0030 * np.cos(a * turns + p[:, 2] * 95.0) - 0.0016 * np.cos(a * turns * 2.3 - p[:, 2] * 140.0)
    least, most = np.array([-0.16, -0.15, 1.14 + high]), np.array([0.16, 0.16, 1.32 + high])
    if over is not None:
        least, most = np.minimum(least, over.high[0].min(0) - 0.022), np.maximum(most, over.high[0].max(0) + 0.022)
    wrap = carved("scarf", field, least, most, 0.0052, triangles, region, "scarf", held)
    out = [wrap]
    for i, (x, low) in enumerate(tails):
        heights = np.linspace(1.196 + high * 0.5, low, 6)
        spots = [top.spot(x * (0.55 + 0.45 * k / 5.0), z) for k, z in enumerate(heights)]
        path = np.array([q + m * (0.020 if k else 0.030) + vec(0, 0.004 * (k % 2), 0) for k, (q, m) in enumerate(spots)])
        out.append(tongue("scarf_end", path, np.array([unit((m + vec(0, 0.4, 0))[None])[0] for _q, m in spots]), [wide * 0.72, wide * 0.92, wide, wide * 1.02, wide * 1.06, wide * 1.08], 0.0095 * fat, region, "scarf"))
    return chosen(out, choice) if choice else out


def draped(p: np.ndarray) -> dict:
    """What a shawl over both arms follows: softly from the neck outwards more of the arm, like a tent; its point behind stays with the back."""
    arm = ease((np.abs(p[:, 0]) - 0.095) / 0.095) * ease((p[:, 2] - 0.900) / 0.090)
    out, calm = skin_weights(p, np.ones(len(p))), skin_weights(p, np.zeros(len(p)))
    return {k: out.get(k, 0.0) * arm + calm.get(k, 0.0) * (1.0 - arm) for k in set(out) | set(calm)}


def shawl(top: "Top", front: float = 1.000, side: float = 1.020, back: float = 0.800, off: float = 0.0150, thick: float = 0.0100, region: str = "extra", scallop: tuple = (17.0, 0.0140), open_: tuple = ((1.215, 0.026), (1.12, 0.006), (1.06, 0.010), (0.98, 0.060)), triangles: int = 2300, choice: str = "", paint: str = "scarf") -> list:
    """A knitted shawl laid over both shoulders: it comes together before the chest, falls to a point behind, and its edge is scalloped.
    front, side, back: how far down it hangs there (heights)."""
    turn = lambda p: np.arctan2(p[:, 0], p[:, 1])

    def outer(p: np.ndarray, folds: float = 1.0) -> np.ndarray:
        _s, _r, _w, d = top.arm(p)
        a = turn(p)
        down = np.clip((1.22 - p[:, 2]) / 0.30, 0.0, 1.2)
        soft = join(top.trunk(p), d, 0.120) - off - 0.014 * down
        return soft - folds * 0.0060 * down * np.cos(a * 8.0 + 1.1 * np.sin(a * 2.0) + 0.5)

    def low(p: np.ndarray) -> np.ndarray:
        a = np.abs(turn(p)) / math.pi  # 0 in front, 1 behind
        edge = np.where(a < 0.5, front + (side - front) * ease(a / 0.5), side + (back - side) * np.clip((a - 0.5) / 0.5, 0.0, 1.0) ** 1.35)
        return p[:, 2] - edge - scallop[1] * np.abs(np.sin(turn(p) * scallop[0]))

    def neck(p: np.ndarray) -> np.ndarray:
        q = (p - NECK_MIDDLE) * vec(1.0, 1.0, 0.9)
        return sdf.length(q) - top.neck - 0.004
    gap = lambda p: np.where(p[:, 1] > 0.0, np.abs(p[:, 0]) - through(open_, p[:, 2]), 9.0)
    deep = max(r[2] + abs(r[3]) for r in top.rows) + 0.08
    piece = shell("shawl", outer, lambda p: outer(p, 0.0), [low, neck, gap], (-0.40, -deep, min(front, side, back) - 0.03), (0.40, deep, 1.33), thick, region, triangles, paint, 0.0050, 0.050, top.part, 0.45, draped,
                  lined=lambda p: p[:, 2] < 1.135)  # under a raised arm one looks up in it
    q, m = np.array([vec(0.0, 0.40, 1.108)]), vec(0.0, 1.0, 0.0)
    at = sdf.march(outer, q, -m[None], 0.40)[0]
    pin = wear.button(at + vec(0, 0.003, 0), vec(0.0, 1.0, 0.12), 0.0165, "fixed", "brass")
    out = [piece, pin]
    return chosen(out, choice) if choice else out


def towel(top: "Top", low: tuple = (0.860, 0.930), x: float = 0.082, wide: float = 0.047, region: str = "extra", choice: str = "") -> list:
    """A towel hung round the neck, both its ends broad before the chest. low: how far down each reaches (his right, his left)."""
    side = lambda s, z: [vec(s * x, 0.20, z), vec(s * x, 0.20, 0.5 * (z + 1.10)), vec(s * (x - 0.002), 0.20, 1.10), vec(s * (x - 0.004), 0.085, 1.210), vec(s * (x - 0.006), 0.010, 1.268)]
    path = side(1.0, low[0]) + [vec(0.050, -0.070, 1.262), vec(0.0, -0.092, 1.252), vec(-0.050, -0.070, 1.262)] + side(-1.0, low[1])[::-1]
    path = np.array([top.spot(q[0], q[2])[0] if q[1] == 0.20 else q for q in path])
    n = 41
    t = np.abs(np.linspace(-1.0, 1.0, n))
    out = [strap_over(top, list(path), wide * (0.62 + 0.38 * ease((t - 0.18) / 0.30)), 0.0085, region, "towel", n, 0.0035, 0, "scarf")]
    return chosen(out, choice) if choice else out


def satchel(top: "Top", cloth: Piece, side: float = -1.0, at: tuple = (0.150, 0.110, 0.790), big: float = 1.0, region: str = "extra", choice: str = "bag") -> list:
    """A shoulder bag before one hip, its strap across the chest. side: 1 on the right, -1 on the left."""
    middle = vec(*at)
    lean = math.radians(38.0)

    way = vec(side * math.sin(lean), math.cos(lean), 0.0)
    flap = slab("satchel", (0.0365 * big, 0.082 * big, 0.047 * big), 0.018 * big, 0.011 * big, region, "bag", 20)
    flap.points = flap.points + vec(0.0, 0.0, 0.017 * big)
    bag = [slab("satchel", (0.0320 * big, 0.078 * big, 0.060 * big), 0.022 * big, 0.014 * big, region, "bag", 20, seam=False), flap]
    set_down(bag, middle * vec(side, 1, 1), np.stack([way, vec(-way[1], way[0], 0.0), Z], -1))
    for piece in bag:
        piece.bones = {"hips": np.ones(len(piece.points))}
    pin = wear.button(middle * vec(side, 1, 1) + way * 0.0415 * big + vec(0, 0, -0.012 * big), way, 0.0098 * big, "fixed", "brass")
    pin.bones = {"hips": np.ones(len(pin.points))}
    path = [middle * vec(side, 1, 1) + vec(-side * 0.050, 0.010, 0.055) * big, vec(side * 0.055, 0.17, 0.985), vec(-side * 0.020, 0.15, 1.100), vec(-side * 0.086, 0.07, 1.225), vec(-side * 0.092, -0.03, 1.240), vec(-side * 0.050, -0.14, 1.120), vec(side * 0.050, -0.15, 0.960), vec(side * 0.150, -0.08, 0.850), middle * vec(side, 1, 1) + vec(side * 0.050, -0.030, 0.052) * big]
    strap = strap_over(top, path, 0.0125, 0.0062, region, "satchel_strap", 34)
    return chosen(bag + [pin, strap], choice)


def strap_over(top: "Top", path: list, half: float, thick: float, region: str, name: str = "strap", n: int = 26, off: float = 0.0045, ends=1, paint: str = "strap") -> Piece:
    """A thick strap laid over the top along `path`: each place is moved out to where the cloth is; `ends` places at both ends stay (or
    a pair: so many at the start, so many at the end)."""
    first, last = ends if isinstance(ends, tuple) else (ends, ends)
    from scipy.interpolate import CubicSpline
    path = np.array(path, dtype=float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    p = CubicSpline(s, path)(np.linspace(0, s[-1], n))
    calm = lambda q: top.outer(q, 0.35)
    on = (np.arange(n) >= first) & (np.arange(n)[::-1] >= last)
    normal = np.zeros((n, 3))
    for _ in range(3):
        for _k in range(5):
            m = sdf.gradient(calm, p, 0.006)
            p = np.where(on[:, None], p - m * (calm(p) - off - thick)[:, None], p)
        normal = sdf.gradient(calm, p, 0.012)
        p[1:-1] = np.where(on[1:-1, None], p[1:-1] * 0.4 + (p[:-2] + p[2:]) * 0.3, p[1:-1])
    p = np.where(on[:, None], p - normal * np.minimum(calm(p) - off - thick, 0.0)[:, None], p)
    normal[1:-1] = unit(normal[1:-1] * 0.5 + (normal[:-2] + normal[2:]) * 0.25)
    return tongue(name, p, normal, half, thick, region, paint, 8, n)


def backpack(top: "Top", cloth: Piece, big: float = 1.0, roll: float = 0.460, region: str = "extra", choice: str = "back") -> list:
    """A pack on the back with two straps in front; on top of it, across, a rolled blanket that stands out over both shoulders (roll: half as
    long as it is, m)."""
    axes = np.stack([-Y, X, Z], -1)  # its face looks back
    out = set_down([slab("backpack", (0.062 * big, 0.118 * big, 0.140 * big), 0.044 * big, 0.030 * big, region, "bag", 24, 0.006, False, False, lid=True)], vec(0.0, -0.198, 1.020), axes)
    out += set_down([slab("backpack", (0.026 * big, 0.082 * big, 0.060 * big), 0.022 * big, 0.012 * big, region, "bag", 20, 0.005, False)], vec(0.0, -0.198 - 0.066 * big, 1.020 - 0.060 * big), axes)
    out += set_down([slab("backpack", (0.070 * big, 0.124 * big, 0.056 * big), 0.032 * big, 0.022 * big, region, "bag", 20, 0.004, False, lid=True)], vec(0.0, -0.198 - 0.006 * big, 1.020 + 0.098 * big), axes)
    for piece in out:
        piece.bones = {"chest": np.full(len(piece.points), 0.6), "spine": np.full(len(piece.points), 0.4)}
    if roll:
        a = np.linspace(-1.0, 1.0, 9)
        fat = np.array([0.066, 0.080, 0.0745, 0.082, 0.076, 0.0825, 0.0745, 0.080, 0.066])
        blanket = stick("blanket", np.stack([a * roll * big, -0.224 - 0.012 * a * a, 1.262 - 0.030 * a * a], -1), list(fat), 10, "trim", "scarf")
        blanket.bones = {"chest": np.ones(len(blanket.points))}
        out.append(blanket)
        for s in (0.575, -0.575):  # where one sees them beside the shoulders
            a = np.linspace(0, 2 * math.pi, 9, endpoint=False) + 0.04
            tie = stick("pack_tie", np.stack([np.full(9, s * roll * big), -0.228 + np.cos(a) * 0.0815, 1.252 + np.sin(a) * 0.0815], -1), [0.0070] * 9, 4, region, "strap", closed=True)
            tie.bones = {"chest": np.ones(len(tie.points))}
            out.append(tie)
    carried(out, (0.0, -0.140, 1.100))
    for s in (1.0, -1.0):
        path = [vec(s * 0.082, -0.130, 1.190), vec(s * 0.092, -0.050, 1.250), vec(s * 0.094, 0.050, 1.210), vec(s * 0.098, 0.130, 1.090), vec(s * 0.120, 0.110, 0.980), vec(s * 0.150, 0.020, 0.915), vec(s * 0.120, -0.130, 0.905)]
        out.append(strap_over(top, path, 0.0155, 0.0075, region, "strap", 13))
    return chosen(out, choice)


def fitted(pieces: list, person) -> None:
    """Bigger boots and hands, gloves and a stronger neck, for whoever has them (Person.shoe_big, hand_big, gloves, throat), and the
    dark soles of boots (Person.sole)."""
    from folk_body import HAND, shoe_axes
    foot = ("shoe", "sole", "under", "cap", "lace", "bow", "tie", "stripe", "roll", "shoe_strap")
    at, turn = shoe_axes()
    for piece in pieces:
        name = piece.name.split(".")[0].rstrip("0123456789")
        s = np.array([-1.0 if piece.name.endswith(".L") else 1.0, 1.0, 1.0])
        if name in foot and person.shoe_big != 1.0 and piece.points[:, 2].max() < 0.45:
            k = person.shoe_big
            q = (piece.points * s - at) @ turn
            q = (q - vec(0.003, 0.010, 0.0)) * vec(k, 1.0 + (k - 1.0) * 0.75, 1.0 + (k - 1.0) * 0.45) + vec(0.003, 0.010, 0.0)
            piece.points = (q @ turn.T + at) * s
        if name == "ankle" and person.shoe_big != 1.0:  # the sock in a bigger shoe: as wide as its opening, as it was further up
            z = piece.points[:, 2]
            k = 1.0 + (person.shoe_big - 1.0) * (1.0 - ease((z - z.min() - 0.018) / 0.040))
            q = (piece.points * s - at) @ turn
            q[:, :2] = (q[:, :2] - np.array([0.003, 0.010])) * k[:, None] + np.array([0.003, 0.010])
            piece.points = (q @ turn.T + at) * s
        if name in ("sole", "under") and person.sole and piece.points[:, 2].max() < 0.45:
            piece.region = person.sole
        if name == "button" and person.hands and len(piece.points) == 55:
            flat_button(piece)
        if name in ("neck", "head") and (person.one_neck or person.hands):
            one_neck(piece, person)
        if name == "neck" and person.throat:  # it widens towards the shoulders instead of standing in the collar like a pipe
            low = ease((1.268 - piece.points[:, 2]) / 0.060)
            behind = (piece.points[:, 1] < -0.008) * ease((1.236 - piece.points[:, 2]) / 0.034)  # its foot stays under the shirt when the head nods
            piece.points = (piece.points - vec(0, -0.008, 0)) * np.stack([1.0 + person.throat * low, (1.0 + 0.55 * person.throat * low) * (1.0 - 0.34 * behind), np.ones(len(low))], -1) + vec(0, -0.008, 0)
        if name == "neck" and person.hands:  # its foot ends inside the collar: spread over the shoulders, a broad build pushes it through the shirt
            off = (piece.points - vec(0, -0.008, 0)) * vec(1.0, 1.0, 0.0)
            wide = np.maximum(np.linalg.norm(off, axis=1), 1e-6)
            low = ease((1.236 - piece.points[:, 2]) / 0.012)
            piece.points = piece.points - off * (low * (1.0 - np.minimum(1.0, 0.074 / wide)))[:, None]
        if name == "hand":
            if person.hand_big != 1.0:
                q = (piece.points * s - F.wrist) @ HAND
                grow = 1.0 + (person.hand_big - 1.0) * ease((0.004 - q[:, 2]) / 0.030)
                piece.points = ((q * grow[:, None]) @ HAND.T + F.wrist) * s
            if person.gloves:
                piece.region, piece.paint = person.gloves, "glove"


def flat_button(piece: Piece) -> None:
    """A round button has a round place in the picture: unrolled like a tube it would be a strip two dots wide, and take its neighbours' colour."""
    k = 11
    turn = np.linspace(0, 2 * math.pi, k)
    r = float(np.linalg.norm(piece.points[: k - 1] - piece.points[: k - 1].mean(0), axis=1).mean())
    piece.uv = np.concatenate([np.stack([np.cos(turn), np.sin(turn)], -1) * r * wide for wide in (1.55, 1.25, 0.95, 0.75, 0.0)])


def one_neck(piece: Piece, person) -> None:
    """Head and neck are two pieces, and the light would break in a hard line where they meet: from the jaw's fold down both are lit as one
    round column (Person.one_neck; folk_finish.one_neck paints them so)."""
    q = person.in_head(piece.points)
    off = (q - vec(0.0, -0.012, 0.0)) * vec(1, 1, 0)
    wide = np.linalg.norm(off, axis=1)
    much = ease((-0.112 - q[:, 2]) / 0.016) * (1.0 - ease((wide - 0.050) / 0.012)) if piece.name.startswith("head") else 1.0 - ease((-0.168 - q[:, 2]) / 0.030)
    piece.normals = unit(piece.normals * (1.0 - much)[:, None] + (unit(off) + vec(0, 0, 0.06)) * much[:, None])


def gauntlet(tall: float = 0.075, wide: float = 1.0, region: str = "extra", thick: float = 0.0085, flare: float = 0.016) -> list:
    """A thick glove's cuff over the wrist; flare: how much wider (m) it opens on its way up the arm."""
    way = F.hand_way
    u = unit((Y - way * (Y @ way))[None])[0]
    v = np.cross(way, u)
    a = np.linspace(0, 2 * math.pi, 24, endpoint=False)
    loop = F.wrist - way * tall * 0.30 + (np.cos(a) * 0.036 * wide)[:, None] * u + (np.sin(a) * 0.036 * wide)[:, None] * v
    one = band("cuff.R", loop, -way, tall, thick, region, 20, "rolled", flare * wide, turned_in=0.026, shut=0.020)
    end = one.points[:21] - loop.mean(0)  # its first row, towards the hand, closes round the glove
    along = (end @ way)[:, None] * way
    one.points[:21] = loop.mean(0) + along + unit(end - along) * 0.021
    one.normals[:21] = way
    return [one, one.mirrored("cuff.L")]


def border(top: Top, on: Piece, wide: float = 0.017, thick: float = 0.0100, region: str = "trim", low: float | None = None, paint: str = "strap_knit", n: int = 60, name: str = "edge", neck: float = 1.0) -> Piece:
    """A thick band along both open fronts and round the neck, up from the hem on one side and down to it on the other."""
    import folk_wardrobe as robe
    low = top.hem + 0.006 if low is None else low
    down = np.linspace(1.185, low, 9)
    right = [vec(float(through(top.front, np.array([z]))[0]) + wide * 0.62, 0.20, z) for z in down]
    ring = [q for q, a in zip(top.collar_line(20, wide * 0.30 * neck), np.linspace(0, 2 * math.pi, 20, endpoint=False)) if math.cos(a) < 0.72]
    left = [q * vec(-1.0, 1.0, 1.0) for q in right[::-1]]
    path = np.array(right[::-1] + ring + left[::-1])
    for i in range(len(path)):  # on to the front itself, not to what is nearest from afar
        if path[i, 1] == 0.20:
            path[i] = top.spot(path[i, 0], path[i, 2])[0]
    band_ = robe.strap(on, list(path), wide, region, thick, name, paint, n)
    x, y, z = band_.points[band_.faces].mean(1).T
    return backed(band_, (z < low + 0.110) | (y > 0.0) & (np.abs(x) < through(top.front, z) + 0.004))  # where it stands over the edge


def backed(piece: Piece, seen: np.ndarray) -> Piece:
    """The piece with an inside too, at those of its triangles that are `seen` from there."""
    used, at = np.unique(piece.faces[seen], return_inverse=True)
    n = len(piece.points)
    both_ = Piece(piece.name, np.concatenate([piece.points, piece.points[used]]), np.concatenate([piece.faces, at.reshape(-1, 3)[:, ::-1] + n]),
                  np.concatenate([piece.normals, -piece.normals[used]]), piece.region, None, piece.detail, piece.paint)
    both_.bones = {k: np.concatenate([w, w[used]]) for k, w in piece.bones.items()}
    both_.extra = {k: np.concatenate([w, w[used]]) for k, w in piece.extra.items()}
    return both_


def slouch_socks(top: float, rolls: int = 3, region: str = "socks", tall: float = 0.030, thick: float = 0.0075, wide: float = 0.0) -> list:
    """Thick socks that have slipped down in rolls over the shoe."""
    out = []
    for k in range(rolls):
        z = top - k * tall * 0.80
        t = (z - F.ankle[2]) / (F.knee[2] - F.ankle[2])
        at = F.ankle + (F.knee - F.ankle) * t
        r = 0.0335 + 0.020 * np.clip(t, 0.0, 1.0) + wide + 0.0012 * (k % 2)
        a = np.linspace(0, 2 * math.pi, 18, endpoint=False)
        loop = np.stack([at[0] + np.sin(a) * r, at[1] - 0.004 * np.clip(t * 3.0, 0, 1) + np.cos(a) * r * 1.04, np.full(18, z)], -1)
        sock = band("sock.R", loop, -Z if k else Z, tall, thick, region, 18, "rib")  # the highest turned in at its top: one looks down on it
        out += [sock, sock.mirrored("sock.L")]
    return out
