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

Everything but its face (the eyes, the mouths and the tongue) is baked into one picture: the vines' streaks, the wood's grain and the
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
    "M_Iris": ((0.04, 0.088, 0.007), 0.3, 0.0, 0.0),  # warm olive
    "M_Pupil": ((0.008, 0.015, 0.004), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.95), 0.2, 0.0, 0.6),
    "M_Dark": ((0.012, 0.022, 0.006), 0.6, 0.0, 0.0),
    "M_Mouth": ((0.055, 0.012, 0.008), 0.6, 0.0, 0.0),
    "M_Tongue": ((0.5, 0.12, 0.09), 0.5, 0.0, 0.0),
    "M_Raw": ((0.1, 0.3, 0.02), 0.5, 0.0, 0.0),  # the pieces' until the bake gives them the body's picture
}
EYE_WHITE = (0.9, 0.86, 0.62)  # warm cream, as on the card
# Painted deeper than the card: the game's light lifts them (docs/titan-bar.md). Four stuffs, told apart from a fight's distance
# by tone and by how they take the light (shade()): downy skin, waxy hair, dark shining leaves, dull wood.
FACE = Vector((0.24, 0.49, 0.035))  # its face: the lightest thing on it
SKIN = Vector((0.105, 0.34, 0.024))  # the rest of its head and its limbs: spring green
SKIN_LOW = Vector((0.024, 0.19, 0.03))  # towards the feet and underneath: cooler, for olive in the shade looks like dirt
VINE = Vector((0.009, 0.09, 0.018))  # hair and body: deeper and cooler, so the face stands out
VINE_LIGHT = (0.07, 0.28, 0.024)
VINE_DARK = (0.003, 0.034, 0.011)
WOOD = Vector((0.15, 0.07, 0.028))
WOOD_LIGHT = (0.4, 0.23, 0.1)
WOOD_DARK = (0.028, 0.012, 0.005)
LEAF = Vector((0.02, 0.15, 0.02))
LEAF_LIGHT = (0.12, 0.36, 0.025)
LEAF_DARK = (0.008, 0.062, 0.014)
VEIN = (0.24, 0.46, 0.06)
SPECK = (0.016, 0.1, 0.008)
TWIST = 11.3  # radians per metre the lines painted on the body's core wind round it: about as its vines do (vinelet_shape.TWISTS)

TRI_BUDGET_BODY = 4450
VOXEL = 0.005
RELAX = 16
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
        vine, wood, leaf, _ = kinds[i].color
        along, _, _, seed = coords[i].color
        if vine > 0.5:
            c = VINE.lerp(SKIN, 0.45 * math.sin(math.pi * along)) * (0.88 + 0.24 * seed)
            if i in grown:  # the skin's own green where it grows out of it
                v = body.data.vertices[i]
                into, out = grown[i]
                c = Vector(base_colour(v.co, v.normal)).lerp(c, k.smoothstep(0.03, into, along) * k.smoothstep(1.0, 1.0 - out, along))
        elif wood > 0.5:
            c = WOOD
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
        vine, wood, leaf, _ = split(shape.KIND)
        self.vine, self.wood, self.leaf = (sh.ramp(x, 0.45, 0.55) for x in (vine, wood, leaf))
        self.skin = sh.math("SUBTRACT", 1.0, sh.math("MINIMUM", 1.0, sh.math("ADD", sh.math("ADD", self.vine, self.wood), self.leaf)))


def vec(sh: k.Shader, x: bpy.types.NodeSocket | float, y: bpy.types.NodeSocket | float, z: bpy.types.NodeSocket | float) -> bpy.types.NodeSocket:
    n = sh.node("ShaderNodeCombineXYZ")
    for i, s in enumerate((x, y, z)):
        if isinstance(s, (int, float)):
            n.inputs[i].default_value = s
        else:
            sh.link(s, n.inputs[i])
    return n.outputs[0]


def noise_at(sh: k.Shader, at: bpy.types.NodeSocket, detail: float = 2.0) -> bpy.types.NodeSocket:
    n = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    n.inputs["Detail"].default_value = detail
    sh.link(at, n.inputs["Vector"])
    return n.outputs["Fac"]


def strands(sh: k.Shader, u: bpy.types.NodeSocket, v: bpy.types.NodeSocket, along: bpy.types.NodeSocket, seed: bpy.types.NodeSocket,
            weight: bpy.types.NodeSocket, light: tuple, dark: tuple, lines: float, twist: float, contrast: float, depth: float,
            fibre: float = 1.1) -> bpy.types.NodeSocket:
    """Streaks running along a vine or a piece of wood, winding slowly round it: broad light ridges, thin
    dark grooves (`lines` of them), fine fibres between; painted and in the normal map (`fibre`: how much of the fibres is in
    that; little on a waxy vine, or its shine comes out ragged). Gives back where its ridges are."""
    cu, cv = sh.math("SUBTRACT", u, 0.5), sh.math("SUBTRACT", v, 0.5)
    far = sh.math("ADD", sh.math("MULTIPLY", along, 1.7), sh.math("MULTIPLY", seed, 23.0))
    slow = noise_at(sh, vec(sh, sh.math("MULTIPLY", cu, 2.2), sh.math("MULTIPLY", cv, 2.2), far))
    fine = noise_at(sh, vec(sh, sh.math("MULTIPLY", cu, 17.0), sh.math("MULTIPLY", cv, 17.0), sh.math("MULTIPLY", far, 1.3)), 3.0)
    angle = sh.math("ADD", sh.math("ARCTAN2", cv, cu), sh.math("MULTIPLY", along, twist))
    wave = sh.math("COSINE", sh.math("ADD", sh.math("MULTIPLY", angle, lines), sh.math("MULTIPLY", slow, 5.0)))
    ridge = sh.math("MULTIPLY", sh.ramp(wave, 0.1, 0.95), weight)
    groove = sh.math("MULTIPLY", sh.ramp(wave, -0.6, -1.0), weight)
    thread = sh.math("SUBTRACT", fine, 0.5)
    sh.colour = sh.mix(sh.colour, light, sh.math("MULTIPLY", ridge, 0.42 * contrast))
    sh.colour = sh.mix(sh.colour, dark, sh.math("MULTIPLY", sh.ramp(thread, -0.04, -0.2), sh.math("MULTIPLY", weight, 0.4 * contrast)))
    sh.colour = sh.mix(sh.colour, light, sh.math("MULTIPLY", sh.ramp(thread, 0.05, 0.2), sh.math("MULTIPLY", weight, 0.3 * contrast)))
    sh.colour = sh.mix(sh.colour, dark, sh.math("MULTIPLY", groove, 0.75 * contrast))
    h = sh.math("SUBTRACT", sh.math("ADD", sh.math("MULTIPLY", ridge, 0.4), sh.math("MULTIPLY", sh.math("MULTIPLY", thread, fibre), weight)), groove)
    sh.add_height(h, depth)
    return ridge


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
    sh.colour = sh.mix(sh.colour, LEAF_DARK, sh.math("MULTIPLY", sh.math("MULTIPLY", beside, w), 0.32))
    sh.colour = sh.mix(sh.colour, LEAF_DARK, sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(fleck, 0.5, 0.3), w), 0.08))
    sh.colour = sh.mix(sh.colour, LEAF_LIGHT, sh.math("MULTIPLY", sh.math("MULTIPLY", under, w), 0.85))
    lines = sh.math("MAXIMUM", sh.math("MULTIPLY", veins, 0.6), sh.math("MULTIPLY", rib, 0.9))
    sh.colour = sh.mix(sh.colour, VEIN, sh.math("MULTIPLY", lines, w))
    sh.colour = sh.mix(sh.colour, VEIN, sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(a, 0.86, 0.98), w), 0.45))
    raised = sh.math("ADD", sh.math("MULTIPLY", puff, 0.8), sh.math("MULTIPLY", rib, 0.7))
    sh.add_height(sh.math("MULTIPLY", sh.math("SUBTRACT", raised, sh.math("MULTIPLY", beside, 0.5)), w), 0.0007)


def shade(sh: k.Shader) -> None:
    f = Fields(sh)
    # the skin: the body's vines winding on round it, soft fibres down the limbs (never over the face), freckles
    x, z = sh.comp(0), sh.comp(2)
    head = sh.ramp(z, 0.44, 0.47)
    arm = sh.math("MULTIPLY", sh.ramp(sh.math("ABSOLUTE", x), 0.07, 0.1), sh.math("MULTIPLY", sh.ramp(z, 0.27, 0.3), sh.math("SUBTRACT", 1.0, head)))
    body = sh.math("MULTIPLY", f.skin, sh.math("MULTIPLY", sh.math("SUBTRACT", 1.0, head), sh.math("SUBTRACT", 1.0, arm)))
    leg = sh.ramp(z, 0.18, 0.135)
    strands(sh, *wound(sh, x, z, TWIST), sh.math("MULTIPLY", z, 1.6), sh.value(0.37), sh.math("MULTIPLY", body, sh.math("SUBTRACT", 1.0, leg)),
            VINE_LIGHT, VINE_DARK,
            lines=3.0, twist=0.0, contrast=0.75, depth=0.0018)
    across = sh.math("SUBTRACT", sh.math("ABSOLUTE", x), shape.LEG[1][0])  # each leg's own strands, round its own middle
    strands(sh, *wound(sh, across, z, 5.0), sh.math("MULTIPLY", z, 1.2), sh.value(0.61),
            sh.math("MULTIPLY", body, sh.math("MULTIPLY", leg, sh.ramp(z, 0.03, 0.08))),
            VINE_LIGHT, VINE_DARK, lines=3.0, twist=0.0, contrast=0.3, depth=0.0006)
    sh.noise(sh.math("MULTIPLY", f.skin, arm), size=0.014, amount=0.4, stretch=(0.16, 1.0, 1.0), depth=0.0012)
    foot = sh.math("MULTIPLY", f.skin, sh.ramp(z, 0.12, 0.05))
    sh.noise(foot, size=0.013, amount=0.16, stretch=(1.0, 0.2, 0.7), depth=0.001)
    sh.noise(f.skin, size=0.11, amount=0.035)
    h = shape.HEAD
    for right, up, r in ((0.107, -0.03, 0.0115), (0.121, -0.008, 0.0088), (0.119, -0.052, 0.0078)):  # the three freckles beside its left eye
        sh.tint(sh.math("MULTIPLY", f.skin, sh.oval(h + Vector((right, -0.094, up)), (1.0, -0.8, 0.05), (r, r * 1.1), soft=0.2)), SPECK, 0.85)
    # quiet at its ends
    grown = sh.math("MULTIPLY", f.vine, sh.math("MULTIPLY", sh.ramp(f.along, 0.02, 0.2, 0.2, 1.0), sh.ramp(f.along, 0.98, 0.76, 0.3, 1.0)))
    crest = strands(sh, f.u, f.v, f.along, f.seed, grown, VINE_LIGHT, VINE_DARK, lines=2.0, twist=2.4, contrast=0.8, depth=0.0014, fibre=0.12)
    strands(sh, f.u, f.v, f.along, f.seed, f.wood, WOOD_LIGHT, WOOD_DARK, lines=6.0, twist=1.5, contrast=0.85, depth=0.006, fibre=1.0)
    leaves(sh, f)
    takes_light(sh, f, crest)


def takes_light(sh: k.Shader, f: Fields, crest: bpy.types.NodeSocket) -> None:
    """How each stuff takes the light; the game draws the shine itself, where the sun is, and only under a roughness of 0.55
    (look_titan.gdshaderinc). `crest`: the ridges along its hair, which carry a band of light."""
    sh.fuzz(f.skin, amount=0.55)  # soft and matte: fine down, as on a young shoot
    sh.rough(f.skin, 0.62)
    sh.rough(f.vine, 0.45)  # glossy hair and tail
    sh.rough(crest, 0.33)
    # but not the vines of its body: a shine there is a pale smudge on its chest
    sh.rough(sh.math("MULTIPLY", f.vine, sh.math("MULTIPLY", sh.ramp(sh.comp(2), 0.45, 0.42), sh.ramp(sh.comp(1), 0.07, 0.04))), 0.56)
    sh.fuzz(f.leaf, amount=0.6)  # the game lets light creep round into fuzz: on a thin leaf that reads as light coming through
    sh.rough(f.leaf, 0.5)
    hand = sh.math("MULTIPLY", sh.ramp(sh.math("ABSOLUTE", sh.comp(0)), 0.17, 0.19), sh.ramp(sh.comp(2), 0.28, 0.31))
    sh.rough(sh.math("MULTIPLY", sh.math("MULTIPLY", f.leaf, hand), sh.ramp(f.v, 0.45, 0.55)), 0.36)  # the waxy face of its hands' big leaves; a
    # small leaf is too small for a shine
    sh.rough(f.wood, 0.9)  # no shine and no fuzz: its deep grain does the rest


def wound(sh: k.Shader, x: bpy.types.NodeSocket, z: bpy.types.NodeSocket, twist: float) -> tuple:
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
MOUTH_OUT = Vector((0.02, -1.0, -0.47)).normalized()  # from the head's middle towards its mouth
# Metres a face part not in use waits behind the skin, and how far proud of its place it comes out. The game blends a strike and a knock in
# over 0.12 s (TitanModel.BLENDS), so one part must be out as the other goes, or the face is bare for some frames: all wait just under the skin
# (waits_inside() checks it), the eyes a little deeper, for they stand out further, and the laugh, or its tongue lies level with the "oh".
PROUD = 0.003
LID = 0.0045  # the thickness of the line over its eyes; thinner ones lie level with the dark edge of the eye in places (z-fighting)
CORNER = 0.012  # how round the point of its shut eyes is (> <)
HIDDEN = {"eye": 0.022, "shut": 0.0115, "smile": 0.0063, "oh": 0.0071, "laugh": 0.0098}


def sockets(body) -> None:
    """The hollows its eyes sit in, pressed into the sculpt: flattened first, for the head is much rounder than an eye."""
    for s in (1, -1):
        out = shape.sx(shape.EYE_OUT, s)
        k.eye_rest(body, shape.HEAD, out, shape.EYE_SIZE, amount=0.35)
        k.eye_socket(body, shape.HEAD, out, shape.EYE_SIZE, depth=0.09, rim=0.2)


def build_face(body, mats: dict) -> dict:
    """Its face, {bone: parts}. The eyes and the smile, and three more that wait behind the skin until a move
    brings them out (face()): eyes squeezed shut, a small round "oh" and a wide open laugh."""
    bvh = k.body_bvh(body)
    parts: dict = {}
    for s, side in ((1, "L"), (-1, "R")):
        out = shape.sx(shape.EYE_OUT, s)
        parts[f"eye.{side}"] = k.cartoon_eye(bvh, shape.HEAD, out, mats, s, size=shape.EYE_SIZE, lid_width=LID, white=EYE_WHITE,
                                             iris_share=(0.82, 0.96), look=(-0.05, 0.0), bulge=0.14)
        shut = []  # ">" and "<", the point towards the nose
        for i in range(17):
            t = i / 8.0 - 1.0
            shut.append(Vector(out) + Vector((s * (0.27 * math.sqrt(t * t + CORNER) - 0.17), 0.0, 0.2 * t - 0.02)))
        thick = [0.0082 * (0.45 + 0.55 * math.sin(math.pi * (i + 1) / 18)) for i in range(17)]
        line = k.tube(k.curve_on(bvh, shape.HEAD, shut, lift=0.0015), thick, 8)
        parts[f"shut.{side}"] = [k.part(f"Shut{side}", line, mats["M_Dark"], smooth=True, label=f"{k.side(s)} eye", group="Eyes")]
    smile, radii = [], []
    for i in range(25):
        a = math.radians(-66 + i * 132 / 24)
        smile.append(Vector((0.385 * math.sin(a) + 0.015, -1.0, -0.29 - 0.2 * math.cos(a) + 0.045 * math.sin(a))))  # a little higher on its left
        radii.append(0.0047 * max(0.02, math.sin(math.pi * i / 24)) ** 0.55)
    parts["smile"] = [k.part("Smile", k.tube(k.curve_on(bvh, shape.HEAD, smile, lift=0.0002), radii, 8), mats["M_Dark"], smooth=True, label="Mouth")]
    hit, n = k.surface(bvh, shape.HEAD, MOUTH_OUT)
    turn = k.frame_to(n, Vector((0, 0, 0))).to_3x3()
    parts["oh"] = [k.part("Oh", k.ellipsoid(hit - n * 0.004, Vector((0.02, 0.024, 0.0095)), (16, 8), turn), mats["M_Mouth"], smooth=True,
                          label="Mouth")]
    parts["laugh"] = laugh(bvh, mats)
    for bone, way in HIDE.items():
        if not bone.startswith(("eye", "smile")):
            for ob in parts[bone]:
                ob.data.transform(Matrix.Translation(way))
                ob.data.color_attributes.new(k.PART_PAINT, "FLOAT_COLOR", "POINT").data.foreach_set("color", [1.0] * (4 * len(ob.data.vertices)))
    waits_inside(bvh, parts)
    return parts


def laugh(bvh, mats: dict) -> list:
    """Its open, laughing mouth: one dark "D" lying on its back, corners up, a small tongue low inside it. The kit's open_smile() draws a lip
    line on top and a tongue as wide as the mouth: at fight distance that is a moustache over red lips."""
    hit, n = k.surface(bvh, shape.HEAD, MOUTH_OUT)
    turn = k.frame_to(n, Vector((0, 0, 0))).to_3x3()
    across, up, wide, high = turn.col[0], turn.col[1], 0.036, 0.034
    opening = k.ellipsoid(Vector(), Vector((wide, high, 0.01)), (28, 12))
    for v in opening.verts:
        x, y, z = v.co
        y = (y if y < 0.0 else 0.1 * y) + 0.3 * high * (x / wide) ** 2 + 0.25 * high
        v.co = hit + across * x + up * y + n * z
    k.on_skin(bvh, shape.HEAD, opening, n, front=0.003, back=-0.004)
    tongue = k.ellipsoid(hit - up * 0.42 * high, Vector((0.018, 0.0085, 0.01)), (16, 8), turn)
    k.on_skin(bvh, shape.HEAD, tongue, n, front=0.005, back=-0.002)
    return [faced_out(k.part("Mouth", opening, mats["M_Mouth"], smooth=True, label="Mouth")),
            faced_out(k.part("Tongue", tongue, mats["M_Tongue"], smooth=True, label="Mouth"))]


def faced_out(ob) -> bpy.types.Object:
    """The closed part with its faces outwards. k.part() guesses that from the face furthest from the middle, which on a flat mouth with a
    steep rim can be the wrong one: the game then leaves out its front, and only the tongue shows."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    inwards = bm.calc_volume(signed=True) < 0.0
    bm.free()
    if inwards:
        ob.data.flip_normals()
    return ob


def waits_inside(bvh, parts: dict) -> None:
    """Fails the build when a face part not in use would show through the skin (a HIDDEN too small for it)."""
    for bone, obs in parts.items():
        out = HIDE[bone] if bone.startswith(("eye", "smile")) else Vector()  # the others are already moved in
        for ob in obs:
            for v in ob.data.vertices:
                at, n, _, _ = bvh.find_nearest(v.co + out)
                if (v.co + out - at).dot(n) > -0.001:
                    raise ValueError(f"{ob.name}: shows through the skin while it waits (HIDDEN of '{bone}' is too small)")


HIDE = {**{f"{part}.{side}": -shape.sx(shape.EYE_OUT, s).normalized() * HIDDEN[part] for part in ("eye", "shut")
           for s, side in ((1, "L"), (-1, "R"))},
        **{part: -MOUTH_OUT * HIDDEN[part] for part in ("smile", "oh", "laugh")}}  # {bone: the way in, behind the skin}


def outwards(bone: str) -> Vector:
    """The way a waiting face part comes out, PROUD of its place."""
    return -HIDE[bone] * (1.0 + PROUD / HIDE[bone].length)


BLEND = 3.6  # frames the game takes to blend a knock in (TitanModel.BLENDS, 0.12 s; test_vinelet.gd checks the two together)
# How large the first keys of a strike and a knock are: 1.0 is as ATTACK_KEYS and HIT_KEYS have them, about twice their natural size.
WOUND = {"attack": 0.75, "hit": 0.6}


def ahead(frame: float) -> float:
    """How far past its place a face part is keyed in a knock's first frames: the game shows only a share of them (BLEND), so the new
    face is there by the third frame; a little short of it (0.93), for between two keys it comes out further than on them."""
    return max(1.0, min(3.0, 0.93 * BLEND / max(1.0, frame)))


def face(shut: bool = False, mouth: str = "smile", share: float = 1.0) -> dict:
    """Bone moves for a face: eyes open or squeezed `shut`, and one of the mouths "smile", "oh", "laugh" (`share` of
    the way out: to bring it out over a few frames, or ahead())."""
    loc = {}
    if shut:
        for side in "LR":
            loc[f"eye.{side}"], loc[f"shut.{side}"] = HIDE[f"eye.{side}"] * share, outwards(f"shut.{side}") * share
    if mouth != "smile":
        loc["smile"], loc[mouth] = HIDE["smile"] * share, outwards(mouth) * share
    return {bone: tuple(way) for bone, way in loc.items()}


# ---- 4. skeleton and weights -----------------------------------------------------------------
TAIL_STOPS = [0.0, 0.16, 0.34, 0.5, 0.68, 1.0]  # where along the tail each bone starts
TAILS = [f"tail.{i}" for i in range(1, 6)]


# its right arm turns where it leaves the body, this far on from its root inside: turned further in, it drags the skin of its side along
ARM_OUT = 0.3


def skeleton() -> tuple:
    path = shape.tail_path()
    joints = [tuple(path[round(t * (len(path) - 1))]) for t in TAIL_STOPS]
    h, r = shape.HEAD, shape.TAIL_ROOT
    extra = [("lock.1", tuple(h + Vector((0.08, 0.11, 0.1))), tuple(h + Vector((0.17, 0.15, 0.03))), "head"),
             ("lock.2", tuple(h + Vector((0.17, 0.15, 0.03))), tuple(h + Vector((0.12, 0.13, -0.09))), "lock.1"),
             ("sprout", tuple(r + Vector((0.1, 0.066, -0.045))), tuple(r + Vector((0.172, 0.05, 0.0))), "tail.1")]
    for s, side in ((1, "L"), (-1, "R")):
        wrist, tip = shape.ARMS[s][2:]
        for name, y in (("a", -0.04), ("b", 0.04)):
            extra.append((f"fan.{side}.{name}", tuple(wrist.lerp(tip, 0.2)), tuple(tip + Vector((0, y, 0.02))), f"hand.{side}"))
    for bone, way in HIDE.items():
        extra.append((bone, tuple(h), tuple(h - way), "head"))
    specs, legs = k.biped_bones(shape.SPINE, shape.ARMS[1], shape.LEG, joints, extra)
    arm = [shape.ARMS[-1][0].lerp(shape.ARMS[-1][1], ARM_OUT), *shape.ARMS[-1][1:]]
    right = {f"{bone}.R": (tuple(a), tuple(b)) for bone, a, b in zip(("upperarm", "forearm", "hand"), arm, arm[1:])}
    return [(name, *right.get(name, (head, tail)), parent) for name, head, tail, parent in specs], legs  # its right arm is not its left one mirrored


SPECS, LEGS = skeleton()
FLOOR = 0.02  # how high the tip of a foot's bone is when the foot stands (m)
GROUND = 0.0215  # a foot is held from the frame its tip comes this low: caught any higher, it would stand in the air
ARM_SKIN = (0.026, 0.042)  # metres off an arm's middle line: what is still arm, and what is wholly body
SOFT_SHOULDER = 5  # rounds the change-over from body to arm is smoothed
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
LOCK_RIDE = [(0.0, "head"), (0.34, "head"), (0.49, "lock.1"), (0.63, "lock.2"), (0.77, "neck")]  # and from there on with the skin under it
# with the rolls beside it, or a gap opens as the head turns
WOOD_RIDE = [(0.0, "head"), (0.16, "head"), (0.3, "lock.1"), (0.42, "lock.2"), (0.54, "neck")]


def free_arms(body) -> None:
    """Skin of its sides does not follow its arms, and each shoulder bends softly: heat weights reach far down the slim body (a raised
    arm would draw up a web there) and change over within a centimetre at the arm's root (it would tear like paper)."""
    names = {g.index: g.name for g in body.vertex_groups}
    arms = ("upperarm", "forearm", "hand")
    near = [[] for _ in body.data.vertices]
    for e in body.data.edges:
        a, b = e.vertices
        near[a].append(b)
        near[b].append(a)
    for s, side in ((1, "L"), (-1, "R")):
        shoulder, elbow = shape.ARMS[s][:2]
        way = (elbow - shoulder).normalized()
        held = [{names[g.group]: g.weight for g in v.groups if g.weight > 0.0} for v in body.data.vertices]
        own = [sum(w for b, w in h.items() if b.startswith(arms) and b.endswith(side)) for h in held]
        share = []
        for v, w in zip(body.data.vertices, own):
            along = (v.co - shoulder).dot(way)
            off = (v.co - shoulder - way * along).length
            root = k.smoothstep(0.0, 0.055, along) * k.smoothstep(ARM_SKIN[1], ARM_SKIN[0], off)
            share.append(w if along > 0.095 else min(w, root))
        for _ in range(SOFT_SHOULDER):
            share = [0.5 * x + 0.5 * sum(share[j] for j in n) / len(n) if n and 0.0 < own[i] else x for i, (x, n) in enumerate(zip(share, near))]
        for v, h, w, now in zip(body.data.vertices, held, own, share):
            rest = sum(x for b, x in h.items() if not b.startswith(arms))
            if w > 0.0 and rest > 0.001 and abs(now - w) > 0.0001:
                for bone, x in h.items():
                    if bone.startswith(arms) and bone.endswith(side):
                        body.vertex_groups[bone].add([v.index], x * now / w, "REPLACE")
                    elif not bone.startswith(arms):
                        body.vertex_groups[bone].add([v.index], x * (rest + w - now) / rest, "REPLACE")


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
                near, stops = trunk(v.co), LOCK_RIDE if ride == "locks" else WOOD_RIDE
                own, share = between(stops, t), k.smoothstep(stops[-1][0], stops[-1][0] + 0.14, t)
                w = {b: own.get(b, 0.0) * (1.0 - share) + near.get(b, 0.0) * share for b in {*own, *near}}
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
    """Two springy breaths, swaying like a vine in a light wind; everything loose (leaf hands, hair, tail curl) follows a beat
    late. On the second breath its curly tail unwinds, reaches up and snatches a snack out of the air: it looks round at it,
    rustles the leaves of its left hand and laughs."""
    w = 2 * math.pi * t
    b, look, rustle = math.sin(2 * w), beat(t, 0.62, 0.24), beat(t, 0.72, 0.15)
    reach, grab = beat(t, 0.54, 0.15), beat(t, 0.68, 0.12)
    shiver = rustle * math.sin(2 * math.pi * 12 * t)
    rot = {
        "hips": (0, 1.5 * math.sin(w), 2.0 * math.sin(w - 0.3)),
        "spine": (3.0 * b, 7.0 * math.sin(w - 0.2), 0),
        "chest": (-3.8 * math.sin(2 * w - 0.3), -8.5 * math.sin(w - 0.5), 4.0 * math.sin(w)),
        "neck": (2.0 * math.sin(2 * w - 0.6), 2 * look, 0),
        "head": (2.5 * math.sin(2 * w - 1.0) - 4 * look, 4.0 * math.sin(w - 0.9) + 9 * look, 4.0 * math.sin(w) + 10 * look),
        "lock.1": (3.5 * math.sin(2 * w - 1.8), 3.0 * math.sin(w - 1.5) - 5 * beat(t, 0.68, 0.24), 0),
        "lock.2": (5.0 * math.sin(2 * w - 2.5), 4.0 * math.sin(w - 2.1) - 6 * beat(t, 0.72, 0.24), 0),
        "sprout": (0, 9.0 * math.sin(2 * w - 1.6), 0),
    }
    for side, s in (("L", 1), ("R", -1)):
        late = 0.35 * (s < 0)
        lift = -16 * rustle if s > 0 else 0.0  # down and away from its cheek, its head leans over to look
        rot[f"upperarm.{side}"] = (0, -s * (6 * math.sin(2 * w - 0.7 - late) + 0.7 * lift), s * 5 * math.sin(w - 0.6 - late))
        rot[f"forearm.{side}"] = (0, -s * (9 * math.sin(2 * w - 1.3 - late) + lift), 0)
        rot[f"hand.{side}"] = (6 * math.sin(w - 1.3 - late) + (5 * shiver if s > 0 else 0), -s * 11 * math.sin(2 * w - 1.9 - late), 0)
        open_ = 5 * math.sin(2 * w - math.pi) + (7 * shiver if s > 0 else 0)
        rot[f"fan.{side}.a"], rot[f"fan.{side}.b"] = (open_, 0, 0), (-open_, 0, 0)
    for i, bone in enumerate(TAILS, start=1):  # the curl winds up and lets go
        snatch = (-28.0 if i == 1 else 4.0 + 5.0 * i) * reach - (6.0 if i == 1 else 3.0 * i) * grab
        rot[bone] = (0, (1.5 + 1.3 * i) * math.sin(2 * w - 0.55 * i) * (1.0 - max(reach, grab)) + snatch, 4.5 * math.sin(w - 0.6 * i) if i < 3 else 0)
    loc = {"hips": (0.004 * math.sin(w), 0, -0.008 * (1 - math.cos(2 * w)) / 2),
           **face(mouth="laugh", share=k.smoothstep(0.58, 0.64, t) * k.smoothstep(0.84, 0.78, t))}
    return curled(rot), loc, {}


def legs(left: float, right: float, up: str = "", fold: float = 0.0, tilt: float = 0.0) -> dict:
    """Legs bent under it: degrees each thigh comes forward, its shin back by half as much again (or by `fold`: the foot `up`, "L" or
    "R", is in the air), the foot level (with the hips leaning `tilt` forwards
    too: a foot that lands on its toe is held a little off the ground). The knee of a leg that is only pushed down could give way backwards."""
    rot = {}
    for side, thigh in (("L", left), ("R", right)):
        shin = fold if side == up else 1.5 * thigh
        rot[f"thigh.{side}"], rot[f"shin.{side}"], rot[f"foot.{side}"] = (-thigh, 0, 0), (shin, 0, 0), (thigh - shin - tilt, 0, 0)
    return rot


TAIL_TURN = math.radians(shape.TAIL_TURN)


def curled(rot: dict) -> dict:
    """A tail bone's second angle winds the curl in its own upright plane, which stands TAIL_TURN from the body's."""
    tail = {b: (rot[b][0] - math.sin(TAIL_TURN) * rot[b][1], math.cos(TAIL_TURN) * rot[b][1], rot[b][2]) for b in TAILS if b in rot}
    return {**rot, **tail}


def bud(amount: float) -> dict:
    """Both leaf hands drawn tight (amount above 0, degrees; they are buds, so little is left to close) or thrown open (below 0)."""
    amount *= 0.35 if amount > 0 else 1.5
    return {f"fan.{s}.{n}": (amount * (-1 if n == "a" else 1), 0, 0) for s in "LR" for n in "ab"}  # "a" the front leaves, "b" the back ones


ATTACK_FRAMES = 44
LASH, CRACK = 9, 22  # the frames its arm and then its tail strike: 0.3 s in, when a fight's hit lands (FightFx.MOVE_TIME), and
# 0.73 s in, when the player's own Vine Lash does (FightShows.power_move)
WHIP = ({"hips": (4, 4, -14), "spine": (5, 5, -18), "chest": (4, 5, -18), "neck": (0, -2, 16), "head": (-5, -4, 34), "upperarm.R": (0, 10, -28),
         "forearm.R": (0, 16, -20), "hand.R": (0, 16, -20), "upperarm.L": (0, 16, 42), "forearm.L": (0, 10, 12), "hand.L": (0, 6, 6),
         "tail.1": (0, -46, -64), "tail.2": (0, 6, -28), "tail.3": (0, 36, 0), "tail.4": (0, 46, 0), "tail.5": (0, 52, 0), "sprout": (0, 34, 0)},
        # the tail drawn out long at its foe, its left arm thrown back out of the way
        {"hips": (0.005, 0.002, -0.022)}, {"tail.2": 1.12, "tail.3": 1.16})
ATTACK_KEYS = [  # vine lash, one-two: it coils away from its foe, steps into it and the arm whips round, the leaves burst open; it steps back
    # unwinding, and its curly tail cracks round too; then a hop for joy. The wind-up is keyed large: scaled_start() turns it down (WOUND)
    (0, {}, {}, {}),
    (4, {"hips": (-6, 0, -15), "spine": (-14, -7, -30), "chest": (-14, -6, -36), "neck": (5, 0, 20), "head": (12, 0, 36), "upperarm.R": (0, 34, -52),
         "forearm.R": (0, 24, -40), "hand.R": (0, 18, -44), "upperarm.L": (0, 26, -34), "forearm.L": (0, 16, -20), **bud(22), **legs(46, 48),
         "tail.1": (0, -6, 14), "tail.2": (0, -12, 6), "tail.3": (0, -16, 0), "tail.4": (0, -20, 0), "tail.5": (0, -24, 0), "sprout": (0, -24, 0)},
     {"hips": (0.006, 0.03, -0.052)}, {}),
    (7, {"hips": (3, 0, 4), "spine": (8, 2, 10), "chest": (10, 2, 16), "neck": (-2, 0, -8), "head": (-6, 0, -12), "upperarm.R": (0, 4, 40),
         "forearm.R": (0, 2, -30), "hand.R": (0, 4, -50), "upperarm.L": (0, 8, 14), "forearm.L": (0, 6, 8), **bud(12), **legs(24, 82, "R", 114),
         "tail.1": (0, -4, 10), "tail.2": (0, -8, 4), "tail.3": (0, -14, 0), "tail.4": (0, -20, 0), "tail.5": (0, -26, 0), "sprout": (0, -16, 0)},
     {"hips": (0.004, -0.018, -0.006), "forearm.R": (-0.016, 0, 0), "hand.R": (-0.016, 0, 0)}, {}),
    (LASH, {"hips": (7, 0, 12), "spine": (13, 5, 23), "chest": (14, 4, 29), "neck": (-5, 0, -20), "head": (-14, 0, -40), "upperarm.R": (0, 30, 58),
            "forearm.R": (0, -6, 18), "hand.R": (0, -26, -8), "upperarm.L": (0, 18, 32), "forearm.L": (0, 12, 14), **bud(-26),
            **legs(30, 34, "R", 36, tilt=7),
            "tail.1": (0, -4, 12), "tail.2": (0, 6, 10), "tail.3": (0, 8, 0), "tail.4": (0, 4, 0), "tail.5": (0, -6, 0), "sprout": (0, 16, 0)},
     {"hips": (-0.004, -0.066, -0.042), "forearm.R": (-0.02, 0, 0), "hand.R": (-0.022, 0, 0)}, {"hand.R": 1.24}),
    (13, {"hips": (7, 0, 14), "spine": (13, 5, 26), "chest": (13, 3, 33), "neck": (-4, 0, -22), "head": (-12, 0, -44), "upperarm.R": (0, 20, 58),
          "forearm.R": (0, 2, 50), "hand.R": (0, -4, 42), "upperarm.L": (0, 20, 44), "forearm.L": (0, 12, 20), **bud(-14),
          **legs(32, 38, "R", 42, tilt=7),
          "tail.1": (0, -4, 20), "tail.2": (0, -6, 14), "tail.3": (0, -12, 0), "tail.4": (0, -18, 0), "tail.5": (0, -22, 0), "sprout": (0, 24, 0)},
     {"hips": (-0.004, -0.054, -0.046), "forearm.R": (-0.014, 0, 0), "hand.R": (-0.016, 0, 0)}, {"hand.R": 1.12}),
    (16, {"hips": (2, 0, 6), "spine": (4, 0, 8), "chest": (3, 0, 10), "neck": (0, 0, -6), "head": (-3, 0, -14), "upperarm.R": (0, 4, 40),
          "forearm.R": (0, 12, 10), "hand.R": (0, 10, 0), "upperarm.L": (0, 4, 40), "forearm.L": (0, 0, 16), **bud(8), **legs(24, 74, "R", 112),
          "tail.1": (0, -18, 16), "tail.2": (0, -8, 14), "tail.3": (0, -16, 0), "tail.4": (0, -23, 0), "tail.5": (0, -28, 0), "sprout": (0, 0, 0)},
     {"hips": (0.004, -0.016, -0.008)}, {}),
    (19, {"hips": (0, 0, 4), "spine": (2, 0, 4), "chest": (0, 0, 6), "neck": (0, 0, -4), "head": (-2, 0, -8), "upperarm.R": (0, 0, 2),
          "forearm.R": (0, 12, 2), "hand.R": (0, 10, -10), "upperarm.L": (0, -8, 42), "forearm.L": (0, -4, 16), **bud(14), **legs(42, 42),
          "tail.1": (0, -24, 12), "tail.2": (0, -10, 14), "tail.3": (0, -18, 0), "tail.4": (0, -26, 0), "tail.5": (0, -32, 0), "sprout": (0, -18, 0)},
     {"hips": (0, 0.004, -0.044)}, {}),
    (CRACK, {**WHIP[0], **bud(-22), **legs(30, 36)}, *WHIP[1:]),
    (24, {**WHIP[0], **bud(-10), **legs(32, 38)}, *WHIP[1:]),  # held for a moment, so it can be read
    (27, {"hips": (3, 3, -12), "spine": (6, 4, -14), "chest": (5, 4, -14), "neck": (0, -2, 12), "head": (-4, -4, 26), "upperarm.R": (0, 4, -16),
          "forearm.R": (0, 0, -8), "hand.R": (0, -4, -4), "upperarm.L": (0, 4, 30), "forearm.L": (0, 6, 12), **bud(12), **legs(46, 46),
          "tail.1": (0, -36, -32), "tail.2": (0, 0, -14), "tail.3": (0, 4, 0), "tail.4": (0, -10, 0), "tail.5": (0, -20, 0), "sprout": (0, -14, 0)},
     {"hips": (0.002, 0.002, -0.05)}, {}),
    (31, {"hips": (-2, -1, 3), "spine": (-6, -2, 4), "chest": (-6, -2, 6), "neck": (0, 0, -3), "head": (4, 8, -8), "upperarm.R": (0, 28, 10),
          "forearm.R": (0, 18, 6), "hand.R": (0, 14, 4), "upperarm.L": (0, -4, -10), "forearm.L": (0, -6, -4), "hand.L": (0, 8, 0), **bud(-16),
          **legs(40, 40, "L", 72), "shin.R": (72, 0, 0), "foot.R": (-32, 0, 0),
          "tail.1": (0, -14, -8), "tail.2": (0, -8, 6), "tail.3": (0, -16, 0), "tail.4": (0, -22, 0), "tail.5": (0, -28, 0), "sprout": (0, 16, 0)},
     {"hips": (0, 0.002, 0.044)}, {}),
    (35, {"hips": (2, 0, -2), "spine": (7, 1, -3), "chest": (6, 1, -4), "neck": (0, 0, 1), "head": (-5, -5, 4), "upperarm.R": (0, -7, 5),
          "forearm.R": (0, -7, 3), "hand.R": (0, -9, 0), "upperarm.L": (0, 15, 3), "forearm.L": (0, 13, 0), "hand.L": (0, 15, 0), **bud(12),
          **legs(36, 36, tilt=2),
          "tail.1": (0, -4, 9), "tail.2": (0, 5, -3), "tail.3": (0, 12, 0), "tail.4": (0, 17, 0), "tail.5": (0, 22, 0), "sprout": (0, -14, 0)},
     {"hips": (0, 0, -0.042)}, {}),
    (39, {"hips": (-1, 0, 1), "spine": (-3, -1, 1), "chest": (-3, -1, 2), "head": (3, 4, -2), "upperarm.R": (0, 9, 0), "forearm.R": (0, 10, 0),
          "hand.R": (0, 13, 0), "upperarm.L": (0, 2, 4), "forearm.L": (0, -2, 0), "hand.L": (0, -4, 0), **bud(-8), **legs(6, 6),
          "tail.1": (0, -3, -4),
          "tail.3": (0, -9, 0), "tail.4": (0, -13, 0), "tail.5": (0, -17, 0), "sprout": (0, 11, 0)}, {"hips": (0, 0, -0.003)}, {}),
    (44, {}, {}, {}),
]
# the hanging vines trail the chest (the head in a knock): frames late, shares of its lean and turn
LOOSE = {"lock.1": (2, -0.5, -0.45), "lock.2": (5, -0.8, -0.75)}


def scaled_start(keys: list, share: float) -> list:
    """The keys with the second one, the wind-up or the knock, at a `share` of its size; its legs stay, or a step would not clear the ground."""
    frame, rot, loc, scale = keys[1]
    rot = {bone: turn if bone.startswith(("thigh", "shin", "foot")) else tuple(share * x for x in turn) for bone, turn in rot.items()}
    return [keys[0], (frame, rot, loc, scale), *keys[2:]]


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    keys = scaled_start(ATTACK_KEYS, WOUND["attack"])
    rot, loc, scale = k.keyed(keys, frame)
    return k.follow(curled(rot), keys, frame, "chest", LOOSE), {**loc, **face(mouth="laugh" if 4 <= frame <= 34 else "smile")}, scale


HIT_FRAMES = 27
HIT_KEYS = [  # an "oof": knocked right back off balance, it staggers a step, eyes screwed up, its arms flung back and low; it bounces off its
    # own spring, folds over, steps up again and shakes its head clear, everything loose flying after. Its first key is large:
    # scaled_start() turns it down (WOUND)
    (0, {}, {}, {}),
    (4, {"hips": (-10, 0, 6), "spine": (-26, 6, 14), "chest": (-22, 5, 9), "neck": (-6, 0, 0), "head": (24, -14, -15), "upperarm.L": (0, 10, 16),
         "upperarm.R": (0, 8, -22), "forearm.L": (0, -10, 14), "forearm.R": (0, 14, -16), "hand.L": (0, -24, 12), "hand.R": (0, 26, -14), **bud(-26),
         "tail.1": (0, -8, 6), "tail.2": (0, 6, 6), "tail.3": (0, 16, 0), "tail.4": (0, 24, 0), "tail.5": (0, 32, 0), "sprout": (0, 32, 0),
         **legs(20, 38, "R", 88)}, {"hips": (0.006, 0.034, -0.004)}, {}),
    (7, {"hips": (-6, 0, 4), "spine": (-14, 3, 8), "chest": (-10, 3, 5), "neck": (-2, 0, 0), "head": (14, -6, -6), "upperarm.L": (0, 4, 12),
         "upperarm.R": (0, 4, -14), "forearm.L": (0, -8, 8), "forearm.R": (0, 10, -10), "hand.L": (0, -18, 8), "hand.R": (0, 20, -8), **bud(-10),
         "tail.1": (0, -12, 2), "tail.2": (0, 0, 2), "tail.3": (0, 4, 0), "tail.4": (0, 8, 0), "tail.5": (0, 14, 0), "sprout": (0, 10, 0),
         **legs(30, 14, "R", 46)}, {"hips": (0, 0.052, -0.034)}, {}),
    (11, {"hips": (2, 0, 0), "spine": (7, 0, -2), "chest": (6, 0, 0), "neck": (1, 0, 0), "head": (-3, 6, 4), "upperarm.L": (0, 16, 8),
          "upperarm.R": (0, -6, 6), "forearm.L": (0, 14, 6), "forearm.R": (0, -7, 4), "hand.L": (0, 18, 8), "hand.R": (0, -10, 0), **bud(14),
          "tail.1": (0, -10, 0), "tail.2": (0, -8, 0), "tail.3": (0, -14, 0), "tail.4": (0, -20, 0), "tail.5": (0, -24, 0), "sprout": (0, -20, 0),
          **legs(36, 18, "R", 58)}, {"hips": (0, 0.036, -0.044)}, {}),
    (14, {"hips": (1, 0, 0), "spine": (6, 2, 3), "chest": (4, 2, 4), "neck": (0, 0, 8), "head": (-3, 6, 18), "upperarm.L": (0, 12, 8),
          "upperarm.R": (0, -10, -4),
          "hand.L": (0, 14, 0), "hand.R": (0, -14, 0), **bud(-10), "tail.1": (0, -4, 6), "tail.3": (0, 8, 0), "tail.4": (0, 12, 0),
          "tail.5": (0, 15, 0),
          "sprout": (0, 16, 0), **legs(16, 52, "R", 112)}, {"hips": (0.006, 0.01, -0.004)}, {}),
    (17, {"spine": (5, -2, -4), "chest": (4, -2, -6), "neck": (0, 0, -8), "head": (0, -7, -20), "upperarm.L": (0, -12, -6), "upperarm.R": (0, 14, 6),
          "hand.L": (0, -15, 0), "hand.R": (0, 15, 0), **bud(8), "tail.1": (0, -2, -6), "tail.3": (0, -9, 0), "tail.4": (0, -13, 0),
          "tail.5": (0, -17, 0),
          "sprout": (0, -16, 0), **legs(26, 26)}, {"hips": (0, 0, -0.026)}, {}),
    (20, {"spine": (0, 2, 3), "chest": (0, 2, 4), "neck": (0, 0, 6), "head": (0, 5, 16), "upperarm.L": (0, 10, 3), "upperarm.R": (0, -10, -3),
          "forearm.L": (0, 7, 0), "forearm.R": (0, -7, 0), "hand.L": (0, 13, 0), "hand.R": (0, -13, 0), **bud(-8), "tail.1": (0, 0, 4),
          "tail.3": (0, 8, 0), "tail.4": (0, 12, 0), "tail.5": (0, 16, 0), "sprout": (0, 14, 0), **legs(8, 8)}, {"hips": (0, 0, -0.005)}, {}),
    (23, {"spine": (3, -2, -2), "chest": (3, -2, -3), "neck": (0, 0, -4), "head": (-3, -5, -12), "upperarm.L": (0, -4, -8), "upperarm.R": (0, 11, 0),
          "hand.L": (0, -8, -4), "hand.R": (0, 15, 0), "tail.3": (0, -10, 0), "tail.4": (0, -15, 0), "tail.5": (0, -20, 0),
          "sprout": (0, -16, 0), **bud(6), **legs(10, 10)}, {"hips": (0, 0, -0.008)}, {}),
    (27, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    keys = scaled_start(HIT_KEYS, WOUND["hit"])
    rot, loc, scale = k.keyed(keys, frame)
    return k.follow(curled(rot), keys, frame, "head", LOOSE), {**loc, **face(shut=1 <= frame <= 14, mouth="oh" if 1 <= frame <= 21 else "smile",
                                                                             share=ahead(frame))}, scale


WALK_FRAMES = 22


def walk_pose(t: float) -> tuple:
    """A happy march, leaning well into it: up on each foot and squashed as it lands, arms swept back and pumping, the hair, the
    leaves and the curly tail streaming behind and bobbing two or three frames after every step."""
    rot, loc, scale = k.biped_walk(t, swing=54, fold=124, bob=0.03, sink=0.022, sway=0.028)
    w = 2 * math.pi * t
    s, c = math.sin(w), math.cos(w)
    give = 13 * (1 - math.cos(2 * w)) / 2  # both knees give as a foot lands
    for side in "LR":
        for bone, turn in (("thigh", -give), ("shin", 2 * give), ("foot", -give)):
            rot[f"{bone}.{side}"] = (rot[f"{bone}.{side}"][0] + turn, 0, 0)
        knee = rot[f"thigh.{side}"]
        rot[f"thigh.{side}"] = (knee[0] - 14 * max(0.0, c if side == "L" else -c) ** 2, 0, 0)  # its legs are short: the knee comes right up
    rot["hips"], rot["spine"] = (4, 7 * c, 11 * s), (9 + 3 * math.cos(2 * w), -4 * c, -6 * s)  # rolling over the foot it stands on
    rot["chest"] = (8 + 3 * math.cos(2 * w - 0.4), -6 * c, -13 * s)
    rot["neck"] = (-6 + 4 * math.cos(2 * w - 0.8), 0, 3 * s)
    rot["head"] = (-10 - 4 * math.cos(2 * w - 1.2), 4 * math.cos(w - 0.6), 6 * s)
    rot["lock.1"], rot["lock.2"] = (
        (7 + 9 * math.cos(2 * w - 1.7), 5 * math.cos(w - 1.0), 0), (9 + 13 * math.cos(2 * w - 2.4), 7 * math.cos(w - 1.6), 0))
    for side, sign in (("L", 1), ("R", -1)):
        bounce = math.cos(2 * w - 1.0)
        rot[f"upperarm.{side}"] = (0, -sign * (6 * bounce) + 9 * c + (6 if side == "L" else 0), sign * (16 if side == "L" else 26) + 26 * s)
        rot[f"forearm.{side}"] = (0, -sign * 10 * math.cos(2 * w - 1.6), sign * 10 + 14 * math.sin(w - 0.5))
        rot[f"hand.{side}"] = (0, -sign * 13 * math.cos(2 * w - 2.2), sign * 12 + 16 * math.sin(w - 0.9))
        rot[f"fan.{side}.a"], rot[f"fan.{side}.b"] = (8 * math.cos(2 * w - 2.8), 0, 0), (-8 * math.cos(2 * w - 2.8), 0, 0)
    for i, bone in enumerate(TAILS, start=1):
        rot[bone] = (0, (2.0 + 1.8 * i) * math.cos(2 * w - 0.9 - 0.5 * i) - (6.0 if i == 1 else 1.0),
                     (8.0 if i == 1 else 4.0 if i == 2 else 0.0) - 16 * math.sin(w - 0.5 - 0.45 * i) * (i < 4))
    rot["sprout"] = (0, 14 * math.cos(2 * w - 2.0), 0)
    return curled(rot), loc, scale


# How long its body is drawn, a share: (frame, share), smoothed between; it grows as much slimmer or fatter, so it keeps its volume.
SQUASH = {
    "attack": [(0, 1.0), (4, 0.84), (7, 1.06), (9, 1.13), (13, 0.94), (19, 0.87), (22, 1.12), (27, 0.86), (31, 1.1), (35, 0.9), (39, 1.04),
               (44, 1.0)],
    "hit": [(0, 1.0), (4, 1.1), (7, 0.86), (11, 0.9), (14, 1.08), (17, 0.93), (20, 1.04), (23, 0.98), (27, 1.0)]}


def drawn(clip: str, frame: float) -> float:
    """The length of its body at a frame of a clip, a share of its length at rest."""
    if clip == "idle":  # its breath
        return 1.0 + 0.032 * math.sin(4 * math.pi * frame / IDLE_FRAMES - 0.4)
    if clip == "walk":  # flat as a foot lands, tall as it passes
        return 1.0 + 0.07 * math.cos(4 * math.pi * frame / WALK_FRAMES - 0.4)
    return k.spline([(f, {}, {}, {"spine": x}) for f, x in SQUASH[clip]], frame, "spine", 2)


def squash(rig) -> None:
    """Draws the body out and squashes it along its spine in every move, its volume kept (the kit's scale is the same all round)."""
    spine, active = rig.pose.bones["spine"], rig.animation_data.action
    for clip in ("idle", "attack", "hit", "walk"):
        rig.animation_data.action = bpy.data.actions[clip]
        for frame in range(int(bpy.data.actions[clip].frame_range[1]) + 1):
            long = drawn(clip, frame)
            wide = long ** -0.5
            spine.scale = (wide, long, wide)
            spine.keyframe_insert("scale", frame=frame, group=spine.name)
    rig.animation_data.action = active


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


def ride(rig: bpy.types.Object, name: str) -> float:
    """Its body rides over the leg it stands on: in the looping clip `name` the hips come down by as much as the lower one of its feet is
    still off the ground, so on every frame one of them stands. Gives back the most they came down (m)."""
    scene, hips = bpy.context.scene, rig.pose.bones["hips"]
    active, act = rig.animation_data.action, bpy.data.actions[name]
    rig.animation_data.action = act
    most = 0.0
    for f in range(int(act.frame_range[1]) + 1):
        scene.frame_set(f)
        feet = [rig.pose.bones[foot] for _, _, foot in LEGS]
        gap = min(foot.head.z - foot.bone.head_local.z for foot in feet)
        if gap > 0.0:
            hips.location += hips.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, 0.0, -gap))
            hips.keyframe_insert("location", frame=f, group="hips")
            most = max(most, gap)
    rig.animation_data.action = active
    scene.frame_set(0)
    return most


def clips(rig, body, tail: list) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    squash(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("the walk rides lower by up to (m):", round(ride(rig, "walk"), 4))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))
    knees_forward(rig, ["walk", "attack", "hit", "idle"])
    print("tail lifted off the ground (m):", keep_tail_up(rig, tail, ["walk", "attack", "hit", "idle"]))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Vinelet", shape.body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX, shape=sockets)
    print("folds ironed out:", k.iron_folds(body))
    pieces = shape.pieces(body, mats)
    names, rides = [ob.name for ob in pieces], [ob["ride"] for ob in pieces]
    counts = {n: sum(len(p.vertices) - 2 for p in ob.data.polygons) for n, ob in zip(names, pieces)}
    print("triangles: soft body", sum(len(p.vertices) - 2 for p in body.data.polygons), "pieces", sum(counts.values()), counts)
    join_pieces(body, pieces)
    ends = {"locks": (0.3, 0.001), "skin": (0.2, 0.3)}
    of = [rides[d.value - 1] if d.value else "" for d in body.data.attributes[PIECE].data]
    paint_by_kind(body, {i: ends[ride] for i, ride in enumerate(of) if ride in ends})
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.55, ao=0.7, top=0.28, rich=0.35)
    pieces = split_pieces(body, names)
    faces = build_face(body, mats)
    rig = k.build_rig("Vinelet", SPECS)
    k.skin_body(body, rig)
    k.merge_groups(body, {**{b: "hips" for b in TAILS + ["sprout"]}, "lock.1": "head", "lock.2": "head",
                          **{f"fan.{s}.{n}": f"hand.{s}" for s in "LR" for n in "ab"},
                          **{bone: "head" for bone in HIDE}})
    free_arms(body)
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
