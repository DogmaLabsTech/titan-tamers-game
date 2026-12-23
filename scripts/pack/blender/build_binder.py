"""Models the card binder's open cover and one of its rings in headless Blender and takes their pictures.

Needs Blender 4.2 or newer (made with 5.3). Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/pack/blender/build_binder.py -- --out <folder> [--samples 96]
Writes binder-cover.png, 768x768, see-through outside: an open leather book with its spine on the left, a stitched edge and
folded gold corners, and a stack of pages with a night-blue one on top. CardBinder cuts it in nine (MARGIN from each edge),
so it fits any size: the stitches repeat a whole number of times between the corners. And binder-ring.png, 150x72: a steel ring from the cover into the page.
"""

import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

SIDE = 768
## The corners of the nine pieces, in picture pixels, and the empty edge round the book.
MARGIN, EDGE = 144, 14
STITCH = 20.0
## The spine's width, the leather on the other sides, and how far the pages under the top one stick out.
SPINE, LEATHER, STACK = 50, 28, 14


def rgb(code):
    c = [int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)


def stuff(name, code, rough, metal=0.0, bump=0.0, grain=8.0, drift=0.0, worn=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = rgb(code)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    at = n.new("ShaderNodeNewGeometry")
    if bump:
        t = n.new("ShaderNodeTexVoronoi")
        t.inputs["Scale"].default_value = grain
        h = n.new("ShaderNodeBump")
        h.inputs["Strength"].default_value = bump
        h.inputs["Distance"].default_value = 0.05
        l.new(at.outputs["Position"], t.inputs["Vector"])
        l.new(t.outputs["Distance"], h.inputs["Height"])
        l.new(h.outputs["Normal"], b.inputs["Normal"])
    if worn:
        # Rubbed lighter where the leather turns over an edge.
        x = n.new("ShaderNodeSeparateXYZ")
        r = n.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.45, 0.93
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = rgb(worn), rgb(code)
        l.new(at.outputs["True Normal"], x.inputs["Vector"])
        l.new(x.outputs["Z"], r.inputs["Fac"])
        l.new(r.outputs["Color"], b.inputs["Base Color"])
    if drift:
        t = n.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = 0.9
        r = n.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.3, 0.7
        r.color_ramp.elements[0].color = tuple(v * (1 - drift) for v in rgb(code)[:3]) + (1,)
        r.color_ramp.elements[1].color = tuple(min(1, v * (1 + drift)) for v in rgb(code)[:3]) + (1,)
        l.new(at.outputs["Position"], t.inputs["Vector"])
        l.new(t.outputs["Fac"], r.inputs["Fac"])
        l.new(r.outputs["Color"], b.inputs["Base Color"])
    return m


def slab(x0, y0, x1, y1, low, high, round_, bevel, mat, name, turn=0.0):
    """A rounded sheet lying flat, over picture pixels, from `low` to `high`."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.fill_mode = "2D", "BOTH"
    s = c.splines.new("POLY")
    pts = []
    w, h, r = (x1 - x0) / 100, (y1 - y0) / 100, round_ / 100
    for k, (cx, cy) in enumerate(((w / 2 - r, h / 2 - r), (-w / 2 + r, h / 2 - r), (-w / 2 + r, -h / 2 + r), (w / 2 - r, -h / 2 + r))):
        for i in range(13):
            a = math.pi / 2 * (k + i / 12)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    s.points.add(len(pts) - 1)
    for p, (x, y) in zip(s.points, pts):
        p.co = (x, y, 0, 1)
    s.use_cyclic_u = True
    c.offset = -bevel
    c.bevel_depth, c.bevel_resolution = bevel, 6
    c.extrude = max((high - low) / 2 - bevel, 0.0)
    o = bpy.data.objects.new(name, c)
    o.location = (((x0 + x1) / 2 - size[0] / 2) / 100, (size[1] / 2 - (y0 + y1) / 2) / 100, (low + high) / 2)
    o.rotation_euler = (0, 0, turn)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    return o


def bead(x, y, z, long_, thick, turn, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=((x - size[0] / 2) / 100, (size[1] / 2 - y) / 100, z), rotation=(0, 0, turn))
    o = bpy.context.object
    o.scale = (long_, thick, thick)
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True


def plate(points, low, high, bevel, mat, name):
    """A flat piece of any outline, in picture pixels."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.fill_mode = "2D", "BOTH"
    s = c.splines.new("POLY")
    s.points.add(len(points) - 1)
    for p, (x, y) in zip(s.points, points):
        p.co = ((x - size[0] / 2) / 100, (size[1] / 2 - y) / 100, 0, 1)
    s.use_cyclic_u = True
    c.offset, c.bevel_depth, c.bevel_resolution = -bevel, bevel, 6
    c.extrude = max((high - low) / 2 - bevel, 0.0)
    o = bpy.data.objects.new(name, c)
    o.location.z = (low + high) / 2
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)


def corner(sx, sy, mat, dark):
    """Folded metal over the cover's corner: a triangle with a soft inner side, its raised lip and one rivet."""
    def put(points):
        return [(SIDE - x if sx else x, SIDE - y if sy else y) for x, y in points]

    def outline(leg, inset):
        o, r = EDGE - 5 + inset, 34.0 - inset * 0.6
        pts = [(o + leg, o)]
        pts += [(o + r - math.sin(a) * r, o + r - math.cos(a) * r) for a in [math.pi / 2 * i / 10 for i in range(11)]]
        pts.append((o, o + leg))
        # The long side bends in a little.
        for i in range(1, 12):
            t = i / 12
            bend = math.sin(math.pi * t) * leg * 0.10
            pts.append((o + leg * t - bend, o + leg * (1 - t) - bend))
        return pts

    plate(put(outline(98, 0)), 0.02, 0.33, 0.07, mat, "Corner")
    plate(put(outline(66, 9)), 0.30, 0.355, 0.02, mat, "CornerLip")
    x, y = put([(EDGE + 25, EDGE + 25)])[0]
    bead(x, y, 0.35, 0.075, 0.075, 0, dark)


def cover():
    leather = stuff("Leather", "93392f", 0.46, bump=0.30, grain=24.0, worn="d98a62")
    gold = stuff("Gold", "f3bd55", 0.30, 1.0)
    dark = stuff("Rivet", "a86a1c", 0.3, 1.0)
    thread = stuff("Thread", "ffe2b0", 0.8)
    slab(EDGE, EDGE, SIDE - EDGE, SIDE - EDGE, -0.1, 0.18, 36, 0.12, leather, "Cover")
    # The spine: a round ridge with a groove beside it and gold bands near its ends.
    slab(EDGE - 3, EDGE - 4, EDGE + SPINE - 8, SIDE - EDGE + 4, -0.1, 0.42, 20, 0.2, leather, "Spine")
    for y in (EDGE + 40, EDGE + 58, SIDE - EDGE - 40, SIDE - EDGE - 58):
        slab(EDGE - 5, y - 4, EDGE + SPINE - 6, y + 4, 0.0, 0.445, 4, 0.03, gold, "Band")
    # The pages: the ones underneath show as thin edges at the right and the bottom.
    left, top, right, low = EDGE + SPINE, EDGE + LEATHER, SIDE - EDGE - LEATHER, SIDE - EDGE - LEATHER
    slab(left - 6, top - 5, right + 5, low + 5, 0.1, 0.19, 16, 0.02, stuff("Bed", "4d1d1c", 0.7), "Bed")
    codes = ("dfe5f4", "93a2d4", "eef1fa", "8797cc")
    for i, code in enumerate(codes):
        out = STACK * (1 - i / len(codes))
        slab(left + 2, top + 4, right - STACK + out, low - STACK + out, 0.15 + i * 0.03, 0.20 + i * 0.03, 12, 0.012, stuff("Sheet", code, 0.6), "Sheet")
    slab(left, top, right - STACK, low - STACK, 0.24, 0.335, 14, 0.022, stuff("Page", "27336d", 0.9, bump=0.12, grain=30.0, drift=0.06), "Page")
    # The page's welded hem.
    x0, y0, x1, y1 = left + 6, top + 6, right - STACK - 6, low - STACK - 6
    hem = stuff("Hem", "3a4889", 0.6)
    for a0, b0, a1, b1 in ((x0, y0, x1, y0 + 2.4), (x0, y1 - 2.4, x1, y1), (x0, y0, x0 + 2.4, y1), (x1 - 2.4, y0, x1, y1)):
        slab(a0, b0, a1, b1, 0.32, 0.352, 1.2, 0.006, hem, "Hem")
    # Stitches along the leather, a whole number of them between the corners.
    many = round((SIDE - 2 * MARGIN) / STITCH)
    step = (SIDE - 2 * MARGIN) / many
    into = EDGE + LEATHER * 0.5
    for k in range(-3, many + 3):
        at = MARGIN + (k + 0.5) * step
        for a, b, turn in ((at, into, 0), (at, SIDE - into, 0), (SIDE - into, at, math.pi / 2)):
            bead(a, b, 0.182, 0.058, 0.02, turn, thread)
    for sy in (0, 1):
        corner(1, sy, gold, dark)


def ring():
    steel = stuff("Steel", "dfe6f5", 0.22, 1.0)
    dark = stuff("Hole", "12183a", 0.9)
    slab(112, 24, 136, 48, 0.0, 0.02, 12, 0.005, dark, "Hole")
    c = bpy.data.curves.new("Ring", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", 0.062, 8, True
    s = c.splines.new("POLY")
    s.points.add(32)
    for i, p in enumerate(s.points):
        a = math.pi * i / 32
        p.co = (-math.cos(a) * 0.49, 0.02, math.sin(a) * 0.36 - 0.03, 1)
    o = bpy.data.objects.new("Ring", c)
    bpy.context.collection.objects.link(o)
    c.materials.append(steel)


def sun(at, power, code):
    d = bpy.data.lights.new("Lamp", "SUN")
    d.energy, d.angle, d.color = power, 0.6, rgb(code)[:3]
    o = bpy.data.objects.new("Lamp", d)
    o.location = at
    o.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


p = argparse.ArgumentParser()
p.add_argument("--out", required=True)
p.add_argument("--samples", type=int, default=96)
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
size = (0, 0)
for name, build, size in (("binder-cover", cover, (SIDE, SIDE)), ("binder-ring", ring, (150, 72))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    # Suns light every side of the cover alike, so its pieces fit at any size without a seam.
    sun((-6, 9, 11), 2.2, "fff0d8")
    sun((9, -7, 10), 0.8, "c0d0ff")
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("World")
    s.world.use_nodes = True
    b = next(x for x in s.world.node_tree.nodes if x.type == "BACKGROUND")
    b.inputs["Color"].default_value = (0.62, 0.62, 0.74, 1.0)
    b.inputs["Strength"].default_value = 0.6
    c = bpy.data.cameras.new("Camera")
    c.type, c.ortho_scale = "ORTHO", max(size) / 100
    o = bpy.data.objects.new("Camera", c)
    o.location = (0, 0, 10)
    bpy.context.collection.objects.link(o)
    s.camera = o
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples, s.cycles.seed, s.cycles.use_denoising = a.samples, 5, True
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y = size
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    s.render.filepath = os.path.join(os.path.abspath(a.out), name + ".png")
    bpy.ops.render.render(write_still=True)
