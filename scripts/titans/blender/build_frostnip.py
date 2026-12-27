"""Builds Frostnip (the little ice seal, Frostfang's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_frostnip.py -- \
      --out assets/titans/frostnip.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a chubby baby seal of glossy ice, a big round head running into a plump body on four stubby flippers;
pale aqua at its face and chest, deeper blue and lilac at its sides and back, broad facets of light and small sparkles
inside the ice; big white snowflakes on its crown, chest and sides; shiny navy eyes set wide, round coral cheeks that stand
out of its face, a snub nose and a small smile; three frosted whiskers a side, each an icicle that arcs out and down
with smaller ones hanging off it, the chest free between them; two big cut crystals as tail flukes, held up. About
0.63 m tall (Frostfang, its next stage, is more than 1.3 times taller); front faces -Y.

Ice shows every wobble in its gloss, so head, body and flippers are smooth fields melted together (section 1) and the mesh is
laid exactly on the result. Everything drawn on it is worked out per pixel, the snowflakes from a picture drawn here (`flake_picture`).

Moves with weight, sampled on every frame, flippers held where they stand. Its skull and its belly squash and stretch on
bones of their own (`PUFFS`, wider as they get shorter), the whiskers and the tail follow late.
`idle` (4 s): breathes, looks to each side, then a happy wiggle, whiskers and flukes shaking. `attack` (1.3 s): rears
up with a gasp, springs and flops down belly first, head thrust out, bounces home. `hit` (1 s): knocked back, eyes
squeezed shut, whiskers flying. `walk` (0.8 s): a waddling scoot on short flippers, rolling from side to side.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "frostnip"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.02, 0.09, 0.40), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.004, 0.008, 0.05), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.010, 0.014, 0.075), 0.6, 0.0, 0.0),
    "M_Mouth": ((1.0, 1.0, 1.0), 0.5, 0.0, 0.0),  # painted by vertex
    "M_Ice": ((1.0, 1.0, 1.0), 0.24, 0.0, 0.0),  # painted by vertex: whiskers and flukes
}
# The ice, deeper than the card: the game's light lifts it back.
PALE = Vector((0.066, 0.45, 0.70))
AQUA = Vector((0.030, 0.27, 0.68))
BLUE = Vector((0.014, 0.095, 0.55))
LILAC = Vector((0.165, 0.085, 0.60))
PINK = Vector((0.42, 0.17, 0.66))
SNOW = (0.86, 0.95, 1.0)
CORAL, CORAL_DEEP = (0.80, 0.065, 0.070), (0.50, 0.020, 0.050)
NAVY = (0.010, 0.014, 0.075)

HEAD = Vector((0.0, -0.065, 0.398))
HEAD_HALF = Vector((0.262, 0.236, 0.228))
EYE_WAY = Vector((0.124, -0.200, 0.030))  # from HEAD, the left eye's (+X)
EYE_SIZE = (0.043, 0.0485)
EYE_PROUD = 0.70
CHEEK = Vector((0.196, -0.192, 0.358))
CHEEK_R = 0.047
PUFF = Vector((0.041, -0.288, 0.346))
NOSE = Vector((0.0, -0.330, 0.389))
FRONT = [(0.115, -0.080, 0.165), (0.133, -0.122, 0.098), (0.142, -0.138, 0.045), (0.148, -0.200, 0.02)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.108, 0.185, 0.155), (0.124, 0.205, 0.095), (0.132, 0.212, 0.045), (0.137, 0.148, 0.02)]  # hip, knee, hock, toe
TAIL = [(0.0, 0.300, 0.190), (0.0, 0.365, 0.210), (0.0, 0.405, 0.245), (0.0, 0.425, 0.300)]
TAIL_R = [0.105, 0.080, 0.062, 0.046]
CELL = 0.0085  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 15000


def neck_soft(p: np.ndarray) -> np.ndarray:
    """How widely head and body melt together: a fold under the chin and the cheeks, one long slope down the back."""
    t = np.clip((p[:, 1] + 0.10) / 0.18, 0.0, 1.0)
    return 0.034 + 0.056 * t * t * (3 - 2 * t)


# ---- 1. the shape, as fields -----------------------------------------------------------------
def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: it is the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def head_field(p: np.ndarray) -> np.ndarray:
    """A big round head, fuller at the jowls than at the crown."""
    low = np.clip((HEAD.z - p[:, 2]) / 0.20, 0.0, 1.0)
    q = p.copy()
    q[:, 0] = HEAD.x + (p[:, 0] - HEAD.x) * (1.0 - 0.055 * low * low * (3 - 2 * low))
    return ball(q, HEAD, HEAD_HALF)


def torso_field(p: np.ndarray) -> np.ndarray:
    """A plump chest and belly that narrows to the root of the tail."""
    d = ball(p, (0.0, -0.052, 0.192), (0.266, 0.228, 0.174))
    d = f.melt(d, ball(p, (0.0, 0.135, 0.208), (0.258, 0.222, 0.186)), 0.08)
    near = p[:, 1] > 0.10
    d[near] = f.melt(d[near], f.tube(p[near], TAIL, TAIL_R), 0.075)
    return d


def legs_field(p: np.ndarray) -> np.ndarray:
    """Four stub flippers, rounded like the card's, their toes a little forward."""
    q = both(p)
    d = np.full(len(p), 1.0)
    for leg, r, toe in ((FRONT, (0.082, 0.074, 0.060), 0.030), (HIND, (0.080, 0.072, 0.057), 0.026)):
        s = f.tube(q, [leg[0], leg[1], (leg[2][0], leg[2][1], 0.052)], list(r), steps=8)
        foot = ball(q, (leg[2][0] + 0.002, leg[2][1] - toe, 0.036), (0.060, 0.072, 0.040))
        d = np.minimum(d, f.melt(s, foot, 0.030))
    return d


def body_field(p: np.ndarray) -> np.ndarray:
    d = f.melt(head_field(p), torso_field(p), neck_soft(p))
    high = np.clip((p[:, 2] - 0.05) / 0.09, 0.0, 1.0)
    d = f.melt(d, legs_field(p), 0.040 + 0.060 * high * high * (3 - 2 * high))  # the shoulders run into the chest without a fold
    q = both(p)
    near = (p[:, 1] < -0.08) & (p[:, 2] > 0.22)
    n = q[near]
    face = f.melt(d[near], ball(n, PUFF, (0.060, 0.050, 0.043)), 0.030)
    face = f.melt(face, ball(p[near], NOSE, (0.042, 0.027, 0.026)), 0.020)
    face = f.melt(face, ball(p[near], (0.0, -0.272, 0.302), (0.046, 0.038, 0.026)), 0.028)  # a small chin
    d[near] = f.melt(face, ball(n, CHEEK, (CHEEK_R, CHEEK_R * 0.86, CHEEK_R)), 0.012)
    return -f.melt(-d, p[:, 2], 0.012)  # flat soles, their rim rounded


def body_blobs() -> list:
    """Rough blobs that say which part a point of the skin belongs to (the part map)."""
    blobs = k.labelled("Head", [(tuple(HEAD), tuple(HEAD_HALF))])
    blobs += k.labelled("Body", [((0, -0.045, 0.205), (0.200, 0.185, 0.150)), ((0, 0.135, 0.205), (0.190, 0.190, 0.155))])
    blobs += k.labelled("Tail", k.path_chain(list(zip(TAIL, TAIL_R)), steps=3))
    for s in (1, -1):
        blobs += k.labelled(f"{k.side(s)} muzzle", [(tuple(k.mirror(PUFF, s)), (0.050, 0.040, 0.038))], "Muzzle")
        blobs += k.labelled(f"{k.side(s)} cheek", [(tuple(k.mirror(CHEEK, s)), (CHEEK_R,) * 3)], "Cheeks")
        for name, leg in (("front", FRONT), ("back", HIND)):
            blobs += k.labelled(f"{k.side(s)} {name} flipper", k.chain(k.mirror(leg[1], s), k.mirror(leg[2], s), 0.066, 0.058, 2)
                                + [(tuple(k.mirror((leg[2][0], leg[2][1] - 0.03, 0.036), s)), (0.060, 0.072, 0.040))], "Flippers")
    return blobs


def build_body() -> bpy.types.Object:
    body = f.skin_of("Frostnip", body_field, (-0.31, -0.38, -0.03), (0.31, 0.50, 0.68), CELL, settle=5)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 3)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    k.label_soft(body, body_blobs())
    return body


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    """Pale at its face and chest, blue down its sides and back, lilac where it turns to the ground and at the tail."""
    front = k.smoothstep(0.08, -0.26, co.y)
    c = BLUE.lerp(AQUA, 0.25 + 0.55 * k.smoothstep(-0.3, 0.9, n.z))
    c = c.lerp(PALE, 0.78 * front * (0.45 + 0.55 * k.smoothstep(0.24, 0.10, abs(co.x))))
    c = c.lerp(LILAC, 0.62 * k.smoothstep(0.10, -0.85, n.z) + 0.30 * k.smoothstep(0.24, 0.42, co.y))
    return tuple(c)


def masks(co: Vector, n: Vector) -> tuple:
    """(the head; the front; low on the body)."""
    return (k.smoothstep(0.26, 0.34, co.z) * k.smoothstep(0.22, 0.10, co.y), k.smoothstep(0.05, -0.15, co.y), k.smoothstep(0.16, 0.03, co.z))


FLAKE_PIXELS = 512


def flake_picture(broad: bool) -> bpy.types.Image:
    """A snowflake drawn as the card's: six thick arms, two pairs of twigs on each and a diamond at its end. Red: the
    flake; green: a soft shade a little wider than it."""
    n = FLAKE_PIXELS
    y, x = np.meshgrid(*(np.linspace(-1.08, 1.08, n),) * 2, indexing="ij")
    a = np.arctan2(y, x)
    a = np.abs((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)  # one half of one arm stands for all twelve
    r = np.hypot(x, y)
    u, v = r * np.cos(a), r * np.sin(a)

    def bar(u0, v0, u1, v1, w0, w1):
        du, dv = u1 - u0, v1 - v0
        t = np.clip(((u - u0) * du + (v - v0) * dv) / (du * du + dv * dv), 0.0, 1.0)
        return np.hypot(u - u0 - t * du, v - v0 - t * dv) - (w0 + (w1 - w0) * t)

    d = bar(0.0, 0.0, 0.90, 0.0, 0.075, 0.052)
    d = np.minimum(d, bar(0.40, 0.0, 0.40 + 0.21, 0.21, 0.050, 0.036))
    d = np.minimum(d, bar(0.64, 0.0, 0.64 + 0.19, 0.19, 0.046, 0.034))
    if broad:  # the other kind: a cut plate in its middle, blades at its ends
        d = np.minimum(d, np.maximum(u + 0.0 * v - 0.30, 0.17 - u))
        d = np.minimum(d, np.maximum(np.abs(u - 0.84) * 0.62 + v * 1.25 - 0.115, -1.0))
    else:
        d = np.minimum(d, np.abs(np.hypot(u, v) - 0.215) - 0.030)
    flake, wide = np.clip(0.5 - d * n / 4.5, 0.0, 1.0), np.clip(1.0 - d / 0.085, 0.0, 1.0)
    px = np.stack([flake, wide, np.zeros_like(d), np.ones_like(d)], axis=-1).astype(np.float32)
    img = bpy.data.images.new("Snowflake", n, n, alpha=False, float_buffer=True, is_data=True)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


# (a point inside, the way out to its middle, how long an arm is (m), turn, how strong)
FLAKES = [
    (HEAD, (0.10, -0.62, 1.0), 0.098, 8, 1.0), (HEAD, (0.95, -0.10, 0.52), 0.086, 25, 1.0), (HEAD, (-1.0, 0.12, 0.62), 0.090, 10, 1.0),
    (HEAD, (0.30, 1.0, 0.80), 0.080, 0, 1.0), (HEAD, (-0.52, -0.10, 1.0), 0.046, 20, 0.9), (HEAD, (-0.85, 1.0, 0.42), 0.046, 12, 0.9),
    (Vector((0, -0.04, 0.2)), (0.0, -1.0, -0.10), 0.072, 14, 1.0), (Vector((0, -0.04, 0.2)), (0.78, -1.0, -0.20), 0.046, 0, 0.9),
    (Vector((0, 0.12, 0.2)), (1.0, 0.05, 0.08), 0.082, 18, 1.0), (Vector((0, 0.12, 0.2)), (-1.0, 0.10, 0.05), 0.084, 0, 1.0),
    (Vector((0, 0.14, 0.2)), (0.10, 0.78, 1.0), 0.070, 12, 1.0), (Vector((0, 0.16, 0.2)), (0.72, 1.0, 0.30), 0.052, 6, 0.9),
    (Vector((0, 0.16, 0.2)), (-0.62, 1.0, 0.10), 0.060, 22, 0.9),
]
# Small four-pointed sparkles in the ice: (a point inside, the way out, size)
SPARKS = [(HEAD, (-0.40, -0.75, 0.80), 0.020), (HEAD, (0.62, -0.60, 0.72), 0.016), (HEAD, (0.72, -0.85, -0.42), 0.014), (HEAD, (-0.95, -0.30, 0.25), 0.018),
          (HEAD, (0.75, 0.65, 0.35), 0.018), (HEAD, (-0.75, 0.75, 0.55), 0.014), (HEAD, (0.0, 0.55, 1.0), 0.016),
          (Vector((0, -0.04, 0.2)), (0.10, -1.0, 0.22), 0.017), (Vector((0, -0.04, 0.2)), (-0.85, -0.75, 0.05), 0.017), (Vector((0, -0.04, 0.2)), (0.95, -0.55, 0.15), 0.018),
          (Vector((0, 0.12, 0.2)), (0.75, 0.25, 0.75), 0.020), (Vector((0, 0.12, 0.2)), (-0.72, 0.35, 0.80), 0.018), (Vector((0, 0.12, 0.2)), (1.0, 0.55, -0.25), 0.014),
          (Vector((0, 0.12, 0.2)), (-1.0, 0.65, -0.20), 0.015), (Vector((0, 0.16, 0.2)), (0.05, 1.0, 0.60), 0.016)]


TRUNK = Vector((0, 0.05, 0.2))
CLEAR, ROSE = tuple(PALE.lerp(Vector(SNOW), 0.45)), tuple(PINK.lerp(Vector(SNOW), 0.30))
# Slivers of light: (a point inside, the way out, half its length and width (m), turn, colour, how strong)
SHARDS = [(HEAD, (-0.80, -0.62, 0.62), 0.030, 0.0095, 28, CLEAR, 0.65), (HEAD, (-0.92, -0.42, -0.05), 0.040, 0.012, -18, ROSE, 0.60), (HEAD, (0.85, -0.40, 0.95), 0.028, 0.009, -30, CLEAR, 0.65),
          (HEAD, (0.90, 0.40, 0.75), 0.040, 0.013, 20, ROSE, 0.55), (HEAD, (0.95, 0.35, 0.05), 0.034, 0.010, -35, CLEAR, 0.60), (HEAD, (-0.90, 0.55, 0.15), 0.042, 0.013, 15, CLEAR, 0.55),
          (HEAD, (-0.15, 0.95, 0.35), 0.036, 0.012, -25, ROSE, 0.55), (HEAD, (0.60, 0.85, 1.0), 0.028, 0.009, 50, CLEAR, 0.60), (HEAD, (-0.55, 0.35, 1.0), 0.032, 0.010, -40, ROSE, 0.55),
          (TRUNK, (0.70, -1.0, 0.02), 0.030, 0.009, 24, CLEAR, 0.65), (TRUNK, (-0.10, -1.0, -0.22), 0.024, 0.008, -40, ROSE, 0.55), (TRUNK, (-0.85, -0.55, -0.10), 0.036, 0.011, 20, ROSE, 0.60),
          (TRUNK, (1.0, -0.30, 0.30), 0.034, 0.010, -24, ROSE, 0.55), (TRUNK, (1.0, 0.85, 0.30), 0.036, 0.011, 30, CLEAR, 0.60), (TRUNK, (-1.0, 0.95, 0.35), 0.036, 0.011, -28, ROSE, 0.55),
          (TRUNK, (-1.0, 0.0, 0.42), 0.034, 0.010, 32, CLEAR, 0.60), (TRUNK, (0.30, 1.0, -0.10), 0.040, 0.012, -16, CLEAR, 0.55), (TRUNK, (-0.35, 1.0, 0.75), 0.028, 0.009, 40, ROSE, 0.55)]


class Drawn:
    """What the shader draws where: each mark's place and facing on the skin."""

    def __init__(self, body):
        bvh = k.body_bvh(body)
        self.flakes = [(*k.surface(bvh, at, Vector(way)), size, turn, much) for at, way, size, turn, much in FLAKES]
        self.sparks = [(*k.surface(bvh, at, Vector(way)), size) for at, way, size in SPARKS]
        self.shards = [(*k.surface(bvh, at, Vector(way)), long_, wide, turn, colour, much) for at, way, long_, wide, turn, colour, much in SHARDS]
        self.nostril = {s: k.surface(bvh, Vector((0, -0.2, 0.386)), Vector((0.115 * s, -1.0, -0.02))) for s in (1, -1)}
        self.pictures = [flake_picture(False), flake_picture(True)]


def across(nrm: Vector, turn: float) -> tuple:
    """The two ways along the skin at a mark, turned by `turn` degrees."""
    x = Vector((0, 0, 1)).cross(nrm)
    x = x.normalized() if x.length > 1e-3 else Vector((1, 0, 0))
    y, a = nrm.cross(x), math.radians(turn)
    return x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)


def shade_with(drawn: Drawn):
    def shade(sh: k.Shader) -> None:
        glow = hasattr(sh, "glow")  # only the third bake paints light of its own (k.bake_glow)
        head, front, low = sh.masks
        mul, add, sub = (lambda a, b: sh.math("MULTIPLY", a, b)), (lambda a, b: sh.math("ADD", a, b)), (lambda a, b: sh.math("SUBTRACT", a, b))

        def dot(at: Vector, axis: Vector):
            off = sh.node("ShaderNodeVectorMath", operation="SUBTRACT")
            sh.link(sh.pos, off.inputs[0])
            off.inputs[1].default_value = tuple(at)
            n = sh.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
            sh.link(off.outputs[0], n.inputs[0])
            n.inputs[1].default_value = tuple(axis)
            return n.outputs["Value"]

        def facing(way: Vector):
            n = sh.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
            sh.link(sh.node("ShaderNodeNewGeometry").outputs["Normal"], n.inputs[0])
            n.inputs[1].default_value = tuple(way)
            return sh.ramp(n.outputs["Value"], 0.15, 0.40)

        if glow:  # ice holds a little of any light, more where it is thin
            sh.add_glow(sh.value(1.0), (0.004, 0.020, 0.070))
            sh.add_glow(front, (0.004, 0.020, 0.030))
            sh.add_glow(low, (0.006, 0.050, 0.085))  # light gathers in its paws and under its belly, where the ice is thin

        # Broad cut planes of light inside the ice, each a little bluer, greener or pinker than the next, soft at their edges.
        for size, colours, much, shift in ((0.125, (tuple(BLUE.lerp(AQUA, 0.45)), tuple(PALE * 1.15), tuple(LILAC)), 0.62, 0.0), (0.070, (tuple(AQUA * 0.7), tuple(PALE * 1.45), tuple(PINK)), 0.46, 3.7)):
            bent = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
            sh.link(sh.scaled_pos(1 / (size * 1.6)), bent.inputs["Vector"])
            at = sh.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
            sh.link(bent.outputs["Color"], at.inputs[0])
            at.inputs[1].default_value = (0.10,) * 3
            tall = sh.node("ShaderNodeVectorMath", operation="ADD")
            sh.link(sh.scaled_pos((1 / size, 1 / size, 0.72 / size)), tall.inputs[0])
            tall.inputs[1].default_value = (shift,) * 3
            sh.link(tall.outputs[0], at.inputs[2])
            cell = sh.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="F1")
            sh.link(at.outputs[0], cell.inputs["Vector"])
            wall = sh.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="DISTANCE_TO_EDGE")
            sh.link(at.outputs[0], wall.inputs["Vector"])
            sep = sh.node("ShaderNodeSeparateColor")
            sh.link(cell.outputs["Color"], sep.inputs[0])
            quiet = sh.ramp(front, 0.0, 1.0, 1.0, 0.62)  # less of it over the face and the chest
            for i, colour in enumerate(colours):
                sh.tint(mul(sh.ramp(sep.outputs[i], 0.58, 0.70), quiet), colour, much * (0.62 if i == 2 else 1.0))
            line = mul(sh.ramp(wall.outputs["Distance"], 0.045, 0.0), sh.ramp(bent.outputs["Fac"], 0.50, 0.62))
            sh.tint(mul(line, quiet), tuple(PALE * 1.2), 0.14)  # a crack of light here and there along a plane's edge
            if glow:
                sh.add_glow(mul(line, quiet), (0.004, 0.015, 0.02))
        sh.tint(sh.ramp(low, 0.35, 1.0), tuple(AQUA.lerp(LILAC, 0.45)), 0.60)

        def oval(at, way, half, colour, much, turn=0.0, soft=0.3, bend=0.0, light=None):
            m = sh.oval(at, way, half, turn=turn, soft=soft, bend=bend)
            sh.tint(m, colour, much)
            if glow and light:
                sh.add_glow(m, light)
            return m

        for at, way, half, colour, much in (((-0.225, -0.10, 0.47), (-1.0, -0.45, 0.2), (0.12, 0.10), PINK, 0.40), ((0.215, 0.02, 0.50), (1.0, 0.0, 0.35), (0.11, 0.10), LILAC, 0.45),
                                            ((-0.20, 0.02, 0.16), (-1.0, 0.0, 0.0), (0.12, 0.09), LILAC, 0.50), ((0.215, 0.16, 0.20), (1.0, 0.2, 0.2), (0.11, 0.09), PINK, 0.34),
                                            ((0.0, 0.33, 0.27), (0.0, 0.7, 0.7), (0.12, 0.10), PINK, 0.36), ((-0.17, -0.15, 0.545), (-0.8, -0.7, 0.8), (0.085, 0.060), LILAC, 0.42), ((0.17, -0.15, 0.545), (0.8, -0.7, 0.8), (0.080, 0.060), PINK, 0.34), ((0.15, -0.20, 0.17), (0.7, -1.0, 0.0), (0.085, 0.070), LILAC, 0.42), ((-0.15, -0.20, 0.15), (-0.7, -1.0, 0.0), (0.085, 0.060), PINK, 0.36)):
            oval(at, way, half, tuple(colour), much, soft=1.0)  # rose and lilac lights in it, as an opal has

        tip = sh.ramp(dot(Vector(TAIL[1]), (Vector(TAIL[3]) - Vector(TAIL[1])).normalized()), -0.02, 0.10)
        sh.tint(mul(tip, sh.ramp(dot(Vector((0, 0.33, 0)), Vector((0, 1, 0))), -0.02, 0.05)), tuple(Vector(ICE_LIGHT).lerp(LILAC, 0.25)), 0.75)  # its tail turns to the flukes' crystal

        # The muzzle, chest and brow catch the light.
        oval((0.0, -0.335, 0.340), (0, -1, 0.0), (0.112, 0.052), tuple(PALE.lerp(Vector(SNOW), 0.24)), 0.85, soft=0.60)
        oval((0.0, -0.24, 0.225), (0, -1, 0.0), (0.105, 0.070), tuple(PALE.lerp(Vector(SNOW), 0.25)), 0.55, soft=1.0)
        oval((0.0, -0.265, 0.268), (0, -1, -0.5), (0.120, 0.034), tuple(BLUE.lerp(LILAC, 0.35)), 0.75, soft=1.0)  # the shade under the muzzle

        # The snowflakes: white, standing up out of the ice a little, a soft blue shade round each.
        for i, (at, nrm, size, turn, much) in enumerate(drawn.flakes):
            x, y = across(nrm, turn)
            uv = sh.node("ShaderNodeCombineXYZ")
            for j, axis in enumerate((x, y)):
                sh.link(add(mul(dot(at, axis / size), 0.5 / 1.08), 0.5), uv.inputs[j])
            tex = sh.node("ShaderNodeTexImage", image=drawn.pictures[int(i % 3 == 1)], extension="CLIP", interpolation="Cubic")
            sh.link(uv.outputs[0], tex.inputs["Vector"])
            sep = sh.node("ShaderNodeSeparateColor")
            sh.link(tex.outputs["Color"], sep.inputs[0])
            here = mul(facing(nrm), sh.ramp(sh.math("ABSOLUTE", dot(at, nrm)), 0.075, 0.060))
            flake, wide = mul(sep.outputs[0], here), mul(sep.outputs[1], here)
            sh.tint(wide, tuple(BLUE * 0.85), 0.62 * much)
            sh.tint(flake, SNOW, 0.97 * much)
            sh.tint(mul(flake, sh.ramp(dot(at, y / size), 0.35, -0.95)), (0.24, 0.62, 0.92), 0.62)  # clearer, bluer ice down its lower arms
            sh.add_height(mul(sep.outputs[0], here), 0.0016 * much)
            if glow:
                sh.glow = sh.mix(sh.glow, (0.10, 0.15, 0.19), mul(flake, much))

        for at, nrm, long_, wide_, turn, colour, much in drawn.shards:  # slivers of light caught inside the ice
            x, y = across(nrm, turn)
            m = mul(sh.ramp(add(sh.math("ABSOLUTE", dot(at, x / wide_)), sh.math("ABSOLUTE", dot(at, y / long_))), 1.0, 0.90), facing(nrm))
            sh.tint(m, colour, much)

        for at, nrm, size in drawn.sparks:
            x, y = across(nrm, 0)
            u, v = sh.math("ABSOLUTE", dot(at, x / size)), sh.math("ABSOLUTE", dot(at, y / size))
            star = mul(sh.ramp(add(sh.math("POWER", u, 0.55), sh.math("POWER", v, 0.55)), 1.0, 0.82), facing(nrm))
            sh.tint(star, SNOW, 0.95)
            if glow:
                sh.add_glow(star, (0.14, 0.18, 0.20))

        for s in (1, -1):
            way = k.mirror(EYE_WAY, s).normalized()
            oval(HEAD + way * 0.235, way, (EYE_SIZE[0] * 1.42, EYE_SIZE[1] * 1.34), tuple(BLUE), 0.42, soft=0.75)  # each eye sits in a soft shade
            c, out = k.mirror(CHEEK, s), Vector((0.62 * s, -1.0, 0.05)).normalized()
            oval(c + out * CHEEK_R, out, (CHEEK_R * 1.18,) * 2, tuple(BLUE), 0.35, soft=0.5)
            full = oval(c + out * CHEEK_R, out, (CHEEK_R * 0.97,) * 2, CORAL, 1.0, soft=0.10)
            low_ = mul(full, sh.ramp(dot(c, Vector((0, 0, 1))), 0.012, -0.040))
            sh.tint(low_, CORAL_DEEP, 0.55)
            if glow:
                sh.glow = sh.mix(sh.glow, (0.10, 0.006, 0.006), full)
            oval(c + Vector((0.004 * s, -CHEEK_R * 0.8, 0.017)), (0.2 * s - 0.2, -1.0, 0.45), (0.014, 0.0085), (1.0, 0.62, 0.58), 0.9, turn=20, soft=0.5)
            # soft lights: one over each eye, one on each side of the back
            at, nrm = drawn.nostril[s]
            sh.tint(sh.oval(at, nrm, (0.0062, 0.0048), turn=-24 * s, soft=0.35), NAVY, 0.95)
        oval(NOSE + Vector((0, -0.024, 0.002)), (0, -1, 0.25), (0.043, 0.025), (0.010, 0.080, 0.42), 0.88, soft=0.45)
        oval(NOSE + Vector((-0.006, -0.018, 0.017)), (0, -0.8, 0.8), (0.018, 0.0075), SNOW, 0.92, soft=0.4)
        oval((-0.105, -0.150, 0.592), (-0.45, -0.7, 0.9), (0.0125, 0.044), SNOW, 0.85, turn=-60, soft=0.40, bend=0.35, light=(0.10, 0.13, 0.15))
        oval((-0.168, -0.128, 0.548), (-0.8, -0.7, 0.6), (0.0095, 0.012), SNOW, 0.85, turn=-30, soft=0.45, light=(0.10, 0.13, 0.15))
    return shade


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_DARK, EYE_BLUE, EYE_LIGHT = (0.004, 0.007, 0.050), (0.014, 0.075, 0.42), (0.11, 0.48, 0.95)


def deep_blue(eye, sx: float, sy: float) -> None:
    """Paints an eye as the card's: navy under the lid and in its middle, a clear blue pooled low down."""
    paint, uv = eye.data.color_attributes[k.PART_PAINT], eye.data.uv_layers.active.data
    at = {loop.vertex_index: uv[loop.index].uv.copy() for loop in eye.data.loops}
    for v, (u, w) in at.items():
        a, b = (u - 0.5) / sx, (w - 0.5) / sy
        r = math.hypot(a, b)
        if r > 0.95:
            continue  # the line round it stays
        c = Vector(EYE_DARK).lerp(Vector(EYE_BLUE), k.smoothstep(0.50, -0.20, b)).lerp(Vector(EYE_LIGHT), k.smoothstep(-0.12, -0.80, b))
        c = c.lerp(Vector(EYE_DARK), 0.85 * k.smoothstep(0.66, 0.36, math.hypot(a, b - 0.14)))  # the pupil, soft
        paint.data[v].color = (*c.lerp(Vector(EYE_DARK), 0.5 * k.smoothstep(0.80, 0.95, r)), 1.0)


def build_face(body, mats: dict) -> tuple:
    """(each eye's parts, where each eye's bone sits, the smile, the open mouth, where its bone sits)."""
    bvh = k.body_bvh(body)
    eyes, seats = {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, HEAD, way, mats, s, size=EYE_SIZE, lid_width=0.0078)
        deep_blue(eyes[side_][0], *EYE_SIZE)
        at, nrm = k.surface(bvh, HEAD, way)
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        for ob in eyes[side_]:  # set into the head: less proud of the skin than the kit lays it
            for v in ob.data.vertices:
                hit = bvh.ray_cast(v.co + nrm * 0.2, -nrm)[0]
                if hit is not None and (v.co - hit).dot(nrm) > 0:
                    v.co = hit + (v.co - hit) * EYE_PROUD
            f.light_flat(ob, nrm)
        seats[side_] = (at - up * (EYE_SIZE[1] * 0.75), nrm)
    # The smile: under each half of the muzzle a small curve, the two meeting under the nose.
    smile = []
    fall = f.Curve([(0.0, 0.3500), (0.010, 0.3330), (0.026, 0.3235), (0.044, 0.3250), (0.058, 0.3345), (0.068, 0.3480)])
    for s in (1, -1):
        pts = []
        for x in np.linspace(0.0, 0.057, 19):
            hit, hn, _, _ = bvh.ray_cast(Vector((s * x, -0.60, float(fall.at(np.array([x]))[0][0]))), Vector((0, 1, 0)))
            pts.append(hit + hn * 0.0012)
        smile.append(k.part(f"Smile{s}", k.tube(pts, [0.0036 * (0.60 + 0.40 * math.sin(math.pi * min(1.0, 0.12 + i / 18.5))) for i in range(19)], 6), mats["M_Dark"],
                            smooth=True, label="Mouth"))
    # The open mouth it cries out with, laid on the chin like a drawing: at rest it is folded away under the smile (`act_face`).
    middle, wide, tall = Vector((0, 0, 0.3010)), 0.037, 0.0270
    at, nrm = k.surface(bvh, Vector((0, -0.18, middle.z)), Vector((0, -1.0, 0.0)))
    bm, colours = bmesh.new(), {}

    def spot(r: float, a: float, lift: float):
        x, z = wide * r * math.cos(a), tall * r * math.sin(a)
        z = min(z, 0.45 * tall + 0.30 * abs(x))  # flat along the smile, round below
        hit, hn, _, _ = bvh.ray_cast(Vector((x, -0.60, middle.z + z)), Vector((0, 1, 0)))
        v = bm.verts.new(hit + hn * lift)
        tongue = k.smoothstep(-0.05, -0.35, z / tall) * k.smoothstep(0.80, 0.55, abs(x) / wide)
        c = Vector((0.060, 0.006, 0.050)).lerp(Vector((0.74, 0.11, 0.17)), tongue)
        colours[v] = tuple(c) if r < 0.90 else NAVY
        return v

    turns = [2 * math.pi * i / 28 for i in range(28)]
    rings = [[spot(r, a, lift) for a in turns] for r, lift in ((0.35, 0.0030), (0.62, 0.0030), (0.86, 0.0030), (0.905, 0.0032), (1.0, 0.0026), (1.02, -0.003))]
    bm.faces.new(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(28):
            bm.faces.new((r0[i], r0[(i + 1) % 28], r1[(i + 1) % 28], r1[i]))
    bm.faces.new(rings[-1][::-1])
    gape = k.part("Gape", bm, mats["M_Mouth"], smooth=True, label="Mouth", colours=colours, facing=nrm)
    return eyes, seats, smile, gape, (at, nrm)


ICE_WHITE, ICE_LIGHT, ICE_MID, ICE_DEEP = (0.60, 0.90, 1.0), (0.13, 0.55, 0.86), (0.030, 0.27, 0.72), (0.014, 0.095, 0.55)


def cut_ice(name: str, bm, mats: dict, paint, **part) -> bpy.types.Object:
    """A shape of flat cut planes, each with a colour of its own: paint(middle, normal). For that its faces are cut free of
    each other, so the kit cannot tell their outsides any more: they are turned back here."""
    out, colours, outside = bmesh.new(), {}, []
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for face in bm.faces:
        c = tuple(paint(face.calc_center_median(), face.normal))
        outside.append(face.normal.copy())
        vs = [out.verts.new(v.co) for v in face.verts]
        out.faces.new(vs)
        colours.update({v: c for v in vs})
    bm.free()
    ob = k.part(name, out, mats["M_Ice"], colours=colours, **part)
    for face, way in zip(ob.data.polygons, outside):
        if face.normal.dot(way) < 0.0:
            face.flip()
    ob.data.update()
    return ob


def bent(path: list, steps: int) -> list:
    """A smooth path through a few points."""
    n = len(path) - 1
    curves = [f.Curve([(i / n, p[j]) for i, p in enumerate(path)]) for j in range(3)]
    return [Vector([float(c.at(np.array([i / steps]))[0][0]) for c in curves]) for i in range(steps + 1)]


# Each whisker, on its own left: its line from the root in the muzzle to the tip, its thickness at the root, and the icicles that
# hang off it: (how far along, how long, thickness, how far they lean out).
WHISKERS = [
    ([(0.040, -0.288, 0.338), (0.092, -0.342, 0.310), (0.130, -0.348, 0.256), (0.146, -0.340, 0.190)], 0.0175, [(0.45, 0.056, 0.0095, 0.1), (0.72, 0.046, 0.0078, 0.6)]),
    ([(0.056, -0.268, 0.352), (0.142, -0.332, 0.350), (0.222, -0.338, 0.302), (0.272, -0.314, 0.212)], 0.0190, [(0.36, 0.060, 0.0100, -0.1), (0.58, 0.072, 0.0105, 0.15), (0.80, 0.046, 0.0080, 0.6)]),
    ([(0.180, -0.186, 0.338), (0.254, -0.240, 0.346), (0.316, -0.236, 0.328), (0.364, -0.212, 0.275)], 0.0150, [(0.42, 0.046, 0.0085, 0.0), (0.68, 0.050, 0.0085, 0.3)]),
]


def icicle(line: list, radius: float, root: float = 0.8, sides: int = 5) -> bmesh.types.BMesh:
    """A cut icicle along a line: thick near its root, drawn out to a point."""
    n = len(line) - 1
    radii = [radius * max(0.04, (root + (1.0 - root) * min(1.0, 4 * i / n)) * (1.0 - (i / n) ** 1.7)) for i in range(n + 1)]
    return k.tube(line, radii, sides)


def join_bm(parts: list) -> bmesh.types.BMesh:
    out = bmesh.new()
    for bm in parts:
        at = {v: out.verts.new(v.co) for v in bm.verts}
        for face in bm.faces:
            out.faces.new([at[v] for v in face.verts])
        bm.free()
    return out


def build_whiskers(mats: dict) -> list:
    """[(the part, its side, its line)]: frosted white on top, clear blue below and at the points."""
    out = []
    for s in (1, -1):
        for i, (path, r, drips) in enumerate(WHISKERS):
            path = [k.mirror(p, s) for p in path]
            path[0] += (path[0] - path[1]).normalized() * 0.022  # its root well inside the head, so it grows out of it
            line = bent(path, 16)
            shapes = [icicle(line, r, root=0.72, sides=7)]
            for t, long_, thin, lean in drips:
                at = line[round(16 * t)]
                thin = min(thin, 0.9 * r * (1.0 - t ** 1.7))  # never thicker than what it hangs from
                shapes.append(icicle(bent([at + Vector((0, 0, 0.004)), at + Vector((s * lean * long_ * 0.35, 0, -long_ * 0.5)), at + Vector((s * lean * long_, 0.0, -long_))], 5), thin, root=1.0, sides=6))
            bm = join_bm(shapes)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bm.normal_update()
            tip, span = line[-1], (line[-1] - line[2]).length
            colours = {}
            for v in bm.verts:
                along = 1.0 - min(1.0, (v.co - tip).length / span)
                c = Vector(ICE_LIGHT).lerp(Vector(ICE_MID), k.smoothstep(0.15, -0.65, v.normal.z) * 0.95 + 0.35 * along * k.smoothstep(0.6, 0.0, v.normal.z))
                colours[v] = tuple(c.lerp(Vector(ICE_WHITE), k.smoothstep(0.25, 0.85, v.normal.z)))  # a white edge on top, clear cyan, deep blue under it
            out.append((k.part(f"Whisker{s}_{i}", bm, mats["M_Ice"], smooth=True, label=f"{k.side(s)} whiskers", group="Whiskers", colours=colours), s, line))
    return out


def fluke(base: Vector, way: Vector, flat: Vector, long_: float, wide: float, thick: float, seed: int) -> bmesh.types.BMesh:
    """A big cut crystal shaped like a leaf: a ridge down each face, its edges cut in straight, uneven steps."""
    way = way.normalized()
    flat = (flat - way * flat.dot(way)).normalized()
    out = way.cross(flat)
    rnd = np.random.default_rng(seed)
    bm = bmesh.new()
    rings = []
    for t, w in ((0.0, 0.40), (0.38, 1.0), (0.74, 0.70)):
        a, b, ridge = (1.0 + 0.10 * rnd.uniform(-1, 1) for _ in range(3))
        off = 0.22 * rnd.uniform(-1, 1)
        at = base + way * (long_ * t)
        w *= wide
        h = thick * min(1.0, 0.55 + 1.2 * w / wide) * (1.0 if t < 0.6 else 0.75) * ridge
        rings.append([bm.verts.new(at + q) for q in (out * (w * a) , out * (w * (0.42 + off)) + flat * h, out * (-w * (0.40 - off)) + flat * (h * 0.86),
                                                     out * (-w * b), out * (-w * (0.40 - off)) - flat * (h * 0.86), out * (w * (0.42 + off)) - flat * h)])
    tip = bm.verts.new(base + way * long_ + out * (wide * 0.06))
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new((r0[i], r0[j], r1[j]))
            bm.faces.new((r0[i], r1[j], r1[i]))
    for i in range(6):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 6], tip))
    bm.faces.new(rings[0][::-1])
    return bm


def build_flukes(body, mats: dict) -> list:
    out = []
    bvh = k.body_bvh(body)
    root = Vector(TAIL[-1]) - Vector((0, 0.012, 0.038))
    for j, (way, flat, long_, wide, thick, lean) in enumerate((((0.92, 0.30, 1.0), (0.30, -1.0, 0.10), 0.315, 0.082, 0.026, 1), ((-0.98, 0.26, 0.92), (-0.30, -1.0, 0.10), 0.300, 0.078, 0.026, -1),
                                                               ((0.04, 0.50, 1.0), (0.0, -1.0, 0.5), 0.170, 0.050, 0.020, 0))):
        way, flat = Vector(way), Vector(flat)
        w = way.normalized()
        side = w.cross((flat - w * flat.dot(w)).normalized())
        if side.x * lean < 0:
            side = -side
        shapes = [fluke(root, way, flat, long_, wide, thick, 11 + j)]
        if lean:
            for t, l_, r in ((0.36, 0.088, 0.0120), (0.56, 0.066, 0.0100)):  # icicles off its outer edge
                at = root + w * (long_ * t) + side * (wide * (0.86 if t < 0.5 else 0.78))
                shapes.append(icicle([at + side * -0.006 + Vector((0, 0, 0.012)), at + side * 0.004 + Vector((0, 0, -l_ * 0.4)), at + side * 0.004 + Vector((0, 0, -l_))], r, root=1.0, sides=4))
        rnd = np.random.default_rng(5 + j)

        def paint(c, n):
            t = max(0.0, min(1.0, (c - root).dot(w) / long_))
            col = LILAC.lerp(Vector(ICE_MID), k.smoothstep(0.05, 0.45, t)).lerp(Vector(ICE_LIGHT), k.smoothstep(0.35, 0.95, t))
            pick = rnd.uniform()
            col = col.lerp(Vector(ICE_WHITE), 0.38) if pick < 0.22 else col.lerp(PINK, 0.30) if pick < 0.44 else col.lerp(Vector(ICE_DEEP), 0.38) if pick < 0.62 else col
            return col.lerp(Vector(ICE_WHITE), 0.35 * k.smoothstep(0.2, 0.9, n.z))

        if not lean:  # small crystals crowd round the root of the flukes
            axis = (Vector(TAIL[3]) - Vector(TAIL[2])).normalized()
            for i in range(8):
                a = 2 * math.pi * (i + 0.3 * (i % 2)) / 8
                round_ = Vector((math.cos(a), 0, 0)) + axis.cross(Vector((1, 0, 0))) * math.sin(a)
                at = bvh.find_nearest(Vector(TAIL[3]) - axis * (0.030 + 0.012 * (i % 2)) + round_ * 0.05)[0]
                up = axis * 1.25 + round_ * 0.65
                shapes.append(fluke(at - up.normalized() * 0.026, up, round_, 0.092 + 0.034 * (i % 2), 0.022, 0.013, 31 + i))
        out.append(cut_ice(f"Fluke{j}", join_bm(shapes), mats, paint, label="Tail flukes"))
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.200, 0.190), (0, 0.090, 0.215), (0, 0.000, 0.235), (0, -0.030, 0.265), (0, -0.045, 0.320), (0, -0.290, 0.360)]
GROUND = 0.035
FLOOR = 0.02
PUFFS = ("skull", "belly")  # bones nothing else hangs from but the face: they squash and stretch


def bones(seats: dict, mouth: tuple) -> tuple:
    extra = [("skull", (0, -0.060, 0.300), (0, -0.060, 0.420), "head"), ("belly", (0, 0.030, 0.050), (0, 0.030, 0.170), "spine")]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra.append((f"eye.{side_}", tuple(at), tuple(at + up * 0.03), "skull"))
    extra.append(("mouth", tuple(mouth[0]), tuple(mouth[0] + mouth[1] * 0.03), "skull"))
    for s, side_ in ((1, "L"), (-1, "R")):
        a, b = k.mirror((0.066, -0.290, 0.345), s), k.mirror((0.175, -0.325, 0.325), s)
        extra += [(f"whisker.{side_}", tuple(a), tuple(b), "skull"), (f"tips.{side_}", tuple(b), tuple(k.mirror((0.268, -0.315, 0.230), s)), f"whisker.{side_}")]
    return k.quadruped_bones(SPINE, FRONT, HIND, TAIL, extra=extra)


def skin_weights(co: Vector, limb: float) -> dict:
    """A point of the skin: along the back from bone to bone in long soft blends, the head on the skull, a flipper on its own bones."""
    r = Vector([(a - b) / c for a, b, c in zip((co.x, max(co.y, -0.205), co.z), HEAD, HEAD_HALF)]).length  # all of the muzzle is head
    skull = k.smoothstep(1.42, 0.98, r) * k.smoothstep(0.17, 0.30, co.z)
    neck = k.smoothstep(1.75, 1.20, r) * k.smoothstep(0.13, 0.25, co.z)
    if co.y < -0.20:
        jaw = k.smoothstep(0.262, 0.290, co.z)
        skull, neck = max(skull, jaw), max(neck, jaw)
    tail1, tail2, tail3 = k.smoothstep(0.24, 0.345, co.y), k.smoothstep(0.325, 0.40, co.y), k.smoothstep(0.215, 0.255, co.z) * k.smoothstep(0.36, 0.40, co.y)
    a, b = k.smoothstep(0.12, -0.02, co.y), k.smoothstep(0.20, 0.06, co.y)
    trunk = {"chest": a * 0.55, "spine": b * (1 - a) * 0.5, "hips": (1 - b) * 0.75}
    trunk["belly"] = 1.0 - sum(trunk.values())
    out = {n: w * (1 - tail1) for n, w in trunk.items()}
    out["tail.1"], out["tail.2"], out["tail.3"] = tail1 * (1 - tail2), tail1 * tail2 * (1 - tail3), tail1 * tail2 * tail3
    out = {n: w * (1 - neck) for n, w in out.items()}
    out["neck"], out["skull"] = neck * (1 - skull), neck * skull
    if limb > 0.0:
        side_, front = "L" if co.x > 0 else "R", co.y < 0.03
        upper, lower, foot = ("upperarm", "forearm", "frontpaw") if front else ("thigh", "shin", "hindpaw")
        p, q = k.smoothstep(0.035, 0.080, co.z), k.smoothstep(0.075, 0.135, co.z)
        out = {n: w * (1 - limb) for n, w in out.items()}
        out[f"{foot}.{side_}"], out[f"{lower}.{side_}"], out[f"{upper}.{side_}"] = limb * (1 - p), limb * p * (1 - q), limb * p * q
    return out


def set_weights(body) -> None:
    """Weights worked out from the shape itself, in place of the heat weights: even blends, so the gloss never creases."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    groups = {}
    p = np.array([tuple(v.co) for v in body.data.vertices])
    trunk = f.melt(head_field(p), torso_field(p), neck_soft(p))
    for v, d in zip(body.data.vertices, trunk):
        limb = k.smoothstep(-0.004, 0.040, float(d)) * k.smoothstep(0.18, 0.11, v.co.z) * k.smoothstep(0.03, 0.08, abs(v.co.x))
        best = sorted(((n, w) for n, w in skin_weights(v.co, limb).items() if w > 0.01), key=lambda x: -x[1])[:4]
        total = sum(w for _, w in best)
        for name, w in best:
            groups.setdefault(name, body.vertex_groups.get(name) or body.vertex_groups.new(name=name)).add([v.index], w / total, "REPLACE")


def hang_whiskers(whiskers: list) -> None:
    """Each whisker bends along its line: stiff at the root, its points on the late bone."""
    for ob, s, line in whiskers:
        side_ = "L" if s > 0 else "R"
        a, b, c = (ob.vertex_groups.new(name=n) for n in ("skull", f"whisker.{side_}", f"tips.{side_}"))
        for v in ob.data.vertices:
            j = min(range(len(line)), key=lambda i: (line[i].xy - v.co.xy).length + 0.3 * abs(line[i].z - v.co.z)) / (len(line) - 1)
            root, tip = k.smoothstep(0.30, 0.02, j), k.smoothstep(0.30, 0.95, j)
            for g, w in ((a, root), (b, (1 - root) * (1 - tip)), (c, (1 - root) * tip)):
                if w > 0.005:
                    g.add([v.index], w, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
TAIL_BONES = ["tail.1", "tail.2", "tail.3"]


def whisk(lift: float = 0.0, back: float = 0.0, late: float = 0.0) -> dict:
    """Both sides' whiskers alike: lifted by `lift` degrees, swept `back`, the points `late` degrees further up."""
    out = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        out[f"whisker.{side_}"] = (0, -lift * s, back * s)
        out[f"tips.{side_}"] = (0, -late * s, 0.8 * back * s)
    return out


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Two slow breaths, a look to each side with a tilt of the head, then a happy wiggle that shakes the whiskers and the flukes."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    look = 1.0 * k.smoothstep(0.08, 0.20, t) * k.smoothstep(0.44, 0.32, t) - 0.9 * k.smoothstep(0.42, 0.54, t) * k.smoothstep(0.74, 0.62, t)
    u = min(1.0, max(0.0, (t - 0.74) / 0.26))
    joy = math.sin(6 * math.pi * u) * (1 - u) * min(1.0, 6 * u)
    late = math.sin(6 * math.pi * u - 1.2) * (1 - u) * min(1.0, 3 * u) if 0 < u < 1 else 0.0
    rot = {
        "spine": (0.8 * math.sin(b), 0, 1.5 * look),
        "chest": (-1.2 * math.sin(b + 0.3), 2.0 * joy, 3.0 * look),
        "neck": (1.2 * math.sin(b + 0.8) - 2.0 * abs(look), -2.5 * look - 4.0 * joy, 8.0 * look),
        "head": (-1.6 * math.sin(b + 1.2) - 2.0 * abs(look), -4.0 * look - 5.0 * joy, 6.0 * look),
        "hips": (0, -2.5 * joy, -2.0 * joy),
    }
    rot.update(whisk(lift=2.5 * math.sin(b - 0.9), late=3.5 * math.sin(b - 1.8)))
    for s, side_ in ((1, "L"), (-1, "R")):
        x, y, z = rot[f"whisker.{side_}"]
        rot[f"whisker.{side_}"] = (x, y + 6.0 * late, z - 3.0 * look)
        x, y, z = rot[f"tips.{side_}"]
        rot[f"tips.{side_}"] = (x, y + 9.0 * late, z)
    for i, bone in enumerate(TAIL_BONES):
        rot[bone] = (3.0 * math.sin(b - 0.7 * i), 0, 4.0 * math.sin(wv - 0.6 * i) + (6 + 3 * i) * (late if i else joy))
    return rot, {"hips": (0.004 * math.sin(wv), 0, 0)}, {"belly": 1.0 + 0.020 * math.sin(b) - 0.04 * abs(joy), "skull": 1.0 + 0.008 * math.sin(b - 0.6) - 0.05 * joy}


ATTACK_FRAMES = 40
ATTACK_KEYS = [  # sinks back; rears up; springs; flops down belly first with its head thrust out; bounces; home
    (0, {}, {}, {}),
    (6, {"hips": (1, 0, 0), "chest": (2, 0, 0), "neck": (6, 0, 0), "head": (6, 0, 0), "tail.1": (-12, 0, 0), **whisk(lift=-8, back=6, late=-10)}, {"hips": (0, 0.016, -0.010)}, {"belly": 0.90, "skull": 0.92}),
    (12, {"hips": (-7, 0, 0), "chest": (-14, 0, 0), "neck": (-9, 0, 0), "head": (-9, 0, 0), "upperarm.L": (-22, 0, 0), "upperarm.R": (-22, 0, 0), "tail.1": (14, 0, 0), **whisk(lift=14, back=10, late=16)},
     {"hips": (0, 0.014, 0.004)}, {"belly": 1.07, "skull": 1.07}),
    (17, {"hips": (-3, 0, 0), "chest": (2, 0, 0), "neck": (-4, 0, 0), "head": (-6, 0, 0), "upperarm.L": (-34, 0, 0), "upperarm.R": (-34, 0, 0), "tail.1": (-10, 0, 0), **whisk(lift=20, back=9, late=24)},
     {"hips": (0, -0.030, 0.0)}, {"belly": 1.06, "skull": 1.05}),
    (22, {"hips": (0, 0, 0), "chest": (2, 0, 0), "neck": (-4, 0, 0), "head": (-5, 0, 0), "upperarm.L": (14, 0, 0), "upperarm.R": (14, 0, 0), "tail.1": (-22, 0, 0), **whisk(lift=-10, back=8, late=-22)},
     {"hips": (0, -0.030, -0.007)}, {"belly": 0.90, "skull": 0.89}),
    (28, {"hips": (-1, 0, 0), "chest": (-1, 0, 0), "neck": (2, 0, 0), "head": (3, 0, 0), "tail.1": (8, 0, 0), **whisk(lift=5, back=0, late=9)}, {"hips": (0, -0.018, -0.002)}, {"belly": 1.03, "skull": 1.03}),
    (34, {"chest": (1, 0, 0), "head": (-1, 0, 0), "tail.1": (-3, 0, 0), **whisk(lift=-2, late=-3)}, {"hips": (0, -0.004, -0.002)}, {"belly": 0.98, "skull": 0.99}),
    (40, {}, {}, {}),
]
HOP = (12, 21, 0.085)  # the attack leaves the ground at a frame, is back on it at another, and is this high between (m)
HIT_FRAMES = 30
KNOCK = (1, 9, 0.050)  # a hit knocks it off its feet
HIT_KEYS = [  # knocked back and flat, up in a stretch, two wobbles
    (0, {}, {}, {}),
    (4, {"hips": (-5, 0, 5), "chest": (-4, 0, 5), "neck": (-13, 0, 8), "head": (-12, 10, 8), "tail.1": (10, 0, -10), **whisk(lift=16, back=-7, late=20)}, {"hips": (0, 0.030, -0.004)}, {"belly": 0.87, "skull": 0.84}),
    (10, {"hips": (0, 0, 0), "chest": (2, 0, 1), "neck": (4, 0, 0), "head": (6, -5, -4), "tail.1": (-6, 0, 6), **whisk(lift=-10, back=8, late=-18)}, {"hips": (0, 0.022, -0.006)}, {"belly": 1.05, "skull": 1.06}),
    (16, {"chest": (-1, 0, 0), "neck": (-2, 0, 0), "head": (-3, 3, 2), "tail.1": (3, 0, -3), **whisk(lift=6, back=-3, late=9)}, {"hips": (0, 0.012, -0.002)}, {"belly": 0.96, "skull": 0.96}),
    (22, {"head": (1, -1, -1), **whisk(lift=-3, late=-4)}, {"hips": (0, 0.006, 0)}, {"belly": 1.015, "skull": 1.02}),
    (30, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.2": (2.0, 0.7, 0.8), "tail.3": (4.0, 0.9, 1.0)}


def keyed_move(keys: list, frames: int, hop: tuple | None = None):
    """The key poses as a smooth move, sampled on every frame. A `hop` is thrown on top of them: a real arc, the flippers swept back in it."""
    def pose(t: float) -> tuple:
        rot, loc, scale = k.keyed(keys, t * frames)
        rot = k.follow(rot, keys, t * frames, "tail.1", TAIL_FOLLOW)
        if hop:
            u = min(1.0, max(0.0, (t * frames - hop[0]) / (hop[1] - hop[0])))
            up = 4.0 * u * (1.0 - u)
            x, y, z = loc["hips"]
            loc["hips"] = (x, y, z + hop[2] * up)
            tuck = min(1.0, 3.0 * up)
            for side_ in "LR":
                rot[f"thigh.{side_}"], rot[f"shin.{side_}"], rot[f"hindpaw.{side_}"] = (-26 * tuck, 0, 0), (8 * tuck, 0, 0), (-34 * tuck, 0, 0)
        return rot, loc, scale
    return k.sampled(pose, frames)


WALK_FRAMES = 24


def walk_pose(t: float) -> tuple:
    """A waddling scoot: short steps, the whole seal rolling over the flippers that stand, whiskers and flukes swinging after it."""
    rot, loc, _ = k.quad_walk(t, swing=22, fold=32, bob=0.019, sink=-0.013, tail=TAIL_BONES, tail_swing=20, roll=7.5)
    wv = 2 * math.pi * t
    x, y, z = rot["head"]
    rot["head"] = (x - 2.5 * math.cos(2 * wv - 0.9), -9.0 * math.sin(wv - 0.5), z)
    rot["neck"] = (rot["neck"][0], -5.5 * math.sin(wv - 0.3), rot["neck"][2])
    rot.update(whisk(lift=5 * math.cos(2 * wv - 1.0), late=8 * math.cos(2 * wv - 1.9)))
    return rot, loc, {"belly": 1.0 + 0.030 * math.cos(2 * wv + 0.3), "skull": 1.0 + 0.018 * math.cos(2 * wv - 0.5)}


CLIPS = ("attack", "hit", "idle", "walk")


def each_frame(rig):
    """(clip, its last frame, frame), with the scene on it."""
    for clip in CLIPS:
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            yield clip, last, fr


def keep_volume(rig) -> None:
    """A puff's one scale is how tall it is: as it gets shorter it gets wider."""
    for _, _, fr in each_frame(rig):
        for name in PUFFS:
            pb = rig.pose.bones[name]
            tall = pb.scale.y
            pb.scale = (tall ** -0.5, tall, tall ** -0.5)
            pb.keyframe_insert("scale", frame=fr, group=name)


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


# How tall its eyes are at frames of a move, and how far open its mouth is (0: folded away under the smile).
EYES = {"attack": [(0, 1.0), (6, 0.72), (11, 0.92), (19, 0.92), (22, 0.66), (28, 1.0), (40, 1.0)], "hit": [(0, 1.0), (3, 0.12), (12, 0.12), (17, 0.8), (21, 1.0), (30, 1.0)]}
GAPE = {"attack": [(0, 0.0), (7, 0.0), (12, 1.0), (20, 1.05), (24, 0.75), (30, 0.0), (40, 0.0)], "hit": [(0, 0.0), (3, 0.72), (11, 0.60), (18, 0.0), (30, 0.0)]}


def act_face(rig) -> None:
    for clip, last, fr in each_frame(rig):
        tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
        for side_ in "LR":
            pb = rig.pose.bones[f"eye.{side_}"]
            pb.scale = (1.0 + 0.10 * (1.0 - tall), tall, 1.0)
            pb.keyframe_insert("scale", frame=fr, group=pb.name)
        wide = between(GAPE.get(clip, [(0, 0.0), (last, 0.0)]), fr)
        pb = rig.pose.bones["mouth"]
        pb.scale = (max(0.04, wide),) * 3
        pb.location = (0.0, -0.016 * (1.0 - min(1.0, 2.5 * wide)), 0.0)
        for path in ("scale", "location"):
            pb.keyframe_insert(path, frame=fr, group=pb.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES, HOP), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES, KNOCK), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    keep_volume(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], legs, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


def net_piece(at) -> int:
    """Which piece of the skin's net a point is on: its muzzle, its tail, each flipper, the rest."""
    if at.y < -0.262 and 0.27 < at.z < 0.43 and abs(at.x) < 0.11:
        return 1 if at.z < 0.366 else 7
    if at.y > 0.33:
        return 2
    if at.z < 0.085 and abs(at.x) > 0.06:
        return 3 + (at.x > 0) + 2 * (at.y > 0.03)
    return 0


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    for s in (1, -1):
        k.eye_rest(body, HEAD, k.mirror(EYE_WAY, s), EYE_SIZE, amount=0.6)
    shade = shade_with(Drawn(body))
    k.uv_unwrap = f.lay_net(net_piece)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.17, ao=0.34, top=0.08, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.6)
    eyes, seats, smile, gape, mouth = build_face(body, mats)
    whiskers = build_whiskers(mats)
    flukes = build_flukes(body, mats)
    parts = eyes["L"] + eyes["R"] + smile + [gape] + [w[0] for w in whiskers] + flukes
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats, mouth)
    rig = k.build_rig("Frostnip", specs)
    k.skin_body(body, rig)
    set_weights(body)
    hang_whiskers(whiskers)
    k.attach_parts(body, {"skull": smile, "eye.L": eyes["L"], "eye.R": eyes["R"], "mouth": [gape], "tail.3": flukes})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
