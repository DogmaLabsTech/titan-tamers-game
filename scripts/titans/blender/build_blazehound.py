"""Builds Blazehound (the four-legged fire dog) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_blazehound.py -- \
      --out assets/titans/blazehound.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out blazehound.parts.json]
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a copper dog with a gold muzzle, chest, belly and paws, pointed ears, amber eyes
under sloping black lids and gold brow spots, and a grin curling into the cheeks. Red flames
with orange hearts sweep back from the neck and curl up into a hooked tail plume.
About 1.42 m to the top of the flames and 1.9 m long; front faces -Y.

The look follows docs/art-style.md: the card's sturdy build (a big head and
muzzle, fluffy cheeks, thick legs, big paws), a smooth relaxed skin with soft shade baked into the
paint, flames as a few big soft locks that curl up and back (round in section, no flat faces),
soft rounded ears, and moves with weight sampled on every frame: `idle`
(breathing, the weight shifting, a look round, the tail and mane following late), `attack` (a crouch
back, a pounce with the front paws reaching, a landing that sinks past rest and settles), `hit` and
`walk` (a trot on the spot, diagonal legs together).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "blazehound"
## Shape knobs (titan_kit, "Shape knobs"): each default is the number the committed model is built with.
KNOBS = [
    k.knob("ear_length", "Ear length", "Ears", 0.2, 0.15, 0.27, "m"),
    k.knob("muzzle_length", "Muzzle length", "Muzzle", 0.13, 0.10, 0.16, "m"),
    k.knob("mane_flame_length", "Mane flame length", "Mane", 1.0, 0.75, 1.3, "x"),
    k.knob("tail_flame_length", "Tail flame length", "Tail flame", 1.0, 0.7, 1.3, "x"),
    k.knob("tail_length", "Tail length", "Tail", 1.0, 0.8, 1.25, "x"),
    k.knob("paw_size", "Paw size", "Paws", 1.0, 0.85, 1.2, "x"),
]
K = k.knob_values(TITAN_ID, KNOBS)
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Fur": ((0.32, 0.031, 0.004), 0.8, 0.0, 0.0),
    "M_EarInner": ((0.68, 0.205, 0.018), 0.8, 0.0, 0.0),
    "M_Dark": ((0.006, 0.0006, 0.001), 0.8, 0.0, 0.0),
    "M_Nose": ((0.036, 0.008, 0.004), 0.45, 0.0, 0.0),
    k.EYE_STILL_MATERIAL: ((1, 1, 1), 0.85, 0.0, 0.0),
    "M_Glint": ((1.0, 0.92, 0.72), 0.7, 0.0, 0.5),
}
FUR = Vector((0.35, 0.03, 0.001))
FUR_LOW = Vector((0.235, 0.014, 0.001))
TAN = (0.64, 0.163, 0.006)
FIRE_RED = (0.25, 0.0001, 0.0001)
FIRE_ORANGE = (0.46, 0.047, 0.0)

HEAD = Vector((0.0, -0.535, 0.98))
MUZZLE = Vector((0.0, -0.712, 0.916))
TAIL = [((0.0, 0.42, 0.66), 0.095), ((0.0, 0.53, 0.76), 0.085), ((0.0, 0.61, 0.88), 0.075), ((0.0, 0.65, 0.98), 0.065)]
TAIL = [(k.stretched(TAIL[0][0], p, K["tail_length"]), r) for p, r in TAIL]  # the knob stretches it from its root
FRONT = [(0.14, -0.26, 0.56), (0.145, -0.24, 0.31), (0.14, -0.27, 0.11)]  # shoulder, elbow, wrist (+X side)
HIND = [(0.15, 0.31, 0.57), (0.16, 0.39, 0.33), (0.15, 0.42, 0.15)]  # hip, knee, hock
MANE = [
    ((0, -0.29, 0.88), (0.295, 0.22, 0.31)),
    ((0, -0.30, 1.08), (0.235, 0.165, 0.19)),
    ((0, -0.421, 0.687), (0.247, 0.157, 0.196)),
]
TRI_BUDGET_BODY = 16200
VOXEL = 0.008
RELAX = 14


def sx(p, s: int) -> Vector:
    return Vector((p[0] * s, p[1], p[2]))


# ---- 1. the soft body ------------------------------------------------------------------------
def flames() -> list:
    """Cubic curves from the neck and tail. Stretch each from its own root so the
    forked tips stay together at both ends of the knobs' ranges."""
    paths = []

    def curl(a, b, c, d, radius, tail=False):
        root = Vector(a)
        length = K["tail_flame_length" if tail else "mane_flame_length"]
        path = []
        for i in range(11):
            t = i / 10
            u = 1 - t
            p = root * u**3 + Vector(b) * (3*u*u*t) + Vector(c) * (3*u*t*t) + Vector(d) * t**3
            r = radius * u**0.98 * (0.67 + 0.42 * math.sin(math.pi * t)) + 0.014
            path.append((tuple(root.lerp(p, length)), r, t))
        paths.append(("Tail flame" if tail else "Mane", path))

    # A windswept crest with a low notch between the two high points.
    curl((-0.048, -0.32, 1.12), (-0.125, -0.33, 1.30), (0.062, -0.278, 1.261), (0.03, -0.118, 1.408), 0.125)
    curl((0.08, -0.28, 1.10), (0.14, -0.21, 1.30), (0.236, -0.175, 1.24), (0.234, -0.055, 1.394), 0.106)
    curl((-0.117, -0.30, 1.09), (-0.24, -0.22, 1.24), (-0.165, -0.19, 1.27), (-0.183, -0.134, 1.377), 0.096)
    for s in (-1, 1):
        # The side flames turn up away from the cheeks and trail over the shoulder.
        curl((0.18*s, -0.32, 0.98), (0.35*s, -0.31, 1.12), (0.27*s, -0.16, 1.12), (0.356*s, -0.064, 1.259), 0.106)
        curl((0.22*s, -0.32, 0.852), (0.365*s, -0.315, 0.90), (0.407*s, -0.225, 0.906), (0.408*s, -0.153, 1.102), 0.097)
        curl((0.196*s, -0.321, 0.747), (0.313*s, -0.26, 0.714), (0.301*s, -0.15, 0.862), (0.385*s, -0.064, 0.842), 0.081)
        curl((0.12*s, -0.427, 0.639), (0.216*s, -0.466, 0.595), (0.209*s, -0.435, 0.51), (0.211*s, -0.438, 0.438), 0.07)
    curl((0, -0.46, 0.685), (0, -0.59, 0.542), (-0.081, -0.524, 0.467), (0.037, -0.508, 0.357), 0.114)

    # One full plume with a curling outline, a hooked tip and a smaller fork at its heel.
    tip = Vector(TAIL[-1][0])

    def plume(b, c, d, radius):
        # Sweep away from the mane. The plume still sprouts from the last tail bone.
        sweep = Vector((0.072, 0.06, -0.022))
        curl(tip, tip + Vector(b) + 0.64*sweep, tip + Vector(c) + sweep, tip + Vector(d) + sweep, radius, tail=True)

    plume((0, 0.196, 0.053), (0, 0.308, 0.202), (0, 0.162, 0.391), 0.118)
    plume((0.031, 0.234, -0.097), (0.0, 0.303, 0.028), (0.015, 0.364, 0.112), 0.085)
    plume((-0.015, 0.012, 0.076), (-0.023, 0.127, 0.125), (-0.02, 0.05, 0.253), 0.073)
    return paths


FLAMES = flames()


def body_blobs() -> list:
    paw = k.scaled((0.087, 0.112, 0.062), K["paw_size"])
    blobs: list = k.labelled("Chest", [((0, -0.25, 0.62), (0.24, 0.26, 0.26))])
    blobs += [((0, 0.02, 0.61), (0.21, 0.31, 0.21))]  # torso
    blobs += k.labelled("Rump", [((0, 0.31, 0.62), (0.21, 0.21, 0.22))])
    blobs += k.labelled("Head", [(tuple(HEAD), (0.228, 0.204, 0.209))])
    blobs += k.labelled("Muzzle", [(tuple(MUZZLE), (0.144, K["muzzle_length"], 0.099))])
    blobs += k.labelled("Jaw", [((0, -0.675, 0.849), (0.133, 0.13, 0.073))])
    blobs += k.labelled("Head", [((0, -0.45, 1.10), (0.13, 0.12, 0.08))])  # brow and crown
    blobs += k.labelled("Neck", k.chain((0, -0.31, 0.74), (0, -0.43, 0.93), 0.17, 0.15, 3))
    blobs += k.labelled("Mane", [(c, h) for c, h in MANE])  # the fluffy mane the flames grow from
    for s in (1, -1):
        front, back, paws = f"{k.side(s)} front leg", f"{k.side(s)} back leg", "Paws"
        blobs += k.labelled(f"{k.side(s)} cheek", [(tuple(sx((0.146, -0.595, 0.924), s)), (0.104, 0.114, 0.091))], "Cheeks")  # fluffy
        blobs += k.labelled(back, [(tuple(sx(HIND[0], s) + Vector((0, 0.02, -0.04))), (0.13, 0.17, 0.19))], "Legs")  # thigh
        blobs += k.labelled(f"{k.side(s)} front paw", [(tuple(sx((0.14, -0.31, 0.05), s)), paw)], paws)
        blobs += k.labelled(f"{k.side(s)} back paw", [(tuple(sx((0.15, 0.37, 0.05), s)), paw)], paws)
        blobs += k.labelled(front, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.11, 0.08, 3), "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.08, 0.068, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} front paw", k.chain(sx(FRONT[2], s), sx((0.14, -0.30, 0.055), s), 0.068, 0.068, 1), paws)
        blobs += k.labelled(back, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.09, 0.062, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} back paw", k.chain(sx(HIND[2], s), sx((0.15, 0.38, 0.055), s), 0.062, 0.068, 2), paws)
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=4))
    for part, path in FLAMES:
        steps = 3 if K["tail_flame_length" if part == "Tail flame" else "mane_flame_length"] > 1 else 2
        blobs += k.labelled(part, k.path_chain([(p, r) for p, r, _ in path], steps=steps))
    return blobs


def clean_sculpt(body):
    """A voxel at the point of a curl can leave a tiny disconnected scrap
    after decimation. Keep the continuous sculpt before unwrapping or skinning."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    stack = [min(bm.verts, key=lambda v: (v.co - HEAD).length_squared)]
    skin = set(stack)
    while stack:
        v = stack.pop()
        for edge in v.link_edges:
            other = edge.other_vert(v)
            if other not in skin:
                stack.append(other)
                skin.add(other)
    scraps = [v for v in bm.verts if v not in skin]
    if scraps:
        bmesh.ops.delete(bm, geom=scraps, context="VERTS")
    bm.to_mesh(body.data)
    bm.free()
    k.iron_folds(body)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    # Relax the tightly spaced faces at the points of the flames.
    tips = [v for v in bm.verts if v.co.z > 1.24 or (abs(v.co.x) > 0.32 and v.co.z > 0.72)]
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=tips, factor=0.52, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(body.data)
    bm.free()


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    # Warm shoulders and forehead, copper under the haunches and low on the legs.
    light = 0.24 + 0.54 * k.smoothstep(0.22, 0.84, co.z) + 0.22 * n.z
    return tuple(FUR_LOW.lerp(FUR, light))


def masks(co: Vector, n: Vector) -> tuple:
    x, y, z = abs(co.x), co.y, co.z
    # The gold patch arches up over the bridge and each cheek but stops below the eyes.
    line = 0.95 + 0.055 * math.exp(-(x / 0.077)**2) + 0.029 * math.exp(-((x - 0.16) / 0.057)**2)
    face = k.smoothstep(-0.54, -0.627, y) * k.smoothstep(line + 0.04, line - 0.04, z)
    belly = k.smoothstep(0.552, 0.402, z) * k.smoothstep(0.216, 0.147, x)
    belly *= k.smoothstep(0.32, 0.18, y) * k.smoothstep(0.32, 0.39, z) * k.smoothstep(-0.235, -0.134, y)
    sock = 0.132 + 0.20 * (x - 0.14) + 0.009 * math.sin(23*y)
    tan = max(face, belly, k.smoothstep(sock + 0.05, sock - 0.05, z))

    # A red mantle surrounds the gold bib. Give it a scalloped inner edge.
    bib = k.smoothstep(0.22, 0.11, x + 0.25 * (0.77 - z) + 0.023 * math.sin(35*z + 12*x))
    bib *= k.smoothstep(-0.455, -0.56, y) * k.smoothstep(0.408, 0.594, z) * k.smoothstep(0.88, 0.80, z)
    fire = 0.0
    for c, h in MANE:
        dist = math.sqrt(sum(((co[i] - c[i]) / h[i])**2 for i in range(3)))
        fire = max(fire, k.smoothstep(1.42, 1.0, dist))
    # Draw a narrower tongue along each path, tapering to a point short of its tip.
    # Project along the thickness of the lock so the orange flows over the surface.
    core = 0.0
    for part, path in FLAMES:
        tail = part == "Tail flame"
        flank = abs(path[0][0][0]) > 0.15
        for p, radius, t in path:
            dx, dy, dz = co - Vector(p)
            d = math.sqrt(dx*dx + dy*dy + dz*dz)
            fire = max(fire, k.smoothstep(radius * 1.65 + 0.062, radius * 1.25, d))
            if d > 2.1 * radius + 0.04:
                continue
            if tail:
                # The middle forks up the plume, leaving a deep red rim on both sides.
                across = dy + 0.012 * math.sin(9*t)
            elif flank:
                across = 0.84 * dx * (1 if p[0] > 0 else -1) + 0.54 * dy
            else:
                across = dx
            width = radius * (1.04 - 0.97 * t) - 0.01
            gap = math.sqrt(across*across + dz*dz) - width
            core = max(core, k.smoothstep(0.042, -0.042, gap))
    face_limit = k.smoothstep(-0.398, -0.536, y) * k.smoothstep(0.758, 0.835, z) * k.smoothstep(0.289, 0.218, x)
    fire *= 1.0 - face_limit
    return max(tan, bib), fire * (1.0 - bib), core


def shade(sh: k.Shader) -> None:
    sh.region(0, TAN, width=0.16)
    fire = sh.edge(1, 0.18)
    sh.noise(sh.math("SUBTRACT", 1, fire), size=0.034, amount=0.07, stretch=(1, 1, 0.36), depth=0.00035)
    flame = sh.mix(FIRE_RED, FIRE_ORANGE, sh.edge(2, 0.15))
    sh.colour = sh.mix(sh.colour, flame, fire)
    sh.add_glow(fire, sh.mix((0.54, 0, 0), (0.84, 0.095, 0), sh.edge(2, 0.18)))
    sh.add_glow(sh.edge(0, 0.16), (0.24, 0.052, 0.001))
    # A faint warm reflection of the collar on the shaded flanks.
    sh.add_glow(sh.ramp(sh.comp(2), 0.15, 0.46), (0.065, 0.006, 0))
    for s in (-1, 1):
        brow = sh.oval((0.091*s, -0.68, 1.085), (0.52*s, -1, 0), (0.046, 0.023), turn=24*s, soft=0.18)
        sh.tint(brow, TAN)
        # Two short grooves follow the round front of each paw.
        size = K["paw_size"]
        for x, y in [(0.14, -0.31), (0.15, 0.37)]:
            front = sh.ramp(sh.comp(1), y - 0.04 * size, y - 0.075 * size)
            for toe in (-1, 1):
                crease = sh.oval((s*x + toe*0.029*size, y, 0.024), (0, -1, 0),
                                 (0.0067, 0.047*size), soft=0.4, bend=0.46*toe)
                groove = sh.math("MULTIPLY", crease, front)
                sh.tint(groove, (0.052, 0.009, 0.002))
                sh.add_height(groove, -0.0012)
    sh.noise(1.0, size=0.18, amount=0.06, stretch=(1, 1, 0.6))


# ---- 3. hard parts ---------------------------------------------------------------------------
def eye_parts(bvh, mats, s):
    """A domed gold half-moon with a pupil cut off by the upper lid. Both follow
    the cheek around the side of the head, including the raised corner of the lid."""
    eye = {"label": f"{k.side(s)} eye", "group": "Eyes", "smooth": True}
    ink = (0.004, 0.0004, 0.0007)
    out = Vector((0.56*s, -1, 0)).normalized()
    across = Vector((0, 0, s)).cross(out)

    def at(u, z, lift):
        origin = Vector((0, HEAD.y, z)) + across * (u * 0.061)
        p, _ = k.surface(bvh, origin, out)
        return p + out * lift

    def lid(u):
        return 1.057 + 0.009 * u + 0.002 * u*u

    bm = bmesh.new()
    colours = {}
    strips = []
    for i in range(33):
        u = math.sin(math.radians(-87 + i * 174 / 32))
        h = math.sqrt(1 - u*u)
        top = lid(u)
        base = top - 0.053 * h
        pu = (u + 0.09) / 0.415
        pupil = max(0, 1 - pu*pu)**0.5
        border = max(0.19, 1 - 0.86 * pupil)
        gold = (0.88, 0.425, 0.024)
        dark = ink if pupil else (0.46, 0.115, 0.004)
        rows = [(0, ink), (0.07, ink), (0.105, gold), (border - 0.04, gold),
                (border, dark), ((border + 1.02) / 2, dark), (1.025, dark)] if pupil else [
                    (0, ink), (0.07, ink), (0.105, gold), (0.34, gold), (0.62, gold), (0.89, dark), (1.025, dark)]
        strip = []
        for a, colour in rows:
            bulge = 0.004 + h * (0.011 - 0.022 * (a - 0.65)**2)
            v = bm.verts.new(at(u, base + a * (top - base), bulge))
            colours[v] = colour
            strip.append(v)
        for z in (top, base):
            v = bm.verts.new(at(u, z, -0.012))
            colours[v] = ink
            strip.append(v)
        strips.append(strip)
    for a, b in zip(strips, strips[1:]):
        for i in range(len(a)):
            bm.faces.new((a[i - 1], a[i], b[i], b[i - 1]))
    bm.faces.new(strips[0])
    bm.faces.new(strips[-1][::-1])
    parts = [k.part(f"Eye{s}", bm, mats[k.EYE_STILL_MATERIAL], colours=colours, facing=out, **eye)]
    glint = at(-0.23, lid(-0.23) - 0.02, 0.015)
    parts.append(k.part(f"Glint{s}", k.ellipsoid(glint, Vector((0.0075,)*3), (10, 5)), mats["M_Glint"], **eye))
    arc = [i / 10 for i in range(-12, 13)]
    line = [at(u, lid(u), 0.004 + 0.008 * max(0, 1 - u*u)**0.5) for u in arc]
    widths = [0.0105 - 0.006 * (abs(u)/1.2)**6 for u in arc]
    parts.append(k.part(f"Lid{s}", k.tube(line, widths, 8), mats["M_Dark"], **eye))
    return parts


def build_face(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += eye_parts(bvh, mats, s)
        ear = {"label": f"{k.side(s)} ear", "group": "Ears", "smooth": True}
        root = HEAD + Vector((0.143*s, -0.023, 0.108))
        direction = Vector((0.21*s, 0.17, 1.0))
        length = K["ear_length"]
        for inner, mat in [(False, "M_Fur"), (True, "M_EarInner")]:
            start = root + Vector((0, -0.031, 0.018)) if inner else root
            shape = k.tongue(start, direction, Vector((s, 0, 0)), length * (0.68 if inner else 1),
                             0.108 if inner else 0.177, curl=0.035, thin=0.35 if inner else 0.49, steps=8, sides=14)
            parts.append(k.part(f"Ear{s}{inner}", shape, mats[mat], **ear))

    loc, nrm = k.surface(bvh, MUZZLE, Vector((0, -1.0, 0.28)))
    nose = k.ellipsoid(loc + nrm * 0.004, Vector((0.058, 0.036, 0.042)), (20, 10))
    for v in nose.verts:
        v.co.x *= 1 + 0.38 * (v.co.z - loc.z) / 0.042
    parts.append(k.part("Nose", nose, mats["M_Nose"], smooth=True, label="Nose"))

    # Carry the grin all the way around the muzzle, with one corner higher.
    def lip(t, rise=0):
        z = 0.857 + 0.066 * t*t + 0.01 * t + 0.014 * math.exp(-54*t*t) + rise
        direction = Vector((math.sin(1.22*t), -math.cos(1.22*t), 0))
        p, n = k.surface(bvh, (0, MUZZLE.y, z), direction)
        return p + n * 0.0025

    smile = [lip(i/20) for i in range(-20, 21)]
    parts.append(k.part("Smirk", k.tube(smile, 0.009, 9), mats["M_Dark"], smooth=True, label="Mouth"))
    for s in (1, -1):
        corner = [lip(s*t, rise) for t, rise in [(0.911, 0.013), (1, 0.002), (1.096, -0.022)]]
        parts.append(k.part(f"Dimple{s}", k.tube(corner, [0.004, 0.01, 0.004], 9),
                            mats["M_Dark"], smooth=True, label="Mouth"))
    for part in parts:
        face_uvs(part)
    return {"head": parts}


def face_uvs(part):
    """The facial pieces use solid or vertex colour. Project each face along
    its dominant axis so the two identical glints need no automatic UV packing.
    Blender can otherwise swap their UV islands between builds."""
    mesh = part.data
    uv = mesh.uv_layers.new(name="UVMap")
    centre = sum((v.co for v in mesh.vertices), Vector()) / len(mesh.vertices)
    scale = 0.45 / max((v.co - centre).length for v in mesh.vertices)
    for face in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(face.normal[i]))
        sign = 1 if face.normal[axis] > 0 else -1
        for i in face.loop_indices:
            p = (mesh.vertices[mesh.loops[i].vertex_index].co - centre) * scale
            uv.data[i].uv = (0.5 + sign * p[(axis + 1) % 3], 0.5 + p[(axis + 2) % 3])


def skin_locks_and_face(body):
    """Keep the muzzle and forehead under the drawn features during the pounce."""
    for v in body.data.vertices:
        x, y, z = v.co
        head = k.smoothstep(-0.392, -0.536, y) * k.smoothstep(0.74, 0.804, z)
        # The shoulder curls pass near the spine. Carry their ends with the mane
        # to keep the hit pose from pinching a tip between the two bones.
        mane = k.smoothstep(0.185, 0.327, abs(x)) * k.smoothstep(0.58, 0.76, z)
        mane *= k.smoothstep(0.14, -0.025, y) * (1 - head)
        if head or mane:
            for g in v.groups:
                g.weight *= 1 - head - mane
            if head:
                body.vertex_groups["head"].add([v.index], head, "ADD")
            if mane:
                body.vertex_groups["mane"].add([v.index], mane, "ADD")
        # Let the spine carry the back of the collar when the forelegs reach.
        back = k.smoothstep(0.61, 0.76, z) * k.smoothstep(-0.26, -0.08, y)
        back *= k.smoothstep(0.29, 0.20, abs(x)) * k.smoothstep(0.23, 0.095, y)
        if back:
            for g in v.groups:
                name = body.vertex_groups[g.group].name
                if name.startswith("upperarm"):
                    share = back * g.weight
                    g.weight -= share
                    body.vertex_groups["spine"].add([v.index], share, "ADD")
                    break


def skin_knees(body):
    """Blend the bend across the back leg. Heat weights alone fold the skin
    on the inside of the knee when the hound crouches for the pounce."""
    for v in body.data.vertices:
        x, y, z = v.co
        if y < 0.15 or not 0.13 < z < 0.51:
            continue
        side = "L" if x > 0 else "R"
        blend = k.smoothstep(0.13, 0.215, z) * k.smoothstep(0.51, 0.39, z)
        blend *= k.smoothstep(0.15, 0.255, y) * k.smoothstep(0.01, 0.072, abs(x))
        thigh = max(0, min(1, (z - 0.15) / 0.34))
        for g in v.groups:
            g.weight *= 1 - blend
        body.vertex_groups["thigh." + side].add([v.index], thigh * blend, "ADD")
        body.vertex_groups["shin." + side].add([v.index], (1 - thigh) * blend, "ADD")


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    specs = [
        ("root", (0, 0, 0), (0, 0.25, 0), None),
        ("hips", (0, 0.31, 0.62), (0, 0.05, 0.62), "root"),
        ("spine", (0, 0.05, 0.62), (0, -0.18, 0.64), "hips"),
        ("chest", (0, -0.18, 0.64), (0, -0.33, 0.74), "spine"),
        ("neck", (0, -0.33, 0.74), (0, -0.44, 0.92), "chest"),
        ("mane", (0, -0.37, 0.87), (0, -0.31, 1.06), "neck"),
        ("head", (0, -0.44, 0.92), (0, -0.70, 0.95), "neck"),
    ]
    for s, side in ((1, "L"), (-1, "R")):
        specs += [
            (f"upperarm.{side}", tuple(sx(FRONT[0], s)), tuple(sx(FRONT[1], s)), "chest"),
            (f"forearm.{side}", tuple(sx(FRONT[1], s)), tuple(sx(FRONT[2], s)), f"upperarm.{side}"),
            (f"frontpaw.{side}", tuple(sx(FRONT[2], s)), tuple(sx((0.14, -0.39, 0.03), s)), f"forearm.{side}"),
            (f"thigh.{side}", tuple(sx(HIND[0], s)), tuple(sx(HIND[1], s)), "hips"),
            (f"shin.{side}", tuple(sx(HIND[1], s)), tuple(sx(HIND[2], s)), f"thigh.{side}"),
            (f"hindpaw.{side}", tuple(sx(HIND[2], s)), tuple(sx((0.15, 0.28, 0.03), s)), f"shin.{side}"),
        ]
    parent = "hips"
    for i in range(len(TAIL) - 1):
        specs.append((f"tail.{i + 1}", TAIL[i][0], TAIL[i + 1][0], parent))
        parent = f"tail.{i + 1}"
    return specs


# ---- 5. clips (docs/art-style.md, Movement) ----------------------------------------------------
# The paws stay where they stand in idle (only the body above them breathes and shifts); in the
# attack the body crouches back over them, then the whole dog pounces and lands a little forward.
TAIL_BONES = ["tail.1", "tail.2", "tail.3"]
IDLE_FRAMES = 90  # 3 s


def idle_pose(t: float) -> tuple:
    """Breathing (the chest lifts, the mane swells), the weight drifting from side to side over the
    legs, a slow look round with the head leading and the neck after, the tail wagging with each
    bone a beat after the one before, the flames flickering."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.4), 0),
        "spine": (1.2 * b, 0, 0),
        "chest": (-1.8 * b, -1.0 * math.sin(w + 0.4), 0),
        "neck": (2.0 * math.sin(w + 0.8), 0, 3.0 * math.sin(w - 0.3)),
        "head": (-2.5 * math.sin(w + 1.2), 2.0 * math.sin(w + 0.2), 7.0 * math.sin(w)),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (2.0 * math.sin(w - 0.5 * i), 0, 14 * math.sin(2 * w - 0.7 * i))
    loc = {"hips": (0.006 * math.sin(w + 0.4), 0, -0.006 * (1 - math.cos(2 * w)) / 2)}
    scale = {"mane": 1.0 + 0.04 * math.sin(4 * w) + 0.02 * b, "tail.3": 1.0 + 0.06 * math.sin(4 * w + 1.3)}
    return rot, loc, scale


ATTACK_FRAMES = 48
ATTACK_KEYS = [  # frame, rotations, locations, scales (the paws are held where they touch: LEGS)
    (0, {}, {}, {}),
    # anticipation: the weight rocks back and down onto the hind legs, head low, the tail tucked
    (10, {"hips": (-5, 0, 0), "chest": (9, 0, 0), "neck": (16, 0, 0), "head": (-10, 0, 0),
          "upperarm.L": (12, 0, 0), "upperarm.R": (12, 0, 0), "forearm.L": (-24, 0, 0), "forearm.R": (-24, 0, 0)},
     {"hips": (0, 0.06, -0.07)}, {"mane": 1.05}),
    # Reach with the forearms, keeping the elbows behind the planted paws
    # until lift-off. Start bringing the hind legs through before the peak.
    (15, {"hips": (8, 0, 0), "chest": (-12, 0, 0), "neck": (-18, 0, 0), "head": (12, 0, 0),
          "upperarm.L": (-9, 0, 0), "upperarm.R": (-7, 0, 0), "forearm.L": (-27, 0, 0), "forearm.R": (-25, 0, 0),
          "thigh.L": (15, 0, 0), "thigh.R": (15, 0, 0), "shin.L": (-6, 0, 0), "shin.R": (-6, 0, 0)},
     {"hips": (0, -0.12, 0.13)}, {"mane": 1.12, "tail.3": 1.12}),
    # in the air: the hind legs swing forward and tuck, to come down under the body, not behind it
    (17, {"hips": (5, 0, 0), "chest": (-4, 0, 0), "neck": (-10, 0, 0), "head": (5, 0, 0),
          "upperarm.L": (-17, 0, 0), "upperarm.R": (-16, 0, 0), "forearm.L": (-6, 0, 0), "forearm.R": (-6, 0, 0),
          "thigh.L": (-5, 0, 0), "thigh.R": (-5, 0, 0), "shin.L": (-14, 0, 0), "shin.R": (-14, 0, 0)},
     {"hips": (0, -0.125, 0.07)}, {"mane": 1.1}),
    # landing: front paws first, then the hind ones, the body sinking past its rest height
    (19, {"hips": (3, 0, 0), "chest": (6, 0, 0), "neck": (-4, 0, 0), "head": (-5, 0, 0),
          "upperarm.L": (-10, 0, 0), "upperarm.R": (-8, 0, 0), "thigh.L": (-6, 0, 0), "thigh.R": (-6, 0, 0)},
     {"hips": (0, -0.13, -0.01)}, {"mane": 1.08}),
    (22, {"hips": (1, 0, 0), "chest": (9, 0, 0), "neck": (-3, 0, 0), "head": (-4, 0, 0)},
     {"hips": (0, -0.13, -0.05)}, {"mane": 1.06}),
    (26, {"chest": (2, 0, 0), "neck": (-3, 0, 0), "head": (2, 0, 0)},
     {"hips": (0, -0.13, -0.03)}, {"mane": 1.04}),
    # a little hop back to where it stood (every paw off the ground), then a settle
    (30, {"hips": (-2, 0, 0), "upperarm.L": (10, 0, 0), "upperarm.R": (10, 0, 0), "forearm.L": (-40, 0, 0),
          "forearm.R": (-40, 0, 0), "thigh.L": (15, 0, 0), "thigh.R": (15, 0, 0), "shin.L": (-45, 0, 0),
          "shin.R": (-45, 0, 0)},
     {"hips": (0, -0.06, 0.07)}, {}),
    # the legs reach down to the spots they stand on before the paws touch, so they land home
    (32, {"hips": (-1, 0, 0), "upperarm.L": (-5, 0, 0), "upperarm.R": (-5, 0, 0)}, {"hips": (0, -0.01, 0.03)}, {}),
    (34, {"chest": (3, 0, 0), "head": (-2, 0, 0)}, {"hips": (0, 0.0, -0.035)}, {}),
    (41, {"chest": (-1, 0, 0), "head": (1, 0, 0)}, {"hips": (0, 0.0, 0.008)}, {}),
    (48, {}, {}, {}),
]
## Follow-through: each tail bone takes the hips' lean a few frames late (delay, share of lean, of turn).
TAIL_FOLLOW = {"tail.1": (2.0, -1.4, 0.0), "tail.2": (3.5, -1.2, 0.0), "tail.3": (5.0, -1.0, 0.0)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


HIT_FRAMES = 24
HIT_KEYS = [  # struck from the front: the head and chest snap back, the weight rocks onto the hind legs
    (0, {}, {}, {}),
    (3, {"hips": (-3, 0, 0), "chest": (-5, 0, 4), "neck": (-14, 0, 6), "head": (-12, 0, -8)},
     {"hips": (0, 0.04, -0.05)}, {"mane": 0.92}),
    (8, {"hips": (-3, 0, 0), "chest": (-5, 0, 2), "neck": (-6, 0, 2), "head": (-4, 0, -3)},
     {"hips": (0, 0.035, -0.04)}, {"mane": 1.06}),
    (14, {"chest": (2, 0, 0), "neck": (3, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.01, 0)}, {"mane": 1.02}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    # Keep the elbows back while the planted paws take the recoil.
    brace = 12 * k.smoothstep(0, 3, frame) * k.smoothstep(14, 8, frame)
    rot["upperarm.L"] = rot["upperarm.R"] = (brace, 0, 0)
    rot["forearm.L"] = rot["forearm.R"] = (-2 * brace, 0, 0)
    return k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


WALK_FRAMES = 24


def walk_pose(t: float) -> tuple:
    """A trot on the spot (one loop, two steps): diagonal legs together (front left with hind right),
    each lifting with the lower joint folding as it comes through, the body riding lowest as a pair
    lands, the head bobbing a beat after the body, the tail swinging against the hips."""
    w = 2 * math.pi * t
    s = math.sin(w)
    # Start the reach with both elbows behind the wrists. A positive forearm
    # rotation used to straighten and then reverse them at the top of each step.
    rot = {
        "upperarm.L": (24, 0, 0), "upperarm.R": (24, 0, 0),
        "thigh.L": (18, 0, 0), "thigh.R": (18, 0, 0),
        "hips": (0, 3 * s, 4 * s),
        "chest": (1.5 * math.cos(2 * w), 0, -5 * s),
        "neck": (2.5 * math.cos(2 * w - 0.8), 0, 2 * s),
        "head": (-2 * math.cos(2 * w - 1.2), 0, 2 * s),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (2 * math.sin(2 * w - 0.6 * i), 0, -12 * math.sin(w - 0.6 * i))
    loc = {"hips": (0, 0, 0.011 * math.cos(2 * w) - 0.025)}
    scale = {"mane": 1.0 + 0.04 * math.sin(4 * w)}
    return rot, loc, scale


## The legs whose paws are held on the ground (titan_kit.plant_feet): (upper, lower, paw) bones, and
## how near the floor a paw's tip counts as standing on it, and its height at rest.
LEGS = [(f"upperarm.{s}", f"forearm.{s}", f"frontpaw.{s}") for s in "LR"] + \
    [(f"thigh.{s}", f"shin.{s}", f"hindpaw.{s}") for s in "LR"]
GROUND = 0.055
FLOOR = 0.03


def step_out(rig) -> None:
    """Diagonal paws step together. A planted foot travels straight back
    at constant speed, then lifts clear for the whole forward swing."""
    active = rig.animation_data.action
    rig.animation_data.action = bpy.data.actions["walk"]
    bones = rig.pose.bones
    for frame in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(frame)
        for upper, lower, name in LEGS:
            first = name in ("frontpaw.L", "hindpaw.R")
            phase = (2 * frame / WALK_FRAMES + (0.5 if first else 1.5)) % 2
            swing = phase < 1
            forward = 2 * k.smoothstep(0, 1, phase) - 1 if swing else 3 - 2 * phase
            lift = 0.057 * math.sin(math.pi * phase) ** 2 if swing else 0.0
            foot = bones[name]
            centre = -0.047 if name.startswith("hindpaw") else 0.0
            target = foot.bone.head_local + Vector((0, centre - 0.102 * forward, lift))
            miss = k._reach(bones[upper], bones[lower], foot, target, foot.bone.matrix_local.to_quaternion())
            if miss > k.REACH_TOLERANCE:
                raise RuntimeError(f"walk: {name} out of reach by {miss:.3f} m at frame {frame}")
        k.key_all(rig, frame)
    # The kit shades hard parts against the body in its starting pose.
    rig.animation_data.action = active
    bpy.context.scene.frame_set(0)


def clips(rig) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    step_out(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=6))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Blazehound", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    clean_sculpt(body)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.46, top=0.06, rich=0.2, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=0.18)
    face = build_face(body, mats)
    rig = k.build_rig("Blazehound", bone_specs())
    k.skin_body(body, rig)
    skin_locks_and_face(body)
    skin_knees(body)
    k.attach_parts(body, face)
    clips(rig)
    k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS)
    k.finish(TITAN_ID, a, body, rig, face["head"])


main()
