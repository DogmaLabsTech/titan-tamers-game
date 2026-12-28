"""Builds Glim, the Titan-dex's guide: a little lantern firefly, our own design. Its light is what draws the holograms.

Renders the pictures the game shows (scripts/dex/dex_glim.gd puts them together): `glim-<eyes>-<mouth>.png` (the body with
each face) and `glim-wings-<n>.png` (the wings alone, behind it), all 512 x 512, see-through and in the same place.

    python3 scripts/dex/blender/build_glim.py --out <folder> [--only open-shut,wings-0] [--samples 48]

(with Blender's own Python, `pip install bpy`, or: blender -b --factory-startup -P scripts/dex/blender/build_glim.py -- --out ...)
Then scripts/dex/blender/pack_glim.py lays them on one sheet, assets/dex/guide/glim.webp.
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

EYES = ["open", "blink", "happy"]
MOUTHS = ["shut", "small", "wide", "round"]
WINGS = [0, 1, 2]


def paint(name, colour, rough=0.5, glow=0.0, coat=0.0, alpha=1.0, soft=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Emission Color"].default_value = (*colour, 1.0)
    b.inputs["Emission Strength"].default_value = glow
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Subsurface Weight"].default_value = soft
    b.inputs["Subsurface Radius"].default_value = (0.3, 0.14, 0.08)
    return m


def put(obj, mat, smooth=True):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj


def ball(name, at, size, mat, turn=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=40, location=at, rotation=turn)
    o = bpy.context.object
    o.name = name
    o.scale = size
    return put(o, mat)


def ring(name, at, big, thin, mat, flat=1.0):
    bpy.ops.mesh.primitive_torus_add(location=at, major_radius=big, minor_radius=thin, major_segments=72, minor_segments=20)
    o = bpy.context.object
    o.name = name
    o.scale.z = flat
    return put(o, mat)


def tube(name, points, thick, mat):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = thick
    c.bevel_resolution = 6
    c.use_fill_caps = True
    s = c.splines.new("BEZIER")
    s.bezier_points.add(len(points) - 1)
    for p, at in zip(s.bezier_points, points):
        p.co = at
        p.handle_left_type = p.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def on_face(x, z, out=0.0):
    """A point of the face's front at (x, z) round the head's middle (the head: a ball 1.0 wide, 0.94 deep, 0.92 tall)."""
    y = 0.94 * math.sqrt(max(0.0, 1.0 - x * x - (z / 0.92) ** 2))
    return Vector((x, -y - out, HEAD.z + z))


HEAD = Vector((0.0, 0.0, 1.55))


def build(eyes, mouth):
    teal = paint("Shell", (0.006, 0.117, 0.15), 0.28, coat=0.7)
    teal_dark = paint("ShellDark", (0.010, 0.085, 0.11), 0.32, coat=0.5)
    face = paint("Face", (0.97, 0.60, 0.27), 0.55, soft=0.25)
    ink = paint("Ink", (0.018, 0.012, 0.03), 0.12, coat=1.0)
    white = paint("White", (1.0, 1.0, 1.0), 0.3, glow=1.2)
    iris = paint("Iris", (0.24, 0.075, 0.018), 0.25)
    blush = paint("Blush", (0.99, 0.245, 0.155), 0.7, alpha=0.69)
    red = paint("Mouth", (0.30, 0.03, 0.05), 0.6)
    tongue = paint("Tongue", (0.95, 0.28, 0.26), 0.5)
    brass = paint("Brass", (0.95, 0.60, 0.16), 0.22)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.85
    light = paint("Light", (1.0, 0.47, 0.06), 0.35, glow=0.62, coat=0.6)
    core = paint("Core", (1.0, 0.74, 0.22), 0.4, glow=0.95)

    # Head: a warm face in a beetle's hood.
    ball("Head", HEAD, (1.0, 0.94, 0.92), face)
    hood = ball("Hood", HEAD + Vector((0, 0.11, 0.07)), (1.09, 1.02, 1.0), teal)
    cut = ball("HoodCut", HEAD + Vector((0, -1.02, -0.20)), (0.92, 0.95, 0.80), teal)
    b = hood.modifiers.new("Face", "BOOLEAN")
    b.object = cut
    b.solver = "EXACT"
    cut.hide_render = True
    # The hood's rim, a brass band round the face.
    pts = []
    for k in range(48):
        a = math.tau * k / 48
        x, z = 0.765 * math.cos(a), 0.655 * math.sin(a) - 0.115
        y = -math.sqrt(max(0.0, 1.0 - (x / 1.09) ** 2 - ((z - 0.07) / 1.0) ** 2)) * 1.02 + 0.11
        pts.append((x, y - 0.005, HEAD.z + z))
    c = bpy.data.curves.new("Rim", "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = 0.042
    c.bevel_resolution = 6
    s = c.splines.new("POLY")
    s.points.add(len(pts) - 1)
    for p, at in zip(s.points, pts):
        p.co = (*at, 1.0)
    s.use_cyclic_u = True
    o = bpy.data.objects.new("Rim", c)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(brass)
    for x in (-1, 1):
        for spot in ((0.40, 0.70, 0.100), (0.70, 0.47, 0.067)):
            z = spot[1]
            y = -math.sqrt(max(0.0, 1.0 - (spot[0] / 1.09) ** 2 - ((z - 0.07) / 1.0) ** 2)) * 1.02 + 0.11
            ball("Spot", (x * spot[0], y + 0.02, HEAD.z + z), (spot[2], 0.05, spot[2]), brass, (0.7, 0, x * spot[0] * 0.8))
    # A tiny lantern jewel set into the brow of the hood.
    seat = Vector((0, -0.645, HEAD.z + 0.73))
    for name, inset, width, height, mat in (("Bezel", 0, 0.155, 0.19, brass), ("Spark", 0.045, 0.102, 0.14, light)):
        ball(name, seat + Vector((0, -inset, inset)), (width, 0.075, height), mat, (-0.74, 0, 0))
    # Feelers with a light at each tip.
    for x in (-1, 1):
        tube("Feeler", [(x * 0.27, -0.05, HEAD.z + 0.98), (x * 0.42, -0.10, HEAD.z + 1.34), (x * 0.74, -0.22, HEAD.z + 1.50)], 0.043, teal_dark)
        ball("Tip", (x * 0.78, -0.24, HEAD.z + 1.50), (0.125, 0.125, 0.125), core)

    # The body: a small lantern, brass bands round warm glass.
    ball("Glass", (0, 0.06, 0.42), (0.50, 0.46, 0.47), light)
    ball("Flame", (0, -0.30, 0.36), (0.20, 0.14, 0.26), core)
    ring("BandHigh", (0, 0.05, 0.72), 0.385, 0.055, brass)
    ring("BandLow", (0, 0.06, 0.13), 0.36, 0.055, brass)
    ball("Foot", (0, 0.06, 0.04), (0.30, 0.28, 0.10), teal)
    for a in (-0.95, 0.95):
        tube("Bar", [(0.40 * math.sin(a), 0.06 - 0.38 * math.cos(a), 0.70), (0.535 * math.sin(a), 0.06 - 0.49 * math.cos(a), 0.42),
                     (0.38 * math.sin(a), 0.06 - 0.36 * math.cos(a), 0.14)], 0.026, brass)
    # Arms: one waves toward the page, the other rests.
    tube("Arm", [(0.40, -0.12, 0.62), (0.72, -0.30, 0.60), (0.98, -0.38, 0.86)], 0.070, teal)
    ball("Hand", (1.01, -0.39, 0.92), (0.135, 0.125, 0.135), face)
    tube("Arm", [(-0.40, -0.12, 0.62), (-0.62, -0.26, 0.42), (-0.52, -0.46, 0.28)], 0.070, teal)
    ball("Hand", (-0.50, -0.48, 0.27), (0.13, 0.12, 0.13), face)

    # Eyes.
    for x in (-1, 1):
        at = on_face(x * 0.315, 0.045)
        look = (0, 0, x * 0.32)
        if eyes == "open":
            ball("Eye", at + Vector((0, 0.045, 0)), (0.178, 0.085, 0.234), ink, look)
            ball("Iris", at + Vector((-x * 0.0, -0.022, -0.075)), (0.118, 0.034, 0.105), iris, look)
            ball("Pupil", at + Vector((0, -0.044, 0.018)), (0.107, 0.024, 0.139), ink, look)
            ball("Glint", at + Vector((-0.055, -0.079, 0.090)), (0.055, 0.02, 0.066), white, look)
            ball("Glint", at + Vector((0.060, -0.072, -0.085)), (0.026, 0.012, 0.030), white, look)
        else:
            up = 1.0 if eyes == "happy" else -0.55
            line = []
            for k in range(7):
                t = -1.0 + k / 3.0
                line.append(on_face(x * 0.315 + 0.165 * t, 0.015 + up * 0.10 * (1.0 - t * t), 0.012))
            tube("Lid", line, 0.034, ink)
        ball("Blush", on_face(x * 0.545, -0.225, -0.028), (0.125, 0.045, 0.080), blush, (0, 0, x * 0.62))
        # Brows.
        tube("Brow", [on_face(x * 0.21, 0.36, 0.0), on_face(x * 0.32, 0.405, 0.0), on_face(x * 0.43, 0.375, 0.0)], 0.022, ink)

    # Mouth.
    low = -0.285
    if mouth == "shut":
        line = [on_face(0.155 * t, low + 0.055 * (t * t) - 0.012, 0.008) for t in (-1, -0.66, -0.33, 0, 0.33, 0.66, 1)]
        tube("Smile", line, 0.025, ink)
    else:
        wide, tall, drop = {"small": (0.125, 0.060, 0.00), "wide": (0.185, 0.130, -0.045), "round": (0.092, 0.108, -0.02)}[mouth]
        at = on_face(0.0, low + drop)
        tilt = (-0.28, 0, 0)
        ball("Lips", at + Vector((0, 0.030, 0)), (wide + 0.026, 0.056, tall + 0.026), ink, tilt)
        ball("MouthIn", at + Vector((0, 0.012, 0)), (wide, 0.052, tall), red, tilt)
        if mouth != "small":
            ball("Tongue", at + Vector((0, -0.006, -tall * 0.52)), (wide * 0.60, 0.045, tall * 0.40), tongue, tilt)


def wings(step):
    glass = paint("Wing", (0.17, 0.74, 0.83), 0.12, glow=0.35, alpha=0.63)
    vein = paint("Vein", (0.85, 1.0, 0.96), 0.3, glow=0.9, alpha=0.9)
    lift = [0.55, 0.12, -0.34][step]
    for x in (-1, 1):
        for big in (True, False):
            long, wide = (0.74, 0.35) if big else (0.53, 0.26)
            a = lift + (0.18 if big else -0.42)
            root = Vector((x * 0.34, 0.62, 0.96 if big else 0.74))
            way = Vector((x * math.cos(a), 0.22, math.sin(a)))
            o = ball("Wing", root + way * long, (long, 0.022, wide), glass, (0, -x * a, x * 0.22))
            o.name = "Wing"
            # A curved leading edge and a fork that follows the wing through each beat.
            across = Vector((-x * math.sin(a), 0, math.cos(a)))

            def point(t, offset):
                return root + way * (long * t) + across * (wide * offset) - Vector((0, 0.045, 0))

            tube("Vein", [point(.2, 0), point(1, .05), point(1.78, .30)], .017, vein)
            tube("Fork", [point(1, .05), point(1.32, -.19), point(1.59, -.53)], .012, vein)
            tube("Edge", [point(1 - .93 * math.cos(t), .93 * math.sin(t)) for t in (0.6, 1.1, 1.6, 2.1, 2.6, 3.1)], .019, vein)


def stage(samples):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.seed = 7
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = 512
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("Room")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.78, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    s.world = w
    for name, at, power, size, colour in (("Key", (-3.2, -4.2, 5.0), 420, 2.6, (1.0, 0.93, 0.82)), ("Fill", (3.6, -3.6, 1.6), 110, 3.0, (0.75, 0.9, 1.0)),
                                          ("Rim", (1.6, 3.6, 4.2), 420, 1.6, (0.55, 1.0, 0.95))):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.size, d.color = power, size, colour
        o = bpy.data.objects.new(name, d)
        o.location = at
        o.rotation_euler = (Vector((0, 0, 1.2)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(o)
    d = bpy.data.cameras.new("Eye")
    d.type = "ORTHO"
    d.ortho_scale = 4.0
    o = bpy.data.objects.new("Eye", d)
    o.location = (0, -8, 2.3)
    o.rotation_euler = (Vector((0, 0, 1.52)) - o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    s.camera = o


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--samples", type=int, default=48)
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    jobs = ["%s-%s" % (e, m) for e in EYES for m in MOUTHS] + ["wings-%d" % n for n in WINGS]
    for job in [j for j in a.only.split(",") if j] or jobs:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        stage(a.samples)
        first, second = job.split("-")
        if first == "wings":
            wings(int(second))
        else:
            build(first, second)
        bpy.context.scene.render.filepath = os.path.join(os.path.abspath(a.out), "glim-%s.png" % job)
        bpy.ops.render.render(write_still=True)
        print("saved", bpy.context.scene.render.filepath)


main()
