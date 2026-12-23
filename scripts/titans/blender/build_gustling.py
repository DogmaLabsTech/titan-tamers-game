"""Builds Gustling (the baby breeze cloud, Galeforce's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_gustling.py -- \
      --out assets/titans/gustling.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the storm parts in storm_kit.py; the recipe is docs/titan-bar.md.

From the card: a fluffy little white cloud, wider than tall, made of soft round puffs, with a
curly cream tuft of cloud on its top like a quiff; big dark shiny eyes and a small happy smile;
pale blue shade under its puffs; wind curls streaming off both sides: light blue ribbons with a
yellow stripe, each winding into a spiral. It floats. About 0.83 m tall (Galeforce, its next stage,
is 1.41 m); front faces -Y.

A floater has no feet to plant: its weight shows in the bob, the squash and the curls lagging.
`idle` (3 s: drifting up and down, the curls turning, the tuft wobbling), `attack` (1.6 s: it
breathes in and swells, then puffs forward in a gust, squashing, and drifts back), `hit` (0.8 s:
knocked back and squashed, wobbling back) and `walk` (1 s: drifting forward on the spot, tipped
into the wind, the curls streaming).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import storm_kit as st  # noqa: E402

TITAN_ID = "gustling"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.03, 0.04, 0.09), 0.25, 0.0, 0.0),
    "M_Pupil": ((0.004, 0.004, 0.01), 0.25, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.03, 0.03, 0.08), 0.6, 0.0, 0.0),
    "M_Swirl": ((0.3, 0.7, 0.95), 0.5, 0.0, 0.15),
    "M_SwirlStripe": ((1.0, 0.85, 0.2), 0.5, 0.0, 0.3),
}
WHITE = Vector((0.78, 0.86, 1.0))  # cool white: the game's warm light turns a warmer white cream
SHADE = Vector((0.32, 0.52, 0.95))  # the pale blue under the puffs
CREAM = (0.98, 0.93, 0.8)  # a light cream: a deeper one reads as a bread bun
BLUSH = (0.95, 0.62, 0.7)

CENTRE = Vector((0.0, 0.0, 0.42))
FLOAT = 0.1
TUFT = Vector((0.0, 0.04, 0.7))
TRI_BUDGET_BODY = 8000
VOXEL = 0.006
RELAX = 6  # the puffs must stay round lumps


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    """A soft core with round puffs standing half out of it all round its outline (puffs that
    overlap too much melt into one smooth dumpling), and a cauliflower tuft of small puffs on top."""
    # few, well apart: neighbouring metaballs closer than about 1.6 radii melt into one smooth rim
    blobs: list = k.labelled("Face", [(tuple(CENTRE + Vector((0, -0.02, 0))), (0.24, 0.24, 0.18))])
    for s in (1, -1):  # round cheek puffs low on the front, so the face is round and not a flat panel
        blobs += k.labelled("Puffs", [(tuple(CENTRE + Vector((0.17 * s, -0.12, -0.08))), (0.13, 0.12, 0.12))])
    ring = [(0, 0.15), (55, 0.16), (-55, 0.16), (105, 0.15), (-105, 0.15), (155, 0.14), (-155, 0.14)]
    for a, r in ring:  # round the front outline (in the x-z plane), a little behind the face
        ang = math.radians(a)
        p = CENTRE + Vector((math.sin(ang) * 0.3, 0.04, math.cos(ang) * 0.2))
        blobs += k.labelled("Puffs", [(tuple(p), (r, r * 0.95, r * 0.9))])
    for a, r in ((0, 0.16), (90, 0.15), (-90, 0.15), (180, 0.14)):  # and round the back
        ang = math.radians(a)
        p = CENTRE + Vector((math.sin(ang) * 0.2, 0.15, math.cos(ang) * 0.13))
        blobs += k.labelled("Puffs", [(tuple(p), (r, r, r * 0.9))])
    tuft = [((0.0, 0.03, 0.0), 0.09), ((0.09, 0.0, -0.02), 0.07), ((-0.09, 0.01, -0.02), 0.07), ((0.05, 0.06, 0.07), 0.07),
            ((-0.05, 0.05, 0.08), 0.07), ((0.0, -0.04, 0.06), 0.065), ((0.13, 0.05, 0.04), 0.06), ((-0.12, 0.06, 0.05), 0.06)]
    for off, r in tuft:
        blobs += k.labelled("Tuft", [(tuple(TUFT + Vector(off)), (r, r, r * 0.95))])
    blobs += k.labelled("Tuft", st.locks(TUFT + Vector((-0.1, 0.0, 0.05)), 0.02, 2, 0.08, 0.025, (-1, 0, 0), (0, -0.3, 1), 50, 30,
                                         curl=0.8, curl_to=(-1, 0, -0.3)))
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    """White, a pale blue shade on the underside of each puff (facing down and towards the back)."""
    under = k.smoothstep(0.1, -0.7, n.z) * 0.85
    low = k.smoothstep(0.38, 0.18, co.z) * 0.4
    return tuple(WHITE.lerp(SHADE, max(under, low)))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the cream tuft; G: rosy cheeks."""
    tuft = k.smoothstep(0.66, 0.72, co.z) * k.smoothstep(0.2, 0.15, abs(co.x))
    cheeks = 0.0
    for s in (1, -1):
        d = (co - Vector((0.17 * s, -0.27, 0.36))).length
        cheeks = max(cheeks, min(1.0, max(0.0, 0.5 + (0.05 - d) * 9.0)))
    return (tuft, cheeks * 0.8, 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, CREAM, width=0.3)
    sh.region(1, BLUSH, width=0.4)
    sh.noise(1.0, size=0.08, amount=0.05, depth=0.0008)  # soft cloud texture
    sh.noise(1.0, size=0.25, amount=0.04)


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_DIR = (0.44, -1.0, 0.2)  # +X side
SMILE_DIR = (0.0, -1.0, -0.12)


def build_face(body, mats: dict) -> dict:
    """The eyes (bones eye.L and eye.R) and the smile (bone mouth)."""
    bvh = k.body_bvh(body)
    out = {}
    for s in (1, -1):
        out["eye.L" if s > 0 else "eye.R"] = k.cartoon_eye(bvh, CENTRE, Vector((EYE_DIR[0] * s, EYE_DIR[1], EYE_DIR[2])), mats, s, size=(0.066, 0.08), lid_width=0.006, sink=0.01)
    m = {"label": "Mouth", "smooth": True}
    centre = CENTRE + Vector((0, 0.05, -0.04))
    smile = [Vector((0.3 * t, -1.0, -0.12 + 0.12 * t * t - 0.04 * (1 - t * t))) for t in (-1 + 2 * i / 12 for i in range(13))]
    out["mouth"] = [k.part("Smile", k.tube(k.curve_on(bvh, centre, smile), 0.0045, 6), mats["M_Dark"], **m)]
    return out


def build_swirls(body, mats: dict) -> dict:
    """The wind curls: ribbons streaming out of the cloud's sides and winding into spirals, light
    blue with a yellow stripe; their roots sink into the puffs, so none floats."""
    out = {"swirl.L": [], "swirl.L.2": [], "swirl.R": [], "swirl.R.2": []}
    specs = [  # side, spiral centre (+X), axis, start direction, r0, r1, turns, width, root inside (+X)
        (1, (0.62, 0.02, 0.24), (0.25, -1.0, 0.1), (-0.3, 0, -1), 0.17, 0.085, 1.05, 0.12, (0.36, 0.03, 0.3)),
        (1, (0.56, 0.12, 0.58), (0.4, -1.0, -0.1), (-1, 0, -0.45), 0.13, 0.07, 0.95, 0.095, (0.34, 0.1, 0.48)),  # starts on the side towards its root: a lead-in crossing its own spiral z-fights
        (-1, (0.66, 0.08, 0.38), (0.3, -1.0, 0.1), (-0.4, 0, -1), 0.19, 0.09, 1.1, 0.13, (0.38, 0.05, 0.36)),
        (-1, (0.52, 0.06, 0.15), (0.3, -1.0, -0.2), (0.3, 0, 1), 0.12, 0.065, 0.95, 0.09, (0.3, 0.06, 0.22)),  # its bottom above the ground at rest
    ]
    for i, (s, c, ax, start, r0, r1, turns, w, root) in enumerate(specs):
        bone = ("swirl.L" if s > 0 else "swirl.R") + (".2" if i % 2 else "")
        centre = k.mirror(c, s)
        axis = Vector((ax[0] * s, ax[1], ax[2]))
        st_dir = Vector((start[0] * s, start[1], start[2]))
        out[bone] += st.swirl(centre, axis, st_dir, r0, r1, turns, w, 0.028, mats, f"Swirl{i}", f"{k.side(s)} wind curls", "Wind curls",
                              tail=k.mirror(root, s))
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    c = CENTRE
    return [
        ("root", (0, 0, 0), (0, 0.25, 0), None),
        ("cloud", (0, 0, 0.05), tuple(c), "root"),  # not "body": attach_parts reads that name as "copy the skin's weights"
        ("tuft", tuple(TUFT - Vector((0, 0, 0.06))), tuple(TUFT + Vector((0, 0, 0.1))), "cloud"),
        ("swirl.L", (0.3, 0.04, 0.36), (0.55, 0.04, 0.36), "cloud"),
        ("swirl.R", (-0.3, 0.04, 0.36), (-0.55, 0.04, 0.36), "cloud"),
        # each side's second curl on its own bone, so the two flutter apart
        ("swirl.L.2", (0.34, 0.1, 0.48), (0.56, 0.12, 0.58), "cloud"),
        ("swirl.R.2", (-0.3, 0.06, 0.22), (-0.52, 0.06, 0.12), "cloud"),
        # the face's bones turn about the cloud's middle, so the eyes and smile slide over the skin
        ("eye.L", tuple(c), tuple(c + Vector(EYE_DIR).normalized() * 0.2), "cloud"),
        ("eye.R", tuple(c), tuple(c + Vector((-EYE_DIR[0], EYE_DIR[1], EYE_DIR[2])).normalized() * 0.2), "cloud"),
        ("mouth", tuple(c), tuple(c + Vector(SMILE_DIR).normalized() * 0.2), "cloud"),
    ]


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90  # 3 s


def idle_pose(t: float) -> tuple:
    """Drifting up and down with a slow roll, the curls turning (a beat after the body), the tuft
    wobbling after them."""
    w = 2 * math.pi * t
    lift, size = k.float_bob(t, FLOAT, bob=0.04, squash=0.02)
    rot = {
        "cloud": (2.5 * math.sin(w + 0.6), 0, 4.0 * math.sin(w)),
        "tuft": (6 * math.sin(w - 0.8), 8 * math.sin(2 * w - 1.0), 0),
        "swirl.L": (0, 10 * math.sin(w - 0.9), 6 * math.sin(2 * w)),
        "swirl.R": (0, -10 * math.sin(w - 1.1), -6 * math.sin(2 * w + 0.3)),
        "swirl.L.2": (0, 9 * math.sin(w - 1.8), 7 * math.sin(2 * w - 0.9)),
        "swirl.R.2": (0, -9 * math.sin(w - 2.0), -7 * math.sin(2 * w - 0.6)),
    }
    glance = 2.5 * math.sin(w + 1.2)  # the eyes look about, the smile a little after
    rot.update({"eye.L": (0, 0, glance), "eye.R": (0, 0, glance), "mouth": (0, 0, 1.2 * math.sin(w + 0.6))})
    return rot, {"cloud": (0, 0, lift)}, {"cloud": size}


ATTACK_FRAMES = 48
ATTACK_KEYS = [
    (0, {}, {"cloud": (0, 0, FLOAT)}, {}),
    # anticipation: it breathes in, swelling and drawing back, the curls pulled in
    (12, {"cloud": (-8, 0, 0), "swirl.L": (0, 0, -18), "swirl.R": (0, 0, 18), "swirl.L.2": (0, 0, -14), "swirl.R.2": (0, 0, 14), "tuft": (-10, 0, 0)},
     {"cloud": (0, 0.06, FLOAT + 0.03)}, {"cloud": 1.14}),
    # the gust: a fast puff forward, squashing flat as it blows, the curls flung back
    (17, {"cloud": (10, 0, 0), "swirl.L": (0, 0, 28), "swirl.R": (0, 0, -28), "swirl.L.2": (0, 0, 22), "swirl.R.2": (0, 0, -22), "tuft": (16, 0, 0)},
     {"cloud": (0, -0.16, FLOAT)}, {"cloud": 0.88}),
    (20, {"cloud": (12, 0, 0), "swirl.L": (0, 0, 32), "swirl.R": (0, 0, -32), "swirl.L.2": (0, 0, 26), "swirl.R.2": (0, 0, -26), "tuft": (20, 0, 0)},
     {"cloud": (0, -0.19, FLOAT - 0.01)}, {"cloud": 0.86}),
    (26, {"cloud": (4, 0, 0), "swirl.L": (0, 0, 12), "swirl.R": (0, 0, -12), "swirl.L.2": (0, 0, 10), "swirl.R.2": (0, 0, -10), "tuft": (-6, 0, 0)},
     {"cloud": (0, -0.14, FLOAT + 0.01)}, {"cloud": 1.03}),
    (36, {"cloud": (-2, 0, 0), "tuft": (3, 0, 0)}, {"cloud": (0, -0.02, FLOAT)}, {"cloud": 0.99}),
    (48, {}, {"cloud": (0, 0, FLOAT)}, {}),
]

HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {"cloud": (0, 0, FLOAT)}, {}),
    (3, {"cloud": (-14, 0, 6), "tuft": (-18, 0, 0), "swirl.L": (0, 0, -15), "swirl.R": (0, 0, 15), "swirl.L.2": (0, 0, -12), "swirl.R.2": (0, 0, 12)}, {"cloud": (0, 0.12, FLOAT - 0.01)}, {"cloud": 0.87}),
    (8, {"cloud": (-6, 0, -3), "tuft": (12, 0, 0)}, {"cloud": (0, 0.14, FLOAT + 0.02)}, {"cloud": 1.05}),
    (14, {"cloud": (3, 0, 1), "tuft": (-4, 0, 0)}, {"cloud": (0, 0.05, FLOAT)}, {"cloud": 0.98}),
    (19, {"cloud": (-1, 0, 0)}, {"cloud": (0, 0.01, FLOAT)}, {"cloud": 1.01}),
    (24, {}, {"cloud": (0, 0, FLOAT)}, {}),
]

WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """Drifting forward on the spot: tipped into the wind, bobbing twice a loop, the curls
    streaming back and fluttering, the tuft blown back."""
    w = 2 * math.pi * t
    rot = {
        "cloud": (7 + 2 * math.sin(2 * w + 0.5), 0, 3 * math.sin(w)),
        "tuft": (-12 + 5 * math.sin(2 * w - 0.8), 0, 0),
        "swirl.L": (0, 6 * math.sin(2 * w - 0.6), 14 + 6 * math.sin(2 * w)),
        "swirl.R": (0, -6 * math.sin(2 * w - 0.6), -14 - 6 * math.sin(2 * w)),
        "swirl.L.2": (0, 6 * math.sin(2 * w - 1.4), 12 + 6 * math.sin(2 * w - 0.8)),
        "swirl.R.2": (0, -6 * math.sin(2 * w - 1.4), -12 - 6 * math.sin(2 * w - 0.8)),
    }
    loc = {"cloud": (0, -0.015 * math.sin(2 * w - 0.6), FLOAT + 0.015 + 0.02 * math.sin(2 * w - 0.6))}
    return rot, loc, {"cloud": 1.0 + 0.012 * math.sin(2 * w + 1.0)}


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Gustling", body_blobs(), VOXEL, TRI_BUDGET_BODY, sole=False, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.85, ao=0.45, top=0.1)
    face = build_face(body, mats)
    swirls = build_swirls(body, mats)
    rig = k.build_rig("Gustling", bone_specs())
    k.skin_body(body, rig)
    k.merge_groups(body, {b: "cloud" for b in (*swirls, *face)})  # the curls' and face's bones carry only their parts
    k.attach_parts(body, {**face, **swirls})  # the face rides the cloud's bones rigidly (the tuft's weights would tip it)
    k.build_clips(rig, idle_pose, k.sampled(lambda t: k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES), ATTACK_FRAMES),
                  idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(lambda t: k.keyed(HIT_KEYS, t * HIT_FRAMES), HIT_FRAMES),
                         "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    k.finish(TITAN_ID, a, body, rig, [p for group in (face, swirls) for ps in group.values() for p in ps])


main()
