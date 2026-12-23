"""Builds Galeforce (the cocky tornado, Gustling's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_galeforce.py -- \
      --out assets/titans/galeforce.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the storm parts in storm_kit.py; the recipe is docs/titan-bar.md.

From the card: a living tornado, a funnel of blue wind wide and open at the top (dark and swirling
inside) narrowing to a thin tail that hooks up at its tip; layered wisps of wind peeling off it to
points (they break its outline), streaks of purple and orange wind winding round it; a smug face near
the top, big glowing cyan eyes slanted under heavy scowling brows and a sly smirk; slim arms crossed
snug over its chest, ending in fists; leaves, pebbles and little orange cogs caught in its wind. It hovers.
About 1.41 m tall (Gustling, the stage before, is 0.83 m); front faces -Y.

A floater has no feet to plant: its weight shows in the sway, the spin and the tail lagging.
`idle` (3 s: swaying in an S, the tail whipping a beat later, a slow turn), `attack` (1.6 s: it
leans back, then spins a full turn as it lunges forward, overshoots and settles), `hit` (0.8 s)
and `walk` (1 s: tipped forward, swaying, the tail streaming).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import storm_kit as st  # noqa: E402

TITAN_ID = "galeforce"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.1, 0.8, 1.0), 0.3, 0.0, 0.7),  # brighter glow washes out to white
    "M_Pupil": ((0.01, 0.03, 0.12), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.01, 0.02, 0.12), 0.6, 0.0, 0.0),
    "M_Streak": ((0.3, 0.08, 0.7), 0.5, 0.0, 0.1),
    "M_StreakOrange": ((1.0, 0.38, 0.06), 0.5, 0.0, 0.25),
    "M_Leaf": ((0.12, 0.45, 0.06), 0.6, 0.0, 0.0),
    "M_Rock": ((0.22, 0.2, 0.22), 0.8, 0.0, 0.0),
    "M_Cog": ((0.95, 0.42, 0.05), 0.4, 0.3, 0.0),
    "M_Blade": ((0.12, 0.42, 1.0), 0.45, 0.0, 0.0),  # the wisps of wind: lighter than the funnel, so they read against it
    "M_Swirl": ((0.18, 0.07, 0.5), 0.5, 0.0, 0.0),  # the curl inside the open top
    "M_SwirlStripe": ((0.35, 0.65, 1.0), 0.4, 0.0, 0.2),
}
BLUE = Vector((0.05, 0.25, 0.85))
BLUE_LIGHT = Vector((0.25, 0.6, 1.0))
PURPLE = (0.2, 0.08, 0.6)
INSIDE = (0.06, 0.03, 0.25)

FLOAT = 0.08
TOP = 1.42
BOTTOM = 0.12
HEAD = Vector((0.0, -0.05, 1.12))
MOUTH = Vector((0.0, 0.02, TOP + 0.03))  # the funnel's open top (k.hollow)
MOUTH_HALF = (0.27, 0.25, 0.1)
TRI_BUDGET_BODY = 6800
VOXEL = 0.008
RELAX = 8


def radius(z: float) -> float:
    """The funnel's radius at height z: wide at the top, a thin tail at the bottom."""
    t = max(0.0, min(1.0, (z - BOTTOM) / (TOP - BOTTOM)))
    return 0.045 + 0.31 * t ** 1.35


def axis(z: float) -> Vector:
    """The funnel's centre at height z: straight above the waist, the tail curling below it."""
    low = max(0.0, (0.75 - z) / (0.75 - BOTTOM))
    return Vector((0.13 * math.sin(low * 2.6) * low, 0.04 * low, z))


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = []
    z = BOTTOM
    i = 0
    while z <= TOP:  # stacked rings, every other one fatter: the outline steps like wind winding round
        r = radius(z) * (1.08 if i % 2 else 0.94)
        blobs += k.labelled("Funnel" if z > 0.75 else "Tail", [(tuple(axis(z)), (r, r * 0.95, max(0.035, r * 0.3)))])
        z += 0.06
        i += 1
    for j in range(18):  # a smooth rolled lip round the open top (fewer, bigger lumps read as a castle crown)
        a = 2 * math.pi * j / 18
        r = radius(TOP)
        blobs += k.labelled("Funnel", [((math.sin(a) * r * 0.95, -math.cos(a) * r * 0.95, TOP + 0.01), (0.055, 0.055, 0.045))])
    blobs.append(k.hollow(MOUTH, MOUTH_HALF))
    for s in (1, -1):  # a frowning brow over each eye
        blobs += k.labelled(f"{k.side(s)} brow", [(tuple(HEAD + Vector((0.11 * s, -0.235, 0.09))), (0.1, 0.045, 0.035), (0, -26 * s, 0))], "Brows")
    # the arms crossed over the chest: the left arm under, the right arm over it
    # slim and snug to the chest (fat arms standing off it read as a box from the side), each ending
    # in a fist with knuckles: the left fist tucked under the right arm, the right one gripping the left arm
    left = [((0.2, -0.12, 0.95), 0.062), ((0.22, -0.25, 0.83), 0.055), ((-0.02, -0.3, 0.84), 0.05), ((-0.17, -0.25, 0.87), 0.048)]
    right = [((-0.2, -0.12, 0.98), 0.062), ((-0.22, -0.27, 0.89), 0.055), ((0.02, -0.33, 0.9), 0.05), ((0.18, -0.29, 0.93), 0.048)]
    blobs += k.labelled("Left arm", k.path_chain(left, steps=3), "Arms")
    blobs += k.labelled("Right arm", k.path_chain(right, steps=3), "Arms")
    blobs += k.labelled("Left arm", [((-0.2, -0.24, 0.875), (0.055, 0.045, 0.05))], "Arms")  # the tucked fist
    blobs += k.labelled("Right arm", [((0.22, -0.3, 0.935), (0.06, 0.05, 0.055))], "Arms")  # the gripping fist
    for j in range(3):  # its knuckles over the left arm
        blobs += k.labelled("Right arm", [((0.2 + 0.03 * j, -0.335 + 0.012 * j, 0.965 - 0.012 * j), (0.022, 0.02, 0.02))], "Arms")
    # the tail's tip hooks round and up (the card's curl), kept above the ground
    tip = axis(BOTTOM)
    for j, (dx, dz, r) in enumerate(((0.035, -0.02, 0.034), (0.075, -0.01, 0.028), (0.1, 0.025, 0.022), (0.1, 0.06, 0.017))):
        blobs += k.labelled("Tail", [((tip.x + dx, tip.y, BOTTOM + dz), (r, r, r))])
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    """Blue, lighter where the wind winds round (helix bands of light), lighter on top."""
    c = axis(co.z)
    ang = math.atan2(co.x - c.x, -(co.y - c.y))
    band = 0.5 + 0.5 * math.sin(2 * ang + co.z * 16.0)
    return tuple(BLUE.lerp(BLUE_LIGHT, band * 0.45 * k.smoothstep(0.2, 0.6, n.z + 0.6)))


def masks(co: Vector, n: Vector) -> tuple:
    """R: purple streaks winding round the funnel (not over the face or arms); B: the dark swirling
    inside of the funnel's top."""
    c = axis(co.z)
    ang = math.atan2(co.x - c.x, -(co.y - c.y))
    streak = k.smoothstep(0.6, 0.85, math.sin(2 * ang - co.z * 34.0 + 1.0))  # tight bands winding round (wide ones read as a sash)
    face = k.smoothstep(0.25, 0.16, (Vector((co.x, 0, co.z)) - Vector((0, 0, HEAD.z))).length) * k.smoothstep(-0.1, -0.2, co.y)
    arms = k.smoothstep(1.0, 0.98, co.z) * k.smoothstep(0.76, 0.78, co.z) * k.smoothstep(-0.2, -0.26, co.y)
    rel = co - MOUTH
    d = Vector((rel.x / MOUTH_HALF[0], rel.y / MOUTH_HALF[1], rel.z / MOUTH_HALF[2])).length
    inside = k.smoothstep(1.4, 1.1, d)
    return (streak * (1.0 - face) * (1.0 - arms) * (1.0 - inside), 0.0, inside)


def shade(sh: k.Shader) -> None:
    sh.region(0, PURPLE, width=0.3)
    sh.region(2, INSIDE, width=0.2)
    sh.noise(1.0, size=0.12, amount=0.08, stretch=(1.0, 1.0, 0.25), depth=0.001)  # wind streaks
    sh.noise(1.0, size=0.3, amount=0.05)


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_DIR = (0.5, -1.0, 0.1)  # +X side
SMIRK_DIR = (0.0, -1.0, -0.4)


def build_face(body, mats: dict) -> dict:
    """The eyes (bones eye.L and eye.R) and the smirk (bone mouth)."""
    bvh = k.body_bvh(body)
    out = {}
    for s in (1, -1):
        out["eye.L" if s > 0 else "eye.R"] = k.cartoon_eye(bvh, HEAD + Vector((0, 0.1, 0)), Vector((EYE_DIR[0] * s, EYE_DIR[1], EYE_DIR[2])), mats, s, size=(0.085, 0.056),
                               lid_width=0.011, sink=0.012, slant=28)
    m = {"label": "Mouth", "smooth": True}
    # a sly smirk: low on the left, curling up on the right
    smirk = [Vector((0.5 * t, -1.0, -0.4 + 0.12 * t + 0.2 * max(0.0, t) ** 2)) for t in (-1 + 2 * i / 12 for i in range(13))]
    out["mouth"] = [k.part("Smirk", k.tube(k.curve_on(bvh, HEAD + Vector((0, 0.1, 0.0)), smirk), 0.008, 6), mats["M_Dark"], **m)]
    for s in (1, -1):  # a heavy dark line along each brow, low at the middle: the card's scowl
        pts = [Vector((s * (0.05 + 0.2 * t), -1.0, 0.3 + 0.12 * t)) for t in (i / 8 for i in range(9))]
        out.setdefault("top", []).append(k.part(f"BrowLine{s}", k.tube(k.curve_on(bvh, HEAD + Vector((0, 0.1, 0.0)), pts, lift=0.012), 0.014, 6),
                                   mats["M_Dark"], label="Brows", smooth=True))
    return out


def build_wind(body, mats: dict) -> tuple:
    """Streaks of purple and orange wind winding round the funnel, standing a little out of it
    (they bend with it: attach_parts "skin"), and things caught in the wind, each sunk into the
    funnel's side so none floats: leaves, pebbles and little orange cogs."""
    bvh = k.body_bvh(body)
    streaks = []
    for i, (mat, turns, phase, start, width) in enumerate((("M_Streak", 1.6, 0.4, 0.05, 0.04), ("M_StreakOrange", 1.4, 2.6, 0.25, 0.03),
                                                           ("M_Streak", 1.2, 4.4, 0.4, 0.035), ("M_StreakOrange", 1.0, 1.4, 0.55, 0.028))):
        z0, z1 = TOP - 0.06, BOTTOM + 0.15

        def ax(t, z0=z0, z1=z1):
            return axis(z0 + (z1 - z0) * t)

        def rad(t, z0=z0, z1=z1, i=i):  # each streak at its own radius: crossing at one radius z-fights
            return radius(z0 + (z1 - z0) * t) * 1.2 + 0.015 + 0.012 * i

        bm = st.helix_band(ax, rad, turns, width, 0.03, start=start, phase=phase)
        streaks.append(k.part(f"Streak{i}", bm, mats[mat], smooth=True, label="Wind streaks", group="Wind"))
    # layered wisps of wind peeling off the funnel to points, round the open top, the waist and the
    # tail (none across the face or arms), each ring a little turned from the one above
    blades = []
    front = -math.pi / 2
    rings = [  # height, how many, sweep, width, flare, skip the front
        (TOP - 0.03, 8, 1.0, 0.12, 0.22, False),
        (1.1, 6, 0.9, 0.11, 0.2, True),
        (0.72, 6, 0.85, 0.09, 0.17, False),
        (0.46, 4, 0.8, 0.065, 0.12, False),
    ]
    mats_cycle = ("M_Blade", "M_StreakOrange", "M_Blade", "M_Streak")
    n = 0
    for ring, (z0, count, sweep, width, flare, skip) in enumerate(rings):
        for j in range(count):
            a = front + 2 * math.pi * (j + 0.5 * ring) / count
            off = (a - front + math.pi) % (2 * math.pi) - math.pi  # angle from the front
            if skip and abs(off) < 1.25:
                continue
            if ring == 2 and abs(off) < 0.5:  # under the crossed arms: start it beside them
                a += 0.6
            bm = st.wind_blade(axis, radius, z0 + 0.02 * (j % 2), a, sweep, 0.05, width, 0.026 + 0.002 * (n % 3), flare, lift=0.07)
            blades.append(k.part(f"Blade{n}", bm, mats[mats_cycle[n % 4]], smooth=True, label="Wind blades", group="Wind"))
            n += 1
    swirl = st.swirl(MOUTH - Vector((0, 0, 0.065)), (0, 0, 1), (1, 0, 0), 0.18, 0.03, 1.6, 0.045, 0.012, mats,
                     "InnerSwirl", "Swirl inside", group="Wind")
    debris = []
    things = [  # kind, height, angle round (degrees, 0 = front, + towards +X), size
        ("leaf", 1.3, 60, 0.1), ("leaf", 0.95, -110, 0.09), ("leaf", 0.62, 150, 0.08), ("leaf", 1.2, -60, 0.08),
        ("rock", 1.05, 120, 0.04), ("rock", 0.75, -150, 0.035), ("rock", 1.32, -140, 0.04),
        ("cog", 1.25, 165, 0.06), ("cog", 0.82, 80, 0.05),
    ]
    for i, (kind, z, a, size) in enumerate(things):
        c = axis(z)
        d = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0.0))
        loc, nrm = k.surface(bvh, c, d)
        lab = {"label": "Caught in the wind", "group": "Wind"}
        if kind == "leaf":
            tangent = nrm.cross(Vector((0, 0, 1))).normalized()
            bm = k.leaf(loc - nrm * 0.02, (tangent + nrm * 0.6 + Vector((0, 0, 0.3))).normalized(), nrm, size * 1.6, size * 0.8, curl=0.2, thickness=0.01)
            debris.append(k.part(f"Leaf{i}", bm, mats["M_Leaf"], smooth=True, **lab))
        elif kind == "rock":
            debris.append(k.part(f"Rock{i}", k.rock(loc + nrm * size * 0.4, (size, size * 0.85, size * 0.75), seed=i), mats["M_Rock"], **lab))
        else:
            debris.append(k.part(f"Cog{i}", st.cog(loc + nrm * size * 0.35, (nrm + Vector((0, 0, 0.4))).normalized(), size, teeth=8,
                                                   thickness=size * 0.4), mats["M_Cog"], **lab))
    return streaks, blades, swirl, debris


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    FACE_PIVOT = HEAD + Vector((0, 0.1, 0))  # where the face's rays start (build_face)
    return [
        ("root", (0, 0, 0), (0, 0.25, 0), None),
        ("core", tuple(axis(0.75)), tuple(axis(1.05)), "root"),
        ("top", tuple(axis(1.05)), tuple(axis(TOP + 0.05)), "core"),
        ("tail.1", tuple(axis(0.75)), tuple(axis(0.48)), "core"),
        ("tail.2", tuple(axis(0.48)), tuple(axis(0.28)), "tail.1"),
        ("tail.3", tuple(axis(0.28)), tuple(axis(0.2)), "tail.2"),
        ("tail.4", tuple(axis(0.2)), tuple(axis(BOTTOM)), "tail.3"),
        # the face's bones turn about a point inside the funnel, so the eyes and smirk slide over it
        ("eye.L", tuple(FACE_PIVOT), tuple(FACE_PIVOT + Vector(EYE_DIR).normalized() * 0.2), "top"),
        ("eye.R", tuple(FACE_PIVOT), tuple(FACE_PIVOT + Vector((-EYE_DIR[0], EYE_DIR[1], EYE_DIR[2])).normalized() * 0.2), "top"),
        ("mouth", tuple(FACE_PIVOT), tuple(FACE_PIVOT + Vector(SMIRK_DIR).normalized() * 0.2), "top"),
    ]


TAILS = ("tail.1", "tail.2", "tail.3", "tail.4")


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90  # 3 s


def idle_pose(t: float) -> tuple:
    """Swaying in an S, the tail whipping after the body (each bone later), a slow turn."""
    w = 2 * math.pi * t
    lift, size = k.float_bob(t, FLOAT, bob=0.03, squash=0.01)
    rot = {
        "core": (2.0 * math.sin(w + 0.4), 3.0 * math.sin(w), 4.0 * math.sin(w)),
        "top": (-2.5 * math.sin(w - 0.4), 0, -3.0 * math.sin(w - 0.6)),
    }
    for i, bone in enumerate(TAILS, start=1):
        rot[bone] = (5 * math.sin(w - 0.6 * i), 0, 9 * math.sin(w - 0.8 * i))
    glance = 2.0 * math.sin(w + 1.2)  # the eyes look about, the smirk a little after
    rot.update({"eye.L": (0, 0, glance), "eye.R": (0, 0, glance), "mouth": (0, 0, 1.0 * math.sin(w + 0.6))})
    return rot, {"core": (0, 0, lift)}, {"core": size}


ATTACK_FRAMES = 48
ATTACK_KEYS = [
    (0, {}, {"core": (0, 0, FLOAT)}, {}),
    # anticipation: it leans back and draws up, the tail coiling
    (12, {"core": (-10, 0, -40), "top": (-4, 0, 0), "tail.1": (14, 0, 0), "tail.2": (12, 0, 0)}, {"core": (0, 0.08, FLOAT + 0.03)}, {}),
    # the spin: a full turn as it lunges forward, the tail flung out
    (18, {"core": (12, 0, 140), "top": (6, 0, 0), "tail.1": (-18, 0, 20), "tail.2": (-14, 0, 25)}, {"core": (0, -0.16, FLOAT)}, {}),
    (24, {"core": (14, 0, 320), "top": (8, 0, 0), "tail.1": (-20, 0, -15), "tail.2": (-16, 0, -20)}, {"core": (0, -0.22, FLOAT - 0.01)}, {}),
    (30, {"core": (6, 0, 368), "top": (2, 0, 0), "tail.1": (-6, 0, 10), "tail.2": (-4, 0, 14)}, {"core": (0, -0.18, FLOAT)}, {}),
    (39, {"core": (-2, 0, 358), "tail.1": (3, 0, -4)}, {"core": (0, -0.03, FLOAT)}, {}),
    (48, {"core": (0, 0, 360)}, {"core": (0, 0, FLOAT)}, {}),
]

HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {"core": (0, 0, FLOAT)}, {}),
    (3, {"core": (-14, 0, 8), "top": (-8, 0, 6), "tail.1": (12, 0, 0)}, {"core": (0, 0.12, FLOAT)}, {"core": 0.95}),
    (9, {"core": (-5, 0, -3), "top": (4, 0, -2), "tail.1": (-6, 0, 0)}, {"core": (0, 0.1, FLOAT + 0.01)}, {"core": 1.02}),
    (15, {"core": (2, 0, 1)}, {"core": (0, 0.03, FLOAT)}, {}),
    (24, {}, {"core": (0, 0, FLOAT)}, {}),
]

WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """Tipped forward, swaying side to side twice a loop, the tail streaming back and whipping."""
    w = 2 * math.pi * t
    rot = {"core": (9 + 2 * math.sin(2 * w), 4 * math.sin(w), 5 * math.sin(w)), "top": (-3, 0, -3 * math.sin(w - 0.5))}
    for i, bone in enumerate(TAILS, start=1):
        rot[bone] = (-8 + 4 * math.sin(2 * w - 0.7 * i), 0, 12 * math.sin(w - 0.8 * i))
    loc = {"core": (0, -0.015 * math.sin(2 * w), FLOAT + 0.015 + 0.015 * math.sin(2 * w - 0.6))}
    return rot, loc, {}


def lagged(keys: list, frames: int):
    """A key-pose move with a full spin about the vertical (z): the last key's 360 degrees is the
    same pose as 0, written as 0 on the last frame, so the move ends exactly where it started."""
    def pose(t: float) -> tuple:
        rot, loc, scale = k.keyed(keys, t * frames)
        if "core" in rot:
            x, y, z = rot["core"]
            rot["core"] = (x, y, z % 360.0 if t >= 1.0 else z)
        return rot, loc, scale
    return pose


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Galeforce", body_blobs(), VOXEL, TRI_BUDGET_BODY, sole=False, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.6, ao=0.5, top=0.08)
    face = build_face(body, mats)
    streaks, blades, swirl, debris = build_wind(body, mats)
    rig = k.build_rig("Galeforce", bone_specs())
    k.skin_body(body, rig)
    k.merge_groups(body, {b: "top" for b in face if b != "top"})  # the face's bones carry only the face
    k.attach_parts(body, {**face, "top": face.get("top", []) + swirl, "skin": streaks + blades, "body": debris})
    k.build_clips(rig, idle_pose, k.sampled(lagged(ATTACK_KEYS, ATTACK_FRAMES), ATTACK_FRAMES),
                  idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(lambda t: k.keyed(HIT_KEYS, t * HIT_FRAMES), HIT_FRAMES),
                         "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    k.finish(TITAN_ID, a, body, rig, [p for ps in face.values() for p in ps] + streaks + blades + swirl + debris)


main()
