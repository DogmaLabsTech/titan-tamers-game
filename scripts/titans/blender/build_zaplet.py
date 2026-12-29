"""Builds Zaplet (the cheeky spark ball, a one-stage storm titan) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_zaplet.py -- \
      --out assets/titans/zaplet.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the storm parts in storm_kit.py; the recipe is docs/titan-bar.md.

From the card: a glowing orange ball with pale gold spots and a blue-edged crest sweeping
back in sharp points. Dark hooked brows, shiny blue eyes, a crooked grin, orange feet with
blue soles and a fork of gold lightning. About 0.73 m tall, floating. Front faces -Y.

A bouncy floater: its weight shows in the squash. `idle` (3 s: bobbing, the crest flickering),
`attack` (1.6 s: it winds back, squashing, then springs forward in a dash, stretching, and
bounces back), `hit` (0.8 s) and `walk` (1 s: two hops forward on the spot, squash at each).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import storm_kit as st  # noqa: E402

TITAN_ID = "zaplet"
PALETTE = {  # linear colour, roughness, metallic, emission
    "M_Iris": ((0.008, 0.085, 0.32), 0.7, 0.0, 0.0),
    "M_Pupil": ((0.047, 0.009, 0.119), 0.7, 0.0, 0.0),
    "M_Dark": ((0.003, 0.0005, 0.012), 0.85, 0.0, 0.0),
    k.EYE_MATERIAL: ((1.0, 1.0, 1.0), 0.85, 0.0, 0.0),
    k.FLAME_MATERIAL: ((1.0, 1.0, 1.0), 0.78, 0.0, 0.0),
    "M_Paint": ((1.0, 1.0, 1.0), 0.85, 0.0, 0.0),
    "M_Bolt": ((0.68, 0.093, 0.0), 0.72, 0.0, 0.71),
    "M_BoltCore": ((1.0, 0.73, 0.076), 0.68, 0.0, 1.18),
}
CENTRE = Vector((0.0, 0.0, 0.34))
FLOAT = 0.07
TRI_BUDGET_BODY = 11700
RELAX = 14
ORANGE = Vector((0.57, 0.046, 0.0))
GOLD = Vector((0.74, 0.231, 0.0))
CORAL = Vector((0.42, 0.01, 0.0))
INDIGO = Vector((0.008, 0.018, 0.125))
BLUE = Vector((0.008, 0.105, 0.54))
CYAN = Vector((0.025, 0.56, 0.95))


# ---- 1. the soft body ------------------------------------------------------------------------
def sweep(z: float) -> Vector:
    """Bend the tips after raising the crown so the skin doesn't fold over at its roots."""
    t = max(0, (z - 0.54) / 0.25)
    return Vector((0.096 * t * t, 0.146 * t ** 1.55, 0))


def sculpt():
    """Raise three points out of the forehead while the mesh is still dense."""
    blobs = k.labelled("Body", [(tuple(CENTRE), (0.284, 0.269, 0.271))])
    body = k.soft_body("Zaplet", blobs, 0.004, 110000, sole=False, relax=RELAX)
    for v in body.data.vertices:
        x, y, z = v.co
        if z < CENTRE.z:
            continue
        rise = 0
        for cx, cy, w, d, h in [(-0.019, -0.019, 0.172, 0.205, 0.181),
                                (-0.182, 0.026, 0.102, 0.159, 0.151),
                                (0.189, 0.036, 0.111, 0.163, 0.142)]:
            r = math.hypot((x - cx) / w, (y - cy) / d)
            rise = max(rise, h * max(0, 1 - r) ** 1.22)
        v.co.z += rise
        v.co += sweep(v.co.z)
    body.data.update()
    k.decimate(body, TRI_BUDGET_BODY)
    return body


def skin_crest(body):
    """Let the crown rock on its old bone, fading the motion out above the brows."""
    crest = body.vertex_groups.new(name="crest")
    for v in body.data.vertices:
        weight = k.smoothstep(0.49, 0.706, v.co.z)
        if weight:
            body.vertex_groups["ball"].add([v.index], 1 - weight, "REPLACE")
            crest.add([v.index], weight, "REPLACE")


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    """Light gathers between the eyes and falls away to vermilion round the sides."""
    front = k.smoothstep(0.03, -0.256, co.y)
    light = front ** 1.6 * k.smoothstep(0.196, 0.012, abs(co.z - 0.375))
    orange = CORAL.lerp(ORANGE, k.smoothstep(0.139, 0.39, co.z) * (0.25 + 0.75 * front))
    crown = k.smoothstep(0.48, 0.72, co.z)
    return tuple(orange.lerp(GOLD, max(light, 0.19 * crown)))


def masks(co: Vector, n: Vector) -> tuple:
    """The blue underside sweeps up behind the feet in points, like the crest."""
    x, y, z = co
    flank = k.smoothstep(-0.18, 0.22, y)
    wave = math.asin(math.sin(24 * z - 13 * y + 5 * abs(x)))
    cold = 0.118 + 0.29 * flank + 0.068 * wave * flank
    # Follow the three peaks with a bright band on the leading edge of the blue.
    x, y, z = co - sweep(z)
    edge = y + 0.087 - 0.045 * k.smoothstep(0.07, 0.16, abs(x))
    crest = k.smoothstep(-0.07, 0.07, edge) * k.smoothstep(0.375, 0.535, z)
    return (k.smoothstep(cold + 0.06, cold - 0.06, z), k.smoothstep(0.125, 0.34, z), crest)


def shade(sh: k.Shader) -> None:
    sh.tint(sh.masks[0], (0.20, 0.018, 0.054), 0.64)
    sh.region(0, tuple(BLUE), width=0.16)
    sh.tint(sh.math("MULTIPLY", sh.edge(0), sh.math("SUBTRACT", 1, sh.masks[1])), tuple(INDIGO))
    sh.region(2, (0.0, 0.245, 0.61), width=0.09)
    trailing = sh.ramp(sh.masks[2], 0.632, 0.724)
    sh.tint(trailing, (0.002, 0.045, 0.25))
    rim = sh.math("SUBTRACT", sh.edge(2), trailing)
    sh.add_glow(rim, (0.0, 0.31, 0.83))
    sh.noise(1.0, size=0.13, amount=0.075)
    sh.noise(1.0, size=0.043, amount=0.045, depth=0.00032)
    # Paired cheek lights and slanting flecks on the forehead. Keep the eye sockets clear.
    for x, z, w, h, turn in [
        (-0.168, 0.266, 0.034, 0.014, -14), (0.168, 0.266, 0.034, 0.014, 14),
        (-0.179, 0.533, 0.012, 0.023, -32), (-0.151, 0.562, 0.007, 0.011, -32),
        (-0.042, 0.614, 0.018, 0.034, -37), (-0.003, 0.657, 0.009, 0.011, -35), (0.016, 0.449, 0.015, 0.031, -44),
        (0.095, 0.515, 0.008, 0.014, -46), (0.171, 0.566, 0.013, 0.023, -48),
    ]:
        shine = sh.oval((x, 0, z), (0, -1, 0), (w, h), turn=turn, soft=0.24)
        sh.tint(shine, (0.97, 0.465, 0.022))
        sh.add_glow(shine, (0.98, 0.49, 0.028))
    for s in (-1, 1):
        for y, z, w, h in [(-0.05, 0.224, 0.021, 0.009), (0.01, 0.256, 0.013, 0.007),
                           (0.036, 0.408, 0.027, 0.012), (0.086, 0.445, 0.012, 0.006)]:
            mark = sh.oval((0, y, z), (s, 0, 0), (w, h), turn=38 * s)
            sh.tint(mark, (0.84, 0.175, 0.003))
    heart = sh.oval((0, 0, 0.36), (0, -1, 0), (0.259, 0.224), soft=0.94)
    sh.add_glow(heart, (0.56, 0.131, 0.0))


# ---- 3. hard parts ---------------------------------------------------------------------------
def grin(bvh, mat):
    """A crooked crescent. Curve a single strip of tooth enamel up into the higher corner,
    with an ink rim and a short blue shadow separating the upper and lower teeth."""
    bm = bmesh.new()
    colours = {}
    ink = PALETTE["M_Dark"][0]
    white, shade = (0.96, 0.95, 0.99), (0.27, 0.36, 0.63)

    def point(x, z, lift, colour):
        p, _ = k.surface(bvh, (x, 0, z), (0, -1, 0))
        v = bm.verts.new(p - Vector((0, lift, 0)))
        colours[v] = colour
        return v

    strips = []
    for i in range(37):
        u = (i - 18) / 18
        x = 0.008 + 0.079 * u
        arch = 0.231 + 0.026 * u * u + 0.012 * u
        depth = 0.045 * (1 - u * u) ** 0.66 * (1 + 0.45 * u)
        bottom, top = arch - depth - 0.004, arch + 0.005
        rim = min(0.32, 0.009 / (top - bottom))
        split = ink if u > 0.35 else shade if u > 0.0 else white
        rows = [(0, ink), (rim, ink), (rim + 0.04, shade), (0.42, white),
                (0.46, split), (0.52, split), (0.55, white), (0.96 - rim, white), (1 - rim, ink), (1, ink)]
        strip = [point(x, bottom + f * (top - bottom), 0.0055, c if depth > 0.016 else ink) for f, c in rows]
        strips.append(strip + [point(x, top, -0.008, ink), point(x, bottom, -0.008, ink)])
    for a, b in zip(strips, strips[1:]):
        for i in range(len(a)):
            bm.faces.new((a[i - 1], a[i], b[i], b[i - 1]))
    # Fan each end from its recessed corner. Three points in a row along
    # the enamel can be collinear when they land on the same skin face.
    for end in (strips[0], strips[-1]):
        for a, b in zip(end[:-2], end[1:-1]):
            bm.faces.new((end[-1], a, b))
    return k.part("Smile", bm, mat, smooth=True, colours=colours, label="Mouth", facing=Vector((0, -1, 0)))


def stroke(bvh, name, points, mat, label):
    """A tapered brush stroke laid on the ball."""
    centres = []
    for x, z, radius in points:
        p, _ = k.surface(bvh, (x, 0, z), (0, -1, 0))
        centres.append(p - Vector((0, 0.003, 0)))
    mesh = k.tube(centres, [r for x, z, r in points], 9)
    return k.part(name, mesh, mat, smooth=True, label=label, facing=Vector((0, -1, 0)))


def build_face(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    ink = mats["M_Dark"]
    out = {"grin": [grin(bvh, mats["M_Paint"]),
                    stroke(bvh, "Dimple", [(0.062, 0.273, 0.001), (0.075, 0.274, 0.006),
                                           (0.087, 0.268, 0.007), (0.100, 0.257, 0.001)], ink, "Mouth")]}
    for s in (1, -1):
        aim = (0.50 * s, -1, 0.099)
        eyes = k.cartoon_eye(bvh, CENTRE, aim, mats, s, size=(0.076, 0.069), lid_width=0.012,
                             slant=17, white=(0.82, 0.91, 1.0), iris_share=(0.784, 0.89), look=(0.046, 0.071))
        # A shallower dome keeps the gaze forward in profile. Scale the paired glints with it.
        loc, normal = k.surface(bvh, CENTRE, aim)
        for piece in eyes:
            for v in piece.data.vertices:
                offset = (v.co - loc).dot(normal)
                if offset > 0:
                    v.co -= normal * (0.39 * offset)
        # Dark under the lash, with a pool of cyan only in the lower third of the iris.
        eye = eyes[0].data
        paint = eye.color_attributes[k.PART_PAINT].data
        for v in eye.vertices:
            colour = Vector(paint[v.index].color[:3])
            if colour.x < 0.15 and colour.y > 0.023:
                low = k.smoothstep(0.364, 0.313, v.co.z)
                paint[v.index].color = (*Vector((0.05, 0.013, 0.129)).lerp(CYAN, low * min(1, colour.z * 2)), 1)
        brow = [(0.043, 0.429, 0.001), (0.046, 0.411, 0.009), (0.061, 0.404, 0.012),
                (0.080, 0.414, 0.014), (0.11, 0.43, 0.016), (0.14, 0.445, 0.014),
                (0.166, 0.451, 0.009), (0.193, 0.449, 0.001)]
        eyes.append(stroke(bvh, f"Brow{s}", [(s * x, z, r) for x, z, r in brow], ink, "Brows"))
        out["eye.L" if s > 0 else "eye.R"] = eyes
    return out


def feet(mats: dict) -> list:
    """Short swept feet. Their orange tops catch the light above a dark blue sole."""
    parts = []
    for s in (1, -1):
        centre = Vector((s * 0.154, -0.116, 0.145))
        rot = Matrix.Rotation(-0.38 * s, 3, "Z") @ Matrix.Rotation(0.64, 3, "X")
        foot = k.ellipsoid(centre, Vector((0.058, 0.113, 0.060)), (28, 16), rot)
        colours = {}
        for v in foot.verts:
            x, y, z = rot.transposed() @ (v.co - centre)
            top = k.smoothstep(-0.015, 0.03, z)
            light = k.smoothstep(0.0, 0.055, z)
            c = INDIGO.lerp(BLUE, k.smoothstep(-0.05, -0.012, z))
            c = c.lerp(Vector((0.85, 0.085, 0.008)).lerp(Vector((0.93, 0.197, 0.005)), light), top)
            glint = ((x + 0.009) / 0.014) ** 2 + ((y + 0.062) / 0.022) ** 2
            c = c.lerp(Vector((1, 0.82, 0.25)), light * k.smoothstep(1.45, 0.22, glint))
            colours[v] = tuple(c)
        parts.append(k.part(f"Foot{s}", foot, mats["M_Paint"], smooth=True, colours=colours,
                            label=f"{k.side(s)} foot", group="Feet"))
    return parts


def flame(name, root, bend, tip, width, depth, tilt, mat):
    """Blue flames streaming back, each with a lighter streak up its spine."""
    root, bend, tip = Vector(root), Vector(bend), Vector(tip)
    bm = bmesh.new()
    colours, uvs = {}, {}
    rings = []
    across = Vector((1, 0, 0))
    front = Vector((0, -math.cos(tilt), math.sin(tilt)))
    for i in range(14):
        t = i / 14
        centre = root.lerp(bend, t).lerp(bend.lerp(tip, t), t)
        r = (1 - t) ** 0.93 * (1 + 0.42 * math.sin(math.pi * t))
        ring = []
        for j in range(20):
            a = 2 * math.pi * j / 20
            x, y = math.cos(a), math.sin(a)
            v = bm.verts.new(centre + (across * (width * x) + front * (depth * y)) * r)
            streak = k.smoothstep(0.24, 0.92, abs(y))
            edge = Vector((0.041, 0.218, 0.625)).lerp(Vector((0.15, 0.75, 1.0)),
                                                    k.smoothstep(0.34, 1.0, t + 0.19 * streak))
            shine = k.smoothstep(0.87, 1, y) * k.smoothstep(0.16, 0.03, abs(t - 0.55))
            colours[v] = tuple(edge.lerp(Vector((0.54, 0.97, 1)), shine))
            uvs[v] = (j / 20, 0.78 * t)
            ring.append(v)
        rings.append(ring)
    point = bm.verts.new(tip)
    colours[point], uvs[point] = (0.36, 0.94, 1.0), (0.5, 0.78)
    for j in range(20):
        for a, b in zip(rings, rings[1:]):
            bm.faces.new((a[j - 1], a[j], b[j], b[j - 1]))
        bm.faces.new((rings[-1][j - 1], rings[-1][j], point))
    bm.faces.new(rings[0][::-1])
    return k.part(name, bm, mat, smooth=True, colours=colours, uvs=uvs, label="Crest")


def build_crest(mats: dict) -> dict:
    out = {"crest": [], "crest.2": []}
    # Root, bend, tip, half width and depth, sweep of the section back over the ball.
    rows = [
        ((0.01, 0.11, 0.466), (0.039, 0.236, 0.617), (0.126, 0.331, 0.68), 0.171, 0.135, 0.92),
        ((-0.13, 0.106, 0.396), (-0.174, 0.24, 0.483), (-0.291, 0.31, 0.55), 0.119, 0.118, 1.06),
        ((0.134, 0.106, 0.371), (0.179, 0.24, 0.465), (0.29, 0.329, 0.553), 0.118, 0.117, 1.06),
        ((0, 0.156, 0.285), (-0.012, 0.295, 0.337), (-0.069, 0.449, 0.434), 0.184, 0.146, 1.40),
    ]
    for i, row in enumerate(rows):
        out["crest" if i == 0 else "crest.2"].append(flame(f"Crest{i}", *row, mats[k.FLAME_MATERIAL]))
    return out


def build_trail(mats: dict) -> dict:
    """One bright fork with two thinner branches fanning out behind it."""
    out = {}
    # Each path is a row of (out, up, width). Use the storm kit's mitred ribbons
    # with uneven lengths and a sudden flare in the middle of the main bolt.
    paths = [
        ("trail", 0.077, [(0.184, 0.305, 0.023), (0.264, 0.373, 0.036), (0.299, 0.366, 0.038),
                          (0.355, 0.473, 0.050), (0.421, 0.467, 0.041), (0.462, 0.573, 0.021),
                          (0.557, 0.644, 0.001)]),
        ("trail.2", 0.10, [(0.171, 0.403, 0.021), (0.29, 0.471, 0.018), (0.284, 0.54, 0.016),
                           (0.334, 0.586, 0.014), (0.366, 0.574, 0.013), (0.388, 0.639, 0.011),
                           (0.435, 0.664, 0.001)]),
        ("trail.3", 0.089, [(0.182, 0.222, 0.017), (0.26, 0.265, 0.022), (0.309, 0.269, 0.019),
                            (0.326, 0.332, 0.02), (0.36, 0.34, 0.014), (0.412, 0.406, 0.001)]),
    ]
    for bone, y, path in paths:
        points = [Vector((x, y + (x - path[0][0]) * 0.63, z)) for x, z, _ in path]
        widths = [w for _, _, w in path]
        normal = Vector((0.63, -1, 0)).normalized()
        thick = 0.012 if bone == "trail" else 0.007
        outside = st._ribbon(points, widths, normal, thick)
        points[0] = points[0].lerp(points[1], 0.18)
        points[-1] = points[-2].lerp(points[-1], 0.60)
        core = st._ribbon(points, [w * 0.44 for w in widths], normal, thick * 1.54)
        out[bone] = [k.part(bone, outside, mats["M_Bolt"], label="Trail"),
                     k.part(bone + "Core", core, mats["M_BoltCore"], label="Trail")]
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    return [
        ("root", (0, 0, 0), (0, 0.25, 0), None),
        ("ball", (0, 0, 0.1), tuple(CENTRE), "root"),  # not "body": attach_parts reads that name as nearest weights
        ("crest", (0, 0.05, 0.5), (0, 0.25, 0.7), "ball"),
        ("crest.2", (0, 0.14, 0.5), (0, 0.32, 0.56), "crest"),
        ("trail", (0.18, 0.12, 0.32), (0.45, 0.35, 0.4), "ball"),
        ("trail.2", (0.17, 0.12, 0.42), (0.37, 0.26, 0.57), "ball"),
        ("trail.3", (0.18, 0.1, 0.22), (0.38, 0.24, 0.18), "ball"),
        # the face's bones turn about the ball's centre, so the eyes and grin slide over the skin
        ("eye.L", tuple(CENTRE), tuple(CENTRE + Vector((0.3, -1.0, 0.08)).normalized() * 0.2), "ball"),
        ("eye.R", tuple(CENTRE), tuple(CENTRE + Vector((-0.3, -1.0, 0.08)).normalized() * 0.2), "ball"),
        ("grin", tuple(CENTRE), tuple(CENTRE + Vector((0.06, -1.0, -0.33)).normalized() * 0.2), "ball"),
    ]


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    lift, size = k.float_bob(t, FLOAT, bob=0.035, squash=0.03)
    rot = {"ball": (3 * math.sin(w + 0.5), 0, 5 * math.sin(w)),
           "crest": (6 * math.sin(2 * w - 0.7), 5 * math.sin(3 * w), 0),
           "crest.2": (5 * math.sin(2 * w - 1.5), 4 * math.sin(3 * w - 0.8), 0),
           "trail": (0, 0, 8 * math.sin(3 * w)),
           "trail.2": (0, 0, 10 * math.sin(3 * w + 1.9)),
           "trail.3": (0, 0, 9 * math.sin(3 * w + 3.8))}
    glance = 2.5 * math.sin(w + 1.2)  # the eyes look about, the grin a little after
    rot.update({"eye.L": (0, 0, glance), "eye.R": (0, 0, glance), "grin": (0, 0, 1.2 * math.sin(w + 0.6))})
    return rot, {"ball": (0, 0, lift)}, {"ball": size}


ATTACK_FRAMES = 48
ATTACK_KEYS = [
    (0, {}, {"ball": (0, 0, FLOAT)}, {}),
    (11, {"ball": (-12, 0, 0), "crest": (-10, 0, 0), "trail": (0, 0, -10)}, {"ball": (0, 0.08, FLOAT - 0.02)}, {"ball": 0.86}),
    (16, {"ball": (14, 0, 0), "crest": (22, 0, 0), "crest.2": (8, 0, 0), "trail": (0, 0, 18), "trail.2": (0, 0, 22), "trail.3": (0, 0, 14)}, {"ball": (0, -0.2, FLOAT + 0.06)}, {"ball": 1.12}),
    (20, {"ball": (10, 0, 0), "crest": (18, 0, 0), "crest.2": (14, 0, 0), "trail": (0, 0, 14), "trail.2": (0, 0, 18), "trail.3": (0, 0, 10)}, {"ball": (0, -0.26, FLOAT + 0.03)}, {"ball": 1.06}),
    (25, {"ball": (-4, 0, 0), "crest": (-8, 0, 0), "crest.2": (4, 0, 0)}, {"ball": (0, -0.2, FLOAT)}, {"ball": 0.92}),
    (34, {"ball": (2, 0, 0), "crest": (4, 0, 0)}, {"ball": (0, -0.05, FLOAT + 0.02)}, {"ball": 1.02}),
    (48, {}, {"ball": (0, 0, FLOAT)}, {}),
]

HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {"ball": (0, 0, FLOAT)}, {}),
    (3, {"ball": (-16, 0, 8), "crest": (-18, 0, 0), "crest.2": (-8, 0, 0), "trail": (0, 0, -14), "trail.2": (0, 0, -18)}, {"ball": (0, 0.12, FLOAT)}, {"ball": 0.86}),
    (9, {"ball": (-5, 0, -3), "crest": (10, 0, 0), "crest.2": (8, 0, 0)}, {"ball": (0, 0.12, FLOAT + 0.02)}, {"ball": 1.06}),
    (15, {"ball": (2, 0, 1), "crest": (-3, 0, 0)}, {"ball": (0, 0.04, FLOAT)}, {"ball": 0.98}),
    (24, {}, {"ball": (0, 0, FLOAT)}, {}),
]

WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """Two hops a loop: up stretched, down squashed (never touching: its lowest point stays up)."""
    w = 2 * math.pi * t
    hop = abs(math.sin(w))
    rot = {"ball": (6 + 4 * math.cos(2 * w), 0, 4 * math.sin(w)), "crest": (-8 + 8 * math.cos(2 * w), 0, 0),
           "crest.2": (-6 + 6 * math.cos(2 * w - 0.8), 0, 0),
           "trail": (0, 0, 10 * math.sin(2 * w)), "trail.2": (0, 0, 12 * math.sin(2 * w + 1.2)), "trail.3": (0, 0, 8 * math.sin(2 * w + 2.4))}
    squash = 1.0 - 0.08 * (1.0 - hop) ** 3 + 0.04 * hop
    return rot, {"ball": (0, 0, FLOAT - 0.02 + 0.09 * hop)}, {"ball": squash}


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = sculpt()
    k.paint_fields(body, base_colour, masks)
    # Leave room between the orange face and blue back in the lower mip levels.
    margin = k.UV_MARGIN
    try:
        k.UV_MARGIN = 0.024
        k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.83,
                    ao=0.34, top=0.04, rich=0.28, keep_paint=True)
    finally:
        k.UV_MARGIN = margin
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=0.16)
    face = build_face(body, mats)
    crest = build_crest(mats)
    trail = build_trail(mats)
    rig = k.build_rig("Zaplet", bone_specs())
    k.skin_body(body, rig)
    k.merge_groups(body, {b: "ball" for b in (*crest, *trail, *face)})  # those bones carry only their parts
    skin_crest(body)
    parts = {**face, **crest, **trail, "ball": feet(mats)}
    k.attach_parts(body, parts)
    k.build_clips(rig, idle_pose, k.sampled(lambda t: k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES), ATTACK_FRAMES),
                  idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(lambda t: k.keyed(HIT_KEYS, t * HIT_FRAMES), HIT_FRAMES),
                         "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    k.finish(TITAN_ID, a, body, rig, [p for group in parts.values() for p in group])


main()
