"""Helpers for Galecrest's models (the build_*.py files beside this one), in headless Blender.

A thin layer over scripts/story/blender/room_kit.py (its Kit collects coloured parts into one mesh
with the "Palette" and "Glow" materials, as every town piece): lighter defaults for small parts (few
sides, no rounded edges unless asked), a lattice, a stripe row, bulbs, words on a board, and the
export of one or more meshes into one GLB.

Godot axes everywhere: (x, up, south); `at` turns them into Blender's. Front faces +z (south).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts", "story", "blender"))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from room_kit import C, Kit, at  # noqa: E402,F401


# Triangles per kind of part since the last reset() (the builders print it to find what is costly).
COSTS: dict = {}


class Part(Kit):
    """A Kit with defaults for game props: plain boxes, 12-sided round parts. `tag` names what the
    next parts are; `costs` counts the triangles per tag (printed by the builders)."""

    tag = "body"

    def add(self, bm, colour, glow=False, m=None, paint=None, grain=None, recalc=True):
        kind = self.tag
        if glow and kind == "body":
            kind = "glow"
        COSTS[kind] = COSTS.get(kind, 0) + sum(len(f.verts) - 2 for f in bm.faces)
        super().add(bm, colour, glow, m, paint, grain, recalc)

    def mesh(self, name):
        """The kit's mesh, with its glowing faces split by colour (DayCycle glows each "Glow" surface in
        its average colour): strong, bright colours get a material per colour family ("Glow-cyan",
        "Glow-pink", ...), so neon glows its own colour; pale glass and bulbs stay on "Glow"."""
        ob = super().mesh(name)
        if self.painted or not any(self.glow) or len(ob.data.polygons) != len(self.faces):
            return ob
        keys = [glow_family(c) if g else None for g, c in zip(self.glow, self.colours)]
        families = sorted({k for k in keys if k})
        if not families:
            return ob
        from room_kit import material
        for fam in families:
            ob.data.materials.append(material("Glow-" + fam))
        index = {fam: 2 + i for i, fam in enumerate(families)}
        current = [0] * len(ob.data.polygons)
        ob.data.polygons.foreach_get("material_index", current)
        ob.data.polygons.foreach_set("material_index", [index[k] if k else m for k, m in zip(keys, current)])
        # Drop the plain "Glow" slot when every glowing face moved to a family.
        if not any(k is None and g for k, g in zip(keys, self.glow)):
            ob.data.polygons.foreach_get("material_index", current)
            ob.data.materials.pop(index=1)
            ob.data.polygons.foreach_set("material_index", [i - 1 if i > 1 else i for i in current])
        return ob

    def bulb(self, c, r, colour):
        """A small glowing bulb: an eight-sided diamond (8 triangles)."""
        bm = bmesh.new()
        top = bm.verts.new((0, 0, r))
        bot = bm.verts.new((0, 0, -r))
        ring = [bm.verts.new((r * math.cos(k * math.pi / 2), r * math.sin(k * math.pi / 2), 0)) for k in range(4)]
        for k in range(4):
            bm.faces.new((ring[k], ring[(k + 1) % 4], top))
            bm.faces.new((ring[(k + 1) % 4], ring[k], bot))
        saved, self.tag = self.tag, "bulbs"
        self.add(bm, colour, True, Matrix.Translation(at(*c)))
        self.tag = saved

    def box(self, c, size, colour, bevel=0.0, segments=1, turn=0.0, glow=False, paint=None):
        super().box(c, size, colour, bevel=bevel, segments=segments, turn=turn, glow=glow, paint=paint)

    def cyl(self, c, r, h, colour, r2=None, seg=12, bevel=0.0, m=None, glow=False, scale=(1.0, 1.0), paint=None):
        super().cyl(c, r, h, colour, r2=r2, seg=seg, bevel=bevel, m=m, glow=glow, scale=scale, paint=paint)

    def ball(self, c, r, colour, sq=(1.0, 1.0, 1.0), seg=10, lumpy=0.0, glow=False, ground=None, paint=None):
        super().ball(c, r, colour, sq=sq, seg=seg, lumpy=lumpy, glow=glow, ground=ground, paint=paint)

    # ------------------------------------------------------------ extra shapes
    def bar(self, a, b, r, colour, sides=6, glow=False, caps=True):
        """A straight round bar from Godot point `a` to `b` (`caps` False: open ends, for thin rods)."""
        pa, pb = at(*a), at(*b)
        d = pb - pa
        length = d.length
        if length < 1e-6:
            return
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=True, segments=sides, radius1=r, radius2=r, depth=length)
        q = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
        m = Matrix.Translation((pa + pb) / 2.0) @ q.to_matrix().to_4x4()
        self.add(bm, colour, glow, m)

    def beam(self, a, b, w, h, colour, glow=False):
        """A square beam `w` wide and `h` tall from Godot point `a` to `b` (kept upright)."""
        pa, pb = at(*a), at(*b)
        d = pb - pa
        length = d.length
        if length < 1e-6:
            return
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((length, w, h, 1.0)))
        x = d.normalized()
        up = Vector((0.0, 0.0, 1.0))
        if abs(x.dot(up)) > 0.99:
            up = Vector((0.0, 1.0, 0.0))
        y = up.cross(x).normalized()
        z = x.cross(y).normalized()
        rot = Matrix((x, y, z)).transposed().to_4x4()
        self.add(bm, colour, glow, Matrix.Translation((pa + pb) / 2.0) @ rot)

    def lattice(self, base, height, half_bottom, half_top, colours, r=0.035, rungs=8, braces=True):
        """A four-legged lattice tower (a radio mast, a windpump): legs tapering from `half_bottom`
        to `half_top`, rungs and cross braces; `colours` alternate up the tower (red and white)."""
        bx, by, bz = base
        legs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]

        def p(i, k):
            t = k / rungs
            h = half_bottom + (half_top - half_bottom) * t
            sx, sz = legs[i % 4]
            return (bx + sx * h, by + height * t, bz + sz * h)

        for i in range(4):
            for k in range(rungs):
                col = colours[k % len(colours)]
                self.bar(p(i, k), p(i, k + 1), r, col, sides=3, caps=False)
                self.bar(p(i, k + 1), p(i + 1, k + 1), r * 0.7, col, sides=3, caps=False)
                if braces:
                    self.bar(p(i, k), p(i + 1, k + 1), r * 0.55, col, sides=3, caps=False)

    def stripes(self, x0, x1, n, y, z, size_yz, colours, tilt=0.0):
        """A row of `n` boxes from x0 to x1 (an awning's stripes), coloured in turn."""
        w = (x1 - x0) / n
        for i in range(n):
            self.box((x0 + w * (i + 0.5), y, z), (w + 0.002, size_yz[0], size_yz[1]), colours[i % len(colours)])

    def nub(self, c, r, colour, sq=(1.0, 1.0, 1.0)):
        """A tiny lump (a flower head, a leaf ball far from the camera): an eight-sided diamond."""
        bm = bmesh.new()
        top = bm.verts.new((0, 0, r * sq[1]))
        bot = bm.verts.new((0, 0, -r * sq[1]))
        ring = [bm.verts.new((r * sq[0] * math.cos(k * math.pi / 2), r * sq[2] * math.sin(k * math.pi / 2), 0)) for k in range(4)]
        for k in range(4):
            bm.faces.new((ring[k], ring[(k + 1) % 4], top))
            bm.faces.new((ring[(k + 1) % 4], ring[k], bot))
        self.add(bm, colour, False, Matrix.Translation(at(*c)))

    def tube(self, points, colour, r=0.025, closed=False):
        """A neon tube along Godot `points` (four-sided bars on the "Glow" material), closed into a
        loop when asked."""
        pts = list(points) + ([points[0]] if closed else [])
        saved, self.tag = self.tag, "neon"
        for a, b in zip(pts, pts[1:]):
            self.bar(a, b, r, colour, sides=4, glow=True)
        self.tag = saved

    def rod(self, a, b, r, colour):
        """A thin open three-sided rod (6 triangles): railings, braces, wires."""
        self.bar(a, b, r, colour, sides=3, caps=False)

    def bulbs(self, points, r, colour):
        for pnt in points:
            self.bulb(pnt, r, colour)

    def board(self, c, w, h, back, words, ink, size, depth=0.06, frame=None, tilt=0.0, turn=0.0, glow_words=False):
        """A sign board `w` x `h` round `c`, facing south (tilted back `tilt` radians, turned by `turn`
        about up), with raised `words` on its face."""
        m = Matrix.Translation(at(*c)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(-tilt, 4, "X")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, depth, h, 1.0)))
        self.add(bm, back, False, m)
        if frame is not None:
            for dx, dz, sw, sh in ((0, h / 2, w + 0.08, 0.05), (0, -h / 2, w + 0.08, 0.05),
                                   (w / 2, 0, 0.05, h), (-w / 2, 0, 0.05, h)):
                bm = bmesh.new()
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sw, depth + 0.03, sh, 1.0)))
                self.add(bm, frame, False, m @ Matrix.Translation((dx, 0.0, dz)))
        if words:
            self.words(words, m @ Matrix.Translation((0.0, -depth / 2 - 0.004, 0.0)), size, ink, w * 0.9, glow=glow_words)

    def words(self, text, m, size, colour, width, thick=0.012, glow=False):
        """Raised letters on the plane of `m` (Blender matrix), facing -y (Godot south)."""
        cu = bpy.data.curves.new("words", "FONT")
        cu.body = text
        cu.size = size
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.extrude = thick / 2
        # Big letters (a landmark's name) get rounder curves; small ones stay cheap.
        cu.resolution_u = 3 if size >= 0.4 else 1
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
        saved, self.tag = self.tag, "words"
        self.add(bm, colour, glow, m @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((k, k, 1.0, 1.0)))
        self.tag = saved

    def flat_words(self, text, c, size, colour, width, turn=0.0, thick=0.01, glow=False):
        """Letters lying flat on the ground, read from the south (a plaque)."""
        m = Matrix.Translation(at(*c)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(-math.pi / 2, 4, "X")
        self.words(text, m, size, colour, width, thick, glow)

    def prism_at(self, outline, thick, colour, c, turn=0.0, glow=False):
        """A flat shape [(x, up)...] standing at Godot `c`, facing south, `thick` deep."""
        bm = bmesh.new()
        front = [bm.verts.new((x, -thick / 2, y)) for x, y in outline]
        back = [bm.verts.new((x, thick / 2, y)) for x, y in outline]
        n = len(outline)
        fr = bm.faces.new(front)
        bk = bm.faces.new(list(reversed(back)))
        for k in range(n):
            bm.faces.new((front[k], back[k], back[(k + 1) % n], front[(k + 1) % n]))
        bmesh.ops.triangulate(bm, faces=[fr, bk], quad_method="BEAUTY", ngon_method="BEAUTY")
        self.add(bm, colour, glow, Matrix.Translation(at(*c)) @ Matrix.Rotation(turn, 4, "Z"))


# Colour families for glowing faces (hue in degrees: the family's upper bound): only colours at least
# this strong and bright get their own; the rest glow the warm window light on "Glow".
GLOW_FAMILY_SAT = 0.5
GLOW_FAMILY_VAL = 0.6
GLOW_FAMILIES = [(15, "red"), (45, "orange"), (70, "gold"), (160, "green"), (200, "cyan"), (255, "blue"),
                 (300, "violet"), (345, "pink"), (360, "red")]


def glow_family(colour: tuple) -> str | None:
    import colorsys
    h, s_, v = colorsys.rgb_to_hsv(*colour[:3])
    if s_ < GLOW_FAMILY_SAT or v < GLOW_FAMILY_VAL:
        return None
    deg = h * 360
    return next(name for top, name in GLOW_FAMILIES if deg <= top)


def tris(ob) -> int:
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def reset() -> None:
    COSTS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)


def leafy(ob: bpy.types.Object) -> bool:
    """True for a mesh of painted leaf cards (scripts/story/blender/build_trees.py)."""
    return any(m is not None and m.name == "Plants" for m in ob.data.materials)


def export(obs: list, path: str) -> int:
    """Exports `obs` (meshes; the first keeps its origin, the others their location as their node's)
    into one GLB. Returns the triangle count."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                              export_texcoords=any(leafy(ob) for ob in obs), export_normals=True)
    count = sum(tris(ob) for ob in obs)
    lo, hi = bounds(obs)
    print("MODEL %s tris=%d size=%.2fx%.2fx%.2f x=[%.2f,%.2f] z=[%.2f,%.2f] y=[%.2f,%.2f]" % (
        os.path.relpath(path, ROOT), count, hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], lo[0], hi[0], lo[2], hi[2], lo[1], hi[1]))
    return count


def bounds(obs: list) -> tuple:
    """The Godot-axes box (min, max) round every vertex of `obs`."""
    bpy.context.view_layer.update()
    lo, hi = [1e9] * 3, [-1e9] * 3
    for ob in obs:
        for v in ob.data.vertices:
            w = ob.matrix_world @ v.co
            g = (w.x, w.z, -w.y)
            for i in range(3):
                lo[i] = min(lo[i], g[i])
                hi[i] = max(hi[i], g[i])
    return lo, hi


def hip_roof(m: Part, c: tuple, w: float, d: float, h: float, ridge: float, colour: tuple) -> None:
    """A hipped roof: a w x d base at Godot `c` (its foot), rising `h` to a ridge `ridge` long along x."""
    bm = bmesh.new()
    x, y, z = c
    base = [bm.verts.new(at(x + sx * w / 2, y, z + sz * d / 2)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    r0 = bm.verts.new(at(x - ridge / 2, y + h, z))
    r1 = bm.verts.new(at(x + ridge / 2, y + h, z))
    bm.faces.new((base[0], base[1], r1, r0))
    bm.faces.new((base[2], base[3], r0, r1))
    bm.faces.new((base[1], base[2], r1))
    bm.faces.new((base[3], base[0], r0))
    bm.faces.new(list(reversed(base)))
    m.add(bm, colour)
