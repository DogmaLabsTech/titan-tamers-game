"""Builds Cinderpup (the ember puppy, Blazehound's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_cinderpup.py -- \
      --out assets/titans/cinderpup.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a chubby, bouncy orange puppy with a big round head, big shiny brown eyes, a small
dark nose and an open happy smile; floppy ears folding over at the crown's corners, deep red, their ends
burning; a plump body on short sturdy legs; a lighter muzzle, bib and belly, deeper red paws with round toes; a
tail that runs on into a bushy flame, carried up over its back. About 0.74 m to the top of its ears (0.79 m to the tail's
tip), 1.1 m from nose to flame
(Blazehound, its next stage, is 1.42 m tall); front faces -Y.

Its fire is one skin per ear and one for the tail (flame_mass: licks fused into one body, painted by how far
up its lick each point is), and climbs into the coat as painted tongues (tongue) with a baked glow; a
faint glow in all of its fur keeps it orange at night.

Moves with weight, sampled on every frame, paws held where they stand: `idle` (4 s: breathing, the tail
wagging, a sniff, a curious head tilt with the floppy ears swinging after it, a glad little bounce), `attack`
(1.5 s: a play bow with the rump wiggling, a bouncy pounce with its fires flaring, a landing that sinks past
rest, a hop back), `hit` (0.9 s: knocked back, then it shakes it off) and `walk` (0.67 s: a quick, bouncy
puppy trot on the spot).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "cinderpup"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.32, 0.10, 0.018), 0.5, 0.0, 0.0),
    "M_Pupil": ((0.025, 0.008, 0.004), 0.5, 0.0, 0.0),
    "M_Dark": ((0.035, 0.012, 0.006), 0.6, 0.0, 0.0),
    "M_Nose": ((0.05, 0.016, 0.01), 0.3, 0.0, 0.0),
    "M_Mouth": ((0.275, 0.032, 0.024), 0.7, 0.0, 0.0),
    "M_Tongue": ((0.85, 0.22, 0.2), 0.6, 0.0, 0.0),
}
FUR = Vector((0.49, 0.08, 0.006))  # deeper than the card: the game's light and grade lift it back to its orange-red
FUR_BACK = Vector((0.31, 0.025, 0.004))
FUR_LOW = Vector((0.62, 0.155, 0.012))  # gold-orange low on its sides, towards the belly
EAR = Vector((0.27, 0.014, 0.004))  # the flaps a darker orange-red, so they read apart from the head
EAR_IN = Vector((0.24, 0.013, 0.004))
SOCK = Vector((0.3, 0.022, 0.005))
EMBER = Vector((0.68, 0.105, 0.005))
GLOW = (1.0, 0.34, 0.03)  # the fire's own light in the coat
WARMTH = (0.2, 0.034, 0.001)  # the ember in all of it: at night it stays orange, never brown
CREAM = (0.86, 0.33, 0.045)
BLUSH = (0.82, 0.07, 0.02)
BROW = (0.95, 0.4, 0.05)
EYE_WHITE = (0.92, 0.86, 0.78)
EYE_WAY = (0.51, -1.0, 0.16)  # from the middle of the head
EYE_SIZE = (0.063, 0.074)

HEAD = Vector((0.0, -0.20, 0.50))
MUZZLE = Vector((0.0, -0.414, 0.432))
FRONT = [(0.10, -0.11, 0.25), (0.105, -0.086, 0.145), (0.10, -0.13, 0.055), (0.10, -0.20, 0.02)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.105, 0.17, 0.25), (0.115, 0.222, 0.145), (0.105, 0.215, 0.06), (0.105, 0.15, 0.02)]  # hip, knee, hock, toe
TAIL = [((0.0, 0.25, 0.325), 0.05), ((0.0, 0.325, 0.34), 0.05), ((0.0, 0.378, 0.395), 0.038), ((0.0, 0.4, 0.458), 0.024)]
EAR_PATH = [(0.142, -0.15, 0.648), (0.21, -0.158, 0.688), (0.278, -0.156, 0.662),
            (0.325, -0.148, 0.59), (0.345, -0.136, 0.52), (0.342, -0.124, 0.468)]  # the crown's corner, over the fold, down the flap
EAR_RADII = [(0.066, 0.064, 0.05), (0.056, 0.078, 0.046), (0.046, 0.096, 0.066),
             (0.037, 0.104, 0.09), (0.035, 0.096, 0.076), (0.026, 0.06, 0.036)]
EAR_YAW = -34.0  # degrees the flap's broad side turns to the front, so it reads as a flap from there too
TRI_BUDGET_BODY = 14150
VOXEL = 0.006
RELAX = 12


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    """As on the card: a big ball of a head with chubby cheeks on a plump pear of a body, broad floppy ears that fold
    over at the crown's corners, short legs with a haunch and a shoulder on big round paws. No sculpted tufts: at this
    size they read as torn skin; the coat's tufts are painted. The toes are pressed in after the smoothing (carve)."""
    def mirror(blobs, sign):
        return [(tuple(sx(c, sign)), half, (rx, ry * sign, rz * sign)) for c, half, (rx, ry, rz) in
                ((b[0], b[1], b[2] if len(b) > 2 else (0, 0, 0)) for b in blobs)]

    blobs = k.labelled("Chest", [((0, -0.095, 0.283), (0.152, 0.146, 0.148))])
    blobs += [((0, 0.03, 0.258), (0.176, 0.165, 0.163))]  # round tummy
    blobs += k.labelled("Rump", [((0, 0.15, 0.284), (0.176, 0.142, 0.158))])
    blobs += k.labelled("Neck", [((0, -0.14, 0.385), (0.1, 0.098, 0.092))])
    blobs += k.labelled("Head", [
        ((0, -0.198, 0.524), (0.226, 0.208, 0.214)),
        ((0, -0.302, 0.548), (0.158, 0.09, 0.115)),  # the brow over the eyes
    ])
    blobs += k.labelled("Muzzle", [(tuple(MUZZLE), (0.098, 0.084, 0.06))])
    blobs += k.labelled("Jaw", [((0, -0.386, 0.377), (0.092, 0.084, 0.055))])
    for s in (1, -1):
        side = k.side(s)
        blobs += k.labelled(f"{side} cheek", mirror([((0.126, -0.3, 0.432), (0.112, 0.098, 0.094), (0, -9, 0))], s), "Cheeks")

        # Out from the crown's corner, over, and down clear of the head.
        ear = [(p, r, (tilt, turn, EAR_YAW)) for p, r, tilt, turn in
               zip(EAR_PATH, EAR_RADII, (0, 0, 4, 8, 10, 12), (-30, 10, -36, -16, -5, 6))]
        blobs += k.labelled(f"{side} ear", mirror(ear, s), "Ears")

        front = [
            (FRONT[0], (0.08, 0.08, 0.1)),
            ((0.107, -0.119, 0.155), (0.055, 0.057, 0.082), (-8, 0, 0)),
            ((0.105, -0.128, 0.09), (0.044, 0.045, 0.06)),
        ]
        back = [
            ((0.129, 0.148, 0.228), (0.1, 0.12, 0.122), (-24, 0, 0)),
            ((0.118, 0.17, 0.158), (0.06, 0.068, 0.066)),
            ((0.111, 0.214, 0.104), (0.039, 0.042, 0.07), (24, 0, 0)),
        ]
        blobs += k.labelled(f"{side} front leg", mirror(front, s), "Legs")
        blobs += k.labelled(f"{side} back leg", mirror(back, s), "Legs")
        for leg, (x, y, _) in (("front", FRONT[2]), ("back", HIND[2])):
            paw = [((x, y - 0.012, 0.047), (0.071, 0.068, 0.05))]  # its sole on the ground, not through it
            for i in (-1, 0, 1):
                paw.append(((x + i * 0.043, y - (0.058 if i else 0.071), 0.039), (0.033, 0.044, 0.041), (0, 0, i * 12)))
            blobs += k.labelled(f"{side} {leg} paw", mirror(paw, s), "Paws")
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=4))
    return blobs


def carve(body) -> None:
    """Presses the clefts between the toes into the smooth paws."""
    clefts = [sx((x + i * 0.0215, y - 0.085, 0.04), s) for x, y, _ in (FRONT[2], HIND[2]) for i in (-1, 1) for s in (1, -1)]
    moved = []
    for v in body.data.vertices:
        co, deep = v.co, 0.0
        if co.z < 0.1:
            deep = max(math.exp(-((co.x - c.x) / 0.0075) ** 2) * k.smoothstep(0.052, 0.012, abs(co.y - c.y + 0.012)) for c in clefts)
            deep *= k.smoothstep(0.0, 0.012, co.z) * k.smoothstep(0.1, 0.07, co.z)
        moved.append(co - v.normal * 0.011 * deep)
    for v, co in zip(body.data.vertices, moved):
        v.co = co
    body.data.update()


def pinch_neck(body) -> None:
    """Draws the neck in all round but under the chin, so the head sits on the body as a ball of its own from behind too."""
    for v in body.data.vertices:
        co = v.co
        level = 0.4 + 0.16 * (co.y + 0.13)  # the crease climbs a little to the back
        ring = math.exp(-((co.z - level) / 0.042) ** 2) * k.smoothstep(-0.27, -0.17, co.y) * k.smoothstep(0.09, 0.0, co.y) * k.smoothstep(0.27, 0.23, abs(co.x))  # not the tail, as high as the neck
        v.co = Vector((co.x * (1.0 - 0.29 * ring), -0.13 + (co.y + 0.13) * (1.0 - 0.29 * ring), co.z))
    body.data.update()


def sculpt():
    """k.soft_body with the toes carved between its smoothing and its thinning out."""
    blobs = body_blobs()
    body = k.metaball_mesh("Cinderpup", blobs)
    k.remesh_and_sole(body, VOXEL, True, RELAX)
    pinch_neck(body)
    carve(body)
    k.decimate(body, TRI_BUDGET_BODY)
    for p in body.data.polygons:
        p.use_smooth = True
    k.label_soft(body, blobs)
    return body


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    c = FUR.lerp(FUR_BACK, k.smoothstep(0.1, 0.9, n.z) * k.smoothstep(0.3, 0.42, co.z) * k.smoothstep(-0.25, -0.05, co.y) * 0.9)
    c = c.lerp(FUR_LOW, k.smoothstep(0.27, 0.17, co.z) * k.smoothstep(0.25, -0.3, n.z) * k.smoothstep(0.1, 0.16, co.z) * 0.8)
    p = Vector((abs(co.x), co.y, co.z))
    near = min((p - Vector(e)).length for e in EAR_PATH[2:])  # the hanging flap, not where it joins the crown
    ear = k.smoothstep(0.139, 0.09, near) * k.smoothstep(0.205, 0.25, abs(co.x)) * k.smoothstep(0.3, 0.36, co.z)
    inner = k.smoothstep(0.0, -0.6, n.x * (1 if co.x > 0 else -1)) * k.smoothstep(0.24, 0.285, abs(co.x))  # the side facing the head, in its shade; not the fold by the cheek
    c = c.lerp(EAR, ear).lerp(EAR_IN, ear * inner)
    c = c.lerp(SOCK, k.smoothstep(0.15, 0.05, co.z) * 0.8)  # the paws a deeper red
    return tuple(c)


def fire(co: Vector) -> tuple:
    """How near a flame's root is, on the ears and on the tail: 1 at the tip, 0 where the fire in the fur ends."""
    p = Vector((abs(co.x), co.y, co.z))
    return (k.smoothstep(0.2, 0.03, (p - Vector((0.338, -0.12, 0.4))).length) * k.smoothstep(0.255, 0.285, p.x),
            k.smoothstep(0.3, 0.05, (p - Vector(TAIL[-1][0]) - Vector((0, 0.01, 0.02))).length) * k.smoothstep(0.24, 0.36, p.y))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the lighter parts (muzzle, belly; the chest's is painted per pixel in shade()). G, B: the fire in the fur of the
    ears and of the tail."""
    d = math.hypot(co.x / 0.12, (co.z - MUZZLE.z + 0.012) / 0.078) + 2.0 * k.smoothstep(-0.29, -0.23, co.y)  # an oval seen from the front
    face = min(1.0, max(0.0, 0.5 + (1.0 - d) * 3.0)) * k.smoothstep(0.15, -0.2, n.y)
    belly = k.smoothstep(0.25, 0.185, co.z) * k.smoothstep(0.172, 0.12, abs(co.x)) * k.smoothstep(0.19, 0.10, co.y) * \
        k.smoothstep(-0.16, -0.08, co.y) * k.smoothstep(0.1, 0.14, co.z)  # never down onto the paws
    return (max(face, belly), *fire(co))


def strokes(sh: k.Shader, weight, length: float, width: float, amount: float) -> None:
    """The coat as soft brush strokes, combed down the sides and back along the top: light and dark with no hard edge
    (Shader.fur's tufts have one, which reads as scales on a coat this plain)."""
    nz = sh.node("ShaderNodeSeparateXYZ")
    sh.link(sh.node("ShaderNodeNewGeometry").outputs["Normal"], nz.inputs[0])
    flat = sh.ramp(sh.math("ABSOLUTE", nz.outputs["Z"]), 0.5, 0.9)
    sway = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    sway.inputs["Detail"].default_value = 1.0
    sh.link(sh.scaled_pos(1 / 0.2), sway.inputs["Vector"])

    def brush(scale: tuple):
        at = sh.node("ShaderNodeVectorMath", operation="ADD")
        sh.link(sh.scaled_pos(scale), at.inputs[0])
        bend = sh.node("ShaderNodeVectorMath", operation="SCALE")
        sh.link(sway.outputs["Color"], bend.inputs[0])
        bend.inputs["Scale"].default_value = 1.0
        sh.link(bend.outputs[0], at.inputs[1])
        n = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
        n.inputs["Detail"].default_value = 1.0
        sh.link(at.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    down, back = brush((1 / width, 1 / width, 1 / length)), brush((1 / width, 1 / length, 1 / width))
    mark = sh.math("ADD", sh.math("MULTIPLY", down, sh.math("SUBTRACT", 1.0, flat)), sh.math("MULTIPLY", back, flat))
    sh.colour = sh.mix(sh.colour, sh.hue_sat(sh.colour, 0.005, 0.99, 1.0 + 2 * amount), sh.math("MULTIPLY", sh.ramp(mark, 0.5, 0.68), weight))
    sh.colour = sh.mix(sh.colour, sh.hue_sat(sh.colour, -0.005, 1.02, 1.0 - 1.8 * amount), sh.math("MULTIPLY", sh.ramp(mark, 0.49, 0.32), weight))
    sh.add_height(sh.math("MULTIPLY", sh.math("SUBTRACT", mark, 0.5), weight), 0.0003)


def tongue(sh: k.Shader, base, up, facing, length: float, width: float, lean: float, soft: float = 0.1):
    """A mask (0 to 1) shaped like one pointed tongue of flame on the skin, worked out per pixel: from `base` along `up`,
    leaning to its side as it climbs, seen from the way `facing` points."""
    facing = Vector(facing).normalized()
    up = Vector(up)
    up = (up - facing * up.dot(facing)).normalized()
    across = up.cross(facing)
    off = sh.node("ShaderNodeVectorMath", operation="SUBTRACT")
    sh.link(sh.pos, off.inputs[0])
    off.inputs[1].default_value = tuple(base)

    def along(axis: Vector, size: float, source=None):
        n = sh.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        sh.link(source or off.outputs[0], n.inputs[0])
        n.inputs[1].default_value = tuple(axis / size)
        return n.outputs["Value"]

    v = along(up, length)
    u = sh.math("SUBTRACT", along(across, width * 0.5), sh.math("MULTIPLY", sh.math("MULTIPLY", v, sh.math("ABSOLUTE", v)), lean))
    left = sh.math("MAXIMUM", sh.math("SUBTRACT", 1.0, v), 0.0)
    half = sh.math("MULTIPLY", sh.math("POWER", left, 0.85), sh.ramp(v, -0.5, 0.25, 0.6, 1.0))
    inside = sh.ramp(sh.math("SUBTRACT", half, sh.math("ABSOLUTE", u)), 0.0, soft)
    side = sh.ramp(along(facing, 1.0, sh.node("ShaderNodeNewGeometry").outputs["Normal"]), 0.05, 0.35)
    near = sh.ramp(sh.math("ABSOLUTE", along(facing, 1.0)), 0.075, 0.06)  # this flap only, not the head behind it
    return sh.math("MULTIPLY", sh.math("MULTIPLY", inside, side), sh.math("MULTIPLY", near, sh.ramp(v, -0.9, -0.6)))


def burning_ears(sh: k.Shader) -> None:
    """Fire painted up each ear's flap from the flames at its end, as on the card: tongues of the fire's own
    orange over the deep red, on the outer and on the inner side."""
    turn = math.radians(EAR_YAW)
    broad, face = Vector((-math.sin(turn), math.cos(turn), 0.0)), Vector((math.cos(turn), math.sin(turn), 0.0))
    end = Vector(EAR_PATH[-1]) + Vector((0, 0, -0.02))
    tongues = [(-0.066, 0.115, 0.062, 0.5), (-0.022, 0.18, 0.074, -0.5), (0.03, 0.135, 0.068, 0.6), (0.068, 0.2, 0.066, -0.55)]  # along the flap, length, width, lean
    for s in (1, -1):
        for out in (1, -1):
            for w, length, width, lean in tongues:
                mask = tongue(sh, sx(end + broad * w, s), (0.0, 0.0, 1.0), sx(face * out, s), length, width, lean * out * s, soft=0.65)
                sh.tint(mask, FLAME_ORANGE, 0.95)
                sh.add_glow(sh.math("MULTIPLY", mask, 0.65), GLOW)


# Tufts of the coat, drawn as a few crisp pointed strokes where a puppy is fluffy (cheeks, nape, haunches, crown): (its root, the way it points, the way it
# faces, length, width, lean), +X side; one on the middle line stands once.
TUFTS = [
    ((0.205, -0.262, 0.475), (0.1, 0.6, -1.0), (1.0, -0.35, -0.1), 0.085, 0.042, 0.4),  # cheeks
    ((0.215, -0.21, 0.5), (0.1, 0.6, -1.0), (1.0, -0.2, -0.1), 0.07, 0.036, 0.4),
    ((0.172, 0.215, 0.27), (0.0, 0.55, -1.0), (1.0, 0.3, 0.0), 0.1, 0.066, 0.35),  # haunches
    ((0.175, 0.145, 0.25), (0.0, 0.55, -1.0), (1.0, 0.1, 0.0), 0.08, 0.056, 0.35),
    ((0.0, 0.0, 0.52), (0.0, 0.35, -1.0), (0.0, 1.0, 0.25), 0.11, 0.075, 0.0),  # the nape's ruff
    ((0.066, -0.012, 0.515), (0.12, 0.3, -1.0), (0.35, 1.0, 0.2), 0.09, 0.066, 0.25),
    ((0.126, -0.045, 0.5), (0.2, 0.25, -1.0), (0.75, 0.8, 0.1), 0.07, 0.056, 0.3),
    ((0.0, -0.29, 0.69), (0.0, -1.0, -0.4), (0.0, -0.5, 1.0), 0.07, 0.034, 0.0),  # the crown, over the brow
    ((0.034, -0.275, 0.695), (0.25, -1.0, -0.4), (0.1, -0.5, 1.0), 0.05, 0.028, 0.3),
]
BIB = [(-0.066, 0.1, 0.075, 0.25), (-0.024, 0.125, 0.078, 0.1), (0.024, 0.125, 0.078, -0.1), (0.066, 0.1, 0.075, -0.25)]  # across, length, width, lean


def shade(sh: k.Shader) -> None:
    sh.region(0, CREAM, width=0.45)
    sh.tint(sh.oval((0.0, -0.23, 0.3), (0.0, -1.0, 0.1), (0.108, 0.095), soft=0.35), CREAM, 0.92)  # a fluffy bib, its lower edge in tufts
    for x, length, width, lean in BIB:
        sh.tint(tongue(sh, (x, -0.235, 0.255), (0.0, 0.1, -1.0), (0.0, -1.0, 0.0), length, width, lean, soft=0.2), CREAM, 0.92)
    # Soft broad strokes down the coat, and a calm clean face.
    face = sh.oval((0.0, -0.4, 0.5), (0.0, -1.0, 0.15), (0.26, 0.24), soft=0.6)
    strokes(sh, sh.math("SUBTRACT", 1.0, sh.math("MULTIPLY", face, 0.7)), length=0.09, width=0.034, amount=0.008)
    for root, way, out, length, width, lean in TUFTS:
        for s in ((1, -1) if root[0] else (1,)):
            for up, colour, much in ((0.0, SOCK, 0.4), (0.014, FUR_LOW, 0.62)):  # its shade, and the tuft a little above it
                at = Vector(root) - Vector(way).normalized() * up
                sh.tint(tongue(sh, sx(at, s), sx(way, s), sx(out, s), length, width, lean * s, soft=0.25), colour, much)
    sh.tint(sh.ramp(sh.masks[2], 0.0, 0.7), EMBER, 0.95)  # the tail warms to an ember, bit by bit
    sh.add_glow(sh.math("MULTIPLY", sh.ramp(sh.masks[2], 0.2, 1.0), 0.06), GLOW)
    for at, out, size in (((0.2, -0.06, 0.4), (1.0, 0.15, 0.1), (0.15, 0.17)), ((0.0, 0.27, 0.36), (0.0, 1.0, 0.7), (0.13, 0.11))):
        for s in ((1, -1) if at[0] else (1,)):  # firelight on the cheeks and shoulders beside its ears, and on its rump
            sh.add_glow(sh.math("MULTIPLY", sh.oval(sx(at, s), sx(out, s), size, soft=1.0), 0.13), GLOW)
    ember = sh.ramp(sh.masks[1], 0.12, 0.8)
    sh.tint(ember, EMBER, 0.95)  # the flap's end, where its flames take over
    sh.add_glow(sh.math("MULTIPLY", ember, 0.06), GLOW)
    burning_ears(sh)
    sh.add_glow(1.0, WARMTH)
    for s in (1, -1):
        sh.tint(sh.oval(sx((0.13, -0.37, 0.435), s), (0.55 * s, -1.0, 0.05), (0.034, 0.024), soft=0.9), BLUSH, 0.5)  # cheeks
        sh.tint(sh.oval(sx((0.085, -0.36, 0.64), s), (0.35 * s, -1.0, 0.6), (0.021, 0.013), turn=-14 * s, soft=0.45), BROW, 0.9)  # the card's brow spots
        for x, y, _ in (FRONT[2], HIND[2]):  # the lines between its toes (low only: the hind ones' would show on the chest)
            for i in (-1, 1):
                line = sh.oval(sx((x + i * 0.0215, y - 0.1, 0.038), s), (0.1 * i * s, -1.0, 0.45), (0.0042, 0.024), soft=0.7)
                sh.tint(sh.math("MULTIPLY", line, sh.ramp(sh.comp(2), 0.085, 0.07)), EAR_IN, 0.85)


def eye_at(body, s: int) -> tuple:
    """(the middle of an eye on the skin, the way it faces, its up)."""
    loc, nrm = k.surface(k.body_bvh(body), HEAD, Vector((EYE_WAY[0] * s, *EYE_WAY[1:])))
    return loc, nrm, (Vector((0, 0, 1)) - nrm * nrm.z).normalized()


def eye_socket(body, s: int, depth: float = 0.011) -> None:
    """Sets an eye into the face: a shallow hollow with soft walls round it, so from the side it is not a disc stuck on."""
    loc, nrm, up = eye_at(body, s)
    across = up.cross(nrm)
    for v in body.data.vertices:
        rel = v.co - loc
        if abs(rel.dot(nrm)) < 0.07:
            v.co -= nrm * (depth * k.smoothstep(1.5, 1.05, math.hypot(rel.dot(across) / EYE_SIZE[0], rel.dot(up) / EYE_SIZE[1])))
    body.data.update()


# ---- 3. hard parts ---------------------------------------------------------------------------
SHUT_DEPTH = 0.036  # how deep in the head the shut eyes wait


def shut_eye(bvh, body, mats: dict, s: int):
    """An eye squeezed shut, drawn as a bold > or < pointing at the nose. It waits inside the head; make_faces brings it out as
    the open eye sinks in."""
    loc, nrm, up = eye_at(body, s)
    across = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
    line, radii = [], []
    for i in range(13):
        t = i / 6 - 1  # -1 and 1 at its two outer ends, 0 at its point
        at = loc + across * (EYE_SIZE[0] * (1.3 * math.sqrt(t * t + 0.02) - 0.78)) + up * (EYE_SIZE[1] * 0.46 * t)
        hit, _ = k.surface(bvh, at - nrm * 0.05, nrm)
        line.append(hit + nrm * (0.003 - SHUT_DEPTH))
        radii.append(0.0068 * (1.0 - 0.6 * t ** 4))
    return k.part(f"ShutEye{s}", k.tube(line, radii, 6), mats["M_Dark"], smooth=True, label=f"{k.side(s)} eye", group="Eyes")


def build_face(body, mats: dict) -> dict:
    """Big shiny eyes, the nose, the open smile with a tongue, by the bone each rides (face_bones)."""
    bvh = k.body_bvh(body)
    eyes, parts, mouth_parts = {}, [], []
    for s in (1, -1):
        eyes["eye.L" if s > 0 else "eye.R"] = k.cartoon_eye(bvh, HEAD, Vector((EYE_WAY[0] * s, *EYE_WAY[1:])), mats, s, size=EYE_SIZE, lid_width=0.006, white=EYE_WHITE,
                               iris_share=(0.93, 0.95), look=(-0.03, 0.035))
        eyes["shut.L" if s > 0 else "shut.R"] = [shut_eye(bvh, body, mats, s)]
    loc, nrm = k.surface(bvh, MUZZLE, Vector((0, -1.0, 0.39)))
    nose = k.ellipsoid(loc + nrm * 0.002, Vector((0.038, 0.027, 0.025)), (20, 10))
    for v in nose.verts:  # broad across the bridge, a rounded point at the bottom
        v.co.x *= 1.0 + 0.35 * (v.co.z - loc.z) / 0.025
    parts.append(k.part("Nose", nose, mats["M_Nose"], smooth=True, label="Nose"))

    # Use a common projection for the lip, opening and tongue so their edges meet on the round jaw.
    def skin(x, z, lift):
        hit, _ = k.surface(bvh, (x, -0.34, z), (0, -1, 0))
        return hit + Vector((0, -lift, 0))

    def lip(t):
        return 0.408 + 0.004 * t * t + 0.009 * t ** 4

    m = {"label": "Mouth", "smooth": True}
    mouth = k.ellipsoid(Vector(), Vector((1, 1, 1)), (40, 14))
    inside = {}
    for v in mouth.verts:
        x, y, z = v.co
        deep = k.smoothstep(1.0, 0.35, math.hypot(x, z + 0.25))  # dark in its middle, redder towards its rim
        inside[v] = tuple(Vector((1.0, 1.0, 1.0)).lerp(Vector((0.24, 0.19, 0.22)), deep))
        round_ = abs(x) ** 2.6 * (1 if x > 0 else -1)  # its corners a little more pointed than an oval's
        v.co = skin((0.7 * x + 0.3 * round_) * 0.062, lip(x) + z * (0.002 if z > 0 else 0.05), 0.0005 - y * 0.005)
    mouth_parts.append(k.part("Mouth", mouth, mats["M_Mouth"], colours=inside, **m))
    tongue_mesh = k.ellipsoid(Vector(), Vector((0.033, 0.007, 0.013)), (16, 7))
    for v in tongue_mesh.verts:
        x, y, z = v.co
        v.co = skin(x, 0.374 + z + 3 * x * x, 0.0035 - 0.6 * y)
    mouth_parts.append(k.part("Tongue", tongue_mesh, mats["M_Tongue"], **m))
    line, radii = [], []
    for i in range(29):
        t = 1.14 * (i / 14 - 1)
        line.append(skin(0.061 * t, lip(t), 0.0042 - 0.0022 * (t / 1.14) ** 4))
        radii.append(0.0046 * (1 - 0.95 * abs(t / 1.14) ** 4))
    mouth_parts.append(k.part("Smile", k.tube(line, radii, 8), mats["M_Dark"], **m))
    nose_line = [skin(0, lip(0) + i * 0.005, 0.004) for i in range(7)]
    parts.append(k.part("NoseLine", k.tube(nose_line, 0.0035, 6), mats["M_Dark"], **m))
    return {**eyes, "head": parts, "mouth": mouth_parts}


FLAME_DEEP = Vector((0.5, 0.03, 0.002))  # between two licks
FLAME_ORANGE = Vector((0.95, 0.25, 0.006))
FLAME_YELLOW = Vector((1.0, 0.68, 0.075))
FLAME_RIM = Vector((0.85, 0.105, 0.003))


def flame_colour(t: float, notch: float, middle: float) -> tuple:
    """The fire's paint `t` of the way up a lick: the ember the fur ends in at its root, orange, then a bright yellow core up its `middle` inside
    a deep orange rim and tip; red-orange in the `notch` between two licks."""
    c = EMBER.lerp(FLAME_ORANGE, k.smoothstep(-0.1, 0.1, t)).lerp(FLAME_YELLOW, k.smoothstep(0.0, 0.3, t) * k.smoothstep(0.1, 0.65, middle))
    c = c.lerp(FLAME_ORANGE, 0.35 * k.smoothstep(0.7, 1.0, t))
    c = c.lerp(FLAME_RIM, (1.0 - middle) * k.smoothstep(0.05, 0.25, t) * k.smoothstep(1.0, 0.65, t) * 0.85)
    return tuple(c.lerp(FLAME_DEEP, notch * k.smoothstep(0.02, 0.2, t) * 0.8))


class Lick:
    """One tongue of a fire, a flame's own shape: it swells low, draws in to a long point and snakes as it goes. From `root`
    out along `way`, climbing towards `rise` (`bend` of its length), swaying `wave` of its length to the side of its broad face."""

    def __init__(self, root, way, length: float, width: float, rise=(0, 0, 1), bend: float = 0.5, wave: float = 0.1, thick: float = 0.55, face=(0, -1, 0)):
        root, way, rise, face = Vector(root), Vector(way).normalized(), Vector(rise).normalized(), Vector(face).normalized()
        side = way.cross(face).normalized()
        steps = 18
        self.t = [i / steps for i in range(steps + 1)]
        self.at = [root + way * (length * t * (1.0 - 0.4 * bend * t)) + rise * (length * bend * t * t)
                   + side * (length * wave * math.sin(1.9 * math.pi * t) * (0.45 + 0.55 * t)) for t in self.t]
        self.r = [0.5 * width * 1.62 * (t + 0.16) ** 0.45 * (1.0 - t) ** 1.12 + 0.0024 for t in self.t]
        self.thick, self.face = thick, face

    def mesh(self, bm) -> None:
        """A closed tube, flattened across `face`."""
        rings = []
        for i, (p, r) in enumerate(zip(self.at, self.r)):
            along = (self.at[min(i + 1, len(self.at) - 1)] - self.at[max(i - 1, 0)]).normalized()
            thin = (self.face - along * self.face.dot(along)).normalized()
            wide = along.cross(thin)
            rings.append([bm.verts.new(p + wide * (math.cos(a) * r) + thin * (math.sin(a) * r * (self.thick + (1.0 - self.thick) * self.t[i])))
                          for a in (2 * math.pi * j / 12 for j in range(12))])
        for r0, r1 in zip(rings, rings[1:]):
            for j in range(12):
                bm.faces.new((r0[j], r0[(j + 1) % 12], r1[(j + 1) % 12], r1[j]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])

    def near(self, co: Vector) -> tuple:
        """(distance to its core over its radius there, how far up it: a little under 0 below its root) for a point."""
        best = (9.0, 0.0)
        for i in range(len(self.at) - 1):
            a, b = self.at[i], self.at[i + 1]
            u = (co - a).dot(b - a) / max((b - a).length_squared, 1e-9)
            u = min(1.6 if i == len(self.at) - 2 else 1.0, max(-6.0 if i == 0 else 0.0, u))
            d = (co - a.lerp(b, min(1.0, max(u, 0.0)))).length / max(self.r[i] + (self.r[i + 1] - self.r[i]) * min(1.0, max(u, 0.0)), 0.004)
            if d < best[0]:
                best = (d, self.t[i] + (self.t[i + 1] - self.t[i]) * u)
        return best


def drop_crumbs(bm) -> None:
    """Keeps only the biggest piece of a mesh: thinning out can break a crumb off a point."""
    left, pieces = set(bm.verts), []
    while left:
        piece, edge = set(), [left.pop()]
        while edge:
            v = edge.pop()
            piece.add(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in left:
                    left.discard(w)
                    edge.append(w)
        pieces.append(piece)
    pieces.sort(key=len)
    if len(pieces) > 1 and len(pieces[-2]) > 12:
        raise RuntimeError(f"flame_mass: a lick of {len(pieces[-2])} points stands clear of its fire: move its root into the heart")
    bmesh.ops.delete(bm, geom=[v for piece in pieces[:-1] for v in piece], context="VERTS")


def flame_mass(name: str, licks: list, label: str, tris: int, heart: tuple) -> object:
    """One fire: its licks fused into a single skin (separate tongues read as petals stuck on), lapping out of one body with
    deep notches between them. Painted by flame_colour; its UV's v is how far up its lick a point is, which the toon shader
    glows and licks by (docs/art-style.md, Titan skin). `heart`: (centre, half sizes, turn about z in degrees) of the round body
    the licks share, which swallows the flap's or the tail's end."""
    bm = k.ellipsoid(Vector(heart[0]), Vector(heart[1]), (24, 14), Matrix.Rotation(math.radians(heart[2]), 3, "Z"))
    for lick in licks:
        lick.mesh(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name + "Sculpt")
    bm.to_mesh(me)
    bm.free()
    ob = k.link(name + "Sculpt", me)
    rm = ob.modifiers.new("Remesh", "REMESH")
    rm.mode, rm.voxel_size = "VOXEL", 0.0038
    sm = ob.modifiers.new("Smooth", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 3
    k.bake_modifiers(ob)
    k.decimate(ob, tris)
    k.iron_folds(ob, limit=-0.1)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bpy.data.objects.remove(ob)
    drop_crumbs(bm)
    colours, uvs = {}, {}
    for v in bm.verts:
        near = sorted((lick.near(v.co) for lick in licks), key=lambda got: got[0])
        weights = [math.exp(-5.0 * (d - near[0][0])) for d, _ in near]
        t = sum(w * got[1] for w, got in zip(weights, near)) / sum(weights)
        notch = weights[1] ** 1.5 if len(near) > 1 else 0.0
        colours[v] = flame_colour(t, notch, k.smoothstep(0.98, 0.6, near[0][0]))
        off = v.co - Vector(heart[0])
        deep = k.smoothstep(-0.14, -0.28, t)  # it burns from its root up, in no shadow; only the heart's far side, in the fur, does not (a slope there: an even value would leave its faces no room in the picture)
        low = (0.42 + 0.35 * t) * (1.0 - deep) + deep * (0.055 + 0.3 * (off.z + 0.6 * off.x - 0.45 * off.y))
        uvs[v] = (0.5 + v.co.x + 0.37 * v.co.y + 0.13 * v.co.z, 0.42 + 0.58 * t if t > 0.0 else low)
    return k.part(name, bm, k._made_material(k.FLAME_MATERIAL, ((1.0, 1.0, 1.0), 0.7, 0.0, 0.0)), smooth=True, label=label,
                  group="Flames", colours=colours, uvs=uvs)


def sink_under(body, flames: dict) -> None:
    """Draws the skin in where a flame lies on it, so the two never share a place (they would flicker, or cut each other in shards)."""
    fires = []
    for parts in flames.values():
        for part in parts:
            bm = bmesh.new()
            bm.from_mesh(part.data)
            fires.append(BVHTree.FromBMesh(bm))
            bm.free()
    moves = {}
    for v in body.data.vertices:
        for fire in fires:
            hit, _, _, far = fire.ray_cast(v.co - v.normal * 0.016, v.normal, 0.032)
            if hit is not None:  # the fire's skin is up to 16 mm over the vertex, or up to 16 mm under it
                moves[v.index] = max(moves.get(v.index, 0.0), min(0.021, 0.032 - far) * k.smoothstep(0.0, 0.004, far))
    for _ in range(2):  # and the skin round it goes along, or the triangle between a sunk point and one that stayed cuts through the fire
        wider = dict(moves)
        for edge in body.data.edges:
            for a, b in (edge.vertices, reversed(edge.vertices)):
                wider[b] = max(wider.get(b, 0.0), 0.7 * moves.get(a, 0.0))
        moves = wider
    normals = {index: body.data.vertices[index].normal.copy() for index in moves}
    for index, move in moves.items():
        body.data.vertices[index].co -= normals[index] * move
    body.data.update()


def build_flames() -> dict:
    """The fire, as on the card: each ear's flap ends in one lapping mass of flame, some licks climbing over the flap's outer
    side, others swept out behind it, and the tail runs on into a bushy one, carried up. Each has a round heart that
    swallows the end of the flap or the tail, in the coat's colour there, so the fur itself seems to burn."""
    out = {}
    turn = math.radians(EAR_YAW)
    broad = Vector((-math.sin(turn), math.cos(turn), 0.0))  # along the flap's width, to the back
    face = Vector((math.cos(turn), math.sin(turn), 0.0))  # out of its broad side
    end = Vector(EAR_PATH[-1])
    licks = [  # root (width, up, out of its face); way (the same); rise; length, width, bend, wave: off the flap's rim, no two alike
        ((0.05, -0.012, 0.0), (0.95, 0.5, 0.16), (0.05, 1.0, 0.08), 0.155, 0.088, 0.7, 0.16),  # the big one, streaming out behind
        ((0.058, 0.016, 0.004), (0.55, 1.0, 0.14), (0.3, 1.0, 0.0), 0.17, 0.07, 0.35, -0.16),
        ((0.034, -0.022, 0.004), (1.0, 0.1, 0.1), (0.1, 1.0, 0.0), 0.115, 0.066, 0.9, -0.12),
        ((0.004, -0.024, 0.026), (0.22, 1.0, 0.3), (0.45, 1.0, 0.1), 0.2, 0.084, 0.3, 0.17),  # up over the outer side
        ((-0.03, -0.022, 0.026), (-0.08, 1.0, 0.36), (0.4, 1.0, 0.1), 0.125, 0.066, 0.35, -0.15),
        ((-0.052, -0.014, 0.026), (-0.5, 0.9, 0.34), (0.3, 1.0, 0.1), 0.1, 0.056, 0.4, 0.13),
        ((0.014, -0.024, -0.024), (0.35, 1.0, -0.28), (0.25, 1.0, 0.0), 0.13, 0.072, 0.35, -0.15),  # and two up its inner side
        ((-0.032, -0.022, -0.02), (-0.15, 1.0, -0.26), (0.2, 1.0, 0.0), 0.085, 0.056, 0.3, 0.12),
    ]
    for s, side in ((1, "L"), (-1, "R")):
        made = []
        for at, way, rise, length, width, bend, wave in licks:
            root, go, up = (sx(broad * p[0] + Vector((0, 0, p[1])) + face * p[2], s) for p in (at, way, rise))
            made.append(Lick(sx(end, s) + root, go, length, width, rise=up, bend=bend, wave=wave * s, thick=0.46, face=sx(face, s)))
        heart = (sx(end + Vector((0, 0, -0.016)), s), (0.042, 0.072, 0.034), EAR_YAW * s)
        out[f"fire.{side}"] = [flame_mass(f"EarFlame{side}", made, f"{k.side(s)} ear flame", 1600, heart)]
    root = Vector(TAIL[-1][0])
    plume = [  # off the tail's end and, smaller, from halfway down it; way; rise; length, width, bend, wave
        ((0.006, 0.0, 0.0), (0.22, 1.0, 0.4), (-0.2, -0.2, 1), 0.29, 0.135, 0.5, 0.18),
        ((0.024, -0.016, 0.0), (0.8, 0.8, 0.3), (-0.1, -0.1, 1), 0.15, 0.084, 0.7, 0.16),
        ((-0.02, -0.006, 0.004), (-0.5, 0.9, 0.5), (0.0, 0.0, 1), 0.205, 0.1, 0.5, -0.16),
        ((0.0, 0.0, -0.022), (0.15, 1, -0.15), (0, 0.2, 1), 0.2, 0.104, 0.75, -0.14),
        ((0, -0.034, 0.012), (-0.1, 0.6, 1), (0, 0.1, 1), 0.13, 0.08, 0.3, 0.14),
        ((0.034, -0.026, -0.008), (0.6, 1.0, 0.45), (-0.3, 0.3, 1), 0.125, 0.07, 0.5, -0.12),
        ((-0.034, -0.028, -0.014), (-0.55, 1.0, 0.35), (0.3, 0.3, 1), 0.11, 0.066, 0.5, 0.12),
        ((0.004, -0.022, -0.036), (0.0, 1.0, -0.4), (0, 0.5, 1), 0.13, 0.076, 0.6, 0.1),
    ]
    lift = Matrix.Rotation(math.radians(38), 3, "X")  # the plume is laid out lying back: this stands it up along the tail's end
    made = [Lick(root + lift @ Vector(at), lift @ Vector(way), length, width, rise=rise, bend=bend, wave=wave, thick=0.5, face=(0.8, 0.6, 0) if abs(way[0]) < 0.3 else (0, -0.6, 1))
            for at, way, rise, length, width, bend, wave in plume]
    out["tail.3"] = [flame_mass("TailFlame", made, "Tail flame", 1800, (root + Vector((0, -0.006, -0.014)), (0.054, 0.052, 0.054), 0.0))]
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.20, 0.30), (0, 0.03, 0.30), (0, -0.10, 0.33), (0, -0.15, 0.39), (0, -0.20, 0.46), (0, -0.43, 0.46)]
EARS = [(f"ear.{side}", tuple(sx(EAR_PATH[0], s)), tuple(sx(EAR_PATH[-1], s)), "head") for s, side in ((1, "L"), (-1, "R"))]
FIRES = [(f"fire.{side}", tuple(sx(EAR_PATH[-1], s)), tuple(sx(Vector(EAR_PATH[-1]) + Vector((0, 0, 0.1)), s)), f"ear.{side}") for s, side in ((1, "L"), (-1, "R"))]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, [p for p, _ in TAIL], EARS + FIRES)
TAIL_BONES = k.tail_bones(SPECS)
GROUND = 0.04
FLOOR = 0.02


# ---- 5. clips (docs/art-style.md, Movement) ----------------------------------------------------
def late_ears(rot: dict, frame: float) -> dict:
    """The idle's floppy ears a beat behind the head: they hang down while it tilts, stream back while it lifts, and swing past."""
    def head(f: float, axis: int) -> float:
        return sum(share * k.spline(IDLE_KEYS, f % IDLE_FRAMES, bone, 0, axis) for bone, share in (("head", 1.0), ("neck", 0.7), ("chest", 0.5)))

    for bone, delay in (("ear.L", 2.5), ("ear.R", 3.2)):
        own = rot.get(bone, (0.0, 0.0, 0.0))
        rot[bone] = (own[0] - 0.55 * head(frame - delay, 0), own[1] - 0.6 * head(frame - delay, 1), own[2])
    return rot


IDLE_FRAMES = 120  # 4 s
IDLE_KEYS = [  # what it does while it stands: sniffs up at something, tilts its head at it, then bounces with joy, its paws down
    (0, {}, {}, {}),
    (18, {"neck": (-5, 0, 5), "head": (-6, 3, 7), "chest": (-1.5, 0, 1)}, {}, {}),
    (26, {"neck": (-4, 0, 5), "head": (-2, 3, 8), "chest": (-1.5, 0, 1)}, {}, {}),
    (39, {"neck": (1, -5, -2), "head": (3, -12, -5), "chest": (1, -1, 0), "ear.L": (0, -8, 0), "ear.R": (0, 3, 0)}, {"hips": (-0.004, 0, -0.003)}, {}),
    (60, {"neck": (1, -5, -3), "head": (2, -13, -6), "chest": (1, -1, 0), "ear.L": (0, -6, 0), "ear.R": (0, 3, 0)}, {"hips": (-0.005, 0, -0.003)}, {}),
    (73, {"neck": (4, 0, 0), "head": (4, 0, 0), "chest": (5, 0, 0)}, {"hips": (0, 0.002, -0.013)}, {}),
    (82, {"neck": (-6, 1, 0), "head": (-6, 3, 0), "chest": (-5, 0, 0), "ear.L": (0, -9, 0), "ear.R": (0, 9, 0)}, {"hips": (0, 0, 0.004)}, {"tail.3": 1.08}),
    (91, {"neck": (3, 0, 0), "head": (3, 2, 0), "chest": (3, 0, 0), "ear.L": (0, 3, 0), "ear.R": (0, -3, 0)}, {"hips": (0, 0.001, -0.009)}, {"tail.3": 1.04}),
    (102, {"neck": (-1.5, 0, 0), "head": (-2, 0, 0), "chest": (-1, 0, 0)}, {"hips": (0, 0, 0.001)}, {}),
    (112, {}, {}, {}),
    (120, {}, {}, {}),
]


def idle_pose(t: float) -> tuple:
    """Breathing, the weight shifting from side to side, a tail that never stops wagging (faster while it is glad), and the
    little story of IDLE_KEYS on top, the ears a beat late."""
    frame, w = t * IDLE_FRAMES, 2 * math.pi * t
    rot, loc, scale = k.keyed(IDLE_KEYS, frame)
    rot = late_ears(rot, frame)

    def add(bone: str, x: float, y: float, z: float) -> None:
        own = rot.get(bone, (0.0, 0.0, 0.0))
        rot[bone] = (own[0] + x, own[1] + y, own[2] + z)

    breath = math.sin(2 * w)
    add("hips", 0, 1.4 * math.sin(w + 0.4), 0)
    add("spine", 1.4 * breath, 0, 0)
    add("chest", -2.0 * breath, -1.0 * math.sin(w + 0.4), 0)
    add("neck", 1.6 * math.sin(2 * w + 0.8), 0, 0)
    add("head", -1.2 * math.sin(2 * w + 0.3), 1.5 * math.sin(w), 1.5 * math.sin(w + 0.9))
    add("ear.L", 2.5 * math.sin(2 * w - 0.6), -2.0 * math.sin(2 * w - 0.9), 0)
    add("ear.R", 2.5 * math.sin(2 * w - 0.8), 2.0 * math.sin(2 * w - 1.1), 0)
    glad = 17.0 + 6.0 * k.smoothstep(60, 80, frame) * k.smoothstep(118, 96, frame)
    for i, bone in enumerate(TAIL_BONES, start=1):
        add(bone, 3.0 * math.sin(2 * w - 0.5 * i), 0, glad * math.sin(6 * w - 0.8 * i))
    at = loc.get("hips", (0.0, 0.0, 0.0))
    loc["hips"] = (at[0] + 0.004 * math.sin(w + 0.4), at[1], at[2] - 0.004 * (1 - math.cos(2 * w)) / 2)
    for bone, late in (("tail.3", 1.3), ("fire.L", 0.2), ("fire.R", 2.4)):  # slow: a fast flicker snaps when a move blends in
        scale[bone] = scale.get(bone, 1.0) + 0.035 * math.sin(2 * w + late)
    return rot, loc, scale


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # frame, rotations, locations, scales
    (0, {}, {}, {}),
    # anticipation: a deep play bow, chest down between the front paws, rump up and wiggling, eyes on its target, the fires drawn in
    (5, {"hips": (9.1, 0, 4), "spine": (4.6, 0, -1), "chest": (8, 0, -2), "neck": (-16.1, 0, 0), "head": (-5, 0, 0), "tail.1": (-18, 0, 10)},
     {"hips": (0, 0.0161, 0.0084)}, {"fire.L": 0.96, "fire.R": 0.96}),
    (10, {"hips": (13, 0, -4), "spine": (8, 0, 1), "chest": (13.8, 0, 2), "neck": (-26.4, 0, 0), "head": (-9, 0, 0),
          "ear.L": (-10, 0, 0), "ear.R": (-10, 0, 0), "tail.1": (-30, 0, -10)},
     {"hips": (0, 0.0207, 0.014)}, {"tail.3": 0.86, "fire.L": 0.92, "fire.R": 0.92}),
    # the push: off the hind legs, the front paws already folding up from the ground
    (12, {"hips": (3, 0, 0), "spine": (3, 0, 0), "chest": (2, 0, 0), "neck": (-17, 0, 0), "head": (0, 0, 0),
          "upperarm.L": (-8, 0, 0), "upperarm.R": (-5, 0, 0), "forearm.L": (-34, 0, 0), "forearm.R": (-30, 0, 0),
          "thigh.L": (12, 0, 0), "thigh.R": (12, 0, 0), "ear.L": (4, -2, 0), "ear.R": (4, 2, 0), "tail.1": (-14, 0, 0)},
     {"hips": (0, -0.006, 0.01)}, {"tail.3": 1.0, "fire.L": 1.0, "fire.R": 1.0}),
    # the pounce: fast, up and forward, front paws reaching, mouth wide, ears flung back, the fires flaring
    (15, {"hips": (2, 0, 0), "chest": (-19, 0, 0), "neck": (-12, 0, 0), "head": (8, 0, 0),
          "upperarm.L": (-14, 0, 0), "upperarm.R": (-10, 0, 0), "forearm.L": (-8, 0, 0), "forearm.R": (-14, 0, 0),
          "thigh.L": (28, 0, 0), "thigh.R": (23, 0, 0), "shin.L": (2, 0, 0), "shin.R": (2, 0, 0),
          "ear.L": (34, -14, 0), "ear.R": (34, 14, 0), "tail.1": (12, 0, 0)},
     {"hips": (0, -0.0688, 0.115)}, {"tail.3": 1.36, "fire.L": 1.42, "fire.R": 1.42}),
    # in the air: the hind legs tuck to come down under the body
    (17, {"hips": (4, 0, 0), "chest": (-6, 0, 0), "neck": (-6, 0, 0), "head": (2, 0, 0),
          "upperarm.L": (-24, 0, 0), "upperarm.R": (-18, 0, 0), "forearm.L": (-10, 0, 0), "forearm.R": (-14, 0, 0),
          "thigh.L": (14, 0, 0), "thigh.R": (11, 0, 0), "shin.L": (-20, 0, 0), "shin.R": (-20, 0, 0),
          "ear.L": (32, -16, 0), "ear.R": (32, 16, 0)},
     {"hips": (0, -0.115, 0.0805)}, {"tail.3": 1.42, "fire.L": 1.5, "fire.R": 1.5}),
    # landing: the front paws first, the body squashing past rest, the ears flopping down after
    (19, {"hips": (3, 0, 0), "chest": (8, 0, 0), "neck": (2, 0, 0), "head": (-2, 0, 0),
          "upperarm.L": (-14, 0, 0), "upperarm.R": (-12, 0, 0), "forearm.L": (-4, 0, 0), "forearm.R": (-4, 0, 0), "thigh.L": (-4, 0, 0), "thigh.R": (-4, 0, 0), "shin.L": (0, 0, 0), "shin.R": (0, 0, 0),
          "ear.L": (-6, -8, 0), "ear.R": (-6, 8, 0)},
     {"hips": (0, -0.125, -0.004)}, {"tail.3": 1.34, "fire.L": 1.4, "fire.R": 1.4}),
    (22, {"hips": (2, 0, 0), "chest": (13, 0, 0), "neck": (4, 0, 0), "head": (-8, 0, 0), "ear.L": (-24, 6, 0), "ear.R": (-24, -6, 0)},
     {"hips": (0, -0.125, -0.038)}, {"tail.3": 1.15, "fire.L": 1.15, "fire.R": 1.15}),
    (26, {"chest": (1, 0, 0), "neck": (-6, 0, 0), "head": (2, 5, 0), "ear.L": (8, -4, 0), "ear.R": (8, 4, 0)},
     {"hips": (0, -0.1212, -0.02)}, {"tail.3": 1.04, "fire.L": 1.04, "fire.R": 1.04}),
    # a little hop back to where it stood
    (29, {"hips": (-2, 0, 0), "upperarm.L": (10, 0, 0), "upperarm.R": (10, 0, 0), "forearm.L": (-40, 0, 0),
          "forearm.R": (-40, 0, 0), "thigh.L": (15, 0, 0), "thigh.R": (15, 0, 0), "shin.L": (-45, 0, 0),
          "shin.R": (-45, 0, 0), "head": (0, 4, 0), "ear.L": (14, -8, 0), "ear.R": (14, 8, 0)},
     {"hips": (0, -0.0575, 0.056)}, {}),
    (31, {"hips": (-1, 0, 0), "upperarm.L": (-5, 0, 0), "upperarm.R": (-5, 0, 0), "ear.L": (6, -6, 0), "ear.R": (6, 6, 0)}, {"hips": (0, -0.01, 0.02)}, {}),
    (33, {"chest": (4, 0, 0), "neck": (2, 0, 0), "head": (-3, 0, 0), "ear.L": (-10, 2, 0), "ear.R": (-10, -2, 0)}, {"hips": (0, 0.0, -0.024)}, {}),
    (39, {"chest": (-1.5, 0, 0), "head": (1, 0, 0), "ear.L": (4, 0, 0), "ear.R": (4, 0, 0)}, {"hips": (0, 0.0, 0.005)}, {}),
    (45, {}, {}, {}),
]
# Follow-through: each tail bone takes the hips' lean a few frames late (delay, share of lean, of turn).
TAIL_FOLLOW = {"tail.1": (2.0, -1.4, -0.8), "tail.2": (3.5, -1.2, -0.8), "tail.3": (5.0, -1.0, -0.8)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


HIT_FRAMES = 27
HIT_KEYS = [  # struck from the front: head and chest snap back, the body squashed onto its hind legs, the fires ducking; then it shakes it off
    (0, {}, {}, {}),
    (3, {"hips": (-5, 0, 0), "spine": (-3, 0, 0), "chest": (-8, 0, 6), "neck": (-13, 2, 6), "head": (-10, 8, -6), "ear.L": (22, -14, 0), "ear.R": (22, 14, 0)},
     {"hips": (0, 0.0552, -0.0483)}, {"tail.3": 0.8, "fire.L": 0.9, "fire.R": 0.9}),
    (8, {"hips": (-4, 0, 0), "chest": (1, 0, 3), "neck": (8, 0, 0), "head": (9, -4, -4), "ear.L": (-20, 6, 0), "ear.R": (-20, -6, 0)},
     {"hips": (0, 0.0506, -0.0506)}, {"tail.3": 0.8, "fire.L": 0.9, "fire.R": 0.9}),
    (12, {"hips": (-1, 0, 0), "chest": (3, 0, 1), "neck": (6, 0, 4), "head": (6, 10, 13), "ear.L": (0, -20, 0), "ear.R": (0, 6, 0)}, {"hips": (0, 0.0276, -0.023)}, {"tail.3": 0.92, "fire.L": 0.96, "fire.R": 0.96}),
    (16, {"chest": (2, 0, -1), "neck": (4, 0, -4), "head": (4, -10, -13), "ear.L": (0, -6, 0), "ear.R": (0, 20, 0)}, {"hips": (0, 0.0092, -0.0069)}, {"tail.3": 1.06, "fire.L": 1.12, "fire.R": 1.12}),
    (20, {"chest": (0, 0, 0), "neck": (-2, 0, 1), "head": (-2, 3, 4), "ear.L": (0, -6, 0), "ear.R": (0, 2, 0)}, {"hips": (0, 0.001, 0.002)}, {"tail.3": 1.04, "fire.L": 1.05, "fire.R": 1.05}),
    (27, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


WALK_FRAMES = 20


def walk_pose(t: float) -> tuple:
    """A quick bouncy puppy trot on the spot: diagonal legs together, a big bounce, the head high and nodding, the ears
    flapping up and down twice a loop a beat after it, the tail wagging."""
    rot, loc, scale = k.quad_walk(t, swing=27, fold=72, bob=0.03, sink=0.015, tail=TAIL_BONES, tail_swing=24, roll=6)
    w = 2 * math.pi * t
    head = rot["head"]
    rot["neck"] = (rot["neck"][0] * 1.3 - 4, 0, rot["neck"][2])
    rot["head"] = (head[0] * 1.6 + 2, 3 * math.sin(w - 0.4), head[2])
    for side in "LR":  # the kit folds a front leg at the wrist's side; this one bends at its elbow, the paw hanging as it comes through
        fold = rot[f"forearm.{side}"][0]
        rot[f"forearm.{side}"] = (-0.95 * fold, 0, 0)
        rot[f"upperarm.{side}"] = (rot[f"upperarm.{side}"][0] + 0.5 * fold, 0, 0)
        rot[f"frontpaw.{side}"] = (0.4 * fold, 0, 0)
    flap = math.cos(2 * w - 1.7)
    rot["ear.L"] = (13 * flap + 4, -13 * flap - 7, 0)
    rot["ear.R"] = (13 * flap + 4, 13 * flap + 7, 0)
    return rot, loc, scale


def walk_face(frame: float) -> dict:
    """A light pant, in time with its steps."""
    return {"open": 1.0 + 0.14 * math.sin(4 * math.pi * frame / WALK_FRAMES)}


FACES = {  # how far its eyes and mouth are open, and how wide its mouth is (1: as built)
    "idle": [(0, {}, {}, {}), (18, {}, {}, {"open": 0.65, "wide": 0.92}), (28, {}, {}, {"open": 0.7, "wide": 0.94}), (42, {}, {}, {"eyes": 1.04}),
             (60, {}, {}, {"eyes": 1.04}), (73, {}, {}, {"eyes": 0.8, "open": 0.9}), (82, {}, {}, {"open": 1.4, "wide": 1.06}),
             (94, {}, {}, {"open": 1.25, "wide": 1.04}), (112, {}, {}, {}), (120, {}, {}, {})],
    "attack": [(0, {}, {}, {}), (7, {}, {}, {"eyes": 0.78, "open": 0.5, "wide": 0.92}), (11, {}, {}, {"eyes": 0.8, "open": 0.55, "wide": 0.92}),
               (14, {}, {}, {"eyes": 1.06, "open": 1.7, "wide": 1.1}), (18, {}, {}, {"eyes": 1.06, "open": 1.7, "wide": 1.1}),
               (22, {}, {}, {"eyes": 0.85, "open": 1.2, "wide": 1.04}), (28, {}, {}, {"open": 1.35, "wide": 1.05}), (38, {}, {}, {}), (45, {}, {}, {})],
    "hit": [(0, {}, {}, {}), (2, {}, {}, {"eyes": 0.12, "open": 0.95, "wide": 0.62}), (4, {}, {}, {"eyes": 0.08, "open": 0.9, "wide": 0.6}),
            (11, {}, {}, {"eyes": 0.08, "open": 0.75, "wide": 0.64}), (15, {}, {}, {"eyes": 0.7, "open": 0.7, "wide": 0.8}),
            (20, {}, {}, {"eyes": 1.04}), (27, {}, {}, {})],
    "walk": walk_face,
}


def face_bones(body) -> list:
    """A bone in the middle of each eye, pointing up it, one there for the eye squeezed shut, and one from the lip down the chin: scaled along their length they
    shut the eyes and open the mouth (make_faces)."""
    specs = []
    for s, side in ((1, "L"), (-1, "R")):
        loc, _, up = eye_at(body, s)
        specs += [(f"{bone}.{side}", tuple(loc - up * 0.012), tuple(loc + up * 0.05), "head") for bone in ("eye", "shut")]
    lip, _ = k.surface(k.body_bvh(body), (0, -0.34, 0.41), (0, -1, 0))
    return specs + [("mouth", tuple(lip), tuple(lip + Vector((0, 0.012, -0.06))), "head")]


def hang_face(body, rig) -> None:
    """The fires', eyes' and mouth's bones carry parts, not skin; only the chin goes with the mouth, so it drops as it opens."""
    k.merge_groups(body, {"eye.L": "head", "eye.R": "head", "shut.L": "head", "shut.R": "head", "mouth": "head", "fire.L": "ear.L", "fire.R": "ear.R"})
    chin = body.vertex_groups.new(name="mouth")
    front, lip = rig.data.bones["mouth"].head_local.y, rig.data.bones["mouth"].head_local.z
    for v in body.data.vertices:
        x, y, z = v.co
        away = math.hypot(max(0.0, abs(x) - 0.06) / 0.05, max(0.0, z - lip) / 0.02, max(0.0, lip - 0.065 - z) / 0.05, max(0.0, y - front - 0.06) / 0.07)
        w = k.smoothstep(1.0, 0.0, away)
        if w > 0.01:
            for g in v.groups:
                g.weight *= 1.0 - w
            chin.add([v.index], w, "REPLACE")


def calm_belly(body) -> None:
    """Hands most of the legs' pull on the belly and the flanks over to the spine: stretched between a front and a hind leg, they
    draw out into a web when it leaps."""
    groups = body.vertex_groups
    legs = {groups[bone].index for leg in LEGS for bone in leg[:2] if bone in groups}
    spine = groups["spine"]
    for v in body.data.vertices:
        share = 0.8 * k.smoothstep(-0.1, -0.045, v.co.y) * k.smoothstep(0.125, 0.06, v.co.y) * k.smoothstep(0.09, 0.13, v.co.z)
        taken = 0.0
        for g in v.groups:
            if g.group in legs and share > 0.0:
                taken += g.weight * share
                g.weight *= 1.0 - share
        if taken > 0.001:
            spine.add([v.index], taken, "ADD")


def make_faces(rig) -> None:
    """Keys FACES onto every frame of the four moves (the kit's own poses only scale a bone the same all ways)."""
    bones = rig.pose.bones
    for name, keys in FACES.items():
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        for frame in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
            want = keys(frame) if callable(keys) else k.keyed(keys, frame)[2]
            eyes, wide = max(0.08, want.get("eyes", 1.0)), want.get("wide", 1.0)
            for bone, scale in (("eye.L", (1.0, eyes, 0.3 + 0.7 * eyes)), ("eye.R", (1.0, eyes, 0.3 + 0.7 * eyes)),
                                ("mouth", (wide, max(0.4, want.get("open", 1.0)), 1.0))):
                bones[bone].scale = scale
                bones[bone].keyframe_insert("scale", frame=frame, group=bone)
            shut = k.smoothstep(0.34, 0.12, eyes)  # the squeezed eye comes out as the open one sinks in
            for bone, out in (("eye.L", -0.03), ("eye.R", -0.03), ("shut.L", SHUT_DEPTH), ("shut.R", SHUT_DEPTH)):
                bones[bone].location = (0.0, 0.0, out * shut)
                bones[bone].keyframe_insert("location", frame=frame, group=bone)


SNAP = 0.115  # m a frame: the front paws reach out at 0.098 in the pounce, with a little to spare


def steady_joints(rig, moves: list) -> dict:
    """The furthest an elbow, a knee or a paw travels in one frame of each move (m). Stops the build when it is over SNAP, or when
    a joint bends over to the other side: a nearly straight leg held at the paw can flip in a frame, and both read as a snap."""
    out = {}
    for name in moves:
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        before, bent = {}, {}
        out[name] = 0.0
        for frame in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
            bpy.context.scene.frame_set(frame)
            for upper, lower, _ in LEGS:
                top, joint, end = (rig.pose.bones[upper].head.copy(), rig.pose.bones[lower].head.copy(), rig.pose.bones[lower].tail.copy())
                side = (joint - top).cross(end - joint).x / (end - top).length  # which way it bends, however the leg swings
                for what, at in ((lower, joint), (lower + " end", end)):
                    out[name] = max(out[name], round((at - before.get(what, at)).length, 4))
                    before[what] = at
                if abs(side) > 0.004:
                    if side * bent.get(lower, side) < 0.0:
                        raise RuntimeError(f"steady_joints: in '{name}' the joint of {lower} has flipped over at frame {frame} ({side * 1000:.0f} mm)")
                    bent[lower] = side
        if out[name] > SNAP:
            raise RuntimeError(f"steady_joints: in '{name}' a leg jumps {out[name]:.3f} m in one frame (at most {SNAP})")
    return out


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))
    print("elbows, knees and paws, the most in one frame (m):", steady_joints(rig, ["walk", "attack", "hit", "idle"]))
    make_faces(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


def aim(rig, ways: dict) -> None:
    """Rolls bones so their z points the given way, and a scale works along and across what they carry."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, way in ways.items():
        rig.data.edit_bones[bone].align_roll(way)
    bpy.ops.object.mode_set(mode="OBJECT")


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = sculpt()
    print("folds ironed out:", k.iron_folds(body))
    for s in (1, -1):
        k.eye_rest(body, HEAD, Vector((EYE_WAY[0] * s, *EYE_WAY[1:])), (EYE_SIZE[0] * 1.12, EYE_SIZE[1] * 1.08), 0.65)
        eye_socket(body, s)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.75, ao=0.22, top=0.08, keep_paint=True, rich=0.14)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size)
    face = build_face(body, mats)
    rig = k.build_rig("Cinderpup", SPECS + face_bones(body))
    aim(rig, {f"{bone}.{side}": eye_at(body, s)[1] for bone in ("eye", "shut") for s, side in ((1, "L"), (-1, "R"))} | {"mouth": Vector((0, -1, 0))})
    k.skin_body(body, rig)
    hang_face(body, rig)
    calm_belly(body)
    flames = build_flames()
    sink_under(body, flames)
    k.attach_parts(body, {**face, **flames})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, [p for ps in (*face.values(), *flames.values()) for p in ps])


main()
