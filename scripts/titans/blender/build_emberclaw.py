"""Builds Emberclaw (the lava-rock golem, Blazehound's next and last stage) in headless Blender and
exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_emberclaw.py -- \
      --out assets/titans/emberclaw.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a hunched lava golem with a squared underbite, glowing slits under overhanging
brows and a furnace throat. Paired basalt slabs frame the gold fork down the chest. The shoulders
are stacked boulders, the gauntlets rise into points, and each hand has three blazing hooked claws
and a short opposed thumb. About 2.3 m tall, facing -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: slow, heavy
breathing, the arms hanging and swaying, the claws flexing), `attack` (1.8 s: it draws the right arm
back, swipes its claws across in a huge arc with the body twisting after it, and slowly recovers),
`hit` (0.9 s: a heavy stagger) and `walk` (1.2 s: a slow, ground-shaking stomp).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "emberclaw"
PALETTE = {  # linear colour, roughness, metallic, emission
    "M_Rock": ((1, 1, 1), 0.91, 0.0, 0.0),
    "M_Dark": ((0.005, 0.001, 0.004), 0.95, 0.0, 0.0),
    "M_Eye": ((0.52, 0.018, 0.001), 0.8, 0.0, 0.19),
    "M_Gold": ((1.0, 0.36, 0.001), 0.87, 0.0, 0.34),
    "M_Mouth": ((0.82, 0.171, 0.001), 0.9, 0.0, 0.15),
    "M_Claw": ((0.86, 0.52, 0.001), 0.88, 0.0, 0.36),
}
INK = (0.013, 0.002, 0.009)
ROCK = Vector((0.026, 0.009, 0.013))
ROCK_TOP = Vector((0.073, 0.034, 0.031))
RED = (0.285, 0.001, 0.0002)
ORANGE = (0.62, 0.021, 0.0002)
GOLD = (0.93, 0.174, 0.0004)

ARM = [(0.68, 0.06, 1.7), (0.86, 0.08, 1.26), (0.9, -0.06, 0.78), (0.9, -0.16, 0.56)]  # shoulder, elbow, wrist, knuckles
LEG = [(0.3, 0.1, 0.76), (0.4, -0.04, 0.44), (0.37, 0.06, 0.12), (0.37, -0.24, 0.04)]  # hip, knee, ankle, toe
HAND = (0.945, -0.165, 0.715)
FOOT = (0.41, -0.068, 0.095)
TRI_BUDGET_BODY = 10200
VOXEL = 0.011
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs = k.labelled("Hips", [((0, 0.08, 0.86), (0.39, 0.29, 0.225))])
    blobs += k.labelled("Belly", [((0, -0.02, 1.15), (0.445, 0.36, 0.31))])
    blobs += k.labelled("Chest", [((0, -0.075, 1.52), (0.625, 0.4, 0.353))])
    blobs += k.labelled("Back", [((0, 0.13, 1.805), (0.53, 0.39, 0.315))])
    blobs += k.labelled("Neck", k.chain((0, -0.22, 1.78), (0, -0.44, 1.965), 0.265, 0.209, 2))
    blobs += k.labelled("Head", [((0, -0.536, 1.984), (0.251, 0.218, 0.193)),
                                 ((0, -0.603, 1.891), (0.21, 0.173, 0.136))])
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(f"{k.side(s)} shoulder", [(tuple(sx(ARM[0], s)), (0.297, 0.30, 0.275))], "Shoulders")
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.201, 0.151, 3), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.168, 0.222, 3), "Arms")
        blobs += k.labelled(f"{k.side(s)} hand", [(tuple(sx(HAND, s)), (0.253, 0.201, 0.184))], "Hands")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx((0.457, -0.046, 0.465), s), 0.224, 0.181, 3), "Legs")
        blobs += k.labelled(leg, k.chain(sx((0.45, -0.04, 0.44), s), sx(LEG[2], s), 0.163, 0.146, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx(FOOT, s)), (0.236, 0.253, 0.112))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(ROCK.lerp(ROCK_TOP, k.smoothstep(-0.1, 0.95, n.z)))


def masks(co: Vector, n: Vector) -> tuple:
    """Leave the face cool. Lava wells up at the elbows and between the paired chest plates."""
    x, y, z = abs(co.x), co.y, co.z
    face = k.smoothstep(1.81, 1.98, z) * k.smoothstep(-0.28, -0.51, y)
    chest = k.smoothstep(-0.13, -0.35, y) * k.smoothstep(0.56, 0.32, x)
    chest *= k.smoothstep(0.74, 1.11, z) * k.smoothstep(1.96, 1.83, z)
    throat = k.smoothstep(0.29, 0.12, x) * k.smoothstep(1.5, 1.72, z)
    joint = k.smoothstep(0.55, 0.76, x) * k.smoothstep(0.29, 0.035, abs(z - 1.32))
    wrist = k.smoothstep(0.64, 0.81, x) * k.smoothstep(1.15, 0.79, z)
    return 1 - face, max(chest, joint, 0.77 * wrist), chest * max(throat, k.smoothstep(0.24, 0.015, x))


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.21, amount=0.36)
    sh.noise(1.0, size=0.046, amount=0.14, depth=0.0012)
    sh.cracks(sh.masks[0], size=0.30, width=0.07, colour=RED, glow=(0.71, 0.002, 0), depth=0.009, hot=ORANGE)
    sh.tint(sh.masks[1], RED)
    sh.tint(sh.masks[2], ORANGE)
    sh.cracks(sh.masks[1], size=0.30, width=0.074, colour=ORANGE, hot=GOLD, glow=(1, 0.15, 0))
    sh.add_glow(sh.masks[1], (0.73, 0.009, 0.0))
    sh.add_glow(sh.masks[2], (1, 0.064, 0.0))

    # The throat feeds a fork of gold along the collar and down between the ribs.
    x = sh.math("ABSOLUTE", sh.comp(0))
    z = sh.comp(2)
    collar = sh.math("SUBTRACT", z, sh.math("ADD", 1.546, sh.math("MULTIPLY", 0.44, x)))
    stem = sh.math("MAXIMUM", x, sh.math("SUBTRACT", z, 1.56))
    fork = sh.math("MINIMUM", stem, sh.math("ABSOLUTE", collar))
    for radius, colour in [(0.099, ORANGE), (0.043, GOLD)]:
        heat = sh.math("MULTIPLY", sh.ramp(fork, radius * 0.35, radius, 1, 0), sh.masks[1])
        sh.tint(heat, colour)
        sh.add_glow(heat, colour)
    # Narrow folds of hotter lava in the shadow below the jaw.
    for z0, slope, width in [(1.637, 0.45, 0.018), (1.71, 0.31, 0.012)]:
        fold = sh.math("SUBTRACT", z, sh.math("ADD", z0, sh.math("MULTIPLY", slope, x)))
        line = sh.ramp(sh.math("ABSOLUTE", fold), 0.002, width, 1, 0)
        line = sh.math("MULTIPLY", line, sh.masks[2])
        sh.tint(line, GOLD)
        sh.add_glow(line, (1, 0.48, 0.002))


# ---- 3. hard parts ---------------------------------------------------------------------------
def solid(label, mat, rows):
    """Join painted rings, sealing both ends. Each ring holds (position, linear colour) pairs."""
    bm = bmesh.new()
    colours = {}
    rings = []
    for row in rows:
        ring = []
        for co, colour in row:
            v = bm.verts.new(co)
            colours[v] = colour
            ring.append(v)
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            bm.faces.new((a[i - 1], a[i], b[i], b[i - 1]))
    for ring in (rings[0][::-1], rings[-1]):
        centre = bm.verts.new(sum((v.co for v in ring), Vector()) / len(ring))
        colours[centre] = sum((Vector(colours[v]) for v in ring), Vector()) / len(ring)
        for i in range(len(ring)):
            bm.faces.new((ring[i - 1], ring[i], centre))
    if mat.name == "M_Rock":
        # The vertex paint on the hard shell needs more light than the baked stone in the gaps.
        for v, colour in colours.items():
            colours[v] = (colour[0] * 3.6, colour[1] * 4.0, colour[2] * 4.6)
    return k.part(label, bm, mat, smooth=True, colours=colours, label=label)


# Broken corners, a dark lip and a narrow band of warm light caught along the upper bevel.
BLOCK = [(-1, -0.33), (-0.7, -0.9), (0.22, -1), (0.84, -0.65), (1, 0.26),
         (0.59, 0.88), (-0.18, 1), (-0.82, 0.71)]
POINT = [(-0.95, -0.21), (-0.63, -0.82), (0.15, -1), (0.84, -0.68), (1, 0.04),
         (0.69, 0.56), (0.3, 1.29), (0.17, 1.22), (-0.61, 0.41)]


def basalt(mats, label, centre, normal, size, s=1, tilt=0, outline=BLOCK, cast=None):
    """Bevel a slab in its own tangent plane. Cast the rib and belly slabs onto the torso."""
    w, h, depth = size
    frame = k.frame_to(Vector(normal), Vector(centre))
    a = math.radians(tilt)
    rows = []
    for r, d in [(0.81, -0.72), (1, 0.10), (0.925, 0.54), (0.76, 0.89), (0.42, 1.0)]:
        row = []
        for u, v in outline:
            x = r * (u * w * math.cos(a) - v * h * math.sin(a))
            z = r * (u * w * math.sin(a) + v * h * math.cos(a))
            p = frame @ Vector((x, z, 0))
            if cast:
                p, _ = k.surface(cast, p, normal)
            p += Vector(normal).normalized() * d * depth
            tone = ROCK.lerp(ROCK_TOP, k.smoothstep(-0.95, 0.92, z / h))
            if d < 0.2:
                tone = INK
            elif d < 0.6:
                # The undersides facing the hot joints catch a broken red reflection.
                tone *= 0.25
                if label in ("Knuckle", "Shoulder", "Gauntlet", "Breastplate", "Toe"):
                    light = k.smoothstep(0.18, -0.83, z / h)
                    tone = tone.lerp(Vector((0.19, 0.014, 0.002)), light * (0.67 + 0.31 * u))
            elif d < 0.95 and z > 0:
                tone = tone.lerp(Vector((0.185, 0.054, 0.018)), z / h * 0.68)
            row.append((sx(p, s), tone))
        rows.append(row)
    return solid(label, mats["M_Rock"], rows)


def build_face(mats):
    # A broad, almost square muzzle. Both jaws follow the same zigzag all round to the cheek.
    parts = []
    half = [(0, -0.932, 1.985), (0.095, -0.927, 1.966), (0.145, -0.904, 1.99),
            (0.18, -0.87, 1.962), (0.195, -0.828, 1.984), (0.211, -0.78, 1.951),
            (0.222, -0.73, 1.988), (0.235, -0.65, 2.004), (0.207, -0.54, 1.977), (0.126, -0.495, 1.95)]
    path = half + [(-x, y, z) for x, y, z in half[:0:-1]]
    for label, material, profile in [
        ("Jaw", "M_Rock", [(0.76, 1.794, INK), (1, 1.823, INK), (1.065, 1.855, ROCK),
                             (1.03, 1.912, ROCK_TOP), (1, -0.011, INK)]),
        ("Bite", "M_Mouth", [(0.91, -0.044, RED), (0.976, -0.012, GOLD),
                               (0.97, 0.012, (1, 1, 1)), (0.91, 0.042, RED)]),
        ("Muzzle", "M_Rock", [(1, 0.011, INK), (1.01, 0.031, ROCK), (0.962, 2.065, ROCK_TOP),
                               (0.812, 2.103, (0.094, 0.041, 0.026)), (0.57, 2.113, ROCK)])]:
        rows = [[((x * r, -0.68 + (y + 0.68) * r, z + level if level < 1 else level), colour)
                 for x, y, z in path] for r, level, colour in profile]
        parts.append(solid(label, mats[material], rows))
    for s in (1, -1):
        def oval(name, at, radii, material, angle=0, turn=0):
            frame = k.frame_to(Vector((math.sin(turn), -math.cos(turn), 0)), Vector())
            rot = frame.to_3x3()
            mesh = k.ellipsoid(Vector(at), Vector(radii), (16, 8), rot)
            for v in mesh.verts:
                v.co.z += (v.co.x - at[0]) * angle
                v.co.x *= s
            # Refresh the face directions after reflecting the oval, before
            # the kit decides which way the closed surface faces.
            mesh.normal_update()
            parts.append(k.part(name, mesh, mats[material], smooth=True, label=name))

        oval("Socket", (0.154, -0.741, 2.127), (0.117, 0.072, 0.067), "M_Dark", 0.31, 0.65)
        oval("Eye", (0.16, -0.77, 2.123), (0.079, 0.048, 0.058), "M_Eye", 0.34, 0.65)
        oval("Iris", (0.177, -0.811, 2.12), (0.033, 0.014, 0.036), "M_Gold", 0.29, 0.65)
        oval("Nostril", (0.069, -0.928, 2.045), (0.024, 0.019, 0.012), "M_Dark", -0.62)
        parts += [
            basalt(mats, "Brow", (0.149, -0.741, 2.189), (0.58, -1, 0.09), (0.147, 0.053, 0.08), s, 18),
            basalt(mats, "Temple", (0.191, -0.561, 2.101), (1, -0.28, 0.3), (0.147, 0.116, 0.078), s, 12),
            basalt(mats, "Crown", (0.092, -0.546, 2.185), (0.28, -0.45, 1), (0.108, 0.152, 0.061), s),
            basalt(mats, "Cheek", (0.216, -0.625, 1.913), (1, -0.26, -0.18), (0.127, 0.086, 0.061), s, -16),
            basalt(mats, "Tusk", (0.16, -0.896, 1.954), (0.56, -1, 0), (0.047, 0.093, 0.04), s, 5, POINT),
        ]
    # Set the full mask low under the nape, leaving the tip of the jaw clear of the throat.
    for ob in parts:
        for v in ob.data.vertices:
            v.co.z -= 0.047
            v.co.y += 0.024
    return parts


def talon(mats, s, origin, length, radius, bend, label):
    """A curved wedge, thick at the knuckle and swept to a hot edge at the tip."""
    base = Vector(origin)
    along = Vector(length)
    curve = Vector(bend)
    across = along.cross(curve).normalized()
    rows = []
    for t, width, green in [(0, 0.77, 0), (0.18, 1, 0.002), (0.34, 0.98, 0.04),
                            (0.53, 0.86, 0.32), (0.72, 0.65, 0.93), (0.89, 0.32, 1), (1, 0.038, 1)]:
        p = base + along * t - curve * (t * (1 - t))
        inward = across.cross(along + curve * (2 * t - 1)).normalized()
        row = []
        for i in range(14):
            a = i * math.pi / 7
            v = p + radius * width * (across * math.cos(a) * 0.87 + inward * math.sin(a))
            heat = 0.23 + 0.77 * abs(math.cos(a))
            heat += (1 - heat) * k.smoothstep(0.43, 0.91, t)
            # A slender reflection on the curved outer face, and gold along the cutting edge.
            gleam = 0.66 if i in (1, 8) and 0.34 <= t <= 0.53 else 0
            row.append((sx(v, s), (min(1, 0.085 + t * 1.46 + gleam) * heat, green * heat + gleam, t ** 3)))
        rows.append(row)
    return solid(label, mats["M_Claw"], rows)


def build_plates(body, mats):
    bvh = k.body_bvh(body)
    out = {"chest": [], "spine": [], "hips": []}
    out["chest"].append(basalt(mats, "Nape", (0, 0.024, 2.131), (0, 0.16, 1), (0.195, 0.203, 0.165)))
    for y, z, w in [(0.28, 2.017, 0.196), (0.448, 1.79, 0.215), (0.404, 1.553, 0.178)]:
        out["chest"].append(basalt(mats, "Back ridge", (0, y, z), (0, 1, 0.58), (w, 0.171, 0.13)))
    for s, side in ((1, "L"), (-1, "R")):
        def stone(label, centre, normal, size, tilt=0, outline=BLOCK):
            return basalt(mats, label, centre, normal, size, s, tilt, outline)

        for bone, x, z, w, h, tilt in [
            ("chest", 0.247, 1.52, 0.242, 0.116, 15), ("chest", 0.241, 1.335, 0.224, 0.096, 12),
            ("spine", 0.129, 1.159, 0.115, 0.093, -12), ("spine", 0.122, 0.983, 0.109, 0.086, -9),
            ("spine", 0.341, 1.157, 0.098, 0.134, -15), ("hips", 0.112, 0.813, 0.129, 0.081, 15)]:
            out[bone].append(basalt(mats, "Breastplate", (x, -0.052, z), (0, -1, 0),
                                    (w, h, 0.087), s, tilt, cast=bvh))
        out["chest"] += [
            stone("Collar", (0.409, -0.296, 1.771), (0.25, -1, 0.42), (0.129, 0.116, 0.089), 18),
            stone("Collar", (0.275, -0.332, 1.853), (0.42, -1, 0.38), (0.082, 0.13, 0.069), -17),
            stone("Mantle", (0.382, -0.092, 1.939), (0.32, -0.5, 1), (0.162, 0.186, 0.126), 8),
            stone("Shoulder blade", (0.339, 0.343, 1.746), (0.42, 1, 0.26), (0.205, 0.2, 0.109), 18)]
        out[f"upperarm.{side}"] = [
            stone("Shoulder", (0.68, 0.05, 1.958), (0.3, -0.12, 1), (0.225, 0.205, 0.121)),
            stone("Shoulder", (0.653, -0.198, 1.716), (0.11, -1, 0.19), (0.163, 0.164, 0.113), -18),
            stone("Shoulder", (0.837, -0.151, 1.827), (0.55, -1, 0.24), (0.119, 0.128, 0.108), 14),
            stone("Shoulder", (0.638, -0.149, 1.927), (0.03, -1, 0.51), (0.138, 0.087, 0.068), 12),
            stone("Shoulder", (0.924, 0, 1.72), (1, -0.31, 0.1), (0.213, 0.174, 0.122), 21),
            stone("Shoulder", (0.75, 0.296, 1.7), (0.33, 1, 0.15), (0.19, 0.164, 0.116), -15)]
        out[f"forearm.{side}"] = [
            stone("Gauntlet", (0.929, -0.224, 1.034), (0.14, -1, 0), (0.142, 0.21, 0.107), 12, POINT),
            stone("Gauntlet", (1.087, -0.081, 1.111), (1, -0.67, -0.26), (0.14, 0.303, 0.154), 5, POINT),
            stone("Gauntlet", (1.109, -0.164, 0.902), (0.63, -1, 0), (0.105, 0.138, 0.099), 22, POINT),
            stone("Gauntlet", (1.054, 0.115, 1.076), (1, 0.52, 0.2), (0.143, 0.213, 0.116), -18, POINT),
            stone("Gauntlet", (0.884, 0.192, 0.988), (0, 1, 0), (0.163, 0.216, 0.118), 21, POINT)]
        hand = out[f"hand.{side}"] = []
        for j in range(3):
            x = 0.831 + 0.168 * j
            y = -0.32 + 0.048 * j
            hand.append(stone("Knuckle", (x, y, 0.717), (0.34 * j, -1, -0.13),
                              (0.106, 0.141, 0.096), -8))
            hand.append(talon(mats, s, (x, y, 0.642), (-0.109, -0.173, -0.389 + j * 0.014),
                              0.102 - 0.006 * j, (-0.415, 0.185, 0), "Hand claw"))
        hand += [stone("Thumb", (0.752, -0.213, 0.769), (-1, -0.45, 0.14), (0.117, 0.145, 0.081)),
                 talon(mats, s, (0.729, -0.24, 0.746), (-0.068, -0.204, -0.275),
                       0.092, (0.245, 0.073, 0.0), "Thumb claw")]
        out[f"thigh.{side}"] = [
            stone("Thigh", (0.395, -0.224, 0.641), (0.3, -1, 0.27), (0.166, 0.158, 0.084), 22),
            stone("Thigh", (0.537, 0.036, 0.642), (1, 0.22, 0.14), (0.158, 0.164, 0.091), -17)]
        out[f"shin.{side}"] = [
            stone("Knee", (0.469, -0.207, 0.431), (0.32, -1, 0.08), (0.139, 0.115, 0.092), -10),
            stone("Greave", (0.532, 0.013, 0.281), (1, 0, 0), (0.148, 0.118, 0.084), 12)]
        toes = out[f"foot.{side}"] = []
        for j in (-1, 0, 1):
            x = 0.426 + 0.139 * j
            y = -0.223 + j * j * 0.044
            toes.append(stone("Toe", (x, y, 0.119), (0.26 * j, -1, 0.6), (0.099, 0.092, 0.077)))
            toes.append(talon(mats, s, (x, y, 0.106), (0.029 + 0.047 * j, -0.199, -0.076),
                               0.087, (0, 0, -0.117), "Toe claw"))
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.08, 0.82), (0, 0.0, 1.1), (0, -0.04, 1.5), (0, -0.22, 1.8), (0, -0.42, 1.95), (0, -0.78, 2.0)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG)
GROUND = 0.06
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Slow, heavy breathing (the chest swelling), the head swinging low, the arms hanging and swaying a
    beat after the body, the claws flexing."""
    w = 2 * math.pi * t
    b = math.sin(w)
    flex = math.sin(2 * w - 1.0)
    rot = {
        "hips": (0, 1.0 * math.sin(w + 0.5), 0),
        "spine": (1.2 * b, 0, 1.5 * math.sin(w - 0.3)),
        "chest": (-2.0 * b, 0, -1.5 * math.sin(w - 0.3)),
        "neck": (2.0 * math.sin(w + 0.7), 0, 4.0 * math.sin(w - 0.5)),
        "head": (-2.0 * math.sin(w + 1.2), 2.5 * math.sin(w + 0.3), 3.0 * math.sin(w - 0.9)),
        "upperarm.L": (3 * math.sin(w - 0.9), -2 * math.sin(w - 0.7), 0), "upperarm.R": (3 * math.sin(w - 1.1), 2 * math.sin(w - 0.9), 0),
        "forearm.L": (-4 * math.sin(w - 1.3), 0, 0), "forearm.R": (-4 * math.sin(w - 1.5), 0, 0),
        "hand.L": (8 * flex, 0, 0), "hand.R": (8 * math.sin(2 * w - 1.4), 0, 0),
    }
    loc = {"hips": (0, 0, -0.01 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # draw the right arm back, swipe across in a big arc, follow through, recover slowly
    (0, {}, {}, {}),
    (14, {"hips": (0, 0, -8), "spine": (-4, 0, -10), "chest": (-6, 0, -14), "neck": (4, 0, 10), "head": (2, 0, 8),
          "upperarm.R": (-20, 55, 25), "forearm.R": (0, 30, 0), "hand.R": (-20, 0, 0), "upperarm.L": (-15, -10, 0)},
     {"hips": (0, 0.03, -0.03)}, {}),
    (21, {"hips": (4, 0, 10), "spine": (6, 0, 14), "chest": (10, 0, 22), "neck": (-6, 0, -10), "head": (-4, 0, -10),
          "upperarm.R": (-70, 10, -50), "forearm.R": (-10, -20, 0), "hand.R": (10, 0, 0), "upperarm.L": (10, -6, 0)},
     {"hips": (0, -0.04, -0.06)}, {}),
    (26, {"hips": (5, 0, 14), "spine": (7, 0, 18), "chest": (11, 0, 26), "neck": (-6, 0, -12), "head": (-4, 0, -12),
          "upperarm.R": (-55, -10, -70), "forearm.R": (-8, -26, 0), "hand.R": (16, 0, 0), "upperarm.L": (12, -8, 0)},
     {"hips": (0, -0.045, -0.07)}, {}),
    (36, {"hips": (2, 0, 6), "spine": (3, 0, 8), "chest": (4, 0, 10), "neck": (-2, 0, -4), "head": (-2, 0, -5),
          "upperarm.R": (-20, -5, -25), "forearm.R": (-4, -10, 0), "hand.R": (6, 0, 0)},
     {"hips": (0, -0.02, -0.03)}, {}),
    (45, {"chest": (-1, 0, -1), "head": (1, 0, 1), "upperarm.R": (2, 0, 3)}, {"hips": (0, 0, 0.004)}, {}),
    (54, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 27
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-3, 0, 0), "spine": (-5, 0, 3), "chest": (-7, 0, 5), "neck": (-6, 0, 5), "head": (-8, 0, -6),
         "upperarm.L": (0, -10, 0), "upperarm.R": (0, 10, 0)},
     {"hips": (0, 0.04, -0.035)}, {}),
    (11, {"hips": (-2, 0, 0), "spine": (-3, 0, 2), "chest": (-4, 0, 3), "neck": (-3, 0, 2), "head": (-3, 0, -2)},
     {"hips": (0, 0.03, -0.025)}, {}),
    (18, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.005, 0)}, {}),
    (27, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """A slow, ground-shaking stomp: short strides, the body rolling over each planted foot, the
    arms swinging heavily and the head lagging."""
    rot, loc, scale = k.biped_walk(t, swing=0, fold=0, bob=0.022, sink=0.04, arm_swing=12, sway=0.05)
    w = 2 * math.pi * t
    rot["spine"] = (rot["spine"][0] + 3, 3 * math.sin(w), rot["spine"][2])
    rot["neck"] = (2.5 * math.cos(2 * w - 1.0), 0, -2 * math.sin(w))
    rot["forearm.L"] = (-6 * max(0.0, math.sin(w)), 0, 0)
    rot["forearm.R"] = (-6 * max(0.0, -math.sin(w)), 0, 0)
    # Point both knees forward before solving for the feet.
    rot["thigh.L"] = rot["thigh.R"] = (-18, 0, 0)
    return rot, loc, scale


def step_out(rig) -> None:
    """The shoulders and hips still follow the original walk. A planted foot travels straight back
    at constant speed, then lifts clear for the whole forward swing."""
    active = rig.animation_data.action
    rig.animation_data.action = bpy.data.actions["walk"]
    bones = rig.pose.bones
    for frame in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(frame)
        for upper, lower, name in LEGS:
            first = name == "foot.L"
            phase = (2 * frame / WALK_FRAMES + (0.5 if first else 1.5)) % 2
            swing = phase < 1
            forward = 2 * k.smoothstep(0, 1, phase) - 1 if swing else 3 - 2 * phase
            lift = 0.089 * math.sin(math.pi * phase) ** 2 if swing else 0.0
            foot = bones[name]
            target = foot.bone.head_local + Vector((0, -0.128 * forward, lift))
            miss = k._reach(bones[upper], bones[lower], foot, target, foot.bone.matrix_local.to_quaternion())
            if miss > k.REACH_TOLERANCE:
                raise RuntimeError(f"walk: {name} out of reach by {miss:.3f} m at frame {frame}")
        k.key_all(rig, frame)
    # The kit shades hard parts against the body in its starting pose.
    rig.animation_data.action = active
    bpy.context.scene.frame_set(0)


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    step_out(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Emberclaw", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.91, ao=0.48, top=0.08, rich=0.5, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=0.115)
    # Keep the glow red at the roots so that the yellow painted tips stand out.
    claw = next(n for n in mats["M_Claw"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    claw.inputs["Emission Color"].default_value = (0.98, 0.067, 0.0, 1.0)
    face = build_face(mats)
    plates = build_plates(body, mats)
    rig = k.build_rig("Emberclaw", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face, **plates})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + [p for ps in plates.values() for p in ps])


main()
