"""Builds Gustling (the baby breeze cloud, Galeforce's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_gustling.py -- \
      --out assets/titans/gustling.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, its own shapes (the cloud, the tuft, the wind curls) in gustling_shape.py; the recipe
is docs/titan-bar.md.

From the card: a fluffy little white cloud of round billows with blue valleys between them, a curly cream quiff on top; big
dark shiny plum eyes and a small smile a little to one side; four wind curls that grow broad out of the cloud and roll up to a
point, striped blue, white and yellow. It floats. Front faces -Y, +X is its own left.

A floater has no feet to plant: its weight shows in the rise and fall, the squash and what comes after it (the quiff, then
the curls, then their tips). `idle` (3 s: drifting up slower than down), `attack` (1.6 s: a quick breath, cheeks full, then a
puff with a round mouth, and a wobble home), `hit` (0.8 s: eyes squeezed, knocked back) and `walk` (1 s: tipped into the
wind, paddling with the curls of one side, then the other). The round mouth and the shut eyes (squeezed for the hit, happy
for the puff) wait just under the skin.
"""

import math
import os
import sys
from collections.abc import Callable

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import nature_kit as nk  # noqa: E402
import relief_kit as rk  # noqa: E402
import gustling_shape as shape  # noqa: E402

TITAN_ID = "gustling"
INK = (0.035, 0.012, 0.04)
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.026, 0.008, 0.045), 0.25, 0.0, 0.0),
    "M_Pupil": ((0.008, 0.003, 0.01), 0.25, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": (INK, 0.6, 0.0, 0.0),
    "M_Face": ((1.0, 1.0, 1.0), 0.6, 0.0, 0.0),  # the mouth and the shut eyes, painted by vertex
    "M_Swirl": ((1.0, 1.0, 1.0), 0.32, 0.0, 0.0),  # the wind, painted by vertex; silkier than the cloud
}
WHITE = Vector((0.53, 0.65, 0.90))  # under full white: at noon the game's sun burns a whiter cloud out to one flat patch
WARM = Vector((0.63, 0.71, 0.83))
PALE = Vector((0.38, 0.58, 0.94))
SKY = Vector((0.27, 0.54, 0.95))  # the undersides; bluer than the card, for the game's own shade turns it greyer
VALLEY = (0.19, 0.46, 0.92)
CREAM = (0.87, 0.80, 0.69)
PEACH = (0.87, 0.68, 0.53)  # the quiff's own valleys: blue on cream turns to mud
BLUSH = (0.86, 0.66, 0.72)  # faint: the card's cheeks are nearly cream
MOUTH = (0.075, 0.012, 0.035)
TONGUE = (0.42, 0.10, 0.14)

TRIS = 11500
EYE_SIZE = (0.056, 0.068)
EYE_WAY = Vector((0.6, -1.0, 0.31))  # +X side, from shape.FACE
SMILE_AT = 0.012  # a little to its left, as on the card
MOUTH_WAY = Vector((0.0, -1.0, -0.2))
SUNK = 0.05  # how deep under the skin the round mouth waits (m)
SHUT_SUNK = 0.011  # and the shut eyes: just deep enough, so they are out in time too when a hit cuts an attack short and comes in slower
READY = 0.012  # the shut eyes come out this much further on their first frame; a frame after (in the attack one before too) they are full size, still under the skin
CUT_IN = 0.21 * 30  # frames in which a hit comes in that cuts the attack short (TitanModel.CUT): the shut eyes stand out a little more in them
CALM = (0.24, 0.17)  # the calm skin round the eyes and the smile, half its width and height (m), its middle CALM_Z up
CALM_Z = 0.38
AWAY = 0.4  # their size while they wait
DRAWN_IN = 0.55  # the size of the open eyes and the smile while the shut eyes or the round mouth are out: small enough to be inside the cloud
FLOAT = 0.1


# ---- 1. paint --------------------------------------------------------------------------------
def on_face(co: Vector) -> float:
    """1 on the calm skin round the eyes and the smile, 0 off it."""
    r = math.hypot(co.x / CALM[0], (co.z - CALM_Z) / CALM[1])
    return k.smoothstep(1.15, 0.8, r) * k.smoothstep(-0.05, -0.12, co.y)


def base_colour(co: Vector, n: Vector) -> tuple:
    """White on top of every billow, sky blue under it and low on the cloud."""
    under = k.smoothstep(0.1, -0.7, n.z) * 0.95
    low = k.smoothstep(0.36, 0.13, co.z) * 0.7
    off_quiff = k.smoothstep(0.68, 0.56, co.z)
    # and the card's soft brush shapes: a pale blue crescent low on each billow, a warm light on top
    brush = n.z + 0.5 * (float(rk.noise(np.array([co]) / 0.075, 3.0)[0]) - 0.5)
    calm = (1.0 - on_face(co)) * off_quiff
    lit = WHITE.lerp(WARM, k.smoothstep(0.42, 0.56, brush) * calm)
    lit = lit.lerp(PALE, k.smoothstep(0.32, -0.05, brush) * calm)
    return tuple(lit.lerp(SKY, max(under, low) * off_quiff))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the cream quiff; G: the cheeks; B: the valleys between two billows, and faintly those between their small puffs."""
    here = np.array([co])
    quiff, valley = (float(one[0]) for one in shape.nearest(here))
    valley = max(valley, 0.3 * k.smoothstep(0.45, 0.1, float(shape.puffs(here)[0])))
    cheeks = max(k.smoothstep(0.075, 0.015, (co - k.surface(SKIN[0], shape.FACE, k.mirror(BLUSH_WAY, s))[0]).length) for s in (1, -1))
    return (quiff, cheeks, valley * (1.0 - on_face(co)))


BLUSH_WAY = Vector((0.83, -1.0, -0.12))
CHEEK_WAY = Vector((0.8, -1.0, -0.4))  # the skin that swells, lower than the blush: it must not climb over the eyes
SKIN: list = []  # the body's skin while it is painted (masks)


STROKE, TOAST = (0.20, 0.52, 0.93), (0.86, 0.66, 0.48)
# The card's brush marks, one long curved stroke low on a billow: (the billow, which side of it, the stroke's slant, colour, how strong).
# Level, or in pairs, they look like sleeping eyes; high on a billow, like stray marks.
STROKES = [(blob, way, slant, STROKE, 0.8) for blob, way, slant in (
    (shape.MIDDLE[0], (0.9, -0.5, -0.35), 25), (shape.MIDDLE[1], (-1.0, -0.2, -0.45), -22), (shape.MIDDLE[2], (0.9, 0.3, -0.4), 30),
    (shape.MIDDLE[3], (-1.0, 0.1, -0.45), 26), (shape.MIDDLE[5], (-0.1, 1.0, -0.4), 22), (shape.MIDDLE[6], (0.15, 1.0, -0.35), 24),
    (shape.MIDDLE[7], (-0.6, 1.0, -0.3), -24), (shape.LOW[0], (0.3, -1.0, -0.35), 24))]
STROKES += [(((0.03, 0.0, 0.66), (0.17, 0.12, 0.11)), way, slant, TOAST, 0.7) for way, slant in (
    ((-0.45, -1.0, 0.25), 40), ((0.5, -1.0, 0.3), 30), ((-1.0, 0.1, 0.3), 35), ((1.0, 0.1, 0.2), -35), ((0.1, 1.0, 0.35), 38), ((-0.6, 0.8, 0.5), -30))]


def shade(sh: k.Shader) -> None:
    sh.region(0, CREAM, width=1.0)
    sh.tint(sh.masks[1], BLUSH, 0.8)
    quiff = sh.edge(0, 1.0)
    sh.tint(sh.math("MULTIPLY", sh.masks[2], quiff), PEACH, 0.6)
    sh.tint(sh.math("MULTIPLY", sh.masks[2], sh.math("SUBTRACT", 1.0, quiff)), VALLEY, 0.9)
    for blob, way, slant, colour, share in STROKES:
        centre, half, way = Vector(blob[0]), Vector(blob[1]), Vector(way).normalized()
        size = sum(half) / 3
        at = centre + Vector([w * h for w, h in zip(way, half)])
        mark = sh.oval(at, way, (size * 0.095, size * 0.66), turn=90 + slant, soft=0.4, bend=-3.2)
        sh.tint(sh.math("MULTIPLY", mark, quiff if colour == TOAST else sh.math("SUBTRACT", 1.0, quiff)), colour, share)
    # the card's brushwork: broad soft dabs of the shade's blue all over the billows, none on the face
    dabs = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    dabs.inputs["Detail"].default_value = 1.5
    sh.link(sh.scaled_pos(1 / 0.034), dabs.inputs["Vector"])
    face = sh.oval((0, -0.25, CALM_Z), (0, -1, 0), CALM, soft=0.3)
    off_face = sh.math("MULTIPLY", sh.math("SUBTRACT", 1.0, face), sh.math("SUBTRACT", 1.0, quiff))
    sh.tint(sh.math("MULTIPLY", sh.ramp(dabs.outputs["Fac"], 0.52, 0.6), off_face), PALE, 0.4)
    sh.fuzz(1.0)


def soft_lumps(co: np.ndarray, n: np.ndarray) -> np.ndarray:
    """The relief: small soft puffs on the big billows, none on the face and none in a valley (rays from a deep one miss), low on
    the quiff, which has its curls."""
    quiff, valley = shape.nearest(co)
    calm = (1.0 - rk.by_point(lambda at, _: on_face(at))(co, n)) * (1.0 - valley) * (1.0 - 0.6 * quiff)
    return ((shape.puffs(co) - 0.5) * 0.010 + (shape.puffs(co / 0.45 + 3.0) - 0.5) * 0.004) * calm


soft_lumps.fine = lambda co, n: np.zeros(len(co))  # light only, no paint in its hollows: painted, they read as cracks in a ball


# ---- 2. the face -----------------------------------------------------------------------------
def inked(name: str, bm: bmesh.types.BMesh, colours: dict, mats: dict, label: str, group: str = "") -> bpy.types.Object:
    return k.part(name, bm, mats["M_Face"], smooth=True, label=label, group=group, colours=colours)


def stroke(name: str, points: list, thick: float, mats: dict, label: str, group: str = "") -> bpy.types.Object:
    """A dark line on the skin, tapering to both its ends."""
    last = len(points) - 1
    bm = k.tube(points, [thick * max(0.012, math.sin(math.pi * i / last)) ** 0.55 for i in range(last + 1)], 6)
    return inked(name, bm, {v: INK for v in bm.verts}, mats, label, group)


def bigger_light(parts: list, by: float) -> None:
    """Makes the eye's main catch light `by` times bigger (the card's is the biggest thing in the eye), laid on the eye again."""
    eye, light = parts[0].data, parts[1].data
    bm = bmesh.new()
    bm.from_mesh(eye)
    on_eye = BVHTree.FromBMesh(bm)
    bm.free()
    way = sum((p.normal * p.area for p in eye.polygons if p.normal.y < -0.3), Vector()).normalized()
    middle = sum((v.co for v in light.vertices), Vector()) / len(light.vertices)

    def height(at: Vector) -> Vector:
        hit = on_eye.ray_cast(at + way * 0.1, -way)[0]
        if hit is None:
            raise RuntimeError(f"{parts[1].name}: the bigger catch light hangs over the eye's edge")
        return hit

    for v in light.vertices:
        lift = (v.co - height(v.co)).dot(way)
        at = middle + (v.co - middle) * by
        v.co = height(at) + way * lift
    light.update()


def plum(eye: bpy.types.Object) -> None:
    """Turns the light low in the iris from the kit's brown to the card's plum."""
    for at in eye.data.color_attributes[k.PART_PAINT].data:
        at.color = (at.color[0] * 0.57, at.color[1] * 0.4, at.color[2] * 0.68, 1.0)


def close_neatly(parts: list) -> None:
    """The shader shuts an eye along its normal's own up, by how far each point's UV is from the middle, to 8 % of its height: a
    thick, straight bar, and a wedge from above, as the face under it leans. So the eye's parts get the lean of the eye itself, UVs
    a little further apart, which shut to a thin line, and wider apart, which bend it up at its ends: a happy shut eye."""
    me = parts[0].data
    laid = {loop.vertex_index: me.uv_layers["UVMap"].data[loop.index].uv for loop in me.loops}
    flat = np.array([(laid[i].x - 0.5, laid[i].y - 0.5, 1.0) for i in laid])
    across, up, middle = (Vector(row) for row in np.linalg.lstsq(flat, np.array([me.vertices[i].co for i in laid]), rcond=None)[0])
    up.normalize()
    across = (across - up * across.dot(up)).normalized()
    way = across.cross(up)
    way *= math.copysign(1.0, way.dot(me.corner_normals[0].vector))
    for part in parts:
        me = part.data
        for loop in me.loops:
            off = me.vertices[loop.vertex_index].co - middle
            me.uv_layers["UVMap"].data[loop.index].uv = (0.5 + off.dot(across) * 1.6, 0.5 + off.dot(up) * 1.01)
        me.normals_split_custom_set([way] * len(me.loops))


def open_back(eye: bpy.types.Object) -> None:
    """Takes the eye's back off, which lies in the cloud: in a blink some of it would go up instead of down, and show as dark specks
    over the eye."""
    laid = eye.data.uv_layers["UVMap"].data

    def turned(p) -> float:
        """The face's area on the flat picture of the eye, under 0 when it lies there back to front."""
        at = [laid[i].uv for i in p.loop_indices]
        return sum(a.x * b.y - b.x * a.y for a, b in zip(at, at[1:] + at[:1])) / 2.0

    # by the picture, not by the face: the blink goes along the picture's own up
    area = [turned(p) for p in eye.data.polygons]
    front = math.copysign(1.0, sum(a for a, p in zip(area, eye.data.polygons) if p.normal.y < -0.6))
    behind = [a * front < 1e-9 for a in area]
    bm = bmesh.new()
    bm.from_mesh(eye.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i, back in enumerate(behind) if back], context="FACES")
    bm.to_mesh(eye.data)
    bm.free()


def round_mouth(bvh: BVHTree, mats: dict) -> bpy.types.Object:
    """The mouth it puffs with: a small dark o with a soft lip, laid on the skin."""
    segs, colours = 22, {}
    bm = bmesh.new()

    def ring(r: float, lift: float, colour: tuple) -> list:
        out = []
        for i in range(segs):
            t = math.tau * i / segs
            hit, n = k.surface(bvh, shape.FACE, MOUTH_WAY + Vector((r * 0.15 * math.cos(t), 0, r * 0.165 * math.sin(t))))
            v = bm.verts.new(hit + n * lift)
            tongue = colour == MOUTH and math.sin(t) < -0.35
            colours[v] = TONGUE if tongue else colour
            out.append(v)
        return out

    lip = tuple(WHITE.lerp(Vector(BLUSH), 0.25))
    rows = [ring(0.35, 0.006, MOUTH), ring(0.68, 0.0065, MOUTH), ring(0.76, 0.0085, INK), ring(0.88, 0.0105, INK), ring(0.93, 0.0095, lip),
            ring(0.99, 0.005, lip), ring(1.05, -0.004, lip)]
    hit, n = k.surface(bvh, shape.FACE, MOUTH_WAY)
    front, back = bm.verts.new(hit + n * 0.006), bm.verts.new(hit - n * 0.012)
    colours[front], colours[back] = MOUTH, lip
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((front, rows[0][i], rows[0][j]))
        bm.faces.new((back, rows[-1][j], rows[-1][i]))
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[i], b[i], b[j], a[j]))
    return inked("Puff", bm, colours, mats, "Mouth")


def sunk(bone: str) -> float:
    return SHUT_SUNK if bone.startswith("shut") else SUNK


def build_face(body: bpy.types.Object, mats: dict) -> tuple:
    """(the face's parts by the bone each rides, {bone: (where on the skin, which way it faces)} of those that wait under it)."""
    bvh = k.body_bvh(body)
    parts, seats = {}, {}
    for s, side in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        parts[f"eye.{side}"] = k.cartoon_eye(bvh, shape.FACE, way, mats, s, size=EYE_SIZE, segs=36, bulge=0.07)  # shut, more bulge is a thick wedge from above
        bigger_light(parts[f"eye.{side}"], 1.7)
        plum(parts[f"eye.{side}"][0])
        for part in parts[f"eye.{side}"]:
            open_back(part)
        close_neatly(parts[f"eye.{side}"])
        # squeezed shut: one stroke bent like an arrowhead, its point towards the nose
        bent = [way + Vector((s * 0.36 * (math.sqrt(t * t + 0.02) - 0.5), 0, 0.27 * t)) for t in (i / 7 - 1 for i in range(15))]
        parts[f"shut.{side}"] = [stroke(f"Shut{side}", k.curve_on(bvh, shape.FACE, bent), 0.015, mats, f"{k.side(s)} eye", "Eyes")]
        # and shut with pleasure, a round arch: it blows for fun, "> <" there would look like pain
        arch = [way + Vector((0.26 * t, 0, 0.24 * (0.6 - t * t))) for t in (i / 7 - 1 for i in range(15))]
        parts[f"shut.joy.{side}"] = [stroke(f"Joy{side}", k.curve_on(bvh, shape.FACE, arch), 0.015, mats, f"{k.side(s)} eye", "Eyes")]
        seats[f"shut.{side}"] = seats[f"shut.joy.{side}"] = k.surface(bvh, shape.FACE, way)
    smile = [MOUTH_WAY + Vector((SMILE_AT * 5 + 0.28 * t, 0, 0.11 * t * t + 0.015 * t)) for t in (i / 8 - 1 for i in range(17))]
    parts["mouth"] = [stroke("Smile", k.curve_on(bvh, shape.FACE, smile), 0.0062, mats, "Mouth")]
    for s, end in ((1, smile[0]), (-1, smile[-1])):  # the little creases at its ends, as on the card
        tick = [end + Vector((s * -0.028 * (1 - t * t) + s * 0.012, 0, 0.055 * t)) for t in (i / 4 - 1 for i in range(9))]
        parts["mouth"].append(stroke(f"Tick{s}", k.curve_on(bvh, shape.FACE, tick), 0.004, mats, "Mouth"))
    parts["puff"] = [round_mouth(bvh, mats)]
    seats["puff"] = k.surface(bvh, shape.FACE, MOUTH_WAY)
    for bone, (_, way) in seats.items():
        for ob in parts[bone]:
            for v in ob.data.vertices:
                v.co -= way * sunk(bone)
    return parts, seats


# ---- 3. skeleton -----------------------------------------------------------------------------
CURLS = ("swirl.L", "swirl.L.2", "swirl.R", "swirl.R.2")
# How far along a curl it turns, and up to where the cloud still holds it: turned as one stiff piece, the big one's root would come out of
# the cloud and leave a gap.
HOLD = {"swirl.L": (0.1, 0.12), "swirl.L.2": (0.1, 0.12), "swirl.R": (0.07, 0.17), "swirl.R.2": (0.1, 0.12)}
WISP = "wisp"  # the cloud's own tail
TUFT_AT = Vector((0.0, 0.03, 0.57))
CHEEK_AT = Vector((0.1, -0.09, 0.32))  # +X, in the cloud behind the cheek: it swells out from here


def along(ob: bpy.types.Object, v: float) -> Vector:
    """The middle of a curl, `v` of the way along it (its UVs)."""
    laid = ob.data.uv_layers["UVMap"].data
    how_far = {loop.vertex_index: laid[loop.index].uv.y for loop in ob.data.loops}
    step = min(set(how_far.values()), key=lambda x: abs(x - v))
    ring = [ob.data.vertices[i].co for i, x in how_far.items() if abs(x - step) < 0.003]
    return sum(ring, Vector()) / len(ring)


def bone_specs(curls: dict, seats: dict) -> list:
    c = shape.FACE
    out = [("root", (0, 0, 0), (0, 0.25, 0), None),
           ("cloud", (0, 0, 0.05), tuple(c), "root"),  # not "body": attach_parts reads that name as "copy the skin's weights"
           (WISP, tuple(shape.WISP[1][0]), tuple(shape.WISP[4][0]), "cloud"),
           ("tuft", tuple(TUFT_AT), tuple(TUFT_AT + Vector((0, 0, 0.15))), "cloud")]
    for bone in CURLS:
        root, bend, tip = (along(curls[bone][0], v) for v in (HOLD[bone][0], 0.45, 0.75))
        out += [(bone, tuple(root), tuple(bend), "cloud"), (f"{bone}.tip", tuple(bend), tuple(tip), bone)]
    for s, side in ((1, "L"), (-1, "R")):
        cheek = k.mirror(CHEEK_AT, s)
        # the eyes turn about the cloud's middle, so they slide over the skin
        out += [(f"eye.{side}", tuple(c), tuple(c + k.mirror(EYE_WAY, s).normalized() * 0.2), "cloud"),
                (f"cheek.{side}", tuple(cheek), tuple(cheek + Vector((0.05 * s, -0.1, 0))), "cloud")]
    out.append(("mouth", tuple(c), tuple(c + MOUTH_WAY.normalized() * 0.2), "cloud"))
    return out + [(bone, tuple(at - way * sunk(bone)), tuple(at), "cloud") for bone, (at, way) in seats.items()]


def weigh(body: bpy.types.Object, rig: bpy.types.Object, curls: dict, face: dict) -> None:
    """The skin rides the cloud, the quiff its own bone, a soft patch round each cheek the cheek's; a curl bends from the cloud over its two."""
    for name in ("cloud", "tuft", WISP, "cheek.L", "cheek.R"):
        body.vertex_groups.new(name=name)
    body.vertex_groups["cloud"].add(range(len(body.data.vertices)), 1.0, "REPLACE")
    nk.pin_region(body, lambda co: k.smoothstep(0.55, 0.68, co.z), "tuft")
    foot, end = Vector(shape.WISP[1][0]), Vector(shape.WISP[-1][0])

    def on_wisp(co) -> float:
        """0 at the tail's foot to 1 near its tip, along one line: weighed by its balls it would have a kink like a finger."""
        t = (co - foot).dot(end - foot) / (end - foot).length_squared
        return k.smoothstep(0.05, 0.75, t) * k.smoothstep(0.08, 0.06, (co - foot - (end - foot) * t).length)
    nk.pin_region(body, on_wisp, WISP)
    for s, side in ((1, "L"), (-1, "R")):
        middle = k.surface(k.body_bvh(body), shape.FACE, k.mirror(CHEEK_WAY, s))[0]
        nk.pin_region(body, lambda co, at=middle: k.smoothstep(0.1, 0.02, (co - at).length), f"cheek.{side}")
    k.attach_parts(body, face)
    for bone in CURLS:
        for ob in curls[bone]:
            laid = ob.data.uv_layers["UVMap"].data
            groups = [ob.vertex_groups.new(name=name) for name in ("cloud", bone, f"{bone}.tip")]
            for loop in ob.data.loops:
                v = laid[loop.index].uv.y
                # never all of it: by its weights a test can tell whose root it is
                held, tip = 0.98 * k.smoothstep(HOLD[bone][1], 0.02, v), k.smoothstep(0.3, 0.62, v)
                for group, share in zip(groups, (held, (1.0 - held) * (1.0 - tip), (1.0 - held) * tip)):
                    group.add([loop.vertex_index], share, "REPLACE")
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig


# ---- 4. moves --------------------------------------------------------------------------------
# A pose is (turns, places, sizes). "tall" among the sizes is no bone: it squashes and stretches the cloud, keeping its volume.
def swing(pose: dict, out: dict, share: float) -> None:
    """Adds each curl's turn: out[bone] degrees its scroll swings back (+) or forward, on its own side; the tip `share` of it."""
    for bone, back in out.items():
        s = 1 if ".L" in bone else -1
        pose[bone] = (0.0, 0.0, back * s)
        pose[f"{bone}.tip"] = (0.0, back * share * s, back * share * s)
    pose[WISP] = (out["swirl.R"] * 0.6, 0.0, -out["swirl.R"] * 0.8)


def idle_pose(t: float) -> tuple:
    """It rises slower than it sinks; the quiff comes late, the curls later, their tips last, winding a little."""
    w = math.tau * t
    late = w - 0.35 * math.sin(w)  # one round a loop, slowest half way up
    rot = {"cloud": (3.0 * math.sin(w + 0.6), 3.0 * math.sin(w - 0.4), 4.5 * math.sin(w)),
           "tuft": (9 * math.sin(w - 0.9), 7 * math.sin(w - 1.4), 0)}
    for i, bone in enumerate(CURLS):
        s = 1 if ".L" in bone else -1
        lag = 0.9 + 0.45 * i
        near = 0.55 if bone == "swirl.R" else 1.0  # the big one is beside the face, and must not come in over it
        rot[bone] = (0, s * 10 * near * math.sin(w - lag), s * (11 * near * math.sin(w - lag - 0.5) + 5 * (1.0 - near)))
        rot[f"{bone}.tip"] = (0, s * 25 * math.sin(w - lag - 0.9), s * 11 * math.sin(w - lag - 1.2))
    rot[WISP] = (7 * math.sin(w - 1.6), 0, 12 * math.sin(w - 1.9))
    look = 1.0 * math.sin(w + 1.2)
    rot |= {"eye.L": (0, 0, look), "eye.R": (0, 0, look), "mouth": (0, 0, look * 0.6)}
    rise = math.sin(late)
    breath = 1.0 + 0.045 * math.sin(late - 0.9)
    return rot, {"cloud": (0, 0, FLOAT + 0.012 + 0.047 * rise)}, {"tall": 1.0 + 0.04 * math.cos(late), "cheek.L": breath, "cheek.R": breath}


def move(keys: list, seats: dict, looks: list) -> Callable[[float], tuple]:
    """The pose function of a keyed move. keys: (frame, turns, curls back, tip's share, place, sizes); looks: (from, to, the parts of the
    face that come out from under the skin, those that go under it)."""
    full = []
    for frame, turns, back, share, place, sizes in keys:
        pose = dict(turns)
        swing(pose, dict.fromkeys(CURLS, 0.0) | back, share)
        full.append((frame, pose, {"cloud": place}, sizes))

    def at(t: float) -> tuple:
        frame = t * keys[-1][0]
        rot, loc, size = k.keyed(full, frame)
        # what hangs loose is late, the tips latest, and catches up as the move ends: the quiff and the curls settle last
        slack = k.smoothstep(0, 4, frame) * k.smoothstep(keys[-1][0], keys[-1][0] - 7, frame)
        for i, bone in enumerate(("tuft",) + CURLS):
            for part, late in ((bone, 1.5 + 0.5 * i), (f"{bone}.tip", 3.0 + 0.5 * i)):
                if part in rot:
                    rot[part] = k.keyed(full, max(0.0, frame - late * slack))[0][part]
        rot[WISP] = k.keyed(full, max(0.0, frame - 3.5 * slack))[0][WISP]
        size |= dict.fromkeys(seats, AWAY)
        fade = min(1.0, frame / BLEND_IN)  # how much of this move shows yet: what comes out goes further, to be out in time
        for first, end, shown, away in looks:
            if first - 1 <= frame <= end:
                for bone in shown:
                    shut, showing = bone.startswith("shut"), first <= frame < end
                    if not showing and (not shut or frame == 0):
                        continue
                    out = sunk(bone)
                    if shut and frame <= CUT_IN:
                        out += 0.004
                    if shut and frame == first:
                        out += READY
                    elif not showing:
                        out -= READY
                    loc[bone] = seats[bone][1] * (out / fade)
                    size[bone] = (1.0 - AWAY * (1.0 - fade)) / fade * size.pop(f"{bone} open", 1.0)
                if first <= frame < end:  # these sit on bones in the cloud's middle: smaller is deeper
                    # the eyes go a frame after the shut ones are out: so there is no moment with neither
                    size |= {bone: DRAWN_IN for bone in away if frame > first or not bone.startswith("eye")}
        size.pop("puff open", None)
        return rot, loc, size
    return at


# The game fades attack and hit in from the idle (TitanModel.BLENDS, 0.12 s), so their first frames show only in part. Over how many frames
# (test_gustling_moves.gd fails when the game's times change):
BLEND_IN = 0.12 * 30
REST = (0.0, 0.0, FLOAT)


def flung(*back: float) -> dict:
    return dict(zip(CURLS, back))


def full_cheeks(left: float, right: float, tall: float, open_: float) -> dict:
    return {"tall": tall, "cheek.L": left, "cheek.R": right, "puff open": open_}


# The game's strike lands 0.28 to 0.30 s after this starts (fight_fx.gd, MOVE_TIME): frame 8 to 9, so that is when it blows. The breath
# before it is quick. The big curl swings least: edge-on to the fight's camera it is a paddle.
ATTACK_KEYS = [
    (0, {"cloud": (0, 0, 0), "tuft": (0, 0, 0)}, {}, 0.7, REST, full_cheeks(1.0, 1.0, 1.0, 0.8)),
    # a quick breath: it leans back and grows, the cheeks fill, the curls come forward
    (4, {"cloud": (-14, 0, -4), "tuft": (-12, 0, 0)}, flung(-15, -13, -12, -12), 0.7, (0, 0.11, FLOAT + 0.04), full_cheeks(1.27, 1.24, 1.12, 0.8)),
    # the puff: far forward and flat, the cheeks empty, everything loose flung back
    (8, {"cloud": (8, 0, 3), "tuft": (16, 0, 0)}, flung(22, 18, 13, 17), 0.4, (0, -0.27, FLOAT + 0.01), full_cheeks(1.1, 1.1, 0.86, 1.8)),
    (11, {"cloud": (10, 0, 4), "tuft": (24, 0, 0)}, flung(34, 28, 15, 18), 1.2, (0, -0.32, FLOAT + 0.01), full_cheeks(0.97, 0.97, 0.87, 1.7)),
    (14, {"cloud": (6, 0, 3), "tuft": (16, 0, 0)}, flung(27, 23, 12, 15), 1.4, (0, -0.27, FLOAT + 0.015), full_cheeks(0.97, 0.97, 0.91, 1.0)),
    # its own wind blows it back: it bounces home, each bounce smaller, to the last frame
    (19, {"cloud": (-12, 0, -5), "tuft": (-20, 0, 0)}, flung(-15, -12, -8, -11), 1.3, (0, -0.02, FLOAT + 0.065), full_cheeks(1.0, 1.0, 1.11, 0.8)),
    (25, {"cloud": (10, 0, 8), "tuft": (20, 0, 0)}, flung(20, 18, 9, 16), 1.3, (0, 0.07, FLOAT), full_cheeks(1.04, 1.04, 0.91, 0.8)),
    (32, {"cloud": (-8, 0, -7), "tuft": (-15, 0, 0)}, flung(-15, -15, -8, -13), 1.4, (0, 0.02, FLOAT + 0.05), full_cheeks(1.0, 1.0, 1.06, 0.8)),
    (39, {"cloud": (5, 0, 5), "tuft": (11, 0, 0)}, flung(11, 11, 6, 10), 1.4, (0, -0.01, FLOAT), full_cheeks(1.0, 1.0, 0.965, 0.8)),
    (44, {"cloud": (-2.5, 0, -2.5), "tuft": (-6, 0, 0)}, flung(-6, -6, -6, -6), 1.4, (0, 0, FLOAT + 0.006), full_cheeks(1.0, 1.0, 1.015, 0.8)),
    (48, {"cloud": (0, 0, 0), "tuft": (0, 0, 0)}, {}, 0.7, REST, full_cheeks(1.0, 1.0, 1.0, 0.8)),
]
ATTACK_LOOKS = [(7, 16, ("puff",), ("mouth",)), (7, 16, ("shut.joy.L", "shut.joy.R"), ("eye.L", "eye.R"))]  # it blows with all its might
HIT_KEYS = [  # the fight squashes it too (fight_fx.gd, flinch): with more here its face would be a slit
    (0, {"cloud": (0, 0, 0), "tuft": (0, 0, 0)}, {}, 0.7, REST, {"tall": 1.0, "puff open": 0.8}),
    (3, {"cloud": (-13, 0, 7), "tuft": (22, 0, 0)}, flung(-20, -18, -15, -5), 0.7, (0, 0.13, FLOAT), {"tall": 0.92, "puff open": 0.8}),
    (7, {"cloud": (-11, 0, -7), "tuft": (-30, 0, 0)}, flung(24, 21, 18, 16), 1.3, (0, 0.21, FLOAT + 0.03), {"tall": 1.14, "puff open": 0.9}),
    # it shakes it off
    (11, {"cloud": (4, 0, 12), "tuft": (9, 0, -7)}, flung(-12, -11, 12, 11), 1.2, (0, 0.12, FLOAT), {"tall": 0.94, "puff open": 0.8}),
    (15, {"cloud": (1, 0, -11), "tuft": (-6, 0, 8)}, flung(11, 10, -11, -10), 1.3, (0, 0.06, FLOAT + 0.012), {"tall": 1.04, "puff open": 0.7}),
    (19, {"cloud": (0, 0, 9), "tuft": (6, 0, -8)}, flung(-10, -9, 10, 9), 1.3, (0, 0.02, FLOAT), {"tall": 0.98, "puff open": 0.7}),
    (24, {"cloud": (0, 0, 0), "tuft": (0, 0, 0)}, {}, 0.7, REST, {"tall": 1.0, "puff open": 0.8}),
]
# At once: at frame 1 the game shows at most 28 % of this move, so what comes out goes that much further (move()).
HIT_LOOKS = [(1, 17, ("shut.L", "shut.R"), ("eye.L", "eye.R")), (1, 20, ("puff",), ("mouth",))]


def walk_pose(t: float) -> tuple:
    """Swimming through the air: tipped into the wind, it paddles with the curls of one side, then of the other, and rolls and rises with
    each stroke; the quiff blows back."""
    w = 2 * math.tau * t
    rot = {"cloud": (17 + 6 * math.sin(w + 0.5), 7 * math.sin(w / 2 + 0.6), 8 * math.sin(w / 2)),
           "tuft": (-19 + 6 * math.sin(w - 0.8), -8 * math.sin(w / 2 - 0.5), 0)}
    for bone in CURLS:
        s = 1 if ".L" in bone else -1
        back = 14 if bone == "swirl.R.2" else 12  # further back they turn edge-on to a fight's camera
        beat = w / 2 + (0.0 if s > 0 else math.pi) - (0.5 if bone.endswith(".2") else 0.0)
        beat += 0.45 * math.sin(beat)  # quick back, slow forward
        rot[bone] = (0, s * 10 * math.sin(beat - 0.8), s * (back + (11 if bone == "swirl.R" else 17) * math.sin(beat)))
        rot[f"{bone}.tip"] = (0, s * 18 * math.sin(beat - 1.4), s * (12 + 20 * math.sin(beat - 1.0)))
    rot[WISP] = (-6 + 9 * math.sin(w - 1.6), 0, 14 * math.sin(w - 1.9))
    return rot, {"cloud": (0, -0.045 * math.sin(w - 0.2), FLOAT + 0.055 + 0.04 * math.sin(w - 0.6))}, {"tall": 1.0 + 0.1 * math.sin(w + 1.0)}


CLIPS = {"idle": 90, "attack": 48, "hit": 24, "walk": 30}  # frames


def build_moves(rig: bpy.types.Object, seats: dict) -> None:
    waiting = dict.fromkeys(seats, AWAY)

    def calm(pose_fn: Callable[[float], tuple]) -> Callable[[float], tuple]:
        def at(t: float) -> tuple:
            rot, loc, size = pose_fn(t)
            return rot, loc, size | waiting
        return at
    poses = {"idle": calm(idle_pose), "attack": move(ATTACK_KEYS, seats, ATTACK_LOOKS),
             "hit": move(HIT_KEYS, seats, HIT_LOOKS), "walk": calm(walk_pose)}
    k.build_clips(rig, poses["idle"], k.sampled(poses["attack"], CLIPS["attack"]), idle_frames=CLIPS["idle"], idle_step=1,
                  extra={"hit": k.sampled(poses["hit"], CLIPS["hit"]), "walk": k.sampled(poses["walk"], CLIPS["walk"], loop=True)})
    cloud = rig.pose.bones["cloud"]
    for clip, frames in CLIPS.items():
        rig.animation_data.action = bpy.data.actions[clip]
        for frame in range(frames + 1):
            tall = poses[clip](frame % frames / frames if clip in ("idle", "walk") else frame / frames)[2]["tall"]
            cloud.scale = (tall ** -0.5, tall, tall ** -0.5)
            cloud.keyframe_insert("scale", frame=frame, group=cloud.name)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


def sockets(body: bpy.types.Object) -> None:
    for s in (1, -1):
        k.eye_socket(body, shape.FACE, k.mirror(EYE_WAY, s), EYE_SIZE, depth=0.14, rim=0.1)  # a higher rim catches the night light as a ring


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = shape.build_cloud("Gustling", TRIS, sockets)
    print("folded corners smoothed:", k.iron_folds(body))
    SKIN.append(k.body_bvh(body))
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.9, ao=0.3, top=0.06, relief=soft_lumps)
    face, seats = build_face(body, mats)
    curls = shape.build_curls(mats["M_Swirl"], tuple(WHITE))
    rig = k.build_rig("Gustling", bone_specs(curls, seats))
    weigh(body, rig, curls, face)
    build_moves(rig, seats)
    k.finish(TITAN_ID, a, body, rig, [ob for group in (face, curls) for obs in group.values() for ob in obs])


main()
