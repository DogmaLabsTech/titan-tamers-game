"""Builds Magmite (the little lava blob, Magmaw's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_magmite.py -- \
      --out assets/titans/magmite.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a warm, glossy egg of molten lava, fullest a little below its middle, golden orange at its heart
and running down into deep red at its foot, where it melts into two stubby feet; two short arms lifted like wings, a
bright coat of lava running over each and hanging off it in drips of every length, one drop just let go; big shiny
amber eyes and a wide open laugh; cream gloss marks on its brow, a few golden bubbles low in its skin. About
0.74 m tall (Magmaw, its next stage, is 1.62 m); front faces -Y.

Molten things show every wobble, so the skin is not made of lumps: egg, feet, arms and drips are smooth fields melted
together (section 1), the mouth is carved into them, and the mesh is laid exactly on the result.

Moves with weight, sampled on every frame, feet held where they stand. It is all head: everything above
the feet hangs from the `neck` and `head` bones, which a fight turns. The whole blob squashes and stretches on three bones alike
(`SQUASH`, wider as they get shorter), the arms and the drips follow late, and drops of lava leave the longest drips (`fly_drops`).
`idle` (4 s): breathes and sways, then a happy wobble that shakes two drops loose. `attack` (1.3 s): sinks and spreads,
springs off the ground and flings its lava forward, lands in a squash and wobbles home. `hit` (1 s): knocked flat and back,
drops flying off. `walk` (0.73 s): a bouncy waddle, rolling over the standing foot.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "magmite"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.52, 0.215, 0.003), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.022, 0.004, 0.002), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 0.98, 0.9), 0.2, 0.0, 1.0),
    "M_Dark": ((0.055, 0.007, 0.004), 0.6, 0.0, 0.0),
    "M_Tongue": ((1.0, 1.0, 1.0), 0.45, 0.0, 0.0),  # painted by vertex
    "M_Lava": ((1.0, 1.0, 1.0), 0.3, 0.0, 0.0),  # painted by vertex: the loose drops
}
# The skin, deeper and redder than the card: the game's light lifts it back.
GOLD = Vector((0.33, 0.110, 0.001))
ORANGE = Vector((0.28, 0.046, 0.0008))
RED = Vector((0.205, 0.0120, 0.001))
CRIMSON = (0.150, 0.0025, 0.015)
MAROON = (0.090, 0.0012, 0.018)
SEAM = (0.70, 0.24, 0.008)  # the hot line where one flow lies over the next
BUBBLE = (0.80, 0.34, 0.012)
GLOSS = (1.0, 0.72, 0.26)
MOUTH = (0.085, 0.006, 0.005)
LIP = (0.055, 0.007, 0.004)
TONGUE, TONGUE_LIGHT = (0.62, 0.055, 0.03), (0.95, 0.19, 0.10)

FACE = Vector((0.0, 0.0, 0.50))
EYE_WAY = Vector((0.132, -0.185, 0.046))  # from FACE, the left eye's (+X)
EYE_SIZE = (0.063, 0.080)
EYE_PROUD = 0.72
ARM = [(0.225, 0.0, 0.392), (0.318, -0.008, 0.470), (0.405, -0.014, 0.541), (0.468, -0.016, 0.534)]  # shoulder, elbow, wrist, tip (+X)
LEG = [(0.155, 0.0, 0.18), (0.168, -0.005, 0.115), (0.180, 0.0, 0.05), (0.184, -0.110, 0.02)]  # hip, knee, ankle, toe
CELL = 0.0088  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 20300


# ---- 1. the shape, as fields -----------------------------------------------------------------
# The egg: its half width at each height (squared below, which keeps both its ends round).
PROFILE = [(0.055, 0.0), (0.075, 0.160), (0.11, 0.245), (0.165, 0.298), (0.23, 0.316), (0.31, 0.310), (0.40, 0.291), (0.49, 0.278),
           (0.57, 0.252), (0.64, 0.209), (0.69, 0.157), (0.722, 0.098), (0.738, 0.0)]
WIDTH2 = f.Curve([(z, r * r) for z, r in PROFILE])
DEEP = 0.90  # how deep the egg is from front to back, a share of its width
# Each arm's drips, the two sides unlike each other: where along the arm (x) and from front to back (y), how low its bead hangs (z), its
# neck's and its bead's radius.
DRIPS = {1: [(0.374, -0.034, 0.300, 0.0170, 0.0235), (0.418, 0.030, 0.365, 0.0180, 0.0215), (0.456, -0.026, 0.192, 0.0195, 0.0345), (0.507, 0.008, 0.400, 0.0140, 0.0180)],
         -1: [(0.372, 0.026, 0.345, 0.0175, 0.0220), (0.410, -0.036, 0.218, 0.0190, 0.0340), (0.464, 0.020, 0.318, 0.0155, 0.0225), (0.500, -0.030, 0.405, 0.0140, 0.0175)]}
DRIP_Y = -0.010
MOUTH_TOP, MOUTH_WIDE, MOUTH_TALL = 0.440, 0.076, 0.082


# The flows of darker lava round its foot: (how high at the front, how much higher at the sides, and at the back, how wavy its upper edge, a phase).
FLOWS = [(0.176, 0.150, 0.150, 1.25, 4.2), (0.092, 0.090, 0.095, 1.05, 0.7), (0.034, 0.050, 0.055, 0.7, 2.1)]
RAISED = 0.0085  # how far the middle flow stands out of the skin under it (m)
COAT = 0.0065  # and the coat of brighter lava that runs down its back from the crown


def flow_edge(theta: np.ndarray, flow: tuple) -> np.ndarray:
    """How high a flow's upper edge runs at an angle: it leaves the belly clear, licks up the sides and the back in long and short tongues."""
    front, side, back, size, phase = flow
    return (front + side * np.abs(np.sin(theta)) + back * 0.5 * (1 - np.cos(theta))
            + size * (0.024 * np.sin(5 * theta + phase) + 0.014 * np.sin(9 * theta + 2.3 * phase) + 0.006 * np.sin(14 * theta + 1.7 * phase)))


def coat_edge(theta: np.ndarray) -> np.ndarray:
    """How low the crown's coat runs at an angle: down the back in tongues, up and away from the face."""
    return 0.430 + 0.50 * (0.5 * (1 + np.cos(theta))) ** 1.3 + 0.046 * np.sin(7 * theta + 0.9) + 0.020 * np.sin(11 * theta + 0.4)


def egg(p: np.ndarray) -> np.ndarray:
    rho2 = p[:, 0] ** 2 + (p[:, 1] / DEEP) ** 2
    wide2, slope = WIDTH2.at(p[:, 2])
    return (rho2 - wide2) / np.sqrt(4 * rho2 + slope ** 2 + 1e-4)


def egg_at(theta: float, z: float) -> Vector:
    """The egg's skin at an angle (0 the front, + its own left) and a height."""
    wide2, _ = WIDTH2.at(np.array([z]))
    r = math.sqrt(max(float(wide2[0]), 1e-6) / (math.sin(theta) ** 2 + (math.cos(theta) / DEEP) ** 2))
    return Vector((math.sin(theta) * r, -math.cos(theta) * r, z))


def arm_line(x: float) -> float:
    """How high the middle of the arm runs at a distance from the body's middle."""
    xs, zs = [q[0] for q in ARM], [q[2] for q in ARM]
    return float(np.interp(x, xs, zs))


def drip_path(drip: tuple, s: int) -> list:
    x, y, low, _, _ = drip
    top = arm_line(x) - 0.02
    return [Vector((s * x, DRIP_Y + 0.8 * y, top)), Vector((s * (x + 0.003), DRIP_Y + y, top + 0.45 * (low - top))), Vector((s * (x + 0.004), DRIP_Y + y, low))]


def arm_field(p: np.ndarray, s: int) -> np.ndarray:
    """One arm and its drips: a rounded wing, lifted, whose under side hangs down and lets go in drips."""
    q = np.stack([p[:, 0] * s, p[:, 1], p[:, 2]], axis=1)
    flat = q * np.array([1.0, 1.04, 1.0])
    d = f.tube(flat, [(a[0], a[1] * 1.04, a[2]) for a in ARM], [0.098, 0.088, 0.083, 0.060]) / 1.02
    hung = np.full(len(p), 1.0)
    for drip in DRIPS[s]:
        path = np.array([tuple(c) for c in drip_path(drip, s)])
        near = ((p > path.min(axis=0) - 0.125) & (p < path.max(axis=0) + 0.125)).all(axis=1)
        _, _, _, neck, bead = drip
        rope = f.tube(p[near], path, [0.054, neck * 1.35, neck], steps=12)
        ball = np.linalg.norm((p[near] - path[-1]) * np.array([1.0, 1.0, 0.86]), axis=1) - bead
        hung[near] = f.melt(hung[near], f.melt(rope, ball, 0.022), 0.014 + 0.040 * np.clip((p[near, 2] - 0.32) / 0.12, 0.0, 1.0))  # one sheet at the arm, apart below
    return f.melt(d, hung, 0.046)


def feet_field(p: np.ndarray) -> np.ndarray:
    """Two short legs that run out of the egg's sides and spread into the feet, like lava running down."""
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)
    leg = f.tube(q, [(0.150, 0.0, 0.235), (0.168, -0.006, 0.150), (0.184, -0.020, 0.070)], [0.120, 0.112, 0.092], steps=10)
    toe = np.linalg.norm((q - np.array([0.190, -0.050, 0.050])) / np.array([0.106, 0.124, 0.062]), axis=1)
    return f.melt(leg, (toe - 1.0) * 0.078, 0.05)


def lip_line(x):
    """How high the mouth's upper edge is: lowest in the middle, turned up at its corners, as in a laugh."""
    return MOUTH_TOP + 0.018 * (np.abs(x) / MOUTH_WIDE) ** 2


def mouth_field(p: np.ndarray) -> np.ndarray:
    """What is carved out for the open mouth: round below, a gentle line above."""
    c = np.array([0.0, -0.235, MOUTH_TOP + 0.012])
    bowl = (np.linalg.norm((p - c) / np.array([MOUTH_WIDE, 0.085, MOUTH_TALL]), axis=1) - 1.0) * 0.075
    return np.maximum(bowl, p[:, 2] - lip_line(p[:, 0]))


def body_field(p: np.ndarray) -> np.ndarray:
    d = egg(p)
    for s in (1, -1):
        near = p[:, 0] * s > 0.10
        d[near] = f.melt(d[near], arm_field(p[near], s), 0.050 * np.exp(-((np.abs(p[near, 0]) - 0.25) / 0.09) ** 2) + 0.004)
    d = f.melt(d, feet_field(p), 0.060)
    over = p[:, 2] - flow_edge(np.arctan2(p[:, 0], -p[:, 1]), FLOWS[1])
    t = np.clip(0.5 - over / 0.030, 0.0, 1.0)
    d = d - RAISED * t * t * (3 - 2 * t) * np.clip(p[:, 2] / 0.05, 0.0, 1.0)  # the middle flow lies on it, a thick soft edge
    t = np.clip(0.5 + (p[:, 2] - coat_edge(np.arctan2(p[:, 0], -p[:, 1]))) / 0.026, 0.0, 1.0)
    d = d - COAT * t * t * (3 - 2 * t) * np.clip((0.735 - p[:, 2]) / 0.10, 0.0, 1.0) * np.clip((p[:, 1] - 0.01) / 0.19, 0.0, 1.0)
    near = (p[:, 1] < -0.10) & (np.abs(p[:, 0]) < 0.14) & (np.abs(p[:, 2] - 0.41) < 0.13)
    d[near] = -f.melt(-d[near], mouth_field(p[near]), 0.008)
    return -f.melt(-d, p[:, 2], 0.012)  # flat soles, their rim rounded


def body_blobs() -> list:
    """Rough blobs that say which part a point of the skin belongs to (the part map)."""
    blobs = k.labelled("Body", [((0, 0, 0.25), (0.29, 0.26, 0.21))])
    blobs += k.labelled("Head", [((0, 0, 0.55), (0.23, 0.21, 0.19))])
    for s in (1, -1):
        blobs += k.labelled(f"{k.side(s)} arm", k.chain(k.mirror(ARM[0], s), k.mirror(ARM[3], s), 0.07, 0.055, 4), "Arms")
        for drip in DRIPS[s]:
            path = drip_path(drip, s)
            blobs += k.labelled(f"{k.side(s)} drips", k.chain(path[1], path[2], drip[3], drip[4], 3), "Drips")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(k.mirror((0.190, -0.050, 0.050), s)), (0.106, 0.124, 0.062))], "Feet")
    return blobs


def build_body() -> bpy.types.Object:
    body = f.skin_of("Magmite", body_field, (-0.60, -0.36, -0.03), (0.60, 0.34, 0.80), CELL, settle=5)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 3)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    k.label_soft(body, body_blobs())
    return body


# ---- 2. paint --------------------------------------------------------------------------------
def one(field, co) -> float:
    return float(field(np.array([tuple(co)]))[0])


def on_arm(co) -> float:
    """1 on an arm and its drips, 0 on the egg and the feet."""
    if abs(co[0]) > 0.340:  # further out than the egg and the feet, however low a drip hangs
        return 1.0
    if abs(co[0]) < 0.20 or co[2] < 0.15:
        return 0.0
    return k.smoothstep(0.004, 0.030, one(egg, co)) * k.smoothstep(0.20, 0.25, abs(co[0])) * k.smoothstep(0.15, 0.195, co[2])


def base_colour(co: Vector, n: Vector) -> tuple:
    """Golden at its heart, where the lava is thickest, orange round that, red down at its foot and out at its back."""
    round_ = abs(math.atan2(co.x, -co.y)) / math.pi  # 0 at the front, 1 at the back
    c = RED.lerp(ORANGE, k.smoothstep(0.02, 0.50, co.z) * (1 - 0.60 * k.smoothstep(0.12, 0.50, round_) * k.smoothstep(0.66, 0.45, co.z)))
    heart = math.exp(-((co.x / 0.165) ** 2 + ((co.z - 0.355) / 0.165) ** 2)) * k.smoothstep(0.02, -0.18, co.y)
    crown = k.smoothstep(0.56, 0.74, co.z)
    c = c.lerp(GOLD, min(1.0, 1.15 * heart + 1.0 * crown))
    arm = on_arm(co)
    if arm:
        c = c.lerp(ORANGE.lerp(GOLD, 0.55 * k.smoothstep(-0.2, 0.9, n.z)), arm)
    return tuple(c)


def masks(co: Vector, n: Vector) -> tuple:
    """(an arm; how far down its drip a point is, 1 in the bead; the egg and the feet)."""
    down = 0.0
    if abs(co.x) > 0.27:
        s = 1 if co.x > 0 else -1
        for drip in DRIPS[s]:
            path = drip_path(drip, s)
            if abs(co.x * s - drip[0] - 0.004) < drip[4] * 1.4 and abs(co.y - path[2].y) < drip[4] * 1.5 and co.z < path[0].z - 0.03 and one(egg, co) > 0.012:
                down = max(down, k.smoothstep(path[1].z + 0.01, path[2].z, co.z))
    arm = on_arm(co)
    return (arm, down, 1.0 - arm)


# Golden bubbles hanging low in the skin: degrees round (from the front towards its own left), height, half width and height (m), turn.
BUBBLES = [(-60, 0.215, 0.0165, 0.024, 14), (-69, 0.268, 0.0085, 0.012, 14), (-47, 0.158, 0.0095, 0.013, 10), (52, 0.190, 0.0120, 0.019, -14), (63, 0.245, 0.0175, 0.026, -14),
           (72, 0.305, 0.0085, 0.012, -10), (-80, 0.36, 0.010, 0.014, 0), (118, 0.250, 0.019, 0.027, 12), (131, 0.315, 0.0095, 0.013, 12), (107, 0.185, 0.010, 0.014, 6),
           (-122, 0.225, 0.0175, 0.025, -12), (-134, 0.285, 0.010, 0.014, -10), (-110, 0.31, 0.0085, 0.012, -6), (172, 0.205, 0.014, 0.020, 0), (-168, 0.335, 0.012, 0.017, 6),
           (150, 0.40, 0.009, 0.012, 0), (-150, 0.44, 0.0125, 0.017, -8)]
# Gloss marks: (place, the way they face, half width and height, turn, bend).
MARKS = [((-0.112, -0.120, 0.655), (-0.62, -0.75, 0.85), (0.021, 0.050), -58, 0.30), ((-0.187, -0.105, 0.578), (-0.9, -0.8, 0.45), (0.0115, 0.0145), -30, 0.0),
         ((0.185, 0.115, 0.560), (0.85, 0.75, 0.5), (0.018, 0.046), -34, 0.30)]


def shade(sh: k.Shader) -> None:
    glow = hasattr(sh, "glow")  # only the third bake paints light of its own (k.bake_glow)
    arm, down, egg_ = sh.masks
    x, y, z = (sh.comp(i) for i in range(3))
    mul, add, sub = (lambda a, b: sh.math("MULTIPLY", a, b)), (lambda a, b: sh.math("ADD", a, b)), (lambda a, b: sh.math("SUBTRACT", a, b))
    theta = sh.math("ARCTAN2", x, mul(y, -1.0))

    def wave(freq: float, phase: float, size: float):
        return mul(sh.math("SINE", add(mul(theta, freq), phase)), size)

    if glow:  # its heart burns: the light comes through where the lava is thickest
        heart = sh.math("MULTIPLY", sh.oval((0.0, -0.26, 0.36), (0.0, -1.0, 0.0), (0.25, 0.27), soft=1.0), egg_)
        sh.add_glow(mul(add(egg_, mul(arm, 0.8)), sh.math("SUBTRACT", 1.0, sh.math("MULTIPLY", sh.ramp(z, 0.36, 0.14), 0.80))), (0.215, 0.040, 0.0))  # and all of it holds some light, for the night
        round_ = mul(sh.ramp(y, -0.15, 0.08), egg_)
        sh.glow = sh.mix(sh.glow, (0.185, 0.0175, 0.0), mul(round_, 0.75))  # deeper towards its sides and its back
        sh.add_glow(heart, (0.44, 0.125, 0.0))

    # Slow swirls in the melt.
    warp = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    warp.inputs["Detail"].default_value = 1.5
    sh.link(sh.scaled_pos((1 / 0.13, 1 / 0.13, 1 / 0.20)), warp.inputs["Vector"])
    swirl = warp.outputs["Fac"]
    sh.tint(mul(sh.ramp(swirl, 0.55, 0.66), egg_), tuple(GOLD), 0.18)
    sh.tint(mul(sh.ramp(swirl, 0.45, 0.35), egg_), tuple(RED), 0.34)

    # Two darker flows round its foot, each with a wavy upper edge that licks up at the sides and the back and leaves
    # the belly clear, and a hot seam along it.
    up = mul(sub(1.0, sh.math("COSINE", theta)), 0.5)  # 0 at the front, 1 at the back
    sideways = sh.math("ABSOLUTE", sh.math("SINE", theta))
    fine = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    sh.link(sh.scaled_pos(1 / 0.085), fine.inputs["Vector"])
    thick = sh.ramp(fine.outputs["Fac"], 0.36, 0.64, 0.22, 1.12)  # the hot lines swell and thin out, as a drip's edge does
    for (low, side, back, size, phase), colour, much, hot in zip(FLOWS, (tuple(RED * 0.92), (0.160, 0.0035, 0.010), CRIMSON), (0.88, 0.94, 0.95), (0.45, 0.62, 0.0)):
        edge = add(add(low, add(mul(sideways, side), mul(up, back))), mul(add(wave(5, phase, 0.024), add(wave(9, phase * 2.3, 0.014), wave(14, phase * 1.7, 0.006))), size))
        over = sub(z, edge)
        sh.tint(mul(mul(sh.ramp(over, 0.030, 0.0), sh.ramp(over, -0.001, 0.001)), egg_), colour, 0.35 if hot else 0.0)  # its soft shade on the skin above
        flow = mul(sh.ramp(over, 0.0025, -0.0025), egg_)
        sh.tint(flow, colour, much)
        inside = mul(over, -1.0)
        sh.tint(mul(mul(sh.ramp(inside, 0.085, 0.010), sh.ramp(inside, -0.001, 0.001)), egg_), tuple(ORANGE), 0.50 if hot else 0.0)  # still hot under its line
        seam = mul(mul(sh.ramp(sh.math("DIVIDE", inside, thick), 0.0, 0.003), sh.ramp(sh.math("DIVIDE", inside, thick), 0.0230, 0.012)), egg_)
        sh.tint(seam, SEAM, hot)
        if glow and hot:  # a flow is cooler than what it lies on, so the two stay apart at night
            sh.glow = sh.mix(sh.glow, (0.130, 0.0075, 0.0) if hot < 0.5 else (0.040, 0.0016, 0.001), mul(flow, 0.85))
        if glow:
            sh.add_glow(sh.math("MULTIPLY", seam, 1.0 if hot else 0.0), (0.66, 0.18, 0.004))
    sh.tint(mul(sh.ramp(z, 0.050, 0.008), egg_), MAROON, 0.80)
    front_ = sh.math("POWER", sub(1.0, up), 1.3)  # the crown's coat, bright, down its back (coat_edge)
    low = add(add(0.430, mul(front_, 0.50)), add(wave(7, 0.9, 0.046), wave(11, 0.4, 0.020)))
    over = sub(z, low)
    behind = mul(sh.ramp(y, 0.03, 0.17), egg_)
    sh.tint(mul(mul(sh.ramp(over, -0.030, -0.002), sh.ramp(over, 0.002, -0.002)), behind), tuple(RED * 0.8), 0.45)
    coat = mul(sh.ramp(over, -0.0025, 0.0025), behind)
    sh.tint(mul(sh.ramp(over, 0.0025, -0.0025), sh.math("MULTIPLY", behind, sh.ramp(z, 0.24, 0.30))), tuple(RED), 0.45)
    sh.tint(coat, tuple(GOLD), 0.85)
    if glow:
        sh.glow = sh.mix(sh.glow, (0.255, 0.050, 0.0), coat)
    rim = mul(mul(sh.ramp(sh.math("DIVIDE", over, thick), 0.0, 0.003), sh.ramp(sh.math("DIVIDE", over, thick), 0.0180, 0.008)), behind)
    sh.tint(rim, SEAM, 0.7)
    if glow:
        sh.add_glow(rim, (0.40, 0.11, 0.002))
    for s in (1, -1):  # the feet: heat coming up through the toes, and a wet mark on each
        sh.tint(sh.oval((0.192 * s, -0.150, 0.075), (0.15 * s, -0.8, 0.6), (0.078, 0.046), soft=0.9), tuple(ORANGE), 0.9)
        sh.tint(sh.oval((0.230 * s, -0.128, 0.094), (0.35 * s, -0.7, 0.7), (0.0185, 0.0075), turn=-24 * s, soft=0.45), GLOSS, 0.85)
        for at, half in (((0.292 * s, -0.070, 0.066), (0.013, 0.010)), ((0.290 * s, 0.004, 0.090), (0.0075, 0.006))):
            hot = sh.oval(at, (1.0 * s, -0.15, 0.25), half, soft=0.25)
            sh.tint(hot, BUBBLE, 0.95)
            if glow:
                sh.add_glow(hot, (0.45, 0.19, 0.008))

    # The arms: a bright coat runs over the top and ends in scallops; under it the lava is deep red, and it heats up again
    # towards the end of each drip.
    ax = sh.math("ABSOLUTE", x)
    hem_ = sh.math("ABSOLUTE", sh.math("SINE", add(mul(ax, 41.0), add(0.9, mul(y, 15.0)))))  # rounded tongues, no two as long
    line = sub(add(0.474, mul(sh.math("MAXIMUM", sub(ax, 0.28), 0.0), 0.30)), mul(hem_, add(0.030, mul(sh.math("SINE", add(mul(ax, 27.0), 1.2)), 0.016))))
    over = sub(z, line)
    sh.tint(mul(sh.ramp(over, 0.003, -0.003), arm), tuple(RED * 0.85), 0.86)
    sh.tint(mul(mul(sh.ramp(over, -0.028, -0.002), sh.ramp(over, 0.002, -0.002)), arm), CRIMSON, 0.45)  # the coat's own shade under its edge
    if glow:
        sh.glow = sh.mix(sh.glow, (0.115, 0.0070, 0.0), mul(sh.ramp(over, 0.003, -0.003), arm))
    hem = mul(mul(sh.ramp(sh.math("DIVIDE", over, thick), 0.0, 0.003), sh.ramp(sh.math("DIVIDE", over, thick), 0.0180, 0.008)), arm)
    sh.tint(hem, SEAM, 0.75)
    sh.tint(sh.ramp(down, 0.0, 1.0), tuple(ORANGE), 0.80)  # each drip heats up again on its way down
    sh.tint(sh.ramp(down, 0.75, 1.0), tuple(GOLD), 0.35)
    for s in (1, -1):
        for drip in DRIPS[s]:
            bead, r = drip_path(drip, s)[-1], drip[4]
            for way in ((-0.45, -1.0, 0.55), (0.45, 1.0, 0.55)):  # a wet mark on every bead, front and back
                sh.tint(sh.oval(bead + Vector(way).normalized() * r, way, (r * 0.26, r * 0.42), turn=-20, soft=0.4), GLOSS, 0.9)

    for deg, high, wide, tall, turn in BUBBLES:
        if abs(high - float(flow_edge(np.array([math.radians(deg)]), FLOWS[1])[0])) < tall + 0.024:
            continue  # none sits on the hot line
        at = egg_at(math.radians(deg), high)
        way = (at.x, at.y / DEEP ** 2, 0.0)
        rim = sh.oval(at, way, (wide * 1.28, tall * 1.22), turn=turn, soft=0.2)
        sh.tint(rim, tuple(RED * 0.8), 0.55)
        big = wide > 0.0115
        dot = sh.oval(at, way, (wide, tall), turn=turn, soft=0.25 if big else 0.7)
        sh.tint(dot, BUBBLE if big else SEAM, 0.95 if big else 0.75)
        if big:
            sh.tint(sh.oval(at + Vector((0, 0, tall * 0.35)), way, (wide * 0.45, tall * 0.35), turn=turn, soft=0.5), GLOSS, 0.8)
        if glow:
            sh.add_glow(dot, (0.45, 0.19, 0.008))

    for s in (1, -1):  # each eye sits in a soft shade
        way = k.mirror(EYE_WAY, s).normalized()
        sh.tint(sh.oval(FACE + way * 0.23, way, (EYE_SIZE[0] * 1.30, EYE_SIZE[1] * 1.26), soft=0.5), tuple(RED), 0.45)
        for at, half in (((0.392 * s, -0.052, 0.588), (0.036, 0.0095)), ((0.452 * s, -0.045, 0.566), (0.010, 0.0085))):  # gloss on the arm
            sh.tint(sh.oval(at, (0.1 * s, -0.75, 0.75), half, turn=-28 * s, soft=0.45), GLOSS, 0.85)

    # The mouth: dark all through, a dark line round it.
    front = sh.ramp(y, -0.10, -0.12)
    nx = sh.math("DIVIDE", x, MOUTH_WIDE)
    top = add(MOUTH_TOP, mul(mul(nx, nx), 0.018))
    for grow, colour in ((0.0085, LIP), (0.0, MOUTH)):
        nz = sh.math("DIVIDE", sub(z, MOUTH_TOP + 0.012), MOUTH_TALL + grow)
        nx2 = sh.math("DIVIDE", x, MOUTH_WIDE + grow)
        r = sh.math("SQRT", add(mul(nx2, nx2), mul(nz, nz)))
        hole = mul(mul(sh.ramp(r, 1.0, 0.965), sh.ramp(sub(z, top), grow + 0.0015, grow - 0.0015)), front)
        sh.tint(hole, colour, 1.0)
        if glow:
            sh.glow = sh.mix(sh.glow, (0.0, 0.0, 0.0), hole)

    for at, way, half, turn, bend in MARKS:
        mark = sh.oval(at, way, half, turn=turn, soft=0.38, bend=bend)
        sh.tint(mark, GLOSS, 0.92)
        if glow:
            sh.add_glow(mark, (0.22, 0.13, 0.04))
    if glow:
        sh.add_glow(sh.ramp(down, 0.2, 1.0), (0.30, 0.058, 0.0))


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_DARK, EYE_AMBER, EYE_LIGHT = (0.040, 0.005, 0.003), (0.46, 0.115, 0.002), (1.0, 0.60, 0.030)


def amber(eye, sx: float, sy: float) -> None:
    """Paints an eye as the card's: one deep pool of amber, near black under the lid, glowing yellow low down, no hard pupil in it."""
    paint, uv = eye.data.color_attributes[k.PART_PAINT], eye.data.uv_layers.active.data
    at = {}
    for loop in eye.data.loops:
        at[loop.vertex_index] = uv[loop.index].uv
    for v, (u, w) in at.items():
        a, b = (u - 0.5) / sx, (w - 0.5) / sy
        r = math.hypot(a, b)
        if r > 0.95:
            continue  # the line round it stays
        c = Vector(EYE_DARK).lerp(Vector(EYE_AMBER), k.smoothstep(0.62, 0.02, b)).lerp(Vector(EYE_LIGHT), k.smoothstep(0.05, -0.62, b) * (1 - 0.35 * k.smoothstep(0.55, 0.95, abs(a))))
        c = c.lerp(Vector(EYE_DARK), 0.88 * k.smoothstep(0.62, 0.34, math.hypot(a, b - 0.16)))  # the pupil, soft
        c = c.lerp(Vector(EYE_DARK), 0.55 * k.smoothstep(0.80, 0.95, r))
        for data in ([paint.data[v]] if paint.domain == "POINT" else [paint.data[i] for i, l in enumerate(eye.data.loops) if l.vertex_index == v]):
            data.color = (*c, 1.0)


def build_face(body, mats: dict) -> tuple:
    """(the parts that ride the skin, each eye's parts, where each eye's bone sits)."""
    bvh = k.body_bvh(body)
    parts, eyes, seats = [], {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, FACE, way, mats, s, size=EYE_SIZE, lid_width=0.0068)
        amber(eyes[side_][0], *EYE_SIZE)
        at, nrm = k.surface(bvh, FACE, way)
        seats[side_] = (at, nrm)
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        for ob in eyes[side_]:  # set into the head: half as proud of the skin as the kit lays it
            for v in ob.data.vertices:
                hit = bvh.ray_cast(v.co + nrm * 0.2, -nrm)[0]
                if hit is not None and (v.co - hit).dot(nrm) > 0:
                    v.co = hit + (v.co - hit) * EYE_PROUD
            f.light_flat(ob, nrm)
        seats[side_] = (at - up * (EYE_SIZE[1] * 0.90), nrm)
        across = up.cross(nrm)
        line = []  # the cheek pushed up under the eye by the smile: a crease a little wider than the eye
        for i in range(17):
            t = -0.50 + 1.72 * i / 16  # along the eye's own edge, then out past its outer corner
            spot = at + across * (s * t * EYE_SIZE[0]) - up * (EYE_SIZE[1] * (1.01 - 0.36 * t * t))
            line.append(k.surface(bvh, FACE, spot - FACE)[0])
        radii = [0.0056 * max(0.10, 1 - (i / 8 - 1.0) ** 4) for i in range(17)]
        bm = k.tube(line, radii, 6)
        # one more line of the painted eye: laid out as the kit lays an eye's points, so it closes with the eye when that blinks
        uvs = {v: (0.5 + (v.co - at).dot(across) * s, 0.5 + (v.co - at).dot(up)) for v in bm.verts}
        eyes[side_].append(k.part(f"Crease{side_}", bm, eyes[side_][0].data.materials[0], smooth=True, label=f"{k.side(s)} eye", group="Eyes",
                                  colours={v: LIP for v in bm.verts}, uvs=uvs, facing=nrm))
        f.light_flat(eyes[side_][-1], nrm)
    bm = k.ellipsoid(Vector((0.0, -0.222, 0.380)), Vector((0.047, 0.034, 0.026)), (22, 12))
    colours = {v: tuple(Vector(TONGUE).lerp(Vector(TONGUE_LIGHT), k.smoothstep(0.374, 0.404, v.co.z) * k.smoothstep(0.050, 0.018, abs(v.co.x)))) for v in bm.verts}
    parts.append(k.part("Tongue", bm, mats["M_Tongue"], smooth=True, label="Mouth", colours=colours))
    return parts, eyes, seats


def loose() -> list:
    """(the middle, the radius, the side) of the bead each loose drop of lava rests in: the two longest drips of each arm."""
    out = []
    for s in (1, -1):
        for drip in sorted(DRIPS[s], key=lambda d: d[2])[:2]:
            out.append((drip_path(drip, s)[-1], drip[4], s))
    return out


def build_drops(mats: dict) -> list:
    drops = []
    look = next(n for n in mats["M_Lava"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    look.inputs["Emission Color"].default_value = (0.36, 0.062, 0.0, 1.0)  # as the drips they fall from
    look.inputs["Emission Strength"].default_value = 1.6
    for i, (at, r, _) in enumerate(loose()):
        bm = k.ellipsoid(at, Vector((1, 1, 1)) * (r - 0.003), (12, 8))
        colours = {v: tuple(ORANGE.lerp(GOLD, k.smoothstep(-0.6, 0.6, (v.co.z - at.z) / r)).lerp(Vector(GLOSS), 0.7 * k.smoothstep(0.55, 0.95, (v.co.z - at.z) / r))) for v in bm.verts}
        drops.append(k.part(f"Drop{i}", bm, mats["M_Lava"], colours=colours, smooth=True, label="Lava drops"))
    return drops


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0, 0.13), (0, 0, 0.21), (0, 0, 0.33), (0, 0, 0.45), (0, 0, 0.53), (0, 0, 0.72)]
GROUND = 0.05
FLOOR = 0.02


MOUTH_AT = Vector((0.0, -0.230, MOUTH_TOP - 0.028))


def bones(seats: dict) -> tuple:
    extra = []
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra.append((f"eye.{side_}", tuple(at), tuple(at + up * 0.03), "crown"))
    extra.append(("mouth", tuple(MOUTH_AT), tuple(MOUTH_AT + Vector((0, 0, 0.03))), "chest"))
    for s, side_ in ((1, "L"), (-1, "R")):
        at = MOUTH_AT + Vector((s * MOUTH_WIDE, 0, 0.02))
        extra.append((f"lip.{side_}", tuple(at), tuple(at + Vector((0, 0, 0.03))), "mouth"))
    for s, side_ in ((1, "L"), (-1, "R")):  # each arm's drips hang from it on two bones
        extra += [(f"drips.{side_}", (s * 0.345, DRIP_Y, 0.455), (s * 0.345, DRIP_Y, 0.30), f"forearm.{side_}"),
                  (f"tips.{side_}", (s * 0.445, DRIP_Y, 0.470), (s * 0.445, DRIP_Y, 0.28), f"hand.{side_}")]
    extra += [(f"drop.{i}", tuple(at), tuple(at + Vector((0, 0, 0.03))), "root") for i, (at, _, _) in enumerate(loose())]
    specs, legs = k.biped_bones(SPINE, ARM, LEG, extra=extra)
    # It is all head: when a fight turns its neck and head bones (TitanGaze), everything above its feet has to come along, face,
    # arms and drips. So those two stand low in it with the rest on them, and what the kit calls the head is its crown.
    under = {"spine": "jelly", "upperarm.L": "head", "upperarm.R": "head", "crown": "chest"}  # the arms: see free_arms
    named = {"head": "crown"}
    specs = [(named.get(n, n), a, b, under.get(named.get(n, n), p)) for n, a, b, p in specs if n != "neck"]
    at = next(i for i, spec in enumerate(specs) if spec[0] == "spine")
    foot, top = (0, 0, 0.055), (0, 0, 0.155)  # the whole blob squashes on three bones that do the same (SQUASH); the feet do not
    specs[at:at] = [("base", foot, top, "hips"), ("neck", (0, 0, 0.22), (0, 0, 0.38), "hips"), ("mid", foot, top, "neck"),
                    ("head", (0, 0, 0.38), (0, 0, 0.60), "neck"), ("jelly", foot, top, "head")]
    return specs, legs


def arm_weights(co) -> dict:
    """A point of an arm: along the arm it goes from bone to bone, and down a drip to the bones the drips swing on."""
    x, side_ = abs(co[0]), "L" if co[0] > 0 else "R"
    a, b, c = k.smoothstep(0.215, 0.285, x), k.smoothstep(0.295, 0.355, x), k.smoothstep(0.375, 0.435, x)
    arm = {f"upperarm.{side_}": a * (1 - b), f"forearm.{side_}": a * b * (1 - c), f"hand.{side_}": a * b * c}
    hang = k.smoothstep(0.045, 0.150, arm_line(x) - co[2]) * k.smoothstep(0.24, 0.30, x)
    out = {name: w * (1 - hang) for name, w in arm.items()}
    s = 1 if co[0] > 0 else -1  # each drip swings as one piece, so its bead stays round: near it, it alone counts
    pull = [(math.exp(-(((x - d[0] - 0.004) / 0.016) ** 2 + ((co[1] - DRIP_Y - d[1]) / 0.020) ** 2 + (max(0.0, d[2] - d[4] - co[2]) / 0.015) ** 2)) + 1e-9, k.smoothstep(0.370, 0.440, d[0])) for d in DRIPS[s]]
    t = sum(w * v for w, v in pull) / sum(w for w, _ in pull)
    out[f"drips.{side_}"], out[f"tips.{side_}"] = hang * (1 - t), hang * t
    for name, w in egg_weights(co).items():  # its root moves as the egg does there
        out[name] = (1 - a) * (1 - hang) * w
    return {name: w for name, w in out.items() if w > 0.01}


def leg_weights(co) -> dict:
    """A point of a foot: its sole and toes on the foot bone, up the short leg to the blob."""
    side_, z = "L" if co[0] > 0 else "R", co[2]
    a, b = k.smoothstep(0.045, 0.110, z), k.smoothstep(0.090, 0.170, z)
    return {f"foot.{side_}": 1 - a, f"shin.{side_}": a * (1 - b), f"thigh.{side_}": a * b}


def egg_weights(co) -> dict:
    """A point of the egg: up its middle from bone to bone, each a long soft blend, so it bends as one thick thing. The three
    squashing bones at its foot also share out the turn of the head: none at the feet, half, all of it.
    Two bones at a time: with the mouth's two that makes the four a point may have."""
    out, left = {}, 1.0
    for bone, low, high in (("base", 0.050, 0.215), ("mid", 0.215, 0.365), ("jelly", 0.365, 0.425), ("spine", 0.425, 0.480), ("chest", 0.480, 0.56)):
        t = k.smoothstep(low, high, co[2])
        out[bone], left = left * (1 - t), left * t
    out["crown"] = left
    return out


def set_weights(body) -> None:
    """Weights worked out from the shape itself, in place of the heat weights: those let legs and arms drag the round egg's
    skin about in patches, which tears a shiny skin open."""
    groups = body.vertex_groups
    p = np.array([tuple(v.co) for v in body.data.vertices])
    names = {g.name for g in groups}
    for v, d in zip(body.data.vertices, egg(p)):
        limb = k.smoothstep(0.001, 0.045 + 0.025 * k.smoothstep(0.38, 0.44, v.co.z), float(d) - RAISED * k.smoothstep(0.32, 0.24, v.co.z) - COAT * k.smoothstep(0.38, 0.42, v.co.z))
        limb = max(limb, k.smoothstep(0.333, 0.347, abs(v.co.x)) * k.smoothstep(0.40, 0.34, v.co.z))  # a drip hanging close by the egg is no part of it
        high = k.smoothstep(0.27, 0.33, v.co.z + 0.25 * k.smoothstep(0.300, 0.325, abs(v.co.x)))  # an arm's drips hang low, but further out than any foot
        new = {}
        for share, part in ((1 - limb, egg_weights), (limb * high, arm_weights), (limb * (1 - high), leg_weights)):
            if share > 0.002:
                for name, w in part(v.co).items():
                    new[name] = new.get(name, 0.0) + share * w
        wide = abs(v.co.x) / MOUTH_WIDE  # the mouth: all of it on its own bones, fading out in the cheeks and the chin
        lips = k.smoothstep(2.5, 1.2, wide) * k.smoothstep(0.125 if v.co.z > MOUTH_AT.z else 0.155, 0.056, abs(v.co.z - MOUTH_AT.z)) if v.co.y < -0.06 else 0.0
        if lips > 0.002:
            new = {name: w * (1 - lips) for name, w in new.items()}
            corner = min(1.0, wide * wide)  # its line bends like a bow, a laugh up, a cry down
            new["mouth"], new["lip.L" if v.co.x > 0 else "lip.R"] = lips * (1 - corner), lips * corner
        for old in [g.group for g in v.groups]:
            groups[old].remove([v.index])
        best = sorted(new.items(), key=lambda x: -x[1])[:4]
        total = sum(w for _, w in best)
        for name, w in best:
            if name not in names:
                groups.new(name=name)
                names.add(name)
            groups[name].add([v.index], w / total, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
def arms(lift: float = 0.0, front: float = 0.0, bend: float = 0.0, hang: float = 0.0, swing: float = 0.0) -> dict:
    """Both arms alike: lifted by `lift` degrees, swung `front` forward, the outer half bent up by `bend`; the drips
    swung sideways by `hang` and forward by `swing`."""
    out = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        out[f"upperarm.{side_}"] = (-front, -lift * s, 0)
        out[f"forearm.{side_}"] = (-0.3 * front, -0.6 * bend * s, 0)
        out[f"hand.{side_}"] = (-0.2 * front, -bend * s, 0)
        out[f"drips.{side_}"] = (swing, hang * s, 0)
        out[f"tips.{side_}"] = (1.3 * swing, 1.3 * hang * s, 0)
    return out


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Two slow breaths of a jelly, a lazy sway with a look to each side, then a happy wobble, arms flapping, that
    shakes two drops loose; the arms and the drips follow late."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    look = 1.0 * k.smoothstep(0.08, 0.20, t) * k.smoothstep(0.44, 0.32, t) - 0.85 * k.smoothstep(0.42, 0.54, t) * k.smoothstep(0.76, 0.64, t)
    u = min(1.0, max(0.0, (t - 0.76) / 0.24))
    joy = math.sin(6 * math.pi * u) * (1 - u) * min(1.0, 6 * u)
    late = math.sin(6 * math.pi * u - 1.1) * (1 - u) * min(1.0, 3 * u) if 0 < u < 1 else 0.0
    flap = 26 * math.sin(math.pi * u) * (0.45 + 0.55 * math.sin(6 * math.pi * u))
    rot = {
        "spine": (1.2 * math.sin(b + 0.5) - 1.5 * abs(look), 2.2 * math.sin(wv) + 2.5 * look, 9.0 * look),
        "chest": (-1.2 * math.sin(b + 1.0), -2.6 * math.sin(wv - 0.5) + 2.0 * look, 6.0 * look),
        "crown": (1.6 * math.sin(b - 0.8), 3.0 * math.sin(wv - 0.9), 0),
    }
    rot.update(arms(lift=3.5 * math.sin(b - 0.9) + flap, bend=5 * math.sin(b - 1.6) + 0.5 * flap,
                    hang=5 * math.sin(b - 2.3) - 0.7 * flap - 9 * late, swing=2.5 * math.sin(b - 2.0)))
    for side_ in "LR":
        x, y, z = rot[f"drips.{side_}"]
        rot[f"drips.{side_}"] = (x, y - 4.0 * math.sin(wv - 1.4), z)
        x, y, z = rot[f"tips.{side_}"]
        rot[f"tips.{side_}"] = (x, y - 5.5 * math.sin(wv - 1.7), z)
    return rot, {"hips": (0.006 * math.sin(wv), 0, -0.003 * (1 - math.cos(b)) / 2)}, {"jelly": 1.0 + 0.03 * math.cos(b) - 0.17 * joy}


ATTACK_FRAMES = 40
ATTACK_KEYS = [  # sink and spread; spring up and forward; the lava leaves; land in a squash; wobble home
    (0, {}, {}, {}),
    (8, {"neck": (-4, 0, 0), "head": (-4, 0, 0), "spine": (-4, 0, 0), "chest": (-3, 0, 0), **arms(lift=9, front=-34, bend=14, hang=-14, swing=-12)}, {"hips": (0, 0.012, -0.012)}, {"jelly": 0.76}),
    (12, {"spine": (5, 0, 0), "chest": (4, 0, 0), **arms(lift=12, front=32, bend=4, hang=10, swing=18)}, {"hips": (0, -0.004, -0.003)}, {"jelly": 1.17}),
    (16, {"neck": (7, 0, 0), "head": (5, 0, 0), "spine": (4, 0, 0), "chest": (3, 0, 0), **arms(lift=-4, front=74, bend=-4, hang=0, swing=22)}, {"hips": (0, -0.018, 0)}, {"jelly": 1.12}),
    (21, {"neck": (6, 0, 0), "head": (4, 0, 0), "spine": (3, 0, 0), "chest": (3, 0, 0), **arms(lift=-2, front=62, bend=-2, hang=0, swing=34)}, {"hips": (0, -0.016, 0)}, {"jelly": 1.05}),
    (24, {"spine": (3, 0, 0), "chest": (2, 0, 0), **arms(lift=8, front=12, bend=12, hang=-14, swing=12)}, {"hips": (0, -0.006, -0.012)}, {"jelly": 0.79}),
    (29, {"spine": (-3, 0, 0), "chest": (-2, 0, 0), **arms(lift=0, front=-6, bend=-3, hang=5, swing=-6)}, {"hips": (0, 0, 0.002)}, {"jelly": 1.05}),
    (34, {"spine": (1, 0, 0), **arms(lift=4, front=2, bend=3, hang=-4, swing=3)}, {"hips": (0, 0, -0.003)}, {"jelly": 0.96}),
    (40, {}, {}, {}),
]
HIT_FRAMES = 31
HIT_KEYS = [  # knocked back and flat, up in a stretch, two wobbles
    (0, {}, {}, {}),
    (5, {"spine": (-12, 0, 8), "chest": (-6, 0, 5), **arms(lift=14, front=22, bend=20, hang=-20, swing=-14)}, {"hips": (0, 0.014, -0.012)}, {"jelly": 0.76}),
    (11, {"spine": (-5, 0, -3), "chest": (-2, 0, -2), **arms(lift=8, front=6, bend=4, hang=12, swing=9)}, {"hips": (0, 0.012, 0.002)}, {"jelly": 1.08}),
    (16, {"spine": (5, 0, 2), "chest": (3, 0, 0), **arms(lift=-6, front=-4, bend=-5, hang=-8, swing=-5)}, {"hips": (0, 0.004, -0.006)}, {"jelly": 0.92}),
    (22, {"spine": (-2, 0, -1), **arms(lift=3, front=2, bend=2, hang=4, swing=2)}, {"hips": (0, 0.001, 0.001)}, {"jelly": 1.04}),
    (31, {}, {}, {}),
]
HOP = (11, 21, 0.12)  # the attack leaves the ground at a frame, is back on it at another, and is this high between (m)


def keyed_move(keys: list, frames: int, hop: tuple | None = None):
    """The key poses as a smooth move, sampled on every frame. A `hop` is thrown on top of them: a real arc, the feet tucked up in it."""
    def pose(t: float) -> tuple:
        rot, loc, scale = k.keyed(keys, t * frames)
        rot = k.follow(rot, keys, t * frames, "spine", {"crown": (2, 0.4, 0.6)})
        if hop:
            u = min(1.0, max(0.0, (t * frames - hop[0]) / (hop[1] - hop[0])))
            up = 4.0 * u * (1.0 - u)
            x, y, z = loc["hips"]
            loc["hips"] = (x, y, z + hop[2] * up)
            tuck = min(1.0, 3.0 * up)  # at once: a foot still near the ground counts as standing (k.plant_feet)
            for side_ in "LR":
                rot[f"thigh.{side_}"], rot[f"shin.{side_}"], rot[f"foot.{side_}"] = (-16 * tuck, 0, 0), (28 * tuck, 0, 0), (-20 * tuck, 0, 0)
        return rot, loc, scale
    return k.sampled(pose, frames)


WALK_FRAMES = 22


def walk_pose(t: float) -> tuple:
    """A bouncy waddle: short steps, the whole blob rolling over the standing foot and squashing as each foot lands,
    arms out for balance, the drips swinging after them. Its legs are stubs that melt into it, so the roll lifts a foot, not
    the knee: folded further, the foot goes up into the belly and cuts out through its skin (tests/titans/test_titan_whole.gd)."""
    rot, loc, scale = k.biped_walk(t, swing=18, fold=14, bob=0.024, sink=-0.022, arm_swing=0, sway=0.034)
    wv = 2 * math.pi * t
    rot["hips"] = (0, -8.5 * math.cos(wv), rot["hips"][2])  # over the standing foot: the other hip comes up with its foot
    rot["spine"] = (2, -2.0 * math.cos(wv - 0.2), rot["spine"][2])
    rot["chest"] = (rot["chest"][0], 3.0 * math.cos(wv - 0.4), rot["chest"][2])
    head = rot.pop("head")
    rot["crown"] = (head[0], 4.0 * math.cos(wv - 0.6), head[2])
    rot.update(arms(lift=9 + 5 * math.cos(2 * wv - 0.7), bend=6 * math.cos(2 * wv - 1.3), hang=-3 * math.cos(2 * wv - 1.7), swing=4 * math.sin(2 * wv)))
    for s, side_ in ((1, "L"), (-1, "R")):
        x, y, z = rot[f"tips.{side_}"]
        rot[f"tips.{side_}"] = (x, y + 3 * math.cos(wv - 1.0), z)
        x, y, z = rot[f"drips.{side_}"]  # on the side it rolls down to they swing out, so they stay off the body
        rot[f"drips.{side_}"] = (x, y + 5 * s * (1 + s * math.cos(wv - 2.2)), z)
    scale["jelly"] = 1.0 + 0.035 * math.cos(2 * wv + 0.2)
    return rot, loc, scale


FALL = -4.6  # m/s2: a little slower than real, to be seen
HIDDEN = 0.7  # a drop's size while it rests inside its bead
REFILL = 5  # the last frames of a throw: gone, back in its bead, growing
# Each clip's throws: (drop, the frame it leaves, its speed in m/s to its own left, back and up). Idle's come late: a move may start before.
THROWS = {
    "idle": [(0, 97, (0.05, 0.0, 0.0)), (2, 93, (-0.05, 0.0, 0.0))],
    "attack": [(0, 14, (-0.10, -2.8, 0.75)), (1, 15, (-0.06, -2.9, 0.60)), (2, 14, (0.10, -2.8, 0.75)), (3, 15, (0.06, -2.9, 0.60))],
    "hit": [(0, 4, (1.1, 0.5, 0.95)), (1, 5, (0.9, -0.5, 0.9)), (2, 4, (-1.1, 0.5, 0.95)), (3, 5, (-0.9, -0.5, 0.9))],
    "walk": [],
}


def fly_drops(rig) -> None:
    """Keys every drop on every frame. Resting, it sits inside its bead however the arm swings; let go, it flies a real arc,
    flattens where it lands and is gone, then fills up again inside its bead (build_driplet.py's, simpler)."""
    scene, bones_ = bpy.context.scene, rig.pose.bones
    beads = [(at, arm_weights(at)) for at, _, _ in loose()]
    thick = [r - 0.003 for _, r, _ in loose()]
    for clip, throws in THROWS.items():
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        home = []
        for fr in range(last + 1):
            scene.frame_set(fr)
            turned = {b: bones_[b].matrix @ rig.data.bones[b].matrix_local.inverted() for _, ride in beads for b in ride}
            home.append([sum(((turned[b] @ at) * x for b, x in ride.items()), Vector()) / sum(ride.values()) for at, ride in beads])
        for i in range(len(beads)):
            place, streak = [(home[fr][i], (HIDDEN,) * 3) for fr in range(last + 1)], {}
            for _, start, speed in (th for th in throws if th[0] == i):
                here, gone = home[start][i], None
                for fr in range(start, last + 1):
                    t = (fr - start) / 30.0
                    at = here + Vector(speed) * t + Vector((0, 0, FALL / 2 * t * t))
                    if gone is None and (at.z < 1.15 * thick[i] or fr >= last - 2 * REFILL):
                        gone, spot = fr, Vector((at.x, at.y, max(0.010, min(at.z, thick[i]))))
                    if gone is None:
                        size = min(1.0, HIDDEN + 0.15 * (fr - start))
                        place[fr] = (at, (size,) * 3)
                        streak[fr] = Vector(speed) + Vector((0, 0, FALL * t))
                    elif fr - gone < 4:
                        wide = (1.25, 1.45, 1.3, 0.5)[fr - gone]
                        flat = (0.38, 0.26, 0.16, 0.05)[fr - gone]
                        place[fr] = (Vector((spot.x, spot.y, thick[i] * flat + 0.001)), (wide, flat, wide))
                    else:
                        size = max(0.02, HIDDEN * k.smoothstep(gone + 4, gone + 4 + REFILL, fr))
                        place[fr] = (home[fr][i], (size,) * 3)
            pb = bones_[f"drop.{i}"]
            rest = pb.bone.matrix_local
            for fr, (at, size) in enumerate(place):
                pb.location = rest.to_quaternion().inverted() @ (at - rest.translation)
                fast = streak.get(fr, Vector((0, 0, 0)))
                long_ = 1.0 + 0.22 * min(3.2, fast.length)  # drawn out along its way (the bone's y), as thin as that takes
                pb.scale = (size[0] * long_ ** -0.5, size[1] * long_, size[2] * long_ ** -0.5)
                turn = Vector((0, 0, 1)).rotation_difference(fast) if fast.length > 0.05 else Quaternion()
                if fast.length > 0.05 and fast.z < 0:
                    turn = Vector((0, 0, -1)).rotation_difference(fast)
                pb.rotation_quaternion = rest.to_quaternion().inverted() @ turn @ rest.to_quaternion()
                for path in ("location", "rotation_quaternion", "scale"):
                    pb.keyframe_insert(path, frame=fr, group=pb.name)


SQUASH = ("base", "mid", "jelly")


def keep_volume(rig) -> None:
    """The jelly bone's one scale is how tall the blob stands: as it gets shorter it gets wider."""
    for clip in THROWS:
        rig.animation_data.action = bpy.data.actions[clip]
        for fr in range(int(rig.animation_data.action.frame_range[1]) + 1):
            bpy.context.scene.frame_set(fr)
            tall = rig.pose.bones["jelly"].scale.y
            for name in SQUASH:
                pb = rig.pose.bones[name]
                pb.scale = (tall ** -0.5, tall, tall ** -0.5)
                pb.keyframe_insert("scale", frame=fr, group=pb.name)


def free_arms(rig) -> None:
    """The arms hang from the head bone, not the chest, so the squash of the blob does not flatten them and their round beads;
    here they are put back on the chest: its place and its turn, without its squash."""
    chest, head = rig.pose.bones["chest"], rig.pose.bones["head"]
    for clip in THROWS:
        rig.animation_data.action = bpy.data.actions[clip]
        last = {}
        for fr in range(int(rig.animation_data.action.frame_range[1]) + 1):
            bpy.context.scene.frame_set(fr)
            moved = chest.matrix @ chest.bone.matrix_local.inverted()
            turn = chest.matrix.to_quaternion() @ chest.bone.matrix_local.to_quaternion().inverted()
            for side_ in "LR":
                pb = rig.pose.bones[f"upperarm.{side_}"]
                rest = pb.bone.matrix_local
                want = Matrix.Translation(moved @ rest.translation) @ (turn @ rest.to_quaternion() @ pb.rotation_quaternion).to_matrix().to_4x4()
                local = (head.matrix @ head.bone.matrix_local.inverted() @ rest).inverted() @ want
                q = local.to_quaternion()
                if side_ in last:
                    q.make_compatible(last[side_])
                last[side_] = q.copy()
                pb.location, pb.rotation_quaternion = local.translation, q
                for path in ("location", "rotation_quaternion"):
                    pb.keyframe_insert(path, frame=fr, group=pb.name)


# How tall its eyes are at frames of a move: narrowed as it gathers itself, wide as it springs, squeezed when it is hit.
EYES = {"attack": [(0, 1.0), (5, 0.74), (10, 0.70), (13, 1.06), (21, 1.06), (25, 0.72), (30, 1.0), (40, 1.0)],
        "hit": [(0, 1.0), (4, 0.10), (13, 0.10), (17, 0.75), (20, 1.0), (31, 1.0)], "idle": [(0, 1.0), (120, 1.0)], "walk": [(0, 1.0), (22, 1.0)]}


# And its mouth, (how wide, how tall, how far its corners drop, m): pressed small as it gathers itself, wide open as it flings, turned right down, a yelp, when it is hit.
LIPS = {"attack": [(0, 1.0, 1.0, 0.0), (4, 0.78, 0.45, 0.004), (9, 0.74, 0.42, 0.004), (13, 1.10, 1.22, 0.0), (20, 1.10, 1.20, 0.0), (25, 0.92, 0.70, 0.0), (31, 1.0, 1.0, 0.0), (40, 1.0, 1.0, 0.0)],
        "hit": [(0, 1.0, 1.0, 0.0), (3, 0.86, 0.80, 0.052), (13, 0.82, 0.72, 0.050), (18, 0.9, 0.8, 0.022), (23, 1.0, 1.0, 0.0), (31, 1.0, 1.0, 0.0)]}


def act_mouth(rig) -> None:
    pb = rig.pose.bones["mouth"]
    for clip in THROWS:
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        keys = LIPS.get(clip, [(0, 1.0, 1.0, 0.0), (last, 1.0, 1.0, 0.0)])
        for fr in range(last + 1):
            j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
            a, b = keys[j - 1], keys[j]
            t = k.smoothstep(a[0], b[0], fr)
            pb.scale = (a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, 1.0)
            pb.keyframe_insert("scale", frame=fr, group=pb.name)
            for side_ in "LR":
                lip = rig.pose.bones[f"lip.{side_}"]
                lip.location = (0.0, -(a[3] + (b[3] - a[3]) * t) / pb.scale.y, 0.0)
                lip.keyframe_insert("location", frame=fr, group=lip.name)


def act_eyes(rig) -> None:
    for clip, keys in EYES.items():
        rig.animation_data.action = bpy.data.actions[clip]
        for fr in range(int(rig.animation_data.action.frame_range[1]) + 1):
            j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
            (a, x), (b, y) = keys[j - 1], keys[j]
            tall = x + (y - x) * k.smoothstep(a, b, fr)
            for side_ in "LR":
                pb = rig.pose.bones[f"eye.{side_}"]
                pb.scale = (1.0 + 0.12 * (1.0 - tall), tall, 1.0)
                pb.keyframe_insert("scale", frame=fr, group=pb.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES, HOP), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    keep_volume(rig)
    free_arms(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], legs, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    fly_drops(rig)
    act_eyes(rig)
    act_mouth(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    for s in (1, -1):
        k.eye_rest(body, FACE, k.mirror(EYE_WAY, s), EYE_SIZE, amount=0.7)
    k.paint_fields(body, base_colour, masks)
    k.uv_unwrap = f.lay_net(lambda at: on_arm(at) > 0.5)  # the kit's bakes lay the net with this one
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.30, ao=0.42, top=0.08, keep_paint=True, rich=0.7)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=2.3)
    face, eyes, seats = build_face(body, mats)
    looks = face + eyes["L"] + eyes["R"]
    drops = build_drops(mats)
    print("triangles: skin", len(body.data.polygons), "face", sum(len(o.data.polygons) for o in looks), "drops", sum(len(o.data.polygons) for o in drops))
    specs, legs = bones(seats)
    rig = k.build_rig("Magmite", specs)
    k.skin_body(body, rig)
    k.merge_groups(body, {"hips": "base", **{f"drop.{i}": "chest" for i in range(len(drops))}, "eye.L": "crown", "eye.R": "crown"})
    set_weights(body)
    k.attach_parts(body, {"skin": face, "eye.L": eyes["L"], "eye.R": eyes["R"], **{f"drop.{i}": [ob] for i, ob in enumerate(drops)}})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, looks + drops)


main()
