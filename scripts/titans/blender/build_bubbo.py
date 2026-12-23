"""Builds Bubbo (the small, round puffer fish) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_bubbo.py -- \
      --out assets/titans/bubbo.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out bubbo.parts.json]
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a round peach puffer with a cream belly, light bubble spots with a thin darker rim,
pink cheeks, big glossy black eyes with two white glints, a small "o" mouth, blue fan fins on both
sides (and a small tail fin behind). It floats 4.4 cm up. About 0.91 m tall (its top 0.95 m up), front faces -Y.

The look follows docs/art-style.md: soft shade baked into the paint, a soft
belly edge, puffy rounded fins (thick at the root, thin at the scalloped rim, no flat faces), a bold
dark lid line over each eye, and moves with weight sampled on every frame: `idle` (a bob with the fins
and tail lagging the body), `attack` (draws back and squashes, puffs up in a lunge, overshoots, lets
the air out past rest and settles), `hit` (knocked back and squashed, wobbles back) and `walk` (swims
forward on the spot: a paddle of the fins every step).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "bubbo"
## Shape knobs (titan_kit, "Shape knobs"): each default is the number the committed model is built with.
KNOBS = [
    k.knob("belly_fullness", "Belly fullness", "Belly", 1.0, 0.95, 1.15, "x"),
    k.knob("side_fin_size", "Side fin size", "Side fins", 0.25, 0.19, 0.31, "m"),
    k.knob("tail_fin_size", "Tail fin size", "Tail fin", 0.17, 0.12, 0.23, "m"),
    k.knob("eye_size", "Eye size", "Eyes", 1.0, 0.85, 1.15, "x"),
    k.knob("head_bump_size", "Head bump size", "Head bumps", 1.0, 0.6, 1.5, "x"),
]
K = k.knob_values(TITAN_ID, KNOBS)
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Fin": ((0.10, 0.36, 0.85), 0.7, 0.0, 0.0),
    "M_FinRib": ((0.02, 0.12, 0.45), 0.7, 0.0, 0.0),
    "M_EyeWhite": ((0.85, 0.85, 0.85), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.008, 0.008, 0.012), 0.08, 0.0, 0.0),
    "M_Lid": ((0.012, 0.008, 0.008), 0.8, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.2),
    "M_Mouth": ((0.12, 0.02, 0.02), 0.8, 0.0, 0.0),
}
PEACH = Vector((0.95, 0.42, 0.13))
PEACH_TOP = Vector((0.85, 0.30, 0.07))
CREAM = (0.98, 0.70, 0.40)
BLUSH = (0.95, 0.16, 0.20)
BUBBLE = (1.0, 0.80, 0.52)
BUBBLE_RIM = (0.62, 0.26, 0.07)

CENTRE = Vector((0.0, 0.0, 0.415))
RADII = Vector((0.43, 0.39, 0.40))
TRI_BUDGET_BODY = 6500
VOXEL = 0.009
## Rounds of volume-keeping smoothing on the sculpt (titan_kit.remesh_and_sole), as Diamondknite.
RELAX = 14
## How high it floats at rest (m, the body bone's lift).
FLOAT = 0.10  # high enough that the idle bob and the squashes never touch the ground


def on_body(theta: float, phi: float, scale: float = 1.0) -> Vector:
    """A point on the body's ellipsoid: theta degrees round from the front (+ towards +X), phi up."""
    t, p = math.radians(theta), math.radians(phi)
    return CENTRE + Vector((RADII.x * math.cos(p) * math.sin(t), -RADII.y * math.cos(p) * math.cos(t),
                            RADII.z * math.sin(p))) * scale


def body_blobs() -> list:
    blobs: list = [(tuple(CENTRE), tuple(RADII))]
    blobs += k.labelled("Belly", [(tuple(CENTRE + Vector((0, 0.05, -0.04))), k.scaled((0.40, 0.36, 0.36), K["belly_fullness"]))])  # a fuller bottom
    blobs += k.labelled("Lips", [(tuple(on_body(0, -14, 0.93)), (0.07, 0.05, 0.05))])  # the lips round the mouth
    blobs += k.labelled("Tail", [(tuple(on_body(180, 0, 0.92)), (0.12, 0.10, 0.11))])  # the tail stump
    for s in (1, -1):  # the little bumps on top
        blobs += k.labelled(f"{k.side(s)} head bump", [(tuple(on_body(28 * s, 72, 0.96)), k.scaled((0.06, 0.06, 0.05), K["head_bump_size"]))],
                            "Head bumps")
    return blobs


# ---- paint -----------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(PEACH.lerp(PEACH_TOP, k.smoothstep(0.45, 0.82, co.z) * 0.8))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the cream belly (the lower front, its edge waving gently), G: the pink cheeks, B: where
    bubbles show."""
    rel = co - CENTRE
    wave = 0.012 * math.sin(math.atan2(rel.x, -rel.y) * 5.0)
    belly_line = -0.05 - 0.22 * k.smoothstep(0.0, 0.38, rel.y) + wave  # sinks towards the back (peach there)
    belly = min(1.0, max(0.0, 0.5 + (belly_line - rel.z) * 6.0))
    cheeks = 0.0
    for s in (1, -1):
        d = (co - on_body(40 * s, -6)).length
        cheeks = max(cheeks, min(1.0, max(0.0, 0.5 + (0.085 - d) * 7.0)))
    bubbles = 1.0 - 0.6 * k.smoothstep(0.3, 0.7, belly)
    return (belly, cheeks, bubbles)


def shade(sh: k.Shader) -> None:
    sh.region(0, CREAM, width=0.16)
    sh.region(1, BLUSH, width=0.3)
    sh.spots(sh.masks[2], size=0.12, radius=0.27, colour=BUBBLE, bump=0.003, ring=(BUBBLE_RIM, 0.1))
    sh.noise(1.0, size=0.25, amount=0.06)
    sh.noise(1.0, size=0.05, amount=0.025)


# ---- hard parts ------------------------------------------------------------------------------
def soft_fan(root: Vector, out: Vector, up: Vector, radius: float, spread: float, scallops: int,
             thickness: float, rings: int = 5) -> tuple:
    """A puffy rounded fan fin: thick at the root and thinning to a soft scalloped rim, so it has no
    flat faces (docs/art-style.md: round, soft volumes). Two curved skins (front and back) meet
    along the rim. Returns (fin, ribs): the ribs lie on both skins."""
    out, up = out.normalized(), (up - out * up.dot(out)).normalized()
    normal = out.cross(up)
    steps = scallops * 6
    bm = bmesh.new()

    def point(i: int, j: int, side: int) -> Vector:
        a = math.radians(-spread + 2 * spread * i / steps)
        bulge = 1.0 - 0.12 * abs(math.sin(math.pi * scallops * i / steps))  # a scalloped edge
        r = j / rings
        p = root - out * 0.03 * (1 - r) + (out * math.cos(a) + up * math.sin(a)) * radius * bulge * r
        puff = thickness * 0.5 * max(0.0, 1.0 - r * r) ** 0.6  # thick at the root, a rim of no width
        return p + normal * side * (puff + 0.0008)

    grid = {side: [[bm.verts.new(point(i, j, side)) for j in range(rings + 1)] for i in range(steps + 1)] for side in (1, -1)}
    f, b = grid[1], grid[-1]
    for i in range(steps):
        for j in range(rings):
            bm.faces.new((f[i][j], f[i + 1][j], f[i + 1][j + 1], f[i][j + 1]))
            bm.faces.new((b[i][j + 1], b[i + 1][j + 1], b[i + 1][j], b[i][j]))
        bm.faces.new((f[i][rings], f[i + 1][rings], b[i + 1][rings], b[i][rings]))  # the rim
    for i, flip in ((0, False), (steps, True)):  # the two straight sides
        for j in range(rings):
            q = (f[i][j], f[i][j + 1], b[i][j + 1], b[i][j])
            bm.faces.new(q[::-1] if flip else q)
    # the root of each skin is one point (the fan's centre): merge it, so no face there has no area
    bmesh.ops.remove_doubles(bm, verts=[f[i][0] for i in range(steps + 1)] + [b[i][0] for i in range(steps + 1)], dist=1e-5)
    ribs = []
    for i in range(scallops + 1):
        idx = round(i * steps / scallops * 0.8 + steps * 0.1)
        for side in (1, -1):
            pts = [point(idx, j, side) + normal * side * 0.002 for j in range(1, rings)]
            ribs.append(k.tube(pts, [0.006 - 0.0008 * j for j in range(len(pts))], 6))
    return bm, ribs


def build_fins(mats: dict) -> dict:
    out = {}
    for s, bone in ((1, "fin.L"), (-1, "fin.R")):
        root = on_body(80 * s, 2, 0.94)
        fin, ribs = soft_fan(root, Vector((s, 0.25, 0.05)), Vector((0, 0, 1)), K["side_fin_size"], 46, 3, 0.05)
        name = f"{k.side(s)} fin"
        out[bone] = [k.part(f"Fin{s}", fin, mats["M_Fin"], smooth=True, label=name, group="Side fins")] + \
            [k.part(f"FinRib{s}_{i}", r, mats["M_FinRib"], smooth=True, label=name, group="Side fins") for i, r in enumerate(ribs)]
    root = on_body(180, 2, 1.12)
    fin, ribs = soft_fan(root, Vector((0, 1, 0.1)), Vector((0, 0, 1)), K["tail_fin_size"], 45, 3, 0.045)
    out["tail.2"] = [k.part("TailFin", fin, mats["M_Fin"], smooth=True, label="Tail fin")] + \
        [k.part(f"TailRib{i}", r, mats["M_FinRib"], smooth=True, label="Tail fin") for i, r in enumerate(ribs)]
    return out


def build_face(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    out = {}
    e = K["eye_size"]
    for s, bone in ((1, "eye.L"), (-1, "eye.R")):
        aim = on_body(24 * s, 12) - CENTRE
        loc, nrm = k.surface(bvh, CENTRE, aim)
        rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
        white = k.ellipsoid(loc - nrm * 0.03, Vector(k.scaled((0.105, 0.125, 0.05), e)), (24, 12), rot)
        pupil = k.ellipsoid(loc - nrm * 0.005, Vector(k.scaled((0.088, 0.108, 0.04), e)), (24, 12), rot)
        side = nrm.cross(Vector((0, 0, 1))).normalized() * s
        up = side.cross(nrm).normalized() * s
        glints = [k.ellipsoid(loc + nrm * 0.03 + up * (0.04 * e) - side * (0.03 * e) * s, Vector(k.scaled((0.028, 0.034, 0.012), e)), (12, 6), rot),
                  k.ellipsoid(loc + nrm * 0.03 - up * (0.035 * e) + side * (0.035 * e) * s, Vector(k.scaled((0.014, 0.016, 0.008), e)), (10, 5), rot)]
        # The lid line: a bold dark arc over the top of the eye, thickest towards the outer corner,
        # running a little past it and flicking up (docs/art-style.md, faces).
        # It lies on the skin just outside the white's visible edge (the eye is sunk in the body).
        lateral = Vector((s, 0, 0)) - nrm * nrm.x * s
        lateral.normalize()
        upward = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        lid = []
        radii = []
        for i in range(11):
            a = math.radians(172 - 152 * i / 10)  # from the inner corner over the top to the outer
            outer = 0.5 + 0.5 * math.cos(a)  # 0 at the inner corner, 1 at the outer
            p = loc + (lateral * math.cos(a) * 0.097 + upward * math.sin(a) * 0.114) * ((1.0 + 0.05 * outer) * e)
            hit, hn = k.surface(bvh, CENTRE, p - CENTRE)
            lid.append(hit + hn * 0.003)
            radii.append(0.006 + 0.007 * outer)
        hit, hn = k.surface(bvh, CENTRE, lid[-1] + lateral * (0.03 * e) + upward * (0.024 * e) - CENTRE)
        lid.append(hit + hn * 0.002)
        radii.append(0.0035)
        eye = {"label": f"{k.side(s)} eye", "group": "Eyes", "smooth": True}
        out[bone] = [k.part(f"EyeWhite{s}", white, mats["M_EyeWhite"], **eye),
                     k.part(f"Pupil{s}", pupil, mats["M_Pupil"], **eye),
                     k.part(f"Lid{s}", k.tube(lid, radii, 8), mats["M_Lid"], **eye)] + \
            [k.part(f"Glint{s}_{i}", g, mats["M_Glint"], **eye) for i, g in enumerate(glints)]
    loc, nrm = k.surface(bvh, CENTRE, on_body(0, -14) - CENTRE)
    rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    out["mouth"] = [k.part("Mouth", k.ellipsoid(loc - nrm * 0.01, Vector((0.03, 0.038, 0.025)), (16, 8), rot),
                           mats["M_Mouth"], smooth=True, label="Mouth")]
    return out


# ---- skeleton --------------------------------------------------------------------------------
def bone_specs() -> list:
    c = CENTRE
    return [
        ("root", (0, 0, 0), (0, 0.25, 0), None),
        ("body", (0, 0, 0.05), tuple(c), "root"),
        ("top", tuple(c), (0, 0, 0.8), "body"),
        ("fin.L", tuple(on_body(80, 2, 0.6)), tuple(on_body(90, 2, 1.3)), "body"),
        ("fin.R", tuple(on_body(-80, 2, 0.6)), tuple(on_body(-90, 2, 1.3)), "body"),
        ("tail.1", tuple(on_body(180, 0, 0.6)), tuple(on_body(180, 0, 1.0)), "body"),
        ("tail.2", tuple(on_body(180, 0, 1.0)), tuple(on_body(180, 0, 1.4)), "tail.1"),
        ("eye.L", tuple(on_body(24, 12, 0.7)), tuple(on_body(24, 12, 1.05)), "body"),
        ("eye.R", tuple(on_body(-24, 12, 0.7)), tuple(on_body(-24, 12, 1.05)), "body"),
        ("mouth", tuple(on_body(0, -14, 0.7)), tuple(on_body(0, -14, 1.05)), "body"),
    ]


# ---- clips (docs/art-style.md, Movement) -------------------------------------------------------
# A floater has no feet to plant: its weight shows in the bob (the body leads, the fins and the tail
# follow a beat later), in squash before a push and in overshoot after it.
IDLE_FRAMES = 90  # 3 s


def idle_pose(t: float) -> tuple:
    """Bobbing in the water: up and down once a loop with a slow roll, the body a little fuller at
    the bottom of the bob (it settles into the water), the fins paddling twice a loop a beat after
    the body, the tail swaying after them, the eyes drifting."""
    w = 2 * math.pi * t
    bob = math.sin(w)
    rot = {
        "body": (3.0 * math.sin(w + 0.6), 0, 3.5 * math.sin(w)),
        "fin.L": (0, 24 * math.sin(2 * w - 0.9), 9 * math.sin(2 * w + 0.2)),
        "fin.R": (0, -24 * math.sin(2 * w - 1.2), -9 * math.sin(2 * w - 0.1)),
        "tail.1": (0, 0, 9 * math.sin(w - 0.9)),
        "tail.2": (0, 0, 15 * math.sin(w - 1.6)),
        "eye.L": (0, 0, 3 * math.sin(w + 2.0)),
        "eye.R": (0, 0, 3 * math.sin(w + 2.0)),
    }
    loc = {"body": (0, 0, FLOAT + 0.035 * bob)}
    scale = {"body": 1.0 - 0.018 * bob}  # fullest at the bottom of the bob, at rest size where the loop starts
    return rot, loc, scale


ATTACK_FRAMES = 48
ATTACK_KEYS = [  # frame, rotations, locations, scales
    (0, {}, {"body": (0, 0, FLOAT)}, {}),
    # anticipation: draws back and down, squashes small, fins folded back
    (9, {"body": (-10, 0, 0), "fin.L": (0, -35, -10), "fin.R": (0, 35, 10), "tail.1": (14, 0, 0)},
     {"body": (0, 0.08, FLOAT - 0.02)}, {"body": 0.88, "mouth": 0.7}),
    # the puff: fast, up and forward
    (13, {"body": (8, 0, 0), "fin.L": (0, 50, 22), "fin.R": (0, -50, -22), "tail.2": (0, 0, 20)},
     {"body": (0, -0.20, FLOAT + 0.12)}, {"body": 1.36, "mouth": 1.5}),
    # overshoot: a little too big and too far
    (16, {"body": (10, 0, 0), "fin.L": (0, 56, 26), "fin.R": (0, -56, -26), "tail.2": (0, 0, -18)},
     {"body": (0, -0.24, FLOAT + 0.13)}, {"body": 1.42, "mouth": 1.55}),
    # hold, wobbling
    (22, {"body": (4, 0, 0), "fin.L": (0, 40, 20), "fin.R": (0, -40, -20), "tail.2": (0, 0, 16)},
     {"body": (0, -0.21, FLOAT + 0.11)}, {"body": 1.33, "mouth": 1.45}),
    (27, {"body": (6, 0, 0), "fin.L": (0, 46, 24), "fin.R": (0, -46, -24), "tail.2": (0, 0, -12)},
     {"body": (0, -0.21, FLOAT + 0.12)}, {"body": 1.37, "mouth": 1.45}),
    # lets the air out, shrinking past rest as it drifts back
    (37, {"body": (-4, 0, 0), "fin.L": (0, -12, 0), "fin.R": (0, 12, 0)},
     {"body": (0, 0.02, FLOAT - 0.01)}, {"body": 0.95, "mouth": 0.9}),
    (48, {}, {"body": (0, 0, FLOAT)}, {}),
]

HIT_FRAMES = 24
HIT_KEYS = [  # struck from the front: knocked back and squashed, eyes squeezed, wobbling back
    (0, {}, {"body": (0, 0, FLOAT)}, {}),
    (3, {"body": (-16, 0, 6), "fin.L": (0, -30, 0), "fin.R": (0, 30, 0)},
     {"body": (0, 0.12, FLOAT - 0.015)}, {"body": 0.86, "eye.L": 0.8, "eye.R": 0.8}),
    (8, {"body": (-8, 0, -4), "fin.L": (0, 20, 0), "fin.R": (0, -20, 0)},
     {"body": (0, 0.15, FLOAT + 0.02)}, {"body": 1.06, "eye.L": 0.9, "eye.R": 0.9}),
    (14, {"body": (4, 0, 2)}, {"body": (0, 0.06, FLOAT)}, {"body": 0.97}),
    (19, {"body": (-1.5, 0, 0)}, {"body": (0, 0.01, FLOAT)}, {"body": 1.01}),
    (24, {}, {"body": (0, 0, FLOAT)}, {}),
]


def lagged(keys: list, frames: int, delays: dict):
    """A pose function over the key poses where the tail bones follow the body's turn and lean a few
    frames later (follow-through), each later than the one before."""
    def pose(t: float) -> tuple:
        frame = t * frames
        rot, loc, scale = k.keyed(keys, frame)
        fade = k.settled(keys, frame)  # at rest by the last frame
        for bone, (delay, share) in delays.items():
            late = frame - delay
            x = k.spline(keys, late, "body", 0, 0) * fade
            z = k.spline(keys, late, "body", 0, 2) * fade
            own = rot.get(bone, (0.0, 0.0, 0.0))
            rot[bone] = (own[0] - x * share, own[1], own[2] - z * share * 1.5)
        return rot, loc, scale
    return pose


TAIL_LAG = {"tail.1": (2.0, 0.8), "tail.2": (4.0, 1.2)}

WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """Swimming forward on the spot (one loop, two strokes): it tips into each stroke, the fins
    sweep back together and recover, the body surges a little forward and up on each stroke and
    the tail sweeps side to side a beat behind."""
    w = 2 * math.pi * t
    stroke = math.sin(2 * w)
    rot = {
        "body": (6 + 3 * math.sin(2 * w + 0.5), 0, 4 * math.sin(w)),
        "fin.L": (0, 34 * stroke, 12 * math.sin(2 * w + 1.2)),
        "fin.R": (0, -34 * stroke, -12 * math.sin(2 * w + 1.2)),
        "tail.1": (0, 0, 16 * math.sin(w - 0.8)),
        "tail.2": (0, 0, 24 * math.sin(w - 1.5)),
    }
    loc = {"body": (0, -0.02 * math.sin(2 * w - 0.6), FLOAT + 0.02 + 0.025 * math.sin(2 * w - 0.6))}
    scale = {"body": 1.0 + 0.015 * math.sin(2 * w + 1.0)}
    return rot, loc, scale


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Bubbo", body_blobs(), VOXEL, TRI_BUDGET_BODY, sole=False, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.7, ao=0.5, top=0.08)
    face = build_face(body, mats)
    fins = build_fins(mats)
    rig = k.build_rig("Bubbo", bone_specs())
    k.skin_body(body, rig)
    k.merge_groups(body, {"eye.L": "body", "eye.R": "body", "mouth": "body", "fin.L": "body", "fin.R": "body"})
    k.attach_parts(body, {**face, **fins})
    k.build_clips(rig, idle_pose, k.sampled(lagged(ATTACK_KEYS, ATTACK_FRAMES, TAIL_LAG), ATTACK_FRAMES),
                  idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(lagged(HIT_KEYS, HIT_FRAMES, TAIL_LAG), HIT_FRAMES),
                         "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    k.finish(TITAN_ID, a, body, rig, [p for parts in (*face.values(), *fins.values()) for p in parts])


main()
