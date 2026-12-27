"""What Mossling wears: the leaf hat, the sprout on it, the acorn on its back and the two straps (build_mossling.py joins hat,
sprout and acorn into one object with a picture of its own; the straps stay apart). Metres; front faces -Y, +X is its own left.

Closed meshes, smooth-shaded, their triangles spent where the outline turns. The sprout stands on the hat, the straps lie on the finished soft body.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mossling_shape as shape  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402


# Radius and height halfway through the leaf, then how much of the brim and its two upturned ears to take.
_DOME = (
    (0.000, 0.605, 0.00, 0.00), (0.043, 0.599, 0.00, 0.00), (0.082, 0.582, 0.01, 0.02),
    (0.116, 0.560, 0.06, 0.09), (0.142, 0.540, 0.17, 0.23), (0.161, 0.513, 0.32, 0.39),
    (0.175, 0.487, 0.51, 0.55), (0.186, 0.467, 0.70, 0.69), (0.197, 0.457, 0.86, 0.83),
    (0.209, 0.457, 1.00, 1.00),
)
# Alternating tips and hollows, front to back. The far corner stands much higher on the card.
_BRIM = (
    (0.226, 0.511), (0.196, 0.503), (0.228, 0.482), (0.212, 0.486), (0.240, 0.448),
    (0.212, 0.458), (0.222, 0.454), (0.190, 0.487), (0.213, 0.480), (0.195, 0.495),
)
_HALF_LEAF, _HALF_RIM = 0.0066, 0.004  # half its thickness at the crown and at the rim
_LIP = len(_DOME) - 1


def _leaf_centre(u: float, row: int) -> Vector:
    radius, z, flare, curl = _DOME[row]
    i = min(int(abs(u) / 20), len(_BRIM) - 2)
    blend = k.smoothstep(i, i + 1, abs(u) / 20)
    rim, height = Vector(_BRIM[i]).lerp(Vector(_BRIM[i + 1]), blend)
    ear = k.smoothstep(55, 0, abs(abs(u) - 80))
    angle = math.radians(u)
    pillows = math.sin(4.5 * angle) ** 2 * math.sin(math.pi * (row / _LIP) ** 1.6)
    radius += flare * (rim - _DOME[-1][0]) + 0.004 * pillows
    z += flare * (height - _DOME[-1][1]) + 0.005 * pillows
    z += curl * ear * (0.04 if u < 0 else 0.008) - 0.005 * flare * math.sin(2 * angle)
    z += 0.007 * flare * math.sin(5 * angle + 0.8) * k.smoothstep(150, 105, abs(u))  # no two waves alike; the back stays clear of the acorn
    angle += 0.32 * (1 - row / _LIP) * math.sin(angle)
    return Vector((radius * math.sin(angle), -0.94 * radius * math.cos(angle) - 0.005, z))


def _leaf_section(u: float, row: int, roll: float = 0.0) -> Vector:
    """Follow a meridian of the dome, rolling round the lip from the upper face (0) to the underside (pi)."""
    centre = _leaf_centre(u, row)
    tangent = (_leaf_centre(u, min(_LIP, row + 1)) - _leaf_centre(u, row - 1)).normalized()
    normal = Vector((tangent.x, tangent.y, 0)).normalized() * -tangent.z
    normal.z = tangent.xy.length
    return centre + (_HALF_LEAF + (_HALF_RIM - _HALF_LEAF) * row / _LIP) * (math.cos(roll) * normal + math.sin(roll) * tangent)


def hat_point(u: float, v: float) -> Vector:
    """Upper surface from crown (v=0) to brim (v=1). Midrib at u=0 (front) and ±180 (back),
    side veins at ±40, ±80, ±120 and ±160 degrees, positive to Mossling's left."""
    row = v * _LIP
    i = min(int(row), _LIP - 1)
    a = _leaf_section(u, i) if i else Vector((0, -0.005, _DOME[0][1] + _HALF_LEAF))
    return a.lerp(_leaf_section(u, i + 1), row - i)


def hat(mat) -> bpy.types.Object:
    """One cushioned leaf, folded down over the brow and flicked up at both sides."""
    bm = bmesh.new()
    angles = range(-180, 180, 6)
    top = bm.verts.new(hat_point(0, 0))
    bottom = bm.verts.new(top.co - Vector((0, 0, 2 * _HALF_LEAF)))
    rows = [(i, 0) for i in range(1, _LIP + 1)]
    rows += [(_LIP, math.pi / 3), (_LIP, 2 * math.pi / 3)]
    rows += [(i, math.pi) for i in range(_LIP, 0, -1)]
    rings = [[bm.verts.new(_leaf_section(u, i, roll)) for u in angles] for i, roll in rows]
    for j in range(len(angles)):
        bm.faces.new((top, rings[0][j - 1], rings[0][j]))
        for a, b in zip(rings, rings[1:]):
            bm.faces.new((a[j - 1], b[j - 1], b[j], a[j]))
        bm.faces.new((bottom, rings[-1][j], rings[-1][j - 1]))
    return k.part("Leaf hat", bm, mat, smooth=True, label="Leaf hat", group="Leaves")


# ---- the sprout ------------------------------------------------------------------------------
def _rings(bm: bmesh.types.BMesh, rings: list) -> None:
    """Closes rings of points (each a list of Vectors, the same count) into one skin, a point at each end."""
    rows = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for j in range(n):
            bm.faces.new((a[j - 1], a[j], b[j], b[j - 1]))
    for row, turn in ((rows[0], 1), (rows[-1], -1)):
        tip = bm.verts.new(sum((v.co for v in row), Vector()) / n)
        for j in range(n):
            bm.faces.new((tip, row[j], row[j - 1])[::turn])


def _bend(points: list, t: float) -> Vector:
    """A smooth curve through `points` (Catmull-Rom) at t, 0 to 1."""
    x = t * (len(points) - 1)
    i = min(int(x), len(points) - 2)
    p0, p1, p2, p3 = (Vector(points[min(max(j, 0), len(points) - 1)]) for j in range(i - 1, i + 3))
    u = x - i
    return 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)


def _seed_leaf(bm: bmesh.types.BMesh, spine: list, over: Vector, width: float, thick: float, steps: int = 12, sides: int = 12) -> None:
    """A plump leaf along `spine`, its upper face towards `over`: cupped, its middle crease pressed in, its edge round."""
    rings = []
    for i in range(steps + 1):
        t = i / steps
        at, way = _bend(spine, t), (_bend(spine, min(1.0, t + 0.02)) - _bend(spine, max(0.0, t - 0.02))).normalized()
        up = (over - way * over.dot(way)).normalized()
        across = way.cross(up)
        half = width / 2 * max(0.07, math.sin(math.pi * min(1.0, 0.06 + 0.93 * t) ** 0.8)) ** 0.75
        deep = thick / 2 * min(1.0, 0.45 + half / width * 1.3)
        ring = []
        for j in range(sides):
            c, s = math.cos(2 * math.pi * j / sides), math.sin(2 * math.pi * j / sides)
            crease = 0.55 * deep * math.exp(-(c / 0.3) ** 2) if s > 0 else 0.0
            ring.append(at + across * (half * c) + up * (deep * s * (1 - 0.35 * c * c) - crease + 0.22 * half * c * c))
        rings.append(ring)
    _rings(bm, rings)


def sprout(hat_object: bpy.types.Object, mat) -> bpy.types.Object:
    """A short bent stem out of the hat's crown and two round leaves in a loose V, the one on its left the bigger."""
    foot = k.surface(k.body_bvh(hat_object), (0.0, 0.012, 0.7), (0, 0, -1))[0]
    stem = [foot + Vector(p) for p in ((0, 0, -0.008), (0.001, 0, 0.004), (0.004, 0.002, 0.018), (0.003, 0.002, 0.034))]
    bm = bmesh.new()
    rings = []
    for i in range(9):
        r = 0.0062 + 0.0075 * k.smoothstep(0.45, 0.0, i / 8)
        rings.append([_bend(stem, i / 8) + Vector((r * math.cos(a), r * math.sin(a), 0)) for a in (2 * math.pi * j / 10 for j in range(10))])
    _rings(bm, rings)
    top = stem[-1]
    _seed_leaf(bm, [top + Vector(p) for p in ((-0.002, 0, -0.006), (0.032, -0.004, 0.026), (0.074, -0.008, 0.05), (0.118, -0.008, 0.058))],
               Vector((-0.5, -1, 0.75)), 0.066, 0.015)
    _seed_leaf(bm, [top + Vector(p) for p in ((0.002, 0, -0.006), (-0.018, -0.004, 0.026), (-0.042, -0.008, 0.05), (-0.064, -0.008, 0.06))],
               Vector((0.5, -1, 0.5)), 0.056, 0.014)
    return k.part("Sprout", bm, mat, smooth=True, label="Sprout", group="Leaves")


# ---- the acorn -------------------------------------------------------------------------------
ACORN = Vector((0.0, 0.222))  # its axis
CAP_FROM = 0.2472  # metres up: above it the acorn is cap, below it nut
_NUT = ((0.010, 0.089), (0.030, 0.098), (0.064, 0.117), (0.096, 0.148), (0.117, 0.187), (0.125, 0.222), (0.122, 0.246))
_CAP = ((0.124, 0.2485), (0.142, 0.250), (0.150, 0.258), (0.151, 0.270), (0.146, 0.285), (0.136, 0.306), (0.117, 0.334), (0.091, 0.358),
        (0.060, 0.375), (0.034, 0.383), (0.017, 0.387))
# Radius and middle, bent back and to its left: out of the hat's way when it looks up.
_STEM = ((0.013, (0.001, 0.008, 0.395)), (0.0115, (0.007, 0.021, 0.410)), (0.012, (0.015, 0.036, 0.422)), (0.015, (0.023, 0.052, 0.430)))
_AGAINST = 0.075  # from its axis this far towards the back it carries, the acorn is pressed flatter


def acorn(mat) -> bpy.types.Object:
    """One turned outline: the nut, a step under the cap's thick rim, the cap and its bent stem; flatter against the back."""
    rings = []
    for radius, z in _NUT + _CAP:
        ring = []
        for a in (2 * math.pi * j / 28 for j in range(28)):
            roll = 1 + 0.018 * math.sin(3 * a + 0.6) * k.smoothstep(CAP_FROM, 0.26, z) * k.smoothstep(0.03, 0.12, radius)
            y = radius * roll * math.sin(a)
            y = max(y, -_AGAINST + (y + _AGAINST) * 0.5)
            ring.append(Vector((ACORN.x + radius * roll * math.cos(a), ACORN.y + y, z)))
        rings.append(ring)
    for i, (radius, at) in enumerate(_STEM):
        lean = math.radians(15 + 14 * i)
        rings.append([Vector((ACORN.x + at[0] + radius * math.cos(a), ACORN.y + at[1] + radius * math.sin(a) * math.cos(lean),
                              at[2] - radius * math.sin(a) * math.sin(lean))) for a in (2 * math.pi * j / 28 for j in range(28))])
    bm = bmesh.new()
    _rings(bm, rings)
    return k.part("Acorn", bm, mat, smooth=True, label="Acorn", group="Pack")


# ---- the straps ------------------------------------------------------------------------------
STRAP_WIDE, STRAP_THICK = 0.026, 0.010
KNOT_AT = 4  # the ring of a strap (of its 32) with the knot: behind the shoulder, where it comes out from the acorn
_LOOP = ((0.045, 0.224, 0.310), (0.097, 0.155, 0.342), (0.130, 0.085, 0.365), (0.145, 0.005, 0.368), (0.147, -0.065, 0.342),
         (0.146, -0.110, 0.296), (0.150, -0.120, 0.246), (0.163, -0.092, 0.203), (0.177, -0.020, 0.180), (0.166, 0.065, 0.178),
         (0.118, 0.145, 0.189), (0.050, 0.224, 0.202))  # from the acorn over the shoulder, through the hand, back under the arm


def _torso() -> BVHTree:
    """The pear without its arms and legs: the straps lie on it and go round the arms, not over them."""
    ob = k.metaball_mesh("Torso", [b for b in shape.body_blobs() if b[0][0] == 0.0], 0.012)
    tree = k.body_bvh(ob)
    bpy.data.objects.remove(ob)
    bpy.context.view_layer.update()  # or the removed one stays in the layer's list as None, and join_all trips over it
    return tree


def _trunk_skin(body: bpy.types.Object) -> BVHTree:
    """The skin of the trunk without the arms: measured on the hand that rests on it, a strap would lie under the skin, and show when the hand lifts."""
    first = body["arms_from"]
    return BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices[:] for p in body.data.polygons if max(p.vertices) < first])


def straps(body: bpy.types.Object, mat) -> list:
    """A flat leather band round each shoulder, lying on the moss, its ends in the acorn."""
    torso, skin = _torso(), _trunk_skin(body)
    out = []
    for s, name in ((1, "StrapL"), (-1, "StrapR")):
        count = 32
        rows = []
        for i in range(count):
            p = shape.sx(_bend(_LOOP, i / (count - 1)), s)
            at, n, _, _ = torso.find_nearest(p)
            free = k.smoothstep(0.185, 0.14, p.y)  # near the acorn it leaves the back
            moss = skin.ray_cast(at + n * 0.05, -n, 0.09)[0]  # the moss stands out a little further
            if moss is None:
                raise RuntimeError(f"{name}: no moss under it at {tuple(at)}")
            lift = (moss - at).dot(n) + 0.002 + STRAP_THICK / 2
            rows.append((p.lerp(at + n * lift, free), n))
        for _ in range(3):  # an even band, no hump over each cushion, and still on top of the moss
            rows = [rows[0]] + [(a[0].lerp((b[0] + c[0]) / 2, 0.5), (a[1] * 2 + b[1] + c[1]).normalized())
                                for b, a, c in zip(rows, rows[1:], rows[2:])] + [rows[-1]]
        for i, (at, n) in enumerate(rows):
            skin_at = skin.ray_cast(at + n * 0.05, -n, 0.09)[0]
            sunk = 0.001 + STRAP_THICK / 2 - (at - skin_at).dot(n) if skin_at is not None else 0.0
            if sunk > 0.0 and at.y < 0.165:  # behind that it is inside the acorn
                rows[i] = (at + n * sunk, n)
        rings = []
        for i, (at, n) in enumerate(rows):
            way = (rows[min(i + 1, count - 1)][0] - rows[max(i - 1, 0)][0]).normalized()
            across = way.cross(n).normalized()
            up = across.cross(way)
            rings.append([at + across * (x * STRAP_WIDE / 2) + up * (z * STRAP_THICK / 2)
                          for x, z in ((1, 0.35), (0.82, 1), (0, 1.12), (-0.82, 1), (-1, 0.35), (-0.82, -1), (0, -1), (0.82, -1))])
        bm = bmesh.new()
        _rings(bm, rings)
        strap = k.part(name, bm, mat, smooth=True, label=f"{k.side(s)} strap", group="Pack")
        at, n = rows[KNOT_AT]
        way = (rows[KNOT_AT + 1][0] - rows[KNOT_AT - 1][0]).normalized()
        turn = Matrix((way, n.cross(way).normalized(), n)).transposed()
        knot = k.part("Knot", k.ellipsoid(at + n * 0.003, Vector((0.012, 0.019, 0.0125)), (10, 6), turn), mat, smooth=True,
                      label=f"{k.side(s)} strap", group="Pack")
        k.join_all(strap, [knot])
        strap["knot"], strap["knot_out"] = tuple(at), tuple(n)
        out.append(strap)
    return out


def ties(straps_made: list, mat) -> list:
    """A small leaf tucked into each strap's knot, pointing up and out."""
    out = []
    for s, strap in zip((1, -1), straps_made):
        at, n = Vector(strap["knot"]), Vector(strap["knot_out"])
        bm = bmesh.new()
        _seed_leaf(bm, [at + n * a + Vector((s * b, c, z)) for a, b, c, z in ((0.004, 0, 0, 0), (0.014, 0.006, 0.004, 0.012), (0.022, 0.014, 0.008, 0.028),
                                                                           (0.026, 0.022, 0.012, 0.044))], n + Vector((0, 0, -0.4)), 0.032, 0.009, 7, 8)
        tie = k.part(f"Tie{k.side(s)}", bm, mat, smooth=True, label=f"{k.side(s)} tie", group="Leaves")
        tie["knot"] = tuple(at)
        out.append(tie)
    return out
