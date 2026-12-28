"""The Fusion Lab's models: assets/fusion/lab.glb (inside: the round room, two glass pods, the ring where a fusion comes out, the
lever) and assets/fusion/lab-house.glb (the little domed house in the town).
  blender -b --factory-startup --python-exit-code 1 -P scripts/fusion/blender/build_lab.py -- --out assets/fusion
Metres; written in the game's axes (x right, up, south towards the camera) and turned for Blender by `at`. Every part is painted by
vertex; what glows has a material of its own (Glow*), which the lab's show makes brighter and dimmer.
"""
import argparse
import itertools
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


def C(h: str) -> tuple:
    """"#rrggbb" as linear light (vertex colours are kept so)."""
    v = [int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


NIGHT, SLATE, STEEL, TEAL = C("#26335c"), C("#3d5288"), C("#8fa6c8"), C("#32b3b1")
DEEP_TEAL, CREAM, WHITE = C("#104c67"), C("#f3e6c8"), C("#f7f7f2")
BRASS, COPPER, DARK_BRASS = C("#f5b949"), C("#da7042"), C("#a8742c")
WOOD, DARK_WOOD, BRICK, MORTAR = C("#b98452"), C("#7f5536"), C("#d98663"), C("#c06f50")
INK, RED, GREEN, VIOLET = C("#1d2440"), C("#e2533f"), C("#64b85a"), C("#8b6cd9")
CYAN_GLOW, AMBER_GLOW, WHITE_GLOW = C("#7ff0ff"), C("#ffc24a"), C("#fff6d8")


def at(x: float, up: float, south: float) -> Vector:
    return Vector((x, -south, up))


def material(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shade = nodes["Principled BSDF"]
    shade.inputs["Roughness"].default_value = {"Metal": 0.3, "Glass": 0.05}.get(name, 0.8)
    if name == "Glass":
        shade.inputs["Base Color"].default_value = (0.62, 0.90, 1.0, 1.0)
        shade.inputs["Alpha"].default_value = 0.13
        mat.surface_render_method = "BLENDED"
        return mat
    paint = nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Color"
    links.new(paint.outputs["Color"], shade.inputs["Base Color"])
    if name.startswith("Glow"):
        shade.inputs["Emission Color"].default_value = {"GlowLeft": (*CYAN_GLOW, 1), "GlowRight": (*CYAN_GLOW, 1),
                                                        "GlowCore": (*WHITE_GLOW, 1)}.get(name, (*AMBER_GLOW, 1))
        shade.inputs["Emission Strength"].default_value = 1.0
    return mat


class Part:
    """One mesh of the model, collecting its painted pieces."""

    def __init__(self, name: str, pivot: Vector | None = None):
        self.name, self.pivot, self.obs = name, pivot or Vector(), []

    def add(self, bm: bmesh.types.BMesh, colour, mat: str = "Paint", smooth: bool = True) -> None:
        """colour: one, or a function of a point (Blender's axes)."""
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        layer = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        for loop in me.loops:
            c = colour(me.vertices[loop.vertex_index].co) if callable(colour) else colour
            layer.data[loop.index].color = (*c, 1.0)
        me.materials.append(material(mat))
        for poly in me.polygons:
            poly.use_smooth = smooth
        if smooth:
            me.set_sharp_from_angle(angle=math.radians(42))
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.obs.append(ob)

    def lathe(self, profile: list, centre: Vector, colour, mat: str = "Paint", segs: int = 40, turn: Matrix | None = None,
              sweep: float = 360.0, start: float = 0.0) -> None:
        """A round thing: profile [(radius, height), ...] turned about an upright axis."""
        bm = bmesh.new()
        closed = sweep >= 360.0
        rings = []
        for i in range(segs if closed else segs + 1):
            a = math.radians(start + sweep * i / segs)
            rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), h)) for r, h in profile])
        for i in range(segs):
            a, b = rings[i], rings[(i + 1) % len(rings)]
            for j in range(len(profile) - 1):
                bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        if turn is not None:
            bmesh.ops.transform(bm, matrix=turn.to_4x4(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=centre, verts=bm.verts)
        self.add(bm, colour, mat)

    def box(self, size: tuple, centre: Vector, colour, mat: str = "Paint", bevel: float = 0.03, turn: Matrix | None = None) -> None:
        """size: (x, up, south)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[2], size[1], 1.0)))
        if bevel:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        if turn is not None:
            bmesh.ops.transform(bm, matrix=turn.to_4x4(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=centre, verts=bm.verts)
        self.add(bm, colour, mat)

    def pipe(self, path: list, radius: float, colour, mat: str = "Metal", sides: int = 10, rounds: int = 6, bands: tuple | None = None) -> None:
        """A tube through the points, its corners rounded."""
        pts = [path[0]]
        for a, b, c in zip(path, path[1:], path[2:]):
            r = min((b - a).length, (c - b).length) * 0.45
            p, q = b + (a - b).normalized() * r, b + (c - b).normalized() * r
            pts += [(p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t) for t in [i / rounds for i in range(rounds + 1)]]
        pts.append(path[-1])
        bm = bmesh.new()
        rings, side = [], None
        for i, p in enumerate(pts):
            way = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = (way.orthogonal() if side is None else side - way * side.dot(way)).normalized()
            over = way.cross(side)
            rings.append([bm.verts.new(p + (side * math.cos(a) + over * math.sin(a)) * radius) for a in [math.tau * k / sides for k in range(sides)]])
        for a, b in itertools.pairwise(rings):
            for k in range(sides):
                bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        for ring in (rings[0], rings[-1]):
            bm.faces.new(ring)
        self.add(bm, colour, mat)
        if bands:
            for p in (pts[0], pts[-1]):
                way = (pts[1] - pts[0]) if p is pts[0] else (pts[-1] - pts[-2])
                self.lathe([(0.0, -0.04), (radius * 1.6, -0.04), (radius * 1.6, 0.04), (0.0, 0.04)], p, bands, "Metal", 16,
                           Vector((0, 0, 1)).rotation_difference(way).to_matrix())

    def ball(self, radius: float, centre: Vector, colour, mat: str = "Paint", squash: float = 1.0, segs: int = 24) -> None:
        rows = max(4, segs // 2)
        self.lathe([(radius * math.sin(math.pi * i / rows), -radius * squash * math.cos(math.pi * i / rows)) for i in range(rows + 1)], centre, colour, mat, segs)

    def ring(self, radius: float, thick: float, centre: Vector, colour, mat: str = "Metal", turn: Matrix | None = None, segs: int = 48,
             flat: float = 1.0) -> None:
        n = 6 if thick < 0.06 else 8
        self.lathe([(radius + thick * math.cos(math.tau * i / n), thick * flat * math.sin(math.tau * i / n)) for i in range(n + 1)], centre, colour, mat, segs, turn)

    def done(self) -> bpy.types.Object:
        bpy.context.view_layer.update()
        for o in bpy.context.view_layer.objects:
            o.select_set(o in self.obs)
        bpy.context.view_layer.objects.active = self.obs[0]
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = ob.data.name = self.name
        ob.data.transform(Matrix.Translation(-self.pivot))
        ob.location = self.pivot
        return ob


UPRIGHT = Matrix.Rotation(math.radians(90), 3, "X")  # a ring that stands facing south
POD_X, POD_SOUTH, CORE_SOUTH = 3.15, 0.25, -0.5


def shaded(low: tuple, high: tuple, h0: float, h1: float):
    """Darker towards the floor, as if the corner took the light away."""
    return lambda p: tuple(a + (b - a) * min(max((p.z - h0) / (h1 - h0), 0.0), 1.0) for a, b in zip(low, high))


def mixed(a: tuple, b: tuple, t: float) -> tuple:
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def room() -> None:
    p = Part("Room")
    # The floor: warm boards in rings round the core, a brass line, darker to the edge.
    def boards(v):
        r = math.hypot(v.x, v.y + CORE_SOUTH)
        ring = int(r / 0.62)
        part = int((math.atan2(v.y + CORE_SOUTH, v.x) + math.pi) / math.tau * (10 + ring * 7) + ring * 0.37)
        tone = 0.5 + 0.5 * math.sin(ring * 12.9 + part * 78.2)
        return mixed(mixed(WOOD, DARK_WOOD, 0.12 + 0.35 * tone), DARK_WOOD, min(1.0, r / 11.0))
    bm = bmesh.new()
    for ring in range(1, 14):
        parts = 10 + ring * 7
        for k in range(parts):
            gap = 0.010
            r0, r1 = ring * 0.62 + gap, (ring + 1) * 0.62 - gap
            shift = 0.37 * ring
            a0, a1 = math.tau * (k - shift) / parts + gap / r0, math.tau * (k + 1 - shift) / parts - gap / r0
            n = 3
            inner = [bm.verts.new((r0 * math.cos(a0 + (a1 - a0) * i / n), r0 * math.sin(a0 + (a1 - a0) * i / n) - CORE_SOUTH, 0.0)) for i in range(n + 1)]
            outer = [bm.verts.new((r1 * math.cos(a0 + (a1 - a0) * i / n), r1 * math.sin(a0 + (a1 - a0) * i / n) - CORE_SOUTH, 0.0)) for i in range(n + 1)]
            for i in range(n):
                bm.faces.new((inner[i], outer[i], outer[i + 1], inner[i + 1]))
    centre_of = {}
    for f in bm.faces:
        for v in f.verts:
            centre_of[v] = f.calc_center_median()
    p.add(bm, boards)
    p.lathe([(9.2, -0.012), (0.0, -0.012)], at(0, 0, CORE_SOUTH), mixed(DARK_WOOD, INK, 0.5))
    p.ring(2.02, 0.035, at(0, 0.0, CORE_SOUTH), BRASS, flat=0.5, segs=64)
    # The wall behind: a half round of panels between brass ribs, a cream band under them.
    back, radius = at(0, 0, 0.6), 5.9
    p.lathe([(radius, 0.0), (radius, 1.05)], back, shaded(DEEP_TEAL, TEAL, 0, 1.0), segs=60, sweep=190, start=-5)
    p.lathe([(radius - 0.07, 1.02), (radius - 0.12, 1.06), (radius - 0.12, 1.13), (radius, 1.16)], back, BRASS, "Metal", 60, sweep=190, start=-5)
    p.lathe([(radius - 0.05, 0.0), (radius - 0.10, 0.0), (radius - 0.10, 0.16), (radius, 0.2)], back, DARK_WOOD, segs=60, sweep=190, start=-5)
    p.lathe([(radius, 1.15), (radius, 4.3)], back, shaded(mixed(SLATE, STEEL, 0.30), mixed(NIGHT, SLATE, 0.6), 1.1, 4.2), segs=60, sweep=190, start=-5)
    p.lathe([(radius, 4.3), (4.6, 5.3), (2.6, 6.0)], back, shaded(NIGHT, mixed(NIGHT, INK, 0.6), 4.3, 6.0), segs=60, sweep=190, start=-5)
    for i in range(9):
        if i == 4:  # The great ring stands there: nothing behind the titan in it.
            continue
        a = math.radians(-5 + 190 * i / 8)
        out = Vector((math.cos(a), math.sin(a), 0))
        foot = back + out * (radius - 0.06)
        turn = Matrix.Rotation(a - math.pi / 2, 3, "Z")
        p.box((0.20, 4.3, 0.16), foot + Vector((0, 0, 2.15)), shaded(DARK_BRASS, BRASS, 0, 2.4), "Metal", 0.03, turn)
        for h in (0.6, 1.6, 2.6, 3.6):
            p.ball(0.035, foot - out * 0.09 + Vector((0, 0, h)), CREAM, "Metal", segs=10)
    # Round windows full of stars between the ribs, and shelves of jars.
    for i, kind in enumerate(("jars", "window", "dials", None, None, "map", "window", "jars")):
        if kind is None:
            continue
        a = math.radians(-5 + 190 * (i + 0.5) / 8)
        out = Vector((math.cos(a), math.sin(a), 0))
        turn = Matrix.Rotation(a - math.pi / 2, 3, "Z")
        spot = back + out * (radius - 0.09)
        across = turn @ Vector((1, 0, 0))
        if kind == "window":
            face = turn @ UPRIGHT
            p.lathe([(0.0, 0.0), (0.62, 0.0)], spot + Vector((0, 0, 2.5)), lambda v: mixed(C("#2a3f86"), C("#5f8fd6"), min(max((3.1 - v.z) / 1.2, 0), 1)), segs=40, turn=face)
            p.ring(0.66, 0.075, spot + Vector((0, 0, 2.5)), BRASS, turn=face, segs=40)
            for k, (u, w) in enumerate([(-0.3, 0.2), (0.1, 0.35), (0.34, 0.05), (-0.12, -0.05), (0.2, -0.3), (-0.36, -0.2), (-0.02, 0.12)]):
                p.ball(0.018 + 0.010 * (k % 3), spot - out * 0.02 + across * u + Vector((0, 0, 2.5 + w)), WHITE_GLOW, "GlowLamp", segs=8)
        if kind == "jars":
            for h in (1.75, 2.6):
                p.box((1.35, 0.06, 0.34), spot - out * 0.16 + Vector((0, 0, h)), WOOD, bevel=0.015, turn=turn)
                for k, tint in enumerate((RED, GREEN, VIOLET, BRASS) if h < 2 else (TEAL, COPPER, C("#f08fb0"), GREEN)):
                    q = spot - out * 0.17 + across * (-0.48 + 0.32 * k) + Vector((0, 0, h + 0.03))
                    tall = 0.26 + 0.09 * ((k * 7 + int(h * 3)) % 3)
                    p.lathe([(0.0, 0.0), (0.10, 0.0), (0.115, 0.04), (0.115, tall * 0.7), (0.05, tall * 0.86), (0.05, tall)], q, shaded(tint, mixed(tint, WHITE, 0.45), q.z, q.z + tall), "Metal", 16)
                    p.lathe([(0.0, 0.07), (0.055, 0.07), (0.062, 0.0), (0.0, 0.0)], q + Vector((0, 0, tall)), WOOD, segs=12)
        if kind == "dials":
            p.box((1.3, 1.5, 0.12), spot - out * 0.05 + Vector((0, 0, 2.35)), mixed(STEEL, SLATE, 0.45), bevel=0.05, turn=turn)
            for k, (u, h, r) in enumerate([(-0.33, 2.72, 0.2), (0.28, 2.72, 0.26), (-0.05, 2.12, 0.28)]):
                q = spot - out * 0.125 + across * u + Vector((0, 0, h))
                p.lathe([(0.0, 0.0), (r, 0.0)], q, CREAM, segs=28, turn=turn @ UPRIGHT)
                p.ring(r, 0.03, q, BRASS, turn=turn @ UPRIGHT, segs=28)
                needle = math.radians(40 + 65 * k)
                p.pipe([q - out * 0.02, q - out * 0.02 + (across * math.cos(needle) + Vector((0, 0, 1)) * math.sin(needle)) * r * 0.8], 0.012, RED, "Paint", 6)
            for k in range(3):
                p.ball(0.045, spot - out * 0.12 + across * (0.36 + 0.0 * k) + Vector((0, 0, 1.95 + 0.17 * k)), (RED, BRASS, GREEN)[k], "GlowLamp", segs=12)
        if kind == "map":
            p.box((1.3, 1.5, 0.08), spot - out * 0.03 + Vector((0, 0, 2.35)), DARK_WOOD, bevel=0.03, turn=turn)
            p.box((1.16, 1.36, 0.03), spot - out * 0.075 + Vector((0, 0, 2.35)), CREAM, bevel=0.01, turn=turn)
            # Two circles that overlap: how a fusion works.
            for u, h, tint in ((-0.2, 2.5, C("#ef7b3a")), (0.2, 2.5, C("#3f8fe0")), (0.0, 2.16, C("#a06be0"))):
                p.lathe([(0.0, 0.0), (0.22, 0.0)], spot - out * (0.093 + 0.002 * (tint[0] > 0.5)) + across * u + Vector((0, 0, h)), tint, segs=28, turn=turn @ UPRIGHT)
            for k in range(3):
                p.box((0.7 - 0.12 * k, 0.03, 0.01), spot - out * 0.095 + Vector((0, 0, 1.86 - 0.08 * k)), INK, bevel=0, turn=turn)
    # The core: three round steps with a brass lip, a plate on top.
    core = at(0, 0, CORE_SOUTH)
    p.lathe([(1.75, 0.0), (1.75, 0.13), (1.70, 0.16), (1.50, 0.16)], core, shaded(mixed(SLATE, INK, 0.4), STEEL, 0, 0.16), "Metal", 56)
    p.lathe([(1.50, 0.16), (1.50, 0.27), (1.46, 0.30), (1.18, 0.30)], core, shaded(DARK_BRASS, BRASS, 0.16, 0.3), "Metal", 56)
    p.lathe([(1.12, 0.302), (0.0, 0.302)], core, lambda v: mixed(C("#e9f3f7"), STEEL, min(1.0, math.hypot(v.x, v.y + CORE_SOUTH) / 1.4)), "Metal", 48)
    # Index marks on the receiving plate.
    for i in range(24):
        a = math.tau*i/24
        turn = Matrix.Rotation(a, 3, "Z")
        p.box((.095 if i%3 else .21, .066, .024), core + turn @ at(0, .218, 1.502), NIGHT, bevel=0, turn=turn)
        p.box((.055 if i%3 else .16, .029, .015), core + turn @ at(0, .218, 1.516), AMBER_GLOW, "GlowLamp", 0, turn)
    # The great ring behind it, on two feet, wound with copper.
    middle = at(0, 1.72, CORE_SOUTH - 1.02)
    p.ring(1.62, 0.13, middle, BRASS, turn=UPRIGHT, segs=72)
    p.ring(1.62, 0.055, middle + at(0, 0, 0.14), DARK_BRASS, turn=UPRIGHT, segs=72)
    for k in range(20):
        a = math.tau * (k + 0.5) / 20
        if abs(math.sin(a) + 1.0) < 0.12:
            continue
        q = middle + Vector((math.cos(a), 0, math.sin(a))) * 1.62
        way = Vector((-math.sin(a), 0, math.cos(a)))
        # Porcelain markers sit on the windings like the divisions of a dial.
        turn = Matrix.Rotation(-a, 3, "Y")
        p.box((.18, .13, .065), q + at(0, 0, .205), NIGHT, "Metal", .018, turn)
        p.box((.112, .057, .02), q + at(0, 0, .243), WHITE_GLOW if k%5==2 else AMBER_GLOW, "GlowLamp", .008, turn)
        for j in range(3):
            p.ring(0.155, 0.026, q + way * (j - 1) * 0.055, COPPER, turn=Vector((0, 0, 1)).rotation_difference(way).to_matrix(), segs=14)
    for s in (-1, 1):
        p.box((0.36, 0.62, 0.5), at(s * 1.25, 0.31, CORE_SOUTH - 1.05), shaded(NIGHT, SLATE, 0, 0.6), "Metal", 0.06)
        p.pipe([at(s * 1.25, 0.6, CORE_SOUTH - 1.05), at(s * 1.22, 0.9, CORE_SOUTH - 1.03)], 0.13, DARK_BRASS)
    # Pods' feet and hoods, with fat pipes along the floor to the core.
    for s in (-1, 1):
        q = at(s * POD_X, 0, POD_SOUTH)
        p.lathe([(1.30, 0.0), (1.30, 0.10), (1.22, 0.20), (1.12, 0.24)], q, shaded(mixed(SLATE, INK, 0.4), STEEL, 0, 0.24), "Metal", 48)
        p.lathe([(1.12, 0.242), (0.0, 0.242)], q, lambda v: mixed(C("#e9f3f7"), STEEL, 0.35), "Metal", 48)
        p.ring(1.10, 0.06, q + Vector((0, 0, 0.26)), BRASS, segs=48)
        p.ring(1.10, 0.075, q + Vector((0, 0, 2.62)), BRASS, segs=48)
        p.lathe([(1.13, 2.62), (1.10, 2.80), (0.80, 3.02), (0.34, 3.14), (0.30, 3.30), (0.0, 3.34)], q, shaded(DEEP_TEAL, TEAL, 2.6, 3.2), "Metal", 48)
        # Fluted hoods with a brass bead and a band of small meter windows.
        p.ring(.81, .025, q + at(0, 3.02, 0), BRASS, segs=40)
        p.ring(1.26, .026, q + at(0, .14, 0), DARK_BRASS, segs=48)
        for i in range(12):
            a = math.tau * i / 12
            radial = Vector((math.sin(a), -math.cos(a), 0))
            turn = Matrix.Rotation(a, 3, "Z")
            p.pipe([q + radial * r + Vector((0,0,h)) for r,h in ((.34,3.14),(.81,3.025),(1.105,2.80),(1.13,2.65))],
                   .023, BRASS, sides=6, rounds=2)
            p.box((.29, .105, .045), q + radial*1.118 + at(0,2.753,0), NIGHT, "Paint", .014, turn)
            p.box((.18, .036, .018), q + radial*1.143 + at(0,2.753,0), CYAN_GLOW, "GlowLamp", .008, turn)
        p.ring(0.33, 0.05, q + Vector((0, 0, 3.18)), BRASS, segs=24)
        p.pipe([q + Vector((0, 0, 3.3)), q + Vector((0, 0, 3.8)), at(s * 2.0, 4.15, CORE_SOUTH - 1.0), at(s * 0.7, 3.85, CORE_SOUTH - 1.04), at(s * 0.45, 3.42, CORE_SOUTH - 1.03)], 0.085, COPPER, bands=BRASS)
        for k in range(2):
            z = POD_SOUTH + 0.1 + 0.34 * k
            p.pipe([at(s * (POD_X - 1.2), 0.09, z), at(s * 1.95, 0.09, z - 0.05), at(s * 1.62, 0.09, z - 0.35)], 0.085, (COPPER, BRASS)[k], bands=DARK_BRASS)
    # The desk with the lever's slot, front and right of the middle; a desk with papers and a plant, left.
    desk = at(1.38, 0, 1.55)
    p.lathe([(0.34, 0.0), (0.30, 0.06), (0.20, 0.10), (0.17, 0.62), (0.30, 0.74)], desk, shaded(NIGHT, SLATE, 0, 0.7), "Metal", 28)
    p.box((0.86, 0.12, 0.6), desk + Vector((0, 0, 0.80)), BRASS, "Metal", 0.04)
    p.box((0.74, 0.05, 0.48), desk + Vector((0, 0, 0.87)), NIGHT, "Metal", 0.02)
    p.box((0.10, 0.02, 0.36), desk + Vector((0, 0, 0.90)), INK, bevel=0.0)
    for k, tint in enumerate((RED, GREEN, BRASS)):
        p.ball(0.045, desk + Vector((-0.26, 0.12 - 0.12 * k, 0.90)), tint, "GlowLamp", segs=12)
    p.lathe([(0.0, 0.9), (0.14, 0.9)], desk + Vector((0.23, 0.0, 0.0)), CREAM, segs=20)
    p.ring(0.14, 0.02, desk + Vector((0.23, 0.0, 0.9)), BRASS, segs=20)
    # Coils that spit sparks, at both sides of the ring.
    for s in (-1, 1):
        q = at(s * 2.55, 0, CORE_SOUTH - 2.35)
        p.lathe([(0.46, 0.0), (0.46, 0.22), (0.38, 0.28), (0.16, 0.30)], q, shaded(NIGHT, SLATE, 0, 0.3), "Metal", 28)
        p.lathe([(0.16, 0.3), (0.16, 2.2)], q, DARK_BRASS, "Metal", 20)
        for k in range(17):
            p.ring(0.19, 0.045, q + Vector((0, 0, 0.42 + 0.105 * k)), COPPER, segs=16)
        p.ring(0.34, 0.10, q + Vector((0, 0, 2.30)), STEEL, segs=28)
        p.ball(0.24, q + Vector((0, 0, 2.55)), STEEL, "Metal")
    # Lamps on cords.
    for x, up, z in ((-1.9, 4.05, 0.4), (1.9, 4.05, 0.4), (-4.4, 3.7, -1.2), (4.4, 3.7, -1.2)):
        q = at(x, up, z)
        p.pipe([q + Vector((0, 0, 0.2)), q + Vector((0, 0, 2.2))], 0.014, INK, "Paint", 6)
        p.lathe([(0.05, 0.22), (0.09, 0.16), (0.26, 0.0), (0.24, -0.01), (0.07, 0.13)], q, TEAL, "Metal", 24)
        p.ball(0.085, q + Vector((0, 0, 0.01)), WHITE_GLOW, "GlowLamp", segs=16)
    p.done()

    for name, x, glow in (("PodLeft", -POD_X, "GlowLeft"), ("PodRight", POD_X, "GlowRight")):
        g = Part(name)
        q = at(x, 0, POD_SOUTH)
        g.ring(0.94, 0.05, q + Vector((0, 0, 0.25)), CYAN_GLOW, glow, segs=48)
        g.ring(1.02, 0.04, q + Vector((0, 0, 2.53)), CYAN_GLOW, glow, segs=48)
        g.done()
        glass = Part(name + "Glass")
        glass.lathe([(1.05, 0.28), (1.07, 1.4), (1.05, 2.58)], q, WHITE, "Glass", 48)
        glass.done()
    c = Part("Core")
    c.ring(1.15, 0.045, core + Vector((0, 0, 0.30)), WHITE_GLOW, "GlowCore", segs=56, flat=0.6)
    c.ring(1.47, 0.035, middle + at(0, 0, 0.05), WHITE_GLOW, "GlowCore", turn=UPRIGHT, segs=72)
    c.done()
    lever = Part("Lever", desk + Vector((0, 0, 0.86)))
    lever.pipe([desk + Vector((0, 0, 0.86)), desk + Vector((0, 0, 1.42))], 0.035, STEEL)
    lever.ring(.041, .015, desk + Vector((0, 0, 1.365)), BRASS, segs=16)
    lever.ball(0.105, desk + Vector((0, 0, 1.48)), RED, "Metal")
    lever.done()


def house() -> None:
    # The street draws the house three times with shadows. Keep the body below 3,700 triangles.
    p = Part("Lab")

    # A narrow strip follows the exposed side of the trim. The body underneath closes it.
    def band(radius, half, centre, tone, segs=16, turn=None):
        p.lathe([(radius - half, -half), (radius + half, 0), (radius - half, half)],
                centre, tone, "Metal", segs, turn)

    o = Vector()
    r = 1.75
    # A round brick room with stone foot, brass band and a copper-green dome with ribs.
    p.lathe([(r + 0.14, 0.0), (r + 0.14, 0.22), (r + 0.04, 0.28)], o, shaded(C("#8d8f97"), C("#c3c4c4"), 0, 0.28), segs=28)

    def bricks(v):
        row = int(v.z / 0.23)
        k = int((math.atan2(v.y, v.x) + math.pi) / math.tau * 48 + 0.5 * (row % 2))
        return mixed(BRICK, MORTAR, 0.5 + 0.5 * math.sin(row * 7.7 + k * 23.1))
    rows = 9
    for i in range(rows):
        h = 0.27 + 0.23 * i
        bm = bmesh.new()
        n = 26
        for k in range(n):
            a0 = math.tau * (k + 0.5 * (i % 2)) / n + 0.006
            a1 = math.tau * (k + 1 + 0.5 * (i % 2)) / n - 0.006
            if math.sin((a0 + a1)/2) < -.974 and i < 8:
                continue  # hidden behind the doorway
            c = [bm.verts.new(((r + 0.019 * d) * math.cos(a), (r + 0.019 * d) * math.sin(a), z)) for a, z, d in
                 ((a0, h + 0.008, 1), (a1, h + 0.008, 1), (a1, h + 0.222, 1), (a0, h + 0.222, 1))]
            bm.faces.new(c)
        p.add(bm, bricks, smooth=False)
    p.lathe([(r - 0.004, 0.25), (r - 0.004, 2.4)], o, mixed(MORTAR, CREAM, 0.55), segs=28)
    p.lathe([(r + 0.02, 2.34), (r + 0.16, 2.38), (r + 0.16, 2.52), (r + 0.02, 2.56)], o, shaded(DARK_BRASS, BRASS, 2.34, 2.5), "Metal", 28)
    dome = [(r * math.cos(math.radians(a)) + 0.02, 2.55 + 1.25 * math.sin(math.radians(a))) for a in range(0, 91, 15)]

    def enamel(v):
        t = max(0, min(1, (v.z - 2.55) / 1.25))
        glint = .08 * math.cos(math.atan2(v.y, v.x) * 10)
        return mixed(DEEP_TEAL, C("#50ccbf"), max(0, .9 * t**1.6 + glint))

    p.lathe(dome, o, enamel, "Metal", 30)
    p.lathe([(1.70, 2.97), (1.67, 3.035)], o, BRASS, "Metal", 30)
    p.lathe([(1.79, 2.24), (1.79, 2.33)], o, NIGHT, segs=28)
    for k in range(20):
        p.lathe([(1.917, 2.417), (1.917, 2.483)], o, DEEP_TEAL, segs=1, start=k*18+5.5, sweep=7)
    for k in range(10):
        a = math.tau * k / 10 + math.radians(12)
        # Each rib sits on the enamel, with no underside or buried pipe segments.
        p.lathe([(x + .006, z + .005) for x, z in dome], o, BRASS, "Metal", 1,
                sweep=2.4, start=math.degrees(a) - 1.2)
    # The mast: copper coils and a ball that glows (Glow, below).
    p.lathe([(0.30, 3.74), (0.30, 3.92), (0.12, 3.98), (0.10, 4.95)], o, DARK_BRASS, "Metal", 12)
    for k in range(7):
        band(.15 + .006 * (6 - k), .045, Vector((0, 0, 4.08 + .11 * k)), COPPER, segs=8)
    band(.30, .05, Vector((0, 0, 4.9733)), BRASS, segs=12)
    # Two chimneys of bent pipe up the sides, one with a glass bulb of each colour.
    for s in (-1, 1):
        a = math.radians(38)
        out = Vector((s * math.cos(a), -math.sin(a), 0))
        base = out * (r + .24)
        p.pipe([base, base + at(0, 2.2, 0), out * 1.10 + at(0, 3.05, 0)], .085, COPPER, sides=6, rounds=3)
        p.lathe([(.14, -.04), (.14, .08), (.085, .12)], base, BRASS, "Metal", 8)
        band(.246, .026, base + at(0, 1.08, 0), BRASS, segs=12)
        p.ball(.25, base + at(0, 1.08, 0), C("#f0793a") if s < 0 else C("#3f97ea"), "GlowBulb", segs=10)
        for h in (.80, 1.36):
            band(.12, .04, base + at(0, h, 0), BRASS, segs=8)
    # The door, south: a stone arch, a teal door with a round window, a step.
    south = Vector((0, -1, 0))
    front = south * (r + 0.02)
    p.box((1.5, 2.12, 0.34), front + Vector((0, 0.06, 1.06)), shaded(C("#a9a7a2"), C("#d8d5cb"), 0, 2), bevel=0)
    p.lathe([(.75, 0), (.75, .345), (0, .345)], front + Vector((0, 0.23, 2.02)), C("#d8d5cb"), segs=12, turn=UPRIGHT, sweep=180)
    p.box((1.06, 1.98, 0.10), front + Vector((0, -0.10, 0.99)), shaded(DEEP_TEAL, TEAL, 0, 1.9), bevel=0)
    p.lathe([(.53, 0), (.53, .103), (0, .103)], front + Vector((0, -0.05, 1.98)), TEAL, segs=12, turn=UPRIGHT, sweep=180)
    p.lathe([(.55, .032), (.64, .032)], front + at(0, 1.98, .16), BRASS, "Metal", 16, UPRIGHT, sweep=180)
    for side in (-1, 1):
        p.box((.084, 1.95, .055), front + at(side*.595, 1, .15), BRASS, "Metal", 0)
        for height in (.26, 1.12, 1.93):
            p.box((.17, .10, .08), front + at(side*.595, height, .154), DARK_BRASS, "Metal", 0)
    p.box((.98, .064, .034), front + at(0, .31, .16), BRASS, "Metal", 0)
    for x in (-0.30, 0.0, 0.30):
        p.box((0.025, 1.0, 0.02), front + Vector((x, -0.155, 0.62)), DEEP_TEAL, bevel=0.0)
    p.ball(0.055, front + Vector((.4, -.19, .98)), BRASS, "Metal", segs=8)
    p.lathe([(.264, .19), (.32, .217), (.365, .139)], front + at(0, 1.62, 0), BRASS, "Metal", 20, UPRIGHT)
    # In its window the lab's sign: two drops that make a round.
    for s, tint in ((-1, C("#f0793a")), (1, C("#3f97ea"))):
        bm = bmesh.new()
        # Horizontal strips keep both halves on the same S curve without a concave face.
        rows = []
        for k in range(25):
            z = .29 * math.cos(math.pi * k / 24)
            outer = s * .29 * math.sin(math.pi * k / 24)
            seam = math.copysign(math.sqrt(max(0, .145**2 - (abs(z) - .145)**2)), -z)
            rows.append([bm.verts.new(front + at(x, 1.62 + z, .176)) for x in (seam, outer)])
        for a, b in itertools.pairwise(rows):
            bm.faces.new((a[0], a[1], b[1], b[0]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0001)
        p.add(bm, tint, "GlowBulb", smooth=False)
        p.lathe([(0, 0), (.048, 0)], front + at(.002, 1.62 + s*.145, .18), WHITE_GLOW, "GlowBulb", 14, UPRIGHT)
    p.lathe([(0.0, 0.12), (0.92, 0.12), (0.95, 0.09), (0.95, 0.0)], south * (r + 0.25), shaded(C("#8d8f97"), C("#c9c9c6"), 0, 0.12), segs=20)
    # Windows either side.
    for deg in (-150, -30):
        a = math.radians(deg)
        out = Vector((math.cos(a), math.sin(a), 0))
        turn = Matrix.Rotation(a + math.pi / 2, 3, "Z") @ UPRIGHT
        p.lathe([(0.0, 0.05), (0.27, 0.05)], out * r + Vector((0, 0, 1.72)), WHITE_GLOW, "GlowWindow", 28, turn)
        p.lathe([(.25, .06), (.31, .105), (.36, -.06)], out * r + at(0, 1.72, 0), BRASS, "Metal", 16, turn)
    p.done()
    g = Part("Ball")
    g.ball(0.26, Vector((0, 0, 5.22)), WHITE_GLOW, "GlowCore", segs=16)
    g.done()


def export(path: str) -> None:
    for ob in bpy.data.objects:
        ob.select_set(ob.type == "MESH")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_texcoords=False,
                              export_normals=True, export_vertex_color="MATERIAL", export_animations=False)
    print(path, os.path.getsize(path), {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH"})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for name, build in (("lab", room), ("lab-house", house)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build()
        export(os.path.join(os.path.abspath(a.out), name + ".glb"))


main()
