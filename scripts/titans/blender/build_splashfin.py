"""Builds Splashfin (the muscled surfing shark, Driplet's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_splashfin.py -- \
      --out assets/titans/splashfin.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a big muscled shark standing on two legs, dark navy blue with a lighter blue chest,
abs and belly and pale zigzag markings; a shark's head with a long snout, a wide toothy grin and
black sunglasses; teal fins: a spiky crest down the head, a big fin on the back, fins on the
forearms and calves; a long shark tail reaching back to a crescent fin; webbed feet; its left arm
raised in a flex. About 1.76 m tall (Driplet, its first stage, is 0.77 m; Tsunamaw, its next, is
taller by more than 1.3 times); front faces -Y. Its surfboard and wave stay on the card: a board
under its feet would ride along in every move.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (2.5 s: breathing,
the raised arm pumping its flex, the head bobbing to a beat, the tail swaying), `attack` (1.5 s: a
wind-up, a big right hook with the whole body turning into it, follow-through and settle), `hit`
(0.8 s: knocked back, the head snapping away) and `walk` (1 s: a swaggering stride).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "splashfin"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Shades": ((0.004, 0.005, 0.01), 0.55, 0.0, 0.0),  # matt: a glossy lens mirrors the sky as a tan disc
    "M_Glint": ((0.8, 0.9, 1.0), 0.2, 0.0, 0.8),
    "M_Mouth": ((0.03, 0.008, 0.02), 0.7, 0.0, 0.0),
    "M_Throat": ((0.05, 0.008, 0.02), 0.7, 0.0, 0.0),  # dark: a red throat reads as a shout, not a grin
    "M_Lip": ((0.008, 0.015, 0.05), 0.6, 0.0, 0.0),
    "M_Tooth": ((0.92, 0.95, 1.0), 0.4, 0.0, 0.1),
    "M_Fin": ((0.0, 0.42, 0.45), 0.45, 0.0, 0.0),
    "M_FinTip": ((0.08, 0.75, 0.62), 0.45, 0.0, 0.05),
}
NAVY = Vector((0.012, 0.035, 0.15))  # deeper than the card: the game's light lifts it back to its navy
NAVY_TOP = Vector((0.02, 0.06, 0.2))
BELLY = (0.05, 0.22, 0.55)
MARK = (0.12, 0.35, 0.65)

HEAD = Vector((0.0, -0.12, 1.42))
SNOUT = [((0.0, -0.22, 1.42), 0.15), ((0.0, -0.36, 1.44), 0.1), ((0.0, -0.46, 1.46), 0.06), ((0.0, -0.52, 1.47), 0.03)]
ARM = [(0.37, 0.0, 1.22), (0.52, 0.03, 0.98), (0.56, -0.04, 0.76), (0.57, -0.07, 0.64)]  # shoulder, elbow, wrist, knuckles
LEG = [(0.15, 0.03, 0.62), (0.2, -0.06, 0.35), (0.2, 0.03, 0.09), (0.2, -0.17, 0.03)]  # hip, knee, ankle, toe
FIST = (0.57, -0.06, 0.7)
TAIL = [((0.0, 0.18, 0.7), 0.12), ((0.0, 0.34, 0.57), 0.1), ((0.0, 0.5, 0.44), 0.078), ((0.0, 0.64, 0.35), 0.058),
        ((0.0, 0.77, 0.3), 0.036)]
TRI_BUDGET_BODY = 9200
VOXEL = 0.009
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Chest", [((0, 0.0, 1.13), (0.32, 0.22, 0.21))])  # broad shoulders over a narrow waist
    for s in (1, -1):
        blobs += k.labelled("Chest", [(tuple(sx((0.13, -0.15, 1.15), s)), (0.14, 0.09, 0.11))])  # pecs
    blobs += k.labelled("Back", [((0, 0.1, 1.1), (0.33, 0.17, 0.22))])  # lats
    blobs += k.labelled("Neck", [((0, 0.0, 1.3), (0.2, 0.16, 0.12))])
    blobs += k.labelled("Belly", [((0, -0.05, 0.88), (0.21, 0.16, 0.2))])
    blobs += k.labelled("Hips", [((0, 0.02, 0.68), (0.21, 0.16, 0.13))])
    blobs += k.labelled("Head", [(tuple(HEAD), (0.17, 0.2, 0.16))])
    blobs += k.labelled("Head", k.path_chain(SNOUT, steps=3))
    blobs += k.labelled("Jaw", [((0, -0.25, 1.33), (0.14, 0.17, 0.075))])
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=4))
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(f"{k.side(s)} shoulder", [(tuple(sx(ARM[0], s)), (0.13, 0.13, 0.12))], "Shoulders")
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.1, 0.08, 3), "Arms")
        blobs += k.labelled(arm, [(tuple(sx(ARM[0], s).lerp(sx(ARM[1], s), 0.5) + Vector((0, -0.04, 0))), (0.09, 0.09, 0.1))], "Arms")  # biceps
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.085, 0.07, 3), "Arms")
        blobs += k.labelled(f"{k.side(s)} fist", [(tuple(sx(FIST, s)), (0.08, 0.08, 0.075))], "Fists")
        blobs += k.labelled(leg, [(tuple(sx(LEG[0], s)), (0.13, 0.13, 0.13))], "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.12, 0.085, 3), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.09, 0.065, 3), "Legs")
        blobs += k.labelled(leg, [(tuple(sx((0.2, 0.04, 0.26), s)), (0.075, 0.08, 0.1))], "Legs")  # calf
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.2, -0.06, 0.05), s)), (0.08, 0.13, 0.05))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(NAVY.lerp(NAVY_TOP, k.smoothstep(0.3, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the lighter chest, abs and belly, the throat and the underside of the snout and tail;
    G: pale zigzag markings on the arms, thighs and sides."""
    front = k.smoothstep(-0.2, -0.55, n.y)
    pec = Vector(((abs(co.x) - 0.12) / 0.12, 0.0, (co.z - 1.14) / 0.1)).length
    abs_ = Vector((co.x / 0.13, 0.0, (co.z - 0.9) / 0.2)).length
    torso = max(k.smoothstep(1.15, 0.8, pec), k.smoothstep(1.15, 0.8, abs_)) * front  # round shapes: a straight edge reads as a vest
    throat = k.smoothstep(1.36, 1.32, co.z) * k.smoothstep(1.26, 1.3, co.z) * k.smoothstep(-0.15, -0.25, co.y) * k.smoothstep(-0.2, -0.6, n.z)
    tail = k.smoothstep(0.2, 0.3, co.y) * k.smoothstep(-0.3, -0.7, n.z)
    # zigzag bands round the outer upper arms, forearms and thighs: a band's height swings with a
    # triangle wave along y, so it zigzags across the limb
    tri = abs((co.y * 14.0) % 2.0 - 1.0)
    band = abs(((co.z + 0.035 * tri) / 0.13) % 1.0 - 0.5)
    outer = k.smoothstep(0.35, 0.65, abs(n.x)) * (1.0 - front)
    limbs = max(k.smoothstep(0.33, 0.38, abs(co.x)) * k.smoothstep(0.72, 0.78, co.z),
                k.smoothstep(0.1, 0.14, abs(co.x)) * k.smoothstep(0.66, 0.6, co.z) * k.smoothstep(0.3, 0.36, co.z))
    zig = k.smoothstep(0.1, 0.05, band) * outer * limbs
    return (max(torso, throat, tail), zig, 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, BELLY, width=0.3)
    sh.region(1, MARK, width=0.3)
    sh.chevrons(sh.math("MULTIPLY", sh.edge(0, 0.3), sh.ramp(sh.comp(2), 1.03, 0.98)), spacing=0.09, slope=0.0, dark=0.25,
                depth=0.004, z0=0.75, line=0.08, centre_line=0.006)  # abs under the pecs
    sh.noise(1.0, size=0.12, amount=0.06)
    sh.noise(1.0, size=0.025, amount=0.03, depth=0.0005)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    """Black sunglasses over the eyes (they ride the head) and a wide toothy grin under the snout."""
    bvh = k.body_bvh(body)
    parts = []
    g = {"label": "Sunglasses", "smooth": True}
    inner = []
    for s in (1, -1):
        loc, nrm = k.surface(bvh, HEAD + Vector((0, -0.05, 0.03)), Vector((0.5 * s, -1.0, 0.2)))
        rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
        lens = k.ellipsoid(loc + nrm * 0.004, Vector((0.095, 0.058, 0.02)), (20, 10), rot)
        k.on_skin(bvh, HEAD, lens, nrm, front=0.022, back=-0.004)
        parts.append(k.part(f"Lens{s}", lens, mats["M_Shades"], **g))
        glint = k.curve_on(bvh, HEAD + Vector((0, -0.05, 0.03)), [Vector((0.5 * s + 0.07 * s * t, -1.0, 0.24 + 0.04 * t)) for t in (-1, 0, 1)], lift=0.022)
        parts.append(k.part(f"LensGlint{s}", k.tube(glint, 0.005, 6), mats["M_Glint"], **g))
        inner.append(k.surface(bvh, HEAD + Vector((0, -0.05, 0.03)), Vector((0.2 * s, -1.0, 0.25)))[0])
        temple = k.curve_on(bvh, HEAD, [Vector((0.9 * s, -0.5, 0.25)), Vector((1.0 * s, 0.0, 0.2)), Vector((0.9 * s, 0.4, 0.15))], lift=0.004)
        parts.append(k.part(f"Temple{s}", k.tube(temple, 0.008, 6), mats["M_Shades"], **g))
    bridge = [inner[0], (inner[0] + inner[1]) / 2 + Vector((0, -0.02, 0.01)), inner[1]]
    parts.append(k.part("Bridge", k.tube(bridge, 0.012, 6), mats["M_Shades"], **g))
    parts += k.laughing_mouth(bvh, Vector((0, -0.3, 1.38)), Vector((0, -1.0, -0.3)), mats, width=0.152, height=0.062,
                              teeth=(5, 5), tooth=(0.07, 0.03), tusk=None, jut=0.5, lip_width=0.009)
    return parts


def build_fins(body, mats: dict) -> dict:
    """The teal fins: a spiky crest down the head, a big fin on the back, fins on the forearms and
    calves, and the crescent at the tail's end."""
    out: dict = {}
    x = Vector((1, 0, 0))
    out["head"] = [k.fin((0, -0.12, 1.48), [(0, -0.12, 1.74), (0, 0.0, 1.76), (0, 0.12, 1.7), (0, 0.24, 1.6)], (0, 0.16, 1.44), x,
                         mats["M_Fin"], "Crest", "Head crest", thickness=0.035)]
    out["chest"] = [k.fin((0, 0.14, 1.12), [(0, 0.32, 1.46), (0, 0.44, 1.38), (0, 0.5, 1.26), (0, 0.48, 1.12)], (0, 0.24, 0.96), x,
                          mats["M_Fin"], "BackFin", "Back fin", thickness=0.04)]
    for s, side in ((1, "L"), (-1, "R")):  # the spiky fins over the shoulders, as on the card
        sh = sx(ARM[0], s)
        out.setdefault(f"upperarm.{side}", []).append(
            k.fin(sh + Vector((0.0, 0.02, 0.02)), [sh + Vector((0.08 * s, 0.1, 0.22)), sh + Vector((0.16 * s, 0.14, 0.14)),
                                                   sh + Vector((0.2 * s, 0.12, 0.02))], sh + Vector((0.1 * s, 0.05, -0.05)),
                  Vector((0, 1, 0)), mats["M_FinTip"], f"ShoulderFin{side}", f"{k.side(s)} shoulder fin", "Shoulder fins", thickness=0.025))
    for s, side in ((1, "L"), (-1, "R")):
        wrist, elbow = sx(ARM[2], s), sx(ARM[1], s)
        n = Vector((0, 1, 0)).cross(elbow - wrist).normalized()
        out[f"forearm.{side}"] = [k.fin(elbow.lerp(wrist, 0.6) + Vector((0.02 * s, 0.04, 0)), [elbow + Vector((0.05 * s, 0.14, 0.04)),
                                         elbow.lerp(wrist, 0.4) + Vector((0.06 * s, 0.13, 0.0))], elbow.lerp(wrist, 0.3) + Vector((0.02 * s, 0.05, 0)),
                                        n, mats["M_FinTip"], f"ArmFin{side}", f"{k.side(s)} arm fin", "Arm fins", thickness=0.02)]
        knee, ankle = sx(LEG[1], s), sx(LEG[2], s)
        out[f"shin.{side}"] = [k.fin(knee.lerp(ankle, 0.4) + Vector((0, 0.03, 0)),  # its outline runs top, back, bottom
                                     [knee.lerp(ankle, 0.3) + Vector((0.02 * s, 0.16, 0.0)), knee.lerp(ankle, 0.55) + Vector((0.02 * s, 0.14, -0.02))],
                                     knee.lerp(ankle, 0.72) + Vector((0, 0.05, 0)), x, mats["M_FinTip"], f"CalfFin{side}",
                                     f"{k.side(s)} calf fin", "Calf fins", thickness=0.02)]
    tip = Vector(TAIL[-1][0])
    out["tail.4"] = [k.fin(tip + Vector((0, -0.03, 0)), [tip + Vector((0, 0.16, 0.36)), tip + Vector((0, 0.2, 0.08)), tip + Vector((0, 0.14, -0.2))],
                           tip + Vector((0, -0.02, -0.02)), x, mats["M_Fin"], "TailFin", "Tail fin", thickness=0.035, billow=0.04)]
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.02, 0.64), (0, 0.0, 0.85), (0, 0.0, 1.1), (0, -0.02, 1.3), (0, -0.08, 1.38), (0, -0.48, 1.46)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG, [p for p, _ in TAIL])
TAIL_BONES = k.tail_bones(SPECS)
GROUND = 0.05
FLOOR = 0.02
STANCE = {"upperarm.L": (-20, -70, 0), "forearm.L": (-45, -165, 60), "hand.L": (0, -10, 0), "chest": (0, 0, -3)}  # the flex


def stanced(rot: dict, weight: float = 1.0) -> dict:
    """The pose with the card's flexing left arm added (axis by axis)."""
    out = dict(rot)
    for bone, angles in STANCE.items():
        base = out.get(bone, (0, 0, 0))
        out[bone] = tuple(b + a * weight for a, b in zip(angles, base))
    return out


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 75


def idle_pose(t: float) -> tuple:
    """Breathing, the flex pumping twice, the head bobbing to a beat, the tail swaying."""
    wv = 2 * math.pi * t
    b = math.sin(wv)
    pump = math.sin(2 * wv)
    rot = {
        "spine": (1.5 * b, 0, 1.5 * math.sin(wv - 0.4)),
        "chest": (-2.0 * b, 0, 0),
        "neck": (3.0 * math.sin(2 * wv + 0.7), 0, 0),
        "head": (-3.0 * math.sin(2 * wv + 1.2), 3.0 * math.sin(wv + 0.4), 3.0 * math.sin(wv)),
        "upperarm.L": (0, -5 * pump, 0), "forearm.L": (0, -10 * math.sin(2 * wv - 0.5), 0),
        "upperarm.R": (3 * math.sin(wv - 0.8), 3 * math.sin(wv - 0.6), 0),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (2.0 * math.sin(wv - 0.5 * i), 0, 8 * math.sin(wv - 0.6 * i))
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(2 * wv)) / 2)}
    return stanced(rot), loc, {"chest": 1.0 + 0.015 * b}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # wind up, a big right hook turning the whole body into it, follow through, settle
    (0, {}, {}, {}),
    (12, {"hips": (0, 0, 10), "spine": (-4, 0, 12), "chest": (-6, 0, 14), "head": (4, 0, -10),
          "upperarm.R": (20, -30, 0), "forearm.R": (0, -40, 0)},
     {"hips": (0, 0.02, -0.03)}, {}),
    (18, {"hips": (4, 0, -10), "spine": (6, 0, -16), "chest": (8, 0, -22), "head": (-4, 0, 10),
          "upperarm.R": (-70, 0, 20), "forearm.R": (0, -20, 0)},
     {"hips": (0, -0.03, -0.05)}, {}),
    (21, {"hips": (5, 0, -12), "spine": (7, 0, -18), "chest": (9, 0, -25), "head": (-3, 0, 12),
          "upperarm.R": (-75, 0, 25), "forearm.R": (0, -15, 0)},
     {"hips": (0, -0.035, -0.055)}, {"chest": 1.03}),
    (29, {"hips": (2, 0, -4), "spine": (2, 0, -5), "chest": (3, 0, -6), "upperarm.R": (-25, -10, 8), "forearm.R": (0, -20, 0)},
     {"hips": (0, -0.012, -0.02)}, {}),
    (37, {"chest": (-1, 0, 1), "upperarm.R": (3, 0, 0)}, {"hips": (0, 0, 0.003)}, {}),
    (45, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.1": (2.0, -0.8, -1.0), "tail.2": (3.5, -0.8, -1.0), "tail.3": (5.0, -0.6, -1.0), "tail.4": (6.5, -0.5, -0.8)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return stanced(k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW)), loc, scale


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-4, 0, 0), "spine": (-6, 0, 4), "chest": (-8, 0, 6), "neck": (-8, 0, 6), "head": (-12, 0, -8),
         "upperarm.R": (6, 10, 0)},
     {"hips": (0, 0.035, -0.03)}, {}),
    (9, {"hips": (-2, 0, 0), "spine": (-3, 0, 2), "chest": (-4, 0, 3), "neck": (-3, 0, 2), "head": (-3, 0, -3)},
     {"hips": (0, 0.025, -0.02)}, {}),
    (16, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return stanced(k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW)), loc, scale


WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """A swaggering stride: the shoulders rolling, the free arm swinging wide, the tail swaying."""
    rot, loc, scale = k.biped_walk(t, swing=18, fold=34, bob=0.014, sink=0.025, arm_swing=14, sway=0.035,
                                   tail=TAIL_BONES, tail_swing=10)
    wv = 2 * math.pi * t
    rot["chest"] = (rot["chest"][0], 5 * math.sin(wv), rot["chest"][2] - 3 * math.sin(wv))
    rot.pop("upperarm.L", None)  # the flexing arm only pumps a little
    rot["forearm.L"] = (0, -6 * math.sin(2 * wv), 0)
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
    body = k.soft_body("Splashfin", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.62, ao=0.5, top=0.08)
    face = build_face(body, mats)
    fins = build_fins(body, mats)
    rig = k.build_rig("Splashfin", SPECS)
    k.skin_body(body, rig)
    mouth = [p for p in face if p.name.startswith(("Lip", "Teeth", "Mouth", "Throat"))]  # they bend with the jaw's skin
    parts = face + [p for ps in fins.values() for p in ps]
    fins["head"] = fins.get("head", []) + [p for p in face if p not in mouth]  # one "head" key: the crest and the shades
    k.attach_parts(body, {"skin": mouth, **fins})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
