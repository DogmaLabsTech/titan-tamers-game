"""Builds Mossling (the little moss sprite, Thornbeast's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_mossling.py -- \
      --out assets/titans/mossling.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py; its own shapes are in mossling_shape.py (body and moss) and mossling_gear.py (hat, sprout,
acorn, straps); the recipe is docs/titan-bar.md.

From the card: a pear of soft moss on two stubs of legs, yellow-green round the face and a cool dark green low down, clumps of
round tufts all round its outline; a big veined leaf for a hat, its brim down to the eyes, a sprout on top; brown eyes on
a pale yellow-green, peach cheeks, a small open smile; an acorn on its back like a school bag, a mitten at each strap. 0.71 m to
the sprout (Thornbeast, its next stage, is 1.3 times taller or more); front faces -Y.

Two pictures: the body's (`mossling-*`, material M_Body) and that of hat, sprout and acorn (`mossling-gear-*`, M_Gear).

Moves, sampled on every frame: `idle` (4 s: it breathes, looks about, hitches its acorn up), `attack` (1.2 s: it ducks under its
hat, hops and stamps with both feet, its arms flung forward: down at 0.30 s, when a strike lands), `hit` (0.8 s: bowled back
with its eyes screwed up, it shakes its head and hops back) and `walk` (0.8 s: a toddle, its hands on the straps). The body
squashes and stretches, its volume kept; the hat's brim, the sprout and the acorn come a beat late and swing out. The faces it only
makes in a move (screwed up eyes and a round mouth, stern brows) wait inside its head and slide out through the skin.
"""

import math
import os
import sys
from collections.abc import Callable

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mossling_gear as gear  # noqa: E402  (found next to this script)
import mossling_shape as shape  # noqa: E402
import nature_kit as nk  # noqa: E402
import relief_kit as rk  # noqa: E402
import titan_kit as k  # noqa: E402

TITAN_ID = "mossling"
GEAR_ID = "mossling-gear"
GEAR_SIZE = 1024  # pixels: at 512 its pieces lie under a pixel apart, and the cap's dull roughness bleeds onto the nut's edge; its normal map is half of it
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.03, 0.013, 0.003), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.006, 0.004, 0.003), 0.3, 0.0, 0.0),
    "M_Dark": ((0.035, 0.04, 0.008), 0.6, 0.0, 0.0),
    "M_Lid": ((0.085, 0.095, 0.018), 0.6, 0.0, 0.0),  # the line round its eyes: soft, or they stare
    "M_Mouth": ((0.075, 0.009, 0.007), 0.7, 0.0, 0.0),
    "M_Tongue": ((0.72, 0.13, 0.07), 0.5, 0.0, 0.0),
    "M_Strap": ((0.17, 0.062, 0.022), 0.6, 0.0, 0.0),
    "M_GearShape": ((0.5, 0.5, 0.5), 0.6, 0.0, 0.0),  # until its picture is baked
}
EYE_GROUND = (0.6, 0.64, 0.2)  # what other eyes have white: a pale yellow-green
# Linear, deeper than the card: the game's light lifts them back.
FACE = Vector((0.23, 0.28, 0.025))
BELLY = Vector((0.085, 0.2, 0.014))
LOW = Vector((0.018, 0.072, 0.024))
DEEP = Vector((0.012, 0.05, 0.012))  # under the brim, the straps and the acorn
BLUSH = (0.9, 0.3, 0.09)
LEAF = Vector((0.04, 0.15, 0.014))
LEAF_LIT = Vector((0.115, 0.29, 0.02))
LEAF_UNDER = Vector((0.022, 0.09, 0.016))
VEIN = (0.018, 0.09, 0.014)
SPROUT = Vector((0.09, 0.29, 0.015))
NUT = Vector((0.31, 0.105, 0.016))
NUT_SHINE = (0.8, 0.36, 0.1)
NUT_LOW = Vector((0.17, 0.042, 0.012))
CUP = Vector((0.16, 0.055, 0.017))


# ---- 1. what it wears: hat, sprout and acorn in one object with a picture of its own --------------------------------
CAP_ROUND = 15  # scales round the cap


def veins(hat) -> list:
    """The hat's midrib from front to back and its side veins, as lines on its upper face."""
    front, back = ([gear.hat_point(u, 0.94 * i / 12) for i in range(13)] for u in (0, 180))
    lines, skin, inside = [front, back], k.body_bvh(hat), Vector((0, 0, 0.44))
    for rib, at, u in ((front, 5, 40), (front, 1, 80), (back, 3, 120), (back, 7, 160)):  # each leaves the midrib at its point `at`
        for s in (1, -1):
            line = []
            for i in range(13):  # straight across, seen from inside the hat; found from outside, on its upper face
                way = (rib[at].lerp(gear.hat_point(s * u, 0.92), i / 12) - inside).normalized()
                line.append(k.surface(skin, inside + way * 0.5, -way)[0])
            lines.append(line)
    return lines


def cap_scales(co: np.ndarray, n: np.ndarray) -> np.ndarray:
    """The acorn's cap: diamond scales in crossing spirals, smaller towards the stem, each one's lower edge standing out."""
    off = co - np.array([gear.ACORN.x, gear.ACORN.y, gear.CAP_FROM])
    flat = np.hypot(off[:, 0], off[:, 1])
    down = np.arctan2(flat, off[:, 2])  # 0 at the stem, a right angle at the rim
    around, along = np.arctan2(off[:, 0], off[:, 1]), np.log(np.tan(np.clip(down, 0.05, 3.0) / 2.0))  # so every scale stays square
    a, b = (np.modf((around + s * along) * CAP_ROUND / (2.0 * np.pi) + 100.0)[0] for s in (1.0, -1.0))
    b = 1.0 - b
    edge = np.minimum(np.minimum(a, 1.0 - a), np.minimum(b, 1.0 - b))
    scale = rk.ease(0.0, 0.16, edge) * (0.62 + 0.38 * (a + b) / 2.0) - 0.55
    on_cap = rk.ease(0.0, 0.008, off[:, 2]) * rk.ease(0.024, 0.045, flat) * (flat < 0.18 - 0.55 * off[:, 2]) * (off[:, 2] < 0.15)
    return scale * 0.0038 * on_cap


def check_scales(others: list, acorn: bpy.types.Object) -> None:
    """Stops the build when the cap's scales would be pressed into anything but the cap: the pieces share one picture and lie close together."""
    stray = [v.co for ob in others for v in ob.data.vertices] + [v.co for v in acorn.data.vertices if v.co.z > 0.4 or v.co.z < gear.CAP_FROM - 0.002]
    co = np.array(stray)
    count = int((cap_scales(co, co) != 0.0).sum())
    if count:
        raise RuntimeError(f"the scales of the acorn's cap reach {count} points that are not on it")


def build_gear(straps: list, mats: dict, a) -> bpy.types.Object:
    """Paints and weighs each piece, joins them and bakes their picture."""
    mat = mats["M_GearShape"]
    hat = gear.hat(mat)
    sprout = gear.sprout(hat, mat)
    acorn = gear.acorn(mat)
    ties = gear.ties(straps, mat)

    def leaf(co: Vector, n: Vector) -> tuple:
        c = LEAF.lerp(LEAF_LIT, k.smoothstep(0.0, 0.9, n.z) * 0.7)
        return tuple(c.lerp(LEAF_UNDER, k.smoothstep(-0.05, -0.5, n.z)))

    def nut(co: Vector, n: Vector) -> tuple:
        return tuple(NUT.lerp(NUT_LOW, k.smoothstep(0.2, 0.1, co.z)))

    k.paint_fields(hat, leaf, lambda co, n: (1.0, 0.0, 0.0))
    k.paint_fields(sprout, lambda co, n: tuple(SPROUT.lerp(LEAF, k.smoothstep(0.66, 0.61, co.z))), lambda co, n: (0.6, 0.0, 0.0))
    k.paint_fields(acorn, lambda co, n: tuple(CUP) if co.z > gear.CAP_FROM else nut(co, n),
                   lambda co, n: (0.0, float(co.z > gear.CAP_FROM), float(co.z <= gear.CAP_FROM)))
    for tie in ties:
        k.paint_fields(tie, lambda co, n: tuple(SPROUT), lambda co, n: (0.6, 0.0, 0.0))
    brim = {s: (lambda co, s=s: k.smoothstep(0.13, 0.24, co.x * s)) for s in (1, -1)}
    for ob, weigh in ((hat, lambda co: {"brim.L": brim[1](co), "brim.R": brim[-1](co)}), (sprout, lambda co: {"sprout": 1.0}),
                      (acorn, lambda co: {"pack": 1.0}),
                      *((tie, lambda co, at=Vector(tie["knot"]): trunk(at)) for tie in ties)):  # stiff, with the strap under it
        for v in ob.data.vertices:
            weights = {b: w for b, w in weigh(v.co).items() if w > 0.0}
            weights["head"] = max(0.0, 1.0 - sum(weights.values()))
            for bone, w in weights.items():
                if w > 0.0:
                    (ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([v.index], w, "REPLACE")
    check_turned(hat, acorn)
    check_scales([hat, sprout] + ties, acorn)
    lines = veins(hat)
    k.join_all(hat, [sprout, acorn] + ties)
    hat.name = "Gear"
    relief = rk.together(rk.folds(lines, width=0.006, depth=0.0022, lip=0.7, where=lambda co, n: rk.ease(-0.1, 0.2, n[:, 2])), cap_scales)
    k.bake_body(hat, GEAR_ID, shade_gear, a.blend_dir, min(GEAR_SIZE, a.texture_size), roughness=0.55, ao=0.5, top=0.05, relief=relief)
    hat.data.materials[0].name = "M_Gear"  # the kit names every baked skin M_Body, and the body's own comes next
    white(hat)
    return hat


def shade_gear(sh: k.Shader) -> None:
    """Leaf waxy with dark veins between light edges, the cap dull and rough, the nut polished."""
    leaf, cap, nut = (sh.edge(i, 0.3) for i in range(3))
    groove = sh.groove(-0.25, -0.8)
    sh.tint(sh.math("MULTIPLY", groove, leaf), VEIN, 0.6)
    sh.tint(sh.math("MULTIPLY", groove, cap), tuple(CUP * 0.35), 0.85)
    sh.noise(nut, size=0.03, amount=0.14, stretch=(1.0, 1.0, 0.12))  # the grain runs down the nut
    for s in (1, -1):  # the shine the card paints on it, under the cap's rim, on both sides
        way = Vector((0.75 * s, 0.66, 0.0))
        sh.tint(sh.oval(Vector((gear.ACORN.x, gear.ACORN.y, 0.205)) + way * 0.121, way, (0.014, 0.03), soft=0.8), NUT_SHINE, 0.6)
    sh.noise(leaf, size=0.02, amount=0.1)
    sh.rough(cap, 0.92)
    sh.rough(nut, 0.18)


def white(ob) -> None:
    """Its picture has all its shade: the kit's contact shade stays off it."""
    ob.data.color_attributes.new(k.PART_PAINT, "FLOAT_COLOR", "POINT").data.foreach_set("color", [1.0] * (4 * len(ob.data.vertices)))


MOST_SIDE, MOST_UP = 42, 22  # how far a fight turns the head (degrees; scripts/battle/titan_gaze.gd), half on the neck, half on the head
MOST_CUT = 0.004  # metres the hat may press into the acorn then


def check_turned(hat, acorn) -> None:
    """Stops the build when the hat cuts into the acorn with the head turned as far as a fight turns it."""
    tree, neck, head = k.body_bvh(acorn), Vector(SPINE[3]), Vector(SPINE[4])
    for x, z in ((0, MOST_SIDE), (0, -MOST_SIDE), (MOST_UP, 0), (-MOST_UP, 0)):
        turn = Euler((math.radians(x / 2), 0, math.radians(z / 2))).to_matrix()
        joint = neck + turn @ (head - neck)
        cut = 0.0
        for v in hat.data.vertices:
            at = joint + turn @ (neck + turn @ (v.co - neck) - joint)
            skin, n, _, _ = tree.find_nearest(at)
            cut = max(cut, (skin - at).dot(n))
        print(f"head turned {x}, {z}: the hat presses {cut * 1000:.1f} mm into the acorn")
        if cut > MOST_CUT:
            raise RuntimeError(f"the hat cuts {cut:.3f} m into the acorn with the head turned {x}, {z} degrees")


# ---- 2. the moss ------------------------------------------------------------------------------
def covered(parts: list, reach: float = 0.1) -> Callable:
    """How much of the sky over a point of the skin what it wears takes away (0 to 1): the crease shade the kit bakes sees
    one object at a time."""
    trees = [k.body_bvh(ob) for ob in parts]
    rays = [Vector((math.cos(a) * r, math.sin(a) * r, z)) for z, r, count in ((0.93, 0.37, 5), (0.7, 0.71, 8), (0.35, 0.94, 11))
            for a in (2 * math.pi * i / count + z for i in range(count))]

    def share(co: Vector, n: Vector) -> float:
        turn = k.frame_to(n, Vector((0, 0, 0))).to_3x3()
        shut = 0.0
        for ray in rays:
            way = turn @ ray
            near = min((hit[3] for hit in (tree.ray_cast(co + n * 0.002, way, reach) for tree in trees) if hit[0] is not None), default=reach)
            shut += (1.0 - near / reach) * ray.z
        return min(1.0, shut / sum(r.z for r in rays) * 1.5)
    return share


def moss_colour(under: Callable) -> Callable:
    def base(co: Vector, n: Vector) -> tuple:
        c = LOW.lerp(BELLY, 0.35 + 0.65 * k.smoothstep(0.03, 0.2, co.z))
        return tuple(c.lerp(DEEP, 0.7 * under(co, n)))
    return base


def moss_zones(co: Vector, n: Vector) -> tuple:
    """Soft fields for shade_moss(): how much of the pale face (first) and of the dark underneath (second) reaches here."""
    # The face ends beside the eyes. Measured round the body, not by the way the skin faces: every tuft on its temples would be half face, half moss.
    round_it = math.degrees(math.atan2(abs(co.x), -co.y))
    return (k.smoothstep(0.29, 0.405, co.z) * k.smoothstep(76, 54, round_it), k.smoothstep(0.205, 0.06, co.z), 0.0)


def ragged(sh: k.Shader, field: bpy.types.NodeSocket, size: float, amount: float) -> bpy.types.NodeSocket:
    """A soft field cut off along a broken, wavy line: islands and bays about `size` metres wide."""
    n = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    n.inputs["Detail"].default_value = 1.5
    sh.link(sh.scaled_pos(1.0 / size), n.inputs["Vector"])
    return sh.ramp(sh.math("ADD", field, sh.math("MULTIPLY", sh.math("SUBTRACT", n.outputs["Fac"], 0.5), amount)), 0.44, 0.56)


def shade_moss(sh: k.Shader) -> None:
    """The tufts: a deeper green at the root and under each, a light tip; pale dabs, a fine fluff over all, two soft cheeks. The pale face and the dark underneath end in ragged
    edges, as on the card: no line round the body."""
    sh.tint(ragged(sh, sh.masks[0], 0.045, 0.9), tuple(FACE), 0.94)
    sh.tint(sh.groove(-0.02, -0.6), tuple(BELLY), 0.9)  # the pale face's yellow, only darkened, would be brown
    sh.tint(ragged(sh, sh.masks[1], 0.045, 1.2), tuple(LOW), 0.8)
    sh.colour = sh.mix(sh.colour, sh.hue_sat(sh.colour, 0.03, 1.1, 0.55), sh.math("MULTIPLY", sh.groove(-0.02, -1.0), 0.85))
    sh.colour = sh.mix(sh.colour, sh.hue_sat(sh.colour, -0.012, 1.0, 1.5), sh.math("MULTIPLY", sh.ramp(sh.relief, 0.05, 1.0), 0.75))
    sh.noise(1.0, size=0.016, amount=0.12)
    sh.noise(1.0, size=0.005, amount=0.2, depth=0.0003)  # deeper, and the noon sun streaks the face with it
    for s in (1, -1):
        sh.tint(sh.oval(BLUSH_AT[s][0], BLUSH_AT[s][1], (0.027, 0.02), soft=0.8), BLUSH, 0.95)
    sh.fuzz(1.0)


def raise_arms(body, up: float) -> None:
    """Moves the arms `up` metres: out of the way for the bake, or their shade stays on the belly when they lift."""
    for v in body.data.vertices[body["arms_from"]:]:
        v.co.z += up
    body.data.update()


BLUSH_AT: dict = {}  # {side: (point, way it faces)}, found on the skin before the bake
BLUSH_OUT = Vector((0.72, -1.0, -0.235))


# ---- 3. the face ------------------------------------------------------------------------------
HIDDEN = {"wince": 0.0145, "oof": 0.005, "brow": 0.03}  # metres behind its place that a face waits inside the head
SUNK = 0.02  # how far the eyes and the smile sink for the wince. The game blends a hit in over 0.12 s: halfway, one of the two always shows


def smile(bvh, inside: Vector, way: Vector, mats: dict) -> list:
    """One open, smiling mouth: its top edge curves up into the corners, a round chin below, the tongue inside, a dark line over it."""
    at, n = k.surface(bvh, inside, way)
    across = (Vector((1, 0, 0)) - n * n.x).normalized()
    up = n.cross(across) if n.cross(across).z > 0 else -n.cross(across)
    wide, high, corner = 0.027, 0.021, 0.008

    def top(a: float) -> float:
        return corner * abs(a) ** 2.2

    def bottom(a: float) -> float:
        return corner - (corner + high) * max(0.0, 1 - a * a) ** 0.55

    def on(a: float, z: float, proud: float) -> Vector:
        p, m = k.surface(bvh, inside, at + across * (a * wide) + up * z - inside)
        return p + m * proud

    def sheet(name: str, reach: float, upper, lower, proud: float, deep: float, mat: str) -> bpy.types.Object:
        """The space between two curves as a closed plate, from `deep` in the skin to `proud` of it. No two plates share a depth: they
        would flicker."""
        bm = bmesh.new()
        n_a, n_z = 16, 5
        front, back = ([[bm.verts.new(on(a, upper(a) + (lower(a) - upper(a)) * j / n_z, lift)) for j in range(n_z + 1)]
                        for a in (reach * (2 * i / n_a - 1) for i in range(n_a + 1))] for lift in (proud, -deep))
        for i in range(n_a):
            for j in range(n_z):
                for side, turn in ((front, 1), (back, -1)):
                    bm.faces.new((side[i][j], side[i][j + 1], side[i + 1][j + 1], side[i + 1][j])[::turn])
        rim = [(i, 0) for i in range(n_a)] + [(n_a, j) for j in range(n_z)] + [(i, n_z) for i in range(n_a, 0, -1)] + [(0, j) for j in range(n_z, 0, -1)]
        for (i, j), (p, q) in zip(rim, rim[1:] + rim[:1]):
            bm.faces.new((front[i][j], front[p][q], back[p][q], back[i][j]))
        return k.part(name, bm, mats[mat], smooth=True, label="Mouth")
    parts = [sheet("Mouth", 0.985, top, bottom, 0.0022, 0.004, "M_Mouth"),
             sheet("Tongue", 0.52, lambda a: high * (-0.46 - 0.35 * a * a), lambda a: bottom(a) + 0.0026, 0.0038, 0.007, "M_Tongue")]
    # The line below is the mouth's own dark: a sleeping titan's mouth is closed by that material's name (team_sleep.gd), and a line left over would hang open.
    for name, curve, reach, thick, mat in (("Lip", top, 1.16, 0.0026, "M_Dark"), ("Chin", bottom, 0.99, 0.0018, "M_Mouth")):
        line = [on(a, curve(a), 0.003) for a in (reach * (2 * i / 24 - 1) for i in range(25))]
        parts.append(k.part(name, k.tube(line, [thick * (0.6 + 0.4 * math.sin(math.pi * i / 24)) for i in range(25)], 7), mats[mat],
                            smooth=True, label="Mouth"))
    return parts


def build_face(body, mats: dict) -> dict:
    """{bone: parts}: its eyes and smile, and inside the head the faces of its moves (`wince`, `oof`, `brow`; faces() shows them)."""
    bvh = k.body_bvh(body)
    eyes, wince, oof, brow = [], [], [], []
    for s in (1, -1):
        out = shape.sx(shape.EYE_OUT, s)
        eyes += k.cartoon_eye(bvh, shape.HEAD, out, mats, s, size=shape.EYE_SIZE, lid="M_Lid", lid_width=0.003,
                              white=EYE_GROUND, iris_share=(0.79, 0.82), look=(-0.09, 0.0), bulge=0.2)
        at, n = k.surface(bvh, shape.HEAD, out)
        side = (Vector((s, 0, 0)) - n * n.x * s).normalized()
        up = (Vector((0, 0, 1)) - n * n.z).normalized()

        def drawn(name: str, corners: list, thick: float, proud: float) -> bpy.types.Object:
            """A dark line over the eye through `corners` (metres to its own side and up), `proud` of the skin."""
            line = []
            for (x0, z0), (x1, z1) in zip(corners, corners[1:]):
                line += [(x0 + (x1 - x0) * i / 5, z0 + (z1 - z0) * i / 5) for i in range(5)]
            line.append(corners[-1])
            hits = [k.surface(bvh, shape.HEAD, at + side * x + up * z - shape.HEAD) for x, z in line]
            radii = [thick * (0.55 + 0.45 * math.sin(math.pi * (i + 0.5) / len(line))) for i in range(len(line))]
            return k.part(name, k.tube([p + m * proud for p, m in hits], radii, 7), mats["M_Dark"], smooth=True,
                          label=f"{k.side(s)} {name.lower()}", group="Eyes")
        wince.append(drawn("Wince", [(0.027, 0.023), (-0.025, 0.0), (0.027, -0.023)], 0.0066, 0.002))
        brow.append(drawn("Brow", [(-0.035, 0.022), (0.0, 0.034), (0.034, 0.039)], 0.0062, 0.0095))
    inside, way = shape.HEAD + Vector((0, 0, -0.02)), Vector((0, -1.0, -0.19))
    at, n = k.surface(bvh, inside, way)
    ring = [k.surface(bvh, inside, at + Vector((0.0145 * math.cos(a), 0, 0.018 * math.sin(a) - 0.006)) - inside)[0]
            for a in (2 * math.pi * i / 16 for i in range(16))]
    turn = k.frame_to(n, Vector((0, 0, 0))).to_3x3()
    oof.append(k.part("Oof", k.ellipsoid(at - Vector((0, 0, 0.006)) - n * 0.004, Vector((0.014, 0.0175, 0.007)), (14, 7), turn),
                        mats["M_Mouth"], smooth=True, label="Mouth"))
    oof.append(k.part("OofLip", k.tube(ring, 0.0028, 6, closed=True), mats["M_Dark"], smooth=True, label="Mouth"))
    for bone, parts in (("wince", wince), ("oof", oof), ("brow", brow)):
        for ob in parts:
            for v in ob.data.vertices:
                v.co.y += HIDDEN[bone]
    return {"eyes": eyes, "mouth": smile(bvh, inside, way, mats), "wince": wince, "oof": oof, "brow": brow}


# ---- 4. skeleton ------------------------------------------------------------------------------
SPINE = [(0, 0, 0.12), (0, 0, 0.18), (0, 0, 0.24), (0, 0, 0.3), (0, 0, 0.335), (0, 0, 0.585)]
EXTRA = [("sprout", (0, 0.01, 0.61), (0, 0.01, 0.7), "head"), ("pack", (0, 0.15, 0.33), (0, 0.27, 0.2), "chest"),
         ("brim.L", (0.14, -0.02, 0.51), (0.23, -0.04, 0.47), "head"), ("brim.R", (-0.14, -0.02, 0.51), (-0.23, -0.04, 0.47), "head")]
EXTRA += [(bone, (0, -0.1, z), (0, -0.14, z), "head") for bone, z in (("eyes", 0.43), ("wince", 0.42), ("oof", 0.38), ("brow", 0.45))]
EXTRA.append(("mouth", (0, -0.173, 0.368), (0, -0.2, 0.36), "head"))  # on the smile itself: a shout widens it about this point, and it stays on the skin
SPECS, LEGS = k.biped_bones(SPINE, shape.ARM, shape.LEG, extra=EXTRA)
GROUND = 0.03
FLOOR = 0.018
CLIPS = ["walk", "attack", "hit", "idle"]


def trunk(co: Vector) -> dict:
    """{bone: share}: how the trunk alone moves a point at this height."""
    low, high = k.smoothstep(0.15, 0.21, co.z), k.smoothstep(0.21, 0.27, co.z)
    return {bone: w for bone, w in (("hips", 1.0 - low), ("spine", low - high), ("chest", high)) if w > 0.0}


def along_arm(co: Vector) -> dict:
    """{bone: share} for a point of its left arm: it bends softly at elbow and wrist."""
    joints = [Vector(p) for p in shape.ARM]
    past = [(co - joint).dot((after - before).normalized()) for before, joint, after in zip(joints, joints[1:], joints[2:])]
    fore, hand = k.smoothstep(-0.02, 0.02, past[0]), k.smoothstep(-0.015, 0.015, past[1])
    return {bone: w for bone, w in (("upperarm", 1.0 - fore), ("forearm", fore * (1.0 - hand)), ("hand", fore * hand)) if w > 0.0}


def on_leg(co: Vector) -> float:
    """How much of a point belongs to a foot that comes out of the ball, 0 on the ball itself."""
    knee, ankle, toe = (Vector((p[0], p[1], p[2])) for p in shape.LEG[1:])
    at = Vector((abs(co.x), co.y, co.z))
    far = min((at - (a + (b - a) * max(0.0, min(1.0, (at - a).dot(b - a) / (b - a).length_squared)))).length for a, b in ((knee, ankle), (ankle, toe)))
    return k.smoothstep(0.085, 0.06, far) * k.smoothstep(0.098, 0.064, co.z)


def weigh_body(body, rig, straps: list) -> None:
    k.skin_body(body, rig)
    k.merge_groups(body, {"sprout": "head", "brim.L": "head", "brim.R": "head", "pack": "chest", **{bone: "head" for bone in ("eyes", "mouth", "wince", "oof", "brow")}})
    # The face is one piece: a turned head takes it along whole, and the skin twists below the chin.
    # Behind the face the twist has more room, so a turned head does not wring the moss of its neck.
    def with_head(co: Vector) -> float:
        behind = k.smoothstep(-0.05, 0.05, co.y)
        return k.smoothstep(0.345 - 0.015 * behind, 0.385 + 0.045 * behind, co.z)
    nk.pin_region(body, with_head, "head")
    # The shoulders under the straps stay with the chest, as the straps do: a turned head would push its skin through them.
    trees = [k.body_bvh(ob) for ob in straps]
    turned = {body.vertex_groups[n].index for n in ("neck", "head")}
    chest = body.vertex_groups["chest"]
    for v in body.data.vertices:
        share = k.smoothstep(0.03, 0.012, min(tree.find_nearest(v.co)[3] for tree in trees)) if v.co.z > 0.25 else 0.0
        moved = share * sum(g.weight for g in v.groups if g.group in turned)
        if moved > 0.0:
            for g in v.groups:
                if g.group in turned:
                    g.weight *= 1.0 - share
            chest.add([v.index], moved, "ADD")
    # Arms and trunk are skins of their own (mossling_shape.body): no point of the one follows a bone of the other.
    names = {g.index: g.name for g in body.vertex_groups}
    for v in body.data.vertices:
        if v.index >= body["arms_from"]:
            s = 1 if v.co.x > 0 else -1
            share = along_arm(shape.sx(v.co, s))
            for index in [g.group for g in v.groups]:
                body.vertex_groups[index].remove([v.index])
            for bone, w in share.items():
                body.vertex_groups[f"{bone}.{k.side(s)[0]}"].add([v.index], w, "REPLACE")
            continue
        lent = [g.group for g in v.groups if names[g.group].startswith(("upperarm", "forearm", "hand"))]
        moved = sum(g.weight for g in v.groups if g.group in lent)
        for index in lent:
            body.vertex_groups[index].remove([v.index])
        # The belly closes low between the feet and rides the hips: with a share of the shins, a folded leg would push it into the ground.
        foot = on_leg(v.co)
        for g in v.groups:
            if names[g.group].startswith(("thigh", "shin", "foot")):
                moved += g.weight * (1.0 - foot)
                g.weight *= foot
        for bone, w in trunk(v.co).items():
            if moved > 0.0:
                body.vertex_groups[bone].add([v.index], w * moved, "ADD")
        # The sole goes with the foot alone: a share of the shin's tilt would dip its edge into the ground, and the kit raise the whole foot.
        flat, lent = k.smoothstep(0.045, 0.028, v.co.z), 0.0
        for g in v.groups:
            if flat > 0.0 and names[g.group].startswith(("thigh", "shin")):
                lent += g.weight * flat
                g.weight *= 1.0 - flat
        if lent > 0.0:
            body.vertex_groups[f"foot.{'L' if v.co.x > 0 else 'R'}"].add([v.index], lent, "ADD")
    k.clean_weights(body)  # four bones a point, as in the game: the feet are set on the ground by this skin


def weigh_straps(straps: list) -> None:
    """With the trunk only, however the limbs and the head move the skin beside them; their ends go with the acorn."""
    for ob in straps:
        for v in ob.data.vertices:
            for bone, w in trunk(v.co).items():
                (ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([v.index], w, "REPLACE")
        nk.pin_region(ob, lambda co: k.smoothstep(0.12, 0.19, co.y), "pack")


# ---- 5. moves ---------------------------------------------------------------------------------
def late(keys: list, frame: float, source: str, share: float, delay: float) -> float:
    """How far a loose piece still swings: the source bone's lean `delay` frames ago against its lean now (degrees)."""
    return share * (k.spline(keys, frame - delay, source) - k.spline(keys, frame, source))


def loose(rot: dict, keys: list, frame: float, knocks: tuple = ()) -> None:
    """Brim, sprout and acorn trail the body's lean and its bounce, at rest again when the move ends; after each of `knocks` (frames)
    they swing out like springs, the sprout longest."""
    fade = k.settled(keys, frame, 4)
    drop = 220.0 * (k.spline(keys, frame, "hips", 1, 2) - k.spline(keys, frame - 2.5, "hips", 1, 2)) * fade  # degrees, up when it falls

    def ring(size: float, beat: float, lasts: float) -> float:
        since = [frame - knock for knock in knocks if frame > knock]
        return sum(size * math.exp(-f / lasts) * math.sin(2 * math.pi * f / beat) for f in since) * fade
    for s, bone in ((1, "brim.L"), (-1, "brim.R")):
        flap = max(-22.0, min(30.0, 1.6 * drop + ring(11.0, 7.0, 9.0)))
        rot[bone] = (late(keys, frame, "spine", 0.4, 2.5) * fade, s * flap, 0.0)
    own = rot.get("sprout", (0.0, 0.0, 0.0))
    rot["sprout"] = (own[0] + late(keys, frame, "spine", 1.4, 3.0) * fade + ring(24.0, 9.0, 13.0), own[1], own[2])
    rot["pack"] = (late(keys, frame, "spine", 0.45, 3.0) * fade - max(-7.0, min(4.0, 0.5 * drop)) + ring(4.0, 10.0, 9.0), 0.0, 0.0)


def faces(loc: dict, scale: dict, frame: float, wince: tuple = (), brow: tuple = (), shout: tuple = ()) -> None:
    """The face of a move, each from its first to its last frame: eyes screwed up round an "oof", stern brows, a mouth wide open."""
    def on(span: tuple, soft: float) -> float:
        return k.smoothstep(span[0] - soft, span[0], frame) * k.smoothstep(span[1] + soft, span[1], frame) if span else 0.0
    hurt = on(wince, 1.0)
    for bone, back in (("eyes", SUNK * hurt), ("mouth", 0.6 * SUNK * hurt), ("wince", -HIDDEN["wince"] * hurt),
                       ("oof", -HIDDEN["oof"] * hurt), ("brow", -HIDDEN["brow"] * on(brow, 2.0))):
        loc[bone] = (0.0, back, 0.0)
    scale["mouth"] = 1.0 + 0.3 * on(shout, 2.0)


IDLE_FRAMES = 120
IDLE_KEYS = [  # a look to its left, one to its right, then it hitches the acorn up
    (0, {}, {}, {}),
    (14, {"head": (-2, 0, 2)}, {}, {}),
    (26, {"head": (-3, 6, 12), "chest": (0, 0, 8), "spine": (0, 3, 4)}, {}, {}),
    (42, {"head": (-2, 7, 11), "chest": (0, 0, 7), "spine": (0, 3, 4)}, {}, {}),
    (54, {"head": (1, -6, -10), "chest": (0, 0, -6), "spine": (0, -3, -3)}, {}, {}),
    (68, {"head": (1, -6, -9), "chest": (0, 0, -5), "spine": (0, -3, -3)}, {}, {}),
    (80, {"spine": (4, 0, 0), "head": (3, 0, 0)}, {"hips": (0, 0, -0.012)}, {"spine": 0.975}),
    (87, {"spine": (-4, 0, 0), "head": (-5, 0, 0)}, {"hips": (0, 0, 0.004)}, {"spine": 1.03}),
    (95, {"spine": (2, 0, 0), "head": (2, 3, 0)}, {"hips": (0, 0, -0.005)}, {"spine": 0.99}),
    (106, {"head": (0, 1, 0)}, {}, {}),
    (120, {}, {}, {}),
]


def idle_pose(t: float) -> tuple:
    frame = t * IDLE_FRAMES
    rot, loc, scale = k.keyed(IDLE_KEYS, frame)
    loose(rot, IDLE_KEYS, frame)
    w = 2 * math.pi * t
    breath = math.sin(4 * w)
    scale["chest"] = scale.get("chest", 1.0) + 0.012 * breath
    x, y, z = rot["sprout"]
    rot["sprout"] = (x + 4 * math.sin(4 * w - 1.2), y + 7 * math.sin(2 * w - 0.8), z)
    for s, bone in ((1, "brim.L"), (-1, "brim.R")):
        x, y, z = rot[bone]
        rot[bone] = (x, y - s * 2.0 * math.sin(4 * w - 0.9), z)
    return rot, loc, scale


ATTACK_FRAMES = 36


def arms(x: float, out: float = 0.0, hand: float = 0.0) -> dict:
    """Both arms alike: swung `x` degrees (below 0 forward and up), `out` to the side, the hands bent by `hand`."""
    return {"upperarm.L": (x, 0, out), "upperarm.R": (x, 0, -out), "hand.L": (hand, 0, 0), "hand.R": (hand, 0, 0)}


ATTACK_KEYS = [  # ducks, leaps up with its arms over its head, slams down with feet and arms, heaves the vines up, takes its straps again
    (0, {}, {}, {}),
    (4, {"spine": (13, 0, 0), "chest": (9, 0, 0), "head": (8, 0, 0), **arms(36, 10)}, {"hips": (0, 0.012, -0.026)}, {"spine": 0.86}),
    (7, {"spine": (-14, 0, 0), "chest": (-9, 0, 0), "head": (-6, 0, 0), **arms(-140, 14),
         "thigh.L": (-28, 0, 0), "thigh.R": (-28, 0, 0), "shin.L": (34, 0, 0), "shin.R": (34, 0, 0)},
     {"hips": (0, -0.008, 0.08)}, {"spine": 1.12}),
    (9, {"spine": (18, 0, 0), "chest": (12, 0, 0), "head": (-10, 0, 0), **arms(-52, -4, 12)}, {"hips": (0, -0.03, -0.021)}, {"spine": 0.84}),
    (12, {"spine": (20, 0, 0), "chest": (12, 0, 0), "head": (-13, 0, 0), **arms(-36, -4, 16)}, {"hips": (0, -0.03, -0.018)}, {"spine": 0.93}),
    (17, {"spine": (6, 0, 0), "chest": (3, 0, 0), "head": (-6, 0, 0), **arms(-96, 4, -14)}, {"hips": (0, -0.022, -0.006)}, {"spine": 1.07}),
    (21, {"spine": (-5, 0, 0), "chest": (-3, 0, 0), "head": (-3, 0, 0), **arms(-70, 12, -8)}, {"hips": (0, -0.012, -0.008)}, {"spine": 1.02}),
    (26, {"spine": (7, 0, 0), "chest": (3, 0, 0), "head": (4, 0, 0), **arms(8)}, {"hips": (0, -0.002, -0.018)}, {"spine": 0.93}),
    (31, {"spine": (-5, 0, 3), "head": (-4, 4, 0)}, {"hips": (0, 0, 0.003)}, {"spine": 1.04}),
    (36, {}, {}, {}),
]

HIT_FRAMES = 24
HIT_KEYS = [  # bowled off its feet, lands squashed, shakes its head, hops back
    (0, {}, {}, {}),
    (3, {"spine": (-16, 0, 5), "chest": (-9, 0, 0), "head": (-11, 0, -10), "upperarm.L": (-34, 0, 30), "upperarm.R": (-34, 0, -30),
         "thigh.L": (-28, 0, 0), "thigh.R": (-28, 0, 0), "shin.L": (22, 0, 0), "shin.R": (22, 0, 0), "foot.L": (-24, 0, 0), "foot.R": (-24, 0, 0)},
     {"hips": (0, 0.046, 0.042)}, {"spine": 1.05}),
    (6, {"spine": (9, 0, 0), "chest": (6, 0, 0), "head": (9, 0, 8), "upperarm.L": (-8, 0, 16), "upperarm.R": (-8, 0, -16)},
     {"hips": (0, 0.06, -0.021)}, {"spine": 0.86}),
    (9, {"spine": (3, 0, 0), "head": (5, 0, -17), "upperarm.L": (2, 0, 4), "upperarm.R": (2, 0, -4)},
     {"hips": (0, 0.058, -0.018)}, {"spine": 1.02}),
    (12, {"spine": (3, 0, 0), "head": (4, 0, 15)}, {"hips": (0, 0.056, -0.018)}, {"spine": 0.98}),
    (14, {"spine": (6, 0, 0), "head": (4, 0, -5)}, {"hips": (0, 0.052, -0.026)}, {"spine": 0.92}),
    (17, {"spine": (-3, 0, 0), "head": (-4, 0, 0), "thigh.L": (-30, 0, 0), "thigh.R": (-30, 0, 0), "shin.L": (24, 0, 0), "shin.R": (24, 0, 0),
          "foot.L": (-24, 0, 0), "foot.R": (-24, 0, 0)}, {"hips": (0, 0.028, 0.04)}, {"spine": 1.05}),
    (20, {"spine": (4, 0, 0), "head": (4, 0, 0)}, {"hips": (0, 0, -0.018)}, {"spine": 0.92}),
    (22, {"spine": (-1, 0, 0), "head": (-1, 0, 0)}, {"hips": (0, 0, 0)}, {"spine": 1.02}),
    (24, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    loose(rot, ATTACK_KEYS, frame, (9, 26))
    faces(loc, scale, frame, brow=(2, 23), shout=(6, 21))
    return rot, loc, scale


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    loose(rot, HIT_KEYS, frame, (1, 6))
    faces(loc, scale, frame, wince=(1, 14))
    return rot, loc, scale


WALK_FRAMES = 24
ROCK = 9  # degrees the walk rocks to each side
STEP = 0.041  # metres a foot stands ahead of its place when it lands, and behind it when it lifts
STEP_UP, STEP_OUT, TOE_UP = 0.038, 0.008, 22  # how high and how far out a foot swings (metres), and how far its toe tips up (degrees)


def walk_pose(t: float) -> tuple:
    """A toddle: the whole body rocks over onto one foot while the other lifts and swings ahead of the belly (step_feet() moves the legs);
    its hands on the straps, hat and sprout streaming behind."""
    rot, loc, scale = k.biped_walk(t, swing=0, fold=0, bob=0.006, sink=0.0075, arm_swing=0, sway=0.018)
    w = 2 * math.pi * t
    s, c = math.sin(w), math.cos(w)
    rot["hips"] = (0, -ROCK * c, 7 * s)  # its left side up while its left foot is in the air
    x, y, z = loc["hips"]
    loc["hips"] = (x, y, z + abs(shape.LEG[0][0]) * math.sin(math.radians(ROCK)) * c * c)  # it rocks about the foot it stands on, not about its middle
    rot["spine"] = (rot["spine"][0] + 7, -4 * c, rot["spine"][2])
    rot["head"] = (rot["head"][0] - 6, 7 * c, rot["head"][2])
    rot["sprout"] = (-20 + 13 * math.sin(2 * w - 1.5), -12 * math.sin(w - 1.0), 0)
    rot["pack"] = (4.5 * math.sin(2 * w - 1.2), 0, 4 * math.sin(w - 0.9))
    for s_, bone in ((1, "brim.L"), (-1, "brim.R")):
        rot[bone] = (-5, -s_ * (11 * math.sin(2 * w - 1.0) - 4), 0)
    scale["spine"] = 1.0 + 0.06 * math.cos(2 * w - 0.4)
    return rot, loc, scale


def step(u: float) -> tuple:
    """Where a foot is at u (0 to 1) of its stride: (metres behind its place, up, out, degrees its toe tips up). For one half it stands and goes
    back at one even speed, in the other it swings forward and up in front of the belly. The game moves a walking titan by how far its feet reach
    (titan_figure.gd): so no reaching further than where it lands, or it slides."""
    if u < 0.5:
        return STEP * (4 * u - 1), 0.0, 0.0, 0.0
    v = 2 * u - 1
    up = math.sin(math.pi * v)
    return STEP * (1 - 2 * k.smoothstep(0.0, 0.6, v)), STEP_UP * up, STEP_OUT * up, TOE_UP * up


def step_feet(rig) -> float:
    """Puts both feet of the walk on their path on every frame. Returns how far they were out of the legs' reach (metres)."""
    rig.animation_data.action = bpy.data.actions["walk"]
    bones, most = rig.pose.bones, 0.0
    for frame in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(frame)
        for leg, lands in zip(LEGS, (0.25, 0.75)):
            foot = bones[leg[2]]
            back, up, out, tip = step((frame / WALK_FRAMES - lands) % 1.0)
            at = foot.bone.head_local + Vector((math.copysign(out, foot.bone.head_local.x), back, up))
            turn = Euler((math.radians(-tip), 0, 0)).to_quaternion() @ foot.bone.matrix_local.to_quaternion()
            most = max(most, k._reach(bones[leg[0]], bones[leg[1]], foot, at, turn))
            for bone in leg:
                bones[bone].keyframe_insert("rotation_quaternion", frame=frame, group=bone)
                bones[bone].keyframe_insert("location", frame=frame, group=bone)
    if most > k.REACH_TOLERANCE:
        raise RuntimeError(f"walk: a foot's path is {most:.3f} m out of its leg's reach")
    return most


def keep_volume(rig) -> None:
    """Every clip's squash of the spine made one that keeps its volume: as much wider as it gets lower (k.pose scales all ways alike)."""
    spine = rig.pose.bones["spine"]
    for name in CLIPS:
        rig.animation_data.action = bpy.data.actions[name]
        first, last = (int(f) for f in rig.animation_data.action.frame_range)
        for frame in range(first, last + 1):
            bpy.context.scene.frame_set(frame)
            high = spine.scale.y
            spine.scale = (high ** -0.5, high, high ** -0.5)
            spine.keyframe_insert("scale", frame=frame, group="spine")


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    keep_volume(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, CLIPS[1:], LEGS, GROUND, FLOOR, release=5))
    print(f"walk: feet out of reach {step_feet(rig):.4f} m")
    print("feet raised to the ground (m):", k.lift_feet(rig, CLIPS[1:], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, CLIPS, LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    moss = shape.Tufts()
    body = shape.body(moss)
    straps = gear.straps(body, mats["M_Strap"])
    worn = build_gear(straps, mats, a)
    bvh = k.body_bvh(body)
    BLUSH_AT.update({s: k.surface(bvh, shape.HEAD, shape.sx(BLUSH_OUT, s)) for s in (1, -1)})
    k.paint_fields(body, moss_colour(covered([worn] + straps)), moss_zones)
    raise_arms(body, 1.0)
    k.bake_body(body, TITAN_ID, shade_moss, a.blend_dir, a.texture_size, roughness=0.9, ao=0.35, top=0.08, rich=0.0, relief=moss.drawn())
    raise_arms(body, -1.0)
    face = build_face(body, mats)
    rig = k.build_rig("Mossling", SPECS)
    weigh_body(body, rig, straps)
    k.attach_parts(body, face)
    weigh_straps(straps)
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, sum(face.values(), []) + straps + [worn])


main()
