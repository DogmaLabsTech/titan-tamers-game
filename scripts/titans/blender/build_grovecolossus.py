"""Builds Grovecolossus (the walking forest, Thornbeast's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_grovecolossus.py -- \
      --out assets/titans/grovecolossus.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the nature parts in nature_kit.py; the recipe is docs/titan-bar.md.

From the card: two little trees rise from a low leafy mantle. A rounded trunk face with mossy
brows, luminous green eyes and a smile carved along the grain. A narrow waist under
sweeping chest roots, knotted knees and spreading feet. Long braided arms end in hooked fingers,
with sprouting twigs and mint and honey mushrooms along the bark. A bird and a squirrel
nestle in the canopy. About 2.8 m to the top of its canopy
(Thornbeast, its stage before, is 1.1 m); front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3.5 s: a slow sway
like a tree in the wind, the canopy swaying a beat late, the arms hanging and swinging),
`attack` (1.8 s: smash: both arms rise, then come down together in front, the body bowing after
them), `hit` (1 s: a slow, creaking stagger) and `walk` (1.4 s: a slow, ground-shaking stride).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import nature_kit as nk  # noqa: E402

TITAN_ID = "grovecolossus"
PALETTE = {  # linear colour, roughness, metallic, emission
    "M_Blue": ((0.008, 0.23, 0.43), 0.81, 0.0, 0.0),
    "M_Russet": ((0.38, 0.087, 0.008), 0.81, 0.0, 0.0),
    "M_Eye": ((0.012, 0.38, 0.039), 0.76, 0.0, 0.12),
    "M_Glint": ((0.092, 0.72, 0.012), 0.72, 0.0, 0.41),
    "M_Dark": ((0.008, 0.0015, 0.003), 0.87, 0.0, 0.0),
    "M_Leaf": ((0.016, 0.111, 0.02), 0.8, 0.0, 0.0),
    "M_LeafLight": ((0.14, 0.31, 0.009), 0.8, 0.0, 0.0),
    "M_Cap": ((0.64, 0.23, 0.018), 0.72, 0.0, 0.32),
    "M_GlowCap": ((0.012, 0.52, 0.24), 0.7, 0.0, 0.75),
    "M_Stalk": ((0.39, 0.22, 0.075), 0.8, 0.0, 0.0),
    "M_Wood": ((0.24, 0.102, 0.035), 0.85, 0.0, 0.0),
}
BARK = Vector((0.048, 0.012, 0.009))
BARK_TOP = Vector((0.153, 0.057, 0.016))
BARK_DARK = (0.012, 0.002, 0.004)
FACE_WOOD = Vector((0.138, 0.054, 0.019))
EYE_X, EYE_Z = 0.136, 1.811
SMILE_HALF = 0.198
SMILE_Z, SMILE_RISE, SMILE_CURL, SMILE_TILT = 1.652, 0.026, 0.019, 0.004
MOSS_LIGHT = (0.218, 0.38, 0.009)
MOSS_DARK = (0.013, 0.058, 0.005)
CANOPY = (0.015, 0.117, 0.017)
CANOPY_LIGHT = (0.115, 0.242, 0.005)
CANOPY_DARK = (0.005, 0.065, 0.031)

HEAD = Vector((0.0, -0.47, 1.79))
ARM = [(0.66, 0.0, 1.82), (0.84, 0.02, 1.36), (0.9, -0.08, 0.88), (0.9, -0.14, 0.64)]
LEG = [(0.32, 0.05, 1.0), (0.42, -0.06, 0.56), (0.4, 0.04, 0.13), (0.4, -0.3, 0.04)]
# The arms bow out beyond the elbow bones. The grooves follow the sculpt, not the skeleton.
ROOT_AXIS = [(0.68, 0, 1.76), (0.94, 0.01, 1.29), (1.01, -0.14, 0.84)]
FOOT = (0.45, -0.08, 0.11)
CROWNS = [  # the low mantle, then the two little trees standing clear of it
    ((0, 0.16, 2.048), 0.397), ((0.59, -0.025, 1.941), 0.398), ((-0.59, -0.025, 1.941), 0.398),
    ((0.91, 0.09, 1.82), 0.254), ((-0.91, 0.09, 1.82), 0.254),
    ((-0.594, 0.142, 2.462), 0.323), ((0.478, 0.18, 2.55), 0.365),
]
TRI_BUDGET_BODY = 9700
TRI_BUDGET_CROWNS = 5620
VOXEL = 0.01
RELAX = 12


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def crown_blobs(c: Vector, r: float) -> list:
    """A flattened crown. Offset the scallops in each tier and vary their sizes."""
    blobs = [(tuple(c), (r, 0.85*r, 0.51*r))]
    for count, spread, z, radius in [(11, 0.892, -0.14, 0.35), (6, 0.547, 0.21, 0.39)]:
        for i in range(count):
            a = math.tau * i / count + 2 * c.x + z
            p = c + r * Vector((spread * math.cos(a), 0.86 * spread * math.sin(a), z + 0.087 * math.sin(5*a)))
            h = r * radius * (1 + 0.15 * math.cos(3*a))
            blobs.append((tuple(p), (h, h, h * 0.84)))
    return blobs


BRAID_STRANDS = 3
BRAID_TURNS = 0.68


def braid(s: int) -> list:
    blobs = []
    for strand in range(BRAID_STRANDS):
        for i in range(21):
            t = i / 20
            j = int(t >= 0.5)
            p = sx(ROOT_AXIS[j], s).lerp(sx(ROOT_AXIS[j+1], s), t * 2 - j)
            a = math.tau * (strand / BRAID_STRANDS + BRAID_TURNS * t)
            r = 0.104 + 0.013 * math.cos(math.tau * t)
            p += Vector((s * math.cos(a) * r, math.sin(a) * r, 0))
            blobs.append((tuple(p), (0.086,) * 3))
    return blobs


def body_blobs() -> list:
    blobs = k.labelled("Hips", [((0, 0.04, 0.98), (0.35, 0.26, 0.2))])
    blobs += k.labelled("Belly", [((0, 0.01, 1.22), (0.31, 0.27, 0.28))])
    blobs += k.labelled("Chest", [((0, 0, 1.52), (0.63, 0.35, 0.32))])
    blobs += k.labelled("Back", [((0, 0.13, 1.78), (0.56, 0.36, 0.33))])
    blobs += k.labelled("Neck", k.chain((0, -0.06, 1.7), tuple(HEAD), 0.25, 0.215, 3))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.323, 0.255, 0.32)),
                                  ((0, -0.54, 1.698), (0.295, 0.192, 0.17)),
                                  ((0, -0.525, 1.935), (0.294, 0.194, 0.166))])
    for s in (1, -1):
        side = k.side(s)
        blobs += k.labelled("Chest", [((s*0.34, -0.2, 1.533), (0.36, 0.18, 0.165), (0, -24*s, 0))])
        blobs += k.labelled(f"{side} shoulder", [((0.65*s, 0, 1.65), (0.27, 0.24, 0.238))], "Shoulders")
        blobs += k.labelled(f"{side} arm", braid(s), "Arms")
        blobs += k.labelled(f"{side} arm", k.path_chain([(sx(p, s), 0.094) for p in ROOT_AXIS], 5), "Arms")
        blobs += k.labelled(f"{side} hand", [((1.027*s, -0.17, 0.749), (0.206, 0.18, 0.217))], "Hands")
        leg = [((0.248, 0.04, 0.983), 0.157), ((0.484, -0.065, 0.56), 0.15),
               ((0.442, 0.026, 0.335), 0.128), ((0.46, 0, 0.164), 0.17)]
        blobs += k.labelled(f"{side} leg", k.path_chain([(sx(p, s), r) for p, r in leg], 3), "Legs")
        blobs += k.labelled(f"{side} foot", [(tuple(sx(FOOT, s)), (0.216, 0.242, 0.13))], "Feet")
        for a, length in [(-61, 0.324), (8, 0.45), (63, 0.398), (132, 0.34), (203, 0.31)]:
            d = Vector((math.sin(math.radians(a)) * s, -math.cos(math.radians(a)), 0))
            start = sx(FOOT, s)
            path = [(start + d * 0.066 + Vector((0, 0, 0.06)), 0.119),
                    (start + d * 0.23, 0.084), (start + d * length - Vector((0, 0, 0.074)), 0.046)]
            blobs += k.labelled(f"{side} foot", k.path_chain(path, 3), "Feet")
    return blobs


def smile_z(x: float) -> float:
    u = x / SMILE_HALF
    return SMILE_Z + SMILE_RISE*u*u + SMILE_CURL*u**4 + SMILE_TILT*u


def brow_z(x: float) -> float:
    return 1.921 - 3.6*(abs(x) - 0.115)**2


def carve_head(body):
    """Round the trunk into the neck and carve both brows, nose and chin in the same skin."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    # Spend the extra resolution only on the face, leaving the shoulder and leg meshes intact.
    edges = [e for e in bm.edges if all(v.co.y < -0.574 and v.co.z > 1.47 for v in e.verts)]
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    for v in bm.verts:
        p = v.co
        weight = k.smoothstep(-0.32, -0.53, p.y) * k.smoothstep(1.405, 1.535, p.z)
        weight *= k.smoothstep(0.39, 0.329, abs(p.x))
        if not weight:
            continue
        delta = p - HEAD
        radius = sum(abs(a/r)**2.2 for a, r in zip(delta, (0.344, 0.313, 0.39)))**(1/2.2)
        v.co = p.lerp(HEAD + delta / radius, weight)
        x, y, z = v.co
        front = k.smoothstep(-0.54, -0.67, y)
        if not front:
            continue
        # Recess the eyes under sweeping ridges, leaving a small knot at the end of the bridge.
        socket = math.exp(-((abs(x)-EYE_X)/0.092)**2 - ((z-EYE_Z)/0.086)**2)
        brow = math.exp(-((abs(x)-0.15)/0.105)**4 - ((z-brow_z(x))/0.046)**2)
        nose = math.exp(-(x/0.044)**2 - ((z-1.748)/0.041)**2)
        bridge = math.exp(-(x/0.04)**2 - ((z-1.806)/0.098)**2)
        chin = math.exp(-(x/0.216)**6 - ((z-smile_z(x)+0.054)/0.065)**2)
        v.co.y -= front * (0.054*brow - 0.03*socket + 0.048*nose + 0.021*bridge + 0.023*chin)
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()


# ---- 2. paint --------------------------------------------------------------------------------
def build_canopy(mats: dict):
    """A second sculpt for the foliage. It overlaps the shoulders without welding to
    them, so neither arm pulls leaves inside out when it swings overhead."""
    blobs = [b for c, r in CROWNS for b in crown_blobs(Vector(c), r)]
    tree = k.soft_body("Foliage", k.labelled("Canopy", blobs), VOXEL, TRI_BUDGET_CROWNS, sole=False, relax=8)
    # Break up the silhouette in small, rounded scallops.
    for v in tree.data.vertices:
        x, y, z = v.co
        wave = math.sin(40*x + 20*y) * math.sin(34*z - 13*x) * math.cos(41*y + 15*z)
        v.co += v.normal * (0.024 * wave)
    tree.data.update()
    k.iron_folds(tree)
    k.paint_fields(tree, leaf_colour, lambda p, n: (1, 0, 0))
    leaves = build_leaves(tree, mats) + build_nest(tree, mats)
    for s in (-1, 1):
        top = Vector(CROWNS[5 if s < 0 else 6][0])
        fork = top + Vector((-0.052*s, -0.055, -0.252))
        leaves.append(timber(f"Trunk{s}", [fork + Vector((-0.16*s, 0.04, -0.39)), fork, top],
                             [0.127, 0.089, 0.064], mats, "Branches"))
        for j in (-1, 1):
            end = top + Vector((j*0.195, -0.085, -0.043))
            path = [fork - Vector((0, 0, 0.053)), fork + Vector((j*0.122, -0.05, 0.056)), end]
            leaves.append(timber(f"Fork{s}_{j}", path, [0.055, 0.047, 0.03], mats, "Branches", 1.1))
    return tree, leaves


def leaf_colour(co: Vector, n: Vector) -> tuple:
    leaf = Vector(CANOPY_DARK).lerp(Vector(CANOPY), k.smoothstep(-0.35, 0.45, n.z))
    return tuple(leaf.lerp(Vector(CANOPY_LIGHT), k.smoothstep(0.55, 1, n.z) * 0.77))


def face_mask(co: Vector) -> float:
    return k.smoothstep(-0.445, -0.61, co.y) * k.smoothstep(1.44, 1.57, co.z)


def base_colour(co: Vector, n: Vector) -> tuple:
    light = k.smoothstep(-0.56, 0.87, n.z)
    wood = BARK.lerp(BARK_TOP, light * 0.81)
    face = face_mask(co)
    if face:
        x, z = co.x, co.z
        # A warm ridge below the cut, with the grain curving around the eye hollows.
        rim = math.exp(-(x/0.225)**6 - ((z-smile_z(x)+0.024)/0.028)**2)
        hollow = math.exp(-((abs(x)-EYE_X)/0.101)**2 - ((z-EYE_Z)/0.097)**2)
        grain = math.sin(59*x + 2.3*math.sin(13*z + 5*x) + 3*hollow)
        tone = 0.98 + 0.12*grain + 0.52*rim - 0.78*hollow + 0.34*n.z
        wood = wood.lerp(FACE_WOOD * tone, face)
    return tuple(wood)


def masks(co: Vector, n: Vector) -> tuple:
    p = Vector((abs(co.x), co.y, co.z))
    patches = [((1.13, -0.267, 0.91), 0.126), ((0.835, -0.15, 1.421), 0.083),
               ((0.53, -0.071, 0.83), 0.117), ((0.54, -0.12, 0.28), 0.102),
               ((0.89, 0.152, 1.16), 0.121), ((0.335, 0.15, 0.78), 0.093),
               ((0.071, -0.588, 2.139), 0.115), ((0.126, -0.781, 1.952), 0.034),
               ((0.175, -0.753, 1.944), 0.028)]
    moss = max(k.smoothstep(1.55*r, 0.45*r, (p - Vector(c)).length) for c, r in patches)
    return 0, moss, face_mask(co)


def braid_grooves(sh: k.Shader, wood) -> None:
    """Dark, deep grooves between the arm's root strands, winding with them (braid()): the angle
    round the arm's middle line (ROOT_AXIS, followed by height) sets which strand a point is on; the
    -X arm is the mirror of the +X one (braid() mirrors its strands), so |x| serves both."""
    x, y, z = sh.math("ABSOLUTE", sh.comp(0)), sh.comp(1), sh.comp(2)

    def blend(lo, hi, f):  # lo where f is 0, hi where f is 1
        return sh.math("ADD", sh.math("MULTIPLY", hi, f), sh.math("MULTIPLY", lo, sh.math("SUBTRACT", 1.0, f)))

    def along(a: float, b: float, f):  # a + (b - a) * f
        return sh.math("ADD", a, sh.math("MULTIPLY", f, b - a))

    upper = sh.ramp(z, ROOT_AXIS[1][2] - 0.02, ROOT_AXIS[1][2] + 0.02)  # 1 above the elbow
    fu = sh.math("DIVIDE", sh.math("SUBTRACT", ROOT_AXIS[0][2], z), ROOT_AXIS[0][2] - ROOT_AXIS[1][2])  # 0..1 shoulder to elbow
    fl = sh.math("DIVIDE", sh.math("SUBTRACT", ROOT_AXIS[1][2], z), ROOT_AXIS[1][2] - ROOT_AXIS[2][2])  # 0..1 elbow to wrist
    t = blend(sh.math("ADD", 0.5, sh.math("MULTIPLY", fl, 0.5)), sh.math("MULTIPLY", fu, 0.5), upper)
    cx = blend(along(ROOT_AXIS[1][0], ROOT_AXIS[2][0], fl), along(ROOT_AXIS[0][0], ROOT_AXIS[1][0], fu), upper)
    cy = blend(along(ROOT_AXIS[1][1], ROOT_AXIS[2][1], fl), along(ROOT_AXIS[0][1], ROOT_AXIS[1][1], fu), upper)
    angle = sh.math("ARCTAN2", sh.math("SUBTRACT", y, cy), sh.math("SUBTRACT", x, cx))
    wave = sh.math("COSINE", sh.math("SUBTRACT", sh.math("MULTIPLY", angle, BRAID_STRANDS),
                                     sh.math("MULTIPLY", t, 2 * math.pi * BRAID_TURNS * BRAID_STRANDS)))
    on_arm = sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(x, 0.55, 0.62), sh.ramp(z, ROOT_AXIS[2][2] - 0.02, ROOT_AXIS[2][2] + 0.06)),
                     sh.ramp(z, ROOT_AXIS[0][2] + 0.05, ROOT_AXIS[0][2] - 0.1))
    between = sh.ramp(wave, -0.75, -0.25, 1.0, 0.0)  # wave is 1 on a strand's middle, -1 halfway to the next
    groove = sh.math("MULTIPLY", sh.math("MULTIPLY", between, on_arm), wood)  # where two strands meet
    sh.colour = sh.mix(sh.colour, BARK_DARK, sh.math("MULTIPLY", groove, 0.9))
    sh.add_height(groove, -0.004)


def carve_lines(sh: k.Shader, face) -> None:
    """Paint the cut edges on the continuous wood, with light catching their lower lips."""
    def arch(x, z, width, height, bend, colour, amount):
        mask = sh.oval((x, 0, z), (0, -1, 0), (height, width), turn=90, soft=0.48, bend=bend)
        sh.tint(sh.math("MULTIPLY", face, mask), colour, amount)

    for s in (-1, 1):
        arch(s*0.145, 1.891, 0.136, 0.027, 2.15, BARK_DARK, 0.92)
        arch(s*0.143, 1.926, 0.119, 0.036, 1.42, (0.193, 0.082, 0.022), 0.74)
        arch(s*EYE_X, EYE_Z-0.097, 0.091, 0.013, -3.8, BARK_DARK, 0.69)
    arch(0, 1.719, 0.048, 0.013, -1.42, BARK_DARK, 0.85)
    arch(0, 1.753, 0.043, 0.036, 0.15, (0.223, 0.101, 0.034), 0.67)

    # Trace the same curve as the raised chin, narrowing to a point in each cheek.
    u = sh.math("DIVIDE", sh.comp(0), SMILE_HALF)
    u2 = sh.math("MULTIPLY", u, u)
    rise = sh.math("MULTIPLY", u2, sh.math("ADD", SMILE_RISE, sh.math("MULTIPLY", SMILE_CURL, u2)))
    line = sh.math("ADD", sh.math("ADD", SMILE_Z, rise), sh.math("MULTIPLY", SMILE_TILT, u))
    # Let the edge wander slightly with the grain. A narrow amber bevel catches the light.
    ripple = sh.math("MULTIPLY", 0.0035, sh.math("SINE", sh.math("MULTIPLY", 10, u)))
    offset = sh.math("SUBTRACT", sh.comp(2), sh.math("ADD", line, ripple))
    ends = sh.math("MULTIPLY", face, sh.ramp(u2, 0.8, 1.14, 1, 0))
    bevel = sh.ramp(sh.math("ABSOLUTE", sh.math("ADD", offset, 0.013)), 0.003, 0.012, 1, 0)
    sh.tint(sh.math("MULTIPLY", ends, bevel), (0.285, 0.125, 0.035), 0.64)
    cut = sh.math("MULTIPLY", ends, sh.ramp(sh.math("ABSOLUTE", offset), 0.004, 0.012, 1, 0))
    sh.tint(cut, (0.003, 0.0006, 0.001))
    sh.add_height(cut, -0.003)


def shade(sh: k.Shader) -> None:
    leafy = sh.edge(0, 0.13)
    wood = sh.math("SUBTRACT", 1, leafy)
    face = sh.edge(2, 0.45)
    nk.bark(sh, sh.math("MULTIPLY", wood, sh.math("SUBTRACT", 1, sh.math("MULTIPLY", face, 0.59))),
            size=0.145, dark=0.62, depth=0.004, stretch=3.6)
    braid_grooves(sh, wood)
    sh.noise(wood, size=0.32, amount=0.09)
    carve_lines(sh, face)
    noise = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    sh.link(sh.scaled_pos(18), noise.inputs["Vector"])
    ragged = sh.math("ADD", sh.masks[1], sh.math("MULTIPLY", noise.outputs["Fac"], 0.92))
    moss = sh.math("MULTIPLY", wood, sh.ramp(ragged, 0.93, 0.99))
    sh.tint(moss, (0.068, 0.185, 0.003))
    nk.moss(sh, moss, size=0.065, light=MOSS_LIGHT, dark=MOSS_DARK, depth=0.001)
    # Thin yellow-green flecks break up the edges of the moss islands.
    sh.spots(moss, 0.074, 0.3, MOSS_LIGHT, amount=0.78)
    nk.moss(sh, leafy, size=0.127, light=CANOPY_LIGHT, dark=CANOPY_DARK, depth=0.0025)
    sh.spots(leafy, 0.115, 0.234, (0.18, 0.321, 0.01), amount=0.43, seed_scale=(1.1, 1, 1.56))


# ---- 3. hard parts ---------------------------------------------------------------------------
def timber(name, points, radii, mats, label, light=1.0, sides=10):
    """A bent ribbon of round wood. Carry the grain round the bend and shade the edges."""
    bm = nk.vine_tube(points, radii, sides)
    paint = {}
    for i, v in enumerate(bm.verts):
        h = (v.co - Vector(points[i // sides])).normalized()
        f = max(0, 0.35 + 0.52*h.z - 0.29*h.y)
        stripe = 0.44 if i % sides in (2, sides-2) else 1
        paint[v] = tuple(Vector((0.36, 0.222, 0.242)).lerp(Vector((0.91, 0.88, 0.74)), f) * (light * stripe))
    return k.part(name, bm, mats["M_Wood"], smooth=True, colours=paint, label=label)


def stump(name, base, tip, radius, mats, label):
    """A sawn branch with a dark bevel and two concentric growth rings on the cut."""
    axis = Vector(tip) - Vector(base)
    frame = k.frame_to(axis, Vector(base))
    bm, paint, rings = bmesh.new(), {}, []
    bark = (0.494, 0.355, 0.31)
    cut = (1, 1, 0.95)
    for h, r, colour in [(0, 1.19, bark), (0.65, 1, bark), (0.94, 0.93, bark),
                         (1, 0.83, (0.32, 0.15, 0.18)), (1.005, 0.76, cut), (1.012, 0.56, cut),
                         (1.015, 0.49, bark), (1.02, 0.39, cut), (1.03, 0.2, bark)]:
        row = []
        for i in range(14):
            a = math.tau*i/14
            width = radius * r * (1 + 0.048 * math.sin(3*a))
            v = bm.verts.new(frame @ Vector((width * math.cos(a), width * math.sin(a), h * axis.length)))
            row.append(v)
            paint[v] = tuple(Vector(colour) * (1.55 if h < 1 and i % 4 == 0 else 1))
        if rings:
            for i in range(len(row)):
                bm.faces.new((rings[-1][i-1], rings[-1][i], row[i], row[i-1]))
        rings.append(row)
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return k.part(name, bm, mats["M_Wood"], smooth=True, colours=paint, label=label)


def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        label = f"{k.side(s)} eye"
        # Nest a pale seed of light in a deeper green eye, shaded under the bark.
        centre, _ = k.surface(bvh, (s*EYE_X, HEAD.y, EYE_Z), (0, -1, 0))
        aim = Vector((0.32*s, -1, 0.025)).normalized()
        rot = k.frame_to(aim, Vector()).to_3x3()
        for name, material, offset, half, segments in [
                ("Socket", "M_Dark", (0, 0, 0.005), (0.089, 0.093, 0.023), (24, 8)),
                ("Eye", "M_Eye", (0, -0.002, 0.02), (0.069, 0.075, 0.018), (22, 8)),
                ("Light", "M_Glint", (-s*0.006, -0.015, 0.034), (0.042, 0.046, 0.01), (20, 6))]:
            pos = centre + rot @ Vector(offset)
            bm = k.ellipsoid(pos, Vector(half), segments, rot)
            # Ease down the outer corner of the lid under the brow.
            if name != "Light":
                for v in bm.verts:
                    v.co.z -= (0.12*s*(v.co.x-pos.x) + 0.012) * k.smoothstep(0, 0.07, v.co.z-pos.z)
            paint = None
            if name == "Eye":
                paint = {v: (k.smoothstep(0.057, -0.05, v.co.z-pos.z),)*3 for v in bm.verts}
            parts.append(k.part(f"{name}{s}", bm, mats[material], smooth=True, label=label, group="Eyes", colours=paint))

    return parts


def build_roots(mats, groups):
    """The thumb curls apart from the three heavy fingers. Knots face out from the knees."""
    for s, side in ((1, "L"), (-1, "R")):
        hand = []
        for i in range(3):
            x = 0.958 + 0.113*i
            z = 0.29 + 0.047*i
            path = [(x, -0.211, 0.732), (x+0.018, -0.281, 0.605), (x+0.035, -0.305, z+0.121),
                    (x+0.014, -0.318, z+0.059), (x-0.054, -0.31, z+0.014), (x-0.079, -0.28, z)]
            hand.append(timber(f"Finger{side}{i}", [sx(p, s) for p in path],
                               [0.082, 0.068, 0.054, 0.056, 0.049, 0.026], mats, "Fingers", 0.79))
        thumb = [(0.976, -0.18, 0.798), (0.871, -0.224, 0.723), (0.776, -0.25, 0.61),
                 (0.761, -0.249, 0.52), (0.784, -0.238, 0.476)]
        hand.append(timber(f"Thumb{side}", [sx(p, s) for p in thumb],
                           [0.09, 0.091, 0.077, 0.061, 0.037], mats, "Fingers", 0.79))
        groups["hand."+side] = hand
        groups.setdefault("shin."+side, []).append(stump(f"Knot{side}", sx((0.472, -0.12, 0.568), s),
                                                        sx((0.517, -0.264, 0.59), s), 0.111, mats, "Knots"))
        for j in range(2):
            z = 1.417 - j * 0.124
            path = [(0, -0.257, z+0.04), (0.169, -0.334, z), (0.348, -0.353, z+0.021),
                    (0.517, -0.275, z+0.101), (0.644, -0.164, z+0.237), (0.663, -0.018, z+0.31)]
            groups.setdefault("chest", []).append(timber(f"Rib{side}{j}", [sx(p, s) for p in path],
                                                        [0.064, 0.08, 0.086, 0.082, 0.066, 0.036],
                                                        mats, "Ribs", 0.92-j*0.12))
        waist = [(0, -0.228, 0.936), (0.12, -0.25, 0.962), (0.24, -0.196, 1.031),
                 (0.341, -0.103, 1.075), (0.372, 0.003, 1.065), (0.285, 0.112, 1.026)]
        groups.setdefault("hips", []).append(timber(f"Hip{side}", [sx(p, s) for p in waist],
                                                   [0.053, 0.064, 0.06, 0.052, 0.039, 0.02],
                                                   mats, "Waist", 0.87, sides=8))
        twig = [(1.115, -0.14, 0.967), (1.212, -0.122, 1.128), (1.255, -0.101, 1.317), (1.228, -0.125, 1.453)]
        groups.setdefault("forearm."+side, []).append(timber(f"Twig{side}", [sx(p, s) for p in twig],
                                                            [0.053, 0.039, 0.026, 0.008], mats, "Twigs"))
        shoot = [(sx((1.252, -0.104, 1.306), s), (s, 0, 0.48), (0, -1, 0), 0.119, 0.067, 0.18, 0.28),
                 (sx((1.236, -0.12, 1.414), s), (-s, -0.2, 1), (0, -1, 0), 0.096, 0.058, -0.23, 0.25)]
        groups["forearm."+side].append(nk.leaves(shoot, mats, "M_LeafLight", f"Sprout{side}", "Shoots", steps=3))


def build_nest(tree, mats):
    """Two small passengers nestled in the shoulder leaves, both riding the canopy."""
    bvh = k.body_bvh(tree)
    parts = []
    for s in (1, -1):
        perch, _ = k.surface(bvh, sx((0.597, -0.089, 1.96), s), (0.09*s, -0.63, 1))
        colour = "M_Blue" if s == 1 else "M_Russet"

        def round_part(name, offset, half, material, segments=(9, 5)):
            bm = k.ellipsoid(perch + sx(offset, s), Vector(half), segments)
            parts.append(k.part(name + str(s), bm, mats[material], smooth=True, label="Treetop friends"))

        round_part("Body", (0, 0, 0.028), (0.069, 0.052, 0.072), colour)
        round_part("Breast", (-0.023, -0.024, 0.028), (0.053, 0.043, 0.056), "M_Stalk")
        round_part("Head", (-0.036, -0.01, 0.103), (0.062, 0.056, 0.058), colour)
        for j in (-1, 1):
            round_part(f"Dot{j}", (-0.06 + 0.031*j, -0.049 - 0.013*j, 0.113),
                       (0.011, 0.01, 0.014), "M_Dark", (7, 4))
        if s == 1:
            bill = k.cone(perch + Vector((-0.06, -0.047, 0.09)), Vector((-0.8, -0.6, 0)), 0.051, 0.022)
            parts.append(k.part("Beak", bill, mats["M_Cap"], label="Treetop friends"))
            round_part("Wing", (0.034, -0.034, 0.042), (0.054, 0.027, 0.033), "M_Blue")
            tail = k.leaf(perch + Vector((0.036, 0, 0.027)), (1, 0.16, 0.52), (0, -1, 0), 0.124, 0.064, steps=3)
            parts.append(k.part("Tail", tail, mats["M_Blue"], smooth=True, label="Treetop friends"))
        else:
            for j in (-1, 1):
                round_part(f"Ear{j}", (-0.031 + 0.039*j, 0, 0.15), (0.024, 0.018, 0.036), colour, (7, 4))
            round_part("Nose", (-0.075, -0.054, 0.089), (0.014, 0.013, 0.009), "M_Dark", (6, 4))
            round_part("Tail", (0.067, 0.012, 0.078), (0.047, 0.044, 0.078), colour)
    return parts


def build_leaves(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    items, light = [], []
    for ci, (c, _) in enumerate(CROWNS):
        for i in range(5):
            a = math.tau * i/5 + 0.86*ci
            d = Vector((math.cos(a), math.sin(a), -0.19 + 0.33 * (i % 2))).normalized()
            p, _ = k.surface(bvh, c, d)
            if p.z < 1.77 or (p.y < -0.26 and abs(p.x) < 0.395):
                continue
            item = (p - d*0.042, d, Vector((0, 0, 1)), 0.143, 0.103, -0.36, 0.32)
            (items if i%2 else light).append(item)
    return [nk.leaves(items, mats, "M_Leaf", "CrownLeaves", "Canopy leaves", thickness=0.008, steps=3),
            nk.leaves(light, mats, "M_LeafLight", "CrownLeavesLight", "Canopy leaves", thickness=0.008, steps=3)]


MUSHROOMS = [  # bone, centre, direction, height, mint or honey
    ("forearm.R", (-1, -0.117, 0.965), (-0.94, -0.71, 0), 0.166, True),
    ("forearm.L", (1, -0.121, 0.973), (0.91, -0.88, 0), 0.139, False),
    ("forearm.L", (1, -0.121, 0.885), (1, -0.23, 0), 0.102, False),
    ("shin.L", (0.455, 0, 0.286), (1, -0.48, 0), 0.111, False),
    ("shin.R", (-0.451, 0, 0.352), (1, -0.47, 0), 0.125, True),
]


def build_mushrooms(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    out: dict = {}
    for i, (bone, inside, d, h, glow) in enumerate(MUSHROOMS):
        p, nrm = k.surface(bvh, inside, d)
        up = (Vector(d) * 0.54 + Vector((0, 0, 1))).normalized()
        out.setdefault(bone, []).extend(nk.mushroom(p - nrm * 0.01, up, h, mats, "M_GlowCap" if glow else "M_Cap", "M_Stalk",
                                                    f"Mushroom{i}", "Mushrooms", "Mushrooms"))
    return out


def relax_shoulders(body):
    """Even out long, thin triangles where the shoulder twists."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    verts = [v for v in bm.verts if 0.35 < abs(v.co.x) < 0.88 and 1.28 < v.co.z < 1.76]
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=verts, factor=0.57, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()


def skin_shoulders(body):
    """The shoulders pivot high in the canopy. Blend across their width so the
    armpits don't fold around the chest as the arms swing up through 120 degrees."""
    for v in body.data.vertices:
        x, y, z = v.co
        side = "L" if x > 0 else "R"
        x = abs(x)
        if z < 0.92:
            continue
        # Project onto the axis of the overhead swing.
        arm = k.smoothstep(0.29, 0.78, x - 0.13*y + 0.075*(z-1.6))
        arm *= k.smoothstep(0.94, 1.29, z) if x < 0.64 else 1
        arm *= k.smoothstep(-0.54, -0.34, y)
        elbow = k.smoothstep(1.45, 1.12, z) * k.smoothstep(0.68, 0.81, x)
        wrist = k.smoothstep(0.98, 0.78, z)
        if z < 1.26 and x >= 0.68:
            arm = 1
        # Return the old arm influence to the trunk before applying the new blend.
        weights = {}
        for g in v.groups:
            name = body.vertex_groups[g.group].name
            if "arm." not in name and not name.startswith("hand."):
                weights[name] = g.weight
            g.weight = 0
        weights["chest"] = weights.get("chest", 0) + max(0, 1 - sum(weights.values()))
        total = sum(weights.values())
        weights = {name: w * (1-arm) / total for name, w in weights.items() if w > 0}
        weights["upperarm." + side] = arm * (1-elbow)
        weights["forearm." + side] = arm * elbow * (1-wrist)
        weights["hand." + side] = arm * elbow * wrist
        for name, w in weights.items():
            if w > 0:
                body.vertex_groups[name].add([v.index], w, "REPLACE")


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.05, 1.0), (0, 0.02, 1.3), (0, 0.0, 1.62), (0, -0.14, 1.88), (0, -0.32, 2.0), (0, -0.4, 2.44)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG)
GROUND = 0.08
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 105


def idle_pose(t: float) -> tuple:
    """A slow sway like a tree in the wind, the canopy (on the chest) a beat late, the long arms
    hanging and swinging."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.0 * math.sin(w), 0),
        "spine": (1.0 * b, 1.2 * math.sin(w - 0.4), 0),
        "chest": (-1.2 * b, 1.8 * math.sin(w - 0.9), 1.0 * math.sin(w - 0.5)),
        "neck": (1.5 * math.sin(w + 0.7), 0, 2.0 * math.sin(w - 0.2)),
        "head": (-1.5 * math.sin(w + 1.1), 2.0 * math.sin(w + 0.2), 3.0 * math.sin(w - 0.8)),
        "upperarm.L": (4 * math.sin(w - 1.2), 0, 2 * math.sin(w - 1.0)), "upperarm.R": (-4 * math.sin(w - 1.3), 0, -2 * math.sin(w - 1.1)),
        "forearm.L": (-4 * math.sin(w - 1.8), 0, 0), "forearm.R": (4 * math.sin(w - 1.9), 0, 0),
    }
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"chest": 1.0 + 0.01 * b}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # both arms rise, then smash down together in front, the body bowing after them
    (0, {}, {}, {}),
    (16, {"hips": (-3, 0, 0), "spine": (-5, 0, 0), "chest": (-8, 0, 0), "neck": (5, 0, 0), "head": (6, 0, 0),
          "upperarm.L": (-120, 0, -15), "upperarm.R": (-120, 0, 15), "forearm.L": (-30, 0, 0), "forearm.R": (-30, 0, 0)},
     {"hips": (0, 0.03, -0.02)}, {}),
    (23, {"hips": (6, 0, 0), "spine": (8, 0, 0), "chest": (14, 0, 0), "neck": (-6, 0, 0), "head": (-8, 0, 0),
          "upperarm.L": (-45, 0, -12), "upperarm.R": (-45, 0, 12), "forearm.L": (-25, 0, 0), "forearm.R": (-25, 0, 0)},
     {"hips": (0, -0.04, -0.07)}, {}),
    (27, {"hips": (8, 0, 0), "spine": (10, 0, 0), "chest": (16, 0, 0), "neck": (-8, 0, 0), "head": (-5, 0, 0),
          "upperarm.L": (-38, 0, -10), "upperarm.R": (-38, 0, 10), "forearm.L": (-20, 0, 0), "forearm.R": (-20, 0, 0)},
     {"hips": (0, -0.045, -0.08)}, {"chest": 1.02}),
    (37, {"hips": (3, 0, 0), "spine": (4, 0, 0), "chest": (5, 0, 0), "upperarm.L": (-12, 0, -4), "upperarm.R": (-12, 0, 4)},
     {"hips": (0, -0.015, -0.03)}, {}),
    (46, {"chest": (-1.5, 0, 0), "head": (2, 0, 0), "upperarm.L": (3, 0, 0), "upperarm.R": (3, 0, 0)}, {"hips": (0, 0, 0.004)}, {}),
    (54, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 30
HIT_KEYS = [
    (0, {}, {}, {}),
    (5, {"hips": (-3, 0, 0), "spine": (-5, 0, 3), "chest": (-7, 0, 5), "neck": (-6, 0, 4), "head": (-8, 0, -6),
         "upperarm.L": (8, 0, 10), "upperarm.R": (8, 0, -10)},
     {"hips": (0, 0.035, -0.03)}, {}),
    (13, {"hips": (-2, 0, 0), "spine": (-3, 0, 1), "chest": (-3, 0, 2), "head": (-3, 0, -2)}, {"hips": (0, 0.025, -0.02)}, {}),
    (21, {"chest": (1.5, 0, 0), "head": (1.5, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (30, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 42


def walk_pose(t: float) -> tuple:
    """A slow, ground-shaking stride, the long arms swinging, the canopy rocking."""
    rot, loc, scale = k.biped_walk(t, swing=0, fold=0, bob=0.018, sink=0.035, arm_swing=14, sway=0.045)
    w = 2 * math.pi * t
    rot["spine"] = (rot["spine"][0] + 2, 3 * math.sin(w), rot["spine"][2])
    rot["neck"] = (2 * math.cos(2 * w - 1.0), 0, 0)
    rot["forearm.L"] = (-6 * math.sin(w - 0.6), 0, 0)
    rot["forearm.R"] = (6 * math.sin(w - 0.6), 0, 0)
    # Point both knees forward before solving for the feet.
    rot["thigh.L"] = rot["thigh.R"] = (-18, 0, 0)
    return rot, loc, scale


def step_out(rig) -> None:
    """The shoulders and hips still follow the original walk. A planted foot travels straight back
    at constant speed, then lifts clear for the whole forward swing."""
    active = rig.animation_data.action
    rig.animation_data.action = bpy.data.actions["walk"]
    bones = rig.pose.bones
    for frame in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(frame)
        for upper, lower, name in LEGS:
            first = name == "foot.L"
            phase = (2 * frame / WALK_FRAMES + (0.5 if first else 1.5)) % 2
            swing = phase < 1
            forward = 2 * k.smoothstep(0, 1, phase) - 1 if swing else 3 - 2 * phase
            lift = 0.107 * math.sin(math.pi * phase) ** 2 if swing else 0.0
            foot = bones[name]
            target = foot.bone.head_local + Vector((0, -0.161 * forward, lift))
            miss = k._reach(bones[upper], bones[lower], foot, target, foot.bone.matrix_local.to_quaternion())
            if miss > k.REACH_TOLERANCE:
                raise RuntimeError(f"walk: {name} out of reach by {miss:.3f} m at frame {frame}")
        k.key_all(rig, frame)
    # The kit shades hard parts against the body in its starting pose.
    rig.animation_data.action = active
    bpy.context.scene.frame_set(0)


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    step_out(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Grovecolossus", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.iron_folds(body)
    relax_shoulders(body)
    carve_head(body)
    k.paint_fields(body, base_colour, masks)
    face = build_face(body, mats)
    tree, leaves = build_canopy(mats)
    parts = build_mushrooms(body, mats)
    build_roots(mats, parts)
    rig = k.build_rig("Grovecolossus", SPECS)
    k.skin_body(body, rig)
    # Anchor the rib cage and carved face before blending in the arms.
    nk.pin_region(body, lambda p: k.smoothstep(1.09, 1.38, p.z) * k.smoothstep(0.83, 0.48, abs(p.x)), "chest")
    nk.pin_region(body, lambda p: k.smoothstep(-0.38, -0.548, p.y) * k.smoothstep(1.37, 1.51, p.z), "head")
    skin_shoulders(body)
    # Bake a single atlas after the two overlapping sculpts have their own weights.
    k.ride(tree, {"chest": 1})
    k.join_all(body, [tree])
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.85, ao=0.48, top=0.06, rich=0.38)
    parts["chest"] += leaves
    parts["head"] = face
    k.attach_parts(body, parts)
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, [p for ps in parts.values() for p in ps])


main()
