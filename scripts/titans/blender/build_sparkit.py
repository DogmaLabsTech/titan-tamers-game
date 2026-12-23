"""Builds Sparkit (the static kitten, Voltjaw's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_sparkit.py -- \
      --out assets/titans/sparkit.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the storm parts in storm_kit.py; the recipe is docs/titan-bar.md.

From the card: a fluffy, round kitten whose fur stands on end with static: a big round head with
tufty cheeks, pointed ears with pink insides, big dark shiny eyes, a small pink nose and a sweet
smile; a warm tan coat with an orange-tan blaze on the forehead, a cream face and chest, going a
soft lilac-grey down the legs, belly and the big bushy raised tail; a yellow lightning bolt sticking
out of each cheek like whiskers; blue-white crackles of static all over its fur and round its tail.
About 0.88 m to the ear tips (Voltjaw, its next stage, is 1.61 m at rest); front faces -Y.

Moves with weight, sampled on every frame, paws held where they stand: `idle` (2 s: breathing, the
bushy tail swishing, an ear twitch, a head tilt), `attack` (1.5 s: a crouch with the rump wiggling,
a pounce, a landing that sinks past rest, a hop back), `hit` (0.7 s: the fur puffing up, recoiling)
and `walk` (0.67 s: a quick, light kitten trot on the spot).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import storm_kit as st  # noqa: E402

TITAN_ID = "sparkit"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.05, 0.03, 0.025), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.006, 0.004, 0.004), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.05, 0.02, 0.015), 0.6, 0.0, 0.0),
    "M_Nose": ((0.85, 0.25, 0.3), 0.5, 0.0, 0.0),
    **st.BOLT_PALETTE,
}
FUR = Vector((0.74, 0.58, 0.42))  # cream, not peach; deeper than the card: the game's light lifts it
FUR_BLAZE = Vector((0.66, 0.38, 0.18))  # the orange-tan blaze on the forehead and back
LILAC = Vector((0.40, 0.35, 0.56))  # the lower body and tail
CREAM = (0.97, 0.88, 0.74)  # the light muzzle, brows and chest
EAR_PINK = (0.88, 0.32, 0.36)

HEAD = Vector((0.0, -0.16, 0.47))
MUZZLE = Vector((0.0, -0.335, 0.42))
FRONT = [(0.10, -0.08, 0.25), (0.10, -0.09, 0.14), (0.095, -0.10, 0.055), (0.095, -0.17, 0.02)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.10, 0.17, 0.25), (0.11, 0.21, 0.145), (0.10, 0.215, 0.06), (0.10, 0.15, 0.02)]  # hip, knee, hock, toe
TAIL = [((0.0, 0.25, 0.30), 0.06), ((0.03, 0.36, 0.40), 0.09), ((0.05, 0.41, 0.53), 0.11), ((0.04, 0.38, 0.66), 0.11),
        ((0.02, 0.31, 0.74), 0.08)]
EAR_BASE = Vector((0.12, -0.13, 0.62))
EAR_TIP = Vector((0.18, -0.15, 0.80))
TRI_BUDGET_BODY = 9800
VOXEL = 0.006
RELAX = 5  # less smoothing than the fire pups: the fur tufts must stay


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    paw = (0.055, 0.07, 0.04)
    blobs: list = k.labelled("Chest", [((0, -0.07, 0.29), (0.16, 0.14, 0.16))])
    blobs += [((0, 0.06, 0.28), (0.15, 0.16, 0.15))]  # torso
    blobs += k.labelled("Rump", [((0, 0.17, 0.28), (0.15, 0.12, 0.15))])
    blobs += k.labelled("Head", [(tuple(HEAD), (0.235, 0.2, 0.19))])
    blobs += k.labelled("Head", [((0, -0.15, 0.6), (0.16, 0.13, 0.08))])  # the round crown
    blobs += k.labelled("Muzzle", [(tuple(MUZZLE), (0.085, 0.06, 0.055))])
    blobs += k.labelled("Neck", k.chain((0, -0.1, 0.32), (0, -0.15, 0.4), 0.14, 0.14, 2))
    # the scalloped curly ruff round the neck and down the chest: two rows of curls
    blobs += k.labelled("Ruff", st.locks((0, -0.16, 0.33), 0.13, 9, 0.075, 0.03, (1, 0, 0), (0, -0.35, -1), 230, curl=0.6,
                                      curl_to=(0, 0.3, 1)), "Fur")
    blobs += k.labelled("Ruff", st.locks((0, -0.13, 0.24), 0.12, 7, 0.065, 0.028, (1, 0, 0), (0, -0.5, -1), 200, 12, curl=0.6,
                                      curl_to=(0, 0.3, 1)), "Fur")
    blobs += k.labelled("Back", st.locks((0, 0.05, 0.28), 0.13, 6, 0.05, 0.026, (1, 0, 0), (0, 0, 1), 170, curl=0.5,
                                      curl_to=(0, 1, 0)), "Fur")
    blobs += k.labelled("Belly", st.locks((0, 0.08, 0.22), 0.12, 6, 0.05, 0.026, (1, 0, 0), (0, 0, -1), 200, curl=0.5,
                                       curl_to=(0, 1, 0)), "Fur")
    blobs += k.labelled("Head", st.locks((0, -0.15, 0.6), 0.09, 3, 0.05, 0.022, (1, 0, 0), (0, 0, 1), 60, curl=0.6,
                                      curl_to=(0, 1, 0)))  # tufts on the crown
    for s in (1, -1):
        front, back, paws = f"{k.side(s)} front leg", f"{k.side(s)} back leg", "Paws"
        blobs += k.labelled(f"{k.side(s)} cheek", [(tuple(sx((0.13, -0.27, 0.41), s)), (0.1, 0.08, 0.08))], "Cheeks")
        # cheek ruffs: curls sticking out past the face's sides, curling down
        blobs += k.labelled(f"{k.side(s)} cheek", st.locks(sx((0.17, -0.22, 0.41), s), 0.07, 4, 0.06, 0.026, (s, 0, 0), (0, 0, 1), 150,
                                                       curl=0.6, curl_to=(0, 0.2, -1)), "Cheeks")
        # brow tufts: two little curls over each eye
        blobs += k.labelled(f"{k.side(s)} brow", st.locks(sx((0.09, -0.27, 0.53), s), 0.0, 2, 0.045, 0.016, (s, 0, 0), (0, -0.4, 1), 50, 70,
                                                      curl=0.6, curl_to=(s, 0, 0)), "Brows")
        ear = [(tuple(sx(EAR_BASE.lerp(EAR_TIP, t), s)), 0.075 * (1 - t) + 0.012) for t in (0.0, 0.35, 0.7, 1.0)]
        blobs += k.labelled(f"{k.side(s)} ear", [(c, (h[0], h[1] * 0.55, h[2])) for c, h in k.path_chain(ear, steps=3)], "Ears")
        blobs += k.labelled(back, [(tuple(sx(HIND[0], s) + Vector((0, 0.01, -0.015))), (0.09, 0.11, 0.12))], "Legs")  # thigh
        blobs += k.labelled(front, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.068, 0.056, 2), "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.056, 0.05, 2), "Legs")
        blobs += k.labelled(back, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.062, 0.048, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} front paw", [(tuple(sx((0.095, -0.13, 0.04), s)), paw)], paws)
        blobs += k.labelled(f"{k.side(s)} back paw", [(tuple(sx((0.10, 0.19, 0.04), s)), paw)], paws)
    blobs += k.labelled("Tail", k.path_chain([(p, r * 0.6) for p, r in TAIL], steps=4))
    # the tail is a fluffy plume of curls: rings of locks swept towards the tip, each curling on
    # round it, so it reads as fur and not as a second head
    for i in range(1, len(TAIL)):
        c, r = Vector(TAIL[i][0]), TAIL[i][1]
        along = (Vector(TAIL[min(i + 1, len(TAIL) - 1)][0]) - Vector(TAIL[i - 1][0])).normalized()
        ref = Vector((1, 0, 0))
        up = along.cross(ref).normalized()
        blobs += k.labelled("Tail", st.locks(c, r * 0.45, 6, r * 1.0, r * 0.4, ref, up, 360, 30 * i, curl=0.55,
                                          lean=along * 0.8, curl_to=along))
    tip = Vector(TAIL[-1][0])
    blobs += k.labelled("Tail", k.flame_blobs(k.flame_lock(tip, Vector((0, -0.6, 0.6)), 0.12, 0.05, 0.7, Vector((0, -1, -0.4))), steps=2))
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    """Tan above, lilac-grey low down (legs, belly) and on the tail, an orange-tan blaze on the forehead
    and along the top of the back."""
    c = FUR
    low = k.smoothstep(0.27, 0.13, co.z)  # the legs
    under = k.smoothstep(0.1, -0.6, n.z) * k.smoothstep(0.36, 0.26, co.z)
    tail = k.smoothstep(0.24, 0.32, co.y) * k.smoothstep(0.25, 0.4, co.z) * (0.55 + 0.45 * k.smoothstep(0.3, -0.5, n.z))
    c = c.lerp(LILAC, max(low * 0.8, under * 0.85, tail * 0.75))
    blaze = k.smoothstep(0.07, 0.02, abs(co.x)) * k.smoothstep(0.5, 0.6, co.z) * k.smoothstep(-0.05, -0.3, co.y) * k.smoothstep(0.3, 0.7, n.z + 0.4)
    back = k.smoothstep(0.08, 0.03, abs(co.x)) * k.smoothstep(0.35, 0.42, co.z) * k.smoothstep(-0.05, 0.05, co.y) * k.smoothstep(0.25, 0.15, co.y)
    return tuple(c.lerp(FUR_BLAZE, max(blaze, back) * 0.8))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the cream face, chest and belly; G: the pink insides of the ears."""
    d = Vector((co.x / 0.16, (co.y - MUZZLE.y) / 0.12, (co.z - MUZZLE.z + 0.01) / 0.085)).length
    face = min(1.0, max(0.0, 0.5 + (1.0 - d) * 3.0)) * k.smoothstep(-0.1, -0.5, n.y)
    chest = k.smoothstep(-0.13, -0.19, co.y) * k.smoothstep(0.39, 0.34, co.z) * k.smoothstep(0.14, 0.2, co.z) * \
        k.smoothstep(0.13, 0.07, abs(co.x)) * k.smoothstep(-0.2, -0.55, n.y)
    p = Vector((abs(co.x), co.y, co.z))
    along = (p - EAR_BASE).dot((EAR_TIP - EAR_BASE).normalized()) / (EAR_TIP - EAR_BASE).length
    ear = k.smoothstep(0.1, 0.25, along) * k.smoothstep(0.92, 0.75, along) * k.smoothstep(-0.25, -0.6, n.y) * \
        k.smoothstep(0.06, 0.03, (p - EAR_BASE.lerp(EAR_TIP, max(0.0, min(1.0, along)))).length)
    brow = 0.0
    for sgn in (1, -1):
        brow = max(brow, k.smoothstep(0.06, 0.035, (co - Vector((0.09 * sgn, -0.29, 0.55))).length))
    return (max(face, chest, brow), ear, 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, CREAM, width=0.35)
    sh.region(1, EAR_PINK, width=0.3)
    # fluffy fur: soft streaks that stand out (stretched along z), strong in the normal map
    sh.noise(1.0, size=0.03, amount=0.45, stretch=(1.0, 1.0, 0.3), depth=0.0018)  # strands, as the card's painted fur
    sh.noise(1.0, size=0.012, amount=0.18, stretch=(1.0, 0.3, 1.0), depth=0.0008)
    sh.noise(1.0, size=0.18, amount=0.07)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    """Big dark shiny eyes, the pink nose, a small cat smile."""
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD, Vector((0.5 * s, -1.0, 0.18)), mats, s, size=(0.06, 0.068), lid_width=0.0045, sink=0.008)
    loc, nrm = k.surface(bvh, MUZZLE, Vector((0, -1.0, 0.5)))
    parts.append(k.part("Nose", k.ellipsoid(loc + nrm * 0.004, Vector((0.022, 0.016, 0.014)), (14, 7)), mats["M_Nose"], smooth=True, label="Nose"))
    m = {"label": "Mouth", "smooth": True}
    centre = MUZZLE + Vector((0, 0.02, -0.01))
    # a cat's "w" smile, one line curling up into each cheek (two lines meeting in the middle z-fight)
    smile = [Vector((0.55 * t, -1.0, -0.15 - 0.22 * math.sin(math.pi * abs(t)) + 0.25 * abs(t) ** 3)) for t in (-1 + i / 8 for i in range(17))]
    parts.append(k.part("Smile", k.tube(k.curve_on(bvh, centre, smile), 0.0035, 6), mats["M_Dark"], **m))
    line = k.curve_on(bvh, MUZZLE, [Vector((0, -1.0, 0.2)), Vector((0, -1.0, 0.0)), Vector((0, -1.0, -0.15))])
    parts.append(k.part("NoseLine", k.tube(line, 0.003, 6), mats["M_Dark"], **m))
    return parts


def build_bolts(body, mats: dict) -> list:
    """A big yellow lightning bolt out of each cheek, like whiskers, and a smaller one under it."""
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        root, nrm = k.surface(bvh, sx((0.12, -0.26, 0.41), s), Vector((s, -0.35, 0.0)))
        parts += st.bolt(root - nrm * 0.02, Vector((s, -0.15, 0.12)), Vector((0, 0, 1)), 0.2, 0.05, mats,
                         f"Whisker{s}", f"{k.side(s)} whisker bolt", "Whisker bolts", kinks=3, swing=0.7, seed=3 + s,
                         normal=Vector((0, -1, 0)))
        root, nrm = k.surface(bvh, sx((0.12, -0.27, 0.38), s), Vector((s, -0.4, -0.25)))
        parts += st.bolt(root - nrm * 0.015, Vector((s, -0.2, -0.22)), Vector((0, 0, 1)), 0.13, 0.034, mats,
                         f"WhiskerLow{s}", f"{k.side(s)} whisker bolt", "Whisker bolts", kinks=2, swing=0.6, seed=7 + s,
                         normal=Vector((0, -1, 0)))
    return parts


def build_crackles(body, mats: dict) -> dict:
    """Blue-white crackles of static on the fur: each arc leaves the skin and comes back to it, bowed
    out, so none floats; most ride the tail, which crackles most on the card."""
    bvh = k.body_bvh(body)
    out: dict = {"chest": [], "hips": [], "tail.3": [], "tail.4": [], "head": []}
    spots = [  # bone, from (inside, direction), to (inside, direction), bow (m)
        ("chest", ((0.0, -0.05, 0.3), (1, -0.3, 0.6)), ((0.0, -0.05, 0.3), (1, 0.2, -0.2)), 0.05),
        ("chest", ((0.0, -0.05, 0.3), (-1, -0.2, 0.4)), ((0.0, -0.05, 0.3), (-1, 0.3, -0.4)), 0.05),
        ("hips", ((0.0, 0.15, 0.28), (1, 0.4, 0.4)), ((0.0, 0.15, 0.28), (0.7, 0.2, -0.7)), 0.05),
        ("hips", ((0.0, 0.15, 0.28), (-0.5, 0.3, 1.0)), ((0.0, 0.15, 0.28), (-1, 0.5, 0.0)), 0.05),
        ("head", ((0.0, -0.16, 0.5), (0.4, 0.3, 1.0)), ((0.0, -0.16, 0.5), (-0.3, 0.6, 1.0)), 0.06),
        ("tail.3", (TAIL[3][0], (1, 0, 0.5)), (TAIL[3][0], (0.6, 0, -0.8)), 0.07),
        ("tail.3", (TAIL[3][0], (-1, 0.1, 0.4)), (TAIL[3][0], (-0.3, 0.8, 0.6)), 0.07),
        ("tail.4", (TAIL[4][0], (0.2, -0.3, 1.0)), (TAIL[4][0], (-0.7, -0.4, -0.2)), 0.07),  # both ends on the tip, the bone it rides
    ]
    for i, (bone, (a0, ad), (b0, bd), bow) in enumerate(spots):
        a, an = k.surface(bvh, Vector(a0), Vector(ad))
        b, bn = k.surface(bvh, Vector(b0), Vector(bd))
        pts = st.arc_points(a - an * 0.01, b - bn * 0.01, kinks=6, jitter=0.1, bulge=(an + bn).normalized() * bow, seed=i)
        out[bone].append(st.arc(pts, 0.008, mats["M_Arc"], f"Crackle{i}", "Static crackles"))
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.20, 0.29), (0, 0.03, 0.29), (0, -0.09, 0.32), (0, -0.13, 0.38), (0, -0.16, 0.45), (0, -0.38, 0.45)]
EARS = [(f"ear.{side}", tuple(sx(EAR_BASE, s)), tuple(sx(EAR_TIP, s)), "head") for s, side in ((1, "L"), (-1, "R"))]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, [p for p, _ in TAIL], EARS)
TAIL_BONES = k.tail_bones(SPECS)
GROUND = 0.04
FLOOR = 0.02


# ---- 5. clips (docs/art-style.md, Movement) ----------------------------------------------------
IDLE_FRAMES = 60  # 2 s


def idle_pose(t: float) -> tuple:
    """Breathing, a head tilt, an ear twitch now and then, and the bushy tail swishing slowly
    (each bone later than the one before)."""
    w = 2 * math.pi * t
    b = math.sin(w)
    tilt = 7.0 * math.sin(w + 0.3)
    twitch = max(0.0, math.sin(2 * w - 1.0)) ** 8
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.4), 0),
        "spine": (1.5 * b, 0, 0),
        "chest": (-2.0 * b, -1.0 * math.sin(w + 0.4), 0),
        "neck": (2.0 * math.sin(w + 0.8), 0, 3.0 * math.sin(w - 0.3)),
        "head": (-3.0 * math.sin(2 * w + 1.2), tilt, 4.0 * math.sin(w)),
        "ear.L": (0, 0, 14 * twitch), "ear.R": (0, 0, -6 * twitch),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (4.0 * math.sin(w - 0.5 * i), 0, 12 * math.sin(w - 0.7 * i))
    loc = {"hips": (0.004 * math.sin(w + 0.4), 0, -0.004 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc, {}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # frame, rotations, locations, scales
    (0, {}, {}, {}),
    # anticipation: a low crouch, chest down, rump up and wiggling, ears flat, tail low; the spine
    # arched up (curled down, the belly touches the ground)
    (6, {"hips": (-3, 0, -2), "spine": (-3, 0, 0), "chest": (12, 0, 0), "neck": (-12, 0, 0), "head": (-4, 0, 0),
         "ear.L": (-14, 0, 10), "ear.R": (-14, 0, -10), "tail.1": (12, 0, 0)},
     {"hips": (0, 0.012, -0.02)}, {}),
    (10, {"hips": (-3, 0, 2), "spine": (-3, 0, 0), "chest": (12, 0, 0), "neck": (-12, 0, 0), "head": (-4, 0, 0),
          "ear.L": (-14, 0, 10), "ear.R": (-14, 0, -10), "tail.1": (12, 0, 0)},
     {"hips": (0, 0.014, -0.024)}, {}),
    # the pounce: up and forward, front paws reaching
    (15, {"hips": (10, 0, 0), "chest": (-14, 0, 0), "neck": (-14, 0, 0), "head": (12, 0, 0),
          "upperarm.L": (-50, 0, 0), "upperarm.R": (-44, 0, 0), "forearm.L": (28, 0, 0), "forearm.R": (22, 0, 0),
          "thigh.L": (26, 0, 0), "thigh.R": (22, 0, 0), "shin.L": (10, 0, 0), "shin.R": (10, 0, 0),
          "ear.L": (20, 0, 0), "ear.R": (20, 0, 0)},
     {"hips": (0, -0.034, 0.075)}, {}),
    (17, {"hips": (5, 0, 0), "chest": (-4, 0, 0), "neck": (-10, 0, 0), "head": (6, 0, 0),
          "upperarm.L": (-28, 0, 0), "upperarm.R": (-24, 0, 0), "forearm.L": (14, 0, 0), "forearm.R": (10, 0, 0),
          "thigh.L": (-12, 0, 0), "thigh.R": (-12, 0, 0), "shin.L": (-22, 0, 0), "shin.R": (-22, 0, 0)},
     {"hips": (0, -0.055, 0.045)}, {}),
    # landing: squashing past rest
    (19, {"hips": (3, 0, 0), "chest": (7, 0, 0), "neck": (-4, 0, 0), "head": (-6, 0, 0),
          "upperarm.L": (-10, 0, 0), "upperarm.R": (-8, 0, 0), "thigh.L": (-6, 0, 0), "thigh.R": (-6, 0, 0)},
     {"hips": (0, -0.06, -0.005)}, {}),
    (22, {"hips": (1, 0, 0), "chest": (10, 0, 0), "neck": (-3, 0, 0), "head": (-5, 0, 0), "ear.L": (-10, 0, 0), "ear.R": (-10, 0, 0)},
     {"hips": (0, -0.06, -0.02)}, {}),  # deeper and the belly touches the ground
    (26, {"chest": (2, 0, 0), "neck": (-3, 0, 0), "head": (3, 0, 0)}, {"hips": (0, -0.06, -0.017)}, {}),
    # a little hop back
    (29, {"hips": (-2, 0, 0), "upperarm.L": (10, 0, 0), "upperarm.R": (10, 0, 0), "forearm.L": (-40, 0, 0),
          "forearm.R": (-40, 0, 0), "thigh.L": (15, 0, 0), "thigh.R": (15, 0, 0), "shin.L": (-45, 0, 0),
          "shin.R": (-45, 0, 0)},
     {"hips": (0, -0.028, 0.05)}, {}),
    (31, {"hips": (-1, 0, 0), "upperarm.L": (-5, 0, 0), "upperarm.R": (-5, 0, 0)}, {"hips": (0, -0.005, 0.02)}, {}),
    (33, {"chest": (3, 0, 0), "head": (-3, 0, 0)}, {"hips": (0, 0.0, -0.016)}, {}),
    (39, {"chest": (-1, 0, 0), "head": (1, 0, 0)}, {"hips": (0, 0.0, 0.005)}, {}),
    (45, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.1": (2.0, -1.2, 0.0), "tail.2": (3.5, -1.0, 0.0), "tail.3": (5.0, -0.9, 0.0), "tail.4": (6.5, -0.8, 0.0)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


HIT_FRAMES = 21
HIT_KEYS = [  # struck from the front: recoils, the fur puffing up (chest and tail swell), ears flat
    (0, {}, {}, {}),
    (3, {"hips": (-3, 0, 0), "chest": (-6, 0, 4), "neck": (-14, 0, 6), "head": (-14, 0, -8), "ear.L": (-20, 0, 15), "ear.R": (-20, 0, -15)},
     {"hips": (0, 0.03, -0.03)}, {"chest": 1.06, "tail.2": 1.12}),
    (8, {"hips": (-3, 0, 0), "chest": (-5, 0, 2), "neck": (-6, 0, 2), "head": (-4, 0, -3), "ear.L": (-8, 0, 6), "ear.R": (-8, 0, -6)},
     {"hips": (0, 0.025, -0.025)}, {"chest": 1.03, "tail.2": 1.06}),
    (13, {"chest": (2, 0, 0), "neck": (3, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.005, 0)}, {}),
    (21, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


WALK_FRAMES = 20


def walk_pose(t: float) -> tuple:
    """A quick light kitten trot on the spot, the tail held up and swaying."""
    rot, loc, scale = k.quad_walk(t, swing=22, fold=34, bob=0.01, sink=0.012, tail=TAIL_BONES, tail_swing=10, roll=3)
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
    body = k.soft_body("Sparkit", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.35, top=0.1)  # less crease shade: dark creases in the tail read as eyes
    face = build_face(body, mats)
    bolts = build_bolts(body, mats)
    crackles = build_crackles(body, mats)
    rig = k.build_rig("Sparkit", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {**crackles, "head": face + bolts + crackles["head"]})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + bolts + [p for ps in crackles.values() for p in ps])


main()
