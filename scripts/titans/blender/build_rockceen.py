"""Builds Rock Ceen (the big three-headed stone golem overgrown with vines, from a drawing) in headless
Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_rockceen.py -- \
      --out assets/titans/rockceen.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts it shares with six others in titans6_kit.py; the recipe
is docs/titan-bar.md.

From a drawing and the card: a big grey stone golem, broad in the chest, with long heavy arms ending in
huge fists that hang by its feet, and short thick legs. No head of its own: three round stone heads
sit along its shoulders, each with moss on top. The middle one smiles with big black eyes and pink
cheeks; the one on its right (our left) has an "x" for one eye, a red cheek and a laughing open
mouth; the one on its left (our right) wears a brown cap with a blue gem over one eye and looks
worried. Green vines wind all over it with moss clumps along them; a red flower with a yellow heart
on the chest; three red slashes down the front of each thigh; three long red leaves hanging off each
upper arm; blue crystal shards sticking out of its shoulders, arms and hip. Its left fist is blue,
as in the drawing, for its "Diamond fist" (both are grey on the card).
About 2.0 m tall to the middle head's moss; front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: slow heavy
breathing, the three heads bobbing and looking about on their own beats, the fists swaying),
`attack` (1.7 s: Diamond fist: it heaves the blue fist up and back, then brings it round and down in a
smash in front of it, the body following through, and settles), `hit` (0.9 s: rocked back, the heads
jolting) and `walk` (1.1 s: heavy stomps, the long arms swinging, the fists clearing the ground).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import titans6_kit as t6  # noqa: E402

TITAN_ID = "rockceen"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_EyeBlack": ((0.006, 0.006, 0.008), 0.15, 0.0, 0.0),
    "M_Pupil": ((0.002, 0.002, 0.003), 0.15, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.01, 0.01, 0.012), 0.7, 0.0, 0.0),
    "M_Mouth": ((0.12, 0.015, 0.02), 0.8, 0.0, 0.0),
    "M_Tongue": ((0.85, 0.15, 0.15), 0.6, 0.0, 0.0),
    "M_Vine": ((0.012, 0.07, 0.005), 0.7, 0.0, 0.0),
    "M_Petal": ((0.42, 0.003, 0.005), 0.6, 0.0, 0.0),
    "M_FlowerHeart": ((1.0, 0.6, 0.02), 0.5, 0.0, 0.0),
    "M_RedLeaf": ((0.42, 0.008, 0.006), 0.6, 0.0, 0.0),
    "M_Shard": ((0.02, 0.2, 0.9), 0.3, 0.0, 0.05),
    "M_Cap": ((0.09, 0.025, 0.01), 0.7, 0.0, 0.0),
}
STONE = Vector((0.37, 0.38, 0.39))
STONE_LOW = Vector((0.26, 0.27, 0.28))
STONE_TOP = Vector((0.5, 0.51, 0.52))
MOSS = (0.06, 0.3, 0.01)
MOSS_LIGHT = (0.2, 0.6, 0.03)
MOSS_DARK = (0.012, 0.08, 0.004)
SLASH = (0.42, 0.008, 0.008)
CHEEK = (0.85, 0.2, 0.2)
BLUE_FIST = (0.02, 0.16, 0.6)
BLUE_FIST_LIGHT = (0.1, 0.4, 0.95)

# the three heads: (name, centre, radius, bone)
HEADS = [
    ("Middle head", Vector((0.0, -0.02, 1.74)), 0.21, "head"),
    ("Left head", Vector((0.36, -0.03, 1.66)), 0.17, "head.L"),  # the titan's left (+X): the worried one in the cap
    ("Right head", Vector((-0.38, -0.03, 1.62)), 0.17, "head.R"),  # its right: the laughing one with the "x" eye
]
ARM = [(0.47, 0.0, 1.38), (0.66, 0.03, 0.9), (0.79, 0.0, 0.48), (0.83, -0.06, 0.18)]  # shoulder, elbow, wrist, fist tip
LEG = [(0.22, 0.0, 0.64), (0.23, -0.04, 0.36), (0.23, 0.0, 0.1), (0.23, -0.2, 0.02)]  # hip, knee, ankle, toe
FIST = (0.82, -0.04, 0.27)
FIST_HALF = (0.2, 0.22, 0.19)
TRI_BUDGET_BODY = 8300
VOXEL = 0.012
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Chest", [((0, 0, 1.18), (0.34, 0.26, 0.32))])
    blobs += k.labelled("Chest", [((0, -0.02, 1.34), (0.4, 0.24, 0.16))])  # broad shoulders
    blobs += k.labelled("Belly", [((0, 0, 0.9), (0.29, 0.22, 0.24))])
    blobs += k.labelled("Hips", [((0, 0, 0.68), (0.33, 0.22, 0.15))])
    for s in (1, -1):
        for j, (x, z) in enumerate(((0.14, 1.24), (0.12, 1.04), (0.11, 0.9))):  # chunky pecs and stone blocks on the front
            blobs += k.labelled("Chest", [((x * s, -0.12, z), (0.15, 0.13, 0.12))])
    for name, c, r, _ in HEADS:
        blobs += k.labelled(name, [(tuple(c), (r, r * 0.95, r * 0.95))], "Heads")
        blobs += k.labelled(name, [(tuple(c.lerp(Vector((c.x * 0.8, 0, 1.4)), 0.6)), (r * 0.5, r * 0.5, r * 0.45))], "Heads")
        top = c + Vector((0, 0.01, r * 0.75))
        for i in range(6):  # the moss on top of each head
            a = 2 * math.pi * i / 6
            blobs += k.labelled(f"{name} moss", [(tuple(top + Vector((math.cos(a) * r * 0.5, math.sin(a) * r * 0.45, 0.0))),
                                                  (r * 0.32, r * 0.32, r * 0.25))], "Head moss")
        blobs += k.labelled(f"{name} moss", [(tuple(top + Vector((0, 0, r * 0.15))), (r * 0.45, r * 0.42, r * 0.3))], "Head moss")
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(arm, [(tuple(sx((0.47, 0.0, 1.36), s)), (0.16, 0.16, 0.15))], "Arms")  # the shoulder ball
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.12, 0.11, 4), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.115, 0.14, 4), "Arms")  # forearms swell to the fist
        blobs += k.labelled(f"{k.side(s)} fist", [(tuple(sx(FIST, s)), FIST_HALF)], "Fists")
        for f in range(4):  # four fat fingers rolled under, their knuckles standing out in front
            blobs += k.labelled(f"{k.side(s)} fist", [(tuple(sx((FIST[0] - 0.135 + 0.09 * f, FIST[1] - 0.16, FIST[2] - 0.02), s)),
                                                       (0.055, 0.075, 0.1))], "Fists")
        blobs += k.labelled(f"{k.side(s)} fist", [(tuple(sx((FIST[0] - 0.19, FIST[1] - 0.06, FIST[2] + 0.04), s)), (0.06, 0.08, 0.07))],
                            "Fists")  # the thumb, on the inner side
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.17, 0.16, 3), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.16, 0.15, 3), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.23, -0.05, 0.08), s)), (0.17, 0.21, 0.09))], "Feet")
    return blobs


# ---- 2. vines --------------------------------------------------------------------------------
def vine_paths() -> list:
    """Each vine as (axis start, axis end, turns, start angle, radius of the axis) round a limb or the
    torso: a helix projected onto the skin."""
    paths = [((0, 0, 0.62), (0, 0, 1.45), 0.9, 200, 0.4), ((0, 0, 0.62), (0, 0, 1.45), -0.8, -20, 0.4)]
    for s in (1, -1):
        paths.append((tuple(sx(ARM[0], s)), tuple(sx(ARM[2], s)), 1.2 * s, 90, 0.15))
        paths.append((tuple(sx(LEG[0], s)), tuple(sx((0.23, 0, 0.12), s)), -1.0 * s, 30, 0.17))
    return paths


def vine_points(bvh, path, n: int = 22) -> list:
    a, b, turns, start, _ = path
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    u = axis.cross(Vector((0, -1, 0)))
    if u.length < 0.1:
        u = Vector((1, 0, 0))
    u.normalize()
    v = axis.cross(u).normalized()
    pts = []
    for i in range(n):
        t = i / (n - 1)
        th = math.radians(start) + 2 * math.pi * turns * t
        centre = a.lerp(b, t)
        d = u * math.cos(th) + v * math.sin(th)
        pts.append((centre, d))
    return pts


VINES: list = []  # filled with the skin points of every vine once the body exists (paint reads them)


def vine_distance(co: Vector) -> float:
    best = 9.0
    for pts in VINES:
        for p in pts:
            best = min(best, (co - p).length)
    return best


# ---- 3. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    c = STONE.lerp(STONE_LOW, k.smoothstep(0.6, 0.1, co.z) * 0.6)
    return tuple(c.lerp(STONE_TOP, k.smoothstep(0.2, 0.9, n.z) * 0.5))


def _slash(co: Vector) -> float:
    """Three red slashes down the front of each thigh (slanting a little, as the card)."""
    if co.y > -0.05 or not (0.32 < co.z < 0.66):
        return 0.0
    x = abs(co.x) - 0.23 + (co.z - 0.5) * 0.12
    return max(k.smoothstep(0.02, 0.011, abs(x - off)) for off in (-0.055, 0.0, 0.055))


def masks(co: Vector, n: Vector) -> tuple:
    """R: red marks (thigh slashes, the laughing head's cheek, the middle head's pink cheeks);
    G: moss (along the vines, on the heads and shoulders); B: the blue diamond fist."""
    red = _slash(co)
    for name, c, r, _ in HEADS:
        rel = co - c
        if name == "Middle head":
            for s in (1, -1):
                red = max(red, k.smoothstep(0.045, 0.035, (rel - Vector((0.1 * s, -0.16, -0.06))).length) * 0.75)
        if name == "Right head":
            red = max(red, k.smoothstep(0.042, 0.032, (rel - Vector((-0.07, -0.12, 0.0))).length))
    moss = k.smoothstep(0.1, 0.06, vine_distance(co) + 0.03 * math.sin(co.x * 41 + co.z * 37) + 0.02 * math.sin(co.y * 53 - co.z * 29))
    for name, c, r, _ in HEADS:
        rel = co - c
        if rel.length < r * 1.5:
            moss = max(moss, k.smoothstep(r * 0.5, r * 0.62, rel.z + 0.02 * math.sin(math.atan2(rel.x, rel.y) * 6)))
    shoulder = k.smoothstep(1.38, 1.45, co.z + 0.03 * math.sin(co.y * 40 + co.x * 30)) * k.smoothstep(0.25, 0.32, abs(co.x)) * k.smoothstep(0.66, 0.6, abs(co.x))
    for name, c, r, _ in HEADS:  # a head's face stays stone (only its top is mossy)
        rel = co - c
        if rel.length < r * 1.25 and rel.z < r * 0.45:
            shoulder = 0.0
            moss *= 1.0 if rel.length > r * 1.1 else 0.0  # a hard edge: no moss on the face
    moss = max(moss, shoulder)
    fist = k.smoothstep(0.58, 0.62, co.x) * k.smoothstep(0.52, 0.47, co.z)
    return (red * (1.0 - fist), moss * (1.0 - fist) * (1.0 - red), fist)


def shade(sh: k.Shader) -> None:
    stone = sh.math("SUBTRACT", 1.0, sh.edge(1, 0.12))
    sh.scales(stone, size=0.11, dark=0.22, depth=0.003, jitter=0.08, groove=0.05)  # the card's stone blocks
    sh.noise(1.0, size=0.25, amount=0.1)
    sh.noise(1.0, size=0.05, amount=0.07, depth=0.0008)
    blue = sh.edge(2, 0.1)
    sh.colour = sh.mix(sh.colour, BLUE_FIST, blue)
    sh.spots(blue, size=0.09, radius=0.35, colour=BLUE_FIST_LIGHT, amount=0.6)
    sh.region(0, SLASH, width=0.15)
    t6.moss(sh, 1, MOSS, MOSS_LIGHT, MOSS_DARK, size=0.06, depth=0.006)


# ---- 4. hard parts ---------------------------------------------------------------------------


def build_vines(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    tubes = []
    VINES.clear()
    for path in vine_paths():
        pts = []
        for centre, d in vine_points(bvh, path):
            hit, nrm = k.surface(bvh, centre, d)
            pts.append(hit + nrm * 0.004)
        VINES.append(pts)
        tubes.append(k.tube(pts, 0.014, 7))
    return [k.part("Vines", t6.join_bms(tubes), mats["M_Vine"], smooth=True, label="Vines")]


def build_heads(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    out = {}
    for name, c, r, bone in HEADS:
        parts = []
        inside = c + Vector((0, 0.03, 0))
        tag = bone[-1]
        if name == "Middle head":
            for s in (1, -1):
                parts += t6.eye(bvh, inside, Vector((0.36 * s, -1.0, 0.1)), mats, s, size=(0.04, 0.052), iris="M_EyeBlack", sink=0.006,
                                sides=16, lid_line=False, tag=tag, label=f"{name} {k.side(s).lower()} eye", group="Head eyes")
            parts += t6.open_mouth(bvh, inside, Vector((0, -1.0, -0.3)), mats, width=0.05, height=0.035, label=f"{name} mouth", tag=tag,
                                   lip_width=0.004, segs=14, group="Head mouths")
        elif name == "Right head":  # laughing, one "x" eye
            parts += t6.eye(bvh, inside, Vector((-0.32, -1.0, 0.12)), mats, -1, size=(0.03, 0.038), iris="M_EyeBlack", sink=0.005,
                            sides=12, lid_line=False, tag=tag, label=f"{name} eye", group="Head eyes")
            parts += t6.cross_eye(bvh, inside, Vector((0.36, -1.0, 0.14)), mats["M_Dark"], 0.022, 0.0045, f"XEye{tag}", f"{name} x eye", "Head eyes")
            parts += t6.open_mouth(bvh, inside, Vector((0.05, -1.0, -0.3)), mats, width=0.045, height=0.035, label=f"{name} mouth",
                                   tag=tag, lip_width=0.0035, segs=12, group="Head mouths")
        else:  # the worried one in the cap, a blue gem over its right eye
            parts += t6.eye(bvh, inside, Vector((0.3, -1.0, 0.1)), mats, 1, size=(0.03, 0.038), iris="M_EyeBlack", sink=0.005,
                            sides=12, lid_line=False, tag=tag, label=f"{name} eye", group="Head eyes")
            loc, nrm = k.surface(bvh, inside, Vector((-0.34, -1.0, 0.16)))
            parts.append(k.part(f"Gem{tag}", k.ellipsoid(loc + nrm * 0.004, Vector((0.034, 0.03, 0.04)), (12, 6),
                                                         k.frame_to(nrm, Vector()).to_3x3()), mats["M_Shard"], smooth=True,
                                label=f"{name} gem", group="Shards"))
            w = [Vector((x, -1.0, -0.32 + 0.12 * (0.06 - abs(x)) / 0.06)) for x in (-0.06, -0.03, 0.0, 0.03, 0.06)]
            parts.append(t6.line_on(bvh, inside, w, 0.0045, mats["M_Dark"], f"Worry{tag}", f"{name} mouth", "Head mouths"))
            # a cap you can see from the front: a dome pulled down over its head, a brim sticking out over the gem
            tilt = k.frame_to(Vector((-0.4, -0.3, 1.0)), Vector()).to_3x3()
            top = c + Vector((-0.03, 0.0, r * 0.98))  # sits up on the moss
            cap = k.ellipsoid(top, Vector((r * 0.85, r * 0.8, r * 0.5)), (16, 8), tilt)
            brim = k.ellipsoid(top + tilt @ Vector((0.0, -r * 0.5, -r * 0.2)), Vector((r * 0.75, r * 0.6, r * 0.08)), (16, 6), tilt)
            parts.append(k.part(f"Cap{tag}", t6.join_bms([cap, brim]), mats["M_Cap"], smooth=True, label=f"{name} cap"))
        out[bone] = parts
    return out


def build_body_parts(body, mats: dict) -> dict:
    """The flower, the red leaves on the upper arms and the blue shards, by the bone they ride."""
    bvh = k.body_bvh(body)
    out: dict = {"chest": [], "upperarm.L": [], "upperarm.R": [], "forearm.L": [], "forearm.R": [], "hips": []}
    loc, nrm = k.surface(bvh, Vector((-0.02, 0, 1.12)), Vector((-0.1, -1.0, 0.05)))
    rot = k.frame_to(nrm, Vector()).to_3x3()
    petals = []
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        d = rot @ Vector((math.cos(a), math.sin(a), 0))
        cup = (nrm + d * 0.55).normalized()  # each petal tipped outward: a cupped flower, not a flat disc
        petals.append(k.ellipsoid(loc + nrm * (0.012 + 0.002 * i) + d * 0.1, Vector((0.068, 0.042, 0.016)), (10, 5),
                                  k.frame_to(cup, Vector(), d).to_3x3()))
    out["chest"].append(k.part("Flower", t6.join_bms(petals), mats["M_Petal"], smooth=True, label="Flower"))
    out["chest"].append(k.part("FlowerHeart", k.ellipsoid(loc + nrm * 0.02, Vector((0.045, 0.045, 0.03)), (10, 5), rot),
                               mats["M_FlowerHeart"], smooth=True, label="Flower"))
    for s in (1, -1):
        side_ = k.side(s)
        leaves = []
        for j in range(3):  # three long red leaves hanging off the upper arm, side by side
            t = 0.15 + 0.12 * j
            axis = sx(ARM[0], s).lerp(sx(ARM[1], s), t)
            hit, nrm = k.surface(bvh, axis, Vector((0.6 * s, -0.75 + 0.35 * j, 0.1)))
            down = (sx(ARM[1], s) - sx(ARM[0], s)).normalized()
            leaves.append(k.leaf(hit - nrm * 0.02, down + nrm * 0.3, nrm, 0.42 - 0.04 * j, 0.1, curl=0.12, fold=0.3, steps=5,
                                 thickness=0.012))
        out[f"upperarm.{'L' if s > 0 else 'R'}"].append(k.part(f"RedLeaves{s}", t6.join_bms(leaves), mats["M_RedLeaf"], smooth=True,
                                                               label=f"{side_} red leaves", group="Red leaves"))
        shards = [  # (bone, axis point, direction out of the skin, length)
            ("chest", sx((0.4, 0.0, 1.45), s), Vector((0.6 * s, -0.2, 0.7)), 0.26),
            (f"upperarm.{'L' if s > 0 else 'R'}", sx((0.56, 0.01, 1.15), s), Vector((s, -0.35, 0.15)), 0.22),
            (f"forearm.{'L' if s > 0 else 'R'}", sx((0.73, 0.01, 0.7), s), Vector((s, -0.5, 0.1)), 0.21),
        ]
        if s < 0:
            shards.append(("hips", sx((0.28, 0.0, 0.66), s), Vector((s * 0.7, -0.7, 0.0)), 0.18))
        for bone, axis, d, length in shards:
            hit, nrm = k.surface(bvh, Vector(axis), d)
            direction = (nrm + d.normalized()).normalized()
            bm = k.ellipsoid(hit + direction * (length * 0.4), Vector((length * 0.24, length * 0.16, length * 0.55)), (12, 6),
                             k.frame_to(direction, Vector()).to_3x3())
            out[bone].append(k.part(f"Shard{bone}{len(out[bone])}", bm, mats["M_Shard"], smooth=True,
                                    label=f"{side_} shards", group="Shards"))
    return out


# ---- 5. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0, 0.62), (0, 0, 0.86), (0, 0, 1.12), (0, 0, 1.46), (0, 0.0, 1.56), (0, 0.0, 1.96)]
HEAD_BONES = [("head.L", (0.32, -0.02, 1.46), (0.36, -0.03, 1.87), "chest"),
              ("head.R", (-0.35, -0.02, 1.43), (-0.38, -0.03, 1.83), "chest")]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG, None, HEAD_BONES)
GROUND = 0.05
FLOOR = 0.02  # the toe tip's height at rest: a higher floor bends the planted leg on frame 0


# ---- 6. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "spine": (1.0 * b, 0, 1.0 * math.sin(w + 0.5)),
        "chest": (-1.5 * b, 0, -1.5 * math.sin(w + 0.5)),
        "head": (3 * math.sin(2 * w + 0.4), 0, 6 * math.sin(w + 1.0)),
        "head.L": (4 * math.sin(2 * w + 1.8), 0, 9 * math.sin(w - 0.6)),
        "head.R": (4 * math.sin(2 * w + 2.9), 5 * math.sin(w + 1.4), -8 * math.sin(w + 2.2)),
        "upperarm.L": (2 * math.sin(w - 0.9), 0, 1.5 * math.sin(w)), "upperarm.R": (2 * math.sin(w - 1.1), 0, -1.5 * math.sin(w)),
        "forearm.L": (2 * math.sin(w - 1.4), 0, 0), "forearm.R": (2 * math.sin(w - 1.6), 0, 0),
    }
    loc = {"hips": (0.004 * math.sin(w + 0.5), 0, -0.006 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"chest": 1.0 + 0.01 * b}


ATTACK_FRAMES = 51
ATTACK_KEYS = [  # Diamond fist: heave the blue (left) fist up and back, round and down in a smash, follow through, settle
    (0, {}, {}, {}),
    (14, {"spine": (-6, 6, 8), "chest": (-6, 4, 10), "head": (-4, 0, 6), "head.L": (-10, 0, 10), "head.R": (-6, 0, 4),
          "upperarm.L": (-110, 0, 30), "forearm.L": (-40, 0, 0), "upperarm.R": (10, 0, -8)},
     {"hips": (0, 0.02, -0.02)}, {}),
    (22, {"spine": (12, -6, -10), "chest": (10, -4, -12), "head": (8, 0, -4), "head.L": (14, 0, -6), "head.R": (10, 0, -6),
          "upperarm.L": (-40, 0, 10), "forearm.L": (-30, 0, 0), "upperarm.R": (-24, 0, 12), "forearm.R": (-34, 0, 0), "hand.R": (-25, 0, 0)},
     {"hips": (0, -0.03, -0.03)}, {}),
    (26, {"spine": (13, -6, -12), "chest": (10, -4, -12), "head": (10, 0, -4), "head.L": (20, 0, -8), "head.R": (16, 0, -8),
          "upperarm.L": (-28, 0, 8), "forearm.L": (-34, 0, 0), "upperarm.R": (-26, 0, 12), "forearm.R": (-36, 0, 0), "hand.R": (-25, 0, 0)},
     {"hips": (0, -0.035, -0.036)}, {}),
    (34, {"spine": (4, -2, -3), "chest": (3, 0, -3), "head.L": (-8, 0, 3), "head.R": (-8, 0, 3), "upperarm.L": (-10, 0, 3),
          "upperarm.R": (-6, 0, 3), "forearm.R": (-8, 0, 0)},
     {"hips": (0, -0.01, -0.02)}, {}),
    (42, {"spine": (-1, 0, 0), "head.L": (3, 0, 0), "head.R": (3, 0, 0)}, {"hips": (0, 0, 0)}, {}),
    (51, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 27
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"spine": (-6, 0, 3), "chest": (-6, 0, 2), "head": (-12, 0, -6), "head.L": (-14, 0, 10), "head.R": (-14, 0, -10),
         "upperarm.L": (-12, 0, 8), "upperarm.R": (-12, 0, -8)},
     {"hips": (0, 0.03, -0.02)}, {}),
    (10, {"spine": (2, 0, -1), "head": (5, 0, 3), "head.L": (6, 0, -4), "head.R": (6, 0, 4)}, {"hips": (0, 0.01, -0.006)}, {}),
    (17, {"head": (-2, 0, -1), "head.L": (-2, 0, 1), "head.R": (-2, 0, -1)}, {}, {}),
    (27, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 33


def walk_pose(t: float) -> tuple:
    """Heavy stomps, the long arms swinging (the fists swing up, clear of the ground)."""
    rot, loc, scale = k.biped_walk(t, swing=16, fold=30, bob=0.016, sink=0.02, arm_swing=0, sway=0.035)
    w = 2 * math.pi * t
    rot["upperarm.L"] = (-14 * math.sin(w), 0, 0)
    rot["upperarm.R"] = (14 * math.sin(w), 0, 0)
    rot["forearm.L"] = (-6 - 4 * math.sin(w), 0, 0)
    rot["forearm.R"] = (-6 + 4 * math.sin(w), 0, 0)
    rot["head.L"] = (4 * math.cos(2 * w - 1.2), 0, 4 * math.sin(w))
    rot["head.R"] = (4 * math.cos(2 * w - 0.9), 0, 4 * math.sin(w))
    rot["head"] = (3 * math.cos(2 * w - 1.0), 0, 3 * math.sin(w))
    return rot, loc, scale


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", t6.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("RockCeen", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    vines = build_vines(body, mats)  # first: the moss paint follows the vines
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.5, top=0.08)
    heads = build_heads(body, mats)
    extra = build_body_parts(body, mats)
    rig = k.build_rig("RockCeen", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"skin": vines, **heads, **extra})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, vines + [p for ps in heads.values() for p in ps] + [p for ps in extra.values() for p in ps])


main()
