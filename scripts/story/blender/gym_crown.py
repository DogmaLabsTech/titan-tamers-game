"""Turned capitals, gate fires and the fire gym's mark, in room_kit's Godot metres."""

import math
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.dont_write_bytecode = True

import bmesh
from mathutils import Matrix
from room_kit import C, Kit, at


def column_cap(k, c, x, south):
    """A flared neck, rolled gold edge and padded dome. Adjacent profiles share their rim."""
    m = Matrix.Translation(at(x, 0, south))

    def turn(kit, profile, colour):
        first = len(kit.faces)
        kit.lathe(profile, c[colour], seg=28, m=m, paint="fabric" if colour == "type" else None)
        # A lathe open at both ends can be flipped by Blender's normal recalculation.
        # The first face starts on the east side, facing outwards on every profile.
        a, b, d = (kit.verts[i] for i in kit.faces[first][:3])
        if (b - a).cross(d - a).x < 0:
            for face in kit.faces[first:]:
                face.reverse()

    neck, inset, stud = (0.295, 2.765), (0.24, 2.95), (0.072, 3.033)
    turn(k.trim, [(0.2, 2.64), neck], "navy")
    turn(k.hall, [neck, (0.32, 2.85), (0.292, 2.918), inset], "gold")
    turn(k.cloth, [inset, (0.165, 3.007), stud], "type")
    turn(k.hall, [stud, (0.046, 3.065), (0, 3.08)], "gold")


def flame(kit, c):
    """Split one round belly into three tapering tongues. The tips curl north to show from above."""
    tip, middle, foot = c["flames"]
    bm = bmesh.new()

    def ring(n, x, up, south, rx, depth, start=0):
        angles = (math.tau * (i + start) / n for i in range(n))
        return [bm.verts.new(at(x + rx * math.cos(a), up, south - depth * math.sin(a))) for a in angles]

    def join(low, high):
        for i in range(len(low)):
            bm.faces.new((low[i - 1], low[i], high[i], high[i - 1]))
        return high

    def point(row, x, up, south):
        end = bm.verts.new(at(x, up, south))
        for i in range(len(row)):
            bm.faces.new((row[i - 1], row[i], end))

    base = ring(12, 0, -0.051, 0, 0.073, 0.067)
    point(base[::-1], 0, -0.07, 0)
    waist = join(base, ring(12, 0, 0, 0, 0.13, 0.114))
    waist = join(waist, ring(12, 0, 0.078, 0, 0.162, 0.14))
    rim = join(waist, ring(12, 0, 0.164, -0.016, 0.169, 0.14))

    # Two chords divide the rim. Each chord runs north on the centre tongue's right
    # and south on its left. The little tongues use those same edges in reverse.
    def valley(side):
        return [bm.verts.new(at(side * 0.085, 0.21 - abs(i) * 0.016, -0.016 - side * i * 0.062))
                for i in (-1, 0, 1)]

    right, left = valley(1), valley(-1)
    centre = right[1:] + rim[2:5] + left + rim[8:11] + right[:1]
    for row in [(0.004, 0.266, -0.043, 0.078, 0.116),
                (0.005, 0.359, -0.076, 0.073, 0.091),
                (-0.023, 0.448, -0.108, 0.061, 0.066),
                (-0.04, 0.528, -0.134, 0.039, 0.042),
                (-0.024, 0.586, -0.156, 0.019, 0.019)]:
        centre = join(centre, ring(12, *row))
    point(centre, 0.008, 0.62, -0.17)

    for side, arc, height in ((1, rim[10:] + rim[:3] + right[::-1], 0.335),
                              (-1, rim[4:9] + left[::-1], 0.401)):
        for t, x, rx, depth in ((0.25, 0.128, 0.038, 0.09), (0.56, 0.127, 0.026, 0.053),
                                (0.84, 0.123, 0.012, 0.022)):
            arc = join(arc, ring(8, side * x, 0.184 + t * (height - 0.184), -0.016 - t * 0.081,
                                 rx, depth, -2 * side))
        point(arc, side * 0.137, height, -0.097)

    first = len(kit.faces)
    kit.add(bm, foot, glow=True)
    for i in range(first, len(kit.faces)):
        up = sum(kit.verts[j].z for j in kit.faces[i]) / len(kit.faces[i])
        kit.colours[i] = foot if up < 0.22 else middle if up < 0.43 else tip


def fire_outline(s):
    """A fixed silhouette for both sizes of mark. Keep the notches wide even on the small flags."""
    outline = [(0, -0.5), (0.111, -0.486), (0.219, -0.441), (0.302, -0.37),
               (0.359, -0.273), (0.38, -0.169), (0.373, -0.07), (0.339, 0.041),
               (0.279, 0.143), (0.271, 0.045), (0.244, -0.022), (0.21, -0.046),
               (0.182, -0.03), (0.17, 0.018), (0.162, 0.131), (0.132, 0.248),
               (0.07, 0.352), (-0.02, 0.44), (-0.139, 0.5), (-0.096, 0.398),
               (-0.088, 0.308), (-0.106, 0.214), (-0.151, 0.111), (-0.186, 0.061),
               (-0.216, 0.058), (-0.234, 0.093), (-0.242, 0.174), (-0.284, 0.255),
               (-0.303, 0.123), (-0.364, -0.046), (-0.38, -0.161), (-0.352, -0.293),
               (-0.274, -0.402), (-0.149, -0.475)]
    return [(x * s, up * s) for x, up in outline]


def fire_heart(s):
    """The pale lick inside the gold mark, in the same coordinates as fire_outline."""
    heart = [(0, -0.38), (0.089, -0.354), (0.139, -0.289), (0.14, -0.21),
             (0.094, -0.119), (0.011, -0.02), (-0.025, -0.116), (-0.116, -0.211),
             (-0.133, -0.291), (-0.086, -0.355)]
    return [(x * s, up * s) for x, up in heart]


def _preview(folder):
    """Show the cap on a short shaft, the entire flame and the mark on a banner disc."""
    from types import SimpleNamespace

    import bpy

    c = {"navy": C("2b3566"), "gold": C("c4922e"), "type": C("5f8a3e"), "line": C("efe6cc"),
         "flames": (C("d62400"), C("ff5a00"), C("ff9a08"))}
    scene = bpy.context.scene
    for ob in list(scene.objects):
        bpy.data.objects.remove(ob, do_unlink=True)

    def show(name, kit, x=0, up=0):
        kit.colours = [tuple(v ** 2.2 for v in rgb) for rgb in kit.colours]
        ob = kit.mesh(name)
        if name == "Flame":
            # Match build_inside's smooth shading across the valleys.
            ob.data.attributes["sharp_edge"].data.foreach_set("value", [False] * len(ob.data.edges))
        ob.location = at(x, up, 0)
        return len(ob.data.loop_triangles)

    k = SimpleNamespace(hall=Kit(), trim=Kit(), cloth=Kit())
    column_cap(k, c, 0, 0)
    cap = sum(show(layer, kit, -0.73, -2.64) for layer, kit in vars(k).items())
    fire = Kit()
    flame(fire, c)
    count = show("Flame", fire, up=-0.08)
    outer, inner = Kit(), Kit()
    outer.prism(fire_outline(0.56), 0.01, c["gold"], Matrix.Identity(4), clip=True)
    inner.prism(fire_heart(0.56), 0.004, c["line"], Matrix.Translation(at(0, 0, 0.0085)), clip=True)
    mark = show("Outline", outer, 0.73, 0.19)
    heart = show("Heart", inner, 0.73, 0.19)
    print(f"Triangles: cap {cap}, flame {count}, mark {mark} + heart {heart} = {mark + heart}", flush=True)
    assert cap <= 420 and count <= 340
    support = Kit()
    support.cyl((-0.73, -0.065, 0), 0.2, 0.17, C("96232f"), seg=22)
    support.disc((0.73, 0.19, -0.011), 0.352, 0.024, c["navy"], seg=48)
    show("Supports", support)

    # Preview gym_fire.gdshader's pale core and hot edges at rest. The camera sees
    # more of the pale core when it looks straight into a face than along its rim.
    tree = bpy.data.materials["Glow"].node_tree
    surface = next(node for node in tree.nodes if node.type == "OUTPUT_MATERIAL")
    geo = tree.nodes.new("ShaderNodeNewGeometry")
    facing = tree.nodes.new("ShaderNodeVectorMath")
    facing.operation = "DOT_PRODUCT"
    tree.links.new(geo.outputs["Normal"], facing.inputs[0])
    tree.links.new(geo.outputs["Incoming"], facing.inputs[1])
    height = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(geo.outputs["Position"], height.inputs[0])
    heat = tree.nodes.new("ShaderNodeMath")
    heat.operation = "MULTIPLY_ADD"
    tree.links.new(height.outputs["Z"], heat.inputs[0])
    heat.inputs[1].default_value = -0.5 / (0.62 * 0.8)
    tree.links.new(facing.outputs["Value"], heat.inputs[2])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    tree.links.new(heat.outputs[0], ramp.inputs[0])
    ramp.color_ramp.interpolation = "EASE"
    stops = ramp.color_ramp.elements
    for stop, pos, colour in zip((stops[0], stops.new(0.27), stops.new(0.52), stops[-1]),
                                 (0, 0.27, 0.52, 0.8), ("f2661f", "ffa633", "ffa633", "fff2b3")):
        stop.position = pos
        stop.color = (*[v ** 2.2 for v in C(colour)], 1)
    emission = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(ramp.outputs[0], emission.inputs[0])
    tree.links.new(emission.outputs[0], surface.inputs["Surface"])

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 960, 384
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    background = next(node for node in scene.world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs["Color"].default_value = (0.055, 0.053, 0.095, 1)
    for name, position, power in (("Key", (-2, 3, 3), 340), ("Fill", (3, 1, 2), 135), ("Rim", (0, 2, -3), 240)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size = power, 3
        lamp = bpy.data.objects.new(name, light)
        scene.collection.objects.link(lamp)
        lamp.location = at(*position)
        lamp.rotation_euler = (-lamp.location).to_track_quat("-Z", "Y").to_euler()
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.4
    folder.mkdir(parents=True, exist_ok=True)
    for degrees, name in ((55, "south-55"), (0, "front")):
        angle = math.radians(degrees)
        camera.location = at(0, 0.19 + 5 * math.sin(angle), 5 * math.cos(angle))
        camera.rotation_euler.x = math.pi / 2 - angle
        scene.render.filepath = str(folder / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    _preview(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
