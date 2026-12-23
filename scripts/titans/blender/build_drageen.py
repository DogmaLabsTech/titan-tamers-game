"""Builds Drageen (the tall, winged dragon) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_drageen.py -- \
      --out assets/titans/drageen.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out drageen.parts.json]
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a tall, thin blue dragon covered in red and dark blue spots, a yellow leaf-shaped
belly with dark veins, big round black eyes and a smile, pointed ears and a red crest of spikes,
thin arms with grey claws held up, long legs with red-clawed toes, a long tail ending in a red
flame, and yellow wings on blue spars with red tips. Its idle flaps the wings slowly; its move
`attack` raises them and sweeps a gust forward. About 2.0 m to the wing tips; front faces -Y.

The look follows docs/art-style.md: the card's big round head and eyes (a bold lid line
over each), legs with thighs, knees and calves and big feet, a smooth relaxed skin with soft shade
baked into the paint, wings as softly cupped skins (thick at the spars, thin at a rounded rim),
round spars, crest and flame, and moves with weight sampled on every frame with the
feet held where they stand: `idle` (breathing, slow wing beats with the tail and head following),
`attack` (a crouch with the wings drawn high and back, a fast forward sweep, overshoot and settle),
`hit` and `walk` (a long-legged stride on the spot).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "drageen"
## Shape knobs (titan_kit, "Shape knobs"): each default is the number the committed model is built with.
KNOBS = [
    k.knob("wing_span", "Wing span", "Wings", 1.0, 0.8, 1.2, "x"),
    k.knob("tail_length", "Tail length", "Tail", 1.0, 0.8, 1.25, "x"),
    k.knob("crest_length", "Crest length", "Crest", 1.0, 0.7, 1.4, "x"),
    k.knob("ear_length", "Ear length", "Ears", 0.17, 0.13, 0.18, "m"),
    k.knob("belly_roundness", "Belly roundness", "Belly", 1.0, 0.9, 1.15, "x"),
    k.knob("tail_flame_size", "Tail flame size", "Tail flame", 1.0, 0.85, 1.3, "x"),
]
K = k.knob_values(TITAN_ID, KNOBS)
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Membrane": ((1.0, 0.72, 0.04), 0.75, 0.0, 0.05),
    "M_Spar": ((0.03, 0.25, 0.80), 0.7, 0.0, 0.0),
    "M_Red": ((0.75, 0.02, 0.06), 0.7, 0.0, 0.1),
    "M_Claw": ((0.30, 0.31, 0.34), 0.35, 0.3, 0.0),
    "M_Eye": ((0.006, 0.006, 0.01), 0.6, 0.0, 0.0),  # matte: the toon shine would paint a pale iris
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.01, 0.02, 0.06), 0.8, 0.0, 0.0),
    "M_Skin": ((0.05, 0.32, 0.85), 0.75, 0.0, 0.0),  # flat body blue for the ears
    "M_FlameRed": ((0.62, 0.035, 0.03), 0.6, 0.0, 0.45),
    "M_FlamePink": ((0.95, 0.12, 0.22), 0.6, 0.0, 0.6),
    "M_FlameYellow": ((1.0, 0.62, 0.08), 0.6, 0.0, 0.8),
}
BLUE = Vector((0.05, 0.32, 0.88))
BLUE_BACK = Vector((0.025, 0.2, 0.65))
LEAF = (1.0, 0.70, 0.03)
SPOT_RED = (0.80, 0.05, 0.16)
SPOT_BLUE = (0.015, 0.09, 0.42)

HEAD = Vector((0.0, -0.03, 1.62))
SNOUT = Vector((0.0, -0.16, 1.565))
ARM = [(0.19, 0.0, 1.31), (0.35, -0.02, 1.10), (0.47, -0.07, 1.20)]  # shoulder, elbow, wrist (+X)
LEG = [(0.10, 0.02, 0.80), (0.12, -0.03, 0.43), (0.13, 0.03, 0.11)]  # hip, knee, ankle
TAIL = [((0.0, 0.14, 0.80), 0.075), ((0.12, 0.30, 0.66), 0.055), ((0.28, 0.40, 0.52), 0.045),
        ((0.44, 0.44, 0.48), 0.04), ((0.58, 0.44, 0.56), 0.035)]
TAIL = [(k.stretched(TAIL[0][0], p, K["tail_length"]), r) for p, r in TAIL]  # the knob stretches it from its root
WING_ROOT = (0.11, 0.13, 1.33)
WRIST = (0.52, 0.24, 1.88)
TIPS = [(1.00, 0.28, 1.70), (0.92, 0.27, 1.30), (0.56, 0.22, 1.05)]  # wing finger tips, top to bottom
TIPS = [k.stretched(WRIST, t, K["wing_span"]) for t in TIPS]  # the knob reaches them further from the wrist
TRI_BUDGET_BODY = 8200
VOXEL = 0.008
## Rounds of volume-keeping smoothing on the sculpt (titan_kit.remesh_and_sole), as Diamondknite.
RELAX = 14


def sx(p, s: int) -> Vector:
    return Vector((p[0] * s, p[1], p[2]))


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    belly = K["belly_roundness"]
    blobs: list = k.labelled("Belly", [((0, 0.0, 1.04), (0.22 * belly, 0.17 * belly, 0.30))])
    blobs += k.labelled("Chest", [((0, 0.0, 1.27), (0.19, 0.15, 0.15))])
    blobs += k.labelled("Hips", [((0, 0.02, 0.82), (0.17, 0.14, 0.12))])  # pelvis
    blobs += k.labelled("Head", [(tuple(HEAD), (0.21, 0.18, 0.165))])
    blobs += k.labelled("Snout", [(tuple(SNOUT), (0.10, 0.08, 0.065))])
    blobs += k.labelled("Head", [((0, 0.04, 1.71), (0.14, 0.12, 0.08))])  # the round crown
    blobs += k.labelled("Neck", k.chain((0, 0.0, 1.38), (0, -0.02, 1.52), 0.09, 0.085, 2))
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.055, 0.042, 4), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.042, 0.04, 3), "Arms")
        blobs += k.labelled(f"{k.side(s)} hand", [(tuple(sx(ARM[2], s) + Vector((0.02 * s, -0.01, 0.02))), (0.045, 0.035, 0.045))],
                            "Hands")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.09, 0.052, 6), "Legs")  # thigh, slimming to the knee
        blobs += k.labelled(leg, [(tuple(sx(LEG[1], s) + Vector((0, -0.01, 0))), (0.058, 0.058, 0.06))], "Legs")  # knee
        calf = sx(LEG[1], s).lerp(sx(LEG[2], s), 0.35) + Vector((0, 0.012, 0))
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), calf, 0.05, 0.058, 3), "Legs")  # the calf swells a little
        blobs += k.labelled(leg, k.chain(calf, sx(LEG[2], s), 0.058, 0.042, 4), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.135, -0.05, 0.045), s)), (0.06, 0.115, 0.045))], "Feet")
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=6))
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(BLUE.lerp(BLUE_BACK, k.smoothstep(-0.1, 0.8, n.y) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the leaf-shaped belly; G: where spots show (not the leaf, not the face)."""
    f = (co.x / 0.17) ** 2 + ((co.z - 1.03) / 0.27) ** 2
    leaf = min(1.0, max(0.0, 0.5 + (1.0 - f) * 1.6)) * k.smoothstep(-0.03, -0.12, co.y)
    face = k.smoothstep(1.48, 1.52, co.z) * k.smoothstep(-0.08, -0.14, co.y)
    spots = (1.0 - k.smoothstep(0.35, 0.6, leaf)) * (1.0 - face)
    return (leaf, spots, 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, LEAF, line_dark=0.75, line_width=0.06)
    leaf = sh.edge(0)
    sh.chevrons(leaf, spacing=0.07, slope=0.9, dark=0.75, depth=0.002, z0=0.80, line=0.05, centre_line=0.008)
    sh.spots(sh.masks[1], size=0.075, radius=0.2, colour=SPOT_RED, bump=0.001)
    sh.spots(sh.masks[1], size=0.09, radius=0.17, colour=SPOT_BLUE, seed_scale=(1.13, 0.91, 1.07))
    sh.noise(1.0, size=0.2, amount=0.06)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        loc, nrm = k.surface(bvh, HEAD, Vector((0.55 * s, -1.0, 0.35)))
        rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
        eye = {"label": f"{k.side(s)} eye", "group": "Eyes", "smooth": True}
        ear = {"label": f"{k.side(s)} ear", "group": "Ears", "smooth": True}
        parts.append(k.part(f"Eye{s}", k.ellipsoid(loc - nrm * 0.012, Vector((0.066, 0.075, 0.036)), (20, 10), rot), mats["M_Eye"], **eye))
        parts.append(k.part(f"Glint{s}", k.ellipsoid(loc + nrm * 0.022 + Vector((0.016 * s, 0, 0.028)), Vector((0.017,) * 3), (10, 5)),
                            mats["M_Glint"], **eye))
        parts.append(k.part(f"Glint2{s}", k.ellipsoid(loc + nrm * 0.022 + Vector((-0.017 * s, 0, -0.026)), Vector((0.006,) * 3), (8, 4)),
                            mats["M_Glint"], **eye))
        lateral = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
        upward = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        lid, radii = [], []
        for i in range(9):  # a bold dark lid line over the top of the eye, thickest towards the outer corner
            a = math.radians(165 - 145 * i / 8)
            outer = 0.5 + 0.5 * math.cos(a)
            hit, hn = k.surface(bvh, HEAD, loc + (lateral * math.cos(a) * 0.066 + upward * math.sin(a) * 0.076) - HEAD)
            lid.append(hit + hn * 0.003)
            radii.append(0.004 + 0.005 * outer)
        parts.append(k.part(f"Lid{s}", k.tube(lid, radii, 8), mats["M_Dark"], **eye))
        ear_root = HEAD + Vector((0.16 * s, 0.03, 0.06))
        ear_dir = Vector((0.8 * s, 0.1, 0.75))
        ear_length = K["ear_length"]
        grow = ear_length / k.default(KNOBS, "ear_length")  # the red tip keeps its place along a longer or shorter ear
        parts.append(k.part(f"Ear{s}", k.tongue(ear_root, ear_dir, Vector((0, 0, 1)), ear_length, 0.085, curl=0.05, thin=0.4,
                                                 steps=5, sides=10), mats["M_Skin"], **ear))
        parts.append(k.part(f"EarTip{s}", k.tongue(ear_root + ear_dir.normalized() * (0.1 * grow), ear_dir, Vector((0, 0, 1)),
                                                    0.08 * grow, 0.05, curl=0.05, thin=0.5, steps=4, sides=8), mats["M_Red"], **ear))
        loc, nrm = k.surface(bvh, SNOUT, Vector((0.35 * s, -1.0, 0.25)))
        parts.append(k.part(f"Nostril{s}", k.ellipsoid(loc, Vector((0.009, 0.007, 0.006)), (8, 4)), mats["M_Dark"], smooth=True,
                            label="Nose"))
    smile = []
    for i in range(9):
        t = -1 + 2 * i / 8
        hit, n2 = k.surface(bvh, SNOUT + Vector((0, 0.03, -0.01)), Vector((0.85 * t, -1.0, -0.55 + 0.4 * t * t)))
        smile.append(hit + n2 * 0.001)
    parts.append(k.part("Smile", k.tube(smile, 0.005, 6), mats["M_Dark"], smooth=True, label="Mouth"))
    for i, (dx, lean, length) in enumerate(((0.0, 0.0, 0.24), (0.05, 0.4, 0.2), (-0.05, -0.4, 0.2), (0.0, 0.0, 0.16))):
        length *= K["crest_length"]
        root = HEAD + Vector((dx, 0.03 + 0.06 * (i == 3), 0.15))
        d = Vector((lean, 0.25 + 0.4 * (i == 3), 1.0))
        parts.append(k.part(f"Crest{i}", k.tongue(root, d, Vector((1, 0, 0)), length, 0.085, curl=0.18, thin=0.55, steps=6, sides=10),
                            mats["M_Red"], smooth=True, label="Crest"))
    return parts


def build_claws(body, mats: dict) -> dict:
    """Three grey claws on each hand (they ride the hand bones), three red claws on each foot."""
    bvh = k.body_bvh(body)
    out = {}
    for s, side in ((1, "L"), (-1, "R")):
        hand = sx(ARM[2], s) + Vector((0.02 * s, -0.01, 0.02))
        claws = []
        for j, d in enumerate((Vector((0.6 * s, -0.2, 1.0)), Vector((1.0 * s, -0.3, 0.6)), Vector((1.0 * s, -0.4, 0.0)))):
            loc, _ = k.surface(bvh, hand, d)
            claws.append(k.part(f"HandClaw{s}_{j}", k.claw(loc - d.normalized() * 0.012, d, 0.075, 0.016, 0.5), mats["M_Claw"], smooth=True,
                                label=f"{k.side(s)} hand claws", group="Claws"))
        out[f"hand.{side}"] = claws
        foot = sx((0.135, -0.04, 0.04), s)
        toes = []
        for j, dx in enumerate((-0.5, 0.0, 0.5)):
            d = Vector((dx * s * 0.7, -1.0, 0.05))
            loc, _ = k.surface(bvh, foot, d)
            toes.append(k.part(f"Toe{s}_{j}", k.claw(loc - d.normalized() * 0.015, d, 0.1, 0.022, 0.35), mats["M_Red"], smooth=True,
                               label=f"{k.side(s)} toe claws", group="Claws"))
        out[f"foot.{side}"] = toes
    return out


def cupped(centre: Vector, outline: list, back: Vector, thickness: float, rings: int = 6) -> bmesh.types.BMesh:
    """A wing skin: a fan from `centre` (the wrist) to an outline, softly cupped (it billows `back`
    between the wrist and the rim) and thick at the wrist, thinning to a rounded rim of no width, so it
    has no flat faces or hard edges. The outline runs round the wrist (star-shaped from it)."""
    back = back.normalized()
    bm = bmesh.new()
    n = len(outline)

    def point(i: int, j: int, side: int) -> Vector:
        r = j / rings
        p = centre + (Vector(outline[i]) - centre) * r
        billow = 0.06 * math.sin(math.pi * r) * (Vector(outline[i]) - centre).length
        puff = thickness * 0.5 * max(0.0, 1.0 - r * r) ** 0.6
        return p + back * billow + back * side * (puff + 0.0006)

    grid = {side: [[bm.verts.new(point(i, j, side)) for j in range(rings + 1)] for i in range(n)] for side in (1, -1)}
    f, b = grid[1], grid[-1]
    for i in range(n - 1):
        for j in range(rings):
            bm.faces.new((f[i][j], f[i + 1][j], f[i + 1][j + 1], f[i][j + 1]))
            bm.faces.new((b[i][j + 1], b[i + 1][j + 1], b[i + 1][j], b[i][j]))
        bm.faces.new((f[i][rings], f[i + 1][rings], b[i + 1][rings], b[i][rings]))
    for i, flip in ((0, False), (n - 1, True)):  # the two open sides of the fan (along the arm and the body)
        for j in range(rings):
            q = (f[i][j], f[i][j + 1], b[i][j + 1], b[i][j])
            bm.faces.new(q[::-1] if flip else q)
    bmesh.ops.remove_doubles(bm, verts=[f[i][0] for i in range(n)] + [b[i][0] for i in range(n)], dist=1e-5)
    return bm


def wing(s: int, mats: dict) -> list:
    """One wing: a yellow membrane between blue spars (shoulder to wrist, wrist to each finger
    tip), each tip ending in a red claw. The membrane's outline is scalloped between the tips."""
    root, wrist = sx(WING_ROOT, s), sx(WRIST, s)
    tips = [sx(t, s) for t in TIPS]
    body_end = sx((0.10, 0.16, 1.12), s)
    outline = [wrist]
    for a, b in zip(tips, tips[1:] + [body_end]):
        outline.append(a)
        mid = a.lerp(b, 0.5)
        sag = (wrist - mid).normalized() * (a - b).length * 0.18  # the scallop bows towards the wrist
        outline.append(mid + sag)
    outline += [body_end, root]
    normal = (tips[0] - wrist).cross(tips[2] - wrist).normalized() * s  # mirrored vectors flip a cross product
    w = {"label": f"{k.side(s)} wing", "group": "Wings", "smooth": True}
    parts = [k.part(f"Membrane{s}", cupped(wrist, outline[1:], normal, 0.016), mats["M_Membrane"], **w)]
    parts.append(k.part(f"Arm{s}", k.tube([root, root.lerp(wrist, 0.5) + Vector((0, 0, 0.04)), wrist], [0.03, 0.024, 0.02], 8), mats["M_Spar"], **w))
    for i, tip in enumerate(tips):
        parts.append(k.part(f"Spar{s}_{i}", k.tube([wrist, wrist.lerp(tip, 0.5) + normal * 0.012, tip], [0.019, 0.015, 0.011], 8), mats["M_Spar"], **w))
        d = (tip - wrist).normalized()
        parts.append(k.part(f"WingTip{s}_{i}", k.tongue(tip - d * 0.05, d, normal, 0.13, 0.065, curl=0.2, thin=0.5, steps=5, sides=8),
                            mats["M_Red"], **w))
    parts.append(k.part(f"WristClaw{s}", k.claw(wrist - Vector((0, 0, 0.0)), Vector((0.2 * s, -0.2, 1.0)), 0.09, 0.02, 0.4),
                        mats["M_Claw"], **w))
    return parts


def build_tail_flame(mats: dict) -> list:
    tip = Vector(TAIL[-1][0])
    parts = []
    mats_by_layer = ("M_FlameRed", "M_FlamePink", "M_FlameYellow")
    size = K["tail_flame_size"]
    for i, (d, length) in enumerate(((Vector((0.6, 0.0, 1.0)), 0.26), (Vector((1.0, 0.0, 0.5)), 0.22), (Vector((0.2, 0.2, 1.0)), 0.2),
                                     (Vector((1.0, 0.1, 0.0)), 0.18))):
        d = d.normalized()
        view = Vector((0, -1.0, 0.3))
        front = (view - d * view.dot(d)).normalized()
        side = d.cross(front)
        for j in range(3):
            f = 1.0 - 0.27 * j
            base = tip + front * (0.1 * 0.24 * j + 0.006 * i) + side * (0.012 * (i - 1.5)) - d * (0.03 + 0.009 * j + 0.011 * i)  # no two bases share a plane
            parts.append(k.part(f"TailFlame{i}_{j}", k.tongue(base, d, side * (1 if i % 2 else -1), length * f * size, 0.1 * f * size,
                                                                  curl=0.3, thin=0.55, steps=6, sides=8), mats[mats_by_layer[j]],
                                smooth=True, label="Tail flame"))
    return parts


# ---- 4. skeleton and clips -------------------------------------------------------------------
def bone_specs() -> list:
    specs = [
        ("root", (0, 0, 0), (0, 0.25, 0), None),
        ("hips", (0, 0.02, 0.82), (0, 0.01, 1.02), "root"),
        ("spine", (0, 0.01, 1.02), (0, 0.0, 1.22), "hips"),
        ("chest", (0, 0.0, 1.22), (0, 0.0, 1.38), "spine"),
        ("neck", (0, 0.0, 1.38), (0, -0.02, 1.52), "chest"),
        ("head", (0, -0.02, 1.52), (0, -0.03, 1.74), "neck"),
    ]
    for s, side in ((1, "L"), (-1, "R")):
        specs += [
            (f"upperarm.{side}", tuple(sx(ARM[0], s)), tuple(sx(ARM[1], s)), "chest"),
            (f"forearm.{side}", tuple(sx(ARM[1], s)), tuple(sx(ARM[2], s)), f"upperarm.{side}"),
            (f"hand.{side}", tuple(sx(ARM[2], s)), tuple(sx((0.53, -0.09, 1.28), s)), f"forearm.{side}"),
            (f"thigh.{side}", tuple(sx(LEG[0], s)), tuple(sx(LEG[1], s)), "hips"),
            (f"shin.{side}", tuple(sx(LEG[1], s)), tuple(sx(LEG[2], s)), f"thigh.{side}"),
            (f"foot.{side}", tuple(sx(LEG[2], s)), tuple(sx((0.135, -0.14, 0.03), s)), f"shin.{side}"),
            (f"wing.{side}", tuple(sx(WING_ROOT, s)), tuple(sx(WRIST, s)), "chest"),
        ]
    parent = "hips"
    for i in range(len(TAIL) - 1):
        specs.append((f"tail.{i + 1}", TAIL[i][0], TAIL[i + 1][0], parent))
        parent = f"tail.{i + 1}"
    return specs


# ---- 5. clips (docs/art-style.md, Movement) ----------------------------------------------------
# Long legs on small feet: the feet are held where they stand (LEGS, titan_kit.plant_feet); the wings
# ride one bone each, so their weight shows in timing: they lag the chest on the way up and down.
TAIL_BONES = [f"tail.{i}" for i in range(1, len(TAIL))]
IDLE_FRAMES = 90  # 3 s


def idle_pose(t: float) -> tuple:
    """Slow wing beats (up quicker than down), breathing that lifts the chest, the weight drifting
    from foot to foot, a curious head tilt that follows the chest, the tail swishing with each bone
    a beat after the one before, the hands bobbing."""
    w = 2 * math.pi * t
    b = math.sin(w)
    beat = math.sin(w) + 0.25 * math.sin(2 * w - 0.5)  # a beat that rises quicker than it falls
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.4), 2.0 * math.sin(w + 0.2)),
        "spine": (1.2 * b, 0, -1.0 * math.sin(w + 0.2)),
        "chest": (-2.0 * b, 0, -1.0 * math.sin(w + 0.5)),
        "neck": (1.0 * math.sin(w + 0.9), 0, 1.5 * math.sin(w + 0.7)),
        "head": (-2.0 * math.sin(w + 1.2), 4.0 * math.sin(w + 0.5), 3.0 * math.sin(w + 0.9)),
        "wing.L": (0, -10 * beat, 4 * math.sin(w + 0.6)),
        "wing.R": (0, 10 * beat, -4 * math.sin(w + 0.6)),
        "upperarm.L": (0, -3 * math.sin(w + 0.8), 0),
        "upperarm.R": (0, 3 * math.sin(w + 0.8), 0),
        "forearm.L": (-3 * math.sin(w + 1.1), 0, 0),
        "forearm.R": (-3 * math.sin(w + 1.3), 0, 0),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (2.5 * math.sin(w - 0.7 * i), 0, 8 * math.sin(w - 0.7 * i))
    loc = {"hips": (0.012 * math.sin(w + 0.2), 0, -0.012 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc


ATTACK_FRAMES = 42
ATTACK_KEYS = [  # frame, rotations, locations: wings drawn up and back, a gust swept forward, settle
    (0, {}, {}),
    # anticipation: a crouch, the chest rearing back, the wings drawn high and back
    (11, {"wing.L": (0, -18, -38), "wing.R": (0, 18, 38), "spine": (-4, 0, 0), "chest": (-12, 0, 0), "head": (-8, 0, 0),
          "upperarm.L": (0, -25, 0), "upperarm.R": (0, 25, 0), "forearm.L": (-15, 0, 0), "forearm.R": (-15, 0, 0)},
     {"hips": (0, 0.03, -0.06)}),
    # the sweep: fast, the wings driving forward, the body thrown after them
    (15, {"wing.L": (0, 30, 40), "wing.R": (0, -30, -40), "chest": (14, 0, 0), "spine": (8, 0, 0), "head": (6, 0, 0),
          "upperarm.L": (-40, 10, 0), "upperarm.R": (-40, -10, 0)},
     {"hips": (0, -0.06, -0.02)}),
    # overshoot past the line of the sweep
    (18, {"wing.L": (0, 38, 46), "wing.R": (0, -38, -46), "chest": (17, 0, 0), "spine": (10, 0, 0), "head": (9, 0, 0),
          "upperarm.L": (-46, 12, 0), "upperarm.R": (-46, -12, 0)},
     {"hips": (0, -0.08, -0.035)}),
    # recovery, easing out, a small settle past rest
    (28, {"wing.L": (0, 6, 8), "wing.R": (0, -6, -8), "chest": (4, 0, 0), "spine": (2, 0, 0), "head": (-2, 0, 0),
          "upperarm.L": (-10, 0, 0), "upperarm.R": (-10, 0, 0)},
     {"hips": (0, -0.02, -0.01)}),
    (34, {"wing.L": (0, -4, -3), "wing.R": (0, 4, 3), "chest": (-2, 0, 0), "head": (1, 0, 0)}, {"hips": (0, 0.005, 0.004)}),
    (42, {}, {}),
]
## Follow-through: each tail bone takes the chest's lean and turn a few frames late (delay, shares).
TAIL_FOLLOW = {bone: (1.6 * i, -0.5 - 0.1 * i, 0.0) for i, bone in enumerate(TAIL_BONES, start=1)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    rot = k.follow(rot, ATTACK_KEYS, frame, "chest", TAIL_FOLLOW)
    return rot, loc, scale


HIT_FRAMES = 22
HIT_KEYS = [  # struck from the front: snapped back, the wings thrown open, then a recovery past rest
    (0, {}, {}),
    (3, {"spine": (-6, 0, 0), "chest": (-12, 0, 4), "neck": (-6, 0, 0), "head": (-16, 0, -6),
         "wing.L": (0, -25, -10), "wing.R": (0, 25, 10), "upperarm.L": (0, -20, 0), "upperarm.R": (0, 20, 0)},
     {"hips": (0, 0.04, -0.015)}),
    (8, {"spine": (-3, 0, 0), "chest": (-6, 0, 2), "head": (-8, 0, -3), "wing.L": (0, -10, -4), "wing.R": (0, 10, 4)},
     {"hips": (0, 0.045, -0.025)}),
    (14, {"chest": (3, 0, -1), "head": (4, 0, 1), "wing.L": (0, 5, 2), "wing.R": (0, -5, -2)}, {"hips": (0, 0.0, -0.008)}),
    (22, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return k.follow(rot, HIT_KEYS, frame, "chest", TAIL_FOLLOW), loc, scale


WALK_FRAMES = 32


def walk_pose(t: float) -> tuple:
    """A long-legged stride on the spot (one loop, two steps): each leg swings with the knee folding
    as the foot comes through, the body riding lowest as a foot lands and swaying over the standing
    leg, the chest turning against the hips, the wings half folded and bobbing, the tail swinging."""
    w = 2 * math.pi * t
    s, c = math.sin(w), math.cos(w)
    lift_l, lift_r = max(0.0, c) ** 2, max(0.0, -c) ** 2
    rot = {
        "thigh.L": (-20 * s - 14 * lift_l, 0, 0), "thigh.R": (20 * s - 14 * lift_r, 0, 0),
        "shin.L": (34 * lift_l, 0, 0), "shin.R": (34 * lift_r, 0, 0),
        "foot.L": (20 * s - 22 * lift_l, 0, 0), "foot.R": (-20 * s - 22 * lift_r, 0, 0),
        "hips": (0, 3 * c, 5 * s),
        "spine": (2, 0, -2 * s),
        "chest": (2 + 1.5 * math.cos(2 * w), 0, -5 * s),
        "head": (-1.5 * math.cos(2 * w - 0.6), 0, 3 * s),
        "wing.L": (0, -6 - 4 * math.cos(2 * w - 0.8), 0), "wing.R": (0, 6 + 4 * math.cos(2 * w - 0.8), 0),
        "upperarm.L": (8 * s, 0, 0), "upperarm.R": (-8 * s, 0, 0),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (1.5 * math.sin(2 * w - 0.7 * i), 0, -9 * math.sin(w - 0.5 - 0.45 * i))
    loc = {"hips": (-0.02 * c, 0, 0.012 * math.cos(2 * w) - 0.02)}
    return rot, loc


## The legs whose feet are held on the ground (titan_kit.plant_feet): (upper, lower, foot) bones, how
## near the floor a toe tip counts as standing on it, and its height at rest.
LEGS = [(f"thigh.{s}", f"shin.{s}", f"foot.{s}") for s in "LR"]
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
    body = k.soft_body("Drageen", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.7, ao=0.5, top=0.08)
    face = build_face(body, mats)
    claws = build_claws(body, mats)
    wings = {"wing.L": wing(1, mats), "wing.R": wing(-1, mats)}
    tail = build_tail_flame(mats)
    rig = k.build_rig("Drageen", bone_specs())
    k.skin_body(body, rig)
    k.merge_groups(body, {"wing.L": "chest", "wing.R": "chest"})
    k.attach_parts(body, {"head": face, "tail.4": tail, **claws, **wings})
    clips(rig)
    k.finish(TITAN_ID, a, body, rig, face + tail + [p for ps in (*claws.values(), *wings.values()) for p in ps])


main()
