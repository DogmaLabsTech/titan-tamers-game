"""Builds Grovecolossus (the walking forest, Thornbeast's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_grovecolossus.py -- \
      --out assets/titans/grovecolossus.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the nature parts in nature_kit.py; the recipe is docs/titan-bar.md.

From the card: a giant of living wood: a broad, hunched trunk of a body in brown bark with deep
grooves and patches of moss; a tall carved face of lighter wood: glowing green eyes in dark sockets
under a heavy brow, a long nose, a wooden smile and a beard of hanging roots with moss at the chin;
a canopy of leafy tree crowns over its shoulders and head, bumpy like clouds; long arms of braided
roots (three strands winding down each) to its knees, with big splayed wooden hands and a thumb;
little mushrooms (some glowing) on its
arms and legs; legs like trunks ending in spreading roots. About 2.8 m to the top of its canopy
(Thornbeast, its stage before, is 1.1 m); front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3.5 s: a slow sway
like a tree in the wind, the canopy swaying a beat late, the arms hanging and swinging),
`attack` (1.8 s: smash: both arms rise, then come down together in front, the body bowing after
them), `hit` (1 s: a slow, creaking stagger) and `walk` (1.4 s: a slow, ground-shaking stride).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import nature_kit as nk  # noqa: E402

TITAN_ID = "grovecolossus"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Eye": ((0.12, 0.85, 0.08), 0.4, 0.0, 1.0),  # glowing green
    "M_Dark": ((0.03, 0.012, 0.006), 0.7, 0.0, 0.0),
    "M_Leaf": ((0.03, 0.2, 0.015), 0.6, 0.0, 0.0),
    "M_LeafLight": ((0.08, 0.32, 0.02), 0.6, 0.0, 0.0),
    "M_Cap": ((0.55, 0.2, 0.05), 0.6, 0.0, 0.0),
    "M_GlowCap": ((0.3, 0.9, 0.35), 0.4, 0.0, 1.2),
    "M_Stalk": ((0.6, 0.5, 0.35), 0.7, 0.0, 0.0),
    "M_Root": ((0.045, 0.024, 0.012), 0.85, 0.0, 0.0),  # the hanging roots of the beard
}
BARK = Vector((0.06, 0.034, 0.02))  # warm brown bark, deeper than the card's
BARK_TOP = Vector((0.1, 0.055, 0.028))
BARK_DARK = (0.04, 0.016, 0.008)
FACE_WOOD = (0.13, 0.07, 0.035)
MOSS = (0.05, 0.22, 0.01)
MOSS_LIGHT = (0.15, 0.4, 0.02)
MOSS_DARK = (0.015, 0.06, 0.004)
CANOPY = (0.035, 0.2, 0.018)
CANOPY_LIGHT = (0.14, 0.45, 0.03)
CANOPY_DARK = (0.008, 0.06, 0.006)

HEAD = Vector((0.0, -0.4, 2.16))
ARM = [(0.66, 0.0, 1.82), (0.84, 0.02, 1.36), (0.9, -0.08, 0.88), (0.9, -0.14, 0.64)]  # shoulder, elbow, wrist, fingertips
LEG = [(0.32, 0.05, 1.0), (0.42, -0.06, 0.56), (0.4, 0.04, 0.13), (0.4, -0.3, 0.04)]  # hip, knee, ankle, toe
HAND = (0.9, -0.12, 0.8)
FOOT = (0.4, -0.08, 0.1)
CROWNS = [  # tree crowns of the canopy: (centre, radius) of each clump, +X side mirrored, the middle one once
    ((0.68, 0.1, 2.3), 0.34), ((0.36, 0.3, 2.5), 0.38), ((0.0, 0.42, 2.42), 0.3),
]
TRI_BUDGET_BODY = 9300
VOXEL = 0.011
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


def crowns() -> list:
    """Every crown clump's (centre, radius), both sides."""
    out = []
    for c, r in CROWNS:
        out.append((Vector(c), r))
        if abs(c[0]) > 1e-6:
            out.append((sx(c, -1), r))
    return out


# ---- 1. the soft body ------------------------------------------------------------------------
def crown_blobs(centre: Vector, r: float) -> list:
    """A tree crown that reads as leafy clumps, not a ball: a squashed core with a ring of smaller
    lumps round its edge and a few on top, so its outline is bumpy like a cloud."""
    blobs = [(tuple(centre), (r, r * 0.9, r * 0.72))]
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.3
        p = centre + Vector((math.cos(a) * r * 0.78, math.sin(a) * r * 0.7, -r * 0.12 + 0.05 * math.sin(3 * a) * r))
        blobs.append((tuple(p), (r * 0.5, r * 0.48, r * 0.44)))
    for i in range(3):
        a = 2 * math.pi * i / 3 + 1.0
        p = centre + Vector((math.cos(a) * r * 0.35, math.sin(a) * r * 0.3, r * 0.38))
        blobs.append((tuple(p), (r * 0.45, r * 0.42, r * 0.35)))
    return blobs


BRAID_STRANDS = 3
BRAID_TURNS = 1.5  # turns of each root strand from the shoulder to the wrist


def arm_axis(t: float, s: int) -> Vector:
    """The arm's middle line, t 0 at the shoulder, 0.5 at the elbow, 1 at the wrist."""
    return sx(ARM[0], s).lerp(sx(ARM[1], s), t * 2) if t < 0.5 else sx(ARM[1], s).lerp(sx(ARM[2], s), t * 2 - 1)


def braid(s: int) -> list:
    """The arm as braided roots: BRAID_STRANDS strands of lumps winding round its middle line, so its
    outline is twisted and knotted, not a smooth tube."""
    blobs = []
    for strand in range(BRAID_STRANDS):
        for i in range(25):
            t = i / 24
            a = 2 * math.pi * (strand / BRAID_STRANDS + BRAID_TURNS * t)
            r = 0.11 - 0.015 * t
            blobs.append((tuple(arm_axis(t, s) + Vector((s * math.cos(a) * r, math.sin(a) * r, 0.0))), (0.075,) * 3))  # mirrored
    return blobs


def body_blobs() -> list:
    blobs: list = k.labelled("Hips", [((0, 0.05, 1.05), (0.42, 0.3, 0.25))])
    blobs += k.labelled("Belly", [((0, 0.0, 1.35), (0.44, 0.33, 0.3))])
    blobs += k.labelled("Chest", [((0, -0.02, 1.7), (0.6, 0.38, 0.33))])
    blobs += k.labelled("Back", [((0, 0.15, 1.92), (0.5, 0.3, 0.26))])  # the hunch under the canopy
    blobs += k.labelled("Head", [(tuple(HEAD), (0.29, 0.24, 0.34))])
    blobs += k.labelled("Neck", k.chain((0, -0.1, 1.86), tuple(HEAD + Vector((0, 0.05, -0.12))), 0.22, 0.2, 2))
    for s in (1, -1):  # the heavy brow, a ridge over each eye
        blobs += k.labelled("Head", [(tuple(HEAD + Vector((0.12 * s, -0.2, 0.13))), (0.15, 0.1, 0.07))])
    blobs += k.labelled("Head", k.chain(tuple(HEAD + Vector((0, -0.25, 0.08))), tuple(HEAD + Vector((0, -0.31, -0.1))),
                                        0.05, 0.07, 3))  # the long nose, down from the brow
    blobs += k.labelled("Head", [(tuple(HEAD + Vector((0, -0.12, -0.18))), (0.23, 0.14, 0.13))])  # the long jaw
    for i, (c, r) in enumerate(crowns()):
        blobs += k.labelled("Canopy", crown_blobs(c, r))
    for s in (1, -1):  # the branches holding the crowns up, seen between them
        blobs += k.labelled("Branches", k.chain(sx((0.42, 0.08, 1.92), s), sx((0.64, 0.1, 2.2), s), 0.09, 0.06, 3), "Branches")
        blobs += k.labelled("Branches", k.chain(sx((0.2, 0.18, 1.98), s), sx((0.34, 0.3, 2.38), s), 0.09, 0.06, 3), "Branches")
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(f"{k.side(s)} shoulder", [(tuple(sx(ARM[0], s)), (0.24, 0.24, 0.22))], "Shoulders")
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.08, 0.07, 3), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.07, 0.07, 3), "Arms")
        blobs += k.labelled(arm, braid(s), "Arms")
        blobs += k.labelled(f"{k.side(s)} hand", [(tuple(sx(HAND, s)), (0.17, 0.15, 0.16))], "Hands")
        for j, (dx, dy) in enumerate(((-0.08, -0.08), (-0.01, -0.1), (0.06, -0.08), (0.11, 0.0))):  # long gnarled fingers
            tip = sx((0.9 + dx * 1.1, -0.12 + dy * 1.8, 0.52), s)
            blobs += k.labelled(f"{k.side(s)} hand", k.chain(sx((0.9 + dx * 0.4, -0.12 + dy * 0.6, 0.74), s), tip, 0.065, 0.045, 3), "Hands")
        blobs += k.labelled(f"{k.side(s)} hand", k.chain(sx((0.82, -0.2, 0.8), s), sx((0.74, -0.3, 0.66), s), 0.06, 0.045, 2), "Hands")  # thumb
        blobs += k.labelled(leg, [(tuple(sx(LEG[0], s)), (0.22, 0.22, 0.22))], "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.2, 0.17, 2), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.17, 0.16, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx(FOOT, s)), (0.2, 0.22, 0.1))], "Feet")
        for a in (-50, -15, 20, 120, 170):  # roots spreading from the foot
            d = Vector((math.sin(math.radians(a)) * s, -math.cos(math.radians(a)), 0))
            p0 = sx(FOOT, s) + d * 0.1 + Vector((0, 0, -0.01))
            blobs += k.labelled(f"{k.side(s)} foot", k.chain(p0, p0 + d * 0.2 + Vector((0, 0, -0.03)), 0.065, 0.035, 2), "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def canopy_share(co: Vector) -> float:
    best = 9.0
    for c, r in crowns():
        rel = co - c
        best = min(best, Vector((rel.x / (r * 1.4), rel.y / (r * 1.3), rel.z / (r * 0.95))).length)
    return k.smoothstep(1.05, 0.95, best) * k.smoothstep(1.97, 2.05, co.z)


def base_colour(co: Vector, n: Vector) -> tuple:
    wood = BARK.lerp(BARK_TOP, k.smoothstep(0.2, 0.9, n.z) * 0.6)
    leafy = Vector(CANOPY_DARK).lerp(Vector(CANOPY), k.smoothstep(-0.6, 0.1, n.z)).lerp(Vector(CANOPY_LIGHT), k.smoothstep(0.5, 1.0, n.z) * 0.5)
    return tuple(wood.lerp(leafy, canopy_share(co)))  # the crowns dark underneath, light on top


def masks(co: Vector, n: Vector) -> tuple:
    """R: the leafy canopy; G: moss on the bark (where it faces up, and on the shoulders, knees and
    the top of the head); B: the face (no moss)."""
    leafy = canopy_share(co)
    up = k.smoothstep(0.35, 0.75, n.z)
    p = Vector((abs(co.x), co.y, co.z))
    spots = max(k.smoothstep(0.24, 0.15, (p - Vector((0.62, -0.1, 1.9))).length),
                k.smoothstep(0.18, 0.1, (p - Vector((0.43, -0.2, 0.6))).length),
                k.smoothstep(0.16, 0.1, (p - Vector((0.92, -0.15, 1.1))).length))
    face = k.smoothstep(-0.42, -0.5, co.y) * k.smoothstep(1.9, 1.96, co.z) * k.smoothstep(0.3, 0.24, abs(co.x))
    chin = k.smoothstep(0.17, 0.1, (co - (HEAD + Vector((0.0, -0.17, -0.27)))).length)  # moss in the beard
    return (leafy, max(max(up * 0.8, spots) * (1.0 - face), chin) * (1.0 - leafy), face * (1.0 - chin))


def braid_grooves(sh: k.Shader, wood) -> None:
    """Dark, deep grooves between the arm's root strands, winding with them (braid()): the angle
    round the arm's middle line (arm_axis, followed by height) sets which strand a point is on; the
    -X arm is the mirror of the +X one (braid() mirrors its strands), so |x| serves both."""
    x, y, z = sh.math("ABSOLUTE", sh.comp(0)), sh.comp(1), sh.comp(2)

    def blend(lo, hi, f):  # lo where f is 0, hi where f is 1
        return sh.math("ADD", sh.math("MULTIPLY", hi, f), sh.math("MULTIPLY", lo, sh.math("SUBTRACT", 1.0, f)))

    def along(a: float, b: float, f):  # a + (b - a) * f
        return sh.math("ADD", a, sh.math("MULTIPLY", f, b - a))

    upper = sh.ramp(z, ARM[1][2] - 0.02, ARM[1][2] + 0.02)  # 1 above the elbow
    fu = sh.math("DIVIDE", sh.math("SUBTRACT", ARM[0][2], z), ARM[0][2] - ARM[1][2])  # 0..1 shoulder to elbow
    fl = sh.math("DIVIDE", sh.math("SUBTRACT", ARM[1][2], z), ARM[1][2] - ARM[2][2])  # 0..1 elbow to wrist
    t = blend(sh.math("ADD", 0.5, sh.math("MULTIPLY", fl, 0.5)), sh.math("MULTIPLY", fu, 0.5), upper)
    cx = blend(along(ARM[1][0], ARM[2][0], fl), along(ARM[0][0], ARM[1][0], fu), upper)
    cy = blend(along(ARM[1][1], ARM[2][1], fl), along(ARM[0][1], ARM[1][1], fu), upper)
    angle = sh.math("ARCTAN2", sh.math("SUBTRACT", y, cy), sh.math("SUBTRACT", x, cx))
    wave = sh.math("COSINE", sh.math("SUBTRACT", sh.math("MULTIPLY", angle, BRAID_STRANDS),
                                     sh.math("MULTIPLY", t, 2 * math.pi * BRAID_TURNS * BRAID_STRANDS)))
    on_arm = sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(x, 0.55, 0.62), sh.ramp(z, ARM[2][2] - 0.02, ARM[2][2] + 0.06)),
                     sh.ramp(z, ARM[0][2] + 0.05, ARM[0][2] - 0.1))
    between = sh.ramp(wave, -0.75, -0.25, 1.0, 0.0)  # wave is 1 on a strand's middle, -1 halfway to the next
    groove = sh.math("MULTIPLY", sh.math("MULTIPLY", between, on_arm), wood)  # where two strands meet
    sh.colour = sh.mix(sh.colour, BARK_DARK, sh.math("MULTIPLY", groove, 0.9))
    sh.add_height(groove, -0.02)


def shade(sh: k.Shader) -> None:
    wood = sh.math("SUBTRACT", 1.0, sh.edge(0, 0.1))
    face = sh.edge(2, 0.3)
    sh.colour = sh.mix(sh.colour, FACE_WOOD, face)  # the carved face: lighter, smoother wood, so brow and nose read
    nk.bark(sh, sh.math("MULTIPLY", wood, sh.math("SUBTRACT", 1.0, sh.math("MULTIPLY", face, 0.75))), size=0.09, dark=0.6,
            depth=0.012, stretch=4.0)
    braid_grooves(sh, wood)
    sh.noise(wood, size=0.3, amount=0.12)
    patches = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")  # ragged moss patches about 30 cm across
    sh.link(sh.scaled_pos(1.0 / 0.3), patches.inputs["Vector"])
    moss = sh.math("MULTIPLY", sh.edge(1, 0.3), sh.ramp(patches.outputs["Fac"], 0.45, 0.6))
    sh.colour = sh.mix(sh.colour, MOSS, moss)
    nk.moss(sh, moss, size=0.05, light=MOSS_LIGHT, dark=MOSS_DARK, depth=0.002)
    leafy = sh.edge(0, 0.1)
    nk.moss(sh, leafy, size=0.11, light=CANOPY_LIGHT, dark=CANOPY_DARK, depth=0.006)  # clumps of leaves
    sh.scales(leafy, size=0.035, dark=0.3, depth=0.002, jitter=0.25, groove=0.15, stretch=(1.0, 1.0, 1.6))  # the leaves in them


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):  # glowing eyes deep in dark sockets under the brow
        loc, nrm = k.surface(bvh, HEAD, Vector((0.45 * s, -1.0, 0.02)))
        rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
        parts.append(k.part(f"Socket{s}", k.ellipsoid(loc, Vector((0.12, 0.095, 0.03)), (14, 6), rot), mats["M_Dark"],
                            smooth=True, label=f"{k.side(s)} eye", group="Eyes"))
        parts.append(k.part(f"Eye{s}", k.ellipsoid(loc + nrm * 0.012, Vector((0.09, 0.065, 0.025)), (16, 8), rot), mats["M_Eye"],
                            smooth=True, label=f"{k.side(s)} eye", group="Eyes"))
    smile = [Vector((0.5 * t, -1.0, -0.55 + 0.14 * t * t)) for t in (-1 + 2 * i / 12 for i in range(13))]
    parts.append(k.part("Smile", k.tube(k.curve_on(bvh, HEAD, smile, lift=0.0), 0.014, 6), mats["M_Dark"], smooth=True, label="Mouth"))
    carved = []  # carved lines: the heavy brow over each eye, the two sides of the long nose
    for s in (1, -1):
        carved.append([Vector((s * (0.08 + 0.06 * i), -1.0, 0.3 + 0.05 * math.sin(math.pi * i / 6) - 0.015 * i)) for i in range(8)])
        carved.append([Vector((s * (0.06 + 0.012 * i), -1.0, 0.2 - 0.09 * i)) for i in range(7)])
    bm = None
    for line in carved:
        tube = k.tube(k.curve_on(bvh, HEAD, line, lift=0.0), 0.011, 5)
        if bm is None:
            bm = tube
        else:
            nk.merge(bm, tube)
    parts.append(k.part("Carving", bm, mats["M_Dark"], smooth=True, label="Carved face", group="Face"))
    return parts


BEARD = [(-0.13, 0.2), (-0.06, 0.28), (0.0, 0.32), (0.07, 0.26), (0.13, 0.19)]  # (x, length) of each hanging root


def build_beard(body, mats: dict) -> list:
    """A beard of roots hanging from the jaw under the mouth, curling a little at the ends."""
    bvh = k.body_bvh(body)
    parts = []
    for i, (x, length) in enumerate(BEARD):
        root, nrm = k.surface(bvh, HEAD + Vector((x, 0.0, -0.2)), Vector((x * 2, -1.0, -0.5)))
        root = root - nrm * 0.02
        curl = 0.03 if i % 2 else -0.03
        path = nk.smooth_path([root, root + Vector((x * 0.1, -0.05, -length * 0.4)), root + Vector((x * 0.2 + curl, -0.06, -length * 0.8)),
                               root + Vector((x * 0.2 + 2 * curl, -0.03, -length))], 3)
        parts.append(nk.stem(path, 0.03, 0.012, mats, "M_Root", f"Beard{i}", "Beard", "Beard"))
    return parts


def build_leaves(body, mats: dict) -> list:
    """Real leaves sticking out of the crowns' edges, so the canopy reads as leaves, not balls."""
    bvh = k.body_bvh(body)
    items, light = [], []
    for ci, (c, r) in enumerate(crowns()):
        for i in range(6):
            a = 2 * math.pi * (i + 0.5 * (ci % 2)) / 6 + 0.2 * ci
            out = Vector((math.cos(a), math.sin(a), -0.15 + 0.3 * ((i * 7 + ci) % 3) / 2)).normalized()
            p, nrm = k.surface(bvh, c, out)
            d = (nrm + Vector((0, 0, -0.35))).normalized()
            item = (p - nrm * 0.04, d, Vector((0, 0, 1)) - d * d.z, 0.24, 0.13, -0.2, 0.35)
            (light if (i + ci) % 3 == 0 else items).append(item)
    return [nk.leaves(items, mats, "M_Leaf", "CrownLeaves", "Canopy leaves", "Canopy leaves", thickness=0.008, steps=4),
            nk.leaves(light, mats, "M_LeafLight", "CrownLeavesLight", "Canopy leaves", "Canopy leaves", thickness=0.008, steps=4)]


MUSHROOMS = [  # (bone, a point inside, outward, height, glowing)
    ("forearm.R", (-0.87, -0.03, 1.12), (-1.0, -0.4, 0.3), 0.2, False),
    ("forearm.R", (-0.88, -0.05, 1.0), (-1.0, -0.2, 0.0), 0.15, False),
    ("forearm.L", (0.87, -0.05, 1.05), (0.5, -1.0, 0.3), 0.16, True),
    ("shin.L", (0.42, -0.05, 0.4), (0.3, -1.0, 0.2), 0.15, True),
    ("shin.R", (-0.41, -0.05, 0.3), (-0.6, -1.0, 0.0), 0.16, False),
]


def build_mushrooms(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    out: dict = {}
    for i, (bone, inside, d, h, glow) in enumerate(MUSHROOMS):
        p, nrm = k.surface(bvh, inside, d)
        up = (nrm + Vector((0, 0, 0.8))).normalized()
        out.setdefault(bone, []).extend(nk.mushroom(p - nrm * 0.01, up, h, mats, "M_GlowCap" if glow else "M_Cap", "M_Stalk",
                                                    f"Mushroom{i}", "Mushrooms", "Mushrooms"))
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.05, 1.0), (0, 0.02, 1.3), (0, 0.0, 1.62), (0, -0.14, 1.88), (0, -0.32, 2.0), (0, -0.4, 2.44)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG)
GROUND = 0.08
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 105


def idle_pose(t: float) -> tuple:
    """A slow sway like a tree in the wind, the canopy (on the chest) a beat late, the long arms
    hanging and swinging."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.0 * math.sin(w), 0),
        "spine": (1.0 * b, 1.2 * math.sin(w - 0.4), 0),
        "chest": (-1.2 * b, 1.8 * math.sin(w - 0.9), 1.0 * math.sin(w - 0.5)),
        "neck": (1.5 * math.sin(w + 0.7), 0, 2.0 * math.sin(w - 0.2)),
        "head": (-1.5 * math.sin(w + 1.1), 2.0 * math.sin(w + 0.2), 3.0 * math.sin(w - 0.8)),
        "upperarm.L": (4 * math.sin(w - 1.2), 0, 2 * math.sin(w - 1.0)), "upperarm.R": (-4 * math.sin(w - 1.3), 0, -2 * math.sin(w - 1.1)),
        "forearm.L": (-4 * math.sin(w - 1.8), 0, 0), "forearm.R": (4 * math.sin(w - 1.9), 0, 0),
    }
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"chest": 1.0 + 0.01 * b}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # both arms rise, then smash down together in front, the body bowing after them
    (0, {}, {}, {}),
    (16, {"hips": (-3, 0, 0), "spine": (-5, 0, 0), "chest": (-8, 0, 0), "neck": (5, 0, 0), "head": (6, 0, 0),
          "upperarm.L": (-120, 0, -15), "upperarm.R": (-120, 0, 15), "forearm.L": (-30, 0, 0), "forearm.R": (-30, 0, 0)},
     {"hips": (0, 0.03, -0.02)}, {}),
    (23, {"hips": (6, 0, 0), "spine": (8, 0, 0), "chest": (14, 0, 0), "neck": (-6, 0, 0), "head": (-8, 0, 0),
          "upperarm.L": (-45, 0, -12), "upperarm.R": (-45, 0, 12), "forearm.L": (-25, 0, 0), "forearm.R": (-25, 0, 0)},
     {"hips": (0, -0.04, -0.07)}, {}),
    (27, {"hips": (8, 0, 0), "spine": (10, 0, 0), "chest": (16, 0, 0), "neck": (-8, 0, 0), "head": (-5, 0, 0),
          "upperarm.L": (-38, 0, -10), "upperarm.R": (-38, 0, 10), "forearm.L": (-20, 0, 0), "forearm.R": (-20, 0, 0)},
     {"hips": (0, -0.045, -0.08)}, {"chest": 1.02}),
    (37, {"hips": (3, 0, 0), "spine": (4, 0, 0), "chest": (5, 0, 0), "upperarm.L": (-12, 0, -4), "upperarm.R": (-12, 0, 4)},
     {"hips": (0, -0.015, -0.03)}, {}),
    (46, {"chest": (-1.5, 0, 0), "head": (2, 0, 0), "upperarm.L": (3, 0, 0), "upperarm.R": (3, 0, 0)}, {"hips": (0, 0, 0.004)}, {}),
    (54, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 30
HIT_KEYS = [
    (0, {}, {}, {}),
    (5, {"hips": (-3, 0, 0), "spine": (-5, 0, 3), "chest": (-7, 0, 5), "neck": (-6, 0, 4), "head": (-8, 0, -6),
         "upperarm.L": (8, 0, 10), "upperarm.R": (8, 0, -10)},
     {"hips": (0, 0.035, -0.03)}, {}),
    (13, {"hips": (-2, 0, 0), "spine": (-3, 0, 1), "chest": (-3, 0, 2), "head": (-3, 0, -2)}, {"hips": (0, 0.025, -0.02)}, {}),
    (21, {"chest": (1.5, 0, 0), "head": (1.5, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (30, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 42


def walk_pose(t: float) -> tuple:
    """A slow, ground-shaking stride, the long arms swinging, the canopy rocking."""
    rot, loc, scale = k.biped_walk(t, swing=14, fold=30, bob=0.018, sink=0.035, arm_swing=14, sway=0.045)
    w = 2 * math.pi * t
    rot["spine"] = (rot["spine"][0] + 2, 3 * math.sin(w), rot["spine"][2])
    rot["neck"] = (2 * math.cos(2 * w - 1.0), 0, 0)
    rot["forearm.L"] = (-6 * math.sin(w - 0.6), 0, 0)
    rot["forearm.R"] = (6 * math.sin(w - 0.6), 0, 0)
    return rot, loc, scale


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Grovecolossus", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.85, ao=0.55, top=0.1)
    face = build_face(body, mats) + build_beard(body, mats)
    leaves = build_leaves(body, mats)
    shrooms = build_mushrooms(body, mats)
    rig = k.build_rig("Grovecolossus", SPECS)
    k.skin_body(body, rig)
    print("canopy vertices pinned to the chest:", nk.pin_region(body, canopy_share, "chest"))
    k.attach_parts(body, {"head": face, "chest": leaves, **shrooms})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + leaves + [p for ps in shrooms.values() for p in ps])


main()
