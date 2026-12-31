"""The shopkeeper's own body (folk_leaders.py, build_folk.py): a strong neck that spreads into sloping shoulders, a broad chest and back, a
soft belly, a grown man's arms and hands, and the polo that is cut on them. The others are dressed and built on folk_body.py's slim body.

Metres, standing as folk_body.Frame does, before folk_grown.py makes him a man's height.
"""

import math

import numpy as np

import folk_body as body
import folk_clothes as wear
import folk_sdf as sdf
from folk_body import F, Y, lofted, skin_weights
from folk_head import ribbon
from folk_mesh import Piece, smooth_normals
from folk_sdf import bump, capsule, chain, ease, ellipsoid, join, unit, vec

# ---------------------------------------------------------------- his shape

NECK = np.array([  # height, half its width, half its depth, where its middle lies (y)
    (1.1700, 0.0860, 0.0610, -0.0230), (1.2050, 0.0760, 0.0615, -0.0210), (1.2250, 0.0695, 0.0605, -0.0185), (1.2450, 0.0652, 0.0595, -0.0160),
    (1.2650, 0.0630, 0.0585, -0.0145), (1.2850, 0.0618, 0.0575, -0.0135), (1.3100, 0.0610, 0.0570, -0.0130), (1.3500, 0.0600, 0.0560, -0.0130)])
CORD = ((0.0580, -0.0080, 1.3000), (0.0450, 0.0200, 1.2600), (0.0150, 0.0370, 1.2200))
"""The neck's cord on each side: from behind the jaw to the throat's hollow."""
HOLLOW = vec(0.0, 0.0440, 1.2150)


def both(p: np.ndarray) -> np.ndarray:
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], -1)


def neck_field(p: np.ndarray) -> np.ndarray:
    """The neck with its two cords, the throat's hollow between them and the collar bones' ends."""
    q = both(p)
    a, b, y = (np.interp(q[:, 2], NECK[:, 0], NECK[:, k]) for k in (1, 2, 3))
    r = np.sqrt((q[:, 0] / a) ** 2 + ((q[:, 1] - y) / b) ** 2)
    d = (r - 1.0) * np.minimum(a, b)
    d = join(d, chain(q, [vec(*c) for c in CORD], [0.0008, 0.0020, 0.0030], 0.012), 0.026)
    d = join(d, capsule(q, (0.0150, 0.0365, 1.2080), (0.0900, 0.0200, 1.2130), 0.0060, 0.0068), 0.018)
    d = d + 0.0055 * bump(q, HOLLOW, (0.0115, 0.0300, 0.0120))
    return d - 0.0016 * bump(q, (0.0, 0.0440, 1.2560), (0.0085, 0.0300, 0.0120))


def shoulders_field(p: np.ndarray) -> np.ndarray:
    """The muscles from the neck's sides down to the shoulders."""
    q = both(p)
    return capsule(q, (0.0200, -0.0280, 1.2180), (0.1260, -0.0140, 1.1930), 0.0280, 0.0310)


def throat_field(p: np.ndarray) -> np.ndarray:
    """The neck running out into the shoulders: one skin."""
    return join(neck_field(p), shoulders_field(p), 0.055)


def trunk_field(p: np.ndarray) -> np.ndarray:
    """Broad and solid: chest, upper back, sides, a soft belly."""
    q = both(p)
    d = ellipsoid(q, (0.0, -0.0060, 1.1050), (0.1240, 0.0860, 0.1380))
    d = join(d, ellipsoid(q, (0.0480, -0.0400, 1.1450), (0.0780, 0.0480, 0.0720)), 0.040)  # the upper back
    d = join(d, ellipsoid(q, (0.0420, 0.0420, 1.1080), (0.0760, 0.0520, 0.0760)), 0.044)  # the chest: it comes forward and runs out softly under the arm
    d = join(d, ellipsoid(q, (0.0, 0.0220, 0.9450), (0.1240, 0.0810, 0.1250)), 0.060)  # the belly
    d = join(d, ellipsoid(q, (0.0740, 0.0020, 0.9150), (0.0640, 0.0640, 0.1000)), 0.050)
    d = join(d, ellipsoid(q, (0.0, -0.0040, 0.8100), (0.1180, 0.0880, 0.0880)), 0.050)
    d = join(d, ellipsoid(q, (0.0480, -0.0420, 0.7900), (0.0560, 0.0500, 0.0660)), 0.040)
    d = join(d, capsule(q, (0.0200, -0.0140, 1.1950), F.shoulder + vec(-0.0040, 0.0, -0.0040), 0.0420, 0.0430), 0.040)
    return join(d, throat_field(p), 0.024)


def arm_field(p: np.ndarray) -> np.ndarray:
    """The right arm: the shoulder's cap, the upper arm full before and behind, an elbow, a forearm that swells under it and runs out to a
    flat wrist."""
    along = lambda t: F.shoulder + (F.elbow - F.shoulder) * t
    down = lambda t: F.elbow + (F.wrist - F.elbow) * t
    way, low = unit(F.elbow - F.shoulder), unit(F.wrist - F.elbow)
    out = unit(np.cross(Y, way))
    d = chain(p, [F.shoulder, along(0.55), F.elbow], [0.0435, 0.0385, 0.0310], 0.034)
    d = join(d, ellipsoid(p, along(0.10) + vec(0.0060, 0.0, 0.0), (0.0440, 0.0480, 0.0600)), 0.024)
    d = join(d, ellipsoid(p, along(0.56) + Y * 0.0120, (0.0330, 0.0320, 0.0640), sdf.turned("y", -body.LEAN)), 0.016)
    d = join(d, ellipsoid(p, along(0.48) - Y * 0.0140, (0.0330, 0.0310, 0.0680), sdf.turned("y", -body.LEAN)), 0.016)
    d = join(d, capsule(p, F.elbow - Y * 0.0120, F.elbow - Y * 0.0140 + low * 0.012, 0.0205, 0.0185), 0.022)  # the elbow's point
    d = join(d, chain(p, [down(0.02), down(0.24), down(0.62), down(1.06)], [0.0308, 0.0298, 0.0226, 0.0180], 0.040), 0.032)
    side = unit(out - low * (out @ low))
    d = join(d, ellipsoid(p, down(0.24) + side * 0.0010 + Y * 0.0050, (0.0275, 0.0285, 0.0700), sdf.turned("y", 5.0 - body.LEAN)), 0.028)
    thumb = body.HAND[:, 1]
    return join(d, capsule(p, down(0.94) + thumb * 0.0085, down(0.94) - thumb * 0.0080, 0.0174, 0.0174), 0.018)


def stands(p: np.ndarray) -> np.ndarray:
    """What his shirt falls on: all of him, in his jeans."""
    q = both(p)
    d = join(trunk_field(p), arm_field(q), 0.024)
    return join(join(d, body.leg_field(q), 0.030), wear.trouser_field(p, 0.013, 0.020, 0.028), 0.010)


# ---------------------------------------------------------------- the hand

BROAD = vec(1.14, 1.13, 1.03)
"""A grown man's hand beside folk_body's: thicker, broader, a little longer."""


def hand_field(q: np.ndarray) -> np.ndarray:
    """The right hand in its own axes (folk_body.hand_field), with its knuckles and the cords that run to them."""
    q = q / BROAD
    d = body.hand_field(q)
    for y, z, _long, r, _bend, _fan in body.FINGERS:
        d = join(d, ellipsoid(q, (0.0068, y * 0.97, z + 0.0020), (0.0062, r * 0.80, 0.0082)), 0.0070)
        d = join(d, capsule(q, (0.0092, y * 0.86, z + 0.0100), (0.0108, y * 0.30, -0.0120), 0.0022, 0.0016), 0.0060)
    return d * BROAD.min()


def limb_field(p: np.ndarray) -> np.ndarray:
    """Arm and hand as one shape, so that nothing shows where one ends and the other begins."""
    return join(arm_field(p), hand_field((p - F.wrist) @ body.HAND), 0.010)


def hand() -> Piece:
    return body.hand(860, lambda q: limb_field(q @ body.HAND.T + F.wrist), BROAD)


def arm() -> Piece:
    piece = body.bare_arm(0.45, limb_field, 16, (-0.08, 0.07, 0.20, 0.36, 0.56, 0.76, 0.975))
    last = np.arange(len(piece.points)) >= len(piece.points) - 16
    piece.points = piece.points - piece.normals * 0.0007 * last[:, None]  # it ends just inside the hand
    return piece


# ---------------------------------------------------------------- the neck

def only(piece: Piece, faces: np.ndarray) -> Piece:
    """The piece with these of its triangles, without the points that none of them uses."""
    used = np.unique(piece.faces[faces])
    out = Piece(piece.name, piece.points[used], np.searchsorted(used, piece.faces[faces]), piece.normals[used], piece.region, None, piece.detail, piece.paint)
    out.uv = None if piece.uv is None else piece.uv[used]
    out.extra, out.shapes, out.bones = ({k: v[used] for k, v in some.items()} for some in (piece.extra, piece.shapes, piece.bones))
    if hasattr(piece, "high"):
        out.high = piece.high
    return out


def neck_loop(turn: np.ndarray, z: float) -> np.ndarray:
    """The neck's skin at height z, all round (radians, 0 before)."""
    way = np.stack([np.sin(turn), np.cos(turn), 0.0 * turn], -1)
    middle = vec(0.0, -0.0140, z)
    return sdf.march(throat_field, middle + way * 0.16, -way, 0.159)


def neck(loop: np.ndarray) -> Piece:
    """From the head's own last loop down over the throat into the shirt."""
    n, top = len(loop), loop[:, 2].mean()
    turn = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    rows = [loop]
    for z in np.linspace(top - 0.0090, 1.1880, 9):  # beside and behind it goes well under the shirt, before it shows down to the collar bones
        deep = 0.20 * ease((1.2420 - z) / 0.0400) * ease((np.abs(np.where(turn > math.pi, turn - 2.0 * math.pi, turn)) - 0.55) / 0.50) + 0.12 * ease((1.1960 - z) / 0.0080)
        middle = vec(0.0, -0.0140, z)
        rows.append(middle + (neck_loop(turn, z) - middle) * (1.0 - deep)[:, None])
    rows = np.array(rows) + vec(1e-7, 0.0, 0.0)  # never at exactly 0: scipy's search tree hangs on it in Blender (which counts the tiniest numbers as 0)

    def held(p: np.ndarray) -> dict:  # its first loop goes with the head, or a gap opens
        up = ease((p[:, 2] - 1.2150) / (top - 0.0020 - 1.2150))
        out = {k: w * (1.0 - up) for k, w in skin_weights(p, np.zeros(len(p))).items()}
        out["head"] = out.get("head", 0.0) + up ** 2
        out["neck"] = out.get("neck", 0.0) + up - up ** 2
        return out
    piece = lofted("neck", rows, throat_field, "skin", held, 1.5, "skin")
    hidden = (piece.points[:, 2] < 1.2320) & (np.abs(np.arctan2(piece.points[:, 0], piece.points[:, 1] + 0.0140)) > 1.05)
    return only(piece, ~hidden[piece.faces].all(1))  # what lies deep under collar and shirt could only come through them


# ---------------------------------------------------------------- the polo

SLEEVE = 0.66
FOLDS = (  # before (or behind), from and to (across, forward, up), half as wide, how high
    (True, (0.1360, 0.0300, 1.1100), (0.0700, 0.0800, 1.0600), 0.0130, 0.0022), (True, (0.1340, 0.0300, 1.0800), (0.0740, 0.0850, 1.0050), 0.0120, 0.0030),
    (True, (0.1420, 0.0100, 0.9900), (0.0420, 0.0900, 0.9620), 0.0090, 0.0036), (True, (0.1460, 0.0100, 0.9420), (0.0300, 0.1000, 0.9040), 0.0100, 0.0042),
    (True, (0.1480, 0.0100, 0.8900), (0.0560, 0.1000, 0.8400), 0.0105, 0.0044), (False, (0.1360, -0.0300, 1.1050), (0.0600, -0.0850, 1.0300), 0.0120, 0.0028),
    (False, (0.1420, -0.0300, 1.0000), (0.0300, -0.0850, 0.9500), 0.0100, 0.0044), (False, (0.1460, -0.0300, 0.9300), (0.0200, -0.0850, 0.8900), 0.0105, 0.0044))
SLIT = (1.1960, 0.0270, 1.2380)
"""Where the open top button leaves the shirt open: the lowest point, half as wide as it is above, and how high that is."""


def turn_of(p: np.ndarray) -> np.ndarray:
    return np.arctan2(p[:, 0], p[:, 1] + 0.0140)


def shirt_trunk(p: np.ndarray) -> np.ndarray:
    """It lies on shoulders, chest and upper back, follows the small of the back and hangs down over the jeans from belly and sides."""
    side = ease((np.abs(p[:, 0]) - 0.075) / 0.045)
    front = ease((p[:, 1] + 0.020) / 0.050)
    lowest = 0.9420 * side + (0.9000 * front + 0.8000 * (1.0 - front)) * (1.0 - side)
    q = np.stack([p[:, 0], p[:, 1], np.maximum(p[:, 2], lowest)], -1)
    room = 0.0065 + 0.0095 * ease((1.0700 - p[:, 2]) / 0.1200)
    hips = np.stack([p[:, 0], p[:, 1], np.maximum(p[:, 2], 0.8150)], -1)
    return join(trunk_field(q) - room, wear.trouser_field(hips, 0.0130, 0.0200, 0.0280) - 0.0120, 0.030)


def shirt_sleeve(p: np.ndarray) -> np.ndarray:
    end = F.shoulder + (F.elbow - F.shoulder) * (SLEEVE + 0.35)
    return chain(both(p), [F.shoulder, end], [0.0500, 0.0490], 0.030)


def folds(p: np.ndarray) -> np.ndarray:
    """How far the cloth stands out (m) in the folds that pull from the armpits over chest and back and gather at the waist."""
    q = both(p)
    before = p[:, 1] > -0.010
    out = np.zeros(len(p))
    for front, a, b, wide, high in FOLDS:
        a, b = vec(*a), vec(*b)
        flat = vec(1.0, 0.0, 1.0)  # seen from straight before or behind
        ab = (b - a) * flat
        t = np.clip((((q - a) * flat) @ ab) / (ab @ ab), 0.0, 1.0)
        d = sdf.length((q - a - t[:, None] * (b - a)) * flat)
        ridge = np.exp(-((d / wide) ** 2)) - 0.45 * np.exp(-(((d - 1.9 * wide) / wide) ** 2))
        out += high * ridge * np.sin(np.clip(0.12 + 0.88 * t, 0.0, 1.0) * math.pi) ** 0.8 * (before == front)
    return out * ease((p[:, 2] - 0.7700) / 0.0300) * ease(np.abs(p[:, 1] + 0.010) / 0.0350)  # none at the sides, where front and back meet


def under_shirt(legs: Piece) -> Piece:
    """The jeans without what the shirt hides; what is left of it there lies close to him, so that it never comes through."""
    deep = 0.0125 * ease((legs.points[:, 2] - 0.7420) / 0.0400)
    legs.points = legs.points - legs.normals * deep[:, None]
    return only(legs, (legs.points[legs.faces][:, :, 2] < 0.8250).any(1))


def clear_of_jeans(p: np.ndarray, f: np.ndarray) -> np.ndarray:
    """The cloth pushed out where it lies close over the jeans, so that they never come through it."""
    for _ in range(4):
        near = wear.trouser_field(p, 0.013, 0.020, 0.028) - 0.0040 - 0.0040 * ease((0.9400 - p[:, 2]) / 0.0800)
        p = p + smooth_normals(p, f) * np.clip(-near, 0.0, 0.0060)[:, None]
    return p


def collar_line(turn: np.ndarray) -> np.ndarray:
    """How high the collar's fold lies at each turn round the neck (0 before): its front ends dip down to the open strip."""
    return SLIT[2] + 0.0190 * ease((np.abs(turn) - 0.45) / 1.70) - 0.0080 * ease((0.66 - np.abs(turn)) / 0.30)


def soft_shoulders(piece: Piece, wide: float = 0.120, beyond: float = 0.010) -> Piece:
    """The cloth on top of the shoulders goes over from trunk to arm along a longer way (m, past the joint), or an arm that swings pushes up a knob
    there; under the armpit it stays as it was."""
    p = piece.points
    for s, t in ((1.0, "R"), (-1.0, "L")):
        q = p * vec(s, 1.0, 1.0)
        arms = [k for k in piece.bones if k.endswith("." + t) and k.split(".")[0] in ("upper_arm", "forearm", "hand")]
        old = sum(piece.bones[k] for k in arms)
        new = ease(0.5 + ((q - F.shoulder - vec(beyond, 0.0, 0.0)) @ unit(vec(0.93, 0.0, -0.36))) / wide)
        top = ease((p[:, 2] - F.shoulder[2] + 0.045) / 0.060)
        new = old + (new - old) * top * (q[:, 0] > 0.0)
        for k in arms:
            piece.bones[k] = np.where(old > 1e-6, piece.bones[k] / np.maximum(old, 1e-6), float(k.startswith("upper_arm"))) * new
        for k in ("hips", "spine", "chest", "neck", "head"):
            if k in piece.bones:
                rest = 1.0 - old
                piece.bones[k] = np.where(rest > 1e-6, piece.bones[k] / np.maximum(rest, 1e-6), float(k == "chest")) * (1.0 - new)
    return piece


def polo() -> list:
    """A dark polo, its top button open: the collar lies on the neck and folds down over the shoulders; where it opens the strip with the
    buttons begins."""
    from folk_cloth import cut_away
    from folk_wardrobe import strap
    low, half, high = SLIT
    all_round = np.linspace(-math.pi, math.pi, 73)
    neck_wide = np.array([np.hypot(at[0], at[1] + 0.0140) for t in all_round for at in neck_loop(np.array([t]), float(collar_line(np.array([t]))[0]))])

    def opening(p: np.ndarray) -> np.ndarray:  # above 0 where there is no cloth
        turn = turn_of(p)
        neck_hole = p[:, 2] - collar_line(turn) - 0.0045 + 0.0145 * ease((np.abs(turn) - 0.34) / 0.26)  # higher under the collar's two ends: there it sags
        # No farther out than the collar covers, or skin would show where the shoulders run out flat.
        neck_hole = np.minimum(neck_hole, np.interp(turn, all_round, neck_wide) + 0.0110 - np.hypot(p[:, 0], p[:, 1] + 0.0140))
        slit = np.where(p[:, 1] > 0.0, half * (p[:, 2] - low) / (high - low) - np.abs(p[:, 0]), -1.0)
        return np.maximum(neck_hole, slit)
    him = sdf.solid(stands, (-0.42, -0.20, 0.02), (0.42, 0.20, 1.30), 0.011)[:2]
    p, f = wear.sewn_top(0.0, 0.0, (0.0, 0.0, 0.0), SLEEVE, 0.755, 0.030, bend=7.0, weight=0.8, open_front=opening, shape=(shirt_trunk, shirt_sleeve), on_body=him, sleeve_low=0.965)
    turn = turn_of(p)  # what still stands up over the collar's front once it has fallen
    p, f = cut_away(p, f, np.where(np.abs(turn) < 0.80, np.minimum(p[:, 2] - collar_line(turn) + 0.0006, np.interp(turn, all_round, neck_wide) + 0.0110 - np.hypot(p[:, 0], p[:, 1] + 0.0140)), -1.0))
    p = p + smooth_normals(p, f) * folds(p)[:, None]
    p = clear_of_jeans(p, f)
    top = wear.worn("top", p, f, "top", 2400, even=0.70, paint="plain_top", lining=0.020)
    soft_shoulders(top)
    outer = top.faces[(top.extra["inside"][top.faces] < 0.5).all(1)]  # the lining would throw jagged shadows on the hems
    used = np.unique(outer)
    top.thrower = (used, np.searchsorted(used, outer))
    out = [top] + collar(top)

    def before(xz: list) -> tuple:  # where the shirt's front is (never through the neck's opening onto its back)
        at, n = wear.shot_on(top.high[0], top.high[1], np.array([(x, 0.3, z) for x, z in xz]), np.tile(vec(0.0, -1.0, 0.0), (len(xz), 1)))
        front = at[:, 1] > 0.0
        return at[front], n[front]
    for s in (-1.0, 1.0):  # the strip's two halves, folded open, up to where the shirt ends under the collar
        out.append(strap(top, before([(s * (half * k + (0.0042 if k else 0.0032)), low + (high - low) * k) for k in (0.0, 0.16, 0.32, 0.48, 0.64, 0.69, 0.73)])[0], 0.0052, "top", 0.0018, "placket", "strap", 7))
    begins = before([(0.0, z) for z in np.arange(low + 0.0060, low - 0.0200, -0.0005)])[0][0, 2]  # the V's point, wherever the cloth came to lie
    out.append(strap(top, before([(0.0, z) for z in (begins, 1.160, 1.120, 1.090)])[0], 0.0100, "top", 0.0024, "placket", "strap", 10))
    for q, m in zip(*before([(0.0, z) for z in (1.172, 1.124)])):
        if not np.isnan(q).any():
            m = m if m[1] > 0 else -m
            out.append(wear.button(q + m * 0.0026, m, 0.0048, "fixed", "button_dark"))
    return out


def collar(on: Piece) -> list:
    """The collar: one leaf round the neck, close to it, that folds and lies down on the shirt to two points."""
    from folk_wardrobe import on_cloth
    n = 45
    a = np.linspace(-1.0, 1.0, n) * (math.pi - 0.28)  # 0 behind; it ends where the open strip runs up under it: one line on each side
    turn = np.where(a >= 0.0, math.pi - a, -math.pi - a)  # 0 before
    z = collar_line(turn)
    on_neck = lambda lower: np.concatenate([neck_loop(turn[i:i + 1], float(z[i] - lower[i])) for i in range(n)])
    skin = on_neck(0.0 * z)
    deep = 0.0170 * (1.0 - 0.80 * ease((np.abs(a) - 2.10) / 0.60))  # how far it reaches down inside: hardly at its two points, where that would show
    out = unit((skin - vec(0.0, -0.0140, 0.0)) * vec(1.0, 1.0, 0.0))
    front = ease((np.abs(a) - 1.60) / 1.10)
    wide = 0.0370 + 0.0190 * front
    rows = [on_neck(deep) + out * 0.0026, on_neck(deep * 0.3) + out * 0.0032, skin + out * 0.0040, skin + out * 0.0070 + vec(0.0, 0.0, 0.0008)]
    fall = unit(out * vec(1.0, 1.0, 0.0) + vec(0.0, 0.0, -1.0) * (0.50 + 0.75 * front)[:, None])
    for share, lift in ((0.20, 0.0074), (0.45, 0.0068), (0.72, 0.0058), (0.95, 0.0042), (1.0, -0.0014)):
        at, nn = on_cloth(on, skin + fall * (wide * share)[:, None])
        rows.append(at + nn * lift)
    rows = np.array(rows)
    piece = ribbon("collar_round", rows, "top", 1.1, "collar_round", vec(0.0, 0.0, 1.0))
    if (piece.normals.reshape(rows.shape)[5] * (rows[5] - vec(0.0, -0.0140, 1.1200))).sum() < 0:
        piece.faces, piece.normals = piece.faces[:, ::-1].copy(), -piece.normals
    piece.extra["stitch"] = np.repeat(np.array([0.02, 0.02, 0.02, 0.02, 0.014, 0.010, 0.006, 0.0025, 0.0]), n)
    piece.bones = skin_weights(piece.points, np.zeros(len(piece.points)))
    return [soft_shoulders(piece)]
