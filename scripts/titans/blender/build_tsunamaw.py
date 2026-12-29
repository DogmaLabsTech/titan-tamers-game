"""Builds Tsunamaw (the huge whale sea monster, Splashfin's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_tsunamaw.py -- \
      --out assets/titans/tsunamaw.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the jaw surface check in water_kit.py. See docs/titan-bar.md.

From the card: a huge whale monster rising out of a breaking wave, teal blue on top with dark
spots, a green lower jaw, throat and belly, a giant mouth open wide (a dark red inside, a pink
tongue and a row of big white triangle teeth top and bottom), a small fierce eye above the
corner of the mouth, tan barnacles along its back and head, side flippers, a fin on its back and
a tail fluke rising behind. It stands in a ring of wave (one wavy sheet of water with white foam
at its foot and along its breaking crests, as Driplet's splash) that hides where its body meets
the ground. About 2.63 m tall (Splashfin, its stage before, is 1.76 m); front faces -Y.

Moves with weight, sampled on every frame; the wave ring and the body's foot inside it stay
still (a bone of their own and an unmoving `hips`), so nothing goes under the ground: `idle`
(3 s: a slow heave, the jaw working, the flippers paddling, the tail swaying), `attack` (1.8 s:
it rears back with the jaw gaping, then lunges down and snaps its teeth together), `hit` (0.8 s:
knocked back, the head rocking) and `walk` (1.2 s: surging forward through the water).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import water_kit as w  # noqa: E402

TITAN_ID = "tsunamaw"
PALETTE = {  # linear colour, roughness, metallic, emission
    "M_Iris": ((0.012, 0.034, 0.11), 0.75, 0.0, 0.0),
    "M_Pupil": ((0.002, 0.001, 0.019), 0.8, 0.0, 0.0),
    k.EYE_MATERIAL: ((1, 1, 1), 0.82, 0.0, 0.0),
    "M_Dark": ((0.003, 0.002, 0.016), 0.85, 0.0, 0.0),
    "M_Foam": ((0.61, 0.89, 0.83), 0.74, 0.0, 0.08),
    "M_Brow": ((0.011, 0.175, 0.113), 0.8, 0.0, 0.0),
    "M_Tooth": ((0.95, 0.78, 0.54), 0.75, 0.0, 0.32),
    "M_Shell": ((1, 1, 1), 0.85, 0.0, 0.0),
    "M_Fin": ((1, 1, 1), 0.82, 0.0, 0.0),
    "M_Tongue": ((1, 1, 1), 0.72, 0.0, 0.0),
    "M_Splash": ((1, 1, 1), 0.78, 0.0, 0.0),
}
DEEP = Vector((0.006, 0.024, 0.105))
TEAL = Vector((0.003, 0.097, 0.135))
MINT = Vector((0.048, 0.235, 0.091))
INK = Vector((0.003, 0.001, 0.016))
FLIPPER = [(0.4, -0.15, 1.1), (0.64, -0.28, 1.0), (0.88, -0.38, 0.88)]  # bone pivots
TAIL = [((0.0, 0.5, 0.5), 0.26), ((0.0, 0.8, 0.78), 0.17), ((0.0, 0.95, 1.12), 0.11), ((0.0, 1.0, 1.42), 0.065)]
UP = Vector((0, 0, 1))
STEP = k.smoothstep


# ---- 1. the soft body ------------------------------------------------------------------------
# Cross sections running out from the throat, over the rolled lip, round the crown and down
# the back. Each row describes half a loop, from the midline above the mouth to the chin.
# Column 4 is the mouth corner. Keeping that crease through the whole sculpt gives the two
# jaws room to move, and lets the paint follow the lips all the way round to the hinge.
SECTIONS = [
    [(0, -0.46, 1.81), (0.10, -0.46, 1.80), (0.18, -0.47, 1.78), (0.23, -0.47, 1.74), (0.24, -0.48, 1.69),
     (0.22, -0.47, 1.64), (0.17, -0.47, 1.61), (0.09, -0.46, 1.59), (0, -0.46, 1.58)],
    [(0, -0.56, 1.92), (0.16, -0.56, 1.91), (0.28, -0.57, 1.86), (0.35, -0.58, 1.79), (0.37, -0.58, 1.70),
     (0.35, -0.57, 1.61), (0.28, -0.56, 1.53), (0.16, -0.56, 1.49), (0, -0.56, 1.48)],
    [(0, -0.92, 2.02), (0.20, -0.91, 2.01), (0.36, -0.86, 1.96), (0.43, -0.79, 1.85), (0.445, -0.69, 1.71),
     (0.43, -0.77, 1.57), (0.36, -0.84, 1.47), (0.20, -0.90, 1.42), (0, -0.91, 1.41)],
    [(0, -1.30, 2.08), (0.235, -1.265, 2.06), (0.416, -1.13, 2.00), (0.49, -0.91, 1.875), (0.505, -0.75, 1.735),
     (0.49, -0.90, 1.565), (0.42, -1.11, 1.455), (0.235, -1.24, 1.40), (0, -1.28, 1.39)],
    [(0, -1.435, 2.09), (0.26, -1.39, 2.07), (0.475, -1.23, 2.01), (0.55, -0.95, 1.855), (0.548, -0.77, 1.75),
     (0.55, -0.94, 1.565), (0.48, -1.21, 1.44), (0.26, -1.365, 1.395), (0, -1.405, 1.385)],
    [(0, -1.49, 2.15), (0.29, -1.448, 2.13), (0.515, -1.27, 2.06), (0.61, -0.97, 1.885), (0.585, -0.755, 1.76),
     (0.61, -0.95, 1.535), (0.52, -1.25, 1.40), (0.29, -1.41, 1.35), (0, -1.45, 1.34)],
    [(0, -1.47, 2.33), (0.31, -1.42, 2.31), (0.56, -1.24, 2.23), (0.66, -0.94, 2.02), (0.64, -0.715, 1.77),
     (0.67, -0.89, 1.46), (0.56, -1.20, 1.29), (0.31, -1.37, 1.19), (0, -1.41, 1.17)],
    [(0, -1.31, 2.51), (0.33, -1.26, 2.48), (0.57, -1.10, 2.37), (0.705, -0.78, 2.13), (0.705, -0.57, 1.77),
     (0.695, -0.71, 1.39), (0.56, -0.98, 1.18), (0.31, -1.15, 1.075), (0, -1.19, 1.06)],
    [(0, -0.94, 2.585), (0.33, -0.91, 2.54), (0.59, -0.77, 2.39), (0.74, -0.52, 2.12), (0.746, -0.36, 1.73),
     (0.71, -0.48, 1.33), (0.565, -0.70, 1.10), (0.32, -0.85, 1.00), (0, -0.89, 0.98)],
    [(0, -0.52, 2.54), (0.34, -0.49, 2.48), (0.60, -0.41, 2.30), (0.755, -0.25, 2.01), (0.79, -0.13, 1.62),
     (0.755, -0.24, 1.23), (0.605, -0.47, 0.94), (0.34, -0.62, 0.82), (0, -0.66, 0.79)],
    [(0, -0.10, 2.38), (0.35, -0.075, 2.285), (0.60, -0.02, 2.10), (0.76, 0.055, 1.81), (0.81, 0.10, 1.435),
     (0.785, 0.02, 1.04), (0.64, -0.20, 0.68), (0.36, -0.42, 0.47), (0, -0.49, 0.42)],
    [(0, 0.25, 2.05), (0.33, 0.27, 1.98), (0.57, 0.32, 1.8), (0.73, 0.375, 1.51), (0.805, 0.38, 1.15),
     (0.785, 0.295, 0.76), (0.64, 0.09, 0.39), (0.37, -0.14, 0.145), (0, -0.22, 0.075)],
    [(0, 0.56, 1.59), (0.31, 0.565, 1.54), (0.54, 0.59, 1.405), (0.705, 0.625, 1.18), (0.77, 0.63, 0.89),
     (0.735, 0.555, 0.58), (0.58, 0.40, 0.29), (0.32, 0.205, 0.071), (0, 0.13, 0.012)],
    [(0, 0.81, 1.14), (0.275, 0.80, 1.11), (0.475, 0.8, 1.015), (0.60, 0.805, 0.862), (0.655, 0.8, 0.668),
     (0.62, 0.74, 0.445), (0.49, 0.64, 0.235), (0.28, 0.52, 0.087), (0, 0.48, 0.042)],
    [(0, 0.95, 0.842), (0.19, 0.942, 0.822), (0.335, 0.929, 0.75), (0.435, 0.921, 0.65), (0.47, 0.915, 0.54),
     (0.43, 0.894, 0.415), (0.33, 0.84, 0.292), (0.185, 0.79, 0.197), (0, 0.76, 0.16)],
    [(0, 1.005, 0.637), (0.10, 1, 0.625), (0.175, 0.99, 0.587), (0.23, 0.987, 0.536), (0.25, 0.983, 0.475),
     (0.23, 0.974, 0.405), (0.18, 0.96, 0.34), (0.10, 0.939, 0.298), (0, 0.93, 0.285)],
]


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


def spline(points, t, mirror=False):
    """Catmull-Rom, with a horizontal tangent where the two halves meet."""
    i = min(int(t), len(points) - 2)
    b, c = Vector(points[i]), Vector(points[i + 1])
    a = Vector(points[i - 1]) if i else (sx(c, -1) if mirror else b)
    d = Vector(points[i + 2]) if i + 2 < len(points) else (sx(b, -1) if mirror else c)
    f = t - i
    return b + 0.5 * f * ((c - a) + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))


def skin_point(u, v, s=1):
    p = spline([spline(row, u, True) for row in SECTIONS], v)
    # Push out a cheek behind the socket. Its front plane turns the eyes towards the bite.
    cheek = math.exp(-((u - 3.13) / 0.91) ** 2 - ((v - 7.49) / 1.24) ** 2)
    p.x += min(1, u) * 0.145 * cheek
    p.z += 0.041 * STEP(2.7, 0, u) * STEP(5, 8, v) * STEP(11, 8, v)
    return sx(p, s)


def bridge(bm, rows):
    for a, b in zip(rows, rows[1:]):
        for j in range(len(a)):
            bm.faces.new((a[j - 1], a[j], b[j], b[j - 1]))


def sculpt():
    bm = bmesh.new()
    rows, coords = [], []
    for j in range(4 * (len(SECTIONS) - 1) + 1):
        v = j / 4
        row = []
        for i in range(64):
            u = min(i, 64 - i) / 4
            row.append(bm.verts.new(skin_point(u, v, 1 if i <= 32 else - 1)))
            coords.append((u, v))
        rows.append(row)
    bridge(bm, rows)
    for row, centre, v in [(rows[0], (0, -0.435, 1.69), -1), (rows[-1], (0, 1.014, 0.46), 16)]:
        pole = bm.verts.new(centre)
        coords.append((4, v))
        for i in range(len(row)):
            bm.faces.new((row[i - 1], row[i], pole))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new("Tsunamaw")
    bm.to_mesh(mesh)
    bm.free()
    body = k.link("Tsunamaw", mesh)
    labels = mesh.attributes.new(k.PART_ATTR, "INT", "POINT")
    for i, (u, v) in enumerate(coords):
        name = "Mouth" if v < 4 else "Body" if v >= 9 else "Head" if u < 4 else "Jaw"
        labels.data[i].value = k.part_id(name, "soft")
    return body, coords


# ---- 2. paint --------------------------------------------------------------------------------
def paint_body(body, coords):
    mesh = body.data
    mesh.color_attributes.new(k.BODY_COLOURS, "FLOAT_COLOR", "POINT")
    masks = mesh.color_attributes.new(k.BODY_MASKS, "FLOAT_COLOR", "POINT")
    base = mesh.color_attributes[k.BODY_COLOURS]
    for i, (u, v) in enumerate(coords):
        # A midnight throat, plum palate, warm corners and a thin ink line at the lip.
        if v < 4.5:
            c = INK.lerp(Vector((0.191, 0.014, 0.046)), STEP(0.05, 1.7, v))
            c = c.lerp(Vector((0.58, 0.079, 0.038)), STEP(1.6, 3.75, v) * STEP(2, 3.9, 4 - abs(4 - u)))
            c = c.lerp(INK, STEP(3.94, 4.22, v))
        else:
            c = TEAL.lerp(DEEP, STEP(6.7, 11, v) * 0.92)
            c = c.lerp(Vector((0.027, 0.235, 0.155)), STEP(2.6, 0.9, u) * STEP(8.6, 5.6, v))
            green = MINT.lerp(Vector((0.007, 0.062, 0.075)), STEP(5.5, 8.2, v) * 0.79)
            c = c.lerp(green, STEP(3.87, 4.17 + 2.5 * STEP(7, 12, v), u))
            c *= 0.24 + 0.76 * STEP(4.5, 5.3, v)
            shadow = ((u - 2.65) / 0.64) ** 2 + ((v - 6.56) / 0.76) ** 2
            c = c.lerp(Vector((0.009, 0.016, 0.078)), STEP(1.3, 0.44, shadow) * 0.64)
        base.data[i].color = (*c, 1)
        spots = STEP(6.95, 7.91, v) * STEP(14, 11, v) * STEP(5.8, 4.8, u)
        snout = STEP(2.4, 1.2, u) * STEP(5.3, 6.7, v) * STEP(8.4, 7.2, v)
        fold = STEP(4.5, 6, u) * STEP(0.43, 0.08, abs(v - 6.77))
        masks.data[i].color = (spots, snout, fold, 1)


def shade(sh: k.Shader) -> None:
    # A dark, shallow fold follows the underside of the jaw.
    sh.tint(sh.masks[2], (0.001, 0.002, 0.021), 1)
    sh.add_height(sh.masks[2], -0.005)
    sh.spots(sh.masks[0], 0.299, 0.228, (0.001, 0.009, 0.042), bump=0.001, seed_scale=(1, 0.87, 1.16))
    sh.spots(sh.masks[0], 0.186, 0.166, (0.039, 0.253, 0.145), amount=0.84, seed_scale=(1, 1.25, 0.91))
    sh.tint(sh.masks[1], (0.148, 0.304, 0.059), 0.66)
    sh.add_glow(sh.masks[1], (0.09, 0.254, 0.13))
    for x, z, a, b, angle in [(-0.18, 2.44, 0.105, 0.033, 12), (-0.04, 2.458, 0.031, 0.021, 0), (0.27, 2.412, 0.049, 0.022, -19)]:
        mark = sh.oval((x, -1.3, z), (0, -1, 0), (a, b), turn=angle, soft=0.32)
        sh.tint(mark, (0.68, 0.414, 0.127), 0.9)
        sh.add_glow(mark, (0.54, 0.33, 0.05))
    for s in (-1, 1):
        # Small paired flecks above the cheek, a longer spot behind the hinge.
        for y, z, w, h, angle in [(-0.73, 2.352, 0.046, 0.031, -36), (-0.638, 2.275, 0.022, 0.019, -35),
                                   (-0.515, 1.8, 0.036, 0.064, 28), (-0.56, 1.677, 0.022, 0.03, 22)]:
            mark = sh.oval((0, y, z), (s, 0, 0), (w, h), turn=s * angle, soft=0.31)
            outside = sh.ramp(sh.math("MULTIPLY", s, sh.comp(0)), 0.45, 0.52)
            sh.tint(sh.math("MULTIPLY", outside, mark), (0.022, 0.208, 0.13) if z > 2 else (0.002, 0.036, 0.063), 0.95)
    sh.noise(1.0, size=0.22, amount=0.085, stretch=(1, 1.3, 1))
    sh.noise(1.0, size=0.044, amount=0.032, depth=0.00048)


# ---- 3. hard parts ---------------------------------------------------------------------------
def loft(name, rings, mat, label, smooth=True):
    """Join a series of painted cross sections, closing both ends."""
    bm = bmesh.new()
    colours, rows = {}, []
    for ring in rings:
        row = []
        for p, c in ring:
            v = bm.verts.new(p)
            colours[v] = c
            row.append(v)
        rows.append(row)
    bridge(bm, rows)
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1][::-1])
    return k.part(name, bm, mat, smooth=smooth, colours=colours, label=label)


def tooth(bvh, mats, s, u, lower, width, length):
    # Root each tooth just inside the rolled edge. The broad base rounds into a short point.
    air = skin_point(u, 3.32, s)
    way = UP if lower else - UP
    root, _ = w.gape_surface(bvh, air + way * 0.065, -way)
    across = (skin_point(u + 0.05, 3.32, s) - skin_point(u - 0.05, 3.32, s)).normalized()
    across.z = 0
    across.normalize()
    depth = UP.cross(across)
    rings = []
    for t, r, colour in [(-0.23, 0.76, (0.42, 0.18, 0.13)), (0.06, 1, (0.73, 0.46, 0.28)),
                         (0.32, 0.91, (1, 1, 0.95)), (0.88, 0.30, (1, 0.96, 0.76)), (1, 0.09, (1, 0.91, 0.59))]:
        centre = root + way * (length * t) + Vector((0, -0.014 * t, 0))
        rings.append([(centre + width * r * (across * math.cos(a) + depth * 0.74 * math.sin(a)), colour)
                      for a in (i * math.tau / 8 for i in range(8))])
    return loft(f"Tooth{s}_{u}", rings, mats["M_Tooth"], "Teeth")


def build_face(body, mats):
    bvh = k.body_bvh(body)
    head, jaw, creases = [], [], []
    for s in (-1, 1):
        start = Vector((0, -0.54, 2.08))
        eye = skin_point(2.77, 6.59, s)
        head += k.cartoon_eye(bvh, start, eye - start, mats, s, size=(0.119, 0.112),
                              lid_width=0.024, slant=24, segs=32)
        p, n = bvh.find_nearest(skin_point(1.32, 5.98, s))[:2]
        rot = k.frame_to(n, Vector()).to_3x3() @ Matrix.Rotation(-s * 0.67, 3, 'Z')
        hole = k.ellipsoid(p, Vector((0.069, 0.027, 0.016)), (14, 7), rot)
        head.append(k.part("Nostril" + str(s), hole, mats["M_Dark"], label="Nostril", smooth=True))
        # A tapering, two-tone brow and the little crease swept back from the gape.
        for name, points, radius, mat in [
                ("Brow", [(2.19, 6.17), (2.08, 6.57), (2.10, 6.97), (2.26, 7.32), (2.52, 7.58)], 0.026, "M_Brow"),
                ("Crease", [(4, 4.28), (4.03, 5.03), (4, 5.66), (3.92, 6.18), (3.8, 6.53)], 0.013, "M_Dark")]:
            line = []
            widths = []
            step = 3 if name == "Crease" else 1
            for i in range(0, 13, step):
                u, v = spline(points, i / 3)
                line.append(bvh.find_nearest(skin_point(u, v, s))[0])
                widths.append(radius * (0.09 + 0.91 * math.sin(math.pi * i / 12)))
            stroke = k.tube(line, widths, sides=7)
            target = creases if name == "Crease" else head
            target.append(k.part(name + str(s), stroke, mats[mat], label=name, smooth=True))
        for i, u in enumerate((0.32, 0.96, 1.61, 2.18, 2.66)):
            head.append(tooth(bvh, mats, s, u, False, (0.069, 0.065, 0.075, 0.062, 0.056)[i],
                              (0.133, 0.126, 0.174, 0.128, 0.11)[i]))
        for i, u in enumerate((0.38, 1.12, 1.87, 2.48)):
            jaw.append(tooth(bvh, mats, s, 8 - u, True, (0.071, 0.074, 0.073, 0.06)[i],
                             (0.119, 0.134, 0.155, 0.114)[i]))
    # The tongue arches out of the throat, its centre dipped into two rounded lobes.
    tongue = k.ellipsoid(Vector(), Vector((0.33, 0.347, 0.133)), (32, 16))
    colours = {}
    for v in tongue.verts:
        x, y, z = v.co
        groove = STEP(0.052, 0, abs(x + 0.035)) * STEP(0.20, -0.15, y)
        v.co.z += 1.462 + 0.12 * y - 0.021 * groove
        v.co.y -= 0.885
        c = Vector((0.158, 0.004, 0.025)).lerp(Vector((0.67, 0.053, 0.029)), STEP(0.26, -0.18, y))
        colours[v] = c * (1 - 0.52 * groove)
    jaw.append(k.part("Tongue", tongue, mats["M_Tongue"], label="Tongue", smooth=True, colours=colours))
    return {"head": head, "jaw": jaw, "skin": creases}


def barnacle(bvh, u, v, s, r, mat):
    p, n = bvh.find_nearest(skin_point(u, v, s))[:2]
    frame = k.frame_to(n, p)
    rings = []
    for z, size, c in [(-0.36, 1, INK), (0.06, 1, (0.39, 0.143, 0.068)), (0.63, 0.73, (0.80, 0.416, 0.19)),
                       (0.76, 0.56, (0.94, 0.674, 0.352)), (0.68, 0.34, (0.72, 0.412, 0.175)), (0.42, 0.26, INK)]:
        ring = []
        for i in range(8):
            a = math.tau * i / 8 + u
            radial = size * (1 + 0.096 * math.sin(3 * a))
            point = frame @ (r * Vector((radial * math.cos(a), radial * 0.91 * math.sin(a), z)))
            ring.append((point, Vector(c) * (0.79 if i % 2 else 1)))
        rings.append(ring)
    return loft("Barnacle", rings, mat, "Barnacles", smooth=False)


def fin(name, path, wide, thick, mat):
    rings = []
    # The long blades of the paddles need a smoother sweep than the shorter fins.
    paddle = name == "Flipper"
    steps, sides = (2, 18) if paddle else (1, 14)
    for j in range(steps * (len(path) - 1) + 1):
        t = j / steps
        centre = spline([p for p, _, _ in path], t)
        w, h = spline([(w, h) for _, w, h in path], t)
        ring = []
        for i in range(sides):
            a = math.tau * i / sides
            p = centre + wide * (w * math.cos(a)) + thick * (h * math.sin(a))
            c = Vector((0.055, 0.163, 0.367)).lerp(Vector((0.082, 0.372, 0.39)), abs(math.sin(a)))
            c = c.lerp(Vector((0.15, 0.46, 0.255)), STEP(0.18, 0.94, math.cos(a)) * 0.65)
            if paddle:
                c *= 0.69 + 0.31 * STEP(4.9, 1.3, t)
            ring.append((p, c))
        rings.append(ring)
    return loft(name, rings, mat, name)


def paddle_spots(arm, path, s, mat):
    """Three little spots sunk into the paddle, each following its local slope."""
    bvh = k.body_bvh(arm)
    spots = []
    for t, angle, radius in [(1.9, 0.63, 0.047), (2.41, -0.18, 0.028), (3.52, 0.51, 0.036)]:
        inside = spline([p for p, _, _ in path], t)
        p, n = k.surface(bvh, inside, (0.68 * s, 0.21 - angle, 0.71 + 0.28 * angle))
        rot = k.frame_to(n, Vector()).to_3x3() @ Matrix.Rotation(-s * 0.43, 3, 'Z')
        spot = k.ellipsoid(p, Vector((radius, radius * 0.81, 0.009)), (12, 6), rot)
        colours = {v: (0.016, 0.06, 0.151) for v in spot.verts}
        spots.append(k.part("Spot", spot, mat, label="Flipper", smooth=True, colours=colours))
    return spots


def build_back(body, mats):
    bvh = k.body_bvh(body)
    out = {"body": [], "tail.3": [], "spine": []}
    for s in (-1, 1):
        for u, v, r in [(0.86, 7.48, 0.064), (1.7, 7.9, 0.085), (1.95, 8.45, 0.049), (2.5, 9, 0.097), (2.94, 9.48, 0.051),
                        (2.21, 9.82, 0.066), (3.32, 10.45, 0.076), (3.65, 11.04, 0.044),
                        (5.38, 5.85, 0.04), (5.86, 6.15, 0.053), (7.43, 6.02, 0.039)]:
            out["body"].append(barnacle(bvh, u, v + 0.095 * s, s, r, mats["M_Shell"]))
        paddle = [((0.54 * s, -0.19, 1.25), 0.125, 0.09), ((0.756 * s, -0.24, 1.235), 0.212, 0.111),
                  ((0.896 * s, -0.31, 1.11), 0.234, 0.106), ((1.027 * s, -0.398, 0.934), 0.212, 0.088),
                  ((1.13 * s, -0.47, 0.782), 0.153, 0.065), ((1.20 * s, -0.48, 0.705), 0.074, 0.04),
                  ((1.24 * s, -0.472, 0.673), 0.022, 0.012)]
        arm = fin("Flipper", paddle, Vector((0, -0.96, 0.28)), Vector((0.68 * s, 0.21, 0.71)), mats["M_Fin"])
        side = "L" if s > 0 else "R"
        out[f"upperarm.{side}"] = [arm] + paddle_spots(arm, paddle, s, mats["M_Fin"])
        fluke = [((-0.055 * s, 1, 1.42), 0.115, 0.082), ((0.155 * s, 1.04, 1.46), 0.157, 0.088),
                 ((0.31 * s, 1.11, 1.54), 0.159, 0.077), ((0.49 * s, 1.19, 1.635), 0.129, 0.058),
                 ((0.622 * s, 1.27, 1.755), 0.081, 0.039), ((0.70 * s, 1.34, 1.84), 0.014, 0.009)]
        out["tail.3"].append(fin("Fluke", fluke, Vector((0, 0.56, 0.83)), Vector((0, -0.83, 0.56)), mats["M_Fin"]))
    dorsal = [((0, 0.11, 1.63), 0.33, 0.118), ((0, 0.43, 1.756), 0.278, 0.103),
              ((0, 0.638, 1.91), 0.21, 0.075), ((0, 0.83, 2.025), 0.129, 0.056),
              ((0, 0.963, 2.07), 0.062, 0.035), ((0, 1.01, 2.075), 0.018, 0.015)]
    out["spine"].append(fin("Dorsal", dorsal, Vector((0, -0.55, 0.835)), Vector((1, 0, 0)), mats["M_Fin"]))
    stem = [((0, 0.60, 0.55), 0.27, 0.28), ((0, 0.89, 0.79), 0.23, 0.213), ((0, 1.01, 1.04), 0.17, 0.165),
            ((0, 1.025, 1.29), 0.119, 0.128), ((0, 1.015, 1.44), 0.102, 0.10)]
    out["hips"] = [fin("Tail stem", stem, Vector((1, 0, 0)), Vector((0, -0.95, 0.32)), mats["M_Fin"])]
    out["wave"] = wave(mats)
    return out


def wave(mats):
    """One breaking wave. The foot spreads flat, then the wall curls out over itself.
    Sweep the foam sideways as it rises, so the reflections lean with the current."""
    bm = bmesh.new()
    colours, rows = {}, []
    dark = Vector((0.014, 0.087, 0.201))
    sea = Vector((0.002, 0.178, 0.242))
    ice = Vector((0.22, 0.713, 0.658))
    white = Vector((0.74, 0.98, 0.96))
    spray = []
    for i in range(128):
        a = i * math.tau / 128
        crest = 0.5 + 0.29 * math.cos(4 * a - 0.46) + 0.21 * math.sin(7 * a + 0.78)
        foam = 0.5 + 0.3 * math.sin(21 * a) + 0.2 * math.sin(34 * a + 1.5)
        h = 0.505 + 0.309 * crest + 0.045 * math.cos(a)
        lip = 0.954 + 0.191 * crest
        surge = abs(math.sin(a)) ** 5
        r = 1.34 + 0.58 * surge + 0.871 * max(0, -math.cos(a)) ** 4 + 0.118 * math.cos(5 * a + 0.8) + 0.071 * math.sin(9 * a)
        # Pull the trailing wash in under the tail so it fits the iPad fight view.
        # Only the outer skirt sweeps round this far. Leave the breaking crest alone.
        sweep = 0.226
        r -= 0.65 * max(0, r - 1.25) * STEP(0.22, 0.80, -math.cos(a + sweep))
        lift = 0.46 * surge * (0.62 - 0.38 * math.cos(6 * a - 0.4)) + 0.23 * max(0, -math.cos(a)) ** 6
        streak = max(0, math.cos(17 * a + 1.1 * math.sin(7 * a))) ** 4
        wash = sea.lerp(ice, 0.98 * streak)
        curl = 0.066 + 0.128 * foam
        profile = [
            (0.42, 0.006, dark), (0.935, 0.008, dark), (r - 0.124, 0.028 + 0.43 * lift, dark), (r, 0.08 + lift, ice),
            (r - 0.063, 0.104 + 0.91 * lift, white), (r - 0.117, 0.115 + 0.59 * lift, dark), (1.049, 0.158, wash),
            (0.961, h * 0.405, sea.lerp(ice, streak)), (0.937, h * 0.61, sea.lerp(ice, 0.53 * streak)), (lip - 0.046, h - 0.117, wash),
            (lip + 0.033, h - 0.114, sea), (lip + curl * 0.78, h - 0.12 - 0.048 * foam, ice),
            (lip + curl, h - 0.063, white), (lip + curl * 0.77, h + 0.028 * foam, white),
            (lip + 0.02, h + 0.052 * foam, white), (lip - 0.056, h - 0.034, ice),
            (lip - 0.111, h - 0.109, wash), (0.72, h * 0.44, sea), (0.42, 0.15, dark)]
        row = []
        for j, (radius, z, c) in enumerate(profile):
            angle = a + sweep * STEP(10, 5, j)
            p = Vector((math.sin(angle) * radius, 0.12 - math.cos(angle) * radius, z))
            vertex = bm.verts.new(p)
            row.append(vertex)
            colours[vertex] = c
        rows.append(row)
        if i % 8 in (0, 2):
            # The scallops run over the lip with a few smaller bubbles on their leading edge.
            size = (0.069 if i % 8 else 0.105) * (0.82 + 0.33 * foam)
            at = row[12].co + Vector((math.sin(a), -math.cos(a), 0.27)) * (-0.012)
            cap = k.ellipsoid(at, Vector((size, size, size * 0.85)), (9, 5))
            spray.append(k.part("Foam", cap, mats["M_Foam"], label="Foam", smooth=True))
    bridge(bm, rows + [rows[0]])
    return [k.part("Surf", bm, mats["M_Splash"], label="Wave", smooth=True, colours=colours)] + spray


def skin(body, coords, rig, groups):
    """Carry each tooth row and eye socket rigidly. Share the bend across the hinge and back."""
    body.parent = rig
    body.modifiers.new("Bones", "ARMATURE").object = rig
    for bone in rig.data.bones:
        body.vertex_groups.new(name=bone.name)
    for i, (_, v) in enumerate(coords):
        z = body.data.vertices[i].co.z
        jaw = STEP(2.0, 1.47, z)
        face = STEP(10.6, 6.35, v) * STEP(-0.27, -0.75, body.data.vertices[i].co.y)
        neck = STEP(1.43, 1.95, z)
        chest = STEP(0.92, 1.43, z)
        spine = STEP(0.36, 0.92, z)
        weights = {"head": face * (1 - jaw), "jaw": face * jaw, "neck": (1 - face) * neck,
                   "chest": (1 - face) * (chest - neck), "spine": (1 - face) * (spine - chest),
                   "hips": (1 - face) * (1 - spine)}
        for bone, weight in weights.items():
            if weight:
                body.vertex_groups[bone].add([i], weight, "REPLACE")
    k.attach_parts(body, groups)
    # The long paddles and the rising tail span several of the original bones.
    for side in ("L", "R"):
        for arm in groups[f"upperarm.{side}"]:
            fore = arm.vertex_groups.new(name=f"forearm.{side}")
            for v in arm.data.vertices:
                f = STEP(0.74, 1.08, abs(v.co.x))
                fore.add([v.index], f, "REPLACE")
                arm.vertex_groups[f"upperarm.{side}"].add([v.index], 1 - f, "REPLACE")
    stem = groups["hips"][0]
    for bone in TAIL_BONES:
        stem.vertex_groups.new(name=bone)
    for v in stem.data.vertices:
        w = [1] + [STEP(h - 0.155, h + 0.155, v.co.z) for h in (0.67, 0.928, 1.18)] + [0]
        for i, bone in enumerate(["hips"] + TAIL_BONES):
            stem.vertex_groups[bone].add([v.index], w[i] - w[i + 1], "REPLACE")


# ---- 4. skeleton -----------------------------------------------------------------------------
SPECS = [
    ("root", (0, 0, 0), (0, 0.25, 0), None),
    ("wave", (0, 0, 0), (0, 0, 0.3), "root"),  # the wave ring: never moves
    ("hips", (0, 0.05, 0.05), (0, 0.0, 0.62), "root"),  # the body's foot in the water: never moves
    ("spine", (0, 0.0, 0.62), (0, -0.05, 1.15), "hips"),
    ("chest", (0, -0.05, 1.15), (0, -0.15, 1.55), "spine"),
    ("neck", (0, -0.05, 1.55), (0, -0.15, 1.85), "chest"),
    ("head", (0, -0.2, 1.88), (0, -1.4, 2.35), "neck"),
    ("jaw", (0, -0.2, 1.6), (0, -1.25, 1.1), "neck"),
]
for _s, _side in ((1, "L"), (-1, "R")):
    SPECS += [(f"upperarm.{_side}", tuple(sx(FLIPPER[0], _s) - Vector((0.12 * _s, 0, 0))), tuple(sx(FLIPPER[1], _s)), "spine"),
              (f"forearm.{_side}", tuple(sx(FLIPPER[1], _s)), tuple(sx(FLIPPER[2], _s) + Vector((0.08 * _s, -0.03, -0.05))), f"upperarm.{_side}")]
SPECS += [(f"tail.{i + 1}", TAIL[i][0], TAIL[i + 1][0], "hips" if i == 0 else f"tail.{i}") for i in range(len(TAIL) - 1)]
TAIL_BONES = k.tail_bones(SPECS)
STANCE = {"chest": (0, 0, 0), "head": (2, 0, 0), "jaw": (3, 0, 0)}  # the card's look: head up, jaws gaping


def stanced(rot: dict) -> dict:
    """The pose with the card's held gape added (axis by axis)."""
    out = dict(rot)
    for bone, angles in STANCE.items():
        out[bone] = tuple(a + b for a, b in zip(angles, out.get(bone, (0, 0, 0))))
    return out


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """A slow heave, the jaw working, the flippers paddling, the tail swaying."""
    wv = 2 * math.pi * t
    b = math.sin(wv)
    rot = {
        "spine": (2.0 * b, 0, 2.0 * math.sin(wv - 0.5)),
        "chest": (2.5 * math.sin(wv - 0.4), 0, 1.5 * math.sin(wv - 0.9)),
        "head": (-3.0 * math.sin(wv - 0.8), 2.0 * math.sin(wv), 2.0 * math.sin(wv - 1.2)),
        "jaw": (5.0 * math.sin(2 * wv), 0, 0),
    }
    for s, side in ((1, "L"), (-1, "R")):
        rot[f"upperarm.{side}"] = (10 * math.sin(wv + 0.5 * s), 0, 0)
        rot[f"forearm.{side}"] = (8 * math.sin(wv - 0.6 + 0.5 * s), 0, 0)
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (5 * math.sin(wv - 0.6 * i), 0, 6 * math.sin(wv - 0.5 * i))
    return stanced(rot), {}, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # rear back gaping, then lunge down in a great bite, slam shut, settle
    (0, {}, {}, {}),
    (16, {"spine": (-5, 0, 0), "chest": (-4, 0, 0), "head": (-5, 0, 0), "jaw": (18, 0, 0),
          "upperarm.L": (0, 0, 20), "upperarm.R": (0, 0, -20)}, {}, {"chest": .916}),
    (24, {"spine": (12, 0, 0), "chest": (14, 0, 0), "head": (10, 0, 0), "jaw": (10, 0, 0),
          "upperarm.L": (0, 0, -15), "upperarm.R": (0, 0, 15)}, {}, {}),
    (28, {"spine": (14, 0, 0), "chest": (16, 0, 0), "head": (8, 0, 0), "jaw": (-7, 0, 0),
          "upperarm.L": (0, 0, -18), "upperarm.R": (0, 0, 18)}, {}, {}),
    (38, {"spine": (5, 0, 0), "chest": (5, 0, 0), "head": (4, 0, 0), "jaw": (-6, 0, 0)}, {}, {}),
    (46, {"spine": (-1, 0, 0), "head": (-1, 0, 0), "jaw": (2, 0, 0)}, {}, {}),
    (54, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.1": (3.0, -0.6, -1.0), "tail.2": (4.5, -0.6, -1.0), "tail.3": (6.0, -0.5, -0.8)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return stanced(k.follow(rot, ATTACK_KEYS, frame, "spine", TAIL_FOLLOW)), loc, scale


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"spine": (-6, 0, 3), "chest": (-8, 0, 5), "head": (-12, 0, -8), "jaw": (10, 0, 0)}, {}, {}),
    (9, {"spine": (-3, 0, 1), "chest": (-4, 0, 2), "head": (-4, 0, -3), "jaw": (4, 0, 0)}, {}, {}),
    (16, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return stanced(k.follow(rot, HIT_KEYS, frame, "spine", TAIL_FOLLOW)), loc, scale


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """Surging forward through the water: the body rolling forward and back, the flippers pulling
    together, the tail beating."""
    wv = 2 * math.pi * t
    rot = {
        "spine": (6 * math.sin(wv), 0, 0),
        "chest": (4 * math.sin(wv - 0.5), 0, 0),
        "head": (-5 * math.sin(wv - 1.0), 0, 0),
        "jaw": (3 * math.sin(wv - 1.4), 0, 0),
    }
    for s, side in ((1, "L"), (-1, "R")):
        rot[f"upperarm.{side}"] = (25 * math.sin(wv), 0, 8 * s * math.cos(wv))
        rot[f"forearm.{side}"] = (15 * math.sin(wv - 0.7), 0, 0)
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (10 * math.sin(wv - 0.7 * i), 0, 0)
    return stanced(rot), {}, {}


def clips(rig) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body, coords = sculpt()
    paint_body(body, coords)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=.83, ao=.38, top=.07, rich=.36, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=.13)
    groups = build_face(body, mats)
    for bone, pieces in build_back(body, mats).items():
        groups.setdefault(bone, []).extend(pieces)
    parts = [p for pieces in groups.values() for p in pieces]
    rig = k.build_rig("Tsunamaw", SPECS)
    skin(body, coords, rig, groups)
    clips(rig)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
