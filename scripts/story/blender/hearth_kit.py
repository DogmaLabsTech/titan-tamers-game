"""Shared helpers for Hearthfield's own models (build_hearth_buildings.py, build_hearth_landmarks.py).

Run only inside headless Blender (5.x). Positions and sizes are Godot's (x, up, south); the helpers turn
them into Blender's axes (x, -south, up). A model is collected from coloured parts and joined into one
mesh with at most three materials:
- "Palette": base colour from the vertex colours (scripts/story/piece_import.gd turns that on in Godot),
- "Glow": the same, shining a little; scripts/story/day_cycle.gd raises it from dusk to dawn (windows,
  lanterns, clock faces),
- "Glass": the same, see-through (piece_import.gd makes it alpha-blended at GLASS_ALPHA): only the
  Greenhouse's panes use it, so the town has one transparent material.
Vertex colours hold sRGB values, as every town piece's do. Faces are flat unless a part asks to be
smooth. Every random choice comes from a fixed seed, so a rebuild makes the same shapes.
"""

import argparse
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

PALETTE, GLOW, GLASS = 0, 1, 2
MATERIAL_NAMES = ["Palette", "Glow", "Glass"]
GLASS_ALPHA = 0.42

# ---------------------------------------------------------------- the palette
BRICK = "a5442e"
BRICK_DARK = "8e3826"
BRICK_LIGHT = "b85a40"
LIMESTONE = "e8dcc4"
LIMESTONE_DARK = "cfc2a6"
GREEN = "2f6b4f"
GREEN_DARK = "234f3b"
BUTTER = "f2c85b"
BUTTER_DARK = "e0b44a"
WHITE = "f7f3ea"
RED = "c8322b"
RED_DARK = "9e2722"
VERDIGRIS = "5fa39a"
VERDIGRIS_DARK = "4b8a82"
GRAVEL = "c9ae84"
BLOSSOM = "fff4f6"
REDBUD = "d9579b"
CREEK = "3e8fa8"
SLATE = "4a5560"
SLATE_DARK = "3d4650"
BLUE = "3f7cc0"
NAVY = "24458f"
GOLD = "f0c030"
BRASS = "d7a640"
GLASS_GREEN = "a6d6bc"
# Window glass: a deep blue, so with the day glow (piece_import adds a soft warm light by day, bright at dusk) it reads as glass.
WINDOW = "3b5870"
HALL = "1a1412"
WOOD = "8a5a36"
WOOD_DARK = "5a3e2b"
WOOD_GREY = "9a8f80"
IRON = "2b2f33"
BONE = "efe6d2"
LEAF = "3f7a22"
LEAF_LIGHT = "6aa232"
LEAF_DARK = "2f5e1a"
TERRACOTTA = "c4724a"
EARTH = "7a5a3c"
EARTH_DARK = "5e4430"
CANVAS = "f4f1ea"


def at(x: float, up: float, south: float) -> Vector:
    """A Godot point (x, up, south) in Blender's axes."""
    return Vector((x, -south, up))


def colour(hex_code: str) -> tuple:
    return tuple(int(hex_code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", required=True)
    p.add_argument("--only", default="", help="build only these models (comma-separated names)")
    return p.parse_args(argv)


def material(slot: int) -> bpy.types.Material:
    name = MATERIAL_NAMES[slot]
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = slot != GLASS
    nodes = mat.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85 if slot != GLASS else 0.2
    vc = nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    mat.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    if slot == GLASS:
        bsdf.inputs["Alpha"].default_value = GLASS_ALPHA
        mat.surface_render_method = "BLENDED"
    return mat


class Model:
    """Collects the parts of one mesh; `finish` joins them. Each part is a bmesh in Blender axes."""

    def __init__(self, name: str, seed: int = 0) -> None:
        self.name = name
        self.parts: list = []
        self.rng = random.Random(seed)

    def add(self, bm: bmesh.types.BMesh, hex_code: str, slot: int = PALETTE, smooth: bool | None = False) -> None:
        bm.normal_update()
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            f.material_index = slot
            n = f.normal
            axis = max(range(3), key=lambda i: abs(n[i]))
            a, b = [i for i in range(3) if i != axis]
            for loop in f.loops:
                loop[uv].uv = (loop.vert.co[a] * 0.25, loop.vert.co[b] * 0.25)
            if smooth is not None:
                f.smooth = smooth
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        for s in range(len(MATERIAL_NAMES)):
            me.materials.append(material(s))
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        attr.data.foreach_set("color", [*colour(hex_code), 1.0] * len(me.loops))
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.parts.append(ob)

    # ------------------------------------------------------------ placing groups of parts
    def turned(self, degrees: float, pivot: tuple, build) -> None:
        """Runs `build()` and turns every part it added by `degrees` about the up axis through
        `pivot` (Godot x, up, south). Positive turns +z (south) towards +x (east), as Godot's
        rotation.y does."""
        start = len(self.parts)
        build()
        rot = Matrix.Translation(at(*pivot)) @ Matrix.Rotation(math.radians(degrees), 4, "Z") @ Matrix.Translation(-at(*pivot))
        for ob in self.parts[start:]:
            ob.data.transform(rot)

    def moved(self, offset: tuple, build) -> None:
        start = len(self.parts)
        build()
        for ob in self.parts[start:]:
            ob.data.transform(Matrix.Translation(at(*offset)))

    def scaled(self, factor: float, pivot: tuple, build) -> None:
        """Runs `build()` and scales every part it added by `factor` round `pivot`."""
        start = len(self.parts)
        build()
        m = Matrix.Translation(at(*pivot)) @ Matrix.Scale(factor, 4) @ Matrix.Translation(-at(*pivot))
        for ob in self.parts[start:]:
            ob.data.transform(m)

    def tilted(self, degrees: float, pivot: tuple, build, axis: str = "x") -> None:
        """Runs `build()` and tilts its parts about the Godot x axis (south edge drops for positive)
        or the z axis (east side drops for positive), through `pivot`."""
        start = len(self.parts)
        build()
        if axis == "x":
            r = Matrix.Rotation(math.radians(-degrees), 4, "X")
        else:
            r = Matrix.Rotation(math.radians(-degrees), 4, "Y")
        rot = Matrix.Translation(at(*pivot)) @ r @ Matrix.Translation(-at(*pivot))
        for ob in self.parts[start:]:
            ob.data.transform(rot)

    # ------------------------------------------------------------ shapes (Godot x, up, south)
    def box(self, centre: tuple, size: tuple, hex_code: str, bevel: float = 0.0, slot: int = PALETTE) -> None:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[2], size[1], 1.0)))
        if bevel > 0.0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        bmesh.ops.translate(bm, vec=at(*centre), verts=bm.verts)
        self.add(bm, hex_code, slot)

    def span(self, x: tuple, y: tuple, z: tuple, hex_code: str, slot: int = PALETTE, bevel: float = 0.0) -> None:
        """A box from x[0] to x[1], y[0] to y[1] (up), z[0] to z[1] (south)."""
        self.box(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2),
                 (x[1] - x[0], y[1] - y[0], z[1] - z[0]), hex_code, bevel, slot)

    def cylinder(self, base: tuple, radius: float, height: float, hex_code: str, top: float | None = None,
                 sides: int = 12, axis: str = "up", slot: int = PALETTE, smooth: bool = True) -> None:
        """A cylinder (or cone, with `top`) from `base` along `axis` ("up", "south" or "east")."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=radius,
                              radius2=radius if top is None else top, depth=height)
        bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, height / 2.0)), verts=bm.verts)
        if axis == "south":
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
        elif axis == "east":
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(*base), verts=bm.verts)
        along = {"up": Vector((0, 0, 1)), "south": Vector((0, -1, 0)), "east": Vector((1, 0, 0))}[axis]
        for f in bm.faces:
            f.normal_update()
            f.smooth = smooth and abs(f.normal.dot(along)) < 0.9
        self.add(bm, hex_code, slot, smooth=None)

    def ball(self, centre: tuple, radius: float, hex_code: str, squash: tuple = (1.0, 1.0, 1.0),
             detail: int = 10, slot: int = PALETTE, lumpy: float = 0.0, smooth: bool = True,
             floor: float | None = None) -> None:
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=detail, v_segments=max(detail // 2, 3), radius=radius)
        for v in bm.verts:
            if lumpy:
                v.co *= 1.0 + lumpy * math.sin(v.co.x * 9.1 + v.co.y * 7.3) * math.cos(v.co.z * 8.7)
            v.co.x *= squash[0]
            v.co.y *= squash[2]
            v.co.z *= squash[1]
            v.co += at(*centre)
            if floor is not None and v.co.z < floor:
                v.co.z = floor
        if floor is not None:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
        self.add(bm, hex_code, slot, smooth=smooth)

    def dome(self, centre: tuple, radius: float, hex_code: str, rings: int = 4, sides: int = 12,
             slot: int = PALETTE, squash: float = 1.0) -> None:
        """A half sphere sitting on `centre` (its rim at centre's height), open at the bottom."""
        bm = bmesh.new()
        rows = []
        for r in range(rings + 1):
            a = (math.pi / 2) * r / rings
            ring = []
            if r == rings:
                ring = [bm.verts.new(at(centre[0], centre[1] + radius * squash, centre[2]))]
            else:
                for s in range(sides):
                    t = 2 * math.pi * s / sides
                    ring.append(bm.verts.new(at(centre[0] + math.cos(t) * math.cos(a) * radius,
                                                centre[1] + math.sin(a) * radius * squash,
                                                centre[2] + math.sin(t) * math.cos(a) * radius)))
            rows.append(ring)
        for r in range(rings):
            lo, hi = rows[r], rows[r + 1]
            for s in range(sides):
                n = (s + 1) % sides
                if len(hi) == 1:
                    bm.faces.new((lo[s], lo[n], hi[0]))
                else:
                    bm.faces.new((lo[s], lo[n], hi[n], hi[s]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        # recalc on an open shell may point inwards: make them face away from the middle.
        mid = at(*centre)
        for f in bm.faces:
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - mid) < 0:
                f.normal_flip()
        self.add(bm, hex_code, slot, smooth=True)

    def plate(self, outline: list, z0: float, z1: float, hex_code: str, slot: int = PALETTE,
              smooth_sides: bool = False) -> None:
        """A flat shape facing south: `outline` is a convex list of (x, up) points, standing from z0
        back to z1 forward (south)."""
        bm = bmesh.new()
        back = [bm.verts.new(at(x, u, z0)) for x, u in outline]
        front = [bm.verts.new(at(x, u, z1)) for x, u in outline]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            side = bm.faces.new((back[i], back[j], front[j], front[i]))
            side.smooth = smooth_sides
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        self.add(bm, hex_code, slot, smooth=None)

    def side_plate(self, outline: list, x0: float, x1: float, hex_code: str, slot: int = PALETTE) -> None:
        """A flat shape facing east: `outline` is a convex list of (south, up) points, from x0 to x1."""
        bm = bmesh.new()
        west = [bm.verts.new(at(x0, u, s)) for s, u in outline]
        east = [bm.verts.new(at(x1, u, s)) for s, u in outline]
        bm.faces.new(east)
        bm.faces.new(list(reversed(west)))
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((west[i], west[j], east[j], east[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        self.add(bm, hex_code, slot)

    def gable(self, x: tuple, base: float, ridge: float, z: tuple, hex_code: str, slot: int = PALETTE) -> None:
        """A solid triangular prism running along z: its base from x[0] to x[1] at height `base`, its
        ridge at height `ridge` over the middle (a gable end wall's top)."""
        mid = (x[0] + x[1]) / 2
        self.side_plate_x([(x[0], base), (x[1], base), (mid, ridge)], z[0], z[1], hex_code, slot)

    def side_plate_x(self, outline: list, z0: float, z1: float, hex_code: str, slot: int = PALETTE) -> None:
        self.plate(outline, z0, z1, hex_code, slot)

    def roof(self, x: tuple, z: tuple, eave: float, ridge: float, thick: float, hex_code: str,
             along: str = "x", slot: int = PALETTE) -> None:
        """A two-sided pitched roof. along="x": the ridge runs east-west over z's middle, the slopes
        fall to the north and south eaves at z[0], z[1]; along="z": the ridge runs north-south."""
        if along == "x":
            mid = (z[0] + z[1]) / 2
            for e in (z[0], z[1]):
                bm = bmesh.new()
                pts = [(e, eave), (mid, ridge)]
                v = []
                for (s, u) in pts:
                    v.append(bm.verts.new(at(x[0], u, s)))
                    v.append(bm.verts.new(at(x[1], u, s)))
                for (s, u) in pts:
                    v.append(bm.verts.new(at(x[0], u + thick, s)))
                    v.append(bm.verts.new(at(x[1], u + thick, s)))
                self._slab(bm, v)
                self.add(bm, hex_code, slot)
        else:
            mid = (x[0] + x[1]) / 2
            for e in (x[0], x[1]):
                bm = bmesh.new()
                pts = [(e, eave), (mid, ridge)]
                v = []
                for (xx, u) in pts:
                    v.append(bm.verts.new(at(xx, u, z[0])))
                    v.append(bm.verts.new(at(xx, u, z[1])))
                for (xx, u) in pts:
                    v.append(bm.verts.new(at(xx, u + thick, z[0])))
                    v.append(bm.verts.new(at(xx, u + thick, z[1])))
                self._slab(bm, v)
                self.add(bm, hex_code, slot)

    @staticmethod
    def _slab(bm: bmesh.types.BMesh, v: list) -> None:
        # v: low a0 a1 b0 b1, high a0 a1 b0 b1 (a = eave edge, b = ridge edge).
        quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        for q in quads:
            bm.faces.new([v[i] for i in q])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    def quad_slab(self, corners: list, thick: float, hex_code: str, slot: int = PALETTE) -> None:
        """A thin slab on four Godot corners (in order round), `thick` up."""
        bm = bmesh.new()
        low = [bm.verts.new(at(*c)) for c in corners]
        high = [bm.verts.new(at(c[0], c[1] + thick, c[2])) for c in corners]
        bm.faces.new(low)
        bm.faces.new(high)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((low[i], low[j], high[j], high[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, hex_code, slot)

    def arch(self, cx: float, spring: float, r_in: float, r_out: float, z0: float, z1: float, hex_code: str,
             sides: int = 8, slot: int = PALETTE, start: float = 0.0, end: float = math.pi) -> None:
        """A round arch band (facing south) from radius r_in to r_out round (cx, spring), z0 to z1."""
        bm = bmesh.new()
        inf, inb, outf, outb = [], [], [], []
        for i in range(sides + 1):
            a = start + (end - start) * i / sides
            c, s = math.cos(a), math.sin(a)
            inf.append(bm.verts.new(at(cx + c * r_in, spring + s * r_in, z1)))
            inb.append(bm.verts.new(at(cx + c * r_in, spring + s * r_in, z0)))
            outf.append(bm.verts.new(at(cx + c * r_out, spring + s * r_out, z1)))
            outb.append(bm.verts.new(at(cx + c * r_out, spring + s * r_out, z0)))
        for i in range(sides):
            j = i + 1
            bm.faces.new((inf[i], outf[i], outf[j], inf[j]))
            bm.faces.new((inb[j], outb[j], outb[i], inb[i]))
            bm.faces.new((inb[i], inf[i], inf[j], inb[j]))
            bm.faces.new((outf[i], outb[i], outb[j], outf[j]))
        for e in (0, sides):
            bm.faces.new((inf[e], inb[e], outb[e], outf[e]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, hex_code, slot)

    def arched_pane(self, cx: float, bottom: float, w: float, spring: float, z0: float, z1: float, hex_code: str,
                    slot: int = PALETTE, sides: int = 6) -> None:
        """A window-shaped plate: a rectangle from `bottom` to `spring`, topped by a half circle."""
        r = w / 2
        outline = [(cx - r, bottom), (cx + r, bottom)]
        outline += [(cx + r * math.cos(math.pi * k / sides), spring + r * math.sin(math.pi * k / sides)) for k in range(sides + 1)]
        self.plate(outline, z0, z1, hex_code, slot)

    def disc(self, centre: tuple, radius: float, depth: float, hex_code: str, sides: int = 16,
             slot: int = PALETTE) -> None:
        """A flat round plate facing south, its back at centre's z."""
        self.cylinder((centre[0], centre[1], centre[2]), radius, depth, hex_code, sides=sides, axis="south",
                      slot=slot, smooth=False)

    def ring(self, centre: tuple, radius: float, tube: float, hex_code: str, sides: int = 12, tube_sides: int = 4,
             axis: str = "south") -> None:
        """A torus (a life ring, a wreath) facing `axis` ("south" or "up")."""
        bm = bmesh.new()
        rows = []
        for i in range(sides):
            a = 2 * math.pi * i / sides
            row = []
            for j in range(tube_sides):
                b = 2 * math.pi * j / tube_sides
                rr = radius + tube * math.cos(b)
                p = (math.cos(a) * rr, math.sin(a) * rr, tube * math.sin(b))
                if axis == "south":
                    row.append(bm.verts.new(at(centre[0] + p[0], centre[1] + p[1], centre[2] + p[2])))
                else:
                    row.append(bm.verts.new(at(centre[0] + p[0], centre[1] + p[2], centre[2] + p[1])))
            rows.append(row)
        for i in range(sides):
            n = (i + 1) % sides
            for j in range(tube_sides):
                k = (j + 1) % tube_sides
                bm.faces.new((rows[i][j], rows[n][j], rows[n][k], rows[i][k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, hex_code, smooth=True)

    def rod(self, a: tuple, b: tuple, radius: float, hex_code: str, sides: int = 6, slot: int = PALETTE) -> None:
        """A thin cylinder from Godot point a to b (chains, rails, bones, braces)."""
        pa, pb = at(*a), at(*b)
        d = pb - pa
        length = d.length
        if length < 1e-5:
            return
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=radius, radius2=radius,
                              depth=length)
        bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, length / 2.0)), verts=bm.verts)
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
        bmesh.ops.translate(bm, vec=pa, verts=bm.verts)
        for f in bm.faces:
            f.normal_update()
            f.smooth = abs(f.normal.dot(d.normalized())) < 0.9
        self.add(bm, hex_code, slot, smooth=None)

    def leaf_fan(self, base: tuple, count: int, length: float, width: float, hex_code: str, droop: float = 0.4,
                 seed: int = 0, rise: float = 0.5) -> None:
        """A palm or fern: `count` flat leaves fanning out from `base`, each a two-sided bent blade."""
        rng = random.Random(seed)
        for i in range(count):
            a = 2 * math.pi * i / count + rng.uniform(-0.2, 0.2)
            d = Vector((math.cos(a), math.sin(a)))
            pts = []
            for k in range(4):
                t = k / 3
                pts.append((base[0] + d.x * length * t, base[1] + rise * length * t - droop * length * t * t,
                            base[2] + d.y * length * t))
            bm = bmesh.new()
            side = Vector((-d.y, d.x)) * width / 2
            vs = []
            for k, p in enumerate(pts):
                w = math.sin(math.pi * min(k / 3 + 0.15, 1.0)) if k < 3 else 0.0
                vs.append((bm.verts.new(at(p[0] - side.x * w, p[1], p[2] - side.y * w)),
                           bm.verts.new(at(p[0] + side.x * w, p[1], p[2] + side.y * w))))
            for k in range(3):
                f = bm.faces.new((vs[k][0], vs[k][1], vs[k + 1][1], vs[k + 1][0]))
            back = bmesh.ops.duplicate(bm, geom=list(bm.faces))
            faces = [g for g in back["geom"] if isinstance(g, bmesh.types.BMFace)]
            bmesh.ops.reverse_faces(bm, faces=faces)
            for f in faces:
                f.normal_update()
            for v in {v for f in faces for v in f.verts}:
                v.co.z -= 0.004
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
            self.add(bm, hex_code, smooth=False)

    def words(self, text: str, centre: tuple, size: float, hex_code: str, depth: float = 0.02,
              max_width: float = 0.0, turn: float = 0.0, slot: int = PALETTE, bold: bool = True) -> None:
        """Raised letters facing south (or turned `turn` degrees about up: 90 faces east, -90 west),
        their back at centre's z (before the turn)."""
        cu = bpy.data.curves.new("words", "FONT")
        cu.body = text
        cu.size = size
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        # Flat letters (only their front faces) a hair in front of the board: seen only from the front,
        # and a third of the triangles of raised ones.
        cu.extrude = 0.0
        cu.fill_mode = "FRONT"
        cu.resolution_u = 1
        if bold:
            cu.offset = size * 0.02
        ob = bpy.data.objects.new("words", cu)
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.update()
        scale = 1.0
        if max_width and ob.dimensions.x > max_width:
            scale = max_width / ob.dimensions.x
        dg = bpy.context.evaluated_depsgraph_get()
        me = ob.evaluated_get(dg).to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        ob.evaluated_get(dg).to_mesh_clear()
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        for layer in list(bm.loops.layers.uv.values()):
            bm.loops.layers.uv.remove(layer)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.scale(bm, vec=Vector((scale, scale, 1.0)), verts=bm.verts)
        bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector((0.0, -max(depth, 0.004), 0.0)), verts=bm.verts)
        if turn:
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.radians(turn), 3, "Z"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(*centre), verts=bm.verts)
        self.add(bm, hex_code, slot)

    def sign(self, text: str, centre: tuple, w: float, h: float, board: str, letters: str, edge: str | None = None,
             depth: float = 0.06, turn: float = 0.0) -> None:
        """A board with raised letters, its back at centre's z; `turn` as words() (about the board's middle)."""
        def build() -> None:
            if edge is not None:
                self.box((centre[0], centre[1], centre[2] + depth / 2), (w + 0.08, h + 0.08, depth), edge)
                self.box((centre[0], centre[1], centre[2] + depth + 0.01), (w, h, 0.02), board)
                front = centre[2] + depth + 0.02
            else:
                self.box((centre[0], centre[1], centre[2] + depth / 2), (w, h, depth), board)
                front = centre[2] + depth
            self.words(text, (centre[0], centre[1], front), h * 0.55, letters, 0.015, max_width=w * 0.88)
        if turn:
            self.turned(turn, centre, build)
        else:
            build()

    def heart(self, centre: tuple, size: float, z0: float, z1: float, hex_code: str) -> None:
        """A heart facing south, `size` wide, its middle at centre's (x, up): two round lobes and a point."""
        x, y = centre[0], centre[1]
        r = size * 0.27
        for side in (-1, 1):
            self.cylinder((x + side * r * 0.95, y + r * 0.55, z0), r, z1 - z0, hex_code, sides=12, axis="south", smooth=False)
        self.plate([(x - size / 2 + 0.01 * size, y + r * 0.45), (x + size / 2 - 0.01 * size, y + r * 0.45), (x, y - size * 0.55)], z0, z1,
                   hex_code)

    def finish(self) -> bpy.types.Object:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in self.parts:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0]
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = self.name
        ob.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()
        ob.data.color_attributes.active_color = ob.data.color_attributes["Color"]
        ob.data.uv_layers[0].name = "UVMap"
        return ob


def tris(ob: bpy.types.Object) -> int:
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def export(obs: list, path: str, blend: str) -> int:
    """Exports `obs` (the first is the body, at the model's origin; the rest keep their own origins,
    such as a door's hinge or a clock hand's pivot) as one GLB. Returns the triangle count."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.transform_apply(location=ob is obs[0], rotation=True, scale=True)
        ob.select_set(False)
    for ob in obs:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                              export_texcoords=True, export_normals=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    total = 0
    for ob in obs:
        t = tris(ob)
        total += t
        print("HEARTH %s/%s tris=%d materials=%s size=%.2fx%.2fx%.2f" % (
            os.path.basename(path), ob.name, t, [m.name for m in ob.data.materials], *ob.dimensions))
    print("HEARTH-MODEL %s tris=%d" % (os.path.basename(path), total))
    return total


def bounds(obs: list) -> tuple:
    """The Godot-axes box (min, max) round every mesh vertex of `obs`."""
    lo, hi = [1e9] * 3, [-1e9] * 3
    for ob in obs:
        for v in ob.data.vertices:
            w = ob.matrix_world @ v.co
            g = (w.x, w.z, -w.y)
            for i in range(3):
                lo[i] = min(lo[i], g[i])
                hi[i] = max(hi[i], g[i])
    return lo, hi
