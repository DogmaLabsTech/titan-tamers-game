"""Builds Vinelet (the little vine acrobat) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_vinelet.py -- \
      --out assets/titans/vinelet.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, its shape in vinelet_shape.py; the recipe is docs/titan-bar.md.

From the card (front and back): a bright green vine creature with a big rounded head, thick vines springing from
its hairline that roll back over the crown side by side and hang behind its left ear in a loop; big warm eyes
(cream whites, olive irises) and a small smile; a body that is itself a twist of vines, a brown wooden one among
them swelling down the belly into a big curl on its left hip; thin arms on brown wrists, each hand a bud of broad
veined leaves; short sturdy legs; a tail winding up into a big curl with a small one under it, little leaves on it.
About 0.8 m tall (it has no next stage); front faces -Y.

Everything but the eyes and the smile is baked into one picture: the vines' streaks, the wood's grain and the
leaves' veins are painted along each piece from its own coordinates (vinelet_shape.COORD, KIND).

Moves with weight, sampled on every frame, feet held where they stand: `idle`, `attack` (vine lash), `hit`, `walk`.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import vinelet_shape as shape  # noqa: E402

TITAN_ID = "vinelet"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.115, 0.15, 0.012), 0.3, 0.0, 0.0),  # warm olive
    "M_Pupil": ((0.008, 0.015, 0.004), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.95), 0.2, 0.0, 0.6),
    "M_Dark": ((0.012, 0.022, 0.006), 0.6, 0.0, 0.0),
    "M_Mouth": ((0.055, 0.012, 0.008), 0.6, 0.0, 0.0),
    "M_Tongue": ((0.5, 0.12, 0.09), 0.5, 0.0, 0.0),
    "M_Raw": ((0.1, 0.3, 0.02), 0.5, 0.0, 0.0),  # the pieces' until the bake gives them the body's picture
}
EYE_WHITE = (0.9, 0.86, 0.62)  # warm cream, as on the card
# Painted deeper than the card: the game's light lifts them (docs/titan-bar.md)
FACE = Vector((0.16, 0.385, 0.012))  # its face: the lightest thing on it
SKIN = Vector((0.08, 0.265, 0.006))  # the rest of its head and its limbs: spring green
SKIN_LOW = Vector((0.018, 0.115, 0.009))  # towards the feet and underneath
VINE = Vector((0.024, 0.142, 0.009))  # hair and body: deeper and cooler, so the face stands out
VINE_LIGHT = (0.16, 0.39, 0.02)
VINE_DARK = (0.004, 0.04, 0.008)
WOOD = Vector((0.082, 0.033, 0.012))
WOOD_LIGHT = (0.21, 0.1, 0.036)
WOOD_GLINT = (0.42, 0.24, 0.12)
WOOD_DARK = (0.017, 0.006, 0.003)
LEAF = Vector((0.03, 0.17, 0.008))
LEAF_LIGHT = (0.14, 0.38, 0.015)
LEAF_DARK = (0.007, 0.06, 0.009)
VEIN = (0.27, 0.5, 0.06)
SPECK = (0.016, 0.1, 0.008)
GLOSS = (0.52, 0.78, 0.15)
BLUSH = (0.4, 0.2, 0.02)
TWIST = 11.3  # radians per metre the lines painted on the body's core wind round it: about as its vines do (vinelet_shape.TWISTS)

TRI_BUDGET_BODY = 5100
VOXEL = 0.005
RELAX = 12
PIECE = "VinePiece"


# ---- 1. paint --------------------------------------------------------------------------------
FACE_WAY = Vector((0.0, -1.0, -0.12)).normalized()  # from the head's middle


def base_colour(co: Vector, n: Vector) -> tuple:
    c = SKIN_LOW.lerp(SKIN, k.smoothstep(0.02, 0.48, co.z))
    face = k.smoothstep(0.35, 0.95, (co - shape.HEAD).normalized().dot(FACE_WAY)) * k.smoothstep(0.45, 0.48, co.z)
    c = c.lerp(FACE, face)
    c = c.lerp(VINE, 0.6 * k.smoothstep(0.67, 0.71, co.z) * k.smoothstep(0.1, 0.0, co.y))  # the scalp between its hair
    return tuple(c.lerp(SKIN_LOW, 0.45 * k.smoothstep(-0.2, -0.9, n.z)))


def paint_by_kind(body, grown: dict) -> None:
    """The base colour of every point: the skin's by height, a piece's by what it is made of. `grown`: {point:
    share of its vine's length over which it comes out of the skin, at both ends for the body's twist}."""
    k.paint_fields(body, base_colour, lambda co, n: (0.0, 0.0, 0.0))
    colours = body.data.color_attributes[k.BODY_COLOURS].data
    kinds = body.data.color_attributes[shape.KIND].data
    coords = body.data.color_attributes[shape.COORD].data
    for i in range(len(body.data.vertices)):
        vine, wood, leaf, root = kinds[i].color
        along, _, _, seed = coords[i].color
        if vine > 0.5:
            c = VINE.lerp(SKIN, 0.45 * math.sin(math.pi * along)) * (0.88 + 0.24 * seed)
            if i in grown:  # the skin's own green where it grows out of it
                v = body.data.vertices[i]
                into, out = grown[i]
                c = Vector(base_colour(v.co, v.normal)).lerp(c, k.smoothstep(0.03, into, along) * k.smoothstep(1.0, 1.0 - out, along))
        elif wood > 0.5:
            c = VINE.lerp(WOOD, k.smoothstep(0.35 * root, root, along)) if root > 0.0 else WOOD
        elif leaf > 0.5:
            c = LEAF.lerp(Vector(LEAF_DARK), 0.5 * k.smoothstep(0.35, 0.0, along)) * (0.85 + 0.3 * seed)
        else:
            continue
        colours[i].color = (*c, 1.0)


class Fields:
    """The pieces' own coordinates and kinds as sockets of the bake shader."""

    def __init__(self, sh: k.Shader):
        def split(layer: str) -> tuple:
            attr = sh.node("ShaderNodeVertexColor", layer_name=layer)
            sep = sh.node("ShaderNodeSeparateColor")
            sh.link(attr.outputs["Color"], sep.inputs[0])
            return (*(sep.outputs[i] for i in range(3)), attr.outputs["Alpha"])
        self.along, self.u, self.v, self.seed = split(shape.COORD)
        vine, wood, leaf, self.root = split(shape.KIND)
        self.vine, self.wood, self.leaf = (sh.ramp(x, 0.45, 0.55) for x in (vine, wood, leaf))
        self.skin = sh.math("SUBTRACT", 1.0, sh.math("MINIMUM", 1.0, sh.math("ADD", sh.math("ADD", self.vine, self.wood), self.leaf)))


def vec(sh: k.Shader, x, y, z):
    n = sh.node("ShaderNodeCombineXYZ")
    for i, s in enumerate((x, y, z)):
        if isinstance(s, (int, float)):
            n.inputs[i].default_value = s
        else:
            sh.link(s, n.inputs[i])
    return n.outputs[0]


def noise_at(sh: k.Shader, at, detail: float = 2.0):
    n = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    n.inputs["Detail"].default_value = detail
    sh.link(at, n.inputs["Vector"])
    return n.outputs["Fac"]


def strands(sh: k.Shader, u, v, along, seed, weight, light: tuple, dark: tuple, lines: float, twist: float, contrast: float, depth: float) -> None:
    """Streaks running along a vine or a piece of wood, winding slowly round it: broad light ridges, thin
    dark grooves (`lines` of them), fine fibres between; painted and in the normal map."""
    cu, cv = sh.math("SUBTRACT", u, 0.5), sh.math("SUBTRACT", v, 0.5)
    far = sh.math("ADD", sh.math("MULTIPLY", along, 1.7), sh.math("MULTIPLY", seed, 23.0))
    slow = noise_at(sh, vec(sh, sh.math("MULTIPLY", cu, 2.2), sh.math("MULTIPLY", cv, 2.2), far))
    fine = noise_at(sh, vec(sh, sh.math("MULTIPLY", cu, 17.0), sh.math("MULTIPLY", cv, 17.0), sh.math("MULTIPLY", far, 1.3)), 3.0)
    angle = sh.math("ADD", sh.math("ARCTAN2", cv, cu), sh.math("MULTIPLY", along, twist))
    wave = sh.math("COSINE", sh.math("ADD", sh.math("MULTIPLY", angle, lines), sh.math("MULTIPLY", slow, 5.0)))
    ridge = sh.math("MULTIPLY", sh.ramp(wave, 0.1, 0.95), weight)
    groove = sh.math("MULTIPLY", sh.ramp(wave, -0.72, -0.97), weight)
    thread = sh.math("SUBTRACT", fine, 0.5)
    sh.colour = sh.mix(sh.colour, light, sh.math("MULTIPLY", ridge, 0.42 * contrast))
    sh.colour = sh.mix(sh.colour, dark, sh.math("MULTIPLY", sh.ramp(thread, -0.04, -0.2), sh.math("MULTIPLY", weight, 0.4 * contrast)))
    sh.colour = sh.mix(sh.colour, light, sh.math("MULTIPLY", sh.ramp(thread, 0.05, 0.2), sh.math("MULTIPLY", weight, 0.3 * contrast)))
    sh.colour = sh.mix(sh.colour, dark, sh.math("MULTIPLY", groove, 0.75 * contrast))
    h = sh.math("SUBTRACT", sh.math("ADD", sh.math("MULTIPLY", ridge, 0.4), sh.math("MULTIPLY", sh.math("MULTIPLY", thread, 1.1), weight)), groove)
    sh.add_height(h, depth)


def leaves(sh: k.Shader, f: Fields) -> None:
    """A leaf's paint: a pale mid-rib and side veins sweeping to the tip, the blade puffed and lighter between
    them, deep at the root, a light rim, the underside paler."""
    w = f.leaf
    side = sh.math("MULTIPLY", sh.math("SUBTRACT", f.u, 0.5), 2.0)
    a = sh.math("ABSOLUTE", side)
    under = sh.ramp(f.v, 0.55, 0.45)
    alternate = sh.math("MULTIPLY", sh.math("GREATER_THAN", side, 0.0), 0.5)
    phase = sh.math("ADD", sh.math("SUBTRACT", sh.math("MULTIPLY", f.along, 6.5), sh.math("MULTIPLY", sh.math("POWER", a, 0.8), 1.9)), alternate)
    gap = sh.math("PINGPONG", sh.math("ADD", phase, 20.0), 0.5)  # 0 on a side vein, 0.5 midway
    inside = sh.math("MULTIPLY", sh.ramp(a, 0.94, 0.7), sh.math("MULTIPLY", sh.ramp(f.along, 0.05, 0.16), sh.ramp(f.along, 0.97, 0.84)))
    veins = sh.math("MULTIPLY", sh.ramp(gap, 0.025, 0.085, 1.0, 0.0), inside)
    rib = sh.math("MULTIPLY", sh.ramp(sh.math("ADD", a, sh.math("MULTIPLY", f.along, 0.055)), 0.045, 0.1, 1.0, 0.0), sh.ramp(f.along, 1.0, 0.9))
    beside = sh.math("MULTIPLY", sh.math("MAXIMUM", sh.ramp(gap, 0.2, 0.07), sh.ramp(a, 0.24, 0.09)), inside)
    puff = sh.math("MULTIPLY", sh.ramp(gap, 0.12, 0.46), inside)
    fleck = noise_at(sh, sh.scaled_pos(1 / 0.012), 3.0)
    sh.colour = sh.mix(sh.colour, LEAF_LIGHT, sh.math("MULTIPLY", w, sh.ramp(f.along, 0.3, 1.0, 0.0, 0.5)))
    sh.colour = sh.mix(sh.colour, LEAF_LIGHT, sh.math("MULTIPLY", sh.math("MULTIPLY", puff, w), 0.34))
    sh.colour = sh.mix(sh.colour, LEAF_DARK, sh.math("MULTIPLY", sh.math("MULTIPLY", beside, w), 0.5))
    sh.colour = sh.mix(sh.colour, LEAF_DARK, sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(fleck, 0.5, 0.3), w), 0.22))
    sh.colour = sh.mix(sh.colour, LEAF_LIGHT, sh.math("MULTIPLY", sh.math("MULTIPLY", under, w), 0.3))
    sh.colour = sh.mix(sh.colour, VEIN, sh.math("MULTIPLY", sh.math("MULTIPLY", sh.math("MAXIMUM", sh.math("MULTIPLY", veins, 0.6), sh.math("MULTIPLY", rib, 0.9)), w), 1.0))
    sh.colour = sh.mix(sh.colour, VEIN, sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(a, 0.86, 0.98), w), 0.45))
    raised = sh.math("ADD", sh.math("MULTIPLY", puff, 0.8), sh.math("MULTIPLY", rib, 0.7))
    sh.add_height(sh.math("MULTIPLY", sh.math("SUBTRACT", raised, sh.math("MULTIPLY", beside, 0.5)), w), 0.0016)


def shade(sh: k.Shader) -> None:
    f = Fields(sh)
    # the skin: the body's vines winding on round it, soft fibres down the limbs (never over the face), freckles, gloss marks
    x, z = sh.comp(0), sh.comp(2)
    head = sh.ramp(z, 0.44, 0.47)
    arm = sh.math("MULTIPLY", sh.ramp(sh.math("ABSOLUTE", x), 0.055, 0.085), sh.ramp(z, 0.29, 0.325))
    body = sh.math("MULTIPLY", f.skin, sh.math("MULTIPLY", sh.math("SUBTRACT", 1.0, head), sh.math("SUBTRACT", 1.0, arm)))
    leg = sh.ramp(z, 0.2, 0.15)
    strands(sh, *wound(sh, x, z, TWIST), sh.math("MULTIPLY", z, 1.6), sh.value(0.37), sh.math("MULTIPLY", body, sh.math("SUBTRACT", 1.0, leg)), VINE_LIGHT, VINE_DARK,
            lines=3.0, twist=0.0, contrast=0.75, depth=0.0018)
    across = sh.math("SUBTRACT", sh.math("ABSOLUTE", x), shape.LEG[1][0])  # each leg's own strands, round its own middle
    strands(sh, *wound(sh, across, z, 5.0), sh.math("MULTIPLY", z, 1.2), sh.value(0.61), sh.math("MULTIPLY", body, sh.math("MULTIPLY", leg, sh.ramp(z, 0.03, 0.08))),
            VINE_LIGHT, VINE_DARK, lines=4.0, twist=0.0, contrast=0.6, depth=0.0016)
    sh.noise(sh.math("MULTIPLY", f.skin, arm), size=0.014, amount=0.4, stretch=(0.16, 1.0, 1.0), depth=0.0012)
    foot = sh.math("MULTIPLY", f.skin, sh.ramp(z, 0.12, 0.05))
    sh.noise(foot, size=0.013, amount=0.16, stretch=(1.0, 0.2, 0.7), depth=0.001)
    sh.noise(f.skin, size=0.055, amount=0.07)
    sh.noise(f.skin, size=0.012, amount=0.06)
    h = shape.HEAD
    for s in (1, -1):
        sh.tint(sh.math("MULTIPLY", f.skin, sh.oval(h + Vector((0.103 * s, -0.125, -0.062)), (0.62 * s, -1.0, -0.1), (0.034, 0.022), soft=1.0)), BLUSH, 0.5)
    for right, up, r in ((0.118, -0.058, 0.0085), (0.134, -0.044, 0.0065), (0.129, -0.074, 0.006), (-0.122, -0.056, 0.008), (-0.136, -0.068, 0.006),
                    (0.112, 0.094, 0.007), (0.127, 0.078, 0.0055)):  # freckles on its cheeks, two on its brow
        sh.tint(sh.math("MULTIPLY", f.skin, sh.oval(h + Vector((right, -0.08, up)), (math.copysign(1.0, right), -0.8, 0.1), (r, r * 1.15), soft=0.35)), SPECK, 0.8)
    sh.tint(sh.math("MULTIPLY", f.skin, sh.oval(h + Vector((-0.095, -0.1, 0.085)), (-0.6, -1.0, 0.55), (0.0115, 0.027), turn=-38, soft=0.3, bend=0.3)), GLOSS, 0.5)
    sh.tint(sh.math("MULTIPLY", f.skin, sh.oval(h + Vector((-0.125, -0.09, 0.05)), (-0.8, -1.0, 0.35), (0.007, 0.0085), soft=0.3)), GLOSS, 0.5)
    grown = sh.math("MULTIPLY", f.vine, sh.math("MULTIPLY", sh.ramp(f.along, 0.02, 0.2, 0.2, 1.0), sh.ramp(f.along, 0.98, 0.76, 0.3, 1.0)))  # quiet at its ends
    strands(sh, f.u, f.v, f.along, f.seed, grown, VINE_LIGHT, VINE_DARK, lines=2.0, twist=2.4, contrast=0.95, depth=0.0018)
    old = sh.math("MULTIPLY", f.wood, sh.math("SUBTRACT", sh.math("DIVIDE", f.along, sh.math("MAXIMUM", f.root, 0.02)), 0.35))  # wood past its green root
    old = sh.math("MULTIPLY", f.wood, sh.ramp(old, 0.0, 0.65))
    strands(sh, f.u, f.v, f.along, f.seed, sh.math("SUBTRACT", f.wood, old), VINE_LIGHT, VINE_DARK, lines=2.0, twist=2.4, contrast=0.8, depth=0.0018)
    strands(sh, f.u, f.v, f.along, f.seed, old, WOOD_LIGHT, WOOD_DARK, lines=4.0, twist=1.5, contrast=1.0, depth=0.0022)
    leaves(sh, f)
    # wet glints, as on the card: on the crowns of its hair rolls and on the wooden curl, where they turn to the light
    lit = facing(sh, Vector((-0.42, -0.6, 0.68)))
    sh.tint(sh.math("MULTIPLY", sh.math("MULTIPLY", f.vine, sh.ramp(z, 0.67, 0.7)), sh.ramp(lit, 0.965, 0.98)), GLOSS, 0.55)
    sh.tint(sh.math("MULTIPLY", old, sh.ramp(lit, 0.95, 0.975)), WOOD_GLINT, 0.5)


def facing(sh: k.Shader, way: Vector):
    """How much the surface turns to `way` (the cosine), as a socket."""
    n = sh.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    sh.link(sh.node("ShaderNodeNewGeometry").outputs["Normal"], n.inputs[0])
    n.inputs[1].default_value = tuple(way.normalized())
    return n.outputs["Value"]


def wound(sh: k.Shader, x, z, twist: float) -> tuple:
    """Where a point lies round an upright middle (across it: `x`), as the (u, v) of strands(), the lines winding `twist` radians a metre."""
    turn = sh.math("SUBTRACT", sh.math("ARCTAN2", x, sh.math("MULTIPLY", sh.comp(1), -1.0)), sh.math("MULTIPLY", z, twist))
    return tuple(sh.math("ADD", sh.math("MULTIPLY", sh.math(wave, turn), 0.5), 0.5) for wave in ("COSINE", "SINE"))


# ---- 2. the pieces: one picture with the body, then their own objects again, so each can be weighted ------------
def join_pieces(body, pieces: list) -> None:
    for i, ob in enumerate([body] + pieces):
        ob.data.attributes.new(PIECE, "INT", "POINT").data.foreach_set("value", [i] * len(ob.data.vertices))
    for name in (shape.COORD, shape.KIND):
        body.data.color_attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", [0.0] * (4 * len(body.data.vertices)))
    k.join_all(body, pieces)


def split_pieces(body, names: list) -> list:
    out = []
    whole = body.data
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
            out.append(ob)
    return out


# ---- 3. the face -----------------------------------------------------------------------------
MOUTH_OUT = Vector((0.02, -1.0, -0.5)).normalized()  # from the head's middle towards its mouth
# Metres a face part not in use waits behind the skin. The game blends from move to move: the big eyes go far in, so they are gone early in
# a blend; all the others wait just under the skin (waits_inside() checks it), so one is out before the other has gone and the face is never bare.
HIDDEN = {"eye": 0.07, "shut": 0.0098, "smile": 0.009, "oh": 0.0105, "laugh": 0.0125}


def build_face(body, mats: dict) -> dict:
    """Its face, {bone: parts}. The eyes and the smile, and three more that wait behind the skin until a move
    brings them out (face()): eyes squeezed shut, a small round "oh" and a wide open laugh."""
    bvh = k.body_bvh(body)
    parts: dict = {}
    for s, side in ((1, "L"), (-1, "R")):
        out = shape.sx(shape.EYE_OUT, s)
        parts[f"eye.{side}"] = k.cartoon_eye(bvh, shape.HEAD, out, mats, s, size=shape.EYE_SIZE, lid_width=0.005, white=EYE_WHITE,
                                             iris_share=(0.82, 0.89), look=(-0.08, 0.0))
        shut = []  # ">" and "<", the point towards the nose
        for i in range(17):
            t = i / 8.0 - 1.0
            shut.append(Vector(out) + Vector((s * (0.27 * math.sqrt(t * t + 0.012) - 0.17), 0.0, 0.2 * t - 0.02)))
        line = k.tube(k.curve_on(bvh, shape.HEAD, shut, lift=0.0015), [0.0066 * (0.45 + 0.55 * math.sin(math.pi * (i + 1) / 18)) for i in range(17)], 8)
        parts[f"shut.{side}"] = [k.part(f"Shut{side}", line, mats["M_Dark"], smooth=True, label=f"{k.side(s)} eye", group="Eyes")]
    smile, radii = [], []
    for i in range(25):
        a = math.radians(-66 + i * 132 / 24)
        smile.append(Vector((0.3 * math.sin(a) + 0.02, -1.0, -0.33 - 0.17 * math.cos(a) + 0.03 * math.sin(a))))  # a little higher on its left
        radii.append(0.0052 * max(0.02, math.sin(math.pi * i / 24)) ** 0.55)
    parts["smile"] = [k.part("Smile", k.tube(k.curve_on(bvh, shape.HEAD, smile, lift=0.0002), radii, 8), mats["M_Dark"], smooth=True, label="Mouth")]
    hit, n = k.surface(bvh, shape.HEAD, MOUTH_OUT)
    turn = k.frame_to(n, Vector((0, 0, 0))).to_3x3()
    parts["oh"] = [k.part("Oh", k.ellipsoid(hit - n * 0.004, Vector((0.02, 0.024, 0.0095)), (16, 8), turn), mats["M_Mouth"], smooth=True, label="Mouth")]
    parts["laugh"] = k.open_smile(bvh, shape.HEAD, MOUTH_OUT, mats, 0.038, 0.029, lip_width=0.0034)
    for bone, way in HIDE.items():
        if not bone.startswith(("eye", "smile")):
            for ob in parts[bone]:
                ob.data.transform(Matrix.Translation(way))
                ob.data.color_attributes.new(k.PART_PAINT, "FLOAT_COLOR", "POINT").data.foreach_set("color", [1.0] * (4 * len(ob.data.vertices)))
    waits_inside(bvh, parts)
    return parts


def waits_inside(bvh, parts: dict) -> None:
    """Fails the build when a face part not in use would show through the skin (a HIDDEN too small for it)."""
    for bone, obs in parts.items():
        out = HIDE[bone] if bone.startswith(("eye", "smile")) else Vector()  # the others are already moved in
        for ob in obs:
            for v in ob.data.vertices:
                at, n, _, _ = bvh.find_nearest(v.co + out)
                if (v.co + out - at).dot(n) > -0.001:
                    raise ValueError(f"{ob.name}: shows through the skin while it waits (HIDDEN of '{bone}' is too small)")


HIDE = {**{f"{part}.{side}": -shape.sx(shape.EYE_OUT, s).normalized() * HIDDEN[part] for part in ("eye", "shut") for s, side in ((1, "L"), (-1, "R"))},
        **{part: -MOUTH_OUT * HIDDEN[part] for part in ("smile", "oh", "laugh")}}  # {bone: the way in, behind the skin}


def face(shut: bool = False, mouth: str = "smile", share: float = 1.0) -> dict:
    """Bone moves for a face: eyes open or squeezed `shut`, and one of the mouths "smile", "oh", "laugh" (`share` of
    the way out: to bring it out over a few frames)."""
    loc = {}
    if shut:
        for side in "LR":
            loc[f"eye.{side}"], loc[f"shut.{side}"] = HIDE[f"eye.{side}"], -HIDE[f"shut.{side}"]
    if mouth != "smile":
        loc["smile"], loc[mouth] = HIDE["smile"] * share, -HIDE[mouth] * share
    return {bone: tuple(way) for bone, way in loc.items()}


# ---- 4. skeleton and weights -----------------------------------------------------------------
TAIL_STOPS = [0.0, 0.16, 0.34, 0.5, 0.68, 1.0]  # where along the tail each bone starts
TAILS = [f"tail.{i}" for i in range(1, 6)]


def skeleton() -> tuple:
    path = shape.tail_path()
    joints = [tuple(path[round(t * (len(path) - 1))]) for t in TAIL_STOPS]
    h, r = shape.HEAD, shape.TAIL_ROOT
    extra = [("lock.1", tuple(h + Vector((0.08, 0.11, 0.1))), tuple(h + Vector((0.17, 0.15, 0.03))), "head"),
             ("lock.2", tuple(h + Vector((0.17, 0.15, 0.03))), tuple(h + Vector((0.12, 0.13, -0.09))), "lock.1"),
             ("sprout", tuple(r + Vector((0.1, 0.045, -0.04))), tuple(r + Vector((0.17, 0.0, 0.0))), "tail.1")]
    for s, side in ((1, "L"), (-1, "R")):
        wrist, tip = shape.sx(shape.ARM[2], s), shape.sx(shape.ARM[3], s)
        for name, y in (("a", -0.04), ("b", 0.04)):
            extra.append((f"fan.{side}.{name}", tuple(wrist.lerp(tip, 0.2)), tuple(tip + Vector((0, y, 0.02))), f"hand.{side}"))
    for bone, way in HIDE.items():
        extra.append((bone, tuple(h), tuple(h - way), "head"))
    return k.biped_bones(shape.SPINE, shape.ARM, shape.LEG, joints, extra)


SPECS, LEGS = skeleton()
GROUND = 0.04
FLOOR = 0.02
LIMBS = ("upperarm", "forearm", "hand", "thigh", "shin", "foot")


def between(stops: list, t: float) -> dict:
    """Bone weights at `t` from stops [(t, bone), ...]: each bone hands over to the next in between."""
    if t <= stops[0][0]:
        return {stops[0][1]: 1.0}
    for (t0, b0), (t1, b1) in zip(stops, stops[1:]):
        if t <= t1:
            w = k.smoothstep(t0, t1, t)
            return {b0: 1.0} if b0 == b1 else {b0: 1.0 - w, b1: w}
    return {stops[-1][1]: 1.0}


TAIL_RIDE = [(0.0, "hips"), *((t + 0.06, b) for t, b in zip(TAIL_STOPS, TAILS))]
LOCK_RIDE = [(0.0, "head"), (0.42, "head"), (0.6, "lock.1"), (0.8, "lock.2"), (1.0, "neck")]
WOOD_RIDE = [(0.0, "lock.1"), (0.45, "lock.2"), (1.0, "neck")]


def weigh(body, pieces: list, rides: list) -> None:
    kd = KDTree(len(body.data.vertices))
    for v in body.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()

    def trunk(at: Vector) -> dict:
        w = {b: x for b, x in k.weights_of(body, kd, at).items() if not b.startswith(LIMBS)}
        total = sum(w.values())
        return {b: x / total for b, x in w.items()} if total > 0.05 else {"spine": 1.0}

    for ob, ride in zip(pieces, rides):
        coords = ob.data.color_attributes[shape.COORD].data
        middle = trunk(sum((v.co for v in ob.data.vertices), Vector()) / len(ob.data.vertices))
        root = k.weights_of(body, kd, ob.data.vertices[0].co)
        for v in ob.data.vertices:
            t = coords[v.index].color[0]
            if ride == "skin":
                w = trunk(v.co)
            elif ride == "still":
                w = root
            elif ride.startswith("forearm."):
                w = {ride: 1.0}
            elif ride == "coil":
                near, share = trunk(v.co), k.smoothstep(0.1, 0.3, t)
                w = {b: near.get(b, 0.0) * (1.0 - share) + middle.get(b, 0.0) * share for b in {*near, *middle}}
            elif ride in ("locks", "lock wood"):
                w = between(LOCK_RIDE if ride == "locks" else WOOD_RIDE, t)
            elif ride == "tail":
                w = between(TAIL_RIDE, t)
            elif ride.startswith("tail@"):
                w = between(TAIL_RIDE, float(ride[5:]))
            elif ride == "small tail":
                w = between([(0.0, "tail.1"), (0.3, "sprout")], t)
            elif ride.startswith("fan."):
                w = between([(0.05, f"hand.{ride[4]}"), (0.45, ride)], t)
            elif ride.startswith("hand."):
                w = between([(0.2, f"forearm.{ride[-1]}"), (0.6, ride)], t)
            else:
                raise ValueError(f"{ob.name}: no way to ride '{ride}'")
            for bone, x in w.items():
                if x > 0.0:
                    (ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([v.index], x, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 96


def beat(t: float, at: float, width: float) -> float:
    """A soft bump, 1 at `at`, gone `width` either side of it (shares of the loop): a small act inside a loop."""
    return 0.5 + 0.5 * math.cos(math.pi * min(1.0, abs(t - at) / width))


def idle_pose(t: float) -> tuple:
    """Two springy breaths, swaying like a stem in a light wind; everything loose (leaf hands, hanging vines, tail curl) follows
    a beat late. On the second breath it tilts its head and rustles the leaves of its left hand, laughing."""
    w = 2 * math.pi * t
    b, look, rustle = math.sin(2 * w), beat(t, 0.62, 0.24), beat(t, 0.68, 0.17)
    shiver = rustle * math.sin(2 * math.pi * 12 * t)
    rot = {
        "hips": (0, 1.5 * math.sin(w), 2.0 * math.sin(w - 0.3)),
        "spine": (1.5 * b, 3.5 * math.sin(w - 0.2), 0),
        "chest": (-2.0 * math.sin(2 * w - 0.3), -4.5 * math.sin(w - 0.5), 2.0 * math.sin(w)),
        "neck": (2.0 * math.sin(2 * w - 0.6), 2 * look, 0),
        "head": (2.5 * math.sin(2 * w - 1.0) - 4 * look, 4.0 * math.sin(w - 0.9) + 9 * look, 4.0 * math.sin(w) + 10 * look),
        "lock.1": (3.5 * math.sin(2 * w - 1.8), 3.0 * math.sin(w - 1.5) - 5 * beat(t, 0.68, 0.24), 0),
        "lock.2": (5.0 * math.sin(2 * w - 2.5), 4.0 * math.sin(w - 2.1) - 6 * beat(t, 0.72, 0.24), 0),
        "sprout": (0, 9.0 * math.sin(2 * w - 1.6), 0),
    }
    for side, s in (("L", 1), ("R", -1)):
        late = 0.35 * (s < 0)
        lift = 14 * rustle if s > 0 else 0.0
        rot[f"upperarm.{side}"] = (0, -s * (5 * math.sin(2 * w - 0.7 - late) + 0.5 * lift), s * 5 * math.sin(w - 0.6 - late))
        rot[f"forearm.{side}"] = (0, -s * (6 * math.sin(2 * w - 1.3 - late) + lift), 0)
        rot[f"hand.{side}"] = (6 * math.sin(w - 1.3 - late) + (5 * shiver if s > 0 else 0), -s * 7 * math.sin(2 * w - 1.9 - late), 0)
        open_ = 5 * math.sin(2 * w - math.pi) + (7 * shiver if s > 0 else 0)
        rot[f"fan.{side}.a"], rot[f"fan.{side}.b"] = (open_, 0, 0), (-open_, 0, 0)
    for i, bone in enumerate(TAILS, start=1):  # the curl winds up and lets go
        rot[bone] = (0, (1.5 + 1.3 * i) * math.sin(2 * w - 0.55 * i), 4.5 * math.sin(w - 0.6 * i) if i < 3 else 0)
    loc = {"hips": (0.004 * math.sin(w), 0, -0.008 * (1 - math.cos(2 * w)) / 2), **face(mouth="laugh", share=k.smoothstep(0.58, 0.64, t) * k.smoothstep(0.84, 0.78, t))}
    return rot, loc, {"chest": 1.0 + 0.012 * math.sin(2 * w - 0.4)}


def legs(left: float, right: float, left_shin: float | None = None) -> dict:
    """Legs bent under it: degrees each thigh comes forward, its shin back by half as much again (or `left_shin`: a
    foot in the air), the foot level. The knee of a leg that is only pushed down could give way backwards."""
    rot = {}
    for side, thigh, shin in (("L", left, left_shin), ("R", right, None)):
        shin = 1.5 * thigh if shin is None else shin
        rot[f"thigh.{side}"], rot[f"shin.{side}"], rot[f"foot.{side}"] = (-thigh, 0, 0), (shin, 0, 0), (thigh - shin, 0, 0)
    return rot


def shut(amount: float) -> dict:
    """Both leaf hands closing into a bud (amount above 0, degrees) or thrown open (below 0)."""
    return {f"fan.{s}.{n}": (amount * (-1 if n == "a" else 1), 0, 0) for s in "LR" for n in "ab"}  # "a" the front leaves, "b" the back ones


ATTACK_FRAMES = 44
ATTACK_KEYS = [  # vine lash: it coils up away from its foe, deep in its knees; a step in, the arm whips round and stretches, the leaves burst open
    (0, {}, {}, {}),
    (5, {"spine": (4, 0, -8), "chest": (3, 0, -8), "head": (2, 0, 10), "upperarm.R": (0, 8, -18), "hand.R": (0, 0, -8), "upperarm.L": (0, 6, -10),
         **shut(6), **legs(14, 14)}, {"hips": (0, 0.004, -0.014)}, {}),
    (11, {"hips": (-3, 0, -8), "spine": (-9, -5, -20), "chest": (-10, -4, -24), "neck": (4, 0, 14), "head": (9, 0, 24), "upperarm.R": (0, 30, -50),
          "forearm.R": (0, 22, -38), "hand.R": (0, 14, -34), "upperarm.L": (0, 28, -28), "forearm.L": (0, 12, -14), **shut(20), **legs(30, 34),
          "tail.1": (0, 0, -10), "tail.2": (0, -8, -10), "tail.3": (0, -12, 0), "tail.4": (0, -16, 0), "tail.5": (0, -20, 0), "sprout": (0, -16, 0)},
     {"hips": (0.004, 0.024, -0.036)}, {"spine": 0.965}),
    (15, {"hips": (-4, 0, -9), "spine": (-11, -5, -22), "chest": (-12, -4, -26), "neck": (4, 0, 15), "head": (11, 0, 26), "upperarm.R": (0, 34, -56),
          "forearm.R": (0, 24, -44), "hand.R": (0, 16, -42), "upperarm.L": (0, 30, -31), "forearm.L": (0, 12, -16), **shut(24), **legs(34, 38),
          "tail.1": (0, 0, -11), "tail.2": (0, -9, -11), "tail.3": (0, -14, 0), "tail.4": (0, -18, 0), "tail.5": (0, -22, 0), "sprout": (0, -18, 0)},
     {"hips": (0.004, 0.026, -0.04)}, {"spine": 0.95}),
    (18, {"hips": (4, 0, 4), "spine": (8, 3, 10), "chest": (10, 2, 14), "neck": (-2, 0, -7), "head": (-6, 0, -12), "upperarm.R": (0, 16, 36),
          "forearm.R": (0, 8, -20), "hand.R": (0, 8, -44), "upperarm.L": (0, 10, 14), "forearm.L": (0, 6, 6), **shut(10), **legs(62, 14, 40),
          "tail.1": (0, 0, 4), "tail.2": (0, -4, 0), "tail.3": (0, -10, 0), "tail.4": (0, -16, 0), "tail.5": (0, -22, 0), "sprout": (0, -14, 0)},
     {"hips": (-0.002, -0.024, -0.008), "forearm.R": (-0.014, 0, 0), "hand.R": (-0.014, 0, 0)}, {"spine": 1.05}),
    (21, {"hips": (9, 0, 9), "spine": (15, 4, 18), "chest": (15, 3, 22), "neck": (-6, 0, -14), "head": (-15, 0, -24), "upperarm.R": (0, 2, 70),
          "forearm.R": (0, 0, 16), "hand.R": (0, 0, 10), "upperarm.L": (0, 14, 32), "forearm.L": (0, 10, 14), **shut(-24), **legs(48, 6, 30),
          "tail.1": (0, 0, 20), "tail.2": (0, 10, 16), "tail.3": (0, 12, 0), "tail.4": (0, 8, 0), "tail.5": (0, 0, 0), "sprout": (0, 14, 0)},
     {"hips": (-0.003, -0.046, -0.03), "forearm.R": (-0.036, 0, 0.004), "hand.R": (-0.046, 0, 0.006)}, {"spine": 1.0, "hand.R": 1.16}),
    (25, {"hips": (8, 0, 10), "spine": (14, 4, 20), "chest": (14, 3, 27), "neck": (-5, 0, -15), "head": (-13, 0, -29), "upperarm.R": (0, -4, 88),
          "forearm.R": (0, 0, 30), "hand.R": (0, 0, 42), "upperarm.L": (0, 15, 37), "forearm.L": (0, 10, 17), **shut(-14), **legs(48, 6, 30),
          "tail.1": (0, 0, 21), "tail.2": (0, 15, 20), "tail.3": (0, 25, 0), "tail.4": (0, 32, 0), "tail.5": (0, 36, 0), "sprout": (0, 28, 0)},
     {"hips": (-0.003, -0.044, -0.034), "forearm.R": (-0.02, 0, 0), "hand.R": (-0.022, 0, 0)}, {"spine": 0.985, "hand.R": 1.07}),
    (31, {"hips": (1, 0, 1), "spine": (2, 0, 2), "chest": (2, 0, 2), "neck": (0, 0, -1), "head": (-2, 0, -1), "upperarm.R": (0, 8, 26), "forearm.R": (0, 4, -6),
          "hand.R": (0, 4, -8), "upperarm.L": (0, 2, 4), **shut(8), **legs(40, 10, 44), "tail.1": (0, 0, 2), "tail.2": (0, 2, 0), "tail.3": (0, 0, 0), "tail.4": (0, -3, 0),
          "tail.5": (0, -4, 0), "sprout": (0, -6, 0)},
     {"hips": (0, -0.008, -0.006)}, {"spine": 1.015}),
    (36, {"spine": (-2, 0, -2), "chest": (-2, 0, -3), "head": (2, 0, 2), "upperarm.R": (0, 2, -5), "forearm.R": (0, 0, -3), "hand.R": (0, 2, -4), "upperarm.L": (0, 3, -2),
          **shut(3), **legs(12, 12), "tail.2": (0, -2, -3), "tail.3": (0, -6, 0), "tail.4": (0, -9, 0), "tail.5": (0, -11, 0), "sprout": (0, -5, 0)},
     {"hips": (0, 0.002, -0.013)}, {"spine": 0.98}),
    (40, {"spine": (0.5, 0, 0.5), "hand.R": (0, -1, 2), **shut(-2), **legs(2, 2), "tail.3": (0, 2, 0), "tail.4": (0, 3, 0), "tail.5": (0, 4, 0), "sprout": (0, 2, 0)}, {}, {}),
    (44, {}, {}, {}),
]
LOOSE = {"lock.1": (2, -0.35, -0.3), "lock.2": (4, -0.55, -0.5)}  # the hanging vines trail the chest: frames late, shares of its lean and turn


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return k.follow(rot, ATTACK_KEYS, frame, "chest", LOOSE), {**loc, **face(mouth="laugh" if 16 <= frame <= 30 else "smile")}, scale


HIT_FRAMES = 27
HIT_KEYS = [  # knocked back off balance with its eyes squeezed shut, arms and leaves thrown forward; it catches itself, shakes it off
    (0, {}, {}, {}),
    (3, {"hips": (-6, 0, 4), "spine": (-18, 4, 10), "chest": (-15, 3, 6), "neck": (-4, 0, 0), "head": (20, -9, -10), "upperarm.L": (0, 16, -26),
         "upperarm.R": (0, -14, 24), "forearm.L": (0, 10, -14), "forearm.R": (0, -10, 14), "hand.L": (0, 12, -16), "hand.R": (0, -12, 16), **shut(16),
         "tail.1": (0, 0, 6), "tail.2": (0, 10, 6), "tail.3": (0, 16, 0), "tail.4": (0, 20, 0), "tail.5": (0, 24, 0), "sprout": (0, 22, 0), **legs(34, 34)},
     {"hips": (0, 0.036, -0.03)}, {"spine": 0.94}),
    (7, {"hips": (-3, 0, 2), "spine": (-9, 2, 5), "chest": (-7, 1, 3), "neck": (-2, 0, 0), "head": (2, 6, 5), "upperarm.L": (0, -18, 10),
         "upperarm.R": (0, 20, -12), "forearm.L": (0, -12, 6), "forearm.R": (0, 12, -6), "hand.L": (0, -14, 8), "hand.R": (0, 14, -8), **shut(-12),
         "tail.2": (0, -4, 0), "tail.3": (0, -8, 0), "tail.4": (0, -12, 0), "tail.5": (0, -14, 0), "sprout": (0, -10, 0), **legs(26, 26)},
     {"hips": (0, 0.026, -0.018)}, {"spine": 1.02}),
    (13, {"spine": (6, -1, -3), "chest": (5, 0, -2), "neck": (3, 0, 0), "head": (7, -4, -5), "upperarm.L": (0, 9, 5), "upperarm.R": (0, -9, -5),
          "hand.L": (0, 10, 0), "hand.R": (0, -10, 0), **shut(7), "tail.3": (0, 5, 0), "tail.4": (0, 7, 0), "tail.5": (0, 8, 0), "sprout": (0, 7, 0), **legs(14, 14)},
     {"hips": (0, 0.004, -0.012)}, {"spine": 0.985}),
    (17, {"spine": (0, 1, 1), "head": (-1, 6, 7), "upperarm.L": (0, -3, 0), "upperarm.R": (0, 3, 0), **shut(-4), **legs(5, 5)}, {"hips": (0, 0.001, -0.003)}, {}),
    (21, {"head": (0, -3, -4), "tail.4": (0, -2, 0), "tail.5": (0, -3, 0), **shut(2)}, {"hips": (0, 0, -0.001)}, {}),
    (27, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return k.follow(rot, HIT_KEYS, frame, "chest", LOOSE), {**loc, **face(shut=1 <= frame <= 13, mouth="oh" if 1 <= frame <= 17 else "smile")}, scale


WALK_FRAMES = 22


def walk_pose(t: float) -> tuple:
    """An acrobat's bouncy step: up on each foot, arms out for balance and tipping with the stride, the hanging vines
    and the tail curl bobbing after every step."""
    rot, loc, scale = k.biped_walk(t, swing=30, fold=66, bob=0.02, sink=0.026, arm_swing=0, sway=0.02, tail=TAILS, tail_swing=0)
    w = 2 * math.pi * t
    s, c = math.sin(w), math.cos(w)
    rot["hips"], rot["spine"] = (2, 6 * c, 9 * s), (2, -3 * c, -4 * s)  # rolling over the foot it stands on
    scale = {"spine": 1.0 + 0.02 * math.cos(2 * w - 0.3)}  # squashed as a foot lands, stretched as it passes
    rot["chest"] = (3 + 2 * math.cos(2 * w - 0.4), -5 * c, -9 * s)
    rot["neck"] = (3 * math.cos(2 * w - 0.8), 0, 2 * s)
    rot["head"] = (-3 * math.cos(2 * w - 1.2), 3 * math.cos(w - 0.6), 4 * s)
    rot["lock.1"], rot["lock.2"] = (6 * math.cos(2 * w - 2.0), 4 * math.cos(w - 1.2), 0), (9 * math.cos(2 * w - 2.7), 5 * math.cos(w - 1.8), 0)
    for side, sign in (("L", 1), ("R", -1)):
        bounce = math.cos(2 * w - 1.0)
        rot[f"upperarm.{side}"] = (0, -sign * (4 * bounce) + 7 * c, 15 * s)
        rot[f"forearm.{side}"] = (0, -sign * 7 * math.cos(2 * w - 1.6), 8 * math.sin(w - 0.5))
        rot[f"hand.{side}"] = (0, -sign * 9 * math.cos(2 * w - 2.2), 10 * math.sin(w - 0.9))
        rot[f"fan.{side}.a"], rot[f"fan.{side}.b"] = (6 * math.cos(2 * w - 2.8), 0, 0), (-6 * math.cos(2 * w - 2.8), 0, 0)
    for i, bone in enumerate(TAILS, start=1):
        rot[bone] = (0, (1.2 + 1.1 * i) * math.cos(2 * w - 0.9 - 0.5 * i) - 1.0, -8 * math.sin(w - 0.5 - 0.45 * i) if i < 4 else 0)
    rot["sprout"] = (0, 9 * math.cos(2 * w - 2.0), 0)
    return rot, loc, scale


CLEAR = 0.012  # metres the tail keeps over the ground


def keep_tail_up(rig, tail: list, names: list) -> dict:
    """The tail never dips into the ground: in every frame its first bone lifts it as much as its lowest point
    needs to stay about CLEAR above it (eased, so the lift starts and ends softly). Returns the most it lifted, metres.
    Fails when that is not enough."""
    bones, scene = rig.pose.bones, bpy.context.scene
    points = []
    for ob in tail:
        groups = {g.index: g.name for g in ob.vertex_groups}
        points += [(v.co.copy(), [(groups[g.group], g.weight) for g in v.groups]) for v in ob.data.vertices]
    used = {b for _, ws in points for b, _ in ws}
    active, most = rig.animation_data.action, {}

    def lowest() -> Vector:
        moved = {b: bones[b].matrix @ bones[b].bone.matrix_local.inverted() for b in used}
        return min((sum((moved[b] @ co * w for b, w in ws), Vector()) for co, ws in points), key=lambda p: p.z)

    for name in names:
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        most[name] = 0.0
        for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
            scene.frame_set(f)
            lifted = 0.0
            for _ in range(2):  # once more: the lowest point moves along the tail as it rises
                low = lowest()
                soft = 0.006
                lift = soft * math.log1p(math.exp(min(40.0, (CLEAR - low.z) / soft)))
                if lift < 0.0002:
                    break
                first = bones[TAILS[0]]
                at = first.matrix.translation.copy()
                turn = Matrix.Rotation(-lift / max(0.12, low.x - at.x), 4, "Y")
                first.matrix = Matrix.Translation(at) @ turn @ Matrix.Translation(-at) @ first.matrix
                bpy.context.view_layer.update()
                lifted += lift
                most[name] = max(most[name], lifted)
            if lowest().z < 0.0:
                raise ValueError(f"'{name}' frame {f}: the tail still dips into the ground")
            first = bones[TAILS[0]]
            first.keyframe_insert("rotation_quaternion", frame=f, group=first.name)
            first.keyframe_insert("location", frame=f, group=first.name)
    rig.animation_data.action = active
    scene.frame_set(0)
    return {name: round(x, 4) for name, x in most.items()}


def knees_forward(rig, names: list) -> None:
    """Fails the build when a knee bends backwards, on a frame or half-way to the next: the leg would snap round and its foot dip."""
    bones, scene = rig.pose.bones, bpy.context.scene
    active = rig.animation_data.action
    for name in names:
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        for i in range(2 * int(act.frame_range[1]) + 1):
            scene.frame_set(i // 2, subframe=0.5 * (i % 2))
            for thigh, shin, _ in LEGS:
                hip, knee, ankle = bones[thigh].head, bones[shin].head, bones[shin].tail
                way = (ankle - hip).normalized()
                back = ((knee - hip) - way * (knee - hip).dot(way)).y
                if back > 0.001:
                    raise ValueError(f"'{name}' frame {i / 2}: {thigh} knee bends {1000 * back:.0f} mm backwards")
    rig.animation_data.action = active
    scene.frame_set(0)


def clips(rig, body, tail: list) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))
    knees_forward(rig, ["walk", "attack", "hit", "idle"])
    print("tail lifted off the ground (m):", keep_tail_up(rig, tail, ["walk", "attack", "hit", "idle"]))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Vinelet", shape.body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    print("folds ironed out:", k.iron_folds(body))
    for s in (1, -1):
        k.eye_rest(body, shape.HEAD, shape.sx(shape.EYE_OUT, s), shape.EYE_SIZE)
    pieces = shape.pieces(body, mats)
    names, rides = [ob.name for ob in pieces], [ob["ride"] for ob in pieces]
    counts = {n: sum(len(p.vertices) - 2 for p in ob.data.polygons) for n, ob in zip(names, pieces)}
    print("triangles: soft body", sum(len(p.vertices) - 2 for p in body.data.polygons), "pieces", sum(counts.values()), counts)
    join_pieces(body, pieces)
    ends = {"locks": (0.3, 0.001), "lock wood": (0.3, 0.001), "skin": (0.2, 0.3)}
    of = [rides[d.value - 1] if d.value else "" for d in body.data.attributes[PIECE].data]
    paint_by_kind(body, {i: ends[ride] for i, ride in enumerate(of) if ride in ends})
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.39, ao=0.7, top=0.12)
    pieces = split_pieces(body, names)
    faces = build_face(body, mats)
    rig = k.build_rig("Vinelet", SPECS)
    k.skin_body(body, rig)
    k.merge_groups(body, {**{b: "hips" for b in TAILS + ["sprout"]}, "lock.1": "head", "lock.2": "head",
                          **{f"fan.{s}.{n}": f"hand.{s}" for s in "LR" for n in "ab"},
                          **{bone: "head" for bone in HIDE}})
    k.attach_parts(body, faces)
    weigh(body, pieces, rides)
    for ob in [body] + pieces:
        for name in (shape.COORD, shape.KIND):
            ob.data.color_attributes.remove(ob.data.color_attributes[name])
        ob.data.attributes.remove(ob.data.attributes[PIECE])
        if ob is not body:  # shaded by the bake, not by the kit's contact shade
            ob.data.color_attributes.new(k.PART_PAINT, "FLOAT_COLOR", "POINT").data.foreach_set("color", [1.0] * (4 * len(ob.data.vertices)))
    clips(rig, body, [ob for ob, ride in zip(pieces, rides) if "tail" in ride])
    k.finish(TITAN_ID, a, body, rig, [ob for parts in faces.values() for ob in parts] + pieces)


main()
