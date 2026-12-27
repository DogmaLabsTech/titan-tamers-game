"""Builds Coalcub (the coal bear cub) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_coalcub.py -- \
      --out assets/titans/coalcub.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields and the tufts in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a snuggly, chubby bear cub of soft charcoal fur; a big broad head, round ears, a big black nose on a lighter
muzzle, a small wide smile, small eyes that glow gold; big calm tufts where the coat ends (its jaws, crown, chest, elbows,
haunches), smooth everywhere else. Embers glow in its coat: ovals of every size, and a curl of ember on each foreleg and
flank, one on a thigh and three on its back. About 0.76 m tall; front faces -Y.

Head, body, legs and every tuft are smooth fields melted together (section 1), so the tufts grow out of the coat with no seam.
The embers are worked out per pixel from one field of heat (`heat_picture`): a soft glow on the fur round them, red at the edge,
orange, yellow at the heart. They glow by night (titan_kit.bake_glow).

Moves with weight, sampled on every frame, paws held where they stand. Its skull and its belly squash and stretch on bones of
their own (`PUFFS`), the ears and the tail follow late. `idle` (4 s): slow, sleepy breaths, a sniff to each side, the ears
flicking. `attack` (1.5 s): rears up on its hind legs with a roar and slams both front paws down. `hit` (1 s): knocked back,
eyes squeezed shut. `walk` (0.9 s): a heavy, rolling waddle.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "coalcub"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.85, 0.30, 0.02), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.55, 0.12, 0.005), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.92), 0.2, 0.0, 1.0),
    "M_Dark": ((0.006, 0.006, 0.010), 0.6, 0.0, 0.0),
    "M_Nose": ((1.0, 1.0, 1.0), 0.30, 0.0, 0.0),  # painted by vertex
    "M_Mouth": ((1.0, 1.0, 1.0), 0.5, 0.0, 0.0),  # painted by vertex
}
COAL = Vector((0.040, 0.041, 0.056))
COAL_TOP = Vector((0.090, 0.092, 0.118))
COAL_TIP = Vector((0.125, 0.128, 0.160))
COAL_DEEP = Vector((0.013, 0.013, 0.021))
MUZZLE_GREY = Vector((0.150, 0.150, 0.180))
BROW_GREY = (0.200, 0.200, 0.235)
INK = (0.006, 0.006, 0.010)

HEAD = Vector((0.0, -0.245, 0.500))
HEAD_HALF = Vector((0.250, 0.212, 0.203))
EYE_WAY = Vector((0.108, -0.190, 0.034))  # from HEAD, the left eye's (+X)
EYE_SIZE = (0.0305, 0.0425)
EYE_PROUD = 0.70
MUZZLE = Vector((0.0, -0.428, 0.412))
NOSE = Vector((0.0, -0.500, 0.446))
NOSE_HALF = Vector((0.068, 0.040, 0.046))
EAR = Vector((0.176, -0.205, 0.672))
EAR_OUT = Vector((0.34, -1.0, 0.18)).normalized()  # the way its hollow faces
TRUNK = Vector((0.0, -0.100, 0.300))
RUMP = Vector((0.0, 0.190, 0.320))
FRONT = [(0.140, -0.125, 0.270), (0.152, -0.138, 0.155), (0.150, -0.148, 0.062), (0.150, -0.225, 0.02)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.150, 0.225, 0.270), (0.160, 0.250, 0.155), (0.154, 0.255, 0.062), (0.154, 0.180, 0.02)]  # hip, knee, hock, toe
PUFF = Vector((0.0, 0.436, 0.420))
TAIL = [(0.0, 0.400, 0.400), (0.0, 0.485, 0.430)]
CELL = 0.0088  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 18500


# ---- 1. the shape, as fields -----------------------------------------------------------------
def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: it is the same on both sides, its tufts aside."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def ear_field(q: np.ndarray) -> np.ndarray:
    """A round, thick ear with a soft bowl in its front."""
    out = np.array(EAR_OUT)
    side = np.cross(out, (0.0, 0.0, 1.0))
    side /= np.linalg.norm(side)
    up = np.cross(side, out)
    r = q - np.array(EAR)
    e = np.stack([r @ side, r @ out, r @ up], axis=1)
    d = ball(e, (0, 0, 0), (0.079, 0.042, 0.078))
    return -f.melt(-d, ball(e, (0, 0.048, 0.004), (0.054, 0.034, 0.052)), 0.022)


def head_field(p: np.ndarray) -> np.ndarray:
    """A big head, broad at the jowls, a little flat on top; the muzzle, the chin, the brow and the ears."""
    low = np.clip((HEAD.z + 0.05 - p[:, 2]) / 0.20, 0.0, 1.0)
    q = p.copy()
    q[:, 0] = p[:, 0] * (1.0 - 0.09 * low * low * (3 - 2 * low))
    d = ball(q, HEAD, HEAD_HALF)
    a = both(p)
    near = (p[:, 1] < -0.10) & (p[:, 2] > 0.24)
    n, face = a[near], d[near]
    face = f.melt(face, ball(n, (0.150, -0.335, 0.420), (0.098, 0.092, 0.092)), 0.060)  # its cheeks
    face = f.melt(face, ball(n, (0.100, -0.388, 0.572), (0.062, 0.046, 0.030)), 0.055)  # its brow
    face = f.melt(face, ball(n, (0.036, MUZZLE.y - 0.010, MUZZLE.z - 0.012), (0.074, 0.082, 0.066)), 0.034)
    face = f.melt(face, ball(p[near], (0.0, MUZZLE.y - 0.020, MUZZLE.z + 0.026), (0.064, 0.078, 0.050)), 0.040)  # the bridge of its nose
    face = f.melt(face, ball(p[near], (0.0, -0.410, 0.334), (0.072, 0.062, 0.042)), 0.024)  # a small chin
    d[near] = face
    up = p[:, 2] > 0.52
    d[up] = f.melt(d[up], ear_field(a[up]), 0.022)
    return d


def torso_field(p: np.ndarray) -> np.ndarray:
    """A deep chest and a round back, nearly as high as its head, with a puff of a tail."""
    d = ball(p, TRUNK, (0.222, 0.215, 0.205))
    d = f.melt(d, ball(p, (0.0, -0.085, 0.455), (0.150, 0.120, 0.105)), 0.07)  # its nape
    d = f.melt(d, ball(p, (0.0, 0.050, 0.325), (0.238, 0.230, 0.215)), 0.09)
    d = f.melt(d, ball(p, RUMP, (0.232, 0.225, 0.215)), 0.09)
    near = p[:, 1] > 0.28
    d[near] = f.melt(d[near], ball(p[near], PUFF, (0.064, 0.064, 0.064)), 0.034)
    return d


def legs_field(p: np.ndarray) -> np.ndarray:
    """Four thick legs on big round paws."""
    q = both(p)
    d = np.full(len(p), 1.0)
    for leg, r, bulge, at in ((FRONT, (0.098, 0.088, 0.082), (0.104, 0.112, 0.120), (0.128, -0.120, 0.265)),
                              (HIND, (0.112, 0.094, 0.080), (0.120, 0.150, 0.150), (0.132, 0.205, 0.260))):
        s = f.tube(q, [leg[0], leg[1], (leg[2][0], leg[2][1], 0.066)], list(r), steps=8)
        s = f.melt(s, ball(q, at, bulge), 0.05)
        s = f.melt(s, ball(q, (leg[2][0] + 0.003, leg[2][1] - 0.034, 0.050), (0.086, 0.098, 0.058)), 0.030)
        d = np.minimum(d, s)
    return d


def smooth_field(p: np.ndarray) -> np.ndarray:
    """The whole cub under its tufts."""
    d = f.melt(head_field(p), torso_field(p), 0.045)
    return f.melt(d, legs_field(p), 0.040)


# The tufts: (which part they ride, a point inside, the way out to the root, the way they are brushed, length, width, thickness, lift
# off the coat, bend). On its own left; the other side has the same, each a little different (`grow`).
L_ = (0.15, -0.13, 0.20)
H_ = (0.15, 0.23, 0.22)
TUFTS = [
    # the ruff: from under the ear down the jaw, each pointing out and down
    ("head", HEAD, (1.0, 0.16, 0.30), (0.45, 0.10, -1.0), 0.105, 0.042, 0.031, 17, 0.05), ("head", HEAD, (1.0, 0.02, -0.06), (0.55, 0.05, -1.0), 0.125, 0.048, 0.033, 18, 0.06),
    ("head", HEAD, (1.0, -0.10, -0.42), (0.50, 0.05, -1.0), 0.130, 0.050, 0.035, 20, 0.05), ("head", HEAD, (0.80, -0.28, -0.78), (0.50, 0.35, -1.0), 0.088, 0.050, 0.033, 15, 0.02),
    ("head", HEAD, (0.50, -0.30, -1.0), (0.30, 0.55, -1.0), 0.090, 0.044, 0.031, 11, 0.0), ("head", HEAD, (0.95, 0.62, -0.10), (0.35, 0.45, -1.0), 0.120, 0.050, 0.033, 14, 0.02),
    ("head", HEAD, (0.85, 0.55, -0.55), (0.30, 0.45, -1.0), 0.120, 0.050, 0.033, 14, 0.02),
    ("head", HEAD, (0.55, 1.0, 0.15), (0.20, 0.55, -1.0), 0.100, 0.054, 0.036, 10, 0.02),
    # the bib
    ("body", TRUNK, (0.24, -1.0, 0.12), (0.12, -0.1, -1.0), 0.120, 0.056, 0.024, 13, 0.0), ("body", TRUNK, (0.12, -1.0, -0.40), (0.02, 0.0, -1.0), 0.110, 0.050, 0.022, 14, 0.02),
    # shoulders and elbows
    ("front", L_, (1.0, 0.02, 0.62), (0.20, 0.30, -1.0), 0.130, 0.062, 0.024, 10, 0.02), ("front", L_, (1.0, 0.55, 0.30), (0.22, 0.60, -1.0), 0.086, 0.052, 0.028, 15, 0.04),
    # haunches
    ("hind", H_, (1.0, 0.20, 0.62), (0.16, 0.50, -1.0), 0.135, 0.064, 0.024, 10, 0.02), ("hind", H_, (1.0, 0.80, 0.25), (0.20, 0.60, -1.0), 0.096, 0.056, 0.028, 14, 0.04),
    # rump and back
    ("body", RUMP, (0.46, 1.0, 0.42), (0.20, 0.60, -1.0), 0.125, 0.060, 0.024, 11, 0.02), ("body", RUMP, (0.28, 1.0, -0.25), (0.10, 0.45, -1.0), 0.110, 0.052, 0.024, 14, 0.02),
]
ALONE = [  # in the middle, as they are: the lock on its crown, swept to one side, the bib, the tail
    ("head", HEAD, (0.03, -0.18, 1.0), (0.70, 0.25, 1.0), 0.112, 0.040, 0.036, 36, 0.10), ("head", HEAD, (-0.08, -0.12, 1.0), (0.30, 0.40, 1.0), 0.088, 0.036, 0.032, 36, 0.12),
    ("head", HEAD, (0.13, -0.06, 1.0), (1.0, 0.50, 0.5), 0.080, 0.036, 0.030, 22, 0.04),
    ("body", TRUNK, (0.0, -1.0, 0.05), (0.0, -0.2, -1.0), 0.100, 0.058, 0.026, 14, 0.02),
    ("body", PUFF, (0.05, 0.8, 0.9), (0.15, 0.7, 0.7), 0.044, 0.044, 0.026, 18, 0.10),
]
UNDER = {"head": head_field, "body": lambda p: f.melt(torso_field(p), legs_field(p), 0.040), "front": smooth_field, "hind": smooth_field}  # what each part's tufts root in


def grow() -> dict:
    """Every tuft, by the part it rides."""
    rng = np.random.default_rng(7)
    out = {part: [] for part in UNDER}
    for part, inside, way, comb, length, width, thick, lift, bend in TUFTS:
        for s in (1, -1):
            at, nrm = f.onto(UNDER[part], (inside[0] * s, inside[1], inside[2]), (way[0] * s, way[1], way[2]))
            a, b, c = (float(x) for x in rng.uniform(-1, 1, 3))
            out[part].append(f.Tuft(at, nrm, (comb[0] * s + 0.10 * a, comb[1], comb[2]), 0.80 * length * (1 + 0.10 * b), width * (1 + 0.06 * c), thick, lift, bend, sway=0.08 * a))
    for part, inside, way, comb, length, width, thick, lift, bend in ALONE:
        at, nrm = f.onto(UNDER[part], inside, way)
        out[part].append(f.Tuft(at, nrm, comb, length, width, thick, lift, bend))
    return out


GROWN = grow()


def tufts_field(p: np.ndarray, parts=("head", "body", "front", "hind")) -> np.ndarray:
    d = np.full(len(p), 1.0)
    for part in parts:
        for tuft in GROWN[part]:
            d = f.melt(d, tuft.field(p), 0.012)  # no slits between them
    return d


def body_field(p: np.ndarray) -> np.ndarray:
    d = f.melt(smooth_field(p), tufts_field(p), 0.027)
    return -f.melt(-d, p[:, 2], 0.012)  # flat soles, their rim rounded


def body_blobs() -> list:
    """Rough blobs that say which part a point of the skin belongs to (the part map)."""
    blobs = k.labelled("Head", [(tuple(HEAD), tuple(HEAD_HALF))])
    blobs += k.labelled("Muzzle", [(tuple(MUZZLE), (0.095, 0.085, 0.075))])
    blobs += k.labelled("Chest", [(tuple(TRUNK), (0.200, 0.200, 0.190))]) + [((0, 0.05, 0.325), (0.220, 0.210, 0.200))]
    blobs += k.labelled("Rump", [(tuple(RUMP), (0.215, 0.210, 0.200))])
    blobs += k.labelled("Tail", [(tuple(PUFF), (0.064, 0.064, 0.064))])
    for s in (1, -1):
        blobs += k.labelled(f"{k.side(s)} cheek", [(tuple(k.mirror((0.150, -0.335, 0.420), s)), (0.09, 0.08, 0.08))], "Cheeks")
        blobs += k.labelled(f"{k.side(s)} ear", [(tuple(k.mirror(EAR, s)), (0.075, 0.045, 0.075))], "Ears")
        for name, leg in (("front", FRONT), ("back", HIND)):
            blobs += k.labelled(f"{k.side(s)} {name} leg", k.chain(k.mirror(leg[0], s), k.mirror(leg[2], s), 0.10, 0.075, 3), "Legs")
            blobs += k.labelled(f"{k.side(s)} {name} paw", [(tuple(k.mirror((leg[2][0], leg[2][1] - 0.034, 0.048), s)), (0.086, 0.098, 0.055))], "Paws")
    return blobs


def build_body() -> bpy.types.Object:
    body = f.skin_of("Coalcub", body_field, (-0.42, -0.60, -0.03), (0.42, 0.62, 0.86), CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    k.label_soft(body, body_blobs())
    return body


# ---- 2. paint --------------------------------------------------------------------------------
class Coat:
    """Where each point of the skin lies on the tufts: near the point of one, or at its root."""

    def __init__(self, body):
        p = np.array([tuple(v.co) for v in body.data.vertices])
        best, share = np.full(len(p), 0.010), np.full(len(p), -1.0)
        for part in GROWN.values():
            for tuft in part:
                d = tuft.field(p)
                on = d < best
                best[on], share[on] = d[on], tuft.share(p[on])
        ruff = np.clip(np.maximum(head_field(p), torso_field(p)) / 0.055, 0.0, 1.0)  # 0 where the head sits on the body
        self.shade = {tuple(round(x, 5) for x in v.co): 1.0 - float(s) for v, s in zip(body.data.vertices, ruff)}
        self.share = {tuple(round(x, 5) for x in v.co): float(s) for v, s in zip(body.data.vertices, share)}

    def at(self, co) -> tuple:
        """(how far along a tuft it is, under 0 on none; how deep in the shade between its head and its body)."""
        key = tuple(round(x, 5) for x in co)
        return self.share[key], self.shade[key]


def base_colour(coat: Coat):
    def colour(co: Vector, n: Vector) -> tuple:
        """Charcoal, lighter where the light falls on it and at the points of its tufts, near black underneath."""
        c = COAL.lerp(COAL_TOP, 0.85 * k.smoothstep(-0.1, 0.95, n.z))
        c = c.lerp(COAL_DEEP, 0.55 * k.smoothstep(0.16, 0.02, co.z) + 0.35 * k.smoothstep(-0.2, -0.9, n.z))
        t, shade = coat.at(co)
        c = c.lerp(COAL_DEEP, 0.50 * k.smoothstep(0.10, 0.85, shade))
        if t > -0.5:
            c = c.lerp(COAL_TIP, 0.75 * k.smoothstep(0.35, 0.95, t))
        return tuple(c)
    return colour


def masks(co: Vector, n: Vector) -> tuple:
    """(the coat, where the brush strokes show: less on its face; nothing; nothing)."""
    face = k.smoothstep(0.30, 0.18, Vector((co.x, (co.y + 0.42) * 1.2, co.z - 0.46)).length)
    return (1.0 - 0.75 * face, 0.0, 0.0)


def curl_depth(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The card's curl of ember, one and a half turns, broad outside and thin at its heart: how deep in the stroke a spot lies
    (a share of the curl's half width, under 0 outside)."""
    t = np.linspace(0.0, 1.0, 90)
    a, r = 2 * math.pi * 1.55 * t + 0.6, 0.10 + 0.74 * t ** 0.85
    half = 0.085 + 0.085 * np.sin(math.pi * np.clip(0.16 + 0.80 * t, 0, 1)) * (0.35 + 0.65 * t)
    best = np.full(len(x), -1.0)
    for cx, cy, w in zip(r * np.cos(a), r * np.sin(a), half):
        best = np.maximum(best, w - np.hypot(x - cx, y - cy))
    return best


# Its curls: (a point inside, the way out, half its width (m), turn, wound the other way)
LEG = (0.150, -0.150, 0.138)
FLANK = (0.0, 0.05, 0.32)
CURLS = [(FLANK, (1.0, 0.06, 0.42), 0.060, 0, False), (FLANK, (-1.0, 0.02, 0.36), 0.060, 20, True), (LEG, (0.62, -1.0, -0.12), 0.050, 30, False), ((-0.150, -0.150, 0.138), (-0.55, -1.0, -0.05), 0.052, 200, True),
         (RUMP, (0.12, 0.28, 1.0), 0.074, 10, False), (RUMP, (-0.50, 0.95, 0.60), 0.052, 60, True), (RUMP, (0.50, 1.0, 0.22), 0.050, 120, False),
         ((0.15, 0.23, 0.22), (1.0, -0.12, 0.05), 0.046, 80, False)]
# Its embers: (a point inside, the way out, half across and half up (m), turn)
EMBERS = [
    (HEAD, (-0.36, -0.68, 1.0), 0.0155, 0.0120, 20), (HEAD, (0.38, -0.72, 0.94), 0.0125, 0.0185, -25), (HEAD, (-0.10, -0.84, 0.96), 0.0070, 0.0085, 0), (HEAD, (0.13, -0.90, 0.78), 0.0070, 0.0085, 0),
    (HEAD, (0.68, -0.58, 0.96), 0.0080, 0.0070, 0), (HEAD, (-0.66, -0.68, 0.80), 0.0075, 0.0070, 0), (HEAD, (0.06, -0.48, 1.0), 0.0075, 0.0070, 0),
    (HEAD, (0.92, -0.86, -0.34), 0.0143, 0.0273, -18), (HEAD, (-0.90, -0.86, -0.30), 0.0143, 0.0273, 18), (HEAD, (1.0, -0.60, 0.02), 0.0104, 0.0137, 0), (HEAD, (-1.0, -0.62, 0.05), 0.0111, 0.0130, 0),
    (HEAD, (1.0, -0.80, -0.60), 0.0097, 0.0091, 0), (HEAD, (-1.0, -0.78, -0.62), 0.0104, 0.0091, 0), (HEAD, (1.0, -0.35, 0.36), 0.0084, 0.0104, 0), (HEAD, (-1.0, -0.32, 0.32), 0.0084, 0.0111, 0),
]


def scatter() -> tuple:
    """All its marks where they lie on the skin: its curls [(point, way out, half its width, turn, wound the other way)] and its embers
    [(point, way out, half across, half up, turn)]: the ones above, one on each side tuft of its bib, then more strewn over its coat, never
    on its face or paws, never one on another."""
    def split(at, out, size: float) -> bool:
        """Whether the edge of a tuft runs through a mark."""
        x, y = (np.array(v) for v in across(Vector(out), 0.0))
        ring = np.array([at + (x * math.cos(a) + y * math.sin(a)) * size * r_ for r_ in (0.6, 1.1, 1.6) for a in np.linspace(0, 2 * math.pi, 9)[:-1]])
        on = tufts_field(f.towards(body_field, ring, 3)) < 0.004
        return on.any() and not on.all()

    curls = [(*f.onto(body_field, at, way), size, turn, other) for at, way, size, turn, other in CURLS]
    embers = [(*f.onto(body_field, at, way), a, b, turn) for at, way, a, b, turn in EMBERS]
    embers = [mark for mark in embers if not split(mark[0], mark[1], mark[3])]
    for n, tuft in enumerate(GROWN["body"][:4]):
        at = f.towards(body_field, (tuft.root + tuft.along * tuft.length * (0.42 + 0.10 * (n % 2)) + tuft.up * tuft.thick)[None], 3)[0]
        embers.append((at, tuft.up, 0.0095 + 0.002 * (n % 3), 0.0150 - 0.002 * (n % 2), 25 * (-1) ** n))
    taken = [(c[0], c[2] + 0.004) for c in curls] + [(e[0], max(e[2], e[3])) for e in embers]
    rng = np.random.default_rng(23)
    seeds = [(TRUNK, 1), (FLANK, 2), (RUMP, 3), (HEAD, 2), ((0.15, 0.23, 0.17), 1), ((-0.15, 0.23, 0.17), 1), ((0.15, -0.14, 0.17), 1), ((-0.15, -0.14, 0.17), 1)]
    pick = [at for at, n in seeds for _ in range(n)]
    for _ in range(1500):
        if len(embers) >= 84:
            break
        way = rng.normal(size=3)
        at, out = f.onto(body_field, pick[rng.integers(len(pick))], way)
        big = rng.random() < 0.38
        b = float(rng.uniform(0.0170, 0.0240) if big else rng.uniform(0.0070, 0.0110))
        a = b * float(rng.uniform(0.60, 0.85))
        if at[2] < 0.085 or out[2] < -0.45 or (at[1] < -0.30 and at[2] > 0.30) or (at[2] > 0.60 and abs(at[0]) > 0.10) or at[2] > 0.67 or (at[2] < 0.25 and abs(at[0]) < 0.12) or np.linalg.norm(at - np.array(PUFF)) < 0.11:
            continue  # its paws, its underside and between its legs, its face, its ears, the lock on its crown, its tail
        if any(np.linalg.norm(at - q) < r + b + (0.024 if big else 0.016) for q, r in taken):
            continue
        if split(at, out, b) or any(tuft.field(at[None])[0] < 0.004 and tuft.share(at[None])[0] > 0.5 for part in GROWN.values() for tuft in part):
            continue
        embers.append((at, out, a, b, float(rng.uniform(-40, 40))))
        taken.append((at, b))
    return curls, embers


def across(nrm: Vector, turn: float) -> tuple:
    """The two ways along the skin at a mark, turned by `turn` degrees."""
    x = Vector((0, 0, 1)).cross(nrm)
    x = x.normalized() if x.length > 1e-3 else Vector((1, 0, 0))
    y, a = nrm.cross(x), math.radians(turn)
    return x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)


def heat_picture(body, size: int) -> bpy.types.Image:
    """How deep in an ember each spot of the coat lies, in metres (under 0 outside), for every pixel of its net."""
    p, n = f.where(body, size)
    heat = np.full(len(p), -1.0)
    curls, embers = scatter()

    def press(at, out, reach: float, turn: float, depth, small: bool = False) -> None:
        """Lays one mark on the skin that faces it: depth(across, up), metres from its middle."""
        near = np.nonzero((np.abs(p - at) < reach).all(axis=1))[0]
        q = p[near] - at
        faces = (n[near] @ out > 0.20) & (np.abs(q @ out) < (0.020 if small else 0.050))  # not what lies in front of it or under it
        near, q = near[faces], q[faces]
        x, y = (np.array(v) for v in across(Vector(out), turn))
        heat[near] = np.maximum(heat[near], depth(q @ x, q @ y))

    for at, out, size_, turn, other in curls:
        press(at, out, size_ * 1.4 + 0.02, turn, lambda u, v: curl_depth(u / size_ * (-1 if other else 1), v / size_) * size_)
    for at, out, a, b, turn in embers:
        press(at, out, max(a, b) + 0.03, turn, lambda u, v: (1.0 - np.hypot(u / a, v / b)) * min(a, b), small=True)
    return f.picture("Heat", heat, size)


EMBER_RED, EMBER_ORANGE, EMBER_HOT = (0.80, 0.030, 0.006), (1.0, 0.140, 0.008), (1.0, 0.36, 0.018)
PAD = (0.34, 0.20, 0.19)
WARM = (0.26, 0.028, 0.010)  # the coat, lit by an ember beside it


def shade_with(heat_of):
    def shade(sh: k.Shader) -> None:
        glow = hasattr(sh, "glow")  # only the third bake paints light of its own (k.bake_glow)
        strokes = sh.masks[0]

        def oval(at, way, half, colour, much, turn=0.0, soft=0.3) -> None:
            sh.tint(sh.oval(at, way, half, turn=turn, soft=soft), colour, much)

        if not glow:
            sh.fur(strokes, length=0.105, width=0.034, dark=0.12, light=0.10, depth=0.0014, patchy=0.75)

        # Its face: a lighter muzzle and chin, dark round the eyes, a pale spot for each brow, dark bowls in its ears.
        oval((0.0, -0.500, 0.398), (0, -1, 0.05), (0.128, 0.088), tuple(MUZZLE_GREY), 0.80, soft=0.45)
        oval((0.0, -0.470, 0.345), (0, -1, -0.6), (0.070, 0.036), tuple(MUZZLE_GREY * 1.1), 0.55, soft=0.6)
        oval((0.0, -0.500, 0.415), (0, -1, 0.05), (0.082, 0.026), INK, 0.35, soft=0.9)  # the shade under its nose
        height = sh.node("ShaderNodeSeparateXYZ")
        sh.link(sh.pos, height.inputs[0])
        paws = sh.ramp(height.outputs["Z"], 0.080, 0.095, 1.0, 0.0)
        sole = sh.ramp(height.outputs["Z"], 0.012, 0.024, 1.0, 0.0)
        for s in (1, -1):
            way = k.mirror(EYE_WAY, s).normalized()
            eye = HEAD + way * 0.215
            m = sh.oval(eye, way, (EYE_SIZE[0] * 1.9, EYE_SIZE[1] * 1.7), soft=0.60)
            m = sh.math("MULTIPLY", m, sh.math("SUBTRACT", 1.0, sh.oval(eye, way, (EYE_SIZE[0] * 1.25, EYE_SIZE[1] * 1.20), soft=0.60)))
            sh.tint(m, INK, 0.30)
            sh.tint(m, (0.60, 0.150, 0.010), 0.06)  # its eyes light the coat round them, not under them: they shut
            oval((0.104 * s, -0.420, 0.602), (0.30 * s, -1.0, 0.55), (0.032, 0.0150), BROW_GREY, 0.75, turn=-14 * s, soft=0.40)
            bowl = k.mirror(EAR, s)
            oval(bowl, k.mirror(EAR_OUT, s), (0.050, 0.049), tuple(COAL_DEEP), 0.75, soft=0.45)
            oval(bowl + Vector((0.004 * s, 0, -0.026)), k.mirror(EAR_OUT, s), (0.030, 0.020), tuple(MUZZLE_GREY), 0.55, soft=0.7)  # the hair in it
            for leg, y in ((FRONT, -0.250), (HIND, 0.150)):  # its toes
                for x in (-0.030, 0.000, 0.030):
                    toe = sh.oval((leg[2][0] * s + (0.003 + x) * s, y, 0.052), (0.25 * s * (x / 0.03 if x else 0), -1.0, 0.25), (0.0042, 0.023), soft=0.45)
                    toe = sh.math("MULTIPLY", toe, paws)
                    sh.tint(toe, INK, 0.85)
                    sh.add_height(toe, -0.0040)
            palm = Vector((FRONT[2][0] * s, FRONT[2][1] - 0.030, 0.0))  # the pads under its front paws, seen as it rears up
            for x, y, a, b in ((0, 0.018, 0.036, 0.028), (-0.040, -0.030, 0.015, 0.018), (0, -0.043, 0.016, 0.019), (0.040, -0.030, 0.015, 0.018)):
                sh.tint(sh.math("MULTIPLY", sole, sh.oval(palm + Vector((x, y, 0)), (0, 0, -1), (a, b), soft=0.25)), PAD, 0.9)

        tex = sh.node("ShaderNodeTexImage", image=heat_of, interpolation="Linear")
        sh.link(sh.node("ShaderNodeTexCoord").outputs["UV"], tex.inputs["Vector"])
        heat = sh.node_out_bw(tex.outputs["Color"])
        around = sh.ramp(heat, -0.0190, 0.0)
        around = sh.math("MULTIPLY", around, around)
        ember = sh.ramp(heat, -0.0008, 0.0008)
        sh.tint(around, WARM, 0.60)
        sh.tint(ember, EMBER_RED, 1.0)
        sh.tint(sh.ramp(heat, 0.0020, 0.0060), EMBER_ORANGE, 1.0)
        sh.tint(sh.ramp(heat, 0.0060, 0.0120), EMBER_HOT, 0.95)
        sh.add_height(ember, -0.0016)
        if glow:
            sh.add_glow(around, (0.026, 0.0026, 0.0004))
            sh.add_glow(sh.ramp(heat, -0.0030, 0.0020), (0.50, 0.030, 0.003))  # softer than its paint: this picture is half the size
            sh.add_glow(sh.ramp(heat, 0.0020, 0.0065), (0.30, 0.085, 0.003))
            sh.add_glow(sh.ramp(heat, 0.0060, 0.0120), (0.03, 0.085, 0.004))
    return shade


# ---- 3. hard parts ---------------------------------------------------------------------------
GOLD_DEEP, GOLD, GOLD_PALE = (0.55, 0.115, 0.003), (1.0, 0.340, 0.006), (1.0, 0.640, 0.070)


def gold(eye, sx: float, sy: float) -> None:
    """Paints an eye as the card's: amber under the lid, gold, a pale light pooled low, and a soft amber pupil."""
    paint, uv = eye.data.color_attributes[k.PART_PAINT], eye.data.uv_layers.active.data
    at = {loop.vertex_index: uv[loop.index].uv.copy() for loop in eye.data.loops}
    for v, (u, w) in at.items():
        a, b = (u - 0.5) / sx, (w - 0.5) / sy
        r = math.hypot(a, b)
        if r > 0.95:
            continue  # the line round it stays
        c = Vector(GOLD_DEEP).lerp(Vector(GOLD), k.smoothstep(0.85, 0.05, b)).lerp(Vector(GOLD_PALE), k.smoothstep(0.05, -0.75, b))
        c = c.lerp(Vector((0.110, 0.018, 0.001)), 0.92 * k.smoothstep(0.54, 0.34, math.hypot(a * 1.25, b - 0.04)))
        paint.data[v].color = (*c.lerp(Vector((0.30, 0.055, 0.002)), 0.75 * k.smoothstep(0.78, 0.95, r)), 1.0)


def on_front(bvh, x: float, z: float) -> tuple:
    hit, hn, _, _ = bvh.ray_cast(Vector((x, -0.90, z)), Vector((0, 1, 0)))
    return hit, hn


def build_nose(mats: dict) -> bpy.types.Object:
    """A big soft triangle of a nose, black, a pale light on its top edge."""
    bm = k.ellipsoid(NOSE, NOSE_HALF, (28, 16))
    colours = {}
    for v in bm.verts:
        q = v.co - NOSE
        z = q.z / NOSE_HALF.z
        q.x *= 1.0 + 0.16 * z - 0.10 * z * z
        if q.z > 0:
            q.z *= 0.86
        for s in (1, -1):  # its nostrils, pressed in
            d = math.hypot((q.x - 0.030 * s) / 0.017, (q.z + 0.012) / 0.013)
            if q.y < 0 and d < 1.4:
                q.y += 0.014 * k.smoothstep(1.4, 0.2, d)
        light = k.smoothstep(1.0, 0.55, math.hypot(q.x / 0.040, (q.z - 0.025) / 0.0115)) * (q.y < 0)
        colours[v] = tuple(Vector((0.0065, 0.0065, 0.010)).lerp(Vector((0.230, 0.235, 0.290)), 0.85 * light))
        v.co = NOSE + q
    bm.normal_update()
    return k.part("Nose", bm, mats["M_Nose"], smooth=True, label="Nose", colours=colours)


def build_face(body, mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits, the nose and the smile, the open mouth, where its bone sits)."""
    bvh = k.body_bvh(body)
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, HEAD, way, mats, s, size=EYE_SIZE, lid_width=0.0070)
        gold(eyes[side_][0], *EYE_SIZE)
        at, nrm = k.surface(bvh, HEAD, way)
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        for ob in eyes[side_]:  # set into the head: less proud of the skin than the kit lays it
            for v in ob.data.vertices:
                hit = bvh.ray_cast(v.co + nrm * 0.2, -nrm)[0]
                if hit is not None and (v.co - hit).dot(nrm) > 0:
                    v.co = hit + (v.co - hit) * EYE_PROUD
            f.light_flat(ob, nrm)
        inward = up.cross(nrm) * (-s)
        arc = []
        for t in np.linspace(-1.0, 1.0, 13):  # an eye squeezed shut, > and <: folded away but for a hurt (`act_face`)
            q = at + inward * (EYE_SIZE[0] * 0.90 * (1.0 - 2.0 * (t * t + 0.02) ** 0.5)) + up * (EYE_SIZE[1] * 0.50 * t)
            hit, hn = bvh.ray_cast(q + nrm * 0.2, -nrm)[:2]
            arc.append(hit + hn * 0.0014)
        lashes[side_] = k.part(f"Lash{s}", k.tube(arc, [0.0060 * (0.45 + 0.55 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 13)], 6), mats["M_Dark"], smooth=True, label="Lash")
        seats[side_] = (at - up * (EYE_SIZE[1] * 0.35), nrm)
    muzzle = [build_nose(mats)]
    fall = f.Curve([(0.0, 0.3730), (0.014, 0.3590), (0.036, 0.3520), (0.062, 0.3560), (0.086, 0.3740), (0.104, 0.4000)])
    for s in (1, -1):
        pts = []
        for x in np.linspace(0.0, 0.100, 25):
            hit, hn = on_front(bvh, s * x, float(fall.at(np.array([x]))[0][0]))
            pts.append(hit + hn * 0.0012)
        muzzle.append(k.part(f"Smile{s}", k.tube(pts, [0.0044 * (0.60 + 0.40 * math.sin(math.pi * min(1.0, 0.14 + i / 24.5))) for i in range(25)], 6), mats["M_Dark"], smooth=True, label="Mouth"))
    line = [hit + hn * 0.0012 for hit, hn in (on_front(bvh, 0.0, z) for z in np.linspace(0.412, 0.372, 7))]
    muzzle.append(k.part("NoseLine", k.tube(line, 0.0040, 6), mats["M_Dark"], smooth=True, label="Mouth"))
    # The open mouth it roars with, laid on the chin like a drawing: at rest it is folded away under the smile (`act_face`).
    heart = Vector((0.0, -0.385, 0.356))  # it is spread from in here, so that it runs on under the chin
    wide, tall = 0.056, 0.0310
    at, nrm = k.surface(bvh, heart, Vector((0, -1.0, -0.40)))
    bm, colours = bmesh.new(), {}

    def spot(r: float, a: float, lift: float):
        x, z = wide * r * math.cos(a), tall * r * math.sin(a)
        z = min(z, 0.50 * tall + 0.18 * abs(x))  # flat along the smile, round below
        hit, hn = k.surface(bvh, heart, Vector((x, -0.082, z - 0.0245)))
        v = bm.verts.new(hit + hn * lift)
        tongue = k.smoothstep(-0.05, -0.35, z / tall) * k.smoothstep(0.80, 0.55, abs(x) / wide)
        c = Vector((0.075, 0.006, 0.012)).lerp(Vector((0.78, 0.13, 0.10)), tongue)
        colours[v] = tuple(c) if r < 0.90 else INK
        return v

    turns = [2 * math.pi * i / 28 for i in range(28)]
    rings = [[spot(r, a, lift) for a in turns] for r, lift in ((0.35, 0.0030), (0.62, 0.0030), (0.86, 0.0030), (0.905, 0.0032), (1.0, 0.0026), (1.02, -0.003))]
    bm.faces.new(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(28):
            bm.faces.new((r0[i], r0[(i + 1) % 28], r1[(i + 1) % 28], r1[i]))
    bm.faces.new(rings[-1][::-1])
    gape = k.part("Gape", bm, mats["M_Mouth"], smooth=True, label="Mouth", colours=colours, facing=nrm)
    return eyes, lashes, seats, muzzle, gape, (at, nrm)


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.250, 0.320), (0, 0.090, 0.335), (0, -0.080, 0.345), (0, -0.140, 0.390), (0, -0.190, 0.450), (0, -0.460, 0.450)]
GROUND = 0.045
FLOOR = 0.02
PUFFS = ("skull", "belly")  # bones nothing else hangs from but the face and the ears: they squash and stretch


def bones(seats: dict, mouth: tuple) -> tuple:
    extra = [("skull", (0, -0.215, 0.360), (0, -0.215, 0.500), "head"), ("belly", (0, 0.060, 0.150), (0, 0.060, 0.300), "spine")]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.03), "skull"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.03), "skull")]
    extra.append(("mouth", tuple(mouth[0]), tuple(mouth[0] + mouth[1] * 0.03), "skull"))
    for s, side_ in ((1, "L"), (-1, "R")):
        extra.append((f"ear.{side_}", tuple(k.mirror((0.150, -0.200, 0.625), s)), tuple(k.mirror((0.180, -0.205, 0.705), s)), "skull"))
    return k.quadruped_bones(SPINE, FRONT, HIND, TAIL, extra=extra)


def set_weights(body) -> None:
    """Weights worked out from the shape itself, in place of the heat weights: even blends, each tuft with the part it grows on."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    step = np.vectorize(k.smoothstep)
    ears = ear_field(both(p))
    head = np.minimum(np.minimum(head_field(p), ears), tufts_field(p, ("head",)))
    trunk = np.minimum(torso_field(p), tufts_field(p, ("body",)))
    limbs = np.minimum(legs_field(p), tufts_field(p, ("front", "hind")))
    rest = np.minimum(trunk, limbs)
    skull, neck = step(-0.012, 0.055, rest - head), step(-0.070, 0.030, rest - head)
    ear = step(0.022, -0.004, ears) * step(0.655, 0.700, p[:, 2]) * step(0.085, 0.115, np.abs(p[:, 0]))
    high = p[:, 2].copy()  # a tuft goes with the part it grows on, not with what it hangs in front of
    for tuft in GROWN["front"] + GROWN["hind"]:
        on = tuft.field(p) < 0.010
        high[on] += (tuft.root[2] - high[on]) * step(0.0, 0.25, tuft.share(p[on]))
    limb = step(-0.012, 0.045, trunk - limbs) * step(0.290, 0.180, high) * step(0.02, 0.08, np.abs(p[:, 0])) * (1 - neck)
    tail = step(0.030, -0.020, ball(p, PUFF, (0.064, 0.064, 0.064))) * step(0.370, 0.420, p[:, 1])
    a, b = step(0.04, -0.12, p[:, 1]), step(0.27, 0.10, p[:, 1])
    weights = {"chest": a * 0.60, "spine": b * (1 - a) * 0.5, "hips": (1 - b) * 0.80}
    weights["belly"] = 1.0 - sum(weights.values())
    weights = {n: w * (1 - neck) * (1 - limb) * (1 - tail) for n, w in weights.items()}
    weights["tail.1"] = tail * (1 - neck) * (1 - limb)
    weights["neck"], weights["skull"] = neck * (1 - skull), neck * skull * (1 - ear)
    left, front = p[:, 0] > 0, p[:, 1] < 0.045
    for s, on_side in (("L", left), ("R", ~left)):
        weights[f"ear.{s}"] = neck * skull * ear * on_side
    low, high = step(0.050, 0.125, high), step(0.110, 0.215, high)
    for names, at in ((("upperarm", "forearm", "frontpaw"), front), (("thigh", "shin", "hindpaw"), ~front)):
        for s, on_side in (("L", left), ("R", ~left)):
            w = limb * at * on_side
            for name, part in zip(names, (low * high, low * (1 - high), 1 - low)):
                weights[f"{name}.{s}"] = w * part
    groups = {n: body.vertex_groups.new(name=n) for n in weights}
    for i in range(len(p)):
        best = sorted(((n, float(w[i])) for n, w in weights.items() if w[i] > 0.01), key=lambda x: -x[1])[:4]
        total = sum(w for _, w in best)
        for n, w in best:
            groups[n].add([i], w / total, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 120


def ears(back: float = 0.0, out: float = 0.0) -> dict:
    """Both ears alike: laid `back` and tipped `out` by so many degrees."""
    return {"ear.L": (-back, 0, out), "ear.R": (-back, 0, -out)}


def bump(t: float, a: float, b: float, c: float, d: float) -> float:
    """0, up to 1 from a to b, held, and down again from c to d."""
    return k.smoothstep(a, b, t) * k.smoothstep(d, c, t)


def idle_pose(t: float) -> tuple:
    """Two slow, sleepy breaths, the belly swelling; its nose goes to one side to sniff, then to the other; an ear flicks at each."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    look = bump(t, 0.06, 0.18, 0.34, 0.46) - 0.85 * bump(t, 0.50, 0.62, 0.80, 0.94)
    sniff = (bump(t, 0.17, 0.20, 0.31, 0.35) + bump(t, 0.61, 0.64, 0.77, 0.81)) * math.sin(2 * math.pi * 9 * t)
    flick = [bump(t, x, x + 0.02, x + 0.025, x + 0.07) for x in (0.40, 0.45, 0.88)]
    rot = {
        "hips": (0, 1.4 * math.sin(wv + 0.4), 0),
        "spine": (1.0 * math.sin(b), 0, 1.5 * look),
        "chest": (-1.4 * math.sin(b + 0.3), -1.2 * math.sin(wv + 0.4), 3.0 * look),
        "neck": (1.6 * math.sin(b + 0.8) + 2.0 * abs(look), 0, 8.0 * look),
        "head": (-2.0 * math.sin(b + 1.2) - 3.0 * abs(look) + 1.6 * sniff, -5.0 * look, 8.0 * look),
        "ear.L": (3.0 * math.sin(b - 0.8) - 18 * flick[0], 0, 3.0 * look + 16 * (flick[0] + flick[1])),
        "ear.R": (3.0 * math.sin(b - 0.8) - 18 * flick[2], 0, 3.0 * look - 18 * flick[2]),
        "tail.1": (4 * math.sin(b - 0.8), 0, 10 * math.sin(3 * wv - 0.8) * (0.35 + 0.65 * abs(look))),
    }
    return rot, {"hips": (0.004 * math.sin(wv + 0.4), 0, -0.002 * (1 - math.cos(b)))}, {"belly": 1.0 + 0.022 * math.sin(b), "skull": 1.0 + 0.007 * math.sin(b - 0.6) + 0.010 * sniff}


ATTACK_FRAMES = 45


def bent(much: float) -> dict:
    """Its forelegs bent straight ahead, so that a paw that stands (k.plant_feet) folds its leg there and not to the side."""
    return {f"{bone}.{side_}": (way * much, 0, 0) for bone, way in (("upperarm", -1), ("forearm", 2)) for side_ in "LR"}


ATTACK_KEYS = [  # crouches; rears up on its hind legs with a roar; slams both front paws down, squashed flat; bounces home
    (0, {}, {}, {}),
    (7, {**bent(30), "hips": (1, 0, 0), "chest": (3, 0, 0), "neck": (3, 0, 0), "head": (2, 0, 0), "tail.1": (-14, 0, 0), **ears(back=18)}, {"hips": (0, 0.012, -0.014)}, {"belly": 0.92, "skull": 0.93}),
    (11, {"hips": (-1, 0, 0), "chest": (3, 0, 0), "neck": (2, 0, 0), "head": (0, 0, 0), "upperarm.L": (-40, 0, 0), "upperarm.R": (-40, 0, 0), "forearm.L": (62, 0, 0), "forearm.R": (62, 0, 0), **ears(back=10)},
     {"hips": (0, 0.012, -0.024)}, {"belly": 1.0, "skull": 1.0}),
    (18, {"hips": (-25, 0, 0), "spine": (-8, 0, 0), "chest": (-6, 0, 0), "neck": (8, 0, 0), "head": (3, 0, 0), "upperarm.L": (-62, 0, 4), "upperarm.R": (-62, 0, -4),
          "forearm.L": (46, 0, 0), "forearm.R": (46, 0, 0), "tail.1": (18, 0, 0), **ears(back=-14, out=6)}, {"hips": (0, 0.030, -0.012)}, {"belly": 1.07, "skull": 1.06}),
    (21, {"hips": (-22, 0, 0), "spine": (-7, 0, 0), "chest": (-6, 0, 0), "neck": (6, 0, 0), "head": (0, 0, 0), "upperarm.L": (-66, 0, 4), "upperarm.R": (-66, 0, -4),
          "forearm.L": (40, 0, 0), "forearm.R": (40, 0, 0), "tail.1": (14, 0, 0), **ears(back=-10, out=8)}, {"hips": (0, 0.028, -0.010)}, {"belly": 1.05, "skull": 1.05}),
    (25, {"hips": (3, 0, 0), "spine": (0, 0, 0), "chest": (4, 0, 0), "neck": (2, 0, 0), "head": (2, 0, 0), **bent(30), "tail.1": (-20, 0, 0), **ears(back=26)}, {"hips": (0, -0.008, -0.012)}, {"belly": 0.95, "skull": 0.94}),
    (28, {**bent(30), "hips": (2, 0, 0), "chest": (4, 0, 0), "neck": (3, 0, 0), "head": (4, 0, 0), "tail.1": (-10, 0, 0), **ears(back=-12)}, {"hips": (0, -0.006, -0.016)}, {"belly": 0.88, "skull": 0.87}),
    (34, {**bent(12), "hips": (0, 0, 0), "chest": (0.5, 0, 0), "neck": (1, 0, 0), "head": (2, 0, 0), "tail.1": (8, 0, 0), **ears(back=8)}, {"hips": (0, -0.004, -0.006)}, {"belly": 1.03, "skull": 1.04}),
    (39, {"chest": (1, 0, 0), "head": (-1, 0, 0), "tail.1": (-3, 0, 0), **ears(back=-3)}, {"hips": (0, -0.002, -0.004)}, {"belly": 0.99, "skull": 0.985}),
    (45, {}, {}, {}),
]
HIT_FRAMES = 30
HIT_KEYS = [  # knocked back and flat, its head thrown up and aside; shakes it off
    (0, {}, {}, {}),
    (4, {"hips": (-4, 0, 5), "chest": (-6, 0, 5), "neck": (-10, 0, 8), "head": (-10, 10, 8), "tail.1": (12, 0, -12), **ears(back=30, out=10)}, {"hips": (0, 0.046, -0.014)}, {"belly": 0.90, "skull": 0.87}),
    (10, {"hips": (0, 0, 2), "chest": (0, 0, 3), "neck": (-3, 0, 4), "head": (-2, 6, 4), "tail.1": (-6, 0, 8), **ears(back=26, out=8)}, {"hips": (0, 0.034, -0.012)}, {"belly": 1.03, "skull": 1.05}),
    (15, {"chest": (0, 0, -1), "neck": (-1, 0, 3), "head": (-2, 5, 6), "tail.1": (3, 0, -4), **ears(back=6)}, {"hips": (0, 0.018, -0.010)}, {"belly": 0.98, "skull": 0.97}),
    (20, {"neck": (0, 0, -2), "head": (1, -3, -4), **ears(back=-3)}, {"hips": (0, 0.006, -0.006)}, {"belly": 1.01, "skull": 1.015}),
    (30, {}, {}, {}),
]


KNOCK = (1, 9, 0.055)  # a hit throws it off its feet: it leaves the ground at a frame, lands at another, this high between (m)


def keyed_move(keys: list, frames: int, hop: tuple | None = None):
    """The key poses as a smooth move, sampled on every frame. A `hop` is thrown on top of them: a real arc, the paws swept back in it."""
    def pose(t: float) -> tuple:
        rot, loc, scale = k.keyed(keys, t * frames)
        if hop:
            u = min(1.0, max(0.0, (t * frames - hop[0]) / (hop[1] - hop[0])))
            up = 4.0 * u * (1.0 - u)
            x, y, z = loc["hips"]
            loc["hips"] = (x, y, z + hop[2] * up)
            tuck = min(1.0, 3.0 * up)
            bend = k.smoothstep(0.0, 0.10, t) * k.smoothstep(1.0, 0.70, t)  # it starts and ends at rest
            for side_ in "LR":
                rot[f"thigh.{side_}"], rot[f"shin.{side_}"], rot[f"hindpaw.{side_}"] = (-22 * tuck, 0, 0), (8 * tuck, 0, 0), (-24 * tuck, 0, 0)
                rot[f"upperarm.{side_}"], rot[f"forearm.{side_}"] = (-10 * bend - 10 * tuck, 0, 0), (20 * bend + 2 * tuck, 0, 0)
        return rot, loc, scale
    return k.sampled(pose, frames)


WALK_FRAMES = 27
ROLL = -3.5  # degrees: under 0, the side that carries it is the high one


def walk_pose(t: float) -> tuple:
    """A heavy, rolling cub's waddle: its hips roll up over the hind leg that carries them, its shoulders over the front leg, across
    from it; the head nods after them."""
    wv = 2 * math.pi * t
    s, c = math.sin(wv), math.cos(wv)
    rot = {
        "hips": (0, ROLL * c, 4 * s), "chest": (1.5 * math.cos(2 * wv), -1.7 * ROLL * c, -6 * s),
        "neck": (2.5 * math.cos(2 * wv - 0.8), 0.7 * ROLL * c, 2 * s),
        "head": (-2.0 * math.cos(2 * wv - 1.2) - 2.5 * math.cos(2 * wv - 0.9), -5.0 * math.sin(wv - 0.5), 2 * s),
        "tail.1": (4 * math.sin(2 * wv - 0.6), 0, -16 * math.sin(wv - 0.6)),
        **ears(back=7 * math.cos(2 * wv - 1.4)),
    }
    for side_ in "LR":  # its legs bent straight ahead: where the paws go is worked out from the ground (`step_out`)
        rot.update({f"upperarm.{side_}": (-35, 0, 0), f"forearm.{side_}": (70, 0, 0), f"thigh.{side_}": (35, 0, 0), f"shin.{side_}": (-70, 0, 0)})
    loc = {"hips": (0.0, 0.0, -0.0125 - 0.0040 * math.cos(2 * wv))}
    return rot, loc, {"belly": 1.0 + 0.026 * math.cos(2 * wv + 0.3), "skull": 1.0 + 0.014 * math.cos(2 * wv - 0.5)}


STRIDE, LIFT, HANG = 0.036, 0.026, 8.0  # half a step (m), how high a paw comes up (m), how far it hangs then (degrees)


def step_out(rig, legs: list) -> float:
    """Where the paws go as it walks: flat on the ground and straight back while they carry it, then up, over and down again, the toes
    hanging. The legs bend to reach them. Returns the most a paw is out of reach (m)."""
    rig.animation_data.action = bpy.data.actions["walk"]
    worst = 0.0
    for fr in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(fr)
        for upper, lower, paw in legs:
            first = (paw in ("frontpaw.L", "hindpaw.R"))  # they step together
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


def keep_volume(rig) -> None:
    """A puff's one scale is how tall it is: as it gets shorter it gets wider."""
    for _, _, fr in each_frame(rig):
        for name in PUFFS:
            pb = rig.pose.bones[name]
            tall = pb.scale.y
            pb.scale = (tall ** -0.5, tall, tall ** -0.5)
            pb.keyframe_insert("scale", frame=fr, group=name)


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


# How tall its eyes are at frames of a move, and how far open its mouth is (0: folded away under the smile).
SHUT = 0.04  # an eye this low is shut: a drawn line takes its place
EYES = {"attack": [(0, 1.0), (7, 0.55), (13, 0.80), (22, 0.80), (26, 0.45), (30, 0.55), (36, 1.0), (45, 1.0)], "hit": [(0, 1.0), (3, SHUT), (12, SHUT), (17, 0.8), (22, 1.0), (30, 1.0)]}
GAPE = {"attack": [(0, 0.0), (10, 0.0), (16, 1.15), (24, 1.20), (28, 0.55), (31, 0.0), (45, 0.0)], "hit": [(0, 0.0), (3, 1.0), (12, 0.90), (15, 0.0), (30, 0.0)]}


def act_face(rig) -> None:
    for clip, last, fr in each_frame(rig):
        tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
        for side_ in "LR":
            pb = rig.pose.bones[f"eye.{side_}"]
            pb.scale = (1.0 + 0.10 * (1.0 - tall), tall, 1.0)
            pb.keyframe_insert("scale", frame=fr, group=pb.name)
            lash, shut = rig.pose.bones[f"lash.{side_}"], tall < 0.22 and clip == "hit"
            lash.scale = (1.0,) * 3 if shut else (0.04,) * 3
            lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.003, 0.0)
            under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.010, 0.0)) if shut else Vector()
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes under the skin meanwhile
            pb.keyframe_insert("location", frame=fr, group=pb.name)
            for path in ("scale", "location"):
                lash.keyframe_insert(path, frame=fr, group=lash.name)
        wide = between(GAPE.get(clip, [(0, 0.0), (last, 0.0)]), fr)
        pb = rig.pose.bones["mouth"]
        pb.scale = (max(0.04, wide),) * 3
        pb.location = (0.0, -0.020 * (1.0 - min(1.0, 2.5 * wide)), 0.0)
        for path in ("scale", "location"):
            pb.keyframe_insert(path, frame=fr, group=pb.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES, KNOCK), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    keep_volume(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["attack", "hit", "idle"], legs, FLOOR))
    print("paws out of reach as it walks (m):", round(step_out(rig, legs), 4))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


def net_pieces(body):
    """Which piece of the skin's net a face is on: a tuft (most of the way along it stands over the coat it grew from), the muzzle,
    an ear, the tail, a leg, or the rest."""
    at = np.array([tuple(face.center) for face in body.data.polygons])
    x, y, z = at.T
    piece = np.zeros(len(at), int)
    piece[(z < 0.115) & (np.abs(x) > 0.05)] = 5
    piece[piece == 5] += (x > 0)[piece == 5] + 2 * (y > 0.045)[piece == 5]
    piece[(y < -0.40) & (np.abs(x) < 0.115) & (z > 0.30) & (z < 0.49)] = 4
    piece[(y > 0.385) & (z > 0.36)] = 3
    ear = (z > 0.655) & (np.abs(x) > 0.095)
    piece[ear] = 1 + (x > 0)[ear]
    near = np.full(len(at), 0.007)
    for i, tuft in enumerate(tuft for part in GROWN.values() for tuft in part):
        d = tuft.field(at)
        on = (d < near) & (tuft.share(at) > 0.30)
        near[on], piece[on] = d[on], 20 + i
    tree = KDTree(len(at))
    for i, p in enumerate(at):
        tree.insert(p, i)
    tree.balance()
    return lambda middle: int(piece[tree.find(middle)[1]])


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    for s in (1, -1):
        k.eye_rest(body, HEAD, k.mirror(EYE_WAY, s), EYE_SIZE, amount=0.6)
    f.lay_net(net_pieces(body))(body)
    k.uv_unwrap = lambda ob: None  # its net is laid
    shade = shade_with(heat_picture(body, a.texture_size))
    k.paint_fields(body, base_colour(Coat(body)), masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.80, ao=0.42, top=0.08, keep_paint=True, rich=0.7)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.15)
    eyes, lashes, seats, muzzle, gape, mouth = build_face(body, mats)
    parts = eyes["L"] + eyes["R"] + muzzle + [gape, *lashes.values()]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats, mouth)
    rig = k.build_rig("Coalcub", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"skull": muzzle, "eye.L": eyes["L"], "eye.R": eyes["R"], "mouth": [gape], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]]})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
