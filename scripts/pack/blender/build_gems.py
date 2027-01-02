"""Models the five type gems in headless Blender and takes their pictures: a cut stone in the type's colour, set in a
gold ring, the type's mark raised on it in cream.

Needs Blender 4.2 or newer (made with 5.3). Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/pack/blender/build_gems.py -- --out <folder> [--samples 96]
Writes gem-<type>.png, 192x192, see-through round the ring. The cards (CardView), the pack's front and the card's back
(scripts/pack/art/art.html) all use them.
"""

import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

TYPES = {"fire": "ff5a24", "water": "1f86ff", "nature": "36b045", "storm": "ffb300", "cosmic": "8c4bff"}
# Body shadow and the lighter facets that catch the reflected light.
CUT = {"fire": ("b4142b", "ff9932"), "water": ("123598", "29dafa"), "nature": ("006143", "92e137"),
       "storm": ("b94a08", "ffe638"), "cosmic": ("471292", "e57dff")}
## The marks, on a 24 x 24 grid, y down: ("M", start), then lines, beziers and half circles.
MARKS = {
    "fire": [(10, 0), ("C", (16, 4), (17, 8), (16, 12)), ("C", (18, 11), (19, 9), (19, 7)),
             ("C", (26, 16), (19, 23), (12, 23)), ("C", (3, 23), (0, 15), (5, 8)),
             ("C", (5, 11), (6, 12), (8, 13)), ("C", (7, 8), (13, 6), (10, 0))],
    "water": [(12, 1), ("C", (16, 8), (20, 11), (20, 15)), ("A", (12, 15), 8), ("C", (4, 11), (8, 8), (12, 1))],
    "nature": [(21, 3), ("C", (10, 3), (4, 8), (4, 15)), ("C", (4, 17), (4.6, 18.5), (5, 19)), ("L", (2, 22)), ("L", (4, 23)), ("L", (7, 20)), ("C", (16, 23), (22, 16), (21, 3))],
    "storm": [(13, 1), ("L", (19, 1)), ("L", (14, 9)), ("L", (21, 9)), ("L", (6, 24)), ("L", (10, 14)), ("L", (3, 14)), ("L", (13, 1))],
    "cosmic": [(12, 1), ("L", (15, 9)), ("L", (23, 12)), ("L", (15, 15)), ("L", (12, 23)), ("L", (9, 15)), ("L", (1, 12)), ("L", (9, 9)), ("L", (12, 1))],
}


def rgb(code):
    c = [int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)


def stuff(name, code, **inputs):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = rgb(code)
    for key, value in inputs.items():
        b.inputs[key.replace("_", " ")].default_value = value
    return m


def put(name, verts, faces, mat, smooth):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth = smooth
    return o


def stone(mat, shade, flash):
    """A brilliant cut seen from its table: a flat middle, kites and triangles down to the girdle."""
    n = 10
    rows = [(0.545, 0.30, 0.0), (0.69, 0.215, 0.5), (0.86, 0.0, 0.0)]
    verts = [(0.0, 0.0, 0.30)]
    for radius, up, shift in rows:
        for i in range(n):
            a = math.tau * (i + shift) / n + 0.17
            verts.append((math.cos(a) * radius, math.sin(a) * radius, up))
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        a, b = 1 + i, 1 + j
        m = 1 + n + i
        lo, lo2 = 1 + 2 * n + i, 1 + 2 * n + j
        faces += [(a, m, b), (a, lo, m), (m, lo, lo2), (b, m, lo2)]
    o = put("Stone", verts, faces, mat, False)
    o.data.materials.append(shade)
    o.data.materials.append(flash)
    for face in o.data.polygons:
        if face.index < n:
            face.material_index = 1
        else:
            # Alternate coloured reflections around the crown, leaving the table dark.
            i, side = divmod(face.index - n, 4)
            face.material_index = ((0, 1, 2, 0) if i % 2 else (0, 2, 0, 1))[side]
    return o


def ring(mat):
    verts, faces = [], []
    outline = [(0.80, -0.05), (0.81, 0.10), (0.84, 0.145), (0.875, 0.09), (0.90, 0.155),
               (0.94, 0.14), (0.975, 0.08), (0.99, -0.1)]
    turns, k = 80, len(outline)
    for i in range(turns):
        a = math.tau * i / turns
        verts += [(math.cos(a) * r, math.sin(a) * r, h) for r, h in outline]
    for i in range(turns):
        for j in range(k - 1):
            a, b = i * k + j, ((i + 1) % turns) * k + j
            faces.append((a, a + 1, b + 1, b))
    return put("Ring", verts, faces, mat, True)


def outline(steps):
    at = steps[0]
    out = [at]
    for step in steps[1:]:
        if step[0] == "L":
            out.append(step[1])
            at = step[1]
        elif step[0] == "C":
            p1, p2, p3 = step[1:]
            for i in range(1, 17):
                t = i / 16.0
                out.append(tuple((1 - t) ** 3 * at[k] + 3 * (1 - t) ** 2 * t * p1[k] + 3 * (1 - t) * t * t * p2[k] + t ** 3 * p3[k] for k in (0, 1)))
            at = p3
        else:
            (cx, cy), r = step[1:]
            for i in range(1, 33):
                a = math.pi * i / 32.0
                out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            at = out[-1]
    return out[:-1] if math.dist(out[0], out[-1]) < 1e-3 else out


def mark(kind, mat, shade):
    c = bpy.data.curves.new("Mark", "CURVE")
    c.dimensions = "2D"
    c.fill_mode = "BOTH"
    c.extrude, c.bevel_depth, c.bevel_resolution = 0.05, 0.044, 3
    c.offset = -0.024
    s = c.splines.new("POLY")
    points = outline(MARKS[kind])
    s.points.add(len(points) - 1)
    k = 0.047 if kind == "storm" else 0.05
    for p, (x, y) in zip(s.points, points):
        p.co = ((x - 12) * k, (12 - y) * k, 0.0, 1.0)
    s.use_cyclic_u = True
    o = bpy.data.objects.new("Mark", c)
    o.location = (0.0, 0.0, 0.33)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    # A small enamel inlay on the broad marks. Keep the outer silhouette solid.
    insets = {
        "fire": [(12, 10), ("C", (13, 14), (17, 16), (15, 19)), ("C", (11, 24), (6, 18), (12, 10))],
        "water": [(8, 10), ("C", (3, 17), (10, 22), (11, 19)), ("C", (12, 17), (7, 18), (8, 10))],
        "nature": [(6, 19), ("C", (8, 13), (14, 10), (18, 6)), ("C", (14, 13), (12, 14), (6, 19))],
        "cosmic": [(12, 7), ("L", (15, 12)), ("L", (12, 17)), ("L", (9, 12))],
    }
    if kind in insets:
        verts = [((x - 12) * k, (12 - y) * k, 0.4245) for x, y in outline(insets[kind])]
        face = list(range(len(verts)))
        if kind != "water":
            face.reverse()
        put("Inlay", verts, [face], shade, False)


def lamp(at, power, wide, code="ffffff"):
    d = bpy.data.lights.new("Lamp", "AREA")
    d.energy, d.size, d.color = power, wide, rgb(code)[:3]
    o = bpy.data.objects.new("Lamp", d)
    o.location = at
    o.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


def take(kind, out, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    code = TYPES[kind]
    glow = rgb(code)
    gem = stuff("Stone", code, Roughness=0.24, Coat_Weight=0.35, Coat_Roughness=0.12, Specular_IOR_Level=0.6, Emission_Color=glow, Emission_Strength=0.10)
    low, high = CUT[kind]
    shade = stuff("Depth", low, Roughness=0.32, Emission_Color=rgb(low), Emission_Strength=0.18)
    flash = stuff("Reflection", high, Roughness=0.23, Emission_Color=rgb(high), Emission_Strength=0.20)
    stone(gem, shade, flash)
    ring(stuff("Gold", "ffc34a", Metallic=0.88, Roughness=0.21))
    mark(kind, stuff("Cream", "fff6e2", Roughness=0.48, Emission_Color=(1.0, 0.95, 0.85, 1.0), Emission_Strength=0.30), shade)
    lamp((-3.0, 3.2, 2.6), 150, 1.8, "fff3dc")
    lamp((2.8, -1.8, 2.6), 34, 2.2, "bcd0ff")
    lamp((0.2, 3.4, 0.9), 26, 1.0, "ffffff")
    lamp((2.6, -3.8, 0.6), 50, 1.6, "ffeac4")
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("World")
    s.world.use_nodes = True
    b = next(x for x in s.world.node_tree.nodes if x.type == "BACKGROUND")
    b.inputs["Color"].default_value = (0.55, 0.62, 0.78, 1.0)
    b.inputs["Strength"].default_value = 0.42
    c = bpy.data.cameras.new("Camera")
    c.type, c.ortho_scale = "ORTHO", 2.02
    o = bpy.data.objects.new("Camera", c)
    o.location = (0, 0, 6)
    bpy.context.collection.objects.link(o)
    s.camera = o
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples, s.cycles.seed = samples, 3
    s.cycles.use_denoising = True
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = 192
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.filepath = os.path.join(os.path.abspath(out), "gem-%s.png" % kind)
    bpy.ops.render.render(write_still=True)


p = argparse.ArgumentParser()
p.add_argument("--out", required=True)
p.add_argument("--samples", type=int, default=96)
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
for name in TYPES:
    take(name, a.out, a.samples)
