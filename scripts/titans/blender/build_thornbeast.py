"""Builds Thornbeast (the thorny bramble beast, Mossling's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_thornbeast.py -- \
      --out assets/titans/thornbeast.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the nature parts in nature_kit.py; the recipe is docs/titan-bar.md.

From the card: a heavy, low four-legged beast of deep green, hunched, with a big broad head held
low: a cream jaw and throat, a big round nose, a wide smug grin with two lower fangs, yellow eyes
under heavy brows, little red diamond marks on the brow; crimson thorns curving back all over its
back, neck and tail; brown rock plates on its shoulders, back and legs; flowering vines on its back
(blue, orange and purple flowers on green stems with leaves); thick legs with pale claws. About 1.1 m
to the tips of its thorns and 2 m long (Mossling, its first stage, is 0.72 m; Grovecolossus, its
last, much bigger); front faces -Y.

Moves with weight, sampled on every frame, paws held where they stand: `idle` (3 s: deep slow
breathing, the head swinging round, the tail swaying), `attack` (1.5 s: a charge: it lowers its head,
lunges forward with its whole weight and butts, overshoots, settles), `hit` (0.8 s) and `walk`
(1 s: a heavy, rolling trot).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import nature_kit as nk  # noqa: E402

TITAN_ID = "thornbeast"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.85, 0.55, 0.04), 0.4, 0.0, 0.0),
    "M_Pupil": ((0.02, 0.01, 0.004), 0.4, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.92), 0.2, 0.0, 0.6),
    "M_Dark": ((0.01, 0.02, 0.008), 0.6, 0.0, 0.0),
    "M_Mouth": ((0.03, 0.008, 0.005), 0.7, 0.0, 0.0),
    "M_Tooth": ((0.92, 0.88, 0.75), 0.45, 0.0, 0.0),
    "M_Nose": ((0.09, 0.05, 0.03), 0.45, 0.0, 0.0),
    "M_Thorn": ((0.17, 0.003, 0.018), 0.45, 0.0, 0.0),
    "M_Rock": ((0.13, 0.065, 0.03), 0.9, 0.0, 0.0),
    "M_Claw": ((0.55, 0.42, 0.25), 0.5, 0.0, 0.0),
    "M_Stem": ((0.03, 0.17, 0.02), 0.6, 0.0, 0.0),
    "M_Leaf": ((0.04, 0.22, 0.02), 0.55, 0.0, 0.0),
    "M_Blue": ((0.03, 0.2, 0.85), 0.5, 0.0, 0.0),
    "M_Orange": ((0.95, 0.28, 0.02), 0.5, 0.0, 0.0),
    "M_Purple": ((0.3, 0.06, 0.65), 0.5, 0.0, 0.0),
    "M_Heart": ((1.0, 0.75, 0.08), 0.5, 0.0, 0.0),
}
GREEN = Vector((0.01, 0.12, 0.045))  # deep green, deeper than the card's
GREEN_TOP = Vector((0.02, 0.18, 0.065))
GREEN_DARK = Vector((0.005, 0.055, 0.022))
CREAM = (0.48, 0.32, 0.14)
MARK = (0.5, 0.02, 0.03)

HEAD = Vector((0.0, -0.6, 0.47))
SNOUT = Vector((0.0, -0.82, 0.43))
FRONT = [(0.25, -0.27, 0.44), (0.31, -0.32, 0.25), (0.3, -0.34, 0.08), (0.3, -0.47, 0.02)]  # shoulder, elbow, wrist, toe
HIND = [(0.26, 0.38, 0.44), (0.29, 0.45, 0.25), (0.28, 0.42, 0.08), (0.28, 0.3, 0.02)]  # hip, knee, hock, toe
TAIL = [(0.0, 0.55, 0.46), (0.0, 0.75, 0.4), (0.03, 0.92, 0.38), (0.06, 1.05, 0.43)]
TRI_BUDGET_BODY = 6000
VOXEL = 0.009
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    paw = (0.11, 0.13, 0.065)
    blobs: list = k.labelled("Chest", [((0, -0.17, 0.5), (0.34, 0.3, 0.27))])
    blobs += k.labelled("Body", [((0, 0.1, 0.52), (0.37, 0.33, 0.33))])
    blobs += k.labelled("Rump", [((0, 0.38, 0.47), (0.3, 0.22, 0.24))])
    blobs += k.labelled("Neck", k.chain((0, -0.3, 0.52), (0, -0.45, 0.48), 0.24, 0.22, 2))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.3, 0.23, 0.22))])
    blobs += k.labelled("Jaw", [(tuple(HEAD + Vector((0, -0.09, -0.12))), (0.31, 0.22, 0.12))])
    blobs += k.labelled("Snout", [(tuple(SNOUT), (0.17, 0.11, 0.11))])
    for s in (1, -1):
        blobs += k.labelled("Brow", [(tuple(HEAD + sx((0.13, -0.16, 0.12), s)), (0.12, 0.08, 0.06))])
    blobs += k.labelled("Tail", k.path_chain([(TAIL[0], 0.12), (TAIL[1], 0.085), (TAIL[2], 0.06), (TAIL[3], 0.04)], steps=2))
    for s in (1, -1):
        front, back = f"{k.side(s)} front leg", f"{k.side(s)} back leg"
        blobs += k.labelled(front, [(tuple(sx(FRONT[0], s)), (0.15, 0.16, 0.16))], "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.13, 0.11, 2), "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.11, 0.095, 2), "Legs")
        blobs += k.labelled(back, [(tuple(sx(HIND[0], s)), (0.16, 0.18, 0.18))], "Legs")
        blobs += k.labelled(back, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.11, 0.09, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} front paw", [(tuple(sx((0.3, -0.38, 0.06), s)), paw)], "Paws")
        blobs += k.labelled(f"{k.side(s)} back paw", [(tuple(sx((0.28, 0.37, 0.06), s)), paw)], "Paws")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    c = GREEN.lerp(GREEN_TOP, k.smoothstep(0.3, 0.9, n.z) * 0.6)
    return tuple(c.lerp(GREEN_DARK, k.smoothstep(0.2, 0.05, co.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the cream jaw, throat and belly; G: little red marks on the brow; B: where the skin has
    scales (not the cream)."""
    jaw = k.smoothstep(-0.1, -0.5, n.z) * k.smoothstep(-0.35, -0.5, co.y) * k.smoothstep(0.45, 0.38, co.z)
    throat = k.smoothstep(-0.3, -0.7, n.z) * k.smoothstep(0.25, 0.32, co.z) * k.smoothstep(0.2, 0.17, abs(co.x))
    cream = max(jaw, throat)
    brow = 0.0
    for p in ((0.0, -0.74, 0.6), (0.07, -0.7, 0.62), (-0.07, -0.7, 0.62), (0.0, -0.66, 0.66)):
        brow = max(brow, k.smoothstep(0.025, 0.016, (co - Vector(p)).length))
    return (cream, brow, 1.0 - cream)


def shade(sh: k.Shader) -> None:
    sh.scales(sh.edge(2, 0.3), size=0.05, dark=0.25, depth=0.002, groove=0.09)
    sh.noise(1.0, size=0.2, amount=0.15)
    sh.region(0, CREAM, width=0.4)
    sh.chevrons(sh.edge(0, 0.3), spacing=0.05, slope=0.0, dark=0.25, depth=0.0015, line=0.1)
    sh.region(1, MARK, width=0.3)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD + Vector((0, 0, 0.05)), Vector((0.55 * s, -1.0, 0.35)), mats, s,
                               size=(0.064, 0.042), lid_width=0.013, sink=0.008, slant=20.0)
    loc, nrm = k.surface(bvh, SNOUT, Vector((0, -1.0, 0.45)))
    parts.append(k.part("Nose", k.ellipsoid(loc + nrm * 0.006, Vector((0.08, 0.05, 0.05)), (16, 8)), mats["M_Nose"], smooth=True,
                        label="Nose"))
    parts += nk.grin(bvh, HEAD + Vector((0, -0.1, -0.1)), Vector((0, -1.0, -0.2)), mats, width=0.25, height=0.04, teeth=(9, 0),
                     curl=0.4)
    for s in (1, -1):  # two lower fangs standing up past the lip
        base, bn = k.surface(bvh, HEAD + Vector((0, -0.1, -0.12)), Vector((0.62 * s, -1.0, -0.38)))
        parts.append(k.part(f"Fang{s}", k.cone(base - bn * 0.012, (Vector((0, 0, 1)) + bn * 0.35).normalized(), 0.1, 0.03, 8),
                            mats["M_Tooth"], smooth=True, label="Mouth"))
    return parts


def back_point(bvh, u: float, a: float) -> tuple:
    """A point on the back: u from the neck (0) to the tail root (1), a the angle from the spine
    (degrees, + to the titan's left)."""
    y = -0.4 + 0.95 * u
    inside = Vector((0, y, 0.45))
    d = Vector((math.sin(math.radians(a)), 0.0, math.cos(math.radians(a))))
    return k.surface(bvh, inside, d)


THORNS = [  # (u along the back, angle from the spine, length)
    (0.04, 0, 0.21), (0.16, -30, 0.25), (0.18, 32, 0.24), (0.3, 0, 0.3), (0.4, -38, 0.27), (0.43, 40, 0.27), (0.55, 0, 0.31),
    (0.6, -62, 0.21), (0.64, 64, 0.21), (0.72, -25, 0.27), (0.75, 26, 0.27), (0.87, 0, 0.25), (0.28, -66, 0.2), (0.32, 68, 0.2),
    (0.95, -40, 0.19), (0.97, 42, 0.18), (0.08, -55, 0.17), (0.1, 58, 0.17), (0.5, -80, 0.15), (0.52, 82, 0.15),
    (0.82, -60, 0.18), (0.84, 62, 0.18),
]


def build_thorns(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    bms = []
    for u, a, length in THORNS:
        p, nrm = back_point(bvh, u, a)
        d = (nrm + Vector((0, 0.55, 0))).normalized()  # curving back towards the tail
        bms.append(nk.thorn(p - nrm * 0.03, d, length, length * 0.26, curl=0.28))
    for at, length in ((Vector(TAIL[0]).lerp(Vector(TAIL[1]), 0.5), 0.12), (Vector(TAIL[1]), 0.11), (Vector(TAIL[2]), 0.09)):  # down the tail
        p, nrm = k.surface(bvh, at, Vector((0, 0.1, 1.0)))
        bms.append(nk.thorn(p - nrm * 0.02, (nrm + Vector((0, 0.7, 0))).normalized(), length, length * 0.25, curl=0.25))
    for s in (1, -1):  # two on the brow, swept back
        p, nrm = k.surface(bvh, HEAD, Vector((0.6 * s, 0.1, 1.0)))
        bms.append(nk.thorn(p - nrm * 0.02, (nrm + Vector((0.2 * s, 0.9, 0))).normalized(), 0.13, 0.032, curl=0.25))
    return [k.part(f"Thorn{i}", bm, mats["M_Thorn"], smooth=True, label="Thorns") for i, bm in enumerate(bms)]  # each rides one bone


def build_plates(body, mats: dict) -> list:
    """Brown rock plates on the shoulders, the back and the hips (the card's armour)."""
    bvh = k.body_bvh(body)
    plates = []
    for s in (1, -1):
        plates.append(k.rock_on(bvh, sx(FRONT[0], s), Vector((0.9 * s, -0.2, 0.5)), (0.16, 0.14, 0.09), seed=3 + s, lumps=0.12))
        plates.append(k.rock_on(bvh, sx(HIND[0], s), Vector((0.9 * s, 0.2, 0.4)), (0.16, 0.14, 0.09), seed=7 + s, lumps=0.12))
        plates.append(k.rock_on(bvh, sx(FRONT[1], s), Vector((1.0 * s, -0.4, 0.0)), (0.1, 0.09, 0.06), seed=11 + s, lumps=0.12))
    out = [k.part(f"Plate{i}", b, mats["M_Rock"], label="Rock plates") for i, b in enumerate(plates)]
    return out


FLOWERS = [(0.24, -12, "M_Blue"), (0.5, 22, "M_Orange"), (0.68, -18, "M_Purple"), (0.1, 48, "M_Blue")]


def build_flowers(body, mats: dict) -> list:
    """Flowering vines on the back: each a curving stem with two leaves and an open flower."""
    bvh = k.body_bvh(body)
    parts = []
    for i, (u, a, petal) in enumerate(FLOWERS):
        p, nrm = back_point(bvh, u, a)
        top = p + nrm * 0.2 + Vector((0.03 * math.copysign(1, a), 0.03, 0.0))
        stem = nk.smooth_path([p - nrm * 0.02, p + nrm * 0.06 + Vector((0, -0.02, 0)), top], 3)
        m = {"label": "Flowers", "group": "Flowers"}
        parts.append(nk.stem(stem, 0.014, 0.009, mats, "M_Stem", f"Stem{i}", **m))
        mid = stem[len(stem) // 2]
        side = Vector((1, 0, 0)) if abs(nrm.x) < 0.7 else Vector((0, 1, 0))
        parts.append(nk.leaves([(mid, (side + nrm * 0.3).normalized(), nrm, 0.09, 0.05, 0.2, 0.3),
                                (mid + nrm * 0.03, (-side + nrm * 0.4).normalized(), nrm, 0.085, 0.048, 0.2, 0.3)],
                               mats, "M_Leaf", f"FlowerLeaves{i}", thickness=0.006, steps=4, **m))
        parts += nk.flower(top, (nrm + Vector((0, -0.3, 0.3))).normalized(), 0.13, mats, petal, "M_Heart", f"Flower{i}", cup=0.5,
                           twist=0.4 * i, steps=3, **m)
    return parts


def build_claws(mats: dict) -> dict:
    out = {}
    for s, side in ((1, "L"), (-1, "R")):
        for bone, y, fwd in (("frontpaw", -0.38, -1.0), ("hindpaw", 0.37, -1.0)):
            bms = [k.claw(Vector(sx((0.3 + dx, y - 0.085, 0.05), s)), Vector((0.15 * s * dx / 0.06, fwd, -0.35)), 0.06, 0.022,
                          curl=0.5, rings=3) for dx in (-0.06, 0.0, 0.06)]
            bm = bms[0]
            for b in bms[1:]:
                nk.merge(bm, b)
            out[f"{bone}.{side}"] = [k.part(f"Claws{bone}{side}", bm, mats["M_Claw"], smooth=True, label="Claws")]
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.4, 0.48), (0, 0.1, 0.5), (0, -0.18, 0.52), (0, -0.32, 0.52), (0, -0.46, 0.48), (0, -0.82, 0.44)]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, TAIL)
TAILS = k.tail_bones(SPECS)
GROUND = 0.06
FLOOR = 0.02  # at the toe tips at rest


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Deep, slow breathing, the head swinging round to look, the tail swaying."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.4), 0),
        "spine": (1.2 * b, 0, 0),
        "chest": (-1.5 * b, -1.0 * math.sin(w + 0.4), 0),
        "neck": (2.0 * math.sin(w + 0.8), 0, 6.0 * math.sin(w - 0.3)),
        "head": (-2.5 * math.sin(2 * w + 1.3), 2.0 * math.sin(w + 0.2), 6.0 * math.sin(w - 0.6)),
    }
    for i, bone in enumerate(TAILS, start=1):
        rot[bone] = (2 * math.sin(w - 0.6 * i), 0, 7 * math.sin(w - 0.7 * i))
    loc = {"hips": (0.004 * math.sin(w + 0.4), 0, -0.005 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc, {"spine": 1.0 + 0.012 * b}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # a charge: head down, lunge forward with the whole weight, butt, overshoot, settle
    (0, {}, {}, {}),
    (10, {"hips": (4, 0, 0), "chest": (-4, 0, 0), "neck": (-6, 0, 0), "head": (-8, 0, 0), "tail.1": (10, 0, 0)},
     {"hips": (0, 0.05, -0.02)}, {}),
    (16, {"hips": (-3, 0, 0), "chest": (6, 0, 0), "neck": (12, 0, 0), "head": (14, 0, 0), "tail.1": (-12, 0, 0), "tail.2": (-8, 0, 0)},
     {"hips": (0, -0.08, -0.03)}, {}),
    (19, {"hips": (-4, 0, 0), "chest": (8, 0, 0), "neck": (14, 0, 0), "head": (6, 0, 0), "tail.1": (-14, 0, 0), "tail.2": (-12, 0, 0)},
     {"hips": (0, -0.09, -0.035)}, {"chest": 1.03}),
    (26, {"hips": (2, 0, 0), "chest": (-3, 0, 0), "neck": (-4, 0, 0), "head": (-6, 0, 0), "tail.2": (6, 0, 0), "tail.3": (8, 0, 0)},
     {"hips": (0, -0.01, -0.01)}, {}),
    (35, {"chest": (1, 0, 0), "head": (2, 0, 0), "tail.3": (-3, 0, 0)}, {"hips": (0, 0, 0.003)}, {}),
    (45, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-1, 0, 0), "chest": (-2, 0, 4), "neck": (-14, 0, 6), "head": (-12, 0, -8), "tail.1": (8, 0, 6)},
     {"hips": (0, 0.025, -0.04)}, {}),
    (9, {"hips": (-1, 0, 0), "chest": (-1, 0, 2), "neck": (-6, 0, 2), "head": (-4, 0, -3)}, {"hips": (0, 0.018, -0.03)}, {}),
    (15, {"chest": (2, 0, 0), "neck": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """A heavy, rolling trot, the low head swinging a little, the tail swaying."""
    rot, loc, scale = k.quad_walk(t, swing=16, fold=30, bob=0.012, sink=0.016, tail=TAILS, tail_swing=9, roll=5)
    rot["head"] = (rot["head"][0], 3 * math.sin(2 * math.pi * t), rot["head"][2] + 3 * math.sin(2 * math.pi * t - 0.5))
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
    body = k.soft_body("Thornbeast", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.6, ao=0.5, top=0.08)
    face = build_face(body, mats)
    thorns = build_thorns(body, mats)
    plates = build_plates(body, mats)
    flowers = build_flowers(body, mats)
    claws = build_claws(mats)
    rig = k.build_rig("Thornbeast", SPECS)
    k.skin_body(body, rig)
    mouth = [p for p in face if p.name.startswith(("Mouth", "Teeth", "GrinLine", "Fang"))]  # they bend with the jaw's skin
    k.attach_parts(body, {"head": [p for p in face if p not in mouth], "skin": mouth, "body": flowers, **claws})
    nk.ride_heaviest(body, thorns + plates)  # hard: each thorn and plate rides one bone, never bending with the skin
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + thorns + plates + flowers + [p for ps in claws.values() for p in ps])


main()
