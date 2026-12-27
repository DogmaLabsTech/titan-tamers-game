"""Builds Voltjaw (the armoured storm beast, Sparkit's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_voltjaw.py -- \
      --out assets/titans/voltjaw.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields and the tufts in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a hulking, low-slung beast in armour, its shoulders the highest thing on it; a huge head thrust forward, jaws
flung wide, a lime lower jaw like a shovel, ragged teeth, lightning in its throat; angry cyan eyes under lime brows; small
pointed ears, orange inside. Four bands of plate over its back, the front two blue with lime edges, the back two lime with
orange edges; a big round blue plate on each shoulder and thigh, a lightning bolt on each; a lime collar over the shoulder;
a lime and orange belly; cuffs of blue and lime on its forelegs; big blue paws with yellow claws; and a tail that blazes up
like a flame, blue, edged in lime, orange behind. About 1.59 m tall to the tip of its tail (1.62 m at rest); front faces -Y.

Head, body, plates, cuffs and tail are smooth fields (section 1): each plate is the body's own field a little further out, cut
to its outline, so it follows the body and stands off it by its thickness. The same fields paint it (section 2): every point
of the skin belongs to the part whose field is nearest, and where two parts are equally near runs a dark line, as on the card.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import storm_kit as st  # noqa: E402
import titan_kit as k  # noqa: E402

TITAN_ID = "voltjaw"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.02, 0.62, 0.80), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.55, 0.98, 1.0), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.004, 0.006, 0.030), 0.6, 0.0, 0.0),
    "M_Nose": ((1.0, 1.0, 1.0), 0.30, 0.0, 0.0),  # painted by vertex
    "M_Spark": ((0.02, 0.42, 1.0), 0.3, 0.0, 1.7),
    "M_SparkHeart": ((0.85, 1.0, 0.45), 0.3, 0.0, 1.4),
    "M_Tooth": ((1.0, 1.0, 1.0), 0.35, 0.0, 0.0),  # painted by vertex
    "M_Claw": ((1.0, 1.0, 1.0), 0.40, 0.0, 0.0),  # painted by vertex
}

HEAD = Vector((0.0, -0.620, 0.945))
FRONT = [(0.430, -0.160, 0.740), (0.468, -0.105, 0.455), (0.470, -0.200, 0.120), (0.470, -0.400, 0.03)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.330, 0.450, 0.660), (0.355, 0.395, 0.400), (0.360, 0.490, 0.115), (0.360, 0.330, 0.03)]  # hip, knee, hock, toe
TAIL = [(0.0, 0.640, 0.780), (0.0, 0.830, 0.790), (0.0, 0.970, 0.935), (0.0, 0.985, 1.130), (0.0, 0.950, 1.330), (0.0, 1.010, 1.490), (0.0, 1.170, 1.590)]
TAIL_R = [0.080, 0.110, 0.180, 0.205, 0.165, 0.090, 0.006]
CELL = 0.0155  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 19900


# ---- 1. the shape, as fields -----------------------------------------------------------------
def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: it is the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def cut(a: np.ndarray, *walls, soft: float = 0.012) -> np.ndarray:
    """A shape cut off where any of the walls is over 0, the rim rounded `soft` wide."""
    for wall in walls:
        a = -f.melt(-a, -wall, soft)
    return a


def torso_field(p: np.ndarray) -> np.ndarray:
    """A great barrel of a chest under a hump of shoulders, falling away to the rump."""
    d = ball(p, (0.0, -0.120, 0.720), (0.405, 0.390, 0.365))
    d = f.melt(d, ball(p, (0.0, -0.070, 0.945), (0.325, 0.325, 0.262)), 0.12)
    d = f.melt(d, ball(p, (0.0, 0.190, 0.700), (0.340, 0.320, 0.310)), 0.12)
    d = f.melt(d, ball(p, (0.0, 0.430, 0.645), (0.295, 0.265, 0.275)), 0.12)
    d = f.melt(d, ball(p, (0.0, -0.310, 0.530), (0.300, 0.250, 0.250)), 0.10)
    return f.melt(d, ball(p, (0.0, -0.420, 0.840), (0.275, 0.240, 0.240)), 0.10)


# The bands of plate over its back: from, to (along it), how far down its side the point of each comes, how thick
BANDS = [(-0.440, -0.130, 0.700, 0.046), (-0.130, 0.105, 0.640, 0.040), (0.105, 0.290, 0.500, 0.033), (0.290, 0.470, 0.500, 0.027)]


def along(p: np.ndarray) -> np.ndarray:
    """How far back on it a point lies, the bands' edges leaning back as they come down its sides."""
    return p[:, 1] - 0.22 * (1.05 - p[:, 2])


def band_fields(p: np.ndarray, torso: np.ndarray) -> list:
    s, out = along(p), []
    for a, b, low, thick in BANDS:
        mid, half = (a + b) / 2, (b - a) / 2
        u = np.clip((s - a) / (b - a), 0.0, 1.0)
        out.append(cut(torso - thick * (0.35 + 0.90 * u), np.abs(s - mid) - half + 0.004, low + 0.55 * np.abs(s - mid) - p[:, 2], soft=0.020))
    return out


PAULDRON, PAULDRON_HALF = Vector((0.460, -0.170, 0.670)), (0.178, 0.240, 0.244)
THIGH, THIGH_HALF = Vector((0.345, 0.440, 0.575)), (0.145, 0.205, 0.250)


def leg_core(q: np.ndarray, leg: list, radii: tuple) -> np.ndarray:
    return f.tube(q, [leg[0], leg[1], (leg[2][0], leg[2][1], 0.10)], list(radii), steps=8)


def paw_field(q: np.ndarray, x: float, y: float, size: float) -> np.ndarray:
    """A broad paw of three knuckled toes."""
    d = ball(q, (x, y, 0.066 * size), (0.140 * size, 0.158 * size, 0.080 * size))
    toes = np.minimum.reduce([ball(q, (x + dx * size, y - ahead * size, 0.056 * size), (0.047 * size, 0.080 * size, 0.062 * size)) for dx, ahead in ((-0.085, 0.105), (0.0, 0.130), (0.085, 0.105))])
    return f.melt(d, toes, 0.014)


def limb_fields(p: np.ndarray) -> dict:
    q = both(p)
    fore, hind = leg_core(q, FRONT, (0.145, 0.142, 0.130)), leg_core(q, HIND, (0.130, 0.108, 0.092))
    vee = 0.30 * np.abs(q[:, 0] - FRONT[2][0])
    collar = cut(ball(q, PAULDRON + Vector((-0.030, 0.0, 0.010)), (0.190, 0.280, 0.286)), 0.765 - q[:, 2])
    return {
        "foreleg": fore, "hindleg": hind,
        "pauldron": ball(q, PAULDRON, PAULDRON_HALF), "thigh": ball(q, THIGH, THIGH_HALF), "collar": collar,
        "cuff_blue": cut(fore - 0.024, q[:, 2] - 0.405, 0.300 + vee - q[:, 2]),
        "cuff_lime": cut(fore - 0.024 - 0.10 * np.clip(0.28 - q[:, 2], 0.0, 0.14), q[:, 2] - 0.297 - vee, 0.172 - q[:, 2]),
        "cuff_hind": cut(hind - 0.024, q[:, 2] - 0.312, 0.160 - q[:, 2]),
        "forepaw": paw_field(q, FRONT[2][0], -0.280, 1.22), "hindpaw": paw_field(q, HIND[2][0], 0.430, 1.00),
    }


LIP_BACK, LIP_FRONT = 0.848, 0.785  # how high the edge of its upper jaw runs, at the cheek and at the front
JAW = [(0.255, -0.580, 0.950), (0.290, -0.600, 0.850), (0.288, -0.670, 0.690), (0.262, -0.810, 0.548), (0.205, -0.955, 0.484), (0.110, -1.050, 0.462), (0.0, -1.066, 0.458)]
JAW_R = [0.040, 0.086, 0.112, 0.110, 0.094, 0.082, 0.080]


def lip(y: np.ndarray) -> np.ndarray:
    return np.interp(y, [-1.12, -0.70], [LIP_FRONT, LIP_BACK])


def head_fields(p: np.ndarray) -> dict:
    q = both(p)
    skull = ball(p, HEAD, (0.312, 0.280, 0.225))
    skull = f.melt(skull, ball(q, (0.212, -0.630, 0.900), (0.145, 0.205, 0.155)), 0.05)  # its cheeks
    skull = f.melt(skull, ball(p, (0.0, -0.880, 0.940), (0.180, 0.265, 0.132)), 0.06)  # the bridge of its muzzle
    puff = f.melt(ball(q, (0.118, -0.990, 0.880), (0.128, 0.150, 0.122)), ball(q, (0.155, -0.885, 0.872), (0.112, 0.130, 0.084)), 0.04)
    roof = np.where(p[:, 1] < -0.52, lip(p[:, 1]) - p[:, 2], -1.0)  # its upper jaw is cut off flat, open below
    arch = ball(p, (0.0, -0.900, 0.785), (0.150, 0.205, 0.066))
    skull, puff = (cut(x, roof, -arch, soft=0.022) for x in (skull, puff))
    brow = f.tube(q, [(0.040, -0.905, 1.008), (0.130, -0.862, 1.052), (0.206, -0.768, 1.092), (0.234, -0.660, 1.096)], [0.034, 0.046, 0.048, 0.028], steps=8)
    jaw = f.tube(q, JAW, JAW_R, steps=16)
    jaw = f.melt(jaw, ball(p, (0.0, -0.850, 0.470), (0.235, 0.230, 0.064)), 0.03)
    bevel = (q[:, 0] - 0.338 + 0.60 * (0.470 - q[:, 2])) / 1.17  # flat faces, as a plate has
    jaw = cut(jaw, q[:, 0] - 0.362, -1.118 - q[:, 1], 0.398 - q[:, 2], bevel, (q[:, 0] - q[:, 1] - 1.285) / 1.42, (-q[:, 1] - 1.085 + 0.75 * (0.470 - q[:, 2])) / 1.25, soft=0.012)
    throat = f.melt(ball(p, (0.0, -0.490, 0.710), (0.265, 0.195, 0.230)), ball(p, (0.0, -0.590, 0.540), (0.240, 0.230, 0.140)), 0.05)
    throat = f.melt(throat, ball(q, (0.205, -0.590, 0.690), (0.095, 0.115, 0.170)), 0.04)
    gullet = ball(p, (0.0, -0.760, 0.690), (0.145, 0.215, 0.215))  # the glowing walls of its mouth, so nobody looks through it from the side
    gullet = cut(gullet, -ball(p, (0.0, -0.960, 0.680), (0.108, 0.190, 0.135)), soft=0.020)
    return {"gullet": gullet, "skull": skull, "puff": puff, "brow": brow, "jaw": jaw, "throat": throat, "ear": ear_field(q)}


EAR = f.Tuft((0.215, -0.520, 1.105), (0.50, -0.90, 0.25), (0.55, 0.40, 1.0), 0.225, 0.092, 0.044, lift=0.0)
EAR_IN = f.Tuft((0.226, -0.552, 1.127), (0.50, -0.90, 0.25), (0.55, 0.40, 1.0), 0.168, 0.058, 0.036, lift=0.0)


def ear_field(q: np.ndarray) -> np.ndarray:
    return -f.melt(-EAR.field(q), EAR_IN.field(q), 0.012)


# The locks of its tail: where along it (0 to 1), which way round it (0 behind, 90 its left, 180 in front), length, width, how far they stand off
LOCKS = [  # long, few, and curved: a flame, no cone
    (0.14, 0, 0.40, 0.105, 24), (0.30, 0, 0.44, 0.108, 17), (0.47, 0, 0.42, 0.096, 13), (0.65, 0, 0.32, 0.070, 11),
    (0.22, 52, 0.42, 0.100, 14), (0.42, 52, 0.42, 0.096, 11), (0.63, 48, 0.32, 0.068, 10),
    (0.22, -52, 0.42, 0.100, 14), (0.42, -52, 0.42, 0.096, 11), (0.63, -48, 0.32, 0.068, 10),
    (0.46, 180, 0.40, 0.088, 13), (0.34, 116, 0.42, 0.092, 9), (0.34, -116, 0.42, 0.092, 9), (0.58, 116, 0.34, 0.070, 10), (0.58, -116, 0.34, 0.070, 10),
]


def tail_line(t: float) -> tuple:
    """(the middle of its tail at a share of the way, the way it runs there, its thickness)."""
    share = np.linspace(0.0, 1.0, len(TAIL))
    got = [f.Curve(list(zip(share, [q[i] for q in TAIL]))).at(np.array([t])) for i in range(3)]
    way = Vector([float(g[1][0]) for g in got]).normalized()
    return Vector([float(g[0][0]) for g in got]), way, float(f.Curve(list(zip(share, TAIL_R))).at(np.array([t]))[0][0])


def grow_tail() -> list:
    out = []
    for t, turn, length, width, lift in LOCKS:
        at, way, r = tail_line(t)
        side_ = Vector((1.0, 0.0, 0.0))
        behind = side_.cross(way) * -1.0
        if behind.y < 0 and abs(behind.y) > 0.3:
            behind = -behind
        a = math.radians(turn)
        off = behind * math.cos(a) + side_ * math.sin(a)
        out.append(f.Tuft(at + off * r * 0.86, off, way, length, width, width * 0.60, lift, bend=0.24, sway=0.10 * math.sin(a)))
    return out


GROWN = grow_tail()


def tail_field(p: np.ndarray) -> np.ndarray:
    d = np.full(len(p), 1.0)
    near = (p[:, 1] > 0.50) & (np.abs(p[:, 0]) < 0.45)
    q = p[near]
    e = f.tube(q, TAIL, TAIL_R, steps=44)
    for tuft in GROWN:
        e = f.melt(e, tuft.field(q), 0.040)
    d[near] = e
    return d


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    torso = torso_field(p)
    out = {"torso": torso, "tail": tail_field(p), **limb_fields(p), **head_fields(p)}
    out.update({f"band{i}": b for i, b in enumerate(band_fields(p, torso))})
    return out


SOFT = {"puff": 0.012, "brow": 0.014, "jaw": 0.016, "throat": 0.020, "gullet": 0.020, "ear": 0.020, "tail": 0.030, "foreleg": 0.020, "hindleg": 0.020, "forepaw": 0.012, "hindpaw": 0.012}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = f.melt(parts.pop("torso"), parts.pop("skull"), 0.030)
    for name, part in parts.items():
        d = f.melt(d, part, SOFT.get(name, 0.007))
    return -f.melt(-d, p[:, 2], 0.012)  # flat soles, their rim rounded


def build_body() -> bpy.types.Object:
    body = f.skin_of("Voltjaw", body_field, (-0.68, -1.20, -0.03), (0.68, 1.50, 1.68), CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
CYAN, AZURE, INDIGO = np.array((0.000, 0.255, 0.700)), np.array((0.000, 0.080, 0.560)), np.array((0.006, 0.014, 0.240))
LIME_PALE, LIME, LIME_DEEP = np.array((0.460, 0.640, 0.004)), np.array((0.290, 0.440, 0.000)), np.array((0.250, 0.290, 0.000))
ORANGE, ORANGE_DEEP = np.array((0.850, 0.095, 0.000)), np.array((0.480, 0.036, 0.000))
INK = np.array((0.004, 0.006, 0.040))
LINE = 0.0100  # how wide the dark lines between its plates are (m)


def step(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def blue(v: np.ndarray) -> np.ndarray:
    """Its blue, in the card's three flat tones, each only a little lighter towards its top: from the bright top of a plate (1) to its dark foot (0)."""
    c = blend(np.broadcast_to(INDIGO, (len(v), 3)), AZURE, 0.35 * step(-0.10, 0.24, v) + 0.65 * step(0.23, 0.26, v))
    return blend(c, CYAN, 0.45 * step(0.30, 0.70, v) + 0.55 * step(0.69, 0.72, v))


def lime(v: np.ndarray, turn: float = 0.30, soft: float = 0.012) -> np.ndarray:
    """Its lime in flat tones: pale along the top of a plate, a deeper one low on it, orange below `turn`."""
    c = blend(np.broadcast_to(LIME, (len(v), 3)), LIME_PALE, 0.8 * step(0.80, 0.83, v))
    c = blend(c, LIME_DEEP, 0.75 * step(turn + 0.175, turn + 0.145, v))
    c = blend(c, ORANGE, step(turn + soft, turn - soft, v))
    return blend(c, ORANGE_DEEP, 0.8 * step(turn - 0.17, turn - 0.20, v))


def jag(x: np.ndarray, high: float, wide: float) -> np.ndarray:
    """A ragged edge, as the shade on the card's plates has: slow slopes and sudden drops, `high` tall, about `wide` apart."""
    return high * ((x / wide) % 1.0 + 0.5 * ((x / wide * 1.7 + 0.3) % 1.0) - 0.75)


BOLT = np.array([(0.10, 1.0), (-0.42, -0.12), (-0.03, -0.07), (-0.28, -1.0), (0.48, 0.22), (0.08, 0.16)])


def in_shape(corners: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """How deep inside a drawn shape each spot lies (under 0 outside)."""
    best, inside = np.full(len(x), np.inf), np.zeros(len(x), bool)
    for (ax, ay), (bx, by) in zip(corners, np.roll(corners, -1, axis=0)):
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0.0, 1.0)
        best = np.minimum(best, np.hypot(x - ax - t * ex, y - ay - t * ey))
        inside ^= ((ay > y) != (by > y)) & (x < (by - ay and (bx - ax) * (y - ay) / (by - ay)) + ax)
    return np.where(inside, best, -best)


EYE_WAY = (0.182, -0.245, 0.058)  # from HEAD, the left eye's (+X)

MOUTH_BOLT = np.array([(0.10, 1.0), (-0.30, 0.42), (-0.04, 0.46), (-0.34, -0.10), (-0.05, -0.04), (-0.30, -1.0), (0.32, 0.10), (0.06, 0.08), (0.34, 0.60), (0.08, 0.60)])

# Its bolts: (the part it is on, a point it is drawn round, the way out, tall (half, m), wide (against the card's), turn (degrees), colour)
BOLTS = [
    ("pauldron", PAULDRON, (1.0, -0.10, 0.10), 0.205, 0.95, 8, LIME), ("thigh", THIGH + Vector((0, 0, 0.03)), (1.0, 0.0, 0.10), 0.190, 0.85, -8, LIME),
    ("band0", Vector((0.0, -0.285, 0.97)), (1.0, 0.0, 0.55), 0.120, 0.85, -14, LIME), ("band1", Vector((0.0, -0.030, 0.95)), (1.0, 0.0, 0.55), 0.110, 0.80, -10, LIME),
    ("torso", Vector((0.0, -0.330, 0.55)), (0.42, -1.0, -0.20), 0.130, 0.7, 30, CYAN),
    ("skull", Vector((0.0, -0.640, 0.90)), (1.0, -0.15, 0.05), 0.095, 0.75, -38, LIME), ("tail", Vector((0.0, 0.975, 1.14)), (1.0, -0.25, 0.05), 0.150, 0.8, 10, LIME),
    ("skull", Vector((0.0, -0.690, 0.95)), (0.0, -0.40, 1.0), 0.115, 0.95, 12, LIME),
]


GLINTS = [  # (the part, a point it is drawn round, the way out, half across and half up (m), turn)
    ("pauldron", PAULDRON + Vector((0, -0.105, 0.085)), (1.0, -0.4, 0.3), (0.024, 0.075), -32), ("thigh", THIGH + Vector((0, -0.095, 0.105)), (1.0, -0.3, 0.3), (0.022, 0.070), -28),
    ("cuff_blue", Vector((0.470, -0.18, 0.330)), (0.70, -0.8, 0.0), (0.012, 0.100), -6), ("cuff_lime", Vector((0.470, -0.20, 0.240)), (0.70, -0.8, 0.0), (0.012, 0.100), -6),
    ("puff", Vector((0.0, -0.94, 0.925)), (0.9, -0.5, 0.5), (0.055, 0.012), 20), ("collar", Vector((0.46, -0.20, 0.93)), (0.8, -0.5, 0.9), (0.050, 0.012), 18), ("skull", Vector((0.0, -0.60, 0.97)), (0.75, -0.1, 0.8), (0.050, 0.013), -10),
]


def across(nrm: Vector, turn: float) -> tuple:
    """The two ways along the skin at a mark, turned by `turn` degrees: across it, and up it."""
    nrm = nrm.normalized()
    x = Vector((0, 0, 1)).cross(nrm)
    x = x.normalized() if x.length > 1e-3 else Vector((1, 0, 0))
    y, a = nrm.cross(x), math.radians(turn)
    return x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line, light of its own) at points of the skin, from the parts' own fields."""
    q, side_ = both(p), np.sign(p[:, 0])
    nq = np.stack([n[:, 0] * side_, n[:, 1], n[:, 2]], axis=1)
    parts = part_fields(p)
    names = list(parts)
    d = np.stack([parts[name] for name in names], axis=1)
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    owner = order[:, 0]
    x, y, z = q.T
    up = nq[:, 2]
    colour, glow = np.zeros((len(p), 3)), np.zeros((len(p), 3))
    on = {name: owner == i for i, name in enumerate(names)}
    s = along(p)

    def lay(name: str, what: np.ndarray) -> None:
        colour[on[name]] = what[on[name]]

    ripple = jag(q @ np.array((0.6, 1.0, 0.25)), 0.07, 0.115)
    lay("skull", blue(0.40 + 0.38 * up + 0.9 * (z - 0.96) + ripple))
    lay("puff", lime(0.60 + 0.34 * up + 2.0 * (z - 0.88) + 0.6 * ripple, 0.34))
    lay("brow", lime(0.55 + 0.45 * up, 0.24))
    middle = np.interp(z, [v[2] for v in JAW[::-1]], [v[1] for v in JAW[::-1]])
    # its jaw: a plate of flat planes, orange under its chin and along its back edge
    lay("jaw", lime(np.where(z > 0.56, 0.62 + 3.4 * (middle - y + 0.018) + 0.10 * up, 0.62 + 0.40 * up - 0.10 * (nq[:, 0] > 0.55)) + np.where((z > 0.56) | (np.abs(nq[:, 0]) > 0.6), 0.6, 0.0) * ripple, 0.36))
    lay("throat", blue(0.10 + 0.2 * up))
    lay("ear", blue(0.35 + 0.9 * (z - 1.10)))
    seams = np.min([np.abs(p[:, 1] + 0.10 * np.abs(x) / 0.3 - at) for at in (-0.36, -0.06, 0.20, 0.40)], axis=0)  # its belly is plates too
    belly = step(0.63, 0.612, z + 0.10 * np.clip(y, 0, 1))
    low = lime(0.50 + 1.5 * (z - 0.46) - 1.0 * np.abs(x) + 0.25 * (y < -0.30) + ripple, 0.34)
    lay("torso", blend(blue(0.06 + 0.25 * up), low, belly))
    for i, (a, b, bottom, _) in enumerate(BANDS):
        u = (s - a) / (b - a)
        v = np.clip((z - bottom) / (1.20 - 0.12 * i - bottom), 0, 1)
        if i < 2:
            c = blue(0.10 + 0.80 * v + jag(p[:, 1] + 0.4 * p[:, 2], 0.10, 0.090))
            c = blend(c, lime(0.30 + 0.9 * v, 0.55), step(0.80, 0.815, u))
        else:
            c = lime(0.24 + 0.80 * v + 0.34 * (0.5 - u) + 0.7 * ripple, 0.32)
        lay(f"band{i}", c)
    lay("pauldron", blue(0.50 + (z - PAULDRON.z) / 0.244 * 0.46 + 0.8 * jag(q[:, 1] - 0.5 * z, 0.10, 0.130)))
    lay("thigh", blue(0.50 + (z - THIGH.z) / 0.250 * 0.46 + 0.8 * jag(q[:, 1] - 0.5 * z, 0.10, 0.130)))
    lay("collar", lime(0.56 + 0.40 * up, 0.12))
    lay("foreleg", blue(0.46 + 0.1 * up))  # one blue all over: it is what shows when a joint opens
    lay("hindleg", blue(0.46 + 0.1 * up))
    lay("cuff_blue", blue(0.52 + 2.4 * (z - 0.36) - 0.35 * nq[:, 1]))
    lay("cuff_lime", lime(0.60 + 1.2 * (z - 0.23) - 0.45 * nq[:, 1] + 0.5 * jag(z, 0.10, 0.060), 0.34))
    lay("cuff_hind", lime(0.56 + 1.2 * (z - 0.23) + 0.45 * nq[:, 1] + 0.5 * jag(z, 0.10, 0.060), 0.34))
    for name, h in (("forepaw", 0.15), ("hindpaw", 0.13)):
        lay(name, blue(0.10 + 0.52 * z / h + 0.16 * up))
    # its tail: each lock one colour, as the card's flame is: blue in front, lime at its edges, orange behind
    m = np.nonzero(on["tail"])[0]
    if len(m):
        r = p[m]
        core = f.tube(r, TAIL, TAIL_R, steps=44)
        locks = np.stack([tuft.field(r) for tuft in GROWN] + [core + 0.004], axis=1)
        mine = np.argmin(locks, axis=1)
        high = np.clip((r[:, 2] - 0.70) / 0.85, 0.0, 1.0)
        c = blend(blend(np.broadcast_to(INDIGO, (len(m), 3)), AZURE, step(0.0, 0.40, high)), CYAN, step(0.25, 1.0, high))  # no tones here: a flame runs through its colours
        behind = (r[:, 1] - np.interp(r[:, 2], [q_[2] for q_ in TAIL[1:]], [q_[1] for q_ in TAIL[1:]])) / 0.18
        c = blend(c, np.broadcast_to(LIME, c.shape), step(0.40, 0.46, behind))
        c = blend(c, np.broadcast_to(ORANGE, c.shape), step(0.78, 0.84, behind))
        grown = np.zeros(len(m))  # 0 at a lock's root, where it lies in the tail
        for i, (_, turn, *_rest) in enumerate(LOCKS):
            on_it = mine == i
            t = GROWN[i].share(r[on_it])
            if turn == 0:
                hue = blend(np.broadcast_to(ORANGE_DEEP, (len(t), 3)), ORANGE, step(0.10, 0.45, t))
                hue = blend(hue, LIME, step(0.70, 0.95, t))
            elif abs(turn) < 60:
                hue = blend(np.broadcast_to(LIME, (len(t), 3)), LIME_PALE, step(0.40, 0.95, t))
            else:
                hue = blend(c[on_it], CYAN * 1.15, step(0.25, 0.95, t))
            c[on_it] = hue
            grown[on_it] = step(0.10, 0.20, t)
        ranked = np.sort(locks, axis=1)
        crease = step(0.007, 0.001, ranked[:, 1] - ranked[:, 0]) * grown
        colour[m] = blend(c, c * 0.72, crease)
    # the open mouth: dark, a cold light deep in it
    inside = (y < -0.50) & (z < lip(p[:, 1]) + 0.045) & (z > 0.44) & (ball(p, (0.0, -0.810, 0.650), (0.222, 0.350, 0.235)) < 0.012) & (on["throat"] | on["skull"] | on["puff"] | on["jaw"]) | on["gullet"]
    deep = step(-0.92, -0.68, p[:, 1])
    m_colour = blend(blend(np.broadcast_to(INK * 2.0, colour.shape), INDIGO, step(0.0, 0.6, deep)), CYAN * 0.8, step(0.55, 1.0, deep))
    colour[inside] = m_colour[inside]
    glow[inside] = (np.array((0.0, 0.32, 0.60)) * step(0.45, 1.0, deep)[:, None])[inside]
    wall = np.nonzero(on["gullet"] & (np.abs(p[:, 0]) > 0.072))[0]  # a bolt on each wall of its mouth, as on the card
    rel = (q[wall] - np.array((0.0, -0.800, 0.690)))
    tilt = math.radians(-52)
    along_, across_ = rel[:, 1] * math.sin(tilt) + rel[:, 2] * math.cos(tilt), rel[:, 1] * math.cos(tilt) - rel[:, 2] * math.sin(tilt)
    deepness = in_shape(MOUTH_BOLT, across_ / 0.165, along_ / 0.165) * 0.165
    halo, core = step(-0.020, -0.008, deepness), step(-0.001, 0.001, deepness)
    colour[wall] = blend(blend(colour[wall], CYAN * 1.2, halo), np.array((0.80, 0.95, 0.25)), core)
    glow[wall] += np.array((0.0, 0.30, 0.55)) * halo[:, None] * (1 - core)[:, None] + np.array((0.55, 0.75, 0.10)) * core[:, None]
    socket = on["skull"] & (np.linalg.norm((q - np.array(HEAD) - np.array(EYE_WAY) / np.linalg.norm(EYE_WAY) * 0.268) * np.array((1.0, 0.8, 1.5)), axis=1) < 0.104)
    colour[socket] = ORANGE  # round its eyes
    hollow = np.where(on["ear"], EAR_IN.field(q), 1.0)
    colour[hollow < 0.002] = ORANGE
    colour[(hollow >= 0.002) & (hollow < 0.009)] = INK
    for name, at, way, tall, wide, turn, tint in BOLTS:
        mine = np.nonzero(on[name] & ~inside)[0]
        ax, ay = (np.array(v) for v in across(Vector(way), turn))
        rel = (q if way[0] else p)[mine] - np.array(at)
        deepness = in_shape(BOLT * np.array((wide, 1.0)), rel @ ax / tall, rel @ ay / tall) * tall
        edge, core = step(-0.0115, -0.0095, deepness), step(-0.0008, 0.0008, deepness)
        colour[mine] = blend(blend(colour[mine], INDIGO, edge), tint, core)  # a dark edge: it stays sharp on the bright blue
        glow[mine] += (np.array((0.24, 0.36, 0.0)) if tint is LIME else np.array((0.0, 0.10, 0.16))) * core[:, None]
    for name, at, way, half, turn in GLINTS:  # the light on its plates, drawn on as the card draws it
        mine = np.nonzero(on[name])[0]
        ax, ay = (np.array(v) for v in across(Vector(way), turn))
        rel = (q if way[0] else p)[mine] - np.array(at)
        deepness = in_shape(np.array([(-0.6, -1.0), (0.9, -0.7), (0.6, 1.0), (-0.9, 0.75)]), rel @ ax / half[0], rel @ ay / half[1])  # a sliver with corners
        colour[mine] = blend(colour[mine], np.array((0.45, 0.80, 1.0)) if name in ("pauldron", "thigh", "cuff_blue", "skull") else np.array((0.75, 0.90, 0.30)), 0.85 * step(0.0, 0.10, deepness))
    line = step(LINE, LINE * 0.45, second - first)
    quiet = np.zeros(len(p), bool)  # parts that run into one another with no line
    for a, b in (("torso", "throat"), ("skull", "throat"), ("torso", "foreleg"), ("torso", "hindleg"), ("skull", "ear"), ("torso", "skull"), ("foreleg", "cuff_blue"), ("hindleg", "cuff_hind"), ("foreleg", "pauldron"), ("cuff_lime", "foreleg"), ("cuff_lime", "forepaw"), ("cuff_hind", "hindpaw"), ("hindleg", "thigh"), ("gullet", "throat"), ("gullet", "jaw"), ("gullet", "skull"), ("gullet", "puff")):
        ia, ib = names.index(a), names.index(b)
        quiet |= ((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia))
    line = np.where(quiet | inside, 0.0, line)
    for a, b in (("thigh", "band2"), ("thigh", "band3"), ("thigh", "torso"), ("skull", "band0"), ("skull", "collar"), ("pauldron", "band0"), ("pauldron", "torso")):  # these
        ia, ib = names.index(a), names.index(b)  # draw apart as it leaps: a line there is only a shade, or it smears into dark streaks
        line = np.where(((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia)), 0.35 * line, line)
    line = np.maximum(line, step(LINE * 0.8, LINE * 0.4, np.where(on["torso"], np.minimum(np.abs(z + 0.10 * np.clip(y, 0, 1) - 0.621), np.where(belly > 0.5, seams, 1.0)), 1.0)))
    colour = blend(colour, INK, line)
    glow *= (1.0 - line)[:, None]
    glow += colour * 0.16 * (1.0 - line)[:, None]  # a little light of its own: its colours stay as loud as the card's
    return np.clip(colour, 0.0, 1.0), line, glow


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_SIZE = (0.082, 0.050)
SLANT = 25.0
NOSE, NOSE_HALF = Vector((0.0, -1.105, 0.975)), Vector((0.090, 0.060, 0.058))


def glare(ob, at, nrm, out, up) -> None:
    """Narrows a round painted eye to an angry slit: flat along the brow, its corners drawn out to points."""
    layer = ob.data.uv_layers.active.data
    for v in ob.data.vertices:
        rel = v.co - at
        a, b = rel.dot(out) / EYE_SIZE[0], rel.dot(up) / EYE_SIZE[1]
        thin = (1.0 - 0.62 * min(1.0, abs(a)) ** 1.7) * (0.62 if b > 0 else 0.92)
        v.co += up * (b * thin - b) * EYE_SIZE[1]
    for loop in ob.data.loops:
        rel = ob.data.vertices[loop.vertex_index].co - at
        layer[loop.index].uv = (0.5 + rel.dot(out), 0.5 + rel.dot(up))


def cold(eye, sx: float, sy: float) -> None:
    """Paints an eye as the card's: a slit of cyan light, white hot in the middle."""
    colours, uv = eye.data.color_attributes[k.PART_PAINT], eye.data.uv_layers.active.data
    for v, (u, w) in {loop.vertex_index: tuple(uv[loop.index].uv) for loop in eye.data.loops}.items():
        a, b = (u - 0.5) / sx, (w - 0.5) / sy
        r = math.hypot(a, b)
        if r > 0.95:
            continue  # the line round it stays
        c = Vector((0.0, 0.16, 0.46)).lerp(Vector((0.0, 0.52, 0.86)), k.smoothstep(0.96, 0.80, r))
        colours.data[v].color = (*c.lerp(Vector((0.55, 0.96, 1.0)), k.smoothstep(0.66, 0.50, math.hypot(a * 0.95, b * 1.05))), 1.0)


def tooth(root, way, length: float, wide: float, back) -> tuple:
    """A stout, slightly hooked tooth: (bmesh, its colours), cold at the root, white at the point."""
    d = Vector(way).normalized()
    x = (Vector(back) - d * d.dot(Vector(back))).normalized()
    y = d.cross(x)
    bm, colours, rings = bmesh.new(), {}, []
    for t, r in ((-0.18, 1.0), (0.30, 0.82), (0.68, 0.45)):
        ring = []
        for i in range(6):
            a = 2 * math.pi * i / 6
            v = bm.verts.new(Vector(root) + d * length * t + (x * math.cos(a) * 0.80 + y * math.sin(a)) * wide * r + x * 0.10 * length * t * t)
            colours[v] = tuple(Vector((0.03, 0.36, 0.60)).lerp(Vector((0.80, 0.95, 1.0)), k.smoothstep(-0.10, 0.60, t)))
            ring.append(v)
        rings.append(ring)
    tip = bm.verts.new(Vector(root) + d * length + x * 0.10 * length)
    colours[tip] = (1.0, 1.0, 1.0)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(6):
            bm.faces.new((r0[i], r0[(i + 1) % 6], r1[(i + 1) % 6], r1[i]))
    for i in range(6):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 6], tip))
    bm.faces.new(rings[0][::-1])
    return bm, colours


# Its teeth on its own left: (where on the jaw's edge (x, y), length, how wide)
UPPER = [(0.030, -1.085, 0.050, 0.020), (0.076, -1.080, 0.055, 0.022), (0.138, -1.040, 0.130, 0.036), (0.186, -0.970, 0.060, 0.024), (0.212, -0.900, 0.115, 0.034)]
LOWER = [(0.030, -1.050, 0.045, 0.020), (0.078, -1.044, 0.050, 0.022), (0.140, -1.010, 0.105, 0.036), (0.184, -0.955, 0.055, 0.025), (0.214, -0.890, 0.088, 0.033), (0.238, -0.825, 0.058, 0.026)]


def build_teeth(bvh, mats: dict) -> tuple:
    """(the teeth in its upper jaw, the teeth in its lower jaw)."""
    out = []
    for name, row, start, way in (("Upper", UPPER, 0.62, Vector((0, 0, 1))), ("Lower", LOWER, 0.70, Vector((0, 0, -1)))):
        parts = []
        for i, (x, y, length, wide) in enumerate(row):
            for s in (1, -1):
                at, _, _, _ = bvh.ray_cast(Vector((x * s, y, start)), way)
                if at is None:
                    raise RuntimeError(f"no jaw under tooth {name} {i}")
                lean = Vector((0.10 * s * x / 0.2, -0.12 if x < 0.15 else 0.0, 0.0))
                bm, colours = tooth(at, -way + lean, length, wide, Vector((-0.3 * s, 0.6, 0.0)))
                parts.append(k.part(f"{name}Tooth{i}{s}", bm, mats["M_Tooth"], smooth=True, label=f"{name} teeth", group="Mouth", colours=colours))
        out.append(parts)
    return tuple(out)


def build_nose(mats: dict) -> bpy.types.Object:
    """A broad dark blue nose, a cold light along its top."""
    bm = k.ellipsoid(NOSE, NOSE_HALF, (24, 14))
    colours = {}
    for v in bm.verts:
        q = v.co - NOSE
        z = q.z / NOSE_HALF.z
        q.x *= 1.0 + 0.30 * z - 0.08 * z * z
        if q.z > 0:
            q.z *= 0.78
        for s in (1, -1):  # its nostrils, pressed in
            d = math.hypot((q.x - 0.042 * s) / 0.022, (q.z + 0.008) / 0.017)
            if q.y < 0 and d < 1.4:
                q.y += 0.020 * k.smoothstep(1.4, 0.2, d)
        light = k.smoothstep(1.0, 0.55, math.hypot(q.x / 0.066, (q.z - 0.030) / 0.013)) * (q.y < 0)
        colours[v] = tuple(Vector((0.010, 0.016, 0.130)).lerp(Vector((0.18, 0.55, 0.95)), 0.85 * light))
        v.co = NOSE + q
    bm.normal_update()
    return k.part("Nose", bm, mats["M_Nose"], smooth=True, label="Nose", colours=colours)


def build_face(bvh, mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits, the nose)."""
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, HEAD, way, mats, s, size=EYE_SIZE, lid_width=0.011, slant=SLANT, blink=False)  # it blinks in its idle (`act_face`): on so round a cheek the toon shader's blink leaves a brown patch
        cold(eyes[side_][0], *EYE_SIZE)
        at, nrm = k.surface(bvh, HEAD, way)
        a = math.radians(SLANT)
        out = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        out, up = (out * math.cos(a) + up * math.sin(a)).normalized(), (up * math.cos(a) - out * math.sin(a)).normalized()
        for ob in eyes[side_]:
            glare(ob, at, nrm, out, up)
            f.light_flat(ob, nrm)
        line = []
        for t in np.linspace(-1.0, 1.0, 11):  # the eye squeezed shut: folded away but for a hurt or a blink (`act_face`)
            hit, hn = bvh.ray_cast(at + out * (EYE_SIZE[0] * 0.95 * t) - up * (EYE_SIZE[1] * 0.45 * (1 - t * t)) + nrm * 0.2, -nrm)[:2]
            line.append(hit + hn * 0.003)
        lashes[side_] = k.part(f"Lash{s}", k.tube(line, [0.013 * (0.35 + 0.65 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 11)], 6), mats["M_Dark"], smooth=True, label="Lash")
        seats[side_] = (at, nrm)
    return eyes, lashes, seats, build_nose(mats)


CLAW_ROOT, CLAW_TIP = (0.800, 0.090, 0.000), (0.420, 0.620, 0.010)


def build_claws(bvh, mats: dict) -> dict:
    """Three stout claws a paw, orange at the root, lime at the point."""
    out: dict = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        for bone, x, y, size in (("frontpaw", FRONT[2][0], -0.275, 1.12), ("hindpaw", HIND[2][0], 0.430, 0.94)):
            for i, (dx, ahead) in enumerate(((-0.085, 0.105), (0.0, 0.130), (0.085, 0.105))):
                root = Vector(((x + dx * size) * s, y - (ahead + 0.050) * size, 0.066 * size))
                d = Vector((0.18 * dx / 0.085 * s, -1.0, -0.10))
                bm, colours = tooth(root, d, 0.135 * size, 0.038 * size, Vector((0.0, 0.0, -1.0)))
                for v in colours:
                    t = (v.co - root).dot(d.normalized()) / (0.135 * size)
                    colours[v] = tuple(Vector(CLAW_ROOT).lerp(Vector(CLAW_TIP), k.smoothstep(0.10, 0.45, t)))
                    v.co.z = max(v.co.z, 0.004)
                out.setdefault(f"{bone}.{side_}", []).append(
                    k.part(f"Claw{bone}{side_}{i}", bm, mats["M_Claw"], smooth=True, label=f"{k.side(s)} {'front' if bone == 'frontpaw' else 'back'} claws", group="Claws", colours=colours))
    return out


# The lightning: bolts in its mouth, from its throat out over its lower jaw: (from, to, which way their flat faces look, how wide)
MOUTH_BOLTS = [((0.020, -0.790, 0.790), (0.075, -1.010, 0.590), (0.55, -0.85, 0.0), 0.066), ((-0.030, -0.790, 0.720), (-0.085, -1.000, 0.650), (-0.55, -0.85, 0.0), 0.056)]
# and crackles off its tail: (from, to, kinks, how thick)
TAIL_ARCS = [((0.13, 0.93, 1.06), (0.36, 0.98, 1.30), 5, 0.018), ((-0.14, 0.95, 1.16), (-0.33, 0.84, 1.44), 5, 0.018), ((0.05, 1.16, 1.20), (0.12, 1.42, 1.38), 5, 0.018), ((-0.10, 1.10, 0.98), (-0.28, 1.30, 0.92), 4, 0.016)]


def build_sparks(mats: dict) -> tuple:
    cold_ = {"M_Bolt": mats["M_Spark"], "M_BoltCore": mats["M_SparkHeart"]}
    mouth, tail = [], []
    for i, (a, b, face, width) in enumerate(MOUTH_BOLTS):
        d = Vector(b) - Vector(a)
        mouth += st.bolt(a, d, Vector((0, 0, 1)), d.length, width, cold_, f"MouthBolt{i}", "Mouth lightning", "Mouth", kinks=5, swing=0.62, thickness=0.016, seed=3 + i, normal=face)
    for i, (a, b, kinks, thick) in enumerate(TAIL_ARCS):
        tail.append(st.arc(st.arc_points(a, b, kinks=kinks, jitter=0.17, seed=31 + i), thick, mats["M_Spark"], f"TailArc{i}", "Tail crackles", "Tail", sides=5))
    return mouth, tail


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.520, 0.660), (0, 0.180, 0.700), (0, -0.160, 0.760), (0, -0.360, 0.820), (0, -0.480, 0.860), (0, -1.080, 0.900)]
JAW_HINGE = Vector((0.0, -0.600, 0.800))
GROUND, FLOOR = 0.055, 0.03
BONES_TAIL = [TAIL[0], TAIL[2], TAIL[3], TAIL[4], TAIL[6]]  # its tail's four bones


def bones(seats: dict) -> tuple:
    extra = [("jaw", tuple(JAW_HINGE), (0.0, -1.000, 0.440), "head"), ("spark", (0.0, -0.790, 0.700), (0.0, -0.870, 0.700), "jaw"),
             ("barrel", (0.0, 0.020, 0.560), (0.0, 0.020, 0.780), "spine")]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.04), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.04), "head")]
    for s, side_ in ((1, "L"), (-1, "R")):
        extra.append((f"ear.{side_}", tuple(k.mirror((0.215, -0.520, 1.110), s)), tuple(k.mirror((0.320, -0.450, 1.290), s)), "head"))
    specs, legs = k.quadruped_bones(SPINE, FRONT, HIND, BONES_TAIL, extra=extra)
    for i, (a, b, _, _) in enumerate(TAIL_ARCS):
        specs.append((f"crackle.{i + 1}", a, tuple(Vector(a).lerp(Vector(b), 0.3)), "tail.3" if i != 1 else "tail.4"))
    return specs, legs


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point: a plate moves as a whole, on one bone or a fixed share
    of two; only the legs, the blue cuffs, the throat, the walls of its mouth, the belly and the tail bend."""
    q, one = both(p), np.ones(len(p))
    y, z = p[:, 1], q[:, 2]
    back, fore = step(0.06, 0.34, y), step(0.02, -0.22, y)
    trunk = {"hips": back * 0.85, "chest": fore * 0.80, "barrel": 1.0 - back * 0.85 - fore * 0.80}
    neck = step(-0.30, -0.50, y) * step(0.50, 0.70, z)
    torso = {**{n: w * (1 - neck) for n, w in trunk.items()}, "neck": neck}
    gorge = step(-0.44, -0.62, y)  # its throat: from its neck out to its head, and down to its jaw
    low = step(0.76, 0.56, z)
    tail_line_ = np.clip((np.linalg.norm(p - np.array(TAIL[0]), axis=1)), 0, 2)
    t = np.interp(tail_line_, [0.0, 0.16, 0.34, 0.52, 0.72, 1.0], [0.0, 0.5, 1.2, 2.1, 3.1, 4.0])
    tail = {f"tail.{i + 1}": np.clip(1.0 - np.abs(t - (i + 0.5)), 0.0, 1.0) for i in range(4)}
    tail["tail.1"] = np.where(t < 0.5, step(0.0, 0.5, t), tail["tail.1"])
    tail["hips"] = np.where(t < 0.5, 1.0 - step(0.0, 0.5, t), 0.0)
    tail["tail.4"] = np.where(t > 3.5, 1.0, tail["tail.4"])
    knee_f, knee_h = step(0.300, 0.520, z), step(0.350, 0.440, z)  # the front leg bends over its whole blue cuff, so that no hollow opens in front
    paw_f, paw_h = step(0.180, 0.125, z), step(0.168, 0.115, z)
    return {
        "torso": torso, "band0": {"chest": one}, "band1": {"barrel": 0.6 * one, "chest": 0.4 * one}, "band2": {"barrel": 0.55 * one, "hips": 0.45 * one}, "band3": {"hips": one},
        "tail": tail, "skull": {"head": one}, "puff": {"head": one}, "brow": {"head": one}, "ear": {"ear": one}, "jaw": {"jaw": one},
        "gullet": {"head": 1 - low, "jaw": low},
        "throat": {"neck": (1 - gorge) * 0.6 + 0.001, "chest": (1 - gorge) * 0.4, "head": gorge * (1 - low), "jaw": gorge * low},
        "foreleg": {"upperarm": knee_f * (1 - paw_f), "forearm": (1 - knee_f) * (1 - paw_f), "frontpaw": paw_f}, "pauldron": {"upperarm": 0.25 * one, "chest": 0.75 * one}, "collar": {"chest": one},
        "cuff_blue": {"forearm": 1 - knee_f, "upperarm": knee_f}, "cuff_lime": {"forearm": one}, "forepaw": {"frontpaw": one},
        "hindleg": {"thigh": knee_h * (1 - paw_h), "shin": (1 - knee_h) * (1 - paw_h), "hindpaw": paw_h}, "thigh": {"thigh": one}, "cuff_hind": {"shin": one}, "hindpaw": {"hindpaw": one},
    }


SIDED = ("upperarm", "forearm", "frontpaw", "thigh", "shin", "hindpaw", "ear")
BLEND = {"foreleg": 0.010, "hindleg": 0.010, "torso": 0.034, "throat": 0.036, "tail": 0.020, "skull": 0.012}  # how far into its neighbours a part's weights reach (m)


def set_weights(body) -> None:
    """Weights from the parts' own fields, in place of the heat weights."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    parts, rides = part_fields(p), part_weights(p)
    nearest = np.minimum.reduce(list(parts.values()))
    total: dict = {}
    for name, d in parts.items():
        near = np.exp(-(d - nearest) / (BLEND.get(name, 0.005) * 0.45))
        for bone, w in rides[name].items():
            for bone_, on in ([(f"{bone}.L", p[:, 0] > 0), (f"{bone}.R", p[:, 0] <= 0)] if bone in SIDED else [(bone, 1.0)]):
                total[bone_] = total.get(bone_, 0.0) + near * w * on
    groups = {n: body.vertex_groups.new(name=n) for n in total}
    for i in range(len(p)):
        best = sorted(((n, float(w[i])) for n, w in total.items()), key=lambda x: -x[1])[:4]
        whole = sum(w for _, w in best)
        best = [(n, w) for n, w in best if w > 0.015 * whole]
        whole = sum(w for _, w in best)
        for n, w in best:
            groups[n].add([i], w / whole, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
def ears(back: float = 0.0, out: float = 0.0) -> dict:
    """Both ears alike: laid `back` and tipped `out` by so many degrees."""
    return {"ear.L": (-back, 0, out), "ear.R": (-back, 0, -out)}


def tail(lift: float = 0.0, swing: float = 0.0) -> dict:
    """Its tail lifted by so many degrees at its root, half as far at each bone after it, and swung, further towards its tip."""
    return {f"tail.{i + 1}": (-lift * 0.5 ** i, 0, swing * (0.5 + 0.25 * i)) for i in range(4)}


def bump(t: float, a: float, b: float, c: float, d: float) -> float:
    """0, up to 1 from a to b, held, and down again from c to d."""
    return k.smoothstep(a, b, t) * k.smoothstep(d, c, t)


def bent(much: float) -> dict:
    """Its forelegs bent straight ahead, so that a paw that stands (k.plant_feet) folds its leg there and not to the side."""
    return {f"{bone}.{side_}": (way * much, 0, 0) for bone, way in (("upperarm", -1), ("forearm", 2)) for side_ in "LR"}


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Two heavy, growling breaths: its barrel swells, its jaw works, its head sways low as it takes your measure; the tail licks
    like a flame, and once it snaps its jaw."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    look = math.sin(wv)
    growl = bump(t, 0.30, 0.36, 0.52, 0.60) * math.sin(2 * math.pi * 20 * t)
    snap = bump(t, 0.72, 0.755, 0.765, 0.80)
    rot = {
        "hips": (0, 1.0 * math.sin(wv + 0.4), 0), "chest": (-1.2 * math.sin(b + 0.3), -1.0 * math.sin(wv + 0.4), 1.5 * look),
        "neck": (1.6 * math.sin(b + 0.8), 0, 4.0 * look), "head": (-1.8 * math.sin(b + 1.2) - 3.0 * snap + 0.5 * growl, -3.0 * look, 5.0 * look),
        "jaw": (2.5 * math.sin(b - 0.4) + 1.0 * growl - 17.0 * snap, 0, 0),
        "ear.L": (4 * math.sin(b - 0.8) - 14 * snap, 0, 4 * look), "ear.R": (4 * math.sin(b - 0.8) - 14 * snap, 0, 4 * look),
        **{f"tail.{i + 1}": (4.0 * math.sin(b - 0.7 * i), 0, 9.0 * math.sin(2 * wv - 0.8 * i)) for i in range(4)},
    }
    return rot, {"hips": (0.004 * math.sin(wv + 0.4), 0, -0.004 * (1 - math.cos(b)))}, {"barrel": 1.0 + 0.020 * math.sin(b)}


ATTACK_FRAMES = 50
POUNCE = [(14, 21, 0.120), (30, 36, 0.045)]  # it leaves the ground at a frame, lands at another, this high between (m): out, and back
ATTACK_KEYS = [  # sinks back on its haunches, jaw shut on the charge; pounces, jaws flung wide; they crash shut as it lands; it worries its catch and springs back
    (0, {}, {}, {}),
    (9, {**bent(24), "hips": (-3, 0, 0), "chest": (4, 0, 0), "neck": (4, 0, 0), "head": (2, 0, 0), "jaw": (-14, 0, 0), **ears(back=24), **tail(lift=14)}, {"hips": (0, 0.095, -0.065)}, {"barrel": 1.05}),
    (13, {**bent(28), "hips": (-4, 0, 0), "chest": (5, 0, 0), "neck": (5, 0, 0), "head": (3, 0, 0), "jaw": (-18, 0, 0), **ears(back=28), **tail(lift=18)}, {"hips": (0, 0.110, -0.085)}, {"barrel": 1.07}),
    (18, {"upperarm.L": (-34, 0, 0), "upperarm.R": (-34, 0, 0), "forearm.L": (16, 0, 0), "forearm.R": (16, 0, 0), "hips": (-9, 0, 0), "chest": (-5, 0, 0), "neck": (-6, 0, 0), "head": (-10, 0, 0), "jaw": (15, 0, 0),
          **ears(back=-6), **tail(lift=-14)}, {"hips": (0, -0.060, 0.010)}, {"barrel": 0.97}),
    (22, {**bent(24), "hips": (5, 0, 0), "chest": (2, 0, 0), "neck": (0, 0, 0), "head": (3, 0, 0), "jaw": (-19, 0, 0), **ears(back=20), **tail(lift=-13)}, {"hips": (0, -0.170, -0.060)}, {"barrel": 0.95}),
    (26, {**bent(18), "hips": (3, 0, 0), "chest": (0, 0, 2), "neck": (1, 0, 7), "head": (3, 6, 7), "jaw": (-19, 0, 0), **ears(back=22), **tail(lift=6)}, {"hips": (0, -0.165, -0.040)}, {"barrel": 1.0}),
    (30, {**bent(22), "hips": (1, 0, 0), "chest": (1, 0, -2), "neck": (1, 0, -7), "head": (2, -6, -7), "jaw": (-17, 0, 0), **ears(back=14), **tail(lift=10)}, {"hips": (0, -0.160, -0.052)}, {"barrel": 1.02}),
    (37, {**bent(14), "neck": (-1, 0, 1), "head": (-3, 0, 1), "jaw": (4, 0, 0), **ears(back=-4), **tail(lift=-6)}, {"hips": (0, 0.004, -0.034)}, {"barrel": 0.98}),
    (43, {**bent(4), "head": (1, 0, 0), "jaw": (-2, 0, 0), **tail(lift=3)}, {"hips": (0, 0.002, -0.006)}, {"barrel": 1.005}),
    (50, {}, {}, {}),
]
HIT_FRAMES = 30
HIT_KEYS = [  # knocked back, its head thrown up and aside, jaw clenched; shakes it off
    (0, {}, {}, {}),
    (4, {**bent(20), "hips": (-2, 0, 5), "chest": (-4, 0, 6), "neck": (-10, 0, 9), "head": (-10, 11, 9), "jaw": (-8, 0, 0), **ears(back=34, out=8), **tail(lift=-26, swing=-20)}, {"hips": (0, 0.115, -0.060)}, {"barrel": 0.95}),
    (10, {**bent(14), "hips": (0, 0, 1), "chest": (0, 0, 2), "neck": (0, 0, 4), "head": (2, 6, 4), "jaw": (-12, 0, 0), **ears(back=28, out=6), **tail(lift=10, swing=10)}, {"hips": (0, 0.110, -0.060)}, {"barrel": 1.05}),
    (16, {**bent(8), "neck": (0, 0, -4), "head": (0, -5, -5), "jaw": (-7, 0, 0), **ears(back=8), **tail(lift=4, swing=-6)}, {"hips": (0, 0.050, -0.030)}, {"barrel": 1.0}),
    (21, {**bent(3), "neck": (0, 0, 2), "head": (-1, 2, 2), "jaw": (3, 0, 0), **ears(back=-3)}, {"hips": (0, 0.010, -0.008)}, {"barrel": 1.0}),
    (30, {}, {}, {}),
]


def keyed_move(keys: list, frames: int, hops: tuple = ()):
    """The key poses as a smooth move, sampled on every frame, with `hops` thrown on top: real arcs, the hind legs trailing in them."""
    def pose(t: float) -> tuple:
        rot, loc, scale = k.keyed(keys, t * frames)
        for start, end, high in hops:
            u = min(1.0, max(0.0, (t * frames - start) / (end - start)))
            up = 4.0 * u * (1.0 - u)
            x, y, z = loc["hips"]
            loc["hips"] = (x, y, z + high * up)
            for side_ in "LR":
                for bone, much in (("thigh", 24), ("shin", 10), ("hindpaw", -16)):
                    name = f"{bone}.{side_}"
                    rot[name] = (rot.get(name, (0, 0, 0))[0] + much * up * high / 0.120, 0, 0)
        return rot, loc, scale
    return k.sampled(pose, frames)


WALK_FRAMES = 30
ROLL = -5.0  # degrees: under 0, the side that carries it is the high one


def walk_pose(t: float) -> tuple:
    """A heavy prowl, its head low and still, its shoulders rolling over each foreleg in turn."""
    wv = 2 * math.pi * t
    s, c = math.sin(wv), math.cos(wv)
    rot = {
        "hips": (0, ROLL * c, 5 * s), "chest": (1.5 * math.cos(2 * wv), -1.8 * ROLL * c, -8 * s),
        "neck": (3.0 * math.cos(2 * wv - 0.8), 0.6 * ROLL * c, 4 * s), "head": (-3.5 * math.cos(2 * wv - 1.1), -3.0 * math.sin(wv - 0.5), 4 * s),
        "jaw": (3.0 * math.cos(2 * wv - 1.8), 0, 0), **ears(back=5 * math.cos(2 * wv - 1.4)),
        **{f"tail.{i + 1}": (3.0 * math.sin(2 * wv - 0.6 - 0.6 * i), 0, -8.0 * math.sin(wv - 0.6 - 0.7 * i)) for i in range(4)},
    }
    for side_ in "LR":  # its legs bent straight ahead: where the paws go is worked out from the ground (`step_out`)
        rot.update({f"upperarm.{side_}": (35, 0, 0), f"forearm.{side_}": (-70, 0, 0), f"thigh.{side_}": (-35, 0, 0), f"shin.{side_}": (70, 0, 0)})
    return rot, {"hips": (0.0, 0.0, -0.038 - 0.014 * math.cos(2 * wv))}, {"barrel": 1.0 + 0.012 * math.cos(2 * wv + 0.3)}


STRIDE, LIFT, HANG = 0.100, 0.100, 10.0  # half a step (m), how high a paw comes up (m), how far it hangs then (degrees)


def step_out(rig, legs: list) -> float:
    """Where the paws go as it walks: flat on the ground and straight back while they carry it, then up, over and down again, the toes
    hanging. The legs bend to reach them. Returns the most a paw is out of reach (m)."""
    rig.animation_data.action = bpy.data.actions["walk"]
    worst = 0.0
    for fr in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(fr)
        for upper, lower, paw in legs:
            first = paw in ("frontpaw.L", "hindpaw.R")  # they step together
            t = (fr / WALK_FRAMES + (0.25 if first else 0.75)) % 1.0
            v = t * 2.0  # 0 to 1: in the air; 1 to 2: on the ground
            way, up = (k.smoothstep(0.0, 1.0, v) * 2.0 - 1.0, math.sin(math.pi * v) ** 2) if v < 1.0 else (1.0 - 2.0 * (v - 1.0), 0.0)
            foot = rig.pose.bones[paw]
            at = foot.bone.head_local + Vector((0.0, -STRIDE * way, LIFT * up))
            turn = Quaternion((1.0, 0.0, 0.0), math.radians(HANG * up)) @ foot.bone.matrix_local.to_quaternion()
            worst = max(worst, k._reach(rig.pose.bones[upper], rig.pose.bones[lower], foot, at, turn))
            for name in (upper, lower, paw):
                rig.pose.bones[name].keyframe_insert("rotation_quaternion", frame=fr, group=name)
                rig.pose.bones[name].keyframe_insert("location", frame=fr, group=name)
    if worst > k.REACH_TOLERANCE:
        raise RuntimeError(f"step_out: a paw sits {worst:.3f} m out of its leg's reach")
    return worst


CLIPS = ("attack", "hit", "idle", "walk")


def each_frame(rig):
    """(clip, its last frame, frame), with the scene on it."""
    for clip in CLIPS:
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            yield clip, last, fr


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


SHUT = 0.04  # how low an eye goes when it squeezes shut
LASHED = 0.22  # an eye lower than this is folded away: a drawn line takes its place
EYES = {"idle": [(0, 1.0), (78, 1.0), (81, SHUT), (84, SHUT), (88, 1.0), (120, 1.0)], "attack": [(0, 1.0), (9, 0.70), (13, 0.65), (18, 1.10), (22, 0.60), (30, 0.70), (37, 1.0), (50, 1.0)], "hit": [(0, 1.0), (3, SHUT), (12, SHUT), (17, 0.8), (22, 1.0), (30, 1.0)]}
SPARK = {"attack": [(0, 1.0), (7, 0.30), (13, 0.05), (16, 1.0), (19, 1.25), (21, 0.25), (22, 0.05), (33, 0.05), (39, 1.0), (50, 1.0)], "hit": [(0, 1.0), (3, 0.05), (16, 0.05), (22, 1.0), (30, 1.0)]}
FLARE = {"attack": [(0, 0.0), (9, 0.35), (13, 0.5), (22, 0.6), (34, 0.0), (50, 0.0)], "hit": [(0, 0.0), (4, 0.3), (14, 0.0), (30, 0.0)]}  # its tail crackles harder


def act_face(rig) -> None:
    """Its eyes, the lightning in its mouth (gone while the jaws are shut) and the crackles off its tail, which come and go."""
    for clip, last, fr in each_frame(rig):
        tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
        for side_ in "LR":
            pb = rig.pose.bones[f"eye.{side_}"]
            pb.scale = (1.0, tall, 1.0)
            lash, shut = rig.pose.bones[f"lash.{side_}"], tall < LASHED
            lash.scale = (1.0,) * 3 if shut else (0.04,) * 3
            lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.020, 0.0)
            under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.048, 0.0)) if shut else Vector()
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes under the skin meanwhile
            for one in (pb, lash):
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)
        u = 2 * math.pi * fr / last
        pb = rig.pose.bones["spark"]
        much = between(SPARK[clip], fr) if clip in SPARK else 1.0 - 0.8 * bump(fr / last, 0.70, 0.745, 0.775, 0.82) if clip == "idle" else 1.0
        pb.scale = (much * (1.0 + 0.10 * math.sin(7 * u)), much * (1.0 + 0.06 * math.sin(9 * u + 1.0)), much * (1.0 + 0.10 * math.sin(11 * u + 2.0)))
        pb.keyframe_insert("scale", frame=fr, group=pb.name)
        for i in range(len(TAIL_ARCS)):
            pb = rig.pose.bones[f"crackle.{i + 1}"]
            come = 0.5 + 0.5 * math.sin((2 + i % 2) * u + 1.7 * i)
            size = min(1.25, 0.30 + 0.70 * k.smoothstep(0.15, 0.60, come) + (between(FLARE[clip], fr) if clip in FLARE else 0.0))
            pb.scale = (size,) * 3
            pb.keyframe_insert("scale", frame=fr, group=pb.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES, POUNCE), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["attack", "hit", "idle"], legs, FLOOR))
    print("paws out of reach as it walks (m):", round(step_out(rig, legs), 4))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "torso": ("Body", ""), "skull": ("Head", ""), "puff": ("Muzzle", ""), "brow": ("Brows", ""), "jaw": ("Jaw", ""), "throat": ("Throat", ""), "tail": ("Tail", ""),
    "gullet": ("Mouth", "Mouth"), "ear": ("ear", "Ears"), "pauldron": ("shoulder plate", "Armour"), "collar": ("collar", "Armour"), "thigh": ("thigh plate", "Armour"),
    "foreleg": ("front leg", "Legs"), "hindleg": ("back leg", "Legs"), "cuff_blue": ("front cuff", "Armour"), "cuff_lime": ("front cuff", "Armour"), "cuff_hind": ("back cuff", "Armour"),
    "forepaw": ("front paw", "Paws"), "hindpaw": ("back paw", "Paws"),
}


def owners(p: np.ndarray) -> tuple:
    """(the names of its parts, which of them each point of the skin belongs to)."""
    parts = part_fields(p)
    return list(parts), np.argmin(np.stack(list(parts.values()), axis=1), axis=1)


def label(body) -> None:
    p = np.array([tuple(v.co) for v in body.data.vertices])
    names, owner = owners(p)
    ids = np.zeros(len(p), dtype=np.int32)
    for i, name in enumerate(names):
        title, group = LABELS.get(name, ("Back plates", "Armour"))
        for s in (1, -1):
            mine = (owner == i) & ((p[:, 0] > 0) == (s > 0))
            if mine.any():
                ids[mine] = k.part_id(title if title[0].isupper() else f"{k.side(s)} {title}", "soft", group)
    k._set_part_attr(body.data, ids)


def net_pieces(body) -> np.ndarray:
    """Which piece of the skin's net each face is on: its part, left and right apart, so the net is cut along most of the dark lines."""
    at = np.array([tuple(face.center) for face in body.data.polygons])
    return owners(at)[1] * 2 + (at[:, 0] > 0)


def paint_pictures(body, size: int) -> tuple:
    """(where the skin is, its colours, its dark lines, its own light) for every pixel of its net."""
    p, n = f.where(body, size)
    on = np.nonzero(np.linalg.norm(n, axis=1) > 0.5)[0]
    colour, line, glow = np.zeros((len(p), 3)), np.zeros(len(p)), np.zeros((len(p), 3))
    for some in np.array_split(on, max(1, len(on) // 200000)):
        colour[some], line[some], glow[some] = paint(p[some], n[some])
    covered = np.zeros(len(p), bool)
    covered[on] = True
    return covered, *(f.picture(name, values, size) for name, values in (("Paint", colour), ("Lines", line), ("Light", glow)))


def shade_with(colours, lines, light):
    def shade(sh: k.Shader) -> None:
        uv = sh.node("ShaderNodeTexCoord").outputs["UV"]

        def read(img):
            tex = sh.node("ShaderNodeTexImage", image=img, interpolation="Linear")
            sh.link(uv, tex.inputs["Vector"])
            return tex.outputs["Color"]

        sh.colour = read(colours)
        sh.add_height(sh.node_out_bw(read(lines)), -0.0030)  # the lines are sunk between the plates
        if hasattr(sh, "glow"):
            sh.add_glow(1.0, (0.0, 0.0, 0.0))
            sh.glow = read(light)
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid
    covered, *pictures = paint_pictures(body, a.texture_size)
    shade = shade_with(*pictures)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.42, ao=0.38, top=0.06, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.2)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eyes, lashes, seats, nose = build_face(bvh, mats)
    upper, lower = build_teeth(bvh, mats)
    claws = build_claws(bvh, mats)
    mouth, crackles = build_sparks(mats)
    parts = eyes["L"] + eyes["R"] + [nose, *lashes.values(), *upper, *lower, *(c for cs in claws.values() for c in cs), *mouth, *crackles]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Voltjaw", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"head": [nose, *upper], "jaw": lower, "spark": mouth, "eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]], **claws,
                          **{f"crackle.{i + 1}": [arc] for i, arc in enumerate(crackles)}})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
