"""Builds Tsunamaw (the huge whale sea monster, Splashfin's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_tsunamaw.py -- \
      --out assets/titans/tsunamaw.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the water parts in water_kit.py; the recipe is docs/titan-bar.md.

From the card: a huge whale monster rising out of a breaking wave, teal blue on top with dark
spots, a green lower jaw, throat and belly, a giant mouth open wide (a dark red inside, a pink
tongue and a row of big white triangle teeth top and bottom), a small fierce eye above the
corner of the mouth, tan barnacles along its back and head, side flippers, a fin on its back and
a tail fluke rising behind. It stands in a ring of wave (one wavy sheet of water with white foam
at its foot and along its breaking crests, as Driplet's splash) that hides where its body meets
the ground. About 2.63 m tall (Splashfin, its stage before, is 1.76 m); front faces -Y.

Moves with weight, sampled on every frame; the wave ring and the body's foot inside it stay
still (a bone of their own and an unmoving `hips`), so nothing goes under the ground: `idle`
(3 s: a slow heave, the jaw working, the flippers paddling, the tail swaying), `attack` (1.8 s:
it rears back with the jaw gaping, then lunges down in a great bite and slams shut), `hit` (0.8 s:
knocked back, the head rocking) and `walk` (1.2 s: surging forward through the water).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import water_kit as w  # noqa: E402

TITAN_ID = "tsunamaw"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.02, 0.02, 0.03), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.0, 0.0, 0.0), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.005, 0.02, 0.03), 0.6, 0.0, 0.0),
    "M_Tooth": ((0.95, 0.92, 0.8), 0.4, 0.0, 0.1),
    "M_Barnacle": ((0.55, 0.42, 0.26), 0.8, 0.0, 0.0),
    "M_Fin": ((0.02, 0.2, 0.28), 0.6, 0.0, 0.0),
    **w.WATER_PALETTE,
    "M_Water": ((0.0, 0.3, 0.5), 0.2, 0.0, 0.0),  # the card's teal sea
}
TEAL = Vector((0.01, 0.16, 0.24))  # deep: the game's light lifts it to the card's teal blue
TEAL_TOP = Vector((0.02, 0.24, 0.3))
GREEN = (0.08, 0.3, 0.035)
MOUTH_RED = (0.1, 0.012, 0.01)
TONGUE = (0.7, 0.16, 0.12)
SPOT = (0.004, 0.05, 0.09)

HEAD = Vector((0.0, -0.74, 2.2))  # the upper head, its snout tipped up
HEAD_HALF = (0.44, 0.68, 0.34)
JAW = Vector((0.0, -0.68, 1.3))  # the lower jaw, hanging open
JAW_HALF = (0.46, 0.64, 0.17)
THROAT = Vector((0.0, -0.3, 1.72))  # the back of the open mouth
TONGUE_AT = Vector((0.0, -0.64, 1.46))
EYE_AT = Vector((0.0, -0.62, 2.16))
FLIPPER = [(0.4, -0.15, 1.1), (0.64, -0.28, 1.0), (0.88, -0.38, 0.88)]  # root, middle, tip (+X)
TAIL = [((0.0, 0.5, 0.5), 0.26), ((0.0, 0.8, 0.78), 0.17), ((0.0, 0.95, 1.12), 0.11), ((0.0, 1.0, 1.42), 0.065)]
WAVE_CENTRE = Vector((0.0, 0.1, 0.32))
TRI_BUDGET_BODY = 8000
VOXEL = 0.014
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Body", [((0, 0.12, 0.42), (0.6, 0.62, 0.42)), ((0, 0.08, 0.95), (0.55, 0.52, 0.48))])
    blobs += k.labelled("Chest", [((0, 0.02, 1.4), (0.48, 0.44, 0.38))])
    blobs += k.labelled("Neck", [((0, -0.1, 1.82), (0.42, 0.36, 0.3))])
    blobs += k.labelled("Head", [(tuple(HEAD), HEAD_HALF, (16, 0, 0)), ((0, -0.35, 2.1), (0.42, 0.4, 0.3))])
    blobs += k.labelled("Jaw", [(tuple(JAW), JAW_HALF, (-24, 0, 0))])
    blobs += k.labelled("Mouth", [(tuple(THROAT), (0.38, 0.3, 0.3))])
    blobs += k.labelled("Mouth", [(tuple(TONGUE_AT), (0.2, 0.3, 0.06), (-14, 0, 0))])
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=3))
    for s in (1, -1):
        side = k.side(s)
        f0, f1, f2 = (sx(p, s) for p in FLIPPER)
        blobs += k.labelled(f"{side} flipper", [(tuple(f0.lerp(f1, t)), (0.18 - 0.03 * t, 0.17 - 0.03 * t, 0.075 - 0.02 * t), (0, 25 * s, 0))
                                                for t in (0.0, 0.33, 0.66, 1.0)] +
                            [(tuple(f1.lerp(f2, t)), (0.15 - 0.05 * t, 0.14 - 0.05 * t, 0.055 - 0.018 * t), (0, 32 * s, 0))
                             for t in (0.33, 0.66, 1.0)], "Flippers")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(TEAL.lerp(TEAL_TOP, k.smoothstep(0.2, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the green lower jaw, throat and belly; G: the dark red inside of the mouth (palate, throat,
    jaw floor); B: the pink tongue."""
    jaw_line = 1.56 + (co.y + 0.7) * 0.4  # the lip line, rising towards the back
    belly = k.smoothstep(-0.2, -0.5, n.y) * k.smoothstep(0.42, 0.3, abs(co.x)) * k.smoothstep(0.35, 0.5, co.z) * k.smoothstep(1.45, 1.35, co.z)
    jaw = k.smoothstep(jaw_line + 0.02, jaw_line - 0.04, co.z) * k.smoothstep(-0.25, -0.4, co.y) * k.smoothstep(0.95, 1.05, co.z)
    gape = Vector((0.0, co.y - 0.18, 1.74)) - co  # skin facing into the open mouth (palate, throat, jaw floor)
    into = gape.normalized().dot(n) if gape.length > 1e-4 else 0.0
    box = k.smoothstep(0.44, 0.36, abs(co.x)) * k.smoothstep(1.12, 1.2, co.z) * k.smoothstep(2.12, 2.04, co.z) * k.smoothstep(-1.36, -1.26, co.y)
    mouth = box * k.smoothstep(0.15, 0.4, into)
    rel = co - TONGUE_AT
    tongue = k.smoothstep(1.15, 0.95, Vector((rel.x / 0.2, rel.y / 0.3, (rel.z - 0.03) / 0.06)).length)
    return (max(belly, jaw) * (1.0 - mouth), mouth, tongue)


def shade(sh: k.Shader) -> None:
    sh.region(0, GREEN, width=0.25)
    sh.region(1, MOUTH_RED, width=0.2)
    sh.region(2, TONGUE, width=0.2)
    blue = sh.math("MULTIPLY", sh.math("SUBTRACT", 1.0, sh.edge(0)), sh.math("SUBTRACT", 1.0, sh.edge(1)))
    sh.spots(blue, size=0.22, radius=0.17, colour=SPOT, seed_scale=(1.0, 0.8, 1.2))
    sh.noise(1.0, size=0.2, amount=0.06)
    sh.noise(1.0, size=0.03, amount=0.03, depth=0.0006)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> dict:
    """A small fierce eye above each corner of the mouth, big triangle teeth round the upper and
    lower lips (few and big: a row of thin ones reads as a grille)."""
    bvh = k.body_bvh(body)
    head, jaw = [], []
    for s in (1, -1):
        head += k.cartoon_eye(bvh, EYE_AT, Vector((0.75 * s, -0.65, 0.15)), mats, s, size=(0.075, 0.085),
                              lid_width=0.014, sink=0.012, slant=14.0)
    m = {"label": "Teeth", "smooth": False}
    for s in (1, -1):
        for i, phi in enumerate((8, 24, 40, 56, 72)):  # upper row: from the front round to the corner
            a = math.radians(phi)
            x, y = 0.4 * math.sin(a) * s, -0.74 - 0.56 * math.cos(a)
            top, _ = k.surface(bvh, Vector((x, y, 2.2)), Vector((0, 0, -1)))
            length = 0.18 - 0.018 * i
            head.append(k.part(f"TopTooth{s}_{i}", k.fang(top + Vector((0, 0, 0.02)), Vector((0, -0.1, -1)), Vector((math.cos(a), math.sin(a) * s, 0)),
                                                         length, 0.05 - 0.003 * i, 0.7), mats["M_Tooth"], **m))
        for i, phi in enumerate((16, 32, 48, 64)):  # lower row, between the upper teeth
            a = math.radians(phi)
            x, y = 0.36 * math.sin(a) * s, -0.7 - 0.52 * math.cos(a)
            bottom, _ = w.gape_surface(bvh, Vector((x, y, 1.72)), Vector((0, 0, -1)))  # down from the gape onto the jaw
            length = 0.16 - 0.015 * i
            jaw.append(k.part(f"BottomTooth{s}_{i}", k.fang(bottom - Vector((0, 0, 0.02)), Vector((0, -0.1, 1)), Vector((math.cos(a), math.sin(a) * s, 0)),
                                                          length, 0.05 - 0.004 * i, 0.7), mats["M_Tooth"], **m))
    return {"head": head, "jaw": jaw}


BARNACLES = [  # (bone, a point inside, outwards, size): along the back ridge and on the head
    ("head", (0.0, -0.5, 2.1), (0.15, 0.2, 1.0), 0.09), ("head", (0.0, -0.8, 2.1), (-0.25, -0.1, 1.0), 0.075),
    ("head", (0.0, -1.0, 2.1), (0.3, -0.3, 1.0), 0.065), ("head", (0.0, -0.3, 2.05), (-0.35, 0.5, 1.0), 0.08),
    ("chest", (0.0, 0.0, 1.5), (0.3, 0.9, 0.6), 0.09), ("chest", (0.0, 0.0, 1.5), (-0.4, 0.9, 0.5), 0.075),
    ("spine", (0.0, 0.1, 1.0), (0.2, 1.0, 0.3), 0.09), ("spine", (0.0, 0.1, 1.0), (-0.5, 0.9, 0.1), 0.075),
    ("spine", (0.0, 0.1, 1.0), (0.75, 0.6, 0.2), 0.065), ("chest", (0.0, 0.0, 1.5), (0.8, 0.2, 0.5), 0.065),
]


def build_back(body, mats: dict) -> dict:
    """Tan barnacles on the back and head, the back fin, the tail fluke and the wave ring."""
    bvh = k.body_bvh(body)
    out: dict = {}
    for i, (bone, inside, d, size) in enumerate(BARNACLES):
        loc, nrm = k.surface(bvh, Vector(inside), Vector(d))
        rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
        bm = k.ellipsoid(loc + nrm * size * 0.15, Vector((size, size * 0.9, size * 0.55)), (9, 5), rot)
        out.setdefault(bone, []).append(k.part(f"Barnacle{i}", bm, mats["M_Barnacle"], label="Barnacles", smooth=False))
    x = Vector((1, 0, 0))
    out.setdefault("spine", []).append(k.fin((0, 0.48, 1.1), [(0, 0.74, 1.36), (0, 0.78, 1.24)], (0, 0.62, 0.94), x, mats["M_Fin"],
                                             "BackFin", "Back fin", thickness=0.05))
    tip = Vector(TAIL[-1][0])
    out["tail.3"] = [k.fin(tip + Vector((0, -0.04, -0.02)), [tip + Vector((0.55, 0.22, 0.3)), tip + Vector((0.15, 0.1, 0.08))],
                           tip + Vector((0.0, 0.1, 0.12)), Vector((0, 1, -0.3)), mats["M_Fin"], "FlukeL", "Tail fluke", "Tail", thickness=0.05),
                     k.fin(tip + Vector((0, -0.04, -0.02)), [tip + Vector((0.0, 0.1, 0.12)), tip + Vector((-0.15, 0.1, 0.08))],
                           tip + Vector((-0.55, 0.22, 0.3)), Vector((0, 1, -0.3)), mats["M_Fin"], "FlukeR", "Tail fluke", "Tail", thickness=0.05)]
    out["wave"] = w.splash_sheet(bvh, WAVE_CENTRE, mats, height=0.34, tilt=18, flare=0.5, lean=0.38, curl=0.25, thickness=0.12,
                                 bulk=0.65, sink=0.05, foam_base=0.16, foam_edge=0.16, froth=0.3, drop_size=0.45, sparkle_size=0.03,
                                 samples=64, rows=7, label="Wave", tongues=[(-15, 0.2, 40), (58, 0.5, 46), (-70, 0.46, 46),
                                                                             (128, 0.36, 42), (-140, 0.4, 42), (20, 0.22, 30)],
                                 sparkles=())
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPECS = [
    ("root", (0, 0, 0), (0, 0.25, 0), None),
    ("wave", (0, 0, 0), (0, 0, 0.3), "root"),  # the wave ring: never moves
    ("hips", (0, 0.05, 0.05), (0, 0.0, 0.62), "root"),  # the body's foot in the water: never moves
    ("spine", (0, 0.0, 0.62), (0, -0.05, 1.15), "hips"),
    ("chest", (0, -0.05, 1.15), (0, -0.15, 1.55), "spine"),
    ("neck", (0, -0.05, 1.55), (0, -0.15, 1.85), "chest"),
    ("head", (0, -0.2, 1.88), (0, -1.4, 2.35), "neck"),
    ("jaw", (0, -0.2, 1.6), (0, -1.25, 1.1), "neck"),
]
for _s, _side in ((1, "L"), (-1, "R")):
    SPECS += [(f"upperarm.{_side}", tuple(sx(FLIPPER[0], _s) - Vector((0.12 * _s, 0, 0))), tuple(sx(FLIPPER[1], _s)), "spine"),
              (f"forearm.{_side}", tuple(sx(FLIPPER[1], _s)), tuple(sx(FLIPPER[2], _s) + Vector((0.08 * _s, -0.03, -0.05))), f"upperarm.{_side}")]
SPECS += [(f"tail.{i + 1}", TAIL[i][0], TAIL[i + 1][0], "hips" if i == 0 else f"tail.{i}") for i in range(len(TAIL) - 1)]
TAIL_BONES = k.tail_bones(SPECS)
STANCE = {"chest": (-3, 0, 0), "head": (-8, 0, 0), "jaw": (12, 0, 0)}  # the card's look: head up, jaws gaping


def stanced(rot: dict) -> dict:
    """The pose with the card's held gape added (axis by axis)."""
    out = dict(rot)
    for bone, angles in STANCE.items():
        out[bone] = tuple(a + b for a, b in zip(angles, out.get(bone, (0, 0, 0))))
    return out


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """A slow heave, the jaw working, the flippers paddling, the tail swaying."""
    wv = 2 * math.pi * t
    b = math.sin(wv)
    rot = {
        "spine": (2.0 * b, 0, 2.0 * math.sin(wv - 0.5)),
        "chest": (2.5 * math.sin(wv - 0.4), 0, 1.5 * math.sin(wv - 0.9)),
        "head": (-3.0 * math.sin(wv - 0.8), 2.0 * math.sin(wv), 2.0 * math.sin(wv - 1.2)),
        "jaw": (5.0 * math.sin(2 * wv), 0, 0),
    }
    for s, side in ((1, "L"), (-1, "R")):
        rot[f"upperarm.{side}"] = (10 * math.sin(wv + 0.5 * s), 0, 0)
        rot[f"forearm.{side}"] = (8 * math.sin(wv - 0.6 + 0.5 * s), 0, 0)
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (5 * math.sin(wv - 0.6 * i), 0, 6 * math.sin(wv - 0.5 * i))
    return stanced(rot), {}, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # rear back gaping, then lunge down in a great bite, slam shut, settle
    (0, {}, {}, {}),
    (16, {"spine": (-8, 0, 0), "chest": (-10, 0, 0), "head": (-14, 0, 0), "jaw": (22, 0, 0),
          "upperarm.L": (0, 0, 20), "upperarm.R": (0, 0, -20)}, {}, {"chest": 1.03}),
    (24, {"spine": (12, 0, 0), "chest": (14, 0, 0), "head": (10, 0, 0), "jaw": (26, 0, 0),
          "upperarm.L": (0, 0, -15), "upperarm.R": (0, 0, 15)}, {}, {}),
    (28, {"spine": (14, 0, 0), "chest": (16, 0, 0), "head": (14, 0, 0), "jaw": (-16, 0, 0),
          "upperarm.L": (0, 0, -18), "upperarm.R": (0, 0, 18)}, {}, {}),
    (38, {"spine": (5, 0, 0), "chest": (5, 0, 0), "head": (4, 0, 0), "jaw": (-6, 0, 0)}, {}, {}),
    (46, {"spine": (-1, 0, 0), "head": (-1, 0, 0), "jaw": (2, 0, 0)}, {}, {}),
    (54, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.1": (3.0, -0.6, -1.0), "tail.2": (4.5, -0.6, -1.0), "tail.3": (6.0, -0.5, -0.8)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return stanced(k.follow(rot, ATTACK_KEYS, frame, "spine", TAIL_FOLLOW)), loc, scale


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"spine": (-6, 0, 3), "chest": (-8, 0, 5), "head": (-12, 0, -8), "jaw": (10, 0, 0)}, {}, {}),
    (9, {"spine": (-3, 0, 1), "chest": (-4, 0, 2), "head": (-4, 0, -3), "jaw": (4, 0, 0)}, {}, {}),
    (16, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return stanced(k.follow(rot, HIT_KEYS, frame, "spine", TAIL_FOLLOW)), loc, scale


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """Surging forward through the water: the body rolling forward and back, the flippers pulling
    together, the tail beating."""
    wv = 2 * math.pi * t
    rot = {
        "spine": (6 * math.sin(wv), 0, 0),
        "chest": (4 * math.sin(wv - 0.5), 0, 0),
        "head": (-5 * math.sin(wv - 1.0), 0, 0),
        "jaw": (3 * math.sin(wv - 1.4), 0, 0),
    }
    for s, side in ((1, "L"), (-1, "R")):
        rot[f"upperarm.{side}"] = (25 * math.sin(wv), 0, 8 * s * math.cos(wv))
        rot[f"forearm.{side}"] = (15 * math.sin(wv - 0.7), 0, 0)
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (10 * math.sin(wv - 0.7 * i), 0, 0)
    return stanced(rot), {}, {}


def clips(rig) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Tsunamaw", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.55, ao=0.5, top=0.08)
    face = build_face(body, mats)
    back = build_back(body, mats)
    rig = k.build_rig("Tsunamaw", SPECS)
    k.skin_body(body, rig)
    parts = [p for ps in list(face.values()) + list(back.values()) for p in ps]
    groups = dict(back)
    for bone, ps in face.items():
        groups[bone] = groups.get(bone, []) + ps
    k.attach_parts(body, groups)
    clips(rig)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
