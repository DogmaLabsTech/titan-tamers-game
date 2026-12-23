"""Shared helpers for Shellport's own models (place id "shellport"), run inside headless
Blender (5.x). The build_*.py files beside this one use it.

Every model is joined from coloured parts into meshes with at most two materials, both coloured by
the vertex colours (as the town pieces: scripts/story/piece_import.gd turns that on in Godot):
"Palette" and "Glow" (window glass, lantern glass, embers: DayCycle lights it at night). Colours are
sRGB hex codes. Positions and sizes are Godot's (x, up, south: +z is
towards the camera); Blender's -Y is Godot's +Z. Every random choice comes from a fixed seed.
"""

import argparse
import colorsys
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, noise, Vector

PALETTE, GLOW, GLASS, BEAM = 0, 1, 2, 3
## Glow materials of their own for lamps that stand apart in one model (the covered bridge's four mouth
## lanterns): the kit's pool of lamplight goes under each glow surface no bigger than 1.3 m, so each
## lamp needs a surface (a material) of its own.
LAMPS = (4, 5, 6, 7, 11, 12)
## "Glass" is see-through (piece_import.gd blends it at its GLASS_ALPHA cover, times each vertex's own
## alpha: mist and spray fade out at their edges). "Beam" is light added to what is behind, at night only,
## in its vertex colour (docs/world-kit.md "Light at night"): the moonbeam on the falls, the fireflies.
## "Brook" is running water (shell_import.gd gives it brook.gdshader); "Glow-fox" the foxfire mushrooms' teal.
## "Falls" is the gorge's falling water and its foam (falls.gdshader).
BROOK, FOX, FALLS = 8, 9, 10
MATERIAL_NAMES = ["Palette", "Glow", "Glass", "Beam", "Glow-lamp1", "Glow-lamp2", "Glow-lamp3", "Glow-lamp4",
                  "Brook", "Glow-fox", "Falls", "Glow-lamp5", "Glow-lamp6"]

## The painted trim sheet (paint/trim.png, build_paint.py): {band: (its first row, its height)} in pixels from the
## top of a 1024 px picture that tiles along x; TEXEL pixels to a metre.
TRIM = {"plain": (0, 40), "gravel": (40, 56), "board": (96, 128), "grain": (224, 128), "shingle": (352, 128), "stone": (480, 256), "block": (736, 128),
        "leaf": (864, 80), "bark": (944, 80)}
SHEET = 1024.0
TEXEL = 72.0
## The plants' sheet (paint/plants.png): {tile: (column, row)} of its 256 px tiles, and its rows of bark.
CELLS = {"sycamore-a": (0, 0), "sycamore-b": (1, 0), "birch": (2, 0), "pink": (3, 0), "bough-a": (0, 1), "bough-b": (1, 1),
         "rhodo": (2, 1), "white": (3, 1), "fern": (0, 2), "reeds": (1, 2), "meadow": (2, 2), "tuft": (3, 2)}
BARKS = {"sycamore": (768, 96), "birch": (864, 80), "hemlock": (944, 80)}


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", default="")
    p.add_argument("--only", default="", help="comma-separated model names; all when empty")
    return p.parse_args(argv)


def at(x: float, up: float, south: float) -> Vector:
    """A Godot point (x, up, south) in Blender's axes."""
    return Vector((x, -south, up))


def colour(hex_code: str) -> tuple:
    """Vertex colours hold sRGB values (piece_import.gd reads them as sRGB)."""
    return tuple(int(hex_code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def mix(a: str, b: str, k: float) -> str:
    ca, cb = colour(a), colour(b)
    return "".join("%02x" % round(255 * (ca[i] + (cb[i] - ca[i]) * k)) for i in range(3))


def clear() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(slot: int) -> bpy.types.Material:
    name = MATERIAL_NAMES[slot]
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    vc = nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    mat.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    if slot in (GLASS, BEAM, BROOK, FALLS):
        # The vertex alpha drives the cover, so the glTF keeps each vertex's alpha.
        mat.node_tree.links.new(vc.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.surface_render_method = "BLENDED"
    return mat


## A part that stands on the ground is darker at its foot (GROUND_DIM), up to GROUND_REACH m.
GROUND_REACH = 0.45
GROUND_DIM = 0.7


def _ground_shade(me: bpy.types.Mesh, attr) -> None:
    """The soft dark a thing's foot has where it meets the ground, painted into its corners' colours."""
    if not me.vertices or max(v.co.z for v in me.vertices) < GROUND_REACH:
        return
    colours = [0.0] * (len(me.loops) * 4)
    attr.data.foreach_get("color", colours)
    for i, loop in enumerate(me.loops):
        z = me.vertices[loop.vertex_index].co.z
        if z < GROUND_REACH:
            k = GROUND_DIM + (1.0 - GROUND_DIM) * max(z, 0.0) / GROUND_REACH
            for c in range(3):
                colours[i * 4 + c] *= k
    attr.data.foreach_set("color", colours)


## Colours whose hue alone does not say what they are: silver timber, the bridge's red boards, green painted boards.
WOODEN = {"a8a293", "9a9485", "8f897a", "7a6f60", "9a3f2e", "8c3828", "a64634", "93402f", "2f5a3c", "24472f", "ddd6c4", "d8cfbd", "c8bfae", "e4dccb"}
STONY = {"828a80", "b39a7a", "9b9184", "a49a8b", "c9b79a", "857c71", "a8a49a", "b8b4aa", "8f8577", "9c907e", "857d72", "a3967f", "8a8378", "8b8a80", "aa9c80", "a39c8a", "b9b094", "938c7e", "9b9484", "a39c80", "aeac90"}
PLAIN = {"4b3f35", "1a1412", "3e342c"}


def stuff(hex_code: str) -> str:
    """What a part of this colour is made of: "wood", "stone", "green" or "plain" (paint, cloth, metal)."""
    if hex_code in WOODEN:
        return "wood"
    if hex_code in STONY:
        return "stone"
    if hex_code in PLAIN:
        return "plain"
    h, s, v = colorsys.rgb_to_hsv(*colour(hex_code))
    if 12 / 360 <= h <= 52 / 360 and 0.22 <= s <= 0.76 and 0.18 <= v <= 0.82:
        return "wood"
    if s < 0.22 and 0.3 <= v <= 0.76:
        return "stone"
    if 70 / 360 <= h <= 170 / 360 and s > 0.2:
        return "green"
    return "plain"


def band_for(hex_code: str, form: str, size: list) -> str:
    """The trim sheet's band for a part (`form`: box, beam, round, lump, slab, thin) whose sides, longest first, are `size`."""
    if form == "thin":
        return "plain"
    kind = stuff(hex_code)
    if form == "lump":
        return {"wood": "bark", "stone": "stone", "green": "leaf"}.get(kind, "plain")
    if kind == "wood":
        return "board" if form != "round" and size[1] <= 0.5 else "grain"
    if kind == "stone":
        return "block" if form == "box" and size[0] <= 1.7 and size[1] >= 0.08 else "stone"
    return "plain"


def lay(bm: bmesh.types.BMesh, band: str, rng: random.Random) -> None:
    """Lays every face of a part on `band` of the trim sheet: wood and shingles run along the part's longest
    edge, boards and cut stones fill their picture edge to edge, the rest at TEXEL pixels a metre."""
    uv = bm.loops.layers.uv.new("UVMap")
    if not bm.edges:
        return
    edge = max(bm.edges, key=lambda e: e.calc_length())
    axis = (edge.verts[1].co - edge.verts[0].co).normalized()
    middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    shift = rng.random()
    slide = rng.random()
    pick = rng.randrange(8)
    turned = any(f.smooth for f in bm.faces)
    around = axis.orthogonal().normalized()
    beside = axis.cross(around)

    def put(face, name: str, points: list, fill: bool = False) -> None:
        """`points` (along, across) in metres (or 0 to 1 across when `fill`)."""
        top, high = TRIM[name]
        inset = 3.0
        if name == "board" and fill:
            high = high // 2
            top += high * (pick % 2)
            inset = 1.0
        room = high - inset * 2.0
        low = min(p[1] for p in points)
        across = max(p[1] for p in points) - low
        scale = room if fill else min(TEXEL, room / max(across, 1e-4))
        free = 0.0 if fill else (room - across * scale) * slide
        for loop, (a, b) in zip(face.loops, points):
            if name == "shingle":
                a *= 1.8  # shingles a hand or two wide, whatever the course's height
            row = top + inset + free + (b if fill else (b - low) * scale)  * (room if fill else 1.0)
            loop[uv].uv = (a * TEXEL / SHEET + shift, 1.0 - row / SHEET)

    for face in bm.faces:
        n = face.normal
        spots = [v.co - middle for v in face.verts]
        if band in ("grain", "bark") and turned and face.smooth:
            points = []
            for q in spots:
                points.append((q.dot(axis), abs(math.atan2(q.dot(beside), q.dot(around))) / math.pi * min(TRIM[band][1] / TEXEL, 1.2)))
            put(face, band, points)
            continue
        if abs(n.dot(axis)) > 0.85:
            u = axis.orthogonal().normalized()
        else:
            u = (axis - n * axis.dot(n)).normalized()
        if band in ("stone", "leaf", "plain"):
            u = Vector((1.0, 0.0, 0.0)) if abs(n.x) < 0.8 else Vector((0.0, 1.0, 0.0))
            u = (u - n * u.dot(n)).normalized()
        w = n.cross(u)
        if w.z > 1e-4 or (abs(w.z) <= 1e-4 and w.y > 0.0):
            w = -w  # rows run down the picture: what is higher (or farther north) lies nearer its band's top
        flat = [(q.dot(u), q.dot(w)) for q in spots]
        if band in ("stone", "leaf", "plain"):
            # A long strip runs along the band, whichever way it lies: across it, it would smear.
            tall, long = (max(p[k] for p in flat) - min(p[k] for p in flat) for k in (1, 0))
            if tall > long:
                flat = [(b, a) for a, b in flat]
        low, high = min(p[1] for p in flat), max(p[1] for p in flat)
        left, right = min(p[0] for p in flat), max(p[0] for p in flat)
        deep = max(high - low, 1e-5)
        if band == "block":
            wide = max(right - left, 1e-5)
            k = (pick + face.index) % 8
            for loop, (a, b) in zip(face.loops, flat):
                top, tall = TRIM["block"]
                loop[uv].uv = ((k + 0.03 + 0.94 * (a - left) / wide) * tall / SHEET, 1.0 - (top + tall * (0.03 + 0.94 * (b - low) / deep)) / SHEET)
            continue
        if band in ("board", "shingle") and deep > (0.05 if band == "board" else 0.12):
            put(face, band, [(a, (b - low) / deep) for a, b in flat], fill=True)
            continue
        put(face, "grain" if band in ("board", "shingle") else band, flat)


def eased(t: float) -> float:
    """0 to 1, soft at both ends."""
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


class Model:
    """Collects the coloured parts of one mesh (Godot axes); `finish` joins them into one object. Each part
    wears the band of the trim sheet its colour and shape call for (band_for), or `paint` while that is set."""

    paint: str = ""

    def __init__(self, name: str, seed: int = 0) -> None:
        self.name = name
        self.parts: list = []
        self.rng = random.Random(seed or sum(map(ord, name)))
        self.rng_paint = random.Random(len(name) + seed)

    # ------------------------------------------------------------ the core
    def add(self, bm: bmesh.types.BMesh, hex_code: str, slot: int = PALETTE, smooth: bool | None = False,
            fade: tuple | None = None, alphas: list | None = None, tints: list | None = None,
            form: str = "thin") -> None:
        """Adds a part coloured `hex_code` (or, with `fade` = (hex at y0, y0, y1), shaded from `fade[0]`
        at height y0 to `hex_code` at y1); `alphas` a cover per vertex, `tints` a whole colour per vertex.
        `smooth` None keeps each face's own flag."""
        bm.normal_update()
        for f in bm.faces:
            f.material_index = slot
            if smooth is not None:
                f.smooth = smooth
        if slot == PALETTE and bm.verts and "UVMap" not in bm.loops.layers.uv:
            sides = sorted((max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3)), reverse=True)
            if form == "box" or form == "beam" or form == "slab":
                sides = sorted({round(e.calc_length(), 4) for e in bm.edges}, reverse=True)
                sides += [sides[-1]] * (3 - len(sides))
            lay(bm, self.paint or band_for(hex_code, form, sides), self.rng_paint)
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        for s in range(len(MATERIAL_NAMES)):
            me.materials.append(material(s))
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        top = colour(hex_code)
        if tints is not None:
            attr.data.foreach_set("color", [c for loop in me.loops for c in tints[loop.vertex_index]])
        elif alphas is not None:
            attr.data.foreach_set("color", [c for loop in me.loops for c in (*top, alphas[loop.vertex_index])])
        elif fade is None:
            attr.data.foreach_set("color", [*top, 1.0] * len(me.loops))
        else:
            low = colour(fade[0])
            span = max(fade[2] - fade[1], 1e-4)
            out = []
            for loop in me.loops:
                k = min(max((me.vertices[loop.vertex_index].co.z - fade[1]) / span, 0.0), 1.0)
                out += [low[i] + (top[i] - low[i]) * k for i in range(3)] + [1.0]
            attr.data.foreach_set("color", out)
        if slot == PALETTE and tints is None and alphas is None:
            _ground_shade(me, attr)
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.parts.append(ob)

    @staticmethod
    def _place(bm: bmesh.types.BMesh, centre: tuple, yaw: float = 0.0, pitch: float = 0.0, roll: float = 0.0) -> None:
        """Turns a part made round the origin (Blender axes) and moves it to `centre` (Godot).
        yaw turns about up (degrees, as Godot's rotation.y), pitch about x, roll about south."""
        if roll:
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.radians(roll), 3, "Y"), verts=bm.verts)
        if pitch:
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.radians(pitch), 3, "X"), verts=bm.verts)
        if yaw:
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.radians(yaw), 3, "Z"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(*centre), verts=bm.verts)

    # ------------------------------------------------------------ shapes (Godot axes)
    def box(self, centre: tuple, size: tuple, hex_code: str, yaw: float = 0.0, pitch: float = 0.0, roll: float = 0.0,
            bevel: float = 0.0, slot: int = PALETTE) -> None:
        """A box `size` (x, up, south) round `centre`."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[2], size[1], 1.0)))
        if bevel > 0.0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        self._place(bm, centre, yaw, pitch, roll)
        self.add(bm, hex_code, slot, form="box")

    def span(self, x: tuple, y: tuple, z: tuple, hex_code: str, slot: int = PALETTE) -> None:
        """A box from x[0] to x[1], y[0] to y[1] (up), z[0] to z[1] (south)."""
        self.box(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2),
                 (abs(x[1] - x[0]), abs(y[1] - y[0]), abs(z[1] - z[0])), hex_code, slot=slot)

    def beam(self, a: tuple, b: tuple, thick: float, hex_code: str, round_sides: int = 0, slot: int = PALETTE) -> None:
        """A square (or round, with `round_sides`) beam `thick` across from Godot point a to b."""
        pa, pb = at(*a), at(*b)
        d = pb - pa
        length = d.length
        bm = bmesh.new()
        if round_sides:
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=round_sides, radius1=thick / 2,
                                  radius2=thick / 2, depth=length)
        else:
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((thick, thick, length, 1.0)))
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
        bmesh.ops.translate(bm, vec=(pa + pb) / 2, verts=bm.verts)
        self.add(bm, hex_code, slot, smooth=bool(round_sides), form="round" if round_sides else "beam")

    def cylinder(self, base: tuple, radius: float, height: float, hex_code: str, top: float | None = None,
                 sides: int = 12, axis: str = "up", yaw: float = 0.0, slot: int = PALETTE, smooth: bool = True) -> None:
        """A cylinder (a cone with `top`) from `base` along `axis`: "up", "south" or "x"."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=radius,
                              radius2=radius if top is None else top, depth=height)
        bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, height / 2.0)), verts=bm.verts)
        if axis == "south":
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
        elif axis == "x":
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=bm.verts)
        if yaw:
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.radians(yaw), 3, "Z"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=at(*base), verts=bm.verts)
        along = {"up": Vector((0, 0, 1)), "south": Vector((0, -1, 0)), "x": Vector((1, 0, 0))}[axis]
        if yaw:
            along = Matrix.Rotation(math.radians(yaw), 3, "Z") @ along
        for f in bm.faces:
            f.normal_update()
            f.smooth = smooth and abs(f.normal.dot(along)) < 0.9
        self.add(bm, hex_code, slot, smooth=None, form="round")

    def ball(self, centre: tuple, radius: float, hex_code: str, squash: tuple = (1.0, 1.0, 1.0),
             segments: int = 10, slot: int = PALETTE, smooth: bool = True) -> None:
        """A sphere; `squash` scales (x, up, south)."""
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=max(segments // 2, 3), radius=radius)
        for v in bm.verts:
            v.co.x *= squash[0]
            v.co.y *= squash[2]
            v.co.z *= squash[1]
            v.co += at(*centre)
        self.add(bm, hex_code, slot, smooth=smooth, form="lump")

    def blob(self, centre: tuple, radius: float, hex_code: str, squash: tuple = (1.0, 1.0, 1.0),
             wobble: float = 0.18, detail: int = 1, floor: float | None = None, seed: int | None = None,
             fade: str | None = None, slot: int = PALETTE, smooth: bool = True) -> None:
        """A soft lump (a rock, a leaf mass): an icosphere pushed in and out. `floor` flattens it
        below that height (Godot up); `fade` shades its foot darker; `smooth` shades it soft (leaves)."""
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
        rng = random.Random(self.rng.random() if seed is None else seed)
        for v in bm.verts:
            v.co *= 1.0 + rng.uniform(-wobble, wobble)
            v.co.x *= squash[0]
            v.co.y *= squash[2]
            v.co.z *= squash[1]
            v.co += at(*centre)
            if floor is not None and v.co.z < floor:
                v.co.z = floor
        if floor is not None:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0001)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        low = centre[1] - radius * squash[1]
        self.add(bm, hex_code, slot, smooth=smooth, fade=(fade, low, centre[1] + radius * squash[1] * 0.3) if fade else None, form="lump")

    def boulder(self, centre: tuple, radius: float, hex_code: str, moss: str = "", squash: tuple = (1.2, 0.8, 1.0),
                detail: int = 1, floor: float = -0.05, cover: float = 0.55) -> None:
        """A weathered rock: worn round, a few broken flat faces, darker at its foot, one picture running over all
        of it; `moss` grows over what looks up (more with a lower `cover`), its edge ragged."""
        rng = random.Random(self.rng.random())
        off = Vector([rng.uniform(-50.0, 50.0) for _ in range(3)])
        cuts = []
        for _ in range(5):
            way = Vector((rng.uniform(-1, 1), rng.uniform(-1.2, 0.8), rng.uniform(-0.1, 1.0))).normalized()
            cuts.append((way, rng.uniform(0.7, 0.9)))
        whole = bmesh.new()
        bmesh.ops.create_icosphere(whole, subdivisions=detail, radius=1.0)
        middle = at(*centre)
        for v in whole.verts:
            p = v.co.normalized() * (1.0 + 0.2 * noise.noise(v.co * 1.2 + off))
            for way, far in cuts:
                over = p.dot(way) - far
                if over > 0.0:
                    p -= way * over * 0.8
            v.co = Vector((p.x * squash[0], p.y * squash[2], p.z * squash[1])) * radius + middle
            v.co.z = max(v.co.z, floor)
        bmesh.ops.remove_doubles(whole, verts=whole.verts, dist=0.001)
        bmesh.ops.dissolve_degenerate(whole, edges=whole.edges, dist=0.0001)
        bmesh.ops.triangulate(whole, faces=[f for f in whole.faces if len(f.verts) > 3])
        whole.normal_update()
        bed = [f for f in whole.faces if max(v.co.z for v in f.verts) <= floor + 0.002]
        bmesh.ops.delete(whole, geom=bed, context="FACES")

        def green(p: Vector, up: float) -> float:
            return up + 0.45 * noise.noise(p * (1.6 / radius) + off) if moss else -1.0
        whole.normal_update()
        whole.faces.index_update()
        grown = {f.index for f in whole.faces if green(f.calc_center_median(), f.normal.z) > cover + 0.12}
        stone, leaf = colour(hex_code), colour(moss or hex_code)
        low, span = max(middle.z - radius * squash[1], floor), radius * squash[1] * 1.1
        for band, keep in (("stone", False), ("leaf", True)):
            bm = whole.copy()
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.index in grown) != keep], context="FACES")
            if not bm.faces:
                bm.free()
                continue
            uv = bm.loops.layers.uv.new("UVMap")
            top, high = TRIM[band]
            rise = [(v.co.z + v.co.y) * 0.7 for v in whole.verts]
            least, tall = min(rise), max(max(rise) - min(rise), 0.01)
            scale = min(TEXEL, (high - 8) / tall)
            slide, lift = rng.random(), rng.random() * (high - 8 - tall * scale)
            tints = []
            bm.verts.index_update()
            for v in bm.verts:
                g = min(max((green(v.co, v.normal.z) - cover + 0.2) / 0.35, 0.0), 1.0) if moss else 0.0
                if keep:
                    g = max(g, 0.8)
                dim = 0.62 + 0.38 * min(max((v.co.z - low) / span, 0.0), 1.0)
                dim *= rng.uniform(0.95, 1.05)
                tints.append((*[min((stone[c] + (leaf[c] - stone[c]) * g) * dim, 1.0) for c in range(3)], 1.0))
            for f in bm.faces:
                for loop in f.loops:
                    p = loop.vert.co
                    row = top + 4 + lift + ((p.z + p.y) * 0.7 - least) * scale
                    loop[uv].uv = (slide + p.x * scale / SHEET, 1.0 - (top * 2 + high - row) / SHEET)
            self.add(bm, hex_code, smooth=True, tints=tints)
        whole.free()

    def foam(self, points: list, width: float, height: float = 0.05, strength: float = 1.0) -> None:
        """White water along Godot (x, z) `points`, `width` across (FALLS; falls.gdshader's foam: 1 in blue, its cover
        in the alpha: whole in the middle, none at its sides and ends). Keep it in a Model of its own, as brook."""
        bm = bmesh.new()
        grid, tints = [], []
        n = len(points)
        for i, (x, z) in enumerate(points):
            a, b = points[max(i - 1, 0)], points[min(i + 1, n - 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            long = math.hypot(dx, dz) or 1.0
            line = []
            for j, k in enumerate((0.0, 0.75, 1.0, 0.75, 0.0)):
                t = (j - 2) / 4 * width
                line.append(bm.verts.new(at(x - dz / long * t, height, z + dx / long * t)))
                tints.append((0.5, 0.0, 1.0, k * strength * (0.0 if i in (0, n - 1) else 1.0)))
            grid.append(line)
        for i in range(n - 1):
            for j in range(4):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        bm.normal_update()
        for f in list(bm.faces):
            if f.normal.z < 0:
                f.normal_flip()
        bm.verts.index_update()
        self.add(bm, "ffffff", FALLS, smooth=True, tints=tints)

    def prism(self, x: tuple, base: float, ridge: float, z: tuple, hex_code: str, along: str = "south",
              slot: int = PALETTE) -> None:
        """A gable's triangle block: the ridge runs `along` ("south": a gable facing the camera, the
        triangle in the x-up plane from x[0] to x[1], the block from z[0] to z[1]; "x": the triangle in
        the south-up plane from z[0] to z[1], the block from x[0] to x[1])."""
        bm = bmesh.new()
        if along == "south":
            mid = (x[0] + x[1]) / 2
            tri = [(x[0], base), (x[1], base), (mid, ridge)]
            front = [bm.verts.new(at(px, py, z[1])) for px, py in tri]
            back = [bm.verts.new(at(px, py, z[0])) for px, py in tri]
        else:
            mid = (z[0] + z[1]) / 2
            tri = [(z[0], base), (z[1], base), (mid, ridge)]
            front = [bm.verts.new(at(x[1], py, pz)) for pz, py in tri]
            back = [bm.verts.new(at(x[0], py, pz)) for pz, py in tri]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        for i in range(3):
            j = (i + 1) % 3
            bm.faces.new((front[i], back[i], back[j], front[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, hex_code, slot, form="slab")

    def slab(self, corners: list, thick: float, hex_code: str, slot: int = PALETTE) -> None:
        """A flat plate through four Godot points (in order round it), `thick` along its normal."""
        bm = bmesh.new()
        pts = [at(*c) for c in corners]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
        if n.z < 0 or (abs(n.z) < 1e-6 and n.y > 0):
            n = -n
        low = [bm.verts.new(p) for p in pts]
        high = [bm.verts.new(p + n * thick) for p in pts]
        bm.faces.new(high)
        bm.faces.new(list(reversed(low)))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((low[i], low[j], high[j], high[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, hex_code, slot, form="slab")

    def quad(self, corners: list, hex_code: str, two_sided: bool = True, slot: int = PALETTE) -> None:
        """A flat quad (or triangle) through Godot points, seen from both sides unless told not to."""
        bm = bmesh.new()
        vs = [bm.verts.new(at(*c)) for c in corners]
        bm.faces.new(vs)
        if two_sided:
            back = [bm.verts.new(at(*c)) for c in corners]
            f = bm.faces.new(list(reversed(back)))
            f.normal_update()
            for v in back:
                v.co += f.normal * 0.003
        self.add(bm, hex_code, slot, form="slab")

    def mist(self, points: list, width: float, height: float, hex_code: str, rows: int = 3, slot: int = GLASS,
             strength: float = 1.0, wave: float = 0.25) -> None:
        """A soft see-through band of mist (the Glass material; or of night light with `slot` BEAM) lying
        `height` over the line through Godot (x, z) `points`, `width` across: `strength` cover along its
        middle, fading to nothing at its sides and ends, a gentle rise and fall (`wave` m) along it."""
        bm = bmesh.new()
        grid: list = []
        alphas: list = []
        n = len(points)
        for i, (x, z) in enumerate(points):
            a = points[max(i - 1, 0)]
            b = points[min(i + 1, n - 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dx, dz) or 1.0
            sx, sz = -dz / length, dx / length
            end = 0.0 if i in (0, n - 1) else 1.0
            line = []
            for j in range(rows * 2 + 1):
                t = j / (rows * 2) * 2.0 - 1.0
                y = height + wave * math.sin(i * 1.7 + j) * (1.0 - abs(t))
                line.append(bm.verts.new(at(x + sx * t * width / 2, y, z + sz * t * width / 2)))
                alphas.append(strength * end * (1.0 - abs(t)) ** 1.5)
            grid.append(line)
        for i in range(n - 1):
            for j in range(rows * 2):
                bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
        bm.verts.index_update()
        self.add(bm, hex_code, slot, alphas=alphas)

    def shaft(self, top: tuple, foot: tuple, width_top: float, width_foot: float, hex_code: str, strength: float,
              turns: int = 2) -> None:
        """A soft shaft of night light (BEAM) from Godot point `top` down to `foot`: `turns` crossed
        sheets, brightest along their middle, fading out at the sides, the top and the foot."""
        for k in range(turns):
            a = math.pi * k / turns
            side = (math.cos(a), math.sin(a))
            bm = bmesh.new()
            grid, alphas = [], []
            for i in range(5):
                t = i / 4
                w = (width_top + (width_foot - width_top) * t) / 2
                c = [top[j] + (foot[j] - top[j]) * t for j in range(3)]
                line = []
                for j in range(5):
                    u = j / 2 - 1.0
                    line.append(bm.verts.new(at(c[0] + side[0] * w * u, c[1], c[2] + side[1] * w * u)))
                    alphas.append(strength * (1.0 - abs(u)) * math.sin(math.pi * (0.12 + 0.76 * t)) if abs(u) < 1.0 and 0 < i < 4 else 0.0)
                grid.append(line)
            for i in range(4):
                for j in range(4):
                    bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
            bm.verts.index_update()
            self.add(bm, hex_code, BEAM, alphas=alphas)

    def disc(self, centre: tuple, across: float, deep: float, hex_code: str, strength: float, sides: int = 8) -> None:
        """A flat glow on the water (BEAM) round Godot `centre`: brightest in the middle, gone at its rim."""
        bm = bmesh.new()
        mid = bm.verts.new(at(*centre))
        rim = [bm.verts.new(at(centre[0] + across * math.cos(k / sides * math.tau), centre[1],
                               centre[2] + deep * math.sin(k / sides * math.tau))) for k in range(sides)]
        for k in range(sides):
            bm.faces.new((mid, rim[(k + 1) % sides], rim[k]))
        bm.verts.index_update()
        self.add(bm, hex_code, BEAM, alphas=[strength] + [0.0] * sides)

    def brook(self, points: list, widths: list, height: float, melt: float = 0.0) -> None:
        """Running water (BROOK) along Godot (x, z) `points`, `widths` across at each. brook.gdshader reads
        each vertex's colour: how far across (red, 0 to 1), its width / 4 m (green), how far along / 32 m (alpha),
        and over the last `melt` metres how near its end (blue, 0 to 1: it breaks up there, into the water it runs into).
        Keep it in a Model of its own: the glTF exporter drops the alpha of a mesh whose other materials have none."""
        bm = bmesh.new()
        grid, tints, gone = [], [], 0.0
        whole = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
        for i, (x, z) in enumerate(points):
            a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            n = math.hypot(dx, dz)
            if i:
                gone += math.dist(points[i - 1], points[i])
            line = []
            for j in range(3):
                t = (j - 1) * widths[i] / 2
                line.append(bm.verts.new(at(x - dz / n * t, height, z + dx / n * t)))
                tints.append((j / 2, widths[i] / 4.0, max(0.0, 1.0 - (whole - gone) / melt) if melt else 0.0, gone / 32.0))
            grid.append(line)
        for i in range(len(points) - 1):
            for j in range(2):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        bm.normal_update()
        for f in list(bm.faces):
            if f.normal.z < 0:
                f.normal_flip()
        bm.verts.index_update()
        self.add(bm, "ffffff", BROOK, tints=tints)

    def shore(self, points: list, widths: list, sand: str, wet: str, height: float = 0.03, seed: int = 0) -> None:
        """A strip of gravel along a river's edge: Godot (x, z) `points` at the water, reaching `widths` m to
        the left of the way they run, ragged at its land side, wet and dark at the water."""
        rng = random.Random(seed)
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        top, high = TRIM["gravel"]
        dry, damp = colour(sand), colour(wet)
        rows, tints, gone = [], [], 0.0
        for i, (x, z) in enumerate(points):
            a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            n = math.hypot(dx, dz) or 1.0
            if i:
                gone += math.dist(points[i - 1], points[i])
            reach = widths[i] * rng.uniform(0.62, 1.15)
            line = []
            lap = rng.uniform(0.22, 0.6)
            # It laps over the water (WATER_LIFT up), in and out, so the shoreline is never the river's straight edge.
            for t, up, k in ((-lap, height * 1.3, 1.0), (0.3 * reach, height * 1.5, 0.45), (0.75 * reach, height * 1.4, 0.0), (reach, 0.004, 0.0)):
                line.append((bm.verts.new(at(x + dz / n * t, up, z - dx / n * t)), gone, t))
                shade = rng.uniform(0.92, 1.06)
                tints.append((*[min((dry[c] + (damp[c] - dry[c]) * k) * shade, 1.0) for c in range(3)], 1.0))
            rows.append(line)
        for a, b in zip(rows, rows[1:]):
            for j in range(3):
                face = bm.faces.new([a[j][0], b[j][0], b[j + 1][0], a[j + 1][0]])
                for loop, (_v, along, across) in zip(face.loops, (a[j], b[j], b[j + 1], a[j + 1])):
                    loop[uv].uv = (along * TEXEL * 0.6 / SHEET, 1.0 - (top + 2 + min(max((across + 0.4) / 1.9, 0.0), 1.0) * (high - 4)) / SHEET)
        bm.normal_update()
        for f in list(bm.faces):
            if f.normal.z < 0:
                f.normal_flip()
        bm.verts.index_update()
        self.add(bm, "ffffff", smooth=True, tints=tints)

    def blade(self, root: tuple, lean: tuple, height: float, width: float, low_hex: str, high_hex: str) -> None:
        """A tapering leaf, reed or frond rising from `root` (Godot), leaning by `lean` (x, south)."""
        bm = bmesh.new()
        r = at(*root)
        lx, lz = lean[0], -lean[1]
        side = Vector((-lz, lx, 0.0))
        side = side.normalized() * width / 2 if side.length > 0 else Vector((width / 2, 0, 0))
        mid = r + Vector((lx * 0.55, lz * 0.55, height * 0.6))
        tip = r + Vector((lx, lz, height))
        a, b = bm.verts.new(r - side), bm.verts.new(r + side)
        c, d = bm.verts.new(mid + side * 0.7), bm.verts.new(mid - side * 0.7)
        t = bm.verts.new(tip)
        bm.faces.new((a, b, c, d))
        bm.faces.new((d, c, t))
        back = bmesh.ops.duplicate(bm, geom=list(bm.faces))
        faces = [g for g in back["geom"] if isinstance(g, bmesh.types.BMFace)]
        bmesh.ops.reverse_faces(bm, faces=faces)
        self.add(bm, high_hex, fade=(low_hex, r.z, r.z + height))

    def words(self, text: str, centre: tuple, size: float, hex_code: str, depth: float = 0.03,
              max_width: float = 0.0, yaw: float = 0.0, flat: bool = False, slot: int = PALETTE) -> None:
        """Letters facing south (turned by `yaw`), one flat face `depth` in front of centre (a board's
        face there): no sides or back, a third of raised letters' triangles; `flat` lays them on the
        ground reading from the south, `depth` above it."""
        cu = bpy.data.curves.new("words", "FONT")
        cu.body = text
        cu.size = size
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.extrude = 0.0
        cu.fill_mode = "FRONT"
        cu.resolution_u = 2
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
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bmesh.ops.scale(bm, vec=Vector((scale, scale, 1.0)), verts=bm.verts)
        if flat:
            bmesh.ops.translate(bm, vec=Vector((0, 0, depth)), verts=bm.verts)
        else:
            bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
            bmesh.ops.translate(bm, vec=Vector((0, -depth, 0)), verts=bm.verts)
        self._place(bm, centre, yaw)
        self.add(bm, hex_code, slot)

    # ------------------------------------------------------------ finishing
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
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0004)
        bpy.ops.object.mode_set(mode="OBJECT")
        return ob


def tris(ob: bpy.types.Object) -> int:
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def export(obs: list, path: str, blend_dir: str = "") -> int:
    """Exports `obs` (the first is the root model; others, such as a Door, keep their own origin)
    as one GLB; returns the triangle count."""
    bpy.ops.object.select_all(action="DESELECT")
    still = [ob for ob in obs if ob is obs[0] or ob.name.rstrip("0123456789") == obs[0].name.rstrip("0123456789")]
    for ob in obs:
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.transform_apply(location=ob in still, rotation=True, scale=True)
        ob.select_set(False)
    for ob in obs:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                              export_texcoords=True, export_normals=True, export_animations=False)
    if blend_dir:
        os.makedirs(blend_dir, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, os.path.basename(path).replace(".glb", ".blend")))
    total = sum(tris(ob) for ob in obs)
    lo, hi = bounds(obs)
    print("SHELL %s tris=%d size=%.2fx%.2fx%.2f min=(%.2f,%.2f,%.2f)" % (
        os.path.basename(path), total, hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], *lo))
    return total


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


## The end of the name of a model's shadow caster: a coarse copy that only casts the model's shadow
## (shell_import.gd turns the model's own shadow off). A landmark's detailed mesh drawn into every
## shadow pass costs more triangles than the whole view's budget allows.
CASTER: str = "ShadowCaster"
## How the names of the materials that cast a shadow start (a model with neither is light or mist).
SOLID: tuple = ("Palette", "Glow")


def shadow_caster(ob: bpy.types.Object, keep: float = 0.3, smallest: float = 0.7) -> bpy.types.Object:
    """A coarse copy of `ob` named <name>ShadowCaster: its loose parts smaller than `smallest` metres
    (letters, nails, flowers: no shadow worth a triangle) left out and the rest decimated to `keep`
    of its triangles."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen: set = set()
    small: list = []
    for start in bm.verts:
        if start.index in seen:
            continue
        part, todo = [], [start]
        seen.add(start.index)
        while todo:
            v = todo.pop()
            part.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o.index not in seen:
                    seen.add(o.index)
                    todo.append(o)
        lo = [min(v.co[i] for v in part) for i in range(3)]
        hi = [max(v.co[i] for v in part) for i in range(3)]
        if max(hi[i] - lo[i] for i in range(3)) < smallest:
            small.extend(part)
    bmesh.ops.delete(bm, geom=small, context="VERTS")
    me = bpy.data.meshes.new(ob.name + CASTER)
    bm.to_mesh(me)
    bm.free()
    caster = bpy.data.objects.new(ob.name + CASTER, me)
    bpy.context.collection.objects.link(caster)
    caster.matrix_world = ob.matrix_world.copy()
    # One material whatever the model has: a shadow has no colours, and each surface is a draw call a pass.
    me.materials.clear()
    me.materials.append(material(PALETTE))
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    if keep < 1.0:
        mod = caster.modifiers.new("Decimate", "DECIMATE")
        mod.ratio = keep
        bpy.context.view_layer.objects.active = caster
        bpy.ops.object.select_all(action="DESELECT")
        caster.select_set(True)
        bpy.ops.object.modifier_apply(modifier="Decimate")
    return caster


## A face reaching further than this past a cut (m) is cut there; a smaller one goes whole to its middle's side.
OVERHANG = 1.0


def _cut_long_faces(ob: bpy.types.Object, axis: int, line: float) -> None:
    """Cuts the faces of `ob` that reach past `line` (Blender's x or y) on both sides: a bank's one long face, left
    whole, stretched its half's bounds over the whole town, so every view drew it."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    long = [f for f in bm.faces if min(v.co[axis] for v in f.verts) < line - OVERHANG and max(v.co[axis] for v in f.verts) > line + OVERHANG]
    normal = [0.0, 0.0, 0.0]
    normal[axis] = 1.0
    geom = list({v for f in long for v in f.verts}) + list({e for f in long for e in f.edges}) + long
    at_line = [0.0, 0.0, 0.0]
    at_line[axis] = line
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=at_line, plane_no=normal)
    bm.to_mesh(ob.data)
    bm.free()


def part(ob: bpy.types.Object, lines: list, halves: bool = True) -> list:
    """`ob` cut into stretches at the Godot z `lines` (north to south) and, with `halves`, into a west and an east half
    at x 0, each a mesh of its own: a view then draws only those it sees. Only a long face is cut (OVERHANG); each
    other goes where its middle is."""
    out = []
    for line in lines:
        _cut_long_faces(ob, 1, -line)
    if halves:
        _cut_long_faces(ob, 0, 0.0)
    edges = [-math.inf] + sorted(lines) + [math.inf]
    for lo, hi in zip(edges, edges[1:]):
        for east in (False, True) if halves else (None,):
            piece = ob.copy()
            piece.data = ob.data.copy()
            piece.name = piece.data.name = "%s%d" % (ob.name, len(out) + 1)
            bpy.context.scene.collection.objects.link(piece)
            bm = bmesh.new()
            bm.from_mesh(piece.data)
            away = [f for f in bm.faces for c in [f.calc_center_median()] if not lo <= -c.y < hi or (east is not None and (c.x >= 0.0) != east)]
            bmesh.ops.delete(bm, geom=away, context="FACES")
            bm.to_mesh(piece.data)
            empty = not bm.faces
            bm.free()
            if empty:
                bpy.data.objects.remove(piece)
            else:
                out.append(piece)
    bpy.data.objects.remove(ob)
    return out


def run(builders: dict, out_dir: str, casters: float = 0.0, parts: dict | None = None, stretches: dict | None = None) -> None:
    """Builds every model of `builders` ({name: function returning [objects]}) named in --only (all
    when it is empty) into <out_dir>/<name>.glb; with `casters` above 0 the first object also gets a shadow caster
    (shadow_caster) keeping that share of its triangles, unless it is all light or mist. `parts` ({name: [z, ...]}) cuts a
    long landmark's first object into stretches, each with a west and an east half (part); `stretches` the same without
    the halves."""
    a = args()
    only = [n for n in a.only.split(",") if n]
    os.makedirs(os.path.join(a.out, out_dir), exist_ok=True)
    for name, build in builders.items():
        if only and name not in only:
            continue
        clear()
        obs = build()
        solid = [any(slot.name.startswith(SOLID) for slot in ob.data.materials) for ob in obs]
        if casters > 0.0 and any(solid):
            assert solid[0], "%s: return its solid mesh first, it casts the shadow" % name
            caster = shadow_caster(obs[0], casters)
            print("SHELL %s caster tris=%d" % (name, tris(caster)))
            obs = obs + [caster]
        if name in (parts or {}):
            obs = part(obs[0], parts[name]) + obs[1:]
        if name in (stretches or {}):
            obs = part(obs[0], stretches[name], halves=False) + obs[1:]
        export(obs, os.path.join(a.out, out_dir, name + ".glb"), a.blend_dir)
