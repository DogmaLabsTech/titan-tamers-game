"""Builds Driplet (the little raindrop, Splashfin's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_driplet.py -- \
      --out assets/titans/driplet.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, its shapes in driplet_shapes.py; the recipe is docs/titan-bar.md.

From the card: a glossy sky-blue raindrop, an egg fullest a little below its middle, up into a broad soft
tip that leans; the water deeper in a soft band round its foot; big shiny brown eyes set wide apart and
a small closed smile; two short teardrop flippers held low; two little feet close together; and a splash
of paler water lying round its head: a low, thick, wavy ring caught in motion, leaning to one side and
running down on the forehead in soft drips, with two broad tongues curling out of it, a drop hanging free
beside each, and foam that fades down into clear water. About 0.77 m tall to the tip (Splashfin, its next
stage, is taller by more than 1.3 times); front faces -Y.

Water must read as water, so nothing here is made of lumps: the body and the splash are smooth fields
(driplet_shapes.py: distances to a raindrop, flippers, feet, a wall of water and its tongues, melted
together), and their skins are laid exactly on them (`skin_of`). A glossy skin shows every wobble.

Moves with weight, sampled on every frame, feet held where they stand. The whole drop squashes and
stretches on one bone (`jelly`, wider as it gets shorter), the point and the splash follow late, and the
splash throws off drops (`fly_drops`): two hang free beside its tongues, four rest hidden inside it. The face acts too (`act_face`): brows,
squeezed eyes and two other mouths wait as specks in the skin and grow out of it when a move needs them.
`idle` (4 s): breathes, looks to one side and to the other, then a happy wobble that tosses up two drops.
`attack` (1.2 s): sinks and gathers, springs up and heaves its splash over the front just as the game's strike lands (0.28 to
0.30 s: the game draws the jet to the other titan itself); its drops fall to the ground before it; lands forward in a squash, and one rebound
carries it back to its place. `hit` (31 frames, 1.03 s): knocked back off its feet, eyes squeezed shut, drops flying off to the ground; shakes itself and hops back.
`walk` (0.73 s): a bouncy waddle leaning into where it goes, rolling over the standing foot, its water streaming behind.
"""

import atexit
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import driplet_shapes as shapes  # noqa: E402
from driplet_shapes import arm_level, drop, ease, flipper_field, lean, melt, skin_at, splash_field, splash_level, tube, wall_at  # noqa: E402

TITAN_ID = "driplet"
WET = 0.13  # how rough its water is, body and splash alike (their surface picture says it to the game)
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.16, 0.05, 0.01), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.03, 0.012, 0.006), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.012, 0.03, 0.09), 0.6, 0.0, 0.0),  # INK, for the eyes' lid lines
    "M_Splash": ((1.0, 1.0, 1.0), WET, 0.0, 0.0),  # its picture is painted by paint_splash
    "M_Face": ((1.0, 1.0, 1.0), 0.6, 0.0, 0.0),  # painted by vertex: the mouths and the squeezed eyes
    "M_Sparkle": ((1.0, 0.56, 0.04), 0.3, 0.0, 0.45),  # deeper than water_kit's: a strong glow washes gold out
    "M_Foam": ((1.0, 1.0, 1.0), 0.25, 0.0, 0.0),  # painted by vertex: the bubbles and the loose drops
}
INK = (0.012, 0.03, 0.09)  # the lines of its face
MOUTH, TONGUE = (0.05, 0.012, 0.05), (0.62, 0.13, 0.17)
# The skin, deeper than the card: the game's light lifts it back to sky blue.
WATER_TOP = Vector((0.015, 0.29, 0.87))
WATER = Vector((0.004, 0.110, 0.66))
WATER_LOW = Vector((0.003, 0.050, 0.42))
BAND = (0.002, 0.034, 0.36)  # the deep band round its foot
TIP = Vector((0.07, 0.50, 0.98))
LIGHT_LINE = (0.10, 0.72, 1.0)  # the light pooled over the band
GLOSS = (0.86, 0.96, 1.0)
WEB = (0.12, 0.62, 1.0)
BLUSH = (0.45, 0.2, 0.72)
EYE_WHITE = (0.9, 0.95, 1.0)
EYE_SIZE = (0.055, 0.062)
EYE_WAY = Vector((0.50, -1.0, 0.05))  # from FACE, the left eye's (+X)
EYE_FAR = 0.265  # how far from FACE the skin is there, a hair over (m): the skin itself is looked up
FACE = Vector((0.0, 0.0, 0.30))
# The splash's paint: the same clear water as the body, paler where it is thin, and foam on its crests alone (more of it looks like icing);
# an icy blue, as the sun turns white to cream.
SPLASH_DEEP = (0.005, 0.135, 0.74)
SPLASH = (0.026, 0.36, 0.92)
SPLASH_PALE = (0.09, 0.52, 0.98)
FOAM = (0.36, 0.80, 1.0)  # aqua, not white: white foam in shade is grey
CREAM = (0.80, 0.91, 0.86)  # and the very edge of the foam, as on the card: a thin broken line, too thin to grey in the shade
SPLASH_GLOW = (0.0, 0.06, 0.16)  # light comes through it: its shade is never grey

ARM = [(0.222, -0.045, 0.300), (0.255, -0.055, 0.250), (0.283, -0.065, 0.205), (0.312, -0.075, 0.135)]  # shoulder, elbow, wrist, tip (+X)
LEG = [(0.088, 0.0, 0.135), (0.092, -0.008, 0.092), (0.094, 0.0, 0.045), (0.094, -0.085, 0.02)]  # hip, knee, ankle, toe
CELL_BODY = 0.0177  # metres between the points of the skin
CELL_SPLASH = 0.0092
TRIS_SPLASH = 7100  # the splash is thinned out to this where it bends least


# ---- 1. the shapes, as fields ----------------------------------------------------------------
def limbs(p: np.ndarray) -> tuple:
    """(the flippers, the feet), both sides at once: the +X side's shapes, mirrored."""
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)
    leg = tube(q, [LEG[0], (0.092, -0.006, 0.09), (0.094, -0.014, 0.05)], [0.052, 0.050, 0.040], steps=8)
    toe = np.linalg.norm((q - np.array([0.095, -0.040, 0.032])) / np.array([0.046, 0.072, 0.038]), axis=1)
    foot = melt(leg, (toe - 1.0) * 0.05, 0.03)
    return flipper_field(p), foot


def body_field(p: np.ndarray) -> np.ndarray:
    arm, foot = limbs(p)
    shoulder = np.linalg.norm(np.stack([np.abs(p[:, 0]) - 0.225, p[:, 1], p[:, 2] - 0.285], axis=1), axis=1)
    d = melt(drop(p), arm, 0.006 + 0.074 * np.exp(-(shoulder / 0.080) ** 2))  # melted at the shoulder, free at the hand
    d = melt(d, foot, 0.02)
    return -melt(-d, p[:, 2], 0.01)  # flat soles, their rim rounded


def round_the_axis(theta: float, out: float, up: float, side: float = 0.0) -> Vector:
    return Vector(shapes.round_the_axis(theta, out, up, side))


def beads() -> list:
    """Where each loose drop rests, deep inside the splash, and its radius."""
    return [(Vector(q[:3]), q[3]) for q in shapes.DROP_HOMES]


def towards(field, p: np.ndarray, rounds: int = 1) -> np.ndarray:
    """The points moved onto the field's surface."""
    h = 4e-4
    for _ in range(rounds):
        d = field(p)
        g = np.stack([field(p + h * e) - field(p - h * e) for e in np.eye(3)], axis=1) / (2 * h)
        step = (d / np.maximum((g * g).sum(axis=1), 0.05))[:, None] * g
        p = p - np.clip(step, -0.01, 0.01)
    return p


def net(field, lo: np.ndarray, hi: tuple, cell: float) -> tuple:
    """Surface nets: (points, four-sided faces, edges, how many edges do not join exactly two faces): one point in
    every cell the surface crosses."""
    n = np.ceil((np.array(hi) - lo) / cell).astype(int) + 1
    grid = np.stack(np.meshgrid(*(np.arange(c) for c in n), indexing="ij"), axis=-1)
    f = field(lo + cell * grid.reshape(-1, 3)).reshape(n)
    corners = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)])
    base = grid[:-1, :-1, :-1].reshape(-1, 3)
    at = [f[tuple((base + c).T)] for c in corners]
    inside = sum((a < 0).astype(int) for a in at)
    crossed = (inside > 0) & (inside < 8)
    cells, at = base[crossed], [a[crossed] for a in at]
    total, count = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for i, a in enumerate(corners):
        for j, b in enumerate(corners):
            if j > i and np.abs(a - b).sum() == 1:
                cut = (at[i] < 0) != (at[j] < 0)
                t = np.where(cut, at[i] / np.where(cut, at[i] - at[j], 1.0), 0.0)
                total += np.where(cut[:, None], a + t[:, None] * (b - a), 0.0)
                count += cut
    p = lo + cell * (cells + total / count[:, None])
    number = np.full(n, -1)
    number[tuple(cells.T)] = np.arange(len(cells))
    faces = []
    for axis in range(3):
        one, u, v = np.eye(3, dtype=int)[axis], np.eye(3, dtype=int)[(axis + 1) % 3], np.eye(3, dtype=int)[(axis + 2) % 3]
        g = grid.reshape(-1, 3)
        g = g[(g[:, axis] < n[axis] - 1) & (g[:, (axis + 1) % 3] > 0) & (g[:, (axis + 2) % 3] > 0)]
        here, there = f[tuple(g.T)] < 0, f[tuple((g + one).T)] < 0
        g, out = g[here != there], here[here != there]
        quad = np.stack([number[tuple(q.T)] for q in (g, g - u, g - u - v, g - v)], axis=1)
        faces.append(np.where(out[:, None], quad, quad[:, ::-1]))
    faces = np.concatenate(faces)
    edges = np.sort(np.concatenate([faces[:, [i, (i + 1) % 4]] for i in range(4)]), axis=1)
    edges, uses = np.unique(edges, axis=0, return_counts=True)
    return p, faces, edges, int((uses != 2).sum() + (faces < 0).sum())


def skin_of(name: str, field, lo: tuple, hi: tuple, cell: float, settle: int = 14) -> bpy.types.Object:
    """A closed, even skin on a field: a net of points `cell` metres apart, spread evenly along the surface and laid
    exactly on it. Where two folds of the surface share a cell the net tears: then it is laid a little finer and a
    little to the side."""
    for i in range(60):
        p, faces, edges, torn = net(field, np.array(lo) - cell * (np.array([0.37, 0.61, 0.23]) * i % 1.0), hi, cell)
        if not torn:
            break
        cell *= 0.9985
    else:
        raise RuntimeError(f"{name}: its skin is not one closed surface ({torn} bad edges at a cell of {cell:.4f} m)")
    print(f"{name}: {len(faces)} faces at a cell of {cell:.5f} m")
    each = np.bincount(edges.ravel(), minlength=len(p))[:, None]
    for _ in range(settle):
        near = np.zeros_like(p)
        np.add.at(near, edges[:, 0], p[edges[:, 1]])
        np.add.at(near, edges[:, 1], p[edges[:, 0]])
        p = towards(field, p + 0.5 * (near / each - p))
    p = towards(field, p, 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(p.tolist(), [], faces.tolist())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE")
    for face in bm.faces:
        face.smooth = True
    bm.to_mesh(me)
    bm.free()
    return k.link(name, me)


def true_normals(me: bpy.types.Mesh, field) -> None:
    """Lights every point as the field itself faces there (over a few millimetres), not as its few triangles do."""
    p = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", p)
    p, h = p.reshape(-1, 3), 5e-3
    g = np.stack([field(p + h * e) - field(p - h * e) for e in np.eye(3)], axis=1)
    me.normals_split_custom_set_from_vertices((g / np.linalg.norm(g, axis=1)[:, None]).tolist())


def smooth_the_hollows(body) -> None:
    """Lights the skin where each eye lies as the plain round drop faces there: with its eyes shut, the light would bend in their hollows
    and draw a pale disc round each. And under the splash's edge as if it turned up to it, like water that climbs a wall: the sun's
    spot then lies lower and smaller, whole, and is not cut by that edge. Everywhere else the mesh keeps its own (a zero says so)."""
    normals = []
    for v in body.data.vertices:
        rel = [(v.co - (FACE + k.mirror(EYE_WAY, s).normalized() * EYE_FAR)).length for s in (1, -1)]
        share = k.smoothstep(2.4, 1.7, min(rel) / max(EYE_SIZE))
        foot = float(wall_at(np.array([math.atan2(v.co.x, -v.co.y)]))[0][1][0])
        climbs = 0.65 * k.smoothstep(foot - 0.085, foot - 0.010, v.co.z) * k.smoothstep(foot + 0.08, foot + 0.04, v.co.z)
        if share <= 0.0 and climbs <= 0.0:
            normals.append((0.0, 0.0, 0.0))
            continue
        h = 5e-3
        way = Vector([one(drop, v.co + h * e) - one(drop, v.co - h * e) for e in (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))]).normalized()
        normals.append(tuple((v.normal.lerp(way, share).normalized() + Vector((0, 0, climbs))).normalized()))
    body.data.normals_split_custom_set_from_vertices(normals)


def body_blobs() -> list:
    """Rough blobs that say which part a point of the skin belongs to (the part map)."""
    blobs = k.labelled("Body", [((0, 0, 0.27), (0.26, 0.245, 0.215)), ((0, 0, 0.42), (0.2, 0.19, 0.12))])
    blobs += k.labelled("Point", [((0.004, 0.004, 0.56), (0.11, 0.105, 0.06)), ((0.02, 0.02, 0.65), (0.065, 0.06, 0.06)), ((0.04, 0.038, 0.74), (0.03, 0.03, 0.04))])
    for s in (1, -1):
        blobs += k.labelled(f"{k.side(s)} arm", k.chain(k.mirror((0.235, -0.045, 0.30), s), k.mirror((0.300, -0.070, 0.175), s), 0.030, 0.052, 3), "Arms")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(k.mirror((0.095, -0.037, 0.034), s)), (0.048, 0.072, 0.040))], "Feet")
    return blobs


def round_the_tip(body) -> None:
    """The net is too wide for the point's little round end, which it cuts off flat: there it is split finer, twice at
    the very end, and laid on the field again."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for above in (0.705, 0.748):
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if min(v.co.z for v in e.verts) > above], cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        near = [v for v in bm.verts if v.co.z > above - 0.01]
        for _ in range(8):
            bmesh.ops.smooth_vert(bm, verts=near, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            for v, at in zip(near, towards(drop, np.array([tuple(v.co) for v in near]), 4)):
                v.co = at
    for face in bm.faces:
        face.smooth = True
    bm.to_mesh(body.data)
    bm.free()


def build_body() -> bpy.types.Object:
    body = skin_of("Driplet", body_field, (-0.37, -0.29, -0.03), (0.37, 0.28, 0.81), CELL_BODY)
    for v in body.data.vertices:
        v.co.z = max(0.0, v.co.z)
    round_the_tip(body)
    k.label_soft(body, body_blobs())
    return body


# ---- 2. paint --------------------------------------------------------------------------------
def one(field, co: Vector) -> float:
    return float(field(np.array([tuple(co)]))[0])


def base_colour(co: Vector, n: Vector) -> tuple:
    """One clean fall of colour, as on the card: light at the top of the drop, deep at its foot and under the splash."""
    c = WATER_LOW.lerp(WATER, k.smoothstep(0.04, 0.26, co.z)).lerp(WATER_TOP, k.smoothstep(0.27, 0.47, co.z) * 0.9)  # its middle dark and full of colour: the game's inner light shows on that, at noon too
    c = c.lerp(WATER_LOW, 0.55 * k.smoothstep(0.60, 0.51, co.z) * k.smoothstep(0.45, 0.50, co.z))  # deep where the point stands in the splash
    c = c.lerp(TIP, 0.8 * k.smoothstep(0.62, 0.765, co.z))  # and light runs up it to its end
    if co.z > 0.1:
        c = c.lerp(TIP, 0.55 * k.smoothstep(0.02, 0.10, one(drop, co)))  # the flippers are thin: light comes through their ends
    foot = float(wall_at(np.array([math.atan2(co.x, -co.y)]))[0][1][0])
    under = k.smoothstep(foot - 0.062, foot - 0.02, co.z) * k.smoothstep(foot + 0.13, foot + 0.05, co.z)
    return tuple(c.lerp(WATER_LOW, 0.62 * under))  # the splash's own soft shade on the skin


def masks(co: Vector, n: Vector) -> tuple:
    """(the drop itself, not its limbs; where the water's web shows: low, at the sides and the back; not used)."""
    on_drop = k.smoothstep(0.052, 0.002, one(drop, co))  # wider than two of the skin's cells: a narrower edge shows as a jagged dark patch behind the flipper
    face = k.smoothstep(-0.02, -0.10, co.y) * k.smoothstep(0.25, 0.19, abs(co.x)) * k.smoothstep(0.11, 0.17, co.z)
    return (on_drop, on_drop * (1.0 - face) * k.smoothstep(0.44, 0.3, co.z), 0.0)


BUBBLES = [(-58, 0.20, 0.0135), (-66, 0.235, 0.008), (-49, 0.165, 0.0065), (52, 0.175, 0.0115), (62, 0.21, 0.007), (112, 0.22, 0.015), (124, 0.26, 0.009),
           (103, 0.275, 0.006), (-118, 0.19, 0.0125), (-128, 0.235, 0.0075), (168, 0.17, 0.014), (-176, 0.215, 0.009), (158, 0.235, 0.006),
           (-12, 0.128, 0.0095), (4, 0.15, 0.006), (20, 0.122, 0.007), (88, 0.335, 0.0085), (99, 0.365, 0.005), (-92, 0.33, 0.0075),
           (-137, 0.35, 0.0095), (-150, 0.385, 0.0055), (150, 0.33, 0.0065),
           (-66, 0.590, 0.0060), (-82, 0.630, 0.0040), (24, 0.585, 0.0055), (97, 0.600, 0.0070), (112, 0.640, 0.0042), (166, 0.590, 0.0075), (-158, 0.625, 0.0050), (178, 0.655, 0.0038)]  # degrees round, height, radius (m)


def shade(sh: k.Shader) -> None:
    glow = hasattr(sh, "glow")  # only the glow's own bake paints light of its own (k.bake_glow)
    on_drop = sh.masks[0]
    sh.clear(1.0, amount=0.50)  # water: the game looks into it and lays its own wet shine on it. Not more: its net of moving lines would look like cracks across the face
    sh.rough(1.0, WET)  # both one even value all over: the splash wears this picture too (light_the_splash)

    # Deeper water low down, as on the card: one broad soft band round its foot, a little aslant as if it still moved, and light
    # resting on it, softer still. No hard edge anywhere: a crisp one looks like a ring painted on.
    wave = sh.math("MULTIPLY", sh.math("SINE", sh.math("ADD", sh.math("MULTIPLY", sh.comp(0), 17.0), sh.math("MULTIPLY", sh.comp(1), 11.0))), 0.010)
    level = sh.math("SUBTRACT", sh.math("ADD", sh.comp(2), wave), sh.math("MULTIPLY", sh.comp(0), 0.09))
    band = sh.math("MULTIPLY", sh.ramp(level, 0.235, 0.155), on_drop)
    line = sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(level, 0.185, 0.240), sh.ramp(level, 0.345, 0.240)), on_drop)
    sh.tint(band, BAND, 0.78)
    sh.tint(line, LIGHT_LINE, 0.52)

    # The web of light the sun draws through water, in a few slow broad lines, off the face (the game moves finer ones inside it).
    warp = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    warp.inputs["Detail"].default_value = 1.0
    sh.link(sh.scaled_pos(1 / 0.17), warp.inputs["Vector"])
    bent = sh.node("ShaderNodeVectorMath", operation="ADD")
    sh.link(sh.scaled_pos(1 / 0.135), bent.inputs[0])
    sh.link(warp.outputs["Color"], bent.inputs[1])
    web = sh.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="SMOOTH_F1")
    web.inputs["Smoothness"].default_value = 0.35
    sh.link(bent.outputs[0], web.inputs["Vector"])
    lines = sh.math("MULTIPLY", sh.ramp(web.outputs["Distance"], 0.25, 0.88), sh.masks[1])
    sh.tint(lines, WEB, 0.24)

    # Light that came in at the top gathers low on every side but the face: it glows there, as in any drop of water.
    for at, way, half in (((0.0, 0.24, 0.190), (0.0, 1.0, -0.2), (0.150, 0.050)), ((0.235, 0.05, 0.180), (1.0, 0.2, -0.2), (0.085, 0.040)), ((-0.235, 0.05, 0.180), (-1.0, 0.2, -0.2), (0.085, 0.040))):
        pool = sh.math("MULTIPLY", sh.oval(at, way, half, soft=1.0, bend=0.25), on_drop)
        sh.tint(pool, LIGHT_LINE, 0.5)
        if glow:
            sh.add_glow(pool, (0.002, 0.03, 0.055))

    # Little bubbles hanging in it: a thin bright ring, light at its foot, a glint at its top.
    for deg, z, r in BUBBLES:
        theta = math.radians(deg)
        at = round_the_axis(theta, float(skin_at(np.array([theta]), np.array([z]))[0]), z) + Vector((*(float(c) for c in lean(np.array(z))), 0.0))
        way = round_the_axis(theta, 1.0, 0.0)
        ring = sh.math("SUBTRACT", sh.oval(at, way, (r, r), soft=0.25), sh.oval(at, way, (r * 0.8, r * 0.8), soft=0.3))
        sh.tint(sh.oval(at, way, (r, r), soft=0.2), WEB, 0.22)
        sh.tint(ring, GLOSS, 0.5)
        sh.tint(sh.oval(at + Vector((0, 0, 0.42 * r)) - round_the_axis(theta, 0.0, 0.0, 0.3 * r), way, (r * 0.28, r * 0.24), soft=0.4), GLOSS, 0.9)

    for s in (1, -1):
        way = k.mirror(EYE_WAY, s).normalized()
        sh.tint(sh.oval(FACE + way * EYE_FAR, way, (EYE_SIZE[0] * 1.34, EYE_SIZE[1] * 1.3), soft=0.45), WATER_LOW, 0.14)  # each eye sits in a soft shade: a faint one, it stays when the eyes shut
        sh.tint(sh.oval((0.168 * s, -0.2, 0.232), (0.7 * s, -1.0, 0.0), (0.034, 0.021), soft=0.5), BLUSH, 0.62)  # cheeks
    way = round_the_axis(0.45, 1.0, 0.35)
    at = round_the_axis(0.45, float(skin_at(np.array([0.45]), np.array([0.645]))[0]), 0.645) + Vector((*(float(c) for c in lean(np.array(0.645))), 0.0))
    for half in ((0.0040, 0.0220), (0.0150, 0.0040)):  # the card's little star on the point; the game draws the wet shine itself
        mark = sh.oval(at, way, half, soft=0.42)
        sh.tint(mark, GLOSS, 0.8)
        if glow:
            sh.add_glow(mark, (0.12, 0.17, 0.21))
    if glow:  # the light it holds: soft in the day, there when the sun is gone
        sh.add_glow(line, (0.003, 0.060, 0.10))


# ---- 3. hard parts ---------------------------------------------------------------------------
def light_the_splash(body, mats: dict) -> None:
    """The game looks into the splash as into the drop: both wear the body's surface picture. That is one even value, clear wet
    water (shade), so it is filled out over the gaps between the body's islands too: then the splash's own UVs may fall anywhere."""
    surface = next(n.image for n in body.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and n.image.name.endswith("-surface"))
    dots = np.empty(len(surface.pixels), dtype=np.float32)
    surface.pixels.foreach_get(dots)
    dots = dots.reshape(-1, 4)
    dots[:] = dots[np.argmin(dots[:, 0])]
    surface.pixels.foreach_set(dots.ravel())
    surface.save()
    tree = mats["M_Splash"].node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    tex, channels = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeSeparateColor")
    tex.image = surface
    tree.links.new(tex.outputs["Color"], channels.inputs[0])
    tree.links.new(channels.outputs["Green"], bsdf.inputs["Roughness"])
    tree.links.new(channels.outputs["Blue"], bsdf.inputs["Metallic"])


def on_face(bvh, a: float, b: float) -> tuple:
    """Where a line from FACE meets the skin, a across (to its own left) and b up for every 1 forward: (point, normal)."""
    return k.surface(bvh, FACE, Vector((a, -1.0, b)))


def build_face(body, mats: dict) -> tuple:
    """(its face's parts by the bone each rides, where each bone sits and which way it faces). Big shiny brown eyes set wide apart
    and a small closed smile; and what it changes them for in a move, kept SUNK under the skin until then (act_face):
    eyes squeezed shut, brows, a wide open mouth and a sad one."""
    bvh = k.body_bvh(body)
    parts, seats = {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        parts[f"eye.{side_}"] = k.cartoon_eye(bvh, FACE, way, mats, s, size=EYE_SIZE, bulge=0.2, lid_width=0.006, white=EYE_WHITE, iris_share=(0.86, 0.92), look=(-0.06, 0.05))
        seats[f"eye.{side_}"] = k.surface(bvh, FACE, way)
        for ob in parts[f"eye.{side_}"]:  # a hair (1.2 mm) out: flush with the skin, its rim and the skin could flicker
            for v in ob.data.vertices:
                v.co += seats[f"eye.{side_}"][1] * 0.0012
        for v in parts[f"eye.{side_}"][-1].data.vertices:  # its lid line 1 mm more, or its thin inner end lies in one plane with the rim of the same colour
            v.co += seats[f"eye.{side_}"][1] * 0.0010
        # squeezed shut: one stroke bent like an arrowhead, its point towards the nose
        a0, b0 = s * EYE_WAY.x, EYE_WAY.z - 0.01
        path = []
        for i in range(15):
            t = i / 7 - 1.0  # -1 its lower end, 0 its point, 1 its upper end
            path.append((a0 + s * 0.245 * (math.sqrt(t * t + 0.02) - 0.5), b0 + 0.187 * t))  # built as big as it shows: a part blown up by its bone lifts its ends off the round skin
        line = [q + n * 0.0015 for q, n in (on_face(bvh, *q) for q in path)]
        parts[f"shut.{side_}"] = [inked(f"Shut{side_}", k.tube(line, [0.0125 * (1 - (i / 7 - 1) ** 4 * 0.75) for i in range(15)], 6), INK, mats, f"{k.side(s)} eye", "Eyes")]
        seats[f"shut.{side_}"] = on_face(bvh, a0, b0)
        # a brow over the eye, low and thick at its inner end
        brow = [q + n * 0.0015 for q, n in (on_face(bvh, a0 + s * (-0.17 + 0.34 * i / 12), EYE_WAY.z + 0.385 + 0.035 * math.sin(math.pi * i / 12)) for i in range(13))]
        parts[f"brow.{side_}"] = [inked(f"Brow{side_}", k.tube(brow, [0.0088 * (1 - 0.55 * i / 12) * max(0.2, math.sin(math.pi * (i + 0.6) / 13.2)) ** 0.4 for i in range(13)], 6), INK, mats, f"{k.side(s)} eye", "Eyes")]
        seats[f"brow.{side_}"] = on_face(bvh, a0, EYE_WAY.z + 0.385)
    angles = [math.radians(-68 + i * 136 / 24) for i in range(25)]
    smile = [Vector((0.165 * math.sin(a), -1, -0.135 - 0.14 * math.cos(a))) for a in angles]
    radii = [0.0066 * max(0.012, math.sin(math.pi * i / 24)) ** 0.55 for i in range(25)]  # tapering to its ends
    parts["smile"] = [inked("Smile", k.tube(k.curve_on(bvh, FACE, smile, lift=0.0002), radii, 8), INK, mats, "Mouth")]
    seats["smile"] = on_face(bvh, 0.0, -0.24)
    line = [q + n * 0.0015 for q, n in (on_face(bvh, 0.0190 * i, -0.195 - 0.140 * (i / 10) ** 2 + 0.005 * math.sin(math.pi * i / 5)) for i in range(-10, 11))]
    parts["ouch"] = [inked("Ouch", k.tube(line, [0.0105 * (1 - (i / 10) ** 4 * 0.75) for i in range(-10, 11)], 6), INK, mats, "Mouth")]  # one plain bow, a hair uneven, its ends down: a thick wavy one looks like a moustache
    seats["ouch"] = on_face(bvh, 0.0, -0.235)
    parts["shout"] = [open_mouth(bvh, mats)]
    seats["shout"] = on_face(bvh, 0.0, -0.235)
    for bone in (b for b in parts if b.split(".")[0] in WAITING):
        for ob in parts[bone]:
            for v in ob.data.vertices:
                v.co -= seats[bone][1] * SUNK
    return parts, seats


def inked(name: str, bm, colour, mats: dict, label: str, group: str = ""):
    return k.part(name, bm, mats["M_Face"], smooth=True, label=label, group=group, colours={v: colour for v in bm.verts})


def open_mouth(bvh, mats: dict):
    """A happy open mouth laid on the skin: flat on top, round below, dark inside with a tongue, a dark line round it."""
    segs, colours = 26, {}
    bm = bmesh.new()

    def spot(t: float, r: float, lift: float) -> Vector:
        x, y = math.cos(t), math.sin(t)
        q, n = on_face(bvh, 0.209 * r * x, -0.220 + r * (0.061 * y if y > 0 else 0.218 * y))
        return q + n * lift

    def ring(r: float, lift: float, colour) -> list:
        out = []
        for i in range(segs):
            t = math.tau * i / segs
            v = bm.verts.new(spot(t, r, lift))
            tongue = colour is None and r * math.sin(t) < -0.42 + 0.2 * (r * math.cos(t)) ** 2
            colours[v] = colour or (TONGUE if tongue else MOUTH)
            out.append(v)
        return out

    rows = [ring(0.3, 0.0032, None), ring(0.55, 0.0033, None), ring(0.86, 0.0034, None), ring(0.90, 0.0042, INK), ring(1.0, 0.0038, INK), ring(1.03, -0.006, INK)]
    front, back = bm.verts.new(spot(0.0, 0.0, 0.0032)), bm.verts.new(spot(0.0, 0.0, -0.016))
    colours[front], colours[back] = MOUTH, INK
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((front, rows[0][i], rows[0][j]))
        bm.faces.new((back, rows[-1][j], rows[-1][i]))
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[i], b[i], b[j], a[j]))
    return k.part("Shout", bm, mats["M_Face"], smooth=True, label="Mouth", colours=colours)


def scatter(cell: np.ndarray, salt: float) -> np.ndarray:
    """A steady random number, 0 to 1, for each whole-numbered cell."""
    return np.modf(np.abs(np.sin(cell @ np.array([127.1, 311.7, 74.7]) + salt) * 43758.5453))[0]


def cloudy(q: np.ndarray, salt: float = 0.0) -> np.ndarray:
    """Soft noise, 0 to 1, in three sizes."""
    total = np.zeros(len(q))
    for i, share in enumerate((0.57, 0.29, 0.14)):
        x = q * 2.0 ** i + 11.3 * i
        base = np.floor(x)
        f = x - base
        f = f * f * (3 - 2 * f)
        for corner in np.ndindex(2, 2, 2):
            c = np.array(corner)
            total += share * scatter(base + c, salt) * np.prod(np.where(c == 1, f, 1 - f), axis=1)
    return total


def specks(p: np.ndarray, size: float, keep: float, salt: float) -> np.ndarray:
    """Little round bubbles, one in some of the cells `size` metres wide (the share `keep`), 1 inside each."""
    base = np.floor(p / size)
    out = np.zeros(len(p))
    for corner in np.ndindex(3, 3, 3):
        cell = base + np.array(corner) - 1
        at = (cell + 0.2 + 0.6 * np.stack([scatter(cell, salt + j) for j in (1.0, 2.0, 3.0)], axis=1)) * size
        r = size * (0.10 + 0.17 * scatter(cell, salt + 4.0))
        here = scatter(cell, salt + 5.0) < keep
        out = np.maximum(out, np.where(here, ease(1.15, 0.85, np.linalg.norm(p - at, axis=1) / r), 0.0))
    return out


def splash_paint(p: np.ndarray) -> np.ndarray:
    """The splash's colour (linear) at points on it: clear and deep at its foot, paler as it thins, a broken line of foam along
    its crest with bubbles under it, a bright edge where it lies on the skin."""
    theta, u = splash_level(p)
    rho = np.hypot(p[:, 0], p[:, 1])
    foot, _, lip = wall_at(theta)
    t = np.clip(u, 0.0, 1.0)
    outside = ease(-0.004, 0.004, rho - (foot[0] + t * (lip[0] - foot[0])))
    slow, fine = cloudy(p * 11.0), cloudy(p * 30.0, 5.0)
    off = drop(p)

    def mix(c: np.ndarray, to: tuple, much: np.ndarray) -> np.ndarray:
        return c + (np.array(to) - c) * np.clip(much, 0.0, 1.0)[:, None]

    c = np.tile(np.array(SPLASH_DEEP), (len(p), 1))
    c = mix(c, SPLASH, ease(-0.05, 0.5, u + 0.35 * (slow - 0.5)))
    c = mix(c, SPLASH_PALE, 0.7 * ease(0.62, 1.05, u + 0.25 * (slow - 0.5)))
    web = ease(0.055, 0.015, np.abs(cloudy(p * np.array([15.0, 15.0, 11.0]), 9.0) - 0.5))  # lines of light in the water
    c = mix(c, SPLASH_PALE, 0.55 * web * ease(1.0, 0.6, u) * ease(-0.3, 0.1, u))
    c = mix(c, SPLASH_DEEP, 0.75 * (1 - outside) * ease(0.055, 0.012, off))  # deep down in the hollow round the point
    c = mix(c, SPLASH_PALE, 0.85 * ease(0.0075, 0.0025, off) * ease(0.3, 0.1, u) * outside)  # its edge on the skin
    arm, up, side = arm_level(p)
    c = mix(c, SPLASH, 0.75 * arm * ease(0.55, 0.0, up) * ease(1.0, 0.5, side) * ease(0.5, 0.9, u))  # clear water runs up out of the roll into each arm
    # The foam goes along the roll's crest, and where an arm stands on it, up the arm's two edges and out at its end: never across its foot, that would cut it off.
    broken = 0.36 * (slow - 0.5) + 0.14 * (fine - 0.5)
    roll = ease(0.90, 1.10, u + broken) * (1 - arm * ease(1.05, 0.70, side))
    edge = arm * ease(0.80, 1.0, side + 0.5 * broken) * ease(0.9, 1.1, u) * ease(0.85, 0.30, up + broken)
    end = arm * ease(0.80, 1.0, up + 0.5 * broken)
    crest = np.maximum(np.maximum(roll, 0.65 * edge), 0.45 * end) * (0.45 + 0.55 * np.maximum(outside, ease(0.0, 0.25, up)))  # inside the hollow, in the shade, foam would be grey: less of it there
    c = mix(c, FOAM, 0.85 * crest)
    c = mix(c, CREAM, (0.25 + 0.70 * outside) * (1 - arm) * ease(0.45, 0.85, roll) * ease(1.24, 1.10, u + 0.5 * broken) + 0.30 * outside * ease(0.5, 0.9, edge))
    c = mix(c, CREAM, 0.85 * specks(p, 0.022, 0.60, 1.0) * ease(0.15, 0.5, u) * outside)  # the card's white bubbles, more of them the nearer the crest
    c = mix(c, CREAM, 0.75 * specks(p, 0.0125, 0.62, 2.0) * ease(0.35, 0.75, u + 0.3 * (slow - 0.5)) * outside)
    for deg, at, long_, wide in ((-27, 0.50, 0.22, 0.045), (62, 0.52, 0.20, 0.040), (-100, 0.45, 0.20, 0.045), (165, 0.46, 0.2, 0.045)):  # glints
        d = np.hypot(((theta - math.radians(deg) + math.pi) % math.tau - math.pi + 0.22 * (u - at)) / wide, (u - at) / long_)
        c = mix(c, (0.50, 0.88, 1.0), 0.85 * ease(1.0, 0.72, d) * outside)
    return c


def paint_splash(ob: bpy.types.Object, mats: dict, blend_dir: str, size: int) -> None:
    """Gives the splash a picture of its own (`driplet-splash`): each of its pixels asks splash_paint for its colour at its place
    in space, so the foam's edge stays crisp and no seam shows, however few triangles lie under it."""
    bpy.context.view_layer.update()  # parts have been made and removed: the kit walks the layer's objects
    k.uv_unwrap(ob)
    me = ob.data
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    co, uv = co.reshape(-1, 3), uv.reshape(-1, 2) * size - 0.5
    place, full = np.zeros((size, size, 3)), np.zeros((size, size), dtype=bool)
    for tri in me.loop_triangles:
        a, b, c = uv[list(tri.loops)]
        lo = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1, 0)
        hi = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 2, size)
        x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9:
            continue
        v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / area
        z = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
        inside = (v > -0.02) & (z > -0.02) & (v + z < 1.02)
        p0, p1, p2 = co[list(tri.vertices)]
        place[y[inside], x[inside]] = (p0 + v[..., None] * (p1 - p0) + z[..., None] * (p2 - p0))[inside]
        full[y[inside], x[inside]] = True
    picture = np.zeros((size, size, 3))
    picture[full] = splash_paint(towards(splash_field, place[full]))
    for _ in range(10):  # its colours run on past every island's edge
        total, count = np.zeros_like(picture), np.zeros((size, size))
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            there = np.roll(full, step, axis)
            total += np.roll(picture, step, axis) * there[..., None]
            count += there
        new = ~full & (count > 0)
        picture[new] = total[new] / count[new][:, None]
        full |= new
    picture[~full] = SPLASH
    srgb = np.where(picture <= 0.0031308, picture * 12.92, 1.055 * np.maximum(picture, 1e-6) ** (1 / 2.4) - 0.055)
    img = bpy.data.images.new(f"{TITAN_ID}-splash", size, size, alpha=False)
    img.pixels.foreach_set(np.concatenate([srgb, np.ones((size, size, 1))], axis=2).astype(np.float32).ravel())
    img.filepath_raw = os.path.join(os.path.abspath(blend_dir), img.name + ".png")
    img.file_format = "PNG"
    os.makedirs(blend_dir, exist_ok=True)
    img.save()
    tree = mats["M_Splash"].node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = (*SPLASH_GLOW, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.0


def build_splash(mats: dict, blend_dir: str, size: int) -> tuple:
    """(the splash, its loose drops). The splash is one closed skin with a picture of its own, small bubbles and gold sparkles half sunk in it."""
    m = {"label": "Splash crown", "smooth": True}
    ob = skin_of("SplashSkin", splash_field, (-0.38, -0.33, 0.34), (0.38, 0.33, 0.79), CELL_SPLASH, settle=6)
    k.decimate(ob, TRIS_SPLASH)
    bvh = k.body_bvh(ob)

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bpy.data.objects.remove(ob)
    parts = [k.part("Splash", bm, mats["M_Splash"], colours={v: (1.0, 1.0, 1.0) for v in bm.verts}, **m)]
    paint_splash(parts[0], mats, blend_dir, size)
    true_normals(parts[0].data, splash_field)

    def on_wall(deg: float, u: float) -> tuple:
        """Where a line from outside, at a height up the wall, first meets it: (point, normal)."""
        theta = math.radians(deg)
        (_, low), _, (_, high) = wall_at(np.array([theta]))
        start = round_the_axis(theta, 0.5, float(low[0]) + u * float(high[0] - low[0]))
        hit, nrm, _, _ = bvh.ray_cast(start, -round_the_axis(theta, 1.0, 0.0))
        return hit, nrm

    for i in range(16):  # bubbles, more of them towards the crest
        at, nrm = on_wall(360 * ((i * 0.618034) % 1.0), 0.1 + 0.75 * ((i * 0.754878) % 1.0) ** 0.8)
        r = 0.0024 + 0.0036 * ((i * 0.41) % 1.0) ** 2
        bm = k.ellipsoid(at - nrm * r * 0.3, Vector((r, r, r)), (8, 5))
        parts.append(k.part(f"SplashBubble{i}", bm, mats["M_Foam"], colours={v: FOAM for v in bm.verts}, **m))
    for j, (deg, u, wide) in enumerate([(19, 0.42, 0.032), (-53, 0.52, 0.021), (147, 0.45, 0.024), (-117, 0.5, 0.018)]):
        at, nrm = on_wall(deg, u)
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        across = up.cross(nrm)
        star = bmesh.new()
        rim = []
        for i in range(8):  # its points lie along the wall, however it bends
            a, r = math.pi * i / 4, wide * (0.27 if i % 2 else 1.0)
            spot = at + across * (0.8 * r * math.cos(a)) + up * (r * math.sin(a))
            hit, hn, _, _ = bvh.find_nearest(spot)
            rim.append(star.verts.new(hit + hn * 0.0012))
        front, back = star.verts.new(at + nrm * wide * 0.2), star.verts.new(at - nrm * wide * 0.55)
        for i in range(8):
            star.faces.new((front, rim[i - 1], rim[i]))
            star.faces.new((back, rim[i], rim[i - 1]))
        parts.append(k.part(f"SplashSparkle{j}", star, mats["M_Sparkle"], **m))

    drops = []
    for i, (at, r) in enumerate(beads()):
        bm = k.ellipsoid(at, Vector((1, 1, 1)) * r, (10, 7))
        for v in bm.verts:  # a drop: its tail, which points up at rest and behind it in flight, runs to a soft point
            t = k.smoothstep(-0.1, 1.0, (v.co.z - at.z) / r)
            v.co = Vector((at.x + (v.co.x - at.x) * (1 - 0.6 * t), at.y + (v.co.y - at.y) * (1 - 0.6 * t), v.co.z + 0.55 * r * t))
        colours = {v: tuple(Vector(SPLASH).lerp(Vector(FOAM), 0.45 * k.smoothstep(-0.2, 0.9, (v.co.z - at.z) / r))) for v in bm.verts}
        drops.append(k.part(f"Drop{i}", bm, mats["M_Foam"], colours=colours, smooth=True, label="Splash drops"))
    return parts, drops


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0, 0.12), (0, 0, 0.2), (0, 0, 0.32), (0, 0, 0.44), (0, 0, 0.52), (0.013, 0.012, 0.62)]
GROUND = 0.04
FLOOR = 0.02
SIDES = {"F": 0.0, "L": 90.0, "B": 180.0, "R": -90.0}  # the splash's four bones, degrees round


SUNK = 0.090  # the parts of the face that wait their turn are built this deep under the skin (m), so the model at rest shows its smile
WAITING = ("shut", "brow", "shout", "ouch")  # those; every move holds them up at their place, and only their size changes (act_face)
UNDER = 0.001  # a part of the face grows out of a point this far under the skin (m): put away, it is a speck in there


def bones(seats: dict) -> tuple:
    """(the bones, the legs' names). seats: build_face's, a bone each, standing up along the skin."""
    extra = [("tip", SPINE[-1], (0.05, 0.046, 0.78), "head")]
    for name, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        at = at - nrm * (UNDER + (SUNK if name.split(".")[0] in WAITING else 0.0))
        extra.append((name, tuple(at), tuple(at + up * 0.03), "spine"))
    for name, deg in SIDES.items():
        theta = np.array([math.radians(deg)])
        foot, _, lip = wall_at(theta)
        extra.append((f"splash.{name}", tuple(round_the_axis(theta[0], foot[0][0], foot[1][0])), tuple(round_the_axis(theta[0], lip[0][0], lip[1][0])), "head"))
    for name, which in shapes.TONGUES.items():
        line = shapes.tongue_line(which)
        extra.append((name, tuple(line[1]), tuple(line[-1]), f"splash.{name[-1]}"))
    for i, (at, _) in enumerate(beads()):
        extra.append((f"drop.{i}", tuple(at), tuple(at + Vector((0, 0, 0.03))), "root"))
    specs, legs = k.biped_bones(SPINE, ARM, LEG, extra=extra)
    specs = [(n, a, b, "jelly") if n == "spine" else (n, a, b, p) for n, a, b, p in specs]
    at = next(i for i, spec in enumerate(specs) if spec[0] == "spine")
    specs.insert(at, ("jelly", (0, 0, 0.065), (0, 0, 0.165), "hips"))  # the whole drop squashes on it; the legs do not
    return specs, legs


def splash_weights(co) -> dict:
    """The splash rides the head at its foot and, higher up, the two of its four bones it stands between."""
    theta, u = (float(c[0]) for c in splash_level(np.array([tuple(co)])))
    loose = k.smoothstep(0.05, 1.1, u)
    out = {"head": 1.0 - loose}
    for name, deg in SIDES.items():
        d = abs((theta - math.radians(deg) + math.pi) % math.tau - math.pi)
        if d < math.pi / 2:
            out[f"splash.{name}"] = loose * math.cos(d) ** 2
    for name, which in shapes.TONGUES.items():  # the end of a big tongue rides its own bone, more and more towards its end
        line, p = shapes.tongue_line(which), np.array(tuple(co))
        near = min(float(np.linalg.norm(p - (a + (b - a) * min(1.0, max(0.0, float((p - a) @ (b - a) / ((b - a) @ (b - a)))))))) for a, b in zip(line, line[1:]))
        much = 0.95 * k.smoothstep(line[1][2] - 0.01, line[3][2], p[2]) * k.smoothstep(0.085, 0.05, near)
        out = {b: x * (1.0 - much) for b, x in out.items()}
        out[name] = much
    return {b: x for b, x in out.items() if x > 0.004}


def free_the_belly(body) -> None:
    """The heat weights let the legs and the flippers drag the round drop's own skin about, which folds it: that skin
    goes back to the drop, all but the seam."""
    groups = body.vertex_groups
    names = {g.index: g.name for g in groups}
    p = np.array([tuple(v.co) for v in body.data.vertices])
    on_drop = ease(0.020, 0.003, drop(p))
    for v, share in zip(body.data.vertices, on_drop):
        for group, weight in [(g.group, g.weight) for g in v.groups]:  # copied: add() moves them in memory
            name = names[group]
            limb = name.split(".")[0]
            if limb in ("thigh", "shin", "foot", "upperarm", "forearm", "hand") and share > 0.0:
                much = share * (1.0 if limb in ("thigh", "shin", "foot") else 0.75) * weight
                left = weight - much
                groups[group].add([v.index], left, "REPLACE")
                groups["jelly" if limb in ("thigh", "shin", "foot") else "spine"].add([v.index], much, "ADD")


def steady_the_brow(body, face: dict, seats: dict) -> None:
    """The skin under the brows rides the drop alone, not a little of the head too, more at their inner ends than at their
    outer: a stiff brow cannot follow that, and would stand off the skin when the drop twists."""
    brows = np.array([tuple(v.co + seats[b][1] * SUNK) for b in face if b.startswith("brow") for ob in face[b] for v in ob.data.vertices])
    groups = {g.name: g for g in body.vertex_groups}
    for v in body.data.vertices:
        much = 1.0 - k.smoothstep(0.025, 0.075, math.sqrt(((brows - np.array(tuple(v.co))) ** 2).sum(axis=1).min()))
        for group, there in [(g.group, g.weight) for g in v.groups]:
            if much > 0.0 and group == groups["head"].index:
                moved = there * much
                groups["head"].add([v.index], there - moved, "REPLACE")
                groups["spine"].add([v.index], moved, "ADD")


def ride_splash(parts: list) -> None:
    for ob in parts:
        if ob.name.startswith("Splash") and ob.name != "Splash":  # a bubble or a sparkle never bends
            middle = sum((v.co for v in ob.data.vertices), Vector()) / len(ob.data.vertices)
            k.ride(ob, splash_weights(middle))
            continue
        groups = {}
        for v in ob.data.vertices:
            for bone, x in splash_weights(v.co).items():
                if bone not in groups:
                    groups[bone] = ob.vertex_groups.new(name=bone)
                groups[bone].add([v.index], x, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
def full(share: float) -> dict:
    """How big the splash is, a share of its rest: less when its water has just left it."""
    return {f"splash.{n}": share for n in SIDES}


def splash_pose(open_: float, side: float = 0.0, front: float = 0.0) -> dict:
    """The splash's four bones: spread open by `open_` degrees, swung `side` to its own left and `front` forward."""
    return {"splash.L": (0.6 * front, open_ + side, 0), "splash.R": (0.6 * front, -open_ + side, 0), "splash.F": (open_ + front, side, 0), "splash.B": (-open_ + front, side, 0)}


IDLE_FRAMES = 120


def swell(t: float, a: float, b: float, c: float, d: float) -> float:
    """0, up to 1 from a to b, held, and back to 0 from c to d."""
    return k.smoothstep(a, b, t) * k.smoothstep(d, c, t)


def idle_pose(t: float) -> tuple:
    """Two slow breaths of a jelly, a good look to one side and to the other, then a happy wobble with its flippers out
    that shakes two drops loose; the point and the splash follow late."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    look = 1.0 * swell(t, 0.03, 0.14, 0.26, 0.38) - 0.85 * swell(t, 0.36, 0.48, 0.58, 0.70)  # to one side, holds, to the other
    u = min(1.0, max(0.0, (t - 0.66) / 0.34))
    joy = math.sin(6 * math.pi * u) * (1 - u ** 2) ** 1.2 * min(1.0, 6 * u)  # then a happy wobble
    late = math.sin(6 * math.pi * u - 1.1) * (1 - u ** 2) ** 1.2 * min(1.0, 3 * u) if 0 < u < 1 else 0.0
    flap = 44 * math.sin(math.pi * u) * (0.6 + 0.4 * math.sin(6 * math.pi * u))
    rot = {
        "spine": (1.8 * math.sin(b + 0.5) + 3.0 * abs(look), 2.2 * math.sin(wv) + 5.0 * look, 14.0 * look),
        "chest": (-1.8 * math.sin(b + 1.0), -2.4 * math.sin(wv - 0.5) + 3.0 * look, 8.0 * look),
        "head": (1.6 * math.sin(b - 0.8), 2.6 * math.sin(wv - 0.9), 0),
        "tip": (4.0 * math.sin(b - 1.5) + 14 * late, 7.0 * math.sin(wv - 1.4) + 2.0 * math.sin(b - 1.0), 0),
        "upperarm.L": (3 * math.sin(b - 0.8), -14 + 6 * math.sin(b - 1.0) - flap, 0), "upperarm.R": (3 * math.sin(b - 0.9), 14 - 6 * math.sin(b - 1.1) + flap, 0),
        "forearm.L": (0, 5 * math.sin(b - 1.7), 0), "forearm.R": (0, -5 * math.sin(b - 1.8), 0),
    }
    for side_, s in (("L", 1), ("R", -1)):  # the big tongues wave after it
        rot[f"tongue.{side_}"] = (8 * math.sin(b - 2.4), s * (10 * math.sin(b - 2.0) - 24 * late) + 5 * math.sin(wv - 2.4), 0)
    rot.update(splash_pose(4.0 * math.sin(b - 1.2) - 22 * late, side=4.0 * math.sin(wv - 1.7), front=2.5 * math.sin(b - 2.2)))
    return rot, {"hips": (0.006 * math.sin(wv), 0, -0.003 * (1 - math.cos(b)) / 2)}, {"jelly": 1.0 + 0.045 * math.cos(b) - 0.19 * joy}


ATTACK_FRAMES = 36
ATTACK_KEYS = [  # sinks back and gathers; springs up; heaves the whole splash over the front as the game's strike lands (0.28 to 0.30 s);
    # lands far forward in a squash; one strong rebound carries it back to its place, and it is done
    (0, {}, {}, {}),
    (4, {"spine": (-15, 0, 0), "chest": (-9, 0, 0), "upperarm.L": (44, 14, 10), "upperarm.R": (44, -14, -10), "forearm.L": (16, 0, 0), "forearm.R": (16, 0, 0),
         **splash_pose(18, front=-16)}, {"hips": (0, 0.014, -0.020)}, {"jelly": 0.72}),
    (7, {"spine": (8, 0, 0), "chest": (6, 0, 0), "upperarm.L": (-50, 4, 0), "upperarm.R": (-50, -4, 0), **splash_pose(-4, front=6)},
     {"hips": (0, -0.006, 0)}, {"jelly": 1.17}),
    (9, {"spine": (20, 0, 0), "chest": (10, 0, 0), "upperarm.L": (-56, -46, -8), "upperarm.R": (-56, 46, 8), "forearm.L": (-10, 0, 0), "forearm.R": (-10, 0, 0),
         **splash_pose(2, front=34)}, {"hips": (0, -0.010, 0)}, {"jelly": 1.13, **full(1.14)}),
    (13, {"spine": (15, 0, 0), "chest": (7, 0, 0), "upperarm.L": (-46, -52, -6), "upperarm.R": (-46, 52, 6), **splash_pose(0, front=20)},
     {"hips": (0, -0.010, 0)}, {"jelly": 1.04, **full(0.80)}),
    (16, {"spine": (5, 0, 0), "chest": (3, 0, 0), "upperarm.L": (-14, -30, 0), "upperarm.R": (-14, 30, 0), **splash_pose(20, front=5)},
     {"hips": (0, -0.006, -0.014)}, {"jelly": 0.82, **full(0.78)}),
    (20, {"spine": (-3, 0, 0), "chest": (-2, 0, 0), "upperarm.L": (10, 4, 0), "upperarm.R": (10, -4, 0), **splash_pose(-9, front=-4)},
     {"hips": (0, 0, 0.001)}, {"jelly": 1.08, **full(0.90)}),
    (24, {"spine": (6, 0, 0), "chest": (3, 0, 0), "upperarm.L": (-26, -34, 0), "upperarm.R": (-26, 34, 0), **splash_pose(-8, front=8)}, {}, {"jelly": 1.12}),
    (28, {"spine": (-6, 0, 0), "chest": (-2, 0, 0), "upperarm.L": (6, -18, 0), "upperarm.R": (6, 18, 0), **splash_pose(16, front=-6)}, {"hips": (0, 0.003, -0.010)}, {"jelly": 0.82}),
    (32, {"spine": (3, 0, 0), "upperarm.L": (-3, 5, 0), "upperarm.R": (-3, -5, 0), **splash_pose(-7, front=3)}, {"hips": (0, 0, 0.001)}, {"jelly": 1.07}),
    (36, {}, {}, {}),
]
HIT_FRAMES = 31
HIT_KEYS = [  # knocked back off its feet, flat by the time the game has blended the move in (TitanModel.blend_of, 0.12 s); lands; shakes itself like a wet dog; hops back to its place
    (0, {}, {}, {}),
    (4, {"spine": (-18, 0, 9), "chest": (-9, 0, 5), "upperarm.L": (-40, -38, 0), "upperarm.R": (-40, 38, 0), **splash_pose(19, front=4)},
     {"hips": (0, 0.008, -0.006)}, {"jelly": 0.82}),
    (7, {"spine": (-13, 0, 4), "chest": (-6, 0, 2), "upperarm.L": (-52, -30, 0), "upperarm.R": (-52, 30, 0), **splash_pose(4, front=10)}, {"hips": (0, 0.006, 0)}, {"jelly": 1.10}),
    (10, {"spine": (6, 0, 0), "chest": (4, 0, 0), "upperarm.L": (8, -24, 0), "upperarm.R": (8, 24, 0), **splash_pose(18, front=-8)}, {"hips": (0, 0.004, -0.014)}, {"jelly": 0.82}),
    (13, {"spine": (4, 6, 15), "chest": (2, 3, 8), "upperarm.L": (0, -42, 0), "upperarm.R": (0, 42, 0), **splash_pose(8, side=-9)}, {"hips": (0, 0, -0.002)}, {"jelly": 1.04}),
    (15, {"spine": (4, -6, -15), "chest": (2, -3, -8), "upperarm.L": (0, -46, 0), "upperarm.R": (0, 46, 0), **splash_pose(10, side=10)}, {"hips": (0, 0, -0.004)}, {"jelly": 0.97}),
    (17, {"spine": (3, 4, 11), "chest": (1, 2, 6), "upperarm.L": (0, -36, 0), "upperarm.R": (0, 36, 0), **splash_pose(8, side=-8)}, {"hips": (0, 0, -0.002)}, {"jelly": 1.02}),
    (19, {"spine": (2, -2, -5), "chest": (0, 0, -2), "upperarm.L": (4, -16, 0), "upperarm.R": (4, 16, 0), **splash_pose(6, side=5)}, {"hips": (0, 0, -0.008)}, {"jelly": 0.90}),
    (22, {"spine": (-4, 0, 0), "upperarm.L": (-8, -26, 0), "upperarm.R": (-8, 26, 0), **splash_pose(-4, front=-5)}, {}, {"jelly": 1.08}),
    (26, {"spine": (3, 0, 0), "upperarm.L": (3, -8, 0), "upperarm.R": (3, 8, 0), **splash_pose(9, front=4)}, {"hips": (0, 0, -0.006)}, {"jelly": 0.90}),
    (29, {**splash_pose(-4)}, {}, {"jelly": 1.03}),
    (31, {}, {}, {}),
]
LOOSE = {"head": (2, 0.4, 0.6), "tip": (4, 0.5, 1.2)}  # what follows the spine: frames late, share of its lean, of its turn


DRAG = (3, 0.6)  # the splash stays behind what carries it: this many frames, and this share of how far that has turned since
WHIP = (4, 0.9, 26.0)  # and the ends of its big tongues more: frames late, the share, the most (degrees)
# Its hops: off the ground at a frame, back on it at another, how high between (m), and how far back from its place it then stands (m).
ATTACK_HOPS = [(6, 14, 0.085, -0.13), (20, 27, 0.05, 0.0)]
HIT_HOPS = [(2, 9, 0.055, 0.11), (20, 25, 0.03, 0.0)]


def keyed_move(keys: list, frames: int, hops: list):
    """The key poses as a smooth move, sampled on every frame, the loose parts following late. The `hops` are thrown on
    top of them: real arcs (a curve through poses would drag the feet off the ground), the feet tucked up in them."""
    def pose(t: float) -> tuple:
        frame = t * frames
        rot, loc, scale = k.keyed(keys, frame)
        before, fade = k.keyed(keys, max(0.0, frame - DRAG[0]))[0], k.settled(keys, frame)
        for side_ in SIDES:
            behind = [DRAG[1] * fade * sum(before[b][i] - rot[b][i] for b in ("spine", "chest")) for i in range(3)]
            rot[f"splash.{side_}"] = tuple(x + y for x, y in zip(rot[f"splash.{side_}"], behind))
        rot = k.follow(rot, keys, frame, "spine", LOOSE)
        whole = lambda pose_, side_: [sum(pose_[b][i] for b in ("spine", "chest", f"splash.{side_}")) for i in range(3)]
        late = k.keyed(keys, max(0.0, frame - WHIP[0]))[0]
        for name in shapes.TONGUES:  # their ends whip after all that
            rot[name] = tuple(WHIP[2] * math.tanh(WHIP[1] * fade * (a - b) / WHIP[2]) for a, b in zip(whole(late, name[-1]), whole(k.keyed(keys, frame)[0], name[-1])))
        stands, high = 0.0, 0.0
        for start, end, height, there in hops:
            u = min(1.0, max(0.0, (frame - start) / (end - start)))
            stands += (there - stands) * k.smoothstep(0.08, 0.85, u)
            high = max(high, 4.0 * u * (1.0 - u) * height)
            tuck = min(1.0, 8.8 * u * (1.0 - u))  # at once: a foot still near the ground counts as standing (k.plant_feet)
            if tuck > 0.0:
                for side_ in "LR":
                    rot[f"thigh.{side_}"], rot[f"shin.{side_}"], rot[f"foot.{side_}"] = (-26 * tuck, 0, 0), (44 * tuck, 0, 0), (-45 * tuck, 0, 0)
        x, y, z = loc["hips"]
        loc["hips"] = (x, y + stands, z + high)
        return rot, loc, scale
    return k.sampled(pose, frames)


WALK_FRAMES = 22


def walk_pose(t: float) -> tuple:
    """A bouncy waddle: short steps, the whole drop rolling over the standing foot and squashing as each
    foot lands, flippers out for balance, the point and the splash swinging after it."""
    rot, loc, scale = k.biped_walk(t, swing=46, fold=80, bob=0.016, sink=0.0, arm_swing=44, sway=0.040)
    wv = 2 * math.pi * t
    loc["jelly"] = (0, -0.006, 0.036 + 0.012 * math.cos(2 * wv))  # the drop rides a little higher on its feet, so that the steps show, and bounces on them
    for side_, up in (("L", max(0.0, math.cos(wv)) ** 2), ("R", max(0.0, -math.cos(wv)) ** 2)):
        x, y, z = rot[f"foot.{side_}"]
        rot[f"foot.{side_}"] = (x - 24 * up, y, z)  # its toe comes up as it swings through
    rot["hips"] = (0, -15.0 * math.cos(wv), rot["hips"][2])  # over the standing foot: the other hip comes up with its foot
    rot["spine"] = (10, 2.0 * math.cos(wv - 0.2), rot["spine"][2])  # leaning into where it goes
    rot["chest"] = (rot["chest"][0], 3.0 * math.cos(wv - 0.4), rot["chest"][2])
    rot["head"] = (rot["head"][0], 4.0 * math.cos(wv - 0.6), rot["head"][2])
    rot["tip"] = (-12 + 6 * math.cos(2 * wv - 1.6), 11.0 * math.cos(wv - 1.1), 0)
    flap = 9 * math.cos(2 * wv - 0.7)
    rot["upperarm.L"] = (16 + rot["upperarm.L"][0], -16 + flap, 0)  # they stream behind, as the splash and the tip do
    rot["upperarm.R"] = (16 + rot["upperarm.R"][0], 16 - flap, 0)
    for side_, s in (("L", 1), ("R", -1)):  # the big tongues lie back in the wind of it and flap
        rot[f"tongue.{side_}"] = (-14 + 9 * math.cos(2 * wv - 2.2), s * 8 * math.cos(2 * wv - 1.6) + 9 * math.cos(wv - 1.6), 0)
    rot.update(splash_pose(4 - 7 * math.cos(2 * wv - 0.5), side=7 * math.cos(wv - 0.9), front=-10 + 5 * math.cos(2 * wv - 1.3)))
    scale["jelly"] = 1.0 + 0.09 * math.cos(2 * wv + 0.2)
    return rot, loc, scale


FALL = -9.8  # m/s2
HIDDEN = 0.7  # a drop's size while it rests inside the splash (and all through idle: a move may start at any moment)
FLYING = 1.5  # how big it gets in the air; one that hangs free has a size of its own (driplet_shapes.HANGING)
# Each clip's throws: (drop, the frame it leaves, its speed in m/s to its own left, back and up). All but idle's must reach the
# ground with SPLAT and REFILL to spare before the clip ends: fly_drops stops the build where one does not.
THROWS = {
    "idle": [(1, 87, (0.0, 0.0, 1.25)), (3, 88, (0.0, 0.0, 1.1))],
    "attack": [(1, 5, (-0.80, -3.4, 0.95)), (3, 5, (0.80, -3.1, 1.00)), (0, 6, (-1.30, -2.6, 0.90)), (2, 6, (0.45, -3.0, 0.95)), (4, 7, (1.70, -1.5, 1.10)),
               (5, 7, (-1.70, -1.5, 1.10))],  # forward in one heave and wide of its middle: one that flies over the face lays its shadow on it
    "hit": [(0, 4, (-1.35, 0.35, 0.85)), (1, 5, (-1.84, -0.52, 0.9)), (2, 4, (1.35, 0.3, 0.8)), (3, 5, (1.84, -0.40, 0.75)), (4, 4, (0.8, 1.1, 0.9)), (5, 4, (-0.55, 1.35, 0.85))],
    "walk": [],
}
SPLAT = [(1.4, 0.42), (2.0, 0.20), (2.4, 0.11), (2.2, 0.07), (1.5, 0.04), (0.7, 0.03), (0.02, 0.02)]  # landed: its width and its height on each frame, till it is gone
REFILL = 5  # frames it takes to fill up again inside the splash


def drawn_out(size: float, way: Vector) -> tuple:
    """(how wide, how long) a drop of a size is while it flies this fast: longer along its way, and as much thinner."""
    long_ = 1.0 + 0.16 * min(3.2, way.length)
    return size * long_ ** -0.5, size * long_


FOLLOWS = {"attack": (0.6, 1.0), "hit": (0.4, 0.4)}  # until it is thrown, how much of the body's first move a drop goes along with: one that hangs free, one in the splash

SWAYS = 0.6  # and how much of idle's sway a free one goes along with: a move may start at its far end, and has to bring it back in 0.12 s


def fly_drops(rig) -> None:
    """Keys every drop on every frame. Resting, it sits inside the splash however that bends; thrown, it flies a real arc
    all the way to the ground, spreads out flat there and sinks away (idle's hop falls back into the splash); then a
    speck, too small to see, goes home and fills up again. No clock cuts a flight short."""
    scene, bones_ = bpy.context.scene, rig.pose.bones
    rides = [(at, splash_weights(at)) for at, _ in beads()]
    free = {i: (Vector(at), splash_weights(at)) for i, (at, _, _) in shapes.HANGING.items()}
    off = {i: Vector(come) - Vector(at) for i, (at, come, _) in shapes.HANGING.items()}  # from there to the arm's end it comes off
    for clip, throws in THROWS.items():
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        home, out = [], {i: [] for i in free}
        for f in range(last + 1):
            scene.frame_set(f)
            turned = {b: bones_[b].matrix @ rig.data.bones[b].matrix_local.inverted() for b in {b for _, ride in [*rides, *free.values()] for b in ride}}
            home.append([sum(((turned[b] @ at) * x for b, x in ride.items()), Vector()) / sum(ride.values()) for at, ride in rides])
            for i, (at, ride) in free.items():
                bob = 0.010 * math.sin(math.tau * f / last * max(1, round(last / 60)) + i)
                there = sum(((turned[b] @ at) * x for b, x in ride.items()), Vector()) / sum(ride.values())
                out[i].append((at.lerp(there, SWAYS) if clip == "idle" else there) + Vector((0, 0, bob)))
        for i, (_, radius) in enumerate(beads()):
            rest_at, whole = (out[i], shapes.HANGING[i][2]) if i in free else ([h[i] for h in home], HIDDEN)
            place = [(rest_at[f], (whole,) * 2, None) for f in range(last + 1)]  # where, how wide and how tall, which way it flies
            for _, start, speed in (th for th in throws if th[0] == i):
                for f in range(start + 1) if clip in FOLLOWS else ():  # water is heavy: the body moves off from under it
                    at = rest_at[0] + (rest_at[f] - rest_at[0]) * FOLLOWS[clip][i not in free]
                    rest_at[f], place[f] = at, (at, place[f][1], None)
                here, landed = rest_at[start], None
                for f in range(start + 1, last + 1):
                    t = (f - start) / 30.0
                    at = here + Vector(speed) * t + Vector((0, 0, FALL / 2 * t * t))
                    if clip == "idle":
                        if at.z < rest_at[f].z:  # back in
                            break
                        place[f] = (Vector((rest_at[f].x, rest_at[f].y, at.z)), (whole,) * 2, None)
                        continue
                    if landed is None:
                        size, way = min(FLYING, whole + 0.25 * (f - start)), Vector(speed) + Vector((0, 0, FALL * t))
                        wide, tall = drawn_out(size, way)
                        down = abs(way.normalized().z)
                        if at.z < radius * math.hypot(tall * down, wide * math.sqrt(1.0 - down * down)):  # its lowest point touches the ground
                            landed, spot = f, at
                    if landed is None:
                        place[f] = (at, (size, size), way)
                    elif f - landed < len(SPLAT):
                        wide, tall = SPLAT[f - landed]
                        place[f] = (Vector((spot.x, spot.y, radius * tall * FLYING + 0.001)), (wide * FLYING, tall * FLYING), None)
                    else:
                        full_ = k.smoothstep(landed + len(SPLAT), landed + len(SPLAT) + REFILL, f)
                        place[f] = (rest_at[f] + off.get(i, Vector()) * (1.0 - full_), (max(0.02, whole * full_),) * 2, None)  # one that hangs free comes off its arm
                if clip != "idle" and (landed is None or landed + len(SPLAT) + REFILL > last):
                    raise RuntimeError(f"{clip}: drop {i} lands at frame {landed}, too late to be home by frame {last}")
                if landed is not None:
                    print(f"{clip}: drop {i} leaves at frame {start}, lands at {landed}, {-spot.y:.2f} m in front")
            pb = bones_[f"drop.{i}"]
            rest = pb.bone.matrix_local
            for f, (at, (wide, tall), way) in enumerate(place):
                pb.location = rest.to_quaternion().inverted() @ (at - rest.translation)
                turn = Quaternion()
                if way:  # drawn out along its way (the bone's y), as thin as that takes; its tail up; as it lands it is upright at once, flat on the ground
                    wide, tall = drawn_out(wide, way)
                    turn = Vector((0, 0, 1)).rotation_difference(-way)
                pb.scale = (wide, tall, wide)
                pb.rotation_quaternion = rest.to_quaternion().inverted() @ turn @ rest.to_quaternion()
                for path in ("location", "rotation_quaternion", "scale"):
                    pb.keyframe_insert(path, frame=f, group=pb.name)


# What its face does in a move: (from, to, eyes, how tall they are, how far their inner corners tip down in degrees, mouth, its size,
# its brows' tip: down at the nose is +, None for no brows).
# Eyes: "open" or "shut" (squeezed); mouth: "smile", "shout" (open) or "ouch" (a bow, its ends down). Between them: open eyes and the smile.
# An open eye stays above 0.92 tall: the game's blink moves its lid a set way, and would turn a flatter eye inside out.
# The attack's is determined and playful, never angry: Driplet is a baby titan.
LOOKS = {
    "attack": [(1, 6, "open", 0.94, 9, "shout", 0.8, 18), (6, 19, "open", 0.94, 9, "shout", 1.0, 18), (19, 27, "open", 0.97, 6, "shout", 0.67, 14)],
    "idle": [(83, 112, "open", 1.0, 0, "shout", 0.80, None)],
    "hit": [(1, 20, "shut", 1.0, 0, "ouch", 1.0, None), (20, 25, "open", 1.0, 0, "ouch", 0.76, -16),
            (25, 29, "open", 1.0, 0, "ouch", 0.70, None)],
}
WORRIED = 0.0015  # how much deeper a worried brow lies (m): tipped that way, its ends lie where the forehead falls away, and it would stand higher than an angry one
SPECK = 0.02  # the size of a part put away (never 0, which has no normals)
DOWN = {"eye": 0.022, "smile": 0.0}  # and how far it goes in (m): an eye deep, for the shader's blink still draws it out to a line


def ridden(body, parts: dict) -> dict:
    """What the skin under each part of the face rides: {its bone: (points of the part, as they lie on the skin; how much of
    each bone the skin at each of them follows)}."""
    names = {g.index: g.name for g in body.vertex_groups}
    skin = np.array([tuple(v.co) for v in body.data.vertices])
    out = {}
    for bone, (obs, nrm) in parts.items():
        up = nrm * (SUNK if bone.split(".")[0] in WAITING else 0.0)
        points = np.array([tuple(v.co + up) for ob in obs for v in ob.data.vertices])
        points = points[::max(1, len(points) // 40)]
        shares: dict = {}
        for i, p in enumerate(points):
            for v in np.argsort(((skin - p) ** 2).sum(axis=1))[:4]:
                for g in body.data.vertices[int(v)].groups:
                    shares.setdefault(names[g.group], np.zeros(len(points)))[i] += g.weight
        whole = sum(shares.values())
        out[bone] = (points, {b: x / whole for b, x in shares.items()})
    return out


def best_fit(points: np.ndarray, to: np.ndarray) -> Matrix:
    """The one move and turn, without stretching, that brings the points nearest to where they should go."""
    a, b = points.mean(axis=0), to.mean(axis=0)
    u, _, vt = np.linalg.svd((points - a).T @ (to - b))
    turn = vt.T @ np.diag([1.0, 1.0, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
    return Matrix.Translation(Vector(b)) @ Matrix(turn.tolist()).to_4x4() @ Matrix.Translation(-Vector(a))


def act_face(rig, seats: dict, rides: dict) -> None:
    """Keys the face on every frame. Every part stays at its place on the skin and only its size changes: a speck when
    it is away, whole when a look needs it. So however the game blends one move into another, a part grows out of the
    skin or goes back into it and never floats off it. (Pushed out farther while a move blends in, it would.)
    rides: what the skin under each part rides (ridden); the part goes along with all of it, as well as a stiff thing can."""
    posed = rig.pose.bones
    for clip in THROWS:
        rig.animation_data.action = bpy.data.actions[clip]
        for f in range(int(rig.animation_data.action.frame_range[1]) + 1):
            look = next((x for x in LOOKS.get(clip, []) if x[0] <= f < x[1]), (0, 0, "open", 1.0, 0, "smile", 1.0, None))
            _, _, eyes, tall, angry, mouth, wide, frown = look
            bpy.context.scene.frame_set(f)
            for bone, (at, nrm) in seats.items():
                pb = posed[bone]
                kind, side_ = (bone.split(".") + [""])[:2]
                on = kind == {"open": "eye", "shut": "shut"}[eyes] or kind == mouth or (kind == "brow" and frown is not None)
                local = pb.bone.matrix_local.to_quaternion()
                points, shares = rides[bone]
                hangs = (pb.parent.matrix @ pb.parent.bone.matrix_local.inverted()).inverted()
                moved = np.zeros_like(points)  # where the skin takes each point of the part, seen from the bone the part hangs on
                for b, x in shares.items():
                    m = np.array(hangs @ posed[b].matrix @ posed[b].bone.matrix_local.inverted())
                    moved += x[:, None] * (points @ m[:3, :3].T + m[:3, 3])
                skin = best_fit(points, moved)
                deep = (0.0 if kind == mouth and wide < 1.0 else UNDER) + (0.0 if on or kind in WAITING else DOWN[kind]) + (WORRIED if kind == "brow" and (frown or 0) < 0 else 0.0)
                pb.location = local.inverted() @ (skin @ (at - nrm * deep) - pb.bone.head_local)
                size = wide if kind == mouth else 1.0  # never over 1: each is built as big as it ever shows
                pb.scale = (SPECK,) * 3 if not on else (1.0, tall, 1.0) if kind == "eye" else (size,) * 3
                tip = {"eye": angry, "brow": frown or 0}.get(kind, 0) * (1 if side_ == "L" else -1)
                pb.rotation_quaternion = local.inverted() @ skin.to_quaternion() @ Quaternion(nrm, math.radians(tip)) @ local
                for path in ("location", "rotation_quaternion", "scale"):
                    pb.keyframe_insert(path, frame=f, group=pb.name)


def keep_volume(rig) -> None:
    """The jelly bone's one scale is how tall the drop stands: as it gets shorter it gets wider."""
    pb = rig.pose.bones["jelly"]
    for clip in THROWS:
        rig.animation_data.action = bpy.data.actions[clip]
        for f in range(int(rig.animation_data.action.frame_range[1]) + 1):
            bpy.context.scene.frame_set(f)
            tall = pb.scale.y
            pb.scale = (tall ** -0.5, tall, tall ** -0.5)
            pb.keyframe_insert("scale", frame=f, group=pb.name)


def clips(rig, body, legs: list, seats: dict, rides: dict) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES, ATTACK_HOPS), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES, HIT_HOPS), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    keep_volume(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], legs, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    fly_drops(rig)
    act_face(rig, seats, rides)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    splash, drops = build_splash(mats, a.blend_dir, a.texture_size // 2)
    for s in (1, -1):
        k.eye_rest(body, FACE, k.mirror(EYE_WAY, s), EYE_SIZE)
        k.eye_socket(body, FACE, k.mirror(EYE_WAY, s), EYE_SIZE, depth=0.06, rim=0.0)  # a hint: when its eyes are shut the hollow lies open
    smooth_the_hollows(body)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=WET, ao=0.4, top=0.1, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size)
    light_the_splash(body, mats)
    face, seats = build_face(body, mats)
    looks = [ob for obs in face.values() for ob in obs]
    print("triangles: skin", len(body.data.polygons), "face", sum(len(o.data.polygons) for o in looks), "splash", sum(len(o.data.polygons) for o in splash),
          "drops", sum(len(o.data.polygons) for o in drops))
    specs, legs = bones(seats)
    rig = k.build_rig("Driplet", specs)
    k.skin_body(body, rig)
    k.merge_groups(body, {"hips": "jelly", **{b: "spine" for b in seats}, **{f"splash.{n}": "head" for n in SIDES}, **{t: "head" for t in shapes.TONGUES}, **{f"drop.{i}": "head" for i in range(len(drops))}})
    free_the_belly(body)
    steady_the_brow(body, face, seats)
    ride_splash(splash)
    rides = ridden(body, {bone: (obs, seats[bone][1]) for bone, obs in face.items()})
    k.attach_parts(body, {**face, **{f"drop.{i}": [ob] for i, ob in enumerate(drops)}})
    clips(rig, body, legs, seats, rides)
    k.finish(TITAN_ID, a, body, rig, looks + splash + drops)


main()
atexit._run_exitfuncs()  # the kit's temporary folder goes
sys.stdout.flush()
os._exit(0)  # every file is saved: Blender sometimes hangs on its way out
