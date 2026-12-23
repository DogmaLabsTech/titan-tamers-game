"""Builds Voltjaw (the armoured storm wolf, Sparkit's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_voltjaw.py -- \
      --out assets/titans/voltjaw.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the storm parts in storm_kit.py; the recipe is docs/titan-bar.md.

From the card: a hulking, low, snarling wolf in armour: huge shoulders and chest, the head thrust
low and forward with its jaws flung wide, a mouth full of sharp teeth with lightning crackling
inside; angry glowing eyes under a heavy brow; pointed ears laid back. Electric blue, banded across
the back and legs by lime-yellow armour plates with dark seams, orange on the underside and joints,
lightning-bolt marks on the shoulder and thigh plates; thick legs, big paws with thick yellow
claws; a big bushy tail that blazes up like a blue flame streaked yellow and orange, crackling.
About 1.57 m tall as it stands, 1.61 m at rest to the tail plume's tip (Sparkit 0.88 m, Stormzilla next); front faces -Y.

Moves with weight, sampled on every frame, paws held where they stand: `idle` (3 s: a growling
breath, the head low and swaying, the tail flickering), `attack` (1.6 s: it sinks back on its
haunches, lunges with a snapping bite, overshoots and backs off), `hit` (0.8 s) and `walk` (0.9 s:
a heavy prowling trot on the spot).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import storm_kit as st  # noqa: E402

TITAN_ID = "voltjaw"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((1.0, 0.8, 0.1), 0.3, 0.0, 0.6),
    "M_Pupil": ((0.02, 0.05, 0.25), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.005, 0.02, 0.12), 0.6, 0.0, 0.0),
    "M_Nose": ((0.01, 0.03, 0.15), 0.45, 0.0, 0.0),
    "M_Tooth": ((0.85, 0.9, 1.0), 0.4, 0.0, 0.0),
    "M_Claw": ((0.85, 0.8, 0.2), 0.45, 0.0, 0.0),
    "M_ClawRoot": ((0.9, 0.3, 0.02), 0.5, 0.0, 0.0),
    "M_PlateLime": ((0.62, 0.78, 0.02), 0.22, 0.0, 0.0),  # glossy armour (the card's shine)
    "M_PlateBlue": ((0.008, 0.16, 0.72), 0.2, 0.0, 0.0),
    **st.BOLT_PALETTE,
}
BLUE = Vector((0.006, 0.12, 0.66))  # deeper than the card: the game's light lifts it
BLUE_DARK = Vector((0.004, 0.06, 0.4))
LIME = (0.62, 0.78, 0.02)
ORANGE = (0.95, 0.28, 0.01)
MOUTH_DARK = (0.01, 0.02, 0.1)
MOUTH_HOT = (0.55, 0.85, 1.0)
MOUTH_GLOW = (0.3, 0.7, 1.0)

HEAD = Vector((0.0, -0.72, 0.8))
## The gaping jaws: an upper jaw (the snout) and a dropped lower jaw, a hollow between them open at
## the front and along the sides near the front, so it reads as jaws flung wide and not as a hole.
UPPER_JAW = [((0.0, -0.84, 0.8), (0.17, 0.12, 0.1)), ((0.0, -1.0, 0.79), (0.14, 0.1, 0.085)), ((0.0, -1.13, 0.77), (0.11, 0.07, 0.075))]
LOWER_JAW = [((0.0, -0.82, 0.58), (0.17, 0.12, 0.08)), ((0.0, -0.98, 0.55), (0.145, 0.1, 0.07)), ((0.0, -1.09, 0.53), (0.12, 0.06, 0.06))]
MOUTH = Vector((0.0, -1.0, 0.665))  # the hollow between the jaws (k.hollow)
MOUTH_HALF = (0.12, 0.22, 0.06)
FRONT = [(0.3, -0.48, 0.6), (0.33, -0.42, 0.35), (0.32, -0.56, 0.1), (0.32, -0.71, 0.03)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.25, 0.3, 0.58), (0.28, 0.2, 0.34), (0.27, 0.36, 0.12), (0.27, 0.24, 0.03)]  # hip, knee, hock, toe
TAIL = [(0.0, 0.46, 0.72), (0.0, 0.64, 0.86), (0.0, 0.78, 1.04), (0.0, 0.8, 1.26)]
EAR_BASE = Vector((0.15, -0.66, 0.96))
EAR_TIP = Vector((0.22, -0.56, 1.13))
TRI_BUDGET_BODY = 7000  # the rest goes to the armour plates and the teeth
VOXEL = 0.009
RELAX = 12


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Chest", [((0, -0.42, 0.7), (0.4, 0.32, 0.36))])  # hulking
    blobs += k.labelled("Back", [((0, -0.08, 0.68), (0.31, 0.3, 0.29))])
    blobs += k.labelled("Rump", [((0, 0.3, 0.62), (0.27, 0.22, 0.26))])
    blobs += k.labelled("Neck", k.chain((0, -0.52, 0.76), (0, -0.66, 0.78), 0.26, 0.23, 2))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.27, 0.23, 0.22))])  # a big head: the jaws are the card's signature
    blobs += k.labelled("Snout", UPPER_JAW)
    blobs += k.labelled("Jaw", LOWER_JAW)
    blobs.append(k.hollow(MOUTH, MOUTH_HALF))
    for s in (1, -1):
        front, back = f"{k.side(s)} front leg", f"{k.side(s)} back leg"
        blobs += k.labelled(f"{k.side(s)} brow", [(tuple(sx((0.11, -0.86, 0.92), s)), (0.1, 0.07, 0.05), (0, -14 * s, 0))], "Brows")
        blobs += k.labelled(f"{k.side(s)} cheek", [(tuple(sx((0.19, -0.74, 0.66), s)), (0.1, 0.12, 0.1))], "Cheeks")
        ear = [(tuple(sx(EAR_BASE.lerp(EAR_TIP, t), s)), 0.08 * (1 - t) + 0.014) for t in (0.0, 0.4, 0.75, 1.0)]
        blobs += k.labelled(f"{k.side(s)} ear", [(c, (h[0] * 0.7, h[1] * 0.5, h[2])) for c, h in k.path_chain(ear, steps=3)], "Ears")
        blobs += k.labelled(front, [(tuple(sx((0.3, -0.46, 0.64), s)), (0.2, 0.22, 0.25))], "Legs")  # the huge shoulder
        blobs += k.labelled(front, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.15, 0.12, 2), "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.12, 0.1, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} front paw", [(tuple(sx((0.32, -0.62, 0.06), s)), (0.12, 0.14, 0.065))], "Paws")
        blobs += k.labelled(back, [(tuple(sx(HIND[0], s) + Vector((0, -0.02, -0.04))), (0.16, 0.2, 0.22))], "Legs")  # thigh
        blobs += k.labelled(back, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.11, 0.085, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} back paw", [(tuple(sx((0.27, 0.3, 0.055), s)), (0.1, 0.13, 0.06))], "Paws")
    radii = (0.11, 0.17, 0.23, 0.19)  # widening to a big blazing plume
    blobs += k.labelled("Tail", k.path_chain([(p, r * 0.85) for p, r in zip(TAIL, radii)], steps=3))  # thick: the card's tail is a big blaze
    # the blazing tail: a big plume of locks swept up to the tip and curling, like the card's
    # blue flame of fur (flat flame tongues read as paper blades)
    for i in range(1, len(TAIL)):
        c, r = Vector(TAIL[i]), radii[i]
        # the locks fan out backwards and up, curling up at their tips: a plume flaring off the
        # back of the tail (round rings of locks read as a stacked post)
        blobs += k.labelled("Tail", st.locks(c, r * 0.2, 7, r * (1.1 + 0.2 * i), r * 0.5, (1, 0, 0), (0, 1, 0.25), 200, 0,
                                             curl=0.6, lean=Vector((0, 0.9, 0.5)), curl_to=(0, -0.3, 1)))
    tip = Vector(TAIL[-1])
    for j, d in enumerate((Vector((0, 0.3, 1.0)), Vector((0.5, 0.2, 0.8)), Vector((-0.5, 0.2, 0.8)))):
        blobs += k.labelled("Tail", k.flame_blobs(k.flame_lock(tip, d, 0.2, 0.06, 0.7, Vector((0, -1, 0.2))), steps=2))
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def plate(co: Vector) -> float:
    """1 in the middle of each armour plate across the back, 0 on the seams between them."""
    f = abs(((co.y + 0.62) / 0.22) % 1.0 - 0.5)
    return k.smoothstep(0.05, 0.18, 1.0 - 2.0 * f)


def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(BLUE.lerp(BLUE_DARK, k.smoothstep(0.0, -0.8, n.z) * 0.5))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the lime armour (segmented plates over the back, their seams dark; the brow, the jaws'
    sides and the leg plates); G: orange (the underside, the lower chest, the leg joints); B: the
    hollow between the jaws, 0.5 at the lips, rising to 1 deep inside where lightning glows."""
    rel = co - MOUTH
    d = Vector((rel.x / MOUTH_HALF[0], rel.y / MOUTH_HALF[1], rel.z / MOUTH_HALF[2])).length
    near = k.smoothstep(1.3, 1.05, d)
    deep = k.smoothstep(-1.0, -0.86, co.y)
    top = k.smoothstep(0.0, 0.4, n.z)
    back = top * k.smoothstep(0.72, 0.8, co.z) * k.smoothstep(-0.6, -0.5, co.y) * k.smoothstep(0.52, 0.42, co.y) * plate(co)
    brow = k.smoothstep(0.95, 0.98, co.z) * k.smoothstep(-0.8, -0.86, co.y) * k.smoothstep(0.24, 0.18, abs(co.x))  # the ridge only: the eyes stay on blue
    lip = k.smoothstep(0.74, 0.7, co.z) * k.smoothstep(0.66, 0.7, co.z) * k.smoothstep(-0.86, -0.92, co.y)  # the upper jaw's edge
    fore = k.smoothstep(0.3, 0.26, co.z) * k.smoothstep(0.17, 0.21, co.z) * k.smoothstep(0.2, 0.24, abs(co.x))
    tail = k.smoothstep(0.5, 0.58, co.y) * k.smoothstep(0.75, 0.85, co.z)
    streak = k.smoothstep(0.55, 0.8, math.sin(co.x * 38 + co.z * 22 + co.y * 9)) * tail * k.smoothstep(-0.3, 0.3, n.z + n.y)
    lime = max(back, brow, lip, fore, streak)  # the lower jaw stays blue: lime there reads as a tongue
    under = k.smoothstep(-0.2, -0.65, n.z) * k.smoothstep(0.65, 0.5, co.z) * k.smoothstep(0.24, 0.12, abs(co.x))
    chest = k.smoothstep(-0.66, -0.72, co.y) * k.smoothstep(0.6, 0.45, co.z) * k.smoothstep(0.2, 0.1, abs(co.x))
    joint = k.smoothstep(0.43, 0.37, co.z) * k.smoothstep(0.31, 0.35, co.z) * k.smoothstep(0.2, 0.25, abs(co.x))
    tail_under = tail * k.smoothstep(0.2, 0.6, n.y) * k.smoothstep(0.3, -0.2, n.z)  # orange on the plume's back edge
    orange = max(under, chest, joint, tail_under) * (1.0 - lime)
    return (lime * (1.0 - near), orange * (1.0 - near), near * (0.55 + 0.45 * deep))


def shade(sh: k.Shader) -> None:
    sh.region(0, LIME, line_dark=0.75, line_width=0.06, width=0.12)  # armour plates with dark seams
    sh.region(1, ORANGE, line_dark=0.5, line_width=0.05, width=0.12)
    sh.region(2, MOUTH_DARK, width=0.1)
    hot = sh.ramp(sh.masks[2], 0.75, 0.95)
    sh.colour = sh.mix(sh.colour, MOUTH_HOT, hot)
    sh.add_glow(hot, MOUTH_GLOW)
    seam = sh.ramp(sh.math("ABSOLUTE", sh.math("SUBTRACT", sh.masks[0], 0.5)), 0.0, 0.05, 1.0, 0.0)
    sh.add_height(seam, -0.004)  # the seams sunk between plates
    sh.noise(1.0, size=0.25, amount=0.06)
    sh.noise(1.0, size=0.04, amount=0.04, stretch=(1.0, 1.0, 0.4), depth=0.0006)


# ---- 3. hard parts ---------------------------------------------------------------------------
def jaw_half_width(y: float, jaw: list) -> float:
    """How far out (x) a jaw reaches at y, from its blobs."""
    best = 0.0
    for c, h in jaw:
        t = 1.0 - ((y - c[1]) / h[1]) ** 2
        if t > 0:
            best = max(best, h[0] * math.sqrt(t))
    return best


def build_face(body, mats: dict) -> list:
    """Big angry glowing eyes under the brow, the nose, and the jaws flung wide: a snarling row of
    big jagged triangle fangs along each jaw (thick and close: thin spaced teeth read as a cage), long canines at the
    front, and lightning crackling across the gape, its ends sunk into the palate and the tongue."""
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD + Vector((0, -0.05, 0.05)), Vector((0.5 * s, -1.0, 0.18)), mats, s, size=(0.07, 0.042),
                               lid_width=0.01, sink=0.012, slant=30)
    loc, nrm = k.surface(bvh, Vector(UPPER_JAW[-1][0]), Vector((0, -1.0, 0.35)))
    parts.append(k.part("Nose", k.ellipsoid(loc + nrm * 0.01, Vector((0.06, 0.04, 0.035)), (16, 8)), mats["M_Nose"], smooth=True, label="Nose"))
    teeth = []
    for row, jaw, z_in, ray in ((1, UPPER_JAW, 0.79, Vector((0, 0, -1))), (-1, LOWER_JAW, 0.55, Vector((0, 0, 1)))):
        ys = (-0.85, -0.9, -0.95, -1.0, -1.05, -1.1) if row > 0 else (-0.87, -0.93, -0.99, -1.05)
        for s in (1, -1):
            for i, y in enumerate(ys):
                x = jaw_half_width(y, jaw) * 0.72
                hit, hn = k.surface(bvh, Vector((x * s, y, z_in)), ray)
                canine = i == len(ys) - 1
                length = (0.13 if canine else 0.085) * (1.0 if row > 0 else 0.9)
                direction = (ray + hn * 0.25 + Vector((0, -0.15, 0))).normalized()
                teeth.append(k.fang(hit - hn * 0.012 - direction * length * 0.12, direction, Vector((0, 1, 0)), length,
                                    0.036 if canine else 0.03, flat=0.6))
    tb = bmesh.new()
    for b in teeth:
        me = bpy.data.meshes.new("t")
        b.to_mesh(me)
        b.free()
        tb.from_mesh(me)
        bpy.data.meshes.remove(me)
    parts.append(k.part("Teeth", tb, mats["M_Tooth"], label="Mouth"))
    for i, (x, y) in enumerate(((0.05, -0.96), (-0.06, -1.0))):
        top, tn = k.surface(bvh, Vector((x, y, 0.79)), Vector((0, 0, -1)))
        low, ln = k.surface(bvh, Vector((x, y, 0.55)), Vector((0, 0, 1)))
        pts = st.arc_points(top - tn * 0.012, low - ln * 0.012, kinks=4, jitter=0.12, bulge=Vector((0, -0.03, 0)), seed=20 + i)
        parts.append(st.arc(pts, 0.008, mats["M_Arc"], f"MouthArc{i}", "Mouth"))
    return parts


def build_plates(body, mats: dict) -> dict:
    """The armour, as the card: glossy plates standing off the skin, each riding one bone rigidly
    (st.shell_plate), lime bands across the back, a lime helmet, lime plates over the shoulders and
    thighs with a deep blue bolt glowing cyan cut into each, lime bracers round the forearms and shins; and thick yellow claws,
    three a paw."""
    bvh = k.body_bvh(body)
    out: dict = {}

    for i, (y, bone, wrap) in enumerate(((-0.5, "chest", 1.0), (-0.3, "spine", 1.7), (-0.1, "spine", 1.7), (0.1, "hips", 1.3), (0.28, "hips", 0.95))):  # narrower over the shoulder and thigh plates
        inside = Vector((0, y, 0.62))
        top, _ = k.surface(bvh, inside, Vector((0, 0, 1)))
        half_len = 0.094 / (top.z - inside.z)  # each band about 19 cm long at the top, thin seams between them
        bm, _, _ = st.shell_plate(bvh, inside, Vector((0, 0, 1)), Vector((1, 0, 0)), (wrap, half_len), 0.06, grid=(12, 3))
        out.setdefault(bone, []).append(k.part(f"BackPlate{i}", bm, mats["M_PlateLime"], smooth=True, label="Back armour", group="Armour"))
    # a helmet plate over the crown, behind the brow
    bm, _, _ = st.shell_plate(bvh, HEAD + Vector((0, 0.04, 0)), Vector((0, 0.15, 1.0)), Vector((1, 0, 0)), (0.55, 0.3), 0.035, grid=(8, 5))
    out["head"] = [k.part("Helmet", bm, mats["M_PlateLime"], smooth=True, label="Helmet", group="Armour")]
    # the card's bolts look cut into the plates: deep blue, glowing cyan inside
    cut = {"M_Bolt": mats["M_PlateBlue"], "M_BoltCore": mats["M_Arc"]}
    for s, side in ((1, "L"), (-1, "R")):
        m = {"smooth": True, "label": f"{k.side(s)} leg armour", "group": "Armour"}
        for bone, inside, aim, half, seed in ((f"upperarm.{side}", sx((0.16, -0.46, 0.6), s), sx((1.0, -0.15, 0.42), s), (0.46, 0.34), 1),
                                              (f"thigh.{side}", sx((0.1, 0.28, 0.55), s), sx((1.0, 0.15, 0.35), s), (0.5, 0.48), 2)):
            bm, top, n = st.shell_plate(bvh, inside, aim, Vector((0, 1, 0)), half, 0.035)
            down = (Vector((0, 0, -1)) + n * n.z).normalized()  # straight down along the plate (in its plane: on_plate keeps any lift off it)
            fwd = n.cross(down).normalized()
            size = 0.26
            bolt = st.bolt(top - down * size * 0.5 + n * 0.006, down, fwd, size, size * 0.4, cut, f"PlateBolt{side}{seed}",
                           f"{k.side(s)} plate bolts", "Plate bolts", kinks=2, swing=0.7, thickness=0.02, seed=seed, normal=n)
            st.on_plate(bolt, bm, n, top)
            out.setdefault(bone, []).extend([k.part(f"Plate{side}{seed}", bm, mats["M_PlateLime"], **m)] + bolt)
        for bone, a, b, aim in ((f"forearm.{side}", FRONT[1], FRONT[2], (1.0, -0.4, 0.0)), (f"shin.{side}", HIND[1], HIND[2], (1.0, 0.3, 0.0))):
            axis = sx(b, s) - sx(a, s)
            bm, _, _ = st.shell_plate(bvh, sx(a, s).lerp(sx(b, s), 0.5), sx(aim, s), axis, (0.55, 1.15), 0.025, grid=(5, 8))
            out.setdefault(bone, []).append(k.part(f"Bracer{bone}", bm, mats["M_PlateLime"], **m))
        for leg, centre, bone in (("front", sx((0.32, -0.62, 0.06), s), f"frontpaw.{side}"), ("back", sx((0.27, 0.3, 0.055), s), f"hindpaw.{side}")):
            for j, dx in enumerate((-0.07, 0.0, 0.07)):
                d = Vector((dx * s * 0.6, -1.0, 0.18))  # tipped up: the curl brings the tips down, and lower they cut the ground
                loc, _ = k.surface(bvh, centre + Vector((dx * s, 0, 0.04)), d)
                root, tip = k.two_tone_claw(loc - d.normalized() * 0.035, d, 0.11, 0.035, 0.8, Vector((0, 0, -1)), root=0.35)
                m = {"smooth": True, "label": f"{k.side(s)} {leg} claws", "group": "Claws"}
                out.setdefault(bone, []).extend([k.part(f"Claw{leg}{side}{j}", root, mats["M_ClawRoot"], **m),
                                                 k.part(f"ClawTip{leg}{side}{j}", tip, mats["M_Claw"], **m)])
    return out


def build_tail(mats: dict) -> dict:
    """Crackles off the tail's plume."""
    arcs = []
    for i, (a, b) in enumerate((((0.05, 0.84, 1.3), (0.26, 0.98, 1.6)), ((-0.05, 0.86, 1.25), (-0.3, 1.06, 1.42)))):
        arcs.append(st.arc(st.arc_points(Vector(a), Vector(b), kinks=5, jitter=0.12, seed=40 + i), 0.009, mats["M_Arc"], f"TailArc{i}", "Tail crackles", "Tail"))
    return {"tail.3": arcs}


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.34, 0.64), (0, 0.0, 0.68), (0, -0.4, 0.74), (0, -0.58, 0.78), (0, -0.7, 0.8), (0, -1.12, 0.74)]
EARS = [(f"ear.{side}", tuple(sx(EAR_BASE, s)), tuple(sx(EAR_TIP, s)), "head") for s, side in ((1, "L"), (-1, "R"))]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, TAIL, EARS)
TAIL_BONES = k.tail_bones(SPECS)
GROUND = 0.06
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90  # 3 s


def idle_pose(t: float) -> tuple:
    """A slow growling breath, the head low and swaying as it watches, the tail flickering."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.2 * math.sin(w + 0.4), 0),
        "spine": (1.2 * b, 0, 0),
        "chest": (-1.8 * b, -1.0 * math.sin(w + 0.4), 0),
        "neck": (2.0 * math.sin(w + 0.8), 0, 4.0 * math.sin(w - 0.3)),
        "head": (-2.5 * math.sin(2 * w + 1.0), 2.0 * math.sin(w), 5.0 * math.sin(w - 0.6)),
        "ear.L": (0, 0, 4 * math.sin(2 * w)), "ear.R": (0, 0, -4 * math.sin(2 * w + 0.4)),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (5.0 * math.sin(2 * w - 0.6 * i), 0, 9 * math.sin(w - 0.7 * i))
    loc = {"hips": (0, 0, -0.006 * (1 - math.cos(2 * w)) / 2)}
    scale = {}
    return rot, loc, scale


ATTACK_FRAMES = 48
ATTACK_KEYS = [
    (0, {}, {}, {}),
    # anticipation: it sinks back onto its haunches, head drawn in, ears flat
    (12, {"hips": (-4, 0, 0), "chest": (-2, 0, 0), "neck": (10, 0, 0), "head": (-8, 0, 0),
          "ear.L": (-15, 0, 0), "ear.R": (-15, 0, 0)},
     {"hips": (0, 0.02, -0.035)}, {}),
    # the lunge: head and chest thrust forward, a snapping bite
    (17, {"hips": (6, 0, 0), "chest": (-8, 0, 0), "neck": (-18, 0, 0), "head": (10, 0, 0),
          "upperarm.L": (-18, 0, 0), "forearm.L": (10, 0, 0)},
     {"hips": (0, -0.07, 0.02)}, {"head": 1.04}),
    # overshoot
    (20, {"hips": (7, 0, 0), "chest": (-6, 0, 0), "neck": (-22, 0, 0), "head": (14, 0, 0),
          "upperarm.L": (-14, 0, 0), "forearm.L": (8, 0, 0)},
     {"hips": (0, -0.085, 0.0)}, {}),
    (25, {"hips": (3, 0, 0), "neck": (-10, 0, 3), "head": (4, 0, -6)}, {"hips": (0, -0.07, -0.012)}, {}),
    # backs off, settling past rest
    (34, {"hips": (-1, 0, 0), "neck": (3, 0, 0), "head": (-2, 0, 0)}, {"hips": (0, -0.02, -0.01)}, {}),
    (41, {"neck": (-1, 0, 0)}, {"hips": (0, 0.005, 0.003)}, {}),
    (48, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.1": (2.0, -1.0, 0.0), "tail.2": (4.0, -1.1, 0.0), "tail.3": (6.0, -1.0, 0.0)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-3, 0, 2), "chest": (-6, 0, 5), "neck": (-12, 0, 6), "head": (-12, 0, -8), "ear.L": (-20, 0, 0), "ear.R": (-20, 0, 0)},
     {"hips": (0, 0.05, -0.03)}, {}),
    (9, {"hips": (-2, 0, 0), "chest": (-3, 0, 2), "neck": (-4, 0, 2), "head": (-3, 0, -2)}, {"hips": (0, 0.04, -0.02)}, {}),
    (15, {"chest": (2, 0, 0), "neck": (2, 0, 0), "head": (1, 0, 0)}, {"hips": (0, 0.006, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


WALK_FRAMES = 27


def walk_pose(t: float) -> tuple:
    """A heavy prowling trot on the spot: big shoulders rolling, the head low."""
    rot, loc, scale = k.quad_walk(t, swing=18, fold=30, bob=0.014, sink=0.016, tail=TAIL_BONES, tail_swing=10, roll=3)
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
    body = k.soft_body("Voltjaw", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.55, ao=0.5, top=0.08, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.5)
    face = build_face(body, mats)
    plates = build_plates(body, mats)
    tail = build_tail(mats)
    rig = k.build_rig("Voltjaw", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {**plates, "head": face + plates["head"], **tail})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + [p for ps in plates.values() for p in ps] + [p for ps in tail.values() for p in ps])


main()
