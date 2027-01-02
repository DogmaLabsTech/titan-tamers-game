"""Builds the opening's own models (scripts/story/opening/) in headless Blender and exports each as a GLB:

- graduation: the platform the professor stands on, under an arch with the five crests (each its own object,
  Crest1 to Crest5 from the left, in GameGyms.ORDER, so the game can light them one by one), a sign and balloons.
- gradcap: the square cap every young tamer wears, its origin in the middle of the head (as the places' hats).
- blanket: the hero's quilt with somebody under it, over the bed in the home (build_home.py, `bed`): its origin is
  the loft's floor under the bed's middle. Shape keys: "breathe" (a breath in) and "sit" (the quilt slid
  down to the lap when the hero sits up). Its cloth is a small picture drawn here (blanket-cloth.png).

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_opening.py -- \
      --out assets/story/opening --blend-dir <scratch folder> [--only blanket,gradcap]
(or, with Blender's Python module: python3 scripts/story/blender/build_opening.py -- --out ...)
Then: godot --headless --path . --import
"""

import math
import os
import sys

import bpy  # first: Blender's Python module (pip's bpy) brings bmesh with it
import bmesh
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hearth_kit as hk  # noqa: E402  (its folder is added by hand)
from hearth_kit import Model, args, at, export  # noqa: E402

# The types' colours (GameTheme.TYPE_COLORS), nature, water, fire, storm, cosmic, and the darker rim of each crest.
CREST = ["59c759", "409cff", "ff7340", "ffcc33", "9e6bf2"]
CREST_RIM = ["2f7a3a", "2360b0", "b8401f", "c08a10", "5f3bb0"]
CREAM = "fdf6e3"

# The platform (m): its radius, its height, and the arch: how far back it stands, its middle's height and radius.
STAGE_R, STAGE_H = 1.75, 0.3
ARCH_Z, ARCH_UP, ARCH_R = -1.05, 1.75, 1.85


# ---------------------------------------------------------------- the five signs, as flat plates
def leaf(m: Model, z: float) -> None:
    pts = []
    for i in range(9):
        t = i / 8
        pts.append((0.11 * math.sin(math.pi * t) ** 0.8, -0.15 + 0.32 * t))
    m.plate(pts + [(-x, y) for x, y in reversed(pts[1:-1])], z, z + 0.02, CREAM)
    m.rod((0.0, -0.21, z + 0.01), (0.0, -0.13, z + 0.01), 0.014, CREAM)


def drop(m: Model, z: float) -> None:
    pts = [(0.0, 0.2)]
    for i in range(11):
        a = math.radians(35 - i * 25)
        pts.append((0.125 * math.cos(a), -0.055 + 0.125 * math.sin(a)))
    m.plate(pts, z, z + 0.02, CREAM)


def flame(m: Model, z: float) -> None:
    m.plate([(0.02, 0.21), (-0.07, 0.07), (-0.12, -0.04), (-0.09, -0.14), (0.0, -0.18), (0.09, -0.14), (0.12, -0.04), (0.08, 0.08)], z, z + 0.02, CREAM)
    m.plate([(-0.11, 0.1), (-0.13, -0.05), (-0.05, -0.1), (-0.03, 0.0)], z, z + 0.02, CREAM)


def bolt(m: Model, z: float) -> None:
    m.plate([(0.06, 0.2), (-0.1, -0.03), (0.03, -0.03)], z, z + 0.02, CREAM)
    m.plate([(-0.06, -0.2), (0.1, 0.03), (-0.03, 0.03)], z, z + 0.02, CREAM)


def star(m: Model, z: float) -> None:
    for i in range(5):
        a = math.pi / 2 + i * 2 * math.pi / 5
        side = math.pi / 5
        m.plate([(0.0, 0.0), (0.085 * math.cos(a - side), 0.085 * math.sin(a - side)), (0.2 * math.cos(a), 0.2 * math.sin(a)),
                 (0.085 * math.cos(a + side), 0.085 * math.sin(a + side))], z, z + 0.02, CREAM)


SIGNS = [leaf, drop, flame, bolt, star]


def shield(size: float) -> list:
    """A crest's outline (x, up), pointed at the foot."""
    pts = [(-0.27, 0.27), (0.27, 0.27), (0.28, 0.0), (0.2, -0.18), (0.0, -0.36), (-0.2, -0.18), (-0.28, 0.0)]
    return [(x * size, y * size) for x, y in pts]


def crest(i: int) -> bpy.types.Object:
    m = Model("Crest%d" % (i + 1))
    m.plate(shield(1.16), -0.03, 0.03, hk.GOLD)
    m.plate(shield(1.02), 0.03, 0.045, CREST_RIM[i])
    m.plate(shield(0.9), 0.045, 0.06, CREST[i])
    SIGNS[i](m, 0.06)
    ob = m.finish()
    a = math.radians(158 - 34 * i)
    ob.location = at(math.cos(a) * ARCH_R, ARCH_UP + math.sin(a) * ARCH_R, ARCH_Z + 0.12)
    return ob


def graduation() -> list:
    m = Model("Stage", 7)
    # The platform: a round of planks with a gold lip and a navy runner to the front, and one step.
    m.cylinder((0.0, 0.0, 0.0), STAGE_R, STAGE_H - 0.06, hk.LIMESTONE, sides=40)
    m.cylinder((0.0, STAGE_H - 0.06, 0.0), STAGE_R + 0.06, 0.06, hk.WOOD, sides=40)
    m.ring((0.0, STAGE_H - 0.03, 0.0), STAGE_R + 0.06, 0.028, hk.GOLD, sides=40, tube_sides=6, axis="up")
    for x in np.arange(-1.4, 1.5, 0.4):
        half = math.sqrt(max(STAGE_R ** 2 - x ** 2, 0.0))
        m.span((x - 0.008, x + 0.008), (STAGE_H, STAGE_H + 0.004), (-half, half), hk.WOOD_DARK)
    m.span((-0.55, 0.55), (0.0, STAGE_H / 2), (STAGE_R - 0.1, STAGE_R + 0.42), hk.LIMESTONE_DARK, bevel=0.02)
    m.span((-0.4, 0.4), (STAGE_H, STAGE_H + 0.012), (-0.7, STAGE_R - 0.02), hk.NAVY)
    for side in (-1, 1):
        m.span((side * 0.4 - 0.025, side * 0.4 + 0.025), (STAGE_H, STAGE_H + 0.016), (-0.7, STAGE_R - 0.02), hk.GOLD)
    # The runner ends in a stitched star. Carry the gold trim down the step.
    for i in range(5):
        a = math.tau * i / 5
        points = [(0, STAGE_H + .013, 1.20)]
        for angle, radius in ((a-.628, .11), (a, .26), (a+.628, .11)):
            points.append((radius * math.sin(angle), STAGE_H + .013, 1.20 - radius * math.cos(angle)))
        m.quad_slab(points, .003, hk.BUTTER)
    m.span((-.41, .41), (.15, .156), (1.78, 2.15), hk.NAVY)
    m.span((-.41, .41), (.156, .16), (2.08, 2.12), hk.GOLD)
    # The arch: two posts and a round band in navy with gold edges.
    for side in (-1, 1):
        x = side * ARCH_R
        m.span((x - 0.11, x + 0.11), (0.0, ARCH_UP), (ARCH_Z - 0.09, ARCH_Z + 0.09), hk.NAVY, bevel=0.02)
        m.span((x - 0.17, x + 0.17), (0.0, 0.16), (ARCH_Z - 0.15, ARCH_Z + 0.15), hk.LIMESTONE_DARK, bevel=0.03)
        m.span((x - 0.14, x + 0.14), (ARCH_UP - 0.05, ARCH_UP + 0.05), (ARCH_Z - 0.12, ARCH_Z + 0.12), hk.GOLD, bevel=0.015)
        # A swallowtail pennant under each of the first and last crests.
        for scale, tone, front in ((1, hk.GOLD, .127), (.88, "183574", .14)):
            for d in (-1, 1):
                edge = x + d * .22 * scale
                m.plate([(x, 2.16), (edge, 2.16), (edge, 2.16 - 1.13 * scale), (x, 2.16 - .89 * scale)],
                        ARCH_Z + front-.013, ARCH_Z + front, tone)
        m.plate([(x, 1.79), (x+.10, 1.57), (x, 1.35), (x-.10, 1.57)], ARCH_Z+.14, ARCH_Z+.15, hk.BUTTER)
        for y in (.25, .34):
            m.box((x, y, ARCH_Z), (.25, .045, .21), hk.GOLD)
    m.arch(0.0, ARCH_UP, ARCH_R - 0.11, ARCH_R + 0.11, ARCH_Z - 0.09, ARCH_Z + 0.09, hk.NAVY, sides=28)
    m.arch(0.0, ARCH_UP, ARCH_R + 0.1, ARCH_R + 0.14, ARCH_Z - 0.1, ARCH_Z + 0.1, hk.GOLD, sides=28)
    m.arch(0.0, ARCH_UP, ARCH_R - 0.14, ARCH_R - 0.1, ARCH_Z - 0.1, ARCH_Z + 0.1, hk.GOLD, sides=28)
    m.sign("Graduation Day", (0.0, ARCH_UP + 0.92, ARCH_Z - 0.04), 1.9, 0.36, hk.RED, hk.WHITE, hk.GOLD)
    for side in (-1, 1):
        m.rod((side * 0.8, ARCH_UP + 1.1, ARCH_Z), (side * 0.8, ARCH_UP + 1.62, ARCH_Z), 0.018, hk.GOLD)
    # Balloons tied to the posts.
    for side, dx, up, hexc in [(-1, -0.42, 2.75, hk.RED), (-1, -0.12, 3.05, hk.GOLD), (-1, -0.62, 3.2, hk.BLUE),
                               (1, 0.42, 2.85, hk.BLUE), (1, 0.14, 3.15, hk.RED), (1, 0.64, 3.25, hk.GOLD)]:
        x, z = side * ARCH_R + dx, ARCH_Z + 0.25
        m.rod((side * ARCH_R + side * 0.12, 1.1, z - 0.1), (x, up - 0.2, z), 0.006, CREAM, sides=4)
        m.ball((x, up, z), 0.17, hexc, squash=(1.0, 1.2, 1.0), detail=14)
        m.ball((x-.056, up+.086, z+.137), .035, CREAM, squash=(.8, 1.32, .55), detail=6)
        m.cylinder((x, up - 0.235, z), 0.03, 0.035, hexc, top=0.008, sides=6)
    return [m.finish()] + [crest(i) for i in range(5)]


def gradcap() -> list:
    m = Model("Gradcap")
    m.cylinder((0.0, -0.085, 0.0), 0.172, 0.13, hk.NAVY, top=0.15, sides=24)
    m.cylinder((0, -.07, 0), .1718, .021, hk.GOLD, top=.1684, sides=24)
    m.box((0.0, 0.055, 0.0), (0.37, 0.022, 0.37), hk.NAVY, bevel=0.006)
    m.box((0, .044, 0), (.363, .005, .363), hk.BUTTER)
    m.cylinder((.2, -.062, .065), .014, .016, "dd7720", sides=5)
    m.ball((0.0, 0.07, 0.0), 0.02, hk.GOLD, detail=8)
    m.rod((0.0, 0.07, 0.0), (0.188, 0.07, 0.06), 0.006, hk.GOLD, sides=5)
    m.rod((0.188, 0.07, 0.06), (0.2, -0.05, 0.065), 0.006, hk.GOLD, sides=5)
    m.cylinder((0.2, -0.13, 0.065), 0.022, 0.08, hk.GOLD, top=0.01, sides=8)
    return [m.finish()]


# ---------------------------------------------------------------- the blanket
# The bed's numbers (build_home.py, `bed`, `quilt`), from the bed's middle on the loft's floor.
QUILT_TOP = 0.577
CELL = (0.4267, 0.37)
HALF = 0.62                   # across, each side of the middle
HEAD, FOOT = -0.5, 1.0        # its edges along the bed (south)
CLOTH = 512


def bump(x: float, z: float, torso: float, legs: float) -> float:
    """How high somebody on their back lifts the quilt at (x, z)."""
    def hill(d: float, wide: float) -> float:
        return math.exp(-((d / wide) ** 2) ** 1.35)
    body = 0.235 * torso * hill(x, 0.3) * hill(z + 0.42, 0.42)
    # The hips and what hangs on the belt.
    belt = torso * 0.25 * hill(x, 0.3) * hill(z + 0.08, 0.24)
    thighs = legs * hill(z - 0.13, 0.5) * 0.17 * hill(x, 0.27)
    knee = legs * 0.05 * hill(x - 0.1, 0.13) * hill(z - 0.24, 0.2)
    feet = legs * 0.225 * hill(z - 0.62, 0.15) * max(hill(x - 0.1, 0.13), hill(x + 0.09, 0.13))
    return max(body, belt, thighs + knee, feet)


def place(u: float, v: float, how: str) -> tuple:
    """Where the cloth's point (u across, v from the head edge, both metres) lies: (x, up, z)."""
    z = HEAD + v
    fade = max(0.0, 1.0 - max(0.0, abs(u) - 0.5) / 0.12) if abs(u) > 0.5 else 1.0
    if how != "sit":
        up = QUILT_TOP + bump(u, z, 1.12 if how == "breathe" else 1.0, 1.0)
        if v < 0.05:
            up -= (0.05 - v) * 0.5
        puff = 0.012 * abs(math.sin(math.pi * (u + 0.64) / CELL[0]) * math.sin(math.pi * v / CELL[1])) ** 0.6
        return u, up + puff - 0.03 * (1.0 - fade) - 0.004, z
    # Sitting: the first 0.62 m slides down into soft folds over the lap, the rest lies as it did.
    lap = 0.64
    if v < lap:
        t = v / lap
        z = -0.07 + 0.21 * t
        across = math.exp(-((u / 0.36) ** 2) ** 1.6)
        fold = 0.022 * math.sin(t * math.pi * 3.0) + 0.05 * math.sin(math.pi * t)
        up = QUILT_TOP + bump(u, z, 0.0, 1.0) + max(fold, -0.01) * (0.35 + 0.65 * across) + 0.02
        z += 0.022 * math.cos(t * math.pi * 3.0) + 0.05 * (abs(u) / HALF) ** 2
    else:
        z = HEAD + v
        up = QUILT_TOP + bump(u, z, 0.0, 1.0)
    puff = 0.012 * abs(math.sin(math.pi * (u + 0.64) / CELL[0]) * math.sin(math.pi * v / CELL[1])) ** 0.6
    return u * (1.0 if v > lap else 0.97), up + puff - 0.03 * (1.0 - fade) - 0.004, z


def cloth_picture(path: str, long: float) -> bpy.types.Image:
    """The quilt's cloth: the bed's red with its weave, a cream turned-down edge and running stitches
    either side of every seam (as build_home.py paints them)."""
    n = CLOTH
    v, u = np.mgrid[0:n, 0:n] / float(n)
    x, y = u * 2 * HALF - HALF + 0.64, v * long
    red = np.array([0xE4, 0x55, 0x3C]) / 255.0
    cream = np.array([0xF7, 0xE6, 0xD2]) / 255.0
    rng = np.random.default_rng(1223)
    weave = 0.02 * np.sin(x * 900.0) * np.sin(y * 900.0) + rng.normal(0.0, 0.008, (n, n))
    # Alternating warm patches, with a little eight-point compass sewn into every other panel.
    fx, fy = x / CELL[0], y / CELL[1]
    patch = (np.floor(fx) + np.floor(fy)) % 2
    dx, dy = fx % 1 - .5, fy % 1 - .5
    dy -= .045 * (fy < 1)
    radius = np.hypot(dx, dy)
    angle = np.arctan2(dx, dy)
    star = radius * (1 + .62 * np.abs(np.sin(4 * angle))) - .245
    cloth = red + patch[..., None] * np.array([-.11, -.105, -.01])
    for edge, thread in ((.026, [.61, .14, .12]), (.0, cream), (-.092, [1., .65, .22])):
        mask = (patch * np.clip((edge - star) * 80, 0, 1))[..., None]
        cloth = cloth * (1 - mask) + thread * mask
    puff = .965 + .055 * np.cos(dx * math.pi) * np.cos(dy * math.pi)
    # Fine shadow under the piping, above the first row of patches.
    puff -= .16 * np.exp(-((y-.085)/.011)**2)
    img = cloth * (puff + weave * .38)[..., None]
    shade = np.ones((n, n))
    for flat, other, cell in ((x, y, CELL[0]), (y, x, CELL[1])):
        off = (flat + cell / 2) % cell - cell / 2
        shade -= 0.14 * np.exp(-(off / 0.012) ** 2)
        dash = (other % 0.042) < 0.027
        for side in (-0.022, 0.022):
            line = np.clip(1.6 - np.abs(off - side) / 0.0034, 0.0, 1.0) * dash
            img = img * (1 - line[..., None]) + cream[None, None, :] * line[..., None]
    img *= shade[..., None]
    hem = np.clip((0.085 - y) / 0.004, 0.0, 1.0)[..., None]
    img = img * (1 - hem) + np.array([0xF6, 0xF1, 0xE6]) / 255.0 * (1.0 + weave[..., None]) * hem
    out = np.ones((n, n, 4), dtype=np.float32)
    out[..., :3] = np.clip(img, 0.0, 1.0)
    image = bpy.data.images.new("blanket-cloth", n, n)
    # Blender's rows start at the bottom, where v is 0.
    image.pixels.foreach_set(out.ravel())
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    return image


def blanket(scratch: str) -> list:
    nu, nv = 44, 56
    long = FOOT - HEAD
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    grid, flat = [], []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = -HALF + 2 * HALF * i / nu, long * j / nv
            row.append((bm.verts.new(at(*place(u, v, "Basis"))), i / nu, j / nv))
            flat.append((u, v))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            quad = (grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1])
            f = bm.faces.new([q[0] for q in quad])
            f.smooth = True
            for loop, q in zip(f.loops, quad):
                loop[uv].uv = (q[1], q[2])
    me = bpy.data.meshes.new("Blanket")
    ob = bpy.data.objects.new("Blanket", me)
    bpy.context.collection.objects.link(ob)
    bm.verts.index_update()
    bm.to_mesh(me)
    bm.free()
    for how in ("Basis", "breathe", "sit"):
        key = ob.shape_key_add(name=how, from_mix=False)
        for point, (u, v) in zip(key.data, flat):
            point.co = at(*place(u, v, how))
    mat = bpy.data.materials.new("Cloth")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = cloth_picture(os.path.join(scratch, "blanket-cloth.png"), long)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.append(mat)
    return [ob]


def export_blanket(ob: bpy.types.Object, path: str, blend: str) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_morph=True,
                              export_morph_normal=True, export_image_format="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print("OPENING blanket tris=%d" % hk.tris(ob))


def main() -> None:
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    only = [n for n in a.only.split(",") if n]
    for name in ("graduation", "gradcap", "blanket"):
        if only and name not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        path, blend = os.path.join(a.out, name + ".glb"), os.path.join(os.path.abspath(a.blend_dir), name + ".blend")
        if name == "blanket":
            export_blanket(blanket(os.path.abspath(a.blend_dir))[0], path, blend)
            continue
        obs = graduation() if name == "graduation" else gradcap()
        bpy.context.view_layer.update()
        export(obs, path, blend)


main()
