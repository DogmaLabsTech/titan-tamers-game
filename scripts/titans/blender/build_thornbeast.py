"""Builds Thornbeast (the thorny bramble beast, Mossling's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_thornbeast.py -- \
      --out assets/titans/thornbeast.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the nature parts in nature_kit.py; the recipe is docs/titan-bar.md.

From the card: a heavy, low four-legged beast of deep green, hunched, with a big broad head held
low: a cream jaw and throat, a heart-shaped nose, a curled grin with paired lower fangs, golden eyes
under heavy brows, little red diamond marks on the brow; crimson thorns curving back all over its
back, neck and tail; brown rock plates on its shoulders, back and legs; flowering vines on its back
(blue, orange and purple flowers on green stems with leaves); thick legs with pale claws. About 1.1 m
to the tips of its thorns and 2 m long (Mossling, its first stage, is 0.72 m; Grovecolossus, its
last, much bigger); front faces -Y.

Moves with weight, sampled on every frame, paws held where they stand: `idle` (3 s: deep slow
breathing, the head swinging round, the tail swaying), `attack` (1.5 s: a charge: it lowers its head,
lunges forward with its whole weight and butts, overshoots, settles), `hit` (0.8 s) and `walk`
(1 s: a heavy, rolling trot).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import field_kit as f  # noqa: E402
import nature_kit as nk  # noqa: E402

TITAN_ID = "thornbeast"
PALETTE = {  # linear colour, roughness, metallic, emission
    "M_Iris": ((0.085, 0.019, 0.004), 0.6, 0.0, 0.0),
    "M_Pupil": ((0.009, 0.001, 0.002), 0.6, 0.0, 0.0),
    k.EYE_MATERIAL: ((1, 1, 1), 0.85, 0.0, 0.0),
    "M_Dark": ((0.003, 0.001, 0.003), 0.8, 0.0, 0.0),
    "M_Tooth": ((0.88, 0.69, 0.34), 0.66, 0.0, 0.0),
    "M_Nose": ((0.106, 0.038, 0.019), 0.53, 0.0, 0.0),
    "M_Brow": ((1, 1, 1), 0.8, 0.0, 0.0),
    "M_Thorn": ((1, 1, 1), 0.77, 0.0, 0.0),
    "M_Rock": ((1, 1, 1), 0.9, 0.0, 0.0),
    "M_Claw": ((0.183, 0.075, 0.028), 0.62, 0.0, 0.0),
    "M_Stem": ((0.017, 0.105, 0.005), 0.7, 0.0, 0.0),
    "M_Leaf": ((0.047, 0.24, 0.003), 0.7, 0.0, 0.0),
    "M_Blue": ((0.0002, 0.112, 0.484), 0.65, 0.0, 0.0),
    "M_Orange": ((0.61, 0.067, 0.0001), 0.65, 0.0, 0.0),
    "M_Purple": ((0.133, 0.0002, 0.42), 0.65, 0.0, 0.0),
    "M_Heart": ((1.0, 0.39, 0.009), 0.6, 0.0, 0.12),
}
GREEN = Vector((0.0001, 0.047, 0.042))
GREEN_TOP = Vector((0.0003, 0.114, 0.038))
GREEN_DARK = Vector((0.0001, 0.017, 0.022))
CREAM = (0.49, 0.193, 0.086)

HEAD = Vector((0.0, -0.6, 0.47))
SNOUT = Vector((0.0, -0.825, 0.435))
FRONT = [(0.25, -0.27, 0.44), (0.31, -0.32, 0.25), (0.3, -0.34, 0.08), (0.3, -0.47, 0.02)]  # shoulder, elbow, wrist, toe
HIND = [(0.26, 0.38, 0.44), (0.29, 0.45, 0.25), (0.28, 0.42, 0.08), (0.28, 0.3, 0.02)]  # hip, knee, hock, toe
TAIL = [(0.0, 0.55, 0.46), (0.0, 0.75, 0.4), (0.03, 0.92, 0.38), (0.06, 1.05, 0.43)]
TRI_BUDGET_BODY = 9000
VOXEL = 0.009
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    paw = (0.154, 0.158, 0.089)
    blobs: list = k.labelled("Chest", [((0, -0.17, 0.5), (0.391, 0.33, 0.322))])
    blobs += k.labelled("Body", [((0, 0.061, 0.548), (0.414, 0.409, 0.365))])
    blobs += k.labelled("Rump", [((0, 0.38, 0.47), (0.34, 0.264, 0.29))])
    blobs += k.labelled("Neck", k.chain((0, -0.3, 0.52), (0, -0.45, 0.48), 0.24, 0.22, 2))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.319, 0.252, 0.257))])
    blobs += k.labelled("Jaw", [(tuple(HEAD + Vector((0, -0.089, -0.119))), (0.326, 0.239, 0.149))])
    blobs += k.labelled("Snout", [(tuple(SNOUT), (0.141, 0.135, 0.111))])
    blobs += k.labelled("Tail", k.path_chain([(TAIL[0], 0.129), (TAIL[1], 0.105), (TAIL[2], 0.078), (TAIL[3], 0.046)], steps=2))
    for s in (1, -1):
        front, back = f"{k.side(s)} front leg", f"{k.side(s)} back leg"
        blobs += k.labelled(front, [(tuple(sx(FRONT[0], s)), (0.197, 0.185, 0.196))], "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.159, 0.14, 2), "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.141, 0.119, 2), "Legs")
        blobs += k.labelled(back, [(tuple(sx(HIND[0], s)), (0.181, 0.19, 0.209))], "Legs")
        blobs += k.labelled(back, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.131, 0.11, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} front paw", [(tuple(sx((0.34, -0.383, 0.068), s)), paw)], "Paws")
        blobs += k.labelled(f"{k.side(s)} back paw", [(tuple(sx((0.299, 0.37, 0.068), s)), paw)], "Paws")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def lip(x: float) -> float:
    t = abs(x) / 0.253
    return 0.346 + 0.004 * t + 0.106 * t ** 3


def base_colour(co: Vector, n: Vector) -> tuple:
    face = k.smoothstep(-0.53, -0.86, co.y)
    light = k.smoothstep(-0.42, 0.7, n.z)
    c = GREEN_DARK.lerp(GREEN, 0.65 + 0.35 * light)
    return tuple(c.lerp(GREEN_TOP, light * (0.16 + 0.69 * max(face, k.smoothstep(0.57, 0.95, co.z)))))


def masks(co: Vector, n: Vector) -> tuple:
    x, y, z = co
    # Carry the grin up the cheeks. Let the bib run back under the belly and tail.
    edge = lip(min(abs(x), 0.25)) - 0.08 * k.smoothstep(-0.72, -0.53, y)
    jaw = k.smoothstep(edge + 0.04, edge - 0.04, z) * k.smoothstep(-0.47, -0.62, y)
    throat = k.smoothstep(-0.05, -0.6, n.z) * k.smoothstep(0.188, 0.13, abs(x))
    cream = max(jaw, throat * k.smoothstep(0.49, 0.34, z) * k.smoothstep(0.088, 0.17, z))
    return cream, k.smoothstep(0.5, 0.62, z + 0.048 * math.sin(32 * y + 9 * x)), (1 - cream) * k.smoothstep(-0.57, -0.35, y)


def shade(sh: k.Shader) -> None:
    sh.scales(sh.masks[2], size=0.086, dark=0.12, depth=0.00065, groove=0.065)
    sh.noise(1.0, size=0.16, amount=0.095)
    # Swept patches around the thorns keep the mantle distinct from the dark flanks.
    x, y, z = [sh.comp(i) for i in range(3)]
    wave = sh.math("ADD", sh.math("MULTIPLY", y, 32), sh.math("MULTIPLY", z, 13))
    wave = sh.math("ADD", wave, sh.math("MULTIPLY", x, 16))
    streak = sh.ramp(sh.math("SINE", wave), 0.18, 0.82)
    leaf = sh.math("MULTIPLY", sh.edge(1, 0.32), streak)
    sh.tint(leaf, (0.0, 0.158, 0.047), 0.66)
    sh.add_glow(leaf, (0.0, 0.048, 0.014))
    sh.tint(sh.math("MULTIPLY", sh.masks[2], sh.ramp(z, 0.23, 0.117)), (0, 0.141, 0.071), 0.65)
    sh.spots(sh.masks[2], 0.128, 0.235, (0.0, 0.012, 0.019), amount=0.75, seed_scale=(1.1, 1.14, 0.78), bump=0.00085)
    sh.region(0, CREAM, width=0.27)
    bib = sh.edge(0, 0.27)
    sh.tint(sh.math("MULTIPLY", bib, sh.ramp(sh.comp(2), 0.26, 0.365)), (0.658, 0.318, 0.107))
    sh.tint(sh.math("MULTIPLY", bib, sh.ramp(sh.comp(2), 0.32, 0.198)), (0.157, 0.03, 0.031))
    sh.add_glow(bib, (0.55, 0.16, 0.068))
    shine = sh.oval((-0.015, -0.94, 0.517), (0, -1, 0.25), (0.062, 0.01), turn=4)
    sh.tint(shine, (0.04, 0.288, 0.092))
    chin = sh.oval((-0.018, -0.93, 0.3), (0, -1, -0.2), (0.069, 0.009), turn=-4)
    sh.tint(chin, (0.92, 0.534, 0.21))
    for s in (-1, 1):
        socket = sh.oval((s * 0.148, -0.8, 0.522), (0, -1, 0), (0.114, 0.091), turn=s * 19, soft=0.48)
        sh.tint(socket, (0.001, 0.018, 0.017), 0.9)


# ---- 3. hard parts ---------------------------------------------------------------------------
def front(bvh, x, z, lift=0.0):
    """Position on the front of the face, including where the jaw curves back."""
    p, _ = k.surface(bvh, (x, -1.3, z), (0, 1, 0))
    return p - Vector((0, lift, 0))


def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    # Lay out round eyes in the front view, then wrap the whole design (including
    # the blink UVs and glints) around the cheek. A steep cheek shears the pupil.
    plane = BVHTree.FromPolygons([(-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)])
    for s in (1, -1):
        eyes = k.cartoon_eye(plane, Vector((0.153 * s, 0.1, 0.513)), (0, -1, 0), mats, s,
                             size=(0.061, 0.061), lid_width=0.01, slant=14, segs=32,
                             white=(0.97, 0.68, 0.215), iris_share=(0.65, 0.76), look=(-0.08, 0.003))
        for eye in eyes:
            if eye.name.startswith("Lid"):
                # Seen straight on, the two end caps are lines with no UV area.
                # Wrapping can turn them outwards with a reversed blink direction.
                bm = bmesh.new()
                bm.from_mesh(eye.data)
                bm.normal_update()
                caps = [face for face in bm.faces if abs(face.normal.y) < 0.001]
                bmesh.ops.delete(bm, geom=caps, context="FACES")
                bm.to_mesh(eye.data)
                bm.free()
            for v in eye.data.vertices:
                v.co = front(bvh, v.co.x, v.co.z, -v.co.y)
            # The blink follows the eye's own drawing plane after the wrap.
            f.light_flat(eye, Vector((0, -1, 0)))
        parts += eyes
        # A continuous raised ridge with a dark underside, low over the inside corner.
        ridge = [(0.03, 0.536), (0.065, 0.55), (0.119, 0.581), (0.18, 0.605),
                 (0.222, 0.606), (0.246, 0.591), (0.258, 0.563)]
        path = nk.smooth_path([front(bvh, x * s, z, 0.019) for x, z in ridge], 3)
        sizes = [0.004, 0.026, 0.037, 0.042, 0.043, 0.044, 0.045, 0.044, 0.043, 0.041,
                 0.039, 0.037, 0.034, 0.03, 0.025, 0.018, 0.014, 0.009, 0.003]
        brow = nk.vine_tube(path, sizes, 10)
        colours = {}
        for i, v in enumerate(brow.verts):
            row = i // 10
            light = k.smoothstep(-0.026, 0.019, v.co.z - path[row].z)
            c = Vector((0, 0.014, 0.019)).lerp(Vector((0.0, 0.155, 0.071)), light)
            colours[v] = c.lerp(Vector((0.014, 0.315, 0.11)), light ** 3 * k.smoothstep(4, 1, abs(row - 7)))
        parts.append(k.part(f"Brow{s}", brow, mats["M_Brow"], True, "Brows", colours=colours))

    # Three raised crimson scales, with their tips following the slope of the forehead.
    for s in (0, -1, 1):
        p, n = k.surface(bvh, HEAD, (0.38 * s, -1, 0.867))
        rot = k.frame_to(n, p).to_3x3() @ nk.rot_about((0, 0, 1), -17 * s)
        half = Vector((0.025, 0.049, 0.013)) * (0.83 if s else 1)
        gem = k.ellipsoid(p, half, (8, 6), rot)
        for v in gem.verts:
            a = rot.transposed() @ (v.co - p)
            a.x *= 1 - 0.66 * abs(a.y) / half.y
            v.co = p + rot @ a
        paint = {v: Vector((0.25, 0, 0.026)).lerp(Vector((0.74, 0.012, 0.061)),
                                                  k.smoothstep(-0.018, 0.021, v.co.z - p.z)) for v in gem.verts}
        parts.append(k.part(f"Diamond{s}", gem, mats["M_Thorn"], True, "Thorns", colours=paint))


    # Broad heart-shaped nose, turned down at the centre.
    nose = front(bvh, 0, 0.448, 0.008)
    bm = k.ellipsoid(nose, Vector((0.099, 0.043, 0.048)), (20, 9))
    for v in bm.verts:
        v.co.z += 0.029 * (abs(v.co.x) / 0.1) ** 1.3
    parts.append(k.part("Nose", bm, mats["M_Nose"], True, "Nose"))
    for s in (1, -1):
        p = nose + sx((0.055, -0.032, 0.006), s)
        slot = k.ellipsoid(p, Vector((0.012, 0.009, 0.023)), (10, 5), nk.rot_about((0, 1, 0), 42 * s))
        parts.append(k.part(f"Nostril{s}", slot, mats["M_Dark"], True, "Nose"))

    xs = [i * 0.254 / 22 for i in range(-22, 23)]
    line = [front(bvh, x, lip(x), 0.004) for x in xs]
    widths = [0.0075 + 0.002 * (x / 0.254) ** 2 for x in xs]
    parts.append(k.part("Grin", nk.vine_tube(line, widths, 7), mats["M_Dark"], True, "Mouth"))
    for s in (1, -1):
        corner = [front(bvh, s * x, z, 0.003) for x, z in
                  [(0.228, 0.456), (0.242, 0.46), (0.254, 0.459), (0.266, 0.452), (0.276, 0.44)]]
        flick = nk.vine_tube(corner, [0.001, 0.005, 0.008, 0.006, 0.001], 7)
        parts.append(k.part(f"Cheek{s}", flick, mats["M_Dark"], True, "Mouth"))
        for j, (x, height, radius) in enumerate([(0.138, 0.062, 0.031), (0.197, 0.04, 0.022)]):
            path = [front(bvh, s * (x - 0.016 * t), lip(x) - 0.005 + height * t, 0.004)
                    for t in (0, 0.32, 0.71, 1)]
            fang = nk.vine_tube(path, [radius, radius * 0.91, radius * 0.49, 0.003], 8)
            parts.append(k.part(f"Fang{s}.{j}", fang, mats["M_Tooth"], True, "Mouth"))
    return parts


def back_point(bvh, u: float, a: float) -> tuple:
    """A point on the back: u from the neck (0) to the tail root (1), a the angle from the spine
    (degrees, + to the titan's left)."""
    y = -0.4 + 0.95 * u
    inside = Vector((0, y, 0.45))
    d = Vector((math.sin(math.radians(a)), 0.0, math.cos(math.radians(a))))
    return k.surface(bvh, inside, d)


SHOULDER_THORNS = [(0.4, -38, 0.27), (0.43, 40, 0.27)]
THORNS = [  # (u along the back, angle from the spine, length)
    (0.04, 0, 0.21), (0.16, -30, 0.25), (0.18, 32, 0.24), (0.3, 0, 0.25), *SHOULDER_THORNS, (0.55, 0, 0.25),
    (0.6, -62, 0.21), (0.64, 64, 0.21), (0.72, -25, 0.27), (0.75, 26, 0.27), (0.87, 0, 0.25), (0.28, -66, 0.2), (0.32, 68, 0.2),
    (0.95, -40, 0.19), (0.97, 42, 0.18), (0.08, -55, 0.17), (0.1, 58, 0.17), (0.5, -75, 0.184), (0.52, 75, 0.184),
    (0.82, -60, 0.18), (0.84, 62, 0.18),
]


def build_thorns(body, mats: dict) -> tuple:
    bvh = k.body_bvh(body)
    parts = []
    shoulders = {}

    def spike(origin, direction, length, width, sweep=0.61):
        p, _ = k.surface(bvh, origin, direction)
        d = Vector(direction).normalized()
        root = p - d * min(0.034, length * 0.25)
        # Start upright out of the hide, then arc towards the tail.
        path = [root + length * (d * t + Vector((0, sweep, -0.13)) * t * t)
                for t in (0, 0.21, 0.43, 0.7, 1)]
        bm = nk.vine_tube(path, [width * f for f in (0.97, 1.0, 0.77, 0.416, 0.029)], 9)
        colours = {}
        for i, v in enumerate(bm.verts):
            row = i // 9
            across = (v.co - path[row]).normalized()
            light = max(0, across.dot(Vector((-0.15, -0.91, 0.38))))
            c = Vector((0.162, 0.0, 0.047)).lerp(Vector((0.614, 0.0, 0.105)), 0.155 * row + 0.32 * light)
            colours[v] = c.lerp(Vector((0.97, 0.086, 0.143)), light ** 6 * (0.12, 0.17, 0.9, 0.92, 0.45)[row])
        parts.append(k.part(f"Thorn{len(parts)}", bm, mats["M_Thorn"], True, "Thorns", colours=colours))
        return root

    for u, a, length in THORNS:
        rad = math.radians(a)
        root = spike((0, -0.4 + 0.95 * u, 0.45), (math.sin(rad), 0, math.cos(rad)), length, length * 0.306)
        if (u, a, length) in SHOULDER_THORNS:
            shoulders[parts[-1]] = root
    for at, length in zip(TAIL[1:], (0.144, 0.124, 0.095)):
        spike(at, (0, 0.19, 1), length, length * 0.32)
    for s in (1, -1):
        spike(TAIL[1], (s, 0.23, -0.07), 0.103, 0.036)
        spike(TAIL[2], (s, 0.24, 0.13), 0.079, 0.028)
    spike(HEAD, (0, -0.41, 1), 0.176, 0.053)
    for s in (1, -1):
        for x, y, z, length in [(0.58, -0.29, 1, 0.147), (0.98, -0.05, 0.6, 0.165),
                                 (1, -0.08, 0.16, 0.108), (1, -0.12, -0.18, 0.138)]:
            spike(HEAD, (s * x, y, z), length, length * 0.33)
        spike((0, -0.73, 0.375), (s * 0.67, 0, -0.72), 0.092, 0.034, 0.22)
    return parts, shoulders


def build_plates(body, mats: dict) -> list:
    """Shingled slabs along the shoulders and hips, with a smaller cuff over the forepaw."""
    bvh = k.body_bvh(body)
    plates = []
    for s in (1, -1):
        for origin, direction, half in [
                (FRONT[0], (0.85, -0.48, 0.34), (0.155, 0.147, 0.088)),
                (FRONT[0], (0.93, 0.41, 0.43), (0.156, 0.134, 0.079)),
                ((0.25, 0.054, 0.48), (1, 0.04, 0.21), (0.131, 0.116, 0.071)),
                (HIND[0], (0.95, -0.47, 0.39), (0.125, 0.113, 0.066)),
                (HIND[0], (1, 0.35, 0.22), (0.142, 0.112, 0.065)),
                (FRONT[1], (0.92, -0.33, -0.17), (0.115, 0.109, 0.06)),
                (FRONT[1], (0.08, -1, -0.26), (0.128, 0.091, 0.055))]:
            plate = k.rock_on(bvh, sx(origin, s), sx(direction, s), half, seed=7 + 2 * len(plates), lumps=0.15)
            centre = sum((v.co for v in plate.verts), Vector()) / len(plate.verts)
            colours = {}
            for v in plate.verts:
                t = (v.co.z - centre.z) / half[1]
                v.co.z += 0.021 * (v.co.y - centre.y) / half[0]
                colours[v] = Vector((0.094, 0.025, 0.018)).lerp(Vector((0.366, 0.161, 0.072)), k.smoothstep(-0.34, 0.4, t))
            pieces = [k.part(f"Plate{len(plates)}", plate, mats["M_Rock"], label="Rock plates", colours=colours)]
            # A small raised chip on the outer face of each large plate.
            if half[0] > 0.12:
                peak = max(pieces[0].data.vertices, key=lambda v: v.co.x * s + v.co.z * 0.38).co
                chip = k.claw(peak - sx((0.015, 0, 0.01), s), sx((0.71, 0.44, 0.59), s), 0.069, 0.033,
                              curl=0.15, rings=3)
                pieces.append(k.part(f"Chip{len(plates)}", chip, mats["M_Rock"], label="Rock plates",
                                     colours={v: (0.289, 0.112, 0.045) for v in chip.verts}))
            plates.append(pieces)
    return plates


# Back position, angle, bloom centre, facing, petal span and colour.
FLOWERS = [
    (0.18, -46, (-0.482, -0.33, 0.903), (0.19, -1, 0.27), 0.094, "M_Orange"),
    (0.34, -18, (-0.179, -0.15, 1.019), (-0.1, -1, 0.67), 0.09, "M_Blue"),
    (0.11, 46, (0.466, -0.384, 0.814), (0.73, -1, 0.47), 0.099, "M_Blue"),
    (0.66, 41, (0.459, 0.292, 0.964), (0.84, -0.44, 0.56), 0.104, "M_Purple"),
    (0.51, 93, (0.574, -0.103, 0.417), (1, -0.49, 0.23), 0.07, "M_Purple"),
    (0.75, -57, (-0.508, 0.428, 0.739), (-0.89, 0.75, 0.39), 0.091, "M_Blue"),
]


def build_flowers(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    flowers = []
    for i, (u, a, centre, facing, r, petal) in enumerate(FLOWERS):
        p, nrm = back_point(bvh, u, a)
        top, n = Vector(centre), Vector(facing).normalized()
        side = Vector((-n.y, n.x, 0)).normalized()
        stem = nk.smooth_path([p - nrm * 0.03, p.lerp(top, 0.34) + nrm * 0.053,
                               p.lerp(top, 0.72) - side * 0.046, top], 4)
        if a == 93:  # a short trail winding forward under the shoulder plates
            stem = nk.smooth_path([p - nrm * 0.034, (0.47, 0.071, 0.322), (0.541, -0.038, 0.33), top], 4)
        m = {"label": "Flowers", "group": "Flowers"}
        parts = [nk.stem(stem, 0.017, 0.011, mats, "M_Stem", f"Stem{i}", **m)]
        leaves = [(stem[at], (side * sign + Vector((0, 0, 0.54))).normalized(), n, 0.107, 0.061, 0.21, 0.34)
                  for at, sign in ((4, 1), (8, -1))]
        parts.append(nk.leaves(leaves, mats, "M_Leaf", f"FlowerLeaves{i}", thickness=0.007, steps=4, **m))
        parts += nk.flower(top, n, r, mats, petal, "M_Heart", f"Flower{i}", cup=0.34, twist=0.4 * i, steps=4, **m)
        flowers.append((p, parts))
    return flowers


def build_claws(mats: dict) -> dict:
    out = {}
    for s, side in ((1, "L"), (-1, "R")):
        for bone, x, y in (("frontpaw", 0.34, -0.38), ("hindpaw", 0.299, 0.37)):
            bms = [k.claw(sx((x + dx, y - 0.109, 0.069), s), sx((4.75 * dx, -1, -0.12), s),
                          0.109, 0.05, curl=0.33, rings=4) for dx in (-0.079, 0.0, 0.079)]
            bm = bms[0]
            for b in bms[1:]:
                nk.merge(bm, b)
            out[f"{bone}.{side}"] = [k.part(f"Claws{bone}{side}", bm, mats["M_Claw"], smooth=True, label="Claws")]
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.4, 0.48), (0, 0.1, 0.5), (0, -0.18, 0.52), (0, -0.32, 0.52), (0, -0.46, 0.48), (0, -0.82, 0.44)]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, TAIL)
TAILS = k.tail_bones(SPECS)
GROUND = 0.06
FLOOR = 0.02  # at the toe tips at rest


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Deep, slow breathing, the head swinging round to look, the tail swaying."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.4), 0),
        "spine": (1.2 * b, 0, 0),
        "chest": (-1.5 * b, -1.0 * math.sin(w + 0.4), 0),
        "neck": (2.0 * math.sin(w + 0.8), 0, 6.0 * math.sin(w - 0.3)),
        "head": (-2.5 * math.sin(2 * w + 1.3), 2.0 * math.sin(w + 0.2), 6.0 * math.sin(w - 0.6)),
    }
    for i, bone in enumerate(TAILS, start=1):
        rot[bone] = (2 * math.sin(w - 0.6 * i), 0, 7 * math.sin(w - 0.7 * i))
    loc = {"hips": (0.004 * math.sin(w + 0.4), 0, -0.005 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc, {"spine": 1.0 + 0.012 * b}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # a charge: head down, lunge forward with the whole weight, butt, overshoot, settle
    (0, {}, {}, {}),
    (10, {"hips": (4, 0, 0), "chest": (-4, 0, 0), "neck": (-6, 0, 0), "head": (-8, 0, 0), "tail.1": (10, 0, 0)},
     {"hips": (0, 0.05, -0.02)}, {}),
    (16, {"hips": (-3, 0, 0), "chest": (6, 0, 0), "neck": (12, 0, 0), "head": (14, 0, 0), "tail.1": (-12, 0, 0), "tail.2": (-8, 0, 0)},
     {"hips": (0, -0.08, -0.03)}, {}),
    (19, {"hips": (-4, 0, 0), "chest": (8, 0, 0), "neck": (14, 0, 0), "head": (6, 0, 0), "tail.1": (-14, 0, 0), "tail.2": (-12, 0, 0)},
     {"hips": (0, -0.09, -0.035)}, {"chest": 1.03}),
    (26, {"hips": (2, 0, 0), "chest": (-3, 0, 0), "neck": (-4, 0, 0), "head": (-6, 0, 0), "tail.2": (6, 0, 0), "tail.3": (8, 0, 0)},
     {"hips": (0, -0.01, -0.01)}, {}),
    (35, {"chest": (1, 0, 0), "head": (2, 0, 0), "tail.3": (-3, 0, 0)}, {"hips": (0, 0, 0.003)}, {}),
    (45, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    # Aim the knees back during the push so they keep bending the same way as
    # the hips pass over the planted hocks. Otherwise a paw can roll on impact.
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    push = k.smoothstep(10, 16, frame) * k.smoothstep(26, 19, frame)
    rot["thigh.L"] = rot["thigh.R"] = (14 * push, 0, 0)
    return rot, loc, scale


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-1, 0, 0), "chest": (-2, 0, 4), "neck": (-14, 0, 6), "head": (-12, 0, -8), "tail.1": (8, 0, 6)},
     {"hips": (0, 0.025, -0.04)}, {}),
    (9, {"hips": (-1, 0, 0), "chest": (-1, 0, 2), "neck": (-6, 0, 2), "head": (-4, 0, -3)}, {"hips": (0, 0.018, -0.03)}, {}),
    (15, {"chest": (2, 0, 0), "neck": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """A heavy, rolling trot, the low head swinging a little, the tail swaying."""
    rot, loc, scale = k.quad_walk(t, swing=0, fold=0, bob=0.009, sink=0.032, tail=TAILS, tail_swing=9, roll=5)
    # Start each reach with the wide front elbows forward and the hocks back.
    for side in "LR":
        rot["upperarm." + side] = (-16, 0, 0)
        rot["thigh." + side] = (16, 0, 0)
    rot["head"] = (rot["head"][0], 3 * math.sin(2 * math.pi * t), rot["head"][2] + 3 * math.sin(2 * math.pi * t - 0.5))
    return rot, loc, scale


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
            lift = 0.043 * math.sin(math.pi * phase) ** 2 if swing else 0.0
            foot = bones[name]
            target = foot.bone.head_local + Vector((0, -0.073 * forward, lift))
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
    body = k.soft_body("Thornbeast", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.79, ao=0.48, top=0.06, rich=0.36, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=0.2)
    face = build_face(body, mats)
    thorns, shoulders = build_thorns(body, mats)
    plates = build_plates(body, mats)
    flowers = build_flowers(body, mats)
    claws = build_claws(mats)
    rig = k.build_rig("Thornbeast", SPECS)
    k.skin_body(body, rig)
    nk.pin_region(body, lambda co: k.smoothstep(-0.415, -0.595, co.y), "head")
    # The broad soles follow their own paws all the way to the heel in the charge.
    for s, side in ((1, "L"), (-1, "R")):
        for sign, paw in ((-1, "frontpaw"), (1, "hindpaw")):
            nk.pin_region(body, lambda p: k.smoothstep(0.142, 0.038, p.z) if s * p.x > 0 and sign * p.y > 0 else 0,
                          f"{paw}.{side}")
    k.clean_weights(body)
    k.attach_parts(body, {"head": face, **claws})
    # All parts of a flower sway from its root. A chip rides the same bone as its plate.
    kd = KDTree(len(body.data.vertices))
    for v in body.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()
    for root, stalk in flowers:
        weights = k.weights_of(body, kd, root)
        for part in stalk:
            k.ride(part, weights)
    # The tall shoulder thorns straddle two moving regions. Following the
    # spine alone pulls their bases clear of the hide as the front paws lift.
    for thorn, root in shoulders.items():
        k.ride(thorn, k.weights_of(body, kd, root))
    rigid = nk.ride_heaviest(body, [t for t in thorns if t not in shoulders] + [pieces[0] for pieces in plates])
    for plate, *chips in plates:
        for chip in chips:
            k.ride(chip, {rigid[plate.name]: 1.0})
    clips(rig, body)
    groups = plates + [stalk for _, stalk in flowers] + list(claws.values())
    k.finish(TITAN_ID, a, body, rig, face + thorns + [p for group in groups for p in group])


main()
