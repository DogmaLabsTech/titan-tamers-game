"""Builds Obsidraan (the obsidian Champion at the top of the ladder) in headless Blender and exports it as
a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_obsidraan.py -- \
      --out assets/titans/obsidraan.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the ladder titans' extra parts in ladder_kit.py; the recipe is
docs/titan-bar.md.

From the card: a massive beast of black volcanic glass, hunched forward on huge knuckled forelimbs and
thick hind legs (it stands on all four). Its body is armoured in faceted black blocks with molten
violet light glowing in every crack between them; jagged black crystal shards bristle down its back and
from its shoulders, forearms and haunches; a heavy blocky head held low with glowing violet eyes and
four horns of pale violet crystal, the outer two great curved ones sweeping up and in. About 3.1 m to
its horn tips (the Champion: a stage 3 titan that evolves from nothing); front faces -Y.
The cracks and eyes glow (titan_kit.bake_glow).

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: slow, heavy
breathing, the head swinging low), `attack` (1.8 s: "atomic roar": it rears its head and chest up,
roars, and lunges forward with its whole weight), `hit` (0.9 s) and `walk` (1.4 s: a slow, heavy
four-legged prowl).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import ladder_kit as lk  # noqa: E402

TITAN_ID = "obsidraan"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Eye": ((0.5, 0.0, 1.0), 1.0, 0.0, 0.5),  # glowing violet
    "M_Glass": ((0.01, 0.007, 0.02), 0.75, 0.0, 0.0),  # black volcanic glass
    "M_GlassLight": ((0.03, 0.022, 0.056), 0.8, 0.0, 0.0),  # the lit facets: slate violet
    "M_Horn": ((0.2, 0.12, 0.6), 0.6, 0.0, 0.12),  # pale violet crystal horns
}
GLASS = Vector((0.012, 0.009, 0.024))
GLASS_TOP = Vector((0.03, 0.022, 0.05))
CRACK = (0.5, 0.03, 0.85)
CRACK_HOT = (0.85, 0.15, 1.0)
CRACK_GLOW = (0.55, 0.05, 0.9)

HEAD = Vector((0.0, -0.7, 2.0))
SPINE = [(0, 0.45, 1.05), (0, 0.15, 1.3), (0, -0.2, 1.72), (0, -0.42, 1.84), (0, -0.55, 1.94), (0, -0.98, 1.9)]
FRONT = [(0.6, -0.25, 1.66), (0.76, -0.08, 1.05), (0.7, -0.45, 0.25), (0.7, -0.7, 0.04)]  # shoulder, elbow, wrist, knuckles
HIND = [(0.42, 0.5, 0.98), (0.5, 0.32, 0.58), (0.48, 0.6, 0.22), (0.48, 0.34, 0.04)]  # hip, knee, hock, toe
FIST = (0.7, -0.52, 0.18)
HFOOT = (0.48, 0.44, 0.1)
TRI_BUDGET_BODY = 8000
VOXEL = 0.011
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Shoulders", [((0, -0.18, 1.58), (0.64, 0.46, 0.4))])
    blobs += k.labelled("Chest", [((0, -0.4, 1.35), (0.48, 0.36, 0.42))])
    blobs += k.labelled("Belly", [((0, 0.08, 1.15), (0.46, 0.42, 0.38))])
    blobs += k.labelled("Rump", [((0, 0.5, 1.02), (0.44, 0.38, 0.34))])
    blobs += k.labelled("Neck", k.chain((0, -0.38, 1.78), tuple(HEAD), 0.3, 0.27, 2))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.37, 0.33, 0.31))])  # a big blocky head, as on the card
    blobs += k.labelled("Head", [((0, -0.92, 1.86), (0.3, 0.2, 0.2))])  # the blunt muzzle
    blobs += k.labelled("Brow", [((0, -0.92, 2.1), (0.34, 0.12, 0.1))])
    blobs += k.labelled("Tail", k.path_chain([((0, 0.8, 0.98), 0.2), ((0, 1.08, 0.8), 0.13), ((0, 1.25, 0.62), 0.07)], 2))
    for s in (1, -1):
        fl, hl = f"{k.side(s)} foreleg", f"{k.side(s)} hind leg"
        blobs += k.labelled(fl, [(tuple(sx(FRONT[0], s)), (0.3, 0.3, 0.3))], "Legs")
        blobs += k.labelled(fl, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.26, 0.22, 3), "Legs")
        blobs += k.labelled(fl, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.23, 0.2, 3), "Legs")
        blobs += k.labelled(f"{k.side(s)} fist", [(tuple(sx(FIST, s)), (0.25, 0.27, 0.17))], "Feet")
        blobs += k.labelled(hl, [(tuple(sx(HIND[0], s)), (0.27, 0.28, 0.27))], "Legs")
        blobs += k.labelled(hl, k.chain(sx(HIND[0], s), sx(HIND[1], s), 0.25, 0.2, 2), "Legs")
        blobs += k.labelled(hl, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.19, 0.16, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} hind foot", [(tuple(sx(HFOOT, s)), (0.2, 0.25, 0.11))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(GLASS.lerp(GLASS_TOP, k.smoothstep(0.0, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the chest and belly front, where the cracks run widest and hottest; G and B unused."""
    oval = Vector((co.x / 0.4, 0.0, (co.z - 1.35) / 0.4)).length
    return (k.smoothstep(-0.1, -0.5, n.y) * k.smoothstep(1.2, 0.8, oval), 0.0, 0.0)


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.2, amount=0.25)
    veins = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")  # only some seams glow: veins, never a full honeycomb
    veins.inputs["Detail"].default_value = 2.0
    sh.link(sh.scaled_pos(1 / 0.5), veins.inputs["Vector"])
    some = sh.ramp(veins.outputs["Fac"], 0.47, 0.55)
    sh.cracks(1.0, size=0.38, width=0.035, colour=(0.004, 0.003, 0.008), depth=0.01)  # dark seams between all the blocks
    sh.cracks(some, size=0.38, width=0.06, colour=CRACK, glow=CRACK_GLOW, hot=CRACK_HOT)
    sh.cracks(sh.masks[0], size=0.38, width=0.1, colour=CRACK, glow=CRACK_GLOW, hot=CRACK_HOT)  # wider on the chest


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_head(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):  # slanted glowing eyes under the brow
        loc, nrm = k.surface(bvh, HEAD + Vector((0.13 * s, 0, 0.03)), Vector((0.45 * s, -1.0, 0.05)))
        rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
        parts.append(k.part(f"Eye{s}", k.ellipsoid(loc - nrm * 0.01, Vector((0.1, 0.05, 0.045)), (16, 8), rot), mats["M_Eye"],
                            smooth=True, label=f"{k.side(s)} eye", group="Eyes"))
    blocks = [((0, -0.8, 0.45), (0.32, 0.12, 0.08), 0), ((0.6, -0.8, -0.2), (0.15, 0.12, 0.07), 10), ((-0.6, -0.8, -0.2), (0.15, 0.12, 0.07), -10),
              ((0, -0.6, -0.8), (0.24, 0.12, 0.07), 0), ((0, 0.2, 1.0), (0.24, 0.2, 0.08), 20),
              ((0.9, -0.3, -0.3), (0.14, 0.12, 0.07), 30), ((-0.9, -0.3, -0.3), (0.14, 0.12, 0.07), -30),
              ((0.35, -1.0, -0.55), (0.11, 0.09, 0.06), 0), ((-0.35, -1.0, -0.55), (0.11, 0.09, 0.06), 0)]
    for i, (d, half, spin) in enumerate(blocks):  # faceted glass blocks on the brow, cheeks, jaw and crown
        parts.append(k.part(f"HeadBlock{i}", lk.slab_on(bvh, HEAD, Vector(d), half, sides=5, seed=80 + i, sink=0.45, spin=spin),
                            mats["M_GlassLight" if i % 2 else "M_Glass"], label="Head blocks", group="Glass"))
    for s in (1, -1):  # four horns: the great outer ones curve up and in, the small inner ones stand up
        base, _ = k.surface(bvh, HEAD + Vector((0.2 * s, 0.05, 0.1)), Vector((0.8 * s, 0.1, 0.6)))
        parts.append(k.part(f"Horn{s}", k.claw(base - Vector((0.6 * s, 0, 0.4)).normalized() * 0.06, Vector((1.0 * s, 0.05, 0.75)),
                                               0.85, 0.15, curl=-0.7, rings=8), mats["M_Horn"], smooth=False, label="Horns", group="Horns"))
        base2, n2 = k.surface(bvh, HEAD + Vector((0.08 * s, 0.0, 0.1)), Vector((0.25 * s, -0.2, 1.0)))
        parts.append(k.part(f"SmallHorn{s}", lk.crystal(base2 - n2 * 0.03, Vector((0.2 * s, -0.15, 1.0)), 0.4, 0.08, sides=5,
                                                        lean=-0.25 * s), mats["M_Horn"], label="Horns", group="Horns"))
    return parts


def build_shards(body, mats: dict) -> dict:
    """Jagged black crystal shards: a ridge down the back and clusters on the shoulders, forearms and
    haunches, each riding the bone under it; faceted blocks on the limbs."""
    bvh = k.body_bvh(body)
    out: dict = {"chest": [], "spine": [], "hips": []}

    def shard(name, inside, d, length, radius, bone, lean=0.0, label="Shards"):
        loc, nrm = k.surface(bvh, inside, d)
        out[bone].append(k.part(name, lk.crystal(loc - nrm * radius * 0.6, (nrm + Vector(d).normalized()) * 0.5, length, radius, sides=5,
                                                 lean=lean), mats["M_Glass"], label=label, group="Glass"))

    for i, (y, z, ln) in enumerate(((-0.32, 1.95, 0.55), (-0.1, 1.9, 0.62), (0.1, 1.7, 0.52), (0.32, 1.5, 0.42), (0.52, 1.3, 0.32))):
        bone = "chest" if y < 0.0 else ("spine" if y < 0.3 else "hips")
        shard(f"Ridge{i}", Vector((0, y, z - 0.3)), Vector((0, 0.35, 1.0)), ln, 0.13, bone, label="Back shards")
        for s in (1, -1):
            if i < 4:
                shard(f"RidgeSide{i}{s}", Vector((0.22 * s, y + 0.05, z - 0.35)), Vector((0.5 * s, 0.3, 1.0)), ln * 0.75, 0.11, bone,
                      label="Back shards")
    for s, side in ((1, "L"), (-1, "R")):
        out[f"upperarm.{side}"] = []
        out[f"forearm.{side}"] = []
        out[f"thigh.{side}"] = []
        for j, (d, ln) in enumerate(((Vector((0.6 * s, 0.1, 1.0)), 0.5), (Vector((1.0 * s, 0.2, 0.4)), 0.42))):
            shard(f"Shoulder{side}{j}", sx(FRONT[0], s), d, ln, 0.12, f"upperarm.{side}", label=f"{k.side(s)} shoulder shards")
        fore = sx(FRONT[1], s).lerp(sx(FRONT[2], s), 0.4)
        for j, (d, ln) in enumerate(((Vector((1.0 * s, 0.1, 0.3)), 0.4), (Vector((0.8 * s, -0.4, 0.5)), 0.34), (Vector((0.6 * s, 0.6, 0.6)), 0.32))):
            shard(f"Fore{side}{j}", fore, d, ln, 0.1, f"forearm.{side}", label=f"{k.side(s)} foreleg shards")
        for j, (d, ln) in enumerate(((Vector((0.7 * s, 0.4, 0.8)), 0.4), (Vector((1.0 * s, 0.0, 0.2)), 0.32))):
            shard(f"Haunch{side}{j}", sx(HIND[0], s), d, ln, 0.11, f"thigh.{side}", label=f"{k.side(s)} haunch shards")
        out[f"frontpaw.{side}"] = [k.part(f"Knuckle{side}{j}", lk.slab_on(bvh, sx(FIST, s) + Vector((dx * s, 0, 0.04)), Vector((dx * s * 0.6, -1.0, 0.1)),
                                                                          (0.1, 0.09, 0.06), sides=5, seed=90 + j + s, sink=0.4),
                                          mats["M_GlassLight"], label=f"{k.side(s)} knuckles", group="Glass")
                                   for j, dx in enumerate((-0.14, 0.0, 0.14))]
        for j, (bone, inside, d, half) in enumerate((
                (f"upperarm.{side}", sx(FRONT[0], s), Vector((0.5 * s, -0.8, 0.2)), (0.24, 0.2, 0.07)),
                (f"forearm.{side}", sx(FRONT[1], s).lerp(sx(FRONT[2], s), 0.35), Vector((0.2 * s, -1.0, 0.0)), (0.19, 0.16, 0.07)),
                (f"thigh.{side}", sx(HIND[0], s), Vector((0.7 * s, -0.5, 0.1)), (0.2, 0.17, 0.07)),
                ("chest", sx((0.24, -0.4, 1.42), s), Vector((0.35 * s, -1.0, 0.1)), (0.26, 0.21, 0.07)),
                ("spine", sx((0.16, -0.25, 1.05), s), Vector((0.3 * s, -1.0, -0.2)), (0.2, 0.16, 0.06)))):
            out[bone].append(k.part(f"Block{side}{j}", lk.slab_on(bvh, inside, d, half, sides=5 + j % 2, seed=100 + 7 * j + s, sink=0.45),
                                    mats["M_GlassLight"], label=f"{k.side(s)} armour blocks", group="Glass"))
        out[f"shin.{side}"] = [k.part(f"ShinBlock{side}", lk.slab_on(bvh, sx(HIND[1], s).lerp(sx(HIND[2], s), 0.5), Vector((0.5 * s, -0.6, 0.0)),
                                                                     (0.13, 0.11, 0.06), sides=5, seed=95 + s), mats["M_GlassLight"],
                                      label=f"{k.side(s)} hind leg blocks", group="Glass")]
        # the card's layered legs: rings of shards overlapping like scales, pointing down and out
        for bone, top, low, rings, per in ((f"forearm.{side}", sx(FRONT[1], s), sx(FRONT[2], s), (0.16, 0.4, 0.64), 4),
                                           (f"shin.{side}", sx(HIND[1], s), sx(HIND[2], s), (0.1, 0.3), 3)):
            down = (low - top).normalized()
            for r, t in enumerate(rings):
                c = top.lerp(low, t)
                for j in range(per):
                    a = math.radians(-70 + 140 * j / (per - 1) + 20 * (r % 2))  # round the outside, front to back
                    d = Vector((math.cos(a) * s, -math.sin(a), 0.0))
                    loc, nrm = k.surface(bvh, c, d)
                    out[bone].append(k.part(f"Scale{bone}{r}{j}", lk.crystal(loc - nrm * 0.06, (nrm * 0.85 + down * 0.45).normalized(),
                                                                            0.4 - 0.04 * r, 0.11, sides=5, lean=0.1 * (j - 1)),
                                            mats["M_GlassLight" if (r + j) % 2 else "M_Glass"], label=f"{k.side(s)} leg scales",
                                            group="Glass"))
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, tail=[(0, 0.75, 1.0), (0, 1.05, 0.8), (0, 1.28, 0.6)])
GROUND = 0.06
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Slow, heavy breathing (the shoulders swelling), the head swinging low and side to side."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "spine": (1.0 * b, 0, 0), "chest": (-1.5 * b, 0, 1.0 * math.sin(w - 0.3)),
        "neck": (2.0 * math.sin(w + 0.6), 0, 3.0 * math.sin(w - 0.5)),
        "head": (-2.0 * math.sin(w + 1.1), 2.0 * math.sin(w + 0.3), 4.0 * math.sin(w - 0.9)),
        "tail.1": (2 * math.sin(w - 1.0), 0, 4 * math.sin(w - 0.6)), "tail.2": (2 * math.sin(w - 1.4), 0, 5 * math.sin(w - 1.0)),
    }
    return rot, {"hips": (0, 0, -0.008 * (1 - math.cos(w)) / 2)}, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # rear the head and chest up, roar, lunge forward with the whole weight, settle
    (0, {}, {}, {}),
    (16, {"spine": (-5, 0, 0), "chest": (-8, 0, 0), "neck": (-14, 0, 0), "head": (-18, 0, 0), "tail.1": (-8, 0, 0)},
     {"hips": (0, 0.06, -0.03)}, {}),
    (24, {"spine": (-6, 0, 0), "chest": (-9, 0, 0), "neck": (-16, 0, 0), "head": (-24, 0, 0), "tail.1": (-10, 0, 0)},
     {"hips": (0, 0.07, -0.03)}, {"chest": 1.03}),
    (32, {"spine": (6, 0, 0), "chest": (8, 0, 0), "neck": (10, 0, 0), "head": (14, 0, 0), "tail.1": (6, 0, 0)},
     {"hips": (0, -0.07, -0.06)}, {}),
    (42, {"spine": (2, 0, 0), "chest": (3, 0, 0), "neck": (3, 0, 0), "head": (4, 0, 0)}, {"hips": (0, -0.02, -0.02)}, {}),
    (48, {"head": (-1, 0, 0)}, {"hips": (0, 0, -0.004)}, {}),
    (54, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 27
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"spine": (-3, 0, 2), "chest": (-5, 0, 4), "neck": (-6, 0, 4), "head": (-10, 0, -6)}, {"hips": (0, 0.05, -0.03)}, {}),
    (11, {"chest": (-3, 0, 2), "head": (-4, 0, -2)}, {"hips": (0, 0.03, -0.02)}, {}),
    (18, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.005, 0)}, {}),
    (27, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 42


def walk_pose(t: float) -> tuple:
    """A slow, heavy prowl: short strides, the shoulders rolling, the head held low."""
    return k.quad_walk(t, swing=12, fold=26, bob=0.02, sink=0.035, tail=["tail.1", "tail.2"], tail_swing=8, roll=3)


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
    body = k.soft_body("Obsidraan", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.5, ao=0.5, top=0.0, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.4)
    head = build_head(body, mats)
    shards = build_shards(body, mats)
    rig = k.build_rig("Obsidraan", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": head, **shards})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, head + [p for ps in shards.values() for p in ps])


main()
