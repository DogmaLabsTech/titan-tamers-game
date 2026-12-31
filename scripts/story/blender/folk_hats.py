"""What the townsfolk wear on their heads (build_folk.py): caps with a real peak, long knitted caps, straw hats, ribbons and bands, carved
as thick things that show in an outline. All in the head's own measures (folk_head.py), before Person.placed() sets them on.
`choice`: a hat that only some people of a model wear (folk_mesh.CHOICES); "" where everybody does.
"""

import math

import numpy as np

import folk_sdf as sdf
from folk_body import Z, stick
from folk_clothes import band
from folk_head import Face
from folk_layers import carved, chosen, sheet, tongue, turned
from folk_mesh import Piece
from folk_sdf import chain, cut, ease, ellipsoid, join, unit, vec


def sphere(p: np.ndarray, at, r: float) -> np.ndarray:
    return sdf.length(p - at) - r


def worn(pieces: list, choice: str) -> list:
    return chosen(pieces, choice) if choice else pieces


def height_over(face: Face, hair, z: float = 0.050) -> float:
    """How far (m) somebody's hair stands off the skull where a hat sits on it."""
    if hair is None or not hair.locks:
        return 0.010
    p = np.concatenate([lock.at + lock.out * lock.thick[:, None] for lock in hair.locks])
    p = p[p[:, 2] > z]
    return float(np.percentile(face.skull(p), 92)) if len(p) else 0.010


def edge_ring(face: Face, off: float, front: float, back: float, count: int = 44) -> np.ndarray:
    """A loop round the head, `off` over the skull, at height `front` over the brow and `back` behind."""
    a = np.linspace(-math.pi, math.pi, count, endpoint=False)
    z = back + (front - back) * (0.5 + 0.5 * np.cos(a))
    way = np.stack([np.sin(a), np.cos(a), 0 * a], -1)
    middle = np.stack([0 * a, np.full(count, -0.014), z], -1)
    on = sdf.march(face.skull, middle + way * 0.25, -way, 0.249)
    return on + way * off


def visor(turn: float, long: float, half: float, high, region: str, paint: str, thick: float = 0.0085, fall: float = 0.22, bow: float = 0.030, wall: tuple = (0.1200, 0.1370), name: str = "brim") -> Piece:
    """A cap's stiff peak at `turn` degrees round the head (0 over the brow, 90 on her right): a crescent that starts at the cap's own edge
    all along and is longest in its middle. half: how far round it goes to each side (degrees); high(turn): where the cap's edge is; fall: how
    steeply it dips; bow: how far its sides bend down."""
    off, share = np.meshgrid(np.sin(np.linspace(-0.5 * math.pi, 0.5 * math.pi, 17)), np.linspace(0.0, 1.0, 5))
    a = math.radians(turn) + off * math.radians(half)
    edge = 1.0 / np.sqrt((np.sin(a) / wall[0]) ** 2 + (np.cos(a) / wall[1]) ** 2)
    u = -0.012 + (0.008 + (long + 0.004) * np.sqrt(np.clip(1.0 - off ** 2, 0.0, 1.0)) ** 0.9) * share  # its corners end inside the cap
    level = high(a) - fall * np.maximum(u, 0.0) - bow * off ** 2 * np.clip(u / 0.05, 0.0, 1.0) + 0.5 * thick
    grid = np.stack([np.sin(a) * (edge + u), -0.016 + np.cos(a) * (edge + u), level], -1)
    piece = sheet(name, grid, np.broadcast_to(Z, grid.shape), 0, thick, region, paint, 1)
    piece.bones = {"head": np.ones(len(piece.points))}
    return piece


def round_the_skull(face: Face, a: np.ndarray, z: np.ndarray, off: float) -> np.ndarray:
    """Places `off` over the skull at each turn and height (m)."""
    way = np.stack([np.sin(a), np.cos(a), 0 * a], -1)
    middle = np.stack([0 * a, np.full(len(a), -0.014), z], -1)
    return sdf.march(face.skull, middle + way * 0.25, -way, 0.249) + way * off


def open_below(piece: Piece) -> Piece:
    """Without the lid at its last end, which lies inside the head."""
    piece.faces = piece.faces[(piece.faces != len(piece.points) - 1).all(1)]
    piece.bones = {"head": np.ones(len(piece.points))}
    return piece


def tucked(pieces: list) -> None:
    """Single tips of hair that come out through a cap or a hat go back under it. Hair that it was not made for (a cloud of curls under a
    straw hat) stays as it is: there it is not a tip."""
    from scipy.spatial import cKDTree
    for hat in [p for p in pieces if p.name in ("hat", "cap")]:
        q = hat.points[hat.faces]
        n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        size = np.linalg.norm(n, axis=1)
        dice = np.random.default_rng(5)
        f = dice.choice(len(size), 24000, p=size / size.sum())
        u = dice.random((len(f), 2))
        u = np.where(u.sum(1, keepdims=True) > 1.0, 1.0 - u, u)
        at = q[f, 0] + u[:, :1] * (q[f, 1] - q[f, 0]) + u[:, 1:] * (q[f, 2] - q[f, 0])
        way = n[f] / np.maximum(size[f], 1e-12)[:, None]
        middle = at.mean(0)
        round_ = lambda p: np.floor((np.arctan2(p[:, 0], p[:, 1]) + math.pi) / (2 * math.pi) * 35.999).astype(int)
        sector = round_(at)
        low = np.full(36, 9.0)
        np.minimum.at(low, sector, at[:, 2])
        for peak in [p for p in pieces if p.name == "brim" and getattr(p, "choice", "") == getattr(hat, "choice", "")]:
            low[np.unique(round_(peak.points))] -= 0.008
        outside = (way[:, 2] > -0.2) & (((at - middle) * way).sum(1) > 0.0) & (at[:, 2] > low[sector] + 0.008)  # what hangs out under its edge may, but not over a peak
        at, way = at[outside], way[outside]
        tree = cKDTree(at)
        for hair in [p for p in pieces if p.name.startswith("hair")]:
            far, i = tree.query(hair.points)
            over = ((hair.points - at[i]) * way[i]).sum(1)
            out = (over > -0.0015) & (far < 0.022) & ((np.abs(over) >= 0.75 * far) | (far < 0.004))
            if 0 < out.sum() < 0.05 * len(out):
                back = way[i[out]] * (over[out] + 0.0060)[:, None]
                hair.points[out] -= back
                for shape in hair.shapes.values():
                    shape[out] -= back


def flat_cap(face: Face, region: str = "extra", big: float = 1.14, choice: str = "hat") -> list:
    """A soft flat cap, wide at the back and drawn down over a short stiff peak."""
    lean = math.radians(-13.0)
    a = np.linspace(-math.pi, math.pi, 36, endpoint=False)
    loops = []
    for up in np.radians((56.0, 30.0, 9.0, -14.0, -40.0)):
        round_ = math.cos(up) * (1.0 + 0.016 * np.cos(a * 8.0) * math.cos(up) ** 2)  # eight sewn wedges
        y, z = 0.156 * big * np.cos(a) * round_ - 0.006, np.full(36, 0.047 * math.sin(up))
        loops.append(np.stack([0.138 * big * np.sin(a) * round_, 0.004 + y * math.cos(lean) - z * math.sin(lean), 0.100 + y * math.sin(lean) + z * math.cos(lean)], -1))
    loops += [round_the_skull(face, a, high - 0.007 * np.cos(a), off) for high, off in ((0.062, 0.0150), (0.036, 0.0140), (0.036, -0.0060))]
    hat = open_below(turned("hat", loops, region, "scarf", vec(0.0, 0.004 - 0.006 * math.cos(lean) - 0.047 * math.sin(lean), 0.100 + 0.047 * math.cos(lean))))
    front = visor(0.0, 0.056, 52.0, lambda t: 0.054 - 0.006 * np.cos(t), region, "scarf", 0.0085, 0.34, 0.016, (0.118, 0.136))
    return worn([hat, front], choice)


def stocking_cap(face: Face, hair=None, region: str = "extra", trim: str = "trim", side: float = -1.0, choice: str = "") -> list:
    """A long knitted cap: a thick rolled edge, a top that stands up, bows over and hangs beside the face, a fat bobble at its end."""
    off = max(0.012, min(height_over(face, hair), 0.036))
    spine = [vec(0.0, -0.020, 0.085), vec(0.0, -0.030, 0.160), vec(side * 0.040, -0.034, 0.222), vec(side * 0.112, -0.030, 0.240), vec(side * 0.180, -0.020, 0.204), vec(side * 0.220, -0.012, 0.130), vec(side * 0.230, -0.006, 0.052)]
    fat = [0.108, 0.094, 0.074, 0.060, 0.052, 0.046, 0.039]

    def field(p: np.ndarray) -> np.ndarray:
        a = np.arctan2(p[:, 0], p[:, 1] + 0.016)
        dome = np.maximum(face.skull(p) - off - 0.006, 0.044 + 0.020 * np.clip((p[:, 1] + 0.05) / 0.12, 0.0, 1.0) - p[:, 2])
        tail = chain(p, spine, fat, 0.030)
        d = join(dome, tail, 0.030)
        return d - 0.0021 * np.cos(a * 22.0) * ease((0.150 - p[:, 2]) / 0.05) - 0.0040 * np.cos((np.abs(p[:, 0]) * 0.8 - p[:, 2] * 0.6) * 2 * math.pi / 0.040) * ease((p[:, 2] - 0.140) / 0.03)
    cap = carved("hat", lambda p: cut(field(p), face.skull(p) - 0.004, 0.004), (-0.290, -0.185, 0.005), (0.290, 0.160, 0.330), 0.0054, 1000, region, "scarf", "head")
    ring = band("cap_roll", edge_ring(face, off + 0.004, 0.066, 0.026) + vec(0, 0, 0.004), Z, 0.044, 0.0095, trim, 44, "rib", turned_in=0.026)
    end = spine[-1] + vec(0.0, 0.0, -0.040)

    def ball(p: np.ndarray) -> np.ndarray:
        q = unit(p - end)
        return sphere(p, end, 0.043) - 0.0040 * np.sin(q[:, 0] * 9.0 + 1.0) * np.sin(q[:, 1] * 9.0) * np.sin(q[:, 2] * 9.0 + 2.0) * 2.0
    bobble = carved("bobble", ball, end - 0.062, end + 0.062, 0.0058, 280, trim, "scarf", "head")
    return worn([cap, ring, bobble], choice)


def beanie(face: Face, hair=None, region: str = "extra", trim: str = "trim", bobble: float = 0.034, choice: str = "hat") -> list:
    """A thick knitted cap with a turned-up edge and a bobble on top."""
    off = max(0.012, min(height_over(face, hair), 0.030))

    def field(p: np.ndarray) -> np.ndarray:
        a = np.arctan2(p[:, 0], p[:, 1] + 0.016)
        d = join(np.maximum(face.skull(p) - off - 0.004, 0.036 - p[:, 2]), ellipsoid(p, (0.0, -0.022, 0.125), (0.078, 0.086, 0.066 + off)), 0.030)
        d = d - 0.0026 * np.cos(a * 18.0) * ease((0.190 - p[:, 2]) / 0.04)
        return cut(d, face.skull(p) - 0.004, 0.004)
    out = [carved("hat", field, (-0.165, -0.185, 0.010), (0.165, 0.160, 0.235), 0.0050, 800, region, "scarf", "head"),
           band("cap_roll", edge_ring(face, off + 0.004, 0.066, 0.024) + vec(0, 0, 0.004), Z, 0.048, 0.0100, trim, 44, "rib", turned_in=0.028)]
    if bobble:
        at = vec(0.0, -0.024, 0.190 + off + bobble * 0.55)
        ball = lambda p: sphere(p, at, bobble) - 0.0075 * np.sin(unit(p - at)[:, 0] * 8.0 + 1.0) * np.sin(unit(p - at)[:, 1] * 8.0) * np.sin(unit(p - at)[:, 2] * 8.0 + 2.0)
        out.append(carved("bobble", ball, at - bobble * 1.45, at + bobble * 1.45, 0.0050, 260, trim, "scarf", "head"))
    return worn(out, choice)


def straw_hat(face: Face, hair=None, region: str = "extra", trim: str = "trim", wide: float = 0.255, tall: float = 0.088, choice: str = "hat", sweep: float = 0.80, paint: str = "straw") -> list:
    """A straw hat with a wide wavy brim, wider than the hair under it, and a ribbon round its crown. sweep: how much less the brim falls in
    front than behind: one looks down on people and still wants to see their eyes."""
    off = max(0.014, min(height_over(face, hair), 0.036))
    up = max(off, min(1.25 * height_over(face, hair) + 0.006, 0.074))  # its crown is as high as the hair under it

    n, high = 36, tall + up
    a = np.linspace(-math.pi, math.pi, n, endpoint=False)
    fall = 1.0 - sweep * (0.5 + 0.5 * np.cos(a)) ** 1.5
    foot = 1.0 / np.sqrt((np.sin(a) / (0.112 + off)) ** 2 + (np.cos(a) / (0.128 + off)) ** 2)  # where the crown stands on the brim
    thick = 0.0056

    def level(r: np.ndarray) -> np.ndarray:
        """The brim's height at each turn, r (m) from the middle: wavy, lower at the sides and behind."""
        return 0.062 + 0.020 * r * np.cos(a) / 0.13 - 0.055 * fall * np.clip((r - 0.125) / 0.10, 0.0, 1.5) ** 1.3 + 0.010 * np.cos(a * 3.0 + 0.7) * np.clip((r - 0.12) / 0.10, 0.0, 1.2)

    def at(r: np.ndarray, z: np.ndarray) -> np.ndarray:
        return np.stack([np.sin(a) * r, -0.017 + np.cos(a) * r, z], -1)
    low, loops = level(foot) + thick, []
    crown = lambda z: foot * np.sqrt(1.0 - np.clip((z - 0.066) / high, 0.0, 0.999) ** 2)
    for share in (0.93, 0.70, 0.40, 0.14):
        z = low + (0.066 + high - low) * share
        loops.append(at(crown(z), z))
    for share, lift in ((0.05, 0.0032), (0.36, 0.0), (0.68, 0.0), (0.955, -0.0010)):
        r = foot + (wide - foot) * share
        loops.append(at(r, level(r) + thick + lift))
    loops.append(at(np.full(n, wide), level(np.full(n, wide))))
    for share in (0.955, 0.50):
        r = foot + (wide - foot) * share
        loops.append(at(r, level(r) - thick))
    loops.append(round_the_skull(face, a, level(foot) - thick, -0.010))
    hat = open_below(turned("hat", loops, region, paint, vec(0.0, -0.017, 0.066 + high)))
    z = low + 0.0150
    ring = band("hat_band", at(crown(z) + 0.0012, z), Z, 0.030, 0.0050, trim, n, "collar", turned_in=0.004)
    return worn([hat, ring], choice)


def cap_turned(face: Face, turn: float = 62.0, long: float = 0.088, region: str = "extra", front: str = "trim") -> list:
    """A ball cap worn askew: its crown as folk_styles.cap() makes it, its long peak out over one ear."""
    from folk_styles import cap, cap_rim
    crown = [p for p in cap(face, region, front) if not p.name.startswith("brim")]
    brim = visor(turn, long + 0.006, 70.0, lambda t: cap_rim(t) + 0.0010, region, "brim")
    return crown + [brim]


def ribbon(at, wide: float = 0.105, region: str = "extra", lean: float = 0.0, tails: float = 0.085, face_way=(0.0, 1.0, 0.0), choice: str = "") -> list:
    """A big bow of thick ribbon, tied at `at`: two fat loops, a knot, two tails. wide: how far each loop reaches; lean: degrees it tips;
    face_way: where its front looks."""
    at, w = np.asarray(at, dtype=float), unit(np.asarray(face_way, dtype=float)[None])[0]
    u = unit(np.cross(w, Z)[None])[0]
    v = np.cross(u, w)
    a = math.radians(lean)
    u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)

    def field(p: np.ndarray) -> np.ndarray:
        q = np.stack([(p - at) @ u, (p - at) @ w, (p - at) @ v], -1)
        x = np.abs(q[:, 0])
        t = np.clip(x / wide, 0.0, 1.0)
        tall = 0.36 * wide * (0.32 + 0.68 * np.sin(np.clip(t * 1.12, 0, 1) * math.pi * 0.62)) + 1e-4
        deep = 0.17 * wide * (0.45 + 0.75 * np.sin(np.clip(t, 0, 1) * math.pi * 0.7))
        rise = 0.16 * wide * t ** 1.5
        k = np.sqrt((q[:, 1] / deep) ** 2 + ((q[:, 2] - rise) / tall) ** 2 + 1e-9)
        loop = np.maximum((k - 1.0) * np.minimum(deep, tall), x - wide * (1.0 - 0.10 * ((q[:, 2] - rise) / tall) ** 2))
        loop = loop + 0.0032 * np.exp(-(((q[:, 2] - rise) / (0.10 * wide)) ** 2)) * ease((0.75 - t) / 0.4)  # the crease from the knot
        return join(loop, ellipsoid(q, (0.0, 0.012 * wide / 0.1, 0.0), (0.165 * wide, 0.190 * wide, 0.200 * wide)), 0.004)
    box = np.abs(u) * wide * 1.12 + np.abs(v) * wide * 0.62 + np.abs(w) * wide * 0.32
    out = [carved("ribbon", field, at - box, at + box, 0.0046, 620, region, "scarf", "head")]
    for s in (1.0, -1.0) if tails else ():
        path = [at + w * 0.004, at + u * s * tails * 0.35 - v * tails * 0.42 + w * 0.012, at + u * s * tails * 0.60 - v * tails * 0.95 + w * 0.006]
        out.append(tongue("ribbon_end", np.array(path), np.tile(w, (3, 1)), [wide * 0.11, wide * 0.17, wide * 0.21], 0.0075, region, "scarf", 8, 6, lambda p: {"head": np.ones(len(p))}))
    return worn(out, choice)


def headband(face: Face, hair=None, region: str = "extra", tall: float = 0.030, front: float = 0.078, back: float = -0.010, choice: str = "") -> list:
    """A broad stretched band round the hair."""
    off = max(0.008, min(height_over(face, hair, 0.02) * 0.8, 0.026))
    return worn([band("head_band", edge_ring(face, off, front, back), Z, tall, 0.0065, region, 44, "collar", turned_in=0.004)], choice)


def head_phones(face: Face, hair=None, region: str = "extra", trim: str = "trim", choice: str = "hat") -> list:
    """Big round ear pads on a bow over the head."""
    off = max(0.014, min(height_over(face, hair), 0.036))
    a = np.linspace(-0.5 * math.pi - 0.15, 0.5 * math.pi + 0.15, 17)
    way = np.stack([np.sin(a), 0 * a, np.cos(a)], -1)
    on = sdf.march(face.skull, vec(0, -0.014, 0.012) + way * 0.25, -way, 0.249)
    bow = stick("phones_bow", on + way * (off + 0.006), [0.0085] * 17, 8, region, "strap")
    out = [bow]
    for s in (1.0, -1.0):
        middle = vec(s * (0.116 + off * 0.7), -0.012, 0.000)
        pad = lambda p, m=middle: join(ellipsoid(p, m, (0.026, 0.044, 0.048)), ellipsoid(p, m + vec(s * 0.018, 0, 0), (0.018, 0.034, 0.038)), 0.006)
        out.append(carved("phones", pad, middle - 0.062, middle + 0.062, 0.0052, 300, trim, "bag", "head"))
    return worn(out, choice)


def goggles(face: Face, lower: float = 0.013) -> list:
    """folk_styles.py's flyer's goggles, laid down on hair that stands less high over the brow than what they were made for."""
    from folk_styles import goggles as high
    pieces = high(face)
    middle = vec(0.0, -0.012, 0.0)
    for piece in pieces:
        away = piece.points - middle
        front = ease((piece.points[:, 1] - 0.010) / 0.060)
        piece.points = piece.points - away / np.linalg.norm(away, axis=1)[:, None] * (lower * front)[:, None]
    return pieces
