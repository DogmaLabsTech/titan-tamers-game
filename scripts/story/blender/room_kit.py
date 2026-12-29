"""The parts kit for a building's inside, in headless Blender: coloured parts collected into one
mesh, painted and baked by room_paint.py. build_medical.py holds its own copy of
these parts, so a fix to one belongs in both.

Godot axes: y up, +z south (towards the camera). `at(x, up, south)` turns Godot numbers into
Blender's (x, -south, up); the shapes take Godot centres and sizes.
"""

import math
import random
from contextlib import contextmanager
from itertools import pairwise

import bmesh
import bpy
import room_paint
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

# Edges where faces meet at more than this angle stay crisp; gentler ones are shaded smooth.
SHARP_ANGLE = math.radians(40.0)


def C(h: str) -> tuple:
    """A colour from hex. The vertex colours keep the hex's own numbers: Godot reads them as sRGB
    (scripts/story/piece_import.gd sets vertex_color_is_srgb), so they show as written."""
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def at(x: float, up: float, south: float) -> Vector:
    return Vector((x, -south, up))


def material(name: str) -> bpy.types.Material:
    """"Palette" or "Glow": base colour from the vertex colours (Godot adds the glow at import)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_backface_culling = True
        nodes = mat.node_tree.nodes
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.85
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Color"
        mat.node_tree.links.new(colour.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


class Kit:
    """Collects coloured parts (each a bmesh in Blender space) and makes one mesh of them."""

    def __init__(self, painted: bool = False, paint_of: dict | None = None) -> None:
        self.verts: list = []
        self.faces: list = []
        self.colours: list = []
        self.glow: list = []
        # A painted kit (the inside) records each face's paint (room_paint.PAINTS) and each point's
        # grain (the way wood grain runs, Blender axes); its meshes are baked by room_paint.
        self.painted = painted
        self.paints: list = []
        self.grains: list = []
        # How strongly each face shines by itself (room_finish.py: window panes, lamp shades); `shining`
        # sets it for the parts added inside it.
        self.lits: list = []
        self.lit = 0.0
        # The paint for a colour when a part names none; "plain" otherwise.
        self.paint_of = paint_of or {}
        self.rng = random.Random(13)

    def add(self, bm: bmesh.types.BMesh, colour: tuple, glow: bool = False, m: Matrix | None = None,
            paint: str | None = None, grain: Vector | None = None, recalc: bool = True) -> None:
        """Adds a part; `recalc` turns its faces outwards (an open part, which has no inside to
        turn them by, keeps them as made)."""
        if m is not None:
            bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.verts.index_update()
        base = len(self.verts)
        self.verts += [v.co.copy() for v in bm.verts]
        way = grain.normalized() if grain is not None and grain.length > 1e-9 else Vector((0.0, 0.0, 0.0))
        self.grains += [way] * len(bm.verts)
        kind = paint or self.paint_of.get(colour, "plain")
        for f in bm.faces:
            self.faces.append([base + v.index for v in f.verts])
            self.colours.append(colour)
            self.glow.append(glow)
            self.paints.append(kind)
            self.lits.append(self.lit)
        bm.free()

    @contextmanager
    def shining(self, strength: float):
        """The painted parts added inside shine by themselves this strongly (0 to 1), on their own
        material: room_finish.finish paints it into the room's lamplight picture."""
        before, self.lit = self.lit, strength
        try:
            yield
        finally:
            self.lit = before

    def mesh(self, name: str) -> bpy.types.Object:
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        if self.painted:
            kinds = sorted(set(self.paints))
            for kind in kinds:
                me.materials.append(room_paint.bake_material(kind))
            me.polygons.foreach_set("material_index", [kinds.index(k) for k in self.paints])
            glows = me.attributes.new("glow", "INT", "FACE")
            glows.data.foreach_set("value", [1 if g else 0 for g in self.glow])
            way = me.attributes.new("Grain", "FLOAT_VECTOR", "POINT")
            way.data.foreach_set("vector", [c for g in self.grains for c in g])
            lit = me.attributes.new("lit", "FLOAT", "FACE")
            lit.data.foreach_set("value", self.lits)
        else:
            me.materials.append(material("Palette"))
            if any(self.glow):
                me.materials.append(material("Glow"))
                me.polygons.foreach_set("material_index", [1 if g else 0 for g in self.glow])
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        flat = []
        for poly in me.polygons:
            flat += [*self.colours[poly.index], 1.0] * poly.loop_total
        attr.data.foreach_set("color", flat)
        me.color_attributes.active_color = attr
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        bm = bmesh.new()
        bm.from_mesh(me)
        sharp = [False] * len(bm.edges)
        for e in bm.edges:
            sharp[e.index] = len(e.link_faces) != 2 or e.calc_face_angle(math.pi) > SHARP_ANGLE
        bm.free()
        layer = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
        layer.data.foreach_set("value", sharp)
        me.validate()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        if self.painted:
            return ob  # room_paint unwraps it for its bake
        # A UV map only for the asset checks; the export leaves it out (no textures).
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
        ob.select_set(False)
        return ob

    # -------------------------------------------------------- shapes (Godot centres, Godot sizes)
    def box(self, c: tuple, size: tuple, colour: tuple, bevel: float = 0.03, segments: int = 3,
            turn: float = 0.0, glow: bool = False, paint: str | None = None) -> None:
        """A box `size` (x wide, tall, z deep) round `c`, its edges rounded by `bevel`, turned by
        `turn` about up. Wood grain runs along its longest side."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[2], size[1], 1.0)))
        b = min(bevel, min(size) * 0.45)
        if b > 0.001:
            bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=b, segments=segments, profile=0.5,
                            affect="EDGES", clamp_overlap=True)
        turned = Matrix.Rotation(turn, 4, "Z")
        longest = max(range(3), key=lambda i: size[i])
        way = turned.to_3x3() @ at(*[1.0 if i == longest else 0.0 for i in range(3)])
        self.add(bm, colour, glow, Matrix.Translation(at(*c)) @ turned, paint=paint, grain=way)

    def cyl(self, c: tuple, r: float, h: float, colour: tuple, r2: float | None = None, seg: int = 48,
            bevel: float = 0.0, m: Matrix | None = None, glow: bool = False, scale: tuple = (1.0, 1.0),
            paint: str | None = None) -> None:
        """An upright cylinder (or cone, to r2 at the top) round `c`; `m` turns it after it is placed
        at the origin. Wood grain runs along its axis."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=seg, radius1=r,
                              radius2=r if r2 is None else r2, depth=h)
        if bevel > 0.0:
            # Only the two rims: edges round a cap's edge (both ends at the same cap, off its middle).
            rims = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6
                    and abs(abs(e.verts[0].co.z) - h / 2) < 1e-5
                    and min(v.co.xy.length for v in e.verts) > 0.5 * min(r, r if r2 is None else r2)]
            bmesh.ops.bevel(bm, geom=rims, offset=bevel, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.scale(bm, vec=(scale[0], scale[1], 1.0), verts=bm.verts)
        mm = m if m is not None else Matrix.Identity(4)
        self.add(bm, colour, glow, Matrix.Translation(at(*c)) @ mm, paint=paint,
                 grain=mm.to_3x3() @ Vector((0.0, 0.0, 1.0)))

    def disc(self, c: tuple, r: float, thick: float, colour: tuple, seg: int = 40, glow: bool = False,
             turn: float = 0.0, paint: str | None = None) -> None:
        """A round plate facing south (turned by `turn` about up)."""
        self.cyl(c, r, thick, colour, seg=seg, glow=glow, paint=paint,
                 m=Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"))

    def ball(self, c: tuple, r: float, colour: tuple, sq: tuple = (1.0, 1.0, 1.0), seg: int = 24,
             lumpy: float = 0.0, glow: bool = False, ground: float | None = None, paint: str | None = None) -> None:
        """A smooth ball squashed by `sq` (x, up, z); `ground` flattens whatever would sink below
        that height onto it."""
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
        if lumpy:
            phase = [self.rng.uniform(0, 6.28) for _ in range(3)]
            for v in bm.verts:
                n = v.co.normalized()
                v.co *= 1 + lumpy * math.sin(3 * n.x + phase[0]) * math.sin(3 * n.y + phase[1]) * math.cos(2 * n.z + phase[2])
        bmesh.ops.scale(bm, vec=(sq[0], sq[2], sq[1]), verts=bm.verts)
        if ground is not None:
            for v in bm.verts:
                v.co.z = max(v.co.z, ground - c[1])
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        self.add(bm, colour, glow, Matrix.Translation(at(*c)), paint=paint)

    def lathe(self, profile: list, colour: tuple, seg: int = 32, m: Matrix | None = None, paint: str | None = None,
              stretch: float = 1.0, glow: bool = False) -> None:
        """Turns `profile` [(radius, up), ...] round the up axis (stretched `stretch` times along x,
        an oval); a radius of 0 closes the end. Wood grain runs up it."""
        bm = bmesh.new()
        rings = []
        for r, up in profile:
            if r < 1e-6:
                rings.append([bm.verts.new((0.0, 0.0, up))])
            else:
                rings.append([bm.verts.new((r * stretch * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), up))
                              for k in range(seg)])
        for a, b in pairwise(rings):
            for k in range(seg):
                if len(a) == 1:
                    bm.faces.new((a[0], b[k], b[(k + 1) % seg]))
                elif len(b) == 1:
                    bm.faces.new((a[k], a[(k + 1) % seg], b[0]))
                else:
                    bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        self.add(bm, colour, glow, m, paint=paint, grain=Vector((0.0, 0.0, 1.0)))

    def tube(self, points: list, r, colour: tuple, sides: int = 8, loop: bool = False, paint: str | None = None) -> None:
        """A round bar along `points` (Blender space); `r` one radius or one per point. A loop
        closes on itself (a braid); an open bar has its ends closed. Wood grain runs along it."""
        radii = list(r) if isinstance(r, (list, tuple)) else [r] * len(points)
        n = len(points)
        bm = bmesh.new()
        rings = []
        for i, p in enumerate(points):
            if loop:
                ahead = (points[(i + 1) % n] - points[i - 1]).normalized()
            else:
                ahead = (points[min(i + 1, n - 1)] - points[max(i - 1, 0)]).normalized()
            side = ahead.cross(Vector((0, 0, 1)))
            if side.length < 1e-4:
                side = ahead.cross(Vector((1, 0, 0)))
            side.normalize()
            up = side.cross(ahead).normalized()
            rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)) * radii[i])
                          for k in range(sides)])
        pairs = list(pairwise(rings)) + ([(rings[-1], rings[0])] if loop else [])
        for a, b in pairs:
            for k in range(sides):
                bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        if not loop:
            for ring, tip in ((rings[0], points[0]), (rings[-1], points[-1])):
                centre = bm.verts.new(tip)
                for k in range(sides):
                    bm.faces.new((ring[k], ring[(k + 1) % sides], centre))
        self.add(bm, colour, paint=paint, grain=None if loop else points[-1] - points[0])

    def prism(self, outline: list, thick: float, colour: tuple, m: Matrix, paint: str | None = None,
              clip: bool = False) -> None:
        """A flat shape from `outline` [(x, up), ...] (anticlockwise seen from the south), `thick`
        deep, its back at the origin; `m` places it. `clip` cuts its faces into triangles by ear
        clipping (no two overlap, even at a heart's sharp tip; the inside's hearts)."""
        bm = bmesh.new()
        front = [bm.verts.new((x, -thick, up)) for x, up in outline]
        back = [bm.verts.new((x, 0.0, up)) for x, up in outline]
        n = len(outline)
        if clip:
            for tri in tessellate_polygon([[Vector((x, up, 0.0)) for x, up in outline]]):
                bm.faces.new([front[i] for i in tri])
                bm.faces.new([back[i] for i in reversed(tri)])
        else:
            fr = bm.faces.new(front)
            bk = bm.faces.new(list(reversed(back)))
        for k in range(n):
            bm.faces.new((front[k], back[k], back[(k + 1) % n], front[(k + 1) % n]))
        if not clip:
            bmesh.ops.triangulate(bm, faces=[fr, bk], quad_method="BEAUTY", ngon_method="BEAUTY")
        self.add(bm, colour, False, m, paint=paint, grain=m.to_3x3() @ Vector((1.0, 0.0, 0.0)))

    def arch_band(self, r_in: float, r_out: float, thick: float, colour: tuple, m: Matrix, steps: int = 20) -> None:
        """A half ring (an arch's trim) from r_in to r_out, `thick` deep, standing on its two feet;
        its back at the origin, its front to the south; `m` places it."""
        bm = bmesh.new()
        rings = []
        for k in range(steps + 1):
            t = math.pi * k / steps
            c, sn = math.cos(t), math.sin(t)
            rings.append([bm.verts.new((r * c, y, r * sn)) for r, y in ((r_in, 0.0), (r_out, 0.0), (r_out, -thick), (r_in, -thick))])
        for a, b in pairwise(rings):
            for j in range(4):
                bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
        for end in (rings[0], rings[-1]):
            bm.faces.new(end)
        self.add(bm, colour, False, m)

    def text(self, words: str, c: tuple, size: float, colour: tuple, width: float, thick: float = 0.02) -> None:
        """Raised letters facing south, centred on `c`, at most `width` wide."""
        cu = bpy.data.curves.new("words", "FONT")
        cu.body = words
        cu.size = size
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.extrude = thick / 2
        cu.resolution_u = 3
        ob = bpy.data.objects.new("words", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        k = min(1.0, width / max(ob.dimensions.x, 1e-6))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        bpy.data.meshes.remove(me)
        self.add(bm, colour, False, Matrix.Translation(at(*c)) @ Matrix.Rotation(math.pi / 2, 4, "X")
                 @ Matrix.Diagonal((k, k, 1.0, 1.0)))


def leaf(kit: Kit, base: tuple, angle: float, reach: float, rise: float, droop: float, width: float,
         colour: tuple) -> None:
    """One long leaf (the home's house plant's) from `base` out along `angle` (radians from +x
    towards +z): rising, arching over, drooping `droop` at its tip, folded along its vein."""
    n = 7
    d = Vector((math.cos(angle), 0.0, math.sin(angle)))
    across = Vector((-math.sin(angle), 0.0, math.cos(angle)))
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        t = i / n
        mid = Vector(base) + d * reach * t + Vector((0.0, rise * math.sin(math.pi * 0.5 * min(1.0, t * 1.6)) - droop * t * t, 0.0))
        w = width * (math.sin(math.pi * t) ** 0.7 if i < n else 0.0) + (0.012 if i == 0 else 0.0)
        if i == n:
            rows.append([bm.verts.new(at(*mid))])
            continue
        fold = Vector((0.0, w * 0.3, 0.0))
        rows.append([bm.verts.new(at(*(mid + across * w))), bm.verts.new(at(*(mid + fold))),
                     bm.verts.new(at(*(mid - across * w)))])
    for a, b in pairwise(rows):
        if len(b) == 1:
            bm.faces.new((a[0], a[1], b[0]))
            bm.faces.new((a[1], a[2], b[0]))
        else:
            bm.faces.new((a[0], a[1], b[1], b[0]))
            bm.faces.new((a[1], a[2], b[2], b[1]))
    bm.normal_update()
    if rows[n // 2][1].link_faces[0].normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.008)
    kit.add(bm, colour, paint="plain", recalc=False)
