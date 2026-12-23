"""Builds Frostfang (the ice-armoured wolf, Frostnip's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_frostfang.py -- \
      --out assets/titans/frostfang.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the water parts in water_kit.py; the recipe is docs/titan-bar.md.

From the card: a snarling wolf in a low, ready stance, deep blue fur with spiky tufts, white on its
muzzle, chest ruff, belly, lower legs and tail tip; tall pointed ears; angry glowing ice-blue eyes
under heavy white brows; the jaw wide open (upper muzzle and lower jaw apart, a dark mouth between)
with a few big icy fangs; armour of cut ice plates on its shoulders, forearms and hind shins, with
ice spikes on the shoulders; icy claws; a big fluffy tail curling up. About 1.18 m to the ear tips
(Frostnip, its first stage, is 0.66 m); front faces -Y. Its frost breath on the card is left out (a
cloud in front of the mouth would hang there in every move).

Moves with weight, sampled on every frame, paws held where they stand: `idle` (2.5 s: a growling
breath, the head low and swaying, the tail swishing), `attack` (1.4 s: it crouches back, lunges with
a snapping bite, lands past rest and settles), `hit` (0.7 s: the head snaps away, the weight rocks
back) and `walk` (0.8 s: a prowling trot on the spot).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import water_kit as w  # noqa: E402

TITAN_ID = "frostfang"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.04, 0.55, 1.0), 0.3, 0.0, 0.6),  # glowing ice blue (stronger glow turns white)
    "M_Pupil": ((0.02, 0.1, 0.3), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.01, 0.015, 0.05), 0.6, 0.0, 0.0),
    "M_Nose": ((0.01, 0.012, 0.02), 0.3, 0.0, 0.0),
    "M_Tooth": ((0.75, 0.92, 1.0), 0.25, 0.0, 0.1),
    "M_Ice": ((0.12, 0.5, 1.0), 0.15, 0.0, 0.1),  # deep: the toon light turns pale ice white
    "M_IceDeep": ((0.04, 0.28, 0.85), 0.15, 0.0, 0.05),
}
FUR = Vector((0.02, 0.17, 0.72))  # deeper than the card: the game's light lifts it back to its blue
FUR_BACK = Vector((0.01, 0.07, 0.42))
WHITE = (0.55, 0.75, 1.0)  # a cool white: the warm sun turns a neutral one cream
MOUTH_DARK = (0.12, 0.01, 0.03)
EAR_IN = (0.05, 0.06, 0.25)

HEAD = Vector((0.0, -0.45, 0.84))
MUZZLE = Vector((0.0, -0.68, 0.81))  # the upper muzzle
JAW = Vector((0.0, -0.635, 0.6))  # the lower jaw, hanging open: its tip under the muzzle's, a gap between
GAPE_AIR = 0.705  # a height in the open gap between the muzzle and the jaw (the teeth are cast from it)
MOUTH = Vector((0.0, -0.62, 0.71))  # inside the open mouth
FRONT = [(0.13, -0.25, 0.5), (0.14, -0.21, 0.29), (0.13, -0.27, 0.1), (0.13, -0.36, 0.02)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.14, 0.2, 0.5), (0.15, 0.27, 0.3), (0.14, 0.3, 0.12), (0.14, 0.22, 0.02)]  # hip, knee, hock, toe
TAIL = [((0.0, 0.34, 0.6), 0.08), ((0.0, 0.46, 0.7), 0.11), ((0.0, 0.53, 0.83), 0.11), ((0.0, 0.53, 0.95), 0.085),
        ((0.0, 0.48, 1.03), 0.04)]
PAWS = [(0.13, -0.31, 0.05), (0.14, 0.26, 0.05)]  # front and hind paw centres (+X)
EAR_PATH = [((0.1, -0.41, 0.95), 0.07), ((0.135, -0.39, 1.07), 0.042), ((0.15, -0.38, 1.18), 0.012)]  # root to tip (+X)
TRI_BUDGET_BODY = 9800
VOXEL = 0.008
RELAX = 12


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def tufts() -> list:
    """Spiky fur tufts: (root, direction, length, radius) on the +X side (mirrored) and the middle."""
    return [((0.15, -0.5, 0.78), (1.0, 0.3, -0.25), 0.11, 0.045), ((0.15, -0.44, 0.72), (0.9, 0.5, -0.6), 0.1, 0.04),
            ((0.0, -0.36, 0.9), (0.0, 0.7, 0.8), 0.1, 0.045), ((0.0, -0.24, 0.78), (0.0, 0.6, 0.9), 0.12, 0.05),
            ((0.1, -0.28, 0.74), (0.6, 0.5, 0.7), 0.11, 0.045), ((0.0, -0.1, 0.72), (0.0, 0.5, 1.0), 0.09, 0.045),
            ((0.17, -0.47, 0.88), (1.0, 0.4, 0.3), 0.1, 0.04)] + tail_tufts()


def tail_tufts() -> list:
    """The bushy tail: tufts out to the sides and back along it, standing out of the tail's skin."""
    out = []
    for (a, r), (b, _) in zip(TAIL[1:-1], TAIL[2:]):
        a, b = Vector(a), Vector(b)
        along = (b - a).normalized()
        back = Vector((0, 1, 0)) - along * along.y
        for d in (Vector((1, 0, 0)), back.normalized()):  # out to the +X side (mirrored later), and straight back (on x=0: not mirrored)
            root = a + d * r * 0.6
            out.append((tuple(root), tuple((d + along * 0.7).normalized()), r * 1.1, r * 0.45))
    return out


def tuft_blobs(root, d, length: float, r: float) -> list:
    d = Vector(d).normalized()
    root = Vector(root)
    return k.path_chain([(tuple(root), r), (tuple(root + d * length * 0.55), r * 0.6), (tuple(root + d * length), r * 0.18)], steps=3)


def body_blobs() -> list:
    paw = (0.085, 0.11, 0.055)
    blobs: list = k.labelled("Chest", [((0, -0.2, 0.57), (0.25, 0.24, 0.26))])  # a massive chest and shoulders
    blobs += [((0, 0.0, 0.55), (0.2, 0.22, 0.19))]  # torso
    blobs += k.labelled("Rump", [((0, 0.2, 0.54), (0.18, 0.16, 0.18))])
    blobs += k.labelled("Ruff", [((0, -0.36, 0.63), (0.2, 0.14, 0.21))])  # the white chest ruff
    blobs += k.labelled("Head", [(tuple(HEAD), (0.23, 0.2, 0.19))])
    blobs += k.labelled("Head", [((0, -0.43, 0.94), (0.14, 0.11, 0.07))])  # crown
    blobs += k.labelled("Brow", [((0, -0.58, 0.895), (0.16, 0.075, 0.05))])  # the heavy brow jutting over the eyes
    blobs += k.labelled("Muzzle", [(tuple(MUZZLE), (0.1, 0.15, 0.065))])
    blobs += k.labelled("Jaw", [(tuple(JAW), (0.092, 0.165, 0.04), (-18, 0, 0))])
    blobs += k.labelled("Mouth", [(tuple(MOUTH + Vector((0, 0.06, 0))), (0.085, 0.09, 0.07))])
    blobs += k.labelled("Neck", k.chain((0, -0.28, 0.66), (0, -0.4, 0.78), 0.15, 0.14, 3))
    for part, group, spec in [("Fur tufts", "Fur tufts", t) for t in tufts()]:
        root, d, length, r = spec
        for s in ((1, -1) if root[0] else (1,)):
            blobs += k.labelled(part, tuft_blobs(sx(root, s), sx(d, s), length, r), group)
    for s in (1, -1):
        front, back, paws = f"{k.side(s)} front leg", f"{k.side(s)} back leg", "Paws"
        blobs += k.labelled(f"{k.side(s)} cheek", [(tuple(sx((0.12, -0.52, 0.79), s)), (0.075, 0.075, 0.07))], "Cheeks")
        blobs += k.labelled(f"{k.side(s)} ear", [(c, (h[0] * 1.0, h[1] * 0.45, h[2])) for c, h in
                                                 k.path_chain([(tuple(sx(p, s)), r) for p, r in EAR_PATH], steps=3)], "Ears")
        blobs += k.labelled(back, [(tuple(sx(HIND[0], s) + Vector((0, 0.02, -0.04))), (0.12, 0.15, 0.17))], "Legs")  # thigh
        blobs += k.labelled(front, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.12, 0.09, 3), "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.09, 0.078, 2), "Legs")
        blobs += k.labelled(back, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.09, 0.07, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} front paw", [(tuple(sx(PAWS[0], s)), paw)], paws)
        blobs += k.labelled(f"{k.side(s)} back paw", [(tuple(sx(PAWS[1], s)), paw)], paws)
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=4))
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(FUR.lerp(FUR_BACK, k.smoothstep(0.2, 0.9, n.z) * k.smoothstep(0.55, 0.7, co.z) * 0.7))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the white fur (muzzle and jaw, brows, chest ruff, belly, lower legs, tail tip); G: the open
    mouth; B: the inside of the ears."""
    p = Vector((abs(co.x), co.y, co.z))
    muzzle = k.smoothstep(-0.58, -0.64, co.y) * k.smoothstep(0.87, 0.83, co.z)
    jaw = k.smoothstep(0.7, 0.67, co.z) * k.smoothstep(-0.5, -0.56, co.y)
    brow = k.smoothstep(0.05, 0.02, (p - Vector((0.07, -0.6, 0.9))).length - 0.03)
    ruff = k.smoothstep(-0.3, -0.38, co.y) * k.smoothstep(0.82, 0.74, co.z) * k.smoothstep(0.17, 0.11, abs(co.x)) * \
        k.smoothstep(0.0, -0.4, n.y)
    belly = k.smoothstep(0.42, 0.38, co.z) * k.smoothstep(0.13, 0.08, abs(co.x)) * k.smoothstep(-0.2, -0.7, n.z)
    legs = k.smoothstep(0.24, 0.18, co.z)
    tip = k.smoothstep(0.16, 0.12, (co - Vector(TAIL[-1][0])).length)
    rel = co - MOUTH
    mouth = k.smoothstep(1.2, 0.9, Vector((rel.x / 0.09, (rel.y - 0.03) / 0.13, (rel.z + 0.01) / 0.06)).length)  # palate to jaw floor
    ear = k.smoothstep(0.98, 1.0, co.z) * k.smoothstep(-0.2, -0.6, n.y) * k.smoothstep(0.05, 0.08, abs(co.x))
    return (max(muzzle, jaw, brow, ruff, belly, legs, tip) * (1.0 - mouth), mouth, ear)


def shade(sh: k.Shader) -> None:
    sh.region(0, WHITE, width=0.3)
    sh.region(1, MOUTH_DARK, width=0.2)
    sh.region(2, EAR_IN, width=0.3)
    sh.noise(1.0, size=0.035, amount=0.12, stretch=(1.0, 1.0, 0.3), depth=0.0008)  # fur streaks
    sh.noise(1.0, size=0.2, amount=0.06)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    """Angry glowing eyes under the brow, the nose, and big icy fangs in the open jaw."""
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD + Vector((0, 0, 0.03)), Vector((0.5 * s, -1.0, 0.02)), mats, s,
                               size=(0.062, 0.034), lid_width=0.009, sink=0.008, slant=28.0)
    loc, nrm = k.surface(bvh, MUZZLE + Vector((0, -0.05, 0.02)), Vector((0, -1.0, 0.35)))
    parts.append(k.part("Nose", k.ellipsoid(loc + nrm * 0.004, Vector((0.038, 0.028, 0.026)), (14, 7)), mats["M_Nose"], smooth=True, label="Nose"))
    m = {"label": "Teeth", "smooth": False}
    for s in (1, -1):  # big canines at the front corners, smaller teeth behind them, top and bottom,
        # each cast from the air of the open gape: up onto the muzzle, down onto the jaw
        for i, (y, length, r) in enumerate(((-0.785, 0.085, 0.028), (-0.74, 0.06, 0.022), (-0.7, 0.05, 0.02))):
            top, _ = w.gape_surface(bvh, Vector((0.055 * s, y, GAPE_AIR)), Vector((0, 0, 1)))
            parts.append(k.part(f"TopTooth{s}_{i}", k.fang(top + Vector((0, 0, 0.01)), Vector((0, -0.12, -1)), Vector((0, 1, 0)), length, r, 0.8),
                                mats["M_Tooth"], **m))
        for i, (y, length, r) in enumerate(((-0.74, 0.065, 0.025), (-0.705, 0.05, 0.02), (-0.67, 0.045, 0.018))):
            bottom, _ = w.gape_surface(bvh, Vector((0.05 * s, y, GAPE_AIR)), Vector((0, 0, -1)))
            parts.append(k.part(f"BottomTooth{s}_{i}", k.fang(bottom - Vector((0, 0, 0.01)), Vector((0, -0.1, 1)), Vector((0, 1, 0)), length, r, 0.8),
                                mats["M_Tooth"], **m))
    return parts


def build_armour(body, mats: dict) -> dict:
    """Cut ice plates on the shoulders (with spikes), round the forearms and down the hind shins;
    icy claws. Each rides its bone."""
    bvh = k.body_bvh(body)
    out: dict = {}
    for s, side in ((1, "L"), (-1, "R")):
        m = {"label": f"{k.side(s)} armour", "group": "Ice armour"}
        shoulder = sx((0.08, -0.2, 0.57), s)
        sh = [w.ice_plate(bvh, shoulder, Vector((1.0 * s, -0.1, 0.45)), (0.17, 0.19, 0.05)),
              w.ice_plate(bvh, shoulder, Vector((0.85 * s, -0.7, -0.1)), (0.13, 0.15, 0.045)),
              w.ice_plate(bvh, shoulder, Vector((0.9 * s, 0.4, -0.2)), (0.12, 0.13, 0.04))]
        spikes = []
        for d, length, r in (((0.6, 0.0, 1.0), 0.15, 0.035), ((0.75, 0.45, 0.8), 0.12, 0.03)):
            root, nrm = k.surface(bvh, shoulder, sx(d, s))  # rooted in the skin under the plates, never floating
            spikes.append(w.ice_shard(root - nrm * 0.03, sx(d, s), length + 0.03, r))
        fa = [w.ice_plate(bvh, sx(FRONT[1], s).lerp(sx(FRONT[2], s), t), Vector((d[0] * s, d[1], d[2])), (0.085, 0.1, 0.03))
              for t, d in ((0.35, (1.0, -0.3, 0.0)), (0.4, (-0.1, -1.0, 0.0)), (0.45, (-1.0, -0.2, 0.0)), (0.35, (0.3, 1.0, 0.0)))]
        sn = [w.ice_plate(bvh, sx(HIND[1], s).lerp(sx(HIND[2], s), 0.45), Vector((d[0] * s, d[1], d[2])), (0.075, 0.095, 0.03))
              for d in ((1.0, 0.2, 0.0), (0.2, 1.0, 0.0), (-1.0, 0.2, 0.0))]
        claws = []
        for paw, at in ((f"frontpaw.{side}", PAWS[0]), (f"hindpaw.{side}", PAWS[1])):
            for j, dx in enumerate((-0.45, 0.0, 0.45)):  # out of the paw's front, fanned across it
                root, nrm = k.surface(bvh, sx(at, s), sx((dx, -1.0, -0.3), s))
                claws.append((paw, k.part(f"Claw{side}{paw[0]}{j}", k.claw(root - nrm * 0.008, sx((dx * 0.3, -1, -0.12), s), 0.045, 0.012, curl=0.4, rings=4),
                                          mats["M_Ice"], label=f"{k.side(s)} claws", group="Claws")))
        out[f"upperarm.{side}"] = [k.part(f"Shoulder{side}{i}", b, mats["M_Ice"], **m) for i, b in enumerate(sh)] + \
            [k.part(f"Spike{side}{i}", b, mats["M_IceDeep"], **m) for i, b in enumerate(spikes)]
        out[f"forearm.{side}"] = [k.part(f"Bracer{side}{i}", b, mats["M_Ice"], **m) for i, b in enumerate(fa)]
        out[f"shin.{side}"] = [k.part(f"Greave{side}{i}", b, mats["M_Ice"], **m) for i, b in enumerate(sn)]
        for bone, ob in claws:
            out.setdefault(bone, []).append(ob)
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.24, 0.56), (0, 0.03, 0.56), (0, -0.2, 0.6), (0, -0.3, 0.7), (0, -0.42, 0.8), (0, -0.8, 0.78)]
EARS = [(f"ear.{side}", tuple(sx(EAR_PATH[0][0], s)), tuple(sx(EAR_PATH[-1][0], s)), "head") for s, side in ((1, "L"), (-1, "R"))]
JAW_BONE = [("jaw", (0, -0.5, 0.72), (0, -0.74, 0.64), "head")]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, [p for p, _ in TAIL], EARS + JAW_BONE)
TAIL_BONES = k.tail_bones(SPECS)
GROUND = 0.04
FLOOR = 0.02


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 75


def idle_pose(t: float) -> tuple:
    """A growling breath, the head low and swaying, the jaw working, the tail swishing."""
    wv = 2 * math.pi * t
    b = math.sin(wv)
    rot = {
        "hips": (0, 1.5 * math.sin(wv + 0.4), 0),
        "spine": (1.5 * b, 0, 0),
        "chest": (-2.0 * b, -1.0 * math.sin(wv + 0.4), 0),
        "neck": (2.0 * math.sin(wv + 0.8), 0, 4.0 * math.sin(wv - 0.3)),
        "head": (-2.0 * math.sin(2 * wv + 1.2), 4.0 * math.sin(wv + 0.3), 5.0 * math.sin(wv)),
        "jaw": (4.0 * math.sin(2 * wv), 0, 0),
        "ear.L": (4 * math.sin(2 * wv - 0.5), 0, 0), "ear.R": (4 * math.sin(2 * wv - 0.7), 0, 0),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (3.0 * math.sin(wv - 0.5 * i), 0, 12 * math.sin(wv - 0.6 * i))
    loc = {"hips": (0.004 * math.sin(wv + 0.4), 0, -0.006 * (1 - math.cos(2 * wv)) / 2)}
    return rot, loc, {}


ATTACK_FRAMES = 42
ATTACK_KEYS = [  # crouch back, lunge with a snapping bite, land past rest, settle
    (0, {}, {}, {}),
    (10, {"hips": (4, 0, 0), "spine": (3, 0, 0), "chest": (6, 0, 0), "neck": (-10, 0, 0), "head": (-6, 0, 0), "jaw": (12, 0, 0),
          "ear.L": (-15, 0, 0), "ear.R": (-15, 0, 0)},
     {"hips": (0, 0.02, -0.035)}, {}),
    (15, {"hips": (-4, 0, 0), "chest": (-8, 0, 0), "neck": (14, 0, 0), "head": (8, 0, 0), "jaw": (20, 0, 0),
          "upperarm.L": (-20, 0, 0), "upperarm.R": (-16, 0, 0), "ear.L": (-25, 0, 0), "ear.R": (-25, 0, 0)},
     {"hips": (0, -0.022, -0.012)}, {}),
    (18, {"hips": (-2, 0, 0), "chest": (-4, 0, 0), "neck": (16, 0, 0), "head": (12, 0, 0), "jaw": (-8, 0, 0),
          "upperarm.L": (-14, 0, 0), "upperarm.R": (-12, 0, 0), "ear.L": (-20, 0, 0), "ear.R": (-20, 0, 0)},
     {"hips": (0, -0.028, -0.022)}, {}),
    (23, {"chest": (5, 0, 0), "neck": (4, 0, 0), "head": (-4, 0, 0), "jaw": (4, 0, 0)}, {"hips": (0, -0.018, -0.028)}, {}),
    (31, {"chest": (-1, 0, 0), "neck": (-1, 0, 0), "head": (1, 0, 0)}, {"hips": (0, -0.005, -0.008)}, {}),
    (42, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.1": (2.0, -1.4, 0.0), "tail.2": (3.5, -1.2, 0.0), "tail.3": (5.0, -1.0, 0.0), "tail.4": (6.5, -0.8, 0.0)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


HIT_FRAMES = 21
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"chest": (1, 0, 3), "neck": (-14, 0, 8), "head": (-14, 0, -10), "jaw": (10, 0, 0), "ear.L": (28, 0, 0), "ear.R": (28, 0, 0)},
     {"hips": (0, 0.012, -0.02)}, {}),
    (8, {"chest": (1, 0, 1), "neck": (-6, 0, 3), "head": (-4, 0, -3), "ear.L": (-8, 0, 0), "ear.R": (-8, 0, 0)}, {"hips": (0, 0.008, -0.015)}, {}),
    (13, {"neck": (3, 0, 0), "head": (2, 0, 0), "ear.L": (4, 0, 0), "ear.R": (4, 0, 0)}, {"hips": (0, 0.002, 0)}, {}),
    (21, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


WALK_FRAMES = 24


def walk_pose(t: float) -> tuple:
    """A prowling trot on the spot, the head held low and steady."""
    rot, loc, scale = k.quad_walk(t, swing=20, fold=32, bob=0.012, sink=0.014, tail=TAIL_BONES, tail_swing=12, roll=3)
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
    body = k.soft_body("Frostfang", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.75, ao=0.5, top=0.08)
    face = build_face(body, mats)
    armour = build_armour(body, mats)
    rig = k.build_rig("Frostfang", SPECS)
    k.skin_body(body, rig)
    teeth = [p for p in face if "Tooth" in p.name and "Bottom" in p.name]
    head = [p for p in face if p not in teeth]
    k.attach_parts(body, {"head": head, "jaw": teeth, **armour})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + [p for ps in armour.values() for p in ps])


main()
