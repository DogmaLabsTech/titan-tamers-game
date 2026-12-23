"""Gym furniture. Run in headless Blender with
blender -b --factory-startup -P scripts/battle/blender/build_gym_arenas.py --
    --out assets/battle/arena --blend-dir <scratch> [--only first] [--sheet]

Metres, Z up, fronts looking down -Y. Each builder draws into one piece.
Paint is linear RGB. ! marks luminous enamel. Alpha carries visibility, never opacity.
"""

import argparse
import sys
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
from random import Random

import bmesh
import bpy
from mathutils import Matrix
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

I = Matrix.Identity(3)


def X(a):
    return Matrix.Rotation(a, 3, "X")


def Y(a):
    return Matrix.Rotation(a, 3, "Y")


def Z(a):
    return Matrix.Rotation(a, 3, "Z")


FRONT = X(pi / 2)
ORIGIN = (0, 0, 0)
SIDES = (-1, 1)
parts = []


def angles(n, phase=0):
    return [phase + tau * i / n for i in range(n)]


def solid(vertices, faces, color, bevel=0, weighted=False):
    bm = bmesh.new()
    verts = [bm.verts.new(v) for v in vertices]
    for f in faces:
        bm.faces.new([verts[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    if bevel:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True
        )
        bm.normal_update()
    parts.append((bm, color, weighted or bool(bevel)))


def loft(rows, c, loop=False, bevel=0, weighted=False):
    """Stitch a sequence of closed cross sections. Cap both ends unless a loop."""
    m, n = len(rows), len(rows[0])
    faces = []
    for j in range(m if loop else m - 1):
        a, b = j * n, (j + 1) % m * n
        for i in range(n):
            k = (i + 1) % n
            faces.append([a + i, a + k, b + k, b + i])
    if not loop:
        faces.extend([range(n), range((m - 1) * n, m * n)])
    solid([v for row in rows for v in row], faces, c, bevel, weighted)


def box(p, size, c, b=0.03, r=I, taper=1):
    x, y, z = [s * 0.5 for s in size]
    loft(
        [
            [V(p) + r @ V((a * x * k, d * y * k, h)) for a, d in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            for h, k in [(-z, 1), (z, taper)]
        ],
        c,
        bevel=b,
        weighted=True,
    )


def relief(p, outline, depth, c, b=0.018, r=I):
    loft(
        [[V(p) + r @ V((x, y, z)) for x, z in outline] for y in (-depth / 2, depth / 2)], c, bevel=b, weighted=True
    )


def turn(profile, c, n=16, p=ORIGIN, r=I, loop=False, phase=0):
    """Lathe with optional offsets for bending the tips of flames, buds and drops."""
    rows = []
    for z, radius, *offset in profile:
        x, y = offset or (0, 0)
        rows.append([V(p) + r @ V((x + radius * cos(a), y + radius * sin(a), z)) for a in angles(n, phase)])
    loft(rows, c, loop)


def rim(p, rad, height, c, b=0.025, n=16, r=I):
    h = height / 2
    turn([(-h, rad - b), (-h + b, rad), (h - b, rad), (h, rad - b)], c, n, p, r)


def hoop(p, rad, t, c, r=I, n=20, s=6):
    turn([(t * sin(a), rad + t * cos(a)) for a in angles(s)], c, n, p, r, True)


def oval(p, size, c, n=8, r=I, m=4):
    x, y, z = size
    pts = [V(p) + r @ V((0, 0, -z))]
    for j in range(1, m):
        u = pi * j / m
        pts.extend(V(p) + r @ V((x * sin(u) * cos(a), y * sin(u) * sin(a), -z * cos(u))) for a in angles(n))
    pts.append(V(p) + r @ V((0, 0, z)))
    faces = []
    for i in range(n):
        k = (i + 1) % n
        faces.extend([(0, 1 + i, 1 + k), (-1, -2 - i, -2 - k)])
        for j in range(m - 2):
            a = 1 + j * n
            faces.append((a + i, a + k, a + k + n, a + i + n))
    solid(pts, faces, c)


def tendril(points, rad, c, n=7):
    path = list(map(V, points))
    rows = []
    axis = None
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]).normalized()
        if axis is None:
            axis = d.orthogonal()
        side = d.cross(axis).normalized()
        axis = side.cross(d)
        t = rad[i] if isinstance(rad, list) else rad
        rows.append([p + t * (axis * cos(a) + side * sin(a)) for a in angles(n)])
    loft(rows, c)


def beam(z, h, d, c, b=0.028):
    # Equal end faces, even through the bevels.
    box((0, 0, z), (2.3, d, h), c, b)


def material(name):
    mat = bpy.data.materials.new(name)
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.83
    attr = nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mat.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    # The occlusion in the paint's alpha: without this link the export writes 1 there.
    mat.node_tree.links.new(attr.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def linear(c):
    return tuple(((int(c[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))


def visibility(tree, p, normal, ground):
    # Cosine-weighted hemisphere on a golden-angle spiral. Short rays keep
    # neighbouring decorations from casting silhouettes over a whole panel.
    u = normal.orthogonal().normalized()
    v = normal.cross(u)
    shade = 0
    for i in range(48):
        t = (i + 0.5) / 48
        a = i * 2.399963
        ray = normal * sqrt(1 - t) + (u * cos(a) + v * sin(a)) * sqrt(t)
        dist = tree.ray_cast(p + normal * 0.003, ray, 0.24)[3]
        if dist is not None:
            shade += 1 - dist / 0.24
    foot = max(0, 1 - p.z / 0.14) if ground else 0
    return max(0.35, 1 - 1.12 * shade / 48 - 0.65 * foot)


def stand(wood, dark):
    """The crest's own easel behind it: two legs into the ground, a bar across and a foot under each leg."""
    for s in SIDES:
        box((s * 0.27, 0.035, -0.5), (0.075, 0.06, 0.8), wood, 0.014, Y(s * 0.09), 0.86)
        box((s * 0.31, 0.02, -0.76), (0.19, 0.2, 0.1), dark, 0.02, taper=0.8)
    box((0, 0.055, -0.44), (0.66, 0.05, 0.07), wood, 0.014)


def assemble(name, builder, mats, easel=None):
    parts.clear()
    builder()
    crest_parts = len(parts)
    if easel:
        stand(*easel)
    xyz = []
    faces = []
    normals = []
    paints = []
    slots = []
    checks = []
    rng = Random(132)
    crest_end = 0
    for part, (bm, c, weighted) in enumerate(parts):
        if part == crest_parts:
            crest_end = len(xyz)
        bm.verts.index_update()
        assert all(e.is_manifold for e in bm.edges)
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.normal_update()
        start = len(xyz)
        lo = min(v.co.z for v in bm.verts)
        hi = max(v.co.z for v in bm.verts)
        tint = rng.uniform(0.944, 1.055)
        for v in bm.verts:
            xyz.append(v.co.copy())
            if weighted:
                normal = sum((f.normal * f.calc_area() ** 1.5 for f in v.link_faces), V()).normalized()
            else:
                normal = v.normal.copy()
            normals.append(normal)
            k = tint * (0.78 + 0.34 * (v.co.z - lo) / (hi - lo) + 0.045 * sin(7 * v.co.x + 4 * v.co.y + 3 * v.co.z))
            paints.append(tuple(min(1, a * k) for a in linear(c.lstrip("!"))))
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        for f in bm.faces:
            faces.append([start + v.index for v in f.verts])
            slots.append(int(c.startswith("!")))
            checks.append(f.material_index)
        bm.free()
    # Fit the lamp tips and relief frames to their exact mounting dimensions.
    if name == "Post":
        height = max(p.z for p in xyz)
        for p in xyz:
            p.z *= 3 / height
    if name == "Crest":
        # The crest itself: its easel is made in its true size.
        own = xyz[: crest_end or len(xyz)]
        scale = 0.55 / max(abs(p.x) for p in own)
        back = max(p.y for p in own)
        depth = back - min(p.y for p in own)
        for p in own:
            p.x *= scale
            p.z *= scale
            p.y = (p.y - back) * 0.18 / depth
    if name == "Rail":
        ends = [{(round(v.y, 5), round(v.z, 5)) for v in xyz if abs(v.x - x) < 1e-5} for x in (-1.15, 1.15)]
        assert ends[0] and ends[0] == ends[1] and not any(slots)
    assert len(faces) <= LIMITS[NAMES.index(name)], (name, len(faces))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(xyz, [], faces)
    mesh.update()
    assert not mesh.validate(), name
    for mat in mats[: 1 + max(slots)]:
        mesh.materials.append(mat)
    uv = mesh.uv_layers.new(name="UVMap").data
    for f, s in zip(mesh.polygons, slots):
        f.use_smooth = True
        f.material_index = s
        omit = max(range(3), key=lambda i: abs(f.normal[i]))
        for li in f.loop_indices:
            p = xyz[mesh.loops[li].vertex_index]
            uv[li].uv = tuple(p[i] for i in range(3) if i != omit)
    mesh.normals_split_custom_set_from_vertices(normals)
    tree = BVHTree.FromPolygons(xyz, faces, all_triangles=True)
    colors = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    ao = [visibility(tree, p, normals[i], name != "Crest") for i, p in enumerate(xyz)]
    for f, white in zip(mesh.polygons, checks):
        for li in f.loop_indices:
            i = mesh.loops[li].vertex_index
            colors.data[li].color = (*(linear(WHITE) if white else paints[i]), ao[i])
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    return ob


# Garden • dogwood and new growth
CREAM = "ffe6b4"
GOLD = "ffbf46"
WHITE = "fff9e6"
LEAF = "65bb43"
PINK = "ff92a5"
DARK = "237751"
MINT = "a1d941"
TERRA = "df6841"


def leaf(p, length, width, c, r):
    rows = []
    for z, w, bend in [(0, 0.1, 0), (0.31, 0.88, 0.05), (0.6, 1, 0.14), (0.84, 0.63, 0.28), (1, 0.045, 0.44)]:
        rows.append(
            [
                V(p) + r @ V((width * w * cos(a), -bend * length + width * w * 0.39 * sin(a), length * z))
                for a in angles(6)
            ]
        )
    loft(rows, c)


def flower(p, t, c=WHITE, detail=6):
    # Four broad, scalloped dogwood bracts around a pollen button.
    rows = []
    for y, k in [(0.4, 0.59), (-0.14, 1)] if detail == 4 else [(0.35, 0.45), (-0.14, 1), (-0.4, 0.72)]:
        rows.append(
            [
                V(p) + t * V((k * cos(a) * w, y, k * sin(a) * w))
                for i, a in enumerate(angles(12, 0.2))
                for w in [0.53 if i % 3 == 0 else 1]
            ]
        )
    loft(rows, c)
    oval(
        V(p) + V((0, (-0.185 if detail == 4 else -0.42) * t, 0)), (t * 0.36, t * 0.23, t * 0.36), GOLD, detail, m=3
    )


def garden_post():
    turn(
        [
            (0, 0.43),
            (0.06, 0.48),
            (0.2, 0.46),
            (0.36, 0.35),
            (0.46, 0.32),
            (1.78, 0.24),
            (1.91, 0.38),
            (2.04, 0.39),
            (2.08, 0.3),
        ],
        CREAM,
        12,
    )
    for z, rad in [(0.25, 0.435), (0.44, 0.345), (1.83, 0.32), (2, 0.399)]:
        rim((0, 0, z), rad, 0.093, "dfa255", 0.02, 12)
    for a in angles(4):
        r = Z(a)
        box(r @ V((0, -0.275, 1.107)), (0.09, 0.052, 1.31), "efc68a", 0.011, r @ X(-0.06), 0.78)
    vine = []
    for i in range(29):
        a = i * 0.46 - 2.4
        rad = 0.355 - 0.0035 * i
        vine.append((rad * cos(a), rad * sin(a), 0.27 + i * 0.065))
    tendril(vine, 0.079, DARK, 6)
    for i in [2, 6, 11, 15, 20, 24]:
        leaf(vine[i], 0.31, 0.118, LEAF if i % 3 else MINT, Z(i * 0.46 - 0.83) @ Y(0.68 if i % 4 else -0.8))
    for i in [1, 15]:
        flower(vine[i], 0.135, PINK)
    turn(
        [(2, 0.11), (2.22, 0.32), (2.44, 0.36), (2.67, 0.285), (2.89, 0.142, 0.042, 0), (3, 0.024, 0.1, 0)],
        "!e1ff50",
        14,
    )
    for i, a in enumerate(angles(7, 0.28)):
        leaf(
            (0.12 * sin(a), -0.12 * cos(a), 1.98),
            0.559 + 0.113 * ((i + 1) % 3),
            0.219,
            [LEAF, DARK, MINT][i % 3],
            Z(a) @ X(0.28),
        )


def garden_rail():
    beam(0.119, 0.238, 0.35, "dfba88")
    box((0, 0, 0.224), (2.283, 0.334, 0.088), CREAM, 0.018)
    rows = []
    for i in range(16):
        x = -1.137 + i * 2.274 / 15
        top = 0.596 - 0.048 * cos(tau * i / 5) + 0.025 * sin(tau * i / 15)
        rows.append(
            [
                (x, y, z)
                for y, z in [
                    (-0.117, 0.251),
                    (-0.151, top - 0.11),
                    (-0.108, top - 0.025),
                    (0, top),
                    (0.111, top - 0.025),
                    (0.148, top - 0.13),
                    (0.12, 0.251),
                ]
            ]
        )
    loft(rows, LEAF)
    for x, z in [(-0.81, 0.484), (-0.036, 0.459), (0.758, 0.502)]:
        flower((x, -0.133, z), 0.102, detail=4)


def garden_feature():
    turn([(0, 0.495), (0.056, 0.57), (0.22, 0.595), (0.72, 0.745), (0.84, 0.74)], TERRA, 20)
    for z, rad, h, c in [
        (0.105, 0.59, 0.095, "b64a37"),
        (0.63, 0.735, 0.09, CREAM),
        (0.789, 0.794, 0.18, "ff8954"),
    ]:
        rim((0, 0, z), rad, h, c, 0.026, 18)
    oval((0, 0, 0.96), (0.76, 0.68, 0.38), DARK, 14, m=6)
    oval((0, 0, 1.68), (0.863, 0.662, 0.748), LEAF, 20, m=10)
    for s in SIDES:
        oval((0.64 * s, 0.018, 2.175), (0.353, 0.321, 0.358), DARK, 14, m=6)
        oval((0.676 * s, -0.232, 2.221), (0.215, 0.119, 0.207), MINT, 12, m=6)
        oval((s * 0.289, -0.599, 1.739), (0.074, 0.064, 0.111), "312231", 12, m=5)
        oval((s * 0.289 - 0.014, -0.653, 1.783), (0.025, 0.017, 0.028), WHITE, 6)
        oval((s * 0.438, -0.58, 1.589), (0.103, 0.048, 0.063), PINK, 8, Z(s * 0.43))
        oval((s * 0.55, -0.46, 1.201), (0.281, 0.257, 0.23), "409d46", 12)
        leaf(
            (0, 0, 2.35),
            0.52 if s < 0 else 0.43,
            0.188,
            MINT if s < 0 else "84cd37",
            Y(s * (0.72 if s < 0 else 1.09)) @ X(-0.45),
        )
        for i in range(3):
            x = s * (0.52 + 0.077 * sin(i * 3))
            p = (x, -0.54 - 0.04 * i, 1.01 - 0.206 * i)
            oval(p, (0.163, 0.134, 0.179), DARK if i % 2 else LEAF)
            flower((x, p[1] - 0.109, p[2]), 0.135, PINK if i % 2 else WHITE)
    tendril([(x, -0.659, 1.576 + 6 * x * x) for x in [-0.09, -0.05, 0, 0.05, 0.09]], 0.02, "3c302a")
    for x, z, t in [(-0.56, 2.07, 0.159), (-0.359, 2.215, 0.132), (-0.684, 1.902, 0.092)]:
        flower((x, -0.39, z), t, PINK if x < -0.5 else WHITE)


def garden_crest():
    shield = [
        (-0.55, 0.35),
        (0, 0.535),
        (0.55, 0.35),
        (0.491, -0.144),
        (0.32, -0.38),
        (0, -0.56),
        (-0.32, -0.38),
        (-0.491, -0.144),
    ]
    relief((0, -0.04, 0), shield, 0.08, CREAM, 0.029)
    relief((0, -0.081, 0), [(x * 0.89, z * 0.89) for x, z in shield], 0.06, "a55631", 0.023)
    relief(
        (0, -0.12, 0),
        [
            (-0.216, -0.163),
            (-0.279, 0.041),
            (-0.192, 0.211),
            (0.311, 0.321),
            (0.264, 0.003),
            (0.113, -0.162),
            (-0.057, -0.2),
        ],
        0.054,
        LEAF,
        0.02,
    )
    tendril(
        [
            (-0.27, -0.145, -0.213),
            (-0.33, -0.145, -0.162),
            (-0.357, -0.145, -0.221),
            (-0.301, -0.145, -0.278),
            (-0.23, -0.145, -0.247),
            (-0.14, -0.145, -0.096),
            (0.012, -0.145, 0.064),
            (0.202, -0.145, 0.224),
        ],
        0.027,
        MINT,
    )
    for a, b in [
        ((-0.052, 0.008), (-0.12, 0.126)),
        ((0.014, 0.064), (0.14, 0.042)),
        ((0.06, 0.115), (0.044, 0.196)),
    ]:
        tendril([(a[0], -0.149, a[1]), (b[0], -0.144, b[1])], [0.017, 0.007], MINT, 6)
    for s in SIDES:
        oval((s * 0.385, -0.111, 0.247), (0.039, 0.024, 0.039), GOLD)


# Mill • curled foam, tarred timber and river stones
TEAL = "107b90"
POOL = "30ceeb"
BLUE = "226dc2"
STONE = "60869a"
WET = "394b66"
WOOD = "92482c"
OAK = "cf7d41"
ROPE = "efba70"
FOAM = "b6faff"


def mill_post():
    turn([(0, 0.436), (0.055, 0.49), (0.224, 0.47), (0.36, 0.362)], WET, 12)
    rim((0, 0, 0.28), 0.469, 0.15, STONE, 0.037, 12)
    for i, a in enumerate(angles(3, pi / 2)):
        x, y = 0.192 * cos(a), 0.192 * sin(a)
        h = [2.118, 1.918, 2.004][i]
        turn(
            [(0.296 + 0.009 * i, 0.177), (0.55, 0.183), (h - 0.05, 0.163), (h, 0.149)],
            [OAK, WOOD, "b75b32"][i],
            12,
            (x, y, 0),
        )
        rim((x, y, h - 0.086), 0.175, 0.083, TEAL, 0.015, 10)
    for z in [0.54, 0.646, 1.558, 1.665, 1.768]:
        hoop((0, 0, z), 0.351, 0.067, ROPE, n=16, s=5)
    oval((0, -0.343, 1.66), (0.111, 0.086, 0.169), "d68a47")
    wave = [
        (-0.31, 1.87),
        (-0.516, 2.059),
        (-0.612, 2.32),
        (-0.565, 2.56),
        (-0.391, 2.778),
        (-0.145, 2.798),
        (-0.027, 2.669),
        (-0.067, 2.523),
        (-0.184, 2.565),
        (-0.283, 2.518),
        (-0.277, 2.324),
        (-0.119, 2.206),
        (0.201, 2.153),
        (0.44, 2.254),
        (0.573, 2.453),
        (0.54, 2.165),
        (0.38, 1.967),
        (0.16, 1.868),
    ]
    relief((0, 0, 0), wave, 0.463, TEAL, 0.057)
    for s in SIDES:
        tendril(
            [
                (-0.443, 0.213 * s, 2.335),
                (-0.45, 0.221 * s, 2.527),
                (-0.323, 0.222 * s, 2.676),
                (-0.19, 0.222 * s, 2.683),
                (-0.126, 0.222 * s, 2.604),
            ],
            0.059,
            FOAM,
        )
    turn(
        [
            (2.08, 0.065),
            (2.167, 0.243),
            (2.354, 0.321),
            (2.525, 0.293),
            (2.768, 0.174, 0.048, 0),
            (3, 0.022, 0.135, 0),
        ],
        "!29ceff",
        14,
        (0.133, 0, 0),
    )
    oval((0.229, -0.289, 2.39), (0.061, 0.036, 0.091), FOAM)


def mill_rail():
    beam(0.131, 0.262, 0.35, WET)
    box((0, 0, 0.326), (2.278, 0.31, 0.177), OAK, 0.024)
    for x in (-0.87, 0, 0.87):
        box((x, 0, 0.243), (0.214, 0.346, 0.48), STONE, 0.036, taper=0.94)
    rows = []
    for i in range(17):
        x = -1.15 + 2.3 * i / 16
        z = 0.558 + 0.074 * sin(tau * i / 8) + 0.023 * sin(tau * i / 4)
        rows.append(
            [
                (x, y, h)
                for y, h in [
                    (-0.094, 0.37),
                    (-0.118, z - 0.062),
                    (-0.085, z),
                    (0, z + 0.018),
                    (0.096, z),
                    (0.116, z - 0.073),
                    (0.1, 0.37),
                ]
            ]
        )
    loft(rows, POOL)
    for x in [-0.996, 0.154]:
        oval((x, -0.084, 0.612), (0.139, 0.041, 0.029), FOAM, 6, Y(-0.06), 3)


def mill_feature():
    turn(
        [
            (0, 0.865),
            (0.063, 0.958),
            (0.305, 1.022),
            (0.374, 1.01),
            (0.411, 0.945),
            (0.4, 0.839),
            (0.29, 0.802),
            (0.09, 0.78),
        ],
        STONE,
        24,
        loop=True,
    )
    rim((0, 0, 0.19), 0.87, 0.311, POOL, 0.023, 20)
    hoop((0, 0, 0.11), 0.96, 0.054, WET, n=20)
    for s in SIDES:
        box((0.764 * s, 0.264, 1.328), (0.431, 0.566, 2.227), STONE, 0.066, taper=0.69)
        for z in [0.594, 1.982, 2.327]:
            box((0.764 * s, 0.264, z), (0.443, 0.593, 0.168), WET, 0.029)
    box((0, 0.247, 2.463), (2.084, 0.829, 0.286), OAK, 0.063)
    box((0, 0.243, 2.591), (1.95, 0.602, 0.103), TEAL, 0.029)
    # Paddle wheel on a timber fork, open between the spokes.
    for s in SIDES:
        box((0, s * 0.465, 0.877), (0.409, 0.234, 1.254), WOOD, 0.05, taper=0.6)
        hoop((0, s * 0.196, 1.375), 0.657, 0.091, "ac5833", FRONT, 22, 6)
    for a in angles(10, 0.092):
        r = Y(a)
        origin = V((0, 0, 1.375))
        box(origin + r @ V((0, 0, 0.795)), (0.194, 0.652, 0.298), OAK, 0.041, r @ Y(0.11))
        if cos(5 * (a - 0.092)) > 0:
            box(origin + r @ V((0, 0, 0.389)), (0.142, 0.379, 0.659), "c77034", 0.027, r)
        oval(origin + r @ V((0, -0.278, 0.648)), (0.049, 0.032, 0.049), ROPE, 6, m=3)
    rim((0, 0, 1.375), 0.201, 1.32, TEAL, 0.046, 16, FRONT)
    rim((0, -0.674, 1.375), 0.118, 0.085, ROPE, 0.021, 12, FRONT)
    path = [
        (-0.68, 0.124, 2.571),
        (-0.681, -0.14, 2.59),
        (-0.68, -0.31, 2.516),
        (-0.692, -0.414, 2.328),
        (-0.711, -0.457, 2.119),
        (-0.731, -0.448, 1.77),
        (-0.711, -0.44, 1.273),
        (-0.66, -0.452, 0.81),
        (-0.584, -0.485, 0.362),
    ]
    rows = []
    for i, p in enumerate(path):
        r = X(-max(0, pi / 2 - i * 0.407))
        w = 0.247 + 0.017 * cos(i * 0.955)
        rows.append([V(p) + r @ V((w * cos(a), 0.089 * sin(a), 0)) for a in angles(12)])
    loft(rows, POOL)
    for side in SIDES:
        tendril(
            [V(p) + V((side * 0.164, -0.067, 0.035 if i < 3 else 0)) for i, p in enumerate(path)],
            0.035,
            FOAM if side == 1 else BLUE,
            6,
        )
    for i in range(5):
        oval(
            (-0.756 + i * 0.126, -0.48 - 0.15 * sin(i * 0.72), 0.418 + i * 0.004),
            (0.126, 0.127, 0.117 + 0.068 * sin(i * 2)),
            FOAM,
            7,
            m=4,
        )


def mill_crest():
    rim((0, -0.046, 0), 0.504, 0.092, TEAL, 0.022, 18, FRONT)
    hoop((0, -0.088, 0), 0.49, 0.067, ROPE, FRONT, 24, 6)
    for a in angles(10):
        oval((0.488 * cos(a), -0.15, 0.488 * sin(a)), (0.022, 0.025, 0.074), "cd8141", 5, Y(-a + 0.88), 2)
    turn([(-0.092, 0.028), (-0.032, 0.161), (0.082, 0.2), (0.204, 0.151), (0.408, 0.011)], POOL, 10, (0, -0.104, 0))
    # Flatten the drop into the enamel face.
    for v in parts[-1][0].verts:
        v.co.y = -0.105 + (v.co.y + 0.104) * 0.356
    for i in range(2):
        tendril(
            [
                (x, -0.116, -0.148 - 0.126 * i + 0.049 * sin(13 * x))
                for x in [j * (0.067 - 0.014 * i) for j in range(-5, 6)]
            ],
            0.037,
            FOAM if i == 0 else POOL,
            5,
        )


# Forge • rolled copper rims, firebrick and belly-shaped flames
IRON = "323145"
STEEL = "5b5d73"
COPPER = "ec803a"
RED = "b73e29"
HOT = "!ff5917"


def flames(p, size, glow):
    for j, (x, lean, h, w) in enumerate(
        [(-0.27, -0.19, 0.6, 0.199), (0.26, 0.204, 0.71, 0.215), (0, -0.145, 1, 0.282)]
    ):
        profile = [
            (0, 0.45, 0),
            (0.156, 1, 0),
            (0.395, 0.958, 0.25),
            (0.628, 0.617, 1),
            (0.842, 0.324, 1.1),
            (1, 0.058, 0.65),
        ]
        c = ["ff7e1c", "ff4c0b", "ffb71d"][j]
        turn(
            [(z * size * h, rad * size * w, bend * lean * size, 0) for z, rad, bend in profile],
            ("!" if glow else "") + c,
            11 if glow else 8,
            V(p) + size * V((x, -0.107 if j == 2 else 0.044, 0)),
        )


def forge_post():
    box((0, 0, 0.15), (0.943, 0.888, 0.3), IRON, 0.071, taper=0.88)
    box((0, 0, 1.029), (0.67, 0.636, 1.593), "642f30", 0.047, taper=0.86)
    for i in range(5):
        w = 0.762 - i * 0.019
        for s in SIDES:
            box(
                (s * w * 0.25, 0, 0.476 + i * 0.273),
                (w * 0.494, w * 0.94, 0.265),
                [RED, "d55332", "cb4931"][i % 3],
                0.026,
            )
    for z, w in [(0.35, 0.86), (1.057, 0.772), (1.72, 0.79)]:
        box((0, 0, z), (w, w, 0.13), COPPER, 0.032)
        for s in SIDES:
            oval((s * w * 0.31, -w / 2, z), (0.049, 0.028, 0.049), GOLD, 6, m=3)
    for s in SIDES:
        box((0, s * 0.364, 1.042), (0.147, 0.103, 1.449), IRON, 0.027)
    turn([(1.689, 0.289), (1.788, 0.326), (1.884, 0.544), (2.11, 0.642), (2.162, 0.585), (2.136, 0.5)], IRON, 20)
    rim((0, 0, 2.098), 0.674, 0.117, COPPER, 0.033, 20)
    for a in angles(10):
        oval((0.559 * sin(a), -0.559 * cos(a), 1.957), (0.059, 0.052, 0.062), COPPER, 6, Z(a), 3)
    rim((0, 0, 2.147), 0.549, 0.078, IRON, 0.023, 16)
    flames((0, 0, 2.129), 0.926, True)


def forge_rail():
    beam(0.108, 0.216, 0.35, "98362c")
    box((0, 0, 0.285), (1.944, 0.234, 0.35), IRON, 0.036)
    for s in SIDES:
        box((s * 0.978, 0, 0.301), (0.33, 0.342, 0.523), RED, 0.043, taper=0.9)
        box((s * 0.978, 0, 0.55), (0.344, 0.33, 0.123), COPPER, 0.029)
        for x in [0.315, 0.796]:
            oval((s * x, -0.12, 0.331), (0.053, 0.042, 0.053), COPPER, 5, m=3)
    for j, x in enumerate([-0.576, 0, 0.576]):
        box((x, 0, 0.435), (0.154, 0.17, 0.214), COPPER, 0, taper=0.81)
        box((x, 0, 0.573 + 0.026 * (j % 2)), (0.348, 0.235, 0.186), STEEL, 0.046)


def forge_feature():
    # Corbelled courses under the anvil with a copper-lined firebox.
    box((0, 0, 0.143), (1.795, 1.288, 0.286), IRON, 0.079, taper=0.936)
    box((0, 0, 0.763), (1.47, 0.953, 1.119), "803033", 0.061)
    for i in range(4):
        for s in SIDES:
            box((s * 0.589, 0, 0.372 + 0.255 * i), (0.402, 1.055, 0.251), [RED, "e65931"][i % 2], 0.035)
    for i in range(9):
        a = (i - 4) * 0.338
        box(
            (0.507 * sin(a), -0.55, 0.516 + 0.507 * cos(a)),
            (0.207, 0.21, 0.293),
            COPPER if i == 4 else "df6034",
            0.027,
            Y(a),
            1.19,
        )
    mouth = [
        (-0.351, 0.312),
        (-0.351, 0.54),
        (-0.296, 0.726),
        (-0.154, 0.846),
        (0, 0.875),
        (0.154, 0.846),
        (0.296, 0.726),
        (0.351, 0.54),
        (0.351, 0.312),
    ]
    relief((0, -0.502, 0), mouth, 0.112, IRON, 0.034)
    flames((0, -0.58, 0.315), 0.473, True)
    box((0, -0.574, 0.279), (1.037, 0.394, 0.144), STEEL, 0.031)
    box((0, 0, 1.246), (1.729, 1.233, 0.22), IRON, 0.052)
    box((0, 0, 1.311), (1.748, 1.242, 0.078), COPPER, 0.021)
    anvil = [
        (-0.689, 1.319),
        (-0.638, 1.466),
        (-0.415, 1.568),
        (-0.331, 1.724),
        (-0.408, 1.857),
        (-0.704, 1.928),
        (-0.781, 2.239),
        (0.558, 2.239),
        (0.57, 2.112),
        (1.109, 2.108),
        (0.944, 1.954),
        (0.727, 1.85),
        (0.393, 1.793),
        (0.306, 1.66),
        (0.43, 1.522),
        (0.599, 1.473),
        (0.651, 1.319),
    ]
    relief((-0.104, 0, 0), anvil, 0.811, STEEL, 0.045)
    box((-0.213, 0, 2.235), (1.44, 0.895, 0.133), IRON, 0.033)
    for s in SIDES:
        rim((-0.118, s * 0.405, 1.703), 0.141, 0.077, COPPER, 0.024, 10, FRONT)
        rim((-0.118, s * 0.445, 1.703), 0.078, 0.046, IRON, 0.013, 6, FRONT)
    # Mallet pitched along the face with its pommel over the horn.
    r = Y(0.183) @ Z(-0.189)
    p = V((-0.427, -0.039, 2.54))
    box(p, (0.47, 0.492, 0.554), IRON, 0.073, r)
    for s in SIDES:
        box(p + r @ V((0, 0, s * 0.209)), (0.523, 0.533, 0.14), STEEL, 0.039, r)
    for a, b, rad, c in [
        (0.18, 1.312, 0.089, OAK),
        (0.73, 0.793, 0.103, GOLD),
        (0.81, 0.874, 0.103, COPPER),
        (0.21, 0.372, 0.124, COPPER),
        (0.906, 1.291, 0.112, WOOD),
        (1.254, 1.344, 0.128, COPPER),
    ]:
        rim(p + r @ V(((a + b) / 2, 0, 0)), rad, b - a, c, 0.022, 12, r @ Y(pi / 2))
    rim(p + r @ V((0, -0.25, 0)), 0.086, 0.048, COPPER, 0.012, 8, r @ FRONT)


def forge_crest():
    outline = []
    for a in angles(9):
        for u, t in [(-0.203, 0.456), (-0.169, 0.55), (0.169, 0.55), (0.203, 0.456)]:
            outline.append((t * sin(a + u), t * cos(a + u)))
    relief((0, -0.045, 0), outline, 0.09, IRON, 0.014)
    hoop((0, -0.092, 0), 0.38, 0.047, COPPER, FRONT, 18, 5)
    flames((0, -0.103, -0.288), 0.615, False)
    for bm, _, _ in parts[-3:]:
        for v in bm.verts:
            v.co.y = -0.105 + (v.co.y + 0.103) * 0.32


# Storm • pearl ceramics, checkers, high-visibility enamel
YELLOW = "ffcb14"
CYAN = "!11eaff"
NIGHT = "222b41"
BOLT = [
    (-0.04, 0.49),
    (0.306, 0.49),
    (0.064, 0.108),
    (0.336, 0.108),
    (-0.225, -0.532),
    (-0.095, -0.066),
    (-0.316, -0.066),
]


def checkers(z, rad, h, n):
    # Material index here only selects the paint swatch, all cells share ArenaPaint.
    turn(
        [(z, rad - 0.016), (z + 0.018, rad), (z + h * 0.5, rad), (z + h - 0.018, rad), (z + h, rad - 0.016)],
        NIGHT,
        n,
        phase=pi / n,
    )
    for i, f in enumerate(parts[-1][0].faces):
        if i < 4 * n:
            f.material_index = int((i % n + i // (2 * n)) % 2)


def wind_post():
    turn(
        [(0, 0.416), (0.059, 0.48), (0.284, 0.45), (0.349, 0.392), (0.497, 0.314), (1.591, 0.206), (1.8, 0.251)],
        NIGHT,
        16,
    )
    rim((0, 0, 0.376), 0.382, 0.071, "62728a", 0.019, 14)
    rim((0, 0, 0.256), 0.469, 0.118, YELLOW, 0.032)
    checkers(0.415, 0.362, 0.353, 14)
    for a in angles(5):
        r = Z(a)
        box(r @ V((0, -0.258, 1.196)), (0.087, 0.061, 0.855), YELLOW, 0.014, r @ X(-0.104), 0.747)
    for i in range(3):
        z = 1.579 + i * 0.194
        turn(
            [
                (z - 0.047, 0.202),
                (z, 0.351 - 0.018 * i),
                (z + 0.071, 0.364 - 0.018 * i),
                (z + 0.12, 0.273),
                (z + 0.131, 0.161),
            ],
            WHITE,
            16,
        )
    rim((0, 0, 2.307), 0.124, 1.26, NIGHT, 0.044)
    hoop((0, 0, 2.428), 0.437, 0.059, CYAN, FRONT, 28, 8)
    relief((0, -0.131, 2.456), BOLT, 0.217, "!ffdc10", 0.037)
    rim((0, 0, 2.826), 0.104, 0.269, YELLOW, 0.033, 12)
    oval((0, 0, 2.927), (0.127, 0.127, 0.113), WHITE, 10)


def wind_rail():
    beam(0.105, 0.21, 0.35, NIGHT)
    for i in range(4):
        rows = []
        x = (i - 1.5) * 0.561
        for j in range(9):
            a = (j - 4) * 0.435
            rows.append(
                [
                    (x + rad * sin(a), y, 0.245 + 1.317 * rad * cos(a))
                    for rad, y in [
                        (0.139, -0.11),
                        (0.225, -0.141),
                        (0.277, -0.082),
                        (0.277, 0.082),
                        (0.225, 0.141),
                        (0.139, 0.11),
                    ]
                ]
            )
        loft(rows, WHITE if i % 2 else YELLOW)
    box((0, -0.123, 0.244), (2.274, 0.104, 0.134), NIGHT, 0.026)


def wind_feature():
    turn(
        [
            (0, 0.688),
            (0.079, 0.755),
            (0.408, 0.683),
            (0.75, 0.595),
            (0.895, 0.414),
            (1.006, 0.316),
            (1.894, 0.208),
            (2, 0.162),
        ],
        NIGHT,
        20,
    )
    rim((0, 0, 0.154), 0.767, 0.12, YELLOW, 0.032, 20)
    checkers(0.251, 0.745, 0.408, 20)
    rim((0, 0, 0.704), 0.702, 0.157, YELLOW, 0.033, 20)
    for i in range(3):
        hoop((0, 0, 0.929 + i * 0.152), 0.403 - i * 0.055, 0.065, CYAN, n=20)
    p = V((0, -0.432, 1.859))
    rim((0, -0.026, 1.859), 0.241, 0.921, WHITE, 0.069, 16, FRONT)
    for a in angles(3, 0.207):
        r = Y(a)
        rows = []
        for z, x, w, t in [
            (0.09, 0, 0.078, 0.059),
            (0.378, 0.036, 0.166, 0.095),
            (0.714, 0.144, 0.236, 0.124),
            (0.895, 0.177, 0.188, 0.109),
            (0.974, 0.184, 0.11, 0.068),
            (1, 0.173, 0.034, 0.024),
        ]:
            rows.append([p + r @ V((x + w * cos(u), t * sin(u) - 0.05 * cos(u), z)) for u in angles(12)])
        loft(rows, WHITE)
        oval(p + r @ V((0.149, -0.108, 0.741)), (0.163, 0.056, 0.144), YELLOW, 12, r @ Z(-0.206), 6)
    rim((0, -0.536, 1.859), 0.345, 0.284, YELLOW, 0.071, 20, FRONT)
    rim((0, -0.68, 1.859), 0.26, 0.11, NIGHT, 0.029, 20, FRONT)
    hoop((0, -0.725, 1.859), 0.202, 0.035, CYAN, FRONT, 20)
    oval((0, -0.736, 1.859), (0.133, 0.084, 0.133), YELLOW, 14, m=6)
    relief((0, -0.82, 1.859), [(x * 0.184, z * 0.184) for x, z in BOLT], 0.049, NIGHT, 0.009)


def wind_crest():
    turn(
        [(-0.06, 0.383), (-0.053, 0.513), (-0.032, 0.55), (0.038, 0.55), (0.061, 0.485), (0.056, 0.386)],
        NIGHT,
        22,
        (0, -0.061, 0),
        FRONT,
        True,
    )
    hoop((0, -0.108, 0), 0.405, 0.028, "38cbeb", FRONT, 20, 5)
    for a in angles(4, pi / 4):
        box(Y(a) @ V((0, -0.062, 0.232)), (0.131, 0.076, 0.365), WHITE, 0.018, Y(a), 1.18)
    rim((0, -0.059, 0), 0.213, 0.094, NIGHT, 0.02, 16, FRONT)
    relief((0, -0.141, 0), [(0.927 * x, 0.927 * z) for x, z in BOLT], 0.096, YELLOW, 0.025)


# Star • gold meridians, cool slate and sugar violet crystal
SLATE = "444a83"
LILAC = "b297e9"
BRASS = "e6a14b"
SUN = "ffdb79"
VIOLET = "8357cc"


def star(p, rad, d, c, r=I):
    outline = []
    for i, a in enumerate(angles(10)):
        t = rad * (0.53 if i % 2 else 1)
        outline.append((sin(a) * t, cos(a) * t))
    relief(p, outline, d, c, min(d * 0.335, rad * 0.093), r)


def crystal(p, t, c, r=I):
    turn([(0, 0.18 * t), (0.258 * t, 0.25 * t), (0.692 * t, 0.211 * t), (t, 0.024 * t)], c, 6, p, r)


def sky_post():
    turn([(0, 0.422), (0.051, 0.49), (0.214, 0.468), (0.312, 0.353)], SLATE, 10)
    rim((0, 0, 0.29), 0.394, 0.105, SUN, 0.028, 12)
    box((0, 0, 0.499), (0.676, 0.659, 0.408), "605ba1", 0.071, taper=0.89)
    box((0, 0, 1.193), (0.597, 0.56, 1.39), SLATE, 0.083, taper=0.771)
    box((0, 0, 1.791), (0.602, 0.581, 0.183), LILAC, 0.047)
    box((0, 0, 1.878), (0.656, 0.628, 0.102), BRASS, 0.026)
    for s in SIDES:
        tendril(
            [(0, s * 0.297, 0.59), (0, s * 0.257, 1.151), (0.141, s * 0.247, 1.443), (0, s * 0.234, 1.659)],
            0.021,
            SUN,
        )
        tendril([(0, s * 0.257, 1.151), (-0.141, s * 0.247, 1.443), (0, s * 0.234, 1.659)], 0.021, SUN)
        star((0, s * 0.267, 1.149), 0.164, 0.08, SUN)
        crystal((s * 0.28, -0.194, 0.276), 0.552, LILAC, Y(s * 0.408))
        tendril(
            [
                (0, 0, 1.865),
                (0.313 * s, 0, 1.916),
                (0.512 * s, 0, 2.11),
                (0.569 * s, 0, 2.291),
                (0.541 * s, 0, 2.491),
                (0.431 * s, 0, 2.562),
            ],
            0.046,
            SUN,
            9,
        )
    for s in SIDES:
        star((0, s * 0.308, 0.523), 0.122, 0.061, SUN)
        oval((0, s * 0.241, 1.44), (0.074, 0.048, 0.096), LILAC, 8)
    star((0, 0, 2.435), 0.638, 0.314, "!ffce3c")
    star((0, -0.145, 2.435), 0.352, 0.095, "!fff387")


def sky_rail():
    beam(0.106, 0.212, 0.35, SLATE)
    for i, h in enumerate([0.439, 0.576, 0.388, 0.643, 0.477]):
        box(
            ((i - 2) * 0.451, 0, h * 0.54),
            (0.389, 0.318, h * 0.92),
            ["60619b", "7771aa"][i % 2],
            0.049,
            Y(0.044 * (-1) ** i),
            0.889,
        )
    for i in range(4):
        crystal(((i - 1.5) * 0.451, -0.059, 0.168), 0.342 + 0.113 * (i % 2), LILAC, Y(0.117 * (-1) ** i))


def sky_feature():
    turn(
        [
            (0, 0.63),
            (0.074, 0.724),
            (0.21, 0.689),
            (0.357, 0.517),
            (0.567, 0.448),
            (0.726, 0.505),
            (0.805, 0.634),
            (0.921, 0.576),
            (0.968, 0.354),
        ],
        SLATE,
        16,
    )
    for z, t in [(0.136, 0.716), (0.41, 0.529), (0.778, 0.621), (0.908, 0.602)]:
        rim((0, 0, z), t, 0.086, BRASS, 0.021)
    for a in angles(6):
        star((0.478 * sin(a), -0.478 * cos(a), 0.589), 0.163, 0.095, SUN, Z(a))
    p = V((0, 0, 1.828))
    hoop(p, 0.963, 0.077, BRASS, FRONT, 30, 7)
    hoop(p, 0.842, 0.053, SUN, Z(0.824) @ FRONT, 26, 6)
    hoop(p, 0.841, 0.05, BRASS, Z(-0.817) @ FRONT, 26, 6)
    # Ecliptic with a violet moon travelling past the star.
    tilt = Y(-0.386) @ X(0.198)
    hoop(p, 0.968, 0.062, SUN, tilt, 30, 6)
    for a in angles(6, 0.064):
        q = p + tilt @ V((0.968 * cos(a), 0.968 * sin(a), 0))
        oval(q, (0.121, 0.121, 0.121), VIOLET, 8, m=4)
    rim(p, 0.054, 1.896, BRASS, 0.016, 10)
    star(p, 0.636, 0.344, "!ffbc37", Y(-0.178))
    star(p + V((0, -0.165, 0)), 0.331, 0.118, "!ffe960", Y(-0.178))


def sky_crest():
    rim((0, -0.044, 0), 0.55, 0.088, SLATE, 0.022, 22, FRONT)
    hoop((0, -0.092, 0), 0.482, 0.026, BRASS, FRONT, 22, 5)
    for i in range(2):
        tendril(
            [(-0.39 + 0.63 * j / 8, -0.099, 0.142 - 0.332 * sin(0.2875 * j) - 0.114 * i) for j in range(9)],
            [0.019 + 0.004 * j for j in range(9)],
            LILAC if i else "ffad54",
            5,
        )
    star((0.128, -0.125, 0.09), 0.338, 0.112, SUN, Y(0.207))
    star((-0.217, -0.102, 0.277), 0.091, 0.05, WHITE)


NAMES = ("Post", "Rail", "Feature", "Crest")
LIMITS = (2200, 520, 3600, 1150)
# Each crest's easel: its wood or iron, and its feet.
EASELS = {
    "first": (OAK, TERRA),
    "tide": (WOOD, WET),
    "ember": (STEEL, IRON),
    "gale": (WHITE, NIGHT),
    "star": (BRASS, SLATE),
}


def preview(folder, ids):
    """Lay out copies only after export. One orthographic view and one light for all kits."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 5
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 1
    scene.world = bpy.data.worlds.new("Soft sky")
    scene.world.color = (0.88, 0.95, 1.05)
    scene.view_settings.view_transform = "Standard"
    tilt = 0.295
    scale_mat = bpy.data.materials.new("1.2 m")
    scale_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.58, 0.605, 0.63, 1)
    for row, key in enumerate(ids):
        with bpy.data.libraries.load(str(folder / f"gym-{key}.blend")) as (_source, target):
            target.objects = list(NAMES)
        y = ((len(ids) - 1) / 2 - row) * 3.74 / sin(tilt)
        for ob, x, offset in zip(target.objects, (-4.79, -2.09, 1.23, 4.27), (1, 1.52, 1.37, 0.99)):
            scene.collection.objects.link(ob)
            ob.location = (x, y, 0.636 if ob.name.startswith("Crest") else 0)
            ob.rotation_euler.z = 0.388
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x + offset, y, 0.6))
            cube = bpy.context.object
            cube.scale = (0.31, 0.29, 1.2)
            cube.data.materials.append(scale_mat)
    for mat in bpy.data.materials:
        if not mat.name.startswith("Arena"):
            continue
        nt = mat.node_tree
        bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        attr = next(n for n in nt.nodes if n.type == "VERTEX_COLOR")
        if "Glow" in mat.name:
            nt.links.new(attr.outputs["Color"], bs.inputs["Emission Color"])
            bs.inputs["Emission Strength"].default_value = 0.55
        else:
            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 0.64
            nt.links.new(attr.outputs["Color"], mix.inputs[1])
            nt.links.new(attr.outputs["Alpha"], mix.inputs[2])
            nt.links.new(mix.outputs[0], bs.inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(size=150, location=(0, 0, -0.003))
    mat = bpy.data.materials.new("Ground")
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.373, 0.373, 0.373, 1)
    bpy.context.object.data.materials.append(mat)
    bpy.ops.object.light_add(type="SUN", rotation=(0.79, -0.38, 0.05))
    bpy.context.object.data.energy = 2.18
    bpy.context.object.data.angle = 0.33
    bpy.ops.object.camera_add(location=(0, -50 * cos(tilt), 1.47 + 50 * sin(tilt)), rotation=(pi / 2 - tilt, 0, 0))
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = max(11.65, len(ids) * 3.74)
    scene.render.resolution_x = 1748
    scene.render.resolution_y = 561 * len(ids)
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(folder / "arenas.png")
    bpy.ops.render.render(write_still=True)


def main(kits):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--blend-dir", type=Path, required=True)
    parser.add_argument("--only", choices=kits)
    parser.add_argument("--sheet", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    folder = args.blend_dir.resolve()
    out = args.out.resolve()
    for d in [folder, out]:
        d.mkdir(parents=True, exist_ok=True)
    table = []
    ids = [args.only] if args.only else list(kits)
    for key in ids:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = [material(n) for n in ("ArenaPaint", "ArenaGlow")]
        for name, build in zip(NAMES, kits[key], strict=True):
            ob = assemble(name, build, mats, EASELS.get(key) if name == "Crest" else None)
            bpy.context.view_layer.update()
            tris = len(ob.data.polygons)
            table.append(f"{key:6} {name:8} {tris:4}  " + " x ".join(f"{s:.3f}" for s in ob.dimensions))
        bpy.ops.export_scene.gltf(
            filepath=str(out / f"gym-{key}.glb"),
            export_format="GLB",
            export_yup=True,
            export_materials="EXPORT",
            export_vertex_color="ACTIVE",
        )
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / f"gym-{key}.blend"))
    if args.sheet:
        preview(folder, ids)
    print("Gym    Piece    Tris  X x Y x Z (m)")
    print(*table, sep="\n")


if __name__ == "__main__":
    main(
        {
            "first": (garden_post, garden_rail, garden_feature, garden_crest),
            "tide": (mill_post, mill_rail, mill_feature, mill_crest),
            "ember": (forge_post, forge_rail, forge_feature, forge_crest),
            "gale": (wind_post, wind_rail, wind_feature, wind_crest),
            "star": (sky_post, sky_rail, sky_feature, sky_crest),
        }
    )
