"""Parts and paint for the nature titans (Mossling, Thornbeast, Grovecolossus, Pebblump, Boulderback,
Vinelet), on top of titan_kit.py.

Moss, bark and stone paint for the baked body (`moss`, `bark`, `stone`), eyes with a white
(`white_eye`), and the hard parts the cards show: flowers, an acorn, a sprout of two leaves, leaf
clusters, thorns, mushrooms, vines along the skin. Front faces -Y, +X is the titan's own left, as in
titan_kit. The recipe is docs/titan-bar.md.
"""

import math
from typing import Callable

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import titan_kit as k

Point = Vector | tuple  # a point or a direction, in metres
Weight = bpy.types.NodeSocket | float  # a shader mask socket (0..1), or a plain share


# ---- paint --------------------------------------------------------------------------------------
def moss(sh: k.Shader, weight: Weight, size: float, light: tuple, dark: tuple, depth: float = 0.0015) -> None:
    """Moss on the skin: soft clumps (one per voronoi cell of `size` metres) that bulge and catch the
    light on top (`light`) with dark gaps between them (`dark`), and a fine fuzz over all of it, so it
    reads as moss and not as a flat green or as balls. weight is a socket (0..1) or 1.0."""
    w = weight if not isinstance(weight, (int, float)) else sh.value(weight)
    p = sh.scaled_pos(1.0 / size)
    cell = sh.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="F1")
    cell.inputs["Randomness"].default_value = 1.0
    sh.link(p, cell.inputs["Vector"])
    warp = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    warp.inputs["Detail"].default_value = 6.0
    sh.link(sh.scaled_pos(1.0 / (size * 0.35)), warp.inputs["Vector"])
    # a clump: high at its cell's middle, falling off ragged (noise eats its edge)
    d = sh.math("ADD", cell.outputs["Distance"], sh.math("MULTIPLY", sh.math("SUBTRACT", warp.outputs["Fac"], 0.5), 0.5))
    clump = sh.ramp(d, 0.15, 0.75, 1.0, 0.0)
    gap = sh.math("MULTIPLY", sh.ramp(d, 0.55, 0.95), w)
    top = sh.math("MULTIPLY", sh.ramp(clump, 0.35, 1.0), w)
    sh.colour = sh.mix(sh.colour, dark, sh.math("MULTIPLY", gap, 0.5))
    sh.colour = sh.mix(sh.colour, light, sh.math("MULTIPLY", top, 0.2))
    sh.add_height(sh.math("MULTIPLY", clump, w), depth)
    sh.noise(w, size=size * 0.12, amount=0.14, depth=depth * 0.25)  # the fuzz


def bark(sh: k.Shader, weight: Weight, size: float, dark: float, depth: float, stretch: float = 6.0) -> None:
    """Bark: long grooves running up the wood (bands of a wave texture, wavy from noise, `size`
    metres apart, `stretch` times longer than wide), dark in the grooves (`dark`, 0..1) and raised
    between them."""
    w = weight if not isinstance(weight, (int, float)) else sh.value(weight)
    p = sh.scaled_pos((1.0 / size, 1.0 / size, 1.0 / (size * stretch)))
    warp = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    warp.inputs["Detail"].default_value = 3.0
    sh.link(p, warp.inputs["Vector"])
    x = sh.node("ShaderNodeSeparateXYZ")
    sh.link(p, x.inputs[0])
    # rings round the trunk from x and y (grooves run along z), wobbled by the noise
    ang = sh.math("ADD", sh.math("ADD", x.outputs[0], sh.math("MULTIPLY", x.outputs[1], 0.7)),
                  sh.math("MULTIPLY", warp.outputs["Fac"], 2.2))
    band = sh.math("PINGPONG", ang, 0.5)  # 0 in a groove, 0.5 between
    groove = sh.ramp(band, 0.04, 0.2, 1.0, 0.0)
    gw = sh.math("MULTIPLY", groove, w)
    sh.colour = sh.mix(sh.colour, sh.grey(sh.math("SUBTRACT", 1.0, sh.math("MULTIPLY", gw, dark))), 1.0, "MULTIPLY")
    sh.add_height(sh.math("MULTIPLY", sh.math("SUBTRACT", sh.math("MULTIPLY", sh.ramp(band, 0.1, 0.5), 0.5), groove), w), depth)
    sh.noise(w, size=size * 0.6, amount=0.12, stretch=(1.0, 1.0, 1.0 / stretch))


def stone(sh: k.Shader, weight: Weight, size: float, dark: float, depth: float) -> None:
    """Rock skin: facets with thin dark cracks between them (voronoi cells of `size` metres) and a
    speckle, so a stone part of the body reads as stone, not as fur."""
    sh.scales(weight, size=size, dark=dark, depth=depth, jitter=0.18, groove=0.05)
    sh.noise(weight, size=size * 0.08, amount=0.1)


# ---- eyes ---------------------------------------------------------------------------------------
def white_eye(bvh: BVHTree, head: Vector, out: Point, mats: dict, s: int, size: tuple, iris: float = 0.72, white: str = "M_White",
              iris_mat: str = "M_Iris", ring: str = "M_IrisRing", outline: str = "M_Dark", outline_width: float = 0.004,
              sink: float = 0.01, look: tuple = (0.0, 0.0)) -> list:
    """A big cartoon eye with a white (the cards of Pebblump, Mossling, Vinelet): a white dome on the
    skin where a ray from `head` towards `out` leaves it, `size` (half width, half height); a
    titan_kit.cartoon_eye on the white (iris `iris` of the white's size, dark ring at its top, pupil,
    catch lights); and a dark outline round the white's top on the skin. `look` shifts the iris
    (shares of the white's half sizes: +x to the titan's own side, +y up). Returns the parts,
    labelled "<Left|Right> eye" in group "Eyes"."""
    loc, nrm = k.surface(bvh, head, out)
    rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    sx_, sy_ = size
    depth = sx_ * 0.5
    centre = loc - nrm * sink
    e = {"label": f"{k.side(s)} eye", "group": "Eyes", "smooth": True}
    wb = k.ellipsoid(centre, Vector((sx_, sy_, depth)), (22, 11), rot)
    wbvh = _bvh_of(wb)
    parts = [k.part(f"White{s}", wb, mats[white], **e)]
    lateral = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
    upward = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
    aim = nrm + lateral * (look[0] * 0.9) + upward * (look[1] * 0.9)
    parts += k.cartoon_eye(wbvh, centre, aim, mats, s, size=(sx_ * iris, sy_ * iris), iris=iris_mat, lid=ring,
                           lid_width=sx_ * 0.05, tag="W", sink=sx_ * 0.06, blink=False)
    line, radii = [], []
    for i in range(11):
        a = math.radians(175 - 170 * i / 10)
        hit, hn = k.surface(bvh, head, loc + (lateral * math.cos(a) * sx_ * 1.04 + upward * math.sin(a) * sy_ * 1.04) - Vector(head))
        line.append(hit + hn * 0.0015)
        radii.append(outline_width * (0.55 + 0.6 * math.sin(a)))
    parts.append(k.part(f"EyeLine{s}", k.tube(line, radii, 8), mats[outline], **e))
    return parts


def _bvh_of(bm: bmesh.types.BMesh) -> BVHTree:
    return BVHTree.FromBMesh(bm)


# ---- plant parts --------------------------------------------------------------------------------
def flower(centre: Point, normal: Point, radius: float, mats: dict, petal: str, heart: str, name: str, label: str, group: str = "",
           petals: int = 5, cup: float = 0.35, twist: float = 0.0, steps: int = 5) -> list:
    """A flower: `petals` rounded petals round a heart, opening like a shallow cup (`cup`, 0 flat,
    1 a tulip) facing `normal`, `radius` metres across each petal's length. Returns the parts."""
    n = Vector(normal).normalized()
    m = k.frame_to(n, Vector(centre))
    parts = []
    bm = bmesh.new()
    for i in range(petals):
        a = 2 * math.pi * i / petals + twist
        d = Vector((math.cos(a), math.sin(a), 0))
        out = (m.to_3x3() @ (d + Vector((0, 0, cup)))).normalized()
        base = Vector(centre) + m.to_3x3() @ (d * radius * 0.12)
        b = k.leaf(base, out, n, radius, radius * 0.75, curl=-0.1, fold=0.35, steps=steps, thickness=radius * 0.05)
        merge(bm, b)
    parts.append(k.part(f"{name}Petals", bm, mats[petal], smooth=True, label=label, group=group))
    parts.append(k.part(f"{name}Heart", k.ellipsoid(Vector(centre) + n * radius * 0.06, Vector((radius * 0.28,) * 2 + (radius * 0.18,)),
                                                     (10, 5), m.to_3x3()), mats[heart], smooth=True, label=label, group=group))
    return parts


def merge(into: bmesh.types.BMesh, other: bmesh.types.BMesh) -> None:
    me = bpy.data.meshes.new("_tmp")
    other.to_mesh(me)
    other.free()
    into.from_mesh(me)
    bpy.data.meshes.remove(me)


def leaves(items: list, mats: dict, mat: str, name: str, label: str, group: str = "", thickness: float = 0.006,
           steps: int = 7, vein: str = "") -> object:
    """Several leaves as one part: items = [(base, direction, normal, length, width, curl, fold)].
    With `vein` (a material), each leaf is veined_leaf: a pale mid-rib in that material on top."""
    bm = bmesh.new()
    for base, d, nrm, length, width, curl, fold in items:
        if vein:
            merge(bm, veined_leaf(base, d, nrm, length, width, curl=curl, fold=fold, steps=steps, thickness=thickness))
        else:
            merge(bm, k.leaf(base, d, nrm, length, width, curl=curl, fold=fold, steps=steps, thickness=thickness))
    ob = k.part(name, bm, mats[mat], smooth=True, label=label, group=group)
    if vein:
        ob.data.materials.append(mats[vein])  # material slot 1: the mid-ribs
    return ob


VEIN = 0.09  # a mid-rib's half width, as a share of the leaf's half width


def veined_leaf(base: Point, direction: Point, normal: Point, length: float, width: float, curl: float = 0.15,
                fold: float = 0.25, steps: int = 6, thickness: float = 0.008) -> bmesh.types.BMesh:
    """A broad leaf like titan_kit.leaf (pointed at both ends, widest at 40 %, folded along its mid-rib,
    curling back), with a narrow strip down the top of its mid-rib on material slot 1, so a pale vein
    reads on it (Vinelet's leaf hands). A closed thin solid."""
    d = Vector(direction).normalized()
    nrm = Vector(normal)
    nrm = (nrm - d * nrm.dot(d)).normalized()
    across = d.cross(nrm)
    cols = (-1.0, -0.5, -VEIN, VEIN, 0.5, 1.0)
    bm = bmesh.new()
    top, bot = [], []
    for i in range(steps + 1):
        t = i / steps
        half = width * 0.5 * math.sin(math.pi * t ** 0.8)
        centre = Vector(base) + d * (length * t) + nrm * (curl * length * t * t)
        ps = [centre + across * (a * half) + nrm * (fold * half * abs(a) ** 1.5) for a in cols]
        top.append([bm.verts.new(p + nrm * thickness * 0.5) for p in ps])
        bot.append([bm.verts.new(p - nrm * thickness * 0.5) for p in ps])
    last = len(cols) - 1
    for i in range(steps):
        for j in range(last):
            f = bm.faces.new((top[i][j], top[i][j + 1], top[i + 1][j + 1], top[i + 1][j]))
            f.material_index = 1 if j == 2 and i < steps - 1 else 0
            bm.faces.new((bot[i + 1][j], bot[i + 1][j + 1], bot[i][j + 1], bot[i][j]))
        for j, flip in ((0, True), (last, False)):  # the two edges
            q = (top[i][j], top[i + 1][j], bot[i + 1][j], bot[i][j])
            bm.faces.new(q[::-1] if flip else q)
    for i, flip in ((0, True), (steps, False)):  # the two ends
        for j in range(last):
            q = (top[i][j], top[i][j + 1], bot[i][j + 1], bot[i][j])
            bm.faces.new(q if flip else q[::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=thickness * 0.02 + 1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def stem(points: list, radius: float, tip: float, mats: dict, mat: str, name: str, label: str, group: str = "") -> object:
    """A stem or vine: a tube along points, thinning from `radius` to `tip`."""
    n = len(points)
    if n < 2:
        raise RuntimeError(f"stem '{name}': a stem needs 2 points or more (got {n})")
    radii = [radius + (tip - radius) * i / (n - 1) for i in range(n)]
    return k.part(name, vine_tube(points, radii, 8), mats[mat], smooth=True, label=label, group=group)


def curl_points(start: Point, along: Point, up: Point, length: float, turns: float, steps: int = 18, shrink: float = 0.75) -> list:
    """A curling vine tip: a spiral in the plane of `along` and `up` that winds `turns` times, its
    radius shrinking by `shrink` (Vinelet's tail)."""
    if turns <= 0 or steps < 1:
        raise RuntimeError(f"curl_points: turns must be above 0 and steps 1 or more (got {turns}, {steps})")
    a, u = Vector(along).normalized(), Vector(up).normalized()
    pts = [Vector(start)]
    r0 = length / (2 * math.pi * turns * (1 - shrink * 0.5))
    centre = Vector(start) + u * r0
    for i in range(1, steps + 1):
        t = i / steps
        ang = -math.pi / 2 + 2 * math.pi * turns * t
        r = r0 * (1 - shrink * t)
        pts.append(centre + a * (r * math.cos(ang)) + u * (r * math.sin(ang)))
    return pts


def thorn(base: Point, direction: Point, length: float, radius: float, curl: float = 0.2) -> bmesh.types.BMesh:
    """A thorn: a cone of rings bending back a little at its tip (titan_kit.claw with rings)."""
    return k.claw(Vector(base), Vector(direction).normalized(), length, radius, curl=curl, rings=5)


def acorn(centre: Point, axis: Point, length: float, mats: dict, nut: str, cap: str, stalk: str, name: str, label: str,
          group: str = "") -> list:
    """An acorn: a nut `length` long along `axis` (from the cap to the tip), a scaly cap over its top
    third with a rim, a little stalk. Returns the parts."""
    a = Vector(axis).normalized()
    m = k.frame_to(-a, Vector((0, 0, 0))).to_3x3()  # local +Z points to the cap
    c = Vector(centre)
    r = length * 0.38
    bm = k.ellipsoid(Vector((0, 0, 0)), Vector((r, r, length * 0.5)), (24, 14))
    for v in bm.verts:  # pointed at the tip, full under the cap
        t = -v.co.z / (length * 0.5)
        if t > 0:
            v.co.x *= 1 - 0.35 * t ** 2
            v.co.y *= 1 - 0.35 * t ** 2
    bmesh.ops.transform(bm, matrix=m.to_4x4(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=c, verts=bm.verts)
    parts = [k.part(f"{name}Nut", bm, mats[nut], smooth=True, label=label, group=group)]
    capc = c - a * length * 0.22
    cbm = k.ellipsoid(Vector((0, 0, 0)), Vector((r * 1.1, r * 1.1, length * 0.26)), (24, 10))
    for v in cbm.verts:
        v.co.z = max(v.co.z, -length * 0.02)  # a cup open towards the nut
    bmesh.ops.transform(cbm, matrix=m.to_4x4(), verts=cbm.verts)
    bmesh.ops.translate(cbm, vec=capc, verts=cbm.verts)
    parts.append(k.part(f"{name}Cap", cbm, mats[cap], smooth=False, label=label, group=group))
    top = capc - a * length * 0.24
    parts.append(stem([top + a * 0.01, top - a * length * 0.14 + m @ Vector((length * 0.04, 0, 0))], length * 0.05, length * 0.035,
                      mats, stalk, f"{name}Stalk", label, group))
    return parts


def mushroom(base: Point, up: Point, height: float, mats: dict, cap: str, stalk: str, name: str, label: str, group: str = "") -> list:
    """A little mushroom: a stalk and a domed cap (Grovecolossus's arms)."""
    u = Vector(up).normalized()
    m = k.frame_to(u, Vector((0, 0, 0))).to_3x3()
    b = Vector(base)
    parts = [stem([b - u * height * 0.2, b + u * height * 0.85], height * 0.13, height * 0.11, mats, stalk, f"{name}Stalk", label, group)]
    cbm = k.ellipsoid(Vector((0, 0, 0)), Vector((height * 0.5, height * 0.5, height * 0.3)), (16, 8))
    for v in cbm.verts:
        v.co.z = max(v.co.z, -height * 0.04)
    bmesh.ops.transform(cbm, matrix=m.to_4x4(), verts=cbm.verts)
    bmesh.ops.translate(cbm, vec=b + u * height * 0.8, verts=cbm.verts)
    parts.append(k.part(f"{name}Cap", cbm, mats[cap], smooth=True, label=label, group=group))
    return parts


def rot_about(axis: Point, degrees: float) -> Matrix:
    return Matrix.Rotation(math.radians(degrees), 3, Vector(axis))


def leaf_cap(centre: Point, half: Point, mats: dict, mat: str, name: str, label: str, group: str = "", back: float = 55.0,
             front: float = 80.0, spread: float = 75.0, lift: float = 0.012, flare: float = 0.12,
             thickness: float = 0.01, rows: int = 14, cols: int = 9, bvh: BVHTree | None = None) -> object:
    """A big leaf worn as a cap over a round head (Mossling's): a leaf outline wrapped over the
    ellipsoid `half` at `centre` (lifted `lift` off it), from `back` degrees behind the top to
    `front` degrees in front of it (past the brow), widest at 40 % where it reaches `spread` degrees
    down each side, its edges flaring out by `flare` of the radius like a real leaf's. With `bvh`
    (the body's), each point sits `lift` off the skin itself (rays from `centre`), so the cap hugs the
    head. A closed thin solid, `thickness` thick."""
    c, h = Vector(centre), Vector(half)
    bm = bmesh.new()
    grid = []
    for i in range(rows + 1):
        t = i / rows
        th = math.radians(-back + (back + front) * t)  # + towards the front (-Y)
        w = math.radians(spread) * math.sin(math.pi * (0.03 + 0.94 * t) ** 0.8)  # never zero: no collapsed rows
        row = []
        for j in range(cols):
            a = -1.0 + 2.0 * j / (cols - 1)
            ph = a * w
            d = Vector((math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th) * math.cos(ph)))
            r = 1.0 + flare * abs(a) ** 2.5
            if bvh is not None:  # on the head's own skin
                p, n = k.surface(bvh, c, Vector((d.x * h.x, d.y * h.y, d.z * h.z)))
                p = p + (p - c) * (r - 1.0)
            else:
                p = c + Vector((d.x * h.x, d.y * h.y, d.z * h.z)) * r
                n = Vector((d.x / h.x, d.y / h.y, d.z / h.z)).normalized()
            p = p + n * lift
            row.append((bm.verts.new(p + n * thickness * 0.5), bm.verts.new(p - n * thickness * 0.5)))
        grid.append(row)
    for i in range(rows):
        for j in range(cols - 1):
            bm.faces.new((grid[i][j][0], grid[i][j + 1][0], grid[i + 1][j + 1][0], grid[i + 1][j][0]))
            bm.faces.new((grid[i + 1][j][1], grid[i + 1][j + 1][1], grid[i][j + 1][1], grid[i][j][1]))
    for i in range(rows):
        for j in (0, cols - 1):
            bm.faces.new((grid[i][j][0], grid[i + 1][j][0], grid[i + 1][j][1], grid[i][j][1]))
    for i in (0, rows):
        for j in range(cols - 1):
            bm.faces.new((grid[i][j][0], grid[i][j + 1][0], grid[i][j + 1][1], grid[i][j][1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=thickness * 0.05)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return k.part(name, bm, mats[mat], smooth=True, label=label, group=group)


def cap_point(centre: Point, half: Point, along: float, across: float, out: float, back: float = 55.0, front: float = 80.0,
              bvh: BVHTree | None = None) -> Vector:
    """A point on a leaf_cap's dome: `along` 0..1 from its back to its front, `across` in degrees
    to the side, `out` metres off the dome (a mid-rib, a sprout's root)."""
    c, h = Vector(centre), Vector(half)
    th = math.radians(-back + (back + front) * along)
    ph = math.radians(across)
    d = Vector((math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th) * math.cos(ph)))
    if bvh is not None:
        p, n = k.surface(bvh, c, Vector((d.x * h.x, d.y * h.y, d.z * h.z)))
        return p + n * out
    n = Vector((d.x / h.x, d.y / h.y, d.z / h.z)).normalized()
    return c + Vector((d.x * h.x, d.y * h.y, d.z * h.z)) + n * out


def ride_chain(ob: bpy.types.Object, chain: list, blend: float = 0.03) -> None:
    """Weights a long hard part (a tail vine, an arm vine) to a chain of bones, so it bends with
    them instead of riding one: chain = [(bone, head, tail), ...] root first. Each vertex follows the
    bone segment nearest to it, blended with its neighbour over `blend` metres round each joint."""
    from mathutils.geometry import intersect_point_line

    if not chain or blend <= 0:
        raise RuntimeError(f"ride_chain '{ob.name}': needs bones in the chain and a blend above 0 (got {len(chain)}, {blend})")

    def dist(p, a, b):
        q, t = intersect_point_line(p, Vector(a), Vector(b))
        t = min(1.0, max(0.0, t))
        return (p - (Vector(a) + (Vector(b) - Vector(a)) * t)).length

    for v in ob.data.vertices:
        d = [dist(v.co, h, t) for _, h, t in chain]
        i = min(range(len(chain)), key=lambda j: d[j])
        weights = {chain[i][0]: 1.0}
        for j in (i - 1, i + 1):
            if 0 <= j < len(chain):
                share = max(0.0, 1.0 - (d[j] - d[i]) / blend) * 0.5
                if share > 0:
                    weights[chain[j][0]] = share
        total = sum(weights.values())
        for name, w in weights.items():
            group = ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)
            group.add([v.index], w / total, "REPLACE")


def smooth_path(points: list, per: int = 4) -> list:
    """A Catmull-Rom curve through points, `per` points per span (a vine that bends smoothly)."""
    pts = [Vector(p) for p in points]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(0, i - 1)], pts[i], pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        for j in range(per):
            t = j / per
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


def vine_tube(points: list, radius: float | list, sides: int = 8) -> bmesh.types.BMesh:
    """A round tube along points like titan_kit.tube, but its rings are carried along the curve
    without twisting (parallel transport), so a vine that winds up and down (a spiral, a curl)
    never pinches where titan_kit.tube switches its up direction. Capped at both ends."""
    pts = [Vector(p) for p in points]
    count = len(pts)
    if count < 2 or any((pts[i + 1] - pts[i]).length < 1e-6 for i in range(count - 1)):
        raise RuntimeError(f"vine_tube: needs 2 points or more, no two in a row at the same place (got {count})")
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * count
    tangents = []
    for i in range(count):
        d = pts[min(count - 1, i + 1)] - pts[max(0, i - 1)]
        tangents.append(d.normalized())
    ref = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    u = (ref - tangents[0] * ref.dot(tangents[0])).normalized()
    bm = bmesh.new()
    rings = []
    for i in range(count):
        t = tangents[i]
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        rings.append([bm.verts.new(pts[i] + (u * math.cos(2 * math.pi * j / sides) + v * math.sin(2 * math.pi * j / sides)) * radii[i])
                      for j in range(sides)])
    for i in range(count - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(sides):
            bm.faces.new((r0[j], r0[(j + 1) % sides], r1[(j + 1) % sides], r1[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def pin_region(body: bpy.types.Object, share_fn: Callable[[Vector], float], bone: str) -> int:
    """Hands a region of the skin to one bone after the heat weights (Boulderback's boulder rides the
    chest, so a raised arm never drags it): share_fn(co) gives 0..1 per vertex; that share of the
    vertex's weight moves to `bone`, the rest keeps its heat weights. Returns the vertices changed."""
    groups = body.vertex_groups
    target = groups.get(bone) or groups.new(name=bone)
    changed = 0
    for v in body.data.vertices:
        f = min(1.0, share_fn(v.co))
        if f <= 0.0:
            continue
        changed += 1
        for g in v.groups:
            if g.group != target.index:
                g.weight *= (1.0 - f)
        old = next((g.weight for g in v.groups if g.group == target.index), 0.0)
        target.add([v.index], old * (1.0 - f) + f, "REPLACE")
    return changed


def ride_heaviest(body: bpy.types.Object, parts: list) -> dict:
    """Makes each hard part ride one bone rigidly (Thornbeast's thorns and plates), so it never bends
    with the skin: the bone that carries most of the body under the whole part (the body weights at
    each of its vertices, summed). Returns {part name: bone}."""
    kd = KDTree(len(body.data.vertices))
    for v in body.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()
    out = {}
    for ob in parts:
        votes: dict = {}
        for v in ob.data.vertices:
            for bone, w in k.weights_of(body, kd, v.co).items():
                votes[bone] = votes.get(bone, 0.0) + w
        if not votes:
            raise RuntimeError(f"{ob.name}: the body under it has no bone weights")
        out[ob.name] = max(votes, key=votes.get)
        k.ride(ob, {out[ob.name]: 1.0})
    return out


def drop_bones(ob: bpy.types.Object, prefixes: tuple, fallback: str) -> int:
    """Takes the weight of the bones whose names start with `prefixes` off a skinned part, the rest
    sharing it (Mossling's strap leaves the arm to the shoulder and torso); a vertex left with no
    weight rides `fallback` (a bone of the rig). Returns the vertices changed."""
    names = {g.index: g.name for g in ob.vertex_groups}
    changed = 0
    for v in ob.data.vertices:
        weights = {names[g.group]: g.weight for g in v.groups if g.weight > 0.0}
        kept = {n: w for n, w in weights.items() if not n.startswith(prefixes)}
        if len(kept) == len(weights):
            continue
        changed += 1
        total = sum(kept.values())
        kept = {n: w / total for n, w in kept.items()} if total > 0.0 else {fallback: 1.0}
        for index in [g.group for g in v.groups]:  # the indices first: removing changes v.groups
            ob.vertex_groups[index].remove([v.index])
        for n, w in kept.items():
            group = ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)
            group.add([v.index], w, "REPLACE")
    return changed


def grin(bvh: BVHTree, inside: Point, out: Point, mats: dict, width: float, height: float, teeth: tuple = (6, 5), mouth: str = "M_Mouth",
         tooth: str = "M_Tooth", lip: str = "M_Dark", lip_width: float = 0.005, curl: float = 0.3) -> list:
    """A wide, smug grin showing its teeth (Boulderback's, Thornbeast's): a dark opening `width` by
    `height` (half sizes) laid on the skin where a ray from `inside` towards `out` leaves it, rows of
    square-ish tooth tiles over it (teeth[0] on top, teeth[1] below) with dark gaps between them, so
    the teeth read at fight size (titan_kit's pointed cones read as specks there), and a lip line
    curling up past the corners. Returns the parts, labelled "Mouth"."""
    loc, nrm = k.surface(bvh, inside, out)
    rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    lateral = (Vector((1, 0, 0)) - nrm * nrm.x).normalized()
    up = nrm.cross(lateral).normalized()
    if up.z < 0:
        up = -up
    m = {"label": "Mouth", "smooth": True}
    opening = k.ellipsoid(loc, Vector((width, height, 0.01)), (24, 10), rot)
    k.on_skin(bvh, inside, opening, nrm, front=0.004, back=-0.006)
    parts = [k.part("Mouth", opening, mats[mouth], **m)]
    tb = bmesh.new()
    for row, count in ((1, teeth[0]), (-1, teeth[1])):
        span = width * (0.86 if row > 0 else 0.7)
        for i in range(count):
            a = -1.0 + 2.0 * (i + 0.5) / count
            rim = math.sqrt(max(0.05, 1.0 - (a * span / width) ** 2))
            half = Vector((span / count * 0.76, height * 0.42 * rim, 0.01))
            c = loc + lateral * (a * span) + up * (row * height * 0.5 * rim)
            t = k.ellipsoid(c, half, (8, 4), rot)
            for v in t.verts:  # squarer: flatten the tile's rounded ends a little
                rel = v.co - c
                v.co = c + rel * (1.0 + 0.25 * (1.0 - abs(rel.normalized().dot(nrm))))
            k.on_skin(bvh, inside, t, nrm, front=0.009, back=-0.0025)  # clear of the skin and the opening by 2 mm or more
            merge(tb, t)
    parts.append(k.part("Teeth", tb, mats[tooth], **m))
    line = []
    for i in range(13):
        a = -1.12 + 2.24 * i / 12
        target = loc + lateral * (a * width) + up * (height * 0.9 * math.sqrt(max(0.0, 1 - min(1.0, abs(a)) ** 2))
                                                     + curl * height * max(0.0, abs(a) - 0.85) * 6)
        hit, _ = k.surface(bvh, inside, target - Vector(inside))
        line.append(hit)
    parts.append(k.part("GrinLine", k.tube(line, lip_width, 6), mats[lip], **m))
    return parts
