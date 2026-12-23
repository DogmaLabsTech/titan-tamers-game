"""Shared helpers for the gate and the wild area's props (build_gate.py, build_wild_props.py).

Run only inside headless Blender (4.2 or newer). A piece is collected from coloured parts and
joined into one mesh with one "Palette" material whose base colour is the mesh's vertex colours, so
each piece costs Godot one draw call. Godot's import keeps the colours but does not use them by
itself: the gate's GLB has scripts/story/piece_import.gd as its import script, and the wild props are
drawn by scripts/story/prop_rows.gd with a material that uses them. Parts may be tagged with a bone name: the piece then gets a skeleton and
each tagged part moves rigidly with its bone (the gate's doors).

Blender's -Y is Godot's +Z (towards the camera, south); Blender's Z is Godot's up.
"""

import argparse
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", required=True)
    p.add_argument("names", nargs="*", help="build only these pieces")
    return p.parse_args(argv)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def palette() -> bpy.types.Material:
    """The one material every piece uses: base colour from the vertex colours."""
    mat = bpy.data.materials.get("Palette")
    if mat is None:
        mat = bpy.data.materials.new("Palette")
        mat.use_nodes = True
        mat.use_backface_culling = True
        nodes = mat.node_tree.nodes
        bsdf = nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.85
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Color"
        mat.node_tree.links.new(colour.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# A smooth piece keeps edges sharper than this crisp (radians).
SHARP_ANGLE = math.radians(50.0)


class Piece:
    """Collects the coloured parts of one piece; `finish` joins them into one mesh."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.parts: list = []
        self.bones: dict = {}
        # True: smooth-shaded, with edges sharper than SHARP_ANGLE kept crisp (a log's round bark
        # and its flat cut ends); False: flat faces.
        self.smooth = False

    def add(self, bm: bmesh.types.BMesh, color: tuple, bone: str | None = None) -> None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        attr.data.foreach_set("color", [*color, 1.0] * len(me.loops))
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.parts.append((ob, bone))

    def box(self, size: tuple, centre: tuple, color: tuple, bevel: float = 0.0, turn: Matrix | None = None,
            bone: str | None = None) -> None:
        """A box `size` big round `centre`, edges cut by `bevel`, turned by `turn` (a rotation) first."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*size, 1.0)))
        if bevel > 0.0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        if turn is not None:
            bmesh.ops.transform(bm, matrix=turn, verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector(centre), verts=bm.verts)
        self.add(bm, color, bone)

    def cone(self, radius: float, top_radius: float, height: float, base: tuple, color: tuple,
             sides: int = 8, turn: float = 0.0, axis: Matrix | None = None, bone: str | None = None) -> None:
        """A cone or cylinder standing on `base` (its axis turned by `axis` if given)."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=sides, radius1=radius,
                              radius2=top_radius, depth=height)
        bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, height / 2.0)), verts=bm.verts)
        bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(turn, 3, "Z"), verts=bm.verts)
        if axis is not None:
            bmesh.ops.transform(bm, matrix=axis.to_4x4(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=Vector(base), verts=bm.verts)
        self.add(bm, color, bone)

    def blob(self, radius: float, centre: tuple, color: tuple, detail: int = 1, squash: float = 1.0,
             wobble: float = 0.0, seed: int = 0, floor: float | None = None, stretch: tuple = (1.0, 1.0)) -> None:
        """A faceted lump (a rock, a leaf clump, a flower head). `wobble` pushes its points in and out
        so no two look the same; `floor` flattens everything below that height; `stretch` scales x, y."""
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
        rng = random.Random(seed)
        for v in bm.verts:
            v.co *= 1.0 + rng.uniform(-wobble, wobble)
            v.co.x *= stretch[0]
            v.co.y *= stretch[1]
            v.co.z *= squash
            v.co += Vector(centre)
            if floor is not None and v.co.z < floor:
                v.co.z = floor
        if floor is not None:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0001)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        self.add(bm, color)

    def blade(self, root: tuple, lean: tuple, height: float, width: float, color_root: tuple, color_tip: tuple) -> None:
        """A flat tapering leaf or reed: a quad rising from `root`, leaning by `lean` (x, y) at the top,
        with a pointed tip. Two-sided by being a thin wedge (front and back faces)."""
        bm = bmesh.new()
        x, y, z = root
        side = Vector((-lean[1], lean[0], 0.0))
        side = side.normalized() * width / 2.0 if side.length > 0.0 else Vector((width / 2.0, 0.0, 0.0))
        mid = Vector((x + lean[0] * 0.55, y + lean[1] * 0.55, z + height * 0.6))
        tip = Vector((x + lean[0], y + lean[1], z + height))
        base = Vector(root)
        a = bm.verts.new(base - side)
        b = bm.verts.new(base + side)
        c = bm.verts.new(mid + side * 0.7)
        d = bm.verts.new(mid - side * 0.7)
        t = bm.verts.new(tip)
        bm.faces.new((a, b, c, d))
        bm.faces.new((d, c, t))
        self.add_two_tone(bm, color_root, color_tip, z, z + height)

    def add_two_tone(self, bm: bmesh.types.BMesh, low: tuple, high: tuple, z0: float, z1: float) -> None:
        """Adds a part coloured from `low` at height z0 to `high` at z1, made two-sided (a copy of
        every face turned the other way, so a thin leaf shows from both sides)."""
        back = bmesh.ops.duplicate(bm, geom=list(bm.faces))
        new_faces = [g for g in back["geom"] if isinstance(g, bmesh.types.BMFace)]
        bmesh.ops.reverse_faces(bm, faces=new_faces)
        # Lift the back copy a hair along its own normal, so the two never fight for the same pixels.
        for f in new_faces:
            f.normal_update()
        moved = set()
        for f in new_faces:
            for v in f.verts:
                if v not in moved:
                    v.co += f.normal * 0.004
                    moved.add(v)
        me = bpy.data.meshes.new("part")
        bm.to_mesh(me)
        bm.free()
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        span = max(z1 - z0, 0.001)
        colours = []
        for loop in me.loops:
            k = min(max((me.vertices[loop.vertex_index].co.z - z0) / span, 0.0), 1.0)
            colours += [low[i] + (high[i] - low[i]) * k for i in range(3)] + [1.0]
        attr.data.foreach_set("color", colours)
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        self.parts.append((ob, None))

    def bone(self, name: str, head: tuple, tail: tuple, parent: str | None = None) -> None:
        """Adds a bone (the piece is then skinned; untagged parts move with the first bone)."""
        self.bones[name] = (head, tail, parent)

    def finish(self) -> bpy.types.Object:
        mat = palette()
        first_bone = next(iter(self.bones), None)
        for ob, bone in self.parts:
            ob.data.materials.append(mat)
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
        # A UV map so the asset checks pass; the game never reads it (no textures, export_texcoords off).
        bpy.ops.uv.smart_project(island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
        for poly in joined.data.polygons:
            poly.use_smooth = self.smooth
        if self.smooth:
            joined.data.set_sharp_from_angle(angle=SHARP_ANGLE)
        if first_bone is not None:
            self._skin(joined)
        return joined

    def _skin(self, mesh_ob: bpy.types.Object) -> None:
        arm = bpy.data.armatures.new(self.name + "-rig")
        rig = bpy.data.objects.new(self.name + "-rig", arm)
        bpy.context.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        made = {}
        for name, (head, tail, parent) in self.bones.items():
            b = arm.edit_bones.new(name)
            b.head = Vector(head)
            b.tail = Vector(tail)
            b.roll = 0.0
            if parent is not None:
                b.parent = made[parent]
            made[name] = b
        bpy.ops.object.mode_set(mode="OBJECT")
        mesh_ob.parent = rig
        mod = mesh_ob.modifiers.new("Armature", "ARMATURE")
        mod.object = rig


def export(ob: bpy.types.Object, out_dir: str, blend_dir: str) -> None:
    """Exports `ob` (and its skeleton, if it has one) as <out_dir>/<name>.glb and saves the .blend
    next to it in `blend_dir` for asset checks."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if ob.parent is None:
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    else:
        ob.parent.select_set(True)
    glb = os.path.join(out_dir, ob.name + ".glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=False,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                              export_texcoords=False, export_animations=False, export_skins=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, ob.name + ".blend"))
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print("PIECE %s tris=%d size=%.2fx%.2fx%.2f" % (ob.name, tris, *ob.dimensions))
