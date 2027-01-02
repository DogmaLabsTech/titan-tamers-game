"""What the secret quests' model builders share (build_quest_things.py, build_quest_puzzles.py, build_quest_rooms.py): their colours,
a skin over rows of points, and an origin of its own for a part that moves. Run only inside headless Blender."""

import bpy
import bmesh

from hearth_kit import PALETTE, Model, at, colour, material, MATERIAL_NAMES

BARK = ["6b4a33", "7a563c", "5a3d2a"]
WOOD = "c79a63"
WOOD_DARK = "9a6f42"
MOSS = ["6f9a4a", "86b356", "5c8440"]
HOLE = "17110d"
COPPER = "b9743c"
COPPER_DARK = "8a5230"
VERDIGRIS = "5f9c8d"
HOOD = "5b5870"
HOOD_DARK = "2b2937"
SCARF = "3d3a4e"
MARK = "ece7ff"


def lerp(a: str, b: str, k: float) -> tuple:
    p, q = colour(a), colour(b)
    k = min(1.0, max(0.0, k))
    return tuple(p[i] + (q[i] - p[i]) * k for i in range(3))


def loft(m: Model, rows: list, paint, closed: bool = True, slot: int = PALETTE, smooth: bool = True, flip: bool = False) -> None:
    """A skin over rows of Godot points (each row as long as the others). paint(row, column, point) -> (r, g, b) for each corner, so
    colours flow over it. `closed`: the last column joins the first."""
    bm = bmesh.new()
    verts = [[bm.verts.new(at(*p)) for p in row] for row in rows]
    n = len(rows[0])
    tints = {}
    for i, row in enumerate(rows):
        for j, p in enumerate(row):
            tints[verts[i][j]] = paint(i, j, p)
    faces = []
    for i in range(len(rows) - 1):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            quad = [verts[i][j], verts[i][k], verts[i + 1][k], verts[i + 1][j]]
            if flip:
                quad.reverse()
            if len({tuple(round(c, 5) for c in v.co) for v in quad}) >= 3:
                faces.append(bm.faces.new(quad))
    bm.normal_update()
    uv = bm.loops.layers.uv.verify()
    tint = bm.loops.layers.float_color.new("Color")
    for f in bm.faces:
        f.smooth = smooth
        f.material_index = slot
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x * 0.25, loop.vert.co.z * 0.25)
            loop[tint] = (*tints[loop.vert], 1.0)
    me = bpy.data.meshes.new("part")
    bm.to_mesh(me)
    bm.free()
    for s in range(len(MATERIAL_NAMES)):
        me.materials.append(material(s))
    ob = bpy.data.objects.new("part", me)
    bpy.context.collection.objects.link(ob)
    m.parts.append(ob)


def own_origin(ob, spot: tuple):
    """Moves the object's origin to the Godot point `spot` (what it turns or flies about)."""
    from mathutils import Matrix
    ob.data.transform(Matrix.Translation(-at(*spot)))
    ob.location = at(*spot)
    return ob
