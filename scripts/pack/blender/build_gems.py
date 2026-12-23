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
## The marks, on a 24 x 24 grid, y down: ("M", start), then lines, beziers and half circles.
MARKS = {
    "fire": [(12, 1), ("C", (14, 6), (20, 8), (20, 15)), ("A", (12, 15), 8), ("C", (4, 12), (5, 10), (7, 8)), ("C", (7, 10), (8, 12), (10, 12)), ("C", (9, 8), (10, 4), (12, 1))],
    "water": [(12, 1), ("C", (16, 8), (20, 11), (20, 15)), ("A", (12, 15), 8), ("C", (4, 11), (8, 8), (12, 1))],
    "nature": [(21, 3), ("C", (10, 3), (4, 8), (4, 15)), ("C", (4, 17), (4.6, 18.5), (5, 19)), ("L", (2, 22)), ("L", (4, 23)), ("L", (7, 20)), ("C", (16, 23), (22, 16), (21, 3))],
    "storm": [(14, 1), ("L", (4, 14)), ("L", (10, 14)), ("L", (8, 23)), ("L", (20, 9)), ("L", (13, 9)), ("L", (14, 1))],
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


def stone(mat):
    """A brilliant cut seen from its table: a flat middle, kites and triangles down to the girdle."""
    n = 10
    rows = [(0.50, 0.30, 0.0), (0.68, 0.215, 0.5), (0.86, 0.0, 0.0)]
    verts = [(0.0, 0.0, 0.30)]
    for radius, up, shift in rows:
        for i in range(n):
            a = math.tau * (i + shift) / n + 0.17
            verts.append((math.cos(a) * radius, math.sin(a) * radius, up))
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        a, b = 1 + i, 1 + j
        m, prev = 1 + n + i, 1 + n + (i - 1) % n
        lo, lo2 = 1 + 2 * n + i, 1 + 2 * n + j
        faces += [(a, m, b), (a, prev, lo), (a, lo, m), (m, lo, lo2), (b, m, lo2)]
    # The last kite face of each pair is made once from either side; drop doubles.
    seen, once = set(), []
    for f in faces:
        key = tuple(sorted(f))
        if key not in seen:
            seen.add(key)
            once.append(f)
    return put("Stone", verts, once, mat, False)


def ring(mat):
    verts, faces = [], []
    outline = [(0.82, -0.05), (0.835, 0.10), (0.87, 0.145), (0.92, 0.15), (0.955, 0.11), (0.985, 0.03), (0.99, -0.1)]
    turns, k = 96, len(outline)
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


def mark(kind, mat):
    c = bpy.data.curves.new("Mark", "CURVE")
    c.dimensions = "2D"
    c.fill_mode = "BOTH"
    c.extrude, c.bevel_depth, c.bevel_resolution = 0.05, 0.034, 5
    c.offset = -0.012
    s = c.splines.new("POLY")
    points = outline(MARKS[kind])
    s.points.add(len(points) - 1)
    k = 0.045
    for p, (x, y) in zip(s.points, points):
        p.co = ((x - 12) * k, (12 - y) * k, 0.0, 1.0)
    s.use_cyclic_u = True
    o = bpy.data.objects.new("Mark", c)
    o.location = (0.0, 0.0, 0.33)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)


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
    stone(gem)
    ring(stuff("Gold", "f0b64a", Metallic=1.0, Roughness=0.24))
    mark(kind, stuff("Cream", "fff6e2", Roughness=0.5, Emission_Color=(1.0, 0.95, 0.85, 1.0), Emission_Strength=0.16))
    lamp((-3.0, 3.2, 2.6), 150, 1.8, "fff3dc")
    lamp((2.8, -1.8, 2.6), 34, 2.2, "bcd0ff")
    lamp((0.2, 3.4, 0.9), 26, 1.0, "ffffff")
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
