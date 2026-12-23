"""Builds Abyssa (the glowing deep-sea kraken of the ladder's fourth rung) in headless Blender and exports
it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_abyssa.py -- \
      --out assets/titans/abyssa.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the ladder titans' extra parts in ladder_kit.py; the recipe is
docs/titan-bar.md.

From the card: a huge kraken. A big lumpy mantle swept up and back, crusted with rocky bumps, deep
green with orange-brown patches down its sides and face; a broad face with two huge glowing yellow eyes
under heavy brows and a small smug smile; eight thick blue-teal tentacles spreading round it and curling
up at their ends, spotted with glowing cyan and violet, a row of pale lilac suckers under each. It rests
hovering about 0.2 m over the ground on its tentacles (a floater: no feet). About 2.4 m to the top of the
mantle (a stage 3 titan; it evolves from nothing); front faces -Y. The spots and eyes glow
(titan_kit.bake_glow).

Moves with weight, sampled on every frame: `idle` (3 s: a slow bob, the tentacles rippling and
curling, the mantle swelling), `attack` (1.6 s: "smash": it rises, the front tentacles rear up and
slam down in front, then it sinks back), `hit` (0.8 s) and `walk` (1.4 s: gliding, the tentacles
rippling in a wave round it).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import ladder_kit as lk  # noqa: E402

TITAN_ID = "abyssa"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((1.0, 0.5, 0.03), 0.3, 0.0, 0.55),  # huge glowing yellow eyes
    "M_Pupil": ((0.02, 0.02, 0.01), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.95), 0.2, 0.0, 1.0),
    "M_Dark": ((0.006, 0.02, 0.02), 0.6, 0.0, 0.0),
    "M_Sucker": ((0.3, 0.22, 0.6), 0.6, 0.0, 0.0),
    "M_Crest": ((0.02, 0.09, 0.06), 0.85, 0.0, 0.0),
}
MANTLE = Vector((0.02, 0.13, 0.08))  # deeper than the card: the game's light lifts it
MANTLE_TOP = Vector((0.03, 0.2, 0.12))
TENTACLE = (0.01, 0.1, 0.2)
PATCH = (0.32, 0.1, 0.025)
SPOT_CYAN, SPOT_VIOLET = (0.05, 0.45, 0.9), (0.2, 0.12, 0.7)

HEAD = Vector((0.0, 0.18, 1.55))  # the mantle
FACE = Vector((0.0, -0.22, 1.05))
ROOT_Z = 0.74
TENTACLES = 8
STEPS = 12
TRI_BUDGET_BODY = 7500
VOXEL = 0.01
RELAX = 14


def tentacle(i: int) -> tuple:
    """Tentacle i's centre line [((x, y, z), radius)] and its outward direction: out from the body,
    dipping low (about 0.2 m over the ground), running along it, then arching up round the body and curling over
    at the tip (the front ones stay low so the face shows; the side and back ones rise high)."""
    a = math.radians(-90 + 360 * (i + 0.5) / TENTACLES)  # -90: straight forward (-Y)
    out = Vector((math.cos(a), math.sin(a), 0.0))
    front = max(0.0, -out.y)
    twist = math.radians(25 * (1 if out.x >= 0 else -1))
    length = 1.35 + 0.85 * (1.0 - front)
    rise = 0.25 + 0.75 * (1.0 - front)
    step = length / STEPS
    p = Vector((out.x * 0.3, out.y * 0.3, ROOT_Z))
    path = []
    for j in range(STEPS + 1):
        t = j / STEPS
        r = 0.24 * (1.0 - t) ** 0.7 + 0.055
        path.append((tuple(p), r))
        if t < 0.25:
            phi = math.radians(-35) * (1.0 - t / 0.25)
        elif t < 0.4:
            phi = 0.0
        elif t < 0.8:
            phi = math.radians(95) * rise * (t - 0.4) / 0.4
        else:
            phi = math.radians(95) * rise + math.radians(200) * (t - 0.8) / 0.2
        o = Vector((math.cos(a + twist * t), math.sin(a + twist * t), 0.0))
        p = p + (o * math.cos(phi) + Vector((0, 0, 1)) * math.sin(phi)) * step
    return path, out


PATHS = [tentacle(i) for i in range(TENTACLES)]


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Mantle", [(tuple(HEAD), (0.5, 0.55, 0.62), (-22, 0, 0))])
    blobs += k.labelled("Mantle", [((0, 0.42, 2.0), (0.32, 0.36, 0.34), (-30, 0, 0))])  # the swept-back tip
    blobs += k.labelled("Face", [(tuple(FACE), (0.5, 0.42, 0.4))])
    blobs += k.labelled("Body", [((0, 0.0, 0.66), (0.48, 0.46, 0.24))])  # where the tentacles meet
    for s in (1, -1):
        blobs += k.labelled("Brow", [(tuple(k.mirror((0.23, -0.44, 1.47), s)), (0.17, 0.09, 0.07))])
    for i, (path, _) in enumerate(PATHS):
        blobs += k.labelled(f"Tentacle {i + 1}", k.path_chain(path, 3), "Tentacles")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(MANTLE.lerp(MANTLE_TOP, k.smoothstep(0.0, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the tentacles (low down, away from the middle); G: the orange-brown patches down the
    mantle's sides and round the face; B: the mantle's top (rocky crust texture)."""
    radial = Vector((co.x, co.y, 0.0)).length
    tent = max(k.smoothstep(0.62, 0.5, co.z) * k.smoothstep(0.35, 0.5, radial), k.smoothstep(0.75, 0.6, co.z) * k.smoothstep(0.55, 0.75, radial))
    side = abs(co.x) / max(radial, 1e-6)
    patch = k.smoothstep(0.75, 0.92, side) * k.smoothstep(0.65, 0.5, radial) * k.smoothstep(0.85, 1.05, co.z) * k.smoothstep(1.75, 1.5, co.z) * (1.0 - tent)
    patch = max(patch, k.smoothstep(0.85, 0.7, co.z) * k.smoothstep(0.6, 0.85, co.z) * (1.0 - tent) * k.smoothstep(-0.1, -0.5, n.y))
    top = k.smoothstep(1.5, 1.8, co.z)
    return (tent, patch, top)


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.2, amount=0.2)
    sh.spots(sh.edge(1, 0.4), size=0.13, radius=0.46, colour=PATCH)  # orange-brown blotches, never one flat patch
    sh.spots(sh.edge(1, 0.4), size=0.09, radius=0.4, colour=PATCH, seed_scale=(1.2, 0.9, 1.1))
    sh.scales(sh.edge(2, 0.3), size=0.12, dark=0.35, depth=0.02, jitter=0.25)  # the rocky crust
    tent = sh.edge(0, 0.2)
    sh.colour = sh.mix(sh.colour, TENTACLE, tent)
    sh.noise(tent, size=0.12, amount=0.25)
    sh.glow_spots(tent, size=0.22, radius=0.36, colour=SPOT_CYAN, glow=(0.05, 0.4, 0.9), hot=(0.25, 0.75, 1.0))
    sh.glow_spots(tent, size=0.26, radius=0.32, colour=SPOT_VIOLET, glow=(0.2, 0.1, 0.8), seed_scale=(1.3, 0.8, 1.1))
    body = sh.math("SUBTRACT", 1.0, tent)
    sh.glow_spots(body, size=0.24, radius=0.2, colour=SPOT_CYAN, glow=(0.05, 0.35, 0.8))  # a few on the mantle too


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        eye = k.cartoon_eye(bvh, FACE + Vector((0.2 * s, 0, 0.18)), Vector((0.3 * s, -1.0, 0.05)), mats, s, size=(0.125, 0.13),
                            lid_width=0.018, slant=16, sink=0.0)
        _, nrm = k.surface(bvh, FACE + Vector((0.2 * s, 0, 0.18)), Vector((0.3 * s, -1.0, 0.05)))
        for p in eye:  # an eye this big needs its pupil further proud of the iris (z-fighting at the rim)
            if p.name.startswith("Pupil"):
                for v in p.data.vertices:
                    v.co += nrm * 0.004
        parts += eye
    smile = k.curve_on(bvh, FACE + Vector((0, 0, -0.1)),
                       [Vector((x, -1.0, -0.12 + 0.3 * x * x + 0.08 * x)) for x in (-0.42, -0.3, -0.15, 0.0, 0.15, 0.3, 0.42)], lift=0.0)
    parts.append(k.part("Smile", k.tube(smile, [0.008, 0.012, 0.014, 0.014, 0.014, 0.012, 0.008], 6), mats["M_Dark"], smooth=True,
                        label="Mouth"))
    return parts


def build_crest(body, mats: dict) -> list:
    """Rocky lumps crusting the top and back of the mantle."""
    bvh = k.body_bvh(body)
    parts = []
    for i, (x, y, z) in enumerate(((0, -0.3, 1.0), (0.4, -0.1, 0.9), (-0.4, -0.1, 0.9), (0, 0.35, 1.0), (0.3, 0.4, 0.8),
                                   (-0.3, 0.4, 0.8), (0.2, 0.0, 1.0), (-0.2, 0.05, 1.0))):
        parts.append(k.part(f"Crest{i}", lk.plate_on(bvh, HEAD + Vector((0, 0.1, 0.1)), Vector((x, y, z)), (0.16, 0.14, 0.08), seed=70 + i,
                                                     subdiv=1, sink=0.45, lumps=0.2),
                            mats["M_Crest"], label="Mantle crust", group="Rocks"))
    return parts


def build_suckers(mats: dict) -> dict:
    out = {}
    for i, (path, _) in enumerate(PATHS):
        o = PATHS[i][1]
        # the underside turns outwards as the tentacle arches up and curls over: suckers only where they show
        out[i] = lk.suckers(path, lambda d, o=o: o * d.z - Vector((0, 0, 1)) * d.dot(o), mats["M_Sucker"], f"Sucker{i}_",
                            f"Tentacle {i + 1} suckers", "Suckers", every=1, size=0.6, skip=7)
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None), ("body", (0, 0, 0.5), (0, 0, 0.95), "root"),
             ("head", (0, 0, 0.95), (0, 0.35, 2.1), "body")]
    for i, (path, _) in enumerate(PATHS):
        idx = [0, 3, 6, 9, 12]
        for j in range(4):
            specs.append((f"tentacle{i}.{j + 1}", path[idx[j]][0], path[idx[j + 1]][0], "body" if j == 0 else f"tentacle{i}.{j}"))
    return specs


SPECS = bone_specs()


def tentacle_curl(rot: dict, i: int, degrees: list) -> None:
    """Curls tentacle i's bones (more up and in for positive degrees) about the axis across it."""
    out = PATHS[i][1]
    axis = Vector((-out.y, out.x, 0.0))
    for j, d in enumerate(degrees):
        prev = rot.get(f"tentacle{i}.{j + 1}", (0.0, 0.0, 0.0))
        t = lk.axis_turn(axis, -d)
        rot[f"tentacle{i}.{j + 1}"] = (prev[0] + t[0], prev[1] + t[1], prev[2] + t[2])


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90
HOVER = 0.0


def idle_pose(t: float) -> tuple:
    """A slow bob, the mantle swelling and swaying, each tentacle rippling a beat after the last."""
    w = 2 * math.pi * t
    z, sq = k.float_bob(t, HOVER, bob=0.03, squash=0.0)
    rot = {"head": (3 * math.sin(w - 0.6), 2 * math.sin(w + 0.4), 2 * math.sin(w))}
    for i in range(TENTACLES):
        ph = w - 0.8 * i
        tentacle_curl(rot, i, [2.5 * math.sin(ph), 4 * math.sin(ph - 0.6), 6 * math.sin(ph - 1.2), 7 * math.sin(ph - 1.8)])
    return rot, {"body": (0, 0, z)}, {"head": 1.0 + 0.015 * math.sin(w)}


ATTACK_FRAMES = 48
FRONT = [0, TENTACLES - 1]  # the two tentacles either side of straight ahead


def attack_pose(t: float) -> tuple:
    """It rises, the front tentacles rear up high, then slam down in front; the body follows and sinks
    back."""
    f = t * ATTACK_FRAMES
    keys = [(0, {}, {}, {}),
            (14, {"head": (-10, 0, 0)}, {"body": (0, 0.05, 0.1)}, {}),
            (21, {"head": (12, 0, 0)}, {"body": (0, -0.08, 0.02)}, {}),
            (25, {"head": (14, 0, 0)}, {"body": (0, -0.09, 0.01)}, {}),
            (36, {"head": (3, 0, 0)}, {"body": (0, -0.02, 0.0)}, {}),
            (48, {}, {}, {})]
    rot, loc, scale = k.keyed(keys, f)
    lift = k.spline([(0, {"x": (0, 0, 0)}), (14, {"x": (1, 0, 0)}), (21, {"x": (-0.25, 0, 0)}), (25, {"x": (-0.3, 0, 0)}),
                     (36, {"x": (0, 0, 0)}), (48, {"x": (0, 0, 0)})], f, "x")
    for i in FRONT:
        tentacle_curl(rot, i, [30 * lift, 20 * lift, -10 * lift, -20 * lift])
    for i in range(TENTACLES):
        if i not in FRONT:
            tentacle_curl(rot, i, [6 * max(0.0, lift), 6 * max(0.0, lift), 0, 0])
    return rot, loc, scale


HIT_FRAMES = 24
HIT_KEYS = [(0, {}, {}, {}),
            (4, {"head": (-12, 0, 6)}, {"body": (0, 0.06, 0.03)}, {}),
            (10, {"head": (-4, 0, 2)}, {"body": (0, 0.03, 0.01)}, {}),
            (17, {"head": (2, 0, 0)}, {"body": (0, 0.005, 0)}, {}),
            (24, {}, {}, {})]


def hit_pose(t: float) -> tuple:
    rot, loc, scale = k.keyed(HIT_KEYS, t * HIT_FRAMES)
    jolt = math.sin(math.pi * min(1.0, t * 2.2)) * (1.0 - t)
    for i in range(TENTACLES):
        tentacle_curl(rot, i, [8 * jolt, 10 * jolt, 8 * jolt, 6 * jolt])
    return rot, loc, scale


WALK_FRAMES = 42


def walk_pose(t: float) -> tuple:
    """Gliding: a wave of curling runs round the tentacles, the body bobbing twice a loop."""
    w = 2 * math.pi * t
    rot = {"head": (3 + 2 * math.sin(2 * w), 0, 2 * math.sin(w))}
    for i in range(TENTACLES):
        ph = w - 2 * math.pi * i / TENTACLES
        tentacle_curl(rot, i, [5 * math.sin(ph), 8 * math.sin(ph - 0.7), 10 * math.sin(ph - 1.4), 8 * math.sin(ph - 2.1)])
    return rot, {"body": (0, 0, 0.025 * math.sin(2 * w))}, {}


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("lowest skin (m):", round(lk.lowest_skin(rig, body, ["idle", "attack", "hit", "walk"]), 4))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Abyssa", body_blobs(), VOXEL, TRI_BUDGET_BODY, sole=False, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.6, ao=0.55, top=0.06, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.2)
    face = build_face(body, mats)
    crest = build_crest(body, mats)
    suckers = build_suckers(mats)
    rig = k.build_rig("Abyssa", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face + crest, "skin": [p for ps in suckers.values() for p in ps]})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + crest + [p for ps in suckers.values() for p in ps])


main()
