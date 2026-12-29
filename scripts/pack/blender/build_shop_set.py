"""Builds the set of the Rip a Pack screen in headless Blender and takes its pictures (assets/pack/shop-*.png).

Needs Blender 4.2 or newer (made with 5.3). Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/pack/blender/build_shop_set.py -- \
      --out <folder> [--only back|counter|sign] [--scale 50] [--samples 64]
then `scripts/pack/blender/pack_pictures.sh <folder>` makes the game's files from them.
Refresh assets/pack/gem-*.png with build_gems.py and pack_pictures.sh first if the type seals have changed.

It is Benny's shop as Story Mode has it (scripts/story/blender/build_shop.py): plum walls, honey wood, a teal
counter, a red sign with a gold rim. Three pictures, all seen straight on by a long lens:
  back     2048x1152  the wall behind the counter; 16:9 sees all of it, 4:3 the middle 1536 px
  counter  2048x360   the counter's top and glass case with the till on it, see-through above (top edge at 187)
  sign     1020x216   the hanging sign's empty board (the game writes on it)
One Blender unit is 100 picture pixels on the plane y = 0; px() turns picture pixels into places. The pictures are
1.125 times the game's own pixels (1.5 times for the sign), and where things stand follows scripts/pack/shop_room.gd
and shop_counter.gd. Every random choice has a fixed seed.
"""

import argparse
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "assets"))
PLUM = "50345c"
HONEY = "d89a55"
HONEY_LIGHT = "ecc083"
WALNUT = "8a5230"
TEAL = "3f8583"
RED = "b32737"
GOLD = "e8b84a"
CORAL = "d9604c"
CREAM = "f6e8cc"
BOX_COLOURS = ["3f8f93", "d9604c", "7d5a9c", "e0a443", "5f9a62", "4c72b0", "c8587a"]
BOX_TYPES = ["water", "fire", "cosmic", "storm", "nature", "water", "cosmic"]

size = (2048, 1152)


def px(x, y, depth=0.0):
    return Vector(((x - size[0] / 2) / 100.0, depth, (size[1] / 2 - y) / 100.0))


def rgb(code):
    c = [int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)


def shade(code, k):
    return tuple(min(1.0, v * k) for v in rgb(code)[:3]) + (1.0,)


# ---------------------------------------------------------------- materials

_made = {}


def paint(code, rough=0.6, metal=0.0, grain=0.12, coat=0.0, scale=1.4):
    """A painted surface: its colour drifts softly, with a little brush texture."""
    key = ("paint", code, rough, metal, grain, coat, scale)
    if key in _made:
        return _made[key]
    m = bpy.data.materials.new("Paint_" + code)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    at = n.new("ShaderNodeNewGeometry")
    far = n.new("ShaderNodeTexNoise")
    far.inputs["Scale"].default_value = scale
    far.inputs["Detail"].default_value = 4.0
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[0].color = shade(code, 1.0 - grain * 1.6)
    ramp.color_ramp.elements[1].color = shade(code, 1.0 + grain)
    l.new(at.outputs["Position"], far.inputs["Vector"])
    l.new(far.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    _made[key] = m
    return m


def wood(code, along="X", rough=0.5, coat=0.15):
    """Warm wood: long soft grain along one axis, each plank a tone of its own."""
    key = ("wood", code, along, rough)
    if key in _made:
        return _made[key]
    m = bpy.data.materials.new("Wood_" + code + along)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.35
    at = n.new("ShaderNodeNewGeometry")
    who = n.new("ShaderNodeObjectInfo")
    stretch = n.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (0.35, 4.0, 5.0) if along == "X" else (5.0, 4.0, 0.35)
    shift = n.new("ShaderNodeVectorMath")
    shift.operation = "ADD"
    many = n.new("ShaderNodeVectorMath")
    many.operation = "SCALE"
    many.inputs["Scale"].default_value = 37.0
    grain = n.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 1.6
    grain.inputs["Detail"].default_value = 5.0
    grain.inputs["Distortion"].default_value = 0.8
    ramp = n.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[1].position = 0.28, 0.72
    e[0].color, e[1].color = shade(code, 0.66), shade(code, 1.16)
    tone = n.new("ShaderNodeHueSaturation")
    vary = n.new("ShaderNodeMapRange")
    vary.inputs["To Min"].default_value = 0.84
    vary.inputs["To Max"].default_value = 1.1
    l.new(at.outputs["Position"], shift.inputs[0])
    l.new(who.outputs["Random"], many.inputs[0])
    l.new(many.outputs[0], shift.inputs[1])
    l.new(shift.outputs[0], stretch.inputs["Vector"])
    l.new(stretch.outputs[0], grain.inputs["Vector"])
    l.new(grain.outputs["Fac"], ramp.inputs["Fac"])
    l.new(who.outputs["Random"], vary.inputs["Value"])
    l.new(vary.outputs["Result"], tone.inputs["Value"])
    l.new(ramp.outputs["Color"], tone.inputs["Color"])
    l.new(tone.outputs["Color"], b.inputs["Base Color"])
    _made[key] = m
    return m


def glow(code, strength):
    m = bpy.data.materials.new("Glow_" + code)
    m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = rgb(code)
    b.inputs["Emission Color"].default_value = rgb(code)
    b.inputs["Emission Strength"].default_value = strength
    return m


def glass(code="ffffff", alpha=0.12):
    m = bpy.data.materials.new("Glass_" + code)
    m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = rgb(code)
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Alpha"].default_value = alpha
    return m


def printed(path, metal=0.0, rough=0.5):
    """A picture of ours on a surface that has UVs."""
    key = ("printed", path, metal)
    if key in _made:
        return _made[key]
    m = bpy.data.materials.new("Print_" + os.path.basename(path))
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    t = n.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(ASSETS, path))
    l.new(t.outputs["Color"], b.inputs["Base Color"])
    l.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    _made[key] = m
    return m


# ---------------------------------------------------------------- shapes

def keep(o, mat, name, smooth=True):
    o.name = name
    o.data.materials.clear()
    o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def box(x0, y0, x1, y1, front, deep, mat, round_=0.06, name="Box", turn=0.0):
    """A rounded box over picture pixels x0..x1, y0..y1, its front face at depth `front`."""
    a, b = px(x0, y0), px(x1, y1)
    at = Vector(((a.x + b.x) / 2, front + deep / 2, (a.z + b.z) / 2))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=at, rotation=(0.0, turn, 0.0))
    o = bpy.context.object
    o.scale = (abs(b.x - a.x), deep, abs(a.z - b.z))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bev = o.modifiers.new("Round", "BEVEL")
    bev.width = min(round_, abs(b.x - a.x) * 0.45, abs(a.z - b.z) * 0.45, deep * 0.45)
    bev.segments = 5
    keep(o, mat, name)
    o.modifiers.new("Normals", "WEIGHTED_NORMAL").keep_sharp = False
    return o


def ball(x, y, depth, radius, mat, squash=(1.0, 1.0, 1.0), name="Ball"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=radius, location=px(x, y, depth))
    o = bpy.context.object
    o.scale = squash
    return keep(o, mat, name)


def lathe(x, y, depth, outline, mat, name="Turned", turns=48):
    """A turned thing: outline is [(radius, height above y)], in units."""
    verts, faces = [], []
    for i in range(turns):
        a = math.tau * i / turns
        for r, h in outline:
            verts.append((math.cos(a) * r, math.sin(a) * r, h))
    k = len(outline)
    for i in range(turns):
        for j in range(k - 1):
            a, b = i * k + j, ((i + 1) % turns) * k + j
            faces.append((a, b, b + 1, a + 1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    o.location = px(x, y, depth)
    return keep(o, mat, name)


def tube(points, radius, mat, name="Tube"):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = radius
    c.bevel_resolution = 5
    c.use_fill_caps = True
    s = c.splines.new("BEZIER")
    s.bezier_points.add(len(points) - 1)
    for p, at in zip(s.bezier_points, points):
        p.co = at
        p.handle_left_type = p.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    return o


def foil_pack(x, y, depth, wide, lean=0.0, turn=0.0):
    """A small Silver Crest pack, a little pillow with the game's own pack picture; its foot at y."""
    tall = wide * 1250.0 / 750.0
    across, up = 12, 18
    verts, faces, uvs = [], [], []
    for j in range(up + 1):
        for i in range(across + 1):
            u, v = i / across, j / up
            puff = (math.sin(math.pi * u) ** 0.6) * (math.sin(math.pi * min(max((v - 0.07) / 0.86, 0.0), 1.0)) ** 0.5)
            verts.append(((u - 0.5) * wide, -0.16 * wide * puff, v * tall))
    for j in range(up):
        for i in range(across):
            a = j * (across + 1) + i
            faces.append((a, a + 1, a + across + 2, a + across + 1))
    mesh = bpy.data.meshes.new("Pack")
    mesh.from_pydata(verts, [], faces)
    layer = mesh.uv_layers.new(name="UV")
    for loop in mesh.loops:
        k = loop.vertex_index
        layer.data[loop.index].uv = ((k % (across + 1)) / across, (k // (across + 1)) / up)
    o = bpy.data.objects.new("Pack", mesh)
    bpy.context.collection.objects.link(o)
    o.location = px(x, y, depth)
    o.rotation_euler = (lean, turn, 0.0)
    return keep(o, printed("pack/silver-crest.png", 0.35, 0.34), "Pack")


def sparkle(x, y, depth, wide, tall, mat):
    """Four-pointed gold foil stamp shared by the board, woodwork and till."""
    verts = [px(x, y, depth - 0.025)]
    for i in range(8):
        a = i * math.pi / 4
        r = 1.0 if i % 2 == 0 else 0.42
        verts.append(px(x + wide * r * math.cos(a), y - tall * r * math.sin(a), depth))
    mesh = bpy.data.meshes.new("Stamp")
    mesh.from_pydata(verts, [], [(0, i + 1, (i + 1) % 8 + 1) for i in range(8)])
    o = bpy.data.objects.new("Stamp", mesh)
    bpy.context.collection.objects.link(o)
    keep(o, mat, "Stamp", False)


def seal(x, y, depth, radius, code):
    # The same type symbols as on the cards. Use the packed pictures from build_gems.py.
    kind = BOX_TYPES[BOX_COLOURS.index(code)]
    bpy.ops.mesh.primitive_plane_add(size=radius * 2 / 100, location=px(x, y, depth), rotation=(math.pi / 2, 0, 0))
    keep(bpy.context.object, printed("pack/gem-%s.png" % kind), "Disc")


def booster_box(x0, y1, wide, tall, depth, code, open_=False, disc=True):
    """A box of packs with a ribbon and a printed type seal. Open ones show the packs."""
    gold = paint("ffcd65", 0.36, 0.45)
    middle = x0 + wide / 2
    if open_:
        for i in range(3):
            foil_pack(x0 + wide * (0.24 + 0.26 * i), y1 - tall * 0.18, depth + 0.12 + 0.05 * i, wide * 0.0034, -0.08, 0.05 * (i - 1))
        box(x0, y1 - tall * 0.52, x0 + wide, y1, depth, 0.7, paint(code, 0.5, coat=0.2), 0.05, "OpenBox")
        box(x0, y1 - tall * 0.49, x0 + wide, y1 - tall * 0.45, depth - 0.02, 0.06, gold, 0.01, "Binding")
        seal(middle, y1 - tall * 0.25, depth - 0.032, tall * 0.18, code)
        return
    box(x0, y1 - tall, x0 + wide, y1, depth, 0.8, paint(code, 0.5, coat=0.2), 0.05, "Box")
    box(x0 - 0.5, y1 - tall * 0.34, x0 + wide + 0.5, y1 - tall * 0.16, depth - 0.012, 0.6, paint(CREAM, 0.6), 0.012, "Band")
    if disc:
        for share in (0.12, 0.88):
            at = x0 + share * wide
            box(at - 2, y1 - tall + 2, at + 2, y1 - 2, depth - 0.02, 0.05, gold, 0.01, "Binding")
        seal(middle, y1 - tall * 0.62, depth - 0.035, min(wide * 0.30, tall * 0.32), code)
        if tall > 60:
            sparkle(middle, y1 - tall * 0.25, depth - 0.02, 7, 8, paint(code))


def shelf(x0, x1, y, front=-0.3, deep=1.3):
    box(x0, y, x1, y + 24, front, deep, wood(HONEY), 0.09, "Shelf")
    box(x0 + 6, y + 11, x1 - 6, y + 15, front - 0.01, 0.05, paint("ffca62", 0.35, 0.45), 0.012, "Fillet")
    box(x0 + 8, y + 24, x1 - 8, y + 34, front + 0.25, deep - 0.25, wood(WALNUT), 0.03, "ShelfUnder")
    for x in (x0 + 46, x1 - 46):
        box(x - 9, y + 24, x + 9, y + 76, front + 0.4, 0.8, wood(HONEY, "Z"), 0.06, "Bracket")


def plant(x, y, depth, rng, trail):
    lathe(x, y, depth, [(0.0, 0.0), (0.27, 0.0), (0.33, 0.06), (0.41, 0.46), (0.46, 0.48), (0.46, 0.6), (0.4, 0.62), (0.38, 0.55), (0.0, 0.52)],
          paint(CORAL, 0.7), "Pot")
    greens = [paint(c, 0.6, grain=0.2) for c in ("50ae56", "a4cf4d", "248764")]
    for i in range(46):
        a = rng.uniform(0.0, math.tau)
        out = rng.uniform(0.1, 0.62)
        up = rng.uniform(0.55, 1.18) - out * 0.3
        leaf(px(x, y, depth) + Vector((math.cos(a) * out, math.sin(a) * out * 0.6, up)), rng.uniform(0.14, 0.24), a, rng, greens[i % 3])
    for k in range(trail):
        side = -0.34 + 0.68 * k / max(trail - 1, 1)
        long_ = rng.uniform(0.8, 1.7)
        pts = [px(x, y, depth) + Vector((side * (1.0 + 0.5 * t), -0.42 - 0.1 * math.sin(t * 3.0), 0.6 - long_ * t * t - 0.05 * t)) for t in (0.0, 0.33, 0.66, 1.0)]
        tube(pts, 0.016, greens[2], "Vine")
        for i in range(int(long_ * 9)):
            t = (i + 0.5) / (long_ * 9)
            at = px(x, y, depth) + Vector((side * (1.0 + 0.5 * t), -0.46 - 0.1 * math.sin(t * 3.0), 0.6 - long_ * t * t - 0.05 * t))
            leaf(at + Vector((0.07 if i % 2 else -0.07, 0.0, 0.0)), rng.uniform(0.09, 0.14), i, rng, greens[i % 3])


def leaf(at, length, turn, rng, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=1.0, location=at)
    o = bpy.context.object
    o.scale = (length * 0.62, length * 0.16, length)
    o.rotation_euler = (rng.uniform(-0.6, 0.5), rng.uniform(-1.1, 1.1), turn)
    keep(o, mat, "Leaf")


def jar(x, y, depth, rng):
    lathe(x, y, depth, [(0.0, 0.0), (0.34, 0.0), (0.4, 0.06), (0.4, 0.66), (0.33, 0.78), (0.33, 0.84)], glass("cfe8ea", 0.2), "Jar")
    lathe(x, y, depth, [(0.0, 0.84), (0.37, 0.84), (0.37, 0.95), (0.0, 0.99)], wood(HONEY), "Lid")
    for i in range(38):
        a, r, h = rng.uniform(0, math.tau), rng.uniform(0.0, 0.29), rng.uniform(0.07, 0.56)
        code = ("ff6a4d", "4aa8ff", "63c76a", "ffc93c", "a26bff")[i % 5]
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.085, location=px(x, y, depth) + Vector((math.cos(a) * r, math.sin(a) * r, h)),
                                              rotation=(a, r * 9, h * 7))
        keep(bpy.context.object, paint(code, 0.18, coat=0.6, grain=0.05), "Gem", False)


def toy(x, y, depth):
    """A round soft toy of our own: a mint blob with a leaf and two dot eyes."""
    body = paint("8fd0b0", 0.9)
    ball(x, y - 40, depth, 0.42, body, (1.0, 0.85, 0.94), "Toy")
    for side in (-1, 1):
        ball(x + side * 26, y - 8, depth - 0.18, 0.12, body, name="Foot")
        ball(x + side * 14, y - 48, depth - 0.34, 0.042, paint("2a2036", 0.3), (1.0, 0.6, 1.25), "Eye")
        ball(x + side * 14 - 1, y - 50, depth - 0.366, 0.016, glow(CREAM, 0.6), name="Catchlight")
        ball(x + side * 25, y - 37, depth - 0.31, 0.05, paint("f2a0a0", 0.9), (1.2, 0.4, 0.7), "Cheek")
    tube([px(x - 5, y - 38, depth - 0.36), px(x, y - 35, depth - 0.36), px(x + 5, y - 38, depth - 0.36)],
         0.013, paint("482539"), "Smile")
    rng = random.Random(4)
    leaf(px(x, y - 92, depth), 0.16, 0.4, rng, paint("63a855", 0.6))


def binders(x, y, depth, codes):
    for i, code in enumerate(codes):
        x0 = x + i * 31
        tall = 128 - (i * 7) % 15
        box(x0, y - tall, x0 + 28, y, depth, 0.9, paint(code, 0.55, coat=0.15), 0.07, "Binder")
        box(x0 + 5, y - tall + 20, x0 + 23, y - tall + 46, depth - 0.012, 0.1, paint(CREAM, 0.7), 0.01, "Spine")
        for dy in (10, tall - 12):
            box(x0 + 2, y - dy, x0 + 26, y - dy + 4, depth - 0.014, 0.05, paint(GOLD, 0.3, 0.55), 0.01, "SpineBand")
        sparkle(x0 + 14, y - tall + 33, depth - 0.024, 7, 10, paint(code))
        ball(x0 + 14, y - 22, depth, 0.05, paint(GOLD, 0.3, 0.9), (1.0, 0.4, 1.0), "Ring")


def cup(x, y, depth):
    gold = paint(GOLD, 0.24, 0.95, grain=0.05)
    lathe(x, y, depth, [(0.0, 0.0), (0.26, 0.0), (0.26, 0.12), (0.16, 0.16), (0.06, 0.24), (0.06, 0.4), (0.2, 0.5), (0.31, 0.72), (0.33, 0.95), (0.3, 0.95), (0.26, 0.7), (0.0, 0.52)], gold, "Cup")
    for side in (-1, 1):
        c = px(x, y, depth)
        tube([c + Vector((side * 0.3, 0, 0.86)), c + Vector((side * 0.48, 0, 0.82)), c + Vector((side * 0.44, 0, 0.62)), c + Vector((side * 0.24, 0, 0.56))], 0.032, gold, "Handle")


def picture_frame(x, y, wide, tall, turn):
    b = 15
    for x0, y0, x1, y1, along in ((-wide / 2 - b, -tall / 2 - b, wide / 2 + b, -tall / 2, "X"), (-wide / 2 - b, tall / 2, wide / 2 + b, tall / 2 + b, "X"),
                                  (-wide / 2 - b, -tall / 2 - b, -wide / 2, tall / 2 + b, "Z"), (wide / 2, -tall / 2 - b, wide / 2 + b, tall / 2 + b, "Z")):
        box(x + x0, y + y0, x + x1, y + y1, 0.55, 0.26, wood(HONEY, along), 0.05, "Frame")
    box(x - wide / 2 - 4, y - tall / 2 - 4, x + wide / 2 + 4, y + tall / 2 + 4, 0.62, 0.3, paint(CREAM, 0.8, grain=0.05), 0.01, "Mat")


# ---------------------------------------------------------------- the three pictures

def back(rng):
    # The wall, a rail to hang things from and a darker panel below.
    box(-300, -200, 2348, 1400, 0.95, 0.3, paint(PLUM, 0.85, grain=0.16, scale=0.55), 0.02, "Wall")
    box(-300, 168, 2348, 190, 0.78, 0.3, wood(HONEY), 0.07, "Rail")
    brass = paint("ffc350", 0.35, 0.44)
    for x in range(24, 2080, 80):
        for y in (24, 104):
            sparkle(x, y, 0.945, 9, 14, paint("694661"))
            sparkle(x + 40, y + 40, 0.945, 4, 6, paint("83556e"))
    for i in range(24):
        x0 = -300 + i * 112
        box(x0, 860, x0 + 108, 1400, 0.84, 0.2, wood(WALNUT, "Z"), 0.035, "Panel")
    box(-300, 838, 2348, 868, 0.7, 0.4, wood(HONEY), 0.08, "Dado")

    # The niche the pack hangs before: boards in a round-edged frame.
    left, right, top, bottom = 690, 1358, 214, 1100
    y = top
    while y < bottom:
        box(left - 6, y + 1.5, right + 6, y + 62.5, 0.52, 0.3, wood(HONEY_LIGHT, rough=0.62), 0.035, "Board")
        y += 64
    for x0, y0, x1, y1, along in ((left - 34, top - 34, right + 34, top + 4, "X"), (left - 34, top - 34, left + 4, bottom, "Z"), (right - 4, top - 34, right + 34, bottom, "Z")):
        box(x0, y0, x1, y1, 0.02, 0.9, wood(WALNUT, along, 0.42, 0.4), 0.12, "Niche")
        inset = 11
        box(x0 + inset, y0 + inset, x1 - inset, y1 - (inset if along == "X" else 0), -0.04, 0.3, paint("187477", 0.48), 0.05, "NicheTrim")
    for side in (-1, 1):
        x = 1024 + side * 349
        for y in range(222, 1070, 128):
            sparkle(x, y, -0.06, 9, 23, brass)
        box(x - 2 - side * 16, top, x + 2 - side * 16, bottom, 0.015, 0.12, brass, 0.01, "Gilt")
        # Short diagonal braces outside the foil pack's silhouette.
        box(x - side * 58 - 9, top - 42, x - side * 58 + 9, top + 126, 0.13, 0.18,
            wood(WALNUT), 0.04, "Brace", -side * math.pi / 4)
        sparkle(x - side * 45, top + 27, 0.49, 13, 18, brass)

    # Left: three shelves. Benny stands before the lower two, so they hold big calm shapes.
    shelf(20, 640, 352)
    plant(92, 352, 0.25, rng, 5)
    booster_box(172, 352, 92, 118, 0.1, BOX_COLOURS[0])
    booster_box(270, 352, 92, 118, 0.1, BOX_COLOURS[1])
    booster_box(221, 234, 92, 40, 0.16, BOX_COLOURS[3])
    toy(424, 352, 0.2)
    jar(520, 352, 0.25, rng)
    foil_pack(598, 352, 0.3, 0.52, -0.1)
    shelf(20, 640, 572)
    for i, (x0, k) in enumerate(((36, 1), (138, 4), (240, 2))):
        booster_box(x0, 572, 96, 126, 0.1, BOX_COLOURS[k], i == 1)
    for i in range(3):
        booster_box(372 + i * 86, 572, 80, 104, 0.3, BOX_COLOURS[(5 + i) % 7], disc=False)
    shelf(20, 640, 792)
    binders(40, 792, 0.1, ["3f8f93", "e0a443", "7d5a9c", "d9604c", "5f9a62", "4c72b0"])
    booster_box(250, 792, 96, 126, 0.1, BOX_COLOURS[3], True)
    # No gold discs behind Benny: they look like earrings on him.
    booster_box(380, 792, 110, 84, 0.3, BOX_COLOURS[0], disc=False)
    booster_box(500, 792, 110, 84, 0.3, BOX_COLOURS[2], disc=False)

    # Right: the board the neon hangs on, two frames, more shelves.
    box(1404, 358, 1668, 470, 0.5, 0.3, wood(WALNUT), 0.12, "NeonBoard")
    picture_frame(1536, 594, 204, 190, 0.0)
    picture_frame(1536, 828, 204, 190, 0.0)
    shelf(1712, 2040, 352)
    booster_box(1726, 352, 90, 116, 0.1, BOX_COLOURS[2])
    booster_box(1824, 352, 90, 116, 0.1, BOX_COLOURS[4], True)
    plant(1976, 352, 0.25, rng, 4)
    shelf(1712, 2040, 572)
    binders(1728, 572, 0.1, ["c8587a", "4c72b0", "e0a443", "3f8f93", "7d5a9c", "d9604c"])
    cup(1974, 572, 0.2)
    shelf(1712, 2040, 792)
    jar(1772, 792, 0.2, rng)
    booster_box(1836, 792, 92, 120, 0.1, BOX_COLOURS[1])
    booster_box(1936, 792, 92, 120, 0.1, BOX_COLOURS[0])

    # A string of bulbs along the rail, in swags.
    cord = paint("4a3040", 0.8)
    bulb = glow("ffd58a", 7.0)
    for k in range(7):
        x0, x1 = -60 + k * 310, 250 + k * 310
        spots = [px(x0 + (x1 - x0) * t, 176 + 46 * math.sin(math.pi * t) ** 0.8 - 14, 0.42) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        tube(spots, 0.018, cord, "Cord")
        for t in (0.12, 0.37, 0.63, 0.88):
            if left - 40 < x0 + (x1 - x0) * t < right + 40:
                continue
            y = 176 + 46 * math.sin(math.pi * t) ** 0.8
            ball(x0 + (x1 - x0) * t, y + 6, 0.42, 0.085, bulb, (1.0, 1.0, 1.2), "Bulb")
            ball(x0 + (x1 - x0) * t, y - 6, 0.42, 0.05, cord, name="Socket")

    light("AREA", px(260, -420, -13), px(900, 640, 0.8), 2700, "ffe0b0", 6.0)
    light("AREA", px(1900, 300, -14), px(1200, 700, 0.8), 1000, "c4c8ff", 9.0)
    light("AREA", px(1024, 90, -2.6), px(1024, 560, 0.5), 260, "ffd9a0", 2.6)
    world("7a6a90", 0.6)
    camera(0.0026)


def counter(rng):
    top = 187
    # The till first, then the plank (a little seen from above) and the glass case under it.
    till(340, top - 2)
    box(-300, top, 2348, top + 34, -0.5, 2.6, wood(HONEY, rough=0.36, coat=0.5), 0.15, "Top")
    box(-300, top + 32, 2348, top + 48, -0.34, 2.0, wood(WALNUT), 0.05, "Lip")
    brass = paint("ffcc5a", 0.3, 0.55)
    box(-300, top + 24, 2348, top + 30, -0.51, 0.12, brass, 0.02, "Edge")
    box(-300, 346, 2348, 460, -0.42, 1.0, wood(HONEY), 0.1, "Foot")
    box(-300, top + 40, 2348, 460, 1.5, 0.2, paint(TEAL, 0.85, grain=0.1, scale=0.6), 0.02, "CaseBack")
    box(-300, 332, 2348, 350, -0.1, 1.6, paint("2f6467", 0.9), 0.02, "Felt")
    for x in (-40, 470, 1578, 2088):
        box(x - 17, top + 44, x + 17, 352, -0.36, 0.5, wood(HONEY, "Z"), 0.08, "Post")
        for y in (236, 334):
            box(x - 20, y, x + 20, y + 12, -0.38, 0.48, brass, 0.035, "Cap")
        sparkle(x, 287, -0.37, 11, 23, brass)
    # Seen through the glass: packs and gems at the sides, only calm felt in the middle, where the words stand.
    for x in list(range(26, 440, 78)) + list(range(1630, 2060, 78)):
        foil_pack(x, 336, 0.7, 0.44, -0.12, 0.03 * ((x // 78) % 3 - 1))
    for i, x in enumerate((606, 1376, 1456, 1536)):
        ball(x, 330, 0.7, 0.37, paint("9d2056", 0.8), (1.0, 0.8, 0.4), "Cushion")
        lathe(x, 335, 0.7, [(0.36, 0), (0.36, 0.06), (0.32, 0.09)], brass, "Stand")
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.27, location=px(x, 294, 0.6), rotation=(0.4, i, 0.2))
        keep(bpy.context.object, paint(("4aa8ff", "ffc93c", "a26bff", "63c76a")[i], 0.12, coat=1.0, grain=0.05), "Gem", False)
        light("AREA", px(x - 14, 262, 0.2), px(x, 296, 0.6), 5, "fff2dc", 0.3)
    box(-300, top + 46, 2348, 350, -0.22, 0.02, glass("bfe6ea", 0.045), 0.0, "Glass")
    for x in (246, 1810):
        light("AREA", px(x, 275, 0.02), px(x, 312, 0.85), 11, "d5ffff", 0.32, 4.0)
        for offset, width in ((0, 32), (40, 9)):
            box(x + offset, 216, x + offset + width, 368, -0.245, 0.01, glass("e4ffff", 0.09),
                0, "Reflection", math.pi / 7)
    light("AREA", px(300, -900, -9), px(900, 260, 0.0), 1500, "ffe0b0", 6.0)
    light("AREA", px(1900, -300, -12), px(1200, 260, 0.0), 420, "a9c4ff", 8.0)
    light("AREA", px(1024, top + 70, 0.3), px(1024, 420, 0.9), 70, "ffcf90", 1.0, 24.0)
    world("7a6a90", 0.65)
    camera(0.0, 0.05)


def till(x, y):
    red, dark, gold = paint(CORAL, 0.4, coat=0.5), paint("7c2b30", 0.5), paint(GOLD, 0.26, 0.9, grain=0.05)
    box(x - 72, y - 24, x + 72, y, -0.1, 1.1, dark, 0.07, "Drawer")
    ball(x, y - 12, -0.12, 0.05, gold, name="Knob")
    box(x - 64, y - 74, x + 64, y - 22, 0.05, 0.9, red, 0.17, "Body")
    box(x - 40, y - 118, x + 40, y - 68, 0.35, 0.5, red, 0.16, "Head")
    box(x - 35, y - 113, x + 35, y - 77, 0.33, 0.2, gold, 0.05, "Bezel")
    box(x - 30, y - 110, x + 30, y - 82, 0.30, 0.2, paint("16354a"), 0.05, "Window")
    mint = glow("75ffcb", 1.3)
    for i in (-1, 0, 1):
        at = x + i * 17
        box(at - 6, y - 105, at + 6, y - 87, 0.28, 0.05, mint, 0.02, "Digit")
        box(at - 3, y - 102, at + 3, y - 90, 0.27, 0.03, paint("113a41"), 0.012, "DigitInset")
    box(x - 67, y - 28, x + 67, y - 22, 0.0, 0.96, gold, 0.025, "TillTrim")
    for row in range(3):
        for k in range(4):
            colour = ("ffc448" if row < 2 else "46cdb2") if k == 3 else CREAM
            ball(x - 42 + k * 28, y - 62 + row * 14, 0.05, 0.075, paint(colour, 0.5), (1.25, 0.6, 0.8), "Key")
    tube([px(x + 64, y - 48, 0.3), px(x + 80, y - 50, 0.3), px(x + 84, y - 78, 0.2)], 0.035, gold, "Crank")
    ball(x + 84, y - 84, 0.2, 0.08, paint("3a2408", 0.4), name="Grip")


def sign(rng):
    rope = paint("c9a06a", 0.9, grain=0.2)
    for x in (150, size[0] - 150):
        tube([px(x, -20, 0.3), px(x, 14, 0.3), px(x, 46, 0.3)], 0.055, rope, "Rope")
        ball(x, 44, 0.02, 0.1, paint(GOLD, 0.3, 0.9), name="Stud")
    box(36, 34, size[0] - 36, 194, 0.1, 0.5, wood(WALNUT, rough=0.4), 0.26, "Back")
    gold = paint("ffca56", 0.33, 0.35, grain=0.08, coat=0.4)
    box(44, 40, size[0] - 44, 186, -0.05, 0.4, gold, 0.18, "Rim")
    box(56, 52, size[0] - 56, 174, -0.12, 0.4, paint("6a182f"), 0.12, "Inset")
    box(61, 57, size[0] - 61, 169, -0.16, 0.4, wood(RED, rough=0.6), 0.10, "Face")
    for y in (63, 160):
        box(100, y, 920, y + 3, -0.161, 0.05, gold, 0.01, "Pinstripe")
    for x in (94, size[0] - 94):
        for y in (78, 148):
            ball(x, y, -0.17, 0.06, gold, (1.0, 0.6, 1.0), "Stud")
        sparkle(x, 113, -0.17, 23, 27, gold)
    light("AREA", px(100, -700, -9), px(510, 110, 0.0), 1020, "ffe6bf", 4.0)
    light("AREA", px(1000, 300, -10), px(510, 110, 0.0), 160, "a9c4ff", 6.0)
    world("8a7a90", 0.5)
    camera(0.0)


# ---------------------------------------------------------------- camera, light, render

def light(kind, at, to, power, code, wide, long_=None):
    d = bpy.data.lights.new("Light", kind)
    d.energy = power
    d.color = rgb(code)[:3]
    d.size = wide
    if long_:
        d.shape = "RECTANGLE"
        d.size, d.size_y = long_, wide
    o = bpy.data.objects.new("Light", d)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


def world(code, strength):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    b = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND")
    b.inputs["Color"].default_value = rgb(code)
    b.inputs["Strength"].default_value = strength


def camera(blur, above=0.0):
    """A long lens 45 units away; blur softens what lies behind the plane y = 0. above: how far it looks down."""
    far = 45.0
    c = bpy.data.cameras.new("Camera")
    c.sensor_width = 36.0
    c.lens = 36.0 * far / (size[0] / 100.0)
    if blur > 0.0:
        c.dof.use_dof = True
        c.dof.focus_distance = far - 6.0
        c.dof.aperture_fstop = c.lens / 1000.0 / (blur * 40.0)
    o = bpy.data.objects.new("Camera", c)
    o.location = (0.0, -far * math.cos(above), far * math.sin(above))
    o.rotation_euler = (math.pi / 2 - above, 0.0, 0.0)
    bpy.context.collection.objects.link(o)
    bpy.context.scene.camera = o


def use_gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except TypeError:
            continue
        found = [d for d in prefs.devices if d.type == kind]
        if found:
            for d in prefs.devices:
                d.use = d.type == kind
            return True
    return False


def take(name, out, scale, samples):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "GPU" if use_gpu() else "CPU"
    s.cycles.samples = samples
    s.cycles.seed = 7
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.max_bounces = 6
    s.render.film_transparent = name != "back"
    s.render.resolution_x, s.render.resolution_y = size
    s.render.resolution_percentage = scale
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB" if name == "back" else "RGBA"
    s.render.filepath = os.path.join(out, "shop-%s.png" % name)
    bpy.ops.render.render(write_still=True)


SETS = {"back": (back, (2048, 1152)), "counter": (counter, (2048, 360)), "sign": (sign, (1020, 216))}


def main():
    global size
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--only", choices=list(SETS), action="append")
    p.add_argument("--scale", type=int, default=100)
    p.add_argument("--samples", type=int, default=64)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    for name in a.only or SETS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _made.clear()
        build, size = SETS[name]
        build(random.Random(1222))
        take(name, out, a.scale, a.samples)


main()
