"""Builds Pebblump (the little mossy rock, Boulderback's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_pebblump.py -- \
      --out assets/titans/pebblump.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, its own shapes in pebblump_shape.py; the recipe is docs/titan-bar.md.

From the card: a tall uneven boulder cut in large calm planes, sage green in front, olive on its sides, purple-brown
turning orange low down; a thick blanket of moss over its top, hanging down in round lobes, with a sprout of fat leaves; a few
pebbles set in the rock; two big dark eyes seated in its front and a small smile; four blocky stone feet with moss cuffs right
under its flat belly. About 0.8 m tall with its sprout and 0.8 m wide (Boulderback, its next stage, is taller by 1.3 or more).

The boulder is one stone: all of its rock has the same bone weights, so it never bends and nothing slides on it (only the moss's hanging
rim is loose, and trails it). Feet, pebbles, sprout
and eyelids are joined to it before the bake (one picture, one finish) and are their own objects again after it.

Moves, sampled on every frame, feet held where they stand: `idle` (9 s: it breathes and looks round, wiggles down into a short
squat, winks and pops up, and blinks now and then, shortly), `attack` (1.3 s: a smash, crouches back, leaps with an open grin and
thumps down 0.29 s in, as a strike does), `hit` (0.9 s: knocked back, eyes screwed up, mouth round, rocking like a stone on a table) and `walk`
(0.9 s: a waddle, the boulder rolling over each step).
"""

import math
import os
import sys
from collections.abc import Callable

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import pebblump_shape as shape  # noqa: E402
import relief_kit as rk  # noqa: E402

TITAN_ID = "pebblump"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.09, 0.024, 0.004), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.01, 0.005, 0.004), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.95), 0.2, 0.0, 0.6),
    "M_Dark": ((0.022, 0.018, 0.01), 0.6, 0.0, 0.0),
    "M_Rock": ((0.3, 0.3, 0.2), 0.75, 0.0, 0.0),  # the pieces' until the bake
}
EYE_WHITE = (0.86, 0.85, 0.78)
FACE = Vector((0.185, 0.285, 0.075))
SIDE = Vector((0.165, 0.212, 0.052))
BARE = np.array((0.27, 0.15, 0.072))  # the bare brown stone of its back and flanks, as on the card
LIT = np.array((0.36, 0.35, 0.15))  # the sunny patch high on its right, tan over sage
PALE = Vector((0.36, 0.4, 0.21))  # a worn edge or chip: dry and dusty, never a yellow shine
UNDER = (0.22, 0.105, 0.045)
EARTH = (0.5, 0.195, 0.05)
BAND = 0.32  # the earth band shares the pebbles' mask: 0 to this much on the rock, 1 on a pebble
STONE = Vector((0.36, 0.25, 0.13))
STONE_DARK = Vector((0.12, 0.07, 0.05))
CRACK = (0.075, 0.05, 0.026)
PEBBLE = {"brown": Vector((0.22, 0.15, 0.075)), "orange": Vector((0.6, 0.2, 0.03))}
MOSS = (0.07, 0.185, 0.005)
MOSS_LIGHT = (0.18, 0.31, 0.014)
MOSS_DARK = (0.018, 0.07, 0.007)

TRI_BUDGET_BODY = 13300
VOXEL = 0.006
PIECE = "PbPiece"  # which piece a point belongs to, through the bake
BAKE_OUT = Vector((0.0, -0.4, 0.0))  # the lids are baked out here, or they and the eyes' places would shade each other

FRONT = [(0.18, -0.191, 0.3), (0.275, -0.196, 0.185), (0.192, -0.191, 0.07), (0.192, -0.268, 0.03)]  # shoulder, elbow, wrist, toe
HIND = [(0.18, 0.177, 0.3), (0.275, 0.182, 0.185), (0.192, 0.182, 0.07), (0.192, 0.105, 0.03)]  # hip, knee, hock, toe
# The leg bones are inside the boulder and move nothing but the feet. Their knees stand out sideways: long enough to rear up and hop, and
# still straight from the side, or the game's own folding of the legs (TitanLegs) would sink the belly into the ground.
SPINE = [(0, 0.17, 0.35), (0, 0.03, 0.35), (0, -0.1, 0.36), (0, -0.15, 0.38), (0, -0.19, 0.39), (0, -0.33, 0.4)]
GROUND = 0.06
FLOOR = 0.025  # at or below the toe tips at rest (a higher floor bends the legs at the first frame)
# The whole boulder rides two bones, one under the chest and one under the head, moved alike: the game turns its head bone to look
# round, and the rock turns with it. They stand on its underside and squash and stretch it (SQUASH).
STONE_RIDE = {"stone.chest": 0.6, "stone.head": 0.4}
MOSS_ROOT = (0.0, 0.0, 0.55)


def foot_out(bone: str, s: int) -> Vector:
    """Where a foot is baked: clear of the belly, or its rays would meet the belly where the two run into each other."""
    return Vector((0.5 * s, 0.4 if bone == "hindpaw" else -0.4, 0.0))


# ---- 1. the pieces: one picture with the body, then their own objects again -------------------------
def make_pieces(body: bpy.types.Object, mats: dict) -> tuple:
    """([(object, what it is)], lids by side, the sprout's root)."""
    bvh, mat = k.body_bvh(body), mats["M_Rock"]
    pieces = []
    for s in (1, -1):
        for bone in shape.FEET:
            pieces.append((shape.foot(bone, s, mat), (bone, s)))
    pieces += [(shape.pebble(bvh, spec, mat), spec[4]) for spec in [*shape.PEBBLES, *shape.TUFTS]]
    leaves, root = shape.sprout(bvh, mat)
    pieces.append((leaves, "sprout"))
    lids = {}
    for s, side in ((1, "L"), (-1, "R")):
        lids[side] = shape.Lid(body, bvh, s, mat)
        pieces.append((lids[side].ob, lids[side]))
    return pieces, lids, root


def join_pieces(body: bpy.types.Object, pieces: list) -> None:
    for i, ob in enumerate([body] + pieces):
        ob.data.attributes.new(PIECE, "INT", "POINT").data.foreach_set("value", [i] * len(ob.data.vertices))
        for p in ob.data.polygons:
            p.material_index = 0
    k.join_all(body, pieces)
    for p in body.data.polygons:
        p.material_index = 0


def split_pieces(body: bpy.types.Object, names: list) -> list:
    out, whole = [], body.data
    for i, name in [*enumerate(names, start=1), (0, body.name)]:
        ob = body if i == 0 else k.link(name, whole.copy())
        bm = bmesh.new()
        bm.from_mesh(whole)
        layer = bm.verts.layers.int[PIECE]
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[layer] != i], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
        if i:
            ob.data.color_attributes.new(k.PART_PAINT, "FLOAT_COLOR", "POINT").data.foreach_set("color", [1.0] * (4 * len(ob.data.vertices)))
            out.append(ob)
    return out


# ---- 2. paint --------------------------------------------------------------------------------
def rock_colours(co: np.ndarray, n: np.ndarray, ragged: np.ndarray) -> np.ndarray:
    """Sage in front, olive round the sides and below (N x 3): two flat tones laid over each other with ragged edges, as painted,
    never one soft fade (a fade reads as clay)."""
    front = rk.ease(0.1, 0.75, -n[:, 1]) * rk.ease(0.2, 0.3, co[:, 2])
    front = 0.1 * front + 0.45 * rk.ease(0.31, 0.34, front + 1.3 * ragged) + 0.45 * rk.ease(0.67, 0.7, front + 1.3 * ragged)
    out = np.array(SIDE) + (np.array(FACE) - np.array(SIDE)) * front[:, None]
    return out + (np.array(FACE) * 1.12 - out) * 0.5 * rk.ease(0.3, 0.9, n[:, 2])[:, None]


def earth_band(co: np.ndarray) -> np.ndarray:
    """The earth it sat in, 0 to 1 downwards (shade() lets it glow through brown into orange, with a patchy edge): highest on its
    left flank, as on the card, low under the face and on its right."""
    a = np.arctan2(co[:, 0], -co[:, 1])
    line = 0.216 + 0.052 * np.cos(a - 1.2) - 0.012 * np.cos(a) + 0.013 * np.sin(3 * a + 0.6) + 0.008 * np.sin(7 * a)
    return np.clip(0.5 + (line - co[:, 2]) / 0.19, 0.0, 1.0)


def paint(body: bpy.types.Object, kinds: list) -> None:
    """Every point's base colour and masks: R moss, G its hanging edge and the shade right under it, B the band of earth (to BAND)
    and pebbles."""
    me = body.data
    count = len(me.vertices)
    which = np.empty(count, dtype=int)
    me.attributes[PIECE].data.foreach_get("value", which)
    co, n = np.empty(count * 3), np.empty(count * 3)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", n)
    co, n = co.reshape(-1, 3), n.reshape(-1, 3)
    moss, edge, stone, colour = np.full(count, -1.0), np.zeros(count), np.zeros(count), np.ones((count, 4))
    for i, kind in enumerate(kinds):
        mine = np.nonzero(which == i)[0]
        if kind == "body":
            moss[mine] = shape.body_moss(co[mine])[0]
            edge[mine] = np.where(moss[mine] > 0.0, rk.ease(0.034, 0.004, moss[mine]), rk.ease(-0.034, -0.022, moss[mine]))
            stone[mine] = BAND * earth_band(co[mine])
            colour[mine, :3] = rock_paint(co[mine], n[mine])
            for lid in (other for other in kinds if isinstance(other, shape.Lid)):  # the rock's soft shade where an eye sits in it
                r = lid.share(co[mine])
                colour[mine, :3] *= (1.0 - 0.24 * rk.ease(1.34, 1.02, r))[:, None]
        elif isinstance(kind, tuple):
            back = np.array(foot_out(*kind))
            moss[mine] = shape.foot_moss(*kind, co[mine] - back, n[mine])
            colour[mine, :3] = [STONE_DARK.lerp(STONE, k.smoothstep(-0.2, 0.9, q[2] * 0.8 - q[1] * 0.75)) for q in n[mine]]
        elif kind in PEBBLE:
            stone[mine], colour[mine, :3] = 1.0, PEBBLE[kind]
        elif isinstance(kind, shape.Lid):
            shut = co[mine] - np.array(BAKE_OUT)  # as the rock it covers
            colour[mine, :3] = rock_paint(shut, kind.rock_normals(shut))
        else:  # the sprout, a tuft
            moss[mine], colour[mine, :3] = 1.0, FACE
    masks = np.stack((0.5 + np.clip(moss / 0.012, -0.5, 0.5), edge, stone, np.ones(count)), 1)
    for name, values in ((k.BODY_COLOURS, colour), (k.BODY_MASKS, masks)):
        me.color_attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", values.ravel())


def rock_paint(co: np.ndarray, n: np.ndarray) -> np.ndarray:
    """The rock's colour (N x 3) at each point: its sage face, bare brown stone from the flanks back (a ragged edge between them), each
    broad plane in a tone of its own, and a pale chip here and there on the edges."""
    calm = rk.ease(0.24, 0.13, np.abs(co[:, 0])) * rk.ease(0.0, -0.2, co[:, 1]) * rk.ease(0.19, 0.27, co[:, 2])  # the face between the eyes stays clean
    tone = 1.0 + (shape.body_facets(co) - 1.0) * (1.0 - 0.8 * calm)
    ragged = 0.2 * (rk.noise(co / 0.15, 4.0) - 0.5) + 0.06 * (rk.noise(co / 0.045, 6.0) - 0.5)
    out = rock_colours(co, n, ragged * (1.0 - calm))
    lit = rk.ease(0.0, 0.006, (co - shape.MIDDLE) @ np.array((-0.62, -0.42, 0.66)) - 0.262 + ragged * 0.35) * (1.0 - calm)
    out += (LIT - out) * 0.6 * lit[:, None]
    back = rk.ease(-0.005, 0.005, co[:, 1] - 0.015 + ragged + 0.3 * np.maximum(0.0, 0.3 - co[:, 2])) * (1.0 - calm)
    out += (BARE - out) * 0.88 * back[:, None]
    out *= 1.0 + 0.22 * (back * rk.ease(0.0, 0.01, co[:, 2] - 0.33 + 0.5 * ragged))[:, None]  # its upper half lies in the light
    out *= (tone * [under_foot(Vector(p)) for p in co])[:, None]
    chips = shape.body_edges(co) * rk.ease(0.5, 0.58, rk.noise(co / 0.045, 9.0)) * rk.ease(0.14, 0.22, co[:, 2]) * (1.0 - calm)
    return out + (np.array(PALE) - out) * 0.55 * chips[:, None]


def under_foot(co: Vector) -> float:
    """The belly's shade where a foot meets it (the feet are baked apart from it)."""
    if co.z > 0.24:
        return 1.0
    near = min((Vector((abs(co.x), co.y)) - Vector(at)).length for at in shape.FEET.values())
    return 1.0 - 0.5 * k.smoothstep(0.17, 0.1, near) * k.smoothstep(0.24, 0.17, co.z)


def relief(body: bpy.types.Object, cracks: list, seams: list) -> Callable:
    """The fine forms, baked in: the cracks, the seams round the pebbles, and the moss lying in soft tufts."""
    count = len(body.data.vertices)
    masks = np.empty(count * 4)
    body.data.color_attributes[k.BODY_MASKS].data.foreach_get("color", masks)
    masks = masks.reshape(-1, 4)
    tree = KDTree(count)
    for v in body.data.vertices:
        tree.insert(v.co, v.index)
    tree.balance()

    def mossy(co: np.ndarray, _n: np.ndarray) -> np.ndarray:
        out = np.zeros(len(co))
        for i, p in enumerate(co):
            near = tree.find_n(p, 3)
            share = [1.0 / (far + 1e-4) for _, _, far in near]
            out[i] = sum(masks[j][0] * w for (_, j, _), w in zip(near, share)) / sum(share)
        return rk.ease(0.6, 1.0, out)

    def bare(co: np.ndarray, n: np.ndarray) -> np.ndarray:
        return 1.0 - mossy(co, n)

    def tufts(co: np.ndarray, n: np.ndarray) -> np.ndarray:
        big = np.abs(rk.noise(co / 0.034, 2.0) - 0.5) * 2.0  # soft hills with narrow valleys between them
        small = np.abs(rk.noise(co / 0.014, 4.0) - 0.5) * 2.0
        inner = rk.ease(0.004, 0.03, shape.body_moss(co)[0])  # its rim stays clean and round
        return (0.0028 * (big - 0.35) + 0.0018 * (small - 0.35)) * mossy(co, n) * inner
    tufts.broad = True  # kept out of sh.groove(): that is for the cracks
    return rk.together(*[rk.folds([line], width=wide, depth=wide * 0.75, lip=0.4, where=bare) for wide, line in cracks],
                       rk.folds(seams, width=0.0065, depth=0.0022, lip=0.2, where=bare), tufts)


def shade(sh: k.Shader) -> None:
    moss = sh.edge(0, 0.3)
    rock = sh.math("SUBTRACT", 1.0, moss)
    sh.noise(1.0, size=0.14, amount=0.05)
    sh.noise(1.0, size=0.03, amount=0.06)
    sh.noise(rock, size=0.006, amount=0.09)  # a fine speckle
    sh.noise(rock, size=0.018, amount=0.05)
    patch = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    patch.inputs["Detail"].default_value = 2.0
    sh.link(sh.scaled_pos(1 / 0.07), patch.inputs["Vector"])
    band = sh.math("ADD", sh.math("DIVIDE", sh.masks[2], BAND), sh.math("MULTIPLY", sh.math("SUBTRACT", patch.outputs["Fac"], 0.5), 0.75))
    bare = sh.math("MULTIPLY", rock, sh.math("SUBTRACT", 1.0, sh.edge(2, 0.2)))
    sh.tint(sh.math("MULTIPLY", sh.ramp(band, 0.5, 0.54), bare), UNDER, 0.62)
    sh.tint(sh.math("MULTIPLY", sh.ramp(band, 0.68, 0.73), bare), EARTH, 0.85)
    specks = sh.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="F1")  # crumbs of earth over the band, as on the card
    sh.link(sh.scaled_pos(1 / 0.055), specks.inputs["Vector"])
    sh.tint(sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(specks.outputs["Distance"], 0.2, 0.15), sh.ramp(band, 0.1, 0.25)), bare), UNDER, 0.6)
    sh.tint(sh.math("MULTIPLY", sh.masks[1], rock), CRACK, 0.5)  # the thick rim's shadow on the rock, with an edge
    sh.region(0, MOSS, line_dark=0.0, width=0.3)
    tone = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")  # two greens with a painted edge between them
    tone.inputs["Detail"].default_value = 1.5
    sh.link(sh.scaled_pos(1 / 0.24), tone.inputs["Vector"])
    sh.tint(sh.math("MULTIPLY", sh.ramp(tone.outputs["Fac"], 0.5, 0.507), moss), MOSS_DARK, 0.4)
    spots = sh.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="F1")  # clean round light spots, as on the card
    spots.inputs["Randomness"].default_value = 1.0
    sh.link(sh.scaled_pos(1 / 0.13), spots.inputs["Vector"])
    sh.tint(sh.math("MULTIPLY", sh.ramp(spots.outputs["Distance"], 0.25, 0.2), moss), MOSS_LIGHT, 0.55)
    sh.noise(moss, size=0.1, amount=0.07)
    sh.tint(sh.math("MULTIPLY", sh.masks[1], moss), MOSS_DARK, 0.42)  # it hangs in its own shade
    sh.noise(moss, size=0.009, amount=0.3, depth=0.0008)  # its fine fuzz
    sh.tint(sh.math("MULTIPLY", sh.groove(-0.3, -0.85), rock), CRACK, 0.5)
    sh.rough(1.0, 0.88)
    sh.rough(sh.edge(2, 0.2), 0.47)  # the pebbles are smooth: a soft sheen, the bare stone has none
    sh.fuzz(moss)


# ---- 3. the face -----------------------------------------------------------------------------
def build_face(bvh: BVHTree, mats: dict) -> list:
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, shape.HEAD, shape.eye_out(s), mats, s, size=shape.EYE_SIZE, white=EYE_WHITE, bulge=shape.EYE_BULGE,
                               iris_share=(0.79, 0.84), look=(-0.17, -0.03), lid_width=0.0068, blink=False)  # it blinks with its lids (BLINKS), never by the game's clock
    smile, radii = [], []
    for i in range(17):
        t = i / 8.0 - 1.0
        smile.append(Vector((0.15 * t, -1.0, -0.245 + 0.075 * t * t)))
        radii.append(0.0052 * (0.55 + 0.45 * math.cos(t * 1.4)))
    MOUTHS["smile"] = k.surface(bvh, shape.HEAD, Vector((0.0, -1.0, -0.245)))
    parts.append(k.part("Smile", k.tube(k.curve_on(bvh, shape.HEAD, smile, lift=0.0), radii, 8), mats["M_Dark"], smooth=True, label="Mouth"))
    parts += [round_mouth(bvh, mats), grin(bvh, mats)]
    return parts


# ---- 4. skeleton and weights -------------------------------------------------------------------
def on_stone(name: str, bone: str) -> str:
    """The bone of the pair `name` that hangs from the boulder's bone `bone`."""
    return f"{name}.{bone.split('.')[1]}"


MOUTH_IN = {"smile": 0.03, "oh": 0.044, "grin": 0.03}  # how deep a mouth waits in the rock while another one shows (no two in one place)


def outward(ob: bpy.types.Object) -> bpy.types.Object:
    """`ob`, a closed piece, with its faces outward (k.part guesses, and is wrong for a thin bent one): what it encloses is above 0."""
    room = sum(ob.data.vertices[a].co.dot(ob.data.vertices[b].co.cross(ob.data.vertices[c].co))
               for p in ob.data.polygons for a, b, c in ((p.vertices[0], p.vertices[i], p.vertices[i + 1]) for i in range(1, len(p.vertices) - 1)))
    if room < 0.0:
        ob.data.flip_normals()
    return ob


def round_mouth(bvh: BVHTree, mats: dict) -> bpy.types.Object:
    """The small round "oh!" of the hit. It waits inside the rock (on() brings it out as the smile goes in)."""
    at, nrm = k.surface(bvh, shape.HEAD, Vector((0.0, -1.0, -0.215)))
    frame = np.array(k.frame_to(nrm, Vector((0, 0, 0))).to_3x3())
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        v.co = at - nrm * MOUTH_IN["oh"] + Vector(frame @ (np.array(v.co) * (0.022, 0.026, 0.009)))
    MOUTHS["oh"] = (at, nrm)
    return outward(k.part("Oh", bm, mats["M_Dark"], smooth=True, label="Mouth"))


def grin(bvh: BVHTree, mats: dict) -> bpy.types.Object:
    """The wide open grin of the smash: a half moon, waiting in the rock like the round mouth."""
    at, nrm = k.surface(bvh, shape.HEAD, Vector((0.0, -1.0, -0.225)))
    bm = bmesh.new()

    def spot(x: float, z: float, lift: float) -> bmesh.types.BMVert:
        hit = k.surface(bvh, (x, at.y + 0.2, at.z + z), Vector((0.0, -1.0, 0.0)))[0]
        return bm.verts.new(hit + nrm * (lift - MOUTH_IN["grin"]))
    outline = []  # the upper lip from corner to corner, then the round lower one back
    for i in range(24):
        t = -math.cos(math.pi * i / 12)
        drop = 0.0 if i <= 12 else 0.048 * math.sqrt(1.0 - t * t)
        outline.append((0.056 * t, 0.016 * t * t + 0.004 - drop))
    mid = -0.017
    middle, behind = spot(0.0, mid, 0.006), spot(0.0, mid, -0.006)
    rings = [[spot(x * share, mid + (z - mid) * share, lift) for x, z in outline] for share, lift in ((0.4, 0.006), (0.75, 0.0055), (1.0, 0.0045), (1.0, -0.006))]
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((middle, rings[0][i], rings[0][j]))
        for r0, r1 in zip(rings, rings[1:]):
            bm.faces.new((r0[i], r1[i], r1[j], r0[j]))
    for i in range(len(outline)):
        bm.faces.new((behind, rings[-1][(i + 1) % len(outline)], rings[-1][i]))
    MOUTHS["grin"] = (at, nrm)
    return outward(k.part("Grin", bm, mats["M_Dark"], smooth=True, label="Mouth"))


def skeleton(lids: dict, root: Vector) -> tuple:
    """The four-legged bones, the boulder's own two (STONE_RIDE), and for the lids, the mouths, the sprout and the moss's hanging
    rim a pair each, one on each of those, moved alike: sharing the boulder's weights they stay on it exactly."""
    up = Vector((0, 0, 0.1))
    extra = [(bone, tuple(up), tuple(2 * up), bone.split(".")[1]) for bone in STONE_RIDE]
    for name, at, way in [("moss", Vector(MOSS_ROOT), up)] + [(f"lid.{side}", lid.root, lid.nrm * 0.1) for side, lid in lids.items()] + [("sprout", root, Vector((0, 0, 0.08)))] \
            + [(name, at, nrm * 0.05) for name, (at, nrm) in MOUTHS.items()]:
        for bone in STONE_RIDE:
            extra.append((on_stone(name, bone), tuple(at), tuple(at + way), bone))
    return k.quadruped_bones(SPINE, FRONT, HIND, extra=extra)


def weigh(rig: bpy.types.Object, body: bpy.types.Object, face: list, pieces: list, names: dict) -> None:
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    co = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", co)
    far = shape.body_moss(co.reshape(-1, 3))[0]
    loose = 0.9 * rk.ease(0.0, 0.016, far) * rk.ease(0.16, 0.05, far)  # only the moss's hanging rim is loose
    for bone, share in STONE_RIDE.items():
        still, free = body.vertex_groups.new(name=bone), body.vertex_groups.new(name=on_stone("moss", bone))
        for i, part in enumerate(loose):
            still.add([i], share * (1.0 - part), "REPLACE")
            if part > 0.02:
                free.add([i], share * part, "REPLACE")
    for ob in face:
        own = {"Smile": "smile", "Oh": "oh", "Grin": "grin"}.get(ob.name)
        k.ride(ob, {on_stone(own, bone) if own else bone: share for bone, share in STONE_RIDE.items()})
    for ob, kind in pieces:
        if isinstance(kind, tuple):
            k.ride(ob, {f"{kind[0]}.{'L' if kind[1] > 0 else 'R'}": 1.0})
        elif kind == "sprout" or isinstance(kind, shape.Lid):
            name = names[ob.name]
            k.ride(ob, {on_stone(name, bone): share for bone, share in STONE_RIDE.items()})
        else:
            k.ride(ob, STONE_RIDE)


# ---- 5. clips --------------------------------------------------------------------------------
FPS = 30
LIDS: dict = {}
MOUTHS: dict = {}  # name: (where it lies, the way out of the rock)


def on(rot: dict, loc: dict, left: float, right: float, sway: tuple = (0.0, 0.0), mouths: dict | None = None, happy: tuple = (0.0, 0.0)) -> tuple:
    """The pose with each lid `left` and `right` screwed shut (0 to 1), or in the happy arc of its wink and blinks (`happy`: left, right), the sprout leaning `sway` (degrees about x and y) and its mouth: mouths = {name: how far out (0 to 1)}, the smile when none is."""
    for side, shut in (("L", left), ("R", right), ("HL", happy[0]), ("HR", happy[1])):
        for bone in STONE_RIDE:
            loc[on_stone(f"lid.{side}", bone)] = LIDS[side].out(shut)
    for bone in STONE_RIDE:
        rot[on_stone("sprout", bone)] = (sway[0], sway[1], 0.0)
        for name, (_, nrm) in MOUTHS.items():
            out = (mouths or {}).get(name, 0.0) if name != "smile" else -max((mouths or {"": 0.0}).values())
            loc[on_stone(name, bone)] = tuple(nrm * MOUTH_IN[name] * out)
    return rot, loc, {}


def track(keys: list, at: float) -> float:
    """A number through [(time, value), ...], soft at every key."""
    if at <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if at <= t1:
            return v0 + (v1 - v0) * k.smoothstep(t0, t1, at)
    return keys[-1][1]


IDLE_FRAMES = 9 * FPS
DOWN = 0.071  # how far it sinks onto its belly
SINK = [(3.9, 0.0), (4.15, 0.35), (4.27, 0.33), (4.55, 1.0), (5.15, 1.0), (5.2, 1.06), (5.38, -0.2), (5.62, 0.07), (5.85, 0.0)]
WINK = [(4.6, 0.0), (4.67, 1.0), (5.09, 1.0), (5.16, 0.0)]  # one eye only: with both shut it would look asleep in a fight
BLINKS = (2.15, 6.35, 8.35)  # (s) short and few, well away from the wink
LOOK = [(0.5, 0.0), (0.95, 1.0), (1.9, 1.0), (2.45, -1.0), (3.4, -1.0), (3.9, 0.0)]
TILT = [(6.4, 0.0), (6.7, 1.0), (7.6, 1.0), (7.95, 0.0)]


def awake(at: float) -> float:
    """1 while it stands and looks round, 0 while it squats."""
    return 1.0 - track([(3.9, 0.0), (4.4, 1.0), (5.2, 1.0), (5.85, 0.0)], at)


def idle_pose(t: float) -> tuple:
    at = t * IDLE_FRAMES / FPS
    breath = math.sin(2 * math.pi * t * 3) * awake(at)
    look, tilt = track(LOOK, at), track(TILT, at)  # tilt: it wonders what comes next
    behind = track(LOOK, at - 0.13) - look, track(TILT, at - 0.13) - tilt  # the sprout comes after
    wiggle = track([(3.9, 0.0), (4.05, 1.0), (4.22, -1.0), (4.4, 0.7), (4.58, 0.0)], at)
    wink = track([(4.55, 0.0), (4.7, 1.0), (5.05, 1.0), (5.2, 0.0)], at)
    blink = max(track([(b - 0.05, 0.0), (b, 1.0), (b + 0.07, 1.0), (b + 0.12, 0.0)], at) for b in BLINKS)
    shake = track([(5.2, 0.0), (5.32, 1.0), (5.5, -0.8), (5.68, 0.5), (5.86, -0.3), (6.05, 0.0)], at)
    rot = {"hips": (1.4 * breath + 1.2 * track(SINK, at), 3.2 * wiggle + 2.6 * look + 1.2 * shake + 1.2 * wink - 7.0 * tilt, 10.5 * look - 4.0 * tilt)}
    loc = {"hips": (0.012 * look, 0.0, 0.003 * breath - 0.01 * abs(look) - DOWN * track(SINK, at))}
    return on(rot, loc, 0.0, 0.0, (4 * breath + 14 * shake, 24 * behind[0] - 26 * behind[1] - 8 * wiggle + 6 * shake - 6 * wink),
              {"grin": track([(4.6, 0.0), (4.634, 1.0), (5.3, 1.0), (5.334, 0.0)], at)}, happy=(blink, max(blink, track(WINK, at))))


ATTACK_FRAMES = 38
ATTACK_KEYS = [  # crouches back, leaps nose first, thumps down as the fight's strike lands (0.3 s), sinks into it, hops home while the
    # fight takes it back there (0.37 to 0.73 s), a proud wiggle
    (0, {}, {}),
    (2, {"hips": (-9, 0, 0)}, {"hips": (0, 0.07, -0.058)}),
    (3.5, {"hips": (-11, 0, 0)}, {"hips": (0, 0.075, -0.062)}),
    (5.2, {"hips": (-20, 0, 0)}, {"hips": (0, 0.02, 0.09)}),
    (6.8, {"hips": (-8, 0, 0)}, {"hips": (0, -0.06, 0.15)}),
    (8, {"hips": (5, 0, 0)}, {"hips": (0, -0.1, 0.075)}),
    (8.8, {"hips": (0, 0, 0)}, {"hips": (0, -0.108, 0.01)}),  # level as its feet touch down: they stay as they land
    (9.8, {"hips": (1.5, 0, 0)}, {"hips": (0, -0.11, -0.05)}),
    (11.3, {"hips": (1.5, 0, 0)}, {"hips": (0, -0.112, -0.05)}),
    (13, {"hips": (-3, 0, 0)}, {"hips": (0, -0.095, 0.01)}),
    (16, {"hips": (-5, 0, 0)}, {"hips": (0, -0.05, 0.085)}),
    (19.5, {"hips": (1, 0, 0)}, {"hips": (0, -0.005, 0.045)}),
    (21.3, {"hips": (0, 0, 0)}, {"hips": (0, 0.0, 0.0)}),
    (23, {"hips": (1, 0, 0)}, {"hips": (0, 0.0, -0.03)}),
    (26, {"hips": (1, -10, -7)}, {"hips": (0, 0.0, -0.022)}),
    (29.5, {"hips": (-2, 9, 8)}, {"hips": (0, 0, 0.014)}),
    (32.8, {"hips": (0, -7, -5)}, {"hips": (0, 0, -0.012)}),
    (35.5, {"hips": (0, 2, 1.5)}, {"hips": (0, 0, 0.0)}),
    (38, {}, {}),
]


def attack_pose(t: float) -> tuple:
    f = t * ATTACK_FRAMES
    rot, loc, _ = k.keyed(ATTACK_KEYS, f)
    proud = track([(8.4, 0.0), (9.4, 1.0), (12.5, 1.0), (13.5, 0.0)], f)  # shut in a happy arc for the thump: "> <" is for being hit
    wide = track([(1, 0.0), (2, 1.0), (31, 1.0), (32, 0.0)], f)
    return on(rot, loc, 0.0, 0.0, (track([(0, 0), (3.5, 24), (6.8, 27), (10.3, -38), (15.5, 27), (22.5, -25), (28, 14), (34, -5), (38, 0)], f),
                                   track([(0, 0), (22, 0), (26, 16), (30, -16), (35, 0)], f)), {"grin": wide}, happy=(proud, proud))


HIT_FRAMES = 27
HIT_KEYS = [  # knocked back off its feet, rocks on them like a stone on a table, hops home, shakes it off
    (0, {}, {}),
    (2, {"hips": (-13, 9, 7)}, {"hips": (0, 0.1, 0.1)}),
    (6, {"hips": (-10, 11, 7)}, {"hips": (0, 0.11, 0.06)}),
    (9, {"hips": (5, 2, 0)}, {"hips": (0, 0.09, -0.004)}),
    (12, {"hips": (2, -9, -3)}, {"hips": (0, 0.07, 0.02)}),
    (16, {"hips": (-3, 6, 2)}, {"hips": (0, 0.045, 0.002)}),
    (19, {"hips": (-2, -2, 0)}, {"hips": (0, 0.02, 0.04)}),
    (22, {"hips": (1.5, -2, 6)}, {"hips": (0, 0, -0.014)}),
    (24.5, {"hips": (0, 2, -6)}, {"hips": (0, 0, 0.0)}),
    (27, {}, {}),
]


def hit_pose(t: float) -> tuple:
    f = t * HIT_FRAMES
    rot, loc, _ = k.keyed(HIT_KEYS, f)
    shut = track([(0, 0.0), (1, 1.0), (13, 1.0), (14, 0.0)], f)
    oh = track([(0, 0.0), (1, 1.0), (20, 1.0), (21, 0.0)], f)
    return on(rot, loc, shut, shut, (track([(0, 0), (4, -20), (11, 34), (17, -22), (22, 12), (26, 0)], f),
                                     track([(0, 0), (5, 14), (12, -14), (18, 6), (23, 12), (25, -8), (27, 0)], f)), {"oh": oh})


WALK_FRAMES = 27
STEP = 0.1  # how high a foot comes, over a third of its height (m)
STRIDE = 0.055  # how far before and behind its place at rest it steps (m)


def walk_pose(t: float) -> tuple:
    """A waddle: both feet of one side step while the boulder leans over the other two (step() moves the feet)."""
    w = 2 * math.pi * t
    rot, loc, _ = k.quad_walk(t, swing=0, fold=0, bob=0.02, sink=-0.012)
    for bone in ("chest", "neck", "head"):  # one stone: it only rolls and tips as a whole
        rot.pop(bone)
    loc["hips"] = (-0.03 * math.cos(w), 0.0, loc["hips"][2])
    rot["hips"] = (2.5 + 2.0 * math.cos(2 * w - 0.5), -10.0 * math.cos(w - 0.15), 6.0 * math.sin(w))
    return on(rot, loc, 0.0, 0.0, (12 * math.cos(2 * w - 1.3), 23 * math.cos(w - 1.2)))


def curve(keys: list, at: float) -> float:
    """A number on one smooth line through [(frame, value), ...]."""
    return k.spline([(f, {"it": (value, 0.0, 0.0)}) for f, value in keys], at, "it")


SQUASH = {  # how much flatter the boulder is (it grows wider, its volume kept), by the frame
    "attack": lambda f: curve([(0, 0.0), (2, 0.2), (3.5, 0.2), (5.2, -0.14), (7.2, -0.12), (8.5, -0.05), (9.3, 0.12), (10.5, 0.19), (12, 0.13),
                               (15.5, -0.07), (19.5, -0.05), (22.7, 0.09), (26, -0.03), (31, 0.02), (38, 0.0)], f),
    "hit": lambda f: curve([(0, 0.0), (2, 0.1), (5, 0.07), (8, -0.03), (10, 0.07), (13, -0.02), (18, -0.07), (22, 0.09), (25, -0.02), (27, 0.0)], f),
    "walk": lambda f: -0.085 * math.cos(4 * math.pi * f / WALK_FRAMES - 0.4),
    "idle": lambda f: track([(4.2, 0.0), (4.55, 0.09), (5.2, 0.09), (5.34, -0.1), (5.52, 0.05), (5.75, -0.02), (6.0, 0.0)], f / FPS)
    - 0.012 * math.sin(6 * math.pi * f / IDLE_FRAMES) * awake(f / FPS),
}
LATE = 3  # how many frames the moss's rim trails the boulder


def loosen(rig: bpy.types.Object) -> None:
    """The boulder squashes and stretches (SQUASH), its volume kept, and the moss's rim comes after it."""
    bones, scene, act = rig.pose.bones, bpy.context.scene, rig.animation_data.action
    for name, flat in SQUASH.items():
        rig.animation_data.action = bpy.data.actions[name]
        last = int(bpy.data.actions[name].frame_range[1])
        crown = []
        for f in range(last + 1):
            scene.frame_set(f)
            high = 1.0 - flat(f)
            for bone in STONE_RIDE:
                bones[bone].scale = (high ** -0.5, high, high ** -0.5)  # the bone stands upright: its own y is up
                bones[bone].keyframe_insert("scale", frame=f, group=bone)
            bpy.context.view_layer.update()
            crown.append(bones["stone.chest"].matrix @ Vector((0.0, 0.55, 0.0)))
        for f in range(last + 1):
            before = crown[(f - LATE) % last] if name in ("idle", "walk") else crown[max(0, f - LATE)]
            lag = before - crown[f % last if name in ("idle", "walk") else f]
            if name in ("attack", "hit"):
                lag *= min(1.0, (last - f) / 4)  # a move ends just where it starts
            drag = Vector([max(-most, min(most, lag[i] * share)) for i, (share, most) in enumerate(((0.2, 0.011), (0.2, 0.011), (0.5, 0.022)))])
            for bone in (on_stone("moss", stone) for stone in STONE_RIDE):
                bones[bone].location = bones[bone].bone.matrix_local.to_quaternion().inverted() @ drag
                bones[bone].keyframe_insert("location", frame=f, group=bone)
    rig.animation_data.action = act
    scene.frame_set(0)


def step(rig: bpy.types.Object, legs: list) -> float:
    """The walk's feet: each stands while the boulder passes over it and swings forward through the air (STEP, STRIDE), left feet
    then right. Returns how far one was out of reach (m)."""
    act, bones, missed = rig.animation_data.action, rig.pose.bones, 0.0
    rig.animation_data.action = bpy.data.actions["walk"]
    for f in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(f)
        for leg in legs:
            side = 1 if leg[2].endswith("L") else -1
            turn = (f / WALK_FRAMES + (0.25 if side > 0 else 0.75)) % 1.0  # 0 to 0.5 in the air, then on the ground
            up = math.sin(2 * math.pi * turn) if turn < 0.5 else 0.0
            ahead = -math.cos(2 * math.pi * turn) if turn < 0.5 else 1.0 - 4.0 * (turn - 0.5)
            spot = bones[leg[1]].bone.tail_local + Vector((0.012 * side * up, -STRIDE * ahead, STEP * up))
            tip = Quaternion((1.0, 0.0, 0.0), math.radians(-9.0 * up))  # its toe up a little
            missed = max(missed, k._reach(*(bones[b] for b in leg), spot, tip @ bones[leg[2]].bone.matrix_local.to_quaternion()))
            for b in leg:
                bones[b].keyframe_insert("rotation_quaternion", frame=f, group=b)
                bones[b].keyframe_insert("location", frame=f, group=b)
    rig.animation_data.action = act
    bpy.context.scene.frame_set(0)
    return missed


def in_reach(what: str, missed: float) -> None:
    """Stops the build when a foot could not reach its place: the leg would stretch and the foot slide."""
    print(f"{what}, out of reach (m): {missed:.4f}")
    if missed > k.REACH_TOLERANCE:
        raise RuntimeError(f"{what}: a foot is {missed:.3f} m out of reach")


def settle(rig: bpy.types.Object, legs: list) -> dict:
    """A foot that comes down in the smash or the hit stands flat on the ground: plant_feet() holds it a little above, where it came near.
    Returns how far each was out of reach (m), by clip, frame and leg."""
    act, bones, missed = rig.animation_data.action, rig.pose.bones, {}
    for name in ("attack", "hit"):
        rig.animation_data.action = bpy.data.actions[name]
        for f in range(int(bpy.data.actions[name].frame_range[1]) + 1):
            bpy.context.scene.frame_set(f)
            for leg in legs:
                spot, ground = bones[leg[1]].tail.copy(), bones[leg[1]].bone.tail_local.z
                up = spot.z - ground
                if up < 0.08:
                    share = k.smoothstep(0.024, 0.08, up)
                    spot.z = ground + up * share
                    turn = bones[leg[2]].bone.matrix_local.to_quaternion().slerp(bones[leg[2]].matrix.to_quaternion(), share)
                    missed[name, f, leg] = k._reach(*(bones[b] for b in leg), spot, turn)
                    for b in leg:
                        bones[b].keyframe_insert("rotation_quaternion", frame=f, group=b)
                        bones[b].keyframe_insert("location", frame=f, group=b)
    rig.animation_data.action = act
    bpy.context.scene.frame_set(0)
    return missed


def hold_on(rig: bpy.types.Object, legs: list) -> dict:
    """In the air a foot rides close under the belly, a little drawn in: no gap opens between them as it leaps or falls. (A little
    room stays, so standing feet stay down while the boulder bobs.) Returns how far each was out of reach (m), as settle() does."""
    act, bones, missed = rig.animation_data.action, rig.pose.bones, {}
    for name in ("attack", "hit"):
        rig.animation_data.action = bpy.data.actions[name]
        for f in range(int(bpy.data.actions[name].frame_range[1]) + 1):
            bpy.context.scene.frame_set(f)
            stone = bones["stone.chest"]
            ride = stone.matrix @ stone.bone.matrix_local.inverted()
            for leg in legs:
                spot, home = bones[leg[1]].tail.copy(), ride @ bones[leg[1]].bone.tail_local
                up = k.smoothstep(0.02, 0.07, home.z - bones[leg[1]].bone.tail_local.z)  # how far off the ground the stone is
                if up > 0.0 or home.z - 0.02 > spot.z:
                    spot.z = max(spot.z, home.z - 0.02 + 0.014 * up)
                    middle = ride @ Vector((0.0, 0.0, bones[leg[1]].bone.tail_local.z))
                    spot.x, spot.y = (a + (b + 0.16 * (c - b) - a) * up for a, b, c in zip(spot.xy, home.xy, middle.xy))  # drawn in under it
                    missed[name, f, leg] = k._reach(*(bones[b] for b in leg), spot, bones[leg[2]].matrix.to_quaternion())
                    for b in leg:
                        bones[b].keyframe_insert("rotation_quaternion", frame=f, group=b)
                        bones[b].keyframe_insert("location", frame=f, group=b)
    rig.animation_data.action = act
    bpy.context.scene.frame_set(0)
    return missed


HOP_HOME = (17, 21)  # the hit's last hop (frames)


def step_home(rig: bpy.types.Object, legs: list) -> dict:
    """The hit's last hop takes its feet home through the air: each comes down on its place at rest and stands there while the boulder
    settles on it. (plant_feet() holds them where the knock landed them, and they would slide home flat on the ground.) Returns how
    far each was out of reach (m), as settle() does."""
    act, bones, missed = rig.animation_data.action, rig.pose.bones, {}
    rig.animation_data.action = bpy.data.actions["hit"]
    start, down = HOP_HOME
    for f in range(start + 1, HIT_FRAMES + 1):
        bpy.context.scene.frame_set(f)
        for leg in legs:
            share = k.smoothstep(start, down, f)
            rest, flat = bones[leg[1]].bone.tail_local, bones[leg[2]].bone.matrix_local.to_quaternion()
            spot = bones[leg[1]].tail.lerp(rest, share)
            if f < down:
                spot.z = max(bones[leg[1]].tail.z, rest.z + 0.025 * math.sin(math.pi * (f - start) / (down - start)))
            missed["hit", f, leg] = k._reach(*(bones[b] for b in leg), spot, bones[leg[2]].matrix.to_quaternion().slerp(flat, share))
            for b in leg:
                bones[b].keyframe_insert("rotation_quaternion", frame=f, group=b)
                bones[b].keyframe_insert("location", frame=f, group=b)
    rig.animation_data.action = act
    bpy.context.scene.frame_set(0)
    return missed


SPLAY = [(8.8, 0.0), (9.8, 1.0), (11.5, 1.0), (13.5, 0.0)]  # the smash's frames in which its weight pushes its feet apart


def splay(rig: bpy.types.Object, legs: list) -> float:
    """While it squats, and as the smash sinks into the ground, its feet slide out from under its belly, so all four stay in sight.
    Returns how far one was out of reach (m)."""
    act, bones, missed = rig.animation_data.action, rig.pose.bones, 0.0
    for name, share_at in (("idle", lambda f: track(SINK, f / FPS)), ("attack", lambda f: track(SPLAY, f))):
        rig.animation_data.action = bpy.data.actions[name]
        for f in range(int(bpy.data.actions[name].frame_range[1]) + 1):
            share = max(0.0, min(1.0, share_at(f)))
            if share > 0.0:
                bpy.context.scene.frame_set(f)
                for leg in legs:
                    spot, rest = bones[leg[1]].tail.copy(), bones[leg[1]].bone.tail_local
                    out = Vector((0.25 * rest.x, 0.2 * rest.y, 0.0)) * share
                    missed = max(missed, k._reach(*(bones[b] for b in leg), spot + out, bones[leg[2]].matrix.to_quaternion()))
                    for b in leg:
                        bones[b].keyframe_insert("rotation_quaternion", frame=f, group=b)
                        bones[b].keyframe_insert("location", frame=f, group=b)
    rig.animation_data.action = act
    bpy.context.scene.frame_set(0)
    return missed


def with_feet(body: bpy.types.Object, feet: list) -> bpy.types.Object:
    """A copy of the skinned boulder and its feet as one object, for the kit's look at the soles."""
    copies = []
    for ob in [body, *feet]:
        copies.append(ob.copy())
        copies[-1].data = ob.data.copy()
        bpy.context.scene.collection.objects.link(copies[-1])
    k.join_all(copies[0], copies[1:])
    return copies[0]


def clips(rig: bpy.types.Object, body: bpy.types.Object, feet: list, legs: list) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    loosen(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=3))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["attack", "hit", "idle"], legs, FLOOR))
    missed = settle(rig, legs)
    missed.update(hold_on(rig, legs))  # it moves some of the same feet again: their last place counts
    missed.update(step_home(rig, legs))
    in_reach("feet settled, held close and stepped home", max(missed.values()))
    in_reach("steps", step(rig, legs))
    in_reach("splayed feet", splay(rig, legs))
    whole = with_feet(body, feet)
    # near: the feet only, the belly comes lower than the kit looks when it settles
    print("soles raised to the ground (m):", k.ground_soles(rig, whole, ["walk", "attack", "hit", "idle"], legs, near=0.06))
    bpy.data.objects.remove(whole)


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    egg = k.labelled("Body", [(tuple(shape.MIDDLE), tuple(shape.HALF * 1.15))])
    body = k.soft_body("Pebblump", egg, VOXEL, TRI_BUDGET_BODY, sole=False, shape=shape.boulder)
    print("folds ironed out:", k.iron_folds(body))
    cracks, seams = shape.crack_lines(k.body_bvh(body)), shape.seams(k.body_bvh(body))
    pieces, lids, root = make_pieces(body, mats)
    names = [ob.name for ob, _ in pieces]
    bones = {**{lid.ob.name: f"lid.{side}" for side, lid in lids.items()}, "Sprout": "sprout"}
    kinds = [kind for _, kind in pieces]
    print("triangles:", {ob.name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in [body] + [ob for ob, _ in pieces]})
    away = [foot_out(*kind) if isinstance(kind, tuple) else BAKE_OUT if isinstance(kind, shape.Lid) else Vector() for kind in kinds]
    for (ob, _), way in zip(pieces, away):
        ob.data.transform(Matrix.Translation(way))
    bpy.context.view_layer.update()
    for ob, kind in pieces:
        if isinstance(kind, tuple):
            cracks += shape.foot_crack(ob, *kind) if (kind[0] == "frontpaw") == (kind[1] > 0) else []  # two of the four
    join_pieces(body, [ob for ob, _ in pieces])
    paint(body, ["body", *kinds])
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.6, ao=0.6, top=0.1, relief=relief(body, cracks, seams))
    split = split_pieces(body, names)
    for ob, way in zip(split, away):
        ob.data.transform(Matrix.Translation(-way))
    lashes = []
    for lid, ob in zip(lids.values(), split[-2:]):
        lid.ob = ob
        lid.melt(body, bpy.data.images[f"{TITAN_ID}-colour"])
    lids.update({f"H{side}": lid.twin() for side, lid in list(lids.items())})
    LIDS.update(lids)
    for lid in lids.values():
        lashes.append((lid.lash(mats["M_Dark"]), lid))
        lid.open_up()
    face = build_face(k.body_bvh(body), mats)
    specs, legs = skeleton(lids, root)
    rig = k.build_rig("Pebblump", specs)
    riders = {ob.name: bones[n] for ob, n in zip(split, names) if n in bones}
    happy = [(lid.ob, lid) for key, lid in lids.items() if key.startswith("H")]
    riders.update({ob.name: f"lid.{lid.key}" for ob, lid in happy + lashes})
    weigh(rig, body, face, [*zip(split, kinds), *happy, *lashes], riders)
    for ob in [body, *split, *(ob for ob, _ in happy)]:
        ob.data.attributes.remove(ob.data.attributes[PIECE])
    clips(rig, body, [ob for ob, kind in zip(split, kinds) if isinstance(kind, tuple)], legs)
    k.finish(TITAN_ID, a, body, rig, face + split + [ob for ob, _ in happy + lashes])


main()
