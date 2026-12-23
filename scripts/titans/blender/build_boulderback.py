"""Builds Boulderback (the rock turtle, Pebblump's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_boulderback.py -- \
      --out assets/titans/boulderback.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the nature parts in nature_kit.py; the recipe is docs/titan-bar.md.

From the card: a stocky turtle standing on two thick bowed legs, carrying a huge round grey boulder
for a shell, mossy on top and down its sides, a brown shell rim under it; brown, leathery skin; a
tan belly of plates in rows; rock plates on its forearms and shins with orange seams between them;
a turtle's head pushed forward with a smug, toothy grin and narrow, cocky eyes under heavy brows; its
left fist raised, the other a fist at its side; three blunt toes with pale nails, a stubby tail.
About 1.6 m to the top of the boulder (Pebblump, its first stage, is 0.73 m); front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: slow, heavy
breathing, the raised fist flexing, the head nodding smugly), `attack` (1.6 s: smash: it rears back
under the boulder and brings the raised fist down in front, the body following through), `hit`
(0.9 s: rocked back under the weight of the shell) and `walk` (1.1 s: a slow, heavy stomp).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import nature_kit as nk  # noqa: E402

TITAN_ID = "boulderback"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.4, 0.22, 0.05), 0.4, 0.0, 0.0),
    "M_Pupil": ((0.02, 0.012, 0.006), 0.4, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.92), 0.2, 0.0, 0.6),
    "M_Dark": ((0.03, 0.015, 0.008), 0.6, 0.0, 0.0),
    "M_Mouth": ((0.02, 0.006, 0.004), 0.7, 0.0, 0.0),
    "M_Tooth": ((0.95, 0.92, 0.82), 0.45, 0.0, 0.0),
    "M_Nail": ((0.55, 0.45, 0.3), 0.6, 0.0, 0.0),
    "M_Rock": ((0.12, 0.1, 0.08), 0.9, 0.0, 0.0),
}
SKIN = Vector((0.085, 0.06, 0.04))  # leathery brown, deeper than the card's
SKIN_DARK = Vector((0.045, 0.032, 0.022))
BELLY = (0.42, 0.2, 0.065)
PLATE_LINE = (0.07, 0.03, 0.012)
SEAM = (0.6, 0.12, 0.01)
STONE = (0.11, 0.115, 0.11)
RIM = (0.1, 0.055, 0.025)
MOSS = (0.06, 0.24, 0.01)
MOSS_LIGHT = (0.2, 0.45, 0.03)
MOSS_DARK = (0.015, 0.06, 0.004)

HEAD = Vector((0.0, -0.3, 1.21))
BOULDER = Vector((0.0, 0.36, 1.05))
BOULDER_HALF = Vector((0.56, 0.38, 0.55))
ARM = [(0.33, 0.0, 1.0), (0.47, 0.0, 0.79), (0.5, -0.06, 0.6), (0.5, -0.1, 0.48)]  # shoulder, elbow, wrist, knuckles
LEG = [(0.17, 0.04, 0.48), (0.25, -0.05, 0.28), (0.22, 0.02, 0.09), (0.23, -0.15, 0.03)]  # hip, knee (bowed), ankle, toe
FIST = (0.5, -0.08, 0.53)
TAIL = [(0.0, 0.2, 0.46), (0.0, 0.32, 0.38), (0.0, 0.4, 0.33)]
TRI_BUDGET_BODY = 9400
VOXEL = 0.009
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Belly", [((0, -0.07, 0.68), (0.29, 0.24, 0.25))])
    blobs += k.labelled("Chest", [((0, -0.04, 0.92), (0.35, 0.25, 0.23))])
    for s in (1, -1):  # a muscled chest
        blobs += k.labelled("Chest", [(tuple(sx((0.14, -0.17, 0.95), s)), (0.15, 0.1, 0.12))])
    blobs += k.labelled("Hips", [((0, 0.02, 0.52), (0.26, 0.22, 0.15))])
    blobs += k.labelled("Shell", [(tuple(BOULDER), tuple(BOULDER_HALF))])
    blobs += k.labelled("Shell", [(tuple(BOULDER + Vector((0, -0.14, -0.4))), (0.42, 0.24, 0.13))])  # the rim under it
    blobs += k.labelled("Neck", k.chain((0, -0.06, 1.02), (0, -0.2, 1.15), 0.13, 0.11, 2))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.2, 0.2, 0.16))])
    blobs += k.labelled("Head", [(tuple(HEAD + Vector((0, -0.11, -0.04))), (0.16, 0.12, 0.1))])  # the snout
    blobs += k.labelled("Jaw", [(tuple(HEAD + Vector((0, -0.08, -0.1))), (0.17, 0.15, 0.08))])
    for s in (1, -1):  # heavy brows over narrow eyes
        blobs += k.labelled("Brow", [(tuple(HEAD + sx((0.085, -0.17, 0.07), s)), (0.09, 0.06, 0.04))])
    blobs += k.labelled("Tail", k.path_chain([(TAIL[0], 0.07), (TAIL[1], 0.05), (TAIL[2], 0.03)], steps=2))
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(f"{k.side(s)} shoulder", [(tuple(sx(ARM[0], s)), (0.14, 0.14, 0.13))], "Shoulders")
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.11, 0.09, 3), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.095, 0.1, 3), "Arms")
        blobs += k.labelled(f"{k.side(s)} fist", [(tuple(sx(FIST, s)), (0.13, 0.13, 0.12))], "Fists")
        blobs += k.labelled(leg, [(tuple(sx(LEG[0], s)), (0.13, 0.13, 0.13))], "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.12, 0.1, 2), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.1, 0.085, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.23, -0.06, 0.06), s)), (0.11, 0.14, 0.06))], "Feet")
        for dx in (-0.055, 0.0, 0.055):  # three blunt toes
            blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.23 + dx, -0.18, 0.045), s)), (0.04, 0.05, 0.04))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def in_boulder(co: Vector) -> float:
    rel = co - BOULDER
    return Vector((rel.x / BOULDER_HALF.x, rel.y / BOULDER_HALF.y, rel.z / BOULDER_HALF.z)).length


def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(SKIN.lerp(SKIN_DARK, k.smoothstep(0.0, 0.3, co.y) * 0.5 + k.smoothstep(0.3, 0.05, co.z) * 0.4))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the boulder (1), its brown rim (0.3 to 0.45); G: the tan belly plates; B: the rock plates
    on the forearms and shins."""
    d = in_boulder(co)
    stone = k.smoothstep(1.12, 1.02, d) * k.smoothstep(0.55, 0.67, co.z)
    rim = k.smoothstep(0.5, 0.62, co.z) * k.smoothstep(0.8, 0.72, co.z) * k.smoothstep(-0.05, 0.08, co.y) * 0.4
    shell = max(stone, rim)
    tummy = Vector((co.x / 0.26, 0.0, (co.z - 0.72) / 0.3)).length
    belly = k.smoothstep(-0.2, -0.55, n.y) * k.smoothstep(1.1, 0.85, tummy) * (1.0 - stone)
    p = Vector((abs(co.x), co.y, co.z))
    fore = (Vector((p.x, p.z)) - Vector((0.49, 0.66))).length
    shin = (Vector((p.x, p.z)) - Vector((0.235, 0.2))).length
    plates = max(k.smoothstep(0.13, 0.1, fore), k.smoothstep(0.12, 0.09, shin) * k.smoothstep(0.08, 0.12, co.z))
    return (shell, belly, plates * (1.0 - stone))


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.05, amount=0.12, depth=0.0008)  # leathery skin
    sh.noise(1.0, size=0.25, amount=0.1)
    belly = sh.edge(1, 0.3)
    sh.colour = sh.mix(sh.colour, BELLY, belly)
    sh.chevrons(belly, spacing=0.1, slope=0.0, dark=0.55, depth=0.003, z0=0.5, line=0.1, centre_line=0.006)
    plates = sh.edge(2, 0.3)
    sh.colour = sh.mix(sh.colour, (0.1, 0.08, 0.06), plates)
    sh.cracks(plates, size=0.11, width=0.05, colour=SEAM, hot=(0.9, 0.3, 0.03), depth=0.003)
    # the shell: a brown rim, then the grey boulder with moss over its top and down its sides
    rim = sh.ramp(sh.masks[0], 0.25, 0.35)
    sh.colour = sh.mix(sh.colour, RIM, rim)
    boulder = sh.ramp(sh.masks[0], 0.45, 0.55)
    sh.colour = sh.mix(sh.colour, STONE, boulder)
    nk.stone(sh, boulder, size=0.2, dark=0.6, depth=0.006)
    warp = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    warp.inputs["Detail"].default_value = 5.0
    sh.link(sh.scaled_pos(1.0 / 0.22), warp.inputs["Vector"])
    level = sh.math("ADD", sh.comp(2), sh.math("MULTIPLY", sh.math("SUBTRACT", warp.outputs["Fac"], 0.5), 1.1))
    moss = sh.math("MULTIPLY", sh.ramp(level, 1.3, 1.36), boulder)
    sh.colour = sh.mix(sh.colour, MOSS, moss)
    nk.moss(sh, moss, size=0.06, light=MOSS_LIGHT, dark=MOSS_DARK, depth=0.002)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD + Vector((0, 0, 0.02)), Vector((0.5 * s, -1.0, 0.25)), mats, s,
                               size=(0.055, 0.028), lid_width=0.013, sink=0.008, slant=24.0)
    parts += nk.grin(bvh, HEAD + Vector((0, -0.08, -0.07)), Vector((0.0, -1.0, -0.3)), mats, width=0.15, height=0.04,
                     teeth=(7, 6))
    return parts


def build_plates(body, mats: dict) -> dict:
    """Rock plates on the forearms and shins (the card's armour), flat-faced, each riding its bone;
    the orange seams are painted on the skin between them."""
    bvh = k.body_bvh(body)
    out: dict = {}
    for s, side in ((1, "L"), (-1, "R")):
        fa, sh = [], []
        for i, (t, d) in enumerate(((0.3, (1.0, 0.2, 0.0)), (0.35, (0.2, -1.0, 0.0)), (0.75, (1.0, -0.3, 0.0)),
                                    (0.75, (-0.2, -1.0, 0.0)))):
            at = sx(ARM[1], s).lerp(sx(ARM[2], s), t)
            fa.append(k.rock_on(bvh, at, Vector((d[0] * s, d[1], d[2])), (0.085, 0.08, 0.035), seed=40 + 2 * i + s, lumps=0.12))
        for i, (t, d) in enumerate(((0.35, (0.3, -1.0, 0.0)), (0.4, (1.0, -0.2, 0.0)), (0.75, (0.1, -1.0, 0.0)))):
            at = sx(LEG[1], s).lerp(sx(LEG[2], s), t)
            sh.append(k.rock_on(bvh, at, Vector((d[0] * s, d[1], d[2])), (0.075, 0.07, 0.032), seed=60 + 2 * i + s, lumps=0.12))
        m = {"label": f"{k.side(s)} plates", "group": "Plates"}
        out[f"forearm.{side}"] = [k.part(f"ArmPlate{side}{i}", b, mats["M_Rock"], **m) for i, b in enumerate(fa)]
        out[f"shin.{side}"] = [k.part(f"ShinPlate{side}{i}", b, mats["M_Rock"], **m) for i, b in enumerate(sh)]
    return out


def build_nails(mats: dict) -> dict:
    out = {}
    for s, side in ((1, "L"), (-1, "R")):
        bms = [k.claw(Vector(sx((0.23 + dx, -0.215, 0.04), s)), Vector((0.1 * s * (dx / 0.055), -1.0, -0.2)), 0.05, 0.022, curl=0.4)
               for dx in (-0.055, 0.0, 0.055)]
        bm = bms[0]
        for b in bms[1:]:
            nk.merge(bm, b)
        out[f"foot.{side}"] = [k.part(f"Nails{side}", bm, mats["M_Nail"], smooth=True, label=f"{k.side(s)} nails", group="Nails")]
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.04, 0.5), (0, 0.02, 0.72), (0, 0.02, 0.94), (0, -0.08, 1.08), (0, -0.2, 1.16), (0, -0.33, 1.32)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG, TAIL)
GROUND = 0.05
FLOOR = 0.02
STANCE = {"upperarm.L": (-12, -72, 0), "forearm.L": (0, -95, 0), "hand.L": (0, -10, 0), "chest": (0, 0, -4),
          "upperarm.R": (-15, 0, 0), "forearm.R": (-25, 0, 0)}  # the raised left fist, the right fist forward


def stanced(rot: dict, weight: float = 1.0) -> dict:
    out = dict(rot)
    for bone, angles in STANCE.items():
        base = out.get(bone, (0, 0, 0))
        out[bone] = tuple(b + a * weight for a, b in zip(angles, base))
    return out


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Slow, heavy breathing, the raised fist flexing twice, a smug nod."""
    w = 2 * math.pi * t
    b = math.sin(w)
    flex = math.sin(2 * w)
    rot = {
        "hips": (0, 1.2 * math.sin(w + 0.5), 0),
        "spine": (1.2 * b, 0, 1.2 * math.sin(w - 0.4)),
        "chest": (-2.0 * b, 0, 0),
        "neck": (3.0 * math.sin(2 * w + 0.7), 0, 2.0 * math.sin(w - 0.2)),
        "head": (-3.0 * math.sin(2 * w + 1.2), 3.0 * math.sin(w + 0.4), 3.5 * math.sin(w)),
        "upperarm.L": (0, -5 * flex, 0), "forearm.L": (0, -9 * math.sin(2 * w - 0.5), 0), "hand.L": (0, -5 * math.sin(2 * w - 1.0), 0),
        "upperarm.R": (3 * math.sin(w - 0.8), 2 * math.sin(w - 0.6), 0),
        "tail.1": (0, 0, 5 * math.sin(w - 0.8)), "tail.2": (0, 0, 7 * math.sin(w - 1.4)),
    }
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(w)) / 2)}
    return stanced(rot), loc, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 48
ATTACK_KEYS = [  # rear back under the boulder, smash the raised fist down in front, follow through, heave back
    (0, {}, {}, {}),
    (12, {"hips": (-4, 0, 0), "spine": (-7, 0, 6), "chest": (-9, 0, 8), "neck": (6, 0, 0), "head": (6, 0, 0),
          "upperarm.L": (-10, -15, 0), "forearm.L": (0, -10, 0), "upperarm.R": (8, 15, 0)},
     {"hips": (0, 0.03, -0.02)}, {}),
    (19, {"hips": (10, 0, 0), "spine": (12, 0, -6), "chest": (16, 0, -12), "neck": (-10, 0, 0), "head": (-10, 0, 0),
          "upperarm.L": (-70, 70, 0), "forearm.L": (-10, 95, 0), "hand.L": (0, 10, 0), "upperarm.R": (-10, 10, 0)},
     {"hips": (0, -0.04, -0.06)}, {}),
    (23, {"hips": (11, 0, 0), "spine": (14, 0, -5), "chest": (18, 0, -10), "neck": (-12, 0, 0), "head": (-7, 0, 0),
          "upperarm.L": (-62, 72, 0), "forearm.L": (-6, 95, 0), "hand.L": (0, 10, 0), "upperarm.R": (-6, 12, 0)},
     {"hips": (0, -0.045, -0.07)}, {"chest": 1.03}),
    (31, {"hips": (5, 0, 0), "spine": (5, 0, -2), "chest": (7, 0, -4), "neck": (-4, 0, 0), "head": (-2, 0, 0),
          "upperarm.L": (-25, 35, 0), "forearm.L": (0, 45, 0)},
     {"hips": (0, -0.02, -0.03)}, {}),
    (39, {"hips": (-1, 0, 0), "chest": (-2, 0, 0), "head": (2, 0, 0), "upperarm.L": (2, -4, 0)}, {"hips": (0, 0, 0.004)}, {}),
    (48, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    rot, loc, scale = k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)
    return stanced(rot), loc, scale


HIT_FRAMES = 27
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-5, 0, 0), "spine": (-6, 0, 4), "chest": (-8, 0, 5), "neck": (-8, 0, 6), "head": (-10, 0, -8),
         "upperarm.R": (0, 12, 0), "upperarm.L": (6, -10, 0)},
     {"hips": (0, 0.035, -0.03)}, {}),
    (10, {"hips": (-3, 0, 0), "spine": (-4, 0, 2), "chest": (-4, 0, 3), "neck": (-3, 0, 2), "head": (-3, 0, -3)},
     {"hips": (0, 0.03, -0.022)}, {}),
    (18, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (27, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    rot, loc, scale = k.keyed(HIT_KEYS, t * HIT_FRAMES)
    return stanced(rot), loc, scale


WALK_FRAMES = 33


def walk_pose(t: float) -> tuple:
    """A slow, heavy stomp, rolling over each planted foot under the boulder's weight."""
    rot, loc, scale = k.biped_walk(t, swing=14, fold=30, bob=0.014, sink=0.03, arm_swing=10, sway=0.04,
                                   tail=["tail.1", "tail.2"], tail_swing=6)
    w = 2 * math.pi * t
    rot["spine"] = (rot["spine"][0] + 3, 4 * math.sin(w), rot["spine"][2])
    rot["neck"] = (2 * math.cos(2 * w - 1.0), 0, 0)
    rot.pop("upperarm.L", None)  # the raised arm only flexes a little
    rot["forearm.L"] = (0, -5 * math.sin(2 * w), 0)
    return stanced(rot), loc, scale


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
    body = k.soft_body("Boulderback", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.5, top=0.08)
    face = build_face(body, mats)
    nails = build_nails(mats)
    plates = build_plates(body, mats)
    rig = k.build_rig("Boulderback", SPECS)
    k.skin_body(body, rig)
    print("boulder vertices pinned to the chest:",
          nk.pin_region(body, lambda co: k.smoothstep(1.15, 1.0, in_boulder(co)) * k.smoothstep(0.02, 0.1, co.y), "chest"))
    mouth = [p for p in face if p.name.startswith(("Mouth", "Teeth", "GrinLine"))]  # they bend with the jaw's skin
    k.attach_parts(body, {"head": [p for p in face if p not in mouth], "skin": mouth, **nails, **plates})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + [p for ps in list(nails.values()) + list(plates.values()) for p in ps])


main()
