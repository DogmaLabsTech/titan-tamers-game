"""Builds Blazehound (the four-legged fire dog) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_blazehound.py -- \
      --out assets/titans/blazehound.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out blazehound.parts.json]
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a sturdy orange dog with a tan muzzle, chest, belly and paws, pointed ears, a smirk
with half-shut eyes and dark brows, a mane of flames round its neck and a flame for a tail.
About 1.42 m to the top of the flames and 1.79 m long; front faces -Y.

The look follows docs/art-style.md: the card's sturdy build (a big head and
muzzle, fluffy cheeks, thick legs, big paws), a smooth relaxed skin with soft shade baked into the
paint, flames as a few big soft locks that curl up and back (round in section, no flat faces),
soft rounded ears, and moves with weight sampled on every frame: `idle`
(breathing, the weight shifting, a look round, the tail and mane following late), `attack` (a crouch
back, a pounce with the front paws reaching, a landing that sinks past rest and settles), `hit` and
`walk` (a trot on the spot, diagonal legs together).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "blazehound"
## Shape knobs (titan_kit, "Shape knobs"): each default is the number the committed model is built with.
KNOBS = [
    k.knob("ear_length", "Ear length", "Ears", 0.2, 0.15, 0.27, "m"),
    k.knob("muzzle_length", "Muzzle length", "Muzzle", 0.13, 0.10, 0.16, "m"),
    k.knob("mane_flame_length", "Mane flame length", "Mane", 1.0, 0.75, 1.3, "x"),
    k.knob("tail_flame_length", "Tail flame length", "Tail flame", 1.0, 0.7, 1.3, "x"),
    k.knob("tail_length", "Tail length", "Tail", 1.0, 0.8, 1.25, "x"),
    k.knob("paw_size", "Paw size", "Paws", 1.0, 0.85, 1.2, "x"),
]
K = k.knob_values(TITAN_ID, KNOBS)
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Fur": ((0.55, 0.13, 0.03), 0.8, 0.0, 0.0),  # the ears (flat fur colour)
    "M_EarInner": ((0.88, 0.42, 0.13), 0.8, 0.0, 0.0),
    "M_Dark": ((0.03, 0.012, 0.008), 0.6, 0.0, 0.0),
    "M_Eye": ((0.12, 0.035, 0.01), 0.15, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
}
FUR = Vector((0.66, 0.17, 0.04))
FUR_BACK = Vector((0.47, 0.095, 0.02))
TAN = (0.88, 0.42, 0.13)

HEAD = Vector((0.0, -0.50, 1.00))
MUZZLE = Vector((0.0, -0.69, 0.925))
TAIL = [((0.0, 0.42, 0.66), 0.095), ((0.0, 0.53, 0.76), 0.085), ((0.0, 0.61, 0.88), 0.075), ((0.0, 0.65, 0.98), 0.065)]
TAIL = [(k.stretched(TAIL[0][0], p, K["tail_length"]), r) for p, r in TAIL]  # the knob stretches it from its root
FRONT = [(0.14, -0.26, 0.56), (0.145, -0.24, 0.31), (0.14, -0.27, 0.11)]  # shoulder, elbow, wrist (+X side)
HIND = [(0.15, 0.31, 0.57), (0.16, 0.39, 0.33), (0.15, 0.42, 0.15)]  # hip, knee, hock
MANE = [  # (centre, half-sizes) of the mane's blobs: a collar, the crest behind the head, the chest ruff
    ((0, -0.32, 0.87), (0.27, 0.21, 0.26)),
    ((0, -0.35, 1.06), (0.17, 0.15, 0.16)),
    ((0, -0.43, 0.67), (0.19, 0.13, 0.17)),
]
FIRE_RED = (0.72, 0.035, 0.005)
FIRE_ORANGE = (0.95, 0.26, 0.012)
FIRE_YELLOW = (1.0, 0.62, 0.08)
TRI_BUDGET_BODY = 11500
VOXEL = 0.009
## Rounds of volume-keeping smoothing on the sculpt (titan_kit.remesh_and_sole), as Diamondknite.
RELAX = 14


def sx(p, s: int) -> Vector:
    return Vector((p[0] * s, p[1], p[2]))


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    paw = k.scaled((0.075, 0.10, 0.05), K["paw_size"])
    blobs: list = k.labelled("Chest", [((0, -0.25, 0.62), (0.24, 0.26, 0.26))])
    blobs += [((0, 0.02, 0.61), (0.21, 0.31, 0.21))]  # torso
    blobs += k.labelled("Rump", [((0, 0.31, 0.62), (0.21, 0.21, 0.22))])
    blobs += k.labelled("Head", [(tuple(HEAD), (0.19, 0.18, 0.17))])
    blobs += k.labelled("Muzzle", [(tuple(MUZZLE), (0.095, K["muzzle_length"], 0.075))])
    blobs += k.labelled("Jaw", [((0, -0.62, 0.87), (0.085, 0.11, 0.06))])
    blobs += k.labelled("Head", [((0, -0.45, 1.10), (0.13, 0.12, 0.08))])  # brow and crown
    blobs += k.labelled("Neck", k.chain((0, -0.31, 0.74), (0, -0.43, 0.93), 0.17, 0.15, 3))
    blobs += k.labelled("Mane", [(c, h) for c, h in MANE])  # the fluffy mane the flames grow from
    for s in (1, -1):
        front, back, paws = f"{k.side(s)} front leg", f"{k.side(s)} back leg", "Paws"
        blobs += k.labelled(f"{k.side(s)} cheek", [(tuple(sx((0.12, -0.57, 0.94), s)), (0.09, 0.09, 0.085))], "Cheeks")  # fluffy
        blobs += k.labelled(back, [(tuple(sx(HIND[0], s) + Vector((0, 0.02, -0.04))), (0.13, 0.17, 0.19))], "Legs")  # thigh
        blobs += k.labelled(f"{k.side(s)} front paw", [(tuple(sx((0.14, -0.31, 0.05), s)), paw)], paws)
        blobs += k.labelled(f"{k.side(s)} back paw", [(tuple(sx((0.15, 0.37, 0.05), s)), paw)], paws)
        blobs += k.labelled(front, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.11, 0.08, 3), "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.08, 0.068, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} front paw", k.chain(sx(FRONT[2], s), sx((0.14, -0.30, 0.055), s), 0.068, 0.068, 1), paws)
        blobs += k.labelled(back, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.09, 0.062, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} back paw", k.chain(sx(HIND[2], s), sx((0.15, 0.38, 0.055), s), 0.062, 0.068, 2), paws)
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=4))
    for part, path in lock_paths():
        # a lengthened flame needs more blobs along it, or its thin tip breaks off the sculpt
        grow = K["tail_flame_length" if part == "Tail flame" else "mane_flame_length"]
        steps = 3 if grow <= 1 else math.ceil(3 * grow ** 2)
        blobs += k.labelled(part, k.path_chain([(p, r) for p, r, _ in path], steps=steps))
    return blobs


# ---- flames: soft locks in the sculpt, painted red at the root to yellow at the tip -------------
def lock(root: Vector, out: Vector, length: float, radius: float, curl: float, side: Vector,
         steps: int = 6) -> list:
    """One lock of flame like a big lock of hair: [(centre, radius, t along it)], swelling a little
    past the root, tapering to a soft rounded tip that curls towards `side` (an S-bend on the way)."""
    out = out.normalized()
    side = (side - out * side.dot(out)).normalized()
    path = []
    for i in range(steps + 1):
        t = i / steps
        p = root + out * (length * t) + side * (curl * length * (t * t - 0.3 * math.sin(math.pi * t)))
        r = radius * (1.0 - t) ** 0.85 * (1.0 + 0.3 * math.sin(math.pi * t * 0.9)) + 0.014
        path.append((tuple(p), r, t))
    return path


def lock_paths() -> list:
    """Every flame lock, as (part, path): the mane (over the collar, the crest behind the ears, the
    chest ruff) and the plume at the tail's tip ("Tail flame"). Rise bends a mane lock up and back,
    the way fire leans off a running dog."""
    paths = []
    mane, plume = K["mane_flame_length"], K["tail_flame_length"]
    collar = Vector(MANE[0][0])
    for i in range(5):  # over the top and sides of the collar
        a = math.radians(-100 + 200 * i / 4)
        d = Vector((math.sin(a), 0.35, math.cos(a) + 0.5))
        root = collar + Vector((math.sin(a) * 0.17, 0.05, math.cos(a) * 0.16))
        paths.append(("Mane", lock(root, d, (0.36 - 0.05 * abs(math.sin(a))) * mane, 0.08, 0.35, Vector((0, 1, 0.3)) + Vector((-math.sin(a), 0, 0)))))
    crest = Vector(MANE[1][0])
    for i in range(3):  # the crest behind the ears, the tallest
        a = math.radians(-28 + 28 * i)
        root = crest + Vector((math.sin(a) * 0.1, 0.04, 0.08))
        paths.append(("Mane", lock(root, Vector((math.sin(a) * 0.8, 0.5, 1.0)), (0.36 - 0.05 * abs(i - 1)) * mane, 0.075, 0.4,
                                   Vector((math.sin(a) * 2.0 + (0.6 if i == 1 else 0), 1.0, 0)))))
    ruff = Vector(MANE[2][0])
    for i in range(3):  # the chest ruff, licking down and forward
        a = math.radians(-35 + 35 * i)
        root = ruff + Vector((math.sin(a) * 0.12, -0.08, -0.06))
        paths.append(("Mane", lock(root, Vector((math.sin(a) * 0.6, -0.55, -0.8)), 0.2 * mane, 0.06, 0.3, Vector((-math.sin(a), 0, 1)))))
    tip = Vector(TAIL[-1][0])
    for d, length, side in ((Vector((0, 0.35, 1.0)), 0.42, Vector((0, 1, 0))), (Vector((0.6, 0.5, 0.8)), 0.3, Vector((1, 0, 0))),
                            (Vector((-0.6, 0.5, 0.8)), 0.3, Vector((-1, 0, 0))), (Vector((0, 1.0, 0.4)), 0.28, Vector((0, 0, 1)))):
        paths.append(("Tail flame", lock(tip + d.normalized() * 0.02, d, length * plume, 0.075, 0.4, side)))
    return paths


LOCK_SAMPLES: list = []  # (centre, radius, t) along every lock, for the paint masks


def fire_at(co: Vector) -> tuple:
    """(how much a point is in a flame lock 0..1 with the edge at 0.5, how far along it 0..1)."""
    if not LOCK_SAMPLES:
        LOCK_SAMPLES.extend((Vector(p), r, t) for _, path in lock_paths() for p, r, t in path)
    best, along = 0.0, 0.0
    for p, r, t in LOCK_SAMPLES:
        m = min(1.0, max(0.0, 0.5 + (r + 0.03 - (co - p).length) * 10.0))
        best = max(best, m)
        if m >= 0.5:  # inside this sample: the furthest one along the lock sets the tip colour
            along = max(along, t)
    return best, along


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(FUR.lerp(FUR_BACK, k.smoothstep(0.1, 0.9, n.z) * k.smoothstep(0.6, 0.75, co.z) * 0.7))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the tan parts (muzzle and lower face, throat and chest, belly, paws); G: the fiery mane."""
    muzzle = k.smoothstep(-0.53, -0.60, co.y) * k.smoothstep(0.985, 0.95, co.z)
    throat = k.smoothstep(-0.37, -0.48, co.y + 0.25 * (co.z - 0.8)) * k.smoothstep(0.42, 0.5, co.z) * \
        k.smoothstep(0.19, 0.09, abs(co.x))
    belly = k.smoothstep(0.47, 0.42, co.z) * k.smoothstep(0.17, 0.11, abs(co.x)) * k.smoothstep(0.33, 0.23, co.y)
    paws = k.smoothstep(0.14, 0.10, co.z)
    tan = max(muzzle, throat, belly, paws)
    fire = 0.0
    for c, h in MANE:
        d = Vector(((co.x - c[0]) / h[0], (co.y - c[1]) / h[1], (co.z - c[2]) / h[2])).length
        fire = max(fire, min(1.0, max(0.0, 0.5 + (1.2 - d) * 4.0)))
    fire *= 1.0 - k.smoothstep(-0.49, -0.56, co.y) * k.smoothstep(0.82, 0.88, co.z)  # not the face
    in_lock, along = fire_at(co)
    fire = max(fire, in_lock)
    return (tan * (1.0 - fire), fire, along * k.smoothstep(0.3, 0.6, in_lock))


def shade(sh: k.Shader) -> None:
    sh.region(0, TAN, width=0.3)
    flicker = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    flicker.inputs["Detail"].default_value = 2.0
    sh.link(sh.scaled_pos((1 / 0.08, 1 / 0.08, 1 / 0.25)), flicker.inputs["Vector"])  # tall soft streaks of flame
    red_orange = sh.mix(FIRE_RED, FIRE_ORANGE, sh.ramp(flicker.outputs["Fac"], 0.35, 0.6))
    tip = sh.math("ADD", sh.masks[2], sh.math("MULTIPLY", sh.math("SUBTRACT", flicker.outputs["Fac"], 0.5), 0.5))
    fire = sh.mix(red_orange, FIRE_YELLOW, sh.ramp(tip, 0.5, 0.85))  # red at a lock's root, yellow at its tip
    sh.colour = sh.mix(sh.colour, fire, sh.edge(1, 0.3))
    sh.noise(1.0, size=0.045, amount=0.1, stretch=(1.0, 1.0, 0.3), depth=0.001)  # soft fur streaks
    sh.noise(1.0, size=0.3, amount=0.07)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> dict:
    """Eyes, glints, brows, nose, smirk and ears: they all ride the head."""
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        loc, nrm = k.surface(bvh, HEAD, Vector((0.42 * s, -1.0, 0.2)))
        rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
        eye = {"label": f"{k.side(s)} eye", "group": "Eyes", "smooth": True}
        ear = {"label": f"{k.side(s)} ear", "group": "Ears", "smooth": True}
        parts.append(k.part(f"Eye{s}", k.ellipsoid(loc, Vector((0.038, 0.022, 0.014)), (16, 8), rot), mats["M_Eye"], **eye))
        parts.append(k.part(f"Glint{s}", k.ellipsoid(loc + nrm * 0.013 + Vector((0.01 * s, 0, 0.005)), Vector((0.008,) * 3), (8, 4)),
                            mats["M_Glint"], **eye))
        brow = []  # the half-shut lid: a bold dark line over the eye, slanting down to the nose
        for p in (loc + Vector((0.048 * s, 0.0, 0.024)), loc + Vector((0.0, -0.01, 0.026)), loc + Vector((-0.04 * s, -0.012, 0.012))):
            hit, n2 = k.surface(bvh, HEAD, p - HEAD)
            brow.append(hit + n2 * 0.002)
        parts.append(k.part(f"Brow{s}", k.tube(brow, [0.007, 0.011, 0.007], 8), mats["M_Dark"], **eye))
        ear_root = HEAD + Vector((0.11 * s, 0.04, 0.11))
        ear_dir = Vector((0.3 * s, 0.12, 1.0))
        ear_length = K["ear_length"]
        parts.append(k.part(f"Ear{s}", k.tongue(ear_root, ear_dir, Vector((s, 0, 0)), ear_length, 0.13, curl=0.04, thin=0.42,
                                                 steps=5, sides=10), mats["M_Fur"], **ear))
        parts.append(k.part(f"EarInner{s}", k.tongue(ear_root + Vector((0, -0.026, 0.02)), ear_dir, Vector((s, 0, 0)),
                                                      0.14 * (ear_length / k.default(KNOBS, "ear_length")), 0.08, curl=0.04, thin=0.3, steps=5, sides=8),
                            mats["M_EarInner"], **ear))
    loc, nrm = k.surface(bvh, MUZZLE, Vector((0, -1.0, 0.25)))
    parts.append(k.part("Nose", k.ellipsoid(loc + nrm * 0.004, Vector((0.04, 0.028, 0.028)), (16, 8)), mats["M_Dark"], smooth=True, label="Nose"))
    smirk = []
    for i in range(9):
        t = -1 + 2 * i / 8
        hit, n2 = k.surface(bvh, MUZZLE + Vector((0, 0.02, -0.045)), Vector((0.75 * t, -1.0, -0.3 + 0.35 * t * t + 0.12 * t)))
        smirk.append(hit + n2 * 0.002)
    parts.append(k.part("Smirk", k.tube(smirk, 0.007, 8), mats["M_Dark"], smooth=True, label="Mouth"))
    return {"head": parts}


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    specs = [
        ("root", (0, 0, 0), (0, 0.25, 0), None),
        ("hips", (0, 0.31, 0.62), (0, 0.05, 0.62), "root"),
        ("spine", (0, 0.05, 0.62), (0, -0.18, 0.64), "hips"),
        ("chest", (0, -0.18, 0.64), (0, -0.33, 0.74), "spine"),
        ("neck", (0, -0.33, 0.74), (0, -0.44, 0.92), "chest"),
        ("mane", (0, -0.37, 0.87), (0, -0.31, 1.06), "neck"),
        ("head", (0, -0.44, 0.92), (0, -0.70, 0.95), "neck"),
    ]
    for s, side in ((1, "L"), (-1, "R")):
        specs += [
            (f"upperarm.{side}", tuple(sx(FRONT[0], s)), tuple(sx(FRONT[1], s)), "chest"),
            (f"forearm.{side}", tuple(sx(FRONT[1], s)), tuple(sx(FRONT[2], s)), f"upperarm.{side}"),
            (f"frontpaw.{side}", tuple(sx(FRONT[2], s)), tuple(sx((0.14, -0.39, 0.03), s)), f"forearm.{side}"),
            (f"thigh.{side}", tuple(sx(HIND[0], s)), tuple(sx(HIND[1], s)), "hips"),
            (f"shin.{side}", tuple(sx(HIND[1], s)), tuple(sx(HIND[2], s)), f"thigh.{side}"),
            (f"hindpaw.{side}", tuple(sx(HIND[2], s)), tuple(sx((0.15, 0.28, 0.03), s)), f"shin.{side}"),
        ]
    parent = "hips"
    for i in range(len(TAIL) - 1):
        specs.append((f"tail.{i + 1}", TAIL[i][0], TAIL[i + 1][0], parent))
        parent = f"tail.{i + 1}"
    return specs


# ---- 5. clips (docs/art-style.md, Movement) ----------------------------------------------------
# The paws stay where they stand in idle (only the body above them breathes and shifts); in the
# attack the body crouches back over them, then the whole dog pounces and lands a little forward.
TAIL_BONES = ["tail.1", "tail.2", "tail.3"]
IDLE_FRAMES = 90  # 3 s


def idle_pose(t: float) -> tuple:
    """Breathing (the chest lifts, the mane swells), the weight drifting from side to side over the
    legs, a slow look round with the head leading and the neck after, the tail wagging with each
    bone a beat after the one before, the flames flickering."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.4), 0),
        "spine": (1.2 * b, 0, 0),
        "chest": (-1.8 * b, -1.0 * math.sin(w + 0.4), 0),
        "neck": (2.0 * math.sin(w + 0.8), 0, 3.0 * math.sin(w - 0.3)),
        "head": (-2.5 * math.sin(w + 1.2), 2.0 * math.sin(w + 0.2), 7.0 * math.sin(w)),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (2.0 * math.sin(w - 0.5 * i), 0, 14 * math.sin(2 * w - 0.7 * i))
    loc = {"hips": (0.006 * math.sin(w + 0.4), 0, -0.006 * (1 - math.cos(2 * w)) / 2)}
    scale = {"mane": 1.0 + 0.04 * math.sin(4 * w) + 0.02 * b, "tail.3": 1.0 + 0.06 * math.sin(4 * w + 1.3)}
    return rot, loc, scale


ATTACK_FRAMES = 48
ATTACK_KEYS = [  # frame, rotations, locations, scales (the paws are held where they touch: LEGS)
    (0, {}, {}, {}),
    # anticipation: the weight rocks back and down onto the hind legs, head low, the tail tucked
    (10, {"hips": (-5, 0, 0), "chest": (9, 0, 0), "neck": (16, 0, 0), "head": (-10, 0, 0)},
     {"hips": (0, 0.06, -0.07)}, {"mane": 1.05}),
    # the pounce: fast, up and forward, the front paws reaching, the hind legs pushing back
    (15, {"hips": (8, 0, 0), "chest": (-12, 0, 0), "neck": (-18, 0, 0), "head": (12, 0, 0),
          "upperarm.L": (-48, 0, 0), "upperarm.R": (-42, 0, 0), "forearm.L": (26, 0, 0), "forearm.R": (20, 0, 0),
          "thigh.L": (24, 0, 0), "thigh.R": (20, 0, 0), "shin.L": (10, 0, 0), "shin.R": (10, 0, 0)},
     {"hips": (0, -0.12, 0.13)}, {"mane": 1.12, "tail.3": 1.12}),
    # in the air: the hind legs swing forward and tuck, to come down under the body, not behind it
    (17, {"hips": (5, 0, 0), "chest": (-4, 0, 0), "neck": (-10, 0, 0), "head": (5, 0, 0),
          "upperarm.L": (-28, 0, 0), "upperarm.R": (-24, 0, 0), "forearm.L": (14, 0, 0), "forearm.R": (10, 0, 0),
          "thigh.L": (-12, 0, 0), "thigh.R": (-12, 0, 0), "shin.L": (-22, 0, 0), "shin.R": (-22, 0, 0)},
     {"hips": (0, -0.125, 0.07)}, {"mane": 1.1}),
    # landing: front paws first, then the hind ones, the body sinking past its rest height
    (19, {"hips": (3, 0, 0), "chest": (6, 0, 0), "neck": (-4, 0, 0), "head": (-5, 0, 0),
          "upperarm.L": (-10, 0, 0), "upperarm.R": (-8, 0, 0), "thigh.L": (-6, 0, 0), "thigh.R": (-6, 0, 0)},
     {"hips": (0, -0.13, -0.01)}, {"mane": 1.08}),
    (22, {"hips": (1, 0, 0), "chest": (9, 0, 0), "neck": (-3, 0, 0), "head": (-4, 0, 0)},
     {"hips": (0, -0.13, -0.05)}, {"mane": 1.06}),
    (26, {"chest": (2, 0, 0), "neck": (-3, 0, 0), "head": (2, 0, 0)},
     {"hips": (0, -0.13, -0.03)}, {"mane": 1.04}),
    # a little hop back to where it stood (every paw off the ground), then a settle
    (30, {"hips": (-2, 0, 0), "upperarm.L": (10, 0, 0), "upperarm.R": (10, 0, 0), "forearm.L": (-40, 0, 0),
          "forearm.R": (-40, 0, 0), "thigh.L": (15, 0, 0), "thigh.R": (15, 0, 0), "shin.L": (-45, 0, 0),
          "shin.R": (-45, 0, 0)},
     {"hips": (0, -0.06, 0.07)}, {}),
    # the legs reach down to the spots they stand on before the paws touch, so they land home
    (32, {"hips": (-1, 0, 0), "upperarm.L": (-5, 0, 0), "upperarm.R": (-5, 0, 0)}, {"hips": (0, -0.01, 0.03)}, {}),
    (34, {"chest": (3, 0, 0), "head": (-2, 0, 0)}, {"hips": (0, 0.0, -0.035)}, {}),
    (41, {"chest": (-1, 0, 0), "head": (1, 0, 0)}, {"hips": (0, 0.0, 0.008)}, {}),
    (48, {}, {}, {}),
]
## Follow-through: each tail bone takes the hips' lean a few frames late (delay, share of lean, of turn).
TAIL_FOLLOW = {"tail.1": (2.0, -1.4, 0.0), "tail.2": (3.5, -1.2, 0.0), "tail.3": (5.0, -1.0, 0.0)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


HIT_FRAMES = 24
HIT_KEYS = [  # struck from the front: the head and chest snap back, the weight rocks onto the hind legs
    (0, {}, {}, {}),
    (3, {"hips": (-3, 0, 0), "chest": (-5, 0, 4), "neck": (-14, 0, 6), "head": (-12, 0, -8)},
     {"hips": (0, 0.04, -0.05)}, {"mane": 0.92}),
    (8, {"hips": (-3, 0, 0), "chest": (-5, 0, 2), "neck": (-6, 0, 2), "head": (-4, 0, -3)},
     {"hips": (0, 0.035, -0.04)}, {"mane": 1.06}),
    (14, {"chest": (2, 0, 0), "neck": (3, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.01, 0)}, {"mane": 1.02}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


WALK_FRAMES = 24


def walk_pose(t: float) -> tuple:
    """A trot on the spot (one loop, two steps): diagonal legs together (front left with hind right),
    each lifting with the lower joint folding as it comes through, the body riding lowest as a pair
    lands, the head bobbing a beat after the body, the tail swinging against the hips."""
    w = 2 * math.pi * t
    s, c = math.sin(w), math.cos(w)
    lift_a, lift_b = max(0.0, c) ** 2, max(0.0, -c) ** 2  # pair A: front L + hind R
    rot = {
        "upperarm.L": (-20 * s, 0, 0), "upperarm.R": (20 * s, 0, 0),
        "forearm.L": (30 * lift_a, 0, 0), "forearm.R": (30 * lift_b, 0, 0),
        "frontpaw.L": (-15 * lift_a, 0, 0), "frontpaw.R": (-15 * lift_b, 0, 0),
        "thigh.R": (-18 * s, 0, 0), "thigh.L": (18 * s, 0, 0),
        "shin.R": (-26 * lift_a, 0, 0), "shin.L": (-26 * lift_b, 0, 0),
        "hindpaw.R": (20 * lift_a, 0, 0), "hindpaw.L": (20 * lift_b, 0, 0),
        "hips": (0, 3 * s, 4 * s),
        "chest": (1.5 * math.cos(2 * w), 0, -5 * s),
        "neck": (2.5 * math.cos(2 * w - 0.8), 0, 2 * s),
        "head": (-2 * math.cos(2 * w - 1.2), 0, 2 * s),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (2 * math.sin(2 * w - 0.6 * i), 0, -12 * math.sin(w - 0.6 * i))
    loc = {"hips": (0, 0, 0.012 * math.cos(2 * w) - 0.014)}
    scale = {"mane": 1.0 + 0.04 * math.sin(4 * w)}
    return rot, loc, scale


## The legs whose paws are held on the ground (titan_kit.plant_feet): (upper, lower, paw) bones, and
## how near the floor a paw's tip counts as standing on it, and its height at rest.
LEGS = [(f"upperarm.{s}", f"forearm.{s}", f"frontpaw.{s}") for s in "LR"] + \
    [(f"thigh.{s}", f"shin.{s}", f"hindpaw.{s}") for s in "LR"]
GROUND = 0.055
FLOOR = 0.03


def clips(rig) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=6))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Blazehound", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.75, ao=0.5, top=0.08)
    face = build_face(body, mats)
    rig = k.build_rig("Blazehound", bone_specs())
    k.skin_body(body, rig)
    k.attach_parts(body, face)
    clips(rig)
    k.finish(TITAN_ID, a, body, rig, face["head"])


main()
