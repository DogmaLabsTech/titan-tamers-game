"""Builds Crownadon (the golden cosmic legend at the top of the ladder) in headless Blender and exports
it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_crownadon.py -- \
      --out assets/titans/crownadon.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the ladder titans' extra parts in ladder_kit.py; the recipe is
docs/titan-bar.md.

From the card: a towering golden kaiju standing upright on thick legs: a broad chest of big rounded
armour plates, a belly of wide horizontal plates, short strong arms with claws, a long heavy tail
sweeping round behind with a ridge of plates; a friendly dragon head with a long smiling snout, a
dark eye, and a crown of pale crystal spikes; two great golden feathered wings raised high from its
back, glowing and dusted with starlight sparkles. All of it gold, from pale yellow to deep amber in the
grooves. About 4 m to the wing tips (3 m to the crown) (a stage 3 titan; it evolves from nothing); front faces -Y.
The sparkles glow (titan_kit.bake_glow).

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: breathing, the
wings slowly lifting, the tail swaying), `attack` (1.6 s: "smash": it rears back with the wings spread
wide and slams its arms down, the wings beating forward), `hit` (0.8 s) and `walk` (1.3 s: a
stomping stride, the tail swinging).
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import ladder_kit as lk  # noqa: E402

TITAN_ID = "crownadon"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.03, 0.015, 0.005), 0.3, 0.0, 0.0),  # the card's dark eye
    "M_Pupil": ((0.004, 0.003, 0.002), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 0.8),
    "M_Dark": ((0.06, 0.025, 0.004), 0.6, 0.0, 0.0),
    "M_Plate": ((0.7, 0.34, 0.01), 0.45, 0.4, 0.0),  # golden plates (deeper than the card: the game's light lifts it)
    "M_Armour": ((0.66, 0.4, 0.01), 0.62, 0.25, 0.0),  # the belly, chest and shoulder armour plates
    "M_Feather": ((0.8, 0.48, 0.01), 0.7, 0.2, 0.1),  # the card's wings glow: pale gold, lit from inside
    "M_FeatherDark": ((0.62, 0.34, 0.0), 0.7, 0.2, 0.07),
    "M_Covert": ((0.5, 0.27, 0.0), 0.72, 0.25, 0.04),
    "M_Spark": ((1.0, 0.95, 0.75), 0.3, 0.0, 2.0),  # starlight sparkles on the feathers
    "M_Crystal": ((0.5, 0.3, 1.0), 0.35, 0.0, 0.15),  # the lilac crystal crest
    "M_Claw": ((0.85, 0.7, 0.35), 0.4, 0.0, 0.0),
}
GOLD = Vector((0.52, 0.31, 0.0))
GOLD_DARK = Vector((0.34, 0.17, 0.0))
BELLY = (0.7, 0.45, 0.0)
SPARK = (1.0, 0.92, 0.6)

HEAD = Vector((0.0, -0.32, 2.32))
SNOUT = Vector((0.0, -0.68, 2.22))
ARM = [(0.42, -0.12, 1.72), (0.6, -0.2, 1.42), (0.56, -0.42, 1.28), (0.54, -0.55, 1.2)]  # shoulder, elbow, wrist, fingertips
LEG = [(0.34, 0.08, 0.86), (0.42, -0.1, 0.5), (0.4, 0.04, 0.14), (0.4, -0.3, 0.03)]  # hip, knee, ankle, toe
HAND = (0.55, -0.48, 1.24)
FOOT = (0.4, -0.12, 0.09)
TAIL = [((0, 0.36, 0.84), 0.32), ((0.06, 0.78, 0.6), 0.27), ((0.22, 1.12, 0.45), 0.21), ((0.48, 1.32, 0.38), 0.16),
        ((0.78, 1.36, 0.38), 0.12), ((1.02, 1.24, 0.46), 0.08), ((1.16, 1.02, 0.58), 0.05)]
WROOT = [(0.22, 0.26, 1.88), (0.7, 0.42, 2.3), (1.12, 0.46, 2.72)]  # wing root, elbow, wrist (+X side)
TRI_BUDGET_BODY = 6200
VOXEL = 0.01
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Hips", [((0, 0.1, 0.9), (0.48, 0.4, 0.32))])
    blobs += k.labelled("Belly", [((0, -0.06, 1.22), (0.52, 0.46, 0.46))])
    blobs += k.labelled("Chest", [((0, -0.08, 1.68), (0.5, 0.4, 0.36))])
    blobs += k.labelled("Neck", k.chain((0, -0.06, 1.85), tuple(HEAD), 0.28, 0.24, 2))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.36, 0.34, 0.3))])  # as big as the card's
    blobs += k.labelled("Snout", [(tuple(SNOUT), (0.22, 0.31, 0.17))])
    blobs += k.labelled("Snout", [(tuple(SNOUT + Vector((0, -0.04, -0.14))), (0.18, 0.24, 0.1))])  # the lower jaw
    for s in (1, -1):  # brow ridges over the eyes
        blobs += k.labelled("Head", [(tuple(sx((0.15, -0.46, 2.47), s)), (0.1, 0.11, 0.08))])
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(arm, [(tuple(sx(ARM[0], s)), (0.2, 0.2, 0.2))], "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.16, 0.13, 2), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.13, 0.11, 2), "Arms")
        blobs += k.labelled(f"{k.side(s)} hand", [(tuple(sx(HAND, s)), (0.12, 0.13, 0.09))], "Hands")
        blobs += k.labelled(leg, [(tuple(sx(LEG[0], s)), (0.27, 0.27, 0.27))], "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.25, 0.2, 2), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.19, 0.16, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx(FOOT, s)), (0.18, 0.26, 0.1))], "Feet")
    blobs += k.labelled("Tail", k.path_chain(TAIL, 3))
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(GOLD.lerp(GOLD_DARK, k.smoothstep(0.0, 0.8, n.y) * 0.4 + k.smoothstep(-0.4, -0.9, n.z) * 0.2))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the plated belly (front-facing, a soft oval); G: the chest plates above it; B: unused."""
    oval = Vector((co.x / 0.36, 0.0, (co.z - 1.15) / 0.42)).length
    belly = k.smoothstep(-0.1, -0.5, n.y) * k.smoothstep(1.05, 0.9, oval)
    chest_oval = Vector((co.x / 0.5, 0.0, (co.z - 1.68) / 0.24)).length
    chest = k.smoothstep(-0.1, -0.5, n.y) * k.smoothstep(1.05, 0.85, chest_oval)
    return (belly, chest, 0.0)


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.15, amount=0.15)
    sh.scales(1.0, size=0.13, dark=0.3, depth=0.012, jitter=0.2)  # rounded armour plates all over
    sh.region(0, BELLY, line_dark=0.45, line_width=0.04, width=0.15)
    sh.chevrons(sh.edge(0, 0.15), spacing=0.12, slope=0.1, dark=0.4, depth=0.016, line=0.1)  # wide belly plates
    sh.scales(sh.edge(1, 0.2), size=0.22, dark=0.45, depth=0.02, jitter=0.1)  # big chest plates
    sh.glow_spots(1.0, size=0.14, radius=0.15, colour=SPARK, glow=(1.0, 0.85, 0.4), hot=(1.0, 1.0, 0.85))  # starlight sparkles


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_head(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, sx((0.14, -0.46, 2.38), s), Vector((0.55 * s, -0.8, 0.15)), mats, s, size=(0.09, 0.095),
                               lid_width=0.01, slant=-6, sink=0.008)
        loc, nrm = k.surface(bvh, SNOUT + Vector((0.06 * s, -0.18, 0.06)), Vector((0.3 * s, -1.0, 0.5)))
        parts.append(k.part(f"Nostril{s}", k.ellipsoid(loc - nrm * 0.008, Vector((0.022, 0.016, 0.014)), (10, 5)), mats["M_Dark"],
                            smooth=True, label="Nostrils"))
    # the smile: a dark line along the mouth, curling up at the corners
    for s in (1, -1):
        pts = []
        for j in range(6):
            t = j / 5
            p, _ = k.surface(bvh, SNOUT + Vector((0.0, 0.07 - 0.32 * (1 - t), -0.07 + 0.06 * t ** 2)),
                             Vector((s * (0.25 + 0.75 * t), -0.6 * (1 - t), 0.0)))
            pts.append(p)
        parts.append(k.part(f"Smile{s}", k.tube(pts, [0.012] * len(pts), 5), mats["M_Dark"], smooth=True, label="Smile"))
    # the crest: a fan of lilac crystal spikes over the head, tallest in the middle, and a row of
    # smaller ones running back down the head behind it
    crest = [(0.0, 0.0, 0.44, 0.07), (0.09, 0.02, 0.36, 0.06), (-0.09, 0.02, 0.36, 0.06), (0.18, 0.05, 0.26, 0.05),
             (-0.18, 0.05, 0.26, 0.05), (0.25, 0.09, 0.17, 0.04), (-0.25, 0.09, 0.17, 0.04),
             (0.05, 0.16, 0.22, 0.045), (-0.05, 0.16, 0.22, 0.045), (0.0, 0.26, 0.16, 0.04)]
    for i, (x, y, h, r) in enumerate(crest):
        loc, nrm = k.surface(bvh, HEAD + Vector((x, y, 0.0)), Vector((x * 2.2, 0.1 + y * 3.0, 1.0)))
        parts.append(k.part(f"Crown{i}", lk.crystal(loc - nrm * 0.03, Vector((x * 1.6, 0.15 + y * 2.0, 1.0)), h, r, sides=5,
                                                     lean=x), mats["M_Crystal"], label="Crown", group="Crystal"))
    return parts


def build_plates(body, mats: dict) -> list:
    """A ridge of golden plates down the back of the neck and along the tail, standing up from the skin,
    smaller towards the tail tip; one joined part that follows the skin under each plate."""
    bvh = k.body_bvh(body)
    bms = []
    for (y, z, size) in ((0.12, 2.1, 0.08), (0.2, 1.85, 0.1), (0.3, 1.55, 0.11), (0.36, 1.25, 0.11)):
        hit, hn = k.surface(bvh, Vector((0, y - 0.3, z)), Vector((0, 1.0, 0.25)))
        bms.append(k.fang(hit - hn * 0.02, hn, Vector((0, 0, 1)), size * 1.2, size * 0.9, flat=0.4))
    path = k.path_chain(TAIL, 2)
    for i in range(1, len(path) - 2):
        c, r = Vector(path[i][0]), path[i][1][0]
        along = (Vector(path[i + 1][0]) - c).normalized()
        up = (Vector((0, 0, 1)) - along * along.z).normalized()
        hit, hn = k.surface(bvh, c, up)
        size = 0.05 + 0.5 * r
        along = Matrix.Rotation(math.radians(5 if i % 2 else -5), 3, hn) @ along  # neighbours never share a plane
        bms.append(k.fang(hit - hn * (0.02 + 0.004 * (i % 2)), hn, along, size * 1.1, size * 0.8, flat=0.4))
    return [k.part("Plates", lk.join(bms, "back plates"), mats["M_Plate"], label="Back plates", group="Plates")]


def wing(s: int, mats: dict) -> list:
    """One great raised golden wing on side s, a fan of separate thick feathers (the card's wing is
    layered feathers, never a sheet): a bone arm from the back, long primaries fanning up from the
    wrist, secondaries hanging from the arm, a front row of shorter coverts over their roots, a quill
    joining each feather to the arm, and starlight sparkles set in the primaries."""
    side = k.side(s)
    w = {"label": f"{side} wing", "group": "Wings", "smooth": True}
    root, elbow, wrist = (sx(p, s) for p in WROOT)
    back = Vector((0, 1, 0.15)).normalized()
    arm = lambda t: root.lerp(elbow, t * 2) if t < 0.5 else elbow.lerp(wrist, t * 2 - 1)  # noqa: E731
    parts = [k.part(f"WingArm{s}", k.tube([root, elbow, wrist], [0.085, 0.07, 0.055], 8), mats["M_Covert"], **w)]
    rows = []  # (base, direction, length, width, thickness, depth, row)
    for i in range(8):  # primaries from the wrist, fanning from straight up to out and down
        a = math.radians(92 - 15 * i)
        rows.append((wrist, Vector((math.cos(a) * s, 0.12, math.sin(a))).normalized(), 1.25 - 0.07 * i, 0.32, 0.085,
                     0.03 + 0.05 * i, "p"))
    for j in range(6):  # secondaries along the arm, hanging out and down
        t = (j + 0.8) / 6.6
        rows.append((arm(t * 0.9), Vector((0.45 * s, 0.15, -1.0)).normalized(), 0.45 + 0.35 * t, 0.28, 0.075,
                     -0.03 - 0.05 * j, "s"))
    for j in range(7):  # the front row: short coverts over the roots, following the fan
        t = (j + 0.5) / 7
        a = math.radians(70 - 22 * j)
        rows.append((arm(0.45 + 0.55 * t), Vector((math.cos(a) * s * 0.8, 0.1, math.sin(a))).normalized(), 0.42, 0.24, 0.07,
                     -0.09 - 0.045 * j, "c"))
    light, dark, cov, quills, sparks = [], [], [], [], []
    for i, (base, d, ln, wd, th, depth, row) in enumerate(rows):
        flat = back
        start = base + d * 0.04 + back * depth
        bm = lk.feather(start, d, flat, ln, wd, th, curl=0.05)
        (cov if row == "c" else light if i % 2 == 0 else dark).append(bm)
        quills.append(k.tube([base + back * (depth * 0.5) - d * 0.01 * (i % 5), base + d * 0.16 + back * depth],
                             [0.03, 0.022], 5))  # joins the stacked feather to the arm
        if row == "p":  # two sparkles half sunk in the front face of each primary
            nrm = (flat - d * flat.dot(d)).normalized()
            for t in (0.45, 0.75) if i % 2 == 0 else (0.6,):
                c = start + d * (ln * t) + nrm * (0.05 * ln * t * t) - nrm * (th * 0.5 * (1.0 - 0.6 * t))
                sparks.append(k.ellipsoid(c, Vector((0.032, 0.032, 0.032)), (4, 2), k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()))
    for name, bms, mat in (("Feathers", light, "M_Feather"), ("FeathersDark", dark, "M_FeatherDark"),
                           ("Coverts", cov + quills, "M_Covert"), ("Sparkles", sparks, "M_Spark")):
        parts.append(k.part(f"{name}{s}", lk.join(bms, f"{name}{s}"), mats[mat], **w))
    return parts


def build_armour(body, mats: dict) -> dict:
    """The card's golden armour, each plate riding its bone: two big plates over the chest, the belly
    a plastron of plates in two columns, a rounded plate on each shoulder."""
    bvh = k.body_bvh(body)
    out: dict = {"skin": []}  # the chest and belly plates bend with the skin under them
    m = mats["M_Armour"]
    for s, side in ((1, "L"), (-1, "R")):
        out["skin"].append(k.part(f"Pec{side}", lk.slab_on(bvh, sx((0.2, -0.1, 1.66), s), Vector((0.3 * s, -1.0, 0.15)),
                                                            (0.22, 0.16, 0.055), sides=6, seed=3 + s, spin=-10 * s),
                                    m, label="Chest plates", group="Armour"))
        for j, z in enumerate((1.44, 1.26, 1.08, 0.92)):
            out["skin"].append(k.part(f"Belly{side}{j}", lk.slab_on(bvh, sx((0.12, -0.1, z), s), Vector((0.25 * s, -1.0, -0.1 * (z < 1.0))),
                                                                  (0.12 - 0.012 * (j == 3), 0.075, 0.045), sides=6, seed=20 + j * 3 + s,
                                                                  bevel=0.8),
                                    m, label="Belly plates", group="Armour"))
        out[f"upperarm.{side}"] = [k.part(f"Shoulder{side}", lk.slab_on(bvh, sx(ARM[0], s), Vector((0.8 * s, -0.25, 0.6)),
                                                                         (0.19, 0.17, 0.06), sides=7, seed=40 + s),
                                          m, label=f"{k.side(s)} shoulder plate", group="Armour")]
    return out


def build_claws(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    out: dict = {}
    for s, side in ((1, "L"), (-1, "R")):
        hand = []
        for j, dx in enumerate((-0.06, 0.0, 0.06)):
            d = Vector((dx * s * 2, -1.0, -0.5))
            loc, _ = k.surface(bvh, sx(HAND, s) + Vector((dx * s, 0, 0)), d)
            hand.append(k.part(f"HandClaw{side}{j}", k.claw(loc - d.normalized() * 0.015, d, 0.09, 0.03, rings=4), mats["M_Claw"],
                               smooth=True, label=f"{k.side(s)} hand claws", group="Claws"))
        out[f"hand.{side}"] = hand
        toes = []
        for j, dx in enumerate((-0.1, 0.0, 0.1)):
            d = Vector((dx * s * 1.5, -1.0, 0.1))
            loc, _ = k.surface(bvh, sx(FOOT, s) + Vector((dx * s, 0, 0)), d)
            toes.append(k.part(f"ToeClaw{side}{j}", k.claw(loc - d.normalized() * 0.02 + Vector((0, 0, 0.015)), d, 0.1, 0.035, rings=4),
                               mats["M_Claw"], smooth=True, label=f"{k.side(s)} toe claws", group="Claws"))
        out[f"foot.{side}"] = toes
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.08, 0.84), (0, 0.0, 1.2), (0, -0.06, 1.66), (0, -0.1, 1.92), tuple(HEAD + Vector((0, 0.05, -0.12))),
         tuple(HEAD + Vector((0, -0.3, 0.15)))]
WING_SPECS = [(f"wing.{side}", tuple(sx(WROOT[0], s)), tuple(sx(WROOT[2], s)), "chest") for s, side in ((1, "L"), (-1, "R"))]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG, tail=[p for p, _ in TAIL], extra=WING_SPECS)
TAILB = k.tail_bones(SPECS)
GROUND = 0.06
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Breathing, the head held proud, the wings slowly lifting and settling, the tail swaying."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "spine": (1.0 * b, 0, 1.0 * math.sin(w - 0.3)), "chest": (-1.5 * b, 0, -1.0 * math.sin(w - 0.3)),
        "neck": (2.0 * math.sin(w + 0.6), 0, 2.0 * math.sin(w - 0.4)),
        "head": (-2.0 * math.sin(w + 1.0), 2.0 * math.sin(w + 0.2), 3.0 * math.sin(w - 0.8)),
        "upperarm.L": (4 * math.sin(w - 0.8), 0, 0), "upperarm.R": (4 * math.sin(w - 1.0), 0, 0),
        "wing.L": (0, 6 * math.sin(w - 0.5), 3 * math.sin(w - 0.5)), "wing.R": (0, -6 * math.sin(w - 0.5), -3 * math.sin(w - 0.5)),
    }
    for i, bone in enumerate(TAILB, start=1):
        rot[bone] = (1.0 * math.sin(w - 0.5 * i), 0, 4.0 * math.sin(w - 0.55 * i))
    return rot, {"hips": (0, 0, -0.008 * (1 - math.cos(w)) / 2)}, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 48
ATTACK_KEYS = [  # rear back with the wings spread and arms raised, slam the arms down, the wings beating forward, settle
    (0, {}, {}, {}),
    (14, {"spine": (-6, 0, 0), "chest": (-9, 0, 0), "neck": (-6, 0, 0), "head": (-8, 0, 0),
          "upperarm.L": (-70, 0, -20), "upperarm.R": (-70, 0, 20), "forearm.L": (-30, 0, 0), "forearm.R": (-30, 0, 0),
          "wing.L": (-15, -20, 0), "wing.R": (-15, 20, 0), "tail.1": (-6, 0, 0)},
     {"hips": (0, 0.05, -0.02)}, {}),
    (22, {"spine": (10, 0, 0), "chest": (14, 0, 0), "neck": (8, 0, 0), "head": (10, 0, 0),
          "upperarm.L": (40, 0, 0), "upperarm.R": (40, 0, 0), "forearm.L": (-10, 0, 0), "forearm.R": (-10, 0, 0),
          "wing.L": (20, 30, 0), "wing.R": (20, -30, 0), "tail.1": (8, 0, 0)},
     {"hips": (0, -0.06, -0.07)}, {}),
    (26, {"spine": (11, 0, 0), "chest": (15, 0, 0), "neck": (9, 0, 0), "head": (11, 0, 0),
          "upperarm.L": (44, 0, 0), "upperarm.R": (44, 0, 0), "forearm.L": (-8, 0, 0), "forearm.R": (-8, 0, 0),
          "wing.L": (22, 34, 0), "wing.R": (22, -34, 0), "tail.1": (9, 0, 0)},
     {"hips": (0, -0.065, -0.08)}, {}),
    (36, {"spine": (3, 0, 0), "chest": (4, 0, 0), "head": (3, 0, 0), "wing.L": (4, 6, 0), "wing.R": (4, -6, 0)},
     {"hips": (0, -0.02, -0.02)}, {}),
    (43, {"head": (-1, 0, 0), "wing.L": (0, -2, 0), "wing.R": (0, 2, 0)}, {"hips": (0, 0, -0.004)}, {}),
    (48, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"spine": (-5, 0, 3), "chest": (-7, 0, 5), "neck": (-6, 0, 5), "head": (-10, 0, -8),
         "upperarm.L": (0, -12, 0), "upperarm.R": (0, 12, 0), "wing.L": (0, -15, 0), "wing.R": (0, 15, 0)},
     {"hips": (0, 0.04, -0.03)}, {}),
    (10, {"spine": (-3, 0, 2), "chest": (-4, 0, 3), "head": (-4, 0, -3), "wing.L": (0, -5, 0), "wing.R": (0, 5, 0)},
     {"hips": (0, 0.025, -0.02)}, {}),
    (17, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 39


def walk_pose(t: float) -> tuple:
    """A stomping stride, the body rolling over each foot, the tail swinging, the wings bobbing."""
    rot, loc, scale = k.biped_walk(t, swing=16, fold=32, bob=0.02, sink=0.035, arm_swing=10, sway=0.035, tail=TAILB, tail_swing=7)
    w = 2 * math.pi * t
    rot["wing.L"] = (0, -4 * (0.5 - 0.5 * math.cos(2 * w)), 0)
    rot["wing.R"] = (0, 4 * (0.5 - 0.5 * math.cos(2 * w)), 0)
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
    body = k.soft_body("Crownadon", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.75, ao=0.55, top=0.0, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.0)
    head = build_head(body, mats)
    plates = build_plates(body, mats)
    armour = build_armour(body, mats)
    wings = {f"wing.{side}": wing(s, mats) for s, side in ((1, "L"), (-1, "R"))}
    claws = build_claws(body, mats)
    rig = k.build_rig("Crownadon", SPECS)
    k.skin_body(body, rig)
    k.merge_groups(body, {"wing.L": "chest", "wing.R": "chest"})  # the wings carry only their feathers, never skin
    k.attach_parts(body, {"head": head, "skin": plates, **wings, **claws})
    k.attach_parts(body, armour)  # each plate follows the skin under it
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, head + plates + [p for ps in armour.values() for p in ps] + [p for ps in wings.values() for p in ps] + [p for ps in claws.values() for p in ps])


main()
