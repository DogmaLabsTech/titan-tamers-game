"""The shopkeeper's own face (folk_leaders.py, build_folk.py): a jaw that turns under the ear, a round chin, calm narrow eyes with a fold
over them, a straight nose with a round tip, full lips, straight brows of single hairs, and the paint of his skin.

The mesh is folk_head.py's; only its shape is his own. What the mesh is too coarse for (the lips' edge, the wings of the nose, the lids'
fold) is taken from the same shape spot by spot and goes into the normal texture. Measured from the head's middle, as folk_head.py.
"""

import math

import numpy as np

import folk_head as heads
import folk_keeper_body as own_body
import folk_sdf as sdf
from folk_head import Face
from folk_mesh import Piece, smooth_normals
from folk_sdf import bump, capsule, chain, cut, ease, ellipsoid, join, unit, vec

FOLD = ((0.0236, -0.0440), (0.0300, -0.0560), (0.0378, -0.0690), (0.0418, -0.0830))
"""The soft fold from the nose's wing past the mouth's corner (across, up)."""


NOSE_SIDE = ((0.0130, 0.0080), (0.0118, -0.0060), (0.0136, -0.0240), (0.0178, -0.0370))
"""Down the side of the nose, from the inner eye to the wing."""
WING = ((0.0176, -0.0370), (0.0236, -0.0420), (0.0248, -0.0500), (0.0200, -0.0560))
"""The groove round the nose's wing."""


def soft(a: float, b: float, v):
    return ease((v - a) / (b - a))


def by_line(x: np.ndarray, z: np.ndarray, path, wide: float) -> np.ndarray:
    """1 along a drawn line, softly less beside it (`wide` metres) and towards its ends."""
    q, pts = np.stack([x, z], -1), np.array(path, dtype=float)
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    best, along = np.full(len(q), 9.0), np.zeros(len(q))
    for a, b, l in zip(pts, pts[1:], long):
        ab = b - a
        t = np.clip(((q - a) @ ab) / (ab @ ab), 0.0, 1.0)
        d = np.linalg.norm(q - a - t[:, None] * ab, axis=1)
        near = d < best
        best, along = np.where(near, d, best), np.where(near, (l + t * np.linalg.norm(ab)) / long[-1], along)
    return np.exp(-((best / wide) ** 2)) * np.sqrt(np.clip(np.sin(np.clip(along, 0.02, 0.98) * math.pi), 0.0, 1.0))


class KeeperFace(Face):
    """His face; the measures that Face knows are read as there, the rest is drawn here."""

    def __init__(self, **own) -> None:
        self.stands = None  # Person.placed: where a point of the head stands
        super().__init__(**own)

    def __getstate__(self) -> dict:  # kept with the hair (build_folk.build), without the person
        return {k: v for k, v in self.__dict__.items() if k != "stands"}

    # ------------------------------------------------ the shape

    def skull(self, p: np.ndarray) -> np.ndarray:
        q = own_body.both(p)
        d = ellipsoid(q, (0.0, -0.0140, 0.0300), (0.1010, 0.1160, 0.1060))
        d = join(d, ellipsoid(q, (0.0, 0.0140, -0.0300), (0.0880, 0.0850, 0.0860)), 0.040)
        d = join(d, ellipsoid(q, (0.0, 0.0570, -0.1130), (0.0330, 0.0290, 0.0250)), 0.040)  # the chin, broad and round
        d = join(d, chain(q, [vec(0.0620, -0.0100, -0.0560), vec(0.0545, 0.0050, -0.0790), vec(0.0280, 0.0470, -0.1070)], [0.0165, 0.0180, 0.0195], 0.034), 0.030)  # the jaw, turning under the ear
        return join(d, ellipsoid(q, (0.0470, 0.0590, -0.0500), (0.0340, 0.0325, 0.0300)), 0.030)  # the cheek

    def neck(self, p: np.ndarray) -> np.ndarray:
        """The neck's column under the head: the very surface folk_keeper_body.neck goes on with."""
        s = self.stands(p)
        return np.maximum(own_body.throat_field(s), s[:, 2] - 1.3600) / 1.045

    def field(self, p: np.ndarray) -> np.ndarray:
        """The head as build_head looks for it from outside: it ends under its last loop, or its lowest points would land on the shoulders."""
        d = self.form(p)
        return np.maximum(d, self.neck_at - 0.0030 - p[:, 2]) if self.stands is not None else d

    def form(self, p: np.ndarray) -> np.ndarray:
        """Head and neck as one shape."""
        q = own_body.both(p)
        x, y, z = q[:, 0], q[:, 1], q[:, 2]
        front = ease((y - 0.05) / 0.03)
        ex, ez = self.eye
        d = self.skull(p)
        d = cut(d, ellipsoid(q, (ex - 0.0010, 0.1230, ez + 0.0010), (0.0300, 0.0230, 0.0205)), 0.028)  # the eye's hollow
        d = join(d, ellipsoid(q, (0.0320, 0.0875, ez + 0.0325), (0.0360, 0.0125, 0.0090)), 0.024)  # the brow's ridge, straight
        # The lids lie over the ball.
        lid = sdf.length(q - vec(ex, self.ball_at, ez)) - (self.ball + 0.0014)
        d = join(d, np.maximum(lid, np.abs(z - ez) - 0.0280), 0.009)
        d = join(d, ellipsoid(q, (0.0600, 0.0490, -0.0120), (0.0290, 0.0335, 0.0310)), 0.022)  # the temple, or the ball's side would stand out of it
        u = (x - ex) / self.eye_wide
        top, low = self.lids(np.clip(u, -1.0, 1.0))
        over = np.exp(-((np.maximum(np.abs(u) - 0.55, 0.0) / 0.42) ** 2))
        d = d + 0.0016 * over * np.exp(-(((z - ez - top - 0.0050 - 0.0010 * u) / 0.0015) ** 2)) * front  # the fold over the upper lid
        d = d - 0.0008 * over * np.exp(-(((z - ez - low + 0.0050) / 0.0034) ** 2)) * front  # a little fullness under the lower one
        # The nose: one long straight line from between the brows to a full round tip, an underside that rises a little towards it, wings
        # that wrap round behind the tip.
        d = join(d, capsule(q, (0.0, 0.0890, 0.0140), (0.0, 0.1100, -0.0370), 0.0062, 0.0092), 0.014)
        d = join(d, ellipsoid(q, (0.0, 0.1092, -0.0452), (0.0144, 0.0164, 0.0124)), 0.012)
        d = join(d, capsule(q, (0.0, 0.0940, -0.0540), (0.0, 0.1080, -0.0512), 0.0054, 0.0060), 0.009)
        d = join(d, ellipsoid(q, (0.0160, 0.0975, -0.0468), (0.0076, 0.0118, 0.0088)), 0.0062)
        d = cut(d, ellipsoid(q, (0.0084, 0.1010, -0.0572), (0.0042, 0.0072, 0.0036)), 0.0040)
        # The mouth: a soft muzzle, the lips, the hollow under them, the corners tucked into the cheek.
        mz, w = self.mouth_at, self.mouth_wide
        d = join(d, ellipsoid(q, (0.0, 0.0750, mz + 0.0010), (0.0330, 0.0235, 0.0220)), 0.022)
        d = d - self.lips_out(x, z) * front
        d = d + 0.0021 * bump(q, (0.0, 0.0985, mz - 0.0160), (0.0150, 0.03, 0.0046))
        d = d + 0.0007 * bump(q, (0.0, 0.1000, mz + 0.0135), (0.0036, 0.03, 0.0062))
        d = d + 0.0030 * bump(q, (w + 0.0030, 0.0880, mz + self.smile), (0.0046, 0.03, 0.0046))
        # The fold beside nose and mouth, the cheek full over it.
        d = d + 0.0021 * by_line(x, z, FOLD, 0.0052) * front
        d = d - 0.0014 * by_line(x, z, [(a + 0.0085, b + 0.0035) for a, b in FOLD[:3]], 0.0075) * front
        if self.stands is None:
            return d
        d = cut(d, ellipsoid(q, (0.0, 0.0360, -0.1490), (0.0640, 0.0230, 0.0190)), 0.012)  # the chin's underside rises to the throat
        return join(d, self.neck(p), 0.018)

    def lips_edge(self, u: np.ndarray) -> tuple:
        """How far the lips reach over and under the line between them, at u across (-1 to 1): a cupid's bow, a fuller lower lip."""
        a = np.minimum(np.abs(u), 1.0)
        over = 0.0080 * (1.0 - a ** 1.6) ** 0.85 * (1.0 + 0.14 * np.exp(-(((a - 0.24) / 0.15) ** 2)) - 0.20 * np.exp(-((a / 0.10) ** 2)))
        under = 0.0092 * (1.0 - a ** 2.3) ** 0.90
        return over, under

    def lips_out(self, x: np.ndarray, z: np.ndarray) -> np.ndarray:
        u = x / self.mouth_wide
        over, under = self.lips_edge(u)
        dz = z - self.mouth_at - self.smile * u * u
        inside = 1.0 - soft(0.86, 1.02, np.abs(u))
        t = np.clip(dz / np.maximum(over, 1e-4), 0.0, 1.6)
        k = np.clip(-dz / np.maximum(under, 1e-4), 0.0, 1.6)
        upper = (0.0006 + 0.0023 * ease(t / 0.55)) * (1.0 - soft(0.72, 1.22, t)) * (dz >= 0.0)
        lower = (0.0006 + 0.0032 * np.sin(np.clip(k / 1.05, 0.0, 1.0) * math.pi) ** 1.3) * (1.0 - soft(0.90, 1.20, k)) * (dz < 0.0)
        # Thinner lips stand out less: too steep beside the corners, the lower one would fold over the upper when the head is laid flat.
        upper, lower = upper * (over / 0.0080) ** 0.8, lower * (under / 0.0092) ** 0.8
        return (upper + lower) * inside * np.sqrt(np.clip(1.0 - u * u, 0.0, 1.0)) ** 0.5

    def out(self, p: np.ndarray, h: float = 0.0006) -> np.ndarray:
        """Which way the skin faces as he stands, spot by spot."""
        n = sdf.gradient(self.form, p, h)
        a, b = self.stands(p + vec(0.0, 0.0, 0.0005)), self.stands(p - vec(0.0, 0.0, 0.0005))
        across = (self.stands(p + vec(0.0005, 0.0, 0.0)) - self.stands(p - vec(0.0005, 0.0, 0.0)))[:, 0] / 0.001
        return unit(n / np.stack([across, np.full(len(p), 1.045), (a - b)[:, 2] / 0.001], -1))

    def lit(self, p: np.ndarray, n: np.ndarray) -> np.ndarray:
        """The chin's underside takes the light as the throat below it does, or the toon light's edge would run in teeth along the fold."""
        much = soft(-0.1060, -0.1240, p[:, 2])[:, None]
        out = unit(p * vec(1.0, 1.0, 0.0) + vec(0.0, 0.0140, 0.0))
        down = np.clip((-n[:, 2:] - 0.25) / 0.75, 0.0, 1.0)
        flat = np.stack([n[:, 0], n[:, 1], np.maximum(n[:, 2], -0.25)], -1) + out * 1.6 * down
        return unit(n * (1.0 - much) + unit(flat) * much)

    # ------------------------------------------------ the eye's opening

    def lids(self, u: np.ndarray) -> tuple:
        lean = self.eye_tilt * u
        a = np.abs(u)
        top = self.eye_up * np.maximum(0.0, 1.0 - a ** 2.5) ** 0.70 * (1.0 - 0.05 * u) + lean
        low = -self.eye_low * np.maximum(0.0, 1.0 - a ** 2.1) ** 0.80 * (1.0 + 0.10 * u) + lean
        return top, low

    # ------------------------------------------------ what build_head asks of him

    def neck_ring(self, theta: np.ndarray) -> np.ndarray:
        """The head's last loop, on the neck's own skin."""
        way = np.stack([np.sin(theta), np.cos(theta), 0.0 * theta], -1)
        return sdf.march(self.neck, vec(0.0, -0.0230, self.neck_at) + way * 0.15, -way, 0.149)

    def slimmer(self, hollow: np.ndarray) -> np.ndarray:
        rows = hollow.reshape(5, -1, 3).copy()  # as folk_head.mouth_inside lays them
        u = np.abs(rows[0, :, 0]) / self.mouth_wide
        middle = rows[:, :, 2].mean(0)
        rows[:, :, 2] = middle + (rows[:, :, 2] - middle) * (1.0 - 0.78 * soft(0.55, 1.05, u))
        rows[:, :, 1] -= 0.0050 * soft(0.70, 1.05, u)
        return rows.reshape(-1, 3)

    def finished(self, pieces: list) -> list:
        """The brows are hairs, and the skin they grow on goes with them."""
        head = pieces[0]
        # Its shadow falls on the neck: a round one, close under the jaw, or a streak of light runs along there. In the face it stays slim,
        # and the nose throws none on itself.
        nose = np.exp(-((head.points[:, 0] / 0.026) ** 2 + ((head.points[:, 2] + 0.0350) / 0.034) ** 2)) * soft(0.080, 0.096, head.points[:, 1])
        head.throws, head.slimmer = 0.30, 0.0130 + 0.0130 * nose - 0.0120 * soft(-0.0940, -0.1110, head.points[:, 2])
        for name in ("talk", "smile", "blink"):
            head.shapes[name] = head.shapes[name] + brow_lift(self, head.points, name)
        for i, p in enumerate(pieces):
            if p.name == "hollow":  # lower towards its sides, or it would come through the cheeks when the mouth opens
                p.points, p.shapes = self.slimmer(p.points), {k: self.slimmer(v) for k, v in p.shapes.items()}
            if p.name.startswith("eye"):  # what the lids always hide goes
                at = p.extra["ball"][p.faces].mean(1)
                seen = (np.abs(at[:, 0]) < self.eye_wide + 0.0045) & (np.abs(at[:, 1]) < max(self.eye_up, self.eye_low) + 0.0060)
                pieces[i] = own_body.only(p, seen)
        self.close_lips(head, pieces[1])
        return [p for p in pieces if not p.name.startswith("brow")] + brow_hairs(self)

    def close_lips(self, head: Piece, rim: Piece) -> None:
        """Shut lips touch: the upper lies a hair's breadth over the lower, and the edges that run in from them turn away from the
        opening, or the dark behind them shows as a dotted line."""
        by = np.zeros((len(head.points), 3))
        for i, (what, ring, k, _side) in enumerate(head.tags):
            if what == "mouth" and ring == 0 and k % (heads.MOUTH_N // 2):
                by[i] = (0.0, 0.0003, -0.00028) if k < heads.MOUTH_N // 2 else (0.0, -0.0004, 0.00024)
        inner = by[rim.source]
        inner[rim.inner > 0] += np.sign(inner[rim.inner > 0][:, 1:2]) * vec(0.0, 0.0, 0.0022)
        for piece, much in ((head, by), (rim, inner)):
            piece.points = piece.points + much
            for name in ("smile", "blink"):
                piece.shapes[name] = piece.shapes[name] + much


# ---------------------------------------------------------------- the brows

BROW = ((0.0130, 0.0305, 0.0026), (0.0200, 0.0318, 0.0040), (0.0320, 0.0328, 0.0042), (0.0440, 0.0332, 0.0037), (0.0540, 0.0318, 0.0026), (0.0630, 0.0280, 0.0010))
"""His brows: across, up from the eye's middle, half as thick."""


def brow_at(face: Face, x: np.ndarray) -> tuple:
    """Their middle line and half their thickness at x across."""
    from scipy.interpolate import PchipInterpolator
    b = np.array(BROW)
    x = np.clip(x, b[0, 0], b[-1, 0])
    return face.eye[1] + face.brow_at + PchipInterpolator(b[:, 0], b[:, 1])(x), PchipInterpolator(b[:, 0], b[:, 2])(x) * face.brow_thick


def brow_lift(face: Face, p: np.ndarray, name: str) -> np.ndarray:
    """How far the brows go up when he talks and smiles, and down when he blinks."""
    x = np.abs(p[:, 0])
    z, _ = brow_at(face, x)
    much = np.exp(-(((p[:, 2] - z) / 0.0110) ** 2)) * soft(0.004, 0.016, x) * (1.0 - soft(0.062, 0.078, x)) * soft(0.03, 0.06, p[:, 1])
    return much[:, None] * vec(0.0, 0.0, {"talk": 0.0024, "smile": 0.0016, "blink": -0.0009}[name])


def brow_hairs(face: Face, count: int = 21, seed: int = 5) -> list:
    """The hairs that stand off the painted brow: short tapered blades that run outwards, over each other."""
    dice = np.random.default_rng(seed)
    t = (np.arange(count) + dice.uniform(0.2, 0.8, count)) / count
    x = BROW[0][0] + (BROW[-1][0] - BROW[0][0]) * 0.90 * t
    z, half = brow_at(face, x)
    row = np.array([(-0.45, 0.40, -0.05)[i % 3] for i in range(count)]) + dice.normal(0.0, 0.10, count)
    foot = face.on_front(x, z + row * half)
    n = sdf.gradient(face.field, foot)
    points, faces, along = [], [], []
    for i in range(count):
        rise = np.interp(t[i], [0.0, 0.15, 0.5, 1.0], [48.0, 28.0, 8.0, -26.0]) - 14.0 * row[i] + dice.normal(0.0, 4.0)
        run = vec(math.cos(math.radians(rise)), 0.0, math.sin(math.radians(rise)))
        run = unit((run - n[i] * (run @ n[i]) + n[i] * 0.10)[None])[0]
        long, wide = dice.uniform(0.0095, 0.0125) * (1.0 - 0.25 * t[i]), dice.uniform(0.0013, 0.0018) * (1.0 - 0.35 * t[i])
        across = unit(np.cross(run, n[i])[None])[0]
        base = len(points)
        start = foot[i] - run * long * 0.30 - n[i] * 0.0006
        for k, w in ((0.0, 0.55), (0.45, 1.0)):
            at = start + run * long * k + n[i] * 0.0010 * math.sin(k * math.pi)
            points += [at - across * wide * w, at + n[i] * wide * 0.65 * w, at + across * wide * w]
            along += [k] * 3
        end = face.on_front(np.array([start[0] + run[0] * long]), np.array([start[2] + run[2] * long]))[0] + n[i] * 0.0004
        points.append(end)
        along.append(1.0)
        for j in range(2):
            faces += [(base + j, base + j + 1, base + j + 3), (base + j + 1, base + j + 4, base + j + 3), (base + 3 + j, base + 4 + j, base + 6)]
    points, faces = np.array(points), np.array(faces)
    way = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    turned = (way * n[faces[:, 0] // 7]).sum(1) < 0.0
    faces[turned] = faces[turned][:, ::-1]
    piece = Piece("brow.R", points, faces, unit(np.repeat(n, 7, 0) + 0.35 * smooth_normals(points, faces)), "brow", None, 1.6, "whisker")
    piece.uv = np.stack([np.tile([0.0, 0.0015, 0.003, 0.0, 0.0015, 0.003, 0.0015], count), np.tile([0, 0, 0, 0.004, 0.004, 0.004, 0.009], count)], -1)
    piece.extra["along"] = np.array(along)
    piece.shapes = {name: piece.points + brow_lift(face, piece.points, name) for name in ("talk", "smile", "blink")}
    return [piece, piece.mirrored("brow.L")]


# ---------------------------------------------------------------- the skin's paint

RED = vec(1.00, 0.53, 0.59)
DEEP = vec(0.66, 0.46, 0.46)
HOLLOW = vec(0.70, 0.52, 0.53)
"""What his skin turns to where blood shows, and in a deep fold."""


def hollows(face: KeeperFace, p: np.ndarray, h: float = 0.0034) -> np.ndarray:
    """Where the face folds in (above 0) and where it stands out (below 0), about -1 to 1."""
    total = -6.0 * face.form(p)
    for i in range(3):
        step = np.zeros(3)
        step[i] = h
        total += face.form(p + step) + face.form(p - step)
    return np.clip(-total / (h * h) / 260.0, -1.0, 1.0)


def skin(s) -> np.ndarray:
    """Warm tan, painted: red on cheeks, nose and ears, darker round the eyes and under the jaw, light on what stands out. One paint for
    head and neck, so that no line shows where they meet."""
    import folk_hair
    from folk_paint import brushed, noise, shade, spot, whiskered
    face, name = s.person.face, s.piece.name.split(".")[0]
    p = s.head
    x, z = np.abs(p[:, 0]), p[:, 2]
    front = soft(0.02, 0.05, p[:, 1])
    c = np.ones((len(s), 3)) * brushed(s, 0.045, 0.022)[:, None]
    c = c * (1.0 + noise(p, 0.030, 61)[:, None] * vec(0.012, -0.010, -0.022) + noise(p, 0.012, 62)[:, None] * vec(0.004, -0.008, -0.012))
    shut = 1.0 - s.open  # his loose hair and his glasses stand off the skin: they leave no stains on it
    c = shade(c, 0.5 * np.clip(shut - 0.40, 0.0, 1.0) * 0.85, vec(0.80, 0.52, 0.45))
    c *= (1.0 + 0.035 * s.n[:, 2])[:, None]
    if name == "ear":
        c = shade(c, 0.70, RED)
        return shade(c, 0.55 * (1.0 - s.extra["hollow"]), vec(0.70, 0.40, 0.36))
    ex, ez, mz, w = *face.eye, face.mouth_at, face.mouth_wide
    if name in ("head", "neck"):  # the shape itself, finer than the mesh
        egg = heads.egg(p)
        share = (face.egg * soft(-0.1360, -0.1040, z) * soft(-0.05, 0.02, p[:, 1]))[:, None]
        s.high_n, s.carved = face.lit(p, unit(face.out(p) * (1.0 - share) + egg * share)), 1.0
        fold = hollows(face, p)
        c = shade(c, 0.46 * np.clip(fold, 0.0, 1.0) * (1.0 - 0.6 * soft(-0.1200, -0.1400, z)), DEEP)
        c *= (1.0 + 0.055 * np.clip(-fold, 0.0, 1.0) * front)[:, None]
    # The three bands of a face: the brow a little lighter and more golden, the middle warmer, the jaw cooler.
    c = c * (1.0 + (soft(0.020, 0.060, z) * front)[:, None] * vec(0.030, 0.030, 0.000))
    c = shade(c, 0.10 * soft(0.030, 0.000, z) * soft(-0.080, -0.040, z) * front, RED)
    c = shade(c, 0.14 * soft(-0.050, -0.090, z) * front, vec(0.90, 0.86, 0.90))
    c = shade(c, 1.05 * face.blush * spot(s, (0.0540, 0.080, -0.0440), (0.0230, 0.05, 0.0165)), RED)
    c = shade(c, 0.95 * face.blush * spot(s, (0.0, 0.112, -0.0450), (0.0170, 0.03, 0.0105)), RED)
    # What stands out and what lies back: the cheekbone under the glasses, the cheek below it, the temples, the brow's sides.
    c *= (1.0 + 0.22 * spot(s, (0.0500, 0.080, -0.0290), (0.0190, 0.05, 0.0075)) + 0.10 * spot(s, (0.0, 0.10, 0.0520), (0.0330, 0.06, 0.0190)))[:, None]
    c = shade(c, 0.66 * spot(s, (0.0720, 0.050, -0.0580), (0.0150, 0.05, 0.0170)), HOLLOW)
    c = shade(c, 0.80 * spot(s, (0.0800, 0.045, 0.0240), (0.0170, 0.06, 0.0320)), HOLLOW)
    c = shade(c, 0.70 * spot(s, (0.0580, 0.080, 0.0640), (0.0190, 0.06, 0.0270)), HOLLOW)
    c = shade(c, 0.16 * spot(s, (0.0, 0.10, -0.1200), (0.0220, 0.05, 0.0120)), RED)
    # Round the eyes: the hollow beside the nose, the lids, the soft shade under the lower ones.
    c = shade(c, 0.34 * spot(s, (ex - 0.0190, 0.09, ez + 0.0080), (0.0100, 0.05, 0.0150)), vec(0.78, 0.55, 0.50))
    c = shade(c, 0.30 * spot(s, (ex + 0.0020, 0.09, ez + 0.0130), (0.0240, 0.05, 0.0075)), vec(0.76, 0.52, 0.47))
    c = shade(c, 0.18 * spot(s, (ex - 0.0040, 0.09, ez - 0.0165), (0.0190, 0.05, 0.0060)), vec(0.78, 0.58, 0.56))
    u, dz = (x - ex) / face.eye_wide, z - ez
    top, low = face.lids(np.clip(u, -1.0, 1.0))
    crease = np.exp(-(((dz - top - 0.0050 - 0.0010 * u) / 0.0011) ** 2)) * soft(-1.05, -0.45, u) * (1.0 - soft(0.85, 1.20, u)) * front
    c = shade(c, 0.66 * crease, vec(0.55, 0.33, 0.29))
    under = np.exp(-(((dz - low + 0.0012) / 0.0012) ** 2)) * soft(-0.95, 0.1, u) * (1.0 - soft(0.85, 1.06, u)) * front
    c = shade(c, 0.46 * under, vec(0.58, 0.36, 0.33))
    # The nose: shade under its tip and beside its wings, the nostrils, light down its bridge.
    c = shade(c, 0.50 * spot(s, (0.0060, 0.100, -0.0585), (0.0160, 0.03, 0.0046)), vec(0.64, 0.42, 0.40))
    c = shade(c, 0.92 * spot(s, (0.0086, 0.104, -0.0560), (0.0040, 0.03, 0.0021)), vec(0.34, 0.18, 0.18))
    c = shade(c, 0.46 * by_line(x, z, NOSE_SIDE, 0.0040) * front, vec(0.70, 0.50, 0.50))
    c = shade(c, 0.40 * by_line(x, z, WING, 0.0019) * front, vec(0.62, 0.40, 0.40))
    c *= (1.0 + 0.13 * spot(s, (0.0, 0.118, -0.0390), (0.0060, 0.03, 0.0060)) + 0.17 * spot(s, (0.0, 0.10, -0.0120), (0.0042, 0.03, 0.0200)))[:, None]
    # The fold from the nose past the mouth, soft.
    c = shade(c, 0.72 * by_line(x, z, FOLD, 0.0040) * front, vec(0.70, 0.50, 0.50))
    # The lips: rose brown, darker over the line, a light on the lower one.
    across = p[:, 0] / w
    over, below = face.lips_edge(across)
    d = z - mz - face.smile * across * across
    inside = (1.0 - soft(0.90, 1.02, np.abs(across))) * front
    upper = (1.0 - soft(0.82, 1.08, d / np.maximum(over, 1e-4))) * (d >= 0.0) * inside
    lower = (1.0 - soft(0.80, 1.08, -d / np.maximum(below, 1e-4))) * (d < 0.0) * inside
    c = shade(c, 0.86 * upper, vec(0.70, 0.43, 0.54))
    c = shade(c, 0.84 * lower, vec(0.88, 0.54, 0.67))
    c *= (1.0 + 0.14 * np.exp(-((across / 0.42) ** 2) - ((d + 0.0040) / 0.0017) ** 2) * front)[:, None]
    line = np.exp(-((d / 0.0013) ** 2)) * (1.0 - soft(0.94, 1.12, np.abs(across))) * front
    c = shade(c, (0.74 + 0.22 * soft(0.55, 0.95, np.abs(across))) * line, vec(0.34, 0.17, 0.20))
    c = shade(c, 0.36 * spot(s, (0.0, 0.10, mz - 0.0140), (0.0150, 0.03, 0.0034)), vec(0.70, 0.46, 0.42))
    c = shade(c, 0.52 * spot(s, (w + 0.0022, 0.095, mz + face.smile + 0.0002), (0.0036, 0.03, 0.0036)), vec(0.60, 0.37, 0.34))
    # Under the jaw and down the neck it is a little darker, more so close under the chin.
    c = shade(c, 0.52 * soft(-0.1220, -0.1400, z) * (1.0 - 0.75 * soft(-0.1500, -0.1950, z)), vec(0.74, 0.52, 0.49))
    if name in ("head", "scalp"):  # where the hair grows the skin takes its shade
        c = shade(c, 0.70 * soft(-0.010, 0.012, z - folk_hair.hairline(p, **s.person.hairline)), vec(0.52, 0.36, 0.32))
    if name == "head":
        c = whiskered(s, c, face)
        c = browed(s, c, face)
    if name == "rim":
        lip = s.extra["lip"]
        c = shade(c, 0.50 * (1.0 - lip), vec(0.80, 0.50, 0.46))
        c = shade(c, 0.88 * lip, vec(0.52, 0.26, 0.26))
    return c


def browed(s, c: np.ndarray, face: KeeperFace) -> np.ndarray:
    """The brows on the skin: single hairs that run outwards, close in the middle of the brow, scattered at its edges."""
    from folk_paint import noise, shade
    x, z = np.abs(s.head[:, 0]), s.head[:, 2]
    middle, half = brow_at(face, x)
    far = (z - middle) / np.maximum(half, 1e-4)
    much = (1.0 - soft(0.55, 1.35, np.abs(far))) * soft(BROW[0][0] - 0.0030, BROW[0][0] + 0.0050, x) * (1.0 - soft(BROW[-1][0] - 0.004, BROW[-1][0] + 0.003, x)) * (s.head[:, 1] > 0.0)
    t = (x - BROW[0][0]) / (BROW[-1][0] - BROW[0][0])
    rise = np.radians(np.interp(t, [0.0, 0.15, 0.5, 1.0], [72.0, 40.0, 12.0, -28.0]) - 14.0 * far)
    q = np.stack([x - 0.036, z - middle], -1)
    along, across = q[:, 0] * np.cos(rise) + q[:, 1] * np.sin(rise), -q[:, 0] * np.sin(rise) + q[:, 1] * np.cos(rise)
    hairs = np.zeros(len(s))
    for seed, wide in ((111, 0.00062), (112, 0.00080)):
        n = noise(np.stack([across / wide, along / (wide * 7.0)], -1) + seed * 3.7, 1.0, seed)
        hairs = np.maximum(hairs, soft(0.62 - 1.05 * much, 0.86 - 1.05 * much, n))
    c = shade(c, 0.80 * much, vec(0.22, 0.27, 0.36))
    return shade(c, hairs * soft(0.02, 0.20, much) * (0.70 + 0.30 * much), vec(0.060, 0.080, 0.110))
