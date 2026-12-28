"""Builds the item models in headless Blender: Potion, Big Potion, Wake-Up Berry, Lucky Charm, the coin and the first
gym's badge (the Tamer Ball has its own builder, build_tamer_ball.py). Our own designs throughout.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/items/blender/build_items.py -- \
      --out assets/items --blend-dir <scratch folder> [--only potion,coin]
Writes <id>.glb into --out (its colour texture embedded as PNG; Godot extracts it next to the GLB
as <id>_<id>-colour.png) and saves <blend-dir>/<id>.blend, to look at in Blender.
The shared steps (shapes, painting, the bake, the export) are in item_kit.py.

Sizes are real (metres): a ball fits a kid's hand. Each stands with its origin at the bottom middle,
its front facing -y (Godot +z). Each one's size is checked against SIZES in tests/items/test_item_models.gd.
"""

import argparse
import math
import os
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_kit as kit  # noqa: E402
from item_kit import V, Paint  # noqa: E402

# ---- palette (sRGB hex; docs/art-style.md) ------------------------------------------------------
GOLD, GOLD_DEEP, GOLD_LIGHT = "ffc233", "b7510b", "ffef85"
CREAM, CREAM_DEEP = "f7f0dc", "d8c9a4"
POTION_RED, POTION_RED_DEEP, POTION_RED_LIGHT = "d00932", "790829", "ff5046"
POTION_BLUE, POTION_BLUE_DEEP, POTION_BLUE_LIGHT = "1046d8", "171579", "27dfff"
CORK, CORK_DEEP, CORK_LIGHT = "a8774a", "6b4024", "c9a070"
WAX = "b2302c"
BERRY, BERRY_DEEP, BERRY_LIGHT = "7722bc", "390865", "dc54f3"
LEAF, LEAF_DEEP, LEAF_LIGHT = "148b38", "144524", "329930"
STEM = "6b4f38"
CHARM = "ffd640"
CHARM_GEM = "009290"
RIBBON, RIBBON_DEEP = "d23a3a", "8c1f24"
NAVY, NAVY_DEEP, NAVY_LIGHT = "102979", "090d3b", "145ac7"
WHITE = "f4f1ea"


def gold(name="gold", sun=0.025):
    return Paint(name, GOLD, GOLD_DEEP, GOLD_LIGHT, mottle=0.016, sun=sun, finish="Gold", grain=0.5)


def torus(major: float, minor: float, seg: int = 32, around: int = 8) -> "kit.bmesh.types.BMesh":
    """A ring round the z axis: `major` to the middle of the tube, `minor` the tube's radius."""
    prof = [(major + minor * math.cos(2 * math.pi * k / around), minor * math.sin(2 * math.pi * k / around)) for k in range(around)]
    return kit.lathe(prof, seg)


def offset_profile(prof: list, inset: float) -> list:
    """A profile moved `inset` metres in along its normals (r > 0 points only), for a liquid inside
    its glass or a label on it."""
    out = []
    for i, (r, z) in enumerate(prof):
        a = prof[max(i - 1, 0)]
        b = prof[min(i + 1, len(prof) - 1)]
        t = V((b[0] - a[0], b[1] - a[1]))
        n = V((t.y, -t.x)).normalized() if t.length > 0 else V((1, 0))
        out.append((max(0.0, r - n.x * inset) if r > 0 else 0.0, z - n.y * inset))
    return out


# ---- the potions ------------------------------------------------------------------------------
def glass_paint():
    return Paint("glass", "d9f1f6", finish="Glass", ao=0.0, mottle=0.0, sun=0.0)


def radius_at(prof: list, z: float) -> float:
    """The profile's outer radius at height z (straight lines between its points)."""
    best = 0.0
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if min(z0, z1) <= z <= max(z0, z1) and z1 != z0:
            best = max(best, r0 + (r1 - r0) * (z - z0) / (z1 - z0))
    return best


def patch(glass: list, a0: float, a1: float, z0: float, z1: float, off: float, thick: float,
          cols: int = 8, rows: int = 6) -> "kit.bmesh.types.BMesh":
    """A thin curved piece lying on the glass (`off` metres out from it, `thick` thick) between the
    angles a0..a1 (radians, -pi/2 is the front) and the heights z0..z1: a glint, a sticker."""
    bm = kit.bmesh.new()
    grid = []
    for layer in (0.0, thick):
        g = []
        for j in range(rows + 1):
            z = z0 + (z1 - z0) * j / rows
            r = radius_at(glass, z) + off + layer
            g.append([bm.verts.new((r * math.cos(a0 + (a1 - a0) * i / cols), r * math.sin(a0 + (a1 - a0) * i / cols), z))
                      for i in range(cols + 1)])
        grid.append(g)
    inner, outer = grid
    for j in range(rows):
        for i in range(cols):
            bm.faces.new((outer[j][i], outer[j][i + 1], outer[j + 1][i + 1], outer[j + 1][i]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][i + 1], inner[j][i + 1]))
    edge = [(j, 0) for j in range(rows + 1)] + [(rows, i) for i in range(1, cols + 1)] \
        + [(j, cols) for j in range(rows - 1, -1, -1)] + [(0, i) for i in range(cols - 1, 0, -1)]
    for (j0, i0), (j1, i1) in zip(edge, edge[1:] + edge[:1]):
        bm.faces.new((inner[j0][i0], inner[j1][i1], outer[j1][i1], outer[j0][i0]))
    kit.bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bottle(it: kit.Item, glass: list, liquid_top: float, colours: tuple, cork_at: float, neck_r: float,
           lip_at: float) -> None:
    """A glass bottle (profile `glass`, from the axis at the bottom to the axis under the cork):
    its liquid up to liquid_top with a lighter surface line and a few bubbles against the glass, a
    rolled lip of thicker glass at lip_at, a cork in the neck, and two bright glints on the glass."""
    base, deep, light = colours
    it.add(kit.lathe(glass, 32), glass_paint())
    inner = [(r, z) for r, z in offset_profile(glass, 0.0035) if z < liquid_top]
    # Finish the pool at the actual fill height so the bright meniscus touches it.
    r_top = radius_at(glass, liquid_top) - 0.004
    inner.extend([(r_top, liquid_top), (0.0, liquid_top)])
    it.add(kit.lathe(inner, 24), Paint("liquid", base, deep, light, mottle=0.014, sun=0.012, ao=0.2, grain=0.2))
    # The liquid's surface line: a light ring where it meets the glass.
    # (It sits on the rim of the liquid's flat top, half sunk into it.)
    surface = Paint("surface", light, base, "ffffff", mottle=0.02, sun=0.3, ao=0.0)
    it.add(kit.place(torus(r_top - 0.0008, 0.0016, 24, 4), Matrix.Translation(V((0, 0, liquid_top)))), surface)
    # A cool rolled neck and two curved reflections keep the clear shoulder visible
    # on both pale paper and a dark shop panel. Leave the centre clear for pouring.
    start = liquid_top + 0.001
    end = cork_at - 0.006
    frost = Paint("frost", "62b7d5", "347fba", "b9efff", mottle=0.015, sun=0.025, finish="Gem")
    for side in (-1, 1):
        a = -math.pi / 2 + side * 1.38
        it.add(patch(glass, a - 0.31, a + 0.31, start, end, -0.0005, 0.0013, 4, 6), frost)
    it.add(kit.lathe([(neck_r, end), (neck_r + 0.002, end), (neck_r + 0.002, lip_at),
                      (neck_r, lip_at)], 20), frost)
    # Bubbles: little light beads on the liquid, against the glass at the front.
    for k in range(3):
        z = liquid_top - 0.007 - 0.007 * k
        a = -math.pi / 2 + (0.5 if k % 2 else -0.35) + 0.06 * k
        rr = radius_at(glass, z) - 0.0035
        size = 0.004 - 0.0005 * k
        it.add(kit.sphere((rr * math.cos(a), rr * math.sin(a), z), (size, size, size), (8, 5)), surface)
    # The rolled lip: a ring of thicker glass, shiny and opaque so it reads.
    it.add(kit.place(torus(neck_r + 0.0045, 0.0038, 24, 6), Matrix.Translation(V((0, 0, lip_at)))),
           Paint("lip", "cfeef4", "8fbcc8", "ffffff", mottle=0.02, sun=0.4, ao=0.2, finish="Gem"))
    it.add(kit.lathe([(0.0, cork_at), (neck_r - 0.002, cork_at), (neck_r, cork_at + 0.02), (neck_r + 0.003, cork_at + 0.038),
                      (neck_r + 0.001, cork_at + 0.043), (0.0, cork_at + 0.044)], 24),
           Paint("cork", CORK, CORK_DEEP, CORK_LIGHT, mottle=0.08, sun=0.025, grain=1.8, scale=1.5))
    # Glints: a long one and a short one where the sky shines on the glass, on the left, clear of
    # the heart label.
    glint = Paint("glint", "ffffff", "e8f6fa", "ffffff", mottle=0.0, sun=0.0, ao=0.0)
    hi = max(z for r, z in glass if r > 0.03)
    lo = min(z for r, z in glass if r > 0.03)
    span = hi - lo
    it.add(patch(glass, -math.pi / 2 - 1.18, -math.pi / 2 - 0.99, lo + span * 0.35, lo + span * 0.8, -0.0003, 0.0012, 2, 8), glint)
    it.add(patch(glass, -math.pi / 2 - 0.93, -math.pi / 2 - 0.85, lo + span * 0.62, lo + span * 0.8, -0.0003, 0.0012, 1, 4), glint)


def label(it: kit.Item, glass: list, mid: float, size: float, emblem: Paint, trim: Paint) -> None:
    """A cream label with clipped corners, a solid border and a raised heart."""
    radius = radius_at(glass, mid)
    paper = Paint("label", CREAM, CREAM_DEEP, "ffffff", mottle=0.04, sun=0.04)
    # Bend both layers around the same profile, narrowing the top and bottom rows.
    for inset, depth, paint in [(0, 0.0012, trim), (0.004, 0.0023, paper)]:
        half = size * 0.64 - inset
        arc = 0.68 - inset / radius
        bm = patch(glass, -math.pi / 2 - arc, -math.pi / 2 + arc, mid - half, mid + half,
                   depth - 0.0014, 0.0014, 12, 6)
        for v in bm.verts:
            if abs(v.co.z - mid) > half * 0.95:
                x, y, z = v.co
                a = math.atan2(x, -y) * 0.8
                r = math.hypot(x, y)
                v.co = V((r * math.sin(a), -r * math.cos(a), z))
        it.add(bm, paint)

    # Split the long spokes of the heart before wrapping it. A flat fan would cut through
    # the paper. Its crown stands 4.2 mm proud of the glass, as on the original flask.
    bm = kit.prism(kit.heart_outline(size, 28), -0.0042, -0.0018, bevel=0.0005, segments=1)
    # Centre the front fan on the label, independent of the outline's centre of mass.
    crown = max(bm.verts, key=lambda v: (len(v.link_edges), -v.co.y))
    crown.co.z = 0
    spokes = [e for e in crown.link_edges if e.calc_length() > size * 0.13]
    kit.bmesh.ops.subdivide_edges(bm, edges=spokes, cuts=1)
    for v in bm.verts:
        x, y, z = v.co
        z += mid
        r = min(radius_at(glass, z), radius) - y
        v.co = V((r * math.sin(x / radius), -r * math.cos(x / radius), z))
    it.add(bm, emblem)


def cord(it: kit.Item, neck_r: float, z: float, turns: int, paint: Paint) -> None:
    """Twine wound round the neck `turns` times, tied in a knot at the front with two short ends."""
    pts, radii = [], []
    steps = 14 * turns
    for k in range(steps + 1):
        a = -math.pi / 2 + 2 * math.pi * k / 14
        zz = z - 0.0042 * k / 14
        pts.append(V((math.cos(a) * (neck_r + 0.0016), math.sin(a) * (neck_r + 0.0016), zz)))
        radii.append(0.0021)
    radii[0] = radii[-1] = 0.0
    it.add(kit.tube(pts, radii, 5), paint)
    knot = V((0, -(neck_r + 0.003), z - 0.0042 * turns / 2))
    it.add(kit.sphere(knot, (0.0034, 0.0028, 0.003), (10, 6)), paint)
    for side in (-1, 1):
        tail = [knot, knot + V((side * 0.004, -0.0015, -0.008)), knot + V((side * 0.006, -0.002, -0.017))]
        it.add(kit.tube(tail, [0.0016, 0.0015, 0.0], 6), paint)


def potion(it: kit.Item) -> None:
    """A round flask of red potion: a rolled glass lip, a cork, twine wound round the neck and
    knotted, a cream label with a red heart."""
    glass = [(0.0, 0.003), (0.03, 0.0), (0.052, 0.01), (0.066, 0.032), (0.071, 0.06), (0.068, 0.088), (0.057, 0.112),
             (0.038, 0.13), (0.022, 0.142), (0.02, 0.152), (0.02, 0.172), (0.025, 0.176), (0.026, 0.182), (0.0, 0.182)]
    red = (POTION_RED, POTION_RED_DEEP, POTION_RED_LIGHT)
    bottle(it, glass, 0.118, red, 0.168, 0.019, 0.178)
    label(it, glass, 0.0635, 0.045, Paint("heart", "df0726", "98051e", "ff563e", sun=0.01, mottle=0.01),
          Paint("print", "aa1229", "780f24", POTION_RED, sun=0.01))
    cord(it, 0.02, 0.164, 3, Paint("twine", "ae5922", "773614", "d69b3a", mottle=0.1, grain=1.6))


def big_potion(it: kit.Item) -> None:
    """A tall shouldered bottle of blue potion, richer than the Potion: a gold foot ring and a gold
    collar, a rolled lip, a cork under a red wax seal that drips down the neck and carries a stamped
    gold heart, a gold-edged label with a blue heart."""
    glass = [(0.0, 0.003), (0.045, 0.0), (0.06, 0.008), (0.065, 0.025), (0.066, 0.13), (0.062, 0.156), (0.048, 0.18),
             (0.03, 0.196), (0.024, 0.206), (0.023, 0.232), (0.028, 0.237), (0.029, 0.244), (0.0, 0.244)]
    bottle(it, glass, 0.165, (POTION_BLUE, POTION_BLUE_DEEP, POTION_BLUE_LIGHT), 0.228, 0.022, 0.24)
    label(it, glass, 0.089, 0.052, Paint("heart", "1136bb", "141473", "218cff", mottle=0.01, sun=0.012),
          gold("print"))
    it.add(kit.lathe([(0.0232, 0.204), (0.029, 0.204), (0.0305, 0.208), (0.0305, 0.214), (0.029, 0.218), (0.0232, 0.218)], 24),
           gold("collar"))
    # The gold foot ring round the bottom.
    it.add(kit.lathe([(0.0605, 0.004), (0.0675, 0.004), (0.0688, 0.008), (0.0688, 0.016), (0.0675, 0.02), (0.0655, 0.02)], 24),
           gold("foot"))
    # The wax seal over the cork's top, with drips down its side and a stamped heart on top.
    wax = Paint("wax", WAX, "7a1a1a", "d10f23", mottle=0.025, sun=0.03, finish="Gem")
    it.add(kit.lathe([(0.0, 0.2735), (0.022, 0.2725), (0.0275, 0.268), (0.0292, 0.258), (0.0282, 0.245), (0.0262, 0.243),
                      (0.0, 0.243)], 20), wax)
    for k, (a, drop) in enumerate(((-1.9, 0.016), (-1.2, 0.011), (-0.4, 0.019), (2.6, 0.013))):
        top = V((math.cos(a) * 0.028, math.sin(a) * 0.028, 0.246))
        it.add(kit.tube([top + V((0, 0, 0.004)), top, top + V((0, 0, -drop * 0.6)), top + V((0, 0, -drop))],
                        [0.0032, 0.0034, 0.0028, 0.0], 6), wax)
        it.add(kit.sphere(top + V((0, 0, -drop + 0.0025)), (0.0033, 0.0033, 0.0038), (8, 5)), wax)
    it.add(kit.place(kit.prism(kit.heart_outline(0.022), -0.0015, 0.0015, bevel=0.0006, segments=1),
                     Matrix.Translation(V((0, 0, 0.2745))) @ Matrix.Rotation(-math.pi / 2, 4, "X")), gold("stamp"))


# ---- the Wake-Up Berry --------------------------------------------------------------------------
def plump_berry(centre: Vector, r: float, dimple_dir: Vector, seed: float) -> "kit.bmesh.types.BMesh":
    """One berry: a round body a little fuller at the shoulders, with a soft crease down one side
    (like a plum's) and a small dimple where the sepals sit."""
    bm = kit.sphere((0, 0, 0), (r, r, r * 0.94), (24, 14))
    d = dimple_dir.normalized()
    crease = V((math.cos(seed), math.sin(seed), 0))
    for v in bm.verts:
        n = v.co.normalized()
        k = n.dot(d)
        if k > 0.82:  # the dimple: pushed in, softest at its rim
            t = (k - 0.82) / 0.18
            v.co -= n * r * 0.16 * t * t * (3 - 2 * t)
        side = n.dot(crease)
        v.co -= n * r * 0.05 * max(0.0, 1.0 - abs(side) * 6.0) * (1.0 - abs(n.z))  # the crease, fading at the poles
        v.co += n * r * 0.04 * max(0.0, -abs(n.z) + 0.6)  # fuller round the middle
    return kit.place(bm, Matrix.Translation(centre))


def leaf_with_veins(it: kit.Item, at: Matrix, length: float, width: float, leaf: Paint, vein: Paint, front: int) -> None:
    """A cupped leaf with a midrib on both faces and three pairs of veins facing the viewer."""
    half = length / 2

    def bend(x: float) -> float:
        return 0.012 * (x / length) ** 2

    bm = kit.sphere((0, 0, 0), (half, 0.0032, width / 2), (16, 8))
    for v in bm.verts:
        x = v.co.x + half
        v.co.y += bend(x)
        v.co.z *= 1.0 - 0.55 * (x / length) ** 2
    it.add(kit.place(bm, at @ Matrix.Translation(V((half - 0.002, 0, 0)))), leaf)
    for face in (-1, 1):
        pts, radii = [], []
        for k in range(6):
            x = length * (0.04 + 0.9 * k / 5)
            pts.append(at @ V((x - 0.002, bend(x) + face * 0.0031 * (1 - 0.35 * x / length), 0)))
            radii.append(0.00145 * (1 - 0.75 * k / 5) if k < 5 else 0.0)
        it.add(kit.tube(pts, radii, 5), vein)
    for k in range(3):
        x0 = length * (0.25 + 0.22 * k)
        for side in (-1, 1):
            x1 = x0 + length * 0.12
            zw = width / 2 * (1.0 - 0.55 * (x1 / length) ** 2) * 0.75
            pts = [at @ V((x0 - 0.002, bend(x0) + front * 0.0031, 0)),
                   at @ V((x1 - 0.002, bend(x1) + front * 0.0021, side * zw))]
            it.add(kit.tube(pts, [0.00095, 0.0], 4), vein)


def wake_up_berry(it: kit.Item) -> None:
    """Three plump glossy purple berries, each with a dimple, a star of sepals in it and a bright
    highlight, on a stem with two veined leaves."""
    berry = Paint("berry", BERRY, BERRY_DEEP, BERRY_LIGHT, mottle=0.018, sun=0.015, ao=0.75, finish="Gem", grain=1.2, scale=1.6)
    calyx = Paint("calyx", LEAF, LEAF_DEEP, LEAF_LIGHT, mottle=0.02, sun=0.02)
    shine = Paint("shine", "ffffff", "f0e6ff", "ffffff", mottle=0.0, sun=0.0, ao=0.0)
    sizes = [0.043, 0.04, 0.041]
    spots = [V((-0.037, 0.004, sizes[0] * 0.94)), V((0.035, 0.0, sizes[1] * 0.94)), V((-0.001, 0.006, sizes[0] * 0.94 + 0.057))]
    faces = [V((-0.12, -0.42, 0.9)), V((0.50, -0.67, 0.65)), V((0.05, -0.1, 1.0))]
    for k, (c, r, d) in enumerate(zip(spots, sizes, faces)):
        it.add(plump_berry(c, r, d, 0.6 + 1.9 * k), berry)
        # Two spots of sunlight, clear of the dimples.
        for x, z, size in [(-0.52, 0.35, 0.185), (-0.21, 0.52, 0.083)]:
            h = V((x, -math.sqrt(1 - x * x - z * z), z))
            hp = c + V((h.x, h.y, h.z * 0.94)) * (r * 0.992)
            rot = V((0, -1, 0)).rotation_difference(h).to_matrix().to_4x4()
            it.add(kit.place(kit.sphere((0, 0, 0), (r * size, 0.0018, r * size * 0.70), (10, 5)),
                             Matrix.Translation(hp) @ rot @ Matrix.Rotation(-0.6, 4, "Y")), shine)

    def star(centre: Vector, normal: Vector, size: float) -> None:
        pts = []
        for i in range(10):
            a = math.pi / 2 + i * math.pi / 5
            rr = size if i % 2 == 0 else size * 0.42
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        bm = kit.prism(pts, -0.0018, 0.0018, bevel=0.0006, segments=1)
        rot = V((0, -1, 0)).rotation_difference(normal).to_matrix().to_4x4()
        it.add(kit.place(bm, Matrix.Translation(centre) @ rot), calyx)

    for c, r, d in zip(spots, sizes, faces):
        n = d.normalized()
        # Sits in the dimple: the dimple's floor is 16 % of the radius in.
        star(c + V((n.x * r, n.y * r, n.z * r * 0.94)) * 0.853, n, 0.014 if n.z < 0.9 else 0.018)
    top = spots[2] + V((0, 0, sizes[2] * 0.94 * 0.86))
    stem = [top + V((0, 0, -0.004)), top + V((0.003, 0, 0.012)), top + V((0.008, 0.0, 0.024)), top + V((0.014, 0, 0.032))]
    it.add(kit.tube(stem, [0.0045, 0.0043, 0.004, 0.0036], 8), Paint("stem", STEM, "4a3424", "8a6a4a", mottle=0.08))
    # Seat the wider leaves a little lower to keep the original 188.19 mm height.
    tip = stem[-1] - V((0, 0, 0.001948))
    leaf = Paint("leaf", LEAF, LEAF_DEEP, LEAF_LIGHT, mottle=0.02, sun=0.02)
    vein = Paint("vein", "b8d860", LEAF, "e0f0a0", mottle=0.03, sun=0.15, ao=0.0)
    for side, lean in ((-1, 0.48), (1, 0.22)):
        m = Matrix.Translation(tip) @ Matrix.Rotation(math.pi if side < 0 else 0.0, 4, "Z") @ Matrix.Rotation(-lean, 4, "Y") \
            @ Matrix.Rotation(0.25 * side, 4, "X")
        leaf_with_veins(it, m, 0.061, 0.035, leaf, vein, front=-side)


# ---- the Lucky Charm ----------------------------------------------------------------------------
def lucky_charm(it: kit.Item) -> None:
    """A golden four-leaf clover charm with a green gem in its middle, on a stem tied with a red bow."""
    centre = V((0.0, 0.0, 0.128))
    lobe = Paint("charm", GOLD, GOLD_DEEP, CHARM, mottle=0.05, sun=0.15, finish="Gold", grain=0.5)
    inlay = Paint("jade", "008454", "034336", "4ad538", mottle=0.018, sun=0.015, finish="Gem")
    heart = kit.heart_outline(0.058)
    # The heart's point is at its bottom; move it so the point is at the origin.
    low = min(z for _, z in heart)
    heart = [(x, z - low - 0.004) for x, z in heart]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        bm = kit.prism(heart, -0.007, 0.007, bevel=0.003, segments=2)
        # Points the heart's point at the middle: its up (z) along the angle a in the x-z plane.
        at = Matrix.Translation(centre) @ Matrix.Rotation(-(a - math.pi / 2), 4, "Y")
        it.add(kit.place(bm, at), lobe)
        inset = [(x * 0.74, z * 0.75 + 0.007) for x, z in heart]
        it.add(kit.place(kit.prism(inset, -0.009, 0.008, bevel=0.0017, segments=1), at), inlay)
    # A raised bezel separates the emerald from the four green leaves.
    setting = Matrix.Translation(centre) @ Matrix.Rotation(math.pi / 2, 4, "X")
    bezel = [(0.012, 0.007), (0.020, 0.007), (0.019, 0.010), (0.017, 0.0115), (0.013, 0.0115)]
    it.add(kit.place(kit.lathe(bezel, 24), setting), gold("bezel"))
    stone = [(0.0, -0.004), (0.014, -0.001), (0.015, 0.009), (0.010, 0.013), (0.0, 0.014)]
    it.add(kit.place(kit.lathe(stone, 6, phase=math.pi / 6), setting),
           Paint("emerald", CHARM_GEM, "073945", "24dad7", mottle=0.01, facets=0.9, sun=0.02, finish="Gem", smooth=False))
    stem = [centre + V((0, 0.002, -0.01)), V((0.004, 0.002, 0.09)), V((-0.002, 0.002, 0.05)), V((0.002, 0.002, 0.016)), V((0.0, 0.002, 0.0))]
    it.add(kit.tube(stem, [0.0055, 0.0055, 0.006, 0.0065, 0.006], 10), gold("stem"))
    # The bow round the stem: a knot, two loops, two tails.
    ribbon = Paint("ribbon", RIBBON, RIBBON_DEEP, "ff4942", mottle=0.035, sun=0.02, grain=1.2)
    knot = V((-0.001, -0.002, 0.058))
    it.add(kit.sphere(knot, (0.009, 0.009, 0.009), (12, 8)),
           Paint("knot", "f93d21", "ad1018", "ff8364", mottle=0.02, sun=0.08))
    for side in (-1, 1):
        loop = torus(0.013, 0.0048, 20, 6)
        m = Matrix.Translation(knot + V((side * 0.017, -0.001, 0.004))) @ Matrix.Rotation(-side * 0.24, 4, "Y") \
            @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((1.0, 0.62, 1.0, 1.0))
        it.add(kit.place(loop, m), ribbon)
        tail = [(0.0, 0.0), (0.006, 0.0), (0.015, -0.024), (0.010, -0.022), (0.007, -0.028)]
        tail = [(side * x * 1.55, z * 1.1) for x, z in tail]
        if side < 0:
            tail.reverse()
        it.add(kit.place(kit.prism(tail, -0.0012, 0.0012, bevel=0.0005, segments=1), Matrix.Translation(knot + V((side * 0.002, -0.004, -0.002)))),
               ribbon)


# ---- the coin and the badge ---------------------------------------------------------------------
def coin(it: kit.Item) -> None:
    """A gold coin standing on its edge: a raised rim, a milled edge, a ring of beads and the horned
    T on its face, a star on its back."""
    R, h = 0.03, 0.0045

    def milled(r: float, z: float, a: float) -> float:
        return r - 0.0005 * (0.5 + 0.5 * math.cos(72 * a)) if r >= R - 1e-6 else r

    prof = [(0.0, -h + 0.001), (0.0245, -h + 0.001), (0.0255, -h), (0.0292, -h), (R, -h + 0.0009), (R, h - 0.0009),
            (0.0292, h), (0.0255, h), (0.0245, h - 0.001), (0.0, h - 0.001)]
    up = Matrix.Translation(V((0, 0, R))) @ Matrix.Rotation(math.pi / 2, 4, "X")  # lathe z -> -y (front)
    it.add(kit.place(kit.lathe(prof, 144, milled), up), gold("coin"))
    face = -(h - 0.001)
    # Recessed copper field, bright rolled border and struck yellow gold relief.
    field = Paint("field", "923905", "5f1904", "cb670b", mottle=0.018, sun=0.0, finish="Gold")
    disk = [(0, 0.0033), (0.0246, 0.0033), (0.0246, 0.0038), (0, 0.0038)]
    it.add(kit.place(kit.lathe(disk, 48), up), field)
    it.add(kit.place(torus(0.0258, 0.00115, 56, 6), up @ Matrix.Translation(V((0, 0, 0.004)))), gold("rim"))
    kit.horned_t(it, gold("mark"), 0.028, face, 0.0012, R - 0.003)
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        it.add(kit.sphere((0.022 * math.cos(a), face - 0.0002, R + 0.022 * math.sin(a)), (0.0014, 0.0014, 0.0014), (6, 4)),
               gold("bead"))
    star = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = 0.012 if i % 2 == 0 else 0.005
        star.append((rr * math.cos(a), R + rr * math.sin(a)))
    star.reverse()  # seen from the back
    it.add(kit.prism(star, h - 0.0015, h - 0.0001 + 0.0012, bevel=0.0005, segments=1), gold("star"))


def badge(it: kit.Item) -> None:
    """The first gym's badge: a gold hexagon (the badge boards' slots are hexagons) with navy enamel
    (the gym's colour), the horned T in gold, a white gem stud at each corner and
    a pin on the back."""
    R = 0.034
    hexagon = lambda r: [(r * math.cos(math.pi / 2 + k * math.pi / 3), r * math.sin(math.pi / 2 + k * math.pi / 3)) for k in range(6)]
    lift = Matrix.Translation(V((0, 0, R)))
    it.add(kit.place(kit.prism(hexagon(R * 0.97), -0.0028, 0.0028, bevel=0.001, segments=1), lift), gold("plate"))
    # The raised rim: one bar along each side.
    for k in range(6):
        a0, a1 = math.pi / 2 + k * math.pi / 3, math.pi / 2 + (k + 1) * math.pi / 3
        mid = V(((math.cos(a0) + math.cos(a1)) / 2, 0, (math.sin(a0) + math.sin(a1)) / 2)) * (R * 0.93)
        side = 2 * R * math.sin(math.pi / 6)
        rot = Matrix.Rotation(-(a0 + a1) / 2 + math.pi / 2, 4, "Y")
        it.add(kit.box(mid + V((0, -0.0028, R)), (side * 1.02, 0.0042, 0.0055), bevel=0.0012, segments=2, rot=rot), gold("rim"))
    it.add(kit.place(kit.prism(hexagon(R * 0.82), -0.0042, -0.002, bevel=0.0005, segments=1), lift),
           Paint("enamel", NAVY, NAVY_DEEP, NAVY_LIGHT, mottle=0.012, sun=0.004, grain=0.3))
    # A continuous inner bevel between the six bars and the enamel.
    ring = [(0.0256, 0.004), (0.0284, 0.004), (0.0276, 0.005), (0.0266, 0.005)]
    it.add(kit.place(kit.lathe(ring, 6, phase=math.pi / 2), lift @ Matrix.Rotation(math.pi / 2, 4, "X")),
           Paint("border", "1e87cd", "113781", "59e8fa", sun=0.03, finish="Gem", smooth=False))
    kit.horned_t(it, gold("mark"), 0.029, -0.0042, 0.0016, R - 0.004)
    for side in (-1, 1):
        points = [(0, -0.005), (0.0028, 0), (0, 0.004), (-0.0028, 0)]
        it.add(kit.place(kit.prism(points, -0.0052, -0.004, bevel=0.0004, segments=1),
                         Matrix.Translation(V((side * 0.012, 0, R - 0.008)))), gold("spark"))
    for k in range(6):
        a = math.pi / 2 + k * math.pi / 3
        centre = V((R * 0.93 * math.cos(a), -0.0052, R + R * 0.93 * math.sin(a)))
        socket = Matrix.Translation(centre) @ Matrix.Rotation(math.pi / 2, 4, "X")
        it.add(kit.place(torus(0.0022, 0.00046, 12, 5), socket), gold("socket"))
        it.add(kit.sphere(centre, (0.0021, 0.0018, 0.0021), (10, 6)),
               Paint("stud", WHITE, "8ab9e4", "ffffff", mottle=0.02, sun=0.04, finish="Gem"))
    it.add(kit.box(V((0, 0.0036, R + 0.006)), (0.03, 0.0022, 0.0035), bevel=0.0008, segments=1), gold("pin"))


BUILDERS = {  # id: (builder, colour texture size)
    "potion": (potion, 1024),
    "big-potion": (big_potion, 1024),
    "wake-up-berry": (wake_up_berry, 1024),
    "lucky-charm": (lucky_charm, 1024),
    "coin": (coin, 512),
    "badge-1": (badge, 512),
}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="assets/items")
    p.add_argument("--blend-dir", default=None)
    p.add_argument("--only", default="")
    a = p.parse_args(argv)
    blend_dir = a.blend_dir or tempfile.mkdtemp(prefix="tt-items-")
    ids = [i for i in a.only.split(",") if i] or list(BUILDERS)
    for item_id in ids:
        fn, size = BUILDERS[item_id]
        kit.clean_scene()
        it = kit.Item(item_id)
        fn(it)
        body = it.join()
        kit.bake(body, it.paints, item_id, size, blend_dir)
        # Warm metal still needs diffuse colour in the shop's small, evenly lit viewport.
        for mat in body.data.materials:
            bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            if mat.name == "M_Gold":
                bsdf.inputs["Metallic"].default_value = 0.38
                bsdf.inputs["Roughness"].default_value = 0.30
            elif mat.name == "M_Glass":
                bsdf.inputs["Alpha"].default_value = 0.24
                bsdf.inputs["Base Color"].default_value = kit.hexc("83c7ef")
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(blend_dir), item_id + ".blend"))
        kit.export(body, os.path.join(a.out, item_id + ".glb"))
        tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
        dims = body.dimensions
        print(f"ITEM {item_id}: {tris} triangles, {dims.x:.3f} x {dims.y:.3f} x {dims.z:.3f} m, "
              f"{len(body.data.materials)} materials")


main()
