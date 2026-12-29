"""Cinder Hollow's shared Blender helpers: the palette and a Piece that can also carry
"Glow" parts (lit windows, bulbs, embers: DayCycle and piece_import.gd light the "Glow" material).

Run only inside headless Blender (made with 5.3). Builds on scripts/story/blender/piece_kit.py.
Every helper here takes GODOT axes: (x, up, south), metres; it turns them into Blender's
(x, -south, up) itself, so the numbers read as they do in place.gd.

Colours are sRGB hex, as the other builders: piece_import.gd reads the vertex colours as sRGB.
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "scripts", "story", "blender"))
import piece_kit  # noqa: E402
from piece_kit import Piece  # noqa: E402


def hexc(code: str) -> tuple:
    code = code.lstrip("#")
    return tuple(int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def mix(a: tuple, b: tuple, k: float) -> tuple:
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


# Firelight for the "Beam" surfaces (KPiece.gpane, gfan): added to what is behind them, at night only. Deep
# and strong on purpose: the night's camera (AgX, low saturation) pales every light, and a "Glow" surface that
# big turns plain white.
FIRE_HOT = hexc("FF7A14")
FIRE = hexc("F04800")
FIRE_DEEP = hexc("9C2000")
LAMP = hexc("FF8A20")
LAMP_DEEP = hexc("B85208")
DARK = (0.0, 0.0, 0.0)
AMBER = hexc("F29A38")  # lamp glass: strong enough to glow its own colour (DayCycle.glow_colour_of)
# Window glass by day: the sky in its top, the dark room below.
PANE_TOP = hexc("5C6468")
PANE_LOW = hexc("23282C")

# The town's twelve colours and a few shades of them.
BRICK = hexc("9C3B2A")
BRICK_LIGHT = hexc("B04A36")
BRICK_DARK = hexc("80301F")
SOOT = hexc("4A2A24")
STONE = hexc("CDBB9C")
STONE_DARK = hexc("A8977A")
IRON = hexc("2E3138")
IRON_LIGHT = hexc("454A54")
EMBER = hexc("F08A2C")
GOLD = hexc("F6C36A")
BRASS = hexc("D9A441")
OAK = hexc("C8641E")
MAPLE = hexc("A8321E")
OLIVE = hexc("7D7A3A")
MEADOW = hexc("A49A52")
TEAL = hexc("3F6F78")
TEAL_DARK = hexc("2E555C")
CREAM = hexc("EFE3C8")
VIOLET = hexc("5E4F86")
WOOD = hexc("7A5A3E")
WOOD_DARK = hexc("5A3F2A")
WOOD_LIGHT = hexc("9C7A55")
WHITE = hexc("F4F0E6")
HALL_DARK = hexc("1A1412")
GLASS = hexc("3A4652")
LEAF_GREEN = hexc("4E6B3A")
BOX_GREEN = hexc("3E5A2E")
COPPER = hexc("5E9C86")
COAL = hexc("23201E")
CLAY = hexc("8A5A3C")
ROCK = hexc("8F8576")
ROCK_DARK = hexc("6E665A")
MOSS = hexc("5E6E34")
PUMPKIN = hexc("E07A22")
APPLE = hexc("B8322A")
HAY = hexc("D9B35E")
MUM_COLOURS = [hexc("E8B23A"), hexc("B5532A"), hexc("7E3A6A")]


def g(x: float, up: float, south: float) -> Vector:
    """Godot (x, up, south) to Blender (x, y, z)."""
    return Vector((x, -south, up))


def yaw(deg: float) -> Matrix:
    """A turn about the up axis by `deg` degrees (Godot's +y turn, counter-clockwise seen from above)."""
    return Matrix.Rotation(math.radians(deg), 4, "Z")


class KPiece(Piece):
    """A piece with Godot-axis helpers and optional "Glow" parts."""

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.glow_parts: dict = {}

    # -- glow -------------------------------------------------------------------------------
    def glowing(self, start: int, glow: bool | str = True) -> None:
        """Marks every part added since `start` (a len(self.parts) taken before) as Glow: the plain "Glow"
        material, or with a name (glow="ember") its own "Glow-ember" material, which DayCycle lights in its
        own colour apart from the model's other glowing parts (one glow surface glows one colour). "Beam" (or
        "Beam-..."): a light shaft's material, added in its vertex colours at night only."""
        material = "Glow" if glow is True else (str(glow) if str(glow).startswith("Beam") else "Glow-" + str(glow))
        for ob, _bone in self.parts[start:]:
            self.glow_parts[ob.name] = material

    # -- Godot-axis shapes ------------------------------------------------------------------
    def gbox(self, size: tuple, centre: tuple, color: tuple, bevel: float = 0.0, turn_deg: float = 0.0,
             tilt: Matrix | None = None, glow: bool | str = False) -> None:
        """A box `size` = (x, up, south) round Godot `centre`, turned `turn_deg` about up."""
        n = len(self.parts)
        m = yaw(turn_deg)
        if tilt is not None:
            m = m @ tilt
        self.box((size[0], size[2], size[1]), tuple(g(*centre)), color, bevel=bevel, turn=m)
        if glow:
            self.glowing(n, glow)

    def gcyl(self, radius: float, top: float, height: float, foot: tuple, color: tuple, sides: int = 8,
             axis: str = "up", glow: bool | str = False) -> None:
        """A cylinder or cone from Godot `foot`, along up, or along "x" or "south"."""
        n = len(self.parts)
        if axis == "up":
            self.cone(radius, top, height, tuple(g(*foot)), color, sides=sides)
        elif axis == "x":
            self.cone(radius, top, height, tuple(g(*foot)), color, sides=sides,
                      axis=Matrix.Rotation(math.pi / 2.0, 3, "Y"))
        else:  # "south": Blender -y
            self.cone(radius, top, height, tuple(g(*foot)), color, sides=sides,
                      axis=Matrix.Rotation(math.pi / 2.0, 3, "X"))
        if glow:
            self.glowing(n, glow)

    def gball(self, radius: float, centre: tuple, color: tuple, detail: int = 1, squash: float = 1.0,
              wobble: float = 0.0, seed: int = 0, stretch: tuple = (1.0, 1.0), floor: float | None = None,
              glow: bool | str = False) -> None:
        n = len(self.parts)
        self.blob(radius, tuple(g(*centre)), color, detail=detail, squash=squash, wobble=wobble, seed=seed,
                  stretch=stretch, floor=floor)
        if glow:
            self.glowing(n, glow)

    def gbeam(self, a: tuple, b: tuple, thick: float, color: tuple, sides: int = 6, glow: bool | str = False) -> None:
        """A round rod from Godot point `a` to `b`."""
        n = len(self.parts)
        pa, pb = g(*a), g(*b)
        d = pb - pa
        length = d.length
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=sides, radius1=thick / 2.0,
                              radius2=thick / 2.0, depth=length)
        bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, length / 2.0)), verts=bm.verts)
        rot = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
        bmesh.ops.translate(bm, vec=pa, verts=bm.verts)
        self.add(bm, color)
        if glow:
            self.glowing(n, glow)

    def gprism(self, outline: list, depth: float, south: float, color: tuple, glow: bool | str = False) -> None:
        """A flat shape `outline` [(x, up), ...] in the x-up plane, `depth` thick, its front at Godot z
        `south` (it reaches back to south - depth). For gables, false fronts, signs."""
        n = len(self.parts)
        bm = bmesh.new()
        front = [bm.verts.new(g(x, y, south)) for x, y in outline]
        back = [bm.verts.new(g(x, y, south - depth)) for x, y in outline]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        k = len(outline)
        for i in range(k):
            j = (i + 1) % k
            bm.faces.new((front[i], back[i], back[j], front[j]))
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        self.add(bm, color)
        if glow:
            self.glowing(n, glow)

    def groof(self, x0: float, x1: float, z_front: float, z_back: float, eave: float, ridge: float,
              color: tuple, thick: float = 0.12, hip: float = 0.0) -> None:
        """A gabled (or hipped, `hip` > 0 pulls the ridge in at each end) roof over x0..x1, front
        eave at z_front, back eave at z_back, eaves at height `eave`, ridge at `ridge`."""
        bm = bmesh.new()
        zm = (z_front + z_back) / 2.0
        pts_top = [g(x0, eave, z_front), g(x1, eave, z_front), g(x1 - hip, ridge, zm), g(x0 + hip, ridge, zm),
                   g(x0, eave, z_back), g(x1, eave, z_back)]
        dn = Vector((0.0, 0.0, -thick))
        a, b, c, d, e, f = [bm.verts.new(p) for p in pts_top]
        a2, b2, c2, d2, e2, f2 = [bm.verts.new(p + dn) for p in pts_top]
        faces = [(a, b, c, d), (f, e, d, c), (a2, d2, c2, b2), (f2, c2, d2, e2),
                 (a, a2, b2, b), (e, f, f2, e2)]
        if hip > 0.0:
            faces += [(b, f, c), (e, a, d), (b2, c2, f2), (e2, d2, a2), (b, b2, f2, f), (e, e2, a2, a)]
        else:
            faces += [(b, f, c), (a, d, e), (b2, c2, f2), (a2, e2, d2), (b, b2, f2, f), (a, e, e2, a2)]
        for fc in faces:
            try:
                bm.faces.new(fc)
            except ValueError:
                pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        self.add(bm, color)

    def groof_rows(self, x0: float, x1: float, z_front: float, z_back: float, eave: float, ridge: float,
                   color: tuple, cap: tuple, rows: int = 5, hip: float = 0.0) -> None:
        """Shingle rows (thin battens a shade off the roof's colour) across both slopes of a roof made
        with groof (same x0..x1, eaves, ridge and hip), and a ridge cap: so a roof seen from the
        game's high camera is not one flat colour."""
        zm = (z_front + z_back) / 2.0
        for side_z in (z_front, z_back):
            for k in range(rows):
                t = (k + 0.5) / rows
                y = eave + (ridge - eave) * t + 0.03
                z = side_z + (zm - side_z) * t
                self.gbeam((x0 + hip * t + 0.05, y, z), (x1 - hip * t - 0.05, y, z), 0.05, color, sides=3)
        self.gbeam((x0 + hip, ridge + 0.04, zm), (x1 - hip, ridge + 0.04, zm), 0.14, cap, sides=4)

    def gtext(self, words: str, height: float, centre: tuple, color: tuple, depth: float = 0.0,
              turn_deg: float = 0.0, glow: bool | str = False) -> float:
        """Words in Blender's own font, letters `height` tall (capitals), standing in the x-up plane
        and read from the south, their middle at Godot `centre` (flat, front face only, unless `depth`);
        returns how wide they came out."""
        n = len(self.parts)
        curve = bpy.data.curves.new("words", "FONT")
        curve.body = words
        curve.size = height / 0.7
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.extrude = depth / 2.0
        curve.resolution_u = 1 if height < 0.15 else 2
        curve.fill_mode = "BOTH" if depth > 0.0 else "FRONT"
        ob = bpy.data.objects.new("words", curve)
        bpy.context.collection.objects.link(ob)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(depsgraph))
        bpy.data.objects.remove(ob)
        bm = bmesh.new()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bmesh.ops.dissolve_limit(bm, angle_limit=0.02, verts=bm.verts, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        width = max(v.co.x for v in bm.verts) - min(v.co.x for v in bm.verts)
        stand = Matrix.Rotation(math.pi / 2.0, 4, "X")
        bmesh.ops.transform(bm, matrix=yaw(turn_deg) @ stand, verts=bm.verts)
        bmesh.ops.translate(bm, vec=g(*centre), verts=bm.verts)
        self.add(bm, color)
        if glow:
            self.glowing(n, glow)
        return width

    # -- light in its own colours ("Beam") and painted panes -------------------------------------
    def gmesh(self, points: list, faces: list, colours: list, glow: bool | str = False) -> None:
        """An open surface from Godot `points`, `faces` (indices; keep their order) and one colour a point."""
        n = len(self.parts)
        me = bpy.data.meshes.new("part")
        me.from_pydata([tuple(g(*pt)) for pt in points], [], faces)
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        out = []
        for loop in me.loops:
            out += [*colours[loop.vertex_index], 1.0]
        attr.data.foreach_set("color", out)
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.parts.append((ob, None))
        if glow:
            self.glowing(n, glow)

    def gpane(self, centre: tuple, across: tuple, up: tuple, low: tuple, high: tuple,
              glow: bool | str = False) -> None:
        """A flat pane round Godot `centre`, `across` and `up` its half sides (Godot vectors; across x up points
        out of its face), coloured `low` at its foot to `high` at its top."""
        c, a, u = Vector(centre), Vector(across), Vector(up)
        self.gmesh([tuple(c - a - u), tuple(c + a - u), tuple(c + a + u), tuple(c - a + u)], [(0, 1, 2, 3)],
                   [low, low, high, high], glow=glow)

    def gfan(self, centre: tuple, across: tuple, up: tuple, colour: tuple, sides: int = 12, core: float = 0.42,
             mid: float = 0.4, glow: bool | str = "Beam") -> None:
        """A soft round light: `colour` in the middle, `mid` of it at `core` of the way out, nothing at the
        rim (`across` and `up` are its half axes)."""
        c, a, u = Vector(centre), Vector(across), Vector(up)
        points, colours, faces = [tuple(c)], [colour], []
        for share, k in ((core, mid), (1.0, 0.0)):
            for i in range(sides):
                t = 2.0 * math.pi * i / sides
                points.append(tuple(c + (a * math.cos(t) + u * math.sin(t)) * share))
                colours.append(mix(DARK, colour, k))
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((0, 1 + i, 1 + j))
            faces.append((1 + i, 1 + sides + i, 1 + sides + j, 1 + j))
        self.gmesh(points, faces, colours, glow=glow)

    def garch(self, centre: tuple, radius: float, colour: tuple, glow: bool | str = False, sides: int = 6) -> None:
        """A flat half-round pane facing south, its flat edge at Godot `centre` (an arched window's head)."""
        x, y, z = centre
        points = [(x, y, z)] + [(x + radius * math.cos(math.pi * i / sides), y + radius * math.sin(math.pi * i / sides), z)
                                for i in range(sides + 1)]
        self.gmesh(points, [(0, i + 1, i + 2) for i in range(sides)], [colour] * len(points), glow=glow)

    def halo(self, centre: tuple, radius: float, colour: tuple, sides: int = 12) -> None:
        """A soft light round a flame or a lamp, turned up to the game's camera (from the south, high up)."""
        self.gfan(centre, (radius, 0.0, 0.0), (0.0, radius * 0.5, -radius * 0.87), colour, sides=sides)

    def pool(self, x: float, z: float, rx: float, rz: float, colour: tuple, up: float = 0.16) -> None:
        """Firelight lying on the ground."""
        self.gfan((x, up, z), (rx, 0.0, 0.0), (0.0, 0.0, -rz), colour, sides=14)

    def finish(self) -> bpy.types.Object:
        """As Piece.finish, but parts marked Glow keep their glow material ("Glow", "Glow-ember", ...)."""
        mat = piece_kit.palette()
        glows = [glow_material(name) for name in sorted(set(self.glow_parts.values()))]
        first_bone = next(iter(self.bones), None)
        for ob, bone in self.parts:
            ob.data.materials.append(mat)
            for glow in glows:
                ob.data.materials.append(glow)
            if ob.name in self.glow_parts:
                index = 1 + [g.name for g in glows].index(self.glow_parts[ob.name])
                for poly in ob.data.polygons:
                    poly.material_index = index
            if first_bone is not None:
                group = ob.vertex_groups.new(name=bone or first_bone)
                group.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
        bpy.ops.object.select_all(action="DESELECT")
        for ob, _bone in self.parts:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0][0]
        bpy.ops.object.join()
        joined = bpy.context.view_layer.objects.active
        joined.name = self.name
        joined.data.name = self.name
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0005)
        bpy.ops.uv.smart_project(island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
        for poly in joined.data.polygons:
            poly.use_smooth = self.smooth
        if self.smooth:
            joined.data.set_sharp_from_angle(angle=piece_kit.SHARP_ANGLE)
        if first_bone is not None:
            self._skin(joined)
        return joined


def glow_material(name: str = "Glow") -> bpy.types.Material:
    """A glow material ("Glow" or "Glow-<kind>"): vertex colours, as Palette; piece_import.gd makes it shine."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nodes = mat.node_tree.nodes
        bsdf = nodes["Principled BSDF"]
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Color"
        mat.node_tree.links.new(colour.outputs["Color"], bsdf.inputs["Base Color"])
        mat.node_tree.links.new(colour.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0
    return mat


def split_light(ob: bpy.types.Object) -> list:
    """Takes the glowing surfaces ("Glow...", "Beam") of `ob` off into a second object "<name>-light", so Godot
    can draw them without a shadow pass (no_shadows.py): [ob, light], or [ob] when nothing glows."""
    names = [slot.material.name for slot in ob.material_slots]
    lit = [i for i, poly in enumerate(ob.data.polygons) if names[poly.material_index] != "Palette"]
    if not lit or len(lit) == len(ob.data.polygons):
        return [ob]
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    for i in lit:
        ob.data.polygons[i].select = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    light = next(o for o in bpy.context.selected_objects if o is not ob)
    light.name = light.data.name = ob.name + "-light"
    return [ob, light]


def tris(ob: bpy.types.Object) -> int:
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def run(builders: dict, budgets: dict, split: bool = False) -> None:
    """Builds every entry of `builders` (name -> function(name) -> object) and exports it; fails
    (exit 1) when one is over its triangle budget, so a rebuild can't creep past it. `split`: the light surfaces
    become their own object (split_light)."""
    a = piece_kit.args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    only = os.environ.get("HOLLOW_ONLY", "")
    over = []
    for name, build in builders.items():
        if only and name not in only.split(","):
            continue
        piece_kit.clear_scene()
        built = build(name)
        if split:
            first = built if isinstance(built, list) else [built]
            parts = split_light(first[0]) + first[1:]
            built = parts if len(parts) > 1 else parts[0]
        if isinstance(built, list):
            count = sum(tris(ob) for ob in built)
            export_all(built, a.out, a.blend_dir)
        else:
            count = tris(built)
            piece_kit.export(built, a.out, a.blend_dir)
        if count > budgets.get(name, 10 ** 9):
            over.append("%s %d > %d" % (name, count, budgets[name]))
    if over:
        print("OVER BUDGET: " + "; ".join(over))
        sys.exit(1)


def export_all(obs: list, out_dir: str, blend_dir: str) -> None:
    """Exports a body and its moving parts (obs[0] named for the file; the rest keep their names and
    their origins, as the clock tower's hands) as one <out_dir>/<name>.glb, its .blend in `blend_dir`."""
    body = obs[0]
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for ob in obs:
        ob.select_set(True)
    glb = os.path.join(out_dir, body.name + ".glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=False,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                              export_texcoords=any(m is not None and m.name == "Plants" for ob in obs for m in ob.data.materials), export_animations=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, body.name + ".blend"))
    print("PIECE %s tris=%d size=%.2fx%.2fx%.2f parts=%d" % (body.name, sum(tris(ob) for ob in obs),
                                                             *body.dimensions, len(obs)))


def budgets(group: str) -> dict:
    """The triangle budgets of `group` ("props", "landmarks", "buildings") from budgets.json."""
    import json
    with open(os.path.join(HERE, "budgets.json")) as f:
        return json.load(f)[group]
