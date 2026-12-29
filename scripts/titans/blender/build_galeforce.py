"""Builds Galeforce (the smug tornado, Gustling's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_galeforce.py -- \
      --out assets/titans/galeforce.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out assets/titans/galeforce.parts.json]
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a tornado of blue, purple and orange wind, wide and open at the top with a dark swirl inside, its rolls winding down to a thin
tail that hooks to one side; slanted glowing eyes under heavy brows, a sly smirk, arms folded over its chest; loops of wind stand off it and
end in points, with leaves, pebbles and cogs caught in them. It hovers; its front faces -Y.

Funnel, brows and arms are fields melted into one skin (section 1), and the same fields paint and weight it. The loops of wind are parts of
their own: in its idle move they come out of the funnel, run round it and sink in again.
"""

import functools
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import storm_kit as st  # noqa: E402
import titan_kit as k  # noqa: E402

TITAN_ID = "galeforce"
## Shape knobs (titan_kit, "Shape knobs"): the sizes that --overrides can change
KNOBS = [
    k.knob("rim_width", "Rim width", "Open top", 0.425, 0.395, 0.460, "m"),
    k.knob("arm_thickness", "Arm thickness", "Arms", 1.0, 0.88, 1.15, "x"),
    k.knob("brow_size", "Brow size", "Brows", 1.0, 0.8, 1.25, "x"),
    k.knob("eye_size", "Eye size", "Eyes", 1.0, 0.85, 1.15, "x"),
    k.knob("wind_size", "Wind loop size", "Wind", 1.0, 0.7, 1.3, "x"),
]
K = k.knob_values(TITAN_ID, KNOBS)
PALETTE = {  # name: (linear colour, roughness, metallic, emission); the parts take their colours point by point
    "M_Wind": ((1.0, 1.0, 1.0), 0.55, 0.0, 0.0),
    "M_Caught": ((1.0, 1.0, 1.0), 0.65, 0.0, 0.0),
    "M_Drawn": ((1.0, 1.0, 1.0), 0.60, 0.0, 0.0),
}

CELL = 0.0095  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 18300


# ---- 1. the shape, as fields -----------------------------------------------------------------
WINDS = 2  # how many winds run down the funnel side by side: the more, the steeper its rolls
# The funnel by height (m): how wide it is, where its middle lies (its tail hooks to its right), and how many rolls of wind lie above
WIDE = f.Curve([(0.035, 0.004), (0.09, 0.034), (0.15, 0.062), (0.22, 0.092), (0.30, 0.130), (0.38, 0.170), (0.46, 0.204), (0.55, 0.226), (0.68, 0.250), (0.80, 0.278), (0.90, 0.303), (1.02, 0.342), (1.14, 0.380), (1.24, 0.410), (1.34, 0.430)])
ASIDE = f.Curve([(0.035, -0.125), (0.09, -0.005), (0.15, 0.066), (0.22, 0.100), (0.30, 0.092), (0.38, 0.062), (0.46, 0.030), (0.55, 0.006), (0.68, 0.0), (1.40, 0.0)])
ROLLS = f.Curve([(0.035, 9.8), (0.07, 9.0), (0.135, 8.0), (0.21, 7.0), (0.30, 6.0), (0.41, 5.0), (0.54, 4.0), (0.70, 3.0), (0.87, 2.0), (1.06, 1.0), (1.26, 0.0), (1.40, -0.7)])
RIM = np.array((0.0, -0.005, 1.325))
TIP = math.radians(13.0)  # how far its open top is tipped to the front
RIM_UP, RIM_BACK = np.array((0.0, -math.sin(TIP), math.cos(TIP))), np.array((0.0, math.cos(TIP), math.sin(TIP)))
INSIDE = f.Curve([(-0.30, 0.010), (-0.27, 0.100), (-0.20, 0.180), (-0.10, 0.262), (0.0, K["rim_width"] - 0.048), (0.10, K["rim_width"] + 0.030)])  # how wide the hollow is, by height over the rim (m)


def step(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def unit(v) -> np.ndarray:
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def cut(a: np.ndarray, b: np.ndarray, soft: float) -> np.ndarray:
    """What two shapes have in common, the edge rounded `soft` metres wide."""
    return -f.melt(-a, -b, soft)


def middle(z) -> np.ndarray:
    """The funnel's middle at each height."""
    z = np.atleast_1d(np.array(z, float))
    return np.stack([ASIDE.at(z)[0], np.zeros(len(z)), z], axis=1)


def round_at(p: np.ndarray) -> tuple:
    """(how far round the funnel each point lies, 0 = its front, + = to its left; how far off its middle (m))."""
    x = p[:, 0] - ASIDE.at(p[:, 2])[0]
    return np.arctan2(x, -p[:, 1]), np.hypot(x, p[:, 1])


def face_share(a: np.ndarray, z: np.ndarray) -> np.ndarray:
    """1 on its face, where no roll of wind runs, 0 off it."""
    return step(1.15, 0.80, np.abs(a)) * step(0.80, 0.86, z) * step(1.24, 1.18, z)


def over_lip(a: np.ndarray, z: np.ndarray) -> tuple:
    """(how far up its own roll each point lies, 0 = its lower lip to 1 = under the lip above; how many rolls down)."""
    deep = ROLLS.at(z)[0] - WINDS * a / (2 * math.pi)
    return np.ceil(deep) - deep, deep


def funnel(p: np.ndarray) -> np.ndarray:
    a, off = round_at(p)
    z = p[:, 2]
    up, _ = over_lip(a, z)
    wide = np.maximum(WIDE.at(z)[0], 0.0015)
    roll = step(0.0, 0.16, up) * (1.0 - 0.92 * up) - 0.42  # out at its lower lip, in again up to the next
    wide = wide * (1.0 + 0.175 * roll * (1.0 - face_share(a, z)) * step(1.36, 1.22, z) * step(0.03, 0.12, z))
    d = (off - wide) * 0.80
    return np.maximum(d, 0.035 - z)


def at_rim(p: np.ndarray) -> tuple:
    """(how far over the rim's own plane (m), how far off its middle (m), how far round it)."""
    q = p - RIM
    x, y = q[:, 0], q @ RIM_BACK
    return q @ RIM_UP, np.hypot(x, y), np.arctan2(x, -y)


def cup(p: np.ndarray, d: np.ndarray) -> np.ndarray:
    """The funnel `d` with a rolled lip round its open top, hollow inside."""
    up, off, a = at_rim(p)
    d = cut(d, up, 0.030)
    lip = np.hypot((off - K["rim_width"]) / 0.046, (up + 0.012 - 0.012 * np.sin(a * 3.0 + 0.4)) / (0.055 + 0.013 * np.sin(a * 2.0 + 0.6))) - 1.0
    d = f.melt(d, lip * 0.046, 0.035)
    d = cut(d, (INSIDE.at(up)[0] - off) * 0.75, 0.020)
    for tuft in flicks():
        d = f.melt(d, tuft.field(p), 0.030)
    return d


@functools.cache
def flicks() -> list:
    """The points of wind that fly off its rim, all the way it turns."""
    out = []
    for turn, up, long, wide, lift in ((-138.0, 0.020, 0.370, 0.056, 13.0), (-52.0, -0.034, 0.240, 0.044, 8.0), (46.0, 0.004, 0.340, 0.054, 13.0), (112.0, 0.026, 0.200, 0.040, 18.0), (172.0, -0.020, 0.260, 0.044, 10.0)):
        a = math.radians(turn)
        way_ = np.array((math.sin(a), 0.0, 0.0)) - RIM_BACK * math.cos(a)
        along = np.array((math.cos(a), 0.0, 0.0)) + RIM_BACK * math.sin(a)
        out.append(f.Tuft(RIM + way_ * (K["rim_width"] + 0.020) + RIM_UP * up, way_ + 0.25 * RIM_UP, along + 0.10 * RIM_UP, long, wide, 0.034, lift=lift, bend=-0.12, sharp=1.2))
    return out


BROW = [((0.040, -0.386, 1.062), (0.130, -0.378, 1.108), (0.225, -0.325, 1.142)), (0.026, 0.037, 0.018)]  # over its left eye: along it, how thick (m)


def brow(p: np.ndarray, s: float) -> np.ndarray:
    line, thick = BROW
    return f.tube(p, [(x * s, y, z) for x, y, z in line], [t * K["brow_size"] for t in thick], steps=12)


# Its folded arms: each from the shoulder over the elbow to the hand (m). Its right arm lies on top, its hand on its left arm
ARMS = {
    "arm.R": ([(-0.250, -0.030, 0.845), (-0.332, -0.080, 0.745), (-0.306, -0.198, 0.655), (-0.180, -0.305, 0.690), (-0.025, -0.352, 0.748), (0.110, -0.342, 0.784)], [0.074, 0.088, 0.086, 0.078, 0.066, 0.053]),
    "arm.L": ([(0.250, -0.030, 0.845), (0.344, -0.120, 0.752), (0.316, -0.222, 0.650), (0.170, -0.293, 0.636), (0.020, -0.318, 0.650), (-0.130, -0.305, 0.690)], [0.074, 0.088, 0.086, 0.078, 0.068, 0.056]),
}


@functools.cache
def arm_line(name: str) -> tuple:
    """(points along an arm, how thick it is there (m))."""
    path, radii = ARMS[name]
    share, t = np.linspace(0.0, 1.0, len(path)), np.linspace(0.0, 1.0, 161)
    line = np.stack([f.Curve(list(zip(share, [q[i] for q in path]))).at(t)[0] for i in range(3)], axis=1)
    return line, f.Curve(list(zip(share, radii))).at(t)[0] * K["arm_thickness"]


def arm_local(p: np.ndarray, name: str) -> tuple:
    """(how far along an arm each point lies (0 to 1), how far off its middle line (1 = its skin), the way there)."""
    line, thick = arm_line(name)
    best, share, way_ = np.full(len(p), np.inf), np.zeros(len(p)), np.zeros_like(p)
    for i, (a, b) in enumerate(zip(line, line[1:])):
        ab = b - a
        u = np.clip((p - a) @ ab / (ab @ ab), 0.0, 1.0)
        q = p - a - u[:, None] * ab
        far = np.linalg.norm(q, axis=1) / (thick[i] + (thick[i + 1] - thick[i]) * u)
        mine = far < best
        best[mine], share[mine], way_[mine] = far[mine], (i + u[mine]) / (len(line) - 1), q[mine]
    return share, best, way_ / np.maximum(np.linalg.norm(way_, axis=1), 1e-6)[:, None]


FINGERS = [  # its right hand holding its left arm: each finger from the knuckle to its tip, its thumb last (m), how thick
    ([(0.110, -0.352, 0.822), (0.180, -0.360, 0.838), (0.242, -0.306, 0.824), (0.276, -0.216, 0.798)], [0.028, 0.029, 0.026, 0.019]),
    ([(0.118, -0.366, 0.784), (0.194, -0.376, 0.790), (0.260, -0.330, 0.776), (0.290, -0.252, 0.752)], [0.029, 0.031, 0.028, 0.020]),
    ([(0.118, -0.366, 0.744), (0.190, -0.378, 0.740), (0.252, -0.342, 0.724), (0.280, -0.280, 0.700)], [0.028, 0.030, 0.027, 0.020]),
    ([(0.108, -0.354, 0.708), (0.168, -0.370, 0.696), (0.218, -0.348, 0.680), (0.246, -0.300, 0.658)], [0.025, 0.026, 0.023, 0.017]),
    ([(0.066, -0.346, 0.812), (0.092, -0.340, 0.850), (0.128, -0.322, 0.868)], [0.033, 0.031, 0.022]),
]


def with_arm(name: str, at) -> np.ndarray:
    """Where a point near an arm goes as the slider makes that arm thicker or thinner: out from its middle line as far as its skin does."""
    line, thick = arm_line(name)
    i = int(np.argmin(np.linalg.norm(line - np.array(at), axis=1)))
    return np.array(at) + unit(np.array(at) - line[i]) * thick[i] * (1.0 - 1.0 / K["arm_thickness"])


@functools.cache
def fingers() -> list:
    """Its fingers, as thick as its arms are and laid round the left one."""
    return [([tuple(with_arm("arm.L", at)) for at in path], [r * K["arm_thickness"] for r in radii]) for path, radii in FINGERS]


@functools.cache
def flames() -> list:
    """The points of wind that lick off its elbows and shoulders: (whose arm, the tuft)."""
    out = []
    for name, s in (("arm.L", 1.0), ("arm.R", -1.0)):
        for at, way_, comb, long, wide, sway in (
            ((0.306, -0.160, 0.632), (0.60, -0.30, -0.60), (0.80, 0.75, 0.05), 0.360, 0.076, -0.26), ((0.245, -0.225, 0.588), (0.25, -0.40, -0.85), (0.90, 0.45, -0.24), 0.230, 0.058, -0.20),
            ((0.350, -0.075, 0.695), (0.95, -0.10, -0.25), (0.30, 0.95, 0.20), 0.280, 0.058, -0.28), ((0.130, -0.275, 0.572), (0.05, -0.40, -0.90), (0.95, 0.20, -0.25), 0.140, 0.040, -0.12)):
            out.append((name, f.Tuft(with_arm(name, (at[0] * s, *at[1:])), [way_[0] * s, *way_[1:]], [comb[0] * s, *comb[1:]], long, wide * K["arm_thickness"], 0.026, lift=9.0, bend=0.14, sway=sway * s, sharp=1.05)))
    return out


def arm_field(p: np.ndarray, name: str) -> np.ndarray:
    line, thick = arm_line(name)
    d = f.tube(p, [tuple(q) for q in line[::16]], list(thick[::16]), steps=24)
    for whose, tuft in flames():
        if whose == name:
            d = f.melt(d, tuft.field(p), 0.022)
    return d


def hand_field(p: np.ndarray) -> np.ndarray:
    d = None
    for path, radii in fingers():
        one = f.tube(p, path, radii, steps=8)
        d = one if d is None else f.melt(d, one, 0.006)
    return d


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    return {"funnel": cup(p, funnel(p)), "brow.L": brow(p, 1.0), "brow.R": brow(p, -1.0), "arm.L": arm_field(p, "arm.L"), "arm.R": arm_field(p, "arm.R"), "hand": hand_field(p)}


SOFT = {"brow.L": 0.030, "brow.R": 0.030, "arm.L": 0.020, "arm.R": 0.014, "hand": 0.012}  # how wide each part's seam is filled (m)


def shoulder(p: np.ndarray) -> np.ndarray:
    """1 where its arms grow out of the funnel, 0 where they lie on it."""
    return step(0.76, 0.84, p[:, 2]) * step(-0.19, -0.10, p[:, 1])


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts["funnel"]
    for name, soft in SOFT.items():
        d = f.melt(d, parts[name], soft + 0.045 * shoulder(p) * name.startswith("arm"))
    return d


BOX = ((-0.80, -0.70, 0.00), (0.80, 0.72, 1.62))


def thin_out(body) -> None:
    """Thins the skin out to TRIS_BODY triangles, its funnel less than the rest: on few tall triangles the edge of its own shadow runs down it in streaks."""
    p = np.array([tuple(v.co) for v in body.data.vertices])
    funnel_ = np.argmin(np.stack(list(part_fields(p).values()), axis=1), axis=1) == 0
    group = body.vertex_groups.new(name="thin")
    for mine, much in ((funnel_, 0.9), (~funnel_, 1.0)):
        group.add(np.nonzero(mine)[0].tolist(), much, "REPLACE")
    mod = body.modifiers.new("Thin", "DECIMATE")
    mod.ratio, mod.use_collapse_triangulate = TRIS_BODY / len(body.data.polygons), True
    mod.vertex_group, mod.vertex_group_factor = group.name, 0.012
    k.bake_modifiers(body)
    body.vertex_groups.clear()
    k.decimate(body, TRIS_BODY)  # nothing left to thin out: it sweeps up after it


def build_body() -> bpy.types.Object:
    body = f.skin_of("Galeforce", body_field, *BOX, CELL, settle=4, close=True)
    thin_out(body)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
# Deeper than the card: the game's light lifts them
INK, NIGHT, PURPLE, LILAC = (np.array(c) for c in ((0.006, 0.005, 0.026), (0.020, 0.011, 0.105), (0.072, 0.028, 0.330), (0.175, 0.078, 0.540)))
BLUE, SKY, CYAN, FOAM = (np.array(c) for c in ((0.018, 0.070, 0.440), (0.020, 0.165, 0.680), (0.028, 0.360, 0.830), (0.330, 0.780, 0.960)))
ORANGE = np.array((0.830, 0.150, 0.022))


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


@functools.cache
def strokes() -> list:
    """Brush strokes that follow the wind round the funnel: (how far round its middle lies, how many rolls down, how far it reaches to each
    side (radians), half as wide as it is (rolls), its colour, how strong, how much it climbs (rolls))."""
    rng = np.random.default_rng(5)
    out = []
    for hue, many, long, wide, strong, low, high in ((LILAC, 22, (0.7, 1.7), (0.035, 0.070), 0.75, 0.16, 0.46), (NIGHT, 22, (0.6, 1.4), (0.020, 0.036), 0.55, 0.30, 0.90),
                                                      (CYAN, 34, (0.8, 1.9), (0.050, 0.110), 0.90, 0.40, 0.88), (FOAM, 28, (0.5, 1.3), (0.022, 0.046), 0.90, 0.48, 0.80)):
        for i in range(many):
            deep = -0.6 + 9.2 * (i + rng.uniform(0.0, 1.0)) / many
            up = rng.uniform(low, high)
            out.append((rng.uniform(-math.pi, math.pi), math.ceil(deep) - up, rng.uniform(*long), rng.uniform(*wide), hue, strong, rng.uniform(-0.05, 0.11)))
    return out


def stroke_at(a: np.ndarray, rolls: np.ndarray, one: tuple) -> tuple:
    """(which points it covers, how strongly)."""
    at, deep, long, wide, _, _, climb = one
    away = (a - at + math.pi) % (2 * math.pi) - math.pi
    near = np.nonzero(np.abs(away) < long)[0]
    t = away[near] / long
    half = wide * (1.0 - t * t) ** 0.8
    off = np.abs(rolls[near] - WINDS * (at + away[near]) / (2 * math.pi) - deep + climb * t) / np.maximum(half, 1e-4)
    return near, step(1.15, 0.80, off) * step(0.0, 0.006, half)


def oval(x: np.ndarray, z: np.ndarray, cx: float, cz: float, wide: float, high: float, tilt: float) -> np.ndarray:
    """How far each point of its face lies from a spot on it, seen from the front: 1 = the edge of an oval so wide and high (m)."""
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    u, v = x - cx, z - cz
    return np.hypot((u * c + v * s) / wide, (v * c - u * s) / high)


def paint_funnel(p: np.ndarray) -> tuple:
    a, _ = round_at(p)
    z, x = p[:, 2], p[:, 0]
    rolls = ROLLS.at(z)[0]
    up, _ = over_lip(a, z)
    face = face_share(a, z)
    side_ = np.abs(np.sin(a))
    colour = blend(np.broadcast_to(PURPLE, p.shape), BLUE, step(0.18, 0.42, up))
    colour = blend(colour, SKY, 0.85 * step(0.34, 0.62, up) * step(1.02, 0.80, up))
    colour = blend(colour, NIGHT, 0.85 * step(0.86, 1.0, up))
    # its face: calm light blue, purple round its sides
    plain = blend(np.broadcast_to(SKY, p.shape), CYAN, 0.80 * step(1.0, 0.25, oval(x, z, 0.0, 0.960, 0.250, 0.110, 0.0)))
    plain = blend(plain, PURPLE, 0.85 * step(0.55, 1.05, np.abs(a)))
    plain = blend(plain, BLUE, 0.80 * step(1.13, 1.20, z))
    colour = blend(colour, plain, face)
    for one in strokes():
        near, much = stroke_at(a, rolls, one)
        colour[near] = blend(colour[near], one[4], one[5] * much * (1.0 - face[near]))
    # the lip of every roll: orange where the light of the storm catches it, a dark line under it
    glow = step(0.30, 0.75, side_ + 0.30 * np.sin(rolls * 2.1 + a * 1.5)) * step(1.26, 1.10, z)
    wave = 0.030 * np.sin(a * 5.0 + rolls * 3.0) + 0.018 * np.sin(a * 11.0)
    colour = blend(colour, ORANGE, 0.95 * glow * step(0.235 + 0.02, 0.205, up + wave) * (1.0 - face))
    line = step(0.055, 0.020, up) * (1.0 - face)
    colour = blend(colour, INK, 0.80 * line)
    # its face: the sockets of its eyes, the light on its nose and cheeks
    for s in (1.0, -1.0):
        colour = blend(colour, PURPLE, 0.90 * face * step(1.10, 0.80, oval(x, z, 0.150 * s, 1.030, 0.140, 0.072, 14.0 * s)))
        colour = blend(colour, FOAM, 0.60 * face * step(1.10, 0.75, oval(x, z, 0.165 * s, 0.938, 0.075, 0.012, 14.0 * s)))
        colour = blend(colour, LILAC, 0.80 * face * step(1.10, 0.75, oval(x, z, 0.215 * s, 0.892, 0.080, 0.013, 16.0 * s)))
    colour = blend(colour, CYAN, 0.95 * face * step(1.10, 0.70, oval(x, z, 0.0, 0.985, 0.062, 0.052, 0.0)))
    colour = blend(colour, PURPLE, 0.85 * face * step(1.10, 0.70, oval(x, z, 0.0, 1.075, 0.026, 0.050, 0.0)))
    colour = blend(colour, SKY, 0.75 * face * step(1.10, 0.75, oval(x, z, 0.0, 1.170, 0.150, 0.014, 0.0)))
    return colour, line


def paint_cup(p: np.ndarray, colour: np.ndarray, line: np.ndarray) -> tuple:
    """Its rolled rim, light on top with an orange edge, and the dark swirl inside."""
    up, off, a = at_rim(p)
    wide = K["rim_width"]
    turn = (a / (2 * math.pi)) % 1.0
    over = np.arctan2(up + 0.012, wide - off) / math.pi  # 0 = its inner side, 0.5 = its top, 1 = its outer side
    lip = step(-0.090, -0.060, up)
    outer = step(0.0, 0.010, off - INSIDE.at(up)[0] + 0.030) * lip
    wave = 0.05 * np.sin(a * 3.0 + 0.5) + 0.03 * np.sin(a * 7.0)
    c = blend(np.broadcast_to(SKY, p.shape), CYAN, step(0.72, 0.55, over + wave))
    c = blend(c, FOAM, 0.90 * step(0.12, 0.03, np.abs(over + wave * 1.4 - 0.52)) * step(0.10, 0.45, 0.5 + 0.5 * np.sin(a * 2.0 - 0.4)))
    c = blend(c, LILAC, 0.90 * step(0.80, 0.90, over + wave))
    c = blend(c, ORANGE, 0.92 * step(0.88, 0.96, over + wave) * step(0.25, 0.60, np.abs(np.sin(a))))
    c = blend(c, PURPLE, step(0.985, 1.0, over) + step(-0.010, -0.035, up + 0.012) * step(0.0, 0.03, off - wide))
    c = blend(c, PURPLE, 0.90 * step(0.22, 0.08, over))
    c = blend(c, CYAN, step(0.045, 0.062, up))
    colour = blend(colour, c, outer)
    # inside: rolls that wind down to the dark
    deep = np.clip(-up / 0.30, 0.0, 1.0)
    inside = step(0.040, 0.020, off - INSIDE.at(up)[0]) * step(0.03, -0.01, up) * step(0.022, 0.012, off - INSIDE.at(up)[0])
    w = (deep * 3.2 + turn) % 1.0
    c = blend(np.broadcast_to(PURPLE, p.shape), LILAC, 0.90 * step(0.16, 0.06, np.abs(w - 0.30)))
    c = blend(c, BLUE, 0.90 * step(0.20, 0.10, np.abs(w - 0.68)))
    c = blend(c, SKY, 0.90 * step(0.07, 0.03, np.abs(w - 0.70)) * step(0.85, 0.5, deep))
    c = blend(c, ORANGE, 0.85 * step(0.08, 0.04, np.abs(w - 0.46)) * step(0.2, 0.7, np.sin(a + 0.4)) * step(0.75, 0.55, deep))
    c = blend(c, NIGHT, step(0.35, 0.95, deep))
    crease = step(0.07, 0.02, np.minimum(w, 1.0 - w))
    c = blend(c, NIGHT, 0.85 * crease)
    inside = inside * step(0.030, 0.0, up)
    colour = blend(colour, c, inside)
    for tuft in flicks():  # the points that fly off it
        share = tuft.share(p)
        mine = step(0.012, 0.002, tuft.field(p)) * step(0.10, 0.40, share)
        high_ = (p - tuft.root - tuft.along * (share * tuft.length)[:, None]) @ RIM_UP / tuft.width
        c = blend(np.broadcast_to(SKY, p.shape), CYAN, step(-0.1, 0.35, high_))
        c = blend(blend(c, FOAM, 0.8 * step(0.35, 0.60, high_)), ORANGE, 0.95 * step(-0.12, -0.35, high_))
        colour = blend(colour, c, mine)
        inside = inside * (1.0 - mine)
    return colour, np.where(inside > 0.5, 0.5 * crease, line * (1.0 - np.maximum(outer, inside)))


def along_arm(t: np.ndarray, high: np.ndarray, lies: float, wide: float, a: float, b: float) -> np.ndarray:
    """A brush stroke along an arm from one share of its length to another, both ends drawn out to points."""
    u = np.clip((t - a) / (b - a), 0.0, 1.0)
    half = wide * (4.0 * u * (1.0 - u)) ** 0.8
    return step(1.15, 0.80, np.abs(high - lies - 0.10 * (u - 0.5)) / np.maximum(half, 1e-4)) * step(0.0, 0.01, half)


def paint(p: np.ndarray) -> tuple:
    """(colour, how deep in a dark line) at points of the skin, from the parts' own fields."""
    parts = part_fields(p)
    colour, line = paint_funnel(p)
    colour, line = paint_cup(p, colour, line)
    owner = np.argmin(np.stack(list(parts.values()), axis=1), axis=1)
    names = list(parts)
    rest = np.minimum(parts["funnel"], np.minimum(parts["brow.L"], parts["brow.R"]))
    for s, name in ((1.0, "brow.L"), (-1.0, "brow.R")):
        out = parts["funnel"] - parts[name]
        high = p[:, 2] - (1.045 + 0.44 * np.abs(p[:, 0]))
        c = blend(np.broadcast_to(SKY, p.shape), CYAN, step(-0.002, 0.012, high))
        c = blend(c, FOAM, 0.85 * step(1.1, 0.7, oval(p[:, 0], p[:, 2], 0.140 * s, 1.135, 0.062, 0.010, 24.0 * s)))
        c = blend(c, PURPLE, 0.9 * step(-0.008, -0.020, high))
        colour = blend(colour, c, step(-0.004, 0.006, out))
    for name in ("arm.L", "arm.R"):
        mine = np.nonzero(names.index(name) == owner)[0]
        near = np.nonzero(np.abs(parts[name] - np.minimum(rest, parts["arm.R" if name == "arm.L" else "arm.L"])) < 0.012)[0]
        if len(mine):
            q = p[mine]
            t, _, way_ = arm_local(q, name)
            high = way_[:, 2] - 0.45 * way_[:, 1] * 0.6
            wave = 0.10 * np.sin(t * 13.0 + (0.0 if name == "arm.L" else 1.7))
            c = blend(np.broadcast_to(PURPLE, q.shape), BLUE, step(-0.45, -0.05, high + wave))
            c = blend(c, SKY, step(0.10, 0.45, high + wave))
            c = blend(c, CYAN, 0.9 * step(0.58, 0.76, high + wave * 1.3))
            for hue, lies, wide, a0, a1 in ((LILAC, -0.16, 0.085, 0.10, 0.46), (LILAC, 0.02, 0.075, 0.55, 0.92), (BLUE, 0.50, 0.075, 0.30, 0.58), (BLUE, 0.40, 0.065, 0.66, 0.90), (PURPLE, -0.30, 0.100, 0.30, 0.70), (FOAM, 0.86, 0.048, 0.14, 0.38), (FOAM, 0.78, 0.045, 0.52, 0.80)):
                c = blend(c, hue, 0.9 * along_arm(t, high, lies, wide, a0, a1))
            c = blend(c, ORANGE, 0.95 * step(-0.62, -0.74, high + wave * 0.8))
            for whose, tuft in flames():
                if whose == name:
                    share = tuft.share(q)
                    inn = step(0.020, 0.004, tuft.field(q))
                    high_ = (q - tuft.root - tuft.along * (share * tuft.length)[:, None])[:, 2] / tuft.width
                    licks = blend(blend(np.broadcast_to(SKY, q.shape), PURPLE, step(0.12, 0.45, share - 0.10 * high_)), ORANGE, step(0.48, 0.86, share - 0.10 * high_))
                    c = blend(c, licks, inn * step(0.10, 0.35, share))
            colour[mine] = c
            line[mine] = 0.0
        seam = step(0.010, 0.002, np.abs(parts[name][near] - np.minimum(rest, parts["arm.R" if name == "arm.L" else "arm.L"])[near])) * step(0.020, 0.008, np.abs(parts[name][near]))
        colour[near] = blend(colour[near], INK, 0.75 * seam * (1.0 - shoulder(p[near])))
        line[near] = np.maximum(line[near], 0.6 * seam)
    mine = np.nonzero(parts["hand"] < np.minimum(np.minimum(parts["arm.R"], parts["arm.L"]), rest) + 0.004)[0]
    if len(mine):
        q = p[mine]
        each = np.sort(np.stack([f.tube(q, path, radii, steps=8) for path, radii in fingers()], axis=1), axis=1)
        c = blend(blend(np.broadcast_to(SKY, q.shape), PURPLE, 0.7 * step(0.016, 0.004, each[:, 1])), CYAN, 0.75 * step(0.018, 0.036, each[:, 1]))
        gap = step(0.0075, 0.0025, each[:, 1] - each[:, 0])
        other = step(0.004, 0.0, np.abs(parts["hand"] - parts["arm.L"])[mine]) * step(0.15, 0.19, q[:, 0])
        gap = np.maximum(gap, other)
        here = step(0.004, -0.002, (parts["hand"] - np.minimum(np.minimum(parts["arm.R"], parts["arm.L"]), rest))[mine])
        colour[mine] = blend(colour[mine], blend(c, INK, 0.85 * gap), here)
        line[mine] = np.maximum(line[mine], 0.8 * gap * here)
    return colour, line


# ---- 3. hard parts ---------------------------------------------------------------------------
def plain_face(p: np.ndarray) -> np.ndarray:
    """Its face without the brows: what is drawn on it lies on this."""
    return funnel(p)


class Spot:
    """A place on its face to draw at: `x` to its own left, `z` up (m). What is drawn round it is laid on the skin from the front."""

    def __init__(self, x: float, z: float):
        self.x, self.z = x, z
        self.at = self.laid([(0.0, 0.0)], 0.0)[0]
        a = math.atan2(x, -self.at.y)
        self.way = Vector((math.sin(a) * 0.8, -math.cos(a), 0.0)).normalized()

    def laid(self, points_: list, off) -> list:
        """Points drawn round it (metres to its left, up), laid on its skin, `off` in front of it."""
        p = np.array([(self.x + u, -0.60, self.z + v) for u, v in points_])
        for _ in range(40):
            p[:, 1] += plain_face(p) * 0.9
        p[:, 1] -= np.broadcast_to(np.array(off, float), len(p))
        return [Vector(q) for q in p]


def oval_line(cx: float, cy: float, rx: float, ry: float, n: int) -> list:
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def loft(rings: list, heart) -> tuple:
    """A drawn thing from its edge inward: rings of points, then the one in the middle. Returns (mesh, its rings, its middle)."""
    bm = bmesh.new()
    rows = [[bm.verts.new(q) for q in ring] for ring in rings]
    middle = bm.verts.new(heart)
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    for i in range(n):
        bm.faces.new((rows[-1][i], rows[-1][(i + 1) % n], middle))
    return bm, rows, middle


def sheet(name: str, bm: bmesh.types.BMesh, way_: Vector, mat, colour, label_: str, group: str) -> bpy.types.Object:
    """A drawn thing, one colour, lit evenly."""
    ob = k.part(name, bm, mat, colours={v: tuple(colour) for v in bm.verts}, label=label_, group=group, facing=way_)
    if sum(face.normal.dot(way_) for face in ob.data.polygons) < 0.0:
        ob.data.flip_normals()
    f.light_flat(ob, way_)
    return ob


def ribbon(points_: list, way_: Vector, wide: float, thin: float = 0.45) -> bmesh.types.BMesh:
    """A brush stroke along the points, thinner at both ends."""
    bm, rows = bmesh.new(), []
    for i, at in enumerate(points_):
        a, b = points_[max(0, i - 1)], points_[min(len(points_) - 1, i + 1)]
        across = (b - a).cross(way_).normalized()
        w = wide * (thin + (1.0 - thin) * math.sin(math.pi * i / (len(points_) - 1)) ** 0.5)
        rows.append([bm.verts.new(at + across * w), bm.verts.new(at - across * w)])
    for r0, r1 in zip(rows, rows[1:]):
        bm.faces.new((r0[0], r0[1], r1[1], r1[0]))
    return bm


EYE = (0.148, 1.034, 0.104 * K["eye_size"], 0.066 * K["eye_size"])  # how far to its side and how high each eye lies, half as wide and high (m)
SMIRK = [(-0.118, 0.903), (-0.060, 0.887), (0.000, 0.885), (0.050, 0.898), (0.086, 0.922), (0.100, 0.940)]  # from its right corner up to its left (m)


def eye_ring(share: float, down: float, s: float, n: int = 48) -> list:
    """A slanted eye's outline, its lid cut straight by the scowl, drawn at a `share` of its size, `down` shares of its height lower."""
    _, _, wide, high = EYE
    a = np.linspace(0.0, 2 * math.pi, n, endpoint=False)
    x, y = np.cos(a), np.sin(a)
    r = np.stack([(np.abs(x) ** 2.2 + np.abs(y) ** 2.2) ** (1.0 / 2.2), np.maximum(y - 0.50 * x, 0.0) / 0.34], axis=1)  # its round edge, its lid
    r = 1.0 / np.maximum((r ** 9).sum(axis=1) ** (1.0 / 9.0), 1e-3)
    out = [(u * wide * share * s, (v * share - down) * high) for u, v in zip(x * r, y * r)]
    return out if s > 0 else out[::-1]


def build_eye(side_: str, s: int, mats: dict) -> tuple:
    """(a glowing slanted eye in a thick dark line, its line when squeezed shut, where its bone sits)."""
    x, z, wide, high = EYE
    spot = Spot(x * s, z)
    title = f"{k.side(s)} eye"
    mat = k._made_material(k.EYE_STILL_MATERIAL, ((1.0, 1.0, 1.0), 0.3, 0.0, 0.0))
    ink, rimmed, glow, pale, white = (Vector(c) for c in ((0.006, 0.006, 0.026), (0.004, 0.060, 0.480), (0.006, 0.300, 0.850), (0.200, 0.780, 1.000), (0.940, 1.000, 1.000)))

    def swell(u: float, v: float) -> float:
        r = min(1.0, math.hypot(u / wide, v / high))
        return 0.0040 + 0.016 * (1.0 - r * r)

    lines = [(1.00, 0.0, ink), (0.86, 0.085, ink), (0.83, 0.090, rimmed), (0.70, 0.100, glow), (0.49, 0.100, glow), (0.39, 0.100, pale), (0.25, 0.100, white), (0.12, 0.100, white)]
    rings = []
    for share, down, _ in lines:
        ring = eye_ring(share, down, s)
        rings.append(spot.laid(ring, [swell(u, v) for u, v in ring]))
    skirt = spot.laid(eye_ring(1.0, 0.0, s), -0.010)
    bm, rows, middle_ = loft([skirt, *rings], spot.laid([(0.0, -0.100 * high)], swell(0.0, 0.0))[0])
    colours = {v: tuple(ink) for v in rows[0]}
    colours[middle_] = tuple(white)
    for row, (_, _, hue) in zip(rows[1:], lines):
        colours.update({v: tuple(hue) for v in row})
    out = [k.part(f"Eye{side_}", bm, mat, smooth=True, colours=colours, label=title, group="Eyes", facing=spot.way)]
    arc = [(wide * 0.92 * t * s, high * (0.30 * t - 0.42 * (1.0 - t * t) + 0.12)) for t in np.linspace(-1.0, 1.0, 11)]  # squeezed shut: folded away but for a hurt
    lash = sheet(f"Lash{side_}", ribbon(spot.laid(arc, 0.0070), spot.way, 0.0125), spot.way, mats["M_Drawn"], INK, title, "Eyes")
    return out, lash, spot


def build_face(mats: dict) -> tuple:
    """(what each bone of its face carries, where each bone sits)."""
    out, seats = {}, {}
    for side_, s in (("L", 1), ("R", -1)):
        parts, lash, spot = build_eye(side_, s, mats)
        out[f"eye.{side_}"], out[f"lash.{side_}"], seats[f"eye.{side_}"] = parts, [lash], spot
    spot = seats["mouth"] = Spot(0.0, 0.905)
    share = np.linspace(0.0, 1.0, len(SMIRK))
    line = [(float(f.Curve(list(zip(share, [q[0] for q in SMIRK]))).at(np.array([t]))[0][0]) - spot.x, float(f.Curve(list(zip(share, [q[1] for q in SMIRK]))).at(np.array([t]))[0][0]) - spot.z) for t in np.linspace(0.0, 1.0, 19)]
    corner = [(0.060 + 0.045 * math.cos(a) - spot.x, 0.946 + 0.042 * math.sin(a) - spot.z) for a in np.linspace(-0.62, 0.55, 9)]  # the crease in its cheek at the sly corner
    gape = oval_line(0.0, -0.004, 0.062, 0.043, 24)  # its mouth when it roars or is hurt: folded away behind the line of its smirk
    out["mouth"] = [sheet("Smirk", ribbon(spot.laid(line, 0.0050), spot.way, 0.0095, 0.22), spot.way, mats["M_Drawn"], INK, "Mouth", ""), sheet("Dimple", ribbon(spot.laid(corner, 0.0062), spot.way, 0.0080, 0.25), spot.way, mats["M_Drawn"], INK, "Mouth", "")]
    seats["gape"] = Spot(0.0, 0.918)
    out["gape"] = []
    for name, size, off, hue in (("Gape", 1.0, 0.0085, INK), ("Throat", 0.74, 0.0110, (0.120, 0.012, 0.160))):
        rings = [seats["gape"].laid([(u * size * more, v * size * more) for u, v in gape], off) for more in (1.0, 0.55)]
        bm, _, _ = loft(rings, seats["gape"].laid([(0.0, -0.004 * size)], off)[0])
        out["gape"].append(sheet(name, bm, seats["gape"].way, mats["M_Drawn"], hue, "Mouth", ""))
    return out, seats


class Loop:
    """A loop of wind: a ribbon that comes out of the funnel, runs round it standing off and ends in a point in it again. `at`: how far round
    its two ends lie (degrees, 0 = its front, + = to its left), `z`: how high (m); `off`: how far it stands off (m); `wide`: half as wide as it is (m)."""

    def __init__(self, at: tuple, z: tuple, off: float, wide: float, thick: float = 0.012, sunk: tuple = (0.80, 0.82), fat: float = 0.90):
        self.at, self.z, self.off, self.wide, self.thick, self.sunk, self.fat = at, z, off * K["wind_size"], wide * K["wind_size"], thick, sunk, fat

    def place(self, t: float) -> tuple:
        """(the point on its middle line, the way out there)."""
        a, z = math.radians(self.at[0] + (self.at[1] - self.at[0]) * t), self.z[0] + (self.z[1] - self.z[0]) * t
        body_ = float(WIDE.at(np.array([z]))[0][0])
        r = body_ * (self.sunk[0] + (self.sunk[1] - self.sunk[0]) * t) + self.off * math.sin(math.pi * t) ** 0.70
        way_ = Vector((math.sin(a), -math.cos(a), 0.0))
        return Vector(middle(z)[0]) + way_ * r + Vector((0.0, 0.0, 0.022 * math.sin(2 * math.pi * t + self.at[0]))), way_

    def half(self, t: float) -> float:
        """How wide it is there: both ends drawn out to points, the one it runs to the longer."""
        return max(0.0012, self.wide * math.sin(math.pi * t ** self.fat) ** 1.1)

    def mesh(self) -> tuple:
        """(its mesh, its colours): light on its upper edge, blue and purple outside, orange along its lower edge."""
        bm, rows, n = bmesh.new(), [], 26
        ring = [(0.0, 1.0, FOAM), (0.55, 0.72, CYAN), (0.95, 0.22, SKY), (1.0, -0.28, BLUE), (0.70, -0.68, LILAC), (0.25, -1.0, ORANGE), (-0.38, -0.45, PURPLE), (-0.38, 0.50, PURPLE)]  # (out, up, its colour)
        colours = {}
        for i in range(n + 1):
            t = i / n
            at, way_ = self.place(t)
            ahead, back = self.place(min(1.0, t + 0.01))[0], self.place(max(0.0, t - 0.01))[0]
            along = (ahead - back).normalized()
            up = way_.cross(along)
            up = (up if up.z > 0 else -up).normalized()
            out = along.cross(up)
            out = out if out.dot(way_) > 0 else -out
            up, out = up * 0.94 + out * 0.34, out * 0.94 - up * 0.34  # it leans out as the funnel does: never a flat band seen from its edge
            half = self.half(t)
            row = [bm.verts.new(at + up * v * half + out * u * min(self.thick, half * 0.9)) for u, v, _ in ring]
            rows.append(row)
            for v, (_, _, hue) in zip(row, ring):
                colours[v] = tuple(hue)
        m = len(ring)
        for a, b in zip(rows, rows[1:]):
            for i in range(m):
                bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
        for row in (rows[0], rows[-1]):
            bm.faces.new(row)
        return bm, colours


# Its loops of wind, by the bone that carries them. Those of its waist and tail run round it in pairs, each a good way behind the other
LOOPS = {
    "wind.brow.L": Loop((196.0, 28.0), (1.190, 0.945), 0.135, 0.048),
    "wind.brow.R": Loop((-150.0, -26.0), (1.120, 0.930), 0.150, 0.040, fat=1.2),
    "wind.rim.R": Loop((-215.0, -46.0), (1.320, 1.110), 0.150, 0.050),
    "wind.rim.L": Loop((160.0, 50.0), (1.300, 1.170), 0.130, 0.032),
    "wind.1": Loop((-205.0, 12.0), (0.440, 0.335), 0.140, 0.046), "wind.2": Loop((-14.0, 200.0), (0.350, 0.430), 0.135, 0.040),
    "wind.3": Loop((-30.0, 190.0), (0.205, 0.300), 0.110, 0.034, fat=1.5), "wind.4": Loop((160.0, 375.0), (0.270, 0.180), 0.105, 0.030),
}
# What is caught in them: (whose bone, how far along the loop, how high over its middle (shares of its width), what, how big (m))
CAUGHT = [
    ("wind.brow.L", 0.34, 0.2, "rock", 0.032), ("wind.brow.L", 0.70, 0.3, "leaf", 0.130), ("wind.brow.R", 0.72, 0.2, "rock", 0.032), ("wind.rim.R", 0.66, 0.3, "ember leaf", 0.140), ("wind.rim.L", 0.76, 0.2, "rock", 0.030),
    ("wind.1", 0.42, 0.2, "leaf", 0.125), ("wind.1", 0.70, 0.3, "rock", 0.028), ("wind.2", 0.52, 0.2, "ember leaf", 0.125), ("wind.3", 0.55, 0.2, "leaf", 0.115), ("wind.4", 0.50, 0.3, "rock", 0.028),
]


def sheeted(name: str, bm: bmesh.types.BMesh, mats: dict, hue, dim, group: str = "Caught in the wind") -> bpy.types.Object:
    """A thing caught in the wind: lighter on top, darker below."""
    bm.normal_update()
    low, high = min(v.co.z for v in bm.verts), max(v.co.z for v in bm.verts)
    hue, dim = Vector(hue), Vector(dim)
    colours = {v: tuple(dim.lerp(hue, (v.co.z - low) / max(1e-6, high - low))) for v in bm.verts}
    return k.part(name, bm, mats["M_Caught"], colours=colours, label=group, group="Wind")


GREEN, ROCK = ((0.200, 0.560, 0.050), (0.045, 0.250, 0.030)), ((0.420, 0.390, 0.430), (0.130, 0.105, 0.165))
FLAME, BRASS = ((0.900, 0.300, 0.045), (0.560, 0.085, 0.020)), ((0.860, 0.300, 0.030), (0.360, 0.070, 0.022))


def pebble(at: Vector, way_: Vector, big: float, seed: int) -> bmesh.types.BMesh:
    """A small chipped stone, its flat faces big enough to catch the light."""
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    turn = Vector((0.0, 0.0, 1.0)).rotation_difference(way_)
    for v in bm.verts:
        q = v.co.normalized() * float(rng.uniform(0.84, 1.12))
        v.co = at + turn @ Vector((q.x * big, q.y * big * 0.82, q.z * big * 0.74))
    return bm


def thing(name: str, what: str, at: Vector, way_: Vector, along: Vector, big: float, mats: dict, seed: int) -> bpy.types.Object:
    if what == "rock":
        return sheeted(name, pebble(at + way_ * big * 0.35, (way_ + Vector((0.0, 0.0, 0.5))).normalized(), big, seed), mats, *ROCK)
    if what == "cog":
        return sheeted(name, st.cog(at + way_ * big * 0.24, way_, big, teeth=8, thickness=big * 0.42, hole=0.36), mats, *BRASS)
    way2 = (along + Vector((0.0, 0.0, 0.75)) + way_ * 0.80).normalized()
    return sheeted(name, k.leaf(at - way2 * big * 0.12, way2, way_, big, big * 0.50, curl=0.22, thickness=0.009), mats, *(FLAME if what == "ember leaf" else GREEN))


def way(round_: float) -> np.ndarray:
    """The way out of its middle, `round_` degrees round from its front (+ = to its left)."""
    return np.array((math.sin(math.radians(round_)), -math.cos(math.radians(round_)), 0.0))


@functools.cache
def sunk(bone: str, sweep: float) -> float:
    """How small a loop has to be to lie inside the funnel with all that is caught in it, wherever it is on its way (up to `sweep` degrees round to either side)."""
    loop = LOOPS[bone]
    points = []
    for t in np.linspace(0.0, 1.0, 33):
        (at, out), half = loop.place(t), loop.half(t)
        points += [at + out * loop.thick + Vector((0.0, 0.0, half * s)) for s in (1.0, -1.0)]
    for whose, t, _, what, big in CAUGHT:
        if whose == bone:
            at, out = loop.place(t)
            points += [at + (out * 0.80 + Vector((x, y, z))).normalized() * big * (1.0 if what != "rock" else 1.4) for x in (0.7, -0.7) for y in (0.7, -0.7) for z in (0.3, 0.9)]
    pivot = middle((loop.z[0] + loop.z[1]) / 2)[0]
    q = np.array([tuple(p) for p in points]) - pivot
    a = np.radians(np.arange(-sweep, sweep + 1.0, 8.0))
    turned = np.concatenate([np.stack([q[:, 0] * math.cos(b) - q[:, 1] * math.sin(b), q[:, 0] * math.sin(b) + q[:, 1] * math.cos(b), q[:, 2]], axis=1) for b in a])
    for size in np.arange(0.70, 0.10, -0.01):
        p = pivot + turned * size
        if (np.hypot(p[:, 0] - ASIDE.at(p[:, 2])[0], p[:, 1]) < 0.84 * WIDE.at(p[:, 2])[0]).all():
            return float(size)
    raise RuntimeError(f"{bone} is too big to go back inside the funnel")


def build_wind(mats: dict) -> dict:
    """What each bone of its wind carries: the loops with what is caught in them, and what lies in its open top and on its waist."""
    out = {}
    for i, (bone, loop) in enumerate(LOOPS.items()):
        bm, colours = loop.mesh()
        out[bone] = [k.part(f"Loop{i}", bm, mats["M_Wind"], smooth=True, colours=colours, label="Wind loops", group="Wind")]
    for i, (bone, t, up, what, big) in enumerate(CAUGHT):
        loop = LOOPS[bone]
        (at, way_), (ahead, _) = loop.place(t), loop.place(t + 0.01)
        out[bone].append(thing(f"Caught{i}", what, at + way_ * loop.thick * 1.1 + Vector((0.0, 0.0, up * loop.half(t))), way_, (ahead - at).normalized(), big, mats, i))
    out["rim"] = []
    for i, (turn, up, what, big) in enumerate(((-142.0, -0.075, "cog", 0.074), (165.0, -0.030, "leaf", 0.120), (138.0, -0.085, "rock", 0.040), (118.0, -0.030, "rock", 0.030))):  # on the far inner side of its open top
        a = math.radians(turn)
        out_ = unit(np.array((math.sin(a), 0.0, 0.0)) - RIM_BACK * math.cos(a))
        at = RIM + RIM_UP * up + out_ * float(INSIDE.at(np.array([up]))[0][0])
        back = unit(-out_ * 0.80 + RIM_UP * 0.60)
        out["rim"].append(thing(f"Swirled{i}", what, Vector(at + back * 0.022), Vector(back), Vector(np.cross(out_, RIM_UP)), big, mats, 20 + i))
    at, nrm = f.onto(lambda p: cup(p, funnel(p)), middle(0.492)[0], way(-13.0), far=0.5)
    out["tail.1"] = [thing("Carried", "cog", Vector(at + nrm * 0.004), Vector(nrm), Vector((0.8, 0.0, 0.3)), 0.058, mats, 30)]
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
TAIL = [("tail.1", 0.620, 0.420), ("tail.2", 0.420, 0.260), ("tail.3", 0.260, 0.140), ("tail.4", 0.140, 0.035)]


def bones(seats: dict) -> list:
    def on(z: float) -> tuple:
        return tuple(middle(z)[0])

    out = [("root", (0, 0, 0), (0, 0.25, 0), None), ("lean", on(0.45), on(0.62), "root"), ("core", on(0.62), on(0.88), "lean"), ("top", on(0.88), on(1.24), "core"), ("rim", on(1.24), on(1.42), "top")]
    parent = "core"
    for name, z0, z1 in TAIL:
        out.append((name, on(z0), on(z1), parent))
        parent = name
    out += [("arms", (0.0, -0.10, 0.76), (0.0, -0.34, 0.76), "core"), ("fingers", (0.115, -0.345, 0.775), (0.250, -0.345, 0.775), "arms")]
    for side_, s in (("L", 1.0), ("R", -1.0)):
        out.append((f"brow.{side_}", (0.050 * s, -0.340, 1.066), (0.210 * s, -0.300, 1.135), "top"))
    for bone, spot in seats.items():
        out.append((bone, tuple(spot.at), tuple(spot.at + Vector((0.0, 0.0, 0.05))), "top"))
        if bone.startswith("eye"):
            out.append((bone.replace("eye", "lash"), tuple(spot.at), tuple(spot.at + spot.way * 0.05), "top"))
    for bone, loop in LOOPS.items():
        z = (loop.z[0] + loop.z[1]) / 2
        out.append((bone, on(z), on(z + 0.08), "top" if z > 0.88 else "tail.1" if z > 0.37 else "tail.2"))
    return out


def set_weights(body) -> None:
    """Weights by height along the funnel and from the parts' own fields: arms, fingers and brows ride bones of their own."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    z = p[:, 2]
    joints = [("rim", 1.26, 1.18), ("top", 0.960, 0.840), ("core", 0.690, 0.560), ("tail.1", 0.460, 0.370), ("tail.2", 0.290, 0.220), ("tail.3", 0.165, 0.105), ("tail.4", 0.0, 0.0)]
    total, left = {}, np.ones(len(p))
    for name, high, low in joints:  # from the rim down: what is over a joint goes to the bone there, the rest further down
        mine = left * (step(low, high, z) if high > 0.0 else 1.0)
        total[name], left = mine, left - mine
    parts = part_fields(p)
    nearest = np.minimum.reduce(list(parts.values()))
    near = {name: np.exp(-(d - nearest) / 0.012) for name, d in parts.items()}
    whole = np.sum(list(near.values()), axis=0)
    own = {"arms": (near["arm.L"] + near["arm.R"]) / whole, "fingers": near["hand"] / whole, "brow.L": near["brow.L"] / whole, "brow.R": near["brow.R"] / whole}
    share, _, _ = arm_local(p, "arm.R")
    left_, _, _ = arm_local(p, "arm.L")
    own["arms"] = own["arms"] * step(0.0, 0.30, np.where(near["arm.R"] > near["arm.L"], share, left_))  # their shoulders stay on the funnel
    rest = 1.0 - np.sum(list(own.values()), axis=0)
    total = {**{name: w * rest for name, w in total.items()}, **own}
    groups = {n: body.vertex_groups.new(name=n) for n in total}
    for i in range(len(p)):
        some = sorted(((n, float(w[i])) for n, w in total.items()), key=lambda x: -x[1])[:4]
        some = [(n, w) for n, w in some if w > 0.015]
        for n, w in some:
            groups[n].add([i], w / sum(w for _, w in some), "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
# A floater has no feet to plant: its weight shows in the sway (its middle leads, rim and tail follow a beat later), in a coil before the
# spin and an overshoot after it. "lean" tips and carries the whole of it, "core" turns it about its own middle.
FLOAT = 0.080  # how far over its place in the model it hovers (m)
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 120, 48, 24, 30
CLIPS = ("idle", "attack", "hit", "walk")
RUNNING = {"wind.1": (0.77, 0.15), "wind.2": (0.27, 0.60), "wind.3": (0.72, 0.13), "wind.4": (0.30, 0.63)}  # the loops that run round it, and where in its run each one is as its idle and its walk begin: there they flow into each other without a jump (test_titan_motion.gd)
SWEEP = 53.0  # how far it runs to either side of its place (degrees)


def bump(fr: float, a: float, b: float, c: float, d: float) -> float:
    """0, up from a to b, 1, down from c to d."""
    return k.smoothstep(a, b, fr) * (1.0 - k.smoothstep(c, d, fr))


def running(bone: str, share: float, out_for: float = 0.68) -> tuple:
    """(how far round (degrees), how big) a loop is at a share of its run: it comes out of the funnel, runs round it, sinks in and goes back
    unseen. `out_for`: the share of a run in which it is out."""
    share, small = share % 1.0, sunk(bone, SWEEP)
    if share < out_for:
        t = share / out_for
        return -SWEEP + 2.0 * SWEEP * t, small + (1.0 - small) * bump(t, 0.0, 0.42, 0.58, 1.0)
    return SWEEP - 2.0 * SWEEP * (share - out_for) / (1.0 - out_for), small


def tail_wave(w: float, side_: float, fore: float, late: float = 0.7) -> dict:
    """Its tail's bones, each a beat after the one above."""
    return {name: (fore * (1.0 + 0.35 * i) * math.sin(w - late * (i + 1) + 0.6), side_ * (1.0 + 0.35 * i) * math.sin(w - late * (i + 1)), 0.0) for i, (name, _, _) in enumerate(TAIL)}


def idle_pose(t: float) -> tuple:
    """Hovering, arms folded, its tail winding under it; it looks you up and down, taps its fingers on its arm, lifts a brow and grins."""
    w, fr = 2 * math.pi * t, t * IDLE_FRAMES
    look = -11.0 * bump(fr, 14, 26, 42, 54) + 9.0 * bump(fr, 60, 72, 92, 106)
    proud = bump(fr, 62, 74, 90, 106)
    tap = sum(bump(fr, a, a + 2, a + 3, a + 6) for a in (18, 26, 34, 80, 88))
    rot = {
        "lean": (2.0 * math.sin(w + 0.5) - 4.0 * proud, 3.5 * math.sin(w), 0.0), "core": (0.0, 0.0, 5.0 * math.sin(w - 0.3) + 0.35 * look),
        "top": (2.0 * math.sin(2 * w - 0.6) - 3.0 * proud, -4.0 * math.sin(w - 0.6), 0.65 * look), "rim": (3.0 * math.sin(2 * w - 1.3), -3.5 * math.sin(w - 1.3), 0.0),
        **tail_wave(2 * w, 6.0, 4.0), "arms": (2.0 * math.sin(2 * w - 0.4) - 3.0 * proud, 0.0, 0.0), "fingers": (0.0, 0.0, 15.0 * tap),
        "brow.L": (0.0, -9.0 * proud, 0.0),
    }
    loc = {"lean": (0.0, 0.0, FLOAT + 0.024 * math.sin(2 * w)), "brow.L": (0.0, 0.0, 0.020 * proud), "arms": (0.0, 0.0, 0.006 * math.sin(2 * w - 0.4) + 0.010 * proud)}
    size = {"core": 1.0 + 0.010 * math.sin(2 * w + 0.8) + 0.020 * proud}
    for i, bone in enumerate(LOOPS):
        if bone in RUNNING:
            turn, big = running(bone, RUNNING[bone][0] + 2 * t)
            rot[bone], size[bone] = (0.0, 0.0, turn), big
        else:
            rot[bone] = (0.0, 0.0, 9.0 * math.sin(2 * w + 1.7 * i))
            size[bone] = 1.0 + 0.035 * math.sin(2 * w + 1.7 * i + 1.0)
    return rot, loc, size


REST = (0.0, 0.0, FLOAT)
ATTACK_KEYS = [  # it draws back and coils up its wind, then spins forward in a rush, and stands there with its arms folded as if nothing had been
    (0, {}, {"lean": REST}, {}),
    (7, {"lean": (-17, 0, 0), "top": (-6, 0, 0), "rim": (-5, 0, 0), "arms": (-6, 0, 0), "tail.1": (12, 0, 0), "tail.2": (12, 0, 0), "tail.3": (10, 0, 0)}, {"lean": (0, 0.13, FLOAT - 0.03), "arms": (0, 0, 0.012)}, {"core": 0.93}),
    (12, {"lean": (15, 0, 0), "top": (6, 0, 0), "rim": (4, 0, 0), "tail.1": (-16, 0, 0), "tail.2": (-10, 0, 0), "tail.3": (-8, 0, 0)}, {"lean": (0, -0.20, FLOAT + 0.05), "arms": (0, 0, -0.022)}, {"core": 1.08}),
    (17, {"lean": (19, 0, 0), "top": (5, 0, 0), "tail.1": (-18, 6, 0), "tail.2": (-8, 8, 0), "tail.3": (-6, 10, 0)}, {"lean": (0, -0.30, FLOAT + 0.07), "arms": (0, 0, -0.024)}, {"core": 1.10}),
    (24, {"lean": (7, 0, 0), "top": (0, 0, 0), "tail.1": (-3, -5, 0), "tail.2": (-4, -7, 0)}, {"lean": (0, -0.27, FLOAT + 0.05)}, {"core": 1.05}),
    (31, {"lean": (-9, 3, 0), "top": (-5, 0, 0), "rim": (-6, 0, 0), "arms": (-4, 0, 0), "tail.1": (8, 0, 0), "tail.2": (9, 0, 0), "brow.L": (0, -10, 0)}, {"lean": (0, -0.16, FLOAT + 0.02), "brow.L": (0, 0, 0.022), "arms": (0, 0, 0.010)}, {"core": 0.98}),
    (40, {"lean": (2, -2, 0), "top": (1, 0, 0), "rim": (2, 0, 0), "tail.1": (-3, 0, 0), "tail.2": (-3, 0, 0), "brow.L": (0, -7, 0)}, {"lean": (0, -0.02, FLOAT), "brow.L": (0, 0, 0.015)}, {"core": 1.01}),
    (48, {}, {"lean": REST}, {}),
]
HIT_KEYS = [  # struck from the front: bent back like a reed, its wind blown wide, then wobbling round like a top until it stands
    (0, {}, {"lean": REST}, {}),
    (3, {"lean": (-20, 0, 0), "core": (0, 0, 12), "top": (-14, 0, 0), "rim": (-10, 0, 0), "arms": (-12, 0, 0), "tail.1": (16, 0, 0), "tail.2": (14, 0, 0), "tail.3": (12, 0, 0), "brow.L": (0, -16, 0), "brow.R": (0, 16, 0)}, {"lean": (0, 0.13, FLOAT + 0.01), "arms": (0, 0, 0.020), "brow.L": (0, 0, 0.026), "brow.R": (0, 0, 0.026)}, {"core": 0.95}),
    (8, {"lean": (-8, 15, 0), "core": (0, 0, -10), "top": (9, 8, 0), "rim": (7, 6, 0), "arms": (5, 0, 0), "tail.1": (-8, -12, 0), "tail.2": (-6, -14, 0), "tail.3": (0, -14, 0), "brow.L": (0, -12, 0), "brow.R": (0, 12, 0)}, {"lean": (0.02, 0.20, FLOAT + 0.03), "brow.L": (0, 0, 0.020), "brow.R": (0, 0, 0.020)}, {"core": 1.03}),
    (13, {"lean": (6, -10, 0), "core": (0, 0, 5), "top": (-4, -5, 0), "rim": (-3, -4, 0), "tail.1": (4, 9, 0), "tail.2": (4, 10, 0), "tail.3": (0, 10, 0)}, {"lean": (-0.01, 0.12, FLOAT + 0.01)}, {"core": 0.99}),
    (18, {"lean": (-2, 5, 0), "top": (1, 2, 0), "tail.1": (0, -4, 0), "tail.2": (0, -5, 0)}, {"lean": (0, 0.03, FLOAT)}, {"core": 1.005}),
    (24, {}, {"lean": REST}, {}),
]
WIND_AT = {  # its loops: (frame, how far round (degrees), how big)
    "attack": [(0, 0.0, 1.0), (7, -46.0, 0.80), (13, 30.0, 1.42), (20, 66.0, 1.55), (28, 50.0, 1.22), (38, 10.0, 0.94), (48, 0.0, 1.0)],
    "hit": [(0, 0.0, 1.0), (3, -64.0, 1.16), (11, 26.0, 1.08), (17, -10.0, 0.96), (24, 0.0, 1.0)],
}


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def blown(clip: str, fr: float, rot: dict, size: dict) -> None:
    """Its loops of wind in a move that is played once: the ones at its rim and brow go a part of the way. The others begin and end where they are as its
    idle begins, or they would have to catch up with it in the blend."""
    turn, big = (between([(at, one[i]) for at, *one in WIND_AT[clip]], fr) for i in (0, 1))
    last = WIND_AT[clip][-1][0]
    away = bump(fr, 0, 6, last * 0.60, last)
    for bone in LOOPS:
        share = 1.0 if bone in RUNNING else 0.60
        round_ = min(turn * share, 6.0) if bone in ("wind.brow.R", "wind.rim.R") else turn * share  # any further and their points cross its eyes
        if bone in RUNNING:
            at, small = running(bone, RUNNING[bone][0])
            rot[bone], size[bone] = (0.0, 0.0, at + (round_ - at) * away), small + (big - small) * away
            continue
        rot[bone], size[bone] = (0.0, 0.0, round_), 1.0 + (big - 1.0) * 0.25


def attack_pose(t: float) -> tuple:
    fr = t * ATTACK_FRAMES
    rot, loc, size = k.keyed(ATTACK_KEYS, fr)
    spin = 0.0 if t >= 1.0 else -58.0 * bump(fr, 0, 7, 7, 13) + 720.0 * k.smoothstep(6, 26, fr) + 16.0 * bump(fr, 22, 28, 28, 35) - 9.0 * bump(fr, 31, 36, 36, 43)
    rot["core"] = (0.0, 0.0, spin)
    blown("attack", fr, rot, size)
    return rot, loc, size


def hit_pose(t: float) -> tuple:
    rot, loc, size = k.keyed(HIT_KEYS, t * HIT_FRAMES)
    blown("hit", t * HIT_FRAMES, rot, size)
    return rot, loc, size


def walk_pose(t: float) -> tuple:
    """Rushing along: tipped forward, it weaves from side to side, its tail streaming and whipping behind it, its loops running faster."""
    w = 2 * math.pi * t
    rot = {
        "lean": (11.0 + 3.0 * math.sin(2 * w), 9.0 * math.sin(w), 0.0), "core": (0.0, 0.0, 15.0 * math.sin(w + 0.5)), "top": (-5.0 + 2.5 * math.sin(2 * w - 0.7), -6.0 * math.sin(w - 0.6), -9.0 * math.sin(w + 0.1)),
        "rim": (4.0 * math.sin(2 * w - 1.4), -5.0 * math.sin(w - 1.2), 0.0), "arms": (3.0 * math.sin(2 * w - 0.6), 0.0, 0.0),
    }
    for name, (x, y, z) in tail_wave(w, 14.0, 0.0, 0.8).items():
        rot[name] = ((-13.0 if name == "tail.1" else 0.0) + 4.0 * math.sin(2 * w - 1.0), y, z)
    size = {"core": 1.0 + 0.020 * math.sin(2 * w + 0.4)}
    for i, bone in enumerate(LOOPS):
        if bone in RUNNING:
            turn, big = running(bone, RUNNING[bone][1] + t, 0.52)
            rot[bone], size[bone] = (0.0, 0.0, turn), big
        else:
            rot[bone] = (0.0, 0.0, 13.0 * math.sin(2 * w + 1.7 * i))
            size[bone] = 1.06 + 0.06 * math.sin(2 * w + 1.7 * i + 1.0)
    return rot, {"lean": (0.030 * math.sin(w), 0.020 * math.sin(2 * w), FLOAT + 0.020 + 0.022 * math.sin(2 * w - 0.6))}, size


def each_frame(rig):
    """(clip, its last frame, frame), with the scene on it."""
    for clip in CLIPS:
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            yield clip, last, fr


SHUT = 0.04  # how low an eye goes when it squeezes shut
LASHED = 0.30  # an eye lower than this is folded away: a drawn line takes its place
BLINKS = ((49, 56), (110, 117))  # in its idle: (the frame its eyes begin to shut, the frame they are open again)
EYES_AT = {"attack": [(0, 1.0), (6, 0.80), (12, 1.16), (26, 1.12), (34, 0.82), (42, 0.86), (48, 1.0)], "hit": [(0, 1.0), (2, SHUT), (13, SHUT), (15, 1.0), (18, 1.10), (24, 1.0)]}  # how far open they are: (frame, share)
MOUTH_AT = {"attack": [(0, 1.0), (12, 1.10), (26, 1.10), (34, 1.22), (42, 1.16), (48, 1.0)]}  # how wide its smirk is
GASP = (1, 3, 11, 14)  # in its hit: its smirk gives way to an open mouth, and comes back


def act_face(rig) -> None:
    """Its eyes blink, narrow and squeeze shut; its smirk widens, and drops when it is hit."""
    for clip, last, fr in each_frame(rig):
        open_, wide, gasp = between(EYES_AT[clip], fr) if clip in EYES_AT else 1.0, between(MOUTH_AT[clip], fr) if clip in MOUTH_AT else 1.0, 0.0
        if clip == "idle":
            for a, b in BLINKS:
                open_ = min(open_, max(0.14, abs(2.0 * (fr - a) / (b - a) - 1.0) * 1.5 - 0.5) if a <= fr <= b else 1.0)
            proud = bump(fr, 62, 74, 90, 106)
            open_, wide = open_ * (1.0 - 0.14 * proud), 1.0 + 0.16 * proud
        elif clip == "hit":
            gasp = bump(fr, *GASP)
        shut = open_ < LASHED and clip != "idle"
        # the line comes a frame before the eye goes and stays a frame longer: never a face without eyes
        drawn = clip == "hit" and min(between(EYES_AT[clip], min(last, max(0, fr + i))) for i in (-1, 0, 1)) < LASHED
        for side_ in "LR":
            pb, lash = rig.pose.bones[f"eye.{side_}"], rig.pose.bones[f"lash.{side_}"]
            pb.scale = (SHUT,) * 3 if shut else (max(1.0, open_ ** 0.4), open_, 1.0)
            lash.scale = (1.0,) * 3 if drawn else (0.04,) * 3
            lash.location = (0.0, 0.0, 0.0) if drawn else (0.0, -0.014, 0.0)
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ (lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.014, 0.0))) if shut else Vector()  # the eye itself goes under its skin meanwhile
            for one in (pb, lash):
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)
        for bone, size, seen in (("mouth", wide, gasp < 0.5), ("gape", 0.6 + 0.5 * gasp, gasp >= 0.5)):
            pb = rig.pose.bones[bone]
            pb.scale = (size,) * 3 if seen else (0.04,) * 3
            pb.location = Vector() if seen else pb.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, 0.016, 0.0))
            pb.keyframe_insert("scale", frame=fr, group=pb.name)
            pb.keyframe_insert("location", frame=fr, group=pb.name)


def clips(rig) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = [("Funnel", ""), ("Left brow", "Brows"), ("Right brow", "Brows"), ("Left arm", "Arms"), ("Right arm", "Arms"), ("Right hand", "Arms"), ("Open top", ""), ("Tail", "")]  # what its skin is called in the part map: (name, group)


def owners(p: np.ndarray) -> np.ndarray:
    """Which of LABELS each point of the skin belongs to."""
    owner = np.argmin(np.stack(list(part_fields(p).values()), axis=1), axis=1)
    up, off, _ = at_rim(p)
    owner[(owner == 0) & ((up > -0.060) | (off < INSIDE.at(up)[0] + 0.012) & (up > -0.32))] = 6
    owner[(owner == 0) & (p[:, 2] < 0.40)] = 7
    return owner


def label(body) -> None:
    p = np.array([tuple(v.co) for v in body.data.vertices])
    ids = np.array([k.part_id(name, "soft", group) for name, group in LABELS], dtype=np.int32)
    k._set_part_attr(body.data, ids[owners(p)])


def net_pieces(body) -> np.ndarray:
    """Which piece of the skin's net each face is on: the funnel in strips from its rim to its tail, its hollow, and arms and brows on their own."""
    at = np.array([tuple(face.center) for face in body.data.polygons])
    owner = owners(at)
    a, _ = round_at(at)
    up, off, turn = at_rim(at)
    out = 100 + owner * 10
    main_ = (owner == 0) | (owner == 7)
    out[main_] = np.floor((a[main_] + math.pi) / (2 * math.pi) * 5.999).astype(int) + 10 * (at[main_, 2] < 0.62)
    top_ = owner == 6
    out[top_] = 200 + np.floor((turn[top_] + math.pi) / (2 * math.pi) * 5.999).astype(int) + 10 * ((off[top_] < K["rim_width"]) & (up[top_] < 0.03))
    return out


def paint_pictures(body, size: int) -> tuple:
    """(where the skin is, its colours, its dark lines) for every pixel of its net."""
    p, n = f.where(body, size)
    on = np.nonzero(np.linalg.norm(n, axis=1) > 0.5)[0]
    colour, line = np.zeros((len(p), 3)), np.zeros(len(p))
    for some in np.array_split(on, max(1, len(on) // 200000)):
        colour[some], line[some] = paint(p[some])
    covered = np.zeros(len(p), bool)
    covered[on] = True
    return covered, *(f.picture(name, values, size) for name, values in (("Paint", colour), ("Lines", line)))


def shade_with(colours, lines):
    def shade(sh: k.Shader) -> None:
        uv = sh.node("ShaderNodeTexCoord").outputs["UV"]

        def read(img):
            tex = sh.node("ShaderNodeTexImage", image=img, interpolation="Linear")
            sh.link(uv, tex.inputs["Vector"])
            return tex.outputs["Color"]

        sh.colour = read(colours)
        sh.add_height(sh.node_out_bw(read(lines)), -0.0035)  # the seams of its arms, fingers and rolls are sunk
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    f.lay_charts(body, net_pieces(body), spread=70.0)
    k.uv_unwrap = lambda ob: None  # its net is laid
    covered, *pictures = paint_pictures(body, a.texture_size)
    f.true_normals(body.data, body_field)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade_with(*pictures), a.blend_dir, a.texture_size, roughness=0.50, ao=0.40, top=0.05, keep_paint=True, rich=0.6)
    for what in ("colour", "normal"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    rides, seats = build_face(mats)
    rides.update(build_wind(mats))
    parts = [one for some in rides.values() for one in some]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    rig = k.build_rig("Galeforce", bones(seats))
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, rides)
    clips(rig)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
