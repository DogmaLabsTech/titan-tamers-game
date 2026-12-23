"""Builds Zaplet (the cheeky spark ball, a one-stage storm titan) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_zaplet.py -- \
      --out assets/titans/zaplet.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the storm parts in storm_kit.py; the recipe is docs/titan-bar.md.

From the card: a round orange ball, lighter on top and spotted with paler orange freckles, with a
crown of blue jagged flames sweeping back over its top and back; big blue eyes slanted under
cocky brows and a toothy grin; two little blue nubs of feet; a yellow lightning bolt trailing off
its back. It bounces along, never quite touching down. About 0.73 m tall; front faces -Y.

A bouncy floater: its weight shows in the squash. `idle` (3 s: bobbing, the crest flickering),
`attack` (1.6 s: it winds back, squashing, then springs forward in a dash, stretching, and
bounces back), `hit` (0.8 s) and `walk` (1 s: two hops forward on the spot, squash at each).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import storm_kit as st  # noqa: E402

TITAN_ID = "zaplet"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.02, 0.16, 0.65), 0.25, 0.0, 0.15),
    "M_Pupil": ((0.005, 0.01, 0.04), 0.25, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.03, 0.02, 0.06), 0.6, 0.0, 0.0),
    "M_Tooth": ((0.95, 0.93, 0.88), 0.4, 0.0, 0.0),
}
BLUE_FLAME = {  # titan_kit's flame tongues, recoloured: deep blue outside, a pale cyan core
    "M_FlameRed": ((0.02, 0.12, 0.65), 0.6, 0.0, 0.35),
    "M_FlameOrange": ((0.08, 0.45, 1.0), 0.6, 0.0, 0.6),
    "M_FlameYellow": ((0.55, 0.92, 1.0), 0.6, 0.0, 0.9),
}
ORANGE = Vector((0.9, 0.17, 0.008))  # deep: the game's light turns a lighter orange to peach
ORANGE_LIGHT = Vector((1.0, 0.36, 0.03))
SPOT = (1.0, 0.62, 0.2)
NUB = (0.06, 0.3, 0.9)

CENTRE = Vector((0.0, 0.0, 0.34))
R = 0.27
FLOAT = 0.07
TRI_BUDGET_BODY = 7000
VOXEL = 0.005
RELAX = 4
SPOTS = [(0.16, -0.12, 0.52), (-0.2, -0.05, 0.5), (0.24, 0.02, 0.36), (-0.09, -0.2, 0.55), (0.05, 0.15, 0.58), (-0.25, 0.1, 0.3),
         (0.2, 0.16, 0.24), (-0.14, 0.2, 0.46)]


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Body", [(tuple(CENTRE), (R, R * 0.96, R * 0.93))])
    for s in (1, -1):  # two little nubs of feet under the front
        blobs += k.labelled(f"{k.side(s)} foot", [((0.12 * s, -0.08, CENTRE.z - R * 0.82), (0.07, 0.08, 0.05))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    """Orange, lighter on top."""
    return tuple(ORANGE.lerp(ORANGE_LIGHT, k.smoothstep(-0.2, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: pale freckles; G: the blue feet."""
    spot = 0.0
    for p in SPOTS:
        spot = max(spot, k.smoothstep(0.06, 0.045, (co - Vector(p)).length))
    feet = k.smoothstep(CENTRE.z - R * 0.62, CENTRE.z - R * 0.72, co.z)
    return (spot * (1.0 - feet), feet, 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, SPOT, width=0.3)
    sh.region(1, NUB, width=0.2)
    sh.noise(1.0, size=0.06, amount=0.05, depth=0.0006)
    sh.noise(1.0, size=0.2, amount=0.04)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> dict:
    """The eyes with their brows (bones eye.L and eye.R) and the grin (bone grin)."""
    bvh = k.body_bvh(body)
    out = {"eye.L": [], "eye.R": []}
    head = CENTRE + Vector((0, 0.08, 0))
    for s in (1, -1):
        parts = out["eye.L" if s > 0 else "eye.R"]
        parts += k.cartoon_eye(bvh, head, Vector((0.3 * s, -1.0, 0.08)), mats, s, size=(0.066, 0.074), lid_width=0.008,
                               sink=0.01, slant=18)
        # a cocky brow: a dark wedge over the eye, low at the inner corner
        brow = [Vector(((0.12 + 0.26 * t) * s, -1.0, 0.31 + 0.12 * t)) for t in (i / 6 for i in range(7))]
        parts.append(k.part(f"Brow{s}", k.tube(k.curve_on(bvh, head, brow), 0.008, 6), mats["M_Dark"], smooth=True, label="Brows"))
    out["grin"] = grin(bvh, head, mats)
    return out


def grin(bvh, head: Vector, mats: dict) -> list:
    """A wide toothy grin, a little to its left (the card's): a white row of teeth set into the skin,
    a dark outline round it and thin dark gaps between the teeth, lifted just over the white. Cone
    teeth on a dark opening (toothy_mouth) sink out of sight on the round face."""
    centre, w, h = Vector((0.06, -1.0, -0.33)), 0.34, 0.1  # in ray directions from `head`
    loc, nrm = k.surface(bvh, head, centre)
    rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    side_on = rot @ Matrix.Rotation(math.radians(90), 3, "Y")  # its poles to the corners: a pole facing out z-fights flattened
    teeth = k.ellipsoid(loc, Vector((0.016, 0.026, 0.09)), (28, 12), side_on)
    k.on_skin(bvh, head, teeth, nrm, front=0.0045, back=-0.006)
    bmesh.ops.remove_doubles(teeth, verts=teeth.verts, dist=0.0015)  # the poles' crowded corners land on each other
    bmesh.ops.dissolve_degenerate(teeth, edges=teeth.edges, dist=0.0005)
    parts = [k.part("Teeth", teeth, mats["M_Tooth"], label="Mouth")]
    m = {"label": "Mouth", "smooth": True}
    rim = [centre + Vector((w * math.cos(a), 0, h * math.sin(a))) for a in (2 * math.pi * (i + 0.5) / 24 for i in range(24))]
    rim.append(rim[0] + (rim[1] - rim[0]) * 0.5)  # the loop's ends overlap a little, not cap to cap
    parts.append(k.part("GrinLine", k.tube(k.curve_on(bvh, head, rim, lift=0.007), 0.0042, 6), mats["M_Dark"], **m))
    mid = [centre + Vector((w * x * 0.97, 0, 0.0)) for x in (-1 + 2 * i / 10 for i in range(11))]  # ends inside the rim
    parts.append(k.part("GrinMid", k.tube(k.curve_on(bvh, head, mid, lift=0.007), 0.0025, 6), mats["M_Dark"], **m))
    for n, x in enumerate((-0.55, -0.18, 0.18, 0.55)):
        top = h * math.sqrt(1 - x * x) * 0.8  # ends short of the rim line, not cap to tube on it
        gap = [centre + Vector((w * x, 0, top * f)) for f in (1.0, 0.0, -1.0)]
        parts.append(k.part(f"Gap{n}", k.tube(k.curve_on(bvh, head, gap, lift=0.0065), 0.0022, 5), mats["M_Dark"], **m))
    return parts


def build_crest(mats: dict) -> dict:
    """The crown of blue jagged flames sweeping back over the top and down the back (titan_kit's
    painted flame tongues in blue); their roots sink into the ball. The three on top ride bone
    crest, the four down the back crest.2 (a beat later)."""
    out = {"crest": [], "crest.2": []}
    rows = [  # root (on the ball), out, side, length, width, curl
        ((0.0, -0.05, 0.58), (0.0, 0.35, 1.0), (1, 0, 0), 0.22, 0.13, 0.5),
        ((0.1, 0.02, 0.58), (0.45, 0.6, 0.8), (1, -0.3, 0), 0.18, 0.11, 0.55),
        ((-0.1, 0.02, 0.58), (-0.45, 0.6, 0.8), (1, 0.3, 0), 0.18, 0.11, 0.55),
        ((0.0, 0.14, 0.53), (0.0, 0.85, 0.65), (1, 0, 0), 0.22, 0.13, 0.6),
        ((0.12, 0.18, 0.44), (0.35, 0.95, 0.3), (1, -0.3, 0), 0.16, 0.1, 0.6),
        ((-0.12, 0.18, 0.44), (-0.35, 0.95, 0.3), (1, 0.3, 0), 0.16, 0.1, 0.6),
        ((0.0, 0.25, 0.36), (0.0, 1.0, 0.15), (1, 0, 0), 0.16, 0.11, 0.6),
    ]
    for i, (root, out_, side, length, width, curl) in enumerate(rows):
        out["crest" if i < 3 else "crest.2"] += k.flame_tongue(Vector(root), Vector(out_), Vector(side), length, width, mats,
                                                               f"Crest{i}", "Crest", "Crest", curl=curl, vary=i)
    return out


def build_trail(mats: dict) -> dict:
    """The yellow lightning trailing off its back: one big bolt and two small ones, roots sunk in,
    each on its own bone (trail, trail.2, trail.3) so they flicker apart."""
    # out to its right side and back, so the camera sees it beside the ball (straight back it hides)
    big = st.bolt(Vector((0.18, 0.12, 0.32)), Vector((1.0, 0.8, 0.3)), Vector((0, 0, 1)), 0.42, 0.08, mats, "Trail0", "Trail", "Trail",
                    seed=2)
    upper = st.bolt(Vector((0.17, 0.12, 0.42)), Vector((1.0, 0.7, 0.75)), Vector((0, 0, 1)), 0.26, 0.05, mats, "Trail1", "Trail", "Trail",
                     seed=5)
    lower = st.bolt(Vector((0.18, 0.1, 0.22)), Vector((1.0, 0.7, -0.2)), Vector((0, 0, 1)), 0.22, 0.045, mats, "Trail2", "Trail",
                     "Trail", seed=7)
    return {"trail": big, "trail.2": upper, "trail.3": lower}


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    return [
        ("root", (0, 0, 0), (0, 0.25, 0), None),
        ("ball", (0, 0, 0.1), tuple(CENTRE), "root"),  # not "body": attach_parts reads that name as nearest weights
        ("crest", (0, 0.05, 0.5), (0, 0.25, 0.7), "ball"),
        ("crest.2", (0, 0.14, 0.5), (0, 0.32, 0.56), "crest"),
        ("trail", (0.18, 0.12, 0.32), (0.45, 0.35, 0.4), "ball"),
        ("trail.2", (0.17, 0.12, 0.42), (0.37, 0.26, 0.57), "ball"),
        ("trail.3", (0.18, 0.1, 0.22), (0.38, 0.24, 0.18), "ball"),
        # the face's bones turn about the ball's centre, so the eyes and grin slide over the skin
        ("eye.L", tuple(CENTRE), tuple(CENTRE + Vector((0.3, -1.0, 0.08)).normalized() * 0.2), "ball"),
        ("eye.R", tuple(CENTRE), tuple(CENTRE + Vector((-0.3, -1.0, 0.08)).normalized() * 0.2), "ball"),
        ("grin", tuple(CENTRE), tuple(CENTRE + Vector((0.06, -1.0, -0.33)).normalized() * 0.2), "ball"),
    ]


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    lift, size = k.float_bob(t, FLOAT, bob=0.035, squash=0.03)
    rot = {"ball": (3 * math.sin(w + 0.5), 0, 5 * math.sin(w)),
           "crest": (6 * math.sin(2 * w - 0.7), 5 * math.sin(3 * w), 0),
           "crest.2": (5 * math.sin(2 * w - 1.5), 4 * math.sin(3 * w - 0.8), 0),
           "trail": (0, 0, 8 * math.sin(3 * w)),
           "trail.2": (0, 0, 10 * math.sin(3 * w + 1.9)),
           "trail.3": (0, 0, 9 * math.sin(3 * w + 3.8))}
    glance = 2.5 * math.sin(w + 1.2)  # the eyes look about, the grin a little after
    rot.update({"eye.L": (0, 0, glance), "eye.R": (0, 0, glance), "grin": (0, 0, 1.2 * math.sin(w + 0.6))})
    return rot, {"ball": (0, 0, lift)}, {"ball": size}


ATTACK_FRAMES = 48
ATTACK_KEYS = [
    (0, {}, {"ball": (0, 0, FLOAT)}, {}),
    (11, {"ball": (-12, 0, 0), "crest": (-10, 0, 0), "trail": (0, 0, -10)}, {"ball": (0, 0.08, FLOAT - 0.02)}, {"ball": 0.86}),
    (16, {"ball": (14, 0, 0), "crest": (22, 0, 0), "crest.2": (8, 0, 0), "trail": (0, 0, 18), "trail.2": (0, 0, 22), "trail.3": (0, 0, 14)}, {"ball": (0, -0.2, FLOAT + 0.06)}, {"ball": 1.12}),
    (20, {"ball": (10, 0, 0), "crest": (18, 0, 0), "crest.2": (14, 0, 0), "trail": (0, 0, 14), "trail.2": (0, 0, 18), "trail.3": (0, 0, 10)}, {"ball": (0, -0.26, FLOAT + 0.03)}, {"ball": 1.06}),
    (25, {"ball": (-4, 0, 0), "crest": (-8, 0, 0), "crest.2": (4, 0, 0)}, {"ball": (0, -0.2, FLOAT)}, {"ball": 0.92}),
    (34, {"ball": (2, 0, 0), "crest": (4, 0, 0)}, {"ball": (0, -0.05, FLOAT + 0.02)}, {"ball": 1.02}),
    (48, {}, {"ball": (0, 0, FLOAT)}, {}),
]

HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {"ball": (0, 0, FLOAT)}, {}),
    (3, {"ball": (-16, 0, 8), "crest": (-18, 0, 0), "crest.2": (-8, 0, 0), "trail": (0, 0, -14), "trail.2": (0, 0, -18)}, {"ball": (0, 0.12, FLOAT)}, {"ball": 0.86}),
    (9, {"ball": (-5, 0, -3), "crest": (10, 0, 0), "crest.2": (8, 0, 0)}, {"ball": (0, 0.12, FLOAT + 0.02)}, {"ball": 1.06}),
    (15, {"ball": (2, 0, 1), "crest": (-3, 0, 0)}, {"ball": (0, 0.04, FLOAT)}, {"ball": 0.98}),
    (24, {}, {"ball": (0, 0, FLOAT)}, {}),
]

WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """Two hops a loop: up stretched, down squashed (never touching: its lowest point stays up)."""
    w = 2 * math.pi * t
    hop = abs(math.sin(w))
    rot = {"ball": (6 + 4 * math.cos(2 * w), 0, 4 * math.sin(w)), "crest": (-8 + 8 * math.cos(2 * w), 0, 0),
           "crest.2": (-6 + 6 * math.cos(2 * w - 0.8), 0, 0),
           "trail": (0, 0, 10 * math.sin(2 * w)), "trail.2": (0, 0, 12 * math.sin(2 * w + 1.2)), "trail.3": (0, 0, 8 * math.sin(2 * w + 2.4))}
    squash = 1.0 - 0.08 * (1.0 - hop) ** 3 + 0.04 * hop
    return rot, {"ball": (0, 0, FLOAT - 0.02 + 0.09 * hop)}, {"ball": squash}


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials({**PALETTE, **st.BOLT_PALETTE, **BLUE_FLAME})
    body = k.soft_body("Zaplet", body_blobs(), VOXEL, TRI_BUDGET_BODY, sole=False, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.55, ao=0.45, top=0.1)
    face = build_face(body, mats)
    crest = build_crest(mats)
    trail = build_trail(mats)
    rig = k.build_rig("Zaplet", bone_specs())
    k.skin_body(body, rig)
    k.merge_groups(body, {b: "ball" for b in (*crest, *trail, *face)})  # those bones carry only their parts
    k.attach_parts(body, {**face, **crest, **trail})
    k.build_clips(rig, idle_pose, k.sampled(lambda t: k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES), ATTACK_FRAMES),
                  idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(lambda t: k.keyed(HIT_KEYS, t * HIT_FRAMES), HIT_FRAMES),
                         "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    k.finish(TITAN_ID, a, body, rig, [p for group in (face, crest, trail) for ps in group.values() for p in ps])


main()
