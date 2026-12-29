"""Builds the Tamer Ball in headless Blender: our own design, a round crystal ball cut in big facets that opens like a
jewel case. Each half has a gold rim (together the belt round its middle); the lower half sits in a gold setting of
four leaf claws, the upper half carries two chubby horns, a ring with a small stone and the
clasp with the game's horned T; a little star of light sits inside.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/items/blender/build_tamer_ball.py -- \
      --out assets/items --blend-dir <scratch folder>
Writes tamer-ball.glb (its colour texture embedded; Godot extracts it as tamer-ball_tamer-ball-colour.png) and saves
<blend-dir>/tamer-ball.blend. The shapes' helpers, the paint and the bake are item_kit.py's.

The GLB holds three meshes: Bottom, Top (its origin on the hinge at the back of the belt: turn it round x to open
the ball) and Core (the star, its origin at its middle). All have one material, M_Ball; in the game
assets/items/tamer_ball.gdshader draws it (BallLook, scripts/items/ball_look.gd), and reads from the second UV what
a point is made of:
  u: 0 the clasp's enamel, 0.1 plain paint (the horned T), 0.3 the bowl inside, 0.5 gold, 0.7 crystal, 0.9 the star
  v: crystal: the facet's own tone; on the lid 2 more
Sizes are metres; it stands on z = 0, its front to -y (Godot +z).
"""

import argparse
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_kit as kit  # noqa: E402
from item_kit import V, Paint  # noqa: E402

bmesh = kit.bmesh
R = 0.066  # the crystal's radius
MID = 0.076  # the height of the ball's middle, where it opens
WALL = 0.006  # how thick the crystal is
HINGE = V((0.0, R + 0.005, MID))
KIND = {"enamel": 0.0, "plain": 0.1, "lining": 0.3, "gold": 0.5, "gem": 0.7, "core": 0.9}
NODES = ("Bottom", "Top", "Core")
SIDES = 10  # facets round the ball

GEM, GEM_DEEP, GEM_LIGHT = "2f6fe0", "173a9c", "58a8ff"
GOLD, GOLD_DEEP, GOLD_LIGHT = "f0b63c", "a8641c", "ffe27a"
WHITE = "fff6e0"


def gem() -> Paint:
    return Paint("gem", GEM, GEM_DEEP, GEM_LIGHT, mottle=0.05, sun=0.0, ao=0.3, smooth=False, grain=0.3)


def gold(name: str = "gold", sun: float = 0.06) -> Paint:
    return Paint(name, GOLD, GOLD_DEEP, GOLD_LIGHT, mottle=0.07, sun=sun, ao=0.75, grain=0.6)


class Ball:
    """The parts, each with the node it belongs to and what it is made of."""

    def __init__(self) -> None:
        self.item = kit.Item("tamer-ball")

    def add(self, node: str, kind: str, bm, paint: Paint) -> None:
        self.item.add(bm, paint)
        me = self.item.parts[-1][0].data
        for name, value in (("ball_node", NODES.index(node)), ("ball_kind", round(KIND[kind] * 10))):
            layer = me.attributes.new(name, "INT", "FACE")
            layer.data.foreach_set("value", [value] * len(me.polygons))


def shell(up: float) -> "bmesh.types.BMesh":
    """Half the crystal (up: 1 the upper, -1 the lower): facets outside, each edge a thin bevel; open at the belt.
    Each ring is turned half a step from the one before, so the facets are kites and triangles."""
    bm = bmesh.new()
    rings = [(4.0, 0), (31.0, 1), (62.0, 0)]  # (degrees over the belt, half a step on)
    vs = []
    for lat, half in rings:
        a = math.radians(lat)
        # Points stand a little out, so the flat facets keep the ball's round outline.
        r = R * 1.012
        vs.append([bm.verts.new((r * math.cos(a) * math.cos(2 * math.pi * (i + half / 2) / SIDES),
                                 r * math.cos(a) * math.sin(2 * math.pi * (i + half / 2) / SIDES), MID + up * r * math.sin(a)))
                   for i in range(SIDES)])
    # The table: a small flat ten-sided facet on the pole, turned half a step.
    a = math.radians(79.0)
    table = [bm.verts.new((R * math.cos(a) * math.cos(2 * math.pi * (i + 0.5) / SIDES),
                           R * math.cos(a) * math.sin(2 * math.pi * (i + 0.5) / SIDES), MID + up * R * math.sin(a))) for i in range(SIDES)]
    vs.append(table)
    for k in range(3):
        lower, upper = vs[k], vs[k + 1]
        turned = k % 2 == 1  # lower is the turned ring
        for i in range(SIDES):
            j = (i + 1) % SIDES
            if not turned:  # upper[i] sits between lower[i] and lower[j]
                bm.faces.new((lower[i], lower[j], upper[i]))
                bm.faces.new((upper[i], lower[j], upper[j]))
            else:  # lower[i] sits between upper[i] and upper[j]
                bm.faces.new((lower[i], upper[j], upper[i]))
                bm.faces.new((lower[i], lower[j], upper[j]))
    bm.faces.new(table)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.dot(f.calc_center_median() - V((0, 0, MID))) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    inner = [e for e in bm.edges if not e.is_boundary]
    bmesh.ops.bevel(bm, geom=inner, offset=R * 0.0105, segments=1, affect="EDGES", clamp_overlap=True)
    return bm


def bowl(up: float) -> "bmesh.types.BMesh":
    """The smooth bowl inside a half, seen when the ball is open."""
    r = R - WALL
    prof = [(r * math.cos(math.radians(d)), MID + up * r * math.sin(math.radians(d))) for d in (2, 24, 48, 70)] + [(0.0, MID + up * r)]
    bm = bmesh.new()
    seg = 18
    rows = [[bm.verts.new((rr * math.cos(2 * math.pi * i / seg), rr * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)] if rr > 0
            else [bm.verts.new((0, 0, z))] for rr, z in prof]
    for a, b in zip(rows, rows[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[0]) if len(b) == 1 else (a[i], a[j], b[j], b[i]))
    return bm


def add_open(ball: Ball, node: str, kind: str, bm, paint: Paint, inside: bool) -> None:
    """An open sheet: Item.add turns its normals out, so a bowl is turned to face the middle afterwards."""
    ball.add(node, kind, bm, paint)
    me = ball.item.parts[-1][0].data
    out = sum((p.center - V((0, 0, MID))).dot(p.normal) for p in me.polygons)
    if (out > 0) == inside:
        me.flip_normals()


def rim(up: float) -> "bmesh.types.BMesh":
    """A half's gold rim: round outside, a flat lip at the seam that covers the crystal's edge."""
    o = R + 0.0058
    i = R - WALL - 0.0035
    prof = [(i, 0.0005), (o - 0.0014, 0.0005), (o - 0.0001, 0.0020), (o - 0.0001, 0.0052), (o - 0.0022, 0.0076), (R - 0.0015, 0.0086)]
    return kit.lathe([(r, MID + up * z) for r, z in prof], 36)


def leaf(angle: float) -> "bmesh.types.BMesh":
    """One claw of the setting: a broad pointed leaf rounded like a petal, with a raised rib, that hugs the crystal from the pole up to
    just under the belt."""
    near, far, broad, steps, across = -84.0, -9.0, 0.0205, 7, 6
    bm = bmesh.new()
    layers = []
    for lift in (0, 1):
        rows = []
        for s in range(steps + 1):
            t = s / steps
            lat = math.radians(near + (far - near) * t)
            # Full in its belly, then drawn in to a fine tip.
            wide = broad * (0.60 * (1 - t) + 0.75 * math.sin(math.pi * t ** 0.75)) * (1 - t) ** 0.30 if s < steps else 0.0
            row = []
            for c in range(across + 1):
                k = c / across * 2 - 1
                thick = (0.0006 + 0.0050 * math.sqrt(max(0.0, 1 - k * k)) + 0.0012 * (abs(k) < 0.1)) * (1.0 - 0.40 * t)
                r = R * 0.955 if not lift else R + thick
                ring = max(r * math.cos(lat), 0.004)
                a = angle + k * wide / max(ring, 0.018)
                row.append(bm.verts.new((ring * math.cos(a), ring * math.sin(a), MID + r * math.sin(lat))))
            rows.append(row)
        layers.append(rows)
    low, top = layers
    for s in range(steps):
        for c in range(across):
            bm.faces.new((top[s][c], top[s][c + 1], top[s + 1][c + 1], top[s + 1][c]))
        for c, way in ((0, 1), (across, -1)):
            face = (low[s][c], top[s][c], top[s + 1][c], low[s + 1][c])
            bm.faces.new(face if way > 0 else face[::-1])
    return bm


def horn(side: int) -> "bmesh.types.BMesh":
    """A chubby horn from the belt's side: out, then sweeping up to a rounded tip."""
    pts, radii = [], []
    steps = 9
    for k in range(steps + 1):
        t = k / steps
        # An arc from pointing out to pointing up and a touch in.
        a = math.radians(-12 + 112 * t)
        out = 0.0225 * (math.sin(a) + math.sin(math.radians(12)))
        rise = 0.0360 * (1 - math.cos(a)) * 1.05
        pts.append(V((side * (R - 0.004 + out), -0.004, MID + 0.009 + rise)))
        radii.append(max(0.0, 0.0132 * (1 - t ** 1.9) ** 0.72 + 0.0010 * (1 - t)))
    radii[-1] = 0.0
    return kit.tube(pts, radii, 12)


def shield_outline(w: float, h: float) -> list:
    """A soft shield, point down, counter-clockwise from the front."""
    half = [(0.0, -0.56), (0.15, -0.49), (0.30, -0.36), (0.415, -0.18), (0.48, 0.04), (0.495, 0.26), (0.455, 0.385), (0.34, 0.435), (0.17, 0.445)]
    pts = [(x * w, z * h) for x, z in half] + [(0.0, 0.45 * h)] + [(-x * w, z * h) for x, z in reversed(half[1:])]
    return pts


def star() -> "bmesh.types.BMesh":
    """The light inside: a small eight-pointed star crystal."""
    bm = bmesh.new()
    c = V((0, 0, MID))
    tips = 8
    long = (0.0165, 0.0068, 0.0118, 0.0068)
    ring = [bm.verts.new(c + V((math.cos(math.pi * i / tips), 0, math.sin(math.pi * i / tips))) * long[i % 4])
            for i in range(tips * 2)]
    for y in (-0.0062, 0.0062):
        p = bm.verts.new(c + V((0, y, 0)))
        for i in range(tips * 2):
            j = (i + 1) % (tips * 2)
            bm.faces.new((ring[i], ring[j], p) if y < 0 else (ring[j], ring[i], p))
    return bm


def shapes(ball: Ball) -> None:
    lining = Paint("lining", "fff0c4", "f3c468", "fffbe8", mottle=0.03, sun=0.0, ao=0.2, grain=0.2)
    for node, up in (("Bottom", -1.0), ("Top", 1.0)):
        add_open(ball, node, "gem", shell(up), gem(), False)
        add_open(ball, node, "lining", bowl(up), lining, True)
        ball.add(node, "gold", rim(up), gold("rim"))
    # Beads round the belt, between the horns, the clasp and the hinge: on the lower rim only, so the seam stays clean.
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        if abs(math.cos(a)) > 0.93 or abs(math.cos(a)) < 0.30:
            continue
        at = V((math.cos(a) * (R + 0.0052), math.sin(a) * (R + 0.0052), MID - 0.0042))
        ball.add("Bottom", "enamel", kit.sphere(at, (0.0032, 0.0032, 0.0032), (8, 4)),
                 Paint("bead", "10399f", "091952", "2781e8", mottle=0.01, sun=0.08))
    # The setting: a foot to stand on and four leaves.
    foot = [(0.0, 0.0), (0.0285, 0.0), (0.0318, 0.0024), (0.0308, 0.0058), (0.0250, 0.0078), (0.0215, 0.0120)]
    low_gold = Paint("foot", "dd9c34", "c98a2c", GOLD, mottle=0.07, sun=0.05, ao=0.6, grain=0.6)
    ball.add("Bottom", "gold", kit.lathe(foot + [(0.0, 0.0120)], 30), low_gold)
    leaf_gold = Paint("leaf", GOLD, "c98a2c", GOLD_LIGHT, mottle=0.06, sun=0.05, ao=0.75, grain=0.6)
    for a in (48, 132, 228, 312):
        add_open(ball, "Bottom", "gold", leaf(math.radians(a)), leaf_gold, False)
    # The cap on the top: a gold ring that holds the crystal from above too, with a small cut stone in it.
    top = MID + R * math.sin(math.radians(79.0))
    cap = [(0.0, top - 0.0030), (0.0140, top - 0.0030), (0.0185, top - 0.0052), (0.0212, top - 0.0038), (0.0206, top - 0.0012),
           (0.0160, top + 0.0008), (0.0130, top + 0.0024), (0.0108, top + 0.0022), (0.0104, top + 0.0006), (0.0, top + 0.0006)]
    ball.add("Top", "gold", kit.lathe(cap, 24), gold("cap", 0.1))
    stone = [(0.0, top + 0.0002), (0.0110, top + 0.0002), (0.0100, top + 0.0040), (0.0058, top + 0.0062), (0.0, top + 0.0064)]
    ball.add("Top", "gem", kit.lathe(stone, 8), gem())
    # The horns, each growing out of a round socket on the belt.
    for side in (-1, 1):
        ball.add("Top", "gold", horn(side), Paint("horn", "f2c35a", GOLD, "fff3d2", mottle=0.05, sun=0.0, ao=0.7, grain=0.6))
        at = V((side * (R + 0.0030), -0.004, MID + 0.0092))
        add_open(ball, "Top", "gold", kit.place(kit.lathe([(0.0128, -0.004), (0.0152, -0.0022), (0.0152, 0.0010), (0.0130, 0.0032), (0.0, 0.0032)], 16),
                 Matrix.Translation(at) @ Matrix.Rotation(side * math.radians(72), 4, "Y")), gold("socket"), False)
    # The clasp: a shield in two steps over the seam, and the horned T on it.
    front = -(R + 0.0058)
    lift = Matrix.Translation(V((0, 0, MID + 0.003)))
    ball.add("Top", "gold", kit.place(kit.prism(shield_outline(0.050, 0.053), front - 0.0030, front + 0.0060, bevel=0.0018, segments=2), lift), gold("clasp"))
    ball.add("Top", "enamel", kit.place(kit.prism(shield_outline(0.041, 0.044), front - 0.0044, front, bevel=0.0010, segments=1), lift),
             Paint("enamel", "102265", "090f36", "1452ab", mottle=0.012, sun=0.0, ao=0.4, grain=0.3))
    mark = kit.Item("mark")
    kit.horned_t(mark, Paint("mark", WHITE, "ffe2a0", "ffffff", mottle=0.02, sun=0.0, ao=0.2), 0.027, front - 0.0044, 0.0018, MID - 0.001)
    for ob, paint in mark.parts:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bpy.data.objects.remove(ob)
        ball.add("Top", "plain", bm, paint)
    # The hinge: a barrel at the back, its middle knuckle on the lower half.
    for node, x0, x1 in (("Top", -0.0125, -0.0045), ("Bottom", -0.0042, 0.0042), ("Top", 0.0045, 0.0125)):
        prof = [(0.0, x0), (0.0042, x0), (0.0050, x0 + 0.0008), (0.0050, x1 - 0.0008), (0.0042, x1), (0.0, x1)]
        ball.add(node, "gold", kit.place(kit.lathe(prof, 10), Matrix.Translation(HINGE) @ Matrix.Rotation(math.pi / 2, 4, "Y")), gold("hinge"))
    ball.add("Core", "core", star(), Paint("star", "fff2b8", "ffd860", "ffffff", mottle=0.0, sun=0.0, ao=0.0, smooth=False, grain=0.0))


def second_uv(body) -> None:
    """What each point is made of and each facet's own tone, for the shader (see the module's docstring)."""
    me = body.data
    kinds = [0] * len(me.polygons)
    me.attributes["ball_kind"].data.foreach_get("value", kinds)
    nodes = [0] * len(me.polygons)
    me.attributes["ball_node"].data.foreach_get("value", nodes)
    layer = me.uv_layers.new(name="Kind", do_init=False)
    rng = random.Random(7)
    for p in me.polygons:
        # A cut between two facets (long and thin, or the speck where some meet) has the brightest tone of all.
        round_it = sum((me.vertices[a].co - me.vertices[b].co).length for a, b in p.edge_keys)
        tone = rng.uniform(0.02, 0.65) if p.area > 2.0e-6 and p.area / round_it ** 2 > 0.02 else 1.0
        for li in p.loop_indices:
            # glTF turns v over (1 - v). The lid's is 2 more: the shader finds the ball's middle by it.
            layer.data[li].uv = (kinds[p.index] / 10.0, 1.0 - (tone if kinds[p.index] == 7 else 0.5) - (2.0 if nodes[p.index] == 1 else 0.0))
    me.uv_layers.active_index = 0


def split(body) -> list:
    """One object per node, each turning round its own origin."""
    out = []
    for n, name in enumerate(NODES):
        ob = body.copy()
        ob.data = body.data.copy()
        ob.name = ob.data.name = name
        bpy.context.collection.objects.link(ob)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        which = bm.faces.layers.int["ball_node"]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[which] != n], context="FACES")
        at = HINGE if name == "Top" else (V((0, 0, MID)) if name == "Core" else V())
        bmesh.ops.translate(bm, verts=bm.verts, vec=-at)
        bm.to_mesh(ob.data)
        bm.free()
        for layer in ("ball_node", "ball_kind"):
            ob.data.attributes.remove(ob.data.attributes[layer])
        ob.location = at
        out.append(ob)
    bpy.data.objects.remove(body)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="assets/items")
    parser.add_argument("--blend-dir", required=True)
    parser.add_argument("--size", type=int, default=1024)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    kit.clean_scene()
    ball = Ball()
    shapes(ball)
    body = ball.item.join()
    kit.bake(body, ball.item.paints, "tamer-ball", args.size, args.blend_dir)
    body.data.materials[0].name = "M_Ball"
    second_uv(body)
    parts = split(body)
    bpy.context.view_layer.update()
    for ob in parts:
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        size = [round(v, 4) for v in ob.dimensions]
        print(f"BALL {ob.name}: {tris} triangles, {len(ob.data.materials)} materials, size {size}")
    os.makedirs(args.blend_dir, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(args.blend_dir, "tamer-ball.blend")))
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob in parts)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(args.out, "tamer-ball.glb"), export_format="GLB", use_selection=True, export_yup=True,
        export_apply=True, export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT",
        export_image_format="AUTO", export_vertex_color="NONE", export_animations=False, export_extras=False,
        export_cameras=False, export_lights=False)


main()
